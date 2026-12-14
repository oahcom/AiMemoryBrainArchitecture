"""Test discovery and subprocess execution for RT-01..RT-20 gate checks."""

from __future__ import annotations

import ast
import os
import re
import shlex
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Callable

from .constants import (
    DIAGNOSTIC_TAIL_LINES,
    EXPECTED_IDS,
    LIBTEST_FAILED_CASE_PATTERN,
    LIBTEST_FAILED_RESULT_PATTERN,
    LIBTEST_RUNNING_PATTERN,
    MAX_RUST_BUILD_ATTEMPTS,
    RT_MENTION_PATTERN,
    RUN_TIMEOUT_SECONDS,
    RUST_BUILD_FAILURE_MARKER,
    RUST_TEST_PATTERN,
    SCANNED_SUFFIXES,
    SKIPPED_DIRECTORY_NAMES,
    STATE_FAILED,
    STATE_NOT_RUNNABLE,
    STATE_PASSED,
    _extract_passed_rust_cases,
)
from .registry import _is_nonempty_string

try:
    from rt_verdict_v2 import (
        EXIT_PASS as VERDICT_EXIT_PASS,
        EXIT_UNVERIFIED as VERDICT_EXIT_UNVERIFIED,
        check_ledger_freshness,
        compute_three_axis_verdict,
    )
except ImportError:  # pragma: no cover
    from scripts.ci.rt_verdict_v2 import (
        EXIT_PASS as VERDICT_EXIT_PASS,
        EXIT_UNVERIFIED as VERDICT_EXIT_UNVERIFIED,
        check_ledger_freshness,
        compute_three_axis_verdict,
    )


def _call_report_subprocess_failure(
    relative: str,
    completed: subprocess.CompletedProcess,
) -> Path:
    """Invoke report_subprocess_failure, honoring facade monkeypatches in tests."""
    for mod_name in ("check_rt_gates", "scripts.ci.check_rt_gates"):
        facade = sys.modules.get(mod_name)
        if facade is not None:
            fn = getattr(facade, "report_subprocess_failure", None)
            if fn is not None and fn is not report_subprocess_failure:
                return fn(relative, completed)
    return report_subprocess_failure(relative, completed)


def _combined_process_output(completed: subprocess.CompletedProcess) -> str:
    """Combine stdout and stderr without discarding either stream."""
    stdout = completed.stdout or ""
    stderr = completed.stderr or ""

    if isinstance(stdout, bytes):
        stdout = stdout.decode("utf-8", errors="replace")

    if isinstance(stderr, bytes):
        stderr = stderr.decode("utf-8", errors="replace")

    return (
        "[stdout]\n"
        + stdout
        + "\n[stderr]\n"
        + stderr
    )


def report_subprocess_failure(
    relative: str,
    completed: subprocess.CompletedProcess,
) -> None:
    """Persist complete failed subprocess output and print its final 40 lines."""
    output = _combined_process_output(completed)

    diagnostic_path: str | None = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            errors="replace",
            prefix="rt-gate-failure-",
            suffix=".log",
            delete=False,
        ) as diagnostic_file:
            diagnostic_file.write(output)
            diagnostic_file.flush()
            diagnostic_path = diagnostic_file.name
    except OSError as exc:
        print(
            f"RT DIAGNOSTIC: unable to persist subprocess output: {exc}",
            file=sys.stderr,
        )

    print(
        f"RT SUBPROCESS FAILED: {relative} "
        f"exit_code={completed.returncode}",
        file=sys.stderr,
    )

    if diagnostic_path is not None:
        print(
            f"RT FULL OUTPUT: {diagnostic_path}",
            file=sys.stderr,
        )

    lines = output.splitlines()

    print(
        f"RT OUTPUT TAIL (last {DIAGNOSTIC_TAIL_LINES} lines):",
        file=sys.stderr,
    )

    for line in lines[-DIAGNOSTIC_TAIL_LINES:]:
        print(line, file=sys.stderr)


def is_retryable_rust_build_failure(
    completed: subprocess.CompletedProcess,
) -> bool:
    """Return True only for positively identified pre-test build failures.

    A pass/fail verdict may not be retried, so this is fail-closed: Cargo must
    name a compile failure, and no libtest run marker may appear. A test that
    prints the marker string still executed, so it still never retries.
    """
    if completed.returncode == 0:
        return False

    output = _combined_process_output(completed)

    if RUST_BUILD_FAILURE_MARKER not in output:
        return False

    if LIBTEST_RUNNING_PATTERN.search(output):
        return False

    if LIBTEST_FAILED_CASE_PATTERN.search(output):
        return False

    if LIBTEST_FAILED_RESULT_PATTERN.search(output):
        return False

    return True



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


def candidate_paths(gate: dict[str, Any]) -> list[str]:
    """Return all declared evidence candidate paths (planned_test_path + planned_test_paths)."""
    candidates: list[str] = []
    legacy = gate.get("planned_test_path")
    if _is_nonempty_string(legacy):
        candidates.append(legacy)
    declared = gate.get("planned_test_paths")
    if isinstance(declared, list):
        candidates.extend(item for item in declared if _is_nonempty_string(item))
    return list(dict.fromkeys(candidates))


def discover_rust_cases(path: Path) -> list[str]:
    """Return the `#[test]`/`#[tokio::test]` case names a file declares."""
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return []

    return RUST_TEST_PATTERN.findall(text)


def discover_python_cases(path: Path) -> list[str]:
    """Return pytest functions named test_*, including TestCase methods."""
    try:
        source = path.read_text(encoding="utf-8")
        tree = ast.parse(source, filename=str(path))
    except (OSError, UnicodeError, SyntaxError):
        return []

    definitions = [
        node for node in ast.walk(tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and node.name.startswith("test_")
    ]
    return [
        node.name
        for node in sorted(definitions, key=lambda item: item.lineno)
    ]


def case_selected(gate: dict[str, Any], case_name: str) -> bool:
    """True when a declared case matches the gate's name filter."""
    names = gate.get("case_names")
    pattern = gate.get("case_name_pattern")

    if not names and not pattern:
        return True

    exact = isinstance(names, list) and case_name in names
    matched = (
        bool(pattern)
        and re.fullmatch(pattern, case_name) is not None
    )

    return exact or matched


def discover_gate_tests(
    gate: dict[str, Any],
    repo_root: Path,
    excluded: set[str],
) -> dict[str, Any]:
    """Locate concrete test targets and verify all declared case_names exist."""
    candidates = candidate_paths(gate)
    existing: list[str] = []
    excluded_paths: list[str] = []
    discovered: list[tuple[str, str]] = []
    for relative in candidates:
        if relative in excluded:
            excluded_paths.append(relative)
            continue
        target = repo_root / relative
        if not target.is_file():
            continue
        existing.append(relative)
        if target.suffix == ".rs":
            for name in discover_rust_cases(target):
                if case_selected(gate, name):
                    discovered.append((relative, name))
        elif target.suffix == ".py":
            for name in discover_python_cases(target):
                if case_selected(gate, name):
                    discovered.append((relative, name))
        else:
            discovered.append((relative, ""))
    declared_cases = [
        name for name in (gate.get("case_names") or []) if _is_nonempty_string(name)
    ]
    found_names = {case_name for _, case_name in discovered if case_name}
    missing_cases = [name for name in declared_cases if name not in found_names]
    missing_paths = [
        p for p in candidates if p not in existing and p not in excluded_paths
    ]
    return {
        "candidates": candidates,
        "existing": existing,
        "excluded": excluded_paths,
        "discovered": discovered,
        "missing_cases": missing_cases,
        "missing_paths": missing_paths,
    }


def run_rust_target(
    relative: str,
    cases: list[str],
    repo_root: Path,
) -> tuple[Any, ...]:
    """Run one Rust integration target with build-only retry."""
    parts = Path(relative).parts

    if len(parts) < 4 or parts[0] != "crates":
        return (
            STATE_NOT_RUNNABLE,
            "cannot map a Rust test path outside crates/<crate>/tests/",
            None,
            None,
            0,
            [],
        )

    manifest = repo_root / parts[0] / parts[1] / "Cargo.toml"
    command = [
        "cargo",
        "test",
        "--manifest-path",
        str(manifest),
        "--test",
        Path(relative).stem,
        "--",
        "--include-ignored",
        "--show-output",
    ]
    rendered = shlex.join(command)

    started = time.monotonic()
    attempts: list[dict[str, Any]] = []
    completed: subprocess.CompletedProcess | None = None

    for attempt_number in range(1, MAX_RUST_BUILD_ATTEMPTS + 1):
        attempt_started = time.monotonic()

        try:
            completed = subprocess.run(
                command,
                cwd=str(repo_root),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=RUN_TIMEOUT_SECONDS,
                check=False,
            )
        except (OSError, subprocess.SubprocessError) as exc:
            duration_ms = int(
                (time.monotonic() - started) * 1000
            )
            return (
                STATE_NOT_RUNNABLE,
                f"runner unavailable: {exc}",
                rendered,
                None,
                duration_ms,
                attempts,
            )

        attempt_duration_ms = int(
            (time.monotonic() - attempt_started) * 1000
        )

        retryable = is_retryable_rust_build_failure(completed)

        retry_scheduled = (
            retryable
            and attempt_number < MAX_RUST_BUILD_ATTEMPTS
        )

        if completed.returncode == 0:
            classification = "success"
        elif retryable:
            classification = "build_failure"
        else:
            classification = "test_or_non_build_failure"

        attempts.append(
            {
                "attempt": attempt_number,
                "exit_code": completed.returncode,
                "classification": classification,
                "retry_scheduled": retry_scheduled,
                "duration_ms": attempt_duration_ms,
                "stdout": completed.stdout or "",
                "stderr": completed.stderr or "",
            }
        )

        if completed.returncode != 0:
            _call_report_subprocess_failure(relative, completed)

        if not retry_scheduled:
            break

        print(
            f"RT BUILD RETRY: {relative} "
            f"attempt={attempt_number} "
            f"exit_code={completed.returncode} "
            f"next_attempt={attempt_number + 1}/"
            f"{MAX_RUST_BUILD_ATTEMPTS}"
        )

    duration_ms = int((time.monotonic() - started) * 1000)

    if completed is None:
        return (
            STATE_NOT_RUNNABLE,
            f"{relative}: no subprocess result recorded",
            rendered,
            None,
            duration_ms,
            attempts,
        )

    executed = _extract_passed_rust_cases(completed.stdout or "")

    if completed.returncode != 0:
        return (
            STATE_FAILED,
            (
                f"{relative}: recorded run exited "
                f"{completed.returncode} after "
                f"{len(attempts)} attempt(s)"
            ),
            rendered,
            completed.returncode,
            duration_ms,
            attempts,
        )

    if not cases:
        if executed:
            return (
                STATE_PASSED,
                f"{relative}: executed {len(executed)} case(s)",
                rendered,
                0,
                duration_ms,
                attempts,
            )

        return (
            STATE_NOT_RUNNABLE,
            f"{relative}: no test case executed",
            rendered,
            0,
            duration_ms,
            attempts,
        )

    missing = [
        name for name in cases
        if name not in executed
    ]

    if missing:
        return (
            STATE_NOT_RUNNABLE,
            f"{relative}: cases never executed: {', '.join(missing)}",
            rendered,
            0,
            duration_ms,
            attempts,
        )

    return (
        STATE_PASSED,
        f"{relative}: executed {', '.join(cases)}",
        rendered,
        0,
        duration_ms,
        attempts,
    )


def run_python_target(
    relative: str,
    cases: list[str],
    repo_root: Path,
) -> tuple[Any, ...]:
    """Run one pytest target; zero collected cases is never a pass."""
    command = [
        sys.executable,
        "-X",
        "utf8",
        "-m",
        "pytest",
        str(repo_root / relative),
        "-v",
    ]
    rendered = shlex.join(command)
    started = time.monotonic()

    try:
        completed = subprocess.run(
            command,
            cwd=str(repo_root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=RUN_TIMEOUT_SECONDS,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return (
            STATE_NOT_RUNNABLE,
            f"runner unavailable: {exc}",
            rendered,
            None,
            int((time.monotonic() - started) * 1000),
            [],
        )

    duration_ms = int((time.monotonic() - started) * 1000)

    if completed.returncode != 0:
        _call_report_subprocess_failure(relative, completed)

    if completed.returncode != 0:
        return (
            STATE_FAILED,
            f"{relative}: recorded run exited {completed.returncode}",
            rendered,
            completed.returncode,
            duration_ms,
            [{
                "attempt": 1,
                "exit_code": completed.returncode,
                "classification": "test_or_non_build_failure",
                "retry_scheduled": False,
                "duration_ms": duration_ms,
                "stdout": completed.stdout or "",
                "stderr": completed.stderr or "",
            }],
        )

    attempt = {
        "attempt": 1,
        "exit_code": completed.returncode,
        "classification": "success",
        "retry_scheduled": False,
        "duration_ms": duration_ms,
        "stdout": completed.stdout or "",
        "stderr": completed.stderr or "",
    }

    executed = set(re.findall(
        r"::(test_[A-Za-z0-9_]+)(?:\[[^\]]*\])?\s+PASSED",
        completed.stdout or "",
    ))
    missing = [name for name in cases if name not in executed]
    if missing:
        return (
            STATE_NOT_RUNNABLE,
            f"{relative}: pytest did not execute declared case(s): {', '.join(missing)}",
            rendered,
            0,
            duration_ms,
            [attempt],
        )

    if executed and re.search(r"\b[1-9]\d* passed\b", completed.stdout or ""):
        return (
            STATE_PASSED,
            f"{relative}: executed {', '.join(sorted(executed))}",
            rendered,
            0,
            duration_ms,
            [attempt],
        )

    return (
        STATE_NOT_RUNNABLE,
        f"{relative}: pytest executed no cases",
        rendered,
        0,
        duration_ms,
        [attempt],
    )


def _evaluate_three_axis_verdict(
    verdict_results: list[dict[str, Any]],
    repo_root: Path,
) -> tuple[int, dict[str, Any]]:
    """Compute fail-closed Layer-12 three-axis RT verdict v2 for executed targets."""
    verdict_counts = {
        "PASS": sum(1 for item in verdict_results if item["state"] == "PASS"),
        "FAIL": sum(1 for item in verdict_results if item["state"] == "FAIL"),
        "UNVERIFIED": sum(1 for item in verdict_results if item["state"] == "UNVERIFIED"),
        "unexpected_unverified": 0,
    }
    freshness, head_sha, ledger_sha, freshness_reason = check_ledger_freshness(
        repo_root,
        allow_ancestor_when_rt_unchanged=True,
    )
    return compute_three_axis_verdict(
        verdict_results,
        verdict_counts,
        head_sha=head_sha,
        ledger_sha=ledger_sha,
        freshness=freshness,
        freshness_reason=freshness_reason,
        strict_unverified=True,
        allow_stale_ledger=False,
        require_full_rt_suite=False,
    )


def run_discovered_tests(
    discovered: list[tuple[str, str]],
    repo_root: Path,
) -> tuple[Any, ...]:
    """Execute every discovered target, enforce Layer-12 rt_verdict_v2, and aggregate attempts."""
    grouped: dict[str, list[str]] = {}

    for relative, case_name in discovered:
        grouped.setdefault(relative, [])

        if case_name:
            grouped[relative].append(case_name)

    commands: list[str] = []
    duration_ms = 0
    all_attempts: list[dict[str, Any]] = []
    verdict_results: list[dict[str, Any]] = []

    for relative, cases in grouped.items():
        target = repo_root / relative

        if target.suffix == ".rs":
            record = run_rust_target(
                relative,
                cases,
                repo_root,
            )
        elif target.suffix == ".py":
            record = run_python_target(
                relative,
                cases,
                repo_root,
            )
        else:
            detail = f"no runner is defined for {relative}"
            verdict_results.append({"id": relative, "state": "UNVERIFIED", "reason": detail})
            _, verdict_payload = _evaluate_three_axis_verdict(verdict_results, repo_root)
            return (
                STATE_NOT_RUNNABLE,
                detail,
                " && ".join(commands) or None,
                None,
                duration_ms,
                all_attempts,
                verdict_payload,
            )

        state, detail, command, exit_code, spent, *extra = record

        target_attempts = extra[0] if extra else []

        if command:
            commands.append(command)

        duration_ms += spent

        for attempt in target_attempts:
            all_attempts.append(
                {
                    "target": relative,
                    **attempt,
                }
            )

        verdict_state = (
            "PASS"
            if state == STATE_PASSED
            else ("FAIL" if state == STATE_FAILED else "UNVERIFIED")
        )
        verdict_results.append({"id": relative, "state": verdict_state, "reason": detail})

        if state != STATE_PASSED:
            _, verdict_payload = _evaluate_three_axis_verdict(verdict_results, repo_root)
            return (
                state,
                detail,
                " && ".join(commands) or None,
                exit_code,
                duration_ms,
                all_attempts,
                verdict_payload,
            )

    verdict_exit_code, verdict_payload = _evaluate_three_axis_verdict(
        verdict_results,
        repo_root,
    )
    if verdict_exit_code != VERDICT_EXIT_PASS:
        blocked_state = (
            STATE_NOT_RUNNABLE
            if verdict_exit_code == VERDICT_EXIT_UNVERIFIED
            else STATE_FAILED
        )
        freshness = verdict_payload.get("evidence_freshness", "STALE")
        reason = verdict_payload.get("freshness_reason") or "empty or unverified verdict results"
        return (
            blocked_state,
            (
                f"rt_verdict_v2 blocked release "
                f"(gate_action={verdict_payload.get('gate_action')}, "
                f"evidence_freshness={freshness}): {reason}"
            ),
            " && ".join(commands) or None,
            verdict_exit_code,
            duration_ms,
            all_attempts,
            verdict_payload,
        )

    return (
        STATE_PASSED,
        (
            f"executed {len(discovered)} discovered case(s); "
            f"rt_verdict_v2={verdict_payload.get('gate_action')} "
            f"({verdict_payload.get('evidence_freshness')})"
        ),
        " && ".join(commands) or None,
        0,
        duration_ms,
        all_attempts,
        verdict_payload,
    )


Runner = Callable[[list[tuple[str, str]], Path], "tuple[Any, ...]"]
