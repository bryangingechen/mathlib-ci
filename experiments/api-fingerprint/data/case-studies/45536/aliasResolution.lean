/-
#45536: what `alias` resolves a short name to when the intended target is `protected`.

Run from a mathlib4 checkout (it needs only Batteries):

    lake env lean PATH/TO/aliasResolution.lean

On v4.36.0-rc2 the three `#check`s print `1 = 1`, `1 = 1` and `2 = 2`, each after its
deprecation warning. Only the qualified target reaches `Foo.nnNorm_map`.
-/
import Batteries.Tactic.Alias

theorem nnNorm_map : 1 = 1 := rfl            -- stands in for the root lemma

namespace Foo

protected theorem nnNorm_map : 2 = 2 := rfl  -- the intended target, protected as in the PR

-- As at `b30694d`: the short name skips the protected `Foo.nnNorm_map`.
@[deprecated (since := "2026-10-31")] alias nnnorm_map := nnNorm_map
-- As after review: the alias is now protected itself, and its target has not changed.
@[deprecated (since := "2026-10-31")] protected alias nnnorm_map' := nnNorm_map
-- Qualified: the intended target.
@[deprecated (since := "2026-10-31")] alias nnnorm_map'' := Foo.nnNorm_map

end Foo

#check @Foo.nnnorm_map    -- 1 = 1
#check @Foo.nnnorm_map'   -- 1 = 1
#check @Foo.nnnorm_map''  -- 2 = 2
