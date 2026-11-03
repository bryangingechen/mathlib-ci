"""Tests for `recordCaseStudy.py`: its index of case studies and the write-up it starts,
without a run behind them."""

from __future__ import annotations

import recordCaseStudy


class TestRecording:
    META = {"label": "45536", "pr": 45536, "sha": "b" * 40, "base": "c" * 40, "date": "2026-11-02",
            "base_date": "2026-10-31", "toolchain": "v4.36.0-rc2", "title": "chore:\trename\nx",
            "url": "https://example.invalid/45536", "author": "someone", "state": "OPEN",
            "picked": "given", "seconds": 300, "semhash": True}

    def test_index_rows_are_replaced_and_kept_in_pr_order(self, tmp_path) -> None:
        index = tmp_path / "index.tsv"
        recordCaseStudy.update_index(index, self.META)
        recordCaseStudy.update_index(index, self.META | {"label": "9", "pr": 9})
        recordCaseStudy.update_index(index, self.META | {"title": "renamed"})
        lines = index.read_text().splitlines()
        assert lines[0].split("\t") == recordCaseStudy.COLUMNS
        assert [ln.split("\t")[0] for ln in lines[1:]] == ["9", "45536"]
        assert lines[2].split("\t")[-1] == "renamed"
        assert lines[1].split("\t")[-1] == "chore: rename x"  # no tab or newline survives

    def test_skeleton_lists_what_needs_attention(self) -> None:
        delta = {"shape": "removals", "headline": "1 removal without deprecation.",
                 "classes": {"removed": [{"name": "foo", "warn": "removed without a deprecation"}],
                             "added": [{"name": "bar"}]}}
        text = recordCaseStudy.skeleton(self.META, delta)
        assert "## Needs attention (1)" in text
        assert "* `foo`: removed without a deprecation" in text
        assert "chosen by hand" in text and f"caseStudy.sh 45536 WORKTREE OUTDIR {'b' * 12}" in text
