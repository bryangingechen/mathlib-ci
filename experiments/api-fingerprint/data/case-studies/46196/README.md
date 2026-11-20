# Case study: #46196, `chore: do not exempt Subtype or Fin from the numeric projections linter`

| | |
|---|---|
| PR | [#46196](https://github.com/leanprover-community/mathlib4/pull/46196), by thorimur, from a fork; merged by bors as `4dbecbe2ebe` on 2026-11-19, with the same diff as the head recorded |
| head | `a055f0b5e13f` (2026-11-19), chosen by hand |
| base | `d33c49ca4387` (2026-11-19), its merge base with master |
| toolchain | v4.36.0 on both sides |
| size | 1,370 modules modified, none added or deleted; +6,514 −6,132 lines, 5,073 hunks |
| run | 976 s with `caseStudy.sh 46196 WORKTREE OUTDIR a055f0b5e13f`, by the user on 2026-11-19, oleans from the fork's cache; 93,736 declarations on each side. `semhash` was built for v4.36.0 on first use |

The numeric projections linter flags `x.1` and `x.2` where a structure has named fields. The PR
takes ``Subtype`` and ``Fin`` off the linter's list of exempt structures, one line in
`Mathlib/Tactic/Linter/NumericProjection.lean`. Everything else is the sweep that follows,
done by `scripts/runSkimmer.sh` and by hand: `x.1` becomes `x.val` and `x.2` becomes
`x.property`. 6,253 of the changed lines mention `.val` or `.property`. On a `Subtype` or a
`Fin` the two spellings are the same projection, so the sweep should change no term.

## Result

**Shape: statement changes.** 1 definition body changed; 4 proofs changed. Nothing needs
attention. Not counted as changes: 5 statements that differ "only in instance paths" (T2).

**In 1,370 modules, the report finds where the sweep did change a term, and the T2 label hides
5 of them.** The term changed where the type is a synonym for a subtype that defines its own
`val`:

* `ℕ+` is `{n : ℕ // 0 < n}`. `n.1` is `Subtype.val n`. Generalised field notation finds
  `PNat.val` first, so `n.val` is `PNat.val n`.
* `𝓞 K` is a subtype too. `x.val` is `NumberField.RingOfIntegers.val x`, an `abbrev` for
  `algebraMap (𝓞 K) K x`.

`PNat.val` and `RingOfIntegers.val` are both `@[coe]`, and so is `Subtype.val`. All three print
as `↑`.

* **5 statements now use a different coercion, not a different instance path** (*Five
  statements under "instance paths"*).
* **The one definition body changed is the same swap**, in `instReprPNat`.
* **1 of the 4 proofs changed is an effect of it**: `inertiaDeg_eq_of_not_dvd`. The other 3
  are `aesop` proofs that no line touched.

The PR's own change, to the linter, cannot be seen (*What the report cannot show*). At steps 2a
and 2b the report reads "no API change".

## Five statements under "instance paths"

| statement | module | written, base → head | constant |
|---|---|---|---|
| `divisorsAntidiagonalFactors_eq` | `NumberTheory.TsumDivisorsAntidiagonal` | `(…).1.1 * (…).2.1 = n` → `(…).1.val * (…).2.val = n` | `Subtype.val` → `PNat.val` |
| `sigmaAntidiagonalEquivProd_symm_apply_fst` | `NumberTheory.TsumDivisorsAntidiagonal` | `… = x.1.1 * x.2.1` → `… = x.1.val * x.2.val` | `Subtype.val` → `PNat.val` |
| `sigmaAntidiagonalEquivProd_symm_apply_snd` | `NumberTheory.TsumDivisorsAntidiagonal` | `… = (x.1.1, x.2.1)` → `… = (x.1.val, x.2.val)` | `Subtype.val` → `PNat.val` |
| `IsPrimitiveRoot.coe_toInteger` | `NumberTheory.NumberField.Cyclotomic.Basic` | `hζ.toInteger.1 = ζ` → `hζ.toInteger.val = ζ` | `Subtype.val` → `RingOfIntegers.val` |
| `NumberField.house.exists_ne_zero_int_vec_house_le` | `NumberTheory.NumberField.House` | `house (ξ l).1 ≤ …` → `house (ξ l).val ≤ …` | `Subtype.val` → `RingOfIntegers.val` |

Both sides print `↑(…)`, so `s` is the same and `t` differs. That is T2, which the comparator
words "pretty-prints identically (instance-path difference)" and does not count. None of the
five is an instance, and none of the differences is in an instance argument.

**They are real changes.** `rw` and `simp` match on the head constant. `rw [coe_toInteger]` now
rewrites `RingOfIntegers.val hζ.toInteger` and no longer `Subtype.val hζ.toInteger`. The new
forms are likely the better ones, since `PNat.val` and `RingOfIntegers.val` are the coercions
the rest of their APIs are stated with. The PR's own diff shows the effect.
`inertiaDeg_eq_of_not_dvd` rewrites with `← (zeta_spec m ℚ K).coe_toInteger` and then
`← RingOfIntegers.minpoly_coe ζ`, and its `simp [ζ]` after that is gone.

The earlier recordings' T2s were instance paths: #45277's 54 (`instQuiverArrow` →
`CategoryStruct.toQuiver`) and #45526's 21. No other recording has any. This is the first case
where T2 holds something else, and the first sign that T2 is not only noise.

**What would tell the two apart.** An instance path differs only in arguments at
instance-implicit positions. A swapped coercion changes the function applied. A type hash with
every instance-implicit argument erased, `ti`, would hold for the first and move for the
second, as `te` erases levels to tell a universe change from an instance path. **Proposed**
(`STATUS.md`, item 5): a dumper field, checked on #45277's and #45526's 75 T2s, which should
keep `ti`, and on these 5, which should not. Until then, the note could stop naming a cause,
for example "pretty-prints identically: an instance path, or a coercion that prints as `↑`".

## The definition body: `instReprPNat`

```diff
 instance : Repr ℕ+ :=
-  ⟨fun n n' => reprPrec n.1 n'⟩
+  ⟨fun n n' => reprPrec n.val n'⟩
```

This is the same swap, `Subtype.val` → `PNat.val`, in a body. `PNat.val` is `Subtype.val` by
definition, so `repr` prints the same. The item is real and harmless. It is the one definition
in the 1,370 modules whose term changed.

**Rightly not listed: `PNat.strongInductionOn`**, whose `termination_by n.1` became
`termination_by n.val`. The measure is inside the well-founded proof, which the dumper's `v`
erases, so `v` held. `semhash`'s `pi` moved for it and for `PNat.caseStrongInductionOn`, which
is built on it. It also moved `PNat.strongInductionOn.eq_def`, which is realised on demand. The
comparator reads `semhash` only where the dumper's hashes moved too.

## Proofs

Of the 4 proofs changed, the PR's diff touches 1: `inertiaDeg_eq_of_not_dvd`, above
(`proofsTouched.py`, with every span). Step 4's rule keeps that one (`STATUS.md`, item 4).

The other three are `Finset.Icc_map_sectR`, `Finset.Ioo_map_sectL` and `Finset.uIcc_map_sectR`,
in `Order.Interval.Finset.Basic`. Each is proved by `aesop (add safe forward [le_antisymm])`,
and none of their lines changed. Their `pf` moved while `st` and `pi` held. So either `aesop`'s
term is another, or it cites a constant whose `pi` moved. 10 declarations in the dumped
modules have a `pi` that moved, and none is one these proofs would cite. So if the cause is a
cited constant, that constant is in a module the PR did not touch, and no dump has it. This
was not traced, since it needs Lean at both commits. Step 4's rule leaves the three out, as it
should.

## What the report cannot show

The PR's purpose is one line, in which `upstreamAllowed` loses ``Subtype`` and ``Fin``.
`upstreamAllowed` is not `public` in a module file, so it is private, and private declarations
are not dumped (`DESIGN.md`). `allowsNumericProj` is public and calls it. Its own term is
unchanged, so `v` held. `semhash`'s `pi` resolves the call by content, and it moved, which
the comparator does not read here (above). So the report says nothing about the linter. That
is right for an API diff, since a linter's behaviour is not API. The PR's title says it.

## At steps 2a and 2b, and the shipped comparator

At both, the report reads "no API change" and its headline is "No declaration, attribute or
docstring changed (statements, definition bodies and theorem proofs are not compared)." 2b has
`t`, but it does not report a statement whose `te` differs. It also does not compare `v`. So
the five statements and the body wait for step 3's `s` and step 4. The headline's parenthesis
says so. `shippedCheck.py` finds that #101's comparator classifies the recording as the
prototype does at 2a. `enginePortCheck.py` and `renderPortCheck.py` find the same of the
rework's engine and rendering at names' fields.

## What it says about the tool

* **On a sweep that should change no term, the report finds the 6 declarations whose terms
  changed**, out of 5,073 hunks in 1,370 modules. A reviewer would otherwise have to read every
  `.val` and know which types define their own.
* **T2 is not only instance paths.** A coercion swapped for another prints the same. Five such
  swaps are counted as noise here (*Five statements under "instance paths"*). `ti` is proposed
  to tell them apart.
* **Nothing is flagged, which is right.** No name was removed, renamed or deprecated.
* **3 of the 4 proofs changed are `aesop` proofs no line touched.** Step 4's rule leaves them
  out.
* **A change behind a private declaration is invisible**, here the PR's whole purpose. `semhash`
  sees through the call. The dumper does not.

## Files

* `46196.{base,head}.jsonl`, `46196.{base,head}.sem.jsonl`: the dumps, pruned to the rows the
  comparison reads (`pruneDumps.py`): 0.33 MB of the full 113.5 MB.
* `46196.report.txt`, `46196.md`, `46196.json`: the comparison, derived from them by
  `regenFixtures.sh`.
