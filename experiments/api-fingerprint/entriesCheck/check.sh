#!/bin/bash
# Check that `apiFingerprint.lean --entries` (`loadExts := false`) dumps exactly what the full
# import does. `EntriesCheckA` and `EntriesCheckB` are built to hit the cases where the two
# could disagree; extra ROOTs (Mathlib modules) widen the comparison.
#
#   check.sh WORKTREE [ROOT ...]
#
# WORKTREE is a mathlib4 checkout with oleans for `Mathlib.Algebra.Group.Defs` and any ROOTs.
# Prints the attribute rows of the two test modules, and exits non-zero on any difference.
set -euo pipefail
export PATH="$HOME/.elan/bin:$PATH"
WT=$1; shift
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
FP=$HERE/../apiFingerprint.lean
OUT=$(mktemp -d "${TMPDIR:-/tmp}/entries-check.XXXXXX")
cp "$HERE"/EntriesCheck{A,B}.lean "$OUT"/
cd "$WT"
# The test modules live outside the worktree, so prepend their directory to its search path.
LP=$OUT:$(lake env printenv LEAN_PATH)
for m in EntriesCheckA EntriesCheckB; do
  LEAN_PATH=$LP lean -R "$OUT" -o "$OUT/$m.olean" "$OUT/$m.lean"
done
for mode in probe entries; do
  flag=(); [ "$mode" = entries ] && flag=(--entries)
  LEAN_PATH=$LP lean --run "$FP" --out "$OUT/$mode.jsonl" --exact ${flag[@]+"${flag[@]}"} \
    EntriesCheckA EntriesCheckB "$@" 2>"$OUT/$mode.log"
done
grep '^entries:' "$OUT/entries.log"
python3 -I - "$OUT/entries.jsonl" <<'EOF'
import json, sys
for line in open(sys.argv[1]):
    r = json.loads(line)
    if r.get("m", "").startswith("EntriesCheck") and (r["a"] or r.get("rs") or r["x"] or r.get("mt")):
        print(f'  {r["n"]}: {r["a"]}{" rs" if r.get("rs") else ""}{" mt" if r.get("mt") else ""}'
              f'{" x=" + r["x"] if r["x"] else ""}')
EOF
if cmp -s "$OUT/probe.jsonl" "$OUT/entries.jsonl"; then
  echo "identical: $(wc -l <"$OUT/entries.jsonl" | tr -d ' ') rows ($OUT)"
else
  diff "$OUT/probe.jsonl" "$OUT/entries.jsonl" | head -20
  echo "DIFFERENT ($OUT)"; exit 1
fi
