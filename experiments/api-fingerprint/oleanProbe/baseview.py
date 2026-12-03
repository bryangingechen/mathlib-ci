#!/usr/bin/env python3
"""PROBE: the merge base's environment from the head's build (`FINDINGS.md`, *Phase 3*, P5).

    baseview.py list BASE.json HEAD.json LTARS
    baseview.py arts LTARS DEST ARTS.json

BASE.json and HEAD.json are `oleanHashes.py snapshot`s of the two sides (`sides.sh`).

* `list` writes LTARS, `MODULE HASH` per line, for `unpack.sh`: every module present at the base
  whose `.olean`, `.olean.server` or `.olean.private` differs from the head's, by Lake's hash,
  or which the head lacks, with the base's archive name. It prints how many differ in which
  files. Every other module's three olean files are the same bytes on both sides, so the head's
  build can stand in for the base's. Whether the base's entries can be decoded with the head's types
  is the checker's `--guard`.
* `arts` writes ARTS.json, for the dumper's `--arts`: for each module in LTARS, its files as
  `unpack.sh` left them under DEST, as `[module, [[olean, olean.server, olean.private],
  [ir.sig, ir]]]`.
"""
import json
import os
import sys
from collections import Counter

PARTS = [".olean", ".olean.server", ".olean.private"]


def lake(row, ext):
    a = row.get(ext) if row else None
    return a["lake"] if a else None


def list_(bj, hj, out):
    base, head = json.load(open(bj)), json.load(open(hj))
    combos = Counter()
    with open(out, "w") as f:
        for m in sorted(base):
            if m not in head:
                diff = ("head lacks it",)
            else:
                diff = tuple(e for e in PARTS if lake(base[m], e) != lake(head[m], e))
            if diff:
                combos[diff] += 1
                f.write(f"{m} {base[m]['ltar']}\n")
    n = sum(combos.values())
    print(f"{len(base)} base modules; {n} differ from the head's or are not there:")
    for k, c in sorted(combos.items(), key=lambda kv: -kv[1]):
        print(f"  {c:5}  {', '.join(k)}")


def arts(ltars, dest, out):
    root = os.path.join(os.path.abspath(dest), ".lake", "build", "lib", "lean")
    pairs = []
    for line in open(ltars):
        m = line.split()[0]
        stem = os.path.join(root, *m.split("."))
        if not os.path.exists(stem + ".olean"):
            sys.exit(f"baseview: {stem}.olean is missing")
        oleans = [stem + ".olean"]
        # `ImportArtifacts.oleanParts` reads a prefix of these
        for e in (".olean.server", ".olean.private"):
            if not os.path.exists(stem + e):
                break
            oleans.append(stem + e)
        ir = [stem + e for e in (".ir.sig", ".ir") if os.path.exists(stem + e)]
        pairs.append([m, [oleans, ir]])
    json.dump(pairs, open(out, "w"))
    print(f"{len(pairs)} modules in {out}")


if __name__ == "__main__":
    cmd, *rest = sys.argv[1:]
    {"list": list_, "arts": arts}[cmd](*rest)
