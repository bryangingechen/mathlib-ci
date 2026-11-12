#!/usr/bin/env python3
"""PROTOTYPE: rebuild recordings' dumps from a re-dump (`redump.sh`), after a dumper change.

  rebuildDumps.py NEWDIR [--copy F,G,…] [--write] [LABEL …]

NEWDIR holds the re-dump, LABEL.{base,head}.jsonl. Each LABEL is a fixture (`data/fixtures/`)
or a case study (`data/case-studies/LABEL/`); with none, every recording NEWDIR has both sides
of. For each:

* Every recorded row must be in the re-dump, and the same in every field but the ones named
  by --copy: those are the fields the dumper change was meant to move. The count of rows each
  copied field moved in is printed.
* The rows kept are the recorded ones, and any others the comparison now reads
  (`pruneDumps.keep_set` over the re-dump and the recorded `semhash` rows). A case study stays
  a fixed point of pruning, so a row it no longer reads is dropped; a fixture is a full dump,
  so it keeps every recorded row.
* The full re-dump and the rebuilt pair, each with the recorded `semhash` rows, must classify
  identically (`pruneDumps.outputs`).

With --write, a recording that passes both checks has its dumps replaced by the rebuilt ones.
`semhash` is not run again: its files keep the recorded rows, less any a case study no longer
reads. Work files go under NEWDIR/rebuild/LABEL. The exit status is 1 if any recording failed.
Then run `regenFixtures.sh`.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

FP = Path(__file__).resolve().parent
sys.path.insert(0, str(FP))
from compareApi import parse_date  # noqa: E402
from pruneDumps import keep_set, outputs, read_rows  # noqa: E402

SIDES = ("base", "head")
DATA = FP / "data"


def index(path: Path) -> dict[str, dict[str, str]]:
    lines = path.read_text().splitlines()
    cols = lines[0].split("\t")
    return {r["label"]: r for r in (dict(zip(cols, ln.split("\t"))) for ln in lines[1:] if ln)}


def recordings(data: Path = DATA) -> dict[str, tuple[Path, str]]:
    """Every recording's prefix and date, by label."""
    fx, cs = data / "fixtures", data / "case-studies"
    out = {k: (fx / k, r["date"]) for k, r in index(fx / "index.tsv").items()}
    out |= {k: (cs / k / k, r["date"]) for k, r in index(cs / "index.tsv").items()}
    return out


def rebuild(label: str, prefix: Path, date: str, newdir: Path, copy: set[str],
            write: bool) -> bool:
    """Check one recording against its re-dump, print a line saying how it went, and write
    the rebuilt dumps if asked and it passed."""
    tmp = newdir / "rebuild" / label
    tmp.mkdir(parents=True, exist_ok=True)
    rec = {s: read_rows(Path(f"{prefix}.{s}.jsonl")) for s in SIDES}
    sem = {s: Path(f"{prefix}.{s}.sem.jsonl") for s in SIDES}
    has_sem = all(p.exists() for p in sem.values())

    full = {}
    for s in SIDES:
        (tmp / f"full.{s}.jsonl").write_text((newdir / f"{label}.{s}.jsonl").read_text())
        full[s] = read_rows(tmp / f"full.{s}.jsonl")
        if has_sem:
            (tmp / f"full.{s}.sem.jsonl").write_text(sem[s].read_text())
            full[f"{s}.sem"] = read_rows(sem[s])

    # Every recorded row is in the re-dump, the same apart from the copied fields.
    bad, moved = [], {}
    for s in SIDES:
        by = {k: r for k, _, r in full[s]}
        for k, _, r in rec[s]:
            n = by.get(k)
            if n is None:
                bad.append(f"{s} {k}: not in the re-dump")
                continue
            for f in sorted(set(r) | set(n)):
                if r.get(f) != n.get(f):
                    if f in copy:
                        moved[f] = moved.get(f, 0) + 1
                    else:
                        bad.append(f"{s} {k}: {f} differs")

    kept_before = {k for s in SIDES for k, _, _ in rec[s]}
    case = "case-studies" in prefix.parts
    keep = keep_set(full) if case else kept_before | keep_set(full)
    present = {k for s in SIDES for k, _, _ in full[s]}
    added = sorted((keep & present) - kept_before - {k for k in keep if k.startswith("mod:")})
    for suffix, rows in full.items():
        (tmp / f"rebuilt.{suffix}.jsonl").write_text("".join(ln for k, ln, _ in rows if k in keep))

    def files(p: str) -> dict[str, Path]:
        return {s: tmp / f"{p}.{s}.jsonl" for s in full}
    same = outputs(files("full"), parse_date(date)) == outputs(files("rebuilt"), parse_date(date))
    sizes = {s: (len(rec[s]), sum(1 for k, _, _ in full[s] if k in keep)) for s in SIDES}
    dropped = sorted(kept_before - keep)
    print(f"{label}: rows {sizes['base'][0]}→{sizes['base'][1]} / {sizes['head'][0]}→"
          f"{sizes['head'][1]}; moved {moved or 'none'}; {len(added)} names added"
          + (f" ({', '.join(added[:4])}{'…' if len(added) > 4 else ''})" if added else "")
          + f"; {len(dropped)} dropped" + (f" ({', '.join(dropped[:3])}…)" if dropped else "")
          + ("" if same else "; CLASSIFIES DIFFERENTLY"))
    for b in bad[:10]:
        print("  BAD", b)
    if bad or not same:
        return False
    if write:
        for suffix in full:
            Path(f"{prefix}.{suffix}.jsonl").write_text(
                (tmp / f"rebuilt.{suffix}.jsonl").read_text())
    return True


def main(argv: list[str] | None = None, data: Path = DATA) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    copy: set[str] = set()
    if "--copy" in args:
        i = args.index("--copy")
        copy = set(args[i + 1].split(","))
        del args[i:i + 2]
    write = "--write" in args
    args = [a for a in args if a != "--write"]
    if not args:
        print(__doc__.split("\n\n")[1])
        return 2
    newdir, labels = Path(args[0]), args[1:]
    recs = recordings(data)
    if not labels:
        labels = [k for k in recs
                  if all((newdir / f"{k}.{s}.jsonl").exists() for s in SIDES)]
    ok = True
    for label in labels:
        if label not in recs:
            print(f"{label}: no index row")
            ok = False
            continue
        prefix, date = recs[label]
        ok &= rebuild(label, prefix, date, newdir, copy, write)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
