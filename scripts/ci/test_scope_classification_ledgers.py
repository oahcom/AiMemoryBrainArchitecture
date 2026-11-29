#!/usr/bin/env python3
"""Text-contract tests for the independent #1350 classification ledgers."""

from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[2]

NO_SCOPE_PATH = ROOT / "scripts/ci/ledgers/no-scope.txt"
UNVERIFIABLE_PATH = ROOT / "scripts/ci/ledgers/unverifiable.txt"

NO_SCOPE_FIELDS = {
    "record_id", "manifest_path", "work_item_id", "object_identity",
    "scope_boundary", "classification_basis", "evidence_ref",
    "evidence_detail", "accountable_owner", "disposition_status",
    "recorded_at", "review_condition", "review_evidence_ref",
}

UNVERIFIABLE_FIELDS = {
    "record_id", "manifest_path", "work_item_id", "object_identity",
    "verification_requirement", "unverifiable_reason", "evidence_ref",
    "evidence_detail", "accountable_owner", "disposition_status",
    "recorded_at", "recheck_condition", "recheck_procedure",
    "recheck_evidence_ref",
}


def read_ledger(path):
    if path.is_symlink() or not path.is_file():
        raise AssertionError(f"invalid ledger file: {path}")
    return path.read_text(encoding="utf-8")


def markdown_table_fields(content):
    # A ledger contains two tables whose first cell is record_id: the
    # field-definition table and the records table. The records header is
    # the widest one, so take the longest match rather than the first.
    headers = [
        [field.strip() for field in line.strip("|").split("|")]
        for line in content.splitlines()
        if line.startswith("| record_id |")
    ]
    return max(headers, key=len) if headers else []


def record_rows(content):
    rows = []
    in_records = False

    for line in content.splitlines():
        if line.strip() == "## Records":
            in_records = True
            continue

        if not in_records or not line.startswith("|"):
            continue

        cells = [cell.strip() for cell in line.strip("|").split("|")]

        if not cells or cells[0] == "record_id":
            continue

        if all(re.fullmatch(r":?-{3,}:?", c) for c in cells):
            continue

        rows.append(cells)

    return rows


class ScopeClassificationLedgerTests(unittest.TestCase):

    def setUp(self):
        self.no_scope = read_ledger(NO_SCOPE_PATH)
        self.unverifiable = read_ledger(UNVERIFIABLE_PATH)

    def test_both_independent_ledgers_exist(self):
        self.assertTrue(NO_SCOPE_PATH.is_file())
        self.assertTrue(UNVERIFIABLE_PATH.is_file())
        self.assertNotEqual(NO_SCOPE_PATH, UNVERIFIABLE_PATH)

    def test_no_scope_header_contains_all_required_fields(self):
        self.assertTrue(
            NO_SCOPE_FIELDS.issubset(set(markdown_table_fields(self.no_scope)))
        )

    def test_unverifiable_header_contains_all_required_fields(self):
        self.assertTrue(
            UNVERIFIABLE_FIELDS.issubset(
                set(markdown_table_fields(self.unverifiable))
            )
        )

    def test_no_scope_entries_cannot_be_unverifiable(self):
        for row in record_rows(self.no_scope):
            self.assertEqual(len(row), len(markdown_table_fields(self.no_scope)))
            self.assertNotIn("UNVERIFIABLE", row)

    def test_unverifiable_entries_cannot_be_no_scope(self):
        for row in record_rows(self.unverifiable):
            self.assertEqual(
                len(row), len(markdown_table_fields(self.unverifiable))
            )
            self.assertNotIn("NO_SCOPE", row)

    def test_no_scope_entries_cannot_be_counted_as_verified(self):
        fields = markdown_table_fields(self.no_scope)
        status_index = fields.index("disposition_status")

        for row in record_rows(self.no_scope):
            self.assertNotEqual(row[status_index], "VERIFIED")

        self.assertIn(
            "An entry must never be counted as VERIFIED",
            self.no_scope,
        )

    def test_classification_definitions_remain_independent(self):
        self.assertIn("NO_SCOPE is a scope classification", self.no_scope)
        self.assertIn(
            "UNVERIFIABLE is an evidence-verification state",
            self.unverifiable,
        )

    def test_no_scope_has_object_specific_review_requirements(self):
        for field in (
            "scope_boundary",
            "classification_basis",
            "evidence_ref",
            "accountable_owner",
            "review_condition",
        ):
            self.assertIn(field, self.no_scope)

    def test_unverifiable_has_object_specific_recheck_requirements(self):
        for field in (
            "unverifiable_reason",
            "evidence_ref",
            "accountable_owner",
            "recheck_condition",
            "recheck_procedure",
            "recheck_evidence_ref",
        ):
            self.assertIn(field, self.unverifiable)

    def test_empty_initial_ledgers_are_explicitly_declared(self):
        self.assertIn("No individual NO_SCOPE records", self.no_scope)
        self.assertIn(
            "No individual UNVERIFIABLE records",
            self.unverifiable,
        )
        self.assertEqual(record_rows(self.no_scope), [])
        self.assertEqual(record_rows(self.unverifiable), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
