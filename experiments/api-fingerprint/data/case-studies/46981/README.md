# Case study: #46981, `chore(*): use X, Y, Z for topological spaces`

| | |
|---|---|
| PR | [#46981](https://github.com/leanprover-community/mathlib4/pull/46981), by YaelDillies, from a fork; open, labelled `t-topology` and `LLM-generated` |
| head | `49a3b6f6bf8c` (2026-12-05), its newest commit and the first whose `Build` succeeded. It changes two lines of `Counterexamples` and nothing in `Mathlib` from `89bfe4d0767b`, which was recorded here first (*The earlier commits*) |
| base | `07be4bec1b92` (2026-12-04), its merge base with master (#46925) |
| toolchain | v4.37.0-rc2 on both sides |
| size | 306 modules of `Mathlib` and 2 files of `Counterexamples`; +11,235 −11,235 lines |
| prototype | 290 s with `caseStudy.sh 46981 .worktrees/arch-master OUTDIR`, on 2026-12-05; 21,390 declarations on each side, in the 306 modules; 3.4 GB peak RSS |
| Lean tool | `apidiff run --base-commit` of `api-fingerprint/tool` at `319518b`, mathlib-ci #107's head with the shape line "no change found", in a copy built for v4.37.0-rc2; in the same worktree, the same day |
| olean checker | `oleanProbe/`'s `oleancheck` at `08111c3`, built for v4.37.0-rc2, on the base view that the tool's run fetched (`WORK/base`), for the 306 modules whose public `.olean` differs |

Run at Bryan's request (2026-12-05), by the prototype and the tool as #46082 was, and by the
olean probe's checker as well; run again at the PR's third commit, at Bryan's request the same
day. The PR renames binders. The prototype's hashes erase binder names (`DESIGN.md`,
*Hashing*) and the tool compares names only, but the checker grades binder names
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

The third, `49a3b6f6bf8c` ("fix", 14:09Z), renames those two arguments to `(X := …)` and
changes nothing else. Its `Build` succeeded, so CI ran the post-build step, and its comment's
Lean section now reads "**+0** new declarations, **−0** removed declarations, _No declaration
differences._" Its regex diff is the same as at `89bfe4d0767b`: 503 `+ instance …` and 503 `-
instance …` lines, one per anonymous instance whose source line changed, 10 lines for instance
lines that occur more than once, and 358 lines of counts for names such as
`comp_continuous_iff`.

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
  the author to look for. Neither later commit changes it.
* **Docstrings**: 355 declarations' and 43 modules' docstrings swap the same letters.
* **Named arguments**: 236 named arguments such as `(α := …)`, in 77 files, are rewritten to the
  new names. In 21 of the modified modules that is the whole change, and their oleans are
  byte for byte the base's. The two in `Counterexamples` were missed until the third commit,
  and broke the first two commits' build.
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
`binder-names`, 61 `universe-names` and 3 `reorder`**, and the values of 1,274 definitions
`binder-names`, whose `fun` binders repeat the renamed ones. 11,637 are `same`, and 5,950 are
internal and skipped. It took 12.9 s, 1.4 s of that grading, with a 1.92 GB peak RSS. Its rows
are byte for byte those it wrote at `89bfe4d0767b` (`oleanProbe/results/46981/reorder/`).

* **Against the prototype's dumps**, joined by name, every name whose printed type differs is
  `binder-names` (9,565) or `universe-names` (61). The 3 T4 are `reorder`: put in the head's
  order, with `α` renamed to `X` (`ba`), the base's statement is the head's up to universe
  names (`rg`), and `uord` says that the universes' order changed. `ro` gives each head
  binder's place at the base: `ContinuousAt.isTheta` swaps `E` and `F`, and in the other two
  `E` now comes before `X`, where `α` came before `E`. `oleanProbe/recall.py` finds recall of 3
  out of 3. What it counts as noise, 9,633 names whose `k`, `t`, `te` and `v` are equal in the
  recording, is the renamed binders, which are real changes here.
* **What it sees that the dump does not:**
  * 5 types whose binder names do not print, `MetricSpace : Type u → Type u` among them:
    `EMetricSpace`, `MetricSpace`, `UniformSpace`, `UniformSpace.Core` and
    `UpgradedStandardBorel`;
  * 27 rows in 23 modules that the PR does not touch. 24 are `congr_simp` lemmas and one an
    `hcongr_2`, realised there for constants whose binders were renamed. The other 2 are
    deprecated aliases in `Topology/Order/LeftRightNhds`, `nhdsGE_basis_Ico` and its dual
    `nhdsLE_basis_Ioc`, whose types are their targets' and carry the new names;
  * 2 more `congr_simp` rows realised in modified modules, which the dump does not hold.
* **Each statement's whole renaming**: `ba` lists the binders of its leading telescope whose
  names changed, which named arguments address, and `bx` counts the others, bound inside it or
  in a definition's value (`FINDINGS.md`, *Each statement's whole renaming*). 9,601 statements
  have a `ba`: the 3 reorders, and the 9,599 `binder-names` but
  `Continuous.homeoOfEquivCompactToT2.t1_counterexample`, which renames only the `∃ (α β :
  Type)` inside it. The 1,274 values have `bx` only. `oleanProbe/binders.py` writes the line
  decided on (`PLAN.md`, *Decisions*): "9,601 declarations rename their binders, so named
  arguments to them change: `α` → `X` in 8,592, `β` → `Y` in 2,587, `β` → `X` in 441, `γ` →
  `Z` in 364, and 28 other renamings."
* **The two `Y`s** show in `ba` as two binders renamed to one name: `HasOpenLowerSections.comp`
  has `[[0, "α", "X"], [1, "β", "Y"], [4, "γ", "Y"]]`, and `HasOpenLowerSectionsOn.comp` the
  same with 5 for 4. No other statement has that.
* **By kind**: 7,987 theorems, 1,342 definitions, and 90 each of inductive types, constructors
  and recursors. The 90 inductive types are the structures and classes whose parameters were
  renamed, such as `CompleteSpace`, `DiscreteTopology` and `ConnectedSpace`.

## What it says about the tool

* **Binder names are part of the API, and this PR shows it.** Its own build broke on the two
  named arguments it missed, and it rewrote 236 others. A project downstream that writes
  `(α := …)` breaks the same way. The prototype says "3 statements changed" and the tool "no
  change found". Only the checker sees the 9,599. So binder names are graded, not erased
  (`PLAN.md`, *Decisions*, 2026-12-05).
* **Grading them is not enough for a readable comment.** 9,599 items listed one by one would be
  of no use. As with the renames grouped by substitution (#46082), one line per renaming does,
  as decided: the checker records each statement's whole renaming, and `binders.py` writes the
  line from it (*The checker's result*).
* **A reorder under new names is still a reorder.** The prototype reads the 3 as T4, where
  each moves implicit binders and renames them. The checker undoes the renaming before its
  reorder test, and reads them as `reorder`, as it reads #45083's 4 (`FINDINGS.md`, *Reorders,
  renamed or not*).
* **The two `Y`s** get no grade of their own. The checker's renaming shows them only because
  both binders were renamed to `Y`; a clash with a binder whose name did not change would not
  show. A check on the head alone would see both kinds: two binders of a hand-written
  declaration that share a name. Lean's own constructions are full of these: 273 declarations
  at the base print one, `mk.inj` and `noConfusion` among them.
* **"Shape: no API change" said more than the tool compares.** The headline adds "(only names,
  modules and kinds are compared)", as decided (`PLAN.md`, *Decisions*), but the shape line
  did not, and at `89bfe4d0767b` it was the one line wrong in the way that matters. Where less
  than the whole API is compared, it now says "no change found" (*Decisions*, 2026-12-05).

## The Lean tool's result

**Shape: no change found.** "No declaration changed (only names, modules and kinds are
compared)." +0 −0, of 368,352 declarations on each side. `tool.md` is 285 bytes. The delta,
`tool.delta.json`, and the selection are byte for byte those at `89bfe4d0767b`; the
renderings differ in the shape line and the commit. `tool.changed.txt` lists the diff's 308
files, the 2 in `Counterexamples` among them; the tool reads it only to say whether an item's
file is in the diff, and there are no items.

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

On the Apple M4 with 16 GB, with about 12.5 GB of a 13 GB swap file in use during the runs:
paging, so these are not CI's times.

| step | time | what |
|---|---|---|
| the head's `cache get`, from the fork | 18 s | 4,934 archives unpacked over the base's oleans that the prototype's run had left |
| `apidiff run --base-commit` | 182 s, 2.10 GB peak RSS | the base's archive names computed for both sides in 2.6 s; 2,894 of the base's archives named otherwise than the head's, 137.0 MB, 1,273 from the cache's directory, which the prototype's run had filled, and 1,621 downloaded, in 2.0 s, unpacked in 4.2 s and hashed in 4.1 s; the 639 whose files differ kept; selection 0.4 s; the head imported in 39.2 s, 39,794 declarations read in 41.5 s; the base view imported in 35.1 s, read in 42.4 s; analysis 0.2 s |
| `oleancheck` | 12.9 s, 1.92 GB peak RSS | `Mathlib` imported in 11.1 s, the first pass 1.0 s, the 306 modules graded in 1.4 s |

At `89bfe4d0767b`, with as much swap in use, the tool's run took 93 s with a 3.70 GB peak RSS:
the same files, imported and read in half the time, so the difference is paging. The checker
takes 13 s here against the tool's 182 s, for 9,663 rows.

## The earlier commits

`b691d0200fac` was run first, the same way, and is not kept. The prototype took 549 s and
reported the same 3 statements, with 356 docstring changes and 41 module docstring changes;
9,579 declarations printed otherwise with equal hashes. The tool, at `0b046cb`, said "no API
change", in 202 s. The checker graded 9,552 statements `binder-names`, 61 `universe-names` and 3
`not-defeq`, and 1,255 values `binder-names`. The two `Y`s were there too. The second commit
swaps 939 more tokens in 19 files (`Y` → `X` 459, `Z` → `Y` 177, `W` → `Z` 105, `X` → `W` 50,
`x` → `y` 48, …), binder names only, and fixes neither the clash nor `Counterexamples`.

`89bfe4d0767b` was recorded here first, the same day, with the tool at `0b046cb` and the checker
as it was before `bbd1fc2` (`git show
08111c3:experiments/api-fingerprint/data/case-studies/46981/README.md`). Its `Mathlib` is this
head's, file for file, so the prototype's four dumps were byte for byte these, and the tool's
delta and selection were these too. Its `Build` failed in `Counterexamples`, so CI skipped the
post-build step, and its comment's Lean section said "pending". The tool's shape line said "no
API change". The checker graded the 3 reorders `not-defeq`, and kept only the first pair of
names that differed in each statement (`bn`), 18 pairs in all. Its later runs on that commit
are in `FINDINGS.md`, *Each statement's whole renaming* and *Reorders, renamed or not*; the
second wrote these rows, byte for byte.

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
and the earlier commits' runs. `89bfe4d0767b`'s files are in this repository's history, at
`08111c3`.

## Running it again

The prototype: `caseStudy.sh 46981 WORKTREE OUTDIR`, which picks `49a3b6f6bf8c`, the newest
commit whose `Build` succeeded. The tool: as in its `README.md`, *On your own branch*, built at
the head's toolchain, v4.37.0-rc2, in a checkout at the head with the head's oleans from `lake
exe cache --repo=YaelDillies/mathlib4 get`, `--base-commit
07be4bec1b92c693dec7389c15b7f94a40bb4885` and `--work WORK`. The checker, from the same
checkout: `lake --dir experiments/api-fingerprint/oleanProbe build`; the modules whose third
column in `WORK/selection.tsv` begins with `.olean,` or is `.olean`; then
`LEAN_PATH="$(lake env printenv LEAN_PATH)" oleanProbe/.lake/build/bin/oleancheck --base-dir
WORK/base/.lake/build/lib/lean --modules MODULES --out check.jsonl`.
