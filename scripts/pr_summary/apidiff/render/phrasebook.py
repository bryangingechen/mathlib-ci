"""Every sentence the output says, written from a class's data and a finding's code and data.
Analysis writes none (`core/delta.py`).

`note(item)` is what follows an item's name in its class's list. A class with no sentences of
its own gets a plain default from its data, until it has them. The words are the plain text of
the dumps' own strings: the Markdown format escapes them, and puts names in code spans
(`markdown.py`).
"""

from __future__ import annotations

from collections.abc import Callable

from ..core.delta import Item

KIND_WORDS = {"ax": "an axiom", "def": "a definition", "thm": "a theorem",
              "opaq": "an opaque definition", "quot": "a quotient primitive",
              "ind": "an inductive type", "ctor": "a constructor", "rec": "a recursor"}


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
