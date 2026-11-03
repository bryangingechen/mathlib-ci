#!/bin/bash
# Fingerprint both sides of one mathlib commit and compare them.
#
#   runPR.sh WORKTREE OUTDIR SHA [LABEL]
#
# WORKTREE is a detached mathlib4 worktree whose toolchain matches SHA; it is checked out
# at BASE and then at SHA. The roots dumped on each side are the `Mathlib/` modules the
# commit touches that exist on that side -- modified and deleted ones on the base side,
# modified and added ones on the head side -- so a deleted deprecated module still gets its
# record. CI would dump all of `Mathlib` instead; restricting to the touched modules keeps a
# fixture to a few minutes and loses nothing a name-level comparison needs, but see
# DEVELOPING.md, *Recording a fixture*, for what it can miss.
#
# Writes OUTDIR/LABEL.{base,head}.jsonl, LABEL.report.txt, LABEL.md, LABEL.json and
# LABEL.log. LABEL defaults to the short SHA.
#
# Optional settings, from the environment:
#   BASE         the base side; defaults to SHA^. For an open PR, the merge base of SHA with
#                master, which is what CI compares against. `caseStudy.sh` sets it.
#   SEMHASH      a built `semhash` executable (see `semhash/`). Each side then also gets
#                LABEL.{base,head}.sem.jsonl, and the comparison uses them.
#   CACHE_REPO   OWNER/REPO whose olean cache to read, passed to `cache get --repo`. The cache
#                files a fork PR's oleans under the fork; without this, `cache get` looks
#                under the worktree's own `origin` and finds nothing.
#   ALLOW_BUILD  build a side even when more than MAX_UNCACHED (default 100) of its files
#                are missing from the cache; see below.
set -uo pipefail
export PATH="$HOME/.elan/bin:$PATH"
WT=$1; OUT=$2; SHA=$3; LABEL=${4:-${SHA:0:12}}; BASE=${BASE:-$SHA^}
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
FP=$HERE/apiFingerprint.lean; CMP=$HERE/compareApi.py
mkdir -p "$OUT"; LOG=$OUT/$LABEL.log; : >"$LOG"

# `--no-renames`: a moved file is a deletion plus an addition, which is what each side sees.
changed=$(git -C "$WT" diff --no-renames --name-status "$BASE" "$SHA" -- 'Mathlib/**.lean')
mods_for () {  # status letters to keep -> module names
  awk -v keep="$1" 'index(keep, $1) { f = $2; sub(/\.lean$/, "", f); gsub("/", ".", f); print f }' \
    <<<"$changed"
}
base_mods=(); head_mods=()
read -ra base_mods <<<"$(mods_for MD | tr '\n' ' ')"
read -ra head_mods <<<"$(mods_for MA | tr '\n' ' ')"

dump_side () {  # side ref mods...
  local side=$1 ref=$2; shift 2
  local mods=() files=()
  [ $# -gt 0 ] && mods=("$@")
  [ ${#mods[@]} -eq 0 ] && { : >"$OUT/$LABEL.$side.jsonl"; return 0; }
  for m in "${mods[@]}"; do files+=("${m//.//}.lean"); done
  echo "== $side at $ref: ${#mods[@]} modules" >>"$LOG"
  git -C "$WT" checkout --detach -q "$ref" 2>>"$LOG" || { echo "checkout"; return 1; }
  # A commit inside a bors batch was never built by CI, so its oleans are not in the cache and
  # `lake build` would compile thousands of modules (18 minutes for #44826's head). Skip a
  # commit missing more than MAX_UNCACHED files unless ALLOW_BUILD is set. A few misses are
  # normal and cheap: the touched modules themselves sometimes need rebuilding. The count
  # comes from `cache get`'s "N file(s) were not found in ..." line, whose ending varies.
  local cachelog missing
  cachelog=$(cd "$WT" && lake exe cache ${CACHE_REPO:+"--repo=$CACHE_REPO"} get "${files[@]}" 2>&1)
  printf '%s\n' "$cachelog" >>"$LOG"
  missing=$(grep -o '[0-9]* file(s) were not found in' <<<"$cachelog" | head -1 | cut -d' ' -f1)
  if [ "${missing:-0}" -gt "${MAX_UNCACHED:-100}" ] && [ -z "${ALLOW_BUILD:-}" ]; then
    echo "$missing files uncached at $ref (a bors-batch intermediate, or a fork PR without" \
      "CACHE_REPO? ALLOW_BUILD=1 builds it)"
    return 1
  fi
  ( cd "$WT" && lake build "${mods[@]}" ) >>"$LOG" 2>&1 || { echo "build"; return 1; }
  ( cd "$WT" && lake env lean --run "$FP" --out "$OUT/$LABEL.$side.jsonl" --pp --exact "${mods[@]}" ) \
    >>"$LOG" 2>&1 || { echo "dump"; return 1; }
  if [ -n "${SEMHASH:-}" ]; then
    # From inside the worktree: `semantic_hash` finds its sysroot by running `lean`, and
    # outside a Lake project elan has no toolchain to resolve that to.
    ( cd "$WT" && "$SEMHASH" --dir . --out "$OUT/$LABEL.$side.sem.jsonl" --exact "${mods[@]}" ) \
      >>"$LOG" 2>&1 || { echo "semhash"; return 1; }
  fi
}

t0=$(date +%s)
# `${a[@]+"${a[@]}"}`: bash 3.2 (macOS) calls an empty array unbound under `set -u`, and a
# PR that only deletes files has no head-side modules at all.
if ! err=$(dump_side base "$BASE" ${base_mods[@]+"${base_mods[@]}"}) || \
   ! err=$(dump_side head "$SHA" ${head_mods[@]+"${head_mods[@]}"}); then
  printf '%s\tERR\t%s failed (see %s)\n' "$LABEL" "$err" "$LOG"
  exit 1
fi
sem=()
[ -s "$OUT/$LABEL.base.sem.jsonl" ] && sem=(--sem "$OUT/$LABEL.base.sem.jsonl" "$OUT/$LABEL.head.sem.jsonl")
python3 "$CMP" "$OUT/$LABEL.base.jsonl" "$OUT/$LABEL.head.jsonl" ${sem[@]+"${sem[@]}"} \
  --markdown "$OUT/$LABEL.md" --json "$OUT/$LABEL.json" --sha "$(git -C "$WT" rev-parse "$SHA")" \
  --date "$(git -C "$WT" log -1 --format=%cs "$SHA")" >"$OUT/$LABEL.report.txt" 2>&1
printf '%s\t%s\t%ds\t%s/%s modules\n' "$LABEL" \
  "$(grep -m1 '^SHAPE' "$OUT/$LABEL.report.txt" | sed 's/^SHAPE: //')" \
  "$(( $(date +%s) - t0 ))" "${#base_mods[@]}" "${#head_mods[@]}"
