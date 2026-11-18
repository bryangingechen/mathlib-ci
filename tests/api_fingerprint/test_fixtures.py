"""Regression tests against real mathlib PRs recorded in `data/fixtures/` by `runPR.sh`.

Each test pins the shape a reviewer would see and the counts behind it, so that a change
to the classifier which re-shapes a real PR shows up here first.
"""

from __future__ import annotations

from conftest import DATA_DIR

from compareApi import attach_sem, compare, headline, load

FIXTURES = DATA_DIR / "fixtures"


def delta(label: str):
    base, bmods = load(FIXTURES / f"{label}.base.jsonl")
    head, hmods = load(FIXTURES / f"{label}.head.jsonl")
    if (FIXTURES / f"{label}.base.sem.jsonl").exists():
        attach_sem(base, FIXTURES / f"{label}.base.sem.jsonl")
        attach_sem(head, FIXTURES / f"{label}.head.sem.jsonl")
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


def test_38489_rename_with_no_alias_is_caught() -> None:
    """The real miss: `tsum_biUnion'` took over `tsum_biUnion`, whose statement moved to
    `tsum_iUnion`, and no alias was left. #45070 added it afterwards. Also, two `protected`
    theorems became plain `alias`es when deprecated, so `open Summable` now brings
    `tsum_union_disjoint` into scope; that went unnoticed and merged."""
    d = delta("38489")
    flagged = {it.name: it.warn for _, it in d.warnings()}
    assert "onto ENNReal.tsum_biUnion" in flagged["ENNReal.tsum_biUnion'"]
    assert "ENNReal.tsum_iUnion" in flagged["ENNReal.tsum_biUnion"]
    for ns, n, to in (("Summable", "tsum_union_disjoint", "tsum_union_of_disjoint"),
                      ("Multipliable", "tprod_union_disjoint", "tprod_union_of_disjoint")):
        assert flagged[f"{ns}.{n}"] == (f"no longer `protected`, so `open {ns}` now brings `{n}` "
                                        f"into scope; write `protected alias {n} := {ns}.{to}`")
    assert len(flagged) == 4


def test_45070_restoring_the_alias_is_a_new_name_already_deprecated() -> None:
    """The name #38489 removed, back as a deprecated alias: at #45070's base it did not exist,
    so it is not a name that gained a deprecation."""
    d = delta("45070")
    assert d.shape() == "deprecations"
    assert {c: [it.name for it in its] for c, its in d.items.items() if its} == {
        "added-deprecated": ["ENNReal.tsum_biUnion'"]}
    assert headline(d) == "1 new name already deprecated; nothing else changed."


def test_44826_eight_clean_renames() -> None:
    d = delta("44826")
    assert d.shape() == "deprecations"
    assert d.count("deprecated") == 8
    assert all("(new name)" in it.note for it in d.items["deprecated"])
    assert not d.warnings()


def test_43348_split_is_moves_plus_one_rename() -> None:
    d = delta("43348")
    assert d.count("moved") == 54 and d.count("mod-split") == 1
    assert d.count("deprecated") == 1 and not d.warnings()


def test_45302_universe_renames_are_not_statement_changes() -> None:
    """`Type u` → `Type*` swapped the arguments of a universe `max`. It also numbered the
    universes in binder order, so `pi_comp`, whose `ι : Type x` and `M₃ : Type y` were
    declared `.{…, x, y, …}` by `universe u v w x y`, now declares `M₃`'s before `ι`'s."""
    d = delta("45302")
    assert not d.items.get("statement")
    assert d.count("moved") == 15
    assert [(it.name, it.note) for it in d.items["univ-reordered"]] == [
        ("LinearMap.pi_comp", "universes `.{u, w, x, y, i}` → `.{u, w, y, x, i}` "
                              "(in the base's names)")]


def test_44647_to_dual_loses_a_docstring() -> None:
    d = delta("44647")
    assert d.count("dedup") == 51
    assert [it.warn for _, it in d.warnings()] == ["docstring lost"]


def test_44647_to_dual_reorders_one_lemmas_universes() -> None:
    """The hand-written `reflectsColimits_of_natIso` said `ReflectsColimitsOfSize.{w, w'}`;
    `to_dual` translates `ReflectsLimitsOfSize.{w', w}`. Both declare `.{w', w, …}`, so the
    statement is the same and `w'` is now its type's first universe, not its second."""
    d = delta("44647")
    assert [(it.name, it.note) for it in d.items["univ-reordered"]] == [
        ("CategoryTheory.Limits.reflectsColimits_of_natIso",
         "universes `.{w, w', v₁, v₂, u₁, u₂}` → `.{w', w, v₁, v₂, u₁, u₂}` (in the head's names)")]
    n = "CategoryTheory.Limits.reflectsColimits_of_natIso"
    assert d.base[n]["uo"]["d"] == d.head[n]["uo"]["d"] and d.head[n]["g"]
    assert "ReflectsColimitsOfSize.{w, w'," in d.base[n]["s"]
    assert "ReflectsColimitsOfSize.{w', w," in d.head[n]["s"]


def test_45377_sees_norm_cast() -> None:
    d = delta("45377")
    assert d.shape() == "attribute changes"
    notes = {it.name: it.note for it in d.items["attrs"]}
    assert "−norm_cast" in notes["FunLike.coe_pow_eq_iterate"]


def test_45118_golf_is_one_proof() -> None:
    d = delta("45118")
    assert d.shape() == "proof changes"
    assert [it.name for it in d.items["proof"]] == ["SimpleGraph.Walk.IsHamiltonian.connected"]


def test_45301_named_instances_renamed_are_listed_not_flagged() -> None:
    d = delta("45301")
    assert d.shape() == "mixed: deprecations + instance renames"
    assert names(d) == ["AddSemigroupPEmpty", "SemigroupPEmpty"] and not d.warnings()


def names(d) -> list[str]:
    return [it.name for it in d.items["inst-named"]]


def test_45097_generalisation_changes_eight_statements() -> None:
    d = delta("45097")
    assert d.shape() == "statement changes" and d.count("statement") == 8
