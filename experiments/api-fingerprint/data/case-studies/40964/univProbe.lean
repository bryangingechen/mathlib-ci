/-
Copyright (c) 2026 Bryan Gin-ge Chen. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
-/
import Lean

/-!
# The #40964 case study's universe probe

What the fingerprint leaves out about universes, for each declaration in the given modules:

* `lp`: its universe parameters, in declared order, which is what `foo.{a, b}` binds;
* `su`: its type printed with `pp.universes`;
* `ct`, `cv`: `apiFingerprint.lean`'s type and value hashes, with two changes. A constant's
  universe arguments are hashed in that constant's canonical order (first appearance in its
  type, then the rest as declared), not in its declared order; and every level is normalised
  first, so `(max u v) + 1` and `max (u + 1) (v + 1)` hash alike. The dumper's `t` already
  ignores a declaration's own declared order, but not the order of the constants it mentions.

Run from a mathlib checkout built at each side, as `runPR.sh` dumps:

  lake env lean --run univProbe.lean OUT MOD…
-/

open Lean Meta

def isReasonable (n : Name) (ci : ConstantInfo) : Bool :=
  !n.isInternalDetail && !isPrivateName n && !ci.isUnsafe

/-- First appearance in the type, then the rest as declared, as `apiFingerprint.lean` numbers. -/
def canonOrder (ci : ConstantInfo) : List Name :=
  let seen := (collectLevelParams {} ci.type).params.toList
  seen ++ ci.levelParams.filter (!seen.contains ·)

/-- `us`, given in `c`'s declared order, put in its canonical order. -/
def canonArgs (env : Environment) (c : Name) (us : List Level) : List Level :=
  match env.find? c with
  | none => us
  | some ci =>
    let decl := ci.levelParams
    if decl.length != us.length then us else (canonOrder ci).map fun q => us[decl.idxOf q]!

def hashBI : BinderInfo → UInt64
  | .default => 101 | .implicit => 103 | .strictImplicit => 107 | .instImplicit => 109

def maxArgs : Level → Array Level
  | .max a b => maxArgs a ++ maxArgs b
  | l => #[l]

partial def hashLvl (lp : List Name) : Level → UInt64
  | .zero => 13
  | .succ l => mixHash 17 (hashLvl lp l)
  | l@(.max _ _) => ((maxArgs l).map (hashLvl lp)).qsort (· < ·) |>.foldl mixHash 19
  | .imax a b => mixHash 23 (mixHash (hashLvl lp a) (hashLvl lp b))
  | .param n => mixHash 29 (hash ((lp.findIdx? (· == n)).getD 9999))
  | .mvar _ => 31

partial def hashE (env : Environment) (lp : List Name) : Expr → UInt64
  | .bvar i => mixHash 2 (hash i)
  | .fvar _ => 3
  | .mvar _ => 5
  | .sort l => mixHash 7 (hashLvl lp l.normalize)
  | .const n us => mixHash 11 (mixHash (hash n)
      ((canonArgs env n us).foldl (init := 0) fun h u => mixHash h (hashLvl lp u.normalize)))
  | .app f a => mixHash 13 (mixHash (hashE env lp f) (hashE env lp a))
  | .lam _ d b bi => mixHash 41 (mixHash (hashE env lp d) (mixHash (hashE env lp b) (hashBI bi)))
  | .forallE _ d b bi =>
    mixHash 43 (mixHash (hashE env lp d) (mixHash (hashE env lp b) (hashBI bi)))
  | .letE _ t v b _ =>
    mixHash 47 (mixHash (hashE env lp t) (mixHash (hashE env lp v) (hashE env lp b)))
  | .lit l => mixHash 53 (hash l)
  | .mdata _ e => hashE env lp e
  | .proj s i e => mixHash 59 (mixHash (hash s) (mixHash (hash i) (hashE env lp e)))

unsafe def main (args : List String) : IO UInt32 := do
  let out :: mods := args | IO.eprintln "usage: univProbe.lean OUT MOD…"; return 1
  let mods := mods.toArray.map String.toName
  initSearchPath (← findSysroot)
  enableInitializersExecution
  let env ← importModules (mods.map ({ module := · })) {} (trustLevel := 1024) (loadExts := true)
  let act : MetaM (Array Json) := do
    let mut rows := #[]
    for (c, ci) in env.constants.toList do
      unless isReasonable c ci do continue
      let some idx := env.getModuleIdxFor? c | continue
      let some m := env.allImportedModuleNames[idx.toNat]? | continue
      unless mods.contains m do continue
      let su ← withOptions (·.setBool `pp.universes true) (toString <$> ppExpr ci.type)
      let lp := canonOrder ci
      rows := rows.push <| Json.mkObj [
        ("n", toJson c.toString), ("lp", toJson (ci.levelParams.map toString)),
        ("su", toJson su), ("ct", toJson (toString (hashE env lp ci.type))),
        ("cv", toJson ((if ci.isTheorem then none else ci.value?).map
          fun v => toString (hashE env lp v)))]
    return rows
  let (rows, _) ← (act.run' {} {}).toIO { fileName := "<univProbe>", fileMap := default } { env }
  IO.FS.withFile out .write fun h => rows.forM fun r => h.putStrLn r.compress
  IO.eprintln s!"wrote {rows.size} rows to {out}"
  return 0
