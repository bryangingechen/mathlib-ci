import Lean

/-!
# PROBE: the head's environment and the base view's, in one process (`FINDINGS.md`, *Phase 3*, P5)

```
lake env lean --run twoEnvs.lean MODE ARTS.json
```

MODE is `head`, `view` or `both`: import `Mathlib` from the head's build, from the base view
(`baseview.sh`'s ARTS.json), or the one then the other, each with `loadExts := false` at the
exported level, as the checker imports. Prints each import's time, and for `both`, how many of
the base view's modules' constants differ between the two environments, by name or by type,
to show that each environment is its own. Run it under `/usr/bin/time -l` for the peak RSS.
-/

open Lean

def readArts (f : System.FilePath) : IO (NameMap ImportArtifacts) := do
  let ps ← IO.ofExcept <| (Json.parse (← IO.FS.readFile f)).bind
    (fromJson? · : Json → Except String (Array (String × ImportArtifacts)))
  return ps.foldl (fun m (k, a) => m.insert k.toName a) {}

def imp (label : String) (arts : NameMap ImportArtifacts) : IO Environment := do
  let t0 ← IO.monoMsNow
  let env ← importModules #[{ module := `Mathlib }] {} (trustLevel := 1024) (leakEnv := true)
    (loadExts := false) (level := .exported) (arts := arts)
  let consts := env.header.moduleData.foldl (· + ·.constNames.size) 0
  IO.println s!"{label}: {consts} constants, {env.header.moduleNames.size} modules, \
    {(← IO.monoMsNow) - t0} ms"
  return env

unsafe def main (args : List String) : IO Unit := do
  let [mode, artsFile] := args | throw <| IO.userError "usage: head|view|both ARTS.json"
  initSearchPath (← findSysroot)
  let arts ← readArts artsFile
  match mode with
  | "head" => discard <| imp "head" {}
  | "view" => discard <| imp "view" arts
  | "both" =>
    let h ← imp "head" {}
    let v ← imp "view" arts
    let t0 ← IO.monoMsNow
    let mut (seen, gone, typ) := (0, 0, 0)
    for (mod, _) in arts do
      let some i := v.getModuleIdx? mod | continue
      for n in v.header.moduleData[i.toNat]!.constNames do
        seen := seen + 1
        match h.find? n, v.find? n with
        | none, _ => gone := gone + 1
        | some a, some b => if a.type != b.type then typ := typ + 1
        | _, _ => pure ()
    IO.println s!"the view's {arts.size} modules: {seen} constants, {gone} not in the head, \
      {typ} with another type ({(← IO.monoMsNow) - t0} ms)"
  | _ => throw <| IO.userError s!"unknown mode {mode}"
