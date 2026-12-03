#!/usr/bin/env python3
"""The rework's engine against the shipped comparator, on every fixture and case study.

    enginePortCheck.py [FIELDS]

`ARCHITECTURE.md` at `f2f152d`, *How a port is checked*: each recording is compared by #101's
`compareApi.py` (`.worktrees/api-comparator`, as `shippedCheck.py` loads it) and by the new
engine (`.worktrees/api-core`'s `apidiff`), both on the same fields: by default names', the
fields of the rework's first PR. FIELDS is a comma-separated list to use instead, as later
features are ported.

The two must put the same items in the same classes, with the same notes (the phrasebook's
from the new engine's data), warnings, dates and references, the same names folded under each
item, the same names Lean made, the same class headings, and the same shape. Exits 1 if any
recording differs.
"""
from __future__ import annotations

import copy
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import shippedCheck as SC  # noqa: E402
import stepSplit as S  # noqa: E402

CORE = HERE.parents[1] / ".worktrees" / "api-core" / "scripts" / "pr_summary"
sys.path.insert(0, str(CORE))
from apidiff.core.engine import analyse  # noqa: E402
from apidiff.core.reader import Dump  # noqa: E402
from apidiff.core.policy import load_profile  # noqa: E402
from apidiff.features import load  # noqa: E402
from apidiff.render.phrasebook import note  # noqa: E402

NAMES = ["n", "mod", "k", "m", "rs", "l", "src"]


def rows(prefix: Path, side: str):
    import json
    decls, mods = {}, {}
    with open(f"{prefix}.{side}.jsonl") as fh:
        for line in fh:
            if line.strip():
                r = json.loads(line)
                (mods if "mod" in r else decls)[r.get("mod", r.get("n"))] = r
    return decls, mods


def shipped(N, A, prefix: Path, date: str, fields: list[str]):
    dumps = [A.ApiDump({f: 1 for f in fields}, *rows(prefix, side)) for side in ("base", "head")]
    d = N.compare(*dumps, S.C.parse_date(date))
    classes = {c: sorted((i.name, i.note, i.warn, i.since, tuple(i.refs), tuple(i.made_by_lean))
                         for i in its)
               for c, its in d.items.items() if its}
    folded = {p: sorted(ns) for p, ns in d.folded.items()}
    titles = {c: d.title(c) for c in classes}
    return classes, folded, titles, d.components()


def new(features, profile, prefix: Path, date: str, fields: list[str]):
    dumps = [Dump({f: 1 for f in fields}, *copy.deepcopy(rows(prefix, side)))
             for side in ("base", "head")]
    d = analyse(*dumps, features, profile, S.C.parse_date(date))
    classes = defaultdict(list)
    folded = defaultdict(list)
    for it in d.items:
        if it.under is not None:
            folded[it.under].append(it.name)
            continue
        warn = "; ".join(f.code for f in it.findings if f.severity == "warn")
        classes[it.cls].append((it.name, note(it), warn, it.data.get("since", ""),
                                tuple(it.refs), tuple(it.children.get("made", ()))))
    classes = {c: sorted(v) for c, v in classes.items()}
    titles = {c: i.title for c, i in d.classes.items()}
    return classes, {p: sorted(ns) for p, ns in folded.items()}, titles, d.shape


def main(argv: list[str]) -> int:
    fields = argv[0].split(",") if argv else NAMES
    N, A = SC.shipped_modules(SC.SHIPPED)
    profile = load_profile("mathlib")
    features = load(profile.features)
    differing = items = 0
    for label, prefix, date in S.recordings():
        a = shipped(N, A, prefix, date, fields)
        b = new(features, profile, prefix, date, fields)
        same = a == b
        items += sum(map(len, a[0].values()))
        differing += not same
        print(f"{label:16} {'same' if same else 'DIFFERS':8} {sum(map(len, a[0].values())):5}  "
              f"{' + '.join(b[3]) or 'no API change'}")
        if same:
            continue
        for c in sorted(set(a[0]) | set(b[0])):
            x, y = a[0].get(c, []), b[0].get(c, [])
            if x != y:
                print(f"    [{c}] shipped {len(x)}, new {len(y)}")
                for i in [i for i in x if i not in y][:3]:
                    print(f"      shipped only: {i}")
                for i in [i for i in y if i not in x][:3]:
                    print(f"      new only:     {i}")
        for what, i in (("folded", 1), ("titles", 2), ("shape", 3)):
            if a[i] != b[i]:
                print(f"    {what}: shipped {str(a[i])[:300]}\n    {' ' * len(what)}  new     "
                      f"{str(b[i])[:300]}")
    print(f"{differing} recordings differ; {items} items; fields {','.join(fields)}")
    return 1 if differing else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
