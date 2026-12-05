#!/usr/bin/env python3
"""PROBE: the checker's rows against a recording (`FINDINGS.md`, *Phase 3*, P1).

    recall.py LABEL CHECK.jsonl MODULES.txt

Reads `data/case-studies/LABEL/LABEL.{base,head}.jsonl` and `LABEL.json`, the checker's
CHECK.jsonl and the selected modules MODULES.txt, and prints:

* **Recall.** Each name on both sides of the recording whose `t` or `te` differs must be in a
  selected module and reported with a type grade other than `same`. Each miss is listed, and
  the exit status is 1 if there is one. Names whose `v` differs, and names on one side only,
  are checked the same way, for information.
* **Noise.** Each reported name whose `k`, `t`, `te` and `v` are all equal in the recording.
  The recordings are pruned to rows that differ (`pruneDumps.py`), so a name absent from them
  in a module the dump covered is equal in every field but its line. Rows in modules the dump
  did not cover (downstream of the PR) are counted apart, and so are unsafe constants, which the
  dumper skips.
* **Grades against tiers.** For each name with a recorded tier, the tier and the checker's
  type grade, with its flags.
"""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "data" / "case-studies"


def rows(path):
    out = {}
    mods = set()
    for line in open(path):
        r = json.loads(line)
        if "mod" in r:
            mods.add(r["mod"])
        else:
            out[r["n"]] = r
    return out, mods


def tiers(delta):
    """name -> (class, tier), for every item that has a tier, and its generated copies."""
    out = {}
    for cls, items in delta["classes"].items():
        for it in items:
            if it.get("tier"):
                for n in [it["name"], *it.get("copies", [])]:
                    out[n] = (cls, it["tier"])
    return out


def grade(row, field="t"):
    g = row.get(field)
    return g["g"] if g else None


def flags(g):
    out = []
    if g.get("bi"):
        out.append("bi")
    if g.get("key"):
        a, b = g["key"]
        if a.split("/")[0] != b.split("/")[0]:
            out.append("key " + " → ".join(g["key"]))
        else:
            out.append(f"arity {a} → {b}")
    if g.get("uord"):
        out.append("uord")
    if g.get("lp"):
        out.append("lp %d → %d" % tuple(g["lp"]))
    if g.get("inst"):
        out.append("inst")
    if g.get("c"):
        out.append("c -%s +%s" % (",".join(g["c"][0]), ",".join(g["c"][1])))
    if g.get("dc"):
        out.append("dc " + ",".join(g["dc"]))
    if g.get("bn"):  # the checker before 2026-12-05: the first pair only
        out.append("bn %s → %s" % tuple(g["bn"]))
    if g.get("ba"):
        pairs = [f"{a} → {b}" for _, a, b in g["ba"]]
        out.append("ba " + ", ".join(pairs[:4]) + (" …" if len(pairs) > 4 else ""))
    if g.get("bx"):
        out.append(f"bx {g['bx']}")
    if g.get("ro"):  # a reorder: each head binder's base position, and the step that matched
        moved = [f"{j}←{i}" for j, i in enumerate(g["ro"]) if i != j]
        out.append("ro " + ", ".join(moved[:4]) + (" …" if len(moved) > 4 else "") +
                   f" ({g.get('rg')})")
    if g.get("msg"):
        out.append(g["msg"][:80].replace("\n", " "))
    return "; ".join(out)


def main(label, check, modules):
    base, bmods = rows(ROOT / label / f"{label}.base.jsonl")
    head, hmods = rows(ROOT / label / f"{label}.head.jsonl")
    dumped = bmods | hmods
    delta = json.load(open(ROOT / label / f"{label}.json"))
    tier = tiers(delta)
    selected = {l.strip() for l in open(modules) if l.strip()}
    rep = {}
    gone, new = {}, {}
    for line in open(check):
        r = json.loads(line)
        if r.get("s") == "gone":
            gone[r["n"]] = r
        elif r.get("s") == "new":
            new[r["n"]] = r
        else:
            rep[r["n"]] = r

    print(f"== {label}: {len(selected)} modules selected, {len(dumped)} dumped; "
          f"checker rows: {len(rep)} graded, {len(gone)} gone, {len(new)} new")

    # Recall
    both = sorted(set(base) & set(head))
    tchanged = [n for n in both if base[n]["t"] != head[n]["t"] or base[n]["te"] != head[n]["te"]]
    vchanged = [n for n in both if base[n].get("v") != head[n].get("v") and n not in tchanged]
    kchanged = [n for n in both if base[n]["k"] != head[n]["k"]]
    misses = []
    for n in tchanged:
        mb, mh = base[n]["m"], head[n]["m"]
        r = rep.get(n)
        if r is None or (grade(r) == "same" and "kh" not in r and "u" not in r):
            misses.append((n, mb, mh, mb in selected or mh in selected, r and grade(r)))
    print(f"recall: {len(tchanged)} surviving names with `t` or `te` changed; missed {len(misses)}")
    for n, mb, mh, sel, g in misses:
        print(f"  MISS {n} ({mb}{' → ' + mh if mh != mb else ''}; "
              f"{'selected' if sel else 'NOT SELECTED'}; checker: {g or 'no row'})")
    vmiss = [n for n in vchanged if n not in rep or grade(rep[n], "v") in (None, "same")]
    print(f"  `v` changed alone: {len(vchanged)}; of them without a value grade: {len(vmiss)}")
    for n in vmiss:
        print(f"    {n}: checker {rep[n] if n in rep else 'no row'}")
    if kchanged:
        print(f"  kind changed: {len(kchanged)}; reported with kh: "
              f"{sum('kh' in rep.get(n, {}) for n in kchanged)}")
    only_b = sorted(set(base) - set(head))
    only_h = sorted(set(head) - set(base))
    print(f"  names on one side of the recording: base {len(only_b)}, head {len(only_h)}; "
          f"gone in the checker: {sum(n in gone for n in only_b)}, "
          f"new in the checker: {sum(n in new for n in only_h)}")
    for n in only_b:
        if n not in gone and base[n]["m"] in selected:
            print(f"    base-only, not `gone`: {n} ({rep.get(n, 'no row')})")
    for n in only_h:
        if n not in new and head[n]["m"] in selected:
            print(f"    head-only, not `new`: {n}")

    # Noise
    noise = defaultdict(list)
    outside = Counter()
    unsafe = []
    for n, r in rep.items():
        if r.get("unsafe") and n not in base and n not in head:
            unsafe.append(f"{n} (type {grade(r)}, value {grade(r, 'v')})")
        elif n in base and n in head:
            b, h = base[n], head[n]
            if all(b.get(f) == h.get(f) for f in ("k", "t", "te", "v")):
                noise[(grade(r), grade(r, "v"))].append(n)
        elif r["bm"] in dumped or r.get("m") in dumped:
            noise[(grade(r), grade(r, "v"))].append(n)
        else:
            outside[(grade(r), grade(r, "v"))] += 1
    total = sum(len(v) for v in noise.values())
    print(f"noise: {total} reported names whose `k`, `t`, `te` and `v` are equal in the recording")
    for (tg, vg), ns in sorted(noise.items(), key=lambda kv: -len(kv[1])):
        print(f"  {len(ns):4}  type {tg}, value {vg}: {', '.join(ns[:6])}{' …' if len(ns) > 6 else ''}")
        for n in ns[:3]:
            f = flags(rep[n]["t"])
            if f:
                print(f"          {n}: {f}")
    if outside:
        print(f"  outside the dumped modules: {dict(outside)}")
    if unsafe:
        print(f"  unsafe, which the dumper skips: {len(unsafe)}: {', '.join(unsafe)}")

    # Grades against tiers
    table = Counter()
    for n, (cls, t) in tier.items():
        r = rep.get(n)
        g = grade(r) if r else ("gone" if n in gone else "no row")
        table[(t, g)] += 1
    print("tiers against type grades (all names with a recorded tier, copies included):")
    for (t, g), c in sorted(table.items()):
        print(f"  {t:4} {g:18} {c}")
    for n, (cls, t) in sorted(tier.items(), key=lambda kv: (kv[1][1], kv[0])):
        r = rep.get(n)
        if t != "T4" and r:
            print(f"  {t:4} {n}: {grade(r)} {flags(r['t'])}")
    return 1 if misses else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
