"""Tests for the Markdown renderer: layout, and that Lean-sourced text cannot break out.

Names, statements and deprecation messages all come from mathlib source, and the comment
they land in is later re-parsed by the bot that patches it, so the escaping is load-bearing.
"""

from __future__ import annotations

from compareApi import compare, headline
from renderDelta import code, esc, fenced, render_markdown, with_refs
from test_shapes import dep, rec


def md(base, head) -> str:
    d = compare({r["n"]: r for r in base}, {r["n"]: r for r in head}, {}, {})
    return render_markdown(d, headline(d), "0123456789abcdef")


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
