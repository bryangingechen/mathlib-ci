#!/usr/bin/env python3
"""NEGATIVE RESULT: line-level syntactic classification of `use to_dual` commits.

Kept so that nobody re-derives it. Over the 60 commits in `data/candidate-commits.txt` this
scores 6/60 "pure" -- almost all false negatives, because adding an attribute above a
one-line declaration re-wraps the declaration, so its unchanged text shows up as an added
line. A syntactic pre-filter has to work on the syntax tree or not at all.

Usage:
  classifyDiffs.py data/candidate-commits.txt [MATHLIB4_DIR]

Crude syntactic classifier for 'use to_dual / to_additive' commits.

For each commit, look at the added lines of the diff and bucket them:
  attr      - a line that is (or extends) a translation attribute / attribute command
  dict      - a line inside Mathlib/Tactic/Translate/* (name-guessing dictionaries)
  blank     - whitespace only
  other     - everything else  <-- these are what make a PR "impure"

Also count removed lines and removed declaration headers.
"""
import re
import subprocess
import sys

REPO = sys.argv[2] if len(sys.argv) > 2 else "../mathlib4"

ATTR_RE = re.compile(
    r"^\s*(@\[[^\]]*\]|attribute\s*\[)"  # @[...] or attribute [...
)
TRANSLATION_RE = re.compile(r"to_dual|to_additive")
DECL_RE = re.compile(
    r"^\s*(?:@\[[^\]]*\]\s*)*"
    r"(?:private\s+|protected\s+|public\s+|noncomputable\s+|nonrec\s+|unsafe\s+|partial\s+|scoped\s+|local\s+)*"
    r"(theorem|lemma|def|abbrev|instance|structure|class|inductive|alias|example)\b"
)
STRUCTURAL_RE = re.compile(r"^\s*(section|end|variable|namespace|open|/--|-/|--|\*/)")


def classify_commit(sha):
    out = subprocess.run(
        ["git", "-C", REPO, "diff", "--unified=0", f"{sha}^", sha, "--", "Mathlib/"],
        capture_output=True, text=True, check=True).stdout
    cur = None
    buckets = {"attr": 0, "dict": 0, "blank": 0, "structural": 0, "other": 0}
    other_samples = []
    removed = 0
    removed_decls = 0
    files = set()
    for line in out.splitlines():
        if line.startswith("+++ b/"):
            cur = line[6:]
            files.add(cur)
            continue
        if line.startswith("---") or line.startswith("@@") or line.startswith("diff "):
            continue
        if line.startswith("-") and not line.startswith("---"):
            body = line[1:]
            removed += 1
            if DECL_RE.match(body):
                removed_decls += 1
            continue
        if not line.startswith("+"):
            continue
        body = line[1:]
        if not body.strip():
            buckets["blank"] += 1
        elif cur and cur.startswith("Mathlib/Tactic/Translate"):
            buckets["dict"] += 1
        elif cur and cur.startswith("Mathlib/Tactic/ToDual"):
            buckets["dict"] += 1
        elif ATTR_RE.match(body) and TRANSLATION_RE.search(body):
            buckets["attr"] += 1
        elif ATTR_RE.match(body):
            buckets["attr"] += 1
        elif STRUCTURAL_RE.match(body):
            buckets["structural"] += 1
        else:
            buckets["other"] += 1
            if len(other_samples) < 6:
                other_samples.append((cur, body.rstrip()))
    return buckets, removed, removed_decls, files, other_samples


def main():
    shas = []
    for line in open(sys.argv[1]):
        line = line.strip()
        if line:
            sha, _, subj = line.partition(" ")
            shas.append((sha, subj))
    print(f"{'sha':12} {'files':>5} {'+attr':>5} {'+dict':>5} {'+strc':>5} {'+othr':>5} "
          f"{'-tot':>5} {'-decl':>5}  subject")
    rows = []
    for sha, subj in shas:
        try:
            b, removed, rdecls, files, samples = classify_commit(sha)
        except subprocess.CalledProcessError:
            continue
        rows.append((sha, subj, b, removed, rdecls, files, samples))
        print(f"{sha[:12]:12} {len(files):5} {b['attr']:5} {b['dict']:5} "
              f"{b['structural']:5} {b['other']:5} {removed:5} {rdecls:5}  {subj[:60]}")
    pure = [r for r in rows if r[2]["other"] == 0]
    print(f"\n{len(pure)}/{len(rows)} commits have zero 'other' added lines (syntactically pure)")
    for sha, subj, b, removed, rdecls, files, samples in pure:
        print(f"  PURE  {sha[:12]}  {subj[:70]}")
    print("\n--- sample 'other' lines from impure commits ---")
    for sha, subj, b, removed, rdecls, files, samples in rows:
        if b["other"] and b["other"] <= 6:
            print(f"\n{sha[:12]} {subj[:60]}  (other={b['other']})")
            for f, s in samples:
                print(f"    {f}: {s[:100]}")


if __name__ == "__main__":
    main()
