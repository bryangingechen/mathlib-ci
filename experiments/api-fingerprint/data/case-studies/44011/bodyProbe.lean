/-
Copyright (c) 2026 Bryan Gin-ge Chen. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
-/
import Lean

/-!
# The #44011 case study's body probe

Whether a definition's body changed in anything but its proofs. For each definition (not
theorem) in the given modules, one line: its name, the hash of its body with every proof
erased, and the hash of its body as it is (`Expr.hash`, which unlike the dumper's `v` counts
universe names and `mdata`).

A proof here is an application headed by a theorem, which is what Lean makes of a proof
inside a definition (`foo._proof_n`, abstracted with the variables it uses), or a `fun` whose
body is one, since a field such as `map_id` can come out as `fun x => foo._proof_1 x` or as
`foo._proof_2` alone. Erasing proofs is sound for the API: two bodies that differ only in
proofs are definitionally equal, by proof irrelevance.

Run from a mathlib checkout built at each side, as `runPR.sh` dumps:

  lake env lean --run bodyProbe.lean OUT MOD…

For #44011 it ran on the 18 modules the PR touches: 672 definitions on each side, 7 with
different raw hashes, none with different erased hashes. `44011.{base,head}.bodies.tsv` keep
the 7 (`README.md`, *Three bodies changed, in their proofs*).
-/

open Lean

partial def erase (env : Environment) (e : Expr) : Expr :=
  if isProof e then mkConst `PROOF else
  match e with
  | .app f a => .app (erase env f) (erase env a)
  | .lam n t b bi => .lam n (erase env t) (erase env b) bi
  | .forallE n t b bi => .forallE n (erase env t) (erase env b) bi
  | .letE n t v b nd => .letE n (erase env t) (erase env v) (erase env b) nd
  | .mdata _ e => erase env e
  | .proj s i e => .proj s i (erase env e)
  | e => e
where
  isProof : Expr → Bool
    | .lam _ _ b _ => isProof b
    | e => match e.getAppFn with
      | .const c _ => (env.find? c).any (·.isTheorem)
      | _ => false

unsafe def main (args : List String) : IO UInt32 := do
  let out :: mods := args | IO.eprintln "usage: bodyProbe.lean OUT MOD…"; return 1
  let mods := mods.toArray.map String.toName
  initSearchPath (← findSysroot)
  enableInitializersExecution
  let env ← importModules (mods.map ({ module := · })) {} (trustLevel := 1024)
  let mut rows := #[]
  for (c, ci) in env.constants.toList do
    if ci.isTheorem || c.isInternalDetail || isPrivateName c then continue
    let some v := ci.value? | continue
    let some idx := env.getModuleIdxFor? c | continue
    unless mods.contains env.allImportedModuleNames[idx.toNat]! do continue
    rows := rows.push s!"{c}\t{(erase env v).hash}\t{v.hash}"
  IO.FS.writeFile out ("\n".intercalate (rows.qsort (· < ·)).toList ++ "\n")
  IO.eprintln s!"wrote {rows.size} rows to {out}"
  return 0
