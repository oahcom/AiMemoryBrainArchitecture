#!/usr/bin/env python3
"""Self-check for check_rt_gates.py's four-state gate report (AID-2026-838).

The property under test is the one the registry used to hide: a row naming a
`planned_test_path` is not evidence, and only a recorded run may be PASSED.

Each case builds a throwaway tree and drives the classifier directly, so the
cases state what the gate promises rather than what today's repository happens
to contain -- except `test_excluded_rt_scenarios_is_not_evidence`, which reads
the real registry on purpose, because the exclusion has to hold there.
"""

import contextlib
import io
import json
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from datetime import date
from pathlib import Path

CI_DIR = Path(__file__).resolve().parent
REPO = CI_DIR.parent.parent

sys.path.insert(0, str(CI_DIR))

import check_rt_gates as gate  # noqa: E402


def fixture_registry() -> dict:
    """A schema-valid RT-01..RT-20 registry whose paths are all absent."""
    return {
        "version": 1,
        "source": "research_reports/ARCH_FREEZE_2180_2186_V3.md",
        "gates": [
            {
                "id": f"RT-{number:02d}",
                "title": f"Fixture gate {number}",
                "primary_issues": ["#2180"],
                "status": "Pending",
                "verification_kind": "unit_test",
                "planned_test_path": f"crates/fixture/tests/rt_{number:02d}.rs",
                "must_not_claim": gate.FIXED_MUST_NOT_CLAIM,
            }
            for number in range(1, 21)
        ],
    }


def materialise(root: Path, registry: dict) -> None:
    """Create every planned_test_path as a real Rust test target."""
    for row in registry["gates"]:
        target = root / row["planned_test_path"]
        target.parent.mkdir(parents=True, exist_ok=True)
        case = row["id"].lower().replace("-", "_") + "_case"
        target.write_text(
            f"#[test]\nfn {case}() {{}}\n",
            encoding="utf-8",
        )


def registry_with_registrations(registry: dict, expires_on: str) -> dict:
    """Register every gate in `registry` as approved-but-unimplemented."""
    registry = dict(registry)
    registry["registered_pending"] = [
        {
            "path": row["planned_test_path"],
            "reason": "approved plan item, not implemented yet",
            "owner_track": row["id"],
            "expires_on": expires_on,
        }
        for row in registry["gates"]
    ]
    return registry


class FourStateGateTest(unittest.TestCase):
    def test_all_twenty_missing_report_summary_and_exit(self) -> None:
        with tempfile.TemporaryDirectory() as raw_root:
            results = gate.evaluate_gates(
                fixture_registry(),
                Path(raw_root),
                scan=False,
            )

        counts = gate.state_counts(results)

        self.assertEqual(counts["path_missing"], 20)
        self.assertEqual(counts["passed"], 0)
        self.assertEqual(
            gate.summary_line(results),
            "RT SUMMARY: passed=0 failed=0 not_runnable=0 "
            "path_missing=20 registered_pending=0",
        )
        self.assertEqual(gate.state_exit_code(results), 5)

    def test_excluded_rt_scenarios_is_not_evidence(self) -> None:
        """The real registry must never read rt_scenarios.rs as RT evidence."""
        import json

        registry = json.loads(
            (CI_DIR / "rt_gates.json").read_text(encoding="utf-8")
        )
        excluded = gate.exclusion_paths(registry)

        self.assertIn(
            "crates/bmcp-server/tests/rt_scenarios.rs",
            excluded,
        )
        self.assertEqual(gate.validate_registry(registry), [])

        results = gate.evaluate_gates(registry, REPO)

        self.assertEqual(len(results), 20)

        for result in results:
            self.assertNotIn(
                "crates/bmcp-server/tests/rt_scenarios.rs",
                result["mentions"],
                f"{result['id']} counted the excluded scenario file",
            )
            self.assertNotEqual(result["state"], gate.STATE_PASSED)

        # Even when the excluded file exists and its names match, a gate
        # pointed at it is missing evidence, not runnable evidence.
        shadowed = fixture_registry()
        shadowed["exclusions"] = registry["exclusions"]
        shadowed["gates"][0]["planned_test_path"] = (
            "crates/bmcp-server/tests/rt_scenarios.rs"
        )

        shadowed_result = gate.evaluate_gates(shadowed, REPO, scan=False)[0]

        self.assertEqual(shadowed_result["state"], gate.STATE_PATH_MISSING)

    def test_existing_but_not_run_is_not_runnable(self) -> None:
        registry = fixture_registry()

        with tempfile.TemporaryDirectory() as raw_root:
            root = Path(raw_root)
            materialise(root, registry)
            results = gate.evaluate_gates(registry, root, scan=False)

        counts = gate.state_counts(results)

        self.assertEqual(counts["not_runnable"], 20)
        self.assertEqual(counts["passed"], 0)
        self.assertEqual(gate.state_exit_code(results), 4)

    def test_all_ignored_rust_file_is_not_runnable(self) -> None:
        registry = fixture_registry()

        with tempfile.TemporaryDirectory() as raw_root:
            root = Path(raw_root)
            materialise(root, registry)

            ignored = root / registry["gates"][0]["planned_test_path"]
            ignored.write_text(
                "#[test]\n#[ignore]\nfn rt_01_only() {}\n",
                encoding="utf-8",
            )

            first = gate.evaluate_gates(registry, root, scan=False)[0]

        self.assertEqual(first["state"], gate.STATE_NOT_RUNNABLE)
        self.assertIn("#[ignore]", first["detail"])

    def test_failed_run_exits_nonzero(self) -> None:
        registry = fixture_registry()

        def runner(
            discovered: list[tuple[str, str]],
            repo_root: Path,
        ) -> tuple[str, str]:
            first = registry["gates"][0]["planned_test_path"]

            if any(path == first for path, _ in discovered):
                return (gate.STATE_FAILED, "recorded run exited 101")

            return (gate.STATE_PASSED, "recorded run exited 0")

        with tempfile.TemporaryDirectory() as raw_root:
            root = Path(raw_root)
            materialise(root, registry)
            results = gate.evaluate_gates(registry, root, runner=runner)

        self.assertEqual(gate.state_counts(results)["failed"], 1)
        self.assertEqual(gate.state_exit_code(results), 3)

    def test_all_passed_exits_zero(self) -> None:
        registry = fixture_registry()

        def runner(
            discovered: list[tuple[str, str]],
            repo_root: Path,
        ) -> tuple[str, str]:
            return (gate.STATE_PASSED, "recorded run exited 0")

        with tempfile.TemporaryDirectory() as raw_root:
            root = Path(raw_root)
            materialise(root, registry)
            results = gate.evaluate_gates(registry, root, runner=runner)

        counts = gate.state_counts(results)

        self.assertEqual(counts["passed"], 20)
        self.assertEqual(gate.state_exit_code(results), 0)

    def test_registered_pending_unexpired_exits_nonzero(self) -> None:
        """A registration labels a gate; it never turns an absent file green.

        AID-2026-860: twenty registered-but-absent plan items must still print
        `path_missing=20` next to `registered_pending=20` and exit 5.
        """
        registry = fixture_registry()

        with tempfile.TemporaryDirectory() as raw_root:
            results = gate.evaluate_gates(
                registry_with_registrations(registry, "2027-01-31"),
                Path(raw_root),
                scan=False,
                today=date(2026, 12, 3),
            )

        counts = gate.state_counts(results)

        self.assertEqual(counts["registered_pending"], 20)
        self.assertEqual(counts["passed"], 0)
        self.assertEqual(counts["path_missing"], 20)
        self.assertEqual(gate.state_exit_code(results), 5)
        self.assertEqual(
            gate.summary_line(results),
            "RT SUMMARY: passed=0 failed=0 not_runnable=0 "
            "path_missing=20 registered_pending=20",
        )
        for result in results:
            self.assertEqual(result["state"], gate.STATE_REGISTERED_PENDING)
            self.assertEqual(result["pending_state"], gate.STATE_PATH_MISSING)

    def test_registered_pending_over_existing_file_is_not_runnable(self) -> None:
        """An existing-but-unrun registered path is NOT_RUNNABLE, still red."""
        registry = fixture_registry()

        with tempfile.TemporaryDirectory() as raw_root:
            root = Path(raw_root)
            materialise(root, registry)
            results = gate.evaluate_gates(
                registry_with_registrations(registry, "2027-01-31"),
                root,
                scan=False,
                today=date(2026, 12, 3),
            )

        counts = gate.state_counts(results)

        self.assertEqual(counts["registered_pending"], 20)
        self.assertEqual(counts["not_runnable"], 20)
        self.assertEqual(counts["passed"], 0)
        self.assertEqual(gate.state_exit_code(results), 4)
        self.assertEqual(
            gate.summary_line(results),
            "RT SUMMARY: passed=0 failed=0 not_runnable=20 "
            "path_missing=0 registered_pending=20",
        )

    def test_registered_pending_does_not_hide_a_real_pass(self) -> None:
        """A recorded PASSED run is counted as passed next to a baseline."""
        registry = fixture_registry()
        registry["gates"][0]["planned_test_path"] = "fixture_tests/rt_01_ok.py"

        def runner(planned_path: str, repo_root: Path) -> tuple[str, str]:
            return (gate.STATE_PASSED, "recorded run exited 0")

        baseline = registry_with_registrations(registry, "2027-01-31")
        baseline["registered_pending"] = [
            entry
            for entry in baseline["registered_pending"]
            if entry["path"] != registry["gates"][0]["planned_test_path"]
        ]

        with tempfile.TemporaryDirectory() as raw_root:
            root = Path(raw_root)
            target = root / registry["gates"][0]["planned_test_path"]
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("def test_ok():\n    assert True\n", "utf-8")

            results = gate.evaluate_gates(
                baseline,
                root,
                runner=runner,
                scan=False,
                today=date(2026, 12, 3),
            )

        counts = gate.state_counts(results)

        self.assertEqual(counts["passed"], 1)
        self.assertEqual(results[0]["state"], gate.STATE_PASSED)
        self.assertEqual(counts["registered_pending"], 19)
        self.assertEqual(counts["path_missing"], 19)
        self.assertEqual(gate.state_exit_code(results), 5)
        self.assertIn("passed=1", gate.summary_line(results))

    def test_registered_pending_expired_exits_nonzero(self) -> None:
        """An expired registration falls back to the real state: red again."""
        registry = fixture_registry()

        with tempfile.TemporaryDirectory() as raw_root:
            results = gate.evaluate_gates(
                registry_with_registrations(registry, "2027-01-31"),
                Path(raw_root),
                scan=False,
                today=date(2027, 2, 1),
            )

        counts = gate.state_counts(results)

        self.assertEqual(counts["registered_pending"], 0)
        self.assertEqual(counts["path_missing"], 20)
        self.assertEqual(gate.state_exit_code(results), 5)
        for result in results:
            self.assertIn("registration expired", result["detail"])
            self.assertNotIn("pending_state", result)

    def test_unregistered_missing_gate_stays_red(self) -> None:
        """Registration must not widen: it covers only the paths it names."""
        registry = registry_with_registrations(fixture_registry(), "2027-01-31")
        registry["registered_pending"].pop()

        with tempfile.TemporaryDirectory() as raw_root:
            results = gate.evaluate_gates(
                registry,
                Path(raw_root),
                scan=False,
                today=date(2026, 12, 3),
            )

        counts = gate.state_counts(results)

        self.assertEqual(counts["registered_pending"], 19)
        self.assertEqual(counts["path_missing"], 20)
        self.assertEqual(gate.state_exit_code(results), 5)

    def test_registered_but_passed_gate_is_stale(self) -> None:
        """A gate that now passes must lose its entry (shrink-only baseline)."""
        registry = registry_with_registrations(fixture_registry(), "2027-01-31")

        with tempfile.TemporaryDirectory() as raw_root:
            root = Path(raw_root)
            materialise(root, registry)
            results = gate.evaluate_gates(
                registry,
                root,
                runner=lambda discovered, repo_root: (
                    gate.STATE_PASSED,
                    "recorded run exited 0",
                ),
                scan=False,
                today=date(2026, 12, 3),
            )

        self.assertTrue(
            all(result.get("stale_registration") for result in results)
        )

    def test_malformed_registration_is_a_registry_error(self) -> None:
        registry = registry_with_registrations(fixture_registry(), "2027-01-31")
        registry["registered_pending"][0]["owner_track"] = "RT-99"
        registry["registered_pending"][1]["expires_on"] = "2027-13-01"
        registry["registered_pending"][2]["path"] = "../escape.rs"

        errors = gate.validate_registry(registry)

        self.assertTrue(
            any(
                error.startswith("E_REGISTRATION_OWNER_TRACK:")
                for error in errors
            )
        )
        self.assertTrue(
            any(
                error.startswith("E_REGISTRATION_EXPIRY:")
                for error in errors
            )
        )
        self.assertTrue(
            any(
                error.startswith("E_REGISTRATION_PATH:")
                for error in errors
            )
        )

    def test_malformed_exclusion_is_a_registry_error(self) -> None:
        registry = fixture_registry()
        registry["exclusions"] = [
            {
                "path": "../escape.rs",
                "reason": "",
                "not_evidence_for": ["RT-99"],
            }
        ]

        errors = gate.validate_registry(registry)

        self.assertTrue(
            any(error.startswith("E_EXCLUSION_PATH:") for error in errors)
        )
        self.assertTrue(
            any(error.startswith("E_EXCLUSION_REASON:") for error in errors)
        )
        self.assertTrue(
            any(
                error.startswith("E_EXCLUSION_NOT_EVIDENCE_FOR:")
                for error in errors
            )
        )


class RunReportTest(unittest.TestCase):
    """`--run --report` must record what ran, and never read a report back."""

    def run_main(self, argv: list[str]) -> int:
        """Drive the CLI with stdout captured so failures stay readable."""
        buffer = io.StringIO()

        with contextlib.redirect_stdout(buffer):
            return gate.main(argv)

    def registry_file(self, root: Path, registry: dict) -> Path:
        path = root / "rt_gates.json"
        path.write_text(json.dumps(registry), encoding="utf-8")
        return path

    def test_report_records_real_head_and_schema(self) -> None:
        head = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=str(REPO),
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()

        with tempfile.TemporaryDirectory() as raw_root:
            root = Path(raw_root)
            report_path = root / "nested" / "rt-gates-report.json"
            code = self.run_main(
                [
                    "--file",
                    str(self.registry_file(root, fixture_registry())),
                    "--repo-root",
                    str(REPO),
                    "--report",
                    str(report_path),
                ]
            )
            report = json.loads(report_path.read_text(encoding="utf-8"))

        self.assertEqual(code, 5)
        self.assertEqual(report["schema_version"], gate.REPORT_SCHEMA_VERSION)
        self.assertEqual(report["commit_sha"], head)
        self.assertTrue(report["generated_at"].endswith("Z"))
        self.assertEqual(report["exit_code"], 5)
        self.assertEqual(
            report["summary"],
            {
                "passed": 0,
                "failed": 0,
                "not_runnable": 0,
                "path_missing": 20,
                "registered_pending": 0,
            },
        )
        self.assertEqual(len(report["gates"]), 20)
        self.assertEqual(
            sorted(report["gates"][0]),
            sorted(
                [
                    "id",
                    "planned_test_path",
                    "command",
                    "exit_code",
                    "state",
                    "duration_ms",
                    "attempts",
                ]
            ),
        )

    def test_missing_git_reports_unknown_sha(self) -> None:
        with tempfile.TemporaryDirectory() as raw_root:
            root = Path(raw_root)
            report_path = root / "rt-gates-report.json"
            self.run_main(
                [
                    "--file",
                    str(self.registry_file(root, fixture_registry())),
                    "--repo-root",
                    str(root),
                    "--report",
                    str(report_path),
                ]
            )
            report = json.loads(report_path.read_text(encoding="utf-8"))

        self.assertEqual(report["commit_sha"], gate.UNKNOWN_COMMIT_SHA)

    def test_unexecuted_gates_have_no_command_and_are_not_passed(self) -> None:
        registry = fixture_registry()

        with tempfile.TemporaryDirectory() as raw_root:
            root = Path(raw_root)
            materialise(root, registry)
            report_path = root / "rt-gates-report.json"
            code = self.run_main(
                [
                    "--file",
                    str(self.registry_file(root, registry)),
                    "--repo-root",
                    str(root),
                    "--report",
                    str(report_path),
                ]
            )
            report = json.loads(report_path.read_text(encoding="utf-8"))

        self.assertEqual(code, 4)

        for row in report["gates"]:
            self.assertIsNone(row["command"])
            self.assertIsNone(row["exit_code"])
            self.assertNotEqual(row["state"], gate.STATE_PASSED)

    def test_real_passing_test_is_passed(self) -> None:
        registry = fixture_registry()
        registry["gates"][0]["planned_test_path"] = "fixture_tests/rt_01_ok.py"

        with tempfile.TemporaryDirectory() as raw_root:
            root = Path(raw_root)
            target = root / registry["gates"][0]["planned_test_path"]
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(
                "def test_rt_01_ok():\n    assert True\n",
                encoding="utf-8",
            )

            report_path = root / "rt-gates-report.json"
            self.run_main(
                [
                    "--file",
                    str(self.registry_file(root, registry)),
                    "--repo-root",
                    str(root),
                    "--run",
                    "--report",
                    str(report_path),
                ]
            )
            first = json.loads(
                report_path.read_text(encoding="utf-8")
            )["gates"][0]

        self.assertEqual(first["state"], gate.STATE_PASSED)
        self.assertEqual(first["exit_code"], 0)
        self.assertIn("pytest", first["command"])
        self.assertGreaterEqual(first["duration_ms"], 0)

    def test_run_keeps_a_real_pass_beside_a_registered_baseline(self) -> None:
        """`--run`: a passing gate is PASSED; the baseline stays red, not green.

        AID-2026-860: 19 registered-but-absent gates must not hide the one
        gate that really ran, and must not turn the exit code green.
        """
        registry = fixture_registry()
        registry["gates"][0]["planned_test_path"] = "fixture_tests/rt_01_ok.py"

        baseline = registry_with_registrations(registry, "2027-01-31")
        baseline["registered_pending"] = [
            entry
            for entry in baseline["registered_pending"]
            if entry["path"] != registry["gates"][0]["planned_test_path"]
        ]

        with tempfile.TemporaryDirectory() as raw_root:
            root = Path(raw_root)
            target = root / registry["gates"][0]["planned_test_path"]
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(
                "def test_rt_01_ok():\n    assert True\n",
                encoding="utf-8",
            )

            report_path = root / "rt-gates-report.json"
            code = self.run_main(
                [
                    "--file",
                    str(self.registry_file(root, baseline)),
                    "--repo-root",
                    str(root),
                    "--run",
                    "--report",
                    str(report_path),
                ]
            )
            report = json.loads(report_path.read_text(encoding="utf-8"))

        self.assertEqual(code, 5)
        self.assertEqual(report["summary"]["passed"], 1)
        self.assertEqual(report["summary"]["registered_pending"], 19)
        self.assertEqual(report["summary"]["path_missing"], 19)
        self.assertEqual(report["gates"][0]["state"], gate.STATE_PASSED)
        self.assertTrue(
            all(
                row["state"] == gate.STATE_REGISTERED_PENDING
                for row in report["gates"][1:]
            )
        )

    def test_real_failing_test_is_failed_and_exits_three(self) -> None:
        registry = fixture_registry()
        registry["gates"][0]["planned_test_path"] = "fixture_tests/rt_01_bad.py"

        with tempfile.TemporaryDirectory() as raw_root:
            root = Path(raw_root)
            target = root / registry["gates"][0]["planned_test_path"]
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(
                "def test_rt_01_bad():\n    assert False\n",
                encoding="utf-8",
            )

            report_path = root / "rt-gates-report.json"
            code = self.run_main(
                [
                    "--file",
                    str(self.registry_file(root, registry)),
                    "--repo-root",
                    str(root),
                    "--run",
                    "--report",
                    str(report_path),
                ]
            )
            report = json.loads(report_path.read_text(encoding="utf-8"))

        self.assertEqual(code, 3)
        self.assertEqual(report["exit_code"], 3)
        self.assertEqual(report["gates"][0]["state"], gate.STATE_FAILED)
        self.assertNotEqual(report["gates"][0]["exit_code"], 0)

    def test_planted_passed_report_is_never_an_input(self) -> None:
        stale = {
            "schema_version": gate.REPORT_SCHEMA_VERSION,
            "commit_sha": "0" * 40,
            "generated_at": "2026-01-01T00:00:00Z",
            "summary": {
                "passed": 20,
                "failed": 0,
                "not_runnable": 0,
                "path_missing": 0,
            },
            "exit_code": 0,
            "gates": [
                {
                    "id": f"RT-{number:02d}",
                    "planned_test_path": f"crates/fixture/tests/rt_{number:02d}.rs",
                    "command": "cargo test --test rt",
                    "exit_code": 0,
                    "state": gate.STATE_PASSED,
                    "duration_ms": 1,
                }
                for number in range(1, 21)
            ],
        }

        with tempfile.TemporaryDirectory() as raw_root:
            root = Path(raw_root)
            registry = fixture_registry()

            # The stale report sits exactly where the CI artifact is written.
            planted = root / "rt-gates-report.json"
            planted.write_text(json.dumps(stale), encoding="utf-8")

            code = self.run_main(
                [
                    "--file",
                    str(self.registry_file(root, registry)),
                    "--repo-root",
                    str(root),
                    "--report",
                    str(planted),
                ]
            )
            fresh = json.loads(planted.read_text(encoding="utf-8"))

        self.assertEqual(code, 5)
        self.assertEqual(fresh["summary"]["passed"], 0)
        self.assertEqual(fresh["summary"]["path_missing"], 20)
        self.assertTrue(
            all(row["state"] == gate.STATE_PATH_MISSING for row in fresh["gates"])
        )


class DiscoveryTest(unittest.TestCase):
    """Evidence is discovered by test case name, not by exact file name."""

    def test_reads_test_and_tokio_test_attributes(self) -> None:
        with tempfile.TemporaryDirectory() as raw_root:
            target = Path(raw_root) / "sample.rs"
            target.write_text(
                "#[test]\nfn alpha() {}\n\n"
                "#[tokio::test]\nasync fn beta() {}\n\n"
                "fn ordinary_helper() {}\n",
                encoding="utf-8",
            )

            self.assertEqual(
                gate.discover_rust_cases(target),
                ["alpha", "beta"],
            )

    def test_legacy_planned_test_path_is_a_candidate(self) -> None:
        self.assertEqual(
            gate.candidate_paths({"planned_test_path": "tests/sample.rs"}),
            ["tests/sample.rs"],
        )

    def test_unknown_candidate_stays_path_missing(self) -> None:
        with tempfile.TemporaryDirectory() as raw_root:
            result = gate.evaluate_gate(
                {
                    "id": "RT-02",
                    "verification_kind": "integration_test",
                    "planned_test_path": "crates/example/tests/none.rs",
                    "planned_test_paths": [
                        "crates/example/tests/none.rs",
                    ],
                },
                Path(raw_root),
                {},
                set(),
            )

        self.assertEqual(result["state"], gate.STATE_PATH_MISSING)
        self.assertEqual(result["matched"], [])

    def test_existing_file_without_matching_case_is_not_ready(self) -> None:
        with tempfile.TemporaryDirectory() as raw_root:
            root = Path(raw_root)
            target = root / "crates/example/tests/sample.rs"
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(
                "#[test]\nfn unrelated() {}\n",
                encoding="utf-8",
            )

            result = gate.evaluate_gate(
                {
                    "id": "RT-02",
                    "verification_kind": "integration_test",
                    "planned_test_path": "crates/example/tests/sample.rs",
                    "case_names": ["required_case"],
                },
                root,
                {},
                set(),
            )

        self.assertEqual(result["state"], gate.STATE_NOT_RUNNABLE)
        self.assertEqual(result["matched"], [])

    def test_zero_case_never_passes_even_with_a_runner(self) -> None:
        with tempfile.TemporaryDirectory() as raw_root:
            root = Path(raw_root)
            target = root / "crates/example/tests/sample.rs"
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("// no tests here\n", encoding="utf-8")

            result = gate.evaluate_gate(
                {
                    "id": "RT-02",
                    "verification_kind": "integration_test",
                    "planned_test_path": "crates/example/tests/sample.rs",
                },
                root,
                {},
                set(),
                runner=lambda discovered, repo: (gate.STATE_PASSED, "x"),
            )

        self.assertEqual(result["state"], gate.STATE_NOT_RUNNABLE)

    def test_multi_path_candidates_report_target_and_case(self) -> None:
        with tempfile.TemporaryDirectory() as raw_root:
            root = Path(raw_root)
            first = root / "crates/example/tests/first.rs"
            second = root / "crates/example/tests/second.rs"
            first.parent.mkdir(parents=True, exist_ok=True)
            first.write_text("#[test]\nfn alpha() {}\n", encoding="utf-8")
            second.write_text("#[test]\nfn beta() {}\n", encoding="utf-8")

            result = gate.evaluate_gate(
                {
                    "id": "RT-02",
                    "verification_kind": "integration_test",
                    "planned_test_path": "crates/example/tests/first.rs",
                    "planned_test_paths": [
                        "crates/example/tests/first.rs",
                        "crates/example/tests/second.rs",
                    ],
                },
                root,
                {},
                set(),
            )

        self.assertEqual(result["state"], gate.STATE_NOT_RUNNABLE)
        self.assertEqual(
            result["matched"],
            [
                {"path": "crates/example/tests/first.rs", "case": "alpha"},
                {"path": "crates/example/tests/second.rs", "case": "beta"},
            ],
        )

    def test_candidate_keys_are_schema_validated(self) -> None:
        registry = fixture_registry()
        registry["gates"][0]["planned_test_paths"] = ["../escape.rs"]
        registry["gates"][1]["case_names"] = []
        registry["gates"][2]["case_name_pattern"] = "("

        errors = gate.validate_registry(registry)

        self.assertTrue(
            any(e.startswith("E_PLANNED_PATHS:") for e in errors)
        )
        self.assertTrue(any(e.startswith("E_CASE_NAMES:") for e in errors))
        self.assertTrue(
            any(e.startswith("E_CASE_NAME_PATTERN:") for e in errors)
        )


def list_target_cases(relative: str, repo_root: Path) -> tuple[bool, str]:
    """Enumerate one target's cases without running them."""

    if Path(relative).suffix == ".py":
        command = [
            sys.executable,
            "-X",
            "utf8",
            "-m",
            "pytest",
            "--collect-only",
            "-q",
            relative,
        ]
    else:
        parts = Path(relative).parts

        if len(parts) < 4 or parts[0] != "crates":
            return False, f"cannot map {relative} to crates/<crate>/tests/"

        command = [
            "cargo",
            "test",
            "--manifest-path",
            str(repo_root / parts[0] / parts[1] / "Cargo.toml"),
            "--test",
            Path(relative).stem,
            "--",
            "--list",
        ]

    try:
        completed = subprocess.run(
            command,
            cwd=str(repo_root),
            capture_output=True,
            text=True,
            timeout=gate.RUN_TIMEOUT_SECONDS,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return False, f"runner unavailable: {exc}"

    output = ((completed.stdout or "") + (completed.stderr or "")).strip()
    return completed.returncode == 0, output[-400:]


# Both spellings the repo's evidence records use: the raw log header
# (`# exit_code: 0`) and the index's prose line (`Exit 0 - 2 passed`).
EXIT_ZERO_RE = re.compile(r"(?:#\s*exit_code:|Exit)\s*0\b")


def evidence_violations(registry, repo_root):
    """A `Passed` row must cite evidence that exists and records exit 0."""

    violations = []

    for row in registry.get("gates", []):
        if row.get("status") != "Passed":
            continue

        gate_id = row.get("id")
        log = row.get("evidence_log_path")

        if not log:
            if not row.get("evidence_run_url"):
                violations.append(
                    f"{gate_id} is Passed with no evidence pointer"
                )
            continue

        path = repo_root / log

        if not path.is_file():
            violations.append(
                f"{gate_id} is Passed but evidence_log_path {log} is missing"
            )
        elif not EXIT_ZERO_RE.search(
            path.read_text(encoding="utf-8", errors="replace")
        ):
            violations.append(
                f"{gate_id} is Passed but {log} records no exit_code 0"
            )

    return violations


def passed_claim_violations(registry, repo_root, probe=list_target_cases):
    """Return one message per `Passed` row whose claim does not hold up."""

    excluded = gate.exclusion_paths(registry)
    violations = evidence_violations(registry, repo_root)

    for row in registry.get("gates", []):
        if row.get("status") != "Passed":
            continue

        gate_id = row.get("id")
        discovery = gate.discover_gate_tests(row, repo_root, excluded)

        if not discovery["existing"]:
            violations.append(
                f"{gate_id} is Passed but no planned_test_path exists: "
                f"{discovery['candidates']}"
            )
            continue

        if not discovery["discovered"]:
            violations.append(
                f"{gate_id} is Passed but {discovery['existing']} declares "
                "no matching test case"
            )
            continue

        for relative in discovery["existing"]:
            listed, output = probe(relative, repo_root)

            if not listed:
                violations.append(
                    f"{gate_id} is Passed but {relative} cannot list its "
                    f"cases: {output}"
                )

    return violations


class PassedClaimTest(unittest.TestCase):
    """`status: "Passed"` must name a test target that really runs.

    No classifier reads `status`, so the word cost nothing: six rows said
    `Passed` while no gate could reach PASSED. This makes it cost a target
    that exists, declares a matching case, and can list its cases. It proves
    runnability, not a run -- only `--run` proves that.
    """

    def test_live_registry_passed_rows_are_runnable(self) -> None:
        registry = json.loads(
            (CI_DIR / "rt_gates.json").read_text(encoding="utf-8")
        )

        self.assertEqual([], passed_claim_violations(registry, REPO))

    def test_passed_with_a_missing_target_fails(self) -> None:
        registry = fixture_registry()
        registry["gates"][0]["status"] = "Passed"
        registry["gates"][0]["evidence_log_path"] = (
            "scripts/ci/rt-evidence/rt-01-single-uow.log"
        )

        violations = passed_claim_violations(
            registry,
            REPO,
            probe=lambda relative, root: self.fail("probe of a missing target"),
        )

        self.assertTrue(violations, "a Passed row with no target must fail")
        self.assertIn("RT-01", violations[0])

    def test_passed_with_no_case_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            registry = fixture_registry()
            registry["gates"][0]["status"] = "Passed"
            registry["gates"][0]["evidence_log_path"] = "evidence.log"
            (root / "evidence.log").write_text(
                "# exit_code: 0\n",
                encoding="utf-8",
            )
            (root / "crates/fixture/tests").mkdir(parents=True)
            (root / registry["gates"][0]["planned_test_path"]).write_text(
                "fn helper() {}\n",
                encoding="utf-8",
            )

            violations = passed_claim_violations(
                registry,
                root,
                probe=lambda relative, repo: (True, ""),
            )

        self.assertTrue(violations, "a Passed row with no case must fail")
        self.assertIn("no matching test case", violations[0])

    def test_passed_with_a_listable_target_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            registry = fixture_registry()
            registry["gates"][0]["status"] = "Passed"
            registry["gates"][0]["evidence_log_path"] = "evidence.log"
            (root / "evidence.log").write_text(
                "# exit_code: 0\n",
                encoding="utf-8",
            )
            materialise(root, registry)

            violations = passed_claim_violations(
                registry,
                root,
                probe=lambda relative, repo: (True, "rt_01_case: test"),
            )

        self.assertEqual([], violations)

    def test_passed_without_an_evidence_record_fails(self) -> None:
        registry = fixture_registry()
        registry["gates"][0]["status"] = "Passed"

        violations = passed_claim_violations(
            registry,
            REPO,
            probe=lambda relative, root: (True, ""),
        )

        self.assertIn("no evidence pointer", violations[0])

    def test_passed_with_a_failed_evidence_record_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            registry = fixture_registry()
            registry["gates"][0]["status"] = "Passed"
            registry["gates"][0]["evidence_log_path"] = "evidence.log"
            (root / "evidence.log").write_text(
                "# exit_code: 1\n",
                encoding="utf-8",
            )

            violations = passed_claim_violations(
                registry,
                root,
                probe=lambda relative, repo: self.fail("evidence already failed"),
            )

        self.assertIn("records no exit_code 0", violations[0])

    def test_passed_with_a_failing_probe_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            registry = fixture_registry()
            registry["gates"][0]["status"] = "Passed"
            registry["gates"][0]["evidence_log_path"] = "evidence.log"
            (root / "evidence.log").write_text(
                "# exit_code: 0\n",
                encoding="utf-8",
            )
            materialise(root, registry)

            violations = passed_claim_violations(
                registry,
                root,
                probe=lambda relative, repo: (
                    False,
                    "error[E0432]: unresolved import",
                ),
            )

        self.assertTrue(violations)
        self.assertIn("cannot list its cases", violations[0])

    def test_pending_rows_are_never_probed(self) -> None:
        violations = passed_claim_violations(
            fixture_registry(),
            REPO,
            probe=lambda relative, root: self.fail("Pending row probed"),
        )

        self.assertEqual([], violations)


class RustBuildRetryTest(unittest.TestCase):
    """Build-only retry: the classifier must never re-run a real failure."""

    RELATIVE = (
        "crates/bmcp-server/tests/rt_04_evidence_construction.rs"
    )

    CASE = "rt_04_evidence_construction"

    def make_completed(
        self,
        returncode: int,
        stdout: str = "",
        stderr: str = "",
    ) -> subprocess.CompletedProcess:
        return subprocess.CompletedProcess(
            args=["cargo", "test"],
            returncode=returncode,
            stdout=stdout,
            stderr=stderr,
        )

    def run_target(self, responses):
        with tempfile.TemporaryDirectory() as raw_root:
            root = Path(raw_root)

            with (
                patch("subprocess.run", side_effect=responses) as mocked,
                patch("check_rt_gates.report_subprocess_failure"),
            ):
                result = gate.run_rust_target(
                    self.RELATIVE,
                    [self.CASE],
                    root,
                )

        return result, mocked.call_count

    def test_build_failure_retries_then_passes(self):
        build_failure = self.make_completed(
            101,
            stderr=(
                "error[E0308]: mismatched types\n"
                "error: could not compile `sample` "
                "(test \"rt_04_evidence_construction\") "
                "due to 1 previous error\n"
            ),
        )

        successful_test = self.make_completed(
            0,
            stdout=(
                "running 1 test\n"
                "test rt_04_evidence_construction ... ok\n"
                "test result: ok. 1 passed; 0 failed; 0 ignored\n"
            ),
        )

        result, calls = self.run_target([build_failure, successful_test])

        state, detail, command, exit_code, duration_ms, attempts = result

        self.assertEqual(state, gate.STATE_PASSED)
        self.assertEqual(exit_code, 0)
        self.assertEqual(calls, 2)
        self.assertEqual(len(attempts), 2)
        self.assertEqual(attempts[0]["classification"], "build_failure")
        self.assertTrue(attempts[0]["retry_scheduled"])
        self.assertEqual(attempts[1]["classification"], "success")
        self.assertFalse(attempts[1]["retry_scheduled"])

    def test_assertion_failure_does_not_retry(self):
        assertion_failure = self.make_completed(
            101,
            stdout=(
                "     Running tests/rt_04_evidence_construction.rs\n"
                "running 1 test\n"
                "test rt_04_evidence_construction ... FAILED\n"
                "failures:\n"
                "test result: FAILED. 0 passed; 1 failed; 0 ignored\n"
                "error: test failed, to rerun pass "
                "`--test rt_04_evidence_construction`\n"
            ),
        )

        result, calls = self.run_target([assertion_failure])

        state, detail, command, exit_code, duration_ms, attempts = result

        self.assertEqual(state, gate.STATE_FAILED)
        self.assertEqual(exit_code, 101)
        self.assertEqual(calls, 1)
        self.assertEqual(len(attempts), 1)
        self.assertFalse(attempts[0]["retry_scheduled"])
        self.assertEqual(
            attempts[0]["classification"],
            "test_or_non_build_failure",
        )

    def test_two_build_failures_remain_failed(self):
        failure = self.make_completed(
            101,
            stderr=(
                "error: could not compile `sample` "
                "(test \"rt_04_evidence_construction\") "
                "due to 1 previous error\n"
            ),
        )

        result, calls = self.run_target([failure, failure])

        state, detail, command, exit_code, duration_ms, attempts = result

        self.assertEqual(state, gate.STATE_FAILED)
        self.assertEqual(exit_code, 101)
        self.assertEqual(calls, 2)
        self.assertEqual(len(attempts), 2)
        self.assertTrue(attempts[0]["retry_scheduled"])
        self.assertFalse(attempts[1]["retry_scheduled"])
        self.assertEqual(
            [item["exit_code"] for item in attempts],
            [101, 101],
        )

    def test_ambiguous_exit_101_does_not_retry(self):
        ambiguous = self.make_completed(
            101,
            stderr="error: unexpected cargo failure\n",
        )

        result, calls = self.run_target([ambiguous])

        state, detail, command, exit_code, duration_ms, attempts = result

        self.assertEqual(state, gate.STATE_FAILED)
        self.assertEqual(exit_code, 101)
        self.assertEqual(calls, 1)
        self.assertFalse(attempts[0]["retry_scheduled"])

    def test_build_marker_after_libtest_started_does_not_retry(self):
        mixed = self.make_completed(
            101,
            stdout=(
                "running 1 test\n"
                "test rt_04_evidence_construction ... FAILED\n"
                "test result: FAILED. 0 passed; 1 failed\n"
                "error: could not compile `sample`\n"
            ),
        )

        result, calls = self.run_target([mixed])

        state, detail, command, exit_code, duration_ms, attempts = result

        self.assertEqual(state, gate.STATE_FAILED)
        self.assertEqual(calls, 1)
        self.assertFalse(attempts[0]["retry_scheduled"])

    def test_success_without_executed_case_is_not_passed(self):
        empty_success = self.make_completed(
            0,
            stdout="Finished `test` profile\n",
        )

        result, calls = self.run_target([empty_success])

        state, detail, command, exit_code, duration_ms, attempts = result

        self.assertEqual(state, gate.STATE_NOT_RUNNABLE)
        self.assertEqual(calls, 1)
        self.assertEqual(len(attempts), 1)

    def test_legacy_two_element_runner_keeps_empty_attempts(self):
        fixture = gate.make_valid_fixture()

        with tempfile.TemporaryDirectory() as raw_root:
            root = Path(raw_root)

            for row in fixture["gates"]:
                target = root / row["planned_test_path"]
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(
                    "#[test]\nfn fixture_case() {}\n",
                    encoding="utf-8",
                )

            def legacy_runner(discovered, repo_root):
                return (gate.STATE_PASSED, "legacy fake runner")

            results = gate.evaluate_gates(
                fixture,
                root,
                runner=legacy_runner,
                scan=False,
            )

        self.assertEqual(len(results), 20)

        for result in results:
            self.assertEqual(result["state"], gate.STATE_PASSED)
            self.assertEqual(result["attempts"], [])


if __name__ == "__main__":
    unittest.main()