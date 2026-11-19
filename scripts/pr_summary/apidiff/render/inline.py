"""Markdown's inline pieces, for text from Lean source: `esc` for plain text, `code` for a
name, `fenced` for a block, and `with_refs` for a sentence that names declarations.

Everything that came from Lean source (names, statements, deprecation messages) is untrusted
text in a comment that a bot later re-parses, so it goes through these, never straight into
the Markdown.
"""

from __future__ import annotations

import re

# `declsDiff.py`'s guard: every region marker ends in `-->`, so escaping the closer defeats
# any attempt to forge one. Applied to the finished body.
COMMENT_CLOSER, COMMENT_CLOSER_ESCAPE = "-->", r"--\>"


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


def with_refs(text: str, refs: list[str], limit: int = 160) -> str:
    """Escape `text`, then show the names it mentions as code. A name matches only whole,
    so `nnNorm_map` is not found inside `LinearIsometry.nnNorm_map`, and only its first
    occurrence, so a declaration named `new` leaves the word in "(new name)" alone."""
    out = esc(text, limit)
    by_text = {esc(r, limit=10**6): r for r in refs if r}
    if not by_text:
        return out
    alts = "|".join(re.escape(t) for t in sorted(by_text, key=len, reverse=True))
    pat = re.compile(rf"(?<![\w.'`])(?:{alts})(?![\w'`])")
    seen: set[str] = set()

    def first(m: re.Match) -> str:
        t = m.group(0)
        if t in seen:
            return t
        seen.add(t)
        return code(by_text[t])

    return pat.sub(first, out)


def linked(text: str, url: str | None) -> str:
    return f"[{text}]({url})" if url else text
