"""Names: which declarations and modules are gone, new or moved, and what kind each is.

Always on: every other feature builds on it. Its dump part is `apidump/ApiDump/Names.lean`.

* **Prepare.** What Lean made for an inductive type whose kind changed (`rec`, `casesOn`, a
  constructor's `injEq`, …) is claimed with the type: no one writes those names, so they go
  with its change of kind, neither removed nor added (`kinds_changed`).
* **The `aux` slot.** A removed name that was realised on demand (`rs`: `foo.eq_1`) is listed
  as noise.
* **The `leftovers` slot.** What no feature explained is `removed`, `added` or `mod-removed`;
  an added name realised on demand is `aux`. A sub-declaration of a removed or added
  declaration (`Foo.mk` of `Foo`) is folded under it. New modules are left for the rollup.
* **Compare,** on `same` links: `kind` and `moved`, or `aux` for a name realised on demand
  that moved.
* **Rollup.** A new module that only receives moved declarations is `mod-split`, the other
  half of a split; any other is `mod-added`.
"""

from __future__ import annotations

import re
from collections import defaultdict

from ..core.feature import Feature
from ..core.fields import is_int, is_str, is_true

F = Feature("names")

F.field("k", 1, None, is_str)
F.field("m", 1, None, is_str)
F.field("rs", 1, False, is_true)
F.field("l", 1, None, is_int, location=True)
F.field("src", 1, None, is_str, module=True, location=True)

F.cls("removed", "removed or renamed", "removals", 0,
      count=("removal or rename", "removals or renames"),
      fuller=(("dep", "rs"), "removed or renamed without deprecation",
              ("removal or rename without deprecation",
               "removals or renames without deprecation")))
F.cls("mod-removed", "modules deleted", "removals", 20,
      count=("module deleted", "modules deleted"),
      fuller=(("dm",), "modules deleted without `deprecated_module`",
              ("module deleted", "modules deleted")))
F.cls("added", "new declarations", "additions", 120,
      count=("new declaration", "new declarations"))
F.cls("mod-added", "new modules", "additions", 130, count=("new module", "new modules"))
F.cls("mod-split", "new modules made of moved declarations", "moves", 140,
      count=("module split off", "modules split off"))
F.cls("moved", "moved to another module", "moves", 150, count=("move", "moves"),
      style="by-module-pair")
F.cls("kind", "kind changed", "kind changes", 160, count=("change of kind", "changes of kind"))
F.cls("aux", "auxiliary declarations realised on demand", None, 230, style="noise")

F.component("removals", 0)
F.component("additions", 50)
F.component("moves", 60)
F.component("kind changes", 70)


# ---------------------------------------------------------------------------- helpers


def short(name: str) -> str:
    """The last component: `Foo.Bar.baz` → `baz`."""
    return name.rsplit(".", 1)[-1]


def namespace(name: str) -> str:
    """All but the last component: `Foo.Bar.baz` → `Foo.Bar`, and `baz` → ``."""
    return name.rsplit(".", 1)[0] if "." in name else ""


def ancestor_in(name: str, names) -> str | None:
    """The nearest proper prefix of `name` that is in `names`: `Foo.mk` belongs to `Foo`."""
    p = name
    while "." in p:
        p = p.rsplit(".", 1)[0]
        if p in names:
            return p
    return None


# The names Lean makes for an inductive type `I`, as `I.rec`, and for each of its constructors
# `I.c`, as `I.c.inj`: every suffix that hangs off an inductive type or a constructor in all of
# Mathlib (at mathlib4 `d3b6d8f438c`) and is never written by hand. A nested inductive type
# adds `rec_1`, `below_1`, ….
INDUCTIVE_MADE = frozenset({"rec", "recOn", "casesOn", "below", "brecOn", "noConfusion",
                            "noConfusionType", "ctorIdx", "ctorElim", "ctorElimType"})
NESTED_MADE = re.compile(r"(?:rec|below|brecOn)_\d+")
CONSTRUCTOR_MADE = frozenset({"inj", "injEq", "hinj", "noConfusion", "sizeOf_spec", "elim"})


def made_for(name: str, side: dict) -> str | None:
    """The inductive type on `side` that Lean made `name` for, if it did: `Foo` for `Foo.rec`
    and for `Foo.mk.injEq`."""
    p, s = namespace(name), short(name)
    k = side.get(p, {}).get("k")
    if k == "ind" and (s in INDUCTIVE_MADE or NESTED_MADE.fullmatch(s)):
        return p
    if k == "ctor" and s in CONSTRUCTOR_MADE and side.get(namespace(p), {}).get("k") == "ind":
        return namespace(p)
    return None


def kind_changed(base: dict, head: dict, n: str) -> bool:
    return n in base and n in head and base[n].get("k") != head[n].get("k")


# ---------------------------------------------------------------------------- steps


@F.prepare(needs=("k",), writes=("names.made",))
def kinds_changed(run) -> None:
    """The names Lean made for an inductive type that is one on one side only, by that type,
    claimed with it. A structure made an abbreviation loses its `rec`, `casesOn`, … and its
    constructor's `inj`, …. mathlib4 `d3b6d8f438c` made `NumberField.InfinitePlace.Completion`
    an abbreviation, and lost 10 names so."""
    made = defaultdict(list)
    for pool, side in (("removed", run.base), ("added", run.head)):
        for n in sorted(run.pool[pool]):
            i = made_for(n, side)
            if i and kind_changed(run.base, run.head, i):
                made[i].append(n)
                run.claim(pool, n)
    run.facts["names.made"] = dict(made)


@F.claimer("aux", needs=("rs",))
def removed_aux(run) -> None:
    """A removed name realised on demand: made again wherever a proof needs it."""
    for n in sorted(run.pool["removed"]):
        if run.base[n].get("rs"):
            run.item("aux", n, data={"change": "removed"})
            run.claim("removed", n)


@F.claimer("leftovers")
def leftovers(run) -> None:
    """What no feature explained. A sub-declaration of a removed declaration, whatever
    explained that one, is folded under it; of an added declaration, only under one that is
    itself left over."""
    gone = run.removed - set().union(*run.facts.get("names.made", {}).values())
    for n in sorted(run.pool["removed"]):
        p = ancestor_in(n, gone)
        run.item("removed", n, under=p, fold="sub" if p else None)
        run.claim("removed", n)
    fresh = {a for a in run.pool["added"] if not run.head[a].get("rs")}
    for a in sorted(fresh):
        p = ancestor_in(a, fresh)
        run.item("added", a, under=p, fold="sub" if p else None)
        run.claim("added", a)
    for a in sorted(run.pool["added"]):
        run.item("aux", a, data={"change": "added"})
        run.claim("added", a)
    for m in sorted(run.pool["mod-removed"]):
        run.item("mod-removed", m, module=True)
        run.claim("mod-removed", m)


@F.comparer("k", reads=("names.made",))
def kind(link, out) -> None:
    """Listed, not flagged, with what Lean made for its old or new kind. A constructor whose
    type changed kind with it is not listed again."""
    run = out.run
    n = link.head
    bk, hk = run.base[n].get("k"), run.head[n].get("k")
    if bk == hk or ("ctor" in (bk, hk) and kind_changed(run.base, run.head, namespace(n))):
        return
    made = run.facts.get("names.made", {}).get(n)
    out.emit("kind", {"from": bk, "to": hk}, children={"made": made} if made else {})


@F.comparer("m")
def moved(link, out) -> None:
    """`moved`; or `aux` for a name realised on demand, which is made in the first module that
    needs it, and so follows the proofs that use it, not the source."""
    run = out.run
    b, h = run.base[link.base], run.head[link.head]
    bm, hm = b.get("m"), h.get("m")
    if bm == hm:
        return
    if b.get("rs") and h.get("rs"):
        out.emit("aux", {"change": "moved", "from": bm, "to": hm}, refs=[hm, bm])
    else:
        out.emit("moved", {"from": bm, "to": hm}, refs=[bm, hm])


@F.rollup()
def new_modules(run) -> None:
    """A new module that only receives moved declarations is the other half of a split."""
    moved_into, fresh = defaultdict(int), defaultdict(int)
    for it in run.listed("moved"):
        moved_into[run.head[it.name].get("m")] += 1
    for it in run.listed("added"):
        fresh[run.head[it.name].get("m")] += 1
    for m in sorted(run.pool["mod-added"]):
        if moved_into[m] and not fresh[m]:
            run.item("mod-split", m, data={"moved_in": moved_into[m]}, module=True)
        else:
            run.item("mod-added", m, module=True)
