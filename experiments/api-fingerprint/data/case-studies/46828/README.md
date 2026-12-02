# Case study: #46828, `chore: delete deprecated declarations to May 2026`

| | |
|---|---|
| PR | [#46828](https://github.com/leanprover-community/mathlib4/pull/46828), by Parcly-Taxel, from a fork; open |
| head | `362a38243d37` (2026-12-01), the PR's newest commit, whose `Build` succeeded |
| base | `53925dda8137` (2026-12-01), its merge base with master (#46825) |
| toolchain | v4.37.0-rc1 on both sides |
| size | 156 modules modified, none added or deleted; +1 −1,553 lines |
| prototype | 223 s with `caseStudy.sh 46828 .worktrees/arch-master OUTDIR 362a38243d37`, on 2026-12-01, `semhash` built for v4.37.0-rc1 on first use; 16,322 declarations on the base, 15,803 at the head, in the 156 modules |
| Lean tool | `apidiff run` of `api-fingerprint/tool` at `af04b6e`, in the same worktree, the same day; 368,057 declarations on the base, 367,538 at the head |

Run twice: by the prototype, recorded as every case study is, and by the Lean tool
(`OLEAN_PLAN.md`, *Building, for (d)*, step 2), its first case study. The tool so far has names
only: what is gone, new, moved or of another kind. A reviewer had asked on the PR for the
prototype's report.

The PR deletes declarations deprecated up to May 2026. Its last commit, "exceptional case",
deletes `AffineEquiv.toHomeomorphOfFiniteDimensional`, deprecated by an `attribute [deprecated
…]` line, with its two `@[simp]` lemmas, which were not deprecated. The description says so.

## The prototype's result

**Shape: mixed (removals + statement changes + deprecation removal + docstring changes).** 8
removals without deprecation, all 8 flagged; 2 definition bodies changed; 510 deprecated
declarations removed; 4 module docstring changes. The 8 are real, and the 2 bodies are noise.

**510 of the 518 removals were deprecated, every one dated May 2026.** The 8 that were not:

* `AffineEquiv.coe_toHomeomorphOfFiniteDimensional` and `…_symm`: the two `@[simp]` lemmas the
  description names.
* **6 lemmas that `@[simps!]` made**, which the description does not mention:
  `Equiv.finsuppUnique_apply`, `…_symm_apply_apply` and `…_symm_apply_support_val`
  (`Mathlib/Data/Finsupp/Single.lean`, line 256), and the same three of `AddEquiv.finsuppUnique`
  (`Mathlib/Algebra/Group/Finsupp.lean`, line 100). Both definitions are declared `@[simps!,
  deprecated … (since := "2026-05-06")]`. The lemmas `simps` made from them do not carry
  `deprecated`, so they were never deprecated themselves. `AddEquiv.finsuppUnique_symm`, a
  deprecated alias written by hand, was.

`deprecated.lean`, here, found the same independently. It listed the base's 7,774 deprecated
constants from its environment, and the tool's 518 removals were checked against that list,
before the prototype was run.

**The 2 definition bodies changed are noise: a line number.** `Mathlib.Tactic.Ring.proveLE` and
`proveLT`, in `Mathlib/Tactic/Ring/Compare.lean`, are untouched. The PR deletes 4 lines above them,
three deprecated aliases and a blank line. Each body has `unreachable!`, which is `panic!`, and
its message holds the source line. The literals in the two bodies, read from each side's
environment, differ only there: 215 → 211 in `proveLE`, 243 → 239 in `proveLT`. With those
numbers zeroed, each body hashes the same on both sides. So `v`, and `semhash`'s `pi`, moved
while `t` and `st` held. A body with a `panic!` below a line added or deleted in its file would
be listed the same way. The recordings had not met this before.

**The 4 module docstrings changed are real:** the PR deletes the `/-! … -/` headers of the blocks
it deletes, in `Algebra.Group.Action.End`, `Algebra.Group.End`, `Computability.Encoding` and
`LinearAlgebra.Projection`.

**The one auxiliary declaration** is `PMF.bernoulli.congr_simp`, the congruence lemma `simp`
realised on demand for `PMF.bernoulli`. The PR deletes `PMF.bernoulli`.

**Steps 2a and 2b** flag the same 8 and list the 510, the 4 docstrings and the auxiliary
declaration, without the 2 bodies, since neither compares `v`.

The comment, `46828.md`, 15.5 KB, has the 8 in its warning box, and lists 43 of the 510 by
module before "…and 467 more in 151 other modules".

## The Lean tool's result

**Shape: removals.** 507 removals or renames, nothing new, and the same auxiliary declaration,
not counted. The 507 are 518 declarations: 11 are folded under the removed name they belong to
(`Computability.FinEncoding` +3, `Ordinal.IsAcc` +5, `Ordinal.IsClosedBelow` +3). They are the
prototype's 518 exactly. The headline, +0 −519, is the count in CI's own Lean diff on the same
commits.

* **Whether each was deprecated, it cannot say:** deprecations are a later feature (step 4),
  so it neither flags the 8 nor tells the 510 apart. Its heading is "removed or renamed", not
  "… without deprecation", for that reason.
* **The 2 bodies do not show,** since names reads no bodies. Statements, the feature that will,
  compares the two sides' terms, so it will see the same line numbers unless it allows for them.
* **Every removal is in a modified module,** and each of the 156 modified modules has one. The
  links point at the deleted lines (checked on four, in two files).
* **Against the Python:** the core's Python (`python3 -m apidiff compare` on
  `api-fingerprint/core`), reading full dumps of both sides by the core dumper, writes the same
  delta, byte for byte, as `apidiff run` does on the 161 selected modules and with
  `--all-modules`. This is `leanEngineCheck.py`'s check, done by hand on a new pair.
* **Against CI's comment:** the same counts, +0 −519. The 200 names it shows are all in the delta.

`tool.md` is `apidiff-render`'s Markdown, 8.2 KB. It links the first 43 removals, by module,
then says "…and 464 more in 151 other modules". `tool.txt` is the text, with every name.

### The selection

161 of the base's 8,737 modules, all three olean files differing in each: the 156 modified, and 5
that no line of the PR touches. Their declarations are the same on both sides at names' fields:
`Mathlib.Algebra.MonoidAlgebra.MapDomain`, `Mathlib.Data.Set.Insert`,
`Mathlib.GroupTheory.ArchimedeanDensely`, `Mathlib.Order.Filter.FilterProduct` and
`Mathlib.RingTheory.HahnSeries.Addition`. Why their olean files differ was not looked into.

### Cost, on the laptop

On an Apple M4 with 16 GB, with 3.9 GB of a 5 GB swap file in use before the run and 6.7 GB of
8 GB after it. The laptop was paging, so these are not CI's times.

| step | time | what |
|---|---|---|
| the base's `cache get` | 44 s | 9,159 archives; a stand-in, since master publishes no index yet (step 1) |
| `apidiff index` | 7 s | 8,737 modules, 928 KB |
| the head's `cache get`, from the fork | 67 s | 8,083 archives: nearly every module's archive name changes |
| `apidiff run` | 68 s, 5.52 GB peak RSS | selection 0.59 s; 161 archives, 14.4 MB, unpacked in 0.25 s and checked in 0.06 s; the head imported in 33.8 s, 16,249 declarations read in 48.5 s; the base view imported in 29.9 s, 16,768 read in 3.0 s; analysis 0.04 s |
| `apidiff run --all-modules` | 122 s, 2.26 GB peak RSS | imports 17.5 s and 20.0 s; every declaration read in 21.4 s and 3.2 s; analysis 0.63 s |
| the core dumper, for the check | 111 s and 151 s | not part of the tool |

* **The head's read is the slow part here,** 48.5 s against about half a second in step 2's
  table. *The engine, names and the delta* saw such reads with paging, and the laptop was
  paging. The lower peak RSS of the second run is its pages swapped out.
* **The tool needed 14.4 MB of the base,** against the 9,159 archives fetched for its index.

## Files

* `46828.{base,head}.jsonl` and `.sem.jsonl`: the prototype's dumps, pruned; `46828.report.txt`,
  `46828.md` and `46828.json`: the comparison, derived from them by `regenFixtures.sh`.
* `tool.delta.json`: the delta `apidiff run` wrote; `--all-modules` wrote the same bytes.
* `tool.md` and `tool.txt`: its renderings.
* `tool.selection.tsv`: `WORK/selection.tsv`.
* `tool.changed.txt`: the diff's files, `git diff --no-renames --name-only BASE HEAD`, given as
  `--changed`.
* `deprecated.lean`: lists an environment's deprecated constants, with module, target and date.

Not kept: the base's index (928 KB) and deprecated list, the two core dumps (38 MB each), and
the script that read the bodies' literals. The commands below make the first three again.

## Running the tool again

In a mathlib4 worktree on the toolchain, with `MATHLIB_CACHE_DIR` set to a scratch directory and
`TOOL` the package's directory (`scripts/pr_summary/apidiff` on `api-fingerprint/tool`):

```bash
git checkout --detach 53925dda8137516c458cbd1b2020fafa18f12e50
lake exe cache get
lake exe cache lookup 'Mathlib.+' >base.lookup 2>/dev/null
lake --dir "$TOOL" build apidiff apidiff-render
lake env "$TOOL/.lake/build/bin/apidiff" index base.lookup --out base.idx
lake env lean --run deprecated.lean base.deprecated.tsv        # the deprecations, by hand

git checkout --detach 362a38243d379637f2889805688eb13ace5d3a72
lake exe cache --repo=Parcly-Taxel/mathlib4 get
lake env "$TOOL/.lake/build/bin/apidiff" run --base-index base.idx \
  --base-commit 53925dda8137516c458cbd1b2020fafa18f12e50 --out delta.json
"$TOOL/.lake/build/bin/apidiff-render" delta.json --format markdown \
  --repo leanprover-community/mathlib4 --pr 46828 \
  --sha 362a38243d379637f2889805688eb13ace5d3a72 \
  --base-sha 53925dda8137516c458cbd1b2020fafa18f12e50
```

The run here gave `--changed` the file above rather than `--base-commit`, which reads the same
list from git.
