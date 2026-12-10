# The Lean tool: how it works

How `apidiff` works, as built through step 2 of `PLAN.md`, and how the features of step 4 are
to extend it. The code is in its own repository, `leanprover-community/apidiff` (`../apidiff`),
and its `README.md` there has the commands, the build and the modules: this file does not repeat
them. The evidence for each choice is in `FINDINGS.md`, *Phase 3*. How the prototype works,
which the features port, is in `DESIGN.md`.

## In short

* **Three stages.** Reading both sides, then the analysis, which writes the delta, then the
  rendering, which reads the delta and nothing else.
* **Both sides in one process.** The head's environment comes from its build. The base view is
  the base's environment, imported from the head's build and the base's own files for the
  modules whose olean files differ.
* **No dump files.** The features query the two environments, so the same code reads both
  sides, and no field can be read differently on the two.
* **The analysis is Explain, then Compare.** Explain links base names to head names; Compare
  runs on the links, one feature at a time. A feature is the unit of code: one Lean module.
* **The rendering is trusted code run on untrusted data**, in a binary that imports only `Init`
  and `Std`.

## Where it runs

### mathlib4's CI today

* **`post_steps`** ("Post-Build Step" in mathlib4's `build_template.yml`) runs after the build
  and the cache upload, on a GitHub-hosted runner (4 cores, 16 GB) with a 30-minute timeout and
  `contents: read`. It checks the PR out and fetches its oleans with `lake exe cache get`. It
  then runs master's dumper in the background, `dumpReasonableDecls.lean --out-dir`, beside its
  other checks, and uploads the directory as the `import-graph` artifact (`api.jsonl` and
  `imports.json`), kept 90 days for master and 7 otherwise.
* **The posting workflow**, `decls-diff.yml`, is triggered by `workflow_run` when the CI
  workflow completes. It has no toolchain. It downloads the PR's artifact and the merge base's
  from an earlier master run, runs `declsDiff.py` through the `decls-diff` action, and patches
  the PR-summary comment with `updateDeclsDiffSection.py`. It fires once, when the whole CI
  workflow has finished, so the section arrives when CI does. The regex diff that
  `PR_summary.yml` posts at once comes first.
* **The pin.** mathlib4 pins mathlib-ci by commit (`get-mathlib-ci`), and
  `update_dependencies.yml` moves the pin to mathlib-ci's `HEAD` by itself. So nothing mathlib4
  calls by name can be deleted here until mathlib4 has stopped calling it.

### The tool in it

* **In `post_steps`**, after the head's `cache get`: select, fetch, import both sides, analyse,
  and write the delta into the artifact. The time that matters is past `post_steps`'s slack: its
  other checks take 67–95 s, and in 12 master runs it ended between 112 s before and 30 s after
  "Test and lint" (FINDINGS.md, *Where the dump's time lands in CI*). The P4 checker's narrow
  and wide cases fit inside it; every module selected would add up to about 2.7 minutes
  (FINDINGS.md, *Cost on hosted runners (P4)*). The tool's own time there is measured with the
  wiring.
* **In the posting workflow**, `apidiff-render` renders the delta, downloaded as a release
  asset or built from the pinned source (`PLAN.md`, step 0).
* **Locally**, `apidiff run` in a project checkout, with the base from Cache or from a build
  directory, prints text.

**Trust.** `post_steps` runs PR code: it imports the PR's oleans, and a PR can change the tactic
modules the tool's own imports would run. So the delta is untrusted, as the dump is today; a PR
can already forge its dump. The posting workflow edits the comment, so it renders with
mathlib-ci's code, from structured data, escaping every string. Rendering in `post_steps` would
hand the trusted workflow PR-controlled Markdown to sanitise.

**The delta crosses two workflows**, which can pin different mathlib-ci commits, so a change to
its schema has to be one that both the writer and the reader of the day can handle. That is why
it is versioned.

## Reading both sides

* **The index** (`ApiDiff/Index.lean`): a header with the toolchain and each dependency's
  revision, then a line per module with its archive's name and the Lake hashes of its
  `.olean`, `.olean.server` and `.olean.private`. `apidiff index` writes it from a built
  checkout and `cache lookup`'s output; for Mathlib that is 8,726 modules and 949 KB. One for
  each master commit is an idea (`IDEAS.md`, *Master's index*). It must list the roots' own modules, `Mathlib` from `Mathlib.lean`:
  without them the base view imports the head's `Mathlib.olean`, and with it the head's list of
  modules (FINDINGS.md, *The base without an index (step 2, its PR)*).
* **Selection.** A base module is selected when any of its three files has another hash at the
  head, or the head lacks it. All three, because docstrings, module docstrings and declaration
  ranges are in `.olean.server` only, and `meta` markers in `.olean.private` only (FINDINGS.md,
  *Which olean files to hash (P2)*), and because one module's files from two commits do not fit
  together. Selecting by `.olean.server` takes in every module where a line moved: #46196 has 16
  public `.olean`s that differ and 873 modules selected, 68 MB of archives.
* **Fetching.** The selected archives come from `MATHLIB_CACHE_DIR` where they are there, and
  otherwise in one `curl` from the profile's `[cache] url`, into the work directory, never into
  `MATHLIB_CACHE_DIR`. The toolchain's own `leantar` unpacks them (the one in `~/.cache/mathlib`
  cannot read them). Each unpacked file is hashed as Lake hashes it and checked against the
  index, which catches a stale index or a wrong archive before the import.
* **What stops a run**, before anything is fetched: a base built with another toolchain, which
  the head's Lean cannot read (`PLAN.md`, step 6), or with a dependency at another revision,
  since the index lists only the project's own modules and the base view would read the head's
  copy.
* **A base from a build directory** (`--base-dir`) serves a base that Cache does not have, such
  as a local branch, and the tests.
* **A base from a commit** (`ApiDiff/Commit.lean`), with no index: `run --base-commit REV`
  alone. It computes Cache's archive name for each module on both sides, as
  `Cache/Hashing.lean` does: the base's own sources read from REV's tree with `git cat-file
  --batch`, the head's from the checkout, and the dependencies' from `LEAN_SRC_PATH`. Where a
  module's archive has the same name on both sides and the head has its build, the head's
  hashes stand in for the base's. Every other archive is fetched, unpacked 512 at a time and
  hashed, and only the modules whose files differ from the head's stay unpacked. The index that
  results is what `apidiff index` writes, roots included, and `run` goes on from it.
  * `cache lookup` cannot name the base's archives: it reads each one's comment with
    `leantar`, so they must already be in Cache's directory.
  * The copy of Cache's hashing holds two of Cache's constants, its generation and the packages
    it hashes. Cache has hashed this way since mathlib4 #25639 (2025-06). If it changes, the
    base's archives are not found and the run stops.
  * Its cost is the fetching: a change low in the import graph renames every archive
    downstream, and each is fetched to learn whether its files changed.
* **The two imports.** The head is imported from its build, then the base view, with the base's
  files of the selected modules passed to `importModules` as `arts`. Both at the private level,
  which gives each constant's kind as declared (the public `.olean` exports a theorem as an
  axiom), and with `loadExts := false`, so that no extension's import hook runs over the base's
  entries with the head's code. A feature loads only the extensions it reads, through the
  `load` that it registers for each (`Ext`), as names loads the matchers for `rs`. Each side is read straight after its own import: read after the base
  view's import, the head's pages had been paged out, and its read took 37 s against under 1 s.
* **Which declarations count** is the dumper's rule: reasonable (`isReasonable`) and under the
  profile's roots. Names are strings, as `Name.toString` writes them, and are sorted as
  strings, as the Python sorts them; `Name`'s own order differs.
* **Only the selected modules' declarations are compared**, with those of any module one side
  lacks: a module whose three files have the same hashes is the same bytes on both sides. Every
  declaration is still counted. The risk is a fact about a declaration that depends on another
  module; `--all-modules` compares everything, and the checks run both ways.
* **Whether a module's file is in the PR's diff** comes from the diff's list of files, given or
  read from git. The dumper hashed each side's source file (`src`), but the base view's source
  files are the head's.
* **The guard**, for a feature that decodes the base's extension entries with the head's types.
  Lean's own extensions' types are fixed by the toolchain; Batteries' aliases and Mathlib's
  translations can change in a PR, as #44270 changed `TranslationInfo`. `oleancheck --guard`
  compares the entry type, and the inductive types its constructors' fields mention, with the
  base's; where any differs, the extension's entries are compared as bytes only, which says
  which modules' entries changed and no more. By module rather than by type, it fired falsely
  on #46196. Not in the tool yet: it comes with translations (FINDINGS.md, *The guard (P5)*).

## The analysis

The engine (`ApiDiff/Engine.lean`) and names (`ApiDiff/Features/Names.lean`) are the Python
core's (`api-fingerprint/core`), ported step for step. The rest of this section is the design
the other features fill in.

### What it works on

* **Each side's facts**, which `Side.read` reads from the environment: the kind from the
  `ConstantInfo`, the module from the module index, the line from `findDeclarationRanges?`,
  and whether the name is reserved, from `isReservedName`. It keeps them in a `Decl` for each
  compared declaration. The other features' facts are to keep their own Lean types, as
  statements will need for its terms. Where a feature keeps them is decided with deprecations'
  port (`PLAN.md`, step 4).
* **Fields.** A feature registers each fact as a `Field` (`ApiDiff/Sides.lean`): its key, such
  as `k`, `m`, `rs` or `l`, as the dump's keys were; the extensions it depends on; whether it is
  a location; and how to compare it, clear it and print it. `Field` takes the type of the record
  that the fact is kept in. The core keeps facts only in `Decl` so far, so every field is a
  `Field Decl`. One feature registers each extension as an `Ext`, with how to load it and count
  its entries, and a field of any feature can depend on it. `gate` compares a field only if
  each extension it depends on has entries on both sides. Otherwise `gate` clears the field on
  both sides, as the dumper left a field out after a toolchain bump. The delta lists the fields
  compared, and `analyse` works out the coverage from them.
* **The pool.** The removed and added declarations, and the removed and added modules, that no
  step has explained yet. A step that explains a name claims it: the name leaves the pool, and
  the step is recorded.
* **Links**, each from a base name to a head name, with a kind. A link follows the name, the
  meaning, or both:

  | kind | base | head | made by |
  |---|---|---|---|
  | `same` | `foo` | `foo` | prepare |
  | `deprecated` | `foo` | `foo`, now deprecated, and its target `bar` | deprecations |
  | `dep-renamed` | an old deprecated alias | the new deprecated name it became | deprecations |
  | `renamed`, `inst-renamed`, `inst-named`, `dep-misnamed` | `foo` | `bar` | statements |
  | `meaning-moved` | `foo` as it was | a new name that states what `foo` did | statements |

  Some names are explained alone, such as a deprecated name removed (`dep-removed`) or a name
  realised on demand (`aux`): claimed with an item and no link. What is left at the end is gone
  or new.
* **Relations**, within one side: a sub-declaration belongs to its parent (`Foo.mk` to `Foo`);
  Lean made a name for a type (`Foo.rec`); a translation is a copy of its source (`x`). They
  carry names along when their parent is claimed, and fold items under the parent's item.
* **Items:** a class, a name, structured data, findings (codes with data, such as
  `attrs-not-carried {target, attrs}`), refs, children (what was folded under it), and the step
  that made it. An item holds no sentences.
* **Facts between steps.** A fact one step leaves for a later one belongs to the feature that
  writes it. In the Lean engine a feature is a value made for each run, holding its own state,
  and a feature that reads another's facts takes that feature as an argument, so the type
  checker orders them.

### The phases

1. **Prepare.** Split names into removed, added and kept, for declarations and modules; link
   every kept name `same`; set aside what Lean made for a type whose kind changed.
2. **Explain**, in four slots, the only order between features:
   * **`aux`**: removed names realised on demand;
   * **`deprecations`**: new deprecations, which replace a kept name's `same` link with a
     `deprecated` one and claim its new target with the target's relations; deprecated aliases
     renamed; deprecated names removed and deprecated modules deleted; and statements' hook,
     which finds the new name that states the old statement;
   * **`pairing`** (statements): renames by statement, and names whose meaning moved;
   * **`leftovers`**: what is left becomes `removed`, `added` or `mod-removed`, after the
     classifiers registered for it (attributes' makes a removed instance listed and not
     flagged; deprecations' makes a new name already deprecated `added-deprecated`); an added
     name realised on demand becomes `aux`; sub-declarations go under their parent.
3. **Compare.** Each comparer runs on the links of the kinds it names; on a `same` link only
   where the two sides' facts differ, adding items of its own classes; on any other kind,
   adding findings to the link's item.
4. **Rollup.** A new module made of moved declarations is `mod-split`, otherwise `mod-added`.
5. **Annotate.** Findings and data added to items that exist: namespace slips and misnamed
   aliases (deprecations); "its translation got a deprecation", "its source lost the
   attribute" and "generated from" (translations).
6. **Fold.** An item goes under its parent's item, for each relation that folds, when the
   class's fold key matches and neither item has findings; chains fold to the root, cycles not
   at all. Then the custom folders: `dsimp` lemmas under the definition they are named after
   (attributes), a structure's fields (statements).
7. **Summarise.** The counts, the shape, and the coverage: for each `[coverage]` entry, whether
   its fields were compared, less any a feature reports it could not vouch for. The profile's
   policy gives each finding a severity.

### What a feature registers

| kind | what it is |
|---|---|
| field | its key; the extensions it depends on, for the gate; whether it is a location; how to compare it, clear it to its empty value, and print it for `explain` (**built**) |
| extension | its name, and how to load it and count its entries (**built**) |
| class | its key; its headings, including the one used when a field it needs is not compared; count words; shape component; fold key; section style |
| claimer | claims names in a slot, and makes links and items |
| hook | an extension point the feature owns, which others plug into |
| classifier | how a leftover name is listed |
| comparer | the fields it reads, and the kinds of link it runs on |
| relation | how a name belongs to another on the same side, and whether that carries, folds, or both |
| annotator, folder | add to items that exist; regroup them |
| shape rule, coverage gap | how components combine; what could not be compared |

### Rules that keep it readable

1. Only claimers, and the hooks they run, take names, and only in Explain.
2. The order between features is the slot order. Inside a slot, the feature that owns it orders
   its own steps.
3. Each step names the fields it needs, and is skipped without them.
4. The analysis writes no sentence and never reads a severity. A finding is a fact: a `since`
   date long before the PR is `since-before-pr {days}`, and the threshold is the profile's.
5. Names run in sorted order and features in the profile's order, so the same two sides always
   give the same delta.
6. Every link and item says which step made it, so `apidiff explain NAME` is a lookup.
7. A step reads only the facts of names that changed and of names it looks up, such as a
   target or a source.

### A worked example

A PR renames `foo` to `bar` and leaves `@[deprecated] alias foo := bar`. `to_additive` does the
same for `foo_add` and `bar_add`. `bar` lacks the `@[simp]` that `foo` had.

1. **Prepare:** `foo` and `foo_add` are kept and linked `same`; `bar` and `bar_add` are added.
2. **The `deprecations` slot:** `foo` is newly deprecated. Its `same` link becomes `deprecated`
   with target `bar`, with an item whose data has `target_is: "new"`. Claiming `bar` also
   claims `bar_add`, its copy by `x`. Statements' hook finds that `foo` still states its old
   statement. `foo_add` goes the same way.
3. **`pairing` and `leftovers`:** the pool is empty.
4. **Compare:** on `foo`'s `deprecated` link, attributes finds `simp` on neither `bar` nor the
   alias, and adds `attrs-not-carried {bar, [simp]}`.
5. **Summarise:** the shape is "deprecations", and the profile makes `attrs-not-carried` a
   warning.
6. **Rendering:** "attributes not carried over to `bar`: simp", in the warning box.

### The features

| feature | fields | what it registers |
|---|---|---|
| names (**built**) | `n`, `k`, `m`, `l`, `rs` | prepare; the `aux` and `leftovers` slots; the sub-declaration and made-by-Lean relations; the kind and move comparers; the rollup; the shape. Classes `removed`, `added`, `aux`, `moved`, `kind`, `mod-removed`, `mod-added`, `mod-split` |
| deprecations | `dep`, `al`, `dm`, `imp` | the `deprecations` slot; the hook for the old statement; the `added-deprecated` classifier; comparers for `dep`, `al` and `dm` on `same` links; namespace slips and misnamed aliases; the `routine` flag on a plain rename. Classes `deprecated`, `added-deprecated`, `dep-renamed`, `dep-removed`, `dep-retargeted`, `alias-retargeted`, `undeprecated`, `mod-deprecated`, `mod-dep-removed` |
| statements | the checker's facts (`PLAN.md`, *Decisions*) | the `pairing` slot; its hook in the `deprecations` slot; comparers for statements, universes, bodies and proofs, on `same` and `deprecated` links; the structure-field folder; the coverage gaps. Classes `renamed`, `inst-renamed`, `inst-named`, `dep-misnamed`, `statement`, `permuted`, `reordered`, `univ-changed`, `univ-reordered`, `noise-stmt`, `value`, `proof`; the "with diffs" style |
| attributes | `a` | the comparer, on `same` and `deprecated` links; the instance classifier; the `dsimp` folder; the `dsimp-lost` finding. Class `attrs`; the "grouped by note" style |
| docs | `d`, `md` | comparers, on `same` and `deprecated` links; the `docstring-lost` finding. Classes `doc`, `mod-doc` |
| modifiers | `p`, `mt` | the comparer, on `same` and `deprecated` links. Classes `visibility`, `meta` |
| generated | `g` | the comparer. Classes `now-generated`, `now-hand-written` |
| translations (Mathlib) | `x` | the copy relation; annotators on removals and additions; the rule that a de-duplication takes in binder permutations and universe reorders; the copies decoration |

The statements classes are the prototype's, from its tiers. With the checker's facts in place of
hashes and pretty-printed types, which classes it keeps is for that PR to settle.

### Where the earlier code goes

Each feature reads the environment as #99's dumper did, and classifies as #101's comparator and
the prototype's `compareApi.py` (marked †) do. Their code is the reference for each port.

From #99's `dumpReasonableDecls.lean` (`6d4d41a`) and 2b's `ApiHasher.lean` (`0d29ef5`):

| earlier | in the tool |
|---|---|
| `isReasonable`, `sourceModule?`, `underAnyRoot`, `inAnyRoot`, `reasonableDecls`; the gate (`fieldsFedBy`) | the core (**built**) |
| `declKind`; `m`; `l` (`findDeclarationRanges?`); `rs` (`isReservedName`, the matchers' `loadExt`) | names (**built**) |
| the docstring hash for `d`; `md`; `isAliasDocstring` | docs |
| `EntryIndex`, `SimpNames`, `entryAttrs`, `loadExt`, `globalEntries` | attributes |
| `isProtected`, `isMarkedMeta` | modifiers |
| `ownerType?`, `generatedByRange?`, `generatedHeuristic` | generated |
| `deprecationJson?`; `dm`, `imp`; `aliasJson?` | deprecations |
| `translationSources` and its `to_dual` order guard, which needs `generatedByRange?` | translations |
| `ApiHasher.lean`: `t`, `te`, `v`, `nu`, `uo`, `canonicalArgOrders` | statements, with the P1 checker's `OleanCheck.lean`; what each choice becomes is `PLAN.md`'s open question |

From #101's `compareApi.py` (`86396cc`) and the prototype's (†):

| earlier | in the tool |
|---|---|
| `kinds_changed`, `made_for`, `ancestor_in`, `removals`, `additions`, `kind_change`, the `rs` half of `explained_removals` | names (**built**), with the classifiers and annotators below |
| `new_deprecations`, `new_deprecation`, `points_at`, `dep_target`, `check_since`, `pair_renamed_deprecations`, the `dep` half of `explained_removals`, `deprecation_changes`, `namespace_slips`, † `misnamed_aliases` | deprecations |
| `new_deprecation`'s checks of attributes and docstrings carried over, and of `protected` | attributes, docs and modifiers: comparers on `deprecated` links; the words are the phrasebook's |
| `other_fields` | attributes (`a`), docs (`d`), generated (`g`), modifiers (`p`, `mt`) |
| `modules` | deprecations (`dm`), docs (`md`), names (`mod-removed`; the rollup) |
| `fold_dsimp_gains` | attributes: a custom folder |
| `fold_copies` | the fold engine, with translations' copy relation |
| `describe_attrs`, `KIND_WORDS`, `ALIAS_ARROWS`, `DSIMP_GAINED`, `DSIMP_LOST`, `DSIMP_LOST_WARNING` | the phrasebook |
| † the tiers (`statement_tier`, `classify_statement`, `binder_permutation`, `telescope`, `binder_reorder`, `universe_reorder`, …), † `statement_change`, `body_and_proof` | statements: comparers, now on the checker's facts |
| † `check_old_statement` | statements: its hook in the `deprecations` slot, and a comparer on `deprecated` links |
| † `changed_statements`, `renames`, `shuffled_renames`, `renames_aliased_elsewhere` | statements: the `pairing` slot |
| † `fold_made_for_fields` | statements: a custom folder |
| † `headline`, `not_compared`, `since_range`, `folded_counts`, `COUNT_WORDS` | the summary, and the phrasebook's headlines |
| † `dedup_verdict`, `--expect` | not ported: phase 1's exit status |

From the prototype's `renderDelta.py`, what the renderer does not have yet: `note_groups` and
`note_section` (the grouped-by-note style, with attributes); `statement_lines`, `line_diff`,
`statement_diff` and `wants_diff` (the with-diffs style, with statements); `routine` and
`PLAIN_RENAME` (deprecations' `routine` flag).

## The delta

Schema 1 is the Python core's. The tool writes it as Python's `json.dumps(indent=1,
ensure_ascii=False)` does, so that the two engines' deltas compare as bytes. The order of
classes is the order of an object's keys, which `Lean.Json` does not keep, so the renderer has
its own JSON reader; an array would be sturdier, in a later schema. `dropped` is always empty,
since there are no dump files. A sketch, with a deprecation:

```json
{
  "schema": 1,
  "fields": ["a", "d", "dep", "k", "m", "n"],
  "coverage": [{"what": "names", "compared": true},
               {"what": "statements", "compared": false},
               {"what": "theorem proofs", "compared": false, "api": false}],
  "shape": ["deprecations"],
  "counts": {"base": 362288, "head": 362290, "removed": 0, "added": 2},
  "classes": {"deprecated": {"title": "newly deprecated", "component": "deprecations",
                             "style": "diffs", "count": ["deprecation", "deprecations"]}},
  "links": [{"kind": "deprecated", "base": "foo", "head": "foo", "target": "bar",
             "by": "deprecations.new_deprecations"}],
  "items": [{"cls": "deprecated", "name": "foo",
             "data": {"target": "bar", "target_is": "new", "alias": "plain",
                      "since": "2026-11-19"},
             "findings": [{"code": "attrs-not-carried", "severity": "warn",
                           "target": "bar", "attrs": ["simp"]}],
             "refs": ["bar"], "children": {}, "by": "deprecations.new_deprecations"}],
  "context": {"locations": {"foo": {"m": "Mathlib.Foo", "l": 12, "side": "head"}},
              "modules": {"Mathlib.Foo": {"side": "both", "changed": true}},
              "renamed": {},
              "statements": {}}
}
```

Names and data are the environments' own strings, for the renderer to escape. `statements`, the
statements to show as diffs, comes with that feature.

## The rendering

* **It reads the delta and nothing else**, so nothing it shows can come from elsewhere. Its
  settings describe the comment, and GitHub's limit of 65,536 characters, not the project, so
  they are its options rather than the profile's: at most 40 items per class, 10 statement
  diffs and a 30,000-character section by default, with links into a PR's Files changed tab or
  a commit's page.
* **It reads the delta as untrusted.** JSON exactly as RFC 8259 has it, every byte through a
  bounds check; the delta read strictly, a missing key or a value of the wrong type stopping
  it with the key's name; every string escaped in Markdown, class titles and count words
  included; control characters other than tab and newline printed as U+FFFD in text.
* **It imports only `Init` and `Std`.** An executable links its whole import closure: with
  `Lean.Data.Json` the binary was 116–137 MB, against 3.3 MB on macOS and 7.1 MB on Linux. So it
  does three things itself: JSON in order, Python's Unicode `\s` and `\w` (approximated), and
  SHA-256 for GitHub's `#diff-…` anchors.
* **Section styles:** a list, grouped by module when it spans several (the default); by module
  pair (`moved`); collapsed under "not counted as changes" (`aux` and the like). Grouped by note
  (`attrs`) and with statement diffs (`statement`, `univ-changed`, `deprecated`) come with their
  features, as do the decorations for copies, `dsimp` lemmas and what Lean made.
* **The phrasebook writes every sentence**, from a class's data and a finding's code and data,
  the headline and the warning box included. A new class gets a plain default until its own
  sentences are written.

## The profile

`profiles/mathlib.toml`, read with Lake's TOML parser; an unknown key is an error. It names the
roots, the features in the order their steps run, Cache's URL, what a headline vouches for
(`[coverage]`, with the fields each entry needs), and what each finding weighs (`[policy]`:
ignore, note, warn or error; a finding not named is a note). A project other than Mathlib, with
no `to_additive` or Batteries, would leave translations out.

## How it is checked

* **Each port against the Python core, byte for byte**: `leanRenderCheck.py` for the renderer,
  `leanSidesCheck.py` for reading both sides, `leanEngineCheck.py` for the analysis
  (`DEVELOPING.md`, *Checks*). Each runs on small projects built from source, which reach the
  cases no recording does, and on recordings, on the selected modules and on every module.
* **`lake test`** renders the deltas in `test/render/`.
* **Planned:** unit tests that build small base and head modules from source at the current
  toolchain, as `entriesCheck/` does, so that no olean is committed; and a corpus of master
  commits, each with its parent and its expected delta, run again from the cache by a scheduled
  job at each commit's toolchain. Until the port is complete, the Python core, #101's branch and
  the prototype are the reference for each feature.
