#!/bin/bash
# What mathlib's `scripts/add_deprecations.sh` does with four kinds of rename in #45735.
#
#   addDeprecations.sh MATHLIB4 [REV]
#
# Takes the script from MATHLIB4 at REV (default 9c8f67d65b5d, #45735's merge base) and runs
# it in a throwaway repository on four toy files, each renamed `_enorm` → `_eNorm` the way
# the PR's first commits did. Prints the script's own summary and then the files it wrote.
#
# * `EndOfLine.lean`: the script lists the alias for a declaration whose name ends its line,
#   but never inserts it. It looks for `theorem NEWNAME ` with a trailing space.
# * `Consecutive.lean`: three renamed declarations on consecutive lines are one hunk of
#   `git diff -U0`. Each `-` line overwrites the old name, and the first `+` line uses it up,
#   so one alias is made, from the last old name to the first new name.
# * `OldAlias.lean`: a deprecated alias that the find-and-replace renamed. On one line, the
#   hyphens in its date fail the script's `^-[^+-]*` prefix and it is not seen at all; written
#   over two lines, it is seen, and the script deprecates the old name in favour of the new
#   one, which is itself deprecated.
# * `Visibility.lean`: the alias of a `protected` declaration is a plain `alias`, as
#   `IntegrableAtFilter.enorm`'s was. The two runs below it mix visibilities, and at REV fall
#   to the bug in `Consecutive.lean` (`plain_enorm := attr_eNorm`). With the fix, branch
#   `fix-add-deprecations`, a protected declaration gets a `protected alias`, and a `private`
#   one, which needs no deprecation, gets none: the PR's author deleted 8 such aliases by hand.
set -euo pipefail
[ $# -ge 1 ] || { awk 'NR > 1 && /^#/ { sub(/^# ?/, ""); print; next } NR > 1 { exit }' "$0"; exit 2; }
M=$1; REV=${2:-9c8f67d65b5d}
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
git -C "$M" show "$REV:scripts/add_deprecations.sh" >"$T/add_deprecations.sh"
mkdir "$T/repo"; cd "$T/repo"; git init -q
g () { git -c user.name=toy -c user.email=toy@example.com "$@"; }

cat >EndOfLine.lean <<'EOF'
theorem args_follow_enorm (x : Nat) : x = x := rfl

theorem name_alone_enorm
    (x : Nat) : x = x := rfl
EOF
cat >Consecutive.lean <<'EOF'
lemma first_enorm : True := trivial
lemma second_enorm : True := trivial
lemma third_enorm : True := trivial
EOF
cat >OldAlias.lean <<'EOF'
theorem target : True := trivial

@[deprecated (since := "2026-05-25")] alias one_line_enorm := target

@[deprecated (since := "2026-05-25")]
alias two_lines_enorm := target
EOF
cat >Visibility.lean <<'EOF'
namespace C

protected theorem alone_enorm : True := trivial

@[simp] protected lemma attr_enorm : True := trivial
lemma plain_enorm : True := trivial

private theorem hidden_enorm : True := trivial
lemma public_enorm : True := trivial

end C
EOF
g add . && g commit -qm base && base=$(git rev-parse HEAD)
sed -i.orig 's/_enorm/_eNorm/g' ./*.lean && rm ./*.orig && g commit -qam rename

bash "$T/add_deprecations.sh" "$base" 2>&1
for f in EndOfLine Consecutive OldAlias Visibility; do echo "===== $f.lean"; cat "$f.lean"; done
