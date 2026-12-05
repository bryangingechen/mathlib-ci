"""Every sentence the output says, written from a class's data and a finding's code and data.
Analysis writes none (`core/delta.py`).

* `note(item)` is what follows an item's name in its class's list. A class with no sentences of
  its own gets a plain default from its data, until it has them.
* `flags(item)` is what the warning box says of an item, from its findings.
* `headline(view)` is the one sentence under the shape.

The words are the plain text of the dumps' own strings: the Markdown format escapes them, and
puts names in code spans (`markdown.py`).
"""

from __future__ import annotations

from collections.abc import Callable

from ..core.delta import Finding, Item
from .view import View, flagged

KIND_WORDS = {"ax": "an axiom", "def": "a definition", "thm": "a theorem",
              "opaq": "an opaque definition", "quot": "a quotient primitive",
              "ind": "an inductive type", "ctor": "a constructor", "rec": "a recursor"}


def and_list(xs: list[str]) -> str:
    """`a`, `a and b`, `a, b and c`."""
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]


def or_list(xs: list[str]) -> str:
    """`a`, `a or b`, `a, b or c`."""
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " or " + xs[-1]


def plural(k: int, one: str, many: str | None = None) -> str:
    return f"{k} {one if k == 1 else many or one + 's'}"


# ------------------------------------------------------------------------- notes


def _kind(k: str | None) -> str:
    return KIND_WORDS.get(k, k or "")


def _aux(d: dict) -> str:
    if d.get("change") == "moved":
        return f"realised in {d['to']} (was {d['from']})"
    return d.get("change", "")


NOTES: dict[str, Callable[[dict], str]] = {
    "removed": lambda d: "",
    "added": lambda d: "",
    "mod-removed": lambda d: "",
    "mod-added": lambda d: "",
    "mod-split": lambda d: f"receives {d['moved_in']} moved declarations",
    "moved": lambda d: f"{d['from']} → {d['to']}",
    "kind": lambda d: f"was {_kind(d['from'])}, now {_kind(d['to'])}",
    "aux": _aux,
}


def default_note(d: dict) -> str:
    """For a class with no sentences yet: its data, as `key value` pairs."""
    return "; ".join(f"{k} {v}" for k, v in d.items())


def note(it: Item) -> str:
    return NOTES.get(it.cls, default_note)(it.data)


# ---------------------------------------------------------------------- findings

FINDINGS: dict[str, Callable[[dict], str]] = {}


def finding(f: Finding) -> str:
    """A finding's sentence; for a code with none yet, the code and its data."""
    fn = FINDINGS.get(f.code)
    return fn(f.data) if fn else " ".join([f.code, *(f"{k} {v}" for k, v in f.data.items())])


def flags(it: Item) -> str:
    """What the warning box says of an item."""
    return "; ".join(finding(f) for f in flagged(it))


# ---------------------------------------------------------------------- headline


def shape_label(shape: list[str], whole_api: bool) -> str:
    """The shape, after `Shape:`: "additions", or "mixed (removals + additions)". With no change,
    "no API change" where every part of the API was compared (`whole_api`), and "no change
    found" where not, since the headline then says what was compared."""
    if not shape:
        return "no API change" if whole_api else "no change found"
    return shape[0] if len(shape) == 1 else f"mixed ({' + '.join(shape)})"


def coverage(view: View, api: bool = True) -> str:
    """What a headline saying that nothing else changed cannot vouch for: " (statements and
    definition bodies are not compared)", or, where fewer things were compared than not,
    " (only names, modules and kinds are compared)" (the user, 2026-11-19). `api` false: the
    headline says that no API changed, so it also vouches for what is not API."""
    entries = [c for c in view.coverage if c.api or not api]
    compared = [c.what for c in entries if c.compared]
    missing = [c.what for c in entries if not c.compared]
    if not missing:
        return ""
    if compared and len(missing) > len(compared):
        return f" (only {and_list(compared)} are compared)"
    return f" ({and_list(missing)} are not compared)"


# What a headline of no API change lists as unchanged, after "declaration", where compared:
# coverage name -> the word.
UNCHANGED_WORDS = {"statements": "statement", "attributes": "attribute",
                   "docstrings": "docstring"}


def _no_change(view: View) -> str:
    what = or_list(["declaration", *(w for c, w in UNCHANGED_WORDS.items() if view.compared(c))])
    either = ", and no proof term either" if view.compared("theorem proofs") else ""
    return f"No {what} changed{either}{coverage(view, api=False)}."


def _additions(view: View) -> str:
    n = len(view.listed("added"))
    return f"{plural(n, 'new declaration')}; nothing existing changed{coverage(view)}."


def _moves(view: View) -> str:
    n = len(view.listed("moved"))
    return (f"{plural(n, 'declaration')} moved between modules, otherwise unchanged"
            f"{coverage(view)}.")


# Shapes of one component with a sentence of their own; any other is counted, class by class.
SHAPES: dict[str, Callable[[View], str]] = {
    "additions": _additions,
    "moves": _moves,
}


def headline(view: View) -> str:
    """One sentence for the shape. Where it says that nothing else changed, it says what was
    not compared, or what was (`coverage`)."""
    if not view.shape:
        return _no_change(view)
    if len(view.shape) == 1 and view.shape[0] in SHAPES:
        return SHAPES[view.shape[0]](view)
    counts = [f"{len(its)} {c.count[len(its) != 1]}"
              for c in view.classes.values() if c.component and (its := view.listed(c.key))]
    return "; ".join(counts) + "."
