import Lean

/-!
# What differs between two builds of a module, part by part

    lean --run partsDiff.lean BASE_LIB HEAD_LIB MODULE...

BASE_LIB and HEAD_LIB are two build directories' `lib/lean`, such as the base view that
`apidiff run --base-commit` unpacks (`WORK/base/.lake/build/lib/lean`) and the head's
`.lake/build/lib/lean`. For each module it reads the three files of each side together
(`.olean`, `.olean.server`, `.olean.private`; a later part refers to objects of the earlier ones,
so a part cannot be read alone) and prints, for each part:

* each constant whose type, value or universe names differ, compared strictly (`Expr.equal`,
  binder names and binder infos included), and those on one side only;
* each extension whose entries differ, found by saving that extension's entries alone on each
  side and comparing the bytes. So entries that differ only in objects shared between parts
  count as differing in each part that reads them;
* for the compiler's code (`Lean.Compiler.LCNF.monoExt`), each declaration whose entry differs:
  whether it pretty-prints the same, and whether its local variables' ids differ only in the
  prefix of Lean's name generator, `_uniq.N`, which counts the fresh names made before it;
* for module docstrings, whether the texts are the same and the lines they moved to;
* for the extra module uses, whether they are the same set, and in the same order.

Written for #47077 (`data/case-studies/47077/`), on v4.37.0-rc2, with nothing but Lean.
-/

open Lean Compiler.LCNF

/-- The ids of a declaration's parameters and top-level `let`s, `fun`s and `jp`s. -/
partial def codeIds : Code .pure → List Name
  | .let d k => d.fvarId.name :: codeIds k
  | .fun d k _ => d.fvarId.name :: codeIds k
  | .jp d k => d.fvarId.name :: codeIds k
  | .return x => [x.name]
  | _ => []

def declIds (d : Decl .pure) : List Name :=
  d.params.toList.map (·.fvarId.name) ++ match d.value with | .code c => codeIds c | _ => []

def kindOf : ConstantInfo → String
  | .axiomInfo _ => "axiom" | .defnInfo _ => "def" | .thmInfo _ => "theorem"
  | .opaqueInfo _ => "opaque" | .quotInfo _ => "quot" | .inductInfo _ => "inductive"
  | .ctorInfo _ => "constructor" | .recInfo _ => "recursor"

def grade (a b : Expr) : String :=
  if a.equal b then "same" else if a == b then "alpha-equivalent" else "differs"

/-- The entries of the extension whose name ends with `suffix`. -/
def entriesOf (d : ModuleData) (suffix : String) : Array EnvExtensionEntry :=
  (d.entries.find? (·.1.toString.endsWith suffix)).map (·.2) |>.getD #[]

/-- The bytes of a module that holds only `entries`, as extension `ext`. -/
def bytesOf (tmp : System.FilePath) (d : ModuleData) (ext : Name)
    (entries : Array EnvExtensionEntry) : IO ByteArray := do
  let m : ModuleData :=
    { d with constNames := #[], constants := #[], extraConstNames := #[], entries := #[(ext, entries)] }
  saveModuleData tmp `PartsDiff m
  IO.FS.readBinFile tmp

def pp (env : Environment) (d : Decl .pure) : IO String := do
  let f ← EIO.toIO (fun _ => IO.userError "ppDecl' failed")
    ((ppDecl' d .mono).run' { fileName := "", fileMap := default } { env })
  return toString f

unsafe def compareModule (env : Environment) (tmp : System.FilePath) (baseLib headLib : System.FilePath)
    (mod : Name) : IO Unit := do
  let files (lib : System.FilePath) : Array System.FilePath :=
    let f := modToFilePath lib mod "olean"
    #[f, f.toString ++ ".server", f.toString ++ ".private"]
  let ra ← readModuleDataParts (files baseLib)
  let rb ← readModuleDataParts (files headLib)
  IO.println s!"{mod}"
  for ((da, _), (db, _), part) in ra.zip (rb.zip #[".olean", ".olean.server", ".olean.private"]) do
    let mut lines : Array String := #[]
    -- constants
    let hb : Std.HashMap Name ConstantInfo := db.constants.foldl (fun m c => m.insert c.name c) {}
    let names := da.constants.foldl (fun s c => s.insert c.name) (∅ : NameSet)
    for c in da.constants do
      match hb[c.name]? with
      | none => lines := lines.push s!"only at the base: {c.name} ({kindOf c})"
      | some d =>
        let t := grade c.type d.type
        let v := match c.value? (allowOpaque := true), d.value? (allowOpaque := true) with
          | some x, some y => grade x y | none, none => "same" | _, _ => "on one side only"
        if t != "same" || v != "same" || c.levelParams != d.levelParams then
          lines := lines.push s!"{c.name} ({kindOf c}): type {t}, value {v}\
            {if c.levelParams != d.levelParams then ", universe names differ" else ""}"
    for c in db.constants do
      unless names.contains c.name do lines := lines.push s!"only at the head: {c.name} ({kindOf c})"
    if da.extraConstNames != db.extraConstNames then lines := lines.push "extra constant names differ"
    -- extensions
    let eb : Std.HashMap Name (Array EnvExtensionEntry) := db.entries.foldl (fun m (n, es) => m.insert n es) {}
    for (ext, es) in da.entries do
      let es' := eb.getD ext #[]
      if (← bytesOf tmp da ext es) == (← bytesOf tmp da ext es') then continue
      lines := lines.push s!"extension {ext}: {es.size} and {es'.size} entries, which differ"
      let s := ext.toString
      if s.endsWith ".monoExt" then
        let mut same := 0
        let mut ids := 0
        let mut other : Array String := #[]
        for (x, y) in es.zip es' do
          if (← bytesOf tmp da ext #[x]) == (← bytesOf tmp da ext #[y]) then continue
          let (dx, dy) : Decl .pure × Decl .pure := (unsafeCast x, unsafeCast y)
          let sfx (l : List Name) := l.map fun | .num _ i => toString i | n => toString n
          if dx.name == dy.name && (← pp env dx) == (← pp env dy) then
            same := same + 1
            if sfx (declIds dx) == sfx (declIds dy) then ids := ids + 1
          else other := other.push s!"{dx.name} / {dy.name}"
        lines := lines.push s!"  {same + other.size} declarations' code differs: {same} print the same, \
          {ids} of them with ids that differ only in the name generator's prefix\
          {if other.isEmpty then "" else s!"; print otherwise: {other.toList}"}"
      else if s.endsWith ".moduleDocExt" then
        let (xa, xb) : Array ModuleDoc × Array ModuleDoc := (es.map unsafeCast, es'.map unsafeCast)
        let moved := (xa.zip xb).toList.filterMap fun (x, y) =>
          let (l, l') := (x.declarationRange.pos.line, y.declarationRange.pos.line)
          if l == l' then none else some s!"{l}→{l'}"
        lines := lines.push s!"  texts {if xa.map (·.doc) == xb.map (·.doc) then "the same" else "differ"}; \
          lines moved: {moved}"
      else if s == "Lean.declRangeExt" then
        let (xa, xb) : Array (Name × DeclarationRanges) × Array (Name × DeclarationRanges) :=
          (es.map unsafeCast, es'.map unsafeCast)
        let cols (r : DeclarationRange) := (r.pos.column, r.charUtf16, r.endPos.column, r.endCharUtf16,
          r.endPos.line - r.pos.line)
        let byLines (x y : DeclarationRanges) :=
          cols x.range == cols y.range && cols x.selectionRange == cols y.selectionRange
        let key (r : DeclarationRange) := (r.pos.line, cols r)
        let same (x y : DeclarationRanges) :=
          key x.range == key y.range && key x.selectionRange == key y.selectionRange
        let pairs := xa.zip xb
        let moved := pairs.filter fun ((n, x), (m, y)) => n == m && !same x y && byLines x y
        let other := pairs.filter fun ((n, x), (m, y)) => n != m || (!same x y && !byLines x y)
        lines := lines.push s!"  {moved.size} declarations' ranges moved by whole lines\
          {if other.isEmpty then "" else s!"; otherwise: {other.toList.map (·.1.1)}"}"
      else if s.endsWith ".extraModUses" then
        let fmt (e : EnvExtensionEntry) : String :=
          let u : ExtraModUse := unsafeCast e
          s!"{u.module} {u.isExported} {u.isMeta}"
        let (ua, ub) := (es.toList.map fmt, es'.toList.map fmt)
        lines := lines.push s!"  {if ua.mergeSort == ub.mergeSort then "the same set" else "different sets"}, \
          {if ua == ub then "in the same order" else "in another order"}"
    if lines.isEmpty then
      IO.println s!"  {part}: the same"
    else
      IO.println s!"  {part}:"
      for l in lines do IO.println s!"    {l}"

unsafe def main (args : List String) : IO UInt32 := do
  let baseLib :: headLib :: mods := args
    | IO.eprintln "usage: lean --run partsDiff.lean BASE_LIB HEAD_LIB MODULE..."; return 2
  initSearchPath (← findSysroot)
  let env ← importModules #[{ module := `Init }] {}
  IO.FS.withTempDir fun dir => do
    for m in mods do
      compareModule env (dir / "x.olean") baseLib headLib m.toName
  return 0
