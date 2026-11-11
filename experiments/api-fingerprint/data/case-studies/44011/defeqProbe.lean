/-
Copyright (c) 2026 Bryan Gin-ge Chen. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
-/
import Lean

/-!
# The #44011 case study's `defeq` probe

What the fingerprint leaves out about definitional equalities. For each theorem in the given
modules that has either tag, one row:

* `df`: tagged `@[defeq]`, which `dsimp` uses. For a generated theorem whose proof is `rfl`
  (a `@[simps]` projection, an equation lemma), Lean sets it when the equation holds at
  implicit transparency, which unfolds `@[reducible]` and `@[implicit_reducible]`
  definitions and instances, and nothing else;
* `bd`: tagged `@[backward_defeq]`, which `dsimp` uses only under
  `set_option backward.defeqAttrib.useBackward true`: the equation holds at default
  transparency. Every `@[defeq]` theorem is also `@[backward_defeq]`.

So whether a definition is `implicit_reducible` decides `df` for its `@[simps]` lemmas, and
the dumper records the first (`reducibility:` in `a`) but not the second.

Run from a mathlib checkout built at each side, as `runPR.sh` dumps:

  lake env lean --run defeqProbe.lean OUT MOD…

For #44011 it ran on the 18 modules the PR touches and on 22 it does not, those under
`Algebra/Homology`, `CategoryTheory/Abelian` and `RepresentationTheory/Homological` that say
`cycles` or `leftHomology` (`README.md`, *What the report does not say*). The two outputs are
concatenated in `44011.{base,head}.defeq.jsonl`.
-/

open Lean

def isReasonable (n : Name) (ci : ConstantInfo) : Bool :=
  !n.isInternalDetail && !isPrivateName n && !ci.isUnsafe

unsafe def main (args : List String) : IO UInt32 := do
  let out :: mods := args | IO.eprintln "usage: defeqProbe.lean OUT MOD…"; return 1
  let mods := mods.toArray.map String.toName
  initSearchPath (← findSysroot)
  enableInitializersExecution
  let env ← importModules (mods.map ({ module := · })) {} (trustLevel := 1024) (loadExts := true)
  let mut rows := #[]
  for (c, ci) in env.constants.toList do
    unless ci.isTheorem && isReasonable c ci do continue
    let some idx := env.getModuleIdxFor? c | continue
    let some m := env.allImportedModuleNames[idx.toNat]? | continue
    unless mods.contains m do continue
    let df := defeqAttr.hasTag env c
    let bd := backwardDefeqAttr.hasTag env c
    unless df || bd do continue
    rows := rows.push <| Json.mkObj [
      ("n", toJson c.toString), ("m", toJson m.toString), ("df", toJson df), ("bd", toJson bd)]
  rows := rows.qsort (fun a b => a.compress < b.compress)
  IO.FS.withFile out .write fun h => rows.forM fun r => h.putStrLn r.compress
  IO.eprintln s!"wrote {rows.size} rows to {out}"
  return 0
