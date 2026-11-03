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
    """`chore: rename nnnorm -> nnNorm`, at `b30694d57edf`: 555 deprecated aliases, and 24
    items that need a reviewer, each of them real."""

    @pytest.fixture(scope="class")
    def d(self) -> Delta:
        return delta("45536")

    def test_shape_and_counts(self, d: Delta) -> None:
        assert d.shape() == "mixed: removals + deprecations + additions + docstring changes"
        assert [d.count(c) for c in ("removed", "renamed", "deprecated", "added")] == [7, 10, 555, 7]
        assert len(d.warnings()) == 24
        assert not d.items.get("statement")

    def test_additive_forms_lost_with_the_aliases_to_additive(self, d: Delta) -> None:
        """`@[deprecated] alias nnnorm_prod_le := …` with no `@[to_additive]`: the additive
        `nnnorm_sum_le` disappears, with no deprecation."""
        removed = {it.name: it.warn for it in d.items["removed"]}
        assert len(removed) == 7
        assert removed["nnnorm_sum_le"] == ("removed without a deprecation "
                                            "(its translation nnnorm_prod_le did get one)")
        assert all("its translation" in w for w in removed.values())

    def test_additive_aliases_under_other_names(self, d: Delta) -> None:
        """`@[to_additive nnnorm_add_le]` became a bare `@[to_additive]` on the deprecated
        alias, which generates `nnnorm_add_le'`, a name that never existed. Six are like that;
        the seventh names its additive form, misspelt (`mem_closedBall_iff_nnorm`)."""
        renamed = {it.name: it.refs[0] for it in d.items["renamed"]}
        assert renamed["nnnorm_add_le"] == "nnnorm_add_le'"
        assert renamed["mem_closedBall_iff_nnnorm"] == "mem_closedBall_iff_nnorm"
        elsewhere = {n: a for n, a in renamed.items() if d.head[a].get("dep")}
        assert set(elsewhere) == {"mem_closedBall_iff_nnnorm", "nnnorm_abs_zsmul", "nnnorm_add_le",
                                  "nnnorm_isUnit_zsmul", "nnnorm_natAbs_smul", "nnnorm_neg",
                                  "nnnorm_zero"}
        assert all(d.head[a].get("x") for a in elsewhere.values())

    def test_deprecated_aliases_lose_protected_unreported(self, d: Delta) -> None:
        """All 11 protected declarations that were deprecated lost `protected`, and nothing
        reports it: visibility is compared only for names that were not newly deprecated. A
        fix to that should change this test."""
        lost = {it.name for it in d.items["deprecated"]
                if d.base[it.name]["p"] and not d.head[it.name]["p"]}
        assert len(lost) == 11
        assert not d.items.get("visibility")

    def test_aliases_that_resolve_to_another_declaration(self, d: Delta) -> None:
        """Each target is `protected`, so inside its namespace the alias's short name resolves
        to a root lemma, or to the `NNNorm.nnNorm` field."""
        wrong = {it.name for it in d.items["deprecated"]
                 if it.warn == "statement under the old name changed"}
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
        # The intended targets are what is left over as "new declarations".
        intended = {n.rsplit(".", 1)[0] + "." + t.rsplit(".", 1)[-1] for n, t in targets.items()}
        assert {it.name for it in d.items["added"]} == intended

