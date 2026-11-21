"""Tests for the change classes and the shape verdict in `compareApi.compare`.

Each shape is the set of classes a delta contains, so most tests build a two-sided dump in
memory, compare it, and check where each difference landed. The fixtures recorded from real
mathlib PRs are covered in `test_fixtures.py`.
"""

from __future__ import annotations

import contextlib
import datetime
import io
import types

from compareApi import compare, describe_attrs, dsimp_by_owner, headline, normalise, report
from renderDelta import render_markdown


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
        assert it.tier == "T4" and it.warn == "statement under the old name changed"
        assert it.detail and not it.old_stmt_at

    def test_alias_whose_arguments_are_reordered_is_flagged(self) -> None:
        """The old name must still take its arguments as it did; here even positional uses
        change."""
        base = [rec("old", s="∀ (a : ℕ) (b : ℤ), P a b")]
        head = [rec("old", t=2000, s="∀ (b : ℤ) (a : ℕ), P a b", dep=dep(to="new"),
                    al={"k": "plain", "of": "new"}),
                rec("new", t=2000, s="∀ (b : ℤ) (a : ℕ), P a b")]
        it = cmp(base, head).items["deprecated"][0]
        assert it.tier == "T3r" and not it.detail
        assert it.warn == ("the old name's arguments are reordered: `(b : ℤ)` now before "
                           "`(a : ℕ)`; explicit arguments are in another order")

    def test_alias_of_the_wrong_declaration_names_the_right_one(self) -> None:
        """#45536: inside `namespace Foo`, `alias nnnorm_map := nnNorm_map` skips the
        protected `Foo.nnNorm_map` and resolves to the root lemma."""
        base = [rec("Foo.nnnorm_map", s="P f"), rec("nnnorm_map", t=2, s="Q")]
        head = [rec("Foo.nnnorm_map", t=3, s="Q'", dep=dep(to="nnNorm_map"),
                    al={"k": "plain", "of": "nnNorm_map"}),
                rec("nnnorm_map", t=3, s="Q'", dep=dep(to="nnNorm_map"),
                    al={"k": "plain", "of": "nnNorm_map"}),
                rec("nnNorm_map", t=3, s="Q'"), rec("Foo.nnNorm_map", s="P f", p=True)]
        d = cmp(base, head)
        it = next(it for it in d.items["deprecated"] if it.name == "Foo.nnnorm_map")
        assert it.old_stmt_at == "Foo.nnNorm_map"
        assert it.warn == ("alias of nnNorm_map, which states something else; Foo.nnNorm_map "
                           "(new) states what the old name did, but is `protected`, so the "
                           "short name `nnNorm_map` skips it; write "
                           "`alias nnnorm_map := Foo.nnNorm_map`")
        assert not d.items.get("added"), "the intended target is accounted for by the alias"

    def test_alias_past_a_protected_target_keeps_the_old_protected(self) -> None:
        """#45735: the old theorem was protected too, so the fix is `protected alias`, and the
        warning does not also say the alias dropped `protected`."""
        base = [rec("Foo.nnnorm_map", s="P f", p=True)]
        head = [rec("Foo.nnnorm_map", t=3, s="Q'", dep=dep(to="nnNorm_map"),
                    al={"k": "plain", "of": "nnNorm_map"}),
                rec("nnNorm_map", t=3, s="Q'"), rec("Foo.nnNorm_map", s="P f", p=True)]
        it = cmp(base, head).items["deprecated"][0]
        assert it.warn.endswith("; write `protected alias nnnorm_map := Foo.nnNorm_map`")
        assert "no longer" not in it.warn

    def test_alias_past_a_protected_target_in_another_namespace(self) -> None:
        """The alias is not in the target's namespace, so `alias short := full` would not
        name it; the warning says only to write the target in full."""
        base = [rec("Bar.nnnorm_map", s="P f")]
        head = [rec("Bar.nnnorm_map", t=3, s="Q'", dep=dep(to="nnNorm_map"),
                    al={"k": "plain", "of": "nnNorm_map"}),
                rec("nnNorm_map", t=3, s="Q'"), rec("Foo.nnNorm_map", s="P f", p=True)]
        it = cmp(base, head).items["deprecated"][0]
        assert it.warn.endswith("so the short name `nnNorm_map` skips it; write it in full")

    def test_an_unprotected_wrong_target_gets_no_advice(self) -> None:
        """Short names that differ: not the `protected` pattern (#45735's neighbours)."""
        base = [rec("lt_old", s="P")]
        head = [rec("lt_old", t=3, s="Q", dep=dep(to="le_new"), al={"k": "plain", "of": "le_new"}),
                rec("le_new", t=3, s="Q"), rec("lt_new", s="P", p=True)]
        it = cmp(base, head).items["deprecated"][0]
        assert it.warn == ("alias of le_new, which states something else; lt_new (new) states "
                           "what the old name did")

    def test_an_alias_that_drops_protected_is_flagged(self) -> None:
        """themathqueen on #45735: a protected lemma's deprecated alias should be protected.
        The warning gives the word and where it goes, not the line: that is
        `protected alias old := Foo.new` inside `namespace Foo` and
        `protected alias Foo.old := Foo.new` at the root (#45788), and no row says which."""
        base = [rec("Foo.old", p=True)]
        head = [rec("Foo.old", dep=dep(to="Foo.new"), al={"k": "plain", "of": "Foo.new"}),
                rec("Foo.new", s="statement of Foo.old", p=True)]
        d = cmp(base, head)
        it = d.items["deprecated"][0]
        assert it.warn == ("no longer `protected`, so `open Foo` now brings `old` into scope; "
                           "write `protected` before `alias`")
        assert d.warnings() == [("deprecated", it)] and not d.items.get("visibility")

    def test_an_iff_alias_that_drops_protected_is_told_the_same(self) -> None:
        """`protected alias ⟨old, _⟩ := Foo.new` takes the word in the same place."""
        base = [rec("Foo.old", p=True)]
        head = [rec("Foo.old", dep=dep(to="Foo.new"), al={"k": "forward", "of": "Foo.new"}),
                rec("Foo.new", p=True)]
        it = cmp(base, head).items["deprecated"][0]
        assert it.warn.endswith("into scope; write `protected` before `alias`")

    def test_a_deprecated_theorem_that_drops_protected_is_flagged(self) -> None:
        """Deprecated in place rather than by an alias: keep the theorem protected."""
        base = [rec("Foo.old", p=True)]
        head = [rec("Foo.old", dep=dep(to="Foo.new")), rec("Foo.new")]
        it = cmp(base, head).items["deprecated"][0]
        assert it.warn.endswith("; keep it `protected`")

    def test_dropping_protected_adds_to_another_warning(self) -> None:
        base = [rec("Foo.old", s="∀ (a : ℕ) (b : ℤ), P a b", p=True)]
        head = [rec("Foo.old", t=2000, s="∀ (b : ℤ) (a : ℕ), P a b", dep=dep(to="Foo.new"),
                    al={"k": "plain", "of": "Foo.new"}),
                rec("Foo.new", t=2000, s="∀ (b : ℤ) (a : ℕ), P a b")]
        it = cmp(base, head).items["deprecated"][0]
        assert it.warn.startswith("the old name's arguments are reordered:")
        assert it.warn.endswith("; also no longer `protected`, so `open Foo` now brings `old` "
                                "into scope; write `protected` before `alias`")

    def test_an_alias_made_protected_is_noted_not_flagged(self) -> None:
        base = [rec("Foo.old")]
        head = [rec("Foo.old", dep=dep(to="Foo.new"), al={"k": "plain", "of": "Foo.new"}, p=True),
                rec("Foo.new", s="statement of Foo.old")]
        it = cmp(base, head).items["deprecated"][0]
        assert it.note == ("alias → Foo.new (new name); `protected` now, though the old name "
                           "was not")
        assert not it.warn

    def test_alias_of_a_definition_says_so(self) -> None:
        base = [rec("Foo.nnnorm", s="P f")]
        head = [rec("Foo.nnnorm", k="def", t=3, s="E → R", dep=dep(to="N.nnNorm"),
                    al={"k": "plain", "of": "N.nnNorm"}),
                rec("N.nnNorm", k="def", t=3, s="E → R"), rec("Foo.nnNorm", s="P f")]
        it = cmp(base, head).items["deprecated"][0]
        assert it.warn.startswith("alias of N.nnNorm, a definition;")

    def test_a_target_that_is_itself_deprecated_is_noted(self) -> None:
        base = [rec("old"), rec("mid")]
        head = [rec("old", dep=dep(to="mid"), al={"k": "plain", "of": "mid"}),
                rec("mid", dep=dep(to="new"), al={"k": "plain", "of": "new"}), rec("new")]
        it = cmp(base, head).items["deprecated"][1]
        assert it.name == "old" and "mid is itself deprecated → new" in it.note

    def test_an_older_deprecation_re_pointed(self) -> None:
        """A rename's find-and-replace re-points `older → old` to `older → new`. The alias's
        generated docstring changes with it, but the dumper leaves it out of `d`."""
        base = [rec("older", dep=dep("2026-01-01", to="old"), al={"k": "plain", "of": "old"}),
                rec("old")]
        head = [rec("older", dep=dep("2026-01-01", to="new"), al={"k": "plain", "of": "new"}),
                rec("old", dep=dep(to="new"), al={"k": "plain", "of": "new"}), rec("new")]
        d = cmp(base, head)
        assert d.shape() == "deprecations"
        it = d.items["dep-retargeted"][0]
        assert it.note == "now → new (was → old, which this PR deprecates)" and not it.warn
        assert not d.items.get("doc")

    def test_a_plain_alias_re_pointed(self) -> None:
        """The same find-and-replace re-points an alias that is not deprecated (#45865's
        `Measurable.subtype_val`). Listed as that, with its own shape component, and not
        flagged: whether it should have been deprecated is a naming call."""
        base = [rec("other", al={"k": "plain", "of": "old"}), rec("old")]
        head = [rec("other", al={"k": "plain", "of": "new"}),
                rec("old", dep=dep(to="new"), al={"k": "plain", "of": "new"}), rec("new")]
        d = cmp(base, head)
        assert d.shape() == "mixed: deprecations + alias changes"
        assert [(it.name, it.note, it.warn) for it in d.items["alias-retargeted"]] == [
            ("other", "now alias of new (was of old, which this PR deprecates)", "")]
        assert not d.items.get("doc") and not d.items.get("dep-retargeted")
        assert headline(d) == "1 deprecation; 1 alias re-pointed."

    def test_a_written_alias_docstring_reworded_while_re_pointed(self) -> None:
        """Only a written docstring has a `d`, so one reworded in the PR that re-points its
        alias is reported, as on any other name."""
        base = [rec("other", al={"k": "plain", "of": "old"}, d=1), rec("old")]
        head = [rec("other", al={"k": "plain", "of": "new"}, d=2),
                rec("old", dep=dep(to="new"), al={"k": "plain", "of": "new"}), rec("new")]
        d = cmp(base, head)
        assert [(it.name, it.note) for it in d.items["doc"]] == [("other", "reworded")]

    def test_a_deprecated_alias_with_a_generated_docstring_carries_none(self) -> None:
        """#45865's `Measurable.subtype_val`: a plain alias of an undocumented lemma,
        deprecated in place. Its docstring was the generated one, which has no `d`, so there
        is nothing for the target to carry."""
        base = [rec("Foo.subtype_val", al={"k": "plain", "of": "Foo.subtype_coe"}),
                rec("Foo.subtype_coe")]
        head = [rec("Foo.subtype_val", dep=dep(to="Foo.subtypeVal"),
                    al={"k": "plain", "of": "Foo.subtypeVal"}),
                rec("Foo.subtype_coe", dep=dep(to="Foo.subtypeVal"),
                    al={"k": "plain", "of": "Foo.subtypeVal"}),
                rec("Foo.subtypeVal")]
        d = cmp(base, head)
        assert not [it for it in d.items["deprecated"] if it.warn]

    def test_a_plain_alias_re_pointed_alone_is_not_deprecations(self) -> None:
        base = [rec("a", al={"k": "plain", "of": "x"}), rec("x", t=1), rec("y", t=1)]
        head = [rec("a", al={"k": "plain", "of": "y"}), rec("x", t=1), rec("y", t=1)]
        assert cmp(base, head).shape() == "alias changes"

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
        """#45070: the name is new at this merge base, and arrives already deprecated. That is
        a class of its own, apart from the names that gained a deprecation, with the same
        shape component, and the headline counts it apart."""
        head = [rec("foo"), rec("foo'", dep=dep(to="foo"), al={"k": "plain", "of": "foo"})]
        d = cmp([rec("foo")], head)
        assert d.shape() == "deprecations"
        assert {c: len(its) for c, its in d.items.items() if its} == {"added-deprecated": 1}
        it = d.items["added-deprecated"][0]
        assert (it.name, it.note, it.warn, it.refs) == ("foo'", "alias → foo", "", ["foo"])
        assert headline(d) == "1 new name already deprecated; nothing else changed."

    def test_new_names_already_deprecated_beside_deprecations(self) -> None:
        """Each counted in its own clause, as older deprecations re-pointed are."""
        base = [rec("old"), rec("x")]
        head = [rec("old", dep=dep(to="new"), al={"k": "plain", "of": "new"}), rec("new"),
                rec("x"), rec("x'", dep=dep(to="x"), al={"k": "plain", "of": "x"}),
                rec("y'", dep=dep(to="x"))]
        d = cmp(base, head)
        assert headline(d) == ("1 declaration deprecated (1 renamed); 2 new names already "
                               "deprecated; nothing else changed.")

    def test_a_new_name_already_deprecated_says_where_it_points(self) -> None:
        """In the words a name that gained a deprecation has; a generated one names its
        source."""
        iff = {"k": "forward", "of": "foo_iff"}
        head = [rec("foo_iff"), rec("a", dep=dep(to="foo_iff"), al=iff),
                rec("b", dep=dep(to="foo_iff")), rec("c", dep=dep(text="Use `simp`.")),
                rec("d", dep=dep(to="gone"), al={"k": "plain", "of": "gone"}),
                rec("e", dep=dep(to="foo_iff"), al={"k": "plain", "of": "foo_iff"},
                    x="b", g=True)]
        d = cmp([rec("foo_iff")], head)
        assert [(it.name, it.note, it.refs) for it in d.items["added-deprecated"]] == [
            ("a", "alias → (.mp) foo_iff", ["foo_iff"]),
            ("b", "in favour of foo_iff (not an alias)", ["foo_iff"]),
            ("c", "no replacement: Use `simp`.", []),
            ("d", "alias → gone (target not in the dumped modules)", ["gone"]),
            ("e", "alias → foo_iff; generated from b", ["foo_iff", "b"])]
        assert not d.items.get("added") and not d.items.get("deprecated")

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

    def test_named_instance_rename_is_listed_not_flagged(self) -> None:
        """#45301: `SemigroupPEmpty` became the auto-named `instSemigroupPEmpty`. The style
        guide does not require deprecating a renamed instance, and the instance still exists."""
        base = [rec("SemigroupPEmpty", k="def", t=5, a=["instance:1000"])]
        head = [rec("instSemigroupPEmpty", k="def", t=5, a=["instance:1000"])]
        d = cmp(base, head)
        assert names(d, "inst-named") == ["SemigroupPEmpty"] and not d.warnings()
        assert d.shape() == "instance renames"

    def test_removed_instance_is_still_flagged(self) -> None:
        """Unlike a rename, a removal can change what typeclass inference finds."""
        d = cmp([rec("Foo.instBar", k="def", t=5, a=["instance:1000"])], [])
        assert "instance removed without a deprecation" in d.items["removed"][0].warn

    def test_alias_made_under_another_name(self) -> None:
        """#45536: the deprecated alias of `nnnorm_mul_le'` carries a bare `@[to_additive]`,
        which generates `nnnorm_add_le'`, not the old additive name `nnnorm_add_le`."""
        base = [rec("nnnorm_mul_le'", t=1), rec("nnnorm_add_le", t=2, x="nnnorm_mul_le'", g=True)]
        alias = {"k": "plain"}
        head = [rec("nnnorm_mul_le'", t=1, dep=dep(to="nnNorm_mul_le'"),
                    al=alias | {"of": "nnNorm_mul_le'"}),
                rec("nnNorm_mul_le'", t=1),
                rec("nnnorm_add_le'", t=2, x="nnnorm_mul_le'", g=True, dep=dep(to="nnNorm_add_le"),
                    al=alias | {"of": "nnNorm_add_le"}),
                rec("nnNorm_add_le", t=2, x="nnNorm_mul_le'", g=True)]
        d = cmp(base, head)
        it = d.items["dep-misnamed"][0]
        assert it.name == "nnnorm_add_le"
        assert it.warn == ("no deprecated alias; one was made as nnnorm_add_le' → nnNorm_add_le "
                           "instead, generated from nnnorm_mul_le'")
        assert d.shape() == "mixed: removals + deprecations"
        assert not d.items.get("added") and not d.items.get("renamed")

    def test_a_rename_beside_an_alias_under_a_name_that_never_existed(self) -> None:
        """#45865 at `dd66210`: `Dense.denseRange_val` renamed to `…subtypeVal`, and its alias
        written as `…subtype_val`. The rename's warning asks whether the alias was meant for
        it, and the alias is still listed, as a new name already deprecated."""
        old, new, odd = ("Dense.denseRange_val", "Dense.denseRange_subtypeVal",
                         "Dense.denseRange_subtype_val")
        head = [rec(new, t=1), rec(odd, t=1, dep=dep(to=new), al={"k": "plain", "of": new})]
        d = cmp([rec(old, t=1)], head)
        it = d.items["renamed"][0]
        assert it.warn == (f"renamed to {new} with no deprecated alias left behind; {odd}, new "
                           "and already deprecated, points there: was that meant to be this name?")
        assert it.refs == [new, odd]
        assert names(d, "added-deprecated") == [odd]

    def test_a_rename_is_not_paired_with_an_alias_of_another_name(self) -> None:
        head = [rec("new", t=1), rec("other", t=2),
                rec("odd", t=2, dep=dep(to="other"), al={"k": "plain", "of": "other"})]
        it = cmp([rec("old", t=1), rec("other", t=2)], head).items["renamed"][0]
        assert it.warn == "renamed to new with no deprecated alias left behind"

    def alias(self, n: str, to: str, **kw: object) -> dict:
        return rec(n, dep=dep(to=to), al={"k": "plain", "of": to}, **kw)

    def test_a_removal_beside_an_alias_one_namespace_off(self) -> None:
        """#46064 at `4293ee9`: `MeasureTheory.Lp.foo` removed, and `alias foo` written inside
        `namespace MeasureTheory`, pointing elsewhere. The removal's warning asks; the alias
        is still listed, with no note."""
        base = [rec("M.Lp.foo", t=1), rec("M.bar", t=2)]
        head = [rec("M.bar", t=2), self.alias("M.foo", "M.bar", t=2)]
        d = cmp(base, head)
        it = d.items["removed"][0]
        assert it.warn == ("removed without a deprecation; M.foo, new and already deprecated, "
                           "differs from it only in namespace: was that meant to be this name?")
        assert it.refs == ["M.foo"]
        assert d.items["added-deprecated"][0].note == "alias → M.bar"

    def test_a_deprecation_beside_an_alias_one_namespace_off(self) -> None:
        """#46064's head: the removal now has its alias, so all that is left is a name no one
        used, and it gets a note, not a flag."""
        base = [rec("M.Lp.foo", t=1), rec("M.bar", t=2)]
        head = [self.alias("M.Lp.foo", "M.Lp.foo'", t=1), rec("M.Lp.foo'", t=1),
                rec("M.bar", t=2), self.alias("M.foo", "M.bar", t=2)]
        d = cmp(base, head)
        it = d.items["added-deprecated"][0]
        assert (it.name, it.warn) == ("M.foo", "")
        assert it.note == ("alias → M.bar; M.Lp.foo, deprecated here too, differs from it only "
                           "in namespace")
        assert it.refs == ["M.bar", "M.Lp.foo"]
        assert not d.warnings()

    def test_a_removal_is_asked_about_before_a_deprecation(self) -> None:
        """Each name pairs once."""
        base = [rec("A.foo", t=1), rec("B.foo", t=3), rec("x", t=2)]
        head = [self.alias("B.foo", "B.foo'", t=3), rec("B.foo'", t=3), rec("x", t=2),
                self.alias("C.foo", "x", t=2)]
        d = cmp(base, head)
        assert d.items["removed"][0].warn.endswith("C.foo, new and already deprecated, differs "
                                                   "from it only in namespace: was that meant "
                                                   "to be this name?")
        assert d.items["added-deprecated"][0].note == "alias → x"

    def test_not_for_a_name_a_rename_hint_names_or_a_generated_one(self) -> None:
        """#45865 at `dd66210`'s alias is named by its rename's warning already. A `to_additive`
        alias keeps its last component across namespaces, so it would pair with its source
        (the user, 2026-11-18)."""
        base = [rec("Dense.val", t=1), rec("subtype_val", t=4), rec("Monoid.foo", t=3),
                rec("x", t=2)]
        head = [rec("Dense.subtypeVal", t=1),
                self.alias("Dense.subtype_val", "Dense.subtypeVal", t=1),
                self.alias("subtype_val", "subtypeVal", t=4), rec("subtypeVal", t=4),
                self.alias("Monoid.foo", "x", t=3), rec("x", t=2),
                self.alias("AddMonoid.foo", "x", t=2, x="Monoid.foo", g=True)]
        d = cmp(base, head)
        assert d.items["renamed"][0].refs == ["Dense.subtypeVal", "Dense.subtype_val"]
        assert [it.note for it in d.items["added-deprecated"]] == [
            "alias → x; generated from Monoid.foo", "alias → Dense.subtypeVal"]

    ALIAS = {"k": "plain", "of": "b_new"}
    # `add_deprecations.sh` on two lemmas renamed on consecutive lines (#45735 at `9b01678`):
    # one alias, from the second old name to the first new one.
    RUN_BASE = [rec("b_old", t=1, s="B"), rec("c_old", t=2, s="C")]
    RUN_HEAD = [rec("b_new", t=1, s="B"), rec("c_new", t=2, s="C"),
                rec("c_old", t=1, s="B", dep=dep(to="b_new"), al=ALIAS)]

    def test_a_rename_whose_alias_went_to_a_neighbour(self) -> None:
        d = cmp(self.RUN_BASE, self.RUN_HEAD)
        it = d.items["renamed"][0]
        assert it.name == "b_old" and it.refs == ["b_new", "c_old"]
        assert it.note == "now b_new; the alias pointing there is c_old"
        assert it.warn == ("renamed to b_new with no deprecated alias left behind; the alias "
                           "pointing there is c_old, an existing name that used to state "
                           "something else")
        assert not d.items.get("removed") and not d.items.get("added")
        # The alias's own item is as before: its old statement is under a new name.
        assert d.items["deprecated"][0].old_stmt_at == "c_new"

    def test_an_alias_that_states_what_it_did_is_a_duplicate_deprecated(self) -> None:
        """`c_old` stated what `b_old` did and still does, as an alias of the new name: that
        says nothing of where `b_old` went."""
        head = [rec("b_new", t=1, s="B"),
                rec("c_old", t=1, s="B", dep=dep(to="b_new"), al=self.ALIAS)]
        d = cmp([rec("b_old", t=1, s="B"), rec("c_old", t=1, s="B")], head)
        assert names(d, "removed") == ["b_old"] and not d.items.get("renamed")
        assert d.items["removed"][0].warn == "removed without a deprecation"

    def test_only_a_name_that_stated_the_alias_target_is_paired(self) -> None:
        d = cmp([*self.RUN_BASE, rec("other", t=3, s="D")], self.RUN_HEAD)
        assert names(d, "renamed") == ["b_old"] and names(d, "removed") == ["other"]

    def test_a_to_dual_line_deleted(self) -> None:
        """#45865 at `e9b576f` deleted `@[to_dual (attr := simp)]`. Only the generated side
        has the pair's `x`, so the source's row is the same whether or not it kept the
        attribute. The "−simp" stays where it is."""
        base = [rec("dual", t=1, g=True, x="src", a=["simp"]), rec("src", t=2, a=["simp"])]
        d = cmp(base, [rec("src", t=2)])
        it = d.items["removed"][0]
        assert it.warn == ("removed without a deprecation; it was generated from src, which no "
                           "longer has the translation attribute that made it")
        assert it.refs == ["src"]
        assert [(i.name, i.note) for i in d.items["attrs"]] == [("src", "−simp")]

    def test_a_to_additive_attribute_deleted(self) -> None:
        base = [rec("add_foo", t=1, g=True, x="mul_foo"), rec("mul_foo", t=2)]
        it = cmp(base, [rec("mul_foo", t=2)]).items["removed"][0]
        assert it.warn.endswith("it was generated from mul_foo, which no longer has the "
                                "translation attribute that made it")

    def test_a_source_that_is_itself_a_translation(self) -> None:
        """`src`'s own `x`, from `to_additive`, says nothing of its `to_dual` line."""
        base = [rec("dual", t=1, g=True, x="src"), rec("src", t=2, g=True, x="mul_src"),
                rec("mul_src", t=3)]
        head = [rec("src", t=2, g=True, x="mul_src"), rec("mul_src", t=3)]
        it = cmp(base, head).items["removed"][0]
        assert it.warn.endswith("it was generated from src, which no longer has the "
                                "translation attribute that made it")

    def test_a_source_that_translates_to_a_new_name_kept_its_attribute(self) -> None:
        base = [rec("add_foo", t=1, g=True, x="mul_foo"), rec("mul_foo", t=2)]
        head = [rec("mul_foo", t=2), rec("add_bar", t=3, g=True, x="mul_foo")]
        it = cmp(base, head).items["removed"][0]
        assert it.warn == "removed without a deprecation"

    def test_a_source_that_now_names_an_existing_translation_kept_its_attribute(self) -> None:
        """`@[to_dual existing other]`: `other` gains `src` as its `x`."""
        base = [rec("dual", t=1, g=True, x="src"), rec("src", t=2), rec("other", t=4)]
        head = [rec("src", t=2), rec("other", t=4, x="src")]
        it = cmp(base, head).items["removed"][0]
        assert it.warn == "removed without a deprecation"

    def test_a_deprecated_source_is_not_said_to_have_lost_its_attribute(self) -> None:
        base = [rec("dual", t=1, g=True, x="src"), rec("src", t=2)]
        head = [rec("src", t=2, dep=dep(to="new"), al={"k": "plain", "of": "new"}),
                rec("new", t=2)]
        it = cmp(base, head).items["removed"][0]
        assert "no longer has" not in it.warn

    def test_auto_named_instance_rename_is_noise(self) -> None:
        base = [rec("instFoo", k="def", t=5, a=["instance:1000"])]
        head = [rec("instFooBar", k="def", t=5, a=["instance:1000"])]
        d = cmp(base, head)
        assert names(d, "inst-renamed") == ["instFoo"]
        assert d.shape() == "no API change"


class TestDeprecatedAliasRenamed:
    """#45735: a rename's find-and-replace also renamed older deprecated aliases whose own names
    held the old word, so `enorm_eq_nnnorm` became `eNorm_eq_nnnorm`, deprecated as before."""

    ALIAS = {"k": "plain"}

    def alias(self, name: str, to: str, since: str = "2026-05-25", **over: object) -> dict:
        return rec(name, dep=dep(since, to=to), al=self.ALIAS | {"of": to}, **over)

    def test_the_old_and_new_names_are_one_item(self) -> None:
        base = [rec("ofReal_norm", t=1), self.alias("ofReal_norm_eq_enorm", "ofReal_norm", t=1)]
        head = [rec("ofReal_norm", t=1), self.alias("ofReal_norm_eq_eNorm", "ofReal_norm", t=1)]
        d = cmp(base, head)
        it = d.items["dep-renamed"][0]
        assert it.name == "ofReal_norm_eq_enorm"
        assert it.note == "now ofReal_norm_eq_eNorm, deprecated 2026-05-25 → ofReal_norm"
        assert it.warn == ("deprecated alias renamed to ofReal_norm_eq_eNorm, so code using the old "
                           "name now fails instead of warning; keep the old name")
        assert it.refs == ["ofReal_norm_eq_eNorm", "ofReal_norm"]
        assert d.shape() == "removals"
        assert not d.items.get("dep-removed") and not d.items.get("deprecated")
        assert not d.items.get("added")

    def test_its_target_renamed_in_the_same_pr(self) -> None:
        """The old alias pointed at `bar_enorm`, which this PR renames to `bar_eNorm` and
        deprecates; the renamed alias points at `bar_eNorm`."""
        base = [rec("bar_enorm", t=1), self.alias("foo_enorm", "bar_enorm", t=1)]
        head = [self.alias("bar_enorm", "bar_eNorm", since="2026-11-06", t=1),
                rec("bar_eNorm", t=1), self.alias("foo_eNorm", "bar_eNorm", t=1)]
        d = cmp(base, head)
        assert [(it.name, it.refs) for it in d.items["dep-renamed"]] == [
            ("foo_enorm", ["foo_eNorm", "bar_eNorm"])]
        assert names(d, "deprecated") == ["bar_enorm"]

    def test_not_paired_when_the_statement_differs(self) -> None:
        """A deprecated alias removed and another added, stating something else: a removal
        and a new deprecation, as before."""
        base = [rec("t", t=1), self.alias("old", "t", t=1, s="A")]
        head = [rec("t", t=1), self.alias("new", "t", t=2, s="B")]
        d = cmp(base, head)
        assert names(d, "dep-removed") == ["old"] and names(d, "added-deprecated") == ["new"]
        assert not d.items.get("dep-renamed")

    def test_paired_by_their_targets_without_s_or_semhash(self) -> None:
        """At rollout step 2 the rename changes the type hash of every statement that mentions
        the renamed constant, so the two sides' aliases never state the same. Each is a plain
        alias stating what its target states on its own side, though."""
        base = [rec("t", t=1, s=None), self.alias("old", "t", t=1, s=None)]
        head = [rec("t", t=2, s=None), self.alias("new", "t", t=2, s=None)]
        d = cmp(base, head)
        assert [(it.name, it.refs[0]) for it in d.items["dep-renamed"]] == [("old", "new")]

    def test_not_paired_by_targets_unless_plain_aliases(self) -> None:
        """An `Iff` alias's `.mp` states something other than its target."""
        fwd = {"k": "forward"}
        base = [rec("t", t=1, s=None), rec("old", dep=dep(to="t"), al=fwd | {"of": "t"}, t=1, s=None)]
        head = [rec("t", t=2, s=None), rec("new", dep=dep(to="t"), al=fwd | {"of": "t"}, t=2, s=None)]
        d = cmp(base, head)
        assert names(d, "dep-removed") == ["old"] and not d.items.get("dep-renamed")

    def test_not_paired_when_the_target_differs(self) -> None:
        base = [rec("t1", t=1), rec("t2", t=1), self.alias("old", "t1", t=1)]
        head = [rec("t1", t=1), rec("t2", t=1), self.alias("new", "t2", t=1)]
        d = cmp(base, head)
        assert names(d, "dep-removed") == ["old"] and not d.items.get("dep-renamed")

    def test_the_same_since_is_preferred(self) -> None:
        base = [rec("t", t=1), self.alias("a_enorm", "t", since="2026-05-25", t=1)]
        head = [rec("t", t=1), self.alias("a_eNorm", "t", since="2026-05-25", t=1),
                self.alias("a_added", "t", since="2026-01-01", t=1)]
        d = cmp(base, head)
        assert [it.refs[0] for it in d.items["dep-renamed"]] == ["a_eNorm"]
        assert names(d, "added-deprecated") == ["a_added"]

    def test_past_the_cutoff_the_new_name_should_go(self) -> None:
        """The old alias could have been removed, so the fix is to drop the new name, not to
        restore the old one."""
        base = [rec("t", t=1), self.alias("old", "t", since="2026-01-01", t=1)]
        head = [rec("t", t=1), self.alias("new", "t", since="2026-01-01", t=1)]
        d = cmp(base, head, cutoff=datetime.date(2026, 3, 31))
        assert d.items["dep-renamed"][0].warn == (
            "deprecated alias renamed to new; deprecated 2026-01-01, before the cutoff "
            "2026-03-31, so remove new rather than restore the old name")


class TestNameShuffle:
    """#38489's pattern: `foo` becomes `foo_univ` and `foo'` takes over the name `foo`."""

    BASE = [rec("foo", t=1, s="P univ"), rec("foo'", t=2, s="P S")]
    HEAD = [rec("foo", t=2, s="P S"), rec("foo_univ", t=1, s="P univ")]

    def test_the_changed_name_points_at_where_its_statement_went(self) -> None:
        it = cmp(self.BASE, self.HEAD).items["statement"][0]
        assert it.name == "foo" and it.old_stmt_at == "foo_univ"
        assert it.warn == "now states what foo' did; its old statement moved to foo_univ"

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

    def test_meta_is_listed_not_flagged(self) -> None:
        d = cmp([rec("elabFoo", mt=True), rec("bar")], [rec("elabFoo"), rec("bar", mt=True)])
        assert [(it.name, it.note) for it in d.items["meta"]] == [
            ("bar", "now `meta`"), ("elabFoo", "no longer `meta`")]
        assert d.shape() == "`meta` changes" and not d.warnings()

    def test_meta_counted_in_a_mixed_headline(self) -> None:
        d = cmp([rec("a"), rec("b")], [rec("a", mt=True), rec("b", d=7)])
        assert d.shape() == "mixed: docstring changes + `meta` changes"
        assert headline(d) == "1 docstring change; 1 `meta` change."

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

    def test_reordered_arguments(self) -> None:
        """#45083: removing a shadowing `variable` block put `{x : α}` before the instance
        arguments. Listed with what moved, not as a statement change with a diff."""
        base = [rec("bot_mul", s="∀ {α : Type u_3} [inst : Mul α] {x : α}, ⊥ * x = ⊥")]
        head = [rec("bot_mul", t=1001, s="∀ {α : Type u_1} {x : α} [inst : Mul α], ⊥ * x = ⊥")]
        d = cmp(base, head)
        assert d.shape() == "binder permutations"
        it = d.items["reordered"][0]
        assert it.tier == "T3r" and not it.warn and not it.detail
        assert it.note == "`{x : α}` now before `[Mul α]`; explicit arguments keep their order"
        assert not d.items.get("statement")

    def test_dedup_with_reordered_arguments_is_still_dedup(self) -> None:
        base = [rec("foo", s="∀ [inst : Mul α] {a : α}, P a"), rec("bar")]
        head = [rec("foo", t=1001, s="∀ {a : α} [inst : Mul α], P a"), rec("bar", g=True)]
        assert cmp(base, head).shape() == "de-duplication"

    def test_reserved_names_never_shape_the_delta(self) -> None:
        d = cmp([rec("a"), rec("a.eq_1", rs=True)], [rec("a")])
        assert d.shape() == "no API change"
        assert names(d, "aux") == ["a.eq_1"]

    def test_a_reserved_name_realised_elsewhere_is_not_a_move(self) -> None:
        """#44011: `Fork.ext.congr_simp` is realised in the first module whose `simp` call
        needs it, so it follows the proofs, not the source."""
        d = cmp([rec("a.congr_simp", rs=True, m="M.A")], [rec("a.congr_simp", rs=True, m="M.B")])
        assert d.shape() == "no API change"
        [it] = d.items["aux"]
        assert it.note == "realised in M.B (was M.A)" and it.refs == ["M.B", "M.A"]
        # A name that is reserved on one side only is a declaration written by hand there.
        d = cmp([rec("a.congr_simp", m="M.A")], [rec("a.congr_simp", rs=True, m="M.B")])
        assert names(d, "moved") == ["a.congr_simp"]


def structure(name: str, ctor: str = "mk") -> list[dict]:
    """An inductive type with one constructor, and some of what Lean makes for them."""
    c = f"{name}.{ctor}"
    return [rec(name, k="ind"), rec(c, k="ctor"), rec(f"{name}.rec", k="rec"),
            rec(f"{name}.casesOn", k="def"), rec(f"{name}.noConfusion", k="def"),
            rec(f"{c}.inj"), rec(f"{c}.injEq"), rec(f"{c}.sizeOf_spec")]


class TestKindChange:
    """mathlib4 `d3b6d8f438c`: `NumberField.InfinitePlace.Completion` became an abbreviation,
    and the 10 names Lean had made for it as a structure read as 10 removals without a
    deprecation."""

    def test_listed_not_flagged_with_what_lean_made(self) -> None:
        base = [*structure("Foo"), rec("Foo.below_1", k="def"), rec("Foo.val", k="def"),
                rec("Foo.delab", k="def"), rec("Foo.mul_1")]
        d = cmp(base, [rec("Foo", k="def")])
        [it] = d.items["kind"]
        assert it.note == "was an inductive type, now a definition" and not it.warn
        assert it.made_by_lean == ["Foo.below_1", "Foo.casesOn", "Foo.mk.inj", "Foo.mk.injEq",
                                   "Foo.mk.sizeOf_spec", "Foo.noConfusion", "Foo.rec"]
        # The constructor, a field and what was written by hand are still removals.
        assert names(d, "removed") == ["Foo.delab", "Foo.mk", "Foo.mul_1", "Foo.val"]
        assert not d.folded

    def test_a_constructor_kept_as_a_definition_is_not_listed_again(self) -> None:
        d = cmp(structure("Foo"), [rec("Foo", k="def"), rec("Foo.mk", k="def")])
        assert names(d, "kind") == ["Foo"] and not d.items.get("removed")
        assert d.shape() == "kind changes" and not d.warnings()

    def test_a_definition_made_a_class(self) -> None:
        d = cmp([rec("Foo", k="def")], structure("Foo"))
        [it] = d.items["kind"]
        assert it.note == "was a definition, now an inductive type"
        assert it.made_by_lean == ["Foo.casesOn", "Foo.mk.inj", "Foo.mk.injEq",
                                   "Foo.mk.sizeOf_spec", "Foo.noConfusion", "Foo.rec"]
        assert names(d, "added") == ["Foo.mk"]

    def test_a_structure_kept_as_a_deprecated_alias(self) -> None:
        base = [*structure("Foo"), rec("Bar", k="ind")]
        head = [rec("Foo", k="def", dep=dep(to="Bar"), al={"k": "plain", "of": "Bar"}),
                rec("Bar", k="ind")]
        d = cmp(base, head)
        [it] = d.items["deprecated"]
        assert it.made_by_lean == ["Foo.casesOn", "Foo.mk.inj", "Foo.mk.injEq",
                                   "Foo.mk.sizeOf_spec", "Foo.noConfusion", "Foo.rec"]
        assert not d.items.get("kind") and names(d, "removed") == ["Foo.mk"]

    def test_what_lean_makes_for_a_type_that_stays_one_is_not_folded(self) -> None:
        d = cmp(structure("Foo"), [*structure("Foo"), rec("Foo.ctorIdx", k="def")])
        assert not d.items.get("kind") and names(d, "added") == ["Foo.ctorIdx"]


def restated(name: str, k: str = "thm", self_binder: bool = False, **over: object) -> tuple:
    """A row on each side whose statement changed, binding its structure as `self` if asked."""
    b = "[self : Foo] → " if self_binder else ""
    return (rec(name, k=k, t=1000, s=f"{b}old statement of {name}", **over),
            rec(name, k=k, t=1001, s=f"{b}new statement of {name}", **over))


def field_restated(*fields: str, extra: tuple = ()) -> tuple[list[dict], list[dict]]:
    """#45277's shape: `Foo`'s fields restated, and with them the statements of its
    constructor, `rec` and `casesOn`, and the bodies of `casesOn` and `mk.noConfusion`."""
    pairs = [restated(f"Foo.{f}", self_binder=True) for f in fields]
    pairs += [restated("Foo.mk", k="ctor"), restated("Foo.rec", k="rec"),
              restated("Foo.casesOn", k="def", v=1)]
    base = [rec("Foo", k="ind"), *(b for b, _ in pairs), rec("Foo.mk.noConfusion", k="def", v=1),
            rec("Foo.lemma")]
    head = [rec("Foo", k="ind"), *(h for _, h in pairs), rec("Foo.mk.noConfusion", k="def", v=2),
            rec("Foo.lemma")]
    head = [{**r, "v": 2} if r["n"] == "Foo.casesOn" else r for r in head]
    for b, h in extra:
        base.append(b)
        head.append(h)
    return base, head


class TestFieldRestated:
    """#45277: `TensorSigns.ε'_succ` restated, one line of the diff, changed 5 statements and
    5 bodies of names Lean made for `TensorSigns`, listed under the field."""

    def test_what_lean_made_is_listed_under_the_field(self) -> None:
        d = cmp(*field_restated("f"))
        [it] = d.items["statement"]
        assert it.name == "Foo.f" and it.structure == "Foo"
        assert it.made_by_lean == ["Foo.casesOn", "Foo.mk", "Foo.mk.noConfusion", "Foo.rec"]
        assert not d.items.get("value") and not d.warnings()
        assert d.shape() == "statement changes"
        assert headline(d) == "1 statement changed."

    def test_two_fields_restated_fold_nothing(self) -> None:
        """Which field each name changed with is not said."""
        d = cmp(*field_restated("f", "g"))
        assert names(d, "statement") == ["Foo.casesOn", "Foo.f", "Foo.g", "Foo.mk", "Foo.rec"]
        assert names(d, "value") == ["Foo.casesOn", "Foo.mk.noConfusion"]
        assert not any(it.made_by_lean for it in d.items["statement"])

    def test_a_lemma_binding_self_is_not_a_field(self) -> None:
        """A hand-written lemma with a binder named `self`, restated while the constructor
        kept its statement, folds nothing."""
        (b, h), (rb, rh) = restated("Foo.bar", self_binder=True), restated("Foo.rec", k="rec")
        d = cmp([rec("Foo", k="ind"), rec("Foo.mk", k="ctor"), rb, b],
                [rec("Foo", k="ind"), rec("Foo.mk", k="ctor"), rh, h])
        assert names(d, "statement") == ["Foo.bar", "Foo.rec"]
        assert not d.items["statement"][0].made_by_lean

    def test_one_that_changed_in_more_stays_listed(self) -> None:
        """`casesOn` also lost `reducible`: that is not the field's doing."""
        base, head = field_restated("f")
        head = [{**r, "a": []} if r["n"] == "Foo.casesOn" else r for r in head]
        base = [{**r, "a": ["reducibility:[reducible]"]} if r["n"] == "Foo.casesOn" else r
                for r in base]
        d = cmp(base, head)
        [f] = [it for it in d.items["statement"] if it.name == "Foo.f"]
        assert f.made_by_lean == ["Foo.mk", "Foo.mk.noConfusion", "Foo.rec"]
        assert names(d, "statement") == ["Foo.casesOn", "Foo.f"]
        assert names(d, "value") == ["Foo.casesOn"] and names(d, "attrs") == ["Foo.casesOn"]

    def test_the_comment_counts_them_and_the_text_report_points_to_the_json(self) -> None:
        d = cmp(*field_restated("f"))
        md = render_markdown(d, headline(d), None)
        assert ("* `Foo.f` _(and the 4 declarations Lean made for `Foo` that changed with it)_"
                in md)
        assert "Foo.rec" not in md
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            report(d, types.SimpleNamespace(base="b", head="h", verbose=False))
        assert "Foo.f  (+4 names Lean made for Foo changed with it, in the JSON)" in out.getvalue()


class TestAttributes:
    """Attribute changes, in words where a tag carries a parameter, and generated copies
    listed under their source (#45083)."""

    def test_an_instance_priority_change_is_one_change(self) -> None:
        assert describe_attrs(["instance:1000"], ["instance:90"]) == "instance priority 1000 → 90"

    def test_an_instance_gained_or_lost(self) -> None:
        assert describe_attrs([], ["instance:1000"]) == "now a global instance"
        assert describe_attrs([], ["instance:100"]) == "now a global instance, priority 100"
        assert describe_attrs(["instance:100"], []) == "no longer a global instance"

    def test_reducibility_names_both_levels(self) -> None:
        """`semireducible` is never recorded: it is what no tag means."""
        assert (describe_attrs(["reducibility:[reducible]"], ["reducibility:[irreducible]"])
                == "reducibility reducible → irreducible")
        assert (describe_attrs(["reducibility:[reducible]"], [])
                == "reducibility reducible → semireducible")
        assert (describe_attrs([], ["reducibility:[irreducible]"])
                == "reducibility semireducible → irreducible")

    def test_other_attributes_read_as_before(self) -> None:
        assert describe_attrs(["norm_cast", "push_cast", "simp"], []) == "−norm_cast −push_cast −simp"
        assert (describe_attrs(["ext", "instance:1000"], ["instance:90", "simp"])
                == "instance priority 1000 → 90; +simp −ext")

    def test_a_generated_copy_with_the_same_change_is_listed_under_its_source(self) -> None:
        base = [rec("instMul", a=["instance:1000"]),
                rec("instAdd", a=["instance:1000"], g=True, x="instMul")]
        head = [rec("instMul", a=["instance:90"]),
                rec("instAdd", a=["instance:90"], g=True, x="instMul")]
        d = cmp(base, head)
        assert [(it.name, it.note, it.copies) for it in d.items["attrs"]] == [
            ("instMul", "instance priority 1000 → 90", ["instAdd"])]
        assert d.count("attrs") == 1

    def test_a_copy_that_changed_otherwise_is_listed_on_its_own(self) -> None:
        base = [rec("instMul", a=["instance:1000"]),
                rec("instAdd", a=["instance:1000"], g=True, x="instMul")]
        head = [rec("instMul", a=["instance:90"]),
                rec("instAdd", a=["instance:100"], g=True, x="instMul")]
        assert names(cmp(base, head), "attrs") == ["instAdd", "instMul"]

    def test_a_hand_written_translation_is_listed_on_its_own(self) -> None:
        base = [rec("instMul", a=["instance:1000"]), rec("instAdd", a=["instance:1000"], x="instMul")]
        head = [rec("instMul", a=["instance:90"]), rec("instAdd", a=["instance:90"], x="instMul")]
        assert names(cmp(base, head), "attrs") == ["instAdd", "instMul"]

    def test_a_chain_of_translations_folds_into_its_first_source(self) -> None:
        rows = lambda a: [rec("mul", a=a), rec("add", a=a, g=True, x="mul"),
                          rec("addDual", a=a, g=True, x="add")]
        d = cmp(rows(["simp"]), rows([]))
        assert [(it.name, sorted(it.copies)) for it in d.items["attrs"]] == [
            ("mul", ["add", "addDual"])]

    def test_duals_that_name_each_other_stay_apart(self) -> None:
        """Dumps from before `x` was directional give both sides of a `to_dual` pair an `x`,
        and `g` can be wrong, so `x` can form a cycle. Folding must not loop on one."""
        rows = lambda a: [rec("le", a=a, g=True, x="ge"), rec("ge", a=a, g=True, x="le")]
        assert names(cmp(rows(["simp"]), rows([])), "attrs") == ["ge", "le"]

    def test_reordered_copies_fold_when_the_same_binders_moved(self) -> None:
        def rows(order: str) -> list[dict]:
            stmt = {"old": "∀ {α : Type u} [inst : C α] {x : α}, ⊥ OP x = ⊥",
                    "new": "∀ {α : Type u} {x : α} [inst : C α], ⊥ OP x = ⊥"}[order]
            t = 1000 if order == "old" else 1001
            return [rec("bot_mul", t=t, s=stmt.replace("C", "Mul").replace("OP", "*")),
                    rec("bot_add", t=t, s=stmt.replace("C", "Add").replace("OP", "+"),
                        g=True, x="bot_mul")]
        d = cmp(rows("old"), rows("new"))
        assert [(it.name, it.copies) for it in d.items["reordered"]] == [("bot_mul", ["bot_add"])]
        assert len(d.tiers["T3r"]) == 2

    def test_reordered_copies_that_moved_other_binders_stay_apart(self) -> None:
        base = [rec("f", s="∀ {a : α} {b : α} {c : α}, P a b c"),
                rec("g", s="∀ {a : α} {b : α} {c : α}, Q a b c", g=True, x="f")]
        head = [rec("f", t=2, s="∀ {b : α} {a : α} {c : α}, P a b c"),
                rec("g", t=2, s="∀ {a : α} {c : α} {b : α}, Q a b c", g=True, x="f")]
        assert names(cmp(base, head), "reordered") == ["f", "g"]


class TestDsimp:
    """`defeq` in `a`, the tag `dsimp` reads (#44011)."""

    def test_defeq_reads_as_what_dsimp_uses(self) -> None:
        assert describe_attrs(["simp"], ["defeq", "simp"]) == "now used by `dsimp`"
        assert describe_attrs(["defeq"], []) == "no longer used by `dsimp`"
        assert describe_attrs(["defeq"], ["simp"]) == "+simp; no longer used by `dsimp`"

    def test_a_simp_lemma_that_loses_defeq_is_flagged(self) -> None:
        """It stays in the simp set, so nothing fails: `dsimp` just stops using it."""
        d = cmp([rec("f_x", a=["defeq", "simp"])], [rec("f_x", a=["simp"])])
        [it] = d.items["attrs"]
        assert it.warn.startswith("no longer used by `dsimp`, though still `simp`")
        # Not a `simp` lemma: `dsimp [f_x]` names it, and stops compiling if it cannot be used.
        d = cmp([rec("f_x", a=["defeq"])], [rec("f_x", a=[])])
        assert d.warnings() == []
        # Losing `simp` with it: no longer in the simp set at all, which the note says.
        d = cmp([rec("f_x", a=["defeq", "simp"])], [rec("f_x", a=[])])
        assert d.warnings() == [] and d.items["attrs"][0].note == "−simp; no longer used by `dsimp`"

    def test_gains_fold_under_the_definition_whose_reducibility_changed(self) -> None:
        """`opMap_τ₁` under `opMap`, the longest name it extends, and not under `op`."""
        made = "reducibility:[implicit_reducible]"
        base = [rec("op", k="def"), rec("opMap", k="def"), rec("opMap_τ₁", a=["simp"]),
                rec("opMap_τ₂", a=["simp"]), rec("op_X", a=["simp"]), rec("other", a=["simp"])]
        head = [rec("op", k="def", a=[made]), rec("opMap", k="def", a=[made]),
                rec("opMap_τ₁", a=["defeq", "simp"]), rec("opMap_τ₂", a=["defeq", "simp"]),
                rec("op_X", a=["defeq", "simp"]), rec("other", a=["defeq", "simp"])]
        d = cmp(base, head)
        assert {it.name: it.dsimp for it in d.items["attrs"]} == {
            "op": ["op_X"], "opMap": ["opMap_τ₁", "opMap_τ₂"], "other": []}
        assert headline(d) == ("3 attribute changes (+3 lemmas now used by `dsimp`).")

    def test_a_generated_copy_brings_its_lemmas_under_its_source(self) -> None:
        """#45277: `down`, `up`'s generated dual, folds into `up`, and `down_Rel` with it,
        named after `down`. It used to be dropped."""
        made = "reducibility:[implicit_reducible]"
        base = [rec("up", k="def"), rec("down", k="def", g=True, x="up"),
                rec("up_Rel", a=["simp"]), rec("down_Rel", a=["simp"], g=True, x="up_Rel")]
        head = [rec("up", k="def", a=[made]), rec("down", k="def", a=[made], g=True, x="up"),
                rec("up_Rel", a=["defeq", "simp"]),
                rec("down_Rel", a=["defeq", "simp"], g=True, x="up_Rel")]
        d = cmp(base, head)
        [it] = d.items["attrs"]
        assert (it.name, it.copies, it.dsimp) == ("up", ["down"], ["up_Rel", "down_Rel"])
        assert dsimp_by_owner(it) == {"up": ["up_Rel"], "down": ["down_Rel"]}
        assert headline(d) == ("1 attribute change (+1 generated copy; +2 lemmas now used by "
                               "`dsimp`).")

    def test_a_loss_or_another_change_is_never_folded(self) -> None:
        made = "reducibility:[implicit_reducible]"
        base = [rec("f", k="def", a=[made]), rec("f_x", a=["defeq", "simp"]),
                rec("f_y", a=["simp"])]
        head = [rec("f", k="def"), rec("f_x", a=["simp"]), rec("f_y", a=["defeq"])]
        d = cmp(base, head)
        assert sorted(names(d, "attrs")) == ["f", "f_x", "f_y"]
        assert d.items["attrs"][0].dsimp == []


class TestUniverseOrder:
    """#40964: writing `TopModuleCat.{v} R` for `TopModuleCat R` declared 45 declarations'
    universes in another order. The type hash ignores the declared order, and `uo` records it
    where it is not the canonical one."""

    def test_universes_reordered(self) -> None:
        base = [rec("Hom.hom")]
        head = [rec("Hom.hom", uo={"d": ["v", "u"], "p": [1, 0]})]
        d = cmp(base, head)
        assert d.shape() == "universe reorders"
        it = d.items["univ-reordered"][0]
        assert it.note == "universes `.{u, v}` → `.{v, u}`" and not it.warn
        assert not d.items.get("statement") and not d.items.get("noise-stmt")

    def test_the_same_order_under_other_names_is_no_change(self) -> None:
        base = [rec("a", uo={"d": ["v_1", "u_1"], "p": [1, 0]})]
        head = [rec("a", uo={"d": ["v", "u"], "p": [1, 0]})]
        assert cmp(base, head).shape() == "no API change"

    def test_back_to_canonical_order_is_written_in_the_base_names(self) -> None:
        base = [rec("a", uo={"d": ["w", "u", "v"], "p": [2, 0, 1]})]
        d = cmp(base, [rec("a")])
        assert d.items["univ-reordered"][0].note == (
            "universes `.{w, u, v}` → `.{u, v, w}` (in the base's names)")

    def test_both_sides_out_of_canonical_order(self) -> None:
        base = [rec("a", uo={"d": ["u_2", "u_1", "u_3"], "p": [1, 0, 2]})]
        head = [rec("a", uo={"d": ["w", "u", "v"], "p": [2, 0, 1]})]
        assert cmp(base, head).items["univ-reordered"][0].note == (
            "universes `.{v, u, w}` → `.{w, u, v}` (in the head's names)")

    def test_not_asked_when_the_statement_changed(self) -> None:
        """Canonical positions follow the type, so they correspond only while it is the same:
        reordering binders reorders them with no change to what `foo.{a, b}` binds."""
        base = [rec("a", s="∀ {α : Type u} {β : Type v}, P α β")]
        head = [rec("a", t=1001, s="∀ {β : Type v} {α : Type u}, P α β",
                    uo={"d": ["u", "v"], "p": [1, 0]})]
        d = cmp(base, head)
        assert names(d, "reordered") == ["a"] and not d.items.get("univ-reordered")

    def test_the_same_names_in_other_places_say_whose_names(self) -> None:
        """#44647: `to_dual` made `ReflectsColimitsOfSize.{w', w}` of a hand-written
        `ReflectsColimitsOfSize.{w, w'}`, both declared `.{w', w}`: `w'` changed meaning."""
        base = [rec("a", uo={"d": ["w'", "w"], "p": [1, 0]})]
        head = [rec("a")]
        assert cmp(base, head).items["univ-reordered"][0].note == (
            "universes `.{w', w}` → `.{w, w'}` (in the base's names)")
        base = [rec("a", uo={"d": ["w'", "w", "u"], "p": [2, 1, 0]})]
        head = [rec("a", uo={"d": ["w'", "w", "u"], "p": [1, 2, 0]})]
        assert cmp(base, head).items["univ-reordered"][0].note == (
            "universes `.{w, w', u}` → `.{w', w, u}` (in the head's names)")

    def test_a_dedup_with_universes_reordered_is_still_dedup(self) -> None:
        base = [rec("colim"), rec("lim")]
        head = [rec("colim", g=True, x="lim", uo={"d": ["v", "u"], "p": [1, 0]}), rec("lim")]
        d = cmp(base, head)
        assert d.shape() == "de-duplication"
        assert names(d, "univ-reordered") == ["colim"]

    def test_counted_in_a_mixed_headline(self) -> None:
        from compareApi import headline
        base = [rec("a"), rec("b")]
        head = [rec("a", uo={"d": ["v", "u"], "p": [1, 0]}), rec("b", d=7)]
        d = cmp(base, head)
        assert d.shape() == "mixed: universe reorders + docstring changes"
        assert headline(d) == "1 declaration with its universes reordered; 1 docstring change."

    def test_a_deprecated_alias_notes_its_universes_reordered(self) -> None:
        base = [rec("old")]
        head = [rec("old", dep=dep(to="new"), al={"k": "plain", "of": "new"},
                    uo={"d": ["v", "u"], "p": [1, 0]}), rec("new", uo={"d": ["v", "u"], "p": [1, 0]})]
        it = cmp(base, head).items["deprecated"][0]
        assert it.note == "alias → new (new name); the old name's universes `.{u, v}` → `.{v, u}`"
        assert not it.warn


class TestUniverseChange:
    """#40964's review: "it is hard to check by hand if this doesn't accidentally de-generalise
    a declaration", as `{X Y : ModuleCat R}` → `{X Y : ModuleCat.{v} R}` would if `X` and `Y`
    could live in different universes. The printed type has no universes, so it reads the same;
    `te`, the type hash with universe levels erased, tells it from an instance path (T2)."""

    def test_a_de_generalisation_that_prints_the_same(self) -> None:
        s = "∀ {R : Type u} [Ring R] {X Y : ModuleCat R}, P X Y"
        base = [rec("a", t=1, te=50, nu=3, s=s)]
        head = [rec("a", t=2, te=50, nu=2, s=s)]
        d = cmp(base, head)
        assert d.shape() == "statement changes"
        it = d.items["univ-changed"][0]
        assert (it.tier, it.note, it.detail, it.warn) == ("T4u", "3 universe parameters → 2", "", "")
        assert not d.items.get("noise-stmt") and not d.items.get("statement")

    def test_without_te_it_is_an_instance_path_as_before(self) -> None:
        """Dumps from before `te` was recorded read as they did."""
        base = [rec("a", t=1, nu=3)]
        head = [rec("a", t=2, nu=2)]
        d = cmp(base, head)
        assert names(d, "noise-stmt") == ["a"] and not d.items.get("univ-changed")

    def test_an_instance_path_is_still_t2(self) -> None:
        base = [rec("a", t=1, te=50, nu=1)]
        head = [rec("a", t=2, te=51, nu=1)]
        d = cmp(base, head)
        assert names(d, "noise-stmt") == ["a"] and d.shape() == "no API change"

    def test_as_many_universes(self) -> None:
        base = [rec("a", t=1, te=50, nu=2)]
        head = [rec("a", t=2, te=50, nu=2)]
        assert cmp(base, head).items["univ-changed"][0].note == "2 universe parameters, as before"

    def test_a_generalisation_shows_the_printed_types(self) -> None:
        from compareApi import headline
        from renderDelta import render_markdown
        base = [rec("a", t=1, te=50, s="∀ (M : Type), P M")]
        head = [rec("a", t=2, te=50, nu=1, s="∀ (M : Type u), P M")]
        d = cmp(base, head)
        it = d.items["univ-changed"][0]
        assert it.note == "0 universe parameters → 1"
        assert it.detail == "∀ (M : Type), P M\n        -> ∀ (M : Type u), P M"
        md = render_markdown(d, headline(d), None)
        assert "<details open><summary>statements changed only in their universes (1)</summary>" in md
        assert "  - ∀ (M : Type),\n  + ∀ (M : Type u),\n      P M" in md

    def test_without_s_it_is_told_from_a_real_change(self) -> None:
        """Rollout step 2 has no printed type, so every moved `t` was T4; `te` needs none."""
        base = [rec("a", t=1, te=50, nu=2, s=None), rec("b", t=1, te=60, s=None)]
        head = [rec("a", t=2, te=50, nu=1, s=None), rec("b", t=2, te=61, s=None)]
        d = cmp(base, head)
        assert names(d, "univ-changed") == ["a"] and names(d, "statement") == ["b"]

    def test_counted_in_a_mixed_headline(self) -> None:
        from compareApi import headline
        base = [rec("a", t=1, te=50, nu=2), rec("b")]
        head = [rec("a", t=2, te=50, nu=1), rec("b", d=7)]
        d = cmp(base, head)
        assert d.shape() == "mixed: statement changes + docstring changes"
        assert headline(d) == "1 statement changed only in its universes; 1 docstring change."

    def test_a_deprecated_alias_whose_universes_changed_is_flagged(self) -> None:
        base = [rec("old", t=1, te=50, nu=2)]
        head = [rec("old", t=2, te=50, nu=1, dep=dep(to="new"), al={"k": "plain", "of": "new"}),
                rec("new", t=2, te=50, nu=1)]
        it = cmp(base, head).items["deprecated"][0]
        assert it.warn == "the old name's universes changed: 2 universe parameters → 1"

    def test_it_blocks_a_de_duplication(self) -> None:
        import contextlib
        import io
        from compareApi import dedup_verdict
        base = [rec("a", t=1, te=50, nu=2), rec("b")]
        head = [rec("a", t=2, te=50, nu=1, g=True, x="b"), rec("b")]
        with contextlib.redirect_stdout(io.StringIO()) as out:
            assert dedup_verdict(cmp(base, head)) == 1
        assert "statements changed in their universes (T4u)" in out.getvalue()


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

    def test_no_theorem_is_no_claim(self) -> None:
        """#45667, pruned to definitions: with no theorem and no proof hash, "every theorem has
        a proof hash" holds vacuously, and once claimed "no proof term either"."""
        from compareApi import headline
        r = rec("f", k="def", v=7)
        assert "proofs are not compared" in headline(cmp([r], [dict(r)]))
        s = rec("f", k="def", v=7, sem={"st": 1, "pi": 1, "pf": 3})
        assert "no proof term either" in headline(cmp([s], [dict(s)]))


class TestNormalise:
    def test_old_dumps_carry_deprecation_as_an_attribute(self) -> None:
        r = normalise(rec("a", a=["simp", "deprecated:b"]))
        assert r["a"] == ["simp"]
        assert r["dep"]["to"] == "b"

    def test_anonymous_target_means_none(self) -> None:
        assert normalise(rec("a", a=["deprecated:[anonymous]"]))["dep"]["to"] is None
