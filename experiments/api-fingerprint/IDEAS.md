# Ideas outside the tool

Improvements to Mathlib, Lean or their tooling that this work turned up, and that the tool can
do without or work around reasonably (`PLAN.md`, *Decisions*, 2026-12-05). What the tool needs
from outside it stays in `PLAN.md`. Each idea says what it is, why, how the tool does without
it, and where it would go. None is planned, and what waits on whom is in `STATUS.md`.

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

**Without it:** the tool does not check this.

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

**Without it:** the tool does not check this.

## Provenance for generated declarations, in Mathlib

**What:** a `generatedBy` extension in Mathlib that records, for each declaration an attribute
makes, which attribute made it and from what.

**Why:** the tool tells what an attribute made from what a person wrote by declaration ranges
(`DESIGN.md`, *Provenance*). That is a heuristic. `@[simps]` lemmas from a projection list
read as written (`PLAN.md`, *Backlog*, generated), and what `infixl`, `notation` or `macro`
define reads as generated.

**Without it:** the heuristic, with the fix for `@[simps]` proposed in `PLAN.md`, *Backlog*,
generated.

**Where:** in each Mathlib attribute that adds declarations: `to_additive` and `to_dual`
through `Translate`, `simps`, `reassoc`.

## Retiring mathlib4's olean report

**What:** remove mathlib4's olean report (`olean_report.yaml`, `olean_report_wf_run.yaml`) and
this repository's `scripts/pr_summary/olean_diff.py`. mathlib4's PR first, then this
repository's, so that no pin move breaks the command in between.

**Why:** by 2026-11-17 it had been used on two PRs since it landed on 2026-04-28, and compared
neither, and its known bug is not being fixed.

**Without it:** nothing to work around: the tool does not use it.

## Master's index

**What:** for each master commit, a file with a line per module: its archive's name and the
Lake hashes of its `.olean`, `.olean.server` and `.olean.private`, as `apidiff index` writes it
(`ARCHITECTURE.md`, *Reading both sides*). It is 377–454 KB a commit compressed; at master's 25
commits a day, at most about 4 GB a year. Cache would publish it beside the archives, written by
the job that uploads them, at a public URL, so that `post_steps` needs no `actions: read`. That
is a change to mathlib4, for Cache's maintainers; no approach to them is recorded. Short of
that, master's `post_steps` could write it as an artifact, and a PR's `post_steps` fetch the
merge base's with `actions: read`.

**Why:** with the base's index, the tool fetches only the archives of the modules whose files
differ. Without it, it fetches every archive whose name differs from the head's to learn which
those are: on #46981, 2,894 archives, 137.0 MB, for the 639 modules it kept
(`data/case-studies/46981/README.md`, *Cost, on the laptop*), and up to 426 MB on a PR that
rebuilds everything.

**Without it:** the base without an index (`PLAN.md`, step 1), built in mathlib-ci #107.

**To know:** a PR can use it only once its merge base has one. Lake's own cache could stand in for
it, but nobody uploads to one for Mathlib since mathlib4 #46719 removed its daily shadow upload
(2026-11-29), and its mappings give each module's archive under an input hash that only a walk
up the base's import graph gives (FINDINGS.md, *What a repository of its own rests on (step 8)*,
probe 2; a probe of that walk is in `PLAN.md`, step 8). It would not help a merge base inside a
bors batch, which has no archives either (`PLAN.md`, step 1).

## Module names in Lake's uploaded mappings

**What:** `lake build -o` writes a line for each module: its input hash and its archive
(`trackOutputsIfEnabled`, `Lake/Build/Module.lean`, v4.37.0-rc2). `lake cache put` uploads that
file as the revision's mappings. With the module's name on each line too, the mappings would
list the revision's build by module: each module's archive, by name.

**Why:** a PR's run could then read the base's archive for each module by name, compare it with
the head's, and fetch only those that differ, as *Master's index* would let it for Mathlib.
Without names, a line is found only by computing the base's input hashes. That means a walk up
the base's import graph, which `lake build` does by fetching each import's outputs first
(FINDINGS.md, *What a repository of its own rests on (step 8)*, probe 2), and which the tool
could do only by copying Lake's computation or by replacing one of its facets (`PLAN.md`, step
8, the future probe). An archive holds the module's other outputs too, so one can differ where
the olean files do not, and that module is fetched for nothing.

**Without it:** for Mathlib, the base from Cache's archives (*Master's index*); elsewhere, from a
build of the base (`PLAN.md`, step 8, 4).

**Where:** Lake, in the file `lake build -o` writes: a change for Lean's maintainers; no
approach to them is recorded. A line is a JSON array, and Lake reads only its first two elements
(`parseCacheEntry`, `Lake/Config/Cache.lean`), so a third, the name, would not break older
Lakes.

**To know:** it serves only a project whose master's CI uploads to a Lake cache service of its
own. Nobody does for Mathlib (*Master's index*), and Reservoir takes no uploads (probe 2, as
above).
