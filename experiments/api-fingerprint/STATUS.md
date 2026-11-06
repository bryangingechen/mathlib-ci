# API fingerprints: status

The work in progress, and the local environment it lives in. This is the file to rewrite at
the end of a session. The plan is in `CI_INTEGRATION.md`; how to work on the prototype is in
`DEVELOPING.md`.

**As of 2026-11-02:** rollout step 1 is implemented on two branches. Nothing is pushed, and
both are waiting for review. The next move after review is step 2, starting from *Step 2
starts here* below.

## Step 1: JSONL in place of `decls.txt`

### Where it is

| repository | branch | commits | checkout |
|---|---|---|---|
| mathlib-ci | `api-fingerprint/api-jsonl`, on `origin/master` `a7fb38d`, which is mathlib4's current pin | `d35ac39` the dumper; `b710962` the reader, `declsDiff.py`, the action, tests; `f39ace3` the dumper's docstrings rewritten | worktree `.worktrees/api-jsonl`, kept out of `git status` by `/.worktrees/` in `.git/info/exclude` |
| mathlib4 | `ci/api-jsonl`, on `master` `079459b1486` | `75036a1b0e7` `build_template.yml` and `decls-diff.yml` | the main checkout `../mathlib4`, which is on this branch rather than `master` |

On the mathlib-ci branch:

* `scripts/pr_summary/dumpReasonableDecls.lean`: `--api-out`, and `--out-dir`, which writes
  `imports.json` and `api.jsonl` but not `decls.txt`. The format is specified in the module
  docstring, *The API dump*.
* `scripts/pr_summary/apiDump.py`, new: the reader, and `comparable_fields`.
* `scripts/pr_summary/declsDiff.py`: `--ref-dir`/`--new-dir`, names from `api.jsonl` or else
  `decls.txt`, and `--api-status`.
* `.github/actions/decls-diff/action.yml`: `reference-dir`/`new-dir` and an `api-dump`
  output (`used` or `absent`). The file inputs still work.
* `tests/decls_diff/`, with three changes:
  * `test_api_dump.py`: the reader, and a check that the Lean writer and the Python reader
    agree on the schema, the fields and the file names;
  * `test_decls_diff_action.py`: runs the action's shell step under bash, as GitHub would;
  * new cases in `test_declsdiff_cli.py`.

  `data/order-bounds-basic/api.jsonl` is a real dump.
* `.github/workflows/test_decls_diff.yml`: path filters for the new and read files.

### Landing order

Whatever a PR changes, its comparison runs from master's `decls-diff.yml` at master's pin. Its
build, though, uses its own branch's `build_template.yml` (a fork PR's uses master's). So
switch the reader before the writer, and no PR loses its Lean diff:

1. Merge the mathlib-ci PR.
2. Move the pin on mathlib4 master. `update_dependencies.yml` may do this unprompted, which is
   harmless: the action keeps its file inputs, and `--out` still works.
3. `decls-diff.yml` passes directories. Old artifacts still read, through `decls.txt`.
4. `build_template.yml` writes `--out-dir`.

`ci/api-jsonl` does 3 and 4 in one commit, and not 2. As a single PR, its own run would get no
Lean diff, because master's comparator would look for `decls.txt`. Either split it into two PRs
or accept that.

### To check it

* **Tests:** `.venv/bin/python -m pytest tests/decls_diff`, with the main checkout's venv
  (`../../.venv/bin/python` from the worktree). The whole tree passes, 460 tests.
* **The dumper on all of `Mathlib`:** mathlib4 worktree `.worktrees/api-jsonl-check`, detached
  at `079459b1486`, holds the full olean cache, about 6 GB (`lake exe cache get` took
  1.5 min). The outputs of the runs behind step 1's numbers (`FINDINGS.md`, *Step 1*) were in a
  session scratchpad and are gone.
* **After changing the dumper's fields, re-record the test dump.** Run `--out-dir` on
  `Mathlib.Order.Bounds.Basic`, then copy `api.jsonl` into
  `tests/decls_diff/data/order-bounds-basic/`. `test_lean_and_python_agree` fails until then.
* **actionlint** resolves `./ci-tools/.github/actions/decls-diff` when the checkout has a
  `ci-tools/`, and checks the inputs against that action. The `ci-tools` worktree in
  `../mathlib4` is at the prototype commit `b286c7e`, with the old action. So linting
  `ci/api-jsonl` there reports missing inputs. To lint against the new action, point a
  `ci-tools` symlink in another checkout at `.worktrees/api-jsonl`: both master's call (files)
  and the branch's (directories) pass.
* **Remote refs may be stale.** `git fetch` over SSH failed in the session that built this:
  mathlib4's `origin/master` was older than local `master`.

### For the review

These belong in the PR description once the PRs are opened.

* **An unreadable `api.jsonl` fails the `decls-diff` run** and leaves the comment as it was, as
  a missing `decls.txt` does. The alternative is mathlib4's "unavailable" notice, which needs
  `continue-on-error` on the diff step and a second condition on the notice step.
* **A version per field rather than one for the file.** The prototype has already changed its
  type hash once (universe `max` order). With no `decls.txt`, a file-wide bump would leave old
  artifacts unreadable; a field-version bump only stops that field being compared.
* **`m` on every row is most of `api.jsonl`'s 2.7 MB.** An index into the module rows would be
  smaller, but would depart from the prototype's format.
* **Module rows carry only `mod` so far.** They fix the row format before step 2 adds `dm`,
  `md` and `imp`.
* **`read_api` rejects the whole file on one bad line**, since a missing row would read as a
  removal. Keys a header does not list are kept but never compared.
* **`declsDiff.py`'s 581 MB peak is for three fields.** Step 2's rows are about twice the size.
* **Nothing has been measured on a hosted runner.**

### Step 2 starts here

* **The fixtures need headers.** The prototype's fixtures have no header line, and `read_api`
  requires one. When moving each fixture, give it a header listing exactly the fields it has,
  which is also how a stripped fixture tests degraded output. Alternatively, synthesize the
  header in a test helper.
* **`comparable_fields`** decides which classes a pair of dumps supports.
* **Measure first** (`CI_INTEGRATION.md`, *Rollout*, step 2): `--entries` against the full
  import on all of `Mathlib`, ideally on a GitHub-hosted runner, and the walk timed field by
  field.
* **Decide what to do about definition bodies that mention a renamed constant** before
  deploying (`CI_INTEGRATION.md`, *Rollout*, step 2). Without `semhash`, they read as
  "definition bodies changed" and put `statement changes` into the shape (#44826, #45301).

## Case studies (2026-11-05)

`caseStudy.sh` now runs any PR on demand, at its newest commit that built, against its merge
base. `recordCaseStudy.py` files a run under `data/case-studies/`, with pruned dumps
(`DEVELOPING.md`, *Running a case study*). The first is #45536, the `nnnorm` → `nnNorm` rename,
now recorded at `2b37ec6`: nothing for attention, down from 24 items at `b30694d`, 16 at
`c2a115f` and 9 at `72bf0a4`, all real but two named instances, which are now listed rather
than flagged (`data/case-studies/45536/README.md`). 5 fixes
came from a diff of names made by hand, and the last 9 from this report, posted on the PR by
hand. `72bf0a4` stays recorded as `45536-72bf0a4`, for the only real-world examples of two
patterns. It also showed that the first deprecation check needs `semhash` on a rename: with
step 2's fields, 564 of its 570 deprecations fail it, on a PR with nothing wrong
(`CI_INTEGRATION.md`, *Step 2*).

Changes to the comparator that it suggested, made on `prototype/api-fingerprint` on
2026-11-03, from a survey of rename chains in every recorded dump (`renameChains.py`;
`FINDINGS.md`, *Rename chains*):

* an alias made under another name than the removed one (a bare `@[to_additive]` on the
  alias) has its own class, *deprecated alias made under another name*;
* a wrong-target alias names the new declaration that states what the old name did, which is
  no longer counted as an addition, and no statement diff is shown for it;
* statement diffs only for real changes (T4) whose old statement no other name holds;
* named instances renamed are listed in their own section, not flagged;
* older deprecations re-pointed by a rename are reported as such, not as docstring changes.

Not yet made:

* a deprecation that drops `protected` is not reported;
* the wrong-target warning should say why and what to write. The author of #45536 read "alias
  of `nnNorm_smul`, which states something else; `Circle.nnNorm_smul` (new) states what the old
  name did" as a false positive, and fixed all seven only after a review comment said that the
  short name resolves past the `protected` lemma, and to write it in full
  (`data/case-studies/45536/README.md`, *What it says about the tool*).

The second case study is #45083, "lower prio of expensive instance", at `5a3accc`. Every name
survives, so CI's Lean diff says "No declaration differences". The comparison finds 4
instances lowered to priority 90, the additive pair included, and 4 `simp` lemmas whose binders
were reordered when a shadowing `variable` block was removed. Nothing is flagged, which is
right (`data/case-studies/45083/README.md`).

Made since, on 2026-11-05: a tier for reordered arguments, T3r (`DESIGN.md`, *Statement
tiers*). #45083's four lemmas were T4, "statements changed", because T3 recognises only two
variables swapping roles. T3r reads the leading telescope of `s`, as `∀ …,` or as `… →`, and
compares the binders as a multiset and the bodies exactly, up to universe and instance-binder
names. Each item says what moved, and whether the explicit arguments kept their order. It
reads 11,810 of the 12,124 recorded statements; the rest have no binders. No other recording
changed.

Also made on 2026-11-05 (`DESIGN.md`, *Attributes* and *How differences are assigned*):

* attribute changes in words where the tag carries a parameter: "instance priority 1000 →
  90", "now a global instance", "reducibility reducible → semireducible";
* a generated translation that changed as its source did is listed under it, in *attributes
  changed* and *arguments reordered*. #45083 now reads "2 statements with arguments reordered
  (+2 generated copies); 2 attribute changes (+2 generated copies)". No other recording
  changed.

Not yet made:

* from #45083: T4 statement diffs print universe names as they are, so a universe renamed
  shows as a change although the type hash ignores it;
* `simp` priority and phase, `@[simp ←]` and `ext` priority are not recorded, so changing
  them goes unseen, and `@[simp]` → `@[simp ←]` reads as `−simp`. This needs the dumper
  changed (`DESIGN.md`, *Attributes*);
* copies are folded only in the two classes above. Docstrings and proofs of translations
  change with their sources too, but nothing shows the change was the same.

The published demo (`README.md`) predates these changes.

## Environment

* **Toolchains** in `~/.elan`: v4.28.0, v4.29.0, v4.33.0-rc2, v4.34.1, v4.35.0-rc3,
  v4.36.0-rc1, v4.36.0-rc2.
* **mathlib4 worktrees used by this work:**
  * `.worktrees/api-probe`, detached, last used by `caseStudy.sh` on #45083 at `5a3accc`
    (v4.36.0-rc1), about 6 GB of build output. `runPR.sh`, `caseStudy.sh` and the `--entries`
    check reuse it.
  * `.worktrees/api-jsonl-check`, detached at `079459b1486`, about 6 GB (above).
  * `ci-tools`, detached at mathlib-ci `b286c7e`, for editing the Lean files
    (`DEVELOPING.md`).

  Remove each with `git -C ../mathlib4 worktree remove --force PATH`. Phase 1's
  `dedup-probe` worktree no longer exists.
* **`semantic_hash`** is checked out at `../semantic_hash`.
* **`semhash` builds** that `caseStudy.sh` makes live in `~/.cache/mathlib-api-fingerprint/`,
  one per toolchain and hasher version: v4.36.0-rc1 and v4.36.0-rc2 so far. Others were in
  scratch directories; rebuild with
  `semhash/build.sh TOOLCHAIN DEST`.
