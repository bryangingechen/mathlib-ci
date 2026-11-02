# API fingerprints: classifying what a mathlib PR changes in the API

Prototype + findings. **Nothing here is production code.** Two phases so far:

1. **The `to_dual` question** (2026-08-13 to 08-31): could a CI check mechanically confirm that
   a PR does nothing but delete hand-written additive/dual duplicates and add
   `@[to_additive]` / `@[to_dual]` tags to their originals — and, if so, what should the
   architecture be? Everything from *Answer* to *The generalisation* is this phase.
2. **Shapes beyond `to_dual`** (from 2026-10-29): use the same comparison to enrich the
   declarations diff in mathlib's PR-summary comment for *every* PR — label each change, name
   the PR's overall shape ("deprecation removal", "deprecations", "moves", …), and flag
   policy problems such as a declaration removed without a deprecation. See
   *Phase 2: shapes beyond `to_dual`*, and the demo comparing today's section with the
   proposed one on 14 merged PRs: <https://claude.ai/artifact/CLUfszpbfj4DXUTxaHkwAi>.

Written-up version of these findings, with the reasoning:
<https://claude.ai/code/artifact/c2d166a8-6284-4f76-930a-1675145e2677>

## Answer

Feasible, and the expensive part is already built. Every mathlib master build runs
`scripts/pr_summary/dumpReasonableDecls.lean` and uploads the result as the `import-graph`
artifact with 90-day retention; `decls-diff.yml` already locates the merge-base's artifact
and patches the PR-summary comment. Widening that dump from *names* to a per-declaration
**API fingerprint** turns the question into a comparison of two files — no second build and
no new plumbing. Measured on all of `Mathlib`, that widening costs about 3x the current
dump step and yields a 20 MB artifact; see *Cost at library scale*.

What needs deciding is not the pipeline but **when two statements count as the same**.
Structural hashing alone fails on both commits tested, for two different and entirely benign
reasons (see Findings). With a tier ladder, both pass.

## Files

| file | what it is |
|---|---|
| `apiFingerprint.lean` | the dumper. Emits one JSON line per declaration: kind, normalised type hash, value hash, docstring hash, curated attribute set, `protected`, translation provenance, generated-flag, module, deprecation entry, alias target, reserved-name flag, and optionally the pretty-printed type; then one line per module (`deprecated_module` status, module-doc hash). With `--entries` it imports with `loadExts := false` and reads attributes and translations from per-module entries, for the same output without `--pp`. |
| `compareApi.py` | the comparator. Puts every difference between two dumps into a change class, names the PR's shape, flags changes that need a reviewer, and prints a report. Statement differences go through the tier ladder T1–T4. Still prints the original de-duplication verdict, and by default still exits non-zero unless the delta is a pure de-duplication (`--expect` changes that). |
| `renderDelta.py` | renders the classified delta as the Markdown body of the PR-summary comment's `#### Declarations diff (Lean)` section. |
| `runPR.sh` | one merged commit end to end: works out the touched modules on each side, `cache get`, build, dump both sides, compare, render. With `SEMHASH=…/semhash` it also writes the rename-invariant hashes and compares with them. |
| `semhash/` | a small Lake package around [`semantic_hash`](https://github.com/mathlib-initiative/semantic_hash) (pinned by commit): per declaration, a rename-invariant statement hash and the proof-irrelevant and proof-relevant semantic hashes. `semhash/build.sh TOOLCHAIN DEST` builds one copy per Lean toolchain. |
| `probeExtensions.lean` | reproduces the two implementation gotchas below (`loadExts`, declaration ranges). Run it first if anything looks empty. |
| `entriesCheck/` | `check.sh WORKTREE [ROOT …]` compiles two small modules built to hit the edge cases of `apiFingerprint.lean --entries`, dumps them (and any ROOTs) with and without `--entries`, and fails on any difference. See *Attributes without `loadExts`*. |
| `importProbe.lean` | times `loadExts := false` against `true` on a whole environment — the one cost the fingerprint dump adds to the existing CI step. |
| `sweep.sh` | runs a list of commits end to end through one worktree: checkout, `cache get`, build, dump both sides, compare. One TSV row per commit. |
| `summarize.py` | folds a directory of `compareApi.py` reports into one row per commit. |
| `classifyDiffs.py` | a **negative result**: line-level classification of `git diff` output. Kept so nobody re-derives it. |
| `data/*.jsonl` | dumps for both sides of the two commits tested. |
| `data/unchecked-attrs.txt` | the 352 registered attributes `probeAttrs` does *not* check, over all of `Mathlib`. |
| `data/candidate-commits.txt` | 60 historical "use `to_dual` / `to_additive`" commits, for a larger run. |
| `data/sweep-433/` | the 8 of those that run on v4.33.0-rc2, swept end to end: per-commit reports and a summary table. |
| `data/fixtures/` | phase 2: real PRs run through `runPR.sh` — both dumps, the report, the rendered Markdown and the JSON delta for each. |
| `CI_INTEGRATION.md` | what would ship into mathlib's CI and where (the dump runs in mathlib4's `post_steps` job), a proposed order of work, why the Lean/Python split stays and the shell scripts don't, and how to edit the Lean files in VS Code. |

If this becomes production code, `apiFingerprint.lean` belongs next to
`dumpReasonableDecls.lean` in `scripts/pr_summary/` — ideally merged into it, since both
walk every constant once — and `compareApi.py` next to `declsDiff.py`. `CI_INTEGRATION.md`
works this out in full, and covers how to open the Lean files in an editor.

## Reproducing

Needs a mathlib checkout built at the relevant commit. Both test commits are on master, so
oleans come from the cache; each side is a ~400-job incremental build. A throwaway worktree
keeps this off your working tree:

```bash
cd /path/to/mathlib4
git worktree add --detach .worktrees/dedup-probe 7bd8067d23d8^   # base of #42362
cd .worktrees/dedup-probe
lake exe cache get Mathlib/Order/Bounds/Basic.lean
lake build Mathlib.Order.Bounds.Basic

lake env lean --run …/apiFingerprint.lean --out base.jsonl --pp Mathlib.Order.Bounds.Basic
git checkout --detach 7bd8067d23d8                               # head of #42362
lake exe cache get Mathlib/Order/Bounds/Basic.lean && lake build Mathlib.Order.Bounds.Basic
lake env lean --run …/apiFingerprint.lean --out head.jsonl --pp Mathlib.Order.Bounds.Basic

python3 …/compareApi.py base.jsonl head.jsonl
```

The same worktree serves every commit pair — `cache get` between adjacent master commits
only fetches the delta. Toolchains matter: the pairs below both sit on v4.33.0-rc2, so one
installed toolchain covers all four checkouts. `git worktree remove --force
.worktrees/dedup-probe` when done (it holds about 1.1 GB).

## What was measured

Two merged commits, both single-file changes to `Mathlib/Order/Bounds/Basic.lean`, dumped
and compared end to end. `data/` holds all four fingerprints.

| | #42362 "use `to_dual` more" | #40040 "add missing `to_dual` tags" |
|---|---|---|
| declarations, base → head | 273 → 273 | 273 → 273 |
| names removed / added | 0 / 0 | 0 / 0 |
| attribute changes | 0 | 0 |
| docstring changes | 0 | 0 |
| hand-written → generated | 10 | 3 |
| statement-hash changes | 14 (all T3) | 1 (T2) |
| verdict with tiers | pure de-duplication | pure de-duplication |
| verdict, structural hash only | ✗ 14 failures | ✗ 1 failure |

In #42362 the module went from 59 to 69 attribute-generated declarations while its public
surface stayed the same size — the fingerprint of a successful de-duplication.

## Cost at library scale

Measured 2026-08-31 on `Mathlib` at `1055fdaf3aa` (v4.34.0-rc2, 8,446 modules, 10,658
including dependencies), M-series laptop, 10 cores, warm olean cache. `dumpReasonableDecls`
is the step CI runs today; both fingerprint runs are `apiFingerprint.lean` after the
hoist described in finding 5.

| | `dumpReasonableDecls` | fingerprint | fingerprint `--pp` |
|---|---|---|---|
| import | 39 s (`loadExts := false`) | 95 s (`loadExts := true`) | 95 s |
| walk | — | 388 s | 688 s |
| **total** | **169 s** | **~8 min** | **~13 min** |
| peak RSS | 2.9 GB | 3.5 GB | 3.5 GB |
| artifact, raw | 11.6 MB | 68.5 MB | 159.4 MB |
| **artifact, gzipped** | **1.7 MB** | **9.7 MB** | **20.3 MB** |

Both dumps emit **352,230 declarations**, an exact match — a free cross-check that
`isReasonable` agrees between the two implementations. Two independent full runs (one with
`--pp`, one without) agree on every shared field for every declaration, so the dump is
deterministic at this scale.

Three things follow:

* **`loadExts := true` is not free but is affordable** — +55 s and +350 MB on the import,
  about 2.4x. It buys the extension state without which the translation maps, the simp set
  and the instance table all read as empty (finding 5). Since 2026-10-31 it is needed only
  for `--pp`: `--entries` gets every other field without it (*Attributes without
  `loadExts`*). What that saves is not yet measured.
* **`--pp` can ship in the artifact.** This was the doubt: pretty-printed types were
  expected to force a fetch-on-demand design. They cost 2.3x the raw bytes but only
  **20.3 MB gzipped**, and pretty-printing merely doubles the walk instead of dominating it.
  That matters because the T2 screen needs pretty-printed types on *both* sides, so having
  them in the artifact removes the need to re-run the base side at all.
* **The walk is ~1.1 ms per declaration** (2.0 ms with `--pp`), with no pathological tail:
  42 declarations of 352,230 exceeded 250 ms (48 with `--pp`), worst
  `SheafOfModules.Presentation.map_relations_I` at 4.65 s. The naive un-memoised hasher is therefore *not* a scaling problem in practice,
  contrary to what its own caveat suggests.

## The sweep: 8 commits, 2 pass

`data/sweep-433/` holds the 8 candidate commits that run on v4.33.0-rc2, each dumped and
compared on both sides. Columns are declaration counts from `summarize.py`.

| commit | verdict | decls | rm | add | T2 | T3 | T4 | val | attrs | doc→ | →gen |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `7bd8067d23d8` #42362 | **pass** | 273 | 0 | 0 | 0 | 14 | 0 | 0 | 0 | 0 | 10 |
| `d390e9b73ccc` #40040 | **pass** | 273 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 3 |
| `f7442295c4cd` #41559 | fail | 111 | 0 | 0 | 25 | 0 | 1 | 2 | 0 | 0 | 18 |
| `2b34bbd75b57` #41558 | fail | 208 | 0 | 1 | 27 | 4 | 0 | 2 | 0 | 0 | 15 |
| `5ff60493b53f` #41775 | fail | 178 | 0 | 3 | 12 | 0 | 7 | 1 | 5 | 3 | 8 |
| `985d97018f12` #37751 | fail | 512 | 0 | 1 | 0 | 0 | 47 | 0 | 0 | 0 | 6 |
| `06db9b26510b` #41015 | fail | 602 | 2 | 20 | 2 | 6 | 10 | 6 | 12 | 13 | 12 |
| `b8d43c430c6b` #41792 | fail | 1331 | 47 | 12 | 2 | 0 | 39 | 35 | 12 | 5 | 11 |

**A 25% pass rate, and the failures are real.** Of 104 T4s across the eight commits, folding
`≥`/`>` onto `≤`/`<` explains 4 and a consistent renaming of bound variables explains 1; the
other **100 are genuine statement changes**. So the low yield is not tool noise — it is what
the README's *Reality check on yield* predicted, now measured.

**T2 is the dominant benign class, as finding 2 argued.** 69 instance-path differences
across the eight, concentrated in the two lattice commits (27 and 25 in commits touching two
and three modules). A defeq fallback is not optional.

Four difference classes the two original commits did not show:

1. **A dual statement under a surviving name.** In #41015,
   `equivHomsetRightOfNatIso` went from `{G G' : Functor D C} → (X ⟶ G.obj Y) ≃ …` to
   `{F F' : Functor C D} → (Y ⟶ F.obj X) ≃ …`. Not a binder permutation — a different
   theorem under the same name. Finding 1's failure mode, escalated: invisible to the
   name-only diff *and* out of reach of the T3 screen. The best argument for the check.
2. **Definition bodies rebuilt through the dual.** #41558's only blockers are
   `WithBot.WithTop.completeLattice` and `instCompleteLatticeWithBot`: statements identical,
   bodies different. For a structure instance rebuilt by `to_dual` that is typically defeq
   and harmless; for a `def` it can matter. Currently it blocks. Whether it should is a
   maintainer call, like the docstring question.
3. **`≥`/`>` rewritten as `≤`/`<` with swapped arguments** — e.g. `x1 ≥ x2` becoming
   `x2 ≤ x1`. Benign and invisible to every current tier, but rarer than expected: 4 of 104.
4. **Cosmetic differences that defeat the T2 screen.** One statement in #37751 differs only
   by an instance path *and* a binder renamed `u` → `l`. Either alone is handled; together
   they fall through to T4, because T2 demands exact pretty-print equality. The screen is
   fragile to any cosmetic difference occurring alongside the one it targets — an argument
   for the re-elaboration route over more textual normalisation.

## Findings

### 1. Generated duals silently swap argument roles (the T3 tier)

All 14 statement changes in #42362 are this. `to_dual` reverses `≤` and `<`, which reverses
interval endpoints, so the generated lemma binds the same two implicit variables in opposite
roles:

```text
base   bddBelow_Icc : ∀ {α} [Preorder α] {a b : α}, BddBelow (Set.Icc a b)
head   bddBelow_Icc : ∀ {α} [Preorder α] {a b : α}, BddBelow (Set.Icc b a)
```

Equal up to a permutation of the binder telescope: positional use is unaffected and the
library compiles, but `bddBelow_Icc (a := x)` and `@isLUB_Ioo _ _ _ x y` now mean something
different. **This is invisible in `git diff`** (the old lemma was deleted, not edited) **and
invisible to the current name-only declarations diff** (the name survived). It is the single
best argument for building the check at all.

`compareApi.py` detects it textually — the pretty-printed types agree after swapping two
single-letter variables and re-sorting each binder group. Fine for a prototype; a gate wants
the real thing (a capped set of telescope-permutation hashes emitted by the dumper, or the
re-elaboration route below).

### 2. Instance paths differ constantly and mean nothing (the T2 tier)

The one statement change in #40040 pretty-prints *identically* on both sides. The difference
is entirely in how `LE` is reached from `LinearOrder`:

```text
base  … SemilatticeInf.toPartialOrder (Lattice.toSemilatticeInf (DistribLattice.toLattice …))
head  … SemilatticeSup.toPartialOrder (Lattice.toSemilatticeSup (DistribLattice.toLattice …))
```

Both land on the same `PartialOrder`; definitionally equal, behaviourally identical. Any
structural hash — this one or `semantic_hash`'s — flags it. Since `to_dual` systematically
rebuilds instance chains through the dual side of every lattice structure, this will fire on
a large fraction of real PRs. **A definitional-equality fallback is mandatory, not a
refinement.** Three routes, increasing in precision:

1. **Pretty-print equality** — what the prototype does. Nearly free, caught this case, not
   sound in general.
2. **Re-elaboration** — in the head environment, elaborate
   `example : ‹base statement› := headDecl`. Because implicits are inferred rather than given
   positionally, this collapses T2 and T3 at once and answers the question users actually
   have: *can the old statement still be obtained from the new declaration?* Fragility is in
   the pretty-print round-trip.
3. **Pickled expressions** — `Batteries.Util.Pickle` (already a dependency) round-trips
   arbitrary values through `saveModuleData`/`readModuleData`. Ship base types for the flagged
   names only, then `isDefEq` in the head environment. Exact, but the base side must be
   re-run — cheap in CI, since master oleans restore from cache in minutes.

### 3. Docstrings are lost by construction

Neither `to_additive` nor `to_dual` synthesises a docstring for what it generates. The target
gets one only if written inside the attribute (`@[to_additive /-- … -/]`) or, for aliases, via
`copyAliasAttribute`. There is no linter for "source documented, target not".

So every de-duplication PR that deletes a documented copy drops that documentation. Evidence:
a whole run of clean-up PRs doing nothing else — #41638, #41639, #41641, #41643, #41645,
#41647.

Three policies, and this is a maintainer call rather than a tool decision: fail on any
`doc → none`; **require the deleted docstring to be carried into the attribute's doc slot
verbatim** (then docstring-hash equality is a hard, mechanical check, and the tool can produce
the patch); or warn and list. Only the first two stop the #41638-series recurring. Note that
the correctness of a *transliterated* docstring is not machine-checkable — only presence and
verbatim preservation are.

### 4. Attributes have no generic read-back

`AttributeImpl` carries `add` and `erase` and nothing else. Every attribute must be probed
through its own extension: `simpExtension.getTheorems`, `Meta.getInstancePriority?`,
`getReducibilityStatus`, `Linter.deprecatedAttr.getParam?`, `Meta.Ext.extExtension`, …
A curated list is the only option; `probeAttrs` in `apiFingerprint.lean` is the current one.

Close the gap generically rather than by hoping: `getAttributeNames env` enumerates every
registered attribute, so the check can fail when one appears that is neither probed nor
explicitly classified as irrelevant. `--attrs-out` writes that list — **352 attributes** are
currently unchecked over all of `Mathlib` (292 in the small import cone this prototype was
first run on, which is what earlier drafts of this file recorded). Triaging
`data/unchecked-attrs.txt` into "matters for the API" / "doesn't" is a well-scoped next task.

The set also drifts on its own: the v4.33.0-rc2 to v4.34.0-rc2 bump removed
`bv_normalize_proc` and `bvNormalizeProcBuiltinAttr` and added `package_code_quality_check`.
Three changes across one toolchain bump argues for the meta-check warning by default rather
than failing the build.

### 5. Three implementation traps

The first two are reproduced by `probeExtensions.lean`; the third by any full-library run:

- **`withImportModules` hard-codes `loadExts := false`.** It frees the compacted regions on
  exit, so extension states would dangle. Under that setting the simp set, the instance table
  and every `NameMapExtension` — including both translation maps — read as **empty**, with no
  error. Worse, the accessors that consult module data directly keep working (declaration
  ranges, `deprecated`, most of reducibility), so a half-broken dump looks plausible. Use
  `importModules … (loadExts := true)` and forgo `freeRegions`, or `--entries` (see
  *Attributes without `loadExts`*), which builds the states it needs itself. "Most of
  reducibility": a status set outside the declaration's own module lives in extension state,
  and so does the matcher info behind `rs` for `foo.match_1.congr_eq_1`.
- **Attribute probes are O(library) each.** `simpExtension.getTheorems` rebuilds the simp
  set and the `@[ext]` extension exposes only a `DiscrTree` with no per-name lookup, so a
  `probeAttrs` that reads either one is quadratic when called per declaration. On a
  273-declaration module that is 13 seconds and looks fine; on `Mathlib` it is fatal. Hoist
  both out of the walk — `getTheorems` once, the `ext` tree flattened once into a `NameSet`
  — which is what `collect` now does, verified to leave the dump byte-identical. Any further
  attribute added to `probeAttrs` needs the same treatment.
- **Provenance works by coincidence.** `Translate/Core.lean` registers a generated declaration
  with `addDeclarationRangesFromSyntax tgt (← getRef) cfg.ref`, from the attribute's own
  syntax, so its `range` and `selectionRange` coincide; a hand-written declaration's
  `selectionRange` (its `declId`) sits strictly inside its `range`. Usable, but with false
  negatives — notably `@[to_dual (attr := simp)]`. The translation map cannot supply direction
  either, since `to_dual` is symmetric and stores both ways.

### 6. Line-level diff classification does not work

`classifyDiffs.py` buckets added lines of a `git diff` into attribute / dictionary /
structural / other, and calls a commit "pure" when nothing lands in *other*. Over the 60
commits in `data/candidate-commits.txt` it scored **6/60** — almost all false negatives, from
declarations being re-wrapped when an attribute is added above them. A syntactic pre-filter
has to work on the syntax tree or not at all. Kept here as a recorded dead end.

## Where `semantic_hash` fits

For the primary comparison, declarations are keyed by identical names, so rename-invariance
buys nothing and the ~60-line normalised hasher in `apiFingerprint.lean` suffices. Two places
where `semantic_hash` (`../semantic_hash`, ~8 s for 750k constants on 32 cores) is clearly the
better tool:

- **Auxiliary proof terms.** Lean lifts nested proofs into `foo._proof_n` theorems. A
  hand-written definition and a generated one get different `_proof_n` numbering for reasons
  that carry no meaning, which a name-sensitive hash reports as a body change. `semantic_hash`
  resolves those references by statement instead of by name.
- **Unpaired declarations.** Matching a removal to an addition by rename-invariant hash is how
  you separate "renamed" from "deleted" — and it is what makes the same machinery work for
  move/rename PRs. `compareApi.py` currently fakes this with the plain type hash.

One caution on a tempting stronger check: **`to_dual` pairs are not semantically hash-equal.**
Order duality is not a renaming — `upperBounds` and `lowerBounds` swap the arguments of
`LE.le`, so a dual statement is a genuinely different term. `to_additive` pairs plausibly
*are* equal in many cases, since `Mul` and `Add` are literal mirror structures; that is worth
measuring and would give a real "the generated additive lemma is the mirror image of its
source" check.

## Reality check on yield

Measured at 2 of 8 — see *The sweep*. Fewer PRs will pass than the commit titles suggest. Real "use `to_dual`" PRs routinely bundle
unrelated refactoring: #41792 touches ten files, deletes five public declarations outright
(`Opens.frameMinimalAxioms`, `Closeds.coframeMinimalAxioms`,
`Subgraph.completelyDistribLatticeMinimalAxioms`, and two more) and removes six arguments from
`completelyDistribLatticeMinimalAxioms`. Nothing should pass that.

That is fine, and arguably the point: the check separates the mechanically-verifiable subset
from the rest instead of asking reviewers to tell them apart by eye. And a *failing* verdict is
still worth posting — a classified list of what changed in the API is better review material
than the diff.

## The generalisation

Nothing in the comparison is specific to translation attributes. What it computes is *what
changed in the public API*, which is the primitive under a family of fast-track
classifications, each a small predicate over the delta:

| shape | predicate |
|---|---|
| pure de-duplication via a generating attribute | no name/statement/attribute change; some declarations flipped to generated |
| additions only | nothing existing changed at all — the commonest safe shape |
| proof golf only | names, statements, attributes, docstrings identical; only theorem values differ |
| move or rename | every removal matches an addition by rename-invariant hash; module changed |
| deprecation only | delta confined to the `deprecated` attribute and new alias declarations |
| import-only change | empty delta; only `imports.json` moved |

So build the delta as a standalone, specified artifact and layer rules on top, rather than a
bespoke `to_dual` checker.

One thing that should never be automatic: additions to the name-guessing dictionaries in
`Mathlib/Tactic/Translate/ToDual.lean`. Those are global and change how *future* names are
generated, and several surveyed commits touch them. A green API delta says the surface is
unchanged; it says nothing about whether a new dictionary entry is a good idea.

## Phase 2: shapes beyond `to_dual`

The declarations diff in mathlib's PR-summary comment lists `+NAME` / `-NAME` and nothing
else. A `-foo` there might be a deprecation correctly being retired, a declaration removed
in breach of the deprecation policy, a rename, or an auxiliary lemma that was only ever
realised on demand — and a statement that changes under a surviving name does not appear
at all. Phase 2 replaces that list with a classified delta.

Recent commit titles give a rough sense of demand (2,839 commits since 2026-07-01, crude
substring matching): *rename* 75, *deprecat* 66, *docstring* 58, *generali[sz]e* 53,
*golf* 51, *to_dual* 40, *split* 26. Deprecation and rename work is at least as common as the
`to_dual` work phase 1 targeted, and there is a monthly series of "delete deprecated
declarations / modules to <month>" PRs that a reviewer currently checks by eye.

### How it works

**Every difference lands in one class** (`CLASSES` in `compareApi.py`). The ones that matter
most:

| class | meaning | needs attention? |
|---|---|---|
| removed without deprecation | a name disappeared, matched nothing, and was not deprecated | always |
| renamed without a deprecated alias | a removal matching an addition (by rename-invariant hash, then structural hash, then pretty-print) | always |
| statements changed under the same name | T4 on a surviving name — invisible to the name-only diff | listed first, with a diff |
| newly deprecated | gained `@[deprecated]`; see the checks below | when a check fails |
| removed, were deprecated | the declaration carried `@[deprecated]` at the merge base | only after `--cutoff` |
| new declarations / moved / attributes / docstrings / … | as named | lost docstrings only |
| auxiliary, auto-named instances, T2 | `foo.eq_1`, `foo.congr_simp`, `instFoo → instFooBar`, instance paths | never: collapsed as noise |

Sub-declarations fold into their parent (`Foo.mk`, `Foo.rec` with `Foo`), and translations
and sub-declarations of a deprecation's new name are counted with it, not as additions.

**The shape is the set of classes present**, minus the noise: `deprecation removal`,
`deprecations`, `additions`, `moves`, `de-duplication`, `statement changes`, …, or
`mixed: …` listing them. `--expect` turns a shape into an exit status.

**For each new deprecation**, the comparator checks what a reviewer checks today:

* the old name still states what it stated at the merge base (T1/T2 pass; T3 and T4 are
  flagged). This is the check Lean's own `+typeChanged` warning cannot make: Lean compares
  the alias with its target, both in the head environment, so a rename that also changed
  the statement passes it;
* for an `alias`, the old declaration's attributes and docstring reached the new name;
* the `since` date exists, parses, is not after the PR's date, and is noted if it is more
  than 30 days before it (the removal clock starts at `since`);
* the target exists, and whether it is new in this PR or already existed.

**For each removal of a deprecated declaration or module**: its `since` date, and with
`--cutoff` a flag on anything deprecated after the cutoff. The headline gives the date range.

**Dumper additions.** `dep` (the full `DeprecationEntry`), `al` (Batteries' `aliasExt`,
which distinguishes plain, forward and reverse `Iff` aliases), `rs` (`isReservedName`) and
one record per module (`deprecated_module`, module-doc hash, and the imports of a
deprecated module, which name its replacement). None of these needs `loadExts := true`:
the deprecation shapes could be served by the cheap `dumpReasonableDecls` pass extended
with these fields plus a type hash, without the 3x cost of the full fingerprint. Not yet
measured. One exception, found later: `rs` for `foo.match_1.congr_eq_1` asks the matcher-info
extension, so it needs that one state; `--entries` builds it (*Attributes without
`loadExts`*).

**Rename-invariant hashes** (`semhash/`). The fingerprint's own hash names every constant a
statement mentions, so renaming a definition changes the hash of every statement that
mentions it, and each would show up as a statement change. `semhash` resolves references by
content instead, via `semantic_hash`'s `hashExpr` over its proof-irrelevant map, keeping
binder explicitness significant (`{a}` → `(a)` breaks callers) and binder names not (as the
fingerprint does). It also emits `pf`, the declaration's own proof term hashed the same
way. `semantic_hash`'s proof-relevant hash is not used for this: it resolves a cited
theorem through that theorem's proof, so golfing one proof moved three hashes in #45118, two
of them in theorems whose proofs merely cite the golfed one. `compareApi.py --sem` uses it in two places: a new tier **T1s** ("same
statement up to renamed dependencies") ahead of the pretty-print screen, and as the first
key when matching removals to additions as renames. It must be built with the toolchain of
the checkout it reads; `semantic_hash` pins v4.32.0, but its source compiled unchanged on
v4.35.0-rc3 and v4.36.0-rc1.

**`semhash` cost**: on this 10-core laptop it hashes the whole import cone of a fixture's
modules (205k–330k constants) in 4.5–7.5 s, after a 2–5 s import. The full `Mathlib`
environment (~750k constants) should therefore take well under half a minute, small next
to the fingerprint walk's ~6.5 min.

**Rendering.** `renderDelta.py` keeps the current section's stamp and `+N` / `−M` counts,
then adds the shape line, a GitHub `[!WARNING]` box for the changes that need attention, and
one collapsible list per class. Every string that came from Lean source goes through an
escaper: `declsDiff.py`'s guards (line breaks, `-->`) plus HTML escaping of deprecation
messages and fences sized to their content.

### Fixtures

`runPR.sh` dumps only the modules a commit touches, not all of `Mathlib`. That loses nothing
for names, statements and deprecations in those modules, which is all these shapes need.
What it can miss: attributes added to an untouched module's declaration from a touched
module (`attribute [simp] foo`), and instance-path changes in untouched downstream modules.
It also skips commits that CI never built — those inside a bors batch, whose oleans are not
in the cache — unless `ALLOW_BUILD=1`: #44826's head took 18 minutes to compile, and
#45354's base would have taken longer.
CI would dump everything. It passes `--exact` so that a root selects only that module: a
deprecated stub such as `Mathlib.Algebra.TrivSqZeroExt` imports its replacement
`…TrivSqZeroExt.Basic`, which the default prefix matching would also select on the base
side only, making it look deleted.

| PR | what it is | toolchain | shape | attention | notes |
|---|---|---|---|---|---|
| #38489 | "Generalize ENNReal lemmas" | v4.36.0-rc1 | mixed | 2 | **a real miss, caught**: see below. Also notes two deprecations dated 163 days before the merge, and `ENNReal.tsum_eq_zero` losing `@[simp]` |
| #45070 | "add missing deprecation alias" (the fix for #38489) | v4.36.0-rc1 | deprecations | 0 | restores `ENNReal.tsum_biUnion'` as a deprecated alias |
| #44826 | "rename `coe_int` lemmas to `intCast`" | v4.36.0-rc1 | deprecations | 0 | 8 renames, every old name an alias stating exactly what it did |
| #44239 | "delete deprecated modules to March 2026" | v4.35.0-rc3 | deprecation removal | 0 | 23 modules and the 5 declarations in them, all deprecated 2026-03-01 … 03-31: the title's claim, checked. Today's diff shows 6 names and no modules |
| #44452 | delete old deprecations in `GroupTheory/Nilpotent` | v4.35.0-rc3 | deprecation removal | 0 | 70 removed, all `since` 2026-03-25 |
| #43348 | split off the lower central series | v4.36.0-rc1 | mixed (deprecations + moves + docstrings) | 0 | 54 moves into one new module, one rename with an alias, 11 proofs elaborate differently after the move |
| #45302 | move `LinearMap.proj` and `LinearMap.pi` | v4.36.0-rc1 | mixed (moves + docstrings) | 0 | 15 moves; before the universe fix, 13 spurious statement changes (see below) |
| #44647 | "use `to_dual`" in `Limits/Preserves/Basic` | v4.36.0-rc1 | mixed (docstrings + de-duplication) | 1 | 51 declarations now generated; one docstring lost (phase 1's finding 3, again) |
| #45377 | "remove `simp` and `norm_cast` tags" | v4.36.0-rc1 | attribute changes | 0 | `−simp`, `−norm_cast` (with its `−push_cast`). Today's diff is empty |
| #45118 | golf `IsHamiltonian.connected` | v4.36.0-rc1 | proof changes | 0 | exactly one proof changed |
| #45097 | generalise measurability of `biUnion` | v4.36.0-rc1 | statement changes | 0 | 8 statements generalised from `s : Set β` to `p : β → Prop`; candidates for a "backwards compatible?" tier |
| #45114 | deprecate `freeMonoidCongr_symm_of` | v4.36.0-rc1 | mixed (deprecations + additions) | 0 | a `+typeChanged` deprecation in favour of an existing lemma, plus a new lemma, additive versions included |
| #45301 | deprecate module `PEmptyInstances` | v4.36.0-rc1 | mixed (removals + deprecations) | 2 | two named instances renamed without an alias: flagged as a decision |
| #44425 | deprecate `FP.Float` | v4.36.0-rc1 | mixed (removals + deprecations + docstrings) | 1 | 19 deprecations and the module; one derived `Inhabited` instance removed outright |

Not recorded: #45354 (fix docstring backticks) — its merge base is a bors-batch intermediate
with 2,636 files missing from the cache.

### A real miss: #38489 and its follow-up #45070

#38489 generalised some `ENNReal` lemmas and, along the way, shuffled two names: the old
`ENNReal.tsum_biUnion` (a union over `Set.univ`) became `ENNReal.tsum_iUnion`, and the old
`ENNReal.tsum_biUnion'` (a union over a set `S`) took over the name `ENNReal.tsum_biUnion`.
No deprecated alias was left for `tsum_biUnion'`. It merged, and #45070 added the alias a
few days later, saying "The rename in #38489 omitted this alias."

Today's declarations diff for #38489 shows `-ENNReal.tsum_biUnion'` among 47 `+` lines, and
nothing at all about `ENNReal.tsum_biUnion`, whose name survived. The classified delta puts
two items in the warning box:

* `ENNReal.tsum_biUnion'`: renamed onto `ENNReal.tsum_biUnion`, which used to state something
  else, with no deprecated alias left behind;
* `ENNReal.tsum_biUnion`: now states something else; its old statement moved to
  `ENNReal.tsum_iUnion` (with the statement diff).

It also notes that the PR's two other deprecations are dated 163 days before the merge. The
pairing comes from `same_statement`: a removed name is matched against the *head* statement
of names that survived but changed (T4), and a changed name's *base* statement against the
new names. For #45070, a name that is new at the merge base but arrives already deprecated
is classed as a deprecation, not an addition, so the fix reads as `deprecations`.

### Moves rename universes, and that broke both hashes

#45302 moved `LinearMap.pi` and `LinearMap.proj` into a file that declares its variables with
`Type*`, so `Type u`, `Type w`, `Type x`, `Type i` became `Type u_1` … `Type u_7`. Thirteen
statements then compared as changed although they pretty-print identically up to universe
names. Two causes, both cosmetic:

* the structural hash numbered universe parameters by their *declared* order, which `Type*`
  does not preserve; it now numbers them by first appearance in the type;
* Lean orders the arguments of a universe `max` by parameter *name* when it normalises a
  level, so `max x i` became `max u_5 u_7` with the arguments swapped. The hash now treats a
  nest of `max`es as the multiset of its arguments (`max` is associative and commutative;
  `imax` is not and keeps its order).

`semantic_hash` canonicalises universe names but not `max` order, so its hashes moved for
the same declarations. That is worth reporting upstream. Meanwhile `compareApi.py` reports a
proof change only where `semhash` agrees that the statement is unchanged.

### Attributes without `loadExts`

`loadExts := true` costs +55 s on `Mathlib` (*Cost at library scale*), and the attribute
probes and translation maps were most of the reason for it. But an extension's state is only a
fold of per-module entries, and the import stores those entries whatever `loadExts` says: in
v4.36.0-rc1, `finalizeImport` calls `setImportedEntries` unconditionally, and the flag gates
only `finalizePersistentExtensions`, which runs the import hooks. So
`apiFingerprint.lean --entries` imports with `loadExts := false` and builds only what it reads:

* matcher info, cross-module reducibility and both translation maps are plain maps. Their own
  import hooks run one at a time (`loadExt`), so Lean's accessors work unchanged;
* the simp sets, instances and `ext` are discrimination trees, the expensive part of the full
  import, and nothing reads the trees. Their entries are folded into name sets instead.

Checked 2026-10-31 in `.worktrees/api-probe` at `91cc66b80f7` (v4.36.0-rc1), the head of #44425:

| compared with the full import | rows | result |
|---|---|---|
| the #44425 head modules, against `data/fixtures/44425.head.jsonl` | 195 declarations, 2 modules | identical on every field except `s` |
| all 603 Mathlib modules in those modules' import cone | 34,244 declarations, 603 modules | byte-identical |
| `entriesCheck/`: the cases the cone lacks | 41 rows | byte-identical |

The cone exercised 26,833 `simp` lemmas, 3 `simp ←`, 701 `norm_cast`/`push_cast`, 12,488
instances, 149 `ext` and 10,014 translations, but no reducibility set from another module:
Lean refuses that without `set_option allowUnsafeReducibility true`. `entriesCheck/` covers it,
along with `simp ←` added in a later module, `attribute [-simp]` (not persisted), a second
instance priority, `scoped` attributes and a realised `match_1.congr_eq_1`.

Two fields broke on the way and are now handled: `rs` for `…match_1.congr_eq_N` (8 rows),
because `isReservedName` asks the matcher-info extension; and cross-module reducibility. Both
matter for the cheap tier, which reads `rs` too.

What `--entries` cannot do, so the dumper rejects the combination:

* `--pp`. Without the delaborator and notation state, `ppExpr` prints `Eq a b` and `Nat` for
  `a = b` and `ℕ`; 142 of the fixture's 195 types differed. The T2/T3 screens need the full
  import.
* `--attrs-out`. The imported modules' `initialize` blocks run only inside
  `finalizePersistentExtensions` (`runInitAttrs`), so attributes they register (Aesop rule
  sets, `register_simp_attr` simp sets, …) are missing: 187 listed against 317. The
  unclassified-attribute meta-check needs the full import, but could run on master only. The
  same is why everything `--entries` reads must come from the dumper's own imports, whose
  initializers did run: Lean core, `Mathlib.Tactic.ToDual`/`ToAdditive` and Batteries' `alias`.

Not yet measured: what `--entries` saves. The `loadExt` hooks are small maps; the folds replace
the simp and instance discrimination trees.

`scoped` attributes are invisible in both modes, so making an instance `scoped` reads as losing
`instance`. That is the behaviour the fixtures were recorded with, and a decision for later.

### Phase 2 next steps

1. **Show it to contributors** (`demo/`) and collect which classes they want flagged, which
   they want hidden, and how loud the warning box should be. Instance renames (#45301) are
   the first open question: flagged now, worded as a decision rather than a violation.
2. **The cheap tier first.** Removal annotations and both deprecation shapes need only name,
   module, `dep`, `al`, `rs`, the module rows and a type hash, none of which needs
   `loadExts := true`. Adding them to `dumpReasonableDecls.lean` would ship the most-used
   part without the fingerprint's 3x cost. Measure that pass on all of `Mathlib`. With
   `--entries` (*Attributes without `loadExts`*), attributes and translation provenance can
   join it; only `--pp` still needs the full import. Measure `--entries` on all of `Mathlib`
   against the full import, field by field.
3. **`semhash` in CI.** One extra executable built per toolchain, about 20 s on `Mathlib`. A
   `--statement` option upstream in `semantic_hash`'s own `export` would remove the wrapper.
4. **More fixtures**, on toolchains not yet installed: the v4.36.0-rc2 renames and
   deprecations (#44887 across 28 files, #43856, #45098, #44956, #44840), one of the big
   monthly deletions (#44240 on v4.35.0-rc4, #44903 on v4.35.0), and generalisation PRs
   (#45244, #44829) to see how far T4 should be split into "backwards compatible" or not
   (phase 1's re-elaboration route).
5. **Wire into the comment**: `renderDelta.py` in place of `declsDiff.render_override`,
   behind a label first, as phase 1's step 7 proposed.

## Next steps for phase 1, roughly in order

1. ~~**Measure `loadExts := true` on the full `Mathlib` environment.**~~ Done 2026-08-31; see
   *Cost at library scale*. The architecture holds: ~8 min and a 9.7 MB artifact, or ~13 min
   and 20.3 MB with `--pp`, against 169 s today. Pretty-printed types do **not** need to be
   fetched on demand.
2. **Continue the sweep past v4.33.0-rc2.** The 8 commits on that toolchain are done (*The
   sweep*): 2 pass, and four new difference classes came out of the six failures. The next
   8 need `v4.30.0-rc2` and `v4.29.0`, both installed, but **the dumper has never been
   compiled against either** — Lean core API drift (`importModules`, `getAttributeNames`,
   `declRangeExt`, `Meta.Ext.extExtension`) is the risk, and finding out costs one worktree
   and one run. The remaining 44 need 12 more toolchains at ~2 GB each. Note the spread: the 60 commits
   span **15 distinct toolchains** (11 on v4.30.0-rc1, 10 on v4.29.0-rc6, 8 on v4.33.0-rc2),
   so a full sweep means 15 toolchain installs and 120 builds. The 12 commits on 4.33.x are
   the cheap first slice. The `Mathlib/Tactic/Translate/*` layout is stable across all 60,
   so only Lean core API drift threatens the dumper.
3. **Pick the T2/T3 mechanism.** The sweep sharpened this: T2 carries 69 of the 93 benign
   differences, and class 4 above shows the pretty-print screen breaks as soon as any other
   cosmetic difference co-occurs. That argues for re-elaboration as the primary mechanism
   rather than the escalation path. Ship pretty-print screening and escalate the residue to
   re-elaboration. The cost measurement settles the part that was in doubt: `--pp` fits in the
   artifact at 20.3 MB gzipped, so both sides of a comparison have pretty-printed types
   without re-running the base build.
4. **Triage `data/unchecked-attrs.txt`** into API-relevant and irrelevant, and add the
   meta-check that fails on unclassified new attributes.
5. **Land first-class provenance in mathlib** (a `generatedBy` extension in
   `Mathlib/Tactic/Translate/Core.lean`) instead of depending on the range coincidence. Useful
   to linters and doc tooling independently.
6. **Add a `sorryAx` / axiom-dependency column.** Cheap, and the one remaining thing a green
   build plus an unchanged API does not rule out.
7. **Ship as a comment first, not a gate.** Trigger on a label or a PR-body marker; let it run
   over live traffic for a few weeks before deciding which shapes are trustworthy enough to
   gate on.

## Picking this up fresh

**Shipping, as of 2026-11-01:** step 1 of `CI_INTEGRATION.md`'s *Rollout* is implemented on
mathlib-ci branch `api-fingerprint/api-jsonl` and mathlib4 branch `ci/api-jsonl`, unpushed
and awaiting review. Start from `CI_INTEGRATION.md`, *Handoff: step 1*.

**Attributes without `loadExts`, as of 2026-10-31** (`92e1c35`):

* **Done.** `apiFingerprint.lean --entries`, checked byte-identical against the full import
  on 34,244 declarations and on `entriesCheck/`; see *Attributes without `loadExts`*. Also
  `CI_INTEGRATION.md` revised: where the dump really runs (`post_steps`, not the build job)
  and a proposed order of work (*Rollout*).
* **The obvious next move** is to measure, which was deferred because the machine was busy:
  `--entries` against the full import on all of `Mathlib`, ideally on a GitHub-hosted runner,
  since `post_steps` runs on one with a 30-minute timeout. Also time the walk field by field;
  nobody knows how its 388 s split.
* **Watch out for**: anything `--entries` reads must be registered by the dumper's own
  imports, because imported modules' `initialize` blocks do not run without `loadExts`. A new
  probe on an extension from elsewhere reads as empty, silently: run `entriesCheck/check.sh`
  and watch the `entries:` counts on stderr.

**Phase 2, as of 2026-10-29** (`1e4d08f` … on `prototype/api-fingerprint`):

* **Done.** Change classes and shapes (`compareApi.py`), the Markdown section
  (`renderDelta.py`), rename-invariant and proof hashes (`semhash/`), 14 real PRs recorded in
  `data/fixtures/` and pinned by tests (89 in `tests/api_fingerprint/`), and a side-by-side
  demo of today's section against the proposed one:
  <https://claude.ai/artifact/CLUfszpbfj4DXUTxaHkwAi> (private until shared; rebuild it with
  `demo/buildDemo.py OUT.html`).
* **Environment.** `~/.elan` has v4.29.0, v4.33.0-rc2, v4.34.1, v4.35.0-rc3, v4.36.0-rc1.
  The worktree `mathlib4/.worktrees/api-probe` is detached at `91cc66b80f7` on v4.36.0-rc1,
  holding 5.9 GB of build output; `runPR.sh` reuses it, and `git worktree remove --force`
  reclaims it. Phase 1's `dedup-probe` worktree no longer exists. `semhash` builds live in a
  scratch directory: rebuild with `semhash/build.sh TOOLCHAIN DEST`.
* **To record a PR**: `SEMHASH=…/bin/semhash runPR.sh WORKTREE OUTDIR SHA LABEL`, copy the four
  `.jsonl` files into `data/fixtures/`, add a row to `index.tsv`, run `regenFixtures.sh`.
* **The obvious next move** is *Phase 2 next steps* item 1: show the demo and find out which
  classes contributors want flagged.
* **Watch out for**: bors-batch intermediates (not in the cache; `runPR.sh` skips them unless
  `ALLOW_BUILD=1`); running `semhash` outside a Lake project (elan cannot resolve `lean`);
  `ConstantInfo.value?` hiding theorem proofs unless `allowOpaque := true`; and editing
  `runPR.sh` while a batch is running it (bash reads scripts as it goes).

**Phase 1, as of 2026-08-31**, after `dc5d7f5`, `ccf67db` and `a386e9c`:

* **Done.** Step 1 (cost at library scale) and the v4.33.0-rc2 slice of step 2 (*The sweep*).
* **The obvious next move** there was step 2's next slice: the 7 commits on v4.30.0-rc2 (plus 1
  on v4.29.0), which would first tell you whether `apiFingerprint.lean` compiles on an older
  core.
* **Not yet done and cheap:** the ~46 s prologue in `collect` (almost certainly
  `env.constants.toList` materialising ~500k pairs — about 10% of the walk), and an axiom /
  `sorryAx` column (step 6).
* **Watch out for** the two silent failures in finding 5 after any toolchain change, and do not
  pipe the dumper's progress output through `grep` — it block-buffers to a non-terminal and a
  working run looks hung.

## Session context worth keeping

- Test commits and their toolchains: #42362 = `7bd8067d23d8` (base `df0e56f998c`), #40040 =
  `d390e9b73ccc` (base `1f5dc56d5f6`); all four on `leanprover/lean4:v4.33.0-rc2`.
- `Mathlib.Order.Bounds.Basic` is a good probe module: small import cone (157 cached modules,
  407 build jobs), and it uses `to_dual`, `@[simp]`, `(attr := simp)` and `to_dual none`.
- The CI hook points: `.github/workflows/build_template.yml` (the dump step, in the
  `post_steps` job: ~line 1034 at mathlib4 `70078b363d0`) and
  `.github/workflows/decls-diff.yml` (base-artifact lookup, comment patching) in mathlib4;
  `scripts/pr_summary/dumpReasonableDecls.lean`, `declsDiff.py`,
  `.github/actions/decls-diff/action.yml` here.
- `@[to_dual none]` and `@[to_dual self (reorder := …)]` add no declaration at all — they are
  pure metadata, and the API delta correctly ignores them.
- Re-validated 2026-08-31 on v4.34.0-rc2: the dumper runs unmodified, and re-running it on
  v4.33.0-rc2 reproduces `data/42362-head.jsonl` byte for byte. Both are worth repeating after
  a toolchain bump, since the two things most likely to break — `loadExts` and the declaration
  ranges behind `generatedHeuristic` — fail *silently*, as an empty translation map and an
  all-`false` generated flag rather than an error. For `--entries`, `entriesCheck/check.sh`
  covers the first: it fails if the two modes disagree.
- Working in the `api-probe` worktree without disturbing it: `lake build --no-build MOD …`
  says whether the oleans present match the checkout, without building; `lean -R DIR -o
  DIR/M.olean DIR/M.lean` with `DIR` prepended to `lake env`'s `LEAN_PATH` compiles a scratch
  module outside the tree (what `entriesCheck/check.sh` does). `nice` is refused in the
  Claude Code sandbox.
- The dump writes nothing until it finishes, so `collect` logs progress every 25k
  declarations to stderr. Do not pipe that through `grep` when watching a run: grep
  block-buffers to a non-terminal and the progress disappears, which makes a working run
  look hung.
