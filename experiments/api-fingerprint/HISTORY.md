# How the work got here

The approaches before `PLAN.md`'s, in order: what each built, where it is, and why it gave way.
Each is summarised here once, and left to git for the rest.

**The documents as they were** are at commit `f2f152d`, the last before the docs were
reorganised (2026-12-02): `ARCHITECTURE.md` (the Python architecture plan), `CI_INTEGRATION.md`
(the rollout), `OLEAN_PLAN.md` (now `PLAN.md` and `FINDINGS.md`, *Phase 3*), `PR0_DESCRIPTION.md`,
`REVIEW_99.md`, and `STATUS.md` with its numbered to-do items and its log. Read one with `git show
f2f152d:experiments/api-fingerprint/FILE`. The case studies' write-ups, `FINDINGS.md`, and the
scripts of the earlier approaches cite them by section and item as they were there.

## Phase 1: the `to_dual` question (2026-08-13 to 08-31)

Could CI confirm that a PR only deletes hand-written duplicates and adds `@[to_additive]` or
`@[to_dual]`? A dump of each side's declarations, compared, could; a sweep of 8 commits passed
2. `FINDINGS.md`, *Phase 1*.

## Phase 2: the prototype (from 2026-10-29)

The same comparison, made to classify every PR: `apiFingerprint.lean` dumps a row per
declaration (kind, type hashes, attributes, docstring, deprecation, provenance and more),
`compareApi.py` puts every difference into a class and names the PR's shape, and
`renderDelta.py` writes the comment's section. `semhash/` adds rename-invariant hashes. It has
14 fixtures and 23 case-study recordings of 16 PRs, several of whose reports were posted on the
PRs and fixed by their authors. It is still the reference the tool's features port
(`DESIGN.md`).

## The rollout (2026-10-29 to 11-28)

`CI_INTEGRATION.md` planned to port the prototype into mathlib's CI in five steps, each a
mathlib-ci PR and a pin move in mathlib4, with Lean dumping in `post_steps` and Python
comparing in the posting workflow:

1. **`api.jsonl` in place of `decls.txt`, with no visible change. Shipped:** mathlib-ci #98
   (`42b31a4`) and mathlib4 #45710 (`7b1df80a1fe`), merged 2026-11-11. Master's dumper writes
   `api.jsonl`, a header with a `schema` and a version per field, then a row per declaration
   (`n`, `k`, `m`) and per module, into one directory that the artifact uploads whole.
   `declsDiff.py` reads names from it, or from `decls.txt` for an older side. This is what
   master runs today, and what `PLAN.md`'s step 5 removes.
2. **Every field read from an environment extension, in two halves.**
   * **2a**, everything but the hashes: mathlib-ci **#99** (`api-fingerprint/dumper`, open since
     2026-11-12). On hosted runners its dump took 28–41 s against step 1's 22–31 s, inside
     `post_steps`'s slack. A review found four bugs, fixed in `4fa379f` and `099bcb0`: `x` made
     directional by the order of `to_dual`'s entries, a constructor or field taking its type's
     `g`, `l` and `src` never compared, and a structure in the test dump. `mt`, which
     declarations are `meta`, joined it in place of mathlib-ci #83.
   * **2b**, the structural hashes `t`, `te`, `v`, `nu` and `uo`, on `api-fingerprint/hasher`
     (`0d29ef5`, pushed, no PR). Interpreted under `lean --run` the hasher made `post_steps` 2
     to 5 minutes longer; as a compiled executable it took 15–20 s.
   * **The comparator's 2a half**: mathlib-ci **#101** (`api-fingerprint/comparator`, a draft
     on #99's branch), 950 lines against the prototype's 2,102, classifying every recording
     as the prototype does at 2a's fields (`shippedCheck.py`).
3. **`--pp`**, pretty-printed types for the statement tiers, and 4. **`semhash`**, were never
   built as steps. 5. **The cleanup** carries over into `PLAN.md`'s step 5.

## The Python architecture (2026-11-19 to 11-28)

From the discussion of #99 with its reviewer: three stages meeting in files, a file per
process (a compiled core reading Lean's extensions, and a `lean --run` script for Mathlib's),
the feature as the unit of code, and the analysis as Explain then Compare. A probe
(`coreProbe/`) showed that a compiled executable reads the extensions as `lean --run` does.
**PR 1** was built on `api-fingerprint/core`: the `apidump/` package, the Python `apidiff/`
engine with names, and the rendering, equal to #99 and #101 on every recording at names'
fields. It was split: **PR 0** (`api-fingerprint/refactor`) rebuilt master's dumper and
`declsDiff.py` on the architecture with no visible change, the same bytes on all of `Mathlib`
and on every recording, and was timed on hosted runners; PRs 1a to 1c were to add the rest of
names and the new comment.

## Why they gave way (2026-11-27 and 28)

An outside "constant checker" that reads the merge base's oleans led to the olean probe
(`FINDINGS.md`, *Phase 3*). It showed that statements can be graded in the head's environment,
and that the base's whole environment imports from the head's build and the base's archives of
the modules that differ. So the dump, its hashes, `--pp` and `semhash` were no longer needed to
compare two sides, and a tool that reads both sides needs only what Cache serves, locally as in
CI. The user chose that tool, (d), on 2026-11-28 (`PLAN.md`, *Decisions*).

What carried over: the three stages, with the delta between the analysis and the rendering;
Explain then Compare; the feature as the unit of code; the phrasebook and the profile; the
Python core's engine, names and renderer, ported to Lean byte for byte; and the prototype, #99
and #101 as the reference for the features. What did not: dump files and their versioned
fields, a Python tree beside the Lean one, PR 0 (held), PRs 1a to 1c (ported instead), and
steps 2b to 4.

## Dropped with the dump

To-do items of the earlier plans that the tool makes moot:
* comparing `a` across field versions, headers for the fixtures, the dump's Lean version in its
  header: the tool reads both sides itself, and refuses a base from another toolchain;
* the hold-backs for dumps without `t`: removed instances listed rather than flagged, a
  deprecated alias renamed paired by its target alone, and "removed or renamed";
* `ti`, a type hash with instance-implicit arguments erased, and the wording of the tier T2:
  the checker's `inst` flag tells an instance path from a coercion swapped;
* a module-row field for each public `.olean`'s hash: the index carries all three hashes;
* scoping `--pp` to the declarations whose type hash moved;
* a cited matcher hashed by its content, `_unsafe_rec` hashed for a `partial def`, and
  `semhash`'s `max` and proofs: these go into the review of the hasher's choices before the
  statements feature (`PLAN.md`, *Open questions*).
