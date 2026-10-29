"""Regression tests against real mathlib PRs recorded in `data/fixtures/` by `runPR.sh`.

Each test pins the shape a reviewer would see and the counts behind it, so that a change
to the classifier which re-shapes a real PR shows up here first.
"""

from __future__ import annotations

from conftest import DATA_DIR

from compareApi import compare, load

FIXTURES = DATA_DIR / "fixtures"


def delta(label: str):
    base, bmods = load(FIXTURES / f"{label}.base.jsonl")
    head, hmods = load(FIXTURES / f"{label}.head.jsonl")
    return compare(base, head, bmods, hmods)


def test_44452_deletes_only_old_deprecations() -> None:
    """`chore(GroupTheory/Nilpotent): delete old deprecations` — 70 removals, one date."""
    d = delta("44452")
    assert d.shape() == "deprecation removal"
    assert d.count("dep-removed") == 70
    assert {it.since for it in d.items["dep-removed"]} == {"2026-03-25"}
    assert not d.warnings()


def test_44239_deletes_only_modules_deprecated_by_march() -> None:
    """`chore: delete deprecated modules to March 2026` — the title's claim, checked."""
    d = delta("44239")
    assert d.shape() == "deprecation removal"
    assert d.count("mod-dep-removed") == 23
    dates = sorted(it.since for it in d.items["mod-dep-removed"] + d.items["dep-removed"])
    assert ("2026-03-01", "2026-03-31") == (dates[0], dates[-1])
    assert not d.warnings()
