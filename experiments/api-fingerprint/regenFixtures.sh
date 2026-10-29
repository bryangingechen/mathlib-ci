#!/bin/bash
# Rebuild every fixture's report, Markdown and JSON from its recorded dumps.
#
#   regenFixtures.sh [LABEL ...]
#
# `runPR.sh` records the dumps once (that needs a mathlib build); the classification on top
# of them changes as `compareApi.py` evolves, so this re-derives everything else from the
# dumps and `data/fixtures/index.tsv`, with no Lean involved. Prints one line per fixture.
set -euo pipefail
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
F=$HERE/data/fixtures
tail -n +2 "$F/index.tsv" | while IFS=$'\t' read -r label sha date _ _; do
  if [ $# -gt 0 ] && [[ " $* " != *" $label "* ]]; then continue; fi
  [ -f "$F/$label.base.jsonl" ] || { echo "$label: no dumps recorded"; continue; }
  sem=()
  [ -f "$F/$label.base.sem.jsonl" ] && sem=(--sem "$F/$label.base.sem.jsonl" "$F/$label.head.sem.jsonl")
  # Relative paths, so the committed reports do not name anyone's scratch directory.
  ( cd "$F" && python3 "$HERE/compareApi.py" "$label.base.jsonl" "$label.head.jsonl" \
      ${sem[@]+"${sem[@]}"} --markdown "$label.md" --json "$label.json" --sha "$sha" \
      --date "$date" >"$label.report.txt" ) || true
  printf '%s\t%s\n' "$label" "$(grep -m1 '^SHAPE' "$F/$label.report.txt" | sed 's/^SHAPE: //')"
done
