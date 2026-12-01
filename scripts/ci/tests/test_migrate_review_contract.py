from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import check_repository_hygiene as hygiene
import migrate_review_contract as migration


COMPLIANT = """\
review:
  required: true
  status: PENDING
  implementation_identity: NOT_AVAILABLE
  reviewer_identity: NOT_ASSIGNED
  evidence_refs: []
  blocker_reason: null
  exception_ref: null
  reviewed_base_sha: null
  reviewed_head_sha: null
"""


class ReviewContractMigrationTests(unittest.TestCase):
    def test_canonical_node_is_compliant(self):
        self.assertEqual(
            hygiene._review_violation_codes(COMPLIANT),
            frozenset(),
        )

    def test_migration_preserves_multiline_note(self):
        original = """\
work_item_id: AID-2026-349
review:
  status: NOT_ASSIGNED
  note: >-
    Independent review has not been assigned or recorded.
    No independent reviewer approval is claimed.
acceptance:
  status: NOT_ASSIGNED
"""

        migrated = migration.migrate_text(original)

        self.assertEqual(
            hygiene._review_violation_codes(migrated),
            frozenset(),
        )

        self.assertIn(
            "#   note: >-",
            migrated,
        )
        self.assertIn(
            "#     Independent review has not been assigned or recorded.",
            migrated,
        )
        self.assertIn(
            "#     No independent reviewer approval is claimed.",
            migrated,
        )
        self.assertIn("status: PENDING", migrated)

    def test_migration_preserves_unknown_keys_and_findings_list(self):
        original = """\
work_item_id: AID-2026-331
review:
  status: NOT_STARTED
  report_ref: ""
  findings: []
  unknown_field: historical-value
implementation:
  status: NOT_STARTED
"""

        migrated = migration.migrate_text(original)

        self.assertEqual(
            hygiene._review_violation_codes(migrated),
            frozenset(),
        )

        self.assertIn("#   report_ref: ", migrated)
        self.assertIn("#   findings: []", migrated)
        self.assertIn(
            "#   unknown_field: historical-value",
            migrated,
        )

    def test_bare_scalar_is_preserved_as_comment(self):
        original = """\
work_item_id: AID-2026-381
review: PENDING
implementation:
  status: NOT_STARTED
"""

        migrated = migration.migrate_text(original)

        self.assertEqual(
            hygiene._review_violation_codes(migrated),
            frozenset(),
        )
        self.assertIn("# review: PENDING", migrated)

    def test_missing_node_is_added(self):
        original = """\
work_item_id: AID-2026-328
implementation:
  status: NOT_STARTED
"""

        migrated = migration.migrate_text(original)

        self.assertEqual(
            hygiene._review_violation_codes(migrated),
            frozenset(),
        )
        self.assertIn(COMPLIANT, migrated)

    def test_migration_is_idempotent(self):
        original = """\
work_item_id: AID-2026-349
review:
  status: NOT_ASSIGNED
  note: >-
    Historical text.
implementation:
  status: NOT_STARTED
"""

        once = migration.migrate_text(original)
        twice = migration.migrate_text(once)

        self.assertEqual(once, twice)

    def test_compliant_manifest_is_byte_identical(self):
        original = (
            "work_item_id: AID-2026-444\n"
            + COMPLIANT
            + "implementation:\n"
            + "  status: NOT_STARTED\n"
        )

        self.assertEqual(
            hygiene._review_violation_codes(original),
            frozenset(),
        )

        self.assertEqual(migration.migrate_text(original), original)

    def test_missing_final_newline_is_normalised(self):
        original = """\
work_item_id: AID-2026-287
review:
  status: NOT_ASSIGNED"""

        migrated = migration.migrate_text(original)

        self.assertTrue(migrated.endswith("\n"))
        self.assertFalse(migrated.endswith("\n\n"))
        self.assertEqual(
            hygiene._review_violation_codes(migrated),
            frozenset(),
        )

    def test_multiple_review_declarations_refuse(self):
        original = """\
work_item_id: AID-2026-444
review:
  status: PENDING
review:
  status: PENDING
"""

        with self.assertRaises(migration.MigrationRefused):
            migration.migrate_text(original)

    def test_repository_work_item_tree_has_no_remaining_findings(self):
        root = migration.WORK_ITEMS

        if not root.is_dir():
            self.skipTest("repository work-item tree unavailable")

        baseline = (
            migration.ROOT / hygiene.REVIEW_BASELINE_PATH
        )

        outstanding = [
            line
            for line in baseline.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.lstrip().startswith("#")
        ]

        if outstanding:
            # This is the end-state assertion of the migration itself, not of the
            # tool: the frozen baseline still carries identities main has not
            # cleared. It starts asserting the moment the migration batch that
            # empties the baseline lands.
            self.skipTest(
                "frozen baseline still holds "
                f"{len(outstanding)} identities; repository is not migrated yet"
            )

        paths = sorted(root.glob("AID-*/manifest.yaml"))

        self.assertTrue(paths)

        remaining = {}

        for path in paths:
            text = path.read_text(encoding="utf-8")
            codes = hygiene._review_violation_codes(text)

            if codes:
                remaining[path.relative_to(migration.ROOT).as_posix()] = (
                    sorted(codes)
                )

        self.assertEqual(remaining, {})

    def test_measured_repository_has_no_duplicate_review_declarations(self):
        root = migration.WORK_ITEMS

        if not root.is_dir():
            self.skipTest("repository work-item tree unavailable")

        for path in sorted(root.glob("AID-*/manifest.yaml")):
            lines = path.read_text(encoding="utf-8").splitlines()
            declarations = migration._review_line_indices(lines)

            self.assertLessEqual(
                len(declarations),
                1,
                str(path),
            )


if __name__ == "__main__":
    unittest.main()
