"""A feature: the unit of the analysis's code. It declares its fields and classes, and
registers steps in the engine's phases (`engine.py`, which lists them in order).

Every step names the fields it needs, and is skipped unless both dumps are compared on all of
them. It also names the facts it reads and writes: a fact is what one step leaves for a later
one, and the engine checks, when it loads the features, that each is written before it is
read. The order between features is the order of the phases, and of the slots in Explain;
within those, it is the profile's order of features, then the order of registration.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

from .fields import Field

# Explain's slots, in order. Only claimers take names from the pool, and only here.
SLOTS = ("aux", "deprecations", "pairing", "leftovers")

# The phases with steps, in order (`engine.analyse`).
PHASES = ("prepare", "explain", "compare", "rollup", "annotate", "fold", "summarise")


@dataclass(frozen=True)
class Cls:
    key: str
    title: str
    # The shape component its items make; None for noise, listed and never shaping the PR.
    component: str | None
    # Where it is listed: lower first. Today's order of classes (#101's `CLASSES`), times 10,
    # so that each feature places its own classes without naming the others'.
    rank: int
    # How the headline counts its items: one, and more than one. Noise is never counted.
    count: tuple[str, str] = ("", "")
    # How rendering lays out its section (`render/styles.py`).
    style: str = "list"
    # Fuller words, used when every field named is compared: "removed or renamed without
    # deprecation" says what a name was not, which needs `dep` and `rs`. The fields, the
    # title, and the count words.
    fuller: tuple[tuple[str, ...], str, tuple[str, str]] | None = None

    def words(self, fields: frozenset[str]) -> tuple[str, tuple[str, str]]:
        """The title and count words for the fields compared."""
        if self.fuller and all(f in fields for f in self.fuller[0]):
            return self.fuller[1], self.fuller[2]
        return self.title, self.count


@dataclass(frozen=True)
class Step:
    feature: str
    name: str
    phase: str
    fn: Callable
    needs: tuple[str, ...] = ()
    reads: tuple[str, ...] = ()
    writes: tuple[str, ...] = ()
    slot: str | None = None             # explain
    links: frozenset[str] = frozenset()  # compare: the kinds of link it runs on
    fields: tuple[str, ...] = ()         # compare: the fields it compares
    modules: bool = False                # compare: on module links rather than declarations

    @property
    def qualname(self) -> str:
        return f"{self.feature}.{self.name}"


@dataclass
class Feature:
    name: str
    depends: tuple[str, ...] = ()
    fields: list[Field] = field(default_factory=list)
    classes: dict[str, Cls] = field(default_factory=dict)
    components: dict[str, int] = field(default_factory=dict)  # name -> rank, as for classes
    steps: list[Step] = field(default_factory=list)

    def field(self, key: str, version: int, empty, check, **kw) -> None:
        self.fields.append(Field(key, version, empty, check, self.name, **kw))

    def cls(self, key: str, title: str, component: str | None, rank: int, **kw) -> None:
        self.classes[key] = Cls(key, title, component, rank, **kw)

    def component(self, name: str, rank: int) -> None:
        self.components[name] = rank

    def _step(self, phase: str, needs=(), reads=(), writes=(), **kw):
        def register(fn: Callable) -> Callable:
            self.steps.append(Step(self.name, fn.__name__, phase, fn, tuple(needs),
                                   tuple(reads), tuple(writes), **kw))
            return fn
        return register

    def prepare(self, **kw):
        """`fn(run)`, once the names are split into removed, added and kept."""
        return self._step("prepare", **kw)

    def claimer(self, slot: str, **kw):
        """`fn(run)`, in an Explain slot: claims names from the pool, and makes links and
        items."""
        assert slot in SLOTS, slot
        return self._step("explain", slot=slot, **kw)

    def comparer(self, *fields: str, links=("same",), modules=False, needs=None, **kw):
        """`fn(link, out)`, on each link of the kinds named. On a `same` link it runs only where
        the rows differ outside the location fields; there it adds items of its own classes
        (`out.emit`), and on another kind it adds findings to the link's item (`out.find`)."""
        return self._step("compare", needs=fields if needs is None else needs,
                          links=frozenset(links), fields=fields, modules=modules, **kw)

    def rollup(self, **kw):
        """`fn(run)`, once every link is compared: items made from other items."""
        return self._step("rollup", **kw)

    def annotate(self, **kw):
        """`fn(run)`: adds findings and data to items that exist."""
        return self._step("annotate", **kw)

    def folder(self, **kw):
        """`fn(run)`: regroups items, after the relations have folded theirs."""
        return self._step("fold", **kw)

    def summary(self, **kw):
        """`fn(run) -> list[str]`: the coverage the step could not vouch for although its
        fields were compared, by the names in the profile's `[coverage]`: "statements", when a
        statement whose hash differs could not be placed."""
        return self._step("summarise", **kw)
