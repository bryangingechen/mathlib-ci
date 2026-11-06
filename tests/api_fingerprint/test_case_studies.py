"""Regression tests against the case studies in `data/case-studies/`: PRs run as CI would see
them, at their last green commit or at an earlier one kept for what it found, by `caseStudy.sh`,
and recorded by `recordCaseStudy.py`.

Each test pins something the case study's write-up (`README.md`) says the comparison found,
so that a classifier change which loses it shows up here first.
"""

from __future__ import annotations

import collections
import re

import pytest
from conftest import DATA_DIR

from compareApi import Delta, attach_sem, compare, headline, load, parse_date
from pruneDumps import paths

CASES = DATA_DIR / "case-studies"


def delta(label: str) -> Delta:
    lines = (CASES / "index.tsv").read_text().splitlines()
    cols = lines[0].split("\t")
    row = next(r for r in (dict(zip(cols, ln.split("\t"))) for ln in lines[1:]) if r["label"] == label)
    files = paths(CASES / label / label)
    base, bmods = load(files["base"])
    head, hmods = load(files["head"])
    attach_sem(base, files["base.sem"])
    attach_sem(head, files["head.sem"])
    return compare(base, head, bmods, hmods, parse_date(row["date"]))


class Test45083:
    """`perf: lower prio of expensive instance`, at `5a3acccee358`. CI's Lean diff says "No
    declaration differences": every name survives. The comparison finds two instances lowered
    to priority 90, and two lemmas whose binders came out in another order when a shadowing
    `variable` block was removed, each with an additive copy that changed the same way
    (`45083/README.md`)."""

    @pytest.fixture(scope="class")
    def d(self) -> Delta:
        return delta("45083")

    def test_shape_and_counts(self, d: Delta) -> None:
        assert d.shape() == "mixed: binder permutations + attribute changes"
        assert {c: len(its) for c, its in d.items.items() if its} == {"reordered": 2, "attrs": 2}
        assert headline(d) == ("2 statements with arguments reordered (+2 generated copies); "
                               "2 attribute changes (+2 generated copies).")
        assert d.warnings() == []

    def test_priorities_lowered_with_their_additive_copies(self, d: Delta) -> None:
        """`@[to_additive]` copies the instance priority, so four instances move, not two. The
        report says so in words, once per source, with the copy listed under it. Nothing else
        about them changed."""
        its = {it.name: it for it in d.items["attrs"]}
        assert {n: (it.note, it.copies) for n, it in its.items()} == {
            "Quantale.instMulLeftMono":
                ("instance priority 1000 → 90", ["AddQuantale.instAddLeftMono"]),
            "Quantale.instMulRightMono":
                ("instance priority 1000 → 90", ["AddQuantale.instAddRightMono"])}
        assert d.head["AddQuantale.instAddLeftMono"]["x"] == "Quantale.instMulLeftMono"
        for n in [*its, *(c for it in its.values() for c in it.copies)]:
            assert d.base[n]["a"] == ["instance:1000"] and d.head[n]["a"] == ["instance:90"], n
            assert {k: v for k, v in d.base[n].items() if k != "a"} == \
                   {k: v for k, v in d.head[n].items() if k != "a"}, n

    def test_arguments_reordered(self, d: Delta) -> None:
        """The four lemmas state the same thing with `{x : α}` moved before the instance
        arguments, and a universe renamed. They were T4, with a statement diff, until T3r: now
        each says what moved, and that positional uses are unaffected. The additive copies
        moved the same binders, so they are listed under their sources."""
        its = {it.name: it for it in d.items["reordered"]}
        assert {n: (it.note, it.copies) for n, it in its.items()} == {
            "Quantale.bot_mul": (NOTE, ["AddQuantale.bot_add"]),
            "Quantale.mul_bot": (NOTE, ["AddQuantale.add_bot"])}
        assert all(it.tier == "T3r" and not it.detail for it in its.values())
        assert len(d.tiers["T3r"]) == 4
        assert not d.items.get("statement") and not d.items.get("permuted")
        for n in [*its, *(c for it in its.values() for c in it.copies)]:
            # checked independently of the comparator's parser
            b, h = binders_and_body(d.base[n]["s"]), binders_and_body(d.head[n]["s"])
            assert b != h and sorted(b[0]) == sorted(h[0]) and b[1] == h[1], n
            assert "Type u_3" in d.base[n]["s"] and "Type u_1" in d.head[n]["s"], n


NOTE = "`{x : α}` now before `[Semigroup α]`; explicit arguments keep their order"


def binders_and_body(s: str) -> tuple[list[str], str]:
    """A pretty-printed `∀` type as its binder groups and its body, with universes renamed
    `u_1`, `u_2`, … by first appearance. Only for the simple types the tests above use."""
    us = list(dict.fromkeys(re.findall(r"\bu_\d+\b", s)))
    s = re.sub(r"\bu_\d+\b", lambda m: f"v_{us.index(m.group(0)) + 1}", s)
    binders, body = s.removeprefix("∀ ").split(", ", 1)
    return re.findall(r"[{(\[][^{}()\[\]]*[})\]]", binders), body


class Test45536:
    """`chore: rename nnnorm -> nnNorm`, at `2b37ec62a9af`: 570 deprecated aliases, each
    passing every check, and nothing that needs a reviewer. At `b30694d57edf` there were 24
    items, at `c2a115f5cd97` 16 and at `72bf0a4ee871` 9 (`Test45536At72bf0a4`); review fixed
    22 of them, and two named instances renamed are no longer flagged (`README.md`, *How it got
    here*)."""

    @pytest.fixture(scope="class")
    def d(self) -> Delta:
        return delta("45536")

    def test_shape_and_counts(self, d: Delta) -> None:
        assert d.shape() == "mixed: deprecations + docstring changes + instance renames"
        counts = {c: d.count(c) for c in ("removed", "renamed", "dep-misnamed", "deprecated",
                                          "dep-retargeted", "added", "inst-named", "doc")}
        assert counts == {"removed": 0, "renamed": 0, "dep-misnamed": 0, "deprecated": 570,
                          "dep-retargeted": 6, "added": 0, "inst-named": 2, "doc": 11}
        assert d.warnings() == []
        assert not d.items.get("statement")

    def test_every_deprecation_keeps_its_statement(self, d: Delta) -> None:
        """564 state what the old name did up to renamed dependencies, which only `semhash`
        sees; the other 6 mention no renamed constant."""
        tiers = collections.Counter(it.tier for it in d.items["deprecated"])
        assert tiers == {"T1s": 564, "T1": 6}
        assert all(it.note.endswith("(new name)") for it in d.items["deprecated"])

    def test_fixed_since_b30694d(self, d: Delta) -> None:
        """The 7 additive lemmas lost with their alias's missing `@[to_additive]`, and the
        `simps` lemma, are now plain deprecations of their new names."""
        dep = {it.name: it for it in d.items["deprecated"]}
        for n in ["eq_zero_or_nnnorm_pos", "indiscreteTopology_iff_forall_nnnorm_eq_zero",
                  "nndist_eq_nnnorm_neg_add", "nndist_eq_nnnorm_sub", "nnnorm_multiset_sum_le",
                  "nnnorm_sum_le", "nnnorm_sum_le_of_le", "nnnormHom_apply"]:
            assert dep[n].note.endswith("(new name)") and not dep[n].warn, n

    def test_fixed_since_c2a115f(self, d: Delta) -> None:
        """`72bf0a4` names the old additive form on five multiplicative aliases, and `5519e27`
        on the last two, so the seven additive names are plain deprecations, and the names made
        in their place are gone."""
        dep = {it.name: it for it in d.items["deprecated"]}
        made = {"nnnorm_add_le": "nnnorm_add_le'", "nnnorm_neg": "nnnorm_neg'",
                "nnnorm_zero": "nnnorm_zero'", "nnnorm_natAbs_smul": "nnnorm_nsmul_natAbs",
                "nnnorm_isUnit_zsmul": "nnnorm_zsmul_isAddUnit",
                "nnnorm_abs_zsmul": "nnnorm_zsmul_abs",
                "mem_closedBall_iff_nnnorm": "mem_closedBall_iff_nnorm"}
        for n, a in made.items():
            assert dep[n].note == f"alias → {n.replace('nnnorm', 'nnNorm')} (new name)", n
            assert not dep[n].warn and a not in d.head, n

    def test_fixed_since_72bf0a4(self, d: Delta) -> None:
        """`2b37ec6` qualifies the target of each of the seven aliases that resolved past a
        `protected` lemma, so each now points at the declaration that states what it did."""
        dep = {it.name: it for it in d.items["deprecated"]}
        for n in WRONG_TARGET_AT_72BF0A4:
            intended = n.rsplit(".", 1)[0] + "." + n.rsplit(".", 1)[1].replace("nnnorm", "nnNorm")
            assert d.head[n]["al"]["of"] == intended, n
            assert dep[n].note == f"alias → {intended} (new name)", n
            assert not dep[n].warn and not dep[n].old_stmt_at, n
            assert d.base[n]["s"] == d.head[intended]["s"], n

    def test_no_deprecation_drops_protected(self, d: Delta) -> None:
        """`2b37ec6` made `Circle.nnnorm_smul` and `MeasureTheory.Lp.coe_nnnorm` protected
        again, the last two of the 11 that lost it at `b30694d`."""
        dep = d.items["deprecated"]
        assert [it.name for it in dep if d.base[it.name]["p"] != d.head[it.name]["p"]] == []
        assert all(d.head[n]["p"] for n in WRONG_TARGET_AT_72BF0A4)

    def test_named_instances_renamed_are_listed_not_flagged(self, d: Delta) -> None:
        """A reviewer noted that the style guide does not require deprecating manually named
        instances."""
        its = d.items["inst-named"]
        assert {it.name: it.refs[0] for it in its} == {
            "NormedField.denselyOrdered_range_nnnorm": "NormedField.denselyOrdered_range_nnNorm",
            "ULift.nnnorm": "ULift.nnNorm"}
        assert not any(it.warn for it in its)

    def test_older_deprecations_re_pointed(self, d: Delta) -> None:
        """The rename's find-and-replace re-pointed six older aliases past the names this PR
        deprecates. Their generated docstrings changed with them, and are not reported as
        reworded."""
        rp = {it.name: tuple(it.refs) for it in d.items["dep-retargeted"]}
        assert rp["Complex.conjCLE_nnorm"] == ("Complex.conjCLE_nnNorm", "Complex.conjCLE_nnnorm")
        assert len(rp) == 6 and all(d.head[old]["dep"] for _, old in rp.values())
        assert not set(rp) & {it.name for it in d.items["doc"]}


WRONG_TARGET_AT_72BF0A4 = {
    "Circle.nnnorm_smul": "nnNorm_smul",
    "LinearIsometry.nnnorm_map": "nnNorm_map",
    "LinearIsometryEquiv.nnnorm_map": "nnNorm_map",
    "MeasureTheory.Lp.coe_nnnorm": "coe_nnNorm",
    "MeasureTheory.AEStronglyMeasurable.nnnorm": "NNNorm.nnNorm",
    "MeasureTheory.StronglyMeasurable.nnnorm": "NNNorm.nnNorm",
    "ProbabilityTheory.IdentDistrib.nnnorm": "NNNorm.nnNorm",
}


class Test45536At72bf0a4:
    """#45536 at `72bf0a4ee871`, the last commit with items for attention: 568 deprecated
    aliases, and 9 items that need a reviewer, each of them real and each fixed since. It is
    kept for them: they are the only real-world examples of a deprecated alias made under
    another name and of one that resolves past a `protected` target
    (`45536-72bf0a4/README.md`)."""

    @pytest.fixture(scope="class")
    def d(self) -> Delta:
        return delta("45536-72bf0a4")

    def test_shape_and_counts(self, d: Delta) -> None:
        assert d.shape() == ("mixed: removals + deprecations + docstring changes"
                             " + instance renames")
        counts = {c: d.count(c) for c in ("removed", "renamed", "dep-misnamed", "deprecated",
                                          "dep-retargeted", "added", "inst-named", "doc")}
        assert counts == {"removed": 0, "renamed": 0, "dep-misnamed": 2, "deprecated": 568,
                          "dep-retargeted": 6, "added": 0, "inst-named": 2, "doc": 11}
        assert len(d.warnings()) == 9
        assert not d.items.get("statement")

    def test_additive_aliases_under_other_names(self, d: Delta) -> None:
        """`@[to_additive nnnorm_abs_zsmul]` became a bare `@[to_additive]` on the deprecated
        alias, which generates `nnnorm_zsmul_abs`, a name that never existed. The other names
        its additive form, misspelt (`mem_closedBall_iff_nnorm`). Each is reported as the
        chain: old name, the alias made instead, where it points, and the multiplicative alias
        it was generated from. There were seven at `c2a115f`."""
        chains = {it.name: tuple(it.refs) for it in d.items["dep-misnamed"]}
        assert chains == {
            "nnnorm_abs_zsmul": ("nnNorm_abs_zsmul", "nnnorm_zsmul_abs", "nnnorm_zpow_abs"),
            "mem_closedBall_iff_nnnorm": ("mem_closedBall_iff_nnNorm", "mem_closedBall_iff_nnorm",
                                          "mem_closedBall_iff_nnnorm''"),
        }
        assert all(d.head[a]["dep"] and d.base[n]["s"] == d.head[t]["s"]
                   for n, (t, a, _) in chains.items())

    def test_aliases_that_resolve_to_another_declaration(self, d: Delta) -> None:
        """Each target is `protected`, so inside its namespace the alias's short name resolves
        to a root lemma, or to the `NNNorm.nnNorm` field. Making the alias `protected` too, as
        five are, does not change that."""
        wrong = {it.name: it for it in d.items["deprecated"] if it.old_stmt_at}
        targets = {n: d.head[n]["al"]["of"] for n in wrong}
        assert targets == WRONG_TARGET_AT_72BF0A4
        assert {n for n in wrong if d.head[n]["p"]} == set(wrong) - {"Circle.nnnorm_smul",
                                                                     "MeasureTheory.Lp.coe_nnnorm"}
        # Each names its intended target, which is then no longer a "new declaration".
        intended = {n: n.rsplit(".", 1)[0] + "." + t.rsplit(".", 1)[-1] for n, t in targets.items()}
        assert {n: it.old_stmt_at for n, it in wrong.items()} == intended
        assert all("(new) states what the old name did" in it.warn for it in wrong.values())
        assert not d.items.get("added")
        # Three old theorems are now aliases of the structure field.
        assert wrong["MeasureTheory.StronglyMeasurable.nnnorm"].warn.startswith(
            "alias of NNNorm.nnNorm, a definition;")

    def test_deprecated_aliases_lose_protected_unreported(self, d: Delta) -> None:
        """Two protected declarations lost `protected` when deprecated (11 had at
        `b30694d`; none have at `2b37ec6`), and nothing reports it: visibility is compared only
        for names that were not newly deprecated. A fix to that should change this test."""
        lost = {it.name for it in d.items["deprecated"]
                if d.base[it.name]["p"] and not d.head[it.name]["p"]}
        assert lost == {"Circle.nnnorm_smul", "MeasureTheory.Lp.coe_nnnorm"}
        assert not d.items.get("visibility")
