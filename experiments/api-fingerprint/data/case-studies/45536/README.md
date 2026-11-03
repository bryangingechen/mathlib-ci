# Case study: #45536, `chore: rename nnnorm -> nnNorm`

| | |
|---|---|
| PR | [#45536](https://github.com/leanprover-community/mathlib4/pull/45536), by JovanGerb; open when recorded on 2026-11-03 |
| head | `72bf0a4ee871` (2026-11-03): the PR's newest commit, and the newest whose `Build` succeeded |
| base | `dd0b07efc4b3` (2026-11-03), its merge base with master |
| toolchain | v4.36.0-rc2 |
| size | 174 modules modified, none added or deleted; +2,601 −1,438 lines |
| run | 248 s with `caseStudy.sh 45536 WORKTREE OUTDIR` |
| earlier recordings | at `b30694d57edf` and at `c2a115f5cd97`: see *How it got here* |

The PR renames `nnnorm` to `nnNorm` throughout, following the convention for names that
start with several capitals (`NNNorm`). Its description gives three steps: replace every
`nnnorm` with `nnNorm`, run `scripts/add_deprecations.sh` to leave a deprecated alias for each
renamed declaration, then fix by hand what the script got wrong.

`45536.md` is the report: the `#### Declarations diff (Lean)` section that the comparison would
put in the PR's summary comment.

## Result

**Shape: mixed (removals + deprecations + docstring changes + instance renames).** 2 aliases
made under other names; 568 deprecations; 6 older deprecations re-pointed; 11 docstring
changes; 10 module docstring changes; 2 instances renamed without an alias.

The name counts, +574 and −4, are exactly those of CI's Lean declarations diff for the same
commit, in the PR's summary comment. That diff lists the 578 names and stops there. It does not
say which of the 574 new names are deprecation targets, or why the 4 went.

Of the 568 deprecated aliases, 561 pass every deprecation check (`DESIGN.md`, *Deprecation
checks*). 555 of them state what the old name stated only up to renamed dependencies, which
`semhash` sees through (T1s). The 11 changed docstrings are the same rename in prose. The 6
older deprecations re-pointed are aliases deprecated before this PR, whose targets the rename's
find-and-replace moved past the names it deprecates (`Complex.conjCLE_nnorm` → `conjCLE_nnnorm`
became → `conjCLE_nnNorm`). That is right, and their generated docstrings changed with them.

## The 9 items that need attention

Every one is real. Each was checked against the source at both commits; line numbers are at
`72bf0a4`, under `Mathlib/`. `showDecls.py 45536/45536 --flagged`, run from
`data/case-studies/`, prints what both sides recorded for each.

### Two additive aliases under other names

| removed | deprecated alias added instead |
|---|---|
| `nnnorm_abs_zsmul` | `nnnorm_zsmul_abs` |
| `mem_closedBall_iff_nnnorm` | `mem_closedBall_iff_nnorm` |

The deprecated alias for the multiplicative name carries `@[to_additive]`, but not the additive
name the original gave it:

```lean
-- at the base
@[to_additive (attr := simp) nnnorm_abs_zsmul]
theorem nnnorm_zpow_abs (a : E) (n : ℤ) : ‖a ^ |n|‖₊ = ‖a ^ n‖₊ :=

-- at the head, Analysis/Normed/Group/Basic.lean:472
@[to_additive (attr := deprecated (since := "2026-10-31"))]
alias nnnorm_zpow_abs := nnNorm_zpow_abs
```

So `to_additive` generates the additive name from `nnnorm_zpow_abs`: `nnnorm_zsmul_abs`, a name
that never existed. Code that uses `nnnorm_abs_zsmul` fails with an unknown identifier and no
deprecation warning, and mathlib gains a deprecated name that nobody ever used. The alias of
`mem_closedBall_iff_nnnorm''` (line 966) does name its additive form, misspelt as
`mem_closedBall_iff_nnorm`. The fix is to name the old additive form, as `72bf0a4` did for five
others: `@[to_additive (attr := deprecated (since := "2026-10-31")) nnnorm_abs_zsmul]`.

### Seven deprecated aliases that point at another declaration

| alias | points at, which states | should point at |
|---|---|---|
| `Circle.nnnorm_smul` (`Analysis/Complex/Circle.lean:211`) | `nnNorm_smul`: `‖r • x‖₊ = ‖r‖₊ * ‖x‖₊` for any `NormSMulClass` | `Circle.nnNorm_smul`: `‖u • v‖₊ = ‖v‖₊` |
| `LinearIsometry.nnnorm_map` (`Analysis/Normed/Operator/LinearIsometry.lean:208`) | `nnNorm_map`: `‖f x‖₊ = ‖x‖₊` for any `IsometryClass` that is a `ZeroHomClass` | `LinearIsometry.nnNorm_map` |
| `LinearIsometryEquiv.nnnorm_map` (same file, `:550`) | `nnNorm_map`, as above | `LinearIsometryEquiv.nnNorm_map` |
| `MeasureTheory.Lp.coe_nnnorm` (`MeasureTheory/Function/LpSpace/Basic.lean:243`) | `coe_nnNorm`: `↑‖a‖₊ = ‖a‖` in any `SeminormedAddGroup` | `MeasureTheory.Lp.coe_nnNorm` |
| `MeasureTheory.StronglyMeasurable.nnnorm` (`MeasureTheory/Function/StronglyMeasurable/Basic.lean:983`) | `NNNorm.nnNorm`, the structure field: a definition | `MeasureTheory.StronglyMeasurable.nnNorm` |
| `MeasureTheory.AEStronglyMeasurable.nnnorm` (`…/StronglyMeasurable/AEStronglyMeasurable.lean:518`) | `NNNorm.nnNorm`, as above | `MeasureTheory.AEStronglyMeasurable.nnNorm` |
| `ProbabilityTheory.IdentDistrib.nnnorm` (`Probability/IdentDistrib.lean:249`) | `NNNorm.nnNorm`, as above | `ProbabilityTheory.IdentDistrib.nnNorm` |

Each intended target is `protected`, as a lemma about `‖·‖₊` in a namespace usually is, so that
it does not clash with the root lemma of the same name:

```lean
-- Analysis/Normed/Operator/LinearIsometry.lean:205, in `namespace LinearIsometry`
protected lemma nnNorm_map (x : E) : ‖f x‖₊ = ‖x‖₊ := by simp
protected lemma enorm_map (x : E) : ‖f x‖ₑ = ‖x‖ₑ := by simp

@[deprecated (since := "2026-10-31")] protected alias nnnorm_map := nnNorm_map
```

A protected name is not in scope under its short name, even inside its own namespace. So
`nnNorm_map` resolves to the root lemma, and the alias states that. Five of the seven aliases
are now `protected` themselves, which keeps the old name protected as it was but does not
change what it resolves to. `aliasResolution.lean`, in this directory, shows both with nothing
but Batteries. The fix is to qualify the target: `alias nnnorm_map := LinearIsometry.nnNorm_map`.
Three of the old names were theorems and are now aliases of a definition.

Nothing in Lean flags this, because the alias states exactly what its target states. A diff of
names does not show it either, because each old name exists on both sides. Only a comparison
of statements with the merge base shows that the old name used to state something else. The
comparator finds the intended target as the new name that states what the old name did, and
names it in place of a statement diff:

> `LinearIsometry.nnnorm_map` — alias of `nnNorm_map`, which states something else;
> `LinearIsometry.nnNorm_map` (new) states what the old name did

## Two named instances, listed but not flagged

`NormedField.denselyOrdered_range_nnnorm` and `ULift.nnnorm` were renamed with no alias. On the
PR, the author left them out as instances, and a reviewer noted that the style guide does not
require deprecating manually named instances. The comparator first flagged them as a decision
for the reviewer. It now lists them in a section of their own, *instances renamed without a
deprecated alias*, outside the warning box and the shape's `removals`. A removed instance is
still flagged, because losing one can change what typeclass inference finds.

## `protected` dropped, which the comparator does not report

Two protected declarations lost `protected` when deprecated: `Circle.nnnorm_smul` and
`MeasureTheory.Lp.coe_nnnorm`, both among the seven above. The comparator does not report this:
it compares visibility only for names that were not newly deprecated. At `b30694d` it was 11 of
11. Review caught the other nine, and they are now `protected alias`.

## How it got here

The case study was first recorded at `b30694d57edf` (2026-11-02), "one more missing
deprecation", against its merge base `c25839128f86`, with 24 items for attention. It was
recorded again at `c2a115f5cd97` (2026-11-03), against `428aa8288d06`, with 16, after the four
commits between them either failed to build or were cancelled. Then `152682a8d423` merged
master, and its `Build` was cancelled. `72bf0a4ee871`, "fix the last few deprecations", came
next. It changes only `Analysis/Normed/Group/Basic.lean`.

* **Seven additive lemmas removed, with no deprecation** (fixed by `c2a115f`):
  `eq_zero_or_nnnorm_pos`, `indiscreteTopology_iff_forall_nnnorm_eq_zero`,
  `nndist_eq_nnnorm_neg_add`, `nndist_eq_nnnorm_sub`, `nnnorm_multiset_sum_le`,
  `nnnorm_sum_le` and `nnnorm_sum_le_of_le`. The alias for each multiplicative form had no
  `@[to_additive]`, so the additive name got no alias at all.
* **`nnnormHom_apply`**, generated by `@[simps]` on `nnnormHom`, had no alias (fixed by
  `c2a115f`).
* **Five more additive aliases under other names** (fixed by `72bf0a4`): `nnnorm_add_le`,
  `nnnorm_neg`, `nnnorm_zero`, `nnnorm_natAbs_smul` and `nnnorm_isUnit_zsmul` had aliases made
  as `nnnorm_add_le'`, `nnnorm_neg'`, `nnnorm_zero'`, `nnnorm_nsmul_natAbs` and
  `nnnorm_zsmul_isAddUnit`. `72bf0a4` names the old additive form on each multiplicative alias,
  `@[to_additive (attr := deprecated (since := "2026-10-31")) nnnorm_add_le]`, so the five are
  now plain deprecations and the names that never existed are gone.
* **The two named instances** were flagged until the comparator's output changed on
  2026-11-03, between the second recording and this one (*What it says about the tool*).

The review thread had asked for exactly this list. Excerpts, with dates:

* 2026-11-01, a reviewer: "Declaration diff still says there are 78 removed declarations
  (without deprecation). Can you check those?"
* 2026-11-01, the author: "the script doesn't say explicitly which 78 declarations were
  removed, so I might have missed some".
* 2026-11-02, the author: "I think there will still be a small number of missed declarations.
  Is it possible to obtain the full declaration diff?"
* 2026-11-03, the reviewer: "If no one responds by tomorrow, we'll just hope that all these
  missing declarations are instances".
* 2026-11-03, the author, with `72bf0a4`: they had gone through a full declaration diff shared
  on Zulip, "and I've now fixed the final few missing deprecations that aren't instances."

That diff was not this comparator's report. It was a diff of names, made by hand with the
existing declarations-diff scripts. At `c2a115f`, a diff of names lists 9 removed: the two
named instances and the 7 additive names whose aliases were made under other names. The author
fixed 5 of those 7. The seven aliases that point at another declaration are not in it, because
each of their names exists on both sides.

| group | at `b30694d` | at `c2a115f` | at `72bf0a4` | raised in review or on Zulip |
|---|---|---|---|---|
| additive lemmas removed | 7 | fixed | fixed | 4 of them, in review |
| `simps` lemma | 1 | fixed | fixed | yes, in review |
| additive aliases under other names | 7 | 7 | 2 | their 7 old names, in the diff of names; 5 fixed |
| aliases that point elsewhere | 7 | 7, of which 5 now `protected alias` | 7, likewise | none as such; 5 asked to be `protected`. Not visible in a diff of names |
| named instances | 2 | 2 | 2, listed and no longer flagged | discussed; no alias needed |

## What it says about the tool

* **It answers the question the thread could not.** Each name that went is listed with the
  reason, next to its deprecated translation or to the name now stating its old statement.
* **It catches what Lean and a diff of names cannot.** An alias that resolves to the wrong
  lemma is consistent in the head environment, and its name is on both sides. Comparing
  statements with the base is the only way to see it. The diff of names shared on Zulip led to
  five fixes. The seven wrong-target aliases are still there.
* **Before step 4 it would bury all of this.** The same dumps, with only the fields each
  rollout step provides (`CI_INTEGRATION.md`, *Rollout*; `demo/buildDemo.py`, `at_step`):

  | fields | needs attention | of which a deprecated alias's statement changed |
  |---|---|---|
  | step 2: no `s`, no `semhash` | 565 | 562 |
  | step 3: adds `s` | 62 | 59 |
  | step 4: adds `semhash` | 9 | 7 |

  The type hash covers the names a statement mentions, so a renamed constant changes the hash
  of every statement that uses it. At step 2, 562 of the 568 deprecated aliases then fail the
  first deprecation check, and the 7 real ones are lost among them. Step 3's `s` clears those
  whose renamed constant hides behind notation (`‖a‖₊`), and finds the intended target of each
  of the 7. The 52 false ones left name it outright (`⇑f.nnnorm = nnnorm ∘ ⇑f`), or name an
  auto-param helper that is renamed with its lemma (`CFC.nnnorm_rpow._auto_1`).
  `CI_INTEGRATION.md`, *To resolve before deploying*, raised this for definition bodies and now
  records it for the deprecation check too. A rename is where it is worst. (Recounted at
  `72bf0a4`.)
* **Its output was changed after the first write-up** (2026-11-03), from the patterns in
  `FINDINGS.md`, *Rename chains*. Each item now says where the old name points and where its
  old statement went:
  * The additive aliases under other names read "renamed to `nnnorm_add_le'` with no
    deprecated alias left behind", although `nnnorm_add_le'` is itself a deprecated alias.
    They now have a class of their own, *deprecated alias made under another name*: "no
    deprecated alias; one was made as `nnnorm_zsmul_abs` → `nnNorm_abs_zsmul` instead,
    generated from `nnnorm_zpow_abs`".
  * The intended targets of the wrong-target aliases were listed as 7 "new declarations",
    which put `additions` into the shape. Each is now named in its alias's warning (above).
  * Those seven aliases each had a statement diff, hard to read because a line diff of two
    unrelated statements is all `-` then all `+`. The next three deprecations had diffs too,
    with identical sides: the renderer gave a diff to the first 10 items rather than to the
    statements that changed. A diff now appears only for a changed statement that no other
    name holds.
  * The two named instances are listed, not flagged (above), and the six older deprecations
    re-pointed are reported as such rather than as six reworded docstrings.

  One has not changed: a deprecation that drops `protected` is not reported (above).
* **Running it on an open PR found three problems in the scripts**, fixed alongside this case
  study:
  * `runPR.sh` could only compare a commit with its parent. It now takes `BASE`, the merge
    base.
  * A fork PR's oleans are filed in the cache under the fork's name. `cache get` looked under
    the worktree's own `origin`, found none of the 1,028 head-side files it needed, and
    `lake build` compiled them all, which took about 10 minutes. `runPR.sh` now takes
    `CACHE_REPO`, and `caseStudy.sh` sets it to the PR's repository.
  * `runPR.sh` refuses to build more than 100 uncached files unless told to. `cache get` had
    reworded the line that gives the count, so the script read zero and the refusal never
    fired. It now matches both wordings, and it stopped a run on `c2a115f`, made while CI was
    still uploading that commit's cache, after 413 of 1,028 files had arrived. The run on
    `72bf0a4` waited for CI's `Post-Build Step`, which uploads the cache, to succeed.

## Reproducing it

```bash
caseStudy.sh 45536 WORKTREE OUTDIR 72bf0a4ee871   # about 4 minutes with the cache warm
recordCaseStudy.py OUTDIR 45536
```

`WORKTREE` is any detached mathlib4 worktree (`DEVELOPING.md`, *Running a case study*).
`c2a115f5cd97` or `b30694d57edf` in place of `72bf0a4ee871` gives an earlier recording, each
against its own merge base. The PR's commits stay reachable through `refs/pull/45536/head`
after it merges or closes.

## Files

* `45536.md`: the report, as it would appear in the PR's summary comment.
* `45536.{base,head}.jsonl`, `45536.{base,head}.sem.jsonl`: the dumps, pruned to the rows the
  comparison reads (`pruneDumps.py`): 1.4 MB of the full 15.8 MB, classifying identically.
* `45536.report.txt`, `45536.json`: the comparison in full, as text and as data. They and
  `45536.md` are derived from the dumps by `regenFixtures.sh`. Only the declaration counts in
  the text report's first two lines and in the JSON are those of the pruned dumps: the full ones
  had 12,533 and 13,103.
* `aliasResolution.lean`: what `alias` resolves a protected target's short name to.
