#!/usr/bin/env bash
# PROBE: P5 on a pair of commits, against a real base, on all of `Mathlib` (FINDINGS.md, Phase 3, P5).
#
#   p5pair.sh WT BASE HEAD OUT
#
# 1. Checks BASE out in the mathlib4 worktree WT, runs `cache get`, snapshots every module's
#    olean hashes (OUT/base.json) and dumps all of `Mathlib` with `--entries`, from the base's
#    own build (OUT/real.base.jsonl).
# 2. The same at HEAD (OUT/head.json, OUT/head.jsonl). Then builds the base view
#    (`baseview.sh`, into OUT/base) and dumps all of `Mathlib` from it (OUT/view.base.jsonl).
# 3. Compares the two base dumps (`p5compare.py`).
# Each dump's time and peak RSS go to OUT/times.txt. On a v4.35 toolchain the dumper is patched
# as `redump.sh` patches it (DEVELOPING.md, *Gotchas*). MATHLIB_CACHE_DIR must be set; both
# sides' archives stay there, and the base view takes its archives from it.
set -euo pipefail
export PATH="$HOME/.elan/bin:$PATH"
[ $# -eq 4 ] || { sed -n '2,15p' "$0" | sed 's/^# \{0,1\}//'; exit 2; }
WT=$(cd "$1" && pwd) BASE=$2 HEAD=$3 OUT=$4
: "${MATHLIB_CACHE_DIR:?set MATHLIB_CACHE_DIR}"
HERE=$(cd "$(dirname "$0")" && pwd)
FP=$(cd "$HERE/.." && pwd)
mkdir -p "$OUT"
OUT=$(cd "$OUT" && pwd)
for sha in "$BASE" "$HEAD"; do
  git -C "$WT" cat-file -e "$sha^{commit}" 2>/dev/null ||
    git -C "$WT" fetch -q https://github.com/leanprover-community/mathlib4.git "$sha"
done
side () {  # side sha
  local side=$1 sha=$2
  git -C "$WT" checkout --detach -q "$sha"
  local tc; tc=$(cat "$WT/lean-toolchain")
  echo "$side at $(git -C "$WT" log -1 --format='%h %cs' HEAD), $tc" | tee -a "$OUT/times.txt"
  ( cd "$WT" && lake exe cache get ) >"$OUT/$side.cache.log" 2>&1
  tail -1 "$OUT/$side.cache.log"
  ( cd "$WT" && lake exe cache lookup Mathlib 'Mathlib.+' ) >"$OUT/$side.lookup" 2>/dev/null
  python3 "$FP/data/case-studies/46072/oleanHashes.py" snapshot "$WT" "$OUT/$side.lookup" \
    "$OUT/$side.json"
  DUMPER=$FP/apiFingerprint.lean
  case "$tc" in *v4.35*)
    DUMPER=$OUT/apiFingerprint.v435.lean
    sed 's/ (log := \.unlogged)//' "$FP/apiFingerprint.lean" >"$DUMPER" ;;
  esac
  LP=$(cd "$WT" && lake env printenv LEAN_PATH)
  LSP=$(cd "$WT" && lake env printenv LEAN_SRC_PATH)
  LEAN=$(cd "$WT" && lake env printenv LEAN_SYSROOT)/bin/lean
}
dump () {  # label out extra-args…
  local label=$1 out=$2; shift 2
  ( cd "$WT" && LEAN_PATH="$LP" LEAN_SRC_PATH="$LSP" /usr/bin/time -l "$LEAN" --run "$DUMPER" \
      --entries --out "$out" "$@" Mathlib ) >"$OUT/$label.dump.log" 2>&1
  printf '%s: %s, %s\n' "$label" "$(grep -o '[0-9.]* real' "$OUT/$label.dump.log")" \
    "$(awk '/maximum resident/ { printf "%.2f GB peak RSS", $1 / 1e9 }' "$OUT/$label.dump.log")" \
    | tee -a "$OUT/times.txt"
}
side base "$BASE"
dump real.base "$OUT/real.base.jsonl"
side head "$HEAD"
dump head "$OUT/head.jsonl"
( cd "$WT" && "$HERE/baseview.sh" "$OUT/base.json" "$OUT/head.json" "$OUT/base" ) \
  | tee "$OUT/baseview.txt"
dump view.base "$OUT/view.base.jsonl" --arts "$OUT/base/arts.json"
python3 "$HERE/p5compare.py" "$OUT/real.base.jsonl" "$OUT/view.base.jsonl" "$OUT/head.jsonl" \
  | tee "$OUT/compare.txt"
