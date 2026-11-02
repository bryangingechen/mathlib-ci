/-
Copyright (c) 2026 Bryan Gin-ge Chen. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
-/
import Lean
/-!
# PROTOTYPE: what does `loadExts := true` cost on a full environment?

`apiFingerprint.lean` cannot use `Lean.withImportModules` — it hard-codes
`loadExts := false`, under which every `NameMapExtension` reads as empty (see
DESIGN.md, *Two ways to import*). Production `dumpReasonableDecls.lean` *does* use it. So the
fingerprint dump pays an import cost the current CI step does not, and this measures
exactly that difference and nothing else.

```
lake env lean --run importProbe.lean [--exts] ROOT
```

Measured on `Mathlib` (10,658 modules, v4.34.0-rc2, M-series laptop, warm page cache):
39 s without, 95 s with; peak RSS 3.2 GB and 3.5 GB. Run each mode twice — a cold
page cache is worth more than the effect being measured.
-/

open Lean

unsafe def run (root : Name) (loadExts : Bool) : IO UInt32 := do
  initSearchPath (← findSysroot)
  enableInitializersExecution
  let t0 ← IO.monoMsNow
  let env ← importModules #[{ module := root }] {} (trustLevel := 1024) (loadExts := loadExts)
  let t1 ← IO.monoMsNow
  IO.println s!"root={root} loadExts={loadExts} import_ms={t1 - t0} modules={env.header.moduleNames.size}"
  return 0

def main (args : List String) : IO UInt32 := do
  let exts := args.contains "--exts"
  match args.filter (!·.startsWith "-") with
  | [r] => unsafe run r.toName exts
  | _   => do IO.eprintln "usage: importProbe.lean [--exts] ROOT"; return 1
