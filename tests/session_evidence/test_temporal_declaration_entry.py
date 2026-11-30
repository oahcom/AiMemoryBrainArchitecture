"""Real-entry coverage for Session Evidence temporal declaration policy."""

import contextlib
import io
import os
import unittest
from unittest import mock

from scripts.governance.session_evidence import validate
from tests.session_evidence import support


EFFECTIVE_AT = "2026-12-01T00:00:00Z"


class TemporalDeclarationEntryTests(unittest.TestCase):
    def run_world(
        self,
        pr_created,
        *,
        omit_timeline=False,
        **world_args,
    ):
        with mock.patch.object(support, "EFFECTIVE_AT", EFFECTIVE_AT):
            world = support.make_valid_world(
                pr_created=pr_created,
                **world_args,
            )

        api = world["api"]
        if omit_timeline:
            original_api = api

            def api(path):
                if path == (
                    f"/repos/{support.REPOSITORY}/issues/101/timeline"
                    "?per_page=100"
                ):
                    return {"items": []}
                return original_api(path)

        output = io.StringIO()
        errors = io.StringIO()
        environment = {
            "AI_SESSION_EVIDENCE_EFFECTIVE_AT_UTC": EFFECTIVE_AT,
            "GITHUB_TOKEN": "offline-test-token",
            "GITHUB_REPOSITORY": support.REPOSITORY,
            "PR_NUMBER": "101",
        }

        with (
            mock.patch.dict(os.environ, environment, clear=False),
            mock.patch.object(validate, "gh_api", side_effect=api),
            mock.patch.object(
                validate, "gh_graphql", side_effect=world["graphql"]
            ),
            mock.patch.object(
                validate, "gh_tree", side_effect=world["tree"]
            ),
            mock.patch.object(
                validate, "gh_blob_text", side_effect=world["blob_text"]
            ),
            contextlib.redirect_stdout(output),
            contextlib.redirect_stderr(errors),
        ):
            os.environ.pop("GITHUB_STEP_SUMMARY", None)
            exit_code = validate.main([])

        return exit_code, output.getvalue(), errors.getvalue()

    def test_pre_cutoff_yes_with_legacy_mapping_preserves_issue_1641_exemption(
        self,
    ):
        body = support.make_pr_body(
            number=101,
            status="YES",
            refs=[support.EVIDENCE_A],
            issue_status="LEGACY_UNDECLARED",
            issue_refs=[],
        )
        exit_code, stdout, stderr = self.run_world(
            "2026-11-30T23:59:59Z",
            issue_created="2020-01-01T00:00:00Z",
            issue_body=support.ISSUE_BODY_YES,
            pr_body=body,
        )

        self.assertEqual(exit_code, 0, stdout + stderr)
        self.assertIn("AI-SESSION-EVIDENCE: PRESENT", stdout)

    def test_pre_cutoff_no_declaration_rejects_yes_mapping(self):
        body = support.make_pr_body(
            number=101,
            status="YES",
            refs=[support.EVIDENCE_A],
            issue_status="YES",
            issue_refs=[support.EVIDENCE_A],
        )
        exit_code, stdout, stderr = self.run_world(
            "2026-11-30T23:59:59Z",
            issue_created="2020-01-01T00:00:00Z",
            issue_body=support.ISSUE_BODY_NO,
            pr_body=body,
        )

        self.assertNotEqual(exit_code, 0, stdout + stderr)
        self.assertIn("mapping status differs", stdout + stderr)

    def test_cutoff_boundary_pr_fails_when_issue_is_edited_after_reference(
        self,
    ):
        exit_code, stdout, stderr = self.run_world(
            "2026-12-01T00:00:00Z",
            issue_created="2020-01-01T00:00:00Z",
            issue_body=support.ISSUE_BODY_YES,
            pr_reference_at="2026-12-01T00:00:02Z",
            issue_edits=["2026-12-01T00:00:03Z"],
        )

        self.assertNotEqual(exit_code, 0, stdout + stderr)
        self.assertIn("cannot be established", stdout + stderr)

    def test_post_cutoff_pr_fails_closed_when_temporal_reference_is_missing(
        self,
    ):
        exit_code, stdout, stderr = self.run_world(
            "2026-12-01T00:00:01Z",
            omit_timeline=True,
            issue_created="2020-01-01T00:00:00Z",
            issue_body=support.ISSUE_BODY_YES,
        )

        self.assertNotEqual(exit_code, 0, stdout + stderr)
        self.assertTrue(
            "cross-reference" in (stdout + stderr).lower()
            or "reference" in (stdout + stderr).lower(),
            stdout + stderr,
        )

    def test_post_cutoff_pr_accepts_declaration_when_all_edits_precede_reference(
        self,
    ):
        exit_code, stdout, stderr = self.run_world(
            "2026-12-01T00:00:01Z",
            issue_created="2020-01-01T00:00:00Z",
            issue_body=support.ISSUE_BODY_YES,
            pr_reference_at="2026-12-01T00:00:03Z",
            issue_edits=["2026-12-01T00:00:02Z"],
        )

        self.assertEqual(exit_code, 0, stdout + stderr)
        self.assertIn("AI-SESSION-EVIDENCE: PRESENT", stdout)


if __name__ == "__main__":
    unittest.main()
