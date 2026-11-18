# #46064 at `4293ee9`

The case study of [#46064](https://github.com/leanprover-community/mathlib4/pull/46064),
`chore: change the definition of MemLp to use the inhomogeneous norm`, at `4293ee932f7d`
("add deprecations", 2026-11-18), against its merge base `bb3798b8ca9b`. It is the commit
before the head. The write-up is `../46064/README.md`, which records the PR at `b1a7aaf280d4`.

This recording has one item the head does not:
`MeasureTheory.Lp.mem_Lp_iff_eLpNorm_lt_top`, "removed without a deprecation; …". It is real.
CI's names diff, posted on the PR for this commit, showed it as its one `-` line, and the next
commit, "missing deprecation" (`b1a7aaf`), added the alias. Its other three items are the
head's, unchanged.

It is kept because it is where the stray alias began. The same commit had written
`MeasureTheory.mem_Lp_iff_eLpNorm_lt_top`, a deprecated alias one namespace too high, under a
name that never existed, pointing at a `MemLp` lemma. Here the flagged removal and the
listed alias are the two halves of one slip. Until 2026-11-18 nothing in the report tied them
together. Since then the pairing by last component (`../46064/README.md`, *A stray alias*)
ends the removal's warning with "…; `MeasureTheory.mem_Lp_iff_eLpNorm_lt_top`, new and
already deprecated, differs from it only in namespace: was that meant to be this name?", at
the commit where it helps the most.

`Test46064At4293ee9` in `tests/api_fingerprint/test_case_studies.py` pins this.

```bash
LABEL=46064-4293ee9 caseStudy.sh 46064 WORKTREE OUTDIR 4293ee932f7d   # about 2½ minutes
recordCaseStudy.py OUTDIR 46064-4293ee9
```

From `data/case-studies/`, `showDecls.py 46064-4293ee9/46064-4293ee9 --flagged` prints what
both sides recorded for each item.

## Files

* `46064-4293ee9.{base,head}.jsonl`, `46064-4293ee9.{base,head}.sem.jsonl`: the dumps, pruned
  to the rows the comparison reads (`pruneDumps.py`): 2.2 MB of the full 4.1 MB.
* `46064-4293ee9.report.txt`, `46064-4293ee9.md`, `46064-4293ee9.json`: the comparison,
  derived from them by `regenFixtures.sh`.
