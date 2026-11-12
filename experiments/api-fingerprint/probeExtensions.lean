/-
Copyright (c) 2026 Bryan Gin-ge Chen. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
-/
import Lean
import Mathlib.Tactic.ToDual
import Mathlib.Tactic.ToAdditive

/-!
# PROTOTYPE: two things to know before writing an attribute-aware environment dump

Run this against a built Mathlib to reproduce both findings:

```
lake env lean --run probeExtensions.lean
```

## 1. `withImportModules` gives you empty extension states, silently

`Lean.withImportModules` hard-codes `loadExts := false` — it frees the compacted regions
when the action returns, and extension states would dangle into freed memory. Under that
setting the simp set, the instance table, and *every* `NameMapExtension` (including
`to_additive`'s and `to_dual`'s translation maps) read as **empty**, with no error.

Confusingly, the accessors that consult module data directly do keep working —
declaration ranges, `deprecated`, most of reducibility — so a half-broken dump looks
plausible.

So anything attribute-aware either calls `importModules` with `loadExts := true` and forgoes
`freeRegions` (+55 s and +350 MB on `Mathlib`, measured by `importProbe.lean`), or builds the
states it needs from the per-module entries, which are stored either way. The second is
`apiFingerprint.lean --entries`; see DESIGN.md, *Two ways to import*.

## 2. Provenance is recoverable from declaration ranges, by coincidence

`Mathlib/Tactic/Translate/Core.lean` registers a generated declaration with
`addDeclarationRangesFromSyntax tgt (← getRef)`, i.e. from the *attribute's* own
syntax. So a generated declaration's `range` and `selectionRange` coincide, whereas a
hand-written one's `selectionRange` (its `declId`) sits strictly inside its `range`, which
starts at the docstring or attributes.

This works, except that a structure's constructor and fields, and what `infixl` or `macro`
define, also get one syntax for both (`generatedHeuristic` in `apiFingerprint.lean` gives
the first their structure's). The translation map cannot supply the direction either,
because `to_dual` stores both ways, but the order of its entries can (`translationSources`).
The clean fix is a first-class `generatedBy` extension in the translation framework.
-/

open Lean Meta Mathlib.Tactic

/-- Module whose environment is probed. Anything using both `to_dual` and `simp` will do. -/
def probeModule : Name := `Mathlib.Order.Bounds.Basic

/-- A `@[simp]` lemma and an instance visible from `probeModule`. -/
def simpLemma : Name := `bddAbove_Icc
def someInstance : Name := `Set.instMembership

/-- Declaration pairs to show ranges for: `(hand-written, generated-from-it)`. -/
def rangePairs : List (Name × Name) :=
  [(`bddBelow_iff_subset_Ici, `bddAbove_iff_subset_Iic), (`IsLeast.isGLB, `IsGreatest.isLUB)]

def extensionReport : CoreM Unit := do
  let env ← getEnv
  let thms ← Meta.simpExtension.getTheorems
  IO.println s!"  simp lemmaNames        = {thms.lemmaNames.toList.length}"
  IO.println s!"  isLemma {simpLemma}{"".pushn ' ' (14 - simpLemma.toString.length)}= \
    {thms.isLemma (.decl simpLemma)}"
  IO.println s!"  instance priority      = {← Meta.getInstancePriority? someInstance}"
  IO.println s!"  to_dual translations   = {(ToDual.data.translations.getState env).get.size}"
  IO.println s!"  to_additive transl.    = {(ToAdditive.data.translations.getState env).get.size}"
  -- these keep working either way, because they read module data directly
  IO.println s!"  (declaration range present = {(declRangeExt.find? env simpLemma).isSome})"

def rangeReport : CoreM Unit := do
  let env ← getEnv
  for (handwritten, generated) in rangePairs do
    for (label, n) in [("hand-written", handwritten), ("generated   ", generated)] do
      match declRangeExt.find? env n with
      | none => IO.println s!"  {label}  {n}: (no range)"
      | some r =>
        let collapsed := r.range.pos == r.selectionRange.pos && r.range.endPos == r.selectionRange.endPos
        IO.println s!"  {label}  {n}"
        IO.println s!"      range {r.range.pos.line}:{r.range.pos.column}-\
          {r.range.endPos.line}:{r.range.endPos.column}  \
          sel {r.selectionRange.pos.line}:{r.selectionRange.pos.column}  \
          => generated? {collapsed}"
    IO.println ""

unsafe def go : IO Unit := do
  initSearchPath (← findSysroot)
  enableInitializersExecution
  let ctx : Core.Context := { fileName := "<probeExtensions>", fileMap := default }

  IO.println s!"probing {probeModule}\n"
  IO.println "== 1a. withImportModules (loadExts := false, the default) =="
  withImportModules #[{ module := probeModule }] {} (trustLevel := 1024) fun env => do
    discard <| extensionReport.toIO ctx { env }

  IO.println "\n== 1b. importModules (loadExts := true) =="
  -- `withImportModules` above consumed the flag, so re-arm it
  enableInitializersExecution
  let env ← importModules #[{ module := probeModule }] {} (trustLevel := 1024) (loadExts := true)
  discard <| extensionReport.toIO ctx { env }

  IO.println "\n== 2. declaration ranges: hand-written vs attribute-generated =="
  discard <| rangeReport.toIO ctx { env }

def main : IO Unit := unsafe go
