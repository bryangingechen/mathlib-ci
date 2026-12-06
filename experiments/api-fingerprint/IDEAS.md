# Ideas outside the tool

Improvements to Mathlib, Lean or their tooling that this work turned up, and that the tool will
not make. Each says what it is, why, where its evidence is, and where it would go. None is
planned: the tool's plan is `PLAN.md`, and what waits on whom is in `STATUS.md`.

## A linter for binders that share a name

From #46981, which made two theorems bind `Y` twice (`data/case-studies/46981/README.md`).
Bryan put the check outside the tool (`PLAN.md`, *Decisions*, 2026-12-05).

**What:** warn when two binders of a declaration's leading `∀` telescope have one name, as
`HasOpenLowerSections.comp` has a `{Y : Type*}` from its file's `variable` and another from its
section's. Names with macro scopes, such as `inst✝`, are left out.

**Why:** a named argument reaches only the first binder of its name. Given twice, it fails with
"Argument `Y` was already set", so the second binder can be passed only by position or with
`@`, and the signature prints it as `Y_1`.

**Evidence:** `FINDINGS.md`, *Binders that share a name*. 107 declarations written in `Mathlib`
at #46981's head share a name, and the five read are slips, such as `Nat.ModEq.of_div`'s three
`ha`s. They are the rows marked `decl` in `oleanProbe/results/46981/dupbinders/written.tsv`.

**Where:** a Mathlib linter, beside those that `Mathlib/Tactic/Linter/DeclType.lean` bundles,
which act on declaration types.
* A linter runs on the declaration a person wrote. So it sees a new declaration, which a diff
  has no base for, and never sees what `@[simps]` or `@[reassoc]` make.
* Not a Batteries `#lint` check: those skip only what `isAutoDecl` recognises, so the 1,794
  lemmas that attributes make would fire it (next section).
* In Lean itself it would serve every project, by a longer road.

**The 107** are fixed in the linter's PR or before it. Renaming the later binder of each pair
breaks no named argument, since none can reach it. Where the later binder comes from a
section's `variable`, renaming it renames it in every declaration of the section, and in some
it may be the only binder of its name: check those.

## Fresh binder names in `@[reassoc]` and `@[simps]`

The same clash in what attributes make (`FINDINGS.md`, *Binders that share a name*). Of the
1,794 lemmas in `Mathlib` made by an attribute that share a name, 961 are `@[reassoc]`'s
`_assoc` lemmas. `reassoc` appends `{Z : C} (h : Y ⟶ Z)` after the source's binders, beside
the source's own `Z` or `h`. Many of the rest are `@[simps]` lemmas on functor categories, which
name each component `X`, as in `whiskeringLeft₃ObjObjObj_obj_map_app_app`.

Each attribute could give the binders it adds names its source does not use. For `reassoc`,
renaming them breaks no named argument, for the reason above, since they come last. For
`simps`, which binder is the later one is not checked.
