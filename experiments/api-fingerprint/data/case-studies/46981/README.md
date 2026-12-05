# Case study: #46981, `chore(*): use X, Y, Z for topological spaces`

| | |
|---|---|
| PR | [#46981](https://github.com/leanprover-community/mathlib4/pull/46981), by YaelDillies, from a fork; open, labelled `t-topology`, `LLM-generated` and `awaiting-author` |
| head | `89bfe4d0767b` (2026-12-05), its newest commit. Its `Build` failed, in `Counterexamples` only, and CI uploaded `Mathlib`'s oleans |
| base | `07be4bec1b92` (2026-12-04), its merge base with master (#46925) |
| toolchain | v4.37.0-rc2 on both sides |
| size | 306 modules of `Mathlib`; +11,233 −11,233 lines |
| prototype | 491 s with `caseStudy.sh 46981 .worktrees/arch-master OUTDIR 89bfe4d0767b`, on 2026-12-05; 21,390 declarations on each side, in the 306 modules; 2.8 GB peak RSS |
| Lean tool | `apidiff run --base-commit` of `api-fingerprint/tool` at `0b046cb`, mathlib-ci #107's head, in the copy built for #46082; in the same worktree, the same day |
| olean checker | `oleanProbe/`'s `oleancheck`, built for v4.37.0-rc2, on the base view that the tool's run fetched (`WORK/base`), for the 306 modules whose public `.olean` differs |

Run at Bryan's request (2026-12-05), by the prototype and the tool as #46082 was, and by the
olean probe's checker as well. The PR renames binders. The prototype's hashes erase binder names
(`DESIGN.md`, *Hashing*) and the tool compares names only, but the checker grades binder names
(`FINDINGS.md`, *Phase 3*). No reviewer had asked for a report.

The description: "... uniform spaces, metric spaces... Part of #9866." It renames the type
variables of topological, uniform and metric spaces from `α`, `β`, `γ` to `X`, `Y`, `Z`. The
first commit, `b691d0200fac`, was pushed at 07:52Z. A reviewer, grunweg, asked for the checklist
from #7589 to be followed. The second, `89bfe4d0767b` ("follow Michael's checklist", 13:10Z),
adds the checklist to the description and re-letters 19 files. Both commits' `Build` failed in
the same two places, outside `Mathlib`:

```
Counterexamples/SeparableNotSecondCountable.lean:52:72: Invalid argument name `α` for function `countable_setOfPred_covBy_left`
Counterexamples/SorgenfreyLine.lean:137:21: Invalid argument name `α` for function `isClosed_le_prod`
```

So CI skipped the post-build step, and its comment's Lean section still says "pending". Its
regex diff lists 503 `+ instance …` and 503 `- instance …` lines, one per anonymous instance
whose source line changed, and 363 lines of counts for names such as `comp_continuous_iff`.

## What the PR does

* **It renames binders**, in 306 modules, and changes little else. Paired line by line, the diff swaps
  21,805 tokens: `α` → `X` 14,877 times, `β` → `Y` 3,980, `β` → `X` 836, `γ` → `Z` 718, and 33
  other pairs, among them `X` → `π` (102) where `X` named a family. Of the changed lines, 12 do
  not pair token for token. 6 of these merge, reorder or extend binder groups, and 6 add or
  move a comment.
* **3 statements reorder their binders** as well as renaming them:
  * `ContinuousAt.isTheta`: `{α F : Type*} {E : Type*}` → `{X E F : Type*}`, so `E` and `F`
    change places, and with them the universes `u_16` and `u_17`;
  * `HasCompactSupport.norm` and `hasCompactSupport_norm_iff`, in `Normed/Group/Basic`, whose
    section used `α` from the file's `variable {𝓕 α ι E F G : Type*}`. The PR adds `X` at
    the end of that line, so `X` now comes after `E`, as its universe does (`.{u_4, u_7}`,
    where it was `.{u_2, u_4}` with `α` first).

  A call with `@` or with explicit universes means something else now.
* **Two theorems now bind `Y` twice**: `HasOpenLowerSections.comp` and
  `HasOpenLowerSectionsOn.comp` (`Topology/Semicontinuity/Defs.lean:913–922`). Their section's
  `variable {γ : Type*} …` became `variable {Y : Type*} …` while `Y` was already a variable of
  the file (line 67), which `f : X → Set Y` uses. The head prints the second as `Y_1`, and
  only the first can be passed by name. This is the clash that item 1 of the checklist asks
  the author to look for. The second commit leaves it in place.
* **Docstrings**: 355 declarations' and 43 modules' docstrings swap the same letters.
* **Named arguments**: 236 named arguments such as `(α := …)`, in 77 files, are rewritten to the
  new names. In 21 of the modified modules that is the whole change, and their oleans are
  byte for byte the base's. The two in `Counterexamples` were missed, which is what broke the
  build.
* **No name is added or removed.**

## The prototype's result

**Shape: mixed (statement changes + docstring changes).** 3 statements changed; 355 docstring
changes; 43 module docstring changes. Nothing needs attention. All 401 items are real. The
renaming of binders, which is what the PR does, is in none of them.

* **The 3 statements are T4**, "really changed", each with its binder diff. Each is a reorder
  of implicit binders whose binders were renamed too. T3r ("arguments reordered") misses them:
  it matches the binders of the two sides by name and type (`binder_reorder`), and the names
  changed. Steps 2a and 2b do not report them: 2a compares no statements, and 2b drops a
  statement whose `te` differs as well as its `t`, as all three do, since their universes moved.
* **The renamed binders are not reported.** 9,626 of the 21,390 declarations print otherwise
  on the two sides with the same type hash. 9,565 rename binders, and 61, all in
  `Normed/Group/Basic`, rename only universes. That file's added `X` takes `u_7`, so the
  auto-bound universes after it move up by one (`u_7` → `u_8`), in the same order. The hashes
  erase binder names (`DESIGN.md`, *Hashing*), as they were designed to, so 45% of the
  declarations in the 306 modules change in a way that breaks named arguments, and the report
  is silent on all of them.
* **The two `Y`s** print as `Y_1`. No class sees them.
* **The 355 docstrings** are listed as "reworded", and the 43 modules as "changed". They are
  all letter swaps.

**Steps 2a and 2b** report the 355 docstrings and the 43 modules, and nothing else.

The comment, `46981.md`, 21.1 KB, shows the 3 statements' binder diffs, then 40 of the 355
docstrings ("…and 315 more in 84 other modules") and 40 of the 43 modules.

## The checker's result

It grades each constant of the base's oleans in the head's environment (`FINDINGS.md`, *What
building it found*). Over the 306 modules whose public `.olean` differs: **9,599 statements
`binder-names`, 61 `universe-names` and 3 `not-defeq`**, and the values of 1,274 definitions
`binder-names`, whose `fun` binders repeat the renamed ones. 11,637 are `same`, and 5,950 are
internal and skipped. It took 11.8 s, 1.4 s of that grading, with a 1.95 GB peak RSS.

* **Against the prototype's dumps**, joined by name, every name whose printed type differs is
  `binder-names` (9,565) or `universe-names` (61). The 3 T4 are `not-defeq`, with no flag to say
  that they are reorders: `bi` stays off, since the binders that moved are implicit on both
  sides. `oleanProbe/recall.py` finds recall of 3 out of 3. What it counts as noise, 9,633 names
  whose `k`, `t`, `te` and `v` are equal in the recording, is the renamed binders, which are
  real changes here.
* **What it sees that the dump does not:**
  * 5 types whose binder names do not print, `MetricSpace : Type u → Type u` among them:
    `EMetricSpace`, `MetricSpace`, `UniformSpace`, `UniformSpace.Core` and
    `UpgradedStandardBorel`;
  * 27 rows in 23 modules that the PR does not touch. 24 are `congr_simp` lemmas and one an
    `hcongr_2`, realised there for constants whose binders were renamed. The other 2 are
    deprecated aliases in `Topology/Order/LeftRightNhds`, `nhdsGE_basis_Ico` and its dual
    `nhdsLE_basis_Ioc`, whose types are their targets' and carry the new names;
  * 2 more `congr_simp` rows realised in modified modules, which the dump does not hold.
* **`bn` holds the first pair of names that differ**, not each declaration's whole renaming.
  There are 18 such first pairs, the most common being `α` → `X` (8,553), `β` → `X` (441),
  `β` → `Y` (155) and `β` → `E` (110).
* **By kind**: 7,987 theorems, 1,342 definitions, and 90 each of inductive types, constructors
  and recursors. The 90 inductive types are the structures and classes whose parameters were
  renamed, such as `CompleteSpace`, `DiscreteTopology` and `ConnectedSpace`.

## What it says about the tool

* **Binder names are part of the API, and this PR shows it.** Its own build broke on the two
  named arguments it missed, and it rewrote 236 others. A project downstream that writes
  `(α := …)` breaks the same way. The prototype says "3 statements changed" and the tool "no
  API change". Only the checker sees the 9,599. For the hasher's choices (`PLAN.md`, *Open
  questions*), this is the case for grading binder names rather than erasing them.
* **Grading them is not enough for a readable comment.** 9,599 items listed one by one would be
  of no use. As with the renames grouped by substitution (#46082), one line per renaming would
  do: "9,599 declarations rename their binders, so named arguments to them change: `α` → `X` in
  8,553, …". The checker's `bn` keeps only the first pair, so the grouping needs each
  declaration's whole map of renamed binders.
* **A reorder under new names is still a reorder.** The 3 read as T4 and `not-defeq`, where each
  moves implicit binders and renames them. With the renaming applied first, T3r's test would
  read them as it reads #45083's: "`{E}` now before `{F}`".
* **The two `Y`s** are seen by no comparison. A check on the head alone would see them: two
  binders of a hand-written declaration that share a name. Lean's own constructions are full of
  these: 273 declarations at the base print one, `mk.inj` and `noConfusion` among them.
* **"Shape: no API change" says more than the tool compares.** The headline adds "(only names,
  modules and kinds are compared)", as decided (`PLAN.md`, *Decisions*), but the shape line
  does not. On this PR it is the one line that is wrong in the way that matters.

## The Lean tool's result

**Shape: no API change.** "No declaration changed (only names, modules and kinds are
compared)." +0 −0, of 368,352 declarations on each side. `tool.md` is 283 bytes.

### The selection

639 of the base's 8,754 modules:

* **285 of the 306 modified modules.** 275 differ in their public `.olean`: 166 in all three
  files, 74 in `.olean` and `.olean.private`, 30 in `.olean` alone, and 5 in `.olean` and
  `.olean.server`. 10 differ in `.olean.private` alone. The other 21 differ in no file: their
  edits are named arguments only.
* **354 modules that the PR does not touch.** 323 differ in `.olean.private` alone, and 31 in
  their public `.olean` too (15 in all three files, 14 in `.olean` and `.olean.private`, 2 in
  `.olean` alone). The 31 are where the checker's 27 rows outside the PR lie, in 23 of them.
  What changed in the 323 proofs is not checked.

So 306 modules differ in their public `.olean`, as many as the PR modifies, but they are not
the same 306.

### Cost, on the laptop

On the Apple M4 with 16 GB, with about 12 GB of a 13 GB swap file in use during the runs: paging,
so these are not CI's times.

| step | time | what |
|---|---|---|
| the head's `cache get`, from the fork | 26 s | 1,617 archives downloaded |
| `apidiff run --base-commit` | 93 s, 3.70 GB peak RSS | the base's archive names computed for both sides in 2.5 s; 2,894 of the base's archives named otherwise than the head's, 137.0 MB, 1,273 from the cache's directory, which the prototype's run had filled, and 1,621 downloaded in 1.8 s, unpacked in 4.4 s and hashed in 3.8 s; the 639 whose files differ kept; selection 0.4 s; the head imported in 19.1 s, 39,794 declarations read in 23.2 s; the base view imported in 26.9 s, read in 5.3 s; analysis 0.1 s |
| `oleancheck` | 11.8 s, 1.95 GB peak RSS | `Mathlib` imported in 9.8 s, the first pass 1.0 s, the 306 modules graded in 1.4 s |

The checker costs about an eighth of the tool's run here, for 9,663 rows.

## The first commit

`b691d0200fac` was run first, the same way, and is not kept. The prototype took 549 s and
reported the same 3 statements, with 356 docstring changes and 41 module docstring changes;
9,579 declarations printed otherwise with equal hashes. The tool said "no API change" again,
in 202 s. The checker graded 9,552 statements `binder-names`, 61 `universe-names` and 3
`not-defeq`, and 1,255 values `binder-names`. The two `Y`s were there too. The second commit
swaps 939 more tokens in 19 files (`Y` → `X` 459, `Z` → `Y` 177, `W` → `Z` 105, `X` → `W` 50,
`x` → `y` 48, …), binder names only, and fixes neither the clash nor `Counterexamples`.

## Files

* `46981.{base,head}.jsonl` and `.sem.jsonl`: the prototype's dumps, pruned to the rows that
  differ (`pruneDumps.py`). The 9,626 rows whose only difference is their printed type stay,
  since `pruneDumps.py` ignores only `l` and `src`, and they are the binder names' record. That
  is why the four files hold 11.2 MB. `46981.report.txt`, `46981.md` and `46981.json`: the
  comparison, derived from them by `regenFixtures.sh`.
* `check.jsonl` and `check.txt`: the checker's rows and its summary by module.
* `tool.delta.json`: the delta `apidiff run` wrote. `tool.md` and `tool.txt`: its renderings.
* `tool.selection.tsv`: `WORK/selection.tsv`. Its modules whose `.olean` differs are the
  checker's input.
* `tool.changed.txt`: the diff's files, which `--base-commit` read from git.

Not kept: the base's index and the base view (`WORK/base`), which `--base-commit` makes again,
and the first commit's runs.

## Running it again

The prototype: `caseStudy.sh 46981 WORKTREE OUTDIR 89bfe4d0767b` (its `Build` failed, so name
the commit). The tool: as in its `README.md`, *On your own branch*, in a checkout at the head
with the head's oleans from `lake exe cache --repo=YaelDillies/mathlib4 get`,
`--base-commit 07be4bec1b92c693dec7389c15b7f94a40bb4885` and `--work WORK`. The checker, from
the same checkout: `lake --dir experiments/api-fingerprint/oleanProbe build`; the modules whose
third column in `WORK/selection.tsv` begins with `.olean,` or is `.olean`; then
`LEAN_PATH="$(lake env printenv LEAN_PATH)" oleanProbe/.lake/build/bin/oleancheck --base-dir
WORK/base/.lake/build/lib/lean --modules MODULES --out check.jsonl`.
