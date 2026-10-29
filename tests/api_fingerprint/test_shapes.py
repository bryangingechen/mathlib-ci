"""Tests for the change classes and the shape verdict in `compareApi.compare`.

Each shape is the set of classes a delta contains, so most tests build a two-sided dump in
memory, compare it, and check where each difference landed. The fixtures recorded from real
mathlib PRs are covered in `test_fixtures.py`.
"""

from __future__ import annotations

import datetime

from compareApi import compare, normalise


def rec(name: str, **over: object) -> dict:
    """One fingerprint row. Defaults describe an unremarkable hand-written theorem."""
    row: dict = {
        "n": name, "k": "thm", "t": 1000, "v": None, "d": None, "a": [],
        "p": False, "x": None, "g": False, "m": "Mathlib.Test", "s": f"statement of {name}",
    }
    row.update(over)
    return row


def dep(since: str = "2026-10-01", to: str | None = None, text: str | None = None) -> dict:
    return {"to": to, "since": since, "text": text}


def cmp(base: list[dict], head: list[dict], bmods=(), hmods=(), **kw):
    return compare({r["n"]: r for r in base}, {r["n"]: r for r in head},
                   {m["mod"]: m for m in bmods}, {m["mod"]: m for m in hmods}, **kw)


def names(delta, cls: str) -> list[str]:
    return [it.name for it in delta.items.get(cls, [])]


class TestDeprecationRemoval:
    def test_removing_only_deprecated_declarations(self) -> None:
        base = [rec("keep"), rec("old1", dep=dep("2026-03-01")), rec("old2", dep=dep("2026-03-20"))]
        d = cmp(base, [rec("keep")])
        assert d.shape() == "deprecation removal"
        assert names(d, "dep-removed") == ["old1", "old2"]
        assert not d.warnings()

    def test_a_deprecation_after_the_cutoff_is_flagged(self) -> None:
        base = [rec("old", dep=dep("2026-05-01"))]
        d = cmp(base, [], cutoff=datetime.date(2026, 3, 31))
        assert d.shape() == "deprecation removal"
        assert "after the cutoff" in d.items["dep-removed"][0].warn

    def test_removing_a_deprecated_module(self) -> None:
        bm = [{"mod": "Mathlib.Old", "dm": {"since": "2026-02-01", "text": None}, "md": None}]
        d = cmp([], [], bm, [])
        assert d.shape() == "deprecation removal"
        assert names(d, "mod-dep-removed") == ["Mathlib.Old"]

    def test_deleting_an_undeprecated_module_is_flagged(self) -> None:
        d = cmp([], [], [{"mod": "Mathlib.Old", "dm": None, "md": None}], [])
        assert names(d, "mod-removed") == ["Mathlib.Old"]
        assert d.warnings()

    def test_a_plain_removal_alongside_is_not_hidden(self) -> None:
        base = [rec("old", dep=dep()), rec("live")]
        d = cmp(base, [])
        assert d.shape() == "mixed: removals + deprecation removal"
        assert names(d, "removed") == ["live"]


class TestDeprecations:
    def test_rename_with_a_deprecated_alias(self) -> None:
        base = [rec("old", a=["simp"], d=7)]
        head = [rec("old", dep=dep(to="new"), al={"k": "plain", "of": "new"}, d=99),
                rec("new", a=["simp"], d=7)]
        d = cmp(base, head)
        assert d.shape() == "deprecations"
        it = d.items["deprecated"][0]
        assert it.name == "old" and "(new name)" in it.note and not it.warn
        assert not d.items.get("added"), "the new name is explained by the deprecation"

    def test_alias_whose_statement_changed_is_flagged(self) -> None:
        base = [rec("old", s="P a")]
        head = [rec("old", t=2000, s="Q a", dep=dep(to="new"), al={"k": "plain", "of": "new"}),
                rec("new", t=2000, s="Q a")]
        it = cmp(base, head).items["deprecated"][0]
        assert it.tier == "T4" and "changed" in it.warn

    def test_attributes_must_follow_the_new_name(self) -> None:
        base = [rec("old", a=["simp"])]
        head = [rec("old", dep=dep(to="new"), al={"k": "plain", "of": "new"}), rec("new")]
        it = cmp(base, head).items["deprecated"][0]
        assert "simp" in it.warn

    def test_docstring_must_follow_the_new_name(self) -> None:
        base = [rec("old", d=7)]
        head = [rec("old", d=8, dep=dep(to="new"), al={"k": "plain", "of": "new"}), rec("new")]
        assert "docstring" in cmp(base, head).items["deprecated"][0].warn

    def test_since_in_the_future_is_flagged(self) -> None:
        head = [rec("old", dep=dep("2026-12-01"))]
        d = cmp([rec("old")], head, date=datetime.date(2026, 10, 1))
        assert "after the PR" in d.items["deprecated"][0].warn

    def test_stale_since_is_noted_not_flagged(self) -> None:
        head = [rec("old", dep=dep("2026-06-01"))]
        it = cmp([rec("old")], head, date=datetime.date(2026, 10, 1)).items["deprecated"][0]
        assert not it.warn and "days before the PR" in it.note

    def test_a_message_saying_no_replacement_is_not_repeated(self) -> None:
        """#44425 deprecates with the message "no replacement"."""
        it = cmp([rec("a")], [rec("a", dep=dep(text="no replacement"))]).items["deprecated"][0]
        assert it.note == "no replacement"

    def test_missing_since_is_flagged(self) -> None:
        it = cmp([rec("old")], [rec("old", dep=dep(None))]).items["deprecated"][0]
        assert "no `since`" in it.warn

    def test_restoring_a_removed_name_as_an_alias(self) -> None:
        """#45070: the name is new at this merge base, and arrives already deprecated."""
        head = [rec("foo"), rec("foo'", dep=dep(to="foo"), al={"k": "plain", "of": "foo"})]
        d = cmp([rec("foo")], head)
        assert d.shape() == "deprecations"
        assert "new deprecated alias" in d.items["deprecated"][0].note

    def test_translations_of_the_new_name_come_with_it(self) -> None:
        """`@[to_additive]` on the new name generates its additive partner too."""
        base = [rec("mul_old")]
        head = [rec("mul_old", dep=dep(to="mul_new"), al={"k": "plain", "of": "mul_new"}),
                rec("mul_new"), rec("add_new", x="mul_new", g=True)]
        d = cmp(base, head)
        assert d.shape() == "deprecations"
        assert not d.items.get("added")


class TestRemovals:
    def test_removed_without_deprecation_is_flagged(self) -> None:
        d = cmp([rec("gone", t=1)], [])
        assert names(d, "removed") == ["gone"]
        assert "without a deprecation" in d.items["removed"][0].warn

    def test_the_forgotten_translation_partner(self) -> None:
        """Renaming a `@[to_additive]` lemma but deprecating only the multiplicative name."""
        base = [rec("mul_old", t=1), rec("add_old", t=2, x="mul_old", g=True)]
        head = [rec("mul_old", t=1, dep=dep(to="mul_new"), al={"k": "plain", "of": "mul_new"}),
                rec("mul_new", t=1)]
        d = cmp(base, head)
        assert "translation mul_old did get one" in d.items["removed"][0].warn

    def test_sub_declarations_fold_into_their_parent(self) -> None:
        base = [rec("Foo", k="ind", t=1), rec("Foo.mk", k="ctor", t=2), rec("Foo.rec", k="rec", t=3)]
        d = cmp(base, [])
        assert names(d, "removed") == ["Foo"]
        assert d.folded["Foo"] == ["Foo.mk", "Foo.rec"]

    def test_named_instance_rename_is_a_question_not_a_violation(self) -> None:
        """#45301: `SemigroupPEmpty` became the auto-named `instSemigroupPEmpty`."""
        base = [rec("SemigroupPEmpty", k="def", t=5, a=["instance:1000"])]
        head = [rec("instSemigroupPEmpty", k="def", t=5, a=["instance:1000"])]
        it = cmp(base, head).items["renamed"][0]
        assert "decide whether one is needed" in it.warn

    def test_auto_named_instance_rename_is_noise(self) -> None:
        base = [rec("instFoo", k="def", t=5, a=["instance:1000"])]
        head = [rec("instFooBar", k="def", t=5, a=["instance:1000"])]
        d = cmp(base, head)
        assert names(d, "inst-renamed") == ["instFoo"]
        assert d.shape() == "no API change"


class TestNameShuffle:
    """#38489's pattern: `foo` becomes `foo_univ` and `foo'` takes over the name `foo`."""

    BASE = [rec("foo", t=1, s="P univ"), rec("foo'", t=2, s="P S")]
    HEAD = [rec("foo", t=2, s="P S"), rec("foo_univ", t=1, s="P univ")]

    def test_the_changed_name_points_at_where_its_statement_went(self) -> None:
        it = cmp(self.BASE, self.HEAD).items["statement"][0]
        assert it.name == "foo" and "foo_univ" in it.warn

    def test_the_removed_name_points_at_the_name_it_took_over(self) -> None:
        it = cmp(self.BASE, self.HEAD).items["renamed"][0]
        assert it.name == "foo'" and "onto foo" in it.warn

    def test_the_new_name_is_not_also_an_addition(self) -> None:
        assert not cmp(self.BASE, self.HEAD).items.get("added")

    def test_an_ordinary_statement_change_is_not_flagged(self) -> None:
        """Generalising a lemma in place changes its statement; nothing moved, so no flag."""
        d = cmp([rec("foo", t=1, s="P a")], [rec("foo", t=2, s="P' a")])
        assert d.items["statement"][0].warn == ""


class TestOtherShapes:
    def test_no_change(self) -> None:
        assert cmp([rec("a")], [rec("a")]).shape() == "no API change"

    def test_additions_only(self) -> None:
        d = cmp([rec("a")], [rec("a"), rec("b", t=2)])
        assert d.shape() == "additions"

    def test_moves_only(self) -> None:
        d = cmp([rec("a", m="Mathlib.A")], [rec("a", m="Mathlib.B")])
        assert d.shape() == "moves"
        assert d.items["moved"][0].note == "Mathlib.A → Mathlib.B"

    def test_a_split_is_a_move(self) -> None:
        """#43348: a new module made only of moved declarations is the other half of a move."""
        d = cmp([rec("a", m="Mathlib.A")], [rec("a", m="Mathlib.A.B")],
                [{"mod": "Mathlib.A", "dm": None, "md": None}],
                [{"mod": "Mathlib.A", "dm": None, "md": None},
                 {"mod": "Mathlib.A.B", "dm": None, "md": None}])
        assert d.shape() == "moves"
        assert names(d, "mod-split") == ["Mathlib.A.B"]

    def test_statement_change_under_the_same_name(self) -> None:
        d = cmp([rec("a", s="P")], [rec("a", t=2, s="Q")])
        assert d.shape() == "statement changes"

    def test_t2_is_noise(self) -> None:
        d = cmp([rec("a", s="P")], [rec("a", t=2, s="P")])
        assert d.shape() == "no API change"
        assert names(d, "noise-stmt") == ["a"]

    def test_dedup_with_permutations_is_still_dedup(self) -> None:
        base = [rec("foo", s="∀ {a b : α}, P a b"), rec("bar")]
        head = [rec("foo", t=1001, s="∀ {b a : α}, P b a"), rec("bar", g=True)]
        assert cmp(base, head).shape() == "de-duplication"

    def test_reserved_names_never_shape_the_delta(self) -> None:
        d = cmp([rec("a"), rec("a.eq_1", rs=True)], [rec("a")])
        assert d.shape() == "no API change"
        assert names(d, "aux") == ["a.eq_1"]


class TestRenameInvariance:
    def test_same_semantic_hash_is_t1s(self) -> None:
        """A statement that mentions a renamed definition changes its structural hash only."""
        b = rec("a", s="P foo", sem={"st": 9})
        h = rec("a", t=2, s="P bar", sem={"st": 9})
        d = cmp([b], [h])
        assert d.shape() == "no API change"
        assert d.tiers["T1s"]

    def test_semantic_hash_matches_a_rename_across_renamed_dependencies(self) -> None:
        b = rec("old", t=1, s="P foo", sem={"st": 9})
        h = rec("new", t=2, s="P bar", sem={"st": 9})
        assert names(cmp([b], [h]), "renamed") == ["old"]


class TestProofs:
    def test_a_golf_is_a_proof_change(self) -> None:
        b = rec("a", sem={"st": 1, "pi": 1, "h": 10})
        h = rec("a", sem={"st": 1, "pi": 1, "h": 11})
        d = cmp([b], [h])
        assert d.shape() == "proof changes"
        assert names(d, "proof") == ["a"]

    def test_no_proof_claim_when_semhash_disagrees_on_the_statement(self) -> None:
        """#45302: a reordered universe `max` moves every `semhash` hash, not the meaning."""
        b = rec("a", sem={"st": 1, "pi": 1, "h": 10})
        h = rec("a", sem={"st": 2, "pi": 2, "h": 11})
        assert not cmp([b], [h]).items.get("proof")

    def test_unchanged_proofs_strengthen_the_no_change_headline(self) -> None:
        from compareApi import headline
        r = rec("a", sem={"st": 1, "pi": 1, "h": 10})
        assert "no proof term either" in headline(cmp([r], [dict(r)]))

    def test_a_theorem_without_a_proof_hash_blocks_the_claim(self) -> None:
        """The `allowOpaque` bug: `pf` recorded but null for every theorem."""
        from compareApi import headline
        r = rec("a", sem={"st": 1, "pi": 1, "pf": None})
        assert "proofs are not compared" in headline(cmp([r], [dict(r)]))

    def test_without_semhash_proofs_are_not_claimed(self) -> None:
        from compareApi import headline
        assert "proofs are not compared" in headline(cmp([rec("a")], [rec("a")]))


class TestNormalise:
    def test_old_dumps_carry_deprecation_as_an_attribute(self) -> None:
        r = normalise(rec("a", a=["simp", "deprecated:b"]))
        assert r["a"] == ["simp"]
        assert r["dep"]["to"] == "b"

    def test_anonymous_target_means_none(self) -> None:
        assert normalise(rec("a", a=["deprecated:[anonymous]"]))["dep"]["to"] is None
