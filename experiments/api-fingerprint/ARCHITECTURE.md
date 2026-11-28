# API fingerprints: the architecture plan

**Status, 2026-11-21: the probe done, and PR 1 built but not opened.** PR 1 is to be split:
first PR 0, which rebuilds master's code on this architecture with no visible change, then
three small PRs (*The rework, in order*). This is the architecture that steps 2 to 5 are to
be rebuilt on. It comes from a discussion of #99 with its reviewer, and with the user, on
2026-11-18 and 11-19. Where it differs from `CI_INTEGRATION.md`, it replaces that file's
*What ships* and step 2's *The PRs, in order*. The pipeline, *Cost*, *Decisions* and step 1
there still hold.

The user agreed to the broad shape: three stages, a file per process, the feature as the unit
of code, and analysis as Explain then Compare. What is marked **proposed** is still for the
user to confirm. The user is happy to have mathlib-ci #99 and #101 closed or reworked
completely, if that makes the final architecture easier to understand (2026-11-19).

**Changed on 2026-11-28** (the user; `OLEAN_PLAN.md`, *The decision*, question 3). The
analysis and the rendering move to Lean, and read both sides from the oleans: the head's
environment and the base view, in `post_steps`, with the renderer run as a binary in the posting
workflow. So the following no longer hold:
* *In short*'s Python analysis and rendering, and a Lean module and a Python module per feature;
* *Code layout*'s mirrored trees;
* the dump files as the interface between stages, and the header gate that waits on them;
* PR 0 and 1a to 1c as Python PRs. PR 0 is held, and 1a to 1c's content is ported into the
  Lean tool.

The stages, Explain then Compare, the feature as the unit of code, the delta, the phrasebook and
the profile all carry over. `OLEAN_PLAN.md`, *Building, for (d)*, has the order that replaces
*The rework, in order*. The rest of this file is the design the port follows, and the Python on
`api-fingerprint/core` is what each step is checked against.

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
already uploads whatever the directory holds. The call changes right after PR 0, while
`dump.sh` writes the same bytes as `dumpReasonableDecls.lean` (*The switch*).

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
(`0d29ef5`). Master's `dumpReasonableDecls.lean` is a subset of #99's, with `declKind` and `m`
as its only fields. Its parts go where #99's do, in PR 0. Its `--out`, `--api-out` and
`--imports-out` flags go with it at *The switch*.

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
| `read_api`, `_parse`, `_read_header`, `comparable_fields`, `value` | the core reader, which merges files; master's `apiDump.py` goes there in PR 0, with `declsDiff.py`'s `read_decls` |
| `EMPTY`, `_CHECKS`, `NEVER_COMPARED`, `check_rows` | field specs, in each feature; the reader checks rows against them |
| `Item`, `Delta`, `CLASSES`, `COMPONENTS`, `to_json` | the core delta and class registry; each class moves to its feature |
| `kinds_changed`, `made_for`, `INDUCTIVE_MADE`, `NESTED_MADE`, `CONSTRUCTOR_MADE` | names: the made-by-Lean relation, in prepare |
| `ancestor_in` | names: the sub-declaration relation |
| `new_deprecations`, `new_deprecation`, `points_at`, `dep_target`, `check_since`, `pair_renamed_deprecations`, the `dep` half of `explained_removals` | deprecations: the `deprecations` slot |
| `new_deprecation`'s checks of attributes and docstring carried over | attributes and docs: comparers on `deprecated` links |
| `new_deprecation`'s `protected` checks | modifiers: comparer on `deprecated` links; what to write is the phrasebook's |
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
| `declsDiff.py`'s `compute_diff`, `render_override`, `sanitize`, `MAX_RENDERED_LINES` and `DETAILS_LINE_THRESHOLD` | `render/namesdiff.py`, the old section's format, in PR 0, until step 5 |
| `declsDiff.py`'s stamp, `MERGE_HINT`, escaping, `--with-heading` and `<details>` threshold | also the new Markdown renderer's |
| `declsDiff.py`'s `main`, `load_side` and `api_status` | `declsDiff.py`, the wrapper the action runs, in PR 0 |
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
  "names": {"removed": [], "added": ["bar", "bar_add"]},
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
feature, and `names`. `names` is the plain name diff that the old section renders from, until
step 5; it comes in PR 0 (*PR 0*).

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
    render/namesdiff.py        the old name-only section, until step 5
    profiles/mathlib.toml
  declsDiff.py                 the action's entry point, a wrapper over apidiff from PR 0,
                               until step 5 drops its name-only section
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

**PR 1 is split. Decided** (the user, 2026-11-21). PR 1, as built on `api-fingerprint/core`,
is not opened. In its place:
* **PR 0** rebuilds what master already does on the new architecture. It changes nothing
  anyone sees: not the data dumped, not what is compared, not the comment.
* **Three small PRs, 1a to 1c,** then add the rest of names and the new comment. Each is cut
  from PR 1's code.

PR 1's branch stays as the reference they are cut from and checked against, as #99 and #101
are for the features. The split is the user's; the detail below is **proposed** (question 8
of *Decisions and open questions*). Why split:
* **PR 0 has a reference that already exists:** master's dumper and `tests/decls_diff`. Its
  dump must be the same bytes, and those tests must pass with their assertions unchanged. No
  judgement is needed to review it, only checking.
* **mathlib4's one-time switch to `dump.sh` lands while the dump is the same bytes** from
  either dumper. So a PR whose merge base was dumped by the old one compares as before. After
  the switch, every change to the dump is a pin move.
* **What reviewers must judge comes in pieces small enough to read.** That is names' classes
  and the new comment.

Each feature PR after that carries its dump part, its analysis, and any rendering it needs.
The header gate makes that safe: a field is compared only once both sides' dumps have it. A
feature's analysis therefore starts on a PR once that PR's merge base was dumped with the
feature's fields.

0. **The probe** (*The probe that decides the Lean layout*). No PR. Done, 2026-11-19.
1. **PR 0, the refactor** (*PR 0* below). The comment is unchanged; the action runs the new
   code through `declsDiff.py`.
2. **The switch** (below): a mathlib4 PR calls `dump.sh`, and a mathlib-ci PR then deletes
   `dumpReasonableDecls.lean`.
3. **PR 1, in three** (below): 1a, names at `k` and `m`; 1b, the new comment, with `l` and
   `src`; 1c, `rs`. None is wired up: the comment is still the old section.
4. **The wiring,** which is the first visible step. The action runs `apidiff`'s new comment
   when the label is set, and always exits 0. In mathlib4, `decls-diff.yml` checks the label
   and passes `--pr` and the commits. (`build_template.yml` already calls `dump.sh`, from the
   switch.)
5. **One PR per feature:**
   * deprecations, with the project script's first file, `api.mathlib.jsonl`, for `al`;
   * attributes;
   * docs;
   * modifiers together with generated;
   * translations, adding `x` to the project script;
   * statements, which moves the hasher's code into the core package and adds the `pairing`
     slot.
6. **Then, as already planned:** `s` (step 3), `semhash` (step 4), cleanup (step 5).

**What happens to what exists. Proposed:**
* `api-fingerprint/core` is not opened. It stays local until 1c merges, as what 1a to 1c are
  cut from.
* #99 and #101 stay open as the references the replacements are checked against. Once the
  replacements are open, #99 and #101 are closed with a note naming them. Closing them and
  posting the notes both need the user's yes.
* 2b's branch is not opened as a PR; its hasher moves into statements.
* The old plan's renderer PR is not opened; `renderDelta.py` moves into the rendering package.
* The prototype stays the reference until the port is complete.

### What master does, which PR 0 keeps

* **The dump.** mathlib4's `build_template.yml` runs, in the background:

  ```
  lake env lean --run "${CI_SCRIPTS_DIR}/pr_summary/dumpReasonableDecls.lean" \
    --out-dir "$RUNNER_TEMP/import-graph" Mathlib
  ```

  It writes `api.jsonl`, with header `{"fields":{"k":1,"m":1,"mod":1,"n":1},"schema":1}`, a
  row of `n`, `k` and `m` per declaration and of `mod` per module, and `imports.json`. Its
  `--out`, `--api-out` and `--imports-out` are for local use; CI uses only `--out-dir`.
* **The comparison.** The `decls-diff` action runs `declsDiff.py` on each side's directory.
  * It reads `api.jsonl` through `apiDump.py`, or `decls.txt` where an artifact predates #98
    (2026-11-11).
  * It compares names only. `k` and `m` are read and never compared.
  * It writes four things:
    * the section: the stamp, the `+N` and `−M` counts, and a sorted `diff` block of `+NAME`
      and `-NAME`, capped at 200 rows. With `--with-heading` it adds the heading, and a
      `<details>` past 15 lines;
    * every row, to `--diff-out`;
    * the counts, to `--counts-file`;
    * `--api-status`'s `used` or `absent`, with the fields at the same version in both
      headers.
* **The pin moves by itself.** mathlib4's `update_dependencies.yml` moves `get-mathlib-ci`'s
  pin to mathlib-ci's `HEAD`. So nothing mathlib4 calls by name can be deleted in mathlib-ci
  until mathlib4 has stopped calling it.

### PR 0

Built on a fresh branch from mathlib-ci's master, by cutting PR 1's files down, not from
scratch. Every file named here is PR 1's unless it says otherwise.

**The dump**, as *Code layout* lays it out:
* **`apidump/`, the Lake package.**
  * `ApiDump.Names` writes `k` and `m` only. `rs`, `l` and `src` come in 1b and 1c.
  * `ApiDump.Core` keeps which declarations and modules are dumped, the file format,
    `Feature`, `Reader`, `dump`, `writeDumpFile` and `parseArgs`.
  * The rest of `Core` comes with its first user:
    * the gate (`gate`, `fedBy` and `counts`) with `l`, in 1b;
    * `loadExt` with `rs`, in 1c;
    * `globalEntries` and `optJson` with attributes.
* **`apidumpMathlib.lean` writes `imports.json` only.** `writeImportsDump` moves there from
  `dumpReasonableDecls.lean` unchanged. It imports `ApiDump.Core` for `parseArgs`, so CI runs
  the probe's (b), a `lean --run` script importing the package, from the start. It writes no
  `api.mathlib.jsonl` until a field goes there, deprecations' `al`.
* **`dump.sh OUT_DIR ROOT…`** builds the package and runs both processes at once. It fails if
  either process fails, or if `api.jsonl` or `imports.json` is missing. The optional
  `api.mathlib.jsonl`, and the warning when the Mathlib script fails, come with `al`.
* **`dumpReasonableDecls.lean` stays,** untouched but for a line pointing at `dump.sh`, until
  *The switch*: mathlib4 calls it by name.
* **The weekly smoke check,** `.github/workflows/apidump_smoke_check.yml`. While both dumpers
  exist, it also runs `dumpReasonableDecls.lean --out-dir`, and fails unless the two
  directories are the same bytes.

**The analysis**, `apidiff/`:
* **`core/reader.py` replaces `apiDump.py`,** with the same checks of untrusted input and the
  same messages, which `tests/decls_diff` pins.
  * It also reads `decls.txt`, in a directory without `api.jsonl` or as a bare file. That
    gives a dump whose header lists `n` alone, with no module rows, and the reader says which
    file a side came from.
  * That path stays until step 5 (`CI_INTEGRATION.md`, *Step 5*). master's artifacts are kept
    90 days, so the last with `decls.txt` expires around 2027-02-09.
  * Merging `api.*.jsonl` stays, with its tests, as the reader's contract, though no dump has
    such a file yet.
* **The core: `core/fields.py`, `core/feature.py`, `core/engine.py`, `core/delta.py`.** They
  bring every phase and slot, the pool, claims, links, facts and the check of their order.
* **`core/policy.py` reads only the profile's `roots` and `features`.** `[policy]` comes with
  the first finding, in deprecations. `[coverage]` and `[render]` come with 1b.
* **`features/names.py` registers no field and one step.** `leftovers` lists every removed
  declaration as `removed` and every added one as `added`, with nothing folded. Modules are
  not classified.
* **A field's spec is registered by the PR whose step first reads it.** So `k` and `m` are
  dumped but not read until 1a, and the reader leaves them out of rows (`reduce_rows`). The
  Lean/Python check of fields (*Code layout*) lists them as dumped ahead of their reader
  until then.
* **The delta keeps the plain name diff.** `names` holds every removed and every added
  declaration, sorted, beside the items.
  * The old section renders from `names`, never from items. So later steps that claim names
    (`aux`, what Lean made, renames, deprecations) cannot change it before step 5 drops it.
  * In PR 0 the items are the same names, by construction.
* **The delta grows without a new schema.** It is made and read in one run and never stored,
  so a later PR can add to it without bumping its schema.
  * PR 0's delta has `schema`, `fields`, `counts`, `names`, `classes` (titles only), `items`,
    `links` and `dropped`.
  * The shape comes in 1a; count words, styles, coverage and the context in 1b.
* **The CLI is `python3 -m apidiff compare BASE HEAD`,** which prints the delta. `render` and
  `explain` come in 1b.

**The rendering**:
* **`render/view.py`** reads the delta's JSON, as in PR 1, even in one process.
* **`render/namesdiff.py` (new) is the old section's format.** `render_override`, `sanitize`,
  the 200-row cap and the 15-line `<details>` threshold move there from `declsDiff.py`
  unchanged.
* **Its sentences stay in the module,** not in the phrasebook: the section is frozen, and goes
  in step 5.

**`declsDiff.py`** becomes a thin wrapper, still the action's entry point, with the same flags
and outputs.
* It reads each side with the reader, runs the engine, and passes the delta's JSON through
  `view.py`. From that it writes the section, `--diff-out` and `--counts-file`.
* `--api-status` still compares the two headers, as today.
* `action.yml` does not change.
* `apiDump.py` is deleted, since nothing else imports it. `scripts/README.md` says where its
  job went.

**Tests:**
* **`tests/decls_diff` keeps its assertions unchanged.**
  * A test that imports what moved changes only its import: `compute_diff`, `read_decls`,
    `render_override`, `sanitize`, and the two limits. Review checks this with `git diff` of
    the directory.
  * `test_api_dump.py`'s reader tests move to `tests/apidiff/test_apidiff_reader.py`,
    beside PR 1's.
  * Its `test_lean_and_python_agree` becomes a check that both dumpers list the same fields
    and the reader's keys, until `dumpReasonableDecls.lean` goes.
* **The test dump.** `tests/decls_diff/data/order-bounds-basic/api.jsonl` moves to
  `tests/apidiff/data/` unchanged, so git shows a rename at 100%. The smoke check reads its
  header. Each PR that adds a field records it again; 1b does so on PR 1's two roots.
* **`tests/apidiff` gains tests for:**
  * the reader's `decls.txt` path;
  * the engine, with toy features for the phases and facts that names does not use;
  * names' two classes;
  * the delta's `names`.
* **Workflows.** `test_decls_diff.yml`'s paths gain `apidiff/**`, since `declsDiff.py` now runs
  it. `test_apidiff.yml` comes from PR 1.

**Checked by:**
* **The dump.** On all of `Mathlib`, on one mathlib4 commit, `dump.sh` writes `api.jsonl` and
  `imports.json` as the same bytes as `dumpReasonableDecls.lean --out-dir`. Also, run at
  mathlib4 `079459b1486` on `Mathlib.Order.Bounds.Basic`, `dump.sh` writes the test dump's
  `api.jsonl` unchanged.
* **The comparison and the section.**
  * `tests/decls_diff` passes, as above.
  * On all 31 recordings, written out as dump directories, `declsDiff.py`'s four outputs are
    the same bytes before and after, with and without `--with-heading`. A new port check in
    the prototype, `refactorCheck.py`, does this.
* **Time and memory,** on hosted runners, from a `ci-dev/…` branch; ask before pushing it.
  * `dump.sh` is measured against step 1's 22–31 s. Building the core, 2.2 s or 0.14 s when
    built, is new.
  * `declsDiff.py` on two dumps of all of `Mathlib` is measured against its 411 MB today.
    Both baselines are in `FINDINGS.md`, *Steps 2a and 2b, split, on `Mathlib`*. The engine
    makes a `same` link per kept name, where today's code takes a set difference. #101,
    which loops over every kept name, took 546 MB on 2a's dumps.

**What changes although no one sees it:**
* how the dump runs, once mathlib4 switches: a build of the core, and two processes;
* `declsDiff.py`'s time and memory, as above;
* new CI in mathlib-ci: the smoke check, and `test_apidiff.yml`.

**Its size** is an estimate: about half of PR 1's 3,736 lines, tests and workflows included,
since the framework is most of PR 1. Reviewers see phases, slots and facts with one step
between them. So the description says in a line each what the empty phases and slots are
for, rather than linking here: a link is a last resort (the user, 2026-11-15).

### PR 0 as built

On `api-fingerprint/refactor` (2026-11-21), from master `b712eb8`, local, in three commits as
planned: the dump half (`71e4993`), the analysis (`8ca32e2`), and the wrapper (`c758698`).
`refactorCheck.py` is in this directory. Its size: 2,623 lines added and 508 deleted, in 40
files, against PR 1's 3,736 added; tests and workflows are 1,145 of the added. Most of the
deletions are `apiDump.py` and its tests, moved.

It was checked as planned (`STATUS.md`, item 0), but on 35 recordings, not 31: four case
studies were recorded since the plan was written. On hosted runners (2026-11-24, `FINDINGS.md`,
*PR 0 on hosted runners*), `dump.sh` was 1.1–2.7 s faster than master's dumper, the core's build
from nothing included, and wrote the same bytes. `declsDiff.py` was 0.6–0.8 s slower and 16 MB
larger, at 402–404 MB, and wrote the same outputs.

Choices made in building it, which carry over to 1a to 1c:
* **Summarise is the engine's own end, not a feature phase.** `PHASES` ends at fold; the
  summarise phase and `Feature.summary`, whose only job is coverage, come with coverage in 1b.
  Every slot is there, each with a line in `core/feature.py` saying what it is for.
* **What a later field or finding needs comes with it.**
  * `Finding` has no `severity` until `[policy]`.
  * `Cls` is a key, a title and a rank. Components come with the shape in 1a, count words and
    style in 1b, and `fuller` with the fields it names.
  * `Field` has no `location` until `l` and `src` in 1b, so `Run._same` compares whole rows,
    reduced to the fields compared.
  * `fields.py` has only `is_str` and `is_empty`; each other check comes with its field.
* **The reader's entry point is `read_dump`.** It reads a directory's `api.jsonl`, merging
  the others (`read_api`), or else its `decls.txt` (`read_names`). A lone file is read by its
  suffix: `*.jsonl` is an API dump, any other a list of names. `Dump.source` says which.
  `apiDump.comparable_fields` is `shared_fields`, beside `comparable`.
* **`declsDiff.py` keeps its own choice of file,** so its messages are unchanged: it calls
  `read_dump` on a directory with `api.jsonl`, and `read_names` on a `decls.txt` it has
  checked. One output changed, on an input no dumper writes: a `decls.txt` that is not UTF-8
  is refused with a message where it raised before.
* **`compute_diff` and `read_decls` moved too,** to `render/namesdiff.py` and the reader, so
  `test_diff.py` changes only its import. The section's rows are `compute_diff` of the
  delta's removed and added names, which share none.
* **The test dump moved in the second commit,** with the reader. The smoke check runs on its
  one root, `Mathlib.Order.Bounds.Basic`, and reads the dump with the reader.
* **The view is built from `Delta.to_json()`** in the same process, without writing it out.

### The switch

1. **mathlib4 calls `dump.sh`.** Once mathlib4's pin includes PR 0, a mathlib4 PR changes
   `build_template.yml`'s *dump declarations and transitive-import counts* step to:

   ```
   "${CI_SCRIPTS_DIR}/pr_summary/dump.sh" "$RUNNER_TEMP/import-graph" Mathlib
   ```

   * The pin gets there by `update_dependencies.yml`, or the PR moves it itself.
   * Nothing else changes: the step still runs in the background, and the artifact holds the
     same files, as the same bytes.
   * It needs PR 0's timing first. Its description says that the dump is the same bytes from
     a new entry point, and that later dump changes are pin moves.
2. **mathlib-ci deletes `dumpReasonableDecls.lean`,** once mathlib4's master calls `dump.sh`,
   and not before, since the next pin move would bring the deletion in. The same PR drops the
   smoke check's comparison of the two dumpers and that dumper's half of the Lean/Python
   check.

### PR 1, in three

Each PR is cut from `api-fingerprint/core`, stacked on the one before, and checked by the
prototype's port checks at the fields it has reached. None is wired up. The comment is the old
section throughout, and `tests/decls_diff` passes unchanged on each. After 1c the code is PR
1's as built, plus PR 0's own parts: the old section's format, `decls.txt`, and the wrapper.
`git diff api-fingerprint/core` then shows only those.

**1a. Names at `k` and `m`.** No dump change: PR 0 already dumps `k` and `m`.
* What it adds:
  * fields `k` and `m`;
  * prepare's `kinds_changed`, which claims what Lean made for a type whose kind changed
    with the type (`made_for`);
  * the comparers `kind` and `moved`, on `same` links;
  * in `leftovers`, a sub-declaration folded under its declaration (`ancestor_in`), and
    deleted modules (`mod-removed`);
  * the rollup, which makes a new module `mod-split` or `mod-added`;
  * classes `kind`, `moved`, `mod-removed`, `mod-added` and `mod-split`, with their
    components and the shape;
  * the phrasebook's notes for names, which the port check compares.
* **Modules need `mod` in both headers.** A side read from `decls.txt` has no module rows, so
  the module steps need `mod` listed in both headers. Without that, a `decls.txt` base would
  make every module new.
* **Checked by** `enginePortCheck.py` with `FIELDS=n,mod,k,m`, against #101 on all 31
  recordings. It must find the same items in the same classes, with the same notes, refs,
  folded names, names Lean made, headings and shape.

**1b. The new comment, with `l` and `src`.**
* What it adds:
  * **The dump:** `l` and `src` in `Names`, the gate (`l` is its first user, through
    "declaration ranges"), the reader's location fields, and the test dump recorded again;
  * **the delta:** the context (locations, each module's sides and `changed`, the modules
    renamed), count words, styles and coverage;
  * **the rendering:**
    * `inline.py`, `links.py`, `markdown.py` and `text.py`;
    * `styles.py`, with `list` and `by-module-pair`;
    * the phrasebook's headline, shape and warning box;
  * the profile's `[coverage]` and `[render]`;
  * `render` and `explain` in the CLI.
* **The headline.** At these fields it says "only names, modules and kinds are compared",
  which is true from 1a on.
* **Checked by:**
  * `dumpPortCheck.py`: `l` and `src` against #99, on all of `Mathlib`;
  * `renderPortCheck.py`, given a `FIELDS` option as `enginePortCheck.py` has. At `n`,
    `mod`, `k` and `m`, with `l` and `src` dumped, its Markdown must equal `renderDelta.py`'s
    on every recording, once the decided changes are made. It must also be equal with the
    link limit lowered.

**1c. `rs`.**
* What it adds:
  * **the dump:** `rs` in `Names`, with `loadExt` to read the matchers, and the gate's
    "matchers";
  * **the analysis:**
    * the `aux` slot (`removed_aux`);
    * `leftovers`' `aux` for an added name realised on demand;
    * `moved`'s `aux` for one that moved;
  * class `aux`, and the `noise` style.
* **Checked by PR 1's own checks, at all of names' fields:** `dumpPortCheck.py`, and
  `enginePortCheck.py` and `renderPortCheck.py` without `FIELDS`.

### PR 1 as built

On `api-fingerprint/core` (2026-11-19 and 20), from master `b712eb8`, local:
* the dump half (`2c36934`);
* the analysis half (`01e57c0`), with every phase's place in the engine;
* the rendering (`8b218f9`), with `render` and `explain` in the CLI;
* a weekly smoke check of `dump.sh` on mathlib4 master (`608d6f1`), in place of #99's. It
  checks each file's header against the recorded test dump's.

Four choices were made in building it, and they carry over to PR 0 and 1a to 1c:
* **The relations' fold engine** is left for translations, its first user. Names' fold of
  sub-declarations happens in `leftovers`, as #101's does.
* **`dump.sh` fails unless `imports.json` is written,** as well as `api.jsonl`, since the
  action's import report reads it. So a failure of the Mathlib script still fails the dump
  while that script writes `imports.json`.
* **Rendering reads the delta's JSON,** through `render/view.py`, even in one process. So
  nothing it shows can come from anywhere else.
* **The Markdown's escaping is its own module,** `render/inline.py`, which the styles and the
  page both import.

### How a port is checked

* **The refactor, PR 0:** the same bytes as master's code. That means the same dump files on
  all of `Mathlib`, and the same four outputs of `declsDiff.py` on every recording.
  `tests/decls_diff` passes with its assertions unchanged (*PR 0*).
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

**Answered** by the user on 2026-11-21: PR 1 is split. PR 0 first rebuilds master's live code
on the architecture, changing neither the dump, nor what is compared, nor the comment. The rest
follows in small PRs (*The rework, in order*). The plan is written in detail now, and the
building is left to later sessions. PR 0 replaces the code master runs, rather than sitting
unwired beside it; that was the recommendation the user said yes to.

**Answered** by the user on 2026-11-27 (`OLEAN_PLAN.md`, *The decision*): statements are graded
from the merge base's oleans, in the head's environment, in place of 2b's hashes, `--pp` and
`semhash`. This plan's statements feature, and perhaps the line between Lean and Python, change
once that plan's question 3 is decided. Until then the rest of this plan stands.

**Answered** by the user on 2026-11-28 (`OLEAN_PLAN.md`, question 3): (d). One Lean tool
explains and compares both sides from the oleans, rendering is in Lean once a binary's cost in
the posting workflow is measured, and PR 0 is held. What that changes here is at the top of this
file.

**For the user:**

1. *Answered: `dump.sh`.*
2. **The core as a Lake package,** which keeps the reason behind *Why the Lean files have no
   Lake project* (*What stays compatible*).
3. *Answered: `d` at version 2, with `dg`.*
4. *Answered on 2026-11-27: #99 and #101 can be closed at any time; 2b's hasher branch is
   kept, for the bump path and related tooling.*
5. **Comparers on `renamed` links.** Today nothing is compared across a rename, so a rename
   that also drops `@[simp]` or changes module says nothing about it. They are off in the
   first version, so that the output matches today's. Turning them on is a separate decision,
   made on the recordings.
6. **What a port changes.** Independent checks report more than today in places. For example,
   a new deprecation today reports lost attributes or a lost docstring, never both, because of
   an `elif`; as two comparers it would report both. Each such case is decided as the port
   meets it, and listed in its PR.
7. *Answered: mirrored trees.*
8. **The split in detail** (*The rework, in order*). The split is the user's; its detail is
   **proposed**, written 2026-11-21:
   * what PR 0 holds and leaves out;
   * the old section rendered from the delta's `names`;
   * a field's spec registered by its first reader;
   * the switch in two steps;
   * 1a to 1c and their order.

Unchanged by this plan, and still open in `STATUS.md`:
* the wordings waiting for the user's confirmation: the generated classes, the headlines, the
  attribute class grouped by note, and the namespace question;
* the maintainers' calls on the label.

## Starting the implementation

For the session that builds PR 0 (*The rework, in order*, *PR 0*):

1. **Read** *The rework, in order*, then `STATUS.md` (*Where it stands*, *To do*), then
   `DEVELOPING.md` (*Committing*, *The shipped scripts*, *Gotchas*). The rest of this plan is
   for reference. The code:
   * PR 1, which PR 0 and 1a to 1c are cut from, in `.worktrees/api-core`;
   * master's `dumpReasonableDecls.lean`, `apiDump.py`, `declsDiff.py` and
     `tests/decls_diff`, which PR 0 must reproduce;
   * for the features later: #99 in `.worktrees/api-dumper`, 2b in `.worktrees/api-hasher`,
     #101 in `.worktrees/api-comparator`, and the prototype in this directory.
2. **The probe is done** (2026-11-19). Both (a), the compiled read, and (b), a `lean --run`
   script importing the package, hold (*The probe that decides the Lean layout*).
3. **Branch** from mathlib-ci's master, fetched first, in a worktree under `.worktrees/`, such
   as `api-fingerprint/refactor` in `.worktrees/api-refactor`. Do not build on
   `prototype/api-fingerprint`, which holds the plan and the prototype. Commit as you go, as
   `DEVELOPING.md` says, and push only when asked.
4. **Build PR 0 in three commits:**
   1. the dump half: the package, the Mathlib script, `dump.sh`, and the smoke check
      comparing the two dumpers;
   2. the analysis: the reader with `decls.txt`, the core, names, the delta, and `compare`;
   3. the old section's format and `declsDiff.py` as a wrapper, with `apiDump.py` deleted
      and the tests moved.

   `refactorCheck.py` goes in a fourth commit, on `prototype/api-fingerprint`.
5. **Run PR 0's checks:**
   * The dump on all of `Mathlib` uses `.worktrees/arch-master`, which has every olean at
     mathlib4 `5f78f9ce46f`.
   * The test dump at `079459b1486` needs a checkout there with
     `Mathlib.Order.Bounds.Basic`'s oleans. Check the disk first (`STATUS.md`,
     *Environment*).
6. **Time on hosted runners only** (the user, 2026-11-15), from a `ci-dev/…` branch, and ask
   before pushing it.
7. **Report to the user before opening PR 0.** Opening it, and the mathlib4 PR of the switch,
   need the user's yes.
