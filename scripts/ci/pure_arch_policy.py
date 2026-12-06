"""Pure policy primitives for the repository's architecture-only boundary."""
from __future__ import annotations

import re
from typing import Any, Mapping, Sequence

FORBIDDEN_ROOTS = ("crates", "benchmarks")
ABSOLUTE_BLOCKING_LABELS = frozenset({"rust-impl-out-of-scope", "do-not-merge"})
OWNER_EXEMPTION_LABEL = "owner-exempt-pure-arch"
OWNER_LOGIN = "oahcom"


def is_forbidden_path(path: str) -> bool:
    if not isinstance(path, str) or not path or "\x00" in path:
        raise ValueError("invalid changed path")
    normalized = path.replace("\\", "/")
    if normalized.startswith("/") or re.match(r"^[A-Za-z]:", normalized):
        raise ValueError(f"absolute changed path: {path!r}")
    parts = normalized.split("/")
    if any(part in ("", ".", "..") for part in parts):
        raise ValueError(f"non-canonical changed path: {path!r}")
    normalized = "/".join(parts).casefold()
    return any(normalized == root or normalized.startswith(root + "/") for root in FORBIDDEN_ROOTS)


def has_absolute_blocker(labels: Sequence[str]) -> bool:
    if not isinstance(labels, (list, tuple, set, frozenset)):
        raise ValueError("labels are missing or malformed")
    if any(not isinstance(label, str) or not label.strip() for label in labels):
        raise ValueError("labels are missing or malformed")
    return bool({label.casefold() for label in labels} & ABSOLUTE_BLOCKING_LABELS)


def verify_owner_exemption(
    labels: Sequence[str], reviews: Sequence[Mapping[str, Any]], head_sha: str
) -> bool:
    if OWNER_EXEMPTION_LABEL not in {str(label).casefold() for label in labels}:
        return False
    if not re.fullmatch(r"[0-9a-f]{40,64}", str(head_sha)):
        return False
    owner_reviews = []
    for review in reviews:
        if not isinstance(review, Mapping):
            continue
        user = review.get("user")
        submitted_at = review.get("submitted_at")
        if (
            not isinstance(user, Mapping)
            or str(user.get("login") or "").casefold() != OWNER_LOGIN
            or review.get("commit_id") != head_sha
            or not isinstance(submitted_at, str)
            or not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", submitted_at)
        ):
            continue
        owner_reviews.append(review)
    if not owner_reviews:
        return False
    latest = max(owner_reviews, key=lambda review: review["submitted_at"])
    body = str(latest.get("body") or "")
    return bool(
        latest.get("state") == "APPROVED"
        and "<!-- PURE_ARCH_EXEMPTION" in body
        and re.search(r"(?im)^\s*head_sha:\s*" + re.escape(head_sha) + r"\s*$", body)
        and re.search(r"(?im)^\s*reason:\s*\S.*$", body)
    )


def exemption_diff_is_baseline_restoration(
    entries: Sequence[Mapping[str, Any]],
    baseline_blobs: Mapping[str, str],
    head_blobs: Mapping[str, str],
) -> bool:
    """Allow only deletion or exact same-path blob restoration to main.

    Each entry is {status, paths}; rename/copy entries carry old and new paths.
    Old rename paths are deletions. A forbidden destination must exist in the
    pinned main tree and have the identical head blob. Unknown evidence denies.
    """
    for entry in entries:
        status = entry.get("status")
        paths = entry.get("paths")
        if status not in {"A", "M", "D", "T", "U", "X", "B", "R", "C"}:
            return False
        if not isinstance(paths, (list, tuple)) or len(paths) != (2 if status in {"R", "C"} else 1):
            return False
        if any(not isinstance(path, str) or not path for path in paths):
            return False
        try:
            for changed_path in paths:
                is_forbidden_path(changed_path)
            new_path = paths[-1]
            new_forbidden = is_forbidden_path(new_path)
        except ValueError:
            return False
        if not new_forbidden:
            continue
        if status == "D":
            continue
        baseline = baseline_blobs.get(new_path)
        head = head_blobs.get(new_path)
        if not baseline or not head or baseline != head:
            return False
    return True
