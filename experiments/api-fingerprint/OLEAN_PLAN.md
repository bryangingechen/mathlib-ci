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

## The outside checker, as described

What its author told the user, paraphrased:
* It compares every constant of Mathlib and of their own project before and after a change,
  and grades the differences, since some matter and some do not ("equal at reducible
  transparency").
* Their numbers, on their machine: the full check took 6.2 s and 3.2 GB on 3 modules, 6.7 s
  and 3.2 GB on 600, and 16 s and 12.8 GB on 8,742. Types only, of `@[simps]` lemmas: 1.1 s,
  1.3 s and 3.3 s, about 1.5 GB.
* It needs only the "before" oleans of the files that changed, and nothing stored.
* Their alternatives: the before hashes in `api.jsonl`, or a hash file published by master's
  builds.

**Our reading, not confirmed:** `readModuleData` on the base's oleans, compared in the
imported head environment. Two things in the description point to it. Grading at reducible
transparency needs both terms in one Lean process. And needing only the changed files' base
oleans means the base is not imported, since an import needs every dependency's olean.

**Questions for its author**, for the user to ask:
1. Is that reading right? Can the code be shared, and under what licence?
2. Which files does "the files that changed" mean: the modules the cache rebuilt, or those
   whose olean's bytes differ?
3. Does it read `.olean.private` (proofs, under the module system) or `.olean.server`?
4. What are the grades exactly? How are universe names and `_proof_n` auxiliaries handled?
5. What machine were the numbers from?

## What we already know

* **#46072** (`data/case-studies/46072/README.md`, *The public `.olean`s*). The PR touched 146
  modules, and the cache rebuilt 6,483 of 8,685. Only 9 public `.olean`s differed in bytes,
  and every difference in bytes was one in content:
  * 8 of the 9 were proofs inside definitions: renumbered or restated `_proof_n`, and what
    names them. The dumper's hashes erase proofs; a raw comparison of constants would report
    all 8.
  * The one real change, in `LaurentSeries`, was in extension entries only: a lemma now used
    by `dsimp`. No constant changed. The dump's attributes catch it; a constants-only check
    would not.
* **Lake's `.olean.hash`** is equal exactly when the sha256 is, over 38,898 artifacts, and the
  cache's archives carry it.
* **A hash list for master is small.** On `.worktrees/arch-master` (mathlib4 `5f78f9ce46f`,
  v4.37.0-rc1), the 8,729 modules' `.olean.hash` as JSONL is 652 KB, 156 KB gzipped, and
  reading the files took 1.4 s (2026-11-27).
* **Sizes.** At `5f78f9ce46f`, all of `Mathlib`'s public `.olean`s are about 825 MB on disk,
  `.olean.private` 1.5 GB and `.olean.server` 50 MB. `~/.cache/mathlib`'s 12,641 archives,
  from mixed commits: median 33 KB, 90% under 121 KB, mean 54 KB.
* **`oleanDiff.lean`**, in 46072's directory, already reads two `.olean`s with
  `readModuleData`, compares their constants structurally, and compares extension entries as
  bytes. It does not grade.
* **Importing all of `Mathlib`** with `loadExts := false` takes 0.9–1.7 s compiled on hosted
  runners (`FINDINGS.md`, *Why the hasher is slow*). The dump's largest process peaks at
  8.2–9.5 GB, mostly mapped oleans.
* **A compiled executable** reads Lean core's extensions as `lean --run` does
  (`coreProbe/`, `ARCHITECTURE.md`, *The probe that decides the Lean layout*).

## The probe

One local session for P1 to P3, then a timing run on hosted runners (P4). The code goes in
`oleanProbe/`, as `coreProbe/` did: a Lake package that requires nothing, built with the
toolchain of the oleans it reads. The results go in `FINDINGS.md`, in a new section
*Statements from the base's oleans*, and in *Results* below.

### P1. The checker

`OleanCheck`, a compiled executable:
1. Imports the head's `Mathlib`, with `loadExts := false`.
2. Reads the base's public `.olean` of each selected module with `readModuleData`.
3. Pairs each base constant with the head's constant of the same name, wherever it now
   lives. Lists base names the head lacks, and names in the head's selected modules that the
   base lacks.
4. For each pair, compares the kind, the universe parameters, the type and, for a
   definition, the value. Where the type differs, grades it in `MetaM` in the head's
   environment, with the base's universe parameters renamed to the head's by position:
   * identical;
   * identical up to universe names;
   * defeq at `reducible`, at `instances`, or at `default` (with a heartbeat limit, and a
     timeout recorded as such);
   * not defeq;
   * not checkable, with Lean's message, for example a constant the head lacks.

   It also records whether the head symbol of the statement's conclusion changed. `rw`
   matches on it, so such a change can break callers and still pass at `reducible`.
5. Writes a JSONL row for each constant that is not identical, and prints the time and
   counts for each module.

Run it on these recordings (`data/case-studies/index.tsv`), all at v4.36.0-rc1, v4.36.0-rc2
or v4.36.0:

| PR | why |
|---|---|
| #46072 | the noise control: 9 public oleans differ, 8 only in proofs inside definitions |
| #44011 | 78 definitions made `implicit_reducible`, and no statement changed: nothing should grade as changed |
| #45277 | 24 statements changed, 21 of them generated (`_assoc`, `simps`) |
| #45083 | arguments reordered and a `variable` block removed: tiers T2, T3 and T3r |
| #45526 | many real changes: 364 statements, nearly all less some binders or hypotheses |
| #46196 | a wide one, 1,370 modules: `.1` → `.val`, where 6 terms changed and 5 are coercions swapped, which `rw` sees |

Check each against its recording, whose dumps have `t`, `te` and `v`:
* **Recall.** Every surviving name whose `t` or `te` differs is in a selected module, and is
  reported. Any miss stops the probe, to be reported first.
* **Noise.** List each reported constant whose `t` and `v` are both equal. #46072 predicts
  the proofs inside definitions. Count them, and say whether the checker must erase proofs as
  the dumper's hasher does, or whether `isDefEq`'s proof irrelevance already absorbs them.
* **Grades against tiers.** Put each statement change's recorded tier (`DESIGN.md`,
  *Statement tiers*) beside its grade. Above all: how many T2s and T3s are defeq at
  `reducible`, and what #46196's 5 coercion swaps get.

### P2. Which artifacts to hash

Under the module system, a module has three olean files. For each probe PR, compare the
base's and the head's `.olean.hash`, `.olean.private.hash` and `.olean.server.hash` for each
module (`oleanHashes.py` does most of this). For each field that differs in the recorded
dumps (`t`, `v`, `a`, `d`, `dep`, `l` and the rest), say which of its module's files changed.
That decides which hashes master's list must carry so that selection misses nothing. For
example, if docstrings are in `.olean.server`, a change to a docstring alone leaves the public
`.olean` the same.

### P3. Fetching only what is needed

In CI, the PR's job would have master's list but no checkout of the base. Check that it can
fetch the base's archive for one module by name, and unpack it into a scratch directory,
with no base checkout. For that the list would record each module's archive name as well,
from `lake exe cache lookup` at the base. Measure the bytes and time for each probe PR. If it
is unclear how to fetch one archive by name, ask the user, who knows the cache's layout.

### P4. Cost on hosted runners

From a `ci-dev/…` branch with a timing workflow, as for the earlier probes, pushed only with
the user's yes. Three cases:
* a narrow PR (#46072 or #44011);
* a wide one (#46196 or #45526);
* every module selected, the worst case, like the author's 8,742.

For each, on three runners: the fetch's time and bytes, and the checker's time and peak RSS.
Compare them with `post_steps`'s slack (`CI_INTEGRATION.md`, *Cost*) and with the runner's
16 GB.

### P5 (only if P1 to P4 hold). Extension entries

Decode a few extensions' raw base entries in the head's process: reducibility, `simp`,
`deprecated` and docstrings. Compare them with the dump's `a`, `dep` and `d`. This measures
the work per extension, and tests a guard: an extension whose registering module changed in
the PR is compared as bytes only, since its entry type may have changed. It decides question 4
of *The decision*. Since the user's answers of 2026-11-27 it also decides question 3's (d), so
it covers what (d) reads in place of the dump:
* aliases (`al`) and translations (`x`), which are Batteries' and Mathlib's own extensions;
* docstrings from `.olean.server`, the module docstrings among them;
* `meta` markers from `.olean.private`.

**As run (2026-11-27 and 28):** not one extension at a time. Lean's `importModules` can import
the base's whole environment from the head's build and the base's archives of the modules whose
olean files differ (*The base view*, in *Results*). The dumper then reads every field from it
with its own code. The guard compares entry types, not modules (*The guard*). It was tested on
#44270, which changed the entry type of `to_additive`'s and `to_dual`'s translations.

### P6 (later). Toolchain bumps

Not part of the first probe. On a bump, the head's Lean cannot read the base's oleans. The
plan:
1. A worker at the base's toolchain imports the base.
2. It sends a hash for each declaration, then the terms whose hash differs, in an encoding
   both versions read.
3. The head grades those as in P1.

Case: #46167, on mathlib4's `bump/v4.37.0` (head at v4.37.0-rc1; check its base's
toolchain). Until this exists, a bump PR gets today's names diff, from the dump.

## Setting up

* **Disk:** 22 GB free on 2026-11-27, and a full `Mathlib` `.lake/build` is about 7 GB. Work
  one PR at a time in one mathlib4 worktree: `.worktrees/api-probe`, or a fresh one. Check
  `git log -1` there, and `STATUS.md`, *Environment*. Set `MATHLIB_CACHE_DIR` to the session's
  scratchpad.
* **Both sides without two builds:**
  1. Check out the base and run `cache get`. Record its hashes and `cache lookup`'s output,
     which stand in for master's list.
  2. Check out the head and run `cache get`. It downloads only the archives that differ.
  3. The base's archives for the selected modules are still in `MATHLIB_CACHE_DIR`. Unpack
     those into a scratch directory for the checker.
* **A fork PR's oleans** are filed under the fork's name (`DEVELOPING.md`, *Gotchas*). If a
  recorded head's oleans are gone from the cache, use the PR's merge commit on master
  against its parent, and dump that pair with `runPR.sh` for the recall check.
* **Toolchains** v4.36.0-rc1, v4.36.0-rc2, v4.36.0 and v4.37.0-rc1 are installed.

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

### The checker, as built (P1)

`oleanProbe/`, a Lake package that requires nothing, built with the head's toolchain from the
mathlib checkout (`lake --dir oleanProbe build`). `OleanCheck.lean` compares and grades;
`Main.lean` is the executable, `oleancheck`. The scripts around it: `sides.sh` (both sides'
oleans in one worktree, with their hashes), `select.py` (the modules whose public `.olean`
differs, and which olean files differ, for P2), `hashlist.py` (master's list, and selection from
it alone, as CI would do it), `unpack.sh` (the base's archives of those modules, by name, for
P3), `recall.py` (the rows against a recording), `fields.py` (P2) and `probe.sh` (all of it, for
one recording). Each recording's small outputs are in `oleanProbe/results/LABEL/`.

**What it does.** It imports the head's `Mathlib` and reads each selected module's base public
`.olean`. A first pass runs the structural steps below over every base constant, internal ones
included, and collects those whose types changed. Then each base constant that is not internal
is paired by name with the head's, wherever it now lives, and its type graded, and a
definition's value too:

| grade | meaning |
|---|---|
| `same` | structurally equal; binder names and infos count, `mdata` and hygienic binder names (`inst._@…_hyg.49`) do not |
| `binder-names`, `binder-info` | only binder names differ; binder infos differ (`{a}` → `(a)`) |
| `universe-names`, `universes` | equal once the base's universe parameters are renamed to the head's, in canonical order; `universes` if their number differs |
| `proofs` | equal once proofs are erased, as the dumper erases them |
| `deps` | equal but for the implicit arguments of constants whose types changed (the first pass's), each compared by its explicit arguments, by each side's own signature |
| `defeq-reducible`, `defeq-instances`, `defeq-default` | `isDefEq` in the head's environment, at the first transparency that succeeds |
| `not-defeq`, `timeout`, `error` | `isDefEq` fails, runs out of heartbeats, or throws |
| `unknown` | the base's term names a constant the head lacks |

A row also carries flags: `bi` (the leading binders' infos differ, which `isDefEq` ignores),
`key` (the head symbol `rw` keys on: the left-hand side's for `=`, `↔` and `HEq`), `inst` (equal
once instance-implicit arguments are erased as well: an instance path), `c` (the constants only
one side mentions), `dc` (the constants the base's term applies whose types changed), `bn` (the
first binder names that differ), `uord` (the declared universe order changed), `lp` (their
number), `unsafe`. Base names the head lacks are `gone`; names in a selected module's head
`.olean` that its base `.olean` lacks are `new`.

What building it found:
* **A public `.olean` exports a theorem, and a definition that is not exposed, as an axiom.**
  The kind as declared is in `privateConstKindsExt`'s entries, which the public `.olean`
  carries (`Lean/AddDecl.lean`, v4.36.0-rc2). The checker reads them for the base, and
  `getOriginalConstKind?` for the head. Erasing proofs needs this: with the exported kinds, no
  `_proof_n` counted as a theorem, and 23 of #46072's `_proof_n` read as "not defeq". A
  private `_proof_n` is exported by neither side, so it counts as a proof by its name.
* **The head is imported at `OLeanLevel.exported`**, and read with `setExporting true`, so that
  both sides are the public view that a downstream `module` sees. `loadExts := false`;
  reducibility and projections are read from the imported entries without it. Matchers are not
  (`Match.Extension`'s state), which could matter for a statement with a `match` in it.
* **Internal names are skipped, as the dumper skips them** (`Name.isInternalDetail`, and
  private names): `_proof_n`, `eq_n`, `_unary`, `match_n`, `_auto_n`. They were 827 of the
  1,875 base constants in #46072's 9 modules. A theorem's value is not compared, and a
  definition's is. **Unsafe constants are kept**, though the dumper skips them, at the user's
  request (2026-11-27): their rows say `unsafe`, and nothing in the recordings can check them.
* **The environment must not be freed.** Freeing it at exit touches every imported constant,
  which after a cold import cost seconds of page faults: 20 s of #45526's first 26 s, and 6 s of
  9 modules' 6.6 s. With `importModules (leakEnv := true)` the 9 modules take 0.23 s whether the
  import was cold or warm.
* **`leantar` now comes with the toolchain**, at `$(lean --print-prefix)/bin/leantar`. The one
  in `~/.cache/mathlib` (0.1.17) cannot read the archives (`LTR3`).
* **One archive by name:** master's are at `https://cache.mathlib.org/mathlib4-master/f/HASH.ltar`
  (`Cache/Infra.lean`, `Container.master`), and a module's `HASH` is in `cache lookup`'s output.
* **Selection from master's list alone works** (`hashlist.py select`): on #46072's head, the
  base's list and the head's `.olean.hash` files give the same 9 modules, in 0.6 s. The head's
  modules must be read from its source files, since a reused build directory keeps oleans of
  modules that no longer exist (74 of them in the probe's worktree). With archive names, the
  list is 648 KB, 249 KB gzipped, for 8,685 modules.

### Across the six recordings (P1)

Each run is `probe.sh` with the checker as described above (`oleanProbe/results/LABEL/`).
"Noise" counts reported names whose `k`, `t`, `te` and `v` are all equal in the recording.

| PR | modules selected | recall (`t` or `te` changed) | noise | tiers against grades |
|---|---|---|---|---|
| #46072 | 9 | 0 of 0 | 8, all `proofs` | — |
| #44011 | 17 | 0 of 0 | 8, all `proofs` | — |
| #45277 | 140 | 78 of 78 | 21: 20 `proofs`, 1 `binder-names` | T2: 54 with `inst`, 52 `unknown`, 2 `defeq-reducible`; T4: 13 `not-defeq`, 3 `defeq-default`, 3 `unknown` |
| #45083 | 3 | 4 of 4 | 0 | T3r: 4 `not-defeq` with `bi` |
| #45526 | 136 | 388 of 388 | 3, all `proofs` | T2: 21 `deps`; T4: 363 `not-defeq`, 4 `unknown` |
| #46196 | 16 | 5 of 5 | 0 (1 unsafe, outside the dump) | T2: 5 `defeq-default`, none with `inst`, 1 with `key` |

* **Recall holds on all six.** Every surviving name whose `t` or `te` differs is in a selected
  module and reported, none as `same`. So is every name whose `v` alone differs (26), and every
  name on one side of a recording (`gone` or `new`).
* **Noise is proofs, and one binder name.** Read `proofs` as "same", as the dumper's hashes do,
  and one row is left: #45277's `instEpiπE`, whose hygienic binder `C._@…` is now `C`. That is a
  real change the dumper cannot see (callers can now write `(C := …)`).
* **The checker must erase proofs** (#46072, below), and must compare hygienic binder names as
  equal (#45526, below).
* **T2 is three things, and the flags tell them apart.** #45277's 54 are instance paths: every
  one has `inst` (equal once instance-implicit arguments are erased). 52 of them cannot reach
  `isDefEq`, because the base mentions `instQuiverArrow`, which the PR removed; the other 2 are
  defeq at `reducible`. #46196's 5 coercion swaps have no `inst`, and are defeq only at
  `default`, so `simp` and `rw` do not see through them; `coe_toInteger` also has `key`
  `Subtype.val` → `RingOfIntegers.val`, the `rw` effect its case study describes. #45526's 21
  are `deps`: each applies a constant that lost an argument in the PR.
* **T3r is not defeq**, as expected for reordered binders: `isDefEq` cannot see a permutation.
  `bi` flags all 4. A grade for it would need a structural step that permutes the telescope.
* **3 of #45277's T4s are defeq at `default`**: `dHomologyData_iso_hom` and `_inv`, which now
  name `SpectralObject.d` for what they unfolded, and `ε'_succ`. The comparator calls them real
  changes; they are restatements that `simp` and `rw` would see.
* **`unknown`** comes from constants the head lacks: a removed instance (`instQuiverArrow`, 354
  rows in #45277, most downstream), renumbered `_auto_n` autoparam tactics (#45526's 4) and
  private `_proof_n` (#45277's 3).
* **Cost on the laptop** (the import is 15–20 s cold here; hosted runners took 0.9–1.7 s): the
  check took 0.05 s (16 modules) to 6.6 s (#45526's 136, of which 3.7 s is the first pass and
  reading both sides), with a peak RSS of 2.6–3.0 GB, most of it the import.

### Which olean files to hash (P2)

`select.py` records, for each module whose cache name differs, which of its three olean files
differ; `fields.py` counts each field that differs in a recording by its module's files.

| field | changes | in a module whose public `.olean` differs |
|---|---|---|
| `t`, `te` | 475 | all |
| `v` | 69 | all |
| `a` | 1,031 | all |
| `d` | 1 | all |
| `dep`, `al` | 3, 3 | all |
| added, removed | 23, 9 | all |
| `l` | 1,682 | 1,609; 73 in modules where only `.olean.server` or `.olean.private` differs |
| `src` (module) | 1,770 | 245 |

The source says why (`Lean/DocString/Extension.lean`, `DeclarationRange.lean`,
`Compiler/MetaAttr.lean`, v4.36.0-rc2). Docstrings, Verso docstrings, inherited docstrings,
module docstrings and declaration ranges are exported at the `server` level only, and `meta`
markers at the `private` level only. So:
* **The public `.olean`'s hash selects every change to statements, values, attributes,
  deprecations and names** in these six.
* **A docstring-only change leaves the public `.olean` the same**, and so would one to `md` or
  `mt`. The one `d` change here was in a module with other changes. To select those from
  oleans, master's list needs `.olean.server.hash` (docstrings, `md`) and `.olean.private.hash`
  (`mt`) as well; or those fields stay in the dump (question 4 of *The decision*).
* **Many more modules differ only in `.olean.private` or `.olean.server`** (proofs, ranges):
  #46196 has 16 public against 857 server or private, #45526 136 against 118.

### Fetching only what is needed (P3)

`unpack.sh` downloads the base's archive of each selected module by name, 32 at a time, from
master's container, into an empty directory, with no checkout of the base, and unpacks it with
the toolchain's `leantar`. The archive names come from the list (`hashlist.py`).

| PR | archives | bytes | fetch | unpack |
|---|---|---|---|---|
| #45083 | 3 | 0.6 MB | 0.30 s | 0.16 s |
| #46072 | 9 | 1.1 MB | 0.29 s | 0.15 s |
| #46196 | 16 | 1.4 MB | 0.33 s | 0.57 s |
| #44011 | 17 | 1.7 MB | 0.31 s | 0.18 s |
| #45526 | 136 | 12.5 MB | 0.66 s | 0.34 s |
| #45277 | 140 | 8.4 MB | 0.56 s | 0.47 s |

On the laptop, over its home connection. One at a time, #45526's took 11.5–13.9 s. On #46072
the downloaded files were the same bytes as `cache get`'s.

### Cost on hosted runners (P4)

mathlib-ci run 46100459286 (2026-11-27), from `ci-dev/api-olean-timing` (`f7d9363`: the checker
at `aa03582` with `p4/olean_timing.yml`), pushed with the user's yes. Three runners, ubuntu-26.04
with 4 vCPUs and 16 GB: an AMD EPYC 9V45, a Xeon Platinum 8573C, and a Xeon 6975P-C on AWS. Each
ran the three cases in turn, as the PR's job would. It fetched the head's oleans with `cache
get`, selected modules from base `c1cc962aa0e`'s list, fetched the base's archives by name, and
ran the checker. What each runner printed is in `oleanProbe/p4/run-46100459286.txt`.

| | narrow (#46072) | wide (#45526) | every module |
|---|---|---|---|
| modules selected | 9 | 136 | 8,685 |
| selection | 0.34–0.63 s | 0.18–0.49 s | 0.14–0.19 s |
| base archives | 1.1 MB | 12.5 MB | 425.9 MB |
| fetch | 0.11–0.21 s | 0.34–0.55 s | 11.7–23.1 s |
| unpack | 0.05–0.07 s | 0.41–0.62 s | 22.8–25.1 s |
| the checker's import | 1.2–1.7 s | 0.95–1.6 s | 8.2–23.9 s |
| its first pass | 0.16–0.31 s | 3.5–6.4 s | 45–87 s |
| all modules, first pass included | 0.22–0.43 s | 6.5–11.7 s | 63–121 s |
| the checker, wall | 1.7–2.3 s | 7.9–13.6 s | 76–145 s |
| its peak RSS (`time -v`) | 4.7 GB | 4.8 GB | 7.2–7.4 GB |

* **The rows are the laptop's.** Run 1's `check.jsonl` matched the laptop's row for row, apart
  from the `ms` timings: narrow `results/46072`'s 8 rows, and wide `results/45526`'s 495.
* **Checking every module gave the wide case's 495 rows, and nothing more.** The 8,549 modules
  whose public `.olean` hash is unchanged reported nothing. On #45526, selecting by the hash
  lost nothing, and checking the rest only cost time.
* **What comes before the checker is mostly there already.** The head's `cache get` took 50–68 s
  from nothing (9,100 files), and 38–56 s for the wide head after the narrow one. `post_steps`
  already runs it for the dump, so it costs nothing new. Building the checker took 3.8–4.9 s from
  nothing and 0.14–0.15 s once built, close to the dump's core (2.7–3.0 s).
* **The every-module case read from disk.** Its import took 8–24 s, where the other cases took
  0.95–1.7 s. Run 1's checker read 1.8 GB from disk there, with 15,747 major page faults; the
  narrow and wide cases read nothing. Probably unpacking the base's 8,685 archives pushed the
  head's oleans out of the page cache. Its first pass, over all 8,685 modules, was 45–87 s of
  the 63–121 s.
* **The checker uses one core.** In run 1 its user time was 0.87, 7.1 and 61 s, against wall
  times of 1.8, 7.9 and 76 s. The runner has 4. Splitting the work across modules was not tried.
* **Memory.** Peak RSS counts the mapped oleans. The laptop reported 2.6–3.0 GB for the narrow and
  wide work. By the same measure the dump's largest process peaks at 8.2–9.5 GB, mapping the
  same head oleans (`FINDINGS.md`, *PR 0 on hosted runners*). 7.4 GB at most leaves room in 16 GB.
* **Disk and caches were no trouble.** The runners had 145 GB disks with 103 GB free at the
  start, so freeing the preinstalled tools was not needed. Both forks' caches were still
  there. So were the base's archives in master's container, from a commit of 2026-10-31.
* **The outside author's numbers** for 8,742 modules were 16 s and 12.8 GB, on a machine not
  known (their question 5). Theirs may not include a first pass, or grading at three
  transparencies.
* **The slowest runner throughout was the Xeon Platinum 8573C**, as in *PR 0 on hosted runners*.

**Against `post_steps`'s slack** (`CI_INTEGRATION.md`, *Cost*). `post_steps` runs the dump
(22–31 s) in the background, beside its other checks (67–95 s). In 12 master runs it ended
between 112 s before and 30 s after "Test and lint". Suppose the checker ran after the dump, in
the same background chain, built from nothing. On each runner, the new work (build, selection,
fetch, unpack, check) would be:
* narrow: 6.1–8.1 s, so the chain would end at about 28–39 s, inside the other checks' 67 s;
* wide: 13–20 s, ending at about 35–51 s, also inside;
* every module: 115–199 s, ending at about 137–230 s. That is 42–163 s past the other checks:
  `post_steps` would take up to about 2.7 minutes longer. In runs with no slack, all of it would
  land on the workflow's total. It fits the job's 30-minute timeout and the runner's 16 GB.

Not measured: the checker running beside `post_steps`'s other checks, which share the 4 cores.
The six recordings selected 3 to 140 modules.

### The base view (P5)

The plan was to decode a few extensions' entries from the base's oleans, one at a time. Lean
offers more than that. `importModules` takes, for any module, the files to read it from (`arts`,
an `ImportArtifacts` for each module; Lake passes them so), and reads every other module from
the search path. A module whose three olean files have the same Lake hashes on both sides is the
same bytes on both sides, so there the head's build can stand in for the base's. Given the base's
files for every module where any of the three differs, `importModules` builds the base's own
environment, from the head's build and those files alone: the **base view**. Every reader then
works on it unchanged: Lean's accessors, the dumper's, and Batteries' and Mathlib's.

* **`apiFingerprint.lean --arts FILE`** passes those files to `importModules`.
* **`oleanProbe/baseview.sh`** builds the base view. `baseview.py` lists the modules whose
  `.olean`, `.olean.server` or `.olean.private` differs, or which the head lacks; `unpack.sh`
  fetches the base's archives of those by name; `baseview.py` writes the `--arts` file. All three
  files must be the base's: the dumper imports at the private level, and docstrings and ranges
  are in `.olean.server`.
* **`oleanProbe/p5.sh`** runs it on a recording. It checks the head out and fetches its oleans,
  builds the base view, and dumps both sides as `runPR.sh` does (the touched modules, `--pp
  --exact`): the base from the base view, with no checkout or build of the base.
  `rebuildDumps.py` then checks both dumps against the recording, letting `src` differ. `src`
  hashes the source files on the search path, and in the base view those are the head's.

| PR | base view's modules (only `.olean.server` or `.olean.private` differ) | archives | modules dumped | rows, base / head | fields that differ from the recording |
|---|---|---|---|---|---|
| #45083 | 46 (43) | 5.5 MB | 1 | 9 / 9 | `src` of 1 module |
| #46072 | 110 (101) | 9.0 MB | 146 | 191 / 191 | `src` of 146 modules |
| #44011 | 28 (11) | 2.1 MB | 18 | 438 / 445 | `src` of 18 modules |
| #45277 | 312 (172) | 20.4 MB | 109 | 2,026 / 2,036 | `src` of 109 modules |
| #45526 | 254 (118) | 21.3 MB | 126 | 620 / 617 | `src` of 126 modules |
| #46196 | 873 (857) | 68.0 MB | 1,370 | 1,384 / 1,384 | `src` of 1,370 modules |

Each run's output is in `oleanProbe/results/LABEL/p5.*.txt`.

* **All six reproduce the recorded base dump.** Every recorded row, on both sides, is equal to
  the new dump's in every field but a module's `src`. That includes what these PRs changed: `a`
  in 1,031 rows over four PRs, `d` in 1, `dep` and `al` in 3 each, and 23 names added and 9
  removed. It also includes `t`, `te`, `v`, `s`, `l`, `g` and `rs`. The rebuilt pairs classify
  as the full new dumps do, which is `rebuildDumps.py`'s second check.
* **`src` is the one field the base view cannot give,** since it hashes the base's source. Its
  use is to say whether a file is in the PR's diff, which CI and a local run both have.
* **Not exercised by these six:** none of them changes `x`, `md`, `p`, `mt` or `dm`.
* **On the laptop the base view cost little.** The dumps from it took 9.2, 148, 26, 96, 52 and
  312 s, against the head's 3.1, 105, 27, 48, 52 and 353 s, in 2.2–4.6 GB at most against
  2.8–4.3 GB. These dumps use `--pp`'s full import, and the base view's files were read cold.

### All of `Mathlib` against a real base: #44270 (P5)

#44270 (`to_dual_for`) added a field, `unfold : Bool`, to `TranslationInfo`. That is the entry
type of `to_additive`'s and `to_dual`'s translations, which the dump decodes for `x`. Base
`389347a7c1c`, head `6066db18d42`, v4.35.0-rc3. The head is #44270's merge commit, and the base
the last commit before it whose oleans are in the cache; between the two only `nolints.json`
changed besides #44270. `oleanProbe/p5pair.sh`
dumped all of `Mathlib` with `--entries` three times: from the base's own build, from the head's,
and from the base view. `p5compare.py` compared the two base dumps (`results/44270/`).

* **The base view gave the real base's dump.** All 357,601 declarations and 8,595 module rows
  are in both, equal in every field but 3 modules' `src`. Against the head, the PR changed `l`
  in 66 rows, `t` and `te` in 11, `v` in 10 and `d` in 2, and added 3 names. No row's `x`
  changed.
* **852 modules differed, in all three files:** the ones holding translation entries, whose
  layout changed. Their archives were 46.1 MB.
* **The three dumps took 682, 668 and 736 s** (base, head, base view), in 3.2–3.4 GB. This is
  the prototype, which hashes every type and value; `dump.sh`'s core took 11–14 s on hosted
  runners (`ARCHITECTURE.md`, *The probe that decides the Lean layout*).

### The guard (P5)

The dump decodes the base's entries with the head's types. For Lean's own extensions the
toolchain fixes them. For Batteries' aliases and Mathlib's translations a PR can change them, as
#44270 did, and then the entries must not be decoded: they can only be compared as bytes.

* **By module, as planned, it raises false alarms.** It asks whether a module declaring an entry
  type, or registering the extension, has a different public `.olean`. On #46196 it fired for
  both translation extensions, because `Translate.Reorder` changed. But that PR changed only
  `.1` to `.val` in function bodies there: the checker's P1 run found no constant of that module
  changed.
* **By type, as built, it is exact on both.** `oleancheck --guard EXT=TYPE` collects `TYPE` and
  the inductive types its constructors' fields mention, through type aliases, leaving out
  `Init`, `Std` and `Lean`. It compares each, and each of its constructors, against the base's,
  structurally and by the list of constructors, as the checker compares constants. For the
  translations that is 10 constants, `TranslationInfo`, `Reorder`, `Permutation`, `ArgReorder`
  and `RelevantArg` with their constructors; for aliases, `AliasInfo` and its 3. On #46196 all
  three extensions decode. On #44270 both translation extensions are bytes only
  (`TranslationInfo.mk` changed), and aliases decode. It costs nothing beyond the checker's
  reading of the selected modules.
* **Unguarded, the head's type read #44270's base entries correctly, by luck of layout.**
  `p5/translationGuard.lean` decoded all 26,077 and 15,242 base entries with the head's
  `TranslationInfo`. Each `translation` matched the head's entry of the same name, and `unfold`,
  which the base's objects do not have, read as `false`. The new field is a scalar, stored after
  the object fields, so the read lands just past the base's object, plausibly on the next
  object's header, whose reference count is 0 in a compacted region. A field added before the
  others would shift them all, and a pointer would be read from the wrong place.
* **The fallback says which modules, not which declarations.** `entrydiff` found the
  translations' entries different as bytes in every module that has them, 669 for `to_additive`
  and 191 for `to_dual`, because every entry's layout changed. Alias entries were the same bytes
  in all 852 modules, so saving entries again adds no noise. After a type change, then, the
  comparison can say that a module's translations changed, and no more. It took 4.1 s for the
  852 modules.

### Both environments in one process (P5)

`p5/twoEnvs.lean` imports `Mathlib` from the head's build, from the base view, or both, at the
exported level with `loadExts := false`, as the checker imports. On #44270's base view, run twice
each on the laptop (`results/44270/p5.twoEnvs.txt` has the second run):

| | head alone | base view alone | both |
|---|---|---|---|
| import | 13.3–16.8 s | 4.3–14.1 s | the head 3.4–13.5 s, then the base view 14.2–19.3 s |
| peak RSS | 3.0–4.7 GB | 3.2–4.0 GB | 3.4–4.4 GB |

* **Both fit, and each environment is its own.** The base view's 852 modules have 100,004
  constants, all in the head, 12 with another type: the 12 the checker's first pass finds.
* **The second import was the slower,** 14–19 s where the base view alone took 4–14 s.
  Probably its files cannot be mapped at the addresses the first import took, and are read and
  relocated instead. Not checked.
* **Peak RSS did not double,** but the laptop's figures vary by 1.7 GB between runs of the same
  import.

### #46072, the noise control

* **Selection:** the 9 modules whose public `.olean`'s Lake hash differs, the case study's 9.
* **Recall:** no surviving name's `t` or `te` differs, so there is nothing to miss.
* **Noise: 8 rows, all graded `proofs`**, equal once proofs are erased. They are the case
  study's 8: the values of `DirectSum.congrLinearEquiv`, `modelWithCornersEuclideanHalfSpace`,
  `MeasurableEquiv.arrowCongr'`, `PerfectionMap.lift`, `ProfiniteGrp.limitCone` and its
  `to_additive` copy, and `AddCircle.openPartialHomeomorphCoe` (the control, only renumbered);
  and the statement of `Nat.minSqFacAux.eq_def`. Read `proofs` as "same", as the dumper's
  hashes do, and there is no noise.
* **Must the checker erase proofs?** Yes. Without erasing (`--no-erase --values`), `isDefEq`
  at `reducible` accepts all 8 too, by proof irrelevance and by name. But it reads the base's
  `foo._proof_3` as the head's constant of that name, which after a renumbering states
  something else, so it is right here only because the names line up. Erasing is structural
  and needs only theorem-ness.
* **`LaurentSeries` has no row**, as predicted: its one change is an extension entry. The
  dump's `a` catches it (P5).
* **Cost on the laptop:** the import 17.4 s (laptop imports have been slow before, 39 s in
  `FINDINGS.md`; hosted runners took 0.9–1.7 s), the 9 modules 0.23 s, peak RSS 2.7 GB.

### #45526, many real changes

Base `c1cc962aa0e`, head `1cd672edbe2` (from the fork), v4.36.0-rc2. Two of the checker's
steps come from this recording.

* **Selection:** 136 modules, whose public `.olean`, `.olean.private` and `.olean.server` all
  differ. 116 more differ only in `.olean.private`. The dump covers 126 of the 136.
* **Recall: all 388** surviving names whose `t` or `te` differs are reported, none as `same`.
  All 8 whose `v` alone differs have a value grade. The 6 base-only names are `gone` and the 3
  head-only names `new`.
* **Noise: 3 rows**, all `proofs`, in `KaehlerDifferential`. A first run had 42 more, graded
  `binder-names`: every one was a hygienic instance binder renumbered (`inst._@…_hyg.49` →
  `_hyg.46`), which no caller can name. The checker now counts two hygienic names as equal.
* **The 21 T2s are not instance paths.** A first run graded all 21 `error`: `isDefEq` threw
  "function expected", because the base's term applies a constant that lost an argument in
  this PR, such as `PreservesCoimage.iso`, `KaehlerDifferential.map` or `cancelBaseChange`, so it
  does not typecheck in the head's environment. The checker now finds such constants first
  (`dc`: a first pass of the structural steps over all 136 modules found 661 constants whose
  types changed). It then compares each application of one by its explicit arguments only, by
  each side's own signature. All 21 are equal so (grade `deps`): each statement changed only
  because something it applies did, and that is reported on its own. 4 of the 21 also swap an
  instance (`c`: `IsScalarTower.to_smulCommClass` → `instSMulCommClass`).
* **The 367 T4s:** 363 `not-defeq`, as removing a hypothesis should be, and 4 `unknown`. Those
  4 mention an `_auto_n` constant, the tactic of a `(h : p := by tac)` argument, which the head
  renumbered or dropped. Like `_proof_n`, these could be compared up to their numbering.
* **Outside the dump**, in the 10 modules downstream of a touched one: 62 `deps`, 20 values
  `deps`, 2 `not-defeq`. 11 names are `gone` or `new` and not in the recording: `congr_simp`
  lemmas realized on demand in one module and not the other.
* **Cost on the laptop:** the import 14.9 s, then 6.6 s for the 136 modules, of which 3.7 s is
  the first pass and reading both sides' oleans. The grading itself took 83 ms. Peak RSS 3.0 GB.
  The first run took 26 s for the same work, 20 s of it freeing the environment at exit (*The
  checker, as built*).

### The renderer's cost (step 0, on the laptop)

*Building, for (d)*, step 0, on 2026-11-28: what a renderer in Lean costs, before the posting
workflow is asked to run one. `renderProbe/` is a Lake package with its own `lean-toolchain`
(v4.37.0-rc1), which needs no Mathlib.

* **What it is.** A port of `apidiff`'s Markdown rendering (`api-fingerprint/core`, `render/`)
  on the paths a delta at names' fields takes:
  * the `list`, `by-module-pair` and `noise` styles, and the warning box;
  * the phrasebook's notes for names, and its headlines;
  * links into a PR's Files changed tab, or at a commit for a file outside the diff, with the
    re-render that links only modules past `max-linked-section`.

  It has 826 lines of Lean (`Render.lean` 563, `Json.lean` 196, `Sha256.lean` 67), where the
  Python's `render/` has 653.
* **It writes the Python's bytes.** It was compared on the deltas of all 35 recordings at names'
  fields, and on two deltas of all of `Mathlib` that PR 1's engine wrote from #44270's head dump
  (`pair44270/head.jsonl`):
  * *everything*: an empty base against it, 113 MB, 366,199 items;
  * *rename*: every name in every other module renamed, 96 MB, 355,911 items.

  Each was rendered three ways: with links into a PR, with a base commit too, and with no links.
  All 111 outputs equal the Python's byte for byte.
* **Three things a Lean renderer does itself:**
  * **JSON in order.** `Lean.Json` keeps an object's keys sorted, and the delta's `classes`
    gives the sections' order by its keys' order. So the probe reads JSON itself (`Json.lean`).
    A delta that Lean writes should give order with arrays.
  * **Unicode classes.** Python's `\s` and `\w` are Unicode classes, and Lean's core has no
    Unicode tables. `pySpace` is `str.isspace`'s short list. `pyWord` approximates `\w` by ASCII
    letters, digits and `_`, with the letter-like characters Lean allows in identifiers
    (`Lean.isLetterLike`, `isSubScriptAlnum`). On these deltas the names that notes mention are
    module names, so nothing tells the two apart.
  * **SHA-256**, for GitHub's `#diff-…` anchors.
* **The binary must not import `Lean`.** `render` imports only `Init` and `Std`. It is 3.2 MB on
  macOS arm64, 0.8 MB gzipped, and links only the system's `libc++` and `libSystem`. `leanjson`,
  which imports `Lean.Data.Json.Parser` to time it, is 116 MB, since an executable links the
  whole import closure. The analysis needs `Lean`; the renderer is a target of its own.
* **Built from nothing,** with the toolchain installed: 5.2 s.
* **Time and memory,** on an Apple M4, five runs each, against `python3 -m apidiff render
  --format markdown` on Python 3.15.2. *synth* is the synthetic delta below.

  | delta | bytes | items | Lean | Python | `Lean.Json.parse` alone |
  |---|---|---|---|---|---|
  | everything | 113 MB | 366,199 | 1.19–1.67 s, 582–672 MB | 2.97–3.60 s, 0.75–1.30 GB | 0.97–1.45 s |
  | rename | 96 MB | 355,911 | 1.17–1.22 s, 584 MB | 2.49–2.65 s, 1.15–1.30 GB | 0.82–0.97 s |
  | synth | 114 MB | 358,076 | 1.17–1.77 s, 581–674 MB | 1.92–2.64 s, 0.63–0.79 GB | 0.94–1.24 s |
  | #46196's | 866 B | 0 | under 0.01 s, 4.6 MB | 0.35–0.53 s, 25 MB | |

  On the large ones, Lean's time goes mostly to reading the delta (about 0.6 s) and building the
  view (0.35–0.6 s); the Markdown itself takes 0.1–0.4 s. Its own reader is about as fast as
  `Lean.Json.parse`. A delta at names' fields for a real PR is small: the 35 recordings' are
  0.8 MB in all.
* **For hosted runners** (`renderProbe/p0/`):
  * `synth.py` writes a synthetic delta of about the same shape as *everything*, so that a
    runner needs neither the dumps nor the engine: 114 MB, 358,076 items, 8,595 modules. The
    same seed gives the same bytes (sha256 `f122a55b…`), and both renderers write the same
    Markdown from it (`e285171b…`).
  * `small.tar.xz` holds the 35 recordings' deltas with the Python's Markdown, 43 KB.
  * `render_timing.yml` is the workflow, for a `ci-dev/api-render-timing` branch. One job
    installs elan and the toolchain and builds the renderer, then leaves the binary as an
    artifact and in the Actions cache, with the toolchain. Then three fresh runners get the
    renderer five ways:
    * the artifact, standing in for a binary that mathlib-ci publishes;
    * a public release asset of about its size (elan's, 5.3 MB);
    * the binary from the Actions cache;
    * the toolchain from the Actions cache, with the renderer built;
    * everything installed and built from nothing.

    Each runner then renders the small deltas, checked against the Python's Markdown, and the
    synthetic delta three times. Run on 2026-11-28, with the user's yes (*The renderer's cost on
    hosted runners*).

### The renderer's cost on hosted runners (step 0)

mathlib-ci run 46124757433 (2026-11-28), from `ci-dev/api-render-timing` (`baca404`: the probe
at the prototype's `2ee637e`, with `p0/render_timing.yml`), pushed with the user's yes. One
runner built, then three ran the timing, all ubuntu-26.04 with 4 vCPUs: an AMD EPYC 9V45, an
EPYC 9V74 and a Xeon 6975P-C on AWS. What each printed is in `renderProbe/p0/run-46124757433.txt`.

| | EPYC 9V45 | EPYC 9V74 | Xeon 6975P-C |
|---|---|---|---|
| (a) the artifact (`download-artifact`) | 1.03 s | 1.49 s | 2.17 s |
| (b) a 5.3 MB release asset (`curl`) | 0.24 s | 0.27 s | 0.26 s |
| (c) the binary from the Actions cache | 0.78 s | 1.20 s | 2.27 s |
| (d) the toolchain from the Actions cache, then the build | 16.6 + 2.3 s | 18.0 + 3.1 s | 18.7 + 2.9 s |
| (e) elan, the toolchain and the build, from nothing | 0.5 + 17.7 + 2.5 s | 0.9 + 18.7 + 3.3 s | 1.1 + 14.4 + 2.9 s |
| the 114 MB synthetic delta, three runs | 1.21–1.22 s | 1.48–1.50 s | 1.42–1.44 s |
| its peak RSS | 704 MB | 704 MB | 704 MB |

* **The same bytes everywhere.** On every runner the 35 recordings' deltas rendered as the
  Python's Markdown, and the synthetic delta's Markdown had the laptop's hash. Each runner's
  own build of the renderer was the same bytes as the build job's: it is reproducible.
* **The binary.** On Linux x86-64 it is 7.1 MB, with debug information, and 2.0 MB gzipped. It
  links only glibc (`libc`, `libm`, `libpthread`, `libdl`, `librt`). `leanjson`, which imports
  `Lean.Data.Json.Parser`, is 137 MB.
* **A binary is fetched in about a quarter of a second.** A 5.3 MB GitHub release asset, elan's,
  standing in for the renderer's, took 0.24–0.27 s. The artifact and the cache took 0.8–2.3 s, most of it the actions' own setup;
  those routes also need a token or a cache key that the posting workflow would have to manage.
* **A toolchain is not worth installing there.** It is 3.4 GB unpacked, and took 14–19 s from
  GitHub, and 17–19 s from the Actions cache (822 MB compressed), so caching it saves nothing.
  With it, the build took 2.3–3.3 s.
* **Rendering the worst case is cheap.** The synthetic delta, 358,076 items, took 1.21–1.50 s:
  0.50–0.72 s reading the JSON, 0.39–0.47 s building the view, 0.10–0.12 s the Markdown. Peak RSS
  was 704 MB.

**Proposed, from this:**
* mathlib-ci publishes the renderer as a GitHub release asset, built by its own workflow from a
  tagged commit, stripped or not.
* The posting workflow downloads it by URL and checks its sha256 against one recorded beside
  the mathlib-ci commit it pins (`get-mathlib-ci`). Since the build is reproducible, anyone can
  rebuild that commit and compare the hash, so the binary is as trusted as the pinned source.
* If the download fails, the posting workflow builds from the pinned source: 17–23 s.
* Either way it adds under a second to the posting workflow, and keeps it free of a toolchain.

### The renderer, in the package (step 2, commit 1)

`f006b93` on `api-fingerprint/tool` (2026-11-28): `scripts/pr_summary/apidiff/`, a Lake package
with no `lean-toolchain`, whose library `ApiDiffRender` imports only `Init` and `Std`.
`apidiff-render` is 3.3 MB on macOS arm64, as the probe's 3.2 MB.

* **What it adds to the probe**, to be the whole of the Python's `apidiff render`:
  * the text format, with `--all`, and links into a commit's page (`--commit-diff`);
  * the layout's limits as options, with Mathlib's profile's values as defaults: the
    renderer reads nothing but the delta;
  * every child relation (text lists `made` and the rest; Markdown, as the Python, only `sub`),
    the files left out of a side, and all four counts;
  * standard input (`-`), and exit codes: 1 for a delta it cannot read or render, 2 for a bad
    command line.
* **The delta read as untrusted**, since (d) writes it in the PR's own CI job:
  * **JSON exactly as RFC 8259 has it.** Where JSON leaves a choice the reader makes
    `json.loads`'s: a key given twice keeps its first place and its last value. It refuses
    what `json.loads` takes beyond the standard (`NaN`), a lone surrogate, raw control
    characters in strings and nesting past 512. Every byte is read through a bounds check, so
    no input makes it panic. The probe's reader took `--1` as a number and `\x` as an escape,
    and panicked on a truncated input.
  * **The delta read strictly.** A missing key that the Python requires, or a value of another
    type than it is used as, stops rendering with the key's name. A line number must be a
    natural number, so nothing but digits reaches a URL from it.
  * **Everything escaped.** Class titles, the shape and its count words are escaped in the
    Markdown; the Python took them from its own code. No real delta's output changes by it.
  * **Text made inert.** Control characters other than tab and newline print as U+FFFD, so a
    name cannot send a terminal escape sequence.
  * **A reference that escapes to nothing** is left out of a note. The Python's pattern would
    match it empty between characters; the probe's loop would not have ended.
* **The same bytes as the Python** (`leanRenderCheck.py`, new): 323 of 323 renderings. Each delta
  was rendered seven or eight ways: text, with `--all`, Markdown without links, without a
  commit, with links into a PR, into a commit, with `max-linked-section` at 2,000, and with
  three items a class. The deltas:
  * the 35 recordings', at names' fields, by the core's engine, each linked to its own PR or
    commit;
  * five made for it: `edges`, which reaches every path the renderers have (warnings, a folded
    item flagged, every kind of child, renamed modules and files outside the diff, lines on the
    base's side, names with backticks, spaces and Greek, notes to escape and cut, every cap),
    one with keys given twice, and the three headlines no recording reaches;
  * three of all of `Mathlib`: `synth.py`'s 114 MB one (sha256 `f122a55b…`, as before), and,
    from #44270's head dump, an empty base (113 MB, 366,199 items) and every name in every
    other module renamed (99 MB, 362,518 items).

  13 hostile deltas rendered or were refused as meant: HTML in titles, shape and count words;
  control characters in names and notes; twelve malformed ones, each with its message.
* **Time and memory** on an Apple M4, three runs each, Markdown linked into a PR: 1.14–1.26 s
  and 566–648 MB on the three large deltas; the probe took 1.05–1.57 s and 664–674 MB on the
  synthetic one. Its stricter reader, with an index of each object's keys, made it no slower.
* **Toolchains.** It builds, and `lake test` passes, at v4.35.0-rc3, v4.35.0-rc4,
  v4.36.0-rc1, v4.36.0-rc2, v4.36.0 and v4.37.0-rc1: every toolchain of the recordings.
* **`lake test`** renders the 22 cases in `test/render/`, about 190 KB, in 72 renderings: four
  recordings (#44239, #45277, #45302, #46196), the five made deltas, `hostile-titles` and
  12 malformed deltas. The first nine's expected output is the Python's; the rest's is the Lean
  renderer's own, written by `leanRenderCheck.py --write-tests` and read by eye.
* **Lake** needs the test driver named `«render-test»` in `testDriver`: a bare `render-test` is
  "unknown".


### Reading both sides (step 2, commit 2)

`73ed210` on `api-fingerprint/tool` (2026-11-28): the library `ApiDiff` and the executable
`apidiff`, with `index` and `run`. `run` reads both sides and stops: the analysis is commit 3.
`apidiff` links `Lean` and `Lake`, for Lake's TOML parser and hashes, and is 117 MB on macOS.

* **`apidiff index LOOKUP`**, under `lake env` in a built checkout, writes the index: a header
  (`apidiff-index 1`, the toolchain, each dependency's revision from `lake-manifest.json`), an
  empty line, then a line per module that LOOKUP (`cache lookup 'Mathlib.+'`) lists: the
  module, its archive, and the Lake hashes of its `.olean`, `.olean.server` and
  `.olean.private`, tab-separated, sorted by name as strings. On #46196's head: 8,726 modules,
  949 KB, as estimated in question 4.
* **`apidiff run (--base-index FILE | --base-dir DIR)`**, in the head's checkout:
  * **selects** each base module any of whose three files has another Lake hash at the head, or
    which the head lacks. The head's files are found once per root, under the first search-path
    entry with a directory named for it. Lean's own `findWithExt` changed at v4.36.0 (it now
    checks that the file exists, and `findRootWithExt` is new), so the package has its own,
    the same at every toolchain;
  * **fetches** the selected modules' archives from `MATHLIB_CACHE_DIR`, or in one `curl` from
    the profile's URL into `WORK/ltar` (never into `MATHLIB_CACHE_DIR`), and unpacks them into
    `WORK/base` with the toolchain's `leantar`;
  * **checks** each unpacked file, hashed as Lake hashes it, against the index;
  * **imports** the profile's roots, at the private level with `loadExts := false`: the head,
    then the base view, with the base's files of the selected modules as `arts`;
  * **stops** on another toolchain, or a dependency at another revision, before fetching.

  It writes `WORK/selection.tsv` (module, archive, why) and logs each stage to standard error,
  ending with the modules under the roots that only one side has.
* **`--base-dir DIR`** makes the index from DIR's own `lib/lean` (Lake's `.hash` files) and reads
  the base's files there.
* **The profile** (`profiles/mathlib.toml`) has the roots and `[cache] url`, read with Lake's
  TOML parser; an unknown key is an error. Features, coverage and policy join it in commit 3.
* **Lake's `.hash` files are hex,** and Lake's reader takes exactly 16 digits. 2 of the 52,548
  in #46196's build hold 15, the hash without its leading zero (`Mathlib.Topology.Order.Real`'s
  `.olean.hash` is `985716560142465`; the file hashes to `0985716560142465`). Lake would hash
  such a file again; `apidiff` pads it, and so does the check when it makes an index from a
  snapshot, which has 1 or 2 such values a side.

**Checked** by `leanSidesCheck.py` (new):
* **`small`**: two projects built from source at v4.37.0-rc1, plain and in the module system.
  The head changes `Small.B`'s docstring, drops `Small.C` (two constants) and adds `Small.D`
  (one). With `--base-dir`, both select exactly `Small` (its imports changed), `Small.B` and
  `Small.C` (the head lacks it). `Small.B`'s docstring is in `.olean.server` alone in the
  module system, and in the `.olean` otherwise. The base view has `Small.C` and not `Small.D`,
  and one constant more than the head. A stale `.hash` file, another toolchain and another
  dependency are each refused, with exit 1.
* **`recordings`**, the six of *The base view*, in `.worktrees/api-probe`, run twice (before
  and after the finder above; both as below). `apidiff index` on each head's build equals the
  index made from its `sides.sh` snapshot. `run` with the base's index, made from the base's
  snapshot, selects the modules `baseview.py` listed (`oleanProbe/results/LABEL/p5.ltars.txt`),
  with their archives, in its order and for its reasons, then imports both sides. #46196 was
  run again with an empty `MATHLIB_CACHE_DIR`, and all 873 archives were downloaded from
  `cache.mathlib.org`.

  ```bash
  MATHLIB_CACHE_DIR=SNAP/mcache python3 leanSidesCheck.py recordings \
    --wt ../../.worktrees/api-probe --snap SNAP --work DIR --download 46196
  ```

  SNAP is the first olean session's scratchpad (`STATUS.md`, *Environment*, *Disk*).

On an Apple M4, the second run, with 7.9 GB of swap in use:

| PR | toolchain | selected | archives | select | unpack | check | head import | base view import | peak RSS |
|---|---|---|---|---|---|---|---|---|---|
| #46072 | v4.36.0-rc2 | 110 | 9.0 MB | 0.67 s | 0.20 s | 0.05 s | 26.6 s | 12.6 s | 5.99 GB |
| #45526 | v4.36.0-rc2 | 254 | 21.3 MB | 0.34 s | 0.28 s | 0.09 s | 16.5 s | 12.8 s | 5.95 GB |
| #44011 | v4.36.0-rc2 | 28 | 2.1 MB | 0.35 s | 0.04 s | 0.01 s | 15.5 s | 13.2 s | 6.08 GB |
| #45277 | v4.36.0-rc2 | 312 | 20.4 MB | 0.35 s | 0.50 s | 0.09 s | 17.4 s | 13.5 s | 6.15 GB |
| #45083 | v4.36.0-rc1 | 46 | 5.5 MB | 0.36 s | 0.09 s | 0.02 s | 17.0 s | 14.4 s | 5.94 GB |
| #46196 | v4.36.0 | 873 | 68.0 MB | 0.35 s | 1.45 s | 0.32 s | 20.9 s | 14.5 s | 6.20 GB |
| #46196, downloaded | | 873 | 68.0 MB in 2.18 s | 0.42 s | 1.19 s | 0.28 s | 22.9 s | 13.1 s | 6.35 GB |

* **The imports are the cost,** and the laptop's are slow: hosted runners imported `Mathlib` in
  0.9–1.7 s in P4. In the first run, with 15.9–17.7 GB of 16 GB's swap in use by other
  programs, the head took 70–147 s and the base view 28–82 s, at 2.6–3.9 GB peak RSS and
  8.7 GB of memory footprint. Hosted runners come with step 3.
* **The base view is the faster import** here, as in P5 (*Both environments in one process*),
  though it is imported second.
* **Selection** took 6.4–7.3 s at first, with Lean's `findWithExt` per module: the checkout's
  build is the ninth search-path entry. Finding each root once and reading the hashes in
  parallel made it 0.3–0.7 s.

### The engine, names and the delta (step 2, commit 3)

`af04b6e` on `api-fingerprint/tool` (2026-11-28): `apidiff run` compares both sides and writes
the delta, or prints it as text, and `apidiff explain NAME` says what each side's environment
says of a name and which step listed it. The Python's engine and names feature
(`.worktrees/api-core`'s `core/engine.py`, `feature.py`, `delta.py` and `features/names.py`)
are ported step for step.

* **`ApiDiff/Sides.lean`:** each side's declarations, by the dumper's rule (reasonable, under the
  roots), with names' facts read from the environment: `k` from the `ConstantInfo`, `m` from the
  module index, `rs` from `isReservedName` once the matchers are loaded, and `l` from
  `findDeclarationRanges?`. Only the declarations of the compared modules get facts: those
  selected, and those that one side lacks. Every declaration that counts is counted. The gate
  counts the matchers' and the declaration ranges' entries on each side, and leaves out `rs` or
  `l` as the dumper does.
* **`ApiDiff/Engine.lean`:** the phases, Explain's slots, the pool, links, items and the
  context, as the Python has them. A feature is a value made for each run, holding its own
  state, so names' `made` is a reference its steps share rather than a fact the engine checks.
  Names are strings, as `Name.toString` writes them, sorted as strings.
* **`ApiDiff/Delta.lean`:** the delta, schema 1, written as Python's `json.dumps(indent=1,
  ensure_ascii=False)` writes it (`J.render`, beside the renderer's reader), so the two engines'
  deltas can be compared as bytes. `dropped` is always empty: there are no dump files.
* **`ApiDiff/Features/Names.lean`:** names' six steps and eight classes.
* **The profile** gains `features`, `[coverage]` and `[policy]`, as the Python's.
* **`ApiDiff/Compat.lean`:** loading the matchers needs `setState (log := .unlogged)` from
  v4.36.0-rc1, where the matchers' extension logs its writes, and has no `log` before. An
  elaborator picks the call by whether the toolchain declares `EnvExtension.WriteLog`. The
  package builds at all six toolchains of the recordings, v4.35.0-rc3 to v4.37.0-rc1, and `lake
  test` passes at v4.35.0-rc3, v4.36.0 and v4.37.0-rc1.
* **Whether a module's file is in the diff** comes from `--changed FILE` or `--base-commit REV`
  (`git diff --no-renames --name-only REV HEAD`), as *Step 2 in detail* planned; without either,
  it is null, which the renderer links as a file in the diff.
* **`--all-modules`** compares every declaration; the checks use it to show that comparing only
  the selected modules loses nothing.

**Checked** by `leanEngineCheck.py` (new), against the Python run on dumps of the same commits.
The recordings' own dumps cover only the modules each PR touched, so their counts cannot equal a
run over all of `Mathlib`, and a name realised in a module the PR did not touch is missing from
them. The Python therefore reads full dumps of both sides, from the core dumper (`apidump/` on
`api-fingerprint/core`), and the two deltas must be the same bytes.

* **`small`**: two projects built from source at v4.37.0-rc1, plain and in the module system,
  made to reach all eight classes. The Python's delta has 18 removed with what is folded under
  them, 2 modules deleted, 16 added, a new module, 2 modules split off (one a rename, which
  `renamed` pairs), 5 moves, 2 changes of kind (a structure made a definition, with the 10 names
  Lean made for it, and a definition made a theorem), and 3 `congr_simp` lemmas, one gone, one
  new and one realised in another module. Both Lean deltas, on the 42 and 30 declarations of the
  selected modules and on all 47 and 35, are the Python's bytes. `explain` says what is meant of
  a moved name, an unchanged one (not compared), a type whose kind changed, a name Lean made for
  it, a `congr_simp` lemma and a deleted module. `eq_1` and the like are internal details, which
  never count, so the lemmas realised on demand are `simp`'s `congr_simp`.
* **`recordings`**: the six of *The base view*, in `.worktrees/api-probe`, each side's oleans
  from the first olean session's `mcache` and dumped by the core dumper (17–30 s a side), with
  the diff's files from `git diff`. **All six deltas are the Python's bytes, both ways.** Three
  are empty, as at names' fields before; #44011 has 7 added and a `congr_simp` realised, #45277
  2 removed, 7 added and 7 `aux`, #45526 3 added and 7 `aux`.
* **`pair44270`**: #44270 at v4.35.0-rc3, where the core dumper does not build (its
  `setState` takes `log`). The Python read P5's prototype dumps of both sides, reduced to names'
  fields and sorted by name; the Lean tool, the index made from P5's base snapshot and the
  archives in `mcache44270`. **The same bytes, both ways**: 3 added, out of 357,601 and 357,604.

```bash
MATHLIB_CACHE_DIR=SNAP/mcache python3 leanEngineCheck.py recordings \
  --wt ../../.worktrees/api-probe --snap SNAP --work DIR [--reuse]
MATHLIB_CACHE_DIR=P5/mcache44270 python3 leanEngineCheck.py pair44270 \
  --wt ../../.worktrees/api-probe --pair P5/pair44270 --work DIR
```

SNAP is the first olean session's scratchpad and P5 the third's (`STATUS.md`, *Environment*,
*Disk*).

**Each side is read straight after its own import.** At first `run` imported both and then read
both. The side read second, the head, took 37 s for the pass over its 809,000 constants, against
0.6–0.9 s for the base view read first: its pages had been paged out while the base view was
imported. The modules compared are known before either import: those selected, and any the
base's index lacks, which only the head can have. If a module on one side only falls outside
those (a module the head's build holds that its roots no longer import), both sides are read
again with it; no pair here did.

On an Apple M4, the second run, after that change, with 8.3 GB of 9.2 GB of swap in use by
everything on the laptop:

| pair | toolchain | selected | declarations compared | head import, read | base view import, read | analysis | peak RSS |
|---|---|---|---|---|---|---|---|
| #46072 | v4.36.0-rc2 | 110 | 8,435 of 360,213 | 18.3 s, 0.46 s | 12.7 s, 0.40 s | 0.01 s | 6.03 GB |
| #45083 | v4.36.0-rc1 | 46 | 4,813 of 358,420 | 16.4 s, 0.52 s | 34.9 s, 13.5 s | 0.02 s | 5.60 GB |
| #44011 | v4.36.0-rc2 | 28 | 3,242 of 362,044 | 38.7 s, 15.4 s | 16.8 s, 0.60 s | 0.01 s | 6.00 GB |
| #45277 | v4.36.0-rc2 | 312 | 19,136 of 363,045 | 16.4 s, 5.09 s | 29.2 s, 8.04 s | 0.05 s | 5.14 GB |
| #45526 | v4.36.0-rc2 | 254 | 14,887 of 360,209 | 14.2 s, 0.44 s | 11.1 s, 0.51 s | 0.02 s | 6.53 GB |
| #46196 | v4.36.0 | 873 | 67,169 of 364,161 | 19.3 s, 0.74 s | 12.1 s, 0.59 s | 0.09 s | 6.38 GB |
| #44270 | v4.35.0-rc3 | 852 | 70,528 of 357,604 | 17.8 s, 0.63 s | 12.8 s, 0.55 s | 0.10 s | 6.37 GB |
| the same, every module | | | all | 16.0–24.3 s, 2.4–2.9 s | 11.4–13.1 s, 1.3–1.4 s | 0.59–0.73 s | 6.48–6.86 GB |

* **The imports are still the cost,** as in *Reading both sides*; hosted runners come with step 3.
* **Reading a side's selected declarations takes about half a second.** The three slow reads,
  5–15 s, came with an import twice as slow as the rest: the laptop was paging. Every module's
  facts take 1.3–2.9 s a side, so comparing only the selected modules saves about 3 s here.
* **The analysis is under 0.1 s** on the selected declarations, and 0.6–0.7 s on all of them.
* **`apidiff-render` is 3.3 MB, as before;** the JSON writer it now carries is small.

**Not checked:** the other 29 recordings were not counted for archives. Each would need full
dumps of both sides, about 8 minutes, and the classes the six do not reach, `moved`,
`mod-added`, `mod-removed`, `mod-split` and `kind`, are reached by `small`. The selection was
not checked again against `baseview.py` (`leanSidesCheck.py recordings`): its code did not
change. Time and memory on hosted runners come with step 3.
