#!/usr/bin/env python3
"""Validate the RT-01..RT-20 Red-Team acceptance gate registry.

Evidence policy:
- Passed gates require a non-empty evidence_run_url or evidence_log_path.
- Pending and Failed gates must not carry either evidence field.
- Violations of either rule are errors.

The validator reports all discoverable schema and evidence errors rather
than stopping at the first invalid gate.

Exit codes:
    0: All validation checks pass.
    1: Registry validation or evidence errors.
    2: Registry file missing, unreadable, or invalid JSON.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any


EXPECTED_IDS = tuple(f"RT-{number:02d}" for number in range(1, 21))

REQUIRED_GATE_KEYS = frozenset(
    {
        "id",
        "title",
        "primary_issues",
        "status",
        "verification_kind",
        "planned_test_path",
        "must_not_claim",
    }
)

EVIDENCE_KEYS = frozenset(
    {
        "evidence_run_url",
        "evidence_log_path",
    }
)

ALLOWED_GATE_KEYS = REQUIRED_GATE_KEYS | EVIDENCE_KEYS

ALLOWED_STATUSES = frozenset(
    {
        "Pending",
        "Passed",
        "Failed",
    }
)

ALLOWED_VERIFICATION_KINDS = frozenset(
    {
        "unit_test",
        "integration_test",
        "fault_injection",
        "ci_parity",
        "benchmark",
    }
)

FIXED_MUST_NOT_CLAIM = "Do not claim PASS without a recorded run"

EXPECTED_TOP_LEVEL_KEYS = frozenset(
    {
        "version",
        "source",
        "gates",
    }
)

ISSUE_PATTERN = re.compile(r"^#\d+$")


def _error(code: str, message: str) -> str:
    """Create a stable, machine-greppable validation diagnostic."""
    return f"{code}: {message}"


def _is_nonempty_string(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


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

    for key in sorted(top_level_keys - EXPECTED_TOP_LEVEL_KEYS):
        errors.append(
            _error(
                "E_TOP_LEVEL_UNKNOWN_KEY",
                f"Unknown top-level key: {key}",
            )
        )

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

        status = gate.get("status")

        if status not in ALLOWED_STATUSES:
            errors.append(
                _error(
                    "E_STATUS",
                    f"{position} has invalid status: {status!r}.",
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

        must_not_claim = gate.get("must_not_claim")

        if must_not_claim != FIXED_MUST_NOT_CLAIM:
            errors.append(
                _error(
                    "E_MUST_NOT_CLAIM",
                    f"{position} must_not_claim must equal "
                    f"{FIXED_MUST_NOT_CLAIM!r}.",
                )
            )

        present_evidence = [
            key
            for key in EVIDENCE_KEYS
            if key in gate
        ]

        if status == "Passed":
            if not present_evidence:
                errors.append(
                    _error(
                        "E_PASSED_WITHOUT_EVIDENCE",
                        f"{position} is Passed but has neither "
                        "evidence_run_url nor evidence_log_path.",
                    )
                )
            else:
                has_valid_evidence = any(
                    _is_nonempty_string(gate.get(key))
                    for key in present_evidence
                )

                if not has_valid_evidence:
                    errors.append(
                        _error(
                            "E_EMPTY_EVIDENCE",
                            f"{position} is Passed but all supplied "
                            "evidence fields are empty.",
                        )
                    )
        elif status in {"Pending", "Failed"} and present_evidence:
            errors.append(
                _error(
                    "E_EVIDENCE_ON_UNPASSED_GATE",
                    f"{position} has evidence fields but status is "
                    f"{status}; only Passed gates may carry evidence.",
                )
            )

        for key in present_evidence:
            if not _is_nonempty_string(gate[key]):
                errors.append(
                    _error(
                        "E_EVIDENCE_FIELD",
                        f"{position} {key} must be a non-empty string.",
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
    return 1 if errors else 0


def print_summary(data: Any, errors: list[str]) -> None:
    """Print gate rows, status counts, and numbered diagnostics."""

    print("ID      STATUS   KIND              PLANNED_TEST_PATH")

    counts = {
        "Pending": 0,
        "Passed": 0,
        "Failed": 0,
    }

    gates = data.get("gates", []) if isinstance(data, dict) else []

    if isinstance(gates, list):
        for gate in gates:
            if not isinstance(gate, dict):
                continue

            gate_id = gate.get("id", "<invalid>")
            status = gate.get("status", "<invalid>")
            kind = gate.get("verification_kind", "<invalid>")
            path = gate.get("planned_test_path", "<invalid>")

            if status in counts:
                counts[status] += 1

            print(
                f"{str(gate_id):<7} "
                f"{str(status):<8} "
                f"{str(kind):<17} "
                f"{path}"
            )

    print()
    print(
        f"Pending={counts['Pending']} "
        f"Passed={counts['Passed']} "
        f"Failed={counts['Failed']}"
    )

    if errors:
        print()
        print("ERRORS")

        for number, error in enumerate(errors, start=1):
            print(f"{number}. {error}")


def make_valid_fixture() -> dict[str, Any]:
    """Build a valid minimal in-memory registry fixture."""

    gates = []

    for number, gate_id in enumerate(EXPECTED_IDS, start=1):
        gates.append(
            {
                "id": gate_id,
                "title": f"Fixture gate {number}",
                "primary_issues": ["#2180"],
                "status": "Pending",
                "verification_kind": "unit_test",
                "planned_test_path": (
                    f"scripts/ci/tests/fixture_rt_{number:02d}.py"
                ),
                "must_not_claim": FIXED_MUST_NOT_CLAIM,
            }
        )

    return {
        "version": 1,
        "source": "research_reports/ARCH_FREEZE_2180_2186_V3.md",
        "gates": gates,
    }


def run_self_test() -> int:
    """Exercise validator verdicts and expected exit codes in memory."""

    base = make_valid_fixture()

    cases: list[tuple[str, dict[str, Any], int]] = []

    cases.append(
        (
            "valid minimal registry",
            base,
            0,
        )
    )

    wrong_count = make_valid_fixture()
    wrong_count["gates"].pop()

    cases.append(
        (
            "wrong gate count",
            wrong_count,
            1,
        )
    )

    bad_status = make_valid_fixture()
    bad_status["gates"][0]["status"] = "Unknown"

    cases.append(
        (
            "bad status",
            bad_status,
            1,
        )
    )

    duplicate_id = make_valid_fixture()
    duplicate_id["gates"][1]["id"] = "RT-01"

    cases.append(
        (
            "duplicate id",
            duplicate_id,
            1,
        )
    )

    passed_without_evidence = make_valid_fixture()
    passed_without_evidence["gates"][0]["status"] = "Passed"

    cases.append(
        (
            "Passed without evidence",
            passed_without_evidence,
            1,
        )
    )

    unknown_key = make_valid_fixture()
    unknown_key["gates"][0]["unexpected"] = "value"

    cases.append(
        (
            "unknown gate key",
            unknown_key,
            1,
        )
    )

    bad_kind = make_valid_fixture()
    bad_kind["gates"][0]["verification_kind"] = "manual"

    cases.append(
        (
            "bad verification_kind",
            bad_kind,
            1,
        )
    )

    failures: list[str] = []

    for name, fixture, expected_exit_code in cases:
        errors = validate_registry(fixture)
        actual_exit_code = validation_exit_code(errors)

        if actual_exit_code != expected_exit_code:
            failures.append(
                f"{name}: expected exit {expected_exit_code}, "
                f"got {actual_exit_code}; errors={errors}"
            )

        if name == "duplicate id" and not any(
            error.startswith("E_DUPLICATE_ID:")
            for error in errors
        ):
            failures.append(
                "duplicate id: E_DUPLICATE_ID was not emitted."
            )

        if name == "Passed without evidence" and not any(
            error.startswith("E_PASSED_WITHOUT_EVIDENCE:")
            for error in errors
        ):
            failures.append(
                "Passed without evidence: "
                "E_PASSED_WITHOUT_EVIDENCE was not emitted."
            )

        if name == "unknown gate key" and not any(
            error.startswith("E_GATE_UNKNOWN_KEY:")
            for error in errors
        ):
            failures.append(
                "unknown gate key: E_GATE_UNKNOWN_KEY was not emitted."
            )

        if name == "bad verification_kind" and not any(
            error.startswith("E_VERIFICATION_KIND:")
            for error in errors
        ):
            failures.append(
                "bad verification_kind: "
                "E_VERIFICATION_KIND was not emitted."
            )

    if failures:
        print("SELF-TEST FAILED")

        for number, failure in enumerate(failures, start=1):
            print(f"{number}. {failure}")

        return 1

    print("SELF-TEST OK")
    return 0


def parse_arguments(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments."""

    parser = argparse.ArgumentParser(
        description="Validate the RT-01..RT-20 gate registry."
    )

    default_file = (
        Path(__file__).resolve().parent / "rt_gates.json"
    )

    parser.add_argument(
        "--file",
        type=Path,
        default=default_file,
        help=(
            "Registry JSON file "
            f"(default: {default_file})"
        ),
    )

    parser.add_argument(
        "--self-test",
        action="store_true",
        help="Run in-memory validator fixture tests without reading files.",
    )

    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Execute the registry validator."""

    args = parse_arguments(argv)

    if args.self_test:
        return run_self_test()

    try:
        with args.file.open("r", encoding="utf-8") as registry_file:
            data = json.load(registry_file)
    except FileNotFoundError:
        print(
            f"E_FILE_MISSING: Registry file not found: {args.file}",
            file=sys.stderr,
        )
        return 2
    except (OSError, UnicodeError) as exc:
        print(
            f"E_FILE_READ: Cannot read registry file "
            f"{args.file}: {exc}",
            file=sys.stderr,
        )
        return 2
    except json.JSONDecodeError as exc:
        print(
            f"E_INVALID_JSON: Invalid JSON in {args.file}: "
            f"line {exc.lineno}, column {exc.colno}: {exc.msg}",
            file=sys.stderr,
        )
        return 2

    errors = validate_registry(data)

    print_summary(data, errors)

    if errors:
        return 1

    print()
    print("RT gate registry validation: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
