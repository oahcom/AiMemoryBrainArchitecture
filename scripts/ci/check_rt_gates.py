#!/usr/bin/env python3
"""Validate the RT-01..RT-20 Red-Team acceptance gate registry.

Evidence policy:
- Passed gates require a non-empty evidence_run_url or evidence_log_path.
- Pending and Failed gates must not carry either evidence field.
- Violations of either rule are errors.

The validator reports all discoverable schema and evidence errors rather
than stopping at the first invalid gate.

Four-state gate evaluation (AID-2026-838, reworked by M20-RTGATES):

A registry row that merely names a `planned_test_path` proves nothing. Every
gate is reported in exactly one of four states, and only a gate whose
recorded evidence holds may be PROVEN:

    PROVEN        registry says Passed, the evidence is structurally valid
                  offline, and the planned path exists
    PENDING       registry says Pending: the test has not landed, or landed
                  but was never recorded as passing
    PATH_MISSING  the planned_test_path does not exist in the tree
    FAILED        a recorded run exited non-zero, the registry declares
                  Failed, or a Passed claim cannot be substantiated

Pending and PATH_MISSING mean "not done yet", not "broken": they are
reported and counted, but they do not fail the check. That is deliberate.
A gate that is red for a year because the work is unfinished teaches
everyone to ignore red; a gate must fail only when something is wrong.

A file being present is *not* a pass. Nothing is executed unless `--run` is
given, and a Pending gate stays Pending even when `--run` sees it pass:
execution alone is not persisted evidence.

The `exclusions` block in the registry lists paths that must never count as
evidence for a gate, even when a test name inside them matches. Discovery
skips excluded paths entirely, so `crates/bmcp-server/tests/rt_scenarios.rs`
(`rt_01..rt_17`, a different namespace) cannot be read as RT-01..RT-17.

Exit codes:
    0: Registry valid, no substantiated Passed claim is violated, and no
       gate is Failed. Pending / PATH_MISSING are not failures.
    1: Registry validation errors, or a Passed claim whose evidence is
       structurally invalid offline (missing test path, missing log file,
       excluded path, bad URL).
    2: Registry file missing, unreadable, or invalid JSON.
    3: At least one gate Failed -- a recorded run exited non-zero, or the
       registry itself declares Failed.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlparse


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

ALLOWED_TOP_LEVEL_KEYS = EXPECTED_TOP_LEVEL_KEYS | {"exclusions"}

EXCLUSION_KEYS = frozenset({"path", "reason", "not_evidence_for"})

ISSUE_PATTERN = re.compile(r"^#\d+$")

STATE_PROVEN = "PROVEN"
STATE_PASSED = STATE_PROVEN
STATE_PENDING = "PENDING"
STATE_PATH_MISSING = "PATH_MISSING"
STATE_FAILED = "FAILED"

STATES = (
    STATE_PROVEN,
    STATE_PENDING,
    STATE_PATH_MISSING,
    STATE_FAILED,
)

EXIT_OK = 0
EXIT_INVALID_REGISTRY = 1
EXIT_FILE_ERROR = 2
EXIT_FAILED = 3

# A Failed result is caused by one of three things, and the exit code differs:
# a real execution failure or a declared failure is exit 3, while a Passed
# claim that cannot be substantiated is a registry/evidence error, exit 1.
FAILURE_RUNNER = "runner"
FAILURE_DECLARED = "declared"
FAILURE_EVIDENCE = "evidence"

RT_MENTION_PATTERN = re.compile(r"\brt[-_](\d{2})\b", re.IGNORECASE)

SCANNED_SUFFIXES = frozenset({".rs", ".py"})

SKIPPED_DIRECTORY_NAMES = frozenset(
    {".git", "target", "node_modules", "__pycache__", ".venv"}
)

RUN_TIMEOUT_SECONDS = 1800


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

        evidence_url = gate.get("evidence_run_url")

        if _is_nonempty_string(evidence_url):
            parsed = urlparse(evidence_url)

            if parsed.scheme != "https" or not parsed.netloc:
                errors.append(
                    _error(
                        "E_EVIDENCE_URL",
                        f"{position} evidence_run_url must be an "
                        "absolute https URL.",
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


def discover_rt_mentions(repo_root: Path) -> dict[str, list[str]]:
    """Map each RT id to repo-relative paths that mention it.

    This is attribution only, never evidence: a mention says "this file talks
    about RT-07", not "RT-07 passed". Excluded paths are dropped by the
    caller, which is what keeps `rt_scenarios.rs`'s `rt_01..rt_17` out of
    RT-01..RT-17.
    """
    wanted = set(EXPECTED_IDS)
    mentions: dict[str, set[str]] = {gate_id: set() for gate_id in wanted}

    for current, directory_names, file_names in os.walk(repo_root):
        directory_names[:] = sorted(
            name
            for name in directory_names
            if name not in SKIPPED_DIRECTORY_NAMES
        )

        for file_name in file_names:
            path = Path(current) / file_name

            if path.suffix not in SCANNED_SUFFIXES:
                continue

            numbers = set(RT_MENTION_PATTERN.findall(file_name))

            if not numbers:
                try:
                    text = path.read_text(
                        encoding="utf-8",
                        errors="ignore",
                    )
                except OSError:
                    continue

                numbers = set(RT_MENTION_PATTERN.findall(text))

            relative = path.relative_to(repo_root).as_posix()

            for number in numbers:
                gate_id = f"RT-{number}"

                if gate_id in mentions:
                    mentions[gate_id].add(relative)

    return {
        gate_id: sorted(found)
        for gate_id, found in mentions.items()
    }


def mentioned_outside_exclusions(
    gate_id: str,
    mentions: dict[str, list[str]],
    excluded: set[str],
) -> list[str]:
    """Return mentions of a gate that no exclusion covers."""
    return [
        path
        for path in mentions.get(gate_id, [])
        if path not in excluded
    ]


def ignored_only(path: Path) -> bool:
    """True when a Rust test file's tests are all `#[ignore]`d.

    ponytail: textual heuristic, not a parser. It only decides the no-run
    verdict; `--run` stays authoritative because cargo decides what runs.
    """
    if path.suffix != ".rs":
        return False

    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return False

    ignore_count = text.count("#[ignore")
    test_count = text.count("#[test]") + text.count("#[tokio::test")

    return test_count > 0 and ignore_count >= test_count


def run_test_path(planned_path: str, repo_root: Path) -> tuple[str, str]:
    """Execute one planned test path and classify the run.

    This is the only code path allowed to produce PASSED or FAILED.
    """
    path = repo_root / planned_path

    if path.suffix == ".rs":
        parts = Path(planned_path).parts

        if len(parts) < 4 or parts[0] != "crates":
            return (
                STATE_PENDING,
                "cannot map a Rust test path outside crates/<crate>/tests/",
            )

        crate_manifest = repo_root / parts[0] / parts[1] / "Cargo.toml"
        command = [
            "cargo",
            "test",
            "--manifest-path",
            str(crate_manifest),
            "--test",
            path.stem,
            "--",
            "--include-ignored",
        ]
    elif path.suffix == ".py":
        command = [
            sys.executable,
            "-X",
            "utf8",
            "-m",
            "pytest",
            str(path),
            "-q",
        ]
    else:
        return (
            STATE_PENDING,
            f"no runner is defined for {path.suffix or 'suffixless'} paths",
        )

    try:
        completed = subprocess.run(
            command,
            cwd=str(repo_root),
            capture_output=True,
            text=True,
            timeout=RUN_TIMEOUT_SECONDS,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return (STATE_PENDING, f"runner unavailable: {exc}")

    if completed.returncode == 0:
        return (STATE_PASSED, "recorded run exited 0")

    return (
        STATE_FAILED,
        f"recorded run exited {completed.returncode}",
    )


Runner = Callable[[str, Path], "tuple[str, str]"]


def evidence_log_target(
    repo_root: Path,
    evidence_log_path: str,
) -> Path | None:
    """Resolve a repo-relative evidence log path, or None when it escapes."""

    candidate = Path(evidence_log_path)

    if candidate.is_absolute() or ".." in candidate.parts:
        return None

    root = repo_root.resolve()

    try:
        target = (root / candidate).resolve()
        target.relative_to(root)
    except (OSError, ValueError):
        return None

    return target


def validate_gate_evidence(
    gate: dict[str, Any],
    repo_root: Path,
) -> str | None:
    """Return why a Passed claim is not substantiated offline, or None."""

    if not any(_is_nonempty_string(gate.get(key)) for key in EVIDENCE_KEYS):
        return "Passed gate has no evidence"

    log_path = gate.get("evidence_log_path")

    if log_path is not None:
        target = evidence_log_target(repo_root, str(log_path))

        if target is None:
            return "evidence_log_path escapes the repository"

        if not target.is_file():
            return f"evidence_log_path does not exist: {log_path}"

    return None


def evaluate_gate(
    gate: dict[str, Any],
    repo_root: Path,
    mentions: dict[str, list[str]],
    excluded: set[str],
    runner: Runner | None = None,
) -> dict[str, Any]:
    """Classify one registry gate into exactly one of the four states."""

    gate_id = str(gate.get("id", "<invalid>"))
    planned_path = str(gate.get("planned_test_path", ""))
    declared_status = str(gate.get("status", "<invalid>"))

    result = {
        "id": gate_id,
        "kind": str(gate.get("verification_kind", "<invalid>")),
        "planned_test_path": planned_path,
        "declared_status": declared_status,
        "state": STATE_PATH_MISSING,
        "failure_kind": None,
        "detail": "",
        "mentions": mentioned_outside_exclusions(
            gate_id,
            mentions,
            excluded,
        ),
    }

    if planned_path in excluded:
        # An excluded path can never be evidence. A Passed claim on it is a
        # lie; a Pending one is simply not the work that is still missing.
        result["state"] = (
            STATE_FAILED if declared_status == "Passed" else STATE_PENDING
        )

        if declared_status == "Passed":
            result["failure_kind"] = FAILURE_EVIDENCE

        result["detail"] = "planned_test_path is listed in exclusions"
        return result

    if declared_status == "Failed":
        # A declared failure is a real failure even when the test file is
        # gone: the registry records that this gate did not pass.
        result["state"] = STATE_FAILED
        result["failure_kind"] = FAILURE_DECLARED
        result["detail"] = "registry declares Failed"
        return result

    target = repo_root / planned_path

    if not target.is_file():
        if declared_status == "Passed":
            result["state"] = STATE_FAILED
            result["failure_kind"] = FAILURE_EVIDENCE
            result["detail"] = "Passed gate planned_test_path does not exist"
        else:
            result["state"] = STATE_PATH_MISSING
            result["detail"] = (
                "planned_test_path does not exist; gate remains pending"
            )

        return result

    if declared_status == "Passed":
        problem = validate_gate_evidence(gate, repo_root)

        if problem is not None:
            result["state"] = STATE_FAILED
            result["failure_kind"] = FAILURE_EVIDENCE
            result["detail"] = problem
            return result

        if runner is None:
            result["state"] = STATE_PROVEN
            result["detail"] = "registry evidence is structurally valid"
            return result

        state, detail = runner(planned_path, repo_root)

        if state != STATE_PASSED:
            result["state"] = STATE_FAILED
            result["failure_kind"] = FAILURE_RUNNER
            result["detail"] = detail
            return result

        result["state"] = STATE_PROVEN
        result["detail"] = "registry evidence valid and test execution passed"
        return result

    # Schema validation leaves Pending as the only remaining status.
    if runner is None:
        result["state"] = STATE_PENDING
        result["detail"] = (
            "all tests are #[ignore]d and no run is recorded"
            if ignored_only(target)
            else "planned test exists but is not proven"
        )
        return result

    state, detail = runner(planned_path, repo_root)

    if state != STATE_PASSED:
        result["state"] = STATE_FAILED
        result["failure_kind"] = FAILURE_RUNNER
        result["detail"] = detail
        return result

    # A green run is not persisted evidence: the registry still says Pending.
    result["state"] = STATE_PENDING
    result["detail"] = "test passed, but the registry records no evidence"
    return result


def evaluate_gates(
    data: Any,
    repo_root: Path,
    runner: Runner | None = None,
    scan: bool = True,
) -> list[dict[str, Any]]:
    """Classify every gate in a registry; never fabricates a PASSED state."""

    gates = data.get("gates", []) if isinstance(data, dict) else []
    excluded = exclusion_paths(data)
    mentions = discover_rt_mentions(repo_root) if scan else {}

    for gate_id in EXPECTED_IDS:
        mentions.setdefault(gate_id, [])

    results: list[dict[str, Any]] = []

    if not isinstance(gates, list):
        return results

    for gate in gates:
        if not isinstance(gate, dict):
            continue

        results.append(
            evaluate_gate(gate, repo_root, mentions, excluded, runner)
        )

    return results


def state_counts(results: list[dict[str, Any]]) -> dict[str, int]:
    """Count gates per state, keyed by lower-case state name."""
    counts = {
        "proven": 0,
        "pending": 0,
        "failed": 0,
        "path_missing": 0,
    }

    for result in results:
        counts[result["state"].lower()] += 1

    return counts


def summary_line(results: list[dict[str, Any]]) -> str:
    """Render the one-line machine-greppable RT tally."""
    counts = state_counts(results)
    return (
        f"RT SUMMARY: proven={counts['proven']}/{len(results)} "
        f"pending={counts['pending']} "
        f"failed={counts['failed']} "
        f"path_missing={counts['path_missing']}"
    )


def state_exit_code(results: list[dict[str, Any]]) -> int:
    """Map gate outcomes to exit codes; unfinished work is not a failure."""

    if any(
        result.get("failure_kind") in {FAILURE_RUNNER, FAILURE_DECLARED}
        for result in results
    ):
        return EXIT_FAILED

    if any(
        result.get("failure_kind") == FAILURE_EVIDENCE
        for result in results
    ):
        return EXIT_INVALID_REGISTRY

    return EXIT_OK


def print_summary(
    errors: list[str],
    results: list[dict[str, Any]] | None = None,
) -> None:
    """Print gate rows, the four-state tally, and numbered diagnostics."""

    print("ID      STATE          DECLARED       KIND              PLANNED_TEST_PATH")

    for result in results or []:
        print(
            f"{result['id']:<7} "
            f"{result['state']:<14} "
            f"{result.get('declared_status', '?'):<14} "
            f"{result['kind']:<17} "
            f"{result['planned_test_path']}"
        )

        if result["detail"]:
            print(f"        note: {result['detail']}")

    if results is not None:
        print()
        print(summary_line(results))

    if errors:
        print()
        print("ERRORS")

        for number, error in enumerate(errors, start=1):
            print(f"{number}. {error}")

    if results and not errors:
        counts = state_counts(results)
        total = len(results)

        print()

        if counts["failed"]:
            print(
                "RT gate evaluation: FAILED "
                f"(proven={counts['proven']}/{total} "
                f"failed={counts['failed']})"
            )
        elif counts["proven"] == total:
            print(f"RT gate evaluation: PASS ({total}/{total} proven)")
        else:
            not_ready = counts["pending"] + counts["path_missing"]
            print(
                "RT gate evaluation: NOT READY "
                f"(proven={counts['proven']}/{total} "
                f"pending={not_ready})"
            )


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

    failures = run_state_self_test()

    if failures:
        print("STATE SELF-TEST FAILED")

        for number, failure in enumerate(failures, start=1):
            print(f"{number}. {failure}")

        return 1

    print("SELF-TEST OK")
    return 0


def run_state_self_test() -> list[str]:
    """Exercise the four-state classifier against a throwaway tree."""

    failures: list[str] = []

    def check(
        name: str,
        condition: bool,
        detail: str = "",
    ) -> None:
        if not condition:
            failures.append(f"{name}: {detail}".strip(": "))

    with tempfile.TemporaryDirectory() as raw_root:
        root = Path(raw_root)

        # 1. Nothing landed: every gate is PATH_MISSING, and that is not a
        #    failure -- unfinished work must not fail the check.
        missing = evaluate_gates(make_valid_fixture(), root, scan=False)
        counts = state_counts(missing)

        check(
            "all missing state",
            counts["path_missing"] == len(EXPECTED_IDS),
            f"counts={counts}",
        )
        check(
            "all missing summary",
            summary_line(missing)
            == "RT SUMMARY: proven=0/20 pending=0 failed=0 "
            "path_missing=20",
            summary_line(missing),
        )
        check(
            "all missing exit",
            state_exit_code(missing) == EXIT_OK,
            f"exit={state_exit_code(missing)}",
        )

        # 2. An excluded path is never evidence, even when it mentions RT-01.
        scenarios = root / "crates/bmcp-server/tests/rt_scenarios.rs"
        scenarios.parent.mkdir(parents=True, exist_ok=True)
        scenarios.write_text(
            "#[test]\nfn rt_01_readiness_only_after_bind() {}\n",
            encoding="utf-8",
        )

        excluded_registry = make_valid_fixture()
        excluded_registry["exclusions"] = [
            {
                "path": "crates/bmcp-server/tests/rt_scenarios.rs",
                "reason": "rt_01..rt_17 are a different namespace",
                "not_evidence_for": [
                    f"RT-{number:02d}" for number in range(1, 18)
                ],
            }
        ]

        excluded_results = evaluate_gates(excluded_registry, root)

        check(
            "excluded file is not evidence",
            excluded_results[0]["state"] == STATE_PATH_MISSING,
            excluded_results[0]["state"],
        )
        check(
            "excluded mention is dropped",
            excluded_results[0]["mentions"] == [],
            str(excluded_results[0]["mentions"]),
        )

        excluded_as_plan = make_valid_fixture()
        excluded_as_plan["exclusions"] = excluded_registry["exclusions"]
        excluded_as_plan["gates"][0]["planned_test_path"] = (
            "crates/bmcp-server/tests/rt_scenarios.rs"
        )
        excluded_as_plan_results = evaluate_gates(excluded_as_plan, root)

        check(
            "excluded planned path is not a pass",
            excluded_as_plan_results[0]["state"] == STATE_PENDING,
            excluded_as_plan_results[0]["state"],
        )

        # 3. Files exist but nothing ran: PENDING, never PROVEN.
        present = make_valid_fixture()

        for gate in present["gates"]:
            target = root / gate["planned_test_path"]
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("# placeholder\n", encoding="utf-8")

        not_run = evaluate_gates(present, root, scan=False)
        counts = state_counts(not_run)

        check(
            "existing path is pending",
            counts["pending"] == len(EXPECTED_IDS),
            f"counts={counts}",
        )
        check(
            "pending is not proven",
            counts["proven"] == 0,
            f"proven={counts['proven']}",
        )
        check(
            "pending exit",
            state_exit_code(not_run) == EXIT_OK,
            f"exit={state_exit_code(not_run)}",
        )

        # 4. A recorded failing run is a real failure.
        def failing_runner(
            planned_path: str,
            repo_root: Path,
        ) -> tuple[str, str]:
            if planned_path == present["gates"][0]["planned_test_path"]:
                return (STATE_FAILED, "recorded run exited 101")

            return (STATE_PASSED, "recorded run exited 0")

        failed = evaluate_gates(present, root, runner=failing_runner, scan=False)

        check(
            "failure exit",
            state_exit_code(failed) == EXIT_FAILED,
            f"exit={state_exit_code(failed)}",
        )
        check(
            "failure counted",
            state_counts(failed)["failed"] == 1,
            str(state_counts(failed)),
        )

        # 5. A green run alone does not make a Pending gate PROVEN.
        def passing_runner(
            planned_path: str,
            repo_root: Path,
        ) -> tuple[str, str]:
            return (STATE_PASSED, "recorded run exited 0")

        ran_pending = evaluate_gates(
            present, root, runner=passing_runner, scan=False
        )

        check(
            "green run stays pending",
            state_counts(ran_pending)["pending"] == len(EXPECTED_IDS),
            str(state_counts(ran_pending)),
        )
        check(
            "green pending exit",
            state_exit_code(ran_pending) == EXIT_OK,
            f"exit={state_exit_code(ran_pending)}",
        )

        # 6. A substantiated Passed claim is the only route to PROVEN.
        proven_registry = make_valid_fixture()

        for gate in proven_registry["gates"]:
            gate["status"] = "Passed"
            gate["evidence_run_url"] = "https://example.test/runs/1"

        proven = evaluate_gates(
            proven_registry, root, runner=passing_runner, scan=False
        )

        check(
            "all proven exit",
            state_exit_code(proven) == EXIT_OK,
            f"exit={state_exit_code(proven)}",
        )
        check(
            "all proven summary",
            summary_line(proven)
            == "RT SUMMARY: proven=20/20 pending=0 failed=0 "
            "path_missing=0",
            summary_line(proven),
        )

        # 7. A Passed claim whose test file vanished is a violation, not a
        #    missing file: it must exit 1, never 0 and never 3.
        broken_claim = make_valid_fixture()
        broken_claim["gates"][0]["status"] = "Passed"
        broken_claim["gates"][0]["evidence_run_url"] = (
            "https://example.test/runs/1"
        )
        broken_claim["gates"][0]["planned_test_path"] = "absent/rt_01.py"

        broken = evaluate_gates(broken_claim, root, scan=False)

        check(
            "unsubstantiated claim state",
            broken[0]["state"] == STATE_FAILED,
            broken[0]["state"],
        )
        check(
            "unsubstantiated claim exit",
            state_exit_code(broken) == EXIT_INVALID_REGISTRY,
            f"exit={state_exit_code(broken)}",
        )

    return failures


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
        "--repo-root",
        type=Path,
        default=Path(__file__).resolve().parents[2],
        help="Repository root the planned_test_path values resolve against.",
    )

    parser.add_argument(
        "--run",
        action="store_true",
        help=(
            "Execute every existing planned test path. Without this flag no "
            "gate is executed and a Pending gate stays PENDING; only a Passed "
            "gate with valid evidence is PROVEN."
        ),
    )

    parser.add_argument(
        "--self-test",
        action="store_true",
        help="Run in-memory validator fixture tests without reading files.",
    )

    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Execute the registry validator and the four-state gate report."""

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
        return EXIT_FILE_ERROR
    except (OSError, UnicodeError) as exc:
        print(
            f"E_FILE_READ: Cannot read registry file "
            f"{args.file}: {exc}",
            file=sys.stderr,
        )
        return EXIT_FILE_ERROR
    except json.JSONDecodeError as exc:
        print(
            f"E_INVALID_JSON: Invalid JSON in {args.file}: "
            f"line {exc.lineno}, column {exc.colno}: {exc.msg}",
            file=sys.stderr,
        )
        return EXIT_FILE_ERROR

    errors = validate_registry(data)

    if errors:
        print_summary(errors)
        return EXIT_INVALID_REGISTRY

    results = evaluate_gates(
        data,
        args.repo_root.resolve(),
        runner=run_test_path if args.run else None,
    )

    print_summary(errors, results)

    return state_exit_code(results)


if __name__ == "__main__":
    raise SystemExit(main())
