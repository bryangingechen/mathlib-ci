/-
Copyright (c) 2026 Bryan Gin-ge Chen. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
-/
import Lean
import Mathlib.Tactic.ToDual
import Mathlib.Tactic.ToAdditive
import Batteries.Tactic.Alias

/-!
# PROTOTYPE: dump an "API fingerprint" of a Lean environment

For every non-internal, non-private constant under the given module roots, emit one JSON
line recording what a *purely mechanical* refactor — replacing hand-written duplicates by
`to_additive` / `to_dual` tags — is supposed to leave invariant.

Two such dumps (merge base and PR head) are compared by `compareApi.py`.

## Output fields

| key | meaning |
|-----|---------|
| `n` | declaration name |
| `k` | kind: `thm` / `def` / `ax` / `ind` / `ctor` / `rec` / `opaq` / `quot` |
| `t` | hash of the type, normalised up to binder names, universe-param names and their declared order, how a level is written, `mdata`, and the proofs in it |
| `te` | hash of the type with every universe level erased, 32 bits: the same `te` and a different `t` mean that only the universes changed |
| `v` | hash of the value, normalised as `t` is; `null` for theorems (any proof that typechecks is as good) |
| `d` | hash of the docstring, with leading and trailing whitespace trimmed; `null` if undocumented, or if the docstring is the one `alias` generates (`isAliasDocstring`) |
| `a` | sorted list of load-bearing attributes (see `probeAttrs`) |
| `p` | `protected`? |
| `x` | translation provenance: the declaration whose `to_additive` or `to_dual` attribute made this one, or names it as an existing translation; itself if `to_dual self`. The side that carries the attribute gets no `x` from it (`translationSources`) |
| `g` | looks attribute-generated: its declaration range is its attribute's; a constructor or structure field takes its type's (`generatedHeuristic`) |
| `m` | defining module |
| `s` | pretty-printed type — only with `--pp`; screens out instance-path-only differences |
| `dep` | `{to, since, text}` from `@[deprecated]` — omitted when not deprecated |
| `al` | `{k, of}` from Batteries' `alias` registry (`k` is `plain`/`forward`/`reverse`) — omitted when not an alias |
| `rs` | `true` for a reserved name realised on demand (`foo.eq_1`, `foo.congr_simp`, …) — omitted otherwise |
| `uo` | `{d, p}`: the universe parameters in declared order (`d`, what `foo.{a, b}` binds) and the position of each in canonical order (`p`) — omitted when the two orders agree |
| `nu` | the number of universe parameters — omitted when there are none |
| `l` | line of the declaration's name in its module's source (its `selectionRange`); for an attribute-generated declaration, the line of the attribute — omitted when it has no declaration range. Not an API property: never compared, only used to link to the source |

The optional keys are left out rather than written as `null` because they are rare (for `l`,
its absence is; `nu` is left out when it is 0), and a full-`Mathlib` artifact pays for every
byte 352k times. A universe's canonical position is its order of first appearance in the type,
then, for those the type does not mention, its declared order: `t` and `v` number universes by
it.

After the declarations, one line per *module* under the roots:

| key | meaning |
|-----|---------|
| `mod` | module name |
| `dm` | `{since, text}` from `deprecated_module`, or `null` |
| `md` | hash of the module docstrings, each trimmed, or `null` if there are none |
| `imp` | the module's imports — only for deprecated modules, where they name the replacement |
| `src` | hash of the module's source file, found through `LEAN_SRC_PATH`, or `null` if it is not there. Two sides' hashes differ exactly when the file is in the PR's diff. Never reported as a change |

## Usage

```
lake env lean --run apiFingerprint.lean [--out FILE] [--attrs-out FILE] [--pp] [--entries] [--arts FILE] ROOT [ROOT ...]
```

`--pp` pretty-prints every type. On all of `Mathlib` that roughly doubles the walk and the
gzipped output (FINDINGS.md, *Cost at library scale*).

`--entries` imports with `loadExts := false`, as `dumpReasonableDecls.lean` does, and reads
attributes and translations from the per-module entries instead of the extension states. See
*Attributes from module entries*. It cannot be combined with `--pp` or `--attrs-out`, which
need the full import.

`--arts FILE` imports the modules it names from the files it gives, and every other module from
the search path as usual. `FILE` is a JSON array of pairs, a module name and Lean's
`ImportArtifacts`, `[[olean, olean.server, olean.private], [ir.sig, ir]]`. Given the merge
base's files for every module whose olean files differ from the head's, it imports the base's
environment from the head's build (`oleanProbe/baseview.sh`; `FINDINGS.md`, *Phase 3*, P5). `src` still hashes the source
files on the search path, which are the head's.

## Known gaps

* `probeAttrs` is a curated list — Lean has no generic attribute read-back. `--attrs-out`
  writes every registered attribute the list does not cover, for triage.
* `g` flags what `infixl` and `macro` define. Wants first-class provenance in
  `Mathlib/Tactic/Translate/Core.lean`.
* No `sorryAx` / axiom-dependency check yet.
-/

open Lean Meta

/-! ## Normalised structural hashing

Deliberately *not* rename-invariant across declarations: each declaration is compared
against its own past self, so constant names are significant. Binder names,
universe-parameter names and `mdata` are noise and are erased. So are the declared order of
universe parameters and the order of arguments to a universe `max`, both of which change
when `Type u` becomes `Type*` (see `hashLvl` and `collect`).

The declared order of the *constants a term mentions* is erased too: their universe arguments
are hashed in each constant's canonical order (`canonicalArgOrders`), and every level is
normalised first, so that `(max u v) + 1` and `max (u + 1) (v + 1)` hash alike. #40964 wrote
`TopModuleCat.{v} R` for `TopModuleCat R` and so reordered the universes of 45 declarations,
which moved the hashes of 128 that mention them, with nothing else changed. The declared
order is not noise, though, since it is what `foo.{a, b}` binds: it is recorded as `uo`, and a
change to it is reported on its own.

A second type hash, `te`, erases universe levels altogether. Where `t` differs and `te` does
not, only the universes changed: a de-generalisation such as `{X Y : ModuleCat R}` →
`{X Y : ModuleCat.{v} R}`, which ties two universes together, pretty-prints the same, and
would otherwise read as an instance-path difference.

Proofs are erased too: any two proofs of a proposition are as good as each other. Lean lifts a proof inside a definition or a statement out into a theorem
`foo._proof_n`, numbered by position in `foo`, so dropping one proof renumbers the rest, and
the statements that cite them. #44011 changed 3 definition bodies and 1 statement only so.
An application headed by a theorem, or a `fun` whose body is one, hashes as one constant
(`isErasedProof`). It costs a lookup for each constant, once per application spine.

This is a naive recursive hasher with no memoisation. It is cheap on types and on the
values of ordinary definitions, whose proofs are lifted out. It would need
sharing-awareness — or the `semantic_hash` package, which already has it — to hash
whole proof terms. -/

private def hashBI : BinderInfo → UInt64
  | .default => 101 | .implicit => 103 | .strictImplicit => 107 | .instImplicit => 109

/-- The arguments of a nest of `max`es. -/
private def maxArgs : Level → Array Level
  | .max a b => maxArgs a ++ maxArgs b
  | l => #[l]

private partial def hashLvl (lp : List Name) : Level → UInt64
  | .zero => 13
  | .succ l => mixHash 17 (hashLvl lp l)
  -- `max` is associative and commutative, and Lean orders its arguments by universe *name*
  -- when it normalises a level, so renaming `Type u` to `Type*` can swap them: #45302 turned
  -- `max x i` into `max u_5 u_7`. Hash the sorted arguments of the whole nest, not the tree.
  | l@(.max _ _) => ((maxArgs l).map (hashLvl lp)).qsort (· < ·) |>.foldl mixHash 19
  | .imax a b => mixHash 23 (mixHash (hashLvl lp a) (hashLvl lp b))
  -- canonical position, so `u`/`v` and `u_1`/`u_2` hash alike
  | .param n => mixHash 29 (hash ((lp.findIdx? (· == n)).getD 9999))
  | .mvar _ => 31

/-- A constant's universe parameters in canonical order: first appearance in its type, then
the rest as declared. The traversal order depends only on the term's structure. -/
def canonicalLevelParams (ci : ConstantInfo) : List Name :=
  let seen := (collectLevelParams {} ci.type).params.toList
  seen ++ ci.levelParams.filter (!seen.contains ·)

/-- For each constant whose declared and canonical orders differ, the declared position of each
of its universe parameters, in canonical order. Built once over the whole environment, as for
the simp set: per reference it would be a walk of the constant's type each time. -/
def canonicalArgOrders (env : Environment) : NameMap (Array Nat) :=
  env.constants.fold (init := {}) fun m n ci =>
    if ci.levelParams.length < 2 then m else
    let canon := canonicalLevelParams ci
    if canon == ci.levelParams then m else m.insert n (canon.toArray.map ci.levelParams.idxOf)

/-- `us`, the universe arguments of `n` in its declared order, in its canonical order. -/
private def canonicalArgs (orders : NameMap (Array Nat)) (n : Name) (us : List Level) :
    List Level :=
  if us.length < 2 then us else
  match orders.find? n with
  | some o => if o.size == us.length then o.toList.map (us[·]!) else us
  | none => us

/-- Is `n` a theorem? Then any application of it is a proof. -/
private def isTheorem (env : Environment) (n : Name) : Bool :=
  (env.find? n).any (·.isTheorem)

/-- Is `e` a proof the hasher erases: a theorem, applied or not, or a `fun` whose body is one?
A field such as `map_id` comes out as `fun x => foo._proof_1 x` or as `foo._proof_2` alone. -/
private def isErasedProof (env : Environment) : Expr → Bool
  | .lam _ _ b _ => isErasedProof env b
  | e => match e.getAppFn with
    | .const c _ => isTheorem env c
    | _ => false

/-- The hash an erased proof is given, whatever the proof. -/
private def proofHash : UInt64 := 61

/-- The structural hash. With `erase`, universe levels are left out altogether: sorts hash
alike, and so do a constant's instances at any universes.

Proofs are erased (`isErasedProof`): Lean abstracts a proof inside a definition or a statement
as `foo._proof_n`, numbered by position, so a proof added or removed elsewhere in `foo`
renumbers the rest (#44011). Two terms that differ only in proofs are definitionally equal by
proof irrelevance, since the context fixes each proof's type. A term with no proof in it
hashes as it did before proofs were erased. -/
private partial def hashE (env : Environment) (orders : NameMap (Array Nat)) (lp : List Name)
    (erase : Bool) : Expr → UInt64
  | .bvar i => mixHash 2 (hash i)
  | .fvar _ => 3
  | .mvar _ => 5
  | .sort l => if erase then 7 else mixHash 7 (hashLvl lp l.normalize)
  | .const n us => if isTheorem env n then proofHash else
      mixHash 11 (mixHash (hash n) <| if erase then 0 else
        (canonicalArgs orders n us).foldl (init := 0) fun h u => mixHash h (hashLvl lp u.normalize))
  | e@(.app ..) => if isErasedProof env e then proofHash else spine e
  | e@(.lam ..) => if isErasedProof env e then proofHash else lams e
  | .forallE _ d b bi => mixHash 43 (mixHash (go d) (mixHash (go b) (hashBI bi)))
  | .letE _ t v b _ => mixHash 47 (mixHash (go t) (mixHash (go v) (go b)))
  | .lit l => mixHash 53 (hash l)
  | .mdata _ e => go e
  | .proj s i e => mixHash 59 (mixHash (hash s) (mixHash (hash i) (go e)))
where
  go := hashE env orders lp erase
  /-- An application whose head is not a theorem: so neither is any prefix of it, and only the
  head and the arguments need checking. -/
  spine : Expr → UInt64
    | .app f a => mixHash 13 (mixHash (spine f) (go a))
    | e => go e
  /-- A `fun` whose body is not a proof: nor is that of any `fun` inside it. -/
  lams : Expr → UInt64
    | .lam _ d b bi => mixHash 41 (mixHash (go d) (mixHash (lams b) (hashBI bi)))
    | e => go e

/-! ## Attribute read-back

`AttributeImpl` carries `add` and `erase` and nothing else, so there is no generic way to
ask "which attributes does `n` have?". Each one must be probed through its own extension.
Attributes probed here are listed in `coveredAttrs`; `--attrs-out` reports the rest. -/

/-- Attributes that `probeAttrs` actually inspects. Everything else registered in the
environment is unchecked, and a real gate should fail when an unchecked attribute appears
that has not been explicitly classified as irrelevant. -/
def coveredAttrs : Array Name :=
  #[`simp, `instance, `reducible, `irreducible, `semireducible, `implicit_reducible,
    `instance_reducible, `deprecated, `ext, `norm_cast, `push_cast, `defeq]

/-- Probe the curated attribute list. Parameters that are part of the API (instance
priority, deprecation target, reducibility level) are folded into the tag.

The simp set and the `@[ext]` name set are passed in rather than read here: both are
O(library) to obtain, and reading them per declaration is quadratic over a whole
library — invisible on one module, ruinous on `Mathlib`. See `collect`. -/
def probeAttrs (simpThms : Meta.SimpTheorems) (extNms : NameSet)
    (simpSets : Array (String × Meta.SimpTheorems)) (n : Name) : CoreM (Array String) := do
  let mut out : Array String := #[]
  if simpThms.isLemma (.decl n) then out := out.push "simp"
  -- Attributes implemented as simp sets of their own (`norm_cast`'s three, `push_cast`).
  for (tag, thms) in simpSets do
    if thms.isLemma (.decl n) && !out.contains tag then out := out.push tag
  if simpThms.toUnfold.contains n then out := out.push "simp-unfold"
  if let some prio ← Meta.getInstancePriority? n then out := out.push s!"instance:{prio}"
  match ← getReducibilityStatus n with
  | .semireducible => pure ()
  | s => out := out.push s!"reducibility:{s.toAttrString}"
  -- `deprecated` is recorded separately, with its date and message: see `dep`.
  if extNms.contains n then out := out.push "ext"
  -- What `dsimp` uses. Lean tags a generated `rfl` lemma (`@[simps]`, equation lemmas) when it
  -- holds at the transparency `dsimp` unfolds, so making a definition `implicit_reducible`
  -- adds it, and taking that away removes it, silently (#44011). `backward_defeq` is not
  -- recorded: `dsimp` uses it only under `backward.defeqAttrib.useBackward`.
  if defeqAttr.hasTag (← getEnv) n then out := out.push "defeq"
  return out.qsort (· < ·)

/-- Declarations tagged `@[ext]`, flattened once. The `ext` extension exposes only a
`DiscrTree`, so there is no per-name lookup: scanning it inside the declaration loop is
quadratic. -/
def extNames (env : Environment) : NameSet :=
  let st := Meta.Ext.extExtension.getState env
  st.tree.values.foldl (init := {}) fun s e =>
    if st.erased.contains e.declName then s else s.insert e.declName

/-- Registered attributes `probeAttrs` does not look at. -/
def unclassifiedAttrs (env : Environment) : Array Name :=
  (getAttributeNames env).toArray.filter (!coveredAttrs.contains ·) |>.qsort (·.lt ·)

/-! ## Attributes from module entries (`--entries`)

`probeAttrs` and `translationSources` read extension *states*: the simp set, the instance
table, the translation maps. Those exist only after `importModules (loadExts := true)` has
run every registered extension's import hook, which costs +55 s and +350 MB on `Mathlib`.
A state is only a fold of per-module entries, though, and `finalizeImport` stores those
entries whether or not `loadExts` is set: the flag gates only `finalizePersistentExtensions`.
So `--entries` leaves `loadExts` off, as `dumpReasonableDecls.lean` does, and builds only
the states it needs, in one of two ways:

* **Plain maps** — matcher info, reducibility set from a later module, both translation
  maps — get their own import hook run (`loadExt`), exactly as `loadExts := true` would.
  Lean's own accessors then work unchanged. Without the first, `isReservedName` misses
  `foo.match_1.congr_eq_1`; without the second, `getReducibilityStatus` misses
  `attribute [irreducible] foo` written outside `foo`'s module.
* **Discrimination trees** — the simp sets, instances, `ext` — are what makes the full
  import expensive, and nothing here reads a tree. Their entries are folded into name sets
  instead, mirroring each extension's `addEntry`. Only `global` entries count: `scoped`
  ones apply inside their namespace, so the top-level state the probes read lacks them too.
  Erasing (`attribute [-simp] foo`) changes only the current file's state and writes no
  entry, so the entries are complete. -/

/-- Run one extension's own import hook over its stored entries and install the result: what
`loadExts := true` does for every registered extension (`finalizePersistentExtensions`), here
for one, with the same `.sync` and `.unlogged` it uses there. -/
def loadExt {α β σ : Type} [Inhabited σ] (ext : PersistentEnvExtension α β σ)
    (env : Environment) : IO Environment := do
  let s := ext.toEnvExtension.getState (asyncMode := .sync) env
  IO.eprintln s!"entries: {s.importedEntries.foldl (· + ·.size) 0} for {ext.name}"
  let state ← ext.addImportedFn s.importedEntries { env, opts := {} }
  return ext.toEnvExtension.setState (asyncMode := .sync) (log := .unlogged) env { s with state }

/-- The plain-map states that `collect` reads in `--entries` mode. -/
def loadMapExts (env : Environment) : IO Environment := do
  let translations (t : Mathlib.Tactic.Translate.TranslateData) :
      PersistentEnvExtension _ _ (List _ × Thunk (NameMap _)) := t.translations
  let env ← loadExt Match.Extension.extension env
  let env ← loadExt reducibilityExtraExt.ext env
  let env ← loadExt (translations Mathlib.Tactic.ToAdditive.data) env
  loadExt (translations Mathlib.Tactic.ToDual.data) env

/-- The global entries of a scoped extension, in import order. -/
def globalEntries {α β σ : Type} [Inhabited (ScopedEnvExtension.StateStack α β σ)]
    (env : Environment) (ext : ScopedEnvExtension α β σ) : Array α := Id.run do
  let mut out := #[]
  for i in [:env.header.moduleNames.size] do
    for e in ext.ext.getModuleEntries env i do
      if let .global a := e then out := out.push a
  return out

/-- What `SimpTheorems.isLemma (.decl n)` and `toUnfold.contains n` answer, for one simp set:
the `.decl` origins with `inv := false` (`fwd`) and `inv := true` (`bwd`, from `simp ←`), and
the definitions to unfold. -/
structure SimpNames where
  fwd        : NameSet := {}
  bwd        : NameSet := {}
  toUnfold   : NameSet := {}
  unfoldThms : NameMap (Array Name) := {}
  deriving Inhabited

/-- `SimpTheorems.eraseCore` on the sets above, including its walk over equation lemmas. -/
partial def SimpNames.erase (s : SimpNames) (n : Name) (inv : Bool) : SimpNames :=
  let s := if inv then { s with bwd := s.bwd.erase n } else { s with fwd := s.fwd.erase n }
  let s := { s with toUnfold := s.toUnfold.erase n }
  match s.unfoldThms.find? n with
  | some thms => thms.foldl (fun s t => s.erase t false) s
  | none => s

/-- `SimpTheorems.addSimpEntry` on the sets above. Adding `← n` drops a forward `n`, and the
other way round (`eraseFwdIfBwd`, lean4#4290). -/
def SimpNames.add (s : SimpNames) : SimpEntry → SimpNames
  | .thm { origin := .decl n _ inv, .. } =>
    let s := if (if inv then s.fwd else s.bwd).contains n then s.erase n !inv else s
    if inv then { s with bwd := s.bwd.insert n } else { s with fwd := s.fwd.insert n }
  | .thm _ => s
  | .toUnfold n => { s with toUnfold := s.toUnfold.insert n }
  | .toUnfoldThms n thms => { s with unfoldThms := s.unfoldThms.insert n thms }

def simpNames (env : Environment) (ext : SimpExtension) : SimpNames :=
  (globalEntries env ext).foldl SimpNames.add {}

/-- The discrimination-tree states `probeAttrs` reads, as name sets. -/
structure EntryIndex where
  simp     : SimpNames
  simpSets : Array (String × SimpNames)
  /-- `addInstanceEntry` keeps the last entry for a name. -/
  instPrio : NameMap Nat
  ext      : NameSet

def EntryIndex.build (env : Environment) : EntryIndex :=
  let nc := Meta.NormCast.normCastExt
  { simp := simpNames env Meta.simpExtension
    -- the same tags, in the same order, as `collect` passes to `probeAttrs`
    simpSets := #[("norm_cast", simpNames env nc.up), ("norm_cast", simpNames env nc.down),
      ("norm_cast", simpNames env nc.squash),
      ("push_cast", simpNames env Meta.NormCast.pushCastExt)]
    instPrio := (globalEntries env Meta.instanceExtension).foldl (init := {}) fun m e =>
      match e.globalName? with
      | some n => m.insert n e.priority
      | none => m
    ext := (globalEntries env Meta.Ext.extExtension).foldl (·.insert ·.declName) {} }

/-- `probeAttrs`, answered from an `EntryIndex` and an environment that has been through
`loadMapExts`. Must produce exactly the same tags. -/
def entryAttrs (env : Environment) (ix : EntryIndex) (n : Name) : Array String := Id.run do
  let mut out : Array String := #[]
  if ix.simp.fwd.contains n then out := out.push "simp"
  for (tag, s) in ix.simpSets do
    if s.fwd.contains n && !out.contains tag then out := out.push tag
  if ix.simp.toUnfold.contains n then out := out.push "simp-unfold"
  if let some prio := ix.instPrio.find? n then out := out.push s!"instance:{prio}"
  match getReducibilityStatusCore env n with
  | .semireducible => pure ()
  | s => out := out.push s!"reducibility:{s.toAttrString}"
  if ix.ext.contains n then out := out.push "ext"
  -- A tag attribute: its entries are read per module, with or without `loadExts`.
  if defeqAttr.hasTag env n then out := out.push "defeq"
  return out.qsort (· < ·)

/-! ## Provenance -/

/-- The inductive type `n` is a constructor or structure field of. -/
def ownerType? (env : Environment) (n : Name) : Option Name :=
  match env.find? n with
  | some (.ctorInfo c) => some c.induct
  | _ => do
    let p ← env.getProjectionFnInfo? n
    let .ctorInfo c ← env.find? p.ctorName | none
    return c.induct

/-- Whether `n` looks made by an attribute, from its declaration range, or `none` if it has no
range. A hand-written declaration's `selectionRange` (its `declId`) sits strictly inside its
`range`, which starts at the docstring or attributes. A declaration made by an attribute is
given the attribute's syntax for both (`addDeclarationRangesFromSyntax tgt (← getRef)`). So is
a structure's constructor or field, even when written by hand (`Lean.Elab.Structure`), so those
take their type's. Still flagged: what `infixl`, `notation` or `macro` define, which also gets
one syntax for both. As in `dumpReasonableDecls.lean`. -/
def generatedByRange? (env : Environment) (n : Name) : Option Bool :=
  (declRangeExt.find? env ((ownerType? env n).getD n)).map fun r =>
    r.range.pos == r.selectionRange.pos && r.range.endPos == r.selectionRange.endPos

/-- `g`: `generatedByRange?`, false without a range. -/
def generatedHeuristic (env : Environment) (n : Name) : Bool :=
  (generatedByRange? env n).getD false

/-- `x`, as translation ↦ source, and how many `to_dual` pairs the guard below rejects. As in
`dumpReasonableDecls.lean`. `to_additive` stores one entry, source ↦ translation. `to_dual`
stores two (`insertTranslation`): the declaration carrying the attribute ↦ the one it makes or
names, then the reverse; and a module's entries are exported in the order they were added. So
the first entry seen for a pair gives its direction. `to_dual self` stores `n ↦ n`. The entries
are stored whether or not `loadExts` is set, so this reads the same under `--entries`.

That order is an implementation detail, so it is checked against `generatedByRange?` on pairs
of public declarations: one whose source looks generated and whose translation has a range
that does not is counted, and any such pair leaves out `x`. A side with no range proves
nothing. An internal side, such as the `…._to_dual_1` that `to_dual none` makes, has no row,
and its range is not to be trusted: v4.35's Mathlib gave the one made from the `@[simps]` lemma
`Arrow.homMk_left` a selection range of its own, which reads as hand-written. On all of
`Mathlib` at v4.36.0-rc2 none is counted. -/
def translationSources (env : Environment) : NameMap Name × Nat := Id.run do
  let mut back : NameMap Name := {}
  let mut conflicts := 0
  for t in [Mathlib.Tactic.ToAdditive.data, Mathlib.Tactic.ToDual.data] do
    let mut seen : NameMap Name := {}
    for i in [:env.header.moduleNames.size] do
      for (src, info) in t.translations.getModuleEntries env i do
        let tgt := info.translation
        -- The reverse of a pair already seen, or a translation already recorded.
        if seen.find? src == some tgt || seen.contains tgt then continue
        seen := seen.insert tgt src
        if t.isDual && src != tgt && !src.isInternalDetail && !tgt.isInternalDetail &&
            generatedByRange? env src == some true && generatedByRange? env tgt == some false then
          conflicts := conflicts + 1
    for (tgt, src) in seen do
      unless back.contains tgt do
        back := back.insert tgt src
  return (back, conflicts)

/-! ## Deprecations and aliases

Both are read from module data, so neither needs `loadExts := true`: unlike the
attribute probes above, these would also work in the cheap `dumpReasonableDecls` pass. -/

/-- The `@[deprecated]` entry, as JSON: the replacement, the `since` date and the message. -/
def deprecationJson? (env : Environment) (n : Name) : Option Json :=
  (Linter.deprecatedAttr.getParam? env n).map fun d =>
    let opt : Option String → Json | some s => toJson s | none => .null
    Json.mkObj [("to", opt (d.newName?.map toString)), ("since", opt d.since?),
      ("text", opt d.text?)]

/-- `alias` registers what it aliases, and in which direction for an `Iff`. That lets a
deprecated alias be told apart from a deprecated declaration that still carries its own
proof. -/
def aliasJson? (env : Environment) (n : Name) : Option Json :=
  (Batteries.Tactic.Alias.aliasExt.find? env n).map fun
    | .plain t => Json.mkObj [("k", "plain"), ("of", toJson t.toString)]
    | .forward t => Json.mkObj [("k", "forward"), ("of", toJson t.toString)]
    | .reverse t => Json.mkObj [("k", "reverse"), ("of", toJson t.toString)]

/-- Whether `doc` is the docstring `alias` gives an alias written without one. Batteries'
`addAliasDocstring` writes "**Alias** of `X`." (or "…of the forward direction of…", "…of the
reverse direction of…"), followed by `X`'s own docstring after a `---` when `X` has one.
`to_additive` and `to_dual` give their copies of an alias the same. `d` leaves such a
docstring out: nobody wrote it, and it changes whenever the alias is re-pointed. -/
def isAliasDocstring (env : Environment) (n : Name) (doc : String) : Bool :=
  match Batteries.Tactic.Alias.aliasExt.find? env n with
  | some info =>
    let gen := info.toString
    doc.trimAscii.copy == gen || doc.startsWith s!"{gen}\n\n---\n\n"
  | none => false

/-- The hash of a module's source file, found through `LEAN_SRC_PATH` as the language server
finds it, or `none` if it is not there. Comparing it across the two sides says whether the
file is in the PR's diff, which decides where a link to one of its declarations goes. -/
def sourceHash? (sp : SearchPath) (mod : Name) : IO (Option UInt64) := do
  let some p ← sp.findModuleWithExt "lean" mod | return none
  return some (hash (← IO.FS.readBinFile p))

/-- One line per module under the roots. Deleting a deprecated module leaves no declaration
behind to compare, so modules need their own record. -/
def moduleJson (env : Environment) (idx : ModuleIdx) (mod : Name) (src : Option UInt64) : Json :=
  let dm? := env.getDeprecatedModuleByIdx? idx
  let opt : Option String → Json | some s => toJson s | none => .null
  let docs := (getModuleDoc? env mod).getD #[]
  let imps := match dm?, env.header.moduleData[idx.toNat]? with
    | some _, some d => d.imports.map (toJson ·.module.toString)
    | _, _ => #[]
  Json.mkObj <|
    [("mod", toJson mod.toString),
     ("dm", match dm? with
       | some e => Json.mkObj [("since", opt e.since?), ("text", opt e.message?)]
       | none => .null),
     ("md", if docs.isEmpty then .null
       else toJson (toString (hash (docs.map (·.doc.trimAscii.copy)).toList))),
     ("src", opt (src.map toString))]
    ++ if imps.isEmpty then [] else [("imp", Json.arr imps)]

/-! ## Collection -/

structure Fingerprint where
  kind       : String
  typeHash   : UInt64
  /-- `typeHash` with universe levels erased, truncated: only ever compared for equality
  between one declaration's two sides. -/
  typeHashErased : UInt32
  valHash    : Option UInt64
  docHash    : Option UInt64
  attrs      : Array String
  isProt     : Bool
  /-- Marked `meta`: `meta def`, a `meta section`, or a parser made by `syntax`, `notation` or
  `macro`. -/
  isMeta     : Bool
  translFrom : Option Name
  generated  : Bool
  module     : Name
  ppType     : Option String
  deprecation : Option Json
  aliasOf    : Option Json
  reserved   : Bool
  line       : Option Nat
  /-- The universe parameters in declared order, and the canonical position of each, when the
  two orders differ. -/
  univOrder  : Option (List Name × List Nat)
  univCount  : Nat

def declKind : ConstantInfo → String
  | .axiomInfo _ => "ax" | .defnInfo _ => "def" | .thmInfo _ => "thm"
  | .opaqueInfo _ => "opaq" | .quotInfo _ => "quot"
  | .inductInfo _ => "ind" | .ctorInfo _ => "ctor" | .recInfo _ => "rec"

/-- Matches `dumpReasonableDecls.lean`'s notion of a "reasonable" declaration. -/
def isReasonable (n : Name) (ci : ConstantInfo) : Bool :=
  !n.isInternalDetail && !isPrivateName n && !ci.isUnsafe

def sourceModule? (env : Environment) (n : Name) : Option Name := do
  let idx ← env.getModuleIdxFor? n
  env.allImportedModuleNames[idx.toNat]?

/-- Is module `m` selected? A root selects the modules under it, or with `exact` only
itself: a per-PR run that names the touched modules must not also pick up the modules a
deprecated stub imports, which are typically its replacement's submodules. -/
def underRoots (roots : Array Name) (exact : Bool) (m : Name) : Bool :=
  roots.isEmpty || roots.any fun r => if exact then r == m else r.isPrefixOf m

def inAnyRoot (env : Environment) (roots : Array Name) (exact : Bool) (n : Name) : Bool :=
  match sourceModule? env n with
  | none => roots.isEmpty
  | some m => underRoots roots exact m

def collect (roots : Array Name) (exact withPP entries : Bool) :
    MetaM (Array (Name × Fingerprint)) := do
  let env ← getEnv
  let (back, conflicts) := translationSources env
  let back ← if conflicts == 0 then pure back else do
    IO.eprintln s!"warning: to_dual's entry order disagrees with the declaration ranges on \
      {conflicts} pairs; leaving out x"
    pure {}
  let attrsOf : Name → CoreM (Array String) ← if entries then
      let ix := EntryIndex.build env
      -- An empty set here means a read went wrong, not that the library has none.
      IO.eprintln s!"entries: {ix.simp.fwd.size} simp (+{ix.simp.bwd.size} ←), \
        {ix.simp.toUnfold.size} simp-unfold, \
        {ix.simpSets.foldl (· + ·.2.fwd.size) 0} norm_cast/push_cast, \
        {ix.instPrio.size} instances, {ix.ext.size} ext, {back.size} translations"
      pure fun n => pure (entryAttrs env ix n)
    else do
      -- Hoisted: both are O(library), and reading them per declaration is quadratic.
      let simpThms ← Meta.simpExtension.getTheorems
      let extNms := extNames env
      let nc := Meta.NormCast.normCastExt
      let simpSets := #[("norm_cast", ← nc.up.getTheorems), ("norm_cast", ← nc.down.getTheorems),
        ("norm_cast", ← nc.squash.getTheorems),
        ("push_cast", ← Meta.NormCast.pushCastExt.getTheorems)]
      pure (probeAttrs simpThms extNms simpSets)
  -- A full-`Mathlib` walk takes minutes and writes nothing until it ends; without this
  -- there is no way to tell a slow run from a hung one.
  let orders := canonicalArgOrders env
  let t0 ← IO.monoMsNow
  IO.eprintln s!"{orders.size} constants declare their universes out of canonical order"
  let mut seen := 0
  let mut out : Array (Name × Fingerprint) := #[]
  for (n, ci) in env.constants.toList do
    unless isReasonable n ci && inAnyRoot env roots exact n do continue
    -- Number universe parameters canonically, not by declared order: `universe v u` and
    -- `universe u v` declare the same lemma, and `Type*` picks yet another order. The declared
    -- order is recorded on its own, as `uo`.
    let lp := canonicalLevelParams ci
    let ppType ← if withPP then (some ∘ toString) <$> ppExpr ci.type else pure none
    out := out.push (n, {
      kind := declKind ci
      typeHash := hashE env orders lp (erase := false) ci.type
      typeHashErased := (hashE env orders lp (erase := true) ci.type).toUInt32
      valHash := if ci.isTheorem then none else ci.value?.map (hashE env orders lp (erase := false))
      -- Trimmed: #40964 moved a docstring's `-/` up onto its last line, which changed only the
      -- trailing whitespace. Lean keeps it on v4.35, and since v4.36 in a Verso docstring.
      -- An alias's generated docstring is left out (`isAliasDocstring`).
      docHash := ((← findDocString? env n).filter (!isAliasDocstring env n ·)).map
        (hash ·.trimAscii.copy)
      attrs := ← attrsOf n
      isProt := isProtected env n
      isMeta := isMarkedMeta env n
      translFrom := back.find? n
      generated := generatedHeuristic env n
      module := (sourceModule? env n).getD .anonymous
      ppType
      deprecation := deprecationJson? env n
      aliasOf := aliasJson? env n
      reserved := isReservedName env n
      -- The name's line rather than the start of `range`, which is the docstring's: a link
      -- should land on `theorem foo …`, with the docstring and attributes just above it.
      -- `findDeclarationRanges?` gives a recursor or `noConfusion` its inductive's range.
      line := (← findDeclarationRanges? n).map (·.selectionRange.pos.line)
      univOrder := if lp == ci.levelParams then none
        else some (ci.levelParams, ci.levelParams.map lp.idxOf)
      univCount := ci.levelParams.length })
    seen := seen + 1
    if seen % 25000 == 0 then
      IO.eprintln s!"  … {seen} declarations in {(← IO.monoMsNow) - t0} ms"
  return out.qsort (fun a b => a.1.toString < b.1.toString)

def render (n : Name) (f : Fingerprint) : String :=
  let optStr : Option String → Json | some s => toJson s | none => Json.null
  Json.mkObj ([
    ("n", toJson n.toString),
    ("k", toJson f.kind),
    ("t", toJson (toString f.typeHash)),
    ("te", toJson (toString f.typeHashErased)),
    ("v", optStr (f.valHash.map toString)),
    ("d", optStr (f.docHash.map toString)),
    ("a", toJson f.attrs),
    ("p", toJson f.isProt),
    ("x", optStr (f.translFrom.map toString)),
    ("g", toJson f.generated),
    ("m", toJson f.module.toString),
    ("s", optStr f.ppType)]
    ++ (f.deprecation.map ("dep", ·)).toList
    ++ (f.aliasOf.map ("al", ·)).toList
    ++ (if f.reserved then [("rs", Json.bool true)] else [])
    ++ (if f.isMeta then [("mt", Json.bool true)] else [])
    ++ (f.univOrder.map fun (d, p) =>
        ("uo", Json.mkObj [("d", toJson (d.map toString)), ("p", toJson p)])).toList
    ++ (if f.univCount == 0 then [] else [("nu", toJson f.univCount)])
    ++ (f.line.map (("l", toJson ·))).toList) |>.compress

/-! ## Driver -/

structure DumpConfig where
  out       : System.FilePath := "api.jsonl"
  attrsOut  : Option System.FilePath := none
  withPP    : Bool := false
  exact     : Bool := false
  entries   : Bool := false
  arts      : Option System.FilePath := none
  roots     : Array Name := #[]

def helpText : String :=
"Dump an API fingerprint of a Lean environment (one JSON object per declaration).

Usage:
  lake env lean --run apiFingerprint.lean [OPTIONS] ROOT [ROOT ...]

Options:
  -o, --out FILE        fingerprint output (default: api.jsonl)
      --attrs-out FILE  write registered attributes that are NOT checked, one per line
      --pp              also record the pretty-printed type of every declaration
      --exact           select only the ROOT modules themselves, not modules under them
      --entries         import with loadExts := false and read attributes and translations
                        from per-module entries instead of extension states
      --arts FILE       import the modules FILE names from the files it gives: a JSON array
                        of [module, [[olean, olean.server, olean.private], [ir.sig, ir]]]
  -h, --help            show this message

Each ROOT is a module name (e.g. Mathlib.Order.Bounds.Basic, or Mathlib). It is imported,
and the output is restricted to declarations whose defining module is under some ROOT.
"

partial def parseArgs : List String → DumpConfig → IO DumpConfig
  | [], cfg => pure cfg
  | "-h" :: _, _ | "--help" :: _, _ => do IO.println helpText; IO.Process.exit 0
  | "--pp" :: r, cfg => parseArgs r { cfg with withPP := true }
  | "--exact" :: r, cfg => parseArgs r { cfg with exact := true }
  | "--entries" :: r, cfg => parseArgs r { cfg with entries := true }
  | "-o" :: f :: r, cfg | "--out" :: f :: r, cfg => parseArgs r { cfg with out := f }
  | "--attrs-out" :: f :: r, cfg => parseArgs r { cfg with attrsOut := some f }
  | "--arts" :: f :: r, cfg => parseArgs r { cfg with arts := some f }
  | a :: r, cfg =>
    -- an option that reached here is unknown, or was given without its argument
    if a.startsWith "-" then throw <| IO.userError s!"unknown or incomplete option: {a}"
    else parseArgs r { cfg with roots := cfg.roots.push a.toName }

unsafe def run (cfg : DumpConfig) : IO Unit := do
  initSearchPath (← findSysroot)
  enableInitializersExecution
  -- `Lean.withImportModules` hard-codes `loadExts := false` (it frees the compacted
  -- regions afterwards, which would dangle extension states). Under that setting the simp
  -- set, the instance table and EVERY `NameMapExtension` — including `to_additive`'s and
  -- `to_dual`'s translation maps — silently read as empty. So: `importModules` with
  -- `loadExts := true`, and no `freeRegions`. `--entries` does without the states.
  -- `--arts`: some modules from given files, such as the merge base's, the rest as usual.
  let arts : NameMap ImportArtifacts ← match cfg.arts with
    | none => pure {}
    | some f => do
      let ps ← IO.ofExcept <| (Json.parse (← IO.FS.readFile f)).bind
        (fromJson? · : Json → Except String (Array (String × ImportArtifacts)))
      IO.eprintln s!"importing {ps.size} modules from {f}"
      pure <| ps.foldl (fun m (k, a) => m.insert k.toName a) {}
  let env ← importModules (cfg.roots.map ({ module := · })) {} (trustLevel := 1024)
    (loadExts := !cfg.entries) (arts := arts)
  let env ← if cfg.entries then loadMapExts env else pure env
  let (rows, _) ← ((collect cfg.roots cfg.exact cfg.withPP cfg.entries).run' {} {}).toIO
    { fileName := "<apiFingerprint>", fileMap := default } { env }
  let mods := env.allImportedModuleNames.filterMap fun m =>
    if underRoots cfg.roots cfg.exact m then (env.getModuleIdx? m).map (·, m) else none
  let srcPath ← getSrcSearchPath
  IO.FS.withFile cfg.out .write fun h => do
    rows.forM fun (n, f) => h.putStrLn (render n f)
    mods.forM fun (i, m) => do h.putStrLn (moduleJson env i m (← sourceHash? srcPath m)).compress
  IO.eprintln s!"wrote {rows.size} declarations and {mods.size} modules to {cfg.out}"
  let un := unclassifiedAttrs env
  IO.eprintln s!"registered attributes NOT checked by probeAttrs: {un.size}"
  if let some p := cfg.attrsOut then
    IO.FS.withFile p .write fun h => un.forM fun a => h.putStrLn a.toString
    IO.eprintln s!"wrote the unchecked-attribute list to {p}"

def main (args : List String) : IO UInt32 := do
  let cfg ← parseArgs args {}
  if cfg.roots.isEmpty then
    IO.eprintln "error: at least one ROOT module is required\n"
    IO.eprintln helpText
    return 1
  -- Both read state `--entries` does not build: the delaborators and notation behind `ppExpr`
  -- (without them `=` prints as `Eq`), and attributes registered by imported modules (130 of
  -- the 317 in `Mathlib.Data.FP.Basic`'s import cone, such as Aesop's rule sets).
  if cfg.entries && (cfg.withPP || cfg.attrsOut.isSome) then
    IO.eprintln "error: --pp and --attrs-out need the full import; drop --entries"
    return 1
  unsafe run cfg
  return 0
