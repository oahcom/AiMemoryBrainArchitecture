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
                "name": f"Gate {gid}",
                "criterion": "Deterministic test assertion",
                "required_paths": [self.TARGET],
                "command": cmd,
                "cwd": ".",
                "expected": {
                    "exit_code": 0,
                    "stdout_regex": marker if is_rt04 else self.MARKER,
                },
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

    def test_should_panic_cases_are_extracted_and_trailing_footer_garbage_rejected(self):
        should_panic_stdout = (
            "running 2 tests\n"
            "test real_case ... ok\n"
            "test panicking_case - should panic ... ok\n\n"
            "test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s\n"
        )
        self.assertEqual(
            gate._extract_passed_rust_cases(should_panic_stdout),
            {"real_case", "panicking_case"},
        )
        scoped, passed = contract._scope_test_output(
            self.RELATIVE, "panicking_case", should_panic_stdout
        )
        self.assertTrue(passed)
        self.assertIn("panicking_case - should panic ... ok", scoped)

        trailing_garbage = (
            "running 1 test\n"
            "test real_case ... ok\n\n"
            "test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s GARBAGE\n"
        )
        self.assertEqual(gate._extract_passed_rust_cases(trailing_garbage), set())

    def test_no_selector_rust_gate_requires_verified_libtest_structure_and_scoped_blocks(self):
        valid_multi = (
            "running 2 tests\n"
            "test case_a ... ok\n"
            "test case_b ... ok\n\n"
            "successes:\n\n"
            "---- case_b stdout ----\n"
            "RT15_TRANSPORT_IDENTITY_AUTHORITY_PRESERVED\n\n"
            "successes:\n"
            "    case_a\n"
            "    case_b\n\n"
            "test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s\n"
        )
        scoped, passed = contract._scope_test_output(self.RELATIVE, None, valid_multi)
        self.assertTrue(passed)
        self.assertIn("RT15_TRANSPORT_IDENTITY_AUTHORITY_PRESERVED", scoped)

        zero_tests = (
            "running 0 tests\n"
            "RT15_TRANSPORT_IDENTITY_AUTHORITY_PRESERVED\n"
            "test result: ok. 0 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s\n"
        )
        self.assertEqual(contract._scope_test_output(self.RELATIVE, None, zero_tests), ("", False))

        unattributed = (
            "running 1 test\n"
            "test case_a ... ok\n"
            "RT15_TRANSPORT_IDENTITY_AUTHORITY_PRESERVED\n"
            "test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s\n"
        )
        scoped_unattr, passed_unattr = contract._scope_test_output(self.RELATIVE, None, unattributed)
        self.assertTrue(passed_unattr)
        self.assertNotIn("RT15_TRANSPORT_IDENTITY_AUTHORITY_PRESERVED", scoped_unattr)

        missing_footer = "running 1 test\ntest case_a ... ok\nRT15_TRANSPORT_IDENTITY_AUTHORITY_PRESERVED\n"
        self.assertEqual(contract._scope_test_output(self.RELATIVE, None, missing_footer), ("", False))


class RtContractCliIsolatedRerunFlagTest(unittest.TestCase):
    """--gate-report defaults to read-only (no live rerun) unless --allow-isolated-rerun is passed."""

    def test_cli_gate_report_defaults_to_no_rerun_and_flag_enables_it(self):
        with tempfile.TemporaryDirectory() as raw_root:
            root = Path(raw_root)
            helper = RtContractStdoutIsolationSecurityTest()
            helper.root = root
            target_file = root / helper.TARGET
            target_file.parent.mkdir(parents=True, exist_ok=True)
            target_file.write_text("// fixture\n", encoding="utf-8")
            multi_stdout = (
                "running 2 tests\n"
                "test other_case ... ok\n"
                f"test {helper.SELECTOR} ... ok\n\n"
                "successes:\n\n"
                f"---- {helper.SELECTOR} stdout ----\n"
                f"{helper.MARKER}\n\n"
                "test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out\n"
            )
            registry, report = helper._build_registry_and_report(multi_stdout)
            for g in registry["gates"]:
                g["assertion"] = g.pop("name")
                g["cwd"] = "repo_root"
                g["on_missing_path"] = "UNVERIFIED"
            reg_path = root / "rt_contract.json"
            rep_path = root / "report.json"
            reg_path.write_text(json.dumps(registry), encoding="utf-8")
            rep_path.write_text(json.dumps(report), encoding="utf-8")
            git_ok = subprocess.CompletedProcess(args=["git"], returncode=0, stdout="a" * 40, stderr="")
            fake_pass = {"id": "RT-04", "state": "PASS", "reason": "exit code and assertion output marker observed"}

            with (
                patch.object(contract.subprocess, "run", return_value=git_ok),
                patch.object(contract, "evaluate_gate", return_value=fake_pass) as mocked_eval,
                contextlib.redirect_stdout(io.StringIO()),
            ):
                default_rc = contract.main(["--registry", str(reg_path), "--repo-root", str(root), "--gate-report", str(rep_path)])
            self.assertEqual(default_rc, contract.EXIT_FAIL)
            self.assertEqual(mocked_eval.call_count, 0)

            with (
                patch.object(contract.subprocess, "run", return_value=git_ok),
                patch.object(contract, "evaluate_gate", return_value=fake_pass) as mocked_eval,
                contextlib.redirect_stdout(io.StringIO()),
            ):
                opted_rc = contract.main([
                    "--registry", str(reg_path),
                    "--repo-root", str(root),
                    "--gate-report", str(rep_path),
                    "--allow-isolated-rerun",
                ])
            self.assertEqual(opted_rc, contract.EXIT_PASS)
            self.assertEqual(mocked_eval.call_count, 1)


class RustShowOutputTest(unittest.TestCase):
    """libtest must use --show-output (never --nocapture) while keeping strict parsing."""

    RELATIVE = "crates/bmcp-server/tests/rt_15_transport_identity.rs"
    CASES = [
        "rt_15_invalid_transport_credential_never_reaches_memory_port",
        "rt_15_transport_identity_reaches_memory_port_and_cannot_be_overridden_by_params",
    ]

    def test_run_rust_target_uses_show_output_not_nocapture(self):
        show_output_stdout = (
            "\nrunning 2 tests\n"
            f"test {self.CASES[0]} ... ok\n"
            f"test {self.CASES[1]} ... ok\n\n"
            "successes:\n\n"
            f"---- {self.CASES[1]} stdout ----\n"
            "RT15_TRANSPORT_IDENTITY_AUTHORITY_PRESERVED\n\n"
            "successes:\n"
            f"    {self.CASES[0]}\n"
            f"    {self.CASES[1]}\n\n"
            "test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s\n"
        )
        completed = subprocess.CompletedProcess(
            args=["cargo", "test"], returncode=0, stdout=show_output_stdout, stderr="",
        )
        with tempfile.TemporaryDirectory() as raw_root:
            root = Path(raw_root)
            with patch("subprocess.run", return_value=completed) as mocked:
                result = gate.run_rust_target(self.RELATIVE, self.CASES, root)
            invoked_argv = mocked.call_args.args[0]
        state, detail, command, exit_code, _duration_ms, _attempts = result
        self.assertIn("--show-output", invoked_argv)
        self.assertNotIn("--nocapture", invoked_argv)
        self.assertNotIn("--test-threads=1", invoked_argv)
        self.assertIn("--show-output", command)
        self.assertNotIn("--nocapture", command)
        self.assertEqual(state, gate.STATE_PASSED, detail)
        self.assertEqual(exit_code, 0)

    def test_interleaved_split_libtest_line_remains_fail_closed(self):
        mangled_stdout = (
            "\nrunning 2 tests\n"
            f"test {self.CASES[0]} ... RT15_TRANSPORT_IDENTITY_AUTHORITY_PRESERVED\n"
            "ok\n"
            f"test {self.CASES[1]} ... ok\n\n"
            "test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s\n"
        )
        completed = subprocess.CompletedProcess(
            args=["cargo", "test"], returncode=0, stdout=mangled_stdout, stderr="",
        )
        with tempfile.TemporaryDirectory() as raw_root:
            root = Path(raw_root)
            with patch("subprocess.run", return_value=completed):
                result = gate.run_rust_target(self.RELATIVE, self.CASES, root)
        state, detail, _command, _exit_code, _duration_ms, _attempts = result
        self.assertEqual(state, gate.STATE_NOT_RUNNABLE)
        self.assertIn(self.CASES[0], detail)



class PreHeaderSpoofingRegressionTests(unittest.TestCase):
    """P0-1 regression: forged `test ... ok` before `running N tests` must never pass."""

    FORGED_PRE_HEADER_STDOUT = (
        "test rt_01_forged_pre_header ... ok\n"
        "\nrunning 1 test\n"
        "test rt_01_actual_case ... ok\n\n"
        "test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s\n"
    )

    def test_pre_running_header_forged_line_rejected_with_selector(self):
        scoped, ok = contract._scope_test_output(
            "crates/bmcp-server/tests/rt_example.rs",
            "rt_01_forged_pre_header",
            self.FORGED_PRE_HEADER_STDOUT,
        )
        self.assertFalse(ok)
        self.assertEqual(scoped, "")

        scoped_real, ok_real = contract._scope_test_output(
            "crates/bmcp-server/tests/rt_example.rs",
            "rt_01_actual_case",
            self.FORGED_PRE_HEADER_STDOUT,
        )
        self.assertTrue(ok_real)
        self.assertEqual(scoped_real, "test rt_01_actual_case ... ok")

    def test_pre_running_header_forged_line_excluded_without_selector(self):
        scoped, ok = contract._scope_test_output(
            "crates/bmcp-server/tests/rt_example.rs",
            None,
            self.FORGED_PRE_HEADER_STDOUT,
        )
        self.assertTrue(ok)
        self.assertIn("test rt_01_actual_case ... ok", scoped)
        self.assertNotIn("rt_01_forged_pre_header", scoped)


if __name__ == "__main__":
    unittest.main()
