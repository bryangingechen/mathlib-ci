# API fingerprints: findings

The experiment's record: what was measured, on which commits, and what it showed. How the
prototype works now is in `DESIGN.md`; the plan is in `CI_INTEGRATION.md`. The experiment ran
in two phases:

1. **The `to_dual` question** (2026-08-13 to 08-31). Could a CI check mechanically confirm
   that a PR does nothing but delete hand-written additive/dual duplicates and add
   `@[to_additive]` / `@[to_dual]` tags to their originals? Written up, with the reasoning:
   <https://claude.ai/code/artifact/c2d166a8-6284-4f76-930a-1675145e2677>.
2. **Shapes beyond `to_dual`** (from 2026-10-29). Use the same comparison to classify every
   PR's API changes in the PR-summary comment.

Measurements of cost and of `--entries` are collected at the end.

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
the peak RSS two to three times as high, for dumps with the same contents. The machine has 16 GB, of which
66% was free this time, so the mapped oleans stayed resident. The 11-11 session was most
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

### Statements from the base's oleans

Measured 2026-11-27 on the laptop, for `OLEAN_PLAN.md` (P1 to P3; its *Results* has each
recording in detail). `oleanProbe/oleancheck` imports the head's `Mathlib`, reads the base's
public `.olean` of each module whose public `.olean` hash differs, and grades each constant
against the head's: structurally (as they are, with universes renamed, with proofs erased,
and up to the implicit arguments of constants whose types changed), then by `isDefEq`.

| PR | modules | recall | noise beyond `proofs` | the check | base archives by name |
|---|---|---|---|---|---|
| #46072 | 9 | 0 of 0 | 0 | 0.23 s | 1.1 MB, 0.29 s |
| #44011 | 17 | 0 of 0 | 0 | 0.52 s | 1.7 MB, 0.31 s |
| #45277 | 140 | 78 of 78 | 1 (a binder now named) | 2.4 s | 8.4 MB, 0.56 s |
| #45083 | 3 | 4 of 4 | 0 | 0.10 s | 0.6 MB, 0.30 s |
| #45526 | 136 | 388 of 388 | 0 | 6.6 s | 12.5 MB, 0.66 s |
| #46196 | 16 | 5 of 5 | 0 | 0.05 s | 1.4 MB, 0.33 s |

The check excludes the import (15–20 s cold on this laptop; 0.9–1.7 s on hosted runners in
*Why the hasher is slow*), and its peak RSS was 2.6–3.0 GB.

* **Recall is complete** against the dumps' `t` and `te`, and `v` and names too.
* **Proofs must be erased**, as the dumper's hasher erases them. `isDefEq` alone absorbed
  #46072's 8 proofs inside definitions, but only because the base's `_proof_n` names resolved
  to the head's constants of the same name.
* **A public `.olean` exports theorems and unexposed definitions as axioms**; the declared kind
  is in `privateConstKindsExt`'s entries.
* **T2 splits by a structural flag.** #45277's 54 instance paths all compare equal with
  instance-implicit arguments erased; #46196's 5 coercion swaps do not, and are defeq only at
  `default`. #45526's 21 differ only in a constant that lost an argument in the PR.
* **The public `.olean`'s hash selects every change to statements, values, attributes,
  deprecations and names** in the six. Docstrings, module docstrings and declaration ranges are
  exported to `.olean.server` only, and `meta` markers to `.olean.private` only.
* **Freeing the environment at exit cost 20 s** after a cold import (#45526); the checker now
  leaks it.

**On hosted runners** (P4, `OLEAN_PLAN.md`, *Cost on hosted runners*). mathlib-ci run
46100459286, from `ci-dev/api-olean-timing` (`f7d9363`), pushed with the user's yes. Three
runners, ubuntu-26.04 with 4 vCPUs and 16 GB: EPYC 9V45, Xeon Platinum 8573C, Xeon 6975P-C.
Each ran the steps as a PR's job would, against base `c1cc962aa0e`'s hash list.

| case | modules | selection | base archives, fetch + unpack | the checker, wall | peak RSS |
|---|---|---|---|---|---|
| narrow, #46072 | 9 | 0.34–0.63 s | 1.1 MB, 0.16–0.28 s | 1.7–2.3 s | 4.7 GB |
| wide, #45526 | 136 | 0.18–0.49 s | 12.5 MB, 0.76–1.17 s | 7.9–13.6 s | 4.8 GB |
| every module | 8,685 | 0.14–0.19 s | 425.9 MB, 34–48 s | 76–145 s | 7.2–7.4 GB |

* **The rows were the laptop's**, apart from the timings. Checking every module gave exactly the
  wide case's 495 rows: the 8,549 modules whose public `.olean` hash is unchanged reported
  nothing.
* **The checker's import took 0.95–1.7 s**, and 8–24 s in the every-module case. There it read
  1.8 GB from disk, after the base's 8,685 archives had been unpacked. Its first pass, finding
  the constants whose types changed, was 45–87 s of that case's checking.
* **Building the checker** took 3.8–4.9 s from nothing, 0.14–0.15 s once built.
* **Against `post_steps`.** Suppose the checker ran after the dump, beside the other checks. The
  narrow case would add 6.1–8.1 s and the wide 13–20 s, building included; both chains would end
  before the other checks' 67–95 s. Every module would add 115–199 s, up to about 2.7 minutes
  past them. Not measured: contention with those checks for the 4 cores.

**The base's dump from the base view** (P5, `OLEAN_PLAN.md`, *The base view*). Lean's
`importModules` takes the files to read for any module (`arts`). Given the base's archives of
every module whose `.olean`, `.olean.server` or `.olean.private` differs, it imports the base's
environment from the head's build, since every other module's files are the same bytes on both
sides. The dumper run on that, with `--arts`, gave each of the six recordings' base dumps:
every recorded row, in every field but a module's `src`, which hashes the head's sources there.
That took the base's archives of 28 to 873 modules, 2.1 to 68 MB, and no checkout or build of
the base.

* **On all of `Mathlib` against a real base** (#44270, v4.35.0-rc3), the dump from the base
  view equalled the dump from the base's own build on all 357,601 declarations and 8,595 module
  rows, every field but 3 modules' `src`. It needed 852 modules' archives, 46 MB.
* **#44270 changed an entry type the dump decodes:** it added `unfold : Bool` to
  `TranslationInfo`, the entry type of `to_additive`'s and `to_dual`'s translations. Read with
  the head's type, every base entry still gave the right `translation`, and `unfold` read as
  `false`, a field the base's objects do not have. That is luck of layout: the field comes
  after the others.
* **The guard compares types, not modules.** By module, it fired on #46196, whose
  `Translate.Reorder` changed only in function bodies. By type (`oleancheck --guard`), it
  compares the entry type and the inductive types inside it with the base's: on #46196 every
  extension decodes, and on #44270 the translations are compared as bytes only. As bytes, every
  module holding translations differed (669 and 191), since every entry's layout changed; alias
  entries were the same bytes in all 852 modules.
* **One process can hold the head's environment and the base view's.** The second import took
  14–19 s on the laptop, against 4–14 s alone, and peak RSS stayed within the laptop's own
  spread, 3.0–4.7 GB.

### A renderer in Lean

2026-11-28, on the laptop (`OLEAN_PLAN.md`, *The renderer's cost*; `renderProbe/`). After the
user chose (d), with rendering in Lean once its cost was measured:
* **A port of `apidiff`'s Markdown rendering writes the Python's bytes.** It covers the paths a
  delta at names' fields takes, in 826 lines of Lean. On the 35 recordings' deltas and two
  of all of `Mathlib`, rendered three ways each, all 111 outputs were equal.
* **It is faster, and lighter on the largest deltas.** On 96–114 MB deltas, with 356k–366k
  items, it took 1.2–1.8 s and 0.58–0.67 GB, against the Python's 1.9–3.6 s and 0.63–1.30 GB.
  On a real PR's delta, under 0.01 s against 0.35–0.53 s.
* **The binary must import only `Init` and `Std`.** Then it is 3.2 MB, 0.8 MB gzipped. One that
  imports `Lean.Data.Json.Parser` is 116 MB, since an executable links its whole import closure.
* **`Lean.Json` cannot read the delta as written:** it sorts an object's keys, and the delta
  gives its sections' order by its keys' order. Python's Unicode `\s` and `\w`, and SHA-256 for
  GitHub's anchors, the renderer does itself.
* **On hosted runners** (run 46124757433), the renderer took 1.21–1.50 s and 704 MB on a 114 MB
  synthetic delta, and wrote the Python's bytes on the 35 recordings' deltas. Its Linux binary is
  7.1 MB, 2.0 MB gzipped, links only glibc, and builds reproducibly. A 5.3 MB release asset
  downloaded in 0.24–0.27 s. A toolchain took 14–19 s, and the Actions cache did not make it
  faster, so the posting workflow should download the binary rather than build it.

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
