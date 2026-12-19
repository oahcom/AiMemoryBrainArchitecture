"""Regression tests for normalized issue_refs deduplication in Session Evidence."""

import unittest

from scripts.governance.session_evidence import validate
from tests.session_evidence import support
from tests.session_evidence.support import REPOSITORY


class NormalizedIssueRefsDedupeTests(unittest.TestCase):
    def test_manifest_normalized_duplicate_issue_refs_zero_padded_is_rejected(self):
        entry = support.make_entry(264)
        entry["issue_refs"] = ["#264", "#0264"]
        manifest = support.make_manifest([entry])
        with self.assertRaisesRegex(validate.ValidationError, "duplicate issue_refs"):
            validate.parse_manifest_session_entries(manifest, "manifest.yaml")

    def test_manifest_normalized_duplicate_issue_refs_whitespace_is_rejected(self):
        entry = support.make_entry(264)
        entry["issue_refs"] = ["#264", " #264 "]
        manifest = support.make_manifest([entry])
        with self.assertRaisesRegex(validate.ValidationError, "duplicate issue_refs"):
            validate.parse_manifest_session_entries(manifest, "manifest.yaml")

    def test_manifest_normalized_duplicate_issue_refs_shorthand_and_url_is_rejected(self):
        entry = support.make_entry(264)
        entry["issue_refs"] = [
            "#264",
            validate._canonical_issue_url(264, REPOSITORY),
        ]
        manifest = support.make_manifest([entry])
        with self.assertRaisesRegex(validate.ValidationError, "duplicate issue_refs"):
            validate.parse_manifest_session_entries(
                manifest,
                "manifest.yaml",
                repo=REPOSITORY,
            )

    def test_manifest_normalized_duplicate_issue_refs_url_zero_padded_is_rejected(self):
        entry = support.make_entry(264)
        entry["issue_refs"] = [
            f"https://github.com/{REPOSITORY}/issues/264",
            f"https://github.com/{REPOSITORY}/issues/0264/",
        ]
        manifest = support.make_manifest([entry])
        with self.assertRaisesRegex(validate.ValidationError, "duplicate issue_refs"):
            validate.parse_manifest_session_entries(
                manifest,
                "manifest.yaml",
                repo=REPOSITORY,
            )


    def test_manifest_normalized_duplicate_issue_refs_case_insensitive_repo_url_is_rejected(self):
        entry = support.make_entry(264)
        entry["issue_refs"] = [
            "#264",
            f"https://github.com/{REPOSITORY.upper()}/issues/0264/",
        ]
        manifest = support.make_manifest([entry])
        with self.assertRaisesRegex(validate.ValidationError, "duplicate issue_refs"):
            validate.parse_manifest_session_entries(
                manifest,
                "manifest.yaml",
                repo=REPOSITORY,
            )


    def test_manifest_malformed_four_space_issue_refs_indentation_is_rejected(self):
        entry = support.make_entry(264)
        entry["issue_refs"] = ["#264"]
        raw = support.make_manifest([entry])
        self.assertIn('      - "#264"', raw)
        manifest = raw.replace('      - "#264"', '    - "#264"', 1)
        with self.assertRaisesRegex(validate.ValidationError, "malformed issue_refs entry"):
            validate.parse_manifest_session_entries(manifest, "manifest.yaml")

    def test_manifest_uniform_six_and_eight_space_issue_refs_accepted_and_mixed_rejected(self):
        entry = support.make_entry(264)
        entry["issue_refs"] = ["#264", "#265"]
        raw = support.make_manifest([entry])
        self.assertIn('      - "#264"', raw)
        self.assertIn('      - "#265"', raw)

        # Uniform 6-space indentation is accepted
        entries_six = validate.parse_manifest_session_entries(raw, "manifest.yaml", repo=REPOSITORY)
        self.assertEqual(entries_six[0]["issue_refs"], ["#264", "#265"])

        # Uniform 8-space indentation is accepted
        uniform_eight = raw.replace('      - "', '        - "')
        entries_eight = validate.parse_manifest_session_entries(uniform_eight, "manifest.yaml", repo=REPOSITORY)
        self.assertEqual(entries_eight[0]["issue_refs"], ["#264", "#265"])

        # Mixed 6-space then 8-space indentation in the same block is rejected
        mixed_six_eight = raw.replace('      - "#265"', '        - "#265"', 1)
        with self.assertRaisesRegex(validate.ValidationError, "malformed issue_refs entry"):
            validate.parse_manifest_session_entries(mixed_six_eight, "manifest.yaml", repo=REPOSITORY)

        # Mixed 8-space then 6-space indentation in the same block is rejected
        mixed_eight_six = raw.replace('      - "#264"', '        - "#264"', 1)
        with self.assertRaisesRegex(validate.ValidationError, "malformed issue_refs entry"):
            validate.parse_manifest_session_entries(mixed_eight_six, "manifest.yaml", repo=REPOSITORY)

        # Under-indented (4-space) list item remains rejected
        bad = raw.replace('      - "#264"', '    - "#264"', 1)
        with self.assertRaisesRegex(validate.ValidationError, "malformed issue_refs entry"):
            validate.parse_manifest_session_entries(bad, "manifest.yaml")

        # Direct helper check with established expected_indent
        with self.assertRaisesRegex(validate.ValidationError, "malformed issue_refs entry"):
            validate.classify_issue_refs_block_line('        - "#265"', "manifest.yaml", validate.ValidationError, expected_indent=6)

    def test_manifest_tab_indented_issue_refs_is_rejected(self):
        entry = support.make_entry(264)
        entry["issue_refs"] = ["#264"]
        raw = support.make_manifest([entry])
        self.assertIn('      - "#264"', raw)
        manifest = raw.replace('      - "#264"', '\t- "#264"', 1)
        with self.assertRaisesRegex(validate.ValidationError, "malformed issue_refs entry"):
            validate.parse_manifest_session_entries(manifest, "manifest.yaml")

    def test_manifest_issue_ref_zero_is_rejected(self):
        for bad_ref in ("#0", "#000", f"https://github.com/{REPOSITORY}/issues/0", "not-an-issue"):
            entry = support.make_entry(264)
            entry["issue_refs"] = [bad_ref]
            manifest = support.make_manifest([entry])
            with self.subTest(bad_ref=bad_ref):
                with self.assertRaisesRegex(validate.ValidationError, "invalid issue_refs value"):
                    validate.parse_manifest_session_entries(manifest, "manifest.yaml", repo=REPOSITORY)

    def test_normalise_issue_reference_rejects_zero(self):
        for bad in ("#0", "#00", f"https://github.com/{REPOSITORY}/issues/0"):
            with self.subTest(bad=bad):
                with self.assertRaisesRegex(validate.ValidationError, "Invalid GitHub Issue reference"):
                    validate._normalise_issue_reference(bad, REPOSITORY)

    def test_manifest_cross_repo_distinct_issue_refs_allowed_and_duplicates_rejected(self):
        entry = support.make_entry(264)
        entry["issue_refs"] = [
            "#264",
            "https://github.com/other-org/other-repo/issues/264",
        ]
        manifest = support.make_manifest([entry])
        entries = validate.parse_manifest_session_entries(manifest, "manifest.yaml", repo=REPOSITORY)
        self.assertEqual(len(entries[0]["issue_refs"]), 2)

        entry_dup = support.make_entry(264)
        entry_dup["issue_refs"] = [
            "https://github.com/other-org/other-repo/issues/264",
            "https://github.com/OTHER-ORG/OTHER-REPO/issues/0264/",
        ]
        manifest_dup = support.make_manifest([entry_dup])
        with self.assertRaisesRegex(validate.ValidationError, "duplicate issue_refs"):
            validate.parse_manifest_session_entries(manifest_dup, "manifest.yaml", repo=REPOSITORY)

if __name__ == "__main__":
    unittest.main()
