<!--
Draft description for PR 0 (`api-fingerprint/refactor`), for the user to rewrite before it
opens. Suggested title:

  refactor: rebuild the API dump and the declarations diff as dump, analysis and rendering

One placeholder is left, marked TBD: what to say about #99 and #101, which waits on the
user's choice (ARCHITECTURE.md, question 4).
-->

This PR rebuilds the code behind the PR summary's "Declarations diff (Lean)" section, without
changing what it does. The dump is the same bytes, `declsDiff.py` writes the same outputs, and
mathlib4 keeps working with no change.

What changes is the structure. The code is now three stages, which meet in files:

* the **dump** writes what each side of a PR declares;
* the **analysis** compares two dumps and writes a *delta*, the list of what changed;
* the **rendering** turns the delta into text.

Each stage is organised by *feature*: names, then later deprecations, attributes, docstrings
and so on. Each feature has a dump part, an analysis part and, when it needs one, a rendering
part. This PR has one feature, names, which does what master does today: list the
declarations removed and added. Later PRs then add features one at a time, each small enough
to read on its own. This follows the discussion of #99, which asked for a core that joins
separate components, so that the comparison is configurable, works for projects other than
Mathlib, and runs locally.

The three commits can be reviewed one at a time: the dump, the analysis, and the wrapper that
switches `declsDiff.py` over.

### The dump

* **`scripts/pr_summary/apidump/`** is a Lake package that imports only `Lean` and requires
  nothing, so it pins no second Mathlib.
  * `ApiDump.Core` decides which declarations and modules are dumped, and holds the file
    format, the writer and the argument parsing.
  * `ApiDump.Names` writes `k` and `m`.
  * `Main.lean` is the executable, which writes `api.jsonl`.
* **`apidumpMathlib.lean`** runs under `lean --run`, as the current dumper does, and writes
  `imports.json`. `writeImportsDump` moves there unchanged. It imports `ApiDump.Core` for its
  argument parsing, so the two processes read arguments alike.
* **`dump.sh OUT_DIR ROOT…`** builds the package with the checkout's toolchain, then runs both
  processes at once. It fails if either fails, or if either file is missing.
* **`dumpReasonableDecls.lean` stays,** untouched but for a comment pointing at `dump.sh`,
  because mathlib4 calls it by name. It goes in a later PR, once mathlib4's
  `build_template.yml` calls `dump.sh`.
* **`apidump_smoke_check.yml`** runs `dump.sh` and `dumpReasonableDecls.lean` on
  `Mathlib.Order.Bounds.Basic` in a checkout of mathlib4 master. It runs weekly and on PRs
  that touch the dump. It fails if the two do not write the same bytes, or if `api.jsonl`'s
  header is not the recorded test dump's. A failure of the weekly run, or of a push to
  master, is posted to Zulip in #nightly-testing-mathlib.

### The analysis: `scripts/pr_summary/apidiff/`, standard library only

* **`core/reader.py` replaces `apiDump.py`,** with the same checks of untrusted input and the
  same messages. It also reads `decls.txt`, which artifacts written before #98 hold. The last
  of those expires around 2027-02-09.
* **`core/engine.py`** runs the features and makes the delta (`core/delta.py`).
  **`core/feature.py`** is what a feature registers.
* **`features/names.py`** is the one feature: every removed declaration is `removed`, and
  every added one is `added`.
* **`profiles/mathlib.toml`** names the roots and the features.
* **`python3 -m apidiff compare BASE HEAD`** prints the delta as JSON.

Most of the engine has nothing to do yet, since names uses only one step. What each part is
for:

* **The phases,** in order:
  * *prepare* sets aside names that go with another change, rather than being listed on their
    own;
  * *explain* lets features claim removed and added names, in slots (below);
  * *compare* runs each feature's comparison on every declaration kept on both sides, where
    its fields differ;
  * *rollup* makes items from other items, such as a new module from the declarations moved
    into it;
  * *annotate* adds findings to items that exist;
  * *fold* groups items under others.
* **The slots of explain,** in order:
  * *aux* is for removed names that Lean makes on demand, such as `foo.eq_1`, which no one
    writes;
  * *deprecations* is for new deprecations, and for deprecated names renamed or removed;
  * *pairing* is for renames found by their statement;
  * *leftovers* is what no earlier slot explained: names' `removed` and `added`, the only
    step this PR runs.
* **Each step names the fields it needs,** and runs only if both dumps' headers list them at
  the same version. That lets a later PR add a field and its comparison together: the
  comparison waits until the PR's merge base was dumped with the field.
* **Each step names the facts it reads and writes,** the data one step leaves for a later
  one. When the features load, the engine checks that each fact is written before it is read.

### The rendering: `apidiff/render/`

* **`view.py`** reads the delta's JSON, and rendering sees nothing else.
* **`namesdiff.py`** is the current section's format. `render_override`, `sanitize`,
  `compute_diff`, the 200-row cap and the 15-line `<details>` threshold move there unchanged
  from `declsDiff.py`. It renders from the delta's plain list of removed and added names, so
  no later feature can change this section before it is replaced.

### `declsDiff.py`

It is now a wrapper, with the same flags and the same four outputs. It reads both sides with
the reader, runs the engine, and renders from the delta. `--api-status` still compares the two
headers. `action.yml` does not change. `apiDump.py` is deleted, since nothing else imports it,
and `scripts/README.md` says where its job went.

### What changes

* **One output,** on an input no dumper writes: a `decls.txt` that is not UTF-8 is refused with
  a message, where it raised before.
* **`declsDiff.py` time and memory** (*Cost*, below).
* **New CI in this repository:** the smoke check, and `test_apidiff.yml`.
* **Nothing in mathlib4 yet.** Once it calls `dump.sh`, each run builds the core, and the dump
  runs as two processes.

### How it was checked

* **The dump.** On all of `Mathlib`, `dump.sh` and `dumpReasonableDecls.lean --out-dir` write
  `api.jsonl` and `imports.json` as the same bytes. That held on a laptop at mathlib4
  `5f78f9ce46f`, and on three hosted runners at `aad247f928b` (366,447 declarations, 8,735
  modules; *Cost*, below). At mathlib4 `079459b1486`, `dump.sh` writes the recorded test dump
  unchanged.
* **`declsDiff.py`, against master's,** on dumps of 35 mathlib4 PRs recorded for this work.
  Each was run on four layouts of the inputs (both `api.jsonl`; base `decls.txt`; both
  `decls.txt`; both bare files), with and without `--with-heading`, and on seven edge cases
  (an unusable `api.jsonl` three ways; an empty, missing or blank `decls.txt`; a directory
  with neither). That is 294 runs of each. The four files, the exit code and the messages were
  the same bytes every time. Four of the PRs pass the 200-row cap; with the cap lowered to 199
  here, the check finds those four differing. On the hosted runners the outputs were also the
  same on dumps of all of `Mathlib`, comparing `aad247f928b` with itself, with 10 commits back
  (+19 −4) and with 150 back (+2,777 −70).
* **`tests/decls_diff` keeps its assertions.** `test_diff.py`, `test_render.py` and
  `test_patch.py` change only their imports. `test_api_dump.py`'s tests move to
  `tests/apidiff/test_apidiff_reader.py`, as they were. The test dump moves to
  `tests/apidiff/data/` unchanged. 171 tests pass (76 in `tests/decls_diff`, 95 in
  `tests/apidiff`), on Python 3.12 and 3.15. The action runs the runner's `python3`, which on
  `ubuntu-latest` is now 3.14, and the timing run below used it.

### Cost

Measured on three hosted runners from
[`ci-dev/api-refactor-timing`](https://github.com/leanprover-community/mathlib-ci/tree/ci-dev/api-refactor-timing),
this PR with a timing workflow on top
([run 45502337503](https://github.com/leanprover-community/mathlib-ci/actions/runs/45502337503)),
on mathlib4 master `aad247f928b`:
* **`dump.sh`** took 15.9–19.9 s, against 17.4–22.2 s for `dumpReasonableDecls.lean`. It was
  the faster of the two on every runner, in both rounds. That includes building the core,
  which every run does from nothing (2.7–3.0 s). The larger process peaked at 8.2 GB, against
  9.5 GB.
* **`declsDiff.py`** took 2.1–2.5 s and 402–404 MB, against 1.5–1.8 s and 387 MB for
  master's. The engine links every declaration kept on both sides, where master takes a set
  difference.

The runners were otherwise idle. In mathlib4, `post_steps` runs the dump beside its other
checks, and `dump.sh` keeps two cores busy where the old dumper kept one. The mathlib4 PR that
switches to `dump.sh` will measure that.

### Size

40 files, +2,623 / −508. Of the added lines, 1,145 are tests and workflows. Most of the
deleted lines are `apiDump.py` and its tests, moved.

### What comes next

1. mathlib4's `build_template.yml` calls `dump.sh` in place of `dumpReasonableDecls.lean`. The
   dump is the same bytes from either, so a PR whose merge base was dumped the old way compares
   as before. Then `dumpReasonableDecls.lean` is deleted here.
2. Three small PRs add the rest of names, and the new comment, which none of them shows yet:
   * kinds changed, declarations moved, and modules added, split and deleted, from the `k`
     and `m` this PR already dumps;
   * the new comment, with source locations (`l` and `src`) for links into the PR's diff;
   * names Lean makes on demand (`rs`), such as `foo.eq_1`, listed apart.
3. The new comment is wired up, and then each feature is added in a PR of its own. TBD: what to
   say about #99 and #101.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
