# Case study: #45277, `chore(Algebra/Homology): remove about 500 set_option`

| | |
|---|---|
| PR | [#45277](https://github.com/leanprover-community/mathlib4/pull/45277), by joelriou, from a fork; opened 2026-10-25, and open and unreviewed when recorded on 2026-11-16 |
| head | `e0fb59d473c2` (2026-11-16), the PR's newest commit, a merge of master, whose `Build` succeeded. First recorded at `4f2c299860eb` (2026-11-14), its first parent (*The merge of master*) |
| base | `a8754b1890a7` (2026-11-16), its merge base with master, and the reference commit of CI's summary. #44011 is in it, as `35ef46b569b` |
| toolchain | v4.36.0-rc2 |
| size | 109 modules modified, none added or deleted; +413 −943 lines |
| run | 205 s with `caseStudy.sh 45277 WORKTREE OUTDIR e0fb59d473c2`; nothing compiled locally |

The PR is #44011's sequel: it removes the `set_option backward.…` lines from the rest of
`Algebra/Homology/` and from 20 modules outside it, in `CategoryTheory`, `AlgebraicTopology`
and `RepresentationTheory` (CI's tech-debt table: −229 `defeqAttrib.useBackward`, −192
`isDefEq.respectTransparency`, −72 `respectTransparency.types`, −6 adaptation notes, −3
`erw`). Mostly it does that as #44011 did, by making definitions `implicit_reducible`, 194
attribute lines, 152 of them beside a `@[simps]`. But the description says nothing more, and
the PR also changes API: it restates a class field, drops a hypothesis from two lemmas,
removes an instance, names another, makes `HomotopyCategory` reducible, and rewrites eight
definitions in group (co)homology. The report finds all of it, and the effect of the
reducibility changes on generated lemmas, which the source does not show.

`45277.md` is the report: the `#### Declarations diff (Lean)` section that the comparison would
put in the PR's summary comment. Not posted.

## Result

**Shape: mixed (removals + statement changes + additions + attribute changes + docstring
changes + instance renames).** 1 removal without deprecation; 19 statements changed; 19
definition bodies changed; 6 new declarations; 196 attribute changes (+1 generated copy; +494
lemmas now used by `dsimp`); 1 docstring change; 1 instance renamed without an alias; 180
proofs changed. **One item needs attention, `instQuiverArrow`, and the answer is that no
deprecation is needed** (*The flagged instance*). Every class, checked against the source at
both commits:

* **24 statements changed, all real, in four groups** (*Statements*), 19 of them listed: a
  class field restated, with the five declarations Lean made for the class listed under it; a
  hypothesis dropped from two lemmas and their four generated copies; seven `@[reassoc]`
  lemmas reassociated; five `@[simps]` lemmas whose right side changed. Only 3 of the 24 are
  a line the PR changed.
* **24 definition bodies changed** (*Bodies*), 19 of them listed: 12 rewritten by the PR, 3
  elaborated differently now that `HomotopyCategory` is reducible, 4 that differ only in an
  instance path, and 5 that Lean made for `TensorSigns`, listed under its field.
* **196 attribute changes, all real.**
  * **188 definitions semireducible → `implicit_reducible`**, and `kernelFork` and
    `cokernelCofork` in `HomologicalComplex.extend`, which also lose `@[simp]`, written on
    the definition, for `@[simps!]`: "−simp-unfold". `simp` no longer unfolds them, and their
    four new projection lemmas, `kernelFork_pt` and the rest, are the 4 of the 6 new
    declarations. `ComplexShape.down` is listed under `ComplexShape.up`, "likewise
    `ComplexShape.down`, generated from it": `@[to_dual (attr := simps!, implicit_reducible)
    down]`. Its one lemma now used by `dsimp`, `down_Rel`, goes with it: "and 2 lemmas `up_…`
    and `down_…`". The dumps have 191 definitions made `implicit_reducible`, and the source 194
    attribute lines, one of which makes two: the 4 left over are in `Factorizations/CM5a`,
    a module in which all but 4 lemmas are private, and the dumper skips private
    declarations.
  * **`HomotopyCategory`, semireducible → reducible**: `@[reducible] def`. A type synonym made
    reducible, so that instances on `CategoryTheory.Quotient (homotopic V c)` apply to it.
    One of 196, it was not among those the comment showed; now it leads the class, which is
    listed by note (*What it says about the tool*).
  * **5 lemmas "now used by `dsimp`"**, listed on their own: `Cocycle.comp_coe`,
    `precomp_coe`, `postcomp_coe`, `leftHomologyData_i_hom_apply` and
    `linearLeftHomologyData_i_hom_apply`, in `HomotopyCategory.HomComplex` and
    `HomComplexCohomology`. The definitions they are named after were `implicit_reducible`
    already; what changed is that `HomComplex.Cocycle`, the type, now is too.
  * `CofFibFactorizationQuasiIsoLE.functor`, made an `abbrev`, is not in it, rightly: it is
    in `CM5a` too.
* **No local attribute is in it, rightly**: 3 `@[local implicit_reducible]`, 3 `attribute
  [local implicit_reducible] … in` lines, and `attribute [local implicit_reducible] extend`
  in a section.
* **6 new declarations, and 1 instance renamed**: `homologyMap_comp_assoc` from a new
  `@[reassoc]`, `HomotopyCategory.shift_homologyFunctor`, a new `@[simp]` lemma, the 4
  projection lemmas above, and `instIsRelIffMk'` named `IsRelIff.mk'`, listed as "instances
  renamed without a deprecated alias". CI's Lean diff says "**+12** new declarations, **−3**
  removed declarations": the same names, `instQuiverArrow`, and 6 `congr_simp` names, 5 new
  and `kf.congr_simp` gone, which the report lists under *Not counted as changes*. The
  report's own count is +13: `Arrow.isoMk.congr_simp` is new in the 109 modules, and not new
  in `Mathlib`, which is what CI reads. CI's list does not have it, so at the base it was
  realised in a module the PR does not touch, which `runPR.sh` does not dump.
* **1 docstring reworded, and the PR made a mistake there**: `Precylinder.unop`'s "The
  pre-path object obtained from a cylinder" is now "The pre-path object object obtained …".
* **180 proofs changed**, among them the 6 `IsRelIff` instances, `by dsimp [embeddingUpNat];
  infer_instance` and the like, now `.mk' ..`, which CI's regex diff lists.
* **Not counted as changes (62)**: 54 statements that differ only in an instance path (*The
  `Arrow` instance*), and 8 auxiliary declarations realised on demand.
* **`midπ_π`, whose statement is now `dsimp% …`, is not in it, rightly**: it is in `CM5a`.

## Statements

None of the 24 is a T2: each prints differently.

* **`ComplexShape.TensorSigns.ε'_succ`, a class field, restated**: `ε' q = - ε' p` is now
  `ε' (.ofAdd q) = - ε' (.ofAdd p)`. `ε'` is a `Multiplicative I →* ℤˣ`, and `q : I` was
  accepted only by unfolding `Multiplicative I`. Every instance of `TensorSigns` outside
  `Mathlib` has to prove the new form, and a `rw [ε'_succ]` now rewrites `ε' (.ofAdd q)`. Lean's
  `mk`, `rec`, `casesOn`, `recOn` and `mk.noConfusion` state the field, so all five changed
  with it; they are 5 of the 24, and listed under it, with the two whose bodies alone changed:
  "_(and the 7 declarations Lean made for `ComplexShape.TensorSigns` that changed with it)_"
  (*What it says about the tool*).
* **`alternatingConst_iCycles_even_comp` and `_odd_comp` drop the hypothesis `hpj : c.Rel
  (c.prev j) j`**: their proofs no longer need it. A generalisation. A caller that passed it
  breaks, and nothing in `Mathlib` called them at the base. Their `_assoc` and `_apply`
  copies, from `@[reassoc (attr := simp), elementwise (attr := simp)]`, change likewise: 6 of
  the 24.
* **7 `@[reassoc]` lemmas whose source did not change**:
  `Precylinder.symm_i_assoc`, `Cylinder.symm_i_assoc`, `PrepathObject.symm_p_assoc`,
  `PathObject.symm_p_assoc`, `HomotopyCategory.homologyFunctor_shiftMap_assoc`,
  `DerivedCategory.shiftMap_homologyFunctor_map_Qh_assoc` and
  `CochainComplex.mappingConeCompTriangle_mor₃_naturality_assoc`. At the base their right
  sides were not reassociated: `symm_i_assoc` said `P.symm.i ≫ h = ((braiding A A).hom ≫ P.i)
  ≫ h`, and says `… = (braiding A A).hom ≫ P.i ≫ h` at the head, which is what `@[reassoc]`
  is for. `h : P.symm.I ⟶ Z`, and `Category.assoc` could not match `P.symm.I` with `P.I` while
  `symm` was semireducible. The PR makes the four `symm`s and `mappingConeCompTriangle`
  `implicit_reducible`, and `HomotopyCategory` reducible, which is presumably what the two
  lemmas about it needed; `@[reassoc]` then does its job. A fix, made by an attribute on
  another declaration, that no line of the diff shows.
* **5 `@[simps!]` lemmas whose right side changed, in `SpectralObject`**:
  * `SpectralSequence.homologyData_left_K`, `_left_i` and `_right_p` go one step further:
    `….left.K = (HomologyData.kf …).pt` is now `… = X.E (homOfLE ⋯) (homOfLE ⋯) (homOfLE ⋯)
    …`. `homologyData` itself is now `implicit_reducible`, and `simps!` unfolds through it.
    `kf.congr_simp`, which a `simp` call realised at the base, is no longer needed. All
    three are `simp` lemmas, so `simp` now rewrites to `X.E …`.
  * `dHomologyData_iso_hom` and `_iso_inv` go the other way: `….iso.hom = 𝟙 (X.E f₂₃ f₄ f₅₆
    …)` is now `… = 𝟙 ((ofEpiMonoFactorisation.leftHomologyData (X.dShortComplex …) ⋯.fIsKernel
    ⋯.gIsCokernel ⋯).H)`. `dHomologyData`'s attributes did not change; what did is that
    `set_option backward.isDefEq.respectTransparency false` no longer precedes it, and
    `simps!` no longer reduces the object. The base had an `#adaptation_note` saying exactly
    this, "`respectTransparency.types true` changes the auto-generated lemmas' signature",
    on another declaration, `spectralSequenceHomologyData`: the PR removes the note and the
    option there, and those lemmas keep their statements.

## Bodies

* **Rewritten by the PR (12)**: `instCategoryArrow` (*The `Arrow` instance*), `ComplexShape.ε`
  (`TensorSigns.ε' c (.ofAdd i)`), `instTensorSignsIntUp` and `instTensorSignsNatDown` (`ε'`
  now `fun i ↦ Int.negOnePow i.toAdd`), and `H1Iso`, `H2Iso`, `isoCocycles₁` and
  `isoCocycles₂` in `groupCohomology`, and their four counterparts in `groupHomology`, which
  `cyclesMapIso' …` and `leftHomologyMapIso' …` become `cyclesMapIso … ≪≫ ….cyclesIso` and
  `homologyMapIso … ≪≫ ….homologyIso`. Their statements are the same.
* **Elaborated differently, from the same source (3)**: `instCategoryHomotopyCategory`,
  `HomotopyCategory.instPreadditive` and `HomotopyCategory.instLinear`, now that
  `HomotopyCategory` is reducible: `inferInstanceAs <| Category (Quotient (homotopic V c))`
  elaborates to another term.
* **An instance path (4)**: `Arrow.Hom.left`, `Arrow.Hom.right`, `Arrow.squareToSnd` and
  `homotopyCofiber.mapArrowHom`, whose sources did not change. Their binders' types are
  `f ⟶ g` in `Arrow T`, and their statements are T2s too.
* **Made by Lean for `TensorSigns` (5)**: `casesOn`, `recOn`, `noConfusion`,
  `noConfusionType` and `mk.noConfusion`, listed under `ε'_succ` (*Statements*).

## The `Arrow` instance

`Arrow.lean` changes in one place:

```diff
-instance : Quiver (Arrow T) where
+instance : Category (Arrow T) where
   Hom := Arrow.Hom
-
-instance : Category (Arrow T) :=
-  inferInstanceAs <| Category (Comma (𝟭 T) (𝟭 T))
+  __ := (inferInstance : Category (Comma _ _))
```

So `Quiver (Arrow T)` now comes from `Category (Arrow T)`, and every statement that mentions a
morphism of `Arrow T` changes its instance path, from `instQuiverArrow` to
`CategoryStruct.toQuiver`, printing the same: 54 T2s, 44 in `Arrow.lean`, 4 in
`HomologicalComplex` (`Hom.sqFrom`, …), 4 in `HomotopyCofiber`, and 2 in `HomotopyCategory`,
from its reducibility. Here the T2 note, "pretty-prints identically (instance-path
difference)", is right. CI dumps all of `Mathlib`, and would find the same in every module that
states something about morphisms of arrows; this run, of the 109 modules, does not measure how
many.

### The flagged instance

`CategoryTheory.instQuiverArrow`: "instance removed without a deprecation; decide whether one
is needed". Flagged as the comparator flags any instance removed, as #44425's derived
`Inhabited` was. Here none is needed: nothing in `Mathlib` names it, at either side, the
base being master on 2026-11-16, and `Quiver (Arrow T)` still resolves, through
`Category`. At step 2a, which cannot tell a removed instance from a renamed one, it is
listed and not flagged.

## At steps 2a and 2b

The comparator's 2a half, mathlib-ci #101 (`c4bb0b8`), classifies this recording as the
prototype does at 2a (`shippedCheck.py`), nothing flagged. The prototype's report at 2a says
"2 removals or renames without deprecation; 7 new declarations; 196 attribute changes (+1
generated copy; +494 lemmas now used by `dsimp`); 1 docstring change", in 13.2 KB with every
name linked, 5.0 KB without links. 2b adds the
instance rename and flags `instQuiverArrow`.

**Neither says anything of the 24 statements or the 24 bodies.** That is the hold-back
decided on 2026-11-11 (`CI_INTEGRATION.md`, *Step 2*): without `s`, a statement whose `t`
changed may be a T2, and without `semhash`, a body may only mention a renamed name. Here,
reporting every changed `t` would have listed 78, 54 of them the `Arrow` instance path. Of the
recordings, only #45097, 8 lemmas generalised in place, also has statement changes held back
at 2b; that was the whole of its PR. Here they are a class field restated, a hypothesis
dropped, and generated lemmas that changed with no line of the diff on them. Step 3 is what
shows them.

## The merge of master

First recorded at `4f2c299860eb` against `bbff2954fe5e`, on 2026-11-16, when the PR was in
conflict with master. The author merged master at 06:03 UTC that day, as `e0fb59d473c2`, and
this is the recording at it, against the new merge base `a8754b1890a7`, 14 commits later.
`4f2c299`'s recording is replaced; it is in this repository's history, at `eafe5a2`.

**The merge changes none of the PR's files**: they are the same at both heads. The conflict
was master's #46059, a bot's removal of unneeded `set_option` lines, which removed 20 of this
PR's, in 8 of its modules. So the PR now removes 20 fewer, −943 lines and not −963, and
`ExactSequenceFour`, whose only change was two of them, has left its diff; its lines added are
the same. CI's tech-debt table moved by those 20, and its Lean diff of names did not.

**The report is the same, but for two proofs.** `ShiftSequence.shiftIso_hom_app` and
`shiftIso_inv_app` had `set_option backward.defeqAttrib.useBackward true in` before them,
which #46059 removed, so their proofs are now the same at the base: 180 proofs changed, not
182. Every other item is as it was, word for word, and so are the 2a and 2b reports, #101's
classification (`shippedCheck.py`) and the comment. Of the rows recorded, 56 of the
base's moved their line numbers, in 6 of the 8 modules, and nothing else moved; the comparison
found no difference that `4f2c299`'s did not.

## What the review asked

Nothing yet: no review and no review comment when recorded. The author resolved conflicts with
master on 2026-11-14, mathlib's bot reported new ones on 2026-11-16 at 05:21 UTC, and the
author resolved those at 06:03 UTC (*The merge of master*).

## What it says about the tool

* **The report finds the API changes in a PR described as removing options**, and says what
  each is: a field restated, a hypothesis dropped, an instance removed and another named, a
  type made reducible. A reviewer of a 109-file chore would otherwise have to find them by
  reading.
* **It finds what the source does not show**: 7 `_assoc` lemmas that `@[reassoc]` now
  reassociates, and 5 `simps` lemmas that state something else, each because of an attribute
  on another declaration, or an option removed. No diff, of lines or of names, shows those.
* **A bug, since fixed: a lemma that `dsimp` now uses, named after a generated copy, was
  dropped.** The dumps have 499 lemmas newly `@[defeq]`. When first recorded, the report
  listed 493 under 149 definitions and 5 on their own; the 499th, `ComplexShape.down_Rel`,
  was in neither. `fold_dsimp_gains` put it under `ComplexShape.down`, and `fold_copies`
  then folded `down` into `up` as its generated copy and kept only `up`'s item. Now the
  copy's lemmas go with it into the source's item, and the line names them after the copy:
  "and 2 lemmas `up_…` and `down_…`, now used by `dsimp`". 494 are listed under 150
  definitions. #101's comparator had the same bug, fixed the same way (`c4bb0b8`).
* **The names Lean makes for a class were listed one by one, since fixed**, when a field's
  statement changed: `ε'_succ` is one line of the diff and was 11 items, 6 statements and 5
  bodies. Their diffs took 4 of the comment's 10 and 5 KB, so `ε'_succ`'s own, the one that
  matters, was not shown. Now the 7 names, with the constructor, are listed under the field
  when it is the structure's one field restated and they changed in nothing else
  (`fold_made_for_fields`): "_(and the 7 declarations Lean made for
  `ComplexShape.TensorSigns` that changed with it)_", and the JSON names them. 19 statements
  and 19 bodies are listed, and the field's diff is shown, with three more of the `@[reassoc]`
  lemmas'. No other recording moved.
* **The one unusual reducibility change was hidden, since fixed.** `HomotopyCategory` →
  reducible was in "…and 154 more in 51 other modules", behind 188 lines of "semireducible →
  `implicit_reducible`", and `kernelFork`'s "−simp-unfold" was shown only because its module
  sorts early. #44011's write-up said that grouping a class's items by note would read
  better, and waited for a second PR; this is the second. Now an attribute class too long to
  list whole, one note covering most of it, is listed by note (`note_groups`): the notes that
  cover few items first, each with its names, then the note that covers most as a count per
  module, the modules holding most first. Here: "reducibility semireducible → reducible (1)",
  `HomotopyCategory`; the two "−simp-unfold"; the 5 "now used by `dsimp`"; then
  "reducibility semireducible → implicit_reducible (188 in 65 modules; +1 generated copy;
  +494 lemmas now used by `dsimp`)", with 32 of the 65 modules within the cap of 40. The
  text report and the JSON still list every name.
* **4 bodies that differ only in an instance path are listed as changed**, beside the
  statements that are T2s for the same reason. Without the bodies' printed text the
  comparator cannot tell them apart, and `semhash`'s `pi` differs for all four too, so step 4
  lists them as well. 3 more are elaborated differently from the same source. Not proposed:
  one PR.
* **The flag on `instQuiverArrow` is right by the rule, and the answer is no.** Not proposed:
  one recording, and #44425's removed instance was real.
* **The report is 29.0 KB**, under GitHub's 65,536 characters, with links to its modules
  and to the one name in the warning box: with a link on every name it is 41.6 KB, past the
  30,000 characters at which a section's other names lose their links
  (`LINKED_SECTION_LIMIT`). Its 10 statement diffs, the
  comment's most, are 3.5 KB of it, one binder or hypothesis per line (`statement_lines`);
  as both statements whole they were 16.2 KB, and the report 41.6 KB. At 2a it is 13.2 KB,
  every name linked.
* **The pruned dumps are 4.0 MB** with the `semhash` files, 2026 and 2036 rows, the largest
  case study: 180 proofs, 499 lemmas and 54 T2s are rows the comparison reads.

## Files

* `45277.md`: the report.
* `45277.{base,head}.jsonl`, `45277.{base,head}.sem.jsonl`: the dumps, pruned to the rows the
  comparison reads (`pruneDumps.py`).
* `45277.report.txt`, `45277.json`: the comparison in full, derived from the dumps by
  `regenFixtures.sh`.

`Test45277` in `tests/api_fingerprint/test_case_studies.py` pins what is said here.
