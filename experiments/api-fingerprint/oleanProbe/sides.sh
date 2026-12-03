#!/usr/bin/env bash
# PROBE: both sides of a PR's oleans in one mathlib4 worktree, with nothing built
# (FINDINGS.md, *Setting up*).
#
#   sides.sh WT BASE HEAD CACHE_REPO OUT
#
# 1. Checks out BASE in the mathlib4 worktree WT and runs `cache get` for all of `Mathlib`.
#    Writes `cache lookup`'s output (OUT/base.lookup) and a snapshot of every module's
#    artifacts' hashes (OUT/base.json, by `oleanHashes.py`). These stand in for master's
#    hash list.
# 2. The same at HEAD, reading the cache filed under CACHE_REPO (OWNER/REPO, for a fork PR;
#    empty for mathlib4's own), into OUT/head.lookup and OUT/head.json.
#
# MATHLIB_CACHE_DIR must be set, to a scratch directory: the base's archives stay there, for
# `unpack.sh`. Each step's `cache get` log goes to OUT/{base,head}.cache.log, with its time.
set -euo pipefail
export PATH="$HOME/.elan/bin:$PATH"
[ $# -eq 5 ] || { sed -n '2,15p' "$0" | sed 's/^# \{0,1\}//'; exit 2; }
WT=$1 BASE=$2 HEAD=$3 CACHE_REPO=$4 OUT=$5
: "${MATHLIB_CACHE_DIR:?set MATHLIB_CACHE_DIR to a scratch directory}"
HERE=$(cd "$(dirname "$0")" && pwd)
URL=https://github.com/leanprover-community/mathlib4.git
mkdir -p "$OUT"
for sha in "$BASE" "$HEAD"; do
  git -C "$WT" cat-file -e "$sha^{commit}" 2>/dev/null || git -C "$WT" fetch -q "$URL" "$sha"
done
side () {  # side sha repo
  local side=$1 sha=$2 repo=$3 t0
  git -C "$WT" checkout --detach -q "$sha"
  echo "sides: $side at $(git -C "$WT" log -1 --format='%h %cs' HEAD), $(cat "$WT/lean-toolchain")" >&2
  t0=$(date +%s)
  ( cd "$WT" && lake exe cache ${repo:+"--repo=$repo"} get ) >"$OUT/$side.cache.log" 2>&1
  echo "cache get: $(( $(date +%s) - t0 )) s" >>"$OUT/$side.cache.log"
  tail -3 "$OUT/$side.cache.log" >&2
  ( cd "$WT" && lake exe cache lookup Mathlib 'Mathlib.+' ) >"$OUT/$side.lookup" 2>/dev/null
  python3 "$HERE/../data/case-studies/46072/oleanHashes.py" snapshot "$WT" "$OUT/$side.lookup" \
    "$OUT/$side.json"
}
side base "$BASE" ""
side head "$HEAD" "$CACHE_REPO"
