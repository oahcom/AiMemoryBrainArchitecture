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
    return bool({label.strip().casefold() for label in labels} & ABSOLUTE_BLOCKING_LABELS)


def verify_owner_exemption(
    labels: Sequence[str], reviews: Sequence[Mapping[str, Any]], head_sha: str
) -> bool:
    try:
        if has_absolute_blocker(labels):
            return False
    except ValueError:
        return False
    if OWNER_EXEMPTION_LABEL not in {label.strip().casefold() for label in labels}:
        return False
    if not isinstance(head_sha, str) or not re.fullmatch(r"[0-9a-f]{40,64}", head_sha):
        return False
    if not isinstance(reviews, (list, tuple)):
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

    latest_timestamp = max(review["submitted_at"] for review in owner_reviews)
    latest_reviews = [
        review for review in owner_reviews
        if review["submitted_at"] == latest_timestamp
    ]
    # GitHub timestamps have second precision. A tie is ambiguous evidence;
    # never let input order decide whether an exemption is granted.
    if len(latest_reviews) != 1:
        return False

    latest = latest_reviews[0]
    if latest.get("state") != "APPROVED":
        return False

    body = latest.get("body")
    if not isinstance(body, str):
        return False
    for comment in re.findall(r"<!--(.*?)-->", body, flags=re.DOTALL):
        lines = [line.strip() for line in comment.splitlines()]
        if not lines or lines[0] != "PURE_ARCH_EXEMPTION":
            continue
        head_values = [
            match.group(1)
            for line in lines[1:]
            if (match := re.fullmatch(r"head_sha:\s*(\S+)", line, flags=re.IGNORECASE))
        ]
        reasons = [
            match.group(1)
            for line in lines[1:]
            if (match := re.fullmatch(r"reason:\s*(\S.*)", line, flags=re.IGNORECASE))
        ]
        if head_values == [head_sha] and len(reasons) == 1:
            return True
    return False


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
    if (
        not isinstance(entries, Sequence)
        or isinstance(entries, (str, bytes, bytearray))
        or not entries
        or not isinstance(baseline_blobs, Mapping)
        or not isinstance(head_blobs, Mapping)
    ):
        return False

    for entry in entries:
        if not isinstance(entry, Mapping):
            return False
        status = entry.get("status")
        paths = entry.get("paths")
        if status == "T" or status not in {"A", "M", "D", "R", "C"}:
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
