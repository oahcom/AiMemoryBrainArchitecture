#!/usr/bin/env python3
"""Unit tests for Layer-12 rt_verdict_v2 schema, ledger freshness, and SHA provenance (#3328)."""

from __future__ import annotations

import contextlib
import io
import json
import subprocess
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
                    registry, report_path, self.root, strict_unverified=True, check_ledger=False
                )
        self.assertEqual(code, contract.EXIT_UNVERIFIED)
        self.assertEqual(counts["UNVERIFIED"], 19)


    def _git(self, repo: Path, *args: str) -> str:
        proc = subprocess.run(
            ["git", *args],
            cwd=str(repo),
            capture_output=True,
            text=True,
            check=True,
        )
        return proc.stdout.strip()

    def _init_git_repo(self) -> tuple[Path, str]:
        repo = self.root / "git_repo"
        repo.mkdir(parents=True, exist_ok=True)
        self._git(repo, "init", "-b", "main")
        self._git(repo, "config", "user.email", "ci@example.com")
        self._git(repo, "config", "user.name", "CI")
        (repo / "README.md").write_text("init\n", encoding="utf-8")
        self._git(repo, "add", "README.md")
        self._git(repo, "commit", "-m", "init")
        sha = self._git(repo, "rev-parse", "HEAD")
        return repo, sha

    def test_check_ledger_freshness_four_cases(self) -> None:
        repo, base_sha = self._init_git_repo()
        ledger = repo / verdict_v2.DEFAULT_LEDGER_RELPATH
        ledger.parent.mkdir(parents=True, exist_ok=True)

        # Case 1: exact HEAD SHA -> FRESH
        ledger.write_text(f"# RT Ledger\n- **锚定基线 SHA**：`{base_sha}`\n", encoding="utf-8")
        fresh, head, led, _ = verdict_v2.check_ledger_freshness(repo)
        self.assertEqual(fresh, verdict_v2.FRESHNESS_FRESH)
        self.assertEqual(head, base_sha)
        self.assertEqual(led, base_sha)

        # Case 2: ancestor SHA + unrelated file change -> FRESH
        (repo / "docs_unrelated.md").write_text("unrelated\n", encoding="utf-8")
        self._git(repo, "add", "docs_unrelated.md")
        self._git(repo, "commit", "-m", "unrelated change")
        head2 = self._git(repo, "rev-parse", "HEAD")
        self.assertNotEqual(head2, base_sha)
        # Default strict fail-closed (#3328 §6.1): lagging ancestor SHA -> STALE
        fresh2_strict, _, _, reason2_strict = verdict_v2.check_ledger_freshness(repo)
        self.assertEqual(fresh2_strict, verdict_v2.FRESHNESS_STALE, reason2_strict)
        self.assertIn("lags behind HEAD", reason2_strict)
        # Explicit opt-in mode: ancestor SHA + zero RT-scoped changes -> FRESH
        fresh2_opt, _, _, reason2_opt = verdict_v2.check_ledger_freshness(
            repo, allow_ancestor_when_rt_unchanged=True
        )
        self.assertEqual(fresh2_opt, verdict_v2.FRESHNESS_FRESH, reason2_opt)

        # Case 3: ancestor SHA + RT-scoped file change -> STALE (even with opt-in)
        rt_file = repo / "scripts" / "ci" / "rt_dummy.py"
        rt_file.parent.mkdir(parents=True, exist_ok=True)
        rt_file.write_text("# rt change\n", encoding="utf-8")
        self._git(repo, "add", "scripts/ci/rt_dummy.py")
        self._git(repo, "commit", "-m", "rt scoped change")
        fresh3, _, _, reason3 = verdict_v2.check_ledger_freshness(
            repo, allow_ancestor_when_rt_unchanged=True
        )
        self.assertEqual(fresh3, verdict_v2.FRESHNESS_STALE, reason3)
        self.assertIn("RT-scoped", reason3)

        # Case 4a: non-ancestor SHA -> STALE (both default and opt-in)
        ledger.write_text(f"# RT Ledger\n- **锚定基线 SHA**：`{'f' * 40}`\n", encoding="utf-8")
        fresh4a_strict, _, _, _ = verdict_v2.check_ledger_freshness(repo)
        self.assertEqual(fresh4a_strict, verdict_v2.FRESHNESS_STALE)
        fresh4a, _, _, reason4a = verdict_v2.check_ledger_freshness(
            repo, allow_ancestor_when_rt_unchanged=True
        )
        self.assertEqual(fresh4a, verdict_v2.FRESHNESS_STALE, reason4a)
        self.assertIn("not an ancestor", reason4a)

        # Case 4b: UNKNOWN SHA -> STALE
        ledger.write_text("# RT Ledger\n- **锚定基线 SHA**：`UNKNOWN`\n", encoding="utf-8")
        fresh4b, _, _, _ = verdict_v2.check_ledger_freshness(repo)
        self.assertEqual(fresh4b, verdict_v2.FRESHNESS_STALE)

    def test_check_ledger_freshness_marks_rt19_rt20_nt10_and_arch_gates_stale(self) -> None:
        for relpath in (
            "scripts/ci/test_rt_19_crate_layering.py",
            "scripts/ci/test_rt_20_crate_graph.py",
            "benchmarks/brain-bench/benches/nt10.rs",
            ".github/workflows/arch-gates.yml",
            "scripts/ci/test_check_rt_contract.py",
            "scripts/ci/test_check_rt_gates.py",
            "tests/merge_group/test_rt_verdict_v2_and_provenance.py",
            "tests/merge_group/test_run_gate_mutation_suite.py",
        ):
            with self.subTest(relpath=relpath):
                with tempfile.TemporaryDirectory() as sub_tmp:
                    repo = Path(sub_tmp) / "repo"
                    repo.mkdir(parents=True, exist_ok=True)
                    self._git(repo, "init", "-b", "main")
                    self._git(repo, "config", "user.email", "ci@example.com")
                    self._git(repo, "config", "user.name", "CI")
                    (repo / "README.md").write_text("init\n", encoding="utf-8")
                    self._git(repo, "add", "README.md")
                    self._git(repo, "commit", "-m", "init")
                    base_sha = self._git(repo, "rev-parse", "HEAD")
                    ledger = repo / verdict_v2.DEFAULT_LEDGER_RELPATH
                    ledger.parent.mkdir(parents=True, exist_ok=True)
                    ledger.write_text(f"# RT Ledger\n- **锚定基线 SHA**：`{base_sha}`\n", encoding="utf-8")
                    target = repo / relpath
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_text("# modified\n", encoding="utf-8")
                    self._git(repo, "add", relpath)
                    self._git(repo, "commit", "-m", f"touch {relpath}")
                    fresh, _, _, reason = verdict_v2.check_ledger_freshness(
                        repo, allow_ancestor_when_rt_unchanged=True
                    )
                    self.assertEqual(fresh, verdict_v2.FRESHNESS_STALE, reason)
                    self.assertIn("RT-scoped", reason)


    def test_cli_gate_report_supports_strict_and_allow_unverified(self) -> None:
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
        reg_path = self.root / "rt_contract.json"
        reg_path.write_text(json.dumps({"schema_version": 1, "exclusions": [], "gates": gates}), encoding="utf-8")
        report = {
            "schema_version": 2,
            "commit_sha": "a" * 40,
            "exit_code": 0,
            "summary": {"passed": 20, "failed": 0, "not_runnable": 0, "path_missing": 0, "registered_pending": 0},
            "gates": [
                {"id": f"RT-{i:02d}", "exit_code": 0, "state": "PASSED", "attempts": [{"target": test_path, "exit_code": 0, "stdout": "OK", "stderr": ""}]}
                for i in range(1, 21)
            ],
        }
        rep_path = self.root / "report.json"
        rep_path.write_text(json.dumps(report), encoding="utf-8")
        ledger_path = self.root / "13-engineering-decisions" / "rt-evidence-ledger.md"
        ledger_path.parent.mkdir(parents=True, exist_ok=True)
        ledger_path.write_text("Anchored baseline SHA: `{}`\n".format("a" * 40), encoding="utf-8")
        with mock.patch.object(
            contract.subprocess,
            "run",
            return_value=type("Completed", (), {"returncode": 0, "stdout": "a" * 40, "stderr": ""})(),
        ):
            with contextlib.redirect_stdout(io.StringIO()):
                rc_default = contract.main(["--registry", str(reg_path), "--repo-root", str(self.root), "--gate-report", str(rep_path)])
                rc_strict = contract.main(["--registry", str(reg_path), "--repo-root", str(self.root), "--gate-report", str(rep_path), "--strict-unverified"])
                rc_allow = contract.main(["--registry", str(reg_path), "--repo-root", str(self.root), "--gate-report", str(rep_path), "--allow-unverified"])
        self.assertEqual(rc_default, contract.EXIT_UNVERIFIED)
        self.assertEqual(rc_strict, contract.EXIT_UNVERIFIED)
        self.assertEqual(rc_allow, contract.EXIT_PASS)


    def test_reconcile_gate_report_blocks_stale_ledger_even_when_all_pass(self) -> None:
        test_path = "scripts/ci/test_fixture.py"
        (self.root / test_path).parent.mkdir(parents=True, exist_ok=True)
        (self.root / test_path).write_text("# fixture\n", encoding="utf-8")
        ledger = self.root / "13-engineering-decisions" / "rt-evidence-ledger.md"
        ledger.parent.mkdir(parents=True, exist_ok=True)
        ledger.write_text("Baseline commit: `aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa`\n", encoding="utf-8")
        gates = []
        for i in range(1, 21):
            g = self._passing_gate(f"RT-{i:02d}")
            g["command"] = ["python3", "-m", "pytest", test_path, "-v"]
            g["required_paths"] = [test_path]
            g["coverage_complete"] = True
            gates.append(g)
        registry = {"schema_version": 1, "exclusions": [], "gates": gates}
        report = {
            "schema_version": 2,
            "commit_sha": "b" * 40,
            "exit_code": 0,
            "summary": {"passed": 20, "failed": 0, "not_runnable": 0, "path_missing": 0, "registered_pending": 0},
            "gates": [
                {"id": f"RT-{i:02d}", "exit_code": 0, "state": "PASSED", "attempts": [{"target": test_path, "exit_code": 0, "stdout": "OK", "stderr": ""}]}
                for i in range(1, 21)
            ],
        }
        rep_path = self.root / "report_stale.json"
        rep_path.write_text(json.dumps(report), encoding="utf-8")
        with mock.patch.object(
            contract.subprocess, "run", return_value=type("Completed", (), {"stdout": "b" * 40})()
        ), mock.patch.object(
            contract, "check_ledger_freshness",
            return_value=("STALE", "b" * 40, "a" * 40, "ledger lags HEAD"),
        ):
            with contextlib.redirect_stdout(io.StringIO()):
                rc_stale, _ = contract.reconcile_gate_report(registry, rep_path, self.root)
        self.assertEqual(rc_stale, contract.EXIT_UNVERIFIED)

    def test_cli_gate_report_with_verdict_out_end_to_end(self) -> None:
        test_path = "scripts/ci/test_fixture.py"
        (self.root / test_path).parent.mkdir(parents=True, exist_ok=True)
        (self.root / test_path).write_text("# fixture\n", encoding="utf-8")
        gates = []
        for i in range(1, 21):
            g = self._passing_gate(f"RT-{i:02d}")
            g["command"] = ["python3", "-m", "pytest", test_path, "-v"]
            g["required_paths"] = [test_path]
            g["expected"] = {"exit_code": 0, "stdout_regex": "ASSERTION_OK"}
            g["coverage_complete"] = i == 1
            if not g["coverage_complete"]:
                g["unverified_reason"] = "registered partial coverage"
            gates.append(g)
        registry = {"schema_version": 1, "exclusions": [], "gates": gates}
        registry_path = self.root / "rt_contract.json"
        registry_path.write_text(json.dumps(registry), encoding="utf-8")
        commit = "a" * 40
        report = {
            "schema_version": 2,
            "commit_sha": commit,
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
                    "planned_test_path": test_path,
                    "exit_code": 0,
                    "state": "PASSED",
                    "attempts": [{
                        "target": test_path,
                        "exit_code": 0,
                        "stdout": "ASSERTION_OK",
                        "stderr": "",
                    }],
                }
                for i in range(1, 21)
            ],
        }
        report_path = self.root / "report.json"
        report_path.write_text(json.dumps(report), encoding="utf-8")
        ledger_path = self.root / "13-engineering-decisions" / "rt-evidence-ledger.md"
        ledger_path.parent.mkdir(parents=True, exist_ok=True)
        ledger_path.write_text("Anchored baseline SHA: `{}`\n".format(commit), encoding="utf-8")
        verdict_path = self.root / "out" / "rt_verdict_v2.json"
        with mock.patch.object(
            contract.subprocess,
            "run",
            return_value=type("Completed", (), {"returncode": 0, "stdout": commit, "stderr": ""})(),
        ):
            with contextlib.redirect_stdout(io.StringIO()):
                rc = contract.main([
                    "--registry", str(registry_path),
                    "--repo-root", str(self.root),
                    "--gate-report", str(report_path),
                    "--verdict-out", str(verdict_path),
                ])
        self.assertEqual(rc, contract.EXIT_UNVERIFIED)
        self.assertTrue(verdict_path.is_file())
        verdict_data = json.loads(verdict_path.read_text(encoding="utf-8"))
        self.assertEqual(verdict_data["schema_version"], 2)
        self.assertEqual(verdict_data["evidence_freshness"], "FRESH")
        self.assertEqual(verdict_data["claim_status"], "UNVERIFIED")
        self.assertEqual(verdict_data["gate_action"], "BLOCK_RELEASE")

    def test_cli_gate_report_stale_ledger_fail_closed_by_default_and_explicit_opt_in(self) -> None:
        test_path = "scripts/ci/test_fixture.py"
        (self.root / test_path).parent.mkdir(parents=True, exist_ok=True)
        (self.root / test_path).write_text("# fixture\n", encoding="utf-8")
        ledger_path = self.root / "13-engineering-decisions" / "rt-evidence-ledger.md"
        ledger_path.parent.mkdir(parents=True, exist_ok=True)
        ledger_path.write_text("Anchored baseline commit: `{}`\n".format("b" * 40), encoding="utf-8")
        gates = []
        for i in range(1, 21):
            g = self._passing_gate(f"RT-{i:02d}")
            g["command"] = ["python3", "-m", "pytest", test_path, "-v"]
            g["required_paths"] = [test_path]
            g["expected"] = {"exit_code": 0, "stdout_regex": "ASSERTION_OK"}
            g["coverage_complete"] = i == 1
            if not g["coverage_complete"]:
                g["unverified_reason"] = "registered partial coverage"
            gates.append(g)
        registry_path = self.root / "rt_contract.json"
        registry_path.write_text(
            json.dumps({"schema_version": 1, "exclusions": [], "gates": gates}),
            encoding="utf-8",
        )
        commit = "a" * 40
        report = {
            "schema_version": 2,
            "commit_sha": commit,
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
                    "planned_test_path": test_path,
                    "exit_code": 0,
                    "state": "PASSED",
                    "attempts": [{
                        "target": test_path,
                        "exit_code": 0,
                        "stdout": "ASSERTION_OK",
                        "stderr": "",
                    }],
                }
                for i in range(1, 21)
            ],
        }
        report_path = self.root / "report.json"
        report_path.write_text(json.dumps(report), encoding="utf-8")
        verdict_path = self.root / "out" / "rt_verdict_v2_stale.json"
        with mock.patch.object(
            contract.subprocess,
            "run",
            return_value=type("Completed", (), {"returncode": 0, "stdout": commit, "stderr": ""})(),
        ):
            with contextlib.redirect_stdout(io.StringIO()):
                rc_default = contract.main([
                    "--registry", str(registry_path),
                    "--repo-root", str(self.root),
                    "--gate-report", str(report_path),
                ])
                rc_unverified_only = contract.main([
                    "--registry", str(registry_path),
                    "--repo-root", str(self.root),
                    "--gate-report", str(report_path),
                    "--allow-unverified",
                ])
                rc_opt_in = contract.main([
                    "--registry", str(registry_path),
                    "--repo-root", str(self.root),
                    "--gate-report", str(report_path),
                    "--allow-unverified",
                    "--allow-stale-ledger",
                    "--verdict-out", str(verdict_path),
                ])
        self.assertEqual(rc_default, contract.EXIT_UNVERIFIED)
        self.assertEqual(rc_unverified_only, contract.EXIT_UNVERIFIED)
        self.assertEqual(rc_opt_in, contract.EXIT_PASS)
        verdict_data = json.loads(verdict_path.read_text(encoding="utf-8"))
        self.assertEqual(verdict_data["evidence_freshness"], "STALE")
        self.assertEqual(verdict_data["claim_status"], "UNVERIFIED")
        self.assertEqual(verdict_data["gate_action"], "BLOCK_RELEASE")
        self.assertEqual(verdict_data["exit_code"], contract.EXIT_UNVERIFIED)
        self.assertEqual(verdict_data["process_exit_code"], contract.EXIT_PASS)
        self.assertEqual(
            verdict_data["ci_policy"],
            {
                "strict_unverified": False,
                "allow_stale_ledger": True,
                "effective_ci_action": "ALLOW_STALE_LEDGER",
            },
        )

    def test_allow_unverified_reconciles_process_exit_code_and_unexpected_unverified_fails_closed(self) -> None:
        test_path = "scripts/ci/test_fixture.py"
        (self.root / test_path).parent.mkdir(parents=True, exist_ok=True)
        (self.root / test_path).write_text("# fixture\n", encoding="utf-8")
        commit = "d" * 40
        ledger_path = self.root / "13-engineering-decisions" / "rt-evidence-ledger.md"
        ledger_path.parent.mkdir(parents=True, exist_ok=True)
        ledger_path.write_text(f"Anchored baseline SHA: `{commit}`\n", encoding="utf-8")
        gates = []
        for i in range(1, 21):
            g = self._passing_gate(f"RT-{i:02d}")
            g["command"] = ["python3", "-m", "pytest", test_path, "-v"]
            g["required_paths"] = [test_path]
            g["expected"] = {"exit_code": 0, "stdout_regex": "ASSERTION_OK"}
            g["coverage_complete"] = i == 1
            if not g["coverage_complete"]:
                g["unverified_reason"] = "registered partial coverage"
            gates.append(g)
        registry = {"schema_version": 1, "exclusions": [], "gates": gates}
        report = {
            "schema_version": 2,
            "commit_sha": commit,
            "exit_code": 0,
            "summary": {"passed": 20, "failed": 0, "not_runnable": 0, "path_missing": 0, "registered_pending": 0},
            "gates": [
                {
                    "id": f"RT-{i:02d}",
                    "exit_code": 0,
                    "state": "PASSED",
                    "attempts": [{"target": test_path, "exit_code": 0, "stdout": "ASSERTION_OK", "stderr": ""}],
                }
                for i in range(1, 21)
            ],
        }
        rep_path = self.root / "report_allow.json"
        rep_path.write_text(json.dumps(report), encoding="utf-8")
        verdict_allow = self.root / "out" / "verdict_allow.json"
        with mock.patch.object(
            contract.subprocess,
            "run",
            return_value=type("Completed", (), {"returncode": 0, "stdout": commit, "stderr": ""})(),
        ):
            with contextlib.redirect_stdout(io.StringIO()):
                rc_allow, _ = contract.reconcile_gate_report(
                    registry, rep_path, self.root, strict_unverified=False, verdict_out=verdict_allow
                )
        self.assertEqual(rc_allow, contract.EXIT_PASS)
        v_allow = json.loads(verdict_allow.read_text(encoding="utf-8"))
        self.assertEqual(v_allow["claim_status"], "UNVERIFIED")
        self.assertEqual(v_allow["gate_action"], "BLOCK_RELEASE")
        self.assertEqual(v_allow["exit_code"], contract.EXIT_UNVERIFIED)
        self.assertEqual(v_allow["process_exit_code"], contract.EXIT_PASS)
        self.assertEqual(v_allow["ci_policy"]["effective_ci_action"], "ALLOW_EXPECTED_UNVERIFIED")

        # Unexpected UNVERIFIED must produce FAIL in both gate_action and process_exit_code even with --allow-unverified
        report["gates"][1]["attempts"][0]["stdout"] = "NO_MARKER"
        rep_unexp = self.root / "report_unexp.json"
        rep_unexp.write_text(json.dumps(report), encoding="utf-8")
        verdict_unexp = self.root / "out" / "verdict_unexp.json"
        with mock.patch.object(
            contract.subprocess,
            "run",
            return_value=type("Completed", (), {"returncode": 0, "stdout": commit, "stderr": ""})(),
        ):
            with contextlib.redirect_stdout(io.StringIO()):
                rc_unexp, _ = contract.reconcile_gate_report(
                    registry, rep_unexp, self.root, strict_unverified=False, verdict_out=verdict_unexp
                )
        self.assertEqual(rc_unexp, contract.EXIT_FAIL)
        v_unexp = json.loads(verdict_unexp.read_text(encoding="utf-8"))
        self.assertEqual(v_unexp["gate_action"], "FAIL")
        self.assertEqual(v_unexp["exit_code"], contract.EXIT_FAIL)
        self.assertEqual(v_unexp["process_exit_code"], contract.EXIT_FAIL)
        self.assertEqual(v_unexp["ci_policy"]["effective_ci_action"], "FAIL")

    def test_execute_registry_fails_closed_when_ledger_missing_by_default(self) -> None:
        gates = [self._passing_gate(f"RT-{i:02d}") for i in range(1, 21)]
        registry = {"schema_version": 1, "exclusions": [], "gates": gates}
        verdict_path = self.root / "out" / "missing_ledger_exec_verdict.json"
        with contextlib.redirect_stdout(io.StringIO()):
            code, counts = contract.execute_registry(
                registry,
                self.root,
                timeout=5,
                jobs=1,
                verdict_out=verdict_path,
            )
        self.assertEqual(code, contract.EXIT_UNVERIFIED)
        self.assertEqual(counts["PASS"], 20)
        verdict_data = json.loads(verdict_path.read_text(encoding="utf-8"))
        self.assertEqual(verdict_data["evidence_freshness"], "STALE")
        self.assertEqual(verdict_data["gate_action"], "BLOCK_RELEASE")

    def test_reconcile_gate_report_fails_closed_when_ledger_missing_by_default(self) -> None:
        test_path = "scripts/ci/test_fixture.py"
        (self.root / test_path).parent.mkdir(parents=True, exist_ok=True)
        (self.root / test_path).write_text("# fixture\n", encoding="utf-8")
        commit = "c" * 40
        gates = []
        for i in range(1, 21):
            g = self._passing_gate(f"RT-{i:02d}")
            g["command"] = ["python3", "-m", "pytest", test_path, "-v"]
            g["required_paths"] = [test_path]
            g["expected"] = {"exit_code": 0, "stdout_regex": "ASSERTION_OK"}
            g["coverage_complete"] = True
            gates.append(g)
        registry = {"schema_version": 1, "exclusions": [], "gates": gates}
        report = {
            "schema_version": 2,
            "commit_sha": commit,
            "exit_code": 0,
            "summary": {"passed": 20, "failed": 0, "not_runnable": 0, "path_missing": 0, "registered_pending": 0},
            "gates": [
                {
                    "id": f"RT-{i:02d}",
                    "exit_code": 0,
                    "state": "PASSED",
                    "attempts": [{"target": test_path, "exit_code": 0, "stdout": "ASSERTION_OK", "stderr": ""}],
                }
                for i in range(1, 21)
            ],
        }
        report_path = self.root / "report_missing_ledger.json"
        report_path.write_text(json.dumps(report), encoding="utf-8")
        verdict_path = self.root / "out" / "missing_ledger_reconcile_verdict.json"
        with mock.patch.object(
            contract.subprocess,
            "run",
            return_value=type("Completed", (), {"returncode": 0, "stdout": commit, "stderr": ""})(),
        ):
            with contextlib.redirect_stdout(io.StringIO()):
                code, counts = contract.reconcile_gate_report(
                    registry,
                    report_path,
                    self.root,
                    verdict_out=verdict_path,
                )
        self.assertEqual(code, contract.EXIT_UNVERIFIED)
        self.assertEqual(counts["PASS"], 20)
        verdict_data = json.loads(verdict_path.read_text(encoding="utf-8"))
        self.assertEqual(verdict_data["evidence_freshness"], "STALE")
        self.assertEqual(verdict_data["gate_action"], "BLOCK_RELEASE")


    def test_check_ledger_freshness_squash_merge_and_post_rt_updates(self) -> None:
        repo, base_sha = self._init_git_repo()
        ledger = repo / verdict_v2.DEFAULT_LEDGER_RELPATH
        ledger.parent.mkdir(parents=True, exist_ok=True)
        ledger.write_text(f"# RT Ledger\n- **锚定基线 SHA**：`{base_sha}`\n", encoding="utf-8")
        self._git(repo, "add", verdict_v2.DEFAULT_LEDGER_RELPATH)
        self._git(repo, "commit", "-m", "anchor ledger at base")
        base_sha = self._git(repo, "rev-parse", "HEAD")
        ledger.write_text(f"# RT Ledger\n- **锚定基线 SHA**：`{base_sha}`\n", encoding="utf-8")
        self._git(repo, "add", verdict_v2.DEFAULT_LEDGER_RELPATH)
        self._git(repo, "commit", "-m", "update ledger to base_sha")
        base_sha = self._git(repo, "rev-parse", "HEAD")

        # Squash-merge commit: updates both RT-scoped file and ledger while keeping base_sha anchored
        rt_file = repo / "scripts" / "ci" / "rt_dummy.py"
        rt_file.parent.mkdir(parents=True, exist_ok=True)
        rt_file.write_text("# squash rt change\n", encoding="utf-8")
        ledger.write_text(f"# RT Ledger\n- **锚定基线 SHA**：`{base_sha}`\n<!-- refreshed -->\n", encoding="utf-8")
        self._git(repo, "add", "scripts/ci/rt_dummy.py", verdict_v2.DEFAULT_LEDGER_RELPATH)
        self._git(repo, "commit", "-m", "squash merge PR touching RT and ledger")

        fresh_strict, _, _, _ = verdict_v2.check_ledger_freshness(repo)
        self.assertEqual(fresh_strict, verdict_v2.FRESHNESS_STALE)

        fresh_squash, _, _, reason_squash = verdict_v2.check_ledger_freshness(
            repo, allow_ancestor_when_rt_unchanged=True
        )
        self.assertEqual(fresh_squash, verdict_v2.FRESHNESS_FRESH, reason_squash)

        # Later RT-scoped commit without updating ledger -> STALE
        rt_file.write_text("# later rt change without ledger\n", encoding="utf-8")
        self._git(repo, "add", "scripts/ci/rt_dummy.py")
        self._git(repo, "commit", "-m", "later rt change without ledger")
        fresh_after_rt, _, _, reason_after_rt = verdict_v2.check_ledger_freshness(
            repo, allow_ancestor_when_rt_unchanged=True
        )
        self.assertEqual(fresh_after_rt, verdict_v2.FRESHNESS_STALE, reason_after_rt)

        # Follow-up commit updating ledger after RT-scoped commit -> FRESH
        ledger.write_text(f"# RT Ledger\n- **锚定基线 SHA**：`{base_sha}`\n<!-- refreshed2 -->\n", encoding="utf-8")
        self._git(repo, "add", verdict_v2.DEFAULT_LEDGER_RELPATH)
        self._git(repo, "commit", "-m", "refresh ledger after rt change")
        fresh_refreshed, _, _, reason_refreshed = verdict_v2.check_ledger_freshness(
            repo, allow_ancestor_when_rt_unchanged=True
        )
        self.assertEqual(fresh_refreshed, verdict_v2.FRESHNESS_FRESH, reason_refreshed)


if __name__ == "__main__":
    unittest.main()
