# Statements from the base's oleans: the plan

**Status, 2026-11-28: P1 to P5 done** (*Results*). Recall holds on all six recordings, the
noise is proofs, and the base's archives come by name in under a second. On hosted runners a
narrow or a wide PR's check takes 6–20 s and fits inside `post_steps`'s slack; checking every
module takes 2 to 3.3 minutes, in 7.4 GB at most. **The user decided on 2026-11-27** to grade
statements this way (*The decision*). **P5 found (d) possible.** The base's whole environment
imports from the head's build and the base's archives of the modules whose olean files differ
(*The base view*). The dumper run on it gave the six recordings' base dumps, and on #44270 the
real base's dump of all of `Mathlib`, every field but `src`. A guard by type says when an
extension's entries cannot be decoded with the head's types (*The guard*). **The user decided
on 2026-11-28** (question 3): **(d)**, one Lean tool that reads both sides from the oleans; its
rendering in Lean too, once a binary's cost in the posting workflow is measured; and PR 0 held.
*Building, for (d)* is the proposed order. **Its step 0, the renderer's cost, is done**
(*The renderer's cost*, and *on hosted runners*). A Lean port of the Markdown rendering writes
the Python's bytes. On the runners it renders a 114 MB delta in 1.2–1.5 s, from a binary that
downloads in under a second; a toolchain and a build would take 17–23 s. **Open:** an index of
master's olean hashes from Cache (question 4), about 380–430 KB a commit compressed; how
the renderer is published, proposed in step 0 and left by the user for later; and step 2, the
tool with names only, whose detail is proposed (*Step 2 in detail*).

Written from a discussion with the user on 2026-11-27, after someone outside this work described
a "constant checker" of their own. The plan was to test that design on our recordings and on
hosted runners first, and to build only once the user had read the results.

## In short

* **The idea.** In the job that has the PR's environment, read the merge base's `.olean`s
  with `readModuleData`, without importing them, for only the modules whose olean changed.
  Compare each base constant by name with the head's, inside the head's environment, and
  grade the difference: identical, defeq at reducible transparency, or different. The base's
  terms come from Mathlib's cache, which keeps master's oleans (the user: kept forever, or at
  least that is the aim). Nothing new is stored but a list of hashes.
* **Why it matters here.** The dump can say that a statement changed, by its hash, but not
  whether the change is cosmetic. Grading needs both terms in one Lean process. Steps 2b to 4
  (`CI_INTEGRATION.md`) approach it with hashes, `--pp` and `semhash`, computed for every
  declaration on every commit; the full fingerprint with `--pp` took about 13 minutes on a
  laptop. This computes only for what changed. It is route 3 of `CI_INTEGRATION.md`'s
  *Statement comparison*, with the base's oleans in place of pickled types, so the base need
  not be run again.
* **Test first, then build.** Every open question below can be answered by a probe in a
  session or two. The build is several PRs, after the user's decision.

## P6 (later). Toolchain bumps

Not part of the first probe. On a bump, the head's Lean cannot read the base's oleans. The
plan:
1. A worker at the base's toolchain imports the base.
2. It sends a hash for each declaration, then the terms whose hash differs, in an encoding
   both versions read.
3. The head grades those as in P1.

Case: #46167, on mathlib4's `bump/v4.37.0` (head at v4.37.0-rc1; check its base's
toolchain). Until this exists, a bump PR gets today's names diff, from the dump.

## The decision

Asked after the probe. **Answered by the user on 2026-11-27**, except for question 3, answered
on 2026-11-28, and question 4, which waits on Cache.

1. **Statements are graded this way** (the user: yes), in place of 2b's hashes as the statement
   comparison, of `--pp` (step 3) and of `semhash` (step 4).
2. **No grade is called cosmetic.** The user asked to drop that framing, and to go back to how
   the declaration diff was looked at before: by the parts of a declaration. Read so, and
   confirmed by the user: the checker reports facts about each part of a declaration, not
   one grade with a verdict. The parts are its kind, its universe parameters, its statement and
   its value. The statements feature (`ARCHITECTURE.md`, *The features*) turns those facts into
   its classes, as the tiers did. The comment keeps its sections by part. The facts the checker
   has now:
   * **kind:** as declared (`privateConstKindsExt`);
   * **universe parameters:** their number (`lp`), their names, and their declared order
     (`uord`);
   * **statement:**
     * whether it is structurally equal;
     * if not, whether the difference is confined to binder names (`bn`), binder infos
       (`bi`), instance-implicit arguments (`inst`: T2's instance paths), the arguments of
       constants whose own types changed (`deps`, `dc`), or proofs inside it;
     * otherwise, the first transparency at which it is defeq, or none;
     * the constants only one side mentions (`c`), and the head symbol `rw` keys on (`key`);
   * **value** of a definition: the same steps.

   Not yet: a telescope in another order (T3r and T3 come out not defeq, with `bi`).
3. **The line between Lean and Python: (d)** (the user, 2026-11-28; *The answer*, at the end
   of this question). The user asked for every option before
   deciding, and named one: Explain and rendering in Lean too, in the separate posting workflow.
   The constraint is where things run:
   * **`post_steps`** runs PR code. It has the head's environment, and can fetch the base's
     oleans. Both sides' terms meet only here.
   * **The posting workflow** is trusted, and edits the comment. It has the two dumps, but no
     toolchain and no oleans.

   The options:
   * **(a) Facts in Lean, the rest in Python.** This was the proposal. The checker writes facts
     per declaration into `post_steps`'s artifact. Explain, Compare and rendering stay in Python
     in the posting workflow, as PR 0 and 1a to 1c build them. Each feature stays a Lean module
     and a Python module. Explain pairs renames and moved meanings by the dump's hashes, unless
     the checker also grades the candidate pairs (each removed name against the added ones).
   * **(b) Everything after the dump in Lean, in the posting workflow** (the user's). A compiled
     Lean tool that needs no Mathlib reads the dumps and the facts, explains, compares and
     renders. Each feature is one Lean module, and a project runs it locally with `lake exe`.
     The posting workflow would install a toolchain, or download a binary that this repository
     builds. The Python of PR 0 and 1a to 1c would be ported, and its pytest tests with it.
     It can compare nothing more than (a): there is no environment there either.
   * **(c) Explain and Compare in Lean in `post_steps`; rendering in the posting workflow.** The
     analysis runs in the checker's process, beside both sides' terms, so Explain can pair
     names by grading their terms rather than by matching hashes. `post_steps` also fetches the
     base's dump, by the same lookup as master's list. What it writes, the delta, is untrusted,
     as the dump is: a PR can already forge its dump. The renderer escapes it as today, in
     whichever language it is written. The analysis's time lands in `post_steps`; `declsDiff.py`
     takes 2.1–2.5 s on all of `Mathlib`.
   * **(d) (c), with everything from the oleans.** Names, attributes and deprecations are read
     from the base's oleans and their extension entries too, with no base dump. Master then
     publishes only its list. This depends on P5.
   * **Not an option: rendering in `post_steps`.** The trusted workflow would get PR-controlled
     Markdown to sanitise (`CI_INTEGRATION.md`, *Why Lean and Python stay separate*).

   What would decide it:
   * whether Explain should pair names by their terms, which (c) and (d) allow;
   * what a toolchain or a binary costs in the posting workflow, for (b), which can be measured;
   * which language the maintainers would rather keep this in.

   **Diffs run locally point to (d)** (the user, 2026-11-27: people should be able to run these
   diffs locally, and an analysis tool in Lean could be reused there). Locally, a contributor
   has the head's environment, built in their checkout. What each option needs beyond that:
   * **(d)** needs only what Cache serves publicly: the base's index, and the archives of the
     modules whose hashes differ. These are the same steps as in CI, so one Lean tool serves
     both. In `post_steps` it writes the delta, and the trusted workflow renders it. Locally it
     renders straight away. A base with no cache, such as a local branch, could be read from a
     build directory, as the probe's `--base-dir` does.
   * **(c)** also needs the base's dump. Locally that means downloading master's artifact,
     which GitHub serves only with a token, or dumping the base from a second full build: what
     `runPR.sh` does, about 7 GB and minutes.
   * **(a) and (b)** need both dumps and the facts, so the same as (c) and more.

   So the target is (d), and (c) is a step towards it only if P5 is slow to land. **P5 found
   (d) possible** (2026-11-28, *The base view*). The base's environment imports from the
   head's build and the base's archives of the modules whose olean files differ, and every
   field of the dump reads from it with the dumper's own code. What (d) then needs:
   * **the list with all three hashes,** as question 4 proposes: a module whose
     `.olean.server` or `.olean.private` alone differs is part of the base view (#46196: 857 of
     its 873 modules, 68 MB of archives in all);
   * **`loadExts := false` for the base view**, as `--entries` imports. With the full import,
     every extension's import hook would run over the base's entries with the head's code,
     Mathlib's own included, and the guard covers only the extensions the dump decodes;
   * **the guard,** for each decoded extension whose types are not Lean's (`al`, `x`), from
     the checker (*The guard*);
   * **`src` from the PR's diff,** since the base view's source files are the head's;
   * **the dependencies unchanged,** or in the list: a bump of Batteries changes its oleans,
     and the snapshots here cover `Mathlib` only.

   One process can hold both environments (*Both environments in one process*), so the analysis
   can query both; or the dump runs twice, on the head and on the base view, at the cost of one
   more dump. Two consequences:
   * **(d) replaces the dump in the comparison,** and so `dump.sh` on master and PR 0's
     Python, once it lands. PR 0 could still ship first, as the interim.
   * **Rendering is a smaller question of its own.** A Lean renderer keeps one tool, but then
     the posting workflow needs a toolchain or a binary to run it; that cost is to be measured.

   **The answer** (the user, 2026-11-28), asked as three questions:
   * **(d).** One Lean tool explains and compares both environments in `post_steps`, from the
     head's build and the base view, and the same tool runs locally with only what Cache
     serves.
   * **Rendering in Lean, measured first.** The posting workflow runs the renderer as a binary
     that mathlib-ci builds. Its size and setup time on hosted runners are measured before it is
     built on (*Building, for (d)*, step 0).
   * **PR 0 is held.** Maintainers are not asked to review Python that (d) replaces. Its branch
     is kept, and it opens only if (d) stalls, for example on Cache's index.
4. **Attributes and docstrings: from the oleans, if Cache publishes an index.** The user asked
   whether they are in what Cache uploads for master, and if not, whether Cache could be changed
   to upload them. They are there. Each module's archive holds three olean files and their
   three `.hash` files (`Cache/IO.lean`, mathlib4 `5f78f9ce46f`):
   * `.olean`: attributes, in extension entries;
   * `.olean.server`: docstrings, module docstrings, ranges;
   * `.olean.private`: proofs, `meta`.

   What Cache does not upload is an index: each module's hashes, readable without fetching its
   archive. Selection needs that index first. Without it, a job would fetch all 8,685 archives
   (426 MB, 34–48 s on the runners). So, **proposed**:
   * **The list carries all three hashes.** Then a docstring-only change selects its module
     too, and the checker reads docstrings from `.olean.server` (P5).
   * **Cache publishes the list,** for each master commit, beside the archives, in place of
     `dump.sh`. It would be written by the job that uploads the archives, and served at a
     public URL, so `post_steps` would need no `actions: read` for it. This is a change to
     mathlib4, for Cache's maintainers.

   **Its size,** measured 2026-11-27 on `.worktrees/arch-master` (mathlib4 `5f78f9ce46f`,
   8,729 modules). It reads Lake's three `.hash` files per module, which took 7.5 s, with
   random stand-ins for the archive names. Those are 64-bit hashes too, so they compress no
   better.

   | contents, one line per module | raw | gzip -9 | zstd -19 |
   |---|---|---|---|
   | name, public hash | 503 KB | 151 KB | |
   | name, public hash, archive | 652 KB | 245 KB | |
   | name, archive, all three hashes (TSV) | 949 KB | 426 KB | 377 KB |
   | the same as JSONL | 1,237 KB | 454 KB | 379 KB |

   The four hashes alone are 279 KB of incompressible bytes, so 377 KB is near the floor.
   Master took 750 commits in the 30 days to `5f78f9ce46f`, 25 a day, so at most about 4 GB a
   year gzipped. It is at most, because CI builds only the last commit of a bors batch. A
   merge base inside a batch has no archives and no index; that gap is the same as today's for
   master's dump (`FINDINGS.md`, #45354). For scale, one commit's full set of archives is
   426 MB (P4).

   Two things to know:
   * **Lake's own artifact cache already uploads such mappings.** mathlib4 tries Lake's cache
     daily in `lake_cache_shadow.yml`, and it uploads each revision's mappings, with every
     module's three olean hashes (`ModuleOutputDescrs`, v4.37.0-rc1). But the mappings are keyed
     by the module's input hash, not its name, so a job would need the base's source to use
     them.
   * **Selecting by `.olean.server` selects many more modules.** Declaration ranges are stored
     there, so a shifted line changes it: #46196 has 16 public `.olean`s that differ, and up to
     857 server or private (P2). Their archives are small: the base view took 873 modules'
     archives, 68 MB, and fetched and unpacked them in 3.5 s on the laptop (P5).
5. **The bump path is planned, and not built now** (the user). Until it is, a bump PR gets
   today's names diff.
6. **2b's hasher branch is kept,** for the bump path and related tooling (the user). #99 and
   #101 can be closed at any time.

Also answered by the user on 2026-11-27:
* **No cap on the modules checked.** A wide PR is checked in full. How the comment shows a huge
  diff needs thought, in the rendering.
* **The remote branches stay:** `ci-dev/api-olean-timing` and `ci-dev/api-refactor-timing`.

**PR 0 and 1a to 1c, after the answer:** PR 0 is held (above). 1a to 1c are not opened as
Python. Their content, names at every field and the new comment, is ported into the Lean tool
(*Building, for (d)*). Their Python on `api-fingerprint/core` is what the port is checked
against.

## Building, for (d)

**Proposed** (2026-11-28), for the user to confirm. It replaces the sketch written before
question 3 was answered. Each step's detail is written in the session that builds it.

**The shape.**
* **One Lake package in mathlib-ci,** in place of `apidump/` and the Python `apidiff/`.
  * **In `post_steps`** it selects the modules by the merge base's index, fetches the base's
    archives, and imports the head's environment and the base view. Then it explains,
    compares, and writes the delta. The delta is untrusted data, as the dump is today.
  * **In the posting workflow** its renderer, a binary that mathlib-ci builds, reads the delta
    alone and writes the Markdown, escaping as `renderDelta.py` does. The trust boundary stays
    where `CI_INTEGRATION.md`, *Why Lean and Python stay separate*, puts it: rendering is
    trusted code, run on untrusted data.
  * **Locally,** one command in a project checkout reads Cache's index and archives (or a
    base's build directory, as `--base-dir` does) and prints text.
* **From `ARCHITECTURE.md`, kept:**
  * the three stages, with the delta, versioned, between analysis and rendering;
  * Explain then Compare, joined by links;
  * the feature as the unit of code, now one Lean module each;
  * the phrasebook and the profile.
* **Changed:**
  * no dump files: the analysis reads both environments in its own process;
  * a feature compares from the day it lands. One tool reads both sides, so no header gate
    waits for a merge base dumped with the feature's fields;
  * no Python tree beside the Lean one;
  * master publishes its index, not a dump.
* **Mathlib's own extensions** (`x`, `al`) need Mathlib's and Batteries' types. Today a
  `lean --run` project script reads them beside the compiled core. How that script joins the
  tool's process is a design question for step 4, with translations. The guard by type (*The
  guard*) decides whether their base entries are decoded.

**The steps, in order:**

0. **The renderer's cost in the posting workflow** (the user's "measured first"). A small Lean
   executable that reads a large delta and writes Markdown. Measure its binary's size and what
   it links, and on hosted runners three ways to get it: a binary downloaded from mathlib-ci,
   a toolchain installed and the package built, and either one restored from the Actions
   cache. No PR: a timing run on a `ci-dev/…` branch, pushed with the user's yes. **Done**
   (2026-11-28, *The renderer's cost* and *on hosted runners*). The port writes the Python's
   bytes on 111 renderings. It takes 1.2–1.5 s and 0.7 GB on a 114 MB delta on the runners, and
   is a binary of 7.1 MB, 2.0 MB gzipped, that links only glibc. A 5.3 MB download from a
   GitHub release took a quarter of a second. A toolchain and a build took 17–23 s, and the
   Actions cache made the toolchain no faster. Each runner's build was the same bytes.
   **Proposed:** mathlib-ci publishes the renderer as a release asset, and the posting workflow
   downloads it and checks its sha256, pinned beside mathlib-ci's commit. Building it there
   from source is the fallback.
1. **Master's index** (question 4), with archive names and all three olean hashes. It comes
   first, because a PR can use it only once its merge base has it, as with step 1's
   `api.jsonl`. It should come from Cache if its maintainers agree. Until then there are two
   stand-ins:
   * master's `post_steps` writes it as an artifact. Then a PR's `post_steps` needs
     `actions: read` to fetch the merge base's (the lookup `CI_INTEGRATION.md`, *Cost*,
     proposed for `--pp`);
   * there is no index. The base's archive names are computed with `cache lookup` from the
     base's source. Every archive whose name differs from the head's is fetched, and the hashes
     inside it are compared. On a PR that rebuilds everything that is up to 426 MB, which took
     34–48 s to fetch and unpack in P4. Not measured as a whole.
2. **The tool, names only:** selection, fetching and the base view, then Explain for names, the
   delta, and its rendering as Markdown and text. This is 1a to 1c's content, ported. It is
   not wired up. It is checked against `api-fingerprint/core`'s Python on every recording
   whose two sides' oleans are still in the cache. *Step 2 in detail* is the plan. **Done**
   (2026-11-28) in three commits: the renderer (*The renderer, in the package*), reading both
   sides (*Reading both sides*), and the engine with names (*The engine, names and the
   delta*).
3. **The wiring,** the first visible step. mathlib4's `post_steps` runs the tool after the
   head's `cache get`. The posting workflow renders the new comment when the label is set,
   and always exits 0.
4. **One PR per feature,** as `ARCHITECTURE.md`, *The rework, in order*, step 5, has them:
   deprecations, attributes, docs, modifiers with generated, translations, and statements.
   Statements is where the checker's code lands, reporting its facts about each part of a
   declaration (question 2). **Its PR waits** until the hasher's choices, such as `panic!`'s
   source line (#46828), have been gone over with the user (`STATUS.md`, item 6; the user,
   2026-12-02).
5. **The cleanup.** Master's dumper, `declsDiff.py`'s old section and master's dump artifact go
   once the new comment replaces the old.
6. **The bump path** (P6): planned, and built after the rest.

**Tests:**
* Unit tests build small base and head modules from source at the current toolchain, as
  `entriesCheck/` does, so no olean is committed.
* The real-PR corpus is a list of master commits, each with its parent and its expected
  delta. A scheduled job runs it again from the cache, at each commit's toolchain.
* Until the port is complete, the Python on `api-fingerprint/core`, and the prototype behind
  it, are the reference for each feature.

### Step 2 in detail

**Proposed** (2026-11-28), for the user to confirm before it is built. The user said "Let's
continue work on the plan" the same day, which was taken as the go-ahead, and the building
began on `api-fingerprint/tool`, from mathlib-ci's master at `b712eb8`. The local `master` was
behind, at `b4e1aba`.

Step 2 gives one command, run in a mathlib checkout that has the head's oleans. It reads the
base from Cache's archives or from a build directory, and finds which names are gone, new,
moved or of another kind. It writes the delta, or prints it as text. Nothing is wired up.

**The package**
* **One Lake package, `scripts/pr_summary/apidiff/`,** on a branch `api-fingerprint/tool` from
  mathlib-ci's master, in `.worktrees/api-tool`. It replaces master's dumper and `declsDiff.py`'s
  analysis at step 5. One package keeps the delta's writer and its reader together.
* **No `lean-toolchain`.** It is built with the toolchain of the checkout it reads, since only
  that toolchain can import the checkout's oleans. The cost is that it uses parts of Lean that
  change between releases, such as `importModules`'s `arts`. It must build at each
  recording's toolchain, and the wiring adds a weekly build on mathlib4's master, as
  `apidump/` has.
* **Two libraries.** The rendering imports only `Init` and `Std`. Its executable,
  `apidiff-render`, is what the posting workflow runs: importing even `Lean.Data.Json` made
  the binary 137 MB rather than 7.1 MB (*The renderer's cost on hosted runners*). The analysis
  imports `Lean`. Its executable, `apidiff`, links the rendering too, to print text.

**Reading both sides**
* **Both environments in one process.** The head is imported from its build. The base view is
  imported from the head's build and the base's archives of the selected modules (*The base
  view*). The same code then reads both sides, so no field can be read differently on the two.
  Statements, in step 4, needs both sides' terms in one process anyway. The base view is used,
  rather than the base's oleans read raw, because Lean's own accessors work on it unchanged.
* **At the private level, with `loadExts := false`,** as the dumper imports. The private level
  gives each constant's kind as declared, where the public `.olean` exports a theorem as an
  axiom. No import hook runs over the base's entries. A feature loads only the extensions it
  reads, as names loads the matchers for `rs`.
* **The features query the environments; there are no rows.** Kind, module, line, and whether
  a name is realised on demand come from `ConstantInfo`, module indices,
  `findDeclarationRanges?` and `isReservedName`. A dump's machinery served two files written by
  different versions of the dumper: field versions, empty values, validating the input. One
  tool reading both sides needs none of it, and the values keep Lean's types, as statements
  will need for its terms. Which declarations count is the dumper's rule: reasonable
  (`isReasonable`), and under the roots.
* **Only the selected modules' declarations are compared.** A module whose three olean files
  have the same hashes on both sides is the same bytes, so none of its declarations is gone,
  new or changed. #46196's base view is 873 modules of 8,685. The risk is a fact about a
  declaration that depends on another module. The checks below also run every recording with
  every module selected.
* **Names are sorted as strings** wherever order shows, as the Python sorts them. `Name`'s own
  order differs.

**Selecting and fetching the base**
* **The index** has a line per module: its name, its archive's name, and the Lake hashes of its
  `.olean`, `.olean.server` and `.olean.private`. A header names the toolchain. All three
  hashes, because the base view needs every module any of whose files differ: one module's
  files from two commits would not fit together. `apidiff index` writes it from a build
  directory and `cache lookup`'s output, for Cache or master's job to run (step 1). *As
  built* (commit 2): the header also gives each dependency's revision, and `apidiff index
  LOOKUP` reads the build that the search path finds, under `lake env` in the checkout, as
  `run` does.
* **`--base-dir DIR`** reads the base from a build directory instead. That serves a base Cache
  does not have, such as a local branch, and the tests.
* **Fetching** runs `curl` once for all the archives, from the URL in the profile, and reuses
  those already in `MATHLIB_CACHE_DIR`. The toolchain's `leantar` unpacks them, as `unpack.sh`
  does. Lean's core has no HTTP client, and both tools are on every runner. The unpacked
  `.hash` files must match the index, which catches a stale index or a wrong archive before the
  import. *As built*: each unpacked file is hashed as Lake hashes it, rather than its `.hash`
  file read, and downloads go to the work directory, never into `MATHLIB_CACHE_DIR`.
* **A base that another toolchain wrote** stops `run` with a message, since the head's Lean
  cannot read it (step 6). *As built*, so does a dependency at another revision: the index
  lists the project's own modules, so the base view would read the head's dependency.

**The delta and its rendering**
* **Whether a module's file is in the diff** comes from the diff's list of files: `--changed
  FILE`, or `git diff --name-only` when the base commit is local. The Python compared each
  side's `src`, a hash of the source file, but the base view's source files are the head's.
  The list is also exactly what the Files changed tab shows.
* **The delta is the Python's, schema 1,** written with the rendering library's JSON, which
  keeps keys in order. The renderer, already equal to the Python's, then reads it unchanged,
  and the engine's port is checked against the Python's delta exactly. The order of classes is
  the order of an object's keys; an array would be sturdier, in a later schema.
* **The renderer's settings are its options:** `--repo`, `--max-items-per-class`,
  `--max-statement-diffs` and `--max-linked-section`, with the profile's values as defaults.
  They describe the comment, and GitHub's limit of 65,536 characters, not the project. The
  renderer then reads nothing but the delta, and needs no TOML reader, which it could only get
  from Lake.
* **The profile** keeps the analysis's settings: roots, features, coverage, policy and the
  cache's URL. The analysis reads it with Lake's TOML parser (`libLake.a` is in the
  toolchain).

**The engine** keeps the Python's phases and Explain's slots, so later features land in them
without changing it. A feature is a value made at setup, holding its own state. A feature that
reads another's facts takes that feature as an argument, so the type checker orders them. Steps
still name the fields they need, but only the gate can turn one off: an extension read as empty
on either side leaves out the fields it feeds.

**The port changes no output.** A change that would, such as taking renamed files from git
rather than from where their declarations went, waits until step 2 is done, in a commit of its
own. Only so is the check against the Python exact.

**The commands**
* `apidiff run (--base-index FILE | --base-dir DIR) [--changed FILE] [--out DELTA]`.
* `apidiff explain NAME`, with `run`'s options: what each side's environment says of the
  name, and which step made each of its links and items.
* `apidiff index LOOKUP [--out FILE]` (*as built*; `BUILD` is the search path's).
* `run` and `explain` also take `--profile FILE` and `--work DIR` (*as built*).
* `apidiff-render DELTA --format markdown|text`, with the options above and the Python's
  options for links.

**Built and checked in three commits**
1. **The package, with the renderer moved in** from `renderProbe/`, and text added. Its
   Markdown and text equal the Python's on the 35 recordings' deltas and on the synthetic one
   of 114 MB, with links, without, and with a low link limit. **Done** (2026-11-28, `f006b93`;
   *The renderer, in the package*).
2. **Reading both sides:** `index`, selection, fetching and the two imports. On the six
   recordings it selects the modules `baseview.py` listed, and fetches the same archives. The
   two imports' time and memory at the private level are measured on the laptop. **Done**
   (2026-11-28, `73ed210`; *Reading both sides*).
3. **The engine, names and the delta,** with `run` and `explain`. **Done** (2026-11-28,
   `af04b6e`; *The engine, names and the delta*), checked otherwise than planned in two ways: the Python reads
   full dumps of both sides, since the recordings' cover only the touched modules, and the
   recordings are the six probed ones and #44270, whose archives were kept; the others were not
   counted. The checks as planned:
   * on every recording whose two sides have archives in the cache, the delta equals the
     Python's on the recorded dumps, as parsed JSON with keys in order, given the diff's
     files. Counting those recordings comes first. The six probed ones have archives, and give
     `removed`, `added` and `aux`. The fixtures are master commits, and would add `moved`,
     `mod-added` and `mod-removed`;
   * the same with every module selected, which shows that comparing only the selected ones
     loses nothing;
   * #44270, on all of `Mathlib`;
   * small base and head projects built from source, as `entriesCheck/` builds them, for the
     classes no such recording gives: `kind` and `mod-split` at least;
   * time and memory on the laptop. Hosted runners come with step 3.

Not in step 2: the wiring, master's index, the renderer's release, and every feature but names.

## Starting

**The first session (2026-11-27)** did P1 to P3 (*Results*): read this file,
`data/case-studies/46072/README.md` (*The public `.olean`s*), `oleanDiff.lean`, `STATUS.md`
(*Environment*) and `DEVELOPING.md` (*Committing*, *Gotchas*); built `oleanProbe/`; ran the six
recordings. The outside checker's code had not been shared.

**The second session (2026-11-27)** ran P4 (*Cost on hosted runners*), in a fresh session as the
user asked. With the user's yes it committed the timing branch's files as `f7d9363` on
`ci-dev/api-olean-timing` (worktree `.worktrees/olean-timing-ci`, from mathlib-ci master
`b712eb8`), pushed over HTTPS with `gh`'s credentials, and recorded run 46100459286. The one
change from `p4/olean_timing.yml` as first kept: steps are timed with `awk`, not `bc`, which the
runner image may lack. The branch is still on the remote.

**The user answered *The decision* the same day:**
* statements are graded this way;
* no grade is called cosmetic;
* the bump path is planned, and not built now;
* no cap on the modules checked;
* the branches are kept.

The user then confirmed the reading of question 2, and asked:
* whether a Lean analysis tool, reusable for local diffs, is (c) or (d);
* how big Cache's index would be.

Answered in *The decision*:
* local diffs point to (d), if P5 shows that it is possible;
* the index is 377–454 KB a commit compressed.

**The third session (2026-11-27 and 28)** ran P5 on the laptop (*The base view* and after):
the base view on the six recordings, then #44270 against a real base on all of `Mathlib`, with
the guard and both environments in one process. It used the first session's snapshots and
archives (its scratchpad), and moved `.worktrees/api-probe` through the recordings' heads and
#44270's two sides, then back to #46196's head.

**The user answered question 3 on 2026-11-28:** (d), with rendering in Lean once its cost is
measured, and PR 0 held (*The decision*, *The answer*). *Building, for (d)* is the proposed
order, starting with step 0, the renderer's cost.

**The fourth session (2026-11-28)** began step 2 on the user's "Let's continue work on the
plan": `.worktrees/api-tool` on `api-fingerprint/tool`, and its first commit, the renderer
(*The renderer, in the package*), checked by `leanRenderCheck.py`.

**The fifth session (2026-11-28)**, on the same words, built step 2's second commit, reading
both sides (*Reading both sides*), checked by `leanSidesCheck.py`. With the user's leave it
removed recreatable oleans to free disk (`STATUS.md`, *Environment*, *Disk*).

**The sixth session (2026-11-28)**, on the same words, built step 2's third commit, the engine
with names (*The engine, names and the delta*), checked by `leanEngineCheck.py`.

One question is open: **question 4.** The proposal is that Cache publish each master commit's
index of olean hashes, which needs Cache's maintainers.

## Results

Moved to `FINDINGS.md`, *Phase 3*, with the outside checker as described, what was known
before, the probe as planned and its setting up.

