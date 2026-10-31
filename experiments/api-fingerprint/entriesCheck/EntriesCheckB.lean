/-
Copyright (c) 2026 Bryan Gin-ge Chen. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
-/
import EntriesCheckA

/-! Attribute changes to declarations from another module: the cases where `--entries` and the
full import could disagree. See `check.sh`. -/

-- `reducibilityExtraExt`, which is empty without `loadExts`
set_option allowUnsafeReducibility true in
attribute [irreducible] ecRed
set_option allowUnsafeReducibility true in
attribute [reducible] ecRed'

-- `simp ←` across modules: `eraseFwdIfBwd` drops the forward lemma from the imported set
attribute [simp ←] ecFoo_succ

-- not written to the olean, so `ecFoo_add` is still `simp` downstream
attribute [-simp] ecFoo_add

-- a definition: `simp-unfold`, or its equation lemmas
attribute [simp] ecFoo

-- a second instance entry for the same name: the later priority wins
attribute [instance 50] ecInst

attribute [ext] EcS.ext'

-- `scoped`: absent from the top-level state, so absent from both dumps
namespace EcNS
attribute [scoped simp] ecScoped_eq
end EcNS

-- realises `ecMatch.match_1.congr_eq_1`, whose `rs` needs matcher info
def ecMatch : Nat → Nat
  | 0 => 1
  | n + 1 => n

theorem ecMatch_congr : True := by
  have := @ecMatch.match_1.congr_eq_1.{1}
  trivial
