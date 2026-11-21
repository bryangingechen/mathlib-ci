/- #45788's case study, `README.md`, *The one item*. `UC` stands for `UniformContinuous`, and
the root namespace for `Constructions.lean:276`, where the PR writes the alias in full. Run with
`lake env lean aliasRoot.lean` in a Mathlib worktree, for Batteries. On v4.36.0 the first alias
is an error, "protected declarations must be in a namespace", and the `#check` finds no
`nndist`. -/
import Batteries.Tactic.Alias

protected theorem UC.nnDist : True := trivial

-- what the warning said to write until 2026-11-20, at the root as in `Constructions.lean:276`
@[deprecated (since := "2026-11-07")] protected alias nndist := UC.nnDist

-- the fix in full, as the PR writes its siblings
@[deprecated (since := "2026-11-07")] protected alias UC.nndist := UC.nnDist

open UC in
#check nndist
