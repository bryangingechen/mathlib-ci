#### Declarations diff (Lean)

> ✅ **Lean-aware diff** — post-build, computed from the Lean environment (commit `a62133e`).

**Shape: additions.** 114 new declarations; nothing existing changed (only names, modules and kinds are compared).

* **+115** new declarations
* **−1** removed declarations

<details><summary>new declarations (114)</summary>

* [`Mathlib.GroupTheory.Perm.Centralizer`](https://github.com/leanprover-community/mathlib4/pull/46082/files#diff-2d7c66de47da0645dda6aaea30f314e397b9f6631b3a8c2fb7760df460d180b9) (5)
  * [`Equiv.Perm.Basis.card_ofPermHom_supportFinset`](https://github.com/leanprover-community/mathlib4/pull/46082/files#diff-2d7c66de47da0645dda6aaea30f314e397b9f6631b3a8c2fb7760df460d180b9R400)
  * [`Equiv.Perm.Basis.mem_supportFinset_self`](https://github.com/leanprover-community/mathlib4/pull/46082/files#diff-2d7c66de47da0645dda6aaea30f314e397b9f6631b3a8c2fb7760df460d180b9R232)
  * [`Equiv.Perm.Basis.mem_supportFinset_self'`](https://github.com/leanprover-community/mathlib4/pull/46082/files#diff-2d7c66de47da0645dda6aaea30f314e397b9f6631b3a8c2fb7760df460d180b9R214)
  * [`Equiv.Perm.Basis.ofPermHomFun_apply_mem_supportFinset_cycle_iff`](https://github.com/leanprover-community/mathlib4/pull/46082/files#diff-2d7c66de47da0645dda6aaea30f314e397b9f6631b3a8c2fb7760df460d180b9R303)
  * [`Equiv.Perm.Basis.ofPermHom_supportFinset`](https://github.com/leanprover-community/mathlib4/pull/46082/files#diff-2d7c66de47da0645dda6aaea30f314e397b9f6631b3a8c2fb7760df460d180b9R374)
* [`Mathlib.GroupTheory.Perm.ConjAct`](https://github.com/leanprover-community/mathlib4/pull/46082/files#diff-65da3c0f7ff2d909289048440afc0e0db3b3189f6b2541e78579192e063467bc) (2)
  * [`Equiv.Perm.mem_conj_supportFinset`](https://github.com/leanprover-community/mathlib4/pull/46082/files#diff-65da3c0f7ff2d909289048440afc0e0db3b3189f6b2541e78579192e063467bcR38)
  * [`Equiv.Perm.supportFinset_conj_eq_smul_supportFinset`](https://github.com/leanprover-community/mathlib4/pull/46082/files#diff-65da3c0f7ff2d909289048440afc0e0db3b3189f6b2541e78579192e063467bcR44)
* [`Mathlib.GroupTheory.Perm.Cycle.Basic`](https://github.com/leanprover-community/mathlib4/pull/46082/files#diff-d9f449dd788202035014b3c8ce34b5eb2afce74feddd587230120f5d9eafedd2) (12)
  * [`Equiv.Perm.IsCycle.eq_on_supportFinset_inter_nonempty_congr`](https://github.com/leanprover-community/mathlib4/pull/46082/files#diff-d9f449dd788202035014b3c8ce34b5eb2afce74feddd587230120f5d9eafedd2R515)
  * [`Equiv.Perm.IsCycle.nonempty_supportFinset`](https://github.com/leanprover-community/mathlib4/pull/46082/files#diff-d9f449dd788202035014b3c8ce34b5eb2afce74feddd587230120f5d9eafedd2R1019)
  * [`Equiv.Perm.IsCycle.supportFinset_congr`](https://github.com/leanprover-community/mathlib4/pull/46082/files#diff-d9f449dd788202035014b3c8ce34b5eb2afce74feddd587230120f5d9eafedd2R492)
  * [`Equiv.Perm.IsCycle.supportFinset_pow_eq_iff`](https://github.com/leanprover-community/mathlib4/pull/46082/files#diff-d9f449dd788202035014b3c8ce34b5eb2afce74feddd587230120f5d9eafedd2R532)
  * [`Equiv.Perm.IsCycle.supportFinset_pow_of_pos_of_lt_orderOf`](https://github.com/leanprover-community/mathlib4/pull/46082/files#diff-d9f449dd788202035014b3c8ce34b5eb2afce74feddd587230120f5d9eafedd2R554)
  * [`Equiv.Perm.IsCycle.two_le_card_supportFinset`](https://github.com/leanprover-community/mathlib4/pull/46082/files#diff-d9f449dd788202035014b3c8ce34b5eb2afce74feddd587230120f5d9eafedd2R319)
  * [`Equiv.Perm.IsCycle.zpowersEquivSupportFinset`](https://github.com/leanprover-community/mathlib4/pull/46082/files#diff-d9f449dd788202035014b3c8ce34b5eb2afce74feddd587230120f5d9eafedd2R327)
  * [`Equiv.Perm.IsCycle.zpowersEquivSupportFinset_apply`](https://github.com/leanprover-community/mathlib4/pull/46082/files#diff-d9f449dd788202035014b3c8ce34b5eb2afce74feddd587230120f5d9eafedd2R353)
  * [`Equiv.Perm.IsCycle.zpowersEquivSupportFinset_symm_apply`](https://github.com/leanprover-community/mathlib4/pull/46082/files#diff-d9f449dd788202035014b3c8ce34b5eb2afce74feddd587230120f5d9eafedd2R363)
  * [`Equiv.Perm.cycle_zpow_mem_supportFinset_iff`](https://github.com/leanprover-community/mathlib4/pull/46082/files#diff-d9f449dd788202035014b3c8ce34b5eb2afce74feddd587230120f5d9eafedd2R1100)
  * [`Equiv.Perm.subtypePermOfSupportFinset`](https://github.com/leanprover-community/mathlib4/pull/46082/files#diff-d9f449dd788202035014b3c8ce34b5eb2afce74feddd587230120f5d9eafedd2R1005)
  * [`Equiv.Perm.subtypePermOfSupportFinsetLE`](https://github.com/leanprover-community/mathlib4/pull/46082/files#diff-d9f449dd788202035014b3c8ce34b5eb2afce74feddd587230120f5d9eafedd2R1011)
* [`Mathlib.GroupTheory.Perm.Cycle.Concrete`](https://github.com/leanprover-community/mathlib4/pull/46082/files#diff-f27a79d2cfd7a2fe4318f25e7231354bc46bd2f8d4ce121f93fc0974638aaee4) (4)
  * [`Cycle.supportFinset_formPerm`](https://github.com/leanprover-community/mathlib4/pull/46082/files#diff-f27a79d2cfd7a2fe4318f25e7231354bc46bd2f8d4ce121f93fc0974638aaee4R151)
  * [`Equiv.Perm.length_toList_pos_of_mem_supportFinset`](https://github.com/leanprover-community/mathlib4/pull/46082/files#diff-f27a79d2cfd7a2fe4318f25e7231354bc46bd2f8d4ce121f93fc0974638aaee4R219)
  * [`Equiv.Perm.pow_apply_mem_toList_iff_mem_supportFinset`](https://github.com/leanprover-community/mathlib4/pull/46082/files#diff-f27a79d2cfd7a2fe4318f25e7231354bc46bd2f8d4ce121f93fc0974638aaee4R310)
  * [`Equiv.Perm.two_le_length_toList_iff_mem_supportFinset`](https://github.com/leanprover-community/mathlib4/pull/46082/files#diff-f27a79d2cfd7a2fe4318f25e7231354bc46bd2f8d4ce121f93fc0974638aaee4R213)
* [`Mathlib.GroupTheory.Perm.Cycle.Factors`](https://github.com/leanprover-community/mathlib4/pull/46082/files#diff-9eac685f2fd4ff14eedbbe72bf389475be2ec36424a4e687a470cac47bd25cbb) (18)
  * [`Equiv.Perm.SameCycle.exists_pow_eq_of_mem_supportFinset`](https://github.com/leanprover-community/mathlib4/pull/46082/files#diff-9eac685f2fd4ff14eedbbe72bf389475be2ec36424a4e687a470cac47bd25cbbR317)
  * [`Equiv.Perm.SameCycle.mem_supportFinset_iff`](https://github.com/leanprover-community/mathlib4/pull/46082/files#diff-9eac685f2fd4ff14eedbbe72bf389475be2ec36424a4e687a470cac47bd25cbbR335)
  * [`Equiv.Perm.isCycleOn_supportFinset_cycleOf`](https://github.com/leanprover-community/mathlib4/pull/46082/files#diff-9eac685f2fd4ff14eedbbe72bf389475be2ec36424a4e687a470cac47bd25cbbR310)
  * [`Equiv.Perm.isCycleOn_supportFinset_of_mem_cycleFactorsFinset`](https://github.com/leanprover-community/mathlib4/pull/46082/files#diff-9eac685f2fd4ff14eedbbe72bf389475be2ec36424a4e687a470cac47bd25cbbR758)
  * [`Equiv.Perm.mem_cycleFactorsFinset_supportFinset`](https://github.com/leanprover-community/mathlib4/pull/46082/files#diff-9eac685f2fd4ff14eedbbe72bf389475be2ec36424a4e687a470cac47bd25cbbR838)
  * [`Equiv.Perm.mem_cycleFactorsFinset_supportFinset_le`](https://github.com/leanprover-community/mathlib4/pull/46082/files#diff-9eac685f2fd4ff14eedbbe72bf389475be2ec36424a4e687a470cac47bd25cbbR608)
  * [`Equiv.Perm.mem_supportFinset_cycleOf_iff`](https://github.com/leanprover-community/mathlib4/pull/46082/files#diff-9eac685f2fd4ff14eedbbe72bf389475be2ec36424a4e687a470cac47bd25cbbR281)
  * [`Equiv.Perm.mem_supportFinset_cycleOf_iff'`](https://github.com/leanprover-community/mathlib4/pull/46082/files#diff-9eac685f2fd4ff14eedbbe72bf389475be2ec36424a4e687a470cac47bd25cbbR287)
  * [`Equiv.Perm.mem_supportFinset_cycle_of_cycle`](https://github.com/leanprover-community/mathlib4/pull/46082/files#diff-9eac685f2fd4ff14eedbbe72bf389475be2ec36424a4e687a470cac47bd25cbbR823)
  * [`Equiv.Perm.mem_supportFinset_iff_mem_supportFinset_of_mem_cycleFactorsFinset`](https://github.com/leanprover-community/mathlib4/pull/46082/files#diff-9eac685f2fd4ff14eedbbe72bf389475be2ec36424a4e687a470cac47bd25cbbR661)
  * [`Equiv.Perm.pow_mod_card_supportFinset_cycleOf_self_apply`](https://github.com/leanprover-community/mathlib4/pull/46082/files#diff-9eac685f2fd4ff14eedbbe72bf389475be2ec36424a4e687a470cac47bd25cbbR343)
  * [`Equiv.Perm.sameCycle_iff_cycleOf_eq_of_mem_supportFinset`](https://github.com/leanprover-community/mathlib4/pull/46082/files#diff-9eac685f2fd4ff14eedbbe72bf389475be2ec36424a4e687a470cac47bd25cbbR294)
  * [`Equiv.Perm.supportFinset_cycleOf_eq_nil_iff`](https://github.com/leanprover-community/mathlib4/pull/46082/files#diff-9eac685f2fd4ff14eedbbe72bf389475be2ec36424a4e687a470cac47bd25cbbR304)
  * [`Equiv.Perm.supportFinset_cycleOf_le`](https://github.com/leanprover-community/mathlib4/pull/46082/files#diff-9eac685f2fd4ff14eedbbe72bf389475be2ec36424a4e687a470cac47bd25cbbR325)
  * [`Equiv.Perm.supportFinset_cycleOf_nonempty`](https://github.com/leanprover-community/mathlib4/pull/46082/files#diff-9eac685f2fd4ff14eedbbe72bf389475be2ec36424a4e687a470cac47bd25cbbR272)
  * [`Equiv.Perm.supportFinset_zpowers_of_mem_cycleFactorsFinset_le`](https://github.com/leanprover-community/mathlib4/pull/46082/files#diff-9eac685f2fd4ff14eedbbe72bf389475be2ec36424a4e687a470cac47bd25cbbR617)
  * [`Equiv.Perm.two_le_card_supportFinset_cycleOf_iff`](https://github.com/leanprover-community/mathlib4/pull/46082/files#diff-9eac685f2fd4ff14eedbbe72bf389475be2ec36424a4e687a470cac47bd25cbbR262)
  * _…and 1 more_
* _…and 73 more in 7 other modules_

</details>

<details><summary>Not counted as changes (2)</summary>

**auxiliary declarations realised on demand** (2)

* `Equiv.Perm.IsCycle.zpowersEquivSupport.congr_simp` — removed
* `Equiv.Perm.IsCycle.zpowersEquivSupportFinset.congr_simp` — added

</details>
