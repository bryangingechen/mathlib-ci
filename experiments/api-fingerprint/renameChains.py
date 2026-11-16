#!/usr/bin/env python3
"""PROTOTYPE: survey the rename and deprecation chains in the recorded dumps.

  renameChains.py [LABEL ...] [--examples N] [--json OUT]

For every name whose meaning changed between a PR's merge base and its head, it records:

* **fate**: what happened to the name itself: removed, newly deprecated (as an alias, an
  `Iff` alias, or in favour of another declaration), restated under the same name, new but
  already deprecated ("born deprecated"), or an older deprecation re-pointed;
* **points at**: its deprecation target, followed through any further deprecations;
* **old statement at**: the other names that now state what it stated at the base.

A clean rename is a name that points at the one name holding its old statement. Every other
combination is a *chain* worth a reviewer's look, and the records are grouped into patterns
by these fields. Each pattern is printed with its count per PR, examples, and the classes
`compareApi.compare` puts its names in, so a pattern the comparator does not yet describe
shows up as an unexpected class.

It reads every fixture and case study that has dumps (`data/fixtures/index.tsv`,
`data/case-studies/index.tsv`) and phase 1's two pairs (`data/*-{base,head}.jsonl`), or only
the LABELs given. Lean is not involved. Two limits: a fixture dumps only the modules its
commit touched, and a case study's dumps are pruned (`pruneDumps.py`), so a chain through an
untouched declaration, such as an older deprecation the PR left alone, is invisible.

`FINDINGS.md`, *Rename chains*, has the survey of 2026-11-03.
"""
from __future__ import annotations

import argparse
import collections
import json
import sys
from pathlib import Path

from compareApi import (attach_sem, compare, dep_target, is_instance, load, same_statement,
                        statement_index, statement_tier, stating)

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"


def datasets():
    """(label, base path, head path, base sem path or None, head sem path or None)."""
    for index, folder in ((DATA / "fixtures" / "index.tsv", lambda lb: DATA / "fixtures"),
                          (DATA / "case-studies" / "index.tsv",
                           lambda lb: DATA / "case-studies" / lb)):
        for row in index.read_text().splitlines()[1:]:
            label = row.split("\t")[0]
            p = folder(label) / label
            sem = Path(f"{p}.base.sem.jsonl"), Path(f"{p}.head.sem.jsonl")
            if Path(f"{p}.base.jsonl").exists():
                yield (label, Path(f"{p}.base.jsonl"), Path(f"{p}.head.jsonl"),
                       *(sem if sem[0].exists() else (None, None)))
    for label in ("40040", "42362"):
        yield label, DATA / f"{label}-base.jsonl", DATA / f"{label}-head.jsonl", None, None


def chain_records(label: str, base: dict, head: dict) -> list[dict]:
    bn, hn = set(base), set(head)
    head_stmts = statement_index(head)

    def newly_dep(n):
        return n in bn and n in hn and not base[n].get("dep") and bool(head[n].get("dep"))

    def born_dep(n):
        return n in hn and n not in bn and bool(head[n].get("dep"))

    def changed(n):
        return n in bn and n in hn and statement_tier(base[n], head[n])[0] == "T4"

    def status(m):
        """A head name's status in this PR."""
        if m not in hn:
            return "removed" if m in bn else "absent"
        if born_dep(m):
            return "born-deprecated"
        if newly_dep(m):
            return "newly-deprecated"
        if head[m].get("dep"):
            return "already-deprecated"
        if m not in bn:
            return "new"
        return "existing-restated" if changed(m) else "existing"

    def follow(n):
        """n, its target, that target's target, …"""
        out, cur = [n], dep_target(head[n]) if n in hn else None
        while cur and cur not in out:
            out.append(cur)
            cur = dep_target(head[cur]) if cur in hn else None
        return out

    subjects = [n for n in sorted(bn) if not base[n].get("rs") and not base[n].get("dep")
                and (n not in hn or newly_dep(n) or changed(n))]
    subjects += [n for n in sorted(hn) if born_dep(n)]
    subjects += [n for n in sorted(bn & hn) if base[n].get("dep") and head[n].get("dep")
                 and dep_target(base[n]) != dep_target(head[n])]
    records = []
    for n in subjects:
        b, h = base.get(n), head.get(n)
        if b is None:
            fate = "born-deprecated"
        elif b.get("dep"):
            fate = "re-pointed"
        elif h is None:
            fate = "removed"
        elif newly_dep(n):
            al = h.get("al")
            fate = ("alias" if al and al["k"] == "plain" else f"alias.{al['k']}" if al
                    else "deprecated-for" if dep_target(h) else "deprecated-no-replacement")
        else:
            fate = "restated"
        chain = follow(n) if h else [n]
        target = chain[1] if len(chain) > 1 else None
        keeps = b is not None and h is not None and not changed(n)
        holders = ([] if b is None or keeps else
                   [m for m in stating(head_stmts, b) if m != n])
        records.append(dict(
            pr=label, name=n, fate=fate, instance=is_instance(b or h),
            points_at=chain[1:], target_status=status(target) if target else None,
            target_states_old=(same_statement(b, head[target])
                               if b and target in head else None),
            keeps_statement=keeps,
            old_statement_at=[(m, status(m)) for m in holders],
            was_target=dep_target(b) if fate == "re-pointed" else None,
            generated_from=h.get("x") if h and h.get("g") else None,
            kind_change=(f"{b['k']}→{head[target]['k']}"
                         if b and target in head and b["k"] != head[target]["k"] else None),
        ))
    return records


def pattern(r: dict) -> str:
    f, ts = r["fate"], r["target_status"]
    held = ",".join(sorted({s for _, s in r["old_statement_at"]})) or "nowhere"
    deeper = f", then {len(r['points_at']) - 1} more" if len(r["points_at"]) > 1 else ""
    if f in ("alias", "alias.forward", "alias.reverse", "deprecated-for"):
        ok = "stating the old statement" if r["target_states_old"] else "stating something else"
        return (f"{f} → {ts} name {ok}{deeper}"
                + ("" if r["keeps_statement"] else f"; old statement at: {held}"))
    if f == "born-deprecated":
        return (f"born deprecated → {ts} name{deeper}"
                + (" (generated by a translation)" if r["generated_from"] else ""))
    if f == "re-pointed":
        return f"older deprecation re-pointed → {ts} name"
    if f in ("removed", "restated"):
        return f"{f}{' instance' if r['instance'] else ''}; old statement at: {held}"
    return f


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    p.add_argument("labels", nargs="*")
    p.add_argument("--examples", type=int, default=2, help="examples per pattern (default 2)")
    p.add_argument("--json", metavar="OUT", help="write every record as JSON")
    args = p.parse_args(argv)

    records = []
    for label, bp, hp, bs, hs in datasets():
        if args.labels and label not in args.labels:
            continue
        base, bmods = load(bp)
        head, hmods = load(hp)
        if bs:
            attach_sem(base, bs)
            attach_sem(head, hs)
        recs = chain_records(label, base, head)
        delta = compare(base, head, bmods, hmods)
        cls = {it.name: f"{c}{' (flagged)' if it.warn else ''}"
               for c, its in delta.items.items() for it in its}
        # A name with no item of its own is either folded under its parent, named by another
        # name's item (the alias made under another name, in its old name's item), or made by
        # Lean and carried by an item (a structure's `rec` under its restated field's).
        for c, its in delta.items.items():
            for it in its:
                for ref in it.refs:
                    cls.setdefault(ref, f"named in a {c} item")
                for m in it.made_by_lean:
                    cls.setdefault(m, f"made by Lean, in a {c} item")
        for parent, subs in delta.folded.items():
            for s in subs:
                cls.setdefault(s, "folded under its parent")
        for r in recs:
            r["class"] = cls.get(r["name"], "unclassified")
        records += recs

    groups = collections.defaultdict(list)
    for r in records:
        groups[pattern(r)].append(r)
    print(f"{len(records)} records in {len({r['pr'] for r in records})} PRs, "
          f"{len(groups)} patterns\n")
    for pat, rs in sorted(groups.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        prs = collections.Counter(r["pr"] for r in rs)
        classes = collections.Counter(r["class"] for r in rs)
        print(f"{len(rs):5d}  {pat}")
        print("       PRs: " + ", ".join(f"#{k} ×{v}" for k, v in prs.most_common()))
        print("       classed as: " + ", ".join(f"{k} ×{v}" for k, v in classes.most_common()))
        # One example per PR first, so that a pattern seen in several PRs shows its range.
        firsts = list({r["pr"]: r for r in reversed(rs)}.values())[::-1]
        rest = [r for r in rs if r not in firsts]
        for r in (firsts + rest)[:args.examples]:
            bits = [f"#{r['pr']} {r['name']}"]
            if r["was_target"]:
                bits.append(f"was → {r['was_target']}")
            if r["points_at"]:
                bits.append("→ " + " → ".join(r["points_at"]))
            if not r["keeps_statement"] and r["old_statement_at"]:
                bits.append("old statement at " + ", ".join(m for m, _ in r["old_statement_at"]))
            if r["generated_from"]:
                bits.append(f"generated from {r['generated_from']}")
            if r["kind_change"]:
                bits.append(r["kind_change"])
            print("       e.g. " + "; ".join(bits))
        print()
    if args.json:
        Path(args.json).write_text(json.dumps(records, indent=1, ensure_ascii=False) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
