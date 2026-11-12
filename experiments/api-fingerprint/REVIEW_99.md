# Review of mathlib-ci #99 (step 2a's dumper), and what checking it found

Recorded 2026-11-12. The review is copied as received. It was not posted to the PR. The
response was checked against the branch at `31353a1` (`api-fingerprint/dumper`, in
`.worktrees/api-dumper`) and a mathlib4 checkout at v4.36.0-rc2 with all of `Mathlib` built.
**Nothing on the branch has been changed in response yet.**

## Where to pick up

Proposed, not yet agreed (the user has seen the list and not answered):

1. **Reword `x`** in the field table and in `translationSources`' docstring: the declaration
   this one is paired with by `to_additive` or `to_dual`, in either direction, and itself when
   self-dual. Fix the test's comment to match. The user may prefer a different meaning; ask.
2. **Clear `g` for constructors and structure projections**, and fix `generatedHeuristic`'s
   docstring: drop the `@[to_dual (attr := simp)]` false negative, name `infixl`/`macro`
   definitions as what it still flags. `DESIGN.md` (*Provenance*, *Known limits*) repeats the
   wrong claim.
3. **Take `l` and `src` out of `comparable_fields`**, and make `value()` return copies of the
   `EMPTY` lists.
4. **Add a structure and an alias to the test module**, and record the test dump again
   (`DEVELOPING.md`, *The shipped scripts*).

Open, with no proposal yet:

* What the empty-extension check should cover beyond what it does (item 4 below).
* Whether to stream rows again (count ranges in a first pass).
* Whether `x` should drop when only one of the two translation maps is empty.
* What `x` should say when its target is an internal name with no row.
* Whether to reply on the PR, and with which of this.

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

**1. `x` both ways: true, but only the wording can be fixed.**

* The recorded dump (`tests/decls_diff/data/order-bounds-basic/api.jsonl`) has 295 `x` rows:
  282 mutual, 6 pointing at themselves, 7 pointing at a name with no row (below).
* `to_dual` inserts both directions with no marker: `insertTranslation` in mathlib4's
  `Mathlib/Tactic/Translate/Core.lean:226-230`. The extension cannot say which side was
  generated, so the dumper cannot make `x` directional.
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

**3. The docstring is backwards: confirmed.** `lowerBounds_union` is made by
`@[to_dual (attr := simp)]` at `Mathlib/Order/Bounds/Basic.lean:323` and has `g: true`.
`DESIGN.md` has the same claim in *Provenance* and *Known limits*.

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
  `lowerBounds_le_upperBounds_of_nonempty_inter`.
* **`x` is dropped when either translation map is empty.** The structure run above printed
  `warning: to_additive read as empty; leaving out x`, although `to_dual` had entries. The
  counts are over every imported module, so a full `Mathlib` dump is not affected; a small
  root set is.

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
* The test gaps are as described.
* The speedups are real and tiny (about 8000 module names; two lookups per declaration).
* Compiling against Mathlib and Batteries internals is a real trade-off of reading these
  extensions at all, not something to fix inside this PR.

## How it was checked

From a mathlib4 checkout with the oleans built (`lake env` only reads):

```bash
# Item 2, and the `x` warning
lake env lean --run …/.worktrees/api-dumper/scripts/pr_summary/dumpReasonableDecls.lean \
  --out-dir OUT Mathlib.Order.Defs.PartialOrder Mathlib.Order.Defs.LinearOrder Mathlib.Order.Basic
```

Then list the rows of `OUT/api.jsonl` with `g` and look at their source lines.

The attribute counts came from a copy of the dumper with `main` renamed and this one appended,
run as `lake env lean --run stats.lean Mathlib` (83 s on the laptop). The copy was a scratch
file and is not kept:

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
unfoldThms keys in roots with neither simp nor simp-unfold: 0
bwd-only in roots: 11
push_cast fwd in roots 2019; of which also norm_cast 1990
norm_cast in roots 2727; of which not push_cast 737
reducibilityExtraExt entries: 1
```
