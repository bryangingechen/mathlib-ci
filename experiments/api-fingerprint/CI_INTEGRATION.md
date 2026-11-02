# API fingerprints in CI: what ships, and how to work on it

**Status:** proposal, 2026-10-29; revised 2026-10-31. Step 1 of the rollout implemented
2026-11-01, unpushed and awaiting review: mathlib-ci branch `api-fingerprint/api-jsonl` and
mathlib4 branch `ci/api-jsonl` (*Handoff: step 1*). It answers two questions from review:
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
job, no second build and no new artifact plumbing. On the mathlib4 side, the dump step
writes one directory (`--out-dir`) that is checked and uploaded as a whole, and the
comparison workflow passes the downloaded directories to the `decls-diff` action.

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

1. **JSONL in place of `decls.txt`, with no visible change.** Implemented; see *Handoff:
   step 1* for the branches and the order to land them in. `dumpReasonableDecls.lean`
   writes `api.jsonl`: a row per declaration with the names `decls.txt` had (`n`), their kind
   (`k`) and module (`m`), and a row per module (`mod`). `declsDiff.py` takes each side's
   names from it. The base side comes from master's artifact, up to 90 days old, so for that
   long some merge bases have only `decls.txt`: names come from whichever file a side has,
   and only two `api.jsonl` files are compared on more than names. Decided here, because
   later steps depend on it:
   * a header line with a line-format `schema` and a version per field. A field is compared
     only when both headers list it at the same version, so a field added later, or changed
     (a new hash function), needs no switch-over in both repositories at once. A row may
     leave out a field its header lists, meaning that field's empty value;
   * the prototype's key names, so the 14 fixtures and their tests carry over. Stripping
     fields from the fixtures then tests each step's degraded output;
   * the outputs in one directory (`--out-dir`), uploaded and checked as a whole, and the
     `decls-diff` action taking that directory instead of file paths. Then a new file needs
     no mathlib4 YAML edit (today the upload and the regular-file check each name every file).
     The action keeps its file inputs, because mathlib4 bumps the mathlib-ci pin by itself;
   * no `decls.txt` beside the JSONL. One sorted array feeds both, so checking one against
     the other on every PR would test only JSON escaping. Checked once instead, 2026-11-01 on
     all of `Mathlib` at mathlib4 `079459b1486`: the old and new dumpers' `decls.txt`
     byte-identical, and the same 360,406 names in `api.jsonl` (35.9 MB raw, 2.7 MB gzipped,
     against 1.8 MB gzipped for `decls.txt`). No measurable cost on the laptop: 81–101 s
     against 86–95 s for the old dumper, run to run noise about ±10 s. `declsDiff.py` reads
     both sides in 1.3 s, peaking at 581 MB. The price is that an unreadable `api.jsonl` has
     no fallback and fails the comparison, as a missing or empty `decls.txt` does today. So
     a `schema` bump must keep reading the old schema for 90 days; a field-version bump
     needs nothing.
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
5. **Cleanup**, once no open PR's merge base predates step 1: stop reading `decls.txt`
   (step 1 already stopped writing it), drop `declsDiff.py`'s name-only section, turn the
   label off, move the fixtures into `tests/`.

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

## Handoff: step 1

As of 2026-11-01. Nothing is pushed; both branches are waiting for review.

**Where it is.**

| repository | branch | commits | checkout |
|---|---|---|---|
| mathlib-ci | `api-fingerprint/api-jsonl`, on `origin/master` `a7fb38d`, which is mathlib4's current pin | `d35ac39` the dumper; `b710962` the reader, `declsDiff.py`, the action, tests | worktree `.worktrees/api-jsonl`, kept out of `git status` by `/.worktrees/` in `.git/info/exclude` |
| mathlib4 | `ci/api-jsonl`, on `master` `079459b1486` | `75036a1b0e7` `build_template.yml` and `decls-diff.yml` | the main checkout `../mathlib4`, which is now on this branch rather than `master` |

On the mathlib-ci branch:

* `scripts/pr_summary/dumpReasonableDecls.lean`: `--api-out`, and `--out-dir`, which writes
  `imports.json` and `api.jsonl` but not `decls.txt`. The format is in the module
  docstring, *The API dump*.
* `scripts/pr_summary/apiDump.py`, new: the reader, and `comparable_fields`.
* `scripts/pr_summary/declsDiff.py`: `--ref-dir`/`--new-dir`, names from `api.jsonl` or
  else `decls.txt`, and `--api-status`.
* `.github/actions/decls-diff/action.yml`: `reference-dir`/`new-dir` and an `api-dump`
  output (`used` or `absent`). The file inputs still work.
* `tests/decls_diff/`: `test_api_dump.py` (the reader, and a check that the Lean writer and
  the Python reader agree on the schema, the fields and the file names),
  `test_decls_diff_action.py` (runs the action's shell step under bash, as GitHub would),
  and new cases in `test_declsdiff_cli.py`. `data/order-bounds-basic/api.jsonl` is a real
  dump.
* `.github/workflows/test_decls_diff.yml`: path filters for the new and read files.

**Landing order.** Whatever a PR changes, its comparison runs from master's `decls-diff.yml`
at master's pin, while its build uses its own branch's `build_template.yml` (a fork PR's
uses master's). So switch the reader before the writer, and no PR loses its Lean diff:

1. merge the mathlib-ci PR;
2. move the pin on mathlib4 master. `update_dependencies.yml` may do this unprompted, which
   is harmless: the action keeps its file inputs, and `--out` still works;
3. `decls-diff.yml` passes directories. Old artifacts still read, through `decls.txt`;
4. `build_template.yml` writes `--out-dir`.

`ci/api-jsonl` does 3 and 4 in one commit, and not 2. As a single PR, its own run would get
no Lean diff, because master's comparator would look for `decls.txt`. Split it into two PRs,
or accept that.

**To check it.**

* Tests: `.venv/bin/python -m pytest tests/decls_diff`, with the main checkout's venv
  (`../../.venv/bin/python` from the worktree); Homebrew's `python3` has no pytest. The
  whole tree passes, 460 tests.
* The dumper on all of `Mathlib`: mathlib4 worktree `.worktrees/api-jsonl-check`, detached
  at `079459b1486`, holds the full olean cache, about 6 GB (`lake exe cache get` took
  1.5 min). Remove it with `git -C ../mathlib4 worktree remove .worktrees/api-jsonl-check`
  when done. For timing, run `lean` directly rather than through `lake env`, which was
  noisier (91 s and then 130 s for the same work):
  `LEAN_PATH="$(lake env printenv LEAN_PATH)" "$(lake env printenv LEAN_SYSROOT)/bin/lean" --run …`.
  The outputs of the runs behind step 1's numbers were in a session scratchpad and are gone.
* After changing the dumper's fields, re-record the fixture: `--out-dir` on
  `Mathlib.Order.Bounds.Basic`, then copy `api.jsonl` into
  `tests/decls_diff/data/order-bounds-basic/`. `test_lean_and_python_agree` fails until then.
* actionlint resolves `./ci-tools/.github/actions/decls-diff` when the checkout has a
  `ci-tools/`, and checks the inputs against that action. The `ci-tools` worktree in
  `../mathlib4` is at the prototype commit `b286c7e`, with the old action, so linting
  `ci/api-jsonl` there reports missing inputs. To lint against the new action, point a
  `ci-tools` symlink in another checkout at `.worktrees/api-jsonl`: both master's call
  (files) and the branch's (directories) pass.
* `git fetch` over SSH failed in this session, so remote-tracking refs may be stale:
  mathlib4's `origin/master` was older than local `master`.

**For the review.**

* An unreadable `api.jsonl` fails the `decls-diff` run and leaves the comment as it was, as a
  missing `decls.txt` does. The alternative is mathlib4's "unavailable" notice, which needs
  `continue-on-error` on the diff step and a second condition on the notice step.
* A version per field rather than one for the file: the prototype has already changed its
  type hash once (universe `max` order), and with no `decls.txt` a file-wide bump would leave
  old artifacts unreadable. A field-version bump only stops that field being compared.
* `m` on every row is most of `api.jsonl`'s 2.7 MB. An index into the module rows would be
  smaller, but would depart from the prototype's format.
* Module rows carry only `mod` so far; they fix the row format before step 2 adds `dm`, `md`
  and `imp`.
* `read_api` rejects the whole file on one bad line, since a missing row would read as a
  removal. Keys a header does not list are kept but never compared.
* `declsDiff.py`'s 581 MB peak is for three fields; step 2's rows are about twice the size.
* Nothing has been measured on a hosted runner.

**Step 2 starts here.** The prototype's fixtures have no header line, and `read_api` requires
one. Give each fixture a header listing exactly the fields it has when moving it, which is
also how a stripped fixture tests degraded output, or synthesize the header in a test helper.
`comparable_fields` decides which classes a pair of dumps supports.
