# Case study: #40964, `chore: explicitly specify free universes in TopCat and friends`

| | |
|---|---|
| PR | [#40964](https://github.com/leanprover-community/mathlib4/pull/40964), by grunweg, from a fork; opened 2026-06-23, and open when recorded on 2026-11-10, with one review (a comment), no approval, and `merge-conflict` |
| head | `1144844f8ec4` (2026-10-09): the PR's newest commit, a merge of master, whose `Build` succeeded |
| base | `a02a63c2100a` (2026-10-09), its merge base with master |
| toolchain | v4.35.0-rc4 |
| size | 6 modules modified and a test file; +117 −114 lines |
| run | 126 s with `caseStudy.sh 40964 WORKTREE OUTDIR`, run from a copy of this directory whose `apiFingerprint.lean` drops `(log := .unlogged)`, which v4.35 does not have (`DEVELOPING.md`, *Gotchas*). A first run with the unpatched dumper failed at the dump, after fetching the base's 2,518 oleans from the cache. Re-dumped the same day, in 201 s, with the hash change this case study led to (*After the hash change*), and again, in 60 s, with the erased-levels hash and trimmed docstrings (*Universe changes told apart*) |

The PR writes out universes that Lean used to infer: `TopModuleCat R` becomes
`TopModuleCat.{v} R`, `Scheme` becomes `Scheme.{u}`, `TopCat` becomes `TopCat.{u}`, and so on,
in `ModuleCat/Topology/{Basic,Homology}`, `AlgebraicGeometry/{Scheme,Spec}`,
`Continuous/TopRep` and `Topology/Specialization`. It follows a Zulip thread about avoiding
free universe variables. `!bench` gave −16 to −19% instructions for
`ContinuousCohomology.Basic` and −13% for `ModuleCat.Topology.Basic`.

The PR asks for exactly what this comparison can check. The author, on 2026-06-25: "Is there
a way to make the Lean declaration diff more helpful? For instance, by flagging all the
declarations where the pretty-printed form with universes changes (which in turn implies the
others are fine)?" The one review, by felixpernegger on 2026-07-16: "it s hard to check by hand
if this doesnt accidentally de-generalise a declaration. I.e. if we replace `{X Y: ModuleCat
R}` `{X Y: ModuleCat.{v} R}` it is not immediately clear (to me) that `X` and `Y` really must
have the same universe. [...] is there some easier/more automatic way to check nothing gets
de-generalised except hand picking each one and/or guessing?" The author replied with a plan:
`#guard_msgs in #check foo` under `pp.universes` for every declaration touched, run before and
after, where "there will be universe names introduces and the diff will change spuriously:
those need more scrutiny". Nothing has been posted since, apart from the merge-conflict bot.

`40964.md` is the report: the `#### Declarations diff (Lean)` section that the comparison would
put in the PR's summary comment.

## Result

**The answer to the review: nothing is de-generalised, or generalised.** In the six modules,
each of the 533 declarations has the same type, and each definition the same body, up to the
names of its universes, the order it declares them in, and how a level is written. None gained
or lost a universe. The comparison's hashes nearly say so, but not quite (below), so this was
checked with `univProbe.lean`, which hashes as the dumper does with two differences (*How it
was checked*).

**The one change to the API is one nobody has mentioned: 45 declarations declare their
universes in another order** (*45 declarations with their universes in another order*).
`TopModuleCat.Hom.hom.{a, b}` used to put the ring in `Type a`, and now puts the module there.

**One `TopModuleCat` instance was missed**, `instModuleHom`, whose module universe is still
free, though the author's commits say `TopModuleCat` is done (*What is still free at the
head*). Across the six modules, 209 declarations had a free universe at the base, and 111 do
at the head, nearly all in `Scheme` and `TopRep`.

**The report got all of this wrong, and now gets it right.** CI's Lean diff says "No
declaration differences", which is true of names. As first recorded, the comparison said
**"Shape: mixed (statement changes + docstring changes)"**: 4 statements changed, 39
definition bodies changed, 1 docstring change, and 85 statements "differing only in instance
paths", not counted. None of the 128 is a change, none involves an instance path, and the 45
reorders were not reported (*What the report said, and why*). Since the dumper and comparator
were changed the same day, twice, it says **"Shape: universe reorders"**: the 45 reorders, each as
"universes `.{u, v}` → `.{v, u}`", and nothing else. Nothing is flagged for attention, which
is right. The docstring, a `-/` moved onto the line before, is no longer a change. And nothing
is listed as *statements changed only in their universes*, which is the answer to the review:
that is where a de-generalisation now goes, as a commit made on the PR's head for the purpose
shows (*Universe changes told apart*). Until then, it would have been filed under T2, as an
instance-path difference, and not counted.

## How it was checked

The dumper's type hash `t` already ignores the names of a declaration's universes and the order
it declares them in: it numbers them by first appearance in the type (`DESIGN.md`,
*Hashing*). It does not ignore the order of the universe arguments it passes to other
constants. A type that mentions `TopModuleCat.instCategory.{u, u_1}` at the base mentions
`TopModuleCat.instCategory.{v, u}` at the head, because that instance's own universes were
reordered. The universe arguments are the same, but in another order, so the hash differs.

`univProbe.lean` (in this directory) hashes as the dumper did, but puts each constant's
universe arguments in that constant's canonical order, first appearance in its type, and
normalises each level first. The dumper now does the same: on the 100 names below, its `t`
and `v` equal the probe's `ct` and `cv` at both commits. On both sides, for every
declaration in the six modules, the probe also records the universes in declared order
(`lp`), and the type printed with `pp.universes` (`su`). `40964.{base,head}.univ.jsonl` are
its output for the 97 declarations in the first recording's pruned dumps and the 3 reordered
ones they left out.

| | changed at the head |
|---|---|
| `t`, the dumper's type hash, before the change | 89 |
| `v`, its value hash, before the change | 39 |
| `st` and `pi`, `semhash`'s | 89 and 39, the same declarations |
| with each constant's universe arguments in canonical order | 1 type and 1 body |
| also with levels normalised | **none** |

The one type left is that of `instIsRightAdjointTopCatForget₂…`, the instance built from
`freeAdj`, and the one body is `freeAdj`'s. Where the base has
`forget₂.{…, (max u v) + 1, max u v}`, the head has `max (u + 1) (v + 1)`: the same level,
written another way. The head writes `TopCat.{max u v}` where the base left it to unification.

The 444 declarations whose `t` is the same on both sides are the same by the dumper's own
hash. Theorems' proofs are not compared, but a proof cannot make a statement less general.
The test file `MathlibTest/CategoryTheory/ConcreteCategory/TopModuleCat.lean` is not dumped:
the case study dumps `Mathlib/` only.

## 45 declarations with their universes in another order

In every one, the module's universe moved to the front, which is the order of `TopModuleCat`
itself (`universe v u`, `structure TopModuleCat extends ModuleCat.{v} R`):

| declarations | at the base | at the head |
|---|---|---|
| 35, such as `TopModuleCat.Hom.hom`, `instCategory`, `hom_comp`, `withModuleTopology` | `.{u, u_1}`: ring, module (`.{u_1, u_2}` for the three over `S`) | `.{v, u}`: module, ring (`.{v, u'}`) |
| 4: `coinduced`, `induced`, `toCoinduced`, `fromInduced` | `.{u, u_1, u_2}`: ring, index, module | `.{v, u, u_1}`: module, ring, index |
| 5: `ofCone`, `ofCocone`, `isLimit`, `isColimit`, and the `HasColimit` instance | `.{u, v_1, u_2, u_3}` | `.{v, u, v_1, u_2}`: the module's, last at the base, first |
| 1: `TopRep.toActionTopModFunc` | `.{u, v, u_1}` | `.{w, u, v}`: the module's, last at the base, first |

All 45 are in `ModuleCat/Topology/Basic` (43), `Homology` (`instCategoryWithHomology`) and
`TopRep`. At the base, `instance : Category (TopModuleCat R)` mentions no `v`, so the module's
universe became an auto-bound `u_1`, after the section's `u`. At the head, `TopModuleCat.{v} R`
uses the section's `v`, declared first by `universe v u`. The same goes for every
declaration that wrote `TopModuleCat R`.

This changes what `foo.{a, b}` means: the first argument was the ring's universe, and is now
the module's. Nothing in Mathlib, `MathlibTest`, `Archive` or `Counterexamples` wrote one of the
45 with explicit universes at the base (`git grep` for `NAME.{` turns up only other
declarations of the same short name). The PR adds three such uses, `withModuleTopology.{v} R`,
which rely on the new order. Code downstream that writes them with explicit universes breaks,
or, if the two universes can be chosen freely, silently means something else. That is not a
reason to change the PR: the new order matches `TopModuleCat`'s. But it is the PR's one change
to the API, and the review has not mentioned it.

In `Scheme`, `Spec` and `Specialization` nothing changed but universe names (`u_1` → `u`,
`u'` or `v`), on 53 declarations. Lean had already inferred exactly what the PR writes out.

## What is still free at the head

The same probe says which declarations still have a free universe, the PR's target: one named
`u_1`, `v_2` and so on, which Lean makes for a universe nobody named, that is not the universe
of a `Type*` binder or the morphism universe of a `Category*` one. This is a heuristic on the
printed type, checked by hand only on the cases below.

| module | at the base | at the head |
|---|---|---|
| `ModuleCat/Topology/Basic` | 44 | **1** |
| `ModuleCat/Topology/Homology` | 1 | 0 |
| `AlgebraicGeometry/Spec` | 1 | 0 |
| `Topology/Specialization` | 3 | 0 |
| `AlgebraicGeometry/Scheme` | 125 | 76 |
| `Continuous/TopRep` | 35 | 34 |

The author's commits say "all occurrences of TopModuleCat are handled now", then "TopModuleCat
virtually done now". The one left in `Basic` is `TopModuleCat.instModuleHom`, line 168 at the
head, between two instances the PR did change:

```lean
instance {X Y : TopModuleCat.{v} S} : SMul S (X ⟶ Y) where             -- changed
instance {X Y : TopModuleCat S} : Module S (X ⟶ Y) := fast_instance%   -- not changed
```

so it is `{X Y : TopModuleCat.{u_1, u'} S}`, where its neighbours have `v`. Its universes are
`.{u', u_1}`, ring first, where its neighbours now put the module first. In `Scheme`,
`structure Hom (X Y : Scheme)` (line 72) and `variable (X : Scheme)` (line 635) still leave the
universe free, and so do the declarations that use them. The PR changes one line of `TopRep`.

## What the report said, and why

As first recorded, before the hash change. Each of the 128 items, and why it is there:

* **4 statements changed** (T4): `TopModuleCat.hom_smul`, `instLinear`, `instModuleHom` and
  `instSMulHom`. Each diff is one universe renamed, `{S : Type u_1}` → `{S : Type u'}`, since
  `variable {S : Type*}` became `{S : Type u'}`. The hash moved for the reason above; the
  printed type moved because of the new name. The tiers below T4 compare up to universe names
  only for a reordered telescope (T3r), and here nothing was reordered.
* **85 statements "differing only in instance paths"** (T2) print the same without universes,
  since `TopModuleCat R` hides them, and differ in hash for the reason above. None involves an
  instance path.
* **39 definition bodies changed** for the same reason, and `freeAdj` also for its level.
  Two of them, `Hom.hom` and its `simps` projection `Hom.Simps.hom`, changed only their
  bodies: their types mention no reordered constant, and their bodies do.
* **1 docstring "reworded"**: `AlgebraicGeometry.Spec.topObj`, whose
  `/-- … topological space.\n-/` became `/-- … topological space. -/`. The hash covers the
  raw text, so the trailing newline counts.

**T2 is where a de-generalisation would go**, then and now. T2 is "the pretty-printed types `s`
are equal and the hashes differ" (`DESIGN.md`, *Statement tiers*). `s` is printed without
universes, and `ModuleCat R` shows none. So the review's example, `{X Y : ModuleCat R}` with
two universes becoming `{X Y : ModuleCat.{v} R}` with one, prints the same and hashes
differently: it would be filed under *Not counted as changes*, worded as an instance-path
difference. That is by the rule's construction; none of the recordings has such a case to
test it on.

**`semhash` does not help.** Its statement hash moved for the same 89, and its body hash for
the same 39: it is as sensitive to the order of universe arguments as `t`. It also does not
canonicalise the order of a `max` (`FINDINGS.md`, *Moves rename universes*).

**CI would have shown more.** The case study dumps only the modules the PR touches; CI dumps
all of `Mathlib`. Four modules downstream mention `TopModuleCat` or `TopRep`, all in
`RepresentationTheory/Homological/ContCohomology/`, and the PR does not touch them. Dumped on
both sides, they added 29 statements (T2) and 11 definition bodies, in files the PR does not
change. With `univProbe.lean`'s hashes, which the dumper went on to compute (and since 2026-11-11
computes with proofs erased), none.

**The rollout steps.** The same dumps, with only the fields each step provides
(`CI_INTEGRATION.md`, *Rollout*; `demo/buildDemo.py`, `at_step`). Nothing needed attention at
any step.

| fields | statements changed | definition bodies changed | not counted (T2) | docstrings |
|---|---|---|---|---|
| step 2: no `s`, no `semhash` | 89 | 39 | 0 | 1 |
| step 3: adds `s` | 4 | 39 | 85 | 1 |
| step 4: adds `semhash` | 4 | 39 | 85 | 1 |

At step 2, with no printed type to compare, every one of the 89 was a statement change.

## After the hash change

The same day, the dumper took up the first two of the changes below, and every recording was
dumped again (`bdb501a`; `DESIGN.md`, *Hashing*). The dumper hashes each constant's universe
arguments in that constant's canonical order, with every level normalised, and records a
declaration's declared order as `uo` when it is not the canonical one. The comparator lists a
change of `uo` under a statement that is otherwise the same as *universe parameters reordered
under the same name*, its own shape component, not flagged (`DESIGN.md`, *Statement tiers*).

For this PR, at every rollout step, since the class needs neither `s` nor `semhash`:

```text
SHAPE: mixed: universe reorders + docstring changes
       45 declarations with their universes reordered; 1 docstring change.

universe parameters reordered under the same name: 45
    TopModuleCat.Hom.hom  [universes `.{u, v}` → `.{v, u}`]
    TopModuleCat.coinduced  [universes `.{u, u_1, v}` → `.{v, u, u_1}` (in the head's names)]
    TopRep.toActionTopModFunc  [universes `.{u, v, w}` → `.{w, u, v}`]
    …
```

Both orders are written in the head's names, since the head is what a reviewer reads: under
the PR, `u` is the ring's universe and `v` the module's. "(in the head's names)" is added when
the base declared names of its own that would read otherwise, as `coinduced`'s `u_2` for the
module. Every other type and body hashes the same on both sides, the four statements whose
universe was renamed `u_1` → `u'` included. `instModuleHom`, which the PR missed, keeps its
order, ring first, and is not listed.

What was still missing for the review's question: a de-generalisation, which changes a type's
universes without changing how it prints, was still T2, *Not counted as changes*, worded as an
instance path. For this PR, T2 is empty, so the report did answer it, but only because
nothing else was there. The next section tells the two apart.

The re-dump also found two reorders in the recorded fixtures that nothing had reported before,
both real (`FINDINGS.md`, *Moves rename universes*): `LinearMap.pi_comp` in #45302, moved into
a file that uses `Type*`, and `reflectsColimits_of_natIso` in #44647, now generated by
`to_dual`.

## Universe changes told apart

Also on 2026-11-10, the last two candidates below were made, and every recording was dumped
again (`c11b0ec`; `DESIGN.md`, *Hashing*):

* **`te`, a second type hash with every universe level erased**, and `nu`, the number of
  universe parameters. A statement whose `t` differs and whose `te` does not changed only in
  its universes. It is listed as *statements changed only in their universes* (T4u), with the
  statement changes, open, with the number of universe parameters on each side. It is asked
  before T2 and needs no `s`, so it works from rollout step 2.
* **Docstrings hashed trimmed.** This PR is on v4.35, where `/-- … space.\n-/` and
  `/-- … space. -/` differ by their last character. They still do on v4.36 in a file with
  Verso docstrings (`set_option doc.verso true`), as many of Mathlib's are since 2026-10-29;
  a Markdown docstring is stored trimmed.

For this PR the report is now the 45 reorders and nothing else:

```text
SHAPE: universe reorders
       45 declarations with their universes reordered.
```

No statement has the same `te` and another `t`, so no universe changed but in order, as the
probe found. Each of the 533 declarations has as many universe parameters at the head as at
the base.

**A de-generalisation, made for the purpose.** No recording has one, so to see what the report
would say, commit `154a08c5` changes three declarations on the PR's head (`../40964-degen/`):

```diff
-lemma coe_of (M : Type v) [AddCommGroup M] [Module R M] [TopologicalSpace M] [ContinuousAdd M]
+lemma coe_of (M : Type (v + 1)) [AddCommGroup M] [Module R M] [TopologicalSpace M] [ContinuousAdd M]
-    {X Y : TopModuleCat.{v} R} (e : X ≅ Y) : X ≃L[R] Y where    -- Iso.toContinuousLinearEquiv
+    {X Y : TopModuleCat.{u} R} (e : X ≅ Y) : X ≃L[R] Y where
-lemma hom_smul {M₁ M₂ : TopModuleCat.{v} S} (s : S) (φ : M₁ ⟶ M₂) : (s • φ).hom = s • φ.hom := rfl
+lemma hom_smul {M₁ M₂ : TopModuleCat.{v + 1} S} (s : S) (φ : M₁ ⟶ M₂) : (s • φ).hom = s • φ.hom := rfl
```

`Iso.toContinuousLinearEquiv` now holds only for modules in the ring's universe, and the other
two only in successor universes. The first two print exactly as before, since `TopModuleCat R`
shows no universes; `coe_of` prints `Type (v + 1)`. Compared with the PR's head:

```text
SHAPE: statement changes
       3 statements changed only in their universes; 1 definition body changed.

statements changed only in their universes (T4u): 3
    CategoryTheory.Iso.toContinuousLinearEquiv  [2 universe parameters → 1]
    TopModuleCat.coe_of  [2 universe parameters, as before]
        ∀ (R : Type u) … (M : Type v) … -> ∀ (R : Type u) … (M : Type (v + 1)) …
    TopModuleCat.hom_smul  [2 universe parameters, as before]

definition bodies changed: 1
    CategoryTheory.Iso.toContinuousLinearEquiv
```

Before `te`, the first two were T2, under *Not counted as changes*, and `coe_of` a statement
change with nothing to say it was only its universe. The count tells the first from a renaming:
the modules' universe is gone. The other two keep their count, so the item says only that the
universes changed, with a diff where the printed type shows it. Which way a change goes is not
decided: that would need each side's levels, which the dump does not record.

The first commit made for this, `e53f3a49`, did not build. It changed `forget₂_TopCat_obj`
and `hom_forget₂_TopCat_map`, which no other line names but which `simp` uses in `freeAdj`'s
proofs, at `max v u`. A real de-generalisation that a later proof depends on fails the build
the same way. The comparison is for the ones that build: nothing in the PR's own modules
needs the universes they gave up.

## What it says about the tool

* **It can answer the review's question.** With the four changes below, made on 2026-11-10,
  the report for this PR lists the 45 reorders, and nothing else. That nothing is listed as
  changed only in its universes is the answer to the review.
* **Done: hash each constant's universe arguments in its canonical order, and normalise
  levels.** This is the declared-order rule the hash already applied to a declaration's own
  universes (`DESIGN.md`, *Hashing*), applied to the constants it mentions. The dumper computes
  each constant's canonical order once, for the 51,675 constants in this PR's import cone
  whose two orders differ. Every recording was dumped again. `semhash` still needs the same,
  as a report upstream beside the `max` order: its statement hash still moves for 89 of
  this PR's declarations, which matters only where the comparator reads it.
* **Done: report a change of declared order as its own class.** Erasing the order from the
  hash would lose a real change, the one this PR makes, so the dump records it as `uo`, and
  the comparator lists a change of it: "universes `.{u, v}` → `.{v, u}`", listed, not
  flagged. For this PR, 45 items.
* **Done: tell a universe change from an instance path.** With the hash fixed, a T2 was
  either an instance path or a real change of universes, a de-generalisation among them. `te`,
  a second type hash with universe levels erased, separates them: the same `te` and a
  different `t` means only the universes changed. That is the class the review asked for,
  listed with the statements changed, not hidden in T2 (*Universe changes told apart*).
  Printing `s` with `pp.universes` would have made the diff show it, but every T2 caused by
  universe names would then print differently too.
* **Not made: which way a universe change goes.** Fewer universe parameters is how a
  de-generalisation usually reads, and the item gives the count on each side. Deciding it
  would need both sides' levels, which is a matching problem on the comparator's side and
  more than a hash in the dump.
* **Done: hash docstrings trimmed**, so a `-/` moved is not "reworded". This matters on
  current Mathlib too: v4.36 trims a Markdown docstring but not a Verso one, and many files
  have switched to Verso. #45536's dumps hold four such docstrings.
* **What is still free is a linter's question**, as the PR's description suggests: it is about
  the head alone, not the difference. The probe answers it here only by a heuristic on the
  printed type.
* **A toolchain older than v4.36 needs the patched dumper.** This is the third recording that
  did (after #44239 and #44452). A PR opened months ago and not merged with master since can
  still be on one.

## Reproducing it

```bash
# A copy of this directory with `(log := .unlogged)` deleted from apiFingerprint.lean, since
# the head is on v4.35.0-rc4; other files can be symlinks.
COPY/caseStudy.sh 40964 WORKTREE OUTDIR 1144844f8ec4   # about 2 minutes with the base's oleans on disk
recordCaseStudy.py OUTDIR 40964
# Then, in WORKTREE at each side in turn (`runPR.sh` leaves it at the head), after
# `lake exe cache get` for the six modules, since `--no-build` can miss stale oleans
# (`DEVELOPING.md`, *Gotchas*):
lake env lean --run data/case-studies/40964/univProbe.lean OUT.univ.jsonl \
  Mathlib.Algebra.Category.ModuleCat.Topology.Basic Mathlib.Algebra.Category.ModuleCat.Topology.Homology \
  Mathlib.AlgebraicGeometry.Scheme Mathlib.AlgebraicGeometry.Spec \
  Mathlib.RepresentationTheory.Continuous.TopRep Mathlib.Topology.Specialization
```

`40964.{base,head}.univ.jsonl` keep the rows for the names in the pruned dumps and the 3
reordered declarations they leave out. The downstream modules were dumped the same way, with
`apiFingerprint.lean --pp --exact` and `univProbe.lean` on the four `ContCohomology` modules,
and not recorded.

## Files

* `40964.{base,head}.jsonl`, `40964.{base,head}.sem.jsonl`: the dumps, pruned to the rows the
  comparison reads (`pruneDumps.py`), 51 KB of 257 KB each. Re-dumped with the hash change,
  and pruned again from the full dumps: 103 declarations, which are the 100 below and the
  three recursors of `Scheme`, kept because their universe was renamed. The first recording
  had 97, and left out 3 of the 45 reordered declarations, whose rows differed only in what
  the hash did not then see. Re-dumped again with `te`, `nu` and trimmed docstrings, and
  pruned again: 102, since `Spec.topObj`'s row is now the same on both sides. Every other
  row came back the same apart from the new fields and `d`.
* `40964.report.txt`, `40964.md`, `40964.json`: the comparison, derived from them by
  `regenFixtures.sh`.
* `univProbe.lean` and `40964.{base,head}.univ.jsonl`: the universe probe and its output, for
  the 97 declarations of the first recording's pruned dumps and the 3 reordered ones they
  left out.
