"""Tests for the T1-T4 statement-comparison ladder in `compareApi`.

The ladder exists because two differences show up constantly in real `to_dual` work and
neither is an API change worth failing on: instance paths that differ but mean the same
thing (T2), and generated duals that bind the same variables in swapped roles (T3).
"""

from __future__ import annotations

from compareApi import (binder_permutation, binder_reorder, canon_binders, classify_statement,
                        describe_reorder, swap_vars, telescope, universes)

# DESIGN.md's T3 example: `to_dual` reverses the interval, so the generated lemma
# binds `a` and `b` in opposite roles.
BDD_BELOW = "∀ {α} [Preorder α] {a b : α}, BddBelow (Set.Icc a b)"
BDD_ABOVE = "∀ {α} [Preorder α] {b a : α}, BddBelow (Set.Icc b a)"

# DESIGN.md's T3r example, #45083: removing a shadowing `variable` block put `{x : α}` before
# the instance arguments, and renamed the universe.
QUANTALE_BASE = ("∀ {α : Type u_3} [inst : Semigroup α] [inst_1 : CompleteLattice α] "
                 "[IsQuantale α] {x : α}, ⊥ * x = ⊥")
QUANTALE_HEAD = ("∀ {α : Type u_1} {x : α} [inst : Semigroup α] [inst_1 : CompleteLattice α] "
                 "[IsQuantale α], ⊥ * x = ⊥")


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


class TestTelescope:
    def test_one_binder_per_name_and_no_instance_names(self) -> None:
        """`inst_1` numbers instance binders by position, so it is not part of the binder."""
        assert telescope("∀ {α : Type u_1} [inst : Mul α] {x y : α}, x * y = y * x") == (
            ["{α : Type u_1}", "[Mul α]", "{x : α}", "{y : α}"], "x * y = y * x")

    def test_a_definition_prints_its_binders_as_arrows(self) -> None:
        """Unnamed arguments printed without brackets stay in the body."""
        assert telescope("{α : Type u_1} → [Mul α] → (n : ℕ) → α → α") == (
            ["{α : Type u_1}", "[Mul α]", "(n : ℕ)"], "α → α")

    def test_line_breaks_read_as_spaces(self) -> None:
        """The pretty-printer wraps long statements; two thirds of the recorded ones."""
        wrapped = "∀ {α : Type u_1} [inst : MeasurableSpace α]\n  {f : α → α}, Measurable f"
        assert telescope(wrapped) == (
            ["{α : Type u_1}", "[MeasurableSpace α]", "{f : α → α}"], "Measurable f")

    def test_brackets_inside_a_binder(self) -> None:
        assert telescope("∀ {s : Set α} (h : s ⊆ {x | p x}), P s")[0] == [
            "{s : Set α}", "(h : s ⊆ {x | p x})"]

    def test_nothing_to_read(self) -> None:
        assert telescope("Monad PMF") is None
        assert telescope("∀ x ∈ s, p x") is None


class TestUniverses:
    def test_wherever_a_level_is_printed(self) -> None:
        s = "{C : Type u₁} → [Category.{v₁, u₁} C] → Sort (max 1 w)"
        assert universes(s) == ["u₁", "v₁", "w"]


class TestBinderReorder:
    def test_45083(self) -> None:
        moved = binder_reorder(QUANTALE_BASE, QUANTALE_HEAD)
        assert moved and describe_reorder(*moved) == (
            "`{x : α}` now before `[Semigroup α]`; explicit arguments keep their order")

    def test_universes_are_matched_by_role_not_by_name(self) -> None:
        a = "∀ {α : Type u} {β : Type v} (f : α → β), P f"
        b = "∀ {β : Type u_1} {α : Type u_2} (f : α → β), P f"
        assert binder_reorder(a, b)

    def test_a_universe_generalised_is_not_a_reorder(self) -> None:
        a = "∀ {α : Type u} {β : Type u} (f : α → β), P f"
        b = "∀ {β : Type u_1} {α : Type u_2} (f : α → β), P f"
        assert binder_reorder(a, b) is None

    def test_explicit_arguments_in_another_order(self) -> None:
        """Positional uses change too, so the note says so."""
        moved = binder_reorder("∀ (a : ℕ) (b : ℤ), P a b", "∀ (b : ℤ) (a : ℕ), P a b")
        assert moved and describe_reorder(*moved).endswith(
            "; explicit arguments are in another order")

    def test_a_changed_body_is_not_a_reorder(self) -> None:
        """Variables that swap roles are T3's."""
        assert binder_reorder(BDD_BELOW, BDD_ABOVE) is None

    def test_the_same_order_is_not_a_reorder(self) -> None:
        assert binder_reorder(QUANTALE_BASE, QUANTALE_BASE) is None

    def test_a_body_naming_an_instance_binder_is_left_alone(self) -> None:
        """Its name would follow its position, so the bodies could not be compared."""
        a = "∀ [inst : Mul α] {x : α}, @HMul.hMul α α α (@instHMul α inst) x x = x"
        b = "∀ {x : α} [inst : Mul α], @HMul.hMul α α α (@instHMul α inst) x x = x"
        assert binder_reorder(a, b) is None


class TestClassifyStatement:
    def test_t3r_when_only_the_order_changed(self) -> None:
        tier, detail = classify_statement({"s": QUANTALE_BASE}, {"s": QUANTALE_HEAD})
        assert tier == "T3r"
        assert detail.startswith("`{x : α}` now before")

    def test_a_reorder_is_not_read_as_a_swap(self) -> None:
        """Swapping two variables the body never mentions passes the swap test too, but they
        keep their roles: named arguments mean what they did."""
        tier, _ = classify_statement({"s": "∀ {a b : α}, True"}, {"s": "∀ {b a : α}, True"})
        assert tier == "T3r"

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
