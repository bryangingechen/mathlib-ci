"""The engine: features checked when loaded, steps run in phase and slot order, and steps
skipped without their fields."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from conftest import DATA, decl

from apidiff.core.engine import FeatureError, analyse, check_features
from apidiff.core.feature import Feature
from apidiff.core.fields import is_str
from apidiff.core.policy import load_profile
from apidiff.core.reader import Dump, read_dump
from apidiff.features import load

FIELDS = {"n": 1, "mod": 1, "k": 1, "m": 1}


def dump(*rows, fields=FIELDS, mods=()):
    return Dump(dict(fields), {r["n"]: dict(r) for r in rows}, {m: {"mod": m} for m in mods})


def test_the_test_dump_against_itself_is_no_change():
    d = analyse(read_dump(DATA / "order-bounds-basic"), read_dump(DATA / "order-bounds-basic"),
                load(["names"]))
    assert d.items == [] and d.shape == []
    assert d.fields == {"k", "m", "rs"}
    assert d.counts == {"base": 412, "head": 412, "removed": 0, "added": 0}


def test_the_lean_and_python_sides_agree_on_the_fields():
    """Each process's header, in the recorded test dump, lists the fields the Python features
    read from that process's file."""
    want: dict[str, set] = {}
    for f in load(load_profile("mathlib").features):
        for fl in f.fields:
            want.setdefault(fl.process, set()).add(fl.key)
    for path, process in ((DATA / "order-bounds-basic" / "api.jsonl", "core"),
                          (DATA / "order-bounds-basic" / "api.mathlib.jsonl", "mathlib")):
        header = json.loads(Path(path).read_text().splitlines()[0])
        assert set(header["fields"]) - {"n", "mod"} == want.get(process, set()), process


def test_a_fact_read_before_it_is_written_is_refused():
    f = Feature("f")

    @f.comparer("k", reads=("f.late",))
    def early(link, out):
        pass

    @f.rollup(writes=("f.late",))
    def late(run):
        pass

    with pytest.raises(FeatureError, match="reads"):
        check_features([f])


def test_two_features_declaring_one_field_are_refused():
    a, b = Feature("a"), Feature("b")
    a.field("k", 1, None, is_str)
    b.field("k", 1, None, is_str)
    with pytest.raises(FeatureError, match="both declare k"):
        check_features([a, b])


def test_a_feature_needs_what_it_depends_on_loaded_first():
    with pytest.raises(FeatureError, match="needs names"):
        check_features([Feature("late", depends=("names",)), *load(["names"])])


def test_steps_run_in_phase_then_slot_order_and_skip_without_their_fields():
    seen = []
    f = Feature("f")
    f.field("k", 1, None, is_str)
    f.field("q", 1, None, is_str)

    @f.rollup()
    def rollup(run):
        seen.append("rollup")

    @f.claimer("leftovers")
    def left(run):
        seen.append("leftovers")

    @f.claimer("aux")
    def aux(run):
        seen.append("aux")

    @f.comparer("k")
    def cmp(link, out):
        seen.append(f"compare {link.base}")

    @f.comparer("q")
    def never(link, out):
        seen.append("q is not compared")

    analyse(dump(decl("a"), decl("b", k="def")), dump(decl("a"), decl("b")), [f])
    # Compare runs only on the link whose rows differ.
    assert seen == ["aux", "leftovers", "compare b", "rollup"]


def test_items_name_their_step_and_are_ordered_by_class_rank():
    d = analyse(dump(decl("x"), decl("y", m="A")), dump(decl("y", m="B"), decl("z")),
                load(["names"]))
    assert [(it.cls, it.name, it.by) for it in d.items] == [
        ("removed", "x", "names.leftovers"),
        ("added", "z", "names.leftovers"),
        ("moved", "y", "names.moved"),
    ]
    assert d.shape == ["removals", "additions", "moves"]
    assert d.classes["removed"].title == "removed or renamed"
