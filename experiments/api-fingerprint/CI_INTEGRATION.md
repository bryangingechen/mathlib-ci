# API fingerprints in CI: what ships, and how to work on it

**Status:** proposal, 2026-10-29; revised 2026-10-31. It answers two questions from review:
if this goes into mathlib's CI, what does the code look like, and is the split into shell,
Python and Lean necessary? It also proposes an order of work (*Rollout*) and covers how to get
the Lean files working in an editor, since none of them sits in a Lake project.

The revision corrects where the dump runs (the `post_steps` job, not the build job; checked
against mathlib4 `70078b363d0`) and folds in `apiFingerprint.lean --entries`, which reads
attributes without `loadExts := true` (README, *Attributes without `loadExts`*).

## Short answer

* **Lean / Python: keep it.** The two halves run in different CI jobs, with different
  toolchains and different trust. It is the split `dumpReasonableDecls.lean` /
  `declsDiff.py` already has.
* **Shell: drop it.** `runPR.sh` and `sweep.sh` replay historical commits on a laptop. In CI
  the existing workflows already check out, build and dump each side, so the YAML replaces
  them.
* **Most of this directory does not ship.** The `--entries` half of one Lean file merges into
  an existing one and two Python files move; the rest is experiment tooling, data and
  write-ups.
* **Only `--pp` needs the full import.** Every other field, attributes and translation
  provenance included, comes out of the same `loadExts := false` import the dump uses today.
* **The Lean files have no project on purpose**, like `dumpReasonableDecls.lean`: they
  compile against whichever mathlib checkout runs them. To edit them, open them from inside
  one (*Editing the Lean files*).

## The pipeline it plugs into

Two mathlib4 jobs, both already running on every PR (as of mathlib4 `70078b363d0`,
2026-10-30):

1. **The dump job**: `post_steps` ("Post-Build Step") in `build_template.yml`, not the
   build job. It runs after `build` and `upload_cache`, on a GitHub-hosted `ubuntu-latest`
   runner with `timeout-minutes: 30` and `contents: read`. It checks out the PR, fetches the
   oleans the build just uploaded (`lake exe cache get`), and starts the step *dump
   declarations and transitive-import counts* in the background (`background: true`, since
   the dump is single-threaded) while the job's other checks run:

   ```bash
   lake env lean --run "${CI_SCRIPTS_DIR}/pr_summary/dumpReasonableDecls.lean" \
     --out decls.txt --imports-out imports.json Mathlib
   ```

   A later step waits for it, checks that each output is a regular file, and uploads them as
   the `import-graph` artifact, kept 90 days for master pushes and 7 days otherwise. Both
   steps name every file: `decls.txt imports.json import_graph.dot pr_number.txt`.
2. **The comparison workflow**: `decls-diff.yml`, triggered by `workflow_run` when either
   CI workflow (`continuous integration`, or its fork variant) completes. It runs on
   `ubuntu-latest` with no Lean toolchain. It downloads the PR's `import-graph` artifact and
   the merge base's from an earlier master run, runs `.github/actions/decls-diff` (which
   calls `declsDiff.py`), and patches the PR-summary comment with
   `updateDeclsDiffSection.py`.

The second fires once, when the whole CI workflow has finished. So the Lean-aware section
arrives when CI does, however long the dump takes; a slower dump delays it only if it makes
`post_steps` the slowest path through the workflow. The fast first stage is the regex diff
`PR_summary.yml` posts straight away.

The fingerprint changes what the first job writes and what the second computes. It adds no
job, no second build and no new artifact plumbing. On the mathlib4 side, the dump step gains
an output flag, the upload names one more file, and the comparison workflow calls the new
comparator.

## What ships

```
scripts/pr_summary/
  dumpReasonableDecls.lean    apiFingerprint.lean's --entries path merged in
  compareApi.py               moved from here
  renderDelta.py              moved from here
  declsDiff.py                kept while the new section runs behind a label
  updateDeclsDiffSection.py   unchanged
tests/api_fingerprint/
  fixtures/                   moved from data/fixtures/
```

| on this branch | in production |
|---|---|
| `apiFingerprint.lean`, `--entries` | merged into `dumpReasonableDecls.lean`, which already walks every constant once with `loadExts := false`; the fingerprint becomes another output flag beside `--out` and `--imports-out`. It brings imports the dump lacks today: `Mathlib.Tactic.ToDual` and `ToAdditive` (translation maps) and `Batteries.Tactic.Alias` (`al`). Those must be the dumper's own imports, since imported modules' `initialize` blocks do not run without `loadExts` |
| `apiFingerprint.lean`, `--pp` | a separate script writing a side file the comparator joins by name, if it ships at all (*Cost*). It needs `loadExts := true`, so it would be a second import |
| `compareApi.py`, `renderDelta.py` | `scripts/pr_summary/`, beside `declsDiff.py`, called from `.github/actions/decls-diff` |
| `data/fixtures/` | `tests/api_fingerprint/fixtures/`; `conftest.py` reads them from here today |
| `entriesCheck/` | this repository's smoke check (*A compile check in this repository*) |
| `semhash/` | deferred; see *`semhash`* below |
| `runPR.sh`, `regenFixtures.sh` | stay, as the tools for recording a new fixture |
| `sweep.sh`, `summarize.py`, `classifyDiffs.py`, `importProbe.lean`, `probeExtensions.lean`, `demo/`, `data/sweep-433/`, `data/*.jsonl` | stay here as the record of the experiment, or get deleted |
| `.github/workflows/test_api_fingerprint.yml` | path filters follow the files |

Two behaviours change on the way:

* `compareApi.py` exits non-zero unless the delta is a pure de-duplication (or matches
  `--expect`). That was phase 1's contract. As a comment the step should always exit 0 and
  report the shape; gating is a later decision (phase 1, step 7).
* The T3 screen is textual, which `compareApi.py`'s docstring calls "adequate for a
  prototype and not for a gate". Fine for a comment, not beyond.

## Rollout

Proposed 2026-10-31. Each step is a mathlib-ci PR plus a mathlib4 PR that moves the pinned
commit in `get-mathlib-ci`. Every step after the first ships something a reviewer can see,
and each lands the comparator classes its fields support rather than leaving the comparator
for the end.

1. **JSONL beside `decls.txt`, with no visible change.** The base side comes from master's
   artifact, up to 90 days old, so for that long some merge bases have only `decls.txt`.
   Write a new file rather than changing the old one, and fall back to the name-only diff
   when either side lacks it. Decide here, because later steps depend on it:
   * a schema-version first line, and *a field absent on either side is not compared*, so a
     field added later needs no switch-over in both repositories at once;
   * the prototype's key names, so the 14 fixtures and their tests carry over. Stripping
     fields from the fixtures then tests each step's degraded output;
   * the outputs in one directory, uploaded and checked as a whole, and the `decls-diff`
     action taking that directory instead of file paths. Then a new file needs no mathlib4
     YAML edit (today the upload and the regular-file check each name every file).
   * Check: the names in the JSONL match `decls.txt` exactly, as the prototype's
     352,230-declaration cross-check did.
2. **The cheap tier: every field but `s`.** The `--entries` fields in `dumpReasonableDecls.lean`,
   with `renderDelta.py` behind a label and always exiting 0. Classes: removals with and
   without deprecation, the deprecation checks, deprecated modules, attribute changes,
   generated declarations, renames paired by type hash, and the noise folding. Hold back
   "statement changed under the same name": without `s`, instance-path differences (T2)
   read as changes. Measure the pass on all of `Mathlib` on a hosted runner first.
3. **`--pp`.** The T2/T3 screens, which make statement changes reliable enough to show and
   complete the de-duplication shape. Full on master; on PRs, full or scoped (*Cost*).
4. **`semhash`.** Upstream into `semantic_hash`'s `export` first: a statement hash, the
   own-proof hash `pf`, a module-root filter like the one `duplicates` has, and a report of
   the universe `max` ordering (README, *Moves rename universes*). Then build it per toolchain
   in `post_steps`, and skip it, saying so in the comment, when it does not build;
   `semantic_hash` pins v4.32.0 and mathlib moves faster. Unlocks T1s, rename pairing across
   renamed dependencies (#38489) and the proof-only shape. The upstream work can start now.
5. **Cleanup**, once no open PR's merge base predates step 1: drop `decls.txt` and
   `declsDiff.py`, turn the label off, move the fixtures into `tests/`.

## Why Lean and Python stay separate

**Where the data is.** Only Lean can read a Lean environment, and only the dump job has one:
the PR's oleans, at the PR's toolchain. The comparison needs both sides, and they first meet
in the comparison workflow, which has the two artifacts but no toolchain and no oleans.
Comparing in Lean would mean either installing a toolchain there, or fetching the merge
base's oleans in the dump job and importing a second environment: the second build (or
cache download) this design exists to avoid.

**Trust.** The dump job runs PR code: it imports the PR's oleans, and a PR can change the
tactic modules the dumper itself imports. With `loadExts := true` the dump also runs the
`initialize` code of every module it imports, the PR's included; `--entries` skips that for
all but the dumper's own imports, which narrows the exposure without removing it. So the
dump is untrusted data. The comparison workflow is the one that edits the comment. Rendering
the Markdown there, from structured data, through `renderDelta.py`'s `esc`, `code`, `fenced`
and `-->` guard, keeps the boundary where `declsDiff.py` already draws it. Rendering in the
Lean step would instead hand the trusted workflow PR-controlled Markdown to sanitise.

**Could the comparator be Lean anyway?** It needs no Mathlib, so a compiled executable would
work. It would cost a toolchain install in the comparison workflow, plus a Lean build and
test setup in this repository, which has neither; the comparator's 89 tests are pytest. Not
worth it.

**What could move the line later.** Phase 1, step 3 wants T2/T3 decided by re-elaboration
(definitional equality) instead of by comparing pretty-printed text. That check has to run in
Lean, with the base side's statements available in the head environment. It is a design
question of its own, not a reason to restructure now.

## Why the shell goes away

`runPR.sh` does for one historical commit what CI does anyway: for each side, check out,
`cache get`, build and dump. In CI each side is a separate run of the CI workflow, and the
merge base's dump is already in master's artifact, so the workflow YAML is the orchestration.
`runPR.sh` stays useful for one thing, recording fixtures from merged PRs.

`semhash/build.sh` is the exception, because something does have to build `semhash` at the
right toolchain.

## `semhash`: the one part that needs its own Lake project

`semhash` wraps [`semantic_hash`](https://github.com/mathlib-initiative/semantic_hash)
(about 3k lines, depending only on core Lean). Mathlib does not depend on it, so `lean --run`
inside a mathlib checkout cannot import it, and it must be built with the same toolchain as
the oleans it reads, so once per toolchain. In order of preference:

1. **Ship without it.** The cheap tier (*Rollout*, step 2: removals, both deprecation shapes,
   the module rows and, with `--entries`, attributes and translation provenance) needs
   neither `semhash` nor `loadExts := true`.
2. **Upstream the wrapper.** A `--statement` option in `semantic_hash`'s own export (phase 2,
   step 3) lets CI build `semantic_hash`'s executable at a pinned commit, and this repository
   carries no Lake package at all.
3. **Keep `semhash/` here**, built in `post_steps` with mathlib's `lean-toolchain` copied in
   (what `build.sh` does) and cached on toolchain and `semantic_hash` commit. It runs in
   about 20 s on `Mathlib`; the build time is unmeasured.

## Cost

From *Cost at library scale*, on an M-series laptop: the full fingerprint takes about
8 minutes on `Mathlib`, against 169 s for today's dump (about 13 minutes with `--pp`), and
the artifact grows from 1.7 MB to 9.7 MB gzipped (20.3 MB with `--pp`). That is on every PR
build, and on every master push.

What `--entries` changes, not yet measured: the import should stay at today's 39 s instead of
95 s, and only `--pp` would still need the full import. The walk (388 s, or 688 s with
`--pp`) has never been split by field, and its hashing is in every tier.

**Where the time lands.** An earlier draft asked whether the fingerprint could run in a job of
its own after the build, fetching the PR's oleans from the cache. It already does: that is
`post_steps`. The limits are that job's 30-minute timeout, on a GitHub-hosted runner slower
per core than the laptop these numbers come from, and the CI workflow's total duration, which
gates the comment. So measure on a hosted runner before choosing.

**`--pp` on PRs could be scoped.** It is needed only for declarations whose type hash
differs. Master pushes would dump `s` for everything, since any master commit may become a
merge base. A PR's `post_steps` would download the merge base's artifact (the lookup
`decls-diff.yml` already does, which needs `actions: read`), compare type hashes, and
pretty-print only the head side of the declarations that differ. Attributes cannot be scoped
that way, since #45377 changes attributes without changing any name or type, but with
`--entries` they do not need to be.

## Editing the Lean files

The Lean files here, like `dumpReasonableDecls.lean`, have no Lake project, so VS Code cannot
resolve `import Mathlib.Tactic.ToDual` and the rest. That is by design: CI runs them with
`lake env lean --run` inside the mathlib checkout it just built, so they always compile
against the mathlib they dump. A Lake project here would pin a second mathlib to keep in step
with the first.

To edit them, do what CI does and put them inside a mathlib checkout:

```bash
cd /path/to/mathlib4
git -C /path/to/mathlib-ci worktree add --detach "$PWD/ci-tools" prototype/api-fingerprint
echo /ci-tools/ >> .git/info/exclude
code .   # then open ci-tools/experiments/api-fingerprint/apiFingerprint.lean
```

The Lean extension finds the project by walking up from the file. It reaches mathlib4's
lakefile and resolves the imports from its `.lake`, as for a scratch file at the root of
mathlib. The checkout needs its toolchain installed and the oleans for the scripts' imports,
which is a small download rather than all of Mathlib:

```bash
lake exe cache get Mathlib/Tactic/ToDual.lean Mathlib/Tactic/ToAdditive.lean
```

`--detach` is for reading, since git will not check out one branch in two worktrees; to edit
there, check the branch out in that worktree instead of the main one.

Checked 2026-10-29 on mathlib4 master at `d0207795ac7` (v4.36.0-rc2), set up exactly as
above. That `cache get` fetched 111 files in 32 s. `lake env lean` typechecks all four Lean
files under `ci-tools/` (`apiFingerprint.lean` in 26 s, the others in 2–6 s). `lake
setup-file`, which the editor's server runs when a file is opened, resolves every import to
mathlib4's `.lake`. Not yet opened in VS Code itself.

Expect one warning per Mathlib import: Lake suggests adding `module` at the top of the file,
because Mathlib now uses the module system. It is harmless here, and `lake env lean` does not
print it.

`semhash/` is already a Lake package, but its `lean-toolchain` is gitignored because
`build.sh` writes it. To open it directly, write one by hand, naming the toolchain of the
mathlib it will read, then run `lake update`.

## A compile check in this repository

What a Lake project here would really buy is a compile check, so that a mathlib toolchain bump
that breaks a script shows up before mathlib's own CI hits it. mathlib4 pins mathlib-ci by
commit in `get-mathlib-ci`, so changes here cannot break mathlib until the pin moves, but a
toolchain bump on the mathlib side can break the pinned scripts. Cheaper than a pinned
project:

1. Check out mathlib4 master.
2. `lake exe cache get` for just the modules the scripts import.
3. Run `lake env lean` on each script.

That catches compile errors. It does not catch finding 5's silent failures (an empty
translation map, `g` false everywhere), which compile fine. For those:

4. Run `entriesCheck/check.sh` on the checkout, with `Mathlib.Order.Bounds.Basic` (phase 1's
   probe module) as an extra root. It fails if `--entries` and the full import disagree,
   which catches an entry read that silently returns nothing after a core change. Step 2
   must then also fetch `Mathlib/Algebra/Group/Defs.lean` and
   `Mathlib/Order/Bounds/Basic.lean`.
5. Fail if any `entries:` count the dumper prints to stderr is zero, or if no row has `x`
   set or `g` true. A failure shared by both modes, such as a renamed extension, gets past
   step 4 but not this.

Once only `--entries` ships, step 4 still needs the full-import path to compare against, so
`apiFingerprint.lean` or its probes stay here as the reference.
