#!/usr/bin/env python3
"""Stale-branch gate (#719).

A stale branch is rejected only when its PR increment overlaps a path
changed on base after the merge base, and that path is guarded.

Exit: 0 fresh or stale-without-guarded-overlap,
      1 stale with guarded overlap,
      2 cannot decide.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from check_bilingual_docs import NORMATIVE_ROOTS  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[2]
GUARDED_ROOTS = tuple(sorted(NORMATIVE_ROOTS)) + ("docs/en", "docs/zh-CN")
GUARDED_CODE_ROOT = "crates/"
GUARDED_CODE_INFIX = "/src/"


def git(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=REPO_ROOT,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
    )


def names(raw: str) -> set[str]:
    """Parse NUL-separated paths without breaking paths containing whitespace."""
    return {p for p in raw.split("\0") if p}


def is_guarded(path: str) -> bool:
    if any(path == root or path.startswith(root + "/") for root in GUARDED_ROOTS):
        return True
    return path.startswith(GUARDED_CODE_ROOT) and GUARDED_CODE_INFIX in path


def undecidable(reason: str) -> int:
    print(f"::error::branch freshness cannot be determined: {reason}")
    return 2


def main() -> int:
    base = os.environ.get("BASE_SHA", "").strip()
    head = os.environ.get("HEAD_SHA", "").strip()
    if not base or not head:
        return undecidable("BASE_SHA and HEAD_SHA are both required")

    ancestor = git("merge-base", "--is-ancestor", base, head)
    if ancestor.returncode == 0:
        print(f"fresh: {base[:9]} is an ancestor of {head[:9]}")
        return 0

    if ancestor.returncode != 1:
        return undecidable(
            f"git merge-base --is-ancestor exited {ancestor.returncode}: "
            f"{ancestor.stderr.strip()[:200]} (shallow checkout? fetch-depth must be 0)"
        )

    merge_base = git("merge-base", base, head).stdout.strip()
    if not merge_base:
        return undecidable(f"no merge base for {base[:9]} and {head[:9]}")

    behind = int(git("rev-list", "--count", f"{head}..{base}").stdout.strip() or 0)

    # Keep the PR increment's three-dot semantics unchanged.
    increment = names(
        git("diff", "--name-only", "-z", f"{merge_base}...{head}").stdout
    )

    # Preserve the original AMR diagnostic semantics.
    moved = names(
        git(
            "diff", "--name-only", "-z", "--diff-filter=AMR",
            f"{merge_base}..{base}",
        ).stdout
    )

    ambiguous = sorted(increment & moved)

    added_on_base = names(
        git(
            "diff", "--name-only", "-z", "--diff-filter=A",
            f"{merge_base}..{base}",
        ).stdout
    )
    hidden = sorted(added_on_base - increment)

    # Unlike `moved`, this set includes deletions and both sides of renames.
    # Disabling rename detection makes the old and new paths independently
    # visible, so modify/delete and rename-related overlaps are not missed.
    base_changed = names(
        git(
            "diff", "--name-only", "-z", "--no-renames",
            f"{merge_base}..{base}",
        ).stdout
    )

    guarded = sorted(path for path in increment if is_guarded(path))
    conflicting_guarded = sorted(set(guarded) & base_changed)

    print(f"stale: {behind} commit(s) behind {base[:9]}, merge_base {merge_base[:9]}")

    if ambiguous:
        print(f"diff shows base's changes as this PR's on {len(ambiguous)} path(s):")
        for path in ambiguous[:20]:
            print(f"  both-sides: {path}")

    if hidden:
        print(f"{len(hidden)} path(s) added on base are invisible in this diff:")
        for path in hidden[:20]:
            print(f"  hidden: {path}")

    if not conflicting_guarded:
        print(
            f"::warning::branch is {behind} commit(s) behind {base[:9]}; merge "
            "the latest base branch into this branch to synchronize it "
            "(no overlapping guarded paths were found; "
            f"merge_base {merge_base[:9]})"
        )
        return 0

    print(
        f"::error::branch is {behind} commit(s) behind {base[:9]} and overlaps "
        f"{len(conflicting_guarded)} guarded path(s) changed on base; "
        "merge the latest base branch into this branch before review "
        f"(merge_base {merge_base[:9]})"
    )
    for path in conflicting_guarded[:20]:
        print(f"  guarded: {path}")
    if len(conflicting_guarded) > 20:
        print(f"  ... and {len(conflicting_guarded) - 20} more")

    return 1


if __name__ == "__main__":
    sys.exit(main())
