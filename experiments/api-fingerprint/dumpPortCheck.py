#!/usr/bin/env python3
"""Does the rework's dump agree with #99's on the fields it has so far?

    dumpPortCheck.py OLD_DIR NEW_DIR

ARCHITECTURE.md at f2f152d, *How a port is checked*: on the same mathlib4 commit and roots, OLD_DIR holds
#99's dumper's `api.jsonl` and `imports.json` (`6d4d41a`), and NEW_DIR what `dump.sh` wrote:
`api.jsonl`, any other `api.*.jsonl`, and `imports.json`.

The new files are merged by key, as the reader does: `api.jsonl` has every row, the others
only rows with something in them. `dg` is not a field of #99's: where it is true, `d` reads
as empty, which is what #99's `d` means. Then:

* every field of the merged header but `dg` must be in #99's header at the same version, or be
  `d` at version 2 against #99's version 1;
* #99's rows, restricted to those fields, must equal the merged rows, in the same order;
* `imports.json` must be the same bytes.

Exits 1 on any difference, after listing the first few.
"""

import json
import sys
from pathlib import Path

# Fields whose version the rework bumps, with the version #99 has them at.
BUMPED = {"d": (2, 1)}


def read(path):
    with open(path) as f:
        header = json.loads(f.readline())
        return header, [json.loads(line) for line in f]


def key(row):
    return ("n", row["n"]) if "n" in row else ("mod", row["mod"])


def main(old_dir, new_dir):
    old_dir, new_dir = Path(old_dir), Path(new_dir)
    old_h, old_rows = read(old_dir / "api.jsonl")
    core_h, core_rows = read(new_dir / "api.jsonl")
    problems = []

    fields = dict(core_h["fields"])
    merged = {key(r): dict(r) for r in core_rows}
    order = [key(r) for r in core_rows]
    others = sorted(p for p in new_dir.glob("api.*.jsonl"))
    for path in others:
        h, rows = read(path)
        for k, v in h["fields"].items():
            if k in fields and fields[k] != v:
                problems.append(f"{path.name}: {k} at {v}, and at {fields[k]} elsewhere")
            fields[k] = v
        for r in rows:
            k = key(r)
            if k not in merged:
                problems.append(f"{path.name}: {k} is not in api.jsonl")
                continue
            clash = (set(r) & set(merged[k])) - {"n", "mod"}
            if clash:
                problems.append(f"{path.name}: {k} repeats {sorted(clash)}")
            merged[k].update(r)
    for row in merged.values():
        if row.pop("dg", False):
            row.pop("d", None)
    fields.pop("dg", None)

    for k, v in fields.items():
        want = BUMPED[k][1] if k in BUMPED and v == BUMPED[k][0] else v
        if old_h["fields"].get(k) != want:
            problems.append(f"header: {k} at {v}, #99 has {old_h['fields'].get(k)}")

    old_order = [key(r) for r in old_rows]
    if old_order != order:
        problems.append(f"the rows differ in names or order: {len(old_order)} against "
                        f"{len(order)}")
    differ = 0
    for r in old_rows:
        want = {f: v for f, v in r.items() if f in fields}
        got = merged.get(key(r))
        if want != got:
            differ += 1
            if differ <= 10:
                problems.append(f"{key(r)}: #99 {want}, new {got}")
    if differ:
        problems.append(f"{differ} rows differ")

    if (old_dir / "imports.json").read_bytes() != (new_dir / "imports.json").read_bytes():
        problems.append("imports.json differs")

    print(f"{len(order)} rows; files {['api.jsonl'] + [p.name for p in others]}; "
          f"fields {sorted(fields)} of #99's {sorted(old_h['fields'])}")
    for p in problems:
        print("DIFF", p)
    print("the same as #99's dump on these fields" if not problems
          else f"{len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
