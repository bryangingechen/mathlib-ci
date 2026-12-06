# Status

The working state, as of the date below: what waits on whom, the branches and PRs, and each
person's environment. The plan and the state of each of its steps are in `PLAN.md`, not here.
This file holds the present only: when something changes, edit its line. The commits are the
log.

## Now (2026-12-06)

* **The plan:** step 0 of `PLAN.md` is done, and step 2's tool is built. Its PR to mathlib-ci
  for local runs is open as a draft, #107 (2026-12-03; `PLAN.md`, step 2). Step 8's four
  probes are done, and the tool moves to a repository of its own: its first commit, a copy of
  the package, is made in `../apidiff` and waits for the repository (`PLAN.md`, step 8, 1).
* **The latest case studies**, run with the tool and the prototype: #46828 (2026-12-01),
  #46853 (2026-12-02), #46082 (2026-12-03) and #46981 (2026-12-05), all open PRs from forks;
  #46981 with the olean checker too (`data/case-studies/`).

## Waiting on Bryan

Besides the open questions in `PLAN.md`:
* **The tool's repository**, `leanprover-community/apidiff`: Bryan makes it, empty, and says
  when `main` in `../apidiff`, its one commit `368289f`, can be pushed (`PLAN.md`, step 8, 1).
* **Rules for work in apidiff**, which the docs here guide (`PLAN.md`, *Decisions*, 2026-12-06):
  whether `.claude/CLAUDE.md` gets them: a branch per PR, never a commit on `main`; `lake test`
  before each commit; in apidiff, only its `README.md` and the code's comments as docs.
* **A push:** `7266d60` to `api-fingerprint/core` on the fork.
* **Posting #46828's and #46853's reports** on their PRs. On each a reviewer asked for one
  (the prototype's on #46828, the new diff on #46853); neither is posted.
* **Reads of five write-ups**, not yet confirmed: #45667, #45788, #46167, #46196 and #46082
  (`data/case-studies/PR/README.md`). Their proposals are in `PLAN.md`.
* **A note to #46981's author**, on the two theorems that now bind `Y` twice and the three
  statements that reorder their binders (its write-up, *What the PR does*): whether to post the
  draft shown to Bryan on 2026-12-05. The PR's third commit, `49a3b6f6bf8c` ("fix"), fixes the
  two named arguments in `Counterexamples` and neither of those.
* **The linter for binders that share a name** (`IDEAS.md`): whether to draft it on a local
  mathlib4 branch, with the 107 declarations it would flag fixed.
* **#46981's scratchpad** (`/private/tmp/claude-501/s/690330082179/scratchpad/`, 1.5 GB):
  whether it can go, now that the checker's steps on #46981 are done (*Environment*).
  `apidiff run --base-commit` makes its base view again; `arch-master`'s build stays.
* **Closing mathlib-ci #99, #101 and #107** (`PLAN.md`, *Decisions*, 2026-12-06): Bryan closes
  them. Closing #99 bears on kim-em's #83, which `mt` on #99 would have replaced: whether to say
  so on #83.
* **Branches that can go**, each on Bryan's yes: `ci-dev/api-arch-probe`, to be deleted once
  Bryan agrees; `ci-dev/api-render-timing`, which no decision keeps; the local
  `api-fingerprint/dumper-full` and `ci-dev/api-comparator-timing`; mathlib4's four dry-run
  branches, kept while #99 is reviewed; `api-fingerprint/tool` on mathlib-ci, once #107 is
  closed, since the fork keeps it.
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
| `api-fingerprint/tool` | `.worktrees/api-tool` | the tool (`PLAN.md`, step 2), from master `b712eb8`, and its history | on the fork, where it stays (2026-12-06); pushed but for `319518b`, mathlib-ci #107, draft. Its `scripts/pr_summary/apidiff/` has an untracked, ignored `lean-toolchain` (v4.37.0-rc1) for building there |
| `api-fingerprint/core` | `.worktrees/api-core` | PR 1, the Python core: the reference for the tool's ports | on the fork but for `7266d60`; not to be opened |
| `api-fingerprint/refactor` | `.worktrees/api-refactor` | PR 0 | on the fork; held (`PLAN.md`, *Decisions*) |
| `api-fingerprint/dumper` | `.worktrees/api-dumper` | step 2a's dumper | pushed; mathlib-ci #99, open |
| `api-fingerprint/comparator` | `.worktrees/api-comparator` | step 2a's comparator | pushed; mathlib-ci #101, draft |
| `api-fingerprint/hasher` | `.worktrees/api-hasher` | step 2b's compiled hasher | pushed, no PR; kept for the bump path |
| `api-fingerprint/dumper-full` | none | the dumper before the 2a/2b split | local; kept for now (2026-11-12) |
| `ci-dev/api-olean-timing` | `.worktrees/olean-timing-ci` | P4's timing workflow | pushed; kept (2026-11-27) |
| `ci-dev/api-refactor-timing` | `.worktrees/refactor-timing-ci` | PR 0's timing workflow | pushed; kept (2026-11-27) |
| `ci-dev/api-render-timing` | `.worktrees/render-timing-ci` | step 0's timing workflow | pushed |
| `ci-dev/api-arch-probe` | `.worktrees/arch-probe-ci` | the architecture probe's timing | pushed |
| `ci-dev/api-comparator-timing` | none | #101's timing workflow, the model for timing a comparison | local |
| `ci-dev/api-downstream-timing` | `.worktrees/downstream-timing-ci` | step 8's probe 3, the tool on Carleson | pushed, from `api-fingerprint/tool`; run 47662572884 |

*Pushed* is to mathlib-ci. *On the fork* is to Bryan's public fork, `bryangingechen/mathlib-ci`
(remote `fork` in Bryan's checkout), made 2026-12-03 to share the branches with adomani; it
holds those four and `master`. `.worktrees/fix-related-prs-empty-graphql` is not this work's.
Bryan's local `master` is behind, at `b4e1aba`; `origin/master` was last fetched at `d843feb`
(2026-12-03).

In apidiff (Bryan's `../apidiff`): `main`, its one commit `368289f`, not pushed, since the
repository does not exist yet; `origin` names it. Git's identity is set in its `.git/config`, as
here. An untracked, ignored `lean-toolchain` (v4.37.0-rc2) is for building there.

In mathlib4 (Bryan's `../mathlib4`): `fix-add-deprecations` (above), in
`../mathlib4/.worktrees/fix-add-deprecations`; the dry-run branches `ci-api-dump-2a-dry-run`,
`ci-api-dump-2b-nov-dry-run`, `ci-api-dump-2b-dry-run` and `ci-api-jsonl-dry-run`, pushed, which
#99's and #45710's descriptions link.

## Environment

One subsection per person, and each edits only their own.

### Bryan's laptop

* **Git over SSH fails from Claude Code's process** (2026-12-03): the key file that
  `~/.ssh/config` names for github.com cannot be read from it, even outside the sandbox. Fetch
  and push over HTTPS with `gh`'s token: `git -c credential.helper= -c
  credential.helper='!gh auth git-credential' push
  https://github.com/leanprover-community/mathlib-ci.git BRANCH`.
* **Toolchains** in `~/.elan`: v4.21.0-rc3, v4.28.0, v4.29.0, v4.33.0-rc2, v4.34.0-rc2,
  v4.34.1, v4.35.0-rc3, v4.35.0-rc4, v4.36.0-rc1, v4.36.0-rc2, v4.36.0, v4.37.0-rc1,
  v4.37.0-rc2.
* **mathlib4 worktrees** under this repository's `.worktrees/`. Check `git log -1` in one before
  using it, and remove one with `git -C ../mathlib4 worktree remove --force PATH`.

  | worktree | at | `.lake/build` |
  |---|---|---|
  | `api-probe` | `b1a7aaf280d`, #46064's head, v4.36.0-rc2 | removed; `lake exe cache get` restores it |
  | `arch-master` | `49a3b6f6bf8`, #46981's head, v4.37.0-rc2 | all of `Mathlib`, 6.9 GB |
  | `arch-probe` | `724f52a7e07`, the test dump's commit | removed |
  | `refactor-testdump` | `079459b1486`, v4.36.0-rc2 | removed |

  `../mathlib4/ci-tools` is a detached worktree of this repository at `b286c7e`, for editing the
  Lean files (`DEVELOPING.md`).
* **Data kept for the checks.** `~/.cache/mathlib-api-fingerprint/` (1.0 GB) holds `semhash`
  builds for v4.35.0-rc4, v4.36.0-rc1, v4.36.0-rc2, v4.36.0, v4.37.0-rc1 and v4.37.0-rc2, the
  2b dry runs' dumps of all of `Mathlib` (`full-dumps/`), and `base-commit/`, the references
  for the base from a commit (`DEVELOPING.md`, *Checks*), and `reorder/`, the bases' `.olean`s
  of the modules with #45083's, #46853's and #46064's reorders (`FINDINGS.md`, *Reorders, renamed
  or not*). One session's scratchpad remains,
  `/private/tmp/claude-501/s/690330082179/scratchpad/` (#46981: archives in `mcache`, the base
  view and index in `work89`, the prototype's full dumps in `out89`, scripts; 1.5 GB). The
  checker's runs on #46981 read `work89` with `arch-master` (`PLAN.md`, step 4, *Binder names
  and reorders*, 1 and 2, both done); whether it can go waits on Bryan. The archives can be
  downloaded again.
* **Gone**, with their scratchpads: the first olean session's snapshots and `mcache` (the six
  probed recordings' archives), P5's `mcache44270` and `pair44270`, and step 2's full core
  dumps; and #46828's, #46853's and #46082's archives, with the copy of the tool and the core
  dumper built for #46082. So `leanSidesCheck.py recordings` and `leanEngineCheck.py
  recordings` and `pair44270` need their snapshots made again (`oleanProbe/sides.sh`,
  `oleanProbe/p5pair.sh`) before they can run; the `small` checks need nothing. The tool is
  built in `.worktrees/api-tool` at `319518b`, and in `../apidiff` at `368289f`.
* **Disk:** 16 GB free on 2026-12-05. The laptop has 16 GB of
  memory, and the tool's two imports of `Mathlib` reach about 6 GB, so it pages when other
  programs hold swap; check both before a batch of runs. `~/.cache/mathlib` (0.7 GB) is shared
  with other mathlib work.

### adomani's machine

Not recorded yet.
