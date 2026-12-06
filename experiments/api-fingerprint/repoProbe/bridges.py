"""Probe 4 (PLAN.md, step 8): what lets the tool at `319518b` build and run at v4.28.0 and v4.29.0,
applied to a copy of its package (`toolchains.sh --patch`). FINDINGS.md, *What a repository of its
own rests on*, has what each is for.

    bridges.py PACKAGE_DIR

1. `Char.isHexDigit`, in Lean from v4.30.0, written out.
2. Literals typed: at v4.29.0 and before, a `match` that gives a `UInt8` and `return n` in a
   `try … catch` of a `main` that returns `UInt32` are typed `Nat`.
3. `ImportArtifacts`, one array before v4.33.0, `#[olean, ir, olean.server, olean.private]`,
   where from v4.33.0 it is two, `#[#[olean, olean.server?, olean.private?], #[ir.sig, ir?]]`.
   The `.ir` file goes in the second slot: there is no `.ir.sig` before v4.33.0.

Only 3 would need a bridge in `ApiDiff/Compat.lean`; 1 and 2 build at every toolchain as written
here.
"""
import re
import sys
from pathlib import Path


def edit(path: Path, old: str, new: str) -> None:
    s = path.read_text()
    if s.count(old) != 1:
        sys.exit(f"{path}: expected one {old[:50]!r}")
    path.write_text(s.replace(old, new))


d = Path(sys.argv[1])
edit(d / "ApiDiff/Index.lean", "s.all Char.isHexDigit",
     "s.all (fun c => c.isDigit || ('a' ≤ c && c ≤ 'f') || ('A' ≤ c && c ≤ 'F'))")
edit(d / "ApiDiffRender/Json.lean",
     """          | 110 => pure 10 | 116 => pure 9 | 114 => pure 13 | 98 => pure 8 | 102 => pure 12
          | 34 => pure 34 | 92 => pure 92 | 47 => pure 47""",
     """          | 110 => pure (10 : UInt8) | 116 => pure (9 : UInt8) | 114 => pure (13 : UInt8)
          | 98 => pure (8 : UInt8) | 102 => pure (12 : UInt8)
          | 34 => pure (34 : UInt8) | 92 => pure (92 : UInt8) | 47 => pure (47 : UInt8)""")
for name in ["RenderMain.lean", "Main.lean"]:
    f = d / name
    f.write_text(re.sub(r"return (\d+)\n", r"return (\1 : UInt32)\n", f.read_text()))
edit(d / "ApiDiff/Base.lean", "arts := arts.insert m (.ofArrays #[oleans, ir])",
     'arts := arts.insert m (.ofArray (oleans.extract 0 1 ++ '
     'ir.filter (·.toString.endsWith ".ir") ++ oleans.extract 1 3))')
