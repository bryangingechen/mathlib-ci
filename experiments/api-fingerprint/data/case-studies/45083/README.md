# Case study: #45083, `perf: lower prio of expensive instance`

| | |
|---|---|
| PR | [#45083](https://github.com/leanprover-community/mathlib4/pull/45083), by fpvandoorn, from a fork; open, approved for maintainer merge, when recorded on 2026-11-05 |
| head | `5a3acccee358` (2026-10-20): the PR's newest commit, and the newest whose `Build` succeeded |
| base | `bbe3db288201` (2026-10-20), its merge base with master |
| toolchain | v4.36.0-rc1 |
| size | 1 module modified, `Mathlib/Algebra/Order/Quantale.lean`; +2 −5 lines |
| run | 62 s with `caseStudy.sh 45083 WORKTREE OUTDIR`, with no local compile: the head's one changed olean came from the fork's cache scope |

The PR makes two changes to `Quantale.lean`:

* **It lowers the priority of the two instances** that `IsQuantale α` provides,
  `MulLeftMono α` and `MulRightMono α`, from the default 1000 to 90. A bot had reported that
  #38489 slowed down the build. #38489 (`4dc3912`, 2026-10-20) made
  `Topology/Algebra/InfiniteSum/Order.lean`, the only module that imports `Quantale` directly,
  import it. The author, on the PR: "The only suspicious thing looked like the import [...] and
  the most likely culprit was an instance in that import. There were only 2 (dual) instances,
  so I tried to lower their impact in a few ways." `!bench` on the first commit, `532fdde`,
  which changes only the priorities, gave −0.10% instructions for the whole build.
* **It removes a `variable` block** at the top of `section Zero`, as superfluous: "these
  variables were already declared". That came in the second commit, `5a3accc`.

`45083.md` is the report: the `#### Declarations diff (Lean)` section that the comparison would
put in the PR's summary comment.

## Result

**Shape: mixed (binder permutations + attribute changes).** 4 instances lowered to priority 90;
4 lemmas whose arguments are now in another order (T3r). Half of each are additive copies,
listed under their sources, so the report reads "2 statements with arguments reordered (+2
generated copies); 2 attribute changes (+2 generated copies)". **Nothing needs attention**,
which is right. When first recorded, the 4 lemmas read as "statements changed" (T4), and each
priority change as two attributes; see *What it says about the tool*.

CI's Lean declarations diff for the same commit, in the PR's summary comment, says "+0 / −0,
_No declaration differences._" That is true of names, since both changes keep every name.
CI's regex diff shows the two `instance` lines changing, because they are declaration headers.
Neither shows the additive copies of the instances, or the four lemmas, whose own lines did not
change.

### Four instances lowered to priority 90

| instance | at the base | at the head |
|---|---|---|
| `Quantale.instMulLeftMono` (line 156 at both commits) | `instance:1000` | `instance:90` |
| `Quantale.instMulRightMono` (line 162) | `instance:1000` | `instance:90` |
| `AddQuantale.instAddLeftMono`, generated from `Quantale.instMulLeftMono` | `instance:1000` | `instance:90` |
| `AddQuantale.instAddRightMono`, generated from `Quantale.instMulRightMono` | `instance:1000` | `instance:90` |

`@[to_additive]` copies the source's priority to the instance it generates
(`Mathlib/Tactic/Translate/Core.lean:573` at the base), so the PR lowers four instances, not
two. That matches its intent. The instances' types and proofs are unchanged: the type hash and
`semhash`'s hashes are the same on both sides.

### Four lemmas with their binders in another order

| lemma | at the base | at the head |
|---|---|---|
| `Quantale.bot_mul` | `∀ {α : Type u_3} [Semigroup α] [CompleteLattice α] [IsQuantale α] {x : α}, ⊥ * x = ⊥` | `∀ {α : Type u_1} {x : α} [Semigroup α] [CompleteLattice α] [IsQuantale α], ⊥ * x = ⊥` |
| `Quantale.mul_bot` | likewise, `x * ⊥ = ⊥` | likewise |
| `AddQuantale.bot_add`, generated from `bot_mul` | likewise, `⊥ + x = ⊥` | likewise |
| `AddQuantale.add_bot`, generated from `mul_bot` | likewise, `x + ⊥ = ⊥` | likewise |

(Instance binder names left out; the report has them.) At the base, `section Zero`
(line 183) opened with

```lean
variable {α : Type*} [Semigroup α] [CompleteLattice α] [IsQuantale α]
variable {x : α}
```

which shadowed the `variable`s of `namespace Quantale` (lines 106–107):

```lean
variable {α : Type*} {ι : Type*} {x y z : α} {f : ι → α}
variable [Semigroup α] [CompleteLattice α] [IsQuantale α]
```

These declare the same binders in another order. With the shadowing block gone, the lemmas take
the namespace's order, so `{x : α}` now comes before the three instance arguments. The
universe is now `u_1`; the shadowing `Type*` had made a third one, `u_3`, after `α`'s `u_1`
and `ι`'s `u_2`.

So the block was not quite superfluous. `@Quantale.bot_mul α _ _ _ a` at the base is
`@Quantale.bot_mul α a _ _ _` at the head. Named arguments, such as `(x := a)`, and every use
that leaves the implicit arguments to unification work as before. Mathlib never refers to any
of the four with `@`, or by its qualified name at all, and all four are `simp` lemmas. The PR
built, so nothing in Mathlib broke. Code downstream that passes the arguments positionally
would break. That is not a reason to change the PR. But the API did change in a way the
description does not mention, and only a comparison of statements shows it. The shadowing block
came with the lemmas, in #19811 (`d9df436`, 2024-12-09).

## What it says about the tool

* **It sees what a diff of names cannot.** Here every change keeps its name. CI's Lean diff
  reports nothing, and its regex diff shows only the two instance headers. The comparison
  names all eight declarations, says what changed on each, and gives a shape that tells a
  reviewer a "perf" PR also reordered the arguments of four lemmas.
* **T4 overstated a reordered telescope, and now has a tier below it.** When first recorded
  (commit `c9055f6` of this repository), the four lemmas were filed under "statements changed
  under the same name", the class for a lemma that now says something else, each with a full
  statement diff. They say the same thing with their arguments in another order. T3, "binders
  permuted", recognises only two single-letter variables swapping roles, which is what
  `to_dual` produces. So reorders now have a tier of their own, T3r (`DESIGN.md`, *Statement
  tiers*). It splits the leading telescope of `s` into one binder per name, and compares the
  binders as a multiset and the bodies exactly, up to the names of universes and of instance
  binders. The four lemmas now read

  > `Quantale.bot_mul` — `{x : α}` now before `[Semigroup α]`; explicit arguments keep their order

  under *arguments reordered under the same name (T3r)*, and *binder permutations* in the
  shape instead of *statement changes*. It belongs beside T3, not with noise: `@` uses still
  break. No other recording changed. #42362's 14 role swaps are still T3, and the 9 T4s left
  in the other recordings are not reorders.
* **The statement diff showed a difference the hash ignores.** `Type u_3` → `Type u_1`
  appeared on every line. The type hash numbers universes by first appearance
  (`FINDINGS.md`, *Moves rename universes*), so that difference is not what changed the hash.
  T3r items have no diff, so this no longer shows here. A T4 diff still prints universes as
  they are.
* **A priority change now says so.** When first recorded, each instance read
  `+instance:90 −instance:1000`: right, but two attributes. It now reads "instance priority
  1000 → 90". A change of reducibility likewise names both levels (`DESIGN.md`,
  *Attributes*).
* **Generated copies are listed under their source.** The two additive instances were two
  more changes, and the two additive lemmas two more reorders, though `@[to_additive]` made
  each from a declaration the PR changed in the same way. Now each source reads, for example,

  > `Quantale.instMulLeftMono` — instance priority 1000 → 90 _(likewise
  > `AddQuantale.instAddLeftMono`, generated from it)_

  and the headline counts the copies apart. A copy is folded only if it is generated from its
  source (`x` and `g`) and changed the same way: the same note for an attribute change, the
  same binder positions moved for a reorder.
* **The rollout steps.** With step 2's fields (no `s`), the comment lists the four lemmas
  under "statements changed" with no diff, and a reviewer has to go to the source to find out
  it is a reorder. Step 3's `s` makes them T3r, with what moved, and the shape's *statement
  changes* becomes *binder permutations*, and the additive lemmas fold under their sources.
  The priority changes read in words, with their copies folded, from step 2: they need only
  `a`, `x` and `g`. Step 4's `semhash` changes nothing here, because nothing is renamed. Its statement hash is not blind to binder order,
  so on its own it would not clear the four lemmas either.

## Files

* `45083.{base,head}.jsonl`, `45083.{base,head}.sem.jsonl`: the dumps, pruned to the rows the
  comparison reads (`pruneDumps.py`), 2.4 KB of 23.7 KB each.
* `45083.report.txt`, `45083.md`, `45083.json`: the comparison, derived from them by
  `regenFixtures.sh`.
