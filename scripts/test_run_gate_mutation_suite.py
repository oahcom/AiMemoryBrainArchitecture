#!/usr/bin/env python3
"""Unit tests for scripts/run_gate_mutation_suite.py (#3328)."""

from __future__ import annotations

import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import textwrap
import unittest

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import run_gate_mutation_suite as suite  # noqa: E402


class GateMutationSuiteUnitTest(unittest.TestCase):
    def _make_mini_repo(self, root: Path, *, vacuous: bool = False, broken_base: bool = False) -> None:
        (root / "scripts").mkdir(parents=True, exist_ok=True)
        (root / "scripts" / "mini_gate.py").write_text(
            textwrap.dedent(
                """\
                def check(ok: bool) -> int:
                    if not ok:
                        return 1
                    return 0
                """
            ),
            encoding="utf-8",
        )
        if broken_base:
            body = "        self.assertEqual(mini_gate.check(False), 99)\n"
        elif vacuous:
            body = "        self.assertTrue(True)\n"
        else:
            body = "        self.assertEqual(mini_gate.check(False), 1)\n"
        (root / "scripts" / "test_mini_gate.py").write_text(
            textwrap.dedent(
                f"""\
                import unittest
                import mini_gate

                class MiniGateTest(unittest.TestCase):
                    def test_rejects_false(self):
                {body}
                if __name__ == "__main__":
                    unittest.main()
                """
            ),
            encoding="utf-8",
        )

    def _mini_spec(self, *, anchor: str = "return 1", replacement: str = "return 0") -> suite.MutationSpec:
        return suite.MutationSpec(
            mutant_id="mini-01",
            gate="mini_gate",
            description="Force mini_gate to return 0 on failure",
            target_rel="scripts/mini_gate.py",
            anchor=anchor,
            replacement=replacement,
            test_args=("-m", "unittest", "test_mini_gate.MiniGateTest.test_rejects_false"),
            cwd_rel="scripts",
            copy_paths=("scripts/mini_gate.py", "scripts/test_mini_gate.py"),
        )

    def test_killed_mutant_returns_pass_and_full_kill_rate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._make_mini_repo(root)
            report = suite.run_suite([self._mini_spec()], repo_root=root)
            self.assertEqual(report["status"], "PASS")
            self.assertEqual(report["exit_code"], 0)
            self.assertEqual(report["executed"], 1)
            self.assertEqual(report["killed"], 1)
            self.assertEqual(report["survived"], 0)
            self.assertEqual(report["kill_rate"], 1.0)
            self.assertEqual(report["results"][0]["status"], "KILLED")
            # Original workspace file must never be modified.
            self.assertIn("return 1", (root / "scripts" / "mini_gate.py").read_text(encoding="utf-8"))

    def test_vacuous_test_marks_mutant_survived_and_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._make_mini_repo(root, vacuous=True)
            report = suite.run_suite([self._mini_spec()], repo_root=root)
            self.assertEqual(report["status"], "FAIL")
            self.assertEqual(report["exit_code"], 1)
            self.assertEqual(report["survived"], 1)
            self.assertEqual(report["kill_rate"], 0.0)
            self.assertEqual(report["results"][0]["status"], "SURVIVED")

    def test_broken_baseline_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._make_mini_repo(root, broken_base=True)
            report = suite.run_suite([self._mini_spec()], repo_root=root)
            self.assertEqual(report["exit_code"], 2)
            self.assertEqual(report["errors"], 1)
            self.assertEqual(report["results"][0]["status"], "BASELINE_FAILED")

    def test_missing_or_noop_anchor_reports_anchor_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._make_mini_repo(root)
            missing = suite.run_mutant(self._mini_spec(anchor="nonexistent"), repo_root=root)
            self.assertEqual(missing.status, "ANCHOR_ERROR")
            noop = suite.run_mutant(self._mini_spec(anchor="return 1", replacement="return 1"), repo_root=root)
            self.assertEqual(noop.status, "ANCHOR_ERROR")

    def test_zero_executed_mutants_fails_closed_with_exit_2(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            report = suite.run_suite(
                [self._mini_spec()],
                repo_root=root,
                gates=["nonexistent_gate"],
            )
            self.assertEqual(report["status"], "ERROR_ZERO_EXECUTED")
            self.assertEqual(report["exit_code"], 2)
            self.assertEqual(report["executed"], 0)

    def test_cli_list_and_json_contract(self) -> None:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = suite.main(["--list"])
        self.assertEqual(rc, 0)
        lines = [line for line in buf.getvalue().splitlines() if line.strip()]
        self.assertEqual(len(lines), len(suite.DEFAULT_MUTATIONS))

        buf_json = io.StringIO()
        with contextlib.redirect_stdout(buf_json):
            rc_zero = suite.main(["--gate", "does-not-exist", "--json"])
        self.assertEqual(rc_zero, 2)
        payload = json.loads(buf_json.getvalue())
        self.assertEqual(payload["status"], "ERROR_ZERO_EXECUTED")
        self.assertEqual(payload["executed"], 0)

    def test_default_mutations_cover_six_core_gates_with_unique_anchors(self) -> None:
        gates = {spec.gate for spec in suite.DEFAULT_MUTATIONS}
        expected_gates = {
            "check_declared_check_contexts",
            "check_required_contexts_merge_group",
            "check_rt_contract",
            "check_rt_gates",
            "check_traceability",
            "check_governance_operation_traceability",
        }
        self.assertEqual(gates, expected_gates)
        for spec in suite.DEFAULT_MUTATIONS:
            with self.subTest(mutant_id=spec.mutant_id):
                target = suite.REPO_ROOT / spec.target_rel
                self.assertTrue(target.is_file(), f"missing {spec.target_rel}")
                content = target.read_text(encoding="utf-8")
                self.assertEqual(
                    content.count(spec.anchor),
                    1,
                    f"anchor must match uniquely in {spec.target_rel}",
                )


if __name__ == "__main__":
    unittest.main()
