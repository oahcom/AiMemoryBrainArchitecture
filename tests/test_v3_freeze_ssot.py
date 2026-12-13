#!/usr/bin/env python3
"""Positive and negative SSOT consistency tests for V3 architecture freeze."""
from __future__ import annotations

import shutil
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import check_v3_freeze_ssot as ssot  # noqa: E402

TRACKED_FILES = (
    "13-engineering-decisions/v3-freeze-ssot-index.yaml",
    "13-engineering-decisions/architecture-freeze-v3-contract.en.md",
    "13-engineering-decisions/architecture-freeze-v3-contract.md",
    "13-engineering-decisions/decision-register.md",
    "13-engineering-decisions/decision-register.en.md",
    ".ai/BASELINE_PROMPT.md",
)


class V3FreezeSsotTests(unittest.TestCase):
    def _copy_fixture(self) -> Path:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        for rel in TRACKED_FILES:
            dst = root / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(REPO_ROOT / rel, dst)
        return root

    def test_repo_ssot_passes(self) -> None:
        self.assertEqual(ssot.check_ssot(REPO_ROOT), [])
        self.assertEqual(ssot.main(["--root", str(REPO_ROOT)]), 0)

    def test_freeze_contract_od_drift_fails(self) -> None:
        root = self._copy_fixture()
        p = root / "13-engineering-decisions/architecture-freeze-v3-contract.en.md"
        text = p.read_text(encoding="utf-8")
        mutated = text.replace("**Decision: Approved.**", "**Decision: OPEN.**", 1)
        self.assertNotEqual(text, mutated)
        p.write_text(mutated, encoding="utf-8")
        errs = ssot.check_ssot(root)
        self.assertTrue(any("SSOT_DRIFT:" in e and "OD-01" in e for e in errs), errs)
        self.assertEqual(ssot.main(["--root", str(root)]), 1)

    def test_decision_register_table_drift_fails(self) -> None:
        root = self._copy_fixture()
        p = root / "13-engineering-decisions/decision-register.md"
        text = p.read_text(encoding="utf-8")
        mutated = text.replace("| OD-02 | `Approved` |", "| OD-02 | `OPEN` |", 1)
        self.assertNotEqual(text, mutated)
        p.write_text(mutated, encoding="utf-8")
        errs = ssot.check_ssot(root)
        self.assertTrue(any("decision-register.md" in e for e in errs), errs)

    def test_baseline_prompt_drift_fails(self) -> None:
        root = self._copy_fixture()
        p = root / ".ai/BASELINE_PROMPT.md"
        text = p.read_text(encoding="utf-8")
        mutated = text.replace("14 Rust crates", "13 Rust crates", 1)
        self.assertNotEqual(text, mutated)
        p.write_text(mutated, encoding="utf-8")
        errs = ssot.check_ssot(root)
        self.assertTrue(any(".ai/BASELINE_PROMPT.md" in e for e in errs), errs)

    def test_freeze_contract_crate_count_drift_not_masked_by_unrelated_number_fails(
        self,
    ) -> None:
        root = self._copy_fixture()
        p = root / "13-engineering-decisions/architecture-freeze-v3-contract.en.md"
        text = p.read_text(encoding="utf-8")
        mutated = (
            text.replace("14 physical Cargo crates", "13 physical Cargo crates").replace("14 `crates/*`", "13 `crates/*`")
            .replace("14 crates", "13 crates")
            .replace("14 workspace crates", "13 workspace crates")
            .replace("14-crate", "13-crate")
            + "\nSee 14-ai-development/work-items for unrelated path reference.\n"
        )
        self.assertNotEqual(text, mutated)
        self.assertIn("14-ai-development", mutated)
        p.write_text(mutated, encoding="utf-8")
        errs = ssot.check_ssot(root)
        self.assertTrue(
            any(
                "architecture-freeze-v3-contract.en.md" in e
                and "workspace_crate_count=14" in e
                for e in errs
            ),
            errs,
        )
        self.assertEqual(ssot.main(["--root", str(root)]), 1)



    def test_decision_register_crate_count_drift_not_masked_by_unrelated_number_fails(
        self,
    ) -> None:
        root = self._copy_fixture()
        p = root / "13-engineering-decisions/decision-register.en.md"
        text = p.read_text(encoding="utf-8")
        mutated = (
            text.replace("14 physical Cargo crates", "13 physical Cargo crates")
            .replace("14 `crates/*`", "13 `crates/*`")
            .replace("14 crates", "13 crates")
            .replace("14 workspace crates", "13 workspace crates")
            .replace("14-crate", "13-crate")
            + "\nSee 14-ai-development/work-items for unrelated path reference.\n"
        )
        self.assertNotEqual(text, mutated)
        p.write_text(mutated, encoding="utf-8")
        errs = ssot.check_ssot(root)
        self.assertTrue(
            any("decision-register.en.md" in e and "14-crate" in e for e in errs),
            errs,
        )

    def test_freeze_contract_contradictory_crate_count_alongside_valid_count_fails(
        self,
    ) -> None:
        root = self._copy_fixture()
        p = root / "13-engineering-decisions/architecture-freeze-v3-contract.en.md"
        text = p.read_text(encoding="utf-8")
        mutated = text + "\nThe workspace contains 13 crates.\n"
        p.write_text(mutated, encoding="utf-8")
        errs = ssot.check_ssot(root)
        self.assertTrue(
            any(
                "architecture-freeze-v3-contract.en.md" in e
                and "conflicting crate count claims" in e
                and "13" in e
                for e in errs
            ),
            errs,
        )
        self.assertEqual(ssot.main(["--root", str(root)]), 1)

    def test_index_missing_or_duplicate_od_fails(self) -> None:
        root = self._copy_fixture()
        idx = root / "13-engineering-decisions/v3-freeze-ssot-index.yaml"
        text = idx.read_text(encoding="utf-8")
        # Drop OD-04
        truncated = text.split('    - id: "OD-04"')[0] + text.split("decision_register:", 1)[1].replace("", "", 0)
        # Reconstruct cleanly with decision_register header
        head, tail = text.split('    - id: "OD-04"', 1)
        _, rest = tail.split("\ndecision_register:", 1)
        idx.write_text(head + "\ndecision_register:" + rest, encoding="utf-8")
        errs = ssot.check_ssot(root)
        self.assertTrue(any("owner_signoff_decisions IDs" in e for e in errs), errs)

        # Duplicate OD-01 in place of OD-04
        dup = text.replace('id: "OD-04"', 'id: "OD-01"', 1)
        idx.write_text(dup, encoding="utf-8")
        errs_dup = ssot.check_ssot(root)
        self.assertTrue(any("owner_signoff_decisions IDs" in e for e in errs_dup), errs_dup)



    def test_decision_register_zh_contradictory_crate_count_fails(self) -> None:
        root = self._copy_fixture()
        p = root / "13-engineering-decisions/decision-register.md"
        text = p.read_text(encoding="utf-8")
        p.write_text(text + "\n补充说明：当前工作区共有 13 个 workspace crates。\n", encoding="utf-8")
        errs = ssot.check_ssot(root)
        self.assertTrue(
            any("SSOT_DRIFT:" in e and "decision-register.md" in e and "conflicting crate count" in e for e in errs),
            errs,
        )

    def test_decision_register_en_contradictory_crate_count_fails(self) -> None:
        root = self._copy_fixture()
        p = root / "13-engineering-decisions/decision-register.en.md"
        text = p.read_text(encoding="utf-8")
        p.write_text(text + "\nNote: The workspace contains 13 crates.\n", encoding="utf-8")
        errs = ssot.check_ssot(root)
        self.assertTrue(
            any("SSOT_DRIFT:" in e and "decision-register.en.md" in e and "conflicting crate count" in e for e in errs),
            errs,
        )

    def test_baseline_prompt_contradictory_crate_count_alongside_valid_count_fails(self) -> None:
        root = self._copy_fixture()
        p = root / ".ai/BASELINE_PROMPT.md"
        text = p.read_text(encoding="utf-8")
        p.write_text(text + "\nThe workspace contains 13 Rust crates.\n", encoding="utf-8")
        errs = ssot.check_ssot(root)
        self.assertTrue(
            any("SSOT_DRIFT:" in e and ".ai/BASELINE_PROMPT.md" in e and "conflicting crate count" in e for e in errs),
            errs,
        )

    def test_index_workspace_crate_count_mismatch_between_freeze_and_baseline_prompt_fails(
        self,
    ) -> None:
        root = self._copy_fixture()
        idx = root / "13-engineering-decisions/v3-freeze-ssot-index.yaml"
        idx_text = idx.read_text(encoding="utf-8")
        head, tail = idx_text.split("baseline_prompt:", 1)
        mutated_tail = tail.replace("workspace_crate_count: 14", "workspace_crate_count: 13", 1)
        self.assertNotEqual(tail, mutated_tail)
        idx.write_text(head + "baseline_prompt:" + mutated_tail, encoding="utf-8")
        # Align BASELINE_PROMPT.md to 13 so only the index cross-source mismatch triggers
        bp = root / ".ai/BASELINE_PROMPT.md"
        bp_text = bp.read_text(encoding="utf-8")
        bp.write_text(bp_text.replace("14 Rust crates", "13 Rust crates"), encoding="utf-8")
        errs = ssot.check_ssot(root)
        self.assertTrue(
            any(
                "SSOT_DRIFT:" in e
                and "v3_freeze_contract.workspace_crate_count=14" in e
                and "baseline_prompt.workspace_crate_count=13" in e
                for e in errs
            ),
            errs,
        )
        self.assertEqual(ssot.main(["--root", str(root)]), 1)

    def test_index_pure_arch_rule_binding_and_missing_fails(self) -> None:
        root = self._copy_fixture()
        idx = root / "13-engineering-decisions/v3-freeze-ssot-index.yaml"
        text = idx.read_text(encoding="utf-8")

        # Changed rule value must be enforced rather than hardcoded FC-3
        changed = text.replace('pure_arch_rule: "FC-3"', 'pure_arch_rule: "FC-9"', 1)
        self.assertNotEqual(text, changed)
        idx.write_text(changed, encoding="utf-8")
        errs_changed = ssot.check_ssot(root)
        self.assertTrue(
            any("decision-register.md" in e and "FC-9" in e for e in errs_changed),
            errs_changed,
        )
        self.assertTrue(
            any("decision-register.en.md" in e and "FC-9" in e for e in errs_changed),
            errs_changed,
        )

        # Empty value must fail explicitly
        empty = text.replace('pure_arch_rule: "FC-3"', 'pure_arch_rule: ""', 1)
        idx.write_text(empty, encoding="utf-8")
        errs_empty = ssot.check_ssot(root)
        self.assertTrue(any("pure_arch_rule" in e for e in errs_empty), errs_empty)

        # Missing key must fail explicitly
        missing = text.replace('  pure_arch_rule: "FC-3"\n', "", 1)
        idx.write_text(missing, encoding="utf-8")
        errs_missing = ssot.check_ssot(root)
        self.assertTrue(any("pure_arch_rule" in e for e in errs_missing), errs_missing)

    def test_index_od_title_en_drift_from_normative_contract_fails(self) -> None:
        root = self._copy_fixture()
        idx = root / "13-engineering-decisions/v3-freeze-ssot-index.yaml"
        orig = "Single Physical SQLite File and Unified Write Transaction"
        fake = "Drifted SQLite Title Not In Normative Contract"
        idx_text = idx.read_text(encoding="utf-8")
        mutated_idx = idx_text.replace(orig, fake, 1)
        self.assertNotEqual(idx_text, mutated_idx)
        idx.write_text(mutated_idx, encoding="utf-8")
        # Even if decision-register.en.md is synchronized to the drifted index title,
        # check_ssot must still catch SSOT_DRIFT against architecture-freeze-v3-contract.en.md.
        dr_en = root / "13-engineering-decisions/decision-register.en.md"
        dr_en.write_text(dr_en.read_text(encoding="utf-8").replace(orig, fake), encoding="utf-8")
        errs = ssot.check_ssot(root)
        self.assertTrue(
            any("SSOT_DRIFT:" in e and "OD-01" in e and "title_en=" in e for e in errs),
            errs,
        )
        self.assertEqual(ssot.main(["--root", str(root)]), 1)

    def test_index_od_empty_title_zh_fails(self) -> None:
        root = self._copy_fixture()
        idx = root / "13-engineering-decisions/v3-freeze-ssot-index.yaml"
        idx_text = idx.read_text(encoding="utf-8")
        mutated = idx_text.replace('title_zh: "单一 SQLite 物理文件"', 'title_zh: ""', 1)
        self.assertNotEqual(idx_text, mutated)
        idx.write_text(mutated, encoding="utf-8")
        errs = ssot.check_ssot(root)
        self.assertTrue(
            any("SSOT_DRIFT:" in e and "OD-01" in e and "title_zh" in e for e in errs),
            errs,
        )
        self.assertEqual(ssot.main(["--root", str(root)]), 1)


    def test_index_od_title_zh_drift_from_informative_mirror_fails(self) -> None:
        root = self._copy_fixture()
        idx = root / "13-engineering-decisions/v3-freeze-ssot-index.yaml"
        idx_text = idx.read_text(encoding="utf-8")
        mutated = idx_text.replace(
            'title_zh: "单一 SQLite 物理文件"',
            'title_zh: "漂移的中文标题不在镜像中"',
            1,
        )
        self.assertNotEqual(idx_text, mutated)
        idx.write_text(mutated, encoding="utf-8")
        errs = ssot.check_ssot(root)
        self.assertTrue(
            any("SSOT_DRIFT:" in e and "OD-01" in e and "title_zh=" in e for e in errs),
            errs,
        )
        self.assertEqual(ssot.main(["--root", str(root)]), 1)


    def test_index_path_rebinding_rejected(self) -> None:
        root = self._copy_fixture()
        decoy = root / "13-engineering-decisions/decoy.md"
        decoy.write_text(
            (root / "13-engineering-decisions/architecture-freeze-v3-contract.en.md").read_text(encoding="utf-8"),
            encoding="utf-8",
        )
        idx = root / "13-engineering-decisions/v3-freeze-ssot-index.yaml"
        idx.write_text(
            idx.read_text(encoding="utf-8").replace(
                'normative_ssot: "13-engineering-decisions/architecture-freeze-v3-contract.en.md"',
                'normative_ssot: "13-engineering-decisions/decoy.md"',
                1,
            ),
            encoding="utf-8",
        )
        errs = ssot.check_ssot(root)
        self.assertTrue(any("path rebinding rejected" in e for e in errs), errs)

    def test_index_path_traversal_and_render_escape_rejected(self) -> None:
        root = self._copy_fixture()
        outside = root.parent / "escaped-decision-register.md"
        idx = root / "13-engineering-decisions/v3-freeze-ssot-index.yaml"
        idx.write_text(
            idx.read_text(encoding="utf-8").replace(
                'zh_path: "13-engineering-decisions/decision-register.md"',
                'zh_path: "../escaped-decision-register.md"',
                1,
            ),
            encoding="utf-8",
        )
        errs = ssot.check_ssot(root)
        self.assertTrue(any("traversal path" in e for e in errs), errs)
        with self.assertRaises(SystemExit):
            ssot.apply_render(root, ssot.load_index(root))
        self.assertFalse(outside.exists())

    def test_symlink_target_rejected(self) -> None:
        root = self._copy_fixture()
        real_copy = root / "13-engineering-decisions/real-register.md"
        target = root / "13-engineering-decisions/decision-register.md"
        real_copy.write_text(target.read_text(encoding="utf-8"), encoding="utf-8")
        target.unlink()
        target.symlink_to(real_copy)
        errs = ssot.check_ssot(root)
        self.assertTrue(any("symlink path" in e for e in errs), errs)
        with self.assertRaises(SystemExit):
            ssot.apply_render(root, ssot.load_index(root))

    def test_second_target_symlink_preserves_first_target_bytes(self) -> None:
        root = self._copy_fixture()
        zh_target = root / "13-engineering-decisions/decision-register.md"
        zh_mutated = zh_target.read_text(encoding="utf-8").replace(
            "单一 SQLite 物理文件", "待覆写的旧中文标题", 1
        )
        zh_target.write_text(zh_mutated, encoding="utf-8", newline="\n")
        zh_before = zh_target.read_bytes()

        en_copy = root / "13-engineering-decisions/real-register.en.md"
        en_target = root / "13-engineering-decisions/decision-register.en.md"
        en_copy.write_text(en_target.read_text(encoding="utf-8"), encoding="utf-8")
        en_target.unlink()
        en_target.symlink_to(en_copy)

        with self.assertRaises(SystemExit):
            ssot.apply_render(root, ssot.load_index(root))
        self.assertEqual(zh_target.read_bytes(), zh_before)

    def test_baseline_prompt_zh_ci_count_drift_fails(self) -> None:
        root = self._copy_fixture()
        p = root / ".ai/BASELINE_PROMPT.md"
        text = p.read_text(encoding="utf-8")
        mutated = text.replace("`ready-for-release` 须 3 必选 CI", "`ready-for-release` 须 6 必选 CI", 1)
        self.assertNotEqual(text, mutated)
        p.write_text(mutated, encoding="utf-8")
        errs = ssot.check_ssot(root)
        self.assertTrue(
            any(
                "SSOT_DRIFT:" in e
                and ".ai/BASELINE_PROMPT.md" in e
                and "conflicting required CI count claims" in e
                and "6" in e
                for e in errs
            ),
            errs,
        )
        self.assertEqual(ssot.main(["--root", str(root)]), 1)

    def test_baseline_prompt_en_conflicting_ci_count_fails(self) -> None:
        root = self._copy_fixture()
        p = root / ".ai/BASELINE_PROMPT.md"
        text = p.read_text(encoding="utf-8")
        p.write_text(text + "\nNote: legacy gate required 6 CI checks.\n", encoding="utf-8")
        errs = ssot.check_ssot(root)
        self.assertTrue(
            any(
                "SSOT_DRIFT:" in e
                and ".ai/BASELINE_PROMPT.md" in e
                and "conflicting required CI count claims" in e
                and "6" in e
                for e in errs
            ),
            errs,
        )
        self.assertEqual(ssot.main(["--root", str(root)]), 1)


if __name__ == "__main__":
    unittest.main()
