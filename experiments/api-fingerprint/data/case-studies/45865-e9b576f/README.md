# #45865 at `e9b576f`

The case study of [#45865](https://github.com/leanprover-community/mathlib4/pull/45865),
`chore: rename lemmas about Subtype.val using subtypeVal`, at `e9b576f00452` (2026-11-11
17:13 UTC), against its merge base `a6d033736704`. The write-up is `../45865/README.md`, which
records the PR at `97d82f1d20d5`, this commit amended.

`e9b576f` is the commit the reviewer read. It built, and was force-pushed away 48 minutes
later; the PR no longer holds it, so `caseStudy.sh` fetches it by its full hash. **Shape:
mixed (removals + deprecations + attribute changes + docstring changes).** 75 deprecations,
and 2 items for attention, both real:

* `Set.image_subtype_val_Iic_Ici`: "removed without a deprecation";
* `LipschitzWith.subtype_val`: no longer `protected`, as at the head.

The first is not a rename. The commit renamed five `image_subtype_val_I__subset` theorems and
put their eight aliases where an attribute line had been:

```lean
-- Order/Interval/Set/Image.lean:261 at the base
@[to_dual (attr := simp)]
lemma image_subtype_val_Ici_Iic {a : α} (b : Ici a) : Subtype.val '' Iic b = Icc a b :=

-- :288 at e9b576f
@[deprecated (since := "2026-11-11")]
alias image_subtype_val_Ioi_subset := image_subtypeVal_Ioi_subset

lemma image_subtype_val_Ici_Iic {a : α} (b : Ici a) : Subtype.val '' Iic b = Icc a b :=
```

So `image_subtype_val_Ici_Iic` is no longer a `simp` lemma, and its dual
`image_subtype_val_Iic_Ici`, which the attribute made, is gone. The report has both, in two
classes that do not refer to each other: the removal in the warning box, and "`Set.image_subtype_val_Ici_Iic`
— −simp" under *attributes changed*, listed and not flagged. The base's row for the removed
name has `g` true and `x` naming the other, which is enough to say it in one item.

A diff of names for this commit is +75 −1. The reviewer and the author both found the line
from that "−1" (`../45865/README.md`, *How it got here*), and `97d82f1` put it back. Had the
line been a plain `@[simp]`, no name would have gone, and only *attributes changed* would
show it.

The recording is kept as the only one where an edit deletes an attribute line.
`Test45865AtE9b576f` in `tests/api_fingerprint/test_case_studies.py` pins it.

```bash
LABEL=45865-e9b576f caseStudy.sh 45865 WORKTREE OUTDIR e9b576f00452c1a637ff86953a5367cfba99a1fb
recordCaseStudy.py OUTDIR 45865-e9b576f
```

363 s. From `data/case-studies/`, `showDecls.py 45865-e9b576f/45865-e9b576f --flagged` prints
what both sides recorded for each item.

## Files

* `45865-e9b576f.md`: the report. Nothing was posted on the PR.
* `45865-e9b576f.{base,head}.jsonl`, `45865-e9b576f.{base,head}.sem.jsonl`: the dumps, pruned
  to the rows the comparison reads (`pruneDumps.py`).
* `45865-e9b576f.report.txt`, `45865-e9b576f.json`: the comparison in full, derived from the
  dumps by `regenFixtures.sh`.
