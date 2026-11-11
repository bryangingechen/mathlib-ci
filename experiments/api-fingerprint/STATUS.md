# API fingerprints: status

Where the work stands, what is next, and the local environment. Keep it short: when an item is
done, give it a line in *Log* and put its detail where it belongs. The plan is in
`CI_INTEGRATION.md`, how the prototype works in `DESIGN.md`, the evidence in `FINDINGS.md`,
how to work on it in `DEVELOPING.md`, and each case study's story in its write-up,
`data/case-studies/PR/README.md`.

## Where it stands (2026-11-11)

* **Rollout step 1** merged in mathlib-ci as `42b31a4` (#98). Its mathlib4 half, #45710, is on
  the bors queue: it moves the `get-mathlib-ci` pin to `42b31a4` and switches both workflows
  to the dump directory.
* **Step 2** is planned as two PRs, the dumper first (`CI_INTEGRATION.md`, *Step 2*).
  Definition bodies changed, and the first deprecation check where `te` differs, wait for
  step 4; the user chose that "to keep the reviewing surface smaller". **Next: the noise
  #44011 showed, first below; then tier 1.**
* **The prototype** is on `prototype/api-fingerprint`, local, with no upstream: 14 fixtures,
  11 case-study recordings of 6 PRs, 292 tests. `demo/demo.html` is current; the published
  copy, <https://claude.ai/artifact/CLUfszpbfj4DXUTxaHkwAi>, predates most comparator changes.
* **`add_deprecations.sh`:** fixes for the bugs #45735 showed are on a local mathlib4 branch,
  not pushed (tier 3).

## To do, in order

Agreed with the user on 2026-11-11, and rewritten the same day for step 2's plan. **Proposed**
marks an answer shown and not objected to, which is not the same as decided: confirm it
before making it. Commit each item when it is done, with this file updated in the same commit
(`DEVELOPING.md`, *Committing*).

**Next: the noise #44011 showed** (agreed 2026-11-11). Its report has five items that are not
changes, and two fixes clear all five, measured on its dumps
(`data/case-studies/44011/README.md`, *What it says about the tool*). The comparator first, as
a commit of its own:

* **The comparator:** a reserved name (`rs` on both sides) whose `m` differs goes to the
  auxiliary declarations realised on demand, as "realised in `…` (was `…`)", not to *moved to
  another module*. That clears #44011's `Fork.ext.congr_simp`, and "moves" from its shape. No
  dump changes. `Test44011` and the write-up change with it.
* **The dumper:** erase proofs before hashing `t`, `te` and `v`. An application headed by a
  theorem, or a `fun` whose body is one, hashes as one constant, as
  `data/case-studies/44011/bodyProbe.lean` does. On #44011 no body differs then, of 672 (7
  raw), and no type, of 2,873 (1 raw, `functorP_map`; measured with a copy of `bodyProbe.lean`
  hashing types instead). It is sound, since terms that differ only in proofs are
  definitionally equal, and it makes `t` agree with `s`, which prints proofs as `⋯`. It costs a
  `find?` for each constant at the head of an application. Then dump every recording again (25
  to 42 minutes on 2026-11-10; the v4.35 ones with the patched copy, `DEVELOPING.md`,
  *Gotchas*), check that only `t`, `te` and `v` moved, run `regenFixtures.sh`, and bring the
  write-ups, tests and `FINDINGS.md` up to date wherever a count moves. Add it to `DESIGN.md`,
  *Hashing*, under what the hasher erases. #44011 should then read "additions + attribute
  changes". It goes into `dumpReasonableDecls.lean` with the dumper (tier 1), so no field needs
  a version bump for it.

**1. Before step 2's dumper PR.** The reasons are in `CI_INTEGRATION.md`, *Step 2*.

* **Proposed:** remove the prologue of about 46 s in `collect`, probably
  `env.constants.toList`, leaving the dump byte-identical.
* **Proposed:** a 32-bit `te`. If it is the 64-bit hash truncated, the recordings can be
  converted without dumping them again.
* **Proposed:** an extension that reads as empty drops the fields it feeds from the header,
  rather than failing the dump; with it, this repository's smoke check, in the PR or just
  after.
* **The dumper:** `apiFingerprint.lean`'s `--entries` path into `dumpReasonableDecls.lean` on a
  mathlib-ci branch, each field in the header with a version, `apiDump.py` reading them, and
  the test dump recorded again (`DEVELOPING.md`, *The shipped scripts*).
* **`defeq` in `a`, from #44011** (`data/case-studies/44011/README.md`, *What it says about the
  tool*), so that the report can say which `simp` lemmas `dsimp` now uses, or no longer uses,
  which is what a PR removing `useBackward` changes. Cheapest before the PR, since `a` ships in
  it. **Not decided.** Proposed: yes, with a lost one flagged on a `simp` lemma.
* **Measure** on all of `Mathlib`, on the laptop and then on a hosted runner; decide `l` and
  `src` from it. Before the PR merges in mathlib-ci.
* **Open the PR.** mathlib4's half is the pin move alone.

**2. Before step 2's comparator PR.**

* **The hold-backs** in `compareApi.py`, with the proposed parts as `CI_INTEGRATION.md`
  marks them. `comparable_fields` (`apiDump.py`) decides which classes a pair of dumps
  supports. The step-2 counts in `FINDINGS.md` and the write-ups change with it.
* **Comparator changes from #45735**, each small (`data/case-studies/45735/README.md`, *What
  it says about the tool*):
  * word a rename whose alias went to a neighbour as a rename, in the loop that pairs a
    rename with a misnamed new alias;
  * link the warning box's names when the section falls back to module links (about 4 KB);
  * flag a deprecation dated before its target existed. Always wrong, but needs the PR's
    creation date, which `caseStudy.sh` would add to `meta.json` and `decls-diff.yml` would
    pass. **Not decided.** Proposed: yes;
  * a deprecation that gains `protected`. **Not decided.** Proposed: leave it a note, since
    noted items now lead their class in the comment, and one of the two recorded is
    deliberate.
* **Run it on dumps of all of `Mathlib`**, from live PRs' artifacts once the dumper has
  landed: its time and memory on 352k rows a side, and what unchanged downstream modules add.
* **Headers for the fixtures.** `read_api` requires a header line, and the fixtures have none.
  Give each moved fixture a header listing exactly the fields it has, which is also how a
  stripped fixture tests degraded output; or synthesize the header in a test helper.
* **The label's name**, and whether to show the demo to contributors first: maintainers'
  calls.

**3. Waiting on someone else.**

* #45710, on the bors queue. Once it merges, master's artifacts have `api.jsonl`, and step 5
  waits until no open PR's merge base predates it.
* `add_deprecations.sh`: branch `fix-add-deprecations` in `../mathlib4`, local, was cut before
  #45772 and #45774 merged. Rebase it and see what is left: runs of renames on consecutive
  lines, `protected`, and names made by `to_additive` and `to_dual`, which #45865 hit again (4
  of its 7 items at `dd66210`). Everything about it is in
  `../mathlib4/HANDOFF-add-deprecations.md`; update that too.

**4. Small, any time.** #45865's head moved from `97d82f1` to `63b3dea` on 2026-11-11, not
looked at. Run `caseStudy.sh 45865 WORKTREE OUTDIR` again and record over `45865`; if the
alias is fixed, `Test45865.test_the_one_item` changes.

**5. When a PR calls for it.** Each needs the dumper changed, or every recording dumped again,
and no recorded PR is waiting on one. Once the dumper PR has landed, each dumper change is also
a mathlib-ci PR and a version bump of its field.

* `@[to_fun]` copies tied to their source (#45735);
* `simp` priority and phase, `@[simp ←]`, `ext` priority recorded (`DESIGN.md`,
  *Attributes*); with it, whether a lost attribute is flagged (#45865 at `e9b576f`);
* generated copies folded in the docstring and proof classes too;
* T4 statement diffs printing universe names as they are (#45083);
* universes (`data/case-studies/40964/README.md`, *What it says about the tool*): which way a
  change goes, **which the user asked about and has not decided**; a `ve` for definition
  bodies; pairing a T4u with a new name.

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
  now uses, none it stopped using, and no body changed but in its proofs. Not posted.

## Environment

* **Toolchains** in `~/.elan`: v4.28.0, v4.29.0, v4.33.0-rc2, v4.34.0-rc2, v4.34.1,
  v4.35.0-rc3, v4.35.0-rc4, v4.36.0-rc1, v4.36.0-rc2.
* **Worktrees.** Remove a mathlib4 one with `git -C ../mathlib4 worktree remove --force PATH`.
  * `.worktrees/api-probe`, at this repository's root (`/.worktrees/` is in
    `.git/info/exclude`), is a **mathlib4** worktree: detached at #44011's `0552d38`, with that
    side's oleans for the 18 modules the PR touches and 22 downstream of them, and other
    commits' for the rest.
    `runPR.sh` and `caseStudy.sh` run `cache get` before each dump; before a dump by hand, do
    the same (`DEVELOPING.md`, *Gotchas*).
  * `.worktrees/api-jsonl`: this repository's `api-fingerprint/api-jsonl` at `c5bdb69`, #98's
    branch, now merged. It can go.
  * `.worktrees/related-dependency-prs`: not this work's.
  * `../mathlib4/.worktrees/ci-api-jsonl`: `ci/api-jsonl`, #45710's branch. It can go once
    #45710 merges.
  * `../mathlib4/.worktrees/fix-add-deprecations`: `fix-add-deprecations`, source only.
  * `../mathlib4/ci-tools`: detached at this repository's `b286c7e`, for editing the Lean files
    (`DEVELOPING.md`).
* **`semantic_hash`** is checked out at `../semantic_hash`. `semhash` builds live in
  `~/.cache/mathlib-api-fingerprint/`, one per toolchain and hasher version: v4.35.0-rc4,
  v4.36.0-rc1 and v4.36.0-rc2. Rebuild with `semhash/build.sh TOOLCHAIN DEST`.
* **Disk:** 21 GB free on 2026-11-11, with `~/.cache/mathlib` at 1.2 GB. It has swung between
  4 and 31 GB with things outside this work, so check before a batch of runs.
