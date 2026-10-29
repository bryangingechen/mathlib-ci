/-
Copyright (c) 2026 Bryan Gin-ge Chen. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
-/
import SemanticHash

/-!
# PROTOTYPE: rename-invariant hashes to join onto an API fingerprint

```
semhash --dir PROJECT --out FILE [--exact] ROOT [ROOT ...]
```

Imports `ROOT …` from the Lake project at `PROJECT` (built with the same toolchain as this
executable) and writes one JSON line per declaration under the roots, using the same notion
of "reasonable" declaration as `apiFingerprint.lean`, so that `compareApi.py --sem` can join
the two by name.

| key | meaning |
|-----|---------|
| `n` | declaration name |
| `st` | the *statement*: the type, with every constant it mentions resolved through its proof-irrelevant semantic hash. Binder explicitness is significant (`{a}` → `(a)` breaks callers); binder names are not, matching the fingerprint's own hash. |
| `pi` | proof-irrelevant semantic hash: the statement, and the body of a non-theorem |
| `pf` | the declaration's *own* value (a theorem's proof), with every constant it mentions resolved through its proof-irrelevant hash. `semantic_hash`'s proof-relevant hash resolves references proof-relevantly instead, so golfing one proof changes the hash of every theorem whose proof cites it; this does not. |

Why this exists: the fingerprint's structural hash names every constant it mentions, so
renaming a definition changes the hash of every statement that mentions it. Resolving
references by *content* instead makes a rename invisible to everything downstream of it,
which is what the rename and deprecation shapes need.
-/

open Lean SemanticHash SemanticHash.Hashing

/-- Matches `apiFingerprint.lean` and `dumpReasonableDecls.lean`. -/
def isReasonable (n : Name) (ci : ConstantInfo) : Bool :=
  !n.isInternalDetail && !isPrivateName n && !ci.isUnsafe

/-- Matches `apiFingerprint.lean`, including its `--exact`. -/
def inAnyRoot (env : Environment) (roots : Array Name) (exact : Bool) (n : Name) : Bool :=
  match env.getModuleIdxFor? n with
  | none => roots.isEmpty
  | some idx => match env.allImportedModuleNames[idx.toNat]? with
    | some m => roots.isEmpty || roots.any fun r => if exact then r == m else r.isPrefixOf m
    | none => false

structure Config where
  dir   : Option System.FilePath := none
  out   : System.FilePath := "sem.jsonl"
  exact : Bool := false
  roots : Array Name := #[]

partial def parseArgs : List String → Config → IO Config
  | [], cfg => pure cfg
  | "--dir" :: d :: r, cfg => parseArgs r { cfg with dir := some d }
  | "--out" :: f :: r, cfg => parseArgs r { cfg with out := f }
  | "--exact" :: r, cfg => parseArgs r { cfg with exact := true }
  | a :: r, cfg =>
    if a.startsWith "-" then throw <| IO.userError s!"unknown or incomplete option: {a}"
    else parseArgs r { cfg with roots := cfg.roots.push a.toName }

def main (args : List String) : IO UInt32 := do
  let cfg ← parseArgs args {}
  if cfg.roots.isEmpty then
    IO.eprintln "usage: semhash --dir PROJECT --out FILE [--exact] ROOT [ROOT ...]"
    return 2
  let t0 ← IO.monoMsNow
  let env ← importModulesFromProject cfg.dir (cfg.roots.map ({ module := · }))
  let t1 ← IO.monoMsNow
  let pi ← runProofIrrel env
  let t2 ← IO.monoMsNow
  let stOpts : HashOptions := { hashBinderInfos := true }
  let mut rows : Array (String × String) := #[]
  for (n, ci) in env.constants.toList do
    unless isReasonable n ci && inAnyRoot env cfg.roots cfg.exact n do continue
    let st ← hashExpr pi ci.type stOpts
    -- `value?` yields a theorem's proof only with `allowOpaque := true`; an `opaque` body
    -- stays hidden, as `semantic_hash` hides it.
    let body? := match ci with | .opaqueInfo _ => none | _ => ci.value? (allowOpaque := true)
    let pf ← body?.mapM (hashExpr pi ·)
    let str (o : Option UInt64) : Json := match o with | some h => toJson (toString h) | none => .null
    rows := rows.push (n.toString, Json.compress <| Json.mkObj [
      ("n", toJson n.toString), ("st", toJson (toString st)), ("pi", str pi[n]?), ("pf", str pf)])
  IO.FS.withFile cfg.out .write fun h =>
    (rows.qsort (·.1 < ·.1)).forM fun (_, line) => h.putStrLn line
  IO.eprintln s!"semhash: {rows.size} declarations; import {t1 - t0} ms, \
    hash {pi.size} constants {t2 - t1} ms, wrote {cfg.out}"
  return 0
