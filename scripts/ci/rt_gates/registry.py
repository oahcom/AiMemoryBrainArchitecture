"""Registry schema, exclusions, and registered_pending validation."""

from __future__ import annotations

import datetime
from datetime import date
from pathlib import Path
import re
from typing import Any

from .constants import (
    ALLOWED_GATE_KEYS,
    ALLOWED_TOP_LEVEL_KEYS,
    ALLOWED_VERIFICATION_KINDS,
    EVIDENCE_KEYS,
    EXCLUSION_KEYS,
    EXIT_INVALID_REGISTRY,
    EXIT_OK,
    EXPECTED_IDS,
    EXPECTED_TOP_LEVEL_KEYS,
    EXPIRY_PATTERN,
    FIXED_MUST_NOT_CLAIM,
    ISSUE_PATTERN,
    REGISTRATION_KEYS,
    REQUIRED_GATE_KEYS,
)


def _error(code: str, message: str) -> str:
    """Create a stable, machine-greppable validation diagnostic."""
    return f"{code}: {message}"


def _is_nonempty_string(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _is_relative_posix_path(value: Any) -> bool:
    """Return True when value is a safe repo-relative forward-slash path."""
    if not _is_nonempty_string(value):
        return False

    if (
        Path(value).is_absolute()
        or "\\" in value
        or value.startswith("/")
        or any(
            component in {"", ".", ".."}
            for component in value.split("/")
        )
    ):
        return False

    return True

def validate_exclusions(raw: Any) -> list[str]:
    """Return every discoverable error in the optional `exclusions` block."""

    errors: list[str] = []

    if not isinstance(raw, list):
        return [
            _error(
                "E_EXCLUSIONS_TYPE",
                "exclusions must be an array when present.",
            )
        ]

    for index, item in enumerate(raw):
        position = f"exclusions[{index}]"

        if not isinstance(item, dict):
            errors.append(
                _error(
                    "E_EXCLUSION_TYPE",
                    f"{position} must be an object.",
                )
            )
            continue

        for key in sorted(EXCLUSION_KEYS - set(item)):
            errors.append(
                _error(
                    "E_EXCLUSION_MISSING_KEY",
                    f"{position} is missing required key: {key}.",
                )
            )

        for key in sorted(set(item) - EXCLUSION_KEYS):
            errors.append(
                _error(
                    "E_EXCLUSION_UNKNOWN_KEY",
                    f"{position} contains unknown key: {key}.",
                )
            )

        if not _is_relative_posix_path(item.get("path")):
            errors.append(
                _error(
                    "E_EXCLUSION_PATH",
                    f"{position} path must be a relative forward-slash "
                    "path without empty, '.' or '..' components.",
                )
            )

        if not _is_nonempty_string(item.get("reason")):
            errors.append(
                _error(
                    "E_EXCLUSION_REASON",
                    f"{position} reason must be a non-empty string.",
                )
            )

        not_evidence_for = item.get("not_evidence_for")

        if (
            not isinstance(not_evidence_for, list)
            or not not_evidence_for
            or any(
                not isinstance(gate_id, str)
                or gate_id not in EXPECTED_IDS
                for gate_id in not_evidence_for
            )
        ):
            errors.append(
                _error(
                    "E_EXCLUSION_NOT_EVIDENCE_FOR",
                    f"{position} not_evidence_for must be a non-empty "
                    "array of RT-01..RT-20 ids.",
                )
            )

    return errors

def _is_iso_date(value: Any) -> bool:
    """True when value is a real YYYY-MM-DD calendar date."""
    if not isinstance(value, str) or EXPIRY_PATTERN.fullmatch(value) is None:
        return False

    try:
        date.fromisoformat(value)
    except ValueError:
        return False

    return True


def validate_registered_pending(
    raw: Any,
    planned_by_id: dict[str, str],
) -> list[str]:
    """Return every discoverable error in the `registered_pending` block.

    `planned_by_id` maps a valid gate id to its planned_test_path, so an entry
    that points somewhere its owner track does not plan is an error rather
    than an entry nobody will ever look at again.
    """

    errors: list[str] = []

    if not isinstance(raw, list):
        return [
            _error(
                "E_REGISTRATION_TYPE",
                "registered_pending must be an array when present.",
            )
        ]

    seen_paths: set[str] = set()

    for index, item in enumerate(raw):
        position = f"registered_pending[{index}]"

        if not isinstance(item, dict):
            errors.append(
                _error(
                    "E_REGISTRATION_ENTRY_TYPE",
                    f"{position} must be an object.",
                )
            )
            continue

        for key in sorted(REGISTRATION_KEYS - set(item)):
            errors.append(
                _error(
                    "E_REGISTRATION_MISSING_KEY",
                    f"{position} is missing required key: {key}.",
                )
            )

        for key in sorted(set(item) - REGISTRATION_KEYS):
            errors.append(
                _error(
                    "E_REGISTRATION_UNKNOWN_KEY",
                    f"{position} contains unknown key: {key}.",
                )
            )

        path = item.get("path")

        if not _is_relative_posix_path(path):
            errors.append(
                _error(
                    "E_REGISTRATION_PATH",
                    f"{position} path must be a relative forward-slash "
                    "path without empty, '.' or '..' components.",
                )
            )
        elif path in seen_paths:
            errors.append(
                _error(
                    "E_REGISTRATION_DUPLICATE",
                    f"{position} registers {path} twice.",
                )
            )
        else:
            seen_paths.add(path)

        if not _is_nonempty_string(item.get("reason")):
            errors.append(
                _error(
                    "E_REGISTRATION_REASON",
                    f"{position} reason must be a non-empty string.",
                )
            )

        owner_track = item.get("owner_track")

        if not isinstance(owner_track, str) or owner_track not in EXPECTED_IDS:
            errors.append(
                _error(
                    "E_REGISTRATION_OWNER_TRACK",
                    f"{position} owner_track must be one of RT-01..RT-20.",
                )
            )
        elif (
            isinstance(path, str)
            and owner_track in planned_by_id
            and planned_by_id[owner_track] != path
        ):
            errors.append(
                _error(
                    "E_REGISTRATION_PATH_MISMATCH",
                    f"{position} registers {path} but "
                    f"{owner_track} plans "
                    f"{planned_by_id[owner_track]}.",
                )
            )

        if not _is_iso_date(item.get("expires_on")):
            errors.append(
                _error(
                    "E_REGISTRATION_EXPIRY",
                    f"{position} expires_on must be a real YYYY-MM-DD date.",
                )
            )

    return errors


def validate_registry(data: Any) -> list[str]:
    """Return every discoverable validation error in a registry."""

    errors: list[str] = []

    if not isinstance(data, dict):
        return [
            _error(
                "E_TOP_LEVEL_TYPE",
                "Registry must be a JSON object.",
            )
        ]

    top_level_keys = set(data)

    for key in sorted(EXPECTED_TOP_LEVEL_KEYS - top_level_keys):
        errors.append(
            _error(
                "E_TOP_LEVEL_MISSING_KEY",
                f"Missing top-level key: {key}",
            )
        )

    for key in sorted(top_level_keys - ALLOWED_TOP_LEVEL_KEYS):
        errors.append(
            _error(
                "E_TOP_LEVEL_UNKNOWN_KEY",
                f"Unknown top-level key: {key}",
            )
        )

    if "exclusions" in top_level_keys:
        errors.extend(validate_exclusions(data.get("exclusions")))

    version = data.get("version")

    if type(version) is not int or version != 1:
        errors.append(
            _error(
                "E_VERSION",
                "version must be integer 1.",
            )
        )

    if not _is_nonempty_string(data.get("source")):
        errors.append(
            _error(
                "E_SOURCE",
                "source must be a non-empty string.",
            )
        )

    gates = data.get("gates")

    if not isinstance(gates, list):
        errors.append(
            _error(
                "E_GATES_TYPE",
                "gates must be an array.",
            )
        )
        return errors

    if len(gates) != len(EXPECTED_IDS):
        errors.append(
            _error(
                "E_GATE_COUNT",
                f"Expected exactly {len(EXPECTED_IDS)} gates; "
                f"found {len(gates)}.",
            )
        )

    observed_ids: list[str] = []
    seen_ids: set[str] = set()
    seen_paths: dict[str, str] = {}

    for index, gate in enumerate(gates):
        position = f"gates[{index}]"

        if not isinstance(gate, dict):
            errors.append(
                _error(
                    "E_GATE_TYPE",
                    f"{position} must be an object.",
                )
            )
            continue

        gate_keys = set(gate)

        for key in sorted(REQUIRED_GATE_KEYS - gate_keys):
            errors.append(
                _error(
                    "E_GATE_MISSING_KEY",
                    f"{position} is missing required key: {key}.",
                )
            )

        for key in sorted(gate_keys - ALLOWED_GATE_KEYS):
            errors.append(
                _error(
                    "E_GATE_UNKNOWN_KEY",
                    f"{position} contains unknown key: {key}.",
                )
            )

        gate_id = gate.get("id")

        if not isinstance(gate_id, str) or gate_id not in EXPECTED_IDS:
            errors.append(
                _error(
                    "E_GATE_ID",
                    f"{position} has invalid id: {gate_id!r}.",
                )
            )
        else:
            observed_ids.append(gate_id)

            if gate_id in seen_ids:
                errors.append(
                    _error(
                        "E_DUPLICATE_ID",
                        f"Duplicate gate id: {gate_id}.",
                    )
                )
            else:
                seen_ids.add(gate_id)

        title = gate.get("title")

        if not _is_nonempty_string(title):
            errors.append(
                _error(
                    "E_TITLE",
                    f"{position} title must be a non-empty string.",
                )
            )

        verification_kind = gate.get("verification_kind")

        if verification_kind not in ALLOWED_VERIFICATION_KINDS:
            errors.append(
                _error(
                    "E_VERIFICATION_KIND",
                    f"{position} has invalid verification_kind: "
                    f"{verification_kind!r}.",
                )
            )

        primary_issues = gate.get("primary_issues")

        if (
            not isinstance(primary_issues, list)
            or not primary_issues
            or any(
                not isinstance(issue, str)
                or ISSUE_PATTERN.fullmatch(issue) is None
                for issue in primary_issues
            )
        ):
            errors.append(
                _error(
                    "E_PRIMARY_ISSUES",
                    f"{position} primary_issues must be a non-empty "
                    "array of #<digits> strings.",
                )
            )

        planned_path = gate.get("planned_test_path")

        if not _is_nonempty_string(planned_path):
            errors.append(
                _error(
                    "E_PLANNED_PATH",
                    f"{position} planned_test_path must be non-empty.",
                )
            )
        else:
            path = Path(planned_path)

            valid_path = (
                not path.is_absolute()
                and "\\" not in planned_path
                and not planned_path.startswith("/")
                and all(
                    component not in {"", ".", ".."}
                    for component in planned_path.split("/")
                )
            )

            if not valid_path:
                errors.append(
                    _error(
                        "E_PLANNED_PATH_FORMAT",
                        f"{position} planned_test_path must be a "
                        "relative forward-slash path without "
                        "empty, '.' or '..' components.",
                    )
                )

            if planned_path in seen_paths:
                errors.append(
                    _error(
                        "E_DUPLICATE_PATH",
                        f"{position} planned_test_path duplicates "
                        f"{seen_paths[planned_path]}: {planned_path}.",
                    )
                )
            else:
                seen_paths[planned_path] = position

        planned_paths = gate.get("planned_test_paths")

        if planned_paths is not None:
            if (
                not isinstance(planned_paths, list)
                or not planned_paths
                or any(
                    not _is_relative_posix_path(item)
                    for item in planned_paths
                )
            ):
                errors.append(
                    _error(
                        "E_PLANNED_PATHS",
                        f"{position} planned_test_paths must be a non-empty "
                        "array of relative forward-slash paths.",
                    )
                )

        case_names = gate.get("case_names")

        if case_names is not None and (
            not isinstance(case_names, list)
            or not case_names
            or any(not _is_nonempty_string(item) for item in case_names)
        ):
            errors.append(
                _error(
                    "E_CASE_NAMES",
                    f"{position} case_names must be a non-empty array of "
                    "non-empty strings.",
                )
            )

        case_name_pattern = gate.get("case_name_pattern")

        if case_name_pattern is not None:
            if not _is_nonempty_string(case_name_pattern):
                errors.append(
                    _error(
                        "E_CASE_NAME_PATTERN",
                        f"{position} case_name_pattern must be a non-empty "
                        "string.",
                    )
                )
            else:
                try:
                    re.compile(case_name_pattern)
                except re.error as exc:
                    errors.append(
                        _error(
                            "E_CASE_NAME_PATTERN",
                            f"{position} case_name_pattern is not a valid "
                            f"regex: {exc}.",
                        )
                    )

        must_not_claim = gate.get("must_not_claim")

        if must_not_claim != FIXED_MUST_NOT_CLAIM:
            errors.append(
                _error(
                    "E_MUST_NOT_CLAIM",
                    f"{position} must_not_claim must equal "
                    f"{FIXED_MUST_NOT_CLAIM!r}.",
                )
            )

        for key in sorted(EVIDENCE_KEYS & gate_keys):
            if not _is_nonempty_string(gate[key]):
                errors.append(
                    _error(
                        "E_EVIDENCE_FIELD",
                        f"{position} {key} must be a non-empty string.",
                    )
                )

    if "registered_pending" in top_level_keys:
        planned_by_id = {
            gate["id"]: gate["planned_test_path"]
            for gate in gates
            if isinstance(gate, dict)
            and isinstance(gate.get("id"), str)
            and gate["id"] in EXPECTED_IDS
            and _is_nonempty_string(gate.get("planned_test_path"))
        }

        errors.extend(
            validate_registered_pending(
                data.get("registered_pending"),
                planned_by_id,
            )
        )

    expected_id_set = set(EXPECTED_IDS)
    observed_id_set = set(observed_ids)

    if observed_id_set != expected_id_set:
        missing = sorted(expected_id_set - observed_id_set)
        unexpected = sorted(observed_id_set - expected_id_set)

        errors.append(
            _error(
                "E_ID_SET",
                f"Gate IDs must be exactly RT-01..RT-20; "
                f"missing={missing}, unexpected={unexpected}.",
            )
        )

    if (
        len(observed_ids) == len(EXPECTED_IDS)
        and observed_ids != list(EXPECTED_IDS)
    ):
        errors.append(
            _error(
                "E_ID_ORDER",
                "Gate IDs must appear in contiguous ascending order "
                "from RT-01 through RT-20.",
            )
        )

    return errors


def validation_exit_code(errors: list[str]) -> int:
    """Map validation verdicts to the documented CLI exit codes."""
    return EXIT_INVALID_REGISTRY if errors else EXIT_OK


def exclusion_paths(data: Any) -> set[str]:
    """Return the registry's excluded paths, ignoring malformed entries."""
    paths: set[str] = set()

    if not isinstance(data, dict):
        return paths

    exclusions = data.get("exclusions")

    if not isinstance(exclusions, list):
        return paths

    for item in exclusions:
        if isinstance(item, dict) and _is_relative_posix_path(
            item.get("path")
        ):
            paths.add(item["path"])

    return paths


def registrations(data: Any) -> dict[str, dict[str, Any]]:
    """Map registered paths to their entries, ignoring malformed ones."""
    found: dict[str, dict[str, Any]] = {}

    if not isinstance(data, dict):
        return found

    entries = data.get("registered_pending")

    if not isinstance(entries, list):
        return found

    for item in entries:
        if isinstance(item, dict) and _is_relative_posix_path(
            item.get("path")
        ):
            found[item["path"]] = item

    return found

