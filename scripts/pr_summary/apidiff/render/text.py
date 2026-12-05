"""The text format, for a terminal: every class in full, one item a line, with no links. Noise
is cut to `NOISE_SHOWN` items a class unless `everything` is asked for."""

from __future__ import annotations

from . import phrasebook as P
from .view import View, flagged

NOISE_SHOWN = 10


def _children(rel: str, names: list[str]) -> str:
    if rel == "sub":
        return f"  (+{len(names)} under it)"
    if rel == "made":
        return f"  (+{len(names)} names Lean made for it, in the JSON)"
    return f"  (+{len(names)} {rel})"


def render_text(view: View, everything: bool = False) -> str:
    c = view.counts
    out = [f"base: {c['base']} declarations; head: {c['head']} "
           f"(+{c['added']} new, −{c['removed']} removed)",
           f"Shape: {P.shape_label(view.shape, view.whole_api())}. {P.headline(view)}"]
    for side, files in view.dropped.items():
        for f in files:
            out.append(f"Left out of the {side}: {f['file']}, since {f['why']}.")
    warns = view.flagged()
    if warns:
        out += ["", f"NEEDS ATTENTION: {len(warns)}"]
        out += [f"    !! {it.name}: {P.flags(it)}" for it in warns]
    noise = []
    for cls in view.classes.values():
        items = view.listed(cls.key)
        if not items:
            continue
        if cls.style == "noise":
            noise.append((cls, items))
            continue
        out += ["", f"{cls.title}: {len(items)}"]
        out += [_line(it) for it in items]
    if noise:
        out += ["", "Not counted as changes:"]
        for cls, items in noise:
            shown = items if everything else items[:NOISE_SHOWN]
            out += [f"{cls.title}: {len(items)}", *(_line(it) for it in shown)]
            if len(items) > len(shown):
                out.append(f"    … and {len(items) - len(shown)} more (--all to list them)")
    return "\n".join(out) + "\n"


def _line(it) -> str:
    note = P.note(it)
    s = f"    {it.name}" + (f"  [{note}]" if note else "")
    if flagged(it):
        s += f"  !! {P.flags(it)}"
    for rel, names in it.children.items():
        s += _children(rel, names)
    return s
