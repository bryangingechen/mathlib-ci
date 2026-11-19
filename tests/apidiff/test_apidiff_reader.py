"""The reader: one dump's files merged by key, and what two dumps are compared on."""

from __future__ import annotations

import pytest
from conftest import DATA, NAMES_FIELDS, decl, write_file

from apidiff.core.reader import DumpError, comparable, read_dump, reduce_rows
from apidiff.features import load


def specs():
    return {f.key: f for feat in load(["names"]) for f in feat.fields}


def test_reads_the_recorded_test_dump():
    d = read_dump(DATA / "order-bounds-basic")
    assert set(d.fields) == {"n", "mod", "k", "m", "rs", "l", "src"}
    assert len(d.decls) == 412 and len(d.modules) == 2
    assert d.dropped == []


def test_a_lone_file_reads_as_a_dump(tmp_path):
    f = write_file(tmp_path / "api.jsonl", {"n": 1, "mod": 1}, [decl("a")])
    assert set(read_dump(f).decls) == {"a"}


def test_another_file_is_merged_by_key(tmp_path):
    write_file(tmp_path / "api.jsonl", {"n": 1, "mod": 1, "k": 1},
               [decl("a"), decl("b"), {"mod": "M"}])
    write_file(tmp_path / "api.extra.jsonl", {"n": 1, "mod": 1, "x": 1},
               [{"n": "b", "x": "a"}, {"mod": "M", "y": 1}])
    d = read_dump(tmp_path)
    assert d.fields == {"n": 1, "mod": 1, "k": 1, "x": 1}
    assert d.decls["b"]["x"] == "a" and "x" not in d.decls["a"]
    assert d.modules["M"]["y"] == 1


@pytest.mark.parametrize("fields, rows, why", [
    ({"n": 1, "mod": 1, "x": 1}, [{"n": "zzz", "x": "a"}], "a name that `api.jsonl` lacks"),
    ({"n": 1, "mod": 1, "k": 1}, [{"n": "a", "k": "def"}], "lists `k`, as another file"),
    ({"n": 2, "mod": 1}, [], "does not list `n` at version 1"),
])
def test_an_unusable_other_file_is_left_out(tmp_path, fields, rows, why):
    write_file(tmp_path / "api.jsonl", {"n": 1, "mod": 1, "k": 1}, [decl("a")])
    write_file(tmp_path / "api.extra.jsonl", fields, rows)
    d = read_dump(tmp_path)
    assert [f for f, _ in d.dropped] == ["api.extra.jsonl"]
    assert why in d.dropped[0][1]
    assert d.decls["a"] == decl("a")


def test_an_unparseable_other_file_is_left_out(tmp_path):
    write_file(tmp_path / "api.jsonl", {"n": 1, "mod": 1}, [decl("a")])
    (tmp_path / "api.extra.jsonl").write_bytes(b"\xff\n")
    assert read_dump(tmp_path).dropped == [("api.extra.jsonl", "line 1 is not UTF-8")]


@pytest.mark.parametrize("content, why", [
    (None, "could not be read"),
    ("", "it is empty"),
    ('{"schema": 2, "fields": {}}\n', "newer than"),
    ('{"schema": 1, "fields": {"n": 1, "mod": 1}}\n{"mod": "M"}\n', "no declarations"),
    ('{"schema": 1, "fields": {"n": 1, "mod": 1}}\n{"n": "a"}\n{"n": "a"}\n', "repeats"),
    ('{"schema": 1, "fields": {"n": 1, "mod": 1}}\n[1]\n', "not a JSON object"),
])
def test_an_unusable_api_jsonl_is_an_error(tmp_path, content, why):
    if content is not None:
        (tmp_path / "api.jsonl").write_text(content)
    with pytest.raises(DumpError, match=why):
        read_dump(tmp_path)


def test_fields_compared_are_those_both_have_at_the_version_read(tmp_path):
    a = read_dump(write_file(tmp_path / "a" / "api.jsonl", NAMES_FIELDS, [decl("x")]))
    b = read_dump(write_file(tmp_path / "b" / "api.jsonl", NAMES_FIELDS | {"k": 2, "zz": 1},
                             [decl("x")]))
    # `k` differs in version, `zz` no feature reads, `l` and `src` are locations.
    assert comparable(a, b, specs()) == {"m", "rs"}


def test_rows_keep_compared_and_location_fields_without_empty_values(tmp_path):
    d = read_dump(write_file(tmp_path / "api.jsonl", NAMES_FIELDS | {"zz": 1},
                             [decl("x", rs=False, l=3, zz=1), {"mod": "M", "src": "1"}]))
    reduce_rows(d, specs(), frozenset({"k", "m", "rs"}))
    assert d.decls["x"] == {"n": "x", "k": "thm", "m": "M", "l": 3}
    assert d.modules["M"] == {"mod": "M", "src": "1"}


def test_a_value_of_the_wrong_type_is_an_error(tmp_path):
    d = read_dump(write_file(tmp_path / "api.jsonl", NAMES_FIELDS, [decl("x", rs="yes")]))
    with pytest.raises(DumpError, match="`rs` is not what that field holds"):
        reduce_rows(d, specs(), frozenset({"rs"}))
