#!/usr/bin/env python3
"""PROBE: which olean file carries each dumped field (`FINDINGS.md`, *Phase 3*, P2).

    fields.py LABEL PARTS.json [LABEL PARTS.json ...]

For each recording LABEL (`data/case-studies/LABEL/LABEL.{base,head}.jsonl`) and its
`select.py` parts.json, each field that differs between the sides, for a name on both sides or
a module row, is counted by which of its module's files differ: the public `.olean`, the
`.olean.private`, the `.olean.server`. A field that differs while its module's public `.olean`
does not is one that selecting by the public `.olean`'s hash would miss; those are listed,
except for `l` and `src`, which say where a declaration is rather than what it is.
Names on one side only are counted as `added` and `removed`.
"""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "data" / "case-studies"
SKIP = {"n", "m", "s"}  # `s` is the printed type, which follows `t`
# Where a declaration is, not what it is (`compareApi.LOCATION_FIELDS`): counted, not listed.
LOCATION = {"l", "mod.src"}


def load(path):
    decls, mods = {}, {}
    for line in open(path):
        r = json.loads(line)
        (mods if "mod" in r else decls)[r.get("mod") or r["n"]] = r
    return decls, mods


def which(parts, m):
    p = parts.get(m, [])
    if ".olean" in p:
        return "public"
    if p:
        return "+".join(x.replace(".olean.", "") for x in p) + " only"
    return "none"


def main(args):
    table = defaultdict(Counter)
    missed = defaultdict(list)
    for label, pj in zip(args[::2], args[1::2]):
        parts = json.load(open(pj))
        bd, bm = load(ROOT / label / f"{label}.base.jsonl")
        hd, hm = load(ROOT / label / f"{label}.head.jsonl")
        for n in set(bd) & set(hd):
            b, h = bd[n], hd[n]
            for f in sorted((set(b) | set(h)) - SKIP):
                if b.get(f) != h.get(f):
                    w = which(parts, h["m"]) if h["m"] == b["m"] else "moved"
                    table[f][w] += 1
                    if w not in ("public", "moved") and f not in LOCATION:
                        missed[f].append(f"{label} {n} ({h['m']}: {w})")
        for n in set(bd) - set(hd):
            table["removed"][which(parts, bd[n]["m"])] += 1
        for n in set(hd) - set(bd):
            table["added"][which(parts, hd[n]["m"])] += 1
        for m in set(bm) & set(hm):
            for f in sorted((set(bm[m]) | set(hm[m])) - {"mod"}):
                if bm[m].get(f) != hm[m].get(f):
                    w = which(parts, m)
                    table["mod." + f][w] += 1
                    if w != "public" and "mod." + f not in LOCATION:
                        missed["mod." + f].append(f"{label} {m}: {w}")
    print(f"{'field':12} changes, by which of the module's files differ")
    for f in sorted(table):
        print(f"{f:12} " + ", ".join(f"{w} {c}" for w, c in table[f].most_common()))
    for f in sorted(missed):
        print(f"\n{f}: {len(missed[f])} changes the public .olean's hash does not see")
        for x in missed[f][:12]:
            print(f"  {x}")
        if len(missed[f]) > 12:
            print(f"  … {len(missed[f]) - 12} more")


if __name__ == "__main__":
    main(sys.argv[1:])
