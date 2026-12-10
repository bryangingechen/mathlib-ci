#!/usr/bin/env python3
"""The Lean tool's renderer against the Python's, on every recording and on deltas made to be hard.

    leanRenderCheck.py [--bin BIN] [--large FILE …] [--write-tests DIR] [--diff] [LABEL …]

`FINDINGS.md`, *The renderer, in the package (step 2, commit 1)*: `apidiff-render`, in the clone
of apidiff (`TOOL`), must write the bytes that the Python of `.worktrees/api-core` writes from the
same delta.

* **The recordings' deltas** are the Python engine's, at names' fields, written as `apidiff
  compare` prints them (`renderPortCheck.py`'s `rework`, short of rendering).
* **`edges`** is a delta made here to reach what no recording does: warnings, a folded item
  flagged, every kind of child, files left out, modules outside the diff and renamed, lines on
  the base's side, names with backticks, spaces and Greek, notes that need escaping or cutting,
  regex characters in names, more items than the caps, and noise past its cut. **`dupkeys`** is
  JSON with keys given twice, which both readers take as `json.loads` does.
* **`--large FILE`** adds a delta of all of `Mathlib`, such as `renderProbe/p0/synth.py`'s.

Each delta is rendered nine ways: text, with `--all`, Markdown without links, without a commit,
with links into a PR, into a commit, with `max-linked-section` at 2,000 so that only modules are
linked, and with three items a class. The recordings link into their own PR or commit.

**`hostile`** cases check what the Lean renderer does where it differs from the Python, on
purpose, for a delta that the PR's CI job wrote: titles and the shape escaped, control characters
inert in text, malformed JSON and deltas refused with a message.

`--write-tests DIR` writes the small cases with the Python's renderings, in the variants of
apidiff's `ApiDiffTest/Render.lean`, for `lake test` (`test/render/` there), and the hostile ones
with the Lean renderer's. Exits 1 if anything differs.
"""
from __future__ import annotations

import copy
import dataclasses
import difflib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import compareApi as C  # noqa: E402
import renderPortCheck as RP  # noqa: E402

from apidiff.core.engine import analyse  # noqa: E402
from apidiff.core.reader import Dump  # noqa: E402
from apidiff.features import load  # noqa: E402
from apidiff.render.links import Links  # noqa: E402
from apidiff.render.markdown import render_markdown  # noqa: E402
from apidiff.render.styles import Layout  # noqa: E402
from apidiff.render.text import render_text  # noqa: E402
from apidiff.render.view import View  # noqa: E402

# The tool: the clone of apidiff beside this checkout, `../apidiff`, or the package that APIDIFF
# names, as in apidiff's `README.md`.
TOOL = Path(os.environ.get("APIDIFF") or HERE.parents[2] / "apidiff").resolve()
BIN = TOOL / ".lake" / "build" / "bin" / "apidiff-render"
REPO = RP.REPO
LAYOUT = Layout.from_profile(RP.PROFILE.render)
# The test cases' commits and PR (`ApiDiffTest/Render.lean`).
HEAD = "0123456789abcdef0123456789abcdef01234567"
BASE = "fedcba9876543210fedcba9876543210fedcba98"


def variants(sha: str, pr: int | None, base: str | None, commit: bool):
    """(name, the Lean renderer's options, the Python's rendering). With `commit` false there is
    no commit variant, as for the recordings that are PRs."""
    pr = pr or 1
    base = base or BASE
    links = ["--sha", sha, "--pr", str(pr), "--base-sha", base]
    for_pr = Links.for_pr(REPO, pr, sha, base)
    out = [
        ("text.txt", ["--format", "text"], lambda v: render_text(v)),
        ("all.txt", ["--format", "text", "--all"], lambda v: render_text(v, True)),
        ("plain.md", ["--format", "markdown", "--sha", sha],
         lambda v: render_markdown(v, sha, None, LAYOUT)),
        ("nosha.md", ["--format", "markdown"], lambda v: render_markdown(v, None, None, LAYOUT)),
        ("pr.md", ["--format", "markdown", *links],
         lambda v: render_markdown(v, sha, for_pr, LAYOUT)),
        ("commit.md", ["--format", "markdown", "--sha", sha, "--commit-diff"],
         lambda v: render_markdown(v, sha, Links.for_commit(REPO, sha), LAYOUT)),
        ("low.md", ["--format", "markdown", *links, "--max-linked-section", "2000"],
         lambda v: render_markdown(v, sha, for_pr, dataclasses.replace(LAYOUT, max_linked=2000))),
        ("few.md", ["--format", "markdown", *links, "--max-items-per-class", "3"],
         lambda v: render_markdown(v, sha, for_pr, dataclasses.replace(LAYOUT, max_items=3))),
    ]
    return out if commit else [v for v in out if v[0] != "commit.md"]


# `render-test`'s variants: the suffixes it checks (`RenderTest.lean`, `variants`).
TEST_VARIANTS = ("text.txt", "all.txt", "plain.md", "pr.md", "commit.md", "low.md")


def lean(path: Path, args: list[str]) -> tuple[int, bytes, bytes]:
    p = subprocess.run([str(BIN), str(path), *args], capture_output=True)
    return p.returncode, p.stdout, p.stderr


def recording_deltas(want: set[str]):
    """(label, the delta's JSON text, head commit, PR, base commit, linked to a commit)."""
    features = load(RP.PROFILE.features)
    for label, prefix, date, sha, pr, base in RP.recordings():
        if want and label not in want:
            continue
        dumps = [Dump({f: 1 for f in RP.DUMPED}, *copy.deepcopy(RP.rows(prefix, side)))
                 for side in ("base", "head")]
        delta = analyse(*dumps, features, RP.PROFILE, C.parse_date(date))
        text = json.dumps(delta.to_json(), indent=1, ensure_ascii=False) + "\n"
        cs = prefix.parent != RP.FIX
        yield label, text, sha, pr, base, not cs


# ------------------------------------------------------------------ deltas made here


def edges() -> dict:
    """A delta at names' classes, and two of no feature yet, that reaches every path the
    renderers have."""
    locations: dict[str, dict] = {}
    modules: dict[str, dict] = {
        "Mathlib.A": {"side": "both", "changed": True},
        "Mathlib.B.C": {"side": "both", "changed": True},
        "Mathlib.D": {"side": "both", "changed": False},
        "Mathlib.Old": {"side": "base", "changed": True},
        "Mathlib.New": {"side": "head", "changed": True},
        "Mathlib.Gone": {"side": "base", "changed": True},
        "Mathlib.Unknown": {"side": "both", "changed": None},
        "Mathlib.Ω.β₁": {"side": "head", "changed": True},
    }
    items: list[dict] = []

    def at(name: str, m: str | None, line: int | None, side: str) -> None:
        locations[name] = {"m": m, "l": line, "side": side}

    def item(cls: str, name: str, **kw) -> dict:
        it = {"cls": cls, "name": name, **kw, "by": "edges"}
        items.append(it)
        return it

    # Removed: 45 across four modules, more than the cap of 40; one flagged, one routine.
    for i in range(45):
        mod = ["Mathlib.A", "Mathlib.B.C", "Mathlib.Old", "Mathlib.Unknown"][i % 4]
        n = f"Edge.removed_{i:02}"
        at(n, mod, 10 + i if i % 7 else (0 if i % 2 else None), "base")
        kw: dict = {}
        if i == 5:
            kw["findings"] = [{"code": "no-deprecation", "severity": "warn", "since": "2026-11-01"},
                              {"code": "quiet", "severity": "note"}]
        if i == 6:
            kw["data"] = {"routine": True}
        item("removed", n, **kw)
    # A folded item, flagged: the warning box shows it, its class's list does not.
    at("Edge.removed_00.sub", "Mathlib.A", 3, "base")
    item("removed", "Edge.removed_00.sub", under="Edge.removed_00", fold="sub",
         findings=[{"code": "gone-with-parent", "severity": "error", "of": "Edge.removed_00"}])
    items[0]["children"] = {"sub": ["Edge.removed_00.sub"]}
    # Modules deleted and added, one renamed (GitHub files it under the new path).
    item("mod-removed", "Mathlib.Gone", module=True)
    item("mod-removed", "Mathlib.Old", module=True)
    item("mod-added", "Mathlib.New", module=True)
    item("mod-added", "Mathlib.Ω.β₁", module=True,
         findings=[{"code": "odd-module", "severity": "warn", "n": 2}])
    # Added: names that need care in code spans and in notes.
    for n, mod, line in [("α_β₁", "Mathlib.Ω.β₁", 4), ("weird name\twith spaces", "Mathlib.New", 9),
                         ("``tick`ed``", "Mathlib.New", 12), ("Foo.bar'", "Mathlib.A", 1),
                         ("a+b", "Mathlib.A", 2), ("ℝ.sqrt_two", "Mathlib.D", 7),
                         ("x<y&z", "Mathlib.B.C", 20), ("Edge.made_parent", "Mathlib.A", 30)]:
        at(n, mod, line, "head")
        item("added", n)
    items[-1]["children"] = {"made": ["Edge.made_parent.rec", "Edge.made_parent.casesOn"],
                             "odd-rel": ["Edge.x"]}
    # A split and moves: one pair past the cap, two tied.
    item("mod-split", "Mathlib.New", module=True, data={"moved_in": 42})
    for i in range(42):
        n = f"Edge.moved_{i:02}"
        at(n, "Mathlib.New", 100 + i, "head")
        item("moved", n, data={"from": "Mathlib.Old", "to": "Mathlib.New"})
    for src, dst, k in [("Mathlib.A", "Mathlib.D", 2), ("Mathlib.B.C", "Mathlib.A", 2)]:
        for i in range(k):
            n = f"Edge.{src[-1]}_to_{dst[-1]}_{i}"
            at(n, dst, 50 + i, "head")
            item("moved", n, data={"from": src, "to": dst})
    # A change of kind, and one to a kind with no word.
    at("Edge.kind", "Mathlib.D", 15, "head")
    item("kind", "Edge.kind", data={"from": "def", "to": "thm"})
    at("Edge.kind2", "Mathlib.A", 16, "head")
    item("kind", "Edge.kind2", data={"from": "ax", "to": "mystery"})
    # A class of no feature yet: its default note, with a list, an object and a long string.
    long = "long " * 80
    at("Edge.odd", "Mathlib.A", 40, "head")
    item("odd", "Edge.odd", data={"n": 3, "xs": ["a", "b'c", 'd"e'], "o": {"k": None, "t": True},
                                  "msg": long},
         refs=["Edge.odd"])
    # Notes that name declarations: regex characters, a name twice, a name inside another.
    for n, change, refs in [
            ("Edge.aux1", "replaced by a+b and Foo.bar' and a+b again", ["a+b", "Foo.bar'"]),
            ("Edge.aux2", "see Foo.bar'.x, not Foo.bar' <b>bold</b> & --> done", ["Foo.bar'"]),
            ("Edge.aux3", "αβ₁ is not α_β₁, which is ``tick`ed``", ["α_β₁", "``tick`ed``"]),
            ("Edge.aux4", "moved", []),
    ]:
        at(n, "Mathlib.B.C", 60, "head")
        data = {"change": change}
        if change == "moved":
            data = {"change": "moved", "from": "Mathlib.Old", "to": "Mathlib.New"}
        item("aux", n, data=data, refs=refs)
    for i in range(12):
        n = f"Edge.aux_more_{i:02}"
        at(n, "Mathlib.B.C", 70 + i, "head")
        item("aux", n, data={"change": "new"})
    for i in range(3):
        item("quiet", f"Edge.quiet_{i}", data={"why": f"reason {i}"})
    return {
        "schema": 1,
        "fields": ["k", "l", "m", "mod", "n", "rs", "src"],
        "coverage": [{"what": "names", "compared": True}, {"what": "modules", "compared": True},
                     {"what": "statements", "compared": False},
                     {"what": "theorem proofs", "compared": False, "api": False}],
        "shape": ["removals", "additions", "moves", "kind changes", "odd changes"],
        "counts": {"base": 1234, "head": 1240, "added": 8, "removed": 46},
        "dropped": {"head": [{"file": "attributes.jsonl", "why": "it cannot be parsed"}]},
        "classes": {
            "removed": {"title": "Removed or renamed", "component": "removals", "style": "list",
                        "count": ["removal or rename", "removals or renames"]},
            "mod-removed": {"title": "Modules deleted", "component": "removals", "style": "list",
                            "count": ["module deleted", "modules deleted"]},
            "added": {"title": "New declarations", "component": "additions", "style": "list",
                      "count": ["new declaration", "new declarations"]},
            "mod-added": {"title": "New modules", "component": "additions", "style": "list",
                          "count": ["new module", "new modules"]},
            "mod-split": {"title": "Modules split off", "component": "moves", "style": "list",
                          "count": ["module split off", "modules split off"]},
            "moved": {"title": "Moved to another module", "component": "moves",
                      "style": "by-module-pair", "count": ["move", "moves"]},
            "kind": {"title": "Kind changed", "component": "kind changes", "style": "list",
                     "count": ["change of kind", "changes of kind"]},
            "odd": {"title": "Odd", "component": "odd changes", "style": "fancy",
                    "count": ["odd change", "odd changes"]},
            "aux": {"title": "Names Lean made", "component": None, "style": "noise"},
            "quiet": {"title": "Quiet", "component": None, "style": "noise"},
        },
        "links": [],
        "items": items,
        "context": {"locations": locations, "modules": modules,
                    "renamed": {"Mathlib.Old": "Mathlib.New"}},
    }


def headlines() -> list[tuple[str, dict]]:
    """Deltas for the headlines no recording reaches: no change where statements, attributes,
    docstrings and proofs were compared; additions with every thing compared; moves alone."""
    base = {"schema": 1, "fields": [], "counts": {"base": 3, "head": 3, "added": 0, "removed": 0},
            "links": [], "context": {}}
    every = [{"what": w, "compared": True} for w in
             ("names", "statements", "attributes", "docstrings")] + [
        {"what": "theorem proofs", "compared": True, "api": False}]
    moves = {"moved": {"title": "Moved", "component": "moves", "style": "by-module-pair",
                       "count": ["move", "moves"]}}
    return [
        ("nochange", {**base, "coverage": every, "shape": [], "classes": {}, "items": []}),
        ("additions", {**base, "coverage": every, "shape": ["additions"],
                       "classes": {"added": {"title": "New", "component": "additions",
                                             "style": "list", "count": ["new", "new"]}},
                       "items": [{"cls": "added", "name": "X.y"}]}),
        ("moves", {**base, "coverage": every[:1] + [{"what": "statements", "compared": False}],
                   "shape": ["moves"], "classes": moves,
                   "items": [{"cls": "moved", "name": "X.y",
                              "data": {"from": "M.A", "to": "M.B"}}]}),
    ]


DUPKEYS = """{"schema": 1, "fields": [], "coverage": [], "shape": ["additions"],
 "counts": {"base": 1, "head": 2, "added": 1, "removed": 0, "added": 2},
 "classes": {"added": {"title": "First", "component": "additions", "style": "list"},
             "mod-added": {"title": "Modules", "component": "additions", "style": "list"},
             "added": {"title": "Second", "component": "additions", "style": "list",
                       "count": ["new one", "new ones"]}},
 "items": [{"cls": "added", "name": "first", "name": "Kept.last"},
           {"cls": "mod-added", "name": "M", "module": true}],
 "context": {"locations": {"Kept.last": {"m": "M", "l": 1, "side": "head", "l": 2}}}}
"""


# Deltas the Lean renderer reads otherwise than the Python, on purpose: each with what its
# Markdown and text must not hold, or the message it must stop with.
def hostile() -> list[tuple[str, str | dict, list[str]]]:
    ok = {"schema": 1, "fields": [], "coverage": [], "counts":
          {"base": 1, "head": 1, "added": 1, "removed": 0}, "context": {}}
    title = {**ok, "shape": ["<b>shape</b>"],
             "classes": {"added": {"title": "<img src=x onerror=alert(1)>",
                                   "component": "<i>c</i>", "style": "list",
                                   "count": ["<one>", "<many>"]},
                         "aux": {"title": "<script>noise</script>", "component": None,
                                 "style": "noise"}},
             "items": [{"cls": "added", "name": "Esc\x1b[31mRed\x07", "refs": [" ", "\t"],
                        "data": {"x": "<y>"}},
                       {"cls": "aux", "name": "N\r\x9bz", "data": {"change": "a\x1b[2Jb"}}]}
    deep = "[" * 600 + "]" * 600
    return [
        ("hostile-titles", title, ["<img", "<b>", "<i>", "<script>", "<one>", "<y>", "\x1b",
                                   "\r", "\x9b", "\x07"]),
        ("bad-schema", {**ok, "schema": 2, "shape": [], "classes": {}, "items": []},
         ["error: its schema is not one this renderer reads (1 to 1)"]),
        ("bad-schema-bool", {**ok, "schema": True, "shape": [], "classes": {}, "items": []},
         ["error: its schema is not one this renderer reads (1 to 1)"]),
        ("bad-no-items", {**ok, "shape": [], "classes": {}},
         ["error: it lacks or misshapes 'items'"]),
        ("bad-count", {**ok, "counts": {"base": 1, "head": 1, "added": "1", "removed": 0},
                       "shape": [], "classes": {}, "items": []},
         ["error: it lacks or misshapes 'added'"]),
        ("bad-line", {**ok, "shape": [], "classes": {}, "items": [],
                      "context": {"locations": {"x": {"m": "M", "l": "1)evil", "side": "head"}}}},
         ["error: it lacks or misshapes 'l'"]),
        ("bad-deep", deep, ["error: nesting deeper than 512 at 512"]),
        ("bad-surrogate", '{"schema": 1, "x": "\\ud800"}', ["error: a lone surrogate at 20"]),
        ("bad-nan", '{"schema": NaN}', ["error: an unexpected byte at 11"]),
        ("bad-trailing", '{"schema": 1} {}', ["error: more after the value, at 14"]),
        ("bad-escape", '{"schema": "\\x"}', ["error: an escape JSON does not have at 12"]),
        ("bad-control", '{"schema": "a\tb"}', ["error: a control character in a string at 13"]),
        ("bad-truncated", '{"schema": [1, 2', ["error: ',' or ']' expected at 16"]),
    ]


# ------------------------------------------------------------------------- checking


def check(name: str, text: str, vs, show: bool, tmp: Path) -> tuple[int, int]:
    """Render `text` every way in `vs` with both renderers; (renderings, how many differ)."""
    path = tmp / f"{name}.json"
    path.write_text(text)
    view = View(json.loads(text))
    differing = 0
    for suffix, args, py in vs:
        want = py(view).encode()
        code, got, err = lean(path, args)
        same = code == 0 and got == want
        differing += not same
        if not same:
            print(f"{name:20} {suffix:10} DIFFERS (exit {code}) {err.decode()[:200]}")
            if show:
                lines = [ln for ln in difflib.unified_diff(
                    want.decode().splitlines(), got.decode(errors="replace").splitlines(),
                    "python", "lean", n=0, lineterm="")
                    if ln[:1] in "+-" and ln[:3] not in ("+++", "---")]
                for ln in lines[:20]:
                    print("    " + ln[:200])
    return len(vs), differing


def check_hostile(tmp: Path) -> int:
    bad = 0
    for name, d, never in hostile():
        path = tmp / f"{name}.json"
        path.write_text(d if isinstance(d, str) else json.dumps(d, ensure_ascii=False))
        outs = []
        for args in (["--format", "markdown", "--sha", HEAD, "--pr", "1"],
                     ["--format", "text", "--all"]):
            code, out, err = lean(path, args)
            outs.append((code, out.decode(errors="replace"), err.decode()))
        if name.startswith("bad-"):
            want = never[0].removeprefix("error: ")
            ok = all(c == 1 and o == "" and e == f"apidiff-render: the delta: {want}\n"
                     for c, o, e in outs)
        else:
            md, txt = outs[0][1], outs[1][1]
            ok = (all(c == 0 for c, _, _ in outs)
                  and not any(s in md for s in never if s.startswith("<"))
                  and not any(s in txt for s in never if not s.startswith("<")))
        bad += not ok
        print(f"{name:20} {'as meant' if ok else 'NOT AS MEANT'}")
        if not ok:
            for c, o, e in outs:
                print(f"    exit {c}: {e.strip()[:200]} {o[:300]!r}")
    return bad


def write_tests(dest: Path, cases: list[tuple[str, str]]) -> None:
    """The small cases with the Python's renderings as `ApiDiffTest/Render.lean` names them, and the
    hostile ones with the Lean renderer's."""
    dest.mkdir(parents=True, exist_ok=True)
    for name, text in cases:
        (dest / f"{name}.json").write_text(text)
        view = View(json.loads(text))
        for suffix, _, py in variants(HEAD, 1, BASE, True):
            if suffix in TEST_VARIANTS:
                (dest / f"{name}.{suffix}").write_text(py(view))
    for name, d, _ in hostile():
        (dest / f"{name}.json").write_text(d if isinstance(d, str)
                                            else json.dumps(d, ensure_ascii=False))
    # The hostile cases' renderings are the Lean renderer's own: write them with it. A delta it
    # refuses gives the same message every way, so it is checked one way.
    for name, _, _ in hostile():
        for suffix, args, _ in variants(HEAD, 1, BASE, True):
            if suffix in TEST_VARIANTS and (suffix == "text.txt" or not name.startswith("bad-")):
                code, out, err = lean(dest / f"{name}.json", args)
                body = out if code == 0 else b"error: " + err.decode().removeprefix(
                    "apidiff-render: the delta: ").encode()
                (dest / f"{name}.{suffix}").write_bytes(body)


def main(argv: list[str]) -> int:
    global BIN
    show = "--diff" in argv
    argv = [a for a in argv if a != "--diff"]
    large: list[Path] = []
    tests: Path | None = None
    want: set[str] = set()
    it = iter(argv)
    for a in it:
        if a == "--bin":
            BIN = Path(next(it))
        elif a == "--large":
            large.append(Path(next(it)))
        elif a == "--write-tests":
            tests = Path(next(it))
        else:
            want.add(a)
    total = differing = 0
    small: list[tuple[str, str]] = []
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        for label, text, sha, pr, base, commit in recording_deltas(want):
            n, d = check(label, text, variants(sha, pr, base, commit), show, tmp)
            total, differing = total + n, differing + d
            small.append((f"r-{label}", text))
        made = [("edges", json.dumps(edges(), indent=1, ensure_ascii=False) + "\n"),
                ("dupkeys", DUPKEYS)]
        made += [(f"headline-{k}", json.dumps(d, indent=1) + "\n") for k, d in headlines()]
        for name, text in made:
            n, d = check(name, text, variants(HEAD, 1, BASE, True), show, tmp)
            total, differing = total + n, differing + d
        for f in large:
            n, d = check(f.stem, f.read_text(), variants(HEAD, 1, BASE, True), show, tmp)
            total, differing = total + n, differing + d
            print(f"{f.stem:20} {n - d} of {n} the same")
        print(f"{total - differing} of {total} renderings the same as the Python's")
        hostile_bad = check_hostile(tmp)
        print(f"{len(hostile()) - hostile_bad} of {len(hostile())} hostile deltas as meant")
        if tests is not None:
            keep = {"r-44239", "r-45277", "r-45302", "r-46196"}
            write_tests(tests, [c for c in small if c[0] in keep] + made)
            print(f"wrote the test cases to {tests}")
    return 1 if differing or hostile_bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
