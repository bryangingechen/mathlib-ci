/-
Copyright (c) 2026 Bryan Gin-ge Chen. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
-/
import Lean
open Lean

/-!
# The #45667 case study's `_unsafe_rec` probe

Whether a recursive `partial def`'s code is where the dumper looks. Lean adds such a definition
as an `opaque` whose value does not depend on the code, and puts the code in an internal
`foo._unsafe_rec`, named by `Compiler.mkUnsafeRecName`. For each opaque in the given modules
that is neither internal nor private, one line: its name, its module, whether it is `meta`,
and, when it has an `_unsafe_rec`, that definition's safety and `Expr.hash` of its value. The
last column is the opaque's own value hash, 0 since `value?` hides an opaque's value. A last
line counts the opaques, those with an `_unsafe_rec`, and the constants with some other
`@[implemented_by]`. It imports as `apiFingerprint.lean` does.

Run from a mathlib checkout built at each side, as `runPR.sh` dumps:

  lake env lean --run unsafeRecProbe.lean MOD…          -- exactly these modules
  lake env lean --run unsafeRecProbe.lean --all ROOT…   -- every module under them; count only

For #45667 it ran on the 12 modules the PR touches: 20 opaques on each side, 18 with an
`_unsafe_rec`, and between base and head exactly the PR's 5 moved. With `--all Mathlib` at
`5f78f9ce46f`: 340 opaques, 164 with one (159 `meta`), 219 other `@[implemented_by]`.
-/

def underRoot (all : Bool) (roots : Array Name) (m : Name) : Bool :=
  roots.any fun r => m == r || (all && r.isPrefixOf m)

def safetyStr : DefinitionSafety → String
  | .safe => "safe" | .unsafe => "unsafe" | .partial => "partial"

unsafe def main (args : List String) : IO Unit := do
  let all := args.contains "--all"
  let roots := (args.filter (· != "--all")).toArray.map String.toName
  initSearchPath (← findSysroot)
  enableInitializersExecution
  let env ← importModules (roots.map ({ module := · })) {} (trustLevel := 1024) (loadExts := true)
  let mut opaques := 0
  let mut withRec := 0
  let mut metaWithRec := 0
  let mut implBy := 0
  let mut lines := #[]
  for (n, ci) in env.constants.toList do
    let some idx := env.getModuleIdxFor? n | continue
    let some m := env.allImportedModuleNames[idx.toNat]? | continue
    unless underRoot all roots m do continue
    if let some tgt := Compiler.getImplementedBy? env n then
      unless tgt == Compiler.mkUnsafeRecName n do implBy := implBy + 1
    let .opaqueInfo _ := ci | continue
    if n.isInternalDetail || isPrivateName n then continue
    opaques := opaques + 1
    let r := Compiler.mkUnsafeRecName n
    match env.find? r with
    | some (.defnInfo d) =>
      withRec := withRec + 1
      let mt := isMarkedMeta env n
      if mt then metaWithRec := metaWithRec + 1
      lines := lines.push s!"{n}\t{m}\tmeta={mt}\t{safetyStr d.safety}\t{d.value.hash}\t{(ci.value?.map (·.hash)).getD 0}"
    | some _ => lines := lines.push s!"{n}\t{m}\t_unsafe_rec is not a definition"
    | none => lines := lines.push s!"{n}\t{m}\tno _unsafe_rec"
  unless all do
    for l in lines.qsort (· < ·) do IO.println l
  IO.println s!"# opaques {opaques}; with _unsafe_rec {withRec} ({metaWithRec} meta); other implemented_by {implBy}"
