"""A project's profile: which features run, in which order, what a headline vouches for, and
what each finding weighs.

Read from `profiles/PROJECT.toml`. In CI the profile comes from mathlib-ci's checkout, never
from the PR, since the workflow that reads it edits the comment.
"""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from pathlib import Path

PROFILES = Path(__file__).resolve().parent.parent / "profiles"
SEVERITIES = ("ignore", "note", "warn", "error")


class ProfileError(ValueError):
    pass


@dataclass(frozen=True)
class Coverage:
    """Something a headline saying that nothing else changed vouches for ("attributes"), and
    the fields it needs compared. `api` false: not part of the API, so vouched for only by a
    headline saying that no API changed ("theorem proofs")."""

    what: str
    fields: tuple[str, ...]
    api: bool = True


@dataclass
class Profile:
    name: str
    roots: list[str]
    features: list[str]
    # finding code -> severity, or {severity, …} with the finding's own settings
    policy: dict[str, object] = field(default_factory=dict)
    render: dict[str, object] = field(default_factory=dict)
    coverage: list[Coverage] = field(default_factory=list)

    def severity(self, code: str) -> str:
        """A finding's severity: the profile's, or `note` for one it does not name, so that
        a new finding is seen before it is weighed."""
        p = self.policy.get(code, "note")
        return p["severity"] if isinstance(p, dict) else p

    def setting(self, code: str, key: str, default=None):
        p = self.policy.get(code)
        return p.get(key, default) if isinstance(p, dict) else default


def load_profile(name_or_path: str) -> Profile:
    path = Path(name_or_path)
    if not path.suffix:
        path = PROFILES / f"{name_or_path}.toml"
    try:
        data = tomllib.loads(path.read_text())
    except (OSError, tomllib.TOMLDecodeError) as e:
        raise ProfileError(f"{path}: {e}") from None
    policy = data.get("policy", {})
    for code, p in policy.items():
        sev = p.get("severity") if isinstance(p, dict) else p
        if sev not in SEVERITIES:
            raise ProfileError(f"{path}: {code}: severity {sev!r} is not one of {SEVERITIES}")
    coverage = []
    for what, c in data.get("coverage", {}).items():
        fields, api = (c.get("fields"), c.get("api", True)) if isinstance(c, dict) else (c, True)
        if (not isinstance(fields, list) or not all(isinstance(f, str) for f in fields)
                or not isinstance(api, bool)):
            raise ProfileError(f"{path}: coverage {what!r}: not a list of fields, or a table "
                               "of `fields` and `api`")
        coverage.append(Coverage(what, tuple(fields), api))
    return Profile(path.stem, list(data.get("roots", [])), list(data.get("features", [])),
                   policy, dict(data.get("render", {})), coverage)
