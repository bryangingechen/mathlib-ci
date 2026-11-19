"""Section styles, for the Markdown format: how a class's items are laid out. Each class names
its style (`Feature.cls`), and the delta carries it.

* `list`, the default: the items, grouped by module when they span several, flagged ones and
  those with something to say first (`lead`).
* `by-module-pair`: moves, grouped by the modules they move between. An item of this style
  has `from` and `to` in its data.
* `noise`: collected under "Not counted as changes", at the end.

A decoration is what an item's line says of its children (`DECORATIONS`).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from ..core.delta import Item
from . import phrasebook as P
from .links import Sources
from .inline import code, linked, with_refs
from .view import ClassView, View, flagged

# Notes and warnings name up to three declarations, so they get more room than a single
# name, but stay bounded: a deprecation message can end up in a note.
NOTE_LIMIT = 320


@dataclass(frozen=True)
class Layout:
    """The layout limits: the profile's `[render]`."""

    max_items: int = 40       # items listed per class, and in the warning box
    max_diffs: int = 10       # statement diffs in all
    max_linked: int = 30_000  # characters in a section with a link on every name

    @classmethod
    def from_profile(cls, render: dict) -> Layout:
        return cls(int(render.get("max-items-per-class", cls.max_items)),
                   int(render.get("max-statement-diffs", cls.max_diffs)),
                   int(render.get("max-linked-section", cls.max_linked)))


def _under(names: list[str]) -> str:
    k = len(names)
    return f" _(and {k} declaration{'s' * (k != 1)} under it)_"


# What an item's line says of its children, by relation, in this order. A relation not named
# here is not shown in the comment: `made`, what Lean made for a type whose kind changed.
DECORATIONS: list[tuple[str, Callable[[list[str]], str]]] = [
    ("sub", _under),
]


def routine(it: Item) -> bool:
    """A plain rename's deprecation, with nothing of its own to say (deprecations' `routine`
    flag): listed after every other item of its class, so that the cap never hides one that
    says more."""
    return bool(it.data.get("routine")) and not flagged(it)


def lead(it: Item) -> tuple[bool, bool]:
    """Where an item goes in its class: flagged ones first, then those with something to say,
    then the routine ones, each in the order given."""
    return (not flagged(it), routine(it))


def more_in_modules(k: int, mods: int) -> str:
    return f"_…and {k} more in {mods} other module{'s' * (mods != 1)}_"


class Page:
    """One rendering of the delta: what every section reads."""

    def __init__(self, view: View, layout: Layout, loc: Sources | None):
        self.view, self.layout, self.loc = view, layout, loc

    def line(self, it: Item, show_flags: bool = False, with_note: bool = True,
             linked_: bool = True) -> str:
        """One item. `show_flags`: what the warning box says of it, in place of its note.
        `with_note` false: the note is said once above the item, for every item under it.
        `linked_` false: no link, and nothing said of its file."""
        loc = self.loc if linked_ else None
        url = (loc.module(it.name) if it.module else loc.decl(it.name)) if loc else None
        s = f"* {linked(code(it.name), url)}"
        note = P.flags(it) if show_flags else P.note(it) if with_note else ""
        if note:
            s += " — " + with_refs(note, it.refs, limit=NOTE_LIMIT)
        for rel, deco in DECORATIONS:
            if it.children.get(rel):
                s += deco(it.children[rel])
        if loc and not it.module and loc.unchanged(it.name):
            s += " _(in a file this PR does not change)_"
        return s

    def module_link(self, mod: str) -> str:
        return linked(code(mod), self.loc.module(mod) if self.loc else None)

    def by_module(self, items: list[Item]) -> list[tuple[str, list[Item]]]:
        """Items grouped by module, each group in the order given. The modules holding flagged
        items lead, then those holding items with something to say (`lead`), then the rest,
        each in the order of their names."""
        groups: dict[str, list[Item]] = {}
        for it in items:
            groups.setdefault(self.view.module_of(it.name), []).append(it)
        return sorted(groups.items(), key=lambda g: (min(map(lead, g[1])), g[0]))

    def listing(self, out: list[str], items: list[Item], room: int, indent: str,
                emit: Callable[[Item, str], None]) -> int:
        """At most `room` of `items`, in the order given, grouped by module when they span
        more than one, and when only modules are linked, so that every module gets its link.
        Modules themselves are not grouped. Returns how many were shown."""
        groups = [] if items and items[0].module else self.by_module(items)
        if not (len(groups) > 1 or (groups and self.loc and not self.loc.per_decl)):
            for it in items[:room]:
                emit(it, indent)
            if len(items) > room:
                out.append(f"{indent}* _…and {len(items) - room} more_")
            return min(room, len(items))
        left = room
        for i, (mod, its) in enumerate(groups):
            if not left:
                out.append(f"{indent}* " + more_in_modules(sum(len(g) for _, g in groups[i:]),
                                                           len(groups) - i))
                break
            out.append(f"{indent}* {self.module_link(mod)} ({len(its)})")
            for it in its[:left]:
                emit(it, indent + "  ")
            if len(its) > left:
                out.append(f"{indent}  * _…and {len(its) - left} more_")
            left -= min(left, len(its))
        return room - left


def section(page: Page, c: ClassView, items: list[Item]) -> list[str]:
    """The `list` style: at most `max_items` of the class's items in all (`Page.listing`),
    flagged ones and those with something to say first (`lead`)."""
    out = [f"<details><summary>{c.title} ({len(items)})</summary>", ""]

    def emit(it: Item, indent: str) -> None:
        out.append(indent + page.line(it))

    page.listing(out, sorted(items, key=lead), page.layout.max_items, "", emit)
    return out + ["", "</details>", ""]


def moves_section(page: Page, c: ClassView, items: list[Item]) -> list[str]:
    """The `by-module-pair` style: moves grouped by source and destination module. A split
    moves dozens of declarations between the same two files, and one line per declaration
    buries that."""
    groups: dict[tuple[str, str], list[str]] = {}
    for it in items:
        groups.setdefault((it.data["from"], it.data["to"]), []).append(it.name)
    loc = page.loc
    name = (lambda n: linked(code(n), loc.decl(n))) if loc else code
    out = [f"<details><summary>{c.title} ({len(items)})</summary>", ""]
    cap = page.layout.max_items
    for (src, dst), names in sorted(groups.items(), key=lambda g: -len(g[1])):
        n = len(names)
        out.append(f"* {page.module_link(src)} → {page.module_link(dst)}: "
                   f"{n} declaration{'s' * (n != 1)}")
        shown = names[:cap]
        out.append("  " + ", ".join(name(n) for n in shown)
                   + (f", _…and {len(names) - len(shown)} more_" if len(names) > len(shown)
                      else ""))
    return out + ["", "</details>", ""]


def noise_section(page: Page, noise: list[tuple[ClassView, list[Item]]]) -> list[str]:
    """The `noise` style: every such class under one heading, unlinked."""
    cap = page.layout.max_items
    total = sum(len(its) for _, its in noise)
    out = [f"<details><summary>Not counted as changes ({total})</summary>", ""]
    for c, its in noise:
        out += [f"**{c.title}** ({len(its)})", ""]
        out += [page.line(it, linked_=False) for it in its[:cap]]
        if len(its) > cap:
            out.append(f"* _…and {len(its) - cap} more_")
        out.append("")
    return out + ["</details>", ""]


STYLES: dict[str, Callable[[Page, ClassView, list[Item]], list[str]]] = {
    "list": section,
    "by-module-pair": moves_section,
}
