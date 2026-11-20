/-
Copyright (c) 2026 Bryan Gin-ge Chen. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
-/
import Lean
open Lean

/-!
# What Lean makes of the pair

For every constant `UnsafeRecTest` defines, internal ones included: its kind and safety,
whether its name is internal, its `@[implemented_by]` target, the constants of
`UnsafeRecTest` its value cites, and `Expr.hash` of its value (an opaque's too). Run from
`v1/` or `v2/` after `lake build`:

  lake env lean --run ../inspect.lean
-/

def kindStr : ConstantInfo → String
  | .defnInfo d => s!"def/{repr d.safety}" | .opaqueInfo o => s!"opaque/unsafe={o.isUnsafe}"
  | .thmInfo _ => "thm" | .axiomInfo _ => "axiom" | _ => "other"

unsafe def main : IO Unit := do
  initSearchPath (← findSysroot)
  enableInitializersExecution
  let env ← importModules #[{ module := `UnsafeRecTest }] {} (trustLevel := 1024) (loadExts := true)
  let some me := env.getModuleIdx? `UnsafeRecTest | throw <| IO.userError "no module"
  let mine := fun n => env.getModuleIdxFor? n == some me
  let mut rows := #[]
  for (n, ci) in env.constants.toList do
    unless mine n do continue
    let v? := ci.value? (allowOpaque := true)
    let cites := (v?.map (·.getUsedConstants.filter mine)).getD #[]
    let impl := (Compiler.getImplementedBy? env n).map toString |>.getD "-"
    rows := rows.push s!"{n}\t{kindStr ci}\tinternal={n.isInternalDetail}\timpl_by={impl}\tcites={cites.toList}\tExpr.hash={(v?.map (·.hash)).getD 0}"
  for r in rows.qsort (· < ·) do IO.println r
