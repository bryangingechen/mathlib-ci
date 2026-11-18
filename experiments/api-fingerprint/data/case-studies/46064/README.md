# Case study: #46064, `chore: change the definition of MemLp to use the inhomogeneous norm`

| | |
|---|---|
| PR | [#46064](https://github.com/leanprover-community/mathlib4/pull/46064), by sgouezel, from a fork; opened 2026-11-16, open and not yet reviewed when recorded on 2026-11-18 |
| head | `b1a7aaf280d4` (2026-11-18), the newest commit whose Build succeeded |
| base | `bb3798b8ca9b` (2026-11-14), its merge base with master |
| toolchain | v4.36.0-rc2 |
| size | 48 modules modified, none added or deleted; +827 −368 lines, 146 hunks |
| run | 139 s with `caseStudy.sh 46064 WORKTREE OUTDIR`; nothing compiled locally |

The next step of a refactor discussed on Zulip ("eLpNorm junk value"). `MemLp f p μ` was
`eLpNorm f p μ < ∞` and is now `inhmgELpNorm f p μ < ∞`, the inhomogeneous seminorm. The two
differ only at `p = 0`. There, every a.e. strongly measurable function used to be in `L⁰`, and
now its support must also have finite measure. `Lp`'s carrier follows. By its description, the
PR proves for `p = 0` whatever still holds there, and changes no definition or statement
written in terms of `eLpNorm`, nor the norm on `Lp`.

`46064.md` is the report: the `#### Declarations diff (Lean)` section that the comparison would
put in the PR's summary comment. Not posted. The commit before the last, `4293ee9`, is
recorded too (`../46064-4293ee9/README.md`). It has one removed name that CI's names diff
showed, and the author fixed it in the last commit.

## Result

**Shape: mixed (statement changes + binder permutations + deprecations + additions +
docstring changes).** 37 statements changed; 2 statements with arguments reordered; 3
definition bodies changed; 4 deprecations; 1 new name already deprecated; 58 new
declarations; 3 docstring changes; 2 module docstring changes; 50 proofs changed. **4 need
attention, and all 4 are real.** Each item, checked against the source at both commits:

* **`Kernel.HasSubgaussianMGF.isFiniteMeasure` now states something else** (*A name reused*).
  Its old statement moved to `ae_isFiniteMeasure`, and the name now holds a new lemma, with no
  deprecation. CI's names diff shows only `+ae_isFiniteMeasure`.
* **Three deprecated aliases do not state what their old names did** (*Aliases to other
  statements*): `Lp.mem_Lp_iff_eLpNorm_lt_top`, `SimpleFunc.memLp_zero` and
  `memLp_zero_iff_aestronglyMeasurable`. Under the new definition, each old statement is
  false at `p = 0`, so no alias can keep it.

**One thing that is not flagged is a slip** (*A stray alias*):
`MeasureTheory.mem_Lp_iff_eLpNorm_lt_top`, a deprecated alias of a name that never existed.
It was the first try at `Lp.mem_Lp_iff_eLpNorm_lt_top`'s alias, put one namespace too high.
The report lists it as the one new name already deprecated, with a note that
`Lp.mem_Lp_iff_eLpNorm_lt_top`, deprecated here too, differs from it only in namespace.

**The report also lists what the description does not** (*Statements*). 13 statements gain a
hypothesis, and 5 of those also make an explicit argument implicit. Each one breaks its
callers. 19 only drop `p ≠ 0`, and `SchwartzMap.toLp` is now `0` at `p = 0`.

**What the report rightly does not list** is the meaning of everything that mentions `MemLp`,
`Lp` or the Bochner integral (*Definitions, and what mentions them*). `semhash` moved for
1,245 declarations whose types are the same. The report lists the three definitions.

## A name reused

```diff
+lemma ae_isFiniteMeasure (h : HasSubgaussianMGF X c κ ν) :
+    ∀ᵐ ω' ∂ν, IsFiniteMeasure (κ ω') := by
+  …
+lemma isFiniteMeasure (h : HasSubgaussianMGF X c κ ν) :
+    IsFiniteMeasure (κ ∘ₘ ν) := by
+  simpa [integrable_const_iff] using h.integrable_exp_mul 0
 …
-lemma isFiniteMeasure (h : HasSubgaussianMGF X c κ ν) :
-    ∀ᵐ ω' ∂ν, IsFiniteMeasure (κ ω') := by
```

`memLp_exp_mul` now needs `κ ∘ₘ ν` finite at `p = 0`. The new lemma takes the old name, and
the old statement moves to `ae_isFiniteMeasure`. At the base the name has three uses, all in
`SubGaussian.lean` and all in `filter_upwards` lists, and the PR rewrites them. Any other code
that uses it will fail to elaborate, with no deprecation warning first. No diff of names can
see this, since the name is on both sides. The comparator pairs the old statement with its new
name by type hash and says so: "now states something else; its old statement moved to
`ae_isFiniteMeasure`". `renameChains.py` puts it in "restated; old statement at: new", the
pattern of #38489's shuffle. Giving the new lemma a new name would let the old name be a
deprecated alias of `ae_isFiniteMeasure`. That is the reviewer's call.

## Aliases to other statements

| old name, and what it stated | alias → | what the target states |
|---|---|---|
| `memLp_zero_iff_aestronglyMeasurable`, `@[simp]`: `MemLp f 0 μ ↔ AEStronglyMeasurable f μ` | `memLp_zero_iff` (new) | `… ↔ AEStronglyMeasurable f μ ∧ μ (support fun x ↦ ‖f x‖ₑ) < ∞` |
| `SimpleFunc.memLp_zero (f) (μ) : MemLp f 0 μ` | `SimpleFunc.memLp_iff` (existing; drops `p ≠ 0` here) | `p ≠ ∞ → (MemLp f p μ ↔ ∀ y ≠ 0, μ (f ⁻¹' {y}) < ∞)` |
| `Lp.mem_Lp_iff_eLpNorm_lt_top`: `f ∈ Lp E p μ ↔ eLpNorm f p μ < ∞` | `Lp.mem_Lp_iff_eLpNorm_lt_top_of_ne_zero` (new) | the same, under `p ≠ 0` |

A simple function whose support has infinite measure is no longer in `L⁰`, so
`SimpleFunc.memLp_zero` is false. The other two old statements fail at `p = 0` too. Code
that uses an old name gets a deprecation warning naming the new lemma, and then a type
error. The comparator flags each one as "statement under the old name changed" and shows the
diff. Whether an alias to another statement is better than a bare removal is a review
question, and the flag puts it to the reviewer.

`SimpleFunc.memLp_zero` is a pattern no earlier recording has: an alias to an existing name
that the same PR restated, with the old statement nowhere (`renameChains.py`, "alias →
existing-restated name stating something else"). The fifth deprecation is clean.
`MemLp.of_le_mul'` → `MemLp.of_eNorm_le_mul` keeps its statement.

## A stray alias

The commit "add deprecations" (`4293ee9`) wrote, in `LpSeminorm/Defs.lean`, inside
`namespace MeasureTheory`:

```lean
@[deprecated (since := "2026-11-18")]
alias mem_Lp_iff_eLpNorm_lt_top := memLp_iff_eLpNorm_of_ne_zero
```

There was no `MeasureTheory.mem_Lp_iff_eLpNorm_lt_top` at the base. The lemma the PR removed
is `MeasureTheory.Lp.mem_Lp_iff_eLpNorm_lt_top`, about `f ∈ Lp E p μ`, and the base cites it
as `Lp.mem_Lp_iff_eLpNorm_lt_top`. The target is about `MemLp`. At `4293ee9` the comparator
flagged the removal and listed the alias as "new deprecated alias →
`memLp_iff_eLpNorm_of_ne_zero`", and nothing tied the two together. CI's names diff on the PR
showed `-MeasureTheory.Lp.mem_Lp_iff_eLpNorm_lt_top` and
`+MeasureTheory.mem_Lp_iff_eLpNorm_lt_top`, the 7th and the 57th of its 63 lines. The author's
next commit, "missing deprecation" (`b1a7aaf`), came 1 h 50 min after `4293ee9`'s Build
finished. It added the alias
in `LpSpace/Basic.lean`, where it belongs, and left the stray one in place.

At the head the stray alias is the one new name already deprecated, listed and not flagged.
It adds a deprecated name that no one ever used, and it stays until deprecations are cleaned
out. Until 2026-11-18 it was one of 5 deprecations, as "new deprecated alias →
`memLp_iff_eLpNorm_of_ne_zero`", beside the four names that gained one. Since then
names that arrive deprecated have a section of their own, "new names already deprecated", so
it is not 1 of 5 deprecations here, or 1 of 570 in a rename the size of #45536, but the one
item of its section, at both commits.

The comparator already had a hint for one kind of misplaced alias. A rename whose new name is
the target of a new, already-deprecated name gets "…was that meant to be this name?"
(#45865 at `dd66210`). Here neither half is a rename: the removed name's statement went
nowhere, and the stray alias points somewhere else. **Since 2026-11-18 the two are paired by
last component** (`namespace_slips`). A name that arrives deprecated and that no rename's hint
claims is paired with a name this PR removes or deprecates, in another namespace, with the
same last component. Only the names tie them, so the report asks and does not join the two
items. At `4293ee9` the flagged removal ends "…; `MeasureTheory.mem_Lp_iff_eLpNorm_lt_top`,
new and already deprecated, differs from it only in namespace: was that meant to be this
name?". At the head the stray alias, listed and not flagged, reads "alias →
`MeasureTheory.memLp_iff_eLpNorm_of_ne_zero`; `MeasureTheory.Lp.mem_Lp_iff_eLpNorm_lt_top`,
deprecated here too, differs from it only in namespace". Across the recordings of PRs, four
names arrive deprecated, and with every field the pairing fires only on this one:
* #45865 at `dd66210`'s misplaced alias, which the rename hint already claims;
* #45070's `ENNReal.tsum_biUnion'`, a deliberate restoration, which nothing pairs with;
* this alias, at both commits.

At step 2a, which pairs no renames, it also notes #45865's alias beside the root
`denseRange_subtype_val`, which that PR deprecates: true, though the alias was meant for
`Dense.denseRange_val`.

A `to_additive` or `to_dual` alias generated under a name that never existed would pair
with its own source, deprecated in the same PR, whenever the translation keeps the last
component. So the pairing skips generated names, which `dep-misnamed` already covers where
they matter (the user, 2026-11-18). No recorded PR has such an alias, so
`46064-translated`, a commit made for the purpose on this PR's head, has two
(`../46064-translated/`). `Units.coe_mapEquiv` is renamed, and its `to_additive` alias makes
`AddUnits.coe_mapEquiv`. `Units.mapEquiv_symm` is removed, and its `to_additive` alias is
written under `IsUnit`, which makes `IsAddUnit.mapEquiv_symm` too. With the skip, the
removal's warning names `IsUnit.mapEquiv_symm` and `AddUnits.coe_mapEquiv` has no note.
Without it, the warning would name the copy, which sorts first, and `AddUnits.coe_mapEquiv`
would be noted beside `Units.coe_mapEquiv`, its own source.

## Statements

By `statement_parts`, the 37 statements fall into these groups:

| what changed | n | names |
|---|---|---|
| `p ≠ 0` dropped, and nothing else | 19 | 7 in `SimpleFuncDenseLp` (`SimpleFunc.memLp_iff`, `memLp_iff_integrable`, `measure_preimage_lt_top_of_memLp`, …, `Lp.simpleFunc.induction`); 6 `Lp`/`lpMeas` lemmas in `AEEqOfIntegral` and `ConditionalExpectation`; 3 in `StronglyMeasurable/Lp`; `memLp_const_iff` and its two `eNorm` forms |
| a hypothesis added | 8 | `p ≠ 0`: `SchwartzMap.memLp`, `SchwartzMap.norm_toLp`, `UniformIntegrable.memLp` and its two `_of_` forms, `Filtration.memLp_limitProcess_of_eLpNorm_bdd`, `Submartingale.memLp_limitProcess`; `[BorelSpace E]`: `memLp_id_of_self_sub_integral`, whose `omit … in` went |
| hypotheses added, and an explicit argument made implicit | 5 | `MemLp.norm_rpow_div`, `enorm_rpow_div`, `eNorm_rpow_div`: `(q)` → `{q}`, with `p = 0 → q ≠ 0` and `q ≠ ⊤`; `SchwartzMap.coeFn_toLp`, `injective_toLp`: `(p)` → `{p}`, with `p ≠ 0` |
| restated to follow the definitions | 4 | `memLp_iff`, `Lp.coe_mk`, `Lp.coeFn_mk`: `eLpNorm` → `inhmgELpNorm`; `eLpNorm_add_lt_top`: hypotheses `MemLp f p μ` → `eLpNorm f p μ < ∞`, what `MemLp` meant before |
| a name reused | 1 | `Kernel.HasSubgaussianMGF.isFiniteMeasure` |

12 of the 13 that gain a hypothesis no longer hold as stated at `p = 0`, or at `q = ⊤` for
`rpow_div`. A Schwartz function's support need not have finite measure, so `SchwartzMap.memLp`
needs `p ≠ 0`. `toLp` is now `0` at `p = 0`, "the junk value `0` … to keep it a total
function", which is one of the three definition bodies changed. The 13th,
`memLp_id_of_self_sub_integral`, assumes `[BorelSpace E]` for its new `p = 0` case. Each of
the 13 breaks a caller that does not supply the new hypothesis.

Each of the five that make an argument implicit also breaks a caller that passes the argument
by position. The PR's description does not mention them. The comment diffs the first 10
statements of a section (`MAX_STATEMENT_DIFFS`). Here those are `isFiniteMeasure`, which has a
note and no diff, the four `SchwartzMap` lemmas, and six that only drop `p ≠ 0`. So the three
`rpow_div` lemmas appear as names only.

This is #45526's proposal again, a class "hypotheses removed" (`STATUS.md`, item 4). It would
take the 19 out and leave 18 statements that callers may have to change, ahead of the diff
budget. Two of the 8 in the second group read as "conclusion changed": `statement_parts` stops
at `⨆ n, eLpNorm (X n) p P < ⊤ → …`, a binder notation with a top-level comma. It is the same
limit as #45526's `∀ j < n,`. Unlike #45526, where 363 of 364 statements only lost
hypotheses, this PR is mixed, so the class would help without covering everything.

## Definitions, and what mentions them

The three definition bodies changed are `MemLp`, `Lp` (its carrier, `{f | inhmgELpNorm f p μ
< ∞}`) and `SchwartzMap.toLp`. A changed definition changes the meaning of everything stated
with it. `semhash`'s `pi` moved for `MemLp` and `Lp`. It also moved for
`MeasureTheory.integral`, which is built on `L1 = Lp E 1 μ`. At `p = 1` the carrier is the
same set, but as a term it is a different one. The dumped modules have 1,245 declarations
whose `t` is the same and whose `st` moved: 1,157 theorems, 76 definitions and 12
constructors and recursors. 315 of their statements mention `MemLp`, 265 more `Lp`, 287 more
an integral, and the other 378 a definition built on these, such as `toLp`. The comparator reads
`semhash` only where the dumper's hashes moved too, so none of the 1,245 is listed. That is
right: the report lists the three definitions, which is where the change is.

## Proofs

Of the 50 proofs changed, the PR's diff touches 14. The other 36 are untouched theorems in
the touched modules. 24 are proved through `memLp_one_iff_integrable`, nearly all as
`rw [← memLp_one_iff_integrable] at hf ⊢`. 4 name `MemLp` or `toLp`. The other 8 reach such
lemmas through tactics. So their proof terms cite `MemLp`, or lemmas stated with it. A
theorem's `pf` resolves each constant it cites through that constant's hash, so `pf` moved.
Their statements do not mention `MemLp`, so `st` held, and the guard on `st` let them
through.

#46072 had 5 such items, from definitions whose only change was in a proof. That write-up
proposed resolving `pf`'s references through proof-erased hashes. That would not help here:
`MemLp`'s and `Lp`'s values really changed. CI would dump all of `Mathlib`, not only the 48
touched modules. So at step 4 this class would list every theorem downstream whose statement
avoids `MemLp`, `Lp` and integrals while its proof goes through them, and the 36 are only the
part of that inside the touched modules. **Decided for step 4** (2026-11-18, `STATUS.md`,
item 4): a proof is listed as changed only when the PR's diff touches it, which here keeps
the 14. Resolving the cited constants by name instead was not taken. On #44011 and #45277,
proofs no line touched have terms that really changed, after attributes changed elsewhere,
and resolving by name would still list them. Measured over every recording in `FINDINGS.md`,
*Proofs changed, and the PR's diff*.

## At steps 2a and 2b, and CI's diff today

| | flags | headline |
|---|---|---|
| every field (step 4) | the 4 | 37 statements changed; … 50 proofs changed |
| 2b | `isFiniteMeasure` | 1 statement changed; 4 deprecations; 1 new name already deprecated; 58 new declarations; 3 docstring changes; 2 module docstring changes |
| 2a | none | 4 deprecations; 1 new name already deprecated; 59 new declarations; 3 docstring changes; 2 module docstring changes |

At 2b, `isFiniteMeasure` is the one statement change kept: another name states its old
statement, with the same `t`. That is the rule decided on 2026-11-15 for #38489's shuffle
(`CI_INTEGRATION.md`, *Step 2*), and this is its second real case. The three aliases wait for
step 4, since `te` differs for each, as #45526's three did. At 2a nothing is flagged, and
`shippedCheck.py` finds that #101's comparator classifies both recordings as the prototype
does.

CI's summary comment already has step 1's names diff, computed at `4293ee9`: "+62 −1", with
the one `-` the removal the author then fixed. It cannot show the other three flags, whose
names are on both sides, nor connect the stray alias's `+` line to the `-`.

## What it says about the tool

* **On a refactor of a core definition, every flag is real, and three are invisible to a
  diff of names.** Two kinds: a name reused for a new statement, and aliases whose targets
  state something else.
* **The names diff already shipped seems to have worked.** It showed the one removed name,
  and the next commit, less than two hours after the Build, was "missing deprecation".
* **A misplaced alias that is not part of a rename went unremarked.** The last-component
  pairing (*A stray alias*), made from it, points at it on both commits.
* **The statement class mixes generalisations with breaking changes.** 19 of 37 only drop
  `p ≠ 0`. The 5 that make an argument implicit break callers that pass it by position, and
  3 of them get no diff because of the budget. The hypotheses-removed class would split them.
* **The guard on `st` does a lot of work here**: 1,245 declarations that mention a changed
  definition stay out of the report. The proof class has no such guard, and lists 36
  theorems the PR did not edit (*Proofs*).

## Files

* `46064.{base,head}.jsonl`, `46064.{base,head}.sem.jsonl`: the dumps, pruned to the rows the comparison reads (`pruneDumps.py`): 2.2 MB of the full 4.1 MB.
* `46064.report.txt`, `46064.md`, `46064.json`: the comparison, derived from them by `regenFixtures.sh`.
