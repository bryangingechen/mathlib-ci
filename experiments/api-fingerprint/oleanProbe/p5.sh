#!/usr/bin/env bash
# PROBE: P5 on one recorded PR: the base's dump from the base view (FINDINGS.md, Phase 3, P5).
#
#   p5.sh WT LABEL SNAP OUT [DUMP_ARGS…]
#
# SNAP/LABEL holds the recording's `sides.sh` snapshots, base.json and head.json (`probe.sh`
# leaves them). Checks the head out in the mathlib4 worktree WT and runs `cache get`, builds the
# base view into OUT/LABEL/base (`baseview.sh`), and dumps both sides as `runPR.sh` does: the
# `Mathlib/` modules the PR touches on each side, `--pp --exact`, or DUMP_ARGS in place of
# `--pp`. The base is dumped from the base view (`--arts`), with no checkout or build of the
# base. `rebuildDumps.py` then checks the two dumps against the recording, letting `src` differ:
# the base view's source files are the head's. The small outputs go to results/LABEL/p5.*.txt.
# MATHLIB_CACHE_DIR must be set; the base's archives are taken from it when it has them.
set -euo pipefail
export PATH="$HOME/.elan/bin:$PATH"
[ $# -ge 4 ] || { sed -n '2,14p' "$0" | sed 's/^# \{0,1\}//'; exit 2; }
WT=$(cd "$1" && pwd) LABEL=$2 SNAP=$3 OUT=$4
shift 4
DUMP_ARGS=("$@")
[ ${#DUMP_ARGS[@]} -gt 0 ] || DUMP_ARGS=(--pp)
: "${MATHLIB_CACHE_DIR:?set MATHLIB_CACHE_DIR}"
HERE=$(cd "$(dirname "$0")" && pwd)
FP=$(cd "$HERE/.." && pwd)
read -r HEAD BASE < <(awk -F'\t' -v l="$LABEL" '$1 == l { print $3, $4; exit }' \
  "$FP/data/case-studies/index.tsv")
P=$OUT/$LABEL R=$HERE/results/$LABEL
mkdir -p "$P/new" "$R"
git -C "$WT" checkout --detach -q "$HEAD"
( cd "$WT" && lake exe cache get ) >"$P/head.cache.log" 2>&1
tail -1 "$P/head.cache.log"
( cd "$WT" && "$HERE/baseview.sh" "$SNAP/$LABEL/base.json" "$SNAP/$LABEL/head.json" "$P/base" ) \
  | tee "$R/p5.baseview.txt"
# The touched modules on each side, as `runPR.sh` picks them.
changed=$(git -C "$WT" diff --no-renames --name-status "$BASE" "$HEAD" -- 'Mathlib/**.lean')
mods_for () {
  awk -v keep="$1" 'index(keep, $1) { f = $2; sub(/\.lean$/, "", f); gsub("/", ".", f); print f }' \
    <<<"$changed"
}
read -ra base_mods <<<"$(mods_for MD | tr '\n' ' ')"
read -ra head_mods <<<"$(mods_for MA | tr '\n' ' ')"
LP=$(cd "$WT" && lake env printenv LEAN_PATH)
LSP=$(cd "$WT" && lake env printenv LEAN_SRC_PATH)
LEAN=$(cd "$WT" && lake env printenv LEAN_SYSROOT)/bin/lean
dump () {  # side extra-args… -- mods…
  local side=$1; shift
  local extra=()
  while [ "$1" != "--" ]; do extra+=("$1"); shift; done
  shift
  ( cd "$WT" && LEAN_PATH="$LP" LEAN_SRC_PATH="$LSP" /usr/bin/time -l "$LEAN" \
      --run "$FP/apiFingerprint.lean" --out "$P/new/$LABEL.$side.jsonl" "${DUMP_ARGS[@]}" --exact ${extra[@]+"${extra[@]}"} "$@" ) \
    >"$P/$side.dump.log" 2>&1
  printf '%s: %d modules, %s, %s\n' "$side" "$#" \
    "$(grep -o '[0-9.]* real' "$P/$side.dump.log")" \
    "$(awk '/maximum resident/ { printf "%.2f GB peak RSS", $1 / 1e9 }' "$P/$side.dump.log")"
}
{
  echo "dump: ${DUMP_ARGS[*]} --exact"
  dump base --arts "$P/base/arts.json" -- ${base_mods[@]+"${base_mods[@]}"}
  dump head -- ${head_mods[@]+"${head_mods[@]}"}
} | tee "$R/p5.dump.txt"
python3 "$FP/rebuildDumps.py" "$P/new" --copy src "$LABEL" | tee "$R/p5.rebuild.txt"
