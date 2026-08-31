"""Tests for the T1-T4 statement-comparison ladder in `compareApi`.

The ladder exists because two differences show up constantly in real `to_dual` work and
neither is an API change worth failing on: instance paths that differ but mean the same
thing (T2), and generated duals that bind the same variables in swapped roles (T3).
"""

from __future__ import annotations

from compareApi import binder_permutation, canon_binders, classify_statement, swap_vars

# The README's worked example: `to_dual` reverses the interval, so the generated lemma
# binds `a` and `b` in opposite roles.
BDD_BELOW = "∀ {α} [Preorder α] {a b : α}, BddBelow (Set.Icc a b)"
BDD_ABOVE = "∀ {α} [Preorder α] {b a : α}, BddBelow (Set.Icc b a)"


class TestSwapVars:
    def test_swaps_the_named_pair(self) -> None:
        """Both directions happen at once — it is a transposition, not a rename."""
        assert swap_vars("f a b", "a", "b") == "f b a"

    def test_leaves_other_single_letters_alone(self) -> None:
        assert swap_vars("f a b c", "a", "b") == "f b a c"

    def test_ignores_multi_letter_identifiers(self) -> None:
        """`IDENT` is anchored to single letters, so `abs` is not three variables."""
        assert swap_vars("abs a", "a", "b") == "abs b"


class TestCanonBinders:
    def test_sorts_names_within_a_group(self) -> None:
        """Permuting the telescope is invisible once each binder group is sorted."""
        assert canon_binders("{b a : α}") == "{a b : α}"

    def test_handles_each_binder_kind(self) -> None:
        assert canon_binders("(d c : p)") == "(c d : p)"
        assert canon_binders("[b a : α]") == "[a b : α]"

    def test_leaves_a_sorted_group_unchanged(self) -> None:
        assert canon_binders("{a b : α}") == "{a b : α}"


class TestBinderPermutation:
    def test_detects_the_swapped_pair(self) -> None:
        """The two statements agree after swapping `a`/`b` and re-sorting the group."""
        assert binder_permutation(BDD_BELOW, BDD_ABOVE) == ("a", "b")

    def test_identical_statements_need_no_swap(self) -> None:
        """Equal strings are T1/T2 territory; this helper only answers about swaps."""
        assert binder_permutation(BDD_BELOW, BDD_BELOW) is None

    def test_rejects_a_genuine_change(self) -> None:
        """A different relation is not reachable by permuting binders."""
        changed = "∀ {α} [Preorder α] {a b : α}, BddAbove (Set.Icc a b)"
        assert binder_permutation(BDD_BELOW, changed) is None


class TestClassifyStatement:
    def test_t2_when_pretty_prints_agree(self) -> None:
        """Differing hashes but identical pretty-prints is an instance-path difference."""
        tier, detail = classify_statement({"s": BDD_BELOW}, {"s": BDD_BELOW})
        assert tier == "T2"
        assert "instance-path" in detail

    def test_t3_when_binders_are_permuted(self) -> None:
        tier, detail = classify_statement({"s": BDD_BELOW}, {"s": BDD_ABOVE})
        assert tier == "T3"
        assert "a/b" in detail

    def test_t4_when_the_statement_really_changed(self) -> None:
        changed = "∀ {α} [Preorder α] {a b : α}, BddAbove (Set.Icc a b)"
        tier, _ = classify_statement({"s": BDD_BELOW}, {"s": changed})
        assert tier == "T4"

    def test_t4_when_pretty_printed_types_are_missing(self) -> None:
        """Without `--pp` there is nothing to screen with, so it cannot pass silently."""
        tier, detail = classify_statement({"s": None}, {"s": None})
        assert tier == "T4"
        assert "--pp" in detail
