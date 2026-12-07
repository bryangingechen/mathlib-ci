#!/usr/bin/env python3
"""PROTOTYPE: prune a pair of dumps to the rows their comparison reads, and check that it
still says the same.

  pruneDumps.py SRC DEST [--date YYYY-MM-DD]

SRC and DEST are prefixes: SRC.base.jsonl and SRC.head.jsonl are read, with
SRC.{base,head}.sem.jsonl when they exist, and the pruned files are written under DEST with
the same suffixes.

A dump holds every declaration in the modules a PR touches, and most of those are identical
on both sides. A rename like #45536 touches 174 modules: 16 MB of dumps, of which the
comparison reads about a tenth. A row is kept when

* its name is on one side only, or its fingerprint or `semhash` row differs between the sides,
  apart from where it is (`compareApi.LOCATION_FIELDS`): an edit above a declaration moves
  its line, and that alone is not a reason to keep it;
* a kept row names it as its deprecation target, its alias target or its translation (`x`);
* it is a translation of a kept row (`compareApi.translation_partners`);
* the pair has `semhash` rows, none of the rows above has one, and it is the first declaration
  by name with one on both sides: without any, the pruned pair would read as compared without
  proofs (`compareApi.compare`, `proofs_compared`), as #47077's, where no row differs, did.

Every module row is kept. A kept row is written exactly as read.

The full pair and the pruned pair are then compared, and must classify identically: the same
JSON delta apart from the declaration counts, the same Markdown, links included, and the same
text report
apart from its first two lines, which name the files and count their rows. Otherwise
nothing is written and the exit status is 1. The check holds for the current
`compareApi.py`: if the comparator starts reading rows that are identical on both sides,
re-record from the full dumps.
"""
from __future__ import annotations

import argparse
import contextlib
import io
import json
import sys
import types
from pathlib import Path

from compareApi import (attach_sem, compare, dedup_verdict, headline, load, parse_date, report,
                        to_json, without_location)
from renderDelta import Links, render_markdown

SIDES = ("base", "head")


def paths(prefix: str | Path) -> dict[str, Path]:
    """The files of a recorded pair, by suffix: `base`, `head`, and `base.sem` / `head.sem`
    when both exist."""
    prefix = str(prefix)
    out = {s: Path(f"{prefix}.{s}.jsonl") for s in SIDES}
    sem = {f"{s}.sem": Path(f"{prefix}.{s}.sem.jsonl") for s in SIDES}
    if all(p.exists() for p in sem.values()):
        out |= sem
    return out


def read_rows(path: Path) -> list[tuple[str, str, dict]]:
    """(key, raw line, parsed row) for each line; the key is the declaration name, or
    `mod:` and the module name for a module row."""
    rows = []
    with open(path) as fh:
        for line in fh:
            if line.strip():
                r = json.loads(line)
                rows.append(("mod:" + r["mod"] if "mod" in r else r["n"], line, r))
    return rows


def keep_set(files: dict[str, list[tuple[str, str, dict]]]) -> set[str]:
    """The keys of the rows to keep, by the rules in the module docstring."""
    by = {suffix: {k: r for k, _, r in rows} for suffix, rows in files.items()}
    base, head = by["base"], by["head"]
    bsem, hsem = by.get("base.sem", {}), by.get("head.sem", {})
    keep = {k for k in base.keys() | head.keys()
            if k.startswith("mod:") or k not in base or k not in head
            or without_location(base[k]) != without_location(head[k])
            or bsem.get(k) != hsem.get(k)}
    refs = set()
    for side in (base, head):
        for k in keep:
            r = side.get(k) or {}
            refs |= {(r.get("dep") or {}).get("to"), (r.get("al") or {}).get("of"), r.get("x")}
        refs |= {k for k, r in side.items() if r.get("x") in keep}
    keep |= refs - {None}
    if (bsem or hsem) and not any(k in bsem or k in hsem for k in keep):
        both = sorted(base.keys() & head.keys() & bsem.keys() & hsem.keys())
        keep |= set(both[:1])
    return keep


def prune(src: str | Path) -> dict[str, list[str]]:
    """The pruned lines of each file of the pair at `src`, by suffix."""
    files = {suffix: read_rows(p) for suffix, p in paths(src).items()}
    keep = keep_set(files)
    return {suffix: [line for k, line, _ in rows if k in keep] for suffix, rows in files.items()}


def outputs(files: dict[str, Path], date) -> tuple[dict, str, list[str]]:
    """What the comparison of a pair says: its JSON delta without the declaration counts, its
    Markdown, and its text report without the two lines naming the files."""
    base, bmods = load(files["base"])
    head, hmods = load(files["head"])
    if "base.sem" in files:
        attach_sem(base, files["base.sem"])
        attach_sem(head, files["head.sem"])
    delta = compare(base, head, bmods, hmods, date)
    js = to_json(delta, None)
    js.pop("declarations")
    # With links, which read rows' lines and the module rows: a pruning must keep those too.
    links = Links.for_pr("o/r", 1, "0" * 40, "1" * 40)
    md = render_markdown(delta, headline(delta), "0" * 40, links)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        report(delta, types.SimpleNamespace(base="", head="", verbose=True))
        dedup_verdict(delta)
    return js, md, buf.getvalue().splitlines()[2:]


def write(pruned: dict[str, list[str]], dest: str | Path) -> dict[str, Path]:
    out = {}
    for suffix, lines in pruned.items():
        p = Path(f"{dest}.{suffix}.jsonl")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("".join(lines))
        out[suffix] = p
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="pruneDumps.py", description=__doc__.strip().splitlines()[0])
    ap.add_argument("src")
    ap.add_argument("dest")
    ap.add_argument("--date", type=parse_date, help="the PR's date, as given to compareApi.py")
    args = ap.parse_args(argv)
    full = paths(args.src)
    pruned = prune(args.src)
    tmp = Path(f"{args.dest}.pruning")
    candidate = write(pruned, tmp)
    try:
        same = outputs(full, args.date) == outputs(candidate, args.date)
        if not same:
            print(f"pruneDumps: the pruned pair classifies differently from {args.src}; "
                  "nothing written", file=sys.stderr)
            return 1
        written = write(pruned, args.dest)
    finally:
        for p in candidate.values():
            p.unlink(missing_ok=True)
    for suffix, p in written.items():
        before = full[suffix].stat().st_size
        print(f"{p}: {len(pruned[suffix])} rows, {p.stat().st_size:,} of {before:,} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
