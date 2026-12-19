#!/usr/bin/env python3
"""Tests for exact-path schema admission rules in hygiene_schema_rules."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ci.check_repository_hygiene import is_allowed_new_path


class HygieneSchemaRulesTests(unittest.TestCase):
    def test_admitted_exact_schema_paths(self):
        for path in (
            "01-system-architecture/schemas/brain-bench-manifest.schema.json",
            "00-governance/schemas/verification-evidence-envelope.schema.yaml",
            "00-governance/schemas/aimba-release-approval.schema.json",
            "00-governance/schemas/aimba-review-evidence.schema.json",
        ):
            with self.subTest(path=path):
                self.assertTrue(is_allowed_new_path(path))

    def test_unapproved_aimba_sibling_schema_is_rejected(self):
        for path in (
            "01-system-architecture/schemas/brain-bench-manifest-v2.schema.json",
            "00-governance/schemas/verification-evidence-envelope-v2.schema.yaml",
            "00-governance/schemas/aimba-release-approval-v2.schema.json",
            "00-governance/schemas/aimba-review-evidence-extra.schema.json",
        ):
            with self.subTest(path=path):
                self.assertFalse(is_allowed_new_path(path))


if __name__ == "__main__":
    unittest.main()
