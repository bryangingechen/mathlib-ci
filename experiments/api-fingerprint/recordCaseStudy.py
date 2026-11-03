#!/usr/bin/env python3
"""PROTOTYPE: record a `caseStudy.sh` run in `data/case-studies/`.

  recordCaseStudy.py RUNDIR LABEL

Copies the run's dumps into `data/case-studies/LABEL/`, pruned by `pruneDumps.py`, which
refuses if the pruned pair would classify any differently. Then it derives the report,
Markdown and JSON again from the pruned dumps, with `regenFixtures.sh`, so that what is
committed is exactly what the committed dumps produce. Only the declaration counts in the
report's first two lines and in the JSON are then of the pruned dumps.

Adds or replaces LABEL's row in `data/case-studies/index.tsv`, from `RUNDIR/LABEL.meta.json`.
Starts `LABEL/README.md`, the write-up, if there is none yet; an existing one is left alone.
"""
from __future__ import annotations

import argparse
import datetime
import json
import subprocess
import sys
from pathlib import Path

import pruneDumps

HERE = Path(__file__).resolve().parent
CASES = HERE / "data" / "case-studies"
COLUMNS = ["label", "pr", "sha", "base", "date", "toolchain", "title"]


def update_index(index: Path, meta: dict) -> None:
    """Add or replace the row for `meta["label"]`, keeping the rows in PR order."""
    rows = {}
    if index.exists():
        lines = index.read_text().splitlines()
        for line in lines[1:]:
            if line.strip():
                rows[line.split("\t", 1)[0]] = line
    clean = {k: " ".join(str(meta[k]).split()) for k in COLUMNS}  # no tabs or newlines
    rows[meta["label"]] = "\t".join(clean[k] for k in COLUMNS)
    order = sorted(rows, key=lambda label: (int(label) if label.isdigit() else float("inf"), label))
    index.write_text("\t".join(COLUMNS) + "\n" + "".join(rows[k] + "\n" for k in order))


def skeleton(meta: dict, delta: dict) -> str:
    """A write-up to fill in: the facts of the run, and the items to check."""
    label, short = meta["label"], meta["sha"][:12]
    flagged = [it for its in delta["classes"].values() for it in its if it.get("warn")]
    lines = [
        f"# Case study: #{meta['pr']}, {meta['title']}",
        "",
        "| | |",
        "|---|---|",
        f"| PR | [#{meta['pr']}]({meta['url']}), by {meta['author']}; "
        f"{meta['state'].lower()} when recorded on {datetime.date.today()} |",
        f"| head | `{short}` ({meta['date']}), "
        + ("chosen by hand" if meta["picked"] == "given" else f"the {meta['picked']}") + " |",
        f"| base | `{meta['base'][:12]}` ({meta['base_date']}), its merge base with master |",
        f"| toolchain | {meta['toolchain']} |",
        f"| run | {meta['seconds']} s with `caseStudy.sh {meta['pr']} WORKTREE OUTDIR"
        + ("" if meta["picked"] != "given" else f" {short}") + "`"
        + ("" if meta["semhash"] else ", without `semhash`") + " |",
        "",
        f"**Shape: {delta['shape']}.** {delta['headline']}",
        "",
        f"## Needs attention ({len(flagged)})",
        "",
        *[f"* `{it['name']}`: {it['warn']}" for it in flagged],
        "",
        "## What the flagged items are",
        "",
        f"_To be written. `showDecls.py {label}/{label} --flagged` shows each item's rows on both "
        "sides; check them against the source at both commits._",
        "",
        "## Files",
        "",
        f"* `{label}.{{base,head}}.jsonl`, `{label}.{{base,head}}.sem.jsonl`: the dumps, pruned "
        "to the rows the comparison reads (`pruneDumps.py`).",
        f"* `{label}.report.txt`, `{label}.md`, `{label}.json`: the comparison, derived from them "
        "by `regenFixtures.sh`.",
        "",
    ]
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="recordCaseStudy.py",
                                 description=__doc__.strip().splitlines()[0])
    ap.add_argument("rundir", type=Path)
    ap.add_argument("label")
    args = ap.parse_args(argv)
    meta = json.loads((args.rundir / f"{args.label}.meta.json").read_text())
    if meta.get("status"):
        print(f"recordCaseStudy: the run failed ({meta.get('result')}); nothing recorded",
              file=sys.stderr)
        return 1
    dest = CASES / args.label
    rc = pruneDumps.main([str(args.rundir / args.label), str(dest / args.label),
                          "--date", meta["date"]])
    if rc:
        return rc
    update_index(CASES / "index.tsv", meta)
    subprocess.run([str(HERE / "regenFixtures.sh"), args.label], check=True)
    readme = dest / "README.md"
    if not readme.exists():
        delta = json.loads((dest / f"{args.label}.json").read_text())
        readme.write_text(skeleton(meta, delta))
        print(f"{readme}: started")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
