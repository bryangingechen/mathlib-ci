# Sweep: the 8 candidate commits on `leanprover/lean4:v4.33.0-rc2`

Produced by `../../sweep.sh` on 2026-08-31, one detached mathlib4 worktree, dumping only
the modules each commit touches. `summary.tsv` is `../../summarize.py` over the reports.

`*.report.txt` is `compareApi.py` output per commit; the `.jsonl` dumps are not kept (2.7 MB,
and regenerating one takes under a minute — see `sweep.sh`). Wall time per commit ranged from
18 s (one module) to 249 s (eight modules, an 851-job incremental build).

The other 52 commits in `../candidate-commits.txt` need toolchains that were not installed;
8 more are reachable with `v4.30.0-rc2` and `v4.29.0`, which are, but the dumper has never
been compiled against either.
