import Lean

/-!
# PROBE: statements graded from the base's oleans (`OLEAN_PLAN.md`, P1)

The head's `Mathlib` is imported. For each selected module, the base's public `.olean` is read
with `readModuleData`, without importing it, and each base constant is paired by name with the
head's constant, wherever that now lives. A pair is compared structurally first, then graded in
`MetaM` in the head's environment:

* `same`: structurally equal, binder names and binder infos included (`mdata` ignored);
* `binder-names`: only binder names differ;
* `binder-info`: binder infos differ, and maybe names (`{a}` → `(a)` breaks callers);
* `universe-names`: equal once the base's universe parameters are renamed to the head's, in
  canonical order (by first appearance in the type, then as declared), as the dumper's hasher
  numbers them; `uord` says that the declared order changed too;
* `proofs`: equal once every proof is erased as the dumper erases them (an application headed
  by a theorem, or a `fun` whose body is one);
* `defeq-reducible`, `defeq-instances`, `defeq-default`: `isDefEq` at that transparency, tried
  in that order, with a heartbeat limit;
* `not-defeq`, `timeout`, `unknown` (the base term names a constant the head lacks), `error`.

Each grade but `same` is written as a JSONL row, with flags: `bi` (the binder infos of the
leading telescope differ, which `isDefEq` does not see), `key` (the head symbol that `rw` keys
on differs: the left-hand side's for an `=`, `↔` or `HEq` conclusion, else the conclusion's),
and `lp` (the number of universe parameters differs).
-/

open Lean Meta

namespace OleanCheck

/-- A constant's kind as declared. A module's public `.olean` exports a theorem, and a definition
that is not exposed, as an axiom; `privateConstKindsExt` records the original kind. -/
def kind : ConstantKind → String
  | .axiom => "ax" | .defn => "def" | .thm => "thm" | .opaque => "opaq" | .quot => "quot"
  | .induct => "ind" | .ctor => "ctor" | .recursor => "rec"

/-- The name `privateConstKindsExt` registers its entries under. -/
def kindsExt : Name := (Name.mkNum `_private.Lean.OriginalConstKind 0) ++ `Lean.privateConstKindsExt

/-- The original kinds recorded in a module's `.olean`. -/
unsafe def originalKinds (d : ModuleData) : NameMap ConstantKind :=
  match d.entries.find? (·.1 == kindsExt) with
  | some (_, es) => es.foldl (init := {}) fun m e =>
    let (n, k) : Name × ConstantKind := unsafeCast e
    m.insert n k
  | none => {}

/-! ## Structural comparison -/

structure Flags where
  names : Bool := false
  infos : Bool := false

/-- Is `e` a proof the dumper erases: an application headed by a theorem, or a `fun` whose body
is one? `isThm` says which constants are theorems on this side. -/
def isErasedProof (isThm : Name → Bool) : Expr → Bool
  | .lam _ _ b _ => isErasedProof isThm b
  | .mdata _ e => isErasedProof isThm e
  | e => match e.getAppFn with
    | .const c _ => isThm c
    | _ => false

/-- Structural equality, ignoring `mdata`, recording whether binder names or infos differ.
Levels are compared up to `Level.isEquiv`. With `erase`, two erased proofs are equal. -/
partial def cmp (isThmB isThmH : Name → Bool) (erase : Bool) (a b : Expr) : StateM Flags Bool := do
  let a := a.consumeMData
  let b := b.consumeMData
  if erase && isErasedProof isThmB a && isErasedProof isThmH b then return true
  match a, b with
  | .bvar i, .bvar j => return i == j
  | .fvar i, .fvar j => return i == j
  | .mvar i, .mvar j => return i == j
  | .sort u, .sort v => return u.isEquiv v
  | .const n us, .const m vs =>
    return n == m && us.length == vs.length && (us.zip vs).all fun (u, v) => u.isEquiv v
  | .app f x, .app g y => return (← go f g) && (← go x y)
  | .lam n d e bi, .lam n' d' e' bi' => binder n d e bi n' d' e' bi'
  | .forallE n d e bi, .forallE n' d' e' bi' => binder n d e bi n' d' e' bi'
  | .letE n t v e _, .letE n' t' v' e' _ =>
    if n != n' then modify ({ · with names := true })
    return (← go t t') && (← go v v') && (← go e e')
  | .lit l, .lit l' => return l == l'
  | .proj s i e, .proj s' i' e' => return s == s' && i == i' && (← go e e')
  | _, _ => return false
where
  go := cmp isThmB isThmH erase
  binder n d e bi n' d' e' bi' := do
    if n != n' then modify ({ · with names := true })
    if bi != bi' then modify ({ · with infos := true })
    return (← go d d') && (← go e e')

/-- The universe parameters in canonical order: by first appearance in `e`, then the rest as
declared. -/
def canonical (lps : List Name) (e : Expr) : List Name :=
  let seen := (collectLevelParams {} e).params.toList.filter lps.contains
  seen ++ lps.filter (!seen.contains ·)

/-- The binder infos of the leading `∀` telescope, as one character each. -/
def binderShape : Expr → String
  | .forallE _ _ b bi => (match bi with
      | .default => "(" | .implicit => "{" | .strictImplicit => "⦃" | .instImplicit => "[") ++
      binderShape b
  | .mdata _ e => binderShape e
  | _ => ""

/-- The head symbol `rw` keys on, syntactically: strip the leading `∀`s; for an `Eq`, `Iff` or
`HEq` conclusion take its left-hand side; then the head of that application, with its number of
arguments. A bound variable is named by its position in the telescope. -/
def rwKey (e : Expr) : String := Id.run do
  let mut e := e
  let mut depth := 0
  while true do
    match e with
    | .forallE _ _ b _ => e := b; depth := depth + 1
    | .mdata _ b => e := b
    | _ => break
  let lhs := match e.getAppFn.constName?, e.getAppNumArgs with
    | some ``Eq, 3 => e.getArg! 1
    | some ``Iff, 2 => e.getArg! 0
    | some ``HEq, 4 => e.getArg! 1
    | _, _ => e
  let lhs := lhs.consumeMData
  let f := lhs.getAppFn
  let head := match f with
    | .const n _ => n.toString
    | .bvar i => s!"#{depth - 1 - i}"
    | .sort _ => "Sort" | .lit _ => "lit" | .lam .. => "fun" | .forallE .. => "∀"
    | .proj s i _ => s!"{s}.{i + 1}"
    | _ => "?"
  return s!"{head}/{lhs.getAppNumArgs}"

/-! ## Grading -/

structure Grade where
  grade : String
  bi : Bool := false
  key : Option (String × String) := none
  uord : Bool := false
  lp : Option (Nat × Nat) := none
  msg : Option String := none
  ms : Nat := 0

def Grade.fields (g : Grade) : List (String × Json) :=
  [("g", toJson g.grade)] ++
  (if g.bi then [("bi", toJson true)] else []) ++
  (match g.key with | some (a, b) => [("key", toJson #[a, b])] | none => []) ++
  (if g.uord then [("uord", toJson true)] else []) ++
  (match g.lp with | some (a, b) => [("lp", toJson #[a, b])] | none => []) ++
  (match g.msg with | some m => [("msg", toJson m)] | none => []) ++
  (if g.ms > 0 then [("ms", toJson g.ms)] else [])

structure CheckConfig where
  heartbeats : Nat := 200000
  /-- Grade a definition's value by `isDefEq` too, where it differs beyond proofs. -/
  values : Bool := false
  /-- Erase proofs before `isDefEq` (the `proofs` grade). Without it, `isDefEq` sees them. -/
  erase : Bool := true

/-- Run `x` with a fresh heartbeat budget, catching runtime exceptions too. -/
def guarded (x : MetaM α) : MetaM (Except String α) :=
  tryCatchRuntimeEx (withCurrHeartbeats (.ok <$> x)) fun e => do
    if e.isMaxHeartbeat then return .error "timeout"
    return .error (← e.toMessageData.toString)

/-- Grade the base term `eb` (with universe parameters `lpb`) against the head term `eh`
(`lph`). `isThmB` and `isThmH` say which constants were declared as theorems on each side. -/
def gradeTerms (cfg : CheckConfig) (isThmB isThmH : Name → Bool) (lpb lph : List Name)
    (eb eh : Expr) (isType : Bool) : MetaM Grade := do
  let env ← getEnv
  let extra (g : Grade) : Grade :=
    if !isType then g else
    let (sb, sh) := (binderShape eb, binderShape eh)
    let (kb, kh) := (rwKey eb, rwKey eh)
    { g with bi := sb != sh, key := if kb != kh then some (kb, kh) else none }
  -- 1. as they are
  let (ok, fl) := (cmp isThmB isThmH false eb eh).run {}
  if ok then
    return extra { grade := if fl.infos then "binder-info" else if fl.names then "binder-names" else "same" }
  -- 2. universes renamed, in canonical order
  let cb := canonical lpb eb
  let ch := canonical lph eh
  let n := min cb.length ch.length
  let σ : List (Name × Name) := (cb.take n).zip (ch.take n)
  let uord := cb.length == ch.length && lpb.map (fun u => (σ.lookup u).getD u) != lph
  let lp := if lpb.length != lph.length then some (lpb.length, lph.length) else none
  let ren := eb.instantiateLevelParams (σ.map (·.1)) (σ.map (mkLevelParam ·.2))
  let (ok, fl) := (cmp isThmB isThmH false ren eh).run {}
  if ok then
    let g := if fl.infos then "binder-info" else if lp.isSome then "universes" else "universe-names"
    return extra { grade := g, uord, lp }
  -- 3. proofs erased
  let (ok, fl) := (cmp isThmB isThmH true ren eh).run {}
  if ok && cfg.erase then
    return extra { grade := if fl.infos then "binder-info" else "proofs", uord, lp }
  -- 4. definitional equality, in the head's environment
  let missing := ren.getUsedConstants.filter (!env.contains ·)
  unless missing.isEmpty do
    return extra { grade := "unknown", uord, lp, msg := some (toString missing.toList) }
  if !isType && !cfg.values then
    return { grade := "differs", uord, lp }
  -- base universes with no head counterpart become level metavariables
  let rest := cb.drop n
  let ren ← if rest.isEmpty then pure ren else do
    let us ← rest.mapM fun _ => mkFreshLevelMVar
    pure (ren.instantiateLevelParams rest us)
  let t0 ← IO.monoMsNow
  let mut grade := "not-defeq"
  let mut msg := none
  for (t, label) in [(TransparencyMode.reducible, "defeq-reducible"),
      (.instances, "defeq-instances"), (.default, "defeq-default")] do
    match ← guarded (withTransparency t (isDefEq ren eh)) with
    | .ok true => grade := label; break
    | .ok false => pure ()
    | .error m => grade := if m == "timeout" then "timeout" else "error"; msg := some m; break
  return extra { grade, uord, lp, msg, ms := (← IO.monoMsNow) - t0 }

end OleanCheck
