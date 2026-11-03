#!/usr/bin/env python3
"""PROTOTYPE: show declarations on both sides of a recorded pair of dumps.

  showDecls.py PREFIX NAME...                 the rows for each NAME, base and head
  showDecls.py PREFIX --flagged [--date D]    every item that needs attention, with the rows
                                              for its name and for the names it refers to

PREFIX names the pair as `pruneDumps.py` does: PREFIX.base.jsonl and PREFIX.head.jsonl, with
the `semhash` files when they exist. For example `data/case-studies/45536/45536`.

This is for checking a flagged item against the source: what each side recorded under the
name, what a deprecation points to, what a translation came from. One line per side:

    base  thm  Analysis.Normed.Group.Basic  t=82338992 st=12008324  x=nnnorm_prod_le generated
          ∀ {ι : Type u_3} … ‖∑ a ∈ s, f a‖₊ ≤ ∑ a ∈ s, ‖f a‖₊

`t` and `st` are the first eight digits of the type hash and of `semhash`'s rename-invariant
statement hash. The second line is the pretty-printed type, cut at --width characters.
"""
from __future__ import annotations

import argparse
import sys

from compareApi import attach_sem, compare, load, parse_date
from pruneDumps import paths


def describe(r: dict) -> str:
    bits = [f"t={str(r['t'])[:8]}"]
    st = (r.get("sem") or {}).get("st")
    if st is not None:
        bits[0] += f" st={str(st)[:8]}"
    if r.get("dep"):
        d = r["dep"]
        bits.append(f"deprecated {d.get('since') or '(no date)'} → {d.get('to') or '—'}")
    if r.get("al"):
        bits.append(f"alias({r['al']['k']}) of {r['al']['of']}")
    if r.get("x"):
        bits.append(f"x={r['x']}")
    if r.get("g"):
        bits.append("generated")
    if r.get("p"):
        bits.append("protected")
    if r.get("rs"):
        bits.append("reserved")
    if r.get("a"):
        bits.append("attrs=" + ",".join(r["a"]))
    if r.get("d") is not None:
        bits.append("doc")
    return "  ".join(bits)


def show(name: str, base: dict, head: dict, width: int, out=sys.stdout) -> None:
    print(name, file=out)
    for side, decls in (("base", base), ("head", head)):
        r = decls.get(name)
        if r is None:
            print(f"  {side}  —", file=out)
            continue
        print(f"  {side}  {r['k']:<4} {r['m'].removeprefix('Mathlib.')}  {describe(r)}", file=out)
        s = " ".join((r.get("s") or "").split())
        if s:
            print(f"        {s if len(s) <= width else s[:width - 1] + '…'}", file=out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="showDecls.py", description=__doc__.strip().splitlines()[0])
    ap.add_argument("prefix")
    ap.add_argument("names", nargs="*")
    ap.add_argument("--flagged", action="store_true",
                    help="show every item that needs attention, and what it refers to")
    ap.add_argument("--date", type=parse_date, help="the PR's date, for the `since` checks")
    ap.add_argument("--width", type=int, default=200)
    args = ap.parse_args(argv)
    if not args.names and not args.flagged:
        ap.error("give NAMEs, or --flagged")
    files = paths(args.prefix)
    base, bmods = load(files["base"])
    head, hmods = load(files["head"])
    if "base.sem" in files:
        attach_sem(base, files["base.sem"])
        attach_sem(head, files["head.sem"])
    for n in args.names:
        show(n, base, head, args.width)
        print()
    if args.flagged:
        delta = compare(base, head, bmods, hmods, args.date)
        for cls, it in delta.warnings():
            print(f"!! [{cls}] {it.name}: {it.warn}")
            for n in [it.name, *it.refs]:
                if n in base or n in head:
                    show(n, base, head, args.width)
            print()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
