#!/usr/bin/env python3
"""Probe 2 (PLAN.md, step 8): the base from Lake's own cache, by the base's revision.

    lakeCache.py WORK [--head-o] [MODE …]

MODE is one of `leanSidesCheck.py small`'s cases, plain, module and downstream; all three by
default. For each, in WORK/MODE, with the tool's toolchain:

1. **Master's CI.** A git repository whose first commit is the base and second the head. A
   clone at the base builds with Lake's artifact cache and `lake build -o`, and `lake cache put`
   uploads the mappings and archives to a local S3-style service, by the base's revision.
2. **The PR's CI.** A clone at the head builds with an empty Lake cache of its own; with
   `--head-o`, by `lake build -o`, which packs an archive (`.ltar`) for each module, as master's
   CI does.
3. **The base from Lake's cache.** A worktree of the PR's clone at the base, sharing its Lake
   cache: `lake cache get --mappings-only`, then `lake build`. What the service serves in each
   step is logged, and what Lake did to each module.
4. **The tool.** `apidiff run --base-dir` in the head, from that worktree and from master's
   clone, built from source: the selection and the delta must be the same.

Writes WORK/MODE/report.txt. Exits 1 if the two runs differ or a step fails. No Mathlib; the
service is a thread of this script that stores what is PUT and serves it back.
"""
from __future__ import annotations

import http.server
import json
import os
import shutil
import subprocess
import sys
import threading
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import leanSidesCheck as lsc  # noqa: E402

# --- the service ------------------------------------------------------------------------------

LOG: list[tuple[str, str, int, int]] = []  # method, path, status, bytes


def serve(root: Path) -> int:
    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):  # quiet
            pass

        def do_PUT(self):
            n = int(self.headers.get("Content-Length", 0))
            data = self.rfile.read(n)
            p = root / self.path.lstrip("/")
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data)
            LOG.append(("PUT", self.path, 200, n))
            self.send_response(200)
            self.send_header("Content-Length", "0")
            self.end_headers()

        def do_GET(self):
            p = root / self.path.lstrip("/").split("?")[0]
            if p.is_file():
                data = p.read_bytes()
                LOG.append(("GET", self.path, 200, len(data)))
                self.send_response(200)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
            else:
                LOG.append(("GET", self.path, 404, 0))
                self.send_response(404)
                self.send_header("Content-Length", "0")
                self.end_headers()

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv.server_address[1]


def lake_config(path: Path, port: int) -> None:
    path.write_text(
        'cache.defaultService = "local"\ncache.defaultUploadService = "local"\n\n'
        '[[cache.service]]\nname = "local"\nkind = "s3"\n'
        f'artifactEndpoint = "http://127.0.0.1:{port}/a"\n'
        f'revisionEndpoint = "http://127.0.0.1:{port}/r"\n'
        'hasPackageScopes = false\n')


# --- helpers ----------------------------------------------------------------------------------

def sh(cmd, cwd: Path, env: dict | None = None) -> str:
    r = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"{' '.join(map(str, cmd))} in {cwd} exited {r.returncode}:\n{r.stdout}\n{r.stderr}")
    return r.stdout + r.stderr


def git(cwd: Path, *args: str) -> str:
    return sh(["git", "-c", "user.name=probe", "-c", "user.email=probe@example.invalid",
               "-c", "commit.gpgsign=false", *args], cwd).strip()


def write_tree(root: Path, files: dict[str, str]) -> None:
    for f in root.glob("Small*"):
        shutil.rmtree(f) if f.is_dir() else f.unlink()
    for f, src in files.items():
        (root / f).parent.mkdir(parents=True, exist_ok=True)
        (root / f).write_text(src)


def lake_env(cache: Path, config: Path) -> dict:
    env = dict(os.environ)
    env.update(LAKE_CACHE_DIR=str(cache), LAKE_CONFIG=str(config), LAKE_ARTIFACT_CACHE="true",
               LAKE_CACHE_KEY="probe:probe")
    env.pop("LAKE_NO_CACHE", None)
    return env


def actions(out: str) -> dict[str, list[str]]:
    """What `lake build -v` says it did, by action word: `Built`, `Replayed`, `Fetched`,
    `Unpacked`, … with the targets."""
    acts: dict[str, list[str]] = {}
    for line in out.splitlines():
        parts = line.split()
        for i, p in enumerate(parts[:-2]):
            if p.startswith("[") and p.endswith("]") and "/" in p and parts[i + 1][0].isupper():
                acts.setdefault(parts[i + 1], []).append(parts[i + 2])
                break
    return acts


def take_log() -> list[tuple[str, str, int, int]]:
    out = list(LOG)
    LOG.clear()
    return out


def ltar_modules(clone: Path) -> dict[str, str]:
    """Each module's archive in CLONE's build, by its content hash, from Lake's `.ltar.hash`."""
    lib = clone / ".lake/build/ir"
    return {f.read_text().strip(): str(f.relative_to(lib))[:-len(".ltar.hash")].replace("/", ".")
            for f in lib.rglob("*.ltar.hash")}


def fmt_log(log, names: dict[str, str] | None = None) -> list[str]:
    names = names or {}
    return [f"    {m} {s} {n:>8} {p}  {names.get(Path(p).stem, '')}" for m, p, s, n in log]


# --- one case ---------------------------------------------------------------------------------

def case(work: Path, mode: str, toolchain: str, head_o: bool, port: int, config: Path) -> bool:
    print(f"=== {mode}{' --head-o' if head_o else ''}, {toolchain}")
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    report: list[str] = [f"mode {mode}, toolchain {toolchain}, head -o {head_o}"]
    base_src, head_src = lsc.sources(mode)
    lakefile = lsc.LAKEFILE
    if mode == "downstream":
        lsc.make_project(work / "dep", lsc.DEP, toolchain, lsc.DEP_LAKEFILE)
        lakefile += lsc.REQUIRE

    # The repository: base, then head.
    origin = work / "origin"
    origin.mkdir()
    git(origin, "init", "-q", "-b", "master")
    (origin / "lean-toolchain").write_text(toolchain + "\n")
    (origin / "lakefile.toml").write_text(lakefile)
    (origin / ".gitignore").write_text("/.lake\n")
    write_tree(origin, base_src)
    git(origin, "add", "-A")
    git(origin, "commit", "-q", "-m", "base")
    base_rev = git(origin, "rev-parse", "HEAD")
    write_tree(origin, head_src)
    git(origin, "add", "-A")
    git(origin, "commit", "-q", "-m", "head")
    head_rev = git(origin, "rev-parse", "HEAD")

    # 1. Master's CI: the base, built and uploaded.
    master = work / "master"
    git(work, "clone", "-q", str(origin), str(master))
    git(master, "checkout", "-q", base_rev)
    env_m = lake_env(work / "cache-master", config)
    sh(["lake", "build", "-o", "outputs.jsonl"], master, env_m)
    take_log()
    sh(["lake", "cache", "put", "outputs.jsonl"], master, env_m)
    put = take_log()
    report.append(f"1. master's CI put {len(put)} files, "
                  f"{sum(n for *_, n in put)} bytes, for the base {base_rev[:7]}:")
    base_ltars = ltar_modules(master)
    report += fmt_log(put, base_ltars)
    mappings = [json.loads(l) for l in (master / "outputs.jsonl").read_text().splitlines()
                if l.strip()]
    report.append(f"   its mappings, {len(mappings)} lines; the first: {json.dumps(mappings[0])}")

    # 2. The PR's CI: the head, built with a Lake cache of its own.
    pr = work / "pr"
    git(work, "clone", "-q", str(origin), str(pr))
    git(pr, "checkout", "-q", head_rev)
    env_p = lake_env(work / "cache-pr", config)
    sh(["lake", "build", *(["-o", "outputs.jsonl"] if head_o else [])], pr, env_p)
    arts = sorted(p.name for p in (work / "cache-pr" / "artifacts").iterdir())
    head_ltars = ltar_modules(pr)
    shared = sorted(m for h, m in base_ltars.items() if h in head_ltars)
    report.append(f"2. the PR's CI built the head {head_rev[:7]}; its Lake cache holds "
                  f"{len(arts)} artifacts, {sum(a.endswith('.ltar') for a in arts)} of them "
                  f"archives; the base's archives the same as the head's: "
                  f"{', '.join(shared) or 'none'}")
    take_log()

    # 3. The base from Lake's cache, in a worktree of the PR's clone.
    bw = work / "pr-base"
    git(pr, "worktree", "add", "-q", "--detach", str(bw), base_rev)
    out = sh(["lake", "cache", "get", "--mappings-only", "--package", "small"], bw, env_p)
    got = take_log()
    report.append(f"3a. `lake cache get --mappings-only` at the base: {len(got)} requests")
    report += fmt_log(got)
    env_b = dict(env_p, LAKE_RESTORE_ARTIFACTS="true")
    out = sh(["lake", "build", "-v"], bw, env_b)
    got = take_log()
    acts = actions(out)
    report.append(f"3b. `lake build` at the base: {len(got)} requests, "
                  f"{sum(n for *_, n in got)} bytes")
    report += fmt_log(got, base_ltars)
    for a, ts in sorted(acts.items()):
        report.append(f"    {a}: {' '.join(ts)}")
    (work / "pr-base.build.log").write_text(out)
    ok = True

    # 4. The tool, from both bases.
    tool_env = lsc.lake_env(pr)
    profile = work / "small.toml"
    profile.write_text(lsc.PROFILE)
    results = {}
    for name, base_dir in [("from-cache", bw), ("from-source", master)]:
        args = ["run", "--base-dir", str(base_dir), "--profile", str(profile),
                "--work", str(work / f"run-{name}"), "--out", str(work / f"run-{name}/delta.json")]
        code, log, rss = lsc.run_tool(pr, args, tool_env)
        if code != 0:
            report.append(f"4. apidiff run --base-dir {name}: exited {code}\n{log}")
            ok = False
            continue
        d = work / f"run-{name}"
        results[name] = {f: (d / f).read_bytes() for f in ("selection.tsv", "delta.json")
                         if (d / f).exists()}
        report.append(f"4. apidiff run --base-dir {name}: selection "
                      + ", ".join(l.split("\t")[0] for l in
                                  (d / "selection.tsv").read_text().splitlines()
                                  if l and not l.startswith("#")))
    if len(results) == 2:
        same = results["from-cache"] == results["from-source"]
        report.append(f"   the two runs' selection.tsv and delta.json are "
                      f"{'the same' if same else 'DIFFERENT'} "
                      f"({', '.join(sorted(results['from-cache']))})")
        ok &= same
    (work / "report.txt").write_text("\n".join(report) + "\n")
    print("\n".join(report))
    return ok


def main() -> None:
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    work = Path(args.pop(0)).resolve()
    head_o = "--head-o" in args
    modes = [a for a in args if a != "--head-o"] or list(lsc.MODES)
    toolchain = (lsc.TOOL / "lean-toolchain").read_text().strip()
    work.mkdir(parents=True, exist_ok=True)
    (work / "service").mkdir(exist_ok=True)
    port = serve(work / "service")
    config = work / "lake-config.toml"
    lake_config(config, port)
    ok = True
    for mode in modes:
        ok &= case(work / mode, mode, toolchain, head_o, port, config)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
