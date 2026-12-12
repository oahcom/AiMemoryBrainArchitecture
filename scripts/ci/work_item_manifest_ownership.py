#!/usr/bin/env python3
"""Merge-base and touched-manifest ownership helpers for work-item uniqueness."""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping, Sequence
from typing import Any


def resolve_merge_base(
    run_git_fn: Callable[..., Any],
    incomplete_cls: type[Exception],
    base: str,
    head: str,
) -> str:
    """Resolve merge-base(base, head) or fail closed with incomplete_cls."""
    mb_result = run_git_fn("merge-base", "--all", base, head)
    if mb_result.returncode:
        stderr = mb_result.stderr.decode("utf-8", "replace").strip()
        raise incomplete_cls(
            "cannot resolve merge-base for changed work-item manifests: "
            f"git merge-base exited {mb_result.returncode}: {stderr}"
        )
    merge_bases = [
        line.strip()
        for line in mb_result.stdout.decode("utf-8", "strict").splitlines()
        if line.strip()
    ]
    if not merge_bases:
        raise incomplete_cls(
            "cannot resolve merge-base for changed work-item manifests: "
            f"empty merge-base for {base} and {head}"
        )
    if len(merge_bases) > 1:
        raise incomplete_cls(
            "cannot resolve unique merge-base for changed work-item manifests: "
            f"found {len(merge_bases)} merge-bases for {base} and {head}"
        )
    return merge_bases[0]


def collect_touched_manifest_targets(
    touched: Sequence[tuple[str, str | None, str | None]],
    record_re: re.Pattern[str],
    base_map: Mapping[str, Sequence[str]],
) -> list[tuple[str, str, str]]:
    """Return (action, work_item_id, touched_path) pairs needing ownership checks.

    Checks both legacy modifications/deletions/renames on base-owned paths and
    concurrent additions/copies/renames colliding with a work-item ID already
    present on base.
    """
    results: list[tuple[str, str, str]] = []
    for action, old_path, new_path in touched:
        seen_ids: set[str] = set()
        if action in ("M", "D", "R") and old_path is not None:
            match = record_re.match(old_path)
            if match is not None:
                work_item_id = match.group("dir")
                if (
                    work_item_id in base_map
                    and old_path in base_map[work_item_id]
                ):
                    results.append((action, work_item_id, old_path))
                    seen_ids.add(work_item_id)

        if action in ("A", "C", "R") and new_path is not None:
            match = record_re.match(new_path)
            if match is not None:
                work_item_id = match.group("dir")
                if work_item_id in base_map and work_item_id not in seen_ids:
                    results.append((action, work_item_id, new_path))
                    seen_ids.add(work_item_id)
    return results
