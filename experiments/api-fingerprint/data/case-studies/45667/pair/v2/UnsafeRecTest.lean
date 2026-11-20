/-! Test module for the `_unsafe_rec` probe. v1 and v2 declare the same names. -/

/-- 1. A recursive `partial def`; v2 changes its code. -/
partial def pRec (n : Nat) : Nat := if n = 0 then 0 else pRec (n - 1) + 2

/-- 2. A recursive `partial def`; v2 changes only a `match` pattern. -/
partial def pPat (n : Nat) : Nat := match n with
  | 1 => 0
  | _ => pPat (n - 1)

/-- 3. An ordinary `def`; v2 changes only a `match` pattern. -/
def dPat (n : Nat) : Nat := match n with
  | 0 => 10
  | 2 => 15
  | _ => 20

/-- 4. A recursive `partial def`, the same in v2. -/
partial def pSame (n : Nat) : Nat := if n = 0 then 0 else pSame (n - 1)

/-- 5. An `unsafe` implementation, whose code v2 changes, behind a safe `opaque`. -/
unsafe def oImpl (n : Nat) : Nat := n + 2

@[implemented_by oImpl] opaque oSafe : Nat → Nat

/-- 6. A caller of each, the same in v2. -/
def callers (n : Nat) : Nat := pRec n + pPat n + dPat n + pSame n + oSafe n
