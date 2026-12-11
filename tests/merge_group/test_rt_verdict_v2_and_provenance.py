#!/usr/bin/env python3
"""Unit tests for Layer-12 rt_verdict_v2 schema, ledger freshness, and SHA provenance (#3328)."""

from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parents[2]
CI_DIR = REPO / "scripts" / "ci"
if str(CI_DIR) not in sys.path:
    sys.path.insert(0, str(CI_DIR))

import check_rt_contract as contract  # noqa: E402
import rt_gates_provenance as prov  # noqa: E402
import rt_verdict_v2 as verdict_v2  # noqa: E402


class RtVerdictV2AndProvenanceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "dummy.py").write_text("# fixture\n", encoding="utf-8")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def _passing_gate(self, gate_id: str = "RT-01") -> dict:
        return {
            "id": gate_id,
            "assertion": "ok",
            "criterion": "ok",
            "command": [sys.executable, "-c", "print('OK')"],
            "cwd": "repo_root",
            "required_paths": ["dummy.py"],
            "expected": {"exit_code": 0, "stdout_regex": "OK"},
            "on_missing_path": "UNVERIFIED",
            "unverified_reason": "incomplete",
            "coverage_complete": True,
        }

    def _write_ledger(self, sha: str) -> None:
        ledger = self.root / verdict_v2.DEFAULT_LEDGER_RELPATH
        ledger.parent.mkdir(parents=True, exist_ok=True)
        ledger.write_text(
            f"# RT Ledger\n- **锚定基线 SHA**：`{sha}`\n",
            encoding="utf-8",
        )

    def test_schema_file_exists_and_declares_three_axes(self) -> None:
        schema_path = CI_DIR / "schemas" / "rt_verdict_v2.schema.json"
        self.assertTrue(schema_path.is_file())
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        props = schema["properties"]
        self.assertEqual(props["claim_status"]["enum"], ["VERIFIED", "UNVERIFIED", "FALSIFIED"])
        self.assertEqual(props["evidence_freshness"]["enum"], ["FRESH", "STALE"])
        self.assertEqual(props["gate_action"]["enum"], ["PASS", "BLOCK_RELEASE", "FAIL"])
        self.assertEqual(props["commit_sha"]["pattern"], "^[0-9a-f]{40}$")

    def test_provenance_rejects_unknown_and_non_hex_sha(self) -> None:
        for bad in ("UNKNOWN", "unknown", "", "abc123", "z" * 40, None):
            with self.subTest(bad=bad):
                with self.assertRaises(prov.CommitShaResolutionError):
                    prov.validate_commit_sha(bad)
        self.assertEqual(prov.validate_commit_sha("a" * 40), "a" * 40)

    def test_provenance_fails_closed_in_non_git_directory(self) -> None:
        with self.assertRaises(prov.CommitShaResolutionError):
            prov.resolve_commit_sha_strict(self.root)

    def test_execute_registry_returns_unverified_when_ledger_sha_is_stale(self) -> None:
        head_sha = "a" * 40
        stale_sha = "b" * 40
        self._write_ledger(stale_sha)
        registry = {"schema_version": 1, "exclusions": [], "gates": [self._passing_gate()]}
        buf = io.StringIO()
        verdict_path = self.root / "verdict.json"
        with mock.patch.object(verdict_v2, "resolve_commit_sha_strict", return_value=head_sha):
            with contextlib.redirect_stdout(buf):
                code, counts = contract.execute_registry(
                    registry, self.root, timeout=3, jobs=1, verdict_out=verdict_path
                )
        self.assertEqual(code, contract.EXIT_UNVERIFIED)
        self.assertEqual(counts["PASS"], 1)
        self.assertIn("evidence_freshness=STALE", buf.getvalue())
        self.assertIn("gate_action=BLOCK_RELEASE", buf.getvalue())
        written = json.loads(verdict_path.read_text(encoding="utf-8"))
        self.assertEqual(written["evidence_freshness"], "STALE")
        self.assertEqual(written["gate_action"], "BLOCK_RELEASE")
        self.assertEqual(written["exit_code"], 2)

    def test_execute_registry_returns_unverified_when_head_unresolvable(self) -> None:
        self._write_ledger("a" * 40)
        registry = {"schema_version": 1, "exclusions": [], "gates": [self._passing_gate()]}
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code, _ = contract.execute_registry(registry, self.root, timeout=3, jobs=1)
        self.assertEqual(code, contract.EXIT_UNVERIFIED)
        self.assertIn("evidence_freshness=STALE", buf.getvalue())

    def test_execute_registry_passes_when_all_pass_and_ledger_fresh(self) -> None:
        head_sha = "c" * 40
        self._write_ledger(head_sha)
        registry = {"schema_version": 1, "exclusions": [], "gates": [self._passing_gate()]}
        buf = io.StringIO()
        with mock.patch.object(verdict_v2, "resolve_commit_sha_strict", return_value=head_sha):
            with contextlib.redirect_stdout(buf):
                code, counts = contract.execute_registry(registry, self.root, timeout=3, jobs=1)
        self.assertEqual(code, contract.EXIT_PASS)
        self.assertEqual(counts["PASS"], 1)
        self.assertIn("claim_status=VERIFIED evidence_freshness=FRESH gate_action=PASS", buf.getvalue())

    def test_reconcile_gate_report_strict_unverified_returns_two(self) -> None:
        test_path = "scripts/ci/test_fixture.py"
        (self.root / test_path).parent.mkdir(parents=True, exist_ok=True)
        (self.root / test_path).write_text("# fixture\n", encoding="utf-8")
        gates = []
        for i in range(1, 21):
            g = self._passing_gate(f"RT-{i:02d}")
            g["command"] = ["python3", "-m", "pytest", test_path, "-v"]
            g["required_paths"] = [test_path]
            g["coverage_complete"] = (i == 1)
            g["unverified_reason"] = "registered partial coverage"
            gates.append(g)
        registry = {"schema_version": 1, "exclusions": [], "gates": gates}
        report = {
            "schema_version": 2,
            "commit_sha": "a" * 40,
            "exit_code": 0,
            "summary": {
                "passed": 20,
                "failed": 0,
                "not_runnable": 0,
                "path_missing": 0,
                "registered_pending": 0,
            },
            "gates": [
                {
                    "id": f"RT-{i:02d}",
                    "exit_code": 0,
                    "state": "PASSED",
                    "attempts": [{"target": test_path, "exit_code": 0, "stdout": "OK", "stderr": ""}],
                }
                for i in range(1, 21)
            ],
        }
        report_path = self.root / "report.json"
        report_path.write_text(json.dumps(report), encoding="utf-8")
        with mock.patch.object(
            contract.subprocess,
            "run",
            return_value=type("Completed", (), {"stdout": "a" * 40})(),
        ):
            with contextlib.redirect_stdout(io.StringIO()):
                code, counts = contract.reconcile_gate_report(
                    registry, report_path, self.root, strict_unverified=True
                )
        self.assertEqual(code, contract.EXIT_UNVERIFIED)
        self.assertEqual(counts["UNVERIFIED"], 19)


if __name__ == "__main__":
    unittest.main()
