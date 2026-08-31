#!/usr/bin/env python3
"""Turn a directory of compareApi reports into one row per commit."""
from __future__ import annotations
import re, sys
from pathlib import Path

FIELDS = [
    ("removed",   r"REMOVED with no counterpart: (\d+)"),
    ("added",     r"ADDED with no counterpart: (\d+)"),
    ("renamed",   r"renamed \(matched by type hash\): (\d+)"),
    ("T2",        r"T2 statement differs, pretty-prints the same: (\d+)"),
    ("T3",        r"T3 statement differs by a binder permutation: (\d+)"),
    ("T4",        r"T4 statement really changed: (\d+)"),
    ("val",       r"value changed \(non-theorems\): (\d+)"),
    ("attrs",     r"attributes changed: (\d+)"),
    ("doc_lost",  r"docstring LOST: (\d+)"),
    ("doc_reword", r"docstring reworded: (\d+)"),
    ("to_gen",    r"hand-written -> attribute-generated: (\d+)"),
    ("to_hand",   r"attribute-generated -> hand-written: (\d+)"),
]

def parse(path: Path) -> dict:
    t = path.read_text()
    row = {"sha": path.name.split(".")[0]}
    for key, pat in FIELDS:
        m = re.search(pat, t)
        row[key] = int(m.group(1)) if m else -1
    m = re.search(r"^base .*: (\d+) declarations", t, re.M)
    row["decls"] = int(m.group(1)) if m else -1
    row["verdict"] = "pass" if "VERDICT: pure de-duplication" in t else "fail"
    return row

rows = sorted((parse(p) for p in Path(sys.argv[1]).glob("*.report.txt")), key=lambda r: r["sha"])
cols = ["sha", "verdict", "decls"] + [k for k, _ in FIELDS]
print("\t".join(cols))
for r in rows:
    print("\t".join(str(r[c]) for c in cols))
