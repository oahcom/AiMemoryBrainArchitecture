#!/usr/bin/env python3
"""Validate optional blob-pin registration metadata.

Registration metadata supplements candidate discovery. It does not create
digest candidates, and absent registrations are not errors.
"""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Mapping
from dataclasses import dataclass

from manifest_blob_pin_discovery import Candidate
from manifest_blob_pin_findings import Finding


@dataclass(frozen=True)
class RegistrationIssue:
    manifest: str
    field: str
    pin_id: str
    reason: str


REASONS = (
    "INVALID_PIN_ID",
    "MISSING_FIELD_PATH",
    "REGISTRATION_TARGET_MISSING",
    "REGISTRATION_TARGET_NOT_CANDIDATE",
    "DUPLICATE_REGISTRATION",
    "AMBIGUOUS_REGISTRATION_BINDING",
    "MALFORMED_REGISTRATION",
)


def _registration_path_exists(document: object, path: str) -> bool:
    """Resolve an escaped structural path through mappings and lists.

    Mapping keys use backslash escapes for '\\', '.', '[' and ']'.
    List indices use decimal bracket notation, for example
    'related_evidence[0].blob'.
    """
    if not isinstance(path, str) or not path:
        return False

    parts: list[str | int] = []
    index = 0
    length = len(path)

    try:
        while index < length:
            # Every path segment starts with a non-empty mapping key.
            key: list[str] = []

            while index < length:
                char = path[index]

                if char == "\\":
                    index += 1
                    if index >= length or path[index] not in "\\.[]":
                        return False
                    key.append(path[index])
                    index += 1
                    continue

                if char in ".[":
                    break

                if char == "]":
                    return False

                key.append(char)
                index += 1

            if not key:
                return False

            parts.append("".join(key))

            # A key may be followed by zero or more list indices.
            while index < length and path[index] == "[":
                close = path.find("]", index + 1)
                if close < 0:
                    return False

                raw_index = path[index + 1:close]
                if not raw_index or not raw_index.isdecimal():
                    return False

                parts.append(int(raw_index))
                index = close + 1

            if index == length:
                break

            # After a key and its optional indices, only a dot or end
            # of path is valid. The next loop parses the following key.
            if path[index] != ".":
                return False

            index += 1
            if index >= length:
                return False

        node = document
        for part in parts:
            if isinstance(part, int):
                if not isinstance(node, list) or part >= len(node):
                    return False
                node = node[part]
            else:
                if not isinstance(node, Mapping) or part not in node:
                    return False
                node = node[part]

        return True
    except (KeyError, IndexError, TypeError, ValueError, OverflowError):
        return False


def validate_registrations(
    document: object,
    manifest_path: str,
    candidates: list[Candidate],
) -> list[RegistrationIssue]:
    """Return one stable issue for each malformed registration occurrence."""
    if not isinstance(document, Mapping) or "blob_pins" not in document:
        return []

    registrations = document["blob_pins"]
    if registrations is None or registrations == []:
        return []

    if not isinstance(registrations, list):
        return [
            RegistrationIssue(
                manifest=manifest_path,
                field="blob_pins",
                pin_id="",
                reason="MALFORMED_REGISTRATION",
            )
        ]

    candidate_by_field: dict[str, list[Candidate]] = defaultdict(list)
    for candidate in candidates:
        if candidate.manifest == manifest_path:
            candidate_by_field[candidate.field].append(candidate)

    issues_by_index: dict[int, RegistrationIssue] = {}
    valid_records: list[tuple[int, str, str]] = []

    def issue(
        index: int,
        field: str,
        pin_id: str,
        reason: str,
    ) -> None:
        issues_by_index[index] = RegistrationIssue(
            manifest=manifest_path,
            field=field,
            pin_id=pin_id,
            reason=reason,
        )

    for index, record in enumerate(registrations):
        default_field = f"blob_pins[{index}]"
        if not isinstance(record, Mapping):
            issue(
                index,
                default_field,
                "",
                "MALFORMED_REGISTRATION",
            )
            continue

        try:
            raw_pin_id = record.get("pin_id")
            raw_field_path = record.get("field_path")
        except Exception:
            issue(
                index,
                default_field,
                "",
                "MALFORMED_REGISTRATION",
            )
            continue

        pin_id = (
            raw_pin_id.strip()
            if isinstance(raw_pin_id, str)
            else ""
        )
        field_path = (
            raw_field_path
            if isinstance(raw_field_path, str)
            else ""
        )

        # Deterministic precedence for records with multiple faults:
        # malformed record shape, invalid ID, missing path, then target.
        if not pin_id:
            issue(
                index,
                default_field,
                str(raw_pin_id) if raw_pin_id is not None else "",
                "INVALID_PIN_ID",
            )
            continue

        if not field_path or not field_path.strip():
            issue(
                index,
                default_field,
                pin_id,
                "MISSING_FIELD_PATH",
            )
            continue

        matches = candidate_by_field.get(field_path, [])
        if len(matches) > 1:
            issue(
                index,
                field_path,
                pin_id,
                "AMBIGUOUS_REGISTRATION_BINDING",
            )
            continue

        if not matches:
            if _registration_path_exists(document, field_path):
                issue(
                    index,
                    field_path,
                    pin_id,
                    "REGISTRATION_TARGET_NOT_CANDIDATE",
                )
            else:
                issue(
                    index,
                    field_path,
                    pin_id,
                    "REGISTRATION_TARGET_MISSING",
                )
            continue

        if matches[0].category == "sentinel":
            issue(
                index,
                field_path,
                pin_id,
                "REGISTRATION_TARGET_NOT_CANDIDATE",
            )
            continue

        valid_records.append((index, pin_id, field_path))

    # A duplicate pin ID or field registration is attributed to each
    # subsequent conflicting record, preserving input order.
    seen_pin_ids: set[str] = set()
    seen_field_paths: set[str] = set()

    for index, pin_id, field_path in valid_records:
        duplicate = (
            pin_id in seen_pin_ids
            or field_path in seen_field_paths
        )
        seen_pin_ids.add(pin_id)
        seen_field_paths.add(field_path)

        if duplicate:
            issue(
                index,
                field_path,
                pin_id,
                "DUPLICATE_REGISTRATION",
            )

    return [
        issues_by_index[index]
        for index in range(len(registrations))
        if index in issues_by_index
    ]


def registration_findings(
    issues: list[RegistrationIssue],
    manifest_path: str,
) -> list[Finding]:
    """Convert registration issues to UNCLASSIFIED findings."""
    return [
        Finding(
            manifest=issue.manifest or manifest_path,
            field=issue.field,
            classification="UNCLASSIFIED",
            reason=issue.reason,
            declared=issue.pin_id,
            actual="",
            path="",
            object_type="",
            algorithm="registration",
        )
        for issue in issues
    ]
