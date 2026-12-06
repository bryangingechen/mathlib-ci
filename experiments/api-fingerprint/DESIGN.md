# API fingerprints: how the prototype works

What `apiFingerprint.lean`, `semhash/`, `compareApi.py` and `renderDelta.py` compute. This is
the behaviour the Lean tool's features port (`PLAN.md`, step 4), each checked against it; how
the tool itself works is in `ARCHITECTURE.md`. The *rollout step* columns name the steps of the
earlier rollout (`HISTORY.md`): 2a and 2b are still the field sets that `compareApi.py`'s gates
and `stepSplit.py` model. For the evidence behind each choice, see `FINDINGS.md`. The format of
master's `api.jsonl`, rollout step 1, is specified in `scripts/pr_summary/dumpReasonableDecls.lean`,
section *The API dump*.

In one paragraph: each side of a PR (its merge base and its head) is dumped to JSONL, one row
per declaration and one per module. `compareApi.py` joins the two dumps by name and puts every
difference into a **change class**. The classes present make up the PR's **shape**, and some
items are flagged as **needing attention** whatever the shape. `renderDelta.py` turns the
result into the `#### Declarations diff (Lean)` section of mathlib's PR-summary comment.

## The dump

### Which declarations

Every constant under the given module roots that is not an internal detail, not private and
not `unsafe`. This is the same `isReasonable` test as `dumpReasonableDecls.lean`: on all of
`Mathlib` both emit exactly the same 352,230 declarations (2026-08-31). A root selects every
module it prefixes, or only itself with `--exact`.

### Fields

One JSON object per line. The optional keys `dep`, `al`, `rs`, `mt` and `uo` are left out
rather than written as `null` or `false`, because they are rare and a full-`Mathlib` artifact pays for every
byte 352k times. So is `nu` when it is 0.

| key | meaning | needs the full import? | rollout step |
|---|---|---|---|
| `n` | declaration name | no | 1 |
| `k` | kind: `thm` / `def` / `ax` / `ind` / `ctor` / `rec` / `opaq` / `quot` | no | 1 |
| `m` | defining module | no | 1 |
| `t` | normalised type hash (*Hashing*) | no | 2b |
| `te` | the type hash with every universe level erased (*Hashing*), 32 bits: the same `te` and a different `t` mean only the universes changed | no | 2b |
| `v` | value hash, normalised as `t` is; `null` for theorems, whose proofs are irrelevant here | no | 4 (proposed) |
| `d` | hash of the docstring with leading and trailing whitespace trimmed; `null` if undocumented, or if the docstring is the one `alias` generates | no | 2a |
| `a` | sorted list of probed attributes, with their API-relevant parameters folded in (*Attributes*) | no, with `--entries` | 2a |
| `p` | `protected`? | no | 2a |
| `mt` | `true` if marked `meta` (`Lean.isMarkedMeta`): written `meta def`, inside a `meta section`, or a parser made by `syntax`, `notation` or `macro`. The recordings predate it, so read it as never `meta` | no | 2a |
| `x` | translation provenance: the declaration whose `to_additive` or `to_dual` attribute made or names this one (*Provenance*) | no, with `--entries` | 2a |
| `g` | looks attribute-generated (*Provenance*) | no | 2a |
| `dep` | `{to, since, text}` from `@[deprecated]` | no | 2a |
| `al` | `{k, of}` from Batteries' `alias` registry (`aliasExt`); `k` is `plain`, `forward` or `reverse` (`Iff` aliases) | no | 2a |
| `rs` | `true` for a reserved name realised on demand (`foo.eq_1`, `foo.congr_simp`, …) | no, with `--entries` (see below) | 2a |
| `nu` | the number of universe parameters, left out when 0 | no | 2b |
| `uo` | `{d, p}`, when the universe parameters are not declared in canonical order (*Hashing*): the declared names `d`, which is what `foo.{a, b}` binds, and the canonical position of each, `p`. `TopModuleCat.Hom.hom.{v, u}`, whose type mentions `u` first, has `{"d": ["v", "u"], "p": [1, 0]}` | no | 2b |
| `s` | pretty-printed type, with `--pp` only; feeds the T2 and T3 screens | **yes** | 3 |
| `l` | the line of the declaration's name (its `selectionRange`); for a generated declaration, the line of the attribute that made it. Left out when there is no declaration range, as for `ctorIdx` and `noConfusionType` | no | 2a |

Then one row per module under the roots:

| key | meaning | rollout step |
|---|---|---|
| `mod` | module name | 1 |
| `dm` | `{since, text}` from `deprecated_module`, or `null` | 2a |
| `md` | hash of the module docstrings, each trimmed, or `null` if there are none | 2a |
| `imp` | the module's imports, for deprecated modules only, where they name the replacement | 2a |
| `src` | hash of the module's source file, found through `LEAN_SRC_PATH`, or `null` if it is not there | 2a |

`l` and `src` say where a declaration is, not what it is (`LOCATION_FIELDS` in
`compareApi.py`). Nothing compares them, since any edit above a declaration moves its line.
Rendering reads them to link to the source (*Rendering*), and `pruneDumps.py` ignores them
when deciding whether a row changed.

`semhash` writes a second file, joined by name (*Rename-invariant hashes*): `st`, `pi` and
`pf`, for rollout step 4.

The production format adds a header line, holding a line-format `schema` and a version for
each field. A field is compared only when both headers list it at the same version.
The prototype's dumps and fixtures have no header.

### Hashing

`t` and `v` come from a small structural hasher, about 60 lines. It is deliberately **not**
rename-invariant across declarations. Each declaration is compared with its own past self, so
the names of the constants it mentions count. What it erases:

* binder names, and `mdata`;
* universe parameter names. Parameters are numbered in **canonical order**: by first
  appearance in the type, then, for any the type does not mention, as declared. The declared
  order is not used, since `Type*` does not preserve it;
* the order of the arguments in a nest of `max`es, hashed as a multiset. Lean orders those
  arguments by parameter *name* when it normalises a level, so renaming universes can swap
  them. `imax` is not commutative and keeps its order;
* the declared order of the **constants a term mentions**. Their universe arguments are hashed
  in each constant's canonical order (`canonicalArgOrders`, computed once for every constant
  in the environment whose two orders differ);
* how a level is written. Every level is normalised (`Level.normalize`) before it is hashed,
  so `(max u v) + 1` and `max (u + 1) (v + 1)` hash alike;
* **proofs.** An application headed by a theorem, or a `fun` whose body is one, hashes as one
  constant (`isErasedProof`). Lean lifts a proof inside a definition or a statement out into a
  theorem `foo._proof_n`, numbered by position in `foo`, so dropping one proof renumbers the
  rest, and the statements that cite them. #44011 changed 3 definition bodies and the
  statement of `functorP_map` only so, which read as "definition bodies changed" and a T2
  (`data/case-studies/44011/`). Two terms that differ only in proofs are definitionally
  equal, since the context fixes each proof's type, so this hides no change a caller could
  see. It also takes renamed lemmas out of `t` and `v` where they are only used in a proof:
  without `semhash`, #45865 had 6 statements and a body read as changed for that, and now has
  none. A term with no proof in it hashes as before. It costs a lookup for each constant, once
  per application spine. `semhash`'s `pi` does not do this: it resolves `foo._proof_n` by its
  statement, which can differ in an instance path, as three of #44011's did.

The second and third came from #45302 (`FINDINGS.md`, *Moves rename universes*), the fourth
and fifth from #40964, the last from #44011. Writing `TopModuleCat.{v} R` for `TopModuleCat R` reordered 45 declarations'
universes, and moved the hashes of 128 declarations that mention them with nothing else
changed (`data/case-studies/40964/README.md`). Binder explicitness is kept: `{a}` → `(a)`
breaks callers.

**Not erased: the source line in `panic!`'s message.** `panic!`, and `unreachable!` and
`assert!`, which expand to it, write the module, the declaration, the line and the column into
the body as literals; `assert!` adds the condition's source text. So a body
with one, below a line added or deleted in its file, reads as "definition body changed", and
`semhash`'s `pi` moves too. #46828 deleted 4 lines above `Ring.proveLE` and `proveLT`, whose
bodies differ only in that number (`data/case-studies/46828/README.md`).

**`te` erases universe levels altogether**: a sort hashes alike at any level, and a constant
alike at any universe arguments. It is the low 32 bits of that hash, since it is only ever
compared for equality between one declaration's two sides. Where `t` differs and `te` does not, only the universes
changed. That is how a de-generalisation reads, such as `{X Y : ModuleCat R}` →
`{X Y : ModuleCat.{v} R}` where `X` and `Y` were in two universes. It prints the same, since
`s` shows no universe arguments, so without `te` it was a T2, worded as an instance path
(*Statement tiers*). `nu` counts the universe parameters, so that the comparator can say
whether there are fewer. #40964's review asked for this (`data/case-studies/40964/`).

**Docstrings are hashed trimmed.** Lean keeps the whitespace at the end of a docstring on
v4.35, and since v4.36 still keeps it in a Verso docstring (`set_option doc.verso true`, in
many Mathlib files since #45466 on 2026-10-29); it trims a Markdown one. So
`/-- … space.\n-/` and `/-- … space. -/` differ there, as in #40964, and so would every such
docstring when a file switches to Verso, or the toolchain moves from v4.35.

**An alias's generated docstring has no `d`.** `alias` gives an alias written without a
docstring one of its own, "**Alias** of `X`." (or of the forward or reverse direction of
`X`), with `X`'s docstring after a `---` if it has one. Nobody wrote it, and it changes
whenever the alias is re-pointed. Read as a docstring, it was a "docstring not carried over"
when an alias of an undocumented lemma was deprecated (#45865), and the comparator had to guess
at re-pointed aliases, which left out a written docstring reworded with them. The dumper has
the text and Batteries' alias registry, so it decides (`isAliasDocstring`): it leaves out `d`
when the docstring is exactly the generated one, or starts with it and the `---`. The
comparator could instead have hashed the generated text in Python and compared it with `d`,
but then a hash would no longer be opaque to it, and the appended docstring, recorded only as
a hash, could not be rebuilt. An alias with `al` and no `d` has the generated docstring, since
Batteries gives one to every alias written without one.

The declared order is erased from the hash but not from the dump, because it is what
`foo.{a, b}` binds: `uo` records it wherever it is not the canonical order. That was 51,675 of
the constants in #40964's import cone, and 132 of the 533 declarations in its six modules. A
change to it is reported as its own class (*Change classes*). The canonical order lists
universes the type does not mention as declared, so reordering only those is not seen.

The hasher has no memoisation. That is fine for types and definition bodies, because Lean
lifts nested proofs into `foo._proof_n`, which are erased. On `Mathlib`
the walk takes about 1.1 ms per declaration, with no pathological tail (*Cost at library
scale*). Hashing whole proof terms is `semhash`'s job instead.

### Attributes

Lean has no generic way to ask which attributes a declaration has: `AttributeImpl` carries
`add` and `erase` and nothing else. So each attribute is probed through its own accessor
(`simpExtension.getTheorems`, `Meta.getInstancePriority?`, `getReducibilityStatus`,
`Meta.Ext.extExtension`, …), from a curated list (`coveredAttrs` and `probeAttrs`):

* `simp` (forward lemmas only) and `simp`-to-unfold (`simp-unfold`);
* `norm_cast` and `push_cast`, which are simp sets of their own;
* `instance`, as `instance:PRIO`;
* reducibility other than `semireducible`, as `reducibility:LEVEL`;
* `ext`;
* `defeq`, the tag `dsimp` reads. Lean gives it to a generated `rfl` lemma (`@[simps]`, an
  equation lemma) when the lemma holds at the transparency `dsimp` unfolds, which takes in
  `@[reducible]` and `@[implicit_reducible]` definitions and instances only, so a
  definition's reducibility decides it for its `simps` lemmas. A hand-written `rfl` lemma has
  it whatever the reducibility. `backward_defeq`, which `dsimp` uses only under
  `backward.defeqAttrib.useBackward`, is not recorded. From #44011, which made 78 definitions
  `implicit_reducible` and so 251 lemmas `@[defeq]`.

`deprecated` is recorded as `dep`, not in `a`, so a deprecation is never an attribute change.

The comparison describes an attribute change in words where the tag carries a parameter
(`describe_attrs`). A new priority is one change, "instance priority 1000 → 90", not an
attribute added and another removed (#45083). An instance gained or lost is "now a global
instance" or "no longer a global instance", since `scoped` instances are not recorded. A
reducibility change names both levels, `semireducible` being what no tag means: "reducibility
reducible → semireducible" for an `abbrev` made a `def`. Other attributes read `+simp −ext`.
`defeq` reads "now used by `dsimp`" or "no longer used by `dsimp`".

**A `simp` lemma that loses `defeq` is flagged**: "no longer used by `dsimp`, though still
`simp`". It stays in the simp set, so nothing fails, but `dsimp` calls that rewrote with it
stop doing so. That is what taking `implicit_reducible` off a definition does to the `simps`
lemmas that unfold it; #44011 took it off two and lost none. A lemma that is not `simp` is not
flagged: a `dsimp [foo]` that names it stops compiling.

**A lemma now used by `dsimp`, and changed in nothing else, is listed under the definition it
is named after** when that definition's reducibility changed, the longest such name winning:
`opMap_τ₁` under `opMap`, not `op`. The line reads "reducibility semireducible →
implicit_reducible _(and 3 lemmas `opMap_…`, now used by `dsimp`)_", and the headline "84
attribute changes (+251 lemmas now used by `dsimp`)". Without it, #44011's 84 attribute
changes would be 335, most of them that one line. A loss is never folded. A generated copy
listed under its source (`fold_copies`, below) brings its lemmas with it, named after the copy:
"likewise `ComplexShape.down`, generated from it … and 2 lemmas `up_…` and `down_…`" (#45277).

Not recorded, so a change to any of these goes unseen: a `simp` lemma's priority
(`@[simp high]`, about 290 uses in Mathlib on 2026-11-05) and its phase (`@[simp ↓]`, none);
`@[simp ←]` (11 global, besides 6 `local`), which is not a forward lemma, so `@[simp]` →
`@[simp ←]` reads as `−simp`;
and `ext`'s priority (about 100). `probeAttrs` asks the simp set only whether it has a name.
The priority and phase are fields of each `SimpTheorem`, so reading them means walking the
simp set's trees once, as `extNames` does for `ext`; with `--entries`, each `SimpEntry`
carries its `SimpTheorem`.

Two rules for anyone adding a probe:

* **Probes must not be O(library) per declaration.** `simpExtension.getTheorems` rebuilds the
  simp set, and the `ext` extension exposes only a discrimination tree with no per-name lookup.
  Reading either inside the walk is quadratic: 13 s on a 273-declaration module, and fatal on
  `Mathlib`. So `collect` builds both once, the `ext` tree flattened into a `NameSet`.
* **With `--entries`, the extension must be registered by the dumper's own imports** (see
  below). Otherwise it silently reads as empty.

Everything not on the list goes unchecked. `--attrs-out` writes the rest, from
`getAttributeNames env`:
`data/unchecked-attrs.txt` lists **352** registered attributes over all of `Mathlib`. That
listing needs the full import.

`scoped` attributes are invisible in both modes, so making an instance `scoped` reads as
losing `instance`.

### Provenance: `x` and `g`

`x` comes from the translation maps of `to_additive` and `to_dual`, inverted to map target to
source. `to_additive` stores one entry per translation, but `to_dual` stores one in each
direction, so its map alone does not say which side was generated. Both dumpers, the
prototype's and the shipped one (2a, mathlib-ci #99), read `to_dual`'s entries in the order
they were stored instead: `insertTranslation` stores the side that carries the attribute first,
so only the side the attribute made or names gets an `x`. They check that order against `g`
and leave `x` out if they ever disagree (from #99's review, `HISTORY.md`). The phase-1 dumps `data/42362-*` and
`data/40040-*`, on v4.33, are older than this and still give both sides an `x`.

`g` is a heuristic based on declaration ranges (`generatedHeuristic`). `Translate/Core.lean`
registers a generated declaration with `addDeclarationRangesFromSyntax tgt (← getRef)`, from
the attribute's own syntax, so its `range` and `selectionRange` coincide. A hand-written
declaration's `selectionRange` (its `declId`) sits strictly inside its `range`. Two kinds of
hand-written declaration get one syntax for both too: a structure's constructor and fields
(`Lean.Elab.Structure`), and what `infixl`, `notation` or `macro` define. Both dumpers give a
constructor or field its structure's `g`. A first-class
`generatedBy` extension in mathlib would replace the heuristic (`IDEAS.md`, *Provenance for
generated declarations, in Mathlib*).

`@[to_dual none]` and `@[to_dual self (reorder := …)]` add no declaration that the dump lists:
`none` gives its translation an internal name (`…._to_dual_1`). They are pure metadata, and the
delta rightly ignores them.

### Two ways to import

**The full import:** `importModules … (loadExts := true)`, without `freeRegions`. This is
needed for `--pp` and `--attrs-out`.

The trap is that `withImportModules` hard-codes `loadExts := false`. Under that setting the
simp set, the instance table and every `NameMapExtension`, both translation maps included,
read as **empty**, with no error. Worse, the accessors that consult module data directly keep
working: declaration ranges, `deprecated`, and most of reducibility. So a half-broken dump
looks plausible. "Most of reducibility" because a status set outside the declaration's own
module lives in extension state, as does the matcher info behind `rs` for
`foo.match_1.congr_eq_1`. `probeExtensions.lean` reproduces this.

**`--entries`:** `loadExts := false`, as `dumpReasonableDecls.lean` already does, and
everything except `s` still comes out. An extension's state is only a fold of per-module
entries, and the import stores those entries whatever `loadExts` says. In v4.36.0-rc1,
`finalizeImport` calls `setImportedEntries` unconditionally; the flag gates only
`finalizePersistentExtensions`, which runs the import hooks. So the dumper builds only what it
reads:

* Matcher info, cross-module reducibility and both translation maps are plain maps. Their own
  import hooks run one at a time (`loadExt`), so Lean's accessors work unchanged.
* The simp sets, instances and `ext` are discrimination trees. These are the expensive part of
  the full import, and nothing reads the trees, so their entries are folded into name sets
  instead.

**The rule:** whatever `--entries` reads must be registered by the dumper's own imports: Lean
core, `Mathlib.Tactic.ToDual` and `ToAdditive`, and Batteries' `alias`. Imported modules'
`initialize` blocks run only inside `finalizePersistentExtensions` (`runInitAttrs`), so an
extension registered anywhere else reads as empty, silently. `entriesCheck/check.sh` and the
`entries:` counts on stderr catch this (`DEVELOPING.md`).

What `--entries` cannot do, so the dumper rejects the combination:

* `--pp`: without the delaborator and notation state, `ppExpr` prints `Eq a b` and `Nat` for
  `a = b` and `ℕ`.
* `--attrs-out`: attributes registered by `initialize` blocks (Aesop rule sets,
  `register_simp_attr` simp sets, …) are missing.

`--entries` was checked byte-identical against the full import on 34,244 declarations
(`FINDINGS.md`, *`--entries` against the full import*). What it saves on `Mathlib` has not
been measured yet.

### Rename-invariant hashes (`semhash/`)

The structural hash names every constant a statement mentions. So renaming a definition
changes the hash of every statement that mentions it, and each would show up as a statement
change. `semhash` is a small Lake package around
[`semantic_hash`](https://github.com/mathlib-initiative/semantic_hash), pinned by commit. It
resolves references by content instead, through `semantic_hash`'s `hashExpr` over its
proof-irrelevant map. Per declaration it writes:

| key | meaning |
|---|---|
| `st` | the statement: the type, with every constant it mentions resolved through its proof-irrelevant semantic hash. Binder explicitness counts, binder names do not, as for `t` |
| `pi` | `semantic_hash`'s proof-irrelevant hash: the statement, plus the body of a non-theorem |
| `pf` | the declaration's own value (a theorem's proof), with references resolved through their proof-irrelevant hashes |

`semantic_hash`'s proof-relevant hash is not used for `pf`. It resolves a cited theorem
through that theorem's proof, so golfing one proof moved three hashes in #45118, two of them
in theorems that merely cite the golfed one.

Uses in `compareApi.py --sem`:

* tier **T1s** (below);
* the first key when pairing removals with additions as renames;
* proof changes, reported only where `semhash` agrees that the statement is unchanged.
  `semantic_hash` canonicalises universe names but not the order of a `max`, so its hashes
  also moved for #45302's declarations.

It also resolves auxiliary proof references (`foo._proof_n`) by statement rather than by
number. That numbering differs between a hand-written and a generated declaration for no
meaningful reason.

`to_dual` pairs are **not** semantically hash-equal. Order duality is not a renaming:
`upperBounds` and `lowerBounds` swap the arguments of `LE.le`. `to_additive` pairs plausibly
are, since `Mul` and `Add` are mirror structures.

`semhash` must be built with the toolchain of the checkout it reads: `semhash/build.sh
TOOLCHAIN DEST`. `semantic_hash` pins v4.32.0, but its source compiled unchanged on v4.35.0-rc3
and v4.36.0-rc1.

## The comparison

### Statement tiers

A changed `t` under a surviving name goes down a ladder, because two differences show up
constantly and neither is an API change:

| tier | test | outcome |
|---|---|---|
| T1 | same `t` | same statement |
| T1s | same `st` (with `--sem`) | same statement up to renamed dependencies |
| T4u | same `te`, `t` differs | a real change, of the universes only: listed with the number of universe parameters on each side, "2 universe parameters → 1", and a diff when the printed types differ |
| T2 | `s` identical, `t` differs | an instance-path difference: noise |
| T3r | `s` has the same binders and body, in another order, up to the names of universes and of instance binders | listed with what moved: `@`-explicit uses are affected, and so is positional use when explicit binders change order; named arguments are not |
| T3 | `s` equal up to a permutation of the binder telescope that swaps two variables' roles | listed: named arguments and `@`-explicit uses are affected, and so is positional use when the swapped binders are explicit |
| T4 | anything else | a real statement change |

T4u is asked before T2, and needs no `s`. `s` has no universe arguments, so a change of
universes alone can print the same: #40964's review asked whether writing `{X Y : ModuleCat.{v}
R}` for `{X Y : ModuleCat R}` could tie two universes together, which would print the same.
Erasing the levels tells that from an instance path, whose constants differ. Fewer universe
parameters is how a de-generalisation usually reads, since it ties one universe to another or
fixes it. With as many, a level changed in place, as `Type u` → `Type (u + 1)` would, which is
less general too, so the item does not say which way it went. The test case is a commit made
for the purpose on #40964's head (`data/case-studies/40964-degen/`):
`Iso.toContinuousLinearEquiv` put in the ring's universe, "2 universe parameters → 1", and
`hom_smul` in successor universes, "2 universe parameters, as before". Both print the same,
and both were T2 before. A third, `coe_of`, prints `Type (v + 1)`, and gets a diff.

T2: the two sides reach `LE` from `LinearOrder` through different but defeq paths (#40040).
`to_dual` rebuilds instance chains through the dual side of every lattice structure, so T2
fires constantly:

```text
base  … SemilatticeInf.toPartialOrder (Lattice.toSemilatticeInf (DistribLattice.toLattice …))
head  … SemilatticeSup.toPartialOrder (Lattice.toSemilatticeSup (DistribLattice.toLattice …))
```

T3: `to_dual` reverses `≤`, which reverses interval endpoints, so the generated lemma binds
the same variables in opposite roles (#42362):

```text
base   bddBelow_Icc : ∀ {α} [Preorder α] {a b : α}, BddBelow (Set.Icc a b)
head   bddBelow_Icc : ∀ {α} [Preorder α] {a b : α}, BddBelow (Set.Icc b a)
```

`bddBelow_Icc (a := x)` now means something different. This shows up neither in `git diff`
(the old lemma was deleted, not edited) nor in the name-only declarations diff (the name
survived).

T3r: every binder keeps its name and its role, but the telescope is in another order. In
#45083, removing a `variable` block that shadowed the namespace's own put `{x : α}` before the
instance arguments, and renamed the universe:

```text
base   bot_mul : ∀ {α : Type u_3} [Semigroup α] [CompleteLattice α] [IsQuantale α] {x : α}, ⊥ * x = ⊥
head   bot_mul : ∀ {α : Type u_1} {x : α} [Semigroup α] [CompleteLattice α] [IsQuantale α], ⊥ * x = ⊥
```

`bot_mul (x := a)`, and any use that leaves the implicit arguments to unification, work as
before; `@bot_mul α _ _ _ a` does not. The item says what moved, and whether the explicit arguments kept their order: "`{x : α}`
now before `[Semigroup α]`; explicit arguments keep their order". T3r is tried before T3,
because swapping two variables that the body never mentions passes T3's test too, although
they keep their roles.

Weaknesses, both found by the sweep (`FINDINGS.md`):

* T2 needs exact pretty-print equality. An instance-path difference plus any other cosmetic
  change falls through to T4. In #37751 the other change was a binder renamed `u` → `l`.
* T3 is textual. The pretty-printed types must agree after swapping two single-letter
  variables and re-sorting each binder group. That is adequate for a comment, not for a gate.
* So is T3r. It reads the leading telescope of `s`, as `∀ b₁ b₂ …, body` for a theorem or
  `b₁ → b₂ → … → body` for a definition, one binder per name. The binders must agree as a
  multiset and the bodies exactly. Every renaming of universes is tried, up to 6 universes
  (134 of the 12,124 recorded statements have more). An unnamed argument printed without
  brackets (`p → q`) is part of the body, so moving one past a binder is T4. A body that
  names an instance binder (`inst_1`) is not compared, since that name follows its position.
* Neither tier folds `≥`/`>` onto `≤`/`<` with swapped arguments (4 of 104 T4s in the sweep).

The sound replacement is definitional equality, in the head's environment: the tool grades
statements so, from the base's oleans (`PLAN.md`, *Decisions*).

**Universe order.** A statement that passes T1 or T1s can still declare its universes in
another order. That changes what explicit universe arguments, `foo.{a, b}`, bind, so it is
listed (`universe_reorder`): "universes `.{u, v}` → `.{v, u}`", both orders written in the
head's names, or in the base's when the head is in canonical order. It is not asked below
T1s, because canonical positions follow the type: reordering binders (T3r) can reorder them
while the declared order, and so what `foo.{a, b}` binds, stays the same.

### Change classes

Every difference lands in exactly one class (`CLASSES` in `compareApi.py`). Each class
belongs to a shape component, or to none for noise.

| class | component | flagged for attention | rollout step |
|---|---|---|---|
| removed without deprecation | removals | always; worded as a decision for instances, and says so when a generated name's source lost its attribute, or names a new, already deprecated name that differs from it only in namespace. Without `t` it reads "removed or renamed", since no rename is paired | 2a; instances flagged from 2b |
| renamed without a deprecated alias | removals | always; names a new, already deprecated name that points at the rename's target, or, from step 3, an existing name made an alias of it that used to state something else | 2b |
| deprecated alias made under another name (the old name has none) | removals | always | 2b |
| deprecated alias renamed (an older alias's name is gone, and a new one arrives deprecated) | removals | always; past the `--cutoff`, worded as removing the new name | 2a, paired by target alone (proposed); 2b |
| modules deleted without `deprecated_module` | removals | always | 2a |
| statements changed under the same name (T4) | statement changes | when the old statement moved to another name; otherwise listed first, open, with a diff | 3 (held back in step 2, but for one whose old statement moved to a new name, flagged from 2b) |
| binders permuted under the same name (T3) | binder permutations | no | 3 |
| arguments reordered under the same name (T3r) | binder permutations | no | 3 |
| universe parameters reordered under the same name (*Statement tiers*) | universe reorders | no | 2b |
| statements changed only in their universes (T4u) | statement changes | no; listed open, with a diff when the printed types differ | 2b |
| definition bodies changed | statement changes | no | 4 (held back until then) |
| attribute-generated → hand-written | statement changes | no | 2a |
| newly deprecated | deprecations | when a deprecation check fails (below) | 2a; the first check 2b |
| new names already deprecated (names that did not exist, arriving deprecated, that no removed name explains) | deprecations | when the `since` check fails | 2a |
| older deprecations re-pointed | deprecations | no | 2a |
| aliases re-pointed (plain aliases, deprecated on neither side) | alias changes | no | 2a |
| deprecation withdrawn | deprecations | always | 2a |
| modules newly deprecated | deprecations | when the `since` check fails | 2a |
| removed, were deprecated | deprecation removal | with `--cutoff`, if deprecated after it | 2a |
| deprecated modules deleted | deprecation removal | no | 2a |
| new declarations, new modules | additions | no | 2a |
| new modules made of moved declarations; moved to another module | moves | no | 2a |
| kind changed (`k`: "was an inductive type, now a definition") | kind changes | no | 2a |
| attributes changed | attribute changes | no | 2a |
| docstrings changed; module docstrings changed | docstring changes | a lost declaration docstring (a lost module docstring is not flagged) | 2a |
| `protected` changed | visibility changes | no | 2a |
| `meta` changed ("now `meta`", "no longer `meta`") | `meta` changes | no | 2a |
| instances renamed without a deprecated alias (hand-named before or after) | instance renames | no | 2b |
| hand-written → attribute-generated | de-duplication | no | 2a |
| proofs changed (statement unchanged) | proof changes | no | 4 |
| auto-named instances renamed (`instFoo → instFooBar`); T2 differences; auxiliary declarations realised on demand | — (noise, collapsed) | never | 2b; auxiliary declarations 2a; T2 differences 3 |

How differences are assigned:

* **Sub-declarations fold into their parent** (`Foo.mk` and `Foo.rec` with `Foo`). A
  deprecation's new name has its translations and sub-declarations counted with it, not as
  additions.
* **What Lean makes for an inductive type goes with its change of kind** (`kinds_changed`).
  When `Foo` is an inductive type on one side only, the names Lean made for it there
  (`Foo.rec`, `Foo.casesOn`, `Foo.noConfusion`, …, and `Foo.mk.inj`, `Foo.mk.injEq`, … for a
  constructor `Foo.mk`) are neither removals nor additions: they are in the change of kind's
  `made_by_lean`, in the JSON and counted in the text report, and the comment leaves them
  out, since no one writes them (Bryan, 2026-11-15). The suffixes are every one that hangs
  off an inductive type or a constructor in all of Mathlib and is never written by hand
  (`INDUCTIVE_MADE`, `CONSTRUCTOR_MADE`). A constructor or field that is gone is still a
  removal, since people write it, and a constructor whose type changed kind is not listed
  again. A structure kept as a deprecated alias has them on its deprecation. What Lean makes
  for a type that stays one, as a toolchain adding `ctorElim` would, is still listed one by
  one.
* **What Lean makes for a structure goes with its field, when one is restated**
  (`fold_made_for_fields`). A field is in the constructor's type, and so in `rec`'s,
  `casesOn`'s and the rest, and in some of their bodies: #45277 restated
  `TensorSigns.ε'_succ`, one line, and `mk`, `rec`, `casesOn`, `recOn` and `mk.noConfusion`
  changed their statements, and five of them their bodies, 10 items. They, and the
  constructor, which `structure` makes from the fields, are the field's `made_by_lean`, with
  its `structure`; the line reads "_(and the 7 declarations Lean made for
  `ComplexShape.TensorSigns` that changed with it)_", and the JSON names them. Unlike a change
  of kind's, they are counted in the comment, since they are statements that changed. Only
  those that changed in nothing but their statement and body are folded. A field is a name
  that binds its structure as `self` on both sides, and whose structure's one constructor
  changed its statement too, so a lemma that names a binder `self` is not one. With two
  fields of one structure restated, nothing is folded, since which one each name changed
  with is not said. A field added or removed changes the same names and folds nothing: no
  recording has one.
* **A generated translation that changed as its source did is listed under it**
  (`fold_copies`), in two classes. Under *attributes changed*, the change must read the same:
  `@[to_additive]` copies an instance's priority, so #45083 lowers four instances with two
  edits, and lists two, each "likewise" its additive copy. Under *arguments reordered*, the
  same binder positions must have moved, since the binders' text is translated. The copy must
  be generated (`g`) from its source (`x`), so a hand-written translation stays apart, and so
  do two `to_dual` partners that each name the other. The headline counts copies separately:
  "2 attribute changes (+2 generated copies)".
* **Renames** pair a removal with an addition by `st`, then `t`, then `s`. `same_statement`
  also pairs across surviving names. A removed name is matched against the *head* statement
  of names that survived but changed (T4), and a changed name's *base* statement against the
  new names. That is how #38489's shuffle of two names is caught (`FINDINGS.md`).
  A new name that a deprecation points at is that deprecation's target and is not paired, so
  a last pass (`renames_aliased_elsewhere`) looks there: a removed name whose statement is
  under such a target, when the alias is an existing name whose own statement changed (T4),
  is a rename whose alias was written under a neighbour's name, and its warning names that
  alias. #45735 at `9b01678` has two, from `add_deprecations.sh` on consecutive lines. An
  alias that still states what it did is a duplicate deprecated, and pairs nothing.
* **A name that is new at the merge base but arrives already deprecated** is *new names
  already deprecated* (`additions`): not an addition, and not *newly deprecated* either. A
  deprecated name keeps an old name working, so one that never existed is a name restored
  (#45070) or an alias written under the wrong name (#46064's stray alias), and the
  reviewer's question is why it exists, not whether it still means what the old name meant.
  Its shape component is *deprecations*, so #45070 reads as `deprecations`, "1 new name
  already deprecated; nothing else changed". Its item says where it points in a deprecation's
  words, without "(new name)", and a generated one adds "generated from `X`". Listed, not
  flagged, since #45070's was deliberate. Of the 35 recordings, 5 have one with every field,
  `46064-translated`, a commit made for the purpose, three; and #45536 at `72bf0a4` two more
  at 2a. When a removed name's statement is under such an
  alias, though, the alias was meant for the removed name and made under another: *deprecated
  alias made under another name*. In #45536 at `72bf0a4` a bare
  `@[to_additive]` on the alias of `nnnorm_zpow_abs` made `nnnorm_zsmul_abs`, and
  `nnnorm_abs_zsmul` was left with none (`data/case-studies/45536-72bf0a4/`).
* **A removed deprecated name and a new name arriving deprecated** are one *deprecated alias
  renamed* when the new one points where the old one did, or where that target now points,
  and states the same. A rename's find-and-replace does this to older aliases whose own names
  hold the old word: #45735 renamed `enorm_eq_nnnorm`, deprecated six days before, to
  `eNorm_eq_nnnorm`. The item is the old name's, and neither half is counted elsewhere. At
  rollout step 2b the halves never state the same, since the rename changes the type hash, so
  two plain aliases each with its target's type hash on its own side also pair. At 2a, with no
  type hash, the target alone would pair them (**proposed**; `FINDINGS.md`, *Step 2 without
  the structural hashes*). Of two candidates, the one with the old `since` is taken.
* **Each old name is described by two pointers** (`FINDINGS.md`, *Rename chains*): where it
  points now, and which name states its old statement. When a deprecated alias's statement
  changed (T4) and a new name states the old one, that name is the likely intended target.
  The warning names it, the name is not counted as an addition, and no diff is shown. Only new
  names are searched, so that a pruned case study classifies as its full dumps do. In
  #45536 at `72bf0a4`, `alias nnnorm_map := nnNorm_map` inside `namespace LinearIsometry`
  resolves past the `protected` `LinearIsometry.nnNorm_map` to the root lemma. When that is
  the cause, as it is when the intended target is `protected` and has the target's short
  name, the warning says so and gives the line to write: "…, but is `protected`, so the short
  name `nnNorm_map` skips it; write `protected alias nnnorm_map := LinearIsometry.nnNorm_map`",
  with `protected` if the old name had it, or "write it in full" if the alias is in another
  namespace. The line is right only inside the namespace, where all 9 recorded are written
  (checked 2026-11-20). #45536's author took the warning without this
  for a false positive. A shuffle
  reads the same way from both ends: "now states what `foo'` did; its old statement moved to
  `foo_univ`".
* **An older deprecation whose target changed** is re-pointed, as a rename's find-and-replace
  does. An alias written without a docstring gets one generated from its target's name, which
  changes with it; the dumper leaves such a docstring out of `d`, so only a written one is
  compared, and one reworded in the same PR is reported.
* **A plain alias whose target changed, deprecated on neither side,** is *aliases re-pointed*,
  worded as the older deprecations are: "now alias of `Measurable.subtypeVal` (was of
  `Measurable.subtype_coe`, which this PR deprecates)". Its generated docstring has no `d`
  either. It is listed, not flagged: whether a name in the form a rename retires should
  have been deprecated is a naming call, though #45865's reviewer asked. Its shape component
  is *alias changes*, not *deprecations*, so that a PR that only re-points an alias does not
  read as deprecations. Before, it read as a docstring reworded (#45865, #45536).
* **A rename left with no alias, beside a new name that arrives deprecated in favour of the
  rename's target,** keeps its class, and its warning adds "`M`, new and already deprecated,
  points there: was that meant to be this name?". #45865 at `dd66210` wrote the alias of
  `Dense.denseRange_val` as `Dense.denseRange_subtype_val`. The new name is still listed,
  under *new names already deprecated*. Had the rename been matched with the alias rather
  than its target, which sorts first, it would be *deprecated alias made under another name*,
  which says as much.
* **A new name already deprecated, beside a name the PR removes or deprecates that differs
  from it only in namespace** (`namespace_slips`), is most likely the alias meant for that
  name, written in the wrong namespace: #46064 at `4293ee9` removed
  `MeasureTheory.Lp.mem_Lp_iff_eLpNorm_lt_top` and wrote `alias mem_Lp_iff_eLpNorm_lt_top`
  inside `namespace MeasureTheory`, pointing at a `MemLp` lemma. Only the names tie the two,
  so the report asks and does not join them. A flagged removal's (or rename's) warning ends
  "…; `M`, new and already deprecated, differs from it only in namespace: was that meant to
  be this name?"; once the name is deprecated, as at #46064's head, the alias gets a note,
  "…; `N`, deprecated here too, differs from it only in namespace", and no flag. Removals
  come first, and each name pairs once. A name a rename's warning already names is skipped,
  and so is a generated one, since a translation that keeps the last component would pair
  with its own source (Bryan, 2026-11-18). With every field it fires only on #46064, at
  both commits, and on `46064-translated`; at 2a, which pairs no renames, also on #45865 at
  `dd66210`. `46064-translated`, a commit made for the purpose, has a `to_additive` alias in
  each of the two places: without the skip, a removal's warning would name the copy of the
  stray alias rather than the alias, and a renamed name's copy would be noted beside its own
  source (`data/case-studies/46064-translated/`).
* **A removed generated name whose source survives and translates to nothing** is still
  *removed without deprecation*, worded "…; it was generated from `X`, which no longer has the
  translation attribute that made it". The source must not be deprecated, and must not be any
  head row's new `x`: only the generated side has the pair's `x`, so a source that kept the
  attribute shows as the `x` of a new name, or of an existing one it now names. It does not say
  which attribute: `x` does not tell. #45865 at
  `e9b576f` deleted an `@[to_dual (attr := simp)]` line; the source's "−simp" is still listed
  apart, under *attributes changed*.
* **A reserved name in another module on each side** (`rs` on both) is an auxiliary
  declaration, not a move: "realised in `…LeftHomology` (was `…Exact`)". Lean realises
  `foo.congr_simp` and the rest in the first module that needs one, so it follows the proofs
  that use it, not `foo`. #44011's `Fork.ext.congr_simp` put "moves" in the shape of a PR that
  moved nothing.
* **Instances renamed** are listed but not flagged. They are rarely used by name, and the
  style guide does not require deprecating them. A *removed* instance is still flagged, since
  that can change what typeclass inference finds.

### Deprecation checks

For each new deprecation, the comparator checks what a reviewer checks today:

* **The old name still states what it stated at the merge base** (from rollout step 2b, and
  where `te` differs, step 4). T1, T1s and T2 pass; T3r,
  T3, T4u and T4 are flagged. Universes declared in another order are noted, not flagged: "the old
  name's universes `.{u, v}` → `.{v, u}`". Lean's own `+typeChanged` warning cannot make this check: it compares the
  alias with its target, both in the head environment, so a rename that also changed the
  statement passes.
* **For a plain `alias`, the old declaration's attributes and docstring reached the new name.**
  `Iff` aliases (`.mp` / `.mpr` directions) are not checked.
* **The old name's `protected` is kept.** A deprecation that drops it is flagged: `open Foo`
  now brings the short name into scope, where it can clash with a root name. Reviewers asked
  for it on #45536 and #45735, and #38489 merged with two. The warning says where the word
  goes, "write `protected` before `alias`", and writes no line. The line is
  `protected alias old := Foo.new` inside `namespace Foo` and
  `protected alias Foo.old := Foo.new` at the root, where #45788 writes its alias; each is
  wrong in the other place, the first an error, and a dump does not say where an alias is
  written. A name deprecated in place is told "keep it `protected`". One that gains it is
  noted, not flagged: `@[to_additive] protected alias` protects both copies, which #45735
  needed for a pair of fields only one of which had been protected.
* **The `since` date** exists, parses, and is not after the PR's date (`--date`). It is noted
  if it is more than 30 days before the PR, because the removal clock starts at `since`.
* **The target** is labelled as new in this PR or already existing. A target missing from the
  dump is not flagged, because a fixture dumps only the modules its commit touches.

For each removal of a deprecated declaration or module, the comparator reports its `since`
date. With `--cutoff`, a declaration deprecated after the cutoff is flagged. The headline gives
the date range. A newly deprecated module gets the `since` check, and its imports are listed
as its replacement.

### Shape

The shape is the set of components present, minus noise: `deprecation removal`,
`deprecations`, `additions`, `moves`, `de-duplication`, `statement changes`, …, or
`mixed: …` listing them. Two special cases:

* `de-duplication` plus `binder permutations` is still `de-duplication`, because a generated
  dual binds its variables in swapped roles. Reordered arguments (T3r) are in the same
  component, so they do not change that shape either; they are still listed.
* Proofs change alongside almost anything, so `proof changes` is the shape only when it is all
  there is.

The headline is a sentence for the shape, or the per-class counts for a mixed one. Where it
says that nothing else changed (`no API change`, `deprecations`, `additions`, `moves`,
`de-duplication`), it names what the dumps were not compared on (`not_compared`): statements
without `t`, or at step 2b when a type hash differs that only `s` could place, and definition
bodies without `semhash`'s `pi`, and it leaves "statement" out of what it lists as unchanged.
#45526 at 2a and 2b, 364 statements changed: "3 declarations deprecated (3 renamed); nothing
else changed (statements and definition bodies are not compared)." With every field the
headline is as before.

Exit status: by default `compareApi.py` still exits 0 only for a pure de-duplication, which was
phase 1's contract. `--expect SHAPE[,SHAPE…]` makes it 0 when the shape is one of those listed.
In CI, the comment always exits 0 (`PLAN.md`, *Decisions*).

## Rendering

`renderDelta.py` writes the body of the `#### Declarations diff (Lean)` section:

* `declsDiff.py`'s stamp and its `+N` / `−M` counts, unchanged;
* a shape line with per-class counts;
* a GitHub `[!WARNING]` box listing the items that need attention;
* one collapsible list per class, capped at 40 items, headed by the class without its
  statement tier: "arguments reordered under the same name", not "… (T3r)", since the tiers
  are this document's vocabulary rather than a reviewer's. Statement changes are open. Under
  statement changes and newly deprecated, up to 10 statement diffs are shown, each for a real
  change (T4) whose old statement no other name holds. Where another name holds it, the item
  names it instead: a line diff of two unrelated statements is all `-` then all `+`, and says
  less.
* a statement diff as a real line diff of a layout of the renderer's own (`statement_lines`):
  each binder group and each hypothesis on its own line, then the conclusion, each wrapped by
  itself at 100 columns, breaking outside brackets first; an instance binder without its
  automatic name, `[Foo α]`, unless the statement uses it; and a run of more than three
  unchanged lines cut to the line next to each change and `⋯`. The pretty-printer nests each
  arrow two columns further in and wraps at 120 wherever that lands, so the old diff, every
  line of both statements, marked every line after a change: #45277's dropped hypothesis was
  8 red lines and 6 green, and is now one red line. GitHub's Markdown colours whole lines in a
  `diff` block and shows HTML there as text; a `<pre>` keeps `<del>` and `<mark>` but no
  colour, so marks within a line were tried and not chosen (Bryan, 2026-11-17). The
  layout reads the pretty-printed type (`statement_parts`), so it is step 3's, with `s`.
* within a class, flagged items first, then those with something to say, then the routine
  ones, before the cap of 40 (`lead`). Routine means a deprecation that is a plain rename,
  "alias → `X` (new name)" and nothing more; an item of any other class is never routine, so
  only flagged items move there. A rename PR has hundreds of plain renames, and three times
  the cap hid the one item that mattered behind them: #45735's two notes, never shown to its
  author, and #45865's alias under a name that never existed at `dd66210`. Under newly
  deprecated, flagged items with a diff lead the flagged ones, so that no diff is capped away.
* within a class, the items grouped by module when they span more than one, as moves already
  were by module pair. A name is listed under the module it is in now, or was in if it is
  gone. The modules come in the order of their first item, then by name, and the cap of 40
  counts across them: #45536's 570 deprecations, in 101 modules, show the first 40 under 8
  modules and then "…and 517 more in 93 other modules".
* the attribute class grouped by note instead, when it is longer than the cap and one note
  covers more than half of it (`note_groups`): flagged notes first, then the others, fewest
  items first, each with its names under it, grouped by module as above; then the note that
  covers most, as a count per module, the modules holding most first, with what its items
  carry counted as the headline counts it: "reducibility semireducible → implicit_reducible
  (188 in 65 modules; +1 generated copy; +494 lemmas now used by `dsimp`)". The cap counts
  names and module lines alike. Making definitions `implicit_reducible` repeats one note per
  definition, and by module alone the cap hid every other note: all 6 of #44011's, behind 78,
  and #45277's `HomotopyCategory` made reducible, behind 188. Not when the note covering
  most covers a flagged item, which must lead; then the class is listed as any other.

### Links to the source

Given the PR number (`--pr`), every listed name links to its line in the PR's Files changed
tab, and every module to its file. Noise is not linked. GitHub anchors a file there by the
SHA-256 of its path, `#diff-…`, and a line by its side and number, `R12` in the head and `L12`
in the base. A name that survives is linked on the head side, and one that is gone on the
base side. Checked on #45083 and #44772 (2026-11-06): the anchors land on the line, a line
outside the changed regions lands on its file, and a renamed file is anchored by its new path.
`l` was checked against the source at every recorded commit the same day: of 10,499
declarations with a line, 9,564 are on a line that names them. The rest are anonymous
instances (on `instance`), sub-declarations on their parent's line, declarations made by an
attribute (on it), notations (on their docstring) and library notes. Those with no line are
auto-generated helpers or realised on demand, and never listed.

The link has to go somewhere else in two cases:

* **The file is not in the diff.** A declaration's file is in the diff exactly when its
  module's `src` differs between the sides, or the module is on one side only. When the file
  is not in the diff, the declaration is linked in the file at the head commit (or the base
  commit, `--base-sha`, for a name that is gone), and the item says "in a file this PR does
  not change". Whatever changed it was done elsewhere: an `attribute [simp] foo` in another
  file, or, for a proof, a change upstream. Fixtures cannot show this, since they dump only
  the modules a commit touches. Without `src` on both sides, the link goes into the diff.
* **The file was renamed.** GitHub pairs a deleted file with an added one whose contents are
  mostly the same, and files both under the new path. Only hashes of the contents are
  recorded, so the declarations stand in for them: a deleted module is taken as renamed to
  the new module that received more than half of its declarations (`renamed_modules`).
  Mathlib does move files outright and adds `deprecated_module` stubs later, in batches.
  From May to October 2026, 40 of 4,350 commits on master renamed 136 files, nearly all at
  97% similarity or more.

A link costs about 140 characters, and GitHub caps a comment at 65,536, which the PR summary
shares with the regex diff and the import changes. So a section longer than 30,000 characters
(`LINKED_SECTION_LIMIT`) is rendered again with links to its modules only, every class then
grouped by module. The warning box keeps a link on every name: those are the names a reviewer
must open, and the box is capped at 40 items, so it costs at most about 6 KB (5.0 KB for the
35 of #45735 at `9b01678`). With links on every name, #45536 is about 22 KB, against 7 KB without.

`--commit-diff` links into the page of the commit given by `--sha` instead. That page shows
the comparison's diff only when the base is the commit's parent, which is the case for a
fixture (`regenFixtures.sh`).

Everything that came from Lean source is untrusted text in a comment that a bot later
re-parses. That covers names, pretty-printed statements and deprecation messages. It goes
through `code`, `esc` or `fenced`, never straight into the Markdown:

* `declsDiff.py`'s guards (no line breaks, `-->` escaped);
* HTML escaping;
* code fences sized to their content;
* in a link's URL, a module name only through its path's SHA-256 or `quote`.

## Known limits

Beyond the tier weaknesses above:

* Attributes outside the curated list go unchecked, and `scoped` attributes are invisible.
* `g` flags what `infixl` and `macro` define (*Provenance*). Before mathlib4 #44835
  (2026-10-16), a translation whose attribute has arguments, such as
  `@[to_dual (attr := simp)]`, got a selection range of its own, so recordings older than that
  read it as hand-written. Its other false negatives have not been surveyed.
* A docstring's presence and verbatim preservation are checkable. Whether a transliterated
  docstring is *correct* is not.
* "Definition bodies changed" cannot tell a defeq rebuild through the dual from a real change.
  Without `--sem` it also fires for a body that mentions a renamed constant outside a proof
  (#45301), which is why the rollout's step 2b held it back (`HISTORY.md`).
* There is no axiom or `sorryAx` check.
* Names inside a note (an alias's target, "now states what `foo` did") are not linked.
* Deprecated aliases of names that were `to_additive` or `to_dual` translations of each other
  are not checked to be translations too (#45865, 16 of them).
* Fixtures dump only the modules a commit touches (`DEVELOPING.md`); CI dumps everything.
