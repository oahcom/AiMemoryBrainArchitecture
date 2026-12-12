#!/usr/bin/env python3
"""Adversarial regression tests for RT libtest stdout isolation (#3167, #3126)."""

import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

CI_DIR = Path(__file__).resolve().parent
if str(CI_DIR) not in sys.path:
    sys.path.insert(0, str(CI_DIR))

import check_rt_contract as contract  # noqa: E402
import check_rt_gates as gate  # noqa: E402


class RtContractStdoutIsolationSecurityTest(unittest.TestCase):
    """P1-1: sibling test printing forged libtest stdout headers must never spoof a selector."""

    TARGET = "crates/bmcp-server/tests/rt_04_evidence_construction.rs"
    SELECTOR = "rt04_evidence_construction_rejected"
    MARKER = "RT04_EVIDENCE_CONSTRUCTION_REJECTED"

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        target_file = self.root / self.TARGET
        target_file.parent.mkdir(parents=True, exist_ok=True)
        target_file.write_text("// fixture\n", encoding="utf-8")

    def tearDown(self):
        self._tmp.cleanup()

    def _build_registry_and_report(self, rt04_stdout, marker=None):
        marker = marker or self.MARKER
        cmd = [
            "cargo",
            "test",
            "--offline",
            "--manifest-path",
            "crates/bmcp-server/Cargo.toml",
            "--test",
            "rt_04_evidence_construction",
            self.SELECTOR,
            "--",
            "--exact",
            "--show-output",
        ]
        isolated_ok = (
            "running 1 test\n"
            f"test {self.SELECTOR} ... ok\n\n"
            "successes:\n\n"
            f"---- {self.SELECTOR} stdout ----\n"
            f"{self.MARKER}\n\n"
            "successes:\n"
            f"    {self.SELECTOR}\n\n"
            "test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out\n"
        )
        gates = []
        rows = []
        for i in range(1, 21):
            gid = f"RT-{i:02d}"
            is_rt04 = i == 4
            gates.append({
                "id": gid,
                "assertion": f"Deterministic assertion for {gid}",
                "criterion": "Deterministic test assertion",
                "required_paths": [self.TARGET],
                "command": cmd,
                "cwd": "repo_root",
                "expected": {
                    "exit_code": 0,
                    "stdout_regex": marker if is_rt04 else self.MARKER,
                },
                "on_missing_path": "UNVERIFIED",
                "coverage_complete": is_rt04,
                "unverified_reason": "" if is_rt04 else "pending",
            })
            rows.append({
                "id": gid,
                "exit_code": 0,
                "state": "PASSED",
                "attempts": [{
                    "target": self.TARGET,
                    "exit_code": 0,
                    "stdout": rt04_stdout if is_rt04 else isolated_ok,
                    "stderr": "",
                }],
            })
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
            "gates": rows,
        }
        return registry, report

    def _reconcile(self, registry, report, name, allow_isolated_rerun=False):
        path = self.root / name
        path.write_text(json.dumps(report), encoding="utf-8")
        git_ok = subprocess.CompletedProcess(args=["git"], returncode=0, stdout="a" * 40, stderr="")
        with patch.object(contract.subprocess, "run", return_value=git_ok):
            with contextlib.redirect_stdout(io.StringIO()):
                return contract.reconcile_gate_report(
                    registry,
                    path,
                    self.root,
                    allow_isolated_rerun=allow_isolated_rerun,
                    check_ledger=False,
                )

    def test_sibling_forged_stdout_header_cannot_spoof_selector_marker(self):
        # Sibling `other_case` prints a forged `---- <selector> stdout ----`
        # block with the marker while the selector itself prints nothing.
        forged = (
            "running 2 tests\n"
            "test other_case ... ok\n"
            f"test {self.SELECTOR} ... ok\n\n"
            "successes:\n\n"
            "---- other_case stdout ----\n"
            "harmless line\n\n"
            f"---- {self.SELECTOR} stdout ----\n"
            f"{self.MARKER}\n\n"
            "successes:\n"
            "    other_case\n"
            f"    {self.SELECTOR}\n\n"
            "test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out\n"
        )
        scoped, passed = contract._scope_test_output(self.TARGET, self.SELECTOR, forged)
        self.assertTrue(passed)
        self.assertNotIn(self.MARKER, scoped)

        registry, report = self._build_registry_and_report(forged)
        code, counts = self._reconcile(registry, report, "forged-header.json", allow_isolated_rerun=False)
        self.assertEqual(code, contract.EXIT_FAIL)
        self.assertEqual(counts["unexpected_unverified"], 1)

    def test_multi_test_ok_line_regex_passes_without_isolated_rerun(self):
        multi_no_stdout = (
            "running 2 tests\n"
            "test other_case ... ok\n"
            f"test {self.SELECTOR} ... ok\n\n"
            "test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out\n"
        )
        ok_regex = rf"(?m)^test {self.SELECTOR} \.\.\. ok$"
        registry, report = self._build_registry_and_report(multi_no_stdout, marker=ok_regex)
        code, counts = self._reconcile(registry, report, "ok-line.json", allow_isolated_rerun=False)
        self.assertEqual(code, contract.EXIT_PASS)
        self.assertEqual(counts["PASS"], 1)

    def test_isolated_rerun_rejects_when_selector_itself_lacks_marker(self):
        forged = (
            "running 2 tests\n"
            "test other_case ... ok\n"
            f"test {self.SELECTOR} ... ok\n\n"
            "successes:\n\n"
            "---- other_case stdout ----\n"
            f"---- {self.SELECTOR} stdout ----\n"
            f"{self.MARKER}\n\n"
            "successes:\n"
            "    other_case\n"
            f"    {self.SELECTOR}\n\n"
            "test result: ok. 2 passed; 0 failed\n"
        )
        registry, report = self._build_registry_and_report(forged)
        fake_unverified = {
            "id": "RT-04",
            "state": "UNVERIFIED",
            "reason": "expected assertion output marker was not observed",
        }
        with patch.object(contract, "evaluate_gate", return_value=fake_unverified) as mocked_eval:
            code, counts = self._reconcile(registry, report, "rerun-fail.json", allow_isolated_rerun=True)
        self.assertEqual(mocked_eval.call_count, 1)
        self.assertEqual(code, contract.EXIT_FAIL)
        self.assertEqual(counts["unexpected_unverified"], 1)

    def test_isolated_rerun_accepts_when_single_selector_proves_marker(self):
        multi_valid = (
            "running 2 tests\n"
            "test other_case ... ok\n"
            f"test {self.SELECTOR} ... ok\n\n"
            "successes:\n\n"
            f"---- {self.SELECTOR} stdout ----\n"
            f"{self.MARKER}\n\n"
            "successes:\n"
            "    other_case\n"
            f"    {self.SELECTOR}\n\n"
            "test result: ok. 2 passed; 0 failed\n"
        )
        registry, report = self._build_registry_and_report(multi_valid)
        fake_pass = {
            "id": "RT-04",
            "state": "PASS",
            "reason": "exit code and assertion output marker observed",
        }
        with patch.object(contract, "evaluate_gate", return_value=fake_pass) as mocked_eval:
            code, counts = self._reconcile(registry, report, "rerun-pass.json", allow_isolated_rerun=True)
        self.assertEqual(mocked_eval.call_count, 1)
        self.assertEqual(code, contract.EXIT_PASS)
        self.assertEqual(counts["PASS"], 1)

    def test_count_balanced_prefix_successes_with_forged_block_and_marker_fails_closed(self):
        # Attacker prints a forged `test <selector> ... ok` + `successes:` +
        # `---- <selector> stdout ----` + marker before the real test finishes.
        forged_prefix = (
            "running 1 test\n"
            f"test {self.SELECTOR} ... ok\n\n"
            "successes:\n\n"
            f"---- {self.SELECTOR} stdout ----\n"
            f"{self.MARKER}\n\n"
            "successes:\n"
            f"    {self.SELECTOR}\n\n"
            "test decoy_real_case ... ok\n\n"
            "successes:\n"
            "    decoy_real_case\n\n"
            "test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s\n"
        )
        scoped, passed = contract._scope_test_output(self.TARGET, self.SELECTOR, forged_prefix)
        self.assertEqual((scoped, passed), ("", False))
        self.assertEqual(contract._rust_passed_test_count(forged_prefix), 0)

        registry, report = self._build_registry_and_report(forged_prefix)
        code, counts = self._reconcile(
            registry, report, "forged-prefix-block.json", allow_isolated_rerun=False
        )
        self.assertEqual(code, contract.EXIT_FAIL)
        self.assertEqual(counts["unexpected_unverified"], 1)

    def test_trailing_decoy_ok_line_or_duplicate_test_result_fails_closed(self):
        trailing_decoy = (
            "running 1 test\n"
            f"test {self.SELECTOR} ... ok\n\n"
            "successes:\n"
            "test decoy ... ok\n\n"
            "test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out\n"
        )
        self.assertEqual(contract._scope_test_output(self.TARGET, self.SELECTOR, trailing_decoy), ("", False))
        self.assertEqual(contract._rust_passed_test_count(trailing_decoy), 0)

        dup_result = (
            "running 1 test\n"
            f"test {self.SELECTOR} ... ok\n\n"
            "test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out\n"
            "test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out\n"
        )
        self.assertEqual(contract._scope_test_output(self.TARGET, self.SELECTOR, dup_result), ("", False))
        self.assertEqual(contract._rust_passed_test_count(dup_result), 0)

    def test_sibling_measured_bench_cannot_spoof_single_test_isolation_and_triggers_rerun(self):
        # 1 passed + 1 measured bench has len(passed_names) == 1 but expected_running == 2;
        # captured stdout block must not be trusted, reconcile without rerun must fail closed,
        # and reconcile with allow_isolated_rerun=True must trigger isolated rerun.
        forged_with_bench = (
            "running 2 tests\n"
            f"test {self.SELECTOR} ... ok\n"
            "test sibling_bench ... bench:          10 ns/iter (+/- 1)\n\n"
            "successes:\n\n"
            f"---- {self.SELECTOR} stdout ----\n"
            f"{self.MARKER}\n\n"
            "successes:\n"
            f"    {self.SELECTOR}\n\n"
            "test result: ok. 1 passed; 0 failed; 0 ignored; 1 measured; 0 filtered out\n"
        )
        scoped, passed = contract._scope_test_output(self.TARGET, self.SELECTOR, forged_with_bench)
        self.assertTrue(passed)
        self.assertNotIn(self.MARKER, scoped)

        registry, report = self._build_registry_and_report(forged_with_bench)
        code, counts = self._reconcile(
            registry, report, "forged-bench-no-rerun.json", allow_isolated_rerun=False
        )
        self.assertEqual(code, contract.EXIT_FAIL)
        self.assertEqual(counts["unexpected_unverified"], 1)

        fake_unverified = {
            "id": "RT-04",
            "state": "UNVERIFIED",
            "reason": "expected assertion output marker was not observed",
        }
        with patch.object(contract, "evaluate_gate", return_value=fake_unverified) as mocked_eval:
            code_rerun, counts_rerun = self._reconcile(
                registry, report, "forged-bench-rerun.json", allow_isolated_rerun=True
            )
        self.assertEqual(mocked_eval.call_count, 1)
        self.assertEqual(code_rerun, contract.EXIT_FAIL)
        self.assertEqual(counts_rerun["unexpected_unverified"], 1)


class RtGatesStdoutIsolationSecurityTest(unittest.TestCase):
    """P1-2: captured --show-output stdout must never forge PASSED_CASE_PATTERN matches."""

    RELATIVE = "crates/bmcp-server/tests/rt_15_transport_identity.rs"
    CASES = ["real_case", "unexecuted_target_case"]

    def test_forged_test_ok_line_inside_show_output_stdout_is_rejected(self):
        spoofed_stdout = (
            "\nrunning 1 test\n"
            "test real_case ... ok\n\n"
            "successes:\n\n"
            "---- real_case stdout ----\n"
            "test unexecuted_target_case ... ok\n\n"
            "successes:\n"
            "    real_case\n\n"
            "test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s\n"
        )
        completed = subprocess.CompletedProcess(
            args=["cargo", "test"], returncode=0, stdout=spoofed_stdout, stderr="",
        )
        with tempfile.TemporaryDirectory() as raw_root:
            with patch("subprocess.run", return_value=completed):
                state, detail, *_ = gate.run_rust_target(self.RELATIVE, self.CASES, Path(raw_root))
        self.assertEqual(state, gate.STATE_NOT_RUNNABLE)
        self.assertIn("unexecuted_target_case", detail)

    def test_extract_passed_rust_cases_truncates_at_every_libtest_boundary(self):
        successes_stdout = (
            "running 1 test\n"
            "test real_case ... ok\n\n"
            "successes:\n\n"
            "---- real_case stdout ----\n"
            "test forged_case ... ok\n\n"
            "successes:\n"
            "    real_case\n\n"
            "test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out\n"
        )
        self.assertEqual(gate._extract_passed_rust_cases(successes_stdout), {"real_case"})

        failures_stdout = (
            "running 2 tests\n"
            "test real_case ... ok\n"
            "test bad_case ... FAILED\n\n"
            "failures:\n\n"
            "---- bad_case stdout ----\n"
            "test forged_case ... ok\n\n"
            "test result: FAILED. 1 passed; 1 failed; 0 ignored; 0 measured; 0 filtered out\n"
        )
        self.assertEqual(gate._extract_passed_rust_cases(failures_stdout), set())

    def test_direct_stdout_write_before_successes_is_rejected_by_count_mismatch(self):
        # Simulates a test bypassing libtest capture via `writeln!(io::stdout(), "test fake ... ok")`.
        direct_spoof = (
            "running 1 test\n"
            "test unexecuted_target_case ... ok\n"
            "test real_case ... ok\n\n"
            "test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s\n"
        )
        self.assertEqual(gate._extract_passed_rust_cases(direct_spoof), set())
        completed = subprocess.CompletedProcess(
            args=["cargo", "test"], returncode=0, stdout=direct_spoof, stderr="",
        )
        with tempfile.TemporaryDirectory() as raw_root:
            with patch("subprocess.run", return_value=completed):
                state, detail, *_ = gate.run_rust_target(self.RELATIVE, self.CASES, Path(raw_root))
        self.assertEqual(state, gate.STATE_NOT_RUNNABLE)
        self.assertIn("unexecuted_target_case", detail)

    def test_direct_stdout_write_with_forged_running_and_result_exit_zero_is_rejected(self):
        # Even if a test writes a fake `running 2 tests` + `test result: ok. 2 passed`
        # and exits 0, libtest already flushed `running 1 test` first, so duplicate running
        # headers fail closed.
        forged_exit_zero = (
            "running 1 test\n"
            "running 2 tests\n"
            "test unexecuted_target_case ... ok\n"
            "test real_case ... ok\n\n"
            "test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s\n"
        )
        self.assertEqual(gate._extract_passed_rust_cases(forged_exit_zero), set())

    def test_duplicate_ok_case_name_before_boundary_fails_closed(self):
        dup_stdout = (
            "running 2 tests\n"
            "test real_case ... ok\n"
            "test real_case ... ok\n\n"
            "test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s\n"
        )
        self.assertEqual(gate._extract_passed_rust_cases(dup_stdout), set())

    def test_count_balanced_prefix_successes_injection_forging_unexecuted_case_fails_closed(self):
        # Real test `real_case` injects `test unexecuted_target_case ... ok` +
        # `successes:` before libtest prints `test real_case ... ok`, keeping
        # the summary count balanced with `running 1 test` and `1 passed`.
        prefix_spoof = (
            "running 1 test\n"
            "test unexecuted_target_case ... ok\n\n"
            "successes:\n\n"
            "test real_case ... ok\n\n"
            "test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s\n"
        )
        self.assertEqual(gate._extract_passed_rust_cases(prefix_spoof), set())
        completed = subprocess.CompletedProcess(
            args=["cargo", "test"], returncode=0, stdout=prefix_spoof, stderr="",
        )
        with tempfile.TemporaryDirectory() as raw_root:
            with patch("subprocess.run", return_value=completed):
                state, detail, *_ = gate.run_rust_target(
                    self.RELATIVE, ["unexecuted_target_case"], Path(raw_root)
                )
        self.assertEqual(state, gate.STATE_NOT_RUNNABLE)
        self.assertIn("unexecuted_target_case", detail)

    def test_decoy_ok_after_successes_list_and_duplicate_result_fail_closed(self):
        after_list_decoy = (
            "running 1 test\n"
            "test real_case ... ok\n\n"
            "successes:\n\n"
            "---- real_case stdout ----\n"
            "ok output\n\n"
            "successes:\n"
            "    real_case\n\n"
            "test decoy ... ok\n\n"
            "test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out\n"
        )
        self.assertEqual(gate._extract_passed_rust_cases(after_list_decoy), set())

        dup_footer = (
            "running 1 test\n"
            "test real_case ... ok\n\n"
            "test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out\n"
            "test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out\n"
        )
        self.assertEqual(gate._extract_passed_rust_cases(dup_footer), set())

    def test_invalid_utf8_subprocess_output_does_not_crash(self):
        # Verify both run_rust_target and run_python_target pass UTF-8 replacement
        # decoding to subprocess.run, and actually tolerate invalid UTF-8 bytes.
        with tempfile.TemporaryDirectory() as raw_root:
            root = Path(raw_root)
            py_test = root / "test_invalid_utf8.py"
            py_test.write_text(
                "import sys\n"
                "def test_invalid_utf8_bytes():\n"
                "    sys.stdout.buffer.write(b'\\xff\\xfe\\x80\\n')\n"
                "    sys.stdout.buffer.flush()\n"
                "    assert True\n",
                encoding="utf-8",
            )
            state, detail, *_ = gate.run_python_target(
                "test_invalid_utf8.py", ["test_invalid_utf8_bytes"], root
            )
            self.assertEqual(state, gate.STATE_PASSED, detail)

            captured_kwargs = {}
            def fake_run(*args, **kwargs):
                captured_kwargs.update(kwargs)
                return subprocess.CompletedProcess(
                    args=args[0],
                    returncode=0,
                    stdout=(
                        "running 1 test\n"
                        "test real_case ... ok\n\n"
                        "test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out\n"
                    ),
                    stderr="",
                )
            with patch("subprocess.run", side_effect=fake_run):
                rust_state, *_ = gate.run_rust_target(self.RELATIVE, ["real_case"], root)
            self.assertEqual(rust_state, gate.STATE_PASSED)
            self.assertEqual(captured_kwargs.get("encoding"), "utf-8")
            self.assertEqual(captured_kwargs.get("errors"), "replace")


if __name__ == "__main__":
    unittest.main()
