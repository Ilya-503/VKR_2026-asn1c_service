#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
ASN1C_BIN="${ASN1C_BIN:-$ROOT_DIR/asn1c/asn1c/asn1c}"
SCHEMES_DIR="${SCHEMES_DIR:-$ROOT_DIR/src/schemas}"
GEN_DIR="$ROOT_DIR/build/asn1_gen"
OUT_DIR="$ROOT_DIR/build"
LIB_NAME="libasn1_bridge.so"
REGISTRY_SRC="$ROOT_DIR/src/bridge_c/asn1_type_registry.c"
SCHEMES_EXCLUDE="${SCHEMES_EXCLUDE:-}"

if [[ ! -x "$ASN1C_BIN" ]]; then
  echo "asn1c binary not found: $ASN1C_BIN" >&2
  echo "Set ASN1C_BIN=/path/to/asn1c and retry." >&2
  exit 1
fi

if [[ ! -d "$SCHEMES_DIR" ]]; then
  echo "ASN.1 schemes directory not found: $SCHEMES_DIR" >&2
  echo "Set SCHEMES_DIR=/path/to/schemes and retry." >&2
  exit 1
fi

mapfile -t ASN_FILES < <(find "$SCHEMES_DIR" -maxdepth 1 -type f -name '*.asn' | sort)
if [[ ${#ASN_FILES[@]} -eq 0 ]]; then
  echo "No .asn files found in: $SCHEMES_DIR" >&2
  exit 1
fi

declare -A ASN_MODULE_TO_FILE=()
for asn in "${ASN_FILES[@]}"; do
  module_name="$(
    awk '
      /^[[:space:]]*--/ { next }
      /^[[:space:]]*[A-Za-z][A-Za-z0-9-]*[[:space:]]*\{/ {
        if(match($0, /^[[:space:]]*([A-Za-z][A-Za-z0-9-]*)[[:space:]]*\{/, m)) {
          module = m[1]
        }
      }
      /DEFINITIONS[[:space:]]/ {
        if(module != "") {
          print module
          exit
        }
        if(match($0, /^[[:space:]]*([A-Za-z][A-Za-z0-9-]*)[[:space:]]+DEFINITIONS[[:space:]]/, m)) {
          print m[1]
          exit
        }
      }
    ' "$asn"
  )"
  if [[ -z "$module_name" ]]; then
    echo "Cannot determine ASN.1 module name in file: $asn" >&2
    exit 1
  fi
  if [[ -n "${ASN_MODULE_TO_FILE[$module_name]:-}" ]]; then
    echo "Duplicate ASN.1 module name '$module_name':" >&2
    echo "  - ${ASN_MODULE_TO_FILE[$module_name]}" >&2
    echo "  - $asn" >&2
    echo "Rename one module (and update IMPORTS) to avoid conflicts." >&2
    exit 1
  fi
  ASN_MODULE_TO_FILE["$module_name"]="$asn"
done

if [[ "${BUILD_ALL_SCHEMES:-0}" != "1" ]] && [[ -n "$SCHEMES_EXCLUDE" ]]; then
  IFS=' ' read -r -a EXCLUDED <<< "$(echo "$SCHEMES_EXCLUDE" | tr ',' ' ')"
  FILTERED=()
  for path in "${ASN_FILES[@]}"; do
    base="$(basename "$path")"
    skip=0
    for ex in "${EXCLUDED[@]}"; do
      if [[ -n "$ex" && "$base" == "$ex" ]]; then
        skip=1
        break
      fi
    done
    if [[ $skip -eq 0 ]]; then
      FILTERED+=("$path")
    fi
  done
  ASN_FILES=("${FILTERED[@]}")
fi

if [[ ${#ASN_FILES[@]} -eq 0 ]]; then
  echo "All schemes were filtered out; check SCHEMES_EXCLUDE/BUILD_ALL_SCHEMES." >&2
  exit 1
fi

rm -rf "$GEN_DIR"
mkdir -p "$GEN_DIR" "$OUT_DIR"

"$ASN1C_BIN" -fcompound-names -D "$GEN_DIR" -no-gen-example "${ASN_FILES[@]}"
"$ROOT_DIR/src/tools/gen_asn1_type_registry.sh" "$REGISTRY_SRC" "$GEN_DIR" "${ASN_FILES[@]}"
echo "Generated ASN.1 sources: $GEN_DIR"
echo "Generated registry: $REGISTRY_SRC"
