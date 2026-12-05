module

/-! The base's side of the checker's fixture (`check.sh`). Each declaration's head side is in
`../head/Fix.lean`, under the same name; `expected.jsonl` has the rows. -/

@[expose] public section

universe u

set_option linter.unusedVariables false

/-- #45083's `Quantale.mul_bot`: an implicit binder brought before the instances. -/
theorem r1 {α : Type u} [Mul α] [Add α] {x : α} (h : x * x = x + x) : x * x = x + x := h

/-- #46981's `ContinuousAt.isTheta`: `{α F : Type*} {E : Type*}` → `{X E F : Type*}`. `E` and
`F` change places, with their universes, and `α` is renamed. -/
theorem r2 {α F : Type _} {E : Type _} (f : α → E) (g : α → F) : f = f ∧ g = g := ⟨rfl, rfl⟩

section
variable {𝓕 α ι E : Type _}

/-- #46981's `HasCompactSupport.norm`: `α` of a `variable` line becomes `X`, added at its end,
so it now comes after `E`. -/
theorem r3 (f : α → E) : f = f := rfl

end

/-- Explicit arguments swapped: a reorder that changes positional calls. -/
theorem r4 (a : Nat) (b : Int) : a = a ∧ b = b := ⟨rfl, rfl⟩

/-- Renamed only: `binder-names`, not a reorder. -/
theorem r5 {α : Type u} (a : α) : a = a := rfl

/-- Two binders of one type swap names, and the statement follows them: position by position it
is the same statement, so this reads as `binder-names`, and positional calls mean what they did. -/
theorem r6 (a : Nat) (b : Nat) : a = a := rfl

/-- #46853's `UniqueDiffWithinAt.eq_deriv`: two instances swapped. Their names are hygienic, so
they are paired by their classes. -/
theorem r7 {α : Type u} [Mul α] [Add α] (x : α) : x * x = x * x := rfl

/-- A binder brought before the one its type mentions, with another type: not a reorder. -/
theorem r8 {α : Type} (a : α) : a = a := rfl

/-- A definition reordered: its type is a reorder, and its value is graded as it is. -/
def d1 (a : Nat) (b : Int) : Nat := a + b.natAbs

/-- Reordered, and renamed so that a name moves to a binder of another type: `X` → `π` and
`α` → `X`. Paired by name, the two `X`s' types differ, so that pair is dropped and the binders are
paired by type. -/
theorem r9 {X : Nat → Type} {α : Type} (x : X 0) (a : α) : x = x ∧ a = a := ⟨rfl, rfl⟩

/-- Reordered, and the statement changed: not a reorder. -/
theorem r10 (a : Nat) (b : Int) : a = a := rfl

/-- Two binders that move and are both renamed, paired by their types. -/
theorem r11 {α : Type u} {n : Nat} (f : Fin n → α) : f = f := rfl

/-- As `r9`, with a binder brought to the front, which its name pairs: the pair of the two `X`s
holds the base's `X` back from `π` until it is dropped, so the binders are paired again. -/
theorem r12 {X : Type} {α : Nat → Type} {b : Bool} (x : X) (y : α 0) :
    x = x ∧ y = y ∧ b = b := ⟨rfl, rfl, rfl⟩

/-- As `r9`, with the two binders of one type: `X` → `π` and `α` → `X`. The two `X`s' types agree,
so they stay paired, and the binders that depend on them are left without a pairing that
works: a reorder the test misses. -/
theorem r13 {X : Type} {α : Type} (f : X → Nat) (g : α → Bool) : f = f ∧ g = g := ⟨rfl, rfl⟩
