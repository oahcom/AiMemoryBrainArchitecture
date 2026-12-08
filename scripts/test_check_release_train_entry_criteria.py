#!/usr/bin/env python3
"""Unit tests for scripts/check_release_train_entry_criteria.py (Issue #2828)."""
from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from scripts.check_release_train_entry_criteria import validate_entry_criteria

REPO_ROOT = Path(__file__).resolve().parents[1]
FIXTURE_FILES = (
    "14-ai-development/RELEASE-TRAIN-ENTRY-CRITERIA-001.zh-CN.md",
    "14-ai-development/RELEASE-TRAIN-ENTRY-CRITERIA-001.en.md",
    ".github/PULL_REQUEST_TEMPLATE.md",
    ".ai/BASELINE_PROMPT.md",
    "README.md",
    ".github/workflows/release-train-entry-reminder.yml",
    ".github/workflows/pure-arch-guard.yml",
    "scripts/ci/config/main-required-contexts.json",
)


def _copy_fixture(tmp: str) -> Path:
    root = Path(tmp)
    for rel in FIXTURE_FILES:
        dst = root / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(REPO_ROOT / rel, dst)
    return root


class TestReleaseTrainEntryCriteria(unittest.TestCase):
    def test_repo_passes(self) -> None:
        errors = validate_entry_criteria(REPO_ROOT)
        self.assertEqual(errors, [])

    def test_detects_missing_touchpoint_reference(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _copy_fixture(tmp)
            (root / "README.md").write_text("# Empty README\n", encoding="utf-8")
            errors = validate_entry_criteria(root)
            self.assertTrue(any("README.md" in e for e in errors), errors)

    def test_detects_oversized_baseline_prompt(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _copy_fixture(tmp)
            (root / ".ai/BASELINE_PROMPT.md").write_text(
                "RELEASE-TRAIN-ENTRY-CRITERIA-001 " + ("x" * 4200),
                encoding="utf-8",
            )
            errors = validate_entry_criteria(root)
            self.assertTrue(any("4096" in e for e in errors), errors)

    def test_detects_main_required_contexts_drift(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _copy_fixture(tmp)
            cfg = root / "scripts/ci/config/main-required-contexts.json"
            data = json.loads(cfg.read_text(encoding="utf-8"))
            data["inventories"][-1]["contexts"].append("hypothetical-new-gate")
            cfg.write_text(json.dumps(data), encoding="utf-8")
            errors = validate_entry_criteria(root)
            self.assertTrue(any("platform_required_contexts drift" in e for e in errors), errors)


    def test_detects_missing_pure_arch_hard_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _copy_fixture(tmp)
            ssot = root / "14-ai-development/RELEASE-TRAIN-ENTRY-CRITERIA-001.en.md"
            text = ssot.read_text(encoding="utf-8")
            text = text.replace(
                '  pure_arch_hard_gates:\n    - name: "pure-arch-guard"\n      workflow: ".github/workflows/pure-arch-guard.yml"',
                "  pure_arch_hard_gates: []",
            )
            ssot.write_text(text, encoding="utf-8")
            errors = validate_entry_criteria(root)
            self.assertTrue(any("pure_arch_hard_gates must not be empty" in e for e in errors), errors)

    def test_detects_pure_arch_workflow_job_drift(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _copy_fixture(tmp)
            wf = root / ".github/workflows/pure-arch-guard.yml"
            wf.write_text("name: Renamed\non: [pull_request]\njobs:\n  other-job:\n    runs-on: ubuntu-latest\n    steps: []\n", encoding="utf-8")
            errors = validate_entry_criteria(root)
            self.assertTrue(any("does not define active job 'pure-arch-guard'" in e for e in errors), errors)


    def test_detects_pure_arch_display_name_drift(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _copy_fixture(tmp)
            wf = root / ".github/workflows/pure-arch-guard.yml"
            wf.write_text(
                "name: Pure Arch\non: [pull_request]\njobs:\n  pure-arch-guard:\n    name: renamed-check-context\n    runs-on: ubuntu-latest\n    steps: []\n",
                encoding="utf-8",
            )
            errors = validate_entry_criteria(root)
            self.assertTrue(any("does not define active job 'pure-arch-guard'" in e for e in errors), errors)

    def test_detects_pure_arch_disabled_job(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _copy_fixture(tmp)
            wf = root / ".github/workflows/pure-arch-guard.yml"
            wf.write_text(
                "name: Pure Arch\non: [pull_request]\njobs:\n  pure-arch-guard:\n    if: false\n    runs-on: ubuntu-latest\n    steps: []\n",
                encoding="utf-8",
            )
            errors = validate_entry_criteria(root)
            self.assertTrue(any("does not define active job 'pure-arch-guard'" in e for e in errors), errors)


    def test_detects_non_normative_front_matter(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _copy_fixture(tmp)
            en_doc = root / "14-ai-development/RELEASE-TRAIN-ENTRY-CRITERIA-001.en.md"
            en_doc.write_text(
                en_doc.read_text(encoding="utf-8").replace('normative_status: "Normative"', 'normative_status: "Informative"', 1),
                encoding="utf-8",
            )
            errors = validate_entry_criteria(root)
            self.assertTrue(any("normative_status must be Normative" in e for e in errors), errors)

if __name__ == "__main__":
    unittest.main()
