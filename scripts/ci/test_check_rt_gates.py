#!/usr/bin/env python3
"""Self-check for check_rt_gates.py's four-state gate report (AID-2026-838).

The property under test is the one the registry used to hide: a row naming a
`planned_test_path` is not evidence, and only a run-backed, evidenced claim
may be PROVEN. The second property is the M20-RTGATES fix: unfinished work
(Pending / PATH_MISSING) is reported, not failed, while every unsubstantiated
Passed claim still fails.

Each case builds a throwaway tree and drives the classifier directly, so the
cases state what the gate promises rather than what today's repository happens
to contain -- except `test_excluded_rt_scenarios_is_not_evidence`, which reads
the real registry on purpose, because the exclusion has to hold there.
"""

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


def claimed(registry: dict, status: str = "Passed", **evidence) -> dict:
    """Turn every gate into a `status` claim, with the given evidence."""
    for row in registry["gates"]:
        row["status"] = status
        for key in ("evidence_run_url", "evidence_log_path"):
            row.pop(key, None)
        row.update(evidence)

    return registry


def runner(result: str):
    """A runner stub that returns one fixed state for every path."""

    def run(planned_path: str, repo_root: Path) -> tuple[str, str]:
        return (result, f"recorded run reported {result}")

    return run


class FourStateGateTest(unittest.TestCase):
    def test_all_twenty_missing_is_not_a_failure(self) -> None:
        with tempfile.TemporaryDirectory() as raw_root:
            results = gate.evaluate_gates(
                fixture_registry(),
                Path(raw_root),
                scan=False,
            )

        counts = gate.state_counts(results)

        self.assertEqual(counts["path_missing"], 20)
        self.assertEqual(counts["proven"], 0)
        self.assertEqual(counts["failed"], 0)
        self.assertEqual(
            gate.summary_line(results),
            "RT SUMMARY: proven=0/20 pending=0 failed=0 path_missing=20",
        )
        self.assertEqual(gate.state_exit_code(results), 0)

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
            self.assertNotEqual(result["state"], gate.STATE_PROVEN)

        # A Pending gate pointed at the excluded file is simply not the work
        # that has landed; it may never become PROVEN.
        shadowed = fixture_registry()
        shadowed["exclusions"] = registry["exclusions"]
        shadowed["gates"][0]["planned_test_path"] = (
            "crates/bmcp-server/tests/rt_scenarios.rs"
        )

        shadowed_result = gate.evaluate_gates(shadowed, REPO, scan=False)[0]

        self.assertEqual(shadowed_result["state"], gate.STATE_PENDING)

    def test_existing_but_not_run_is_pending(self) -> None:
        registry = fixture_registry()

        with tempfile.TemporaryDirectory() as raw_root:
            root = Path(raw_root)
            materialise(root, registry)
            results = gate.evaluate_gates(registry, root, scan=False)

        counts = gate.state_counts(results)

        self.assertEqual(counts["pending"], 20)
        self.assertEqual(counts["proven"], 0)
        self.assertEqual(gate.state_exit_code(results), 0)

    def test_all_ignored_rust_file_is_pending(self) -> None:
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

        self.assertEqual(first["state"], gate.STATE_PENDING)
        self.assertIn("#[ignore]", first["detail"])

    def test_green_run_on_pending_stays_pending(self) -> None:
        registry = fixture_registry()

        with tempfile.TemporaryDirectory() as raw_root:
            root = Path(raw_root)
            materialise(root, registry)
            results = gate.evaluate_gates(
                registry,
                root,
                runner=runner(gate.STATE_PASSED),
                scan=False,
            )

        counts = gate.state_counts(results)

        self.assertEqual(counts["pending"], 20)
        self.assertEqual(counts["proven"], 0)
        self.assertEqual(gate.state_exit_code(results), 0)

    def test_failed_run_exits_nonzero(self) -> None:
        registry = fixture_registry()

        with tempfile.TemporaryDirectory() as raw_root:
            root = Path(raw_root)
            materialise(root, registry)
            results = gate.evaluate_gates(
                registry,
                root,
                runner=runner(gate.STATE_FAILED),
                scan=False,
            )

        self.assertEqual(gate.state_counts(results)["failed"], 20)
        self.assertEqual(gate.state_exit_code(results), gate.EXIT_FAILED)

    def test_evidenced_passed_claim_is_proven_without_running(self) -> None:
        registry = claimed(
            fixture_registry(),
            evidence_run_url="https://example.test/runs/1",
        )

        with tempfile.TemporaryDirectory() as raw_root:
            root = Path(raw_root)
            materialise(root, registry)
            results = gate.evaluate_gates(registry, root, scan=False)

        counts = gate.state_counts(results)

        self.assertEqual(counts["proven"], 20)
        self.assertEqual(gate.state_exit_code(results), 0)
        self.assertEqual(
            gate.summary_line(results),
            "RT SUMMARY: proven=20/20 pending=0 failed=0 path_missing=0",
        )

    def test_passed_claim_with_missing_test_exits_one(self) -> None:
        registry = claimed(
            fixture_registry(),
            evidence_run_url="https://example.test/runs/1",
        )

        with tempfile.TemporaryDirectory() as raw_root:
            first = gate.evaluate_gates(registry, Path(raw_root), scan=False)[0]

        self.assertEqual(first["state"], gate.STATE_FAILED)
        self.assertEqual(first["failure_kind"], gate.FAILURE_EVIDENCE)
        self.assertEqual(
            gate.state_exit_code([first]),
            gate.EXIT_INVALID_REGISTRY,
        )

    def test_passed_claim_with_missing_log_exits_one(self) -> None:
        registry = claimed(
            fixture_registry(),
            evidence_log_path="logs/absent.log",
        )

        with tempfile.TemporaryDirectory() as raw_root:
            root = Path(raw_root)
            materialise(root, registry)
            first = gate.evaluate_gates(registry, root, scan=False)[0]

        self.assertEqual(first["state"], gate.STATE_FAILED)
        self.assertIn("evidence_log_path does not exist", first["detail"])
        self.assertEqual(
            gate.state_exit_code([first]),
            gate.EXIT_INVALID_REGISTRY,
        )

    def test_passed_claim_with_existing_log_is_proven(self) -> None:
        registry = claimed(
            fixture_registry(),
            evidence_log_path="logs/evidence.log",
        )

        with tempfile.TemporaryDirectory() as raw_root:
            root = Path(raw_root)
            materialise(root, registry)
            (root / "logs").mkdir()
            (root / "logs/evidence.log").write_text(
                "run passed", encoding="utf-8"
            )

            first = gate.evaluate_gates(registry, root, scan=False)[0]

        self.assertEqual(first["state"], gate.STATE_PROVEN)
        self.assertEqual(gate.state_exit_code([first]), 0)

    def test_passed_claim_with_escaping_log_exits_one(self) -> None:
        registry = claimed(
            fixture_registry(),
            evidence_log_path="../outside.log",
        )

        with tempfile.TemporaryDirectory() as raw_root:
            root = Path(raw_root)
            materialise(root, registry)
            first = gate.evaluate_gates(registry, root, scan=False)[0]

        self.assertEqual(first["state"], gate.STATE_FAILED)
        self.assertIn("escapes the repository", first["detail"])

    def test_passed_claim_with_failing_run_exits_three(self) -> None:
        registry = claimed(
            fixture_registry(),
            evidence_run_url="https://example.test/runs/1",
        )

        with tempfile.TemporaryDirectory() as raw_root:
            root = Path(raw_root)
            materialise(root, registry)
            results = gate.evaluate_gates(
                registry,
                root,
                runner=runner(gate.STATE_FAILED),
                scan=False,
            )

        self.assertEqual(gate.state_exit_code(results), gate.EXIT_FAILED)

    def test_pending_gate_with_evidence_is_a_registry_error(self) -> None:
        registry = fixture_registry()
        registry["gates"][0]["evidence_log_path"] = "logs/evidence.log"

        errors = gate.validate_registry(registry)

        self.assertTrue(
            any(
                error.startswith("E_EVIDENCE_ON_UNPASSED_GATE:")
                for error in errors
            )
        )

    def test_passed_claim_without_evidence_is_a_registry_error(self) -> None:
        registry = fixture_registry()
        registry["gates"][0]["status"] = "Passed"

        errors = gate.validate_registry(registry)

        self.assertTrue(
            any(
                error.startswith("E_PASSED_WITHOUT_EVIDENCE:")
                for error in errors
            )
        )

    def test_non_https_evidence_url_is_a_registry_error(self) -> None:
        registry = fixture_registry()
        registry["gates"][0]["status"] = "Passed"
        registry["gates"][0]["evidence_run_url"] = "ftp://example.test/run"

        errors = gate.validate_registry(registry)

        self.assertTrue(
            any(error.startswith("E_EVIDENCE_URL:") for error in errors)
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


if __name__ == "__main__":
    unittest.main()
