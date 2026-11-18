#### Declarations diff (Lean)

> ✅ **Lean-aware diff** — post-build, computed from the Lean environment (commit `f1ae59a`).

**Shape: mixed (removals + deprecations + additions).** 1 removal without deprecation; 1 deprecation; 3 new names already deprecated; 3 new declarations.

* **+8** new declarations
* **−1** removed declarations

> [!WARNING]
> **1 change needs a reviewer's attention**
>
> * `Units.mapEquiv_symm` — removed without a deprecation; `IsUnit.mapEquiv_symm`, new and already deprecated, differs from it only in namespace: was that meant to be this name?

<details><summary>removed without deprecation (1)</summary>

* `Units.mapEquiv_symm`

</details>

<details><summary>newly deprecated (1)</summary>

* `Units.coe_mapEquiv` — alias → `Units.val_mapEquiv` (new name)

</details>

<details><summary>new names already deprecated (3)</summary>

* `AddUnits.coe_mapEquiv` — alias → `AddUnits.val_mapEquiv`; generated from `Units.coe_mapEquiv`
* `IsAddUnit.mapEquiv_symm` — alias → `AddUnits.mapEquiv_symm_apply`; generated from `IsUnit.mapEquiv_symm`
* `IsUnit.mapEquiv_symm` — alias → `Units.mapEquiv_symm_apply`

</details>

<details><summary>new declarations (3)</summary>

* `AddUnits.mapEquiv` — generated from `Units.mapEquiv`
* `AddUnits.mapEquiv_symm_apply` — generated from `Units.mapEquiv_symm_apply`
* `Units.mapEquiv_symm_apply`

</details>
