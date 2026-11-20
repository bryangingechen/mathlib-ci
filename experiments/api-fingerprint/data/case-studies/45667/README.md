# Case study: #45667, `fix(Tactic): improve metadata handling in a dozen tactics`

| | |
|---|---|
| PR | [#45667](https://github.com/leanprover-community/mathlib4/pull/45667), by amellendijk, from a fork; open when recorded on 2026-11-20, labelled `t-meta`, `LLM-generated`, `maintainer-merge` and `awaiting-author` |
| head | `4d26ba52ae3a` (2026-11-11), the newest commit whose Build succeeded, which is also the PR's last |
| base | `5f44e8099aaf` (2026-11-03), its merge base with master, the reference commit of CI's comment |
| toolchain | v4.36.0-rc2 on both sides |
| size | 12 modules modified under `Mathlib/Tactic/`, none added or deleted; +20 −13 lines there, and +123 −1 in two test files under `MathlibTest/` |
| run | 89 s with `caseStudy.sh 45667 WORKTREE OUTDIR`, on 2026-11-20, oleans from the fork's cache; 380 declarations on each side, 199 of them `meta` |

The PR fixes tactics that match on an expression without first stripping its metadata. The
usual cause is `Expr.getAppFnArgs`, which expects the outer `mdata` gone. Each fix adds
`consumeMData` or `cleanupAnnotations` before a match, in 16 functions. Two of the PR's own
examples, which failed before:

```lean
example (n m : ℕ := 3) (h : n < m) : n ≤ m := by linarith
example : 0 ≤ x ^ (ofNat(nat_lit 2) : ℕ) := by positivity
```

No statement, name, attribute or docstring changes. It is the first recording whose every
change is in tactic code.

## Result

**Shape: statement changes.** 11 definition bodies changed. Nothing needs attention, and
there are no T2, T3 or T4 statements.

* **The 11 bodies are 11 of the 16 functions the PR edits** (*Sixteen functions, eleven
  listed*), each correctly listed.
* **The other 5 are recursive `partial def`s, whose code no field sees** (*The five not
  listed*).
* **Every one of the 16 is `meta`**, code for the elaborator. So "statement changes", the
  shape's name for a body changed, says something the PR does not do (*The shape of a
  tactic PR*).

At steps 2a and 2b the report reads "no API change". CI's step-1 comment on the head says "No
declaration differences."

## Sixteen functions, eleven listed

| function | module (`Mathlib.Tactic.`) | the fix | dumped as | listed |
|---|---|---|---|---|
| `Mathlib.Tactic.Abel.eval` | `Abel` | `let e := e.consumeMData` | `opaq` | no |
| `Mathlib.Tactic.applyFunTarget` | `ApplyFun` | `p.cleanupAnnotations.getAppFnArgs` | `def` | yes |
| `Mathlib.Tactic.Basify.elimEntryFor?` | `Basify` | `ty.cleanupAnnotations.getAppFn` | `def` | yes |
| `Mathlib.Tactic.Basify.opsFor` | `Basify` | `ty.cleanupAnnotations.getAppFn` | `def` | yes |
| `Mathlib.Tactic.Basify.isAtom` | `Basify` | `let e := e.consumeMData` | `def` | yes |
| `Mathlib.Tactic.CancelDenoms.findCancelFactor` | `CancelDenoms.Core` | `e.consumeMData.getAppFnArgs` | `opaq` | no |
| `Lean.MVarId.casesType` | `CasesM` | `ty.cleanupAnnotations.headBeta` | `def` | yes |
| `Mathlib.Tactic.ComputeDegree.twoHeadsArgs` | `ComputeDegree` | `let pol := pol.consumeMData` | `def` | yes |
| `Lean.Elab.Tactic.getMemType` | `FinCases` | `type.cleanupAnnotations.getAppFnArgs` | `def` | yes |
| `Mathlib.Tactic.Linarith.isNNRealProp` | `Linarith.NNRealPreprocessor` | the type matched after `cleanupAnnotations` | `def` | yes |
| `Mathlib.Tactic.Linarith.isNatProp` | `Linarith.Preprocessing` | the type matched after `cleanupAnnotations` | `def` | yes |
| `Mathlib.Tactic.Linarith.isNatCoe` | `Linarith.Preprocessing` | `e.consumeMData.getAppFnArgs` | `def` | yes |
| `Mathlib.Tactic.Linarith.getNatComparisons` | `Linarith.Preprocessing` | `e.consumeMData.getAppFnArgs` | `opaq` | no |
| `Mathlib.MoveAdd.getAddends` | `MoveAdd` | `let sum := sum.consumeMData` | `opaq` | no |
| `Mathlib.Meta.Positivity.evalPow` | `Positivity.Basic` | `let b' := b.consumeMData` | `def` | yes |
| `Tactic.ReduceModChar.typeToCharP` | `ReduceModChar` | `t.cleanupAnnotations` | `opaq` | no |

Each listed function has the same `t` on both sides and another `v`. Its `semhash` `pi` moved
too. Checked against the diff: each change is the one line or two in the table, and nothing
else in its function moved.

**Rightly not listed:** 6 more declarations whose `pi` moved but whose `t` and `v` held:
`Basify.generalizeAtoms`, `Basify.isRegisteredType`, `ComputeDegree.splitApply`,
`Linarith.natToInt`, `Linarith.defaultPreprocessors` and `elabCasesType`. Each calls a
function the PR changed, and `pi` resolves a cited constant by content. The comparator reads
`semhash` only where the dumper's hashes moved too, as on #46196.

## The five not listed

`Abel.eval`, `findCancelFactor`, `getNatComparisons`, `getAddends` and `typeToCharP` are
`partial def`s that call themselves. Lean adds such a definition as an `opaque` whose value is
an inhabitant of its type, built by `mkInhabitantFor` (`addAndCompilePartial`,
`Lean/Elab/PreDefinition/Main.lean`, v4.36.0). The code goes into `eval._unsafe_rec`, which
the compiler compiles in the opaque's place (`Lean/Compiler/LCNF/ToDecl.lean`). The dumper
writes `v` as null for every opaque, since `ConstantInfo.value?` returns an opaque's value only
with `allowOpaque`, and that value would not depend on the code anyway. It skips `_unsafe_rec`
as an internal name. So all 5 have `v` null on both sides, and the same `pi`.

A `partial def` that does not call itself is added as an ordinary definition, with its code
as its value (`isNonRecursive`, same file). That is why `isNatProp` and `isNNRealProp`, both
`partial def`, are listed. In the 12 modules, 18 of the 30 `partial def`s call themselves and
are dumped as `opaq`. The PR edits 5 of them.

**What would see them, probed 2026-11-20.** `_unsafe_rec` is in the environment the dumper
imports, as a `partial` definition whose value is the code. `unsafeRecProbe.lean` imported each
side as the dumper does and hashed the value at each opaque's `Compiler.mkUnsafeRecName`, with
`Expr.hash`. Of the 18, exactly the PR's 5 moved. On all of `Mathlib` at `5f78f9ce46f`
(v4.37.0-rc1), 164 of 340 opaques have one, 159 of them `meta`, and 219 more constants have
an `@[implemented_by]`, whose target hides code the same way when it is `unsafe`. So `v` for
such an opaque could hash its `_unsafe_rec`. That is a dumper change, and worth making only if
tactic code is listed at all (below). Not decided.

**That change, and a gap it leaves, on a pair made for them** (`pair/`, 2026-11-20). Two
one-module projects on v4.36.0-rc2 declare the same six names. v2 changes the code of `pRec`,
a recursive `partial def`; only a `match` pattern of `pPat`, another, and of `dPat`, an
ordinary `def`; and `oImpl`, the `unsafe` implementation of the opaque `oSafe`. `pSame`, a
recursive `partial def`, and `callers`, which cites all five, are the same. Each side was
dumped by the dumper as it is, with `unsafeRec.diff` (`v` for an opaque hashes its
`_unsafe_rec`, with the dumper's own hasher), and with that and `matcher.diff` (below).
`semhash` ran as `caseStudy.sh` runs it.

| | v2 changes | `v` | with `unsafeRec.diff` | with both diffs | `pi` |
|---|---|---|---|---|---|
| `pRec` | its code | null | moved | moved | held |
| `pPat` | a pattern | null | held | moved | held |
| `dPat` | a pattern | held | held | moved | moved |
| `oSafe` | its implementation | null | null | null | held |
| `pSame` | nothing | null | held | held | held |
| `callers` | nothing | held | held | held | moved |

No other field moved, with any of the three dumpers.

**A change only to a `match` pattern is not in `v`, for any definition.** Lean puts the
patterns in an auxiliary `foo.match_k`. `foo`'s value, or its `_unsafe_rec`'s, cites it by
name (`v1.inspect.tsv`), the dumper's hasher hashes a cited constant by its name, and the
dumper skips `foo.match_k` as an internal name. `pi` sees `dPat`'s, since `semhash` resolves a
cited constant by its content, but every caller's `pi` moves with it. That is why the
comparator lists no `pi` that moves alone. `matcher.diff` hashes a cited matcher by its
content (`Meta.isMatcherCore`, its value at the cited universes), and sees both. Not
measured: its cost on all of `Mathlib`, since the hasher does not memoise and hashes a matcher
again at each citation, and whether any recorded PR has such a change. Not decided
(`STATUS.md` item 5).

**An `unsafe` implementation is not seen either.** The dumper skips an `unsafe` definition,
and the opaque's own value does not depend on it. How many of `Mathlib`'s 219
`@[implemented_by]` targets are `unsafe` was not counted.

## The shape of a tactic PR

All 16 functions are `meta` (`mt`), and so are the 6 callers above. A `meta` definition runs
in the elaborator. The compiler refuses a definition that is not `meta` whose code uses one
(`checkMeta`, `Lean/Compiler/LCNF/Visibility.lean`). So these 11 body changes change what
`linarith`, `positivity`, `basify` and the rest do: which goals they close, and with what
proof terms. They change no term that a declaration of the library's API contains.

The report files a changed body under the shape component "statement changes"
(`compareApi.py`, the `value` class), so the PR's shape reads "statement changes". No
statement changed. **Proposed, not decided:** list a `meta` definition's changed body in a
class of its own, for example "tactic code changed", with its own shape component. Or leave
`meta` bodies out, as the five above already are by accident. `mt` is in 2a's dumper, so
either could be done in the comparator. The bodies are compared only from step 4, so nothing
is needed before then.

The PR's purpose, tactics that see through metadata, shows in its tests:
`MathlibTest/Tactic/MData.lean`, new, and `MathlibTest/Tactic/Basify.lean`. No dump covers
`MathlibTest`. That is right for an API diff.

## At steps 2a and 2b, and the shipped comparator

At both, the report reads "no API change". At 2a the headline is "No declaration, attribute
or docstring changed (statements, definition bodies and theorem proofs are not compared)."
2b's adds "statement" to what did not change. Neither compares `v`. `shippedCheck.py` finds
that #101's comparator classifies the recording as the prototype does at 2a.
`enginePortCheck.py` and `renderPortCheck.py` find the same of the rework's engine and
rendering at names' fields.

**Found here and fixed (`95ca14c`): a headline that claimed proofs had been compared.** The
recording is pruned to its 17 changed definitions, so its dumps hold no theorem. The
headline's "and no proof term either" needed every theorem to have a proof hash, which held
vacuously. So at 2a and 2b the pruned dumps read "…, and no proof term either (statements and
definition bodies are not compared)". The full dumps, with 117 theorems, said proofs are not
compared. `pruneDumps.py` checks the classification and the outputs with every field, where
the shape is not "no API change", so it let this through. `renderPortCheck.py` found the
rework's headline different on this recording alone. Some row must now carry a proof hash
too.

## What it says about the tool

* **On a tactic PR, the report lists the changed functions it can see, and only those.** 11
  of the 16, each real, with no noise: no statement, attribute or docstring moved in the 12
  modules.
* **Recursive `partial def`s are invisible**: 18 of the 30 in these modules, and 5 of the
  PR's 16 functions. Their code is in an internal `_unsafe_rec`, not in their value. A
  probe finds it there, and its hash moves for exactly these 5. On a pair, `v` taken from it
  with the dumper's own hasher moves for a change to the code.
* **A change only to a `match` pattern is not in `v`**, in a recursive `partial def` or an
  ordinary `def`, found on the same pair. Hashing a cited matcher by its content sees it. Not
  measured on `Mathlib`.
* **"Statement changes" is the wrong name for a PR that changes only `meta` code.** A class of
  its own is proposed.
* **Nothing is flagged, which is right.** No name was removed, renamed or deprecated.
* **A recording with no theorem found a vacuous claim in the headline**, now fixed.

## Files

* `45667.{base,head}.jsonl`, `45667.{base,head}.sem.jsonl`: the dumps, pruned to the rows the
  comparison reads (`pruneDumps.py`): 17 declarations and 12 modules, 17 KB of the full
  370 KB. The 5 opaques are not among them, since every field of theirs is the same on both
  sides.
* `45667.report.txt`, `45667.md`, `45667.json`: the comparison, derived from them by
  `regenFixtures.sh`.
* `unsafeRecProbe.lean` and `45667.{base,head}.unsaferec.tsv`: the `_unsafe_rec` probe, run on
  the 12 modules.
* `pair/`: the pair. `v1/` and `v2/` are Lake projects of one module, `UnsafeRecTest`.
  `inspect.lean` and `{v1,v2}.inspect.tsv`: every constant Lean made, internal ones included.
  `unsafeRec.diff` and `matcher.diff`: the two changes, each against `apiFingerprint.lean` at
  `8c2466e`. `{v1,v2}.{now,unsafeRec,both}.jsonl`: the dumps by the dumper as it is, with the
  first diff, and with both. `{v1,v2}.sem.jsonl`: `semhash`'s. `{v1,v2}.probe.tsv`: the probe
  on the pair.

The probe was run by hand in `.worktrees/api-probe` at each side, after `cache get` for the 12
modules, and with `--all Mathlib` in `.worktrees/arch-master`:

```bash
lake env lean --run data/case-studies/45667/unsafeRecProbe.lean MOD… > OUT.unsaferec.tsv
```

The pair, for each of `v1` and `v2`, with `DUMPER` the dumper as it is or with the diffs
applied by `patch`, and `SEMHASH` the build `caseStudy.sh` makes for v4.36.0-rc2. The dumper
imports Mathlib, so it runs in `.worktrees/api-probe`, which is on the same toolchain:

```bash
cd pair/v1 && lake build
lake env lean --run ../inspect.lean > ../v1.inspect.tsv
lake env lean --run ../../unsafeRecProbe.lean UnsafeRecTest > ../v1.probe.tsv
"$SEMHASH" --dir . --out ../v1.sem.jsonl --exact UnsafeRecTest
cd .worktrees/api-probe
LEAN_PATH=$(lake env printenv LEAN_PATH):PAIR/v1/.lake/build/lib/lean \
  lean --run DUMPER --out PAIR/v1.now.jsonl --exact UnsafeRecTest
```
