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


if __name__ == "__main__":
    unittest.main()
