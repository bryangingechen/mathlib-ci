"""The engine: two dumps in, a delta out, in phases (`ARCHITECTURE.md`, *The phases*).

1. **Prepare.** Split the names into removed, added and kept, for declarations and modules;
   link every kept name `same`. Removed and added names make the *pool*. Then the features'
   prepare steps.
2. **Explain.** Claimers run slot by slot (`feature.SLOTS`). A claimer that explains a name
   takes it from the pool, and makes links and items. What is left at the end is gone or new:
   the `leftovers` slot lists it.
3. **Compare.** Each comparer runs on the links of the kinds it names.
4. **Rollup.** Items made from other items, such as new modules from the moves into them.
5. **Annotate.** Findings and data added to items that exist.
6. **Fold.** Items regrouped under others.
7. **Summarise.** The counts, the shape, and the coverage: which of the profile's
   `[coverage]` were compared, less any a feature could not vouch for; then the profile's
   policy gives each finding a severity.

The engine runs names in sorted order and features in the profile's order, so the same dumps
always give the same delta. Analysis writes no sentence and reads no severity.
"""

from __future__ import annotations

import datetime
from collections import Counter, defaultdict
from collections.abc import Iterable

from .delta import ClassInfo, Covered, Delta, Item, Link
from .feature import PHASES, SLOTS, Feature, Step
from .fields import Field
from .reader import Dump, comparable, reduce_rows


class FeatureError(ValueError):
    """The features do not fit together."""


def _ordered(features: list[Feature]) -> list[Step]:
    """Every step, in the order it runs."""
    steps = [s for f in features for s in f.steps]
    out = []
    for phase in PHASES:
        here = [s for s in steps if s.phase == phase]
        if phase == "explain":
            here = [s for slot in SLOTS for s in here if s.slot == slot]
        out += here
    return out


def check_features(features: list[Feature]) -> dict[str, Field]:
    """Check that the features fit together, and return their fields by key."""
    names = [f.name for f in features]
    specs: dict[str, Field] = {}
    classes: dict[str, str] = {}
    for f in features:
        for d in f.depends:
            if d not in names[: names.index(f.name)]:
                raise FeatureError(f"{f.name} needs {d} loaded before it")
        for fl in f.fields:
            if fl.key in specs:
                raise FeatureError(f"{f.name} and {specs[fl.key].feature} both declare {fl.key}")
            specs[fl.key] = fl
        for c in f.classes:
            if c in classes:
                raise FeatureError(f"{f.name} and {classes[c]} both declare the class {c}")
            classes[c] = f.name
    written: set[str] = set()
    for s in _ordered(features):
        missing = [r for r in s.reads if r not in written]
        if missing:
            raise FeatureError(f"{s.qualname} reads {missing} before any step writes it")
        written |= set(s.writes)
    return specs


class Out:
    """What a comparer adds to, for one link."""

    def __init__(self, run: Run, link: Link):
        self.run, self.link = run, link

    def emit(self, cls: str, data: dict | None = None, refs: Iterable[str] = (),
             **kw) -> Item:
        name = self.link.head
        return self.run.item(cls, name, data=data, refs=refs, module=self.link.module, **kw)

    def find(self, code: str, **data) -> None:
        assert self.link.item is not None, "a `same` link has no item to add findings to"
        self.link.item.find(code, **data)


class Run:
    """One analysis: what the steps read and add to."""

    def __init__(self, base: Dump, head: Dump, fields: frozenset[str], features: list[Feature],
                 date: datetime.date | None = None, cutoff: datetime.date | None = None):
        self.base, self.head = base.decls, head.decls
        self.bmods, self.hmods = base.modules, head.modules
        self.fields = fields
        self.features = features
        self.date, self.cutoff = date, cutoff
        bn, hn = set(self.base), set(self.head)
        bm, hm = set(self.bmods), set(self.hmods)
        # Every name gone or new, and the pool: those no step has explained yet.
        self.removed, self.added = frozenset(bn - hn), frozenset(hn - bn)
        self.mods_removed, self.mods_added = frozenset(bm - hm), frozenset(hm - bm)
        self.pool = {"removed": set(self.removed), "added": set(self.added),
                     "mod-removed": set(self.mods_removed), "mod-added": set(self.mods_added)}
        self.claimed: dict[tuple[str, str], str] = {}  # (pool, name) -> the step
        self.links: list[Link] = []
        self.items: list[Item] = []
        self.facts: dict[str, object] = {}
        self.step: Step | None = None

    def has(self, *fields: str) -> bool:
        """Were the two dumps compared on all of `fields`?"""
        return all(f in self.fields for f in fields)

    def claim(self, pool: str, name: str) -> None:
        self.pool[pool].discard(name)
        self.claimed[(pool, name)] = self.step.qualname if self.step else ""

    def item(self, cls: str, name: str, data: dict | None = None, refs: Iterable[str] = (),
             **kw) -> Item:
        it = Item(cls, name, dict(data or {}), refs=list(refs),
                  by=self.step.qualname if self.step else "", **kw)
        self.items.append(it)
        return it

    def link(self, kind: str, base: str, head: str, **kw) -> Link:
        lk = Link(kind, base, head, self.step.qualname if self.step else "prepare", **kw)
        self.links.append(lk)
        return lk

    def listed(self, cls: str) -> list[Item]:
        return [it for it in self.items if it.cls == cls and it.under is None]

    def _same(self, link: Link, location: set[str]) -> bool:
        """Do the rows agree outside the location fields?"""
        b = (self.bmods if link.module else self.base)[link.base]
        h = (self.hmods if link.module else self.head)[link.head]
        return ({k: v for k, v in b.items() if k not in location}
                == {k: v for k, v in h.items() if k not in location})


def analyse(base: Dump, head: Dump, features: list[Feature], profile=None,
            date: datetime.date | None = None,
            cutoff: datetime.date | None = None) -> Delta:
    """Classify every difference between two dumps, on the fields both have at the version
    the features read. The dumps' rows are reduced to those fields in place. Without a
    `profile`, findings get no severity and nothing is vouched for."""
    specs = check_features(features)
    fields = comparable(base, head, specs)
    reduce_rows(base, specs, fields)
    reduce_rows(head, specs, fields)
    location = {k for k, f in specs.items() if f.location}
    run = Run(base, head, fields, features, date, cutoff)

    for n in sorted(set(run.base) & set(run.head)):
        run.link("same", n, n)
    for m in sorted(set(run.bmods) & set(run.hmods)):
        run.link("same", m, m, module=True)

    gaps: list[str] = []
    for s in _ordered(features):
        if not run.has(*s.needs):
            continue
        run.step = s
        if s.phase == "compare":
            for lk in list(run.links):
                if lk.kind not in s.links or lk.module != s.modules:
                    continue
                if lk.kind == "same" and run._same(lk, location):
                    continue
                s.fn(lk, Out(run, lk))
        elif s.phase == "summarise":
            gaps += s.fn(run)
        else:
            s.fn(run)
        run.step = None

    infos: dict[str, tuple[int, ClassInfo]] = {}
    components: dict[str, int] = {}
    for f in features:
        components.update(f.components)
        for c in f.classes.values():
            title, count = c.words(fields)
            infos[c.key] = (c.rank, ClassInfo(title, c.component, c.style, count))
    present = {it.cls for it in run.items if it.under is None}
    classes = {k: i for k, (_, i) in sorted(infos.items(), key=lambda kv: kv[1][0])
               if k in present}
    shape = sorted({i.component for i in classes.values() if i.component},
                   key=lambda c: components.get(c, 1_000_000))
    order = {k: r for k, (r, _) in infos.items()}
    items = sorted(run.items, key=lambda it: order.get(it.cls, 1_000_000))  # stable
    coverage: list[Covered] = []
    if profile is not None:
        for it in items:
            for f in it.findings:
                f.severity = profile.severity(f.code)
        coverage = [Covered(c.what, run.has(*c.fields) and c.what not in gaps, c.api)
                    for c in profile.coverage]
    listed = {c.what for c in coverage}
    coverage += [Covered(g, False) for g in dict.fromkeys(gaps) if g not in listed]
    return Delta(
        fields=fields,
        counts={"base": len(run.base), "head": len(run.head),
                "removed": len(run.removed), "added": len(run.added)},
        classes=classes, items=items, links=run.links, shape=shape, coverage=coverage,
        dropped={"base": base.dropped, "head": head.dropped},
        context=context(run, items),
    )


def context(run: Run, items: list[Item]) -> dict:
    """What the comment needs about where things are.

    * `locations`: for every declaration an item lists or refers to, its module and line, and
      the side they are from: the head's for a name on both sides.
    * `modules`: for every module an item lists or refers to, and every module of a location,
      the sides it is on, and whether its file is in the PR's diff (`changed`). That is null
      when the dumps cannot say: neither side dumped the module, or one side's row has no
      `src`.
    * `renamed`: deleted module -> the new module the diff most likely shows it renamed to
      (`renamed_modules`).
    """
    locations: dict[str, dict] = {}
    mods: set[str] = set()
    for it in items:
        names = [it.name, *it.refs, *(c for cs in it.children.values() for c in cs)]
        if it.module:
            mods.add(it.name)
            names = names[1:]
        for n in names:
            if n in run.bmods or n in run.hmods:
                mods.add(n)
            if n in locations:
                continue
            row, side = ((run.head[n], "head") if n in run.head
                         else (run.base[n], "base") if n in run.base else (None, None))
            if row is not None:
                locations[n] = {"m": row.get("m"), "l": row.get("l"), "side": side}
    mods |= {loc["m"] for loc in locations.values() if loc["m"] is not None}
    return {"locations": locations,
            "modules": {m: module_context(run, m) for m in sorted(mods)},
            "renamed": renamed_modules(run)}


def module_context(run: Run, mod: str) -> dict:
    b, h = run.bmods.get(mod), run.hmods.get(mod)
    side = ("both" if b is not None and h is not None else "base" if b is not None
            else "head" if h is not None else None)
    if side is None:
        changed = None
    elif side != "both":
        changed = True
    elif b.get("src") is None or h.get("src") is None:
        changed = None
    else:
        changed = b["src"] != h["src"]
    return {"side": side, "changed": changed}


def renamed_modules(run: Run) -> dict[str, str]:
    """Deleted module -> the new module the diff most likely shows it renamed to.

    GitHub pairs a deleted file with an added one whose contents are mostly the same, and
    files the pair under the new path, so the old path has no anchor. Only hashes of the
    contents are dumped, so the declarations stand in for them: a deleted module is taken as
    renamed to the new module that received more than half of its declarations. Mathlib moves
    files without leaving a stub (`deprecated_module` stubs are added later, in batches): 136
    files from May to October 2026, nearly all at 97% similarity or more."""
    total: Counter = Counter()
    into: dict[str, Counter] = defaultdict(Counter)
    for n, r in run.base.items():
        if r.get("m") in run.mods_removed:
            total[r["m"]] += 1
            h = run.head.get(n)
            if h and h.get("m") in run.mods_added:
                into[r["m"]][h["m"]] += 1
    out: dict[str, str] = {}
    for m in sorted(into):
        dst, k = into[m].most_common(1)[0]
        if 2 * k > total[m] and dst not in out.values():
            out[m] = dst
    return out
