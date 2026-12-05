"""Rendering, from the delta's JSON alone. `renderPortCheck.py` in the prototype checks the
Markdown against `renderDelta.py`'s on every recording; these pin the pieces."""

from __future__ import annotations

import dataclasses
import hashlib
import json

import pytest
from conftest import DATA, NAMES_FIELDS, decl, write_file

from apidiff.__main__ import main
from apidiff.core.engine import analyse
from apidiff.core.policy import Coverage, ProfileError, load_profile
from apidiff.core.reader import Dump
from apidiff.features import load
from apidiff.render.links import Links
from apidiff.render.markdown import render_markdown
from apidiff.render.phrasebook import headline, shape_label
from apidiff.render.styles import Layout
from apidiff.render.text import render_text
from apidiff.render.view import DeltaError, View

PROFILE = load_profile("mathlib")


def dump(*rows, mods=(), fields=NAMES_FIELDS):
    return Dump(dict(fields), {r["n"]: dict(r) for r in rows},
                {m["mod"]: dict(m) for m in mods})


def view(base, head, profile=PROFILE) -> View:
    """Through the JSON, as `render` reads it."""
    d = analyse(base, head, load(profile.features), profile)
    return View(json.loads(json.dumps(d.to_json())))


def covering(*compared: str) -> list[dict]:
    return [{"what": c.what, "compared": c.what in compared} | ({} if c.api else {"api": False})
            for c in PROFILE.coverage]


def bare(shape=(), coverage=(), classes=None, items=()) -> View:
    return View({"schema": 1, "fields": [], "coverage": list(coverage), "shape": list(shape),
                 "counts": {"base": 1, "head": 1, "added": 0, "removed": 0},
                 "classes": classes or {}, "items": list(items), "context": {}})


# ---------------------------------------------------------------------- headline


def test_at_names_fields_the_headline_says_what_was_compared():
    v = view(dump(decl("a")), dump(decl("a"), decl("b")))
    assert headline(v) == ("1 new declaration; nothing existing changed (only names, modules "
                           "and kinds are compared).")
    v = view(dump(decl("a")), dump(decl("a")))
    assert headline(v) == "No declaration changed (only names, modules and kinds are compared)."


def test_with_most_fields_compared_the_headline_names_what_was_not():
    every = [c.what for c in PROFILE.coverage]
    gaps = ("statements", "definition bodies", "theorem proofs")
    v = bare(coverage=covering(*(w for w in every if w not in gaps)))
    assert headline(v) == ("No declaration, attribute or docstring changed (statements, "
                           "definition bodies and theorem proofs are not compared).")
    # Proofs are not API: a headline of additions does not vouch for them.
    added = {"added": {"title": "new declarations", "component": "additions",
                       "style": "list", "count": ["new declaration", "new declarations"]}}
    v = bare(["additions"], covering(*(w for w in every if w not in gaps)), added,
             [{"cls": "added", "name": "x"}, {"cls": "added", "name": "y"}])
    assert headline(v) == ("2 new declarations; nothing existing changed (statements and "
                           "definition bodies are not compared).")


def test_with_every_field_compared_the_headline_says_no_gap():
    v = bare(coverage=covering(*(c.what for c in PROFILE.coverage)))
    assert headline(v) == ("No declaration, statement, attribute or docstring changed, and no "
                           "proof term either.")


def test_the_shape_says_no_api_change_only_where_the_whole_api_was_compared():
    v = view(dump(decl("a")), dump(decl("a")))
    assert shape_label(v.shape, v.whole_api()) == "no change found"
    assert render_text(v).splitlines()[1] == (
        "Shape: no change found. No declaration changed (only names, modules and kinds are "
        "compared).")
    # Proofs are not API: the whole API is compared without them.
    v = bare(coverage=covering(*(c.what for c in PROFILE.coverage if c.api)))
    assert shape_label(v.shape, v.whole_api()) == "no API change"
    assert "**Shape: no API change.**" in render_markdown(v)


def test_a_feature_can_report_what_it_could_not_vouch_for():
    f = load(["names"])[0]
    f = dataclasses.replace(f, steps=[*f.steps])
    f.summary()(lambda run: ["statements", "something new"])
    profile = dataclasses.replace(PROFILE, coverage=[Coverage("names", ()),
                                                     Coverage("statements", ("k",))])
    d = analyse(dump(decl("a")), dump(decl("a")), [f], profile)
    assert [(c.what, c.compared) for c in d.coverage] == [
        ("names", True), ("statements", False), ("something new", False)]


def test_a_mixed_shape_is_counted_class_by_class_in_the_fields_words():
    base = dump(decl("a", m="A"), decl("gone"))
    head = dump(decl("a", m="B"), decl("new"), decl("new2"))
    v = view(base, head)
    assert headline(v) == "1 removal or rename; 2 new declarations; 1 move."


def test_a_malformed_coverage_is_refused(tmp_path):
    p = tmp_path / "p.toml"
    p.write_text('[coverage]\nnames = "n"\n')
    with pytest.raises(ProfileError):
        load_profile(str(p))


# --------------------------------------------------------------------- Markdown


def test_links_follow_the_file_and_the_side():
    base = dump(decl("a", m="A", l=3), decl("gone", m="A", l=9), decl("old", m="Old", l=1),
                decl("old2", m="Old", l=2),
                mods=[{"mod": "A", "src": "1"}, {"mod": "Old", "src": "x"},
                      {"mod": "U", "src": "u"}])
    head = dump(decl("a", m="A", l=4), decl("old", m="New", l=1), decl("old2", m="New", l=2),
                decl("u", m="U", l=7),
                mods=[{"mod": "A", "src": "2"}, {"mod": "New", "src": "x"},
                      {"mod": "U", "src": "u"}])
    v = view(base, head)
    assert v.renamed == {"Old": "New"}
    assert v.modules["U"] == {"side": "both", "changed": False}
    md = render_markdown(v, "h" * 40, Links.for_pr("o/r", 7, "h" * 40, "b" * 40))
    diff = "https://github.com/o/r/pull/7/files#diff-"
    # A removed name links to its base line; the moves link both modules, the deleted one by
    # the path GitHub files the rename under.
    a = hashlib.sha256(b"A.lean").hexdigest()
    assert f"[`gone`]({diff}{a}L9)" in md
    new = hashlib.sha256(b"New.lean").hexdigest()
    assert f"* [`Old`]({diff}{new}) → [`New`]({diff}{new}): 2 declarations" in md
    # A declaration in a file the PR does not change links to the file at the head commit.
    assert "[`u`](https://github.com/o/r/blob/" + "h" * 40 + "/U.lean#L7)" in md
    assert "_(in a file this PR does not change)_" in md


def test_past_the_limit_only_modules_are_linked():
    rows = [decl(f"n{i}", m=f"M{i % 3}", l=i) for i in range(30)]
    v = view(dump(decl("a")), dump(decl("a"), *rows))
    links = Links.for_commit("o/r", "c" * 40)
    full = render_markdown(v, "c" * 40, links)
    short = render_markdown(v, "c" * 40, links, Layout(max_linked=len(full) - 1))
    assert len(short) < len(full)
    assert "[`n1`](" in full and "[`n1`](" not in short and "* `n1`" in short
    assert "[`M1`](" in short  # grouped by module, each module linked


def test_the_cap_counts_what_is_left():
    rows = [decl(f"n{i:02}") for i in range(12)]
    v = view(dump(decl("a")), dump(decl("a"), *rows))
    md = render_markdown(v, layout=Layout(max_items=5))
    assert "* `n04`" in md and "`n05`" not in md
    assert "* _…and 7 more_" in md


def test_names_from_lean_are_made_inert():
    v = view(dump(decl("a")), dump(decl("a"), decl("x`y-->z<b>")))
    md = render_markdown(v)
    assert "-->" not in md
    # A code span shows `<b>` as it is; GitHub does not read HTML inside one.
    assert "* `` x`y--\\>z<b> ``" in md


def test_a_flagged_finding_is_boxed_and_leads_its_class():
    classes = {"added": {"title": "new declarations", "component": "additions",
                         "style": "list", "count": ["new declaration", "new declarations"]}}
    items = [{"cls": "added", "name": "a"},
             {"cls": "added", "name": "b",
              "findings": [{"code": "odd", "severity": "warn", "why": "x"}]},
             {"cls": "added", "name": "c", "findings": [{"code": "fine", "severity": "note"}]}]
    md = render_markdown(bare(["additions"], (), classes, items))
    assert "**1 change needs a reviewer's attention**" in md
    assert "> * `b` — odd why x" in md
    listed = [ln for ln in md.splitlines() if ln.startswith("* `")]
    assert listed[0].startswith("* `b`")


def test_sub_declarations_are_counted_and_noise_is_collected():
    base = dump(decl("Foo", "ind"), decl("Foo.mk", "ctor"), decl("keep"),
                decl("f.eq_1", rs=True))
    head = dump(decl("keep"))
    md = render_markdown(view(base, head))
    assert "* `Foo` _(and 1 declaration under it)_" in md
    assert "<details><summary>Not counted as changes (1)</summary>" in md
    assert "* `f.eq_1` — removed" in md


def test_a_delta_from_a_newer_schema_is_refused():
    with pytest.raises(DeltaError):
        View({"schema": 99})


# ------------------------------------------------------------------ text and CLI


def test_text_lists_every_class():
    base = dump(decl("S", "ind"), decl("S.rec", "rec"), decl("keep"))
    head = dump(decl("S", "def"), decl("keep"), decl("new"))
    out = render_text(view(base, head))
    assert "Shape: mixed (additions + kind changes)." in out
    assert "    S  [was an inductive type, now a definition]  (+1 names Lean made for it" in out


def test_compare_then_render_through_the_command_line(tmp_path, capsys):
    fields = NAMES_FIELDS
    write_file(tmp_path / "b" / "api.jsonl", fields, [decl("a"), decl("gone")])
    write_file(tmp_path / "h" / "api.jsonl", fields, [decl("a"), decl("new")])
    assert main(["compare", str(tmp_path / "b"), str(tmp_path / "h")]) == 0
    (tmp_path / "delta.json").write_text(capsys.readouterr().out)
    assert main(["render", str(tmp_path / "delta.json"), "--format", "markdown",
                 "--sha", "a" * 40, "--commit-diff"]) == 0
    md = capsys.readouterr().out
    assert md.startswith("#### Declarations diff (Lean)")
    assert "**Shape: mixed (removals + additions).**" in md
    assert "github.com/leanprover-community/mathlib4/commit/" + "a" * 40 in md
    assert main(["render", str(tmp_path / "missing.json")]) == 1


def test_explain_says_which_step_listed_a_name(capsys):
    assert main(["explain", "BddAbove.dual", str(DATA / "order-bounds-basic"),
                 str(DATA / "order-bounds-basic")]) == 0
    out = capsys.readouterr().out
    assert out.startswith('base: {"k": "thm", "l": 82')
    assert "link same: BddAbove.dual → BddAbove.dual  (by prepare)" in out
    assert "nothing lists it" in out
