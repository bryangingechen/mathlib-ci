# API fingerprints: findings

The experiment's record: what was measured, on which commits, and what it showed. How the
prototype works now is in `DESIGN.md`; the plan is in `PLAN.md`. The experiment ran
in three phases:

1. **The `to_dual` question** (2026-08-13 to 08-31). Could a CI check mechanically confirm
   that a PR does nothing but delete hand-written additive/dual duplicates and add
   `@[to_additive]` / `@[to_dual]` tags to their originals? Written up, with the reasoning:
   <https://claude.ai/code/artifact/c2d166a8-6284-4f76-930a-1675145e2677>.
2. **Shapes beyond `to_dual`** (from 2026-10-29). Use the same comparison to classify every
   PR's API changes in the PR-summary comment.
3. **From the base's oleans** (from 2026-11-27). Grade statements, and then read every field,
   from the merge base's oleans in the head's environment, in place of comparing two dumps; and
   the first steps of the Lean tool that does so.

Measurements of phases 1 and 2, of cost and of `--entries`, are collected at the end.

Each section is dated, and cites the other documents as they were when it was written. Before
2026-12-02, `ARCHITECTURE.md`, `CI_INTEGRATION.md`, `OLEAN_PLAN.md` and `STATUS.md`'s numbered
items mean those files at commit `f2f152d` (`HISTORY.md`).

## Phase 1: can CI confirm a `to_dual` de-duplication?

### The answer

Feasible, and the expensive part already existed. Every mathlib master build already
uploads a dump of declaration names, and `decls-diff.yml` already locates the merge base's
copy. Widening that dump to a per-declaration fingerprint turns the question into a
comparison of two files, with no second build and no new plumbing. (The cost first measured
for that widening, about 3x the dump step, assumed `loadExts := true`. `--entries` has since
removed that need for everything but pretty-printed types.)

What needed deciding was not the pipeline but **when two statements count as the same**.
Structural hashing alone fails on both commits tested, for two different and entirely benign
reasons. With a tier ladder (`DESIGN.md`, *Statement tiers*), both pass.

### Two commits, end to end

Two merged commits, both single-file changes to `Mathlib/Order/Bounds/Basic.lean`. All four
dumps are in `data/`.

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
surface stayed the same size. That is what a successful de-duplication looks like.

The two benign differences:

* **Generated duals swap argument roles (T3).** All 14 statement changes in #42362 are this:
  `bddBelow_Icc` binds `a` and `b` in opposite roles afterwards. Positional use is unaffected
  and the library compiles, but named arguments and `@`-explicit uses now mean something
  different. This is invisible in `git diff`, because the old lemma was deleted, not edited.
  It is also invisible to the name-only declarations diff, because the name survived. It is
  the single best argument for building the check at all.
* **Instance paths differ constantly and mean nothing (T2).** The one statement change in
  #40040 pretty-prints identically on both sides: `LE` is reached from `LinearOrder` through
  `SemilatticeInf` on one side and `SemilatticeSup` on the other. Any structural hash, this
  one or `semantic_hash`'s, flags it. Since `to_dual` systematically rebuilds instance chains
  through the dual side of every lattice structure, a definitional-equality fallback is
  mandatory, not a refinement.

`DESIGN.md` shows both differences side by side.

### The sweep: 8 commits, 2 pass

`data/candidate-commits.txt` lists 60 historical "use `to_dual` / `to_additive`" commits.
`data/sweep-433/` holds the 8 that run on v4.33.0-rc2, each dumped and compared on both sides.
The columns are declaration counts from `summarize.py`.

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

**A 25% pass rate, and the failures are real.** Of the 104 T4s across the eight commits,
folding `≥`/`>` onto `≤`/`<` explains 4, and a consistent renaming of bound variables
explains 1. The other **100 are genuine statement changes**. The low yield is not tool noise.

**T2 is the dominant benign class.** There are 69 instance-path differences across the eight,
concentrated in the two lattice commits (27 and 25, in commits touching two and three
modules). Together with T3 that is 93 benign differences, 69 of them T2.

Four difference classes that the first two commits did not show:

1. **A dual statement under a surviving name.** In #41015, `equivHomsetRightOfNatIso` went
   from `{G G' : Functor D C} → (X ⟶ G.obj Y) ≃ …` to `{F F' : Functor C D} → (Y ⟶ F.obj X) ≃ …`.
   That is not a binder permutation but a different theorem under the same name. It is
   invisible to the name-only diff *and* out of reach of the T3 screen. This is the best
   argument for the check.
2. **Definition bodies rebuilt through the dual.** #41558's only blockers are
   `WithBot.WithTop.completeLattice` and `instCompleteLatticeWithBot`: identical statements,
   different bodies. For a structure instance rebuilt by `to_dual` that is typically defeq and
   harmless; for a `def` it can matter.
3. **`≥`/`>` rewritten as `≤`/`<` with swapped arguments**, e.g. `x1 ≥ x2` becoming `x2 ≤ x1`.
   This is benign and invisible to every current tier, but rarer than expected: 4 of 104.
4. **Cosmetic differences that defeat the T2 screen.** One statement in #37751 differs only by
   an instance path *and* a binder renamed `u` → `l`. Either alone is handled; together they
   fall through to T4, because T2 demands exact pretty-print equality. The screen breaks as
   soon as any other cosmetic difference co-occurs with the one it targets. That argues for
   re-elaboration over more textual normalisation.

### Reality check on yield

Fewer PRs pass than the commit titles suggest. Real "use `to_dual`" PRs routinely bundle
unrelated refactoring. #41792 touches ten files and deletes five public declarations outright
(`Opens.frameMinimalAxioms`, `Closeds.coframeMinimalAxioms`,
`Subgraph.completelyDistribLatticeMinimalAxioms` and two more). It also removes six arguments
from `completelyDistribLatticeMinimalAxioms`. Nothing should pass that.

That is fine, and arguably the point: the check separates the mechanically verifiable subset
from the rest, instead of asking reviewers to tell them apart by eye. A *failing* verdict is
still worth posting, because a classified list of what changed in the API is better review
material than the diff.

### Docstrings are lost by construction

Neither `to_additive` nor `to_dual` synthesises a docstring for what it generates. The target
gets one only if it is written inside the attribute (`@[to_additive /-- … -/]`) or, for
aliases, via `copyAliasAttribute`. There is no linter for "source documented, target not".

So every de-duplication PR that deletes a documented copy drops that documentation. A whole
run of clean-up PRs does nothing else: #41638, #41639, #41641, #41643, #41645 and #41647.
Phase 2's #44647 did it again. The policy choice is in `CI_INTEGRATION.md`, *Open questions*.

### Attributes have no generic read-back

The curated probe list (`DESIGN.md`, *Attributes*) leaves **352** registered attributes
unchecked over all of `Mathlib`. Earlier drafts recorded 292, measured on the small import cone
the prototype was first run on. The set also drifts on its own. The v4.33.0-rc2 → v4.34.0-rc2
bump removed `bv_normalize_proc` and `bvNormalizeProcBuiltinAttr`, and added
`package_code_quality_check`. Three changes in one toolchain bump suggest a meta-check should
warn by default rather than fail.

### Line-level diff classification does not work

`classifyDiffs.py` sorts the added lines of a `git diff` into attribute, dictionary, structural
and other, and calls a commit "pure" when nothing lands in *other*. Over the 60 candidate
commits it scored **6/60**. Almost all were false negatives, from declarations being re-wrapped
when an attribute is added above them. A syntactic pre-filter has to work on the syntax tree
or not at all. The script is kept as a recorded dead end.

### From `to_dual` to every PR

Nothing in the comparison is specific to translation attributes. What it computes is *what
changed in the public API*. That is the primitive under a family of classifications, each a
small predicate over the delta:

| shape | predicate |
|---|---|
| pure de-duplication via a generating attribute | no name, statement or attribute change; some declarations flipped to generated |
| additions only | nothing existing changed at all: the commonest safe shape |
| proof golf only | names, statements, attributes and docstrings identical; only theorem values differ |
| move or rename | every removal matches an addition by rename-invariant hash; module changed |
| deprecation only | delta confined to `deprecated` and new alias declarations |
| import-only change | empty delta; only `imports.json` moved |

So the delta should be built as a standalone, specified artifact, with rules layered on top,
rather than as a bespoke `to_dual` checker. That became phase 2.

## Phase 2: classifying every PR

The declarations diff in mathlib's PR-summary comment lists `+NAME` / `-NAME` and nothing
else. A `-foo` there might be any of these:

* a deprecation correctly being retired;
* a declaration removed in breach of the deprecation policy;
* a rename;
* an auxiliary lemma that was only ever realised on demand.

A statement that changes under a surviving name does not appear at all.

Recent commit titles give a rough sense of demand. Across 2,839 commits since 2026-07-01,
crude substring matching found: *rename* 75, *deprecat* 66, *docstring* 58, *generali[sz]e*
53, *golf* 51, *to_dual* 40, *split* 26. Deprecation and rename work is at least as common as
the `to_dual` work phase 1 targeted. There is also a monthly series of "delete deprecated
declarations / modules to <month>" PRs that a reviewer currently checks by eye.

Demo: today's section and the proposed one side by side for each fixture below, in
`demo/demo.html` and published at <https://claude.ai/artifact/CLUfszpbfj4DXUTxaHkwAi>.

### The fixtures

Recorded with `runPR.sh` (`DEVELOPING.md`), which dumps only the modules each commit touches.
Each is pinned by tests in `tests/api_fingerprint/`.

| PR | what it is | toolchain | shape | attention | notes |
|---|---|---|---|---|---|
| #38489 | "Generalize ENNReal lemmas" | v4.36.0-rc1 | mixed | 4 | **a real miss, caught**: see below. Two `protected` theorems became plain aliases when deprecated, flagged since 2026-11-06. Also notes two deprecations dated 163 days before the merge, and `ENNReal.tsum_eq_zero` losing `@[simp]` |
| #45070 | "add missing deprecation alias" (the fix for #38489) | v4.36.0-rc1 | deprecations | 0 | restores `ENNReal.tsum_biUnion'` as a deprecated alias |
| #44826 | "rename `coe_int` lemmas to `intCast`" | v4.36.0-rc1 | deprecations | 0 | 8 renames, each old name an alias stating exactly what it did |
| #44239 | "delete deprecated modules to March 2026" | v4.35.0-rc3 | deprecation removal | 0 | 23 modules and the 5 declarations in them, all deprecated 2026-03-01 … 03-31: the title's claim, checked. Today's diff shows 6 names and no modules |
| #44452 | delete old deprecations in `GroupTheory/Nilpotent` | v4.35.0-rc3 | deprecation removal | 0 | 70 removed, all `since` 2026-03-25 |
| #43348 | split off the lower central series | v4.36.0-rc1 | mixed (deprecations + moves + docstrings) | 0 | 54 moves into one new module, one rename with an alias, 11 proofs elaborate differently after the move |
| #45302 | move `LinearMap.proj` and `LinearMap.pi` | v4.36.0-rc1 | mixed (universe reorders + moves + docstrings) | 0 | 15 moves; before the universe fix, 13 spurious statement changes (see below); since 2026-11-10, `pi_comp`'s universes reordered |
| #44647 | "use `to_dual`" in `Limits/Preserves/Basic` | v4.36.0-rc1 | mixed (universe reorders + docstrings + de-duplication) | 1 | 51 declarations now generated; one docstring lost; since 2026-11-10, the generated `reflectsColimits_of_natIso`'s universes reordered |
| #45377 | "remove `simp` and `norm_cast` tags" | v4.36.0-rc1 | attribute changes | 0 | `−simp`, `−norm_cast` (with its `−push_cast`). Today's diff is empty |
| #45118 | golf `IsHamiltonian.connected` | v4.36.0-rc1 | proof changes | 0 | exactly one proof changed |
| #45097 | generalise measurability of `biUnion` | v4.36.0-rc1 | statement changes | 0 | 8 statements generalised from `s : Set β` to `p : β → Prop`; candidates for a "backwards compatible?" tier |
| #45114 | deprecate `freeMonoidCongr_symm_of` | v4.36.0-rc1 | mixed (deprecations + additions) | 0 | a `+typeChanged` deprecation in favour of an existing lemma, plus a new lemma, additive versions included |
| #45301 | deprecate module `PEmptyInstances` | v4.36.0-rc1 | mixed (deprecations + instance renames) | 0 | two named instances renamed without an alias: listed in a section of their own, not flagged (flagged as a decision until 2026-11-03) |
| #44425 | deprecate `FP.Float` | v4.36.0-rc1 | mixed (removals + deprecations + docstrings) | 1 | 19 deprecations and the module; one derived `Inhabited` instance removed outright |

Not recorded: #45354 (fix docstring backticks). Its merge base is a bors-batch intermediate
with 2,636 files missing from the cache. Commits CI never built are generally out of reach:
#44826's head took 18 minutes to compile, and #45354's base would have taken longer.

### A real miss: #38489 and its follow-up #45070

#38489 generalised some `ENNReal` lemmas and, along the way, shuffled two names:

* the old `ENNReal.tsum_biUnion` (a union over `Set.univ`) became `ENNReal.tsum_iUnion`;
* the old `ENNReal.tsum_biUnion'` (a union over a set `S`) took over the name
  `ENNReal.tsum_biUnion`.

No deprecated alias was left for `tsum_biUnion'`. The PR merged, and #45070 added the alias a
few days later, saying "The rename in #38489 omitted this alias."

Today's declarations diff for #38489 shows `-ENNReal.tsum_biUnion'` among 47 `+` lines, and
nothing at all about `ENNReal.tsum_biUnion`, whose name survived. The classified delta puts
two items in the warning box:

* `ENNReal.tsum_biUnion'`: renamed onto `ENNReal.tsum_biUnion`, which used to state something
  else, with no deprecated alias left behind;
* `ENNReal.tsum_biUnion`: now states something else; its old statement moved to
  `ENNReal.tsum_iUnion` (with the statement diff).

Since 2026-11-06 the box also has two more, which went unnoticed:
`Multipliable.tprod_union_disjoint` and its additive form `Summable.tsum_union_disjoint` were
`protected theorem`s, and their deprecated aliases are not `protected`.

It also notes that the PR's two other deprecations are dated 163 days before the merge. For
#45070, the restored alias is a name that is new at the merge base but arrives already
deprecated. It is not an addition, so the fix reads as `deprecations`. Since 2026-11-18 it is
not a name that gained a deprecation either, but a class of its own: "1 new name already
deprecated; nothing else changed".

### Moves rename universes

#45302 moved `LinearMap.pi` and `LinearMap.proj` into a file that declares its variables with
`Type*`. So `Type u`, `Type w`, `Type x` and `Type i` became `Type u_1` … `Type u_7`. Thirteen
statements then compared as changed, although they pretty-print identically up to universe
names. There were two causes, both cosmetic:

* The structural hash numbered universe parameters by their *declared* order, which `Type*`
  does not preserve. It now numbers them by first appearance in the type.
* Lean orders the arguments of a universe `max` by parameter *name* when it normalises a
  level, so `max x i` became `max u_5 u_7` with the arguments swapped. The hash now treats a
  nest of `max`es as the multiset of its arguments.

`semantic_hash` canonicalises universe names but not `max` order, so its hashes moved for the
same declarations. That is worth reporting upstream (*Rollout*, step 4).

#40964 (2026-11-10) found the other half. Writing `TopModuleCat.{v} R` for `TopModuleCat R`
reordered the declared universes of 45 declarations, from `.{u, u_1}` (ring, module) to
`.{v, u}`. Their own `t` did not move, but the `t` or `v` of every declaration that mentions
one did: 89 types and 39 bodies in the PR's modules, and 29 and 11 in four modules downstream
that the PR does not touch. `semantic_hash` moved for the same ones. Two more differ only in
how a level is written, `(max u v) + 1` against `max (u + 1) (v + 1)`. With each constant's
universe arguments hashed in its canonical order, and levels normalised, all of them hash the
same (`data/case-studies/40964/README.md`).

The dumper has done so since 2026-11-10, and records a declaration's declared order as `uo`
when it is not the canonical one, since that is what `foo.{a, b}` binds (`DESIGN.md`,
*Hashing*). Every recording was dumped again. In 17 of the 20, nothing classifies differently.
In #40964 the 128 items became the 45 reorders and the docstring. And two fixtures show a
reorder that nothing had reported, both real:

* **#45302**, the move into a file that uses `Type*`. `LinearMap.pi_comp` declared
  `.{u, w, x, y, i}` by `universe u v w x y`, with `ι : Type x` and `M₃ : Type y`. Under
  `variable {R M M₂ M₃ ι ι' : Type*}`, universes are numbered in binder order, so `M₃`'s now
  comes before `ι`'s, and `pi_comp.{…, c, d, …}` swaps what `c` and `d` bind. The other 14
  moved declarations kept their order.
* **#44647**, a `to_dual` de-duplication. The hand-written `reflectsColimits_of_natIso` said
  `ReflectsColimitsOfSize.{w, w'}`; the generated one translates `reflectsLimits_of_natIso`'s
  `ReflectsLimitsOfSize.{w', w}`. Both declare `.{w', w, …}` from the file's `universe` line,
  so the statement is the same, and `w'` went from its type's second universe to its first.
  Like the binder permutations a generated dual makes (T3), this does not change the
  de-duplication's shape on its own.

`semantic_hash`'s statement hash still moves for the universe reorders of the constants a
type mentions: 89 of #40964's declarations, and 216 of #44647's. The comparator reads it only
when `t` differs, to pass T1s, and to decide that a proof changed under a statement that held,
so this costs nothing at present. It belongs in the same upstream report as the `max` order.

### Case studies: open PRs, on demand

The fixtures are merged commits. `caseStudy.sh` runs any PR as CI would see it, at its newest
commit that built, against its merge base (`DEVELOPING.md`, *Running a case study*). Each case
study has a write-up in `data/case-studies/PR/README.md`, and tests pin what it found.

| PR | what it is | head | shape | attention | notes |
|---|---|---|---|---|---|
| #40964 | "explicitly specify free universes in `TopCat` and friends", 6 modules, open | `1144844` | universe reorders | 0 | **The PR's one review asks for exactly this check: whether writing `TopModuleCat.{v} R` for `TopModuleCat R` de-generalised anything. Nothing did.** As first recorded, the report said 128 changes, none real, and missed the 45 declarations whose universes are now declared in another order. That led to universe arguments hashed in canonical order, `uo`, and `te` for a statement changed only in its universes (`40964-degen` shows three). Now the report is the 45 reorders alone. Dumped with the v4.35 patch |
| #44011 | "remove `set_option`" in `Algebra/Homology/ShortComplex/`, 18 modules, open, on the maintainer queue | `0552d38` | mixed (additions + attribute changes) | 0 | **A tech-debt PR, and the report gets the cause right but cannot show the effect.** It lists all 84 attribute changes, real: 78 definitions made `implicit_reducible`, and `leftHomology` and `cycles` taken back from #45589. The effect, from a probe of the `defeq` tags, which the dumper did not then record: 251 `simps` lemmas that `dsimp` now uses, and none it stopped using, in 40 modules. Now it records them, and the report lists the 251 under their 69 definitions. As first recorded, it also listed 3 "definition bodies changed", a T2 and a move, all noise: renumbered `_proof_n` constants, which the hasher now erases, and a `congr_simp` realised in another module, now listed with the auxiliary declarations |
| #45083 | "lower prio of expensive instance", 1 module, open | `5a3accc` | mixed (binder permutations + attribute changes) | 0 | **CI's Lean diff says "No declaration differences", since every name survives.** The comparison finds 4 instances lowered to priority 90 and 4 `simp` lemmas whose binders were reordered when a shadowing `variable` block was removed. That led to T3r, attribute changes in words, and generated copies listed under their sources |
| #45277 | "remove about 500 `set_option`" in `Algebra/Homology/`, 109 modules, open and unreviewed | `e0fb59d` | mixed (removals + statement changes + additions + attribute changes + docstrings + instance renames) | 1 | **#44011's sequel, and the report finds the API changes its description does not mention**: a class field restated, a hypothesis dropped from two lemmas, an instance folded into another and one named, `HomotopyCategory` made reducible, 12 definitions rewritten. 21 of the 24 statements changed are generated, with no line of the diff on them: 7 `_assoc` lemmas that `@[reassoc]` now reassociates and 5 `simps` lemmas, each from an attribute elsewhere or an option removed, and the 9 copies and Lean-made names of the 3 written ones. The one item, `instQuiverArrow`, needs no deprecation. Steps 2a and 2b hold back all 24, as #45097's 8. It showed a bug, since fixed, a `dsimp` lemma named after a generated copy dropped, and two things that read badly: Lean's names for a class listed one by one, since folded under the field they changed with, and the one unusual reducibility change hidden among 188, since shown first, the attribute class listed by note and the 188 counted by module. First recorded at `4f2c299`; the merge of master at `e0fb59d` changed none of the PR's files, and the report only by two proofs, whose `set_option` master had removed |
| #46072 | "remove redundant 'by exact'", a `sed` over 146 modules, 179 hunks, in bors staging | `51dc6ac` | attribute changes | 0 | **A proof chore, and the one change in it that is not style.** `LaurentSeries.derivative_apply` went from `by exact rfl` to `rfl`, and Lean tags a theorem written `:= rfl` `@[defeq]` by its syntax, so `dsimp` now uses it, with the same proof term. That is all steps 2a and 2b report. Of 161 theorems' proofs edited, 1 is another term; of the 6 "proofs changed", the other 5 are `semhash` noise: five definitions whose proof fields went from tactic to term have `_proof_n` stating the cited lemma's statement instead of the field's, which moves `pi`, and with it `st` or `pf` for 44 names. The dumper's `t` and `v`, which erase proofs, moved for none |
| #45526 | "remove straightforward redundant theorem hypotheses", 126 modules, merged (`a2f96aabcf7`) | `1cd672e` | mixed (statement changes + deprecations) | 3 | **363 of its 364 statements are the old ones less some binders or hypotheses, and the report could say so.** 342 lose only instance or implicit arguments (`SMulCommClass` 87, `HasPullback` 62, …), 21 an explicit argument or hypothesis that a caller passing it by position must drop. The one that is not, `HomologicalComplex.instHasTensorXTensorUnit_1`, now assumes `Additive` where it assumed `PreservesColimit (Functor.empty C)`, which `Additive` implies: the section's variable went and the file's took its place. The review, which read every file by hand, did not mention it, and the comment lists it as a name among 40 of 364. The three items are renames whose new names drop a hypothesis, so their aliases do not keep the old statements. Steps 2a and 2b hold back every statement and the three flags, and their headline said "nothing else changed"; since 2026-11-18 it adds "(statements and definition bodies are not compared)" |
| #45536 | "rename `nnnorm` -> `nnNorm`", 174 modules, merged as `c58c2001591` | `2b37ec6` | mixed (deprecations + alias changes + docstrings + instance renames) | 0 | **24 items at `b30694d`, then 16 at `c2a115f` and 9 at `72bf0a4`: all real but two named instances, now listed rather than flagged, and all since fixed.** The last 9, from this report: 2 additive aliases under names that never existed, and 7 aliases that resolved past a `protected` target, which no diff of names shows. `72bf0a4` is kept recorded too (`45536-72bf0a4`) |
| #45667 | "improve metadata handling in a dozen tactics", 12 modules, open, from a fork | `4d26ba5` | statement changes | 0 | **The first PR whose every change is tactic code: the report lists 11 of its 16 changed functions, each real, and nothing else.** The other 5 are recursive `partial def`s, which Lean adds as an `opaque` whose value is an inhabitant, with the code in an internal `_unsafe_rec`, so no field sees them; 18 of the 30 `partial def`s in the 12 modules are such. All 16 are `meta`, which no definition outside `meta` may use, so the shape's name, "statement changes", says what the PR does not do; a class of its own for `meta` bodies is proposed. 6 callers' `pi` moved with `t` and `v` held, rightly not listed. Pruned to definitions, its dumps hold no theorem, and the 2a and 2b headline claimed proofs compared, vacuously; fixed (`95ca14c`). Steps 2a and 2b: no API change |
| #45735 | "rename `enorm` to `eNorm`", 145 modules, merged as `cdb2d388bcd` | `8624772` | mixed (deprecations + docstrings) | 0 | **The follow-up to #45536. At `9b01678`, before any review, 35 items, all real**, 22 of them from two bugs in mathlib's `add_deprecations.sh`. The author fixed them from the posted reports: 7 left at `d5a0234`, none at `8624772`. Two slips the report only noted were never shown, being past a class's first 40 items; noted items now come first. `9b01678` is kept recorded too (`45735-9b01678`) |
| #45788 | "rename `nndist` to `nnDist`", 64 modules, open, from a fork | `8c0fc72` | mixed (deprecations + docstrings) | 1 | **The author's third rename, and one item on the first recording, real: `UniformContinuous.nndist`'s alias dropped `protected`**, where its two neighbours kept it; #45536's first recording had 24 items, #45735's 35. The warning's suggested line, written for an alias inside its namespace, is an error where this one is, at the root under its full name; since 2026-11-20 the warning says "write `protected` before `alias`", right in both places. 174 deprecations, all stating the old statement, and no chain. The root `nndist` the library writes is an `export` alias of the field, which no dump sees: the PR keeps it, rightly, and had it not, no row would differ. `Mathlib` has 384 such aliases |
| #45865 | "rename lemmas about Subtype.val using subtypeVal", 203 modules, open and approved | `63b3dea` | mixed (deprecations + docstrings) | 1 | **At `97d82f1` the one item was the one a diff of names cannot show: a deprecated alias that dropped `protected`, not mentioned in the review.** Posted on the PR, a reviewer wrote it as a suggestion and the author applied it (`be30f53`). At `63b3dea` the one item is the last deprecation's `since`, a day after it was written; until 2026-11-12 it was hidden behind noise, an alias's generated docstring read as one not carried over. 76 deprecations, all T1, since no statement mentions a renamed lemma, so steps 2 and 3 flag what step 4 does. The PR's other mistakes were removed names, which CI's diff showed. Both earlier commits are kept recorded (`45865-dd66210`, `45865-e9b576f`) |
| #46064 | "change the definition of `MemLp` to use the inhomogeneous norm", 48 modules, open, from a fork | `b1a7aaf` | mixed (statement changes + binder permutations + deprecations + additions + docstrings) | 4 | **A core definition changed, and every flag is real; three are invisible to a diff of names**: `isFiniteMeasure` reused for a new lemma, its old statement moved to `ae_isFiniteMeasure` (flagged from 2b, #38489's rule), and three aliases whose targets state something else, since each old statement is false at `p = 0`. Not flagged: an alias under a name that never existed, the first try at one of them, one namespace too high; since 2026-11-18 the pairing by last component notes it, and with every field nothing else in the recordings. Of 37 statements, 19 only drop `p ≠ 0`, and 13 gain a hypothesis, 5 of those also making an argument implicit; the comment's 10 diffs mostly go to the 19. `semhash` moved for 1,245 declarations that mention `MemLp`, `Lp` or the integral, and the guard on `st` keeps all of them out; 36 of 50 proofs changed are untouched, proved through `memLp_one_iff_integrable`. At `4293ee9` the one more item was a removal that CI's names diff showed and the next commit fixed; kept recorded too (`46064-4293ee9`) |
| #46167 | "bump toolchain to v4.37.0-rc1", 31 modules, merged as `31ce06eaadf`; each side dumped by its own Lean, without `semhash` | `093debd` | mixed (removals + statement changes + deprecations + additions) | 5 | **The first toolchain bump recorded: 3 of 5 flags real, 2 invisible to any dump of `Mathlib`.** Three `@[simp]` `_map` lemmas are no longer generated (`@[simps!]` → `@[simps! obj]`, since their left-hand sides stopped being in simp normal form), with no deprecation. `Ordering.dthen` and `dthen_eq_then` moved into Lean core, so they are not gone, but core's `dthen_eq_then` takes `{o₁ o₂}` where Mathlib's took them explicitly. The three `_obj` lemmas listed as "made hand-written" are still generated: `g` reads every `simps` lemma made from a projection list as hand-written (705 of 3,036 in #46196's modules). `mkSol`'s body changed with its source, the new Lean's term; 53 auxiliary declarations realised on demand, which the comment's "+54" counts. All of `Mathlib` on a bump, and `semhash` across two toolchains' builds, are unmeasured |
| #46196 | "do not exempt `Subtype` or `Fin` from the numeric projections linter", a sweep of `.1` → `.val` over 1,370 modules, 5,073 hunks, merged as `4dbecbe2ebe` | `a055f0b` | statement changes | 0 | **A sweep that should change no term, and the report finds the 6 declarations where it did, 5 of them under "instance paths".** On `ℕ+` and `𝓞 K`, `.val` resolves to `PNat.val` and `RingOfIntegers.val`, not `Subtype.val`; both are `@[coe]` and print `↑`, so 5 statements are T2s worded as instance-path differences, though they are coercions swapped, which `rw` sees. The first T2s in the recordings that are not instance paths (#45277's 54 and #45526's 21 were); a type hash with instance arguments erased, `ti`, is proposed. `instReprPNat`'s body is the same swap. Of 4 proofs changed, 1 is touched, the effect of `coe_toInteger`'s new statement; 3 are `aesop` proofs no line touched. The linter change itself is in a private declaration, not dumped. Steps 2a and 2b: no API change |
| #46828 | "delete deprecated declarations to May 2026", 518 declarations from 156 modules, open, from a fork; also run by the Lean tool, names only | `362a382` | mixed (removals + statement changes + deprecation removal + docstring changes) | 8 | **A clean-up of deprecations, and the 8 flags are the 8 removals that were never deprecated.** 510 were, all in May 2026. Two are `@[simp]` lemmas of a definition deprecated by `attribute [deprecated]`, which the description names; 6 are lemmas `@[simps!]` made for `Equiv.finsuppUnique` and `AddEquiv.finsuppUnique`, declared `@[simps!, deprecated …]`, which never carried `deprecated` themselves. The 2 definition bodies changed, `Ring.proveLE` and `proveLT`, are noise new to the recordings: `unreachable!`'s panic message holds its source line, and the PR deleted 4 lines above them; with those numbers zeroed the terms are the same. 4 module docstrings lost a deleted block's header. The Lean tool removes the same 518, without telling the 8 apart. Steps 2a and 2b: the 8, without the bodies |
| #46853 | "generalize derivatives of linear maps to TVS", 2 modules, open, from a fork; a reviewer asked for the new diff; also run by the Lean tool, names only | `769b999` | mixed (statement changes + binder permutations) | 0 | **A generalisation CI's diff calls empty, and the report lists the 67 statements it changed, 48 of them with no line of the diff on them.** The PR moves `end TVS` 218 lines down, with the normed section's `variable` lines, so lemmas whose text it leaves alone now assume a topological vector space. Each of the 67 replaces `[NormedAddCommGroup F] [NormedSpace 𝕜 F]` with weaker classes, in three tiers, with the conclusion and explicit arguments as they were: checked here, since the report does not say so. The class for hypotheses removed, proposed from #45526, would take none, since the instances are replaced, not dropped; saying "weaker" needs the head's environment. 1 instance reorder; 10 proofs that use changed lemmas, 6 untouched. The comment's cap leaves `Linear`'s 12, the title's lemmas, as "…and 12 more in 1 other module". The Lean tool, and steps 2a and 2b: nothing, as CI |
| #46082 | "rename `Perm.support` to `supportFinset`", 114 renames in 12 of 23 modules, open, from a fork; also run by the Lean tool, names only | `a62133e` | mixed (deprecations + docstring changes) | 0 | **A rename that passes every deprecation check: 114 aliases, each stating what its old name stated up to the rename, with the 16 `simp`, 1 `defeq` and 14 docstrings carried to the new names.** CI's diff says +115 −1. Ten renames write `⊆` for `≤`, 8 of them `_subset` for `_le` in the name, and are the same term: on `Finset`, `⊆` elaborates to `LE.le`. 2 older aliases re-pointed past the new aliases; 3 docstrings and 4 module docstrings that name `support`. Neither report sees that `IsCycle.commute_iff`'s reworded docstring still cites `support_congr`, now deprecated. The cap hides `Support/Finset/Basic`'s 39 renames, the title's among them, as on #46853. The Lean tool says "Shape: additions. 114 new declarations; nothing existing changed (only names, modules and kinds are compared)" until deprecations are ported; with `--base-commit` it got the base in 17 s (2,175 archives, 119 MB), selected the 23 modified modules and none downstream, and gave the same bytes with `--all-modules`, and as the core's Python. Steps 2a and 2b: the same 123 items |

#45536 is also the first measurement of a large rename at each rollout step. With step 2's
fields, 564 of its 570 deprecated aliases fail the check that the old name still states what
it did, because a renamed constant changes the type hash of every statement that mentions it.
565 items need attention; with step 3's `s`, 53; with step 4's `semhash`, none, which is
right. At `72bf0a4` it was 565, 62 and the 9 real ones.
`CI_INTEGRATION.md`, *Step 2*, raises this for definition bodies and the deprecation check,
and holds both back until step 4 (decided 2026-11-11).

#45735 is the second, and it reads quite differently at step 3. At `9b01678`: 330 items at
step 2 (the 5 real deprecation failures among 300), **38 at step 3** (all 35 real ones, 3
false), 35 at step 4. At `d5a0234`, after the fixes: 324, **11** (all 7 real ones, 4 false), 7.
At `8624772`, with nothing left: 324, **5** (all false), 0. The e-norm is nearly always written
`‖x‖ₑ`, so the pretty-printed statement `s` does not change with the rename. The false ones name the constant outright (`Measurable enorm`) or a renamed
auto-param helper. How much step 3 needs `semhash` depends on whether the renamed constant
hides behind notation.

### Step 2 without the structural hashes

Measured 2026-11-11 with `stepSplit.py`, on every fixture and case study, to decide whether
step 2 could ship in two halves (`CI_INTEGRATION.md`, *Step 2*): 2a without `t`, `te`, `nu`
and `uo`, and 2b with them. Both are modelled with step 2's hold-backs, and set against the
comparison with every field. In the two case studies reviewed item by item, #45536 at
`72bf0a4` and #45735 at `9b01678`, every item that comparison flags was real.

| | every field | 2b | 2a |
|---|---|---|---|
| flagged | 60 | 55 | 51 |
| of those, flagged with every field too | 60 | 53 | 51 |

**2a flags nothing that every field does not, and misses two items more than 2b.** Both miss
7: the aliases that resolve to the wrong declaration (5 in #45536 at `72bf0a4`, 2 in #45735
at `9b01678`), which only `s` or `semhash` can see.

The eighth, which 2a alone misses, is #38489's shuffle. 2b's hold-back would silence it too,
but another new name stating the old statement, hash for hash, is evidence and not noise: a
renamed constant or an instance path does not put it there. So 2b keeps such a statement
(decided 2026-11-15). On the recordings it is the only one, of about 2,750 surviving names
whose `t` and `te` both changed.

The ninth, which 2a alone also misses, is #44425's `FP.instInhabitedRMode`, a derived instance that
disappeared. Without `t`, a removed instance cannot be told from a renamed one, so 2a lists
removed instances rather than flagging them (decided 2026-11-11). Flagged, they were 7 items, 6
of them instances renamed: #45301's `SemigroupPEmpty` and `AddSemigroupPEmpty`, renamed into
another module, and #45536's `ULift.nnnorm` and `NormedField.denselyOrdered_range_nnnorm`, in
both of its recordings. 2b's `t` pairs all but the last, whose type mentions `nnnorm`; those two
are 2b's extra flags. A removed instance beside an added one in the same module would miss
#45301, and the attributes do not tell instances apart: nearly all have `instance:1000` and
`instance_reducible`.

**Pairing deprecated names by target alone** recovers 4 flags: #45735's deprecated aliases
renamed at `9b01678`, `enorm_eq_nnnorm` → `eNorm_eq_nnnorm` and three more. Step 2 also asks
that the two state the same, which needs `t`; without that test they read as deprecated names
removed, flagged only past `--cutoff`. Without it, the pairing changes nothing in any other
recording.

**What 2a words differently, or does not list:**

* 25 of its 27 "removed without a deprecation" are renames without an alias, which 2a cannot
  name. Since 2026-11-15 2a words them all "removed or renamed without a deprecation". #45865 at `dd66210` loses the hint that a new, already deprecated name was the alias
  meant for one.
* On 4 names, its deprecation warning (`protected` dropped, and on one also attributes not
  carried over) is right but not the cause every field finds: an alias that resolves past a
  `protected` target, so "write `protected` before `alias`" fixes half of it. 2b says the
  same.
* Universe reorders need `t`, since canonical positions correspond only where the types agree:
  47 in 3 recordings, 45 of them #40964's. So does T4u: 3 in `40964-degen`. Both read as "no API
  change" at 2a.
* Instance renames, listed at 2b, are removals and additions at 2a.

### Rename chains

Review of #45536's report turned up two problems with how it showed renames. Some statement
diffs under *newly deprecated* had identical sides. The real ones were hard to read: a line
diff of two unrelated statements is all `-` then all `+`, with lines broken wherever the
pretty-printer wrapped them. Both come from a rename being more than one name. An old name
points somewhere, its old statement lives somewhere, and the two can differ. `renameChains.py`
surveys this over every recorded dump: the 14 fixtures, #45536, and phase 1's two pairs.
For each name whose meaning changed it records what happened to the name, where it points now
(through any further deprecations), and which names state its old statement. 628 records in
10 PRs fall into these patterns, with #45536 at `72bf0a4` (the recording `45536-72bf0a4`):

| pattern | records | PRs | names in the chain |
|---|---|---|---|
| alias → a new name that states the old statement: a clean rename | 572 | #45536 (561), #44826 (8), #38489 (2), #43348 (1) | 2 |
| older deprecation re-pointed past a name this PR deprecates (`older → old` becomes `older → new`) | 6 | #45536 | 3 |
| **alias → a name that states something else; a new name states the old statement.** The intended target is `protected`, so the alias's short name resolved to the renamed root lemma | 7 | #45536 | 4–8 |
| **removed; its statement is under a new name whose only alias is a third name**, generated by a bare `@[to_additive]` on the multiplicative alias | 2 (+ the 2 aliases); 7 at `c2a115f`, when the survey was made | #45536 | 3, plus the multiplicative alias |
| **shuffle**: A's statement now under B, B's under C | 1 | #38489 (fixed by #45070) | 3 |
| restated in place (generalisations) | 8 | #45097 | 1 |
| deprecated in favour of a different existing lemma | 3 | #45114, #44425 | 2 |
| deprecated with no replacement | 18 | #44425 | 1 |
| instance renamed without an alias | 4 | #45301, #45536 | 2 |
| removed, statement nowhere | 3 | #44239, #44425 | 1 |

`renameChains.py` also reads #45536 at `2b37ec6`, and so prints 1,206 records. Those 578 have
no chains: 570 clean renames, the 6 re-pointed deprecations and the 2 instances.

What it shows:

* **Every chain of three or more names was a bug, except the re-pointed deprecations.** That
  is 10 chains against 572 clean renames (15 against 567 at `c2a115f`). #45536 has since
  fixed all of its own, and each fix removed a chain. Chains are rare, but they hold the
  findings.
* **Two pointers per old name describe every pattern:** where it points now, and where its
  old statement went. A clean rename has them equal. A chain is them differing, or one missing.
  So a report can describe each old name by those two, and keep statement diffs for when the
  old statement went nowhere: a generalisation, or a deprecation in favour of a different
  lemma.
* **One wrong target can collect several aliases.** `NNNorm.nnNorm` collects three. So a chain is
  best described from the old name, not drawn as a connected graph, which grows to 8 names.
* **No alias pointed at a name that is itself deprecated**, and no PR left an older deprecation
  pointing at a name it deprecated: #45536's find-and-replace re-pointed all six.

The comparator now reports each pattern this way (`DESIGN.md`, *Change classes*): a
wrong-target alias names the new declaration that states what the old name did, in place of a
diff; an alias made under another name has a class of its own, *deprecated alias made under
another name*; a shuffle reads as a chain ("now states what `ENNReal.tsum_biUnion'` did; its
old statement moved to `ENNReal.tsum_iUnion`"); and re-pointed deprecations are reported as
such, not as reworded docstrings. `renameChains.py` prints, for each pattern, the classes the
comparator puts its names in, and a test checks that no name falls outside them.

Limits: #45536 dominates the counts, and the wrong-target and misnamed-alias patterns come only
from it, at `72bf0a4` and before. The fixtures dump only the modules a commit touched, and
the case study's dumps are pruned, so a chain through a declaration the PR did not touch is
invisible. The rename-invariant hash identifies classes that differ only by name:
`AddSemigroupPEmpty` matches both `instAddSemigroupPEmpty` and `instSemigroupPEmpty`, because
`AddSemigroup` and `Semigroup` have the same structure. The comparator's rename pairing has the
same blind spot.

#45735 at `9b01678` (2026-11-06) adds patterns the table above does not have, from 336 records:

* **removed; its statement is under a new name, and no alias anywhere** (23): a rename whose
  alias was never written. 21 are *renamed without a deprecated alias*; the 2 whose additive
  form was left off the multiplicative alias are *removed without a deprecation*, with a note.
* **alias → a name that states something else** (4) has a second cause besides a `protected`
  target. Two come from `add_deprecations.sh` pairing the last old name of a run of
  consecutive lines with the first new name.
* **removed; its statement is under a new name and under a neighbour's alias** (2): the other
  half of the same bug. The comparator said "removed without a deprecation", because the
  new name was taken as the neighbour's alias's target before renames were paired. Since
  2026-11-18 it says "renamed to `coe_le_eNorm` with no deprecated alias left behind; the
  alias pointing there is `enorm_lt_coe`, an existing name that used to state something
  else".
* **born deprecated → an existing name** (4), each paired with an older deprecated alias of
  the same target that is gone (*removed, were deprecated*). The find-and-replace renamed the
  older aliases themselves. Neither half was flagged; *deprecated alias renamed* now pairs
  them, at every rollout step.

At `8624772`, after the last fixes, its 332 records fall into 2 patterns: 329 clean renames
and 3 older deprecations re-pointed. At `d5a0234` they fell into 4: 323 clean renames, 5
removed with their statement under a new name, 3 older deprecations re-pointed, and 1 alias to a
name stating something else.

#46064 (2026-11-18), a definition changed rather than names, adds two patterns and a second
case of two others, from 6 records at its head:

* **alias → an existing name the same PR restated, stating something else; old statement
  nowhere** (1): `SimpleFunc.memLp_zero` → `SimpleFunc.memLp_iff`, which drops `p ≠ 0` in the
  same PR. The old statement, `MemLp f 0 μ`, is false under the new definition. Flagged.
* **alias → an existing name stating the old statement** (1): `MemLp.of_le_mul'` →
  `MemLp.of_eNorm_le_mul`, a clean deprecation in favour of a lemma that was already there.
* **restated; old statement at: new** (1), #38489's shuffle again: `isFiniteMeasure`'s old
  statement went to `ae_isFiniteMeasure`, and the name took a new lemma. Flagged at every step
  from 2b.
* **born deprecated → a new name** (1), as at #45865's `dd66210`, but not the halves of a
  rename: the alias meant for a removed `Lp` lemma, written one namespace too high. Listed
  under *new names already deprecated*, not flagged; since 2026-11-18 tied to the `Lp` lemma
  by last component, a question in the removal's warning at `4293ee9` and a note on the alias
  at the head (`data/case-studies/46064/README.md`, *A stray alias*).

**Older deprecations re-pointed all follow a rename** (2026-12-03, read from the comparisons'
JSON, after feedback on #46082's posted comment that the section was unclear). The 14 fixtures
have none, and the 24 case-study recordings 11 in 3 PRs: #45536's 6 (at both commits), #45735's
3 and #46082's 2. In each, the old target is a name the same PR renames, and the new target is
that rename's new name. At #45735's head and in the other two PRs every one of those renames
kept its alias, "alias → `new` (new name)". At #45735's `9b01678` one did not: the older alias
`…_of_not_aestronglyMeasurable_ennreal` followed `…_of_enorm_of_not_aestronglyMeasurable`, which
was *renamed without a deprecated alias* there.

## Phase 3: from the base's oleans (from 2026-11-27)

After someone outside this work described a "constant checker" that reads the merge base's
`.olean`s, the user asked for its design to be tested on the recordings and on hosted runners
before anything was built (2026-11-27). The probe, P1 to P5, found that a statement can be
graded in the head's environment, and that the base's whole environment, the *base view*,
imports from the head's build and the base's archives of the modules whose olean files differ.
The user then chose one Lean tool that reads both sides from the oleans (`PLAN.md`). Its
step 0, the renderer's cost, and step 2, the tool with names only, are recorded here too. The
probe's code is in `oleanProbe/`, the renderer's probe in `renderProbe/`, and the tool on
`api-fingerprint/tool`.

### The outside checker, as described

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

### What was known before the probe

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
  (`coreProbe/`; *The core compiled, and a project script that imports it*, below).

### The probe, as planned

One local session for P1 to P3, then a timing run on hosted runners (P4). The code goes in
`oleanProbe/`, as `coreProbe/` did: a Lake package that requires nothing, built with the
toolchain of the oleans it reads. The results are below.

#### P1. The checker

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

#### P2. Which artifacts to hash

Under the module system, a module has three olean files. For each probe PR, compare the
base's and the head's `.olean.hash`, `.olean.private.hash` and `.olean.server.hash` for each
module (`oleanHashes.py` does most of this). For each field that differs in the recorded
dumps (`t`, `v`, `a`, `d`, `dep`, `l` and the rest), say which of its module's files changed.
That decides which hashes master's list must carry so that selection misses nothing. For
example, if docstrings are in `.olean.server`, a change to a docstring alone leaves the public
`.olean` the same.

#### P3. Fetching only what is needed

In CI, the PR's job would have master's list but no checkout of the base. Check that it can
fetch the base's archive for one module by name, and unpack it into a scratch directory,
with no base checkout. For that the list would record each module's archive name as well,
from `lake exe cache lookup` at the base. Measure the bytes and time for each probe PR. If it
is unclear how to fetch one archive by name, ask the user, who knows the cache's layout.

#### P4. Cost on hosted runners

From a `ci-dev/…` branch with a timing workflow, as for the earlier probes, pushed only with
the user's yes. Three cases:
* a narrow PR (#46072 or #44011);
* a wide one (#46196 or #45526);
* every module selected, the worst case, like the author's 8,742.

For each, on three runners: the fetch's time and bytes, and the checker's time and peak RSS.
Compare them with `post_steps`'s slack (*Where the dump's time lands in CI*, below) and with the runner's
16 GB.

#### P5 (only if P1 to P4 hold). Extension entries

Decode a few extensions' raw base entries in the head's process: reducibility, `simp`,
`deprecated` and docstrings. Compare them with the dump's `a`, `dep` and `d`. This measures
the work per extension, and tests a guard: an extension whose registering module changed in
the PR is compared as bytes only, since its entry type may have changed. It decides whether
attributes and docstrings can come from the oleans. Since the user's answers of 2026-11-27 it
also decides whether (d), one tool reading both sides from the oleans, is possible, so it covers what (d) reads in place of the dump:
* aliases (`al`) and translations (`x`), which are Batteries' and Mathlib's own extensions;
* docstrings from `.olean.server`, the module docstrings among them;
* `meta` markers from `.olean.private`.

**As run (2026-11-27 and 28):** not one extension at a time. Lean's `importModules` can import
the base's whole environment from the head's build and the base's archives of the modules whose
olean files differ (*The base view (P5)*, below). The dumper then reads every field from it
with its own code. The guard compares entry types, not modules (*The guard*). It was tested on
#44270, which changed the entry type of `to_additive`'s and `to_dual`'s translations.

### Setting up

* **Disk:** a full `Mathlib` `.lake/build` is about 7 GB, so work
  one PR at a time in one mathlib4 worktree: `.worktrees/api-probe`, or a fresh one. Check
  `git log -1` there. Set `MATHLIB_CACHE_DIR` to the session's scratchpad.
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
  (`mt`) as well; or those fields stay in the dump. The index carries all three (`PLAN.md`, step 1).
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

**Against `post_steps`'s slack** (*Where the dump's time lands in CI*, below). `post_steps` runs the dump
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
  runners (*The core compiled, and a project script that imports it*, below).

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

`PLAN.md`, step 0, on 2026-11-28: what a renderer in Lean costs, before the posting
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
* **Time and memory,** on the laptop, five runs each, against `python3 -m apidiff render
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
* **Time and memory** on the laptop, three runs each, Markdown linked into a PR: 1.14–1.26 s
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
  949 KB, as estimated for master's index (`PLAN.md`, step 1).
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

  SNAP was the first olean session's scratchpad, gone by 2026-12-02.

On the laptop, the second run, with about half as much of its memory in swap as in the first:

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
  0.9–1.7 s in P4. In the first run, with the laptop's swap full of other programs'
  memory, the head took 70–147 s and the base view 28–82 s, at 2.6–3.9 GB peak RSS and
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
  (`git diff --no-renames --name-only REV HEAD`), as planned; without either,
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

SNAP was the first olean session's scratchpad and P5 the third's, both gone by 2026-12-02.

**Each side is read straight after its own import.** At first `run` imported both and then read
both. The side read second, the head, took 37 s for the pass over its 809,000 constants, against
0.6–0.9 s for the base view read first: its pages had been paged out while the base view was
imported. The modules compared are known before either import: those selected, and any the
base's index lacks, which only the head can have. If a module on one side only falls outside
those (a module the head's build holds that its roots no longer import), both sides are read
again with it; no pair here did.

On the laptop, the second run, after that change, with much of its memory in swap:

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

### The base without an index (step 2, its PR)

2026-12-03, on `api-fingerprint/tool`: `apidiff run --base-commit REV` with neither an index nor
a build of the base (`ARCHITECTURE.md`, *Reading both sides*), in `.worktrees/arch-master`. On
the laptop, with much of its memory in swap, the imports paged as before (22–69 s each); the
steps before them are what is new.

* **`cache lookup` cannot name a base's archives.** It runs `leantar -k` on each archive in
  Cache's directory to print its comment, and fails on one that is not there (`lookup`,
  `Cache/IO.lean`). The tool computes the names as `Cache/Hashing.lean` does, which has hashed
  the same way since mathlib4 #25639 (2025-06-10).
* **#46853**, head `769b99907da` against base `22acaf0314ab`. The names of the base's 8,744
  modules, `Mathlib` among them, and the head's took 3.0 s; 660 differ from the head's. Each of
  the 660 was in Cache's directory under the name computed, as was `Mathlib`'s, uploaded for the
  base. **The index it made is the one `apidiff index` wrote from the base's own build, byte for
  byte**, but for a line for `Mathlib`, which that one lacks. The selection, 130 modules, and the
  delta are the case study's bytes. Into an empty Cache directory, the 660 archives (33.6 MB)
  downloaded from cache.mathlib.org in 1.0 s. Before the imports: names 3.0 s, the head's hashes
  of the other 8,084 modules 0.5 s, the fetch 1.0 s, unpacking and hashing 1.3–2.4 s. At the
  head itself, `--base-commit HEAD` made the index that `apidiff index` writes from `cache
  lookup Mathlib 'Mathlib.+'`, byte for byte: Cache's names for all 8,744 modules, the root's
  too.
* **#46277**, head `5bed28c0aca` against the same base: nine commits, among them #46277's split
  of `Mathlib.GroupTheory.Perm.Support` into five modules and #46736's `to_dual`, low in the
  import graph. 5,621 of the base's archives differ (277 MB; the head's own `cache get` fetched
  5,626), 61 modules are selected, and the delta has 152 items in 6 classes: the module deleted
  and 5 split off with 87 moves, #46765's `DomAct` instances renamed, #42283's new file, and the
  `to_dual` instances renamed. Before the imports: names 3.0 s, the head's hashes 0.3 s,
  unpacking 11.8 s and hashing 9.7 s.
* **Unpacked, an archive is about 0.8 MB**: of 395 archives' 329 MB, `.olean.private` 190 MB,
  `.olean` 88 MB, `.c` 18 MB, `.ilean` 13 MB, `.ir` 11 MB and `.olean.server` 5 MB. Unpacked at
  once, #46277's 5,621 took 4.4 GB. Unpacked 512 at a time and hashed, with only the modules
  whose files differ from the head's unpacked again into `WORK/base`, they leave 62 MB, and
  #46853's 116 MB, with the same index, selection and delta.
* **An index must list the roots' own modules.** With the index made for #46277 less its line for
  `Mathlib`, as `apidiff index` writes it from `cache lookup 'Mathlib.+'`, the base view could
  not be imported: `environment already contains 'Equiv.Perm.support' from
  Mathlib.GroupTheory.Perm.Support`. Without its own `Mathlib.olean`, the base view imported
  the head's, which imports the five new modules, beside the base's
  `Mathlib.GroupTheory.Perm.Support`. On a PR that adds a module and moves nothing into it, the
  new module would instead be read on both sides, and its declarations would not read as new.
  No recording added or removed a module of `Mathlib`, and the small projects' indexes, from a
  build directory, list their roots.
* **A base inside a bors batch**, `fa4bd1d872c`, #46277's parent: 2,234 of the 2,259 archives
  asked for do not exist (25 have names uploaded for an earlier commit). The run stops in 16 s,
  and says that CI builds only a batch's last commit. At first it hung: with `--parallel`,
  macOS's curl 8.7.1 hangs at the first 404 under `--fail`, and had written 2 archives in 10
  minutes. 64 of those requests take 0.5 s without `--fail`; `fetch` reads each transfer's
  status instead.
* **Refused before anything is fetched:** a revision not in the repository ("fetch it first"),
  and a base on v4.37.0-rc2 (`0c200c9b54f`, #46897) against a head on rc1.
* **The package at v4.37.0-rc2**, mathlib4 master's toolchain from 2026-12-03, as
  `test_apidiff.yml` builds it: from nothing in 35 s, and `lake test`'s 72 renderings as
  expected. It had been built only up to rc1.

The indexes made for both bases, and #46277's selection and delta, are kept in
`~/.cache/mathlib-api-fingerprint/base-commit/` for the check (`DEVELOPING.md`, *Checks*).

### Each statement's whole renaming (step 4, binder names, 1)

2026-12-05: `oleanProbe/`'s checker, changed to record every renamed binder, on #46981
(`data/case-studies/46981/`). The head is `.worktrees/arch-master` at `89bfe4d0767`, and the base
view is the one the tool's run made, with the same 306 modules. On the laptop, with much of its
memory in swap, it took 22 s, 18 s of that the import, with a 1.59 GB peak RSS. The rows,
the summary by module, `recall.py`'s output and `binders.py`'s are in
`oleanProbe/results/46981/`.

The checker now writes two things for a term that a structural step finds equal. **`ba`** lists
each binder of a type's leading `∀` telescope whose name differs, as its position, its base
name and its head name. Named arguments, `(α := …)`, address these. **`bx`** counts the other
binders whose names differ: those bound inside the statement, and those in a definition's
value. No caller names them. Together they replace `bn`, the first pair that differed anywhere.

* **No grade changed.** Each of the 9,663 rows is the case study's, but for `bn`, `ba`, `bx`
  and `ms`, and `recall.py` again finds 3 of 3. Of the 9,599 statements that had a `bn`, 9,598
  have that pair in `ba`. The other, `Continuous.homeoOfEquivCompactToT2.t1_counterexample`,
  renames only the `∃ (α β : Type)` inside its statement (`bx` 2), and no caller names those.
  The 1,274 values have `bx` only.
* **9,598 statements rename binders that a caller can name.** They make 32 distinct renamings:
  6,844 statements make one, 2,407 two, 304 three, 42 four and 1 five. `binders.py` writes the
  line decided on (`PLAN.md`, *Decisions*, 2026-12-05): "9,598 declarations rename their binders,
  so named arguments to them change: `α` → `X` in 8,589, `β` → `Y` in 2,587, `β` → `X` in 441,
  `γ` → `Z` in 364, and 28 other renamings." The first pairs alone had given `β` → `Y` in only
  155, since it is mostly a statement's second renaming. Not every renaming is of a type:
  `preimage_nhds_within_coinduced` renames `{X : α → β}` to `{g : X → β}`, so `X` → `g`.
* **The 5 types whose binder names do not print**, such as `MetricSpace : Type u → Type u`,
  carry `[[0, "α", "X"]]` like any other statement.
* **The renaming shows the clash of the two `Y`s.** `HasOpenLowerSections.comp` has `[[0, "α",
  "X"], [1, "β", "Y"], [4, "γ", "Y"]]`, and `HasOpenLowerSectionsOn.comp` the same with 5 for 4:
  two binders renamed to one name. No other statement has that. A clash with a binder whose
  name did not change is not in `ba`; the check of the head alone (`IDEAS.md`, *A linter for
  binders that share a name*) would see both kinds.
* **Not tried on other recordings.** Their base views are gone.
  A term graded past the structural steps records neither field, since its binders need not
  line up by position: #46981's 3 reorders have none.

### Reorders, renamed or not (step 4, binder names, 2)

2026-12-05: `oleanProbe/`'s checker, with a reorder test, on a fixture and on every recording
with a reorder: #46981's 3, #45083's 4, #46853's 1 and #46064's 2. All 10 now read as
`reorder`. #46981's and #45083's were `not-defeq` before, and none of their other rows changed;
the checker had not run on the other two.

**The test**, step 3a, runs on a type that the structural steps find changed, before `isDefEq`.
It pairs the binders of the two leading telescopes, when they are of one length: by name first,
leaving out hygienic names; then each head binder left, in order, takes the first base binder
left whose type is its own up to universe levels; then the first left. It puts the base's
binders in the head's order, with the head's names, and runs the structural steps on that.
These rename its universes in its new canonical order, since a binder's auto-bound universe
moves with it. If they find the two equal, the grade is `reorder`. `ro` gives each head
binder's position at the base, `rg` the structural step, and `ba` the binders renamed. Pairing
the rest in order, as planned (`PLAN.md`, step 4), would have missed #46853's: two instance
binders swap places, and Lean names both `inst✝`, so only their classes can pair them.

**The fixture**, `oleanProbe/fixture/`, is one module in a base and a head version, with each
shape seen and the cases the test must leave alone, built with no Mathlib. Its 12 rows are
`expected.jsonl`, and they come out the same at v4.36.0-rc1, v4.36.0-rc2, v4.37.0-rc1 and
v4.37.0-rc2. Three of its cases are worth knowing:

* `(a b : Nat) : a = a` → `(b a : Nat) : b = b` is `binder-names`, not `reorder`: position by
  position it is the same statement, so positional calls mean what they did.
* A reorder whose renames swap roles is missed: `{X : Nat → Type} {α : Type}` → `{X : Type}
  {π : Nat → Type}`, where `X` is now another binder. Pairing by name puts `X` with `X`.
* A definition whose type is a reorder has its value graded as it is: `differs` without
  `--values`, since its `fun` binders are not reordered.

**The recordings.** A recording's base view need hold only the selected modules' public
`.olean`s, and the head's import only their closure (`--root`). So each but #46981 was run from
`cache get` of one module's closure at the base and at the head, in `.worktrees/api-probe`, not
from a build of all of `Mathlib`. The bases' `.olean`s are in
`~/.cache/mathlib-api-fingerprint/reorder/`. The rows, the summaries and `recall.py`'s output are
in `oleanProbe/results/`: `46981/reorder/`, `45083/reorder/`, `46853/` and `46064/`.

| PR | toolchain | modules run | rows | reorders | `ro`, what moved | `rg` | renamed | time, peak RSS |
|---|---|---|---|---|---|---|---|---|
| #46981 | v4.37.0-rc2 | 306, the case study's | 9,656 | 3 of 3 T4 | `E` and `F` swap; `α` after `E` | `universe-names`, `uord` | `α` → `X` in each | 30 s, 1.32 GB |
| #45083 | v4.36.0-rc1 | `Algebra.Order.Quantale`, 1 of 3 | 4 | 4 of 4 T3r | `{x}` before 3 instances | `universe-names` | none | 1.6 s, 0.51 GB |
| #46853 | v4.37.0-rc1 | `Deriv.Basic`, `Deriv.Linear`: both | 68 | 1 of 1 T3r | 2 instances swap | `same` | none | 4.2 s, 0.69 GB |
| #46064 | v4.36.0-rc2 | `LpSeminorm.Defs`, 1 of 48 | 4, and 8 `new` | 2 of 2 T3r | `[TopologicalSpace ε]` before `{μ}` | `same` | none | 4.3 s, 1.05 GB |

* **Recall.** `recall.py` finds every name of the recording whose statement changed in the
  modules run. It counts no noise but #46981's 9,633, the renamed binders and universes, which
  are real changes there. Each T3r and each of #46981's T4 is
  now `reorder`. #46853's 67 generalisations are `not-defeq` (`PLAN.md`, step 7, is for them).
* **#46981's line** from `binders.py` counts the 3 reorders, which rename `α`, with the renames:
  "9,601 declarations rename their binders, so named arguments to them change: `α` → `X` in
  8,592, …". `bi` stays off on all 3, since only implicit binders moved.
* **Its cost** is nothing measurable. On #46981 the grading after the first pass took 0.7 s
  before, and 0.7 s and 0.4 s in two runs after, on the laptop, with much of its memory in swap.
  Three `isDefEq` calls, one of them 17 ms, gave way to structural comparisons.
* **Not run:** #46064's other 47 modules, and #45083's 2 others, whose rows at P1 were all
  `same` (`oleanProbe/results/45083/check.txt`).

### Name pairs checked by type (step 4, binder names, 2)

2026-12-05: the reorder test's pairing, changed so that the fixture's `r9` (*Reorders, renamed or
not*, above) reads as a reorder. Its base `{X : Nat → Type} {α : Type}` is the head's `{X : Type}
{π : Nat → Type}`, and the name `X` moved to the binder of the other type. Pairing by name had
put the two `X`s together, then `π` with `α`: the identity, so the test gave up.

**The change.** Once the binders are paired, by name and then by type, each pair by name is
checked by its types, up to universe levels and erased proofs, in the head's order. The first
whose types differ is dropped, and the binders are paired again, until none differs. The
pairing by type is unchanged. The check is no stricter than the structural steps, which compare
each binder's type as they compare the rest. So a pairing they find equal loses no pair, and
every reorder found before is found with the same `ro` and `ba`.

**The fixture**, now 14 rows. `r9` reads as `reorder`, `ro` `[1,0,2,3]`, with `α` → `X` and `X` →
`π` in `ba`. Two cases are new:
* `r12` is `r9` with a third binder brought to the front. While the two `X`s are paired by name,
  the base's `X` is held back from `π`, which takes the next binder left. The test finds it only
  because the binders are paired again after the pair is dropped: `ro` `[2,0,1,3,4]`.
* `r13` is `r9` with both binders of one type: `{X α : Type} (f : X → Nat) (g : α → Bool)` →
  `{X π : Type} (f : π → Nat) (g : X → Bool)`. The two `X`s' types agree, so they stay paired, and
  the binders whose types mention them cannot be paired. It is still missed: `not-defeq`. Neither
  names nor types tell such binders apart; a search over the pairings of binders of one type
  would, as would grading by implication (`PLAN.md`, step 7).

The checker built before the change gives the 12 rows of the other cases as expected, and
`not-defeq` for `r9` and `r12`. The changed one gives all 14 at v4.36.0-rc1, v4.36.0-rc2,
v4.37.0-rc1 and v4.37.0-rc2.

**#46981**, run again as in *Reorders, renamed or not*: all 9,663 rows the same as
`oleanProbe/results/46981/reorder/check.jsonl`, but for the times. 41 s, with a 1.03 GB peak RSS,
on the laptop, with much of its memory in swap. #45083, #46853 and #46064 were not run again: their
heads' `.olean`s would have to be fetched again. Their 7 reorders cannot change, since the
structural steps find their pairings equal, and another of their rows could become a reorder
only by being one.

### Binders that share a name (#46981's two `Y`s)

2026-12-05, after Bryan asked whether the tool could point out #46981's two theorems that bind
`Y` twice. The probes are `oleanProbe/dupbinders/`, and their rows are in
`oleanProbe/results/46981/dupbinders/`. A declaration *shares a name* when two binders of its
type's leading `∀` telescope have one name. Names with macro scopes, such as `inst✝`, are left
out, since no named argument can address them.

**What it breaks.** A named argument fills the first binder of its name. Given twice, it fails
with "Argument `Y` was already set", so the second binder can be passed only by position or
with `@`. Tried at v4.37.0-rc2 on a file with `variable {Y : Type} (f : Nat → Y)`, then a
section with `variable {Y : Type} (g : Y → Nat)`, as in `Topology/Semicontinuity/Defs.lean`.

**In `Mathlib`**, at #46981's head (`49a3b6f6bf8`), `scan.lean` over the import of `Mathlib`:
12,716 constants of `Mathlib`'s modules share a name. 122 s, with a 1.45 GB peak RSS, on the
laptop while it paged.
* **10,622 are Lean's or Batteries' own** by Batteries' `isAutoDecl`: `mk.inj`, `noConfusion`,
  `casesOn`, `_proof_n` and the like.
* **1,794 are made by an attribute**, by the prototype's test of declaration ranges
  (`DESIGN.md`, *Provenance*). Most are `@[reassoc]`'s `_assoc` lemmas, which add `{Z : C} (h :
  Y ⟶ Z)` beside a source's own `Z` or `h`. 56 more have no range: recursors.
* **244 are written by that test.** In 137 the source line of the selection range does not
  declare the name: 96 are `@[simps]` lemmas, which the test is known to miss (`PLAN.md`,
  *Backlog*, generated), and the rest aliases, structures' constructors and the like.
* **107 declare their own name on that line**: 96 theorems and 11 definitions, in 57 modules.
  The names they share most are `F` (14), `a` (10), `t` and `J` (8 each) and `hp` (7). The five
  read are slips, as the two `Y`s are: `Nat.ModEq.of_div` and `Int.ModEq.of_div` bind `(ha : c
  ∣ a) (ha : c ∣ b) (ha : c ∣ m)`; `VectorMeasure.continuousWithinAt_of_dominated` binds `{F :
  Y → X → E}` beside the file's `F : Type*`; `PiLp.norm_toLp_one` binds `(hp : p ≠ ∞)` beside
  the file's `[hp : Fact (1 ≤ p)]`; and `IsTopologicalBasis.sum` binds `{t : Set (Set Y)}`
  beside the file's `[t : TopologicalSpace X]`, which the file itself passes as `(t := …)`.

**On #46981**, `files.lean` read the public `.olean` of the 639 modules whose files differ, on
each side: the base view that the tool's run made, and the head's build. 722 constants share a
name at the base and 724 at the head. The two more are `HasOpenLowerSections.comp` and
`HasOpenLowerSectionsOn.comp`; no other constant's shared names changed. This is with no filter
for what Lean or an attribute makes, which makes the same at both sides.

So a check that flags a name shared at the head and not at the base finds the two `Y`s on
#46981, and nothing else. None of the 107 already in `Mathlib` would be flagged until a PR
touches it. It sees the clash with a binder whose name did not change, which the checker's `ba`
does not (*Each statement's whole renaming*).

* **Not covered:** a declaration new in a PR has no base, so a check of it needs the filters
  above, and the `@[simps]` lemmas would be noise. Binders inside the statement, and a
  module's `.olean.private`: reading it after the public `.olean` crashed at v4.37.0-rc2 (exit
  139), so `files.lean` reads only what other modules can name. Only #46981 was run.

### What the binders that share a name are

2026-12-07, after Bryan asked whether many of the 107 are duplicate hypotheses, with the same
type, of which only the first is used. The probe is `oleanProbe/dupbinders/pairs.lean`, run
with `import Mathlib` at #46981's head (`49a3b6f6bf8`, `arch-master`) over the rows of
`written.tsv`. Its rows are in `oleanProbe/results/46981/dupbinders/pairs.tsv`. It instantiates
each leading telescope, compares the types of the binders that share a name, and asks whether
each binder occurs in a later binder's type or the conclusion, or in the value. 110 s, with a
1.86 GB peak RSS.

**Few are duplicates.** The 107 declarations share 112 names. In 106 of them the binders' types
differ, and in 6 they are equal. No other pair of types was definitionally equal. **Every
binder is used**, in the statement or in the value. A tactic proof such as `Nat.ModEq.of_div`'s
`rwa` finds a shadowed hypothesis by its type, so all three `ha`s are in its proof.

| what the binders are | names |
|---|---|
| a term, and a type of the same name (`K`, `F`, `l`) | 38 |
| two terms | 33 |
| two hypotheses | 16 |
| a hypothesis, and an instance (`hp`, `hH`) | 9 |
| a term, and an instance (`t`, `m`) | 9 |
| two types | 4 |
| a term, and a hypothesis | 3 |

**The one duplicate hypothesis** is `MeasureTheory.condExpL1_congr_ae`'s `hm : m ≤ m0`. Its
section's `variable {hm : m ≤ m0} [SigmaFinite (μ.trim hm)]` brings in the first, through the
instance, and the lemma binds `(hm : m ≤ m0)` again. The first is used only in the statement.
The other five of equal type are names with two roles: `AddConstEquiv.symm_apply_apply`'s `a`,
the map's constant and a point; `Multiset.Pi.forall_rel_cons_ext`'s `a`, the section's and the
conclusion's `∀ a`; the two `Adhesive` lemmas' `W`, the square's corner and a test object; and
the private `RefinedDiscrTree.TreeM`'s `α`, its own and the file's `variable`.

### What a repository of its own rests on (step 8)

2026-12-05, after Bryan asked whether the tool could move to a repository of its own, with
GitHub actions for other projects. Read from Lean's and Lake's source: in the toolchains
installed on the laptop, and at the release tags of those not installed, through GitHub's API.

* **`importModules`'s `arts`**, the files to read a module from, which the base view rests on
  (*The base view (P5)*), is in v4.22.0 (`ImportArtifacts`, `Lean/Environment.lean`) and not in
  v4.21.0-rc3. Below v4.22.0, the two sides cannot be read in one process.
* **Lake's own cache**, `lake cache get` and `put`, is in v4.25.0 and not in v4.24.0. A
  package's outputs are found by a git revision, under a scope made from the package's name or
  repository, its toolchain and the platform (`lake cache help get`, v4.37.0-rc2). Its
  mappings file has one line per build: the input hash, and the content hashes of the outputs
  (`CacheMap`, `Lake/Config/Cache.lean`). No line names its module, so the base's hashes can
  be read from it only by computing each module's input hash at the base (IDEAS.md, *Master's
  index*). Whether Lake does that in a checkout of the base, with nothing fetched, is step 8's
  second probe.
* **Only a file in the module system has `.olean.server` and `.olean.private`**: Lake caches
  them only when the module's header has `module` (`cacheIf? isModule`,
  `Lake/Build/Module.lean`, v4.37.0-rc2). A file outside it has its `.olean` alone, as the
  small checks' plain project does (*Reading both sides (step 2, commit 2)*). The index writes
  `-` for a file a module lacks.

**Probe 1, a project outside the module system on a dependency in it.** `leanSidesCheck.py
small` has a third case, `downstream`, run at v4.37.0-rc1 with the tool at `319518b`. It is a
plain project like Mathlib's downstream projects, but `Small.A` is in the module system, so the
project mixes both. It requires `dep`, a path dependency whose two files are in the module
system, as Mathlib's are. The head rewords the docstrings of `Small.A` and `Small.B`, drops
`Small.C` and adds `Small.D`.
* With `--base-dir`, the run selects exactly `Small` and `Small.B` for their `.olean`, `Small.A`
  for its `.olean.server` alone, and `Small.C`, which the head lacks.
* The base view has the base's modules and one constant more than the head, and the three
  refusals hold.
* `dep`'s modules are read from the head's search path on both sides. They count as the same
  because both manifests give `dep` the same directory.
* Not covered: a git dependency, whose revision the manifests give, and Mathlib as the
  dependency, which is probe 3's.
* The head's first reads took 3–10 s for its 3 declarations, with probe 4's builds running
  beside them. They were cold files: run again, 0.04 s.

**Probe 2, the base from Lake's cache** (2026-12-06). `repoProbe/lakeCache.py` plays both CIs
on probe 1's three small projects, at v4.37.0-rc1 with the tool at `319518b`, against an
S3-style service that the script serves on localhost. Master's CI builds the base with `lake
build -o` and uploads it with `lake cache put`: a mappings file with a line per module, its
input hash and its archive (`.ltar`), and the five archives. The PR's CI builds the head with a
Lake cache of its own. In a worktree of the head's clone at the base, `lake cache get
--mappings-only --package small` fetches the mappings alone, and `lake build` then fetches
archives as it needs them.
* **The mappings alone give no hashes.** A module's input hash mixes the hashes of its imports'
  outputs (`Module.recFetchPreSetup`, `Lake/Build/Module.lean`), so the base's input hashes,
  and with them which line of the mappings is whose, are known only by building the base, which
  resolves each import's outputs before the module.
* **The build fetches only the archives the head's cache lacks.** An archive is packed without
  the input hash (`leantar -s`), so it is the same bytes wherever the module's outputs are. With
  the head built by `lake build -o`, which packs an archive for each module, the base's build
  fetched 3 of its 5 archives in the plain and module projects and 4 downstream, and unpacked
  the rest from the head's. `Small.E` is what Cache's route would fetch: in the plain and
  downstream projects its input hash differs from the head's, and its archive does not. With
  the head built by a plain `lake build`, which packs none, the base's build fetched all 5.
* **The tool reads the result as it reads a base built from source:** `apidiff run --base-dir`
  on the worktree selects the same modules and writes the same delta as on master's clone, in
  all six runs.
* **The worktree's build directory has the `.olean`s only with `LAKE_RESTORE_ARTIFACTS=true`.**
  Without it, a second build of the base left each module's `.ilean` and `.trace` there, and
  the rest in Lake's cache. Each `.trace` names the module's outputs by their Lake hashes, the
  hashes an index holds: `Small.B`'s three are those of master's `.hash` files. So the base's
  index could be read from the traces, and the selected files from Lake's cache, without
  restoring a build directory. Not built.
* **Who has such a cache.** A bare `lake cache get` serves Reservoir only; any other service
  needs `--package` or `--scope` (`lake cache get`, `Lake/CLI/Main.lean`), and Reservoir takes
  no uploads. Reservoir answered 404 for Batteries' outputs on Linux at `v4.37.0-rc2`, the
  revision mathlib4 master pins. Mathlib uploaded to Lake's cache only from its shadow
  workflow, once a day, which #46719 removed on 2026-11-29. So a project takes this route only
  if its master's CI uploads to a service of its own, with a key.
* **Not measured:** anything at scale. A base's build unpacks each module whose input hash
  differs, or every module in a fresh worktree, and with restoring, it fills a second build
  directory.

**Probe 3, a project downstream of Mathlib** (2026-12-06). Without a cache of its own, a
project's PR's CI can build the base in a worktree of the head's clone, whose `.lake/packages` is
a link to the head's and whose `.lake/build` starts as a copy of the head's
(`repoProbe/downstream.py`).

*On a small project:* `downstream.py small`, probe 1's downstream case with `dep` a git
dependency, as Mathlib is to a project, at v4.37.0-rc1 with the tool at `319518b`.
* **The base's build rebuilt only the modules whose inputs differ:** `Small`, `Small.A`,
  `Small.B`, `Small.C` and `Small.E`. It replayed `Dep.X` through the link.
* **A git dependency passes the tool's check:** both manifests give `dep`'s revision. The
  selection and the delta are the same bytes as from a base built in a clone of its own.
* **The copy keeps the head's new modules.** `Small/D.olean` stays in the base's build
  directory, so the base's index lists 6 modules where the base has 5. The base view does not
  import `Small.D`, so the tool finds it on one side only after the imports and reads both sides
  again (`Main.lean`, `late`). The delta is right, at the cost of a second read.

*On Carleson, on hosted runners:* `repoProbe/p3/`'s workflow, mathlib-ci run 47662572884 on
`ci-dev/api-downstream-timing` at `9aada5a` (its output in `repoProbe/p3/run-47662572884.txt`).
The tool at `319518b`; Carleson at Mathlib `d888143` and v4.36.0-rc1, in the module system, with
the root `Carleson`; four runners of 4 CPUs and 16 GB, two for each case. Each built the head as
Carleson's CI does: `lake exe cache get`, in 60–82 s, then `lake build Carleson`, 125 modules for
#700's head and 122 for #695's, in 257–340 s.

| | narrow: #700, `cda88b7` | wide: #695, `09d6cde` |
|---|---|---|
| the PR's diff | 2 modules | 5 modules, one of them new |
| the head's build, copied | 318 MB, in 0.2–0.3 s | 313 MB, in 0.2–0.3 s |
| the base's build | 30 of its 125 modules, 111–113 s | 80 of its 121, 237–276 s |
| the tool's build | 11 s | 11–13 s |
| selected | 28: 2 for all three files, 26 for `.olean.private` alone | 7 |
| `apidiff run` | 5.9–6.1 s, peak RSS 7.61–7.62 GB | 6.6–6.7 s, 7.61 GB |
| with `--all-modules` | 7.1–8.4 s, 7.62 GB | 6.2–6.3 s, 7.62 GB |
| the delta | 1 new declaration | 1 removal, 2 new declarations, 1 new module, 1 move |

* **The tool's own cost is small:** 11–13 s to build and 6–7 s to run, with a peak of 7.6 GB, for
  two imports of 5,105–5,110 modules and about 460,000 constants, nearly all of them Mathlib's.
  That is under half of a public runner's 16 GB. The base view's import took 3.9–4.1 s, the
  head's 0.9 s.
* **The base's build is the route's cost**, in proportion to the modules it rebuilds: 112 s for
  30, and 237–276 s for 80, which is 70–90% of the head's whole build on the same runner. It
  includes replaying some 3,300 jobs of the dependencies' modules, not timed alone.
* **Mathlib as a git dependency passes the check,** and its modules are read from the head's
  packages on both sides: every module selected is Carleson's.
* **26 of #700's 28 modules were selected for `.olean.private` alone:** modules downstream of
  the two it changes, whose source did not change. Why their private data differs is not looked
  into.
* **The copy's stale module, at scale:** #695's new module kept its `.olean` in the base's
  build directory, and the tool read both sides again, as on the small project. Each side's read
  took 0.3 s.
* **`--all-modules` wrote the same delta** in all four runs. On #695 it was 0.4 s faster, with
  no second read.

**Probe 4, the tool at older toolchains.** `repoProbe/toolchains.sh` built the tool at
`319518b` at each toolchain installed on the laptop below v4.35.0-rc3, and ran `lake test`. Each
binary that built then ran on probe 1's projects, built at its own toolchain, and gave the same
selection and delta as at v4.37.0-rc1.

| toolchain | builds | what had to change |
|---|---|---|
| v4.35.0-rc3, v4.34.1, v4.33.0-rc2 | yes, and `lake test` passes | nothing |
| v4.34.0-rc2 | not run | its `lake` stops with SIGTRAP on this laptop, even after printing `lake --version` |
| v4.29.0, v4.28.0 | with `repoProbe/bridges.py`, and `lake test` passes | three things, below |

* **`Char.isHexDigit`** is not there; it is in v4.30.0. Written out, it needs no bridge.
* **Literals left to inference are typed `Nat`:** a `match` whose arms give a `UInt8`, and
  `return 1` in the `try … catch` of a `main` that returns `UInt32`. With their types written,
  they need no bridge.
* **`ImportArtifacts` is one array**, `#[olean, ir, olean.server, olean.private]`. From
  v4.33.0 it is two, `#[#[olean, olean.server?, olean.private?], #[ir.sig, ir?]]`; v4.32.0 has
  the one. This needs a bridge in `ApiDiff/Compat.lean`, as `setUnlogged%` is one. The `.ir`
  slot must hold the `.ir`: at v4.29.0 there is no `.ir.sig`, so the first try put the
  `.olean.server` there, and the import failed with "missing data file for module Down.A".
* **Not built:** v4.30.0 to v4.32.0, which are not installed and have the one array, and
  anything below v4.28.0.

### apidiff's end-to-end tests (step 8, 2)

2026-12-06, on apidiff's branch `end-to-end-tests`, `46e7062`, apidiff #1. `lake test` runs
`apidiff-test`, which renders `test/render/` as `render-test` did, and runs `apidiff` on five
cases in `test/run/`: the projects of `leanEngineCheck.py small` (`names-plain`,
`names-module`) and `leanSidesCheck.py small` (`base-plain`, `base-module`, `base-downstream`),
committed as files. How a case runs is in apidiff's `README.md` and `ApiDiffTest/Run.lean`.

* **The expected outputs are the Python checks' own.** Both `small` checks passed at
  v4.37.0-rc1, `.worktrees/api-tool`'s toolchain. `apidiff-test run --write` at v4.37.0-rc2
  then wrote, for the names cases, a `delta.json` byte for byte the Python core's
  `python.json`, and the selections and six explanations the engine check read; for the base
  cases, the selections the sides check read. The three refusals' messages are the sides
  check's.
* **`lake test` at v4.37.0-rc2**, mathlib4 master's toolchain: the 72 renderings and the 79
  checks of the 5 cases pass, in 19 s with the package built, and in 34 s in a fresh clone,
  its build included. Six planted breakages (two deltas, an explanation, a log line, a
  refusal's message) gave 6 failures and exit 1. A deleted `apidiff` binary was rebuilt by
  `lake test`, through the test executable's `needs`. On #1's CI, on Linux at the same
  toolchain, all pass too, in 84 s for the whole run (run 47691259078), where the first
  commit's took 59 s.
* **Other toolchains.** At v4.36.0 everything passes. At v4.33.0-rc2 the two names cases'
  deltas differ, and nothing else does: Lean makes `Small.I.toCtorIdx` there, a deprecated
  alias for an enumeration type (`Lean/Meta/Constructions/CtorIdx.lean`), and the delta lists
  it as one more removal folded under `Small.I`: 48 base declarations and 30 removed, where
  the expected delta has 47 and 29. v4.36.0 makes no such alias. So an expected delta holds
  only over the toolchains that generate the same names for its projects.

### The gate's fix (step 4, the core's first PR)

2026-12-10, on apidiff's branch `gate-fix`, `2ce1dd0`, from `main` at `f11f260`, at
v4.37.0-rc2. The fix and the unit tests are described in its commit and in `PLAN.md`, step 4.

* **What the bug changed.** Where the base's matchers read as empty, a new name realised on
  demand was listed as `aux`, while a gone or a moved one was listed as any other name; where the
  head's did, no item changed, and `Run.same` counted each such name on both sides as changed.
  `explain` prints each side's facts as read, before the gate, so the bug never reached it.
* **The unit tests catch it.** `apidiff-test unit` makes both sides by hand, on an empty
  environment: 12 checks, which pass on the fix. With `gate`'s body put back as `analyse` had
  it, 3 fail: `rs` left in the facts of the other side, whichever side's matchers read as empty,
  and the base's case listing `Small.f.eq_1`, new, as `aux` where the fix lists it as `added`.
* **The Python core lists the same.** On `leanEngineCheck.py small`'s plain dumps with `rs` taken
  out of either dump's header and rows, the core compares `k` and `m` and lists the three
  `congr_simp` lemmas as removed, added and moved, where with `rs` in both it lists all three as
  `aux`. The unit tests' three names give the same classes.
* **Nothing else changes.** `lake test`: 12 unit checks, 72 renderings and 79 checks of 5 cases
  pass, in 22 s with the package built. `leanEngineCheck.py small`, reading the branch: both
  projects' deltas are the core's bytes, selected and every module, and the explanations as
  meant.

## Measurements

### Cost at library scale

Measured 2026-08-31 on `Mathlib` at `1055fdaf3aa` (v4.34.0-rc2, 8,446 modules, 10,658
including dependencies), on an M-series laptop with 10 cores and a warm olean cache.
`dumpReasonableDecls` is the step CI runs today. Both fingerprint runs used the full import
(`loadExts := true`), after the probes were hoisted out of the walk.

| | `dumpReasonableDecls` | fingerprint | fingerprint `--pp` |
|---|---|---|---|
| import | 39 s (`loadExts := false`) | 95 s (`loadExts := true`) | 95 s |
| walk | — | 388 s | 688 s |
| **total** | **169 s** | **~8 min** | **~13 min** |
| peak RSS | 2.9 GB | 3.5 GB | 3.5 GB |
| artifact, raw | 11.6 MB | 68.5 MB | 159.4 MB |
| **artifact, gzipped** | **1.7 MB** | **9.7 MB** | **20.3 MB** |

Both dumps emit **352,230 declarations**, an exact match: a free cross-check that
`isReasonable` agrees between the two implementations. Two independent full runs (one with
`--pp`, one without) agree on every shared field for every declaration, so the dump is
deterministic at this scale.

What follows:

* **`loadExts := true` costs +55 s and +350 MB on the import**, about 2.4x
  (`importProbe.lean`). Since `--entries` it is needed only for `--pp`.
* **`--pp` can ship in the artifact.** Pretty-printed types were expected to force a
  fetch-on-demand design. They cost 2.3x the raw bytes but only 20.3 MB gzipped, and merely
  double the walk. So both sides of a comparison can have `s` without re-running the base
  side.
* **The walk is ~1.1 ms per declaration** (2.0 ms with `--pp`), with no pathological tail.
  Only 42 of 352,230 declarations exceeded 250 ms (48 with `--pp`); the worst was
  `SheafOfModules.Presentation.map_relations_I` at 4.65 s. The un-memoised hasher is not a
  scaling problem in practice.
* **About 46 s of the walk looked like a prologue in `collect`**, guessed to be
  `env.constants.toList`. It is not: on 2026-11-11 `toList` took 40 ms on #44011's 398,654
  constants. See *The step-2 dumper on `Mathlib`*.

### The step-2 dumper on `Mathlib`

Measured 2026-11-11 on mathlib4 `079459b1486` (v4.36.0-rc2, 360,406 declarations, 804,965
constants including dependencies), same laptop, running `lean` directly. The dumper is
`dumpReasonableDecls.lean` on mathlib-ci's `api-fingerprint/dumper` branch: step 1's dump with
every `--entries` field added, from the same `loadExts := false` import.

| | step 1 | step 2, first port | step 2 |
|---|---|---|---|
| total | 188 s | 641 s | **409 s** |
| peak RSS | 2.0 GB | 2.9 GB | 2.9 GB |
| `api.jsonl`, raw | 35.9 MB | 71.1 MB | 71.1 MB |
| `api.jsonl`, gzipped | 2.7 MB | 14.4 MB | 14.4 MB |
| `declsDiff.py`, peak RSS | 404 MB | | 807 MB |

The first port, timed field by field: import 40 s; the name fold step 1 already had, 31 s;
`canonicalArgOrders` 95 s; the walk 388 s, of which `t` 174 s, `te` 72 s, `v` 89 s, `l` 25 s,
`lp` 8 s, `a` 7 s, `d` 4 s and the rest under 3 s together; module rows 5 s; writing 3 s.
Hashing `t` a second time took as long as the first, so it is CPU, not page faults. `l`'s 25 s
is not its own: without `l` the walk took as long (391 s), the time moving to the fields after
it (`d` +5 s, `t` +4 s, `lp` +2.5 s, …). It is the cost of first touching each declaration's
data, which whatever reads it first pays. Reading the ranges without `findDeclarationRanges?`
gave the same dump and saved 3 s.

Two changes, which leave the dump byte-identical on all of `Mathlib`, took it to 409 s:

* **The hasher memoises by address**, within one declaration, and computes `t` and `te` in
  one walk. Measured apart: `t` 198 s → 84 s, `v` 103 s → 45 s, and `t` and `te` together
  314 s → 226 s in one naive walk. The naive `hashE` stays as the definition, and the fast one
  is its `implemented_by`.
* **`canonicalLevelParams` stops once it has found every universe**, walking the type in
  `collectLevelParams`' order with a visited set by address. `collectLevelParams` puts every
  subterm into a structural hash set, which made `canonicalArgOrders`, over all 804,965
  constants, 95 to 110 s. That was the prologue.

By field, gzipped: `t` 4.4 MB, `te` 2.5 MB, `d` 1.2 MB, `l` 1.1 MB, `v` 1.0 MB, `uo` 0.3 MB,
`a` 0.2 MB, `nu` 0.2 MB, `x` 0.2 MB, `src` 0.1 MB. A row leaves out a field with its empty
value, which saved 21% raw on `Mathlib.Order.Bounds.Basic`.

Before the probes were hoisted, the dump took 13 s on the 273-declaration
`Mathlib.Order.Bounds.Basic`, which looked fine, and was quadratic on `Mathlib`. The hoist was
checked to leave the dump byte-identical.

Step 2a's fields alone were estimated from the first port's times at about 45 s more than
step 1's dump, and about 6 MB gzipped. Measured after the split, they cost 6 to 10 s
(*Steps 2a and 2b, split*).

### Steps 2a and 2b, split, on `Mathlib`

Measured 2026-11-12, after the dumper branch was split (`STATUS.md`): step 1's dumper
(mathlib-ci `42b31a4`), 2a's (`95abf9e`), 2b's without `v` (`fc02166`) and 2b's (`9ea43d4`,
every field). On the laptop, at mathlib4 `079459b1486`, in two interleaved rounds, running
`lean` directly with `LEAN_SRC_PATH` set as `lake env` sets it:

| | step 1 | 2a | 2b without `v` | 2b |
|---|---|---|---|---|
| total, two rounds | 40 s, 21 s | 31 s, 27 s | 169 s, 155 s | 198 s, 198 s |
| peak RSS | 6.5–6.7 GB | 6.4–6.6 GB | 6.5–6.7 GB | 6.7 GB |
| `api.jsonl`, raw | 35.9 MB | 47.3 MB | 68.9 MB | 71.0 MB |
| `api.jsonl`, gzipped | 2.7 MB | 5.8 MB | 13.3 MB | 14.3 MB |
| `declsDiff.py`, peak RSS | 411 MB | 512 MB | 807 MB | 821 MB |

The first run, step 1's, seems to have paid for reading the oleans in. These times are half
of the 2026-11-11 session's or less (188 s and 409 s for step 1's and every field's), and
the peak RSS two to three times as high, for dumps with the same contents. Most of the
machine's memory was free this time, so the mapped oleans stayed resident. The 11-11 session was most
likely under memory pressure. So laptop times compare only within one session, and the
runner's are the ones that count.

On all of `Mathlib`, each dump is the full one with the fields it lacks deleted, byte for
byte, step 1's included. That holds on the laptop, and on the runner at mathlib4
`1d2d28f3e26`, where step 1's dump is master's own (run 43144654321). So the split changed no
value anywhere in `Mathlib`.

On the runner, from dry runs (*Where the dump's time lands in CI*): step 1's dump 22–31 s,
2a's 28–41 s, 2b's 200–329 s without `v` and 329–406 s with it. The hasher is 1.2 to 2 times
slower there than on the laptop, and varies by up to 1.6 times from run to run; the other
dumps are as fast as on the laptop. `v` costs 29–43 s on the laptop and, by the medians,
about 70 s on the runner.

### Where the dump's time lands in CI

From mathlib4's own runs, 2026-11-11 and 11-12. `post_steps` starts the dump in the
background, runs its other checks, and then waits for it. The background step's
`completed_at` is when the dump finished, so the jobs API gives the dump's own time.

"Test and lint" starts when `post_steps` does, after the build. In 12 recent successful
master runs, `post_steps` finished between 112 s before and 30 s after it, 26 s before in the
middle. So any dump that runs past the other checks by more than that slack makes
`post_steps` the workflow's slowest job, and every second more lands on every run.

Step 2a and 2b were measured on dry runs (2026-11-12): mathlib4 branches at master
`1d2d28f3e26` with only the `get-mathlib-ci` pin moved (`ci-api-dump-2a-dry-run`,
`ci-api-dump-2b-nov-dry-run`, `ci-api-dump-2b-dry-run`; runs 43165397023, 43165397265 and
43165396964), each `post_steps` run three times. Step 1 is the three master runs since #45710
and #45710's own dry run (`ci-api-jsonl-dry-run`, run 43084283531).

| | step 1 | 2a | 2b without `v` | 2b |
|---|---|---|---|---|
| the dump | 22, 22, 26, 31 s | 28, 36, 41 s | 200, 328, 329 s | 329, 401, 406 s |
| the other checks | 67–81 s | 68–85 s | 71–93 s | 85–95 s |
| waited for after them | 0 | 0 | 129–236 s | 244–312 s |
| `post_steps` | 192–209 s | 190–229 s | 317–482 s | 465–542 s |
| artifact, zipped | 3.1 MB | 6.2 MB | 13.4 MB | 14.4 MB |

**2a fits.** Its dump finished inside the other checks every time, and `post_steps` took no
longer than step 1's. On its first attempt, alongside "Test and lint", it finished 15 s after
it, within master's range.

**2b does not.** `post_steps` waits 2 to 4 minutes for it without `v`, and 4 to 5 with it, on
every run, as the estimate from the laptop had it (1.5 to 5). On the first attempts
`post_steps` finished 48 s and 350 s after "Test and lint", against at most 30 s on master.
To fit, the hasher would have to finish within the other checks, about 70 s: 3 to 5 times as
fast without `v`.

### Why the hasher is slow: it is interpreted

Measured 2026-11-15 on three hosted runners (mathlib-ci run 43747875988, branch
`api-fingerprint/hasher-profile`, mathlib4 `a906e4e0c09`, 363,006 declarations, 4 vCPUs
each: a Xeon 6975P-C, an EPYC 9V45 and a Xeon 8370C). `profile/HashProfile.lean` there is a
copy of 2b's hasher that needs only `import Lean`, so the same file runs under `lean --run`,
as the dumper does, and as an executable `lake build` makes in 3 s. Every pass's hashes agree
between the two.

| one pass over `Mathlib` | interpreted | compiled |
|---|---|---|
| types (`t`, `te`) | 124, 155, 232 s | 7.5–7.9, 9.5–9.6, 12.5–12.9 s |
| values (`v`) | 39, 47, 70 s | 2.7–3.0, 3.5–3.6, 4.4–4.6 s |
| `canonicalArgOrders` | 4.6, 5.8, 7.6 s | 1.0–1.6 s |
| `canonicalLevelParams` of each declaration | 2.8 s | 0.3 s |
| the import | 2.1–2.5 s | 0.9–1.7 s |

Compiled, the hasher is 13 to 18 times as fast: 10 to 17 s for types and values together.
End to end on the same runners, 2a's dumper took 26, 30 and 46 s and 2b's 204, 245 and
382 s, and the difference is the interpreted passes above.

What the item in `STATUS.md` asked about is not where the time goes. Against the same pass
unchanged, on either side:

* **`Level.normalize`** left out: 0 to 3% faster.
* **Proof erasure** left out: 8% faster compiled, no faster interpreted. Asking a `HashSet` of
  the 553,032 theorems in place of `env.find?`: 7% faster compiled, 1 to 4% interpreted.
* **The memo's scope.** A memo per expression hashes 35.4M nodes for the types and 10.6M for
  the values, with 4.9M and 1.7M hits. There are 15.9M and 7.8M distinct nodes, so a memo
  shared by every declaration could at best halve the work, and it is sound only for a
  subterm with no universe parameter: 0.8M of the distinct nodes each. Not worth having.
* **Tasks.** Types and values split over 1, 2 and 4 tasks: interpreted, 157–290 s, 87–190 s
  and 74–169 s, so 4 tasks are 1.7 to 2.1 times as fast; compiled, no faster at all
  (12.6, 13.0, 13.6 s). Not looked into: compiled, one task is fast enough.

### The hasher as an executable

Measured 2026-11-15 on three hosted runners (mathlib-ci run 43762091946, branch
`api-fingerprint/hasher-exe-timing`, mathlib4 `cbe1882f5b6`, 363,027 declarations; an EPYC
9V45, a Xeon 6975P-C and a Xeon 8370C, in that order below). `scripts/pr_summary/apiHasher`
is a Lake package with no dependencies whose executable writes `t`, `te`, `v`, `nu` and `uo`
by name, and the dumper's `--hashes FILE` copies them into its rows (`13bb27e`).

| on all of `Mathlib` | time |
|---|---|
| `lake --dir apiHasher build`, from the mathlib checkout | 2.2–2.3 s; 0.14 s when built |
| the hasher, types and values, with its import and writing | 15, 17, 20 s |
| the dumper with `--hashes` | 31, 32, 44 s |
| the dumper without `--hashes` | 27, 30, 40 s |
| 2a's dumper | 26, 30, 40 s |
| the hasher, then the dumper with `--hashes` | 44, 49, 63 s |
| the hasher and the dumper without `--hashes`, at once | 28, 31, 42 s |
| 2b's dumper, hasher interpreted | 209, 250, 370 s |

So 2b with `v` takes 14 to 23 s longer than 2a, against 3 to 5.5 minutes, and the join costs
2 to 4 s of that. Run at once on the runner's 4 vCPUs the hasher adds nothing to 2a's time,
but the dumper must then wait for its file: not built. The hasher's output is 39.3 MB, 10.2 MB
gzipped, and is not uploaded.

On every runner the dump with `--hashes` is 2b's byte for byte and the dump without is 2a's,
and four hasher runs wrote the same bytes. The same on the laptop at `724f52a7e07`, where the
times mean nothing: the hasher took 224–242 s of wall time for 15 s of CPU (the user,
2026-11-15: time on hosted runners only).

### The comparator on all of `Mathlib`

Measured 2026-11-16 on three hosted runners (mathlib-ci run 43787082041, branch
`ci-dev/api-comparator-timing`; an EPYC 9V74 and two EPYC 7763). The shipped comparator's 2a
half (`api-fingerprint/comparator`, `b162a53`) on dumps by #99's dumper of mathlib4 master
`d3b6d8f438c` (363,027 declarations, 47 MB), of the commit 10 before it (`bb3798b8ca9`, a day
and a half earlier) and of the commit 150 before it (`34603ccd1f9`, a week earlier). Each
pair three times on each runner.

| | time | peak memory |
|---|---|---|
| `compareApi.py`, any of the three pairs | 4.1–4.9 s | 546 MB |
| `declsDiff.py`, which runs today | 2.1–2.5 s | 493 MB |
| the dumper, for scale | 34–48 s | |

The time does not depend on the size of the delta: it is the reading of the two files.
Master against itself is "no API change".

| class | 10 commits | flagged | 150 commits | flagged |
|---|---|---|---|---|
| removed or renamed | 0 | | 38 | 24 |
| newly deprecated | 12 | 0 | 217 | 2 |
| deprecation withdrawn | 0 | | 1 | 1 |
| older deprecations re-pointed | 0 | | 1 | 0 |
| modules newly deprecated | 1 | 0 | 3 | 0 |
| new declarations | 55 | | 806 | |
| new modules, and modules split off | 4 | | 21 | |
| moved | 12 | | 118 | |
| attributes changed | 11 | 0 | 188 | 0 |
| docstrings, and module docstrings | 7 | 0 | 92 | 0 |
| `protected` changed | 2 | | 9 | |
| generated ↔ hand-written | 0 | | 3 | |
| auxiliary declarations (noise) | 6 | | 29 | |

Over 150 merged commits 27 items are flagged, which is the scale a reviewer could read. Of
the 24 removals, **11 are one change**: `NumberField.InfinitePlace.Completion` was a structure
and is now an abbreviation. Ten of the 11 are what Lean had made for it: `rec`, `recOn`,
`casesOn`, `noConfusion`, `noConfusionType` and `ctorIdx`, and its constructor's `inj`,
`injEq`, `noConfusion` and `sizeOf_spec`. The eleventh, `delabOfCompletion`, is a delaborator
written by hand. Its constructor `ofCompletion` and field `toCompletion` survive as deprecated
definitions, as do its lemmas, so the author deprecated everything people write. The name
survives, so nothing folded the ten under it, and nothing said that its kind changed, since
`k` was not compared for a surviving name. The other 13 removed names were not looked at one
by one. The 14 unflagged removals are instances.

**A change of kind listed** (2026-11-15; `DESIGN.md`, *Change classes*): now "kind changed",
with what Lean made for the old or new kind in its `made_by_lean`, and those names neither
removals nor additions. On the same pair, prototype and shipped half alike: **17 flagged**,
and three changes of kind. `Completion` carries its 10; `AlgebraicGeometry.Scheme.PartialMap.IsOver`
and `MeasureTheory.NoAtoms`, definitions made classes, carry `rec`, `recOn` and `casesOn`
each, which had been 6 of the 806 new declarations. `delabOfCompletion` is still flagged.
Which suffixes Lean makes was read off the dump of `d3b6d8f438c`: under each of its 4,128
inductive types, `rec` and `casesOn` (all), `recOn` (4,057), `noConfusion`,
`noConfusionType` and `ctorIdx` (2,087), `ctorElim` and `ctorElimType` (170), `below` and
`brecOn` (133), and `rec_1`, `below_1`, `brecOn_1`, … for nested types; under its 5,061
constructors, `noConfusion` (2,219), `sizeOf_spec` (1,883), `inj` and `injEq` (1,652),
`elim` (567) and `hinj` (3). Every `elim` and `noConfusion` under a constructor sits on its
constructor's or its type's line, and `inj`, `injEq`, `sizeOf_spec` and `hinj` have no line,
so none is written by hand. The one `eta`, `QuaternionAlgebra.mk.eta`, is, and is left out.

The dumps and the three deltas are in
`~/.cache/mathlib-api-fingerprint/full-dumps/timing-43787082041/`.

### `semhash`

On the same laptop, `semhash` hashes the whole import cone of a fixture's modules (205k–330k
constants) in 4.5–7.5 s, after a 2–5 s import. The full `Mathlib` environment (~750k
constants) should therefore take well under half a minute, small next to the fingerprint
walk. `semantic_hash` itself reports ~8 s for 750k constants on 32 cores.

### `--entries` against the full import

Checked 2026-10-31 in `.worktrees/api-probe` at `91cc66b80f7` (v4.36.0-rc1), the head of
#44425:

| compared with the full import | rows | result |
|---|---|---|
| the #44425 head modules, against `data/fixtures/44425.head.jsonl` | 195 declarations, 2 modules | identical on every field except `s` |
| all 603 Mathlib modules in those modules' import cone | 34,244 declarations, 603 modules | byte-identical |
| `entriesCheck/`: the cases the cone lacks | 41 rows | byte-identical |

The cone exercised 26,833 `simp` lemmas, 3 `simp ←`, 701 `norm_cast`/`push_cast`, 12,488
instances, 149 `ext` and 10,014 translations. It had no reducibility set from another module,
because Lean refuses that without `set_option allowUnsafeReducibility true`. `entriesCheck/`
covers that case, along with:

* `simp ←` added in a later module;
* `attribute [-simp]`, which is not persisted;
* a second instance priority;
* `scoped` attributes;
* a realised `match_1.congr_eq_1`;
* `mt`, added 2026-11-17: a `meta def` and a parser made by `syntax`, both `meta` either way
  (43 rows, byte-identical, at `724f52a7e07`).

Two fields broke on the way and are now handled:

* `rs` for `…match_1.congr_eq_N` (8 rows), because `isReservedName` asks the matcher-info
  extension;
* cross-module reducibility.

And what `--entries` cannot do, measured:

* Without the delaborator, 142 of the fixture's 195 types pretty-printed differently.
* `--attrs-out` listed 187 attributes against 317.

### Step 1: `api.jsonl` on all of `Mathlib`

Measured 2026-11-01 on all of `Mathlib` at mathlib4 `079459b1486`, with step 1's dumper
(mathlib-ci #98):

* the old and new dumpers' `decls.txt` byte-identical, and the same 360,406 names in
  `api.jsonl`;
* 35.9 MB raw and 2.7 MB gzipped, against 1.8 MB gzipped for `decls.txt`;
* no measurable cost on the laptop: 81–101 s against 86–95 s for the old dumper, with run to
  run noise of about ±10 s;
* `declsDiff.py` reads both sides in 1.3 s, peaking at 581 MB.

### Constants a statement mentions

Measured 2026-11-11 for the option not taken in `CI_INTEGRATION.md`, *Step 2*: a list per row
of the constants a type mentions, so that the comparator could excuse references to names the
PR renamed. In `.worktrees/api-probe` at #45865's `e9b576f` (v4.36.0-rc2), `loadExts :=
false`, by a throwaway script calling `Expr.getUsedConstants` on each type and body (not
kept). Eight modules, chosen to spread across the library: `Algebra.Group.Defs`,
`Order.Bounds.Basic`, `Analysis.Normed.Group.Basic`, `Topology.Algebra.Module.Basic`,
`CategoryTheory.Limits.Shapes.Pullback.HasPullback`, `LinearAlgebra.Matrix.Determinant.Basic`,
`MeasureTheory.Integral.Lebesgue.Basic` and `RingTheory.Ideal.Operations`. Their 1,545
declarations pass the dumper's `isReasonable`; 128 are definitions.

* A type mentions 14.4 distinct constants on average, 11.3 of them defined in `Mathlib`, and
  at most 44. Mathlib constants per type: none for 9 declarations, 1–2 for 33, 3–5 for 151,
  6–10 for 559, 11–20 for 692, 21–40 for 99, 41–44 for 2.
* A definition's body mentions 15.8, 12.3 of them in `Mathlib`.
* The `Mathlib` ones as a list of names, `"tc":[…]`, with rows sorted by name: 254 bytes a
  row raw and 12.9 gzipped (`gzip -9`, against the same rows with only `n`).
* At 352k rows, about 90 MB raw and 4.5 MB gzipped for the types alone, against 35.9 MB and
  2.7 MB for all of step 1's `api.jsonl`. A sample this small gives an order of magnitude.

### Proofs changed, and the PR's diff

Measured 2026-11-18 by `proofsTouched.py`, for the proof class at step 4 (`STATUS.md`, item
4). The class lists a theorem whose `pf` moved while its statement held. `pf` resolves each
constant a proof cites by its content, so a theorem the PR never edited is listed when
something its proof goes through changed. On all of `Mathlib` that would be every such
theorem downstream (#46064's write-up, *Proofs*). The measurement counts how many listed
theorems the PR's diff touches. It covers the 12 recordings with proof changes, using
`git diff -U0` between each recording's commits, with each declaration's span read from the
head's source.

| recording | proofs changed | touched | why the rest changed |
|---|---|---|---|
| #45118, a golf | 1 | 1 | |
| #38489 | 1 | 1 | |
| #44647, `to_dual` | 6 | 6 | |
| #43348, a file split | 11 | 10 | 1, `IsPGroup.isNilpotent`, not traced |
| #46072, `by exact` removed | 6 | 1 | 5 are `semhash` noise (*Case studies*); the 1 touched is the one proof that is another term |
| #45302, a move | 3 | 0 | not traced |
| #45097, lemmas generalised | 12 | 2 | 10 cite a lemma the PR restated: `Finset.measurableSet_biInter` is `s.finite_toSet.measurableSet_biInter h` at both commits, and reaches `MeasurableSet.biInter` |
| #45526, hypotheses removed | 67 | 24 | 43 likewise, sampled: `Algebra.TensorProduct.algebraMap_apply'` rewrites with `algebraMap_apply`, which lost `[SMulCommClass R S A]` |
| #46064, `MemLp` redefined | 50 | 14 | 36 go through `MemLp`, whose value changed |
| #44011, `set_option` removed | 70 | 59 | 11 elaborate differently: e.g. `PreservesZeroMorphisms` instances written `where`, with no fields, filled in by a default |
| #45277, `set_option` removed | 180 | 96 | 84 elaborate differently: e.g. `truncGEMap_id` is `simp [truncGEMap, truncGE]` at both commits, and the PR made what it unfolds `@[implicit_reducible]` |
| **total** | **457** | **228** | |

Every theorem left out is in a file the PR touched, outside the lines it touched. None is a
proof a reviewer would act on, since whether it still compiles is the build's question. The
last two rows weigh against resolving a proof's references by name: there the proof's own
term changed. At library scale, a PR that changes attributes or reducibility would list
every proof downstream whose `simp` or instance search now runs differently.

The span matters. Of the 457, the diff touches this many under each span:

| span | touched |
|---|---|
| from the name's line down to the next line at column 0 | 209 |
| from the name's line down to the next line that starts a declaration, about what the gaps between consecutive `l`s give | 226 |
| as the first, with the lines directly above the name at column 0: attributes, docstring, `set_option … in` | 228 |

A pure deletion counts against the lines on both sides of it. Otherwise a removed
`set_option … in` above a name counts against the declaration before it. Counting only the
line before a deletion, the first span touched 194.

### Fields spread over several files

Measured 2026-11-19 for `ARCHITECTURE.md`, which proposes a file per process that dumps, joined
by name in the reader, rather than one file. The question was what reading costs when a dump's
fields are spread over several files. `layoutBench.py` splits one dump into each layout, then
reads and merges each in a fresh process, best of 3. The dump is the 2b dry run's,
`~/.cache/mathlib-api-fingerprint/full-dumps/2b/api.jsonl`: master `1d2d28f3e26`, 362,720
declarations and 8,705 modules, every 2b field but `mt`. **On the laptop**, so only the ratios
mean anything (the user, 2026-11-15: time on hosted runners only):

| layout | files | raw | gzipped | read one side | peak memory |
|---|---|---|---|---|---|
| one file, as today | 1 | 71.5 MB | 14.4 MB | 1.0× (0.78 s) | 390 MB |
| the hashes apart, every row in both, as 2b's hasher writes them | 2 | 87.0 MB | 16.0 MB | 1.4× | 462 MB |
| one per group of fields, a row only where it has a value | 7 | 101.9 MB | 17.5 MB | 1.9× | 446 MB |
| one per group of fields, every row in each | 7 | 164.5 MB | 25.5 MB | 3.6× | 454 MB |
| one per field, a row only where it has a value | 16 | 169.6 MB | 25.8 MB | 3.9× | 427 MB |
| one per field, every row in each | 16 | 303.8 MB | 43.0 MB | 7.9× | 386 MB |

The groups are `ARCHITECTURE.md`'s features: names (`k`, `m`, `l`, `rs`), deprecations (`dep`,
`al`), attributes, docs, modifiers (`p`, `g`), translations and statements (the hashes). Each
file repeats every name it has a row for, which is where both the time and the size go: a
file is read once per row, and the names do not compress away.

So a second file costs about 0.4 of the one file's read per side, and 1.6 MB gzipped. For
scale, the whole comparator takes 4.1–4.9 s on hosted runners (*The comparator on all of
`Mathlib`*), in a workflow with no tight time limit. A file per field costs 4 to 8 times
the read and 2 to 3 times the artifact, and buys nothing that a file per process does not.

What a file per process buys was measured before (*The hasher as an executable*). On hosted
runners, the hasher then the dumper with `--hashes` took 44–63 s. The two at once, each writing
its own file, took 28–42 s, which is 2a's time. The join is what makes them run one after the
other, and it costs 2–4 s itself.

### The core compiled, and a project script that imports it

Run 2026-11-19 as `ARCHITECTURE.md`'s probe (*The probe that decides the Lean layout*). It asks
two things:
* (a) whether a compiled executable reads the Lean-core extensions' entries as `lean --run`
  does;
* (b) whether a `lean --run` script can import a module of the core's package beside
  Mathlib's.

`coreProbe/` holds the probe:
* **The package.** A copy of `apiHasher`'s, with no dependencies. `CoreProbe.lean` is #99's
  dumper (`6d4d41a`) without what needs more than `import Lean`, and `Main.lean` is its
  executable. The definitions are unchanged, except two:
  * `d` hashes every docstring;
  * the file writer and the empty-extension gate are pulled out, for the project script to
    share.
* **`ProjectProbe.lean`**, the project script. It imports `CoreProbe` beside
  `Mathlib.Tactic.ToDual`, `ToAdditive`, `Batteries.Tactic.Alias` and `ImportGraph`. It
  writes `x`, `al`, `dg` and `imports.json` through the package's `reasonableDecls`, `gate`
  and `writeDumpFile`. `dg` is true where the docstring is the one `alias` generates.
* **`run.sh`** runs #99's dumper, then the core and the project script at once.
* **`compare.py`** merges the two new files by name and reads `d` as empty where `dg` is true.
  It then compares the result with #99's rows and header.

The runs were on mathlib4 `724f52a7e07`, the test dump's commit (v4.36.0-rc2), in
`.worktrees/arch-probe`, with the oleans of the roots' import cones:

| roots | rows | what the rows exercise | the merged files against #99's dump |
|---|---|---|---|
| the test dump's two | 414 | `k`, `l`, `m`, `p`, `d`, `g`, `x`, `al`, `mt`, `md`, `src`; in `a`, `simp`, reducibility, instances, `defeq` | the same, and #99's dump is the recorded test dump byte for byte |
| those two and 11 more | 1,592 | also `rs` (22), `dep` (126), `dm` and `imp` (2), `norm_cast`, `push_cast`, `ext`, `simp-unfold` | the same |
| `Mathlib.Tactic.Linter` | 118 | `imports.json` (25 modules); no translation in the cone, so both dumpers' gates leave out `x`, each with the same warnings | the same, `imports.json` byte for byte |

The 11 roots were picked from the 2b dry run's dump as the modules with the smallest import
cones that have each field not yet exercised:
* `Order.BooleanAlgebra.Set` and `Data.Set.Basic`;
* `Data.Nat.Log` and `Logic.Function.Basic`;
* `Data.List.Induction` and `Data.Tree.Basic`;
* `Data.Rat.Init`, `Data.Nat.Cast.Defs` and `Algebra.Notation.Defs`;
* `Tactic.Linter.DeprecatedModule` and `Tactic.Linter.AuxLemma`.

So both hold on these roots:
* **(a)** The executable reads every Lean-core field as #99's dumper does. That includes
  `isReservedName`, whose predicates are registered when Lean initialises.
* **(b)** A `lean --run` script can import the package's module. The package's
  `.lake/build/lib/lean` goes ahead of `lake env`'s `LEAN_PATH`. The package's definitions
  then run interpreted. So the project script and the core can share one definition of which
  declarations are dumped, and one writer.

**On all of `Mathlib`, on hosted runners**, both hold too. This was mathlib-ci run 44593787339,
on 2026-11-19, from the branch `ci-dev/api-arch-probe` (`7cde8bb`: #99's tip with the probe
and `arch_probe.yml`). It dumped mathlib4 `70cebc908bc`, the last master commit on v4.36.0,
which has 364,321 declarations and 8,729 modules. On each of three runners, the merged files
were #99's dump row for row, and `imports.json` was the same bytes. Each process ran alone,
and then the two new ones ran at once, in two rounds:

| runner | #99's dumper | the core | the project script | both at once |
|---|---|---|---|---|
| EPYC 9V45 | 26.9, 25.6 s | 11.4, 11.6 s | 19.2, 19.9 s | 19.9, 20.2 s |
| EPYC 9V74 | 36.2, 34.4 s | 13.7, 13.5 s | 25.2, 24.7 s | 25.1, 26.1 s |
| EPYC 9V74 | 35.5, 34.7 s | 14.2, 13.6 s | 25.1, 25.2 s | 25.7, 25.5 s |
| peak memory, as `time -v` reports it | 9.3 GB | 6.8 GB | 9.2 GB | |

* **The project script is the slow one.** Run at once, the two take as long as it does alone:
  20–26 s, against 26–36 s for #99's dumper. It writes only `x`, `al`, `dg` and
  `imports.json`, so most of its time is presumably the import, with Mathlib's tactic
  modules, and interpretation; that was not measured apart.
* **The core alone takes 11–14 s**, all of the Lean-core fields included.
* **Building the core** with `lake --dir` took 2.5–2.8 s, and 0.14 s once built.
* **Sizes, gzipped:** 5.84 MB for #99's `api.jsonl`. The new `api.jsonl` is 5.78 MB and
  `api.mathlib.jsonl` 0.34 MB, 6.11 MB in all, with rows for 32,406 declarations.

On the laptop, with the 13 roots, #99's dumper took 8.7 s at 2.2 GB peak. Run at once, the
core took 1.2 s at 0.85 GB, and the project script 3.1 s at 2.3 GB. Only the ratios mean
anything.

**PR 1's `dump.sh` on all of `Mathlib`**, on the laptop on 2026-11-20, with the names feature
alone (`api-fingerprint/core` at `608d6f1`). It dumped mathlib4 `5f78f9ce46f`, master on
v4.37.0-rc1, which has 366,018 declarations and 8,730 modules. The files merged equal #99's dump
(`6d4d41a`) on `n`, `k`, `m`, `rs`, `l`, `mod` and `src`, row for row (374,748 rows), and
`imports.json` is the same bytes (`dumpPortCheck.py`). Neither dump warned. So #99's dumper,
the core and the Mathlib script all run on v4.37.0-rc1 unchanged.

### PR 0 on hosted runners

Run 2026-11-24, as `ARCHITECTURE.md`, *PR 0*, plans its check of time and memory. This was
mathlib-ci run 45502337503, from the branch `ci-dev/api-refactor-timing` (`432da53`: PR 0's tip
`c758698` with `refactor_timing.yml`), pushed with the user's yes. It ran on three runners, each
ubuntu-26.04 with 4 vCPUs, 16 GB and Python 3.14.4. PR 0 was measured against mathlib-ci master
`b712eb8`, on mathlib4 master `aad247f928b` (v4.37.0-rc1), with 366,447 declarations and 8,735
modules.

**The dump.** `dump.sh` against master's `dumpReasonableDecls.lean --out-dir`, in two rounds,
with the order swapped in the second. `apidump/.lake` was removed before each `dump.sh`, so the
core was built from nothing, as it will be in every CI run.

| runner | master's dumper | `dump.sh`, the build included |
|---|---|---|
| Xeon Platinum 8573C | 22.2, 21.0 s | 19.5, 19.9 s |
| EPYC 9V74 | 18.7, 18.4 s | 16.2, 17.2 s |
| Xeon 6975P-C | 18.4, 17.4 s | 15.9, 16.1 s |
| peak RSS of the largest process (`time -v`) | 9.5 GB | 8.2 GB |
| largest rise in memory in use (`free`'s "used", every 0.2 s) | 2.2–2.7 GB | 2.6–2.8 GB |

* **`dump.sh` was faster in every round:** by 2.5–2.7 s when master's dumper ran first, and by
  1.1–1.3 s when `dump.sh` did.
* **Building the core** took 2.7–3.0 s from nothing, and 0.14 s once built.
* **The two directories were the same bytes** on all three runners: `api.jsonl`, 36,494,766
  bytes, and `imports.json`, 412,287 bytes.
* **Memory.** Run at once, the two processes raised memory in use by 0.1–0.5 GB more than
  master's one process. Peak RSS counts the mapped oleans, so it does not add across the two.
* **On older commits too.** For the comparison below, `dump.sh` also built the core and dumped
  `c3f47a8ee91` (v4.36.0) in 19.1–24.5 s, and `ad205c14a0c` in 16.3–19.8 s.
* **Not measured: contention.** The runner was otherwise idle. In mathlib4, `post_steps` runs
  the dump beside its other checks, where step 1's dump took 22–31 s (*Where the dump's time
  lands in CI*). `dump.sh` keeps two cores busy where master's dumper kept one. The switch's
  mathlib4 PR is where that gets measured.

**`declsDiff.py`.** master's and PR 0's, with the flags the `decls-diff` action passes, three
times each. The pairs were `aad247f928b` against itself, against 10 commits back
(`ad205c14a0c`: +19 −4), and against 150 back (`c3f47a8ee91`, v4.36.0: +2,777 −70, past the
200-row cap).

| runner | master's | PR 0's |
|---|---|---|
| Xeon Platinum 8573C | 1.76–1.83 s | 2.45–2.52 s |
| EPYC 9V74 | 1.68–1.75 s | 2.45–2.47 s |
| Xeon 6975P-C | 1.45–1.51 s | 2.08–2.14 s |
| peak RSS | 386–387 MB | 402–404 MB |

* **PR 0's is 0.6–0.8 s slower and 16 MB larger.** The size of the delta makes no difference:
  every pair took the same time within 0.05 s. The 411 MB baseline of *Steps 2a and 2b,
  split, on `Mathlib`* was the laptop's; on these runners, master's took 387 MB.
* **The outputs were the same** in all nine pairs of runs on each runner: the four files, what
  was printed, and the exit code.

## Reference

* **Test commits.** #42362 = `7bd8067d23d8` (base `df0e56f998c`); #40040 = `d390e9b73ccc`
  (base `1f5dc56d5f6`). All four checkouts are on `leanprover/lean4:v4.33.0-rc2`.
* **Probe module.** `Mathlib.Order.Bounds.Basic` has a small import cone (157 cached modules,
  407 build jobs), and it uses `to_dual`, `@[simp]`, `(attr := simp)` and `to_dual none`.
* **The 60 candidate commits** span 15 distinct toolchains: 11 on v4.30.0-rc1, 10 on
  v4.29.0-rc6, 8 on v4.33.0-rc2, and so on. The `Mathlib/Tactic/Translate/*` layout is stable
  across all 60, so only Lean core API drift threatens the dumper on older toolchains.
* **Re-validated 2026-08-31 on v4.34.0-rc2.** The dumper ran unmodified, and re-running it on
  v4.33.0-rc2 reproduced `data/42362-head.jsonl` byte for byte.
