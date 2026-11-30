#!/usr/bin/env python3
"""Validate optional blob-pin registration metadata.

Registrations are supplementary metadata. Candidate discovery is independent
of registration presence, and missing registrations are never issues.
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
    "MISSING_PIN_ID",
    "MISSING_FIELD_PATH",
    "NO_SUCH_CANDIDATE",
    "NON_CANDIDATE_TARGET",
    "DUPLICATE_PIN_ID",
    "DUPLICATE_REGISTRATION",
    "AMBIGUOUS_BINDING",
    "MALFORMED_RECORD",
)


def validate_registrations(
    document: object,
    manifest_path: str,
    candidates: list[Candidate],
) -> list[RegistrationIssue]:
    """Return one issue per malformed or conflicting registration.

    Candidate matching is restricted to the supplied manifest and uses exact
    structural paths. No source declaration is modified or inferred here.
    """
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
                reason="MALFORMED_RECORD",
            )
        ]

    candidate_by_field: dict[str, list[Candidate]] = defaultdict(list)
    for candidate in candidates:
        if candidate.manifest == manifest_path:
            candidate_by_field[candidate.field].append(candidate)

    issues_by_index: dict[int, RegistrationIssue] = {}
    valid_records: list[tuple[int, str, str]] = []
    seen_pairs: set[tuple[str, str]] = set()
    paths_by_pin: dict[str, set[str]] = defaultdict(set)
    pins_by_path: dict[str, set[str]] = defaultdict(set)

    # First pass: validate each record and collect structurally valid
    # registrations that point to actual non-sentinel candidates.
    for index, record in enumerate(registrations):
        field = f"blob_pins[{index}]"
        pin_id = ""

        def add(reason: str) -> None:
            issues_by_index[index] = RegistrationIssue(
                manifest=manifest_path,
                field=field,
                pin_id=pin_id,
                reason=reason,
            )

        if not isinstance(record, Mapping):
            add("MALFORMED_RECORD")
            continue

        try:
            raw_pin_id = record.get("pin_id")
            raw_field_path = record.get("field_path")
        except Exception:
            add("MALFORMED_RECORD")
            continue

        if isinstance(raw_pin_id, str) and raw_pin_id.strip():
            pin_id = raw_pin_id
        else:
            add("MISSING_PIN_ID")
            continue

        if not (
            isinstance(raw_field_path, str)
            and raw_field_path.strip()
        ):
            add("MISSING_FIELD_PATH")
            continue

        field_path = raw_field_path
        field = field_path

        matching_candidates = candidate_by_field.get(field_path, [])
        if not matching_candidates:
            add("NO_SUCH_CANDIDATE")
            continue

        if any(candidate.kind == "sentinel"
               for candidate in matching_candidates):
            add("NON_CANDIDATE_TARGET")
            continue

        valid_records.append((index, pin_id, field_path))
        seen_pairs.add((pin_id, field_path))
        paths_by_pin[pin_id].add(field_path)
        pins_by_path[field_path].add(pin_id)

    # Second pass: classify duplicates in input order. A repeated pin ID
    # takes precedence over a duplicated field path. The first occurrence
    # of an identical pair remains clean.
    seen_pin_ids: set[str] = set()
    seen_record_pairs: set[tuple[str, str]] = set()

    for index, pin_id, field_path in valid_records:
        pair = (pin_id, field_path)
        duplicate_pair = pair in seen_record_pairs
        duplicate_pin_id = pin_id in seen_pin_ids

        seen_record_pairs.add(pair)
        seen_pin_ids.add(pin_id)

        if duplicate_pair or duplicate_pin_id:
            issues_by_index[index] = RegistrationIssue(
                manifest=manifest_path,
                field=field_path,
                pin_id=pin_id,
                reason="DUPLICATE_PIN_ID",
            )
        elif len(pins_by_path[field_path]) >= 2:
            issues_by_index[index] = RegistrationIssue(
                manifest=manifest_path,
                field=field_path,
                pin_id=pin_id,
                reason="DUPLICATE_REGISTRATION",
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
    """Convert malformed registration issues into UNCLASSIFIED findings."""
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
