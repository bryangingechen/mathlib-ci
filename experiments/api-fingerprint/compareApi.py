#!/usr/bin/env python3
"""PROTOTYPE: compare two API fingerprints (see apiFingerprint.lean) and classify the delta.

A "pure de-duplication" PR -- one that only replaces hand-written additive/dual copies with
`@[to_additive]` / `@[to_dual]` tags on their originals -- should leave the public surface
untouched:

  * identical name sets,
  * identical statements, up to the tiers below,
  * identical values for every non-theorem (a theorem's proof is free),
  * identical attribute sets,
  * identical docstrings,
  * and some declarations flipped from hand-written to attribute-generated.

Statement comparison is a ladder, not a boolean, because two differences show up constantly
in real `to_dual` work and neither is an API change worth failing on:

  T1  same normalised type hash                 -> silent pass
  T2  pretty-prints identically, hash differs   -> silent pass (instance-path difference)
  T3  differs only by a permutation of the       -> pass, but list them: named arguments
      binder telescope                              and `@`-explicit uses are affected
  T4  anything else                             -> fail

T2 is a screen, not a proof; see the handoff notes for the exact (defeq) alternatives.
T3 is detected textually here -- the pretty-printed types agree after swapping two
single-letter variable names and re-sorting each binder group -- which is adequate for a
prototype and not for a gate.

Usage:
  compareApi.py BASE.jsonl HEAD.jsonl [--verbose]
Exit status is 0 when the delta is a pure de-duplication, 1 otherwise.
"""
from __future__ import annotations

import itertools
import json
import re
import sys
from collections import defaultdict

IDENT = re.compile(r"\b[a-zA-Z]\b")
# a binder group such as `{a b : α}` / `(h₁ h₂ : p)`; only single-letter names are handled
BINDER_GROUP = re.compile(r"([{(\[])([a-zA-Z](?:\s+[a-zA-Z])*)(\s*:\s)")


def load(path):
    with open(path) as fh:
        return {r["n"]: r for r in (json.loads(l) for l in fh if l.strip())}


def swap_vars(text, x, y):
    """Rename the single-letter variables x and y into each other."""
    return IDENT.sub(lambda m: {x: y, y: x}.get(m.group(0), m.group(0)), text)


def canon_binders(text):
    """Sort the names inside each binder group, so that permuting the telescope is invisible."""
    return BINDER_GROUP.sub(
        lambda m: m.group(1) + " ".join(sorted(m.group(2).split())) + m.group(3), text)


def binder_permutation(a: str, b: str) -> tuple[str, str] | None:
    """If `a` becomes `b` by swapping two variables and reordering their binder group,
    return the swapped pair. Permuting the telescope leaves positional applications alone
    but changes what named and `@`-explicit arguments mean."""
    cb = canon_binders(b)
    letters = sorted(set(IDENT.findall(a)) & set(IDENT.findall(b)))
    for x, y in itertools.combinations(letters, 2):
        if canon_binders(swap_vars(a, x, y)) == cb:
            return (x, y)
    return None


def classify_statement(b, h):
    """Return (tier, detail) for a pair of fingerprints whose type hashes differ."""
    bp, hp = b.get("s"), h.get("s")
    if bp is None or hp is None:
        return "T4", "no pretty-printed type recorded (re-run the dump with --pp)"
    if bp == hp:
        return "T2", "pretty-prints identically (instance-path difference)"
    pair = binder_permutation(bp, hp)
    if pair:
        return "T3", f"binders {pair[0]}/{pair[1]} swap roles"
    return "T4", f"{bp}\n        -> {hp}"


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    verbose = "--verbose" in argv
    if len(args) != 2:
        print(__doc__)
        return 2
    base, head = load(args[0]), load(args[1])
    bn, hn = set(base), set(head)

    # An unpaired removal that shares a type hash with an unpaired addition is a rename,
    # not a loss. A real implementation should use rename-invariant hashes (semantic_hash)
    # so that renamed *dependencies* do not defeat the match.
    added_by_type = defaultdict(list)
    for n in sorted(hn - bn):
        added_by_type[head[n]["t"]].append(n)
    renames, removed = [], []
    for n in sorted(bn - hn):
        cand = added_by_type.get(base[n]["t"])
        if cand:
            renames.append((n, cand.pop(0)))
        else:
            removed.append(n)
    added = [n for lst in added_by_type.values() for n in lst]

    tiers = defaultdict(list)
    val_changed, attr_changed, doc_lost, doc_changed = [], [], [], []
    to_generated, to_handwritten = [], []
    for n in sorted(bn & hn):
        b, h = base[n], head[n]
        if b["t"] != h["t"]:
            tier, detail = classify_statement(b, h)
            tiers[tier].append((n, detail))
        if b["v"] != h["v"]:
            val_changed.append(n)
        if b["a"] != h["a"]:
            attr_changed.append((n, b["a"], h["a"]))
        if b["d"] != h["d"]:
            (doc_lost if h["d"] is None else doc_changed).append(n)
        if not b["g"] and h["g"]:
            to_generated.append(n)
        if b["g"] and not h["g"]:
            to_handwritten.append(n)

    def sec(title, items, fmt=str, limit=None):
        print(f"\n{title}: {len(items)}")
        shown = items if (verbose or limit is None) else items[:limit]
        for it in shown:
            print("    " + fmt(it))
        if len(shown) < len(items):
            print(f"    ... and {len(items) - len(shown)} more (--verbose to list)")

    print(f"base {args[0]}: {len(bn)} declarations")
    print(f"head {args[1]}: {len(hn)} declarations")

    sec("REMOVED with no counterpart", removed)
    sec("ADDED with no counterpart", added)
    sec("renamed (matched by type hash)", renames, lambda p: f"{p[0]} -> {p[1]}")
    sec("T2 statement differs, pretty-prints the same", tiers["T2"],
        lambda t: f"{t[0]}  [{t[1]}]", limit=6)
    sec("T3 statement differs by a binder permutation", tiers["T3"],
        lambda t: f"{t[0]}  [{t[1]}]", limit=10)
    sec("T4 statement really changed", tiers["T4"], lambda t: f"{t[0]}\n        {t[1]}")
    sec("value changed (non-theorems)", val_changed)
    sec("attributes changed", attr_changed, lambda t: f"{t[0]}: {t[1]} -> {t[2]}")
    sec("docstring LOST", doc_lost)
    sec("docstring reworded", doc_changed)
    sec("hand-written -> attribute-generated", to_generated, limit=10)
    sec("attribute-generated -> hand-written", to_handwritten)

    blocking = {
        "declarations removed": len(removed),
        "declarations added": len(added),
        "statements changed (T4)": len(tiers["T4"]),
        "values changed": len(val_changed),
        "attributes changed": len(attr_changed),
        "docstrings lost": len(doc_lost),
        "generated -> hand-written": len(to_handwritten),
    }
    total = sum(blocking.values())

    print("\n" + "=" * 70)
    if total:
        print("VERDICT: not a pure de-duplication")
        for k, v in blocking.items():
            if v:
                print(f"    {v:5d}  {k}")
        return 1
    if not to_generated:
        print("VERDICT: API-preserving, but nothing became attribute-generated")
        print("         (a no-op for this check -- not a de-duplication)")
        return 1
    print("VERDICT: pure de-duplication")
    print(f"    {len(to_generated)} declarations became attribute-generated;")
    print("    no name, statement, value, attribute or docstring was lost.")
    if tiers["T3"]:
        n3 = len(tiers["T3"])
        print(f"    NOTE: {n3} statement{'' if n3 == 1 else 's'} had binders permuted -- "
              "named-argument and")
        print("          @-explicit uses of those lemmas change meaning.")
    if tiers["T2"]:
        n2 = len(tiers["T2"])
        print(f"    NOTE: {n2} statement{'' if n2 == 1 else 's'} "
              f"{'differs' if n2 == 1 else 'differ'} only in instance paths.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
