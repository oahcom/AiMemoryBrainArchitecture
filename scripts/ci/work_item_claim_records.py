#!/usr/bin/env python3
"""Read claim records while preserving legacy read-only compatibility."""
from __future__ import annotations

from typing import Callable

import yaml


def read_record(
    sha: str,
    work_item_id: str,
    *,
    try_git_fn: Callable,
    record_path_template: str,
) -> tuple[dict | None, str]:
    """Return (record, reason); missing or unreadable records are violations."""
    path = record_path_template.format(work_item_id=work_item_id)
    result = try_git_fn("show", f"{sha}:{path}")
    if result is None or result.returncode:
        legacy_path = "claim.yaml"
        legacy = try_git_fn("show", f"{sha}:{legacy_path}")
        if legacy is None or legacy.returncode:
            return None, f"claim ref {sha} carries no readable {path}"
        try:
            old = yaml.safe_load(legacy.stdout)
        except yaml.YAMLError as exc:
            return None, f"{legacy_path} at {sha} is not valid YAML: {exc}"
        if not isinstance(old, dict):
            return None, f"{legacy_path} at {sha} is not a mapping"
        if old.get("work_item_id") != work_item_id:
            return None, (
                f"{legacy_path} at {sha} declares work_item_id "
                f"{old.get('work_item_id')!r}, expected {work_item_id!r}"
            )
        branch = old.get("branch")
        if not isinstance(branch, str) or not branch.strip():
            return None, f"{legacy_path} at {sha} has no readable root-level branch"
        return {
            "work_item_id": work_item_id,
            "status": old.get("status"),
            "claim": {"source_branch": branch.strip()},
        }, ""
    try:
        data = yaml.safe_load(result.stdout)
    except yaml.YAMLError as exc:
        return None, f"{path} at {sha} is not valid YAML: {exc}"
    if not isinstance(data, dict):
        return None, f"{path} at {sha} is not a mapping"
    return data, ""
