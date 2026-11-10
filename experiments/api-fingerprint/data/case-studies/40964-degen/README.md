# Test case: a de-generalisation on #40964's head

| | |
|---|---|
| what | not a PR: commit `154a08c5`, made on 2026-11-10 for the purpose, on #40964's head. No ref holds it; `154a08c5.patch` is its diff |
| head | `154a08c5f3df` (local), which changes three declarations in `Mathlib/Algebra/Category/ModuleCat/Topology/Basic.lean` |
| base | `1144844f8ec4`, #40964's head (`../40964/`) |
| toolchain | v4.35.0-rc4, so dumped with the patched copy of `apiFingerprint.lean` (`DEVELOPING.md`, *Gotchas*) |
| run | 28 s with `BASE=1144844f8ec4… CACHE_REPO=grunweg/mathlib4 runPR.sh WORKTREE OUTDIR 154a08c5… 40964-degen`. `cache get` found every olean but the edited module's, which was built. No `semhash` |

#40964's review asked for "some easier/more automatic way to check nothing gets
de-generalised", such as `{X Y : ModuleCat R}` becoming `{X Y : ModuleCat.{v} R}` where `X`
and `Y` had been in two universes. That prints the same. Until `te`, the comparison filed it
under T2, as an instance-path difference, and did not count it. No recording has a
de-generalisation, so this commit makes three, to see what the report says now
(`../40964/README.md`, *Universe changes told apart*).

## The edits

| declaration | at the base | at the head | prints |
|---|---|---|---|
| `CategoryTheory.Iso.toContinuousLinearEquiv` (a def) | `{X Y : TopModuleCat.{v} R}` | `{X Y : TopModuleCat.{u} R}`: the modules in the ring's universe | the same |
| `TopModuleCat.hom_smul` | `{M₁ M₂ : TopModuleCat.{v} S}` | `{M₁ M₂ : TopModuleCat.{v + 1} S}`: successor universes only | the same |
| `TopModuleCat.coe_of` | `(M : Type v)` | `(M : Type (v + 1))` | `Type (v + 1)` |

Each is less general: the first can no longer be used where the module is in another universe
than the ring, and the other two where it is in universe 0. Nothing later in the module uses
them, by name or through `simp`, so it still builds.

The first try, commit `e53f3a49`, did not build. It changed `forget₂_TopCat_obj` and
`hom_forget₂_TopCat_map`, which no other line names, but which are `@[simp]`, and `freeAdj`'s
`simp` calls need them at `max v u`, which neither `TopModuleCat.{u} R` nor
`TopModuleCat.{v + 1} R` matches. `forget₂_TopCat_obj` at `TopModuleCat.{max v u} R`, tried
next, failed the same five proofs; why was not looked into.

## Result

`40964-degen.md` is the report:

```text
SHAPE: statement changes
       3 statements changed only in their universes; 1 definition body changed.

statements changed only in their universes (T4u): 3
    CategoryTheory.Iso.toContinuousLinearEquiv  [2 universe parameters → 1]
    TopModuleCat.coe_of  [2 universe parameters, as before]
        ∀ (R : Type u) … (M : Type v) … -> ∀ (R : Type u) … (M : Type (v + 1)) …
    TopModuleCat.hom_smul  [2 universe parameters, as before]

definition bodies changed: 1
    CategoryTheory.Iso.toContinuousLinearEquiv
```

* **All three are listed, open, with the statement changes.** `te`, the type hash with universe
  levels erased, is the same on both sides, and `t` is not: only the universes changed.
* **The count tells the first apart.** `Iso.toContinuousLinearEquiv` lost its module universe,
  2 → 1, which is how a universe tied to another reads. The other two keep 2, so their items
  say only that the universes changed. `coe_of` gets a diff, since its printed type shows the
  universe; `hom_smul` does not, since its does not.
* **Which way each went is not said.** That needs both sides' levels, which the dump does not
  record (`../40964/README.md`, *What it says about the tool*).
* **The definition's body changed too,** and is listed as such: its value hash covers the
  universes of what it builds. Nothing says that change, too, is only of universes.

Before `te`, `Iso.toContinuousLinearEquiv` and `hom_smul` were T2, under *Not counted as
changes*, and `coe_of` a statement change (T4) with a diff and nothing to say what kind. At
rollout step 2, without `s`, the result is the same, since T4u reads only `te`; without `te`
too, all three were statement changes.

The base side is #40964's head, dumped again here: every row the two recordings share is
identical, and so is the module's.

## Reproducing it

The commit is not on GitHub and nothing keeps it from `git gc`. To make it again, apply the
patch to `1144844f8ec4` with git's plumbing (`DEVELOPING.md`, *Running a case study*), or in a
worktree with `git apply 154a08c5.patch` and `git commit`; the hash will differ unless the
author, dates and message are the same. Then run `runPR.sh` as in the table above, from a copy
of this directory with the v4.35 patch, and `pruneDumps.py OUTDIR/40964-degen
data/case-studies/40964-degen/40964-degen --date 2026-11-10`.

## Files

* `40964-degen.{base,head}.jsonl`: the dumps, pruned to the rows the comparison reads
  (`pruneDumps.py`): the 3 changed of each side's 98 declarations, and the module's row.
* `40964-degen.report.txt`, `40964-degen.md`, `40964-degen.json`: the comparison, derived from
  them by `regenFixtures.sh`, with no links, since GitHub does not have the commit (its row in
  `../index.tsv` has `-` for the PR).
* `154a08c5.patch`: the commit's diff.
