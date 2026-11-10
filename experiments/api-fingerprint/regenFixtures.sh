#!/bin/bash
# Rebuild every fixture's and case study's report, Markdown and JSON from its recorded dumps.
#
#   regenFixtures.sh [LABEL ...]
#
# `runPR.sh` and `caseStudy.sh` record the dumps once (that needs a mathlib build); the
# classification on top of them changes as `compareApi.py` evolves, so this re-derives
# everything else from the dumps, `data/fixtures/index.tsv` and `data/case-studies/index.tsv`,
# with no Lean involved. Prints one line per fixture or case study.
#
# The Markdown links into the diff as CI's would: a fixture's into its commit's page, whose
# diff is the fixture's because the base is the commit's parent, and a case study's into its
# PR's Files changed tab. A case study whose PR is `-` is a commit made locally, which GitHub
# does not have, and gets no links.
set -euo pipefail
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
F=$HERE/data/fixtures; C=$HERE/data/case-studies
WANT=" $* "; ALL=$(( $# == 0 ))
selected () { [ "$ALL" = 1 ] || [[ "$WANT" == *" $1 "* ]]; }

regen () {  # DIR LABEL SHA DATE LINK-OPTIONS...
  local dir=$1 label=$2 sha=$3 date=$4 sem=()
  shift 4
  [ -f "$dir/$label.base.jsonl" ] || { echo "$label: no dumps recorded"; return 0; }
  [ -f "$dir/$label.base.sem.jsonl" ] && sem=(--sem "$label.base.sem.jsonl" "$label.head.sem.jsonl")
  # Relative paths, so the committed reports do not name anyone's scratch directory.
  ( cd "$dir" && python3 "$HERE/compareApi.py" "$label.base.jsonl" "$label.head.jsonl" \
      ${sem[@]+"${sem[@]}"} --markdown "$label.md" --json "$label.json" --sha "$sha" \
      --date "$date" "$@" >"$label.report.txt" ) || true
  printf '%s\t%s\n' "$label" "$(grep -m1 '^SHAPE' "$dir/$label.report.txt" | sed 's/^SHAPE: //')"
}

tail -n +2 "$F/index.tsv" | while IFS=$'\t' read -r label sha date _; do
  if selected "$label"; then regen "$F" "$label" "$sha" "$date" --commit-diff; fi
done
# A case study keeps its files in a directory of its own, next to its write-up.
[ -f "$C/index.tsv" ] && tail -n +2 "$C/index.tsv" | while IFS=$'\t' read -r label pr sha base date _; do
  link=(--pr "$pr" --base-sha "$base"); [ "$pr" = - ] && link=()
  if selected "$label"; then regen "$C/$label" "$label" "$sha" "$date" ${link[@]+"${link[@]}"}; fi
done
exit 0
