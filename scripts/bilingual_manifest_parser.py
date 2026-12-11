#!/usr/bin/env python3
"""PR-body declaration parser for scripts/check_bilingual_docs.py.

Parses line-anchored BILINGUAL-MANIFEST: COMPLETE and BILINGUAL-EXCEPTION:
APPROVED declarations outside Markdown code blocks and HTML comments.
"""
from __future__ import annotations

from datetime import date
import re

_COMPLETE_MANIFEST_LINES = frozenset({
    "BILINGUAL-MANIFEST: COMPLETE",
    "- Manifest: BILINGUAL-MANIFEST: COMPLETE",
})
_APPROVED_EXCEPTION_LINES = frozenset({
    "BILINGUAL-EXCEPTION: APPROVED",
    "- Manifest: BILINGUAL-EXCEPTION: APPROVED",
})
_REQUIRED_MANIFEST_ATTRIBUTION_LABELS = (
    "Semantic parity reviewed by:",
    "Pairs covered:",
)
_MANIFEST_PLACEHOLDER_TOKEN_RE = re.compile(
    r"(?:^|[\s:/,;()\[\]\-_])"
    r"(?:TBD|TODO|PENDING|N/A|NONE|PLACEHOLDER|UNVERIFIED|WIP|FIXME)"
    r"(?:$|[\s:/,;()\[\]\-_])",
    re.IGNORECASE,
)
_MANIFEST_PLACEHOLDER_ZH_TOKENS = ("待定", "待审", "未审", "占位")
_MANIFEST_ANGLE_TEMPLATE_RE = re.compile(r"<[A-Za-z0-9_\u4e00-\u9fff][^>]*>")
_FENCE_OPEN_RE = re.compile(r"^(`{3,}|~{3,})")
_HTML_COMMENT_RE = re.compile(r"<!--(?:.*?-->|.*$)", re.DOTALL)
_PAIRS_COVERED_ALL_RE = re.compile(r"^all pairs(?: in this pr)?$", re.IGNORECASE)
_PAIRS_COVERED_SPLIT_RE = re.compile(r"\s*(?:<->|↔|;|,)\s*")
_PAIRS_COVERED_ITEM_RE = re.compile(
    r"^(?P<path>(?:[A-Za-z0-9_.-]+/)*[A-Za-z0-9_.-]+\.[A-Za-z0-9]+)(?:\s*\([^)]+\))?$"
)


def _iter_non_fenced_lines(body: str) -> list[str]:
    """Return visible lines outside Markdown code blocks and HTML comments.

    Strips fenced code blocks (``` / ~~~), CommonMark 4-space/tab indented code
    blocks, and both closed (<!-- ... -->) and unclosed (<!-- ... EOF) HTML
    comments fail-closed.
    """
    non_fenced: list[str] = []
    fence_char: str | None = None
    fence_len = 0
    for line in body.splitlines():
        stripped = line.strip()
        if fence_char is None:
            match = _FENCE_OPEN_RE.match(stripped)
            if match:
                marker = match.group(1)
                fence_char = marker[0]
                fence_len = len(marker)
                continue
            if line.startswith("    ") or line.startswith("\t"):
                continue
            non_fenced.append(line)
        else:
            if (
                stripped
                and all(ch == fence_char for ch in stripped)
                and len(stripped) >= fence_len
            ):
                fence_char = None
                fence_len = 0
    cleaned = _HTML_COMMENT_RE.sub("", "\n".join(non_fenced))
    return cleaned.splitlines()


def _is_placeholder_value(value: str) -> bool:
    stripped = value.strip()
    if not stripped:
        return True
    if _MANIFEST_ANGLE_TEMPLATE_RE.search(stripped):
        return True
    if _MANIFEST_PLACEHOLDER_TOKEN_RE.search(stripped):
        return True
    if any(token in stripped for token in _MANIFEST_PLACEHOLDER_ZH_TOKENS):
        return True
    return False


def _is_valid_pairs_covered_value(value: str) -> bool:
    stripped = value.strip()
    if _PAIRS_COVERED_ALL_RE.fullmatch(stripped):
        return True
    items = [item.strip() for item in _PAIRS_COVERED_SPLIT_RE.split(stripped) if item.strip()]
    if not items:
        return False
    for item in items:
        match = _PAIRS_COVERED_ITEM_RE.fullmatch(item)
        if match is None:
            return False
        segments = match.group("path").split("/")
        if any(seg in {".", ".."} for seg in segments):
            return False
    return True


def parse_complete_manifest(body: str) -> tuple[bool, list[str]]:
    """Parse line-anchored BILINGUAL-MANIFEST: COMPLETE declarations.

    Rejects substring/prose mentions (e.g. negations or unfilled PR templates)
    and duplicate declarations, and ignores Markdown code blocks and HTML
    comments (including unclosed comments). Attribution lines are validated
    only when BILINGUAL-MANIFEST: COMPLETE is declared, so non-COMPLETE PRs
    using the default PR template are not blocked; when COMPLETE is declared,
    requires exactly one non-placeholder '- Semantic parity reviewed by:' line
    and one structurally valid '- Pairs covered:' line (fail-closed).
    """
    errors: list[str] = []
    lines = _iter_non_fenced_lines(body)
    matches = [line.strip() for line in lines if line.strip() in _COMPLETE_MANIFEST_LINES]

    if not matches:
        return False, errors

    if len(matches) > 1:
        errors.append(
            "Duplicate 'BILINGUAL-MANIFEST: COMPLETE' declaration in PR body; "
            "at most one line-anchored declaration is allowed."
        )
        return False, errors

    attr_counts: dict[str, int] = {}
    for label in _REQUIRED_MANIFEST_ATTRIBUTION_LABELS:
        prefix = f"- {label}"
        found = 0
        for line in lines:
            stripped = line.strip()
            if stripped.startswith(prefix):
                found += 1
                value = stripped.split(":", 1)[1].strip()
                if _is_placeholder_value(value):
                    errors.append(
                        f"Invalid '{label}' attribution in PR body: "
                        "must provide a concrete non-placeholder value."
                    )
                elif (
                    label == "Pairs covered:"
                    and not _is_valid_pairs_covered_value(value)
                ):
                    errors.append(
                        "Invalid 'Pairs covered:' attribution in PR body: "
                        "must specify concrete repository file path(s) or "
                        "'all pairs in this PR'."
                    )
        attr_counts[label] = found
        if found > 1:
            errors.append(
                f"Duplicate '- {label}' attribution in PR body; "
                "at most one value per attribution field is allowed."
            )

    for label in _REQUIRED_MANIFEST_ATTRIBUTION_LABELS:
        if attr_counts[label] == 0:
            errors.append(
                f"Missing required '- {label}' attribution in PR body for "
                "'BILINGUAL-MANIFEST: COMPLETE' declaration."
            )
    if not errors:
        return True, errors

    return False, errors


def approved_exception(body: str) -> bool:
    """Parse line-anchored BILINGUAL-EXCEPTION: APPROVED declarations.

    Requires exactly one visible line-anchored declaration and exactly one
    non-placeholder occurrence of each required exception field.
    """
    lines = _iter_non_fenced_lines(body)
    matches = [line.strip() for line in lines if line.strip() in _APPROVED_EXCEPTION_LINES]
    if len(matches) != 1:
        return False
    labels = (
        "Exception Owner:", "Authoritative language/version:",
        "Missing counterpart path:", "Exact source revision:",
        "Due date (YYYY-MM-DD", "Tracking Issue/PR:",
        "Approval evidence",
    )
    values: dict[str, str] = {}
    for label in labels:
        found = 0
        value = ""
        for line in lines:
            if line.strip().startswith("- " + label):
                found += 1
                value = line.split(":", 1)[1].strip() if ":" in line else ""
        if found != 1:
            return False
        values[label] = value
    if not all(values.values()):
        return False
    if any(value.upper() in {"TBD", "TODO", "N/A", "PENDING"} for value in values.values()):
        return False
    due = values["Due date (YYYY-MM-DD"][:10]
    try:
        date.fromisoformat(due)
    except ValueError:
        return False
    return True


def manifest_status(body: str) -> tuple[bool, bool]:
    """Return (COMPLETE manifest declared, fully documented exception approved).

    A push event has no PR body, so a push caller passes "": both values are
    false, and main() reports the declaration check as NOT_APPLICABLE for that
    event instead of reading that absence as an error.
    """
    complete, _ = parse_complete_manifest(body)
    return complete, approved_exception(body)
