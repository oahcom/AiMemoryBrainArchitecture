"""Subprocess runners and retry/failure reporting for Rust and Python RT targets."""

from __future__ import annotations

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
    LIBTEST_FAILED_CASE_PATTERN,
    LIBTEST_FAILED_RESULT_PATTERN,
    LIBTEST_RUNNING_PATTERN,
    MAX_RUST_BUILD_ATTEMPTS,
    RUN_TIMEOUT_SECONDS,
    RUST_BUILD_FAILURE_MARKER,
    STATE_FAILED,
    STATE_NOT_RUNNABLE,
    STATE_PASSED,
    _extract_passed_rust_cases,
)


def _dispatch_report_subprocess_failure(*args: Any, **kwargs: Any) -> None:
    facade = sys.modules.get("check_rt_gates")
    fn = getattr(facade, "report_subprocess_failure", None) if facade is not None else None
    if callable(fn) and fn is not report_subprocess_failure:
        fn(*args, **kwargs)
        return
    report_subprocess_failure(*args, **kwargs)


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
            _dispatch_report_subprocess_failure(relative, completed)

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
        _dispatch_report_subprocess_failure(relative, completed)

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


def run_discovered_tests(
    discovered: list[tuple[str, str]],
    repo_root: Path,
) -> tuple[Any, ...]:
    """Execute every discovered target and aggregate execution attempts."""
    grouped: dict[str, list[str]] = {}

    for relative, case_name in discovered:
        grouped.setdefault(relative, [])

        if case_name:
            grouped[relative].append(case_name)

    commands: list[str] = []
    duration_ms = 0
    all_attempts: list[dict[str, Any]] = []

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
            return (
                STATE_NOT_RUNNABLE,
                f"no runner is defined for {relative}",
                " && ".join(commands) or None,
                None,
                duration_ms,
                all_attempts,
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

        if state != STATE_PASSED:
            return (
                state,
                detail,
                " && ".join(commands) or None,
                exit_code,
                duration_ms,
                all_attempts,
            )

    return (
        STATE_PASSED,
        f"executed {len(discovered)} discovered case(s)",
        " && ".join(commands) or None,
        0,
        duration_ms,
        all_attempts,
    )


Runner = Callable[[list[tuple[str, str]], Path], "tuple[Any, ...]"]

