# Case study: #47077, `chore: omit redundant `omit`'s`

| | |
|---|---|
| PR | [#47077](https://github.com/leanprover-community/mathlib4/pull/47077), by felixpernegger, from a fork; open, labelled `tech debt` |
| head | `6cff1e41764b` (2026-12-07), a merge of master and the newest commit whose `Build` succeeded. The first commit's `Build` was cancelled |
| base | `6ab08a033f29` (2026-12-07), its merge base with master, master's head when it was merged (#41524) |
| toolchain | v4.37.0-rc2 on both sides |
| size | 40 modules of `Mathlib`; +34 −70 lines |
| prototype | 321 s with `caseStudy.sh 47077 WORKTREE OUTDIR`, on 2026-12-07; 2,835 declarations on each side, in the 40 modules; 3.35 GB peak RSS |
| Lean tool | `apidiff run --base-commit` of apidiff's `368289f` (`46e7062` adds only tests), built for v4.37.0-rc2; in the same worktree, the same day |
| parts | `oleanProbe/partsDiff.lean`, on the base view that the tool's run fetched (`WORK/base`) and the head's build, for the 24 modules whose files differ |

Run at Bryan's request (2026-12-07), by the prototype and the tool as #46981 was. The olean
checker had nothing to grade, since no module's public `.olean` differs, so each part of the 24
modules whose files differ was compared instead (*What differs in the 24*). A reviewer,
grunweg, asked on the PR (21:34Z): "@bryangingechen Can the new declarations diff help here?"

The description: "This PR removes (hopefully) all `omit (in)` that are actually redundant, i.e.
if we remove them the declaration dont get them anyways. I realize this is kind of hard to
review, but note the unused arguments linter would (almost always) fire for nonredundant
`omit`'s." The first commit, `5d6ab1e4d212`, was pushed at 20:07Z, and the second, a merge of
master, a minute later. CI's regex diff says "No declarations were harmed in the making of this
PR!", and its Lean section "unavailable" (*The base*). The benchmark bot found no significant
change.

## What the PR does

* **It changes 64 `omit` commands**, and nothing else. 30 go, and 34 are trimmed to fewer
  variables. 58 are `omit … in`, for the one declaration after them: 37 theorems, 9 definitions,
  11 instances and an `abbrev`. 6 last to the end of their section.
* **A trim keeps the variables whose omission leaves the others out.** An instance-implicit
  section variable goes into a declaration only if every variable its type mentions does, so
  `omit [LinearOrder β] in` already leaves out `[IsStrictOrderedRing β]`, and the PR drops
  the second.
* **An `omit` that goes was redundant when its variable would not be included anyway.** Lean
  picks section variables in two ways (`withHeaderSecVars` and `withUsed`,
  `Lean/Elab/MutualDef.lean`, v4.37.0-rc2). A theorem takes those its header mentions, those
  named by `include`, and every instance-implicit variable whose variables it has taken,
  whether its proof uses it or not. A definition or instance takes only those its header or
  body uses. So an `omit` before a definition changes nothing unless the body would use the
  variable.
* **`Cyclotomic/Basic`'s section-wide `omit [NeZero n]`** stands before `instance [CharZero
  K] : IsCyclotomicExtension {n} K (CyclotomicField n K)`, whose `match n with | 0 => … | _ +
  1 => …` is meant for every `n`. For a theorem, the `omit` would have mattered. Before two
  instances whose bodies do not use `NeZero n`, it did not.
* **The linter does not see every case.** Batteries' `unusedArguments`, which the
  description relies on, checks every theorem and definition except deprecated ones. One
  `omit`, `omit [P.LiesOver p] hD in` in `RamificationInertia/HilbertTheory`, stands before a
  deprecated private lemma, `instances`, which it would not have checked. It is the same at
  both sides (*What differs in the 24*).
* **No name is added or removed.**

## The base

`6ab08a033f29` was master's head when the PR merged it. Bors built it on `staging`
("continuous integration (staging)", run 47898591749, which succeeded), so Cache had its
archives. Master's own push run of "continuous integration" for it, run 47899723713, has been
queued with no jobs since 19:14Z, and still was at 22:40Z. Master's next commit,
`5ef1eed687ba` (#46988), was built at 22:04Z. The commit's page shows only green checks:
those of workflows started by comments and by other workflows, which GitHub attaches to the
default branch's head. None of them is a build.

The Lean section reads the `import-graph` artifact of a successful push run on master at the
merge base (mathlib4's `decls-diff.yml`, *Find master Build for the merge-base*), found none,
and wrote: "No declarations diff yet: there is no built `master` snapshot at this PR's
merge-base (typically a bors-batch intermediate that CI never built). Merge `master` into this
PR and push to refresh." Neither the guess nor the advice fits: the commit was built, and the
PR had just merged it. The tool reads the base's archives from Cache, so it would have given
a section here (`PLAN.md`, step 1).

## The prototype's result

**Shape: no API change.** "No declaration, statement, attribute or docstring changed, and no
proof term either." The 2,835 declarations' rows are the same on both sides but for where they
are (`l` and `src`). **Steps 2a and 2b** report nothing either.

Pruned to the rows that differ, the pair kept its 40 module rows and no `semhash` row, and read
"(theorem proofs are not compared)" in place of "and no proof term either", so `pruneDumps.py`
refused it. It now keeps the rows of the first declaration by name for that (`b5be983`), here
`Affine.Simplex.convexHull_eq_closedInterior`, which is why `47077.{base,head}.jsonl` hold one
declaration each.

## The Lean tool's result

**Shape: no change found.** "No declaration changed (only names, modules and kinds are
compared)." +0 −0, of 368,736 declarations on each side. `tool.md` is 285 bytes.

### The selection

4,222 of the base's 8,756 modules have archives named otherwise than the head's, all of them
downstream of the 40. Each was fetched to learn whether its files changed: 210.6 MB, 1,264
from Cache's directory and 2,958 downloaded. The 24 whose files differ were kept:

* **No module's public `.olean` differs**, in any of the 8,756.
* **The 21 modified modules that lose lines** differ in `.olean.server`, where declaration
  ranges are: 15 in it alone, and 6 in `.olean.private` too.
* **Of the 19 that keep their line count**, 16 are byte for byte the base's, and 3 differ in
  `.olean.private` alone: `Convex/Topology`, `Unbundled/GelfandRadiusNorm` and
  `TensorProduct/Maps`.

So the checker, which grades the modules whose public `.olean` differs, has none to grade.

### What differs in the 24

`partsDiff.lean` reads each module's three files on each side and compares them part by part
(`parts.txt`). **No constant differs**, in any part, compared strictly, binder names
included, and none is on one side only: private declarations and theorem proofs among them.
The extensions' entries that differ are:

* **declaration ranges**, 958 in 21 modules, each moved by whole lines;
* **module docstrings**, in 6 modules, the same texts on moved lines;
* **the compiler's code** (`monoExt`) of 80 declarations in 8 modules, such as
  `closedConvexHull._closed_0` and `Mathlib.Meta.Positivity.evalGelfandRadiusNorm`'s
  `_lam_1._closed_N`. Each prints the same, and its local variables' ids differ only in the
  prefix that Lean's name generator gives them: `_uniq.16162.300` at the base and
  `_uniq.16155.300` at the head, in `Convex/Topology`. The prefix depends on how many names
  were made before it in the file, which an `omit` removed or trimmed changes. These are the 3
  modules that differ in `.olean.private` alone, and 5 of the 6 that differ in both;
* **the extra module uses** of `IteratedDeriv/Lemmas`: the same 240, in another order, as a
  hash set's array.

So the PR changes no declaration, public or private, and no proof. What changes is where
things are in their files, and two artefacts of the build.

### Cost, on the laptop

The laptop was paging during the runs, so these are not CI's times.

| step | time | what |
|---|---|---|
| the head's `cache get`, from the fork | 33 s | 5,243 files decompressed over the build that the prototype's run left |
| `apidiff run --base-commit` | 136 s, 2.41 GB peak RSS | the base's archive names computed for both sides in 2.9 s; 4,222 archives, 210.6 MB, 2,958 of them downloaded, in 9.4 s, unpacked in 7.4 s and hashed in 8.2 s; the 24 whose files differ kept; selection 0.5 s; the head imported in 33.2 s, 2,101 declarations read in 32.0 s; the base view imported in 28.8 s, read in 2.6 s; analysis 0.01 s |
| `partsDiff.lean` | 56 s, 1.60 GB peak RSS | the 24 modules, with nothing imported but `Init` |

## What it says about the tool

* **"Only names, modules and kinds are compared" says less than the tool found.** Its
  selection showed that no module's public `.olean` changed: every statement, every exposed
  definition's value and every public extension entry is the same, byte for byte. The
  prototype, which compares all of these, says "no API change". The tool, which knows it from
  the files, says "no change found". **Proposed** (`PLAN.md`, *Open questions*): where no
  selected module's public `.olean` differs, the comment says so.
* **A private part's bytes are noisy.** 3 modules differ in `.olean.private` alone, with
  nothing changed but the compiler's ids, and 1 more differs in a hash set's order. A feature
  that reads proofs or private declarations must compare what they hold, as `partsDiff.lean`
  does, and not their files.
* **The base was built, but today's section found none.** The section waits on master's push
  run. The tool reads Cache, which bors's run on `staging` fills.
* **A pruned pair can drop the proof hashes it was compared with**, where no row differs: fixed
  in `pruneDumps.py` (`b5be983`).

## Files

* `47077.{base,head}.jsonl` and `.sem.jsonl`: the prototype's dumps, pruned to the 40 module
  rows and one declaration's rows, kept so that the pair reads as compared with proofs
  (`pruneDumps.py`). `47077.report.txt`, `47077.md` and `47077.json`: the comparison, derived
  from them by `regenFixtures.sh`.
* `tool.delta.json`: the delta `apidiff run` wrote. `tool.md` and `tool.txt`: its renderings.
* `tool.selection.tsv`: `WORK/selection.tsv`, the 24 modules whose files differ.
* `tool.changed.txt`: the diff's 40 files, passed with `--changed`.
* `parts.txt`: `partsDiff.lean`'s output for the 24.

Not kept: the base's index and the base view (`WORK/base`), which `--base-commit` makes again.

## Running it again

The prototype: `caseStudy.sh 47077 WORKTREE OUTDIR`, which picks `6cff1e41764b`. The tool: as in
its `README.md`, *On your own branch*, built at v4.37.0-rc2, in a checkout at the head with the
head's oleans from `lake exe cache --repo=felixpernegger/mathlib4 get`, `--base-commit
6ab08a033f29692d52a38863426c26b85ddbd89e`, `--changed` with the diff's files and `--work
WORK`. The parts, from anywhere: `lean +leanprover/lean4:v4.37.0-rc2 --run
oleanProbe/partsDiff.lean WORK/base/.lake/build/lib/lean CHECKOUT/.lake/build/lib/lean`
and the first column of `WORK/selection.tsv`.
