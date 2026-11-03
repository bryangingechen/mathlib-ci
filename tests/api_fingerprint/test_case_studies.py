"""Regression tests against the case studies in `data/case-studies/`: PRs run as CI would see
them, at their last green commit, by `caseStudy.sh`, and recorded by `recordCaseStudy.py`.

Each test pins something the case study's write-up (`README.md`) says the comparison found,
so that a classifier change which loses it shows up here first.
"""

from __future__ import annotations

import pytest
from conftest import DATA_DIR

from compareApi import Delta, attach_sem, compare, load, parse_date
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


class Test45536:
    """`chore: rename nnnorm -> nnNorm`, at `72bf0a4ee871`: 568 deprecated aliases, and 9
    items that need a reviewer, each of them real. At `b30694d57edf` there were 24 and at
    `c2a115f5cd97` 16; review fixed 13 of them, and two named instances renamed are no longer
    flagged (`README.md`, *How it got here*)."""

    @pytest.fixture(scope="class")
    def d(self) -> Delta:
        return delta("45536")

    def test_shape_and_counts(self, d: Delta) -> None:
        assert d.shape() == ("mixed: removals + deprecations + docstring changes"
                             " + instance renames")
        counts = {c: d.count(c) for c in ("removed", "renamed", "dep-misnamed", "deprecated",
                                          "dep-retargeted", "added", "inst-named", "doc")}
        assert counts == {"removed": 0, "renamed": 0, "dep-misnamed": 2, "deprecated": 568,
                          "dep-retargeted": 6, "added": 0, "inst-named": 2, "doc": 11}
        assert len(d.warnings()) == 9
        assert not d.items.get("statement")

    def test_fixed_since_b30694d(self, d: Delta) -> None:
        """The 7 additive lemmas lost with their alias's missing `@[to_additive]`, and the
        `simps` lemma, are now plain deprecations of their new names."""
        dep = {it.name: it for it in d.items["deprecated"]}
        for n in ["eq_zero_or_nnnorm_pos", "indiscreteTopology_iff_forall_nnnorm_eq_zero",
                  "nndist_eq_nnnorm_neg_add", "nndist_eq_nnnorm_sub", "nnnorm_multiset_sum_le",
                  "nnnorm_sum_le", "nnnorm_sum_le_of_le", "nnnormHom_apply"]:
            assert dep[n].note.endswith("(new name)") and not dep[n].warn, n

    def test_fixed_since_c2a115f(self, d: Delta) -> None:
        """`72bf0a4` names the old additive form on five multiplicative aliases, so the five
        additive names are plain deprecations, and the names made in their place are gone."""
        dep = {it.name: it for it in d.items["deprecated"]}
        made = {"nnnorm_add_le": "nnnorm_add_le'", "nnnorm_neg": "nnnorm_neg'",
                "nnnorm_zero": "nnnorm_zero'", "nnnorm_natAbs_smul": "nnnorm_nsmul_natAbs",
                "nnnorm_isUnit_zsmul": "nnnorm_zsmul_isAddUnit"}
        for n, a in made.items():
            assert dep[n].note == f"alias → nnNorm{n.removeprefix('nnnorm')} (new name)", n
            assert not dep[n].warn and a not in d.head, n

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

    def test_aliases_that_resolve_to_another_declaration(self, d: Delta) -> None:
        """Each target is `protected`, so inside its namespace the alias's short name resolves
        to a root lemma, or to the `NNNorm.nnNorm` field. Making the alias `protected` too, as
        five now are, does not change that."""
        wrong = {it.name: it for it in d.items["deprecated"] if it.old_stmt_at}
        targets = {n: d.head[n]["al"]["of"] for n in wrong}
        assert targets == {
            "Circle.nnnorm_smul": "nnNorm_smul",
            "LinearIsometry.nnnorm_map": "nnNorm_map",
            "LinearIsometryEquiv.nnnorm_map": "nnNorm_map",
            "MeasureTheory.Lp.coe_nnnorm": "coe_nnNorm",
            "MeasureTheory.AEStronglyMeasurable.nnnorm": "NNNorm.nnNorm",
            "MeasureTheory.StronglyMeasurable.nnnorm": "NNNorm.nnNorm",
            "ProbabilityTheory.IdentDistrib.nnnorm": "NNNorm.nnNorm",
        }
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
        `b30694d`), and nothing reports it: visibility is compared only for names that were not
        newly deprecated. A fix to that should change this test."""
        lost = {it.name for it in d.items["deprecated"]
                if d.base[it.name]["p"] and not d.head[it.name]["p"]}
        assert lost == {"Circle.nnnorm_smul", "MeasureTheory.Lp.coe_nnnorm"}
        assert not d.items.get("visibility")
