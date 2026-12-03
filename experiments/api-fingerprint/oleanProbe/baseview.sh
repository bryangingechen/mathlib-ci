#!/usr/bin/env bash
# PROBE: the merge base's environment from the head's build (FINDINGS.md, Phase 3, P5).
#
#   baseview.sh BASE.json HEAD.json DEST
#
# BASE.json and HEAD.json are `oleanHashes.py snapshot`s of the two sides (`sides.sh`); the
# base's archive names stand in for master's list. Every module present at the base whose
# `.olean`, `.olean.server` or `.olean.private` differs from the head's, or which the head
# lacks, has its base archive fetched by name and unpacked under DEST (`unpack.sh`). Writes
# DEST/arts.json for the dumper's `--arts`: importing with it reads those modules from DEST and
# every other one from the head's build, whose olean files are the base's to the byte. Run it
# from the head's mathlib checkout, with MATHLIB_CACHE_DIR set, as for `unpack.sh`.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
[ $# -eq 3 ] || { sed -n '2,12p' "$0" | sed 's/^# \{0,1\}//'; exit 2; }
B=$1 H=$2 DEST=$3
rm -rf "$DEST"
mkdir -p "$DEST"
python3 "$HERE/baseview.py" list "$B" "$H" "$DEST/ltars.txt"
"$HERE/unpack.sh" "$DEST/ltars.txt" "$DEST"
python3 "$HERE/baseview.py" arts "$DEST/ltars.txt" "$DEST" "$DEST/arts.json"
