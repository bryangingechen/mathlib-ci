# API fingerprints: status

The work in progress, and the local environment it lives in. This is the file to rewrite at
the end of a session. The plan is in `CI_INTEGRATION.md`; how to work on the prototype is in
`DEVELOPING.md`.

**Step 1, as of 2026-11-11:** mathlib-ci #98 merged on 2026-11-11 at 21:28 UTC as
`42b31a4`. mathlib4 #45710 now has master merged in and the `get-mathlib-ci` pin moved to
`42b31a4` (`707e53b3dc6`), its description's to-do list ticked, and its `blocked-by-other-PR`
label gone; the user put it on the bors queue the same day.

**Step 2, as of 2026-11-11:** planned that day (`CI_INTEGRATION.md`, *Step 2*). Two PRs, the
dumper first, then the comparator; definition bodies changed, and the first deprecation check
where `te` differs, are held back until step 4 (option (a); the user's reason: "to keep the
reviewing surface smaller"). Tiers 3 and 4 of *To do, in order* are the work before each PR.
**Next: tier 3.**

**The prototype, as of 2026-11-06:** `prototype/api-fingerprint` (local only, no upstream) has
the links into the diff, three case studies (five by 2026-11-11), the last then #45735, a class for deprecated aliases
renamed, and deprecation checks for `protected`. The user posted #45735's report on the PR by
hand; a reviewer asked for the `protected` check in reply. Fixes to the two
`add_deprecations.sh` bugs are on a local mathlib4 branch waiting for review; that work and
its plans are in `../mathlib4/HANDOFF-add-deprecations.md`. All of it is
under *The third case study* below, with the next candidates.

**#45735, as of 2026-11-07 20:55 UTC:** recorded at `8624772`, the author's fix for the 7
items left at `d5a0234`: nothing for attention, and all 35 of `9b01678`'s items fixed.
`9b01678` is kept as `45735-9b01678`; `d5a0234`'s recording was replaced. The user posted
`8624772`'s report on the PR at 20:46 and sent the PR to bors at 20:51. It merged at 20:53 as
`cdb2d388bcd`, with exactly the recorded diff. Two slips the report only notes were judged fine for this PR, but the kind of
thing that generally needs attention: flagging them is a candidate comparator change
(*Re-recorded on 2026-11-07*, below).

**#40964, as of 2026-11-10:** recorded at `1144844`, the fourth case study: "explicitly
specify free universes in `TopCat` and friends", whose one review asks whether anything was
de-generalised. Nothing was, but the report could not say so: 128 changes, none real, all from
universes declared in another order (*The fourth case study*, below). The user decided to post
nothing on the PR. Two of the candidates it raised were then made the same day: the type and
value hashes put each constant's universe arguments in canonical order and normalise levels,
and a new field `uo` and class list a change of declared order. Every recording was dumped
again. #40964's report is now the 45 reorders and a docstring, and #44647 and #45302 each show
one real reorder that nothing had reported (*Universe order*, below). Later that day the last
two candidates were made too: `te`, a type hash with universe levels erased, so that a
de-generalisation is listed as a statement changed only in its universes (T4u) instead of an
instance path, and docstrings hashed trimmed. Every recording was dumped again; #40964's
report is now the 45 reorders alone. A commit made for the purpose on its head, recorded as
`40964-degen`, shows three de-generalisations, two of which print the same (*Universe
changes*, below). Committed as `bdb501a` and `c11b0ec`.

**#45865, as of 2026-11-11:** recorded at `97d82f1`, the fifth case study: "rename lemmas
about Subtype.val using subtypeVal", approved by a reviewer that day. 75 deprecations and one
item, real: `LipschitzWith.subtype_val`'s alias dropped `protected`. Two earlier commits are
recorded beside it, `dd66210` (7 items) and `e9b576f` (2), the commit the reviewer read.
Committed as `9636eb1`. The user posted the head's report on the PR at 21:04 UTC, by hand; the
item was not fixed when this was written.

**Tier 2, as of 2026-11-11:** the four comparator changes are made (*Made on 2026-11-11*,
under *The fifth case study*), the recordings regenerated, the write-ups and `FINDINGS.md`
brought up to date, and the demo rebuilt, not republished. 284 tests. Committed with this
file's update, and from now on each change is committed as it is made (`DEVELOPING.md`,
*Committing*). Tier 3 of *To do, in order* was then the comparator changes; since step 2's
plan it is the dumper PR's work, and those changes are in tier 4.

## To do, in order (2026-11-11)

Every open item in this file, gathered from the sections that raised them, which keep the
detail. The user accepted this order on 2026-11-11 ("This looks good"), and had agreed to
tier 2's changes before. Later that day tiers 3 and 4 were rewritten for step 2's plan, which
the user agreed to (`CI_INTEGRATION.md`, *Step 2*): the comparator changes that were tier 3
are now in tier 4, the work before the comparator PR. The answers marked "Proposed" were shown
and not objected to, which is not the same as decided: confirm each before making it. Commit
each item when it is done, with this file updated in the same commit (`DEVELOPING.md`,
*Committing*).

**1. Bring this file up to date.** Done on 2026-11-11: step 1's PRs are in the opening
paragraph and *Where it is*; #45735's and #45536's merges are in their write-ups and
`FINDINGS.md`, and both merged with exactly the recorded diff, so both recordings stand; the
handoff file has a line for #45772 and #45774. Left: #45865's head moved from `97d82f1` to
`63b3dea` later that day, not looked at; re-run and record over `45865` (*The fifth case
study*).

**2. The four comparator changes agreed on 2026-11-11.** Done on 2026-11-11 (*Made on
2026-11-11*): items that are not plain renames shown first; a plain alias re-pointed listed
as that, in a class and shape component of its own; a rename with no alias paired with a
misnamed new alias; a removed generated name's source said to have lost its attribute. The
demo page is rebuilt, not republished.

**3. Before step 2's dumper PR** (`CI_INTEGRATION.md`, *Step 2*):

* **Proposed: two cheap changes.** The prologue of about 46 s in `collect`, probably
  `env.constants.toList` (`FINDINGS.md`, *Cost at library scale*), which must leave the dump
  byte-identical; and a 32-bit `te`. If that is the 64-bit hash truncated, the recordings can
  be converted without dumping them again.
* **Proposed: an extension that reads as empty drops the fields it feeds** from the header,
  rather than failing the dump; with it, this repository's smoke check (`CI_INTEGRATION.md`,
  *A compile check in this repository*), in the PR or just after.
* **The dumper:** `apiFingerprint.lean`'s `--entries` path into `dumpReasonableDecls.lean` on a
  mathlib-ci branch, each field in the header with a version, `apiDump.py` reading them, and
  the test dump recorded again (*Step 1*, *To check it*).
* **Measure** on all of `Mathlib`, on the laptop and then on a hosted runner, from a mathlib4
  branch with the pin at the dumper's branch, as #45710's dry run did; decide `l` and `src`
  from it. Before the PR merges in mathlib-ci, since `update_dependencies.yml` moves
  mathlib4's pin weekly.
* **Open the PR.** mathlib4's half is the pin move alone.

**4. Before step 2's comparator PR:**

* **The hold-backs** in `compareApi.py`: no "definition bodies changed" without `semhash`;
  **proposed**, the first deprecation check silent only where `te` differs too, and the
  comment saying which checks wait for step 4. The step-2 counts in `FINDINGS.md` and the
  write-ups change with it.
* **Comparator changes that fit the same pass**, each small, from #45735:
  * word a rename whose alias went to a neighbour as a rename (the same loop as tier 2's
    third);
  * link the warning box's names when the section falls back to module links (about 4 KB);
  * flag a deprecation dated before its target existed. Always wrong, but needs the PR's
    creation date, which `caseStudy.sh` would add to `meta.json` (*Candidates for the
    comparator*), and `decls-diff.yml` would pass. **The user has not decided.** Proposed:
    yes;
  * a deprecation that gains `protected`. **Not decided.** Proposed: leave it a note, since
    tier 2's first change puts the note in the comment, and one of the two recorded is
    deliberate.
* **Run it on dumps of all of `Mathlib`**, from live PRs' artifacts once the dumper has
  landed: its time and memory on 352k rows a side, and what unchanged downstream modules add.
* **Headers for the fixtures** (*Step 2 starts here*).
* **The label's name**, and whether to show the demo to contributors first: maintainers'
  calls.

**5. Waiting on someone else**

* #45710, on the bors queue since 2026-11-11. Once it merges, master's artifacts have
  `api.jsonl` and step 1 needs nothing more. Step 5 (`CI_INTEGRATION.md`) waits from then
  until no open PR's merge base predates it.
* `add_deprecations.sh`: branch `fix-add-deprecations` in `../mathlib4` was cut before #45772
  and #45774 merged. Rebase it and see what is left: runs of renames on consecutive lines,
  `protected`, and names made by `to_additive` and `to_dual`, which #45865 hit again (4 of
  its 7 items at `dd66210`). Update the handoff file.

**6. When a PR calls for it** (each needs the dumper changed or every recording dumped again,
and no recorded PR is waiting on one; once the dumper PR has landed, each dumper change here
is also a mathlib-ci PR and a version bump of its field)

* `@[to_fun]` copies tied to their source (#45735);
* `simp` priority and phase, `@[simp ←]`, `ext` priority recorded (*Case studies*, *Not yet
  made*); with it, whether a lost attribute is flagged (#45865 at `e9b576f`);
* generated copies folded in the docstring and proof classes too;
* T4 statement diffs printing universe names as they are (#45083);
* universes (*Universe changes*, *Not done*): which way a change goes, **which the user asked
  about and has not decided**; a `ve` for definition bodies; pairing a T4u with a new name.
  (A 32-bit `te` moved to tier 3.)

## Step 1: JSONL in place of `decls.txt`

### Where it is

| repository | branch | commits | checkout |
|---|---|---|---|
| mathlib-ci | `api-fingerprint/api-jsonl`, on `origin/master` `a7fb38d`; [mathlib-ci #98](https://github.com/leanprover-community/mathlib-ci/pull/98), "dumpReasonableDecls writes a versioned API dump to a directory", opened 2026-11-05, merged 2026-11-11 as `42b31a4` (squashed) | `d35ac39` the dumper; `b710962` the reader, `declsDiff.py`, the action, tests; `f39ace3` the dumper's docstrings rewritten; `974f576`, `c9d5a94`, `08865db` (2026-11-05) the Python docstrings; `c5bdb69` (2026-11-11) rejects a dump with no declarations or a re-versioned name key, and documents the schema rules | worktree `.worktrees/api-jsonl`, kept out of `git status` by `/.worktrees/` in `.git/info/exclude` |
| mathlib4 | `ci/api-jsonl`, from the user's fork, with `master` `25af27fb704` merged in; [mathlib4 #45710](https://github.com/leanprover-community/mathlib4/pull/45710), "upload the declarations dump as one directory, with api.jsonl in place of decls.txt", opened 2026-11-05, not reviewed on 2026-11-11 | `75036a1b0e7` `build_template.yml` and `decls-diff.yml`; `fb64d09bfd1` (2026-11-05) a comment shortened; `e58a1135823` fails the build if an import-graph output is missing; `91c8cfca197` (2026-11-11) merges master; `707e53b3dc6` moves the `get-mathlib-ci` pin from `117add59` to `42b31a4` | worktree `../mathlib4/.worktrees/ci-api-jsonl` |

This table was brought up to date on 2026-11-11 from GitHub and the branches' logs. The rest
of *Step 1* is as written on 2026-11-02 to 2026-11-05, before the PRs were opened and before
`c5bdb69` and `e58a1135823`: check it against the PRs' descriptions before relying on it.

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

Planned on 2026-11-11 (`CI_INTEGRATION.md`, *Step 2*): the dumper PR, then the comparator
PR, with tiers 3 and 4 of *To do, in order* as the work before each. Notes for them:

* **The fixtures need headers.** The prototype's fixtures have no header line, and `read_api`
  requires one. When moving each fixture, give it a header listing exactly the fields it has,
  which is also how a stripped fixture tests degraded output. Alternatively, synthesize the
  header in a test helper.
* **`comparable_fields`** decides which classes a pair of dumps supports.
  With the hold-backs, it also decides that "definition bodies changed" needs `semhash`'s
  fields, not only `v`.
* **Definition bodies that mention a renamed constant: held back until step 4**, decided on
  2026-11-11, with the first deprecation check where `te` differs. Without `semhash`, they
  read as "definition bodies changed" and put `statement changes` into the shape (#44826,
  #45301), and #45536's 564 aliases fail the check. The other option, a list of the constants
  each type and body mentions, was measured and not taken (`FINDINGS.md`, *Constants a
  statement mentions*).
* **The dumper's measurements** are tier 3's: `--entries` against the full import on all of
  `Mathlib`, on the laptop and on a GitHub-hosted runner, and the walk timed field by field.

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
that dropped `protected`. At 2026-11-06 18:29 UTC the PR's head was still `9b01678`, with no
reviews, and three comments: the user's report, themathqueen's reply (below), and the user's
answer that the `protected` check would go into the script PR. The user is
assigned to it.

**Re-recorded on 2026-11-07** at `d5a0234` (`data/case-studies/45735/README.md`), the first
commit since `9b01678` whose Build succeeded, against a new merge base `71441a1` after two
merges of master; 438 s. The author made five commits of fixes by hand from the posted
report ("fix the warnings from bryan's script"), and at 18:49 UTC asked the user on the PR to
"run the script again to see if everything is fixed now". 324 deprecations, and **7 items
for attention, all real, all among the 35**: `enorm_map` and `enorm_norm` (additive names),
`ContinuousENorm.continuous_enorm` and `ENormedCommMonoid.enorm_eq_zero` with its additive copy
(fields), `IntegrableAtFilter.enorm` (dropped `protected`), and `enorm_lt_top`, still an alias
of its neighbour `eNorm_ne_top`. The other 28 are fixed. Two slips in the fixes are noted, not
flagged: an alias with its neighbour's `since` (2026-09-16), and `IntervalIntegrable.enorm` made
`protected` though it never was. CI's Lean diff says +329 −5, as the comparison does, and shows
3 of the 5. Steps: 324 items at step 2 (317 false), 11 at step 3 (4 false), 7 at step 4.

* `9b01678`'s recording moved to `45735-9b01678` (copied, not re-run; regenerated identically),
  with a short README; `Test45735At9b01678` keeps its tests.
* `addDeprecations.sh`'s `Visibility.lean` toy, added on 2026-11-06, had a header that
  said what the fixed script does, not what REV's does: at the merge base its two mixed runs
  fall to the consecutive-lines bug. The header now says both.
* **Posted by the user:** at 19:08 UTC the report in the user's comment was replaced by
  `d5a0234`'s `45735.md`, byte for byte, under a note "**edit**: re-ran 20206-11-07" (sic), and
  at 19:09 a reply: "I've updated the comment with the latest results."

**Re-recorded again on 2026-11-07** at `8624772` (`data/case-studies/45735/README.md`),
"fix the remaining issues", pushed at 19:40 UTC with the reply "Thanks, the remaining warnings
should now be fixed." Same merge base `71441a1`; Build succeeded at 20:18; 154 s, the base's
oleans already on disk. **329 deprecations and nothing for attention**: the commit wrote each
of the 7 as the report said (additive names on the `to_additive` aliases, the three field
aliases, `protected alias`, `enorm_lt_top := eNorm_lt_top`). All 329 deprecations state what the
old name did. CI's Lean diff says +329 −0, as the comparison does. Steps: 324 at step 2, 5 at
step 3, all false; 0 at step 4. Rename chains: 332 records, 329 clean renames and 3 older
deprecations re-pointed.

* **The two slips noted at `d5a0234` are still there** (the `since` of 2026-09-16 and
  `IntervalIntegrable.enorm` made `protected`), and **were never shown to the author.** The
  comment lists a class's first 40 items in module order; of the 3 deprecations with a note
  only `ESeminormedMonoid.enorm_mul_le` was among the 324's first 40 at `d5a0234`, and none is
  among the 329's at `8624772`. `Test45735.test_notes_not_shown` pins it.
* `d5a0234`'s recording was replaced, as planned: its 7 items are a subset of `9b01678`'s. It
  stays in history at `a61bc17`. The README now has *The last 7, fixed at `8624772`* in place
  of *The 7 items left*, a "fixed by" column on the 35, and the rollout steps at all three
  commits. `Test45735` pins `8624772`: the counts, all 35 fixed (31 aliases and 4 restored
  names), what the last commit wrote for the 7, the two notes, and that the notes are not
  shown. 220 tests.
* **Posted by the user:** at 20:46 UTC the report in the user's comment was replaced by
  `8624772`'s `45735.md`, byte for byte, under "**edit**: re-ran 2026-11-07, again." (the date
  typo fixed). At 20:51: "Thanks! bors r+". It merged at 20:53 as `cdb2d388bcd`.
* **The two slips are fine here, the user decided:** the `since` of 2026-09-16 and
  `IntervalIntegrable.enorm` made `protected` stay as they are. In general, though, both
  should need a reviewer's attention, not just a note (*Candidates for the comparator*,
  below).

**Decided on 2026-11-06:**

* **Nothing is posted on #45735.** Superseded the same day: the user posted the report by hand
  at 17:57 UTC, saying the `add_deprecations.sh` bugs explain many of the warnings and that a
  PR to fix them would follow. themathqueen replied at 18:00: "something else you can do to
  improve the script is to check for `protected` lemmas, that its deprecations should also be
  `protected`". "The script" most likely means `add_deprecations.sh`; the comparator now does
  the check too (below).
* **The two script bugs are fixed** on mathlib4 branch `fix-add-deprecations`, commit
  `b06544cdf21` on `master` `6db5db0d227`, in worktree `../mathlib4/.worktrees/fix-add-deprecations`;
  a second commit, `d2daf910922`, makes the alias `protected` when the old declaration was
  (part 1 of the `protected` plan), and a third, `fb14ad4597b`, writes no alias when it was
  `private` (#45735's author deleted 8 such aliases by hand). A fourth, `13a01d6d626`, fixes
  three regressions a review found and warns when an alias's target is a `protected` short
  name, which never resolves (5 in #45735, not the 2 counted here: the author qualified 3 by
  hand). `to_additive`, the third thing the author fixed by hand, and writing those targets in
  full are left for a follow-up PR. Local only: not pushed, no PR. Everything about the script lives in
  `../mathlib4/HANDOFF-add-deprecations.md` (untracked, as mathlib4's handoffs are): what the
  commit does, how it was checked, what it leaves alone, the `protected` plan, the PR's title
  and body, and how to push.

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
* at `9b01678` its section is 40.6 KB with every name linked, so it falls back to linking
  modules, and the 35 warning items have no line links. Linking the warning box alone would
  add about 4 KB. At `d5a0234` it was 22.8 KB, and at `8624772` it is 18.9 KB, fully linked;
* notes on items past a class's first 40 are never shown, so the two slips below never
  reached the author. Made on 2026-11-11: such items now go ahead of the plain renames.

**Candidates for the comparator, from #45735's last round (2026-11-07).** The user's view:
both of these generally need a reviewer's attention, though in #45735 both were fine and the
PR went to bors with them. Today each is a note on its *newly deprecated* item, which nobody
reads past the first 40. Either would move it into the warning box. Across every fixture and
case study, only #45735 has either: 3 items at `8624772`, whose warning box would go from 0 to
3, and 1 at `9b01678` (`ESeminormedMonoid.enorm_mul_le`, below).

* **A deprecation dated before its target existed.** `check_since` (`compareApi.py`) notes any
  `since` more than `STALE_SINCE_DAYS` (30) before the PR's date. Narrower, and always wrong:
  an alias whose target this PR adds, dated before the PR began. The removal clock starts at
  `since`, so a cleanup of old deprecations would delete it early. #45735's
  `eLpNorm_le_eLpNorm_mul_eLpNorm_of_enorm_of_not_aestronglyMeasurable`, 2026-09-16, copied
  from the alias below it (`CompareExp.lean:245`). "The PR began" needs a date the dumps do
  not have: the PR's creation or first commit, which CI has from the event and
  `caseStudy.sh` could put in `meta.json`. The recording's date, the head's, is wrong for a
  PR open for months, whose aliases were dated when written. Wording, for example: "`since`
  2026-09-16 is before this PR, which adds its target; write the date of the rename".
* **A deprecation that gains `protected`.** Noted today as "`protected` now, though the old
  name was not" (`compareApi.py`, where the drop is flagged). Flagged, it could read:
  "`protected` now, though the old name was not, so `open IntervalIntegrable` no longer
  brings `enorm` into scope; write a plain `alias` unless that is meant". 2 items in #45735:
  `IntervalIntegrable.enorm`, a slip, and `ESeminormedMonoid.enorm_mul_le`, deliberate:
  `@[to_additive] protected alias` protects both copies to match the additive field, which
  was protected at the base. A check that skips a declaration whose `to_additive` copy was
  already protected would leave only the slip, but would also hide a slip of that shape.
* **Short of flagging,** show noted items first when a class is cut off, so the note is at
  least in the comment. This would have shown both slips at `d5a0234`. Made on 2026-11-11
  (*Made on 2026-11-11*, below): all three notes now lead `8624772`'s 329.

To pick up:

* **`add_deprecations.sh`:** the branch, the `protected` work (themathqueen's suggestion) and
  the PR are all in `../mathlib4/HANDOFF-add-deprecations.md`. The user replied on #45735 at
  18:27 UTC that the `protected` check would go into that PR; part 1 of it and `private` are
  now on the branch, with their toy (`Visibility.lean`) in the case study's `addDeprecations.sh`.
  For each further script change, add a toy there too.
* **#45735 merged** on 2026-11-07 at 20:53 UTC as `cdb2d388bcd`. Its diff from its parent is
  line for line the diff of `8624772` from its merge base (145 files, +1,921 −1,160), so the
  recording at `8624772` stands. Noted in the README's header and `FINDINGS.md`'s table on
  2026-11-11. `45735-9b01678` stays.
* **The full dumps were not kept**, only the pruned ones (1.1 MB of about 13.5 MB, at every
  commit). `caseStudy.sh` makes them again in 2½ to 3½ minutes with the cache warm, or 7 with
  a new base's oleans to fetch.
* **Comparator changes**, in order of payoff: flag a `since` before the PR on an alias of a
  new target, and a deprecation that gains `protected` (*Candidates for the comparator*,
  above; showing noted items first is made); link the warning box's names even when the
  section falls back (the first comment posted on #45735 has none); word a rename whose alias
  went to a neighbour as a rename.

## The fourth case study: #40964 (2026-11-10)

#40964, "chore: explicitly specify free universes in `TopCat` and friends", by grunweg, open
since 2026-06-23 with `merge-conflict`. Recorded at `1144844` (2026-10-09, the newest commit
whose Build succeeded) against `a02a63c`, on v4.35.0-rc4, so with a copy of the dumper without
`(log := .unlogged)` (`DEVELOPING.md`, *Gotchas*); 126 s. The write-up is
`data/case-studies/40964/README.md`; `Test40964` pins it. 228 tests.

The PR asks for this tool: the author asked on 2026-06-25 for a diff "flagging all the
declarations where the pretty-printed form with universes changes", and the one review
(felixpernegger, 2026-07-16) asked for "some easier/more automatic way to check nothing gets
de-generalised". What was found:

* **Nothing is de-generalised.** Every type and body in the six modules is the same up to
  universe names, declared order and how a level is written, and none gained or lost a
  universe. Checked by `data/case-studies/40964/univProbe.lean`, which hashes as the dumper does
  but puts each constant's universe arguments in that constant's canonical order and
  normalises levels; its output for the recorded names is in `40964.{base,head}.univ.jsonl`.
* **45 declarations declare their universes in another order**, the module's now first, as in
  `TopModuleCat.{v, u}`: `foo.{a, b}` changes meaning. Nothing in Mathlib used one with
  explicit universes at the base; the PR adds three.
* **The report gets it wrong**: 4 statement diffs that rename `u_1` to `u'`, 39 bodies changed,
  85 T2s worded as instance paths. All come from the 45: `t` ignores a declaration's own
  declared order, not that of the constants it mentions. `semhash` moved for the same ones.
  In CI, four `ContCohomology` modules the PR does not touch would add 29 and 11 more.
* **T2 hides de-generalisations by construction**: `s` has no universes, so `{X Y :
  ModuleCat R}` → `{X Y : ModuleCat.{v} R}` prints the same.
* **One `TopModuleCat` instance was missed**: `instModuleHom` (line 168), whose module universe
  is still free. 209 declarations with a free universe at the base, 111 at the head, nearly
  all in `Scheme` and `TopRep`, by a heuristic on the printed type.
* **The docstring "reworded"** is a `-/` moved up a line; `d` hashes the raw text.

Candidates for the dumper and comparator, in the README's *What it says about the tool*:
hash universe arguments in canonical order and normalise levels (every recording then needs
re-dumping, as after `166cab2`; `semhash` needs it too); record a declaration's declared order
when it is not canonical, and report a change of it as a class like T3r, listed, not flagged;
a second type hash with levels erased, to tell a universe change from an instance path; trim
docstrings before hashing.

Decided the same day: nothing is posted on #40964, and the first two candidates were made
(*Universe order*, below).

## Universe order (2026-11-10)

The first two of #40964's candidates, made the same day, with every recording dumped again.
The user chose these two and decided to post nothing on the PR.

* **The hash.** `t` and `v` put each constant's universe arguments in that constant's
  canonical order, and normalise every level before hashing it (`DESIGN.md`, *Hashing*). The
  orders are built once over the whole environment (`canonicalArgOrders`): 51,675 constants
  in #40964's import cone, 47,153 in #45536's. On #40964's 100 probed names, the new `t` and
  `v` equal `univProbe.lean`'s `ct` and `cv` at both commits.
* **The field `uo`**, `{d, p}`: the declared universe names and the canonical position of
  each, when the two orders differ. A step-2 field, since it reads only the type
  (`CI_INTEGRATION.md`). In the re-dumps it is on 863 of 17,282 distinct rows (5%), 46 bytes
  each: about 0.8 MB on all of `Mathlib` at that rate, before compression. Not measured, and
  category theory, where `universe v u` is the rule, will raise it.
* **The class** *universe parameters reordered under the same name*, its own shape component
  *universe reorders* (`--expect universe-reorders`), listed, not flagged. Asked only of
  statements at T1 or T1s, where canonical positions correspond. Both orders are written in
  the head's names, with "(in the head's names)" when the base's own would read otherwise,
  or in the base's when the head is canonical. A new deprecation whose universes are
  reordered gets a note. A de-duplication with only binder permutations and universe reorders
  beside it keeps its shape.
* **The re-dump**, by a scratch batch calling `runPR.sh` with each recording's own base, the
  fork's cache for a case study, `semhash` for the case studies only, and `MATHLIB_CACHE_DIR`
  in scratch. 42 minutes, #44826's bors-batch head included (828 s). Every recorded row
  came back the same apart from `t`, `v` and `uo`, and every recorded `semhash` row the same.
  The fixtures were replaced whole. The case studies were pruned again from the full dumps:
  a reordered declaration whose hashes had not moved was pruned away before, as 3 of #40964's
  45 were.
* **What it changed.** 17 of the 20 recordings classify exactly as before, #45301 too, where
  `t` moved on 104 rows. #40964's 128 items became the 45 reorders and the docstring. Two
  fixtures each show one reorder that nothing had reported, both checked against the source
  and real: `LinearMap.pi_comp` in #45302, from `Type*`, and `reflectsColimits_of_natIso` in
  #44647, from `to_dual` (`FINDINGS.md`, *Moves rename universes*). `test_fixtures.py` pins
  both, and `Test40964` the new report. 238 tests.

Not done:

* ~~T2 still hides a de-generalisation~~ and ~~docstrings are still hashed untrimmed~~: both
  made the same day (*Universe changes*, below).
* `semantic_hash` still moves for universe reorders of the constants a type mentions, as for
  the `max` order: one upstream report for both. The comparator reads `st` only where `t`
  differs, and for proof changes, so it costs nothing now.
* The canonical order lists universes the type does not mention as declared, so reordering
  only those goes unseen.
* The demo page (`demo/demo.html`) was rebuilt with the re-dumped fixtures, but not
  republished.

## Universe changes (2026-11-10)

#40964's last two candidates, made the same day as *Universe order*, with every recording
dumped again. The user chose both, and to test the new class on a commit made for the purpose
on #40964's head rather than on a real PR or unit tests alone.

* **`te` and `nu`** (`apiFingerprint.lean`, `DESIGN.md`, *Hashing*). `te` hashes the type as
  `t` does with every universe level erased; `nu` counts the universe parameters, left out
  when 0. Both step-2 fields: they read only the type.
* **T4u, "statements changed only in their universes"** (`compareApi.py`, `DESIGN.md`,
  *Statement tiers*): the same `te` and another `t`. Asked after T1s and before T2, so it
  needs no `s`. Listed open with the statement changes (component `statement changes`), not
  flagged. The note is "2 universe parameters → 1", or "2 universe parameters, as before",
  with a diff when the printed types differ. A deprecation whose old name is T4u is flagged:
  "the old name's universes changed: …". It blocks a pure de-duplication.
* **Docstrings hashed trimmed**, `d` and `md`. Lean keeps the whitespace at a docstring's end
  on v4.35, and on v4.36 still in a Verso docstring (`set_option doc.verso true`, in many
  Mathlib files since #45466 on 2026-10-29); it trims a Markdown one. Found when recorded `d`
  moved on v4.36: 4 or 5 a side in each #45536 recording and 11 in each #45735 one, all in
  the 8 modules of theirs that use Verso.
* **The re-dump**, by the same scratch batch as *Universe order*, without `semhash` (its rows
  do not change): 25 minutes, 696 s of them #44826's bors-batch head. Every recorded row came
  back the same apart from `te`, `nu` and `d`: `d` moved for 404 recorded rows, 342 of them
  in the v4.35 recordings (#40964, #44239, #44452) and 62 the Verso rows above. No recording has a statement whose universes
  alone changed. Fixtures were replaced whole; case studies were pruned again from the full
  dumps with their recorded `semhash` files, and kept exactly their rows, but #40964 lost
  `Spec.topObj`, whose docstring no longer differs. Every report but #40964's regenerated
  byte for byte; it is now "Shape: universe reorders", the 45 alone.
* **`40964-degen`** (`data/case-studies/40964-degen/`): commit `154a08c5`, on #40964's head,
  made with git's plumbing and held by no ref; its patch is kept. `Iso.toContinuousLinearEquiv`
  in the ring's universe (2 → 1), `hom_smul` in successor universes (2, as before), both
  printing the same, and `coe_of` at `Type (v + 1)`, with a diff. All three T4u, and the
  definition's body changed. Before `te`, the first two were T2. Its index row has `-` for the
  PR, and `regenFixtures.sh` then links nothing. A first try, `e53f3a49`, did not build:
  `freeAdj`'s `simp` calls use the two `@[simp]` lemmas it changed (`DEVELOPING.md`, *Running a
  case study*).
* **Size.** On the fixtures' 6,109 declaration rows, `te` and `nu` add 34 bytes a row, 13
  gzipped: +38% without `s`, +23% with it, about 4.5 MB gzipped on all of `Mathlib`, not
  measured there (`CI_INTEGRATION.md`, *Step 2*). A 32-bit `te` would do.
* `Test40964` pins the new report, and `Test40964Degen` the test commit; 9 unit tests in
  `test_shapes.py`. 253 tests. The demo rebuilds unchanged.

Not done:

* **Which way a universe change goes.** Fewer universe parameters is how a de-generalisation
  usually reads, but `hom_smul` keeps its count, and `Type (max u v)` → `Type w` has fewer
  while each side is an instance of the other. Deciding it needs both sides' levels in the
  dump and level matching in the comparator; the payoff is a note such as "the module's
  universe `v` is now the ring's `u`". Worth it once a PR has T4u items among intended
  universe changes; none recorded does. The user asked about this and has not decided.
* A definition body changed only in its universes is not told apart (a `ve` would do it).
* A T4u is not paired with a new name holding the old statement, as T4 is (`moved_to`).

## The fifth case study: #45865 (2026-11-11)

#45865, "chore: rename lemmas about Subtype.val using subtypeVal", by grunweg, from a fork,
opened 2026-11-10 and approved by Multramate on 2026-11-11 ("LGTM otherwise"). Recorded at
`97d82f1` (the newest commit, whose Build succeeded) against `a6d0337`, on v4.36.0-rc2; 456 s.
The write-up is `data/case-studies/45865/README.md`; `Test45865` pins it. 274 tests.

* **One item, real, which nobody has mentioned:** the deprecated alias
  `LipschitzWith.subtype_val` is not `protected`, and the theorem was. The report says to
  write `protected alias`. All 75 deprecations are T1.
* **The PR's seven other mistakes were removed names**, which CI's diff of names showed and
  the author and the reviewer fixed from. `45865-dd66210` (2026-11-10 22:53, 7 items; names
  +68 −6) has 3 `to_dual` and 1 `to_additive` translations left without an alias, a rename by
  hand with none, and an alias written under a name that never existed. `45865-e9b576f`
  (2026-11-11 17:13, 2 items; +75 −1) is the commit the reviewer read, since force-pushed
  away, so it is fetched by its full hash: eight new aliases replaced an
  `@[to_dual (attr := simp)]` line. `Test45865AtDd66210` and `Test45865AtE9b576f` pin them.
* **The reviewer asked about something the report has only as "docstring reworded":**
  `alias Measurable.subtype_val`, a plain alias re-pointed at the new name and not deprecated.

**Posted:** the user posted `45865.md` on the PR at 21:04 UTC on 2026-11-11, by hand ("Looks
like there's one item left"), run at adomani's request. The write-ups and the commit message
of `9636eb1` said nothing was posted, which was so when they were written; `45865/README.md`
now says it was, and that the posted copy predates tier 2's changes. If the author fixes
the alias, re-run `caseStudy.sh 45865 WORKTREE OUTDIR` and record over `45865`, as #45735's
re-runs did; `Test45865.test_the_one_item` then changes.

### Made on 2026-11-11

From the README's *What it says about the tool*, the four the user agreed to that day, made
in this order. Each was checked by `regenFixtures.sh` over all 20 recordings: nothing changed
but what is listed. Every case study re-prunes to the same classification (`pruneDumps.py` on
the recorded dumps, into scratch), so none of them reads a row pruning drops. 284 tests.

1. **Items that are not plain renames are shown first, before the cut at 40.**
   `renderDelta.py`: `routine` is a deprecation whose note is "alias → X (new name)" and
   nothing more, with no flag; `lead` ranks flagged, then not routine, then routine, and
   `section` sorts by it before the cut; `by_module` puts each module where its first item
   is. An item of another class is never routine, so there only flagged items move. Reports
   that moved: #45735 (its 3 notes and their 3 modules now lead the 329), `45735-9b01678`
   (one item up within its module), `45865-dd66210` (`Dense.denseRange_subtype_val` now shown),
   and fixture #44647 (its flagged "docstring lost" leads its class). `Test45735` now has
   `test_notes_shown_first`; 2 unit tests in `test_render.py`.
2. **A plain alias re-pointed is a class of its own,** `alias-retargeted`, *aliases
   re-pointed*, next to *older deprecations re-pointed* and worded like it: "now alias of
   `Measurable.subtypeVal` (was of `Measurable.subtype_coe`, which this PR deprecates)".
   Listed, not flagged; its generated docstring change is left out. **Decided here, as the
   queue asked:** a class rather than a note, since a note under *docstrings changed* is where
   the reviewer did not look; and a shape component of its own, `alias changes`
   (`--expect alias-changes`), after `deprecations`, since a plain alias is not a deprecation,
   and a PR that only re-points one would otherwise read as "deprecations … nothing else
   changed". The wording follows its sibling rather than the queue's "alias of `X` → `Y`",
   so that the "which this PR deprecates" has somewhere to go. Exactly the two expected:
   `Measurable.subtype_val` in the three #45865 recordings and `spectrum.gelfand_formula` in
   the two #45536 ones, whose shapes gain `alias changes` and `doc` counts drop by 1.
   `Test45865.test_an_alias_re_pointed`; 2 unit tests in `test_shapes.py`.
3. **A rename with no alias names a misnamed new alias.** After the matching, each
   *renamed* item whose target a still-unmatched new deprecated name points at gets
   "; `M`, new and already deprecated, points there: was that meant to be this name?", with
   `M` in `refs`. Only `Dense.denseRange_val` at `45865-dd66210`. #45536's two at `72bf0a4` are
   *deprecated alias made under another name* and unchanged, and #45070's alias too. Which of
   the two classes such a pair lands in depends on which new name sorts first: the target
   here, the alias in #45536. Both name the alias, so it was left. 2 unit tests.
4. **A removed generated name says its source lost the attribute.** In the `removed` loop,
   when the base row has `g` and its `x` is in the head, not deprecated, with no `x` of its
   own there, and no new name is translated from it: "…; it was generated from `X`, which no
   longer has the translation attribute that made it". **One condition beyond the queue's:**
   `to_additive` records `x` only on the generated name, so the source's own `x` says nothing
   for it; a source that kept the attribute would translate to a new name, so that is
   checked. Every row read is kept by pruning (the source as this row's `x`, new names
   always). It names neither attribute, as `x` cannot tell. Only
   `Set.image_subtype_val_Iic_Ici` at `45865-e9b576f`; its source's "−simp" stays apart.
   4 unit tests.

After the four: the write-ups' quoted lines and *What it says about the tool* (#45865's
three, #45735's, #45536's), `FINDINGS.md`'s rows and `DESIGN.md` (*Change classes*,
*Rendering*), and `demo/demo.html` rebuilt (only #44647's section moved). The demo is not
republished: <https://claude.ai/artifact/CLUfszpbfj4DXUTxaHkwAi> still predates this and
earlier changes.

Left alone, on purpose: whether a lost attribute should be flagged (a deleted plain `@[simp]`
removes no name and is only listed; one example does not settle it); deprecated aliases of
translations not being translations of each other; and #45735's two candidates (*Candidates
for the comparator*, above), which this PR did not exercise.

## Environment

* **Toolchains** in `~/.elan`: v4.28.0, v4.29.0, v4.33.0-rc2, v4.34.0-rc2, v4.34.1,
  v4.35.0-rc3, v4.35.0-rc4 (installed on 2026-11-10 for #40964), v4.36.0-rc1, v4.36.0-rc2.
* **mathlib4 worktrees used by this work:**
  * `.worktrees/api-probe` at mathlib-ci's root (`/.worktrees/` is excluded there), detached.
    It had been removed after re-dumping every recording, and was made again on 2026-11-06 for
    #45735. Since 2026-11-11 it is at #45865's `e9b576f`, with that side's oleans for the
    203 modules the PR touches. The re-dump of 2026-11-10 (*Universe order*) left it at #45735's head `8624772`
    (v4.36.0-rc2), with that side's oleans, 5.6 GB. The second re-dump that day ended with
    `40964-degen` on v4.35, and it was put back at `8624772` with only the dumper's imports
    fetched again, so most of its oleans are not that commit's. `runPR.sh` runs `cache get`
    before each dump, so it is not affected; a dump by hand is (*Gotchas*). `runPR.sh`, `caseStudy.sh` and the
    `--entries` check reuse it. Before that day's re-dump it was at #40964's base with some of
    the head's oleans, which `--no-build` did not notice (`DEVELOPING.md`, *Gotchas*).
  * `.worktrees/fix-add-deprecations` in `../mathlib4`, on branch `fix-add-deprecations`
    (above). Source only, no `.lake`.
  * `.worktrees/api-jsonl-check`, which held the full olean cache for step 1's checks, no
    longer exists (gone by 2026-11-06).
  * `ci-tools`, detached at mathlib-ci `b286c7e`, for editing the Lean files
    (`DEVELOPING.md`).

  Remove each with `git -C ../mathlib4 worktree remove --force PATH`. Phase 1's
  `dedup-probe` worktree no longer exists.
* **`semantic_hash`** is checked out at `../semantic_hash`.
* **Disk:** 23 GB free after #45865's three runs on 2026-11-11, with `~/.cache/mathlib` at
  1.2 GB. 18 GB free after the second re-dump of 2026-11-10 (*Universe changes*), with
  `~/.cache/mathlib` at 0.5 GB, emptied by something outside this work; that batch's cache
  was in its session's scratch directory.
* **Local commits in `../mathlib4`** that no ref holds: `e53f3a49` and `154a08c5`, the two
  tries at `40964-degen` (*Universe changes*). Harmless, and `git gc` will drop them.
* 15 GB free after the first re-dump of 2026-11-10, with `~/.cache/mathlib` at 5.5 GB
  and untouched by it: the batch's own cache (2.3 GB) was in scratch, and is deleted. 4 to
  14 GB free earlier that day, from things outside this work. 10 GB free after #40964's case
  study on 2026-11-10 (14 GB before it), with `~/.cache/mathlib` at 5.1 GB. 31 GB free after #45735's second re-run on 2026-11-07, with
  `~/.cache/mathlib` at 4.5 GB; it varies with things outside this work (22 GB after the first re-run, 15 GB just
  before it). 31 GB free at the end
  of 2026-11-06; 5 to 11 GB that morning, with the cache at 11 GB.
* **`semhash` builds** that `caseStudy.sh` makes live in `~/.cache/mathlib-api-fingerprint/`,
  one per toolchain and hasher version: v4.35.0-rc4, v4.36.0-rc1 and v4.36.0-rc2 so far. Others were in
  scratch directories; rebuild with
  `semhash/build.sh TOOLCHAIN DEST`.
