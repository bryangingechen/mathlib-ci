# Working on the tool and the prototype

How to build, check, run and extend the Lean tool and the prototype in this directory. The
plan is in `PLAN.md`; the branches, worktrees and the local environment are in `STATUS.md`.

## Editing the Lean files

The prototype's Lean files have no Lake project, like `dumpReasonableDecls.lean`: they compile
against whichever mathlib checkout runs them. So VS Code cannot resolve `import Mathlib.Tactic.ToDual`
and the rest when they are opened from this repository. Instead, do what CI does and put them
inside a mathlib checkout:

```bash
cd /path/to/mathlib4
git -C /path/to/mathlib-ci worktree add --detach "$PWD/ci-tools" prototype/api-fingerprint
echo /ci-tools/ >> .git/info/exclude
code .   # then open ci-tools/experiments/api-fingerprint/apiFingerprint.lean
```

The Lean extension finds the project by walking up from the file. It reaches mathlib4's
lakefile and resolves the imports from its `.lake`, as for a scratch file at the root of
mathlib. The checkout needs its toolchain installed and the oleans for the scripts' imports.
That is a small download, not all of Mathlib:

```bash
lake exe cache get Mathlib/Tactic/ToDual.lean Mathlib/Tactic/ToAdditive.lean
```

`--detach` is for reading, since git will not check out one branch in two worktrees. To edit
there, check the branch out in that worktree instead of the main one.

Checked 2026-10-29 on mathlib4 master at `d0207795ac7` (v4.36.0-rc2), set up exactly as above:

* That `cache get` fetched 111 files in 32 s.
* `lake env lean` typechecks all four Lean files under `ci-tools/` (`apiFingerprint.lean` in
  26 s, the others in 2–6 s).
* `lake setup-file`, which the editor's server runs when a file is opened, resolves every
  import to mathlib4's `.lake`.
* Not yet opened in VS Code itself.

Expect one warning per Mathlib import: Lake suggests adding `module` at the top of the file,
because Mathlib now uses the module system. It is harmless here, and `lake env lean` does not
print it.

`semhash/` is already a Lake package, but its `lean-toolchain` is gitignored because
`build.sh` writes it. To open it directly, write one by hand, naming the toolchain of the
mathlib it will read, then run `lake update`.

## Tests

```bash
.venv/bin/python -m pytest tests/api_fingerprint
```

Run this from the repository root, with its venv: Homebrew's `python3` has no pytest. Make the
venv once with `python3 -m venv .venv && .venv/bin/pip install pytest`, which is all this suite
and `tests/decls_diff` need. The tests cover the tiers, the classes, the shapes and the
rendering. `test_fixtures.py` pins the shape and counts of the recorded PRs, so a classifier
change that re-shapes a real PR shows up there first. CI runs them through `.github/workflows/test_api_fingerprint.yml`.

## Checks

Which to run after which change. Python tests run from the repository root with its venv,
`.venv/bin/python`, or `../../.venv/bin/python` from a worktree: Homebrew's `python3` has no
pytest.

Six checks read Python from three of this repository's branches, each at a fixed worktree path.
Make a missing one from the repository root with `git worktree add .worktrees/NAME BRANCH`:

* `.worktrees/api-core`, from `api-fingerprint/core`: `enginePortCheck.py`,
  `leanEngineCheck.py`, `leanRenderCheck.py` and `renderPortCheck.py` read it.
* `.worktrees/api-comparator`, from `api-fingerprint/comparator`: `shippedCheck.py` and
  `enginePortCheck.py` read it.
* `.worktrees/api-refactor`, from `api-fingerprint/refactor`: `refactorCheck.py` reads it.

**The tool** is in apidiff, cloned at `../apidiff`, where it is changed (`.claude/CLAUDE.md`,
*Work in apidiff*); its `README.md` says how to build and run it. The checks build and run that
clone, or the package that `APIDIFF` names, and compare it with the Python core of
`.worktrees/api-core`, byte for byte. The `small` checks build their projects at the clone's
`lean-toolchain`, which git ignores there. apidiff's own `lake test`, run before each commit
there, holds `leanEngineCheck.py small`'s and `leanSidesCheck.py small`'s projects as cases,
with the outputs they had when the tool wrote the core's bytes (`PLAN.md`, step 8, 2). Where a
change rewrites a case's expected delta, the `small` checks say whether the core writes it too:

* **After changing the tool's renderer**, run `lake test` in the tool's directory and
  `leanRenderCheck.py` here, which builds nothing: build `apidiff-render` first. It must write
  the core's Python's bytes on every recording and on `edges`; `--large FILE` adds a delta of all of `Mathlib` (`renderProbe/p0/synth.py` writes
  one), and `--write-tests DIR` writes `lake test`'s cases again.
* **After changing how the tool reads both sides** (`apidiff index`, selection, fetching, the
  imports), run `leanSidesCheck.py small`, which builds small projects from source at the
  package's `lean-toolchain`, plain, in the module system and downstream of a dependency in it,
  and needs no network. On the recordings, `leanSidesCheck.py
  recordings` moves a mathlib4 worktree through each head and needs the olean probe's snapshots,
  which are gone and must be made again (`FINDINGS.md`, *Reading both sides (step 2, commit 2)*, has the command).
* **After changing the base from a commit** (`ApiDiff/Commit.lean`), run `apidiff run
  --base-commit 22acaf0314ab --work DIR --out DELTA` in a mathlib4 worktree at #46853's
  head, `769b99907da`. `DIR/base.idx` must be `46853.base.idx` in
  `~/.cache/mathlib-api-fingerprint/base-commit/`, and `DIR/selection.tsv` and DELTA the case
  study's `tool.selection.tsv` and `tool.delta.json`. #46277's head, `5bed28c0aca`, against the
  same base, is the wide case, with its files in the same directory (`FINDINGS.md`, *The base
  without an index (step 2, its PR)*).
* **After changing the tool's analysis** (the engine, a feature, the delta, `run` or `explain`),
  run `leanEngineCheck.py small`: two small projects built from source, which reach every names
  class, whose deltas must be the core's Python's bytes, on the selected modules and on every
  module. It needs `.worktrees/api-core`'s `apidump/`, which it builds, and no network. On all
  of `Mathlib`, `leanEngineCheck.py recordings` and `pair44270` move a mathlib4 worktree through
  both sides of each pair (`FINDINGS.md`, *The engine, names and the delta (step 2, commit 3)*,
  has the commands).

**The olean checker**, `oleanProbe/`, the statements feature's starting point. After changing
`OleanCheck.lean` or `Main.lean`, build it from a mathlib4 checkout (`lake --dir
path/to/oleanProbe build`), then run `oleanProbe/fixture/check.sh` from the same checkout. It
compiles one module, `Fix`, in a base and a head version, with no Mathlib, and its rows must be
`fixture/expected.jsonl`: each kind of reorder and rename, and the reorders the test misses. On
a recording, run the checker on a base view, as `data/case-studies/46981/README.md`, *Running
it again*, says, then `oleanProbe/recall.py`.

**Master's scripts**: `dumpReasonableDecls.lean`, `apiDump.py` and `declsDiff.py` in
`scripts/pr_summary/`, the action in `.github/actions/decls-diff/`, and their tests in
`tests/decls_diff/` (`.venv/bin/python -m pytest tests/decls_diff`).

* **After changing the dumper's fields, record the test dump again.** Run the dumper with
  `--out-dir` on `Mathlib.Order.Bounds.Basic Mathlib.Order.Defs.PartialOrder` (the second for
  a structure) and copy `api.jsonl` into `tests/decls_diff/data/order-bounds-basic/`.
  `test_lean_and_python_agree` fails until then.
* **actionlint** checks a mathlib4 workflow's call to `./ci-tools/.github/actions/decls-diff`
  against the action in that checkout's `ci-tools/`. `../mathlib4/ci-tools` is at `b286c7e`,
  whose action predates step 1, so to lint against a newer one, point a `ci-tools` symlink in
  another checkout at a mathlib-ci worktree.
* **A mathlib4 PR from a fork runs master's workflows**, so its own CI never tries a workflow
  change. Push a branch to leanprover-community/mathlib4 with the change and the pin at the
  mathlib-ci branch instead, as `ci-api-jsonl-dry-run` did for #45710.

**The earlier branches**, while they are references for the tool's features (`HISTORY.md`):

* **After changing #101's comparator, or the prototype's at step 2a,** run
  `shippedCheck.py`: the two must classify every recording alike on 2a's fields.
* **After changing PR 0's `declsDiff.py` or `apidiff`** (`.worktrees/api-refactor`), run
  `refactorCheck.py`: on every recording, its `declsDiff.py` must write what master's does,
  byte for byte.
* **After recording a PR**, run `shippedCheck.py`, `enginePortCheck.py`, `renderPortCheck.py`,
  `refactorCheck.py` and `leanRenderCheck.py` on it, as for #46828 and #46853, so that every
  reference still agrees with the prototype on every recording.

## Committing

The rules for commits are in `.claude/CLAUDE.md` at the repository root, committed on this
branch: commit each finished piece as soon as it is done and checked, on the current branch,
staged by path, with the tests that cover it run first, and never push unasked. The prototype
and the docs are on `prototype/api-fingerprint`; the tool is in apidiff, on a branch per PR
(*Work in apidiff* there). What that means here:

* **Done means everything that quotes it is current.** For a comparator change: the code,
  its tests, `regenFixtures.sh` run, the write-ups' quoted lines, `FINDINGS.md`'s rows,
  `DESIGN.md`, and the demo page if a fixture's report moved. All of it goes in the one commit,
  so that on any commit `regenFixtures.sh` and the tests change nothing.
* **The docs a change makes stale go in the same commit:** a step's state in `PLAN.md`, a line
  of `STATUS.md`, a result in `FINDINGS.md`. `README.md`, *The docs*, says which doc holds
  what.
* **The message** is a `feat:`, `fix:` or `docs:` subject saying what is now true, and a body
  with the evidence: commits, PRs, numbers, what changed in the reports, and the test count.

## Recording a fixture

`runPR.sh` fingerprints both sides of one merged mathlib commit and compares them:

```bash
SEMHASH=…/bin/semhash runPR.sh WORKTREE OUTDIR SHA LABEL
```

`WORKTREE` is a detached mathlib4 worktree whose toolchain matches `SHA`. The script checks it
out at `SHA^` (or at `BASE`, if set) and then at `SHA`, runs `cache get` and builds each side,
then dumps and compares. It writes `LABEL.{base,head}.jsonl`, `LABEL.report.txt`, `LABEL.md`,
`LABEL.json` and `LABEL.log`. With `SEMHASH` set it also writes `LABEL.{base,head}.sem.jsonl`
and compares with them. Build `semhash` with `semhash/build.sh TOOLCHAIN DEST`. The script's
header lists its other settings. For a PR that has not merged, use `caseStudy.sh` (below).

Then:

1. Copy the four `.jsonl` files into `data/fixtures/`.
2. Add a row to `data/fixtures/index.tsv`.
3. Run `regenFixtures.sh`, which re-derives every report, Markdown and JSON from the dumps,
   with no Lean involved. Run it again whenever `compareApi.py` changes what it classifies.
4. Rebuild the demo page with `demo/buildDemo.py demo/demo.html` and commit it with the
   fixture. The page needs network access for its Markdown renderer and fonts.

What `runPR.sh` dumps is only the `Mathlib/` modules the commit touches. On the base side
that means modified and deleted modules; on the head side, modified and added ones. So a
deleted deprecated module still gets its record. That loses nothing for names, statements and
deprecations in those modules, which is all the shapes need. What it can miss:

* attributes added to an untouched module's declaration from a touched module
  (`attribute [simp] foo`);
* instance-path changes in untouched downstream modules.

It passes `--exact` so that a root selects only that module. Without it, a deprecated stub such
as `Mathlib.Algebra.TrivSqZeroExt`, which imports its replacement `…TrivSqZeroExt.Basic`,
would also select the replacement, on the base side only, making it look deleted.

Commits that CI never built, those inside a bors batch, have no oleans in the cache.
`runPR.sh` skips them unless `ALLOW_BUILD=1`. Expect a long compile: #44826's head took 18
minutes. It counts the missing files from `cache get`'s output, which says "N file(s) were not
found in …" with an ending that has changed before. Until 2026-11-03 the script matched the
old ending, read the new one as zero and built whatever was missing.

### By hand, for one commit

What `runPR.sh` automates, shown on phase 1's first test commit. A throwaway worktree keeps
this off your working tree:

```bash
cd /path/to/mathlib4
git worktree add --detach .worktrees/dedup-probe 7bd8067d23d8^   # base of #42362
cd .worktrees/dedup-probe
lake exe cache get Mathlib/Order/Bounds/Basic.lean
lake build Mathlib.Order.Bounds.Basic
lake env lean --run …/apiFingerprint.lean --out base.jsonl --pp Mathlib.Order.Bounds.Basic

git checkout --detach 7bd8067d23d8                               # head of #42362
lake exe cache get Mathlib/Order/Bounds/Basic.lean && lake build Mathlib.Order.Bounds.Basic
lake env lean --run …/apiFingerprint.lean --out head.jsonl --pp Mathlib.Order.Bounds.Basic

python3 …/compareApi.py base.jsonl head.jsonl
```

The same worktree serves every commit pair: `cache get` between adjacent master commits only
fetches the delta. Each side is a ~400-job incremental build. The toolchain must match each
checkout. `git worktree remove --force .worktrees/dedup-probe` when done; it holds about
1.1 GB.

### Many commits

`sweep.sh` runs a list of commits end to end through one worktree, one TSV row per commit.
`summarize.py` folds a directory of `compareApi.py` reports into one row per commit.
`data/sweep-433/` is their output for phase 1's sweep.

`renameChains.py` reads every recorded fixture and case study (or the labels given) and groups
the names whose meaning changed into rename-chain patterns, each with the comparator classes
its names land in. Run it after recording a PR with renames or deprecations: a new pattern, or
a name that lands in no class, is a case the report does not describe yet.

`proofsTouched.py` counts, for each recording with proof changes, how many of the theorems in
"proofs changed" lie in a declaration the PR's diff touches. That is the rule for the proof
class at step 4. It needs a mathlib4 clone with every recording's commits (`--mathlib4`,
default `../mathlib4`), and `--list` prints the names left out. Run it after recording a PR
with proof changes.

## Running a case study

`caseStudy.sh` runs the comparison on any PR, open or merged, as CI would see it:

```bash
caseStudy.sh PR WORKTREE OUTDIR [SHA]
```

* **The head side** is `SHA`, or else the newest commit on the PR whose `Build` job
  succeeded. Its oleans are in the cache, so a PR whose latest commit is broken can be studied
  without fixing it first.
* **The base side** is the head's merge base with master, which is what CI compares against.
* **Both are fetched over HTTPS** into `WORKTREE`'s repository, with no refs created.
  `WORKTREE` is any detached mathlib4 worktree; `runPR.sh` checks it out at each side in turn.
* **`semhash` is built on first use** for the head's toolchain, under
  `~/.cache/mathlib-api-fingerprint/`, and reused after that. A rename PR needs it: without it,
  every declaration that mentions a renamed constant reads as changed. A PR whose two sides
  are on different toolchains needs `SEMHASH=none`.
* **A fork PR's oleans are read from the fork.** CI files them in the cache under the fork's
  name, so `cache get` without `--repo` looks under the worktree's own `origin` and finds none
  of them. `caseStudy.sh` sets `CACHE_REPO` to the PR's repository, and `runPR.sh` passes it
  on. `lake exe cache --repo=OWNER/mathlib4 query SHA` says whether a commit is there.

It writes what `runPR.sh` writes, and `LABEL.meta.json` with the PR, both commits and the
timing. LABEL is the PR number unless set in the environment.

To keep a run:

```bash
recordCaseStudy.py OUTDIR PR
```

This puts it in `data/case-studies/PR/` and adds its row to `data/case-studies/index.tsv`.
To keep an earlier commit's recording beside the current one, give it a label of its own:
`LABEL=45536-72bf0a4 caseStudy.sh 45536 …` and `recordCaseStudy.py OUTDIR 45536-72bf0a4`.
#45536 keeps `72bf0a4`, the last commit with items for attention, for the examples it holds. #45735
keeps `9b01678`, its first recording, likewise.
#45865 keeps `dd66210` and `e9b576f`; the second was force-pushed away, so give `caseStudy.sh`
its full hash, which GitHub still serves.
#46064 keeps `4293ee9`, where its stray alias began beside the removal it was meant for.
The dumps are pruned first, by `pruneDumps.py`, to the rows the comparison reads: #45536's
16 MB came down to 1.4 MB. `pruneDumps.py` compares the full pair and the pruned pair, and
refuses unless they classify identically. The report, Markdown and JSON are then derived again
from the pruned dumps, so only their declaration counts differ from the run's. The full dumps
stay in `OUTDIR`. If `compareApi.py` ever reads rows that are the same on both sides,
re-run the case study.

**A commit made for the purpose**, to see what the report says of a change no recording has,
is recorded the same way, by hand. #40964's de-generalisation (`data/case-studies/40964-degen/`)
was made without touching any checkout, with git's plumbing on the PR's head:

```bash
git hash-object -w EDITED.lean                    # → BLOB
GIT_INDEX_FILE=/tmp/idx git read-tree HEADSHA
GIT_INDEX_FILE=/tmp/idx git update-index --cacheinfo 100644,BLOB,Mathlib/PATH.lean
GIT_INDEX_FILE=/tmp/idx git write-tree            # → TREE
git commit-tree TREE -p HEADSHA -m "…"            # → SHA, which no ref holds
BASE=HEADSHA CACHE_REPO=… runPR.sh WORKTREE OUTDIR SHA LABEL
```

`46064-translated` was made more simply: the file edited in the detached worktree, the module
built there, and `git commit` on the detached head, which no ref holds either. On a fork PR's
head, as that is, `runPR.sh` needs `CACHE_REPO` set to the fork.

`runPR.sh` builds only the edited module, since `cache get` finds every other olean. Keep
the edit to declarations that nothing later in the module uses, `simp` included: #40964's
first try de-generalised two `@[simp]` lemmas that no line names, and `freeAdj`'s `simp`
calls needed them. Build the module in the worktree before making the commit. Keep every line
where it was, so that the rows' `l` match the base's. Add the index row by hand, with `-` for the PR: GitHub
does not have the commit, so `regenFixtures.sh` links nothing. Keep the patch beside the
recording, since nothing keeps the commit from `git gc`.

`recordCaseStudy.py` also starts `README.md`, the write-up, with the facts of the run and the
items flagged for attention. To say what each item is, check it against the source at both
commits. `showDecls.py data/case-studies/PR/PR --flagged` prints, for each item, both sides'
rows for its name and for the names it refers to. Then pin what the write-up says in
`tests/api_fingerprint/test_case_studies.py`.

## Checking `--entries`

```bash
entriesCheck/check.sh WORKTREE [ROOT …]
```

This compiles `EntriesCheckA` and `EntriesCheckB`, two small modules built to hit the cases
where `--entries` and the full import could disagree. It dumps them, and any `ROOT`s, both
ways, and fails on any difference. `WORKTREE` needs oleans for `Mathlib.Algebra.Group.Defs`
and the roots. It also prints the `entries:` counts from the dumper's stderr: one that reads
zero means an extension that is not registered by the dumper's own imports
(`DESIGN.md`, *Two ways to import*).

## Dumping the recordings again

A change to what the dumper writes, a field added or one redefined, has to reach the
recorded dumps, or the tests read rows the dumper no longer writes. Dump every recording
again, then rebuild each from its re-dump:

```bash
redump.sh WORKTREE OUTDIR [LABEL …]            # every recording if no LABEL
rebuildDumps.py OUTDIR --copy FIELD,…          # check; then again with --write
regenFixtures.sh
```

* **`redump.sh`** runs `runPR.sh` on each recording's two sides, as recorded, without
  `semhash`, from copies of the scripts in `OUTDIR`, so the working files can be edited
  meanwhile. It runs the v4.35 recordings with the patched dumper (*Gotchas*), reads a fork
  PR's oleans from the fork, lets #44826's bors-batch head build, and keeps `cache get`'s
  downloads in `OUTDIR`. `WORKTREE` is checked out at each side in turn, so it should not be
  one whose oleans you need. Every recording took 25 to 42 minutes on 2026-11-10 and 61 on
  2026-11-11, 12 to 18 of them #44826's head.
* **`rebuildDumps.py`** checks that every recorded row is in the re-dump and differs only in
  the fields `--copy` names, the ones the change was meant to move, and prints how many rows
  each moved. Run it without `--write` first, and read those counts: a field that moved in
  rows it should not have is the bug to find. Without `--copy`, a re-dump must match the
  recording exactly, which checks a change meant to move nothing.
* **A case study stays pruned.** A change that makes rows differ that were the same, or the
  same that differed, changes which rows a case study keeps, so `rebuildDumps.py` prunes it
  again (`pruneDumps.keep_set`) from the re-dump and the recorded `semhash` rows, and refuses
  unless the rebuilt pair classifies as the full re-dump does.

## After a toolchain bump

The two things most likely to break fail **silently**:

* The extension states. Under the wrong `loadExts`, or with a renamed extension, the
  translation map reads as empty: no `x` anywhere.
* The declaration ranges behind `g`, which then reads `false` everywhere.

Compile errors, by contrast, are most likely in the core APIs the dumper leans on:
`importModules`, `getAttributeNames`, `declRangeExt` and `Meta.Ext.extExtension`.

`probeExtensions.lean` reproduces both silent failures; run it first if anything looks
empty. Then:

1. Re-dump a recorded fixture on the new toolchain and compare it byte for byte. On
   2026-08-31, re-running on v4.33.0-rc2 reproduced `data/42362-head.jsonl` exactly.
2. Run `entriesCheck/check.sh` with `Mathlib.Order.Bounds.Basic` as an extra root.
3. Check that some rows have `x` set and `g` true.
4. Rebuild `semhash` for the new toolchain.

The registered attributes drift too: `--attrs-out` against `data/unchecked-attrs.txt` shows
what moved.

## Adding a field or a probe

* Add it to the field table in `apiFingerprint.lean`'s docstring and in `DESIGN.md`.
* Do not read an O(library) structure per declaration. Build it once in `collect`, as for the
  simp set and the `ext` names.
* For `--entries`, read only extensions that the dumper's own imports register, and extend
  `entriesCheck/` with a case that exercises the new read.
* Re-record the fixtures that should show it, then run `regenFixtures.sh`.

## Gotchas

* **`git push` over SSH fails from a Claude session**: macOS will not let it read
  `~/.ssh` ("Operation not permitted"), sandbox or not. `gh` is logged in, so push over HTTPS
  with it as the credential helper, then point the branch at `origin` by hand:
  `git -c credential.helper= -c credential.helper='!gh auth git-credential' push
  https://github.com/leanprover-community/mathlib-ci.git BRANCH:BRANCH`, then
  `git update-ref refs/remotes/origin/BRANCH BRANCH` and `git branch --set-upstream-to`.
  Fetch the same way, since remote refs fetched over SSH may be stale. Delete a remote branch
  with `gh api -X DELETE repos/OWNER/REPO/git/refs/heads/BRANCH`.
* **The dump writes nothing until it finishes.** `collect` logs progress every 25k
  declarations to stderr. Do not pipe that through `grep` when watching a run: grep
  block-buffers to a non-terminal and the progress disappears, which makes a working run look
  hung.
* **For timing, run `lean` directly**, not through `lake env`, which was noisier (91 s and then
  130 s for the same work):
  `LEAN_PATH="$(lake env printenv LEAN_PATH)" "$(lake env printenv LEAN_SYSROOT)/bin/lean" --run …`.
* **`ConstantInfo.value?` hides theorem proofs** unless called with `allowOpaque := true`.
* **Run `semhash` from inside a Lake project.** Outside one, elan cannot resolve `lean`.
* **Do not edit `runPR.sh` while a batch is running it.** Bash reads scripts as it goes.
* **To check a worktree's oleans without building**, use `lake build --no-build MOD …`. It
  says whether the oleans present match the checkout.
* **To compile a scratch module outside the tree**, run
  `lean -R DIR -o DIR/M.olean DIR/M.lean`, with `DIR` prepended to `lake env`'s `LEAN_PATH`.
  This is what `entriesCheck/check.sh` does.
* **`nice` is refused in the Claude Code sandbox.**
* **curl `--parallel` with `--fail` hangs at the first 404** (macOS's curl 8.7.1): it fetched
  2 of 2,259 archives in 10 minutes. `apidiff` reads each transfer's status instead.
* **A worktree's oleans can disagree with its checkout while `lake build --no-build` says
  everything is up to date.** On 2026-11-10 `.worktrees/api-probe` was checked out at
  #40964's base, but some of the six modules' oleans were the head's, so a dump by hand read
  the head's universe names and lines. `cache get` for those modules found 3 files not
  decompressed and fixed it. `runPR.sh` runs `cache get` before every dump, so it was not
  affected. Before a dump by hand, run `cache get` for the dumped modules first.
* **To keep `cache get` off `~/.cache/mathlib`**, set `MATHLIB_CACHE_DIR` to a scratch
  directory. `cache get` downloads only the files whose trace does not match, and the
  directory can be emptied between runs. `redump.sh` does this. Never set it to the empty
  string: `cache` takes any value as the path (`Cache/IO.lean`), so that is the directory it
  runs in.
* **The dumper no longer compiles on v4.35.0-rc3 or rc4**, which #44239 and #44452, and
  #40964's head, are on. Its `--entries` loader passes `setState (log := .unlogged)`, which
  v4.36 added. Those recordings use the full import, so to re-dump them, run a copy of
  `runPR.sh` (or `caseStudy.sh`) beside a copy of `apiFingerprint.lean` with that argument
  deleted. `redump.sh` does this; by hand, the other files can be symlinks.
* **Not every docstring is stored trimmed.** On v4.35 a docstring keeps the whitespace at its
  end: `/-- foo\n-/` is `"foo\n"`. Since v4.36 a Markdown docstring is trimmed, but a Verso
  one, under `set_option doc.verso true`, still is not. The dumper trims before hashing, so `d`
  and `md` do not depend on either.
* **A session's scratchpad does not last.** The first olean session's snapshots and archives,
  which `leanSidesCheck.py recordings` and `leanEngineCheck.py recordings` read, were gone a
  few days later. Keep what a later check needs under `~/.cache/mathlib-api-fingerprint/`, and
  say where in your own `CLAUDE.local.md`.
