# Case study: #45526, `chore: remove straightforward redundant theorem hypotheses`

| | |
|---|---|
| PR | [#45526](https://github.com/leanprover-community/mathlib4/pull/45526), by jano-wol, labelled `LLM-generated`; opened and merged on 2026-10-31, as `a2f96aabcf7` |
| head | `1cd672edbe28` (2026-10-31), the newest commit whose Build succeeded |
| base | `c1cc962aa0ea` (2026-10-31), its merge base with master |
| toolchain | v4.36.0-rc2 |
| size | 126 modules modified, none added or deleted; +213 −238 lines |
| run | 362 s with `caseStudy.sh 45526 WORKTREE OUTDIR` |

The merged half of #45525, "remove redundant theorem hypotheses across Mathlib": the
hypotheses that #45523's opt-in linter found in a survey of the library. #45525 kept the
changes that depend on scope and was closed unmerged on 2026-11-08; #45555, which the user
first named for this study, merged master into #45525's branch. A reviewer asked that lemmas
named after a hypothesis they no longer take be renamed, and three were. Recorded for the
user's question of 2026-11-17: should a statement that only loses hypotheses be a class of
its own (`STATUS.md`, item 4)?

The user reviewed it by hand: "I've looked over every file manually (twice) and pointed out a
few places that weren't just removal of hypotheses / adaptations / renames of hypotheses".
That review asked for deprecations of three renamed lemmas, which the author added, and
pointed out two proofs rewritten as terms. CI's summary had the regex diff of names and the
Lean diff of names, from which the review read the renames.

`45526.md` is the report: the `#### Declarations diff (Lean)` section that the comparison would
put in the PR's summary comment. Not posted; the PR is merged.

## Result

**Shape: mixed (statement changes + deprecations).** 364 statements changed; 44 definition
bodies changed; 3 deprecations; 67 proofs changed. Three items need attention, the three
renames.

* **363 of the 364 statements only lose binders or hypotheses** (*The statements*): 342
  lose only instance or implicit arguments, which a caller does not pass, and 21 an explicit
  argument or a hypothesis, which a caller passing it by position must drop.
* **The one that does not is `HomologicalComplex.instHasTensorXTensorUnit_1`**, whose
  assumption is replaced by a stronger one (*The one statement that is not a removal*). The
  review did not mention it, and the comment lists it as a name among the others, without a
  diff.
* **The three flags are right** (*The three renames*). Each renamed lemma lost a hypothesis,
  and its deprecated alias states the new statement, so a caller of the old name that passes
  the hypothesis breaks.
* **The 44 bodies and 67 proofs are the adaptations.** 35 of the 44 definitions lost an
  argument, so their bodies bind one fewer; the other 9 keep their types and call something
  that lost one. The 67 theorems keep their statements; among them are both proofs the review
  pointed out, `SimplexCategoryGenRel.mem_isAdmissible_iff` (from `grind` to a term) and
  `le_iff_norm_sqrt_mul_sqrt_inv` (from `simp` to a term).
* **Noise:** 21 instance paths (T2), and 6 `congr_simp` lemmas that nothing realises at the
  head.

## The statements

Each statement read with `statement_parts`, binder groups one per name and instance names
dropped (`split_group`), and an explicit binder `(h : p)` read as `p →`: Lean prints a binder
that nothing refers to as an arrow, and `Martingale.stoppedValue_min_ae_eq_condExp`'s `hτ`
became one when the `[h_sf_min : SigmaFinite …]` that used it was dropped. Then 363 of 364 are
the old binders less some, with the same conclusion: 310 lose one, 38 two, 2 three and 13
four. The 364 are 329 theorems and 35 definitions, in 110 modules.

| removed | binders | statements |
|---|---|---|
| instance arguments | 415 | |
| implicit arguments | 2 | |
| explicit arguments and hypotheses | 27 | 21 |
| only instance or implicit | | 342 |

The instance arguments are mostly classes that something else in the statement implies:
`SMulCommClass` 87, `HasPullback` 62, `T2Space` 26, `IsSemitopologicalRing` 24,
`IsScalarTower` 18, `DecidableLE` 16. Removing one does not change a caller unless it names
the argument or writes `@`. The 21 whose explicit argument or hypothesis goes are a caller's
concern: `CFC.rpow_rpow`'s `x ≠ 0`, `Equiv.Perm.isCycleOn_swap`'s `a ≠ b`,
`WeierstrassCurve.Jacobian.addU_smul`'s four `≠ 0`, `SpectralObject.epi_map`'s `n₃` and the
`autoParam` that tied it to `n₂`, and two `autoParam`s of `intervalIntegrable_of_odd`, which a
caller passes only to override the tactic.

## The one statement that is not a removal

```diff
  ⋯
        [CategoryTheory.Limits.HasZeroObject C]
+       [∀ (X₁ : C), ((CategoryTheory.MonoidalCategory.curriedTensor C).obj X₁).Additive]
        {I : Type u_2}
  ⋯
        (K : HomologicalComplex C c)
-       [DecidableEq I]
-       [∀ (X₁ : C), CategoryTheory.Limits.PreservesColimit (CategoryTheory.Functor.empty C)
-           ((CategoryTheory.MonoidalCategory.curriedTensor C).obj X₁)],
+       [DecidableEq I],
    CategoryTheory.GradedObject.HasTensor K.X (HomologicalComplex.tensorUnit C c).X
```

`Algebra/Homology/Monoidal.lean` assumes `[∀ X₁, ((curriedTensor C).obj X₁).Additive]` for
the whole file (line 36 at the base). The PR deletes a section's `variable [∀ X₁,
PreservesColimit (Functor.empty C) ((curriedTensor C).obj X₁)]`, which that implies, and the
instance's body now finds it through the file's `Additive`, which Lean then includes. So the
instance asks for more than it did: an additive functor preserves the empty colimit, and not
every functor that preserves it is additive. Everything in the file assumes `Additive`, so
nothing in Mathlib notices. It is still the one statement in the PR that is not the old one
less some hypotheses, and the PR's title says that is all it does.

The comment does not set it apart. Statement changes list 40 of 364 names, by module,
and it is there only because `Mathlib.Algebra.Homology.Monoidal` sorts early; the 10 diffs
went to the first 10 items. A class for removals would leave it alone under statement
changes, with its diff (*What it says about the tool*).

## The three renames

The review asked for deprecations of the renames, and the author added an alias for each.
Each is flagged, "statement under the old name changed": the alias states the new lemma's
statement, which lacks the hypothesis the old name took.

* `SimpleGraph.edgeSet_replaceVertex_of_adj` → `edgeSet_replaceVertex` and
  `edgeFinset_replaceVertex_of_adj` → `edgeFinset_replaceVertex` drop `(ha : G.Adj s t)`.
* `SimplexCategoryGenRel.mem_isAdmissible_of_lt_and_eval_eq_eval_add_one` →
  `mem_isAdmissible_of_eval_eq_eval_add_one` drops `(hj₁ : j < m + L.length)`. Lean prints
  the old statement `∀ j < m + L.length, …`, a binder notation, so reading the printed type
  finds a changed conclusion here, not a removal.

So `G.edgeSet_replaceVertex_of_adj ha` stops compiling, deprecated or not. An alias keeps a
name, not a statement; keeping the old statement takes a deprecated theorem with the old
hypothesis that calls the new one. Whether that is wanted for a hypothesis removed is a
policy question; the flag is right that the alias does not keep it.

## At steps 2a and 2b

Both say "3 declarations deprecated (3 renamed); nothing else changed (statements and
definition bodies are not compared).", with no flag, in 1.3 KB. Statements are held back at
both: 2a has no `t`, and 2b tells a real change from an instance path only with `s`. The
first deprecation check where `te` differs waits for step 4, so the three flags do too. Until
2026-11-18 the headline stopped at "nothing else changed", which is wrong for a PR that
changes 364 statements; it now names what was not compared (`not_compared`), and this was its
plainest case. The comparator's 2a half, mathlib-ci #101, classifies this recording as the
prototype does at 2a (`shippedCheck.py`).

## What it says about the tool

* **The statement diffs are one or two red lines.** `Finset.expect_pow`'s is
  `[SMulCommClass ℚ≥0 M M]` between its neighbours (`DESIGN.md`, *Rendering*); as both
  statements whole, each would have been the whole statement twice.
* **A class for hypotheses removed would make this report.** 363 of 364 statements are the
  old ones less some binders. As a class, each item would name what went, "`[SMulCommClass M
  N N]` removed", where today 324 of the 364 are past the cap and the rest are names. It
  would leave `instHasTensorXTensorUnit_1` alone under statement changes, with a diff: the one
  change the PR's title does not describe, which the comment now hides among the others.
  It could also split the 21 that a caller passing arguments by position notices from the 342
  it does not.
* **What the printed type cannot read.** A hypothesis written into a binder notation, `∀ j <
  n, …`, is invisible to `statement_parts`: one of the three renames. And a binder that loses
  its last use prints as an arrow, which a comparison of printed binders has to allow for.
  Both would be exact on the `Expr`, in the dumper, at the cost of a field.
* **The renames' flags hold, and could say why.** The note could name the hypothesis the new
  name drops: "alias → `edgeSet_replaceVertex` (new name), which drops `G.Adj s t`".

## Files

* `45526.{base,head}.jsonl`, `45526.{base,head}.sem.jsonl`: the dumps, pruned to the rows the comparison reads (`pruneDumps.py`).
* `45526.report.txt`, `45526.md`, `45526.json`: the comparison, derived from them by `regenFixtures.sh`.
