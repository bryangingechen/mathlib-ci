#!/usr/bin/env python3
"""PROTOTYPE: how many "proofs changed" items lie in a declaration the PR's diff touches.

  proofsTouched.py [LABEL ...] [--mathlib4 DIR] [--list]

`proof` lists a theorem whose `semhash` proof hash `pf` moved while its statement held. `pf`
resolves each constant a proof cites by its content, so it also moves for a proof no line of
the PR touched. That proof might go through a definition whose value changed (#46064's
`MemLp`) or a lemma restated (#45097, #45526). Or it might elaborate differently after
attributes changed elsewhere (#44011, #45277). For each recording with proof changes, this
counts how many of them the PR's diff touches. That is the rule decided for the proof class
(`PLAN.md`, *Decisions*).

The diff is `git diff -U0 BASE HEAD -- Mathlib` in a mathlib4 clone that has both commits.
A fixture's base is its commit's parent. Hunks are read on the head side, and a pure
deletion touches the lines on both sides of it. A declaration's span is read from the
head's source, starting at the line of its name `l`, or of its source's for a generated
copy. It is read in three ways:

* `name`: down to the next line at column 0;
* `next`: down to the next line that starts a declaration, which is about what the gaps
  between consecutive `l`s of an unpruned dump would give;
* `above`: `name`, with the lines directly above the name at column 0, which are its
  attributes, its docstring and any `set_option … in`.

These spans are heuristics on mathlib's layout. CI will use the gaps between the head's
`l`s, which `next` estimates, since the recordings' dumps are pruned. `--list` prints the names `above` leaves out. Lean is not involved.
`FINDINGS.md`, *Proofs changed, and the PR's diff*, has the measurement of 2026-11-18.
"""
from __future__ import annotations

import argparse
import re
import subprocess
from functools import lru_cache
from pathlib import Path

import stepSplit as S
from compareApi import load

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"

DECL = re.compile(r"^(@\[.*\]\s*)?((private|protected|noncomputable|nonrec|partial|unsafe|"
                  r"scoped|local)\s+)*(theorem|lemma|def|instance|abbrev|structure|class|"
                  r"inductive|alias|example|opaque|axiom)\b")


def commits() -> dict[str, tuple[str, str]]:
    """label -> (base, head)."""
    out = {}
    for line in (DATA / "fixtures/index.tsv").read_text().splitlines()[1:]:
        label, sha, *_ = line.split("\t")
        out[label] = (sha + "^", sha)
    for line in (DATA / "case-studies/index.tsv").read_text().splitlines()[1:]:
        label, _pr, sha, base, *_ = line.split("\t")
        out[label] = (base, sha)
    return out


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                          check=True).stdout


def touched_lines(repo: Path, base: str, head: str) -> dict[str, set[int]]:
    """path -> the head's lines the diff touches."""
    out: dict[str, set[int]] = {}
    path = None
    for line in git(repo, "diff", "-U0", base, head, "--", "Mathlib").splitlines():
        if line.startswith("+++ "):
            path = line[6:] if line.startswith("+++ b/") else None
            if path:
                out.setdefault(path, set())
        elif line.startswith("@@") and path:
            m = re.match(r"@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@", line)
            c, n = int(m[1]), int(m[2] or 1)
            out[path].update(range(c, c + n) if n else (max(c, 1), c + 1))
    return out


@lru_cache(maxsize=None)
def source(repo: Path, head: str, path: str) -> tuple[str, ...]:
    return tuple(git(repo, "show", f"{head}:{path}").splitlines())


def span(lines: tuple[str, ...], l: int, how: str) -> range:
    """The 1-based lines of the declaration whose name is on line `l`."""
    i = l  # 0-based index of the line after the name's
    while i < len(lines):
        s = lines[i]
        if DECL.match(s) if how == "next" else (s and not s[0].isspace()):
            break
        i += 1
    j = l
    if how == "above":
        while j > 1 and lines[j - 2] and not lines[j - 2][0].isspace():
            j -= 1
    return range(j, i + 1)


HOWS = ("name", "next", "above")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("labels", nargs="*")
    ap.add_argument("--mathlib4", type=Path, default=HERE.parents[2] / "mathlib4",
                    help="a mathlib4 clone with every recording's commits "
                         "(default: ../mathlib4 from the repository root)")
    ap.add_argument("--list", action="store_true", help="print the names `above` leaves out")
    args = ap.parse_args()
    cs = commits()
    total = dict.fromkeys(("proofs", *HOWS), 0)
    print(f"{'recording':16} {'proofs':>6} " + " ".join(f"{h:>6}" for h in HOWS))
    for label, prefix, date in S.recordings():
        if args.labels and label not in args.labels:
            continue
        items = S.run(prefix, date, "all").items.get("proof", [])
        if not items:
            continue
        head_rows, _ = load(f"{prefix}.head.jsonl")
        base, head = cs[label]
        touched = touched_lines(args.mathlib4, base, head)
        kept = dict.fromkeys(HOWS, 0)
        left = []
        for it in items:
            r = head_rows[it.name]
            if r.get("g") and r.get("x") in head_rows:
                r = head_rows[r["x"]]
            path = r["m"].replace(".", "/") + ".lean"
            hit = touched.get(path, set())
            for how in HOWS:
                kept[how] += bool(hit & set(span(source(args.mathlib4, head, path), r["l"], how)))
            if not hit & set(span(source(args.mathlib4, head, path), r["l"], "above")):
                left.append(f"{it.name}  {path}:{r['l']}" + ("" if hit else "  (file untouched)"))
        total["proofs"] += len(items)
        for how in HOWS:
            total[how] += kept[how]
        print(f"{label:16} {len(items):6} " + " ".join(f"{kept[h]:6}" for h in HOWS))
        if args.list:
            for x in left:
                print(f"    {x}")
    print(f"{'total':16} {total['proofs']:6} " + " ".join(f"{total[h]:6}" for h in HOWS))


if __name__ == "__main__":
    main()
