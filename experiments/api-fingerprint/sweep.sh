#!/bin/bash
# Sweep historical "use to_dual / to_additive" commits through the API-fingerprint check.
#
#   sweep.sh WORKTREE OUTDIR < commits.tsv
#
# where each stdin line is "sha<TAB>module module ..." -- the commit and the Mathlib
# modules it touches (see `data/candidate-commits.txt`, and derive the modules with
# `git diff --name-only SHA^ SHA -- 'Mathlib/**.lean'`). WORKTREE is a detached mathlib4
# worktree whose toolchain matches the commits; one worktree serves every commit sharing a
# toolchain, and `cache get` between adjacent master commits only fetches the delta.
#
# Writes per commit: SHA.{base,head}.jsonl, SHA.report.txt, SHA.log; and one TSV row per
# commit on stdout. Feed the OUTDIR to `summarize.py` for the cross-commit table.
export PATH="$HOME/.elan/bin:$PATH"
WT=$1; OUT=$2
CI=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
FP=$CI/apiFingerprint.lean; CMP=$CI/compareApi.py
mkdir -p "$OUT"

dump_side () {  # sha side ref mods...
  local sha=$1 side=$2 ref=$3; shift 3
  local mods=("$@") files=()
  for m in "${mods[@]}"; do files+=("${m//.//}.lean"); done
  git -C "$WT" checkout --detach -q "$ref" 2>>"$OUT/$sha.log" || { echo "checkout"; return 1; }
  ( cd "$WT" && lake exe cache get "${files[@]}" ) >>"$OUT/$sha.log" 2>&1
  ( cd "$WT" && lake build "${mods[@]}" ) >>"$OUT/$sha.log" 2>&1 || { echo "build"; return 1; }
  ( cd "$WT" && lake env lean --run "$FP" --out "$OUT/$sha.$side.jsonl" --pp "${mods[@]}" ) \
    >>"$OUT/$sha.log" 2>&1 || { echo "dump"; return 1; }
  return 0
}

while IFS=$'\t' read -r sha modstr; do
  [ -z "$sha" ] && continue
  read -ra mods <<< "$modstr"
  t0=$(date +%s)
  if err=$(dump_side "$sha" base "${sha}^" "${mods[@]}") && \
     err=$(dump_side "$sha" head "$sha" "${mods[@]}"); then
    python3 "$CMP" "$OUT/$sha.base.jsonl" "$OUT/$sha.head.jsonl" >"$OUT/$sha.report.txt" 2>&1
    rc=$?
    v=$(grep -m1 "^VERDICT" "$OUT/$sha.report.txt" | sed 's/VERDICT: //')
    printf '%s\t%s\t%s\t%ds\t%s\n' "$sha" "$rc" "$v" "$(( $(date +%s) - t0 ))" "${#mods[@]} modules"
  else
    printf '%s\tERR\t%s failed\t%ds\t%s\n' "$sha" "$err" "$(( $(date +%s) - t0 ))" "${#mods[@]} modules"
  fi
done
