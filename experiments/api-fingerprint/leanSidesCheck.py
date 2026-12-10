#!/usr/bin/env python3
"""The Lean tool's reading of both sides, against the olean probe's, on the six recordings and on
small projects built from source.

    leanSidesCheck.py small [--work DIR]
    leanSidesCheck.py recordings --wt WT --snap SNAP --work DIR [--download LABEL] [LABEL …]

`FINDINGS.md`, *Reading both sides (step 2, commit 2)*: `apidiff index` and `apidiff run`'s selection,
fetching, checking and the two imports, in the clone of apidiff (`TOOL`).

* **`small`** builds small Lake projects from source with the current toolchain, a base and a
  head that changes a docstring, drops a module and adds one, and runs `apidiff run --base-dir`
  in the head. Three times: plain, in the module system, and downstream, as a project downstream
  of Mathlib is: outside the module system, on a dependency in it, with one file of its own in
  it too, whose docstring the head also changes (`PLAN.md`, step 8, probe 1). The selection
  must be the modules whose files differ or which the head lacks, and the base view must have
  the base's modules. Then the refusals: a stale `.hash` file, another toolchain, and another
  dependency.
* **`recordings`** runs the six probed recordings (`FINDINGS.md`, *The base view (P5)*) in the
  mathlib4 worktree WT. SNAP holds each one's `sides.sh` snapshots (SNAP/LABEL/base.json,
  head.json, head.lookup); `oleanProbe/results/LABEL/p5.ltars.txt` is what `baseview.sh`
  selected. For
  each: the head is checked out and its oleans fetched with `cache get`; `apidiff index` on the
  head's build must equal the index made from the head's snapshot; the base's index is made
  from the base's snapshot; and `apidiff run --base-index` must select the modules that
  `baseview.py` listed, with their archives, in the same order, and import both sides.
  MATHLIB_CACHE_DIR must be set, and holds the base's archives; with `--download LABEL`, that
  recording runs a second time with an empty MATHLIB_CACHE_DIR, so that every archive is
  downloaded. Times and peak RSS go to DIR/LABEL/run.txt.

Exits 1 if anything differs.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
# The tool: the clone of apidiff beside this checkout, `../apidiff`, or the package that APIDIFF
# names, as in apidiff's `README.md`.
TOOL = Path(os.environ.get("APIDIFF") or HERE.parents[2] / "apidiff").resolve()
BIN = TOOL / ".lake" / "build" / "bin" / "apidiff"
LABELS = ["45083", "46072", "44011", "45277", "45526", "46196"]

failures: list[str] = []


def fail(msg: str) -> None:
    print(f"FAIL: {msg}")
    failures.append(msg)


def sh(cmd: list[str], cwd: Path | None = None, env: dict | None = None,
       check: bool = True) -> subprocess.CompletedProcess:
    r = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True)
    if check and r.returncode != 0:
        sys.exit(f"{' '.join(map(str, cmd))} exited {r.returncode}:\n{r.stdout}\n{r.stderr}")
    return r


def lake_env(wt: Path) -> dict:
    """The environment `lake env` gives in WT, so that the tool runs under `/usr/bin/time`."""
    import os
    env = dict(os.environ)
    for k in ("LEAN_PATH", "LEAN_SYSROOT"):
        env[k] = sh(["lake", "env", "printenv", k], cwd=wt).stdout.strip()
    return env


def run_tool(wt: Path, args: list[str], env: dict) -> tuple[int, str, float | None]:
    """`apidiff ARGS` in WT under `/usr/bin/time -l`: its exit code, standard error and peak RSS
    in GB."""
    r = sh(["/usr/bin/time", "-l", str(BIN), *args], cwd=wt, env=env, check=False)
    m = re.search(r"(\d+)\s+maximum resident set size", r.stderr)
    log = "\n".join(l for l in r.stderr.splitlines()
                    if l.startswith("apidiff:") or re.match(r"^  \d+\t", l))
    return r.returncode, log, int(m.group(1)) / 1e9 if m else None


def index_from_snapshot(snap: Path, wt: Path, rev: str) -> str:
    """The index `apidiff index` would write at REV, from an `oleanHashes.py snapshot` of its
    build, with REV's `lean-toolchain` and `lake-manifest.json`."""
    show = lambda f: sh(["git", "-C", str(wt), "show", f"{rev}:{f}"]).stdout
    tc = show("lean-toolchain").strip()
    pk = sorted((p["name"], p.get("rev") or f"dir:{p.get('dir', '?')}")
                for p in json.loads(show("lake-manifest.json"))["packages"])

    def h(row: dict, ext: str) -> str:
        a = row.get(ext)
        return a["lake"].lower().rjust(16, "0") if a and a.get("lake") else "-"

    s = json.load(open(snap))
    out = [f"apidiff-index 1\ntoolchain {tc}\n"] + [f"package {n} {r}\n" for n, r in pk] + ["\n"]
    for m in sorted(s):
        r = s[m]
        cols = [m, r["ltar"], h(r, ".olean"), h(r, ".olean.server"), h(r, ".olean.private")]
        out.append("\t".join(cols) + "\n")
    return "".join(out)


def whys(log: str) -> dict[str, int]:
    """The counts by reason from `run`'s summary, or from `baseview.py list`'s."""
    out = {}
    for line in log.splitlines():
        m = re.match(r"^\s+(\d+)\s+(.+)$", line)
        if m and not m.group(2)[0].isdigit():
            out[m.group(2).strip()] = int(m.group(1))
    return out


# --- small projects --------------------------------------------------------------------------

LAKEFILE = 'name = "small"\ndefaultTargets = ["Small"]\n\n[[lean_lib]]\nname = "Small"\n'
# Downstream, the project requires `dep`, built beside it, whose files are in the module system.
REQUIRE = '\n[[require]]\nname = "dep"\npath = "../dep"\n'
DEP_LAKEFILE = 'name = "dep"\ndefaultTargets = ["Dep"]\n\n[[lean_lib]]\nname = "Dep"\n'
DEP = {"Dep.lean": "module\n\npublic import Dep.X\n",
       "Dep/X.lean": "module\n\n@[expose] public section\n\ndef Dep.x : Nat := 1\n"}
MODES = {"plain": "plain", "module": "in the module system",
         "downstream": "downstream, on a dependency in the module system"}
PROFILE = ('# The small projects\' profile.\nroots = ["Small"]\nfeatures = ["names"]\n\n'
           '[cache]\nurl = "file:///nonexistent"\n')


def sources(mode: str) -> tuple[dict[str, str], dict[str, str]]:
    """The base's and the head's sources: the head changes `Small.B`'s docstring, drops `Small.C`
    (two constants) and adds `Small.D` (one). In `module`, every file is in the module system,
    as Mathlib's are, and Lean writes `.olean.server` and `.olean.private` beside the `.olean`;
    in `plain`, the `.olean` alone. In `downstream`, the files are plain but `Small.A`, which is
    in the module system and imports `Dep.X`, and whose docstring the head changes too."""
    def f(imports: list[str], body: str, module: bool = mode == "module") -> str:
        if not module:
            return "".join(f"import {i}\n" for i in imports) + ("\n" + body if body else "")
        head = "module\n\n" + "".join(f"public import {i}\n" for i in imports)
        return head + ("\n@[expose] public section\n\n" + body if body else "")

    base = {
        "Small.lean": f(["Small.A", "Small.B", "Small.C", "Small.E"], ""),
        "Small/A.lean": (f(["Dep.X"], "/-- The base's docstring. -/\ndef Small.a : Nat := Dep.x\n",
                           module=True) if mode == "downstream"
                         else f([], "def Small.a : Nat := 1\n")),
        "Small/B.lean": f(["Small.A"],
                          "/-- The base's docstring. -/\ntheorem Small.b : Small.a = 1 := rfl\n"),
        "Small/C.lean": f([], "def Small.c : Nat := 2\n\ndef Small.c' : Nat := 3\n"),
        "Small/E.lean": f(["Small.B"], "def Small.e : Nat := Small.a\n"),
    }
    head = dict(base)
    del head["Small/C.lean"]
    head["Small.lean"] = f(["Small.A", "Small.B", "Small.D", "Small.E"], "")
    head["Small/B.lean"] = base["Small/B.lean"].replace("The base's", "The head's")
    head["Small/D.lean"] = f([], "def Small.d : Nat := 4\n")
    if mode == "downstream":
        head["Small/A.lean"] = base["Small/A.lean"].replace("The base's", "The head's")
    return base, head


def make_project(root: Path, files: dict[str, str], toolchain: str,
                 lakefile: str = LAKEFILE) -> None:
    if root.exists():
        shutil.rmtree(root)
    root.mkdir(parents=True)
    (root / "lean-toolchain").write_text(toolchain + "\n")
    (root / "lakefile.toml").write_text(lakefile)
    for f, src in files.items():
        (root / f).parent.mkdir(parents=True, exist_ok=True)
        (root / f).write_text(src)
    sh(["lake", "build"], cwd=root)


def small(work: Path) -> None:
    toolchain = (TOOL / "lean-toolchain").read_text().strip()
    for mode in MODES:
        small_case(work / mode, toolchain, mode)


def small_case(work: Path, toolchain: str, mode: str) -> None:
    label = "small, " + MODES[mode]
    print(f"=== {label}, {toolchain}")
    base_src, head_src = sources(mode)
    base, head = work / "base", work / "head"
    lakefile = LAKEFILE
    if mode == "downstream":
        make_project(work / "dep", DEP, toolchain, DEP_LAKEFILE)
        lakefile += REQUIRE
    make_project(base, base_src, toolchain, lakefile)
    make_project(head, head_src, toolchain, lakefile)
    (work / "small.toml").write_text(PROFILE)
    sh(["lake", "--dir", str(TOOL), "build", "apidiff"], cwd=head)
    env = lake_env(head)
    args = ["run", "--base-dir", str(base), "--profile", str(work / "small.toml"),
            "--work", str(work / "run")]
    code, log, rss = run_tool(head, args, env)
    print(log)
    if code != 0:
        fail(f"{label}: exited {code}")
        return
    sel = (work / "run" / "selection.tsv").read_text().splitlines()
    got = {l.split("\t")[0]: l.split("\t")[2] for l in sel}
    want_mods = ["Small", "Small.A", "Small.B", "Small.C"] if mode == "downstream" \
        else ["Small", "Small.B", "Small.C"]
    if sorted(got) != want_mods:
        fail(f"{label}: selected {sorted(got)}, not {want_mods}")
    # A docstring is in `.olean.server` in the module system, and in the `.olean` otherwise.
    if mode == "downstream" and got.get("Small.A") != ".olean.server":
        fail(f"{label}: Small.A selected for {got.get('Small.A')!r}, not .olean.server alone")
    want_b = ".olean.server" if mode == "module" else ".olean"
    if got.get("Small.B") != want_b:
        fail(f"{label}: Small.B selected for {got.get('Small.B')!r}, not {want_b} alone")
    if got.get("Small.C") != "the head lacks it":
        fail(f"{label}: Small.C selected for {got.get('Small.C')!r}")
    if "only on the base: Small.C; only at the head: Small.D" not in log:
        fail(f"{label}: the base view's modules are not the base's")
    # The base view has c and c' where the head has d: one constant more.
    n = [int(m) for m in re.findall(r"modules, (\d+) constants", log)]
    if len(n) != 2 or n[1] != n[0] + 1:
        fail(f"{label}: constants {n}, where the base view should have one more than the head")

    # The refusals. Each edits the base, runs, expects exit 1 and a message, and undoes the edit.
    def refused(what: str, path: Path, edit, want: str) -> None:
        old = path.read_text()
        path.write_text(edit(old))
        try:
            code, log, _ = run_tool(head, args, env)
        finally:
            path.write_text(old)
        if code != 1 or want not in log:
            fail(f"{label}, {what}: exited {code}, wanted 1 and {want!r}:\n{log}")
        else:
            print(f"refused as meant: {what}")

    hashf = base / ".lake/build/lib/lean/Small" / f"B{want_b}.hash"
    refused("a stale .hash file", hashf, lambda s: "0123456789abcdef",
            "are not those the index names")
    refused("another toolchain", base / "lean-toolchain", lambda s: "leanprover/lean4:v4.0.0\n",
            "the base was built with leanprover/lean4:v4.0.0")

    def add_dep(s: str) -> str:
        j = json.loads(s)
        j["packages"].append({"name": "batteries", "rev": "0" * 40, "type": "git"})
        return json.dumps(j)

    refused("another dependency", base / "lake-manifest.json", add_dep,
            "the dependency batteries is at")


# --- recordings ------------------------------------------------------------------------------


def recording(label: str, wt: Path, snap: Path, work: Path, env0: dict,
              download: bool) -> None:
    import os
    work.mkdir(parents=True, exist_ok=True)
    free = shutil.disk_usage(str(work)).free / 1e9
    if free < 5:
        sys.exit(f"{label}: only {free:.1f} GB free; stopping before the head's oleans are fetched")
    row = next(l.split("\t") for l in (HERE / "data/case-studies/index.tsv").read_text().splitlines()
               if l.split("\t")[0] == label)
    head, base = row[2], row[3]
    out = work / label
    out.mkdir(parents=True, exist_ok=True)
    sh(["git", "-C", str(wt), "checkout", "--detach", "-q", head])
    print(f"=== {label}: head {head[:11]}, base {base[:11]}, "
          f"{(wt / 'lean-toolchain').read_text().strip()}")
    r = sh(["lake", "exe", "cache", "get"], cwd=wt, env=env0)
    print("  " + r.stdout.strip().splitlines()[-1])
    sh(["lake", "--dir", str(TOOL), "build", "apidiff"], cwd=wt)
    env = lake_env(wt) | {"MATHLIB_CACHE_DIR": env0["MATHLIB_CACHE_DIR"]}

    # `apidiff index` on the head's build, against the head's snapshot.
    r = sh([str(BIN), "index", str(snap / label / "head.lookup"), "--out", str(out / "head.idx")],
           cwd=wt, env=env)
    want = index_from_snapshot(snap / label / "head.json", wt, head)
    if (out / "head.idx").read_text() != want:
        fail(f"{label}: apidiff index differs from the head's snapshot")
    else:
        n = want.count("\n") - want.split("\n\n")[0].count("\n") - 2
        print(f"  apidiff index: the head's snapshot's, {n} modules")

    (out / "base.idx").write_text(index_from_snapshot(snap / label / "base.json", wt, base))
    runs = [("cache", env)]
    if download:
        empty = out / "emptycache"
        if empty.exists():
            shutil.rmtree(empty)
        empty.mkdir()
        runs.append(("download", env | {"MATHLIB_CACHE_DIR": str(empty)}))
    probe = [l.split() for l in
             (HERE / "oleanProbe/results" / label / "p5.ltars.txt").read_text().splitlines()]
    probe_whys = whys((HERE / "oleanProbe/results" / label / "p5.baseview.txt").read_text())
    report = []
    for how, e in runs:
        code, log, rss = run_tool(wt, ["run", "--base-index", str(out / "base.idx"),
                                       "--work", str(out / "run")], e)
        report.append(f"--- {how}, peak RSS {rss:.2f} GB\n{log}\n")
        print("\n".join("  " + l for l in log.splitlines()))
        print(f"  peak RSS {rss:.2f} GB")
        if code != 0:
            fail(f"{label} ({how}): exited {code}")
            continue
        sel = [l.split("\t") for l in (out / "run" / "selection.tsv").read_text().splitlines()]
        if [s[:2] for s in sel] != probe:
            fail(f"{label} ({how}): selected {len(sel)} modules, baseview.py {len(probe)}, "
                 "or their archives or order differ")
        got = {k.replace(", ", ", "): v for k, v in whys(log).items()}
        if got != probe_whys:
            fail(f"{label} ({how}): reasons {got}, baseview.py {probe_whys}")
        if how == "download" and f"0 from the cache's directory, {len(probe)} downloaded" not in log:
            fail(f"{label} (download): not every archive was downloaded")
    (out / "run.txt").write_text("".join(report))
    print(f"  {len(probe)} modules and archives as baseview.py listed them"
          if not any(f.startswith(label) for f in failures) else "")


def recordings(a) -> None:
    import os
    if "MATHLIB_CACHE_DIR" not in os.environ:
        sys.exit("set MATHLIB_CACHE_DIR to the directory with the bases' archives")
    env0 = dict(os.environ)
    for label in a.labels or LABELS:
        recording(label, Path(a.wt).resolve(), Path(a.snap), Path(a.work).resolve(),
                  env0, label in a.download)


def main() -> None:
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("small")
    s.add_argument("--work", default=None)
    r = sub.add_parser("recordings")
    r.add_argument("--wt", required=True)
    r.add_argument("--snap", required=True)
    r.add_argument("--work", required=True)
    r.add_argument("--download", action="append", default=[])
    r.add_argument("labels", nargs="*")
    a = p.parse_args()
    if a.cmd == "small":
        import tempfile
        work = Path(a.work).resolve() if a.work else Path(tempfile.mkdtemp(prefix="sides."))
        small(work)
    else:
        recordings(a)
    if failures:
        print(f"\n{len(failures)} failures")
        sys.exit(1)
    print("\nall as expected")


if __name__ == "__main__":
    main()
