# API fingerprints in CI: the plan

**Status, 2026-11-11:** step 1 of the *Rollout* has shipped, step 2 is planned in two halves,
2a and 2b, and steps 3–5 are proposed. Where the work stands is in `STATUS.md`, how the
prototype works in `DESIGN.md`, and the evidence in `FINDINGS.md`.

**2026-11-19:** `ARCHITECTURE.md` proposes the architecture that steps 2 to 5 are to be rebuilt
on. Once agreed, it replaces *What ships* and step 2's *The PRs, in order* below. The
pipeline, *Cost*, *Decisions* and step 1 still hold.

## In short

* **It plugs into the existing pipeline.** It needs no new job, no second build and no new
  artifact plumbing. The dump job writes more fields; the comparison workflow computes more
  from them.
* **Only `--pp` needs the full import.** Every other field, attributes and translation
  provenance included, comes from the same `loadExts := false` import the dump uses today
  (`DESIGN.md`, *Two ways to import*).
* **It ships as a comment first, not a gate.** It runs behind a label and always exits 0.
  Which shapes are trustworthy enough to gate on is decided after it has run over live traffic
  for a few weeks.
* **Lean dumps, Python compares**, as with `dumpReasonableDecls.lean` and `declsDiff.py` today
  (*Decisions*). The shell scripts stay here as tools for recording fixtures.
* **Most of this directory does not ship.** The `--entries` half of one Lean file merges into
  an existing one and two Python files move. The rest is experiment tooling, data and
  write-ups.

## The pipeline it plugs into

Two mathlib4 jobs, both already running on every PR:

1. **The dump job**: `post_steps` ("Post-Build Step") in `.github/workflows/build_template.yml`,
   not the build job. It runs after
   `build` and `upload_cache`, on a GitHub-hosted `ubuntu-latest` runner with
   `timeout-minutes: 30` and `contents: read`. It checks out the PR and fetches the oleans the
   build just uploaded (`lake exe cache get`). Then it starts the step *dump declarations and
   transitive-import counts* in the background (`background: true`, since the dump is
   single-threaded) while the job's other checks run:

   ```bash
   lake env lean --run "${CI_SCRIPTS_DIR}/pr_summary/dumpReasonableDecls.lean" \
     --out-dir "$RUNNER_TEMP/import-graph" Mathlib
   ```

   A later step waits for it, checks that everything in the directory is a regular file and
   that none of the expected outputs is missing, and uploads the directory as the
   `import-graph` artifact. The artifact is kept 90 days for master pushes and 7 days
   otherwise. (This is #45710's version; before it, the dump wrote `decls.txt` and
   `imports.json`, and each step named every file.)
2. **The comparison workflow**: `.github/workflows/decls-diff.yml`, triggered by `workflow_run`
   when either CI workflow (`continuous integration`, or its fork variant) completes. It runs
   on `ubuntu-latest` with no Lean toolchain. It downloads the PR's `import-graph` artifact and
   the merge base's from an earlier master run, and passes both to
   `.github/actions/decls-diff` as directories. The action calls `declsDiff.py`, and the
   workflow patches the PR-summary comment with `updateDeclsDiffSection.py`.

The second fires once, when the whole CI workflow has finished. So the Lean-aware section
arrives when CI does, however long the dump takes. A slower dump delays it only if it makes
`post_steps` the slowest path through the workflow. The fast first stage is the regex diff
that `PR_summary.yml` posts straight away.

## What ships

```
scripts/pr_summary/
  dumpReasonableDecls.lean    apiFingerprint.lean's --entries path merged in
  apiDump.py                  the reader (step 1)
  compareApi.py               moved from here
  renderDelta.py              moved from here
  declsDiff.py                kept while the new section runs behind a label
  updateDeclsDiffSection.py   unchanged
tests/api_fingerprint/
  fixtures/                   moved from data/fixtures/
```

* **`apiFingerprint.lean --entries` merges into `dumpReasonableDecls.lean`**, which already
  walks every constant once with `loadExts := false`. The fingerprint becomes more fields in
  `api.jsonl`. This adds imports the dump lacks today: `Mathlib.Tactic.ToDual` and
  `ToAdditive` (translation maps) and `Batteries.Tactic.Alias` (`al`). They must be the
  dumper's own imports, since imported modules' `initialize` blocks do not run without
  `loadExts`.
* **`--pp`, if it ships at all, becomes a separate script.** It needs `loadExts := true`, so it
  would be a second import, and it would write a side file the comparator joins by name
  (*Cost*).
* **`compareApi.py` and `renderDelta.py` go beside `declsDiff.py`**, called from
  `.github/actions/decls-diff`, with `renderDelta.py` in place of
  `declsDiff.render_override`. `.github/workflows/test_api_fingerprint.yml`'s path filters
  follow them.
* **`entriesCheck/` becomes this repository's smoke check** (*A compile check in this
  repository*).
* **Everything else stays here** as tools for recording fixtures or as the record of the
  experiment (`README.md`, *Files*).

Two behaviours change on the way:

* **The exit status.** `compareApi.py` exits non-zero unless the delta is a pure
  de-duplication, or matches `--expect`. That was phase 1's contract. As a comment, the step
  should always exit 0 and report the shape.
* **T3 and T3r stay textual.** That is fine for a comment, not beyond (`DESIGN.md`,
  *Statement tiers*).

## Rollout

Each step is a mathlib-ci PR, plus a mathlib4 PR that moves the pinned commit in
`get-mathlib-ci`. Step 2 is two halves and four mathlib-ci PRs, of which only the wiring
needs more in mathlib4 than the pin move. Every step after the first ships something a
reviewer can see. Each lands the comparator classes its fields support, rather than leaving
the comparator for the end.

### Step 1: JSONL in place of `decls.txt`, with no visible change

Merged in mathlib-ci on 2026-11-11 as `42b31a4` (#98), and in mathlib4 the same day as
`7b1df80a1fe` (#45710), which moves the pin and switches both workflows to the directory.
`dumpReasonableDecls.lean` writes
`api.jsonl`: a row per declaration with the names `decls.txt` had (`n`), their kind (`k`)
and module (`m`), and a row per module (`mod`). `declsDiff.py` takes each side's names from
it.

The base side comes from master's artifact, which can be up to 90 days old. For that long,
some merge bases have only `decls.txt`. So names come from whichever file a side has, and only
two `api.jsonl` files are compared on more than names.

Decided here, because later steps depend on it:

* **A header line, with a line-format `schema` and a version per field.** A field is compared
  only when both headers list it at the same version. So a field added later, or changed (for
  example a new hash function), needs no switch-over in both repositories at once. A row may
  leave out a field its header lists, meaning that field's empty value.
* **The prototype's key names**, so the 14 fixtures and their tests carry over. Stripping
  fields from the fixtures then tests each step's degraded output.
* **One output directory (`--out-dir`)**, uploaded and checked as a whole, with the
  `decls-diff` action taking that directory instead of file paths. Then a new file needs no
  mathlib4 YAML edit. The action keeps its file inputs, because mathlib4 bumps the mathlib-ci
  pin by itself.
* **No `decls.txt` beside the JSONL.** One sorted array feeds both, so checking one against
  the other on every PR would test only JSON escaping. They were checked once instead
  (`FINDINGS.md`, *Step 1*). The price is that an unreadable `api.jsonl` has no fallback and
  fails the comparison, as a missing or empty `decls.txt` does today. So a `schema` bump must
  keep reading the old schema for 90 days; a field-version bump needs nothing.

### Step 2: the cheap tier, every field but `s`, in two halves

The `--entries` fields go into `dumpReasonableDecls.lean`, with `renderDelta.py` behind a
label and always exiting 0. **In two halves, split at the structural hashes** (decided
2026-11-11):

* **2a:** `d`, `a`, `p`, `mt`, `x`, `g`, `dep`, `al`, `rs` and `l`, and the module fields `dm`,
  `md`, `imp` and `src`. Each is a read of an environment extension or a hash of a string.
  `mt`, which declarations are `meta`, was added 2026-11-17, in place of the separate dump of
  mathlib-ci #83 (`STATUS.md`, item 1).
* **2b:** `t`, `te`, `nu`, `uo` and `v`, from the structural hasher and its prologue
  (`canonicalArgOrders`): the subtlest Lean, and nearly all of the cost.
* **The hasher is a compiled executable of its own** (decided 2026-11-15):
  `scripts/pr_summary/apiHasher`, a Lake package with no dependencies, whose output the
  dumper joins with `--hashes FILE`. Interpreted under `lean --run`, as the dumper is, it
  took 3 to 5 minutes on a hosted runner; compiled, 15 to 20 s (`FINDINGS.md`, *The hasher
  as an executable*). So mathlib4's half of 2b is more than the pin: `build_template.yml`
  builds and runs the hasher, then the dumper. One after the other, as measured; at once
  only if `post_steps`'s slack shrinks.
* **`v` ships in 2b** (decided 2026-11-15), though the only class that reads it, definition
  bodies changed, is held back until step 4 (below). Compiled it costs seconds, and merge
  bases then carry it when step 4 starts comparing bodies. It is 1.0 MB gzipped.

Three reasons. The hasher is reviewed on its own. 2a's fields fit in `post_steps`'s slack,
and the hasher does not, measured on hosted runners (`FINDINGS.md`, *Where the dump's time
lands in CI*), so 2b's
cost becomes a decision of its own, with time to make the hasher faster. And on every fixture
and case study, 2a flags nothing that the comparison with every field does not, and 51 of the
53 items that 2b flags and every field confirms (`FINDINGS.md`, *Step 2 without the
structural hashes*; `stepSplit.py`).

The comparator is written once, for both halves: a class runs only when both sides' headers
list the fields it reads (`apiDump.comparable_fields`), so 2b's classes start when master's
dump has 2b's fields and a PR's merge base does too. Classes at 2a:

* removals with and without deprecation. A removed instance is listed, not flagged, since
  without `t` it cannot be told from a renamed one (decided 2026-11-11), and the
  heading says "removed or renamed", since 25 of the 27 in the recordings were renames
  (decided 2026-11-15);
* the deprecation checks but the first, and deprecated modules. A deprecated
  alias renamed is paired by deprecation target alone, which needs no `t` and recovers all 4
  recorded (decided 2026-11-15); with `t`, the statements are compared as well;
* attribute changes, docstring changes and `protected`;
* generated declarations, and auxiliary declarations among the noise;
* additions and moves.

Added at 2b:

* renames paired by type hash, with the classes that need the pairing: renamed without an
  alias, an alias made under another name, instances renamed, auto-named instances renamed
  (noise). A removed instance is flagged again;
* universe parameters reordered, from `uo`, which reads only the type, and so needs nothing
  beyond the `--entries` import (`DESIGN.md`, *Hashing*). It needs `t` all the same: canonical
  positions correspond only where the types agree;
* statements changed only in their universes (T4u), from `te` and `nu`, likewise: a
  de-generalisation is listed from 2b;
* the first deprecation check, where it does not wait for step 4 (below);
* the noise folding.

Hold back "statement changed under the same name". Without `s`, instance-path differences
(T2) read as changes. A statement whose `te` is the same is not one of them: it is listed as
T4u at step 2b.

Two fields say where things are rather than what they are, for links from the comment into
the PR's diff (`DESIGN.md`, *Links to the source*): `l`, the line of each declaration, and
`src`, a hash of each module's source file. They ship at 2a (decided 2026-11-11). `decls-diff.yml` then passes
`--pr` (from `pr_number.txt`), `--sha` and `--base-sha` to the comparison, which already knows
both commits. `l` adds about 9 bytes to each of the 352k rows, about 3 MB before compression,
and `src` reads every source file once: on all of `Mathlib`, `l` 1.1 MB gzipped and no time
of its own, `src` about 5 s and 0.1 MB (`FINDINGS.md`, *The step-2 dumper on `Mathlib`*).

`te` and `nu`, for T4u, cost more. On the 6,109 declaration rows of the fixtures they added
34 bytes a row, 13 gzipped: +38% on a dump without `s`, +23% with it. At 352k rows that is
about 4.5 MB gzipped, not measured. `te` is only ever compared for equality between one
declaration's two sides, so since 2026-11-11 it is 32 bits, the low half of the 64-bit hash, at
a one-in-four-billion chance of a real change read as one of universes alone. On the fixtures'
6,224 rows that saved 9.7 bytes a row, 5.2 gzipped. `uo` is smaller: on 863 of the recordings'
17,282 distinct rows (5%), 46 bytes each, about 0.8 MB raw on all of `Mathlib` at that rate,
more where `universe v u` is the rule, as in category theory.

**Definition bodies that mention a renamed constant: held back until step 4** (decided
2026-11-11; below). `v` includes the names a body mentions, so renaming a constant changes `v` for every definition
that uses it, unless only a proof in it does, since proofs are erased. Only step 4's `pi`
excuses that. Until then those definitions read as "definition bodies changed". That class
belongs to the statement-changes component, so the shape is wrong too. One fixture shows it
when re-run with step 2's fields (`demo/buildDemo.py`, `at_step`): in #45301, renaming
`SemigroupPEmpty` and `AddSemigroupPEmpty` to `inst…` changes four `instInhabited`
definitions, which adds `statement changes` to the shape. `semhash` agrees that each body is
unchanged apart from the names it mentions. #44826 did the same to `ZMod.unitOfIsCoprime`
until proofs were erased: the renamed lemma was only in a proof.

The type hash `t` has the same problem, and the first deprecation check depends on it. In the
case study of #45536, a rename of `nnnorm` across 174 modules (`data/case-studies/45536/`),
564 of the 570 deprecated aliases fail "the old name still states what it did" with step 2's
fields. That puts 565 items in the warning box of a PR where review has fixed everything and
step 4 flags nothing. At `72bf0a4`, with 9 real items, it was also 565, and the 9 were lost
among them.

There were two options: hold both back until step 4, or record the constants each type and
body mentions, so that the comparator can excuse references to names the PR renamed. The
second was measured (`FINDINGS.md`, *Constants a statement mentions*): about 4.5 MB gzipped
for the types alone, against 2.7 MB for all of step 1's `api.jsonl`, and step 4's `semhash`
would supersede it. **The user chose the first on 2026-11-11, to keep the PRs smaller to
review.** At step 2b, then:

* "definition bodies changed" is not reported;
* **proposed:** the first deprecation check still passes T1 and flags T4u, since neither can
  come from a renamed name (`te` hashes names too), and says nothing only when `te` differs as
  well. Modelled so, it also silences #38489's shuffle, which another name stating the old
  statement exactly makes evidence rather than noise. **Decided** 2026-11-15: such a
  T4 is kept and flagged, at 2b too. On the 25 recordings it is the only held-back statement
  whose old `t` a new name has, of about 2,750;
* **proposed:** the comment says which checks wait for step 2b or step 4.

**The PRs, in order** (decided 2026-11-11, from the two of the first plan):

1. **2a's dumper** (mathlib-ci #99, opened 2026-11-12): 2a's fields in `dumpReasonableDecls.lean`, each in the header
   with a version, and `apiDump.py` reading them. Nothing compares them yet, so nothing
   visible changes. mathlib4 needs only the pin moved, since `--out-dir` already uploads
   whatever the dumper writes, and `update_dependencies.yml` moves it every week anyway.
2. **The comparator** (mathlib-ci): `compareApi.py` beside `declsDiff.py`, with its classes
   gated by the headers' fields, and the fixtures in `tests/` with headers. Not yet called.
   As small as is reasonable (decided 2026-11-15): without what step 2 cannot run, the
   pretty-printed-type ladder and `semhash`'s classes, and split at `t` as the dumper is,
   2a's half first.
3. **The renderer and the wiring**: `renderDelta.py`, and the action running both when asked
   and exiting 0. In mathlib4, `decls-diff.yml` checks the label and passes `--pr`, `--sha`
   and `--base-sha`, and the pin moves. The first visible step. 2 and 3 may be one PR: the two
   scripts are about 1,900 lines before tests.
4. **2b's dumper** (mathlib-ci): the hasher, as an executable. Opened after 1 merges
   (decided 2026-11-15), and needing no comparator change. If it lands before 3, universe changes are in
   the first visible step after all.

The dumpers go first because a comparison's base side is master's artifact: the sooner master
writes the fields, the sooner a PR's merge base has them. And from then on every PR's artifact
is a dump of all of `Mathlib` with those fields, to try the comparator on without building
anything.

Before 2a's dumper PR:

* **Split the branch.** Done 2026-11-12: `api-fingerprint/dumper` has 2a's fields, and
  `api-fingerprint/hasher`, stacked on it, 2b's, with `v` its last commit (`STATUS.md`).
* **Measure.** Done 2026-11-12, on the laptop and on hosted runners, from mathlib4 branches
  with the pin at the dumper's branches, as #45710's dry run did (*Cost*). 2a's dump took
  28–41 s on the runner against step 1's 22–31 s, and finished inside `post_steps`'s other
  checks every time, so `post_steps` took no longer; 5.8 MB gzipped against 2.7 MB.
* **Decided 2026-11-12: an extension that reads as empty drops the fields it feeds.** After a toolchain
  bump, an `--entries` read can silently return nothing (`DESIGN.md`, *Two ways to import*).
  Failing the dump would fail mathlib's toolchain-bump PRs. Instead the dumper leaves those
  fields out of the header, so they are not compared, and this repository's smoke check
  (*A compile check in this repository*) reports it. #99 does this.
* **Not needed first:** the dumper changes in `STATUS.md`'s *When a PR calls for it*
  (`@[to_fun]` in `x`; more of each attribute in `a`). Each can follow as a version bump of its
  field (decided 2026-11-12). A bump has a cost: a field is compared only at the same version
  on both sides, and the base side is master's dump at the PR's merge base, so the bumped field
  goes uncompared on every PR based before the bump until it merges master. `a` will be bumped
  most, since every attribute or parameter added to it changes its values: `fun_prop`, `grind`
  and `gcongr` alone are on about 4,600 declarations, against 387 for `simp`'s and `ext`'s
  priorities and `simp ←` (Mathlib at `63b3dea6c55`). So the comparator compares `a` across
  versions instead (*Before the comparator PR*), and a later version of `a` only adds tags or
  parameters, never changes what one already means.

Before 2b's dumper PR:

* **Its cost, measured** on hosted runners (*Cost*): `post_steps` waits 2 to 4 minutes for
  the dump without `v`, and 4 to 5 with it, on every run. To fit, the hasher has to finish
  inside the other checks, about 70 s: 3 to 5 times as fast without `v`. Decide what it is
  worth once it is as fast as it will get.
* **Make the hasher cheaper.** Two changes are done: the prologue was `canonicalArgOrders`, 95 s
  on `Mathlib`, and with a memo in the hasher the whole dump went from 641 s to 409 s,
  byte-identical (`FINDINGS.md`). Next, a profile: `semantic_hash` hashes all 753k constants,
  proofs included, in 65 s on one core and 19 s on four, by its own benchmarks on another
  machine, and this hasher spends several times longer on half as many without proofs. Then,
  if needed, hashing declarations in parallel: the runner has four cores.
* **Measure** as for 2a, and decide what its cost is worth.

Before the comparator PR:

* **Run it on dumps of all of `Mathlib`.** Every recording dumps only the modules its PR
  touches (`DEVELOPING.md`, *Recording a fixture*). How long `compareApi.py` takes and how
  much memory it needs on 363k rows a side are unmeasured, and are to be measured on hosted
  runners, as the dumper's were; so is what unchanged downstream modules add. Once 2a's
  dumper has landed, live PRs' artifacts serve. It reads the dry runs' dumps, each against
  itself and 2a's against 2b's, and finds no change (2026-11-15).
* **The gating by fields** is in `compareApi.py` (*the fields compared*) since 2026-11-15,
  with the hold-backs above, and `stepSplit.py` runs it on every recording. The comparator
  changes queued in `STATUS.md` (*To do, in order*) are not.
* **`a` compared across versions.** A table in the comparator of the tags each version of `a`
  records. When the two sides' versions differ, both are compared on the older one's: a tag it
  lacks is dropped (`grind`, a `scoped` tag, `simp ←`), and a parameter it lacks is stripped
  (`simp:high` → `simp`). Nothing in 2a's dumper is needed for it: version 1's tags are fixed,
  and listed in `dumpReasonableDecls.lean`'s docstring. Decided 2026-11-12. The `since` check against the
  PR's start needs that date from `decls-diff.yml`.
* **Headers for the fixtures** (`STATUS.md`, *To do*).
* **The label's name**, and whether to show the demo to contributors first: maintainers'
  calls.

### Step 3: `--pp`

The T2, T3r and T3 screens. They make statement changes reliable enough to show, and they complete
the de-duplication shape. Full on master; on PRs, full or scoped (*Cost*).

### Step 4: `semhash`

Upstream into `semantic_hash`'s `export` first:

* a statement hash;
* the own-proof hash `pf`;
* a module-root filter like the one `duplicates` has;
* a report that its hashes move with the order of a `max`'s arguments and of a constant's
  universe arguments, which `t` now ignores (`FINDINGS.md`, *Moves rename universes*).
  **Proposed:** the `max` half as a PR rather than a report. `semantic_hash` says its hashes
  do not move when universe parameters are renamed, and #45302 shows they do; `t` already
  hashes a `max`'s arguments as a multiset. The order of a constant's universe arguments is
  arguable, since callers write `foo.{u, v}`, so that half stays a question.

**Discussed, not decided:** `semantic_hash`'s `HashOptions` could take this repository's other
choices as options rather than hooks, which would sit in its inner loop: a constant mentioned
hashed by its name, as `t` and `v` do, rather than by its own hash; universe levels erased, as
`te` does; and proofs erased wherever they occur. `t`, `te` and `v` would then be settings of
one engine, which hashes in parallel. They stay in the dumper even so: anything from
`semantic_hash` is skipped when it does not build, and `t` is what step 2b has without it.

**Proofs changed. Decided** 2026-11-18: a theorem is listed only when its `pf` moved and the
PR's diff touches it, from its `l` to the next `l` in its module. `pf` resolves what a proof
cites by content, so without the diff the class would list every proof downstream of a
changed definition (#46064). The comparator takes the PR's changed lines as an input. The
dumper is not changed (`STATUS.md`, item 4; `FINDINGS.md`, *Proofs changed, and the PR's
diff*).

Then build it per toolchain in `post_steps`. Skip it, saying so in the comment, when it does
not build: `semantic_hash` pins v4.32.0 and mathlib moves faster. This step unlocks T1s,
rename pairing across renamed dependencies (#38489) and the proof-only shape, and the two
checks step 2b holds back: definition bodies changed, and the first deprecation check where
`te` differs. The upstream
work can start now.

### Step 5: cleanup

Once no open PR's merge base predates step 1:

* stop reading `decls.txt` (step 1 already stopped writing it);
* drop `declsDiff.py`'s name-only section;
* turn the label off;
* move the fixtures into `tests/`.

**Proposed, not decided: retire mathlib4's olean report** (2026-11-17): its workflows
`.github/workflows/olean_report.yaml` and `olean_report_wf_run.yaml`, and this repository's
`scripts/pr_summary/olean_diff.py` with its line in `scripts/README.md`. A comment
`!olean_report` runs it. It fetches both sides' oleans from the cache, byte-compares each
module's public `.olean`, then `.olean.server` and `.olean.private`, and lists the modules
with public changes, with non-public changes only, added and removed. It landed in
mathlib4#38400 on 2026-04-28, in place of mathlib4#38230, a proposed "no-public-api-changes"
label on the same comparison. Why:

* **It has been used on two PRs, and has compared neither.** mathlib4#38148 and #38653, both
  in the week after it landed, and none since (GitHub searches for `!olean_report` and for the
  bot's "Olean diff" heading, 2026-11-17). On #38148 the oleans were not yet in the cache, and
  a second request went unanswered while the workflow was broken (fixed by mathlib4#38706). On
  #38653, a `to_dual` PR and so this project's original question, it listed 5,066 modules as
  removed, as the bug below does.
* **Its known bug is not being fixed.** While a PR's build is still running, `cache get`
  already serves every module the PR does not touch, so the byte comparison reports the
  changed modules and their dependents as removed. mathlib-ci#30, which hardened
  `olean_diff.py`, is being closed instead, since the fingerprint should supersede the report.
* **Its one advantage carries over.** Byte identity covers what the fingerprint does not
  probe. The module `.olean` hash (*Open questions*, *Coverage*) brings it into the dump, with
  no second side's oleans. On #46072, a rebuilt module that exports the same content kept its
  bytes (measured 2026-11-18), so the hash says more than the cache does.

It belongs with this step's cleanup, but on a condition of its own rather than step 1's: the
comment is visible (step 2's third PR) and compares `t` on both sides (step 2b), since
without `t` no statement is compared; and, since the measurement under *Coverage* held, the
`.olean` hash ships first. Nothing else here waits on it, so if that comes before step 5, it
can go then. mathlib4's PR first, removing the two workflows, then this repository's, so that
no pin move breaks the command in between.

## Cost

From `FINDINGS.md`, *Cost at library scale*, on an M-series laptop:

| run | time on `Mathlib` | artifact, gzipped |
|---|---|---|
| today's dump | 169 s | 1.7 MB |
| full fingerprint, full import | ~8 min | 9.7 MB |
| full fingerprint with `--pp` | ~13 min | 20.3 MB |

That cost lands on every PR build and on every master push. Step 1's `api.jsonl` costs nothing
measurable (2.7 MB gzipped).

**Steps 2a and 2b, measured** on the laptop and on hosted runners (`FINDINGS.md`, *Steps 2a
and 2b, split*, and *Where the dump's time lands in CI*):

| | step 1 | 2a | 2b without `v` | 2b |
|---|---|---|---|---|
| the dump on the runner | 22–31 s | 28–41 s | 200–329 s | 329–406 s |
| `post_steps` waits for it | 0 | 0 | 129–236 s | 244–312 s |
| `api.jsonl`, gzipped | 2.7 MB | 5.8 MB | 13.3 MB | 14.3 MB |
| `declsDiff.py`, peak RSS | 411 MB | 512 MB | 807 MB | 821 MB |

**Where the time lands.** The dump already runs in a job of its own after the build, fetching
the PR's oleans from the cache: that job is `post_steps`. The limits are:

* that job's 30-minute timeout;
* a GitHub-hosted runner, with four cores and 16 GB. It runs step 1's and 2a's dumps as
  fast as the laptop, and the hasher 1.2 to 2 times slower, varying by up to 1.6 times from
  run to run;
* the CI workflow's total duration, which gates the comment. `post_steps` starts the dump in the
  background and waits for it after its other checks, which take 67–95 s; in 12 recent master
  runs it then finished between 112 s before and 30 s after "Test and lint", which starts with
  it. Past that slack, every second of dump lands on every run (`FINDINGS.md`, *Where the
  dump's time lands in CI*).

So 2a fits and 2b does not yet. That is why step 2 is split at the hasher.

**`--pp` on PRs could be scoped.** It is needed only for declarations whose type hash
differs. Master pushes would dump `s` for everything, since any master commit may become a
merge base. A PR's `post_steps` would:

1. download the merge base's artifact (the lookup `decls-diff.yml` already does, which needs
   `actions: read`);
2. compare type hashes;
3. pretty-print only the head side of the declarations that differ.

Attributes cannot be scoped that way, since #45377 changes attributes without changing any
name or type. With `--entries` they do not need to be.

## `semhash`: the one part that needs its own Lake project

`semhash` wraps [`semantic_hash`](https://github.com/mathlib-initiative/semantic_hash), about
3k lines that depend only on core Lean. Mathlib does not depend on it, so `lean --run` inside
a mathlib checkout cannot import it. It must also be built with the same toolchain as the
oleans it reads, so once per toolchain. In order of preference:

1. **Ship without it.** Steps 2 and 3 need neither `semhash` nor `loadExts := true` (step 3
   needs the full import only for `--pp`).
2. **Upstream the wrapper.** A `--statement` option in `semantic_hash`'s own `export` lets CI
   build `semantic_hash`'s executable at a pinned commit, and this repository carries no Lake
   package at all.
3. **Keep `semhash/` here.** Build it in `post_steps` with mathlib's `lean-toolchain` copied in
   (what `build.sh` does), cached on toolchain and `semantic_hash` commit. It runs in about
   20 s on `Mathlib`; the build time is unmeasured.

## A compile check in this repository

mathlib4 pins mathlib-ci by commit in `get-mathlib-ci`, so changes here cannot break mathlib
until the pin moves. But a toolchain bump on the mathlib side can break the pinned scripts. A
compile check here would show that before mathlib's own CI hits it. It is cheaper than a pinned
Lake project:

1. Check out mathlib4 master.
2. Run `lake exe cache get` for just the modules the scripts import, plus
   `Mathlib/Algebra/Group/Defs.lean` and `Mathlib/Order/Bounds/Basic.lean` for the
   `entriesCheck` step below.
3. Run `lake env lean` on each script. That catches compile errors, but not the silent
   failures (an empty translation map, `g` false everywhere), which compile fine. For those:
4. Run `entriesCheck/check.sh` on the checkout, with `Mathlib.Order.Bounds.Basic` as an extra
   root. It fails if `--entries` and the full import disagree, which catches an entry read that
   silently returns nothing after a core change.
5. Fail if any `entries:` count the dumper prints to stderr is zero, or if no row has `x` set
   or `g` true. A failure shared by both modes, such as a renamed extension, gets past step 4
   but not this.

Once only `--entries` ships, step 4 still needs the full-import path to compare against. So
`apiFingerprint.lean`, or at least its probes, stays here as the reference.

## Open questions

Not in the rollout yet. Several are maintainer calls rather than tool decisions.

### Statement comparison

* **Deciding T2/T3 by definitional equality.** The sweep found that T2 carries 69 of 93
  benign differences, and that the pretty-print screen breaks as soon as another cosmetic
  difference co-occurs. There are three routes, increasing in precision:
  1. **Pretty-print equality**, which is what the prototype does. Nearly free, not sound in
     general.
  2. **Re-elaboration.** In the head environment, elaborate
     `example : ‹base statement› := headDecl`. Because implicits are inferred rather than
     given positionally, this collapses T2 and T3 at once. It also answers the question users
     actually have: *can the old statement still be obtained from the new declaration?* The
     fragility is in the pretty-print round-trip.
  3. **Pickled expressions.** `Batteries.Util.Pickle`, already a dependency, round-trips values
     through `saveModuleData`/`readModuleData`. Ship base types for the flagged names only,
     then run `isDefEq` in the head environment. Exact, but the base side must be re-run.

  The plan so far: ship the pretty-print screen (step 3) and escalate the residue. Either
  check has to run in Lean, with the base side's statements available in the head
  environment. That would move the Lean/Python line, and is a design question of its own.
* **`≥`/`>` folded onto `≤`/`<`**: 4 of 104 T4s in the sweep.
* **Splitting T4 into "backwards compatible" or not.** #45097 generalised 8 statements in
  place. #45244 and #44829 are further candidates to record.
* **Definition bodies rebuilt through the dual** (#41558). Typically defeq for a structure
  instance, but it can matter for a `def`. Should it block?

### Policy

* **Docstrings lost by `to_dual`/`to_additive` de-duplication** (`FINDINGS.md`). The options:
  * fail on any `doc → none`;
  * **require the deleted docstring to be carried into the attribute's doc slot verbatim**.
    Docstring-hash equality is then a hard check, and the tool can produce the patch;
  * warn and list.

  Only the first two stop the #41638 series recurring.
* **Named instances renamed without an alias** (#45301, #45536) are listed in their own
  section and not flagged, since 2026-11-03. Until then they were flagged as a decision. A
  reviewer on #45536 noted that the style guide does not require deprecating them.
* **`scoped` attributes** read as losing the attribute. Making an instance `scoped` currently
  looks like losing `instance`.
* **Additions to the name-guessing dictionaries** in `Mathlib/Tactic/Translate/ToDual.lean`
  should never be automatic. They are global and change how *future* names are generated. An
  unchanged API says nothing about whether a new dictionary entry is a good idea.
* **Gating**: after the comment has run for a few weeks, which shapes are trustworthy enough
  to gate on?

### Coverage

* **Triage `data/unchecked-attrs.txt`** into "matters for the API" and "doesn't". Then add a
  meta-check for registered attributes that are neither probed nor classified. It should warn
  rather than fail, since the set drifts with every toolchain. It needs the full import, so it
  would run on master only.
* **First-class provenance in mathlib**: a `generatedBy` extension in
  `Mathlib/Tactic/Translate/Core.lean`, instead of the declaration-range heuristic behind `g`.
  It would also be useful to linters and doc tooling.
* **A hash of each module's public `.olean`** (SnirBroshi, on mathlib4#38230): a field of the
  module row, read from Lake's `.olean.hash` beside the file, which is found through the
  search path as `src`'s is through `LEAN_SRC_PATH`, or `null` if it is not there. The
  fingerprint sees only what it probes. A public `.olean` byte-identical on both sides changes
  nothing a downstream module elaborates against, probed or not: the 352 attributes in
  `data/unchecked-attrs.txt`, notation and macros, and `scoped` entries (*Policy*) included.
  The comparator would then know which modules are certainly unchanged, without either job
  needing the other side's oleans. That is what mathlib4's olean report has over the
  fingerprint, and with it the report could be retired (*Step 5*).

  Not in it: docstrings, which are in `.olean.server` (one of `Mathlib.Order.Bounds.Basic`'s
  is found there and not in its `.olean`). Also not in it: proofs, and the bodies of
  definitions that are not exposed, which are in `.olean.private`. `countableSupClosure`, in
  `Mathlib.Order.CountableSupClosed` at `51dc6ac6b4c`, is an axiom in the public part and a
  definition only in the private one. So `d` is compared regardless, and so is `v` for a
  definition that is not exposed. A theorem's statement is in it, and so is the list of axioms
  each exported declaration depends on (below).

  **Measured on 2026-11-18 on #46072: it holds** (`data/case-studies/46072/README.md`, *The
  public `.olean`s*). The PR edits only proofs, in 146 modules. CI rebuilt those and the 6,337
  downstream of them, and 138 and 6,336 of them kept their public `.olean` byte for byte. So
  the hash would call 8,676 of 8,685 modules unchanged, where the cache calls 2,202. Each of
  the 9 that differ differs in content:
  * `derivative_apply`'s new `defeq`, the control;
  * the `_proof_n` of seven definitions whose proof fields, or `have`, the PR rewrote;
  * one downstream module's equation lemma for one of those definitions.

  Only the first is visible to a caller, and the fingerprint lists it. The rest are proofs
  inside exposed definitions, which the dumper's hashes erase. So where the hash moves, the
  fingerprint decides, as it does now. Lake's `.olean.hash` is a 64-bit hash of the bytes
  (`computeBinFileHash`). On the 38,898 rebuilt artifacts it was equal exactly where the
  sha256 was. The dumper can read it and need not hash 1.82 GB of `.olean`s. The measurement
  is one PR on one toolchain, and every change in that PR but one is to a proof.
* **An axiom / `sorryAx` column.** It is cheap, and it sees what no comparison of the API can:
  the axioms a proof depends on. A green build plus an unchanged API does not rule out a new
  one. A byte-identical public `.olean` (above) should, by its source, though not measured.
  On v4.36.0-rc2 the public part holds, for each declaration it exports, the axioms it depends
  on, collected through the private bodies (`exportedAxiomsExt`,
  `Lean/Util/CollectAxioms.lean`). `collectAxioms` reads those without walking a proof, so
  the column would cost little more than a lookup. Where the hash moves, the column would say
  whether axioms are why.
* **A mirror check for `to_additive`.** Its pairs plausibly are semantically hash-equal, which
  would give a real "the generated additive lemma mirrors its source" check. Measure it.

### Evidence

* **Show the demo to contributors** (`demo/demo.html`). Find out which classes they want
  flagged, which hidden, and how loud the warning box should be.
* **More fixtures**, on toolchains not yet used:
  * the v4.36.0-rc2 renames and deprecations: #44887 across 28 files, #43856, #45098, #44956,
    #44840;
  * one of the big monthly deletions: #44240 on v4.35.0-rc4, #44903 on v4.35.0;
  * the generalisation PRs above.
* **Deprioritised: continuing phase 1's sweep.** 52 of the 60 candidate commits remain, across
  14 more toolchains at ~2 GB each; the whole sweep would be 120 builds. The next 8 need
  v4.30.0-rc2 and v4.29.0, and the dumper has never been compiled against either: Lean core
  API drift is the risk (`DEVELOPING.md`, *After a toolchain bump*). The shapes work has
  superseded the de-duplication-only question.

## Decisions

### Why Lean and Python stay separate

**Superseded in part on 2026-11-28** (`OLEAN_PLAN.md`, question 3). *Where the data is* no
longer holds. The dump job can import the base's environment too, as the base view, from the
head's build and the base's archives of the modules whose olean files differ, with no second
build. So the comparison moves into `post_steps`, in Lean. *Trust* still holds, and is kept: what
`post_steps` writes is untrusted data, and the posting workflow renders it with mathlib-ci's own
code, now a Lean binary. The reasoning below is kept as it was written.

**Where the data is.** Only Lean can read a Lean environment, and only the dump job has one:
the PR's oleans, at the PR's toolchain. The comparison needs both sides, and they first meet in
the comparison workflow, which has the two artifacts but no toolchain and no oleans. Comparing
in Lean would mean one of two things: installing a toolchain there, or fetching the merge
base's oleans in the dump job and importing a second environment. The second is exactly the
extra build (or cache download) this design exists to avoid.

**Trust.** The dump job runs PR code. It imports the PR's oleans, and a PR can change the
tactic modules the dumper itself imports. With `loadExts := true` the dump also runs the
`initialize` code of every module it imports, the PR's included. `--entries` skips that for
all but the dumper's own imports, which narrows the exposure without removing it. So the dump
is untrusted data. The comparison workflow is the one that edits the comment. Rendering the
Markdown there, from structured data, through `renderDelta.py`'s escaping, keeps the boundary
where `declsDiff.py` already draws it. Rendering in the Lean step would instead hand the
trusted workflow PR-controlled Markdown to sanitise.

**Could the comparator be Lean anyway?** It needs no Mathlib, so a compiled executable would
work. But it would cost a toolchain install in the comparison workflow, plus a Lean build and
test setup in this repository, which has neither. The comparator's tests are pytest. Not worth
it, unless a definitional-equality check (*Open questions*) moves the line.

### Why the shell goes away

`runPR.sh` does for one historical commit what CI does anyway: for each side, check out,
`cache get`, build and dump. In CI each side is a separate run of the CI workflow, and the
merge base's dump is already in master's artifact, so the workflow YAML is the orchestration.
`runPR.sh` stays useful for one thing, recording fixtures from merged PRs. `semhash/build.sh`
is the exception, because something does have to build `semhash` at the right toolchain.

### Why the Lean files have no Lake project

Like `dumpReasonableDecls.lean`, they compile against whichever mathlib checkout runs them.
CI runs them with `lake env lean --run` inside the checkout it just built, so they always match
the mathlib they dump. A Lake project here would pin a second mathlib to keep in step with the
first. To edit them, open them from inside a mathlib checkout (`DEVELOPING.md`).
