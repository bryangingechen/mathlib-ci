# API fingerprints in CI: what ships, and how to work on it

**Status:** proposal, 2026-10-29. It answers two questions from review: if this goes into
mathlib's CI, what does the code look like, and is the split into shell, Python and Lean
necessary? It also covers how to get the Lean files working in an editor, since none of them
sits in a Lake project.

## Short answer

* **Lean / Python: keep it.** The two halves run in different CI jobs, with different
  toolchains and different trust. It is the split `dumpReasonableDecls.lean` /
  `declsDiff.py` already has.
* **Shell: drop it.** `runPR.sh` and `sweep.sh` replay historical commits on a laptop. In CI
  the existing workflows already check out, build and dump each side, so the YAML replaces
  them.
* **Most of this directory does not ship.** One Lean file merges into an existing one and two
  Python files move; the rest is experiment tooling, data and write-ups.
* **The Lean files have no project on purpose**, like `dumpReasonableDecls.lean`: they
  compile against whichever mathlib checkout runs them. To edit them, open them from inside
  one (*Editing the Lean files*).

## The pipeline it plugs into

Two mathlib4 jobs, both already running on every PR:

1. **The build job** (`build_template.yml`, step *dump declarations and transitive-import
   counts*). Mathlib is built here at the PR's toolchain. The step runs

   ```bash
   lake env lean --run "${CI_SCRIPTS_DIR}/pr_summary/dumpReasonableDecls.lean" \
     --out decls.txt --imports-out imports.json Mathlib
   ```

   and uploads the outputs as the `import-graph` artifact, kept 90 days for master builds
   and 7 days otherwise.
2. **The post-build job** (`decls-diff.yml`, triggered by `workflow_run`, on
   `ubuntu-latest` with no Lean toolchain). It downloads the PR's `import-graph` artifact
   and the merge base's from an earlier master run, runs `.github/actions/decls-diff`
   (which calls `declsDiff.py`), and patches the PR-summary comment with
   `updateDeclsDiffSection.py`.

The fingerprint changes what the first job writes and what the second computes. It adds no
job, no second build and no new artifact plumbing. On the mathlib4 side, the dump step gains
an output flag and the post-build job calls the new comparator.

## What ships

```
scripts/pr_summary/
  dumpReasonableDecls.lean    apiFingerprint.lean merged in
  compareApi.py               moved from here
  renderDelta.py              moved from here
  declsDiff.py                kept while the new section runs behind a label
  updateDeclsDiffSection.py   unchanged
tests/api_fingerprint/
  fixtures/                   moved from data/fixtures/
```

| on this branch | in production |
|---|---|
| `apiFingerprint.lean` | merged into `dumpReasonableDecls.lean`, which already walks every constant once; the fingerprint becomes another output flag beside `--out` and `--imports-out` |
| `compareApi.py`, `renderDelta.py` | `scripts/pr_summary/`, beside `declsDiff.py`, called from `.github/actions/decls-diff` |
| `data/fixtures/` | `tests/api_fingerprint/fixtures/`; `conftest.py` reads them from here today |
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

## Why Lean and Python stay separate

**Where the data is.** Only Lean can read a Lean environment, and only the build job has one,
built at the PR's toolchain. The comparison needs both sides, and they first meet in the
post-build job, which has the two artifacts but no toolchain and no oleans. Comparing in
Lean would mean either installing a toolchain in the post-build job, or building the merge
base inside the build job: the second build this design exists to avoid.

**Trust.** The build job compiles PR code, and with `loadExts := true` the dump also runs the
`initialize` code of the modules it imports, the PR's included. So the dump is untrusted
data. The post-build job is the one that edits the comment. Rendering the Markdown there,
from structured data, through `renderDelta.py`'s `esc`, `code`, `fenced` and `-->` guard,
keeps the boundary where `declsDiff.py` already draws it. Rendering in the Lean step would
instead hand the trusted job PR-controlled Markdown to sanitise.

**Could the comparator be Lean anyway?** It needs no Mathlib, so a compiled executable would
work. It would cost a toolchain install in the post-build job, plus a Lean build and test
setup in this repository, which has neither; the comparator's 89 tests are pytest. Not worth
it.

**What could move the line later.** Phase 1, step 3 wants T2/T3 decided by re-elaboration
(definitional equality) instead of by comparing pretty-printed text. That check has to run in
Lean, with the base side's statements available in the head environment. It is a design
question of its own, not a reason to restructure now.

## Why the shell goes away

`runPR.sh` does for one historical commit what CI does anyway: for each side, check out,
`cache get`, build and dump. In CI each side is a separate run of the build job, and the
merge base's dump is already in master's artifact, so the workflow YAML is the orchestration.
`runPR.sh` stays useful for one thing, recording fixtures from merged PRs.

`semhash/build.sh` is the exception, because something does have to build `semhash` at the
right toolchain.

## `semhash`: the one part that needs its own Lake project

`semhash` wraps [`semantic_hash`](https://github.com/mathlib-initiative/semantic_hash)
(about 3k lines, depending only on core Lean). Mathlib does not depend on it, so `lean --run`
inside a mathlib checkout cannot import it, and it must be built with the same toolchain as
the oleans it reads, so once per toolchain. In order of preference:

1. **Ship without it.** The cheap tier (removals, both deprecation shapes and the module
   rows; phase 2, step 2) needs neither `semhash` nor `loadExts := true`.
2. **Upstream the wrapper.** A `--statement` option in `semantic_hash`'s own export (phase 2,
   step 3) lets CI build `semantic_hash`'s executable at a pinned commit, and this repository
   carries no Lake package at all.
3. **Keep `semhash/` here**, built in the build job with mathlib's `lean-toolchain` copied in
   (what `build.sh` does) and cached on toolchain and `semantic_hash` commit. It runs in
   about 20 s on `Mathlib`; the build time is unmeasured.

## Cost

From *Cost at library scale*: the full fingerprint takes about 8 minutes on `Mathlib`,
against 169 s for today's dump (about 13 minutes with `--pp`), and the artifact grows from
1.7 MB to 9.7 MB gzipped (20.3 MB with `--pp`). That is on every PR build. The cheap tier
avoids most of it: `loadExts := false` keeps the import at today's 39 s. Its walk is
unmeasured.

Open question for whoever owns `build_template.yml`: can the fingerprint run in a job of its
own after the build, fetching the PR's oleans from the cache, so that it does not lengthen the
build job?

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
translation map, `g` false everywhere), which compile fine. For those, add a smoke run on
`Mathlib.Order.Bounds.Basic`, phase 1's probe module, that fails if no row has `x` set or `g`
true.
