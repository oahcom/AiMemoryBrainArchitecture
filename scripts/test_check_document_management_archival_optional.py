#!/usr/bin/env python3
"""Regression tests for Issue #1257 Owner Decision C: lifecycle.archival is unused/optional."""

from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import check_document_management as gate

REPO_ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = REPO_ROOT / "00-governance/architecture-document-metadata.schema.yaml"
TEMPLATE_PATH = REPO_ROOT / "00-governance/templates/document-metadata-template.md"


def _extract_copy_paste_yaml_block(template_text: str) -> str:
    match = re.search(r"```yaml\n(.*?)\n```", template_text, flags=re.DOTALL)
    if not match:
        raise AssertionError("Copy-paste ```yaml``` block not found in template")
    return match.group(1)


class ArchivalOptionalDecisionCTest(unittest.TestCase):
    def test_template_omits_archival_block(self) -> None:
        tpl_text = TEMPLATE_PATH.read_text(encoding="utf-8")
        yaml_block = _extract_copy_paste_yaml_block(tpl_text)
        for forbidden_key in ("archival:", "archived_date:", "archival_reason:", "archival_reference:"):
            self.assertNotIn(
                forbidden_key,
                yaml_block,
                f"New-document template YAML block must omit unused key {forbidden_key!r} (#1257 Option C)",
            )

    def test_schema_marks_archival_optional_and_records_decision_c(self) -> None:
        schema_text = SCHEMA_PATH.read_text(encoding="utf-8")
        self.assertIn("#1257", schema_text)
        self.assertIn("superseded by", schema_text)
        schema = gate.parse_yaml_subset(schema_text)
        archival_spec = schema["fields"]["lifecycle"]["fields"]["archival"]
        self.assertFalse(
            archival_spec.get("required", False),
            "lifecycle.archival must remain optional (not required: true)",
        )

    def test_document_from_template_without_archival_passes_cleanly(self) -> None:
        tpl_text = TEMPLATE_PATH.read_text(encoding="utf-8")
        yaml_block = _extract_copy_paste_yaml_block(tpl_text)
        doc_text = f"{yaml_block}\n\n# Sample Document\n\nBody text.\n"
        errors, meta = gate.check_document(
            REPO_ROOT / "01-system-architecture/sample-no-archival.md",
            doc_text,
        )
        self.assertEqual(errors, [], f"Expected 0 errors when archival is omitted, got: {errors}")
        self.assertIsInstance(meta, dict)
        self.assertNotIn("archival", meta["lifecycle"])

    def test_legacy_document_with_null_archival_remains_backward_compatible(self) -> None:
        tpl_text = TEMPLATE_PATH.read_text(encoding="utf-8")
        yaml_block = _extract_copy_paste_yaml_block(tpl_text)
        legacy_block = yaml_block.replace(
            "  authority:",
            "    archival:\n"
            "      archived_date: null\n"
            "      archival_reason: null\n"
            "      archival_reference: null\n\n"
            "  authority:",
            1,
        )
        doc_text = f"{legacy_block}\n\n# Legacy Sample Document\n\nBody text.\n"
        errors, meta = gate.check_document(
            REPO_ROOT / "01-system-architecture/sample-legacy-archival.md",
            doc_text,
        )
        self.assertEqual(errors, [], f"Expected 0 errors for legacy archival block, got: {errors}")
        self.assertIsInstance(meta, dict)
        self.assertIn("archival", meta["lifecycle"])

    def test_archived_usage_status_still_enforces_dm05(self) -> None:
        tpl_text = TEMPLATE_PATH.read_text(encoding="utf-8")
        yaml_block = _extract_copy_paste_yaml_block(tpl_text)
        archived_block = yaml_block.replace("usage_status: Active", "usage_status: Archived", 1)
        doc_text = f"{archived_block}\n\n# Archived Sample\n\nBody text.\n"
        errors, _ = gate.check_document(
            REPO_ROOT / "01-system-architecture/sample-archived-missing-dm05.md",
            doc_text,
        )
        self.assertTrue(
            any("DM-05 Archived requires archival.archived_date" in e for e in errors),
            f"Expected DM-05 archived_date error, got: {errors}",
        )
        self.assertTrue(
            any("DM-05 Archived requires archival.archival_reason" in e for e in errors),
            f"Expected DM-05 archival_reason error, got: {errors}",
        )


if __name__ == "__main__":
    unittest.main()
