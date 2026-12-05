import Lean

/-!
# PROBE: statements graded from the base's oleans (`FINDINGS.md`, *Phase 3*, P1)

The head's `Mathlib` is imported. For each selected module, the base's public `.olean` is read
with `readModuleData`, without importing it, and each base constant is paired by name with the
head's constant, wherever that now lives. A pair is compared structurally first, then graded in
`MetaM` in the head's environment:

* `same`: structurally equal, binder names and binder infos included (`mdata` ignored; two
  hygienic names, such as `inst._@…_hyg.49`, count as equal);
* `binder-names`: only binder names differ;
* `binder-info`: binder infos differ, and maybe names (`{a}` → `(a)` breaks callers);
* `universe-names`: equal once the base's universe parameters are renamed to the head's, in
  canonical order (by first appearance in the type, then as declared), as the dumper's hasher
  numbers them; `uord` says that the declared order changed too;
* `proofs`: equal once every proof is erased as the dumper erases them (an application headed
  by a theorem, or a `fun` whose body is one);
* `reorder`, for a type: equal by one of those steps once the base's leading binders are put
  in the head's order. The binders are paired by name where their types agree, then the rest by
  type, so a binder that moves can be renamed too, a name can move to another binder, and
  instance binders, whose names Lean numbers, are paired by their classes. `ro` gives each head
  binder's position in the base's telescope, and `rg` the step, often `universe-names`, since a
  binder's auto-bound universe moves with it;
* `deps`: equal but for the implicit arguments of constants whose own types changed in the PR,
  each compared by its explicit arguments only: the statement differs only because something
  it applies does, which is reported on its own;
* `defeq-reducible`, `defeq-instances`, `defeq-default`: `isDefEq` at that transparency, tried
  in that order, with a heartbeat limit;
* `not-defeq`, `timeout`, `unknown` (the base term names a constant the head lacks), `error`.

Each grade but `same` is written as a JSONL row, with flags: `bi` (the binder infos of the
leading telescope differ, which `isDefEq` does not see), `key` (the head symbol that `rw` keys
on differs: the left-hand side's for an `=`, `↔` or `HEq` conclusion, else the conclusion's),
`lp` (the number of universe parameters differs), `inst` (equal once instance-implicit
arguments are erased as well as proofs: an instance path, the comparator's T2), `c` (the
constants only one side mentions, up to 8 each), `dc` (the constants the base's term mentions
whose own types changed in the PR, found by a first pass of the structural steps over every
selected module), and, where a structural step finds the terms equal or a reorder does, `ba` and
`bx`:

* `ba`: each binder of a type's leading `∀` telescope whose name differs, as its position (in
  the head's telescope, for a reorder), its base name and its head name. These are the names
  that named arguments, `(α := …)`, address, so a caller that passes one by name breaks. A
  definition's value has no such telescope.
* `bx`: how many other binders differ in name: bound inside the statement, or in a value. No
  caller names them.

A term graded past those steps records neither, since its binders need not line up. A
definition whose type is reordered has its value graded as it is, past the structural steps:
its `fun` binders are not reordered.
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
  /-- The binders of the leading `∀` telescope whose names differ: position, base name, head
  name. Named arguments address these. -/
  args : Array (Nat × Name × Name) := #[]
  /-- How many other binders differ in name. -/
  inner : Nat := 0

/-- Two binder names differ unless they are equal or both hygienic (`inst._@…_hyg.49`): no
caller can write a hygienic name, so renumbering one changes nothing. `pos` is the binder's
position in the leading `∀` telescope, if it is in it. -/
def Flags.name (f : Flags) (pos : Option Nat) (n n' : Name) : Flags :=
  if n == n' || (n.hasMacroScopes && n'.hasMacroScopes) then f
  else
    let f := { f with names := true }
    match pos with
    | some i => { f with args := f.args.push (i, n, n') }
    | none => { f with inner := f.inner + 1 }

/-- Is `e` a proof the dumper erases: an application headed by a theorem, or a `fun` whose body
is one? `isThm` says which constants are theorems on this side. -/
def isErasedProof (isThm : Name → Bool) : Expr → Bool
  | .lam _ _ b _ => isErasedProof isThm b
  | .mdata _ e => isErasedProof isThm e
  | e => match e.getAppFn with
    | .const c _ => isThm c
    | _ => false

/-- Which arguments of an application of a constant to compare: given the constant, the masks
for the base's side and the head's (`true` = compare; arguments past a mask are compared), or
`none` to compare the application as it is. -/
abbrev SpineRule := Name → Option (Array Bool × Array Bool)

/-- The arguments a mask keeps. -/
def keep (mask : Array Bool) (args : Array Expr) : Array Expr := Id.run do
  let mut out := #[]
  for h : i in [0:args.size] do
    if mask.getD i true then out := out.push args[i]
  return out

/-- Structural equality, ignoring `mdata`, recording whether binder names or infos differ.
Levels are compared up to `Level.isEquiv`. With `erase`, two erased proofs are equal. With
`spine`, two applications of the same constant are compared on the arguments the rule keeps:
dropping instance-implicit arguments makes an instance path compare equal, and a coercion
swapped for another not. `lead` is the position in the leading `∀` telescope that `a` and `b`
stand at, if they do: `some 0` for a type, `none` for a value. -/
partial def cmp (isThmB isThmH : Name → Bool) (erase : Bool) (a b : Expr)
    (spine : Option SpineRule := none) (lead : Option Nat := none) : StateM Flags Bool := do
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
  | .app f x, .app g y =>
    if let some rule := spine then
      if let .const n _ := a.getAppFn then
        if b.getAppFn.isConstOf n then
          if let some (mb, mh) := rule n then
            let (xs, ys) := (keep mb a.getAppArgs, keep mh b.getAppArgs)
            if xs.size != ys.size then return false
            for x in xs, y in ys do
              unless ← go x y do return false
            return true
    return (← go f g) && (← go x y)
  | .lam n d e bi, .lam n' d' e' bi' => binder n d e bi n' d' e' bi' none
  | .forallE n d e bi, .forallE n' d' e' bi' => binder n d e bi n' d' e' bi' lead
  | .letE n t v e _, .letE n' t' v' e' _ =>
    modify (·.name none n n')
    return (← go t t') && (← go v v') && (← go e e')
  | .lit l, .lit l' => return l == l'
  | .proj s i e, .proj s' i' e' => return s == s' && i == i' && (← go e e')
  | _, _ => return false
where
  go a b := cmp isThmB isThmH erase a b spine
  binder n d e bi n' d' e' bi' (pos : Option Nat) := do
    modify (·.name pos n n')
    if bi != bi' then modify ({ · with infos := true })
    return (← go d d') && (← cmp isThmB isThmH erase e e' spine (pos.map (· + 1)))

/-- For each leading binder of a type, whether `p` holds of its binder info. -/
def binderMask (p : BinderInfo → Bool) (type : Expr) : Array Bool := Id.run do
  let mut out := #[]
  let mut e := type
  while true do
    match e with
    | .forallE _ _ b bi => out := out.push (p bi); e := b
    | .mdata _ b => e := b
    | _ => break
  return out

/-- Compare every argument but the instance-implicit ones, by the head's signature. -/
def instRule (env : Environment) : SpineRule := fun n =>
  (env.find? n).map fun c =>
    let m := binderMask (· != .instImplicit) c.type
    (m, m)

/-- Compare only the explicit arguments of a constant whose type changed, each side by its own
signature: `changed` maps such a constant to its base type. -/
def depsRule (env : Environment) (changed : NameMap Expr) : SpineRule := fun n => do
  let tb ← changed.find? n
  let c ← env.find? n
  return (binderMask (· == .default) tb, binderMask (· == .default) c.type)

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
  /-- Equal once instance-implicit arguments are erased too: an instance path. -/
  inst : Bool := false
  /-- The constants only the base's term mentions, and those only the head's does. -/
  consts : Option (Array Name × Array Name) := none
  /-- The leading telescope's binders whose names differ, and how many others do. -/
  args : Array (Nat × Name × Name) := #[]
  inner : Nat := 0
  /-- The constants the base's term mentions whose own types changed in the PR. -/
  deps : Array Name := #[]
  /-- A reorder: each head binder's position in the base's telescope, and the structural step
  at which the reordered type equals the head's. -/
  perm : Array Nat := #[]
  reorderGrade : Option String := none

def Grade.fields (g : Grade) : List (String × Json) :=
  [("g", toJson g.grade)] ++
  (if g.bi then [("bi", toJson true)] else []) ++
  (match g.key with | some (a, b) => [("key", toJson #[a, b])] | none => []) ++
  (if g.uord then [("uord", toJson true)] else []) ++
  (match g.lp with | some (a, b) => [("lp", toJson #[a, b])] | none => []) ++
  (match g.msg with | some m => [("msg", toJson m)] | none => []) ++
  (if g.ms > 0 then [("ms", toJson g.ms)] else []) ++
  (if g.inst then [("inst", toJson true)] else []) ++
  (match g.consts with | some (a, b) => [("c", toJson #[a, b])] | none => []) ++
  (if g.args.isEmpty then [] else
    [("ba", toJson (g.args.map fun (i, a, b) => Json.arr #[toJson i, toJson a, toJson b]))]) ++
  (if g.inner == 0 then [] else [("bx", toJson g.inner)]) ++
  (if g.deps.isEmpty then [] else [("dc", toJson g.deps)]) ++
  (if g.perm.isEmpty then [] else [("ro", toJson g.perm)]) ++
  (match g.reorderGrade with | some r => [("rg", toJson r)] | none => [])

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

/-- The structural steps, 1 to 3: as they are, with the base's universes renamed to the head's,
and with proofs erased. -/
structure Structural where
  /-- The grade, if one of the three steps finds the terms equal. -/
  grade : Option String
  /-- The base's term with its universes renamed. -/
  ren : Expr
  /-- The base's universe parameters with no counterpart in the head's, in canonical order. -/
  rest : List Name
  uord : Bool
  lp : Option (Nat × Nat)
  /-- The binders whose names differ, from the step that found the terms equal. -/
  flags : Flags := {}

/-- `isType`: the terms are types, whose leading `∀` telescope named arguments address. -/
def structural (cfg : CheckConfig) (isThmB isThmH : Name → Bool) (lpb lph : List Name)
    (eb eh : Expr) (isType : Bool := false) : Structural :=
  let gradeOf (fl : Flags) (g : String) := if fl.infos then "binder-info" else g
  let lead := if isType then some 0 else none
  -- 1. as they are
  let (ok, fl) := (cmp isThmB isThmH false eb eh none lead).run {}
  if ok then
    { grade := gradeOf fl (if fl.names then "binder-names" else "same"), ren := eb, rest := [],
      uord := false, lp := none, flags := fl }
  else
  -- 2. universes renamed, in canonical order
  let cb := canonical lpb eb
  let ch := canonical lph eh
  let n := min cb.length ch.length
  let σ : List (Name × Name) := (cb.take n).zip (ch.take n)
  let uord := cb.length == ch.length && lpb.map (fun u => (σ.lookup u).getD u) != lph
  let lp := if lpb.length != lph.length then some (lpb.length, lph.length) else none
  let ren := eb.instantiateLevelParams (σ.map (·.1)) (σ.map (mkLevelParam ·.2))
  let base := { grade := none, ren, rest := cb.drop n, uord, lp : Structural }
  let (ok, fl) := (cmp isThmB isThmH false ren eh none lead).run {}
  if ok then
    { base with grade := gradeOf fl (if lp.isSome then "universes" else "universe-names"),
                flags := fl }
  else
  -- 3. proofs erased
  let (ok, fl) := (cmp isThmB isThmH true ren eh none lead).run {}
  if ok && cfg.erase then { base with grade := gradeOf fl "proofs", flags := fl }
  else base

/-! ### Reorders -/

/-- The leading `∀` telescope of `e`: each binder's name, type and info, each type still under
the binders before it, and the body. `mdata` between the binders is dropped. -/
def leading (e : Expr) : Array (Name × Expr × BinderInfo) × Expr := Id.run do
  let mut out := #[]
  let mut e := e
  while true do
    match e with
    | .forallE n d b bi => out := out.push (n, d, bi); e := b
    | .mdata _ b => e := b
    | _ => break
  return (out, e)

/-- The free variables that stand for a telescope's binders while it is reordered. -/
def binderVars (n : Nat) : Array Expr :=
  (Array.range n).map fun i => .fvar ⟨.num `_oleancheck i⟩

/-- Each binder's type in a telescope, its bound variables replaced by `fvs`. -/
def openTypes (t : Array (Name × Expr × BinderInfo)) (fvs : Array Expr) : Array Expr :=
  (Array.range t.size).map fun i => t[i]!.2.1.instantiateRev (fvs.extract 0 i)

/-- A term with every universe level erased, to compare two binders' types before their
universes are paired. -/
def dropLevels (e : Expr) : Expr := e.replace fun
  | .sort _ => some (.sort .zero)
  | .const n _ => some (.const n [])
  | _ => none

/-- Pair the binders of two telescopes of one length: for each head binder, the position of its
base binder. By name first: the first base binder of that name not yet paired, leaving out
hygienic names (`inst✝`), which Lean numbers by position. Then each head binder left, in order,
takes the first base binder left whose type is its type up to universe levels, its earlier
binders read as their pairs; else the first base binder left. So two instance binders that swap
places are paired by their classes, and a binder that moves and is renamed by its type.

Last, the pairs by name are checked by type, up to universe levels and erased proofs, in the
head's order. The first whose types differ is dropped, and the binders are paired again, until
none differs. So a name that moves to a binder of another type, as in `{X : Nat → Type}
{α : Type}` → `{X : Type} {π : Nat → Type}`, does not pair the two `X`s. The check is no
stricter than the structural steps, so a pairing they find equal loses no pair. -/
def pairBinders (isThmB isThmH : Name → Bool) (tb th : Array (Name × Expr × BinderInfo)) :
    Array Nat := Id.run do
  let n := tb.size
  let fvs := binderVars n
  let typesB := (openTypes tb fvs).map dropLevels
  -- head binder `j`'s type, its earlier binders read as their pairs in `perm`
  let typeH (perm : Array Nat) (j : Nat) : Expr :=
    dropLevels (th[j]!.2.1.instantiateRev ((perm.extract 0 j).map (fvs[·]!)))
  let same (erase : Bool) (i : Nat) (ty : Expr) : Bool :=
    ((cmp isThmB isThmH erase typesB[i]! ty).run' {} : Bool)
  -- the rest by type, each head binder in order, given the pairs by name
  let byType (byName : Array (Option Nat)) : Array Nat := Id.run do
    let mut used := byName.foldl (init := Array.replicate n false) fun u o =>
      match o with | some i => u.set! i true | none => u
    let mut perm : Array Nat := #[]
    for j in [0:n] do
      match byName[j]! with
      | some i => perm := perm.push i
      | none =>
        let ty := typeH perm j
        let left := (List.range n).filter (!used[·]!)
        let i := (left.find? (same false · ty)).getD (left.headD 0)
        perm := perm.push i
        used := used.set! i true
    return perm
  let mut byName : Array (Option Nat) := Array.replicate n none
  let mut taken := Array.replicate n false
  for j in [0:n] do
    let nm := th[j]!.1
    if nm.hasMacroScopes then continue
    if let some i := (List.range n).find? fun i => !taken[i]! && tb[i]!.1 == nm then
      byName := byName.set! j (some i)
      taken := taken.set! i true
  let mut perm := byType byName
  for _ in [0:n] do
    let bad := (List.range n).find? fun j => match byName[j]! with
      | some i => !same true i (typeH perm j)
      | none => false
    match bad with
    | some j => byName := byName.set! j none; perm := byType byName
    | none => break
  return perm

/-- The base's telescope `tb` with body `body`, its binders put in the head's order (`perm`
gives each head binder's base position) and given the head's names; `none` if a binder's type
would then mention a binder after it. The binder infos stay the base's. -/
def permute (tb : Array (Name × Expr × BinderInfo)) (body : Expr) (names : Array Name)
    (perm : Array Nat) : Option Expr := Id.run do
  let n := tb.size
  let fvs := binderVars n
  let types := openTypes tb fvs
  let body := body.instantiateRev fvs
  -- `at_[i]`: where base binder `i` stands in the head's order
  let at_ := perm.zipIdx.foldl (init := Array.replicate n 0) fun a (i, j) => a.set! i j
  let later (j : Nat) (f : FVarId) : Bool := match f.name with
    | .num _ i => at_[i]! >= j
    | _ => false
  let hf := perm.map (fvs[·]!)
  let mut r := body.abstract hf
  for j in (List.range n).reverse do
    let ty := types[perm[j]!]!
    if ty.hasAnyFVar (later j) then return none
    r := .forallE names[j]! (ty.abstract (hf.extract 0 j)) r tb[perm[j]!]!.2.2
  return some r

/-- A type whose leading binders are the base's in another order. -/
structure Reorder where
  /-- For each binder of the head's telescope, the position of its base binder. -/
  perm : Array Nat
  /-- The structural step at which the reordered base type equals the head's. -/
  grade : String
  st : Structural
  /-- The binders whose names differ: their position in the head's telescope, the base name and
  the head name. -/
  args : Array (Nat × Name × Name)

/-- Step 3a: are the types `eb` and `eh` equal once the base's leading binders are put in the
head's order? The binders are paired by name where their types agree, then by type
(`pairBinders`). The reordered type takes the head's binder names, and then goes through the
structural steps, which rename its universes in its new canonical order. -/
def reorder (cfg : CheckConfig) (isThmB isThmH : Name → Bool) (lpb lph : List Name)
    (eb eh : Expr) : Option Reorder := do
  let (tb, body) := leading eb
  let (th, _) := leading eh
  guard (tb.size == th.size && tb.size > 1)
  let nh := th.map (·.1)
  let perm := pairBinders isThmB isThmH tb th
  guard (perm != Array.range tb.size)
  let e ← permute tb body nh perm
  let st := structural cfg isThmB isThmH lpb lph e eh (isType := true)
  let grade ← st.grade
  let args := (Array.range th.size).filterMap fun j =>
    let (n, n') := (tb[perm[j]!]!.1, nh[j]!)
    if n == n' || (n.hasMacroScopes && n'.hasMacroScopes) then none else some (j, n, n')
  return { perm, grade, st, args }

/-- Grade the base term `eb` (with universe parameters `lpb`) against the head term `eh`
(`lph`). `isThmB` and `isThmH` say which constants were declared as theorems on each side.
`changed` maps each constant whose type the structural steps find changed to its base type. -/
def gradeTerms (cfg : CheckConfig) (isThmB isThmH : Name → Bool) (changed : NameMap Expr)
    (lpb lph : List Name) (eb eh : Expr) (isType : Bool) : MetaM Grade := do
  let env ← getEnv
  let extra (g : Grade) : Grade :=
    if !isType then g else
    let (sb, sh) := (binderShape eb, binderShape eh)
    let (kb, kh) := (rwKey eb, rwKey eh)
    { g with bi := sb != sh, key := if kb != kh then some (kb, kh) else none }
  let st := structural cfg isThmB isThmH lpb lph eb eh isType
  let (ren, uord, lp) := (st.ren, st.uord, st.lp)
  if let some g := st.grade then
    return extra { grade := g, uord, lp, args := st.flags.args, inner := st.flags.inner }
  -- 3a. the leading binders in another order, and maybe renamed
  if isType then
    if let some r := reorder cfg isThmB isThmH lpb lph eb eh then
      return extra { grade := "reorder", uord := r.st.uord, lp := r.st.lp, args := r.args,
                     inner := r.st.flags.inner, perm := r.perm, reorderGrade := r.grade }
  -- what differs: instance arguments only, which constants, and which of them changed
  let (inst, _) := (cmp isThmB isThmH true ren eh (some (instRule env))).run {}
  let (cb', ch') := (ren.getUsedConstants, eh.getUsedConstants)
  let consts := (cb'.filter (!ch'.contains ·), ch'.filter (!cb'.contains ·))
  let consts := if consts.1.isEmpty && consts.2.isEmpty then none
    else some (consts.1.qsort Name.lt |>.extract 0 8, consts.2.qsort Name.lt |>.extract 0 8)
  let deps := cb'.filter (fun n => changed.contains n && !isThmB n) |>.qsort Name.lt |>.extract 0 8
  let g : Grade := { grade := "", uord, lp, inst, consts, deps }
  -- 3b. equal but for the implicit arguments of constants whose types changed
  let (depsOnly, _) := (cmp isThmB isThmH true ren eh (some (depsRule env changed))).run {}
  if !deps.isEmpty && depsOnly then
    return extra { g with grade := "deps" }
  -- 4. definitional equality, in the head's environment
  let missing := cb'.filter (!env.contains ·)
  unless missing.isEmpty do
    return extra { g with grade := "unknown", msg := some (toString missing.toList) }
  if !isType && !cfg.values then
    return { g with grade := "differs" }
  -- base universes with no head counterpart become level metavariables
  let ren ← if st.rest.isEmpty then pure ren else do
    let us ← st.rest.mapM fun _ => mkFreshLevelMVar
    pure (ren.instantiateLevelParams st.rest us)
  let t0 ← IO.monoMsNow
  let mut grade := "not-defeq"
  let mut msg := none
  for (t, label) in [(TransparencyMode.reducible, "defeq-reducible"),
      (.instances, "defeq-instances"), (.default, "defeq-default")] do
    match ← guarded (withTransparency t (isDefEq ren eh)) with
    | .ok true => grade := label; break
    | .ok false => pure ()
    | .error m => grade := if m == "timeout" then "timeout" else "error"; msg := some m; break
  return extra { g with grade, msg, ms := (← IO.monoMsNow) - t0 }

end OleanCheck
