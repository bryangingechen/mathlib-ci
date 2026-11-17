/-
#46072's probe: the auxiliary proofs (`_proof_n`) that five edited definitions cite, and their
statements, at each side; `AddCircle.openPartialHomeomorphCoe` is the control. Run from a
mathlib4 checkout at each side, with the six modules' oleans (`cache get`):

    lake env lean proofAuxProbe.lean > 46072.SIDE.proofaux.txt

`semhash`'s `pi` resolves a `_proof_n` by its statement, so where the statements differ, `pi`
moves, and with it the `st` and `pf` of everything that cites the definition (`README.md`,
*Five definitions, and what cites them*).
-/
import Mathlib.Algebra.DirectSum.Module
import Mathlib.Topology.Algebra.Category.ProfiniteGrp.Basic
import Mathlib.Geometry.Manifold.Instances.Real
import Mathlib.RingTheory.Perfection
import Mathlib.MeasureTheory.MeasurableSpace.Embedding
import Mathlib.Topology.Instances.AddCircle.Defs
open Lean Meta

def isAux (c : Name) : Bool :=
  let s := c.toString
  (s.splitOn "_proof_").length > 1 || (s.splitOn ".proof_").length > 1

/-- The auxiliary proof constants a definition's value cites, with their statements. -/
def auxProofs (n : Name) : MetaM Unit := do
  let ci ← getConstInfo n
  let some v := ci.value? (allowOpaque := true)
    | IO.println s!"{n}: no value"
  let cs := v.getUsedConstants.filter isAux
  IO.println s!"== {n}: {cs.size} aux"
  for c in cs do
    let cinfo ← getConstInfo c
    let t ← ppExpr cinfo.type
    IO.println s!"  {c} : {toString t}"

#eval show MetaM Unit from do
  for n in [``DirectSum.congrLinearEquiv, ``MeasurableEquiv.arrowCongr', ``PerfectionMap.lift,
      ``ProfiniteGrp.limitCone, ``modelWithCornersEuclideanHalfSpace,
      ``AddCircle.openPartialHomeomorphCoe] do
    auxProofs n
