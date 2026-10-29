#!/usr/bin/env python3
"""Turn a directory of compareApi reports into one row per commit (or per fixture label)."""
from __future__ import annotations
import re, sys
from pathlib import Path

# Each field lists its heading in the current report first, then in the phase-1 report that
# `data/sweep-433/` was recorded with. A field the report does not mention counts as 0.
FIELDS = [
    ("removed",   [r"removed without deprecation: (\d+)", r"REMOVED with no counterpart: (\d+)"]),
    ("added",     [r"new declarations: (\d+)", r"ADDED with no counterpart: (\d+)"]),
    ("renamed",   [r"renamed without a deprecated alias: (\d+)",
                   r"renamed \(matched by type hash\): (\d+)"]),
    ("T2",        [r"T2 statement differs, pretty-prints the same: (\d+)"]),
    ("T3",        [r"T3 statement differs by a binder permutation: (\d+)"]),
    ("T4",        [r"T4 statement really changed: (\d+)"]),
    ("val",       [r"definition bodies changed: (\d+)", r"value changed \(non-theorems\): (\d+)"]),
    ("attrs",     [r"attributes changed: (\d+)"]),
    ("doc",       [r"docstrings changed: (\d+)", r"docstring reworded: (\d+)"]),
    ("to_gen",    [r"hand-written -> attribute-generated: (\d+)"]),
    ("to_hand",   [r"attribute-generated -> hand-written: (\d+)"]),
    ("deprecated", [r"newly deprecated: (\d+)"]),
    ("dep_removed", [r"removed, were deprecated: (\d+)"]),
    ("attention", [r"NEEDS ATTENTION: (\d+)"]),
]

def parse(path: Path) -> dict:
    t = path.read_text()
    row = {"sha": path.name.split(".")[0]}
    for key, pats in FIELDS:
        m = next((m for p in pats if (m := re.search(p, t))), None)
        row[key] = int(m.group(1)) if m else 0
    m = re.search(r"^base .*: (\d+) declarations", t, re.M)
    row["decls"] = int(m.group(1)) if m else -1
    row["verdict"] = "pass" if "VERDICT: pure de-duplication" in t else "fail"
    m = re.search(r"^SHAPE: (.*)$", t, re.M)
    row["shape"] = m.group(1) if m else "-"
    return row

rows = sorted((parse(p) for p in Path(sys.argv[1]).glob("*.report.txt")), key=lambda r: r["sha"])
cols = ["sha", "shape", "verdict", "decls"] + [k for k, _ in FIELDS]
print("\t".join(cols))
for r in rows:
    print("\t".join(str(r[c]) for c in cols))
