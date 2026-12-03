#!/usr/bin/env python3
"""PROBE: a dump of the base view against a dump of the real base (`FINDINGS.md`, *Phase 3*, P5).

    p5compare.py REAL.jsonl VIEW.jsonl [HEAD.jsonl]

REAL is a dump from the base's own build, VIEW one from the base view (`baseview.sh`), with the
same roots and options. Every row, a declaration's or a module's, must be in both and equal in
every field but a module's `src`, which hashes the source files on the search path, the head's
in the base view. Prints the counts, and each field that differs with up to 5 examples; the exit
status is 1 if any row differs. With HEAD, also prints how many rows the PR changed, by field,
to show what the base view had to get right.
"""
import json
import sys
from collections import Counter


def rows(path):
    out = {}
    for line in open(path):
        r = json.loads(line)
        out[("mod", r["mod"]) if "mod" in r else ("n", r["n"])] = r
    return out


def diff(a, b, skip=()):
    return sorted(f for f in set(a) | set(b) if f not in skip and a.get(f) != b.get(f))


def main(real, view, head=None):
    R, V = rows(real), rows(view)
    only_r, only_v = sorted(set(R) - set(V)), sorted(set(V) - set(R))
    bad = Counter()
    ex = {}
    src = 0
    for k in set(R) & set(V):
        if k[0] == "mod" and R[k].get("src") != V[k].get("src"):
            src += 1
        for f in diff(R[k], V[k], skip=("src",) if k[0] == "mod" else ()):
            bad[f] += 1
            ex.setdefault(f, []).append(k[1])
    decls = sum(1 for k in R if k[0] == "n")
    print(f"real {decls} declarations and {len(R) - decls} modules; "
          f"view {sum(1 for k in V if k[0] == 'n')} and {sum(1 for k in V if k[0] == 'mod')}")
    print(f"only in real: {len(only_r)} {only_r[:5]}")
    print(f"only in view: {len(only_v)} {only_v[:5]}")
    print(f"modules whose src differs (expected: the head's sources): {src}")
    if not bad:
        print("every other field of every row is equal")
    for f, n in bad.most_common():
        print(f"DIFFERS {f}: {n} rows, e.g. {ex[f][:5]}")
    if head:
        H = rows(head)
        moved = Counter()
        for k in set(R) & set(H):
            for f in diff(R[k], H[k]):
                moved[f] += 1
        print(f"the PR, real base against head: {len(set(R) - set(H))} rows gone, "
              f"{len(set(H) - set(R))} new; changed: "
              + ", ".join(f"{f} {n}" for f, n in moved.most_common()))
    return 1 if bad or only_r or only_v else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
