#!/usr/bin/env python3
"""Unit tests for check_rt_contract.py."""

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

from check_rt_contract import (
    EXIT_FAIL,
    EXIT_PASS,
    EXIT_REGISTRY_ERROR,
    EXIT_UNVERIFIED,
    RegistryError,
    _scope_test_output,
    _selector_passed_in_output,
    evaluate_gate,
    execute_registry,
    reconcile_gate_report,
    load_registry,
    main,
)


class RtContractTests(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

        self.executable = sys.executable

        self.test_file = self.root / "dummy_test.py"
        self.test_file.write_text(
            "# test fixture\n",
            encoding="utf-8",
        )

        self.exclusions = []

    def tearDown(self):
        self.temp.cleanup()

    def gate(
        self,
        gate_id="RT-01",
        command=None,
        marker="ASSERTION_OK",
        coverage_complete=True,
        required_paths=None,
    ):
        if command is None:
            command = [
                self.executable,
                "-c",
                "print('ASSERTION_OK')",
            ]

        if required_paths is None:
            required_paths = ["dummy_test.py"]

        return {
            "id": gate_id,
            "assertion": "test assertion",
            "criterion": "test criterion",
            "command": command,
            "cwd": "repo_root",
            "required_paths": required_paths,
            "expected": {
                "exit_code": 0,
                "stdout_regex": marker,
            },
            "on_missing_path": "UNVERIFIED",
            "unverified_reason": "test coverage incomplete",
            "coverage_complete": coverage_complete,
        }

    def registry(self, *gates, exclusions=None):
        return {
            "schema_version": 1,
            "exclusions": exclusions or [],
            "gates": list(gates),
        }

    def run_registry(self, registry):
        output = io.StringIO()

        with contextlib.redirect_stdout(output):
            code, counts = execute_registry(
                registry,
                self.root,
                timeout=3,
                jobs=1,
            )

        return code, counts, output.getvalue()

    def test_gate_report_reconciliation_uses_single_run(self):
        test_path = "scripts/ci/test_fixture.py"
        (self.root / test_path).parent.mkdir(parents=True, exist_ok=True)
        (self.root / test_path).write_text("# fixture\n", encoding="utf-8")
        gates = [
            self.gate(
                "RT-{:02d}".format(i),
                marker="ASSERTION_OK",
                command=["python3", "-m", "pytest", test_path, "-v"],
                coverage_complete=(i == 1),
                required_paths=[test_path],
            )
            for i in range(1, 21)
        ]
        for gate in gates:
            if not gate["coverage_complete"]:
                gate["unverified_reason"] = "registered partial coverage"
        registry = self.registry(*gates)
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
                    "id": "RT-{:02d}".format(i),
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
        import check_rt_contract
        original = check_rt_contract.subprocess.run
        try:
            check_rt_contract.subprocess.run = lambda *args, **kwargs: type(
                "Completed", (), {"stdout": "a" * 40}
            )()
            path = self.root / "report.json"
            path.write_text(json.dumps(report), encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                code_default, counts = reconcile_gate_report(registry, path, self.root)
                code_strict, _ = reconcile_gate_report(registry, path, self.root, strict_unverified=True)
        finally:
            check_rt_contract.subprocess.run = original
        self.assertEqual((code_default, code_strict), (EXIT_PASS, EXIT_UNVERIFIED))
        self.assertEqual(counts["PASS"], 1)
        self.assertEqual(counts["UNVERIFIED"], 19)
        self.assertEqual(counts["unexpected_unverified"], 0)

    def test_gate_report_reconciliation_rejects_unexpected_unverified(self):
        test_path = "scripts/ci/test_fixture.py"
        (self.root / test_path).parent.mkdir(parents=True, exist_ok=True)
        (self.root / test_path).write_text("# fixture\n", encoding="utf-8")
        gates = [
            self.gate(
                "RT-{:02d}".format(i),
                marker="ASSERTION_OK",
                command=["python3", "-m", "pytest", test_path, "-v"],
                coverage_complete=(i == 1),
                required_paths=[test_path],
            )
            for i in range(1, 21)
        ]
        for gate in gates:
            if not gate["coverage_complete"]:
                gate["unverified_reason"] = "registered partial coverage"
        registry = self.registry(*gates)
        rows = [
            {
                "id": "RT-{:02d}".format(i),
                "exit_code": 0,
                "state": "PASSED",
                "attempts": [{
                    "target": test_path,
                    "exit_code": 0,
                    "stdout": "MISSING_EXPECTED_MARKER" if i == 2 else "ASSERTION_OK",
                    "stderr": "",
                }],
            }
            for i in range(1, 21)
        ]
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
        import check_rt_contract
        original = check_rt_contract.subprocess.run
        try:
            check_rt_contract.subprocess.run = lambda *args, **kwargs: type(
                "Completed", (), {"stdout": "a" * 40}
            )()
            path = self.root / "report.json"
            path.write_text(json.dumps(report), encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                code, counts = reconcile_gate_report(registry, path, self.root)
        finally:
            check_rt_contract.subprocess.run = original
        self.assertEqual(code, EXIT_FAIL)
        self.assertEqual(counts["unexpected_unverified"], 1)


    def test_gate_report_reconciliation_rejects_drifted_command_target(self):
        target_path = "crates/bmcp-server/tests/rt_04_evidence_construction.rs"
        drifted_path = "crates/bmcp-server/tests/rt_04_other_target.rs"
        for rel in (target_path, drifted_path):
            full = self.root / rel
            full.parent.mkdir(parents=True, exist_ok=True)
            full.write_text("// fixture\n", encoding="utf-8")
        gates = []
        for i in range(1, 21):
            test_name = "rt_04_other_target" if i == 4 else "rt_04_evidence_construction"
            gates.append(
                self.gate(
                    "RT-{:02d}".format(i),
                    command=[
                        "cargo",
                        "test",
                        "--offline",
                        "--manifest-path",
                        "crates/bmcp-server/Cargo.toml",
                        "--test",
                        test_name,
                        "rt04_evidence_construction_rejected",
                        "--",
                        "--exact",
                    ],
                    marker="RT04_EVIDENCE_CONSTRUCTION_REJECTED",
                    coverage_complete=(i == 4),
                    required_paths=[target_path],
                )
            )
        registry = self.registry(*gates)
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
                    "id": "RT-{:02d}".format(i),
                    "exit_code": 0,
                    "state": "PASSED",
                    "attempts": [{
                        "target": target_path,
                        "exit_code": 0,
                        "stdout": (
                            "running 1 test\n"
                            "test rt04_evidence_construction_rejected ... ok\n\n"
                            "successes:\n\n"
                            "---- rt04_evidence_construction_rejected stdout ----\n"
                            "RT04_EVIDENCE_CONSTRUCTION_REJECTED\n\n"
                            "successes:\n"
                            "    rt04_evidence_construction_rejected\n\n"
                            "test result: ok. 1 passed; 0 failed\n"
                        ),
                        "stderr": "",
                    }],
                }
                for i in range(1, 21)
            ],
        }
        import check_rt_contract
        original = check_rt_contract.subprocess.run
        try:
            check_rt_contract.subprocess.run = lambda *args, **kwargs: type(
                "Completed", (), {"stdout": "a" * 40}
            )()
            path = self.root / "report-target-drift.json"
            path.write_text(json.dumps(report), encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                code, counts = reconcile_gate_report(registry, path, self.root)
        finally:
            check_rt_contract.subprocess.run = original
        self.assertEqual(code, EXIT_FAIL)
        self.assertEqual(counts["unexpected_unverified"], 1)

    def test_gate_report_reconciliation_rejects_drifted_command_selector(self):
        target_path = "crates/bmcp-server/tests/rt_04_evidence_construction.rs"
        full = self.root / target_path
        full.parent.mkdir(parents=True, exist_ok=True)
        full.write_text("// fixture\n", encoding="utf-8")
        gates = []
        for i in range(1, 21):
            selector = "rt04_drifted_selector" if i == 4 else "rt04_evidence_construction_rejected"
            gates.append(
                self.gate(
                    "RT-{:02d}".format(i),
                    command=[
                        "cargo",
                        "test",
                        "--offline",
                        "--manifest-path",
                        "crates/bmcp-server/Cargo.toml",
                        "--test",
                        "rt_04_evidence_construction",
                        selector,
                        "--",
                        "--exact",
                    ],
                    marker="RT04_EVIDENCE_CONSTRUCTION_REJECTED",
                    coverage_complete=(i == 4),
                    required_paths=[target_path],
                )
            )
        registry = self.registry(*gates)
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
                    "id": "RT-{:02d}".format(i),
                    "exit_code": 0,
                    "state": "PASSED",
                    "attempts": [{
                        "target": target_path,
                        "exit_code": 0,
                        "stdout": (
                            "running 1 test\n"
                            "test rt04_evidence_construction_rejected ... ok\n\n"
                            "successes:\n\n"
                            "---- rt04_evidence_construction_rejected stdout ----\n"
                            "RT04_EVIDENCE_CONSTRUCTION_REJECTED\n\n"
                            "successes:\n"
                            "    rt04_evidence_construction_rejected\n\n"
                            "test result: ok. 1 passed; 0 failed\n"
                        ),
                        "stderr": "",
                    }],
                }
                for i in range(1, 21)
            ],
        }
        import check_rt_contract
        original = check_rt_contract.subprocess.run
        try:
            check_rt_contract.subprocess.run = lambda *args, **kwargs: type(
                "Completed", (), {"stdout": "a" * 40}
            )()
            path = self.root / "report-selector-drift.json"
            path.write_text(json.dumps(report), encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                code, counts = reconcile_gate_report(registry, path, self.root)
        finally:
            check_rt_contract.subprocess.run = original
        self.assertEqual(code, EXIT_FAIL)
        self.assertEqual(counts["unexpected_unverified"], 1)

    def test_gate_report_reconciliation_rejects_wrong_commit(self):
        report = {"schema_version": 2, "commit_sha": "b" * 40, "gates": []}
        import check_rt_contract
        original = check_rt_contract.subprocess.run
        try:
            check_rt_contract.subprocess.run = lambda *args, **kwargs: type(
                "Completed", (), {"stdout": "a" * 40}
            )()
            path = self.root / "report.json"
            path.write_text(json.dumps(report), encoding="utf-8")
            with self.assertRaisesRegex(RegistryError, "does not match current HEAD"):
                reconcile_gate_report(self.registry(), path, self.root)
        finally:
            check_rt_contract.subprocess.run = original

    def test_all_pass_returns_zero(self):
        registry = self.registry(
            self.gate("RT-01"),
            self.gate("RT-02"),
        )

        code, counts, output = self.run_registry(registry)

        self.assertEqual(code, EXIT_PASS)
        self.assertEqual(counts["PASS"], 2)
        self.assertEqual(counts["FAIL"], 0)
        self.assertEqual(counts["UNVERIFIED"], 0)
        self.assertIn(
            "RT CONTRACT SUMMARY: pass=2 fail=0 unverified=0",
            output,
        )

    def test_any_fail_returns_one(self):
        failing = self.gate(
            "RT-01",
            command=[
                self.executable,
                "-c",
                "import sys; print('ASSERTION_FAILED'); sys.exit(7)",
            ],
        )

        code, counts, output = self.run_registry(
            self.registry(failing)
        )

        self.assertEqual(code, EXIT_FAIL)
        self.assertEqual(counts["FAIL"], 1)
        self.assertIn("ASSERTION_FAILED", output)
        self.assertIn("command:", output)
        self.assertIn("exit: 7", output)

    def test_only_unverified_returns_two(self):
        gate = self.gate(
            command=[],
            coverage_complete=False,
        )

        code, counts, output = self.run_registry(
            self.registry(gate)
        )

        self.assertEqual(code, EXIT_UNVERIFIED)
        self.assertEqual(counts["PASS"], 0)
        self.assertEqual(counts["UNVERIFIED"], 1)
        self.assertIn(
            "RT CONTRACT SUMMARY: pass=0 fail=0 unverified=1",
            output,
        )

    def test_fail_and_unverified_returns_one(self):
        failing = self.gate(
            "RT-01",
            command=[
                self.executable,
                "-c",
                "import sys; sys.exit(5)",
            ],
        )

        unverified = self.gate(
            "RT-02",
            command=[],
            coverage_complete=False,
        )

        code, counts, output = self.run_registry(
            self.registry(failing, unverified)
        )

        self.assertEqual(code, EXIT_FAIL)
        self.assertEqual(counts["FAIL"], 1)
        self.assertEqual(counts["UNVERIFIED"], 1)
        self.assertIn(
            "RT CONTRACT SUMMARY: pass=0 fail=1 unverified=1",
            output,
        )

    def test_missing_executable_is_unverified(self):
        gate = self.gate(
            command=[
                str(self.root / "does-not-exist.exe"),
            ],
        )

        result = evaluate_gate(
            gate,
            self.root,
            self.exclusions,
            timeout=3,
        )

        self.assertEqual(result["state"], "UNVERIFIED")
        self.assertIn("executable is unavailable", result["reason"])

    def test_invalid_registry_schema_returns_three(self):
        path = self.root / "invalid.json"
        path.write_text(
            json.dumps({
                "schema_version": 999,
                "exclusions": [],
                "gates": [],
            }),
            encoding="utf-8",
        )

        with self.assertRaises(RegistryError):
            load_registry(path)

        output = io.StringIO()

        with contextlib.redirect_stdout(output):
            code = main([
                "--registry",
                str(path),
            ])

        self.assertEqual(code, EXIT_REGISTRY_ERROR)
        self.assertIn("REGISTRY ERROR:", output.getvalue())

    def test_exclusion_prevents_execution(self):
        excluded = self.root / "excluded.py"
        excluded.write_text("# excluded\n", encoding="utf-8")

        exclusions = [{
            "path": "excluded.py",
            "reason": "test exclusion",
        }]

        gate = self.gate(
            required_paths=["excluded.py"],
        )

        result = evaluate_gate(
            gate,
            self.root,
            exclusions,
            timeout=3,
        )

        self.assertEqual(result["state"], "UNVERIFIED")
        self.assertIn("excluded", result["reason"])

    def test_timeout_is_unverified(self):
        gate = self.gate(
            command=[
                self.executable,
                "-c",
                "import time; time.sleep(5)",
            ],
        )

        result = evaluate_gate(
            gate,
            self.root,
            self.exclusions,
            timeout=1,
        )

        self.assertEqual(result["state"], "UNVERIFIED")
        self.assertIn("timed out", result["reason"])

    def test_nonzero_exit_is_fail(self):
        gate = self.gate(
            command=[
                self.executable,
                "-c",
                "import sys; print('failure evidence'); sys.exit(9)",
            ],
        )

        result = evaluate_gate(
            gate,
            self.root,
            self.exclusions,
            timeout=3,
        )

        self.assertEqual(result["state"], "FAIL")
        self.assertEqual(result["returncode"], 9)
        self.assertIn("failure evidence", result["tail"])

    def test_missing_output_marker_is_unverified(self):
        gate = self.gate(
            command=[
                self.executable,
                "-c",
                "print('SOME_OTHER_OUTPUT')",
            ],
        )

        result = evaluate_gate(
            gate,
            self.root,
            self.exclusions,
            timeout=3,
        )

        self.assertEqual(result["state"], "UNVERIFIED")
        self.assertIn("marker was not observed", result["reason"])

    def test_incomplete_coverage_cannot_pass(self):
        gate = self.gate(
            coverage_complete=False,
        )

        result = evaluate_gate(
            gate,
            self.root,
            self.exclusions,
            timeout=3,
        )

        self.assertEqual(result["state"], "UNVERIFIED")
        self.assertIn("coverage", result["reason"])

    def test_missing_required_test_file_is_unverified(self):
        gate = self.gate(
            required_paths=["missing_test.py"],
        )

        result = evaluate_gate(
            gate,
            self.root,
            self.exclusions,
            timeout=3,
        )

        self.assertEqual(result["state"], "UNVERIFIED")
        self.assertIn("required file is missing", result["reason"])

    def test_registry_rejects_missing_fields(self):
        gates = [
            self.gate("RT-{:02d}".format(i))
            for i in range(1, 21)
        ]

        # 仅移除 RT-01 的 assertion，其余 19 条保持合法。
        del gates[0]["assertion"]

        invalid = self.registry(*gates)

        path = self.root / "missing-fields.json"
        path.write_text(
            json.dumps(invalid),
            encoding="utf-8",
        )

        with self.assertRaises(RegistryError) as caught:
            load_registry(path)

        self.assertIn(
            "assertion",
            str(caught.exception),
            "registry must reject the missing assertion field specifically",
        )

    def test_registry_rejects_calibrated_numeric_assertion(self):
        gates = [
            self.gate("RT-{:02d}".format(i))
            for i in range(1, 21)
        ]

        # 20 条 Gate 均合法，仅 RT-07 的 criterion 违规。
        gates[6]["criterion"] = (
            "Latency must satisfy [待实测校准]"
        )

        invalid = self.registry(*gates)

        path = self.root / "calibrated.json"
        path.write_text(
            json.dumps(invalid),
            encoding="utf-8",
        )

        with self.assertRaises(RegistryError) as caught:
            load_registry(path)

        self.assertIn(
            "calibrated numeric dependency",
            str(caught.exception),
            "registry must reject the calibrated numeric criterion specifically",
        )

    def test_production_rt_contract_uses_show_output_not_nocapture(self):
        prod_path = Path(__file__).resolve().parent / "rt_contract.json"
        registry = load_registry(prod_path)
        cargo_gates = [
            g for g in registry["gates"]
            if g.get("command") and g["command"][0] == "cargo"
        ]
        self.assertEqual(len(cargo_gates), 18)
        for g in cargo_gates:
            self.assertIn("--show-output", g["command"], f"{g['id']} missing --show-output")
            self.assertNotIn("--nocapture", g["command"], f"{g['id']} still uses --nocapture")

    def test_selector_and_marker_match_show_output_and_reject_split_lines(self):
        case_a = "rt_15_invalid_transport_credential_never_reaches_memory_port"
        case_b = "rt_15_transport_identity_reaches_memory_port_and_cannot_be_overridden_by_params"
        show_output = (
            "\nrunning 2 tests\n"
            f"test {case_a} ... ok\n"
            f"test {case_b} ... ok\n\n"
            "successes:\n\n"
            f"---- {case_b} stdout ----\n"
            "RT15_TRANSPORT_IDENTITY_AUTHORITY_PRESERVED\n\n"
            "successes:\n"
            f"    {case_a}\n"
            f"    {case_b}\n\n"
            "test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out\n"
        )
        self.assertTrue(_selector_passed_in_output("rt_15.rs", case_a, show_output))
        self.assertTrue(_selector_passed_in_output("rt_15.rs", case_b, show_output))
        self.assertRegex(show_output, "RT15_TRANSPORT_IDENTITY_AUTHORITY_PRESERVED")

        split_output = (
            "\nrunning 2 tests\n"
            f"test {case_a} ... RT15_TRANSPORT_IDENTITY_AUTHORITY_PRESERVED\n"
            "ok\n"
            f"test {case_b} ... ok\n"
        )
        self.assertFalse(_selector_passed_in_output("rt_15.rs", case_a, split_output))

    def test_stderr_only_marker_is_unverified(self):
        gate = self.gate(
            command=[
                self.executable,
                "-c",
                "import sys; sys.stderr.write('ASSERTION_OK\\n')",
            ],
        )
        result = evaluate_gate(
            gate,
            self.root,
            self.exclusions,
            timeout=3,
        )
        self.assertEqual(result["state"], "UNVERIFIED")
        self.assertIn("marker was not observed", result["reason"])

    def _build_rt04_registry_and_report(self, rt04_stdout, rt04_stderr=""):
        target_path = "crates/bmcp-server/tests/rt_04_evidence_construction.rs"
        full = self.root / target_path
        full.parent.mkdir(parents=True, exist_ok=True)
        full.write_text("// fixture\n", encoding="utf-8")
        gates = [
            self.gate(
                "RT-{:02d}".format(i),
                command=[
                    "cargo",
                    "test",
                    "--offline",
                    "--manifest-path",
                    "crates/bmcp-server/Cargo.toml",
                    "--test",
                    "rt_04_evidence_construction",
                    "rt04_evidence_construction_rejected",
                    "--",
                    "--exact",
                    "--show-output",
                ],
                marker="RT04_EVIDENCE_CONSTRUCTION_REJECTED",
                coverage_complete=(i == 4),
                required_paths=[target_path],
            )
            for i in range(1, 21)
        ]
        valid_stdout = (
            "running 1 test\n"
            "test rt04_evidence_construction_rejected ... ok\n\n"
            "successes:\n\n"
            "---- rt04_evidence_construction_rejected stdout ----\n"
            "RT04_EVIDENCE_CONSTRUCTION_REJECTED\n\n"
            "successes:\n"
            "    rt04_evidence_construction_rejected\n\n"
            "test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out\n"
        )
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
                    "id": "RT-{:02d}".format(i),
                    "exit_code": 0,
                    "state": "PASSED",
                    "attempts": [{
                        "target": target_path,
                        "exit_code": 0,
                        "stdout": rt04_stdout if i == 4 else valid_stdout,
                        "stderr": rt04_stderr if i == 4 else "",
                    }],
                }
                for i in range(1, 21)
            ],
        }
        return self.registry(*gates), report

    def _reconcile_mock_report(self, registry, report, name):
        import check_rt_contract
        original = check_rt_contract.subprocess.run
        try:
            check_rt_contract.subprocess.run = lambda *args, **kwargs: type(
                "Completed", (), {"stdout": "a" * 40}
            )()
            path = self.root / name
            path.write_text(json.dumps(report), encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                return reconcile_gate_report(registry, path, self.root, strict_unverified=False)
        finally:
            check_rt_contract.subprocess.run = original

    def test_gate_report_reconciliation_rejects_stderr_only_marker(self):
        rt04_stdout = (
            "running 1 test\n"
            "test rt04_evidence_construction_rejected ... ok\n\n"
            "test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out\n"
        )
        registry, report = self._build_rt04_registry_and_report(
            rt04_stdout=rt04_stdout,
            rt04_stderr="RT04_EVIDENCE_CONSTRUCTION_REJECTED\n",
        )
        code, counts = self._reconcile_mock_report(registry, report, "report-stderr-only.json")
        self.assertEqual(code, EXIT_FAIL)
        self.assertEqual(counts["unexpected_unverified"], 1)

    def test_gate_report_reconciliation_rejects_cross_case_forged_marker(self):
        forged_stdout = (
            "running 2 tests\n"
            "test other_case ... ok\n"
            "test rt04_evidence_construction_rejected ... ok\n\n"
            "successes:\n\n"
            "---- other_case stdout ----\n"
            "RT04_EVIDENCE_CONSTRUCTION_REJECTED\n\n"
            "successes:\n"
            "    other_case\n"
            "    rt04_evidence_construction_rejected\n\n"
            "test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out\n"
        )
        registry, report = self._build_rt04_registry_and_report(rt04_stdout=forged_stdout)
        code, counts = self._reconcile_mock_report(registry, report, "report-cross-case.json")
        self.assertEqual(code, EXIT_FAIL)
        self.assertEqual(counts["unexpected_unverified"], 1)

    def test_scope_test_output_rejects_forged_selector_line_duplicate_block_and_unscoped_multi(self):
        forged_line = (
            "running 1 test\n"
            "test other_case ... ok\n\n"
            "successes:\n\n"
            "---- other_case stdout ----\n"
            "test rt04_evidence_construction_rejected ... ok\n"
            "RT04_EVIDENCE_CONSTRUCTION_REJECTED\n\n"
            "test result: ok. 1 passed; 0 failed\n"
        )
        self.assertFalse(
            _selector_passed_in_output("rt_04.rs", "rt04_evidence_construction_rejected", forged_line)
        )

        duplicate_block = (
            "running 2 tests\n"
            "test other_case ... ok\n"
            "test rt04_evidence_construction_rejected ... ok\n\n"
            "successes:\n\n"
            "---- other_case stdout ----\n"
            "---- rt04_evidence_construction_rejected stdout ----\n"
            "RT04_EVIDENCE_CONSTRUCTION_REJECTED\n\n"
            "---- rt04_evidence_construction_rejected stdout ----\n"
            "other line\n\n"
            "test result: ok. 2 passed; 0 failed\n"
        )
        scoped, passed = _scope_test_output(
            "rt_04.rs", "rt04_evidence_construction_rejected", duplicate_block
        )
        self.assertFalse(passed)
        self.assertEqual(scoped, "")

        unscoped_multi = (
            "running 2 tests\n"
            "test other_case ... ok\n"
            "test rt04_evidence_construction_rejected ... ok\n"
            "RT04_EVIDENCE_CONSTRUCTION_REJECTED\n"
        )
        scoped_multi, passed_multi = _scope_test_output(
            "rt_04.rs", "rt04_evidence_construction_rejected", unscoped_multi
        )
        self.assertFalse(passed_multi)
        self.assertEqual(scoped_multi, "")
        self.assertNotIn("RT04_EVIDENCE_CONSTRUCTION_REJECTED", scoped_multi)

    def test_gate_report_reconciliation_requires_isolated_single_test_stdout_block(self):
        valid_isolated = (
            "running 1 test\n"
            "test rt04_evidence_construction_rejected ... ok\n\n"
            "successes:\n\n"
            "---- rt04_evidence_construction_rejected stdout ----\n"
            "RT04_EVIDENCE_CONSTRUCTION_REJECTED\n\n"
            "successes:\n"
            "    rt04_evidence_construction_rejected\n\n"
            "test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out\n"
        )
        registry, report = self._build_rt04_registry_and_report(rt04_stdout=valid_isolated)
        code, counts = self._reconcile_mock_report(registry, report, "report-valid-isolated.json")
        self.assertEqual(code, EXIT_PASS)
        self.assertEqual(counts["PASS"], 1)
        self.assertEqual(counts["unexpected_unverified"], 0)

    def test_single_selector_without_stdout_block_rejects_external_marker(self):
        external_only = (
            "running 1 test\n"
            "test rt04_evidence_construction_rejected ... ok\n"
            "RT04_EVIDENCE_CONSTRUCTION_REJECTED\n"
            "test result: ok. 1 passed; 0 failed\n"
        )
        scoped, passed = _scope_test_output(
            "rt_04.rs", "rt04_evidence_construction_rejected", external_only
        )
        self.assertFalse(passed)
        self.assertEqual(scoped, "")
        self.assertNotIn("RT04_EVIDENCE_CONSTRUCTION_REJECTED", scoped)

        registry, report = self._build_rt04_registry_and_report(rt04_stdout=external_only)
        code, counts = self._reconcile_mock_report(registry, report, "report-no-block.json")
        self.assertEqual(code, EXIT_FAIL)
        self.assertEqual(counts["unexpected_unverified"], 1)

    def test_evaluate_gate_rejects_unattributed_rust_selector_marker(self):
        import check_rt_contract
        target_path = "crates/bmcp-server/tests/rt_04_evidence_construction.rs"
        full = self.root / target_path
        full.parent.mkdir(parents=True, exist_ok=True)
        full.write_text("// fixture\n", encoding="utf-8")
        gate = self.gate(
            "RT-04",
            command=[
                "cargo",
                "test",
                "--offline",
                "--manifest-path",
                "crates/bmcp-server/Cargo.toml",
                "--test",
                "rt_04_evidence_construction",
                "rt04_evidence_construction_rejected",
                "--",
                "--exact",
                "--show-output",
            ],
            marker="RT04_EVIDENCE_CONSTRUCTION_REJECTED",
            coverage_complete=True,
            required_paths=[target_path],
        )
        original_run = check_rt_contract.subprocess.run
        original_avail = check_rt_contract._is_executable_available
        try:
            check_rt_contract._is_executable_available = lambda _exe: True
            check_rt_contract.subprocess.run = lambda *args, **kwargs: type(
                "Completed",
                (),
                {
                    "returncode": 0,
                    "stdout": (
                        "running 1 test\n"
                        "test rt04_evidence_construction_rejected ... ok\n"
                        "RT04_EVIDENCE_CONSTRUCTION_REJECTED\n"
                        "test result: ok. 1 passed; 0 failed\n"
                    ),
                    "stderr": "",
                },
            )()
            res = evaluate_gate(gate, self.root, self.exclusions, timeout=3)
        finally:
            check_rt_contract.subprocess.run = original_run
            check_rt_contract._is_executable_available = original_avail
        self.assertEqual(res["state"], "UNVERIFIED")
        self.assertIn("selector did not pass", res["reason"])

    def test_pytest_selector_rejects_external_stdout_marker(self):
        out = "FORGED_MARKER\nscripts/ci/test_x.py::test_one PASSED\n"
        scoped, passed = _scope_test_output("scripts/ci/test_x.py", "test_one", out)
        self.assertTrue(passed)
        self.assertNotIn("FORGED_MARKER", scoped)
        self.assertIn("test_one PASSED", scoped)

    def test_cli_gate_report_with_verdict_out_end_to_end(self):
        import check_rt_contract

        test_path = "scripts/ci/test_fixture.py"
        (self.root / test_path).parent.mkdir(parents=True, exist_ok=True)
        (self.root / test_path).write_text("# fixture\n", encoding="utf-8")
        gates = [
            self.gate(
                "RT-{:02d}".format(i),
                marker="ASSERTION_OK",
                command=["python3", "-m", "pytest", test_path, "-v"],
                coverage_complete=(i == 1),
                required_paths=[test_path],
            )
            for i in range(1, 21)
        ]
        for gate in gates:
            if not gate["coverage_complete"]:
                gate["unverified_reason"] = "registered partial coverage"
        registry = self.registry(*gates)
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
                    "id": "RT-{:02d}".format(i),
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
        verdict_path = self.root / "out" / "rt_verdict_v2.json"
        original = check_rt_contract.subprocess.run
        try:
            check_rt_contract.subprocess.run = lambda *args, **kwargs: type(
                "Completed", (), {"returncode": 0, "stdout": commit, "stderr": ""}
            )()
            with contextlib.redirect_stdout(io.StringIO()):
                rc = check_rt_contract.main([
                    "--registry", str(registry_path),
                    "--repo-root", str(self.root),
                    "--gate-report", str(report_path),
                    "--verdict-out", str(verdict_path),
                ])
        finally:
            check_rt_contract.subprocess.run = original
        self.assertEqual(rc, EXIT_UNVERIFIED)
        self.assertTrue(verdict_path.is_file())
        verdict_data = json.loads(verdict_path.read_text(encoding="utf-8"))
        self.assertEqual(verdict_data["schema_version"], 2)
        self.assertEqual(verdict_data["evidence_freshness"], "FRESH")
        self.assertEqual(verdict_data["claim_status"], "UNVERIFIED")
        self.assertEqual(verdict_data["gate_action"], "BLOCK_RELEASE")

    def test_cli_gate_report_stale_ledger_fail_closed_by_default_and_explicit_opt_in(self):
        import check_rt_contract

        test_path = "scripts/ci/test_fixture.py"
        (self.root / test_path).parent.mkdir(parents=True, exist_ok=True)
        (self.root / test_path).write_text("# fixture\n", encoding="utf-8")
        ledger_path = self.root / "13-engineering-decisions" / "rt-evidence-ledger.md"
        ledger_path.parent.mkdir(parents=True, exist_ok=True)
        ledger_path.write_text("Anchored baseline commit: `{}`\n".format("b" * 40), encoding="utf-8")
        gates = [
            self.gate(
                "RT-{:02d}".format(i),
                marker="ASSERTION_OK",
                command=["python3", "-m", "pytest", test_path, "-v"],
                coverage_complete=(i == 1),
                required_paths=[test_path],
            )
            for i in range(1, 21)
        ]
        for gate in gates:
            if not gate["coverage_complete"]:
                gate["unverified_reason"] = "registered partial coverage"
        registry_path = self.root / "rt_contract.json"
        registry_path.write_text(json.dumps(self.registry(*gates)), encoding="utf-8")
        commit = "a" * 40
        report = {
            "schema_version": 2,
            "commit_sha": commit,
            "exit_code": 0,
            "summary": {"passed": 20, "failed": 0, "not_runnable": 0, "path_missing": 0, "registered_pending": 0},
            "gates": [
                {
                    "id": "RT-{:02d}".format(i),
                    "planned_test_path": test_path,
                    "exit_code": 0,
                    "state": "PASSED",
                    "attempts": [{"target": test_path, "exit_code": 0, "stdout": "ASSERTION_OK", "stderr": ""}],
                }
                for i in range(1, 21)
            ],
        }
        report_path = self.root / "report.json"
        report_path.write_text(json.dumps(report), encoding="utf-8")
        verdict_path = self.root / "out" / "rt_verdict_v2_stale.json"
        original = check_rt_contract.subprocess.run
        try:
            check_rt_contract.subprocess.run = lambda *args, **kwargs: type(
                "Completed", (), {"returncode": 0, "stdout": commit, "stderr": ""}
            )()
            with contextlib.redirect_stdout(io.StringIO()):
                rc_default = check_rt_contract.main([
                    "--registry", str(registry_path),
                    "--repo-root", str(self.root),
                    "--gate-report", str(report_path),
                ])
                rc_unverified_only = check_rt_contract.main([
                    "--registry", str(registry_path),
                    "--repo-root", str(self.root),
                    "--gate-report", str(report_path),
                    "--allow-unverified",
                ])
                rc_opt_in = check_rt_contract.main([
                    "--registry", str(registry_path),
                    "--repo-root", str(self.root),
                    "--gate-report", str(report_path),
                    "--allow-unverified",
                    "--allow-stale-ledger",
                    "--verdict-out", str(verdict_path),
                ])
        finally:
            check_rt_contract.subprocess.run = original
        self.assertEqual(rc_default, EXIT_UNVERIFIED)
        self.assertEqual(rc_unverified_only, EXIT_UNVERIFIED)
        self.assertEqual(rc_opt_in, EXIT_PASS)
        verdict_data = json.loads(verdict_path.read_text(encoding="utf-8"))
        self.assertEqual(verdict_data["evidence_freshness"], "STALE")
        self.assertEqual(verdict_data["claim_status"], "UNVERIFIED")
        self.assertEqual(verdict_data["gate_action"], "BLOCK_RELEASE")



if __name__ == "__main__":
    unittest.main()
