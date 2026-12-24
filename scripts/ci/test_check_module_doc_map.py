#!/usr/bin/env python3
"""Unit and CLI tests for scripts/ci/check_module_doc_map.py."""

import contextlib
import io
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

try:
    from scripts.ci import check_module_doc_map as mod
except ImportError:
    _SCRIPT_DIR = str(Path(__file__).resolve().parent)
    if _SCRIPT_DIR not in sys.path:
        sys.path.insert(0, _SCRIPT_DIR)
    import check_module_doc_map as mod  # type: ignore[no-redef]


SCRIPT_PATH = Path(__file__).resolve().parent / "check_module_doc_map.py"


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


class TestTableParsing:
    def test_split_table_cells_and_separator_row(self):
        assert mod.split_table_cells("| a | `b` | c |") == ["a", "`b`", "c"]
        assert mod.split_table_cells("  | x | y |  ") == ["x", "y"]
        assert mod.split_table_cells("not a table row") is None
        assert mod.split_table_cells("| missing trailing pipe") is None

        assert mod.is_separator_row(["---", ":---", "---:", ":---:"]) is True
        assert mod.is_separator_row([]) is False
        assert mod.is_separator_row(["---", "text"]) is False

    def test_parse_markdown_cell(self):
        assert mod.parse_markdown_cell("`01-system-architecture`") == "01-system-architecture"
        assert mod.parse_markdown_cell("  `memory-core`  ") == "memory-core"
        assert mod.parse_markdown_cell("memory-core") is None
        assert mod.parse_markdown_cell("``") is None
        assert mod.parse_markdown_cell("`a` `b`") is None

    def test_find_header_columns_preferred_and_fallback(self):
        standard = ["#", "文档根路径", "承载 crate", "crate 职责", "状态"]
        assert mod.find_header_columns(standard) == (1, 2)

        fallback = ["#", "文档根路径", "crate 职责", "承载目标crate", "状态"]
        assert mod.find_header_columns(fallback) == (1, 3)

        assert mod.find_header_columns(["#", "文档根路径", "状态"]) is None
        assert mod.find_header_columns(["#", "承载 crate", "状态"]) is None
        assert mod.find_header_columns(["文档根路径 承载 crate"]) is None

    def test_parse_mapping_table_valid_and_stops_at_trailing_prose(self):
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
        assert rows == [
            {"line": 5, "doc_root": "doc-a", "crate": "crate-a"},
            {"line": 6, "doc_root": "doc-b", "crate": "crate-b"},
        ]

    @pytest.mark.parametrize(
        "markdown,expected_fragment",
        [
            ("# No table here\n", "No Markdown table header"),
            (
                "| # | 文档根路径 | 承载 crate |\n|---|---|---|\n",
                "no data rows",
            ),
            (
                "| # | 文档根路径 | 承载 crate |\n|---|---|---|\n| 1 | `doc-a` |\n",
                "does not contain required columns",
            ),
            (
                "| # | 文档根路径 | 承载 crate |\n|---|---|---|\n| 1 | doc-a | `crate-a` |\n",
                "backtick-delimited values",
            ),
        ],
    )
    def test_parse_mapping_table_invalid_inputs_raise(self, markdown, expected_fragment):
        with pytest.raises(mod.InputError, match=expected_fragment):
            mod.parse_mapping_table(markdown)


class TestWorkspaceValidation:
    def test_valid_full_workspace_mapping_passes(self, tmp_path):
        mapping_file, _ = mod.create_self_test_fixture(tmp_path, crate_count=14)
        exit_code, results, rows, crates, doc_roots, problems = mod.validate_mapping(
            tmp_path, mapping_file
        )
        assert exit_code == 0
        assert (rows, crates, doc_roots, problems) == (14, 14, 14, 0)
        assert _failed_ids(results) == set()
        assert mod.self_test_passed(tmp_path, mapping_file) is True

    def test_single_crate_boundary_passes(self, tmp_path):
        mapping_file, _ = mod.create_self_test_fixture(tmp_path, crate_count=1)
        exit_code, results, rows, crates, doc_roots, problems = mod.validate_mapping(
            tmp_path, mapping_file
        )
        assert exit_code == 0
        assert (rows, crates, doc_roots, problems) == (1, 1, 1, 0)
        assert all(item["status"] == "PASS" for item in results)

    def test_discover_crates_filters_non_crates_and_validates_dir(self, tmp_path):
        with pytest.raises(mod.InputError, match="does not exist"):
            mod.discover_crates(tmp_path)

        crates_path = tmp_path / "crates"
        crates_path.write_text("not a dir\n", encoding="utf-8")
        with pytest.raises(mod.InputError, match="not a directory"):
            mod.discover_crates(tmp_path)
        crates_path.unlink()

        crates_path.mkdir()
        (crates_path / "README.md").write_text("note\n", encoding="utf-8")
        (crates_path / "empty-dir").mkdir()
        for name in ("crate-b", "crate-a"):
            crate_dir = crates_path / name
            crate_dir.mkdir()
            (crate_dir / "Cargo.toml").write_text("[package]\n", encoding="utf-8")

        assert mod.discover_crates(tmp_path) == ["crate-a", "crate-b"]

    def test_missing_doc_root_and_regular_file_doc_root_fail(self, tmp_path):
        mapping_file, _ = mod.create_self_test_fixture(tmp_path, crate_count=3)
        shutil.rmtree(tmp_path / "fixture-doc-01")
        shutil.rmtree(tmp_path / "fixture-doc-02")
        (tmp_path / "fixture-doc-02").write_text("file not dir\n", encoding="utf-8")

        exit_code, results, _, _, _, problems = mod.validate_mapping(
            tmp_path, mapping_file
        )
        assert exit_code == 1
        assert problems == 2
        details = _failed_details(results, mod.CHECK_DOC_ROOTS)
        assert any("fixture-doc-01" in d for d in details)
        assert any("fixture-doc-02" in d for d in details)

    def test_missing_manifest_and_unmapped_workspace_crate_fail(self, tmp_path):
        mapping_file, _ = mod.create_self_test_fixture(tmp_path, crate_count=3)
        (tmp_path / "crates" / "fixture-crate-01" / "Cargo.toml").unlink()

        extra_crate = tmp_path / "crates" / "extra-unmapped-crate"
        extra_crate.mkdir()
        (extra_crate / "Cargo.toml").write_text("[package]\n", encoding="utf-8")

        exit_code, results, _, crates, _, problems = mod.validate_mapping(
            tmp_path, mapping_file
        )
        assert exit_code == 1
        assert crates == 3
        assert problems >= 3
        assert mod.CHECK_CRATE_MANIFESTS in _failed_ids(results)
        assert mod.CHECK_BIJECTION in _failed_ids(results)
        manifest_failures = _failed_details(results, mod.CHECK_CRATE_MANIFESTS)
        assert any("fixture-crate-01" in d for d in manifest_failures)
        assert any("extra-unmapped-crate" in d for d in manifest_failures)

    def test_duplicate_crate_and_duplicate_doc_root_fail_bijection(self, tmp_path):
        mapping_file, rows = mod.create_self_test_fixture(tmp_path, crate_count=3)
        text = mapping_file.read_text(encoding="utf-8")
        text = text.replace(
            rows[1],
            rows[1]
            .replace("`fixture-crate-02`", "`fixture-crate-01`")
            .replace("`fixture-doc-02`", "`fixture-doc-01`"),
            1,
        )
        mapping_file.write_text(text, encoding="utf-8")

        exit_code, results, _, _, _, _ = mod.validate_mapping(tmp_path, mapping_file)
        assert exit_code == 1
        bijection_failures = _failed_details(results, mod.CHECK_BIJECTION)
        assert any("duplicate crate fixture-crate-01" in d for d in bijection_failures)
        assert any(
            "duplicate documentation root fixture-doc-01" in d
            for d in bijection_failures
        )
        assert any("unmapped workspace crate: fixture-crate-02" in d for d in bijection_failures)

    def test_row_count_mismatch_on_deleted_row_fails(self, tmp_path):
        mapping_file, rows = mod.create_self_test_fixture(tmp_path, crate_count=3)
        mapping_file.write_text(
            mapping_file.read_text(encoding="utf-8").replace(rows[0] + "\n", "", 1),
            encoding="utf-8",
        )
        exit_code, results, row_count, crate_count, _, _ = mod.validate_mapping(
            tmp_path, mapping_file
        )
        assert exit_code == 1
        assert (row_count, crate_count) == (2, 3)
        assert {mod.CHECK_ROW_COUNT, mod.CHECK_BIJECTION, mod.CHECK_CRATE_MANIFESTS} <= _failed_ids(
            results
        )


class TestPureArchitectureAndFailClosed:
    def test_pure_architecture_dual_absent_passes(self, tmp_path):
        mapping_file, _ = mod.create_self_test_fixture(tmp_path, crate_count=4)
        (tmp_path / "Cargo.toml").unlink()
        shutil.rmtree(tmp_path / "crates")

        exit_code, results, rows, crates, doc_roots, problems = mod.validate_mapping(
            tmp_path, mapping_file
        )
        assert exit_code == 0
        assert (rows, crates, doc_roots, problems) == (4, 0, 4, 0)
        assert _failed_ids(results) == set()

    def test_pure_architecture_still_fails_missing_doc_and_duplicates(self, tmp_path):
        mapping_file, rows = mod.create_self_test_fixture(tmp_path, crate_count=3)
        (tmp_path / "Cargo.toml").unlink()
        shutil.rmtree(tmp_path / "crates")
        shutil.rmtree(tmp_path / "fixture-doc-03")
        mapping_file.write_text(
            mapping_file.read_text(encoding="utf-8").replace(
                rows[1],
                rows[1].replace("`fixture-crate-02`", "`fixture-crate-01`"),
                1,
            ),
            encoding="utf-8",
        )

        exit_code, results, _, crates, _, problems = mod.validate_mapping(
            tmp_path, mapping_file
        )
        assert exit_code == 1
        assert crates == 0
        assert problems == 2
        assert _failed_ids(results) == {mod.CHECK_DOC_ROOTS, mod.CHECK_BIJECTION}

    def test_inconsistent_workspace_states_fail_closed(self, tmp_path):
        # Cargo.toml present, crates/ missing
        root_a = tmp_path / "only-cargo"
        map_a, _ = mod.create_self_test_fixture(root_a, crate_count=2)
        shutil.rmtree(root_a / "crates")
        with pytest.raises(mod.InputError, match="Inconsistent Rust workspace state"):
            mod.validate_mapping(root_a, map_a)

        # crates/ present, Cargo.toml missing
        root_b = tmp_path / "only-crates"
        map_b, _ = mod.create_self_test_fixture(root_b, crate_count=2)
        (root_b / "Cargo.toml").unlink()
        with pytest.raises(mod.InputError, match="Inconsistent Rust workspace state"):
            mod.validate_mapping(root_b, map_b)

        # Cargo.toml is a directory
        root_c = tmp_path / "cargo-dir"
        map_c, _ = mod.create_self_test_fixture(root_c, crate_count=2)
        (root_c / "Cargo.toml").unlink()
        (root_c / "Cargo.toml").mkdir()
        with pytest.raises(mod.InputError, match="not a regular file"):
            mod.validate_mapping(root_c, map_c)

        # crates is a regular file
        root_d = tmp_path / "crates-file"
        map_d, _ = mod.create_self_test_fixture(root_d, crate_count=2)
        shutil.rmtree(root_d / "crates")
        (root_d / "crates").write_text("file\n", encoding="utf-8")
        with pytest.raises(mod.InputError, match="not a directory"):
            mod.validate_mapping(root_d, map_d)

    def test_missing_or_invalid_utf8_mapping_file_raises(self, tmp_path):
        missing_path = tmp_path / mod.MAPPING_RELATIVE_PATH
        with pytest.raises(mod.InputError, match="does not exist"):
            mod.validate_mapping(tmp_path, missing_path)
        assert mod.self_test_passed(tmp_path, missing_path) is False

        missing_path.parent.mkdir(parents=True, exist_ok=True)
        missing_path.write_bytes(b"\xff\xfe\x00invalid-utf8")
        with pytest.raises(mod.InputError, match="cannot read"):
            mod.validate_mapping(tmp_path, missing_path)


class TestEmittersAndCli:
    def test_emit_text_and_emit_json_pass_and_fail(self, tmp_path):
        mapping_file, _ = mod.create_self_test_fixture(tmp_path, crate_count=2)
        _, results, rows, crates, doc_roots, problems = mod.validate_mapping(
            tmp_path, mapping_file
        )

        text_buf = io.StringIO()
        with contextlib.redirect_stdout(text_buf):
            mod.emit_text(results, rows, crates, doc_roots, problems)
        assert "RESULT: PASS (2 rows, 2 crates, 2 doc roots)" in text_buf.getvalue()

        json_buf = io.StringIO()
        with contextlib.redirect_stdout(json_buf):
            mod.emit_json(results, rows, crates, doc_roots, problems)
        payload = json.loads(json_buf.getvalue())
        assert payload["status"] == "PASS"
        assert payload["problems"] == 0
        assert payload["rows"] == 2
        assert len(payload["checks"]) == 4

        shutil.rmtree(tmp_path / "fixture-doc-01")
        _, f_results, f_rows, f_crates, f_docs, f_problems = mod.validate_mapping(
            tmp_path, mapping_file
        )
        fail_text = io.StringIO()
        with contextlib.redirect_stdout(fail_text):
            mod.emit_text(f_results, f_rows, f_crates, f_docs, f_problems)
        assert "RESULT: FAIL (1 problems)" in fail_text.getvalue()

        fail_json = io.StringIO()
        with contextlib.redirect_stdout(fail_json):
            mod.emit_json(f_results, f_rows, f_crates, f_docs, f_problems)
        fail_payload = json.loads(fail_json.getvalue())
        assert fail_payload["status"] == "FAIL"
        assert fail_payload["problems"] == 1

    def test_cli_self_test_and_repo_checks(self):
        self_test_proc = subprocess.run(
            [sys.executable, str(SCRIPT_PATH), "--self-test"],
            capture_output=True,
            text=True,
            check=False,
        )
        assert self_test_proc.returncode == 0
        assert "SELF-TEST PASS:" in self_test_proc.stdout

        json_proc = subprocess.run(
            [sys.executable, str(SCRIPT_PATH), "--json"],
            capture_output=True,
            text=True,
            check=False,
        )
        assert json_proc.returncode == 0
        payload = json.loads(json_proc.stdout)
        assert payload["status"] == "PASS"
        assert payload["problems"] == 0
        assert payload["rows"] > 0

        text_proc = subprocess.run(
            [sys.executable, str(SCRIPT_PATH)],
            capture_output=True,
            text=True,
            check=False,
        )
        assert text_proc.returncode == 0
        assert "RESULT: PASS" in text_proc.stdout
