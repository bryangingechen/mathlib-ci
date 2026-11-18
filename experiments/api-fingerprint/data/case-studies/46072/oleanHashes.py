"""Whether a rebuilt module's public `.olean` keeps its bytes: both sides of a PR compared.

    oleanHashes.py snapshot WORKTREE LOOKUP OUT.json
    oleanHashes.py compare BASE.json HEAD.json WORKTREE

`snapshot` records, for each `Mathlib` module in WORKTREE's `.lake`, the cache's name for it
(read from LOOKUP, the output of `lake exe cache lookup 'Mathlib.+'`) and, for each artifact,
its sha256, its size and the contents of Lake's `.hash` file beside it. Run it after
`lake exe cache get` at each side.

`compare` reads both snapshots. Modules whose cache name is the same got the same archive, so
only those whose name differs are compared: the modules the PR touches (from `git diff`
between the snapshots' commits, given in WORKTREE's repository as BASE_SHA and HEAD_SHA in the
environment) and those downstream of one. Downstream is read from the `import` lines of each
module's header at WORKTREE's checkout.
"""
import hashlib, json, os, re, subprocess, sys
from collections import Counter, deque

EXTS = [".olean", ".olean.private", ".olean.server", ".ir", ".ir.sig", ".ilean"]


def snapshot(wt, lookup, out):
    lib = os.path.join(wt, ".lake/build/lib/lean")
    ltar = {}
    for line in open(lookup):
        m = re.match(r"^(Mathlib\S*): .*/([0-9a-f]+)\.ltar$", line.strip())
        if m:
            ltar[m.group(1)] = m.group(2)
    rows = {}
    for mod in sorted(ltar):
        stem = os.path.join(lib, *mod.split("."))
        row = {"ltar": ltar[mod]}
        for ext in EXTS:
            p = stem + ext
            if not os.path.exists(p):
                row[ext] = None
                continue
            data = open(p, "rb").read()
            lake = open(p + ".hash").read().strip() if os.path.exists(p + ".hash") else None
            row[ext] = {"sha256": hashlib.sha256(data).hexdigest(), "size": len(data), "lake": lake}
        rows[mod] = row
    json.dump(rows, open(out, "w"), indent=0)
    print(f"{len(rows)} modules")


def header_imports(wt, mod):
    deps = []
    for line in open(os.path.join(wt, *mod.split(".")) + ".lean", encoding="utf-8"):
        s = line.strip()
        m = re.match(r"^(?:public\s+)?(?:meta\s+)?import\s+(?:all\s+)?(\S+)", s)
        if m:
            deps.append(m.group(1))
        elif s and deps and not s.startswith(("-", "/-")):
            break
    return deps


def compare(bj, hj, wt):
    base, head = json.load(open(bj)), json.load(open(hj))
    out = subprocess.run(["git", "-C", wt, "diff", "--no-renames", "--name-only",
                          os.environ["BASE_SHA"], os.environ["HEAD_SHA"], "--", "Mathlib/**.lean"],
                         capture_output=True, text=True, check=True).stdout
    touched = {f[:-5].replace("/", ".") for f in out.split()}
    sha = lambda row, e: (row[e] or {}).get("sha256")
    mods = sorted(set(base) & set(head))
    same_key = [m for m in mods if base[m]["ltar"] == head[m]["ltar"]]
    rebuilt = [m for m in mods if base[m]["ltar"] != head[m]["ltar"]]
    print(f"{len(mods)} modules; same cache name {len(same_key)}, different {len(rebuilt)}")
    bad = [m for m in same_key if any(sha(base[m], e) != sha(head[m], e) for e in EXTS)]
    print(f"same cache name, different bytes: {len(bad)}")
    pairs = disagree = 0
    for m in rebuilt:
        for e in EXTS:
            if base[m][e] and head[m][e]:
                pairs += 1
                disagree += (sha(base[m], e) == sha(head[m], e)) != (base[m][e]["lake"] == head[m][e]["lake"])
    print(f"rebuilt artifacts: {pairs}; Lake's .hash and sha256 disagree on equality for {disagree}")

    rdeps = {}
    for m in head:
        for d in header_imports(wt, m):
            rdeps.setdefault(d, []).append(m)
    def down(srcs):
        seen, q = set(), deque(srcs)
        while q:
            for y in rdeps.get(q.popleft(), []):
                if y not in seen:
                    seen.add(y); q.append(y)
        return seen - touched
    downstream = down(touched)
    print(f"downstream of a touched module by header imports: {len(downstream)}; "
          f"equal to the rebuilt modules not touched: {downstream == set(rebuilt) - touched}")

    for group, ms in [("touched", [m for m in rebuilt if m in touched]),
                      ("downstream", [m for m in rebuilt if m not in touched])]:
        print(f"\n{group}: {len(ms)} modules")
        for e in EXTS:
            c = Counter(sha(base[m], e) == sha(head[m], e) for m in ms)
            print(f"  {e:15} same {c[True]:5}  differs {c[False]:5}")
        for m in sorted(m for m in ms if sha(base[m], ".olean") != sha(head[m], ".olean")):
            print(f"  public .olean differs: {m}, {base[m]['.olean']['size']} -> {head[m]['.olean']['size']} bytes")

    changed = [m for m in rebuilt if m in touched and sha(base[m], ".olean") != sha(head[m], ".olean")]
    print("\ndownstream of each touched module whose public .olean differs:")
    for m in sorted(changed):
        dm = down([m])
        print(f"  {m}: {len(dm)}, of which {sum(sha(base[x], '.olean') != sha(head[x], '.olean') for x in dm)} differ")
    dm = down(changed)
    print(f"  all: {len(dm)}, of which {sum(sha(base[x], '.olean') != sha(head[x], '.olean') for x in dm)} differ")
    print(f"\npublic .olean, all modules: {sum(r['.olean']['size'] for r in head.values()) / 1e9:.2f} GB")


if __name__ == "__main__":
    cmd, *rest = sys.argv[1:]
    {"snapshot": snapshot, "compare": compare}[cmd](*rest)
