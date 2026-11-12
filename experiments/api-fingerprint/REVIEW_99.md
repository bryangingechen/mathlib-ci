# Review of mathlib-ci #99 (step 2a's dumper), and what checking it found

Recorded 2026-11-12. The review is copied as received. It was not posted to the PR. The
response was checked against the branch at `31353a1` (`api-fingerprint/dumper`, in
`.worktrees/api-dumper`) and a mathlib4 checkout at v4.36.0-rc2 with all of `Mathlib` built.
Four fixes were then made on top of `31353a1` and pushed as `4fa379f`, and the guard on `x`
narrowed as `099bcb0` (*What was changed*).

## Where to pick up

Agreed by the user, committed on `api-fingerprint/dumper` as `4fa379f` and pushed to #99,
with the guard on `x` narrowed in `099bcb0` (*What was changed*, below). The user chose the shape of 1 and 2 after seeing the
measurements:

1. **`x` is directional**, from the order of `to_dual`'s entries, checked against `g`.
2. **A constructor or structure field takes its type's `g`.**
3. **`l` and `src` are out of `comparable_fields`**, and `value()` returns copies of the
   `EMPTY` lists.
4. **The test dump also has `Mathlib.Order.Defs.PartialOrder`** as a root, for a structure.

Next: carry them onto `api-fingerprint/hasher`, which is stacked on this branch.

Open, with no proposal yet:

* What the empty-extension check should cover beyond what it does (item 4 below).
* Whether to stream rows again (count ranges in a first pass).
* Whether `x` should drop when only one of the two translation maps is empty.

Decided by the user, 2026-11-12:

* **No reply on the PR.**
* **The prototype matches #99**: `apiFingerprint.lean` has the same `x` and `g`, and
  `compareApi.py` reads them (*The prototype*, below).

## The review, as received

> I reviewed PR #99 and found four bugs worth fixing before it merges. Nothing compares these
> fields yet, so the PR summary output doesn't change. But every field ships at schema version
> 1, so changing what one means later costs a version bump. Better to get them right now.
>
> ## Bugs
>
> 1. **`x` points both ways and sometimes at itself** (dumpReasonableDecls.lean:414).
>    `to_dual` records both directions, but `translationSources` reverses every entry it
>    reads. So the hand-written lemma also gets an `x`. In the recorded dump,
>    `upperBounds_union` has `x: lowerBounds_union` and `lowerBounds_union` has
>    `x: upperBounds_union`. That is true of 288 of the 295 `x` rows, and the test asserts this
>    wrong value. Six rows point at themselves, e.g. `isGLB_le_isLUB` has `x: isGLB_le_isLUB`.
>    As it stands, `x` can't tell a translation from its source.
>
> 2. **`g` is true for every structure field and constructor** (dumpReasonableDecls.lean:407).
>    I checked this in Lean v4.36.0-rc2's `Structure.lean`. Line 454 records a field's range
>    from `field.ref` alone, and line 285 does the same for the constructor from `ctor[1]`.
>    With no separate selection range given, `selectionRange` defaults to `range`, which is
>    exactly what the heuristic tests for. So every class or structure field
>    (`Monoid.mul_one`, …) and every `Foo.mk` would get `g: true`. Parent projections like
>    `toFoo` are fine, because they get a separate selection range (line 1439). The test module
>    has no structures, which is why the test misses this. The other fork also flagged
>    `deriving` instances; I didn't check that one.
>
> 3. **The `generatedHeuristic` docstring has its limitation backwards.** It names
>    `@[to_dual (attr := simp)]` as a false negative, but `lowerBounds_union`, made by exactly
>    that attribute, has `g: true` in the dump. Item 2 is the real gap and isn't mentioned.
>
> 4. **The check for extensions that read as empty misses several sources**
>    (dumpReasonableDecls.lean:515). The `reducibilityExtraExt` count is thrown away
>    (`(env, _)`). Nothing counts `reducibilityCoreExt`, `defeqAttr`, docstrings, `protected`,
>    `deprecated`, `aliasExt` or module docs. If a toolchain bump empties one of these, its
>    field stays in the header with no warning. That is the exact failure this PR says it
>    prevents.
>
> ## Design concerns
>
> - **The script now compiles against Mathlib and Batteries internals.** It uses
>   `TranslateData.translations`, the `NameMapExtension` state type and `AliasInfo`. The
>   read-as-empty fallback only covers data that silently goes empty. If an upstream change
>   renames one of these, the script stops compiling inside that PR's own build. That PR then
>   gets a red CI it can't fix, because the script lives here. The weekly smoke check only runs
>   against mathlib4 master, after the fact.
> - **`comparable_fields` now includes `l` and `src`** (apiDump.py:146). The field table at
>   lines 92 and 102 says both are "never compared". The step summary already lists them, and a
>   comparator built on this function would flag every line shift. The rule needs to live in
>   the reader, not only in a Lean comment.
> - **Rows are no longer streamed.** All rows are built and kept in memory before anything is
>   written, only so the `ranged` count is known before the header. That raises peak memory
>   compared with master's dumper on a full `Mathlib` dump. Counting ranges in a cheap first
>   pass would keep the streaming.
>
> ## Smaller points
>
> - apiDump.py:140: `value()` hands out the shared lists in `EMPTY` for `a` and `imp`. A caller
>   that appends to the result corrupts the empty value for every later row. Return a copy or
>   use tuples.
> - If `read_api` raises, `check.errors` is never written, so the smoke check's Zulip report
>   has no details (dumper_smoke_check.yml:93).
> - The test excludes `dep`, `rs`, `dm` and `imp`, and the test module has no aliases, `ext`,
>   `norm_cast` or structures. So those readers have no coverage, which is how item 2 got
>   through.
> - Minor speedups: sort module names on strings computed once rather than calling `toString`
>   in every comparison. Look up `aliasExt` and `declRangeExt` once per declaration rather than
>   two or three times.
> - Two more the review flagged that I didn't check myself:
>   - `a` may miss `@[simp]` on well-founded definitions and `@[simp ←]` lemmas (`unfoldThms`
>     and `bwd` are collected but never used).
>   - `push_cast` may be indistinguishable from move or squash `@[norm_cast]` lemmas, since
>     `norm_cast` fills the same extension.
>
> I couldn't run Lean here, so item 2 comes from reading the Lean source rather than from a
> dump. Running the dumper on a module with a structure would confirm it. I haven't posted
> anything to the PR. Should I leave these as inline comments there?

## Response

### The four bugs

**1. `x` both ways: true, and fixable.** (First recorded here as "only the wording can be
fixed"; the order of the entries turned out to say which side is which, below.)

* The recorded dump (`tests/decls_diff/data/order-bounds-basic/api.jsonl`) has 295 `x` rows:
  282 mutual, 6 pointing at themselves, 7 pointing at a name with no row (below).
* `to_dual` inserts both directions with no marker: `insertTranslation` in mathlib4's
  `Mathlib/Tactic/Translate/Core.lean:226-230`. The map cannot say which side was generated,
  but the order the two entries are stored in can (*Which side of a `to_dual` pair carries the
  attribute*, below).
* A self-pointing `x` is what the attribute records for a self-dual declaration
  (`Translate/ToDual.lean:135`, `Core.lean:461`).
* `DESIGN.md`, *Provenance*, already says `x` alone does not tell the generated side. The
  prototype comparator reads `x` together with `g` and skips `x == n`
  (`compareApi.py`, around lines 753-766 and 1067-1084).
* What is wrong is the field table's "the declaration this one is a … translation of" and the
  test comment that goes with it.

**2. `g` on structure fields and constructors: confirmed by running the dumper.**

On `Mathlib.Order.Defs.PartialOrder`, `Mathlib.Order.Defs.LinearOrder` and
`Mathlib.Order.Basic` as roots (485 declarations):

* All 5 constructors have `g: true` (`Preorder.mk`, `PartialOrder.mk`, `LinearOrder.mk`,
  `DenselyOrdered.mk`, `LinOrd.of`).
* So do fields: `Preorder.le_refl`, `PartialOrder.le_antisymm`, `LinearOrder.le_total`,
  `LinOrd.carrier`, `LinOrd.str`, `LinearOrder.toDecidableLE`, `DenselyOrdered.dense`.
* So do definitions made by `infixl` and `macro`: `«term_⋖_»`, `«term_⁻¹'o_»`,
  `tacticCompareOfLessAndEq_rfl`. The recorded test dump already has one, `tacticBddDefault`,
  its only `g` row without an `x`.
* Rightly flagged: `to_dual` copies, `alias`es, and `@[ext]`'s `ext_iff`.
* The Lean source reads as the review says (`Lean/Elab/Structure.lean:285` and `:454`,
  `addDeclarationRangesFromSyntax` defaulting the selection range to the range).
* `deriving` instances: not checked.

**3. The docstring is backwards: confirmed,** for Mathlib since mathlib4 #44835 (2026-10-16).
`lowerBounds_union` is made by `@[to_dual (attr := simp)]` at
`Mathlib/Order/Bounds/Basic.lean:323` and has `g: true`. `DESIGN.md` has the same claim in
*Provenance* and *Known limits*. Before #44835, `Translate/Core.lean` called
`addDeclarationRangesFromSyntax tgt (← getRef) cfg.ref`, giving a translation whose attribute
has arguments a selection range of its own, so the false negative was real then; the docstring
was written against that Mathlib.

**4. The empty-extension check: partly.**

* **Do not count `reducibilityExtraExt`.** It has 1 entry in all of `Mathlib`. Zero is normal
  on any smaller import, and warning on it would drop `a`. Discarding the count is right and
  deserves a comment saying why.
* The other sources (`defeqAttr`, docstrings, `protected`, `deprecated`, `aliasExt`, module
  docs, `reducibilityCoreExt`) are read through Lean's and Batteries' own accessors, not
  through the dumper's hand-written folds. They could still go empty silently, so the gap is
  real, but smaller.
* Counting rows per field would false-alarm in the smoke check: `Order.Bounds.Basic` has no
  `dep`, `rs`, `dm` or `imp` rows. It needs either counts over all imports or a smoke-check
  module that has every field.

### Found while checking, not in the review

* **Seven `x` rows name an internal declaration** with no row in the dump, such as
  `IsGLB.exists_between` → `IsGLB.exists_between._to_dual_1`. The others:
  `IsGLB.exists_between'`, `IsLUB.exists_between`, `IsLUB.exists_between'`,
  `bddBelow_bddAbove_iff_subset_Icc`, `isGLB_le_isLUB_of_nonempty_inter`,
  `lowerBounds_le_upperBounds_of_nonempty_inter`. Gone with the directional `x`: they carry
  `@[to_dual none]`, so they get no `x` from it (*What was changed*).
* **`x` is dropped when either translation map is empty.** The structure run above printed
  `warning: to_additive read as empty; leaving out x`, although `to_dual` had entries. The
  counts are over every imported module, so a full `Mathlib` dump is not affected; a small
  root set is.

### Which side of a `to_dual` pair carries the attribute

Asked by the user: can `x` tell the original from the syntax? Measured on all of `Mathlib` with
a probe (below, *How it was checked*) using `g` as at `31353a1`.

* **The syntax tells most pairs apart.** A declaration that `to_dual` makes gets the
  attribute's syntax as its range (`Translate/Core.lean:547`), which is what `g` tests. Of the
  5610 pairs whose sides are not internal names, 4777 have exactly one side with `g`. 556 have
  both: structure fields and constructors, as in bug 2 (`Bot.bot`/`Top.top`, `Bot.mk`/`Top.mk`).
  277 have neither: 271 written by hand on both sides, as `@[to_dual] class Bot` names the
  existing `Top`, and 6 `casesOn` or `rec` pairs with no range. 2829 more pairs have an
  internal translation (`…._to_dual_1`, `….eq_1`), which has no row.
* **The order of the entries tells every pair apart.** `insertTranslation` stores
  `src ↦ tgt` and then the reverse, and a simple persistent extension exports a module's
  entries in the order they were added (`SimplePersistentEnvExtension`, `s.1.reverse`). So the
  first entry seen for a pair names the declaration that carries the attribute.
* **The two agree.** On the 4777 pairs that `g` decides, the order agrees every time; it never
  says the side `g` flags carries the attribute. 22 forward entries are not directly followed
  by their reverse; they were not looked at, and do not matter to the order.
* **Cost:** none to speak of. The dumper already walks these entries to count them.
* **The catch:** the order is an implementation detail of mathlib's `insertTranslation` and of
  Lean's extension export. A change to either would flip `x` silently, hence the check against
  `g`. The check would also misfire if a generated declaration were ever given a
  `to_dual existing` to a hand-written one; there is no such pair today.
* **The check must skip a side with no range.** Its first version counted a translation with no
  range as hand-written, and on all of `Mathlib` it fired on 8 pairs and dropped `x`: `@[simps]`
  lemmas such as `CategoryTheory.Limits.Cone.ext_hom_hom` (and `ext_inv_hom`, for `Cone`,
  `Cocone`, `Fan`, `Cofan`), whose `to_dual none` translation `…._to_dual_1` has no range.
  The probe had set internal translations aside, so it did not show this.
* **And it must skip an internal side.** Re-dumping the prototype's recordings, on older
  Mathlib, the check still fired on the three on v4.35 (#40964, its `-degen` and #44239), on 7
  or 8 pairs each: `@[simps]` lemmas such as `CategoryTheory.Arrow.homMk_left`, whose
  `to_dual none` translation there has a range, with a selection range of its own (before
  #44835, above), so it read as hand-written. The order was right about every one. An
  internal name has no row, so the check now looks only at pairs of public declarations
  (`099bcb0`, pushed to #99 with the user's agreement). On current Mathlib it counts none
  either way.

### The two attribute claims the reviewer did not check

Measured on all of `Mathlib` (method below).

* **`@[simp]` on well-founded definitions: no misses.** 324 definitions have a
  `toUnfoldThms` entry; every one under the roots is also in `fwd` or `toUnfold`, so has
  `simp` or `simp-unfold`.
* **`@[simp ←]`: 11 lemmas get no `simp`**, among them `NNRat.dist_eq`,
  `WithZero.zero_eq_bot`, `HomologicalComplex.homologyMap_inv`. The doc says "`simp` (forward
  lemmas)", so this is a documented limit.
* **`push_cast` and `norm_cast` are distinguishable.** 2019 `push_cast` rows: 1990 also have
  `norm_cast` (move and squash lemmas), 29 have `push_cast` alone (`@[push_cast]`). 2727
  `norm_cast` rows, of which 737 have no `push_cast` (elim lemmas). What cannot be told apart
  is `@[norm_cast, push_cast]` on a move lemma from `@[norm_cast]` alone, which mean the same.

### Design concerns and smaller points

Accurate as read from the code. Not measured: the memory cost of holding the rows.

* `comparable_fields` returns `l` and `src`. Its only caller today is the step summary line,
  `declsDiff.py:211`.
* Rows are built in `walk` and held until the header is written, for the `ranged` count.
* `value()` returns the shared `EMPTY` lists for `a` and `imp`.
* `check.errors` is not written if `read_api` raises, so that Zulip report has no details.
* The test gaps are as described, except aliases: the recorded dump has two alias rows,
  `LE.le.isCofinalFor` and `LE.le.isCoinitialFor`. The missing structure is the real gap.
* The speedups are real and tiny (about 8000 module names; two lookups per declaration).
* Compiling against Mathlib and Batteries internals is a real trade-off of reading these
  extensions at all, not something to fix inside this PR.

## What was changed

`4fa379f` on `api-fingerprint/dumper`, on top of `31353a1`, and `099bcb0`, which narrows the
guard on `x` to pairs of public declarations (*Which side of a `to_dual` pair carries the
attribute*). The numbers below are from `4fa379f`; `099bcb0` changes no row on current
Mathlib, where the guard counted no pair before it either. `tests/decls_diff` passes
(120 tests), and so do #99's checks, the smoke check against mathlib4 master included: no
warning, every field in the header. Both dumpers were run on all of `Mathlib` at mathlib4 `724f52a7e07` (362288
declarations): the headers are the same, and no field but `x` and `g` changed in any row.
`DESIGN.md` (*Fields*, *Provenance*) and `DEVELOPING.md` (*The shipped scripts*) are updated to
match.

1. **`x` is directional.** `translationSources` reads each translation attribute's entries
   module by module, in the order stored, and keeps the first entry seen for each pair. A pair
   whose source looks generated and whose translation has a range that does not is a conflict,
   and any conflict leaves `x` out with a warning, as an extension read as empty does. The field
   table says what `x` now means. On all of `Mathlib`:
   * `x` rows go from 31127 to 24902. 6230 lose it. 646 named an internal `…._to_dual_1`. 5581
     carry a `to_dual` attribute, and the other side's `x` now names them. The last 3 are `HImp`
     and its constructor and field, whose other side, `SDiff`, is in Lean core and has no row.
     The 682 self-dual rows keep `x == n`.
   * 5 rows gain an `x` and 3 change, where `to_additive` has two translations sharing a
     source or a target. `MulDistribMulAction` translates to both `AddDistribAddAction` and
     `DistribMulAction`; the map keyed by source kept only the later, so `AddDistribAddAction`
     (and its constructor, parent projection and two fields) had none. `SubadditiveHomClass` is
     the translation of both `SubmultiplicativeHomClass` and `MulLEAddHomClass`; its `x`, and
     those of its field and of `le_map_sub_add_map_sub`, now name the first in the source, not
     the first by name.
   * Of the 24207 rows whose `x` names another row, against the new `g`: 21495 have `g` and
     their source does not, 1068 both have it (`@[simps]` lemmas and their translations, such as
     `MulAction.toPerm_apply`), 1644 neither (`MulAction` and `AddAction`, linked by
     `existing`), and none the other way round. The guard counts no pair.
2. **A constructor or structure field takes its type's `g`** (`ownerType?`,
   `generatedByRange?`). On all of `Mathlib`, 11171 rows lose `g`: 3664 constructors and 7507
   fields (4726 theorems, 2781 definitions). None gain it, and 45713 keep it. In the test dump
   the only `g` rows without an `x` are what `infixl` and `macro` define: `tacticBddDefault`,
   `«term_⋖_»`, `«term_⩿_»`. `generatedHeuristic`'s docstring says so, and no longer names
   `@[to_dual (attr := simp)]`.
3. **`comparable_fields` leaves out `NEVER_COMPARED`** (`l`, `src`), which a test checks against
   the field table's "never compared". `value()` returns a fresh copy of an empty list.
4. **The test dump is recorded again** at `724f52a7e07`, with `Mathlib.Order.Defs.PartialOrder`
   as a second root: 412 declarations. The test asserts the rows of `upperBounds_union`,
   `lowerBounds_union`, `Preorder.mk` and `Preorder.le_refl`, and that every `x` names a row.

Wall time on `Mathlib` was 271 s before and 241 s after, with other runs on the laptop at the
same time: not a measurement, but no sign of a cost.

## The prototype

Made to match #99 at the user's request, on `prototype/api-fingerprint`:

* **`apiFingerprint.lean`** has #99's `ownerType?`, `generatedByRange?`, `generatedHeuristic`
  and `translationSources`, the code identical and the docstrings nearly so. When the guard
  counts a pair, it writes every `x` as `null`, with the same warning. On the test dump's roots
  its `x` and `g` equal #99's in every row, with `--entries` and without.
* **`compareApi.py`** says a removed generated name's source lost its attribute when the source
  is no head row's new `x`. It used to ask that the source have no `x` of its own and that no
  new name translate from it, which relied on `to_dual` giving both sides an `x`. Two new tests:
  a source that is itself a `to_additive` translation, and one that now names an existing
  declaration. The other hand-built `to_dual` rows give only the generated side an `x`.
* **Every recording dumped again** (`redump.sh`, 25) and rebuilt (`rebuildDumps.py --copy
  x,g`). Only `x` and `g` moved, in 17 of them: `g` in 14 (4 to 92 rows each), `x` in #44647
  (73 rows) and the three of #45865 (6 to 13). No report, Markdown or JSON changed. The first
  run's guard fired on the three on v4.35, which `099bcb0` fixed (*Which side of a `to_dual`
  pair carries the attribute*); those three were dumped again after it.
* **Two case-study tests read the old `x`.** #45865's deprecated names that were translations
  of each other are now found in either direction (`translation_partners`): 16, not the 15
  its write-up and `DESIGN.md` said, which counted names with an `x` and so missed
  `MulAction.IsBlock.subtype_val_preimage`. At `e9b576f`, the source of the removed dual has no
  `x` at the base either.
* **Not dumped again:** the phase-1 pairs `data/42362-*` and `data/40040-*`, on v4.33, which
  `redump.sh` does not cover. Their tests count `g` flips only (`DESIGN.md`, *Provenance*).

The prototype's tests: 311, two more than before.

## How it was checked

From a mathlib4 checkout with the oleans built (`lake env` only reads):

```bash
# Item 2, and the `x` warning
lake env lean --run …/.worktrees/api-dumper/scripts/pr_summary/dumpReasonableDecls.lean \
  --out-dir OUT Mathlib.Order.Defs.PartialOrder Mathlib.Order.Defs.LinearOrder Mathlib.Order.Basic
```

Then list the rows of `OUT/api.jsonl` with `g` and look at their source lines.

The changes were checked by running the dumper at `31353a1` and after them with
`--api-out FILE Mathlib`, and comparing the two files row by row with a scratch Python script:
which fields differ, and how `x` and `g` moved.

The attribute counts came from a copy of the dumper at `31353a1` with `main` renamed and this one
appended, run as `lake env lean --run stats.lean Mathlib`. The copy was a scratch file and is not
kept. The output first recorded here had been reworded; the block below is from re-running this
exact code (106 s on the laptop), which gave the same numbers:

```lean
unsafe def main (args : List String) : IO UInt32 := do
  Lean.initSearchPath (← Lean.findSysroot)
  Lean.enableInitializersExecution
  let roots := args.toArray.map String.toName
  Lean.withImportModules (roots.map ({ module := · })) {} (trustLevel := 1024) fun env => do
    let ix := EntryIndex.build env
    let s := ix.simp
    let inRoot (n : Name) := inAnyRoot env roots n
    let keys := s.unfoldThms.foldl (fun acc n _ => acc.push n) #[]
    let missed := keys.filter fun n => inRoot n && !s.toUnfold.contains n && !s.fwd.contains n
    IO.println s!"simp: fwd {s.fwd.size} bwd {s.bwd.size} toUnfold {s.toUnfold.size} unfoldThms {keys.size}"
    IO.println s!"unfoldThms keys with neither simp nor simp-unfold: {missed.size}"
    let bwdOnly := s.bwd.toList.filter fun n => inRoot n && !s.fwd.contains n
    IO.println s!"bwd-only: {bwdOnly.length}: {bwdOnly.take 8}"
    let nc := Meta.NormCast.normCastExt
    let up := simpNames env nc.up; let down := simpNames env nc.down; let sq := simpNames env nc.squash
    let pc := simpNames env Meta.NormCast.pushCastExt
    let isNc (n : Name) := up.fwd.contains n || down.fwd.contains n || sq.fwd.contains n
    let pcl := pc.fwd.toList.filter inRoot
    IO.println s!"push_cast {pcl.length}; also norm_cast {(pcl.filter isNc).length}"
    let ncl := (up.fwd.toList ++ down.fwd.toList ++ sq.fwd.toList).eraseDups.filter inRoot
    IO.println s!"norm_cast {ncl.length}; not push_cast {(ncl.filter (!pc.fwd.contains ·)).length}"
    let (_, extra) ← loadExt reducibilityExtraExt.ext env
    IO.println s!"reducibilityExtraExt entries: {extra}"
    return 0
```

Its output:

```
simp: fwd 102137 bwd 11 toUnfold 370 unfoldThms 324
unfoldThms keys with neither simp nor simp-unfold: 0
bwd-only: 11: [NNRat.dist_eq, HomologicalComplex.opcyclesMap_inv, WithZero.zero_eq_bot, HomologicalComplex.homologyMap_inv, WithZero.exp_nsmul, Tactic.ComputeAsymptotics.MultiseriesExpansion.Multiseries.map_comp, HomologicalComplex.cyclesMap_inv, NNRat.nndist_eq]
push_cast 2019; also norm_cast 1990
norm_cast 2727; not push_cast 737
reducibilityExtraExt entries: 1
```

The `to_dual` pairs came from another copy of the dumper at `31353a1`, with `main` renamed and
this one appended, run the same way on `Mathlib` (86 s). Also a scratch file, not kept:

```lean
unsafe def main (args : List String) : IO UInt32 := do
  Lean.initSearchPath (← Lean.findSysroot)
  Lean.enableInitializersExecution
  let roots := args.toArray.map String.toName
  Lean.withImportModules (roots.map ({ module := · })) {} (trustLevel := 1024) fun env => do
    let ext := Mathlib.Tactic.ToDual.data.translations
    let mut seen : Std.HashSet (Name × Name) := {}
    let mut pairs : Array (Name × Name) := #[]
    let mut selfs := 0
    let mut notAdjacent := 0
    for i in [:env.header.moduleNames.size] do
      let es := ext.getModuleEntries env i
      for j in [:es.size] do
        let some (src, info) := es[j]? | continue
        let tgt := info.translation
        if src == tgt then selfs := selfs + 1; continue
        if seen.contains (tgt, src) || seen.contains (src, tgt) then continue
        seen := seen.insert (src, tgt)
        pairs := pairs.push (src, tgt)
        -- `insertTranslation` stores the reverse right after, unless `unfold`
        match es[j+1]? with
        | some (s', i') => unless s' == tgt && i'.translation == src do notAdjacent := notAdjacent + 1
        | none => notAdjacent := notAdjacent + 1
    let g := generatedHeuristic env
    let ranged (n : Name) := (declRangeExt.find? env n).isSome
    let inRoot (n : Name) := inAnyRoot env roots n
    let mut c : Std.HashMap String Nat := {}
    let mut ex : Std.HashMap String (Array (Name × Name)) := {}
    for (s, t) in pairs do
      unless inRoot s || inRoot t do continue
      let k :=
        if !(env.contains t) then "tgt missing"
        else if t.isInternalDetail then s!"tgt internal, g src {g s}"
        else match g s, g t with
          | false, true => "agree: tgt flagged"
          | true, false => "DISAGREE: src flagged"
          | true, true => "both flagged"
          | false, false => s!"neither flagged (ranges {ranged s}/{ranged t})"
      c := c.insert k (c.getD k 0 + 1)
      ex := ex.insert k ((ex.getD k #[]).push (s, t))
    IO.println s!"to_dual pairs {pairs.size}, self {selfs}, reverse not adjacent {notAdjacent}"
    for (k, v) in c.toList.mergeSort (fun a b => a.1 ≤ b.1) do
      IO.println s!"{k}: {v}  e.g. {((ex.getD k #[]).toList.take 6)}"
    return 0
```

Its output:

```
to_dual pairs 8468, self 733, reverse not adjacent 22
agree: tgt flagged: 4777  e.g. [(le_of_eq_of_le, le_of_eq_of_le''), (le_of_le_of_eq, le_of_le_of_eq''), (lt_of_eq_of_lt, lt_of_eq_of_lt''), (lt_of_lt_of_eq, lt_of_lt_of_eq''), (top_nonempty, bot_nonempty), (Minimal, Maximal)]
both flagged: 556  e.g. [(HImp.himp, SDiff.sdiff), (HImp.mk, SDiff.mk), (HNot.hnot, Compl.compl), (HNot.mk, Compl.mk), (Bot.bot, Top.top), (Bot.mk, Top.mk)]
neither flagged (ranges false/false): 6  e.g. [(SemilatticeSup.casesOn, SemilatticeInf.casesOn), (WithBot.LE.casesOn, WithTop.LE.casesOn), (WithBot.LT.casesOn, WithTop.LT.casesOn), (CategoryTheory.Limits.ConeMorphism.casesOn, CategoryTheory.Limits.CoconeMorphism.casesOn), (CategoryTheory.Limits.WidePullbackShape.Hom.casesOn, CategoryTheory.Limits.WidePushoutShape.Hom.casesOn), (CategoryTheory.Limits.WidePullbackShape.Hom.rec, CategoryTheory.Limits.WidePushoutShape.Hom.rec)]
neither flagged (ranges true/true): 271  e.g. [(HImp, SDiff), (HNot, Compl), (Bot, Top), (LowerSet, UpperSet), (RelLowerSet, RelUpperSet), (instTransGE, instTransLE)]
tgt internal, g src false: 2486  e.g. [(DecidableLE._to_dual_cast_1, DecidableLE._to_dual_cast_2), (DecidableLE._to_dual_cast_3, DecidableLE._to_dual_cast_4), (DecidableLT._to_dual_cast_1, DecidableLT._to_dual_cast_2), (DecidableLT._to_dual_cast_3, DecidableLT._to_dual_cast_4), (Minimal.eq_1, Maximal.eq_1), (MinimalFor.eq_1, MaximalFor.eq_1)]
tgt internal, g src true: 343  e.g. [(DenselyOrdered.dense, DenselyOrdered.dense._to_dual_1), (DenselyOrdered.mk, DenselyOrdered.mk._to_dual_1), (Lattice.mk, Lattice.mk._to_dual_1), (Lattice.inf, Lattice.inf._to_dual_1), (Lattice.le_inf, Lattice.le_inf._to_dual_1), (Lattice.inf_le_left, Lattice.inf_le_left._to_dual_1)]
```
