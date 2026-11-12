#!/bin/bash
# Dump recordings again with the current apiFingerprint.lean, after a dumper change.
#
#   redump.sh WORKTREE OUTDIR [LABEL ...]
#
# Each LABEL is a fixture (`data/fixtures/index.tsv`) or a case study
# (`data/case-studies/index.tsv`); with none, every recording. For each, `runPR.sh` dumps both
# sides into OUTDIR as LABEL.{base,head}.jsonl, with the base the recording's: a fixture's is
# SHA^, a case study's its index row's. `semhash` is not run, since its rows do not depend on
# this dumper. `rebuildDumps.py` then checks the re-dump against the recording and writes it
# back. DEVELOPING.md, *Dumping the recordings again*, has the method.
#
# WORKTREE is a detached mathlib4 worktree; it is checked out at each side in turn, so it must
# not be in use. Prints one line per recording: its label, toolchain, time and `runPR.sh`'s
# result, which is also in OUTDIR/LABEL.result. Every recording took 61 minutes on 2026-11-11.
#
# Optional settings, from the environment:
#   MATHLIB_CACHE_DIR  where `cache get` keeps its downloads; defaults to OUTDIR/mathlib-cache,
#                      so that `~/.cache/mathlib` does not grow. Empty counts as unset.
#   ALLOW_BUILD_FOR    labels whose commits may be built when the cache lacks them (`runPR.sh`'s
#                      ALLOW_BUILD); defaults to 44826, whose head is inside a bors batch and
#                      took 18 minutes.
#
# The scripts are copied into OUTDIR/frozen first, so that they can be edited while a batch
# runs (bash reads a script as it goes). A recording on v4.35 runs OUTDIR/patched instead, the
# same with `(log := .unlogged)` deleted from the dumper, which v4.35 does not have
# (DEVELOPING.md, *Gotchas*). A case study from a fork reads the fork's oleans: its repository
# is looked up with `gh`, as `caseStudy.sh` does.
set -uo pipefail
[ $# -ge 2 ] || { sed -n '2,/^set /p' "$0" | sed '$d'; exit 2; }
WT=$(cd "$1" && pwd); OUT=$2; shift 2
FP=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
D=$FP/data
mkdir -p "$OUT"; OUT=$(cd "$OUT" && pwd)
export MATHLIB_CACHE_DIR=${MATHLIB_CACHE_DIR:-$OUT/mathlib-cache}
ALLOW_BUILD_FOR=${ALLOW_BUILD_FOR-44826}

P=$OUT/patched; F=$OUT/frozen
mkdir -p "$P" "$F" "$MATHLIB_CACHE_DIR"
for d in "$P" "$F"; do
  cp "$FP/runPR.sh" "$FP/compareApi.py" "$FP/renderDelta.py" "$FP/apiFingerprint.lean" "$d/"
done
sed 's/ (log := \.unlogged)//' "$FP/apiFingerprint.lean" >"$P/apiFingerprint.lean"
if grep -q "(log := .unlogged)" "$P/apiFingerprint.lean"; then echo "patch failed"; exit 1; fi
shasum "$F/apiFingerprint.lean" "$P/apiFingerprint.lean" >"$OUT/dumpers.sha"

labels () { tail -n +2 "$1" | cut -f1; }
[ $# -gt 0 ] || set -- $(labels "$D/fixtures/index.tsv") $(labels "$D/case-studies/index.tsv")

# The repository a PR's head is in, if a fork.
fork_of () {
  gh pr view "$1" -R leanprover-community/mathlib4 --json headRepository,headRepositoryOwner \
    --jq 'if .headRepository then "\(.headRepositoryOwner.login)/\(.headRepository.name)"
          else "" end' | grep -v '^leanprover-community/mathlib4$'
}

for label in "$@"; do
  row=$(awk -F'\t' -v l="$label" '$1 == l' "$D/fixtures/index.tsv")
  if [ -n "$row" ]; then
    sha=$(cut -f2 <<<"$row"); base="$sha^"; tc=$(cut -f4 <<<"$row"); cache=""
  else
    row=$(awk -F'\t' -v l="$label" '$1 == l' "$D/case-studies/index.tsv")
    [ -n "$row" ] || { echo "$label: no index row"; continue; }
    pr=$(cut -f2 <<<"$row"); sha=$(cut -f3 <<<"$row"); base=$(cut -f4 <<<"$row")
    tc=$(cut -f6 <<<"$row")
    # A commit made for the purpose (`-`) is on its PR's head: `40964-degen` on #40964's.
    [ "$pr" = - ] && pr=${label%%-*}
    cache=$(fork_of "$pr")
    for c in "$sha" "$base"; do
      git -C "$WT" cat-file -e "$c^{commit}" 2>/dev/null || \
        git -C "$WT" fetch -q https://github.com/leanprover-community/mathlib4.git "$c"
    done
  fi
  runner=$F/runPR.sh
  case $tc in v4.35*) runner=$P/runPR.sh;; esac
  allow=""; [[ " $ALLOW_BUILD_FOR " == *" $label "* ]] && allow=1
  t0=$(date +%s)
  BASE=$base SEMHASH= CACHE_REPO=$cache ALLOW_BUILD=$allow "$runner" "$WT" "$OUT" "$sha" "$label" \
    >"$OUT/$label.result" 2>&1
  echo "$label $tc $(( $(date +%s) - t0 ))s $(tail -1 "$OUT/$label.result")"
done
