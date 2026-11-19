"""What a field of the dump is, to the reader: its key, its version, its empty value, and what
a value of it must look like. Each feature declares its own (`Feature.field`); the dumper's
side of each is in `apidump/ApiDump/`, under the feature's name."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class Field:
    key: str
    version: int
    # What a row that leaves the field out means: None, False or ().
    empty: object
    # Whether a value that is not the empty one is what the field holds.
    check: Callable[[object], bool]
    feature: str
    # The process whose file writes it: `core` for `api.jsonl`, or a project's name for
    # `api.PROJECT.jsonl`.
    process: str = "core"
    # On module rows rather than declaration rows.
    module: bool = False
    # Where a declaration or module is, not what it is (`l`, `src`): kept for links and for
    # telling a diff's files, and never compared.
    location: bool = False


def is_str(v) -> bool:
    return isinstance(v, str)


def is_true(v) -> bool:
    return v is True


def is_int(v) -> bool:
    return type(v) is int


def is_strings(v) -> bool:
    return isinstance(v, list) and all(isinstance(x, str) for x in v)


def is_record(*keys: str) -> Callable[[object], bool]:
    """A JSON object with exactly these keys, each a string or null."""
    def check(v) -> bool:
        return (isinstance(v, dict) and set(v) == set(keys)
                and all(x is None or isinstance(x, str) for x in v.values()))
    return check


def is_empty(v) -> bool:
    """The empty values a dump may also write out: null, false and []."""
    return v is None or v is False or v == []
