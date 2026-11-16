# API fingerprints: status

Where the work stands, what is next, and the local environment. Keep it short: when an item is
done, give it a line in *Log* and put its detail where it belongs. The plan is in
`CI_INTEGRATION.md`, how the prototype works in `DESIGN.md`, the evidence in `FINDINGS.md`,
how to work on it in `DEVELOPING.md`, and each case study's story in its write-up,
`data/case-studies/PR/README.md`.

## Where it stands (2026-11-15)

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
  `099bcb0`); the prototype's dumper and comparator match it.
  Those fixes are on 2b's branch too (2026-11-15), and the hasher is profiled: it is slow
  because it is interpreted. The hasher is built as an executable the dumper joins
  (`13bb27e`, local): 14 to 23 s over 2a on hosted runners, byte for byte 2b's dump.
  **Decided** 2026-11-15: 2b ships that way, with the hasher a separate compiled executable
  and with `v`; `api-fingerprint/hasher` is rewritten so, one commit on #99's tip (`e7b471d`,
  pushed). Its PR waits for #99 to merge.
  **The comparator's 2a half** is on `api-fingerprint/comparator` (`b162a53`, local, not
  pushed), stacked on #99's tip: on every recording it classifies as the prototype does at
  2a, and on hosted runners it takes 4 to 5 s and 546 MB on two dumps of all of `Mathlib`.
  **Next:** the user's read of it before a PR, and a change of kind listed (item 2).
* **The prototype** is on `prototype/api-fingerprint`, local, with no upstream: 14 fixtures,
  11 case-study recordings of 6 PRs, 324 tests. `demo/demo.html` is current; the published
  copy, <https://claude.ai/artifact/CLUfszpbfj4DXUTxaHkwAi>, predates most comparator changes.
* **`add_deprecations.sh`:** fixes for the bugs #45735 showed are on a local mathlib4 branch,
  not pushed (tier 3).

## Answered by the user on 2026-11-15, and what is still open

The detail is under the items below.

* **2b** (item 1b): `v` ships in it; its branch is rewritten so that the hasher is only ever
  the executable; `build_template.yml` runs the hasher and then the dumper; its PR opens
  after #99 merges.
* **The comparator** (item 2): a deprecated alias renamed is paired by target alone at 2a;
  the PR is to be as small as is reasonable, unless that makes later additions harder, so it
  leaves out what step 2 cannot run and is split at `t`; "removed or renamed", the
  `protected` warning writing the whole line, and a deprecation that gains `protected` left
  a note, as proposed. Descriptions should be easy to understand; a link to a document with
  fuller explanations is a last resort.
* **A dry-run branch may be pushed** to time the comparator on hosted runners, named
  `ci-dev/…`.
* **#99's review:** the user is in contact with the reviewer by Zulip DM. Nothing to do here.

* **A deprecation dated before its target existed** is left out of the comparator PR
  (item 5): it only means the alias is cleaned up early, and it needs the PR's creation date.
* **2b keeps a T4 whose old statement a new name states exactly**, and flags it (item 2).
* **mathlib-ci's `hasher-profile` and `hasher-exe-timing`** are deleted there (2026-11-15):
  `FINDINGS.md` names their runs. Both are still local, for their workflow files.

## To do, in order

Agreed with the user on 2026-11-11, and rewritten the same day for step 2's plan and again
for its split. **Proposed**
marks an answer shown and not objected to, which is not the same as decided: confirm it
before making it. Commit each item when it is done, with this file updated in the same commit
(`DEVELOPING.md`, *Committing*).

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

**1b. Before step 2b's dumper PR.**

* **2b's dumper is on `api-fingerprint/hasher`**, in `.worktrees/api-hasher`: one commit,
  `e7b471d`, on #99's `099bcb0`, rewritten and pushed 2026-11-15. It has `t`, `te`, `nu`,
  `uo` and `v`, with the hasher only ever the executable (below, *Built*). 120 tests.
  **Decided** 2026-11-15: `v` ships in 2b; the branch is rewritten so; mathlib4's
  `build_template.yml` runs the hasher and then the dumper, one after the other, and at once
  only if the slack shrinks; the PR opens after #99 merges. Its tree is `13bb27e`'s, still
  local as `api-fingerprint/hasher-exe`, which can go. The branch before the 2a/2b split is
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
  The profile is `api-fingerprint/hasher-profile` (`c4a875a`), local; deleted from
  mathlib-ci on 2026-11-15.
* **Built** 2026-11-15, the first way below (`FINDINGS.md`, *The hasher as an executable*):
  `api-fingerprint/hasher-exe` at `13bb27e`, local, stacked on `api-fingerprint/hasher`, in
  `.worktrees/api-hasher`. `scripts/pr_summary/apiHasher` is the package, built with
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
  * `api-fingerprint/hasher-exe-timing` (`4167c4f`), for the measurement, is local; deleted
    from mathlib-ci on 2026-11-15. Its workflow is a model for the comparator's timing run.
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
* **2a's half is written** (2026-11-15): `api-fingerprint/comparator` at `b162a53`, in
  `.worktrees/api-comparator`, one commit on #99's `099bcb0`, local and not pushed.
  `scripts/pr_summary/compareApi.py`, 820 lines against the prototype's 1,780, and 100 tests
  of it in `tests/decls_diff/test_compare_api.py`, on rows written in the tests; no recording
  is moved. It reads with `apiDump.read_api`, compares on `comparable_fields`, and prints the
  classes as JSON. `shippedCheck.py` runs it and the prototype at 2a's fields on every
  recording: the same 2,602 items in the same classes, word for word. Run it after a change
  to either. What it has that the prototype does not, **each for the user to confirm**:
  * a removal is flagged only when `dep` and `rs` are both compared, and a deleted module
    only when `dm` is; otherwise each is listed, under "removed or renamed" and "modules
    deleted". The prototype flags them whatever is compared, so a merge base from before
    2a's dumper would have every removed deprecated name flagged. #99's dumper drops `rs`,
    `a`, `x` or `g` from the header when its extension reads as empty, and says the
    comparator skips them;
  * values are checked, since the dump is the PR's own build's: one of the wrong type is an
    `ApiDumpError` that quotes nothing. A field written out with its empty value reads as
    left out;
  * `undedup` is its own shape component, "de-duplication undone"; the prototype's is
    "statement changes", which 2a has no other class of;
  * no headline, text report or Markdown: those go with the renderer. The prototype's
    headlines say "no statement changed" and "nothing else changed", which 2a cannot say;
    **to fix in the renderer's PR**;
  * `Item` has no `tier`, `detail` or `old_stmt_at`, and there are no `COUNT_WORDS`: 2b's
    half and the renderer add them.
* **`a` compared across versions is moved** to the PR that first bumps `a` (proposed to the
  user 2026-11-15, who asked what it meant and did not object): with one version there is
  nothing for the table to do.
* **What the comment says** should be easy to understand without a guide (the user,
  2026-11-15); a link to a document with fuller explanations is a last resort.
* **`a` compared across versions** (moved, above), so that a version bump of `a` does not leave attributes
  uncompared on PRs based before it (`CI_INTEGRATION.md`, *Before the comparator PR*).
  **Decided** 2026-11-12: a table of each version's tags, both sides compared on the older's.
* **Comparator changes from #45735**, each small (`data/case-studies/45735/README.md`, *What
  it says about the tool*):
  * word a rename whose alias went to a neighbour as a rename, in the loop that pairs a
    rename with a misnamed new alias;
  * link the warning box's names when the section falls back to module links (about 4 KB).
    **Next, started and dropped at a handoff:** `render_markdown` re-renders with
    `Sources(per_decl=False)` past `LINKED_SECTION_LIMIT`; the warning box
    (`renderDelta.py`, `> ` lines from `line(..., show_warn=True)`) could keep a per-declaration
    `Sources`. #45735 at `9b01678` is the recording that shows it;
  * from #45865 at `63b3dea` (`data/case-studies/45865/README.md`, *What it says about the
    tool*): the `protected` warning writing the whole line, `write `protected alias subtype_val :=
    LipschitzWith.subtypeVal``, as the reviewer's suggestion did and as #45536's
    protected-target warning does. Decided and made 2026-11-15, for a plain alias;
  * flag a deprecation dated before its target existed. Always wrong, but needs the PR's
    creation date, which `caseStudy.sh` would add to `meta.json` and `decls-diff.yml` would
    pass. **Decided** 2026-11-15: not in the comparator PR; it is under item 5;
  * a deprecation that gains `protected`. **Decided** 2026-11-15: it stays a note, since
    noted items now lead their class in the comment, and one of the two recorded is
    deliberate.
* **Run it on dumps of all of `Mathlib`**, from live PRs' artifacts once the dumper has
  landed: what unchanged downstream modules add, and its time and memory on 363k rows a
  side, **measured on hosted runners, not the laptop** (the user, 2026-11-15), from a
  workflow on a dry-run branch as the dumper's were, named `ci-dev/…` (the user,
  2026-11-15: that is the convention for testing). **Started** 2026-11-15: mathlib-ci's
  `ci-dev/api-comparator-timing`, pushed, the comparator's branch and a workflow that dumps
  mathlib4 master and the commits 10 and 150 before it with #99's dumper, then times
  `compareApi.py` on each pair (run 43787082041). Not for merging; delete it when the
  comparator's PR is open. **Measured** 2026-11-16 (`FINDINGS.md`, *The comparator on all
  of `Mathlib`*): 4.1–4.9 s and 546 MB whatever the delta, against `declsDiff.py`'s 2.1–2.5 s
  and 493 MB; over 150 commits of master, 27 items flagged. **From it, to do:** a structure
  made an abbreviation had 11 of its generated sub-declarations flagged one by one; list the
  change of kind and fold them under it, in the prototype and in the shipped half. It reads a shipped dump now (`Row`,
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
* `add_deprecations.sh`: branch `fix-add-deprecations` in `../mathlib4`, local, was cut before
  #45772 and #45774 merged. Rebase it and see what is left: runs of renames on consecutive
  lines, `protected`, and names made by `to_additive` and `to_dual`, which #45865 hit again (4
  of its 7 items at `dd66210`). Everything about it is in
  `../mathlib4/HANDOFF-add-deprecations.md`; update that too.

**4. Small, any time.**

* **`semantic_hash`'s `max`.** Its hashes move when universe parameters are renamed, because
  Lean orders a `max`'s arguments by name (#45302). **Proposed:** a PR there rather than the
  report `CI_INTEGRATION.md`'s step 4 lists. Its `HashOptions` taking this repository's
  choices as options was discussed, not decided (*Step 4*).

**5. When a PR calls for it.** Each needs the dumper changed, or every recording dumped again,
and no recorded PR is waiting on one. Once the dumper PR has landed, each dumper change is also
a mathlib-ci PR and a version bump of its field.

* `@[to_fun]` copies tied to their source (#45735);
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

## Environment

* **Toolchains** in `~/.elan`: v4.28.0, v4.29.0, v4.33.0-rc2, v4.34.0-rc2, v4.34.1,
  v4.35.0-rc3, v4.35.0-rc4, v4.36.0-rc1, v4.36.0-rc2.
* **Worktrees.** Remove a mathlib4 one with `git -C ../mathlib4 worktree remove --force PATH`.
  * `.worktrees/api-probe`, at this repository's root (`/.worktrees/` is in
    `.git/info/exclude`), is a **mathlib4** worktree, left by `redump.sh` and the v4.35 checks
    of 2026-11-12 at `8438360df5a` (#44239's base, v4.35.0-rc3), with 8.5 GB of oleans from
    many commits. Check `git log -1` before using it.
    `runPR.sh` and `caseStudy.sh` run `cache get` before each dump; before a dump by hand, do
    the same (`DEVELOPING.md`, *Gotchas*).
  * `.worktrees/api-jsonl`: this repository's `api-fingerprint/api-jsonl` at `c5bdb69`, #98's
    branch, now merged. It can go.
  * `.worktrees/api-dumper`: this repository's `api-fingerprint/dumper`, step 2a's dumper PR,
    from master at `42b31a4`.
  * `.worktrees/api-comparator`: the comparator's 2a half, on `ci-dev/api-comparator-timing`;
    switch it to `api-fingerprint/comparator` to work on the comparator.
  * `.worktrees/api-hasher`: 2b, on `api-fingerprint/hasher`. `.worktrees/api-probe` is at
    `724f52a7e07` with all of `Mathlib`'s oleans (2026-11-15).
  * `.worktrees/related-dependency-prs`: not this work's.
  * `../mathlib4/.worktrees/ci-api-jsonl`: `ci/api-jsonl`, #45710's branch. #45710 has merged,
    so it can go.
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
  v4.36.0-rc1 and v4.36.0-rc2. Rebuild with `semhash/build.sh TOOLCHAIN DEST`.
* **Disk:** 17 GB free on 2026-11-12, with `.worktrees/api-probe` at 8.5 GB and
  `~/.cache/mathlib` at 3.5 GB. It has swung between
  4 and 31 GB with things outside this work, so check before a batch of runs.
