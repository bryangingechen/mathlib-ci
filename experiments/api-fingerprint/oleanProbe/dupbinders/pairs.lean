import Mathlib

/-!
# PROBE: what the binders that share a name are (`FINDINGS.md`, *Binders that share a name*)

```
DUP_IN=path/to/written.tsv DUP_OUT=pairs.tsv lake env lean path/to/dupbinders/pairs.lean
```

Run from a built checkout. For each constant that `written.py` listed, and each name that two or
more binders of its leading `∀` telescope share, one row: the constant's row kind in
`written.tsv` (`decl` or `other`), its name, the shared name, whether the binders' types are
`same` (equal once instantiated), `defeq` or `differ`, and one cell per binder:
`position:kind:uses`. The kind is `inst` (instance-implicit), `type` (its type is a sort), `hyp`
(its type is a proposition) or `data`. The uses are `s` when a later binder's type or the
conclusion mentions it, and `p` when the value does (a theorem's proof, a definition's body).
-/

open Lean Meta

/-- The binder names of `e`'s leading `∀` telescope, in order. -/
partial def leading (e : Expr) (acc : Array Name := #[]) : Array Name :=
  match e with
  | .forallE n _ b _ => leading b (acc.push n)
  | .mdata _ b => leading b acc
  | _ => acc

/-- Each accessible name that occurs more than once in `ns`, with its positions. -/
def dups (ns : Array Name) : Array (Name × Array Nat) := Id.run do
  let mut out : Array (Name × Array Nat) := #[]
  for i in [0:ns.size] do
    let n := ns[i]!
    if n.isAnonymous || n.hasMacroScopes then continue
    if out.any (·.1 == n) then continue
    let mut pos := #[]
    for j in [0:ns.size] do
      if ns[j]! == n then pos := pos.push j
    if pos.size > 1 then out := out.push (n, pos)
  return out

def binderKind (x : Expr) : MetaM String := do
  let d ← x.fvarId!.getDecl
  if d.binderInfo.isInstImplicit then return "inst"
  let t ← instantiateMVars d.type
  if (← whnfR t).isSort then return "type"
  if (← isProp t) then return "hyp"
  return "data"

def rows (rowKind : String) (ci : ConstantInfo) : MetaM (Array String) := do
  let ns := leading ci.type
  let ds := dups ns
  forallBoundedTelescope ci.type ns.size fun xs concl => do
    let val? := (ci.value? (allowOpaque := true)).map (·.beta xs)
    let mut out := #[]
    for (nm, ps) in ds do
      let tys ← ps.mapM fun p => inferType xs[p]!
      let same := tys.all (· == tys[0]!)
      let defeq ← if same then pure true else
        tys.allM fun t => try isDefEq t tys[0]! catch _ => pure false
      let mut cells := #[]
      for p in ps do
        let x := xs[p]!.fvarId!
        let mut inStmt := concl.containsFVar x
        for k in [p+1:xs.size] do
          if (← inferType xs[k]!).containsFVar x then inStmt := true
        let inProof := val?.any (·.containsFVar x)
        let uses := (if inStmt then "s" else "") ++ (if inProof then "p" else "")
        cells := cells.push s!"{p}:{← binderKind xs[p]!}:{uses}"
      let ty := if same then "same" else if defeq then "defeq" else "differ"
      out := out.push s!"{rowKind}\t{ci.name}\t{nm}\t{ty}\t{" ".intercalate cells.toList}"
    return out

set_option maxHeartbeats 0 in
run_meta do
  let some inPath ← IO.getEnv "DUP_IN" | throwError "set DUP_IN"
  let some outPath ← IO.getEnv "DUP_OUT" | throwError "set DUP_OUT"
  let mut want : Std.HashMap String String := {}
  for l in ← IO.FS.lines inPath do
    let cols := l.splitOn "\t"
    if cols.length > 2 then want := want.insert cols[2]! cols[0]!
  let env ← getEnv
  let found := env.constants.map₁.fold (init := #[]) fun acc n ci =>
    match want[toString n]? with
    | some k => acc.push (k, ci)
    | none => acc
  let mut out := #[]
  for (k, ci) in found do
    out := out ++ (← rows k ci)
  IO.FS.writeFile outPath ("\n".intercalate out.toList ++ "\n")
  logInfo m!"{found.size} of {want.size} constants found, {out.size} rows"
