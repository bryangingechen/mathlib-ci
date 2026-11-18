"""Tests for the Markdown renderer: layout, and that Lean-sourced text cannot break out.

Names, statements and deprecation messages all come from mathlib source, and the comment
they land in is later re-parsed by the bot that patches it, so the escaping is load-bearing.
"""

from __future__ import annotations

import hashlib
import re

import pytest

import renderDelta
from compareApi import compare, headline
from renderDelta import Links, code, esc, fenced, render_markdown, with_refs
from test_shapes import dep, rec

HEAD, BASE = "h" * 40, "b" * 40
PR = Links.for_pr("o/r", 7, HEAD, BASE)
DIFF = "https://github.com/o/r/pull/7/files"


def md(base, head, bmods=(), hmods=(), links=None) -> str:
    d = compare({r["n"]: r for r in base}, {r["n"]: r for r in head},
                {m["mod"]: m for m in bmods}, {m["mod"]: m for m in hmods})
    return render_markdown(d, headline(d), "0123456789abcdef", links)


def mod(name: str, src: str | None = "1") -> dict:
    return {"mod": name, "dm": None, "md": None, "src": src}


def anchor(path: str) -> str:
    return "#diff-" + hashlib.sha256(path.encode()).hexdigest()


class TestLayout:
    def test_keeps_the_existing_stamp_and_counts(self) -> None:
        out = md([rec("a"), rec("b", dep=dep())], [rec("a")])
        assert out.startswith("#### Declarations diff (Lean)")
        assert "✅ **Lean-aware diff**" in out and "`0123456`" in out
        assert "* **+0** new declarations" in out and "* **−1** removed declarations" in out

    def test_shape_line(self) -> None:
        assert "**Shape: deprecation removal.**" in md([rec("b", dep=dep())], [])

    def test_warning_box_only_when_needed(self) -> None:
        assert "[!WARNING]" not in md([rec("b", dep=dep())], [])
        out = md([rec("b", t=5)], [])
        assert "[!WARNING]" in out and "`b` — removed without a deprecation" in out

    def test_statement_change_shows_a_diff(self) -> None:
        out = md([rec("a", s="P x")], [rec("a", t=2, s="Q x")])
        assert "- P x" in out and "+ Q x" in out

    def test_no_diff_when_the_statement_only_mentions_renamed_names(self) -> None:
        """#45536 showed diffs with identical sides: deprecations that passed (T1s, T2) were
        given a diff because their position was under the cap."""
        base = [rec("a", s="P ‖x‖₊")]
        head = [rec("a", t=2, s="P ‖x‖₊", dep=dep(to="b"), al={"k": "plain", "of": "b"}),
                rec("b", t=2, s="P ‖x‖₊")]
        assert "```diff" not in md(base, head)

    def test_no_diff_when_another_name_holds_the_old_statement(self) -> None:
        base = [rec("Foo.old", s="P f")]
        head = [rec("Foo.old", t=3, s="Q", dep=dep(to="new"), al={"k": "plain", "of": "new"}),
                rec("new", t=3, s="Q"), rec("Foo.new", s="P f")]
        out = md(base, head)
        assert "```diff" not in out
        assert "`Foo.new` (new) states what the old name did" in out

    def test_a_changed_alias_with_nowhere_else_shows_a_diff(self) -> None:
        base = [rec("old", s="P a")]
        head = [rec("old", t=2, s="Q a", dep=dep(to="new"), al={"k": "plain", "of": "new"}),
                rec("new", t=2, s="Q a")]
        out = md(base, head)
        assert "- P a" in out and "+ Q a" in out

    def test_moves_are_grouped_by_module_pair(self) -> None:
        base = [rec(n, m="Mathlib.A") for n in ("a", "b", "c")]
        head = [rec(n, m="Mathlib.B") for n in ("a", "b", "c")]
        out = md(base, head)
        assert "`Mathlib.A` → `Mathlib.B`: 3 declarations" in out

    def test_noise_is_kept_out_of_the_main_lists(self) -> None:
        out = md([rec("a"), rec("a.eq_1", rs=True)], [rec("a")])
        assert "Not counted as changes (1)" in out

    def test_headings_leave_out_the_statement_tier(self) -> None:
        """"(T3r)" means something only to a reader of `DESIGN.md`."""
        out = md([rec("r", s="∀ [inst : Mul α] {x : α}, P x"), rec("p", s="∀ {a b : α}, P a b"),
                  rec("n", s="P")],
                 [rec("r", t=2, s="∀ {x : α} [inst : Mul α], P x"),
                  rec("p", t=2, s="∀ {a b : α}, P b a"), rec("n", t=2, s="P")])
        assert "<summary>arguments reordered under the same name (1)</summary>" in out
        assert "<summary>binders permuted under the same name (1)</summary>" in out
        assert "**statements differing only in instance paths** (1)" in out
        assert "(T" not in out

    def test_generated_copies_are_named_under_their_source(self) -> None:
        rows = lambda a: [rec("instMul", a=a), rec("instAdd", a=a, g=True, x="instMul")]
        out = md(rows(["instance:1000"]), rows(["instance:90"]))
        assert ("* `instMul` — instance priority 1000 → 90 _(likewise `instAdd`, generated "
                "from it)_") in out
        assert "attributes changed (1)" in out

    def test_lemmas_now_used_by_dsimp_are_counted_under_their_definition(self) -> None:
        made = "reducibility:[implicit_reducible]"
        out = md([rec("A.opMap", k="def"), rec("A.opMap_τ₁", a=["simp"])],
                 [rec("A.opMap", k="def", a=[made]), rec("A.opMap_τ₁", a=["defeq", "simp"])])
        assert ("* `A.opMap` — reducibility semireducible → implicit_reducible _(and 1 lemma "
                "`opMap_…`, now used by `dsimp`)_") in out
        assert "attributes changed (1)" in out

    def test_a_generated_copys_lemmas_are_named_after_the_copy(self) -> None:
        made = "reducibility:[implicit_reducible]"
        rows = lambda a, la: [rec("C.up", k="def", a=a), rec("C.up_Rel", a=la),
                              rec("C.down", k="def", a=a, g=True, x="C.up"),
                              rec("C.down_Rel", a=la, g=True, x="C.up_Rel")]
        out = md(rows([], ["simp"]), rows([made], ["defeq", "simp"]))
        assert ("* `C.up` — reducibility semireducible → implicit_reducible _(likewise "
                "`C.down`, generated from it)_ _(and 2 lemmas `up_…` and `down_…`, now used by "
                "`dsimp`)_") in out


class TestGrouping:
    def test_one_module_is_not_a_group(self) -> None:
        out = md([rec("a"), rec("b")], [rec("a", a=["simp"]), rec("b", a=["simp"])])
        assert "* `a` — +simp" in out and "`Mathlib.Test` (2)" not in out

    def test_items_in_several_modules_are_grouped(self) -> None:
        base = [rec("a", m="Mathlib.Y"), rec("b", m="Mathlib.X"), rec("c", m="Mathlib.Y")]
        head = [{**r, "a": ["simp"]} for r in base]
        out = md(base, head)
        x, y = out.index("* `Mathlib.X` (1)"), out.index("* `Mathlib.Y` (2)")
        assert x < out.index("  * `b`") < y < out.index("  * `a`") < out.index("  * `c`")

    def test_flagged_items_lead_and_their_module_with_them(self) -> None:
        base = [rec("a", m="Mathlib.A"), rec("z", m="Mathlib.Z")]
        head = [rec("a", m="Mathlib.A", dep=dep(to="a2")), rec("a2", m="Mathlib.A"),
                rec("z", m="Mathlib.Z", t=9, s="Q", dep=dep(to="z2")),
                rec("z2", m="Mathlib.Z", t=9, s="Q")]
        out = md(base, head)
        section = out[out.index("newly deprecated"):]
        assert section.index("`Mathlib.Z`") < section.index("`Mathlib.A`")

    def test_flagged_items_lead_a_class_in_one_module(self) -> None:
        out = md([rec("a", d="1"), rec("b", d="1")], [rec("a", d="2"), rec("b")])
        section = out[out.index("docstrings changed (2)"):]
        assert section.index("`b` — lost") < section.index("`a` — reworded")

    def test_items_with_something_to_say_lead_the_plain_renames(
            self, monkeypatch: pytest.MonkeyPatch) -> None:
        """A class shows its first 40 items, and a rename PR has hundreds of plain renames:
        #45735's two notes and #45865's alias under a name that never existed fell past them.
        A deprecation with a note, or that is not a rename, comes first, its module with it.
        (#45865's alias is a new name already deprecated now, a class of its own.)"""
        monkeypatch.setattr(renderDelta, "MAX_ITEMS_PER_CLASS", 2)

        def alias(n: str, to: str, **kw: object) -> dict:
            return rec(n, dep=dep(to=to), al={"k": "plain", "of": to}, **kw)

        base = ([rec(f"a{i}", m="Mathlib.A") for i in range(3)]
                + [rec("z", m="Mathlib.Z"), rec("m", m="Mathlib.M"), rec("c", m="Mathlib.M")])
        head = ([alias(f"a{i}", f"b{i}", m="Mathlib.A") for i in range(3)]
                + [rec(f"b{i}", m="Mathlib.A") for i in range(3)]
                + [alias("z", "z2", m="Mathlib.Z", p=True), rec("z2", m="Mathlib.Z"),
                   alias("m", "c", m="Mathlib.M"), rec("c", m="Mathlib.M")])
        out = md(base, head)
        section = out[out.index("newly deprecated (5)"):]
        assert "  * `m` — alias → `c` (existing name)" in section
        assert "  * `z` — alias → `z2` (new name); `protected` now" in section
        assert "`a0`" not in section and "* _…and 3 more in 1 other module_" in section

    def test_the_cap_counts_across_modules(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(renderDelta, "MAX_ITEMS_PER_CLASS", 3)
        base = [rec(f"{m}{i}", m=f"Mathlib.{m}", d="1") for m in "ABC" for i in range(2)]
        out = md(base, [{**r, "d": "2"} for r in base])
        assert "* `Mathlib.A` (2)" in out and "* `Mathlib.B` (2)" in out
        assert "  * _…and 1 more_" in out and "* _…and 2 more in 1 other module_" in out
        assert "`C0`" not in out

    def test_a_diff_sits_inside_its_nested_item(self) -> None:
        base = [rec("a", m="Mathlib.A", s="P x"), rec("b", m="Mathlib.B", s="P y")]
        head = [rec("a", m="Mathlib.A", t=2, s="Q x"), rec("b", m="Mathlib.B", t=2, s="Q y")]
        out = md(base, head)
        assert "  * `a`\n\n    ```diff\n    - P x\n    + Q x\n    ```" in out


class TestStatementDiff:
    """A statement diff marks only the lines that changed: one binder or hypothesis per line,
    each wrapped by itself, unchanged runs cut to `⋯`."""

    def diff(self, b: str, h: str) -> list[str]:
        out = md([rec("a", s=b)], [rec("a", t=2, s=h)])
        body = out[out.index("```diff\n") + 8:]
        return [ln.removeprefix("  ") for ln in body[:body.index("```")].splitlines() if ln.strip()]

    def test_one_line_per_binder_and_hypothesis(self) -> None:
        assert renderDelta.statement_lines(
            "∀ {α : Type u_1} {f : α → α} [inst : Foo α] (x : α),\n  P x →\n    Q x →\n      f x = x"
        ) == ["∀ {α : Type u_1}", "      {f : α → α}", "      [Foo α]", "      (x : α),",
              "  P x →", "  Q x →", "  f x = x"]

    def test_a_definition_type(self) -> None:
        assert renderDelta.statement_lines("{α : Type u} → [inst : Foo α] → α → Bool") == [
            "{α : Type u} →", "  [Foo α] →", "  α →", "  Bool"]

    def test_a_hypothesis_dropped_is_one_line(self) -> None:
        """#45277's `alternatingConst_iCycles_even_comp`: the pretty-printer nests each arrow
        further in, so the old diff was every line of both sides."""
        b = ("∀ {C : Type u_1} [inst : Category C] {A : C} {c : ComplexShape ℕ} {j : ℕ},\n"
             "  c.Rel (c.prev j) j →\n    c.Rel j (c.next j) →\n      Even j →\n"
             "        comp ((alternatingConst A).iCycles j) φ = 0")
        h = ("∀ {C : Type u_1} [inst : Category C] {A : C} {c : ComplexShape ℕ} {j : ℕ},\n"
             "  c.Rel j (c.next j) →\n    Even j → comp ((alternatingConst A).iCycles j) φ = 0")
        assert self.diff(b, h) == ["  ⋯", "        {j : ℕ},", "-   c.Rel (c.prev j) j →",
                                   "    c.Rel j (c.next j) →", "    Even j →",
                                   "    comp ((alternatingConst A).iCycles j) φ = 0"]

    def test_an_instance_dropped_does_not_renumber(self) -> None:
        b = "∀ {α : Type u} [inst : A α] [inst_1 : B α] [inst_2 : C α] (x : α), P x"
        h = "∀ {α : Type u} [inst : A α] [inst_1 : C α] (x : α), P x"
        assert [ln for ln in self.diff(b, h) if ln[0] in "-+"] == ["-       [B α]"]

    def test_an_instance_name_the_statement_uses_is_kept(self) -> None:
        assert "      [inst : Foo α]," in renderDelta.statement_lines(
            "∀ {α : Type u} [inst : Foo α], @bar α inst = 0")

    def test_a_binder_notation_ends_the_hypotheses(self) -> None:
        """`∃ x, p x → q` is the conclusion, not a hypothesis `∃ x, p x`."""
        assert renderDelta.statement_lines("∀ (n : ℕ), ∃ m, n < m → m ≠ 0") == [
            "∀ (n : ℕ),", "  ∃ m, n < m → m ≠ 0"]

    def test_a_long_line_wraps_the_same_wherever_it_is(self) -> None:
        concl = "Foo.bar (" + " ".join(f"x{i}" for i in range(40)) + ") = Foo.baz (y z)"
        b, h = f"∀ (y z : ℕ),\n  P →\n    Q →\n      {concl}", f"∀ (y z : ℕ),\n  Q →\n    {concl}"
        out = self.diff(b, h)
        assert [ln for ln in out if ln[0] in "-+"] == ["-   P →"]
        assert all(len(ln) <= renderDelta.STATEMENT_WIDTH + 2 for ln in out)

    def test_wrap_breaks_outside_brackets_first(self) -> None:
        text = "a (" + "b " * 60 + "c) = d"
        lines = renderDelta.wrap(text, "  ")
        assert lines[0] == "  a" and lines[-1].endswith("c) = d")
        assert all(len(ln) <= renderDelta.STATEMENT_WIDTH for ln in lines)

    def test_layout_the_same_is_shown_as_printed(self) -> None:
        """Statements that differ only where the layout cannot show it are shown whole."""
        b, h = "∀ {α : Type u} [inst : Foo α], P", "∀ {α : Type u} [Foo α], P"
        assert self.diff(b, h) == ["- ∀ {α : Type u} [inst : Foo α], P",
                                   "+ ∀ {α : Type u} [Foo α], P"]


def attrs(rows: list[tuple[str, str, list[str], list[str]]]) -> tuple[list[dict], list[dict]]:
    """Base and head rows for (name, module, base attributes, head attributes)."""
    return ([rec(n, m=m, a=b) for n, m, b, _ in rows],
            [rec(n, m=m, a=h) for n, m, _, h in rows])


def section_of(out: str, title: str) -> str:
    return out[out.index(f"<summary>{title}"):].split("</details>")[0]


class TestNoteGroups:
    """An attribute class too long to list whole, one note covering most of it, is listed by
    note: #44011's 6 changes that were not "semireducible → `implicit_reducible`" fell past the
    cap of 40, behind 78 that were, and so did #45277's `HomotopyCategory` made reducible."""

    @pytest.fixture(autouse=True)
    def cap(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(renderDelta, "MAX_ITEMS_PER_CLASS", 4)

    def test_the_fewest_first_and_the_most_as_counts_per_module(self) -> None:
        base, head = attrs([(f"a{i}", "Mathlib.A", [], ["simp"]) for i in range(3)]
                           + [(f"b{i}", "Mathlib.B", [], ["simp"]) for i in range(2)]
                           + [("e1", "Mathlib.Test", [], ["ext"]),
                              ("e2", "Mathlib.Test", [], ["ext"]),
                              ("z", "Mathlib.Test", ["simp"], [])])
        s = section_of(md(base, head), "attributes changed (8)")
        assert s.index("* −simp (1)\n  * `z`\n") < s.index("* +ext (2)\n  * `e1`\n  * `e2`\n")
        # 3 names shown, so the cap leaves room for one module: the one holding most.
        assert s.endswith("* +simp (5 in 2 modules)\n  * `Mathlib.A`: 3\n"
                          "  * _…and 2 more in 1 other module_\n\n")
        assert "— +simp" not in s and "`a0`" not in s

    def test_a_flagged_note_leads(self) -> None:
        """A `simp` lemma that `dsimp` no longer uses is flagged; its note leads, however many
        it covers."""
        base, head = attrs([(f"a{i}", "Mathlib.A", [], ["simp"]) for i in range(5)]
                           + [("f1", "Mathlib.Test", ["defeq", "simp"], ["simp"]),
                              ("f2", "Mathlib.Test", ["defeq", "simp"], ["simp"]),
                              ("e", "Mathlib.Test", [], ["ext"])])
        s = section_of(md(base, head), "attributes changed (8)")
        assert s.index("* no longer used by `dsimp` (2)") < s.index("* +ext (1)")

    def test_not_when_no_note_covers_most(self) -> None:
        base, head = attrs([(f"{t}{i}", f"Mathlib.{t.upper()}", [], [t]) for t in ("simp", "ext")
                            for i in range(3)])
        s = section_of(md(base, head), "attributes changed (6)")
        assert "* `Mathlib.EXT` (3)\n  * `ext0` — +ext\n" in s

    def test_not_when_the_class_fits(self) -> None:
        base, head = attrs([("a", "Mathlib.A", [], ["simp"]), ("b", "Mathlib.A", [], ["simp"]),
                            ("z", "Mathlib.A", ["simp"], [])])
        assert "* `z` — −simp" in section_of(md(base, head), "attributes changed (3)")

    def test_not_when_the_note_covering_most_is_flagged(self) -> None:
        base, head = attrs([(f"f{i}", "Mathlib.A", ["defeq", "simp"], ["simp"]) for i in range(5)]
                           + [("e", "Mathlib.A", [], ["ext"])])
        s = section_of(md(base, head), "attributes changed (6)")
        assert "* `f0` — no longer used by `dsimp`" in s and "* _…and 2 more_" in s

    def test_generated_copies_and_dsimp_lemmas_are_counted(self) -> None:
        made = "reducibility:[implicit_reducible]"
        rows = [(f"D{i}", "Mathlib.A", [], [made]) for i in range(4)]
        rows += [("D0_x", "Mathlib.A", ["simp"], ["defeq", "simp"]),
                 ("D1_x", "Mathlib.A", ["simp"], ["defeq", "simp"]),
                 ("z", "Mathlib.A", ["simp"], [])]
        base, head = attrs(rows)
        base.append(rec("C0", m="Mathlib.A", g=True, x="D0"))
        head.append(rec("C0", m="Mathlib.A", a=[made], g=True, x="D0"))
        s = section_of(md(base, head), "attributes changed (5)")
        assert ("* reducibility semireducible → implicit_reducible (4 in 1 module; +1 generated "
                "copy; +2 lemmas now used by `dsimp`)\n  * `Mathlib.A`: 4\n") in s

    def test_names_link_and_a_module_outside_the_diff_says_so(self) -> None:
        base, head = attrs([(f"a{i}", "Mathlib.A", [], ["simp"]) for i in range(5)]
                           + [("z", "Mathlib.Test", ["simp"], [])])
        out = md(base, head, [mod("Mathlib.A", "1"), mod("Mathlib.Test", "1")],
                 [mod("Mathlib.A", "1"), mod("Mathlib.Test", "2")], links=PR)
        assert f"* −simp (1)\n  * [`z`]({DIFF}{anchor('Mathlib/Test.lean')})\n" in out
        assert (f"  * [`Mathlib.A`](https://github.com/o/r/blob/{HEAD}/Mathlib/A.lean): 5 "
                "_(a file this PR does not change)_") in out

    def test_with_modules_alone_linked_the_few_are_listed_under_theirs(
            self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(renderDelta, "LINKED_SECTION_LIMIT", 400)
        base, head = attrs([(f"a{i}", "Mathlib.A", [], ["simp"]) for i in range(5)]
                           + [("z", "Mathlib.Test", ["simp"], [])])
        out = md(base, head, links=PR)
        assert (f"* −simp (1)\n  * [`Mathlib.Test`]({DIFF}{anchor('Mathlib/Test.lean')}) (1)\n"
                "    * `z`\n") in out


class TestLinks:
    def test_none_without_links(self) -> None:
        assert "](" not in md([rec("a")], [rec("a", a=["simp"])])

    def test_a_surviving_name_links_to_its_head_line(self) -> None:
        out = md([rec("a", l=3)], [rec("a", a=["simp"], l=5)], [mod("Mathlib.Test", "1")],
                 [mod("Mathlib.Test", "2")], links=PR)
        assert f"* [`a`]({DIFF}{anchor('Mathlib/Test.lean')}R5)" in out

    def test_a_removed_name_links_to_its_base_line(self) -> None:
        out = md([rec("a", l=3), rec("b")], [rec("b")], [mod("Mathlib.Test", "1")],
                 [mod("Mathlib.Test", "2")], links=PR)
        assert f"[`a`]({DIFF}{anchor('Mathlib/Test.lean')}L3)" in out

    def test_without_a_line_the_link_is_to_the_file(self) -> None:
        out = md([rec("a")], [rec("a", a=["simp"])], links=PR)
        assert f"[`a`]({DIFF}{anchor('Mathlib/Test.lean')})" in out

    def test_a_file_outside_the_diff_links_at_the_commit(self) -> None:
        """An `attribute [simp] a` in another file changes `a` without touching its own."""
        out = md([rec("a", l=4)], [rec("a", a=["simp"], l=4)], [mod("Mathlib.Test", "1")],
                 [mod("Mathlib.Test", "1")], links=PR)
        assert (f"[`a`](https://github.com/o/r/blob/{HEAD}/Mathlib/Test.lean#L4) — +simp "
                "_(in a file this PR does not change)_") in out

    def test_a_dump_without_src_still_links_into_the_diff(self) -> None:
        out = md([rec("a", l=4)], [rec("a", a=["simp"], l=4)], [mod("Mathlib.Test", None)],
                 [mod("Mathlib.Test", "1")], links=PR)
        assert f"({DIFF}{anchor('Mathlib/Test.lean')}R4)" in out and "does not change" not in out

    def test_a_renamed_file_is_anchored_by_its_new_path(self) -> None:
        """GitHub files a renamed file under its new path: the old one has no anchor."""
        base = [rec(n, m="Mathlib.Old", l=i) for i, n in enumerate("abc", 1)]
        head = [rec(n, m="Mathlib.New", l=i) for i, n in enumerate("ab", 1)]
        out = md(base, head, [mod("Mathlib.Old")], [mod("Mathlib.New")], links=PR)
        new = anchor("Mathlib/New.lean")
        assert f"[`c`]({DIFF}{new}L3)" in out
        assert f"[`Mathlib.Old`]({DIFF}{new}) → [`Mathlib.New`]({DIFF}{new})" in out
        assert anchor("Mathlib/Old.lean") not in out

    def test_a_file_whose_declarations_scattered_is_not_a_rename(self) -> None:
        base = [rec(n, m="Mathlib.Old") for n in "abcd"]
        head = [rec("a", m="Mathlib.P"), rec("b", m="Mathlib.P"), rec("c", m="Mathlib.Q")]
        out = md(base, head, [mod("Mathlib.Old")], [mod("Mathlib.P"), mod("Mathlib.Q")],
                 links=PR)
        assert f"[`d`]({DIFF}{anchor('Mathlib/Old.lean')})" in out

    def test_a_deleted_module_links_to_its_file(self) -> None:
        out = md([], [], [mod("Mathlib.Gone")], [], links=PR)
        assert f"* [`Mathlib.Gone`]({DIFF}{anchor('Mathlib/Gone.lean')}) — " in out

    def test_the_warning_box_links_too(self) -> None:
        out = md([rec("a", l=8), rec("b")], [rec("b")], links=PR)
        assert f"> * [`a`]({DIFF}{anchor('Mathlib/Test.lean')}L8) — removed" in out

    def test_a_long_section_links_only_its_modules(self,
                                                   monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(renderDelta, "LINKED_SECTION_LIMIT", 400)
        out = md([rec("a", l=1)], [rec("a", a=["simp"], l=1)], links=PR)
        assert f"* [`Mathlib.Test`]({DIFF}{anchor('Mathlib/Test.lean')}) (1)" in out
        assert "  * `a`" in out and "R1)" not in out

    def test_a_long_section_still_links_the_warning_box(
            self, monkeypatch: pytest.MonkeyPatch) -> None:
        """The names a reviewer must open keep their lines (#45735 at `9b01678`)."""
        monkeypatch.setattr(renderDelta, "LINKED_SECTION_LIMIT", 400)
        out = md([rec("a", l=8), rec("b", l=1)], [rec("b", a=["simp"], l=1)], links=PR)
        assert f"> * [`a`]({DIFF}{anchor('Mathlib/Test.lean')}L8) — removed" in out
        assert "  * `b`" in out and "R1)" not in out

    def test_a_commit_page_for_a_fixture(self) -> None:
        out = md([rec("a")], [rec("a", a=["simp"], l=2)], links=Links.for_commit("o/r", HEAD))
        assert f"(https://github.com/o/r/commit/{HEAD}{anchor('Mathlib/Test.lean')}R2)" in out

    def test_a_hostile_module_name_stays_in_its_url(self) -> None:
        m = "Mathlib.«x) y»"
        out = md([rec("a", l=1, m=m)], [rec("a", l=1, a=["simp"], m=m)], [mod(m)], [mod(m)],
                 links=PR)
        url = re.search(r"\]\((https://github.com/o/r/blob/[^)\s]*)\)", out)
        assert url and url.group(1).endswith("#L1") and " " not in url.group(1)


class TestEscaping:
    def test_html_in_a_deprecation_message_is_inert(self) -> None:
        head = [rec("a", dep=dep(text="</details><script>x</script>"))]
        out = md([rec("a")], head)
        assert "<script>" not in out and "&lt;script&gt;" in out

    def test_comment_closer_is_escaped(self) -> None:
        out = md([rec("a")], [rec("a", dep=dep(text="x --> y"))])
        assert "-->" not in out

    def test_code_span_survives_backticks(self) -> None:
        assert code("a`b") == "`` a`b ``"
        assert code("plain") == "`plain`"

    def test_fence_outgrows_content(self) -> None:
        assert fenced(["```"])[0] == "````"

    def test_names_are_matched_whole(self) -> None:
        out = with_refs("alias of nnNorm_map; Foo.nnNorm_map states it", ["Foo.nnNorm_map",
                                                                             "nnNorm_map"])
        assert out == "alias of `nnNorm_map`; `Foo.nnNorm_map` states it"

    def test_esc_is_one_bounded_line(self) -> None:
        assert esc("a\nb", limit=10) == "a b"
        assert len(esc("x" * 500, limit=20)) == 20
