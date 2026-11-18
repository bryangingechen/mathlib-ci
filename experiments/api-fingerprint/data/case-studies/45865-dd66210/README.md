# #45865 at `dd66210`

The case study of [#45865](https://github.com/leanprover-community/mathlib4/pull/45865),
`chore: rename lemmas about Subtype.val using subtypeVal`, at `dd66210c9c0b` (2026-11-10
22:53 UTC), against its merge base `a6d033736704`. The write-up is `../45865/README.md`, which
records the PR at `63b3dea6c552`, where the one item left is a `since` dated a day ahead.

`dd66210` is the first commit that built with every rename in, the evening before the author
went back to the deprecations. **Shape: mixed (removals + deprecations + alias changes +
docstring changes).** 61 deprecations, a new name already deprecated, and 7 items for
attention, every one real:

| items | cause | fixed by |
|---|---|---|
| `Set.preimage_subtype_val_Iic`, `…_Iio`, `…_Ioc`: "removed without a deprecation (its translation `Set.preimage_subtype_val_Ici` did get one)" | made by `@[to_dual]` on a renamed lemma; only the written name got an alias | `fc664bf`, an alias each |
| `AddAction.IsBlock.subtype_val_preimage`: the same, with `MulAction.…` | made by `@[to_additive]`, likewise | `fc664bf` |
| `Set.eq_preimage_subtype_val_iff`: "renamed to `Set.eq_preimage_subtypeVal_iff` with no deprecated alias left behind" | renamed by `ded22c8` "Manual search and replace", after the script's runs | `fc664bf` |
| `Dense.denseRange_val`: "renamed to `Dense.denseRange_subtypeVal` with no deprecated alias left behind; `Dense.denseRange_subtype_val`, new and already deprecated, points there: was that meant to be this name?" | the same commit wrote its alias as `Dense.denseRange_subtype_val`, a name that never existed | `fc664bf` renamed the alias |
| `LipschitzWith.subtype_val`: "no longer `protected` …; write `protected alias`" | the alias is not `protected` | `be30f53`, from the report posted on `97d82f1` |

The first six are names removed: a diff of names for this commit is +68 −6, and `fc664bf`
"Fix deprecations/add missing ones" (2026-11-11 17:07) fixed exactly those six.

The recording is kept for two things no other has:

* the first `to_dual` translations left without an alias (3), with #45536's and #45735's note
  for `to_additive`;
* an alias under a name that never existed: `Dense.denseRange_subtype_val`, the one name
  here that arrives deprecated ("alias → `Dense.denseRange_subtypeVal`"). Until 2026-11-11 it
  was not among the 40 of 62 deprecations shown, and nothing tied it to
  `Dense.denseRange_val`. Then it led the 62, as an item that is not a plain rename, and the
  rename's warning names it, as the table has it. Since 2026-11-18 it is the one item of its
  own section, "new names already deprecated", and the 61 deprecations are all renames.

`Test45865AtDd66210` in `tests/api_fingerprint/test_case_studies.py` pins these.

```bash
LABEL=45865-dd66210 caseStudy.sh 45865 WORKTREE OUTDIR dd66210c9c0b
recordCaseStudy.py OUTDIR 45865-dd66210
```

376 s. From `data/case-studies/`, `showDecls.py 45865-dd66210/45865-dd66210 --flagged` prints
what both sides recorded for each item.

## Files

* `45865-dd66210.md`: the report. Nothing was posted on the PR.
* `45865-dd66210.{base,head}.jsonl`, `45865-dd66210.{base,head}.sem.jsonl`: the dumps, pruned
  to the rows the comparison reads (`pruneDumps.py`).
* `45865-dd66210.report.txt`, `45865-dd66210.json`: the comparison in full, derived from the
  dumps by `regenFixtures.sh`.
