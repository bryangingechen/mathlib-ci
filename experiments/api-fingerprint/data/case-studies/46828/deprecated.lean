import Lean
open Lean

/-- Every deprecated constant of `Mathlib`'s environment, with its module, target and date:
`lake env lean --run deprecated.lean OUT`. -/
def main (args : List String) : IO Unit := do
  initSearchPath (← findSysroot)
  let env ← importModules #[{ module := `Mathlib }] {} (trustLevel := 1024)
  let h ← IO.FS.Handle.mk args[0]! .write
  let deps := env.constants.fold (init := #[]) fun acc c _ =>
    match Linter.deprecatedAttr.getParam? env c with
    | some e => acc.push (c, e)
    | none => acc
  for (c, e) in deps do
    let mod := ((env.getModuleIdxFor? c).map (env.header.moduleNames[·]!)).getD Name.anonymous
    h.putStrLn s!"{c}\t{mod}\t{e.newName?.getD Name.anonymous}\t{e.since?.getD ""}"
  let n := deps.size
  IO.eprintln s!"{n} deprecated constants"
