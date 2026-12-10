# The plan: one Lean tool that reads both sides from the oleans

This is the only plan. Each step below carries its state. How the tool works is in
`ARCHITECTURE.md`, the evidence in `FINDINGS.md`, and the working state (branches, worktrees,
what waits on whom) in `STATUS.md`. The plans before this one, and why they gave way, are in
`HISTORY.md`.

## The goal

The declarations diff in mathlib's PR-summary comment lists the names a PR adds and removes,
and nothing else. The tool says what changed about each declaration: its kind, its
deprecation, its attributes, its docstring, `protected` and `meta`, whether it is generated,
its translations, its statement and its value. It names the PR's overall shape, and flags what
a reviewer should look at, such as a name removed without a deprecation.

What Bryan asked of it:
* configurable and extensible, usable by projects other than Mathlib, and runnable locally as
  a tool (2026-11-18);
* diffs that anyone can run locally with only what Cache serves publicly (2026-11-27);
* a comment that is easy to understand without a guide; a link to fuller documentation is a
  last resort (2026-11-15).

## The shape

* **In mathlib4's `post_steps`**, which runs PR code and already has the head's oleans, the
  tool computes the merge base's archive names from its source, as Cache does, fetches those
  that differ from the head's, and keeps the modules whose olean files differ. It imports the
  head's environment and the **base view**, the base's environment made from the head's build
  and those archives, in one process. It explains and compares, and writes the delta:
  untrusted data, as the dump is today.
* **In the posting workflow**, which is trusted and edits the comment, `apidiff-render`, a
  binary from the tool's repository, renders the delta as Markdown.
* **Locally**, the same command in a project checkout gets the base from Cache's archives in
  the same way, or reads a base's build directory, and prints text.
* **In other projects' CI**, the same two stages run from the tool's GitHub actions, with the
  base built in a worktree from the head's build.
* **Where it lives:** a repository of its own, `leanprover-community/apidiff` (step 8).
  mathlib4's glue stays in mathlib-ci, and so do this work's plans and docs.

## Decisions

Bryan's so far, with their dates; one of adomani's will say so. A decision that changed is
written as it now stands. **Proposed** marks an answer shown to Bryan or adomani and not yet
agreed: confirm it before acting on it.

Since the olean probe (FINDINGS.md, *Phase 3*):
* **Statements are graded from the base's oleans**, in the head's environment, in place of the
  dumper's structural hashes, `--pp` and `semhash` (2026-11-27).
* **No grade is called cosmetic** (2026-11-27; Bryan confirmed this reading). The tool
  reports facts about each part of a declaration, and the statements feature turns them into
  classes, as the prototype's tiers did. The comment keeps its sections by part. The facts the
  P1 checker has:
  * **kind**, as declared (`privateConstKindsExt`);
  * **universe parameters:** their number (`lp`), their names, and their declared order
    (`uord`);
  * **statement:** whether it is structurally equal; if not, whether the difference is
    confined to binder names (`ba`, `bx`), binder infos (`bi`), instance-implicit arguments (`inst`,
    an instance path), the arguments of constants whose own types changed (`deps`, `dc`), or
    proofs inside it; otherwise the first transparency at which it is defeq, or none; the
    constants only one side mentions (`c`); and the head symbol `rw` keys on (`key`);
  * **reorder**, of a statement: whether it is equal by those steps once the base's leading
    binders are put in the head's order, paired by name where their types agree, and then by
    type (`ro`, `rg`);
  * **value** of a definition: the same steps, without the reorder.
* **(d): one Lean tool that reads both sides from the oleans** (2026-11-28). It was chosen over
  (a) facts in Lean with the rest in Python, (b) everything after the dump in Lean in the
  posting workflow, and (c) the analysis in Lean in `post_steps` beside a dump of the base.
  What decided it: with (d) a local run needs only what Cache serves, by the same steps as in
  CI, so one tool serves both. Master publishes no dump.
* **Rendering in Lean, as a binary the posting workflow runs**, once its cost was measured
  (2026-11-28). Measured: step 0.
* **PR 0 is held** (2026-11-28). Maintainers are not asked to review Python that (d) replaces.
  Its branch is kept, and it opens only if (d) stalls. PRs 1a to
  1c are not opened; their content is ported into the tool.
* **No cap on the modules checked** (2026-11-27). A wide PR is checked in full; how the comment
  shows a huge diff is for the rendering to solve.
* **The bump path is planned, and not built now** (2026-11-27): step 6.
* **2b's hasher branch is kept**, for the bump path and related tooling (2026-11-27).
* **mathlib-ci #99, #101 and #107 close** (2026-12-06: "We can close #107 and the other
  mathlib-ci PRs I think. We'll open new PRs for the integration if necessary"); Bryan closed
  them that day. The tool replaces #99's dump and #101's comparator, and #107's content went to
  the tool's repository (step 8, 1).
* **Unsafe constants are kept** by the checker, though the dumper skipped them (2026-11-27).
* **Statements' PR waits** until the hasher's choices have been gone over with Bryan
  (2026-12-02, after #46828: "let's make sure we have an item to go over this (and other
  subtleties of the hasher) before we open PRs for that part of the code in the new tool").
  The agenda is under *Open questions*.
* **Grading statements by implication is a future item** (2026-12-02, after #46853: "Let's
  just add this to the list of future items for now"): step 7.
* **The tool serves local runs before the wiring** (2026-12-03, after asking whether users
  could run the tool on their own PRs once it is in mathlib-ci: "Let's add this to the plan").
  A local run had to build the base first, so the tool first learned to get the base without
  an index: step 2, whose PR to mathlib-ci was #107, and whose content is now apidiff's
  (step 8).
* **Renames, and a comment phrased by them, are planned in the tool, not the prototype**
  (2026-12-03, after feedback on #46082's posted comment that *older deprecations re-pointed*
  was unclear: "detect obvious renames (new name with the same body as an older name +
  deprecation of the older name) and perhaps phrase things in terms of those … Let's not build
  all this at once … I think we might end up adding this to the new tool, not the old
  prototype?"): step 4, *Deprecations, then renames*.
* **Binder names, after #46981** (2026-12-05: Bryan accepted four proposals, "accept 1-4").
  #46981 renames the binders of 9,599 statements, and its build broke on two named arguments
  it missed. The work is step 4, *Binder names and reorders*, and step 2's PR.
  * **Binder names are graded, not erased.** The statements feature reports a renamed binder
    as a fact, as the checker does. Of the hasher's choices (*Open questions*), this settles
    binder names only.
  * **Binder renames are listed one line per renaming**, saying that named arguments change:
    "9,599 declarations rename their binders, so named arguments to them change: `α` → `X` in
    8,553, …".
  * **A reorder whose binders are also renamed reads as a reorder**: the renaming is undone
    before the reorder test, so that #46981's 3 read as #45083's 4 do.
  * **Where the tool compares less than the whole API, its shape line says "no change
    found"**, not "no API change". The headline keeps its note of what was compared.
* **What the tool can work around goes in `IDEAS.md`, not in this plan** (2026-12-05, after
  asking where the line was: "since we're aiming to get a minimal working version of the tool
  done quickly, we should put things in IDEAS.md if they can be worked around reasonably").
  This plan keeps what the tool needs from outside it.
* **Master's index goes in `IDEAS.md`** (2026-12-05: "Yes, let's move the cache index to
  IDEAS.md as well"). The wiring gets the base without an index, as a local run does (step 1).
* **Binders that share a name are checked outside the tool** (2026-12-05, after the scan of
  `Mathlib` for them: "As this is something which will live outside the tool, let's put it in a
  separate doc"): as a Mathlib linter, in `IDEAS.md`. On #46981 a check against the base would
  have found the two `Y`s and nothing else (FINDINGS.md, *Binders that share a name*), but
  only a linter sees declarations new in a PR.
* **The tool moves to a repository of its own** (2026-12-06, after step 8's probes: "let's
  make a plan for putting the new tool in a new repo"), with GitHub actions for mathlib4,
  projects downstream of it and Lean projects in general. It is in leanprover-community ("the
  tool will definitely be under leanprover-community"), as `apidiff` ("Let's just stick with
  apidiff for now", after other names were suggested). Bryan and adomani had leaned towards
  the move after talking it over, and asked for the probes first (2026-12-05). The plan is
  step 8.
* **Bryan makes the repository and releases from it** (2026-12-06: "I'll create the repo and
  I'll take care of releasing (possibly with some scripts that can be triggered by CI)").
* **`update_dependencies.yml` moves the apidiff release that mathlib4 runs** (2026-12-06:
  "Yes, update_dependencies.yml is fine"). mathlib4's workflows name each outside action by a
  commit (`uses: OWNER/REPO/PATH@SHA`), so a release reaches mathlib4 only when that commit
  moves. The daily job, which today moves only mathlib-ci's commit, moves it to the latest tag
  too. It matters most on a toolchain bump: the action builds the pinned release at mathlib4's
  new toolchain, and where it does not build, the comment is left out until the commit moves.
  Which release a project runs is separate from the toolchain it is built at (step 8, 3).
* **Runner resources are for outside users to judge** (2026-12-06: "We can leave worrying about
  runner resources to any outside users themselves").
* **The tool's repository holds only the tool in Lean**, with the actions that run it, and none
  of this work's plans (2026-12-06: "I'd like the new repo just to contain work on the new
  tooling written in Lean"; and "I'm a bit hesitant to put too many "raw" plans in a community
  repo without some more thinking. Maybe let's keep them out of apidiff until we've figured out a
  more mature contribution process"). The Python stays in mathlib-ci: the prototype, the Python
  core of PR 1, #101's comparator, and the checks that compare the tool with them (step 8, 9).
  So do these docs, which may guide work in apidiff from here.
* **apidiff starts from one commit, a copy of the package**, not its extracted history, which
  stays on `api-fingerprint/tool` on Bryan's fork (2026-12-06: "I'd like a fresh start in
  apidiff without too many logs / references to the history"; "let's keep those branches on my
  fork"). Its branch is `main` (2026-12-06).
* **Features go to apidiff as PRs, each with its own test cases** (2026-12-06: "I like the idea
  of adding features to the tool as PRs. Perhaps we can add the relevant test cases as we go
  too?"). The first commit carries only the renderings `lake test` checks today.
* **apidiff's first PR is its end-to-end tests, and then its first tag, `v0.1.0`** (2026-12-06:
  "OK, please proceed", to step 8, 2 as shown: a test driver in Lean, the five small projects of
  `leanEngineCheck.py small` and `leanSidesCheck.py small` committed as cases with their
  outputs expected, and the tag holding #107's content).
* **Next in apidiff: step 8, 9, then the gate's fix** (2026-12-09: Bryan chose "8.9, then gate
  fix" of four next steps shown; the others were the gate's fix alone, fields that features
  register, and step 8, 3 to 7). The checks here read the clone of apidiff first, so that they
  see the fix, which is then apidiff's second PR (step 4).
* **apidiff's comments and `README.md` are rewritten to follow *Write plainly*, in a PR of
  their own** (2026-12-10, after Bryan merged apidiff #2 with its comments rewritten: "I've
  merged #2, let's start that PR"). The rules are in `.claude/CLAUDE.md`. The PR changes no
  code (step 8, 10).
* **apidiff's comments do not refer to the Python prototype** (2026-12-10: "I don't think
  there's much value to keeping those references; let's drop them"). They mentioned it 28
  times, in 13 files, and apidiff #3 removed them all. A comment can still name Python's
  standard library where it defines what a function does, as for `pySpace` (step 8, 10).
* **Next in apidiff: fields that features register, in a PR of their own, then deprecations'
  port** (2026-12-10). Bryan chose this of four next steps shown. The others were the fields
  as the first commit of deprecations' PR, the `run` and `render` actions (step 8, 6 and 7),
  and an end-to-end case for `--base-commit` (step 8, 2). The fields' PR changes no output
  (step 4).

Carried over from the earlier plans (`HISTORY.md`), and still in force:
* **The comment ships behind a label and always exits 0.** Which findings are trustworthy
  enough to gate on is decided once it has run on live PRs for a few weeks; a gate is then a
  finding set to `error` in the profile.
* **The design's parts** (2026-11-19): three stages, with the delta, versioned, between the
  analysis and the rendering; analysis as Explain, which links base names to head names, then
  Compare on the links; the feature as the unit of code; every sentence from a phrasebook; a
  profile per project.
* **The headline says what it cannot vouch for** (2026-11-19). Where fewer of the profile's
  `[coverage]` entries were compared than not, it says which were ("only names, modules and
  kinds are compared"); otherwise, which were not.
* **A proof is listed as changed only where the PR's diff touches its declaration**
  (2026-11-18). The span runs from the declaration's line to the next declaration's line in its
  module. Not built; check the span on an unpruned recording when it is (FINDINGS.md, *Proofs
  changed, and the PR's diff*).
* **Timing is measured on hosted runners, not the laptop** (2026-11-15), from a branch named
  `ci-dev/…`, pushed only with Bryan's yes.

What the prototype reports, class by class, is its behaviour (`DESIGN.md`), which the features
port. Where a choice there is still for Bryan to confirm, it is under *Open questions*.

## The steps

As of 2026-12-10. Each step's evidence is in FINDINGS.md, *Phase 3*.

0. **The renderer's cost in the posting workflow. Done** (2026-11-28; FINDINGS.md, *The
   renderer's cost on hosted runners (step 0)*). The Lean renderer writes the Python's bytes. On
   hosted runners it renders a 114 MB delta in 1.2–1.5 s, from a 7.1 MB binary (2.0 MB
   gzipped) that links only glibc and builds reproducibly. A release asset of that size
   downloads in a quarter of a second; a toolchain takes 14–19 s, cached or not.
   **Proposed, and left by Bryan for later:** the tool's repository (step 8) publishes the
   renderer as a release asset, built by its own workflow from a tagged commit. The `render`
   action downloads it and checks its sha256, which the caller pins beside the action's commit.
   If the download fails, it builds from source, in 17–23 s, which is all it does at first
   (step 8, 7).
1. **The base without an index. Built** for local runs in step 2's PR, as `apidiff run
   --base-commit`; the wiring uses it too (*Decisions*, 2026-12-05). The base's archive names
   are computed from the base's source as Cache computes them, and every archive whose name
   differs from the head's is fetched and its hashes compared. On a PR that rebuilds everything
   that is up to 426 MB, which took 34–48 s to fetch and unpack on hosted runners (P4). The
   tool has done it on the laptop only (FINDINGS.md, *The base without an index (step 2, its
   PR)*), and no end-to-end test runs it yet (step 8, 2); its time on hosted runners comes with
   step 3. An index for each master commit would spare fetching the archives whose files turn
   out the same, and is in `IDEAS.md`.

   CI builds only the last commit of a bors batch, so a merge base inside a batch has no
   archives, as it has no dump today (#45354).
2. **The tool with names only. Built** (2026-11-28) on `api-fingerprint/tool`, in three
   commits: the renderer (`f006b93`), reading both sides (`73ed210`), and the engine with names
   (`af04b6e`). Its deltas are the Python core's bytes on two small projects that reach every
   names class, on the six probed recordings, and on #44270 on all of `Mathlib`, comparing the
   selected modules and every module alike. Not done: counting which of the other 29
   recordings still have both sides' archives in the cache; time and memory on hosted runners,
   which come with step 3. Three case studies have run it since, #46828, #46853 and #46082
   (`data/case-studies/`). On #46082, a rename, it lists the 114 new names as new
   declarations, since deprecations are not ported yet (step 4).

   **Its PR to mathlib-ci, for local runs**, before any wiring (*Decisions*, 2026-12-03):
   **mathlib-ci #107**, opened as a draft on 2026-12-03 from `api-fingerprint/tool`, and closed
   on 2026-12-06 with the move. Its content is apidiff's first commit (step 8, 1), and is in
   its first tag, `v0.1.0` (step 8, 2). It carries the tool with:
   * **the base without an index:** `apidiff run --base-commit REV` gets the base itself, by
     step 1's route, from the base's source in git, without switching the checkout. On
     #46853 the index it makes, its selection and its delta are those of the base's own build;
     on #46277, a module split, it reads both sides where an index from `cache lookup
     'Mathlib.+'` could not import the base (FINDINGS.md, *The base without an index (step 2,
     its PR)*). The wiring uses the same code (step 1);
   * **a scheduled build** in mathlib-ci's own CI, `test_apidiff.yml`: weekly and on each
     change to the package, `lean-action` builds it at mathlib4 master's toolchain and runs
     `lake test`. It needs no change to mathlib4. It passes on #107 at v4.37.0-rc2, in 38 s
     (run 47120643074), once `0b046cb` committed the package's `lake-manifest.json`, which
     lean-action requires: the same bytes as Lake writes at v4.35.0-rc3 to v4.37.0-rc2,
     where the package builds and passes `lake test` on the laptop;
   * **a section of its `README.md`** on running it on one's own branch;
   * **the shape line "no change found"** where the tool compares less than the whole API
     (*Decisions*, 2026-12-05), in place of "no API change": `319518b`, on Bryan's fork since
     2026-12-06, and in apidiff's first commit. The Python core took the same edit (`7266d60`
     on `api-fingerprint/core`), and `leanRenderCheck.py` still finds the two byte for byte the
     same, 327 of 327.

   Left as they are: a toolchain or dependency bump stops a run (step 6). `apidiff run` has
   run on macOS, and on Linux on hosted runners in step 8's probe 3.
3. **The wiring**, the first visible step. Not started. mathlib4's `post_steps` runs the tool
   through its `run` action (step 8, 6) after the head's `cache get`, and the posting workflow
   renders the new comment through its `render` action (step 8, 7) when the label is set, and
   always exits 0. It gets the base as step 1 says, which the end-to-end tests are to reach
   first (step 8, 2). It times the tool on hosted runners. The weekly build at mathlib4
   master's toolchain is the tool's repository's (step 8, 1).

   **Proposed** (2026-12-03, from Bryan's question whether the tool could replace the
   Lean-aware diff's backend with nothing visible changed): a first wiring PR that changes
   nothing in the comment. `post_steps` runs the tool beside the dumper, with the base
   without an index (step 1). The posting workflow renders today's `+NAME`/`-NAME` list from
   the tool's names, through `declsDiff.py`'s own `render_override`, so that the bytes are the
   same by construction and the `render` action can wait. It falls back to the dumps where the
   tool stops (step 6) or fails to build, and writes any difference between the two to the step
   summary. It would bring the timings on hosted runners from live PRs, and would retire
   nothing while bumps fall back.
4. **One PR per feature**, to apidiff (step 8), each with its own test cases (*Decisions*,
   2026-12-06): deprecations; attributes; docs; modifiers with generated; translations;
   statements. Each ports the prototype's behaviour (`DESIGN.md`) and is checked against it,
   against #101's branch for the classes it has, and against the Python core where that has
   them (names only).
   `ARCHITECTURE.md`, *Where the earlier code goes*, maps each function to its feature.
   * **First, two PRs to the core**, from a read of `ApiDiff/` (2026-12-08):
     1. **The gate's fix**, apidiff's second PR (*Decisions*, 2026-12-09). **Merged** as
        apidiff #2, `57b17a6` (2026-12-10). The evidence is in FINDINGS.md, *The gate's fix
        (step 4, the core's first PR)*.
        * **The bug.** `analyse` (`ApiDiff/Engine.lean`) stops comparing a field when the
          extension behind it has no entries on the base or on the head. It cleared that field
          only on the side where the extension was empty. The Python core clears it on both
          sides (`reduce_rows`, `core/reader.py`).
        * **What a user saw.** With no matchers on the base, apidiff listed a new reserved
          name, such as `foo.eq_1`, as noise and not as new.
        * **The fix.** A new function, `gate`, clears every field that is not compared, on both
          sides. It clears the line number only on a side that has no declaration ranges.
        * **The tests.** apidiff's first unit tests, `ApiDiffTest/Unit.lean`, build both
          `Side`s by hand. The end-to-end cases cannot reach the bug, because `Init` has
          matchers of its own.
     2. **Fields that features register**, apidiff's next PR (*Decisions*, 2026-12-10), before
        deprecations' port. **Built** on apidiff's branch `registered-fields`, as `066b5ff`
        (2026-12-10). Not pushed.
        * **The problem.** The core named the names feature's fields itself, in `fedBy`,
          `Run.same`, `Decl.without`, `explain`, and the warning for an extension with no
          entries. A feature with facts of its own, such as deprecations' `dep`, could take
          part in none of them.
        * **The change.** Each feature registers its facts as `Field`s and its extensions as
          `Ext`s (`ARCHITECTURE.md`, *What a feature registers*). The places above use the
          registrations. `checkFeatures` also fails if two features declare one extension, or
          if a field depends on an extension that no feature declares. `Run.same` compares
          only the fields that `gate` compares.
        * **The checks.** The output does not change. `lake test` passes, and so do
          `leanEngineCheck.py small` and `leanSidesCheck.py small`. Eleven new unit checks use
          four small features of their own. Eight edits that broke the engine each made at
          least one of them fail. A second reader compared the new comments with the code; its
          findings are fixed in the commit.
        * **Where a feature keeps facts of its own type. Proposed** (2026-12-10), for
          deprecations' port. `Field` takes the type of the record that the fact is kept in.
          The `Side` keeps facts only in `Decl`, one for each compared declaration, so every
          field is a `Field Decl` so far.
          Deprecations' record would be like `{dep : Option DeprecationEntry}`. There are two
          ways to keep it:
          1. **Recommended:** the `Side` keeps it beside the `Decl`, as Lean's `Dynamic`, a
             value tagged with its type. The feature turns each of its fields into a field over
             `Decl`. Then `gate`, `Run.same`, `Side.lookup` and `explain` cover the new facts
             with no change, and the unit tests still build both sides by hand. The cost: the
             record derives `TypeName`, and each read is a cast that Lean checks at run time.
             Both work at v4.37.0-rc2 and at v4.28.0 (tried on a record holding a
             `DeprecationEntry`).
          2. The feature keeps two tables of its own type, for the base and the head, and reads
             them after `gate`. No cast is needed. But the engine needs a new interface, through
             which `Run.same` and `explain` reach the tables, and a phase that reads them.
   * **Deprecations, then renames** (*Decisions*, 2026-12-03). The port first, checked against
     the prototype as the others are. Then, in a PR of its own, since it changes the output, a
     deprecation that is a plain rename reads as one: *renamed*, "`old` → `new`", in place of
     *newly deprecated*, "alias → `new` (new name)". **Proposed:**
     * **The test:** the target is new in the PR, and the old name's statement at the base, and
       its value if it is a definition, with the PR's renames put in, is the same term as the
       target's at the head (`Expr.equal`, which counts binder names and binder infos). The
       renames put in are the candidates themselves, each with its sub-declarations
       (`old.match_1` → `new.match_1`); any that fails is dropped and the rest tested again, so
       a renamed definition whose value changed vouches for nothing that mentions it. Proofs
       are left out: a rename that also tidies its proof is still a rename, and a proof's
       `_auxLemma` constants are numbered by module.
     * **Its cost and its place:** both sides are in one process, so it is a substitution and
       an equality for each deprecation, with no `isDefEq`. It erases nothing but the renames,
       so it can only miss a rename, which then reads as the port does. It makes none of the
       choices on the hasher's agenda (*Open questions*), so it need not wait for statements'
       PR: it fills the hook that deprecations has for the old statement (`ARCHITECTURE.md`,
       *The phases*) with its strictest grade, and statements later grades what fails it. Its
       substitution is the one statements needs anyway (below).
     * **How it reads:** a shape component *renames*, and a headline such as "114 renames, each
       with a deprecated alias". A rename whose other checks fail (attributes, `protected`,
       `since`) is still one, flagged and listed first. An older alias re-pointed along one of
       the PR's renames goes under that rename, "the older alias `X` now points here too", and
       *older deprecations re-pointed* keeps only those that point elsewhere: all 11 recorded
       follow a rename (FINDINGS.md, *Rename chains*). The grouping by substitution (*Open
       questions*) would then make #46082's 100 one line.
     * **To measure first:** how many of the recordings' clean renames pass it. The
       prototype's hashes, which erase binder names, put all of #46082's 114 at T1 or T1s.
   * **Translations** read Mathlib's and Batteries' own extensions (`x`, and `al` for
     deprecations), which need their types. How that code joins the tool's process is designed
     with this PR, and so is how its cases get those extensions (step 8, 2). The guard by type
     (FINDINGS.md, *The guard (P5)*) decides whether the base's entries are decoded or compared
     as bytes.
   * **Statements** is where the P1 checker's code lands (`oleanProbe/OleanCheck.lean`),
     reporting its facts about each part. **Its PR waits** on going over the hasher's choices
     (*Open questions*). A statement or body that mentions a constant the PR renamed names, on
     the base's side, a constant the head lacks (`unknown`), so the renames that Explain finds
     must be substituted before grading. The dump had the same problem by hash: on #45536, 564
     of 570 deprecated aliases' statements differed only so.

     **Binder names and reorders** (*Decisions*, 2026-12-05), in this order:
     1. **The checker records each statement's whole renaming. Done** (2026-12-05;
        FINDINGS.md, *Each statement's whole renaming*). `ba` lists each renamed binder of the
        leading telescope, which named arguments address; `bx` counts the others, bound inside
        the statement or in a definition's value, which no caller names. On #46981 no grade
        changed, and `oleanProbe/binders.py` writes the line decided on from them. A term
        graded past the structural steps and the reorder test records neither.
     2. **The checker reads a reorder under renames as a reorder. Done** (2026-12-05;
        FINDINGS.md, *Reorders, renamed or not*, and *Name pairs checked by type*). The binders
        are paired by name where their types agree, then by type up to universe levels, where
        the plan had said by position: #46853's reorder swaps two instance binders, whose names
        Lean numbers, and a name can move to a binder of another type. The base's statement,
        permuted and renamed, goes through the structural steps. Every recorded reorder reads
        as `reorder`: #46981's 3, with `α` → `X` in `ba`, and the 7 of #45083, #46853 and
        #46064, which rename nothing. `oleanProbe/fixture/` checks it with no Mathlib, and the
        case it misses: a name that moves to another binder of the same type.
     3. **Statements' PR lists the renamings**, one line each, from 1, and reads reorders as in
        2. It waits with that PR on the rest of the hasher's choices.
5. **The cleanup**, once the new comment replaces the old. What goes: master's dumper
   (`dumpReasonableDecls.lean`), `declsDiff.py`'s name-only section, master's dump artifact,
   and the label. Reading `decls.txt` goes once no open PR's merge base predates mathlib4
   #45710 (2026-11-11); master's artifacts are kept 90 days, so around 2027-02-09.
6. **The bump path**, built after the rest. On a toolchain bump the head's Lean cannot read the
   base's oleans, and `apidiff run` refuses such a base. The plan: a worker at the base's
   toolchain imports the base, and sends a hash for each declaration, then the terms whose hash
   differs, in an encoding both versions read; the head grades those as for any PR. A case to
   try it on: #46167, on mathlib4's `bump/v4.37.0`, whose 31 touched modules had one body
   moved by the new Lean and 53 auxiliary declarations realised; what a bump changes across all
   of `Mathlib` is not measured. Until then a bump PR gets today's names diff. Its end-to-end
   case needs a base built at another toolchain, which the tests cannot build yet (step 8, 2).
   A dependency bump (Batteries, Aesop, …) stops a run too, since the index lists only the
   project's own modules (`ARCHITECTURE.md`, *Reading both sides*). No step covers it yet.
7. **Later: statements graded by implication.** Not planned; after the statements feature.
   `isDefEq` never passes a generalisation: #45526's 363 statements with hypotheses removed are
   not defeq. With both sides in one process, take the old statement's binders as local
   hypotheses and its instances as local instances, apply the new lemma with its binders as
   metavariables, unify the conclusions, synthesise its instances and close its other
   hypotheses from the old ones. If that succeeds, the new statement generalises the old one;
   the other way round, it weakens it; both ways, it restates it, which also covers reordered
   binders; neither, or out of heartbeats, other.
   * **Known answers to test on:** #46853's 67 and #45526's 363, generalisations; #45526's
     `instHasTensorXTensorUnit_1`, a weakening, if instance synthesis finds `PreservesColimit
     (Functor.empty C)` from `Additive`; #45083's 4 reorders, restatements.
   * **Its limits:** it sees only what applying the lemma shows (`0 < x` → `0 ≤ x` needs a
     proof step), unless a small closing tactic is allowed, at a cost. An old statement naming
     a constant the head lacks needs the renames substituted first (#45277's 354 rows from
     `instQuiverArrow`). A generalisation can still break a call with `@`, or a `rw` whose key
     changed (`key`).
   * **Cost:** not measured. The same kind of work as the `isDefEq` grading, once per changed
     statement, with instance synthesis under a heartbeat limit; the P1 checker graded #45526's
     388 statements in 7.9–13.6 s on hosted runners.
8. **A repository of its own, with GitHub actions. Decided** (2026-12-06, *Decisions*);
   **started:** its first tag, `v0.1.0`, is out (2). The package leaves mathlib-ci with its
   tests and its scheduled build, and the renderer's release (step 0) goes with it. Its history
   stays on Bryan's fork. Two actions serve any Lean project on GitHub. **`run`**, in the
   project's CI job after its build, builds the tool at the project's toolchain, writes the
   delta, and puts the text in the job's summary. **`render`**, in a trusted workflow, renders
   the delta as Markdown for the caller to post. mathlib4's glue stays in mathlib-ci:
   `updateDeclsDiffSection.py`, `declsDiff.py`'s `render_override`, and the fallback to the dumps
   (step 3). The features' PRs (step 4) go to the new repository.

   What the four probes found (2026-12-05 and 06; FINDINGS.md, *What a repository of its own
   rests on*):
   * **What is Mathlib's alone:** the base from Cache's archives (`ApiDiff/Commit.lean`, with
     Cache's generation and its 22 package roots, and the profile's URL); translations, and
     Batteries' aliases for `al`, which need those projects' types (step 4), and which a
     repository that cannot depend on Mathlib must read some other way; and the comment's
     section. The other features read only Lean's own data.
   * **The base, from one of three sources**, each giving the base's files for the modules that
     differ. Cache's archives, as now. A build of the base, read with `--base-dir`: it reads
     right for a project outside the module system on a dependency in it (probe 1), and, built
     in a worktree of the head's clone that shares the head's packages and starts from a copy of
     its build, for Mathlib as a git dependency (probe 3). Or Lake's own cache, which serves
     only a project whose master's CI uploads each commit to a service of its own, with a key,
     and still needs the base built in a worktree; nobody serves one today (probe 2). Not
     probed: the GitHub cache that `lean-action` saves on each push, under a key that ends with
     the commit (its `action.yml`, v1.6.1), which a PR's run could restore for its base.

     **A future probe: the base's hashes from Lake's mappings, with no build** (Bryan,
     2026-12-08). The mappings that `lake cache put` uploads, as `lake build -o` writes them,
     give each module's archive, not its olean files' hashes, under its input hash
     (`trackOutputsIfEnabled`, `Lake/Build/Module.lean`, v4.37.0-rc2). The input hash mixes the
     module's source, the lakefile's options and Lean's own hash with the hashes of its imports'
     olean files, at the level each is imported. So the base's lines can be found by working up
     its import graph from its source: where a module's archive is the head's, which `leantar
     -s` makes the same bytes for the same outputs (probe 2), the head's hashes stand in; where
     it is not, the archive is fetched and its hashes read. Only the archives that differ from
     the head's are fetched. Lake's own walk, `Module.recFetchPreSetup`, is not exported from
     its module; the public `depHash` facet gives the same hash, but fetches each import's
     outputs first, as probe 2's build did. So the probe either copies the walk into the tool,
     as `ApiDiff/Commit.lean` copies Cache's hash but with much more to copy, or loads the base's
     workspace with Lake and replaces its `elabArts` facet (`Workspace.addFacetConfig`) with one
     that does the above, which keeps Lake's own computation at the toolchain both sides share.
   * **The cost downstream is the base's build.** On Carleson the tool built in 11–13 s and ran
     in 6–7 s, at a peak of 7.6 GB; the base's build took 112 s for 30 modules, and 70–90% of
     the head's whole build for 80 (probe 3).
   * **Toolchains:** the tool builds unchanged from v4.33.0-rc2, and down to v4.28.0 with two
     rewrites and one bridge, for `ImportArtifacts` (probe 4). Nothing below v4.22.0 can be
     served.
   * **Dependency bumps** are routine downstream. On one toolchain, the index could list the
     dependencies' modules too, with the base's from their caches, since `arts` takes any
     module, and compare only the roots' declarations. That would also catch the names a PR
     moves to a dependency (*Backlog*, names). A toolchain bump is step 6's.

   **The move**, in this order: 1 and 2 first, then 3 to 7 in any order, and mathlib4's wiring
   once 6 and 7 are done. Each is **Proposed** (2026-12-06) until Bryan or adomani agrees,
   except where it cites *Decisions*. 1, 2, 9 and 10 are done; the others are not started.
   1. **The repository**, `leanprover-community/apidiff`, which Bryan makes, empty, and
      releases from (*Decisions*), with Bryan and adomani as its maintainers. **Done**
      (2026-12-06): Bryan made it, private for now, and its first commit, `368289f` on `main`,
      is pushed: the package as at `319518b`, at the root (*Decisions*, one commit);
      mathlib-ci's licence, Apache 2.0; `test_apidiff.yml` as `.github/workflows/ci.yml`,
      without its paths filter; and the README, the test renderings' README and five comments
      without mathlib-ci's paths. The README's section on one's own branch clones the
      repository. It builds in 9 s at v4.37.0-rc2 and passes `lake test`, 72 renderings, on the
      laptop and in its CI (run 47685742406, 59 s in all).
   2. **Its end-to-end tests, and its first tag, for local runs** (*Decisions*, 2026-12-03
      and 2026-12-06). **Done** (2026-12-09): **apidiff #1**, built on the branch
      `end-to-end-tests` as `46e7062` (FINDINGS.md, *apidiff's end-to-end tests (step 8, 2)*),
      squash-merged on Bryan's yes as `f11f260`, the same tree, whose CI on `main` passes (run
      48474114773). `v0.1.0`, the first tag, is at `f11f260`: #107's content and the tests.
      `lake test` runs `apidiff-test`, in Lean, which renders `test/render/` as `render-test`
      did and runs `apidiff` on five cases in `test/run/`. They are `leanEngineCheck.py small`'s
      two projects, which reach every class names has, with the Python core's delta, byte for
      byte, as the expected output, and the selections and explanations; and `leanSidesCheck.py
      small`'s three, with their selections and refusals. The projects are committed as files,
      where the scripts write them from templates. Each feature's PR then adds its own cases
      (*Decisions*). The checks themselves stay here (9).

      **What the tests do not reach yet. Proposed** (2026-12-09), from a read of #1 before its
      merge, which Bryan asked to have in the plan ("let's update PLAN.md with the ideas there
      as well"). A case's layout takes each of these: a base and a head project, the projects
      they require beside them, and `case.toml`, which refuses a key it does not know. So each
      is a new key and a change to `ApiDiffTest/Run.lean`, made with the step that needs it:
      * **The base from a commit or an index, before step 3.** Every case runs with `--base-dir
        ../base`, which `run` takes over `--base-commit`. So neither the README's run on one's
        own branch nor the wiring's route (step 1) is tested, and `--base-index` is never run;
        `--base-commit` is checked only by hand, on #46853 and #46277 against their bases' own
        builds (DEVELOPING.md, *Checks*). A small project cannot reach it as it stands:
        `ApiDiff/Commit.lean` needs a `lakefile.lean` and git history, and hashes imports only
        under Cache's 22 package roots, so a project rooted at `Small` would get archive names
        that ignore its own imports. The driver would commit `base/` and then `head/` to one
        repository, pack the base's modules with `leantar` under the names the tool computes,
        and serve them from a `file://` URL, which `curl` reads; the profile's `[cache]` would
        name the package roots. Whether those names are Cache's still rests on the weekly check
        of Cache's scheme (3) and the check by hand. The same cases serve `--base-build` (4),
        the `run` action's default base (6), and the changed files from `git diff`.
      * **Expected outputs per toolchain, with 3.** A case has one `delta.json`, and at
        v4.33.0-rc2 the names cases list one more name. A case would hold files for a
        toolchain beside the default ones, read in their place where they exist, and say which
        toolchains it runs at: whether the module-system cases build at v4.28.0 is not checked.
      * **Cases that need Batteries or Mathlib, with translations (step 4).** `x` reads
        Mathlib's extension, and `al` Batteries'. Required from git, Batteries would be fetched
        and built on every run, since the driver starts each case afresh, at a revision that
        breaks with the next toolchain the CI follows; Mathlib cannot be built at all. Either a
        stub dependency declares an extension of the same name and entry type, or those
        features are checked only here, on the recordings.
      * **A base at another toolchain, with step 6.** The driver writes its own toolchain into
        every project and builds with its own `lake`, so the refusal of another toolchain only
        edits `lean-toolchain`. The bump path's case needs its base built at another toolchain,
        through elan.
      * **Smaller:** the text that `run` prints without `--out`, which a local run shows, is
        compared nowhere (the renderings are, from fixed deltas); and the cases are built one
        after another, each from nothing, which is slow once a case has a dependency to build.
   3. **Older toolchains:** probe 4's two rewrites and its bridge. The CI builds the tool at
      v4.28.0 and v4.33.0 beside master's toolchain, and runs the end-to-end tests at each,
      where the names cases need expected deltas of their own (2): v4.33.0-rc2 makes one more name
      for them than v4.36.0 does (FINDINGS.md, *apidiff's end-to-end tests (step 8, 2)*). The
      main branch follows Mathlib's toolchain, and keeps a bridge in `ApiDiff/Compat.lean`
      wherever one is cheap; below that, a frozen release for an older toolchain, if a project
      asks for one. Each release lists the toolchains its CI built it at. At a newer one it may
      not build, and the action then says so and exits 0 until a release that does.

      **A project's Mathlib matters through its toolchain alone**, since the tool requires no
      package and reads the project's oleans when it runs. By mathlib4's `lean-toolchain`,
      v4.28.0 is master's from 2026-01-26, v4.33.0-rc2 from 2026-08-03, and v4.22.0, below
      which nothing can be served, from 2025-07-01. Two things follow Mathlib's own version:
      Cache's scheme, whose generation (5) and package roots `ApiDiff/Commit.lean` copies, and
      which only mathlib4's own PRs use, against a recent base; and the entries of translations
      (step 4), whose types change between versions (#44270).

      **Cache's scheme checked weekly. Proposed** (2026-12-08). The CI's weekly run also
      fetches mathlib4 master's `Cache/IO.lean` and `Cache/Hashing.lean`, and fails if Cache's
      generation, its package roots or the root files it hashes (`lakefile.lean`,
      `lean-toolchain`, `lake-manifest.json`) differ from `ApiDiff/Commit.lean`'s. Without it, a
      change to Cache shows only as every PR's run saying it could not get the base (6). Done
      before mathlib4 is on the tool (8).
   4. **The base from a build, in the tool:** `apidiff run --base-build REV` does what
      `repoProbe/downstream.py` does, so that a local run on any project has it too. It makes a
      worktree of the head's clone at REV, links its packages to the head's, copies the head's
      build without the modules REV lacks, which made probe 3 read both sides twice, builds the
      roots, and reads the worktree as `--base-dir` does. Checked on the small projects, as
      cases with git history (2), and on Carleson's #700 and #695 against probe 3's deltas.
   5. **A profile for every project:** `--profile FILE`, else `apidiff.toml` at the project's
      root, else a default with the root package's libraries as its roots, no `[cache]`, and
      Mathlib's `[coverage]`. Mathlib's profile moves to mathlib4 with step 3.
   6. **The `run` action**, composite, in the project's CI job after its build. Its inputs: the
      base, by default the first parent of the PR's merge commit, which `actions/checkout`
      gives with `fetch-depth: 2`; where the base comes from, `build` by default (4) or `cache`
      for Mathlib's Cache; the profile; and where the delta goes. It builds the tool at the
      project's `lean-toolchain`, in 11–13 s with no cache, runs it under `lake env`, writes the
      text to the job's summary, and uploads the delta, with the PR's number, as an artifact. It
      needs only `contents: read`, so PRs from forks get it too. It always exits 0, and says why
      where it does not run: a toolchain it does not build at, a toolchain or dependency bump
      (step 6), a base it cannot get. Since the base's build is the cost (probe 3), the README
      shows it run on a label. Tested in the repository's CI on the small projects, and on
      Carleson as probe 3 was.
   7. **The `render` action**, in a trusted workflow triggered by `workflow_run`. It downloads
      the delta, builds `apidiff-render` at its own commit, in 17–23 s (step 0), and renders the
      Markdown; the caller posts it, and the README gives a workflow that posts it as a comment.
      The release asset comes later (step 0's proposal). The renderer reads deltas of its own
      schema version and older, and on a newer one says so and exits 0; a delta that the
      renderer of the day could not read takes a new major version of the tool.
   8. **mathlib4 on it** is step 3: `run` with `cache` in `post_steps`, and `render` with
      mathlib-ci's `updateDeclsDiffSection.py` in the posting workflow, both pinned by commit to
      the same tag, which `update_dependencies.yml` moves (*Decisions*).
   9. **This branch follows. Done** (2026-12-09; *Decisions*). `leanRenderCheck.py`,
      `leanSidesCheck.py`, `leanEngineCheck.py` and `repoProbe/` find the tool in the clone of
      apidiff beside this checkout, or in the package that `APIDIFF` names, as apidiff's
      `README.md` does; `ARCHITECTURE.md` already cited its paths. On `f11f260` all three checks
      pass: 334 of 334 renderings and 13 of 13 hostile deltas; the `small` sides with their
      refusals; and the `small` engine's deltas, selected and every module. `toolchains.sh`
      builds apidiff's first commit, `368289f`, by default, the package that probe 4 built.
      `repoProbe/p3/`'s workflow is left as it ran. The prototype, the evidence, the plan and
      these docs stay here (*Decisions*). `api-fingerprint/tool` stays on Bryan's fork, with
      the tool's history (*Decisions*); its worktree, `.worktrees/api-tool`, can go, on Bryan's
      yes.
   10. **Its comments in plain sentences** (*Decisions*, 2026-12-10). **Merged** as apidiff #3,
       `1818d78` (2026-12-10). Bryan squash-merged it from the branch `plain-comments`, and the
       merge has the branch's tree. The PR rewrote 287 of the 352 comments in the Lean files,
       `README.md`, the notes under `test/`, and the comments of the TOML and YAML files, to
       follow *Write plainly* (`.claude/CLAUDE.md`). `README.md` now starts with what apidiff
       does and how to try it. The PR also removed the comments' references to the Python
       prototype (*Decisions*, 2026-12-10). It changed no code and no output: each Lean file is
       the same before and after once its comments are removed. `lake test` passes, and so
       does apidiff's CI on `main` (run 48499705184).

## Open questions

For Bryan:
* **Where a feature keeps facts of its own type** (step 4, 2's proposal), before deprecations'
  port.
* **The move** (step 8), for Bryan and adomani: its proposals, 3 to 8, and what the end-to-end
  tests are to reach, and when (2). They settle the trust split (6 and 7), which two commits a
  PR compares (6), a default profile (5), the delta's schema (7) and probe 4's bridge (3).
* **Whether the wiring's first PR changes nothing visible** (step 3's proposal).
* **Renames** (step 4's proposal): whether the test leaves proofs out, where "the same body"
  would take them in; and whether it lands before the hasher's choices are gone over, since it
  makes none of them.
* **The hasher's choices, before statements' PR** (the decision above). For each point,
  whether the tool erases it, grades it or reports it, and how the item reads:
  * **Source positions in a body** (#46828). `panic!` elaborates to `panicWithPosWithDecl`, or
    `panicWithPos` outside a declaration, with the module, the declaration, the line and the
    column as literals (`elabPanic`, `Lean/Elab/BuiltinNotation.lean`, v4.37.0-rc1).
    `unreachable!` and `assert!` expand to it, and `assert!`'s message also holds the
    condition's source text. So a line added above one in its file reads as "definition body
    changed". The hasher keeps them, and the checker compares a value structurally, so it would
    see them too (not run). One option: erase those applications' line and column. Not
    surveyed: other elaborators that write a position or source text into a term.
  * **The hasher's erasures against the checker's.** Both ignore `mdata`, number universes in
    canonical order and erase proofs. Binder names, which the hasher erases, are graded
    (*Decisions*, 2026-12-05). The checker compares levels by
    `Level.isEquiv`; whether that matches the hasher's `max` taken as a multiset, once renamed,
    is not checked. It compares a cited constant's universe arguments by position, where the
    hasher puts them in that constant's canonical order (`canonicalArgOrders`, from #40964).
    Not run on #40964.
  * **`te`, universe levels erased altogether**, which told a de-generalisation from other
    changes (#40964). The checker has no grade for "only the universe levels"; `universes`
    says only that their number differs.
  * **What neither sees:** a `partial def`'s code, in its `_unsafe_rec`, and a `match`'s
    patterns, in `foo.match_k` (`data/case-studies/45667/README.md`). The checker skips
    internal names, so it most likely has both gaps too. Not checked.
  * **Docstrings**, for the docs feature: hashed trimmed, since a Verso docstring keeps its
    trailing whitespace, and an alias's generated docstring left out.
  * **`semhash`:** whether any of it stays, for renames paired by content or for proofs
    changed. If it does: its hashes move with the order of a `max`'s arguments (#45302), its
    proofs are not erased (#46072), and the source positions above.
* **How the renderer is published** (step 0's proposal).
* **As each feature is ported:**
  * **comparers on `renamed` links.** Nothing is compared across a rename today, so a rename
    that also drops `@[simp]` says nothing of it. They start off, so that the output matches
    the prototype's; turning them on is decided on the recordings;
  * **what a port changes.** Independent comparers report more than the prototype in places:
    a new deprecation reports lost attributes or a lost docstring, never both, because of an
    `elif`. Each case is decided as the port meets it, and listed in its PR.
* **Wordings and layouts made in the prototype, not yet confirmed** (`DESIGN.md` has each):
  * the generated classes, "now generated" and "now hand-written";
  * the headline that names what was not compared, "nothing else changed (statements and
    definition bodies are not compared)";
  * the attribute class grouped by note, and its last line's wording;
  * "new names already deprecated", and #45070's headline "1 new name already deprecated;
    nothing else changed.";
  * the stray alias's question, "…; `M`, new and already deprecated, differs from it only in
    namespace: was that meant to be this name?";
  * a rename whose alias went to a neighbour;
  * what Lean made for a structure, listed under its restated field.
* **Proposals from the case studies, not decided:**
  * a class "tactic code changed" for `meta` bodies, with its own shape component, or `meta`
    bodies left out (#45667);
  * for an alias past a `protected` target, naming the target in full and saying where
    `protected` goes, as the other `protected` warning now does (#45788);
  * whether the comment's +/− counts leave out auxiliary declarations (#46167: "+54" for 2 new
    declarations);
  * which way a universe change goes (#40964; Bryan asked, and has not decided);
  * renames that make one substitution in the name listed as one line, so that the cap does
    not hide the rest: on #46082, 100 of 114 put `supportFinset` for `support`, and the cap
    hid the title's own rename, as it hid #46853's title's module;
  * where no selected module's public `.olean` differs, the comment says so, since then every
    statement, exposed definition's value and public extension entry is the base's, byte for
    byte (#47077: "no change found (only names, modules and kinds are compared)", where no
    public `.olean` of the 8,756 differed).

For the maintainers: the label's name, and whether to show the demo to contributors first.

## Backlog, by feature

Ideas from the recordings and the earlier plans, for when a PR calls for them. None is
planned.

* **Names:**
  * names moved to a dependency (#46167: `Ordering.dthen` and `dthen_eq_then`, now in core,
    read as removed). Options: list the dependencies' names on each side, or note removals in a
    PR that changes `lean-toolchain` or `lake-manifest.json`;
  * what Lean makes for an inductive type is listed one by one, so a toolchain that adds a
    construction would list one new name per type. No recording has it;
  * a renamed module's file taken from git, rather than from where its declarations went: a
    change of output, held back so that step 2's port could be checked exactly.
* **Deprecations:**
  * `export` aliases (#45788): `export NNDist (nndist)` makes an alias in `aliasExtension`, not
    a declaration, so no comparison sees it; `Mathlib` at `5f78f9ce46f` has 384, 3 to a
    deprecated constant;
  * a deprecation dated before its target existed, which is always wrong. It needs the PR's
    creation date as an input;
  * a deprecated alias whose new name drops a hypothesis says so: "alias →
    `edgeSet_replaceVertex` (new name), which drops `G.Adj s t`" (#45526).
* **Attributes:**
  * more of each attribute. Counted in `Mathlib` at `63b3dea6c55`: `fun_prop` about 2,600;
    `grind` about 1,000, whose modifiers matter; `gcongr` about 1,000; `aesop` 386, with its
    rule sets; `mono`, `coe`, `push`, `positivity` and `bound` 150 to 290 each;
    `induction_eliminator` 83 and `cases_eliminator` 62. With them, whether a lost attribute is
    flagged (#45865 at `e9b576f`);
  * `scoped` entries (73 `scoped simp`, 193 scoped instances): only global entries are read, so
    making one scoped reads as losing it;
  * parameters: `simp` priority (291), `@[simp ←]` (11, which reads as losing `simp`), `ext`
    priority (85);
  * `data/unchecked-attrs.txt`, the 352 registered attributes not probed, sorted into those
    that matter for the API and those that do not, then a warning for any new one in neither.
* **Docs:**
  * what to do about docstrings lost by a `to_dual` or `to_additive` de-duplication: fail on
    any; require the deleted docstring carried into the attribute's doc slot verbatim, for
    which the tool could write the patch; or warn and list. Only the first two stop the
    #41638 series recurring;
  * a docstring that names, in backticks, a declaration the PR deprecates (#46082:
    `IsCycle.commute_iff`'s, which the PR rewords, still cites `support_congr`).
* **Generated:**
  * `simps` lemmas from a projection list read as hand-written, since `simps` gives them the
    projection's identifier as selection range (705 of 3,036 in #46196's modules). Proposed:
    also generated when a one-line selection range is shorter than the name's last component;
    check on all of `Mathlib` first;
  * generated copies folded in the docstring and proof classes too.
* **Translations:**
  * `@[to_fun]` copies tied to their source (#45735);
  * a check that each `to_additive` pair mirrors its source;
  * whether a definition body rebuilt through the dual should block (#41558);
  * whether `x` is left out when only one of the two translation maps reads as empty (from
    #99's review);
  * not for the tool to judge: an addition to `ToDual`'s name-guessing dictionaries is global
    and changes how future names are made, which an unchanged API says nothing about.
* **Statements:**
  * a structure whose field is added or removed, or with two fields restated: what Lean made
    for it is listed one by one. No recording has it;
  * statement diffs printing universe names as they are (#45083);
  * `≥` and `>` folded onto `≤` and `<`: 4 of 104 statement changes in phase 1's sweep;
  * `_auto_n` and `_proof_n` constants compared up to their numbering (#45526's 4 `unknown`, #45277's 3);
  * hypotheses removed (#45526) and instances weakened (#46853), which step 7 covers;
* **Rendering:** "receives 1 moved declarations", the prototype's and #101's slip, kept by the
  port so that its output could be checked byte for byte; the phrasebook can fix it in one
  line.
* **New:** the axioms each declaration depends on, `sorryAx` among them. The public `.olean`
  holds them for each exported declaration (`exportedAxiomsExt`), so it is a lookup, and it
  sees what no comparison of the API can.
* **Evidence:**
  * show the demo (`demo/demo.html`) to contributors, and ask which classes they want flagged
    and which hidden;
  * more recordings: the v4.36.0-rc2 renames (#44887, #43856, #45098, #44956, #44840), a
    monthly deletion (#44240, #44903), generalisations (#45244, #44829).
