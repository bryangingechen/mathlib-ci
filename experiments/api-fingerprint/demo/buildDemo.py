#!/usr/bin/env python3
"""Build the side-by-side demo page from the recorded fixtures.

    buildDemo.py OUT.html

For every fixture in `data/fixtures/index.tsv` that has dumps, the page shows the
`#### Declarations diff (Lean)` section twice: as mathlib's PR-summary comment renders it
today (by `scripts/pr_summary/declsDiff.py`, from the same two dumps' names), and as
`renderDelta.py` renders it. Both are Markdown; `template.html` renders them in the browser.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
REPO = ROOT.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(REPO / "scripts" / "pr_summary"))

import declsDiff  # noqa: E402  (the script mathlib's CI runs today)

from compareApi import load  # noqa: E402

FIX = ROOT / "data" / "fixtures"
PR_URL = "https://github.com/leanprover-community/mathlib4/pull/{}"


def today(label: str, sha: str) -> str:
    """Today's section, from the names alone."""
    base, _ = load(FIX / f"{label}.base.jsonl")
    head, _ = load(FIX / f"{label}.head.jsonl")
    diff = declsDiff.compute_diff(set(base), set(head))
    plus = sum(s == "+" for s, _ in diff)
    return declsDiff.render_override(plus, len(diff) - plus, diff, sha, with_heading=True)


def main(out: str) -> None:
    rows = []
    lines = (FIX / "index.tsv").read_text().splitlines()[1:]
    for ln in lines:
        label, sha, date, toolchain, title, note = ln.split("\t")
        if not (FIX / f"{label}.json").exists():
            continue
        delta = json.loads((FIX / f"{label}.json").read_text())
        classes = delta["classes"]
        rows.append({
            "pr": label,
            "url": PR_URL.format(label),
            "title": title.rsplit(" (#", 1)[0],
            "note": note,
            "date": date,
            "sha": sha,
            "toolchain": toolchain,
            "shape": delta["shape"],
            "attention": sum(1 for its in classes.values() for it in its if it.get("warn")),
            "today": today(label, sha),
            "proposed": (FIX / f"{label}.md").read_text(),
        })
    page = (HERE / "template.html").read_text()
    blob = json.dumps(rows, ensure_ascii=False).replace("</", "<\\/")
    Path(out).write_text(page.replace("/*FIXTURES*/[]", blob))
    print(f"wrote {len(rows)} fixtures to {out}")


if __name__ == "__main__":
    main(sys.argv[1])
