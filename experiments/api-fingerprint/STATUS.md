# Status

The working state, as of the date below: what waits on whom, and the branches and PRs. Each
person's own machine is in their untracked `CLAUDE.local.md` (`.claude/CLAUDE.md`). The plan
and the state of each of its steps are in `PLAN.md`, not here. This file holds the present
only: when something changes, edit its line. The commits are the log.

## Now (2026-12-06)

* **The plan:** step 0 of `PLAN.md` is done, and step 2's tool is built. Step 8's four probes
  are done, and the tool is now in a repository of its own, `leanprover-community/apidiff`,
  private for now: its first commit is pushed and passes its CI (`PLAN.md`, step 8, 1).
  mathlib-ci #99, #101 and #107 are closed (2026-12-06). Step 8, 2, apidiff's first PR, its
  end-to-end tests, is apidiff #1, opened 2026-12-06; its CI passes.
* **The checks still read `.worktrees/api-tool`,** the same code as apidiff's first commit, and
  see no change made in `../apidiff` until step 8, 9 points them there (`DEVELOPING.md`,
  *Checks*).
* **The latest case studies**, run with the tool and the prototype: #46828 (2026-12-01),
  #46853 (2026-12-02), #46082 (2026-12-03), #46981 (2026-12-05) and #47077 (2026-12-07), all
  open PRs from forks; #46981 with the olean checker too, and #47077 with each part of its
  oleans compared (`data/case-studies/`).

## Waiting on Bryan

Besides the open questions in `PLAN.md`:
* **apidiff #1**, the end-to-end tests (`PLAN.md`, step 8, 2): a review and the merge, then
  the tag `v0.1.0`.
* **Posting #46828's, #46853's and #47077's reports** on their PRs. On each a reviewer asked
  for one (the prototype's on #46828, the new diff on #46853 and #47077); none is posted.
* **Reads of five write-ups**, not yet confirmed: #45667, #45788, #46167, #46196 and #46082
  (`data/case-studies/PR/README.md`). Their proposals are in `PLAN.md`.
* **A note to #46981's author**, on the three statements that reorder their binders (its
  write-up, *What the PR does*): whether to post the draft shown to Bryan on 2026-12-05, less
  its part on the two theorems that bound `Y` twice. The PR's fourth commit, `71aaf321371`
  ("fix", 2026-12-06), stopped those binding `Y` twice. The reorders are still at its head,
  `2a4ecc29ddb` (2026-12-07).
* **The linter for binders that share a name** (`IDEAS.md`): whether to draft it on a local
  mathlib4 branch, with the 107 declarations it would flag fixed.
* **kim-em's #83**, which `mt` on #99 would have replaced: whether to say on it that #99 is
  closed (2026-12-06).
* **Branches that can go later**, each on Bryan's yes: `.worktrees/api-tool`, once the checks
  use `../apidiff` (`PLAN.md`, step 8, 9), the branch staying on the fork; mathlib4's four
  dry-run branches, which #45710's description links; `condExpL1_congr_ae-hm-once` and
  `.worktrees/condexp-hm`, now that #47078 is merged.
* **`fix-add-deprecations`** (mathlib4, local, `7dee693956d`, rebased 2026-11-18): fixes to
  `add_deprecations.sh` from #45735. A read of the diff, then the push and the PR, whose title
  and body are in `../mathlib4/HANDOFF-add-deprecations.md`. A reviewer asked on #45788
  (2026-11-12) for it to be run there; not answered.
* **Questions for the outside checker's author** (`FINDINGS.md`, *The outside checker, as
  described*), if Bryan wants to ask them.

## Waiting on adomani

Nothing yet.

## Waiting on others

* **The end of `decls.txt`** (`PLAN.md`, step 5): no open PR's merge base may predate mathlib4
  #45710 (2026-11-11), around 2027-02-09.

## Branches and PRs

In this repository. *Where* and *local* are Bryan's checkout, with worktrees under
`.worktrees/` (`/.worktrees/` is in `.git/info/exclude`):

| branch | where | what | state |
|---|---|---|---|
| `prototype/api-fingerprint` | the main checkout | the prototype, the probes, the recordings, these docs | on the fork |
| `api-fingerprint/tool` | `.worktrees/api-tool` | the tool (`PLAN.md`, step 2), from master `b712eb8`, and its history | on the fork, where it stays (2026-12-06); mathlib-ci #107 closed, and the branch deleted there |
| `api-fingerprint/core` | `.worktrees/api-core` | PR 1, the Python core: the reference for the tool's ports | on the fork; not to be opened |
| `api-fingerprint/refactor` | `.worktrees/api-refactor` | PR 0 | on the fork; held (`PLAN.md`, *Decisions*) |
| `api-fingerprint/dumper` | `.worktrees/api-dumper` | step 2a's dumper | on the fork; mathlib-ci #99, closed |
| `api-fingerprint/comparator` | `.worktrees/api-comparator` | step 2a's comparator | on the fork; mathlib-ci #101, closed |
| `api-fingerprint/hasher` | `.worktrees/api-hasher` | step 2b's compiled hasher | on the fork, no PR; kept for the bump path |
| `ci-dev/api-olean-timing` | `.worktrees/olean-timing-ci` | P4's timing workflow | pushed; kept (2026-11-27) |
| `ci-dev/api-refactor-timing` | `.worktrees/refactor-timing-ci` | PR 0's timing workflow | pushed; kept (2026-11-27) |
| `ci-dev/api-downstream-timing` | `.worktrees/downstream-timing-ci` | step 8's probe 3, the tool on Carleson | pushed, from `api-fingerprint/tool`; run 47662572884 |

*Pushed* is to mathlib-ci. *On the fork* is to Bryan's public fork, `bryangingechen/mathlib-ci`
(remote `fork` in Bryan's checkout), made 2026-12-03 to share the branches with adomani; it
holds those seven and `master`, and mathlib-ci only the three timing branches.
`.worktrees/fix-related-prs-empty-graphql` is not this work's.

In apidiff (`leanprover-community/apidiff`, private for now; Bryan's clone is `../apidiff`):
`main`, its one commit `368289f`, pushed 2026-12-06; `end-to-end-tests`, one commit from it,
`46e7062`, pushed 2026-12-06: apidiff #1, for step 8, 2.

In mathlib4 (Bryan's `../mathlib4`): `fix-add-deprecations` (above), in
`../mathlib4/.worktrees/fix-add-deprecations`; the dry-run branches `ci-api-dump-2a-dry-run`,
`ci-api-dump-2b-nov-dry-run`, `ci-api-dump-2b-dry-run` and `ci-api-jsonl-dry-run`, pushed, which
#99's and #45710's descriptions link.
`condExpL1_congr_ae-hm-once`, in this repository's `.worktrees/condexp-hm`, on Bryan's fork
`bryangingechen/mathlib4`: mathlib4 #47078, which binds `condExpL1_congr_ae`'s `hm` once
(`FINDINGS.md`, *What the binders that share a name are*), merged by bors as `59f11b8`
(2026-12-07).
