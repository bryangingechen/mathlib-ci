#!/usr/bin/env python3
"""PROBE: which modules the checker reads, and which of each module's olean files changed
(`FINDINGS.md`, *Phase 3*, P1 and P2).

    select.py BASE.json HEAD.json OUT_DIR

BASE.json and HEAD.json are `oleanHashes.py snapshot`s of the two sides. Writes

* OUT_DIR/modules.txt: the modules whose public `.olean` differs between the sides, by Lake's
  `.olean.hash`, or which are on one side only. These are the checker's input.
* OUT_DIR/parts.json: for every module whose cache name differs and one of whose `.olean`,
  `.olean.private` and `.olean.server` differs, by Lake's hash, the ones that differ.
* OUT_DIR/ltars.txt: the base's archive name of each selected module present at the base, as
  `MODULE HASH`, for `unpack.sh`.

and prints the counts.
"""
import json
import sys
from collections import Counter

PARTS = [".olean", ".olean.private", ".olean.server"]


def lake(row, ext):
    a = row.get(ext) if row else None
    return a["lake"] if a else None


def main(bj, hj, out):
    base, head = json.load(open(bj)), json.load(open(hj))
    mods = sorted(set(base) | set(head))
    rebuilt = [m for m in mods if (base.get(m) or {}).get("ltar") != (head.get(m) or {}).get("ltar")]
    parts = {}
    for m in rebuilt:
        parts[m] = {e: lake(base.get(m), e) != lake(head.get(m), e) for e in PARTS}
    selected = [m for m in rebuilt if parts[m][".olean"]]
    with open(f"{out}/modules.txt", "w") as f:
        f.writelines(m + "\n" for m in selected)
    with open(f"{out}/ltars.txt", "w") as f:
        f.writelines(f"{m} {base[m]['ltar']}\n" for m in selected if m in base)
    json.dump({m: [e for e in PARTS if d[e]] for m, d in parts.items() if any(d.values())},
              open(f"{out}/parts.json", "w"), indent=0, sort_keys=True)
    only_b = [m for m in mods if m not in head]
    only_h = [m for m in mods if m not in base]
    print(f"{len(mods)} modules; cache name differs for {len(rebuilt)}; "
          f"on one side only: base {len(only_b)}, head {len(only_h)}")
    combos = Counter(tuple(e for e in PARTS if parts[m][e]) for m in rebuilt)
    for k, n in sorted(combos.items(), key=lambda kv: -kv[1]):
        print(f"  {n:5}  differ: {', '.join(k) or 'none'}")
    print(f"selected (public .olean differs): {len(selected)}")


if __name__ == "__main__":
    main(*sys.argv[1:])
