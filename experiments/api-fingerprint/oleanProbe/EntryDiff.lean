import Lean

/-!
# PROBE: which extensions' entries differ, as bytes (`FINDINGS.md`, *Phase 3*, P5)

```
lake env path/to/oleanProbe/.lake/build/bin/entrydiff --base-dir DIR --modules FILE --out FILE \
  [--ext NAME]… [--tmp DIR]
```

For each module listed in `FILE`, reads the base's three olean files from `DIR` and the head's
from the search path, each side with `readModuleDataParts`, and compares the entries each
extension exported at each level (`exported`, `server`, `private`) without decoding them: by
count, then by saving each side's entries alone with `saveModuleData` and comparing the bytes, as
`data/case-studies/46072/oleanDiff.lean` does. With `--ext`, only the extensions named. This is
the guard's fallback: an extension whose entry type changed in the PR cannot be decoded with the
head's type, but its entries can still be compared. A JSONL row is written for each extension
that differs in a module: `{"m", "ext", "lvl", "b", "h"}`, with the two sides' entry counts.
Nothing is imported, so no environment is needed.
-/

open Lean

structure Args where
  baseDir : System.FilePath := ""
  modules : System.FilePath := ""
  out : System.FilePath := ""
  exts : Array Name := #[]
  tmp : System.FilePath := "."

partial def parse : List String → Args → Option Args
  | [], a => if a.baseDir.toString.isEmpty || a.modules.toString.isEmpty || a.out.toString.isEmpty
      then none else some a
  | "--base-dir" :: d :: r, a => parse r { a with baseDir := d }
  | "--modules" :: f :: r, a => parse r { a with modules := f }
  | "--out" :: f :: r, a => parse r { a with out := f }
  | "--ext" :: n :: r, a => parse r { a with exts := a.exts.push n.toName }
  | "--tmp" :: d :: r, a => parse r { a with tmp := d }
  | _, _ => none

/-- A module's olean files that exist, in the order `readModuleDataParts` needs. -/
def partFiles (olean : System.FilePath) : IO (Array System.FilePath) := do
  let mut out := #[]
  let (s, p) := (OLeanLevel.server.adjustFileName olean, OLeanLevel.private.adjustFileName olean)
  for f in [olean, s, p] do
    unless ← f.pathExists do break
    out := out.push f
  return out

def readParts (olean : System.FilePath) : IO (Array ModuleData) := do
  let fs ← partFiles olean
  if fs.isEmpty then return #[]
  return (← readModuleDataParts fs).map (·.1)

def levelName : Nat → String
  | 0 => "exported" | 1 => "server" | _ => "private"

/-- The bytes of `es` saved alone, as the entries of an otherwise empty module. -/
def bytesOf (tmp : System.FilePath) (tmpl : ModuleData) (n : Name) (es : Array EnvExtensionEntry) :
    IO ByteArray := do
  let f := tmp / "entrydiff.bin"
  saveModuleData f `X { tmpl with constNames := #[], constants := #[], extraConstNames := #[],
                                  entries := #[(n, es)] }
  IO.FS.readBinFile f

unsafe def main (argv : List String) : IO UInt32 := do
  let some a := parse argv ({} : Args)
    | IO.eprintln "usage: entrydiff --base-dir DIR --modules FILE --out FILE [--ext NAME]… \
        [--tmp DIR]"
      return 2
  initSearchPath (← findSysroot)
  IO.FS.createDirAll a.tmp
  let mods := (← IO.FS.lines a.modules).filter (!·.isEmpty) |>.map String.toName
  let h ← IO.FS.Handle.mk a.out .write
  let t0 ← IO.monoMsNow
  let mut perExt : Std.HashMap (Name × Nat) Nat := {}
  let mut saves := 0
  for mod in mods do
    let bparts ← readParts (modToFilePath a.baseDir mod "olean")
    let hparts ← readParts (← findOLean mod)
    for lvl in [0:3] do
      let some bd := bparts[lvl]? | continue
      let some hd := hparts[lvl]? | continue
      let byName (d : ModuleData) : Std.HashMap Name (Array EnvExtensionEntry) :=
        d.entries.foldl (fun m (n, es) => m.insert n es) {}
      let (hmap, bmap) := (byName hd, byName bd)
      let names := (bd.entries.map (·.1) ++ hd.entries.map (·.1)).foldl
        (fun (s : NameSet) n => s.insert n) {}
      for n in names do
        unless a.exts.isEmpty || a.exts.contains n do continue
        let (be, he) := (bmap.getD n #[], hmap.getD n #[])
        let differs ← if be.size != he.size then pure true else do
          saves := saves + 2
          pure ((← bytesOf a.tmp bd n be) != (← bytesOf a.tmp bd n he))
        if differs then
          h.putStrLn <| (Json.mkObj [("m", toJson mod), ("ext", toJson n),
            ("lvl", toJson (levelName lvl)), ("b", toJson be.size), ("h", toJson he.size)]).compress
          perExt := perExt.insert (n, lvl) (perExt.getD (n, lvl) 0 + 1)
  IO.println s!"{mods.size} modules, {saves} entry arrays saved, {(← IO.monoMsNow) - t0} ms"
  let rows := perExt.toArray.qsort fun x y => x.1.1.toString < y.1.1.toString ||
    (x.1.1 == y.1.1 && x.1.2 < y.1.2)
  for ((n, lvl), k) in rows do
    IO.println s!"  {n} ({levelName lvl}): {k} modules"
  return 0
