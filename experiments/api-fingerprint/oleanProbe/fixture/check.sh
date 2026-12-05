#!/usr/bin/env bash
# PROBE: the olean checker on a fixture of one module, `Fix`, in two versions (`base/Fix.lean`
# and `head/Fix.lean`), whose rows must be `expected.jsonl`, but for the times (`ms`).
#
#     cd CHECKOUT && path/to/oleanProbe/fixture/check.sh [OUT]
#
# Run it from the checkout the checker was built from (`lake --dir path/to/oleanProbe build`),
# so that `lean` is the same toolchain. It needs no Mathlib. OUT keeps the oleans and the rows;
# by default a temporary directory.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
probe="$(dirname "$here")"
out="${1:-$(mktemp -d)}"
lean="$(elan which lean)"
mkdir -p "$out/base" "$out/head"
for side in base head; do
  "$lean" -R "$here/$side" "$here/$side/Fix.lean" -o "$out/$side/Fix.olean"
done
echo Fix > "$out/modules.txt"
LEAN_PATH="$out/head" "$probe/.lake/build/bin/oleancheck" --root Fix --base-dir "$out/base" \
  --modules "$out/modules.txt" --out "$out/check.jsonl"
jq -cS 'del(.t.ms, .v.ms)' "$out/check.jsonl" | sort > "$out/got.jsonl"
if jq -cS . "$here/expected.jsonl" | sort | diff - "$out/got.jsonl"; then
  echo "fixture: as expected ($out)"
else
  echo "fixture: rows differ from expected.jsonl (<) ($out)" >&2
  exit 1
fi
