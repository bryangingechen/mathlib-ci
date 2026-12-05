#!/usr/bin/env python3
"""PROBE: the checker's binder renamings, grouped as the comment would list them.

    binders.py CHECK.jsonl [--top N]

Reads the checker's rows (`OleanCheck.lean`: `ba`, the renamed binders of a statement's leading
telescope, which named arguments address, and `bx`, the count of the others) and prints:

* how many statements rename binders that named arguments address, and how many rename only
  binders that no caller names, by grade and by kind;
* each renaming, `α` → `X`, with the number of statements that make it, which is the one line
  per renaming that `PLAN.md` decided on (2026-12-05), and that line itself for the top N;
* the binders a caller could name on one side only: a name renamed to or from a hygienic one.
"""
import json
import sys
from collections import Counter


def hygienic(n):
    return "._@." in n or n.endswith("✝")


def main(path, top):
    rows = [json.loads(line) for line in open(path)]
    named, inner_only, kinds, grades = 0, 0, Counter(), Counter()
    pairs, per_stmt, hyg = Counter(), Counter(), Counter()
    values_inner = 0
    for r in rows:
        t, v = r.get("t", {}), r.get("v", {})
        if v.get("bx"):
            values_inner += 1
        if t.get("ba"):
            named += 1
            kinds[r["k"]] += 1
            grades[t["g"]] += 1
            ps = {(a, b) for _, a, b in t["ba"]}
            per_stmt[len(ps)] += 1
            for a, b in ps:
                pairs[(a, b)] += 1
                if hygienic(a) or hygienic(b):
                    hyg["to a hygienic name" if hygienic(b) else "from a hygienic name"] += 1
        elif t.get("bx"):
            inner_only += 1
    print(f"statements renaming binders that named arguments address: {named}")
    print("  by grade: " + ", ".join(f"{g} {n}" for g, n in grades.most_common()))
    print("  by kind: " + ", ".join(f"{k} {n}" for k, n in kinds.most_common()))
    print("  renamings per statement: " +
          ", ".join(f"{k}: {n}" for k, n in sorted(per_stmt.items())))
    print(f"statements renaming only binders no caller names: {inner_only}")
    print(f"definition values renaming binders (none is named by a caller): {values_inner}")
    print(f"renamings: {len(pairs)} distinct")
    for (a, b), n in pairs.most_common():
        print(f"  {n:6}  {a} → {b}")
    if hyg:
        print("hygienic: " + ", ".join(f"{k} {n}" for k, n in hyg.items()))
    shown = ", ".join(f"`{a}` → `{b}` in {n:,}" for (a, b), n in pairs.most_common(top))
    rest = len(pairs) - min(top, len(pairs))
    more = f", and {rest} other renamings" if rest else ""
    print()
    print(f"{named:,} declarations rename their binders, so named arguments to them change: "
          f"{shown}{more}.")


if __name__ == "__main__":
    args = sys.argv[1:]
    top = 4
    if "--top" in args:
        i = args.index("--top")
        top = int(args[i + 1])
        del args[i:i + 2]
    if len(args) != 1:
        sys.exit(__doc__)
    main(args[0], top)
