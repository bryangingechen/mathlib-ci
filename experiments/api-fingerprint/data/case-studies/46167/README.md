# Case study: #46167, `chore: bump toolchain to v4.37.0-rc1`

| | |
|---|---|
| PR | [#46167](https://github.com/leanprover-community/mathlib4/pull/46167), by Garmelon, from `bump/v4.37.0`; merged by bors as `31ce06eaadf` on 2026-11-19, with the same diff as the head recorded |
| head | `093debd93f2e` (2026-11-19), chosen by hand |
| base | `9a4f164603e4` (2026-11-19), its merge base with master |
| toolchain | v4.36.0 at the base, v4.37.0-rc1 at the head: each side dumped by its own Lean |
| size | 31 modules modified, none added or deleted; +121 −68 lines, 65 hunks. Also `lean-toolchain`, `lake-manifest.json`, and 5 files in `Counterexamples` and `MathlibTest` |
| run | 215 s with `caseStudy.sh 46167 .worktrees/api-probe OUTDIR 093debd93f2e`, by the user on 2026-11-19, without `semhash`: one `semhash` build reads one toolchain |

This is the first toolchain bump in the recordings. The PR merges `bump/v4.37.0`, which
`downstream-lean4[bot]` keeps adapted to Lean's nightlies, into master. That is 41 commits
since the merge base, mostly merges of master and two exports of adaptations: #45050 for
nightly-2026-10-19, and #46173 for nightly-2026-11-18. Only the 31 modules it edits are dumped.
CI would dump all of `Mathlib`, rebuilt with the new Lean (*At library scale*).

## Result

**Shape: mixed (removals + statement changes + deprecations + additions).** 5 removals without
deprecation; 1 definition body changed; 3 generated declarations made hand-written; 2
deprecations; 2 new declarations. Also 53 auxiliary declarations realised on demand, not
counted. **5 need attention: 3 are real, and 2 are not removals, since Lean core now has those
names.** Each item, checked against the source at both commits:

* **`Ordering.dthen` and `Ordering.dthen_eq_then` moved into Lean core** (*Moved into core*).
  The names still resolve. But `dthen_eq_then`'s arguments are now implicit, so a caller that
  passes them by position breaks, and nothing in the report says so.
* **Three `_map` lemmas are no longer generated** (*Dropped `simps` lemmas*). They are real
  removals of `@[simp]` lemmas, made deliberately and without deprecation.
* **The three "generated declarations made hand-written" are a misreading by the dumper**
  (*`simps` with a list of projections*). They are still generated. The heuristic for `g`
  reads every `simps` lemma made from an explicit projection list as hand-written.
* **The one definition body changed is the new Lean's term** for unchanged source
  (`LinearRecurrence.mkSol`).
* **The 2 deprecations were already in force**, and the 2 new declarations are `elementwise`
  lemmas for a replacement that lacked them.

## Moved into core

v4.37.0-rc1 adds both declarations to `Init/Data/Ord/Basic.lean`, and the PR deletes Mathlib's
copies from `Data/Ordering/Basic.lean` and `Data/Ordering/Lemmas.lean`. The head's environment
has both names. The dump covers Mathlib's modules only, and core's declarations are never
dumped, so the comparator sees two names gone. CI dumps all of `Mathlib` and nothing of
`Init`, so it would flag them too.

| | Mathlib, at the base | core, at the head |
|---|---|---|
| `dthen` | `@[macro_inline] def dthen : (o : Ordering) → (o = .eq → Ordering) → Ordering` | `@[macro_inline, expose, implicit_reducible] def dthen (a : Ordering) (b : a = .eq → Ordering) : Ordering` |
| `dthen_eq_then` | `@[simp] lemma dthen_eq_then (o₁ o₂ : Ordering) : …` | `@[simp] theorem dthen_eq_then : ∀ {o₁ o₂ : Ordering}, …` |

`dthen` has the same type. `dthen_eq_then o₁ o₂` no longer elaborates, since the arguments
are implicit now. Mathlib uses neither by name outside these two files. The warning "removed
without a deprecation" is wrong for both. The right item would be "moved to a dependency" for
`dthen`, and "moved to a dependency, with its explicit arguments made implicit" for
`dthen_eq_then`.

**What would tell this from a removal** is the head's environment, which only the dumper has,
and the dumper does not know which names the base had. **Two options, not decided**
(`STATUS.md`, item 5):

* a names-only listing of the dependencies' public constants on each side, which is large;
* a note on every removal in a PR that changes `lean-toolchain` or `lake-manifest.json`: "the
  toolchain or a dependency changed here: check whether it moved there".

Upstreaming to core or Batteries happens on bump PRs, and this is the one recorded.

## Dropped `simps` lemmas

```diff
-@[to_additive (attr := simps!) addMonToLaxMonoidalObj
+@[to_additive (attr := simps! obj) addMonToLaxMonoidalObj
 def monToLaxMonoidalObj (A : Mon C) :
     Discrete PUnit.{w + 1} ⥤ C := (Functor.const _).obj A.X
```

The same change is made in `CommMon_.lean` to `commMonToLaxBraidedObj`. `simps` now makes
only `_obj`, so `monToLaxMonoidalObj_map`, its `to_additive` copy
`AddMon.….addMonToLaxMonoidalObj_map`, and `commMonToLaxBraidedObj_map` are gone. All three
were `@[simp]`. The same file's adaptation note, written for `equivLaxMonoidalFunctorPUnit`,
gives the reason. Since nightly-2026-10-21, `Discrete.functor_map_id` applies to the left-hand
side of such lemmas. So the `_map` lemmas would fail `simpNF`, and generating fewer was the fix
where `simps!` makes only two. No line of Mathlib names them. The flags are right. Whether a
generated lemma dropped needs a deprecated alias is the reviewer's call.

## `simps` with a list of projections

The same edit makes the three `_obj` lemmas read as "generated declaration made hand-written".
They are still generated, by the same attribute. The dumper's `g` reads a declaration as
generated when its `range` and `selectionRange` are the same, as `addDeclarationRangesFromSyntax
tgt (← getRef)` gives. `simps` with an explicit projection list passes the projection's
identifier as the selection range (`Simps/Basic.lean`, `addDeclarationRangesFromSyntax declName
(← getRef) ref`, with `stx?.getD ref[0]`), so that go-to-definition on `obj` finds the lemma.
The range is then the whole attribute and the selection range is `obj`, so `g` is false.

This is not particular to this PR. In #46196's 1,370 modules (`../46196/`, full base dump),
3,036 lemmas sit on a `simps` attribute's line. The 705 made from an explicit list
(`@[simps apply symm_apply]`, `@[simps! obj]`, `@[simps (attr := …) apply]`, …) all read as
hand-written. The 2,331 made by a bare `@[simps]` all read as generated. Across the 33
recordings, these 3 are the only items it causes: `g` matters to the comparator when it changes
(`dedup` and `undedup`), and otherwise only beside `x`, for translations. A PR that switches
between a bare and an explicit `simps` gets these items each time.

**Proposed, not decided** (`STATUS.md`, item 5): the dumper also counts as generated a
declaration whose one-line selection range is shorter than its name's last component. A
written `declId` always ends in that component, and `simps`'s projection identifier, `obj`
for `…Obj_obj`, is a proper suffix of it. To check on all of `Mathlib` first: anonymous
instances, whose names Lean makes, and whatever their selection range is.

## `LinearRecurrence.mkSol`

Its source is the same at both commits, a definition by well-founded recursion. `t` held and
`v` moved. The only edit in the file is to a proof that unfolds it with `rw [mkSol]`: `dsimp
only` moves before `split_ifs`. So the unfolded term has another shape, and the body changed
because v4.37.0-rc1 elaborates the same source to another term. For a reviewer it is noise.

## Deprecations and additions

* **`Mathlib.Tactic.elabClean`** gains `deprecated "`clean%` is not used/needed anymore"
  (since := "2026-09-03")`, which its syntax, `cleanStx`, already had at the base.
  **`Mathlib.Linter.CountHeartbeats.countHeartbeats`**, the `#count_heartbeats` macro, was
  deprecated at the base by `deprecated_syntax … (since := "2026-07-30")`, which is not the
  `deprecated` attribute, so the dumper did not see it. The PR replaces it with the attribute.
  Both notes say "`since` is 77 (112) days before the PR", which is right: these are old
  deprecations, newly visible on these declarations.
* **`CategoryTheory.IsIso.hom_inv_id_map_apply` and `inv_hom_id_map_apply`** are new. They
  are `elementwise` lemmas for `IsIso.hom_inv_id_map`, which replaced `Functor.map_hom_inv`
  (deprecated since 2026-09-16). The old `_apply` lemmas stay, under `set_option
  linter.deprecated false`.

## Auxiliary declarations, and the counts

52 auxiliary declarations are added and 1 is removed. They are `match_n.congr_eq_k` and
`eq_def` lemmas for `Turing.TM2…` (`StackTuringMachine`) and `Nat.nthRoot`
(`NthRootLemmas`), and `Sigma.mk.hcongr_4`; `Turing.TM1.SupportsStmt.eq_def` is the one
removed. Lean makes them when a proof first needs one, so they move with proofs and with
Lean's tactics. They are rightly not counted. But the comment's bullets say "**+54** new
declarations" and "**−6** removed", against "2 new declarations" in the headline:
`renderDelta.py` counts the raw difference of the name sets, these included. That gap is 1 on
#44011 and 0 on most recordings. On a toolchain bump it is most of the number.

## At library scale

On the 2,505 declarations dumped, the new Lean moved one body and realised 53 auxiliary
declarations. Of the 2,499 declarations on both sides, every one kept `t`, and every definition
but `mkSol` kept `v`. So the dumper's hashes are stable from v4.36.0 to v4.37.0-rc1, or nearly
so. But these 31 modules are the ones the new
Lean broke, so they are not a sample, and CI compares every module of `Mathlib` on a bump.
What a bump does to all of them is not measured. Two more things are open (`STATUS.md`):

* **`semhash` across toolchains.** It is built once per toolchain, and `caseStudy.sh` refuses
  to compare two builds' hashes. At step 4, a bump PR's base dump would come from master's
  artifact and its head dump from the PR's, so from two builds.
* **The dump does not record the Lean that wrote it.** With `Lean.versionString` in the header,
  the comparator could say, when the two differ, that a body changed or an auxiliary
  declaration may be the new Lean's.

## At steps 2a and 2b, and the shipped comparator

| | flags | headline |
|---|---|---|
| every field | the 5 | 5 removals without deprecation; 1 definition body changed; 3 generated declarations made hand-written; 2 deprecations; 2 new declarations. |
| 2b | the 5 | the same, less the body changed (`v` is held back) |
| 2a | the 5 | "5 removals or renames without deprecation; …" |

`shippedCheck.py` finds that #101's comparator classifies the recording as the prototype does
at 2a. `enginePortCheck.py` and `renderPortCheck.py` find the same of the rework's engine and
rendering at names' fields. `renameChains.py` finds no new pattern: "removed; old statement at:
nowhere" ×5 and "deprecated-no-replacement" ×2.

## What it says about the tool

* **On the first bump recorded, 3 of 5 flags are real.** The other 2 are names upstreamed to
  Lean core, which no dump of `Mathlib` can see, and one of them changed its binders on the
  way.
* **`g` misreads every `simps` lemma made from a list of projections**: 705 of 3,036 in #46196's
  modules. It shows only when a PR switches between the two forms, as here.
* **Comparing two Leans' output** moved one body and realised 53 auxiliary declarations in 31
  modules. All of `Mathlib` is unmeasured, and so is `semhash` across builds.
* **The comment's +/− counts include auxiliary declarations**, which on a bump is most of them.

## Files

* `46167.{base,head}.jsonl`: the dumps, pruned to the rows the comparison reads
  (`pruneDumps.py`): 0.09 MB of the full 3.2 MB. There is no `semhash` file.
* `46167.report.txt`, `46167.md`, `46167.json`: the comparison, derived from them by
  `regenFixtures.sh`.
