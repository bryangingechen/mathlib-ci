# Test case: translated aliases on #46064's head

| | |
|---|---|
| what | not a PR: commit `f1ae59aa`, made on 2026-11-18 for the purpose, on #46064's head. No ref holds it; `f1ae59aa.patch` is its diff |
| head | `f1ae59aab614` (local), which changes `Mathlib/Algebra/Group/Units/Equiv.lean` |
| base | `b1a7aaf280d4`, #46064's head (`../46064/`) |
| toolchain | v4.36.0-rc2 |
| run | 44 s with `BASE=b1a7aaf280d4… CACHE_REPO=sgouezel/mathlib4 SEMHASH=… runPR.sh WORKTREE OUTDIR f1ae59aa… 46064-translated`. `cache get` found every olean but the edited module's, which was built |

The pairing by last component (`namespace_slips`; `../46064/README.md`, *A stray alias*)
skips generated names. A `to_additive` or `to_dual` alias made under a name that never
existed would otherwise pair with its own source whenever the translation keeps the last
component (the user, 2026-11-18). No recording had such an alias, so this commit makes two.
Each tests the skip in one of the two places the pairing writes: the note on a renamed name's
alias, and the warning on a removal.

## The edits

| declaration | at the base | at the head |
|---|---|---|
| `Units.mapEquiv` | multiplicative only | `@[to_additive]`, which makes `AddUnits.mapEquiv` |
| `Units.coe_mapEquiv` | `@[simp]` | renamed `val_mapEquiv`, `@[to_additive (attr := simp)]`; its alias `@[to_additive (attr := deprecated …)] alias Units.coe_mapEquiv := Units.val_mapEquiv`, which makes `AddUnits.coe_mapEquiv` |
| `Units.mapEquiv_symm` | `@[simp]`, `(mapEquiv h).symm = mapEquiv h.symm` | removed. In its place `mapEquiv_symm_apply`, applied to `x`, `@[to_additive (attr := simp)]`. Its alias is written under the wrong namespace, `@[to_additive (attr := deprecated …)] alias IsUnit.mapEquiv_symm := Units.mapEquiv_symm_apply`, which makes `IsAddUnit.mapEquiv_symm` |

None of the three had an additive version, so `AddUnits.coe_mapEquiv` and
`IsAddUnit.mapEquiv_symm` are names that never existed, and both arrive deprecated. Each
keeps the last component of its source: `to_additive` translates `Units` and `IsUnit`, and
nothing in `coe_mapEquiv` or `mapEquiv_symm`. The renamed and new lemmas stay where they
were, and the aliases are at the end of the module, so no line above them moved.
Nothing else in the module names the three.

## Result

`46064-translated.md` is the report:

```text
SHAPE: mixed: removals + deprecations + additions
       1 removal without deprecation; 1 deprecation; 3 new names already deprecated; 3 new declarations.

NEEDS ATTENTION: 1
    !! Units.mapEquiv_symm: removed without a deprecation; IsUnit.mapEquiv_symm, new and already deprecated, differs from it only in namespace: was that meant to be this name?

newly deprecated: 1
    Units.coe_mapEquiv  [alias → Units.val_mapEquiv (new name)]

new names already deprecated: 3
    AddUnits.coe_mapEquiv  [alias → AddUnits.val_mapEquiv; generated from Units.coe_mapEquiv]
    IsAddUnit.mapEquiv_symm  [alias → AddUnits.mapEquiv_symm_apply; generated from IsUnit.mapEquiv_symm]
    IsUnit.mapEquiv_symm  [alias → Units.mapEquiv_symm_apply]
```

* **Both generated aliases read as generated.** Their rows have `g`, and so do the other
  copies, `AddUnits.mapEquiv`, `AddUnits.val_mapEquiv` and `AddUnits.mapEquiv_symm_apply`.
  `to_additive` gives a copy the attribute's syntax for both its range and its selection
  range (`addDeclarationRangesFromSyntax` in `Mathlib/Tactic/Translate/Core.lean`). `to_dual`
  makes its copies through the same code, so its copies read the same way. No `to_dual` alias
  was made.
* **The removal names the alias written by hand.** `IsUnit.mapEquiv_symm` and its copy both
  have `Units.mapEquiv_symm`'s last component. The copy is skipped.
* **The renamed name's copy is left alone.** `AddUnits.coe_mapEquiv` is listed with where it
  points and what generated it, and nothing more.

**Without the skip both would be wrong.** With `g` taken out of the head's rows, the
removal's warning names `IsAddUnit.mapEquiv_symm`, which sorts before `IsUnit.mapEquiv_symm`.
`AddUnits.coe_mapEquiv` gains "…; `Units.coe_mapEquiv`, deprecated here too, differs from it
only in namespace", which says that its own source is a separate name.

At rollout steps 2a and 2b the classes and the flag are the same, worded "removed or renamed
without a deprecation" at 2a (`stepSplit.py`). The comparator's 2a half, on #101's branch,
puts the same 8 items in the same classes (`shippedCheck.py`).

`Test46064Translated` in `tests/api_fingerprint/test_case_studies.py` pins this.

## Reproducing it

The commit is not on GitHub and nothing keeps it from `git gc`. To make it again, check out
`b1a7aaf280d4` in a mathlib4 worktree, `git apply f1ae59aa.patch`, check that the module
builds, and commit. The hash will differ unless the author, dates and message are the same.
#46064 is from a fork, so `cache get` needs `CACHE_REPO=sgouezel/mathlib4`. Then run
`runPR.sh` as in the table above, with `SEMHASH` set to the v4.36.0-rc2 build of `semhash`,
and `pruneDumps.py OUTDIR/46064-translated data/case-studies/46064-translated/46064-translated
--date 2026-11-18`.

## Files

* `46064-translated.{base,head}.jsonl`, `46064-translated.{base,head}.sem.jsonl`: the dumps,
  pruned to the rows the comparison reads (`pruneDumps.py`): 3 of the base's 82 declarations
  and 10 of the head's 89, and the module's row.
* `46064-translated.report.txt`, `46064-translated.md`, `46064-translated.json`: the
  comparison, derived from them by `regenFixtures.sh`, with no links, since GitHub does not
  have the commit (its row in `../index.tsv` has `-` for the PR).
* `f1ae59aa.patch`: the commit, as `git format-patch` writes it.
