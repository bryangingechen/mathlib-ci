"""apidiff: compare two API dumps and say what changed (`ARCHITECTURE.md` in the prototype).

    python3 -m apidiff compare BASE HEAD [--profile P] [--date D] [--cutoff D]
    python3 -m apidiff render DELTA [--format text|markdown] [--profile P] [--sha SHA]
                              [--pr N [--base-sha SHA] | --commit-diff] [--all]
    python3 -m apidiff explain NAME BASE HEAD [--profile P] [--date D] [--cutoff D]

`BASE` and `HEAD` are dump directories, as `dump.sh` writes them, or lone `api.jsonl` files.

* `compare` prints the delta as JSON. `--date` is the PR's date, and `--cutoff` the date up to
  which deprecated declarations may be removed; the features that read them say how.
* `render` reads a delta, or `-` for standard input, and prints it as text or as the Markdown of
  the PR comment. It reads nothing else. `--sha` is the head commit, for the stamp and for
  links into files the PR does not change. Names link into the PR's Files changed tab with
  `--pr`, or into the commit's own page with `--commit-diff`, whose diff is the comparison's
  when the base is the commit's parent.
* `explain` prints a name's rows on both sides, the links from or to it, and the items that
  list it, name it or carry it, each with the step that made it.

Run from `scripts/pr_summary/`, or with it on `PYTHONPATH`.
"""

from __future__ import annotations

import argparse
import datetime
import json
import sys
from pathlib import Path

from .core.engine import FeatureError, analyse
from .core.policy import ProfileError, load_profile
from .core.reader import DumpError, read_dump
from .features import load
from .render.links import Links
from .render.markdown import render_markdown
from .render.phrasebook import note
from .render.styles import Layout
from .render.text import render_text
from .render.view import DeltaError, View


def _date(s: str) -> datetime.date:
    try:
        return datetime.date.fromisoformat(s)
    except ValueError:
        raise argparse.ArgumentTypeError("not a date written YYYY-MM-DD") from None


def _read(path: Path, side: str):
    try:
        return read_dump(path)
    except DumpError as e:
        raise DumpError(f"the {side} dump: {e}") from None


def _read_delta(path: str) -> View:
    try:
        text = sys.stdin.read() if path == "-" else Path(path).read_text()
        return View(json.loads(text))
    except OSError:
        raise DeltaError("the delta could not be read") from None
    except ValueError as e:
        raise DeltaError(f"the delta: {e}") from None


def _render(args, view: View, profile) -> str:
    if args.format == "text":
        return render_text(view, args.all)
    repo = args.repo or str(profile.render.get("repo", ""))
    links = None
    if args.pr is not None:
        links = Links.for_pr(repo, args.pr, args.sha, args.base_sha)
    elif args.commit_diff:
        links = Links.for_commit(repo, args.sha)
    return render_markdown(view, args.sha, links, Layout.from_profile(profile.render))


def explain(name: str, base, head, profile, date=None, cutoff=None) -> str:
    """`name`'s rows, as dumped, and what the analysis did with it."""
    rows = {side: dict(d.decls.get(name) or d.modules.get(name) or {})
            for side, d in (("base", base), ("head", head))}
    delta = analyse(base, head, load(profile.features), profile, date, cutoff)
    out = [f"{side}: " + (json.dumps(row, ensure_ascii=False) if row else "no row")
           for side, row in rows.items()]
    out.append(f"compared on: {', '.join(sorted(delta.fields))}")
    for lk in delta.links:
        if name in (lk.base, lk.head):
            data = f" {json.dumps(lk.data, ensure_ascii=False)}" if lk.data else ""
            out.append(f"link {lk.kind}: {lk.base} → {lk.head}{data}  (by {lk.by})")
    before = len(out)
    for it in delta.items:
        what = f"[{it.cls}] {it.name}"
        if it.name == name:
            s = f"listed in {what}" + (f": {note(it)}" if note(it) else "")
            if it.under is not None:
                s += f", folded under {it.under} ({it.fold})"
            out.append(f"{s}  (by {it.by})")
            out += [f"    finding {f.code} {json.dumps(f.data, ensure_ascii=False)}: "
                    f"{f.severity}" for f in it.findings]
        if name in it.refs:
            out.append(f"named by {what}  (by {it.by})")
        for rel, names in it.children.items():
            if name in names:
                out.append(f"carried by {what}, as `{rel}`  (by {it.by})")
    if len(out) == before and all(rows.values()):
        out.append("nothing lists it: the same on both sides, on the fields compared")
    return "\n".join(out) + "\n"


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="apidiff", description=__doc__.strip().splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)

    def analysis(s: argparse.ArgumentParser) -> None:
        s.add_argument("base", type=Path)
        s.add_argument("head", type=Path)
        s.add_argument("--profile", default="mathlib")
        s.add_argument("--date", type=_date)
        s.add_argument("--cutoff", type=_date)

    analysis(sub.add_parser("compare", help="print the delta between two dumps, as JSON"))
    r = sub.add_parser("render", help="print a delta as text or Markdown")
    r.add_argument("delta", help="a delta, as `compare` prints it, or - for standard input")
    r.add_argument("--format", choices=("text", "markdown"), default="text")
    r.add_argument("--profile", default="mathlib")
    r.add_argument("--sha", help="the head commit")
    r.add_argument("--repo", help="OWNER/REPO, for links; the profile's by default")
    where = r.add_mutually_exclusive_group()
    where.add_argument("--pr", type=int, help="link into this PR's Files changed tab")
    where.add_argument("--commit-diff", action="store_true",
                       help="link into the head commit's page (needs --sha)")
    r.add_argument("--base-sha", help="the base commit, for links into its unchanged files")
    r.add_argument("--all", action="store_true", help="text: list noise in full")
    e = sub.add_parser("explain", help="what the analysis did with one name")
    e.add_argument("name")
    analysis(e)
    args = p.parse_args(argv)
    if args.cmd == "render" and args.commit_diff and not args.sha:
        p.error("--commit-diff needs --sha")
    try:
        profile = load_profile(args.profile)
        if args.cmd == "render":
            sys.stdout.write(_render(args, _read_delta(args.delta), profile))
            return 0
        base, head = _read(args.base, "base"), _read(args.head, "head")
        if args.cmd == "explain":
            sys.stdout.write(explain(args.name, base, head, profile, args.date, args.cutoff))
            return 0
        delta = analyse(base, head, load(profile.features), profile, args.date, args.cutoff)
    except (DumpError, DeltaError, ProfileError, FeatureError) as e:
        print(f"apidiff: {e}", file=sys.stderr)
        return 1
    json.dump(delta.to_json(), sys.stdout, indent=1, ensure_ascii=False)
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
