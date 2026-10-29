"""PROTOTYPE: render a classified API delta (see `compareApi.compare`) as the Markdown body of
the `#### Declarations diff (Lean)` section of mathlib's PR-summary comment.

It keeps what that section shows today -- the stamp and the `+N` / `−M` counts from
`scripts/pr_summary/declsDiff.py` -- and adds three things above the name lists: a one-line
*shape*, a box listing the changes that need a reviewer whatever the shape, and the lists
grouped by class instead of one sorted `+`/`-` run.

Everything that came from Lean source -- names, pretty-printed statements, deprecation
messages -- is untrusted text in a comment that a bot later re-parses, so it goes through
`code` or `esc`, never straight into the Markdown.
"""
from __future__ import annotations

import re

from compareApi import CLASSES, Delta, Item

MAX_ITEMS_PER_CLASS = 40
MAX_STATEMENT_DIFFS = 10
NOISE = [c for c, (_, comp) in CLASSES.items() if comp is None]

# `declsDiff.py`'s guard: every region marker ends in `-->`, so escaping the closer defeats
# any attempt to forge one. Applied to the finished body.
_COMMENT_CLOSER, _COMMENT_CLOSER_ESCAPE = "-->", r"--\>"


def esc(text: str, limit: int = 160) -> str:
    """Plain text from Lean source, made inert: one line, no HTML, bounded length."""
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) > limit:
        text = text[: limit - 1] + "…"
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def code(name: str) -> str:
    """An inline code span that no backtick inside `name` can close early."""
    name = re.sub(r"\s", " ", name)
    run = max((len(m) for m in re.findall(r"`+", name)), default=0)
    fence = "`" * (run + 1)
    pad = " " if run else ""
    return f"{fence}{pad}{name}{pad}{fence}"


def fenced(lines: list[str], lang: str = "") -> list[str]:
    """A fenced block whose fence is longer than any backtick run in its content."""
    run = max((len(m) for ln in lines for m in re.findall(r"`+", ln)), default=0)
    fence = "`" * max(3, run + 1)
    return [fence + lang, *lines, fence]


def with_refs(text: str, refs: list[str]) -> str:
    """Escape `text`, then show the names it mentions as code."""
    out = esc(text)
    for r in refs:
        out = out.replace(esc(r, limit=10**6), code(r), 1)
    return out


def line(it: Item, delta: Delta, show_warn: bool = False) -> str:
    s = f"* {code(it.name)}"
    note = it.warn if show_warn else it.note
    if note:
        s += " — " + with_refs(note, it.refs)
    folded = delta.folded.get(it.name)
    if folded:
        s += f" _(and {len(folded)} declaration{'s' * (len(folded) != 1)} under it)_"
    return s


def statement_diff(delta: Delta, it: Item) -> list[str]:
    b, h = delta.base.get(it.name, {}).get("s"), delta.head.get(it.name, {}).get("s")
    if not b or not h:
        return []
    body = ["- " + ln for ln in b.splitlines()] + ["+ " + ln for ln in h.splitlines()]
    return ["", *fenced(body, "diff"), ""]


def moves_section(title: str, items: list[Item], delta: Delta) -> list[str]:
    """Moves grouped by source and destination module: a split moves dozens of declarations
    between the same two files, and one line per declaration buries that."""
    groups: dict[tuple[str, str], list[str]] = {}
    for it in items:
        groups.setdefault((delta.base[it.name]["m"], delta.head[it.name]["m"]), []).append(it.name)
    out = [f"<details><summary>{title} ({len(items)})</summary>", ""]
    for (src, dst), names in sorted(groups.items(), key=lambda g: -len(g[1])):
        out.append(f"* {code(src)} → {code(dst)}: {len(names)} declaration{'s' * (len(names) != 1)}")
        shown = names[:MAX_ITEMS_PER_CLASS]
        out.append("  " + ", ".join(code(n) for n in shown)
                   + (f", _…and {len(names) - len(shown)} more_" if len(names) > len(shown) else ""))
    return out + ["", "</details>", ""]


def section(title: str, items: list[Item], delta: Delta, open_: bool = False,
            diffs: bool = False) -> list[str]:
    out = [f"<details{' open' if open_ else ''}><summary>{title} ({len(items)})</summary>", ""]
    for i, it in enumerate(items[:MAX_ITEMS_PER_CLASS]):
        out.append(line(it, delta))
        if diffs and i < MAX_STATEMENT_DIFFS:
            out += statement_diff(delta, it)
    if len(items) > MAX_ITEMS_PER_CLASS:
        out.append(f"* _…and {len(items) - MAX_ITEMS_PER_CLASS} more_")
    return out + ["", "</details>", ""]


def shape_label(shape: str) -> str:
    """`mixed: a + b` reads as `mixed (a + b)` after the `Shape:` prefix."""
    return f"mixed ({shape[len('mixed: '):]})" if shape.startswith("mixed: ") else shape


def render_markdown(delta: Delta, headline: str, sha: str | None) -> str:
    short = sha[:7] if sha else None
    plus = len(set(delta.head) - set(delta.base))
    minus = len(set(delta.base) - set(delta.head))
    out = [
        "#### Declarations diff (Lean)",
        "",
        "> ✅ **Lean-aware diff** — post-build, computed from the Lean environment"
        + (f" (commit `{short}`)." if short else "."),
        "",
        f"**Shape: {shape_label(delta.shape())}.** {esc(headline, limit=600)}",
        "",
        f"* **+{plus}** new declarations",
        f"* **−{minus}** removed declarations",
        "",
    ]
    warns = delta.warnings()
    if warns:
        n = len(warns)
        out += ["> [!WARNING]",
                f"> **{n} change{'s' * (n != 1)} need{'s' * (n == 1)} a reviewer's attention**",
                ">"]
        out += ["> " + line(it, delta, show_warn=True) for _, it in warns[:MAX_ITEMS_PER_CLASS]]
        if n > MAX_ITEMS_PER_CLASS:
            out.append(f"> * _…and {n - MAX_ITEMS_PER_CLASS} more_")
        out.append("")
    for cls, (title, comp) in CLASSES.items():
        items = delta.items.get(cls, [])
        if not items or comp is None:
            continue
        diffs = cls == "statement" or (cls == "deprecated" and any(it.tier == "T4" for it in items))
        shown = items
        if cls == "deprecated" and diffs:
            # Lead with the ones whose statement changed, so their diffs are not capped away.
            shown = sorted(items, key=lambda it: it.tier != "T4")
        if cls == "moved":
            out += moves_section(title, items, delta)
            continue
        out += section(title, shown, delta, open_=cls in ("statement",), diffs=diffs)
    noise = [(c, delta.items[c]) for c in NOISE if delta.items.get(c)]
    if noise:
        total = sum(len(its) for _, its in noise)
        out += [f"<details><summary>Not counted as changes ({total})</summary>", ""]
        for c, its in noise:
            out.append(f"**{CLASSES[c][0]}** ({len(its)})")
            out.append("")
            out += [line(it, delta) for it in its[:MAX_ITEMS_PER_CLASS]]
            if len(its) > MAX_ITEMS_PER_CLASS:
                out.append(f"* _…and {len(its) - MAX_ITEMS_PER_CLASS} more_")
            out.append("")
        out += ["</details>", ""]
    return "\n".join(out).replace(_COMMENT_CLOSER, _COMMENT_CLOSER_ESCAPE)
