#!/usr/bin/env python3
"""Build the side-by-side demo page from the recorded fixtures.

    buildDemo.py OUT.html

For every fixture in `data/fixtures/index.tsv` that has dumps, the page shows the
`#### Declarations diff (Lean)` section twice: as mathlib's PR-summary comment renders it
today (by `scripts/pr_summary/declsDiff.py`, from the same two dumps' names), and as
`renderDelta.py` renders it. Both are Markdown; `template.html` renders them in the browser.

It also re-runs the comparison with only the fields each rollout step provides
(`CI_INTEGRATION.md`, *Rollout*), and lists the steps that change the section.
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

from compareApi import attach_sem, compare, headline, load, parse_date  # noqa: E402
from renderDelta import Links, render_markdown  # noqa: E402

FIX = ROOT / "data" / "fixtures"
PR_URL = "https://github.com/leanprover-community/mathlib4/pull/{}"


def at_step(label: str, sha: str, date: str, step: int):
    """The delta and section with only the fields rollout step `step` provides: step 2 has
    every field but `s`, step 3 adds `s`, step 4 adds `semhash`'s file (`DESIGN.md`, *Fields*)."""
    base, bmods = load(FIX / f"{label}.base.jsonl")
    head, hmods = load(FIX / f"{label}.head.jsonl")
    if step < 3:
        for r in (*base.values(), *head.values()):
            r.pop("s", None)
    if step >= 4 and (FIX / f"{label}.base.sem.jsonl").exists():
        attach_sem(base, FIX / f"{label}.base.sem.jsonl")
        attach_sem(head, FIX / f"{label}.head.sem.jsonl")
    delta = compare(base, head, bmods, hmods, parse_date(date))
    # Linked into the commit's page, as `regenFixtures.sh` links a fixture.
    links = Links.for_commit("leanprover-community/mathlib4", sha)
    return delta, render_markdown(delta, headline(delta), sha, links)


def plural(k: int, noun: str) -> str:
    return f"{k} {noun}{'' if k == 1 else 's'}"


def what_step_adds(before, after, step: int) -> str:
    """What the section gains from `step`, which changed it, as a phrase: "for 3 proof changes"."""
    n = lambda d, c: len(d.items.get(c, []))  # noqa: E731
    parts = []
    if step == 3 and n(after, "statement"):
        parts.append("for " + plural(n(after, "statement"), "statement change"))
    if step == 3 and n(after, "permuted"):
        parts.append("for " + plural(n(after, "permuted"), "binder permutation"))
    if step == 3 and n(after, "reordered"):
        parts.append("for " + plural(n(after, "reordered"), "argument reordering"))
    if n(after, "proof") > n(before, "proof"):
        parts.append("for " + plural(n(after, "proof") - n(before, "proof"), "proof change"))
    if n(after, "value") < n(before, "value"):
        k = n(before, "value") - n(after, "value")
        parts.append(f"to clear {plural(k, 'definition-body change')} caused by renamed dependencies")
    return " and ".join(parts) or "for other details"


def steps_used(label: str, sha: str, date: str, recorded: str) -> list[dict]:
    """The rollout steps this fixture's section draws on. Step 2 is the first visible one."""
    runs = {s: at_step(label, sha, date, s) for s in (2, 3, 4)}
    if runs[4][1] != recorded:
        sys.exit(f"{label}: {label}.md differs from a fresh comparison; re-record it")
    used = [{"step": 2, "why": ""}]
    for s in (3, 4):
        if runs[s][1] != runs[s - 1][1]:
            used.append({"step": s, "why": what_step_adds(runs[s - 1][0], runs[s][0], s)})
    return used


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
        proposed = (FIX / f"{label}.md").read_text()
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
            "steps": steps_used(label, sha, date, proposed),
            "today": today(label, sha),
            "proposed": proposed,
        })
    # By the last rollout step each section needs, then by how many steps it uses; stable, so
    # `index.tsv`'s order holds within a step.
    rows.sort(key=lambda r: (max(s["step"] for s in r["steps"]), len(r["steps"])))
    page = (HERE / "template.html").read_text()
    blob = json.dumps(rows, ensure_ascii=False).replace("</", "<\\/")
    Path(out).write_text(page.replace("/*FIXTURES*/[]", blob))
    print(f"wrote {len(rows)} fixtures to {out}")


if __name__ == "__main__":
    main(sys.argv[1])
