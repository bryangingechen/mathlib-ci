# API fingerprints: status

Where the work stands, what is next, and the local environment. Keep it short: when an item is
done, give it a line in *Log* and put its detail where it belongs. The architecture plan is
in `ARCHITECTURE.md`, the pipeline and rollout in `CI_INTEGRATION.md`, how the prototype works
in `DESIGN.md`, the evidence in `FINDINGS.md`,
how to work on it in `DEVELOPING.md`, and each case study's story in its write-up,
`data/case-studies/PR/README.md`.

## Where it stands (2026-12-02)

* **Statements graded from the base's oleans** (2026-11-27, proposed): `OLEAN_PLAN.md`. An
  outside "constant checker" reads the merge base's oleans for only the changed modules, and
  grades each constant against the head's in the head's environment. That could replace 2b's
  hashes, `--pp` and `semhash` as the statement comparison. **P1 to P3 are done** on the
  laptop (2026-11-27, `OLEAN_PLAN.md`, *Results*): recall is complete on all six recordings,
  the noise is proofs (and one binder now named), T2 splits into instance paths, coercion swaps
  and changed dependencies by the checker's flags, and the base's archives come by name in
  under a second. Docstrings live in `.olean.server`, so the public hash does not select a
  docstring-only change. **P4 is done** on hosted runners (2026-11-27, *Cost on hosted
  runners*). A narrow or a wide PR's check took 6–20 s, building included, and would end inside
  `post_steps`'s slack. Every module selected took 2 to 3.3 minutes, in 7.4 GB at most.
  **The user decided** the same day to grade statements this way (*Answered by the user on
  2026-11-27*). **Next:** the line between Lean and Python, options (a) to (d) in *The
  decision*'s question 3, which may change PR 0 and 1a to 1c. Local diffs point to (d), and P5
  decides whether it is possible. **P5 is done** (2026-11-28, *The base view* and after) and
  found (d) possible. The base's environment imports from the head's build and the base's
  archives of the modules whose olean files differ. The dumper run on it gave all six
  recordings' base dumps, and on #44270 the real base's dump of all of `Mathlib`, every field
  but `src`. A guard by type (`oleancheck --guard`) withholds an extension whose entry type the
  PR changed, as #44270 changed the translations'. **The user chose (d)** on 2026-11-28
  (*Answered by the user on 2026-11-28*): rendering in Lean once its cost is measured, and PR 0
  held. `OLEAN_PLAN.md`, *Building, for (d)*, is the proposed order. **Its step 0 is done**
  (2026-11-28, *The renderer's cost*, and *on hosted runners*). A port of the Markdown
  rendering (`renderProbe/`) writes the Python's bytes on 111 renderings. On hosted runners it
  renders a 114 MB delta in 1.2–1.5 s, in 704 MB, from a 7.1 MB binary (2.0 MB gzipped) that
  links only glibc and builds reproducibly. A release asset of that size downloads in 0.25 s;
  a toolchain takes 14–19 s, cached or not. **Proposed:** the renderer is a release asset, its
  sha256 pinned beside mathlib-ci's commit, built from source only as a fallback. **Step 2,
  the tool with names only, is detailed** (2026-11-28, *Step 2 in detail*): one Lake
  package on a new branch from master. It imports both environments in one process and its
  features query them directly, with no rows, comparing only the selected modules'
  declarations. It is built in three commits: the renderer, reading both sides, then the
  engine with names. **Step 2 began** the same day, on the user's "Let's continue work on the
  plan", on `api-fingerprint/tool` (`.worktrees/api-tool`). **Its first commit is done**
  (`f006b93`; *The renderer, in the package*): `scripts/pr_summary/apidiff/`, whose
  `apidiff-render` writes the Python's bytes on 323 renderings (the 35 recordings, five made
  deltas and three of all of `Mathlib`), reads the delta as untrusted, and passes `lake test`
  at every recording's toolchain. **Its second commit is done** (`73ed210`; *Reading both
  sides*): `apidiff index` writes a commit's index, and `apidiff run` selects the base's
  modules whose olean files differ, fetches and checks their archives, and imports the head
  and the base view. On the six probed recordings it selects exactly what `baseview.py`
  listed, and on the laptop it imports both sides in 28–50 s and about 6 GB. **Its third
  commit is done** (`af04b6e`; *The engine, names and the delta*), and with it step 2: `apidiff
  run` compares both sides with names and writes the delta, and `apidiff explain` says what
  each side says of a name. Its deltas are the core's Python's bytes on two small projects that
  reach every names class, on the six recordings on all of `Mathlib`, and on #44270 at
  v4.35.0-rc3, comparing the selected modules and every module alike. The Python read full
  dumps of both sides, since the recordings' own cover only the touched modules; the other 29
  recordings were not counted for archives. On the laptop a side's selected declarations read
  in about half a second and the analysis takes under 0.1 s; the imports are still the cost.
  **Next,** for the user to choose: the plan's step 1, master's index of olean hashes, proposed
  for Cache (about 380–430 KB a commit compressed; question 4) or one of its stand-ins; or step
  3, the wiring, the first visible step, which also times the tool on hosted runners and needs
  the renderer's release, left for later (the user, 2026-11-28).
* **The tool's first case study** (2026-12-01, the user's "Let's try running a case study with
  the new code"): #46828, which deletes deprecated declarations, open, from a fork
  (`data/case-studies/46828/README.md`). `apidiff run` selects 161 modules and finds 518
  removals, 11 of them folded, and 1 `congr_simp`: CI's +0 −519. Its deltas, on the selected
  modules and on every module, are the core's Python's bytes on full dumps of both sides. By
  hand, 510 of the 518 were deprecated; the other 8 are the 2 lemmas the description names and
  6 that `@[simps!]` made for two deprecated equivalences, which never carried `deprecated`. The
  base's index came from a full `cache get` of the base, since master publishes none. **The
  prototype, run on the user's request the same day, flags exactly those 8**, and lists the 510
  with their dates and targets. Its 2 definition bodies changed, `Ring.proveLE` and `proveLT`,
  are noise new to the recordings: `unreachable!`'s message holds its source line, which the
  PR moved. Recorded, and pinned by `Test46828`. Neither report is posted on the PR, where a
  reviewer asked for the prototype's. **Before the tool's statements PR** (item 6, the user,
  2026-12-02), this and the hasher's other choices are gone over with the user.
* **The tool's second case study** (2026-12-02, the user's "Can we run a case study on
  #46853?", after a reviewer asked on the PR for the new diff): #46853, which generalises
  derivatives to topological vector spaces, open, from a fork
  (`data/case-studies/46853/README.md`). CI's diff, the tool (names only) and steps 2a and 2b
  all say nothing changed, truly: no name did. The prototype lists **67 statements changed, 48
  of them with no line of the diff on them**, since the PR moves `end TVS` and its `variable`
  lines 218 lines down. Each replaces `[NormedAddCommGroup F] [NormedSpace 𝕜 F]` with weaker
  classes, conclusion and explicit arguments unchanged: checked by hand, as the report does
  not say it, and the class for hypotheses removed would take none of them. Also 1 instance
  reorder and 10 proofs that use the 67. The comment's cap leaves `Linear`'s 12 unnamed.
  Recorded, and pinned by `Test46853`. Neither report is posted on the PR.
* **The architecture plan** is `ARCHITECTURE.md`, written 2026-11-19 from the discussion of
  #99 with its reviewer and with the user. Steps 2 to 5 are to be rebuilt on it:
  * three stages, dump, analysis and rendering, meeting in versioned files;
  * a file per process, not per field;
  * analysis as Explain, which matches names into links, then Compare;
  * features as the unit of code.

  The user is happy to have #99 and #101 closed or reworked completely if that makes the
  architecture easier to understand. **The probe** (item 0) holds, on 14 small roots and on
  all of `Mathlib` on hosted runners (2026-11-19). The core's fields can be read by a compiled
  executable, and the project script can import the core's package. **PR 1, the core, is
  built** on `api-fingerprint/core`: its dump, analysis and rendering halves, and a weekly
  smoke check of `dump.sh`. Its dump equals #99's on all of `Mathlib` at names' fields, on
  v4.37.0-rc1. **PR 1 is to be split** (the user, 2026-11-21). First comes PR 0, which
  rebuilds master's live code on the architecture with no visible change. Then mathlib4
  switches to `dump.sh`, and three small PRs, 1a to 1c, add the rest of names and the new
  comment. `ARCHITECTURE.md`, *The rework, in order*, has the plan in detail. **PR 0 is
  built** (2026-11-21) on `api-fingerprint/refactor`, local, in three commits: its dump is
  the same bytes as master's on all of `Mathlib`, and `declsDiff.py`'s outputs are the same
  bytes on all 35 recordings (`refactorCheck.py`). On hosted runners (2026-11-24) `dump.sh`
  is 1.1–2.7 s faster than master's dumper, with the same bytes, and `declsDiff.py` 0.6–0.8 s
  slower and 16 MB larger, with the same outputs. A draft description is in
  `PR0_DESCRIPTION.md`, for the user to rewrite. **PR 0 is held** (the user, 2026-11-28),
  since (d) replaces its Python; it opens only if (d) stalls. 1a to 1c are ported into the Lean
  tool rather than opened (`OLEAN_PLAN.md`, *Building, for (d)*). Items 1, 1b and 2 below describe the code the rework ports and the PRs
  it replaces. Their own next steps (#99's review, 2b's PR, #101 marked ready, the renderer's
  PR) wait on the plan.
* **Rollout step 1** is done: merged in mathlib-ci as `42b31a4` (#98), and its mathlib4 half,
  #45710, as `7b1df80a1fe` on 2026-11-11, which moves the `get-mathlib-ci` pin to `42b31a4` and
  switches both workflows to the dump directory.
* **Step 2** is planned in two halves, split at the structural hashes (decided 2026-11-11;
  `CI_INTEGRATION.md`, *Step 2*): 2a, every `--entries` field but `t`, `te`, `nu`, `uo` and
  `v`, then 2b with the hasher. Four mathlib-ci PRs: 2a's dumper, the comparator, the renderer
  and wiring, and 2b's dumper. Definition bodies changed, and the first deprecation check where
  `te` differs, wait for step 4; the user chose that "to keep the reviewing surface smaller".
  The dumper branch is split (tier 1): 2a on `api-fingerprint/dumper`, 2b stacked on it on
  `api-fingerprint/hasher`, both pushed to mathlib-ci and measured on hosted runners on
  2026-11-12. 2a fits in `post_steps`'s slack; 2b makes it 2 to 5 minutes longer. 2a's PR
  is mathlib-ci #99, opened 2026-11-12, reviewed, and four fixes pushed (`4fa379f`,
  `099bcb0`); the prototype's dumper and comparator match it. `mt`, which declarations are
  `meta`, pushed to it 2026-11-17 (`6d4d41a`; item 1).
  Those fixes are on 2b's branch too (2026-11-15), and the hasher is profiled: it is slow
  because it is interpreted. The hasher is built as an executable the dumper joins
  (`13bb27e`, since rewritten into `e7b471d`, now `0d29ef5`): 14 to 23 s over 2a on hosted runners, byte
  for byte 2b's dump.
  **Decided** 2026-11-15: 2b ships that way, with the hasher a separate compiled executable
  and with `v`; `api-fingerprint/hasher` is rewritten so, one commit on #99's tip (`0d29ef5`
  on `6d4d41a`, pushed 2026-11-17). Its PR waits for #99 to merge.
  **The comparator's 2a half** is mathlib-ci #101, a draft opened 2026-11-15 with #99's
  branch as its base (`api-fingerprint/comparator` at `b1cfa4b`): on every recording it
  classifies as the prototype does at 2a, it lists a change of kind and of `meta`, and on hosted runners it
  takes 4 to 5 s and 546 MB on two dumps of all of `Mathlib`. When #99 merges it is
  retargeted to master and marked ready. **Next:** the user's read of it (item 2).
  `4d7de0d`, new names already deprecated, and `86396cc`, the pairing by last component,
  pushed 2026-11-18, and its description brought up to date. `b1cfa4b`, the `protected`
  warning saying where the word goes, pushed 2026-11-20 with the user's yes.
  The `dsimp` bug #45277 showed is fixed in the prototype and on #101's branch, as
  `c4bb0b8`, pushed 2026-11-16 (`690bfbe` since the rebase onto `mt`).
* **The prototype** is on `prototype/api-fingerprint`, local, with no upstream: 14 fixtures,
  23 case-study recordings of 16 PRs, 498 tests. `demo/demo.html` is current; the published
  copy, <https://claude.ai/artifact/CLUfszpbfj4DXUTxaHkwAi>, predates most comparator changes.
* **`add_deprecations.sh`:** fixes for the bugs #45735 showed are on a local mathlib4 branch,
  not pushed (tier 3), rebased onto master 2026-11-18 (item 3).

## Answered by the user on 2026-11-28

Question 3 of `OLEAN_PLAN.md`, *The decision*, asked as three questions (*The answer* there):
* **(d): one Lean tool, from the oleans.** It explains and compares the head's environment and
  the base view in `post_steps`, and runs locally with only what Cache serves. Master publishes
  an index, not a dump.
* **Rendering in Lean, measured first.** The posting workflow runs a binary that mathlib-ci
  builds, once its size and setup time on hosted runners are known.
* **PR 0 is held.** Its branch is kept, and it opens only if (d) stalls.

## Answered by the user on 2026-11-27

After the olean probe (`OLEAN_PLAN.md`, *The decision*, which has each answer in full):
* **Statements are graded from the base's oleans,** in place of 2b's hashes, `--pp` and
  `semhash`.
* **No grade is called cosmetic.** The checker's results are read as facts about each part of
  a declaration, as the declaration diff was looked at before (the user confirmed this
  reading).
* **The line between Lean and Python is open.** The user asked for every option first, and
  named one: Explain and rendering in Lean, in the posting workflow. Four are written up, (a)
  to (d). The user wants diffs that can run locally, with a Lean analysis tool reused there.
  That points to (d): one Lean tool that needs only what Cache serves publicly, if P5 shows the
  base's extension entries can be decoded. **P5 found (d) possible** (*Where it stands*).
* **Attributes and docstrings:** the user asked whether Cache's uploads hold them, or could.
  They do: each archive holds all three olean files and their hashes. What is missing is an
  index of those hashes per master commit. **Proposed:** Cache publishes it. Measured on
  `5f78f9ce46f`: 949 KB raw, 426 KB gzipped, 377 KB with zstd, for 8,729 modules.
* **The bump path** is planned, and not built now.
* **2b's hasher branch is kept,** for the bump path and related tooling. #99 and #101 can be
  closed at any time.
* **No cap** on the modules checked; the rendering must handle a huge diff.
* **The remote branches stay:** `ci-dev/api-olean-timing`, `ci-dev/api-refactor-timing`.

## Answered by the user on 2026-11-21

* **PR 1 is split.** The user asked whether PR 1 could be split into a PR 0 that changes
  neither the data dumped, nor what is compared, nor the comment, and only refactors the
  existing code to fit the architecture, with scaffolding for the rest. The answer proposed:
  * PR 0 replaces master's live code rather than sitting unwired beside it;
  * it is checked as the same bytes as master's dump and outputs, with `tests/decls_diff`'s
    assertions unchanged.

  The user said yes, and asked for the plan in detail, with the building left to later
  sessions. The plan is `ARCHITECTURE.md`, *The rework, in order*. Its detail is
  **proposed** (question 8 there): what PR 0 holds, the switch, and 1a to 1c.

## Answered by the user on 2026-11-19

* **After the probe on small roots** (item 0), three of the plan's open questions:
  * the entry point is `dump.sh` in mathlib-ci, with a one-time mathlib4 change;
  * `d` goes to version 2, with `dg`;
  * the code is laid out as mirrored trees.

  And the probe on all of `Mathlib` runs on hosted runners, from a pushed `ci-dev/…` branch.
* **Rework the architecture** (from a discussion of #99 with its reviewer): the core as
  scaffolding joining separate components, for configurability, for projects other than
  Mathlib, and for running locally. #99 and #101 may be closed or reworked completely if that
  makes the final architecture easier to understand.
* **Agreed in discussion:**
  * three stages;
  * a file per process, after the measurement (`FINDINGS.md`, *Fields spread over several
    files*);
  * the feature as the unit of code, with dump, analysis and rendering parts, in place of the
    user's first idea of a module per field;
  * analysis as Explain then Compare, joined by links.
* **Written up** as `ARCHITECTURE.md`. The implementation is for a later session, with
  everything ready for handoff (*Starting the implementation* there). Its open questions,
  for the user, are listed under *Decisions and open questions*.
* **The headline when only some fields are compared** (item 0). At names' fields the
  prototype's said "329 new declarations; nothing existing changed" of #45735, which deprecated
  329 names. The answer: a `[coverage]` table in the profile names what a headline vouches
  for and the fields each needs. Where fewer were compared than not, the headline says which
  were ("only names, modules and kinds are compared"); otherwise, which were not. At every
  field it reads as the prototype's.

## Answered by the user on 2026-11-15, and what is still open

The detail is under the items below.

* **2b** (item 1b): `v` ships in it; its branch is rewritten so that the hasher is only ever
  the executable; `build_template.yml` runs the hasher and then the dumper; its PR opens
  after #99 merges.
* **The comparator** (item 2): a deprecated alias renamed is paired by target alone at 2a;
  the PR is to be as small as is reasonable, unless that makes later additions harder, so it
  leaves out what step 2 cannot run and is split at `t`; "removed or renamed", the
  `protected` warning writing the whole line (reversed 2026-11-20, item 4), and a deprecation
  that gains `protected` left a note, as proposed. Descriptions should be easy to understand;
  a link to a document with fuller explanations is a last resort.
* **A dry-run branch may be pushed** to time the comparator on hosted runners, named
  `ci-dev/…`.
* **#99's review:** the user is in contact with the reviewer by Zulip DM. Nothing to do here.

* **A deprecation dated before its target existed** is left out of the comparator PR
  (item 5): it only means the alias is cleaned up early, and it needs the PR's creation date.
* **2b keeps a T4 whose old statement a new name states exactly**, and flags it (item 2).
* **mathlib-ci's `hasher-profile` and `hasher-exe-timing`** are deleted there (2026-11-15):
  `FINDINGS.md` names their runs. Since deleted locally too (below).

Answered later on 2026-11-15, the questions at the end of the session before:

* **The shipped half's differences from the prototype** (item 2): checked removals and
  type-checked values, yes; no headline or Markdown until the renderer, yes. "De-duplication
  undone" read as confusing ("why is hand-writing a previously auto-generated declaration
  called de-duplication?"): the shipped classes are renamed `now-generated` and
  `now-hand-written`, "were hand-written, now generated by an attribute" and the reverse,
  shape components "now generated" and "now hand-written" (`c6c4697`), **for the user to
  confirm**. The fields `Item` leaves out (`tier`, `detail`, `old_stmt_at`, `COUNT_WORDS`):
  the user asked for detail, given in the session; **not yet confirmed**.
* **`a` compared across versions** moves to the PR that first bumps `a`: yes.
* **A change of kind** is listed, not flagged. What Lean made for the old or new kind is
  left out of the comment entirely, "since there's nothing reviewers would point out", and
  kept for a full report: the JSON's `made_by_lean`. Made before the user's read (`04bfc2d`).
* **A draft PR on #99's branch** once that was in: opened as #101.
* **Clean up what will not be used again**: done (*Log*, 2026-11-15).

## To do, in order

Agreed with the user on 2026-11-11, and rewritten the same day for step 2's plan and again
for its split. **Proposed**
marks an answer shown and not objected to, which is not the same as decided: confirm it
before making it. Commit each item when it is done, with this file updated in the same commit
(`DEVELOPING.md`, *Committing*).

**0. The architecture plan** (`ARCHITECTURE.md`, 2026-11-19).
* **The probe: both hold, on 14 small roots and on all of `Mathlib`** (2026-11-19;
  `FINDINGS.md`, *The core compiled, and a project script that imports it*; `coreProbe/`). It
  asked two things:
  * (a) whether a compiled executable reads the Lean-core extensions' entries as #99's
    `lean --run` dumper does;
  * (b) whether a `lean --run` script can import the core package's modules.

  The core's executable and a project script that imports its module wrote #99's dump row for
  row, once merged by name, with `d` read as empty where `dg` is true. Every field was
  exercised, `rs` included. On all of `Mathlib`, on three hosted runners (run 44593787339,
  from `ci-dev/api-arch-probe`, pushed with the user's yes), the two at once took 20–26 s,
  against 26–36 s for #99's dumper.
* **Reported to the user,** 2026-11-19. Three of the plan's open questions are answered
  (above, *Answered by the user on 2026-11-19*). Still open: the core as a Lake package,
  which the probe supports; the order of PRs; comparers on `renamed` links; what a port
  changes.
* **PR 1, the core: built** on `api-fingerprint/core`, from master `b712eb8`, in
  `.worktrees/api-core`. Not pushed.
  * **The dump half: done**, `2c36934`. It adds the `apidump/` package, with
    `ApiDump.Core` (the framework) and `ApiDump.Names` (`k`, `m`, `rs`, `l`, `src`).
    `apidumpMathlib.lean` writes `imports.json` and a header-only `api.mathlib.jsonl`, and
    `dump.sh` builds the package and runs both processes at once. On 14 roots at
    `724f52a7e07`, its files merged equal #99's rows on those fields, and `imports.json` is
    the same bytes. `dumpPortCheck.py` checks this, and serves each later feature's port.
    The test dump is recorded in `tests/apidiff/data/order-bounds-basic/`.
  * **The analysis half: done**, `01e57c0`: `apidiff/`, with the reader merging files, the
    feature API, the engine's phases, the delta as JSON, and the names feature ported from
    #101. There is also a phrasebook for names' notes, `python3 -m apidiff compare`, and 30
    tests (`tests/apidiff`, with its workflow). On all 31 recordings at names' fields it gives
    #101's items, notes, refs, folded names and shape (`enginePortCheck.py`, 2,471 items).
    The relations' fold engine is left for translations, its first user.
  * **The rendering: done**, `8b218f9`. It reads the delta's JSON alone (`render/view.py`),
    with the styles `list`, `by-module-pair` and `noise`, the link builder, Markdown and text,
    and the headline with the coverage the user chose (*Answered by the user on 2026-11-19*).
    The delta now carries count words, `coverage` in place of `gaps`, and each module's sides
    and whether its file is in the diff. The CLI gained `render` and `explain`. On all 31
    recordings at names' fields its Markdown equals `renderDelta.py`'s, once the prototype's
    is given three decided changes (`renderPortCheck.py`, `DECIDED` and `UNFLAGGED`):
    * the headline's coverage;
    * #101's titles, with no "without deprecation" before `dep` and `rs` are compared;
    * #101's removals, unflagged until then.

    It is also equal with the link limit lowered, which takes the modules-only path.
  * **The smoke check: done**, `608d6f1`, `.github/workflows/apidump_smoke_check.yml`. It
    replaces #99's. It runs `dump.sh` on the test dump's two roots in mathlib4 master, weekly
    and on every change to the dump. It fails on a process failing or warning, on a header
    that is not the recorded test dump's, and on a dump the reader cannot use or reads only in
    part. The oleans it fetches are read from the Mathlib script's `import` lines. Its steps
    were run by hand on mathlib4 `5f78f9ce46f` and pass; its check fails as it should on
    broken copies of the test dump. Failures post to Zulip, in "API dump smoke check
    failure".
  * **All of `Mathlib` through `dumpPortCheck.py`: the same** (2026-11-20; `FINDINGS.md`,
    *The core compiled, and a project script that imports it*). At mathlib4 `5f78f9ce46f`
    (v4.37.0-rc1), the merged files equal #99's dump on names' fields, on 374,748 rows, and
    `imports.json` is the same bytes. Neither warned.
  * **Not to be opened as it is: split** (the user, 2026-11-21; *Answered by the user on
    2026-11-21*). The branch stays local, as what PR 0 and 1a to 1c are cut from.
  * **Still open for the user** (`ARCHITECTURE.md`, *Decisions and open questions*):
    * the core as a Lake package (question 2);
    * what happens to #99 and #101 (question 4);
    * the split's detail (question 8).

    `run` in the CLI, which dumps each side, comes after CI
    (`ARCHITECTURE.md`, *Running it locally*).
  * **Left for the features that need them:** the `grouped-by-note` and `diffs` styles, the
    copies and `dsimp` decorations, the headlines of the other shapes, the "theorem proofs"
    coverage's sentence ("and no proof term either"), and the warning box's sentences, which
    come from findings. The `routine` flag is read from an item's data, for deprecations to
    set. "receives 1 moved declarations" is the prototype's and #101's slip, kept for the
    port; the phrasebook can fix it in one line.
  * **Tested on v4.37.0-rc1,** which mathlib4 master is on since 2026-11-19 18:29 UTC, by the
    run on all of `Mathlib` above. The probe and the dump half were first checked on
    v4.36.0-rc2 and v4.36.0.
* **PR 0, the refactor: built** (2026-11-21) on `api-fingerprint/refactor`, from master
  `b712eb8`, in `.worktrees/api-refactor`. Not pushed. `ARCHITECTURE.md`, *PR 0 as built*,
  lists what it holds and the choices made in building it.
  * **The dump half,** `71e4993`: the package writing `k` and `m`, `apidumpMathlib.lean`
    writing `imports.json`, `dump.sh`, and the smoke check comparing the two dumpers. On all
    of `Mathlib` at mathlib4 `5f78f9ce46f`, `dump.sh` and `dumpReasonableDecls.lean
    --out-dir` write `api.jsonl` and `imports.json` as the same bytes; at `079459b1486`,
    `dump.sh` writes the test dump's `api.jsonl` unchanged. The smoke check's steps, run by
    hand, pass, and fail on three broken copies.
  * **The analysis,** `8ca32e2`: the reader with `decls.txt`, the core, names with `removed`
    and `added`, the delta with `names`, and `compare`. The test dump moves to
    `tests/apidiff/data/`.
  * **The wrapper,** `c758698`: `render/namesdiff.py`, `render/view.py`, `declsDiff.py` over
    `apidiff`, `apiDump.py` deleted and its tests moved. `tests/decls_diff`'s assertions are
    unchanged. 171 tests pass.
  * **Checked** by `refactorCheck.py` (this directory): on all 35 recordings, on four layouts
    of the dump directories, with and without `--with-heading`, and on seven edge cases,
    master's `declsDiff.py` and PR 0's write the same files, exit codes and messages, byte
    for byte: 294 runs of each. It finds four recordings differing when the cap is lowered.
  * **Time and memory, locally only** (Python 3.15): on two dumps of all of `Mathlib`,
    `declsDiff.py` 1.8 s and 476 MB, against master's 1.1 s and 409 MB. `dump.sh` 120 s
    against 127 s on all of `Mathlib`, on a laptop, so not a measure of CI.
  * **On hosted runners: done** (2026-11-24; `FINDINGS.md`, *PR 0 on hosted runners*). This
    was run 45502337503, from `ci-dev/api-refactor-timing` (`432da53`), pushed with the
    user's yes, on mathlib4 master `aad247f928b`, on three runners.
    * `dump.sh` took 15.9–19.9 s, the core's build from nothing (2.7–3.0 s) included.
      master's dumper took 17.4–22.2 s. The two wrote the same bytes on every runner.
    * `declsDiff.py` took 2.1–2.5 s and 402–404 MB, against master's 1.5–1.8 s and 387 MB,
      with the same outputs on three pairs, the largest +2,777 −70.
    * Not measured: `dump.sh`'s two processes beside `post_steps`' other checks. The switch's
      mathlib4 PR measures that.
  * **Python.** The action runs the runner's `python3`. On ubuntu-latest that is now
    ubuntu-26.04's Python 3.14.4. The 171 tests also pass on Python 3.12 (2026-11-24).
  * **The description: drafted** (2026-11-24) as `PR0_DESCRIPTION.md`, which the user will
    rewrite before it opens. It follows #99's style, and says in a line each what the
    unused phases and slots are for. One placeholder is left: what to say about #99 and #101
    (`ARCHITECTURE.md`, question 4).
  * **Held** (the user, 2026-11-28): not opened, since (d) replaces its Python. The branch
    is kept, and opens only if (d) stalls. The switch is not made, and 1a to 1c's content goes
    into the Lean tool (`OLEAN_PLAN.md`, *Building, for (d)*).

The probe, PR 1 and PR 0 are built; the switch, 1a to 1c, the wiring and the features are
not. Until the plan is agreed,
items 1, 1b and 2 are kept as they are: their code is what the rework ports, and their
branches are what each port is checked against.

**1. Step 2a's dumper PR: mathlib-ci #99**, opened 2026-11-12. The reasons are in
`CI_INTEGRATION.md`, *Step 2*.

* **2a's dumper is on mathlib-ci's `api-fingerprint/dumper`**, pushed 2026-11-12, and in
  `.worktrees/api-dumper`, split from the branch with every field on 2026-11-12: `135d301`,
  2a's fields in `dumpReasonableDecls.lean` at version 1, empty values left out
  (`apiDump.EMPTY`, `apiDump.value`), an extension read as empty leaving its fields out of the
  header; `807c388`, a weekly smoke check against mathlib4 master; and `95abf9e`, an alias's
  generated docstring left out of `d`. 117 tests. The test dump, recorded at `079459b1486`, is
  byte for byte the full dumper's with `t`, `te`, `v`, `nu` and `uo` deleted, at both
  `135d301` and `95abf9e`, and on `Order.Bounds.Basic` every field agrees with the
  prototype's `--entries` dump. mathlib-ci's master is still `42b31a4`, and mathlib4's
  toolchain still v4.36.0-rc2.
* **Measured** 2026-11-12 (`FINDINGS.md`, *Steps 2a and 2b, split*, and *Where the dump's
  time lands in CI*). On hosted runners 2a's dump took 28–41 s, against step 1's 22–31 s, and
  finished inside `post_steps`'s other checks every time, so `post_steps` took no longer.
  5.8 MB gzipped against 2.7 MB; `declsDiff.py` 512 MB against 411 MB. On all of `Mathlib`,
  each split dump is the full one with the fields it lacks deleted, byte for byte.
* **Decided** 2026-11-12: an extension read as empty leaves its fields out of the header
  (`CI_INTEGRATION.md`, *Step 2*).
* **Opened as #99** on 2026-11-12. mathlib4's half is the pin move alone, which
  `update_dependencies.yml` makes every week; nothing to open there. The dry-run branches stay
  until review is done (below, *Environment*).
* **Reviewed** 2026-11-12, and the review checked against real dumps: `REVIEW_99.md` has the
  review as received, what held up, and what was changed. The user agreed four fixes, pushed to
  #99 as `4fa379f`: `x` directional, from the order of `to_dual`'s entries checked against
  `g`; a constructor or structure field takes its type's `g`; `l` and `src` out of
  `comparable_fields`; `Mathlib.Order.Defs.PartialOrder` added to the test dump's roots. Then
  `099bcb0`: the check against `g` looks only at pairs of public declarations. No reply on the
  PR; the user and the reviewer are in contact by Zulip DM (2026-11-15). Carried onto `api-fingerprint/hasher` on 2026-11-15 (item 1b).
* **`meta` goes into #99. Decided** 2026-11-17, since it fits and is small: mathlib-ci #83
  (Kim Morrison's, opened 2026-10-02, no reviews, conflicting with master since #98) writes
  the `meta` declarations to a file of their own and diffs the names on both sides. As a
  field of the dump it is a read of an environment extension, so 2a's by the rule that split
  2a from 2b; it needs no mathlib4 change and no second artifact; the header gate stands in
  for #83's "the reference build has no `meta` dump"; and a declaration renamed and made
  `meta` at once is seen. Checked 2026-11-17 on `.worktrees/api-probe`: `isMarkedMeta` is a
  tag extension read per module, and on three modules `loadExts := false` and `true` find the
  same 61 declarations. All of `Mathlib` is `module` files (8,685 of 8,685), so the marking
  changes only when someone changes it. The plan:
  * **#99: pushed** 2026-11-17 as `6d4d41a`, with the user's yes, and a line for `mt` added
    to its description; neither the commit nor the description names #83, so nothing was
    posted there. `("mt", 1)` in `apiFields`, `flag "mt" (isMarkedMeta env n)` in `declRow`,
    its row in *The API dump*, `"mt": False` in `apiDump.EMPTY`. Not in `fieldsFedBy`: like
    `p`, it is Lean's own accessor, not a fold of entries that could read as empty, which
    *Extensions read as empty* now says; the smoke check's header test covers it unchanged.
    No new root after all: `syntax`, `notation` and `macro` make `meta` parsers, and the
    test dump has three (`tacticBddDefault`, `«term_⋖_»`, `«term_⩿_»`). Re-recorded at
    `724f52a7e07`: otherwise byte for byte as before. 120 tests. On all of `Mathlib` there,
    5,978 of 362,288 declarations have `mt` (#83 counted 5,806 of 357,509 on its October
    master): 4,849 `def`, 468 `ctor`, 333 `opaq`, 297 `ind` and 31 `thm` (Prop-valued
    instances in `meta section`s), 4,117 of them under `Mathlib.Tactic`. Every other row is
    unchanged; 5.79 MB gzipped becomes 5.80 MB; the dump took 162 s against 160 s on the
    laptop.
  * **Stacked branches: done** 2026-11-17. `api-fingerprint/hasher` rebased onto `6d4d41a`
    as `0d29ef5` and force-pushed (no PR; the user's yes). Its test dump re-recorded at
    `724f52a7e07`: with `t`, `te`, `v`, `nu` and `uo` deleted it is 2a's row for row, without
    `--hashes` the dumper writes 2a's byte for byte, and with `mt` deleted it is `e7b471d`'s.
    The rebased commit no longer re-wraps `apiFields`. `api-fingerprint/comparator` rebased
    with no conflict.
  * **#101: made and pushed** 2026-11-17 as `02b34c0`, the proposal as the user chose it: a
    class `meta`, "`meta` changed", whose items read "now `meta`" or "no longer `meta`",
    listed and never flagged, shape component "`meta` changes", gated by the headers like
    every field. On the test dump with `mt` taken out of its rows, the three parsers read
    "now `meta`"; against the test dump from before `mt`, nothing. 112 tests;
    `shippedCheck.py` the same on every recording. #101's description names the class and
    its test count is corrected (it said 107).
  * **The prototype: done** 2026-11-17. `mt` in `apiFingerprint.lean`, written only when
    true; in `entriesCheck/`, a `meta def` and a `syntax` parser, both `meta` either way, 43
    rows identical; the same class in `compareApi.py`, counted "`meta` change", `--expect`
    key `meta-changes`; `mt` among `stepSplit.py`'s 2a fields; `DESIGN.md`,
    `CI_INTEGRATION.md` and `FINDINGS.md`. The recordings have no `mt`, so it reads as
    unchanged: `regenFixtures.sh`, `stepSplit.py`'s output and `shippedCheck.py` are as
    before. 373 tests.
  * **For the user:** telling #99's reviewer, and Kim on #83, which `mt` replaces.

**1b. Before step 2b's dumper PR.**

* **2b's dumper is on `api-fingerprint/hasher`**, in `.worktrees/api-hasher`: one commit,
  `0d29ef5`, on #99's `6d4d41a`: rewritten and pushed 2026-11-15 as `e7b471d`, on `099bcb0`,
  and rebased for `mt` and pushed 2026-11-17. It has `t`, `te`, `nu`,
  `uo` and `v`, with the hasher only ever the executable (below, *Built*). 120 tests.
  **Decided** 2026-11-15: `v` ships in 2b; the branch is rewritten so; mathlib4's
  `build_template.yml` runs the hasher and then the dumper, one after the other, and at once
  only if the slack shrinks; the PR opens after #99 merges. Its tree was `13bb27e`'s until `mt`, the branch
  `api-fingerprint/hasher-exe`, deleted 2026-11-15. The branch before the 2a/2b split is
  kept locally as `api-fingerprint/dumper-full` at `de71b29`, where the 2026-11-11
  measurements were made; kept for now (the user, 2026-11-12).
* **Measured** on the laptop and on hosted runners (`FINDINGS.md`, *Steps 2a and 2b, split*):
  on the runner the dump took 200–329 s without `v` and 329–406 s with it, and `post_steps`
  waited 2 to 4 minutes for it without `v`, 4 to 5 with it, on every run: the hasher is 3 to
  5 times too slow to fit. On the laptop, 155–169 s and 198 s; the 409 s of 2026-11-11 was
  under memory pressure, and step 1's dump took 21–40 s this time against 188 s. The prologue,
  `canonicalArgOrders`, and the hasher are made fast there, byte-identical;
  `apiFingerprint.lean` keeps the naive versions. `l` and `src` ship in 2a (decided
  2026-11-11): `l` costs no measurable time and 1.1 MB gzipped (its 25 s in the timing was
  first-touch cost the walk pays anyway), `src` about 5 s and 0.1 MB.
* **Profiled** 2026-11-15 on hosted runners (`FINDINGS.md`, *Why the hasher is slow: it is
  interpreted*): the dumper runs under `lean --run`, and the hasher compiled is 13 to 18 times
  as fast, 10 to 17 s for types and values on all of `Mathlib` against 163 to 302 s. Level
  normalisation, the proof-erasure lookup and the memo's scope are each worth under 10%.
  The profile was `api-fingerprint/hasher-profile` (`c4a875a`), deleted from mathlib-ci and
  then locally on 2026-11-15.
* **Built** 2026-11-15, the first way below (`FINDINGS.md`, *The hasher as an executable*):
  `api-fingerprint/hasher-exe` at `13bb27e`, stacked on `api-fingerprint/hasher`, in
  `.worktrees/api-hasher`, and since rewritten into it. `scripts/pr_summary/apiHasher` is the package, built with
  `lake --dir` from the mathlib checkout, so no `lean-toolchain` is copied; the dumper joins
  with `--hashes FILE`, stops unless the rows are for its names in its order, takes the five
  fields' versions from the hasher's header, and without `--hashes` writes 2a's dump. The
  test dump is unchanged; 120 tests. On hosted runners the hasher takes 15–20 s and the
  dumper 2–4 s more than 2a's, 44–63 s in all against 2a's 26–40 s, inside the 70 s. Open:
  * mathlib4's half is then more than the pin: `build_template.yml` builds and runs the
    hasher before the dumper (**decided** 2026-11-15). Running the two at once costs nothing
    over 2a, but the dumper would have to wait for the file or start the hasher itself;
  * for step 4, `semhash` writes rows of the same shape: `--hashes` would be repeatable and
    join by name, since `semhash` hashes the whole import cone;
  * `api-fingerprint/hasher-exe-timing` (`4167c4f`), for the measurement, deleted from
    mathlib-ci and then locally on 2026-11-15; the comparator's timing branch (item 2) is the
    model now.
* **How 2b runs compiled. Decided** 2026-11-15: the separate executable, as built above, with
  the dumper joining. The dumper as a whole cannot be compiled cheaply: it
  imports `Mathlib.Tactic.ToDual` and `ToAdditive`, whose native code the cache does not
  have. The hasher needs only `import Lean`. The other way, the hasher as a module loaded
  into `lean --run` with `--load-dynlib`, was not tried.
* **The test dump** is recorded at `724f52a7e07` with both roots: with the hash fields
  deleted it is 2a's, byte for byte. 412 declaration rows, all with `t` and `te`, 408 with
  `nu`, 42 with `v`, 8 with `uo`.

**2. Before step 2's comparator PR.**

* **The gating by fields, and the hold-backs, are in `compareApi.py`** (2026-11-15; *the
  fields compared*), so that the one comparator serves 2a and 2b. `compare` takes the fields
  both headers list, and `None`, every field, for a recording, which has no header: no
  recorded report changed. A field compared for itself needs no gate, since `project` takes
  it out of both sides and a `Row` reads it as empty, which is also how a shipped dump's
  left-out values are read; the gates written out are on `t`, on `s`, and on `v` with `pi`.
  `stepSplit.py` now runs those gates and prints what its model did, line for line: 60, 55
  and 51 flags (54 at 2b before #38489's shuffle was kept, below). 12 tests of the gates (`test_fields.py`). `compare` is also split into
  eleven passes, each naming the classes it adds to, with no change in any report. The
  shipped comparator would read with `apiDump.read_api` in place of `load_pair`. Not done:
  the comment saying which checks wait for a later step (proposed), and step 3's hold-back,
  the first deprecation check with `s` and no `semhash`. At 2a:
  * a removed instance is listed, not flagged, since without `t` it cannot be told from a
    renamed one. **Decided** 2026-11-11: its flag comes with 2b. #44425's
    `FP.instInhabitedRMode` waits for it;
  * a deprecated alias renamed is paired by deprecation target alone. **Decided**
    2026-11-15: yes; it recovers the 4 recorded and changes nothing else. It is a fallback
    for dumps without `t` (`pair_renamed_deprecations`, `states_the_same`): with `t` the
    statements are compared too, so the report is the same at 2a and after, and the branch
    can go once no open PR's merge base predates 2b;
  * "removed without a deprecation" reads "removed or renamed" where the dumps have no
    `t`, in the warning, the heading and the headline's count (`WITHOUT_T`, `Delta.title`).
    Decided and made 2026-11-15; 25 of the 27 recorded are renames;
  * step 2b's hold-back keeps a T4 when a new name states the old statement exactly, as
    #38489's shuffle does. Decided and made 2026-11-15 (`changed_statements`): on the 25
    recordings it is that one name, of about 2,750 held back. 324 tests.
* **A smaller PR. Decided** 2026-11-15: as small as is reasonable, to keep the review short,
  unless that makes later additions harder. Two ways, both agreed: leave out what step 2
  cannot run, so the pretty-printed-type ladder (T2, T3, T3r, about 190 lines of text
  parsing) and `semhash`'s classes stay in the prototype until steps 3 and 4; and split the
  PR at `t`, as the dumper's is, since 2a's half needs none of `changed_statements`,
  `renames` and `shuffled_renames`, where the subtle cases are.
* **2a's half is mathlib-ci #101**, a draft opened 2026-11-15 with #99's branch as its base:
  `api-fingerprint/comparator` at `b1cfa4b`, in `.worktrees/api-comparator`, eight commits on
  #99's `6d4d41a`: `b162a53`, the rename `c6c4697`, the change of kind `04bfc2d` and the
  `dsimp` fix `c4bb0b8`, rebased onto `mt` on 2026-11-17 as `81d1263`, `1baa665`, `165c2f5`
  and `690bfbe`, the `meta` class `02b34c0`, then `4d7de0d`, new names already deprecated,
  and `86396cc`, the pairing by last component; all pushed, those two on 2026-11-18, when
  #101's description was given both and its count of tests corrected to 118. Then
  `b1cfa4b`, the `protected` warning saying where the word goes, pushed 2026-11-20, and the
  description's count made 119.
  `scripts/pr_summary/compareApi.py`, 950 lines against the prototype's 2,102, and 119 tests
  of it in `tests/decls_diff/test_compare_api.py`, on rows written in the tests; no recording
  is moved. It reads with `apiDump.read_api`, compares on `comparable_fields`, and prints the
  classes as JSON. `shippedCheck.py` runs it and the prototype at 2a's fields on every
  recording: the same 2,602 items in the same classes, word for word, up to the classes the
  shipped half names otherwise. Run it after a change to either. Pushed over HTTPS
  (`DEVELOPING.md`, *Gotchas*). What it has that the prototype does not (the user,
  2026-11-15, above):
  * a removal is flagged only when `dep` and `rs` are both compared, and a deleted module
    only when `dm` is; otherwise each is listed, under "removed or renamed" and "modules
    deleted". The prototype flags them whatever is compared, so a merge base from before
    2a's dumper would have every removed deprecated name flagged. #99's dumper drops `rs`,
    `a`, `x` or `g` from the header when its extension reads as empty, and says the
    comparator skips them;
  * values are checked, since the dump is the PR's own build's: one of the wrong type is an
    `ApiDumpError` that quotes nothing. A field written out with its empty value reads as
    left out;
  * `undedup` is its own shape component; the prototype's is "statement changes", which 2a
    has no other class of. "De-duplication undone" confused the user, so `dedup` and
    `undedup` are `now-generated` and `now-hand-written`, by what happened, with shape
    components "now generated" and "now hand-written" (`c6c4697`; **wording for the user to
    confirm**). The prototype keeps its names, which its phase-1 verdict
    (`dedup_verdict`) and `--expect` keys use; `shippedCheck.py` maps them;
  * no headline, text report or Markdown: those go with the renderer. The prototype's
    headlines said "no statement changed" and "nothing else changed", which 2a cannot say.
    Made 2026-11-18 in the prototype (`not_compared`; *Log*), for the renderer's PR to carry
    over; the wording **for the user to confirm**;
  * `Item` has no `tier`, `detail` or `old_stmt_at`, and there are no `COUNT_WORDS`: 2b's
    half and the renderer add them (explained to the user 2026-11-15; **not yet confirmed**).
* **`a` compared across versions is moved** to the PR that first bumps `a`. **Decided**
  2026-11-15: with one version there is nothing for the table to do.
* **What the comment says** should be easy to understand without a guide (the user,
  2026-11-15); a link to a document with fuller explanations is a last resort.
* **For the renderer's PR: the attribute class grouped by note** (#45277; queued by the user
  2026-11-16). Made in the prototype 2026-11-16 (`note_groups`, `note_section`; `DESIGN.md`,
  *Rendering*), for the renderer's PR to carry over: when the class is longer than the cap of
  40 and one note covers more than half of it, the other notes come first, fewest items
  first, each with its names, then the one covering most as a count per module, most first.
  #45277's `HomotopyCategory` made reducible now leads its class, and so do #44011's 6, all
  past the cap before. **For the user to confirm**: the layout, and the wording of the last
  note's line, "reducibility semireducible → implicit_reducible (188 in 65 modules; +1
  generated copy; +494 lemmas now used by `dsimp`)", with "`Module`: 13" lines under it.
* **`a` compared across versions** (moved, above), so that a version bump of `a` does not leave attributes
  uncompared on PRs based before it (`CI_INTEGRATION.md`, *Before the comparator PR*).
  **Decided** 2026-11-12: a table of each version's tags, both sides compared on the older's.
* **Comparator changes from #45735**, each small (`data/case-studies/45735/README.md`, *What
  it says about the tool*):
  * word a rename whose alias went to a neighbour as a rename. Made 2026-11-18 (*Log*), as
    a pass of its own after the renames, in the prototype; it needs a T4, so it belongs to
    the comparator at step 3 and not to #101 or 2b's half;
  * link the warning box's names when the section falls back to module links. Made
    2026-11-18 (*Log*), in the prototype, for the renderer's PR to carry over;
  * from #45865 at `63b3dea` (`data/case-studies/45865/README.md`, *What it says about the
    tool*): the `protected` warning writing the whole line, `write `protected alias subtype_val :=
    LipschitzWith.subtypeVal``, as the reviewer's suggestion did and as #45536's
    protected-target warning does. Decided and made 2026-11-15, for a plain alias. Reversed
    2026-11-20, from #45788 (item 4): the warning says where the word goes;
  * flag a deprecation dated before its target existed. Always wrong, but needs the PR's
    creation date, which `caseStudy.sh` would add to `meta.json` and `decls-diff.yml` would
    pass. **Decided** 2026-11-15: not in the comparator PR; it is under item 5;
  * a deprecation that gains `protected`. **Decided** 2026-11-15: it stays a note, since
    noted items now lead their class in the comment, and one of the two recorded is
    deliberate.
* **New names already deprecated, a class of their own: made** 2026-11-18 (*Log*; `DESIGN.md`,
  *Change classes*), from #46064, in the prototype and on #101's branch as `4d7de0d`,
  pushed. **For the user to confirm:** #45070's headline, "1 new name already deprecated;
  nothing else changed.", in place of "1 declaration deprecated (1 in favour of existing
  names)".
* **Run it on dumps of all of `Mathlib`**, from live PRs' artifacts once the dumper has
  landed: what unchanged downstream modules add, and its time and memory on 363k rows a
  side, **measured on hosted runners, not the laptop** (the user, 2026-11-15), from a
  workflow on a dry-run branch as the dumper's were, named `ci-dev/…` (the user,
  2026-11-15: that is the convention for testing). **Started** 2026-11-15: mathlib-ci's
  `ci-dev/api-comparator-timing`, pushed, the comparator's branch and a workflow that dumps
  mathlib4 master and the commits 10 and 150 before it with #99's dumper, then times
  `compareApi.py` on each pair (run 43787082041). Deleted from mathlib-ci when #101 opened;
  kept locally as the model for timing 2b's half. **Measured** 2026-11-16 (`FINDINGS.md`, *The comparator on all
  of `Mathlib`*): 4.1–4.9 s and 546 MB whatever the delta, against `declsDiff.py`'s 2.1–2.5 s
  and 493 MB; over 150 commits of master, 27 items flagged. From it, **a change of kind
  listed** (2026-11-15, prototype and shipped half; `DESIGN.md`, *Change classes*): a
  structure made an abbreviation had 10 names Lean made for it flagged one by one, and now
  17 are flagged. The prototype reads a shipped dump (`Row`,
  `load_pair`): the three dry runs' dumps of 2026-11-12, kept in
  `~/.cache/mathlib-api-fingerprint/full-dumps/` (`2a`, `2b-nov`, `2b`; 362,720 rows each,
  all master `1d2d28f3e26`, so with nothing to report), compare as "no API change" each
  against itself and 2a's against 2b's.
* **Headers for the fixtures.** Not needed for 2a's half, whose tests write their own rows
  and whose check against the recordings gives them a header (`shippedCheck.py`). Only if
  recordings move into `tests/decls_diff`: `read_api` requires a header line, and the fixtures have none.
  Give each moved fixture a header listing exactly the fields it has, which is also how a
  stripped fixture tests degraded output; or synthesize the header in a test helper.
* **The label's name**, and whether to show the demo to contributors first: maintainers'
  calls.

**3. Waiting on someone else.**

* Step 5 waits until no open PR's merge base predates #45710 (`7b1df80a1fe`, 2026-11-11), the
  first master commit whose artifact has `api.jsonl`.
* `add_deprecations.sh`: branch `fix-add-deprecations` in `../mathlib4`, local, **rebased**
  2026-11-18 onto master `5198cccbd08`, four commits ending `7dee693956d`; its script is byte
  for byte the one at `13a01d6d626`, so it covers #45772 and #45774. Left for its PR: runs of
  renames on consecutive lines, `protected` and the warning for `protected` targets, placing
  by visibility, and two of #45774's leftover `private` cases. On #45735 at `901ba58`, master
  lists and writes 291 aliases and the branch 295, 10 replaced by 14. Names made by
  `to_additive` and `to_dual`, which #45865 hit again (4 of its 7 items at `dd66210`), are
  still for a follow-up PR. **Waiting on the user**: a read of the diff, then the push and
  the PR, whose title and body are in `../mathlib4/HANDOFF-add-deprecations.md` with the
  rest.

**4. Small, any time.**

* **The user's read of #46167's and #46196's write-ups.** Their findings are pinned in
  `Test46167` and `Test46196` (2026-11-20, *Log*). Not yet confirmed with the user: the
  write-ups' reading of each item.
* **The user's read of #45667's write-up.** Its findings are pinned in `Test45667`
  (2026-11-20, *Log*). Not yet confirmed with the user: the write-up's reading, and the
  proposal below.
* **`meta` bodies, a class of their own** (from #45667; `data/case-studies/45667/README.md`,
  *The shape of a tactic PR*). A tactic PR changes `meta` code only, which the compiler
  will not let a definition that is not `meta` use. The `value` class files a changed body
  under "statement changes", so #45667's shape reads "statement changes" with no statement
  changed. **Proposed, not decided:** a class "tactic code changed" with its own shape
  component, or `meta` bodies left out. Comparator only, since `mt` is in 2a's dumper, and
  for step 4, where `v` is first compared. Beside it: a recursive `partial def`'s code is
  not seen at all, since Lean puts it in an internal `_unsafe_rec` (5 of #45667's 16
  functions). **Probed** 2026-11-20 (the user's question; *Log*): `_unsafe_rec` is where the
  dumper looks, and its hash moves for exactly #45667's 5. On all of `Mathlib`, 164 opaques
  have one, 159 `meta`. So it goes with the "tactic code changed" option: `v` for such an
  opaque hashes its `_unsafe_rec`, found by `Compiler.mkUnsafeRecName`, with a count on
  stderr so that a Lean that stops making them does not read as nothing changed. Not
  decided. **Checked on a pair** 2026-11-20 (`45667/pair/`; *Log*): with the dumper's own
  hasher, `v` so taken moves for a change to the code. It does not move for a change only to
  a `match` pattern, which needs item 5's matcher change as well.
* **The user's read of #45788's write-up.** Its findings are pinned in `Test45788`
  (2026-11-20, *Log*). Not yet confirmed with the user: the write-up's reading, and the
  proposal under item 5; the one below is decided. A reviewer asked the user on the PR,
  on 2026-11-12, to run `fix-add-deprecations` on it (item 3); not answered there. Posting the
  report on the PR is the user's call.
* **The `protected` warning says where the word goes, and writes no line** (from #45788;
  `data/case-studies/45788/README.md`, *The one item*). **Decided by the user and made
  2026-11-20** (*Log*): "…; write `protected` before `alias`", for a plain alias and an `Iff`
  one. The warning wrote `protected alias nndist := UniformContinuous.nnDist`, right inside
  `namespace UniformContinuous`, as on #45865. #45788 writes the alias at the root under its
  full name, where that line is an error ("protected declarations must be in a namespace");
  there it is `protected alias UniformContinuous.nndist := …`, wrong inside the namespace.
  The dumps cannot tell which applies. It reverses the 2026-11-15 decision that the warning
  writes the whole line.
  * **On #101's branch too: done** 2026-11-20 as `b1cfa4b`, pushed with the user's yes (*Log*).
  * **The warning for an alias past a `protected` target still writes its line**, "write
    `protected alias nnnorm_map := LinearIsometry.nnNorm_map`" (`check_old_statement`). Its
    reason, "the short name skips it", already takes the alias to be inside the namespace,
    where the line is right; an alias written at the root with a short target would get the
    line wrong. **Checked** 2026-11-20 (*Log*): all 9 recorded (#45536 at `72bf0a4`, 7;
    #45735 at `9b01678`, 2) are written inside their namespace under the short name, so the
    line is right for each, and both authors fixed theirs in that form. Not changed.
    **Proposed, not decided:** keep the line; or, to be right in both places as the other
    warning now is, name the target in full and say where `protected` goes, "…; write the
    target in full, `LinearIsometry.nnNorm_map`, and `protected` before `alias`". For the
    user.
* **A toolchain bump at library scale** (from #46167; not measured). CI compares all of
  `Mathlib` on a bump. On #46167's 31 touched modules the new Lean moved one body and realised
  53 auxiliary declarations. **Proposed:** dump all of `Mathlib` at master just before and at
  `31ce06eaadf`, the bump's merge, and compare. That needs both sides' oleans, about 7 GB
  each. Also open: whether `semhash` hashes from two toolchains' builds agree. At step 4 a
  bump's two sides come from two builds, and `caseStudy.sh` refuses to compare them. To test,
  run each side's build on #46167's recording.
* **T2's wording** (from #46196). "pretty-prints identically (instance-path difference)" is
  wrong for #46196's 5 T2s, which are coercions swapped (`Subtype.val` → `PNat.val`, →
  `RingOfIntegers.val`), and `rw` sees them. **Proposed:** name no cause until `ti` (item 5)
  can tell, for example "pretty-prints identically: an instance path, or a coercion that prints
  as `↑`". Not decided.
* **The comment's +/− counts include auxiliary declarations** (from #46167: "+54" against 2
  new declarations). Not decided whether to leave them out.

* **A class for hypotheses removed** (the user's idea, 2026-11-17). A statement whose binders
  and hypotheses are the old ones less some, with the same conclusion, is a generalisation,
  and its item could say "`[SMulCommClass M N N]` removed" in place of a diff. #45526,
  recorded for it (`data/case-studies/45526/README.md`): 363 of its 364 statements are such,
  342 losing only instance or implicit arguments and 21 an explicit argument or hypothesis,
  which a caller passing it by position must drop. The one that is not,
  `instHasTensorXTensorUnit_1`, assumes something stronger, and the comment lists it as one
  name among 40 of 364, no diff; as a class, the removals would leave it alone under
  statement changes. Read from the printed type, two things need care: a binder that loses
  its last use prints as an arrow, `(hτ : p)` as `p →`, and a hypothesis inside a binder
  notation, `∀ j < n,`, cannot be read (one of #45526's renames). Before it, the recordings
  had 6 of 142 T4s, all #45277's. **Proposed:** a class "hypotheses removed", listed and
  not flagged, each item naming what went, split by whether an explicit argument or
  hypothesis went; read from `statement_parts` at step 3, or from the `Expr` with a dumper
  field. Also from #45526, **proposed**: a deprecated alias whose new name drops a
  hypothesis says so, "alias → `edgeSet_replaceVertex` (new name), which drops `G.Adj s t`".
  **#46853** (2026-12-02) is the other kind of generalisation: 67 statements, none the old
  less some binders, each with `[NormedAddCommGroup F] [NormedSpace 𝕜 F]` replaced by weaker
  classes (`AddCommGroup`, `Module`, `TopologicalSpace`, and some of `ContinuousSMul`,
  `ContinuousAdd`, `T2Space`). The class above would take none. Calling them weaker needs the
  instances' implications, which the printed type lacks and the head's environment has: the
  new statement's instances synthesised from the old one's binders. A grade by implication,
  in the tool, is item 7.
* **`semantic_hash`'s `max`.** Its hashes move when universe parameters are renamed, because
  Lean orders a `max`'s arguments by name (#45302). **Proposed:** a PR there rather than the
  report `CI_INTEGRATION.md`'s step 4 lists. Its `HashOptions` taking this repository's
  choices as options was discussed, not decided (*Step 4*).
* **A hash of each module's public `.olean`: measured, and it holds** (2026-11-18, on #46072;
  `CI_INTEGRATION.md`, *Coverage*). The next question is the field. **Proposed, not
  decided:** a module-row field holding the contents of Lake's `.olean.hash`. It would be a
  dumper change and a version bump. When it ships, and whether the comparator then skips
  modules whose hash matches, are both open. Where the hash matches, `d` and an unexposed
  definition's `v` still need comparing, since neither is in the public `.olean`. **Proposed**
  beside it, not decided: mathlib4's olean report retired with step 5, on a condition of its
  own (`CI_INTEGRATION.md`, *Step 5*), with the hash now part of that condition.
* **A stray alias paired by last component: made** 2026-11-18 (*Log*; `DESIGN.md`, *Change
  classes*; `data/case-studies/46064/README.md`, *A stray alias*), from #46064, in the
  prototype and on #101's branch as `86396cc`, pushed. Generated names are skipped
  altogether (the user, 2026-11-18). **For the user to confirm:** the wording, "…; `M`, new and
  already deprecated, differs from it only in namespace: was that meant to be this name?" on
  a removal, and "…; `N`, deprecated here too, differs from it only in namespace" on the
  alias. **Tried on real dumps** 2026-11-18 (*Log*): `46064-translated`, a commit made for
  the purpose, has a `to_additive` alias in each of the two places the pairing writes, and
  the skip is what keeps both right.
* **Proofs changed: only those the PR's diff touches, at step 4** (from #46064; **decided**
  by the user 2026-11-18, not built). 36 of #46064's 50 "proofs changed" are theorems the PR
  did not edit, whose proofs go through `MemLp`, whose value changed: `pf` resolves cited
  constants by content. On all of `Mathlib` that is every theorem downstream proved through
  `MemLp`, `Lp` or an integral. **Decided:** a proof is listed only when `pf` moved and the
  PR's diff touches the declaration, which runs from its `l` to the next `l` in its module.
  Measured by `proofsTouched.py` (`FINDINGS.md`, *Proofs changed, and the PR's diff*). On the
  12 recordings with proof changes it keeps 226 of 457, against 228 for a span that also
  takes in the lines above the name. Those kept include #45118's golf, #46072's one real
  change and #46064's 14 edited proofs. Every one
  left out changed through something else: a definition, a restated lemma, or attributes
  changed elsewhere (#44011, #45277). In that last case the proof's own term changed.
  **Not taken:** resolving references by name, through the PR's renames. It would still list
  those, and at library scale every proof downstream of a PR that changes `simp` sets or
  reducibility. It would also need each proof's cited names in the dump, since only the
  comparator knows the renames.
  * **To build:** the comparator takes the PR's changed lines, on the head side, as a new
    input (`git diff -U0`). A pure deletion touches the lines on both sides of it. A
    declaration's span runs from its `l` to the next `l` among the head's rows for its
    module, and a generated copy's is its source's.
  * **The span: the gaps between `l`s, with no dumper change** (the user, 2026-11-18). This
    replaces a dumped range, chosen earlier the same day when the name's line alone seemed to
    touch 194 against 228. Corrected, that is 209, and the gaps touch 226, estimated from the
    source (`proofsTouched.py`'s `next`), since the recordings' dumps are pruned. A range
    would gain 2. It would also miss an added `set_option … in`, which sits outside a
    declaration's range. The gaps count the lines above a name against the declaration
    before it. A deletion there still touches the line after it, which is often the name's.
    An edit to the next declaration's docstring counts against this one, which matters only
    when this one's `pf` moved too. Check on an unpruned recording when it is built.

**5. When a PR calls for it.** Each needs the dumper changed, or every recording dumped again,
and no recorded PR is waiting on one. Once the dumper PR has landed, each dumper change is also
a mathlib-ci PR and a version bump of its field.

* `@[to_fun]` copies tied to their source (#45735);
* **A cited matcher hashed by its content** (from #45667's pair;
  `data/case-studies/45667/README.md`, *The five not listed*). A change only to a `match`
  pattern is not in `v`, for any definition: the patterns are in `foo.match_k`, which `foo`'s
  value cites by name. `pi` moves, and so does every caller's. `45667/pair/matcher.diff`
  hashes a cited matcher by its content, and on the pair it sees the change, with nothing else
  moved. **Proposed:** measure its cost on all of `Mathlib` first, since the hasher does not
  memoise. No recorded PR is known to have such a change. Not decided;
* **`ti`, a type hash with instance-implicit arguments erased** (from #46196;
  `data/case-studies/46196/README.md`). T2 now holds both instance paths and coercions
  swapped for others that print the same. `ti` would hold for the first and move for the
  second. **Proposed:** check it on #45277's 54 and #45526's 21 T2s, all instance paths, and
  on #46196's 5, none. Not decided;
* **`g` for `simps` lemmas from a projection list** (from #46167;
  `data/case-studies/46167/README.md`). All 705 such lemmas in #46196's 1,370 modules read as
  hand-written, because `simps` gives them the projection's identifier as selection range.
  **Proposed:** also generated when a one-line selection range is shorter than the name's last
  component. Check on all of `Mathlib` first, anonymous instances above all. Not decided;
* **Names moved to a dependency** (from #46167: `Ordering.dthen` and `dthen_eq_then`, now in
  core, flagged as removed; core's `dthen_eq_then` takes its arguments implicitly). Options: a
  names-only listing of the dependencies' constants on each side, or a note on removals in a
  PR that changes `lean-toolchain` or `lake-manifest.json`. Not decided;
* **The Lean version in the dump's header** (from #46167), so the comparator can say when the
  two sides were dumped by different Leans. Small. Not decided;
* **`export` aliases** (from #45788; `data/case-studies/45788/README.md`, *The field, and the
  `export` no dump sees*). `export NNDist (nndist)` makes the root `nndist`, which the library
  writes, an alias in `aliasExtension`, not a declaration, and the dumper does not read it.
  #45788 keeps it, pointed at the deprecated `NNDist.nndist`, which is right; had it dropped
  it, every bare `nndist` would break and no row would differ. `Mathlib` at `5f78f9ce46f` has
  384 such aliases from 135 modules, 245 of them root names (`algebraMap`, `mul_smul`, `gcd`,
  …), 3 to a deprecated constant. **Proposed, not decided:** a row for each, at the names'
  fields. Not measured: how often a PR changes one;
* **`semhash`'s proofs resolved as the dumper's are** (#46072). `pf` resolves a cited constant
  through its `pi`, and `pi` a `_proof_n` through its statement, which depends on how the
  proof was written, so 5 of #46072's 6 proofs changed are theorems no line touched. **Proposed:**
  erase proofs in `pi` and in `pf`'s references, as the dumper's hasher does. Step 4 only, and
  every recording's `semhash` rows made again. Not decided. **No longer needed for the proof
  class** (2026-11-18): item 4's rule leaves those 5 out, since no line of theirs is touched.
  The other moves it would remove, `pi` and `st` for 44 names, list nothing in #46072's
  report, since the comparator reads `semhash` only where the dumper's hashes moved too;
* a deprecation dated before its target existed, flagged (#45865 at `63b3dea`): needs the PR's
  creation date, from `caseStudy.sh` in `meta.json` and from `decls-diff.yml`;
* **More of each attribute in `a`**, each a version bump of `a`, which `a` compared across
  versions makes cheap (item 2). Left until after 2a (decided 2026-11-12). Uses in Mathlib at
  `63b3dea6c55`, counted by `git grep`, so approximate:
  * attributes not probed: `fun_prop` about 2,600; `grind` about 1,000, whose modifiers matter
    (748 `grind =`, 93 `grind →`, 21 `grind _=_`, …); `gcongr` about 1,000; `aesop` 386, with
    its rule sets `continuity` 318 and `measurability` 73; `mono`, `coe`, `push`, `positivity`
    and `bound` 150 to 290 each; `induction_eliminator` 83 and `cases_eliminator` 62. Dropping
    one breaks a downstream proof as dropping `simp` does. Generating attributes (`simps`,
    `reassoc`, …) need no probe: what they make is in the dump;
  * `scoped` entries: 73 `scoped simp` and 193 scoped instances. Only global entries are read,
    so making one scoped reads `−simp` or "no longer a global instance";
  * parameters: `simp` priority 291 and phase (none), `@[simp ←]` 11, which reads as `−simp`
    although the dumper already tracks it (`SimpNames.bwd`), `ext` priority 85 (`DESIGN.md`,
    *Attributes*);
  * with these, whether a lost attribute is flagged (#45865 at `e9b576f`);
* generated copies folded in the docstring and proof classes too;
* what Lean makes for an inductive type that stays one, listed one by one today: a toolchain
  that adds a construction, as `ctorElim` was added, would list one new declaration per type,
  and one that drops one would flag a removal per type. Folded like a change of kind's
  (`made_by_lean`), it would need a class of its own, since there is no item to carry it.
  Not decided; no recording has it;
* what Lean makes for a structure whose field is added or removed, or with two fields
  restated: listed one by one, since `fold_made_for_fields` (#45277) folds them only under a
  structure's one restated field. No recording has either;
* T4 statement diffs printing universe names as they are (#45083);
* universes (`data/case-studies/40964/README.md`, *What it says about the tool*): which way a
  change goes, **which the user asked about and has not decided**; a `ve` for definition
  bodies; pairing a T4u with a new name.

**6. Before the Lean tool's statements PR: the hasher's choices, gone over with the user**
(the user, 2026-12-02, after #46828: "let's make sure we have an item to go over this (and
other subtleties of the hasher) before we open PRs for that part of the code in the new
tool"). Statements (`OLEAN_PLAN.md`, *Building, for (d)*, step 4) compares types, and a
definition's value, inside the tool. Its PR does not open until this is done. The dumper's
hasher decided what counts as a change (`DESIGN.md`, *Hashing*), and the P1 checker
(`oleanProbe/OleanCheck.lean`) took over only some of those decisions. For each point below, decide
whether the tool erases it, grades it or reports it, and how the item reads:

* **Source positions in a body** (#46828; `data/case-studies/46828/README.md`). `panic!`
  elaborates to `panicWithPosWithDecl`, or `panicWithPos` outside a declaration, with the
  module, the declaration, the line and the column as literals (`elabPanic`,
  `Lean/Elab/BuiltinNotation.lean`, v4.37.0-rc1). `unreachable!` and `assert!` expand to it,
  and `assert!`'s message also holds the condition's source text. So a line added or deleted
  above one in its file, or an edit before it on its line, reads as "definition body changed",
  and moves `semhash`'s `pi`. The hasher keeps them, and the checker compares a value
  structurally, so it would see them too (not run). One option: erase those applications' line
  and column. Not surveyed: other elaborators that write a position or source text into a
  term.
* **The hasher's erasures, against the checker's.** Both ignore `mdata`. The hasher erases
  binder names; the checker grades them (`binder-names`). Both number universes in canonical
  order (`universe-names`) and erase proofs (`proofs`). The checker compares levels by
  `Level.isEquiv`, which normalises them: whether that matches the hasher's `max` taken as a
  multiset, once renamed, is not checked. It compares a cited constant's universe arguments
  by position, where the hasher puts them in that constant's canonical order
  (`canonicalArgOrders`, from #40964). Not run on #40964.
* **`te`, universe levels erased altogether,** which told a de-generalisation from other
  changes (#40964). The checker has no grade for "only the universe levels"; `universes` says
  only that their number differs.
* **What neither sees:** a `partial def`'s code, in its `_unsafe_rec` (item 4), and a
  `match`'s patterns, in `foo.match_k` (item 5). The checker skips internal names, so it most
  likely has both gaps too. Not checked.
* **Docstrings,** for the docs feature in the same step: hashed trimmed, since a Verso
  docstring keeps its trailing whitespace, and an alias's generated docstring left out.
* **`semhash`:** whether any of it stays in the tool, for renames paired by content or for
  proofs changed. If it does: its `max` (item 4), its proofs not erased (item 5), and the
  source positions above.

**7. Later, in the Lean tool: statements graded by implication** (the user, 2026-12-02, after
#46853: "Let's just add this to the list of future items for now"). Not planned; it would
come after the statements feature (`OLEAN_PLAN.md`, *Building, for (d)*, step 4).

* **Generalisation, weakening, restatement or other.** The P1 checker grades a changed
  statement by `isDefEq`, which a generalisation never passes: #45526's 363 statements with
  hypotheses removed are `not-defeq`. With both sides in one process, the base's statement can
  be checked in the head's environment both ways. Take the old statement's binders as local
  hypotheses, its instances as local instances. Apply the new lemma, its binders as
  metavariables, unifying the conclusions; synthesise its instances, and close its other
  hypotheses from the old ones. If that succeeds, the new statement generalises the old one;
  the other way round, it weakens it; both ways, it restates it, which also covers reordered
  binders (T3r), which `isDefEq` cannot see; neither, or out of heartbeats, other.
* **Known answers to test it on:** #46853's 67 and #45526's 363, generalisations; #45526's
  `instHasTensorXTensorUnit_1`, a weakening, if instance synthesis finds `PreservesColimit
  (Functor.empty C)` from `Additive`; #45083's 4 reorders, restatements.
* **Its limits.** It sees only implications that applying the lemma shows: `0 < x` → `0 ≤ x`
  needs a proof step, so it is other, unless a small closing tactic is allowed, at a cost. An
  old statement naming a constant the head lacks needs the names feature's renames substituted
  first (#45277's 354 `unknown` rows, from `instQuiverArrow`). A generalisation can still break
  a call with `@`, or a `rw` whose key changed (the checker's `key` flag).
* **Cost: not measured.** The same kind of work as the `isDefEq` grading, once per changed
  statement, with instance synthesis under a heartbeat limit. The P1 checker took 7.9–13.6 s
  on #45526 on hosted runners, grading 388 statements (P4).
* It covers what the class for hypotheses removed (item 4) would, and #46853's kind too, for
  statements the head's environment can read.

## Log

What was made, briefly; the commits and the write-ups have the rest.

* **2026-11-01 to 11-05: step 1** built, and opened on 2026-11-05 as mathlib-ci #98 and
  mathlib4 #45710. The write-up split by purpose, and the demo checked in (`dfcf38f`).
* **2026-11-03: case studies on demand** (`caseStudy.sh`, `recordCaseStudy.py`, `fa06281`).
  The first, #45536 (`nnnorm` → `nnNorm`): its report at `72bf0a4` was posted on the PR, and
  all 9 items were fixed. Renamed names described by where they point and where their
  statement went (`f183bd4`), from a survey of rename chains.
* **2026-11-05: #45083** (instance priorities, a `variable` block removed), and the tier T3r
  for reordered arguments (`63c1613`).
* **2026-11-06:** attribute changes in words, and generated copies under their source
  (`e89afaa`); links into the PR's diff, with the fields `l` and `src` and every recording
  dumped again (`be73425`); **#45735** (`enorm` → `eNorm`), 35 items, all real, posted on the
  PR; a class for deprecated aliases renamed, and the `protected` checks (`042ffff`,
  `f190871`); `add_deprecations.sh` fixes begun.
* **2026-11-07: #45735 re-recorded twice** as its author fixed it from the posted reports: 7
  items at `d5a0234`, none at `8624772`. It merged as `cdb2d388bcd`, exactly the recorded diff.
* **2026-11-10: #40964** (universes written out): nothing de-generalised, 45 declarations'
  universes reordered, nothing posted. From it, universe arguments hashed in canonical order,
  `uo` and a class for reorders (`bdb501a`), then `te`, `nu`, T4u and docstrings hashed
  trimmed (`c11b0ec`), tried on a commit made for the purpose (`40964-degen`). Every recording
  was dumped again for each.
* **2026-11-11: #45865** (`subtype_val` → `subtypeVal`), one real item, posted on the PR
  (`9636eb1`); four comparator changes from it (`599e4bd`); #98 merged, #45710 to bors, and
  step 2 planned (`f1b691c`). **#44011** (`set_option` removed from `ShortComplex`, 78
  definitions made `implicit_reducible`): nothing flagged, all 84 attribute changes real, and
  5 items of noise from `_proof_n` renumbering and a `congr_simp` realised elsewhere. Probes of
  `defeq` tags and of bodies with proofs erased, kept beside it, show 251 lemmas that `dsimp`
  now uses, none it stopped using, and no body changed but in its proofs. Not posted. A
  reserved name realised in another module is listed with the auxiliary declarations, not as
  a move (`59d5adb`). The hasher erases proofs and `te` is 32 bits: every recording dumped
  again in 61 minutes, of which #44826's head 18. #44011 now reads "additions + attribute
  changes", and #45865 without `semhash` loses 6 statements and a body that differed only in
  a renamed lemma used in a proof (`19ef251`). The dumper records `defeq` in `a`: #44011's
  report lists the 251 lemmas that `dsimp` now uses under their 69 definitions, and a `simp`
  lemma that loses it is flagged (`2b1d413`). The dumper ported to `dumpReasonableDecls.lean`
  on a mathlib-ci branch, with the smoke check, and measured on all of `Mathlib`: 641 s, then
  409 s with a memoising hasher. #45865 re-recorded at `63b3dea`, after a reviewer turned the posted
  item into a suggestion and the author applied it: 76 deprecations, the one item noise, an
  alias's generated docstring read as one not carried over. Step 2 split at the structural
  hashes into 2a and 2b, from `stepSplit.py`: on every recording, 2a flags nothing that every
  field does not, and 51 of the 52 items 2b flags that every field also does. Removed
  instances wait for 2b to be flagged. From mathlib4's runs, `post_steps` finishes up to 2
  minutes before "Test and lint", and after it in 3 of 8, so step 2's whole dumper would slow
  every run.
* **2026-11-12:** the re-dump tools checked in, `redump.sh` and `rebuildDumps.py`
  (`DEVELOPING.md`, *Dumping the recordings again*; `d43d1e3`). An alias's generated docstring
  left out of `d`, by the dumper, here and on the dumper branch (`de71b29`, `95abf9e` since the split), and the
  comparator's guess at re-pointed aliases gone: 2325 rows lost their `d`, every one an
  alias's. #45865 at `63b3dea` still has one item, but now a real one, its last deprecation's
  `since` a day ahead, which the noise had hidden; #45735 has 14 docstring changes, not 15.
  Every recording dumped again in 56 minutes. The dumper branch split into 2a
  (`api-fingerprint/dumper`, `95abf9e`) and 2b stacked on it (`api-fingerprint/hasher`,
  `9ea43d4`, `v` its own last commit): each commit's test dump is the full dumper's with the
  fields it lacks deleted, byte for byte, and 2b's tip is the old branch's tree exactly. Both
  branches pushed to mathlib-ci and measured on all of `Mathlib`, on the laptop and from three
  mathlib4 dry-run branches on hosted runners: 2a's dump 28–41 s on the runner against step
  1's 22–31 s, inside `post_steps`'s slack; 2b's 200–406 s, which `post_steps` waits 2 to 5
  minutes for. Every split dump is the full one with fields deleted, byte for byte, there too.
  2a's dumper opened as mathlib-ci #99, an extension read as empty leaving its fields out of
  the header decided.
* **2026-11-12: #99's review** checked against dumps (`REVIEW_99.md`, `902dabf`), and four
  fixes pushed to #99 (`4fa379f`). `x` is now directional: the order of
  `to_dual`'s entries says which side carries the attribute, and it agrees with `g` on every
  pair `g` can decide; on all of `Mathlib` 6230 rows lose `x`, among them 646 that named an
  internal `…._to_dual_1`. A structure's constructor and fields take its `g`: 11171 rows lose
  it. `l` and `src` are never compared. The test dump gains `Mathlib.Order.Defs.PartialOrder`
  for a structure. The stats in `REVIEW_99.md` were re-run to record their exact output.
* **2026-11-12: the prototype matches #99** (`REVIEW_99.md`, *The prototype*). Its dumper has
  #99's `x` and `g`, and its comparator no longer needs the source of a removed translation
  to have lost its own `x`. Every recording dumped again: only `x` and `g` moved, in 17 of
  25, and no report changed. The first run's check on `x` fired on the three recordings on
  v4.35, where Mathlib gave an internal `…._to_dual_1` a selection range of its own (before
  mathlib4 #44835); `099bcb0` on #99, and the prototype, now skip internal names. #45865 had
  16 deprecated names in translation pairs, not 15. 311 tests.

* **2026-11-15 (evening): the comparator's 2a half opened as a draft, mathlib-ci #101**, on
  #99's branch. Before it, from the user's answers: `dedup` and `undedup` renamed by what
  happened (`c6c4697`), and a change of kind listed, with what Lean made for the old or new
  kind kept off the comment and in the JSON (`04bfc2d`, and the prototype): over 150 commits
  of master, 17 flagged in place of 27. Cleaned up: the worktrees and branches of #98 and
  #45710 (`api-fingerprint/api-jsonl` `c5bdb69`, mathlib4 `ci/api-jsonl` `707e53b3dc6`),
  `api-fingerprint/hasher-exe` (`13bb27e`), `hasher-profile` (`c4a875a`) and
  `hasher-exe-timing` (`4167c4f`), and mathlib-ci's `ci-dev/api-comparator-timing`. Kept:
  `api-fingerprint/dumper-full`, which the user asked on 2026-11-12 to keep, and mathlib4's
  dry-run branches, which #99's and #45710's descriptions link.
* **2026-11-16: #45277**, #44011's sequel over 110 modules (`data/case-studies/45277/`).
  The report finds the API changes the description does not mention, and 21 generated
  statements that changed with no line of the diff on them; its one item needs no
  deprecation. Steps 2a and 2b hold back all 24 statements. #101 classifies it as the
  prototype does. Found, and queued by the user (items 2 and 5): a bug, a `dsimp` lemma named
  after a generated copy dropped (`ComplexShape.down_Rel`), in #101 too, for the next
  session; the names Lean makes for a class folded under a restated field; and the attribute
  class grouped by note, uncommon notes first. 344 tests.
* **2026-11-16: the `dsimp` bug fixed**, in the prototype (`6e1efa3`) and on #101's branch
  (`c4bb0b8`, pushed with the user's yes). `fold_copies` carries a generated copy's lemmas now used by `dsimp` into its
  source's item, and the line names them after the copy: `ComplexShape.up` "likewise
  `ComplexShape.down`, generated from it … and 2 lemmas `up_…` and `down_…`, now used by
  `dsimp`". #45277 lists 494 of its 499, under 150 definitions, and 5 on their own; no other
  recording moved. `shippedCheck.py`: the same on every recording, and #45277 differs against
  #101's tip before the fix. 346 tests; 108 of the shipped comparator.
* **2026-11-16: what Lean makes for a structure listed under its restated field**
  (`fold_made_for_fields`), queued by the user. #45277's `ε'_succ` now carries `mk`, `rec`,
  `casesOn`, `recOn`, `mk.noConfusion`, `noConfusion` and `noConfusionType`: "_(and the 7
  declarations Lean made for `ComplexShape.TensorSigns` that changed with it)_", and the JSON
  names them. 19 statements and 19 bodies listed, not 24 and 24. Their diffs had taken 4 of
  the comment's 10, so the field's own was not shown; now it is. Folded only under a
  structure's one restated field, a name binding it as `self` whose constructor changed too,
  and only names that changed in nothing else. No other recording moved. Prototype only:
  statements and bodies are held back until steps 3 and 4, so #101 is unchanged. The
  comment's wording and the count in it, where a change of kind's are left out, **for the
  user to confirm**. 351 tests.
* **2026-11-16: the attribute class listed by note** (`note_groups`), queued by the user.
  When the class is longer than the cap and one note covers most of it, the other notes lead,
  fewest items first, with their names, and the one covering most is a count per module.
  #44011's comment shows its 6 uncommon changes, none shown before, and is 15.5 KB, not
  25.8 KB; #45277's shows `HomotopyCategory` first, and its 2a report is 13.2 KB with names
  linked, not 19.0 KB. No other recording moved. `headline`'s counts of copies and `dsimp`
  lemmas are `folded_counts`, shared with the renderer. #45277's write-up said its report
  linked every name; it links only modules, being past `LINKED_SECTION_LIMIT`, and now says
  so. Layout and wording **for the user to confirm**. 361 tests.
* **2026-11-16: #45277 recorded again**, at `e0fb59d`, the author's merge of master, against
  `a8754b1890a`. None of the PR's files changed: master's #46059 had removed 20 of its
  `set_option` lines, and with them two proofs left the report, `ShiftSequence.shiftIso_hom_app`
  and `_inv_app`. Nothing else moved: the 2a and 2b reports, #101's classification and the
  comment are the same. `4f2c299`'s recording replaced. 362 tests.
* **2026-11-17: #46072** (`by exact` removed by `sed` over 146 modules), at `51dc6ac` against
  `c1cc962aa0e`, 579 s: "1 attribute change; 6 proofs changed", nothing flagged.
  `derivative_apply`'s `by exact rfl` became `rfl`, which Lean tags `@[defeq]` by syntax, so
  `dsimp` now uses it: the one change that is not style, and all that 2a and 2b say. One proof
  is another term; the other 5 are `semhash` noise, from five definitions whose `_proof_n`
  state something else once their proof fields are terms (`proofAuxProbe.lean`). #101 agrees.
  Not posted. 370 tests.
* **2026-11-17: `mt`, which declarations are `meta`, on #99, and what follows it** (item 1).
  Pushed to #99 as `6d4d41a` with a line in its description, in place of mathlib-ci #83's
  separate dump. `api-fingerprint/hasher` rebased onto it (`0d29ef5`) and force-pushed, its
  test dump re-recorded and checked against 2a's and the old one. #101 rebased, with a class
  `meta`, listed, never flagged (`02b34c0`), and force-pushed. The prototype records and
  compares `mt` too; no recording moved. 373 tests.

* **2026-11-17: statement diffs one binder or hypothesis per line** (the user's feedback,
  and the layout they chose from a preview rendered by GitHub's Markdown API). The diff was
  every line of both statements, so #45277's dropped hypothesis was 8 red lines and 6 green;
  it is now one red line. `statement_parts` reads the pretty-printed type into binders,
  hypotheses and conclusion; `statement_lines` lays them out, wrapped by themselves at 100
  columns (laid out flat, 96 of the recordings' 284 statements had a line over 120, up to
  554), instance binders without their automatic names; `line_diff` cuts unchanged runs to
  `⋯`. Marks within a line, in a `<pre>`, were tried and not chosen (`DESIGN.md`,
  *Rendering*). Over the 142 T4s the diffs are 1,094 lines, not 1,652; #45277's comment is
  28.8 KB, not 41.6 KB, and #45097's and `40964-degen`'s shrink too. No report or JSON moved.
  382 tests.
* **2026-11-17: #45526** (redundant hypotheses removed, 126 modules, merged; the user named
  #45555, which merged master into #45525's branch), at `1cd672e` against `c1cc962aa0e`,
  362 s, `cache get` into a scratch `MATHLIB_CACHE_DIR`: 364 statements changed, 3 flagged.
  363 of the 364 only lose binders or hypotheses; `instHasTensorXTensorUnit_1` now assumes
  `Additive` in place of `PreservesColimit (Functor.empty C)`, which the user's review by
  hand did not mention. The three flags are renames whose aliases state the new, shorter
  statements. At 2a and 2b: "3 declarations deprecated (3 renamed); nothing else changed",
  the headline item 2 already says the renderer must fix. #101 agrees. 392 tests.

* **2026-11-18: the warning box keeps its links** when a section past
  `LINKED_SECTION_LIMIT` is rendered with links to its modules only (`render_markdown`,
  `warn_loc`). #45735 at `9b01678` has its 35 items linked to their lines, 28.0 KB against
  23.0 KB; #45526's 3 and #45277's 1 are linked too. No report or JSON moved, and no
  fixture's Markdown, so the demo page is as it was. 394 tests.
* **2026-11-18: a rename whose alias went to a neighbour reads as a rename**
  (`renames_aliased_elsewhere`). #45735 at `9b01678`: `coe_le_enorm` and `enorm_ne_top` were
  "removed without a deprecation" and are "renamed to `coe_le_eNorm` with no deprecated
  alias left behind; the alias pointing there is `enorm_lt_coe`, an existing name that used
  to state something else"; 24 renames and 2 removals, not 22 and 4, and still 35 flagged.
  No other recording moved, `stepSplit.py` prints what it did, and `shippedCheck.py` finds
  the same on every recording. The wording **for the user to confirm**. 398 tests.
* **2026-11-18: the public `.olean` hash measured, on #46072.** Both sides' caches were fetched
  whole. Of the 6,483 modules CI rebuilt, 138 of 146 touched and 6,336 of 6,337 downstream
  kept their public `.olean`'s bytes. Every one of the 9 that differ differs in content: one
  `defeq`, the control, and `_proof_n` theorems of exposed definitions (`oleanDiff.lean`).
  Lake's `.olean.hash` is a hash of the bytes, and agreed with sha256 on all 38,898 rebuilt
  artifacts. Also corrected: the public `.olean` holds each exported declaration's axioms
  (`exportedAxiomsExt`), so a matching hash should rule out a new `sorryAx` (from the source,
  not measured). `data/case-studies/46072/README.md`, *The public `.olean`s*.
* **2026-11-18: the headline names what was not compared** (`not_compared`), where it says
  that nothing else changed. #45526 at 2a and 2b: "3 declarations deprecated (3 renamed);
  nothing else changed (statements and definition bodies are not compared)." At 2b
  statements are named only when a type hash differs that only `s` could place, so #45118
  at 2b still vouches for them; #45097, #40964 and `40964-degen` at 2a, and #45097 at 2b,
  no longer say "no statement changed". With every field no headline moved; "1 new
  declarations" and the like are singular now. `regenFixtures.sh`, `stepSplit.py` and
  `shippedCheck.py` as before. The wording **for the user to confirm**. 404 tests.
* **2026-11-18: `fix-add-deprecations` rebased** onto mathlib4 master `5198cccbd08` (item
  3). The first three commits conflicted with #45772 and #45774, and the script came out the
  same as before; commits 1 and 3 reworded for what #45772 and #45774 already do. On #45735
  at `901ba58`: master before both PRs 299 listed and 281 written, master now 291 and 291,
  the branch 295 and 295. The PR body's numbers redone, and two toys added for #45774's
  leftovers (`K_DeletedBeforePrivate`, `L_AttrPrivate`). Handoff updated; not pushed.
* **2026-11-18: #46064** (`MemLp` redefined by the inhomogeneous seminorm, 48 modules, open,
  from a fork; the user named it), at `b1a7aaf` against `bb3798b8ca9b`, 139 s, and at
  `4293ee9`, the commit before, 153 s. 4 items at the head, all real: `isFiniteMeasure`
  reused for a new lemma, and three aliases to other statements, since each old statement is
  false at `p = 0`. Steps 2a and 2b flag 0 and 1. At `4293ee9` one more item, a removal, which
  CI's names diff also showed and the next commit fixed. Not flagged: a deprecated alias
  under a name that never existed, which is the case for item 4's pairing by last component. Also
  item 4: 36 of 50 proofs changed are untouched, a step-4 question. `renameChains.py`: two new
  patterns; `shippedCheck.py`: both recordings the same. 420 tests.
* **2026-11-18: new names already deprecated, a class of their own** (`added-deprecated`;
  item 2). A name that did not exist and arrives deprecated, which `dep-renamed` and
  `dep-misnamed` do not take, is listed under "new names already deprecated", not "newly
  deprecated", in the shape component "deprecations", so no shape moved. Its note says where
  it points as a deprecation's does (`points_at`), "alias → `ENNReal.tsum_biUnion`" in place
  of "new deprecated alias → …", and a generated one adds "generated from …". With every
  field 4 recordings moved, one name each: #45070, whose headline reads "1 new name already
  deprecated; nothing else changed." in place of "1 declaration deprecated (1 in favour of
  existing names)" (**for the user to confirm**), #45865 at `dd66210`, and #46064 at both
  commits, whose headlines count "1 new name already deprecated" beside the deprecations.
  At 2a #45536 at `72bf0a4` adds two, its `to_additive` aliases, "generated from …".
  `stepSplit.py` prints what it did; `renameChains.py` only names the class. On #101's
  branch as `4d7de0d`, not pushed, and `shippedCheck.py` finds every recording the same. The
  demo page rebuilt for #45070. 422 tests; 114 of the shipped comparator.
* **2026-11-18: a stray alias paired by last component** (`namespace_slips`; item 4). A new
  name already deprecated, beside a name the PR removes or deprecates whose last component
  is the same, is asked about: a flagged removal's or rename's warning ends "…; `M`, new and
  already deprecated, differs from it only in namespace: was that meant to be this name?",
  and once the name is deprecated the alias gets "…; `N`, deprecated here too, differs from
  it only in namespace", a note. Removals first, each name once; names a rename's warning
  names, and generated names (the user's choice), are skipped. With every field it fires on
  #46064 at both commits and nowhere else; at 2a also on #45865 at `dd66210`, whose alias it
  notes beside the root `denseRange_subtype_val`, which that PR deprecates. On #101's branch
  as `86396cc`, not pushed; `shippedCheck.py` finds every recording the same. 426 tests; 118
  of the shipped comparator.
* **2026-11-18: the skip of generated names tried on real dumps** (`46064-translated`; item
  4). No recording had a translated alias under a name that never existed, so commit
  `f1ae59aa`, made on #46064's head and held by no ref, has two in `Units/Equiv`:
  `Units.coe_mapEquiv` renamed `val_mapEquiv`, whose `to_additive` alias makes
  `AddUnits.coe_mapEquiv`, and `Units.mapEquiv_symm` removed, its `to_additive` alias written
  under `IsUnit`, which makes `IsAddUnit.mapEquiv_symm` too. 44 s. Both copies have `g`. The
  removal's warning names `IsUnit.mapEquiv_symm`, and `AddUnits.coe_mapEquiv` has no note.
  With `g` taken out, the warning names `IsAddUnit.mapEquiv_symm`, which sorts first, and
  `AddUnits.coe_mapEquiv` is noted beside its own source. So the skip is needed in both
  places. Steps 2a and 2b the same; `shippedCheck.py` finds #101's branch the same on it;
  `renameChains.py` finds no new pattern. `to_dual` gives its copies ranges through the same
  code, and was not tried. The docs said 29 recordings where the index had 30; they say 31
  now, where they count them. 432 tests.
* **2026-11-18: #101 pushed** to `86396cc` with the user's yes, a fast-forward from
  `02b34c0`: `4d7de0d` and `86396cc`. 238 tests in `tests/decls_diff`, 118 of them the
  comparator's; its CI passed. Its description now names the class "new names already
  deprecated" and the question in a removal's warning, and says 118 tests, not 112.
* **2026-11-19: fields spread over several files, measured** for the architecture plan
  (`FINDINGS.md`, *Fields spread over several files*; `layoutBench.py`). On the 2b dry run's
  dump, on the laptop: a second file costs 1.4 times the one file's read and 1.6 MB gzipped,
  one file per field 7.9 times and 3 times the size.
* **2026-11-19: the architecture plan written** (`ARCHITECTURE.md`; item 0). It covers:
  * the dump as a compiled core and a Mathlib script, each writing its own file;
  * analysis in phases: prepare, Explain in four slots, Compare on links, rollup, annotate,
    fold, summarise;
  * what a feature registers;
  * findings in place of sentences, with a policy per profile;
  * rendering from the delta alone;
  * where each function of #99, 2b, #101 and the prototype goes;
  * the rework's order and checks;
  * the handoff.

  `README.md`, `CI_INTEGRATION.md` and `DESIGN.md` point to it.
* **2026-11-19: the probe run on 14 small roots** (item 0; `FINDINGS.md`, *The core compiled,
  and a project script that imports it*). Both (a) and (b) hold: merged, the core's and the
  project script's files are #99's dump, on 1,592 rows covering every field.
* **2026-11-19: the user answered three of the plan's questions:** `dump.sh`, `d` at version
  2 with `dg`, and mirrored trees.
* **2026-11-19: the probe on all of `Mathlib`**, on three hosted runners, from
  `ci-dev/api-arch-probe` (`7cde8bb`, pushed with the user's yes; run 44593787339). Both hold
  on 364,321 declarations. The two processes at once took 20–26 s, against 26–36 s for #99's
  dumper.
* **2026-11-19: PR 1's analysis half** on `api-fingerprint/core` (`01e57c0`): the engine and
  names, the same as #101 on every recording at names' fields (`enginePortCheck.py`).
* **2026-11-19: PR 1's dump half** on `api-fingerprint/core` (`2c36934`). It adds the
  `apidump/` package with the framework and names, the Mathlib script, and `dump.sh`. Its
  rows equal #99's on names' fields on 14 roots (`dumpPortCheck.py`).
* **2026-11-19: PR 1's rendering** on `api-fingerprint/core` (`8b218f9`): Markdown and text
  from the delta's JSON alone, `render` and `explain` in the CLI, and the headline's coverage
  as the user chose. Equal to `renderDelta.py`'s Markdown on all 31 recordings at names'
  fields, after the decided changes (`renderPortCheck.py`). 46 tests in tests/apidiff.
* **2026-11-20: PR 1's smoke check** on `api-fingerprint/core` (`608d6f1`), in place of #99's.
  `dump.sh` on all of `Mathlib` at `5f78f9ce46f` (v4.37.0-rc1) equals #99's dump at names'
  fields (`dumpPortCheck.py`). PR 1 is built.
* **2026-11-21: PR 1's split planned** (`ARCHITECTURE.md`, *The rework, in order*), on the
  user's yes.
  * **PR 0** rebuilds master's dumper, `apiDump.py` and `declsDiff.py` on the architecture.
    It changes nothing anyone sees, and is checked as the same bytes as master's code.
  * **The switch:** mathlib4 calls `dump.sh`, then `dumpReasonableDecls.lean` goes. Not
    before, since `update_dependencies.yml` moves mathlib4's pin to mathlib-ci's `HEAD` by
    itself.
  * **1a to 1c** follow: names at `k` and `m`; the new comment with `l` and `src`; then `rs`.
    Each is checked by the port checks at the fields it has reached.

* **2026-11-20: #46167 and #46196 recorded**, from the user's runs of 2026-11-19 in
  `/private/tmp/46167` and `/private/tmp/46196`. Both PRs merged on 2026-11-19 with the
  recorded diffs. Write-ups checked against the source at both commits:
  * **#46167** (bump to v4.37.0-rc1, 31 modules, 215 s, without `semhash`): 5 flags, 3 real,
    which are `@[simp]` `_map` lemmas no longer generated. The other 2, `Ordering.dthen` and
    `dthen_eq_then`, moved into Lean core, and `dthen_eq_then`'s arguments became implicit. The
    3 "made hand-written" are a misreading by `g` (item 5): 705 of 3,036 `simps` lemmas in
    #46196's modules. `mkSol`'s body is the new Lean's term.
  * **#46196** (`.1` → `.val`, 1,370 modules, 976 s): nothing flagged. The 5 T2s are coercions
    swapped, `Subtype.val` → `PNat.val` or `RingOfIntegers.val`, not instance paths (items 4
    and 5). `instReprPNat` is the same swap. 3 of 4 proofs changed are untouched `aesop`
    proofs.

  `shippedCheck.py`, `enginePortCheck.py` and `renderPortCheck.py` find all 33 recordings the
  same. `renameChains.py` finds no new pattern. Tests pinning the two are not written (item 4).
  434 tests.
* **2026-11-20: #46167's and #46196's findings pinned**, in `Test46167` and `Test46196`
  (`tests/api_fingerprint/test_case_studies.py`), 16 tests. For #46167: the 5 flags, 3 of them
  generated `@[simp]` `_map` lemmas and 2 the names moved into core, with `dthen_eq_then`'s
  explicit binders at the base; the 3 `_obj` lemmas whose `g` alone turned off; `mkSol` the
  one `v` moved and no `t`; 53 auxiliary declarations, in the comment's "+54" and "−6"; the
  same 5 flags at 2a and 2b. For #46196: the 5 T2s with the same `s`, other `t` and `te`, and
  the instance-path note, which is wrong for them; `instReprPNat` the one body; the 4 proofs
  with `st` and `pi` held; the 4 declarations whose `pi` moved but `t` and `v` held, none
  listed; "no API change" at 2a and 2b. 450 tests.
* **2026-11-20: the no-change headline no longer claims proofs vacuously**
  (`compareApi.compare`). "And no proof term either" needed every theorem to carry a proof
  hash, which dumps with no theorem satisfy. #45667's recording (next entry), pruned to its
  17 changed definitions, claimed it at steps 2a and 2b, which compare no proof, and
  `renderPortCheck.py` found the rework's headline different there. Some row must now carry
  a proof hash too. No recorded report moved. 452 tests.
* **2026-11-20: #45667 recorded** (`fix(Tactic): improve metadata handling in a dozen
  tactics`, open, from a fork; `4d26ba5`, 12 modules, 89 s, with `semhash`). The first
  recording whose every change is tactic code: 16 functions gain `consumeMData` or
  `cleanupAnnotations` before a match. The report lists 11 of them as definition bodies
  changed, each real, and nothing else. The other 5 are recursive `partial def`s, which Lean
  adds as an `opaque` with an inhabitant as its value and its code in an internal
  `_unsafe_rec`: no field sees them (item 4). All 16 are `meta`, so "statement changes" is
  the wrong name for the shape (item 4, proposed). 6 callers' `pi` moved with `t` and `v`
  held, rightly not listed. Steps 2a and 2b: no API change, as CI's step-1 comment says. The
  pruned dumps hold no theorem, which found the vacuous headline above. `shippedCheck.py`,
  `enginePortCheck.py` and `renderPortCheck.py` find all 34 recordings the same; no rename,
  so `renameChains.py` was not run, and no proof changed, so neither was `proofsTouched.py`.
  Tests pinning it are not written (item 4). 452 tests.
* **2026-11-20: #45667's findings pinned**, in `Test45667`, 7 tests: the 11 bodies, each a
  `meta` `def` with `t` held and `v` and `pi` moved; every kept row `meta`; the 5 recursive
  `partial def`s absent from the pruned dumps, every field of theirs held; the 6 callers whose
  `pi` alone moved, none listed; "no API change" at 2a and 2b, with no claim about proofs.
  459 tests.
* **2026-11-20: `_unsafe_rec` probed** (the user asked whether a recursive `partial def`
  could be seen as changed). A probe importing as the dumper does finds all 18 `_unsafe_rec`s
  in #45667's modules, as `partial` definitions holding the code; hashed with `Expr.hash`,
  exactly the PR's 5 moved between base and head. On all of `Mathlib` at `5f78f9ce46f`
  (`.worktrees/arch-master`, 100 s, 2.6 GB): 164 of 340 opaques have one, 159 `meta`; 219
  more constants have an `@[implemented_by]` (item 4). Also corrected in the write-up: the
  dumper writes `v` as null for every opaque, not a hash of its inhabitant. `api-probe` was
  checked out at the base for it and is back at `4d26ba52ae3`.
* **2026-11-20: the `_unsafe_rec` change on a pair, and a `match` pattern unseen** (picking
  up the probe's two open cases). The probe is checked in as `45667/unsafeRecProbe.lean`,
  with its outputs. A pair of one-module projects (`45667/pair/`, v4.36.0-rc2) was dumped by
  the dumper as it is, with `v` for an opaque from its `_unsafe_rec`, and with a cited matcher
  hashed by its content as well. The first sees a recursive `partial def`'s code change.
  Neither it nor today's dumper sees a change only to a `match` pattern, whether in a
  `partial def` or an ordinary `def`; `pi` sees the ordinary `def`'s, with its caller's. With
  both, exactly the 3 changed moved. An `unsafe` `@[implemented_by]` target is seen by none
  (items 4 and 5). Every output was made again from the checked-in files and agrees.
* **2026-11-20: the probe's and the pair's findings pinned**: in `Test45667`, the probe's 18
  `_unsafe_rec`s with exactly the PR's 5 moved; `TestUnsafeRecPair`, 7 tests, the write-up's
  table column by column, no other field moved with any of the three dumpers, the patterns in
  the matcher, and the probe on the pair. 467 tests.
* **2026-11-20: #45788 recorded** (`chore: rename nndist to nnDist`, open, from a fork, by
  #45536's and #45735's author; `8c0fc72`, 64 modules, 242 s, with `semhash`). 174
  deprecations, each to the new name and stating the old statement (173 T1s, the field
  `NNDist.nndist` T1), 6 docstrings in prose, and 1 item, real: `UniformContinuous.nndist`
  lost `protected`, while its two neighbours kept it. The warning's suggested line is an error
  where the PR writes the alias, at the root in full (item 4, proposed). The root `nndist`
  comes from `export NNDist (nndist)`, which no dump sees; the PR keeps it, rightly, and
  `Mathlib` has 384 such aliases (item 5, proposed). 41 restatements rightly not listed. No
  deprecation chain. Steps 2a and 2b list the same, item included. `renameChains.py`: one
  pattern, nothing new. `shippedCheck.py`, `enginePortCheck.py` and `renderPortCheck.py`
  find all 35 recordings the same. No proof changed, so `proofsTouched.py` was not run.
  Tests pinning it are not written (item 4). 468 tests.
* **2026-11-20: #45788's findings pinned** in `Test45788`, 9 tests: the counts and CI's
  +174 −0; every alias plain, to its name capitalised but `eDist_nnDist`, stating the old
  statement; the one item and the warning's line as it is; the field; the `export` probe's
  rows; the 41 restatements, of which `Dilation.mkOfNNDistEq` is listed for its docstring
  alone (the write-up said none was, corrected); no chain; steps 2a and 2b. 477 tests.
* **2026-11-20: the `protected` warning says where the word goes** (item 4; the user's
  choice, from #45788): "…; write `protected` before `alias`", for a plain alias and an `Iff`
  one, in place of a line, `write `protected alias nndist := UniformContinuous.nnDist``,
  which is an error where #45788 writes its alias. With every field 5 recordings moved, 6
  warnings, by those words alone: #38489 (2), #45735 at `9b01678`, #45788, and #45865 at
  `dd66210` and `e9b576f`. At 2a and 2b 6 moved, 10 warnings: those, 2 more of #45735's and
  2 of #45536's at `72bf0a4`, aliases past a `protected` target, whose line had copied the
  wrong target (`protected alias nnnorm_smul := nnNorm_smul`). The demo page
  rebuilt for #38489. `enginePortCheck.py` and `renderPortCheck.py` find all 35 recordings
  the same, as names' fields have no `p`. #101's branch is not changed: `shippedCheck.py`
  finds those 6 differing from it, and none from a copy with the port (item 4, waiting on the
  user). 478 tests, one new, for an `Iff` alias.
* **2026-11-20: the same on #101's branch**, `b1cfa4b`, pushed with the user's yes: the
  change to `new_deprecation`, its test reworded, and one new for an `Iff` alias.
  `shippedCheck.py` finds no recording differing, of 3,218 items; `tests/decls_diff`, 239, of
  which the comparator's 119. #101's description gives the new count.
* **2026-11-20: where the 9 aliases past a `protected` target are written** (item 4), read
  from mathlib4 at each recording's head: every one inside its namespace, under its short
  name, with the short target, `alias nnnorm_map := nnNorm_map` in `namespace
  LinearIsometry`. The warning's line is right for each. #45536's author fixed all 7 there,
  qualifying the target (`protected alias nnnorm_map := LinearIsometry.nnNorm_map`, at
  `2b37ec6`), as #45735's did its 2 (`f4060b5`).
* **2026-11-21: PR 0 built** on `api-fingerprint/refactor` (`71e4993`, `8ca32e2`,
  `c758698`), cut from PR 1: `dump.sh` and the package at `k` and `m`, the reader with
  `decls.txt`, the core, names listing `removed` and `added`, the old section rendered from
  the delta's `names`, and `declsDiff.py` as a wrapper. The same bytes as master's dump on all
  of `Mathlib`, and as master's `declsDiff.py` on all 35 recordings (`refactorCheck.py`, 294
  runs). 171 tests in mathlib-ci's two suites.
* **2026-11-24: PR 0 timed on hosted runners** (run 45502337503, `ci-dev/api-refactor-timing`,
  pushed with the user's yes). `dump.sh`, building the core from nothing, was 1.1–2.7 s faster
  than master's dumper in every round, and wrote the same bytes. `declsDiff.py` was 0.6–0.8 s
  slower and 16 MB larger (402–404 MB), with the same outputs on three pairs of dumps of all
  of `Mathlib`.
* **2026-11-24: PR 0's description drafted**, `PR0_DESCRIPTION.md`, for the user to
  rewrite: what PR 0 holds, a line on each unused phase and slot, how it was checked, and the
  hosted runners' numbers.
* **2026-11-27: `OLEAN_PLAN.md`**, from a discussion with the user of dumps, live workers and
  an outside checker that reads the base's oleans. It holds the probe (P1 to P6), the six
  recordings it runs on, and the decision and build that follow. Measured for it on
  `.worktrees/arch-master`: master's per-module `.olean.hash` list is 156 KB gzipped for 8,729
  modules.
* **2026-11-27: the olean probe, P1 to P3** (`oleanProbe/`, `OLEAN_PLAN.md`, *Results*,
  `FINDINGS.md`, *Statements from the base's oleans*). The checker reads the base's public
  `.olean`s and grades each constant in the head's environment. On #46072 it reports the 8
  proofs inside definitions, graded `proofs`, and nothing else (`bb27f78`); on all six
  recordings recall is complete. From them: hygienic binder names compared as equal, the
  `deps` grade, the `inst` flag, unsafe constants kept (the user), the environment leaked at
  exit, parallel fetching, and selection from master's list alone (`hashlist.py`).
* **2026-11-27: the olean probe, P4, on hosted runners** (`OLEAN_PLAN.md`, *Cost on hosted
  runners*; `oleanProbe/p4/run-46100459286.txt`). mathlib-ci run 46100459286, from
  `ci-dev/api-olean-timing` at `f7d9363`, pushed with the user's yes over HTTPS. On three
  runners, the checker took 1.7–2.3 s on #46072's 9 modules and 7.9–13.6 s on #45526's 136, in
  4.7–4.8 GB. With every module selected it took 76–145 s in 7.2–7.4 GB, after 34–48 s fetching
  and unpacking 426 MB of the base's archives. Its rows were the laptop's. Checking every module
  added no row to #45526's.
* **2026-11-27: the olean probe, P5, the base view** (`OLEAN_PLAN.md`, *The base view*;
  `oleanProbe/baseview.sh`, `p5.sh`). `importModules` with the base's files for the modules
  whose olean files differ (`--arts`, new in `apiFingerprint.lean`) imports the base's
  environment from the head's build. On all six recordings the dump from it passed
  `rebuildDumps.py` against the recorded base, with only `src` moved: 28 to 873 modules' archives,
  2.1 to 68 MB, and no checkout or build of the base.
* **2026-11-28: the olean probe, P5, all of `Mathlib` and the guard** (`OLEAN_PLAN.md`, *All of
  `Mathlib` against a real base*, *The guard*, *Both environments in one process*;
  `oleanProbe/results/44270/`). On #44270 (base `389347a7c1c`, head `6066db18d42`, v4.35.0-rc3)
  the base view's dump of all of `Mathlib` equalled the real base's on 357,601 declarations and
  8,595 modules, `src` of 3 apart (`p5pair.sh`). #44270 changed `TranslationInfo`, and the
  checker's new `--guard`, by type, withholds the translations there and nowhere in the six
  recordings; the first guard, by module, fired falsely on #46196. Read unguarded, the base's
  translation entries came out right by luck of layout (`p5/translationGuard.lean`). As bytes
  (`entrydiff`, new), every module with translations differed. One process held both
  environments (`p5/twoEnvs.lean`).
* **2026-11-28: question 3 answered** (*Answered by the user on 2026-11-28*): (d), rendering in
  Lean once measured, PR 0 held. `OLEAN_PLAN.md`'s build sketch rewritten for (d) as *Building,
  for (d)*, proposed. `ARCHITECTURE.md` and `CI_INTEGRATION.md` say what the answer changes.
* **2026-11-28: the renderer's cost, on the laptop** (`OLEAN_PLAN.md`, *The renderer's cost*;
  `renderProbe/`). A Lean port of `apidiff`'s Markdown rendering at names' fields, with its own
  JSON reader (`Lean.Json` sorts keys) and SHA-256. Its output equalled the Python's on the 35
  recordings' deltas and two of all of `Mathlib`, three ways each. It took 1.2–1.8 s on 96–114 MB
  deltas against 1.9–3.6 s, in a 3.2 MB binary; one importing `Lean.Data.Json` is 116 MB. The
  hosted runners' workflow (`p0/render_timing.yml`) and a synthetic 114 MB delta
  (`p0/synth.py`) are ready, not pushed.
* **2026-11-28: the renderer's cost, on hosted runners** (`OLEAN_PLAN.md`, *The renderer's cost
  on hosted runners*; `renderProbe/p0/run-46124757433.txt`). mathlib-ci run 46124757433, from
  `ci-dev/api-render-timing` at `baca404`, pushed with the user's yes over HTTPS. On three
  runners: the Python's bytes on 35 deltas and the synthetic one's hash; 1.21–1.50 s and 704 MB
  on 114 MB; a 7.1 MB binary, reproducible; a 5.3 MB release asset in 0.24–0.27 s; a toolchain in
  14–19 s from GitHub or the Actions cache alike, and the build in 2.3–3.3 s.
* **2026-11-28: step 2 begun; the renderer in the tool's package** (`OLEAN_PLAN.md`, *The
  renderer, in the package*). `api-fingerprint/tool` from mathlib-ci master `b712eb8`, in
  `.worktrees/api-tool`; `f006b93` adds `scripts/pr_summary/apidiff/` with the probe's renderer
  made whole (text, commit links, layout options) and hardened for an untrusted delta. 323 of
  323 renderings the Python's bytes (`leanRenderCheck.py`, new), 13 hostile deltas as meant,
  1.1–1.3 s on deltas of all of `Mathlib`, and `lake test` (72 renderings) passing at six
  toolchains, v4.35.0-rc3 to v4.37.0-rc1.
* **2026-11-28: step 2's second commit, reading both sides** (`OLEAN_PLAN.md`, *Reading both
  sides*). `73ed210` on `api-fingerprint/tool`: `apidiff index` and `apidiff run`, which
  selects, fetches, checks and imports the base view beside the head. `leanSidesCheck.py`
  (new): on the six recordings, twice, `index` equals each head's snapshot and `run` selects
  what `baseview.py` listed, with #46196's 873 archives also downloaded (2.2 s); on two small
  projects built from source, the selection, the base view, and three refusals. Selection
  0.3–0.7 s; imports 15–27 s and 13–14 s on the laptop, in about 6 GB. Disk freed with the
  user's leave, 16 to 30 GB.
* **2026-11-28: step 2's third commit, the engine with names** (`OLEAN_PLAN.md`, *The engine,
  names and the delta*). `af04b6e` on `api-fingerprint/tool`: the core's Python engine, delta
  and names feature ported to Lean, `run` writing the delta or text, and `explain`.
  `leanEngineCheck.py` (new): the Python's delta, byte for byte, on two small projects reaching
  all eight names classes, on the six recordings on all of `Mathlib` (full dumps of both sides
  by the core dumper), and on #44270 at v4.35.0-rc3, each on the selected modules and on every
  module. Reading each side straight after its own import cut its read from 37 s to under 1 s.
* **2026-12-01: the tool's first case study, #46828** (`data/case-studies/46828/README.md`).
  Deleted deprecations, 156 modules, at v4.37.0-rc1. 507 removals or renames (518 declarations)
  and 1 `congr_simp`, CI's +0 −519; both deltas the core's Python's bytes. 510 of the 518 were
  deprecated (`deprecated.lean`, new); 6 of the 8 others are `@[simps!]` lemmas of deprecated
  definitions, which the PR's description does not mention. On the laptop, while paging, `run`
  took 68 s and 5.5 GB, of which the head's read 48.5 s, and needed 14.4 MB of the base's
  archives. The prototype (`caseStudy.sh`, 223 s with `semhash` built for v4.37.0-rc1): "mixed:
  removals + statement changes + deprecation removal + docstring changes", the 8 flagged, 510
  deprecated removals, 4 module docstrings, and 2 bodies that differ only in `unreachable!`'s
  line number. Recorded with the tool's files beside it (`tool.*`); `Test46828` pins both.
  `shippedCheck.py`, `enginePortCheck.py`, `renderPortCheck.py`, `refactorCheck.py` and
  `leanRenderCheck.py` find it the same.
* **2026-12-02: item 6, the hasher's choices before the tool's statements PR** (the user's
  "let's make sure we have an item to go over this"). Its agenda: `panic!`'s source position,
  read in `elabPanic` at v4.37.0-rc1, which `unreachable!` and `assert!` share; the hasher's
  erasures against the P1 checker's, read in `OleanCheck.lean`; `te`; `_unsafe_rec` and
  matchers; docstrings; `semhash`. `OLEAN_PLAN.md`'s step 4 waits on it.
* **2026-12-02: item 7, statements graded by implication, for later** (the user's "Let's just
  add this to the list of future items for now", after #46853): generalisation, weakening,
  restatement or other, by applying each side's lemma to the other's statement.
* **2026-12-02: the tool's second case study, #46853** (`data/case-studies/46853/README.md`).
  Derivatives generalised to topological vector spaces, 2 modules, at v4.37.0-rc1. The
  prototype (`caseStudy.sh`, 131 s): "mixed: statement changes + binder permutations", 67
  statements changed, each the normed instances replaced by weaker ones (checked here), 48 of
  them on no line of the diff; `UniqueDiffWithinAt.eq_deriv`'s instances reordered; 10 proofs
  that use the 67. The tool, on 130 selected modules and on every module alike: nothing, as
  CI's +0 −0 and steps 2a and 2b. Two untouched modules among the 130 have new public oleans
  with every constant the same, internal ones included. On the laptop, while paging, `run` took
  134 s, the head's read 43.6 s. `Test46853` pins both; `shippedCheck.py`,
  `enginePortCheck.py`, `renderPortCheck.py`, `refactorCheck.py` and `leanRenderCheck.py` find
  it the same.

## Environment

* **Toolchains** in `~/.elan`: v4.21.0-rc3, v4.28.0, v4.29.0, v4.33.0-rc2, v4.34.0-rc2,
  v4.34.1, v4.35.0-rc3, v4.35.0-rc4, v4.36.0-rc1, v4.36.0-rc2, v4.36.0, v4.37.0-rc1.
* **Worktrees.** Remove a mathlib4 one with `git -C ../mathlib4 worktree remove --force PATH`.
  * `.worktrees/api-probe`, at this repository's root (`/.worktrees/` is in
    `.git/info/exclude`), is a **mathlib4** worktree, left by `redump.sh` and since used for
    probes, at `b1a7aaf280d` (#46064's head) since that case study. Its `.lake/build`, 8.1 GB,
    was removed on 2026-11-18 once the `.olean` hash was recorded, and #46064's two runs
    fetched 2.7 GB of oleans back, those its 48 modules import; `.lake/packages` is kept.
    Check `git log -1` before using it.
    `runPR.sh` and `caseStudy.sh` run `cache get` before each dump; before a dump by hand, do
    the same (`DEVELOPING.md`, *Gotchas*).
    **Moved 2026-11-19 by the user's run of #46167** to `093debd93f2` (#46167's head, on
    mathlib4's `bump/v4.37.0`, v4.37.0-rc1), with 5,924 Mathlib oleans in a 5.2 GB
    `.lake/build`. The user ran #46196 the same day, perhaps here too.
    **Moved 2026-11-20 by #45667's run** to `4d26ba52ae3` (#45667's head, from the fork,
    v4.36.0-rc2), with a 1.3 GB `.lake/build` after it. That run's `cache get` used a
    `MATHLIB_CACHE_DIR` in the session's scratchpad, 159 MB, so `~/.cache/mathlib` was not
    touched.
    **Moved 2026-11-20 by #45788's run** to `8c0fc72502a` (#45788's head, from the fork,
    v4.36.0), with a 2.6 GB `.lake/build` after it. Its `cache get` too used a scratchpad
    `MATHLIB_CACHE_DIR`, 232 MB.
    **Moved 2026-11-27 by the olean probe** (`oleanProbe/probe.sh`) through each probe PR's
    base and head, and left at `a055f0b5e13` (#46196's head, v4.36.0), with all of `Mathlib`'s
    oleans in a 6.7 GB `.lake/build`. Its `cache get`s used a scratchpad `MATHLIB_CACHE_DIR`.
    **Moved 2026-11-27 and 28 by P5** through the six recordings' heads and #44270's base and
    head (v4.35.0-rc3), then put back at `a055f0b5e13` with all of `Mathlib`'s oleans. Its
    `cache get`s used scratchpad `MATHLIB_CACHE_DIR`s.
    **Moved 2026-11-28 by `leanSidesCheck.py recordings`** (step 2, commit 2), twice, through
    the six recordings' heads, and left at `a055f0b5e13` (#46196's head, v4.36.0) with all of
    `Mathlib`'s oleans. Its `cache get`s used the first olean session's scratchpad
    `MATHLIB_CACHE_DIR`, which holds the six recordings' archives.
    **Moved 2026-11-28 by `leanEngineCheck.py`** (step 2, commit 3), twice, through the six
    recordings' bases and heads, then #44270's head (`6066db18d42`, v4.35.0-rc3, from P5's
    `mcache44270`), and put back at `a055f0b5e13` (#46196's head, v4.36.0) with all of
    `Mathlib`'s oleans, 6.7 GB.
    **Its `.lake/build` was removed on 2026-12-02**, idle at `a055f0b5e13` since 2026-11-28,
    with the user's leave to clean up oleans ("Feel free to clean up unnecessary oleans");
    `lake exe cache get` there restores it, as `leanEngineCheck.py` does.
  * `.worktrees/arch-probe`, at this repository's root: a **mathlib4** worktree for the
    architecture probe, made 2026-11-19 at `724f52a7e07` (the test dump's commit), 1.0 GB. It
    has the oleans of the probe's 14 roots' cones only, all of them already in
    `~/.cache/mathlib`. Its `.lake/build` was removed on 2026-11-28, as `arch-master`'s.
  * `.worktrees/arch-master`, at this repository's root: a **mathlib4** worktree made
    2026-11-20 at master `5f78f9ce46f` (v4.37.0-rc1), with all of `Mathlib`'s oleans, a
    6.9 GB `.lake/build`. For dumps of all of `Mathlib` by each feature's port. Its `cache get`
    ran with `MATHLIB_CACHE_DIR` in the session's scratchpad, so `~/.cache/mathlib` was not
    touched. **Its `.lake/build` was removed on 2026-11-28** to free space, with the user's
    leave; `lake exe cache get` there restores it.
    **Moved 2026-12-01 by #46828's case study** through its base, `53925dda813`, to its head,
    `362a38243d3` (from the fork, v4.37.0-rc1), with all of `Mathlib`'s oleans, a 6.9 GB
    `.lake/build`. Its `cache get`s used a scratchpad `MATHLIB_CACHE_DIR`.
    **Moved 2026-12-02 by #46853's case study** through its base, `22acaf0314a`, and left at
    its head, `769b99907da` (from the fork, v4.37.0-rc1), with all of `Mathlib`'s oleans. Its
    `cache get`s used a scratchpad `MATHLIB_CACHE_DIR`.
  * `.worktrees/arch-probe-ci`: this repository's `ci-dev/api-arch-probe`, pushed: #99's tip
    with the probe and its timing workflow. Not for merging; delete it once the user agrees.
  * `.worktrees/api-core`: this repository's `api-fingerprint/core`, PR 1 of the rework, from
    master `b712eb8`. Local only. Not to be opened: PR 0 and 1a to 1c are cut from it.
    `git fetch origin` failed with an access error on 2026-11-21; `origin/master` was last
    fetched at `b712eb8`. Fetch before branching PR 0.
  * `.worktrees/api-refactor`: this repository's `api-fingerprint/refactor`, PR 0 of the
    rework, from master `b712eb8` (fetched 2026-11-21 over HTTPS with `gh`'s credentials).
    Local only. Its `apidump/.lake` holds the package built on v4.37.0-rc1.
  * `.worktrees/refactor-timing-ci`: this repository's `ci-dev/api-refactor-timing`, pushed
    2026-11-24 with the user's yes: PR 0's tip with its timing workflow, `432da53`. Not for
    merging; kept, as the user asked on 2026-11-27. On 2026-11-24 SSH to GitHub failed ("Permission
    denied (publickey)": the key could not be read). The push went over HTTPS with `gh`'s
    credentials: `git -c credential.helper='!gh auth git-credential' push
    https://github.com/leanprover-community/mathlib-ci.git BRANCH`.
  * `.worktrees/olean-timing-ci`: this repository's `ci-dev/api-olean-timing`, made
    2026-11-27 from master `b712eb8`, pushed 2026-11-27 with the user's yes: the olean checker,
    the base's hash list and P4's timing workflow, `f7d9363` (copies in `oleanProbe/` and
    `oleanProbe/p4/`). Not for merging; kept, as the user asked on 2026-11-27.
  * `.worktrees/render-timing-ci`: this repository's `ci-dev/api-render-timing`, made
    2026-11-28 from master `b4e1aba`, pushed the same day with the user's yes: `renderProbe/`
    and `render_timing.yml` at the root, `baca404` (copies in `renderProbe/p0/`). Not for
    merging. Its run left a 7-day artifact and two Actions cache entries, the binary and an
    822 MB toolchain, which expire unused after 7 days.
  * `.worktrees/api-tool`: this repository's `api-fingerprint/tool`, step 2 of
    `OLEAN_PLAN.md`'s *Building, for (d)*, from master `b712eb8` (fetched 2026-11-28 over HTTPS
    with `gh`'s credentials; the local `master` branch is behind, at `b4e1aba`). Local only.
    Its `scripts/pr_summary/apidiff/` has an untracked `lean-toolchain` (v4.37.0-rc1), ignored,
    for building it there; `.lake` holds that build. Three commits: `f006b93`, the renderer,
    `73ed210`, reading both sides, and `af04b6e`, the engine with names.
  * `.worktrees/refactor-testdump`, at this repository's root: a **mathlib4** worktree made
    2026-11-21 at `079459b1486` (the test dump's commit, v4.36.0-rc2), with
    `Mathlib.Order.Bounds.Basic`'s cone of oleans, a 1.1 GB `.lake`. Its `cache get` ran with
    `MATHLIB_CACHE_DIR` in the session's scratchpad. Its `.lake/build` was removed on
    2026-11-28, as `arch-master`'s.
  * `.worktrees/api-dumper`: this repository's `api-fingerprint/dumper`, step 2a's dumper PR,
    from master at `42b31a4`.
  * `.worktrees/api-comparator`: the comparator's 2a half, #101, on
    `api-fingerprint/comparator`. `ci-dev/api-comparator-timing`, local, is that branch at
    `b162a53` with the timing workflow on top.
  * `.worktrees/api-hasher`: 2b, on `api-fingerprint/hasher`.
  * `.worktrees/related-dependency-prs`: not this work's.
  * `../mathlib4/.worktrees/fix-add-deprecations`: `fix-add-deprecations`, source only.
  * `../mathlib4/ci-tools`: detached at this repository's `b286c7e`, for editing the Lean files
    (`DEVELOPING.md`).
* **Branches pushed for the measurements** (2026-11-12): mathlib4's `ci-api-dump-2a-dry-run`,
  `ci-api-dump-2b-nov-dry-run` and `ci-api-dump-2b-dry-run`, each master `1d2d28f3e26` with
  the pin moved, also local in `../mathlib4`; and #45710's `ci-api-jsonl-dry-run`. None is
  for merging. Kept while #99 is reviewed (the user, 2026-11-12); artifacts expire after 7
  days.
* **`semantic_hash`** is checked out at `../semantic_hash`. `semhash` builds live in
  `~/.cache/mathlib-api-fingerprint/`, one per toolchain and hasher version: v4.35.0-rc4,
  v4.36.0-rc1, v4.36.0-rc2 and v4.36.0 (built by the user's #46196 run). Rebuild with `semhash/build.sh TOOLCHAIN DEST`.
* **Disk:** 26 GB free on 2026-12-02 after #46853's case study, from 15 GB. With the user's
  leave to clean up oleans, `api-probe`'s 6.7 GB `.lake/build` and, from #46828's scratchpad
  (`97956e39…`), its archives (868 MB) and unpacked base view (224 MB) were removed; its base
  index, deprecated list, core dumps and scripts are kept. This session's scratchpad holds
  0.7 GB, the archives and the tool's work directories. Swap at 12 of 13 GB after, 16 of 17
  GB during the runs.
  Before that: 15 GB free on 2026-12-01 after #46828's case study, from 26 GB: `arch-master`'s
  6.9 GB `.lake/build`, 1.2 GB in the session's scratchpad (the base's index, two core dumps and
  the archives), and swap grown from 5 to 8 GB.
  Before that: 28 GB free on 2026-11-28 after step 2's third commit (24 GB at its lowest). Its
  scratchpad (`34e6587e…`) keeps the full core dumps of the six recordings' sides and #44270's reduced ones,
  531 MB, which `leanEngineCheck.py recordings --reuse` reads again.
  Before that: 30 GB free on 2026-11-28 after step 2's second commit and a cleanup the user
  allowed. It had fallen to 8.8 GB, mostly to swap: the laptop has 16 GB of memory, other
  programs held 17 GB of swap, and the tool's two imports of `Mathlib` reach 8.7 GB of memory
  footprint. Removed: three worktrees' `.lake/build` (above, 7.7 GB), P5's unpacked base views
  and dumps, its `pair44270/base`, the olean checker's base oleans, and old renderer probes'
  outputs, all of which can be made again. Kept: the first olean session's snapshots and
  `mcache` (3.5 GB, the six recordings' archives), and #44270's archives (`mcache44270`) and
  dumps, which step 2's third commit checks against. P5's selection lists are now in
  `oleanProbe/results/LABEL/p5.ltars.txt`.
  Before that: 21 GB free on 2026-11-28 after P5, from 18 GB before it (15 GB at its lowest).
  Before that: 19 GB free on 2026-11-27 after the olean probe (13 GB at its lowest), from 21 GB before it.
  Before that: 29 GB free on 2026-11-21, after PR 0's checks and `refactor-testdump`'s 1.1 GB.
  Before that: 31 GB free on 2026-11-20, after #45788's run; 37 GB before it.
  Before that: 40 GB free on 2026-11-20, after #45667's run.
  Before that: 42 GB free on 2026-11-20, after `.worktrees/arch-master`'s 6.9 GB; 51 GB before
  it. `~/.cache/mathlib` was 0.7 GB, emptied by something outside this work.
  Before that: 3.5 GB free on 2026-11-19, after the probe, against 4.1 GB before it; it was
  11 GB after #46064's runs on 2026-11-18. Most of the drop was not this work's (see
  `api-probe` above). `~/.cache/mathlib` is 6.6 GB.
  Before that: 11 GB free after #46064's runs on 2026-11-18. It was 19 GB, from 11 GB, once
  `.worktrees/api-probe/.lake/build` was removed; the worktree is now 3.2 GB.
  `~/.cache/mathlib` is 5.5 GB after #46064, and was 5.3 GB (3.5 GB on
  2026-11-12), 0.7 GB of it written since 2026-11-17, mostly the `.olean` hash's `cache get`
  of both sides. It is shared with other mathlib work, so it was left. It has swung between 4
  and 31 GB with things outside this work, so check before a batch of runs.
