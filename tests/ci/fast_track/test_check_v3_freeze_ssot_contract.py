#!/usr/bin/env python3
"""Contract unit tests for scripts/check_v3_freeze_ssot.py."""
from __future__ import annotations

import contextlib
import io
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import check_v3_freeze_ssot as ssot  # noqa: E402

BEGIN_MARKER = "<!-- BEGIN V3-OD-SSOT-TABLE -->"
END_MARKER = "<!-- END V3-OD-SSOT-TABLE -->"

VALID_INDEX_YAML = """schema_version: "1"

v3_freeze_contract:
  normative_ssot: "13-engineering-decisions/architecture-freeze-v3-contract.en.md"
  informative_mirror: "13-engineering-decisions/architecture-freeze-v3-contract.md"
  workspace_crate_count: 14
  benchmark_package: "benchmarks/brain-bench"
  pure_arch_rule: "FC-3"
  owner_signoff_decisions:
    - id: "OD-01"
      status: "Approved"
      title_en: "Single Physical SQLite File"
      title_zh: "单一 SQLite 物理文件"
    - id: "OD-02"
      status: "Approved"
      title_en: "Two-Stage Forget Guarantees"
      title_zh: "Forget 双阶段保证"
    - id: "OD-03"
      status: "Approved"
      title_en: "Cache Policy Calibration"
      title_zh: "缓存策略离线校准"
    - id: "OD-04"
      status: "Approved"
      title_en: "Phase 1 Read-Only BMCP"
      title_zh: "Phase 1 只读 BMCP"

decision_register:
  zh_path: "13-engineering-decisions/decision-register.md"
  en_path: "13-engineering-decisions/decision-register.en.md"
  begin_marker: "<!-- BEGIN V3-OD-SSOT-TABLE -->"
  end_marker: "<!-- END V3-OD-SSOT-TABLE -->"

baseline_prompt:
  path: ".ai/BASELINE_PROMPT.md"
  required_ci_count: 3
  workspace_crate_count: 14
  v3_owner_contracts: "B/D/I v3"
"""

VALID_FREEZE_EN = """# V3 Architecture Freeze Contract

The workspace has 14 physical Cargo crates and uses `benchmarks/brain-bench`.

## OD-01 — Single Physical SQLite File
**Decision: Approved.**

## OD-02 — Two-Stage Forget Guarantees
**Decision: Approved**

## OD-03 — Cache Policy Calibration
**Decision: Approved.**

## OD-04 — Phase 1 Read-Only BMCP
**Decision: Approved.**
"""

VALID_FREEZE_ZH = """# V3 架构冻结契约

工作区包含 14 个物理 Cargo crates，基准包为 `benchmarks/brain-bench`。

## 2.1 OD-01：单一 SQLite 物理文件
Owner 状态：Approved

## 2.2 OD-02：Forget 双阶段保证
**决定：Approved**

## 2.3 OD-03：缓存策略离线校准
**裁决：Approved.**

## 2.4 OD-04：Phase 1 只读 BMCP
Owner 状态：Approved
"""

VALID_BASELINE_PROMPT = """# BASELINE_PROMPT
- Required CI (3) / 3 项必选 CI
- Contracts: B/D/I v3
- Scope: 14 Rust crates map 1:1 with zero architecture authority.
- 中文：`ready-for-release` 须 3 必选 CI。
"""


def _write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")


def _build_valid_fixture(root: Path, *, include_od_table: bool = True) -> None:
    _write_text(root / ssot.INDEX_REL, VALID_INDEX_YAML)
    _write_text(
        root / ssot.EXPECTED_PATHS["v3_freeze_contract.normative_ssot"],
        VALID_FREEZE_EN,
    )
    _write_text(
        root / ssot.EXPECTED_PATHS["v3_freeze_contract.informative_mirror"],
        VALID_FREEZE_ZH,
    )
    _write_text(
        root / ssot.EXPECTED_PATHS["baseline_prompt.path"],
        VALID_BASELINE_PROMPT,
    )
    index = ssot.load_index(root)
    zh_table = ssot.render_od_table(index, "zh") + "\n\n" if include_od_table else ""
    en_table = ssot.render_od_table(index, "en") + "\n\n" if include_od_table else ""
    _write_text(
        root / ssot.EXPECTED_PATHS["decision_register.zh_path"],
        "# 决策登记簿\n\n- C-DEC-007: 14-crate 规则遵循 FC-3。\n\n"
        + zh_table
        + "## 8. 附录\n",
    )
    _write_text(
        root / ssot.EXPECTED_PATHS["decision_register.en_path"],
        "# Decision Register\n\n- C-DEC-007: 14-crate rule follows FC-3.\n\n"
        + en_table
        + "## 8. Appendix\n",
    )


class ResolvePinnedRepoPathTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def test_accepts_exact_pinned_path(self) -> None:
        expected = ssot.EXPECTED_PATHS["baseline_prompt.path"]
        _write_text(self.root / expected, "ok\n")
        path, err = ssot._resolve_pinned_repo_path(
            self.root, expected, expected, "baseline_prompt.path"
        )
        self.assertIsNone(err)
        self.assertEqual(path, self.root / expected)

    def test_rejects_empty_and_non_string_paths(self) -> None:
        for bad in ("", None, 123, ["a"]):
            with self.subTest(bad=bad):
                path, err = ssot._resolve_pinned_repo_path(
                    self.root, bad, ".ai/BASELINE_PROMPT.md", "baseline_prompt.path"
                )
                self.assertIsNone(path)
                self.assertIn("must be a non-empty string", err or "")

    def test_rejects_absolute_windows_and_colon_paths(self) -> None:
        for bad in ("/etc/passwd", "a\\b.md", "C:/repo/file.md"):
            with self.subTest(bad=bad):
                path, err = ssot._resolve_pinned_repo_path(
                    self.root, bad, ".ai/BASELINE_PROMPT.md", "baseline_prompt.path"
                )
                self.assertIsNone(path)
                self.assertIn("absolute or non-POSIX", err or "")

    def test_rejects_non_canonical_and_traversal_paths(self) -> None:
        for bad in ("../escape.md", "./.ai/BASELINE_PROMPT.md", ".ai//BASELINE_PROMPT.md"):
            with self.subTest(bad=bad):
                path, err = ssot._resolve_pinned_repo_path(
                    self.root, bad, ".ai/BASELINE_PROMPT.md", "baseline_prompt.path"
                )
                self.assertIsNone(path)
                self.assertIn("non-canonical or traversal", err or "")

    def test_rejects_path_rebinding(self) -> None:
        path, err = ssot._resolve_pinned_repo_path(
            self.root,
            ".ai/OTHER.md",
            ".ai/BASELINE_PROMPT.md",
            "baseline_prompt.path",
        )
        self.assertIsNone(path)
        self.assertIn("path rebinding rejected", err or "")

    def test_rejects_intermediate_directory_symlink(self) -> None:
        real_dir = self.root / "real_ai"
        _write_text(real_dir / "BASELINE_PROMPT.md", "ok\n")
        os.symlink(real_dir, self.root / ".ai")
        path, err = ssot._resolve_pinned_repo_path(
            self.root,
            ".ai/BASELINE_PROMPT.md",
            ".ai/BASELINE_PROMPT.md",
            "baseline_prompt.path",
        )
        self.assertIsNone(path)
        self.assertIn("symlink path", err or "")


class LoadIndexAndHelpersTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def test_load_index_missing_file_raises_system_exit(self) -> None:
        with self.assertRaises(SystemExit) as ctx:
            ssot.load_index(self.root)
        self.assertIn("missing index", str(ctx.exception))

    def test_load_index_invalid_yaml_raises_system_exit(self) -> None:
        _write_text(self.root / ssot.INDEX_REL, "schema_version: [unterminated\n  bad:\n")
        with self.assertRaises(SystemExit) as ctx:
            ssot.load_index(self.root)
        self.assertIn("SSOT_DRIFT:", str(ctx.exception))

    def test_load_index_unsupported_schema_version_raises_system_exit(self) -> None:
        _write_text(
            self.root / ssot.INDEX_REL,
            VALID_INDEX_YAML.replace('schema_version: "1"', 'schema_version: "2"', 1),
        )
        with self.assertRaises(SystemExit) as ctx:
            ssot.load_index(self.root)
        self.assertIn("unsupported schema_version", str(ctx.exception))

    def test_load_index_rejects_symlink_index(self) -> None:
        real_idx = self.root / "real-index.yaml"
        _write_text(real_idx, VALID_INDEX_YAML)
        idx_path = self.root / ssot.INDEX_REL
        idx_path.parent.mkdir(parents=True, exist_ok=True)
        os.symlink(real_idx, idx_path)
        with self.assertRaises(SystemExit) as ctx:
            ssot.load_index(self.root)
        self.assertIn("symlink path", str(ctx.exception))

    def test_extract_block_handles_valid_missing_reversed_and_duplicate_markers(self) -> None:
        valid = f"pre\n{BEGIN_MARKER}\nbody\n{END_MARKER}\npost"
        self.assertEqual(
            ssot._extract_block(valid, BEGIN_MARKER, END_MARKER),
            f"{BEGIN_MARKER}\nbody\n{END_MARKER}",
        )
        self.assertIsNone(ssot._extract_block("no markers", BEGIN_MARKER, END_MARKER))
        self.assertIsNone(
            ssot._extract_block(f"{END_MARKER}\n{BEGIN_MARKER}", BEGIN_MARKER, END_MARKER)
        )
        dup_begin = f"{BEGIN_MARKER}\n{BEGIN_MARKER}\n{END_MARKER}"
        self.assertIsNone(ssot._extract_block(dup_begin, BEGIN_MARKER, END_MARKER))
        dup_end = f"{BEGIN_MARKER}\n{END_MARKER}\n{END_MARKER}"
        self.assertIsNone(ssot._extract_block(dup_end, BEGIN_MARKER, END_MARKER))

    def test_render_od_table_outputs_expected_zh_and_en_tables(self) -> None:
        _write_text(self.root / ssot.INDEX_REL, VALID_INDEX_YAML)
        index = ssot.load_index(self.root)
        zh = ssot.render_od_table(index, "zh")
        en = ssot.render_od_table(index, "en")
        self.assertTrue(zh.startswith(BEGIN_MARKER))
        self.assertTrue(zh.endswith(END_MARKER))
        self.assertIn("| 标识 | 状态 | 分区 | 主题 | 处置 |", zh)
        self.assertIn("单一 SQLite 物理文件（源：`architecture-freeze-v3-contract.en.md` §2）", zh)
        self.assertIn("| ID | Status | Partition | Topic | Disposition |", en)
        self.assertIn("Single Physical SQLite File (source: `architecture-freeze-v3-contract.en.md` §2)", en)
        for did in ssot.REQUIRED_OWNER_DECISIONS:
            self.assertIn(f"| {did} | `Approved` |", zh)
            self.assertIn(f"| {did} | `Approved` |", en)

    def test_conflicting_crate_and_ci_count_regex_boundaries(self) -> None:
        crate_text = (
            "14 workspace crates, 13 physical Cargo crates, 12-crate, "
            "11 个 物理 Cargo crates, v99 crates, foo-88-crate, bar_77 crates"
        )
        self.assertEqual(
            ssot._find_conflicting_crate_counts(crate_text, "14"),
            ["11", "12", "13"],
        )
        ci_text = "Required CI (3), Required CI (5), 4 项必选 CI, 6 必选 CI, 7 CI, v9 CI"
        self.assertEqual(
            ssot._find_conflicting_ci_counts(ci_text, "3"),
            ["4", "5", "6", "7"],
        )


class ApplyRenderContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def test_apply_render_inserts_before_section_8_anchor_and_passes_check(self) -> None:
        _build_valid_fixture(self.root, include_od_table=False)
        self.assertTrue(ssot.check_ssot(self.root))
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            rc = ssot.main(["--root", str(self.root), "--render"])
        self.assertEqual(rc, 0)
        self.assertIn("Rendered V3-OD-SSOT-TABLE", stdout.getvalue())
        zh_text = (self.root / ssot.EXPECTED_PATHS["decision_register.zh_path"]).read_text(
            encoding="utf-8"
        )
        en_text = (self.root / ssot.EXPECTED_PATHS["decision_register.en_path"]).read_text(
            encoding="utf-8"
        )
        self.assertIn("## 7.2 V3 架构冻结 Owner 裁决", zh_text)
        self.assertIn("## 7.2 V3 Architecture Freeze Owner Decisions", en_text)
        self.assertLess(zh_text.index(BEGIN_MARKER), zh_text.index("## 8."))
        self.assertLess(en_text.index(BEGIN_MARKER), en_text.index("## 8."))
        self.assertEqual(ssot.check_ssot(self.root), [])

    def test_apply_render_updates_existing_block_in_place(self) -> None:
        _build_valid_fixture(self.root, include_od_table=True)
        zh_path = self.root / ssot.EXPECTED_PATHS["decision_register.zh_path"]
        zh_path.write_text(
            zh_path.read_text(encoding="utf-8").replace("`Approved`", "`STALE`", 1),
            encoding="utf-8",
            newline="\n",
        )
        self.assertTrue(ssot.check_ssot(self.root))
        ssot.apply_render(self.root, ssot.load_index(self.root))
        self.assertEqual(ssot.check_ssot(self.root), [])
        self.assertNotIn("`STALE`", zh_path.read_text(encoding="utf-8"))

    def test_apply_render_missing_anchor_fails_without_modifying_first_file(self) -> None:
        _build_valid_fixture(self.root, include_od_table=False)
        zh_path = self.root / ssot.EXPECTED_PATHS["decision_register.zh_path"]
        en_path = self.root / ssot.EXPECTED_PATHS["decision_register.en_path"]
        zh_before = zh_path.read_bytes()
        en_path.write_text("# Decision Register\n\nNo section eight anchor.\n", encoding="utf-8")
        with self.assertRaises(SystemExit) as ctx:
            ssot.apply_render(self.root, ssot.load_index(self.root))
        self.assertIn("cannot find anchor '## 8.'", str(ctx.exception))
        self.assertEqual(zh_path.read_bytes(), zh_before)

    def test_apply_render_rolls_back_first_file_if_second_write_fails(self) -> None:
        _build_valid_fixture(self.root, include_od_table=False)
        zh_path = self.root / ssot.EXPECTED_PATHS["decision_register.zh_path"]
        en_path = self.root / ssot.EXPECTED_PATHS["decision_register.en_path"]
        zh_before = zh_path.read_bytes()
        orig_write_text = Path.write_text

        def flaky_write_text(path_obj: Path, data: str, *args: object, **kwargs: object) -> int:
            if path_obj == en_path:
                raise OSError("simulated disk error")
            return orig_write_text(path_obj, data, *args, **kwargs)

        with mock.patch.object(Path, "write_text", autospec=True, side_effect=flaky_write_text):
            with self.assertRaises(OSError):
                ssot.apply_render(self.root, ssot.load_index(self.root))
        self.assertEqual(zh_path.read_bytes(), zh_before)


class CheckSsotAndCliContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        _build_valid_fixture(self.root)

    def test_clean_synthetic_fixture_passes_check_and_cli(self) -> None:
        self.assertEqual(ssot.check_ssot(self.root), [])
        stdout = io.StringIO()
        stderr = io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            rc = ssot.main(["--root", str(self.root)])
        self.assertEqual(rc, 0)
        self.assertIn("PASS:", stdout.getvalue())
        self.assertEqual(stderr.getvalue(), "")

    def test_missing_tracked_documents_are_all_reported(self) -> None:
        for rel in ssot.EXPECTED_PATHS.values():
            (self.root / rel).unlink()
        errs = ssot.check_ssot(self.root)
        self.assertEqual(len(errs), len(ssot.EXPECTED_PATHS))
        for rel in ssot.EXPECTED_PATHS.values():
            self.assertTrue(any(rel in e and "missing" in e for e in errs), errs)

    def test_freeze_contract_missing_benchmark_package_fails(self) -> None:
        p = self.root / ssot.EXPECTED_PATHS["v3_freeze_contract.normative_ssot"]
        p.write_text(
            p.read_text(encoding="utf-8").replace("benchmarks/brain-bench", "benchmarks/other"),
            encoding="utf-8",
            newline="\n",
        )
        errs = ssot.check_ssot(self.root)
        self.assertTrue(
            any("benchmark_package=benchmarks/brain-bench" in e for e in errs),
            errs,
        )

    def test_od_status_in_next_section_does_not_satisfy_previous_od(self) -> None:
        p = self.root / ssot.EXPECTED_PATHS["v3_freeze_contract.normative_ssot"]
        mutated = p.read_text(encoding="utf-8").replace(
            "## OD-01 — Single Physical SQLite File\n**Decision: Approved.**",
            "## OD-01 — Single Physical SQLite File\nNo decision line here.",
            1,
        )
        p.write_text(mutated, encoding="utf-8", newline="\n")
        errs = ssot.check_ssot(self.root)
        self.assertTrue(
            any("missing OD-01 with status Approved" in e for e in errs),
            errs,
        )

    def test_out_of_order_owner_decisions_fail(self) -> None:
        idx_path = self.root / ssot.INDEX_REL
        swapped = idx_path.read_text(encoding="utf-8")
        swapped = swapped.replace('id: "OD-01"', 'id: "TEMP_OD"', 1)
        swapped = swapped.replace('id: "OD-02"', 'id: "OD-01"', 1)
        swapped = swapped.replace('id: "TEMP_OD"', 'id: "OD-02"', 1)
        idx_path.write_text(swapped, encoding="utf-8", newline="\n")
        errs = ssot.check_ssot(self.root)
        self.assertTrue(any("owner_signoff_decisions IDs" in e for e in errs), errs)

    def test_baseline_prompt_missing_required_fields_fails_and_cli_prints_stderr(self) -> None:
        bp_path = self.root / ssot.EXPECTED_PATHS["baseline_prompt.path"]
        bp_path.write_text("# BASELINE_PROMPT\nMinimal unrelated content.\n", encoding="utf-8")
        errs = ssot.check_ssot(self.root)
        self.assertTrue(any("Required CI (3)" in e for e in errs), errs)
        self.assertTrue(any("3 项必选 CI" in e for e in errs), errs)
        self.assertTrue(any("14 Rust crates" in e for e in errs), errs)
        self.assertTrue(any("B/D/I v3" in e for e in errs), errs)

        stdout = io.StringIO()
        stderr = io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            rc = ssot.main(["--root", str(self.root)])
        self.assertEqual(rc, 1)
        self.assertEqual(stdout.getvalue(), "")
        self.assertIn("SSOT_DRIFT:", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
