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


if __name__ == "__main__":
    unittest.main()
