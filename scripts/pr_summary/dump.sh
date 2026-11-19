#!/usr/bin/env bash
# The API dump, from a mathlib checkout (the current directory, with the roots' oleans):
#
#   dump.sh OUT_DIR ROOT [ROOT ...]
#
# Builds the core, `apidump/`, a Lake package that needs only Lean, with the checkout's
# toolchain. Then runs, at once:
#
# * the core, compiled, which writes OUT_DIR/api.jsonl;
# * `apidumpMathlib.lean` under `lean --run`, which reads Mathlib's and Batteries' own
#   extensions, and writes OUT_DIR/api.mathlib.jsonl and OUT_DIR/imports.json.
#
# Fails unless `api.jsonl` and `imports.json` were both written, each with its header.
# `api.mathlib.jsonl` is optional: without it, a reader leaves its fields out of the comparison
# and says so (`apidump/ApiDump/Core.lean`, *Files*). So if the Mathlib script fails or writes
# no header, its file is removed and the dump goes on, with a warning.
set -euo pipefail

usage="usage: dump.sh OUT_DIR ROOT [ROOT ...]"
[ $# -ge 2 ] || { echo "$usage" >&2; exit 2; }
out=$1
shift
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
pkg="$here/apidump"

mkdir -p "$out"
rm -f "$out/api.jsonl" "$out/api.mathlib.jsonl" "$out/imports.json"
lake --dir "$pkg" build

# The Mathlib script imports the core's framework, so its oleans go ahead of the checkout's.
lean_path="$pkg/.lake/build/lib/lean:$(lake env printenv LEAN_PATH)"
lake env "$pkg/.lake/build/bin/apidump" --out-dir "$out" "$@" &
core=$!
LEAN_PATH="$lean_path" lake env lean --run "$here/apidumpMathlib.lean" --out-dir "$out" "$@" &
mathlib=$!
core_status=0 mathlib_status=0
wait "$core" || core_status=$?
wait "$mathlib" || mathlib_status=$?

has_header() { [ -s "$1" ] && head -n 1 "$1" | grep -q '"schema"'; }

failed=0
if [ "$core_status" -ne 0 ] || ! has_header "$out/api.jsonl"; then
  echo "dump.sh: the core failed (exit $core_status) or wrote no api.jsonl" >&2
  failed=1
fi
if [ "$mathlib_status" -ne 0 ] || ! has_header "$out/api.mathlib.jsonl"; then
  echo "::warning::dump.sh: the Mathlib script failed (exit $mathlib_status); its fields are" \
    "left out" >&2
  rm -f "$out/api.mathlib.jsonl"
fi
if [ ! -s "$out/imports.json" ]; then
  echo "dump.sh: no imports.json was written" >&2
  failed=1
fi
exit "$failed"
