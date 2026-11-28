# API fingerprints: classifying what a mathlib PR changes in the API

Prototype and findings. **Nothing here is production code**; it is being ported into
mathlib's CI step by step.

The declarations diff in mathlib's PR-summary comment lists names added and removed, and
nothing else. This prototype dumps a per-declaration **API fingerprint** on each side of a PR:
kind, type hash, attributes, docstring, deprecation, translation provenance and more. Comparing
the two dumps labels every change and names the PR's overall shape ("deprecation removal",
"deprecations", "moves", "de-duplication", …). It also flags policy problems, such as a
declaration removed without a deprecation, or a statement that changed under a surviving name.

It started as a narrower question: could CI confirm that a `to_dual` / `to_additive`
de-duplication PR changes nothing in the API?

**Demo:** today's section and the proposed one side by side, on 14 merged PRs. It is in
`demo/demo.html` (open it in a browser) and published at
<https://claude.ai/artifact/CLUfszpbfj4DXUTxaHkwAi>.

**Status:** step 1 of the rollout, JSONL in place of `decls.txt` with no visible change, has
shipped. Steps 2 to 5 are to be rebuilt on the architecture plan of 2026-11-19
(`ARCHITECTURE.md`), starting with a probe in a later session. Where the work stands is in
`STATUS.md`.

## Where to read next

| doc | read it for |
|---|---|
| `ARCHITECTURE.md` | **the architecture plan** (2026-11-19, proposed): dump, analysis and rendering as stages meeting in two file formats; a file per process; analysis as Explain then Compare; features; where today's code goes; the rework's order; the handoff |
| `OLEAN_PLAN.md` | **statements graded from the base's oleans** (2026-11-27, proposed): an outside checker's design, the probe that tests it on our recordings, the decisions it leads to, and a sketch of the build |
| `CI_INTEGRATION.md` | **the pipeline and the rollout**: where this plugs into mathlib's CI, the rollout steps, cost, open questions. Its *What ships* and step 2's list of PRs give way to `ARCHITECTURE.md` once that is agreed |
| `DESIGN.md` | **how it works now**: every dump field, the import modes, the hashes, the statement tiers, the change classes, rendering, known limits |
| `FINDINGS.md` | **the evidence**: both phases of the experiment, the sweep, the 14 fixtures, the #38489 miss, all measurements |
| `DEVELOPING.md` | **how to work on it**: editing the Lean files, tests, recording a fixture, running a case study, checks after a toolchain bump, gotchas |
| `STATUS.md` | **where it stands**: the to-do list, a short log, the local environment |

## Files

| file | what it is | in production |
|---|---|---|
| `apiFingerprint.lean` | the dumper: one JSON line per declaration and per module (`DESIGN.md`, *Fields*). `--entries` imports with `loadExts := false`; `--pp` adds pretty-printed types and needs the full import | `--entries` merges into `dumpReasonableDecls.lean` (steps 1, 2a and 2b); `--pp` maybe a separate script (step 3); the rest stays here as the reference for `entriesCheck/` |
| `compareApi.py` | the comparator: puts every difference between two dumps into a change class, names the shape, flags what needs a reviewer | `scripts/pr_summary/` (step 2a) |
| `renderDelta.py` | renders the classified delta as the Markdown of the `#### Declarations diff (Lean)` section | `scripts/pr_summary/` (step 2a) |
| `semhash/` | a small Lake package around [`semantic_hash`](https://github.com/mathlib-initiative/semantic_hash): rename-invariant statement and proof hashes. `build.sh TOOLCHAIN DEST` builds one copy per toolchain | upstreamed into `semantic_hash` (step 4) |
| `oleanProbe/` | `OLEAN_PLAN.md`'s probe: `oleancheck` reads the base's public `.olean`s and grades each constant against the head's in the head's environment; `probe.sh WT LABEL CACHE_REPO SCRATCH` runs it on a recording, with the scripts around it. Results in `oleanProbe/results/`; P4's workflow and the base's hash list in `oleanProbe/p4/` | probe only |
| `entriesCheck/` | `check.sh WORKTREE [ROOT …]`: dumps two edge-case modules with and without `--entries`, and fails on any difference | this repository's smoke check |
| `runPR.sh` | one commit end to end, against its parent or a given base: touched modules, `cache get`, build, dump both sides, compare, render | stays: records fixtures |
| `caseStudy.sh` | any PR, open or merged, as CI would see it: its newest commit that built, against its merge base. Builds `semhash` per toolchain, reads a fork's olean cache, then runs `runPR.sh` | stays: runs case studies |
| `recordCaseStudy.py` | files a `caseStudy.sh` run under `data/case-studies/`, pruned, and starts its write-up | stays |
| `pruneDumps.py` | prunes a pair of dumps to the rows the comparison reads, and refuses if the result classifies any differently | stays |
| `showDecls.py` | a declaration's rows on both sides; with `--flagged`, every item that needs attention and what it refers to | stays |
| `regenFixtures.sh` | re-derives every fixture's and case study's report, Markdown and JSON from its dumps | stays |
| `data/fixtures/` | 14 real PRs: both dumps (and `semhash` files), report, Markdown and JSON delta; `index.tsv` lists them | `tests/api_fingerprint/fixtures/` (step 5) |
| `data/case-studies/` | PRs run on demand with `caseStudy.sh`, each in a directory with its write-up (`README.md`), its pruned dumps and the comparison; `index.tsv` lists them | record |
| `demo/` | `buildDemo.py demo/demo.html` builds `demo.html` from the fixtures and `template.html` | stays |
| `probeExtensions.lean` | reproduces the `loadExts` and declaration-range traps; run it first if anything looks empty | stays |
| `importProbe.lean` | times `loadExts := false` against `true` on a whole environment | record |
| `stepSplit.py` | what steps 2a and 2b would flag on every fixture and case study, against every field, each compared on that step's fields by `compareApi.py`'s own gates (`FINDINGS.md`, *Step 2 without the structural hashes*) | stays here, as the check that a gate change moves no recording's flags unnoticed |
| `renameChains.py` | surveys rename and deprecation chains in every recorded dump: for each name whose meaning changed, where it points and where its old statement went, grouped into patterns with the comparator's class for each (`FINDINGS.md`, *Rename chains*) | stays |
| `layoutBench.py` | `layoutBench.py DUMP WORKDIR`: what reading a dump costs with its fields spread over several files and joined by name, a file per process against a file per field (`FINDINGS.md`, *Fields spread over several files*) | record |
| `sweep.sh`, `summarize.py` | run a list of commits through one worktree; fold the reports into one table | record |
| `classifyDiffs.py` | a **negative result**: line-level classification of `git diff` output (`FINDINGS.md`) | record |
| `data/*.jsonl` | dumps for both sides of phase 1's two test commits | record |
| `data/sweep-433/` | phase 1's sweep: 8 commits on v4.33.0-rc2, per-commit reports and a summary table | record |
| `data/candidate-commits.txt` | 60 historical "use `to_dual` / `to_additive`" commits | record |
| `data/unchecked-attrs.txt` | the 352 registered attributes the dumper does not probe, over all of `Mathlib` | input to the attribute triage (`CI_INTEGRATION.md`, *Open questions*) |

The comparator's tests are in `tests/api_fingerprint/` at the repository root.
