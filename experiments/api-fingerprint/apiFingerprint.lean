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
| `t` | hash of the type, normalised up to binder names, universe-param names and `mdata` |
| `v` | hash of the value; `null` for theorems (any proof that typechecks is as good) |
| `d` | hash of the docstring; `null` if undocumented |
| `a` | sorted list of load-bearing attributes (see `probeAttrs`) |
| `p` | `protected`? |
| `x` | translation provenance: the declaration this one is a translation of, if any |
| `g` | looks attribute-generated (see `generatedHeuristic`) |
| `m` | defining module |
| `s` | pretty-printed type — only with `--pp`; screens out instance-path-only differences |
| `dep` | `{to, since, text}` from `@[deprecated]` — omitted when not deprecated |
| `al` | `{k, of}` from Batteries' `alias` registry (`k` is `plain`/`forward`/`reverse`) — omitted when not an alias |
| `rs` | `true` for a reserved name realised on demand (`foo.eq_1`, `foo.congr_simp`, …) — omitted otherwise |

The three optional keys are left out rather than written as `null` because they are rare, and
a full-`Mathlib` artifact pays for every byte 352k times.

After the declarations, one line per *module* under the roots:

| key | meaning |
|-----|---------|
| `mod` | module name |
| `dm` | `{since, text}` from `deprecated_module`, or `null` |
| `md` | hash of the module docstrings, or `null` if there are none |
| `imp` | the module's imports — only for deprecated modules, where they name the replacement |

## Usage

```
lake env lean --run apiFingerprint.lean [--out FILE] [--attrs-out FILE] [--pp] ROOT [ROOT ...]
```

`--pp` pretty-prints every type. That is fine for one module but has not been measured on
all of `Mathlib`; see the handoff notes.

## Known gaps

* `probeAttrs` is a curated list — Lean has no generic attribute read-back. `--attrs-out`
  writes every registered attribute the list does not cover, for triage.
* `g` has false negatives (notably `@[to_dual (attr := simp)]`). Wants first-class
  provenance in `Mathlib/Tactic/Translate/Core.lean`.
* No `sorryAx` / axiom-dependency check yet.
-/

open Lean Meta

/-! ## Normalised structural hashing

Deliberately *not* rename-invariant across declarations: each declaration is compared
against its own past self, so constant names are significant. Binder names,
universe-parameter names and `mdata` are noise and are erased. So are the declared order of
universe parameters and the order of arguments to a universe `max`, both of which change
when `Type u` becomes `Type*` (see `hashLvl` and `collect`).

This is a naive recursive hasher with no memoisation. It is cheap on types and on the
values of ordinary definitions (Lean lifts nested proofs out into `foo._proof_n`
theorems, which appear here as plain constant references). It would need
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

private partial def hashE (lp : List Name) : Expr → UInt64
  | .bvar i => mixHash 2 (hash i)
  | .fvar _ => 3
  | .mvar _ => 5
  | .sort l => mixHash 7 (hashLvl lp l)
  | .const n us =>
    mixHash 11 (mixHash (hash n) (us.foldl (init := 0) fun h u => mixHash h (hashLvl lp u)))
  | .app f a => mixHash 13 (mixHash (hashE lp f) (hashE lp a))
  | .lam _ d b bi => mixHash 41 (mixHash (hashE lp d) (mixHash (hashE lp b) (hashBI bi)))
  | .forallE _ d b bi => mixHash 43 (mixHash (hashE lp d) (mixHash (hashE lp b) (hashBI bi)))
  | .letE _ t v b _ => mixHash 47 (mixHash (hashE lp t) (mixHash (hashE lp v) (hashE lp b)))
  | .lit l => mixHash 53 (hash l)
  | .mdata _ e => hashE lp e
  | .proj s i e => mixHash 59 (mixHash (hash s) (mixHash (hash i) (hashE lp e)))

/-! ## Attribute read-back

`AttributeImpl` carries `add` and `erase` and nothing else, so there is no generic way to
ask "which attributes does `n` have?". Each one must be probed through its own extension.
Attributes probed here are listed in `coveredAttrs`; `--attrs-out` reports the rest. -/

/-- Attributes that `probeAttrs` actually inspects. Everything else registered in the
environment is unchecked, and a real gate should fail when an unchecked attribute appears
that has not been explicitly classified as irrelevant. -/
def coveredAttrs : Array Name :=
  #[`simp, `instance, `reducible, `irreducible, `semireducible, `implicit_reducible,
    `instance_reducible, `deprecated, `ext, `norm_cast, `push_cast]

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

/-! ## Provenance -/

/-- A *hand-written* declaration's `selectionRange` (its `declId`) sits strictly inside its
`range`, which starts at the docstring or attributes. An attribute-*generated* declaration
is registered with `addDeclarationRangesFromSyntax tgt ref`, using the attribute's own
syntax, so its `range` and `selectionRange` coincide.

False negatives: fails for `@[to_dual (attr := simp)]`, where the attribute's reference
syntax differs from the surrounding one. -/
def generatedHeuristic (env : Environment) (n : Name) : Bool :=
  match declRangeExt.find? env n with
  | some r => r.range.pos == r.selectionRange.pos && r.range.endPos == r.selectionRange.endPos
  | none => false

/-- Target ↦ source, over both translation attributes. `to_dual` is symmetric and records
both directions, so this does not by itself identify which side was generated — combine
with `generatedHeuristic`. -/
def translationSources (env : Environment) : NameMap Name := Id.run do
  let mut back : NameMap Name := {}
  for t in [Mathlib.Tactic.ToAdditive.data, Mathlib.Tactic.ToDual.data] do
    for (src, info) in (t.translations.getState env).get do
      unless back.contains info.translation do
        back := back.insert info.translation src
  return back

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

/-- One line per module under the roots. Deleting a deprecated module leaves no declaration
behind to compare, so modules need their own record. -/
def moduleJson (env : Environment) (idx : ModuleIdx) (mod : Name) : Json :=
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
     ("md", if docs.isEmpty then .null else toJson (toString (hash (docs.map (·.doc)).toList)))]
    ++ if imps.isEmpty then [] else [("imp", Json.arr imps)]

/-! ## Collection -/

structure Fingerprint where
  kind       : String
  typeHash   : UInt64
  valHash    : Option UInt64
  docHash    : Option UInt64
  attrs      : Array String
  isProt     : Bool
  translFrom : Option Name
  generated  : Bool
  module     : Name
  ppType     : Option String
  deprecation : Option Json
  aliasOf    : Option Json
  reserved   : Bool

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

def collect (roots : Array Name) (exact withPP : Bool) :
    MetaM (Array (Name × Fingerprint)) := do
  let env ← getEnv
  let back := translationSources env
  -- Hoisted: both are O(library), and reading them per declaration is quadratic.
  let simpThms ← Meta.simpExtension.getTheorems
  let extNms := extNames env
  let nc := Meta.NormCast.normCastExt
  let simpSets := #[("norm_cast", ← nc.up.getTheorems), ("norm_cast", ← nc.down.getTheorems),
    ("norm_cast", ← nc.squash.getTheorems), ("push_cast", ← Meta.NormCast.pushCastExt.getTheorems)]
  -- A full-`Mathlib` walk takes minutes and writes nothing until it ends; without this
  -- there is no way to tell a slow run from a hung one.
  let t0 ← IO.monoMsNow
  let mut seen := 0
  let mut out : Array (Name × Fingerprint) := #[]
  for (n, ci) in env.constants.toList do
    unless isReasonable n ci && inAnyRoot env roots exact n do continue
    -- Number universe parameters by first appearance in the type, not by declared order:
    -- `universe v u` and `universe u v` declare the same lemma, and `Type*` picks yet
    -- another order. The traversal order depends only on the term's structure.
    let seenInType := (collectLevelParams {} ci.type).params.toList
    let lp := seenInType ++ ci.levelParams.filter (!seenInType.contains ·)
    let ppType ← if withPP then (some ∘ toString) <$> ppExpr ci.type else pure none
    out := out.push (n, {
      kind := declKind ci
      typeHash := hashE lp ci.type
      valHash := if ci.isTheorem then none else ci.value?.map (hashE lp)
      docHash := (← findDocString? env n).map hash
      attrs := ← probeAttrs simpThms extNms simpSets n
      isProt := isProtected env n
      translFrom := back.find? n
      generated := generatedHeuristic env n
      module := (sourceModule? env n).getD .anonymous
      ppType
      deprecation := deprecationJson? env n
      aliasOf := aliasJson? env n
      reserved := isReservedName env n })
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
    ++ (if f.reserved then [("rs", Json.bool true)] else [])) |>.compress

/-! ## Driver -/

structure DumpConfig where
  out       : System.FilePath := "api.jsonl"
  attrsOut  : Option System.FilePath := none
  withPP    : Bool := false
  exact     : Bool := false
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
  -h, --help            show this message

Each ROOT is a module name (e.g. Mathlib.Order.Bounds.Basic, or Mathlib). It is imported,
and the output is restricted to declarations whose defining module is under some ROOT.
"

partial def parseArgs : List String → DumpConfig → IO DumpConfig
  | [], cfg => pure cfg
  | "-h" :: _, _ | "--help" :: _, _ => do IO.println helpText; IO.Process.exit 0
  | "--pp" :: r, cfg => parseArgs r { cfg with withPP := true }
  | "--exact" :: r, cfg => parseArgs r { cfg with exact := true }
  | "-o" :: f :: r, cfg | "--out" :: f :: r, cfg => parseArgs r { cfg with out := f }
  | "--attrs-out" :: f :: r, cfg => parseArgs r { cfg with attrsOut := some f }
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
  -- `loadExts := true`, and no `freeRegions`.
  let env ← importModules (cfg.roots.map ({ module := · })) {} (trustLevel := 1024)
    (loadExts := true)
  let (rows, _) ← ((collect cfg.roots cfg.exact cfg.withPP).run' {} {}).toIO
    { fileName := "<apiFingerprint>", fileMap := default } { env }
  let mods := env.allImportedModuleNames.filterMap fun m =>
    if underRoots cfg.roots cfg.exact m then (env.getModuleIdx? m).map (·, m) else none
  IO.FS.withFile cfg.out .write fun h => do
    rows.forM fun (n, f) => h.putStrLn (render n f)
    mods.forM fun (i, m) => h.putStrLn (moduleJson env i m).compress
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
  unsafe run cfg
  return 0
