#!/usr/bin/env python3
"""Unit tests for scripts/governance/check_protection_change_records.py (Issue #1946)."""
from __future__ import annotations

import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
import yaml

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY_ROOT / "scripts" / "governance"))

import check_protection_change_records as pcr  # noqa: E402


class ProtectionChangeRecordsTests(unittest.TestCase):
    def make_copy(self) -> Path:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        dst = Path(tmp.name) / "protection-change-records"
        shutil.copytree(pcr.DEFAULT_LEDGER_DIR, dst)
        return dst

    def test_committed_ledger_passes(self) -> None:
        errors = pcr.validate_ledger(pcr.DEFAULT_LEDGER_DIR)
        self.assertEqual(errors, [])

    def test_valid_attributable_append_record_passes(self) -> None:
        ledger = self.make_copy()
        new_rec = {
            "record_id": "PCR-2026-005",
            "schema_version": 1,
            "repository": "oahcom/AiMemoryBrainArchitecture",
            "branch": "main",
            "observed_window_utc": "2026-12-09T00:00:00Z",
            "change_type": "policy_boolean_change",
            "attribution_status": "attributable",
            "actor": "oahcom",
            "work_item_id": "AID-2026-552",
            "reconciliation_pr": "#1946",
            "before_state": {"strict": False},
            "after_state": {"strict": True},
            "evidence_refs": ["Issue #1946"],
            "rationale": "Authorized protection tightening backed by AID-2026-552.",
        }
        (ledger / "records" / "PCR-2026-005.yaml").write_text(
            yaml.safe_dump(new_rec, sort_keys=False), encoding="utf-8"
        )
        self.assertEqual(pcr.validate_ledger(ledger), [])

    def test_new_unattributable_record_fails_closed(self) -> None:
        ledger = self.make_copy()
        bad = {
            "record_id": "PCR-2026-005",
            "schema_version": 1,
            "repository": "oahcom/AiMemoryBrainArchitecture",
            "branch": "main",
            "observed_window_utc": "2026-12-09T00:00:00Z",
            "change_type": "policy_boolean_change",
            "attribution_status": "unattributable",
            "actor": None,
            "work_item_id": None,
            "reconciliation_pr": None,
            "before_state": {"strict": False},
            "after_state": {"strict": True},
            "evidence_refs": ["Issue #1946"],
            "rationale": "Should not allow new unattributable records.",
        }
        (ledger / "records" / "PCR-2026-005.yaml").write_text(
            yaml.safe_dump(bad, sort_keys=False), encoding="utf-8"
        )
        errors = pcr.validate_ledger(ledger)
        self.assertTrue(any("restricted to historical records" in e for e in errors), errors)

    def test_unattributable_with_fabricated_actor_fails_closed(self) -> None:
        ledger = self.make_copy()
        path = ledger / "records" / "PCR-2026-001.yaml"
        doc = yaml.safe_load(path.read_text(encoding="utf-8"))
        doc["actor"] = "guessed-user"
        path.write_text(yaml.safe_dump(doc, sort_keys=False), encoding="utf-8")
        errors = pcr.validate_ledger(ledger)
        self.assertTrue(any("actor: null" in e for e in errors), errors)

    def test_attributable_without_work_item_fails_closed(self) -> None:
        ledger = self.make_copy()
        bad = {
            "record_id": "PCR-2026-005",
            "schema_version": 1,
            "repository": "oahcom/AiMemoryBrainArchitecture",
            "branch": "main",
            "observed_window_utc": "2026-12-09T00:00:00Z",
            "change_type": "policy_boolean_change",
            "attribution_status": "attributable",
            "actor": "oahcom",
            "work_item_id": None,
            "reconciliation_pr": None,
            "before_state": {"strict": False},
            "after_state": {"strict": True},
            "evidence_refs": ["Issue #1946"],
            "rationale": "Missing AID.",
        }
        (ledger / "records" / "PCR-2026-005.yaml").write_text(
            yaml.safe_dump(bad, sort_keys=False), encoding="utf-8"
        )
        errors = pcr.validate_ledger(ledger)
        self.assertTrue(any("valid work_item_id" in e for e in errors), errors)

    def test_non_contiguous_sequence_fails_closed(self) -> None:
        ledger = self.make_copy()
        bad = {
            "record_id": "PCR-2026-006",
            "schema_version": 1,
            "repository": "oahcom/AiMemoryBrainArchitecture",
            "branch": "main",
            "observed_window_utc": "2026-12-09T00:00:00Z",
            "change_type": "policy_boolean_change",
            "attribution_status": "attributable",
            "actor": "oahcom",
            "work_item_id": "AID-2026-552",
            "reconciliation_pr": "#1946",
            "before_state": {"strict": False},
            "after_state": {"strict": True},
            "evidence_refs": ["Issue #1946"],
            "rationale": "Skipped 005.",
        }
        (ledger / "records" / "PCR-2026-006.yaml").write_text(
            yaml.safe_dump(bad, sort_keys=False), encoding="utf-8"
        )
        errors = pcr.validate_ledger(ledger)
        self.assertTrue(any("non-contiguous" in e for e in errors), errors)

    def test_missing_historical_record_fails_closed(self) -> None:
        ledger = self.make_copy()
        (ledger / "records" / "PCR-2026-004.yaml").unlink()
        errors = pcr.validate_ledger(ledger)
        self.assertTrue(any("missing required historical drift record" in e for e in errors), errors)

    def test_extra_field_fails_closed(self) -> None:
        ledger = self.make_copy()
        path = ledger / "records" / "PCR-2026-002.yaml"
        doc = yaml.safe_load(path.read_text(encoding="utf-8"))
        doc["unexpected_key"] = "bad"
        path.write_text(yaml.safe_dump(doc, sort_keys=False), encoding="utf-8")
        errors = pcr.validate_ledger(ledger)
        self.assertTrue(any("unexpected field" in e for e in errors), errors)

    def test_duplicate_yaml_key_fails_closed(self) -> None:
        ledger = self.make_copy()
        path = ledger / "records" / "PCR-2026-001.yaml"
        original = path.read_text(encoding="utf-8")
        path.write_text(original + "actor: forged-override\n", encoding="utf-8")
        errors = pcr.validate_ledger(ledger)
        self.assertTrue(any("duplicate key" in e for e in errors), errors)

    def test_schema_required_fields_drift_fails_closed(self) -> None:
        ledger = self.make_copy()
        schema_path = ledger / "schema.json"
        schema_doc = json.loads(schema_path.read_text(encoding="utf-8"))
        schema_doc["required"] = ["record_id"]
        schema_path.write_text(json.dumps(schema_doc), encoding="utf-8")
        errors = pcr.validate_ledger(ledger)
        self.assertTrue(any("do not match validator REQUIRED_FIELDS" in e for e in errors), errors)


if __name__ == "__main__":
    unittest.main()
