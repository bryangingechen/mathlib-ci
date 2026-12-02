#### Declarations diff (Lean)

> ✅ **Lean-aware diff** — post-build, computed from the Lean environment (commit `362a382`).

**Shape: removals.** 507 removals or renames.

* **+0** new declarations
* **−519** removed declarations

<details><summary>removed or renamed (507)</summary>

* [`Mathlib.Algebra.Algebra.Equiv`](https://github.com/leanprover-community/mathlib4/pull/46828/files#diff-d373445b2205aecc8fafe3d1a44f50cd7a22553842b712853963adad60d3a1fe) (8)
  * [`AlgEquiv.coe_algHom`](https://github.com/leanprover-community/mathlib4/pull/46828/files#diff-d373445b2205aecc8fafe3d1a44f50cd7a22553842b712853963adad60d3a1feL256)
  * [`AlgEquiv.coe_algHom_injective`](https://github.com/leanprover-community/mathlib4/pull/46828/files#diff-d373445b2205aecc8fafe3d1a44f50cd7a22553842b712853963adad60d3a1feL257)
  * [`AlgEquiv.coe_algHom_ofAlgHom`](https://github.com/leanprover-community/mathlib4/pull/46828/files#diff-d373445b2205aecc8fafe3d1a44f50cd7a22553842b712853963adad60d3a1feL577)
  * [`AlgEquiv.coe_ringEquiv`](https://github.com/leanprover-community/mathlib4/pull/46828/files#diff-d373445b2205aecc8fafe3d1a44f50cd7a22553842b712853963adad60d3a1feL203)
  * [`AlgEquiv.coe_ringEquiv'`](https://github.com/leanprover-community/mathlib4/pull/46828/files#diff-d373445b2205aecc8fafe3d1a44f50cd7a22553842b712853963adad60d3a1feL204)
  * [`AlgEquiv.coe_ringEquiv_injective`](https://github.com/leanprover-community/mathlib4/pull/46828/files#diff-d373445b2205aecc8fafe3d1a44f50cd7a22553842b712853963adad60d3a1feL232)
  * [`AlgEquiv.coe_ringHom_commutes`](https://github.com/leanprover-community/mathlib4/pull/46828/files#diff-d373445b2205aecc8fafe3d1a44f50cd7a22553842b712853963adad60d3a1feL267)
  * [`AlgEquiv.ofAlgHom_coe_algHom`](https://github.com/leanprover-community/mathlib4/pull/46828/files#diff-d373445b2205aecc8fafe3d1a44f50cd7a22553842b712853963adad60d3a1feL578)
* [`Mathlib.Algebra.Algebra.Hom`](https://github.com/leanprover-community/mathlib4/pull/46828/files#diff-b118ebd11d7ba6823b04a3988f6f826b7624a296eb898523c15b658e4815e19b) (2)
  * [`AlgHom.coe_ringHom_injective`](https://github.com/leanprover-community/mathlib4/pull/46828/files#diff-b118ebd11d7ba6823b04a3988f6f826b7624a296eb898523c15b658e4815e19bL201)
  * [`AlgHom.coe_ringHom_mk`](https://github.com/leanprover-community/mathlib4/pull/46828/files#diff-b118ebd11d7ba6823b04a3988f6f826b7624a296eb898523c15b658e4815e19bL163)
* [`Mathlib.Algebra.Algebra.Pi`](https://github.com/leanprover-community/mathlib4/pull/46828/files#diff-942a2f4b6a18e3e73345ce07f7b6dbc79ff29290a806eeb872edee824ca128f6) (3)
  * [`Pi.algHom`](https://github.com/leanprover-community/mathlib4/pull/46828/files#diff-942a2f4b6a18e3e73345ce07f7b6dbc79ff29290a806eeb872edee824ca128f6L71)
  * [`Pi.algHom_apply`](https://github.com/leanprover-community/mathlib4/pull/46828/files#diff-942a2f4b6a18e3e73345ce07f7b6dbc79ff29290a806eeb872edee824ca128f6L76)
  * [`Pi.algHom_comp`](https://github.com/leanprover-community/mathlib4/pull/46828/files#diff-942a2f4b6a18e3e73345ce07f7b6dbc79ff29290a806eeb872edee824ca128f6L81)
* [`Mathlib.Algebra.Group.Action.End`](https://github.com/leanprover-community/mathlib4/pull/46828/files#diff-a16ffb3175029d5f13f13f38b9e376b17589ac0e1dadc906366f8309f84d0cb7) (2)
  * [`AddAut.apply_faithfulSMul`](https://github.com/leanprover-community/mathlib4/pull/46828/files#diff-a16ffb3175029d5f13f13f38b9e376b17589ac0e1dadc906366f8309f84d0cb7L139)
  * [`AddAut.smul_def`](https://github.com/leanprover-community/mathlib4/pull/46828/files#diff-a16ffb3175029d5f13f13f38b9e376b17589ac0e1dadc906366f8309f84d0cb7L138)
* [`Mathlib.Algebra.Group.End`](https://github.com/leanprover-community/mathlib4/pull/46828/files#diff-a38241d1edccc75d7ff4dbe2b47f7a9c9242f6f64f3e2e497b8faf4443388105) (28)
  * [`AddAut.apply_inv_self`](https://github.com/leanprover-community/mathlib4/pull/46828/files#diff-a38241d1edccc75d7ff4dbe2b47f7a9c9242f6f64f3e2e497b8faf4443388105L837)
  * [`AddAut.coe_inv`](https://github.com/leanprover-community/mathlib4/pull/46828/files#diff-a38241d1edccc75d7ff4dbe2b47f7a9c9242f6f64f3e2e497b8faf4443388105L827)
  * [`AddAut.coe_mul`](https://github.com/leanprover-community/mathlib4/pull/46828/files#diff-a38241d1edccc75d7ff4dbe2b47f7a9c9242f6f64f3e2e497b8faf4443388105L825)
  * [`AddAut.coe_one`](https://github.com/leanprover-community/mathlib4/pull/46828/files#diff-a38241d1edccc75d7ff4dbe2b47f7a9c9242f6f64f3e2e497b8faf4443388105L826)
  * [`AddAut.conj`](https://github.com/leanprover-community/mathlib4/pull/46828/files#diff-a38241d1edccc75d7ff4dbe2b47f7a9c9242f6f64f3e2e497b8faf4443388105L845)
  * [`AddAut.conj_apply`](https://github.com/leanprover-community/mathlib4/pull/46828/files#diff-a38241d1edccc75d7ff4dbe2b47f7a9c9242f6f64f3e2e497b8faf4443388105L846)
  * [`AddAut.conj_inv_apply`](https://github.com/leanprover-community/mathlib4/pull/46828/files#diff-a38241d1edccc75d7ff4dbe2b47f7a9c9242f6f64f3e2e497b8faf4443388105L848)
  * [`AddAut.conj_symm_apply`](https://github.com/leanprover-community/mathlib4/pull/46828/files#diff-a38241d1edccc75d7ff4dbe2b47f7a9c9242f6f64f3e2e497b8faf4443388105L847)
  * [`AddAut.inv_apply`](https://github.com/leanprover-community/mathlib4/pull/46828/files#diff-a38241d1edccc75d7ff4dbe2b47f7a9c9242f6f64f3e2e497b8faf4443388105L835)
  * [`AddAut.inv_apply_self`](https://github.com/leanprover-community/mathlib4/pull/46828/files#diff-a38241d1edccc75d7ff4dbe2b47f7a9c9242f6f64f3e2e497b8faf4443388105L836)
  * [`AddAut.inv_def`](https://github.com/leanprover-community/mathlib4/pull/46828/files#diff-a38241d1edccc75d7ff4dbe2b47f7a9c9242f6f64f3e2e497b8faf4443388105L830)
  * [`AddAut.inv_symm`](https://github.com/leanprover-community/mathlib4/pull/46828/files#diff-a38241d1edccc75d7ff4dbe2b47f7a9c9242f6f64f3e2e497b8faf4443388105L833)
  * [`AddAut.mul_apply`](https://github.com/leanprover-community/mathlib4/pull/46828/files#diff-a38241d1edccc75d7ff4dbe2b47f7a9c9242f6f64f3e2e497b8faf4443388105L831)
  * [`AddAut.mul_def`](https://github.com/leanprover-community/mathlib4/pull/46828/files#diff-a38241d1edccc75d7ff4dbe2b47f7a9c9242f6f64f3e2e497b8faf4443388105L828)
  * [`AddAut.neg_conj_apply`](https://github.com/leanprover-community/mathlib4/pull/46828/files#diff-a38241d1edccc75d7ff4dbe2b47f7a9c9242f6f64f3e2e497b8faf4443388105L851)
  * [`AddAut.one_apply`](https://github.com/leanprover-community/mathlib4/pull/46828/files#diff-a38241d1edccc75d7ff4dbe2b47f7a9c9242f6f64f3e2e497b8faf4443388105L832)
  * [`AddAut.one_def`](https://github.com/leanprover-community/mathlib4/pull/46828/files#diff-a38241d1edccc75d7ff4dbe2b47f7a9c9242f6f64f3e2e497b8faf4443388105L829)
  * [`AddAut.symm_inv`](https://github.com/leanprover-community/mathlib4/pull/46828/files#diff-a38241d1edccc75d7ff4dbe2b47f7a9c9242f6f64f3e2e497b8faf4443388105L834)
  * [`Equiv.Perm.inv_trans_self`](https://github.com/leanprover-community/mathlib4/pull/46828/files#diff-a38241d1edccc75d7ff4dbe2b47f7a9c9242f6f64f3e2e497b8faf4443388105L211)
  * [`Equiv.Perm.mul_refl`](https://github.com/leanprover-community/mathlib4/pull/46828/files#diff-a38241d1edccc75d7ff4dbe2b47f7a9c9242f6f64f3e2e497b8faf4443388105L191)
  * [`Equiv.Perm.mul_symm`](https://github.com/leanprover-community/mathlib4/pull/46828/files#diff-a38241d1edccc75d7ff4dbe2b47f7a9c9242f6f64f3e2e497b8faf4443388105L215)
  * [`Equiv.Perm.one_symm`](https://github.com/leanprover-community/mathlib4/pull/46828/files#diff-a38241d1edccc75d7ff4dbe2b47f7a9c9242f6f64f3e2e497b8faf4443388105L195)
  * [`Equiv.Perm.one_trans`](https://github.com/leanprover-community/mathlib4/pull/46828/files#diff-a38241d1edccc75d7ff4dbe2b47f7a9c9242f6f64f3e2e497b8faf4443388105L203)
  * [`Equiv.Perm.refl_inv`](https://github.com/leanprover-community/mathlib4/pull/46828/files#diff-a38241d1edccc75d7ff4dbe2b47f7a9c9242f6f64f3e2e497b8faf4443388105L199)
  * [`Equiv.Perm.refl_mul`](https://github.com/leanprover-community/mathlib4/pull/46828/files#diff-a38241d1edccc75d7ff4dbe2b47f7a9c9242f6f64f3e2e497b8faf4443388105L207)
  * _…and 3 more_
* _…and 464 more in 151 other modules_

</details>

<details><summary>Not counted as changes (1)</summary>

**auxiliary declarations realised on demand** (1)

* `PMF.bernoulli.congr_simp` — removed

</details>
