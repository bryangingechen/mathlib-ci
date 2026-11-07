# #45735 at `9b01678`

The case study of [#45735](https://github.com/leanprover-community/mathlib4/pull/45735),
`chore: rename enorm to eNorm`, at `9b01678adc54` (2026-11-06), against its merge base
`9c8f67d65b5d`, before any review. The write-up is `../45735/README.md`, which records the PR at
`8624772259d2`, where nothing is left.

This recording has the 35 items the comparator flags at `9b01678`, every one real: 28 of them
fixed by `d5a0234`, and the other 7 by `8624772`. They are the only real-world examples in the
recorded data of what `add_deprecations.sh` does with a name that ends its line and with
renamed declarations on consecutive lines, of a deprecated alias renamed by the
find-and-replace, and of class fields copied from a second parent and never deprecated. So the
recording is kept for them.
`Test45735At9b01678` in `tests/api_fingerprint/test_case_studies.py` pins what the comparator
reports for each, and `renameChains.py` counts them in `FINDINGS.md`, *Rename chains*.

```bash
LABEL=45735-9b01678 caseStudy.sh 45735 WORKTREE OUTDIR 9b01678adc54   # about 3½ minutes
recordCaseStudy.py OUTDIR 45735-9b01678
```

From `data/case-studies/`, `showDecls.py 45735-9b01678/45735-9b01678 --flagged` prints what
both sides recorded for each item.

## Files

* `45735-9b01678.md`: the report as the comparator renders it now. A version of it was posted
  on the PR on 2026-11-06, and edited to this one's 35 items the same day.
* `45735-9b01678.{base,head}.jsonl`, `45735-9b01678.{base,head}.sem.jsonl`: the dumps, pruned
  to the rows the comparison reads (`pruneDumps.py`): 1.1 MB of the full 13.5 MB. They were
  recorded as `45735` and renamed when `d5a0234` took that label.
* `45735-9b01678.report.txt`, `45735-9b01678.json`: the comparison in full, derived from the
  dumps by `regenFixtures.sh`.
