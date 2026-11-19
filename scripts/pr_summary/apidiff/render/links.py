"""The link builder: where each name and module in the output links to, from the delta's
context alone (`engine.context`).

Module names reach a URL only through a hash or `quote`.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from urllib.parse import quote

from .view import View

GITHUB = "https://github.com"


def module_path(mod: str) -> str:
    """`Mathlib.Order.Basic` → `Mathlib/Order/Basic.lean`."""
    return mod.replace(".", "/") + ".lean"


@dataclass(frozen=True)
class Links:
    """Where links to the source go.

    `diff` is a page showing the comparison's diff. GitHub anchors each file in it by the
    SHA-256 of its path (`#diff-…`), and each line by its side and number (`R12` in the head,
    `L12` in the base). A line outside the changed regions lands on its file. A file the diff
    does not show is linked at a commit instead: `head` for the head side, `base` for the base.
    """

    repo: str
    diff: str
    head: str | None = None
    base: str | None = None

    @classmethod
    def for_pr(cls, repo: str, pr: int, head: str | None = None,
               base: str | None = None) -> Links:
        """The PR's Files changed tab. It shows the PR's newest commit: the one compared, except
        between a push and the comparison of it, which rewrites the comment."""
        return cls(repo, f"{GITHUB}/{repo}/pull/{pr}/files", head, base)

    @classmethod
    def for_commit(cls, repo: str, sha: str) -> Links:
        """A commit's own page, whose diff is the comparison's when the base is its parent, as
        for a fixture."""
        return cls(repo, f"{GITHUB}/{repo}/commit/{sha}", sha)


class Sources:
    """Links to the declarations and modules of one delta. With `per_decl` false, only the
    modules are linked, which keeps a long section within the profile's
    `max-linked-section`."""

    def __init__(self, view: View, links: Links, per_decl: bool = True) -> None:
        self.view, self.links, self.per_decl = view, links, per_decl

    def changed(self, mod: str) -> bool | None:
        """Is the module's file in the diff? None when the dumps cannot say."""
        return (self.view.modules.get(mod) or {}).get("changed")

    def _url(self, mod: str, line: int | None, head_side: bool) -> str | None:
        if self.changed(mod) is False:
            sha = self.links.head if head_side else self.links.base
            if not sha:
                return None
            return (f"{GITHUB}/{self.links.repo}/blob/{sha}/{quote(module_path(mod))}"
                    + (f"#L{line}" if line else ""))
        path = module_path(self.view.renamed.get(mod, mod))
        anchor = "diff-" + hashlib.sha256(path.encode()).hexdigest()
        if line:
            anchor += f"{'R' if head_side else 'L'}{line}"
        return f"{self.links.diff}#{anchor}"

    def decl(self, name: str) -> str | None:
        """A declaration's line: where it is now, or where it was if it is gone."""
        loc = self.view.locations.get(name) if self.per_decl else None
        if not loc or not loc.get("m"):
            return None
        return self._url(loc["m"], loc.get("l"), loc["side"] == "head")

    def module(self, mod: str) -> str | None:
        side = (self.view.modules.get(mod) or {}).get("side")
        return self._url(mod, None, side != "base")

    def unchanged(self, name: str) -> bool:
        """Is the declaration in a file this PR does not change? Then what changed it was made
        elsewhere: an `attribute` command in another file, or, for a proof, a change upstream."""
        loc = self.view.locations.get(name)
        return bool(loc and loc.get("m")) and self.changed(loc["m"]) is False
