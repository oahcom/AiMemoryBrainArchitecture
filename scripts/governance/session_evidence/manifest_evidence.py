"""PR mapping table, manifest YAML, and evidence document parsers.

Extracted from ``scripts/governance/session_evidence/validate.py`` to keep that
module within size bounds while preserving full API compatibility.
"""
from __future__ import annotations

import re
from typing import Any

from .issue_ref_dedupe import (
    classify_issue_refs_block_line,
    has_duplicate_issue_refs,
    is_valid_issue_ref,
)
from .field_parsing import (
    PR_MAPPING_TABLE_GUIDANCE,
    _explicit_no_related_issue_declaration,
    _field_lines_without_fenced_code,
    _has_required_role_heading,
    _mask_inline_code_spans,
    _normalise_evidence_heading,
    _normalise_field_label,
    _normalise_field_label_before_colon,
    _normalise_label,
    _parse_status,
)
from .models import ValidationError
from .reference_parsing import (
    _check_single_value,
    _normalise_issue_reference,
    _parse_reference_lines,
    split_evidence_reference,
    validate_canonical_evidence_path,
)

def parse_pr_issue_table(
    body: str,
    repo: str,
) -> dict[int, tuple[str, list[str]]]:
    lines = _field_lines_without_fenced_code(body.splitlines())
    header_index = None

    for index, line in enumerate(lines):
        line = _mask_inline_code_spans(line)
        if (
            "Related Issue" in line
            and "Issue AI-assisted work" in line
            and "Evidence refs for this Issue" in line
        ):
            header_index = index
            break

    if header_index is None:
        raise ValidationError(
            "PR description: missing per-Issue mapping table"
            + PR_MAPPING_TABLE_GUIDANCE
        )

    result = {}
    index = header_index + 1
    separator_seen = False

    while index < len(lines):
        stripped = lines[index].strip()

        if not stripped.startswith("|"):
            # A blank line or other non-table line terminates the
            # mapping table once its separator has been encountered.
            # Before the separator, allow spacing around the header.
            if result or separator_seen:
                break
            index += 1
            continue

        # A table row may continue over multiple physical lines when
        # a cell contains newline-separated evidence paths. Keep joining
        # until the row has its closing pipe delimiter.
        row = stripped
        while not row.rstrip().endswith("|"):
            index += 1
            if index >= len(lines):
                raise ValidationError(
                    "PR mapping table: unterminated table row"
                )

            continuation = lines[index].strip()
            if not continuation:
                continue

            row += "\n" + continuation

        raw_cells = row.split("|")
        if raw_cells and raw_cells[0].strip() == "":
            raw_cells = raw_cells[1:]
        if raw_cells and raw_cells[-1].strip() == "":
            raw_cells = raw_cells[:-1]

        cells = [cell.strip() for cell in raw_cells]

        if len(cells) != 3:
            raise ValidationError(
                "PR mapping table: each row must have exactly three columns"
            )

        if all(
            re.fullmatch(r":?-{3,}:?", cell)
            for cell in cells
        ):
            if separator_seen:
                raise ValidationError(
                    "PR mapping table: duplicate separator row"
                )
            separator_seen = True
            index += 1
            continue

        issue_cell, status_cell, refs_cell = cells

        try:
            number = _normalise_issue_reference(
                issue_cell,
                repo,
            )
        except ValidationError as exc:
            raise ValidationError(
                f"PR mapping table: invalid Related Issue cell: {issue_cell}"
            ) from exc

        if number in result:
            raise ValidationError(
                f"PR mapping: duplicate row for Issue #{number}"
            )

        status = status_cell.upper()
        if status not in (
            "YES",
            "NO",
            "LEGACY_UNDECLARED",
        ):
            raise ValidationError(
                f"Issue #{number}: invalid mapping status {status}"
            )

        # A non-YES status cannot carry evidence. Report that status
        # violation even when the supplied paths are duplicates.
        try:
            row_refs = _parse_reference_lines(
                refs_cell,
                f"Issue #{number} mapping",
            )
        except ValidationError as exc:
            if (
                status in ("NO", "LEGACY_UNDECLARED")
                and "duplicate evidence references" in str(exc)
            ):
                raise ValidationError(
                    f"Issue #{number}: {status} requires N/A"
                ) from exc
            raise

        if status == "YES" and not row_refs:
            raise ValidationError(
                f"Issue #{number}: YES requires evidence references"
            )

        if status in ("NO", "LEGACY_UNDECLARED") and row_refs:
            raise ValidationError(
                f"Issue #{number}: {status} requires N/A"
            )

        result[number] = (status, row_refs)
        index += 1

    no_related_issues = _explicit_no_related_issue_declaration(body)

    if not result:
        if no_related_issues and separator_seen:
            return {}
        raise ValidationError(
            "PR mapping table has no Issue rows"
        )

    if no_related_issues:
        raise ValidationError(
            "PR mapping table: NONE cannot be combined with Issue rows"
        )

    return result


# ---------------------------------------------------------------------------
# Manifest parsing
# ---------------------------------------------------------------------------

MANIFEST_FIELDS = (
    "implementing_ai_session",
    "executed_prompt_snapshot_file",
    "executed_prompt_sha256",
    "executed_prompt_bytes",
    "executed_prompt_provenance",
    "session_reference_status",
    "session_evidence_ref",
)

ALLOWED_PROVENANCE = {
    "VERIFIED",
    "NOT_VERIFIED",
    "NOT_AVAILABLE",
}

ALLOWED_SESSION_STATUS = {
    "RECORDED",
    "NOT_AVAILABLE",
    "NOT_RECORDED",
}


def _yaml_scalar(value: str) -> Any:
    value = value.strip()

    if (
        len(value) >= 2
        and value[0] == value[-1]
        and value[0] in ("'", '"')
    ):
        return value[1:-1]

    if value in ("null", "Null", "NULL", "~"):
        return None

    if re.fullmatch(r"\d+", value):
        return int(value)

    return value


def parse_manifest_session_entries(
    manifest: str,
    manifest_path: str,
    repo: str | None = None,
) -> list[dict]:
    lines = manifest.splitlines()

    if not any(
        re.match(r"^session_evidence\s*:", line)
        for line in lines
    ):
        # Legacy reader: all seven fields must be present together.
        legacy = {}

        for line in lines:
            match = re.match(
                r"^([a-z0-9_]+)\s*:\s*(.*?)\s*$",
                line,
            )
            if match and match.group(1) in MANIFEST_FIELDS:
                legacy[match.group(1)] = _yaml_scalar(
                    match.group(2)
                )

        if not legacy:
            raise ValidationError(
                f"{manifest_path}: no session_evidence entries or legacy fields"
            )

        missing = set(MANIFEST_FIELDS) - set(legacy)
        if missing:
            raise ValidationError(
                f"{manifest_path}: incomplete legacy manifest; missing "
                + ", ".join(sorted(missing))
            )

        entry = {
            "role": "LEGACY",
            "issue_refs": [],
            **legacy,
        }
        _validate_manifest_entry(
            entry,
            manifest_path,
            legacy=True,
            repo=repo,
        )
        return [entry]

    # New entries and top-level legacy aliases must never become two
    # independently mutable sources of truth.
    top_level_legacy = []
    for line in lines:
        if line.startswith("  ") or line.startswith("\t"):
            continue

        match = re.match(r"^([a-z0-9_]+)\s*:", line)
        if match and match.group(1) in MANIFEST_FIELDS:
            top_level_legacy.append(match.group(1))

    if top_level_legacy:
        raise ValidationError(
            f"{manifest_path}: top-level legacy fields conflict with "
            "session_evidence entries"
        )

    entries = []
    current = None
    in_issue_refs = False
    issue_refs_indent: int | None = None
    issue_refs_seen = False

    for line in lines:
        if re.match(r"^session_evidence\s*:", line):
            continue

        start = re.match(
            r"^\s{2}-\s+role\s*:\s*(.*?)\s*$",
            line,
        )
        if start:
            if current is not None:
                entries.append(current)

            current = {
                "role": _yaml_scalar(start.group(1)),
                "issue_refs": [],
            }
            in_issue_refs = False
            issue_refs_indent = None
            issue_refs_seen = False
            continue

        if current is None:
            continue

        # `issue_refs` is a declared field, not a generic scalar. Both legal
        # spellings must reach it: an empty inline list (`issue_refs: []`) and
        # a block list (`issue_refs:` followed by `- "#N"` items). The key is
        # pre-seeded on the entry, so the generic branch below used to report
        # a spurious "duplicate field" for `issue_refs: []`. `issue_refs_seen`
        # keeps duplicate declarations an error while making the empty list
        # legal.
        issue_decl = re.match(r"^\s{4}issue_refs\s*:(.*)$", line)
        if issue_decl:
            if issue_refs_seen:
                raise ValidationError(
                    f"{manifest_path}: duplicate field issue_refs"
                )
            issue_refs_seen = True
            remainder = issue_decl.group(1).strip()

            if remainder == "":
                in_issue_refs = True
                issue_refs_indent = None
                continue

            if re.fullmatch(r"\[\s*\]", remainder):
                in_issue_refs = False
                issue_refs_indent = None
                continue

            raise ValidationError(
                f"{manifest_path}: unsupported inline issue_refs value; "
                "declare issue_refs as a block list or as []"
            )

        if in_issue_refs:
            action, payload = classify_issue_refs_block_line(
                line,
                manifest_path,
                ValidationError,
                expected_indent=issue_refs_indent,
            )
            if action == "skip":
                continue
            if action == "item":
                if issue_refs_indent is None:
                    issue_refs_indent = len(line) - len(line.lstrip(" "))
                current["issue_refs"].append(_yaml_scalar(payload))
                continue
            if action == "exit_section":
                in_issue_refs = False
                issue_refs_indent = None
                continue

        field = re.match(
            r"^ {4}([a-z0-9_]+)\s*:\s*(.*?)\s*$",
            line,
        )
        if field:
            in_issue_refs = False
            issue_refs_indent = None
            key = field.group(1)

            if key in current:
                raise ValidationError(
                    f"{manifest_path}: duplicate field {key}"
                )

            current[key] = _yaml_scalar(field.group(2))

    if current is not None:
        entries.append(current)

    if not entries:
        raise ValidationError(
            f"{manifest_path}: session_evidence contains no entries"
        )

    for index, entry in enumerate(entries, start=1):
        _validate_manifest_entry(
            entry,
            f"{manifest_path} entry #{index}",
            repo=repo,
        )

    return entries


def _validate_manifest_entry(
    entry: dict,
    location: str,
    legacy: bool = False,
    repo: str | None = None,
) -> None:
    required = ("role",) + MANIFEST_FIELDS

    for key in required:
        if key not in entry or entry[key] is None:
            raise ValidationError(
                f"{location}: missing required field {key}"
            )

    if (
        not isinstance(entry["role"], str)
        or not entry["role"].strip()
    ):
        raise ValidationError(
            f"{location}: invalid role"
        )

    refs = entry.get("issue_refs")
    if not isinstance(refs, list):
        raise ValidationError(
            f"{location}: issue_refs must be a list"
        )

    # Offline syntax-only check here; PR-to-Issue linkage is enforced separately
    # below against linked_numbers so unit tests and manifest parsing stay offline.
    for ref in refs:
        if not isinstance(ref, str) or not is_valid_issue_ref(ref):
            raise ValidationError(
                f"{location}: invalid issue_refs value: {ref!r}"
            )

    if has_duplicate_issue_refs(refs, repo=repo):
        raise ValidationError(f"{location}: duplicate issue_refs")

    for field in MANIFEST_FIELDS:
        value = entry[field]

        if field == "executed_prompt_bytes":
            if (
                isinstance(value, bool)
                or not isinstance(value, int)
                or value < 0
            ):
                raise ValidationError(
                    f"{location}: executed_prompt_bytes must be "
                    "a nonnegative integer"
                )
            continue

        if not isinstance(value, str) or not value.strip():
            raise ValidationError(
                f"{location}: invalid {field}"
            )

        _check_single_value(
            value,
            f"{location}.{field}",
        )

    if entry["executed_prompt_provenance"] not in ALLOWED_PROVENANCE:
        raise ValidationError(
            f"{location}: invalid executed_prompt_provenance"
        )

    if entry["session_reference_status"] not in ALLOWED_SESSION_STATUS:
        raise ValidationError(
            f"{location}: invalid session_reference_status"
        )

    digest = entry["executed_prompt_sha256"]
    if not re.fullmatch(r"[0-9a-fA-F]{64}", digest):
        raise ValidationError(
            f"{location}: executed_prompt_sha256 must be "
            "64 hexadecimal characters"
        )


# ---------------------------------------------------------------------------
# Evidence document validation
# ---------------------------------------------------------------------------

def _parse_evidence_region(
    text: str,
    heading: str,
    path: str,
) -> None:
    heading_norm = _normalise_label(heading)

    lines = text.splitlines()
    unfenced_lines = _field_lines_without_fenced_code(lines)
    start = None

    for index, line in enumerate(unfenced_lines):
        match = re.fullmatch(
            r"#{1,6}\s+(.+?)\s*#*\s*",
            line.strip(),
        )
        if not match:
            continue

        found = _normalise_evidence_heading(match.group(1))
        if found == heading_norm:
            start = index + 1
            break

    if start is None:
        raise ValidationError(
            f"{path}: missing required section {heading}"
        )

    section = []
    for raw_line, unfenced_line in zip(lines[start:], unfenced_lines[start:]):
        if re.fullmatch(r"#{1,6}\s+.*", unfenced_line.strip()):
            break
        section.append(raw_line)

    content = "\n".join(section).strip()

    if not content:
        raise ValidationError(
            f"{path}: empty section {heading}"
        )

    state_match = re.search(
        r"(?m)^\s*(NOT_AVAILABLE|NOT_RECORDED|REDACTED)\s*$",
        content,
    )

    if state_match:
        state = state_match.group(1)
        explanation = content[state_match.end():].strip()
        if not explanation:
            if state == "REDACTED":
                raise ValidationError(
                    f"{path}: REDACTED requires explanation of scope and reason"
                )
            raise ValidationError(
                f"{path}: {state} requires an explanation of what could "
                "not be obtained and why"
            )
        return

    # Actual recorded content is acceptable. A retrospective summary
    # alone cannot substitute for the input or output section.
    if re.search(
        r"(?i)^\s*(summary|摘要|事后摘要)\s*[:：]",
        content,
    ):
        raise ValidationError(
            f"{path}: summary cannot replace actual {heading}"
        )


def _validate_evidence_document(
    text: str,
    path: str,
) -> None:
    if not isinstance(text, str) or not text.strip():
        raise ValidationError(
            f"{path}: evidence document is empty"
        )

    role_present = _has_required_role_heading(
        text,
        _field_lines_without_fenced_code,
    )
    if not role_present:
        raise ValidationError(
            f"{path}: missing Session role / use case"
        )

    _parse_evidence_region(
        text,
        "Actual AI input",
        path,
    )
    _parse_evidence_region(
        text,
        "AI-visible output",
        path,
    )
