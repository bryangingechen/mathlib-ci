# #45536 at `72bf0a4`

The case study of [#45536](https://github.com/leanprover-community/mathlib4/pull/45536),
`chore: rename nnnorm -> nnNorm`, at `72bf0a4ee871` (2026-11-03), against its merge base
`dd0b07efc4b3`. The write-up is `../45536/README.md`, which records the PR at `2b37ec62a9af`,
where nothing needs attention.

This recording has the 9 items the comparator flagged at `72bf0a4`, every one real and each
fixed since: 2 deprecated aliases made under other names, and 7 deprecated aliases that
resolve to another declaration because their intended targets are `protected`. They are the
only real-world examples of either pattern in the recorded data, so the recording is kept
for them. `Test45536At72bf0a4` in `tests/api_fingerprint/test_case_studies.py` pins what the
comparator reports for each, and `renameChains.py` counts them in `FINDINGS.md`, *Rename
chains*.

```bash
LABEL=45536-72bf0a4 caseStudy.sh 45536 WORKTREE OUTDIR 72bf0a4ee871
recordCaseStudy.py OUTDIR 45536-72bf0a4
```

From `data/case-studies/`, `showDecls.py 45536-72bf0a4/45536-72bf0a4 --flagged` prints what
both sides recorded for each item.

## Files

* `45536-72bf0a4.md`: the report as the comparator renders it now. A version of it was
  posted on the PR on 2026-11-03; the warnings have since gained why and what to write.
* `45536-72bf0a4.{base,head}.jsonl`, `45536-72bf0a4.{base,head}.sem.jsonl`: the dumps, pruned
  to the rows the comparison reads (`pruneDumps.py`). The base side's are identical to those
  in `../45536/`.
* `45536-72bf0a4.report.txt`, `45536-72bf0a4.json`: the comparison in full, derived from the
  dumps by `regenFixtures.sh`.
