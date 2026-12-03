#!/usr/bin/env python3
"""layoutBench.py — what reading an API dump costs when its fields are spread over several
files and joined by name: the measurement behind the one file per process of `ARCHITECTURE.md` at `f2f152d`.

Usage:
  layoutBench.py DUMP WORKDIR [--runs N]

`DUMP` is a full `api.jsonl`, with its header. `WORKDIR` receives one directory per layout:

* `one`: the dump as it is;
* `two`: the hashes (`t`, `te`, `v`, `nu`, `uo`) in a second file, every row in both, as
  step 2b's hasher writes them;
* `features`: one file per group of fields (`FEATURES`), every row in each;
* `features-sparse`: the same, a row only where it has a value, but in `names`;
* `per-field`: one file per field, every row in each;
* `per-field-sparse`: the same, a row only where it has a value, but in `k`.

Module rows go whole into the first file. For each layout it prints the number of files,
their raw and gzipped size, and the best of `N` reads, each in a fresh process, merging rows
by `n` and `mod`, with that read's peak memory. Times on a laptop mean nothing on their own
(the user, 2026-11-15: time on hosted runners only); read the ratios between layouts.
"""

from __future__ import annotations

import argparse
import gzip
import json
import resource
import subprocess
import sys
import time
from pathlib import Path

HASHES = {"t", "te", "v", "nu", "uo"}

# The groups `ARCHITECTURE.md` at `f2f152d` names, by the fields each dumps. A declaration field in none of
# them goes to `names`.
FEATURES = {
    "names": {"k", "m", "l", "rs"},
    "deprecations": {"dep", "al"},
    "attributes": {"a"},
    "docs": {"d"},
    "modifiers": {"p", "mt", "g"},
    "translations": {"x"},
    "statements": HASHES,
}


def dumps(row: dict) -> str:
    return json.dumps(row, separators=(",", ":"), ensure_ascii=False)


def split(header: dict, decls: list[dict], mods: list[dict], out: Path,
          groups: dict[str, set], sparse: bool) -> None:
    """Write one file per group, the first also holding the module rows. Sparse, a file but
    the first leaves out a row with nothing but `n`."""
    out.mkdir(parents=True, exist_ok=True)
    names = list(groups)
    for i, g in enumerate(names):
        fs = groups[g]
        with (out / f"{g}.jsonl").open("w") as h:
            h.write(dumps({"schema": header.get("schema", 1),
                           "fields": {f: v for f, v in header["fields"].items()
                                      if f in fs or f == "n" or (i == 0 and f == "mod")}})
                    + "\n")
            for r in decls:
                row = {k: v for k, v in r.items() if k == "n" or k in fs}
                if sparse and i > 0 and len(row) == 1:
                    continue
                h.write(dumps(row) + "\n")
            if i == 0:
                for r in mods:
                    h.write(dumps(r) + "\n")


def layouts(header: dict, decls: list[dict]) -> dict[str, tuple[dict[str, set], bool]]:
    decl_fields = sorted({k for r in decls for k in r} - {"n"})
    features = {g: set(fs) for g, fs in FEATURES.items()}
    features["names"] |= set(decl_fields) - set().union(*FEATURES.values())
    per_field = {f: {f} for f in ["k", *[f for f in decl_fields if f != "k"]]}
    return {
        "two": ({"main": set(decl_fields) - HASHES, "hashes": HASHES}, False),
        "features": (features, False),
        "features-sparse": (features, True),
        "per-field": (per_field, False),
        "per-field-sparse": (per_field, True),
    }


def read(paths: list[Path]) -> tuple[int, int]:
    """Read and merge, as a reader joining by name would."""
    decls: dict[str, dict] = {}
    mods: dict[str, dict] = {}
    for p in paths:
        with p.open("rb") as fh:
            json.loads(fh.readline())
            for raw in fh:
                row = json.loads(raw)
                if "n" in row:
                    have = decls.get(row["n"])
                    if have is None:
                        decls[row["n"]] = row
                    else:
                        have.update(row)
                else:
                    mods.setdefault(row["mod"], {}).update(row)
    return len(decls), len(mods)


def peak_mb() -> float:
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return rss / 2**20 if sys.platform == "darwin" else rss / 2**10  # bytes on macOS, KiB on Linux


def time_read(d: Path) -> None:
    """The `--read` mode: one timed read of a layout's files, in this process."""
    paths = sorted(d.glob("*.jsonl"))
    t0 = time.perf_counter()
    n, m = read(paths)
    print(json.dumps({"s": time.perf_counter() - t0, "mb": peak_mb(), "decls": n, "mods": m}))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("dump", type=Path, nargs="?")
    ap.add_argument("workdir", type=Path, nargs="?")
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--read", type=Path, help=argparse.SUPPRESS)
    args = ap.parse_args(argv)
    if args.read:
        time_read(args.read)
        return 0
    if not (args.dump and args.workdir):
        ap.error("DUMP and WORKDIR are required")

    with args.dump.open() as fh:
        header = json.loads(fh.readline())
        rows = [json.loads(line) for line in fh if line.strip()]
    decls = [r for r in rows if "n" in r]
    mods = [r for r in rows if "n" not in r]
    one = args.workdir / "one"
    one.mkdir(parents=True, exist_ok=True)
    (one / "api.jsonl").write_bytes(args.dump.read_bytes())
    for name, (groups, sparse) in layouts(header, decls).items():
        split(header, decls, mods, args.workdir / name, groups, sparse)

    print(f"{len(decls)} declarations, {len(mods)} modules; best of {args.runs} reads")
    print(f"{'layout':<18}{'files':>6}{'raw MB':>9}{'gzip MB':>9}{'read s':>8}{'ratio':>7}"
          f"{'peak MB':>9}")
    base = None
    for name in ["one", "two", "features-sparse", "features", "per-field-sparse", "per-field"]:
        d = args.workdir / name
        files = sorted(d.glob("*.jsonl"))
        raw = sum(f.stat().st_size for f in files) / 1e6
        gz = sum(len(gzip.compress(f.read_bytes(), 6)) for f in files) / 1e6
        runs = [json.loads(subprocess.run([sys.executable, __file__, "--read", str(d)],
                                          capture_output=True, text=True, check=True).stdout)
                for _ in range(args.runs)]
        best = min(runs, key=lambda r: r["s"])
        assert best["decls"] == len(decls) and best["mods"] == len(mods), name
        base = base or best["s"]
        print(f"{name:<18}{len(files):>6}{raw:>9.1f}{gz:>9.1f}{best['s']:>8.2f}"
              f"{best['s'] / base:>6.1f}x{best['mb']:>9.0f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
