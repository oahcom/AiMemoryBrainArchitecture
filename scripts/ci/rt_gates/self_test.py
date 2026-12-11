"""In-memory fixture self-tests for the RT-01..RT-20 gate validator."""

from __future__ import annotations

import datetime
from datetime import date
import sys
import tempfile
from pathlib import Path
from typing import Any

from .constants import (
    EXPECTED_IDS,
    EXIT_FAILED,
    EXIT_INVALID_REGISTRY,
    EXIT_NOT_RUNNABLE,
    EXIT_OK,
    EXIT_PATH_MISSING,
    FIXED_MUST_NOT_CLAIM,
    REPORT_SCHEMA_VERSION,
    STATE_FAILED,
    STATE_NOT_RUNNABLE,
    STATE_PASSED,
    STATE_PATH_MISSING,
    STATE_REGISTERED_PENDING,
)
from .evaluation import (
    build_report,
    evaluate_gates,
    state_counts,
    state_exit_code,
    summary_line,
)
from .registry import validate_registry, validation_exit_code


def make_valid_fixture() -> dict[str, Any]:
    """Build a valid minimal in-memory registry fixture."""

    gates = []

    for number, gate_id in enumerate(EXPECTED_IDS, start=1):
        gates.append(
            {
                "id": gate_id,
                "title": f"Fixture gate {number}",
                "primary_issues": ["#2180"],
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

    duplicate_id = make_valid_fixture()
    duplicate_id["gates"][1]["id"] = "RT-01"

    cases.append(
        (
            "duplicate id",
            duplicate_id,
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

        # 1. Nothing landed: every gate is PATH_MISSING, exit 5.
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
            == "RT SUMMARY: passed=0 failed=0 not_runnable=0 "
            "path_missing=20 registered_pending=0",
            summary_line(missing),
        )
        check(
            "all missing exit",
            state_exit_code(missing) == EXIT_PATH_MISSING,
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
            "excluded planned path is not runnable evidence",
            excluded_as_plan_results[0]["state"] == STATE_PATH_MISSING,
            excluded_as_plan_results[0]["state"],
        )

        # 3. Files exist but nothing ran: NOT_RUNNABLE, never PASSED.
        present = make_valid_fixture()

        for gate in present["gates"]:
            target = root / gate["planned_test_path"]
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("def test_fixture_case():\n    assert True\n", encoding="utf-8")

        not_runnable = evaluate_gates(present, root, scan=False)
        counts = state_counts(not_runnable)

        check(
            "existing path is not runnable",
            counts["not_runnable"] == len(EXPECTED_IDS),
            f"counts={counts}",
        )
        check(
            "not runnable is not passed",
            counts["passed"] == 0,
            f"passed={counts['passed']}",
        )
        check(
            "not runnable exit",
            state_exit_code(not_runnable) == EXIT_NOT_RUNNABLE,
            f"exit={state_exit_code(not_runnable)}",
        )

        # 4. A recorded failing run outranks every not-ready state.
        def failing_runner(
            discovered: list[tuple[str, str]],
            repo_root: Path,
        ) -> tuple[str, str]:
            first_path = present["gates"][0]["planned_test_path"]

            if any(path == first_path for path, _ in discovered):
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

        # 5. Only a fully recorded passing tree exits 0.
        def passing_runner(
            discovered: list[tuple[str, str]],
            repo_root: Path,
        ) -> tuple[str, str]:
            return (STATE_PASSED, "recorded run exited 0")

        passed = evaluate_gates(present, root, runner=passing_runner, scan=False)

        check(
            "all passed exit",
            state_exit_code(passed) == EXIT_OK,
            f"exit={state_exit_code(passed)}",
        )
        check(
            "all passed summary",
            summary_line(passed)
            == "RT SUMMARY: passed=20 failed=0 not_runnable=0 "
            "path_missing=0 registered_pending=0",
            summary_line(passed),
        )

        # 6. A live registration labels a missing plan item as pending, never
        #    as PASSED, and never turns the exit code green (AID-2026-860):
        #    the missing path is still counted and still exits 5.
        registered_registry = make_valid_fixture()
        registered_registry["registered_pending"] = [
            {
                "path": gate["planned_test_path"],
                "reason": "approved plan item, not implemented yet",
                "owner_track": gate["id"],
                "expires_on": "2027-01-31",
            }
            for gate in registered_registry["gates"]
        ]

        registered = evaluate_gates(
            registered_registry,
            root / "registered-missing",
            scan=False,
            today=date(2026, 12, 3),
        )
        registered_counts = state_counts(registered)

        check(
            "registered is pending only",
            registered_counts["registered_pending"] == len(EXPECTED_IDS)
            and registered_counts["passed"] == 0,
            f"counts={registered_counts}",
        )
        check(
            "registered keeps path_missing visible",
            registered_counts["path_missing"] == len(EXPECTED_IDS),
            f"counts={registered_counts}",
        )
        check(
            "registered exits path missing",
            state_exit_code(registered) == EXIT_PATH_MISSING,
            f"exit={state_exit_code(registered)}",
        )
        check(
            "registered summary shows both counts",
            summary_line(registered)
            == "RT SUMMARY: passed=0 failed=0 not_runnable=0 "
            "path_missing=20 registered_pending=20",
            summary_line(registered),
        )

        # 6b. The same entries over existing-but-unrun files stay red at 4.
        present_root = root / "present"

        for gate in registered_registry["gates"]:
            target = present_root / gate["planned_test_path"]
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("# placeholder\n", encoding="utf-8")

        registered_present = evaluate_gates(
            registered_registry,
            present_root,
            scan=False,
            today=date(2026, 12, 3),
        )
        registered_present_counts = state_counts(registered_present)

        check(
            "registered present is still not runnable",
            registered_present_counts["not_runnable"] == len(EXPECTED_IDS)
            and registered_present_counts["registered_pending"]
            == len(EXPECTED_IDS),
            f"counts={registered_present_counts}",
        )
        check(
            "registered present exits not runnable",
            state_exit_code(registered_present) == EXIT_NOT_RUNNABLE,
            f"exit={state_exit_code(registered_present)}",
        )

        # 7. The same entries, one day past expiry, are red again.
        expired = evaluate_gates(
            registered_registry,
            root,
            scan=False,
            today=date(2027, 2, 1),
        )

        check(
            "expired registration is not pending",
            state_counts(expired)["registered_pending"] == 0,
            f"counts={state_counts(expired)}",
        )
        check(
            "expired registration exits nonzero",
            state_exit_code(expired)
            in (EXIT_PATH_MISSING, EXIT_NOT_RUNNABLE),
            f"exit={state_exit_code(expired)}",
        )

        # 8. A registered gate that now passes is a stale baseline entry.
        stale = evaluate_gates(
            registered_registry,
            root,
            runner=passing_runner,
            scan=False,
            today=date(2026, 12, 3),
        )

        check(
            "stale registration is flagged",
            all(result.get("stale_registration") for result in stale),
            "stale_registration missing",
        )

        # 9. An unregistered gate keeps the old red even next to a baseline.
        mixed_registry = make_valid_fixture()
        mixed_registry["registered_pending"] = [
            {
                "path": mixed_registry["gates"][0]["planned_test_path"],
                "reason": "approved plan item, not implemented yet",
                "owner_track": "RT-01",
                "expires_on": "2027-01-31",
            }
        ]

        mixed = evaluate_gates(
            mixed_registry,
            root,
            scan=False,
            today=date(2026, 12, 3),
        )

        check(
            "unregistered gap stays red",
            state_counts(mixed)["registered_pending"] == 1
            and state_exit_code(mixed) != EXIT_OK,
            f"counts={state_counts(mixed)} "
            f"exit={state_exit_code(mixed)}",
        )

    return failures

