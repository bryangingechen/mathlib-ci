# Case study: #46072, `chore: remove redundant 'by exact'`

| | |
|---|---|
| PR | [#46072](https://github.com/leanprover-community/mathlib4/pull/46072), by user202729, from a fork; opened 2026-11-16, and in bors staging when recorded on 2026-11-17 |
| head | `51dc6ac6b4cf` (2026-11-16), the PR's one commit, whose `Build` succeeded |
| base | `c1cc962aa0ea` (2026-10-31), its merge base with master |
| toolchain | v4.36.0-rc2 |
| size | 146 modules modified, none added or deleted; +362 −362 lines, 179 hunks in 175 declarations |
| run | 579 s with `caseStudy.sh 46072 WORKTREE OUTDIR`; nothing compiled locally |

A mechanical chore. The author generated it with one `sed` that rewrites `:= by⏎ exact e` as
`:= e`, then left out 24 files that would not build or would conflict. The diff has 179
hunks. 164 are in the proofs of 161 theorems, whole proofs and `have`s inside them. 14 are in
10 definitions, an `abbrev` and two `Prop`-valued instances, and the last is in an `example`.
CI's summary has only the regex diff of names, "No declarations were harmed": the base
predates #45710, so it has no `api.jsonl`.

`46072.md` is the report: the `#### Declarations diff (Lean)` section that the comparison would
put in the PR's summary comment. Not posted.

## Result

**Shape: attribute changes.** 1 attribute change; 6 proofs changed. Nothing needs attention.
Each item, checked against the source at both commits:

* **The attribute change is real: `LaurentSeries.derivative_apply` is now used by `dsimp`**
  (*The one change that is not style*). It is the PR's one `by exact rfl`.
* **1 of the 6 proofs changed is real, and 5 are noise** (*Proofs*).
  `RealRMK.range_cut_partition`'s proof is another term. The other five are theorems whose
  proofs the PR does not touch. Each cites a definition whose only change is in a proof,
  which moves `semhash`'s hashes (*Five definitions, and what cites them*).

**What did not change** is most of the PR, and the report says nothing of it, rightly. The
proof terms of the other 160 theorems are exactly the same (`semhash`'s `pf`). The three
definitions whose data the PR rewrote, `Oplax.LaxTrans.associator`,
`Functor.ShiftSequence.induced.shiftIso` and `OrderEmbedding.birkhoffFinset`, have the same
bodies (`v` and `pi`). `associator`'s `@[simps!]` lemmas have the same statements, and so does
`Nat.minSqFacAux.eq_def`, which states the `have` the PR edited.

## The one change that is not style

```diff
 @[simp]
-theorem derivative_apply (f : LaurentSeries V) : derivative R f = hasseDeriv R 1 f := by
-  exact rfl
+theorem derivative_apply (f : LaurentSeries V) : derivative R f = hasseDeriv R 1 f :=
+  rfl
```

At the base the lemma has `simp`. At the head it has `defeq` and `simp`, and `defeq` is the
tag `dsimp` reads (`DESIGN.md`, *Attributes*). Lean gives `@[defeq]` to a theorem whose body
is written `:= rfl`, by syntax (`Lean/Elab/MutualDef.lean`, `view.markDefEq`, on
v4.36.0-rc2). The proof term is the same on both sides (`semhash`'s `pf`), but `by exact rfl`
is not that syntax. Lean's own docstring for `defeq` says to write `:= (rfl)` to keep a `rfl`
lemma out of `dsimp`.

So `dsimp` now rewrites `derivative R f` to `hasseDeriv R 1 f`, though `derivative` is a
plain `def`. It is a gain, not a loss: no `dsimp` call loses a lemma. The PR's build
succeeded, so nothing downstream broke. The line came in with #16106 (2024-10-22), whose
review does not mention it, so it does not look deliberate. It is the only `exact rfl`,
`Iff.rfl` or `HEq.rfl` the PR removes. The comparator lists it and does not flag it, which is
right: it flags a `simp` lemma that loses `defeq` (#44011), not one that gains it.

## Proofs

**`RealRMK.range_cut_partition` is a real proof change**, in a `calc` step inside a `have`:

```diff
-    _ ≤ a + ε * m + ε := by
-      exact add_le_add_three (by rfl) ((mul_le_mul_iff_of_pos_left hε).mpr (by norm_cast)) (by rfl)
+    _ ≤ a + ε * m + ε :=
+      add_le_add_three (by rfl) ((mul_le_mul_iff_of_pos_left hε).mpr (by norm_cast)) (by rfl)
```

Its statement is the same, and its proof is another term. Why was not probed; the likely
cause is the order in which the step's `_` and its three nested `by` blocks are elaborated,
as a term and under `exact`. Of the 161 theorems' proofs the PR edits, it is the only one
whose term changed.

**The other five, `PerfectionMap.hom_ext` and four limit instances of `ProfiniteGrp` and
`ProfiniteAddGrp`, are noise.** The PR does not touch their proofs. Each cites a definition
whose `semhash` hash moved: `hom_ext` cites `PerfectionMap.lift`, and the instances cite
`limitCone` and `limitConeIsLimit`. A theorem's `pf` resolves each constant it cites through
that constant's `pi`, so it moved too.

## Five definitions, and what cites them

The PR rewrites a `Prop` field of five definitions: `DirectSum.congrLinearEquiv`'s
`map_smul'`, `MeasurableEquiv.arrowCongr'`'s two measurability fields, `PerfectionMap.lift`'s
`right_inv`, `ProfiniteGrp.limitCone`'s `continuous_toFun` (and so its `@[to_additive]` copy's),
and `modelWithCornersEuclideanHalfSpace`'s `continuous_invFun`. Lean puts each proof in a
definition into an auxiliary theorem, `_proof_n`. `proofAuxProbe.lean` prints those theorems'
statements at both sides (`46072.{base,head}.proofaux.txt`):

* under `by exact`, a field's `_proof_n` states what the field expects. As a term, it states
  the type of the term, which is the cited lemma's statement. `congrLinearEquiv`'s was
  `(congrAddEquiv …).toFun (r • x) = (RingHom.id R) r • (congrAddEquiv …).toFun x`, and is
  `(lmap …) (r • x) = r • (lmap …) x`. `limitCone`'s was `Continuous fun x => ↑x j`, and is
  `Continuous ((fun p => p j) ∘ Subtype.val)`;
* `lift`'s lost a β-redex. `arrowCongr'`'s two differ only in their universe names, which
  are permuted, and that alone moved `pi`;
* `modelWithCornersEuclideanHalfSpace`'s now takes another `_proof_n`'s statement as a
  hypothesis;
* the control, `AddCircle.openPartialHomeomorphCoe`, whose `continuousOn_invFun` the PR also
  rewrites, only has its `_proof_n` renumbered, with the same statements. Its hashes did not
  move.

Two definitions that differ only in proofs are definitionally equal, so none of this is
visible to a caller. `semhash`'s `pi` resolves a `_proof_n` by its statement (`DESIGN.md`,
*Hashing*), so it moved for the 5 definitions and the copy, and from them for everything that
cites them. In all, `st` moved for 31 names, `pi` for 38 and `pf` for 43: 44 names, 35
theorems and 9 definitions. All but `range_cut_partition` are from the six. 29 are theorems
whose statements mention them, or a definition built on them, such as
`modelWithCornersEuclideanHalfSpace_apply` and `DirectSum.coe_congrLinearEquiv`. The dumper's
hasher erases proofs, and its `t` and `v` are the same on both sides for all 44.

The comparator reads `semhash` only where it agrees with the dumper's hashes
(`body_and_proof`): a body is changed only if `v` and `pi` both moved, and a proof only if the
statement held for both. So the 9 definitions read as unchanged. The theorems whose `st` moved
are left out of the proof check, by the rule written for #45302's universe `max`: 28 whose
`pf` moved too. What gets through from the six is the five whose `st` did not move, because
their statements do not mention the definitions.

## At steps 2a and 2b

Both say "1 attribute change": `derivative_apply`, in a 362-byte section without links.
Neither has `semhash`, so neither lists the proofs. The comparator's 2a half, mathlib-ci #101
(`c4bb0b8`), classifies this recording as the prototype does at 2a (`shippedCheck.py`).

## What the review asked

On 2026-11-17 a maintainer pointed to mathlib's policy of not reviewing style-only PRs: "It
looks like this does not change the proof but just expresses it in fewer characters".
Another sent it to bors 25 minutes later. The report bears the first reading out for 160 of
the 161 theorems. It also finds the one place where the PR changes more than style:
`derivative_apply` is now a `dsimp` lemma.

## What it says about the tool

* **On a 146-file proof chore, step 2's comment is one line, and it is right.** There is no
  noise from 179 rewritten proofs, from three rewritten data bodies, or from proofs inside
  definitions that now elaborate differently. The one line is the one change a reviewer
  could not see as style.
* **The change it found is in syntax that elaborates to the same term.** The dump reads Lean's
  tag, not the proof, so `derivative_apply`'s `defeq` shows. A diff of proof terms would have
  missed it.
* **The proof class inherits `semhash`'s noise.** 5 of its 6 items cite a definition whose only
  change is in a proof. `pf` resolves references through `pi`, and `pi` resolves a `_proof_n`
  by its statement, which depends on how the proof was written. The dumper's hasher erases
  proofs, so `t` and `v` saw nothing. **Proposed:** resolve `pf`'s references, and `pi`'s
  `_proof_n`, through proof-erased hashes as the dumper does. That is step 4's concern, since
  step 2 has no `semhash`. The guard on `st` kept 28 more out here, but only because those
  statements mention the definitions.

## Files

* `46072.{base,head}.jsonl`, `46072.{base,head}.sem.jsonl`: the dumps, pruned to the rows the comparison reads (`pruneDumps.py`).
* `46072.report.txt`, `46072.md`, `46072.json`: the comparison, derived from them by `regenFixtures.sh`.
* `proofAuxProbe.lean` and `46072.{base,head}.proofaux.txt`: the probe of the five definitions' auxiliary proofs, and its output at each side (*Five definitions, and what cites them*).
