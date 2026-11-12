"""Tests for `rebuildDumps.py`: a re-dump replaces a recording's dumps only when it moved
exactly the fields named, and classifies as the recording does."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest
from conftest import DATA_DIR

import rebuildDumps

FIXTURE, CASE = "44239", "45083"  # the smallest of each


@pytest.fixture
def data(tmp_path: Path) -> Path:
    """A copy of one fixture and one case study, with their index rows."""
    out = tmp_path / "data"
    for kind, label in (("fixtures", FIXTURE), ("case-studies", CASE)):
        src, dst = DATA_DIR / kind, out / kind
        dst.mkdir(parents=True)
        rows = (src / "index.tsv").read_text().splitlines()
        (dst / "index.tsv").write_text(
            "\n".join([rows[0]] + [r for r in rows[1:] if r.split("\t")[0] == label]) + "\n")
        where = src if kind == "fixtures" else src / label
        to = dst if kind == "fixtures" else dst / label
        to.mkdir(exist_ok=True)
        for f in where.glob(f"{label}.*.jsonl"):
            shutil.copy(f, to)
    return out


def prefix(data: Path, label: str) -> Path:
    return data / "fixtures" / label if label == FIXTURE else data / "case-studies" / label / label


def redump(data: Path, newdir: Path, label: str, edit=None) -> None:
    """Write a re-dump of `label` into `newdir`: its recorded dumps, each row passed through
    `edit` if given."""
    newdir.mkdir(exist_ok=True)
    for s in ("base", "head"):
        lines = Path(f"{prefix(data, label)}.{s}.jsonl").read_text().splitlines()
        if edit:
            lines = [json.dumps(edit(json.loads(ln)), ensure_ascii=False) for ln in lines]
        (newdir / f"{label}.{s}.jsonl").write_text("\n".join(lines) + "\n")


def drop_d(r: dict) -> dict:
    if r.get("d"):
        r["d"] = None
    return r


@pytest.mark.parametrize("label", [FIXTURE, CASE])
def test_an_unchanged_re_dump_rebuilds_to_the_recording(data: Path, tmp_path: Path,
                                                        label: str) -> None:
    new = tmp_path / "new"
    redump(data, new, label)
    before = {s: Path(f"{prefix(data, label)}.{s}.jsonl").read_text() for s in ("base", "head")}
    assert rebuildDumps.main([str(new), "--write", label], data=data) == 0
    assert before == {s: Path(f"{prefix(data, label)}.{s}.jsonl").read_text()
                      for s in ("base", "head")}


def test_every_recording_with_a_re_dump_by_default(data: Path, tmp_path: Path,
                                                   capsys: pytest.CaptureFixture[str]) -> None:
    new = tmp_path / "new"
    redump(data, new, CASE)
    assert rebuildDumps.main([str(new)], data=data) == 0
    assert capsys.readouterr().out.startswith(f"{CASE}: ")


def test_a_field_moved_is_refused_unless_named(data: Path, tmp_path: Path,
                                               capsys: pytest.CaptureFixture[str]) -> None:
    new = tmp_path / "new"
    redump(data, new, FIXTURE, drop_d)
    old = Path(f"{prefix(data, FIXTURE)}.base.jsonl").read_text()
    assert rebuildDumps.main([str(new), "--write", FIXTURE], data=data) == 1
    assert "d differs" in capsys.readouterr().out
    assert Path(f"{prefix(data, FIXTURE)}.base.jsonl").read_text() == old


def test_a_named_field_is_copied(data: Path, tmp_path: Path,
                                 capsys: pytest.CaptureFixture[str]) -> None:
    new = tmp_path / "new"
    redump(data, new, FIXTURE, drop_d)
    assert rebuildDumps.main([str(new), "--copy", "d", "--write", FIXTURE], data=data) == 0
    assert "moved {'d': " in capsys.readouterr().out
    rows = [json.loads(ln) for ln in
            Path(f"{prefix(data, FIXTURE)}.base.jsonl").read_text().splitlines()]
    assert not any(r.get("d") for r in rows)


def test_a_row_missing_from_the_re_dump_is_refused(data: Path, tmp_path: Path,
                                                   capsys: pytest.CaptureFixture[str]) -> None:
    new = tmp_path / "new"
    redump(data, new, FIXTURE)
    side, gone = next((s, json.loads(ln)["n"]) for s in ("base", "head")
                      for ln in (new / f"{FIXTURE}.{s}.jsonl").read_text().splitlines()
                      if "n" in json.loads(ln))
    path = new / f"{FIXTURE}.{side}.jsonl"
    path.write_text("".join(ln + "\n" for ln in path.read_text().splitlines()
                            if json.loads(ln).get("n") != gone))
    assert rebuildDumps.main([str(new), FIXTURE], data=data) == 1
    assert f"{side} {gone}: not in the re-dump" in capsys.readouterr().out
