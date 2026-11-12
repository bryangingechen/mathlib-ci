#!/usr/bin/env python3
"""Step 2 split at the structural hashes: what steps 2a and 2b flag, against every field.

    stepSplit.py           a line per fixture and case study
    stepSplit.py --checks  also 2a's flags by check, each against every field's on that name

`CI_INTEGRATION.md`, *Step 2*, splits step 2 in two (decided 2026-11-11). This models both
halves on the recorded dumps without changing `compareApi.py`, whose rows must first be read
through `apiDump.value` and gated by `comparable_fields` (`STATUS.md`, *To do*):

* **every field**: the dumps as recorded, with `semhash`'s file where there is one (step 4).
* **2b**: step 2's fields, every field but `s` and `semhash`'s, with step 2's hold-backs: a
  statement whose type hash differs and whose `te` does not match is not reported (T4 is
  silent, in the deprecation check too), and `v` is not compared.
* **2a**: 2b without `t`, `te`, `nu`, `uo`. A hash that is not there is *not compared*, not
  *changed*: `t` becomes a value equal to nothing, so it pairs no two declarations, and its
  statement tier is unknown, so no statement class and no first deprecation check. `uo` goes
  with `t`: canonical positions correspond only where the types agree. Also two choices: a
  removed deprecated name pairs with a new one by deprecation target alone (**proposed**),
  and a removed instance is listed, not flagged, since 2a cannot tell it from a renamed one
  (decided 2026-11-11).

Written out for `FINDINGS.md`, *Step 2 without the structural hashes*.
"""
from __future__ import annotations

import re
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import compareApi as C  # noqa: E402

FIX = HERE / "data" / "fixtures"
CS = HERE / "data" / "case-studies"


class NotRecorded:
    """A hash that is not in the dump: equal to nothing, another row's included."""
    __slots__ = ()


ORIG_TIER, ORIG_SAME = C.statement_tier, C.same_statement


def tier_2b(b, h):
    tier, detail = ORIG_TIER(b, h)
    return ("T?", "") if tier == "T4" else (tier, detail)


def tier_2a(b, h):
    return ("T?", "") if isinstance(b.get("t"), NotRecorded) else ORIG_TIER(b, h)


def same_2a(b, h):
    # Only the pairing of deprecated names reaches this at 2a: no statement is T4 there.
    return b["k"] == h["k"] if isinstance(b.get("t"), NotRecorded) else ORIG_SAME(b, h)


def recordings():
    for line in (FIX / "index.tsv").read_text().splitlines()[1:]:
        label, _sha, date, *_ = line.split("\t")
        if (FIX / f"{label}.base.jsonl").exists():
            yield label, FIX / label, date
    for line in (CS / "index.tsv").read_text().splitlines()[1:]:
        label, _pr, _sha, _base, date, *_ = line.split("\t")
        yield label, CS / label / label, date


def load(prefix: Path, side: str, step: str):
    decls, mods = C.load(f"{prefix}.{side}.jsonl")
    if step == "all":
        sem = Path(f"{prefix}.{side}.sem.jsonl")
        if sem.exists():
            C.attach_sem(decls, sem)
        return decls, mods
    for r in decls.values():
        r.pop("s", None)
        r["v"] = 0
        if step == "2a":
            r["t"] = NotRecorded()
            for k in ("te", "nu", "uo"):
                r.pop(k, None)
    return decls, mods


def run(prefix: Path, date: str, step: str) -> C.Delta:
    b, bm = load(prefix, "base", step)
    h, hm = load(prefix, "head", step)
    C.statement_tier = {"2a": tier_2a, "2b": tier_2b}.get(step, ORIG_TIER)
    C.same_statement = same_2a if step == "2a" else ORIG_SAME
    try:
        delta = C.compare(b, h, bm, hm, C.parse_date(date))
    finally:
        C.statement_tier, C.same_statement = ORIG_TIER, ORIG_SAME
    if step == "2a":
        for it in delta.items.get("removed", []):
            if it.warn.startswith("instance removed"):
                it.warn = ""
    return delta


def flagged(delta: C.Delta) -> dict:
    return {it.name: (c, it.warn) for c, its in delta.items.items() for it in its if it.warn}


def checks(warn: str) -> list[str]:
    """The checks one warning reports, with names and dates elided."""
    out = []
    for part in re.split(r"; also |; (?=no longer `protected`)", warn):
        part = re.sub(r"`[^`]*`|\b[\w.']+\.[\w.']+\b|\b\S+'+(?=\W)", "X", part)
        part = re.sub(r"\[[^\]]*\]", "[…]", part)
        part = re.sub(r"(translation|alias renamed to|carried over to) \S+", r"\1 X", part)
        out.append(part.split(" so code")[0].split(", which no")[0][:70])
    return out


def main(argv: list[str]) -> None:
    # Per check: 2a's flags; how many of those names every field flags; of those, for this check.
    by_check = defaultdict(lambda: [0, 0, 0])
    totals = [0, 0, 0, 0, 0]  # flags with every field, at 2b, at 2a; 2a's misses; 2a's extras
    print(f"{'':15} {'every field':>11} {'2b':>4} {'2a':>4}   missed by 2b, 2a   flagged only at 2b, 2a")
    for label, prefix, date in recordings():
        full, f2b, f2a = (flagged(run(prefix, date, s)) for s in ("all", "2b", "2a"))
        miss = [sorted(set(full) - set(f)) for f in (f2b, f2a)]
        only = [sorted(set(f) - set(full)) for f in (f2b, f2a)]
        print(f"{label:15} {len(full):11} {len(f2b):4} {len(f2a):4}   {len(miss[0]):6} {len(miss[1]):3}"
              f"   {len(only[0]):12} {len(only[1]):3}")
        for n in sorted(set().union(*miss, *only)):
            mark = "".join(m if n in f else "-" for m, f in (("F", full), ("b", f2b), ("a", f2a)))
            c, w = full.get(n) or f2b.get(n) or f2a.get(n)
            print(f"    {mark} {n}: [{c}] {w[:100]}")
        totals = [x + len(y) for x, y in zip(totals, (full, f2b, f2a, miss[1], only[1]))]
        for n, (c, w) in f2a.items():
            for k in checks(w):
                row = by_check[(c, k)]
                row[0] += 1
                row[1] += n in full
                row[2] += n in full and k in checks(full[n][1])
    print(f"{'total':15} {totals[0]:11} {totals[1]:4} {totals[2]:4}   2a misses {totals[3]}, "
          f"flags {totals[4]} that every field does not")
    if "--checks" in argv:
        print("\n2a's flags by check: flags, also flagged with every field, of those for this check")
        for (c, k), (n, also, same) in sorted(by_check.items(), key=lambda kv: -kv[1][0]):
            print(f"{n:4} {also:4} {same:4}  [{c}] {k}")


if __name__ == "__main__":
    main(sys.argv[1:])
