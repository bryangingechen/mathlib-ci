# Case study: #45536, `chore: rename nnnorm -> nnNorm`

| | |
|---|---|
| PR | [#45536](https://github.com/leanprover-community/mathlib4/pull/45536), by JovanGerb; open when recorded on 2026-11-05, and merged that day at 20:58 UTC as `c58c2001591`, whose diff from its parent is line for line this recording's |
| head | `2b37ec62a9af` (2026-11-05): the PR's newest commit, and the newest whose `Build` succeeded |
| base | `dd0b07efc4b3` (2026-11-03), its merge base with master |
| toolchain | v4.36.0-rc2 |
| size | 174 modules modified, none added or deleted; +2,601 −1,438 lines |
| run | 230 s with `caseStudy.sh 45536 WORKTREE OUTDIR` |
| earlier recordings | at `b30694d57edf` and `c2a115f5cd97`, and at `72bf0a4ee871`, kept in `../45536-72bf0a4/`: see *How it got here* |

The PR renames `nnnorm` to `nnNorm` throughout, following the convention for names that
start with several capitals (`NNNorm`). Its description gives three steps: replace every
`nnnorm` with `nnNorm`, run `scripts/add_deprecations.sh` to leave a deprecated alias for each
renamed declaration, then fix by hand what the script got wrong.

`45536.md` is the report: the `#### Declarations diff (Lean)` section that the comparison would
put in the PR's summary comment.

## Result

**Shape: mixed (deprecations + alias changes + docstring changes + instance renames).** 570
deprecations; 6 older deprecations re-pointed; 1 alias re-pointed; 10 docstring changes; 10
module docstring changes; 2 instances renamed without an alias. **Nothing needs attention.**
The alias re-pointed is `spectrum.gelfand_formula`, a plain alias, not deprecated, now of
`spectrum.pow_nnNorm_pow_one_div_tendsto_nhds_spectralRadius`; until 2026-11-11 it read as a
docstring reworded, the 11th.

The name counts, +572 and −2, are exactly those of CI's Lean declarations diff for the same
commit, in the PR's summary comment. That diff lists the 574 names and stops there. This one
says that the 572 new names are the targets of the 570 deprecations plus the two instances'
new names, and that the 2 removed are those instances.

All 570 deprecated aliases pass every deprecation check (`DESIGN.md`, *Deprecation checks*).
564 of them state what the old name stated only up to renamed dependencies, which `semhash`
sees through (T1s); the other 6 state exactly what it did (T1). The 10 changed docstrings are
the same rename in prose. The 6 older deprecations re-pointed are aliases deprecated before
this PR, whose targets the rename's find-and-replace moved past the names it deprecates
(`Complex.conjCLE_nnorm` → `conjCLE_nnnorm` became → `conjCLE_nnNorm`). That is right, and
their generated docstrings changed with them.

## The 9 items at `72bf0a4`, and how each was fixed

At `72bf0a4ee871` the comparator flagged 9 items, and every one was real. Its report was
posted on the PR by hand on 2026-11-03. All 9 were fixed in two commits: `5519e27` fixed the
two additive aliases, and `2b37ec6` fixed the seven aliases that pointed at another
declaration. That recording is kept in `../45536-72bf0a4/`, because its items are the only
real-world examples of either pattern. `showDecls.py 45536-72bf0a4/45536-72bf0a4 --flagged`,
run from `data/case-studies/`, prints what both sides recorded for each. Line numbers below
are under `Mathlib/`, and are the same at both commits.

### Two additive aliases under other names: fixed by `5519e27`, from the report

| removed at `72bf0a4` | deprecated alias added instead |
|---|---|
| `nnnorm_abs_zsmul` | `nnnorm_zsmul_abs` |
| `mem_closedBall_iff_nnnorm` | `mem_closedBall_iff_nnorm` |

The deprecated alias for the multiplicative name carried `@[to_additive]`, but not the additive
name the original gave it:

```lean
-- at the base
@[to_additive (attr := simp) nnnorm_abs_zsmul]
theorem nnnorm_zpow_abs (a : E) (n : ℤ) : ‖a ^ |n|‖₊ = ‖a ^ n‖₊ :=

-- at 72bf0a4, Analysis/Normed/Group/Basic.lean:472
@[to_additive (attr := deprecated (since := "2026-10-31"))]
alias nnnorm_zpow_abs := nnNorm_zpow_abs
```

So `to_additive` generated the additive name from `nnnorm_zpow_abs`: `nnnorm_zsmul_abs`, a name
that never existed. Code that used `nnnorm_abs_zsmul` would have failed with an unknown
identifier and no deprecation warning. The alias of `mem_closedBall_iff_nnnorm''` (line 966)
did name its additive form, misspelt as `mem_closedBall_iff_nnorm`.

`5519e27`, "two more missed ones", came 34 minutes after the report was posted. It names the
old additive form on both, `@[to_additive (attr := deprecated (since := "2026-10-31"))
nnnorm_abs_zsmul]`, and changes nothing else. The author, on the PR: "Thanks, the
'deprecated alias made under another name (2)' did point to two more mistakes."

### Seven deprecated aliases that pointed at another declaration: fixed by `2b37ec6`, after a review comment

| alias | at `72bf0a4`, points at, which states | at `2b37ec6`, points at |
|---|---|---|
| `Circle.nnnorm_smul` (`Analysis/Complex/Circle.lean:211`) | `nnNorm_smul`: `‖r • x‖₊ = ‖r‖₊ * ‖x‖₊` for any `NormSMulClass` | `Circle.nnNorm_smul`: `‖u • v‖₊ = ‖v‖₊` |
| `LinearIsometry.nnnorm_map` (`Analysis/Normed/Operator/LinearIsometry.lean:208`) | `nnNorm_map`: `‖f x‖₊ = ‖x‖₊` for any `IsometryClass` that is a `ZeroHomClass` | `LinearIsometry.nnNorm_map` |
| `LinearIsometryEquiv.nnnorm_map` (same file, `:550`) | `nnNorm_map`, as above | `LinearIsometryEquiv.nnNorm_map` |
| `MeasureTheory.Lp.coe_nnnorm` (`MeasureTheory/Function/LpSpace/Basic.lean:243`) | `coe_nnNorm`: `↑‖a‖₊ = ‖a‖` in any `SeminormedAddGroup` | `MeasureTheory.Lp.coe_nnNorm` |
| `MeasureTheory.StronglyMeasurable.nnnorm` (`MeasureTheory/Function/StronglyMeasurable/Basic.lean:983`) | `NNNorm.nnNorm`, the structure field: a definition | `MeasureTheory.StronglyMeasurable.nnNorm` |
| `MeasureTheory.AEStronglyMeasurable.nnnorm` (`…/StronglyMeasurable/AEStronglyMeasurable.lean:518`) | `NNNorm.nnNorm`, as above | `MeasureTheory.AEStronglyMeasurable.nnNorm` |
| `ProbabilityTheory.IdentDistrib.nnnorm` (`Probability/IdentDistrib.lean:249`) | `NNNorm.nnNorm`, as above | `ProbabilityTheory.IdentDistrib.nnNorm` |

Each intended target is `protected`, as a lemma about `‖·‖₊` in a namespace usually is, so that
it does not clash with the root lemma of the same name. A protected name is not in scope under
its short name, even inside its own namespace, so the alias's short name resolved to the root
lemma, and the alias stated that. Making the alias `protected` too, as review had asked for
five of them, did not change what it resolved to. `aliasResolution.lean`, in this directory,
shows both with nothing but Batteries. Three of the old names, theorems at the base, were
aliases of a definition at `72bf0a4`.

Nothing in Lean flags this, because the alias states exactly what its target states. A diff of
names does not show it either, because each old name exists on both sides. Only a comparison
of statements with the merge base shows that the old name used to state something else. The
comparator found the intended target as the new name that states what the old name did, and
named it in place of a statement diff:

> `LinearIsometry.nnnorm_map` — alias of `nnNorm_map`, which states something else;
> `LinearIsometry.nnNorm_map` (new) states what the old name did

The author first took these seven for false positives (2026-11-04): "it seemed that the rest
were false positives. I don't know how the list was generated..." The same day a reviewer,
reading CI's diff of names, had written: "Actually, I think this is fine now since the
declarations diff says only 2 are deleted (which are the instances)." On 2026-11-05 a review
comment on `Circle.lean:211` said what the warning had not: that the alias resolves to
`nnNorm_smul` in the root namespace, not to `Circle.nnNorm_smul`, with the fix as a suggestion.
The author: "Oh I see! I could not understand that from the warning message." `2b37ec6`, "fix
the protected deprecations", came 48 minutes after that comment. It qualifies all seven
targets, and makes the two that had lost `protected` protected again:

```lean
-- Analysis/Normed/Operator/LinearIsometry.lean:208
-@[deprecated (since := "2026-10-31")] protected alias nnnorm_map := nnNorm_map
+@[deprecated (since := "2026-10-31")] protected alias nnnorm_map := LinearIsometry.nnNorm_map

-- Analysis/Complex/Circle.lean:211
-@[deprecated (since := "2026-10-31")] alias nnnorm_smul := nnNorm_smul
+@[deprecated (since := "2026-10-31")] protected alias nnnorm_smul := Circle.nnNorm_smul
```

## Two named instances, listed but not flagged

`NormedField.denselyOrdered_range_nnnorm` and `ULift.nnnorm` were renamed with no alias. On the
PR, the author left them out as instances, and a reviewer noted that the style guide does not
require deprecating manually named instances. The comparator first flagged them as a decision
for the reviewer. It now lists them in a section of their own, *instances renamed without a
deprecated alias*, outside the warning box and the shape's `removals`. A removed instance is
still flagged, because losing one can change what typeclass inference finds.

## `protected` dropped

At `b30694d`, 11 protected declarations lost `protected` when deprecated. Review asked for
nine of them back; `2b37ec6` restored the last two, `Circle.nnnorm_smul` and
`MeasureTheory.Lp.coe_nnnorm`. At `2b37ec6` every deprecated alias is as protected as its old
name was. The comparator reported none of the 11 at the time: it compared visibility only for
names that were not newly deprecated. Since 2026-11-06 a deprecation that drops `protected` is
flagged (`DESIGN.md`, *Deprecation checks*), after a reviewer asked for the check on #45735. On
the `72bf0a4` recording, the last two are among the seven aliases past a `protected` target,
whose warning now says to write `protected alias`.

## How it got here

The case study was first recorded at `b30694d57edf` (2026-11-02), "one more missing
deprecation", against its merge base `c25839128f86`, with 24 items for attention. It was
recorded again at `c2a115f5cd97` (2026-11-03), against `428aa8288d06`, with 16, after the four
commits between them either failed to build or were cancelled. Then `152682a8d423` merged
master, and its `Build` was cancelled. `72bf0a4ee871`, "fix the last few deprecations", was
recorded against `dd0b07efc4b3`, with 9. Every commit since has the same merge base:

* `5519e275b11b` (2026-11-03), "two more missed ones": the two additive aliases (above).
* `4b0a2bd`, `c30fa00` and `604202f` (2026-11-04) renamed `smul` to `sMul`, `zpow` to `zPow`,
  and the like, in lemmas the PR already renames, as review had asked. Review then asked to
  leave those for a wider discussion, and `a4ee423`, `795f329` and `133dd0e` reverted all three.
  `133dd0e` has the same tree as `5519e27`.
* `2b37ec62a9af` (2026-11-05), "fix the protected deprecations": the seven aliases (above).

Earlier fixes, before `72bf0a4`:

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
  `nnnorm_zsmul_isAddUnit`. `72bf0a4` names the old additive form on each multiplicative alias.
* **The two named instances** were flagged until the comparator's output changed on
  2026-11-03, between the second recording and the third (*What it says about the tool*).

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
* 2026-11-03, this comparator's report at `72bf0a4` posted on the PR; `5519e27` followed.
* 2026-11-04, a reviewer: "I think this is fine now since the declarations diff says only 2
  are deleted (which are the instances)."
* 2026-11-05, a review comment explaining the first wrong-target alias; `2b37ec6` followed.

The diff shared on Zulip was a diff of names, made by hand with the existing
declarations-diff scripts. At `c2a115f` it lists 9 removed: the two named instances and the 7
additive names whose aliases were made under other names. The author fixed 5 of those 7 from
it. This comparator's report led to the other 9 fixes.

| group | at `b30694d` | at `c2a115f` | at `72bf0a4` | at `2b37ec6` | found by |
|---|---|---|---|---|---|
| additive lemmas removed | 7 | fixed | fixed | fixed | review: 4 of them |
| `simps` lemma | 1 | fixed | fixed | fixed | review |
| additive aliases under other names | 7 | 7 | 2 | fixed | the diff of names: 5; this report: 2 |
| aliases that point elsewhere | 7 | 7, of which 5 now `protected alias` | 7, likewise | fixed | this report, and a review comment explaining it. Not visible in a diff of names |
| named instances | 2 | 2 | 2, listed and no longer flagged | 2, listed | discussed; no alias needed |
| **needs attention** | 24 | 16 | 9 | 0 | |

## What it says about the tool

* **It answers the question the thread could not.** Each name that went is listed with the
  reason, next to its deprecated translation or to the name now stating its old statement.
* **It catches what Lean and a diff of names cannot.** An alias that resolves to the wrong
  lemma is consistent in the head environment, and its name is on both sides. Comparing
  statements with the base is the only way to see it. With CI's diff of names down to the two
  instances, a reviewer judged the PR fine while all seven were still there.
* **A warning has to say why, and what to write.** "Alias of `nnNorm_smul`, which states
  something else; `Circle.nnNorm_smul` (new) states what the old name did" was right, but the
  author read it as a false positive. What it took was a review comment giving the mechanism,
  the short name resolving past a `protected` lemma, and the fix as a suggestion. The comparator
  has what it needs to say both: the alias's namespace, its target in the root namespace, and
  the `p` field of the intended target. Since 2026-11-06 the warning says both: "…;
  `Circle.nnNorm_smul` (new) states what the old name did, but is `protected`, so the short
  name `nnNorm_smul` skips it; write `protected alias nnnorm_smul := Circle.nnNorm_smul`", the
  fix `2b37ec6` made.
* **A report pasted by hand goes stale.** The report was of `72bf0a4`. A reviewer reading it
  the next day looked for `mem_closedBall_iff_nnorm` and could not find it anywhere in the diff,
  because `5519e27` had already removed it. In CI, the report would be redone on each push.
* **Before step 4 it would bury all of this, and cry wolf on a clean rename.** The same dumps,
  with only the fields each rollout step provides (`CI_INTEGRATION.md`, *Rollout*;
  `demo/buildDemo.py`, `at_step`):

  | fields | needs attention at `72bf0a4` | of which a deprecated alias's statement changed | at `2b37ec6` | of which |
  |---|---|---|---|---|
  | step 2: no `s`, no `semhash` | 565 | 562 | 565 | 564 |
  | step 3: adds `s` | 62 | 59 | 53 | 52 |
  | step 4: adds `semhash` | 9 | 7 | 0 | 0 |

  The type hash covers the names a statement mentions, so a renamed constant changes the hash
  of every statement that uses it. At step 2, all but the 6 deprecated aliases whose statements
  mention no renamed constant fail the first deprecation check. At `72bf0a4` the 7 real ones
  were lost among them; at `2b37ec6`, where nothing is wrong, all 564 are false alarms. Step
  3's `s` clears those whose renamed constant hides behind notation (`‖a‖₊`). The 52 false
  ones left name it outright (`⇑f.nnnorm = nnnorm ∘ ⇑f`), or name an auto-param helper that is
  renamed with its lemma (`CFC.nnnorm_rpow._auto_1`). The remaining item at steps 2 and 3 is
  the instance `NormedField.denselyOrdered_range_nnnorm`, whose rename is not paired without
  `semhash`. `CI_INTEGRATION.md`, *Step 2*, raised this for definition
  bodies and the deprecation check, and since 2026-11-11 holds both back until step 4. A rename is where it is worst.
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

  A deprecation that drops `protected` was not reported then; it is now (above).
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
    still uploading that commit's cache, after 413 of 1,028 files had arrived. The runs on
    `72bf0a4` and `2b37ec6` waited for CI's `Post-Build Step`, which uploads the cache, to
    succeed.

## Reproducing it

```bash
caseStudy.sh 45536 WORKTREE OUTDIR 2b37ec62a9af   # about 4 minutes with the cache warm
recordCaseStudy.py OUTDIR 45536
LABEL=45536-72bf0a4 caseStudy.sh 45536 WORKTREE OUTDIR 72bf0a4ee871
recordCaseStudy.py OUTDIR 45536-72bf0a4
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
* `../45536-72bf0a4/`: the same, at `72bf0a4`, with the 9 items. Its base side is the same
  merge base, and its pruned base rows are identical to these.
