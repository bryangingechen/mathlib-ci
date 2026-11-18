import Lean
open Lean

/-!
`lean --run oleanDiff.lean BASE.olean HEAD.olean TMPDIR`

What differs between two public `.olean`s of one module: the header, the constants (by name,
kind, universe names, type and value, a theorem's proof included, compared structurally), the
extra constant names, and each environment extension's entries. An extension's entries are
compared by count and then by saving them alone with `saveModuleData` and comparing the bytes.
Used for #46072 (`README.md`, *The public `.olean`s*); the toolchain's own `lean` runs it, with
no Mathlib import.
-/

def kind : ConstantInfo → String
  | .axiomInfo _ => "axiom" | .defnInfo _ => "def" | .thmInfo _ => "theorem"
  | .opaqueInfo _ => "opaque" | .quotInfo _ => "quot" | .inductInfo _ => "inductive"
  | .ctorInfo _ => "ctor" | .recInfo _ => "rec"

def short (e : Expr) : String :=
  let s := toString e
  if s.length > 400 then (s.take 400).toString ++ " …" else s

def main (args : List String) : IO Unit := do
  let [b, h, tmp] := args | throw <| IO.userError "usage: BASE HEAD TMPDIR"
  let (db, _) ← readModuleData b
  let (dh, _) ← readModuleData h
  IO.println s!"isModule {db.isModule} {dh.isModule}; imports equal: {db.imports == dh.imports}"
  let mb : Std.HashMap Name ConstantInfo := db.constants.foldl (fun m c => m.insert c.name c) {}
  let mh : Std.HashMap Name ConstantInfo := dh.constants.foldl (fun m c => m.insert c.name c) {}
  IO.println s!"constants: {db.constants.size} base, {dh.constants.size} head"
  IO.println s!"constNames in the same order: {db.constNames == dh.constNames}"
  for c in db.constants do
    unless mh.contains c.name do
      IO.println s!"  only base: {kind c} {c.name} : {short c.type}"
  for c in dh.constants do
    unless mb.contains c.name do
      IO.println s!"  only head: {kind c} {c.name} : {short c.type}"
  for c in db.constants do
    if let some c' := mh[c.name]? then
      let mut what := #[]
      if kind c != kind c' then what := what.push s!"kind {kind c} → {kind c'}"
      if c.levelParams != c'.levelParams then
        what := what.push s!"universes {c.levelParams} → {c'.levelParams}"
      if c.type != c'.type then what := what.push "type"
      let (v, v') := (c.value? (allowOpaque := true), c'.value? (allowOpaque := true))
      if v.isSome != v'.isSome then what := what.push "value present/absent"
      else if v != v' then what := what.push "value"
      unless what.isEmpty do
        IO.println s!"  changed: {kind c} {c.name}: {", ".intercalate what.toList}"
        if c.type != c'.type then
          IO.println s!"    base type: {short c.type}"
          IO.println s!"    head type: {short c'.type}"
  IO.println s!"extraConstNames equal: {db.extraConstNames == dh.extraConstNames}"
  let eb : Std.HashMap Name (Array EnvExtensionEntry) := db.entries.foldl (fun m (n, es) => m.insert n es) {}
  let eh : Std.HashMap Name (Array EnvExtensionEntry) := dh.entries.foldl (fun m (n, es) => m.insert n es) {}
  IO.println s!"extensions: {db.entries.size} base, {dh.entries.size} head; same order: {db.entries.map (·.1) == dh.entries.map (·.1)}"
  let mut nDiff := 0
  for (n, es) in db.entries do
    let some es' := eh[n]? | IO.println s!"  extension only in base: {n}"; continue
    let fb : System.FilePath := tmp ++ "/b.bin"
    let fh : System.FilePath := tmp ++ "/h.bin"
    let one (es : Array EnvExtensionEntry) : ModuleData :=
      { db with constNames := #[], constants := #[], extraConstNames := #[], entries := #[(n, es)] }
    saveModuleData fb `X (one es)
    saveModuleData fh `X (one es')
    let same := (← IO.FS.readBinFile fb) == (← IO.FS.readBinFile fh)
    unless same do
      nDiff := nDiff + 1
      IO.println s!"  extension differs: {n}: {es.size} → {es'.size} entries"
  for (n, _) in dh.entries do
    unless eb.contains n do IO.println s!"  extension only in head: {n}"
  IO.println s!"extensions differing: {nDiff}"
