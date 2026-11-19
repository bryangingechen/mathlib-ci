"""The names feature, ported from #101's comparator (`enginePortCheck.py` in the prototype
checks it against that on every recording)."""

from __future__ import annotations

from conftest import decl

from apidiff.core.engine import analyse
from apidiff.core.reader import Dump
from apidiff.features import load
from apidiff.render.phrasebook import note

FIELDS = {"n": 1, "mod": 1, "k": 1, "m": 1, "rs": 1, "l": 1, "src": 1}


def dump(*rows, mods=(), fields=FIELDS):
    return Dump(dict(fields), {r["n"]: dict(r) for r in rows},
                {m["mod"]: dict(m) for m in mods})


def run(base, head):
    d = analyse(base, head, load(["names"]))
    return d, {(it.cls, it.name): it for it in d.items}


def test_what_lean_made_goes_with_a_change_of_kind():
    base = dump(decl("S", "ind"), decl("S.rec", "rec"), decl("S.mk", "ctor"),
                decl("S.mk.injEq"), decl("S.casesOn", "def"))
    head = dump(decl("S", "def"), decl("S.mk", "def"))
    d, items = run(base, head)
    kind = items[("kind", "S")]
    assert kind.children == {"made": ["S.casesOn", "S.mk.injEq", "S.rec"]}
    assert note(kind) == "was an inductive type, now a definition"
    # The constructor changed kind with its type, so it is not listed again.
    assert set(items) == {("kind", "S")}


def test_names_realised_on_demand_are_noise():
    base = dump(decl("f"), decl("f.eq_1", rs=True), decl("g.eq_1", m="A", rs=True))
    head = dump(decl("f"), decl("h.eq_1", rs=True), decl("g.eq_1", m="B", rs=True))
    d, items = run(base, head)
    assert [(it.name, note(it)) for it in d.listed("aux")] == [
        ("f.eq_1", "removed"), ("h.eq_1", "added"), ("g.eq_1", "realised in B (was A)")]
    assert d.shape == [] and d.classes["aux"].component is None


def test_sub_declarations_fold_under_their_declaration():
    base = dump(decl("Foo", "ind"), decl("Foo.bar"), decl("Foo.bar.baz"), decl("keep"))
    head = dump(decl("keep"), decl("New", "ind"), decl("New.x"))
    d, items = run(base, head)
    assert [it.name for it in d.listed("removed")] == ["Foo"]
    assert {(it.name, it.under) for it in d.items if it.under} == {
        ("Foo.bar", "Foo"), ("Foo.bar.baz", "Foo.bar"), ("New.x", "New")}
    assert d.to_json()["items"][0]["children"] == {"sub": ["Foo.bar"]}


def test_a_new_module_of_moved_declarations_is_a_split():
    base = dump(decl("a", m="A"), decl("b", m="A"), mods=[{"mod": "A"}])
    head = dump(decl("a", m="A"), decl("b", m="B"), decl("c", m="C"),
                mods=[{"mod": "A"}, {"mod": "B"}, {"mod": "C"}])
    d, items = run(base, head)
    assert note(items[("mod-split", "B")]) == "receives 1 moved declarations"
    assert ("mod-added", "C") in items
    assert note(items[("moved", "b")]) == "A → B"
    assert items[("moved", "b")].refs == ["A", "B"]


def test_a_deleted_module_is_listed_without_a_warning():
    d, items = run(dump(decl("a"), mods=[{"mod": "A"}]), dump(decl("a")))
    assert items[("mod-removed", "A")].findings == []
    assert d.classes["mod-removed"].title == "modules deleted"


def test_a_location_alone_is_no_change():
    base = dump(decl("a", l=1), mods=[{"mod": "M", "src": "1"}])
    head = dump(decl("a", l=2), mods=[{"mod": "M", "src": "2"}])
    d, _ = run(base, head)
    assert d.items == []
    assert d.context["modules"]["in_diff"] == ["M"]


def test_without_rs_a_removed_name_realised_on_demand_is_a_removal():
    fields = {k: v for k, v in FIELDS.items() if k != "rs"}
    d, items = run(dump(decl("a"), decl("f.eq_1", rs=True), fields=fields),
                   dump(decl("a"), fields=fields))
    assert ("removed", "f.eq_1") in items
