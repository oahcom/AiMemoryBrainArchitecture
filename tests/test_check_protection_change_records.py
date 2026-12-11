#!/usr/bin/env python3
"""Unit tests for scripts/governance/check_protection_change_records.py (Issue #1946)."""
from __future__ import annotations

import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import yaml

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY_ROOT / "scripts" / "governance"))

import check_protection_change_records as pcr  # noqa: E402


def _rewrite_both(ledger: Path, mutator) -> None:
    for fname in ("README.md", "README.en.md"):
        path = ledger / "records" / fname
        txt = path.read_text(encoding="utf-8")
        m = pcr.PCR_FENCE_RE.search(txt)
        assert m is not None
        doc = pcr.load_yaml_strict(m.group(1))
        mutator(doc["pcr_records"])
        new_yaml = yaml.safe_dump(doc, sort_keys=False).strip()
        path.write_text(f"{txt[:m.start()]}```yaml pcr-ledger\n{new_yaml}\n```{txt[m.end():]}", encoding="utf-8")


class ProtectionChangeRecordsTests(unittest.TestCase):
    def make_copy(self) -> Path:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        dst = Path(tmp.name) / "protection-change-records"
        shutil.copytree(pcr.DEFAULT_LEDGER_DIR, dst)
        return dst

    def test_committed_ledger_passes(self) -> None:
        self.assertEqual(pcr.validate_ledger(pcr.DEFAULT_LEDGER_DIR), [])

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
        _rewrite_both(ledger, lambda recs: recs.append(new_rec))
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
        _rewrite_both(ledger, lambda recs: recs.append(bad))
        errors = pcr.validate_ledger(ledger)
        self.assertTrue(any("restricted to historical records" in e for e in errors), errors)

    def test_unattributable_with_fabricated_actor_fails_closed(self) -> None:
        ledger = self.make_copy()
        _rewrite_both(ledger, lambda recs: recs[0].__setitem__("actor", "guessed-user"))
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
        _rewrite_both(ledger, lambda recs: recs.append(bad))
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
        _rewrite_both(ledger, lambda recs: recs.append(bad))
        errors = pcr.validate_ledger(ledger)
        self.assertTrue(any("non-contiguous" in e for e in errors), errors)

    def test_missing_historical_record_fails_closed(self) -> None:
        ledger = self.make_copy()
        _rewrite_both(ledger, lambda recs: recs.pop())
        errors = pcr.validate_ledger(ledger)
        self.assertTrue(any("missing required historical drift record" in e for e in errors), errors)

    def test_extra_field_fails_closed(self) -> None:
        ledger = self.make_copy()
        _rewrite_both(ledger, lambda recs: recs[1].__setitem__("unexpected_key", "bad"))
        errors = pcr.validate_ledger(ledger)
        self.assertTrue(any("unexpected field" in e for e in errors), errors)

    def test_duplicate_yaml_key_fails_closed(self) -> None:
        ledger = self.make_copy()
        path = ledger / "records" / "README.md"
        txt = path.read_text(encoding="utf-8").replace(
            "    actor: null\n", "    actor: null\n    actor: forged-override\n", 1
        )
        path.write_text(txt, encoding="utf-8")
        errors = pcr.validate_ledger(ledger)
        self.assertTrue(any("duplicate key" in e for e in errors), errors)

    def test_schema_required_fields_drift_fails_closed(self) -> None:
        ledger = self.make_copy()
        with patch.dict(pcr.PCR_RECORD_SCHEMA, {"required": ["record_id"]}):
            errors = pcr.validate_ledger(ledger)
        self.assertTrue(any("drifted from REQUIRED_FIELDS" in e for e in errors), errors)

    def test_schema_properties_match_required_fields(self) -> None:
        props = pcr.PCR_RECORD_SCHEMA.get("properties")
        self.assertIsInstance(props, dict)
        self.assertEqual(set(props.keys()), set(pcr.REQUIRED_FIELDS))
        ledger = self.make_copy()
        with patch.dict(pcr.PCR_RECORD_SCHEMA, {"properties": {"record_id": {"type": "string"}}}):
            errors = pcr.validate_ledger(ledger)
        self.assertTrue(any("properties drifted from REQUIRED_FIELDS" in e for e in errors), errors)

    def test_schema_version_float_and_bool_fail_closed(self) -> None:
        for bad_version in (1.0, True):
            with self.subTest(schema_version=bad_version):
                rec = {
                    "record_id": "PCR-2026-005",
                    "schema_version": bad_version,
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
                    "rationale": "Reject non-int schema_version.",
                }
                errors = pcr.validate_record_object(rec, "PCR-2026-005")
                self.assertTrue(any("schema_version must be integer 1" in e for e in errors), errors)

    def test_historical_record_mutation_fails_closed(self) -> None:
        ledger = self.make_copy()
        _rewrite_both(ledger, lambda recs: recs[0].__setitem__("rationale", "Tampered history"))
        errors = pcr.validate_ledger(ledger)
        self.assertTrue(any("immutable historical record digest mismatch" in e for e in errors), errors)

    def test_historical_record_reattributed_fails_closed(self) -> None:
        ledger = self.make_copy()
        def _reattribute(recs):
            recs[0]["attribution_status"] = "attributable"
            recs[0]["actor"] = "forged-actor"
            recs[0]["work_item_id"] = "AID-2026-552"
        _rewrite_both(ledger, _reattribute)
        errors = pcr.validate_ledger(ledger)
        self.assertTrue(any("must remain attribution_status: unattributable" in e for e in errors), errors)


if __name__ == "__main__":
    unittest.main()
