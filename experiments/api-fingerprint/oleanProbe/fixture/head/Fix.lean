module

/-! The head's side of the checker's fixture (`check.sh`). What changed in each declaration is
said in `../base/Fix.lean`, above its base side. -/

@[expose] public section

universe u

set_option linter.unusedVariables false

theorem r1 {α : Type u} {x : α} [Mul α] [Add α] (h : x * x = x + x) : x * x = x + x := h

theorem r2 {X E F : Type _} (f : X → E) (g : X → F) : f = f ∧ g = g := ⟨rfl, rfl⟩

section
variable {𝓕 ι E X : Type _}

theorem r3 (f : X → E) : f = f := rfl

end

theorem r4 (b : Int) (a : Nat) : a = a ∧ b = b := ⟨rfl, rfl⟩

theorem r5 {X : Type u} (a : X) : a = a := rfl

theorem r6 (b : Nat) (a : Nat) : b = b := rfl

theorem r7 {α : Type u} [Add α] [Mul α] (x : α) : x * x = x * x := rfl

theorem r8 (a : Nat) {α : Type} : a = a := rfl

def d1 (b : Int) (a : Nat) : Nat := a + b.natAbs

theorem r9 {X : Type} {π : Nat → Type} (x : π 0) (a : X) : x = x ∧ a = a := ⟨rfl, rfl⟩

theorem r10 (b : Int) (a : Nat) : b = b := rfl

theorem r11 {m : Nat} {X : Type u} (f : Fin m → X) : f = f := rfl

theorem r12 {b : Bool} {π : Type} {X : Nat → Type} (x : π) (y : X 0) :
    x = x ∧ y = y ∧ b = b := ⟨rfl, rfl, rfl⟩

theorem r13 {X : Type} {π : Type} (f : π → Nat) (g : X → Bool) : f = f ∧ g = g := ⟨rfl, rfl⟩
