"""Regression tests against the case studies in `data/case-studies/`: PRs run as CI would see
them, at their last green commit or at an earlier one kept for what it found, by `caseStudy.sh`,
and recorded by `recordCaseStudy.py`.

Each test pins something the case study's write-up (`README.md`) says the comparison found,
so that a classifier change which loses it shows up here first.
"""

from __future__ import annotations

import collections
import json
import re

import pytest
from conftest import DATA_DIR

from compareApi import (Delta, attach_sem, compare, dsimp_by_owner, headline, load, made_for,
                        parse_date, split_group, statement_parts, translation_partners)
from pruneDumps import paths
from renderDelta import line_diff, render_markdown, statement_lines
from stepSplit import run as step_run

CASES = DATA_DIR / "case-studies"


def delta(label: str) -> Delta:
    lines = (CASES / "index.tsv").read_text().splitlines()
    cols = lines[0].split("\t")
    row = next(r for r in (dict(zip(cols, ln.split("\t"))) for ln in lines[1:]) if r["label"] == label)
    files = paths(CASES / label / label)
    base, bmods = load(files["base"])
    head, hmods = load(files["head"])
    if "base.sem" in files:
        attach_sem(base, files["base.sem"])
        attach_sem(head, files["head.sem"])
    return compare(base, head, bmods, hmods, parse_date(row["date"]))


def univ_rows(label: str, side: str) -> dict[str, dict]:
    """The #40964 universe probe's rows (`40964/univProbe.lean`), by name."""
    path = CASES / label / f"{label}.{side}.univ.jsonl"
    return {r["n"]: r for r in map(json.loads, path.read_text().splitlines())}


def declared_order(row: dict) -> list[int]:
    """Each universe in declared order, as its position by first appearance in the printed
    type: what `foo.{a, b}` binds, up to the universes' names."""
    seen = list(dict.fromkeys(w for w in re.findall(r"[\w'₀-₉]+", row["su"]) if w in row["lp"]))
    return [seen.index(p) for p in row["lp"]]


class Test40964:
    """`chore: explicitly specify free universes in TopCat and friends`, at `1144844f8ec4`.
    CI's Lean diff says "No declaration differences". The PR declares the universes of 45
    declarations in another order, which changes what `foo.{a, b}` binds and is the PR's one
    change to the API. Recorded with a hash that ignored the declared order of a declaration's
    own universes but not of those it mentions, the comparison listed 128 changes, none of
    them real, and not the 45. With universe arguments in canonical order and levels
    normalised, it lists the 45, and every type and body is the same, so nothing is
    de-generalised. Docstrings are hashed trimmed, so a `-/` moved up a line is no change
    (`40964/README.md`)."""

    @pytest.fixture(scope="class")
    def d(self) -> Delta:
        return delta("40964")

    @pytest.fixture(scope="class")
    def u(self) -> tuple[dict, dict]:
        return univ_rows("40964", "base"), univ_rows("40964", "head")

    def test_shape_and_counts(self, d: Delta) -> None:
        assert d.shape() == "universe reorders"
        assert {c: len(its) for c, its in d.items.items() if its} == {"univ-reordered": 45}
        assert not any(d.tiers.values())
        assert headline(d) == "45 declarations with their universes reordered."
        assert d.warnings() == []

    def test_nothing_de_generalised(self, d: Delta, u: tuple[dict, dict]) -> None:
        """Every type and body is the same, and each declaration has as many universes, by the
        dumper's hashes and by `univProbe.lean`'s, which the dumper computed until it erased
        proofs."""
        ub, uh = u
        both = [n for n in d.base if n in d.head]
        assert all(d.base[n]["t"] == d.head[n]["t"] and d.base[n]["v"] == d.head[n]["v"]
                   for n in both)
        assert all(ub[n]["ct"] == uh[n]["ct"] and ub[n]["cv"] == uh[n]["cv"] for n in ub if n in uh)
        assert all(len(ub[n]["lp"]) == len(uh[n]["lp"]) for n in ub)
        # The dumper's own say: the same erased-levels hash and as many universes, so nothing
        # is a change of universes alone (T4u).
        assert all(d.base[n]["te"] == d.head[n]["te"] and d.base[n].get("nu") == d.head[n].get("nu")
                   for n in both)
        assert all(d.base[n].get("nu", 0) == len(ub[n]["lp"]) for n in both if n in ub)
        # `semhash` is still no help: its statement hash moved for 89 of them.
        assert sum(st(d.base[n]) != st(d.head[n]) for n in both) == 89

    def test_former_statement_diffs_are_a_universe_renamed(self, d: Delta) -> None:
        """Four statements were T4, printing the same but for `S`'s universe, `u_1` at the
        base and `u'` at the head, since `variable {S : Type*}` became `{S : Type u'}`."""
        for n in ("TopModuleCat.hom_smul", "TopModuleCat.instLinear",
                  "TopModuleCat.instModuleHom", "TopModuleCat.instSMulHom"):
            b, h = d.base[n]["s"], d.head[n]["s"]
            assert b != h and b.replace("Type u_1", "Type u'") == h, n
            assert d.base[n]["t"] == d.head[n]["t"], n

    def test_universes_reordered(self, d: Delta, u: tuple[dict, dict]) -> None:
        """45 declarations declare their universes in another order, the module's now first,
        as in `TopModuleCat.{v, u}`. The report lists exactly those the probe finds."""
        ub, uh = u
        moved = {n for n in ub if declared_order(ub[n]) != declared_order(uh[n])}
        its = {it.name: it for it in d.items["univ-reordered"]}
        assert set(its) == moved and len(moved) == 45
        assert (ub["TopModuleCat.Hom.hom"]["lp"], uh["TopModuleCat.Hom.hom"]["lp"]) == \
               (["u", "u_1"], ["v", "u"])
        assert its["TopModuleCat.Hom.hom"].note == "universes `.{u, v}` → `.{v, u}`"
        assert its["TopRep.toActionTopModFunc"].note == "universes `.{u, v, w}` → `.{w, u, v}`"
        assert all(uh[n]["lp"][0] in ("v", "w") for n in moved)
        assert all(declared_order(ub[n])[0] == 0 for n in moved)  # the ring's, at the base
        assert all(d.head[n].get("uo", {}).get("d", uh[n]["lp"]) == uh[n]["lp"]
                   for n in uh if n in d.head)

    def test_instModuleHom_still_free(self, d: Delta, u: tuple[dict, dict]) -> None:
        """The one `TopModuleCat` declaration the PR missed: its module universe is still an
        auto-bound `u_1`, and its universes are still ring first, so it is not reordered."""
        h = u[1]["TopModuleCat.instModuleHom"]
        assert h["lp"] == ["u'", "u_1"] and "TopModuleCat.{u_1, u'} S" in h["su"]
        assert u[1]["TopModuleCat.instSMulHom"]["lp"] == ["v", "u'"]
        assert "TopModuleCat.instModuleHom" not in names_in(d, "univ-reordered")
        assert "TopModuleCat.instSMulHom" in names_in(d, "univ-reordered")

    def test_docstring_whitespace_is_no_change(self, d: Delta) -> None:
        """`/-- … space.\n-/` became `/-- … space. -/`, which read as "reworded" while the hash
        covered the raw text. v4.35 keeps the whitespace, as v4.36 does in a Verso docstring;
        the dumper now trims it. The row is then the same on both sides, so pruning drops it."""
        assert "AlgebraicGeometry.Spec.topObj" not in d.base
        assert "AlgebraicGeometry.Spec.topObj" in univ_rows("40964", "base")
        assert not d.items.get("doc")

    def test_step_2(self) -> None:
        """Without `s`, the same: no statement tier is needed, and `uo` is a step-2 field.
        With the old hash, all 89 types that moved read as statement changes here."""
        files = paths(CASES / "40964" / "40964")
        base, bmods = load(files["base"])
        head, hmods = load(files["head"])
        for r in (*base.values(), *head.values()):
            r.pop("s", None)
        d = compare(base, head, bmods, hmods, parse_date("2026-10-09"))
        assert {c: len(its) for c, its in d.items.items() if its} == {"univ-reordered": 45}
        assert d.warnings() == []


class Test40964Degen:
    """No recording has a de-generalisation, so commit `154a08c5`, made for the purpose on
    #40964's head, makes three: `Iso.toContinuousLinearEquiv` puts both modules in the ring's
    universe (`TopModuleCat.{u} R`), and `hom_smul` and `coe_of` hold only in successor
    universes (`.{v + 1}`, `Type (v + 1)`). The first two print as before. They were T2,
    worded as instance paths and not counted; with `te`, the type hash with universe levels
    erased, all three are statements changed only in their universes
    (`40964-degen/README.md`)."""

    ISO, SMUL, COE = ("CategoryTheory.Iso.toContinuousLinearEquiv", "TopModuleCat.hom_smul",
                      "TopModuleCat.coe_of")

    @pytest.fixture(scope="class")
    def d(self) -> Delta:
        return delta("40964-degen")

    def test_shape_and_counts(self, d: Delta) -> None:
        assert d.shape() == "statement changes"
        assert {c: len(its) for c, its in d.items.items() if its} == {"univ-changed": 3, "value": 1}
        assert headline(d) == ("3 statements changed only in their universes; "
                               "1 definition body changed.")
        assert d.warnings() == []
        its = {it.name: it for it in d.items["univ-changed"]}
        assert {n: (it.tier, it.note, bool(it.detail)) for n, it in its.items()} == {
            self.ISO: ("T4u", "2 universe parameters → 1", False),
            self.SMUL: ("T4u", "2 universe parameters, as before", False),
            self.COE: ("T4u", "2 universe parameters, as before", True)}
        assert [it.name for it in d.items["value"]] == [self.ISO]

    def test_two_print_the_same(self, d: Delta) -> None:
        for n in (self.ISO, self.SMUL):
            b, h = d.base[n], d.head[n]
            assert b["s"] == h["s"] and b["te"] == h["te"] and b["t"] != h["t"], n
        assert "{X Y : TopModuleCat R}" in d.head[self.ISO]["s"]
        b, h = d.base[self.COE]["s"], d.head[self.COE]["s"]
        assert b != h and b.replace("(M : Type v)", "(M : Type (v + 1))") == h

    def test_the_base_is_40964s_head(self, d: Delta) -> None:
        """The same commit, dumped in another run: the rows they share are identical, and so
        is the module's. (#40964's rows carry `semhash`'s, which this recording has none of.)"""
        other = delta("40964")
        shared = [n for n in d.base if n in other.head]
        assert shared and all(d.base[n] == {k: v for k, v in other.head[n].items() if k != "sem"}
                              for n in shared)
        m = "Mathlib.Algebra.Category.ModuleCat.Topology.Basic"
        assert d.bmods[m] == other.hmods[m]

    def test_before_te_two_were_instance_paths(self, d: Delta) -> None:
        files = paths(CASES / "40964-degen" / "40964-degen")
        base, bmods = load(files["base"])
        head, hmods = load(files["head"])
        for r in (*base.values(), *head.values()):
            r.pop("te", None)
        old = compare(base, head, bmods, hmods, parse_date("2026-11-10"))
        assert names_in(old, "noise-stmt") == {self.ISO, self.SMUL}
        assert names_in(old, "statement") == {self.COE}

    def test_step_2(self) -> None:
        """Without `s`, the same: T4u reads only `te`. Without `te` as well, all three would be
        statement changes with nothing to say what changed."""
        files = paths(CASES / "40964-degen" / "40964-degen")
        base, bmods = load(files["base"])
        head, hmods = load(files["head"])
        for r in (*base.values(), *head.values()):
            r.pop("s", None)
        d = compare(base, head, bmods, hmods, parse_date("2026-11-10"))
        assert {c: len(its) for c, its in d.items.items() if its} == {"univ-changed": 3, "value": 1}
        for r in (*base.values(), *head.values()):
            r.pop("te", None)
        d = compare(base, head, bmods, hmods, parse_date("2026-11-10"))
        assert {c: len(its) for c, its in d.items.items() if its} == {"statement": 3, "value": 1}


SC = "CategoryTheory.ShortComplex."


def side_rows(label: str, side: str, kind: str) -> dict[str, dict]:
    """A case study's probe output, `LABEL.SIDE.KIND.jsonl`, by name."""
    path = CASES / label / f"{label}.{side}.{kind}.jsonl"
    return {r["n"]: r for r in map(json.loads, path.read_text().splitlines())}


class Test44011:
    """`chore(Algebra/Homology/ShortComplex): remove set_option`, at `0552d38155a4`. It
    removes 205 `set_option backward.…` lines by making 78 definitions `implicit_reducible`,
    and takes back two of #45589's. No statement changes. Every attribute change is real. Three
    definition bodies and a statement differed only in renumbered proofs, which the hasher now
    erases. What the report cannot say is the effect, which `defeqProbe.lean` records: 251
    `simps` lemmas that `dsimp` now uses, and none it stopped using (`44011/README.md`)."""

    @pytest.fixture(scope="class")
    def d(self) -> Delta:
        return delta("44011")

    def test_shape_and_counts(self, d: Delta) -> None:
        assert d.shape() == "mixed: additions + attribute changes"
        assert {c: len(its) for c, its in d.items.items() if its} == {
            "added": 7, "aux": 1, "attrs": 84, "proof": 70}
        assert d.warnings() == []
        assert names_diff(d) == (7, 0)

    def test_attribute_changes(self, d: Delta) -> None:
        """78 definitions made `implicit_reducible`; `leftHomology` and `cycles` back to
        semireducible; `P` and `P'` made `abbrev`; `L₁_f_φ₁` loses `simp`, its left side no
        longer simp-normal now that `L₀'` has `@[simps]`. The 38 local attributes do not show."""
        notes = collections.Counter(it.note for it in d.items["attrs"])
        assert notes == {"reducibility semireducible → implicit_reducible": 78,
                         "reducibility implicit_reducible → semireducible": 2,
                         "reducibility semireducible → reducible": 2, "−simp": 2}
        by_note = collections.defaultdict(set)
        for it in d.items["attrs"]:
            by_note[it.note].add(it.name.removeprefix(SC))
        assert by_note["reducibility implicit_reducible → semireducible"] == {
            "leftHomology", "cycles"}
        assert by_note["reducibility semireducible → reducible"] == {"SnakeInput.P",
                                                                      "SnakeInput.P'"}
        assert by_note["−simp"] == {"SnakeInput.L₁_f_φ₁", "SnakeInput.L₁_f_φ₁_assoc"}
        assert "simp" in d.head[SC + "SnakeInput.L₀'_f"]["a"]
        assert not {n for n in names_in(d, "attrs")
                    if n.removeprefix(SC) in ("rightHomology", "opcycles", "homology")}

    def test_the_comment_lists_the_attributes_by_note(self, d: Delta) -> None:
        """Listed by module, the 6 changes that are not "→ `implicit_reducible`" all fell past
        the class's cap of 40. By note, they lead it, and the 78 are counted by module."""
        s = render_markdown(d, headline(d), "0552d38155a4").split("attributes changed (84)")[1]
        s = s.split("</details>")[0]
        few = s.index("* reducibility implicit_reducible → semireducible (2)\n  * `" + SC + "cycles`")
        assert few < s.index("* reducibility semireducible → reducible (2)") < s.index("* −simp (2)")
        assert s.index("* −simp (2)") < s.index(
            "* reducibility semireducible → implicit_reducible (78 in 12 modules; +251 lemmas "
            "now used by `dsimp`)\n  * `Mathlib.Algebra.Homology.ShortComplex.RightHomology`: 14\n")
        assert "more" not in s

    def test_new_names_are_cis(self, d: Delta) -> None:
        """The same 7 as CI's Lean diff: `L₀'`'s new `@[simps]`, and two new `@[reassoc]`."""
        assert {n.removeprefix(SC) for n in names_in(d, "added")} == {
            *(f"SnakeInput.L₀'_{p}" for p in ("X₁", "X₂", "X₃", "f", "g")),
            "leftHomologyMap_op_assoc", "rightHomologyMap_op_assoc"}

    def test_no_noise(self, d: Delta) -> None:
        """`bodyProbe.lean` found 7 bodies whose raw hashes differ and that agree once proofs
        are erased; the dumper now erases them, and so do the hashes `v` and `t` here: no body
        changed, and `functorP_map`, which cites `functorP`'s proofs, was a T2. A reserved name
        realised in another module is listed with the auxiliary declarations, not as a move."""
        bodies = {s: dict(ln.split("\t", 1) for ln in
                          (CASES / "44011" / f"44011.{s}.bodies.tsv").read_text().splitlines())
                  for s in ("base", "head")}
        assert len(bodies["base"]) == 7 and bodies["base"].keys() == bodies["head"].keys()
        for n, b in bodies["base"].items():
            (be, br), (he, hr) = b.split("\t"), bodies["head"][n].split("\t")
            assert be == he and br != hr, n
            assert d.base[n]["v"] == d.head[n]["v"], n
        assert not d.items.get("value") and not d.items.get("noise-stmt")
        fp = SC + "SnakeInput.functorP_map"
        assert d.base[fp]["t"] == d.head[fp]["t"]
        [mv] = d.items["aux"]
        b, h = d.base[mv.name], d.head[mv.name]
        assert mv.name.endswith(".congr_simp") and b["rs"] and h["rs"] and b["t"] == h["t"]
        assert mv.note == ("realised in Mathlib.Algebra.Homology.ShortComplex.LeftHomology "
                           "(was Mathlib.Algebra.Homology.ShortComplex.Exact)")

    def test_dsimp_lemmas(self, d: Delta) -> None:
        """251 lemmas went from `@[backward_defeq]` to `@[defeq]`, all `@[simps]` lemmas of 69 of
        the 78 definitions made `implicit_reducible`. The 5 new ones are `@[defeq]`. None lost
        it, in the 18 modules or the 22 downstream ones probed."""
        b, h = side_rows("44011", "base", "defeq"), side_rows("44011", "head", "defeq")
        assert (len(b), len(h)) == (961, 966) and set(b) <= set(h)
        assert all(r["bd"] for r in (*b.values(), *h.values()))
        gained = {n for n in b if h[n]["df"] and not b[n]["df"]}
        assert len(gained) == 251
        assert not {n for n in b if b[n]["df"] and not h[n]["df"]}
        assert {n for n in set(h) - set(b)} == {
            SC + f"SnakeInput.L₀'_{p}" for p in ("X₁", "X₂", "X₃", "f", "g")}
        assert all(h[n]["df"] for n in set(h) - set(b))
        made = {it.name for it in d.items["attrs"]
                if it.note == "reducibility semireducible → implicit_reducible"}
        owners = {max((m for m in made if n.startswith(m + "_")), key=len) for n in gained}
        assert len(owners) == 69
        # 16 of the 22 downstream modules have a tagged theorem: 253 of them, the same on both
        # sides
        down = {n: r for n, r in b.items() if r["m"] not in d.bmods}
        assert len(down) == 253 and len({r["m"] for r in down.values()}) == 16
        assert all(h[n] == r for n, r in down.items())

    def test_the_report_says_which_lemmas_dsimp_now_uses(self, d: Delta) -> None:
        """Since the dumper records `defeq`: the probe's 251, each listed under the definition
        it is named after, 69 of them, and none lost."""
        b, h = side_rows("44011", "base", "defeq"), side_rows("44011", "head", "defeq")
        gained = {n for n in b if h[n]["df"] and not b[n]["df"]}
        under = {it.name: it.dsimp for it in d.items["attrs"] if it.dsimp}
        assert {n for ns in under.values() for n in ns} == gained
        assert len(under) == 69
        assert headline(d) == ("7 new declarations; 84 attribute changes (+251 lemmas now used "
                               "by `dsimp`); 70 proofs changed.")
        assert not any("dsimp" in it.note for it in d.items["attrs"])

    @pytest.mark.parametrize("step", [2, 3])
    def test_steps_2_and_3(self, step: int) -> None:
        """Nothing flagged at either step, and nothing but the additions and the attribute
        changes: the 7 bodies and the T2 that differed only in proofs no longer do, even
        without `semhash`."""
        s = at_step("44011", "2026-11-10", step)
        assert s.warnings() == []
        assert {c: len(its) for c, its in s.items.items() if its} == {
            "added": 7, "aux": 1, "attrs": 84}


def names_in(d: Delta, cls: str) -> set[str]:
    return {it.name for it in d.items.get(cls, [])}


class Test45083:
    """`perf: lower prio of expensive instance`, at `5a3acccee358`. CI's Lean diff says "No
    declaration differences": every name survives. The comparison finds two instances lowered
    to priority 90, and two lemmas whose binders came out in another order when a shadowing
    `variable` block was removed, each with an additive copy that changed the same way
    (`45083/README.md`)."""

    @pytest.fixture(scope="class")
    def d(self) -> Delta:
        return delta("45083")

    def test_shape_and_counts(self, d: Delta) -> None:
        assert d.shape() == "mixed: binder permutations + attribute changes"
        assert {c: len(its) for c, its in d.items.items() if its} == {"reordered": 2, "attrs": 2}
        assert headline(d) == ("2 statements with arguments reordered (+2 generated copies); "
                               "2 attribute changes (+2 generated copies).")
        assert d.warnings() == []

    def test_priorities_lowered_with_their_additive_copies(self, d: Delta) -> None:
        """`@[to_additive]` copies the instance priority, so four instances move, not two. The
        report says so in words, once per source, with the copy listed under it. Nothing else
        about them changed."""
        its = {it.name: it for it in d.items["attrs"]}
        assert {n: (it.note, it.copies) for n, it in its.items()} == {
            "Quantale.instMulLeftMono":
                ("instance priority 1000 → 90", ["AddQuantale.instAddLeftMono"]),
            "Quantale.instMulRightMono":
                ("instance priority 1000 → 90", ["AddQuantale.instAddRightMono"])}
        assert d.head["AddQuantale.instAddLeftMono"]["x"] == "Quantale.instMulLeftMono"
        for n in [*its, *(c for it in its.values() for c in it.copies)]:
            assert d.base[n]["a"] == ["instance:1000"] and d.head[n]["a"] == ["instance:90"], n
            assert {k: v for k, v in d.base[n].items() if k != "a"} == \
                   {k: v for k, v in d.head[n].items() if k != "a"}, n

    def test_arguments_reordered(self, d: Delta) -> None:
        """The four lemmas state the same thing with `{x : α}` moved before the instance
        arguments, and a universe renamed. They were T4, with a statement diff, until T3r: now
        each says what moved, and that positional uses are unaffected. The additive copies
        moved the same binders, so they are listed under their sources."""
        its = {it.name: it for it in d.items["reordered"]}
        assert {n: (it.note, it.copies) for n, it in its.items()} == {
            "Quantale.bot_mul": (NOTE, ["AddQuantale.bot_add"]),
            "Quantale.mul_bot": (NOTE, ["AddQuantale.add_bot"])}
        assert all(it.tier == "T3r" and not it.detail for it in its.values())
        assert len(d.tiers["T3r"]) == 4
        assert not d.items.get("statement") and not d.items.get("permuted")
        for n in [*its, *(c for it in its.values() for c in it.copies)]:
            # checked independently of the comparator's parser
            b, h = binders_and_body(d.base[n]["s"]), binders_and_body(d.head[n]["s"])
            assert b != h and sorted(b[0]) == sorted(h[0]) and b[1] == h[1], n
            assert "Type u_3" in d.base[n]["s"] and "Type u_1" in d.head[n]["s"], n


NOTE = "`{x : α}` now before `[Semigroup α]`; explicit arguments keep their order"


def binders_and_body(s: str) -> tuple[list[str], str]:
    """A pretty-printed `∀` type as its binder groups and its body, with universes renamed
    `u_1`, `u_2`, … by first appearance. Only for the simple types the tests above use."""
    us = list(dict.fromkeys(re.findall(r"\bu_\d+\b", s)))
    s = re.sub(r"\bu_\d+\b", lambda m: f"v_{us.index(m.group(0)) + 1}", s)
    binders, body = s.removeprefix("∀ ").split(", ", 1)
    return re.findall(r"[{(\[][^{}()\[\]]*[})\]]", binders), body


def flat(s: str) -> str:
    """A pretty-printed statement on one line."""
    return " ".join(s.split())


TS = "ComplexShape.TensorSigns."
SO = "CategoryTheory.Abelian.SpectralObject."
HC = "CochainComplex.HomComplex."
# CI's Lean diff of names for #45277 at `e0fb59d`, from its summary comment; the same at
# `4f2c299`, recorded first.
CI_45277_NEW = {
    "CategoryTheory.ShortComplex.homologyMap_comp_assoc",
    "CochainComplex.mappingCone.triangleMap.congr_simp",
    "ComplexShape.Embedding.IsRelIff.mk'",
    "HomologicalComplex.extend.leftHomologyData.kernelFork_pt",
    "HomologicalComplex.extend.leftHomologyData.kernelFork_π_app",
    "HomologicalComplex.extend.rightHomologyData.cokernelCofork_pt",
    "HomologicalComplex.extend.rightHomologyData.cokernelCofork_ι_app",
    "HomologicalComplex.homotopyCofiber.mapArrowIso.congr_simp",
    "HomologicalComplex.restriction.sc'Iso.congr_simp",
    "Homotopy.mkCoinductiveAux₂.congr_simp",
    "Homotopy.mkInductiveAux₂.congr_simp",
    "HomotopyCategory.shift_homologyFunctor"}
CI_45277_GONE = {
    "CategoryTheory.Abelian.SpectralObject.SpectralSequence.HomologyData.kf.congr_simp",
    "CategoryTheory.instQuiverArrow", "ComplexShape.Embedding.instIsRelIffMk'"}


class Test45277:
    """`chore(Algebra/Homology): remove about 500 set_option`, at `e0fb59d473c2`, a merge of
    master: #44011's sequel, over 109 modules. 188 definitions made `implicit_reducible`, and
    with them API changes the description does not mention: a class field restated, a
    hypothesis dropped, an instance removed and another named, `HomotopyCategory` made
    reducible, 12 definitions rewritten. Of the 24 statements changed, 3 are on a line the PR
    changed; the rest are generated. The one item, `instQuiverArrow`, needs no deprecation
    (`45277/README.md`). First recorded at `4f2c299860eb`, which differed in two proofs."""

    @pytest.fixture(scope="class")
    def d(self) -> Delta:
        return delta("45277")

    def test_the_merge_of_master(self, d: Delta) -> None:
        """`e0fb59d` merges master into `4f2c299` and changes none of the PR's files: master's
        #46059 had removed 20 of its `set_option` lines, in 8 of its 110 modules. Two of them
        were on `ShiftSequence.shiftIso_hom_app` and `_inv_app`, whose proofs `4f2c299`'s
        recording listed as changed; at the new merge base they are the same."""
        shift = {f"CochainComplex.ShiftSequence.shiftIso_{s}_app" for s in ("hom", "inv")}
        assert not shift & names_in(d, "proof")
        assert not shift & (set(d.base) | set(d.head))  # pruned: the same on both sides

    def test_shape_and_counts(self, d: Delta) -> None:
        assert d.shape() == ("mixed: removals + statement changes + additions + attribute "
                             "changes + docstring changes + instance renames")
        assert {c: len(its) for c, its in d.items.items() if its} == {
            "removed": 1, "statement": 19, "value": 19, "added": 6, "attrs": 196, "doc": 1,
            "inst-named": 1, "proof": 180, "noise-stmt": 54, "aux": 8}
        assert [(c, it.name, it.warn) for c, it in d.warnings()] == [(
            "removed", "CategoryTheory.instQuiverArrow",
            "instance removed without a deprecation; decide whether one is needed")]
        assert names_diff(d) == (13, 3)

    def test_new_names_are_cis(self, d: Delta) -> None:
        """CI's +12 −3, and `Arrow.isoMk.congr_simp`, which CI does not list: it exists at the
        base in a module the PR does not touch, which is not dumped here."""
        assert set(d.head) - set(d.base) == CI_45277_NEW | {"CategoryTheory.Arrow.isoMk.congr_simp"}
        assert set(d.base) - set(d.head) == CI_45277_GONE
        assert [(it.name, it.note) for it in d.items["inst-named"]] == [(
            "ComplexShape.Embedding.instIsRelIffMk'", "now ComplexShape.Embedding.IsRelIff.mk'")]
        assert {n for n in CI_45277_NEW if not n.endswith(".congr_simp")} == (
            names_in(d, "added") | {"ComplexShape.Embedding.IsRelIff.mk'"})

    def test_a_field_restated(self, d: Delta) -> None:
        """`ε'_succ` states `ε' (.ofAdd q)` for `ε' q`. Lean's `mk`, `rec`, `casesOn`, `recOn`
        and `mk.noConfusion` state the field, so they changed with it, and the bodies of
        `casesOn`, `recOn`, `noConfusion`, `noConfusionType` and `mk.noConfusion`: 11 items for
        one line, all but `ε'_succ` names that `made_for` knows Lean made, or the constructor.
        They are listed under the field (`fold_made_for_fields`), and its diff is shown, which
        theirs had crowded out of the comment's 10."""
        b, h = d.base[TS + "ε'_succ"]["s"], d.head[TS + "ε'_succ"]["s"]
        assert "ofAdd" not in b and "(Multiplicative.ofAdd q) = -" in flat(h)
        stmts = {TS + s for s in ("mk", "rec", "casesOn", "recOn", "mk.noConfusion")}
        bodies = {TS + s for s in ("casesOn", "recOn", "noConfusion", "noConfusionType",
                                   "mk.noConfusion")}
        assert {d.base[n]["t"] != d.head[n]["t"] for n in stmts} == {True}
        assert {d.base[n]["v"] != d.head[n]["v"] for n in bodies} == {True}
        assert {n for n in names_in(d, "statement") | names_in(d, "value")
                if n.startswith(TS)} == {TS + "ε'_succ"}
        [it] = [it for it in d.items["statement"] if it.name == TS + "ε'_succ"]
        assert it.structure == TS.rstrip(".") and it.made_by_lean == sorted(stmts | bodies)
        made = (stmts | bodies) - {TS + "mk"}
        assert {made_for(n, d.head) for n in made} == {TS.rstrip(".")}
        assert d.head[TS + "mk"]["k"] == "ctor"
        md = render_markdown(d, headline(d), "e0fb59d473c2")
        assert (f"* `{TS}ε'_succ` _(and the 7 declarations Lean made for "
                f"`{TS.rstrip('.')}` that changed with it)_\n\n    ```diff") in md

    def test_a_hypothesis_dropped(self, d: Delta) -> None:
        """`alternatingConst_iCycles_even_comp` and `_odd_comp` drop `c.Rel (c.prev j) j`, and
        so do their `_assoc` and `_apply` copies. Nothing called them at the base."""
        ac = {f"HomologicalComplex.alternatingConst_iCycles_{p}{s}"
              for p in ("even_comp", "odd_comp") for s in ("", "_assoc", "_apply")}
        assert ac <= names_in(d, "statement")
        for n in ac:
            assert "c.Rel (c.prev j) j →" in flat(d.base[n]["s"]), n
            assert "c.prev" not in d.head[n]["s"], n
            # The statement diff is that one line (`statement_lines`).
            diff = line_diff(statement_lines(d.base[n]["s"]), statement_lines(d.head[n]["s"]))
            assert [ln for ln in diff if ln[0] in "-+"] == ["-   c.Rel (c.prev j) j →"], n

    def test_reassoc_lemmas_reassociated(self, d: Delta) -> None:
        """Seven `@[reassoc]` lemmas whose source did not change were not reassociated at the
        base, `(a ≫ b) ≫ h`, and are at the head, `a ≫ b ≫ h`: what they unfold through is
        now `implicit_reducible`, or `HomotopyCategory` reducible."""
        names = {"HomotopicalAlgebra.Precylinder.symm_i_assoc",
                 "HomotopicalAlgebra.Cylinder.symm_i_assoc",
                 "HomotopicalAlgebra.PrepathObject.symm_p_assoc",
                 "HomotopicalAlgebra.PathObject.symm_p_assoc",
                 "HomotopyCategory.homologyFunctor_shiftMap_assoc",
                 "DerivedCategory.shiftMap_homologyFunctor_map_Qh_assoc",
                 "CochainComplex.mappingConeCompTriangle_mor₃_naturality_assoc"}
        assert names <= names_in(d, "statement")
        # The lemmas `@[reassoc]` was written on kept their statements. The dumps are pruned
        # to the rows that differ and those they refer to, so such a row may be absent.
        unchanged = {n.removesuffix("_assoc") for n in names}
        assert not unchanged & (names_in(d, "statement") | names_in(d, "noise-stmt"))
        assert all(d.base[n]["t"] == d.head[n]["t"] for n in unchanged if n in d.base)
        comp = "CategoryTheory.CategoryStruct.comp"
        braiding = "(CategoryTheory.Limits.coprod.braiding A A).hom"
        n = "HomotopicalAlgebra.Precylinder.symm_i_assoc"
        assert flat(d.base[n]["s"]).endswith(f"= {comp} ({comp} {braiding} P.i) h")
        assert flat(d.head[n]["s"]).endswith(f"= {comp} {braiding} ({comp} P.i h)")
        reducible = {it.name: it.note for it in d.items["attrs"]}
        for m in ("Precylinder.symm", "Cylinder.symm", "PrepathObject.symm", "PathObject.symm"):
            assert reducible["HomotopicalAlgebra." + m].endswith("→ implicit_reducible"), m
        assert reducible["CochainComplex.mappingConeCompTriangle"].endswith("→ implicit_reducible")
        assert reducible["HomotopyCategory"] == "reducibility semireducible → reducible"

    def test_simps_lemmas_restated(self, d: Delta) -> None:
        """`homologyData`'s `simps` lemmas now unfold `kf` and `cc`; `dHomologyData`'s no longer
        reduce the object of `𝟙`, since its `respectTransparency` option is gone.
        `spectralSequenceHomologyData`, which had the `#adaptation_note`, kept its statements."""
        left_k = SO + "SpectralSequence.homologyData_left_K"
        assert "HomologyData.kf" in d.base[left_k]["s"]
        assert "HomologyData.kf" not in d.head[left_k]["s"]
        assert flat(d.head[left_k]["s"]).endswith(".left.K = X.E (CategoryTheory.homOfLE ⋯) "
                                                  "(CategoryTheory.homOfLE ⋯) "
                                                  "(CategoryTheory.homOfLE ⋯) n₀ n₁ n₂ ⋯ ⋯")
        iso = SO + "dHomologyData_iso_hom"
        assert flat(d.base[iso]["s"]).endswith("CategoryTheory.CategoryStruct.id "
                                               "(X.E f₂₃ f₄ f₅₆ n₁ n₂ n₃ ⋯ ⋯)")
        assert "ofEpiMonoFactorisation.leftHomologyData" in d.head[iso]["s"]
        assert SO + "dHomologyData" not in names_in(d, "attrs")
        simps = {SO + "SpectralSequence.homologyData_" + s for s in ("left_K", "left_i", "right_p")}
        simps |= {SO + "dHomologyData_iso_" + s for s in ("hom", "inv")}
        assert simps <= names_in(d, "statement")
        ssh = [n for n in d.base if n.startswith(SO + "spectralSequenceHomologyData_")]
        assert len(ssh) >= 8 and all(d.base[n]["t"] == d.head[n]["t"] for n in ssh)

    def test_four_groups_of_statements(self, d: Delta) -> None:
        assert {it.tier for it in d.items["statement"]} == {"T4"}
        assert collections.Counter(d.base[n]["m"].rsplit(".", 1)[-1]
                                   for n in names_in(d, "statement")) == {
            "AlternatingConst": 6, "ComplexShapeSigns": 1, "HomologySequence": 1,
            "ShiftSequence": 1, "Triangulated": 1, "Homology": 2, "SpectralSequence": 3,
            "Cylinder": 2, "PathObject": 2}

    def test_bodies(self, d: Delta) -> None:
        """12 rewritten by the PR, with the same statements; 3 instances on `HomotopyCategory`
        elaborated differently from the same source; 4 whose binders' instance path changed,
        whose statements are T2s; and 5 Lean made for `TensorSigns`, under `ε'_succ`."""
        written = {"CategoryTheory.instCategoryArrow", "ComplexShape.ε",
                   "ComplexShape.instTensorSignsIntUp", "ComplexShape.instTensorSignsNatDown"}
        written |= {f"groupCohomology.{n}" for n in ("H1Iso", "H2Iso", "isoCocycles₁",
                                                     "isoCocycles₂")}
        written |= {f"groupHomology.{n}" for n in ("H1Iso", "H2Iso", "isoCycles₁", "isoCycles₂")}
        elaborated = {"instCategoryHomotopyCategory", "HomotopyCategory.instPreadditive",
                      "HomotopyCategory.instLinear"}
        path = {"CategoryTheory.Arrow.Hom.left", "CategoryTheory.Arrow.Hom.right",
                "CategoryTheory.Arrow.squareToSnd",
                "HomologicalComplex.homotopyCofiber.mapArrowHom"}
        assert names_in(d, "value") == written | elaborated | path
        assert all(d.base[n]["t"] == d.head[n]["t"] for n in written | elaborated)
        assert path <= names_in(d, "noise-stmt")

    def test_the_arrow_instance(self, d: Delta) -> None:
        """`instQuiverArrow` is gone into `instCategoryArrow`: 54 T2s, all instance paths, 44 in
        `Arrow.lean`. Flagged, as any removed instance is; nothing names it. At 2a, which cannot
        tell a removed instance from a renamed one, it is listed, and so is `instIsRelIffMk'`."""
        assert {it.note for it in d.items["noise-stmt"]} == {
            "pretty-prints identically (instance-path difference)"}
        assert collections.Counter(d.base[n]["m"].rsplit(".", 1)[-1]
                                   for n in names_in(d, "noise-stmt")) == {
            "Arrow": 44, "HomologicalComplex": 4, "HomotopyCofiber": 4, "HomotopyCategory": 2}
        cat = "CategoryTheory.instCategoryArrow"
        b, h = d.base[cat], d.head[cat]
        assert b["t"] == h["t"] and b["v"] != h["v"]
        a = step_run(CASES / "45277" / "45277", "2026-11-16", "2a")
        assert a.warnings() == []
        assert {(it.name, it.note) for it in a.items["removed"]} == {
            (n, "an instance, removed or renamed")
            for n in ("CategoryTheory.instQuiverArrow", "ComplexShape.Embedding.instIsRelIffMk'")}
        b2 = step_run(CASES / "45277" / "45277", "2026-11-16", "2b")
        assert [it.name for _, it in b2.warnings()] == ["CategoryTheory.instQuiverArrow"]

    def test_attribute_changes(self, d: Delta) -> None:
        """188 definitions made `implicit_reducible`; `kernelFork` and `cokernelCofork` also
        lose `@[simp]` for `@[simps!]`; `HomotopyCategory` made reducible; `ComplexShape.down`
        under `up`. 5 lemmas gain `@[defeq]` because `HomComplex.Cocycle`, the type, is now
        `implicit_reducible`. `CM5a`'s four are on private declarations, not dumped."""
        notes = collections.Counter(it.note for it in d.items["attrs"])
        assert notes == {"reducibility semireducible → implicit_reducible": 188,
                         "reducibility semireducible → implicit_reducible; −simp-unfold": 2,
                         "reducibility semireducible → reducible": 1,
                         "now used by `dsimp`": 5}
        by_note = collections.defaultdict(set)
        for it in d.items["attrs"]:
            by_note[it.note].add(it.name)
        assert by_note["reducibility semireducible → implicit_reducible; −simp-unfold"] == {
            "HomologicalComplex.extend.leftHomologyData.kernelFork",
            "HomologicalComplex.extend.rightHomologyData.cokernelCofork"}
        assert by_note["now used by `dsimp`"] == {
            HC + n for n in ("Cocycle.comp_coe", "Cocycle.precomp_coe", "Cocycle.postcomp_coe",
                             "leftHomologyData_i_hom_apply", "linearLeftHomologyData_i_hom_apply")}
        assert "reducibility:[implicit_reducible]" in d.head[HC + "Cocycle"]["a"]
        assert {it.name: it.copies for it in d.items["attrs"] if it.copies} == {
            "ComplexShape.up": ["ComplexShape.down"]}
        cm5a = [n for n in d.base if d.base[n]["m"].endswith("Factorizations.CM5a")]
        assert not {n for n in names_in(d, "attrs") if n in cm5a}
        assert not [n for n in cm5a if n.endswith((".functor", "midπ_π"))]

    def test_the_comment_lists_the_attributes_by_note(self, d: Delta) -> None:
        """`HomotopyCategory` made reducible was in "…and 154 more in 51 other modules", behind
        the 188 made `implicit_reducible`. By note, the 8 that are not lead the class, and the
        188 are counted by module, 32 of their 65 modules within the cap."""
        s = render_markdown(d, headline(d), "e0fb59d473c2").split("attributes changed (196)")[1]
        s = s.split("</details>")[0]
        order = ["* reducibility semireducible → reducible (1)\n  * `HomotopyCategory`\n",
                 "* reducibility semireducible → implicit_reducible; −simp-unfold (2)",
                 "* now used by `dsimp` (5)",
                 "* reducibility semireducible → implicit_reducible (188 in 65 modules; +1 "
                 "generated copy; +494 lemmas now used by `dsimp`)\n"
                 "  * `Mathlib.Algebra.Homology.SpectralObject.Page`: 13\n"]
        assert [s.index(o) for o in order] == sorted(s.index(o) for o in order)
        assert s.endswith("  * _…and 42 more in 33 other modules_\n\n")

    def test_dsimp_lemmas(self, d: Delta) -> None:
        """499 lemmas newly `@[defeq]`, none lost: 494 listed under 150 definitions, in 149
        items, and 5 on their own. `ComplexShape.down_Rel` is under `up`'s item: `fold_copies`
        folds `down` into `up` and carries `down`'s lemmas with it. Before that fix it dropped
        them, and this recording was how the bug was found."""
        both = [n for n in d.base if n in d.head]
        gained = {n for n in both if "defeq" in d.head[n]["a"] and "defeq" not in d.base[n]["a"]}
        assert len(gained) == 499
        assert not [n for n in both if "defeq" in d.base[n]["a"] and "defeq" not in d.head[n]["a"]]
        under = [n for it in d.items["attrs"] for n in it.dsimp]
        alone = {it.name for it in d.items["attrs"] if it.note == "now used by `dsimp`"}
        assert len(under) == len(set(under)) == 494 and len(alone) == 5
        assert set(under) | alone == gained
        assert len([it for it in d.items["attrs"] if it.dsimp]) == 149
        assert sum(len(dsimp_by_owner(it)) for it in d.items["attrs"]) == 150
        [up] = [it for it in d.items["attrs"] if it.name == "ComplexShape.up"]
        assert up.copies == ["ComplexShape.down"] and dsimp_by_owner(up) == {
            "ComplexShape.up": ["ComplexShape.up_Rel"],
            "ComplexShape.down": ["ComplexShape.down_Rel"]}
        assert headline(d) == (
            "1 removal without deprecation; 19 statements changed; 19 definition bodies changed; "
            "6 new declarations; 196 attribute changes (+1 generated copy; +494 lemmas now used "
            "by `dsimp`); 1 docstring change; 1 instance renamed without an alias; 180 proofs "
            "changed.")

    def test_a_docstring_typo(self, d: Delta) -> None:
        """"The pre-path object obtained" became "The pre-path object object obtained"."""
        assert [(it.name, it.note) for it in d.items["doc"]] == [
            ("HomotopicalAlgebra.Precylinder.unop", "reworded")]

    @pytest.mark.parametrize("step", ["2a", "2b"])
    def test_steps_2a_and_2b(self, step: str) -> None:
        """Neither reports the 19 statements or the 19 bodies: the hold-back of 2026-11-11.
        Reporting every changed `t` (`at_step`'s step 2) would list 78, 54 of them T2s."""
        s = step_run(CASES / "45277" / "45277", "2026-11-16", step)
        assert {c: len(its) for c, its in s.items.items() if its} == (
            {"aux": 8, "removed": 2, "added": 7, "attrs": 196, "doc": 1} if step == "2a" else
            {"aux": 8, "inst-named": 1, "removed": 1, "added": 6, "attrs": 196, "doc": 1})
        assert len(at_step("45277", "2026-11-16", 2).items["statement"]) == 78


class Test45536:
    """`chore: rename nnnorm -> nnNorm`, at `2b37ec62a9af`: 570 deprecated aliases, each
    passing every check, and nothing that needs a reviewer. At `b30694d57edf` there were 24
    items, at `c2a115f5cd97` 16 and at `72bf0a4ee871` 9 (`Test45536At72bf0a4`); review fixed
    22 of them, and two named instances renamed are no longer flagged (`README.md`, *How it got
    here*)."""

    @pytest.fixture(scope="class")
    def d(self) -> Delta:
        return delta("45536")

    def test_shape_and_counts(self, d: Delta) -> None:
        assert d.shape() == ("mixed: deprecations + alias changes + docstring changes"
                             " + instance renames")
        counts = {c: d.count(c) for c in ("removed", "renamed", "dep-misnamed", "deprecated",
                                          "dep-retargeted", "alias-retargeted", "added",
                                          "inst-named", "doc")}
        assert counts == {"removed": 0, "renamed": 0, "dep-misnamed": 0, "deprecated": 570,
                          "dep-retargeted": 6, "alias-retargeted": 1, "added": 0,
                          "inst-named": 2, "doc": 10}
        assert d.warnings() == []
        assert not d.items.get("statement")

    def test_every_deprecation_keeps_its_statement(self, d: Delta) -> None:
        """564 state what the old name did up to renamed dependencies, which only `semhash`
        sees; the other 6 mention no renamed constant."""
        tiers = collections.Counter(it.tier for it in d.items["deprecated"])
        assert tiers == {"T1s": 564, "T1": 6}
        assert all(it.note.endswith("(new name)") for it in d.items["deprecated"])

    def test_fixed_since_b30694d(self, d: Delta) -> None:
        """The 7 additive lemmas lost with their alias's missing `@[to_additive]`, and the
        `simps` lemma, are now plain deprecations of their new names."""
        dep = {it.name: it for it in d.items["deprecated"]}
        for n in ["eq_zero_or_nnnorm_pos", "indiscreteTopology_iff_forall_nnnorm_eq_zero",
                  "nndist_eq_nnnorm_neg_add", "nndist_eq_nnnorm_sub", "nnnorm_multiset_sum_le",
                  "nnnorm_sum_le", "nnnorm_sum_le_of_le", "nnnormHom_apply"]:
            assert dep[n].note.endswith("(new name)") and not dep[n].warn, n

    def test_fixed_since_c2a115f(self, d: Delta) -> None:
        """`72bf0a4` names the old additive form on five multiplicative aliases, and `5519e27`
        on the last two, so the seven additive names are plain deprecations, and the names made
        in their place are gone."""
        dep = {it.name: it for it in d.items["deprecated"]}
        made = {"nnnorm_add_le": "nnnorm_add_le'", "nnnorm_neg": "nnnorm_neg'",
                "nnnorm_zero": "nnnorm_zero'", "nnnorm_natAbs_smul": "nnnorm_nsmul_natAbs",
                "nnnorm_isUnit_zsmul": "nnnorm_zsmul_isAddUnit",
                "nnnorm_abs_zsmul": "nnnorm_zsmul_abs",
                "mem_closedBall_iff_nnnorm": "mem_closedBall_iff_nnorm"}
        for n, a in made.items():
            assert dep[n].note == f"alias → {n.replace('nnnorm', 'nnNorm')} (new name)", n
            assert not dep[n].warn and a not in d.head, n

    def test_fixed_since_72bf0a4(self, d: Delta) -> None:
        """`2b37ec6` qualifies the target of each of the seven aliases that resolved past a
        `protected` lemma, so each now points at the declaration that states what it did."""
        dep = {it.name: it for it in d.items["deprecated"]}
        for n in WRONG_TARGET_AT_72BF0A4:
            intended = n.rsplit(".", 1)[0] + "." + n.rsplit(".", 1)[1].replace("nnnorm", "nnNorm")
            assert d.head[n]["al"]["of"] == intended, n
            assert dep[n].note == f"alias → {intended} (new name)", n
            assert not dep[n].warn and not dep[n].old_stmt_at, n
            assert d.base[n]["s"] == d.head[intended]["s"], n

    def test_no_deprecation_drops_protected(self, d: Delta) -> None:
        """`2b37ec6` made `Circle.nnnorm_smul` and `MeasureTheory.Lp.coe_nnnorm` protected
        again, the last two of the 11 that lost it at `b30694d`."""
        dep = d.items["deprecated"]
        assert [it.name for it in dep if d.base[it.name]["p"] != d.head[it.name]["p"]] == []
        assert all(d.head[n]["p"] for n in WRONG_TARGET_AT_72BF0A4)

    def test_named_instances_renamed_are_listed_not_flagged(self, d: Delta) -> None:
        """A reviewer noted that the style guide does not require deprecating manually named
        instances."""
        its = d.items["inst-named"]
        assert {it.name: it.refs[0] for it in its} == {
            "NormedField.denselyOrdered_range_nnnorm": "NormedField.denselyOrdered_range_nnNorm",
            "ULift.nnnorm": "ULift.nnNorm"}
        assert not any(it.warn for it in its)

    def test_older_deprecations_re_pointed(self, d: Delta) -> None:
        """The rename's find-and-replace re-pointed six older aliases past the names this PR
        deprecates. Their generated docstrings changed with them, but have no `d`, so are not
        reported as reworded."""
        rp = {it.name: tuple(it.refs) for it in d.items["dep-retargeted"]}
        assert rp["Complex.conjCLE_nnorm"] == ("Complex.conjCLE_nnNorm", "Complex.conjCLE_nnnorm")
        assert len(rp) == 6 and all(d.head[old]["dep"] for _, old in rp.values())
        assert not set(rp) & {it.name for it in d.items["doc"]}


WRONG_TARGET_AT_72BF0A4 = {
    "Circle.nnnorm_smul": "nnNorm_smul",
    "LinearIsometry.nnnorm_map": "nnNorm_map",
    "LinearIsometryEquiv.nnnorm_map": "nnNorm_map",
    "MeasureTheory.Lp.coe_nnnorm": "coe_nnNorm",
    "MeasureTheory.AEStronglyMeasurable.nnnorm": "NNNorm.nnNorm",
    "MeasureTheory.StronglyMeasurable.nnnorm": "NNNorm.nnNorm",
    "ProbabilityTheory.IdentDistrib.nnnorm": "NNNorm.nnNorm",
}


class Test45536At72bf0a4:
    """#45536 at `72bf0a4ee871`, the last commit with items for attention: 568 deprecated
    aliases, and 9 items that need a reviewer, each of them real and each fixed since. It is
    kept for them: they are the only real-world examples of a deprecated alias made under
    another name and of one that resolves past a `protected` target
    (`45536-72bf0a4/README.md`)."""

    @pytest.fixture(scope="class")
    def d(self) -> Delta:
        return delta("45536-72bf0a4")

    def test_shape_and_counts(self, d: Delta) -> None:
        assert d.shape() == ("mixed: removals + deprecations + alias changes + docstring"
                             " changes + instance renames")
        counts = {c: d.count(c) for c in ("removed", "renamed", "dep-misnamed", "deprecated",
                                          "dep-retargeted", "alias-retargeted", "added",
                                          "inst-named", "doc")}
        assert counts == {"removed": 0, "renamed": 0, "dep-misnamed": 2, "deprecated": 568,
                          "dep-retargeted": 6, "alias-retargeted": 1, "added": 0,
                          "inst-named": 2, "doc": 10}
        assert len(d.warnings()) == 9
        assert not d.items.get("statement")

    def test_additive_aliases_under_other_names(self, d: Delta) -> None:
        """`@[to_additive nnnorm_abs_zsmul]` became a bare `@[to_additive]` on the deprecated
        alias, which generates `nnnorm_zsmul_abs`, a name that never existed. The other names
        its additive form, misspelt (`mem_closedBall_iff_nnorm`). Each is reported as the
        chain: old name, the alias made instead, where it points, and the multiplicative alias
        it was generated from. There were seven at `c2a115f`."""
        chains = {it.name: tuple(it.refs) for it in d.items["dep-misnamed"]}
        assert chains == {
            "nnnorm_abs_zsmul": ("nnNorm_abs_zsmul", "nnnorm_zsmul_abs", "nnnorm_zpow_abs"),
            "mem_closedBall_iff_nnnorm": ("mem_closedBall_iff_nnNorm", "mem_closedBall_iff_nnorm",
                                          "mem_closedBall_iff_nnnorm''"),
        }
        assert all(d.head[a]["dep"] and d.base[n]["s"] == d.head[t]["s"]
                   for n, (t, a, _) in chains.items())

    def test_aliases_that_resolve_to_another_declaration(self, d: Delta) -> None:
        """Each target is `protected`, so inside its namespace the alias's short name resolves
        to a root lemma, or to the `NNNorm.nnNorm` field. Making the alias `protected` too, as
        five are, does not change that."""
        wrong = {it.name: it for it in d.items["deprecated"] if it.old_stmt_at}
        targets = {n: d.head[n]["al"]["of"] for n in wrong}
        assert targets == WRONG_TARGET_AT_72BF0A4
        assert {n for n in wrong if d.head[n]["p"]} == set(wrong) - {"Circle.nnnorm_smul",
                                                                     "MeasureTheory.Lp.coe_nnnorm"}
        # Each names its intended target, which is then no longer a "new declaration".
        intended = {n: n.rsplit(".", 1)[0] + "." + t.rsplit(".", 1)[-1] for n, t in targets.items()}
        assert {n: it.old_stmt_at for n, it in wrong.items()} == intended
        assert all("(new) states what the old name did" in it.warn for it in wrong.values())
        # Each says why, and what to write: the fix `2b37ec6` made.
        for n, it in wrong.items():
            short_t = targets[n].rsplit(".", 1)[-1]
            assert it.warn.endswith(
                f", but is `protected`, so the short name `{short_t}` skips it; write "
                f"`protected alias {n.rsplit('.', 1)[-1]} := {intended[n]}`"), n
        assert not d.items.get("added")
        # Three old theorems are now aliases of the structure field.
        assert wrong["MeasureTheory.StronglyMeasurable.nnnorm"].warn.startswith(
            "alias of NNNorm.nnNorm, a definition;")

    def test_deprecated_aliases_that_drop_protected(self, d: Delta) -> None:
        """Two protected declarations lost `protected` when deprecated (11 had at `b30694d`;
        none have at `2b37ec6`). Both also resolve past a `protected` target, so their one
        warning says to write `protected alias`, and says it once."""
        dep = {it.name: it for it in d.items["deprecated"]}
        lost = {n for n in dep if d.base[n]["p"] and not d.head[n]["p"]}
        assert lost == {"Circle.nnnorm_smul", "MeasureTheory.Lp.coe_nnnorm"}
        assert all(dep[n].warn.count("protected") == 2 and "no longer" not in dep[n].warn
                   for n in lost)
        assert not d.items.get("visibility")


def st(row: dict) -> int:
    """`semhash`'s rename-invariant statement hash."""
    return row["sem"]["st"]


# The 15 public lemmas whose name ends its declaration line, which `add_deprecations.sh` lists
# but never writes an alias for, and the `@[to_fun]` copy of one of them.
END_OF_LINE_AT_9B01678 = {
    "HasCompactSupport.enorm_le_lintegral_Ici_deriv",
    "MeasureTheory.Integrable.smul_enorm",
    "MeasureTheory.Integrable.fun_smul_enorm",
    "MeasureTheory.SignedMeasure.exists_subset_lt_enorm_apply_of_lt_variation",
    "MeasureTheory.VectorMeasure.enorm_integral_le_of_enorm_le_const",
    "MeasureTheory.eLpNorm_le_eLpNorm_mul_eLpNorm_of_enorm_of_not_aestronglyMeasurable",
    "MeasureTheory.eLpNorm_le_of_ae_enorm_bound",
    "MeasureTheory.eLpNorm_lt_top_iff_lintegral_rpow_enorm_lt_top",
    "MeasureTheory.eLpNorm_zero_of_ae_enorm_zero'",
    "MeasureTheory.hasFiniteIntegral_of_dominated_convergence_enorm",
    "MeasureTheory.lintegral_enorm_condExp_indicator",
    "MeasureTheory.lintegral_enorm_le_liminf_of_tendsto",
    "MeasureTheory.lintegral_rpow_enorm_lt_top_of_eLpNorm_lt_top",
    "MeasureTheory.memLp_const_iff_enorm",
    "MonotoneOn.exists_tendsto_deriv_liminf_lintegral_enorm_le",
    "Submodule.enorm_starProjection_eq_infEDist",
}
FIELDS_AT_9B01678 = {
    "ContinuousENorm.continuous_enorm",
    "ENormSMulClass.enorm_smul",
    "ENormedCommMonoid.enorm_eq_zero",
    "ENormedAddCommMonoid.enorm_eq_zero",
}


# The 7 of `9b01678`'s 35 items that were still there at `d5a0234`, fixed at `8624772`.
LEFT_AT_D5A0234 = {
    "enorm_map", "enorm_norm",
    "ContinuousENorm.continuous_enorm",
    "ENormedCommMonoid.enorm_eq_zero", "ENormedAddCommMonoid.enorm_eq_zero",
    "MeasureTheory.IntegrableAtFilter.enorm",
    "enorm_lt_top",
}


class Test45735:
    """`chore: rename enorm to eNorm`, at `8624772259d2`, after the author's fixes for the
    reports posted at `9b01678` (`Test45735At9b01678`) and at `d5a0234`: 329 deprecations and
    nothing that needs a reviewer. All 35 items flagged at `9b01678` were fixed by hand, 28 in
    five commits and the last 7 in one (`45735/README.md`)."""

    @pytest.fixture(scope="class")
    def d(self) -> Delta:
        return delta("45735")

    def test_shape_and_counts(self, d: Delta) -> None:
        assert d.shape() == "mixed: deprecations + docstring changes"
        assert {c: len(its) for c, its in d.items.items() if its} == {
            "deprecated": 329, "dep-retargeted": 3, "doc": 14, "mod-doc": 7}
        tiers = collections.Counter(it.tier for it in d.items["deprecated"])
        assert tiers == {"T1s": 324, "T1": 5}
        assert d.warnings() == []

    def test_all_35_fixed(self, d: Delta) -> None:
        """31 of the 35 were renames left without a right alias. Each now aliases the
        declaration that states what it did, keeping `protected` where it had it. The 4 older
        deprecated aliases have their old names back, identical to the base, so they fall in
        no class."""
        dep = {it.name: it for it in d.items["deprecated"]}
        fixed = END_OF_LINE_AT_9B01678 | FIELDS_AT_9B01678 | {
            "coe_le_enorm", "enorm_le_coe", "coe_lt_enorm", "enorm_lt_coe", "enorm_ne_top",
            "enorm_lt_top", "enorm_map", "enorm_norm",
            "MeasureTheory.StronglyMeasurable.enorm", "MeasureTheory.AEStronglyMeasurable.enorm",
            "MeasureTheory.IntegrableAtFilter.enorm"}
        assert len(fixed) == 31 and LEFT_AT_D5A0234 < fixed
        for n in fixed:
            target = d.head[n]["al"]["of"]
            assert not dep[n].warn and not dep[n].old_stmt_at, n
            assert st(d.base[n]) == st(d.head[target]), n
            assert d.head[n]["p"] == d.base[n]["p"], n
        restored = {"enorm_eq_nnnorm", "ofReal_norm_eq_enorm", "ofReal_norm_eq_enorm'",
                    "ContinuousLinearMap.le_opNorm_enorm"}
        for n in restored:
            assert {k: d.head[n][k] for k in ("dep", "al")} == {
                k: d.base[n][k] for k in ("dep", "al")}, n
        assert not any(it.name in restored for its in d.items.values() for it in its)

    def test_the_last_seven(self, d: Delta) -> None:
        """`8624772` wrote what the report at `d5a0234` said to: the additive names on the
        multiplicative aliases, which `to_additive` then makes, as it does the field's additive
        copy; aliases for the three fields, dated the day they were written; `protected alias`;
        and `enorm_lt_top` pointed at `eNorm_lt_top` instead of its neighbour."""
        h = d.head
        assert {n: h[n]["al"]["of"] for n in LEFT_AT_D5A0234} == {
            "enorm_map": "eNorm_map", "enorm_norm": "eNorm_norm",
            "ContinuousENorm.continuous_enorm": "ContinuousENorm.continuous_eNorm",
            "ENormedCommMonoid.enorm_eq_zero": "ENormedCommMonoid.eNorm_eq_zero",
            "ENormedAddCommMonoid.enorm_eq_zero": "ENormedAddCommMonoid.eNorm_eq_zero",
            "MeasureTheory.IntegrableAtFilter.enorm": "MeasureTheory.IntegrableAtFilter.eNorm",
            "enorm_lt_top": "eNorm_lt_top"}
        assert {n: h[n]["x"] for n in LEFT_AT_D5A0234 if h[n].get("x")} == {
            "enorm_map": "enorm_map'", "enorm_norm": "enorm_norm'",
            "ENormedAddCommMonoid.enorm_eq_zero": "ENormedCommMonoid.enorm_eq_zero"}
        assert {n for n in LEFT_AT_D5A0234 if h[n]["dep"]["since"] == "2026-11-07"} == (
            FIELDS_AT_9B01678 - {"ENormSMulClass.enorm_smul"})
        assert h["MeasureTheory.IntegrableAtFilter.enorm"]["p"]

    def test_noted_not_flagged(self, d: Delta) -> None:
        """Two things the fixes at `9b01678` introduced, still there, which the item notes and
        does not flag: `IntervalIntegrable.enorm` made `protected`, though the theorem was not,
        and an alias added by hand whose `since` was copied from its neighbour's, 52 days
        before the PR."""
        dep = {it.name: it for it in d.items["deprecated"]}
        gained = sorted(n for n in dep if d.head[n]["p"] and not d.base[n]["p"])
        assert gained == ["ESeminormedMonoid.enorm_mul_le", "IntervalIntegrable.enorm"]
        stale = "MeasureTheory.eLpNorm_le_eLpNorm_mul_eLpNorm_of_enorm_of_not_aestronglyMeasurable"
        assert d.head[stale]["dep"]["since"] == "2026-09-16"
        assert dep[stale].note.endswith("; `since` is 52 days before the PR")
        assert not dep[stale].warn and not dep["IntervalIntegrable.enorm"].warn

    def test_notes_shown_first(self, d: Delta) -> None:
        """The comment shows a class's first 40 items. In module order, none of the three
        deprecations with a note was among the 329's first 40, and at `d5a0234` only
        `ESeminormedMonoid.enorm_mul_le` was, so the two above were never in the comment the
        author worked from. Now an item with a note goes ahead of the plain renames, and its
        module with it."""
        noted = {it.name: it.note for it in d.items["deprecated"] if "; " in it.note}
        assert sorted(noted) == [
            "ESeminormedMonoid.enorm_mul_le", "IntervalIntegrable.enorm",
            "MeasureTheory.eLpNorm_le_eLpNorm_mul_eLpNorm_of_enorm_of_not_aestronglyMeasurable"]
        section = render_markdown(d, headline(d), None)
        assert "newly deprecated (329)" in section
        for n, note in noted.items():
            assert f"`{n}` — " in section and note.split("; ")[1] in section, n

    def test_a_generated_docstring_that_ends_with_its_targets_is_not_reworded(
            self, d: Delta) -> None:
        """`MeasureTheory.IntegrableOn.of_ae_diff_eq_zero`, an alias deprecated before this PR,
        has the docstring `alias` generates, which ends with its target's after a `---`. The
        rename edited the target's, so the alias's changed, and it read as reworded until the
        dumper left generated docstrings out of `d`. Its rows are now the same on both sides,
        so the recording no longer keeps them."""
        name = "MeasureTheory.IntegrableOn.of_ae_diff_eq_zero"
        assert name not in {it.name for it in d.items["doc"]}
        assert name not in d.base and name not in d.head


class Test45735At9b01678:
    """`chore: rename enorm to eNorm`, at `9b01678adc54`, the follow-up to #45536, recorded
    before any review: 303 deprecations and 35 items that need a reviewer, every one real. Two
    causes are bugs in mathlib's `add_deprecations.sh`; two are #45536's patterns again
    (`45735/README.md`, *The 35 items at `9b01678`*). 30 were flagged when it was recorded; the
    35th, an alias that dropped `protected`, since deprecations were checked for it; the
    other 4, older deprecated aliases that the find-and-replace renamed, have been flagged since
    *deprecated alias renamed* was added."""

    @pytest.fixture(scope="class")
    def d(self) -> Delta:
        return delta("45735-9b01678")

    def test_shape_and_counts(self, d: Delta) -> None:
        assert d.shape() == "mixed: removals + deprecations + docstring changes"
        assert {c: len(its) for c, its in d.items.items() if its} == {
            "deprecated": 303, "removed": 2, "renamed": 24, "dep-renamed": 4,
            "dep-retargeted": 3, "doc": 14, "mod-doc": 7}
        assert len(d.warnings()) == 35
        tiers = collections.Counter(it.tier for it in d.items["deprecated"])
        assert tiers == {"T1s": 296, "T1": 3, "T4": 4}
        assert not d.items.get("statement") and not d.items.get("added")

    def test_the_warning_box_keeps_its_links(self) -> None:
        """With a link on every name the section is past `LINKED_SECTION_LIMIT`, so only its
        modules are linked, and the 35 names a reviewer must open."""
        md = (CASES / "45735-9b01678" / "45735-9b01678.md").read_text()
        box = [ln for ln in md.splitlines() if ln.startswith("> * ")]
        assert len(box) == 35
        assert all(re.match(r"> \* \[`[^`]+`\]\(https://github\.com/leanprover-community/"
                            r"mathlib4/pull/45735/files#diff-[0-9a-f]{64}[LR]\d+\)", ln)
                   for ln in box)
        rest = "\n".join(ln for ln in md.splitlines() if not ln.startswith("> "))
        assert "/files#diff-" in rest and not re.search(r"#diff-[0-9a-f]{64}[LR]\d", rest)

    def test_renamed_without_alias(self, d: Delta) -> None:
        """16 names end their line or follow one that does; 4 are class fields the script does
        not see, two of them copied into `ENormedCommMonoid` from a second parent and declared
        nowhere; 4 were renamed on consecutive lines, 2 of them with their alias under a
        neighbour's name (`test_consecutive_lines`)."""
        its = {it.name: it for it in d.items["renamed"]}
        assert set(its) == END_OF_LINE_AT_9B01678 | FIELDS_AT_9B01678 | {
            "coe_lt_enorm", "enorm_le_coe", "coe_le_enorm", "enorm_ne_top"}
        for n, it in its.items():
            new = it.refs[0]
            assert it.warn.startswith(f"renamed to {new} with no deprecated alias left behind"), n
            assert (len(it.refs) == 2) == (n in ("coe_le_enorm", "enorm_ne_top")), n
            assert new in d.head and n not in d.head and st(d.base[n]) == st(d.head[new]), n

    def test_consecutive_lines(self, d: Delta) -> None:
        """Four renamed lemmas on consecutive lines got one alias, from the last old name to the
        first new name, and two more got one the same way. The names whose alias went to a
        neighbour read as renamed, and their warnings name that alias; until 2026-11-18 they
        read as removed, since the new name was taken as the alias's target."""
        wrong = {it.name: it for it in d.items["deprecated"] if it.old_stmt_at
                 and not it.name.startswith("MeasureTheory.")}
        assert {n: (d.head[n]["al"]["of"], it.old_stmt_at) for n, it in wrong.items()} == {
            "enorm_lt_coe": ("coe_le_eNorm", "eNorm_lt_coe"),
            "enorm_lt_top": ("eNorm_ne_top", "eNorm_lt_top")}
        assert all("which states something else" in it.warn for it in wrong.values())
        renamed = {it.name: it for it in d.items["renamed"]}
        for old, new, alias in [("coe_le_enorm", "coe_le_eNorm", "enorm_lt_coe"),
                                ("enorm_ne_top", "eNorm_ne_top", "enorm_lt_top")]:
            assert renamed[old].warn == (
                f"renamed to {new} with no deprecated alias left behind; the alias pointing "
                f"there is {alias}, an existing name that used to state something else"), old
            assert renamed[old].note == f"now {new}; the alias pointing there is {alias}", old
            assert renamed[old].refs == [new, alias], old
            assert st(d.base[old]) == st(d.head[new]) == st(d.head[alias]), old

    def test_additive_names_not_given(self, d: Delta) -> None:
        """The primed multiplicative lemma's alias has no `@[to_additive enorm_map]`, so the
        additive name it generated at the base is gone: #45536's pattern at `b30694d`."""
        its = {it.name: it for it in d.items["removed"] if it.refs}
        assert {n: it.refs for n, it in its.items()} == {
            "enorm_map": ["enorm_map'"], "enorm_norm": ["enorm_norm'"]}
        for n, (src,) in ((n, it.refs) for n, it in its.items()):
            assert d.base[n]["x"] == src and d.base[n]["g"], n
            assert d.head[src]["dep"] and not d.head[src]["x"], n

    def test_aliases_past_a_protected_target(self, d: Delta) -> None:
        """`alias enorm := eNorm` inside `StronglyMeasurable`, where `eNorm` is protected,
        resolves to the `ENorm.eNorm` field: #45536's pattern at `72bf0a4`."""
        wrong = {it.name: it for it in d.items["deprecated"]
                 if it.old_stmt_at and it.name.startswith("MeasureTheory.")}
        assert {n: (d.head[n]["al"]["of"], it.old_stmt_at) for n, it in wrong.items()} == {
            "MeasureTheory.StronglyMeasurable.enorm":
                ("ENorm.eNorm", "MeasureTheory.StronglyMeasurable.eNorm"),
            "MeasureTheory.AEStronglyMeasurable.enorm":
                ("ENorm.eNorm", "MeasureTheory.AEStronglyMeasurable.eNorm")}
        assert all(d.head[it.old_stmt_at]["p"] for it in wrong.values())
        # The warning says why, and what to write: protected, since the old theorem was.
        for n, it in wrong.items():
            assert it.warn == (
                f"alias of ENorm.eNorm, a definition; {it.old_stmt_at} (new) states what the old "
                "name did, but is `protected`, so the short name `eNorm` skips it; write "
                f"`protected alias enorm := {it.old_stmt_at}`"), n

    def test_older_deprecated_aliases_renamed(self, d: Delta) -> None:
        """The find-and-replace renamed four older deprecated aliases, so the old names are
        gone and the new ones arrive deprecated, with the same target and `since`. Each pair is
        one item, flagged, under the old name. Before *deprecated alias renamed*, the halves
        were *removed, were deprecated* and *newly deprecated*, and neither was flagged."""
        its = {it.name: it for it in d.items["dep-renamed"]}
        assert {n: tuple(it.refs) for n, it in its.items()} == {
            "enorm_eq_nnnorm": ("eNorm_eq_nnnorm", "eNorm_eq_nnNorm"),
            "ofReal_norm_eq_enorm": ("ofReal_norm_eq_eNorm", "ofReal_norm"),
            "ofReal_norm_eq_enorm'": ("ofReal_norm_eq_eNorm'", "ofReal_norm'"),
            "ContinuousLinearMap.le_opNorm_enorm": ("ContinuousLinearMap.le_opNorm_eNorm",
                                                    "ContinuousLinearMap.le_opENorm")}
        for n, it in its.items():
            new = it.refs[0]
            assert it.warn == (f"deprecated alias renamed to {new}, so code using the old name "
                               "now fails instead of warning; keep the old name"), n
            assert n not in d.head and new not in d.base and st(d.head[new]) == st(d.base[n]), n
            assert it.since == d.base[n]["dep"]["since"] == d.head[new]["dep"]["since"], n
        assert not d.items.get("dep-removed")
        assert not any("new deprecated alias" in it.note for it in d.items["deprecated"])

    def test_deprecated_aliases_that_drop_protected(self, d: Delta) -> None:
        """Three protected lemmas lost `protected` when deprecated. Two are the aliases past a
        `protected` target, whose warning already says to write `protected alias`. The third,
        `IntegrableAtFilter.enorm`, points at the right lemma, and is flagged for this alone.
        A reviewer asked on the PR for exactly this check. Each is told once what to write."""
        dep = {it.name: it for it in d.items["deprecated"]}
        lost = {n for n in dep if d.base[n]["p"] and not d.head[n]["p"]}
        assert lost == {"MeasureTheory.StronglyMeasurable.enorm",
                        "MeasureTheory.AEStronglyMeasurable.enorm",
                        "MeasureTheory.IntegrableAtFilter.enorm"}
        assert dep["MeasureTheory.IntegrableAtFilter.enorm"].warn == (
            "no longer `protected`, so `open MeasureTheory.IntegrableAtFilter` now brings "
            "`enorm` into scope; write `protected` before `alias`")
        assert all(dep[n].warn.count("; write `protected") == 1 for n in lost)
        assert not d.items.get("visibility")

    def test_a_deprecated_field_made_protected_is_noted_not_flagged(self, d: Delta) -> None:
        """`@[to_additive] protected alias ESeminormedMonoid.enorm_mul_le` makes both copies
        protected, to match the additive field, which was; the multiplicative one was not."""
        it = next(it for it in d.items["deprecated"]
                  if it.name == "ESeminormedMonoid.enorm_mul_le")
        assert it.note.endswith("; `protected` now, though the old name was not")
        assert not it.warn
        gained = [it.name for it in d.items["deprecated"]
                  if d.head[it.name]["p"] and not d.base[it.name]["p"]]
        assert gained == ["ESeminormedMonoid.enorm_mul_le"]


def at_step(label: str, date: str, step: int) -> Delta:
    """A case study compared with only the fields of rollout step 2 (no `s`) or 3 (`s`, and
    no `semhash`)."""
    files = paths(CASES / label / label)
    base, bmods = load(files["base"])
    head, hmods = load(files["head"])
    if step == 2:
        for r in (*base.values(), *head.values()):
            r.pop("s", None)
    return compare(base, head, bmods, hmods, parse_date(date))


def names_diff(d: Delta) -> tuple[int, int]:
    """What CI's Lean diff of names says: new declarations, removed declarations."""
    return len(set(d.head) - set(d.base)), len(set(d.base) - set(d.head))


# #45788's old names that were `protected` at the base.
PROTECTED_45788 = {"Continuous.nndist", "Filter.Tendsto.nndist", "IsometryClass.nndist_eq",
                   "IsometryEquiv.nndist_eq", "UniformContinuous.nndist"}


def exports(name: str) -> list[list[str]]:
    """`45788/exportProbe.lean`'s output: for each `export` alias, its module, the alias, its
    target, whether the target is a constant and whether it is deprecated."""
    return [ln.split("\t") for ln in (CASES / "45788" / name).read_text().splitlines()]


class Test45788:
    """`chore: rename nndist to nnDist`, at `8c0fc72502a3`, the author's third such rename after
    #45536 and #45735, recorded before any report was posted on it: 174 deprecations, and one
    item, real, whose suggested line was an error where the alias is written, so the warning
    now writes none (`45788/README.md`)."""

    @pytest.fixture(scope="class")
    def d(self) -> Delta:
        return delta("45788")

    def test_shape_and_counts(self, d: Delta) -> None:
        """CI's Lean diff of names says +174 −0, as this does; the docstrings are the rename in
        prose."""
        assert d.shape() == "mixed: deprecations + docstring changes"
        assert {c: len(its) for c, its in d.items.items() if its} == {
            "deprecated": 174, "doc": 3, "mod-doc": 3}
        tiers = collections.Counter(it.tier for it in d.items["deprecated"])
        assert tiers == {"T1s": 173, "T1": 1}
        assert [(c, it.name) for c, it in d.warnings()] == [
            ("deprecated", "UniformContinuous.nndist")]
        assert names_diff(d) == (174, 0)
        assert {it.name: it.note for it in d.items["doc"]} == dict.fromkeys(
            ["BoxIntegral.Box.distortion", "Dilation.mkOfNNDistEq", "Dilation.ratio_unique"],
            "reworded")

    def test_every_alias_to_its_new_name(self, d: Delta) -> None:
        """Each alias is plain and points at its name with `nndist` capitalised, but one:
        commit 3's `eDist_nnDist`. Each target is new and states what the old name did. All
        date from 2026-11-07, and the 12 that `to_additive` makes have the additive names they
        had at the base."""
        renamed = {it.name: d.head[it.name]["al"] for it in d.items["deprecated"]}
        assert {al["k"] for al in renamed.values()} == {"plain"}
        renamed = {n: al["of"] for n, al in renamed.items()}
        assert {n: t for n, t in renamed.items() if t != n.replace("nndist", "nnDist")} == {
            "edist_nndist": "eDist_nnDist"}
        assert all(t in d.head and t not in d.base for t in renamed.values())
        assert all(st(d.base[n]) == st(d.head[t]) for n, t in renamed.items())
        assert {d.head[n]["dep"]["since"] for n in renamed} == {"2026-11-07"}
        x = {n: d.head[n]["x"] for n in renamed if d.head[n].get("x")}
        assert len(x) == 12 and x == {n: d.base[n]["x"] for n in renamed if d.base[n].get("x")}

    def test_the_one_item(self, d: Delta) -> None:
        """`UniformContinuous.nndist` lost `protected`; the other four old names that had it
        kept it. The warning says where `protected` goes and writes no line: when recorded it
        wrote the one for an alias inside its namespace, which is an error where #45788 writes
        it, at the root under its full name (`45788/aliasRoot.lean`). The user chose this
        wording on 2026-11-20."""
        dep = {it.name: it for it in d.items["deprecated"]}
        was = {n for n in dep if d.base[n]["p"]}
        assert was == PROTECTED_45788
        assert {n for n in was if not d.head[n]["p"]} == {"UniformContinuous.nndist"}
        assert d.head["UniformContinuous.nnDist"]["p"]
        assert [n for n, it in dep.items() if it.warn] == ["UniformContinuous.nndist"]
        assert dep["UniformContinuous.nndist"].warn == (
            "no longer `protected`, so `open UniformContinuous` now brings `nndist` into "
            "scope; write `protected` before `alias`")

    def test_the_field(self, d: Delta) -> None:
        """`NNDist.nndist`, the field, is now a plain alias of the field `NNDist.nnDist`: a
        `def` on both sides, a projection and then an alias, with one type hash, so T1, the one
        deprecation whose type mentions nothing renamed."""
        b, h, new = d.base["NNDist.nndist"], d.head["NNDist.nndist"], d.head["NNDist.nnDist"]
        assert (b["k"], h["k"], new["k"]) == ("def", "def", "def")
        assert b["t"] == h["t"] == new["t"]
        assert h["al"] == {"k": "plain", "of": "NNDist.nnDist"}
        assert next(it.tier for it in d.items["deprecated"] if it.name == "NNDist.nndist") == "T1"

    def test_the_export_no_dump_sees(self) -> None:
        """The root `nndist` is `export NNDist (nndist)`, an alias in `aliasExtension`, which
        the dumper does not read. At the head it points at the deprecated alias, and the new
        export at the new field. `Mathlib` at `5f78f9ce46f` has 384 such aliases from 135
        modules, 245 at the root, 3 to a deprecated constant."""
        head = {r[1]: r[2:] for r in exports("45788.head.exports.tsv")}
        assert head["nndist"] == ["NNDist.nndist", "true", "true"]
        assert head["nnDist"] == ["NNDist.nnDist", "true", "false"]
        rows = exports("master-5f78f9c.exports.tsv")
        assert (len(rows), len({r[0] for r in rows})) == (384, 135)
        assert sum("." not in r[1] for r in rows) == 245
        assert all(r[3] == "true" for r in rows)
        assert sorted(r[1] for r in rows if r[4] == "true") == [
            "enorm", "nnnorm", "specializes_symmetric"]

    def test_restatements_rightly_not_listed(self, d: Delta) -> None:
        """41 declarations whose `t` moved and whose `semhash` statement held: 15 that mention
        `nndist` under names of their own, and 13 theorems #45536 already named with `nnDist`,
        with the 13 aliases it deprecated for them. `te` moved for all 41, so step 2b holds
        them back too. None is listed for its statement; `Dilation.mkOfNNDistEq` is listed for
        its docstring."""
        t1s = {n for n, _ in d.tiers["T1s"]}
        older = {n for n in t1s if d.base[n].get("dep")}
        targets = {d.base[n]["dep"]["to"] for n in older}
        assert (len(t1s), len(older), len(targets)) == (41, 13, 13) and targets < t1s
        own = t1s - older - targets
        assert len(own) == 15
        assert {"dist_le_coe", "Dilation.mkOfNNDistEq", "lipschitzWith_lineMap"} < own
        assert all(d.base[n]["te"] != d.head[n]["te"] for n in t1s)
        listed = {(c, it.name) for c, its in d.items.items() for it in its if it.name in t1s}
        assert listed == {("doc", "Dilation.mkOfNNDistEq")}

    def test_no_deprecation_chain(self, d: Delta) -> None:
        """The older deprecations keep their targets, as the description's "except in existing
        deprecations" intends, and none points at a name this PR deprecates."""
        new = {it.name for it in d.items["deprecated"]}
        older = [n for n in d.base if d.base[n].get("dep") and n in d.head]
        assert len(older) == 13
        assert all(d.head[n]["dep"] == d.base[n]["dep"] for n in older)
        assert not {d.head[n]["dep"]["to"] for n in older} & new

    @pytest.mark.parametrize("step", ["2a", "2b"])
    def test_steps_2a_and_2b(self, d: Delta, step: str) -> None:
        """Both list what every field does, the item included, since the `protected` check reads
        only `p`. Only `semhash` sees through the rename: at 2a no deprecation has a tier, and
        at 2b only the field has one."""
        s = step_run(CASES / "45788" / "45788", "2026-11-19", step)
        assert {c: len(its) for c, its in s.items.items() if its} == {
            "deprecated": 174, "doc": 3, "mod-doc": 3}
        assert [(c, it.name, it.warn) for c, it in s.warnings()] == [
            (c, it.name, it.warn) for c, it in d.warnings()]
        tiers = collections.Counter(it.tier for it in s.items["deprecated"])
        assert tiers == ({"T?": 174} if step == "2a" else {"T?": 173, "T1": 1})


PROTECTED_WARNING = ("no longer `protected`, so `open LipschitzWith` now brings `subtype_val` "
                     "into scope; write `protected` before `alias`")
# The 16 old names of #45865 that `to_additive` or `to_dual` paired at the base: 7 pairs and
# 2 self-dual names.
TRANSLATIONS_45865 = (
    {"AddAction.IsBlock.subtype_val_preimage", "MulAction.IsBlock.subtype_val_preimage"}
    | {f"Set.preimage_subtype_val_{i}" for i in ("Ici", "Iic", "Ioi", "Iio", "Ico", "Ioc")}
    | {f"Set.image_subtype_val_{i}_subset"
       for i in ("Icc", "Ico", "Ioc", "Ioo", "Ici", "Iic", "Ioi", "Iio")})


class Test45865:
    """`chore: rename lemmas about Subtype.val using subtypeVal`, at `63b3dea6c552`, after the
    author applied two suggestions: 76 deprecations and one item, a `since` dated the day
    after it was written. The item
    posted at `97d82f1`, an alias that dropped `protected`, is fixed: a reviewer turned it into
    a suggestion. The plain alias the first reviewer asked about is now deprecated too. The
    seven other mistakes the PR made on the way were removed names, found from CI's diff of
    names (`Test45865AtDd66210`, `Test45865AtE9b576f`; `45865/README.md`)."""

    @pytest.fixture(scope="class")
    def d(self) -> Delta:
        return delta("45865")

    def test_shape_and_counts(self, d: Delta) -> None:
        assert d.shape() == "mixed: deprecations + docstring changes"
        assert {c: len(its) for c, its in d.items.items() if its} == {
            "deprecated": 76, "doc": 1}
        assert names_diff(d) == (75, 0)

    def test_every_deprecation_states_the_same_exactly(self, d: Delta) -> None:
        """T1, not T1s: the renamed lemmas are about `Subtype.val`, and none states anything
        about another renamed lemma. 66 are dated 2026-11-10 and 9 2026-11-11, the days they
        were written; `Measurable.subtype_val`, written on 2026-11-11, is dated 2026-11-12.
        Each target has the old name's attributes and docstring."""
        dep = d.items["deprecated"]
        assert {it.tier for it in dep} == {"T1"}
        assert collections.Counter(it.since for it in dep) == {
            "2026-11-10": 66, "2026-11-11": 9, "2026-11-12": 1}
        assert [it.name for it in dep if it.since == "2026-11-12"] == ["Measurable.subtype_val"]
        for it in dep:
            old, new = d.base[it.name], d.head[d.head[it.name]["al"]["of"]]
            assert it.note == f"alias → {new['n']} (new name)", it.name
            assert old["a"] == new["a"] and old["d"] == new["d"], it.name

    def test_the_one_item_is_a_since_after_the_prs_date(self, d: Delta) -> None:
        """`Measurable.subtype_val`, deprecated at 21:41 UTC on 2026-11-11, is dated
        2026-11-12. An item shows one warning, and until the dumper left generated docstrings
        out of `d` this one was hidden behind "docstring not carried over to
        `Measurable.subtypeVal`": its docstring was the one `alias` generates, "**Alias** of
        `Measurable.subtype_coe`.", which no target should carry."""
        assert [(c, it.name, it.warn) for c, it in d.warnings()] == [
            ("deprecated", "Measurable.subtype_val",
             "`since` 2026-11-12 is after the PR's date 2026-11-11")]
        b, h = d.base["Measurable.subtype_val"], d.head["Measurable.subtype_val"]
        assert b["al"] == {"k": "plain", "of": "Measurable.subtype_coe"} and "dep" not in b
        assert h["al"] == {"k": "plain", "of": "Measurable.subtypeVal"}
        assert h["dep"]["to"] == "Measurable.subtypeVal"
        assert b["d"] is None and h["d"] is None
        assert d.base["Measurable.subtype_coe"]["d"] is None
        assert d.head["Measurable.subtypeVal"]["d"] is None

    def test_the_posted_item_is_fixed(self, d: Delta) -> None:
        """`LipschitzWith.subtype_val` was the only protected name among the old names. At
        `97d82f1` its alias was not protected; `be30f53` applied a reviewer's suggestion,
        `protected alias`."""
        assert [n for n in (it.name for it in d.items["deprecated"]) if d.base[n]["p"]] == [
            "LipschitzWith.subtype_val"]
        assert d.head["LipschitzWith.subtype_val"]["p"]
        assert d.head["LipschitzWith.subtypeVal"]["p"]
        assert not [it for _, it in d.warnings() if it.name == "LipschitzWith.subtype_val"]

    def test_aliases_of_translations_are_not_translations(self, d: Delta) -> None:
        """16 old names were `to_additive` or `to_dual` translations of each other. Each has
        an alias of its own, so the deprecated names are no longer paired. Not noted."""
        dep = {it.name for it in d.items["deprecated"]}
        paired = translation_partners(d.base)
        assert {n for n in dep if paired.get(n)} == TRANSLATIONS_45865
        assert not [n for n in dep if d.head[n].get("x")]

    @pytest.mark.parametrize("step", [2, 3])
    def test_steps_2_and_3(self, step: int) -> None:
        """The same one item without `semhash`, and without `s`, and nothing else. Six
        statements and a definition body use a renamed lemma in a proof term, and read as
        changed until the hasher erased proofs."""
        s = at_step("45865", "2026-11-11", step)
        assert [it.name for _, it in s.warnings()] == ["Measurable.subtype_val"]
        assert {c: len(its) for c, its in s.items.items() if its} == {
            "deprecated": 76, "doc": 1}


class Test45865AtDd66210:
    """#45865 at `dd66210c9c0b`, the first commit that built with every rename in: 61
    deprecations, a new name already deprecated, and 7 items, all real. Six are removed names, which `fc664bf` fixed the next
    day (`45865-dd66210/README.md`)."""

    @pytest.fixture(scope="class")
    def d(self) -> Delta:
        return delta("45865-dd66210")

    def test_shape_and_counts(self, d: Delta) -> None:
        assert d.shape() == "mixed: removals + deprecations + alias changes + docstring changes"
        assert {c: len(its) for c, its in d.items.items() if its} == {
            "deprecated": 61, "added-deprecated": 1, "renamed": 2, "removed": 4,
            "alias-retargeted": 1, "doc": 1}
        assert len(d.warnings()) == 7
        assert names_diff(d) == (68, 6)

    def test_six_of_seven_are_removed_names(self, d: Delta) -> None:
        """What CI's "−6" showed, and exactly what the head has an alias for since."""
        flagged = {it.name for _, it in d.warnings()}
        gone = set(d.base) - set(d.head)
        assert flagged - gone == {"LipschitzWith.subtype_val"} and gone < flagged
        head = delta("45865")
        assert all(head.head[n]["dep"]["to"] == head.head[n]["al"]["of"] for n in gone)
        assert gone < {it.name for it in head.items["deprecated"] if not it.warn}

    def test_generated_names_left_without_an_alias(self, d: Delta) -> None:
        """Three `to_dual` translations, the first recorded, and one `to_additive`: the
        written name got an alias and the generated one did not."""
        assert {it.name: it.warn for it in d.items["removed"]} == {
            gen: f"removed without a deprecation (its translation {src} did get one)"
            for gen, src in {
                "AddAction.IsBlock.subtype_val_preimage": "MulAction.IsBlock.subtype_val_preimage",
                "Set.preimage_subtype_val_Iic": "Set.preimage_subtype_val_Ici",
                "Set.preimage_subtype_val_Iio": "Set.preimage_subtype_val_Ioi",
                "Set.preimage_subtype_val_Ioc": "Set.preimage_subtype_val_Ico"}.items()}
        assert all(d.base[n]["g"] and d.base[n]["x"] in d.head for n in names_in(d, "removed"))

    def test_an_alias_under_a_name_that_never_existed(self, d: Delta) -> None:
        """`Dense.denseRange_val`'s alias was written as `Dense.denseRange_subtype_val`. The
        old name is flagged as renamed with no alias, and the warning names the alias and asks
        whether it was meant for this name. The alias was the one deprecation that is not a
        rename, and the comment's first 40 of 62 did not include it until it led them; it is a
        new name already deprecated now, in a section of its own."""
        it = next(it for it in d.items["renamed"] if it.name == "Dense.denseRange_val")
        assert it.warn == ("renamed to Dense.denseRange_subtypeVal with no deprecated alias "
                           "left behind; Dense.denseRange_subtype_val, new and already "
                           "deprecated, points there: was that meant to be this name?")
        assert all("(new name)" in it.note for it in d.items["deprecated"])
        assert [(o.name, o.note, o.warn) for o in d.items["added-deprecated"]] == [(
            "Dense.denseRange_subtype_val", "alias → Dense.denseRange_subtypeVal", "")]
        assert "Dense.denseRange_subtype_val" not in d.base
        section = render_markdown(d, headline(d), None)
        assert "newly deprecated (61)" in section
        section = section.split("new names already deprecated (1)</summary>")[1]
        assert section.startswith("\n\n* `Dense.denseRange_subtype_val` — alias → "
                                  "`Dense.denseRange_subtypeVal`\n")

    @pytest.mark.parametrize("step", [2, 3])
    def test_steps_2_and_3(self, d: Delta, step: int) -> None:
        s = at_step("45865-dd66210", "2026-11-10", step)
        assert [it.name for _, it in s.warnings()] == [it.name for _, it in d.warnings()]


class Test45865AtE9b576f:
    """#45865 at `e9b576f00452`, the commit the reviewer read, since force-pushed away: the
    aliases for five more renames replaced the line `@[to_dual (attr := simp)]` above
    `Set.image_subtype_val_Ici_Iic`. The report has the edit as two unrelated items
    (`45865-e9b576f/README.md`)."""

    @pytest.fixture(scope="class")
    def d(self) -> Delta:
        return delta("45865-e9b576f")

    def test_shape_and_counts(self, d: Delta) -> None:
        assert d.shape() == ("mixed: removals + deprecations + alias changes + attribute "
                             "changes + docstring changes")
        assert {c: len(its) for c, its in d.items.items() if its} == {
            "deprecated": 75, "removed": 1, "alias-retargeted": 1, "doc": 1, "attrs": 1}
        assert names_diff(d) == (75, 1)

    def test_an_attribute_line_lost(self, d: Delta) -> None:
        """The dual is flagged as removed, and the warning says where it came from: a source
        that survives with no translation. The source is still listed as losing `simp`, and
        not flagged. The base's row for the dual ties them; the source, which carries the
        attribute, has no `x` on either side."""
        gone, src = "Set.image_subtype_val_Iic_Ici", "Set.image_subtype_val_Ici_Iic"
        assert [(c, it.name, it.warn) for c, it in d.warnings()] == [
            ("removed", gone, f"removed without a deprecation; it was generated from {src}, "
             "which no longer has the translation attribute that made it"),
            ("deprecated", "LipschitzWith.subtype_val", PROTECTED_WARNING)]
        assert [(it.name, it.note, it.warn) for it in d.items["attrs"]] == [(src, "−simp", "")]
        assert d.base[gone]["g"] and d.base[gone]["x"] == src and not d.base[src].get("x")
        assert not d.head[src].get("x") and gone not in d.head

    def test_the_head_put_it_back(self, d: Delta) -> None:
        """The head has the same deprecations, and `Measurable.subtype_val`'s since."""
        head = delta("45865")
        assert not [it for c, its in head.items.items() if c != "deprecated" for it in its
                    if "image_subtype_val_I" in it.name]
        assert {it.name for it in d.items["deprecated"]} | {"Measurable.subtype_val"} == {
            it.name for it in head.items["deprecated"]}

    def test_an_alias_re_pointed(self, d: Delta) -> None:
        """`Measurable.subtype_val`, a plain alias of `Measurable.subtype_coe`, aliases
        `Measurable.subtypeVal` here and at `97d82f1`, and is not deprecated, which the
        reviewer asked about on `97d82f1`. Its only other change is the docstring `alias`
        generates, which has no `d`. It read as "docstring reworded" until aliases re-pointed
        were listed as such; whether it should have been deprecated is a naming call, so it is
        not flagged. `63b3dea` deprecated it."""
        b, h = d.base["Measurable.subtype_val"], d.head["Measurable.subtype_val"]
        assert (b["al"]["of"], h["al"]["of"]) == ("Measurable.subtype_coe", "Measurable.subtypeVal")
        assert "dep" not in h and b["t"] == h["t"] and b["d"] is None and h["d"] is None
        assert [(c, it.note, it.warn) for c, its in d.items.items() for it in its
                if it.name == "Measurable.subtype_val"] == [(
                    "alias-retargeted", "now alias of Measurable.subtypeVal (was of "
                    "Measurable.subtype_coe, which this PR deprecates)", "")]

    @pytest.mark.parametrize("step", [2, 3])
    def test_steps_2_and_3(self, d: Delta, step: int) -> None:
        s = at_step("45865-e9b576f", "2026-11-11", step)
        assert [it.name for _, it in s.warnings()] == [it.name for _, it in d.warnings()]


def sem_rows(label: str, side: str) -> dict[str, dict]:
    """A case study's `semhash` rows, by name."""
    return {r["n"]: r for r in map(json.loads, (CASES / label / f"{label}.{side}.sem.jsonl")
                                   .read_text().splitlines())}


def aux_statements(label: str, side: str) -> dict[str, list[str]]:
    """`proofAuxProbe.lean`'s output: each definition's auxiliary proofs' statements, with the
    `_proof_n` names taken out, so that a renumbering alone compares equal."""
    out: dict[str, list[str]] = {}
    for block in (CASES / label / f"{label}.{side}.proofaux.txt").read_text().split("== ")[1:]:
        head, *rest = block.split("\n", 1)
        aux = re.split(r"\n  (?=\S+\._proof_\d+ : )", "\n" + "".join(rest))[1:]
        out[head.split(":")[0]] = sorted(a.split(" : ", 1)[1] for a in aux)
    return out


RMK = "RealRMK.range_cut_partition"
PROFINITE_INSTANCES = {
    "ProfiniteGrp.instHasLimit", "ProfiniteAddGrp.instHasLimit",
    "ProfiniteGrp.instPreservesLimitsProfiniteForget₂ContinuousMonoidHomCarrierToTopTotally"
    "DisconnectedSpaceToProfiniteContinuousMap",
    "ProfiniteAddGrp.instPreservesLimitsProfiniteForget₂ContinuousAddMonoidHomCarrierToTop"
    "TotallyDisconnectedSpaceToProfiniteContinuousMap"}


class Test46072:
    """`chore: remove redundant 'by exact'`, at `51dc6ac6b4cf`: a `sed` over 146 modules, 179
    hunks, nearly all in proofs. The one change that is not style is `derivative_apply`'s
    `by exact rfl`, now `rfl`: Lean tags a theorem written `:= rfl` `@[defeq]`, so `dsimp`
    now uses it. Of the 6 proofs changed, `range_cut_partition`'s is real, and 5 cite a
    definition whose only change is in a proof field, which moves `semhash`'s `pi`
    (`46072/README.md`)."""

    @pytest.fixture(scope="class")
    def d(self) -> Delta:
        return delta("46072")

    def test_shape_and_counts(self, d: Delta) -> None:
        assert d.shape() == "attribute changes"
        assert {c: len(its) for c, its in d.items.items() if its} == {"attrs": 1, "proof": 6}
        assert d.warnings() == [] and names_diff(d) == (0, 0)
        assert headline(d) == "1 attribute change; 6 proofs changed."

    def test_derivative_apply_now_used_by_dsimp(self, d: Delta) -> None:
        """The same proof term, so `pf` is the same; the tag comes from the syntax `:= rfl`.
        It is the only `defeq` gained or lost, and a gain is listed, not flagged."""
        n = "LaurentSeries.derivative_apply"
        assert [(it.name, it.note, it.warn) for it in d.items["attrs"]] == [
            (n, "now used by `dsimp`", "")]
        assert (d.base[n]["a"], d.head[n]["a"]) == (["simp"], ["defeq", "simp"])
        assert sem_rows("46072", "base")[n]["pf"] == sem_rows("46072", "head")[n]["pf"]
        assert [m for m in d.base if m in d.head
                and ("defeq" in d.base[m]["a"]) != ("defeq" in d.head[m]["a"])] == [n]

    def test_one_proof_is_real_and_five_cite_a_definition(self, d: Delta) -> None:
        """`range_cut_partition` is a line the PR changed. The other five are not: their `pf`
        moved because a definition they cite has another `pi`, its `_proof_n` stating
        something else, while its `v`, which erases proofs, is the same."""
        assert names_in(d, "proof") == {RMK, "PerfectionMap.hom_ext", *PROFINITE_INSTANCES}
        sb, sh = sem_rows("46072", "base"), sem_rows("46072", "head")
        cited = {"PerfectionMap.lift", "ProfiniteGrp.limitCone", "ProfiniteGrp.limitConeIsLimit",
                 "ProfiniteAddGrp.limitCone", "ProfiniteAddGrp.limitConeIsLimit"}
        for n in cited:
            assert sb[n]["pi"] != sh[n]["pi"] and d.base[n]["v"] == d.head[n]["v"]
        for n in names_in(d, "proof"):
            assert sb[n]["st"] == sh[n]["st"] and sb[n]["pi"] == sh[n]["pi"]

    def test_semhash_moved_and_the_fingerprint_did_not(self, d: Delta) -> None:
        """44 names moved in `semhash`: `range_cut_partition`, and 43 from five definitions'
        auxiliary proofs. `t` and `v` moved for none. The comparator reads them as unchanged
        but for the 6 proofs whose `st` held, and the guard on `st` keeps 28 more out."""
        sb, sh = sem_rows("46072", "base"), sem_rows("46072", "head")
        moved = {k: {n for n in sb if sb[n][k] != sh[n][k]} for k in ("st", "pi", "pf")}
        assert {k: len(v) for k, v in moved.items()} == {"st": 31, "pi": 38, "pf": 43}
        every = set().union(*moved.values())
        assert len(every) == 44
        assert collections.Counter(d.base[n]["k"] for n in every) == {"thm": 35, "def": 9}
        assert not [n for n in every if (d.base[n]["t"], d.base[n].get("v"))
                    != (d.head[n]["t"], d.head[n].get("v"))]
        thms = {n for n in moved["pf"] if d.base[n]["k"] == "thm"}
        assert thms - moved["st"] == names_in(d, "proof")
        assert len(thms & moved["st"]) == 28

    def test_the_auxiliary_proofs(self) -> None:
        """The probe: the five definitions' `_proof_n` state other things at the head, and the
        control's are only renumbered."""
        b, h = aux_statements("46072", "base"), aux_statements("46072", "head")
        changed = {"DirectSum.congrLinearEquiv", "MeasurableEquiv.arrowCongr'",
                   "PerfectionMap.lift", "ProfiniteGrp.limitCone",
                   "modelWithCornersEuclideanHalfSpace"}
        assert b.keys() == h.keys() == changed | {"AddCircle.openPartialHomeomorphCoe"}
        assert {n for n in b if b[n] != h[n]} == changed
        assert any("Continuous fun x => ↑x j" in s for s in b["ProfiniteGrp.limitCone"])
        assert any("Continuous ((fun p => p j) ∘ Subtype.val)" in s
                   for s in h["ProfiniteGrp.limitCone"])

    @pytest.mark.parametrize("step", ["2a", "2b"])
    def test_steps_2a_and_2b(self, step: str) -> None:
        """No `semhash`, so no proofs: the one line is `derivative_apply`."""
        s = step_run(CASES / "46072" / "46072", "2026-11-16", step)
        assert {c: len(its) for c, its in s.items.items() if its} == {"attrs": 1}
        assert headline(s) == "1 attribute change."


def binders_read(s: str) -> tuple[list[str], str]:
    """A printed statement's binders and hypotheses, one per name and instance names dropped
    (`split_group`), an explicit binder `(h : p)` read as `p →`, since Lean prints a binder
    nothing refers to as an arrow; and its conclusion."""
    parts, rest = statement_parts(s)
    out = []
    for kind, text in parts:
        for b in (split_group(text) if kind in ("∀", "→") else [text + " →"]):
            m = re.fullmatch(r"\(([^\s:]+) : (.*)\)", b)
            out.append(m.group(2) + " →" if m else b)
    return out, rest


def removed_binders(b: str, h: str) -> list[str] | None:
    """What `b` loses to become `h`, if `h` is `b` less some binders or hypotheses with the
    same conclusion; else None."""
    (old, oc), (new, nc) = binders_read(b), binders_read(h)
    if oc != nc or len(new) >= len(old):
        return None
    k, gone = 0, []
    for x in old:
        if k < len(new) and new[k] == x:
            k += 1
        else:
            gone.append(x)
    return gone if k == len(new) else None


class Test45526:
    """`chore: remove straightforward redundant theorem hypotheses`, at `1cd672edbe28`, merged
    as `a2f96aabcf7`: 363 of its 364 statements are the old ones less some binders or
    hypotheses. The one that is not, `instHasTensorXTensorUnit_1`, now assumes `Additive` in
    place of `PreservesColimit (Functor.empty C)`. The three renames each drop a hypothesis,
    and their aliases state the new statements, so they are flagged (`45526/README.md`)."""

    REVIEWED_PROOFS = {"SimplexCategoryGenRel.mem_isAdmissible_iff",
                       "le_iff_norm_sqrt_mul_sqrt_inv"}

    @pytest.fixture(scope="class")
    def d(self) -> Delta:
        return delta("45526")

    def test_shape_and_counts(self, d: Delta) -> None:
        assert d.shape() == "mixed: statement changes + deprecations"
        assert {c: len(its) for c, its in d.items.items() if its} == {
            "statement": 364, "value": 44, "deprecated": 3, "proof": 67, "noise-stmt": 21,
            "aux": 6}
        assert headline(d) == ("364 statements changed; 44 definition bodies changed; "
                               "3 deprecations; 67 proofs changed.")

    def test_the_three_renames_are_flagged(self, d: Delta) -> None:
        """Each alias states the new lemma, which lacks a hypothesis the old name took: two
        drop `G.Adj s t`; the third drops `j < m + L.length`, which Lean prints into the
        binder notation `∀ j < m + L.length, …`, so the printed type reads otherwise."""
        renames = {it.name: it.note.split("→ ")[1].split(" ")[0] for it in d.items["deprecated"]}
        assert sorted(n for _, it in d.warnings() for n in [it.name]) == sorted(renames)
        assert {it.warn for _, it in d.warnings()} == {"statement under the old name changed"}
        G = "SimpleGraph.edge{}_replaceVertex"
        for old in (G.format("Set") + "_of_adj", G.format("Finset") + "_of_adj"):
            assert removed_binders(d.base[old]["s"], d.head[renames[old]]["s"]) == ["G.Adj s t →"]
        old = "SimplexCategoryGenRel.mem_isAdmissible_of_lt_and_eval_eq_eval_add_one"
        assert "∀ j < m + L.length," in flat(d.base[old]["s"])
        assert removed_binders(d.base[old]["s"], d.head[renames[old]]["s"]) is None

    def test_the_statements_only_lose_binders(self, d: Delta) -> None:
        stmts = names_in(d, "statement")
        gone = {n: removed_binders(d.base[n]["s"], d.head[n]["s"]) for n in stmts}
        assert [n for n, g in gone.items() if g is None] == [
            "HomologicalComplex.instHasTensorXTensorUnit_1"]
        lost = [g for g in gone.values() if g]
        assert collections.Counter(map(len, lost)) == {1: 310, 2: 38, 3: 2, 4: 13}
        kinds = collections.Counter("[" if x[0] == "[" else "{" if x[0] in "{⦃" else "explicit"
                                    for g in lost for x in g)
        assert kinds == {"[": 415, "{": 2, "explicit": 27}
        positional = [g for g in lost if any(x[0] not in "[{⦃" for x in g)]
        assert (len(positional), len(lost) - len(positional)) == (21, 342)
        assert collections.Counter(d.base[n]["k"] for n in stmts) == {"thm": 329, "def": 35}
        assert len({d.base[n]["m"] for n in stmts}) == 110

    def test_a_binder_that_loses_its_last_use_prints_as_an_arrow(self, d: Delta) -> None:
        n = "MeasureTheory.Martingale.stoppedValue_min_ae_eq_condExp"
        assert "∀ (hτ : MeasureTheory.IsStoppingTime ℱ τ)" in flat(d.base[n]["s"])
        assert "MeasureTheory.IsStoppingTime ℱ τ →" in flat(d.head[n]["s"])
        [g] = [removed_binders(d.base[n]["s"], d.head[n]["s"])]
        assert len(g) == 1 and g[0].startswith("[h_sf_min : MeasureTheory.SigmaFinite")

    def test_the_one_that_is_not_a_removal(self, d: Delta) -> None:
        """The file assumes `Additive` throughout; the section's `PreservesColimit` went, and
        the instance now takes the stronger `Additive` instead. Listed as a name, no diff."""
        n = "HomologicalComplex.instHasTensorXTensorUnit_1"
        b, h = flat(d.base[n]["s"]), flat(d.head[n]["s"])
        assert "PreservesColimit (CategoryTheory.Functor.empty C)" in b and "Additive" not in b
        assert "PreservesColimit" not in h and "((CategoryTheory.MonoidalCategory.curriedTensor C).obj X₁).Additive" in h
        md = render_markdown(d, headline(d), "1cd672edbe28")
        assert f"  * `{n}`\n  * " in md

    def test_bodies_and_proofs_are_the_adaptations(self, d: Delta) -> None:
        stmts, vals = names_in(d, "statement"), names_in(d, "value")
        assert len(vals & stmts) == 35 and len(vals - stmts) == 9
        assert self.REVIEWED_PROOFS <= names_in(d, "proof")
        assert {n.rsplit(".", 1)[1] for n in names_in(d, "aux")} == {"congr_simp"}

    def test_each_shown_diff_is_what_was_removed(self, d: Delta) -> None:
        n = "Finset.expect_pow"
        diff = line_diff(statement_lines(d.base[n]["s"]), statement_lines(d.head[n]["s"]))
        assert [ln for ln in diff if ln[0] in "-+"] == ["-       [SMulCommClass ℚ≥0 M M]"]

    @pytest.mark.parametrize("step", ["2a", "2b"])
    def test_steps_2a_and_2b(self, step: str) -> None:
        """Statements held back, and the first deprecation check where `te` differs waits for
        step 4, so no flag; and the headline says that statements were not compared, at 2b
        too, where 388 type hashes differ that only `s` can place."""
        s = step_run(CASES / "45526" / "45526", "2026-10-31", step)
        assert {c: len(its) for c, its in s.items.items() if its} == {"deprecated": 3, "aux": 6}
        assert s.warnings() == []
        assert headline(s) == ("3 declarations deprecated (3 renamed); nothing else changed "
                               "(statements and definition bodies are not compared).")


MT = "MeasureTheory."
SUBGAUSSIAN = "ProbabilityTheory.Kernel.HasSubgaussianMGF."
STRAY_ALIAS = MT + "mem_Lp_iff_eLpNorm_lt_top"
LP_LEMMA = MT + "Lp.mem_Lp_iff_eLpNorm_lt_top"
# The three deprecated aliases of #46064 whose targets state something else, and the targets.
ALIASED_ELSEWHERE_46064 = {
    LP_LEMMA: MT + "Lp.mem_Lp_iff_eLpNorm_lt_top_of_ne_zero",
    MT + "SimpleFunc.memLp_zero": MT + "SimpleFunc.memLp_iff",
    MT + "memLp_zero_iff_aestronglyMeasurable": MT + "memLp_zero_iff",
}
# #46064's statements that gain a hypothesis and make an explicit argument implicit.
MADE_IMPLICIT_46064 = {
    MT + "MemLp.norm_rpow_div": "q", MT + "MemLp.enorm_rpow_div": "q",
    MT + "MemLp.eNorm_rpow_div": "q", "SchwartzMap.coeFn_toLp": "p",
    "SchwartzMap.injective_toLp": "p",
}


class Test46064:
    """`chore: change the definition of MemLp to use the inhomogeneous norm`, at `b1a7aaf280d4`:
    `MemLp` now bounds `inhmgELpNorm`, which differs from `eLpNorm` only at `p = 0`. The 4
    items are real, and three of them no diff of names can show: a name reused for a new
    statement, and aliases whose targets state something else. A deprecated alias under a
    name that never existed, the first try at one of them, is listed as a new name already
    deprecated, and not flagged (`46064/README.md`)."""

    @pytest.fixture(scope="class")
    def d(self) -> Delta:
        return delta("46064")

    def test_shape_and_counts(self, d: Delta) -> None:
        assert d.shape() == ("mixed: statement changes + binder permutations + deprecations + "
                             "additions + docstring changes")
        assert {c: len(its) for c, its in d.items.items() if its} == {
            "statement": 37, "reordered": 2, "value": 3, "deprecated": 4, "added-deprecated": 1,
            "added": 58, "doc": 3, "mod-doc": 2, "proof": 50}
        assert headline(d) == (
            "37 statements changed; 2 statements with arguments reordered; 3 definition bodies "
            "changed; 4 deprecations; 1 new name already deprecated; 58 new declarations; 3 "
            "docstring changes; 2 module docstring changes; 50 proofs changed.")
        assert names_diff(d) == (62, 0)
        assert sorted(it.name for _, it in d.warnings()) == sorted(
            [SUBGAUSSIAN + "isFiniteMeasure", *ALIASED_ELSEWHERE_46064])

    def test_a_name_reused(self, d: Delta) -> None:
        """The old statement moved to `ae_isFiniteMeasure`, with the same type hash, and the
        name holds a new lemma; a diff of names sees only the new name."""
        old, new = SUBGAUSSIAN + "isFiniteMeasure", SUBGAUSSIAN + "ae_isFiniteMeasure"
        [it] = [it for _, it in d.warnings() if it.name == old]
        assert it.warn == f"now states something else; its old statement moved to {new}"
        assert new not in d.base and d.head[new]["t"] == d.base[old]["t"]
        assert "IsFiniteMeasure (ν.bind ⇑κ)" in flat(d.head[old]["s"])

    def test_aliases_to_other_statements(self, d: Delta) -> None:
        """Each old statement is false at `p = 0`, so no alias keeps it. The fourth deprecation
        keeps its statement and is not flagged."""
        deps = {it.name: it for it in d.items["deprecated"]}
        for old, target in ALIASED_ELSEWHERE_46064.items():
            assert deps[old].warn == "statement under the old name changed"
            assert deps[old].refs == [target]
            assert d.base[old]["t"] != d.head[target]["t"]
        clean = MT + "MemLp.of_le_mul'"
        assert deps[clean].warn == "" and deps[clean].refs == [MT + "MemLp.of_eNorm_le_mul"]
        assert d.base[clean]["t"] == d.head[MT + "MemLp.of_eNorm_le_mul"]["t"]
        assert "MeasureTheory.MemLp (⇑f) 0 μ" in flat(d.base[MT + "SimpleFunc.memLp_zero"]["s"])

    def test_the_stray_alias(self, d: Delta) -> None:
        """Written one namespace above the lemma it was meant for, under a name the base never
        had, and pointing at a `MemLp` lemma: the one new name already deprecated, listed and
        not flagged. Its note names the `Lp` lemma, deprecated here too, which differs from it
        only in namespace (`namespace_slips`)."""
        assert STRAY_ALIAS not in d.base and LP_LEMMA in d.base
        [it] = d.items["added-deprecated"]
        assert it.name == STRAY_ALIAS
        assert it.note == (f"alias → {MT}memLp_iff_eLpNorm_of_ne_zero; {LP_LEMMA}, deprecated "
                           "here too, differs from it only in namespace")
        assert it.refs == [MT + "memLp_iff_eLpNorm_of_ne_zero", LP_LEMMA]
        assert it.warn == ""
        assert not any(STRAY_ALIAS in it.warn for _, it in d.warnings())

    def test_statements_by_kind(self, d: Delta) -> None:
        """19 only drop `p ≠ 0`; 8 gain a hypothesis, 2 of them past a `⨆ n, …` that
        `statement_parts` does not read; 5 gain hypotheses and make an argument implicit; 4
        follow the new definitions; and one name is reused."""
        stmts = names_in(d, "statement")
        lost = {n: removed_binders(d.base[n]["s"], d.head[n]["s"]) for n in stmts}
        gained = {n: removed_binders(d.head[n]["s"], d.base[n]["s"]) for n in stmts}
        only_lost = {n for n, g in lost.items() if g}
        assert len(only_lost) == 19 and {tuple(lost[n]) for n in only_lost} == {("p ≠ 0 →",)}
        assert {n: g for n, g in gained.items() if g} == {
            MT + "UniformIntegrable.memLp": ["p ≠ 0 →"],
            MT + "UniformIntegrable.memLp_of_ae_tendsto": ["p ≠ 0 →"],
            MT + "UniformIntegrable.memLp_of_tendstoInMeasure": ["p ≠ 0 →"],
            "SchwartzMap.memLp": ["p ≠ 0 →"], "SchwartzMap.norm_toLp": ["p ≠ 0 →"],
            MT + "memLp_id_of_self_sub_integral": ["[BorelSpace E]"]}
        for n in (MT + "Filtration.memLp_limitProcess_of_eLpNorm_bdd",
                  MT + "Submartingale.memLp_limitProcess"):
            b, h = flat(d.base[n]["s"]), flat(d.head[n]["s"])
            assert "⨆ n," in b and h == b.replace("< ⊤ → MeasureTheory.MemLp", "< ⊤ → p ≠ 0 → "
                                                  "MeasureTheory.MemLp")
        for n, x in MADE_IMPLICIT_46064.items():
            assert f"({x} : ENNReal)" in d.base[n]["s"] and f"{{{x} : ENNReal}}" in d.head[n]["s"]
        unread = stmts - only_lost - {n for n, g in gained.items() if g}
        assert len(unread) == 12 and set(MADE_IMPLICIT_46064) < unread

    def test_the_comment_diffs_ten_statements(self) -> None:
        """Six of the ten diffs go to statements that only drop `p ≠ 0`; the three `rpow_div`
        lemmas, which make `q` implicit, are names only."""
        md = (CASES / "46064" / "46064.md").read_text()
        section = md.split("statements changed under the same name (37)")[1].split("</details>")[0]
        assert section.count("```diff") == 10
        for x in ("norm", "enorm", "eNorm"):
            item = section.split(f"`MeasureTheory.MemLp.{x}_rpow_div`")[1].split("\n  * ")[0]
            assert "```diff" not in item

    def test_definitions_and_what_mentions_them(self, d: Delta) -> None:
        """`semhash` moved for `MemLp`, `Lp` and, through `L1`, the Bochner integral, and so for
        1,245 declarations whose type hash did not move. The report lists the definitions."""
        assert names_in(d, "value") == {MT + "MemLp", MT + "Lp", "SchwartzMap.toLp"}
        sb, sh = sem_rows("46064", "base"), sem_rows("46064", "head")
        for n in (MT + "MemLp", MT + "Lp", MT + "integral"):
            assert sb[n]["pi"] != sh[n]["pi"]
        moved = {n for n in sb if n in sh and n in d.base and n in d.head
                 and d.base[n]["t"] == d.head[n]["t"] and sb[n]["st"] != sh[n]["st"]}
        assert len(moved) == 1245
        assert not moved & (names_in(d, "statement") | names_in(d, "proof"))

    def test_proofs_through_memLp(self, d: Delta) -> None:
        """Untouched `Integrable` lemmas proved by `rw [← memLp_one_iff_integrable]`: their
        statements hold, and their proofs cite a lemma whose hash moved."""
        sb, sh = sem_rows("46064", "base"), sem_rows("46064", "head")
        assert sb[MT + "memLp_one_iff_integrable"]["st"] != sh[MT + "memLp_one_iff_integrable"]["st"]
        for n in ("abs", "inf", "sup", "re", "im", "ofReal"):
            n = f"{MT}Integrable.{n}"
            assert n in names_in(d, "proof") and sb[n]["st"] == sh[n]["st"]

    @pytest.mark.parametrize("step", ["2a", "2b"])
    def test_steps_2a_and_2b(self, step: str) -> None:
        """2b keeps the reused name, whose old statement another name has with the same `t`;
        the three aliases wait for step 4, since `te` differs. 2a flags nothing."""
        s = step_run(CASES / "46064" / "46064", "2026-11-18", step)
        flags = [it.name for _, it in s.warnings()]
        assert flags == ([SUBGAUSSIAN + "isFiniteMeasure"] if step == "2b" else [])
        assert headline(s) == {
            "2b": "1 statement changed; 4 deprecations; 1 new name already deprecated; 58 new "
                  "declarations; 3 docstring changes; 2 module docstring changes.",
            "2a": "4 deprecations; 1 new name already deprecated; 59 new declarations; 3 "
                  "docstring changes; 2 module docstring changes."}[step]


class Test46064At4293ee9:
    """#46064 at `4293ee932f7d`, "add deprecations", the commit before the head. Its one item
    the head does not have is real: `Lp.mem_Lp_iff_eLpNorm_lt_top` removed without an alias,
    which CI's names diff showed and the next commit fixed. The same commit wrote the stray
    alias meant for it, which the removal's warning now names (`46064-4293ee9/README.md`)."""

    @pytest.fixture(scope="class")
    def d(self) -> Delta:
        return delta("46064-4293ee9")

    def test_shape_and_counts(self, d: Delta) -> None:
        assert d.shape() == ("mixed: removals + statement changes + binder permutations + "
                             "deprecations + additions + docstring changes")
        assert {c: len(its) for c, its in d.items.items() if its} == {
            "removed": 1, "statement": 37, "reordered": 2, "value": 3, "deprecated": 3,
            "added-deprecated": 1, "added": 59, "doc": 3, "mod-doc": 2, "proof": 50}
        assert names_diff(d) == (62, 1)

    def test_the_removal_and_its_stray_alias(self, d: Delta) -> None:
        """The two differ only in namespace, and nothing else ties them: the removal's warning
        asks, and the alias keeps a plain note."""
        flags = {it.name: it.warn for _, it in d.warnings()}
        assert flags[LP_LEMMA] == (f"removed without a deprecation; {STRAY_ALIAS}, new and "
                                   "already deprecated, differs from it only in namespace: was "
                                   "that meant to be this name?")
        assert len(flags) == 4 and set(flags) - {LP_LEMMA} == (
            {SUBGAUSSIAN + "isFiniteMeasure"} | set(ALIASED_ELSEWHERE_46064) - {LP_LEMMA})
        [it] = d.items["added-deprecated"]
        assert (it.name, it.note) == (STRAY_ALIAS, f"alias → {MT}memLp_iff_eLpNorm_of_ne_zero")
        assert LP_LEMMA.rsplit(".", 1)[1] == STRAY_ALIAS.rsplit(".", 1)[1]
        [removal] = d.items["removed"]
        assert removal.refs == [STRAY_ALIAS]

    @pytest.mark.parametrize("step", ["2a", "2b"])
    def test_steps_2a_and_2b(self, step: str) -> None:
        s = step_run(CASES / "46064-4293ee9" / "46064-4293ee9", "2026-11-18", step)
        flags = {it.name: it.warn for _, it in s.warnings()}
        gone = {"2a": "removed or renamed", "2b": "removed"}[step]
        assert flags[LP_LEMMA] == (f"{gone} without a deprecation; {STRAY_ALIAS}, new and "
                                   "already deprecated, differs from it only in namespace: was "
                                   "that meant to be this name?")
        assert set(flags) == {LP_LEMMA} | ({SUBGAUSSIAN + "isFiniteMeasure"} if step == "2b"
                                           else set())


class Test46064Translated:
    """Commit `f1ae59aa`, made for the purpose on #46064's head: no recording had a translated
    alias under a name that never existed. `Units.coe_mapEquiv` is renamed to `val_mapEquiv`
    and its alias tagged `to_additive`, which makes `AddUnits.coe_mapEquiv`; and
    `Units.mapEquiv_symm` is removed and its alias, also tagged, written under `IsUnit`, which
    makes `IsAddUnit.mapEquiv_symm` too. Each generated alias has the last component of a name
    this PR removes or deprecates, and the pairing by last component skips it
    (`46064-translated/README.md`)."""

    REMOVED, RENAMED = "Units.mapEquiv_symm", "Units.coe_mapEquiv"
    STRAY, STRAY_COPY, COPY = ("IsUnit.mapEquiv_symm", "IsAddUnit.mapEquiv_symm",
                               "AddUnits.coe_mapEquiv")

    @pytest.fixture(scope="class")
    def d(self) -> Delta:
        return delta("46064-translated")

    def test_shape_and_counts(self, d: Delta) -> None:
        assert d.shape() == "mixed: removals + deprecations + additions"
        assert {c: len(its) for c, its in d.items.items() if its} == {
            "removed": 1, "deprecated": 1, "added-deprecated": 3, "added": 3}
        assert headline(d) == ("1 removal without deprecation; 1 deprecation; 3 new names "
                               "already deprecated; 3 new declarations.")
        assert names_diff(d) == (8, 1)

    def test_generated_aliases_are_skipped(self, d: Delta) -> None:
        """Both copies read as generated, and neither is paired: the removal names the alias
        written by hand, and `AddUnits.coe_mapEquiv` is not noted beside its own source."""
        assert d.head[self.STRAY_COPY]["g"] and d.head[self.COPY]["g"]
        assert not d.head[self.STRAY]["g"]
        flags = {it.name: it.warn for _, it in d.warnings()}
        assert flags == {self.REMOVED: (
            f"removed without a deprecation; {self.STRAY}, new and already deprecated, "
            "differs from it only in namespace: was that meant to be this name?")}
        notes = {it.name: it.note for it in d.items["added-deprecated"]}
        assert notes == {
            self.COPY: f"alias → AddUnits.val_mapEquiv; generated from {self.RENAMED}",
            self.STRAY_COPY: f"alias → AddUnits.mapEquiv_symm_apply; generated from {self.STRAY}",
            self.STRAY: "alias → Units.mapEquiv_symm_apply"}

    def test_without_g_each_copy_pairs(self) -> None:
        """What the skip prevents, with `g` taken out of the head's rows: the removal asks about
        the copy, which sorts before the alias it was made from, and the copy of the renamed
        name's alias is noted beside its own source."""
        files = paths(CASES / "46064-translated" / "46064-translated")
        base, bmods = load(files["base"])
        head, hmods = load(files["head"])
        for r in head.values():
            r.pop("g", None)
        d = compare(base, head, bmods, hmods, parse_date("2026-11-18"))
        [removal] = d.items["removed"]
        assert removal.refs == [self.STRAY_COPY]
        notes = {it.name: it.note for it in d.items["added-deprecated"]}
        assert notes[self.COPY] == (f"alias → AddUnits.val_mapEquiv; {self.RENAMED}, deprecated "
                                    "here too, differs from it only in namespace")

    @pytest.mark.parametrize("step", ["2a", "2b"])
    def test_steps_2a_and_2b(self, step: str) -> None:
        s = step_run(CASES / "46064-translated" / "46064-translated", "2026-11-18", step)
        flags = {it.name: it.warn for _, it in s.warnings()}
        gone = {"2a": "removed or renamed", "2b": "removed"}[step]
        assert flags == {self.REMOVED: (
            f"{gone} without a deprecation; {self.STRAY}, new and already deprecated, differs "
            "from it only in namespace: was that meant to be this name?")}
        assert {c: len(its) for c, its in s.items.items() if its} == {
            "removed": 1, "deprecated": 1, "added-deprecated": 3, "added": 3}


# The three `simps!` definitions of #46167 that now generate `_obj` only; each name is the
# lemmas' common prefix, `_map` and `_obj` to add.
SIMPS_46167 = ("CategoryTheory.Mon.EquivLaxMonoidalFunctorPUnit.monToLaxMonoidalObj",
               "CategoryTheory.AddMon.EquivLaxMonoidalFunctorPUnit.addMonToLaxMonoidalObj",
               "CategoryTheory.CommMon.EquivLaxBraidedFunctorPUnit.commMonToLaxBraidedObj")
MOVED_TO_CORE_46167 = ("Ordering.dthen", "Ordering.dthen_eq_then")


class Test46167:
    """`chore: bump toolchain to v4.37.0-rc1`, at `093debd93f2e`, merged as `31ce06eaadf`: the
    first toolchain bump recorded, each side dumped by its own Lean, without `semhash`. Of the
    5 flags, 3 are real, `@[simp]` `_map` lemmas no longer generated since `@[simps!]` became
    `@[simps! obj]`. The other 2 moved into Lean core, which no dump of `Mathlib` sees. The
    three `_obj` lemmas "made hand-written" are still generated: `g` reads a `simps` lemma made
    from a projection list as hand-written (`46167/README.md`)."""

    @pytest.fixture(scope="class")
    def d(self) -> Delta:
        return delta("46167")

    def test_shape_and_counts(self, d: Delta) -> None:
        assert d.shape() == "mixed: removals + statement changes + deprecations + additions"
        assert {c: len(its) for c, its in d.items.items() if its} == {
            "removed": 5, "value": 1, "undedup": 3, "deprecated": 2, "added": 2, "aux": 53}
        assert headline(d) == ("5 removals without deprecation; 1 definition body changed; 3 "
                               "generated declarations made hand-written; 2 deprecations; 2 new "
                               "declarations.")
        flagged = [*(n + "_map" for n in SIMPS_46167), *MOVED_TO_CORE_46167]
        assert {it.name: it.warn for _, it in d.warnings()} == {
            n: "removed without a deprecation" for n in flagged}

    def test_dropped_simps_lemmas(self, d: Delta) -> None:
        """The 3 real flags: each `_map` lemma was generated and `@[simp]`, and only its `_obj`
        sibling is left."""
        for n in SIMPS_46167:
            r = d.base[n + "_map"]
            assert (r["k"], r["a"], r["g"]) == ("thm", ["simp"], True), n
            assert n + "_map" not in d.head and n + "_obj" in d.head, n

    def test_moved_into_core(self, d: Delta) -> None:
        """Not removals: v4.37.0-rc1 has both names, and core's `dthen_eq_then` takes `{o₁ o₂}`
        where Mathlib's took them explicitly. Core is not dumped, so the report says "removed"
        and nothing about the binders (`PLAN.md`, *Backlog, by feature*)."""
        assert {n: d.base[n]["m"] for n in MOVED_TO_CORE_46167} == {
            "Ordering.dthen": "Mathlib.Data.Ordering.Basic",
            "Ordering.dthen_eq_then": "Mathlib.Data.Ordering.Lemmas"}
        assert not set(MOVED_TO_CORE_46167) & set(d.head)
        assert flat(d.base["Ordering.dthen_eq_then"]["s"]) == (
            "∀ (o₁ o₂ : Ordering), (o₁.dthen fun x => o₂) = o₁.then o₂")
        assert all(it.refs == [] for it in d.items["removed"])

    def test_simps_with_a_projection_list_reads_as_hand_written(self, d: Delta) -> None:
        """The same edit turns `g` off for the `_obj` lemmas, which are still generated: an
        explicit list gives each lemma the projection's identifier as its selection range.
        Nothing else about them changed (`46167/README.md`, *`simps` with a list of
        projections*)."""
        assert names_in(d, "undedup") == {n + "_obj" for n in SIMPS_46167}
        for n in names_in(d, "undedup"):
            assert (d.base[n]["g"], d.head[n]["g"]) == (True, False), n
            assert {k: v for k, v in d.base[n].items() if k not in ("g", "l")} == \
                   {k: v for k, v in d.head[n].items() if k not in ("g", "l")}, n

    def test_mkSol_is_the_new_Leans_term(self, d: Delta) -> None:
        """The same source, elaborated to another term by v4.37.0-rc1. Of the rows on both
        sides, it is the one whose `v` moved, and no `t` moved."""
        n = "LinearRecurrence.mkSol"
        assert names_in(d, "value") == {n}
        assert d.base[n]["t"] == d.head[n]["t"] and d.base[n]["v"] != d.head[n]["v"]
        both = d.base.keys() & d.head.keys()
        assert len(both) == 9
        assert [m for m in both if d.base[m]["t"] != d.head[m]["t"]] == []
        assert [m for m in both if d.base[m].get("v") != d.head[m].get("v")] == [n]

    def test_deprecations_already_in_force(self, d: Delta) -> None:
        """Old deprecations, newly on these declarations: `elabClean`'s syntax had one, and
        `#count_heartbeats` had `deprecated_syntax`, which is not the attribute."""
        assert {it.name: (it.note, it.warn) for it in d.items["deprecated"]} == {
            "Mathlib.Linter.CountHeartbeats.countHeartbeats": (
                "no replacement: use `#count_heartbeats in` or `set_option trace.profiler true` "
                "with `set_option trace.profiler.useHeartbeats true`; `since` is 112 days "
                "before the PR", ""),
            "Mathlib.Tactic.elabClean": (
                "no replacement: `clean%` is not used/needed anymore; `since` is 77 days before "
                "the PR", "")}
        for n in names_in(d, "deprecated"):
            assert "dep" not in d.base[n] and d.head[n]["dep"]["to"] is None, n
        assert names_in(d, "added") == {"CategoryTheory.IsIso.hom_inv_id_map_apply",
                                        "CategoryTheory.IsIso.inv_hom_id_map_apply"}

    def test_auxiliary_declarations_and_the_comments_counts(self, d: Delta) -> None:
        """53 realised on demand, 52 added and `Turing.TM1.SupportsStmt.eq_def` removed, not
        counted in the headline. The comment's "+54" and "−6" are the raw name sets, these
        included."""
        aux = collections.Counter(it.note for it in d.items["aux"])
        assert aux == {"added": 52, "removed": 1}
        assert [it.name for it in d.items["aux"] if it.note == "removed"] == [
            "Turing.TM1.SupportsStmt.eq_def"]
        assert names_diff(d) == (2 + 52, 5 + 1)
        md = (CASES / "46167" / "46167.md").read_text()
        assert "* **+54** new declarations" in md and "* **−6** removed declarations" in md

    @pytest.mark.parametrize("step", ["2a", "2b"])
    def test_steps_2a_and_2b(self, step: str) -> None:
        """The same 5 flags; `v` is held back, so `mkSol` is not listed."""
        s = step_run(CASES / "46167" / "46167", "2026-11-19", step)
        gone = {"2a": "removed or renamed", "2b": "removed"}[step]
        flagged = [*(n + "_map" for n in SIMPS_46167), *MOVED_TO_CORE_46167]
        assert {it.name: it.warn for _, it in s.warnings()} == {
            n: f"{gone} without a deprecation" for n in flagged}
        assert headline(s) == {
            "2b": "5 removals without deprecation; 3 generated declarations made hand-written; "
                  "2 deprecations; 2 new declarations.",
            "2a": "5 removals or renames without deprecation; 3 generated declarations made "
                  "hand-written; 2 deprecations; 2 new declarations."}[step]


# #46196's five statements whose `.1` became a `.val` that resolves to another coercion: the
# first three to `PNat.val`, the last two to `NumberField.RingOfIntegers.val`, read from the
# source, since the dump does not record which.
COERCIONS_SWAPPED_46196 = {
    "divisorsAntidiagonalFactors_eq", "sigmaAntidiagonalEquivProd_symm_apply_fst",
    "sigmaAntidiagonalEquivProd_symm_apply_snd", "IsPrimitiveRoot.coe_toInteger",
    "NumberField.house.exists_ne_zero_int_vec_house_le",
}
AESOP_PROOFS_46196 = {"Finset.Icc_map_sectR", "Finset.Ioo_map_sectL", "Finset.uIcc_map_sectR"}


class Test46196:
    """`chore: do not exempt Subtype or Fin from the numeric projections linter`, at
    `a055f0b5e13f`, merged as `4dbecbe2ebe`: a sweep of `.1` → `.val` over 1,370 modules,
    which should change no term. Nothing is flagged. The report finds the 6 declarations where
    it did: on `ℕ+` and `𝓞 K`, `.val` is `PNat.val` or `RingOfIntegers.val`, not `Subtype.val`.
    Both print `↑`, so 5 statements are T2s, worded as instance paths though they are
    coercions swapped (`46196/README.md`)."""

    @pytest.fixture(scope="class")
    def d(self) -> Delta:
        return delta("46196")

    def test_shape_and_counts(self, d: Delta) -> None:
        assert d.shape() == "statement changes"
        assert {c: len(its) for c, its in d.items.items() if its} == {
            "value": 1, "proof": 4, "noise-stmt": 5}
        assert headline(d) == "1 definition body changed; 4 proofs changed."
        assert d.warnings() == [] and names_diff(d) == (0, 0)

    def test_coercions_swapped_read_as_instance_paths(self, d: Delta) -> None:
        """Each prints the same, `↑`, with another type hash: T2. The note names an instance
        path, which these are not; the olean checker's `inst` flag tells the two apart
        (`HISTORY.md`, *Dropped with the dump*)."""
        its = {it.name: it for it in d.items["noise-stmt"]}
        assert its.keys() == COERCIONS_SWAPPED_46196
        assert {n for n, _ in d.tiers["T2"]} == COERCIONS_SWAPPED_46196
        for n, it in its.items():
            b, h = d.base[n], d.head[n]
            assert (it.tier, it.note) == ("T2", "pretty-prints identically (instance-path "
                                                "difference)"), n
            assert b["k"] == "thm" and "↑" in b["s"], n
            assert b["s"] == h["s"] and b["t"] != h["t"] and b["te"] != h["te"], n

    def test_instReprPNat_is_the_same_swap(self, d: Delta) -> None:
        """`reprPrec n.1` → `reprPrec n.val`: the one definition whose term changed."""
        assert names_in(d, "value") == {"instReprPNat"}
        r, s = d.base["instReprPNat"], d.head["instReprPNat"]
        assert r["t"] == s["t"] and r["v"] != s["v"]

    def test_proofs(self, d: Delta) -> None:
        """One proof is touched, `inertiaDeg_eq_of_not_dvd`, the effect of `coe_toInteger`'s
        new statement. The other three are `aesop` proofs no line touched. All four kept `st`
        and `pi`; only `pf` moved."""
        touched = "IsCyclotomicExtension.Rat.inertiaDeg_eq_of_not_dvd"
        assert names_in(d, "proof") == AESOP_PROOFS_46196 | {touched}
        assert {d.base[n]["m"] for n in AESOP_PROOFS_46196} == {
            "Mathlib.Order.Interval.Finset.Basic"}
        sb, sh = sem_rows("46196", "base"), sem_rows("46196", "head")
        for n in names_in(d, "proof"):
            assert (sb[n]["st"], sb[n]["pi"]) == (sh[n]["st"], sh[n]["pi"]), n
            assert sb[n]["pf"] != sh[n]["pf"], n

    def test_semhash_moved_where_the_fingerprint_held(self, d: Delta) -> None:
        """10 `pi`s moved. Four of them, `termination_by n.val` in `PNat.strongInductionOn`
        and what is built on it, and the linter's `allowsNumericProj`, which calls the private
        declaration the PR changed, kept `t` and `v`, so they are rightly not listed."""
        sb, sh = sem_rows("46196", "base"), sem_rows("46196", "head")
        moved = {n for n in sb if sb[n]["pi"] != sh[n]["pi"]}
        assert len(moved) == 10
        held = {n for n in moved if (d.base[n]["t"], d.base[n].get("v"))
                == (d.head[n]["t"], d.head[n].get("v"))}
        assert held == {"PNat.strongInductionOn", "PNat.caseStrongInductionOn",
                        "PNat.strongInductionOn.eq_def", "Mathlib.Linter.allowsNumericProj"}
        listed = {it.name for its in d.items.values() for it in its}
        assert not held & listed

    @pytest.mark.parametrize("step", ["2a", "2b"])
    def test_steps_2a_and_2b(self, step: str) -> None:
        """No API change: 2b has `t` but does not report a statement whose `te` differs, and
        neither step compares `v`."""
        s = step_run(CASES / "46196" / "46196", "2026-11-19", step)
        assert {c: len(its) for c, its in s.items.items() if its} == {}
        assert headline(s) == ("No declaration, attribute or docstring changed (statements, "
                               "definition bodies and theorem proofs are not compared).")


# `@[simps!]` lemmas of `Equiv.finsuppUnique` and `AddEquiv.finsuppUnique`, both deprecated.
SIMPS_UNDEPRECATED_46828 = {
    f"{t}.finsuppUnique_{s}" for t in ("Equiv", "AddEquiv")
    for s in ("apply", "symm_apply_apply", "symm_apply_support_val")}


class Test46828:
    """`chore: delete deprecated declarations to May 2026`, at `362a38243d37`, open: 518
    declarations deleted from 156 modules. 510 were deprecated, all in May 2026. The 8 flagged
    were not: two `@[simp]` lemmas of a deprecated definition, which the PR's description
    names, and 6 lemmas that `@[simps!]` made for two deprecated equivalences, which never
    carried `deprecated`. The two definition bodies changed are noise: `unreachable!` writes
    its source line into the body, and the PR deleted 4 lines above them
    (`46828/README.md`)."""

    @pytest.fixture(scope="class")
    def d(self) -> Delta:
        return delta("46828")

    def test_shape_and_counts(self, d: Delta) -> None:
        assert d.shape() == ("mixed: removals + statement changes + deprecation removal + "
                             "docstring changes")
        assert {c: len(its) for c, its in d.items.items() if its} == {
            "removed": 8, "value": 2, "dep-removed": 510, "mod-doc": 4, "aux": 1}
        assert headline(d) == ("8 removals without deprecation; 2 definition bodies changed; "
                               "510 deprecated declarations removed; 4 module docstring "
                               "changes.")
        assert names_diff(d) == (0, 519)

    def test_the_eight_never_deprecated(self, d: Delta) -> None:
        """Each is flagged. The simps lemmas' sources were deprecated, and so was the
        definition the two `@[simp]` lemmas are about; the lemmas were not."""
        affine = {"AffineEquiv.coe_toHomeomorphOfFiniteDimensional",
                  "AffineEquiv.coe_toHomeomorphOfFiniteDimensional_symm"}
        assert names_in(d, "removed") == SIMPS_UNDEPRECATED_46828 | affine
        assert {it.name for _, it in d.warnings()} == SIMPS_UNDEPRECATED_46828 | affine
        for n in names_in(d, "removed"):
            assert "dep" not in d.base[n] and n not in d.head, n
        for src in ("Equiv.finsuppUnique", "AddEquiv.finsuppUnique",
                    "AffineEquiv.toHomeomorphOfFiniteDimensional"):
            assert d.base[src]["dep"]["since"].startswith("2026-05") and src not in d.head

    def test_every_other_removal_deprecated_in_may(self, d: Delta) -> None:
        assert {it.since[:7] for it in d.items["dep-removed"]} == {"2026-05"}

    def test_two_bodies_moved_only_their_line(self, d: Delta) -> None:
        """`proveLE` and `proveLT` are untouched, 4 lines lower. `unreachable!`'s panic message
        holds its line, so `v` and `pi` move while `t` and `st` hold. With the line numbers
        zeroed, both bodies are the same term (`46828/README.md`)."""
        assert names_in(d, "value") == {"Mathlib.Tactic.Ring.proveLE",
                                        "Mathlib.Tactic.Ring.proveLT"}
        sb, sh = sem_rows("46828", "base"), sem_rows("46828", "head")
        for n in names_in(d, "value"):
            b, h = d.base[n], d.head[n]
            assert b["l"] - h["l"] == 4, n
            assert b["t"] == h["t"] and b["v"] != h["v"], n
            assert sb[n]["st"] == sh[n]["st"] and sb[n]["pi"] != sh[n]["pi"], n

    def test_docstrings_and_aux(self, d: Delta) -> None:
        """The PR deletes the section headers of 4 modules' deleted blocks, and
        `PMF.bernoulli`, so `simp`'s congruence lemma for it is gone too."""
        assert names_in(d, "mod-doc") == {
            "Mathlib.Algebra.Group.Action.End", "Mathlib.Algebra.Group.End",
            "Mathlib.Computability.Encoding", "Mathlib.LinearAlgebra.Projection"}
        assert names_in(d, "aux") == {"PMF.bernoulli.congr_simp"}

    def test_the_lean_tool_removes_the_same(self, d: Delta) -> None:
        """`apidiff run`'s delta, names only, removes the same 518, 11 of them folded, with
        the same `congr_simp`."""
        tool = json.loads((CASES / "46828" / "tool.delta.json").read_text())
        by = collections.defaultdict(set)
        for it in tool["items"]:
            by[it["cls"]].add(it["name"])
        assert by["removed"] == names_in(d, "removed") | names_in(d, "dep-removed")
        assert by["aux"] == names_in(d, "aux")
        assert sum(1 for it in tool["items"] if it.get("under")) == 11
        assert tool["counts"] == {"base": 368057, "head": 367538, "removed": 519, "added": 0}

    @pytest.mark.parametrize("step", ["2a", "2b"])
    def test_steps_2a_and_2b(self, step: str) -> None:
        """Both flag the 8, and neither compares `v`, so the line noise does not arise."""
        s = step_run(CASES / "46828" / "46828", "2026-12-01", step)
        assert {c: len(its) for c, its in s.items.items() if its} == {
            "removed": 8, "dep-removed": 510, "mod-doc": 4, "aux": 1}
        assert names_in(s, "removed") == names_in(delta("46828"), "removed")


# The head's lines that #46853 adds, by file (`git diff -U0 22acaf0314ab 769b99907daf`).
ADDED_46853 = {
    "Mathlib.Analysis.Calculus.Deriv.Basic": [
        (247, 248), (250, 250), (252, 255), (259, 260), (262, 263), (265, 269), (271, 273),
        (275, 276), (278, 281), (283, 288), (290, 291), (293, 293), (336, 336), (404, 405),
        (407, 408), (410, 411), (413, 416), (418, 419), (421, 422), (424, 425), (427, 428),
        (430, 432), (434, 436), (438, 447), (467, 469), (471, 471), (473, 474), (476, 480),
        (482, 485), (487, 490), (492, 495), (497, 497), (499, 502), (504, 506), (508, 547)],
    "Mathlib.Analysis.Calculus.Deriv.Linear": [(43, 43), (58, 59), (74, 74), (89, 90)],
}
NORMED_46853 = {"[NormedAddCommGroup F]", "[NormedSpace 𝕜 F]"}
TVS_46853 = {"[AddCommGroup F]", "[Module 𝕜 F]", "[TopologicalSpace F]"}


def in_diff_46853(row: dict) -> bool:
    """Whether #46853's diff adds the declaration's own line, where the comment links."""
    return any(a <= row["l"] <= b for a, b in ADDED_46853.get(row["m"], []))


class Test46853:
    """`chore(Analysis/Calculus): generalize derivatives of linear maps to TVS`, at
    `769b99907daf`, open, from a fork: no name added or removed, which is all CI's diff says.
    67 statements changed, each the old one with `[NormedAddCommGroup F] [NormedSpace 𝕜 F]`
    replaced by weaker classes, the conclusion and explicit arguments as they were. The PR
    moves `end TVS` 218 lines down, so 48 of the 67 changed with no line of the diff on them
    (`46853/README.md`)."""

    @pytest.fixture(scope="class")
    def d(self) -> Delta:
        return delta("46853")

    def test_shape_and_counts(self, d: Delta) -> None:
        assert d.shape() == "mixed: statement changes + binder permutations"
        assert {c: len(its) for c, its in d.items.items() if its} == {
            "statement": 67, "reordered": 1, "proof": 10}
        assert headline(d) == ("67 statements changed; 1 statement with arguments reordered; "
                               "10 proofs changed.")
        assert d.warnings() == []
        assert names_diff(d) == (0, 0)

    def test_every_statement_is_generalised(self, d: Delta) -> None:
        """Same conclusion, same binders but instances, explicit ones in the same order; the
        normed instances go and only weaker ones come. By tier: none beyond a TVS, then
        `ContinuousSMul`, then `ContinuousAdd` and `T2Space`; in `Linear`, the
        `ContinuousLinearMap` lemmas on a TVS, the `LinearMap` ones on a seminormed group."""
        tiers = collections.Counter()
        for n in names_in(d, "statement"):
            (old, oc), (new, nc) = binders_read(d.base[n]["s"]), binders_read(d.head[n]["s"])
            assert oc == nc, n
            ox, nx = [b for b in old if b[0] != "["], [b for b in new if b[0] != "["]
            assert sorted(ox) == sorted(nx), n
            assert [b for b in ox if b[0] not in "{⦃"] == [b for b in nx if b[0] not in "{⦃"], n
            gone = {b for b in old if b[0] == "["} - set(new)
            came = {b for b in new if b[0] == "["} - set(old)
            assert gone == NORMED_46853, n
            tiers[d.head[n]["m"].rsplit(".", 1)[1], " ".join(sorted(came - TVS_46853))] += 1
        assert tiers == {
            ("Basic", ""): 11,
            ("Basic", "[ContinuousSMul 𝕜 F]"): 35,
            ("Basic", "[ContinuousAdd F] [ContinuousSMul 𝕜 F] [T2Space F]"): 9,
            ("Linear", "[ContinuousSMul 𝕜 F]"): 4,
            ("Linear", "[ContinuousAdd F] [ContinuousSMul 𝕜 F] [T2Space F]"): 2,
            ("Linear", "[IsBoundedSMul 𝕜 F] [SeminormedAddCommGroup F]"): 4,
            ("Linear", "[IsBoundedSMul 𝕜 F] [SeminormedAddCommGroup F] [T2Space F]"): 2}

    def test_none_is_the_old_less_some_binders(self, d: Delta) -> None:
        """A class for hypotheses removed (from #45526; `PLAN.md`, step 7) would take none of them:
        each replaces instances rather than dropping them."""
        assert all(removed_binders(d.base[n]["s"], d.head[n]["s"]) is None
                   for n in names_in(d, "statement"))

    def test_the_moved_section_end(self, d: Delta) -> None:
        """`end TVS` moved from line 253 to 471: every changed statement in `Basic` is inside
        the section on the head, and 48 of the 67 have no line of the diff on them."""
        stmts = names_in(d, "statement")
        basic = [d.head[n] for n in stmts if d.head[n]["m"].endswith(".Basic")]
        assert len(basic) == 55 and all(104 < r["l"] < 471 for r in basic)
        assert sum(not in_diff_46853(d.head[n]) for n in stmts) == 48
        assert sum(not in_diff_46853(d.head[n]) for n in stmts
                   if d.head[n]["m"].endswith(".Linear")) == 12

    def test_implicit_arguments_reordered(self, d: Delta) -> None:
        """13 of the 67 also take their implicit arguments in another order, which only a
        caller using `@` sees: in `Linear`, `{F}` now after `{x}`, `{s}` or `{L}`, since its
        `variable` moved into each section; and `HasDerivAt.unique`'s `{f₀'}` after `{x}`."""
        moved = {n for n in names_in(d, "statement")
                 if [b for b in binders_read(d.base[n]["s"])[0] if b[0] != "["]
                 != [b for b in binders_read(d.head[n]["s"])[0] if b[0] != "["]}
        lin = {f"{c}.{x}" for c in ("ContinuousLinearMap", "LinearMap")
               for x in ("deriv", "derivWithin", "hasDerivAt", "hasDerivAtFilter",
                         "hasDerivWithinAt", "hasStrictDerivAt")}
        assert moved == lin | {"HasDerivAt.unique"}
        for n in lin:
            imp = [b for b in binders_read(d.head[n]["s"])[0] if b[0] == "{"]
            assert imp[-1] == "{F : Type v}" and imp[0] == "{𝕜 : Type u}", n

    def test_the_reorder_and_the_proofs(self, d: Delta) -> None:
        """`UniqueDiffWithinAt.eq_deriv` was in the section already, and its instances now
        come in the order of the head's two `variable` lines. The 10 proofs each call a lemma
        whose statement changed: 4 moved with their text unchanged, 6 no line touched."""
        [it] = d.items["reordered"]
        assert it.name == "UniqueDiffWithinAt.eq_deriv"
        assert it.note == ("`[ContinuousSMul 𝕜 F]` now before `[ContinuousAdd F]`; explicit "
                           "arguments keep their order")
        proofs = names_in(d, "proof")
        assert {n for n in proofs if in_diff_46853(d.head[n])} == {
            "derivWithin_Ioi_eq_Ici", "fderiv_eq_deriv_mul",
            "norm_derivWithin_eq_norm_fderivWithin", "norm_deriv_eq_norm_fderiv"}
        assert {n for n in proofs if not in_diff_46853(d.head[n])} == {
            "DifferentiableAt.comp_ringHom", "DifferentiableAt.comp_semilinear₁",
            "Set.EqOn.deriv", "derivWithin_id", "deriv_const", "deriv_id"}

    def test_the_comment(self, d: Delta) -> None:
        """The first 10 statements with a diff, 30 more by name, and `Linear`'s 12 past the
        cap; every item linked into the PR."""
        md = (CASES / "46853" / "46853.md").read_text()
        assert md.count("```diff") == 10
        assert "  * _…and 15 more_\n* _…and 12 more in 1 other module_" in md
        assert "ContinuousLinearMap" not in md

    def test_the_lean_tool_finds_nothing(self) -> None:
        """Names only: no item, CI's +0 −0, and its text says what it did not compare. It
        selects the 2 modified modules, 2 untouched ones whose public oleans differ, and 126
        whose private oleans alone do."""
        tool = json.loads((CASES / "46853" / "tool.delta.json").read_text())
        assert tool["items"] == [] and tool["classes"] == {}
        assert tool["counts"] == {"base": 367356, "head": 367356, "removed": 0, "added": 0}
        assert (CASES / "46853" / "tool.txt").read_text().splitlines()[1] == (
            "Shape: no API change. No declaration changed (only names, modules and kinds are "
            "compared).")
        sel = [ln.split("\t") for ln in
               (CASES / "46853" / "tool.selection.tsv").read_text().splitlines()]
        assert collections.Counter(files for _, _, files in sel) == {
            ".olean.private": 126, ".olean, .olean.server, .olean.private": 4}
        assert {m for m, _, files in sel if files.startswith(".olean,")} == {
            "Mathlib.Analysis.Calculus.Deriv.Basic", "Mathlib.Analysis.Calculus.Deriv.Linear",
            "Mathlib.Analysis.Distribution.ContDiffMapSupportedIn",
            "Mathlib.Analysis.Distribution.TestFunction"}

    @pytest.mark.parametrize("step", ["2a", "2b"])
    def test_steps_2a_and_2b(self, step: str) -> None:
        """Statements held back, so nothing at all."""
        s = step_run(CASES / "46853" / "46853", "2026-12-02", step)
        assert {c: len(its) for c, its in s.items.items() if its} == {}
        assert headline(s) == ("No declaration, attribute or docstring changed (statements, "
                               "definition bodies and theorem proofs are not compared).")


# #46082's renames whose source wrote `≤` at the base and writes `⊆` at the head.
LE_TO_SUBSET_46082 = {
    "List.support_formPerm_le", *(f"Equiv.Perm.{n}" for n in (
        "Disjoint.mono", "isInvariant_of_support_le", "ofSubtype_eq_iff",
        "support_le_prod_of_mem", "support_mul_le", "support_pow_le", "support_prod_le",
        "support_swap_mul_ge_support_sdiff", "support_zpow_le")),
}


class Test46082:
    """`refactor(GroupTheory/Perm/Support): rename Perm.support to supportFinset`, at
    `a62133e14f93`, open, from a fork: 114 renames, each with a deprecated alias that states
    what the old name stated, up to the renamed `support` itself, with its attributes and
    docstring carried to the new name. Nothing needs attention. CI's diff says +115 −1, and the
    Lean tool, names only, "114 new declarations" (`46082/README.md`)."""

    @pytest.fixture(scope="class")
    def d(self) -> Delta:
        return delta("46082")

    def test_shape_and_counts(self, d: Delta) -> None:
        assert d.shape() == "mixed: deprecations + docstring changes"
        assert {c: len(its) for c, its in d.items.items() if its} == {
            "deprecated": 114, "dep-retargeted": 2, "doc": 3, "mod-doc": 4, "aux": 1}
        assert headline(d) == ("114 deprecations; 2 older deprecations re-pointed; 3 docstring "
                               "changes; 4 module docstring changes.")
        assert d.warnings() == []
        assert names_diff(d) == (115, 1)

    def test_every_rename_is_a_plain_alias(self, d: Delta) -> None:
        """Each old name is an alias of a name new here, and states what it stated up to the
        rename (T1s); `support` itself mentions nothing renamed (T1). None was `protected`, and
        the 16 `simp`, the `defeq` and the 14 docstrings went to the new names."""
        items = d.items["deprecated"]
        assert all(it.note == f"alias → {it.refs[0]} (new name)" for it in items)
        assert {it.name for it in items if it.tier != "T1s"} == {"Equiv.Perm.support"}
        assert d.items["deprecated"] and {it.tier for it in items} == {"T1", "T1s"}
        assert collections.Counter(a for it in items for a in d.base[it.name]["a"]) == {
            "simp": 16, "defeq": 1}
        assert sum(d.base[it.name]["d"] is not None for it in items) == 14
        for it in items:
            old, new = d.base[it.name], d.head[it.refs[0]]
            assert sorted(new["a"]) == sorted(old["a"]) and not d.head[it.name]["a"], it.name
            assert (new["d"] is None) == (old["d"] is None), it.name
            assert not old["p"], it.name

    def test_le_to_subset_is_the_same_term(self, d: Delta) -> None:
        """Ten renames went from `≤` to `⊆` in the source, `_le` to `_subset` in most names. On
        `Finset` both elaborate to `LE.le`, so `semhash`'s statement hash holds, and both sides
        print `⊆`."""
        sb, sh = sem_rows("46082", "base"), sem_rows("46082", "head")
        tiers = {it.name: it.tier for it in d.items["deprecated"]}
        for n in LE_TO_SUBSET_46082:
            assert tiers[n] == "T1s" and sb[n]["st"] == sh[n]["st"], n
            assert "⊆" in d.base[n]["s"] and "≤" not in d.base[n]["s"], n

    def test_the_rest(self, d: Delta) -> None:
        """Two older aliases re-pointed past the names this PR deprecates, so no chain; the
        docstrings that mention `support`; and `simp`'s congruence lemma for the renamed
        `zpowersEquivSupport`, whose new one is counted with its new name."""
        assert {it.name: it.refs for it in d.items["dep-retargeted"]} == {
            "Equiv.Perm.support_swap_mul_ge_support_diff": [
                "Equiv.Perm.supportFinset_sdiff_subset_supportFinset_swap_mul",
                "Equiv.Perm.support_swap_mul_ge_support_sdiff"],
            "Equiv.Perm.support_toConjAct_eq_smul_support": [
                "Equiv.Perm.supportFinset_conj_eq_smul_supportFinset",
                "Equiv.Perm.support_conj_eq_smul_support"]}
        assert names_in(d, "doc") == {"Equiv.Perm.IsCycle.commute_iff",
                                      "Equiv.Perm.cycle_is_cycleOf", "List.formPerm"}
        assert names_in(d, "mod-doc") == {
            f"Mathlib.GroupTheory.Perm.{m}" for m in (
                "Cycle.Type", "Support.Basic", "Support.Finset.Basic", "Support.Finset.Card")}
        assert names_in(d, "aux") == {"Equiv.Perm.IsCycle.zpowersEquivSupport.congr_simp"}

    def test_the_lean_tool_lists_new_names(self, d: Delta) -> None:
        """Names only: the 114 new names, as new declarations, under "nothing existing
        changed", and both `congr_simp` lemmas as noise. It selects the 23 modified modules,
        and nothing downstream."""
        tool = json.loads((CASES / "46082" / "tool.delta.json").read_text())
        by = collections.defaultdict(set)
        for it in tool["items"]:
            by[it["cls"]].add(it["name"])
        assert by.keys() == {"added", "aux"}
        assert by["added"] == {it.refs[0] for it in d.items["deprecated"]}
        assert by["aux"] == {"Equiv.Perm.IsCycle.zpowersEquivSupport.congr_simp",
                             "Equiv.Perm.IsCycle.zpowersEquivSupportFinset.congr_simp"}
        assert tool["counts"] == {"base": 368134, "head": 368248, "removed": 1, "added": 115}
        assert (CASES / "46082" / "tool.txt").read_text().splitlines()[1] == (
            "Shape: additions. 114 new declarations; nothing existing changed (only names, "
            "modules and kinds are compared).")
        sel = [ln.split("\t") for ln in
               (CASES / "46082" / "tool.selection.tsv").read_text().splitlines()]
        assert collections.Counter(files for _, _, files in sel) == {
            ".olean, .olean.server, .olean.private": 17, ".olean.private": 4,
            ".olean.server, .olean.private": 2}
        modified = {f[:-len(".lean")].replace("/", ".") for f in
                    (CASES / "46082" / "tool.changed.txt").read_text().split()
                    if f.startswith("Mathlib/")}
        assert {m for m, _, _ in sel} == modified

    @pytest.mark.parametrize("step", ["2a", "2b"])
    def test_steps_2a_and_2b(self, d: Delta, step: str) -> None:
        """Every item is one that steps 2a and 2b report too."""
        s = step_run(CASES / "46082" / "46082", "2026-12-03", step)
        assert {c: len(its) for c, its in s.items.items() if its} == {
            c: len(its) for c, its in d.items.items() if its}
        assert s.warnings() == []


def renamed_parts(s: str, renames: dict[str, str]) -> tuple[list[tuple[str, str]], str]:
    """`statement_parts`, with variables renamed and every universe masked."""
    def norm(t: str) -> str:
        for a, b in renames.items():
            t = re.sub(rf"(?<![\w']){re.escape(a)}(?![\w'])", b, t)
        return re.sub(r"\bu_\d+\b", "?", t)
    parts, rest = statement_parts(s)
    return [(k, norm(t)) for k, t in parts], norm(rest)


# #46981's statements whose binders were renamed and reordered, with the renaming.
REORDERED_46981 = {"ContinuousAt.isTheta": {"α": "X"}, "HasCompactSupport.norm": {"α": "X"},
                   "hasCompactSupport_norm_iff": {"α": "X"}}


class Test46981:
    """`chore(*): use X, Y, Z for topological spaces`, at `49a3b6f6bf8c`, open, from a fork:
    binders renamed in 306 modules and nothing else, but for 3 statements whose binders also
    moved and two theorems that now bind `Y` twice. The hashes erase binder names, so the
    prototype reports 3 statements and the docstrings; the Lean tool, names only, "no change
    found"; the olean checker grades 9,599 statements `binder-names` and the 3 `reorder`
    (`46981/README.md`)."""

    @pytest.fixture(scope="class")
    def d(self) -> Delta:
        return delta("46981")

    @pytest.fixture(scope="class")
    def check(self) -> list[dict]:
        return [json.loads(ln) for ln in
                (CASES / "46981" / "check.jsonl").read_text().splitlines()]

    def test_shape_and_counts(self, d: Delta) -> None:
        assert d.shape() == "mixed: statement changes + docstring changes"
        assert {c: len(its) for c, its in d.items.items() if its} == {
            "statement": 3, "doc": 355, "mod-doc": 43}
        assert headline(d) == ("3 statements changed; 355 docstring changes; 43 module "
                               "docstring changes.")
        assert d.warnings() == []
        assert names_diff(d) == (0, 0)
        assert {it.note for it in d.items["doc"]} == {"reworded"}

    def test_reorders_under_new_names_read_as_t4(self, d: Delta) -> None:
        """Each of the 3 moves implicit binders and renames them: renamed back, the two sides
        have the same binders and body, in another order. T3r matches binders by name, so
        they are T4."""
        assert {it.name: it.tier for it in d.items["statement"]} == dict.fromkeys(
            REORDERED_46981, "T4")
        for n, renames in REORDERED_46981.items():
            (pb, rb), (ph, rh) = renamed_parts(d.base[n]["s"], renames), renamed_parts(
                d.head[n]["s"], {})
            assert rb == rh and pb != ph and sorted(pb) == sorted(ph), n

    def test_renamed_binders_are_silent(self, d: Delta) -> None:
        """9,626 declarations print otherwise with the same type hash: 9,565 rename binders,
        and 61 in `Normed/Group/Basic` rename only universes, in the same order."""
        quiet = {n for n in d.base.keys() & d.head.keys()
                 if d.base[n]["t"] == d.head[n]["t"] and d.base[n].get("s") != d.head[n].get("s")}
        assert len(quiet) == 9626
        univ = {n for n in quiet
                if re.sub(r"\bu_\d+\b", "?", d.base[n]["s"]) == re.sub(r"\bu_\d+\b", "?",
                                                                       d.head[n]["s"])}
        assert len(univ) == 61
        assert {d.head[n]["m"] for n in univ} == {"Mathlib.Analysis.Normed.Group.Basic"}

    def test_two_binders_named_y(self, d: Delta) -> None:
        """`variable {Y : Type*}` while `Y` is already a variable: the head prints the second
        `Y` as `Y_1`, and no class sees it."""
        for n in ("HasOpenLowerSections.comp", "HasOpenLowerSectionsOn.comp"):
            assert "{Y_1 : Type u_4}" in d.head[n]["s"] and "{Y : Type u_2}" in d.head[n]["s"]
            assert "{γ : Type u_4}" in d.base[n]["s"] and "Y_1" not in d.base[n]["s"]
            assert d.base[n]["t"] == d.head[n]["t"]

    def test_the_checker_grades_binder_names(self, d: Delta, check: list[dict]) -> None:
        """The checker grades every name the dump prints otherwise, the 3 reorders as
        `reorder` with their renamings, 5 types whose binder names do not print, 2
        `congr_simp` lemmas the dump does not hold, and 27 rows in modules the PR does not
        touch. The two `Y`s show as two binders renamed to one name."""
        assert collections.Counter(r["t"]["g"] for r in check) == {
            "binder-names": 9599, "universe-names": 61, "reorder": 3}
        assert collections.Counter(r["v"]["g"] for r in check if "v" in r) == {
            "binder-names": 1274, "same": 64}
        grade = {r["n"]: r["t"]["g"] for r in check}
        assert {n for n, g in grade.items() if g == "reorder"} == set(REORDERED_46981)
        renamed = {r["n"]: [(b, h) for _, b, h in r["t"].get("ba", [])] for r in check}
        for n, renames in REORDERED_46981.items():
            assert dict(renamed[n]) == renames, n
        for n in ("HasOpenLowerSections.comp", "HasOpenLowerSectionsOn.comp"):
            assert [h for _, h in renamed[n]] == ["X", "Y", "Y"], n
        for n in d.base.keys() & d.head.keys():
            if d.base[n]["t"] == d.head[n]["t"] and d.base[n].get("s") != d.head[n].get("s"):
                assert grade[n] in ("binder-names", "universe-names"), n
        modified = {f[:-len(".lean")].replace("/", ".") for f in
                    (CASES / "46981" / "tool.changed.txt").read_text().split()
                    if f.startswith("Mathlib/")}
        # Not printed otherwise in the recording, which prunes rows that are the same.
        assert {r["n"] for r in check if r["t"]["g"] == "binder-names" and r["bm"] in modified
                and (r["n"] not in d.base or d.base[r["n"]]["s"] == d.head[r["n"]]["s"])} == {
            "EMetricSpace", "MetricSpace", "UniformSpace", "UniformSpace.Core",
            "UpgradedStandardBorel", "TopologicalSpace.Compacts.mk.congr_simp",
            "TopologicalSpace.denseSeq.congr_simp"}
        outside = [r for r in check if r["bm"] not in modified]
        assert len(outside) == 27 and len({r["bm"] for r in outside}) == 23
        assert {r["n"] for r in outside if not r["n"].endswith(("congr_simp", "hcongr_2"))} == {
            "nhdsGE_basis_Ico", "nhdsLE_basis_Ioc"}

    def test_the_lean_tool_sees_no_change(self) -> None:
        """Names only: nothing. It selects 639 modules: 285 of the 306 modified, the other 21
        changing named arguments only, and 354 more, 323 in `.olean.private` alone."""
        tool = json.loads((CASES / "46981" / "tool.delta.json").read_text())
        assert tool["items"] == []
        assert tool["counts"] == {"base": 368352, "head": 368352, "removed": 0, "added": 0}
        assert (CASES / "46981" / "tool.txt").read_text().splitlines()[1] == (
            "Shape: no change found. No declaration changed (only names, modules and kinds are "
            "compared).")
        sel = [ln.split("\t") for ln in
               (CASES / "46981" / "tool.selection.tsv").read_text().splitlines()]
        modified = {f[:-len(".lean")].replace("/", ".") for f in
                    (CASES / "46981" / "tool.changed.txt").read_text().split()
                    if f.startswith("Mathlib/")}
        assert len(modified) == 306
        assert collections.Counter(files for m, _, files in sel if m in modified) == {
            ".olean, .olean.server, .olean.private": 166, ".olean, .olean.private": 74,
            ".olean": 30, ".olean, .olean.server": 5, ".olean.private": 10}
        assert collections.Counter(files for m, _, files in sel if m not in modified) == {
            ".olean.private": 323, ".olean, .olean.server, .olean.private": 15,
            ".olean, .olean.private": 14, ".olean": 2}

    @pytest.mark.parametrize("step", ["2a", "2b"])
    def test_steps_2a_and_2b(self, step: str) -> None:
        """The docstrings only: 2a compares no statements, and 2b drops the 3, whose `te`
        differs as well as their `t`."""
        s = step_run(CASES / "46981" / "46981", "2026-12-05", step)
        assert {c: len(its) for c, its in s.items.items() if its} == {"doc": 355, "mod-doc": 43}
        assert s.warnings() == []


class Test47077:
    """`chore: omit redundant `omit`'s`, at `6cff1e41764b`, open, from a fork: 64 `omit`
    commands removed or trimmed in 40 modules. Nothing changes: the prototype says "no API
    change", with proofs compared; the Lean tool "no change found", and no module's public
    `.olean` differs; in the 24 modules whose files differ, no constant differs in any part,
    and what differs is declaration ranges, module docstrings' lines, the compiler's ids and a
    hash set's order (`47077/README.md`)."""

    @pytest.fixture(scope="class")
    def d(self) -> Delta:
        return delta("47077")

    def test_no_api_change_with_proofs_compared(self, d: Delta) -> None:
        """Pruned to its module rows alone, the pair lost its `semhash` rows and read
        "(theorem proofs are not compared)"; `pruneDumps.py` keeps one declaration for it."""
        assert d.shape() == "no API change"
        assert not any(d.items.values())
        assert d.proofs_compared
        assert headline(d) == ("No declaration, statement, attribute or docstring changed, and "
                               "no proof term either.")
        assert names_diff(d) == (0, 0)
        assert len(d.bmods) == len(d.hmods) == 40

    def test_the_lean_tool_selects_no_public_olean(self) -> None:
        """24 of the 40 modified modules, none in its public `.olean`: the 21 that lose lines
        in `.olean.server`, and 3 that keep them in `.olean.private` alone."""
        tool = json.loads((CASES / "47077" / "tool.delta.json").read_text())
        assert tool["items"] == []
        assert tool["counts"] == {"base": 368736, "head": 368736, "removed": 0, "added": 0}
        assert (CASES / "47077" / "tool.txt").read_text().splitlines()[1] == (
            "Shape: no change found. No declaration changed (only names, modules and kinds are "
            "compared).")
        sel = [ln.split("\t") for ln in
               (CASES / "47077" / "tool.selection.tsv").read_text().splitlines()]
        modified = {f[:-len(".lean")].replace("/", ".") for f in
                    (CASES / "47077" / "tool.changed.txt").read_text().split()}
        assert len(modified) == 40 and {m for m, _, _ in sel} <= modified
        assert collections.Counter(files for _, _, files in sel) == {
            ".olean.server": 15, ".olean.server, .olean.private": 6, ".olean.private": 3}

    def test_the_parts_differ_only_where_things_are(self) -> None:
        """`partsDiff.lean`: no constant differs; 958 declaration ranges moved by whole lines,
        6 modules' docstrings moved, 80 declarations' code differs only in its ids, and one
        set of extra module uses is in another order."""
        text = (CASES / "47077" / "parts.txt").read_text()
        modules = re.split(r"(?m)^(?=Mathlib\.)", text)[1:]
        assert len(modules) == 24
        assert all("  .olean: the same\n" in m for m in modules)
        assert not re.search(r"type |value |only at |otherwise|differ;|different sets", text)
        parts = [p for m in modules for p in re.split(r"(?m)^(?=  \.olean)", m)[1:]]
        assert len(parts) == 72
        server = [int(n) for p in parts if p.startswith("  .olean.server:")
                  for n in re.findall(r"(\d+) declarations' ranges moved by whole lines", p)]
        assert len(server) == 21 and sum(server) == 958
        code = re.findall(r"(\d+) declarations' code differs: (\d+) print the same, (\d+) of "
                          r"them with ids that differ only", text)
        assert len(code) == 8 and all(a == b == c for a, b, c in code)
        assert sum(int(a) for a, _, _ in code) == 80
        assert text.count("texts the same") == 12
        assert text.count("the same set, in another order") == 1

    @pytest.mark.parametrize("step", ["2a", "2b"])
    def test_steps_2a_and_2b(self, step: str) -> None:
        s = step_run(CASES / "47077" / "47077", "2026-12-07", step)
        assert not any(s.items.values()) and s.warnings() == []


BODIES_45667 = {
    "Mathlib.Tactic.applyFunTarget", "Mathlib.Tactic.Basify.elimEntryFor?",
    "Mathlib.Tactic.Basify.opsFor", "Mathlib.Tactic.Basify.isAtom", "Lean.MVarId.casesType",
    "Mathlib.Tactic.ComputeDegree.twoHeadsArgs", "Lean.Elab.Tactic.getMemType",
    "Mathlib.Tactic.Linarith.isNNRealProp", "Mathlib.Tactic.Linarith.isNatProp",
    "Mathlib.Tactic.Linarith.isNatCoe", "Mathlib.Meta.Positivity.evalPow",
}
# `partial def`s that call themselves: an `opaque` each, with the code in `_unsafe_rec`.
RECURSIVE_PARTIALS_45667 = {
    "Mathlib.Tactic.Abel.eval", "Mathlib.Tactic.CancelDenoms.findCancelFactor",
    "Mathlib.Tactic.Linarith.getNatComparisons", "Mathlib.MoveAdd.getAddends",
    "Tactic.ReduceModChar.typeToCharP",
}
CALLERS_45667 = {
    "Mathlib.Tactic.Basify.generalizeAtoms", "Mathlib.Tactic.Basify.isRegisteredType",
    "Mathlib.Tactic.ComputeDegree.splitApply", "Mathlib.Tactic.Linarith.natToInt",
    "Mathlib.Tactic.Linarith.defaultPreprocessors", "Mathlib.Tactic.elabCasesType",
}


class Test45667:
    """`fix(Tactic): improve metadata handling in a dozen tactics`, at `4d26ba52ae3a`, open:
    16 functions gain `consumeMData` or `cleanupAnnotations` before a match, and nothing else
    under `Mathlib/` changes. The report lists 11, each real. The other 5 are recursive
    `partial def`s, whose code no field sees. All are `meta` (`45667/README.md`)."""

    @pytest.fixture(scope="class")
    def d(self) -> Delta:
        return delta("45667")

    def test_shape_and_counts(self, d: Delta) -> None:
        assert d.shape() == "statement changes"
        assert {c: len(its) for c, its in d.items.items() if its} == {"value": 11}
        assert headline(d) == "11 definition bodies changed."
        assert d.warnings() == [] and names_diff(d) == (0, 0)
        assert not any(d.tiers.values())

    def test_eleven_bodies_all_meta(self, d: Delta) -> None:
        """Each a `def` with the same type and another body, and `pi` moved with it. The
        "statement changes" of the shape is the `value` class's component; no statement
        changed (`PLAN.md`, *Open questions*, a class for `meta` bodies)."""
        assert names_in(d, "value") == BODIES_45667
        sb, sh = sem_rows("45667", "base"), sem_rows("45667", "head")
        for n in BODIES_45667:
            b, h = d.base[n], d.head[n]
            assert (b["k"], b.get("mt"), h.get("mt")) == ("def", True, True), n
            assert b["t"] == h["t"] and b["v"] != h["v"], n
            assert sb[n]["st"] == sh[n]["st"] and sb[n]["pi"] != sh[n]["pi"], n

    def test_every_row_is_meta(self, d: Delta) -> None:
        """The pruned dumps keep the 11 and the 6 callers below, and all 17 are `meta`."""
        assert d.base.keys() == d.head.keys() == BODIES_45667 | CALLERS_45667
        assert all(r.get("mt") for r in [*d.base.values(), *d.head.values()])

    def test_recursive_partials_are_unseen(self, d: Delta) -> None:
        """An opaque's `v` is null, and its code is in an internal `_unsafe_rec`, so every
        field of theirs held and `pruneDumps.py` dropped them (`opaq`, with `v` null and `pi`
        held, in the full dumps). Their modules' rows are there."""
        assert not RECURSIVE_PARTIALS_45667 & (d.base.keys() | d.head.keys())
        assert {"Mathlib.Tactic.Abel", "Mathlib.Tactic.CancelDenoms.Core",
                "Mathlib.Tactic.MoveAdd", "Mathlib.Tactic.ReduceModChar"} <= d.bmods.keys()

    def test_callers_moved_only_in_semhash(self, d: Delta) -> None:
        """`pi` resolves a cited constant by content, so it moved for 6 callers of the changed
        functions; `t` and `v` held, so none is listed."""
        sb, sh = sem_rows("45667", "base"), sem_rows("45667", "head")
        moved = {n for n in sb if sb[n]["pi"] != sh[n]["pi"]}
        assert moved == BODIES_45667 | CALLERS_45667
        for n in CALLERS_45667:
            assert (d.base[n]["t"], d.base[n]["v"]) == (d.head[n]["t"], d.head[n]["v"]), n
        listed = {it.name for its in d.items.values() for it in its}
        assert not CALLERS_45667 & listed

    @pytest.mark.parametrize("step", ["2a", "2b"])
    def test_steps_2a_and_2b(self, step: str) -> None:
        """No API change, and no claim about proofs: the dumps hold no theorem, which once
        made "and no proof term either" hold vacuously (`95ca14c`)."""
        s = step_run(CASES / "45667" / "45667", "2026-11-11", step)
        assert {c: len(its) for c, its in s.items.items() if its} == {}
        assert not s.proofs_compared
        assert headline(s).endswith("theorem proofs are not compared).")

    def test_unsafe_rec_probe(self) -> None:
        """`unsafeRecProbe.lean` on the 12 modules: 18 of the 20 opaques have an `_unsafe_rec`,
        each `meta` and `partial`, and its `Expr.hash` moved for exactly the PR's 5."""
        (b, bc), (h, hc) = (probe_rows(CASES / "45667" / f"45667.{s}.unsaferec.tsv")
                            for s in ("base", "head"))
        assert bc == hc == "# opaques 20; with _unsafe_rec 18 (18 meta); other implemented_by 5"
        assert b.keys() == h.keys() and len(b) == 20
        rec = {n for n, r in b.items() if len(r) == 5}
        assert len(rec) == 18 and all(b[n][1:3] == ["meta=true", "partial"] for n in rec)
        assert {n for n in rec if b[n][3] != h[n][3]} == RECURSIVE_PARTIALS_45667


PAIR = CASES / "45667" / "pair"


def probe_rows(path) -> tuple[dict[str, list[str]], str]:
    """`unsafeRecProbe.lean`'s output: each opaque's columns after its name, and the count."""
    lines = path.read_text().splitlines()
    return {ln.split("\t")[0]: ln.split("\t")[1:] for ln in lines[:-1]}, lines[-1]


def pair_rows(side: str, kind: str) -> dict[str, dict]:
    """One of the pair's dumps (`45667/pair/SIDE.KIND.jsonl`), by name; module rows left out."""
    rows = map(json.loads, (PAIR / f"{side}.{kind}.jsonl").read_text().splitlines())
    return {r["n"]: r for r in rows if "n" in r}


def pair_moved(kind: str, key: str) -> dict[str, str]:
    """For each of the pair's names, `key` from v1 to v2: null on both sides, moved or held."""
    a, b = pair_rows("v1", kind), pair_rows("v2", kind)
    assert a.keys() == b.keys()
    return {n: "null" if a[n][key] is None and b[n][key] is None
            else "moved" if a[n][key] != b[n][key] else "held" for n in a}


class TestUnsafeRecPair:
    """Two one-module projects declaring the same six names (`45667/pair/`), made to check `v`
    from `_unsafe_rec` with the dumper's own hasher. v2 changes `pRec`'s code, only a `match`
    pattern of `pPat` and of `dPat`, and `oSafe`'s `unsafe` implementation. Found there: a
    change only to a pattern is not in `v`, for any definition (`45667/README.md`, *The five
    not listed*)."""

    def test_v_by_dumper(self) -> None:
        """The README's table: the dumper as it is, with `unsafeRec.diff`, and with both."""
        same = {"pSame": "held", "callers": "held", "oSafe": "null"}
        assert pair_moved("now", "v") == {
            "pRec": "null", "pPat": "null", "dPat": "held", "pSame": "null", "callers": "held",
            "oSafe": "null"}
        assert pair_moved("unsafeRec", "v") == {
            "pRec": "moved", "pPat": "held", "dPat": "held", **same}
        assert pair_moved("both", "v") == {
            "pRec": "moved", "pPat": "moved", "dPat": "moved", **same}

    def test_pi(self) -> None:
        """`semhash` hides an opaque's body, so `pi` sees only `dPat`'s pattern, and moves for
        its caller too."""
        assert pair_moved("sem", "pi") == {
            "pRec": "held", "pPat": "held", "dPat": "moved", "pSame": "held",
            "callers": "moved", "oSafe": "held"}

    @pytest.mark.parametrize("kind", ["now", "unsafeRec", "both"])
    def test_nothing_else_moved(self, kind: str) -> None:
        a, b = pair_rows("v1", kind), pair_rows("v2", kind)
        for n in a:
            assert {k for k in a[n].keys() | b[n].keys()
                    if k != "v" and a[n].get(k) != b[n].get(k)} == set(), n

    def test_patterns_are_in_the_matcher(self) -> None:
        """`inspect.lean`: `dPat`'s value and `pPat._unsafe_rec`'s cite their `match_1`, an
        internal name. From v1 to v2 the matcher's `Expr.hash` moved and the citer's held,
        while `pRec._unsafe_rec`'s moved with its code."""
        rows = {s: {ln.split("\t")[0]: ln.split("\t")[1:]
                    for ln in (PAIR / f"{s}.inspect.tsv").read_text().splitlines()}
                for s in ("v1", "v2")}
        def moved(n: str) -> bool:
            return rows["v1"][n][-1] != rows["v2"][n][-1]
        for citer, matcher in (("dPat", "dPat.match_1"), ("pPat._unsafe_rec", "pPat.match_1")):
            assert matcher in rows["v1"][citer][3].removeprefix("cites=[").rstrip("]").split(", ")
            assert rows["v1"][matcher][1] == "internal=true"
            assert moved(matcher) and not moved(citer), citer
        assert moved("pRec._unsafe_rec") and not moved("pSame._unsafe_rec")

    def test_probe_on_the_pair(self) -> None:
        """The checked-in probe agrees: `pRec`'s `_unsafe_rec` moved, `pPat`'s held."""
        (b, bc), (h, hc) = (probe_rows(PAIR / f"{s}.probe.tsv") for s in ("v1", "v2"))
        assert bc == hc == "# opaques 4; with _unsafe_rec 3 (0 meta); other implemented_by 1"
        assert {n for n in b if len(b[n]) == 5 and b[n][3] != h[n][3]} == {"pRec"}
        assert b["oSafe"] == ["UnsafeRecTest", "no _unsafe_rec"]
