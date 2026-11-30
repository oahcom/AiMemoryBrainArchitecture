#!/usr/bin/env python3
"""Tests for the work-item bootstrap CLI (no network, no remote writes)."""
from __future__ import annotations

import argparse
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.ci import new_work_item as nwi  # noqa: E402


def args(**overrides) -> argparse.Namespace:
    values = dict(
        work_item_id="AID-2026-900",
        title="Fixture",
        steward="Architecture Governance",
        owner="oahcom",
        domain="security-governance",
        role="work-record",
        repository="oahcom/AiMemoryBrainArchitecture",
        source_branch="test/fixture",
        pull_request=None,
        objective_file=None,
        scope_file=None,
        acceptance_file=None,
        scope_summary="fixture scope",
        risk="R1",
        session_reference_status="NOT_RECORDED",
        session_reference=None,
        session_reference_reason=None,
        implementation_status="NOT_STARTED",
        expires_days=14,
        repo_root=".",
        dry_run=False,
    )
    values.update(overrides)
    return argparse.Namespace(**values)


class ClassificationTests(unittest.TestCase):
    def test_missing_both_names_both(self):
        with self.assertRaises(nwi.Failure) as raised:
            nwi.validate_classification(args(domain=None, role=None))
        self.assertEqual(raised.exception.code, nwi.CLASSIFICATION_REQUIRED)
        self.assertIn("E_CLASSIFICATION_REQUIRED", raised.exception.message)

    def test_missing_domain_is_not_inferred(self):
        with self.assertRaises(nwi.Failure) as raised:
            nwi.validate_classification(args(domain=None))
        self.assertEqual(raised.exception.code, nwi.CLASSIFICATION_REQUIRED)
        self.assertIn("E_DOMAIN_REQUIRED", raised.exception.message)

    def test_missing_role_is_not_inferred(self):
        with self.assertRaises(nwi.Failure) as raised:
            nwi.validate_classification(args(role=None))
        self.assertEqual(raised.exception.code, nwi.CLASSIFICATION_REQUIRED)
        self.assertIn("E_ROLE_REQUIRED", raised.exception.message)

    def test_domain_must_be_in_the_closed_enum(self):
        with self.assertRaises(nwi.Failure) as raised:
            nwi.validate_classification(args(domain="ci"))
        self.assertEqual(raised.exception.code, nwi.CLASSIFICATION_REQUIRED)
        self.assertIn("E_DOMAIN_INVALID", raised.exception.message)

    def test_role_must_be_in_the_closed_enum(self):
        with self.assertRaises(nwi.Failure) as raised:
            nwi.validate_classification(args(role="prompt"))
        self.assertEqual(raised.exception.code, nwi.CLASSIFICATION_REQUIRED)
        self.assertIn("E_ROLE_INVALID", raised.exception.message)


class GenerationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        for name in ("objective.md", "scope.md", "acceptance.md"):
            (self.root / name).write_text("- one criterion\n", encoding="utf-8")
        self.args = args(
            repo_root=str(self.root),
            objective_file="objective.md",
            scope_file="scope.md",
            acceptance_file="acceptance.md",
        )

    def tearDown(self):
        self.temp.cleanup()

    def documents(self) -> dict:
        return nwi.build_documents(
            self.args,
            nwi.document_metadata(
                steward=self.args.steward, domain=self.args.domain, role=self.args.role
            ),
        )

    def test_all_three_files_carry_complete_front_matter(self):
        documents = self.documents()
        for name in ("prompt-v1.md", "session-evidence.md"):
            text = documents[name]
            self.assertTrue(text.startswith("---\n"))
            block = yaml.safe_load(text.split("---", 2)[1])
            metadata = block["document_metadata"]
            self.assertEqual(metadata["domain"], "security-governance")
            self.assertEqual(metadata["role"], "work-record")
            self.assertEqual(metadata["lifecycle"]["approval"]["decision_status"], "Draft")
            self.assertEqual(
                metadata["lifecycle"]["evidence_verification"]["verification_status"],
                "Unverified",
            )
        manifest = yaml.safe_load(documents["manifest.yaml"])
        self.assertEqual(manifest["document_metadata"]["domain"], "security-governance")

    def test_session_and_implementation_enums_are_closed(self):
        manifest = yaml.safe_load(self.documents()["manifest.yaml"])
        self.assertIn(manifest["session_evidence"][0]["session_reference_status"],
                      nwi.SESSION_STATUSES)
        self.assertIn(manifest["implementation"]["status"], nwi.IMPLEMENTATION_STATUSES)

    def test_index_row_names_the_id_and_manifest(self):
        row = self.documents()["__index_row__"]
        self.assertIn("[AID-2026-900](AID-2026-900/manifest.yaml)", row)

    def test_recorded_session_requires_a_real_reference(self):
        broken = argparse.Namespace(**vars(self.args))
        broken.session_reference_status = "RECORDED"
        broken.session_reference = None
        with self.assertRaises(nwi.Failure) as raised:
            nwi.validate_inputs(broken)
        self.assertEqual(raised.exception.code, nwi.INVALID_INPUT)


if __name__ == "__main__":
    unittest.main()
