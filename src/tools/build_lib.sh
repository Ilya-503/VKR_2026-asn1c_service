#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="${ROOT_DIR:-$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)}"
GEN_DIR="${GEN_DIR:-$ROOT_DIR/build/asn1_gen}"
OUT_DIR="${OUT_DIR:-$ROOT_DIR/build}"
LIB_NAME="${LIB_NAME:-libasn1_bridge.so}"
REGISTRY_SRC="${REGISTRY_SRC:-$ROOT_DIR/src/bridge_c/asn1_type_registry.c}"

if [[ ! -d "$GEN_DIR" ]]; then
  echo "Generated ASN.1 sources directory not found: $GEN_DIR" >&2
  echo "Run build_asn1_bridge.sh first." >&2
  exit 1
fi

if [[ ! -f "$REGISTRY_SRC" ]]; then
  echo "Registry source not found: $REGISTRY_SRC" >&2
  echo "Run build_asn1_bridge.sh first." >&2
  exit 1
fi

mkdir -p "$OUT_DIR"
rm -f "$OUT_DIR"/*.o "$OUT_DIR/$LIB_NAME"

cc -fPIC -O2 -I"$GEN_DIR" -I"$ROOT_DIR/src/bridge_c" \
  -c "$ROOT_DIR/src/bridge_c/asn1_bridge.c" \
  -o "$OUT_DIR/asn1_bridge.o"

cc -fPIC -O2 -I"$GEN_DIR" -I"$ROOT_DIR/src/bridge_c" \
  -c "$REGISTRY_SRC" \
  -o "$OUT_DIR/asn1_type_registry.o"

for src in "$GEN_DIR"/*.c; do
  base="$(basename "$src" .c)"
  cc -fPIC -O2 -I"$GEN_DIR" -c "$src" -o "$OUT_DIR/$base.o"
done

cc -shared -o "$OUT_DIR/$LIB_NAME" "$OUT_DIR"/*.o -lm

echo "Built: $OUT_DIR/$LIB_NAME"
