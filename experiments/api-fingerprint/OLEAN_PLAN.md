# Statements from the base's oleans: the plan

**Status, 2026-11-27: probe under way.** P1's checker is built, and #46072 is checked
(*Results*). Written from a discussion with the user on
2026-11-27, after someone outside this work described a "constant checker" of their own. The
plan is to test that design on our recordings and on hosted runners first, and to build only
once the user has read the results (*The decision*). Nothing in `ARCHITECTURE.md` changes
until then.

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
of *The decision*.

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

For the user, after the probe:
1. Whether statements are graded this way, in place of 2b's hashes as the statement
   comparison, of `--pp` (step 3) and of `semhash` (step 4).
2. The grades, and which of them the comment calls cosmetic.
3. The line between Lean and Python. **Proposed:** Lean writes facts per declaration
   (removed, added, unchanged, or changed with a grade) as a file in `post_steps`'s artifact.
   The Python Explain stage and the rendering read it in the trusted workflow, as they read
   the dump. The file is still untrusted data, as the dump is.
4. Whether attributes and docstrings stay in the dump (P5).
5. Whether the bump path is built now, or bump PRs keep the names diff for a while.
6. What happens to 2b's hasher branch; and to #99 and #101, but only if attributes move (4).

**Not blocked, proposed:** PR 0 and 1a to 1c. Names come from the dump either way. PR 0's
analysis and rendering would read the facts file as one more input, and its `dump.sh` is
where master's hash list would be written.

## Building, after the decision

A sketch. Each step is a PR of its own, in this order, with details written once the probe is
in:
1. **Master publishes the hash list,** with archive names, from `dump.sh`. It comes first
   because a PR can use it only once its merge base has it, as with step 1's `api.jsonl`.
2. **The checker:** a Lake package here beside `apidump/`, run in `post_steps` after the
   dump. It writes the facts file. `post_steps` then needs `actions: read`, to fetch the
   merge base's list (the lookup `CI_INTEGRATION.md`, *Cost*, proposed for `--pp`).
3. **The statements feature** in `apidiff/`, reading the facts file.
4. **Its rendering.**
5. **The bump path** (P6).

**Tests:**
* Unit tests build small base and head modules from source at the current toolchain, as
  `entriesCheck/` does, so no olean is committed.
* The real-PR corpus is a list of master commits, each with its parent and its expected
  facts. A scheduled job runs it again from the cache, at each commit's toolchain.

## Starting

For the session that runs the probe:
1. Read this file. Then read `data/case-studies/46072/README.md` (*The public `.olean`s*) and
   `oleanDiff.lean`, then `STATUS.md` (*Environment*) and `DEVELOPING.md` (*Committing*,
   *Gotchas*).
2. If the outside checker's code has been shared, start from it.
3. Work on `prototype/api-fingerprint`, in `oleanProbe/`. Commit each result once it is
   checked, with `STATUS.md` updated in the same commit.
4. Do P1 to P3 locally, in that order. Stop and report if P1's recall check misses anything.
5. Ask before pushing the `ci-dev/…` branch for P4.
6. Report to the user, with *The decision*'s questions, before building anything.

## Results

### The checker, as built (P1)

`oleanProbe/`, a Lake package that requires nothing, built with the head's toolchain from the
mathlib checkout (`lake --dir oleanProbe build`). `OleanCheck.lean` compares and grades;
`Main.lean` is the executable, `oleancheck`. The scripts around it: `sides.sh` (both sides'
oleans in one worktree, with their hashes), `select.py` (the modules whose public `.olean`
differs, and which olean files differ, for P2), `unpack.sh` (the base's archives of those
modules, by name, for P3), `recall.py` (the rows against a recording), `fields.py` (P2) and
`probe.sh` (all of it, for one recording). Each recording's small outputs are in
`oleanProbe/results/LABEL/`.

What building it found:
* **A public `.olean` exports a theorem, and a definition that is not exposed, as an axiom.**
  The kind as declared is in `privateConstKindsExt`'s entries, which the public `.olean`
  carries (`Lean/AddDecl.lean`, v4.36.0-rc2). The checker reads them for the base, and
  `getOriginalConstKind?` for the head. Erasing proofs needs this: with the exported kinds, no
  `_proof_n` counted as a theorem, and 23 of #46072's `_proof_n` read as "not defeq".
* **The head is imported at `OLeanLevel.exported`**, and read with `setExporting true`, so that
  both sides are the public view that a downstream `module` sees. `loadExts := false`;
  reducibility and projections are read from the imported entries without it. Matchers are not
  (`Match.Extension`'s state), which could matter for a statement with a `match` in it.
* **Internal names are skipped, as the dumper skips them** (`Name.isInternalDetail`, and
  private names): `_proof_n`, `eq_n`, `_unary`, `match_n`. They were 827 of the 1,875 base
  constants in #46072's 9 modules. A theorem's value is not compared, and a definition's is.
* **`leantar` now comes with the toolchain**, at `$(lean --print-prefix)/bin/leantar`. The one
  in `~/.cache/mathlib` (0.1.17) cannot read the archives (`LTR3`).
* **One archive by name:** master's are at `https://cache.mathlib.org/mathlib4-master/f/HASH.ltar`
  (`Cache/Infra.lean`, `Container.master`), and a module's `HASH` is in `cache lookup`'s output.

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
* **Cost on the laptop:** the import 17.6 s (laptop imports have been slow before, 39 s in
  `FINDINGS.md`; hosted runners took 0.9–1.7 s), the 9 modules 0.37 s, peak RSS 2.9 GB.
* **P3:** the 9 archives downloaded by name into an empty cache directory, 1.1 MB in 1.1 s, and
  unpacked in 0.14 s, the same bytes as `cache get`'s.
