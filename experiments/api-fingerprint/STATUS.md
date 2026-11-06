# API fingerprints: status

The work in progress, and the local environment it lives in. This is the file to rewrite at
the end of a session. The plan is in `CI_INTEGRATION.md`; how to work on the prototype is in
`DEVELOPING.md`.

**As of 2026-11-02:** rollout step 1 is implemented on two branches. Nothing is pushed, and
both are waiting for review. The next move after review is step 2, starting from *Step 2
starts here* below.

**The prototype, as of 2026-11-06:** `prototype/api-fingerprint` (local only, no upstream) has
the links into the diff, three case studies, the last #45735, a class for deprecated aliases
renamed, and deprecation checks for `protected`. The user posted #45735's report on the PR by
hand; a reviewer asked for the `protected` check in reply. Fixes to the two
`add_deprecations.sh` bugs are on a local mathlib4 branch waiting for review. All of it is
under *The third case study* below, with the next candidates.

## Step 1: JSONL in place of `decls.txt`

### Where it is

| repository | branch | commits | checkout |
|---|---|---|---|
| mathlib-ci | `api-fingerprint/api-jsonl`, on `origin/master` `a7fb38d`, which is mathlib4's current pin | `d35ac39` the dumper; `b710962` the reader, `declsDiff.py`, the action, tests; `f39ace3` the dumper's docstrings rewritten; `974f576`, `c9d5a94`, `08865db` (2026-11-05) the Python docstrings | worktree `.worktrees/api-jsonl`, kept out of `git status` by `/.worktrees/` in `.git/info/exclude` |
| mathlib4 | `ci/api-jsonl`, on `master` `079459b1486` | `75036a1b0e7` `build_template.yml` and `decls-diff.yml`; `fb64d09bfd1` (2026-11-05) a comment shortened | not checked out: the main checkout `../mathlib4` was back on `master` on 2026-11-06 |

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

Both made on 2026-11-06 (*The third case study*, below): a deprecation that drops
`protected` is flagged, and the wrong-target warning says why and what to write. The author of
#45536 had read "alias of `nnNorm_smul`, which states something else; `Circle.nnNorm_smul`
(new) states what the old name did" as a false positive, and fixed all seven only after a
review comment said that the short name resolves past the `protected` lemma, and to write it
in full (`data/case-studies/45536/README.md`, *What it says about the tool*).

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

## Links into the diff (2026-11-06)

The comment now groups each class's items by module when they span more than one, and, given
the PR number, links every name to its line in the PR's Files changed tab and every module to
its file (`DESIGN.md`, *Rendering* and *Links to the source*). For rollout step 2
(`CI_INTEGRATION.md`).

* **Two dump fields**, which nothing compares: `l`, the line of each declaration's name, and
  `src`, a hash of each module's source file. Two sides' `src` differ exactly when the file
  is in the diff. That decides where a link goes, and it is why no call to GitHub's API is
  needed. A declaration in a file the PR does not change links to the file at the commit and
  says so.
* **The anchors were tried by hand** on #45083 and #44772: a line lands on itself, a line
  outside the changed regions lands on its file, and a renamed file is anchored by its new
  path. Renames are inferred from where a deleted module's declarations went.
* **Every fixture and case study was re-dumped** (no `semhash`: its files did not change). On
  14 of the 17, every recorded row came out the same apart from `l` and `src`, and the new
  rows were copied in for exactly the recorded names. #44239, #44452 and #44826 had been
  dumped before the universe fix in `166cab2`. 104 hashes differ, all of declarations with two
  or more universes or a `max`, so their dumps were replaced whole. Their JSON and reports did
  not change. #44826's head is a bors-batch commit and took 23 minutes to build.
* **The lines were checked against the source** at each commit. Of 10,499 declarations with
  a line, 9,564 are on a line that names them. The rest are anonymous instances (on
  `instance`), sub-declarations on their parent's line, declarations made by an attribute
  (on it), notations (on their docstring) and library notes. Those with no line are all
  auto-generated helpers or realised on demand, never listed.
* **Sizes:** the largest section, #45536 at `72bf0a4`, is 26 KB with links, under the 30 KB
  at which a section falls back to linking only its modules.
* `pruneDumps.py` ignores `l` and `src` when deciding whether a row changed, and its check
  renders the links too. `regenFixtures.sh` links a fixture into its commit's page and a case
  study into its PR. The demo is rebuilt with links, but not republished.

Not done:

* names mentioned in notes (an alias's target, "now states what `foo` did") are not linked;
* when step 2 brings these fields to `apiDump.py`, `l` and `src` go in the header with a
  version like any field, but no class may depend on them;
* `l` and `src` have not been measured on all of `Mathlib`.

## The third case study: #45735 (2026-11-06)

#45735, `enorm` → `eNorm`, the follow-up to #45536, recorded at `9b01678` before any review:
303 deprecations and 35 items for attention, every one real (`data/case-studies/45735/README.md`).
Their causes: 16 names that end their declaration line and 6 renamed on consecutive lines,
two bugs in mathlib's `add_deprecations.sh` (reproduced by `addDeprecations.sh` there); 4 class
fields; #45536's two patterns again, 2 additive names and 2 aliases that resolve past a
`protected` target; 4 older deprecated aliases that the find-and-replace renamed; and 1 alias
that dropped `protected`. At 2026-11-06 18:04 UTC the PR's head was still `9b01678`, with no
reviews, and two comments: the user's report and themathqueen's reply (below). The user is
assigned to it.

**Decided on 2026-11-06:**

* **Nothing is posted on #45735.** Superseded the same day: the user posted the report by hand
  at 17:57 UTC, saying the `add_deprecations.sh` bugs explain many of the warnings and that a
  PR to fix them would follow. themathqueen replied at 18:00: "something else you can do to
  improve the script is to check for `protected` lemmas, that its deprecations should also be
  `protected`". "The script" most likely means `add_deprecations.sh`; the comparator now does
  the check too (below).
* **The two script bugs are fixed** on mathlib4 branch `fix-add-deprecations`, commit
  `b06544cdf21` on `master` `6db5db0d227`, in worktree `../mathlib4/.worktrees/fix-add-deprecations`.
  Local only: not pushed, no PR, waiting for the user's review. Its handoff, with the PR's
  title and body, how it was checked and how to push it, is `../mathlib4/HANDOFF-add-deprecations.md`
  (untracked, as mathlib4's handoffs are).
  * In a hunk with as many new names as old, the names pair in order. Any other hunk pairs as
    before, last old name with first new, carrying an unpaired old name to the next hunk:
    pairing in order everywhere gave `alias gone := kept_eNorm` when a declaration was deleted
    next to one renamed. A name may end its line. Aliases waiting for the next blank line
    accumulate rather than replace each other.
  * Checked on #45735 at `901ba58` (before its deprecations) against `9c8f67d`: before, 299
    listed and 281 written; after, 303 and 303. The difference is exactly the 18 names that end
    their line (15 public, 3 private) and six right aliases in `Analysis/Normed/Group/Defs.lean`
    in place of two wrong ones. Seven toy files, with macOS `awk` and `gawk`, not `mawk`: only
    the three broken cases change. `addDeprecations.sh MATHLIB4 fix-add-deprecations` shows the
    fix on the case study's toys.
  * Not changed: a one-line deprecated alias is still invisible to it, a name with `?` never
    matches, and aliases still go at the next blank line.

**Made on 2026-11-06: *deprecated alias renamed*** (`DESIGN.md`, *How differences are
assigned*). A removed deprecated name pairs with a new name arriving deprecated that points
where it did, or where that target now points, and states the same; at step 2, where the
rename changes the type hash, two plain aliases each with its target's hash on its own side.
Flagged under *removals*, worded as "deprecated alias renamed to `eNorm_eq_nnnorm`, so code
using the old name now fails instead of warning; keep the old name", and as removing the new
name instead when the old one is past `--cutoff`. Only #45735 has such pairs among the
recordings: it then had 34 items at step 4, 37 at step 3 (3 false) and 330 at step 2 (296
false), all 34 real ones at every step; 206 tests. The `protected` check below made it 35.

**Made on 2026-11-06: `protected` in the deprecation checks** (`DESIGN.md`, *Deprecation
checks* and *How differences are assigned*), from themathqueen's comment:

* A deprecation that drops the old name's `protected` is flagged: "no longer `protected`, so
  `open MeasureTheory.IntegrableAtFilter` now brings `enorm` into scope; write `protected
  alias`". One that gains it is noted, not flagged (#45735's `ESeminormedMonoid.enorm_mul_le`,
  protected by `@[to_additive] protected alias` to match its additive copy).
* An alias past a `protected` target says why and what to write: "…, but is `protected`, so
  the short name `eNorm` skips it; write `protected alias enorm :=
  MeasureTheory.StronglyMeasurable.eNorm`", with `protected` when the old name had it, and
  "write it in full" when the alias is in another namespace. It does not then also say the
  alias dropped `protected`.
* Recordings changed: #45735 has 35 items (the 35th `IntegrableAtFilter.enorm`; 38 at step 3,
  3 false; 330 at step 2, 295 false); #38489 has 4, two `protected theorem`s that became plain
  aliases and merged unnoticed; #45536 at `72bf0a4` keeps its 9, reworded. No other recording
  changed. 214 tests.
* In the recorded data: #45735 deprecated 9 protected declarations, of which the author kept 6
  protected by hand; #45536 deprecated 11, all of which lost it at first and were restored
  after review.

Not yet made, from #45735:

* a rename whose alias went to a neighbour reads "removed without a deprecation", since two
  names hold its old statement;
* `@[to_fun]` copies are not tied to their source: the dumper reads only the `to_additive` and
  `to_dual` translation maps;
* its section is 40.6 KB with every name linked, so it falls back to linking modules, and the
  35 warning items have no line links. Linking the warning box alone would add about 4 KB.

To pick up:

* **The `add_deprecations.sh` branch:** after the user's review, push it and open the PR as
  `../mathlib4/HANDOFF-add-deprecations.md` says. It names #45735, which cross-links that PR.
  Whether the `protected` work below goes on it first is undecided; the handoff has the plan.
* **If #45735 gets new commits:** record the new head as `45735`, and keep `9b01678` beside it
  as `45735-9b01678` (`LABEL=45735-9b01678 caseStudy.sh 45735 WORKTREE OUTDIR 9b01678adc54`,
  then `recordCaseStudy.py OUTDIR 45735-9b01678`), as #45536 keeps `72bf0a4`: its items are
  the only real-world examples of the patterns above. Move `Test45735` to the new label and
  pin what changed.
* **The full dumps were not kept**, only the pruned ones (1.1 MB of 13.5 MB). `caseStudy.sh`
  makes them again in about 3½ minutes with the cache warm.
* **Comparator changes**, in order of payoff: link the warning box's names even when the
  section falls back (the comment posted on #45735 has none); word a rename whose alias went to
  a neighbour as a rename.
* **`protected` in `add_deprecations.sh`**, themathqueen's suggestion. Two parts:
  * write `protected alias` when the old declaration was `protected` (the `-` line has
    `protected` before the keyword). Small, in the first `awk`;
  * when the new declaration is `protected` and its name is atomic, qualify the target with
    the enclosing namespaces, which the second `awk` would track (`namespace`, `section`,
    `end`), since the bare short name skips it. That is #45536's seven and #45735's two. The
    line wrapping would then have to move to the second `awk`, after the target is known.
  Not started. The suggestion: part 1 as a second commit on `fix-add-deprecations`, since
  themathqueen's comment answers the PR's announcement; part 2, which can change which
  declaration an alias names, separately, with toy cases of its own. Add a toy to the case
  study's `addDeprecations.sh` for each, as for the two bugs.

## Environment

* **Toolchains** in `~/.elan`: v4.28.0, v4.29.0, v4.33.0-rc2, v4.34.1, v4.35.0-rc3,
  v4.36.0-rc1, v4.36.0-rc2.
* **mathlib4 worktrees used by this work:**
  * `.worktrees/api-probe` at mathlib-ci's root (`/.worktrees/` is excluded there), detached.
    It had been removed after re-dumping every recording, and was made again on 2026-11-06 for
    #45735, which left it at that PR's head `9b01678` (v4.36.0-rc2), 3.2 GB. `runPR.sh`,
    `caseStudy.sh` and the `--entries` check reuse it.
  * `.worktrees/fix-add-deprecations` in `../mathlib4`, on branch `fix-add-deprecations`
    (above). Source only, no `.lake`.
  * `.worktrees/api-jsonl-check`, which held the full olean cache for step 1's checks, no
    longer exists (gone by 2026-11-06).
  * `ci-tools`, detached at mathlib-ci `b286c7e`, for editing the Lean files
    (`DEVELOPING.md`).

  Remove each with `git -C ../mathlib4 worktree remove --force PATH`. Phase 1's
  `dedup-probe` worktree no longer exists.
* **`semantic_hash`** is checked out at `../semantic_hash`.
* **Disk:** 31 GB free at the end of 2026-11-06, with `~/.cache/mathlib` at 4.2 GB; it had
  been 5 to 11 GB free that morning, with the cache at 11 GB.
* **`semhash` builds** that `caseStudy.sh` makes live in `~/.cache/mathlib-api-fingerprint/`,
  one per toolchain and hasher version: v4.36.0-rc1 and v4.36.0-rc2 so far. Others were in
  scratch directories; rebuild with
  `semhash/build.sh TOOLCHAIN DEST`.
