import Batteries.Linter.Basic

/-!
# PROBE: binders that share a name, in a whole environment (`FINDINGS.md`, *Binders that share a name*)

```
lake env lean --run path/to/dupbinders/scan.lean ROOT[,ROOT…] > rows.tsv   # from a built checkout
```

Imports the roots and, for each constant of each module in their closure, lists the names that
two or more binders of its type's leading `∀` telescope share. Names with macro scopes (`inst✝`)
are left out: no named argument can address them. One row per constant that has any:

`auto` (Batteries' `Environment.isAutoDecl`) or `hand`; for `hand`, `gen`, `written` or
`norange` by declaration range, as the prototype's `generatedByRange?` decides it, and the
selection range's line; the kind; the name; the module; and each shared name with its positions.
-/

open Lean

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

def dupsText (ds : Array (Name × Array Nat)) : String :=
  ", ".intercalate (ds.toList.map fun (m, ps) => s!"{m}@{ps.toList}")

def kindOf : ConstantInfo → String
  | .thmInfo _ => "theorem" | .defnInfo _ => "def" | .axiomInfo _ => "axiom"
  | .opaqueInfo _ => "opaque" | .inductInfo _ => "inductive" | .ctorInfo _ => "ctor"
  | .recInfo _ => "rec" | .quotInfo _ => "quot"

/-- `gen` where the declaration range is one syntax for both ranges, as an attribute registers
it; a constructor takes its type's range. -/
def provenance (env : Environment) (ci : ConstantInfo) : String × Nat :=
  let owner := match ci with
    | .ctorInfo c => c.induct
    | _ => ci.name
  match declRangeExt.find? env owner with
  | none => ("norange", 0)
  | some r =>
    let g := r.range.pos == r.selectionRange.pos && r.range.endPos == r.selectionRange.endPos
    (if g then "gen" else "written", r.selectionRange.pos.line)

unsafe def main (args : List String) : IO Unit := do
  initSearchPath (← findSysroot)
  let mods := (args.headD "Mathlib").splitOn "," |>.map (·.toName)
  let env ← importModules (mods.toArray.map ({ module := · })) {} (trustLevel := 1024)
    (loadExts := false)
  let mut nAll := 0; let mut nAuto := 0
  for md in env.header.moduleData, modName in env.header.moduleNames do
    for ci in md.constants do
      let ds := dups (leading ci.type)
      if ds.isEmpty then continue
      nAll := nAll + 1
      let auto := env.isAutoDecl ci.name
      if auto then nAuto := nAuto + 1
      let (prov, line) := if auto then ("-", 0) else provenance env ci
      IO.println s!"{if auto then "auto" else "hand"}\t{prov}\t{line}\t{kindOf ci}\t{ci.name}\t{modName}\t{dupsText ds}"
  IO.eprintln s!"{nAll} constants share a binder name; {nAuto} auto, {nAll - nAuto} not"
