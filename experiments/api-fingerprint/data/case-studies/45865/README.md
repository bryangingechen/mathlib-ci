# Case study: #45865, `chore: rename lemmas about Subtype.val using subtypeVal`

| | |
|---|---|
| PR | [#45865](https://github.com/leanprover-community/mathlib4/pull/45865), by grunweg, from a fork; opened 2026-11-10 as WIP, and open, approved by Multramate ("LGTM otherwise", 18:11 UTC), when recorded on 2026-11-11 |
| head | `97d82f1d20d5` (2026-11-11), the PR's newest commit, whose `Build` succeeded |
| base | `a6d033736704` (2026-11-10), its merge base with master |
| toolchain | v4.36.0-rc2 |
| size | 203 modules modified, none added or deleted; +715 −541 lines |
| run | 456 s with `caseStudy.sh 45865 WORKTREE OUTDIR`; nothing compiled locally |
| earlier recordings | `../45865-dd66210/`, the first commit with every rename in that built, 7 items; `../45865-e9b576f/`, the commit the reviewer read, 2 items |

The PR renames lemmas with `subtype_val` or `subtype_coe` in their names to `subtypeVal`, and
a few that said `coe` or `val` alone (`Dense.denseRange_val`, `volume_set_coe_def`). It has 21
commits: renames, "auto: add deprecations" with mathlib's `scripts/add_deprecations.sh`, and
fixes by hand. Its description leaves two things for later: core's `attach_map_subtype_val`,
and `image_subtype_val_Ici_Iic` "and friends", whose names want an `eq` too.

`45865.md` is the report: the `#### Declarations diff (Lean)` section that the comparison would
put in the PR's summary comment. The user posted it on the PR by hand at 21:04 UTC on
2026-11-11, before the changes made that day (*What it says about the tool*), so the posted
copy has "docstring reworded" where `45865.md` now lists an alias re-pointed.

## Result

**Shape: mixed (deprecations + alias changes + docstring changes).** 75 deprecations; 1
alias re-pointed; 1 docstring change.
**One item needs attention, and it is real:**

> * `LipschitzWith.subtype_val` — no longer `protected`, so `open LipschitzWith` now brings
>   `subtype_val` into scope; write `protected alias`

```lean
-- Topology/EMetricSpace/Lipschitz.lean, in namespace LipschitzWith; :210 at the base
protected theorem subtype_val (s : Set α) : LipschitzWith 1 (Subtype.val : s → α) :=
-- :210 and :213 at the head
protected theorem subtypeVal (s : Set α) : LipschitzWith 1 (Subtype.val : s → α) :=
@[deprecated (since := "2026-11-10")] alias subtype_val := LipschitzWith.subtypeVal
```

The target is right, and written in full because the short name would not resolve to a
protected theorem. The alias itself is not protected. It is the only one of the 75 old names
that was. It has been there since `94a4d79` (2026-11-10 18:52), through both earlier
recordings, and the review does not mention it. This is #45735's `IntegrableAtFilter.enorm`
again (`../45735/README.md`, *An alias that dropped `protected`*).

All 75 deprecations state exactly what the old name stated (T1): the renamed lemmas are about
`Subtype.val`, and no statement among them mentions a renamed lemma. 66 are dated 2026-11-10
and 9 dated 2026-11-11, the days they were written. Every target carries the old name's
attributes and docstring.

CI's Lean declarations diff for the same commit says "**+75** new declarations, **−0**
removed declarations", as this comparison does. A diff of names cannot show the item: the
name is on both sides.

## How it got here

Times are UTC. The names diffs are computed from the recorded dumps, and are what CI's Lean
diff would have said at each commit.

| commit | when | names | items | |
|---|---|---|---|---|
| `dd66210` "Fix" | 11-10 22:53 | +68 −6 | 7 | the first commit that built with every rename in; recorded in `../45865-dd66210/` |
| `fc664bf` "Fix deprecations/add missing ones" | 11-11 17:07 | | | six aliases: the 6 removed names of `dd66210`, and nothing else. Its Build was cancelled |
| `c4cef39` "Rename two private lemmas" | 17:10 | | | no Build |
| `e9b576f` "Last ones for this PR" | 17:13 | +75 −1 | 2 | 5 more theorems renamed, with 8 aliases, one block of which replaced an attribute line; recorded in `../45865-e9b576f/` |
| `97d82f1`, the same commit amended | 18:01 | +75 −0 | 1 | the attribute line put back |

At 18:01:13 Multramate commented on `e9b576f`, at the missing line: "I think this might be
accidentally deleted, hence the missing deprecation `Set.image_subtype_val_Iic_Ici`?" The
author force-pushed `97d82f1` 41 seconds later, took the PR out of WIP, and replied: "Indeed,
that's what I also figured out." Both had the name from CI's "−1".

Six of the seven items at `dd66210` and one of the two at `e9b576f` were names removed, so
CI's diff of names showed them, and they were fixed from it. The one item it cannot show is
the one left.

## What the review asked that the report does not say

Multramate's approval came with three more comments, all on the head:

* **`alias Measurable.subtype_val := Measurable.subtypeVal`: "Is this meant to be a
  deprecation?"** At the base `Measurable.subtype_val` was a plain alias of
  `Measurable.subtype_coe`, and the PR re-pointed it at the new name without deprecating it
  (`MeasureTheory/MeasurableSpace/Constructions.lean:224`). So a name in the form the PR is
  retiring stays, undeprecated, beside `Measurable.subtypeVal`. The report had it only as
  "`Measurable.subtype_val` — docstring reworded", which is the docstring `alias` generates,
  "**Alias** of `Measurable.subtype_coe`", following the target. It now lists it under
  *aliases re-pointed*, not flagged: "now alias of `Measurable.subtypeVal` (was of
  `Measurable.subtype_coe`, which this PR deprecates)" (*What it says about the tool*).
* **`unitInterval.measurePreserving_subtypeVal`: "I'd imagine there would be `volume` in the
  name?"** and a `-- XXX: should this be named subtypeVal instead?` left in
  `MeasureTheory/Measure/Restrict.lean`. Both are about which name is right, which the
  comparison does not judge.

## Smaller things, not flagged

* **33 names with `subtype_val` are left, undeprecated**, in the modules the PR touches (from
  the run's full dumps; the recorded ones keep only rows that changed):
  `Measurable.subtype_val` above, and the 32 `Set.image_subtype_val_Ici_Iic` "and friends"
  that the description sets aside.
* **15 old names were `to_additive` or `to_dual` translations of each other, and their aliases
  are not.** `AddAction.IsBlock.subtype_val_preimage`, the 6 `Set.preimage_subtype_val_I__` and
  the 8 `Set.image_subtype_val_I__subset` each have an alias written out, where
  `@[to_dual (attr := deprecated (since := …))] alias` on one would have made both and
  recorded the pair. Nothing depends on it for a deprecated name; #45735's last fixes wrote
  the attribute form.
* **The two private lemmas renamed by `c4cef39`** are in neither dump, as private names never
  are.

## What it says about the tool

* **The one item it flags is the one that names cannot show.** The seven other mistakes this
  PR made on the way were removed names, found from CI's "−6" and "−1" without this report.
  What the report adds at the head is the `protected`, with the line to write.
* **A removed name whose statement is nowhere, beside a declaration that lost `simp`, is an
  attribute line lost.** At `e9b576f` the report says "`Set.image_subtype_val_Iic_Ici` —
  removed without a deprecation", and under *attributes changed*, "`Set.image_subtype_val_Ici_Iic`
  — −simp". They are one edit: `@[to_dual (attr := simp)]` deleted from above the second,
  which made the first. The base row of the removed name says so (`g` true, `x` the other).
  Better: "removed; it was generated by `to_dual` from `Set.image_subtype_val_Ici_Iic`, which
  is still there and no longer has the attribute", as one item (`../45865-e9b576f/README.md`).
  **Made on 2026-11-11:** "removed without a deprecation; it was generated from
  `Set.image_subtype_val_Ici_Iic`, which no longer has the translation attribute that made
  it". It does not say `to_dual`, since `x` does not tell it from `to_additive`. The "−simp"
  stays where it was.
* **A generated name left without an alias reads well.** At `dd66210`, "removed without a
  deprecation (its translation `Set.preimage_subtype_val_Ici` did get one)", four times, three
  of them the first `to_dual` examples recorded. The script does not see generated names; this
  is #45536's and #45735's additive pattern.
* **An alias written under a name that never existed is two items that do not refer to each
  other, and the comment shows only one.** At `dd66210`, `Dense.denseRange_val` is "renamed to
  `Dense.denseRange_subtypeVal` with no deprecated alias left behind". The alias meant for it
  is among the 62 deprecations, as "`Dense.denseRange_subtype_val` — new deprecated alias →
  `Dense.denseRange_subtypeVal`", the one deprecation there that is not a rename. The comment
  shows a class's first 40 items and this is not one of them, as with #45735's notes. #45536
  at `72bf0a4` had two such aliases (`../45536-72bf0a4/README.md`); the comparator still does
  not pair them. Better, on the flagged item: "…; `Dense.denseRange_subtype_val`, new and
  already deprecated, points there: was that meant to be this name?" **Both made on
  2026-11-11:** the flagged item now ends with exactly that, and the alias leads the 62 in
  the comment, as a deprecation that is not a plain rename. Had the rename been matched with
  the alias rather than with its target, which sorts first, it would read as *deprecated
  alias made under another name*, as #45536's two do.
* **An alias re-pointed is reported as a docstring reworded.** `Measurable.subtype_val`'s only
  change is its target. The dump has `al.of` on both sides, so the item could read "alias of
  `Measurable.subtype_coe` → `Measurable.subtypeVal`", with the generated docstring left out.
  Whether to flag a plain alias left pointing at a renamed declaration from a name the
  rename retires is a question of naming, but the report could put it where a reviewer looks:
  one did ask. **Made on 2026-11-11:** a class of its own, *aliases re-pointed*, beside
  *older deprecations re-pointed* and worded like it: "now alias of `Measurable.subtypeVal`
  (was of `Measurable.subtype_coe`, which this PR deprecates)". Listed, not flagged. It has
  its own shape component, *alias changes*, since a plain alias is not a deprecation: a PR
  that only re-pointed one would otherwise read as "deprecations".
* **`semhash` was not needed for the deprecations, and little elsewhere.** With step 2's
  fields, or step 3's, the items for attention are the same at all three commits: 1, 7 and 2.
  As first recorded, 6 statements and 1 definition body in two modules read as changed without
  `semhash`, since they use the renamed `subtypeVal_mono` or another renamed lemma in a proof
  term; step 3 listed the 6 as printing the same. Since the hasher erases proofs (2026-11-11),
  none does. Compare #45536, where 564 of 570 deprecations fail at step 2: there the renamed
  constant is in every statement.
* **The report is 14.9 KB**, every name linked.

## Files

* `45865.md`: the report.
* `45865.{base,head}.jsonl`, `45865.{base,head}.sem.jsonl`: the dumps, pruned to the rows the
  comparison reads (`pruneDumps.py`).
* `45865.report.txt`, `45865.json`: the comparison in full, derived from the dumps by
  `regenFixtures.sh`.

`Test45865`, `Test45865AtDd66210` and `Test45865AtE9b576f` in
`tests/api_fingerprint/test_case_studies.py` pin what is said here.
