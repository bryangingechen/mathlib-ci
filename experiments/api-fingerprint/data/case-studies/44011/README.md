# Case study: #44011, `chore(Algebra/Homology/ShortComplex): remove set_option`

| | |
|---|---|
| PR | [#44011](https://github.com/leanprover-community/mathlib4/pull/44011), by joelriou, from a fork; opened 2026-09-20, and open, on the maintainer queue since 21:40 UTC, when recorded on 2026-11-11 |
| head | `0552d38155a4` (2026-11-10), the PR's newest commit, whose `Build` succeeded |
| base | `862047ba60db` (2026-11-10), its merge base with master, and the reference commit of CI's summary |
| toolchain | v4.36.0-rc2 |
| size | 18 modules modified, none added or deleted; +260 −473 lines |
| run | 133 s with `caseStudy.sh 44011 WORKTREE OUTDIR`; nothing compiled locally |

The PR removes all 205 `set_option backward.…` lines from `Algebra/Homology/ShortComplex/`
(CI's tech-debt table: −86 `defeqAttrib.useBackward`, −107 `isDefEq.respectTransparency`, −12
`respectTransparency.types`). It does that by making definitions `implicit_reducible`, mostly
beside their `@[simps]`, so that the lemmas `simps` generates hold at the transparency `dsimp`
uses. And it "reverts part of #45589", merged on 2026-11-05, "which made too many things
globally `implicit_reducible`": `ShortComplex.leftHomology` and `ShortComplex.cycles` go back
to plain definitions, unfolded only where a proof needs it, by `attribute [local
implicit_reducible] … in`. The aim, says the description, is to keep the homology definitions
apart so that they can one day be unexposed.

`44011.md` is the report: the `#### Declarations diff (Lean)` section that the comparison would
put in the PR's summary comment. Not posted.

## Result

**Shape: mixed (additions + attribute changes).** 7 new declarations; 84 attribute changes
(+251 lemmas now used by `dsimp`); 70 proofs changed. **Nothing needs attention.** Every
class, checked against the source at both commits:

* **84 attribute changes, all real.**
  * **78 definitions semireducible → `implicit_reducible`**: 71 written `@[simps,
    implicit_reducible]` or `@[simps!, implicit_reducible]`, and `LeftHomologyData.ofHasKernel`,
    `RightHomologyData.ofHasCokernel`, `limitCone`, `colimitCocone`,
    `RightHomologyData.ofEpiOfIsIsoOfMono`, `RightHomologyData.ofEpiOfIsIsoOfMono'` and
    `RightHomologyData.ofIso`. 69 of them list the lemmas named after them that `dsimp` now
    uses, 251 in all, such as "_(and 3 lemmas `opMap_…`, now used by `dsimp`)_" (*256 lemmas
    `dsimp` now uses*).
  * **`ShortComplex.leftHomology` and `ShortComplex.cycles`, `implicit_reducible` →
    semireducible**: the two of #45589's attributes in these files that it takes back. Its
    others, on `HomologicalComplex.cycles` and the rest, are in files this PR does not touch.
  * **`SnakeInput.P` and `SnakeInput.P'`, semireducible → reducible**: `def` made `abbrev`.
  * **`SnakeInput.L₁_f_φ₁` and its `_assoc`, −simp**: `@[reassoc (attr := simp)]` made
    `@[reassoc]`. `L₀'` now has `@[simps]`, so `L₀'_f : S.L₀'.f = pullback.lift S.L₁.f 0 _` is a
    `simp` lemma, and `L₁_f_φ₁`'s left side, `S.L₀'.f ≫ S.φ₁`, is no longer in simp normal form.
* **The 38 local attributes are not in it, rightly.** 37 `attribute [local implicit_reducible]
  … in` lines (on `leftHomology` 17 times, `rightHomology` 14, `cycles` 10, `opcycles` 6,
  `homology` 3) and one `@[local implicit_reducible]` on `homology` never reach an olean. The
  dumps agree: `rightHomology`, `opcycles` and `homology` are semireducible on both sides.
* **7 new declarations**: `L₀'_X₁`, `L₀'_X₂`, `L₀'_X₃`, `L₀'_f` and `L₀'_g` from `L₀'`'s new
  `@[simps]`, and `leftHomologyMap_op_assoc` and `rightHomologyMap_op_assoc` from a new
  `@[reassoc]` on each. CI's Lean diff says "**+7** new declarations, **−0** removed
  declarations", the same 7.
* **No definition body changed**, rightly. As first recorded, the report listed three,
  `LeftHomologyMapData.op`, `RightHomologyMapData.op` and `SnakeInput.functorP`, which differ
  only in their proofs (*Three bodies changed, in their proofs*). The hasher now erases proofs.
* **`CategoryTheory.Limits.Fork.ext.congr_simp`, "realised in `ShortComplex.LeftHomology`
  (was `ShortComplex.Exact`)"**, under *Not counted as changes*: right. It is a reserved name,
  realised on demand (`rs` on both sides) in the first module whose `simp` call needs it. A
  proof in `LeftHomology` now does. Its statement is the same. As first recorded, the report
  listed it as a move, which put "moves" in the shape.
* **No statement changed**, rightly. As first recorded, `SnakeInput.functorP_map` was a T2,
  "pretty-prints identically (instance-path difference)", which it is not: the statement cites
  the proofs `functorP` passes to `pullback.map`, which are `functorP._proof_2` and `_proof_4`
  at the base and `_proof_1` and `_proof_3` at the head. That was all that differed.
* **70 proofs changed**, among them the 10 `Mono` and `Epi` instances CI's regex diff lists,
  whose `by dsimp …; infer_instance` became `inferInstanceAs …`.

## 256 lemmas `dsimp` now uses

Lean tags a generated `rfl` lemma, such as a `@[simps]` projection, `@[defeq]` when it holds at
implicit transparency, which unfolds only reducible and `implicit_reducible` definitions and
instances. `dsimp` uses `@[defeq]` lemmas. One that holds only at default transparency is
tagged `@[backward_defeq]` alone, and `dsimp` uses it only under `set_option
backward.defeqAttrib.useBackward true`, the option this PR removes 86 times. So the PR's real
change to the API is to the lemmas: which ones `dsimp` uses. As first recorded, the dumper
recorded the cause, reducibility, but not the tag. `defeqProbe.lean`, in this directory,
records the tags (`44011.{base,head}.defeq.jsonl`), and since 2026-11-11 the dumper records
`defeq` in `a` too, from which the report lists the 251 under their definitions:

* **251 lemmas went from `@[backward_defeq]` to `@[defeq]`**: the `@[simps]` lemmas of 69 of
  the 78 definitions made `implicit_reducible` (`opMap_τ₁`, `HomologyData.ofZeros_left`,
  `SnakeInput.functorP_obj`, …), all `simp`. In the 18 modules, 126 of 708 tagged theorems
  were `@[defeq]` at the base and 382 of 713 at the head.
* **The 5 new `L₀'_…` lemmas are `@[defeq]`.**
* **None lost `@[defeq]`**, in the 18 modules, nor in 22 that the PR does not touch: those
  under `Algebra/Homology`, `CategoryTheory/Abelian` and `RepresentationTheory/Homological`
  that say `cycles` or `leftHomology` (253 tagged theorems on each side, all the same). A loss
  is what taking `implicit_reducible` off `leftHomology` and `cycles` could have caused: a
  `simps` lemma that unfolds one of them stops being a `dsimp` lemma, silently, and downstream
  `dsimp` calls stop using it. The hand-written `leftHomologyData_H : S.leftHomologyData.H =
  S.leftHomology := rfl` is `@[defeq]` on both sides, as is `rightHomologyData_H`, whose
  definition was never `implicit_reducible`. A hand-written `:= rfl` lemma is tagged
  `@[defeq]` whatever its definition's reducibility, as a two-line example shows: only
  generated ones follow it.

## Three bodies changed, in their proofs

`LeftHomologyMapData.op` and `RightHomologyMapData.op` dropped three proofs each, `commp :=
Quiver.Hom.unop_inj (by simp)` and the like, for the structure's default tactic. `functorP`
dropped `map_id` and `map_comp` the same way, now that `P` is an `abbrev`. Their data are
untouched. Printed with `pp.all`, `LeftHomologyMapData.op` is the same term on both sides up
to the numbers of the auxiliary proofs it cites: `_proof_4`, `_5`, `_6` at the base, `_proof_2`,
`_4`, `_6` at the head. `v` hashes those names, so it moved.

`semhash`'s `pi`, which resolves an auxiliary proof by its statement, moved too. The
statements print the same, but the `Quiver` instance on `Cᵒᵖ` in them is `Quiver.opposite` at
the base and `CategoryStruct.toQuiver (Category.opposite)` at the head, presumably because the
explicit proof and the default tactic elaborated the goal differently. In `functorP`, `map_id := fun x =>
functorP._proof_1 x` became `map_id := functorP._proof_2`, an eta-expansion.

`bodyProbe.lean`, in this directory, hashes each definition's body with every proof erased: an
application headed by a theorem, or a `fun` whose body is one. That is sound: two bodies that
differ only in proofs are definitionally equal. Of the 672 definitions in the 18 modules, 7
have different raw hashes, and **none differs once proofs are erased**
(`44011.{base,head}.bodies.tsv` keep the 7). At steps 2 and 3, without `semhash`, the report
listed the same 7 as definition bodies changed, and `semhash` excused four,
`LeftHomologyData.copy` and three `…OfIsLimitKernelFork`, whose `pi` agrees. The dumper now
hashes `v` and `t` with proofs erased in the same way, and none of the 7 differs.

## What the review asked

Whysoserioushah, who wrote #45589, reviewed the head on 2026-11-11 from 20:48 UTC and put it on
the maintainer queue at 21:40: "Thanks! This PR looks wonderful!". Of the six comments, one is
about the API, on `homology`'s `@[local implicit_reducible]`: "Could you please briefly explain why should
they only be `local implicit_reducible` and not global? Is it because of performance reasons
like you don't want the kernel to keep unfolding it?" Not answered when recorded. The report
answers which are global now: the 78 it lists, with `leftHomology` and `cycles` taken back. The
local ones are, rightly, in no dump. The other five comments suggest shorter proofs.

`!bench` on 2026-11-07, at `f5f2530`, found nothing significant overall, and +3.28%
instructions for `ShortComplex.RightHomology`.

## What it says about the tool

* **A PR that changes no statement reads correctly**: every attribute change is real, and the
  new names are exactly CI's. As first recorded it also had five items of noise, the three
  bodies, the T2 and the move below, which made the shape "statement changes + … + moves" for a
  PR that changed neither. Two changes cleared them, below.
* **It recorded the cause and not the effect.** The 78 reducibility changes were listed; the
  251 lemmas that `dsimp` now uses were not, and a lemma that stopped being a `dsimp` lemma
  would not have been either. That is the change a reviewer of this kind of PR wants to see,
  and there are many: mathlib still has 2141 `useBackward` options. Now the dumper records
  `defeq` in `a`, one tag lookup per theorem, and the report says "now used by `dsimp`" or "no
  longer used by `dsimp`", flagging the second on a `simp` lemma. A gain is listed under the
  definition it is named after, when that definition's reducibility changed, so the 251 add
  no lines: "84 attribute changes (+251 lemmas now used by `dsimp`)".
* **Proofs inside definitions and statements made noise.** Lean abstracts them as
  `foo._proof_n`, and both `v` and `t` hashed the names, so the three bodies and the T2 here
  were a renumbering. `semhash` does not help where the auxiliary proof's statement changed in
  an instance path. The hasher now erases proofs before hashing `t`, `te` and `v`, as
  `bodyProbe.lean` does, which clears all four at every step. It is sound by proof irrelevance
  and costs a lookup per constant, once per application spine. Every recording was dumped
  again; no other report moved.
* **A reserved name realised in another module was reported as a move.** `rs` names were
  collapsed as noise when added or removed, but not when moved, and the one here put "moves"
  in the shape. Now it is listed with the auxiliary declarations, as "realised in
  `…LeftHomology` (was `…Exact`)".
* **The T2's wording was wrong here.** "pretty-prints identically (instance-path difference)"
  is what T2 says of every statement whose `t` differs and whose `s` does not, but this one was
  a renumbered proof. With proofs erased it is not a T2 at all.
* **"−simp" could say why.** `L₁_f_φ₁` lost `simp` because the new `simp` lemma `L₀'_f`
  rewrites a subterm of its left side. The comparator could check whether an added `simp`
  lemma's left side is the head of a subterm of the lost one's, but has no terms to match
  against, only hashes and printed statements. Not proposed.
* **84 attribute changes, listed by module, were mostly one line repeated**, "reducibility
  semireducible → implicit_reducible", 78 times across 12 modules, and the 6 others all fell
  past the class's cap of 40. Since #45277 showed the same, such a class is listed by note:
  the three notes that cover 2 each first, with their names, then "reducibility semireducible
  → implicit_reducible (78 in 12 modules; +251 lemmas now used by `dsimp`)" as a count per
  module (`45277/README.md`, *What it says about the tool*).
* **The report is 15.5 KB**, every name linked; 25.8 KB before the attributes were listed by
  note.

## Files

* `44011.md`: the report.
* `44011.{base,head}.jsonl`, `44011.{base,head}.sem.jsonl`: the dumps, pruned to the rows the
  comparison reads (`pruneDumps.py`). The 246 lemmas newly `@[defeq]` that were not already
  in them were added with `defeq`; they have no `semhash` rows.
* `44011.report.txt`, `44011.json`: the comparison in full, derived from the dumps by
  `regenFixtures.sh`.
* `defeqProbe.lean` and `44011.{base,head}.defeq.jsonl`: the `defeq` probe, run on the 18
  modules and the 22 downstream ones, with every theorem that has either tag.
* `bodyProbe.lean` and `44011.{base,head}.bodies.tsv`: the body probe, run on the 18 modules,
  with the 7 definitions whose raw hashes differ.

The probes were run by hand in `.worktrees/api-probe` at each side, after `cache get` for the
modules they read:

```bash
lake env lean --run data/case-studies/44011/defeqProbe.lean OUT.defeq.jsonl MOD…
lake env lean --run data/case-studies/44011/bodyProbe.lean OUT.bodies.tsv MOD…
```

`Test44011` in `tests/api_fingerprint/test_case_studies.py` pins what is said here.
