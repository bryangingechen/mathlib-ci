"""The delta: what analysis finds, and all that rendering reads.

* An **item** is one difference, in one class: a declaration or a module, with structured
  `data` that depends on the class, `findings`, and the names it refers to. It holds no
  sentence; the phrasebook writes those (`render/phrasebook.py`).
* A **finding** is a fact worth a reviewer's look, as a code with data. The profile's policy
  gives it a severity once analysis is done (`policy.py`).
* A **link** goes from a base name to a head name, with a kind (`same` for a name on both
  sides). Explain makes links; Compare runs on them.
* An item **folded** under another (`under`, with the relation in `fold`) is listed with it,
  not in its class: a sub-declaration under its declaration, a translation under its source.
* The **coverage** says, for each thing the profile says a headline can vouch for, whether it
  was compared (`policy.Coverage`).
* The **context** is what the comment needs about where things are (`engine.context`).

Every link and item names the step that made it (`by`), so explaining a name is a lookup.
Rendering reads the delta as JSON (`to_json`), and nothing else (`render/view.py`).
"""

from __future__ import annotations

from dataclasses import dataclass, field

# The delta's format, versioned as the dump's is: a renderer reads every version up to its own.
DELTA_SCHEMA = 1


@dataclass
class Finding:
    code: str
    data: dict = field(default_factory=dict)
    severity: str = ""  # from the profile's policy, at the end


@dataclass
class Item:
    cls: str
    name: str
    data: dict = field(default_factory=dict)
    findings: list[Finding] = field(default_factory=list)
    refs: list[str] = field(default_factory=list)
    # Names with no item of their own that go with this one: `made`, what Lean made for a type
    # whose kind changed.
    children: dict[str, list[str]] = field(default_factory=dict)
    # Folded: the name of the item this one is listed under, and by which relation.
    under: str | None = None
    fold: str | None = None
    by: str = ""
    module: bool = False  # the item is a module

    def find(self, code: str, **data) -> Finding:
        f = Finding(code, data)
        self.findings.append(f)
        return f


@dataclass
class Link:
    kind: str
    base: str
    head: str
    by: str
    module: bool = False
    data: dict = field(default_factory=dict)
    # The item the link's own class gives it (`deprecated`, `renamed`, …), which comparers add
    # findings to. A `same` link has none: its comparers add items of their own.
    item: Item | None = None


@dataclass
class ClassInfo:
    """What rendering needs of a class: its heading and count words for the fields compared,
    its shape component (None for noise, listed but never shaping the PR), and its section
    style."""

    title: str
    component: str | None
    style: str
    count: tuple[str, str] = ("", "")


@dataclass(frozen=True)
class Covered:
    """One entry of the profile's `[coverage]`, and whether it was compared (`policy.py`)."""

    what: str
    compared: bool
    api: bool = True


@dataclass
class Delta:
    fields: frozenset[str]
    counts: dict
    classes: dict[str, ClassInfo]  # every class with an item, in the order to list them
    items: list[Item]
    links: list[Link]
    shape: list[str]  # the components present, in order
    coverage: list[Covered]  # what a headline can vouch for, in the profile's order
    dropped: dict[str, list[tuple[str, str]]]  # side -> files left out, with the reason
    context: dict     # what the comment needs about where things are (`engine.context`)
    _under: dict | None = field(default=None, repr=False)

    def listed(self, cls: str) -> list[Item]:
        """A class's items, less those folded under another."""
        return [it for it in self.items if it.cls == cls and it.under is None]

    def under(self, item: Item) -> dict[str, list[Item]]:
        """What is folded under an item, by relation. The delta is complete once made, so the
        index is built once."""
        if self._under is None:
            self._under = {}
            for it in self.items:
                if it.under is not None:
                    by_rel = self._under.setdefault((it.under, it.module), {})
                    by_rel.setdefault(it.fold or "", []).append(it)
        return self._under.get((item.name, item.module), {})

    def findings(self, *severities: str) -> list[tuple[Item, Finding]]:
        return [(it, f) for it in self.items for f in it.findings if f.severity in severities]

    def to_json(self) -> dict:
        def item(it: Item) -> dict:
            out = {"cls": it.cls, "name": it.name}
            if it.module:
                out["module"] = True
            if it.data:
                out["data"] = it.data
            if it.findings:
                out["findings"] = [{"code": f.code, "severity": f.severity, **f.data}
                                   for f in it.findings]
            if it.refs:
                out["refs"] = it.refs
            children = dict(it.children)
            for rel, its in self.under(it).items():
                children[rel] = [c.name for c in its]
            if children:
                out["children"] = children
            if it.under is not None:
                out["under"] = it.under
                out["fold"] = it.fold
            out["by"] = it.by
            return out

        return {
            "schema": DELTA_SCHEMA,
            "fields": sorted(self.fields),
            "coverage": [{"what": c.what, "compared": c.compared}
                         | ({} if c.api else {"api": False}) for c in self.coverage],
            "shape": self.shape,
            "counts": self.counts,
            "dropped": {side: [{"file": f, "why": w} for f, w in d]
                        for side, d in self.dropped.items() if d},
            "classes": {k: {"title": c.title, "component": c.component, "style": c.style}
                        | ({"count": list(c.count)} if c.component else {})
                        for k, c in self.classes.items()},
            "links": [{"kind": l.kind, "base": l.base, "head": l.head, "by": l.by}
                      | ({"module": True} if l.module else {}) | ({"data": l.data} if l.data else {})
                      for l in self.links if l.kind != "same"],
            "items": [item(it) for it in self.items],
            "context": self.context,
        }
