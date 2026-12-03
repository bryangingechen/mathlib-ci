# Case study: #46853, `chore(Analysis/Calculus): generalize derivatives of linear maps to TVS`

| | |
|---|---|
| PR | [#46853](https://github.com/leanprover-community/mathlib4/pull/46853), by mcdoll, from a fork; open |
| head | `769b99907daf` (2026-12-02), the PR's one commit, whose `Build` succeeded |
| base | `22acaf0314ab` (2026-11-30), its merge base with master (#46762), the head's parent and CI's reference commit |
| toolchain | v4.37.0-rc1 on both sides |
| size | 2 modules modified, `Deriv/Basic.lean` and `Deriv/Linear.lean`; +146 −134 lines |
| prototype | 131 s with `caseStudy.sh 46853 .worktrees/arch-master OUTDIR 769b99907daf`, on 2026-12-02, `semhash` reused for v4.37.0-rc1; 209 declarations on each side in the 2 modules; 2.4 GB peak RSS |
| Lean tool | `apidiff run` of `api-fingerprint/tool` at `af04b6e`, in the same worktree, the same day; 367,356 declarations on each side |

Run twice, as #46828 was: by the prototype, and by the Lean tool, which so far compares names
only. A reviewer asked on the PR the same day: "Can you run the new declarations diff here? I'd
like to see if this can help us already." Neither report is posted.

The description: "We generalize the file `Deriv.Linear` to use topological vector spaces and half
of the file `Deriv.Basic` … The diff looks horrendous, I am sorry about that. I just moved
lemmas and added the necessary hypotheses." CI's comment says "No declarations were harmed"
(regex) and +0 −0 (Lean): true, and all a diff of names can say.

## What the PR does

In `Deriv/Basic.lean`, `section TVS` (an `AddCommGroup`, `Module` and `TopologicalSpace`) ended
at line 253 and the normed section began after it. The PR moves `end TVS`, and the normed
section's `variable` lines, down to line 471, and moves lemmas across so that each lands where
its hypotheses are met. It adds the TVS hypotheses in three tiers: none beyond the section's,
from line 257; `[ContinuousSMul 𝕜 F]`, from line 293; `[ContinuousAdd F] [T2Space F]`, from line
418. In `Deriv/Linear.lean` it moves `variable {F …}` into each section: a TVS with
`ContinuousSMul` for `ContinuousLinearMap`, a `SeminormedAddCommGroup` with `IsBoundedSMul` for
`LinearMap`, and `T2Space` (with `ContinuousAdd` for the first) for the two `deriv` lemmas each.

## The prototype's result

**Shape: mixed (statement changes + binder permutations).** 67 statements changed; 1 statement
with arguments reordered; 10 proofs changed. Nothing flagged, nothing added or removed. All
78 items are real.

**Each of the 67 is a generalisation.** In each, `[NormedAddCommGroup F] [NormedSpace 𝕜 F]`
goes and only weaker classes come: the conclusion is the same, the binders other than
instances are the same, and the explicit ones are in the same order, so no caller that names or
omits its arguments needs a change. By what they now assume beyond `AddCommGroup F`, `Module 𝕜
F` and `TopologicalSpace F`:

| module | now assumes | statements |
|---|---|---|
| `Basic` | nothing more | 11 |
| `Basic` | `ContinuousSMul 𝕜 F` | 35 |
| `Basic` | `ContinuousSMul 𝕜 F`, `ContinuousAdd F`, `T2Space F` | 9 |
| `Linear` (`ContinuousLinearMap.*`) | `ContinuousSMul 𝕜 F` | 4 |
| `Linear` (`ContinuousLinearMap.*`) | the same and `ContinuousAdd F`, `T2Space F` | 2 |
| `Linear` (`LinearMap.*`) | `SeminormedAddCommGroup F`, `IsBoundedSMul 𝕜 F` | 4 |
| `Linear` (`LinearMap.*`) | the same and `T2Space F` | 2 |

**48 of the 67 have no line of the diff on them.** Their text is untouched; the `variable` and
`end TVS` lines moved around them. The 19 others are lemmas the PR moved, which the diff shows
deleted and added. So the list is what the "horrendous" diff does not show: which statements
changed, which did not (102 declarations in `Basic` only changed line), and how. Every
declaration inside the head's `section TVS` that was not there on the base is in the report,
as a statement changed, or as a proof changed for the two whose statements do not mention `F`.

**13 of the 67 also take their implicit arguments in another order.** In `Linear`, `{F}` now
comes after `{x}`, `{s}` or `{L}`, since its `variable` line moved into each section, below the
file's. And `HasDerivAt.unique`'s `{f₀'}` now comes after `{x}`, since the head declares it in a
`variable` line of its own, at line 419. This changes nothing for a caller that a change of
instances does not already change: a call with `@` changes for all 67, and named arguments for
none. It is a question of style for the review, `{F : Type v}` after `{x : 𝕜}`.

**The one argument reorder** is `UniqueDiffWithinAt.eq_deriv`, in the section on both sides:
"`[ContinuousSMul 𝕜 F]` now before `[ContinuousAdd F]`; explicit arguments keep their order",
since the head declares the two in separate `variable` lines.

**The 10 proofs changed** each use a lemma whose statement changed, so the instances their
terms pass changed with it. 4 moved with their text unchanged: the two `norm_` lemmas use
`toSpanSingleton_deriv` and `…Within`, `derivWithin_Ioi_eq_Ici` uses
`differentiableWithinAt_Ioi_iff_Ici`, and `fderiv_eq_deriv_mul` is `simp [mul_comm]`, whose
simp set has `fderiv_eq_smul_deriv`. No line of the other 6 is touched: `deriv_id` and
`deriv_const` call `HasDerivAt.deriv`, `derivWithin_id` `HasDerivWithinAt.derivWithin`,
`Set.EqOn.deriv` `derivWithin_of_isOpen`, and the `comp_ringHom` and `comp_semilinear₁` lemmas
`.hasDerivAt` and `.differentiableAt`. The 6 others outside the section whose proofs name one
of the 67's last components call another lemma of that name: `HasFDerivAtFilter.hasDerivAtFilter`
and `Filter.EventuallyEq.deriv_eq`, for example. They are not listed, rightly.

**Steps 2a and 2b** say "No declaration, attribute or docstring changed (statements, definition
bodies and theorem proofs are not compared)", as CI's diff does.

The comment, `46853.md`, 14.8 KB, shows the first 10 statements of `Basic` with a binder diff
each, 30 more by name, then "…and 15 more" and "…and 12 more in 1 other module": `Linear`'s 12,
the lemmas the title names, are not listed.

## What it says about the tool

* **This is what the comment is for:** a PR that changes statements and no name, where CI says
  nothing changed and the diff shows 19 of the 67.
* **It does not say the one thing a reviewer wants: that all 67 are generalisations.** That
  took a check here, by hand. The class for hypotheses removed (`STATUS.md`, from #45526) would
  take none of them, since each statement replaces instances rather than dropping them. Saying
  "`[NormedAddCommGroup F] [NormedSpace 𝕜 F]` → `[AddCommGroup F] [Module 𝕜 F]
  [TopologicalSpace F] [ContinuousSMul 𝕜 F]`, weaker" needs to know that the old instances
  give the new ones. The printed type cannot say that; the head's environment can, by
  synthesising the new statement's instances from the old one's binders. Statements graded
  from the base's oleans (`OLEAN_PLAN.md`) hold both statements in one environment. A grade by
  implication is a future item (`STATUS.md`, item 7).
* **The cap hides a module.** The list stops at 40 names, and `Linear`, the title's module, is
  the "12 more in 1 other module". Grouped by what changed, 67 items would be seven lines.

## The Lean tool's result

**Shape: no API change.** 0 items: "No declaration changed (only names, modules and kinds are
compared)", +0 −0, which is CI's comment. True, and it says what it did not compare; the 67
statements wait for its statements feature (`OLEAN_PLAN.md`, *Building, for (d)*, step 4).
With `--all-modules`, comparing all 367,356 declarations of each side, it writes the same bytes.
The core's Python was not run on this pair, since there is no item to check.

### The selection

130 of the base's 8,743 modules, by which olean files differ:

* **126 differ only in `.olean.private`,** the proofs: modules downstream, in `Analysis`,
  `Geometry`, `InformationTheory`, `MeasureTheory`, `NumberTheory`, `Probability` and
  `Topology`, presumably with proofs that use the 67 and so pass them other instances, as the
  10 proofs in `Basic` do. Not looked into.
* **4 differ in all three:** the 2 modified, and 2 that no line of the PR touches,
  `Mathlib.Analysis.Distribution.ContDiffMapSupportedIn` and `…TestFunction`. Why, as for
  #46828's five, is open, but narrower: their constants are the same. The prototype's dumper
  and `semhash`, run on the two on both sides, find their 309 declarations the same in every
  field, proofs included. And every constant the two modules' oleans hold, 620 with the
  internal ones (`_proof_n` and the like), which the dump leaves out, has the same type and
  value on both sides, by `Expr.hash` (a script listing them, not kept). What differs is
  elsewhere in the files, presumably in extension entries. Names find nothing there, as no
  feature would that reads constants.

### Cost, on the laptop

On the Apple M4 with 16 GB, with 16.0 GB of a 17 GB swap file in use before the runs: paging
again, so these are not CI's times.

| step | time | what |
|---|---|---|
| the base's `cache get` | 37 s | 7,157 archives, after the prototype's 2,003; a stand-in, since master publishes no index yet (step 1) |
| `apidiff index` | 12 s | 8,743 modules, 951 KB |
| the head's `cache get`, from the fork | 13 s | 658 archives, the 2 modules and everything downstream |
| `apidiff run` | 134 s, 1.75 GB peak RSS | selection 0.63 s; 130 archives, 6.8 MB, unpacked in 0.22 s and checked in 0.04 s; the head imported in 42.7 s, 4,887 declarations read in 43.6 s; the base view imported in 29.6 s, 4,887 read in 6.0 s; analysis 0.01 s |
| `apidiff run --all-modules` | 158 s, 2.93 GB peak RSS | imports 19.8 s and 34.7 s; every declaration read in 54.1 s and 10.1 s; analysis 6.1 s |

The head's read is again the slow part, as on #46828 (48.5 s), while the laptop paged.

## Files

* `46853.{base,head}.jsonl` and `.sem.jsonl`: the prototype's dumps, pruned to the rows the
  comparison reads (`pruneDumps.py`); `46853.report.txt`, `46853.md` and `46853.json`: the
  comparison, derived from them by `regenFixtures.sh`.
* `tool.delta.json`: the delta `apidiff run` wrote; `--all-modules` wrote the same bytes.
* `tool.md` and `tool.txt`: its renderings.
* `tool.selection.tsv`: `WORK/selection.tsv`.
* `tool.changed.txt`: the diff's files, which `--base-commit` read from git.

Not kept: the base's index (951 KB) and the zero-context diff whose added lines
`ADDED_46853` in the tests holds (`git diff -U0 22acaf0314ab 769b99907daf`).

## Running it again

The prototype: `caseStudy.sh 46853 WORKTREE OUTDIR 769b99907daf`. The tool: as in
`46828/README.md`, *Running the tool again*, with base `22acaf0314abae7e1cfd1982b928f2fa5ec872a7`,
head `769b99907daff47a5a86c867dac2518e1d6e1ce3`, `--repo=mcdoll/mathlib4` for the head's
`cache get`, and `--pr 46853`.
