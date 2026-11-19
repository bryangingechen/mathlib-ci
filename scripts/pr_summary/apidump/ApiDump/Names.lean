/-
Copyright (c) 2026 Damiano Testa. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
Authors: Damiano Testa, Bryan Gin-ge Chen
-/
import ApiDump.Core

/-!
# Names: what each declaration and module is, and where

Declaration rows:

| key | version | empty | meaning |
|-----|---------|-------|---------|
| `n` | 1 | — | declaration name (the key) |
| `k` | 1 | — | kind: `thm` / `def` / `ax` / `ind` / `ctor` / `rec` / `opaq` / `quot` |
| `m` | 1 | — | defining module |
| `rs` | 1 | `false` | a reserved name realised on demand (`foo.eq_1`, `foo.congr_simp`) |
| `l` | 1 | `null` | the line of the declaration's name in its source; for a declaration made by an attribute, the attribute's. Where it is, not what it is: never compared |

Module rows:

| key | version | empty | meaning |
|-----|---------|-------|---------|
| `mod` | 1 | — | module name (the key) |
| `src` | 1 | `null` | hash of the module's source file, found through `LEAN_SRC_PATH`. It differs between two sides exactly when the file is in the diff. Never compared |

`rs` is left out if no matcher is read, and `l` if no declaration has a range (*Extensions read
as empty*).
-/

open Lean

namespace ApiDump.Names

/-- The names used in the `k` field. -/
def declKind : ConstantInfo → String
  | .axiomInfo _ => "ax" | .defnInfo _ => "def" | .thmInfo _ => "thm"
  | .opaqueInfo _ => "opaq" | .quotInfo _ => "quot"
  | .inductInfo _ => "ind" | .ctorInfo _ => "ctor" | .recInfo _ => "rec"

/-- The hash of a module's source file, found through `LEAN_SRC_PATH`, or `none`. -/
def sourceHash? (sp : SearchPath) (mod : Name) : IO (Option UInt64) := do
  let some p ← sp.findModuleWithExt "lean" mod | return none
  return some (hash (← IO.FS.readBinFile p))

def feature : Feature where
  name := "names"
  fields := [("k", 1), ("m", 1), ("rs", 1), ("l", 1), ("src", 1)]
  fedBy := [("matchers", ["rs"]), ("declaration ranges", ["l"])]
  setup env := do
    -- `isReservedName` recognises a matcher's equations only once matchers are loaded.
    let (env, matchers) ← loadExt Meta.Match.Extension.extension env
    let ranged ← IO.mkRef 0
    let sp ← getSrcSearchPath
    return (env, {
      decl := fun d => do
        let env ← getEnv
        -- The name's line, not the docstring's, so that a link lands on `theorem foo`.
        -- `findDeclarationRanges?` gives a recursor its inductive's range.
        let line := (← findDeclarationRanges? d.name).map (·.selectionRange.pos.line)
        if line.isSome then ranged.modify (· + 1)
        return [("k", toJson (declKind d.info)),
            ("m", toJson ((sourceModule? env d.name).getD .anonymous).toString)]
          ++ (if isReservedName env d.name then [("rs", toJson true)] else [])
          ++ (line.map (("l", toJson ·))).toList
      module := fun m => do
        return ((← sourceHash? sp m).map (("src", toJson <| toString ·))).toList
      counts := return [("matchers", matchers), ("declaration ranges", ← ranged.get)] })

end ApiDump.Names
