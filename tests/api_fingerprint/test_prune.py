"""Tests for `pruneDumps.py`: a pruned pair of dumps must classify exactly as the full pair."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from conftest import DATA_DIR

import pruneDumps

FIXTURES = DATA_DIR / "fixtures"
CASES = DATA_DIR / "case-studies"


def index(path: Path) -> dict[str, dict[str, str]]:
    lines = path.read_text().splitlines()
    cols = lines[0].split("\t")
    return {r["label"]: r for r in (dict(zip(cols, ln.split("\t"))) for ln in lines[1:] if ln)}


FIXTURE_DATES = {k: r["date"] for k, r in index(FIXTURES / "index.tsv").items()
                 if (FIXTURES / f"{k}.base.jsonl").exists()}
CASE_LABELS = sorted(index(CASES / "index.tsv")) if (CASES / "index.tsv").exists() else []


@pytest.mark.parametrize("label", sorted(FIXTURE_DATES))
def test_every_fixture_classifies_the_same_pruned(label: str, tmp_path: Path) -> None:
    """The fixtures are full dumps of the touched modules: 14 differently shaped PRs."""
    dest = tmp_path / label
    assert pruneDumps.main([str(FIXTURES / label), str(dest), "--date", FIXTURE_DATES[label]]) == 0
    assert pruneDumps.paths(dest).keys() == pruneDumps.paths(FIXTURES / label).keys()


@pytest.mark.parametrize("label", CASE_LABELS)
def test_case_study_dumps_are_already_pruned(label: str) -> None:
    """What `recordCaseStudy.py` commits is a fixed point: pruning it again drops nothing."""
    prefix = CASES / label / label
    pruned = pruneDumps.prune(prefix)
    for suffix, path in pruneDumps.paths(prefix).items():
        assert "".join(pruned[suffix]) == path.read_text(), suffix


def rec(name: str, **over: object) -> dict:
    """One fingerprint row. Defaults describe an unremarkable hand-written theorem."""
    row: dict = {
        "n": name, "k": "thm", "t": 1000, "v": None, "d": None, "a": [],
        "p": False, "x": None, "g": False, "m": "Mathlib.Test", "s": f"statement of {name}",
    }
    row.update(over)
    return row


def write_pair(prefix: Path, base: list[dict], head: list[dict]) -> None:
    for side, rows in (("base", base), ("head", head)):
        Path(f"{prefix}.{side}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))


def deprecation_of_an_unchanged_name(prefix: Path) -> None:
    """`foo` is deprecated in favour of `bar`, which is the same on both sides, as is
    `other`. Without `bar`, `foo`'s note would lose "(existing name)"."""
    bar, other = rec("bar", t=2), rec("other", t=3)
    dep = {"to": "bar", "since": "2026-11-01", "text": None}
    write_pair(prefix, [rec("foo"), bar, other], [rec("foo", dep=dep), bar, other])


def test_keeps_an_unchanged_deprecation_target(tmp_path: Path) -> None:
    deprecation_of_an_unchanged_name(tmp_path / "x")
    pruned = pruneDumps.prune(tmp_path / "x")
    assert [json.loads(ln)["n"] for ln in pruned["head"]] == ["foo", "bar"]
    assert pruneDumps.main([str(tmp_path / "x"), str(tmp_path / "out")]) == 0


def test_refuses_a_pruning_that_changes_the_classification(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep only the rows that differ, dropping `bar`: the check must catch it."""
    deprecation_of_an_unchanged_name(tmp_path / "x")
    monkeypatch.setattr(pruneDumps, "keep_set", lambda files: {"foo"})
    assert pruneDumps.main([str(tmp_path / "x"), str(tmp_path / "out")]) == 1
    assert not list(tmp_path.glob("out*"))


def test_a_moved_line_alone_does_not_keep_a_row(tmp_path: Path) -> None:
    """An edit above a declaration moves its line (`l`): most rows of an edited file. That is
    where it is, not what it is, so it must not keep the row."""
    write_pair(tmp_path / "x", [rec("foo", l=3), rec("shifted", l=10)],
               [rec("foo", l=3, a=["simp"]), rec("shifted", l=12)])
    pruned = pruneDumps.prune(tmp_path / "x")
    assert [json.loads(ln)["n"] for ln in pruned["head"]] == ["foo"]
    assert pruneDumps.main([str(tmp_path / "x"), str(tmp_path / "out")]) == 0


def test_a_pair_that_differs_nowhere_keeps_one_semhash_row(tmp_path: Path) -> None:
    """With `semhash`, a pair whose rows all match must still read as compared with proofs.
    Pruned to its module rows alone, it read "(theorem proofs are not compared)" (#47077)."""
    rows = [rec("foo", l=3), rec("bar", t=2, l=8)]
    write_pair(tmp_path / "x", rows, [dict(r, l=r["l"] - 1) for r in rows])
    for side in ("base", "head"):
        Path(f"{tmp_path / 'x'}.{side}.sem.jsonl").write_text(
            "".join(json.dumps({"n": r["n"], "h": f"h{r['n']}", "pf": f"p{r['n']}"}) + "\n"
                    for r in rows))
    pruned = pruneDumps.prune(tmp_path / "x")
    assert [json.loads(ln)["n"] for ln in pruned["head"]] == ["bar"]
    assert [json.loads(ln)["n"] for ln in pruned["head.sem"]] == ["bar"]
    assert pruneDumps.main([str(tmp_path / "x"), str(tmp_path / "out")]) == 0
