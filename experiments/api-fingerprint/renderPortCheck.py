#!/usr/bin/env python3
"""The rework's rendering against the prototype's, on every fixture and case study.

    renderPortCheck.py [--diff] [--max-linked N] [LABEL …]

`ARCHITECTURE.md` at `f2f152d`, *How a port is checked*: the Markdown equals the prototype's for the same
fields. Each recording is compared at names' fields, those of the rework's first PR, by this
directory's `compareApi.py` and rendered by `renderDelta.py`; and by the new engine
(`.worktrees/api-core`'s `apidiff`), through its delta's JSON, and rendered by
`apidiff.render`. Both link as `regenFixtures.sh` does: a fixture into its commit's page, a
case study into its PR's Files changed tab.

The prototype's output is first changed where the rework decided to say something else
(`DECIDED`, `UNFLAGGED`); the two must then be equal. `--diff` prints the lines that differ.
`--max-linked` sets both renderers' limit on a section with a link on every name, past which
only modules are linked: no recording reaches the profile's 30,000 at names' fields, so a low
one checks that path. Exits 1 if any recording differs.
"""
from __future__ import annotations

import copy
import dataclasses
import difflib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import compareApi as C  # noqa: E402
import renderDelta as R  # noqa: E402

CORE = HERE.parents[1] / ".worktrees" / "api-core" / "scripts" / "pr_summary"
sys.path.insert(0, str(CORE))
from apidiff.core.engine import analyse  # noqa: E402
from apidiff.core.policy import load_profile  # noqa: E402
from apidiff.core.reader import Dump  # noqa: E402
from apidiff.features import load  # noqa: E402
from apidiff.render import links as L  # noqa: E402
from apidiff.render.markdown import render_markdown  # noqa: E402
from apidiff.render.styles import Layout  # noqa: E402
from apidiff.render.view import View  # noqa: E402

PROFILE = load_profile("mathlib")
FIX = HERE / "data" / "fixtures"
CS = HERE / "data" / "case-studies"
REPO = "leanprover-community/mathlib4"
# Names' fields, as the prototype gates them (`compareApi.has`), and as the dumps list them.
COMPARED = frozenset({"n", "mod", "k", "m", "rs"})
DUMPED = ["n", "mod", "k", "m", "rs", "l", "src"]

# Where the rework says something else at names' fields, decided: the prototype's words, and
# the rework's.
DECIDED = [
    # The headline says what was compared where fewer things were compared than not (the
    # user, 2026-11-19). At names' fields the prototype vouched for attributes and docstrings,
    # which it had not compared.
    (" (statements and definition bodies are not compared)",
     " (only names, modules and kinds are compared)"),
    (" (statements, definition bodies and theorem proofs are not compared)",
     " (only names, modules and kinds are compared)"),
    ("No declaration, attribute or docstring changed", "No declaration changed"),
    # Where nothing changed, the core's `shape_label` writes "no API change" only if it compared
    # every part of the API in the coverage (`View.whole_api`). Otherwise it writes "no change
    # found" (`PLAN.md`, *Decisions*, 2026-12-05). At names' fields it never compares all of it.
    ("**Shape: no API change.**", "**Shape: no change found.**"),
    # "Without deprecation" needs `dep` and `rs`, and "without `deprecated_module`" needs `dm`
    # (#101's titles, which `enginePortCheck.py` already holds the engine to).
    ("removed or renamed without deprecation", "removed or renamed"),
    ("removals or renames without deprecation", "removals or renames"),
    ("removal or rename without deprecation", "removal or rename"),
    ("modules deleted without `deprecated_module`", "modules deleted"),
]
# Classes whose items the rework does not flag at names' fields, decided: #101 flags a removal
# only when `dep` and `rs` are compared (`REMOVAL_FIELDS`), and a deleted module only with `dm`
# (`MODULE_REMOVAL_FIELDS`). These are changed in the prototype's delta, not its Markdown,
# since a flag also moves an item to the front of its list.
UNFLAGGED = ("removed", "mod-removed")


def recordings():
    """(label, prefix, date, the head commit, the PR or None, the base commit or None)."""
    for line in (FIX / "index.tsv").read_text().splitlines()[1:]:
        label, sha, date, *_ = line.split("\t")
        if (FIX / f"{label}.base.jsonl").exists():
            yield label, FIX / label, date, sha, None, None
    for line in (CS / "index.tsv").read_text().splitlines()[1:]:
        label, pr, sha, base, date, *_ = line.split("\t")
        yield label, CS / label / label, date, sha, (None if pr == "-" else int(pr)), base


def rows(prefix: Path, side: str):
    decls, mods = {}, {}
    with open(f"{prefix}.{side}.jsonl") as fh:
        for line in fh:
            if line.strip():
                r = json.loads(line)
                (mods if "mod" in r else decls)[r.get("mod", r.get("n"))] = r
    return decls, mods


def prototype(prefix: Path, date: str, sha: str, pr: int | None, base: str | None,
              cs: bool) -> str:
    b, bm = C.load(f"{prefix}.base.jsonl")
    h, hm = C.load(f"{prefix}.head.jsonl")
    for r in (b, bm, h, hm):
        C.project(r, COMPARED)
    d = C.compare(b, h, bm, hm, C.parse_date(date), fields=COMPARED)
    for c in UNFLAGGED:
        for it in d.items.get(c, []):
            it.warn = ""
    links = (R.Links.for_pr(REPO, pr, sha, base) if pr else None if cs
             else R.Links.for_commit(REPO, sha))
    out = R.render_markdown(d, C.headline(d), sha, links)
    for old, new in DECIDED:
        out = out.replace(old, new)
    return out


def rework(features, layout: Layout, prefix: Path, date: str, sha: str, pr: int | None,
           base: str | None, cs: bool) -> str:
    dumps = [Dump({f: 1 for f in DUMPED}, *copy.deepcopy(rows(prefix, side)))
             for side in ("base", "head")]
    delta = analyse(*dumps, features, PROFILE, C.parse_date(date))
    view = View(json.loads(json.dumps(delta.to_json(), ensure_ascii=False)))
    links = (L.Links.for_pr(REPO, pr, sha, base) if pr else None if cs
             else L.Links.for_commit(REPO, sha))
    return render_markdown(view, sha, links, layout)


def main(argv: list[str]) -> int:
    show = "--diff" in argv
    layout = Layout.from_profile(PROFILE.render)
    if "--max-linked" in argv:
        i = argv.index("--max-linked")
        layout = dataclasses.replace(layout, max_linked=int(argv[i + 1]))
        R.LINKED_SECTION_LIMIT = layout.max_linked
        del argv[i:i + 2]
    want = {a for a in argv if not a.startswith("--")}
    features = load(PROFILE.features)
    differing = n = 0
    for label, prefix, date, sha, pr, base in recordings():
        if want and label not in want:
            continue
        cs = prefix.parent != FIX
        a = prototype(prefix, date, sha, pr, base, cs)
        b = rework(features, layout, prefix, date, sha, pr, base, cs)
        n += 1
        same = a == b
        differing += not same
        lines = [ln for ln in difflib.unified_diff(a.splitlines(), b.splitlines(), "prototype",
                                                   "rework", n=0, lineterm="")
                 if ln[:1] in "+-" and ln[:3] not in ("+++", "---")]
        print(f"{label:16} {'same' if same else 'DIFFERS':8} {len(a):6} characters"
              + ("" if same else f", {len(lines)} lines differ"))
        if show and not same:
            for ln in lines[:40]:
                print("    " + ln[:200])
    print(f"{differing} of {n} recordings differ, at names' fields")
    return 1 if differing else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
