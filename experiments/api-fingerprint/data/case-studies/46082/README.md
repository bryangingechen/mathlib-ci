# Case study: #46082, `refactor(GroupTheory/Perm/Support): rename Perm.support to supportFinset`

| | |
|---|---|
| PR | [#46082](https://github.com/leanprover-community/mathlib4/pull/46082), by wrenna-robson, from a fork; open |
| head | `a62133e14f93` (2026-12-03), its newest commit, a merge of master, whose `Build` succeeded |
| base | `8b31bd71d0bb` (2026-12-03), its merge base with master (#40727) |
| toolchain | v4.37.0-rc2 on both sides |
| size | 24 files: 23 modules of `Mathlib` and one of `Wanted`; +1,068 −705 lines |
| prototype | 179 s with `caseStudy.sh 46082 .worktrees/arch-master OUTDIR a62133e14f93`, on 2026-12-03, after building `semhash` for v4.37.0-rc2; 846 declarations at the base and 960 at the head, in the 23 modules; 3.0 GB peak RSS |
| Lean tool | `apidiff run --base-commit` of `api-fingerprint/tool` at `0b046cb`, mathlib-ci #107's head, built for v4.37.0-rc2 in a copy of the package; in the same worktree, the same day |

Run as #46853 was, by the prototype and by the Lean tool, which so far compares names only, at
Bryan's request (2026-12-03). No reviewer had asked for a report when it ran. Later that day
a reviewer asked, and Bryan posted the prototype's comment, `46082.md`, on the PR. The feedback
Bryan relayed: *older deprecations re-pointed* was unclear (`PLAN.md`, step 4, *Deprecations,
then renames*).

The description: "Rename `Equiv.Perm.support` to `Equiv.Perm.supportFinset`, along with 113
related declarations. Each rename keeps a deprecated alias. Lemmas about the `Set`
`{x | f x ≠ x}` (`set_support_*`) keep their names for now." It frees the name for a
`Set`-valued `support` without `Fintype` or `DecidableEq`, which #46126 adds. CI's comment says
+115 −1 (Lean) and lists the 116 names, with nothing to say that 114 of the new ones are
renames.

## What the PR does

* **114 renames, each with `@[deprecated (since := "2026-11-16")] alias`**, in 12 modules:
  39 in `Support/Finset/Basic`, 18 in `Cycle/Factors`, 12 each in `Cycle/Basic` and
  `Support/Finset/Card`, 8 in `Cycle/Type`, 7 in `Finite`, 5 in `Centralizer`, 4 in
  `Cycle/Concrete`, 3 in `List`, and 2 each in `ConjAct`, `Fin` and `Support/NoncommProd`.
  100 put `supportFinset` for `support` in the name, or `SupportFinset` for `Support`, and
  change nothing else in it. The other 14:
  * 8 now say `subset` where they said `le` or `ge`, as their statements now write `⊆` for
    `≤`: `support_mul_le` → `supportFinset_mul_subset`, `support_le_prod_of_mem` →
    `supportFinset_subset_prod_of_mem`, `support_swap_mul_ge_support_sdiff` →
    `supportFinset_sdiff_subset_supportFinset_swap_mul`, and 5 more;
  * `mem_support` → `mem_supportFinset_iff` and `notMem_support` → `notMem_supportFinset_iff`;
  * `subtypePerm_of_support_le` → `subtypePermOfSupportFinsetLE`, a definition, now in
    lower camel case;
  * `ofSubtype_eq_iff` → `ofSubtype_subtypePerm_eq_iff_supportFinset_subset`,
    `Disjoint.mono` → `Disjoint.mono_supportFinset`, and `coe_support_eq_set_support` →
    `coe_supportFinset_eq_support`, whose right side is the `Set` the next PR will call
    `support`.
* **4 private `_aux` lemmas** in `Cycle/Factors` are renamed the same way, without aliases.
  Private names are in no dump, rightly.
* **Two older aliases are re-pointed**, `support_swap_mul_ge_support_diff` and
  `support_toConjAct_eq_smul_support`, to the new names, past the old names this PR deprecates.
* **Docstrings**: 3 declarations' and 4 modules' say `supportFinset` where they said `support`.
* **Uses** in the other modules: 4 modules change only proofs (`Cycle/PossibleTypes`,
  `Alternating/KleinFour`, `Alternating/MaximalSubgroups`, `Matrix/SemiringInverse`), and the
  others statements and proofs too.

## The prototype's result

**Shape: mixed (deprecations + docstring changes).** 114 deprecations; 2 older deprecations
re-pointed; 3 docstring changes; 4 module docstring changes. Nothing needs attention. All 123
items are real.

**Each of the 114 is a plain rename**, "alias → `X` (new name)", which is what the deprecation
checks (`DESIGN.md`, *Deprecation checks*) say when every one of them passes:
* each old name states what it stated, up to the rename: 113 are T1s, same up to renamed
  dependencies, and `support` itself, whose statement mentions nothing renamed, is T1;
* none was `protected`;
* the 16 `simp` attributes, the one `defeq` and the 14 docstrings of the old names are on the
  new names, and none is on an alias;
* every `since` is 2026-11-16, the day the PR was opened.

**The ten `≤` → `⊆` are the same term.** Ten of the renames (the 8 above, `Disjoint.mono`'s
hypotheses and one side of `ofSubtype_eq_iff`'s conjunction) wrote `≤` between `Finset`s at
the base and write `⊆` at the head. On `Finset`, today's Mathlib elaborates `⊆` to `LE.le` and
`∪` to `max`: `#check @Equiv.Perm.supportFinset_mul_subset` with `pp.explicit` at the head
prints `@LE.le (Finset α) …` and `@max (Finset α) (@Finset.instMax α inst) …`, and `s ≤ t`
gives the same term. Mathlib prints that `LE.le` as `⊆`, so both sides' dumps print `⊆`, and
`semhash`'s statement hash is the same on both sides. The renames of `_le` to `_subset` are
names only, as the report says. Three keep `_le` and `≤` in their source
(`supportFinset_cycleOf_le`, `mem_cycleFactorsFinset_supportFinset_le` and
`supportFinset_zpowers_of_mem_cycleFactorsFinset_le`), so every name matches its source. Which
notation to write is the review's question, and no comparison of terms can answer it.

**57 declarations kept their names and mention the renamed constants** (T1s), not listed,
rightly. On the unpruned head dump, in every name of the 23 modules that says `support` not
followed by `Finset` and that the PR did not deprecate, `support` is the `Set`
`{x | f x ≠ x}`, as the description says (`set_support_*`, the primed `List` lemmas,
`mem_toCycle_iff_support`, `coe_supportFinset_eq_support`). The two re-pointed older aliases
are the exceptions.

**Not counted as changes:** `simp`'s congruence lemma for `IsCycle.zpowersEquivSupport`, now
made for `…SupportFinset` and counted with that new name.

**One thing neither report sees:** `IsCycle.commute_iff`'s docstring, one of the 3 the PR
rewords, still begins "Unlike `support_congr`" (`Cycle/Basic.lean:490` at the head), a name the
PR deprecates: `Equiv.Perm.support_congr` and `IsCycle.support_congr` are both deprecated
aliases now. It
is the only name in backticks in `Mathlib/GroupTheory/` at the head that the PR deprecates
(a scan by hand, of the 114 old names' last components, outside the aliases' lines). The docs
feature could flag it (`PLAN.md`, *Backlog*, *Docs*).

**Steps 2a and 2b** report the same 123 items, and flag nothing.

The comment, `46082.md`, 15.4 KB, lists 40 of the 114 under 5 modules, then "…and 1 more" and
"…and 73 more in 7 other modules". The 73 hold `Support/Finset/Basic`'s 39, among them
`Equiv.Perm.support` → `supportFinset`, the rename in the title. As on #46853, the cap hides
the title's module. Here 100 of the 114 make the one substitution, so a line for them and a
line each for the other 14 would show every rename in 15 lines.

## What it says about the tool

* **The deprecation checks are what a rename PR needs, and here they all pass.** The report's
  message is that 114 names were renamed, each with an alias that states what it stated, with
  nothing lost. CI's diff lists 116 names and counts +115 −1.
* **The Lean tool says "114 new declarations; nothing existing changed"**, with "(only names,
  modules and kinds are compared)". That is true of what it compares, and it says what it does
  not, but a reviewer reads "nothing existing changed" beside 114 deprecations. The
  deprecations feature (`PLAN.md`, step 4), the first of the features to port, is what makes
  them renames. Until then the tool says less about a rename PR than step 2a, which reads
  `deprecated` from the dump.
* **The cap hides the title's module**, as on #46853.

## The Lean tool's result

**Shape: additions.** 114 new declarations, the 114 new names; "nothing existing changed (only
names, modules and kinds are compared)". +115 −1, as in CI's comment. Both `congr_simp` lemmas
are noise, "auxiliary declarations realised on demand", where the prototype counts the new one
with its new name: the names feature pairs no renames, which is the deprecations feature's
job. Each of the 114 links goes to the head's line that names the declaration (all checked).
`tool.md` is 9.5 KB, and caps the list as the prototype's comment does.

* **With `--all-modules`**, comparing all 368,134 and 368,248 declarations, it writes the same
  bytes.
* **Against the Python:** the core's Python (`python3 -m apidiff compare` on
  `api-fingerprint/core` at `608d6f1`), reading full dumps of both sides by the core dumper,
  built for v4.37.0-rc2, writes the same delta, byte for byte. This is `leanEngineCheck.py`'s
  check, done by hand on a new pair, as on #46828.
* **Its counts are one fewer than the prototype's on each side,** 845 and 959 in the 23
  modules, against 846 and 960. `MulAut.conjNormal.congr_simp` is realised in two modules that
  do not import each other, `Alternating/KleinFour` and `GroupExtension/Defs`. The tool imports
  all of `Mathlib`, where it is found in `GroupExtension/Defs`; the prototype's dumper imports
  only the touched modules, where it is found in `KleinFour`. It is the same on both sides, so
  the delta does not change. Checked with a script listing each module's declarations under
  both imports (not kept).

### The selection

23 of the base's 8,745 modules, the 23 modified, and none downstream:

* **17 differ in all three files.**
* **2 in `.olean.server` and `.olean.private`:** `Support/Basic`, whose module docstring changed,
  and `Alternating/Centralizer`, which changed a comment and 5 proofs.
* **4 in `.olean.private` alone:** the 4 modules whose diffs change only proofs.

So no term in any other module names a renamed constant, unlike #46853, where 126 modules
downstream differed in their proofs alone.

### Cost, on the laptop

On the Apple M4 with 16 GB, with 9.5 GB of a 10 GB swap file in use before the runs, and
13.5 GB of 14 GB during `--all-modules`: paging, so these are not CI's times.

| step | time | what |
|---|---|---|
| the head's `cache get`, from the fork | 36 s | 1,931 archives downloaded; the prototype's run had fetched the touched modules' and their imports' |
| `apidiff run --base-commit` | 117 s, 2.85 GB peak RSS | the base's archive names computed for both sides in 2.8 s; 2,175 of the base's archives named otherwise than the head's, 119.2 MB, 244 from Cache's directory and 1,931 downloaded in 7.5 s, unpacked in 2.6 s and hashed in 3.8 s; selection 0.4 s; the head imported in 27.3 s, 959 declarations read in 37.0 s; the base view imported in 23.6 s, 845 read in 2.0 s; analysis 0.01 s |
| `apidiff run --all-modules` | 181 s, 1.77 GB peak RSS | with the index the first run made; imports 44.6 s and 26.9 s; every declaration read in 75.5 s and 18.2 s; analysis 1.35 s |
| the core dumper, for the check | 91 s and 149 s | the head and the base; not part of the tool |

The base without an index cost 17 s here, against 37 s for the base's `cache get` on #46853.
The head's read is again the slow part, as on #46828 and #46853, while the laptop paged.

## Files

* `46082.{base,head}.jsonl` and `.sem.jsonl`: the prototype's dumps, pruned to the rows the
  comparison reads (`pruneDumps.py`); `46082.report.txt`, `46082.md` and `46082.json`: the
  comparison, derived from them by `regenFixtures.sh`.
* `tool.delta.json`: the delta `apidiff run` wrote; `--all-modules` wrote the same bytes.
* `tool.md` and `tool.txt`: its renderings.
* `tool.selection.tsv`: `WORK/selection.tsv`.
* `tool.changed.txt`: the diff's files, which `--base-commit` read from git.

Not kept: the base's index (951 KB), which `--base-commit` makes again, and the two core dumps
(40 MB each).

## Running it again

The prototype: `caseStudy.sh 46082 WORKTREE OUTDIR a62133e14f93`. The tool: as in its
`README.md`, *On your own branch*, in a checkout at the head with the head's oleans from
`lake exe cache --repo=wrenna-robson/mathlib4 get`, and
`--base-commit 8b31bd71d0bb7ae0a543b99698089f6df0023f8e`. The Markdown:
`apidiff-render delta.json --format markdown --repo leanprover-community/mathlib4 --pr 46082
--sha a62133e14f93603bdd4df45538dfc06541468739 --base-sha
8b31bd71d0bb7ae0a543b99698089f6df0023f8e`.
