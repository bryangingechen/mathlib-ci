"""The delta as rendering reads it: its JSON (`Delta.to_json`), and nothing else. Rendering
never sees the dumps, so what the delta does not carry, the output cannot show.

The delta's items come back as `core.delta.Item`s. An item's `children` are both the names it
carries (`made`) and the names of the items folded under it, by relation (`sub`).
"""

from __future__ import annotations

from dataclasses import dataclass

from ..core.delta import DELTA_SCHEMA, Covered, Finding, Item

# The severities that put an item in the warning box.
FLAGGED = ("warn", "error")


class DeltaError(ValueError):
    """The delta cannot be rendered."""


@dataclass(frozen=True)
class ClassView:
    key: str
    title: str
    component: str | None
    style: str
    count: tuple[str, str]


def _item(d: dict) -> Item:
    fs = [Finding(f["code"], {k: v for k, v in f.items() if k not in ("code", "severity")},
                  f.get("severity", "")) for f in d.get("findings", [])]
    return Item(d["cls"], d["name"], dict(d.get("data", {})), fs, list(d.get("refs", [])),
                {k: list(v) for k, v in d.get("children", {}).items()}, d.get("under"),
                d.get("fold"), d.get("by", ""), bool(d.get("module")))


def flagged(it: Item) -> list[Finding]:
    return [f for f in it.findings if f.severity in FLAGGED]


class View:
    def __init__(self, d: dict):
        schema = d.get("schema")
        if type(schema) is not int or not 1 <= schema <= DELTA_SCHEMA:
            raise DeltaError(f"its schema is not one this renderer reads (1 to {DELTA_SCHEMA})")
        try:
            self.fields = frozenset(d["fields"])
            self.coverage = [Covered(c["what"], c["compared"], c.get("api", True))
                             for c in d.get("coverage", [])]
            self.shape: list[str] = list(d["shape"])
            self.counts: dict = d["counts"]
            self.classes = {k: ClassView(k, c["title"], c["component"], c["style"],
                                         tuple(c.get("count", ("", ""))))
                            for k, c in d["classes"].items()}
            self.items = [_item(x) for x in d["items"]]
        except (KeyError, TypeError) as e:
            raise DeltaError(f"it lacks or misshapes {e}") from None
        self.dropped: dict = d.get("dropped", {})
        ctx = d.get("context", {})
        self.locations: dict[str, dict] = ctx.get("locations", {})
        self.modules: dict[str, dict] = ctx.get("modules", {})
        self.renamed: dict[str, str] = ctx.get("renamed", {})

    def listed(self, cls: str) -> list[Item]:
        """A class's items, less those folded under another."""
        return [it for it in self.items if it.cls == cls and it.under is None]

    def flagged(self) -> list[Item]:
        """The items with a finding to warn of, in the order of their classes. A folded item is
        among them: a warning is never folded away."""
        return [it for it in self.items if flagged(it)]

    def compared(self, what: str) -> bool:
        return any(c.what == what and c.compared for c in self.coverage)

    def whole_api(self) -> bool:
        """Whether every part of the API in the coverage was compared."""
        return all(c.compared for c in self.coverage if c.api)

    def module_of(self, name: str) -> str:
        """Where a declaration is listed: where it is now, or where it was if it is gone."""
        return (self.locations.get(name) or {}).get("m") or ""
