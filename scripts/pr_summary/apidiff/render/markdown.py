"""The Markdown format: the body of the `#### Declarations diff (Lean)` section of mathlib's
PR-summary comment.

It keeps what that section shows today, the stamp and the `+N` / `−M` counts from
`declsDiff.py`, and adds above the name lists a one-line *shape* with its headline, a box
listing the changes that need a reviewer whatever the shape, and the lists grouped by class.
Each class's section is laid out by its style (`styles.py`).

Everything that came from Lean source goes through `inline.py`.
"""

from __future__ import annotations

from . import phrasebook as P
from .inline import COMMENT_CLOSER, COMMENT_CLOSER_ESCAPE, esc
from .links import Links, Sources
from .styles import STYLES, Layout, Page, noise_section, section
from .view import View


def render_markdown(view: View, sha: str | None = None, links: Links | None = None,
                    layout=None) -> str:
    """The section's body. With `links`, every name links to its line and every module to its
    file, or, past the layout's `max_linked`, only the modules do, and the names in the
    warning box: those are the ones a reviewer must open, and the box is capped, so they cost
    at most `max_items` links."""
    layout = layout or Layout()
    if links is None:
        return _render(view, sha, layout, None)
    every = Sources(view, links)
    out = _render(view, sha, layout, every)
    if len(out) > layout.max_linked:
        out = _render(view, sha, layout, Sources(view, links, per_decl=False), warn_loc=every)
    return out


def _render(view: View, sha: str | None, layout, loc: Sources | None,
            warn_loc: Sources | None = None) -> str:
    """`warn_loc`: the links of the warning box, where they are not `loc`'s."""
    page = Page(view, layout, loc)
    short = sha[:7] if sha else None
    out = [
        "#### Declarations diff (Lean)",
        "",
        "> ✅ **Lean-aware diff** — post-build, computed from the Lean environment"
        + (f" (commit `{short}`)." if short else "."),
        "",
        f"**Shape: {P.shape_label(view.shape, view.whole_api())}.** {esc(P.headline(view), limit=600)}",
        "",
        f"* **+{view.counts['added']}** new declarations",
        f"* **−{view.counts['removed']}** removed declarations",
        "",
    ]
    warns = view.flagged()
    if warns:
        n, cap = len(warns), layout.max_items
        box = Page(view, layout, warn_loc or loc)
        out += ["> [!WARNING]",
                f"> **{n} change{'s' * (n != 1)} need{'s' * (n == 1)} a reviewer's attention**",
                ">"]
        out += ["> " + box.line(it, show_flags=True) for it in warns[:cap]]
        if n > cap:
            out.append(f"> * _…and {n - cap} more_")
        out.append("")
    noise = []
    for c in view.classes.values():
        items = view.listed(c.key)
        if not items:
            continue
        if c.style == "noise":
            noise.append((c, items))
            continue
        out += STYLES.get(c.style, section)(page, c, items)
    if noise:
        out += noise_section(page, noise)
    return "\n".join(out).replace(COMMENT_CLOSER, COMMENT_CLOSER_ESCAPE)
