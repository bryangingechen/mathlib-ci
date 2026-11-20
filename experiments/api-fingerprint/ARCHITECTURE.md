# API fingerprints: the architecture plan

**Status, 2026-11-19: proposed, not built.** This is the architecture that steps 2 to 5 are to
be rebuilt on. It comes from a discussion of #99 with its reviewer, and with the user, on
2026-11-18 and 11-19. Where it differs from `CI_INTEGRATION.md`, it replaces that file's
*What ships* and step 2's *The PRs, in order*. The pipeline, *Cost*, *Decisions* and step 1
there still hold.

The user agreed to the broad shape: three stages, a file per process, the feature as the unit
of code, and analysis as Explain then Compare. What is marked **proposed** is still for the
user to confirm. The user is happy to have mathlib-ci #99 and #101 closed or reworked
completely, if that makes the final architecture easier to understand (2026-11-19).

Where the work stands is in `STATUS.md`. *Starting the implementation*, at the end, is the
handoff to the session that builds this.

## In short

* **Three stages, with two file formats between them.** The dump is Lean, run in mathlib4's
  `post_steps`. Analysis and rendering are Python, run in the trusted comparison workflow. The
  stages meet only in the dump files and in the delta, both versioned, so each stage can
  change without the others.
* **A file per process, joined by name.** For Mathlib that is two processes, run at once: a
  compiled core that imports only `Lean`, and a `lean --run` script for what needs Mathlib's
  and Batteries' own extensions. It is not a file per field, which costs up to 8 times the
  read for nothing (`FINDINGS.md`, *Fields spread over several files*).
* **Analysis is Explain, then Compare.**
  * Explain matches base names to head names: the same, renamed, deprecated in favour of
    another, gone, new. Its steps run in a fixed order, and nearly all the judgement is
    there. Its output is a set of links.
  * Compare runs on each link, one feature's fields at a time, in any order.
* **Rendering reads the delta and nothing else.** It is a small library of section styles and
  decorations, and every sentence comes from a phrasebook. The analysis writes no prose.
* **A feature is the unit of code.** A feature is its fields, its comparisons, its classes
  and its parts of Explain. Each feature is a Lean module and a Python module of the same
  name, and each PR of the rework is one feature.

## Why

What the code as of #99, 2b and #101 makes hard:

* **One field's code is spread out.** Adding `mt` touched eight places, in three files, two
  languages and two PRs (`6d4d41a`, `02b34c0`):
  * in the dumper, its field table, `apiFields` and `declRow`;
  * in the reader, `apiDump.EMPTY`;
  * in the comparator, `_CHECKS`, `CLASSES`, `COMPONENTS` and `other_fields`.

  That was before any rendering.
* **The comparator writes prose and applies policy.** `note` and `warn` are sentences built in
  the passes (`describe_attrs`, `KIND_WORDS`, `STALE_SINCE_DAYS`). A new output, or a project
  with another deprecation policy, means editing the comparator.
* **The renderer reads the dumps.** `renderDelta.py` reads raw rows for `m`, `l`, `src` and
  `s`. It also parses the comparator's sentences: `routine` matches `PLAIN_RENAME` against a
  note, and `heading` strips tier labels with `TIER_LABEL`.
* **The passes share state that nothing declares.** One pass fills `Work`'s `accounted`,
  `unexplained`, `unmatched`, `moved_to` and `took_over`, a later one reads them, and the order
  between them is kept by hand.
* **Mathlib-specific code is in the core.** Only three things need more than `import Lean`:
  * `x`, which reads `Mathlib.Tactic.ToDual` and `ToAdditive`;
  * `al`, and the filter that keeps `alias`'s generated docstrings out of `d`, which read
    `Batteries.Tactic.Alias`;
  * `imports.json`, which reads `ImportGraph`.

What is wanted (the user, 2026-11-18): configurable and extensible, so that projects other
than Mathlib can use it, and runnable locally as a tool.

## Dump

### Processes and files

| process | how it runs | imports | writes |
|---|---|---|---|
| core | a compiled executable, from a Lake package with no dependencies, as `apiHasher` is (`FINDINGS.md`, *The hasher as an executable*) | `Lean` | `api.jsonl`: every Lean-core field, the hashes included |
| project (Mathlib) | `lake env lean --run`, one file, as `dumpReasonableDecls.lean` runs today | `Mathlib.Tactic.ToDual`, `ToAdditive`, `Batteries.Tactic.Alias`, `ImportGraph` | `api.mathlib.jsonl`: `x`, `al`, `dg`; and `imports.json` |
| later: `--pp` (step 3) | `lean --run` with `loadExts := true` | as `apiFingerprint.lean --pp` | `s` |
| later: `semhash` (step 4) | its own Lake package, which requires `semantic_hash` | | `st`, `pi`, `pf` |

* **Every file has its own header and rows.** The header is `{"schema": 1, "fields": {…}}`,
  and each row is keyed by `n` or `mod`. Only `api.jsonl` must have a row for every
  declaration; the other files may leave out a row with nothing in it. The reader merges the
  files by key. A file with a name that `api.jsonl` lacks is unusable, and is handled as in
  the next point.
* **A missing or unusable file other than `api.jsonl` drops its fields.** It works as an
  extension read as empty does today: the file's fields are left out of the comparison, and
  the step summary says so. So a Mathlib change that breaks the project script costs `x` and
  `al`, not the whole dump. A missing or unusable `api.jsonl` is an error, as now.
* **Each process gates its own fields.** `fieldsFedBy`'s rule leaves a field out of the header
  when an extension it reads is empty. That rule moves into each process, for the extensions
  that process reads.
* **The processes run at once.** On hosted runners, the hasher and the dumper run at once took
  28–42 s, which is 2a's time. One after the other they took 44–63 s (`FINDINGS.md`, *The
  hasher as an executable*). The probe measured 2a's fields split this way: the core alone
  took 11–14 s, and the two at once 20–26 s, against 26–36 s for #99's dumper (*The probe
  that decides the Lean layout*).
* **Files follow processes, not features.** A feature's fields can come from two processes:
  * deprecations' `dep` comes from the core, and its `al` from the project script;
  * an attribute that Mathlib registers, such as `fun_prop` or `gcongr` (`STATUS.md`,
    item 5), would be read by the project script, under the attributes feature.

### Which process reads each field

| feature | core | project script |
|---|---|---|
| names | `n`, `k`, `m`, `l`, `rs`; `mod`, `src` | |
| deprecations | `dep`; `dm`, `imp` | `al` |
| attributes | `a` | later, attributes Mathlib registers |
| docs | `d`; `md` | `dg` |
| modifiers | `p`, `mt` | |
| generated | `g` | |
| translations | | `x` |
| statements | `t`, `te`, `v`, `nu`, `uo` | |

**`d` and `alias` docstrings. Decided** (the user, 2026-11-19):
* The core cannot read Batteries' alias registry, so it hashes every docstring.
* The project script writes `dg`, true where the docstring is the one `alias` generates
  (`isAliasDocstring`).
* Docs compares `d` only where `dg` is also compared, and reads `d` as empty where `dg` is
  true. That is what `d` means today.
* `d` goes to version 2, since its values change.

### One entry point

**Decided** (the user, 2026-11-19): mathlib-ci owns one script, `dump.sh OUT_DIR ROOT…`, that
does the whole dump:
1. builds the core with `lake --dir`, which takes 2.2 s, or 0.14 s when already built;
2. starts both processes and waits for them;
3. checks what they wrote.

mathlib4's `build_template.yml` calls it once, in place of `lean --run
dumpReasonableDecls.lean`, and every later change to the dump is then a pin move. `--out-dir`
already uploads whatever the directory holds.

The alternative was for the project script to start the core itself. That keeps today's
command and needs no mathlib4 change, at the cost of a Lean script that builds and spawns a
process.

### What stays compatible

* **`api.jsonl` stays the file `declsDiff.py` reads,** at schema 1, with `n` and `mod` at
  version 1 (`apiDump.KEYS`). Master's artifacts are compared for 90 days. So the reader goes
  on reading step 1's `api.jsonl`, and also `decls.txt` until step 5's condition holds
  (`CI_INTEGRATION.md`, *Step 5*).
* **The reason the Lean files have no Lake project still holds.** That decision
  (`CI_INTEGRATION.md`, *Decisions*) was so as not to pin a second Mathlib. The core package
  requires nothing, as `apiHasher` does, and the project script stays one file with no Lake
  project.
* **The dump is still untrusted,** and where it is rendered does not change (*Why Lean and
  Python stay separate*).

### The probe that decides the Lean layout

The hasher reads only types and values. Nobody has checked whether a compiled executable reads
the Lean-core extensions' entries as `lean --run` does, with `loadExts := false`. Those
entries are:
* the simp sets, `norm_cast` and `push_cast`;
* instances, `ext`, reducibility and `defeq`;
* `@[deprecated]`, matchers and declaration ranges;
* docstrings, `deprecated_module` and `meta`.

Lean's own extensions register when the executable starts, so it should work. But
`isReservedName`, for one, depends on predicates registered at initialisation. A second
question is whether a `lean --run` script can import the core package's modules. *Starting
the implementation* has the steps.

If the compiled read fails, the fallback is to dump the core fields from the `lean --run`
script and compile only the hashes, as 2b already does. The files stay the same.

**Run 2026-11-19: both hold, on 14 small roots and on all of `Mathlib`** (`FINDINGS.md`, *The
core compiled, and a project script that imports it*; `coreProbe/`):
* The core's executable and a project script that imports its module together wrote #99's
  dump, row for row, once merged by name with `d` read as empty where `dg` is true.
* Every field was exercised, `rs` included.
* On hosted runners, the two at once took 20–26 s, against 26–36 s for #99's dumper. The
  project script is the slower of the two; the core alone took 11–14 s.

So the core fields run compiled, and the project script shares the package's framework.

## Analysis

### What it works on

* **Rows.** The reader checks each value against its field's spec (key, version, empty value,
  check). It keeps only the fields both sides list at the same version. A field not compared
  reads as empty on both sides, so comparing it finds nothing. `l` and `src` are kept aside as
  locations.
* **The pool.** These are the removed and added declarations, and the removed and added
  modules, that no step has explained yet. A step that explains a name claims it: the name
  leaves the pool, and the step is recorded.
* **Links.** Each link goes from a base name to a head name and has a kind. A link follows the
  name, the meaning, or both:

  | kind | base | head | made by | today |
  |---|---|---|---|---|
  | `same` | `foo` | `foo` | prepare | a surviving name |
  | `deprecated` | `foo` | `foo`, now deprecated, and its target `bar` | deprecations | `new_deprecations` |
  | `dep-renamed` | an old deprecated alias | the new deprecated name it became | deprecations | `pair_renamed_deprecations` |
  | `renamed`, `inst-renamed`, `inst-named`, `dep-misnamed` | `foo` | `bar` | statements | `renames`, `shuffled_renames`, `renames_aliased_elsewhere` |
  | `meaning-moved` | `foo` as it was | `s`, a new name that states what `foo` did | statements | `changed_statements`, `check_old_statement` |

  Some names are explained alone, such as a deprecated name removed (`dep-removed`) or a name
  realised on demand (`aux`). Such a name is claimed with an item and no link. What is left
  at the end is gone or new.
* **Relations.** These hold within one side:
  * a sub-declaration belongs to its parent (`Foo.mk` to `Foo`);
  * Lean made a name for a type (`Foo.rec`);
  * a translation is a copy of its source (`x`).

  Relations carry names along when their parent is claimed, and fold items under the
  parent's item. They are not links, because they match nothing across the two sides.
* **Items.** An item is `Item(cls, name, data, findings, refs, children, by)`:
  * `data` is structured and depends on the class: `{target, target_is, alias, since}` for
    `deprecated`;
  * `findings` are codes with data, such as `attrs-not-carried {target, attrs}`;
  * `children` holds what was folded under the item: copies, `dsimp` lemmas, what Lean made,
    sub-declarations;
  * `by` names the step that made it.

  An item holds no sentences.
* **Facts.** A fact is what one step leaves for a later one. Each belongs to the feature that
  writes it and is declared, so the core can check that it is written before it is read.

### The phases

1. **Prepare** (core).
   * Split names into removed, added and kept, for declarations and for modules.
   * Link every kept name `same`.
   * Set aside what Lean made for a type whose kind changed (`kinds_changed`).
2. **Explain.** Claimers run in four slots. The slots are the only order between features:
   * **`aux`** (core): removed names realised on demand.
   * **`deprecations`:**
     * new deprecations, which claim the kept name, replacing its `same` link with a
       `deprecated` one, and claim its new target with the target's relations;
     * deprecated aliases renamed;
     * deprecated names removed, and deprecated modules deleted;
     * statements' hook, which finds the new name that states the old statement and claims
       it.
   * **`pairing`** (statements): renames by statement, and names whose meaning moved. This
     slot needs `t`.
   * **`leftovers`** (core):
     * what is left becomes `removed`, `added` or `mod-removed`, after the classifiers
       registered for it. An added name realised on demand becomes `aux`. New modules are
       left for the rollup;
     * attributes' classifier makes a removed instance listed but not flagged;
     * deprecations' classifier makes a new name that is already deprecated
       `added-deprecated`;
     * sub-declarations go under their parent.
3. **Compare.** Each comparer runs on the links of the kinds it names.
   * On a `same` link it runs only where the rows differ outside the location fields. That is
     fewer names than today's loop over every surviving name.
   * On a `same` link it adds items of its own classes; on any other kind it adds findings to
     the link's item.
4. **Rollup** (core). A new module made of moved declarations becomes `mod-split`, and
   otherwise `mod-added`. This reads the `moved` and `added` items.
5. **Annotate.** Findings and data are added to items that already exist:
   * deprecations adds namespace slips and misnamed aliases;
   * on a removal, translations adds "its translation got a deprecation" and "its source lost
     the attribute";
   * on an addition, translations adds "generated from".
6. **Fold.**
   * For each relation that folds, an item goes under its parent's item when the class's fold
     key matches and neither item has findings. Chains fold to the root; cycles do not fold
     at all.
   * Then custom folders run: attributes puts `dsimp` lemmas under the definition they are
     named after, and statements folds a structure's fields.
7. **Summarise.**
   * The counts, the shape (components plus the features' shape rules), and the coverage:
     for each entry of the profile's `[coverage]`, whether its fields were compared, less any
     a feature reports it could not vouch for (statements' unplaced statements).
   * Then the profile's policy gives each finding a severity: `ignore`, `note`, `warn` or
     `error`.

### What a feature registers

| kind | what it is | an example today |
|---|---|---|
| field | key, version, empty value, value check, and which process dumps it | `_CHECKS`, `EMPTY` |
| class | key; its headings, including the one to use when a field it needs is not compared; count words; shape component; fold key; section style | `CLASSES`, `COUNT_WORDS`, `WITHOUT_T`, `Delta.title` |
| claimer | claims names in a slot, and makes links and items | `new_deprecations`, `renames` |
| hook | an extension point the feature owns, which others plug into | the search for the new name that states the old statement, inside new deprecations |
| classifier | how a leftover name is listed | the instances in `removals`, the deprecated names in `additions` |
| comparer | the fields it reads, and the kinds of link it runs on | `other_fields`, `deprecation_changes` |
| relation | how a name belongs to another on the same side, and whether that carries, folds, or both | `ancestor_in`, `made_for`, `x` |
| annotator, folder | add to items that exist; regroup them | `namespace_slips`; `fold_dsimp_gains` |
| shape rule, coverage gap | how components combine; what could not be compared | de-duplication takes in binder permutations; `not_compared` |

Sketches, not a settled API:

```python
# features/modifiers.py: a lane, and the check on a deprecated name
F = Feature("modifiers")
F.field("p", 1, empty=False, check=is_true)
F.field("mt", 1, empty=False, check=is_true)
F.cls("visibility", title="`protected` changed", component="visibility changes")
F.cls("meta", title="`meta` changed", component="`meta` changes")

@F.compare("p", "mt", links={"same", "deprecated"})
def modifiers(link, out):
    old, new = link.old, link.new
    if link.kind == "same":                 # called only when `p` or `mt` differs
        if old.p != new.p:   out.emit("visibility", now=new.p)
        if old.mt != new.mt: out.emit("meta", now=new.mt)
    elif old.p and not new.p:               # a deprecated name should stay as visible
        out.find("protected-dropped", alias=new.al)

# features/attributes.py: one comparison, on two kinds of link
@A.compare("a", links={"same", "deprecated"})
def attributes(link, out):
    if link.kind == "same":
        out.emit("attrs", before=link.old.a, after=link.new.a)
    elif link.new.al and link.new.al.k == "plain" and link.target_row:
        lost = set(link.old.a) - set(link.target_row.a) - set(link.new.a)
        if lost: out.find("attrs-not-carried", target=link.target, attrs=sorted(lost))

# features/translations.py (Mathlib): a relation, where five passes read `x` today
T = Feature("translations")
T.field("x", 1, empty=None, check=is_str, process="mathlib")
T.relation("copy", parent=lambda r: r.x, carry=True,
           fold={"attrs", "reordered"}, fold_if=lambda r: r.g)
```

### Rules that keep it readable

1. Only claimers, and the hooks they run, take names, and only in Explain.
2. The order between features is the slot order. Inside a slot, the feature that owns it
   orders its own steps.
3. Each step names the fields it needs, and is skipped without them. It also names the facts
   it reads and writes, and the core checks their order when it loads the features.
4. Analysis writes no sentence and never reads a severity. A finding is a fact. A `since` date
   long before the PR is `since-before-pr {days}`; the threshold of 30 days is the profile's.
5. Names run in sorted order and features in the profile's order, so the same dumps always
   give the same delta.
6. Every link and item says which step made it, so `explain NAME` is a lookup.
7. A step reads only the rows of names that changed and of names it looks up, such as a
   target or a source. `pruneDumps.py` already enforces this: it refuses a pruned pair that
   classifies differently from the full one.

### A worked example

A PR renames `foo` to `bar` and leaves `@[deprecated] alias foo := bar`. `to_additive` does the
same for `foo_add` and `bar_add`. `bar` lacks the `@[simp]` that `foo` had.

1. **Prepare:** `foo` and `foo_add` are kept and linked `same`; `bar` and `bar_add` are added.
2. **`deprecations` slot:**
   * `foo` is newly deprecated. Its `same` link becomes `deprecated` with target `bar`, with an
     item `deprecated` whose data has `target_is: "new"`.
   * Claiming `bar` also claims `bar_add`, its copy by `x`.
   * Statements' hook looks for a new name that states `foo`'s old statement. None is needed,
     since `foo` still states it.
   * `foo_add` goes the same way.
3. **`pairing` and `leftovers`:** the pool is empty.
4. **Compare:** on `foo`'s `deprecated` link, attributes finds `simp` on neither `bar` nor the
   alias, and adds `attrs-not-carried {bar, [simp]}`. Statements finds `foo`'s old and new
   statements the same.
5. **Summarise:** the shape is "deprecations", and the profile makes `attrs-not-carried` a
   warning.
6. **Rendering:** "attributes not carried over to `bar`: simp", in the warning box.

### The features

| feature | fields | what it registers |
|---|---|---|
| names (core) | `n`, `k`, `m`, `l`, `rs`, `mod`, `src` | prepare; the `aux` and `leftovers` slots; the sub-declaration and made-by-Lean relations; the kind and move comparers; the rollup; the fold engine; the shape. Classes `removed`, `added`, `aux`, `moved`, `kind`, `mod-removed`, `mod-added`, `mod-split` |
| deprecations | `dep`, `al`, `dm`, `imp` | the `deprecations` slot; the hook for the old statement; the `added-deprecated` classifier; comparers for `dep`, `al` and `dm` on `same` links; namespace slips and misnamed aliases; the `routine` flag on a plain rename. Classes `deprecated`, `added-deprecated`, `dep-renamed`, `dep-removed`, `dep-retargeted`, `alias-retargeted`, `undeprecated`, `mod-deprecated`, `mod-dep-removed` |
| statements | `t`, `te`, `nu`, `uo`, `v`; later `s`, `st`, `pi`, `pf` | the `pairing` slot; its hook in the `deprecations` slot; the tier; comparers for tiers, universes, bodies and proofs, on `same` and `deprecated` links; the structure-field folder; the coverage gaps; "proofs shape a PR only alone". Classes `renamed`, `inst-renamed`, `inst-named`, `dep-misnamed`, `statement`, `permuted`, `reordered`, `univ-changed`, `univ-reordered`, `noise-stmt`, `value`, `proof`; the "with diffs" style |
| attributes | `a` | the comparer, on `same` and `deprecated` links; the instance classifier; the `dsimp` folder; the `dsimp-lost` finding. Class `attrs`; the "grouped by note" style |
| docs | `d`, `md`, `dg` | comparers, on `same` and `deprecated` links; the `docstring-lost` finding. Classes `doc`, `mod-doc` |
| modifiers | `p`, `mt` | the comparer, on `same` and `deprecated` links. Classes `visibility`, `meta` |
| generated | `g` | the comparer. Classes `now-generated`, `now-hand-written` |
| translations (Mathlib) | `x` | the copy relation; annotators on removals and additions; the rule that de-duplication takes in binder permutations and universe reorders; the copies decoration |

Features share helpers by plain imports (`target_of`, `is_instance`, the statement index), and
each lists the features it depends on. No service registry for now.

The engine and the names feature are separate. The engine runs the phases; names is a feature
that is always on.

### Where today's code goes

The dumper: `dumpReasonableDecls.lean` on #99 (`6d4d41a`), and `ApiHasher.lean` on 2b
(`0d29ef5`).

| today | in the new layout |
|---|---|
| `Config`, `parseArgs`, `helpText`, `isReasonable`, `sourceModule?`, `underAnyRoot`, `inAnyRoot`, `reasonableDecls`; the header, the walk in `writeApiDump`, the gate (`fieldsFedBy`) | the core package's framework |
| `declKind`; `m`; `l` (`findDeclarationRanges?`); `rs` (`isReservedName`, the matchers' `loadExt`); `moduleRow`'s `mod` and `src` | names |
| the docstring hash for `d`; `md` | docs |
| `EntryIndex`, `SimpNames`, `entryAttrs`, `loadExt`, `globalEntries` | attributes |
| `isProtected`, `isMarkedMeta` | modifiers |
| `ownerType?`, `generatedByRange?`, `generatedHeuristic` | generated |
| `deprecationJson?`; `dm`, `imp` | deprecations |
| `aliasJson?`; `isAliasDocstring`, as `dg` | the project script, for deprecations and docs |
| `translationSources` and its `to_dual` order guard, which needs `generatedByRange?` | the project script, for translations |
| `writeImportsDump` | the project script |
| `ApiHasher.lean`: `t`, `te`, `v`, `nu`, `uo`, `canonicalArgOrders` | statements, in the core package |

The comparator: `compareApi.py` and `apiDump.py` on #101 (`86396cc`), and this directory's
`compareApi.py` for what is only in the prototype (marked †).

| today | in the new layout |
|---|---|
| `read_api`, `_parse`, `_read_header`, `comparable_fields`, `value` | the core reader, which merges files |
| `EMPTY`, `_CHECKS`, `NEVER_COMPARED`, `check_rows` | field specs, in each feature; the reader checks rows against them |
| `Item`, `Delta`, `CLASSES`, `COMPONENTS`, `to_json` | the core delta and class registry; each class moves to its feature |
| `kinds_changed`, `made_for`, `INDUCTIVE_MADE`, `NESTED_MADE`, `CONSTRUCTOR_MADE` | names: the made-by-Lean relation, in prepare |
| `ancestor_in` | names: the sub-declaration relation |
| `new_deprecations`, `new_deprecation`, `points_at`, `dep_target`, `check_since`, `pair_renamed_deprecations`, the `dep` half of `explained_removals` | deprecations: the `deprecations` slot |
| `new_deprecation`'s checks of attributes and docstring carried over | attributes and docs: comparers on `deprecated` links |
| `new_deprecation`'s `protected` checks | modifiers: comparer on `deprecated` links; the line to write is the phrasebook's |
| the `rs` half of `explained_removals` | names: the `aux` slot |
| `removals` | names: `leftovers`, with attributes' instance classifier; its two translation warnings become translations' annotators |
| `additions` | names: `leftovers`, with deprecations' `added-deprecated` classifier, and `aux` for an added name realised on demand; "generated from" becomes a translations annotator |
| `namespace_slips` | deprecations: an annotator |
| `surviving_names` | the core compare phase |
| `deprecation_changes` | deprecations: comparer on `same` links |
| `kind_change` | names: comparer |
| `other_fields` | attributes (`a`), docs (`d`), generated (`g`), modifiers (`p`, `mt`), names (`m` and `rs`: `moved`, `aux`) |
| `modules` | deprecations (`dm`: deleted deprecated modules claimed, `mod-deprecated`), docs (`md`), names (`mod-removed`; the rollup) |
| `fold_dsimp_gains` | attributes: a custom folder |
| `fold_copies` | the core fold engine, with translations' copy relation and the classes' fold keys |
| `describe_attrs`, `KIND_WORDS`, `ALIAS_ARROWS`, `DSIMP_GAINED`, `DSIMP_LOST`, `DSIMP_LOST_WARNING` | the phrasebook, in rendering |
| † the tiers: `statement_tier`, `classify_statement`, `binder_permutation`, `telescope`, `binder_reorder`, `universe_reorder`, … | statements: the tier |
| † `check_old_statement` | statements: the search for the new name is its hook in the `deprecations` slot, and claims; the tier of old against new is a comparer on `deprecated` links |
| † `changed_statements`, `renames`, `shuffled_renames`, `renames_aliased_elsewhere` | statements: the `pairing` slot |
| † `misnamed_aliases` | deprecations: an annotator |
| † `statement_change`, `body_and_proof` | statements: comparers on `same` links |
| † `fold_made_for_fields` | statements: a custom folder |
| † `headline`, `not_compared`, `since_range`, `folded_counts`, `COUNT_WORDS` | the summary's data, and the headline's words in the phrasebook; `not_compared` becomes statements' coverage gaps |
| † `report` | the text format |
| † `dedup_verdict`, `--expect` | not ported: phase 1's exit status, which a comment does not use |

The renderer: this directory's `renderDelta.py`, and `declsDiff.py`.

| today | in the new layout |
|---|---|
| `section`, `listing`, `by_module`, `lead`, `line` | the default style |
| `moves_section` | the by-module-pair style |
| `note_groups`, `note_section` | the grouped-by-note style |
| `statement_lines`, `line_diff`, `statement_diff`, `wants_diff` | the with-diffs style |
| `routine`, `PLAIN_RENAME` | deprecations' `routine` flag |
| `TIER_LABEL` | gone: headings come without tiers |
| `Links`, `Sources`, `renamed_modules`, `module_path` | the link builder; renamed modules become a summary fact |
| `esc`, `code`, `fenced`, `with_refs`, `wrap` | the Markdown format |
| `render_markdown`, `_render` | the Markdown renderer, with the counts read from the delta |
| `declsDiff.py`'s stamp, `MERGE_HINT`, escaping, `--with-heading` and `<details>` threshold | the Markdown renderer |
| `updateDeclsDiffSection.py` | unchanged |

## Rendering

* **The input is the delta alone.** That is the items with their data and findings, the
  classes' metadata, and the context the comment needs:
  * where each listed name is: `m`, `l` and which side;
  * which modules are in the PR's diff (`src`), or renamed;
  * the statements of the items that get a diff;
  * the counts.
* **Section styles.** Each class chooses one:

  | style | classes today |
  |---|---|
  | list, grouped by module when it spans several (the default) | most |
  | by module pair | `moved` |
  | grouped by note, when one note covers most of a long class | `attrs` |
  | with statement diffs | `statement`, `univ-changed`, `deprecated` |
  | collapsed under "not counted as changes" | `aux`, `noise-stmt`, `inst-renamed` |

* **Decorations.** Copies, `dsimp` lemmas, what Lean made, and sub-declarations, each read from
  an item's `children`.
* **The phrasebook writes every sentence,** from a class's data and a finding's code and data.
  That includes `describe_attrs`'s "instance priority 1000 → 90", `points_at`'s "alias → `bar`
  (new name)", the warnings and the headline. A new class gets a plain default from its data
  until its own sentences are written.
* **The link builder** points at the PR's Files changed tab today (`--pr`). For local runs it
  can point at local paths, or at doc-gen4 pages for removed names.
* **The formats:**
  * Markdown for the comment, with `declsDiff.py`'s stamp, escaping and `<details>` threshold
    carried over;
  * text for a terminal;
  * the delta itself, as JSON.
* **The layout limits are the profile's:** at most 40 items per class, 10 statement diffs, and
  a 30,000-character section.

## The delta, version 1 (a sketch)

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

Names and data are the dumps' own strings, for the renderer to escape, as today. As built in
PR 1 (`8b218f9`), the delta has all of this but `statements`, which comes with the statements
feature.

## Configuration

* **A profile per project.** It is TOML, read with the standard library:

  ```toml
  # profiles/mathlib.toml
  roots = ["Mathlib"]
  features = ["names", "deprecations", "attributes", "docs", "modifiers", "generated",
              "translations", "statements"]

  [policy]          # finding -> ignore, note, warn or error
  removed-without-deprecation = "warn"
  docstring-lost = "warn"
  since-after-pr = "warn"
  since-before-pr = { severity = "note", days = 30 }

  # What a headline saying that nothing else changed vouches for, and the fields each
  # needs. Where fewer are compared than not, the headline says which were.
  [coverage]
  names = []
  modules = ["m"]
  kinds = ["k"]
  deprecations = ["dep"]
  statements = ["t"]
  "definition bodies" = ["v", "pi"]
  "theorem proofs" = { fields = ["pf"], api = false }
  attributes = ["a"]
  docstrings = ["d"]
  "`protected` and `meta`" = ["p", "mt"]

  [render]
  repo = "leanprover-community/mathlib4"
  max-items-per-class = 40
  max-statement-diffs = 10
  max-linked-section = 30000
  ```

* **The headline names what it cannot vouch for. Decided** (the user, 2026-11-19). Where
  fewer `[coverage]` entries were compared than not, it says which were: "329 new
  declarations; nothing existing changed (only names, modules and kinds are compared)".
  Otherwise it says which were not: "(statements and definition bodies are not compared)".
  At every field it reads as the prototype's. At names' fields the prototype's said
  "nothing existing changed" of #45735, which deprecated 329 names. An entry with `api =
  false` counts only in the headline of a PR with no API change.

* **In CI, the profile and the features come from mathlib-ci's checkout,** never from the
  PR, because the comparison workflow is the one that edits the comment.
* **The run's inputs:**
  * for analysis, the PR's date and the cutoff;
  * for rendering, the PR number and the commit;
  * later, the PR's changed lines, for proofs (`STATUS.md`, item 4).

  CI fills them from the event, and a local run fills them from git.
* **Gating comes later.** The comment always exits 0. A gate is a finding set to `error` in a
  profile, once a few weeks of live traffic show which findings are trustworthy
  (`CI_INTEGRATION.md`, *In short*).

## Code layout

**Decided** (the user, 2026-11-19): mirrored trees, with one Lean module and one Python module
per feature under the same name, rather than one directory per feature holding both. Each tree
then stays conventional: a plain Lake package and a plain Python package. A test checks that
the fields
each Lean module writes, read from the test dump's headers, are the ones its Python module
specifies.

```
scripts/pr_summary/
  apidump/                     Lake package, `import Lean` only
    lakefile.toml
    Main.lean                  the executable: arguments, declarations, header, one walk
    ApiDump/Core.lean          the field framework, the writer, the empty-extension gate
    ApiDump/{Names,Deprecations,Attributes,Docs,Modifiers,Generated,Statements}.lean
  apidumpMathlib.lean          `lean --run`: `x`, `al`, `dg`, `imports.json`
  dump.sh                      the entry point
  apidiff/                     Python package, standard library only
    __main__.py                `python3 -m apidiff dump|compare|render|run|explain`
    core/{fields,reader,feature,engine,delta,policy}.py
    features/{names,deprecations,statements,attributes,docs,modifiers,generated,translations}.py
    render/{view,styles,phrasebook,links,inline,markdown,text}.py
    profiles/mathlib.toml
  declsDiff.py                 as today, until step 5 drops its name-only section
  updateDeclsDiffSection.py    as today: it patches the comment
tests/apidiff/                 a test file per feature and per core module; the test dump
                               recorded again in the new layout
```

As built on `api-fingerprint/core` (`01e57c0`), Explain, Compare, Fold and Summarise are one
module, `core/engine.py`, about 250 lines. `core/feature.py` is what a feature registers. They
can be split once they grow.

## Running it locally

`python3 -m apidiff run BASE..HEAD`, in a project checkout, does what CI does: it dumps each
side, compares them, and renders the result as text.
* The base side comes from master's artifact for the merge base where there is one (`gh run
  download`; Mathlib keeps them 90 days), or is built in a worktree as `runPR.sh` does.
* `explain NAME` prints a name's rows on both sides, its links, and the step that made each,
  as `showDecls.py` does today.
* A project without `to_additive` or Batteries runs the core alone, with a profile that leaves
  translations out.

All of this comes after CI.

## The rework, in order

**Proposed.** Each feature PR carries its dump part, its analysis, and any rendering it needs.
The header gate makes that safe: a field is compared only once both sides' dumps have it. A
feature's analysis therefore starts on a PR once that PR's merge base was dumped with the
feature's fields. That is why the old plan put the dumpers first; here a feature's dump part
still lands first, in the same PR as its analysis.

0. **The probe** (*Starting the implementation*). No PR.
1. **The core.** It holds:
   * the Lake package, with the framework and names;
   * `dump.sh`;
   * the reader, merging files;
   * every phase of the engine, with names' steps;
   * the delta;
   * the renderer's default style, in Markdown and text;
   * the CLI and the tests.

   It is not wired up: the action still runs `declsDiff.py`.

   **As built** (`api-fingerprint/core`, 2026-11-19 and 20):
   * the dump half (`2c36934`);
   * the analysis half (`01e57c0`), with every phase's place in the engine;
   * the rendering (`8b218f9`), with `render` and `explain` in the CLI;
   * a weekly smoke check of `dump.sh` on mathlib4 master (`608d6f1`), in place of #99's.
     It checks each file's header against the recorded test dump's.

   Four choices were made in building:
   * **The relations' fold engine** is left for translations, its first user. Names' fold of
     sub-declarations happens in `leftovers`, as #101's does.
   * **`dump.sh` fails unless `imports.json` is written,** as well as `api.jsonl`, since the
     action's import report reads it. So a failure of the Mathlib script still fails the
     dump while that script writes `imports.json`.
   * **Rendering reads the delta's JSON,** through `render/view.py`, even in one process.
     So nothing it shows can come from anywhere else.
   * **The Markdown's escaping is its own module,** `render/inline.py`, which the styles and
     the page both import.
2. **The wiring,** which is the first visible step. The action runs `apidiff` when the label is
   set, and always exits 0. In mathlib4, `build_template.yml` calls `dump.sh`, and
   `decls-diff.yml` checks the label and passes `--pr` and the commits.
3. **One PR per feature:**
   * deprecations, with the project script for `al`;
   * attributes;
   * docs;
   * modifiers together with generated;
   * translations, adding `x` to the project script;
   * statements, which moves the hasher's code into the core package and adds the `pairing`
     slot.
4. **Then, as already planned:** `s` (step 3), `semhash` (step 4), cleanup (step 5).

**What happens to what exists. Proposed:**
* #99 and #101 stay open as the references the replacements are checked against. Once the
  replacements are open, #99 and #101 are closed with a note naming them. Closing them and
  posting the notes both need the user's yes.
* 2b's branch is not opened as a PR; its hasher moves into statements.
* The old plan's renderer PR is not opened; `renderDelta.py` moves into the rendering package.
* The prototype stays the reference until the port is complete.

### How a port is checked

* **Dump:** on all of `Mathlib`, the new files' merged rows equal those of #99's dumper
  (`6d4d41a`) and 2b's (`0d29ef5`) for the PR's fields, row for row, on the same mathlib4
  commit. The test dump is checked the same way.
* **Analysis:** on every recording, at the PR's fields, the new engine gives the same items in
  the same classes with the same refs as #101's comparator and the prototype. Its findings'
  severities match today's warnings and notes. `shippedCheck.py` and `stepSplit.py` do this
  for #101 against the prototype, and `enginePortCheck.py` for the new engine against #101.
* **Rendering:** the Markdown equals the prototype's for the same fields, on every recording,
  once the prototype's is given the changes decided so far. `renderPortCheck.py` does this,
  and lists those changes (`DECIDED`, `UNFLAGGED`); each feature's port adds its own.
* **Time and memory:** measured on all of `Mathlib`, on hosted runners, from a `ci-dev/…`
  branch as before. Ask before pushing it.

## Decisions and open questions

**Agreed** with the user, 2026-11-19:
* three stages, meeting in two versioned formats;
* a file per process, not per field;
* the feature as the unit of code;
* analysis as Explain then Compare, joined by links;
* this plan written up now, and the implementation left to a later session.

**Answered** by the user later on 2026-11-19, after the probe on small roots:
* the entry point is `dump.sh`, with a one-time mathlib4 change (*One entry point*);
* `d` goes to version 2, with `dg` (*Which process reads each field*);
* mirrored trees (*Code layout*);
* the probe on all of `Mathlib` runs on hosted runners, from a `ci-dev/…` branch;
* the headline, when only some fields are compared, says what was compared where fewer were
  compared than not (*Configuration*). That is the first of question 6's cases.

**For the user:**

1. *Answered: `dump.sh`.*
2. **The core as a Lake package,** which keeps the reason behind *Why the Lean files have no
   Lake project* (*What stays compatible*).
3. *Answered: `d` at version 2, with `dg`.*
4. **The order of PRs, and what happens to #99 and #101** (*The rework, in order*).
5. **Comparers on `renamed` links.** Today nothing is compared across a rename, so a rename
   that also drops `@[simp]` or changes module says nothing about it. They are off in the
   first version, so that the output matches today's. Turning them on is a separate decision,
   made on the recordings.
6. **What a port changes.** Independent checks report more than today in places. For example,
   a new deprecation today reports lost attributes or a lost docstring, never both, because of
   an `elif`; as two comparers it would report both. Each such case is decided as the port
   meets it, and listed in its PR.
7. *Answered: mirrored trees.*

Unchanged by this plan, and still open in `STATUS.md`:
* the wordings waiting for the user's confirmation: the generated classes, the headlines, the
  attribute class grouped by note, and the namespace question;
* the maintainers' calls on the label.

## Starting the implementation

For the session that builds this:

1. **Read** this plan, then `STATUS.md` (*Where it stands*, *To do*), then `DEVELOPING.md`
   (*Committing*, *The shipped scripts*, *Gotchas*). The code to port is in the worktrees that
   `STATUS.md`'s *Environment* lists:
   * #99 in `.worktrees/api-dumper`;
   * 2b in `.worktrees/api-hasher`;
   * #101 in `.worktrees/api-comparator`;
   * the prototype in this directory.
2. **Run the probe,** which decides the Lean layout.
   * **Set up:**
     * A mathlib4 checkout with `Mathlib` built from the cache. `.worktrees/api-probe` will
       do: check `git log -1`, and note that its `.lake/build` was removed, so it needs
       `lake exe cache get` after a check of the disk (`STATUS.md`, *Environment*).
     * A copy of `apiHasher`'s package, with a module that computes the Lean-core fields
       using #99's dumper's own code (`declRow`'s reads, `EntryIndex`, `moduleRow`).
   * **(a) The compiled read.** Its rows for those fields should equal #99's dumper's, first
     on the test dump's roots (`Mathlib.Order.Bounds.Basic`, `Mathlib.Order.Defs.PartialOrder`)
     and then on all of `Mathlib`. If they do, the core fields run compiled.
   * **(b) Importing the package.** Try a `lean --run` script that imports both a Mathlib
     module and one of the package's modules, under `lake env`, with the package's
     `.lake/build/lib/lean` added to `LEAN_PATH`.
     * If it runs, the project script shares the package's framework: one definition of which
       declarations are dumped, and one header writer.
     * If not, the project script repeats `isReasonable`, and the reader's check that its
       names are among `api.jsonl`'s keeps the two in step.
   * **Then report to the user before PR 1.** The layout depends on (a), and the open
     questions above may have answers by then.
3. **Branch** from mathlib-ci's master, fetched first, in a worktree under `.worktrees/`. Do
   not build on `prototype/api-fingerprint`, which holds the plan and the prototype. Commit as
   you go, as `DEVELOPING.md` says, and push only when asked.
4. **Time on hosted runners only** (the user, 2026-11-15), from a `ci-dev/…` branch, and ask
   before pushing it.
