# API fingerprints: can CI verify that a PR only replaced duplication with `@[to_dual]`?

Prototype + findings from a feasibility session (2026-08-13). **Nothing here is production
code.** The goal was to establish whether a CI check could mechanically confirm that a PR
does nothing but delete hand-written additive/dual duplicates and add `@[to_additive]` /
`@[to_dual]` tags to their originals — and, if so, what the architecture should be.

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
| `apiFingerprint.lean` | the dumper. Emits one JSON line per declaration: kind, normalised type hash, value hash, docstring hash, curated attribute set, `protected`, translation provenance, generated-flag, module, and optionally the pretty-printed type. |
| `compareApi.py` | the comparator. Diffs two dumps, classifies statement differences into tiers T1–T4, prints a report, exits non-zero unless the delta is a pure de-duplication. |
| `probeExtensions.lean` | reproduces the two implementation gotchas below (`loadExts`, declaration ranges). Run it first if anything looks empty. |
| `importProbe.lean` | times `loadExts := false` against `true` on a whole environment — the one cost the fingerprint dump adds to the existing CI step. |
| `classifyDiffs.py` | a **negative result**: line-level classification of `git diff` output. Kept so nobody re-derives it. |
| `data/*.jsonl` | dumps for both sides of the two commits tested. |
| `data/unchecked-attrs.txt` | the 352 registered attributes `probeAttrs` does *not* check, over all of `Mathlib`. |
| `data/candidate-commits.txt` | 60 historical "use `to_dual` / `to_additive`" commits, for a larger run. |

If this becomes production code, `apiFingerprint.lean` belongs next to
`dumpReasonableDecls.lean` in `scripts/pr_summary/` — ideally merged into it, since both
walk every constant once — and `compareApi.py` next to `declsDiff.py`.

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
  and the instance table all read as empty (finding 5).
* **`--pp` can ship in the artifact.** This was the doubt: pretty-printed types were
  expected to force a fetch-on-demand design. They cost 2.3x the raw bytes but only
  **20.3 MB gzipped**, and pretty-printing merely doubles the walk instead of dominating it.
  That matters because the T2 screen needs pretty-printed types on *both* sides, so having
  them in the artifact removes the need to re-run the base side at all.
* **The walk is ~1.1 ms per declaration** (2.0 ms with `--pp`), with no pathological tail:
  42 declarations of 352,230 exceeded 250 ms (48 with `--pp`), worst
  `SheafOfModules.Presentation.map_relations_I` at 4.65 s. The naive un-memoised hasher is therefore *not* a scaling problem in practice,
  contrary to what its own caveat suggests.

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
  ranges, `deprecated`, reducibility), so a half-broken dump looks plausible. Use
  `importModules … (loadExts := true)` and forgo `freeRegions`.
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

Fewer PRs will pass than the commit titles suggest. Real "use `to_dual`" PRs routinely bundle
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

## Next steps, roughly in order

1. ~~**Measure `loadExts := true` on the full `Mathlib` environment.**~~ Done 2026-08-31; see
   *Cost at library scale*. The architecture holds: ~8 min and a 9.7 MB artifact, or ~13 min
   and 20.3 MB with `--pp`, against 169 s today. Pretty-printed types do **not** need to be
   fetched on demand.
2. **Run the comparison over the 60 commits in `data/candidate-commits.txt`** to get a real
   pass rate and, more usefully, a real catalogue of difference classes. Two commits produced
   two distinct classes; there are certainly more. Note the toolchain spread: the 60 commits
   span **15 distinct toolchains** (11 on v4.30.0-rc1, 10 on v4.29.0-rc6, 8 on v4.33.0-rc2),
   so a full sweep means 15 toolchain installs and 120 builds. The 12 commits on 4.33.x are
   the cheap first slice. The `Mathlib/Tactic/Translate/*` layout is stable across all 60,
   so only Lean core API drift threatens the dumper.
3. **Pick the T2/T3 mechanism.** Ship pretty-print screening and escalate only the residue to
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

## Session context worth keeping

- Test commits and their toolchains: #42362 = `7bd8067d23d8` (base `df0e56f998c`), #40040 =
  `d390e9b73ccc` (base `1f5dc56d5f6`); all four on `leanprover/lean4:v4.33.0-rc2`.
- `Mathlib.Order.Bounds.Basic` is a good probe module: small import cone (157 cached modules,
  407 build jobs), and it uses `to_dual`, `@[simp]`, `(attr := simp)` and `to_dual none`.
- The CI hook points: `.github/workflows/build_template.yml` (the dump step, ~line 830) and
  `.github/workflows/decls-diff.yml` (base-artifact lookup, comment patching) in mathlib4;
  `scripts/pr_summary/dumpReasonableDecls.lean`, `declsDiff.py`,
  `.github/actions/decls-diff/action.yml` here.
- `@[to_dual none]` and `@[to_dual self (reorder := …)]` add no declaration at all — they are
  pure metadata, and the API delta correctly ignores them.
- Re-validated 2026-08-31 on v4.34.0-rc2: the dumper runs unmodified, and re-running it on
  v4.33.0-rc2 reproduces `data/42362-head.jsonl` byte for byte. Both are worth repeating after
  a toolchain bump, since the two things most likely to break — `loadExts` and the declaration
  ranges behind `generatedHeuristic` — fail *silently*, as an empty translation map and an
  all-`false` generated flag rather than an error.
- The dump writes nothing until it finishes, so `collect` logs progress every 25k
  declarations to stderr. Do not pipe that through `grep` when watching a run: grep
  block-buffers to a non-terminal and the progress disappears, which makes a working run
  look hung.
