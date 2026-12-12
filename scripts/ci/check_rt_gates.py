#!/usr/bin/env python3
"""Validate the RT-01..RT-20 Red-Team acceptance gate registry.

Evidence policy:
- A gate row carries no status and no run URL. Gate state is derived from a
  live run, never read from the registry, so the registry holds one truth only.
- `evidence_log_path`, when present, must be a non-empty string.

The validator reports all discoverable schema and evidence errors rather
than stopping at the first invalid gate.

Four-state gate evaluation (AID-2026-838):

A registry row that merely names a `planned_test_path` proves nothing. A gate
declares its evidence as `planned_test_paths` (one or more candidate files)
and optionally `case_names` / `case_name_pattern`; discovery reads the
`#[test]` / `#[tokio::test]` functions those files declare and prints the
concrete target path plus case name it matched. Every gate is reported in
exactly one of four states, and only a state that came from an actual run of
the matched cases may be PASSED:

    PATH_MISSING  no declared candidate file exists in the tree
    NOT_RUNNABLE  a candidate exists but no matching case was discovered, or
                  cases were discovered but no run was recorded (or the
                  matched cases never actually executed)
    FAILED        a recorded run exited non-zero
    PASSED        a recorded run exited zero *and* every matched case ran

A file being present is *not* a pass. Nothing is executed unless `--run` is
given, so the default report of a tree whose RT tests have not landed is
PATH_MISSING or NOT_RUNNABLE, never PASSED. `--run` proves execution from the
libtest `test <name> ... ok` lines, so a zero-test exit 0 is never PASSED.

`--run` alone is not enough to turn this gate green: CI has to invoke it, and
the run has to be recorded. `--report <path>` writes a JSON record of that run
(schema_version, commit SHA, timestamp, per-gate command/exit code/state) for
the workflow to upload as an artifact. The report is an output only -- no
existing report is ever read, so a PASSED report from another commit cannot
make the current tree pass.

Registered pending baseline (AID-2026-984, tightened by AID-2026-860):

An approved plan item that is not implemented yet may be *registered* in the
`registered_pending` block, one entry per gate, carrying `path`, `reason`,
`owner_track` and `expires_on`. A registered gate whose state is PATH_MISSING
or NOT_RUNNABLE is *labelled* REGISTERED_PENDING, printed with its reason and
expiry -- but the label is an annotation, never a state change.

A registration is not a pass and not an exit-code waiver. The underlying
PATH_MISSING or NOT_RUNNABLE is still counted (so `path_missing` stays at its
true value next to `registered_pending`) and still decides the exit code: a
baseline of twenty registered-but-absent gates prints
`passed=0 ... path_missing=20 registered_pending=20` and exits 5.

Registration is not a widening. It fails, loudly, when:

    - the entry has expired (`today >= expires_on`): the gate falls back to
      its real state, so exit 5/4 apply again -- no silent renewal;
    - the gate is now PASSED: the entry is stale and must be deleted, which
      keeps the baseline shrink-only;
    - the gate actually FAILED: a recorded failing run is never excused.

Anything not registered keeps the four-state exit codes below unchanged, so a
newly missing or newly unrunnable gate is still red.

The `exclusions` block in the registry lists paths that must never count as
evidence for a gate, even when a test name inside them matches. Discovery
skips excluded paths entirely, so `crates/bmcp-server/tests/rt_scenarios.rs`
(`rt_01..rt_17`, a different namespace) cannot be read as RT-01..RT-17.

Exit codes:
    0: Every gate PASSED; a registration never produces this code.
    1: Registry validation or evidence errors, or a stale baseline entry
       (a registered gate that is now PASSED).
    2: Registry file missing, unreadable, or invalid JSON.
    3: At least one gate FAILED in a recorded run.
    4: No FAILED gate, but at least one NOT_RUNNABLE gate, registered or not.
    5: No FAILED or NOT_RUNNABLE gate, but at least one PATH_MISSING gate,
       registered or not.

REGISTERED_PENDING gates are reported, counted and explained, but they are
never PASSED and never mask a red: the label and the real state are both
counted, and the real state decides the exit code.
"""

from __future__ import annotations

import argparse
import ast
import datetime
import json


import argparse
import json
import sys
from pathlib import Path

try:
    from rt_gates.constants import (
        ALLOWED_GATE_KEYS,
        ALLOWED_TOP_LEVEL_KEYS,
        ALLOWED_VERIFICATION_KINDS,
        DIAGNOSTIC_TAIL_LINES,
        EVIDENCE_KEYS,
        EXCLUSION_KEYS,
        EXIT_CODE_BY_STATE,
        EXIT_FAILED,
        EXIT_FILE_ERROR,
        EXIT_INVALID_REGISTRY,
        EXIT_NOT_RUNNABLE,
        EXIT_OK,
        EXIT_PATH_MISSING,
        EXPECTED_IDS,
        EXPECTED_TOP_LEVEL_KEYS,
        EXPIRY_PATTERN,
        FIXED_MUST_NOT_CLAIM,
        ISSUE_PATTERN,
        LIBTEST_FAILED_CASE_PATTERN,
        LIBTEST_FAILED_RESULT_PATTERN,
        LIBTEST_RUNNING_PATTERN,
        MAX_RUST_BUILD_ATTEMPTS,
        REGISTRABLE_STATES,
        REGISTRATION_KEYS,
        REPORT_SCHEMA_VERSION,
        REQUIRED_GATE_KEYS,
        RT_MENTION_PATTERN,
        RUN_TIMEOUT_SECONDS,
        RUST_BUILD_FAILURE_MARKER,
        RUST_TEST_PATTERN,
        SCANNED_SUFFIXES,
        SKIPPED_DIRECTORY_NAMES,
        STATE_FAILED,
        STATE_NOT_RUNNABLE,
        STATE_PASSED,
        STATE_PATH_MISSING,
        STATE_REGISTERED_PENDING,
        STATES,
        UNKNOWN_COMMIT_SHA,
        CommitShaResolutionError,
        _extract_passed_rust_cases,
        extract_passed_rust_cases,
        resolve_commit_sha_strict,
    )
    from rt_gates.evaluator import (
        _classify_gate,
        apply_registration,
        build_report,
        evaluate_gate,
        evaluate_gates,
        git_commit_sha,
        print_summary,
        state_counts,
        state_exit_code,
        summary_line,
        write_report,
    )
    from rt_gates.registry import (
        _error,
        _is_iso_date,
        _is_nonempty_string,
        _is_relative_posix_path,
        exclusion_paths,
        registrations,
        validate_exclusions,
        validate_registered_pending,
        validate_registry,
        validation_exit_code,
    )
    from rt_gates.runner import (
        Runner,
        _combined_process_output,
        candidate_paths,
        case_selected,
        discover_gate_tests,
        discover_python_cases,
        discover_rt_mentions,
        discover_rust_cases,
        ignored_only,
        is_retryable_rust_build_failure,
        mentioned_outside_exclusions,
        report_subprocess_failure,
        run_discovered_tests,
        run_python_target,
        run_rust_target,
    )
    from rt_gates.self_test import (
        make_valid_fixture,
        run_self_test,
        run_state_self_test,
    )
except ImportError:  # pragma: no cover
    from scripts.ci.rt_gates.constants import (
        ALLOWED_GATE_KEYS,
        ALLOWED_TOP_LEVEL_KEYS,
        ALLOWED_VERIFICATION_KINDS,
        DIAGNOSTIC_TAIL_LINES,
        EVIDENCE_KEYS,
        EXCLUSION_KEYS,
        EXIT_CODE_BY_STATE,
        EXIT_FAILED,
        EXIT_FILE_ERROR,
        EXIT_INVALID_REGISTRY,
        EXIT_NOT_RUNNABLE,
        EXIT_OK,
        EXIT_PATH_MISSING,
        EXPECTED_IDS,
        EXPECTED_TOP_LEVEL_KEYS,
        EXPIRY_PATTERN,
        FIXED_MUST_NOT_CLAIM,
        ISSUE_PATTERN,
        LIBTEST_FAILED_CASE_PATTERN,
        LIBTEST_FAILED_RESULT_PATTERN,
        LIBTEST_RUNNING_PATTERN,
        MAX_RUST_BUILD_ATTEMPTS,
        REGISTRABLE_STATES,
        REGISTRATION_KEYS,
        REPORT_SCHEMA_VERSION,
        REQUIRED_GATE_KEYS,
        RT_MENTION_PATTERN,
        RUN_TIMEOUT_SECONDS,
        RUST_BUILD_FAILURE_MARKER,
        RUST_TEST_PATTERN,
        SCANNED_SUFFIXES,
        SKIPPED_DIRECTORY_NAMES,
        STATE_FAILED,
        STATE_NOT_RUNNABLE,
        STATE_PASSED,
        STATE_PATH_MISSING,
        STATE_REGISTERED_PENDING,
        STATES,
        UNKNOWN_COMMIT_SHA,
        CommitShaResolutionError,
        _extract_passed_rust_cases,
        extract_passed_rust_cases,
        resolve_commit_sha_strict,
    )
    from scripts.ci.rt_gates.evaluator import (
        _classify_gate,
        apply_registration,
        build_report,
        evaluate_gate,
        evaluate_gates,
        git_commit_sha,
        print_summary,
        state_counts,
        state_exit_code,
        summary_line,
        write_report,
    )
    from scripts.ci.rt_gates.registry import (
        _error,
        _is_iso_date,
        _is_nonempty_string,
        _is_relative_posix_path,
        exclusion_paths,
        registrations,
        validate_exclusions,
        validate_registered_pending,
        validate_registry,
        validation_exit_code,
    )
    from scripts.ci.rt_gates.runner import (
        Runner,
        _combined_process_output,
        candidate_paths,
        case_selected,
        discover_gate_tests,
        discover_python_cases,
        discover_rt_mentions,
        discover_rust_cases,
        ignored_only,
        is_retryable_rust_build_failure,
        mentioned_outside_exclusions,
        report_subprocess_failure,
        run_discovered_tests,
        run_python_target,
        run_rust_target,
    )
    from scripts.ci.rt_gates.self_test import (
        make_valid_fixture,
        run_self_test,
        run_state_self_test,
    )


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
            "gate can be PASSED; existing paths report NOT_RUNNABLE."
        ),
    )

    parser.add_argument(
        "--report",
        type=Path,
        default=None,
        help=(
            "Write the four-state run report as JSON to this path. The "
            "report is an output only: no existing report is ever read."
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
        runner=run_discovered_tests if args.run else None,
    )

    stale = [
        _error(
            "E_BASELINE_STALE",
            f"{result['id']} is registered in registered_pending but its "
            "planned test now PASSES; delete the entry (shrink-only).",
        )
        for result in results
        if result.get("stale_registration")
    ]

    print_summary(stale, results)

    if stale:
        return EXIT_INVALID_REGISTRY

    exit_code = state_exit_code(results)

    if args.report is not None:
        try:
            report = build_report(results, args.repo_root.resolve(), exit_code)
        except CommitShaResolutionError as exc:
            print(
                f"E_UNKNOWN_COMMIT_SHA: {exc}",
                file=sys.stderr,
            )
            return EXIT_FILE_ERROR
        write_report(args.report, report)

    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
