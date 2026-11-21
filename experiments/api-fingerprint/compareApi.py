#!/usr/bin/env python3
"""PROTOTYPE: compare two API fingerprints (see apiFingerprint.lean) and classify the delta.

Every difference between the public API at a PR's merge base and at its head goes into one
*class*: removed while deprecated, renamed without a deprecated alias, statement changed
under the same name, moved to another module, and so on (`CLASSES`). The classes present
make up the PR's *shape*: "deprecation removal", "deprecations", "additions", "moves",
"de-duplication", or a mix of these. Some classes are policy problems whatever the shape --
a declaration removed without a deprecation, a deprecated alias whose statement differs
from the declaration it replaces -- and are flagged for attention.

Statement comparison is a ladder, not a boolean, because two differences show up constantly
in real `to_dual` work and neither is an API change worth failing on:

  T1  same normalised type hash                 -> silent pass
  T1s same rename-invariant hash (`--sem`)       -> silent pass (only dependencies renamed)
  T4u same hash with universe levels erased      -> a real change, of its universes only: listed
                                                    with the number of universe parameters on
                                                    each side, since fewer is how a
                                                    de-generalisation usually reads
  T2  pretty-prints identically, hash differs   -> silent pass (instance-path difference)
  T3r the same binders and body, in another      -> pass, but list them: `@`-explicit uses
      order                                         are affected, and so are positional ones
                                                    if explicit binders changed order; named
                                                    arguments are not
  T3  differs only by a permutation of the       -> pass, but list them: named arguments
      binder telescope                              and `@`-explicit uses are affected, and
                                                    so are positional ones if the binders
                                                    are explicit
  T4  anything else                             -> a real statement change

T4u is asked before T2 because the pretty-printed type has no universes: `{X Y : ModuleCat R}`
→ `{X Y : ModuleCat.{v} R}` prints the same and ties two universes together. It needs no
pretty-printed type, so it splits T4 too where there is none (rollout step 2). T2 is a screen,
not a proof; see CI_INTEGRATION.md, *Open questions*, for the exact (defeq) alternatives.

T3 is detected textually here -- the pretty-printed types agree after swapping two
single-letter variable names and re-sorting each binder group -- which is adequate for a
prototype and not for a gate. So is T3r: the leading telescope of each pretty-printed type
(`∀ …,` for a theorem, `… →` for a definition) is split into one binder per name, and the two
must agree as multisets, with the same body, up to a renaming of universes and the automatic
names of instance binders.

A statement that passes T1 or T1s can still have its universe parameters declared in another
order, which is what explicit universe arguments, `foo.{a, b}`, bind. The dump records that
order as `uo` wherever it is not the canonical one that the type hash numbers by, and such a
change is listed on its own (`universe_reorder`).

Usage:
  compareApi.py BASE.jsonl HEAD.jsonl [--sem BASE.sem.jsonl HEAD.sem.jsonl]
                [--markdown OUT.md] [--json OUT.json] [--sha SHA] [--date YYYY-MM-DD]
                [--cutoff YYYY-MM-DD] [--expect SHAPE[,SHAPE...]] [--verbose]
                [--pr N [--base-sha SHA] | --commit-diff] [--repo OWNER/REPO]

`--date` is the PR's date, for checking `since` dates of new deprecations; `--cutoff` flags
removed deprecations dated after it. With `--expect`, the exit status is 0 iff the shape is
one of those listed (by key: see `COMPONENTS`). Without it, the original contract holds:
0 iff the delta is a pure de-duplication.

`--pr` links each declaration in the Markdown to its line in the PR's Files changed tab, or,
in a file the PR does not change, to the file at `--sha` (or `--base-sha`, for a declaration
that is only on the base side). `--commit-diff` links into the commit page of `--sha`
instead, which shows the comparison's diff only when the base is that commit's parent, as
for a fixture. With neither, the Markdown has no links.
"""
from __future__ import annotations

import argparse
import datetime
import itertools
import json
import re
import sys
from collections import defaultdict
from dataclasses import dataclass, field

IDENT = re.compile(r"\b[a-zA-Z]\b")
# a binder group such as `{a b : α}` / `(h₁ h₂ : p)`; only single-letter names are handled
BINDER_GROUP = re.compile(r"([{(\[])([a-zA-Z](?:\s+[a-zA-Z])*)(\s*:\s)")

# A deprecation dated more than this many days before the PR is worth a note: the removal
# clock starts at `since`, so a stale date shortens the deprecation period.
STALE_SINCE_DAYS = 30


# ---------------------------------------------------------------------------- loading

# Where a declaration or module is, not what it is: a declaration's line (`l`) and a module's
# source hash (`src`). Rendering reads them to link to the source. Nothing compares them, since
# any edit above a declaration moves its line.
LOCATION_FIELDS = ("l", "src")


# What a field reads as in a row that leaves it out: the "empty" column of the dumper's
# tables, `apiDump.EMPTY` in the shipped reader. The type hashes `t` and `te` have none.
EMPTY = {
    "v": None, "d": None, "a": [], "p": False, "mt": False, "x": None, "g": False, "dep": None,
    "al": None, "rs": False, "nu": 0, "uo": None, "l": None,
    "dm": None, "md": None, "imp": [], "src": None,
}


class Row(dict):
    """A row of a dump. A field it leaves out reads as that field's empty value, whether the
    dumper left it out as empty or `project` took it out as not compared, so the two sides
    agree on it either way. A field with no empty value is a `KeyError`, as in any `dict`:
    whatever reads one must first ask `has` whether it is compared."""
    __slots__ = ()

    def __missing__(self, key: str):
        empty = EMPTY[key]
        return list(empty) if isinstance(empty, list) else empty


def without_location(row: dict) -> dict:
    """A row as the comparison sees it."""
    return {k: v for k, v in row.items() if k not in LOCATION_FIELDS}


def normalise(row: dict) -> dict:
    """Older dumps recorded deprecation as a `deprecated:NEW` attribute; newer ones as `dep`.
    Either way, keep it out of `a` so that a deprecation is never an "attribute change"."""
    attrs = []
    for a in row.get("a", []):
        if a.startswith("deprecated:"):
            to = a[len("deprecated:"):]
            row.setdefault("dep", {"to": None if to == "[anonymous]" else to,
                                   "since": None, "text": None})
        else:
            attrs.append(a)
    row["a"] = attrs
    return row


def load_dump(path) -> tuple[dict, dict, dict | None]:
    """Declaration rows keyed by name, module rows keyed by module, and the header's fields
    with their versions: `None` for a dump with no header, one of the prototype's recordings.
    The shipped reader is `apiDump.read_api`, which also checks what it reads."""
    decls, mods, fields = {}, {}, None
    with open(path) as fh:
        for line in fh:
            if not line.strip():
                continue
            r = Row(json.loads(line))
            if "schema" in r:
                fields = r["fields"]
            elif "mod" in r:
                mods[r["mod"]] = r
            else:
                decls[r["n"]] = normalise(r)
    return decls, mods, fields


def load(path):
    """Declaration rows keyed by name, and module rows keyed by module."""
    return load_dump(path)[:2]


def load_pair(base_path, head_path) -> tuple[dict, dict, dict, dict, frozenset | None]:
    """Both dumps, with the fields they are not compared on taken out, and the fields they
    are compared on: those both headers list at the same version (`apiDump.comparable_fields`
    in the shipped reader), or `None` when either dump has no header."""
    base, bmods, bf = load_dump(base_path)
    head, hmods, hf = load_dump(head_path)
    if bf is None or hf is None:
        return base, head, bmods, hmods, None
    fields = frozenset(f for f, v in bf.items() if hf.get(f) == v and f not in LOCATION_FIELDS)
    if (set(bf) | set(hf)) - fields - set(LOCATION_FIELDS):
        for rows in (base, head, bmods, hmods):
            project(rows, fields)
    return base, head, bmods, hmods, fields


def attach_sem(decls: dict, path: str) -> None:
    """Join rename-invariant hashes (see `semhash/`) onto the fingerprint rows."""
    with open(path) as fh:
        for line in fh:
            if line.strip():
                r = json.loads(line)
                if r["n"] in decls:
                    decls[r["n"]]["sem"] = r


# ------------------------------------------------------------ the fields compared
#
# Two dumps are compared only on the fields that both headers list at the same version
# (`apiDump.comparable_fields`). `compare` takes that set as `fields`, and `None` for dumps
# with no header, the prototype's recordings, which have every field.
#
# A field that is compared for itself needs no gate: `project` takes a field that is not
# compared out of both sides, so it reads as unchanged and its class stays empty. The gates
# that are written out, each with `has`, are for the fields whose absence would otherwise
# read as something: without `t` no two statements may pass for the same one, and without
# `s` a type hash that differs may be an instance path (T2) as well as a change (T4).

# What every row has, and where it is (`LOCATION_FIELDS`): never taken out.
KEPT_FIELDS = frozenset({"n", "k", "m", "mod", *LOCATION_FIELDS})


def has(fields: frozenset | None, *names: str) -> bool:
    """Are the two dumps compared on all of `names`?"""
    return fields is None or all(n in fields for n in names)


def project(rows: dict, fields: frozenset) -> None:
    """Take out of every `Row`, in place, the fields the two dumps are not compared on."""
    for r in rows.values():
        for k in [k for k in r if k not in fields and k not in KEPT_FIELDS]:
            del r[k]


# ---------------------------------------------------------------- statement tiers


def swap_vars(text, x, y):
    """Rename the single-letter variables x and y into each other."""
    return IDENT.sub(lambda m: {x: y, y: x}.get(m.group(0), m.group(0)), text)


def canon_binders(text):
    """Sort the names inside each binder group, so that permuting the telescope is invisible."""
    return BINDER_GROUP.sub(
        lambda m: m.group(1) + " ".join(sorted(m.group(2).split())) + m.group(3), text)


def binder_permutation(a: str, b: str) -> tuple[str, str] | None:
    """If `a` becomes `b` by swapping two variables and reordering their binder group,
    return the swapped pair. Permuting the telescope changes what named and `@`-explicit
    arguments mean, and positional ones too when the swapped binders are explicit."""
    cb = canon_binders(b)
    letters = sorted(set(IDENT.findall(a)) & set(IDENT.findall(b)))
    for x, y in itertools.combinations(letters, 2):
        if canon_binders(swap_vars(a, x, y)) == cb:
            return (x, y)
    return None


OPENERS, CLOSERS = "([{⦃", ")]}⦄"
# Where universe levels are printed: after `Type` or `Sort` (a name, or an expression in
# parentheses), and in explicit instantiations such as `Category.{v_1, u_1}`.
LEVELS = re.compile(r"\b(?:Type|Sort) (?:\([^()]*\)|[^\W\d][\w']*)|\.\{[^{}]*\}")
LEVEL_NAME = re.compile(r"[^\W\d][\w']*")
NOT_UNIVERSES = {"Type", "Sort", "max", "imax"}
# Lean names anonymous instance binders `inst`, `inst_1`, … by position in the telescope.
AUTO_INST = re.compile(r"inst(?:_\d+)?")
MAX_UNIVERSES = 6  # every renaming is tried: 6! = 720


def closing(s: str, i: int) -> int | None:
    """The index of the bracket that closes the one at `s[i]`."""
    if i >= len(s) or s[i] not in OPENERS:
        return None
    depth = 0
    for j in range(i, len(s)):
        if s[j] in OPENERS:
            depth += 1
        elif s[j] in CLOSERS:
            depth -= 1
            if depth == 0:
                return j
    return None


def top_level(s: str, sep: str) -> int | None:
    """The index of the first `sep` in `s` outside any brackets."""
    depth = 0
    for i, c in enumerate(s):
        if depth == 0 and s.startswith(sep, i):
            return i
        depth += (c in OPENERS) - (c in CLOSERS)
    return None


def split_group(group: str) -> list[str]:
    """One binder group as one binder per name: `{x y : α}` is `{x : α}` and `{y : α}`. An
    instance binder loses its automatic name: `[inst : Foo α]` is `[Foo α]`."""
    o, inner, c = group[0], group[1:-1], group[-1]
    k = top_level(inner, " : ")
    if k is None:
        return [group]  # an anonymous instance binder, printed without a name
    names, ty = inner[:k].split(), inner[k + 3:]
    if o == "[" and len(names) == 1 and AUTO_INST.fullmatch(names[0]):
        return [f"[{ty}]"]
    return [f"{o}{n} : {ty}{c}" for n in names]


def telescope(s: str) -> tuple[list[str], str] | None:
    """A pretty-printed type as its leading binders, one per name, and the rest; None if it
    has none this can read. A theorem's type prints as `∀ b₁ b₂ …, body`, a definition's as
    `b₁ → b₂ → … → body`. Unnamed arguments printed without brackets (`p → q`, `Bool → α`) are
    left in the body. Line breaks from the pretty-printer's wrapping read as spaces."""
    s = re.sub(r"\s*\n\s*", " ", s)
    binders = []
    if s.startswith("∀ "):
        i = 2
        while True:
            j = closing(s, i)
            if j is None:
                return None
            binders += split_group(s[i:j + 1])
            i = j + 1
            if s.startswith(", ", i):
                return binders, s[i + 2:]
            if not s.startswith(" ", i):
                return None
            i += 1
    i = 0
    while (j := closing(s, i)) is not None and s.startswith(" → ", j + 1):
        binders += split_group(s[i:j + 1])
        i = j + 4
    return (binders, s[i:]) if binders else None


def statement_parts(s: str) -> tuple[list[tuple[str, str]], str]:
    """A pretty-printed type as its binders and hypotheses, in order, and the rest. Each is
    `(kind, text)`: `∀`, a binder group of a `∀ …,`, as it is printed (`{φ ψ : A ⟶ A}`); `→`,
    a bracketed binder before an arrow (`(x : α) →`), as a definition's type prints; or `hyp`,
    an unnamed hypothesis or argument (`p →`, `Bool →`). Unlike `telescope`, it reads past the
    first `∀ …,` and through the arrows after it, and keeps groups and names as printed. A `∀`
    whose binders are not bracketed (`∀ b ∈ s, …`), and a binder notation that takes the rest
    (`∃ x, p → q`), end it. Line breaks from the pretty-printer's wrapping read as spaces."""
    s, parts = re.sub(r"\s*\n\s*", " ", s), []
    while True:
        if s.startswith("∀ "):
            group, i = [], 2
            while (j := closing(s, i)) is not None:
                group.append(s[i:j + 1])
                i = j + 1
                if s.startswith(", ", i) or not s.startswith(" ", i):
                    break
                i += 1
            if not s.startswith(", ", i):
                break
            parts += [("∀", g) for g in group]
            s = s[i + 2:]
            continue
        j = closing(s, 0)
        if j is not None and s.startswith(" → ", j + 1):
            parts.append(("→", s[:j + 1]))
            s = s[j + 4:]
            continue
        k = top_level(s, " → ")
        if k is None or top_level(s[:k], ", ") is not None:
            break
        parts.append(("hyp", s[:k]))
        s = s[k + 3:]
    return parts, s


def universes(s: str) -> list[str]:
    """The universe names in a pretty-printed type, in order of first appearance."""
    found = (n for m in LEVELS.finditer(s) for n in LEVEL_NAME.findall(m.group(0)))
    return list(dict.fromkeys(n for n in found if n not in NOT_UNIVERSES))


def rename_universes(s: str, to: dict[str, str]) -> str:
    """Rename universes all at once, and only where a level is printed."""
    return LEVELS.sub(
        lambda m: LEVEL_NAME.sub(lambda k: to.get(k.group(0), k.group(0)), m.group(0)), s)


def binder_reorder(a: str, b: str) -> tuple[list[str], list[str]] | None:
    """If `b` is `a` with its binders in another order, return both binder lists (`a`'s with
    its universes renamed to `b`'s). Each binder keeps its name and type, and the body is
    unchanged, up to the names of universes and of instance binders, which Lean numbers by
    position. So named arguments mean what they did, `@`-explicit ones do not, and positional
    ones do not either if explicit binders changed order."""
    ua, ub = universes(a), universes(b)
    tb = telescope(b)
    if tb is None or len(ua) != len(ub) or len(ua) > MAX_UNIVERSES:
        return None
    if re.search(rf"\b{AUTO_INST.pattern}\b", tb[1]):
        return None  # the body names an instance binder, whose name depends on its position
    # With every universe masked, a reorder already agrees; most real changes stop here.
    ma = telescope(rename_universes(a, dict.fromkeys(ua, "?")))
    mb = telescope(rename_universes(b, dict.fromkeys(ub, "?")))
    if not ma or ma[1] != mb[1] or sorted(ma[0]) != sorted(mb[0]):
        return None
    for perm in itertools.permutations(ub):
        ta = telescope(rename_universes(a, dict(zip(ua, perm))))
        if ta and ta[1] == tb[1] and ta[0] != tb[0] and sorted(ta[0]) == sorted(tb[0]):
            return ta[0], tb[0]
    return None


def kept_in_order(old: list[str], new: list[str]) -> set[int]:
    """The indices into `new` of a longest run of binders that kept their relative order. Of
    several, the one that keeps the earliest binders in place, so that a binder brought
    forward reads as moved, not everything it overtook."""
    n, m = len(old), len(new)
    L = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n - 1, -1, -1):
        for j in range(m - 1, -1, -1):
            L[i][j] = (L[i + 1][j + 1] + 1 if old[i] == new[j]
                       else max(L[i + 1][j], L[i][j + 1]))
    kept, i, j = set(), 0, 0
    while i < n and j < m:
        if old[i] == new[j]:
            kept.add(j)
            i, j = i + 1, j + 1
        elif L[i][j + 1] >= L[i + 1][j]:
            j += 1
        else:
            i += 1
    return kept


def describe_reorder(old: list[str], new: list[str]) -> str:
    """Which binders moved, and whether positional uses are affected: "`{x : α}` now before
    `[Semigroup α]`; explicit arguments keep their order"."""
    kept = kept_in_order(old, new)
    moves = []
    for j in (j for j in range(len(new)) if j not in kept):
        after = next((k for k in range(j + 1, len(new)) if k in kept), None)
        before = next((k for k in range(j - 1, -1, -1) if k in kept), None)
        moves.append(f"`{new[j]}` now before `{new[after]}`" if after is not None
                     else f"`{new[j]}` now after `{new[before]}`")
    shown = ", ".join(moves[:3]) + (f" and {len(moves) - 3} more" if len(moves) > 3 else "")
    explicit = [[x for x in bs if x.startswith("(")] for bs in (old, new)]
    return shown + ("; explicit arguments keep their order" if explicit[0] == explicit[1]
                    else "; explicit arguments are in another order")


def classify_statement(b, h):
    """Return (tier, detail) for a pair of fingerprints whose type hashes differ."""
    bp, hp = b.get("s"), h.get("s")
    if bp is None or hp is None:
        return "T4", "no pretty-printed type recorded (re-run the dump with --pp)"
    if bp == hp:
        return "T2", "pretty-prints identically (instance-path difference)"
    # Before the swap test: two variables the body never mentions would also pass that one.
    moved = binder_reorder(bp, hp)
    if moved:
        return "T3r", describe_reorder(*moved)
    pair = binder_permutation(bp, hp)
    if pair:
        return "T3", f"binders {pair[0]}/{pair[1]} swap roles"
    return "T4", f"{bp}\n        -> {hp}"


def universe_reorder(b: dict, h: dict) -> tuple[list[str], list[str], str] | None:
    """If `h` declares the universes of `b` in another order: both declared orders, written in
    one side's names, and the side to name in the note ("" for none).

    `uo` is `{d, p}`, the declared names and the canonical position of each, recorded only
    when the declared order is not the canonical one. Positions in canonical order correspond
    across the two sides only when the types agree, so this is asked only of statements that
    passed T1 or T1s.

    Both orders are written in the head's names, or in the base's when the head is canonical
    and so records none. A name can change meaning while it keeps its place: in #44647 both
    sides declare `.{w', w, …}`, and `w'` went from the second argument of
    `ReflectsColimitsOfSize` to the first. So the note says "in the head's names" whenever the
    base recorded names of its own that would read otherwise."""
    bo, ho = b.get("uo"), h.get("uo")
    if not (bo or ho) or (bo and ho and bo["p"] == ho["p"]):
        return None
    named, side = (ho, "head") if ho else (bo, "base")
    n = len(named["p"])
    if any(o and len(o["p"]) != n for o in (bo, ho)):
        return None
    canon = [""] * n
    for name, pos in zip(named["d"], named["p"]):
        canon[pos] = name
    before, after = ([canon[p] for p in o["p"]] if o else canon for o in (bo, ho))
    if before == after:
        return None
    if side == "head" and not (bo and bo["d"] != before):
        side = ""  # the base's own names, if it recorded any, read the same
    return before, after, side


def describe_universe_reorder(before: list[str], after: list[str], side: str) -> str:
    """"universes `.{u, v}` → `.{v, u}`", with "(in the head's names)" when the base's own
    names would read otherwise."""
    old, new = (", ".join(us) for us in (before, after))
    return f"universes `.{{{old}}}` → `.{{{new}}}`" + (f" (in the {side}'s names)" if side else "")


def sem_of(row: dict, key: str):
    return (row.get("sem") or {}).get(key)


def proof_key(b: dict, h: dict) -> str | None:
    """Which `semhash` field compares proofs: `pf` (the theorem's own proof term) when both
    sides have it; `h` (`semantic_hash`'s proof-relevant hash, which also moves when a cited
    theorem's proof does) from older recordings; else none."""
    for k in ("pf", "h"):
        if sem_of(b, k) is not None and sem_of(h, k) is not None:
            return k
    return None


# The tier of a statement that the fields compared cannot place. Nothing is reported of it.
UNKNOWN = ("T?", "")


def statement_tier(b: dict, h: dict, fields: frozenset | None = None) -> tuple[str, str]:
    """The full ladder, including the three tiers `classify_statement` is not asked about,
    as far up as `fields` reach: without `t` every statement is `UNKNOWN`, and without `s`
    one that is neither T1, T1s nor T4u is."""
    if not has(fields, "t"):
        return UNKNOWN
    if b["t"] == h["t"]:
        return "T1", ""
    if sem_of(b, "st") is not None and sem_of(b, "st") == sem_of(h, "st"):
        return "T1s", "same statement up to renamed dependencies"
    if b.get("te") is not None and b.get("te") == h.get("te"):
        return "T4u", describe_universe_change(b, h)
    if not has(fields, "s"):
        return UNKNOWN
    return classify_statement(b, h)


def describe_universe_change(b: dict, h: dict) -> str:
    """The note on a statement whose universes alone changed (T4u): how many universe
    parameters each side has (`nu`, left out of a row when 0). Fewer is how a
    de-generalisation usually reads, since it ties a universe to another or fixes it; with as
    many, a level was changed in place, as `Type u` → `Type (u + 1)` would."""
    nb, nh = b.get("nu", 0), h.get("nu", 0)
    word = "universe parameter" + "s" * (nb != 1)
    return f"{nb} {word}, as before" if nb == nh else f"{nb} {word} → {nh}"


def statement_detail(b: dict, h: dict) -> str:
    """Both pretty-printed types, as `classify_statement` shows a T4, when they differ."""
    bp, hp = b.get("s"), h.get("s")
    return f"{bp}\n        -> {hp}" if bp and hp and bp != hp else ""


# ------------------------------------------------------------------- the delta


@dataclass
class Item:
    name: str
    note: str = ""
    warn: str = ""   # non-empty: a reviewer should look at this whatever the shape
    detail: str = ""  # long text (a statement diff), shown in reports but not one-liners
    old_stmt_at: str = ""  # another name that now states what this name stated at the base
    tier: str = ""
    since: str = ""   # the deprecation date, where one is involved
    refs: list = field(default_factory=list)  # names mentioned in `note` / `warn`
    copies: list = field(default_factory=list)  # translations with the same change (`fold_copies`)
    dsimp: list = field(default_factory=list)  # lemmas named after it now used by `dsimp`
    # what Lean made for an inductive type: for this one, gone or new with its change of kind
    # (`kinds_changed`), in the JSON and not the comment; or, when `structure` is set, for the
    # structure this is a field of, changed with it (`fold_made_for_fields`), counted in the
    # comment
    made_by_lean: list = field(default_factory=list)
    structure: str = ""


# key -> (heading, shape component). A component of None marks noise: listed, never shaped.
CLASSES = {
    "removed":         ("removed without deprecation", "removals"),
    "renamed":         ("renamed without a deprecated alias", "removals"),
    "dep-misnamed":    ("deprecated alias made under another name", "removals"),
    "dep-renamed":     ("deprecated alias renamed", "removals"),
    "mod-removed":    ("modules deleted without `deprecated_module`", "removals"),
    "statement":       ("statements changed under the same name", "statement changes"),
    "permuted":        ("binders permuted under the same name (T3)", "binder permutations"),
    "reordered":       ("arguments reordered under the same name (T3r)", "binder permutations"),
    "univ-reordered":  ("universe parameters reordered under the same name", "universe reorders"),
    # T4u: a real change, so listed with the statements changed, where a reviewer looks for
    # one. Before `te`, these were T2, and worded as instance-path differences.
    "univ-changed":    ("statements changed only in their universes (T4u)", "statement changes"),
    "value":           ("definition bodies changed", "statement changes"),
    "undedup":         ("attribute-generated -> hand-written", "statement changes"),
    "deprecated":      ("newly deprecated", "deprecations"),
    # A name that did not exist, arriving deprecated: restored, or an alias under a name that
    # never existed (`additions`). The reviewer's question is why it exists.
    "added-deprecated": ("new names already deprecated", "deprecations"),
    "dep-retargeted":  ("older deprecations re-pointed", "deprecations"),
    # A plain alias is not a deprecation, so it shapes a PR apart: re-pointing one alone is not
    # "deprecations", and a rename PR that does it reads "deprecations + alias changes".
    "alias-retargeted": ("aliases re-pointed", "alias changes"),
    "undeprecated":   ("deprecation withdrawn", "deprecations"),
    "mod-deprecated":  ("modules newly deprecated", "deprecations"),
    "dep-removed":     ("removed, were deprecated", "deprecation removal"),
    "mod-dep-removed": ("deprecated modules deleted", "deprecation removal"),
    "added":           ("new declarations", "additions"),
    "mod-added":       ("new modules", "additions"),
    "mod-split":       ("new modules made of moved declarations", "moves"),
    "moved":           ("moved to another module", "moves"),
    "kind":            ("kind changed", "kind changes"),
    "attrs":           ("attributes changed", "attribute changes"),
    "doc":             ("docstrings changed", "docstring changes"),
    "mod-doc":         ("module docstrings changed", "docstring changes"),
    "visibility":      ("`protected` changed", "visibility changes"),
    "meta":            ("`meta` changed", "`meta` changes"),
    # Instances are rarely used by name, and mathlib deprecates only some renamed ones: listed,
    # but not a removal, and not flagged. A removed instance is still flagged (`removed`).
    "inst-named":      ("instances renamed without a deprecated alias", "instance renames"),
    "dedup":           ("hand-written -> attribute-generated", "de-duplication"),
    "proof":           ("proofs changed (statement unchanged)", "proof changes"),
    "inst-renamed":    ("auto-named instances renamed", None),
    "noise-stmt":      ("statements differing only in instance paths (T2)", None),
    "aux":             ("auxiliary declarations realised on demand", None),
}

# Without `t` no rename is paired, so renamed names are among the removed ones (rollout
# step 2a): key -> (heading, (singular, plural)), in place of `CLASSES`' and `COUNT_WORDS`'.
WITHOUT_T = {
    "removed": ("removed or renamed without deprecation",
                ("removal or rename without deprecation",
                 "removals or renames without deprecation")),
}

# How the mixed-shape headline counts each class: (singular, plural).
COUNT_WORDS = {
    "removed": ("removal without deprecation", "removals without deprecation"),
    "renamed": ("rename without an alias", "renames without an alias"),
    "dep-misnamed": ("alias made under another name", "aliases made under other names"),
    "dep-renamed": ("deprecated alias renamed", "deprecated aliases renamed"),
    "mod-removed":("module deleted", "modules deleted"),
    "statement": ("statement changed", "statements changed"),
    "permuted": ("binder permutation", "binder permutations"),
    "reordered": ("statement with arguments reordered", "statements with arguments reordered"),
    "univ-reordered": ("declaration with its universes reordered",
                       "declarations with their universes reordered"),
    "univ-changed": ("statement changed only in its universes",
                     "statements changed only in their universes"),
    "value": ("definition body changed", "definition bodies changed"),
    "undedup": ("generated declaration made hand-written", "generated declarations made hand-written"),
    "deprecated": ("deprecation", "deprecations"),
    "added-deprecated": ("new name already deprecated", "new names already deprecated"),
    "dep-retargeted": ("older deprecation re-pointed", "older deprecations re-pointed"),
    "alias-retargeted": ("alias re-pointed", "aliases re-pointed"),
    "undeprecated": ("deprecation withdrawn", "deprecations withdrawn"),
    "mod-deprecated": ("module deprecated", "modules deprecated"),
    "dep-removed": ("deprecated declaration removed", "deprecated declarations removed"),
    "mod-dep-removed": ("deprecated module deleted", "deprecated modules deleted"),
    "added": ("new declaration", "new declarations"),
    "mod-added": ("new module", "new modules"),
    "mod-split": ("module split off", "modules split off"),
    "moved": ("move", "moves"),
    "kind": ("change of kind", "changes of kind"),
    "attrs": ("attribute change", "attribute changes"),
    "doc": ("docstring change", "docstring changes"),
    "mod-doc": ("module docstring change", "module docstring changes"),
    "visibility": ("visibility change", "visibility changes"),
    "meta": ("`meta` change", "`meta` changes"),
    "inst-named": ("instance renamed without an alias", "instances renamed without an alias"),
    "dedup": ("declaration now generated", "declarations now generated"),
    "proof": ("proof changed", "proofs changed"),
}

# Shape components, in the order the shape line names them, with their `--expect` keys.
COMPONENTS = {
    "removals": "removals-without-deprecation",
    "statement changes": "statement-changes",
    "binder permutations": "binder-permutations",
    "universe reorders": "universe-reorders",
    "deprecations": "deprecations",
    "alias changes": "alias-changes",
    "deprecation removal": "deprecation-removal",
    "additions": "additions",
    "moves": "moves",
    "kind changes": "kind-changes",
    "attribute changes": "attribute-changes",
    "docstring changes": "docstring-changes",
    "visibility changes": "visibility-changes",
    "`meta` changes": "meta-changes",
    "instance renames": "instance-renames",
    "de-duplication": "de-duplication",
    "proof changes": "proof-changes",
}


@dataclass
class Delta:
    base: dict
    head: dict
    items: dict = field(default_factory=lambda: defaultdict(list))
    tiers: dict = field(default_factory=lambda: defaultdict(list))
    folded: dict = field(default_factory=dict)  # parent name -> names folded under it
    proofs_compared: bool = False  # both sides carry `semhash`'s proof-relevant hashes
    # Module rows, by module. Rendering reads their `src` to tell whether a file is in the diff.
    bmods: dict = field(default_factory=dict)
    hmods: dict = field(default_factory=dict)
    # The fields the two dumps were compared on, or None for every field (`has`).
    fields: frozenset | None = None

    def add(self, cls: str, item: Item) -> None:
        self.items[cls].append(item)

    def title(self, cls: str) -> str:
        """The class's heading, for the fields compared."""
        if cls in WITHOUT_T and not has(self.fields, "t"):
            return WITHOUT_T[cls][0]
        return CLASSES[cls][0]

    def count_words(self, cls: str) -> tuple[str, str]:
        if cls in WITHOUT_T and not has(self.fields, "t"):
            return WITHOUT_T[cls][1]
        return COUNT_WORDS[cls]

    def count(self, *classes: str) -> int:
        return sum(len(self.items.get(c, [])) for c in classes)

    def warnings(self) -> list[tuple[str, Item]]:
        return [(c, it) for c in CLASSES for it in self.items.get(c, []) if it.warn]

    def components(self) -> list[str]:
        present = {CLASSES[c][1] for c, its in self.items.items() if its and CLASSES[c][1]}
        return [c for c in COMPONENTS if c in present]

    def shape(self) -> str:
        comps = self.components()
        # A generated dual binds its variables in swapped roles (DESIGN.md, T3), and can declare
        # its universes in another order than the hand-written one did (#44647), so both are
        # part of what a de-duplication looks like rather than a second kind of change.
        if "de-duplication" in comps and set(comps) <= {"de-duplication", "binder permutations",
                                                        "universe reorders"}:
            return "de-duplication"
        # Proofs change alongside almost anything; they shape a PR only when they are all of it.
        if len(comps) > 1 and "proof changes" in comps:
            comps.remove("proof changes")
        if not comps:
            return "no API change"
        return comps[0] if len(comps) == 1 else "mixed: " + " + ".join(comps)

    def shape_key(self) -> str:
        s = self.shape()
        if s == "no API change":
            return "none"
        return COMPONENTS.get(s, "mixed")


def parse_date(s: str | None) -> datetime.date | None:
    try:
        return datetime.date.fromisoformat(s) if s else None
    except ValueError:
        return None


def same_statement(b: dict, h: dict, fields: frozenset | None = None) -> bool:
    """Does `h` state what `b` stated? By rename-invariant hash when both have one, else by
    structural hash or pretty-printed type. Only used to pair declarations up, never to
    excuse a change. Without `t`, or one of the others, no two statements are the same."""
    if b["k"] != h["k"]:
        return False
    if sem_of(b, "st") is not None and sem_of(b, "st") == sem_of(h, "st"):
        return True
    return ((has(fields, "t") and b["t"] == h["t"])
            or (b.get("s") is not None and b.get("s") == h.get("s")))


def statement_keys(r: dict, fields: frozenset | None = None) -> list[tuple]:
    """The keys `same_statement` compares, each tagged with the declaration kind."""
    keys = [("t", r["k"], r["t"])] if has(fields, "t") else []
    if sem_of(r, "st") is not None:
        keys.append(("st", r["k"], sem_of(r, "st")))
    if r.get("s") is not None:
        keys.append(("s", r["k"], r["s"]))
    return keys


def statement_index(rows: dict, fields: frozenset | None = None) -> dict:
    idx = defaultdict(set)
    for n, r in rows.items():
        for k in statement_keys(r, fields):
            idx[k].add(n)
    return idx


def stating(idx: dict, b: dict, fields: frozenset | None = None) -> list[str]:
    """The names in an indexed side that state what `b` states: `same_statement(b, ·)`."""
    return sorted(set().union(*(idx.get(k, ()) for k in statement_keys(b, fields))))


def dep_target(row: dict) -> str | None:
    """Where a deprecated declaration points: its alias target, else its deprecation's."""
    d = row.get("dep")
    return ((row.get("al") or {}).get("of") or d.get("to")) if d else None


ALIAS_ARROWS = {"plain": "→", "forward": "→ (.mp)", "reverse": "→ (.mpr)"}


def points_at(row: dict) -> tuple[str | None, str]:
    """A deprecated declaration's target, and the words for where it points: "alias → T",
    "in favour of T (not an alias)", or "no replacement", with the deprecation's message."""
    dep, al = row["dep"], row.get("al")
    target = dep_target(row)
    if al:
        return target, f"alias {ALIAS_ARROWS[al['k']]} {target}"
    if target:
        return target, f"in favour of {target} (not an alias)"
    text = (dep.get("text") or "").strip()
    return None, (f"no replacement: {text}"
                  if text and text.rstrip(".").lower() != "no replacement" else "no replacement")


KIND_WORDS = {"ax": "an axiom", "def": "a definition", "thm": "a theorem",
              "opaq": "an opaque definition",
              "quot": "a quotient primitive", "ind": "an inductive type",
              "ctor": "a constructor", "rec": "a recursor"}


def short(name: str) -> str:
    """The last component: `Foo.Bar.baz` → `baz`."""
    return name.rsplit(".", 1)[-1]


def namespace(name: str) -> str:
    """All but the last component: `Foo.Bar.baz` → `Foo.Bar`, and `baz` → ``."""
    return name.rsplit(".", 1)[0] if "." in name else ""


def ancestor_in(name: str, names: set) -> str | None:
    """The nearest proper prefix of `name` that is in `names`: `Foo.mk` belongs to `Foo`."""
    p = name
    while "." in p:
        p = p.rsplit(".", 1)[0]
        if p in names:
            return p
    return None


# The names Lean makes for an inductive type `I`, as `I.rec`, and for each of its constructors
# `I.c`, as `I.c.inj`: every suffix that hangs off an inductive type or a constructor in all of
# Mathlib at `d3b6d8f438c` and is never written by hand (`FINDINGS.md`, *The comparator on all
# of `Mathlib`*). A nested inductive type adds `rec_1`, `below_1`, ….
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
    return n in base and n in head and base[n]["k"] != head[n]["k"]


def kinds_changed(base: dict, head: dict, removed: set, added: set) -> dict:
    """The names Lean made for an inductive type that is one on one side only, by that type:
    a structure made an abbreviation loses its `rec`, `casesOn`, … and its constructor's `inj`,
    …, which no one writes, so they go with its change of kind (`kind_change`) and are not
    removals. `NumberField.InfinitePlace.Completion` lost 10 so (mathlib4 `d3b6d8f438c`)."""
    made = defaultdict(list)
    for names, side in ((removed, base), (added, head)):
        for n in sorted(names):
            i = made_for(n, side)
            if i and kind_changed(base, head, i):
                made[i].append(n)
    return dict(made)


def is_instance(row: dict) -> bool:
    return any(a.startswith("instance:") for a in row["a"])


def is_auto_instance(row: dict) -> bool:
    return is_instance(row) and row["n"].rsplit(".", 1)[-1].startswith("inst")


# Attributes whose tag carries a parameter (`instance:PRIO`, `reducibility:[LEVEL]`): a change
# of parameter is one change, not an attribute added and another removed.
PARAMETERISED_ATTRS = ("instance", "reducibility")


def describe_attrs(before: list[str], after: list[str]) -> str:
    """What changed between two attribute lists, in words where a tag carries a parameter:
    "instance priority 1000 → 90", "reducibility reducible → semireducible". Other attributes
    read as before, `+simp −ext`.

    Only global instances are recorded, so losing `instance` may also mean the instance became
    `scoped`; and `semireducible` is the level a declaration has when no tag is recorded.
    `defeq`, the tag `dsimp` reads, is "now used by `dsimp`" or "no longer used by `dsimp`"."""
    def split(tags: list[str]) -> tuple[dict, set]:
        params, plain = {}, set()
        for t in tags:
            kind, sep, p = t.partition(":")
            if sep and kind in PARAMETERISED_ATTRS:
                params[kind] = p.strip("[]")
            else:
                plain.add(t)
        return params, plain

    (bp, bs), (hp, hs) = split(before), split(after)
    out = []
    bi, hi = bp.get("instance"), hp.get("instance")
    if bi and hi and bi != hi:
        out.append(f"instance priority {bi} → {hi}")
    elif hi and not bi:
        out.append("now a global instance" + (f", priority {hi}" if hi != "1000" else ""))
    elif bi and not hi:
        out.append("no longer a global instance")
    br, hr = bp.get("reducibility", "semireducible"), hp.get("reducibility", "semireducible")
    if br != hr:
        out.append(f"reducibility {br} → {hr}")
    dsimp = (DSIMP_GAINED if "defeq" in hs - bs else DSIMP_LOST if "defeq" in bs - hs else "")
    bs, hs = bs - {"defeq"}, hs - {"defeq"}
    tags = [f"+{a}" for a in sorted(hs - bs)] + [f"−{a}" for a in sorted(bs - hs)]
    if tags:
        out.append(" ".join(tags))
    if dsimp:
        out.append(dsimp)
    return "; ".join(out)


DSIMP_GAINED = "now used by `dsimp`"
DSIMP_LOST = "no longer used by `dsimp`"
# A `simp` lemma that loses `defeq` stays in the simp set, so nothing fails: `dsimp` calls that
# used it just stop rewriting with it. Taking `implicit_reducible` off a definition does this
# to the `simps` lemmas that unfold it (#44011, where none did).
DSIMP_LOST_WARNING = ("no longer used by `dsimp`, though still `simp`: `dsimp` calls that "
                      "rewrote with it stop doing so, silently")


def fold_dsimp_gains(delta: "Delta") -> None:
    """List a lemma that is now used by `dsimp`, and changed in nothing else, under the
    definition it is named after (`opMap_τ₁` under `opMap`) when that definition's reducibility
    changed: making a definition `implicit_reducible` makes its `simps` lemmas `@[defeq]`, and
    #44011 did that to 251 lemmas of 69 definitions. The longest such name wins. A loss is never
    folded."""
    its = delta.items.get("attrs", [])
    owners = {it.name: it for it in its if "reducibility " in it.note}
    if not owners:
        return
    kept = []
    for it in its:
        o = (max((o for o in owners if it.name.startswith(o + "_")), key=len, default=None)
             if it.note == DSIMP_GAINED else None)
        if o:
            owners[o].dsimp.append(it.name)
        else:
            kept.append(it)
    delta.items["attrs"] = kept


def reorder_positions(delta: "Delta", n: str) -> tuple[int, ...] | None:
    """Where each of `n`'s binders at the head was at the base, by position: the same for a
    translation as for its source, though the binders' text differs."""
    moved = binder_reorder(delta.base[n].get("s") or "", delta.head[n].get("s") or "")
    if not moved:
        return None
    old, new = moved
    used: list[int] = []
    for b in new:  # a binder can occur twice, as `[Fact p]` might
        used.append(next(i for i, a in enumerate(old) if a == b and i not in used))
    return tuple(used)


# Classes in which a generated translation that changed exactly as its source did is listed
# under the source rather than as a change of its own, and what "exactly" means for each.
FOLD_COPIES = {
    "attrs": lambda delta, src, copy: src.note == copy.note,
    "reordered": lambda delta, src, copy: ((p := reorder_positions(delta, src.name)) is not None
                                           and p == reorder_positions(delta, copy.name)),
}


def fold_copies(delta: "Delta", cls: str) -> None:
    """List each generated translation (`g`, with `x` its source) under its source when both
    are in `cls` and changed the same way: `@[to_additive]` copies an instance's priority, so
    lowering one lowers both, and it translates a statement, so reordering one's arguments
    reorders both (#45083). A chain of translations folds into its first source. A self-dual
    name, whose `x` is itself, folds into nothing. The copy's lemmas now used by `dsimp`
    (`fold_dsimp_gains`) go with it, into the source's `dsimp`: `down_Rel` with `down`, under
    `up` (#45277), named after the copy (`dsimp_by_owner`)."""
    its = {it.name: it for it in delta.items.get(cls, [])}
    if not its:
        return

    def source(n: str) -> str | None:
        r = delta.head.get(n, {})
        x = r.get("x")
        return (x if r.get("g") and x in its and x != n and not its[n].warn
                and FOLD_COPIES[cls](delta, its[x], its[n]) else None)

    root = {}
    for n in its:
        seen, p = [n], n
        while (q := source(p)) and q not in seen:
            seen.append(q)
            p = q
        root[n] = n if q else p  # a cycle: fold nothing
    for n, r in root.items():
        if r != n:
            its[r].copies.append(n)
            its[r].dsimp += its[n].dsimp
    delta.items[cls] = [it for it in delta.items[cls] if root[it.name] == it.name]


# A structure's projection binds the structure as `self`: `[self : c.TensorSigns]` for a
# class, `(self : Foo)` otherwise.
SELF_BINDER = re.compile(r"[\[(]self : ")


def fold_made_for_fields(delta: "Delta") -> None:
    """List a structure's constructor, and what Lean made for the structure (`made_for`),
    under its field whose statement changed, when they changed in nothing but their statements
    and bodies. A field is in the constructor's type, and so in `rec`'s, `casesOn`'s, …, and in
    some of their bodies: #45277 restated `TensorSigns.ε'_succ`, one line, and 7 such names
    changed 5 statements and 5 bodies with it. The constructor goes with them, since
    `structure` makes it from the fields.

    A field is a name whose statement binds its structure as `self` on both sides, and whose
    structure's one constructor's statement changed too. With two fields of one structure
    restated, which one a name changed with is not said, and nothing is folded. The
    structure's own row is not read: a pruned dump keeps it only when it differs
    (`pruneDumps.py`), so `made_for` is asked of rows that say only what is known."""
    stmts = {it.name: it for it in delta.items.get("statement", [])}
    fields = defaultdict(list)
    for n, it in stmts.items():
        if (namespace(n) and SELF_BINDER.search(delta.base[n].get("s") or "")
                and SELF_BINDER.search(delta.head[n].get("s") or "")):
            fields[namespace(n)].append(it)
    if not fields:
        return
    where = defaultdict(set)  # the classes each name is listed in
    for cls, its in delta.items.items():
        for it in its:
            where[it.name].add(cls)
    folded: set[str] = set()
    for s, fs in fields.items():
        ctors = [n for n in stmts if namespace(n) == s and delta.head[n]["k"] == "ctor"]
        if len(fs) != 1 or len(ctors) != 1:
            continue
        known = {s: {"k": "ind"}, ctors[0]: {"k": "ctor"}}
        made = sorted(n for n in where
                      if (n == ctors[0] or made_for(n, known) == s)
                      and where[n] <= {"statement", "value"}
                      and not (n in stmts and (stmts[n].note or stmts[n].warn)))
        if made:
            fs[0].made_by_lean, fs[0].structure = made, s
            folded.update(made)
    for cls in ("statement", "value"):
        if cls in delta.items:
            delta.items[cls] = [it for it in delta.items[cls] if it.name not in folded]


def dsimp_by_owner(it: Item) -> dict[str, list[str]]:
    """`it.dsimp` by the name each lemma is named after, `it` or one of its `copies`, in that
    order, as `fold_dsimp_gains` chose it: the longest."""
    names = [it.name, *it.copies]
    out: dict[str, list[str]] = {}
    for n in it.dsimp:
        out.setdefault(max((o for o in names if n.startswith(o + "_")), key=len,
                           default=it.name), []).append(n)
    return {o: out[o] for o in names if o in out}


def translation_partners(decls: dict) -> dict:
    """name -> names related to it by `to_additive` / `to_dual`, in either direction."""
    out = defaultdict(set)
    for n, r in decls.items():
        if r.get("x"):
            out[n].add(r["x"])
            out[r["x"]].add(n)
    return out


def check_since(dep: dict, date: datetime.date | None, item: Item) -> None:
    since = dep.get("since")
    if not since:
        item.warn = item.warn or "no `since` date"
        return
    d = parse_date(since)
    if d is None:
        item.warn = item.warn or f"malformed `since` date {since!r}"
        return
    if date is None:
        return
    if d > date:
        item.warn = item.warn or f"`since` {since} is after the PR's date {date}"
    elif (date - d).days > STALE_SINCE_DAYS:
        item.note += f"; `since` is {(date - d).days} days before the PR"


# ------------------------------------------------------------------ the passes
#
# `compare` runs the passes below in the order they are written. Each explains some of the
# names that differ and leaves the rest to the passes after it, so the order is part of what
# they say: a removed name is a deprecated alias renamed before it is a removal, and a rename
# before it is a removal with no deprecation. What one pass leaves for the next is in `Work`,
# and each pass's docstring names the classes it adds to.


@dataclass
class Work:
    """What the passes of `compare` share. The first block is set once, before any pass; a
    pass fills in or narrows the second, and reads only what the passes before it left."""
    delta: Delta
    date: datetime.date | None
    cutoff: datetime.date | None
    removed: set  # names at the base only
    added: set    # names at the head only
    newly: set    # names on both sides that are deprecated at the head only
    head_stmts: dict  # `statement_index` of the head
    # inductive type -> what Lean made for it, gone or new with its change of kind
    # (`kinds_changed`), which are in neither `removed` nor `added`
    made: dict

    # added names that a new deprecation explains: its target, the name that states what the
    # old name did, and their translations and sub-declarations (`new_deprecations`)
    accounted: set = field(default_factory=set)
    # removed deprecated name -> the new deprecated name it became (`pair_renamed_deprecations`)
    dep_renamed: dict = field(default_factory=dict)
    # removed names that no pass has explained yet, sorted (from `explained_removals`)
    unexplained: list = field(default_factory=list)
    # added names that no pass has explained yet (from `explained_removals`)
    unmatched: set = field(default_factory=set)
    # surviving name -> its statement diff, where the statement really changed (T4), and for
    # some of those the new name that now states what it did (`changed_statements`)
    changed: dict = field(default_factory=dict)
    moved_to: dict = field(default_factory=dict)
    # changed name -> the removed name whose statement it now has (`shuffled_renames`)
    took_over: dict = field(default_factory=dict)
    # new names already deprecated that a rename's warning names (`misnamed_aliases`)
    hinted: set = field(default_factory=set)

    @property
    def base(self) -> dict:
        return self.delta.base

    @property
    def head(self) -> dict:
        return self.delta.head

    def has(self, *names: str) -> bool:
        return has(self.delta.fields, *names)

    def tier(self, n: str) -> tuple[str, str]:
        """The statement tier of a name on both sides."""
        return statement_tier(self.base[n], self.head[n], self.delta.fields)

    def same_statement(self, b: dict, h: dict) -> bool:
        return same_statement(b, h, self.delta.fields)


def compare(base: dict, head: dict, bmods: dict, hmods: dict,
            date: datetime.date | None = None, cutoff: datetime.date | None = None,
            fields: frozenset | None = None) -> Delta:
    """Classify every difference between two dumps. `fields` are the fields they are compared
    on, and the rows must be `Row`s with no others (`project`); `None` is every field."""
    delta = Delta(base, head, bmods=bmods, hmods=hmods, fields=fields)
    # Only claim proofs were compared if every theorem has a proof hash, and some row has one.
    # (`pf` is legitimately null for a declaration with no value, such as an inductive.)
    # Without the second, dumps with no theorem claim it vacuously: #45667's, pruned to its 17
    # changed definitions, read "and no proof term either" at steps 2a and 2b, which compare
    # no proof.
    rows = [*base.values(), *head.values()]
    hashed = [sem_of(r, "pf") is not None or sem_of(r, "h") is not None for r in rows]
    delta.proofs_compared = any(hashed) and all(
        h or r["k"] != "thm" for r, h in zip(rows, hashed))
    bn, hn = set(base), set(head)
    made = kinds_changed(base, head, bn - hn, hn - bn)
    gone = {n for ns in made.values() for n in ns}
    w = Work(delta, date, cutoff, removed=bn - hn - gone, added=hn - bn - gone,
             newly={n for n in bn & hn if not base[n].get("dep") and head[n].get("dep")},
             head_stmts=statement_index(head, fields), made=made)
    # Deprecations first: they explain both removals (none) and additions (the targets).
    new_deprecations(w)
    pair_renamed_deprecations(w)
    explained_removals(w)
    # These four pair a name with the name that states what it did, which takes `t`.
    # Without it a rename stays a removal and an addition.
    if w.has("t"):
        changed_statements(w)
        renames(w)
        shuffled_renames(w)
        renames_aliased_elsewhere(w)
    removals(w)
    misnamed_aliases(w)
    additions(w)
    namespace_slips(w)
    surviving_names(w)
    modules(w)
    fold_made_for_fields(delta)
    fold_dsimp_gains(delta)
    for cls in FOLD_COPIES:
        fold_copies(delta, cls)
    return delta


# -- names that gained a deprecation


def new_deprecations(w: Work) -> None:
    """A name on both sides, deprecated at the head only: `deprecated`, with everything about
    the name reported there, so `surviving_names` skips it. Fills `accounted`."""
    for n in sorted(w.newly):
        it = new_deprecation(w, n)
        it.made_by_lean = w.made.get(n, [])  # a structure kept as a deprecated alias
        w.delta.add("deprecated", it)
    # Translations and sub-declarations of a new name come with it.
    for a in sorted(w.added):
        if w.head[a].get("x") in w.accounted or ancestor_in(a, w.accounted):
            w.accounted.add(a)


def new_deprecation(w: Work, n: str) -> Item:
    """The item for one newly deprecated name: where it points, then the checks that it
    stands in for the name as it was."""
    b, h = w.base[n], w.head[n]
    dep, al = h["dep"], h.get("al")
    target, note = points_at(h)
    it = Item(n, note, since=dep.get("since") or "", refs=[target] if target else [])
    if target and target in w.added:
        it.note += " (new name)"
        w.accounted.add(target)
    elif target and target in w.head:
        it.note += " (existing name)"
    if target and w.head.get(target, {}).get("dep"):
        onward = dep_target(w.head[target])
        it.note += f"; {target} is itself deprecated" + (f" → {onward}" if onward else "")
        if onward:
            it.refs.append(onward)
    wrote_protected = check_old_statement(w, n, target, it)
    if target in w.head and al and al["k"] == "plain":
        t = w.head[target]
        lost = set(b["a"]) - set(t["a"]) - set(h["a"])
        if lost:
            it.warn = it.warn or f"attributes not carried over to {target}: {sorted(lost)}"
        if b["d"] and not t["d"]:
            it.warn = it.warn or f"docstring not carried over to {target}"
    # The deprecated name stands in for the old one, so it should be as visible: dropping
    # `protected` lets `open Foo` bring the short name into scope, where it can clash with
    # a root name. Gaining it is noted only: `@[to_additive] protected alias` makes both
    # copies protected, as #45735 did for a pair of fields only one of which had been.
    if b["p"] and not h["p"] and not wrote_protected:
        # The word and where it goes, not the line: inside `namespace Foo` the alias is
        # `protected alias old := Foo.new`, as a reviewer of #45865 wrote it, and at the root
        # `protected alias Foo.old := Foo.new`, as #45788 has it. Each is wrong in the other
        # place, the first an error, and a dump does not say where the alias is written.
        fix = "write `protected` before `alias`" if al else "keep it `protected`"
        why = (f"no longer `protected`, so `open {namespace(n)}` now brings `{short(n)}` "
               f"into scope; {fix}")
        it.warn = f"{it.warn}; also {why}" if it.warn else why
    elif h["p"] and not b["p"]:
        it.note += "; `protected` now, though the old name was not"
    check_since(dep, w.date, it)
    return it


def check_old_statement(w: Work, n: str, target: str | None, it: Item) -> bool:
    """Backwards compatibility, the first deprecation check: the old name must still mean
    what it meant. Sets the item's tier, and its warning where the statement under the old
    name differs. Returns whether the warning already says to write `protected alias`."""
    b, h = w.base[n], w.head[n]
    al = h.get("al")
    tier, detail = w.tier(n)
    it.tier = tier
    if tier in ("T1", "T1s") and (u := universe_reorder(b, h)):
        it.note += f"; the old name's {describe_universe_reorder(*u)}"
    if tier == "T3":
        it.warn = f"statement under the old name has {detail}"
    elif tier == "T3r":
        it.warn = f"the old name's arguments are reordered: {detail}"
    elif tier == "T4u":
        it.warn = f"the old name's universes changed: {detail}"
        it.detail = statement_detail(b, h)
    if tier != "T4":
        return False
    it.detail = detail
    # If another name now states what the old name did, the deprecation most likely
    # points at the wrong declaration, and naming that one says more than a diff.
    # #45536: inside `namespace Foo`, `alias nnnorm_map := nnNorm_map` skips the
    # `protected` `Foo.nnNorm_map` and resolves to the root lemma. Only new names are
    # searched: an unchanged declaration is not read, so that a pruned dump
    # (`pruneDumps.py`) classifies as the full one does.
    s = next((a for a in stating(w.head_stmts, b, w.delta.fields)
              if a in w.added and a not in (n, target) and not w.head[a].get("dep")), None)
    if not s:
        it.warn = "statement under the old name changed"
        return False
    it.old_stmt_at = s
    it.refs.append(s)
    w.accounted.add(s)
    if al and target in w.head:
        tk = w.head[target]["k"]
        lead = (f"alias of {target}, {KIND_WORDS.get(tk, tk)}" if tk != b["k"]
                else f"alias of {target}, which states something else")
    else:
        lead = "statement changed"
    it.warn = f"{lead}; {s} (new) states what the old name did"
    # Say why, and what to write. A `protected` name is reached only qualified, so
    # inside its namespace its short name skips it. The author of #45536 took
    # these warnings for false positives until a reviewer said so.
    if al and w.head[s]["p"] and short(target) == short(s):
        it.warn += f", but is `protected`, so the short name `{short(s)}` skips it"
        if namespace(s) == namespace(n):
            kw = "protected alias" if b["p"] else "alias"
            it.warn += f"; write `{kw} {short(n)} := {s}`"
            return b["p"]
        it.warn += "; write it in full"
    return False


# -- names that are gone


def pair_renamed_deprecations(w: Work) -> None:
    """Older deprecated aliases renamed. Fills `dep_renamed`, and adds to no class:
    `explained_removals` lists the pairs.

    A rename's find-and-replace also matches deprecated aliases whose own names contain the
    old word, and renames them: in #45735, `enorm_eq_nnnorm`, deprecated six days before,
    became `eNorm_eq_nnnorm`. The old name, which code may still use, is gone, and the new one
    arrives deprecated. Pair a removed deprecated name with a new deprecated name that states
    what it did and points where it did, or where its target now points. Without `s` or
    `semhash` (rollout step 2), a renamed constant in the statement changes its type hash on
    one side only, so two plain aliases, each stating what its target states on its own side,
    also count as stating the same. Only the two names and their targets are read, all of
    which a pruned dump (`pruneDumps.py`) keeps.

    Without `t`, the two are paired on where they point alone, if they are of one kind."""
    base, head = w.base, w.head

    def plain_alias_of(side: dict, r: dict, t: str | None) -> bool:
        return ((r.get("al") or {}).get("k") == "plain" and t in side
                and side[t]["k"] == r["k"] and side[t]["t"] == r["t"])

    def states_the_same(b: dict, a: str, bt: str | None, ht: str | None) -> bool:
        if not w.has("t"):
            return b["k"] == head[a]["k"]
        return (w.same_statement(b, head[a])
                or (plain_alias_of(base, b, bt) and plain_alias_of(head, head[a], ht)))

    born = [a for a in sorted(w.added) if head[a].get("dep") and a not in w.accounted]
    for n in sorted(w.removed):
        b = base[n]
        if not b.get("dep") or b.get("rs"):
            continue
        bt = dep_target(b)
        onward = dep_target(head[bt]) if bt in head else None
        cands = [a for a in born if a not in w.dep_renamed.values()
                 and (ht := dep_target(head[a])) in {bt, onward or bt}
                 and states_the_same(b, a, bt, ht)]
        if cands:
            since = b["dep"].get("since")
            w.dep_renamed[n] = next((a for a in cands if head[a]["dep"].get("since") == since),
                                    cands[0])


def explained_removals(w: Work) -> None:
    """The removed names that need no pairing to explain: `aux`, `dep-renamed` and
    `dep-removed`. Sets `unexplained` to the rest, less the sub-declarations of a removed
    declaration, and `unmatched` to the added names that could be what one of them became."""
    base, head, cutoff = w.base, w.head, w.cutoff
    rest = []
    for n in sorted(w.removed):
        r = base[n]
        if r.get("rs"):
            w.delta.add("aux", Item(n, "removed"))
        elif n in w.dep_renamed:
            a, d = w.dep_renamed[n], r["dep"]
            t, hs = dep_target(head[a]), head[a]["dep"].get("since") or ""
            it = Item(n, f"now {a}, deprecated {hs or '(no date)'}" + (f" → {t}" if t else ""),
                      since=hs, refs=[x for x in (a, t) if x])
            since = parse_date(d.get("since"))
            if cutoff and since and since <= cutoff:
                it.warn = (f"deprecated alias renamed to {a}; deprecated {d['since']}, before the "
                           f"cutoff {cutoff}, so remove {a} rather than restore the old name")
            else:
                it.warn = (f"deprecated alias renamed to {a}, so code using the old name now fails "
                           "instead of warning; keep the old name")
            w.delta.add("dep-renamed", it)
        elif r.get("dep"):
            d = r["dep"]
            it = Item(n, f"deprecated {d.get('since') or '(no date)'}"
                         + (f" → {d['to']}" if d.get("to") else ""), since=d.get("since") or "",
                      refs=[d["to"]] if d.get("to") else [])
            since = parse_date(d.get("since"))
            if cutoff and since and since > cutoff:
                it.warn = f"deprecated {d['since']}, after the cutoff {cutoff}"
            w.delta.add("dep-removed", it)
        else:
            rest.append(n)
    # Sub-declarations of a removed declaration go with it (`Foo.mk` with `Foo`).
    for n in rest:
        p = ancestor_in(n, w.removed)
        if p:
            w.delta.folded.setdefault(p, []).append(n)
        else:
            w.unexplained.append(n)
    renamed_to = set(w.dep_renamed.values())
    w.unmatched = {a for a in w.added
                   if a not in w.accounted and a not in renamed_to and not head[a].get("rs")}


def changed_statements(w: Work) -> None:
    """Fills `changed` and `moved_to`, and adds to no class: `surviving_names` lists them.

    A surviving name whose statement really changed (T4). If a new name now states what it
    used to, the old meaning moved away and callers of the old name silently get a different
    lemma -- the shape of a name shuffle such as `foo` → `foo_univ`, `foo'` → `foo`.

    Without `s` (rollout step 2b) a type hash that differs has no tier, since an instance path
    or a renamed constant moves it too, and the name is held back. Unless a new name has the
    old hash: neither of those puts the old statement, hash for hash, under another name, so
    such a name is changed (T4) all the same. On the recordings that is #38489's
    `ENNReal.tsum_biUnion` and nothing else, of about 2,750 held back."""
    base, head = w.base, w.head
    held = []
    for n in sorted(set(base) & set(head)):
        if n not in w.newly:
            tier, detail = w.tier(n)
            if tier == "T4":
                w.changed[n] = detail
            elif tier == UNKNOWN[0] and w.has("t") and base[n]["t"] != head[n]["t"]:
                held.append(n)
    for n in [*w.changed, *held]:
        a = next((a for a in sorted(w.unmatched) if w.same_statement(base[n], head[a])), None)
        if a:
            w.moved_to[n] = a
            w.unmatched.discard(a)
            w.changed.setdefault(n, "")


def renames(w: Work) -> None:
    """An unexplained removal matching an unmatched addition is a rename: `inst-renamed`,
    `inst-named`, `dep-misnamed` or `renamed`, by what the two names are. Match by
    rename-invariant hash when there is one, then by structural hash, then by pretty-printed
    statement."""
    base, head = w.base, w.head
    for key in (lambda r: sem_of(r, "st"), lambda r: r["t"], lambda r: r.get("s")):
        by_key = defaultdict(list)
        for a in sorted(w.unmatched):
            k = key(head[a])
            if k is not None:
                by_key[(head[a]["k"], k)].append(a)
        still = []
        for n in w.unexplained:
            k = key(base[n])
            lst = by_key.get((base[n]["k"], k)) if k is not None else None
            if not lst:
                still.append(n)
                continue
            a = lst.pop(0)
            w.unmatched.discard(a)
            if is_auto_instance(base[n]) and is_auto_instance(head[a]):
                w.delta.add("inst-renamed", Item(n, f"now {a}", refs=[a]))
            elif is_instance(base[n]) and is_instance(head[a]):
                w.delta.add("inst-named", Item(n, f"now {a}", refs=[a]))
            elif head[a].get("dep"):
                # The statement lives on under a new name, but the deprecated alias meant
                # to keep the old name working was made under a third name. #45536:
                # `@[to_additive (attr := deprecated)] alias nnnorm_mul_le' := …` makes
                # the additive alias `nnnorm_add_le'`, not the old `nnnorm_add_le`.
                t = dep_target(head[a])
                w.unmatched.discard(t)
                x = head[a].get("x") if head[a].get("g") else None
                w.delta.add("dep-misnamed", Item(
                    n, (f"now {t}; " if t else "") + f"deprecated alias made as {a} instead",
                    refs=[r for r in (t, a, x) if r],
                    warn=f"no deprecated alias; one was made as {a}" + (f" → {t}" if t else "")
                    + " instead" + (f", generated from {x}" if x else "")))
            else:
                w.delta.add("renamed", Item(n, f"now {a}", refs=[a], warn=f"renamed to {a} "
                                            "with no deprecated alias left behind"))
        w.unexplained = still


def shuffled_renames(w: Work) -> None:
    """The other half of a shuffle: a removed name whose statement now lives under a name that
    survived but changed. `renamed`; fills `took_over`."""
    still = []
    for n in w.unexplained:
        c = next((c for c in w.changed if w.same_statement(w.base[n], w.head[c])), None)
        if c:
            w.took_over.setdefault(c, n)
            w.delta.add("renamed", Item(n, f"now {c}, an existing name whose statement changed",
                                        refs=[c], warn=f"renamed onto {c}, which used to state "
                                        "something else, with no deprecated alias left behind"))
        else:
            still.append(n)
    w.unexplained = still


def renames_aliased_elsewhere(w: Work) -> None:
    """A removed name whose statement now lives under a new name that a deprecation already
    points at, from an existing name that used to state something else: `renamed`.

    `new_deprecations` took the new name as that deprecation's target, so `renames` never saw
    it, and the old name read as removed with no word of where it went. #45735 at `9b01678`:
    `add_deprecations.sh` gave two lemmas renamed on consecutive lines one alias, from the
    second old name to the first new one, `alias enorm_lt_coe := coe_le_eNorm`, so
    `coe_le_enorm` had no alias, and the one meant for it was under its neighbour's name.
    Only an alias whose own statement changed (T4) counts: one that states what it did is the
    deprecation of a duplicate, and says nothing of this name."""
    base, head = w.base, w.head
    aliases = defaultdict(list)
    for it in w.delta.items.get("deprecated", []):
        t = dep_target(head[it.name]) if it.name in w.newly and it.tier == "T4" else None
        if t in w.added and not head[t].get("dep"):
            aliases[t].append(it.name)
    still = []
    for n in w.unexplained:
        t = next((t for t in sorted(aliases) if w.same_statement(base[n], head[t])), None)
        if t is None:
            still.append(n)
            continue
        a = aliases.pop(t)[0]
        w.delta.add("renamed", Item(
            n, f"now {t}; the alias pointing there is {a}", refs=[t, a],
            warn=f"renamed to {t} with no deprecated alias left behind; the alias pointing "
                 f"there is {a}, an existing name that used to state something else"))
    w.unexplained = still


def removals(w: Work) -> None:
    """What is left of the removed names: `removed`, each flagged. Without `t`, renamed names
    are among them, and a removed instance is listed and not flagged, since a renamed
    instance needs no deprecation."""
    base, head = w.base, w.head
    partners = translation_partners(base)
    # Sources that are a head row's new `x`: their attribute makes or names another name now,
    # a new one or one that existed. A row whose `x` changed differs, so `pruneDumps.py`
    # keeps it.
    new_sources = {r["x"] for k, r in head.items()
                   if r.get("x") and r["x"] != base.get(k, {}).get("x")}
    for n in w.unexplained:
        if is_instance(base[n]) and not w.has("t"):
            w.delta.add("removed", Item(n, "an instance, removed or renamed"))
            continue
        # Without `t` (and so not an instance), a rename reads as this removal and an addition.
        gone = "removed" if w.has("t") else "removed or renamed"
        it = Item(n, "", warn="instance removed without a deprecation; decide whether one is "
                  "needed" if is_instance(base[n]) else f"{gone} without a deprecation")
        dep_partners = sorted(p for p in partners.get(n, ()) if head.get(p, {}).get("dep"))
        src = base[n].get("x") if base[n].get("g") else None
        if dep_partners:
            it.warn += f" (its translation {dep_partners[0]} did get one)"
            it.refs = dep_partners[:1]
        elif src in head and not head[src].get("dep") and src not in new_sources:
            # A generated name whose source survives and translates to nothing: the attribute
            # line was deleted. #45865 at `e9b576f` deleted `@[to_dual (attr := simp)]`, which
            # reads as this removal and a "−simp" on the source. Only the generated side has
            # the pair's `x`, so a source that still had the attribute would be some head row's
            # new `x`. Which attribute it was, `x` does not say. Every row read here is kept by
            # `pruneDumps.py`: the source, as this row's `x`, and every row whose `x` changed.
            it.warn += (f"; it was generated from {src}, which no longer has the translation "
                        "attribute that made it")
            it.refs = [src]
        w.delta.add("removed", it)


# -- names that are new


def misnamed_aliases(w: Work) -> None:
    """Adds to the warning of a `renamed` item, and to no class.

    A rename left with no alias, beside a new name that arrives deprecated in favour of the
    rename's target: most likely the alias, written under a name that never existed. #45865
    at `dd66210` renamed `Dense.denseRange_val` to `Dense.denseRange_subtypeVal` and wrote
    `alias Dense.denseRange_subtype_val`. Only the warning, which already flags the rename,
    asks; the new name is still listed, as a new name already deprecated. Had the rename been
    matched with the alias rather than with its target, it would read as an alias made under
    another name."""
    born_to = defaultdict(list)
    for a in sorted(w.unmatched):
        if w.head[a].get("dep") and (t := dep_target(w.head[a])):
            born_to[t].append(a)
    for it in w.delta.items.get("renamed", []):
        if born_to.get(it.refs[0]):
            m = born_to[it.refs[0]].pop(0)
            it.warn += (f"; {m}, new and already deprecated, points there: was that meant to be "
                        "this name?")
            it.refs.append(m)
            w.hinted.add(m)


def additions(w: Work) -> None:
    """What is left of the added names: `added`, or `added-deprecated` for one that arrives
    deprecated, and `aux` for a reserved name.

    A deprecated name keeps an old name working, so a new name that arrives deprecated, and
    that no removed name explains (`dep-renamed`, `dep-misnamed`), is a name restored, as
    #45070 restored #38489's `ENNReal.tsum_biUnion'`, or an alias written under a name that
    never existed, as #46064's `MeasureTheory.mem_Lp_iff_eLpNorm_lt_top` was. Either way the
    reviewer's question is why it exists, which is not a question about a name that gained a
    deprecation, so these are a class apart from `deprecated`. Listed, not flagged: #45070's
    is deliberate."""
    head = w.head
    for a in sorted(w.unmatched):
        r = head[a]
        p = ancestor_in(a, w.unmatched)
        if p:
            w.delta.folded.setdefault(p, []).append(a)
            continue
        gen = r.get("x") and r.get("g")
        if r.get("dep"):
            d = r["dep"]
            target, note = points_at(r)
            it = Item(a, note, since=d.get("since") or "", refs=[target] if target else [])
            if target and target not in head:
                it.note += " (target not in the dumped modules)"
            if gen:
                it.note += f"; generated from {r['x']}"
                it.refs.append(r["x"])
            check_since(d, w.date, it)
            w.delta.add("added-deprecated", it)
            continue
        w.delta.add("added", Item(a, f"generated from {r['x']}" if gen else "",
                                  refs=[r["x"]] if gen else []))
    for a in sorted(w.added - w.unmatched - w.accounted):
        if head[a].get("rs"):
            w.delta.add("aux", Item(a, "added"))


def namespace_slips(w: Work) -> None:
    """Adds to the warning of a `removed` or `renamed` item, or to the note of an
    `added-deprecated` one, and to no class.

    A new name already deprecated, beside a name this PR removes or deprecates that differs
    from it only in namespace: most likely the alias meant for that name, written in the wrong
    namespace. #46064 at `4293ee9` removed `MeasureTheory.Lp.mem_Lp_iff_eLpNorm_lt_top` and,
    inside `namespace MeasureTheory`, wrote `alias mem_Lp_iff_eLpNorm_lt_top`, a name that
    never existed, pointing at a `MemLp` lemma. Nothing but the names ties the two, so this
    asks and does not join them. A removal left with no alias gets the question in its
    warning; once the name is deprecated, as at #46064's head, the stray alias gets a note,
    since all that is left is a name no one used. Removals come first, and each name pairs
    once. A name a rename's warning already names (`misnamed_aliases`) is skipped, and so is
    a generated one: a translation that keeps the last component, as `to_additive` does across
    namespaces, would pair with its own source, and `dep-misnamed` covers the generated slips
    that matter (the user, 2026-11-18). Of the 35 recordings, it fires on #46064 at both
    commits, and at step 2a, where no rename is paired, on #45865 at `dd66210` too: its alias
    `Dense.denseRange_subtype_val`, meant for `Dense.denseRange_val`, is noted beside the root
    `denseRange_subtype_val`, which the PR deprecates. It also fires on `46064-translated`, a
    commit made for the purpose, whose two `to_additive` aliases it skips: without the skip,
    the removal there would name the stray alias's copy, and the renamed name's copy would be
    noted beside its own source."""
    head = w.head
    born = defaultdict(list)
    for it in w.delta.items.get("added-deprecated", []):
        if it.name not in w.hinted and not head[it.name].get("g"):
            born[short(it.name)].append(it)
    if not born:
        return
    # A removal not flagged (an instance at step 2a) is not asked about.
    for cls in ("removed", "renamed"):
        for it in w.delta.items.get(cls, []):
            if it.warn and born.get(short(it.name)):
                b = born[short(it.name)].pop(0)
                it.warn += (f"; {b.name}, new and already deprecated, differs from it only in "
                            "namespace: was that meant to be this name?")
                it.refs.append(b.name)
    for it in w.delta.items.get("deprecated", []):
        if born.get(short(it.name)):
            b = born[short(it.name)].pop(0)
            b.note += f"; {it.name}, deprecated here too, differs from it only in namespace"
            b.refs.append(it.name)


# -- names on both sides


def surviving_names(w: Work) -> None:
    """A name on both sides, compared field by field: every class not named above. A newly
    deprecated name is skipped, since everything about it is reported on its deprecation."""
    for n in sorted(set(w.base) & set(w.head)):
        if n in w.newly:
            continue
        deprecation_changes(w, n)
        tier = statement_change(w, n)
        body_and_proof(w, n, tier)
        kind_change(w, n)
        other_fields(w, n)


def deprecation_changes(w: Work, n: str) -> None:
    """`undeprecated`, `dep-retargeted` and `alias-retargeted`."""
    b, h = w.base[n], w.head[n]
    bd, hd = b.get("dep"), h.get("dep")
    if bd and not hd:
        w.delta.add("undeprecated", Item(n, f"was deprecated {bd.get('since')}",
                                         warn="deprecation withdrawn"))
    # An alias re-pointed past a name this PR deprecates or removes, as a rename's
    # find-and-replace does: `foo_old → foo` becomes `foo_old → foo_new`. Whether the name
    # still states the same thing is checked as for any surviving name.
    retargeted = None  # the class it is listed in
    ba, ha = b.get("al"), h.get("al")
    if bd and hd and dep_target(b) != dep_target(h):
        retargeted, bt, ht = "dep-retargeted", dep_target(b), dep_target(h)
    elif not bd and not hd and ba and ha and ba["of"] != ha["of"]:
        # Not deprecated. Whether its name should have been, as one the rename retires, is
        # a naming call: listed, not flagged. #45865's `Measurable.subtype_val`, which a
        # reviewer asked about, read as a docstring reworded until this.
        retargeted, bt, ht = "alias-retargeted", ba["of"], ha["of"]
    if retargeted:
        why = (", which this PR deprecates" if bt in w.newly else
               ", which this PR removes" if bt in w.removed else "")
        note = (f"now → {ht or 'no replacement'} (was → {bt or 'no replacement'}{why})"
                if retargeted == "dep-retargeted" else f"now alias of {ht} (was of {bt}{why})")
        w.delta.add(retargeted, Item(n, note, refs=[r for r in (ht, bt) if r]))


def statement_change(w: Work, n: str) -> str:
    """The class the statement's tier puts the name in, if any: `noise-stmt`, `permuted`,
    `reordered`, `univ-changed`, `univ-reordered` or `statement`. Returns the tier."""
    b, h = w.base[n], w.head[n]
    tier, detail = w.tier(n)
    if tier == UNKNOWN[0] and n in w.moved_to:
        tier = "T4"  # held back, but its old statement is under a new name (`changed_statements`)
    if tier not in ("T1", UNKNOWN[0]):
        w.delta.tiers[tier].append((n, detail))
    if tier == "T2":
        w.delta.add("noise-stmt", Item(n, detail, tier=tier))
    elif tier == "T3":
        w.delta.add("permuted", Item(n, detail, tier=tier))
    elif tier == "T3r":
        w.delta.add("reordered", Item(n, detail, tier=tier))
    elif tier == "T4u":
        w.delta.add("univ-changed", Item(n, detail, detail=statement_detail(b, h), tier=tier))
    elif tier in ("T1", "T1s") and (u := universe_reorder(b, h)):
        w.delta.add("univ-reordered", Item(n, describe_universe_reorder(*u), tier=tier))
    elif tier == "T4" and n in w.moved_to:
        a, k = w.moved_to[n], w.took_over.get(n)
        now = f"now states what {k} did" if k else "now states something else"
        w.delta.add("statement", Item(n, f"its old statement is now {a}"
                                      + (f"; it states what {k} did" if k else ""),
                                      detail=detail, tier=tier, refs=[r for r in (a, k) if r],
                                      old_stmt_at=a, warn=f"{now}; its old statement moved to {a}"))
    elif tier == "T4":
        k = w.took_over.get(n)
        w.delta.add("statement", Item(n, f"now states what {k} did" if k else "", detail=detail,
                                      tier=tier, refs=[k] if k else []))
    return tier


def body_and_proof(w: Work, n: str, tier: str) -> None:
    """`value` and `proof`. Both wait for `semhash`'s fields: a body's hash `v` moves when a
    constant it mentions is renamed, and only `pi` says that nothing else did."""
    b, h = w.base[n], w.head[n]
    if (w.has("v", "pi") and b["v"] != h["v"]
            and not (sem_of(b, "pi") and sem_of(b, "pi") == sem_of(h, "pi"))):
        w.delta.add("value", Item(n))
    # Only `semhash` sees proofs. A theorem whose proof-relevant hash moved while its
    # statement held is the whole content of a golf PR. `semhash` must itself agree the
    # statement held: where it does not but the fingerprint does, its hashes are being
    # thrown by something cosmetic (the order of a universe `max`, #45302), and so would
    # its proof hash be.
    pk = proof_key(b, h)
    if (b["k"] == "thm" and tier in ("T1", "T1s") and pk
            and sem_of(b, "st") == sem_of(h, "st") and sem_of(b, pk) != sem_of(h, pk)):
        w.delta.add("proof", Item(n))


def kind_change(w: Work, n: str) -> None:
    """`kind`: listed, not flagged, with what Lean made for its old or new kind
    (`kinds_changed`). A constructor whose type changed kind with it is not listed again."""
    bk, hk = w.base[n]["k"], w.head[n]["k"]
    if bk == hk or ("ctor" in (bk, hk) and kind_changed(w.base, w.head, namespace(n))):
        return
    w.delta.add("kind", Item(n, f"was {KIND_WORDS.get(bk, bk)}, now {KIND_WORDS.get(hk, hk)}",
                             made_by_lean=w.made.get(n, [])))


def other_fields(w: Work, n: str) -> None:
    """A field that is compared for itself: `attrs`, `doc`, `dedup`, `undedup`, `visibility`,
    `meta`, and `moved`, or `aux` for a reserved name that moved."""
    b, h = w.base[n], w.head[n]
    if b["a"] != h["a"] and (note := describe_attrs(b["a"], h["a"])):
        lost = "defeq" in b["a"] and "defeq" not in h["a"] and "simp" in h["a"]
        w.delta.add("attrs", Item(n, note, warn=DSIMP_LOST_WARNING if lost else ""))
    # An alias's generated docstring, which names its target and so changes when it is
    # re-pointed, has no `d`: only a docstring someone wrote is compared.
    if b["d"] != h["d"]:
        if h["d"] is None:
            w.delta.add("doc", Item(n, "lost", warn="docstring lost"))
        else:
            w.delta.add("doc", Item(n, "added" if b["d"] is None else "reworded"))
    if not b["g"] and h["g"]:
        w.delta.add("dedup", Item(n))
    if b["g"] and not h["g"]:
        w.delta.add("undedup", Item(n))
    if b["p"] != h["p"]:
        w.delta.add("visibility", Item(n, "now protected" if h["p"] else "no longer protected"))
    # `get`, as for `rs`: a row built in a test, a plain `dict`, may leave `mt` out.
    if b.get("mt", False) != h.get("mt", False):
        w.delta.add("meta", Item(n, "now `meta`" if h.get("mt") else "no longer `meta`"))
    if b["m"] != h["m"] and b.get("rs") and h.get("rs"):
        # A reserved name is realised in the first module that needs it, so it follows the
        # proofs that use it, not the source (#44011's `Fork.ext.congr_simp`).
        w.delta.add("aux", Item(n, f"realised in {h['m']} (was {b['m']})",
                                refs=[h["m"], b["m"]]))
    elif b["m"] != h["m"]:
        w.delta.add("moved", Item(n, f"{b['m']} → {h['m']}", refs=[b["m"], h["m"]]))


# -- modules


def modules(w: Work) -> None:
    """`mod-dep-removed`, `mod-removed`, `mod-split`, `mod-added`, `mod-deprecated` and
    `mod-doc`. Reads the `moved` and `added` items, so it runs after them."""
    delta, bmods, hmods = w.delta, w.delta.bmods, w.delta.hmods
    for m in sorted(set(bmods) - set(hmods)):
        dm = bmods[m].get("dm")
        if dm:
            delta.add("mod-dep-removed", Item(m, f"deprecated {dm.get('since') or '(no date)'}",
                                              since=dm.get("since") or ""))
        else:
            delta.add("mod-removed", Item(m, "", warn="module deleted with no `deprecated_module`"))
    # A new module that only receives moved declarations is the other half of a split.
    moved_into = defaultdict(int)
    for it in delta.items.get("moved", []):
        moved_into[delta.head[it.name]["m"]] += 1
    for m in sorted(set(hmods) - set(bmods)):
        fresh = sum(1 for it in delta.items.get("added", []) if delta.head[it.name]["m"] == m)
        if moved_into[m] and not fresh:
            delta.add("mod-split", Item(m, f"receives {moved_into[m]} moved declarations"))
        else:
            delta.add("mod-added", Item(m))
    for m in sorted(set(bmods) & set(hmods)):
        bdm, hdm = bmods[m].get("dm"), hmods[m].get("dm")
        if hdm and not bdm:
            # Every module imports `Init`; the rest name the replacement.
            imp = list(dict.fromkeys(i for i in hmods[m].get("imp", []) if i != "Init"))
            it = Item(m, "now imports " + ", ".join(imp) if imp else "", since=hdm.get("since") or "",
                      refs=imp)
            check_since(hdm, w.date, it)
            delta.add("mod-deprecated", it)
        if bmods[m].get("md") != hmods[m].get("md"):
            delta.add("mod-doc", Item(m, "lost" if hmods[m].get("md") is None else "changed"))


# ----------------------------------------------------------------- summaries


def and_list(xs: list[str]) -> str:
    """`a`, `a and b`, `a, b and c`."""
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]


def since_range(items: list[Item]) -> tuple[str, str] | None:
    ds = sorted(it.since for it in items if it.since)
    return (ds[0], ds[-1]) if ds else None


def span(r: tuple[str, str] | None) -> str:
    return "" if not r else (f" on {r[0]}" if r[0] == r[1] else f" between {r[0]} and {r[1]}")


def not_compared(delta: Delta) -> list[str]:
    """What a headline saying that nothing else changed cannot vouch for, from the fields
    compared: statements without `t`, or with `t` and without `s` when one whose type hash
    differs could not be placed (step 2b, `statement_tier`), and definition bodies without
    `semhash`'s `pi` (`body_and_proof`). Empty with every field."""
    f, base, head = delta.fields, delta.base, delta.head
    gaps = []
    if not has(f, "t") or not has(f, "s") and any(
            base[n].get("t") != head[n].get("t") and statement_tier(base[n], head[n], f) == UNKNOWN
            for n in base.keys() & head.keys()):
        gaps.append("statements")
    if not has(f, "v", "pi"):
        gaps.append("definition bodies")
    return gaps


def or_list(xs: list[str]) -> str:
    """`a`, `a or b`, `a, b or c`."""
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " or " + xs[-1]


def uncompared(xs: list[str]) -> str:
    """" (statements and definition bodies are not compared)", or nothing."""
    return f" ({and_list(xs)} are not compared)" if xs else ""


def headline(delta: Delta) -> str:
    """One sentence describing the shape, for the top of the comment. Where it says that
    nothing else changed, it names what was not compared (`not_compared`), and leaves out of
    what it lists as unchanged a statement that was not compared."""
    shape = delta.shape()
    gaps = not_compared(delta)
    statement = [] if "statements" in gaps else ["statement"]
    if shape == "no API change":
        what = or_list(["declaration", *statement, "attribute", "docstring"])
        if delta.proofs_compared:
            return f"No {what} changed, and no proof term either{uncompared(gaps)}."
        return f"No {what} changed{uncompared([*gaps, 'theorem proofs'])}."
    if shape == "proof changes":
        n = delta.count("proof")
        return (f"Only proofs changed: {n} theorem{'s' * (n != 1)}, with no "
                f"{or_list([*statement, 'attribute', 'docstring'])} changing{uncompared(gaps)}.")
    if shape == "deprecation removal":
        n, m = delta.count("dep-removed"), delta.count("mod-dep-removed")
        what = f"{n} declaration{'s' * (n != 1)}" if n else ""
        if m:
            what += (" and " if what else "") + f"{m} module{'s' * (m != 1)}"
        r = since_range(delta.items["dep-removed"] + delta.items["mod-dep-removed"])
        return f"{what} removed, all deprecated{span(r)}."
    if shape == "deprecations":
        its = delta.items["deprecated"]
        new = sum("(new name)" in it.note for it in its)
        bare = sum(it.note.startswith("no replacement") for it in its)
        old = len(its) - new - bare
        parts = [f"{k} renamed" for k in [new] if k] + [f"{k} in favour of existing names"
                                                         for k in [old] if k]
        parts += [f"{k} without a replacement" for k in [bare] if k]
        md, rp = delta.count("mod-deprecated"), delta.count("dep-retargeted")
        born = delta.count("added-deprecated")
        clauses = []
        if its or md:
            clauses.append(f"{len(its)} declaration{'s' * (len(its) != 1)} deprecated"
                           + (f" ({', '.join(parts)})" if parts else "")
                           + (f", and {md} module{'s' * (md != 1)}" if md else ""))
        if born:
            clauses.append(f"{born} {delta.count_words('added-deprecated')[born != 1]}")
        if rp:
            clauses.append(f"{rp} older deprecation{'s' * (rp != 1)} re-pointed")
        return "; ".join(clauses) + f"; nothing else changed{uncompared(gaps)}."
    if shape == "additions":
        n = delta.count("added")
        return f"{n} new declaration{'s' * (n != 1)}; nothing existing changed{uncompared(gaps)}."
    if shape == "moves":
        n = delta.count("moved")
        return (f"{n} declaration{'s' * (n != 1)} moved between modules, otherwise unchanged"
                f"{uncompared(gaps)}.")
    if shape == "de-duplication":
        n = delta.count("dedup")
        return (f"{n} declaration{'s are' if n != 1 else ' is'} now generated by a translation "
                f"attribute; no {or_list(['name', *statement, 'attribute', 'docstring'])} was "
                f"lost{uncompared(gaps)}.")
    def extra(its: list[Item]) -> str:
        parts = folded_counts(its)
        return f" ({'; '.join(parts)})" if parts else ""

    counts = [f"{len(its)} {delta.count_words(c)[len(its) != 1]}{extra(its)}"
              for c in CLASSES if (its := delta.items.get(c)) and CLASSES[c][1]]
    return "; ".join(counts) + "."


def folded_counts(its: list[Item]) -> list[str]:
    """What the items carry beside themselves, counted: "+1 generated copy", "+494 lemmas now
    used by `dsimp`"."""
    parts = []
    if k := sum(len(it.copies) for it in its):
        parts.append(f"+{k} generated cop{'y' if k == 1 else 'ies'}")
    if k := sum(len(it.dsimp) for it in its):
        parts.append(f"+{k} lemma{'s' * (k != 1)} now used by `dsimp`")
    return parts


# ------------------------------------------------------------------ text report


def report(delta: Delta, args) -> None:
    print(f"base {args.base}: {len(delta.base)} declarations")
    print(f"head {args.head}: {len(delta.head)} declarations")
    print(f"SHAPE: {delta.shape()}")
    print(f"       {headline(delta)}")
    warns = delta.warnings()
    if warns:
        print(f"\nNEEDS ATTENTION: {len(warns)}")
        for _, it in warns:
            print(f"    !! {it.name}: {it.warn}")
    for cls in CLASSES:
        items = delta.items.get(cls, [])
        if not items:
            continue
        print(f"\n{delta.title(cls)}: {len(items)}")
        limit = None if args.verbose or cls not in ("aux", "noise-stmt", "dedup") else 10
        for it in items[:limit]:
            extra = f"  [{it.note}]" if it.note else ""
            if it.copies:
                extra += f"  (likewise {and_list(it.copies)}, generated from it)"
            if it.dsimp:
                whose = and_list(["it" if o == it.name else o for o in dsimp_by_owner(it)])
                extra += f"  (+{len(it.dsimp)} lemmas named after {whose} now used by dsimp)"
            if it.made_by_lean:
                whose = f"for {it.structure} changed with it" if it.structure else "for it"
                extra += f"  (+{len(it.made_by_lean)} names Lean made {whose}, in the JSON)"
            folded = delta.folded.get(it.name)
            if folded:
                extra += f"  (+{len(folded)} under it)"
            print(f"    {it.name}{extra}")
            if it.detail:
                print(f"        {it.detail}")
        if limit and len(items) > limit:
            print(f"    ... and {len(items) - limit} more (--verbose to list)")

    print("\nstatement tiers:")
    print(f"T2 statement differs, pretty-prints the same: {len(delta.tiers['T2'])}")
    print(f"T3 statement differs by a binder permutation: {len(delta.tiers['T3'])}")
    if delta.tiers["T3r"]:
        print(f"T3r statement differs only in the order of its binders: {len(delta.tiers['T3r'])}")
    print(f"T4 statement really changed: {len(delta.tiers['T4'])}")
    if delta.tiers["T4u"]:
        print(f"T4u statement changed only in its universes: {len(delta.tiers['T4u'])}")
    if delta.tiers["T1s"]:
        print(f"T1s same up to renamed dependencies: {len(delta.tiers['T1s'])}")
    print(f"hand-written -> attribute-generated: {delta.count('dedup')}")


def dedup_verdict(delta: Delta) -> int:
    """The original check: is this a pure de-duplication? Prints the verdict, returns 0/1."""
    blocking = {
        "declarations removed": delta.count("removed", "dep-removed"),
        "declarations renamed": delta.count("renamed", "dep-misnamed", "dep-renamed", "inst-named"),
        "declarations added": delta.count("added"),
        "statements changed (T4)": len(delta.tiers["T4"]),
        "statements changed in their universes (T4u)": len(delta.tiers["T4u"]),
        "values changed": delta.count("value"),
        "attributes changed": delta.count("attrs"),
        "docstrings lost": sum(it.warn == "docstring lost" for it in delta.items["doc"]),
        "generated -> hand-written": delta.count("undedup"),
        "deprecations changed": delta.count("deprecated", "added-deprecated", "undeprecated",
                                            "dep-retargeted"),
    }
    total = sum(blocking.values())
    print("\n" + "=" * 70)
    if total:
        print("VERDICT: not a pure de-duplication")
        for k, v in blocking.items():
            if v:
                print(f"    {v:5d}  {k}")
        return 1
    if not delta.count("dedup"):
        print("VERDICT: API-preserving, but nothing became attribute-generated")
        print("         (a no-op for this check -- not a de-duplication)")
        return 1
    print("VERDICT: pure de-duplication")
    print(f"    {delta.count('dedup')} declarations became attribute-generated;")
    print("    no name, statement, value, attribute or docstring was lost.")
    n3, n3r, n2 = len(delta.tiers["T3"]), len(delta.tiers["T3r"]), len(delta.tiers["T2"])
    if n3:
        print(f"    NOTE: {n3} statement{'' if n3 == 1 else 's'} had binders permuted -- "
              "named-argument and")
        print("          @-explicit uses of those lemmas change meaning.")
    if n3r:
        print(f"    NOTE: {n3r} statement{'' if n3r == 1 else 's'} had arguments reordered -- "
              "@-explicit uses")
        print("          of those lemmas change meaning.")
    if n2:
        print(f"    NOTE: {n2} statement{'' if n2 == 1 else 's'} "
              f"{'differs' if n2 == 1 else 'differ'} only in instance paths.")
    return 0


# ----------------------------------------------------------------------- JSON


def to_json(delta: Delta, sha: str | None) -> dict:
    return {
        "sha": sha,
        "shape": delta.shape(),
        "shape_key": delta.shape_key(),
        "headline": headline(delta),
        "declarations": {"base": len(delta.base), "head": len(delta.head)},
        "classes": {c: [{k: v for k, v in vars(it).items() if v}
                        | ({"folded": delta.folded[it.name]} if it.name in delta.folded else {})
                        for it in its]
                    for c, its in delta.items.items() if its},
    }


def main(argv=None):
    p = argparse.ArgumentParser(prog="compareApi.py",
                                description=__doc__.strip().splitlines()[0])
    p.add_argument("base")
    p.add_argument("head")
    p.add_argument("--sem", nargs=2, metavar=("BASE_SEM", "HEAD_SEM"))
    p.add_argument("--markdown", metavar="OUT")
    p.add_argument("--json", metavar="OUT")
    p.add_argument("--sha")
    p.add_argument("--date", type=parse_date)
    p.add_argument("--cutoff", type=parse_date)
    p.add_argument("--expect")
    p.add_argument("--verbose", action="store_true")
    p.add_argument("--repo", default="leanprover-community/mathlib4")
    where = p.add_mutually_exclusive_group()
    where.add_argument("--pr", type=int)
    where.add_argument("--commit-diff", action="store_true")
    p.add_argument("--base-sha")
    args = p.parse_args(argv)
    if args.commit_diff and not args.sha:
        p.error("--commit-diff needs --sha")

    base, head, bmods, hmods, fields = load_pair(args.base, args.head)
    if args.sem:
        attach_sem(base, args.sem[0])
        attach_sem(head, args.sem[1])
    delta = compare(base, head, bmods, hmods, args.date, args.cutoff, fields)

    report(delta, args)
    rc = dedup_verdict(delta)
    if args.markdown:
        from renderDelta import Links, render_markdown
        links = (Links.for_pr(args.repo, args.pr, args.sha, args.base_sha) if args.pr
                 else Links.for_commit(args.repo, args.sha) if args.commit_diff else None)
        with open(args.markdown, "w") as fh:
            fh.write(render_markdown(delta, headline(delta), args.sha, links))
    if args.json:
        with open(args.json, "w") as fh:
            json.dump(to_json(delta, args.sha), fh, indent=1, ensure_ascii=False)
    if args.expect:
        return 0 if delta.shape_key() in args.expect.split(",") else 1
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
