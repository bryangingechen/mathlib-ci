import Lean

/-!
# PROBE: binders that share a name, in a directory of `.olean`s (`FINDINGS.md`, *Binders that share a name*)

```
lake env lean --run path/to/dupbinders/files.lean DIR > rows.tsv
```

Reads every public `.olean` under `DIR` with `readModuleData`, without importing, so that a base
view, which holds only the modules that differ, can be read as it is. Rows: the name, the file,
and each name that two or more binders of its leading `∀` telescope share, with its positions,
as `scan.lean` writes them. Reading a module's `.olean.private` as well crashes (exit 139) at
v4.37.0-rc2, so only the public file is read: what callers outside the module can name.
-/

open Lean

partial def leading (e : Expr) (acc : Array Name := #[]) : Array Name :=
  match e with
  | .forallE n _ b _ => leading b (acc.push n)
  | .mdata _ b => leading b acc
  | _ => acc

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

partial def walk (dir : System.FilePath) : IO (Array System.FilePath) := do
  let mut out := #[]
  for e in ← dir.readDir do
    if ← e.path.isDir then out := out ++ (← walk e.path)
    else if e.path.toString.endsWith ".olean" then out := out.push e.path
  return out

unsafe def main (args : List String) : IO Unit := do
  let root : System.FilePath := args.head!
  let ps ← walk root
  for p in ps do
    let (md, _) ← readModuleData p
    let rel := (p.toString.drop (root.toString.length + 1)).toString
    for ci in md.constants do
      let ds := dups (leading ci.type)
      if ds.isEmpty then continue
      let dstr := ", ".intercalate (ds.toList.map fun (m, ps) => s!"{m}@{ps.toList}")
      IO.println s!"{ci.name}\t{rel}\t{dstr}"
  IO.eprintln s!"{ps.size} files"
