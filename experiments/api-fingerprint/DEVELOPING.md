# Working on the API-fingerprint prototype

How to edit, run, test and extend what is in this directory. The work in progress and the
local environment it lives in are in `STATUS.md`.

## Editing the Lean files

The Lean files here have no Lake project, like `dumpReasonableDecls.lean`
(`CI_INTEGRATION.md`, *Decisions*). So VS Code cannot resolve `import Mathlib.Tactic.ToDual`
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

Run this from the repository root, with its venv: Homebrew's `python3` has no pytest. The
tests cover the tiers, the classes, the shapes and the rendering. `test_fixtures.py` pins the
shape and counts of the recorded PRs, so a classifier change that re-shapes a real PR shows up
there first. CI runs them through `.github/workflows/test_api_fingerprint.yml`.

## Recording a fixture

`runPR.sh` fingerprints both sides of one merged mathlib commit and compares them:

```bash
SEMHASH=…/bin/semhash runPR.sh WORKTREE OUTDIR SHA LABEL
```

`WORKTREE` is a detached mathlib4 worktree whose toolchain matches `SHA`. The script checks it
out at `SHA^` and then at `SHA`, runs `cache get` and builds each side, then dumps and
compares. It writes `LABEL.{base,head}.jsonl`, `LABEL.report.txt`, `LABEL.md` and `LABEL.log`.
With `SEMHASH` set it also writes `LABEL.{base,head}.sem.jsonl` and compares with them. Build
`semhash` with `semhash/build.sh TOOLCHAIN DEST`.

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
minutes.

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
