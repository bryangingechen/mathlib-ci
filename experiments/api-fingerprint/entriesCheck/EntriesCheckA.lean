/-
Copyright (c) 2026 Bryan Gin-ge Chen. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
-/
import Mathlib.Algebra.Group.Defs

/-! Declarations for `EntriesCheckB` to change from outside their module. See `check.sh`. -/

def ecFoo (n : Nat) : Nat := n + 1

-- `mt`, read from `metaExt` in both modes: written `meta`, and a parser that `syntax` makes
meta def ecMeta : Nat := 5

syntax "ec_syntax" : term

@[simp] theorem ecFoo_succ (n : Nat) : ecFoo n = n.succ := rfl

@[simp] theorem ecFoo_add (n : Nat) : ecFoo n = n + 1 := rfl

def ecRed : Nat := 3

def ecRed' : Nat := 4

theorem ecScoped_eq : ecRed' = 4 := rfl

class EcC (α : Type) where
  x : α

instance ecInst : EcC Nat := ⟨0⟩

structure EcS where
  a : Nat

theorem EcS.ext' {s t : EcS} (h : s.a = t.a) : s = t := by
  cases s; cases t; cases h; rfl

namespace EcNS

scoped instance ecScoped : EcC Bool := ⟨true⟩

end EcNS

@[to_additive]
theorem ec_mul_comm {M : Type} [CommMonoid M] (a b : M) : a * b = b * a := mul_comm a b
