#!/usr/bin/env python3
"""PR 0 of the rework against master's code, on every fixture and case study.

    refactorCheck.py [MASTER_REF]

`ARCHITECTURE.md` at `f2f152d`, *How a port is checked*: PR 0 (`.worktrees/api-refactor`) rebuilds
`declsDiff.py` on `apidiff`, and must leave everything it writes as it was. Each recording's
two sides are written out as dump directories, as the dumper writes them (`api.jsonl` with
`n`, `k` and `m`, and a row per module), or as `decls.txt` from before the API dump. Then
`declsDiff.py` is run on them by master's code (MASTER_REF, `origin/master` by default, read
from git) and by PR 0's, with and without `--with-heading`, on four layouts:

* both sides as directories with `api.jsonl`;
* the base side as a directory with `decls.txt`, an artifact from before the API dump;
* both sides as directories with `decls.txt`;
* both sides as bare `decls.txt` (`--ref-decls`, `--new-decls`).

Then on edge cases, each beside a good side: inputs each code must refuse (an unusable
`api.jsonl`, an empty or missing `decls.txt`, a directory with neither), and a `decls.txt` of
blank lines. A recording with no declarations on a side is refused too, by both alike.

The four files written (`--decls-override`, `--diff-out`, `--counts-file`, `--api-status`),
the exit code and what is printed must be the same bytes. Exits 1 if any differs.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import stepSplit as S  # noqa: E402

REPO = HERE.parents[1]
NEW = REPO / ".worktrees" / "api-refactor" / "scripts" / "pr_summary" / "declsDiff.py"
HEADER = {"schema": 1, "fields": {"k": 1, "m": 1, "mod": 1, "n": 1}}
SHA = "0123456789abcdef0123456789abcdef01234567"
OUTPUTS = ("override.md", "diff.txt", "counts.txt", "status.txt")


def master_scripts(ref: str, into: Path) -> Path:
    for name in ("declsDiff.py", "apiDump.py"):
        src = subprocess.run(["git", "-C", str(REPO), "show", f"{ref}:scripts/pr_summary/{name}"],
                             check=True, capture_output=True).stdout
        (into / name).write_bytes(src)
    return into / "declsDiff.py"


def compact(row: dict) -> str:
    """As Lean's `Json.compress` writes a row: keys sorted, no spaces."""
    return json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def write_side(prefix: Path, side: str, out: Path) -> None:
    """`out/api/api.jsonl` and `out/decls/decls.txt`, each beside an `imports.json`."""
    decls, mods = [], []
    with open(f"{prefix}.{side}.jsonl", encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                r = json.loads(line)
                if "mod" in r:
                    mods.append({"mod": r["mod"]})
                else:
                    decls.append({"n": r["n"], "k": r["k"], "m": r["m"]})
    decls.sort(key=lambda r: r["n"])
    mods.sort(key=lambda r: r["mod"])
    for d in (out / "api", out / "decls"):
        d.mkdir(parents=True)
        (d / "imports.json").write_text("{}")
    (out / "api" / "api.jsonl").write_text(
        "".join(compact(r) + "\n" for r in [HEADER, *decls, *mods]), encoding="utf-8")
    (out / "decls" / "decls.txt").write_text(
        "".join(r["n"] + "\n" for r in decls), encoding="utf-8")


def run(script: Path, args: list[str], out: Path) -> tuple:
    out.mkdir(parents=True)
    files = [out / f for f in OUTPUTS]
    p = subprocess.run(
        [sys.executable, str(script), *args, "--new-sha", SHA,
         "--decls-override", str(files[0]), "--diff-out", str(files[1]),
         "--counts-file", str(files[2]), "--api-status", str(files[3])],
        capture_output=True, cwd=out)
    return (p.returncode, p.stdout, p.stderr,
            *(f.read_bytes() if f.exists() else None for f in files))


def compare(old: Path, new: Path, args: list[str], out: Path) -> list[str]:
    """What differs between the two codes' runs on `args`; empty if nothing does."""
    a, b = run(old, args, out / "old"), run(new, args, out / "new")
    what = ("exit code", "stdout", "stderr", *OUTPUTS)
    return [f"{w}: {x!r:.200} | {y!r:.200}" for w, x, y in zip(what, a, b) if x != y]


LAYOUTS = {
    "api/api": lambda r, n: ["--ref-dir", str(r / "api"), "--new-dir", str(n / "api")],
    "decls/api": lambda r, n: ["--ref-dir", str(r / "decls"), "--new-dir", str(n / "api")],
    "decls/decls": lambda r, n: ["--ref-dir", str(r / "decls"), "--new-dir", str(n / "decls")],
    "bare": lambda r, n: ["--ref-decls", str(r / "decls" / "decls.txt"),
                          "--new-decls", str(n / "decls" / "decls.txt")],
}


def edge_cases(tmp: Path) -> dict[str, list[str]]:
    """Inputs both codes must refuse alike, and a `decls.txt` of blank lines, which both read
    as no declarations; each paired with a good side."""
    good = tmp / "good"
    (good / "api").mkdir(parents=True)
    (good / "api" / "api.jsonl").write_text(compact(HEADER) + "\n" + compact({"n": "a"}) + "\n")
    cases: dict[str, str] = {
        "schema 2": compact({"schema": 2, "fields": {}}) + "\n::warning::forged\n",
        "no declarations": compact(HEADER) + "\n" + compact({"mod": "M"}) + "\n",
        "not JSON": compact(HEADER) + "\n{oops\n",
    }
    out = {}
    for label, text in cases.items():
        d = tmp / label.replace(" ", "-")
        d.mkdir()
        (d / "api.jsonl").write_text(text)
        out[f"api.jsonl, {label}"] = ["--ref-dir", str(d), "--new-dir", str(good / "api")]
    empty = tmp / "empty"
    empty.mkdir()
    (empty / "decls.txt").write_text("")
    out["empty decls.txt"] = ["--ref-dir", str(empty), "--new-dir", str(good / "api")]
    out["bare decls.txt missing"] = ["--ref-decls", str(tmp / "missing.txt"),
                                     "--new-dir", str(good / "api")]
    neither = tmp / "neither"
    neither.mkdir()
    out["neither file"] = ["--ref-dir", str(neither), "--new-dir", str(good / "api")]
    blank = tmp / "blank"
    blank.mkdir()
    (blank / "decls.txt").write_text("\n\n")
    out["decls.txt of blank lines"] = ["--ref-dir", str(blank), "--new-dir", str(good / "api")]
    return out


def main(argv: list[str]) -> int:
    ref = argv[0] if argv else "origin/master"
    differing = runs = 0
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        (tmp / "master").mkdir()
        old = master_scripts(ref, tmp / "master")
        for label, prefix, _date in S.recordings():
            sides = tmp / "rec" / label
            write_side(prefix, "base", sides / "base")
            write_side(prefix, "head", sides / "head")
            problems = []
            for layout, args in LAYOUTS.items():
                for heading in ([], ["--with-heading"]):
                    out = tmp / "out" / label / layout.replace("/", "-") / str(len(heading))
                    diffs = compare(old, NEW, args(sides / "base", sides / "head") + heading, out)
                    runs += 1
                    problems += [f"{layout}{' --with-heading' if heading else ''}: {d}"
                                 for d in diffs]
            diff = out / "old" / "diff.txt"
            rows = (f"{diff.read_text(encoding='utf-8').count(chr(10)):6} rows" if diff.exists()
                    else "refused: a side lists no declarations")
            differing += bool(problems)
            print(f"{label:16} {'DIFFERS' if problems else 'same':8} {rows}")
            for p in problems[:6]:
                print(f"    {p}")
        for label, args in edge_cases(tmp / "edge").items():
            for heading in ([], ["--with-heading"]):
                out = tmp / "out" / "edge" / label.replace(" ", "-") / str(len(heading))
                diffs = compare(old, NEW, args + heading, out)
                runs += 1
                differing += bool(diffs)
                if not heading:
                    a = run(old, args, out.parent / "show")
                    print(f"{label:24} {'DIFFERS' if diffs else 'same':8} exit {a[0]}")
                for d in diffs:
                    print(f"    {d}")
    print(f"{differing} differ; {runs} runs of each code; master at {ref}")
    return 1 if differing else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
