#!/usr/bin/env bash
# PROBE: P1 to P3 on one recorded PR, end to end (FINDINGS.md, *The probe, as planned*).
#
#   probe.sh WT LABEL CACHE_REPO SCRATCH
#
# Reads LABEL's head and base from `data/case-studies/index.tsv`. Runs `sides.sh` into
# SCRATCH/LABEL (the head is left checked out in the mathlib4 worktree WT), `select.py`,
# `unpack.sh` with archives downloaded by name into a fresh cache directory (P3), builds the
# checker with the head's toolchain and runs it, then `recall.py`. The small outputs are copied
# to results/LABEL. MATHLIB_CACHE_DIR must be set, to a scratch directory.
set -euo pipefail
export PATH="$HOME/.elan/bin:$PATH"
[ $# -eq 4 ] || { sed -n '2,10p' "$0" | sed 's/^# \{0,1\}//'; exit 2; }
WT=$(cd "$1" && pwd) LABEL=$2 CACHE_REPO=$3 SCRATCH=$4
HERE=$(cd "$(dirname "$0")" && pwd)
read -r HEAD BASE < <(awk -F'\t' -v l="$LABEL" '$1 == l { print $3, $4; exit }' "$HERE/../data/case-studies/index.tsv")
P=$SCRATCH/$LABEL R=$HERE/results/$LABEL
mkdir -p "$P" "$R"
# Both sides' snapshots are kept; a rerun reuses them, and only puts the head's oleans in WT.
if [ -f "$P/head.json" ]; then
  echo "probe: reusing $P's snapshots" >&2
  git -C "$WT" checkout --detach -q "$HEAD"
  ( cd "$WT" && lake exe cache ${CACHE_REPO:+"--repo=$CACHE_REPO"} get ) >"$P/head.recache.log" 2>&1
else
  "$HERE/sides.sh" "$WT" "$BASE" "$HEAD" "$CACHE_REPO" "$P"
fi
python3 "$HERE/select.py" "$P/base.json" "$P/head.json" "$P" | tee "$R/select.txt"
rm -rf "$P/baseoleans" "$P/dlcache"
mkdir -p "$P/dlcache"
( cd "$WT" && MATHLIB_CACHE_DIR="$P/dlcache" "$HERE/unpack.sh" "$P/ltars.txt" "$P/baseoleans" ) \
  | tee "$R/unpack.txt"
( cd "$WT" && lake --dir "$HERE" build >/dev/null )
LP=$(cd "$WT" && lake env printenv LEAN_PATH)
LEAN_PATH="$LP" /usr/bin/time -l "$HERE/.lake/build/bin/oleancheck" \
  --base-dir "$P/baseoleans/.lake/build/lib/lean" --modules "$P/modules.txt" --out "$P/check.jsonl" \
  >"$R/check.txt" 2>"$P/check.time"
grep -E ' real|maximum resident' "$P/check.time" >>"$R/check.txt"
tail -3 "$R/check.txt"
cp "$P/modules.txt" "$P/check.jsonl" "$P/parts.json" "$R/"
grep -h 'cache get:' "$P/base.cache.log" "$P/head.cache.log" >"$R/sides.txt"
python3 "$HERE/recall.py" "$LABEL" "$P/check.jsonl" "$P/modules.txt" | tee "$R/recall.txt" | head -30
