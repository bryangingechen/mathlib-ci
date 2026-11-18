"""Tests for comparing two dumps on only the fields both have (`compareApi`, *the fields
compared*): what rollout steps 2a and 2b report, and what they leave for a later step.

`stepSplit.py` runs the same gates over every recording. These pin each gate on its own.
"""

from __future__ import annotations

import pytest

from compareApi import UNKNOWN, Row, compare, headline, not_compared, project, statement_tier
from test_shapes import dep, names, rec

# What each half of step 2 dumps, less `l` and `src` (`CI_INTEGRATION.md`, *Step 2*).
STEP_2A = frozenset("n k m mod d a p mt x g dep al rs dm md imp".split())
STEP_2B = STEP_2A | frozenset("t te nu uo v".split())


def cmp(base: list[dict], head: list[dict], fields: frozenset):
    """Compare on `fields` alone, as two dumps with only those in their headers would be."""
    sides = [{r["n"]: Row(r) for r in rows} for rows in (base, head)]
    for side in sides:
        project(side, fields)
    return compare(*sides, {}, {}, fields=fields)


def alias(name: str, of: str, **over: object) -> dict:
    return rec(name, dep=dep(to=of), al={"k": "plain", "of": of}, **over)


class TestProject:
    def test_a_field_not_compared_is_taken_out_of_both_sides(self) -> None:
        rows = {"foo": Row(rec("foo", a=["simp"], l=3))}
        project(rows, STEP_2A - {"a"})
        assert "a" not in rows["foo"] and "t" not in rows["foo"]
        # It reads as empty, if it has an empty value: a type hash has none.
        assert rows["foo"]["a"] == []
        with pytest.raises(KeyError):
            rows["foo"]["t"]
        # Where the declaration is stays, for the links.
        assert rows["foo"]["l"] == 3 and rows["foo"]["m"] == "Mathlib.Test"

    def test_its_class_then_stays_empty(self) -> None:
        base, head = [rec("foo", d="1", a=["simp"])], [rec("foo", d="2", a=[])]
        assert set(cmp(base, head, STEP_2A).items) == {"attrs", "doc"}
        assert set(cmp(base, head, STEP_2A - {"a"}).items) == {"doc"}

    def test_meta_needs_mt_on_both_sides(self) -> None:
        """A merge base dumped before `mt` was added: nothing moves into `meta`."""
        base, head = [rec("foo")], [rec("foo", mt=True)]
        assert set(cmp(base, head, STEP_2A).items) == {"meta"}
        assert not cmp(base, head, STEP_2A - {"mt"}).items


class TestWithoutTypeHashes:
    """Step 2a: no `t`, so no statement is compared and no two names are paired by one."""

    def test_no_statement_has_a_tier(self) -> None:
        assert statement_tier(rec("foo"), rec("foo"), STEP_2A) == UNKNOWN
        d = cmp([rec("foo", t=1)], [rec("foo", t=2)], STEP_2A)
        assert not d.items and not d.tiers

    def test_a_rename_is_a_removal_and_an_addition(self) -> None:
        d = cmp([rec("old", t=1)], [rec("new", t=1)], STEP_2A)
        assert names(d, "removed") == ["old"] and names(d, "added") == ["new"]
        # Which of the two it is, 2a cannot tell, and says so: in the warning, the heading
        # and the headline's count.
        assert d.items["removed"][0].warn == "removed or renamed without a deprecation"
        assert d.title("removed") == "removed or renamed without deprecation"
        assert d.count_words("removed")[0] == "removal or rename without deprecation"
        d = cmp([rec("old", t=1)], [rec("new", t=2)], STEP_2B)
        assert d.items["removed"][0].warn == "removed without a deprecation"
        assert d.title("removed") == "removed without deprecation"
        assert cmp([rec("old", t=1)], [rec("new", t=1)], STEP_2B).items.keys() == {"renamed"}

    def test_a_rename_aliased_under_a_neighbour_waits_for_s(self) -> None:
        """Naming it a rename takes the alias's statement really changed (T4), which without
        `s` or `semhash` no name's is: at 2a and 2b it stays a removal, flagged either way."""
        alias = {"k": "plain", "of": "b_new"}
        base = [rec("b_old", t=1), rec("c_old", t=2)]
        head = [rec("b_new", t=1), rec("c_new", t=2),
                rec("c_old", t=1, dep=dep(to="b_new"), al=alias)]
        assert cmp(base, head, STEP_2A).items["removed"][0].warn == (
            "removed or renamed without a deprecation")
        d = cmp(base, head, STEP_2B)
        assert names(d, "removed") == ["b_old"] and not d.items.get("renamed")

    def test_a_removed_instance_is_listed_and_not_flagged(self) -> None:
        inst = rec("instFoo", a=["instance:1000"])
        d = cmp([inst], [], STEP_2A)
        assert names(d, "removed") == ["instFoo"] and not d.warnings()
        assert cmp([inst], [], STEP_2B).warnings()

    def test_a_new_deprecation_is_not_checked_against_the_old_statement(self) -> None:
        base = [rec("old", t=1)]
        head = [alias("old", "new", t=2), rec("new", t=2)]
        d = cmp(base, head, STEP_2A)
        assert names(d, "deprecated") == ["old"] and not d.warnings()

    def test_a_deprecated_alias_renamed_is_paired_by_its_target(self) -> None:
        base = [alias("old_alias", "target", t=1), rec("target", t=1)]
        head = [alias("new_alias", "target", t=1), rec("target", t=1)]
        d = cmp(base, head, STEP_2A)
        assert names(d, "dep-renamed") == ["old_alias"]
        assert "new_alias" in d.items["dep-renamed"][0].warn

    def test_but_not_with_a_name_of_another_kind(self) -> None:
        base = [alias("old_alias", "target"), rec("target")]
        head = [alias("new_alias", "target", k="def"), rec("target")]
        assert "dep-renamed" not in cmp(base, head, STEP_2A).items


class TestWithoutPrettyPrintedTypes:
    """Step 2b: `t` and `te`, and no `s`, so a type hash that differs may be an instance path
    (T2) as well as a change (T4), and is neither."""

    def test_a_statement_that_differs_is_not_reported(self) -> None:
        base, head = [rec("foo", t=1, te=10, s="p")], [rec("foo", t=2, te=20, s="q")]
        d = cmp(base, head, STEP_2B)
        assert not d.items and not d.tiers
        assert names(compare({"foo": base[0]}, {"foo": head[0]}, {}, {}), "statement") == ["foo"]

    def test_unless_a_new_name_states_the_old_statement(self) -> None:
        """#38489's shuffle: `foo` states something else, and `foo_univ`, new, has its old
        hash. A renamed constant or an instance path would not put it there."""
        base = [rec("foo", t=1, te=10)]
        head = [rec("foo", t=2, te=20), rec("foo_univ", t=1, te=10)]
        d = cmp(base, head, STEP_2B)
        assert names(d, "statement") == ["foo"] and d.tiers["T4"] == [("foo", "")]
        assert d.items["statement"][0].warn == ("now states something else; its old statement "
                                                "moved to foo_univ")
        # A new name with another statement is no evidence.
        head[1] = rec("foo_univ", t=3, te=30)
        assert "statement" not in cmp(base, head, STEP_2B).items

    def test_one_that_differs_in_its_universes_alone_is(self) -> None:
        d = cmp([rec("foo", t=1, te=10, nu=2)], [rec("foo", t=2, te=10, nu=1)], STEP_2B)
        assert names(d, "univ-changed") == ["foo"]

    def test_a_new_deprecation_is_flagged_only_for_what_can_be_told(self) -> None:
        head = [alias("old", "new", t=2, te=20), rec("new", t=2, te=20)]
        assert not cmp([rec("old", t=1, te=10)], head, STEP_2B).warnings()
        head = [alias("old", "new", t=2, te=10), rec("new", t=2, te=10)]
        (_cls, it), = cmp([rec("old", t=1, te=10)], head, STEP_2B).warnings()
        assert "universes changed" in it.warn

    def test_a_definition_body_waits_for_semhash(self) -> None:
        base, head = [rec("foo", k="def", v=1)], [rec("foo", k="def", v=2)]
        assert "value" not in cmp(base, head, STEP_2B).items
        assert names(compare({"foo": base[0]}, {"foo": head[0]}, {}, {}), "value") == ["foo"]


class TestHeadline:
    """A headline that says nothing else changed names what was not compared (#45526, whose
    364 changed statements read "nothing else changed" at 2a and 2b)."""

    def test_every_field_vouches_for_everything(self) -> None:
        d = compare({"foo": rec("foo")}, {"foo": rec("foo")}, {}, {})
        assert not_compared(d) == []
        assert headline(d) == ("No declaration, statement, attribute or docstring changed "
                               "(theorem proofs are not compared).")

    def test_2a_compares_no_statement(self) -> None:
        d = cmp([rec("foo")], [rec("foo")], STEP_2A)
        assert not_compared(d) == ["statements", "definition bodies"]
        assert headline(d) == ("No declaration, attribute or docstring changed (statements, "
                               "definition bodies and theorem proofs are not compared).")

    def test_2b_vouches_for_statements_when_none_was_held_back(self) -> None:
        base, head = [rec("foo", t=1, te=10)], [rec("foo", t=1, te=10)]
        assert not_compared(cmp(base, head, STEP_2B)) == ["definition bodies"]
        # One whose type hash differs, which only `s` could place, is not vouched for.
        head = [rec("foo", t=2, te=20)]
        d = cmp(base, head, STEP_2B)
        assert not d.items and not_compared(d) == ["statements", "definition bodies"]
        # Nor is one whose universes alone changed held back: it is listed.
        head = [rec("foo", t=2, te=10)]
        assert not_compared(cmp(base, head, STEP_2B)) == ["definition bodies"]

    def test_a_deprecation(self) -> None:
        base = [rec("old"), rec("new")]
        head = [alias("old", "new"), rec("new")]
        assert headline(cmp(base, head, STEP_2A)) == (
            "1 declaration deprecated (1 in favour of existing names); nothing else changed "
            "(statements and definition bodies are not compared).")

    def test_additions_and_moves(self) -> None:
        d = cmp([rec("foo")], [rec("foo"), rec("bar")], STEP_2A)
        assert headline(d).endswith("; nothing existing changed (statements and definition "
                                    "bodies are not compared).")
        d = cmp([rec("foo")], [rec("foo", m="Mathlib.Other")], STEP_2A)
        assert headline(d).endswith(", otherwise unchanged (statements and definition bodies "
                                    "are not compared).")

    def test_a_de_duplication(self) -> None:
        d = cmp([rec("foo")], [rec("foo", g=True)], STEP_2A)
        assert headline(d) == ("1 declaration is now generated by a translation attribute; "
                               "no name, attribute or docstring was lost (statements and "
                               "definition bodies are not compared).")
