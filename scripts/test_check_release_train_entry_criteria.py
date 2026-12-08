#!/usr/bin/env python3
"""Unit tests for scripts/check_release_train_entry_criteria.py (Issue #2828)."""
from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

from scripts.check_release_train_entry_criteria import validate_entry_criteria

REPO_ROOT = Path(__file__).resolve().parents[1]


class TestReleaseTrainEntryCriteria(unittest.TestCase):
    def test_repo_passes(self) -> None:
        errors = validate_entry_criteria(REPO_ROOT)
        self.assertEqual(errors, [])

    def test_detects_missing_touchpoint_reference(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for rel in (
                "14-ai-development/release-train-entry-criteria.yaml",
                "14-ai-development/RELEASE-TRAIN-ENTRY-CRITERIA-001.zh-CN.md",
                "14-ai-development/RELEASE-TRAIN-ENTRY-CRITERIA-001.en.md",
                ".github/PULL_REQUEST_TEMPLATE.md",
                ".ai/BASELINE_PROMPT.md",
                "README.md",
                ".github/workflows/release-train-entry-reminder.yml",
            ):
                dst = root / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(REPO_ROOT / rel, dst)
            (root / "README.md").write_text("# Empty README\n", encoding="utf-8")
            errors = validate_entry_criteria(root)
            self.assertTrue(any("README.md" in e for e in errors), errors)

    def test_detects_oversized_baseline_prompt(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for rel in (
                "14-ai-development/release-train-entry-criteria.yaml",
                "14-ai-development/RELEASE-TRAIN-ENTRY-CRITERIA-001.zh-CN.md",
                "14-ai-development/RELEASE-TRAIN-ENTRY-CRITERIA-001.en.md",
                ".github/PULL_REQUEST_TEMPLATE.md",
                ".ai/BASELINE_PROMPT.md",
                "README.md",
                ".github/workflows/release-train-entry-reminder.yml",
            ):
                dst = root / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(REPO_ROOT / rel, dst)
            (root / ".ai/BASELINE_PROMPT.md").write_text(
                "RELEASE-TRAIN-ENTRY-CRITERIA-001 " + ("x" * 4200),
                encoding="utf-8",
            )
            errors = validate_entry_criteria(root)
            self.assertTrue(any("4096" in e for e in errors), errors)


if __name__ == "__main__":
    unittest.main()
