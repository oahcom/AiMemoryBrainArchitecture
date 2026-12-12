"""Normalized issue_refs validation and deduplication helpers for Session Evidence."""

from __future__ import annotations

import re


def is_valid_issue_ref(ref: str) -> bool:
    """Return True if ref is a valid positive GitHub issue shorthand (#N) or issue URL."""
    stripped = ref.strip()
    short_match = re.fullmatch(r"#(\d+)", stripped)
    if short_match:
        return int(short_match.group(1)) >= 1
    url_match = re.fullmatch(
        r"https://github\.com/([^/]+)/([^/]+)/issues/(\d+)/?",
        stripped,
    )
    if url_match:
        return int(url_match.group(3)) >= 1
    return False


def _issue_ref_dedupe_key(
    ref: str,
    repo: str | None = None,
) -> tuple:
    stripped = ref.strip()
    short_match = re.fullmatch(r"#(\d+)", stripped)
    if short_match:
        number = int(short_match.group(1))
        if number >= 1:
            return ("local_issue", number)
    url_match = re.fullmatch(
        r"https://github\.com/([^/]+)/([^/]+)/issues/(\d+)/?",
        stripped,
    )
    if url_match:
        owner = url_match.group(1).lower()
        name = url_match.group(2).lower()
        number = int(url_match.group(3))
        if number >= 1:
            if repo is not None and f"{owner}/{name}" == repo.lower():
                return ("local_issue", number)
            return ("url_issue", owner, name, number)
    return ("raw", stripped)


def has_duplicate_issue_refs(
    refs: list[str],
    repo: str | None = None,
) -> bool:
    """Return True if refs contains duplicate normalized issue identities."""
    seen_ref_keys: set[tuple] = set()
    for ref in refs:
        key = _issue_ref_dedupe_key(ref, repo=repo)
        if key in seen_ref_keys:
            return True
        seen_ref_keys.add(key)
    return False
