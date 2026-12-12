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

if __name__ == "__main__":
    unittest.main()
