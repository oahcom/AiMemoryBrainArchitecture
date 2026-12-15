"""Normalized issue_refs validation and deduplication helpers for Session Evidence."""

from __future__ import annotations

import re


def is_valid_issue_ref(ref: str) -> bool:
    """Return True if ref is a valid positive GitHub issue shorthand (#N) or issue URL.

    Policy (offline syntax + PR-linkage separation): this helper intentionally
    performs offline syntax validation only (positive integer >= 1) without live
    GitHub API lookups so manifest parsing and unit tests remain deterministic
    and offline-safe. PR-to-Issue linkage is enforced separately in validate.py.
    """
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


def parse_positive_issue_number(raw: str, original: str, error_cls: type[Exception]) -> int:
    """Parse a positive GitHub issue number (>= 1) or raise error_cls."""
    number = int(raw)
    if number < 1:
        raise error_cls(f"Invalid GitHub Issue reference: {original}")
    return number


def classify_issue_refs_block_line(
    line: str,
    manifest_path: str,
    error_cls: type[Exception],
    expected_indent: int | None = None,
) -> tuple[str, str | None]:
    """Classify a line while inside an issue_refs YAML block list.

    Accepts uniform block-sequence indentation of at least 6 spaces under
    4-space ``issue_refs:`` and rejects mixed indentation within the same block
    once ``expected_indent`` is established.
    """
    if not line.strip() or line.lstrip().startswith("#"):
        return ("skip", None)
    issue_item = re.match(r"^( {6,})-\s*(.*?)\s*$", line)
    if issue_item:
        indent = len(issue_item.group(1))
        if expected_indent is not None and indent != expected_indent:
            raise error_cls(f"{manifest_path}: malformed issue_refs entry: {line.strip()!r}")
        return ("item", issue_item.group(2))
    if re.match(r"^[a-zA-Z0-9_]+\s*:", line):
        return ("exit_section", None)
    if re.match(r"^ {4}([a-z0-9_]+)\s*:\s*(.*?)\s*$", line):
        return ("field", None)
    raise error_cls(f"{manifest_path}: malformed issue_refs entry: {line.strip()!r}")
