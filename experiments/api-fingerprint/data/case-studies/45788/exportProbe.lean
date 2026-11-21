import Lean
open Lean

/-- Every `export` alias that a `Mathlib` module among the imports adds, read from
`aliasExtension`'s per-module entries, which the dumper does not read. One TSV row per alias:
the module, the alias, its target, whether the target is a constant, and whether the target is
deprecated. Args: the modules to import. #45788's case study, `README.md`, *The field, and the
`export` no dump sees*. -/
def main (args : List String) : IO Unit := do
  initSearchPath (← findSysroot)
  let mods := args.toArray.map fun s => { module := s.toName : Import }
  let env ← importModules mods {}
  let mut n := 0
  for i in [:env.header.moduleNames.size] do
    let m := env.header.moduleNames[i]!
    for (a, t) in aliasExtension.getModuleEntries env i do
      if (`Mathlib).isPrefixOf m then
        IO.println s!"{m}\t{a}\t{t}\t{(env.find? t).isSome}\t{Linter.isDeprecated env t}"
        n := n + 1
  IO.eprintln s!"{n} aliases from Mathlib modules"
