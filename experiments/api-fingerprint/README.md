# API fingerprints: classifying what a mathlib PR changes in the API

The declarations diff in mathlib's PR-summary comment lists the names a PR adds and removes,
and nothing else. This work makes it say what changed about each declaration, name the PR's
overall shape ("deprecations", "moves", "de-duplication", …), and flag what a reviewer should
look at, such as a declaration removed without a deprecation.

It is built as **one Lean tool, `apidiff`**, which reads both sides of a PR from the oleans:
the head's build, and the merge base's environment made from the head's build and Cache's
archives of the modules that differ. The tool is in its own repository,
`leanprover-community/apidiff`, cloned at `../apidiff` beside this checkout. This directory holds
the **prototype** whose behaviour the tool's features port, the probes behind the plan, the
recorded PRs, and the docs. **Nothing here is production code.**

**Demo:** today's section and the prototype's side by side, on 14 merged PRs, in
`demo/demo.html` (open it in a browser). A published copy, older than most of the comparator's
changes, is at <https://claude.ai/artifact/CLUfszpbfj4DXUTxaHkwAi>.

## The docs

Each kind of information has one home. Start with `PLAN.md`, then `STATUS.md`.

| doc | holds |
|---|---|
| `PLAN.md` | **the plan**, the only one: the goal, the decisions and who made them, the steps with their state, open questions, the backlog |
| `STATUS.md` | **the working state**: what waits on whom, the branches and PRs |
| `ARCHITECTURE.md` | **how the tool works**: where it runs, how it reads both sides, the analysis the features fill in, the delta, the rendering. Its commands and build are in apidiff's own `README.md` |
| `DESIGN.md` | **how the prototype works**: every dump field, the hashes, the statement tiers, the change classes, the rendering. The reference for each feature's port |
| `FINDINGS.md` | **the evidence**, dated: phase 1, phase 2 and its measurements, and phase 3, the olean probe and the tool's steps |
| `DEVELOPING.md` | **how to work on it**: the tool's checks, the prototype's tests, recording a fixture, running a case study, gotchas |
| `.claude/CLAUDE.md`, at the repository root | **the rules** for working here: who works on it, commits, and what goes in which of these docs |
| `CLAUDE.local.md`, at the repository root, untracked | **each person's own machine**: its memory and disk, toolchains, worktrees, builds, caches and scratchpads, and questions about them. Each person keeps their own, and never commits it (`.claude/CLAUDE.md`) |
| `HISTORY.md` | **the plans before this one**: the rollout, #99, #101, the Python architecture and PR 0, and why they gave way |
| `IDEAS.md` | **improvements outside the tool** that this work turned up, for Mathlib, Lean or their tooling, which the tool can do without or work around: what each is, why, how the tool does without it, and where it would go. Not a plan: none of it is scheduled |
| `data/case-studies/PR/README.md` | each case study's write-up |

## Files

| file | what it is | role now |
|---|---|---|
| `apiFingerprint.lean` | the prototype's dumper: one JSON line per declaration and per module (`DESIGN.md`, *Fields*). `--entries` imports with `loadExts := false`; `--pp` adds pretty-printed types and needs the full import; `--arts` imports the base view | the prototype |
| `compareApi.py` | the prototype's comparator: puts every difference between two dumps into a change class, names the shape, flags what needs a reviewer | the prototype; the reference for the features |
| `renderDelta.py` | renders the classified delta as the Markdown of the `#### Declarations diff (Lean)` section | the prototype |
| `semhash/` | a Lake package around [`semantic_hash`](https://github.com/mathlib-initiative/semantic_hash): rename-invariant statement and proof hashes. `build.sh TOOLCHAIN DEST` builds one copy per toolchain | the prototype; whether any of it stays is open (`PLAN.md`) |
| `oleanProbe/` | the olean probe (`FINDINGS.md`, *Phase 3*): `oleancheck` grades each constant of the base's oleans in the head's environment, with `--guard`; `fixture/`, one module in two versions, whose rows it must write; `binders.py`, its binder renamings grouped by renaming; `dupbinders/`, the scans for binders that share a name; `partsDiff.lean`, what differs between two builds of a module, part by part (#47077); the scripts for selection, fetching and the base view; results in `oleanProbe/results/`, P4's workflow and run in `oleanProbe/p4/` | the statements feature's starting point |
| `renderProbe/` | step 0's renderer probe, with its hosted-runner workflow and run in `renderProbe/p0/` | record |
| `repoProbe/` | step 8's probes for a repository of its own: `lakeCache.py` plays master's CI and a PR's against a Lake cache service on localhost (probe 2); `downstream.py` runs the tool with the base built in a worktree of the head's clone, on a small project or on Carleson in `p3/`'s workflow, with its run (probe 3); `toolchains.sh` builds the tool at each toolchain given, and `bridges.py` is what it takes at v4.28.0 and v4.29.0 (probe 4). Probe 1 is `leanSidesCheck.py small`'s `downstream` case | step 8's probes |
| `leanRenderCheck.py`, `leanSidesCheck.py`, `leanEngineCheck.py` | the tool's renderer, reading of both sides, and analysis, each against the Python core, byte for byte (`DEVELOPING.md`, *Checks*) | the tool's checks |
| `runPR.sh` | one commit end to end, against its parent or a given base: touched modules, `cache get`, build, dump both sides, compare, render | records fixtures |
| `caseStudy.sh` | any PR, open or merged, as CI would see it: its newest commit that built, against its merge base. Builds `semhash` per toolchain, reads a fork's olean cache, then runs `runPR.sh` | runs case studies |
| `recordCaseStudy.py` | files a `caseStudy.sh` run under `data/case-studies/`, pruned, and starts its write-up | runs case studies |
| `pruneDumps.py` | prunes a pair of dumps to the rows the comparison reads, and refuses if the result classifies any differently | runs case studies |
| `showDecls.py` | a declaration's rows on both sides; with `--flagged`, every item that needs attention and what it refers to | runs case studies |
| `regenFixtures.sh` | re-derives every fixture's and case study's report, Markdown and JSON from its dumps | the prototype's check |
| `redump.sh`, `rebuildDumps.py` | dump every recording again after a dumper change, and check the re-dumps against the recordings (`DEVELOPING.md`, *Dumping the recordings again*) | the prototype |
| `entriesCheck/` | `check.sh WORKTREE [ROOT …]`: dumps two edge-case modules with and without `--entries`, and fails on any difference | the prototype's check |
| `probeExtensions.lean` | reproduces the `loadExts` and declaration-range traps; run it first if anything looks empty | the prototype's check |
| `stepSplit.py` | what steps 2a and 2b would flag on every recording, by `compareApi.py`'s own gates | the prototype's check |
| `renameChains.py` | surveys rename and deprecation chains in every recorded dump, with the comparator's class for each (`FINDINGS.md`, *Rename chains*) | run after recording a rename |
| `proofsTouched.py` | for each recording with proof changes, which lie in a declaration the PR's diff touches (`FINDINGS.md`, *Proofs changed, and the PR's diff*) | run after recording proof changes |
| `shippedCheck.py`, `refactorCheck.py`, `dumpPortCheck.py`, `enginePortCheck.py`, `renderPortCheck.py` | the earlier branches' port checks: #101 against the prototype; PR 0 against master; PR 1's dump against #99, its engine against #101, its rendering against the prototype (`HISTORY.md`) | run after recording a PR, while those branches are references |
| `coreProbe/` | the Python architecture's probe: a compiled core reading Lean's extensions (`HISTORY.md`) | record |
| `layoutBench.py`, `importProbe.lean` | what fields spread over several files cost to read; `loadExts := false` against `true` on a whole environment | record |
| `sweep.sh`, `summarize.py` | run a list of commits through one worktree; fold the reports into one table | record |
| `classifyDiffs.py` | a **negative result**: line-level classification of `git diff` output (`FINDINGS.md`) | record |
| `data/fixtures/` | 14 merged PRs: both dumps (and `semhash` files), report, Markdown and JSON delta; `index.tsv` lists them | the prototype's tests |
| `data/case-studies/` | 26 recordings of 19 PRs, run on demand with `caseStudy.sh`, each with its write-up (`README.md`), pruned dumps and comparison; `index.tsv` lists them | the prototype's tests; the evidence |
| `demo/` | `buildDemo.py demo/demo.html` builds `demo.html` from the fixtures and `template.html` | stays |
| `data/*.jsonl`, `data/sweep-433/`, `data/candidate-commits.txt` | phase 1's two test commits, its sweep of 8 commits, and the 60 candidate commits | record |
| `data/unchecked-attrs.txt` | the 352 registered attributes the dumper does not probe, over all of `Mathlib` | input to the attributes backlog (`PLAN.md`) |

The prototype's tests are in `tests/api_fingerprint/` at the repository root.
