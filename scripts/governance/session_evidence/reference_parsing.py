"""Evidence reference, timestamp, and issue-link parsing helpers.

Extracted from ``scripts/governance/session_evidence/validate.py`` to keep that
module within size bounds while preserving full API compatibility.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import PurePosixPath
from typing import Any

from .issue_ref_dedupe import parse_positive_issue_number
from .field_parsing import (
    FIELD_LABELS,
    PR_FIELD_GUIDANCE,
    _explicit_no_related_issue_declaration,
    _extract_field,
    _field_lines_without_fenced_code,
    _mask_inline_code_spans,
    _normalise_field_label_before_colon,
    _parse_status,
)
from .github_client import gh_api
from .github_queries import gh_blob_text, gh_tree
from .models import ApiObjectMissing, IncompleteValidationError, ValidationError, facade_attr

EVIDENCE_REFERENCE_PATTERNS = {
    "conversation": re.compile(
        r"^(?:[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-"
        r"[0-9a-fA-F]{4}-[0-9a-fA-F]{12}|[0-9a-fA-F]{32})$"
    ),
    "commit": re.compile(r"^[0-9a-fA-F]{7,40}$"),
    "ci-run": re.compile(r"^[0-9]+$"),
}

_COMMIT_REFERENCE_CACHE: dict[tuple[str, str], None] = {}


def split_evidence_reference(
    reference: str,
    location: str,
) -> tuple[str, str]:
    """Return (kind, value), validating the typed value's grammar.

    ``path`` is returned for a bare relative path. Existence and shape
    checks for that kind stay in validate_canonical_evidence_path and
    _validate_regular_file; this function never makes a network request.
    """
    head, separator, value = reference.partition(":")

    if separator and head in EVIDENCE_REFERENCE_PATTERNS:
        if not EVIDENCE_REFERENCE_PATTERNS[head].fullmatch(value):
            raise ValidationError(
                f"{location}: malformed {head} evidence reference: {reference}"
            )
        return head, value

    scheme = re.match(r"^([A-Za-z][A-Za-z0-9+.-]*):", reference)
    if scheme:
        # A colon in scheme position was already refused for paths ("URL
        # scheme is forbidden"). Naming the prefix makes the refusal
        # actionable without widening what a path may contain: a colon
        # elsewhere (scripts/a:b.py) keeps its old behaviour.
        raise ValidationError(
            f"{location}: unsupported evidence reference prefix: "
            f"{scheme.group(1)}:"
        )

    return "path", reference


def reference_dedup_key(reference: str) -> tuple[str, str]:
    """Key one reference for duplicate detection within a declaration scope."""
    kind, value = split_evidence_reference(reference, "Evidence reference")
    if kind in ("conversation", "commit"):
        # Hex case is presentation, not identity.
        value = value.lower()
    return kind, value


def _validate_identifier_evidence(
    ctx: "ValidationContext",
    kind: str,
    value: str,
    location: str,
) -> None:
    """Confirm what a typed identifier claims, without touching the tree."""
    if kind != "commit":
        # conversation: an external session id; ci-run: an external run id.
        # Neither names a Git object, and the grammar already bounds the
        # shape. Requiring the run record to still be queryable would make
        # the verdict depend on retention, not on the declaration.
        return

    key = (ctx.repo, value.lower())
    if key in _COMMIT_REFERENCE_CACHE:
        return

    try:
        payload = facade_attr("gh_api", gh_api)(
            f"/repos/{ctx.repo}/commits/{value}",
            allow_missing=True,
        )
    except ApiObjectMissing:
        # A SHA the repository does not hold is a body error, not missing
        # evidence: the declaration is wrong, so this is a violation.
        raise ValidationError(
            f"{location}: commit evidence object does not exist: {value}"
        ) from None

    if not isinstance(payload, dict) or not payload.get("sha"):
        raise ValidationError(
            f"{location}: commit evidence reference is not a commit: {value}"
        )

    _COMMIT_REFERENCE_CACHE[key] = None


def _is_path_reference(reference: str) -> bool:
    kind, _ = split_evidence_reference(reference, "Evidence reference")
    return kind == "path"


def _path_references(references: list[str]) -> list[str]:
    """Keep only the references that name a repository path."""
    return [
        reference
        for reference in references
        if _is_path_reference(reference)
    ]


def _parse_reference_lines(
    value: str | None,
    location: str,
) -> list[str]:
    if value is None:
        raise ValidationError(
            f"{location}: missing Session evidence reference(s)"
            + (PR_FIELD_GUIDANCE if location == "PR" else "")
        )

    normalised = re.sub(
        r"<br\s*/?>",
        "\n",
        value,
        flags=re.IGNORECASE,
    )

    refs = []

    for raw_line in normalised.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        line = re.sub(r"^[-*+]\s+", "", line).strip()

        if line.startswith("|"):
            line = line.strip("|").strip()

        # A semicolon is an established same-line reference separator.
        # Parse each item independently so malformed individual references
        # remain errors rather than being accepted as one combined path.
        # A comma separates references only on a line that names a typed
        # identifier: a pure path may legally contain a comma, and splitting
        # it there would change the meaning of an old declaration.
        parts: list[str] = []

        for chunk in line.split(";"):
            if re.search(r"\b(?:conversation|commit|ci-run):", chunk):
                parts.extend(chunk.split(","))
            else:
                parts.append(chunk)

        for part in parts:
            reference = part.strip()
            if not reference:
                raise ValidationError(
                    f"{location}: malformed evidence reference"
                )

            # Remove sentence punctuation before unwrapping Markdown
            # delimiters, so a trailing period after inline code is harmless.
            # A typed prefix keeps its colon: `conversation:` is a malformed
            # conversation reference, not the bare word "conversation".
            head, colon, _ = reference.partition(":")
            trailing = (
                ".,;"
                if colon and head in EVIDENCE_REFERENCE_PATTERNS
                else ".,;:"
            )
            reference = reference.rstrip(trailing).strip()

            markdown_link = re.fullmatch(
                r"\[([^\]]+)\]\(([^)]+)\)",
                reference,
            )
            if markdown_link:
                reference = markdown_link.group(1).strip()

            html_code = re.fullmatch(
                r"<code>(.*?)</code>",
                reference,
                flags=re.IGNORECASE | re.DOTALL,
            )
            if html_code:
                reference = html_code.group(1).strip()

            bold = re.fullmatch(
                r"\*\*(.+?)\*\*",
                reference,
                flags=re.DOTALL,
            )
            if bold:
                reference = bold.group(1).strip()

            inline_code = re.fullmatch(
                r"`([^`\n]+)`",
                reference,
            )
            if inline_code:
                reference = inline_code.group(1).strip()

            if (
                not reference
                or "`" in reference
                or "<" in reference
                or ">" in reference
                or any(char.isspace() for char in reference)
            ):
                raise ValidationError(
                    f"{location}: malformed evidence reference: {part.strip()}"
                )

            # Grammar of a typed value is checked here, once, so every
            # consumer reads an already-classified reference.
            split_evidence_reference(reference, location)

            refs.append(reference)

    if not refs:
        raise ValidationError(
            f"{location}: no evidence references"
        )

    if any(reference.upper() == "N/A" for reference in refs):
        if len(refs) != 1 or refs[0].upper() != "N/A":
            raise ValidationError(
                f"{location}: N/A cannot be combined with evidence paths"
            )
        return []

    if len(refs) != len(set(reference_dedup_key(ref) for ref in refs)):
        raise ValidationError(
            f"{location}: duplicate evidence references"
        )

    return refs
def _contains_joined_values(value: str) -> bool:
    """Detect forbidden attempts to encode multiple values in one field."""
    if not isinstance(value, str):
        return False
    return bool(re.search(r"[,;+]|\s", value.strip()))


def _check_single_value(value: Any, location: str) -> None:
    if isinstance(value, bool):
        raise ValidationError(
            f"{location}: required single value is missing"
        )

    if isinstance(value, int):
        if value < 0:
            raise ValidationError(
                f"{location}: integer value must be nonnegative"
            )
        return

    if not isinstance(value, str) or not value.strip():
        raise ValidationError(
            f"{location}: required single value is missing"
        )

    if _contains_joined_values(value):
        raise ValidationError(
            f"{location}: joined multi-value field is forbidden; "
            "use separate session_evidence entries"
        )


# ---------------------------------------------------------------------------
# Timestamp and path validation
# ---------------------------------------------------------------------------

def parse_utc_timestamp(value: str) -> datetime:
    if not isinstance(value, str) or not re.fullmatch(
        r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z",
        value,
    ):
        raise ValidationError(
            "Effective timestamp must be UTC ISO-8601 ending in Z"
        )

    try:
        return datetime.strptime(
            value,
            "%Y-%m-%dT%H:%M:%SZ",
        ).replace(tzinfo=timezone.utc)
    except ValueError as exc:
        raise ValidationError(
            "Invalid effective UTC timestamp"
        ) from exc


def _parse_api_timestamp(
    value: str,
    location: str,
) -> datetime:
    if not isinstance(value, str):
        raise ValidationError(
            f"{location}: missing created_at"
        )

    try:
        result = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )
    except ValueError as exc:
        raise ValidationError(
            f"{location}: invalid created_at timestamp"
        ) from exc

    if result.tzinfo is None:
        raise ValidationError(
            f"{location}: created_at must include a timezone"
        )

    return result.astimezone(timezone.utc)


def validate_canonical_evidence_path(
    path: str,
    location: str,
) -> str:
    if not isinstance(path, str) or not path:
        raise ValidationError(
            f"{location}: empty evidence path"
        )

    if path != path.strip():
        raise ValidationError(
            f"{location}: surrounding whitespace in path"
        )

    if "\\" in path:
        raise ValidationError(
            f"{location}: backslash is forbidden"
        )

    if path.startswith("/"):
        raise ValidationError(
            f"{location}: absolute path is forbidden"
        )

    if re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:", path):
        raise ValidationError(
            f"{location}: URL scheme is forbidden"
        )

    if "%" in path:
        raise ValidationError(
            f"{location}: percent encoding is forbidden"
        )

    parts = path.split("/")

    if any(part == "" for part in parts):
        raise ValidationError(
            f"{location}: empty path segment"
        )

    if any(part in (".", "..") for part in parts):
        raise ValidationError(
            f"{location}: dot path segment is forbidden"
        )

    if PurePosixPath(path).is_absolute():
        raise ValidationError(
            f"{location}: absolute POSIX path"
        )

    if path != "/".join(parts):
        raise ValidationError(
            f"{location}: noncanonical path"
        )

    return path


def _tree_index(tree: list[dict]) -> dict[str, dict]:
    result = {}

    for item in tree:
        path = item.get("path")
        if not isinstance(path, str):
            raise ValidationError(
                "Git tree contains an invalid path"
            )

        if path in result:
            raise ValidationError(
                f"Duplicate Git tree path: {path}"
            )

        result[path] = item

    return result


def _validate_regular_file(
    path: str,
    tree_index: dict[str, dict],
    location: str,
) -> dict:
    validate_canonical_evidence_path(path, location)
    item = tree_index.get(path)

    if item is None:
        raise ValidationError(
            f"{location}: path does not exist in PR Head Git tree: {path}"
        )

    if item.get("type") != "blob":
        raise ValidationError(
            f"{location}: target is not a Git blob: {path}"
        )

    if item.get("mode") not in ("100644", "100755"):
        raise ValidationError(
            f"{location}: target is not a regular file "
            f"(mode {item.get('mode')}): {path}"
        )

    if (
        not isinstance(item.get("size"), int)
        or item["size"] <= 0
    ):
        raise ValidationError(
            f"{location}: evidence file is empty: {path}"
        )

    if not isinstance(item.get("sha"), str) or not item["sha"]:
        raise ValidationError(
            f"{location}: missing Git blob SHA: {path}"
        )

    return item


# ---------------------------------------------------------------------------
# Issue references
# ---------------------------------------------------------------------------

def _normalise_issue_reference(
    value: str,
    repo: str,
) -> int:
    value = value.strip()

    if re.fullmatch(r"#\d+", value):
        return parse_positive_issue_number(value[1:], value, ValidationError)

    expected = re.fullmatch(
        r"https://github\.com/([^/]+)/([^/]+)/issues/(\d+)/?",
        value,
    )
    if not expected:
        raise ValidationError(
            f"Invalid GitHub Issue reference: {value}"
        )

    actual_repo = (
        f"{expected.group(1)}/{expected.group(2)}"
    )
    if actual_repo.lower() != repo.lower():
        raise ValidationError(
            f"Issue reference belongs to another repository: {value}"
        )

    return parse_positive_issue_number(expected.group(3), value, ValidationError)


def _canonical_issue_url(number: int, repo: str) -> str:
    return f"https://github.com/{repo}/issues/{number}"


def parse_related_issues(
    body: str,
    repo: str,
) -> list[int]:
    if _explicit_no_related_issue_declaration(body):
        return []

    field = _extract_field(body, "Related issue(s)")

    if field is None:
        raise ValidationError(
            "PR description: missing Related issue(s)"
            + PR_FIELD_GUIDANCE
        )

    values = re.findall(
        r"https://github\.com/[^/\s]+/[^/\s]+/issues/\d+/?|(?<![\\#\w])#\d+",
        "\n".join(_mask_inline_code_spans(line) for line in field.splitlines()).replace(r"\#", "  "),
    )

    if not values:
        raise ValidationError(
            "PR description: no parseable Related Issues"
        )

    numbers = [
        _normalise_issue_reference(value, repo)
        for value in values
    ]

    if len(numbers) != len(set(numbers)):
        raise ValidationError(
            "PR description: duplicate Related Issue"
        )

    return numbers
def _parse_issue_declaration(
    body: str,
    number: int,
) -> tuple[str, list[str]] | None:
    status_value = _extract_field(
        body,
        "AI-assisted work",
    )
    refs_value = _extract_field(
        body,
        "Session evidence reference(s)",
    )

    if status_value is None and refs_value is None:
        return None

    if status_value is None or refs_value is None:
        raise ValidationError(
            f"Issue #{number}: incomplete AI-assisted work declaration"
        )

    status = _parse_status(
        status_value,
        f"Issue #{number}",
    )
    refs = _parse_reference_lines(
        refs_value,
        f"Issue #{number}",
    )

    if status == "YES" and not refs:
        raise ValidationError(
            f"Issue #{number}: YES requires evidence references"
        )

    if status == "NO" and refs:
        raise ValidationError(
            f"Issue #{number}: NO requires N/A"
        )

    return status, refs
