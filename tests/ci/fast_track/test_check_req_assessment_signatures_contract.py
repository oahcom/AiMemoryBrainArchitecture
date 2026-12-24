#!/usr/bin/env python3
"""Stdlib-only contract unit and CLI tests for scripts/ci/check_req_assessment_signatures.py."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
SCRIPT_PATH = REPO_ROOT / "scripts" / "ci" / "check_req_assessment_signatures.py"


def _load_module():
    spec = importlib.util.spec_from_file_location(
        "check_req_assessment_signatures_under_test", SCRIPT_PATH
    )
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load module spec from {SCRIPT_PATH}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


mod = _load_module()


def _valid_doc(
    relative: str,
    assessor: str,
    *,
    assessed_version: str | None = None,
    evidence_baseline: str | None = None,
    quote_assessor: bool = False,
    quote_version: bool = True,
    quote_baseline: bool = True,
) -> str:
    version = mod.ASSESSED_VERSION if assessed_version is None else assessed_version
    baseline = (
        f"main@{mod.ASSESSED_VERSION}:{relative}"
        if evidence_baseline is None
        else evidence_baseline
    )
    assessor_val = f"`{assessor}`" if quote_assessor else assessor
    version_val = f"`{version}`" if quote_version else version
    baseline_val = f"`{baseline}`" if quote_baseline else baseline
    return (
        "# Assessment Header\n\n"
        f"- assessor: {assessor_val}\n"
        f"- assessed_version: {version_val}\n"
        f"- evidence_baseline: {baseline_val}\n"
    )


class _FixtureTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmpdir.cleanup)
        self.root = Path(self._tmpdir.name)
        self._populate_valid_tree()

    def _populate_valid_tree(self) -> None:
        for relative, assessor in mod.FILES:
            self._write_doc(relative, _valid_doc(relative, assessor))

    def _write_doc(self, relative: str, content: str) -> Path:
        target = self.root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        return target


class TestModuleConstantsAndRegex(unittest.TestCase):
    def test_constants_contract(self) -> None:
        self.assertIsInstance(mod.ASSESSED_VERSION, str)
        self.assertIsNotNone(mod.SHA40.fullmatch(mod.ASSESSED_VERSION))
        self.assertEqual(len(mod.ASSESSED_VERSION), 40)

        self.assertEqual(
            mod.FIELDS,
            ("assessor", "assessed_version", "evidence_baseline"),
        )
        self.assertEqual(len(mod.FILES), 4)
        self.assertEqual(
            [rel for rel, _ in mod.FILES],
            [
                "reviews/architecture/SYS-RISK-001.en.md",
                "reviews/architecture/SYS-RISK-001.zh-CN.md",
                "reviews/complexity/architecture-complexity-assessment.en.md",
                "reviews/complexity/architecture-complexity-assessment.zh-CN.md",
            ],
        )
        for rel, assessor in mod.FILES:
            self.assertTrue(rel.endswith(".md"))
            self.assertTrue(assessor.strip())

    def test_sha40_regex_boundaries(self) -> None:
        valid_samples = [
            "0" * 40,
            "a" * 40,
            "0123456789abcdef" * 2 + "01234567",
            mod.ASSESSED_VERSION,
        ]
        for sample in valid_samples:
            with self.subTest(valid=sample):
                self.assertIsNotNone(mod.SHA40.fullmatch(sample))

        invalid_samples = [
            "",
            "0" * 39,
            "0" * 41,
            mod.ASSESSED_VERSION.upper(),
            "A" + "0" * 39,
            "g" + "0" * 39,
            "0" * 39 + " ",
            " " + "0" * 39,
            "0" * 40 + "\n",
        ]
        for sample in invalid_samples:
            with self.subTest(invalid=sample):
                self.assertIsNone(mod.SHA40.fullmatch(sample))


class TestHelperFunctions(unittest.TestCase):
    def test_unquote_backtick_contract(self) -> None:
        cases = [
            ("`abc`", "abc"),
            ("``", ""),
            ("```", "`"),
            ("``abc``", "`abc`"),
            ("`", "`"),
            ("`abc", "`abc"),
            ("abc`", "abc`"),
            ("abc", "abc"),
            ("", ""),
            ('"abc"', '"abc"'),
            ("'abc'", "'abc'"),
            ("`a` `b`", "a` `b"),
        ]
        for raw, expected in cases:
            with self.subTest(raw=raw):
                self.assertEqual(mod._unquote(raw), expected)

    def test_values_extraction_and_non_matches(self) -> None:
        content = (
            "assessor: ignored-no-bullet\n"
            "* assessor: ignored-asterisk-bullet\n"
            "- Assessor: ignored-wrong-case\n"
            "- my_assessor: ignored-prefix\n"
            "- assessor_id: ignored-suffix\n"
            "prefix - assessor: ignored-midline\n"
            "  -   assessor  :   First Value   \n"
            "\t-assessor:Second:With:Colons\r\n"
            "- assessor:\n"
        )
        self.assertEqual(
            mod._values(content, "assessor"),
            ["First Value", "Second:With:Colons", ""],
        )

    def test_values_returns_empty_list_when_absent(self) -> None:
        self.assertEqual(mod._values("# Title\n- other: value\n", "assessor"), [])


class TestInspectPassContracts(_FixtureTestCase):
    def test_all_four_valid_documents_pass_in_fixed_order(self) -> None:
        results = mod.inspect(self.root)
        expected = [
            f"PASS {relative}: assessor, assessed_version, evidence_baseline"
            for relative, _ in mod.FILES
        ]
        self.assertEqual(results, expected)

    def test_unquoted_and_backticked_valid_values_both_pass(self) -> None:
        for idx, (relative, assessor) in enumerate(mod.FILES):
            content = _valid_doc(
                relative,
                assessor,
                quote_assessor=(idx % 2 == 0),
                quote_version=(idx % 2 == 1),
                quote_baseline=(idx % 2 == 1),
            )
            self._write_doc(relative, content)
        results = mod.inspect(self.root)
        self.assertEqual(len(results), 4)
        self.assertTrue(all(line.startswith("PASS ") for line in results))

    def test_indented_bullets_crlf_and_surrounding_markdown_pass(self) -> None:
        relative, assessor = mod.FILES[0]
        content = (
            "# SYS-RISK-001\r\n"
            "\r\n"
            "Some introductory prose mentioning assessor: decoy.\r\n"
            "  -  assessor  :  " + assessor + "  \r\n"
            "- extra_field: ignored\r\n"
            "\t- assessed_version : `" + mod.ASSESSED_VERSION + "`\t\r\n"
            "  - evidence_baseline: `main@" + mod.ASSESSED_VERSION + ":" + relative + "`\r\n"
            "\r\n"
            "## Findings\r\n"
            "- item 1\r\n"
        )
        self._write_doc(relative, content)
        results = mod.inspect(self.root)
        self.assertEqual(
            results[0],
            f"PASS {relative}: assessor, assessed_version, evidence_baseline",
        )

    def test_inspect_output_is_deterministic(self) -> None:
        first = mod.inspect(self.root)
        second = mod.inspect(self.root)
        self.assertEqual(first, second)


class TestInspectFileFailureContracts(_FixtureTestCase):
    def test_missing_file_fails_without_short_circuiting_others(self) -> None:
        relative, _ = mod.FILES[1]
        (self.root / relative).unlink()

        results = mod.inspect(self.root)
        self.assertEqual(len(results), 4)
        self.assertEqual(results[1], f"FAIL {relative}: file missing")
        for idx in (0, 2, 3):
            self.assertTrue(results[idx].startswith(f"PASS {mod.FILES[idx][0]}:"))

    def test_directory_at_target_path_fails_as_file_missing(self) -> None:
        relative, _ = mod.FILES[2]
        target = self.root / relative
        target.unlink()
        target.mkdir()

        results = mod.inspect(self.root)
        self.assertEqual(results[2], f"FAIL {relative}: file missing")

    def test_broken_symlink_fails_as_file_missing(self) -> None:
        relative, _ = mod.FILES[3]
        target = self.root / relative
        target.unlink()
        target.symlink_to(self.root / "does-not-exist.md")

        results = mod.inspect(self.root)
        self.assertEqual(results[3], f"FAIL {relative}: file missing")

    def test_invalid_utf8_bytes_fail_with_unicode_decode_error(self) -> None:
        relative, _ = mod.FILES[0]
        (self.root / relative).write_bytes(b"\xff\xfe\x00\x80")

        results = mod.inspect(self.root)
        self.assertEqual(
            results[0],
            f"FAIL {relative}: unable to read file (UnicodeDecodeError)",
        )

    def test_unreadable_file_fails_with_permission_error(self) -> None:
        if hasattr(os, "geteuid") and os.geteuid() == 0:
            self.skipTest("Root bypasses chmod 0o000 read restriction")
        relative, _ = mod.FILES[0]
        target = self.root / relative
        target.chmod(0o000)
        self.addCleanup(lambda: target.chmod(0o644) if target.exists() else None)

        results = mod.inspect(self.root)
        self.assertEqual(
            results[0],
            f"FAIL {relative}: unable to read file (PermissionError)",
        )

    def test_empty_and_whitespace_only_files_fail(self) -> None:
        for payload in ("", "   ", "\n\t\r\n"):
            with self.subTest(payload=repr(payload)):
                relative, _ = mod.FILES[0]
                self._write_doc(relative, payload)
                results = mod.inspect(self.root)
                self.assertEqual(results[0], f"FAIL {relative}: file is empty")


class TestInspectFieldFailureContracts(_FixtureTestCase):
    def test_missing_each_field_fails_closed(self) -> None:
        relative, assessor = mod.FILES[0]
        base_lines = _valid_doc(relative, assessor).splitlines()
        for field in mod.FIELDS:
            with self.subTest(field=field):
                filtered = [
                    line for line in base_lines if not line.startswith(f"- {field}:")
                ]
                self._write_doc(relative, "\n".join(filtered) + "\n")
                results = mod.inspect(self.root)
                self.assertEqual(
                    results[0],
                    f"FAIL {relative}: missing or empty {field}",
                )
                self._populate_valid_tree()

    def test_empty_backtick_and_eof_empty_field_values_fail(self) -> None:
        relative, assessor = mod.FILES[0]
        for field in mod.FIELDS:
            with self.subTest(kind="empty_backticks", field=field):
                lines = [
                    f"- {field}: ``"
                    if line.startswith(f"- {field}:")
                    else line
                    for line in _valid_doc(relative, assessor).splitlines()
                ]
                self._write_doc(relative, "\n".join(lines) + "\n")
                results = mod.inspect(self.root)
                self.assertEqual(
                    results[0],
                    f"FAIL {relative}: missing or empty {field}",
                )
                self._populate_valid_tree()

        for trailing in ("", "   "):
            for field in mod.FIELDS:
                with self.subTest(kind="eof_empty", field=field, trailing=repr(trailing)):
                    other_lines = [
                        line
                        for line in _valid_doc(relative, assessor).splitlines()
                        if not line.startswith(f"- {field}:")
                    ]
                    other_lines.append(f"- {field}:{trailing}")
                    self._write_doc(relative, "\n".join(other_lines) + "\n")
                    results = mod.inspect(self.root)
                    self.assertEqual(
                        results[0],
                        f"FAIL {relative}: missing or empty {field}",
                    )
                    self._populate_valid_tree()

    def test_duplicate_field_fails_even_when_identical(self) -> None:
        relative, assessor = mod.FILES[0]
        base = _valid_doc(relative, assessor)
        extras = {
            "assessor": f"- assessor: {assessor}\n",
            "assessed_version": f"- assessed_version: `{mod.ASSESSED_VERSION}`\n",
            "evidence_baseline": (
                f"- evidence_baseline: `main@{mod.ASSESSED_VERSION}:{relative}`\n"
            ),
        }
        for field, extra_line in extras.items():
            with self.subTest(field=field):
                self._write_doc(relative, base + extra_line)
                results = mod.inspect(self.root)
                self.assertEqual(
                    results[0],
                    f"FAIL {relative}: expected exactly one {field} field",
                )
                self._populate_valid_tree()

    def test_duplicate_field_with_empty_first_backtick_reports_missing_or_empty(self) -> None:
        relative, assessor = mod.FILES[0]
        content = (
            "- assessor: ``\n"
            f"- assessor: {assessor}\n"
            f"- assessed_version: `{mod.ASSESSED_VERSION}`\n"
            f"- evidence_baseline: `main@{mod.ASSESSED_VERSION}:{relative}`\n"
        )
        self._write_doc(relative, content)
        results = mod.inspect(self.root)
        self.assertEqual(results[0], f"FAIL {relative}: missing or empty assessor")

    def test_assessed_version_format_vs_mismatch_errors(self) -> None:
        relative, assessor = mod.FILES[0]
        malformed_values = [
            mod.ASSESSED_VERSION.upper(),
            mod.ASSESSED_VERSION[:-1],
            mod.ASSESSED_VERSION + "0",
            "g" * 40,
            f"`{mod.ASSESSED_VERSION}`",  # becomes double-backticked when wrapped
        ]
        for bad_version in malformed_values:
            with self.subTest(malformed=bad_version):
                self._write_doc(
                    relative,
                    _valid_doc(relative, assessor, assessed_version=bad_version),
                )
                results = mod.inspect(self.root)
                self.assertEqual(
                    results[0],
                    f"FAIL {relative}: assessed_version must be 40 lowercase hexadecimal characters",
                )

        wrong_valid_sha = "0" * 40 if mod.ASSESSED_VERSION != "0" * 40 else "1" * 40
        self._write_doc(
            relative,
            _valid_doc(relative, assessor, assessed_version=wrong_valid_sha),
        )
        results = mod.inspect(self.root)
        self.assertEqual(
            results[0],
            f"FAIL {relative}: assessed_version value does not match the required value",
        )

    def test_swapped_en_zh_assessors_and_wrong_baselines_fail(self) -> None:
        rel_en, assessor_en = mod.FILES[0]
        rel_zh, assessor_zh = mod.FILES[1]

        self._write_doc(rel_en, _valid_doc(rel_en, assessor_zh))
        self._write_doc(rel_zh, _valid_doc(rel_zh, assessor_en))
        results = mod.inspect(self.root)
        self.assertEqual(
            results[0],
            f"FAIL {rel_en}: assessor value does not match the required value",
        )
        self.assertEqual(
            results[1],
            f"FAIL {rel_zh}: assessor value does not match the required value",
        )

        self._populate_valid_tree()
        bad_baselines = [
            f"release/2026-12-24@{mod.ASSESSED_VERSION}:{rel_en}",
            f"main@{'0' * 40}:{rel_en}",
            f"main@{mod.ASSESSED_VERSION}:{rel_zh}",
        ]
        for bad_baseline in bad_baselines:
            with self.subTest(bad_baseline=bad_baseline):
                self._write_doc(
                    rel_en,
                    _valid_doc(rel_en, assessor_en, evidence_baseline=bad_baseline),
                )
                results = mod.inspect(self.root)
                self.assertEqual(
                    results[0],
                    f"FAIL {rel_en}: evidence_baseline value does not match the required value",
                )

    def test_multiple_field_failures_in_one_file_all_reported_in_fields_order(self) -> None:
        relative, _ = mod.FILES[0]
        self._write_doc(relative, "# Only a heading, no signature fields\n")

        results = mod.inspect(self.root)
        self.assertEqual(
            results[:3],
            [
                f"FAIL {relative}: missing or empty assessor",
                f"FAIL {relative}: missing or empty assessed_version",
                f"FAIL {relative}: missing or empty evidence_baseline",
            ],
        )
        self.assertEqual(len(results), 6)
        self.assertFalse(any(line.startswith(f"PASS {relative}:") for line in results))
        self.assertTrue(all(line.startswith("PASS ") for line in results[3:]))


class TestMainAndCliContracts(_FixtureTestCase):
    def test_main_in_process_pass_and_fail_summary_counts(self) -> None:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = mod.main(["--root", str(self.root)])
        self.assertEqual(rc, 0)
        lines = buf.getvalue().splitlines()
        self.assertEqual(len(lines), 5)
        self.assertTrue(all(line.startswith("PASS ") for line in lines[:4]))
        self.assertEqual(lines[-1], "SUMMARY files=4 failures=0")

        # Introduce 3 field failures in file 0 and 1 missing-file failure in file 3 -> 4 total FAIL lines.
        self._write_doc(mod.FILES[0][0], "# No fields\n")
        (self.root / mod.FILES[3][0]).unlink()

        fail_buf = io.StringIO()
        with contextlib.redirect_stdout(fail_buf):
            fail_rc = mod.main(["--root", str(self.root)])
        self.assertEqual(fail_rc, 1)
        fail_lines = fail_buf.getvalue().splitlines()
        self.assertEqual(fail_lines[-1], "SUMMARY files=4 failures=4")
        self.assertEqual(sum(line.startswith("FAIL ") for line in fail_lines), 4)
        self.assertEqual(sum(line.startswith("PASS ") for line in fail_lines), 2)

    def test_cli_subprocess_pass_fail_and_invalid_flag(self) -> None:
        proc_ok = subprocess.run(
            [sys.executable, "-S", str(SCRIPT_PATH), "--root", str(self.root)],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        self.assertEqual(proc_ok.returncode, 0, proc_ok.stderr)
        self.assertEqual(proc_ok.stderr, "")
        self.assertEqual(
            proc_ok.stdout.splitlines()[-1],
            "SUMMARY files=4 failures=0",
        )

        # Break two distinct documents: 1 missing file + 1 wrong assessor -> failures=2
        (self.root / mod.FILES[0][0]).unlink()
        self._write_doc(mod.FILES[2][0], _valid_doc(mod.FILES[2][0], "Wrong Assessor"))
        proc_fail = subprocess.run(
            [sys.executable, "-S", str(SCRIPT_PATH), "--root", str(self.root)],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        self.assertEqual(proc_fail.returncode, 1)
        self.assertEqual(proc_fail.stderr, "")
        self.assertEqual(
            proc_fail.stdout.splitlines()[-1],
            "SUMMARY files=4 failures=2",
        )

        proc_bad_arg = subprocess.run(
            [sys.executable, "-S", str(SCRIPT_PATH), "--unknown-flag"],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        self.assertEqual(proc_bad_arg.returncode, 2)
        self.assertIn("unrecognized arguments", proc_bad_arg.stderr)

    def test_cli_default_root_passes_real_repository_checkout(self) -> None:
        proc = subprocess.run(
            [sys.executable, "-S", str(SCRIPT_PATH)],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertEqual(proc.stderr, "")
        lines = proc.stdout.splitlines()
        self.assertEqual(len(lines), 5)
        self.assertEqual(
            lines[:4],
            [
                f"PASS {relative}: assessor, assessed_version, evidence_baseline"
                for relative, _ in mod.FILES
            ],
        )
        self.assertEqual(lines[-1], "SUMMARY files=4 failures=0")


if __name__ == "__main__":
    unittest.main()
