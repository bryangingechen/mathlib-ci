"""PROTOTYPE: render a classified API delta (see `compareApi.compare`) as the Markdown body of
the `#### Declarations diff (Lean)` section of mathlib's PR-summary comment.

It keeps what that section shows today -- the stamp and the `+N` / `−M` counts from
`scripts/pr_summary/declsDiff.py` -- and adds three things above the name lists: a one-line
*shape*, a box listing the changes that need a reviewer whatever the shape, and the lists
grouped by class instead of one sorted `+`/`-` run. Within a class, the items are grouped by
module when they span more than one; a long attribute class that one note dominates, by note
(`note_groups`).

Given `Links`, each name links to its line in the diff, and each module to its file. A file
the PR does not change is not in the diff, so its declarations link to the file at a commit
instead (`Sources`).

Everything that came from Lean source -- names, pretty-printed statements, deprecation
messages -- is untrusted text in a comment that a bot later re-parses, so it goes through
`code` or `esc`, never straight into the Markdown. Module names reach a URL only through a
hash or `quote`.
"""
from __future__ import annotations

import difflib
import hashlib
import re
from collections import Counter, defaultdict
from collections.abc import Callable
from dataclasses import dataclass
from urllib.parse import quote

from compareApi import (CLASSES, Delta, Item, and_list, dsimp_by_owner, folded_counts, short,
                        statement_parts)

MAX_ITEMS_PER_CLASS = 40
MAX_STATEMENT_DIFFS = 10
# A statement diff's lines: the pretty-printer's width, less room for the list's indent and the
# diff's `- `. Unchanged lines kept on each side of a change; the rest are `⋯`.
STATEMENT_WIDTH = 100
STATEMENT_CONTEXT = 1
WRAP_OPENERS, WRAP_CLOSERS = "([{⦃⟨", ")]}⦄⟩"
NOTE_LIMIT = 320
# A link to a line costs about 140 characters. GitHub caps a comment at 65,536, and the PR
# summary shares its comment with the regex diff and the import changes. A section longer than
# this with a link on every name is rendered again with links to its files only.
LINKED_SECTION_LIMIT = 30_000
GITHUB = "https://github.com"
NOISE = [c for c, (_, comp) in CLASSES.items() if comp is None]
# A class heading's statement tier, ` (T3r)`, means something only to a reader of `DESIGN.md`.
# The comment leaves it out; the text report and the JSON keep it.
TIER_LABEL = re.compile(r" \(T\d+\w*\)$")


def heading(cls: str, delta: Delta) -> str:
    return TIER_LABEL.sub("", delta.title(cls))

# `declsDiff.py`'s guard: every region marker ends in `-->`, so escaping the closer defeats
# any attempt to forge one. Applied to the finished body.
_COMMENT_CLOSER, _COMMENT_CLOSER_ESCAPE = "-->", r"--\>"


def esc(text: str, limit: int = 160) -> str:
    """Plain text from Lean source, made inert: one line, no HTML, bounded length."""
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) > limit:
        text = text[: limit - 1] + "…"
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def code(name: str) -> str:
    """An inline code span that no backtick inside `name` can close early."""
    name = re.sub(r"\s", " ", name)
    run = max((len(m) for m in re.findall(r"`+", name)), default=0)
    fence = "`" * (run + 1)
    pad = " " if run else ""
    return f"{fence}{pad}{name}{pad}{fence}"


def fenced(lines: list[str], lang: str = "") -> list[str]:
    """A fenced block whose fence is longer than any backtick run in its content."""
    run = max((len(m) for ln in lines for m in re.findall(r"`+", ln)), default=0)
    fence = "`" * max(3, run + 1)
    return [fence + lang, *lines, fence]


def with_refs(text: str, refs: list[str], limit: int = 160) -> str:
    """Escape `text`, then show the names it mentions as code. A name matches only whole,
    so `nnNorm_map` is not found inside `LinearIsometry.nnNorm_map`, and only its first
    occurrence, so a declaration named `new` leaves the word in "(new name)" alone."""
    out = esc(text, limit)
    by_text = {esc(r, limit=10**6): r for r in refs if r}
    if not by_text:
        return out
    alts = "|".join(re.escape(t) for t in sorted(by_text, key=len, reverse=True))
    pat = re.compile(rf"(?<![\w.'`])(?:{alts})(?![\w'`])")
    seen: set[str] = set()

    def first(m: re.Match) -> str:
        t = m.group(0)
        if t in seen:
            return t
        seen.add(t)
        return code(by_text[t])

    return pat.sub(first, out)


# ------------------------------------------------------------------------- links


def module_path(mod: str) -> str:
    """`Mathlib.Order.Basic` → `Mathlib/Order/Basic.lean`."""
    return mod.replace(".", "/") + ".lean"


@dataclass(frozen=True)
class Links:
    """Where links to the source go.

    `diff` is a page showing the comparison's diff. GitHub anchors each file in it by the
    SHA-256 of its path (`#diff-…`), and each line by its side and number (`R12` in the head,
    `L12` in the base). A line outside the changed regions lands on its file. A file the diff
    does not show is linked at a commit instead: `head` for the head side, `base` for the base.
    """
    repo: str
    diff: str
    head: str | None = None
    base: str | None = None

    @classmethod
    def for_pr(cls, repo: str, pr: int, head: str | None = None,
               base: str | None = None) -> Links:
        """The PR's Files changed tab. It shows the PR's newest commit: the one compared, except
        between a push and the comparison of it, which rewrites the comment."""
        return cls(repo, f"{GITHUB}/{repo}/pull/{pr}/files", head, base)

    @classmethod
    def for_commit(cls, repo: str, sha: str) -> Links:
        """A commit's own page, whose diff is the comparison's when the base is its parent, as
        for a fixture."""
        return cls(repo, f"{GITHUB}/{repo}/commit/{sha}", sha)


def renamed_modules(delta: Delta) -> dict[str, str]:
    """Deleted module -> the new module the diff most likely shows it renamed to.

    GitHub pairs a deleted file with an added one whose contents are mostly the same, and
    files the pair under the new path, so the old path has no anchor. Only hashes of the
    contents are recorded, so the declarations stand in for them: a deleted module is taken as
    renamed to the new module that received more than half of its declarations. Mathlib moves
    files without leaving a stub (`deprecated_module` stubs are added later, in batches): 136
    files from May to October 2026, nearly all at 97% similarity or more."""
    gone = set(delta.bmods) - set(delta.hmods)
    new = set(delta.hmods) - set(delta.bmods)
    total: Counter = Counter()
    into: dict[str, Counter] = defaultdict(Counter)
    for n, r in delta.base.items():
        if r["m"] in gone:
            total[r["m"]] += 1
            h = delta.head.get(n)
            if h and h["m"] in new:
                into[r["m"]][h["m"]] += 1
    out: dict[str, str] = {}
    for m in sorted(into):
        dst, k = into[m].most_common(1)[0]
        if 2 * k > total[m] and dst not in out.values():
            out[m] = dst
    return out


class Sources:
    """Links to the declarations and modules of one delta. With `per_decl` false, only the
    modules are linked, which keeps a long section within `LINKED_SECTION_LIMIT`."""

    def __init__(self, delta: Delta, links: Links, per_decl: bool = True) -> None:
        self.delta, self.links, self.per_decl = delta, links, per_decl
        self.renamed = renamed_modules(delta)

    def changed(self, mod: str) -> bool | None:
        """Is the module's file in the diff? None when the dumps cannot say: neither side
        dumped the module, or one side predates `src`."""
        b, h = self.delta.bmods.get(mod), self.delta.hmods.get(mod)
        if b is None and h is None:
            return None
        if b is None or h is None:
            return True
        if b.get("src") is None or h.get("src") is None:
            return None
        return b["src"] != h["src"]

    def _url(self, mod: str, line: int | None, head_side: bool) -> str | None:
        if self.changed(mod) is False:
            sha = self.links.head if head_side else self.links.base
            if not sha:
                return None
            return (f"{GITHUB}/{self.links.repo}/blob/{sha}/{quote(module_path(mod))}"
                    + (f"#L{line}" if line else ""))
        path = module_path(self.renamed.get(mod, mod))
        anchor = "diff-" + hashlib.sha256(path.encode()).hexdigest()
        if line:
            anchor += f"{'R' if head_side else 'L'}{line}"
        return f"{self.links.diff}#{anchor}"

    def _row(self, name: str) -> tuple[dict, bool] | None:
        """The row a declaration is linked by, and whether it is the head's: a name that
        survives is shown where it is now."""
        if name in self.delta.head:
            return self.delta.head[name], True
        if name in self.delta.base:
            return self.delta.base[name], False
        return None

    def decl(self, name: str) -> str | None:
        found = self._row(name) if self.per_decl else None
        if not found:
            return None
        row, head_side = found
        return self._url(row["m"], row.get("l"), head_side)

    def module(self, mod: str) -> str | None:
        head_side = mod in self.delta.hmods or mod not in self.delta.bmods
        return self._url(mod, None, head_side)

    def unchanged(self, name: str) -> bool:
        """Is the declaration in a file this PR does not change? Then what changed it was made
        elsewhere: an `attribute` command in another file, or, for a proof, a change upstream."""
        found = self._row(name)
        return bool(found) and self.changed(found[0]["m"]) is False


def linked(text: str, url: str | None) -> str:
    return f"[{text}]({url})" if url else text


# ---------------------------------------------------------------------- sections


def line(it: Item, delta: Delta, show_warn: bool = False, loc: Sources | None = None,
         module: bool = False, with_note: bool = True) -> str:
    """One item. `module`: the item is a module, not a declaration. `with_note` false: the
    note is said once above the item, for every item under it (`note_section`)."""
    url = (loc.module(it.name) if module else loc.decl(it.name)) if loc else None
    s = f"* {linked(code(it.name), url)}"
    note = it.warn if show_warn else it.note if with_note else ""
    if note:
        # Notes and warnings name up to three declarations, so they get more room than a
        # single name, but stay bounded: a deprecation message can end up in a note.
        s += " — " + with_refs(note, it.refs, limit=NOTE_LIMIT)
    if it.copies:
        s += f" _(likewise {and_list([code(c) for c in it.copies])}, generated from it)_"
    if it.dsimp:
        # A copy's lemmas are named after the copy: "`up_…` and `down_…`".
        k = len(it.dsimp)
        stems = dict.fromkeys(short(o) + "_…" for o in dsimp_by_owner(it))
        s += (f" _(and {k} lemma{'s' * (k != 1)} {and_list([code(t) for t in stems])}, "
              "now used by `dsimp`)_")
    if it.structure:
        # A restated field's: what Lean made for a change of kind is left out of the comment.
        k = len(it.made_by_lean)
        s += (f" _(and the {k} declaration{'s' * (k != 1)} Lean made for {code(it.structure)} "
              "that changed with it)_")
    folded = delta.folded.get(it.name)
    if folded:
        s += f" _(and {len(folded)} declaration{'s' * (len(folded) != 1)} under it)_"
    if loc and not module and loc.unchanged(it.name):
        s += " _(in a file this PR does not change)_"
    return s


def wrap(text: str, indent: str) -> list[str]:
    """`text` as lines of at most `STATEMENT_WIDTH`, the first at `indent` and the rest four
    further in, broken at the spaces least deep in brackets, deeper only where a piece is still
    too long. It depends on nothing but `text` and `indent`, so a binder or a conclusion that
    did not change wraps the same on both sides. A piece with no space to break at is left
    long."""
    if len(indent) + len(text) <= STATEMENT_WIDTH:
        return [indent + text]
    depth, spaces = 0, []
    for i, c in enumerate(text):
        if c == " ":
            spaces.append((depth, i))
        depth += (c in WRAP_OPENERS) - (c in WRAP_CLOSERS)
    if not spaces:
        return [indent + text]
    least = min(d for d, _ in spaces)
    cuts = [i for d, i in spaces if d == least]
    pieces = [text[a + 1:b] for a, b in zip([-1, *cuts], [*cuts, len(text)])]
    more = indent + "    "
    lines: list[str] = []
    for p in pieces:
        if lines and len(lines[-1]) + 1 + len(p) <= STATEMENT_WIDTH:
            lines[-1] += " " + p
        else:
            lines += wrap(p, more if lines else indent)
    return lines


def statement_lines(s: str) -> list[str]:
    """A statement laid out for a line diff: each binder group and each hypothesis on a line
    of its own, then the conclusion, each wrapped by itself (`wrap`). The pretty-printer nests
    each arrow two columns further in and wraps at 120 wherever that lands, so dropping one
    hypothesis moved every line after it: #45277's dropped `c.Rel (c.prev j) j` was 8 lines
    against 6. An instance binder's automatic name is left out, `[Foo α]` as it is written,
    unless the statement uses it: Lean numbers them by position, so `inst_3` becomes `inst_2`
    when an instance binder before it goes."""
    parts, rest = statement_parts(s)
    lines: list[str] = []
    for k, (kind, text) in enumerate(parts):
        auto = re.fullmatch(r"\[(inst(?:_\d+)?) : (.*)\]", text)
        if auto and len(re.findall(rf"(?<![\w.']){auto.group(1)}(?![\w'])", s)) == 1:
            text = f"[{auto.group(2)}]"
        if kind == "∀":
            first = k == 0 or parts[k - 1][0] != "∀"
            last = k + 1 == len(parts) or parts[k + 1][0] != "∀"
            lines += wrap(("∀ " if first else "") + text + ("," if last else ""),
                          ("" if k == 0 else "  ") + ("" if first else "    "))
        else:
            lines += wrap(text + " →", "" if k == 0 else "  ")
    return lines + wrap(rest, "  " if parts else "")


def line_diff(old: list[str], new: list[str]) -> list[str]:
    """`- `, `+ ` and `  ` lines. A run of more than `2 * STATEMENT_CONTEXT + 1` unchanged
    lines keeps `STATEMENT_CONTEXT` next to each change it borders, and `⋯` for the rest."""
    ops = difflib.SequenceMatcher(a=old, b=new, autojunk=False).get_opcodes()
    out = []
    for k, (op, i1, i2, j1, j2) in enumerate(ops):
        if op != "equal":
            out += ["- " + x for x in old[i1:i2]] + ["+ " + x for x in new[j1:j2]]
            continue
        run = ["  " + x for x in old[i1:i2]]
        before = STATEMENT_CONTEXT if k > 0 else 0
        after = STATEMENT_CONTEXT if k + 1 < len(ops) else 0
        if len(run) > 2 * STATEMENT_CONTEXT + 1:
            run = run[:before] + ["  ⋯"] + run[len(run) - after:]
        out += run
    return out


def statement_diff(delta: Delta, it: Item, indent: str = "") -> list[str]:
    """The base and head statements as a line diff of `statement_lines`, indented to sit
    inside the item's list entry. Where the layout reads the same on both sides, both
    statements whole, as printed."""
    b, h = delta.base.get(it.name, {}).get("s"), delta.head.get(it.name, {}).get("s")
    if not b or not h:
        return []
    old, new = statement_lines(b), statement_lines(h)
    if old == new:
        body = ["- " + ln for ln in b.splitlines()] + ["+ " + ln for ln in h.splitlines()]
    else:
        body = line_diff(old, new)
    return ["", *(indent + ln for ln in fenced(body, "diff")), ""]


def module_of(delta: Delta, name: str) -> str:
    """Where an item is listed: where the name is now, or where it was if it is gone."""
    return (delta.head.get(name) or delta.base.get(name) or {}).get("m", "")


# A deprecation that renames and says nothing more, as nearly all of a rename PR's do.
PLAIN_RENAME = re.compile(r"alias → (?:\(\.mpr?\) )?\S+ \(new name\)")


def routine(it: Item) -> bool:
    """Is the item a plain rename's deprecation, with no flag and no note of its own?

    A class shows its first `MAX_ITEMS_PER_CLASS` items, so these go after every other item:
    one with a note (`protected` gained, a `since` long before the PR, a target itself
    deprecated) or that is not a rename (in favour of an existing name). Three times the cut
    hid the one item that mattered among hundreds of plain renames: #45735's two notes, never
    shown to its author, and #45865's alias written under a name that never existed, at
    `dd66210`, which is now a new name already deprecated, a class of its own. Every item of
    another class has a note that is its content, so none is routine."""
    return not it.warn and bool(PLAIN_RENAME.fullmatch(it.note))


def lead(it: Item) -> tuple[bool, bool]:
    """Where an item goes in its class: flagged ones first, then those with something to say,
    then the routine ones, each in the order given."""
    return (not it.warn, routine(it))


def by_module(items: list[Item], delta: Delta) -> list[tuple[str, list[Item]]]:
    """Items grouped by module, each group in the order given. The modules holding flagged
    items lead, then those holding items with something to say (`lead`), then the rest, each
    in the order of their names."""
    groups: dict[str, list[Item]] = {}
    for it in items:
        groups.setdefault(module_of(delta, it.name), []).append(it)
    return sorted(groups.items(), key=lambda g: (min(map(lead, g[1])), g[0]))


def moves_section(title: str, items: list[Item], delta: Delta,
                  loc: Sources | None = None) -> list[str]:
    """Moves grouped by source and destination module: a split moves dozens of declarations
    between the same two files, and one line per declaration buries that."""
    groups: dict[tuple[str, str], list[str]] = {}
    for it in items:
        groups.setdefault((delta.base[it.name]["m"], delta.head[it.name]["m"]), []).append(it.name)
    mod = (lambda m: linked(code(m), loc.module(m))) if loc else code
    name = (lambda n: linked(code(n), loc.decl(n))) if loc else code
    out = [f"<details><summary>{title} ({len(items)})</summary>", ""]
    for (src, dst), names in sorted(groups.items(), key=lambda g: -len(g[1])):
        n = len(names)
        out.append(f"* {mod(src)} → {mod(dst)}: {n} declaration{'s' * (n != 1)}")
        shown = names[:MAX_ITEMS_PER_CLASS]
        out.append("  " + ", ".join(name(n) for n in shown)
                   + (f", _…and {len(names) - len(shown)} more_" if len(names) > len(shown) else ""))
    return out + ["", "</details>", ""]


def wants_diff(it: Item) -> bool:
    """A statement diff only for a real change whose old statement no other name holds:
    where one does, the item names it, which says more. A change of universes alone (T4u) has
    a diff only when the printed types differ, by a universe's name in `Type u`."""
    return it.tier in ("T4", "T4u") and bool(it.detail) and not it.old_stmt_at


def more_in_modules(k: int, mods: int) -> str:
    return f"_…and {k} more in {mods} other module{'s' * (mods != 1)}_"


def listing(out: list[str], items: list[Item], delta: Delta, room: int, indent: str,
            emit: Callable[[Item, str], None], loc: Sources | None = None,
            modules: bool = False) -> int:
    """At most `room` of `items`, in the order given, grouped by module when they span more
    than one, and when only modules are linked, so that every module gets its link. `modules`:
    the items are modules themselves, and are not grouped. Returns how many were shown."""
    groups = [] if modules else by_module(items, delta)
    if not (len(groups) > 1 or (groups and loc and not loc.per_decl)):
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
        out.append(f"{indent}* {linked(code(mod), loc.module(mod) if loc else None)} ({len(its)})")
        for it in its[:left]:
            emit(it, indent + "  ")
        if len(its) > left:
            out.append(f"{indent}  * _…and {len(its) - left} more_")
        left -= min(left, len(its))
    return room - left


def section(title: str, items: list[Item], delta: Delta, open_: bool = False,
            diffs: bool = False, loc: Sources | None = None, modules: bool = False) -> list[str]:
    """One class: at most `MAX_ITEMS_PER_CLASS` of its items in all (`listing`), flagged ones
    and those with something to say first (`lead`)."""
    out = [f"<details{' open' if open_ else ''}><summary>{title} ({len(items)})</summary>", ""]
    items = sorted(items, key=lead)  # stable: the caller's order holds within each rank
    shown_diffs = 0

    def emit(it: Item, indent: str) -> None:
        nonlocal shown_diffs
        out.append(indent + line(it, delta, loc=loc, module=modules))
        if diffs and wants_diff(it) and shown_diffs < MAX_STATEMENT_DIFFS:
            out.extend(statement_diff(delta, it, indent + "  "))
            shown_diffs += 1

    listing(out, items, delta, MAX_ITEMS_PER_CLASS, "", emit, loc, modules)
    return out + ["", "</details>", ""]


def note_groups(items: list[Item]) -> list[tuple[str, list[Item]]] | None:
    """The attribute class by note, when it is too long to list whole and one note covers
    most of it: flagged notes first, then the notes covering fewest, and the one covering most
    last. Making definitions `implicit_reducible` repeats one note per definition, and listed
    by module the few other notes fell past the cap: all 6 of #44011's, and #45277's
    `HomotopyCategory` made reducible. None when the note covering most covers a flagged item,
    which must lead."""
    if len(items) <= MAX_ITEMS_PER_CLASS:
        return None
    groups: dict[str, list[Item]] = {}
    for it in items:
        groups.setdefault(it.note, []).append(it)
    top = max(groups, key=lambda n: len(groups[n]))
    if 2 * len(groups[top]) <= len(items) or any(it.warn for it in groups[top]):
        return None
    rest = sorted((n for n in groups if n != top),
                  key=lambda n: (not any(it.warn for it in groups[n]), len(groups[n]), n))
    return [(n, groups[n]) for n in rest] + [(top, groups[top])]


def note_section(title: str, groups: list[tuple[str, list[Item]]], delta: Delta,
                 loc: Sources | None = None) -> list[str]:
    """The attribute class grouped by note (`note_groups`). Each note but the last is listed
    with its items under it, as a class's are (`listing`). The last, the one covering most, is
    a count per module, the modules holding most first, as moves are by module pair: its names
    are the PR's purpose, and the JSON lists them. The cap of `MAX_ITEMS_PER_CLASS` counts
    names and modules alike; the notes are not capped, the last least of all."""
    *few, (top, its) = groups
    out = [f"<details><summary>{title} ({sum(len(g) for _, g in groups)})</summary>", ""]
    room = MAX_ITEMS_PER_CLASS

    def emit(it: Item, indent: str) -> None:
        out.append(indent + line(it, delta, loc=loc, with_note=False))

    for i, (note, g) in enumerate(few):
        if not room:
            k = len(few) - i
            out.append(f"* _…and {sum(len(g) for _, g in few[i:])} more under {k} other "
                       f"note{'s' * (k != 1)}_")
            break
        out.append(f"* {with_refs(note, g[0].refs, limit=NOTE_LIMIT)} ({len(g)})")
        room -= listing(out, sorted(g, key=lead), delta, room, "  ", emit, loc)
    mods = sorted(by_module(its, delta), key=lambda g: -len(g[1]))  # stable: by name within
    n = len(mods)
    out.append(f"* {with_refs(top, its[0].refs, limit=NOTE_LIMIT)} ({len(its)} in {n} "
               f"module{'s' * (n != 1)}{''.join('; ' + p for p in folded_counts(its))})")
    for i, (mod, g) in enumerate(mods):
        if not room:
            out.append("  * " + more_in_modules(sum(len(g) for _, g in mods[i:]), n - i))
            break
        out.append(f"  * {linked(code(mod), loc.module(mod) if loc else None)}: {len(g)}"
                   + (" _(a file this PR does not change)_"
                      if loc and loc.changed(mod) is False else ""))
        room -= 1
    return out + ["", "</details>", ""]


def shape_label(shape: str) -> str:
    """`mixed: a + b` reads as `mixed (a + b)` after the `Shape:` prefix."""
    return f"mixed ({shape[len('mixed: '):]})" if shape.startswith("mixed: ") else shape


def render_markdown(delta: Delta, headline: str, sha: str | None,
                    links: Links | None = None) -> str:
    """The section's body. With `links`, every name links to its line and every module to its
    file, or, past `LINKED_SECTION_LIMIT`, only the modules do, and the names in the warning
    box: those are the ones a reviewer must open, and the box is capped, so they cost at most
    `MAX_ITEMS_PER_CLASS` links."""
    if links is None:
        return _render(delta, headline, sha, None)
    every = Sources(delta, links)
    out = _render(delta, headline, sha, every)
    if len(out) > LINKED_SECTION_LIMIT:
        out = _render(delta, headline, sha, Sources(delta, links, per_decl=False), warn_loc=every)
    return out


def _render(delta: Delta, headline: str, sha: str | None, loc: Sources | None,
            warn_loc: Sources | None = None) -> str:
    """`warn_loc`: the links of the warning box, where they are not `loc`'s."""
    short = sha[:7] if sha else None
    plus = len(set(delta.head) - set(delta.base))
    minus = len(set(delta.base) - set(delta.head))
    out = [
        "#### Declarations diff (Lean)",
        "",
        "> ✅ **Lean-aware diff** — post-build, computed from the Lean environment"
        + (f" (commit `{short}`)." if short else "."),
        "",
        f"**Shape: {shape_label(delta.shape())}.** {esc(headline, limit=600)}",
        "",
        f"* **+{plus}** new declarations",
        f"* **−{minus}** removed declarations",
        "",
    ]
    warns = delta.warnings()
    if warns:
        n = len(warns)
        out += ["> [!WARNING]",
                f"> **{n} change{'s' * (n != 1)} need{'s' * (n == 1)} a reviewer's attention**",
                ">"]
        out += ["> " + line(it, delta, show_warn=True, loc=warn_loc or loc,
                            module=c.startswith("mod-"))
                for c, it in warns[:MAX_ITEMS_PER_CLASS]]
        if n > MAX_ITEMS_PER_CLASS:
            out.append(f"> * _…and {n - MAX_ITEMS_PER_CLASS} more_")
        out.append("")
    for cls, (_, comp) in CLASSES.items():
        items = delta.items.get(cls, [])
        if not items or comp is None:
            continue
        title = heading(cls, delta)
        diffs = cls in ("statement", "univ-changed", "deprecated")
        shown = items
        if cls == "deprecated":
            # Flagged items lead every class (`lead`); here, those with a diff lead them, so
            # that no diff is capped away.
            shown = sorted(items, key=lambda it: (not it.warn, not wants_diff(it)))
        if cls == "moved":
            out += moves_section(title, items, delta, loc)
            continue
        if cls == "attrs" and (groups := note_groups(items)):
            out += note_section(title, groups, delta, loc)
            continue
        out += section(title, shown, delta, open_=cls in ("statement", "univ-changed"), diffs=diffs,
                       loc=loc, modules=cls.startswith("mod-"))
    noise = [(c, delta.items[c]) for c in NOISE if delta.items.get(c)]
    if noise:
        total = sum(len(its) for _, its in noise)
        out += [f"<details><summary>Not counted as changes ({total})</summary>", ""]
        for c, its in noise:
            out.append(f"**{heading(c, delta)}** ({len(its)})")
            out.append("")
            out += [line(it, delta) for it in its[:MAX_ITEMS_PER_CLASS]]
            if len(its) > MAX_ITEMS_PER_CLASS:
                out.append(f"* _…and {len(its) - MAX_ITEMS_PER_CLASS} more_")
            out.append("")
        out += ["</details>", ""]
    return "\n".join(out).replace(_COMMENT_CLOSER, _COMMENT_CLOSER_ESCAPE)
