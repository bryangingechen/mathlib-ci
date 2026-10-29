#!/bin/bash
# Build `semhash` for one Lean toolchain:
#
#   build.sh TOOLCHAIN DEST      e.g.  build.sh v4.36.0-rc1 /tmp/semhash-v4.36.0-rc1
#
# The executable must be built with the same toolchain as the mathlib checkout it reads, so
# there is one build per toolchain. Each goes in its own DEST, leaving this directory clean.
# Prints the path of the executable on stdout; build output goes to stderr.
set -euo pipefail
export PATH="$HOME/.elan/bin:$PATH"
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
TC=${1#leanprover/lean4:}; DEST=$2
mkdir -p "$DEST"
cp "$HERE/lakefile.toml" "$HERE/Main.lean" "$DEST/"
echo "leanprover/lean4:$TC" >"$DEST/lean-toolchain"
( cd "$DEST" && lake update && lake build ) >&2
echo "$DEST/.lake/build/bin/semhash"
