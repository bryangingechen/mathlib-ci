import Mathlib.Tactic.Translate.Expr

/-!
# PROBE: a base entry read with a changed head type (`FINDINGS.md`, *Phase 3*, P5, the guard)

```
lake env lean --run translationGuard.lean BASE_DIR MODULES
```

Run at a head where `TranslationInfo` has a field its base lacked: #44270 added `unfold : Bool`.
For each module in MODULES, reads `to_additive`'s and `to_dual`'s translation entries from the
base's public `.olean` under BASE_DIR and from the head's, and decodes both with the head's
`TranslationInfo`, as the dump would without the guard. Counts, over the base's entries:
whether the head has an entry for the same name, whether `translation` reads the same, and what
`unfold` reads as, a field the base's objects do not have.
-/

open Lean Mathlib.Tactic.Translate

unsafe def main (args : List String) : IO Unit := do
  let [baseDir, modsFile] := args | throw <| IO.userError "usage: BASE_DIR MODULES"
  initSearchPath (← findSysroot)
  let mods := (← IO.FS.lines modsFile).filter (!·.isEmpty) |>.map String.toName
  let exts := [`Mathlib.Tactic.ToAdditive.translations, `Mathlib.Tactic.ToDual.translations]
  let mut c : Std.HashMap String Nat := {}
  let bump (c : Std.HashMap String Nat) (k : String) := c.insert k (c.getD k 0 + 1)
  for mod in mods do
    let bf := modToFilePath baseDir mod "olean"
    unless ← bf.pathExists do continue
    let (bd, _) ← readModuleData bf
    let (hd, _) ← readModuleData (← findOLean mod)
    for ext in exts do
      let get (d : ModuleData) := (d.entries.find? (·.1 == ext)).map (·.2) |>.getD #[]
      let hm : NameMap TranslationInfo := (get hd).foldl (init := {}) fun m e =>
        let (n, i) : Name × TranslationInfo := unsafeCast e
        m.insert n i
      for e in get bd do
        let (n, i) : Name × TranslationInfo := unsafeCast e
        c := bump c s!"{ext}: base entries"
        match hm.find? n with
        | none => c := bump c s!"{ext}: no head entry for the name"
        | some j =>
          let same := if i.translation == j.translation then "as" else "unlike"
          c := bump c s!"{ext}: translation {same} the head's"
          c := bump c s!"{ext}: unfold read as {i.unfold}, the head's {j.unfold}"
  for (k, n) in c.toArray.qsort (·.1 < ·.1) do
    IO.println s!"{k}: {n}"
