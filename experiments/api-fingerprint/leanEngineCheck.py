#!/usr/bin/env python3
"""The Lean tool's analysis against the Python's, at names' fields: small projects built from
source, the probed recordings, and #44270 on all of `Mathlib`.

    leanEngineCheck.py small [--work DIR]
    leanEngineCheck.py recordings --wt WT --snap SNAP --work DIR [--reuse] [LABEL …]
    leanEngineCheck.py pair44270 --wt WT --pair DIR --work DIR

`FINDINGS.md`, *The engine, names and the delta (step 2, commit 3)*: `apidiff run`, in `.worktrees/api-tool`'s
`scripts/pr_summary/apidiff/`, must write the delta that the Python of `.worktrees/api-core`
(`python3 -m apidiff compare`) writes from dumps of the same two commits, given the diff's files.
Each pair is run twice: comparing only the selected modules' declarations, as `run` does, and
every module's (`--all-modules`). Both deltas must equal the Python's as JSON with keys in order,
and as bytes.

* **`small`** builds a base and a head project from source with the package's toolchain, plain
  and in the module system, made to reach every class names has: removals with what is folded
  under them, additions, renames, moves, a module split off and one renamed, new and deleted
  modules, changes of kind with what Lean made for the type, and names realised on demand gone,
  new and moved. The Python reads the core dumper's dumps of the two (`apidump/`, on
  `api-fingerprint/core`). Then `explain` on a few names.
* **`recordings`** runs the probed recordings in the mathlib4 worktree WT: the base and the head
  checked out in turn, their oleans fetched with `cache get` (MATHLIB_CACHE_DIR must hold the
  archives), and each dumped with the core dumper, for all of `Mathlib`. The Lean tool reads the
  base from the index made from SNAP/LABEL/base.json (`leanSidesCheck.py`), and the diff's files
  from `git diff`. `--reuse` keeps the dumps an earlier run left in DIR, and checks out only the
  head.
* **`pair44270`** compares #44270's two sides on all of `Mathlib`, at v4.35.0-rc3, where the core
  dumper does not build: the Python reads the prototype's dumps in DIR (`real.base.jsonl`,
  `head.jsonl`, `oleanProbe/p5pair.sh`), reduced to names' fields, and the Lean tool the index
  made from DIR/base.json.

Each run's log, deltas and differences go to DIR. Exits 1 if anything differs.
"""
from __future__ import annotations

import argparse
import difflib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import leanSidesCheck as S  # noqa: E402

TOOL = S.TOOL
BIN = S.BIN
CORE = HERE.parents[1] / ".worktrees" / "api-core" / "scripts" / "pr_summary"
APIDUMP = CORE / "apidump"
PYTHON = sys.executable
PAIR = {"label": "44270", "base": "389347a7c1c", "head": "6066db18d42"}

failures: list[str] = []


def fail(msg: str) -> None:
    print(f"FAIL: {msg}")
    failures.append(msg)


sh = S.sh


def core_dump(proj: Path, out: Path, roots: list[str]) -> float:
    """The core dumper's `api.jsonl` of PROJ, built with PROJ's toolchain. Returns the seconds."""
    sh(["lake", "--dir", str(APIDUMP), "build"], cwd=proj)
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.monotonic()
    sh(["lake", "env", str(APIDUMP / ".lake/build/bin/apidump"), "--out-dir", str(out), *roots],
       cwd=proj)
    return time.monotonic() - t0


def py_delta(base: Path, head: Path, profile: Path) -> str:
    """The Python's delta of two dump directories, or lone `api.jsonl` files."""
    r = sh([PYTHON, "-m", "apidiff", "compare", str(base), str(head), "--profile", str(profile)],
           cwd=CORE)
    return r.stdout


def lean_run(cwd: Path, args: list[str], env: dict, out: Path) -> tuple[int, str, float | None]:
    """`apidiff run ARGS --out OUT` in CWD: its exit code, its log and its peak RSS in GB."""
    return S.run_tool(cwd, ["run", *args, "--out", str(out)], env)


def ordered(text: str):
    return json.loads(text, object_pairs_hook=lambda kv: kv)


def compare(label: str, py: str, lean: str, out: Path) -> bool:
    """Whether the Lean delta equals the Python's, as JSON with keys in order and as bytes. The
    first lines that differ go to OUT."""
    same_json = ordered(py) == ordered(lean)
    same_bytes = py == lean
    if same_json and same_bytes:
        return True
    diff = "".join(difflib.unified_diff(py.splitlines(True), lean.splitlines(True),
                                        "python", "lean", n=2))
    out.write_text(diff)
    head = "\n".join(diff.splitlines()[:40])
    fail(f"{label}: the deltas differ ({'as bytes only' if same_json else 'as JSON'}); "
         f"{out}:\n{head}")
    return False


def summary(delta: str) -> str:
    d = json.loads(delta)
    by: dict[str, int] = {}
    for it in d["items"]:
        by[it["cls"]] = by.get(it["cls"], 0) + 1
    c = d["counts"]
    return (f"{c['base']} / {c['head']} declarations, {c['removed']} removed, {c['added']} added; "
            + ", ".join(f"{k} {v}" for k, v in by.items()))


def both_ways(label: str, cwd: Path, args: list[str], env: dict, py: str, out: Path) -> dict:
    """The Lean tool run on its selection and on every module, each against the Python's delta.
    Returns each run's log and peak RSS."""
    runs = {}
    for how, extra in (("selected", []), ("every module", ["--all-modules"])):
        tag = "selected" if not extra else "all"
        delta = out / f"lean.{tag}.json"
        code, log, rss = lean_run(cwd, args + extra, env, delta)
        runs[how] = (log, rss)
        if code != 0:
            fail(f"{label} ({how}): exited {code}:\n{log}")
            continue
        ok = compare(f"{label} ({how})", py, delta.read_text(), out / f"diff.{tag}.txt")
        compared = re.search(r"compared (\d+) of the base's (\d+) declarations and (\d+) of the "
                             r"head's (\d+)", log)
        rss_s = f"{rss:.2f} GB" if rss else "?"
        print(f"  {how}: {'the same' if ok else 'DIFFERENT'}; compared "
              f"{compared.group(1)} + {compared.group(3)} declarations; peak RSS {rss_s}"
              if compared else f"  {how}: {'the same' if ok else 'DIFFERENT'}")
    return runs


# --- small projects --------------------------------------------------------------------------

PROFILE = """# The small projects' profile, Mathlib's but for the roots and the cache.
roots = ["Small"]
features = ["names"]

[cache]
url = "file:///nonexistent"

[coverage]
names = []
modules = ["m"]
kinds = ["k"]
deprecations = ["dep"]
statements = ["t"]
"definition bodies" = ["v", "pi"]
"theorem proofs" = { fields = ["pf"], api = false }
attributes = ["a"]
docstrings = ["d"]
"`protected` and `meta`" = ["p", "mt"]

[policy]
"""

# The classes the small projects must reach.
SMALL_CLASSES = {"removed", "mod-removed", "added", "mod-added", "mod-split", "moved", "kind",
                 "aux"}


def sources(module: bool) -> tuple[dict[str, str], dict[str, str]]:
    """The base's and the head's sources (the module's docstring)."""
    def f(imports: list[str], body: str) -> str:
        if not module:
            return "".join(f"import {i}\n" for i in imports) + ("\n" + body if body else "")
        head = "module\n\n" + "".join(f"public import {i}\n" for i in imports)
        return head + ("\n@[expose] public section\n\n" + body if body else "")

    t = lambda n: f"theorem Small.{n} : True := trivial\n"  # noqa: E731
    # `simp` realises `Small.f.congr_simp` where it rewrites under `f`, whose instance argument
    # depends on the one rewritten; `eq_1` and the like are internal details, which never count.
    dec = lambda n: f"def Small.{n} (p : Prop) [Decidable p] : Nat := if p then 1 else 0\n"  # noqa: E731
    use = lambda n, f: (f"theorem Small.{n} (a b : Prop) [Decidable a] [Decidable b] (e : a ↔ b) :"  # noqa: E731
                        f" Small.{f} a = Small.{f} b := by simp only [e]\n")
    same = "def Small.same (n : Nat) : Nat := n + 1\n" + dec("f") + dec("g") + dec("h")
    base = {
        "Small/Same.lean": f([], same),
        "Small/A.lean": f(["Small.Same"],
                          t("mv") + t("sp1") + t("sp2") + t("oldName")
                          + "def Small.dt : True := trivial\n"
                          + "structure Small.S where\n  x : Nat\n"
                          + "inductive Small.I where\n  | a\n  | b\n"
                          + use("useG", "g")),
        "Small/X.lean": f(["Small.Same"], use("useH", "h")),
        "Small/Y.lean": f(["Small.Same"], t("y")),
        "Small/B.lean": f(["Small.Same"], t("b")),
        "Small/Old.lean": f([], t("o1") + t("o2")),
        "Small/Gone.lean": f([], t("gone")),
        "Small/Down.lean": f(["Small.A"], t("down")),
    }
    base["Small.lean"] = f([m[:-5].replace("/", ".") for m in sorted(base)], "")
    head = {
        "Small/Same.lean": base["Small/Same.lean"],
        "Small/A.lean": f(["Small.Same"],
                          t("newName")
                          + "theorem Small.dt : True := trivial\n"
                          + "def Small.S : Type := Nat\n"
                          + "def Small.S.mk (n : Nat) : Small.S := n\n"
                          + "structure Small.T where\n  y : Nat\n"
                          + t("useG")
                          + use("useF", "f")),
        "Small/X.lean": f(["Small.Same"], t("useH")),
        "Small/Y.lean": f(["Small.Same"], use("y", "h")),
        "Small/B.lean": f(["Small.Same"], t("b") + t("mv")),
        "Small/Renamed.lean": f([], t("o1") + t("o2")),
        "Small/Split.lean": f([], t("sp1") + t("sp2")),
        "Small/New.lean": f([], t("fresh")),
        "Small/Down.lean": base["Small/Down.lean"],
    }
    head["Small.lean"] = f([m[:-5].replace("/", ".") for m in sorted(head)], "")
    return base, head


def small(work: Path) -> None:
    toolchain = (TOOL / "lean-toolchain").read_text().strip()
    for module in (False, True):
        small_case(work / ("module" if module else "plain"), toolchain, module)


def small_case(work: Path, toolchain: str, module: bool) -> None:
    label = "small, " + ("in the module system" if module else "plain")
    print(f"=== {label}, {toolchain}")
    base_src, head_src = sources(module)
    base, head = work / "base", work / "head"
    S.make_project(base, base_src, toolchain)
    S.make_project(head, head_src, toolchain)
    profile = work / "small.toml"
    profile.write_text(PROFILE)
    changed = sorted(f for f in set(base_src) | set(head_src)
                     if base_src.get(f) != head_src.get(f))
    (work / "changed.txt").write_text("".join(f + "\n" for f in changed))
    for side in (base, head):
        core_dump(side, work / f"dump.{side.name}", ["Small"])
    py = py_delta(work / "dump.base", work / "dump.head", profile)
    (work / "python.json").write_text(py)
    print(f"  the Python: {summary(py)}")
    missing = SMALL_CLASSES - {it["cls"] for it in json.loads(py)["items"]}
    if missing:
        fail(f"{label}: the Python's delta has no {sorted(missing)}")
    sh(["lake", "--dir", str(TOOL), "build", "apidiff"], cwd=head)
    env = S.lake_env(head)
    args = ["--base-dir", str(base), "--profile", str(profile), "--work", str(work / "run"),
            "--changed", str(work / "changed.txt")]
    both_ways(label, head, args, env, py, work)

    # `explain`: what it says of a moved name, an unchanged one, a type whose kind changed and a
    # deleted module.
    want = {
        "Small.mv": ["link same: Small.mv → Small.mv", "listed in [moved] Small.mv: "
                     "Small.A → Small.B  (by names.moved)"],
        "Small.same": ["not compared: its module's olean files are the same on both sides",
                       "nothing lists it"],
        "Small.h.congr_simp": ['"rs": true', "listed in [aux] Small.h.congr_simp: realised in "
                               "Small.Y (was Small.X)  (by names.moved)"],
        "Small.S": ['"k": "ind"', '"k": "def"', "listed in [kind] Small.S: was an inductive "
                    "type, now a definition  (by names.kind)"],
        "Small.S.rec": ["carried by [kind] Small.S, as `made`  (by names.kind)"],
        "Small.Old": ['base: {"mod": "Small.Old", "file": "Small/Old.lean"}  (selected: the '
                      "head lacks it)", "head: no declaration or module",
                      "listed in [mod-removed] Small.Old  (by names.leftovers)"],
    }
    for name, lines in want.items():
        r = S.sh(["/usr/bin/env", str(BIN), "explain", name, *args], cwd=head, env=env,
                 check=False)
        out = r.stdout
        (work / f"explain.{name}.txt").write_text(out)
        if r.returncode != 0 or not all(l in out for l in lines):
            fail(f"{label}: explain {name} exited {r.returncode}, or lacks one of {lines}:\n"
                 f"{out}{r.stderr[-2000:]}")
    print(f"  explain: {', '.join(want)} as meant"
          if not any(f.startswith(label + ": explain") for f in failures) else "")


# --- recordings ------------------------------------------------------------------------------


def side_dump(wt: Path, rev: str, env0: dict, out: Path) -> tuple[str, float]:
    """REV checked out in WT, its oleans fetched, and dumped by the core dumper."""
    sh(["git", "-C", str(wt), "checkout", "--detach", "-q", rev])
    r = sh(["lake", "exe", "cache", "get"], cwd=wt, env=env0)
    last = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else ""
    secs = core_dump(wt, out, ["Mathlib"])
    return last, secs


def recording(label: str, wt: Path, snap: Path, work: Path, env0: dict, reuse: bool) -> None:
    row = next(l.split("\t") for l in (HERE / "data/case-studies/index.tsv").read_text()
               .splitlines() if l.split("\t")[0] == label)
    head, base = row[2], row[3]
    dumps = [work / label / f"dump.{side}" for side in ("base", "head")]
    if not (reuse and all((d / "api.jsonl").exists() for d in dumps)):
        dumps = [None, None]
    pair(label, wt, base, head, snap / label / "base.json", work, env0, *dumps)


def pair(label: str, wt: Path, base: str, head: str, base_snapshot: Path, work: Path, env0: dict,
         base_dump: Path | None = None, head_dump: Path | None = None) -> None:
    """One pair of commits: the Python on dumps of both (made here unless given), and the Lean
    tool in WT at HEAD, with the base's index made from its snapshot."""
    out = work / label
    out.mkdir(parents=True, exist_ok=True)
    free = shutil.disk_usage(str(work)).free / 1e9
    if free < 5:
        sys.exit(f"{label}: only {free:.1f} GB free; stopping")
    print(f"=== {label}: base {base[:11]}, head {head[:11]}")
    if base_dump is None:
        last, secs = side_dump(wt, base, env0, out / "dump.base")
        print(f"  the base: {last}; dumped in {secs:.1f} s")
        base_dump = out / "dump.base"
    if head_dump is None:
        last, secs = side_dump(wt, head, env0, out / "dump.head")
        print(f"  the head: {last}; dumped in {secs:.1f} s")
        head_dump = out / "dump.head"
    else:
        sh(["git", "-C", str(wt), "checkout", "--detach", "-q", head])
        r = sh(["lake", "exe", "cache", "get"], cwd=wt, env=env0)
        print("  the head: " + (r.stdout.strip().splitlines() or [""])[-1])
    print(f"  {(wt / 'lean-toolchain').read_text().strip()}")
    profile = TOOL / "profiles" / "mathlib.toml"
    py = py_delta(base_dump, head_dump, profile)
    (out / "python.json").write_text(py)
    print(f"  the Python: {summary(py)}")
    changed = sh(["git", "-C", str(wt), "diff", "--no-renames", "--name-only", base, head]).stdout
    (out / "changed.txt").write_text(changed)
    (out / "base.idx").write_text(S.index_from_snapshot(base_snapshot, wt, base))
    sh(["lake", "--dir", str(TOOL), "build", "apidiff"], cwd=wt)
    env = S.lake_env(wt) | {"MATHLIB_CACHE_DIR": env0["MATHLIB_CACHE_DIR"]}
    args = ["--base-index", str(out / "base.idx"), "--work", str(out / "run"),
            "--changed", str(out / "changed.txt")]
    runs = both_ways(label, wt, args, env, py, out)
    (out / "run.txt").write_text("".join(f"--- {how}, peak RSS {rss}\n{log}\n"
                                         for how, (log, rss) in runs.items()))


def recordings(a) -> None:
    if "MATHLIB_CACHE_DIR" not in os.environ:
        sys.exit("set MATHLIB_CACHE_DIR to the directory with both sides' archives")
    env0 = dict(os.environ)
    for label in a.labels or S.LABELS:
        recording(label, Path(a.wt).resolve(), Path(a.snap), Path(a.work).resolve(), env0,
                  a.reuse)


def reduce_prototype(src: Path, dest: Path) -> None:
    """A prototype dump as the core dumper writes `api.jsonl`: a header, names' fields, and the
    rows sorted by name, which the prototype's are not. The Python breaks a tie in `renamed` by
    the order of the rows."""
    keep = ["n", "k", "m", "rs", "l"]
    decls, mods = [], []
    with open(src) as fh:
        for line in fh:
            if not line.strip():
                continue
            r = json.loads(line)
            if "mod" in r:
                mods.append({"mod": r["mod"], **({"src": r["src"]} if r.get("src") else {})})
            else:
                decls.append({k: r[k] for k in keep if r.get(k) not in (None, False)})
    with open(dest, "w") as fh:
        fh.write(json.dumps({"schema": 1, "fields": {"n": 1, "mod": 1, "k": 1, "m": 1, "rs": 1,
                                                     "l": 1, "src": 1}}) + "\n")
        for r in sorted(decls, key=lambda r: r["n"]) + sorted(mods, key=lambda r: r["mod"]):
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")


def pair44270(a) -> None:
    if "MATHLIB_CACHE_DIR" not in os.environ:
        sys.exit("set MATHLIB_CACHE_DIR to the directory with both sides' archives")
    work = Path(a.work).resolve()
    src = Path(a.pair)
    out = work / PAIR["label"]
    out.mkdir(parents=True, exist_ok=True)
    for side, f in (("base", "real.base.jsonl"), ("head", "head.jsonl")):
        (out / f"dump.{side}").mkdir(exist_ok=True)
        reduce_prototype(src / f, out / f"dump.{side}" / "api.jsonl")
    pair(PAIR["label"], Path(a.wt).resolve(), PAIR["base"], PAIR["head"], src / "base.json", work,
         dict(os.environ), out / "dump.base", out / "dump.head")


def main() -> None:
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("small")
    s.add_argument("--work", default=None)
    r = sub.add_parser("recordings")
    r.add_argument("--wt", required=True)
    r.add_argument("--snap", required=True)
    r.add_argument("--work", required=True)
    r.add_argument("--reuse", action="store_true")
    r.add_argument("labels", nargs="*")
    q = sub.add_parser("pair44270")
    q.add_argument("--wt", required=True)
    q.add_argument("--pair", required=True)
    q.add_argument("--work", required=True)
    a = p.parse_args()
    if a.cmd == "small":
        import tempfile
        work = Path(a.work).resolve() if a.work else Path(tempfile.mkdtemp(prefix="engine."))
        small(work)
    elif a.cmd == "recordings":
        recordings(a)
    else:
        pair44270(a)
    if failures:
        print(f"\n{len(failures)} failures")
        sys.exit(1)
    print("\nall as expected")


if __name__ == "__main__":
    main()
