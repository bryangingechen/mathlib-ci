#!/usr/bin/env python3
"""The shipped comparator against the prototype's, on every fixture and case study.

    shippedCheck.py [SCRIPTS_DIR]

`SCRIPTS_DIR` holds the shipped `compareApi.py` and `apiDump.py`: by default
`.worktrees/api-comparator/scripts/pr_summary`, the comparator PR's branch. Each recording is
compared twice on step 2a's fields, by the prototype's `compare` as `stepSplit.py` runs it and
by the shipped one, and the two must put the same items in the same classes, with the same
notes, warnings, dates, references and folded names, and the same shape, up to the names
`SHIPPED_CLASS` and `SHIPPED_COMPONENT` give. The shipped comparator is a cut of the
prototype's (`CI_INTEGRATION.md`, *The PRs, in order*), so a difference is a mistake in one
of them. Exits 1 if any recording differs.

A recording has no header, so the shipped side is given one listing 2a's fields.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import compareApi as P  # noqa: E402
import stepSplit as S  # noqa: E402

SHIPPED = HERE.parents[1] / ".worktrees" / "api-comparator" / "scripts" / "pr_summary"
FIELDS = sorted(S.FIELDS_2A | set(P.LOCATION_FIELDS))


def shipped_modules(scripts: Path):
    """The shipped `compareApi` and its `apiDump`, under names that do not clash with the
    prototype's `compareApi`."""
    sys.path.insert(0, str(scripts))  # for its `from apiDump import …`
    spec = importlib.util.spec_from_file_location("shippedCompareApi", scripts / "compareApi.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod  # `dataclass` looks its module up
    spec.loader.exec_module(mod)
    return mod, sys.modules["apiDump"]


def shipped_delta(N, A, prefix: Path, date: str):
    dumps = []
    for side in ("base", "head"):
        decls, mods = {}, {}
        with open(f"{prefix}.{side}.jsonl") as fh:
            for line in fh:
                if line.strip():
                    r = json.loads(line)
                    (mods if "mod" in r else decls)[r.get("mod", r.get("n"))] = r
        dumps.append(A.ApiDump({f: 1 for f in FIELDS}, decls, mods))
    return N.compare(*dumps, P.parse_date(date))


# Classes and shape components the shipped comparator names otherwise (the user, 2026-11-15:
# "de-duplication" is the prototype's word for what PRs that use `to_dual` do, not a reader's).
SHIPPED_CLASS = {"now-generated": "dedup", "now-hand-written": "undedup"}
SHIPPED_COMPONENT = {"now generated": "de-duplication", "now hand-written": "statement changes"}


def classes(delta, names: dict | None = None) -> dict:
    names = names or {}
    return {names.get(c, c): [(i.name, i.note, i.warn, i.since, i.refs, i.copies, i.dsimp,
                               i.made_by_lean) for i in its]
            for c, its in delta.items.items() if its}


def components(delta, names: dict | None = None) -> set:
    """The shape's components, as a set: the prototype has `undedup` among statement
    changes, so the two orders differ."""
    names = names or {}
    return {names.get(c, c) for c in delta.components()}


def main(argv: list[str]) -> int:
    N, A = shipped_modules(Path(argv[0]) if argv else SHIPPED)
    differing = items = 0
    for label, prefix, date in S.recordings():
        p, n = S.run(prefix, date, "2a"), shipped_delta(N, A, prefix, date)
        pc, nc = classes(p), classes(n, SHIPPED_CLASS)
        same = (pc == nc and p.folded == n.folded
                and components(p) == components(n, SHIPPED_COMPONENT))
        items += sum(map(len, nc.values()))
        differing += not same
        print(f"{label:16} {'same' if same else 'DIFFERS':8} {sum(map(len, nc.values())):5}  "
              f"{n.shape()}")
        for c in sorted(set(pc) | set(nc)):
            a, b = pc.get(c, []), nc.get(c, [])
            if a != b:
                print(f"    [{c}] prototype {len(a)}, shipped {len(b)}")
                for x in [x for x in a if x not in b][:3]:
                    print(f"      prototype only: {x}")
                for x in [x for x in b if x not in a][:3]:
                    print(f"      shipped only:   {x}")
        if components(p) != components(n, SHIPPED_COMPONENT):
            print(f"    shape: prototype {p.shape()}")
    print(f"{differing} recordings differ; {items} items")
    return 1 if differing else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
