#!/bin/bash
# Probe 4 (PLAN.md, step 8): builds the tool at each toolchain given, each in a fresh copy under
# WORK, and runs `lake test`. With --patch, applies `bridges.py` first: what lets the tool build
# at v4.28.0 and v4.29.0 (FINDINGS.md, *What a repository of its own rests on*).
#
#   toolchains.sh WORK [--patch] [--rev REV] TOOLCHAIN…     e.g. toolchains.sh /tmp/p4 v4.29.0
#
# REV is a commit of apidiff, read from the clone beside this checkout or the one APIDIFF names:
# 368289f by default, its first commit, the package as at `api-fingerprint/tool`'s 319518b, which
# probe 4 built.
# Each toolchain's logs go to WORK/TOOLCHAIN.build.log and .test.log, and a line to
# WORK/summary.txt. The binaries stay in WORK/TOOLCHAIN/.lake/build/bin/.
set -u
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/../../.." && pwd)
APIDIFF=${APIDIFF:-$REPO/../apidiff}
W=$1; shift
PATCH=0; REV=368289f
while [ $# -gt 0 ]; do
  case $1 in
    --patch) PATCH=1; shift ;;
    --rev) REV=$2; shift 2 ;;
    *) break ;;
  esac
done
mkdir -p "$W/src"
git -C "$APIDIFF" archive "$REV" | tar -x -C "$W/src"
for t in "$@"; do
  d=$W/$t; rm -rf "$d"; cp -R "$W/src" "$d"
  echo "leanprover/lean4:$t" > "$d/lean-toolchain"
  [ $PATCH = 1 ] && python3 "$HERE/bridges.py" "$d"
  start=$(date +%s)
  (cd "$d" && lake build) > "$W/$t.build.log" 2>&1; rc=$?
  mid=$(date +%s)
  trc=-
  if [ $rc -eq 0 ]; then (cd "$d" && lake test) > "$W/$t.test.log" 2>&1; trc=$?; fi
  echo "$t rev=$REV patch=$PATCH build=$rc test=$trc build_s=$((mid-start))" | tee -a "$W/summary.txt"
done
