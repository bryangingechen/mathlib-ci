# Case study: #45788, `chore: rename nndist to nnDist`

| | |
|---|---|
| PR | [#45788](https://github.com/leanprover-community/mathlib4/pull/45788), by JovanGerb, from a fork; open when recorded on 2026-11-20, with no labels and one review, a comment. On 2026-11-12 a reviewer asked the user on the PR to run "your better deprecation script" on it, `fix-add-deprecations` (`STATUS.md` item 3); not answered there |
| head | `8c0fc72502a3` (2026-11-19), the newest commit whose Build succeeded, which is also the PR's last: a merge of master |
| base | `9a4f164603e4` (2026-11-19), its merge base with master, the reference commit of CI's comment, and #46167's base too |
| toolchain | v4.36.0 on both sides |
| size | 64 modules modified under `Mathlib/`, none added or deleted; +830 −478 lines there, in 138 hunks. And one line in `MathlibTest/Tactic/Basify.lean` |
| run | 242 s with `caseStudy.sh 45788 WORKTREE OUTDIR`, on 2026-11-20, with `semhash`; every olean from the fork's cache, none compiled. 5,755 declarations at the base and 5,929 at the head |

The PR renames `nndist` to `nnDist`, following the convention for names that start with
several capitals (`NNDist`). It is its author's third such rename, after `nnnorm` (#45536) and
`enorm` (#45735). The description gives its five commits:

1. replace `nndist` by `nnDist` everywhere except in existing deprecations;
2. add deprecations for all declarations;
3. `edist_nnDist` → `eDist_nnDist`, "to avoid a future deprecation";
4. deprecate `NNDist.nndist` itself, the class's field;
5. deprecate the lemmas made by `alias ⟨_, _⟩ := _`.

A sixth, `8c0fc72`, merges master.

## Result

**Shape: mixed (deprecations + docstring changes).** 174 deprecations; 3 docstring changes; 3
module docstring changes. **1 item needs attention, and it is real:**
`UniformContinuous.nndist` is no longer `protected` (*The one item*).

* **Every deprecation is right but that one.** All 174 aliases point at the new name and state
  what the old name did. 173 do so up to renamed dependencies (T1s). The 174th is
  `NNDist.nndist`, the field, which states it exactly (T1), since its type mentions no renamed
  constant. All are dated 2026-11-07, the day of commit 2. The 12 that `to_additive` makes
  carry the same additive names as at the base.
* **4 of the 5 old names that were `protected` still are.**
* **The 6 docstrings are the rename in prose**, as in `nndist I.lower I.upper` →
  `nnDist I.lower I.upper` in `BoxIntegral.Box.distortion`'s.
* **No deprecation chain.** The 451 older deprecated names in the 64 modules have the same
  targets on both sides. None points at a name this PR deprecates, as the description's "except
  in existing deprecations" intends.
* **The line the warning gave when recorded does not compile where the alias is.** Since
  2026-11-20 it says where the word goes (*The one item*).

`renameChains.py` finds one pattern, "alias → new name stating the old statement", for all 174
names. CI's Lean declarations diff for the same commit says "**+174** new declarations, **−0**
removed declarations", as this does, and lists the 174 names. Its regex diff lists
`NNDist.nndist` as new, from the alias's line.

## The one item

At the base, `Topology/MetricSpace/Pseudo/Constructions.lean:250` is
`protected lemma UniformContinuous.nndist`. At the head, `:272` is the same lemma as
`UniformContinuous.nnDist`, still `protected`, and `:276` is

```lean
@[deprecated (since := "2026-11-07")] alias UniformContinuous.nndist := UniformContinuous.nnDist
```

without `protected`. Its two neighbours, `Continuous.nndist` (`:288`) and
`Filter.Tendsto.nndist` (`:295`), were `protected` lemmas too, and are written
`protected alias`. So are `IsometryClass.nndist_eq` and `IsometryEquiv.nndist_eq`, inside
their namespaces. The rule is that a deprecated alias is as `protected` as its old name. Review
of #45536 asked for `protected` back on nine such aliases, and a reviewer of #45735 asked for
the check, which the comparator makes since 2026-11-06.

**The line the warning said to write does not compile there.** When recorded, the warning
said to write `protected alias nndist := UniformContinuous.nnDist`, the line as #45865's
reviewer wrote it, inside the namespace. Line 276 is in no namespace (`namespace ULift` and
`section Prod` close before it), and the alias is written under its full name. Pasted there,
the line is an error: "protected declarations must be in a namespace" (`aliasRoot.lean`, with
Batteries alone, on v4.36.0). What compiles there is what the PR writes for the two
neighbours:

```lean
@[deprecated (since := "2026-11-07")] protected alias UniformContinuous.nndist :=
  UniformContinuous.nnDist
```

With it, `open UniformContinuous` no longer brings `nndist` into scope (`aliasRoot.lean`
again). Inside `namespace UniformContinuous` this line would declare
`UniformContinuous.UniformContinuous.nndist`, so neither line is right in both places. The
dumps cannot tell which applies: `l` is a line and `src` a hash of the file.

**Decided by the user on 2026-11-20, and made:** the warning says where the word goes, which
is right in both places:

> no longer `protected`, so `open UniformContinuous` now brings `nndist` into scope; write
> `protected` before `alias`

It replaces the whole line, which the user chose on 2026-11-15 (`STATUS.md`). #101's
comparator still writes the line.

## The field, and the `export` no dump sees

`nndist`, the field of the class `NNDist`, becomes `nnDist`, and `NNDist.nndist` a deprecated
alias of it (`Topology/MetricSpace/Pseudo/Defs.lean:276` to `:283`):

```lean
class NNDist (α : Type*) where
  /-- Nonnegative distance between two points -/
  nnDist : α → α → ℝ≥0

export NNDist (nnDist)

@[deprecated (since := "2026-11-07")] alias NNDist.nndist := NNDist.nnDist
export NNDist (nndist)
```

The report lists it as one more deprecation, as #45536 did `NNNorm.nnnorm` and #45735
`ENorm.enorm`. It is a `def` on both sides, a projection at the base and an alias at the
head, with the same type.

What the library writes, though, is `nndist x y`, and the root `nndist` is not a declaration.
`export` adds an alias to `aliasExtension`, which the dumper does not read. At the head,
`exportProbe.lean` finds root `nndist` → `NNDist.nndist`, deprecated, so a use still
elaborates, with a warning, and root `nnDist` → `NNDist.nnDist` (`45788.head.exports.tsv`).
The base's source has only `export NNDist (nndist)`, to the field. So the PR is right.
A PR that dropped `export NNDist (nndist)` would break every bare `nndist`, with no
deprecation, and no row would differ.

On all of `Mathlib` at master `5f78f9ce46f` (v4.37.0-rc1) there are 384 such aliases, from
135 modules, 245 of them root names. Among them are `algebraMap`, `mul_smul`, `smul_comm`,
`gcd` and `lcm` (`master-5f78f9c.exports.tsv`). 3 point at a deprecated constant: `nnnorm`
and `enorm`, kept this way by #45536 and #45735, and `specializes_symmetric`. **Proposed, not
decided:** a row for each `export` alias, so that one removed or re-pointed is reported. It
is a dumper change at the names' fields. Not measured: how often a PR changes an `export`.

## Rightly not listed

41 declarations whose type hash moved and whose `semhash` statement did not. None is listed
for its statement, and none should be. `Dilation.mkOfNNDistEq` is listed, for its docstring
alone, one of the 3:

* **15 that mention `nndist` and keep their names**, such as `dist_le_coe`,
  `Dilation.mkOfNNDistEq` and `lipschitzWith_lineMap`.
* **13 theorems #45536 already named with `nnDist`**, such as `nnDist_eq_nnNorm` and
  `BoundedContinuousFunction.nnDist_le_two_nnNorm`, **and the 13 aliases it deprecated for
  them**, such as `nndist_eq_nnnorm`, whose targets this PR leaves alone.

At step 2b, without `semhash`, they are not listed either. There a statement whose type hash
moved is reported only where `te`, the hash with universes erased, held: only its universes
changed. For all 41, `te` moved too.

## For a reviewer, not for a check

Two of the new names will need deprecating again when the rest of the convention lands. Commit
3 renamed `edist_nndist` to `eDist_nnDist` to avoid that. Its mirror `nndist_edist` became
`nnDist_edist`. `Submodule.nndist_starProjection_eq_infNndist` became `…_nnDist_…_infNndist`,
after `Metric.infNndist`, which no PR has renamed yet. But its neighbour from #45536 is
`Submodule.nnNorm_starProjection_eq_infNNDist`. A review comment of 2026-11-08 raised `eDist`
against `edist`, and the author answered that the `eDist` rename is for a future PR.

## At steps 2a and 2b, and the shipped comparator

Both list what the full comparison lists: 174 deprecations, the 6 docstrings, and the item,
since the `protected` check reads only `p`. At 2a no deprecation has a tier. At 2b
`NNDist.nndist` is T1 and the other 173 have none, since only `semhash` sees through a rename.
`shippedCheck.py` finds that #101's comparator classifies the recording as the prototype does
at 2a, item included; its warning still writes the line (*The one item*).
`enginePortCheck.py` and `renderPortCheck.py` find the same of the rework's engine and
rendering at names' fields, where the 174 are additions. So step 2a, the first step to ship,
would have put the item in the comment.

## What it says about the tool

* **One item on the first recording, and it is real.** #45536's first recording had 24 items
  and #45735's had 35. The fix is one word.
* **The `protected` warning's line was wrong where the alias is written in full at the
  root.** It found the right problem, and its fix would not compile. The dumps cannot tell
  where the alias is written, so since 2026-11-20 the warning says "write `protected` before
  `alias`" and writes no line.
* **`export` aliases are not dumped.** This PR keeps the old root name working through one,
  and is right to. Had it dropped the `export`, no row would differ. Mathlib has 384.
* **`semhash` keeps 41 restatements out of the report.** At 2b they stay out because 2b
  reports only a change of universes.
* **CI's diff of names and this one agree on the count**, +174 −0. This one also says that
  every new name is a deprecation's target, and finds the one alias that is not as
  `protected` as its old name. A diff of names cannot see that, since the name is on both sides.

## Files

* `45788.{base,head}.jsonl`, `45788.{base,head}.sem.jsonl`: the dumps, pruned to the rows the
  comparison reads (`pruneDumps.py`): 286 rows at the base and 460 at the head, 99 KB and
  189 KB of the full 2.7 MB and 2.8 MB.
* `45788.report.txt`, `45788.md`, `45788.json`: the comparison, derived from them by
  `regenFixtures.sh`.
* `exportProbe.lean`: every `export` alias that a `Mathlib` module among the imports adds.
  `45788.head.exports.tsv`: it on `Mathlib.Topology.MetricSpace.Pseudo.Defs` at the head.
  `master-5f78f9c.exports.tsv`: it on `Mathlib` at master `5f78f9ce46f`.
* `aliasRoot.lean`: the line the warning wrote when recorded, and the full form, at the root,
  with Batteries alone.

The probes were run by hand, the first in `.worktrees/api-probe` at the head after the run, the
second in `.worktrees/arch-master` (37 s), and `aliasRoot.lean` in `.worktrees/api-probe`:

```bash
lake env lean --run data/case-studies/45788/exportProbe.lean MOD… > OUT.exports.tsv
lake env lean data/case-studies/45788/aliasRoot.lean
```
