"""End-to-end tests for `compareApi.main`: the verdict and what blocks it.

Two of these run against the fingerprints recorded in `experiments/api-fingerprint/data`,
so they pin the two difference classes the prototype was built to recognise. The rest are
synthetic, one per blocking condition.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from conftest import DATA_DIR

from compareApi import main


def rec(name: str, **over: object) -> dict:
    """One fingerprint row. Defaults describe an unremarkable hand-written theorem."""
    row: dict = {
        "n": name, "k": "thm", "t": 1000, "v": None, "d": None, "a": [],
        "p": False, "x": None, "g": False, "m": "Mathlib.Test", "s": f"statement of {name}",
    }
    row.update(over)
    return row


def dump(path: Path, rows: list[dict]) -> str:
    path.write_text("".join(json.dumps(r) + "\n" for r in rows))
    return str(path)


def run(tmp_path: Path, base: list[dict], head: list[dict]) -> tuple[int, str]:
    a = dump(tmp_path / "base.jsonl", base)
    b = dump(tmp_path / "head.jsonl", head)
    return main([a, b]), ""


class TestRecordedCommits:
    """The two commits measured in the feasibility session, as regression fixtures."""

    def test_42362_is_a_pure_deduplication(self, capsys: pytest.CaptureFixture) -> None:
        """14 statements differ by a binder permutation (T3); 10 became generated."""
        rc = main([str(DATA_DIR / "42362-base.jsonl"), str(DATA_DIR / "42362-head.jsonl")])
        out = capsys.readouterr().out
        assert rc == 0
        assert "VERDICT: pure de-duplication" in out
        assert "T3 statement differs by a binder permutation: 14" in out
        assert "hand-written -> attribute-generated: 10" in out

    def test_40040_passes_on_an_instance_path_difference(
        self, capsys: pytest.CaptureFixture
    ) -> None:
        """The one changed statement pretty-prints identically — T2, not a failure."""
        rc = main([str(DATA_DIR / "40040-base.jsonl"), str(DATA_DIR / "40040-head.jsonl")])
        out = capsys.readouterr().out
        assert rc == 0
        assert "VERDICT: pure de-duplication" in out
        assert "T2 statement differs, pretty-prints the same: 1" in out
        assert "hand-written -> attribute-generated: 3" in out


class TestVerdict:
    def test_a_flip_to_generated_with_no_other_change_passes(self, tmp_path: Path) -> None:
        """The shape the check exists to recognise."""
        assert run(tmp_path, [rec("foo")], [rec("foo", g=True)])[0] == 0

    def test_an_unchanged_api_is_not_a_deduplication(self, tmp_path: Path) -> None:
        """Nothing became generated, so there is nothing for this check to approve."""
        assert run(tmp_path, [rec("foo")], [rec("foo")])[0] == 1

    def test_a_t3_permutation_still_passes(self, tmp_path: Path) -> None:
        """Binders swapping roles is reported, but does not block."""
        base = [rec("foo", s="∀ {a b : α}, P a b"), rec("bar")]
        head = [rec("foo", t=1001, s="∀ {b a : α}, P b a"), rec("bar", g=True)]
        assert run(tmp_path, base, head)[0] == 0


class TestBlocking:
    """Each of these is a reason the delta is not a pure de-duplication."""

    def test_removed_declaration(self, tmp_path: Path) -> None:
        assert run(tmp_path, [rec("foo"), rec("bar")], [rec("foo", g=True)])[0] == 1

    def test_added_declaration(self, tmp_path: Path) -> None:
        base = [rec("foo")]
        head = [rec("foo", g=True), rec("bar", t=2000)]
        assert run(tmp_path, base, head)[0] == 1

    def test_changed_statement(self, tmp_path: Path) -> None:
        """A T4 difference: the pretty-prints do not agree and no swap explains them."""
        base = [rec("foo", s="P a")]
        head = [rec("foo", t=1001, g=True, s="Q a")]
        assert run(tmp_path, base, head)[0] == 1

    def test_changed_value_of_a_non_theorem(self, tmp_path: Path) -> None:
        """A theorem's proof is free; a definition's body is not."""
        base = [rec("foo", k="def", v=5)]
        head = [rec("foo", k="def", v=6, g=True)]
        assert run(tmp_path, base, head)[0] == 1

    def test_changed_attributes(self, tmp_path: Path) -> None:
        base = [rec("foo", a=["simp"])]
        head = [rec("foo", a=[], g=True)]
        assert run(tmp_path, base, head)[0] == 1

    def test_lost_docstring(self, tmp_path: Path) -> None:
        """Finding 3: de-duplication silently drops the deleted copy's documentation."""
        base = [rec("foo", d=42)]
        head = [rec("foo", d=None, g=True)]
        assert run(tmp_path, base, head)[0] == 1

    def test_generated_reverting_to_hand_written(self, tmp_path: Path) -> None:
        """The inverse of the shape being approved, so it must not pass."""
        base = [rec("foo", g=True), rec("bar")]
        head = [rec("foo", g=False), rec("bar", g=True)]
        assert run(tmp_path, base, head)[0] == 1


class TestRenameDetection:
    def test_a_removal_matching_an_addition_by_type_hash_is_a_rename(
        self, tmp_path: Path, capsys: pytest.CaptureFixture
    ) -> None:
        """Matching by type hash is what separates 'renamed' from 'deleted'."""
        main([
            dump(tmp_path / "base.jsonl", [rec("old", t=7)]),
            dump(tmp_path / "head.jsonl", [rec("new", t=7)]),
        ])
        out = capsys.readouterr().out
        assert "renamed without a deprecated alias: 1" in out
        assert "old  [now new]" in out
        assert "removed without deprecation" not in out
