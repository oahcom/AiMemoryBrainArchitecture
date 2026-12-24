#!/usr/bin/env python3
"""Stdlib-only contract tests for scripts/ci/assert_manifest_blob_pin_negative.py."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import types
import unittest
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[3]
SCRIPT_PATH = REPO_ROOT / "scripts" / "ci" / "assert_manifest_blob_pin_negative.py"


def _load_module() -> types.ModuleType:
    spec = importlib.util.spec_from_file_location(
        "assert_manifest_blob_pin_negative_under_test",
        SCRIPT_PATH,
    )
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load module spec from {SCRIPT_PATH}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


MOD = _load_module()


def _valid_checker_lines() -> list[str]:
    lines = [MOD.EXPECTED_SUMMARY]
    lines.extend(f"MISMATCH item-{i}" for i in range(MOD.EXPECTED_MISMATCHES))
    lines.extend(
        f"INCOMPLETE UNRESOLVED(blob-{i})"
        for i in range(MOD.EXPECTED_UNRESOLVED)
    )
    return lines


def _write_fake_checker(
    root: Path,
    *,
    exit_code: int,
    stdout_text: str = "",
    stderr_text: str = "",
    record_file: Path | None = None,
) -> Path:
    checker = root / "scripts" / "ci" / "check_manifest_blob_pins.py"
    checker.parent.mkdir(parents=True, exist_ok=True)
    record_snippet = ""
    if record_file is not None:
        record_snippet = (
            f"Path({str(record_file)!r}).write_text("
            "json.dumps({'argv': sys.argv[1:], 'cwd': str(Path.cwd().resolve())}), "
            "encoding='utf-8')\n"
        )
    source = (
        "import json\n"
        "from pathlib import Path\n"
        "import sys\n"
        f"{record_snippet}"
        f"sys.stdout.write({stdout_text!r})\n"
        f"sys.stderr.write({stderr_text!r})\n"
        f"raise SystemExit({exit_code!r})\n"
    )
    checker.write_text(source, encoding="utf-8")
    return checker


def _run_cli(args: list[str], *, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-S", str(SCRIPT_PATH), *args],
        cwd=str(cwd or REPO_ROOT),
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )


class TestConstantsAndInvariants(unittest.TestCase):
    def test_expected_commit_is_immutable_40_char_hex(self) -> None:
        self.assertEqual(
            MOD.EXPECTED_COMMIT,
            "9a2063ae1fa5d905b3817cd4eddba065a06daa73",
        )
        self.assertRegex(MOD.EXPECTED_COMMIT, r"^[0-9a-f]{40}$")

    def test_expected_summary_matches_constants(self) -> None:
        self.assertEqual(
            MOD.EXPECTED_PINS_CHECKED + MOD.EXPECTED_INVALID,
            MOD.EXPECTED_PINS,
        )
        self.assertEqual(
            MOD.EXPECTED_MISMATCHES + MOD.EXPECTED_REFERENCE_MODE_FINDINGS,
            146,
        )
        self.assertEqual(MOD.EXPECTED_MISMATCH_DIAGNOSTICS, MOD.EXPECTED_MISMATCHES)
        self.assertEqual(MOD.EXPECTED_UNBOUND, 0)
        self.assertEqual(MOD.EXPECTED_UNRESOLVED, 4)
        self.assertEqual(MOD.EXPECTED_EXCLUDED, 0)
        self.assertEqual(MOD.EXPECTED_PATH_MISSING, 0)
        self.assertEqual(MOD.EXPECTED_INCOMPLETE, 0)

        expected = (
            f"main={MOD.EXPECTED_COMMIT} "
            "manifests=108 "
            f"pins={MOD.EXPECTED_PINS} "
            f"ok={MOD.EXPECTED_OK} "
            f"mismatch={MOD.EXPECTED_MISMATCHES + MOD.EXPECTED_REFERENCE_MODE_FINDINGS} "
            f"path_missing={MOD.EXPECTED_PATH_MISSING} "
            f"incomplete={MOD.EXPECTED_INCOMPLETE} "
            f"unbound={MOD.EXPECTED_UNRESOLVED} "
            f"excluded={MOD.EXPECTED_EXCLUDED} "
            f"invalid={MOD.EXPECTED_INVALID} "
            f"pins_checked={MOD.EXPECTED_PINS_CHECKED}"
        )
        self.assertEqual(MOD.EXPECTED_SUMMARY, expected)


class TestEmitCheckerOutput(unittest.TestCase):
    def _capture(self, stdout_text: str, stderr_text: str) -> tuple[str, str]:
        fake_res = subprocess.CompletedProcess(
            args=["checker"],
            returncode=1,
            stdout=stdout_text,
            stderr=stderr_text,
        )
        out_buf = io.StringIO()
        err_buf = io.StringIO()
        with contextlib.redirect_stdout(out_buf), contextlib.redirect_stderr(err_buf):
            MOD.emit_checker_output(fake_res)
        return out_buf.getvalue(), err_buf.getvalue()

    def test_appends_missing_trailing_newlines(self) -> None:
        out, err = self._capture("line-out", "line-err")
        self.assertEqual(out, "line-out\n")
        self.assertEqual(err, "line-err\n")

    def test_does_not_double_trailing_newlines(self) -> None:
        out, err = self._capture("line-out\n", "line-err\n")
        self.assertEqual(out, "line-out\n")
        self.assertEqual(err, "line-err\n")

    def test_empty_streams_emit_nothing(self) -> None:
        out, err = self._capture("", "")
        self.assertEqual(out, "")
        self.assertEqual(err, "")


class TestMainContract(unittest.TestCase):
    def test_exact_negative_sample_passes_and_forwards_args(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            record = root / "invocation.json"
            stdout_text = "\n".join(_valid_checker_lines()) + "\n"
            _write_fake_checker(
                root,
                exit_code=1,
                stdout_text=stdout_text,
                record_file=record,
            )

            proc = _run_cli(["--root", str(root)])
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            self.assertEqual(proc.stderr, "")
            self.assertIn("NEGATIVE_ASSERTION_PASS: immutable sample rejected; ", proc.stdout)
            self.assertIn(MOD.EXPECTED_SUMMARY, proc.stdout)
            self.assertIn(
                "sixclass: unresolved=4 unbound=0 legacy_summary_unbound=4",
                proc.stdout,
            )

            invocation = json.loads(record.read_text(encoding="utf-8"))
            self.assertEqual(invocation["argv"], ["--commit", MOD.EXPECTED_COMMIT])
            self.assertEqual(invocation["cwd"], str(root.resolve()))

    def test_explicit_expected_commit_and_relative_root_succeed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            parent = Path(tmp)
            root = parent / "repo_fixture"
            stdout_text = "\n".join(_valid_checker_lines())
            _write_fake_checker(root, exit_code=1, stdout_text=stdout_text)

            proc = _run_cli(
                ["--root", "repo_fixture", "--commit", MOD.EXPECTED_COMMIT],
                cwd=parent,
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            self.assertIn("NEGATIVE_ASSERTION_PASS:", proc.stdout)

    def test_non_fixture_commit_returns_exit_2_without_needing_checker(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            proc = _run_cli(["--root", tmp, "--commit", "0" * 40])
            self.assertEqual(proc.returncode, 2)
            self.assertEqual(proc.stdout, "")
            self.assertIn(
                "INCOMPLETE: negative assertion is restricted to its immutable fixture",
                proc.stderr,
            )

    def test_missing_checker_returns_exit_2(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            proc = _run_cli(["--root", tmp])
            self.assertEqual(proc.returncode, 2)
            self.assertEqual(proc.stdout, "")
            self.assertIn("INCOMPLETE: checker not found:", proc.stderr)
            self.assertIn("check_manifest_blob_pins.py", proc.stderr)

    def test_checker_oserror_returns_exit_2(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_fake_checker(root, exit_code=1)
            err_buf = io.StringIO()
            with (
                mock.patch.object(sys, "argv", [str(SCRIPT_PATH), "--root", str(root)]),
                mock.patch.object(subprocess, "run", side_effect=OSError("exec denied")),
                contextlib.redirect_stderr(err_buf),
            ):
                rc = MOD.main()
            self.assertEqual(rc, 2)
            self.assertIn("INCOMPLETE: checker could not execute: exec denied", err_buf.getvalue())

    def test_checker_exit_2_returns_exit_2_and_emits_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_fake_checker(
                root,
                exit_code=2,
                stdout_text="checker partial stdout",
                stderr_text="checker fatal stderr",
            )
            proc = _run_cli(["--root", str(root)])
            self.assertEqual(proc.returncode, 2)
            self.assertEqual(proc.stdout, "checker partial stdout\n")
            self.assertIn("checker fatal stderr\n", proc.stderr)
            self.assertIn("INCOMPLETE: negative-sample checker returned exit 2", proc.stderr)

    def test_checker_exit_0_is_violation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_fake_checker(
                root,
                exit_code=0,
                stdout_text="\n".join(_valid_checker_lines()),
            )
            proc = _run_cli(["--root", str(root)])
            self.assertEqual(proc.returncode, 1)
            self.assertIn(MOD.EXPECTED_SUMMARY, proc.stdout)
            self.assertIn(
                "VIOLATION: negative sample was not rejected; checker exit=0, expected=1",
                proc.stderr,
            )

    def test_checker_unexpected_exit_code_is_violation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_fake_checker(root, exit_code=3, stdout_text="boom")
            proc = _run_cli(["--root", str(root)])
            self.assertEqual(proc.returncode, 1)
            self.assertEqual(proc.stdout, "boom\n")
            self.assertIn(
                "VIOLATION: negative sample was not rejected; checker exit=3, expected=1",
                proc.stderr,
            )

    def test_evidence_mismatch_variants_return_exit_1(self) -> None:
        def mutate_wrong_summary(lines: list[str]) -> list[str]:
            out = list(lines)
            out[0] = out[0].replace("ok=153", "ok=154")
            return out

        def mutate_missing_summary(lines: list[str]) -> list[str]:
            return lines[1:]

        def mutate_duplicate_summary(lines: list[str]) -> list[str]:
            return [lines[0], *lines]

        def mutate_too_few_mismatches(lines: list[str]) -> list[str]:
            idx = next(i for i, line in enumerate(lines) if line.startswith("MISMATCH "))
            return lines[:idx] + lines[idx + 1 :]

        def mutate_extra_mismatch(lines: list[str]) -> list[str]:
            return [*lines, "MISMATCH extra"]

        def mutate_path_missing(lines: list[str]) -> list[str]:
            return [*lines, "PATH_MISSING some/file.md"]

        def mutate_non_unresolved_incomplete(lines: list[str]) -> list[str]:
            return [*lines, "INCOMPLETE other diagnostic"]

        def mutate_unbound_blob(lines: list[str]) -> list[str]:
            return [*lines, "UNBOUND_BLOB_SHA256 extra"]

        def mutate_too_few_unresolved(lines: list[str]) -> list[str]:
            idx = next(
                i for i, line in enumerate(lines) if line.startswith("INCOMPLETE UNRESOLVED(")
            )
            return lines[:idx] + lines[idx + 1 :]

        def mutate_extra_unresolved(lines: list[str]) -> list[str]:
            return [*lines, "INCOMPLETE UNRESOLVED(extra)"]

        cases = [
            ("wrong_summary", mutate_wrong_summary),
            ("missing_summary", mutate_missing_summary),
            ("duplicate_summary", mutate_duplicate_summary),
            ("too_few_mismatches", mutate_too_few_mismatches),
            ("extra_mismatch", mutate_extra_mismatch),
            ("path_missing", mutate_path_missing),
            ("non_unresolved_incomplete", mutate_non_unresolved_incomplete),
            ("unbound_blob", mutate_unbound_blob),
            ("too_few_unresolved", mutate_too_few_unresolved),
            ("extra_unresolved", mutate_extra_unresolved),
        ]

        for name, mutator in cases:
            with self.subTest(case=name), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                lines = mutator(_valid_checker_lines())
                _write_fake_checker(
                    root,
                    exit_code=1,
                    stdout_text="\n".join(lines),
                    stderr_text="diag",
                )
                proc = _run_cli(["--root", str(root)])
                self.assertEqual(proc.returncode, 1, msg=f"{name}: stderr={proc.stderr}")
                self.assertTrue(proc.stdout.endswith("\n"))
                self.assertIn("diag\n", proc.stderr)
                self.assertIn(
                    "VIOLATION: negative sample rejection did not produce the "
                    "expected immutable evidence",
                    proc.stderr,
                )

    def test_extra_informational_lines_do_not_break_exact_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            lines = ["NOTE: informational header", *_valid_checker_lines(), "OK: clean item"]
            _write_fake_checker(
                root,
                exit_code=1,
                stdout_text="\n".join(lines) + "\n",
            )
            proc = _run_cli(["--root", str(root)])
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            self.assertIn("NEGATIVE_ASSERTION_PASS:", proc.stdout)

    def test_no_third_party_imports_in_test_file(self) -> None:
        text = Path(__file__).read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"^\s*(import|from)\s+pytest\b", text, re.MULTILINE))


if __name__ == "__main__":
    unittest.main()
