#!/usr/bin/env python3
"""Unit and CLI contract tests for scripts/ci/check_module_doc_map.py."""

from __future__ import annotations

import contextlib
import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
SCRIPT_DIR = REPO_ROOT / "scripts" / "ci"
SCRIPT_PATH = SCRIPT_DIR / "check_module_doc_map.py"

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
try:
    from scripts.ci import check_module_doc_map as mod
except ImportError:
    if str(SCRIPT_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPT_DIR))
    import check_module_doc_map as mod  # type: ignore[no-redef]


def _failed_ids(results):
    return {
        item["check_id"]
        for item in results
        if item["status"] == "FAIL"
    }


def _failed_details(results, check_id):
    return [
        item["detail"]
        for item in results
        if item["check_id"] == check_id and item["status"] == "FAIL"
    ]


class _TempDirTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmpdir.cleanup)
        self.tmp_path = Path(self._tmpdir.name)


class TestTableParsing(unittest.TestCase):
    def test_split_table_cells_and_separator_row(self) -> None:
        self.assertEqual(mod.split_table_cells("| a | `b` | c |"), ["a", "`b`", "c"])
        self.assertEqual(mod.split_table_cells("  | x | y |  "), ["x", "y"])
        self.assertIsNone(mod.split_table_cells("not a table row"))
        self.assertIsNone(mod.split_table_cells("| missing trailing pipe"))

        self.assertTrue(mod.is_separator_row(["---", ":---", "---:", ":---:"]))
        self.assertFalse(mod.is_separator_row([]))
        self.assertFalse(mod.is_separator_row(["---", "text"]))

    def test_parse_markdown_cell(self) -> None:
        self.assertEqual(
            mod.parse_markdown_cell("`01-system-architecture`"),
            "01-system-architecture",
        )
        self.assertEqual(mod.parse_markdown_cell("  `memory-core`  "), "memory-core")
        self.assertIsNone(mod.parse_markdown_cell("memory-core"))
        self.assertIsNone(mod.parse_markdown_cell("``"))
        self.assertIsNone(mod.parse_markdown_cell("`a` `b`"))

    def test_find_header_columns_preferred_and_fallback(self) -> None:
        standard = ["#", "文档根路径", "承载 crate", "crate 职责", "状态"]
        self.assertEqual(mod.find_header_columns(standard), (1, 2))

        fallback = ["#", "文档根路径", "crate 职责", "承载目标crate", "状态"]
        self.assertEqual(mod.find_header_columns(fallback), (1, 3))

        self.assertIsNone(mod.find_header_columns(["#", "文档根路径", "状态"]))
        self.assertIsNone(mod.find_header_columns(["#", "承载 crate", "状态"]))
        self.assertIsNone(mod.find_header_columns(["文档根路径 承载 crate"]))

    def test_parse_mapping_table_valid_and_stops_at_trailing_prose(self) -> None:
        markdown = "\n".join(
            [
                "# Header",
                "",
                "| # | 文档根路径 | 承载 crate | 状态 |",
                "|---:|---|---|---|",
                "| 1 | `doc-a` | `crate-a` | DECIDED |",
                "| 2 | `doc-b` | `crate-b` | DECIDED |",
                "",
                "Trailing prose terminates the table.",
                "| 3 | `doc-c` | `crate-c` | IGNORED |",
            ]
        )
        rows = mod.parse_mapping_table(markdown)
        self.assertEqual(
            rows,
            [
                {"line": 5, "doc_root": "doc-a", "crate": "crate-a"},
                {"line": 6, "doc_root": "doc-b", "crate": "crate-b"},
            ],
        )

    def test_parse_mapping_table_invalid_inputs_raise(self) -> None:
        cases = [
            ("# No table here\n", "No Markdown table header"),
            ("| # | 文档根路径 | 承载 crate |\n|---|---|---|\n", "no data rows"),
            (
                "| # | 文档根路径 | 承载 crate |\n|---|---|---|\n| 1 | `doc-a` |\n",
                "does not contain required columns",
            ),
            (
                "| # | 文档根路径 | 承载 crate |\n|---|---|---|\n| 1 | doc-a | `crate-a` |\n",
                "backtick-delimited values",
            ),
        ]
        for markdown, expected_fragment in cases:
            with self.subTest(expected_fragment=expected_fragment):
                with self.assertRaisesRegex(mod.InputError, expected_fragment):
                    mod.parse_mapping_table(markdown)


class TestWorkspaceValidation(_TempDirTestCase):
    def test_valid_full_workspace_mapping_passes(self) -> None:
        mapping_file, _ = mod.create_self_test_fixture(self.tmp_path, crate_count=14)
        exit_code, results, rows, crates, doc_roots, problems = mod.validate_mapping(
            self.tmp_path, mapping_file
        )
        self.assertEqual(exit_code, 0)
        self.assertEqual((rows, crates, doc_roots, problems), (14, 14, 14, 0))
        self.assertEqual(_failed_ids(results), set())
        self.assertTrue(mod.self_test_passed(self.tmp_path, mapping_file))

    def test_single_crate_boundary_passes(self) -> None:
        mapping_file, _ = mod.create_self_test_fixture(self.tmp_path, crate_count=1)
        exit_code, results, rows, crates, doc_roots, problems = mod.validate_mapping(
            self.tmp_path, mapping_file
        )
        self.assertEqual(exit_code, 0)
        self.assertEqual((rows, crates, doc_roots, problems), (1, 1, 1, 0))
        self.assertTrue(all(item["status"] == "PASS" for item in results))

    def test_discover_crates_filters_non_crates_and_validates_dir(self) -> None:
        with self.assertRaisesRegex(mod.InputError, "does not exist"):
            mod.discover_crates(self.tmp_path)

        crates_path = self.tmp_path / "crates"
        crates_path.write_text("not a dir\n", encoding="utf-8")
        with self.assertRaisesRegex(mod.InputError, "not a directory"):
            mod.discover_crates(self.tmp_path)
        crates_path.unlink()

        crates_path.mkdir()
        (crates_path / "README.md").write_text("note\n", encoding="utf-8")
        (crates_path / "empty-dir").mkdir()
        for name in ("crate-b", "crate-a"):
            crate_dir = crates_path / name
            crate_dir.mkdir()
            (crate_dir / "Cargo.toml").write_text("[package]\n", encoding="utf-8")

        self.assertEqual(mod.discover_crates(self.tmp_path), ["crate-a", "crate-b"])

    def test_missing_doc_root_and_regular_file_doc_root_fail(self) -> None:
        mapping_file, _ = mod.create_self_test_fixture(self.tmp_path, crate_count=3)
        shutil.rmtree(self.tmp_path / "fixture-doc-01")
        shutil.rmtree(self.tmp_path / "fixture-doc-02")
        (self.tmp_path / "fixture-doc-02").write_text("file not dir\n", encoding="utf-8")

        exit_code, results, _, _, _, problems = mod.validate_mapping(
            self.tmp_path, mapping_file
        )
        self.assertEqual(exit_code, 1)
        self.assertEqual(problems, 2)
        details = _failed_details(results, mod.CHECK_DOC_ROOTS)
        self.assertTrue(any("fixture-doc-01" in d for d in details))
        self.assertTrue(any("fixture-doc-02" in d for d in details))

    def test_missing_manifest_and_unmapped_workspace_crate_fail(self) -> None:
        mapping_file, _ = mod.create_self_test_fixture(self.tmp_path, crate_count=3)
        (self.tmp_path / "crates" / "fixture-crate-01" / "Cargo.toml").unlink()

        extra_crate = self.tmp_path / "crates" / "extra-unmapped-crate"
        extra_crate.mkdir()
        (extra_crate / "Cargo.toml").write_text("[package]\n", encoding="utf-8")

        exit_code, results, _, crates, _, problems = mod.validate_mapping(
            self.tmp_path, mapping_file
        )
        self.assertEqual(exit_code, 1)
        self.assertEqual(crates, 3)
        self.assertGreaterEqual(problems, 3)
        failed = _failed_ids(results)
        self.assertIn(mod.CHECK_CRATE_MANIFESTS, failed)
        self.assertIn(mod.CHECK_BIJECTION, failed)
        manifest_failures = _failed_details(results, mod.CHECK_CRATE_MANIFESTS)
        self.assertTrue(any("fixture-crate-01" in d for d in manifest_failures))
        self.assertTrue(any("extra-unmapped-crate" in d for d in manifest_failures))

    def test_duplicate_crate_and_duplicate_doc_root_fail_bijection(self) -> None:
        mapping_file, rows = mod.create_self_test_fixture(self.tmp_path, crate_count=3)
        text = mapping_file.read_text(encoding="utf-8")
        text = text.replace(
            rows[1],
            rows[1]
            .replace("`fixture-crate-02`", "`fixture-crate-01`")
            .replace("`fixture-doc-02`", "`fixture-doc-01`"),
            1,
        )
        mapping_file.write_text(text, encoding="utf-8")

        exit_code, results, _, _, _, _ = mod.validate_mapping(self.tmp_path, mapping_file)
        self.assertEqual(exit_code, 1)
        bijection_failures = _failed_details(results, mod.CHECK_BIJECTION)
        self.assertTrue(
            any("duplicate crate fixture-crate-01" in d for d in bijection_failures)
        )
        self.assertTrue(
            any(
                "duplicate documentation root fixture-doc-01" in d
                for d in bijection_failures
            )
        )
        self.assertTrue(
            any(
                "unmapped workspace crate: fixture-crate-02" in d
                for d in bijection_failures
            )
        )

    def test_row_count_mismatch_on_deleted_row_fails(self) -> None:
        mapping_file, rows = mod.create_self_test_fixture(self.tmp_path, crate_count=3)
        mapping_file.write_text(
            mapping_file.read_text(encoding="utf-8").replace(rows[0] + "\n", "", 1),
            encoding="utf-8",
        )
        exit_code, results, row_count, crate_count, _, _ = mod.validate_mapping(
            self.tmp_path, mapping_file
        )
        self.assertEqual(exit_code, 1)
        self.assertEqual((row_count, crate_count), (2, 3))
        self.assertTrue(
            {mod.CHECK_ROW_COUNT, mod.CHECK_BIJECTION, mod.CHECK_CRATE_MANIFESTS}
            <= _failed_ids(results)
        )


class TestPureArchitectureAndFailClosed(_TempDirTestCase):
    def test_pure_architecture_dual_absent_passes(self) -> None:
        mapping_file, _ = mod.create_self_test_fixture(self.tmp_path, crate_count=4)
        (self.tmp_path / "Cargo.toml").unlink()
        shutil.rmtree(self.tmp_path / "crates")

        exit_code, results, rows, crates, doc_roots, problems = mod.validate_mapping(
            self.tmp_path, mapping_file
        )
        self.assertEqual(exit_code, 0)
        self.assertEqual((rows, crates, doc_roots, problems), (4, 0, 4, 0))
        self.assertEqual(_failed_ids(results), set())

    def test_pure_architecture_still_fails_missing_doc_and_duplicates(self) -> None:
        mapping_file, rows = mod.create_self_test_fixture(self.tmp_path, crate_count=3)
        (self.tmp_path / "Cargo.toml").unlink()
        shutil.rmtree(self.tmp_path / "crates")
        shutil.rmtree(self.tmp_path / "fixture-doc-03")
        mapping_file.write_text(
            mapping_file.read_text(encoding="utf-8").replace(
                rows[1],
                rows[1].replace("`fixture-crate-02`", "`fixture-crate-01`"),
                1,
            ),
            encoding="utf-8",
        )

        exit_code, results, _, crates, _, problems = mod.validate_mapping(
            self.tmp_path, mapping_file
        )
        self.assertEqual(exit_code, 1)
        self.assertEqual(crates, 0)
        self.assertEqual(problems, 2)
        self.assertEqual(_failed_ids(results), {mod.CHECK_DOC_ROOTS, mod.CHECK_BIJECTION})

    def test_inconsistent_workspace_states_fail_closed(self) -> None:
        root_a = self.tmp_path / "only-cargo"
        map_a, _ = mod.create_self_test_fixture(root_a, crate_count=2)
        shutil.rmtree(root_a / "crates")
        with self.assertRaisesRegex(mod.InputError, "Inconsistent Rust workspace state"):
            mod.validate_mapping(root_a, map_a)

        root_b = self.tmp_path / "only-crates"
        map_b, _ = mod.create_self_test_fixture(root_b, crate_count=2)
        (root_b / "Cargo.toml").unlink()
        with self.assertRaisesRegex(mod.InputError, "Inconsistent Rust workspace state"):
            mod.validate_mapping(root_b, map_b)

        root_c = self.tmp_path / "cargo-dir"
        map_c, _ = mod.create_self_test_fixture(root_c, crate_count=2)
        (root_c / "Cargo.toml").unlink()
        (root_c / "Cargo.toml").mkdir()
        with self.assertRaisesRegex(mod.InputError, "not a regular file"):
            mod.validate_mapping(root_c, map_c)

        root_d = self.tmp_path / "crates-file"
        map_d, _ = mod.create_self_test_fixture(root_d, crate_count=2)
        shutil.rmtree(root_d / "crates")
        (root_d / "crates").write_text("file\n", encoding="utf-8")
        with self.assertRaisesRegex(mod.InputError, "not a directory"):
            mod.validate_mapping(root_d, map_d)

    def test_missing_or_invalid_utf8_mapping_file_raises(self) -> None:
        missing_path = self.tmp_path / mod.MAPPING_RELATIVE_PATH
        with self.assertRaisesRegex(mod.InputError, "does not exist"):
            mod.validate_mapping(self.tmp_path, missing_path)
        self.assertFalse(mod.self_test_passed(self.tmp_path, missing_path))

        missing_path.parent.mkdir(parents=True, exist_ok=True)
        missing_path.write_bytes(b"\xff\xfe\x00invalid-utf8")
        with self.assertRaisesRegex(mod.InputError, "cannot read"):
            mod.validate_mapping(self.tmp_path, missing_path)


class TestEmittersAndCli(_TempDirTestCase):
    def test_emit_text_and_emit_json_pass_and_fail(self) -> None:
        mapping_file, _ = mod.create_self_test_fixture(self.tmp_path, crate_count=2)
        _, results, rows, crates, doc_roots, problems = mod.validate_mapping(
            self.tmp_path, mapping_file
        )

        text_buf = io.StringIO()
        with contextlib.redirect_stdout(text_buf):
            mod.emit_text(results, rows, crates, doc_roots, problems)
        self.assertIn(
            "RESULT: PASS (2 rows, 2 crates, 2 doc roots)", text_buf.getvalue()
        )

        json_buf = io.StringIO()
        with contextlib.redirect_stdout(json_buf):
            mod.emit_json(results, rows, crates, doc_roots, problems)
        payload = json.loads(json_buf.getvalue())
        self.assertEqual(payload["status"], "PASS")
        self.assertEqual(payload["problems"], 0)
        self.assertEqual(payload["rows"], 2)
        self.assertEqual(len(payload["checks"]), 4)

        shutil.rmtree(self.tmp_path / "fixture-doc-01")
        _, f_results, f_rows, f_crates, f_docs, f_problems = mod.validate_mapping(
            self.tmp_path, mapping_file
        )
        fail_text = io.StringIO()
        with contextlib.redirect_stdout(fail_text):
            mod.emit_text(f_results, f_rows, f_crates, f_docs, f_problems)
        self.assertIn("RESULT: FAIL (1 problems)", fail_text.getvalue())

        fail_json = io.StringIO()
        with contextlib.redirect_stdout(fail_json):
            mod.emit_json(f_results, f_rows, f_crates, f_docs, f_problems)
        fail_payload = json.loads(fail_json.getvalue())
        self.assertEqual(fail_payload["status"], "FAIL")
        self.assertEqual(fail_payload["problems"], 1)

    def test_cli_self_test_and_repo_checks(self) -> None:
        self_test_proc = subprocess.run(
            [sys.executable, str(SCRIPT_PATH), "--self-test"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(self_test_proc.returncode, 0)
        self.assertIn("SELF-TEST PASS:", self_test_proc.stdout)

        json_proc = subprocess.run(
            [sys.executable, str(SCRIPT_PATH), "--json"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(json_proc.returncode, 0)
        payload = json.loads(json_proc.stdout)
        self.assertEqual(payload["status"], "PASS")
        self.assertEqual(payload["problems"], 0)
        self.assertGreater(payload["rows"], 0)

        text_proc = subprocess.run(
            [sys.executable, str(SCRIPT_PATH)],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(text_proc.returncode, 0)
        self.assertIn("RESULT: PASS", text_proc.stdout)


if __name__ == "__main__":
    unittest.main()
