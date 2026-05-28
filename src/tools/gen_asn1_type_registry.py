#!/usr/bin/env python3
from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, NoReturn, Optional, Sequence, Tuple


MODULE_BRACE_RE = re.compile(r"^\s*([A-Za-z][A-Za-z0-9-]*)\s*\{")
MODULE_DEFS_RE = re.compile(r"^\s*([A-Za-z][A-Za-z0-9-]*)\s+DEFINITIONS\b")
TYPE_ASSIGN_RE = re.compile(r"^\s*([A-Za-z][A-Za-z0-9-]*)\s*::=\s*(.*)$")
FROM_RE = re.compile(r"\bFROM\s+([A-Za-z][A-Za-z0-9-]*)")


@dataclass
class TypeResolution:
    header: str
    symbol: str


def fail(msg: str) -> "NoReturn":
    raise SystemExit(msg)


def module_to_symbol_prefix(module: str) -> str:
    return re.sub(r"[^A-Za-z0-9]", "_", module)


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def determine_module_name(asn_path: Path) -> str:
    module: Optional[str] = None
    for line in read_text(asn_path).splitlines():
        if re.match(r"^\s*--", line):
            continue
        m = MODULE_BRACE_RE.search(line)
        if m:
            module = m.group(1)
        if "DEFINITIONS" in line:
            if module:
                return module
            m2 = MODULE_DEFS_RE.search(line)
            if m2:
                return m2.group(1)
    fail(f"Cannot determine module name in: {asn_path}")


def extract_imported_modules(asn_path: Path) -> List[str]:
    imported: List[str] = []
    for line in read_text(asn_path).splitlines():
        if re.match(r"^\s*--", line):
            continue
        imported.extend(FROM_RE.findall(line))
    return imported


def extract_root_types(asn_path: Path) -> List[str]:
    order: List[str] = []
    body: Dict[str, str] = {}
    current: Optional[str] = None

    for line in read_text(asn_path).splitlines():
        if re.match(r"^\s*--", line):
            continue
        m = TYPE_ASSIGN_RE.match(line)
        if m:
            current = m.group(1)
            order.append(current)
            body[current] = m.group(2) + "\n"
            continue
        if current is not None:
            body[current] += line + "\n"

    referenced: Dict[str, bool] = {name: False for name in order}
    for owner in order:
        text = body.get(owner, "")
        for cand in order:
            if cand == owner:
                continue
            pattern = re.compile(rf"(^|[^A-Za-z0-9-]){re.escape(cand)}([^A-Za-z0-9-]|$)")
            if pattern.search(text):
                referenced[cand] = True

    return [name for name in order if not referenced.get(name, False)]


def find_symbol_and_header(module: str, type_name: str, gen_dir: Path) -> Optional[TypeResolution]:
    c_type = type_name.replace("-", "_")
    module_prefix = module_to_symbol_prefix(module)
    pattern = re.compile(rf"\b(asn_DEF_[A-Za-z0-9_]*{re.escape(c_type)})\s*;")

    matches: List[Tuple[Path, str]] = []
    for hdr in sorted(gen_dir.glob("*.h")):
        text = read_text(hdr)
        for m in pattern.finditer(text):
            matches.append((hdr, m.group(1)))

    if not matches:
        return None

    pref: Optional[Tuple[Path, str]] = None
    exact: Optional[Tuple[Path, str]] = None
    last: Optional[Tuple[Path, str]] = None
    pref_re = re.compile(rf"^asn_DEF_{re.escape(module_prefix)}(_.*)?_{re.escape(c_type)}$")

    for item in matches:
        hdr, sym = item
        if sym == f"asn_DEF_{c_type}":
            exact = item
        if pref_re.match(sym):
            pref = item
        last = item

    chosen = pref or exact or last
    if chosen is None:
        return None
    return TypeResolution(header=chosen[0].name, symbol=chosen[1])


def generate_registry(output_c: Path, gen_dir: Path, asn_paths: Sequence[Path]) -> None:
    seen_hdr: Dict[str, bool] = {}
    seen_fq: Dict[str, bool] = {}
    seen_symbol_for_fq: Dict[str, str] = {}
    short_count: Dict[str, int] = {}
    short_symbol: Dict[str, str] = {}
    headers: List[str] = []
    entries: List[Tuple[str, str]] = []
    supported: List[str] = []

    imported_modules: Dict[str, bool] = {}
    for asn in asn_paths:
        for mod in extract_imported_modules(asn):
            imported_modules[mod] = True

    for asn in asn_paths:
        if not asn.exists():
            fail(f"ASN.1 file does not exist: {asn}")
        module = determine_module_name(asn)
        if imported_modules.get(module):
            continue

        for type_name in extract_root_types(asn):
            fq = f"{module}.{type_name}"
            resolved = find_symbol_and_header(module, type_name, gen_dir)
            if resolved is None:
                fail(f"Cannot resolve generated symbol/header for {fq}")

            if not seen_hdr.get(resolved.header):
                headers.append(resolved.header)
                seen_hdr[resolved.header] = True

            if not seen_fq.get(fq) and fq not in seen_symbol_for_fq:
                entries.append((fq, resolved.symbol))
                supported.append(fq)
                seen_fq[fq] = True
                seen_symbol_for_fq[fq] = resolved.symbol

            short_count[type_name] = short_count.get(type_name, 0) + 1
            short_symbol.setdefault(type_name, resolved.symbol)

    if not entries:
        fail("No type assignments found in input ASN.1 files.")

    for type_name, count in short_count.items():
        if count == 1:
            entries.append((type_name, short_symbol[type_name]))

    lines: List[str] = []
    lines.append('#include "asn1_type_registry.h"')
    for h in headers:
        lines.append(f'#include "{h}"')
    lines.append("")
    lines.append("const TypeBinding asn1_type_bindings[] = {")
    for name, sym in entries:
        lines.append(f'    {{"{name}", &{sym}}},')
    lines.append("};")
    lines.append("")
    lines.append("const size_t asn1_type_bindings_count =")
    lines.append("    sizeof(asn1_type_bindings) / sizeof(asn1_type_bindings[0]);")
    lines.append("")
    lines.append("const char *asn1_supported_types_json =")
    lines.append('    "[\\n"')
    for i, name in enumerate(supported):
        escaped_name = name.replace("\\", "\\\\").replace('"', '\\"')
        if i + 1 < len(supported):
            lines.append(f'    "  \\"{escaped_name}\\",\\n"')
        else:
            lines.append(f'    "  \\"{escaped_name}\\"\\n"')
    lines.append('    "]";')
    lines.append("")

    output_c.write_text("\n".join(lines), encoding="utf-8")


def parse_args(argv: Sequence[str]) -> Tuple[Path, Path, List[Path]]:
    if len(argv) < 3:
        fail(f"Usage: {Path(sys.argv[0]).name} <output-c-file> <generated-dir> <asn-file>...")
    out_c = Path(argv[0])
    gen_dir = Path(argv[1])
    asn_paths = [Path(p) for p in argv[2:]]
    if not gen_dir.is_dir():
        fail(f"Generated dir does not exist: {gen_dir}")
    return out_c, gen_dir, asn_paths


def main(argv: Sequence[str]) -> int:
    out_c, gen_dir, asn_paths = parse_args(argv)
    generate_registry(out_c, gen_dir, asn_paths)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
