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
import sys
import tempfile
import unittest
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
    """Create every planned_test_path as an empty placeholder file."""
    for row in registry["gates"]:
        target = root / row["planned_test_path"]
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("// placeholder\n", encoding="utf-8")

def fixture_baseline(
    registry: dict,
    states: dict[str, str] | None = None,
) -> dict:
    """Build a baseline whose entries mirror the fixture registry."""
    states = states or {}

    return {
        "schema_version": 1,
        "source": "scripts/ci/test_check_rt_gates.py",
        "entries": [
            {
                "id": row["id"],
                "state": states.get(row["id"], "path_missing"),
                "planned_test_path": row["planned_test_path"],
            }
            for row in registry["gates"]
        ],
    }

def fixture_results(
    registry: dict,
    state: str = gate.STATE_PATH_MISSING,
) -> list[dict]:
    """Build synthetic evaluation results without a runner or a tree."""
    return [
        {
            "id": row["id"],
            "kind": row["verification_kind"],
            "planned_test_path": row["planned_test_path"],
            "state": state,
            "detail": "synthetic result",
            "mentions": [],
        }
        for row in registry["gates"]
    ]

def write_inputs(
    root: Path,
    registry: dict,
    baseline: dict,
) -> tuple[Path, Path]:
    """Write temporary registry and baseline JSON files."""
    registry_path = root / "registry.json"
    baseline_path = root / "baseline.json"

    registry_path.write_text(
        json.dumps(registry, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    baseline_path.write_text(
        json.dumps(baseline, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    return registry_path, baseline_path

def invoke_default(
    registry_path: Path,
    baseline_path: Path,
    root: Path,
) -> tuple[int, str]:
    """Invoke default-mode main and capture stdout."""
    output = io.StringIO()

    with contextlib.redirect_stdout(output):
        code = gate.main(
            [
                "--file", str(registry_path),
                "--baseline", str(baseline_path),
                "--repo-root", str(root),
            ]
        )

    return code, output.getvalue()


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
            "RT SUMMARY: passed=0 failed=0 not_runnable=0 path_missing=20",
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

        def runner(planned_path: str, repo_root: Path) -> tuple[str, str]:
            if planned_path == registry["gates"][0]["planned_test_path"]:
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

        def runner(planned_path: str, repo_root: Path) -> tuple[str, str]:
            return (gate.STATE_PASSED, "recorded run exited 0")

        with tempfile.TemporaryDirectory() as raw_root:
            root = Path(raw_root)
            materialise(root, registry)
            results = gate.evaluate_gates(registry, root, runner=runner)

        counts = gate.state_counts(results)

        self.assertEqual(counts["passed"], 20)
        self.assertEqual(gate.state_exit_code(results), 0)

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


class PendingRatchetTest(unittest.TestCase):
    """The default mode must tolerate frozen debt and reject every change."""

    def test_exact_pending_set_passes(self) -> None:
        registry = fixture_registry()
        baseline = fixture_baseline(registry)

        self.assertEqual(
            gate.ratchet_violations(fixture_results(registry), baseline),
            [],
        )

        with tempfile.TemporaryDirectory() as raw_root:
            root = Path(raw_root)
            registry_path, baseline_path = write_inputs(
                root, registry, baseline,
            )
            code, output = invoke_default(
                registry_path, baseline_path, root,
            )

        self.assertEqual(code, 0, output)
        self.assertIn("RT pending ratchet: PASS", output)
        self.assertIn("pending=20, baseline=20", output)
        self.assertIn("passed=0", output)

    def test_new_pending_fails(self) -> None:
        registry = fixture_registry()
        baseline = fixture_baseline(registry)

        drifted = fixture_results(registry)
        drifted[0]["planned_test_path"] = (
            "crates/fixture/tests/unexpected_drift_rt_01.rs"
        )
        drift = gate.ratchet_violations(drifted, baseline)

        self.assertEqual(len(drift), 1, drift)
        self.assertTrue(drift[0].startswith("E_RATCHET_NEW_PENDING:"))
        self.assertIn("pending drift", drift[0])

        # A gate the baseline does not know at all is new pending debt too.
        del baseline["entries"][0]
        new_pending = gate.ratchet_violations(
            fixture_results(registry), baseline,
        )

        self.assertEqual(len(new_pending), 1, new_pending)
        self.assertTrue(new_pending[0].startswith("E_RATCHET_NEW_PENDING:"))
        self.assertIn("is new pending", new_pending[0])

        with tempfile.TemporaryDirectory() as raw_root:
            root = Path(raw_root)
            registry_path, baseline_path = write_inputs(
                root, registry, baseline,
            )
            code, output = invoke_default(
                registry_path, baseline_path, root,
            )

        self.assertEqual(code, 1, output)
        self.assertIn("E_RATCHET_NEW_PENDING:", output)
        self.assertIn("RT pending ratchet: FAIL", output)

    def test_resolved_gate_returning_to_pending_fails_distinctly(self) -> None:
        registry = fixture_registry()
        baseline = fixture_baseline(registry, {"RT-01": "resolved"})

        violations = gate.ratchet_violations(
            fixture_results(registry), baseline,
        )

        self.assertEqual(len(violations), 1, violations)
        self.assertTrue(violations[0].startswith("E_RATCHET_REGRESSED:"))
        self.assertIn("regressed from resolved", violations[0])
        self.assertFalse(any(
            error.startswith("E_RATCHET_NEW_PENDING:")
            for error in violations
        ))

        with tempfile.TemporaryDirectory() as raw_root:
            root = Path(raw_root)
            registry_path, baseline_path = write_inputs(
                root, registry, baseline,
            )
            code, output = invoke_default(
                registry_path, baseline_path, root,
            )

        self.assertEqual(code, 1, output)
        self.assertIn("E_RATCHET_REGRESSED:", output)
        self.assertNotIn("E_RATCHET_NEW_PENDING:", output)

    def test_passed_gate_requires_shortening_the_baseline(self) -> None:
        registry = fixture_registry()
        baseline = fixture_baseline(registry)

        def passing_runner(planned_path: str, repo_root: Path) -> tuple[str, str]:
            return (gate.STATE_PASSED, "recorded run exited 0")

        with tempfile.TemporaryDirectory() as raw_root:
            root = Path(raw_root)
            materialise(root, registry)
            results = gate.evaluate_gates(
                registry, root, runner=passing_runner, scan=False,
            )

        self.assertEqual(gate.state_counts(results)["passed"], 20)

        violations = gate.ratchet_violations(results, baseline)

        self.assertEqual(len(violations), 20, violations)
        self.assertTrue(all(
            error.startswith("E_RATCHET_BASELINE_STALE:")
            for error in violations
        ))
        self.assertIn("shorten the baseline", violations[0])

    def test_missing_baseline_is_a_file_error(self) -> None:
        registry = fixture_registry()

        with tempfile.TemporaryDirectory() as raw_root:
            root = Path(raw_root)
            registry_path = root / "registry.json"
            registry_path.write_text(
                json.dumps(registry), encoding="utf-8",
            )

            stderr = io.StringIO()

            with contextlib.redirect_stderr(stderr):
                code = gate.main(
                    [
                        "--file", str(registry_path),
                        "--baseline", str(root / "missing.json"),
                        "--repo-root", str(root),
                    ]
                )

        self.assertEqual(code, 2)
        self.assertIn("E_FILE_MISSING:", stderr.getvalue())

    def test_invalid_baseline_json_is_a_file_error(self) -> None:
        registry = fixture_registry()

        with tempfile.TemporaryDirectory() as raw_root:
            root = Path(raw_root)
            registry_path = root / "registry.json"
            baseline_path = root / "baseline.json"
            registry_path.write_text(
                json.dumps(registry), encoding="utf-8",
            )
            baseline_path.write_text("{invalid json", encoding="utf-8")

            stderr = io.StringIO()

            with contextlib.redirect_stderr(stderr):
                code = gate.main(
                    [
                        "--file", str(registry_path),
                        "--baseline", str(baseline_path),
                        "--repo-root", str(root),
                    ]
                )

        self.assertEqual(code, 2)
        self.assertIn("E_INVALID_JSON:", stderr.getvalue())

    def test_baseline_schema_errors_are_reported(self) -> None:
        registry = fixture_registry()
        baseline = fixture_baseline(registry)
        baseline["entries"][1]["id"] = "RT-01"
        baseline["entries"][2]["state"] = "PASSED"
        baseline["entries"][3]["planned_test_path"] = "../escape.rs"

        errors = gate.validate_baseline(baseline, registry)

        self.assertTrue(any(
            error.startswith("E_BASELINE_DUPLICATE_ID:")
            for error in errors
        ))
        self.assertTrue(any(
            error.startswith("E_BASELINE_STATE:") for error in errors
        ))
        self.assertTrue(any(
            error.startswith("E_BASELINE_PATH:") for error in errors
        ))

        baseline = fixture_baseline(registry)
        baseline["entries"][0]["planned_test_path"] = (
            "crates/fixture/tests/wrong_path.rs"
        )

        errors = gate.validate_baseline(baseline, registry)

        self.assertTrue(any(
            error.startswith("E_BASELINE_PATH_MISMATCH:")
            for error in errors
        ))

    def test_real_baseline_matches_the_real_registry(self) -> None:
        """The checked-in baseline must describe today's registry exactly."""
        registry = json.loads(
            (CI_DIR / "rt_gates.json").read_text(encoding="utf-8")
        )
        baseline = json.loads(
            (CI_DIR / "rt_gates_pending_baseline.json").read_text(
                encoding="utf-8",
            )
        )

        self.assertEqual(gate.validate_baseline(baseline, registry), [])

        results = gate.evaluate_gates(registry, REPO)

        self.assertEqual(
            gate.ratchet_violations(results, baseline),
            [],
        )

        # Whatever the baseline says, no gate may be PASSED without --run.
        self.assertEqual(gate.state_counts(results)["passed"], 0)


if __name__ == "__main__":
    unittest.main()
