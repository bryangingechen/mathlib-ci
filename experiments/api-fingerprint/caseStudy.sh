#!/bin/bash
# Run the comparison on a mathlib PR, open or not, as CI would see it.
#
#   caseStudy.sh PR WORKTREE OUTDIR [SHA]
#
# SHA is the PR's head side. It defaults to the newest commit on the PR whose CI `Build` job
# succeeded, so that its oleans are in the cache and nothing needs fixing first. The base
# side is SHA's merge base with master, which is what CI compares against. Both are fetched
# over HTTPS into WORKTREE's repository, without creating any refs, and `runPR.sh` then
# drives WORKTREE as it does for a merged commit: see that script for WORKTREE and for the
# outputs, OUTDIR/LABEL.*. LABEL is the PR number unless set in the environment.
#
# Also writes OUTDIR/LABEL.meta.json: the PR, both commits, the toolchain and the timing.
# `recordCaseStudy.py` reads it.
#
# `semhash` is built for SHA's toolchain on first use, under SEMHASH_DIR (default
# ~/.cache/mathlib-api-fingerprint), and reused after that. Set SEMHASH to use another
# build, or SEMHASH=none to go without, in which case a declaration that only mentions a
# renamed constant reads as changed. The olean cache is read from the PR's own repository
# (CACHE_REPO, which defaults to it), because that is where CI files a fork PR's oleans.
#
# Needs an authenticated `gh` and `jq`.
set -euo pipefail
export PATH="$HOME/.elan/bin:$PATH"
REPO=leanprover-community/mathlib4
URL=https://github.com/$REPO.git
if [ $# -lt 3 ]; then awk 'NR > 1 && /^#/ { sub(/^# ?/, ""); print; next } NR > 1 { exit }' "$0"; exit 2; fi
PR=$1; WT=$2; OUT=$3; SHA=${4:-}; LABEL=${LABEL:-$PR}
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
say () { echo "caseStudy: $*" >&2; }

pr=$(gh pr view "$PR" -R "$REPO" --json number,title,url,state,author,headRepository,headRepositoryOwner,commits)
head_repo=$(jq -r 'if .headRepository then "\(.headRepositoryOwner.login)/\(.headRepository.name)" else "" end' <<<"$pr")

# The CI job is `ci / Build` on a branch of mathlib4 itself and `ci (fork) / Build` on a fork.
built () {  # SHA -> 0 iff some run of its Build job succeeded
  [ "$(gh api "repos/$REPO/commits/$1/check-runs?per_page=100" --jq \
    '[.check_runs[] | select(.name | test("^ci( \\(fork\\))? / Build$")) | .conclusion] | any(. == "success")')" = true ]
}
picked=given
if [ -z "$SHA" ]; then
  picked="newest commit whose Build succeeded"
  for c in $(jq -r '.commits | reverse | .[].oid' <<<"$pr"); do
    if built "$c"; then SHA=$c; break; fi
    say "skipping ${c:0:12}: its Build did not succeed"
  done
  [ -n "$SHA" ] || { say "no commit on #$PR has a successful Build"; exit 1; }
fi

git -C "$WT" fetch -q "$URL" master
master=$(git -C "$WT" rev-parse FETCH_HEAD)
git -C "$WT" fetch -q "$URL" "refs/pull/$PR/head"
# A SHA from before a force-push is no longer reachable from the PR's head.
git -C "$WT" cat-file -e "$SHA^{commit}" 2>/dev/null || git -C "$WT" fetch -q "$URL" "$SHA"
SHA=$(git -C "$WT" rev-parse --verify "$SHA^{commit}")
BASE=$(git -C "$WT" merge-base "$SHA" "$master")

tc=$(git -C "$WT" show "$SHA:lean-toolchain"); tc=${tc#leanprover/lean4:}
tc_base=$(git -C "$WT" show "$BASE:lean-toolchain"); tc_base=${tc_base#leanprover/lean4:}
if [ "${SEMHASH:-}" = none ]; then
  SEMHASH=
elif [ -z "${SEMHASH:-}" ]; then
  if [ "$tc" != "$tc_base" ]; then
    say "the base is on $tc_base and the head on $tc, but one semhash build reads one toolchain;"
    say "set SEMHASH=none to run without it"
    exit 1
  fi
  # One build per toolchain and per version of the hasher: hashes from different builds
  # are not comparable.
  key=$(cat "$HERE/semhash/lakefile.toml" "$HERE/semhash/Main.lean" | shasum | cut -c1-8)
  dir=${SEMHASH_DIR:-${XDG_CACHE_HOME:-$HOME/.cache}/mathlib-api-fingerprint}/semhash-$tc-$key
  SEMHASH=$dir/.lake/build/bin/semhash
  if [ ! -x "$SEMHASH" ]; then
    say "building semhash for $tc in $dir"
    "$HERE/semhash/build.sh" "$tc" "$dir" >/dev/null
  fi
fi
CACHE_REPO=${CACHE_REPO-$head_repo}

say "#$PR at ${SHA:0:12} ($picked) against its merge base ${BASE:0:12}, on $tc"
mkdir -p "$OUT"
t0=$(date +%s)
status=0
line=$(BASE=$BASE SEMHASH=$SEMHASH CACHE_REPO=$CACHE_REPO \
  "$HERE/runPR.sh" "$WT" "$OUT" "$SHA" "$LABEL") || status=$?
echo "$line"

jq -n --argjson pr "$pr" --arg label "$LABEL" --arg sha "$SHA" --arg base "$BASE" \
  --arg date "$(git -C "$WT" log -1 --format=%cs "$SHA")" \
  --arg base_date "$(git -C "$WT" log -1 --format=%cs "$BASE")" \
  --arg toolchain "$tc" --arg picked "$picked" --arg cache_repo "$CACHE_REPO" \
  --arg semhash "$SEMHASH" --arg head_repo "$head_repo" --arg result "$line" --argjson seconds $(( $(date +%s) - t0 )) \
  --argjson status "$status" '{
    label: $label, pr: $pr.number, title: $pr.title, url: $pr.url, state: $pr.state,
    author: $pr.author.login, head_repo: $head_repo,
    sha: $sha, picked: $picked, base: $base, date: $date, base_date: $base_date,
    toolchain: $toolchain, cache_repo: $cache_repo, semhash: ($semhash != ""),
    result: $result, status: $status, seconds: $seconds}' >"$OUT/$LABEL.meta.json"
exit "$status"
