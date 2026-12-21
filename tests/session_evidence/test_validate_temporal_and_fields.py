"""Temporal declaration boundary and markdown field extraction tests."""

import contextlib
import hashlib
import io
import os
import re
import tempfile
import unittest
from datetime import timedelta
from unittest import mock

from scripts.governance.session_evidence import validate
from tests.session_evidence import support
from tests.session_evidence.support import (
    EFFECTIVE_AT,
    EVIDENCE_A,
    EVIDENCE_B,
    EVIDENCE_TEXT_A,
    HEAD_SHA,
    ISSUE_BODY_NO,
    ISSUE_BODY_UNDECLARED,
    ISSUE_BODY_YES,
    MANIFEST,
    PROMPT_A,
    PROMPT_B,
    PROMPT_BYTES_A,
    PROMPT_BYTES_B,
    REPOSITORY,
    issue_url,
    make_blob,
    make_entry,
    make_manifest,
    make_pr_body,
    make_valid_world,
)

REPO_ROOT = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)
WORKFLOW_PATH = os.path.join(
    REPO_ROOT, ".github", "workflows", "session-evidence.yml"
)

# The production policy boundary. Nothing in this suite read the workflow's
# value before #1063, so rewriting it to 1999-01-01T00:00:00Z left the whole
# suite green while the gate silently started demanding evidence from PRs
# opened decades earlier.
PINNED_EFFECTIVE_AT = "2026-12-01T00:00:00Z"

# Regex over raw text, like scripts/check_session_evidence_workflow_shape.py:
# no YAML parser is installable in this tree, and none is added here (#1063 AC4).
EFFECTIVE_TIME_KEY_RE = re.compile(
    r"^\s*AI_SESSION_EVIDENCE_EFFECTIVE_AT_UTC:\s*"
    r"\"(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z)\"\s*$",
    re.MULTILINE,
)


def read_production_effective_time():
    """The workflow's AI_SESSION_EVIDENCE_EFFECTIVE_AT_UTC, as written."""
    with open(WORKFLOW_PATH, encoding="utf-8") as handle:
        found = EFFECTIVE_TIME_KEY_RE.findall(handle.read())
    if len(found) != 1:
        raise AssertionError(
            f"expected exactly one AI_SESSION_EVIDENCE_EFFECTIVE_AT_UTC in "
            f"{WORKFLOW_PATH}, found {len(found)}"
        )
    return found[0]


class TemporalDeclarationTests(unittest.TestCase):
    def test_new_pr_fails_closed_when_user_content_edit_is_after_cross_reference(
        self,
    ):
        reference_at = "2026-12-02T10:00:00Z"
        edited_at = "2026-12-02T10:05:00Z"

        timeline = {
            "items": [
                {
                    "event": "cross-referenced",
                    "created_at": reference_at,
                    "source": {
                        "issue": {
                            "number": 101,
                            "pull_request": {
                                "url": (
                                    "https://api.github.com/repos/"
                                    f"{REPOSITORY}/pulls/101"
                                )
                            },
                        }
                    },
                }
            ]
        }

        graphql_data = {
            "repository": {
                "issue": {
                    "userContentEdits": {
                        "totalCount": 1,
                        "nodes": [
                            {
                                "editedAt": edited_at,
                            }
                        ],
                        "pageInfo": {
                            "hasNextPage": False,
                            "endCursor": None,
                        },
                    }
                }
            }
        }

        def fake_api(path):
            expected = (
                f"/repos/{REPOSITORY}/issues/101/timeline?per_page=100"
            )
            if path == expected:
                return timeline
            raise AssertionError(f"Unexpected REST endpoint: {path}")

        with (
            mock.patch.object(validate, "gh_api", side_effect=fake_api),
            mock.patch.object(
                validate,
                "gh_graphql",
                return_value=graphql_data,
            ),
        ):
            resolved_reference, post_reference_edit = (
                validate._load_issue_temporal_metadata(
                    REPOSITORY,
                    101,
                    101,
                )
            )

        self.assertEqual(
            resolved_reference,
            validate._parse_api_timestamp(
                reference_at,
                "reference_at",
            ),
        )
        self.assertEqual(
            post_reference_edit,
            validate._parse_api_timestamp(
                edited_at,
                "edited_at",
            ),
        )

        issue = validate.IssueRecord(
            number=101,
            url=f"https://github.com/{REPOSITORY}/issues/101",
            created_at=validate.parse_utc_timestamp(
                "2026-01-01T00:00:00Z"
            ),
            body=ISSUE_BODY_YES,
            is_historical=True,
            reference_at=resolved_reference,
            post_reference_edit_at=post_reference_edit,
            temporal_check_complete=True,
            temporal_check_source=(
                "github_timeline_and_graphql_user_content_edits"
            ),
        )

        context = validate.ValidationContext(
            repo=REPOSITORY,
            pr_number=101,
            pr={
                "number": 101,
                "created_at": "2026-12-02T09:00:00Z",
            },
            body="",
            head_sha="a" * 40,
            tree=[],
            tree_by_path={},
            effective_at=validate.parse_utc_timestamp(
                "2026-12-01T00:00:00Z"
            ),
            issues={101: issue},
            pr_created_at=validate.parse_utc_timestamp(
                "2026-12-02T09:00:00Z"
            ),
        )

        with self.assertRaises(
            validate.IncompleteValidationError
        ) as caught:
            validate.check_03_issue_policy_declarations(
                context,
                {
                    101: ("YES", [EVIDENCE_A]),
                },
            )

        message = str(caught.exception)
        self.assertIn("cannot be established", message)
        self.assertIn("PR=#101", message)
        self.assertIn("reference_at=", message)
        self.assertIn("edited_at=", message)
        self.assertIn(
            "github_timeline_and_graphql_user_content_edits",
            message,
        )

    def test_new_pr_accepts_current_issue_body_when_all_edits_precede_reference(
        self,
    ):
        reference_at = "2026-12-02T10:00:00Z"
        edited_at = "2026-12-02T09:00:00Z"

        timeline = {
            "items": [
                {
                    "event": "cross-referenced",
                    "created_at": reference_at,
                    "source": {
                        "issue": {
                            "number": 101,
                            "pull_request": {
                                "url": (
                                    "https://api.github.com/repos/"
                                    f"{REPOSITORY}/pulls/101"
                                )
                            },
                        }
                    },
                }
            ]
        }

        graphql_data = {
            "repository": {
                "issue": {
                    "userContentEdits": {
                        "totalCount": 1,
                        "nodes": [
                            {
                                "editedAt": edited_at,
                            }
                        ],
                        "pageInfo": {
                            "hasNextPage": False,
                            "endCursor": None,
                        },
                    }
                }
            }
        }

        def fake_api(path):
            expected = (
                f"/repos/{REPOSITORY}/issues/101/timeline?per_page=100"
            )
            if path == expected:
                return timeline
            raise AssertionError(f"Unexpected REST endpoint: {path}")

        with (
            mock.patch.object(validate, "gh_api", side_effect=fake_api),
            mock.patch.object(
                validate,
                "gh_graphql",
                return_value=graphql_data,
            ),
        ):
            resolved_reference, post_reference_edit = (
                validate._load_issue_temporal_metadata(
                    REPOSITORY,
                    101,
                    101,
                )
            )

        self.assertIsNone(post_reference_edit)

        issue = validate.IssueRecord(
            number=101,
            url=f"https://github.com/{REPOSITORY}/issues/101",
            created_at=validate.parse_utc_timestamp(
                "2026-01-01T00:00:00Z"
            ),
            body=ISSUE_BODY_YES,
            is_historical=True,
            reference_at=resolved_reference,
            post_reference_edit_at=None,
            temporal_check_complete=True,
            temporal_check_source=(
                "github_timeline_and_graphql_user_content_edits"
            ),
        )

        context = validate.ValidationContext(
            repo=REPOSITORY,
            pr_number=101,
            pr={
                "number": 101,
                "created_at": "2026-12-02T09:00:00Z",
            },
            body="",
            head_sha="a" * 40,
            tree=[],
            tree_by_path={},
            effective_at=validate.parse_utc_timestamp(
                "2026-12-01T00:00:00Z"
            ),
            issues={101: issue},
            pr_created_at=validate.parse_utc_timestamp(
                "2026-12-02T09:00:00Z"
            ),
        )

        self.assertIsNone(issue.post_reference_edit_at)

        validate.check_03_issue_policy_declarations(
            context,
            {
                101: ("YES", [EVIDENCE_A]),
            },
        )

    def test_pre_policy_pr_keeps_legacy_issue_declaration_path(self):
        issue = validate.IssueRecord(
            number=101,
            url=f"https://github.com/{REPOSITORY}/issues/101",
            created_at=validate.parse_utc_timestamp(
                "2025-01-01T00:00:00Z"
            ),
            body=ISSUE_BODY_UNDECLARED,
            is_historical=True,
        )

        context = validate.ValidationContext(
            repo=REPOSITORY,
            pr_number=101,
            pr={
                "number": 101,
                "created_at": "2025-11-30T00:00:00Z",
            },
            body="",
            head_sha="a" * 40,
            tree=[],
            tree_by_path={},
            effective_at=validate.parse_utc_timestamp(
                "2026-12-01T00:00:00Z"
            ),
            issues={101: issue},
            pr_created_at=validate.parse_utc_timestamp(
                "2025-11-30T00:00:00Z"
            ),
        )

        with mock.patch.object(
            validate,
            "_load_issue_temporal_metadata",
            side_effect=AssertionError(
                "pre-policy PR must not request new temporal metadata"
            ),
        ):
            validate.check_03_issue_policy_declarations(
                context,
                {
                    101: ("LEGACY_UNDECLARED", []),
                },
            )

    def test_user_content_edits_pagination_count_mismatch_fails_closed(self):
        graphql_data = {
            "repository": {
                "issue": {
                    "userContentEdits": {
                        "totalCount": 2,
                        "nodes": [
                            {
                                "editedAt": "2026-12-02T09:00:00Z",
                            }
                        ],
                        "pageInfo": {
                            "hasNextPage": False,
                            "endCursor": None,
                        },
                    }
                }
            }
        }

        with mock.patch.object(
            validate,
            "gh_graphql",
            return_value=graphql_data,
        ):
            with self.assertRaises(
                validate.IncompleteValidationError
            ) as caught:
                validate._issue_user_content_edit_times(
                    REPOSITORY,
                    101,
                )

        self.assertIn("incomplete", str(caught.exception))
        self.assertIn("expected 2", str(caught.exception))
        self.assertIn("received 1", str(caught.exception))

    def test_graphql_user_content_edits_error_fails_closed(self):
        with mock.patch.object(
            validate,
            "gh_graphql",
            side_effect=validate.IncompleteValidationError(
                "GitHub GraphQL query failed: Resource not accessible"
            ),
        ):
            with self.assertRaises(
                validate.IncompleteValidationError
            ) as caught:
                validate._issue_user_content_edit_times(
                    REPOSITORY,
                    101,
                )

        self.assertIn(
            "Resource not accessible",
            str(caught.exception),
        )


class ProductionEffectiveTimeBoundaryTests(unittest.TestCase):
    def test_workflow_effective_time_matches_the_pinned_policy_boundary(self):
        found = read_production_effective_time()
        self.assertEqual(
            found,
            PINNED_EFFECTIVE_AT,
            msg=(
                "AI_SESSION_EVIDENCE_EFFECTIVE_AT_UTC is "
                f"{found!r}, not the pinned {PINNED_EFFECTIVE_AT!r}. That "
                "literal decides which PRs must declare and the wording of "
                "the exemption notice, so moving it inverts the verdict for a "
                "whole class of PRs and fails in the silent-pass direction "
                "(#1063)"
            ),
        )
        # A literal the validator cannot parse would fail the gate closed on
        # every PR, so pin the shape too.
        validate.parse_utc_timestamp(found)

    def test_silent_pr_fails_on_both_sides_of_the_production_effective_time(
        self,
    ):
        # Worlds are anchored on the pinned boundary, not on whatever the
        # workflow currently says. Before the fail-open hole was closed the
        # day-before world was exempt; it is not any more, because the
        # declaration is required unconditionally. What the literal still
        # decides is the Issue-side historical status, so the test keeps
        # pinning the boundary while asserting the new verdict.
        boundary = validate.parse_utc_timestamp(PINNED_EFFECTIVE_AT)
        before = (boundary - timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
        after = (boundary + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
        undeclared_pr = "## Related issue(s)\n\n#101\n"

        def run_at(stamp):
            world = make_valid_world(
                issue_created=stamp,
                pr_created=stamp,
                issue_body=ISSUE_BODY_UNDECLARED,
                pr_body=undeclared_pr,
            )
            for name, value in (
                ("gh_api", world["api"]),
                ("gh_tree", world["tree"]),
                ("gh_blob_text", world["blob_text"]),
            ):
                patcher = mock.patch.object(validate, name, value)
                patcher.start()
                self.addCleanup(patcher.stop)
            output = io.StringIO()
            with mock.patch.dict(
                os.environ,
                {
                    "AI_SESSION_EVIDENCE_EFFECTIVE_AT_UTC":
                        read_production_effective_time(),
                    "GITHUB_REPOSITORY": REPOSITORY,
                    "PR_NUMBER": "101",
                    "GITHUB_TOKEN": "offline-test-token",
                },
            ), contextlib.redirect_stdout(output):
                result = validate.main([])
            return result, output.getvalue()

        result, output = run_at(before)
        self.assertEqual(
            result,
            1,
            msg=(
                f"a silent PR opened {before} must now fail: the declaration "
                "is required on both sides of the boundary; verdict was "
                f"{output.strip()!r}"
            ),
        )
        self.assertIn("PR: missing AI-assisted work declaration", output)
        self.assertNotIn("NOT_APPLICABLE", output)

        result, output = run_at(after)
        self.assertNotEqual(
            result,
            0,
            msg=(
                f"a PR opened {after} is after the effective time and must "
                "declare, but AI_SESSION_EVIDENCE_EFFECTIVE_AT_UTC is "
                f"{read_production_effective_time()!r} (pinned to "
                f"{PINNED_EFFECTIVE_AT!r})"
            ),
        )
class ReferenceLineNormalizationOrderTests(unittest.TestCase):
    def test_inline_backticks_bullet_backticks_and_bare_bullet_match(self):
        path = support.EVIDENCE_A
        values = (
            f"`{path}`",
            f"- `{path}`",
            f"- {path}",
        )

        for value in values:
            with self.subTest(value=value):
                self.assertEqual(
                    validate._parse_reference_lines(value, "test"),
                    [path],
                )

    def test_na_single_line_still_returns_empty_list(self):
        self.assertEqual(
            validate._parse_reference_lines("N/A", "test"),
            [],
        )
        self.assertEqual(
            validate._parse_reference_lines("- `N/A`", "test"),
            [],
        )

    def test_na_cannot_be_combined_with_a_path(self):
        with self.assertRaisesRegex(
            validate.ValidationError,
            "N/A cannot be combined with evidence paths",
        ):
            validate._parse_reference_lines(
                f"N/A\n- `{support.EVIDENCE_A}`",
                "test",
            )

    def test_empty_input_still_reports_no_evidence_references(self):
        with self.assertRaisesRegex(
            validate.ValidationError,
            "no evidence references",
        ):
            validate._parse_reference_lines(" \n", "test")
class ExtractFieldMarkdownCodeTests(unittest.TestCase):
    def test_fenced_issue_example_is_not_a_field_declaration(self):
        bodies = (
            "```text\n"
            "Session evidence reference(s):\n"
            f"{support.EVIDENCE_A}\n"
            "```\n",
            "~~~markdown\n"
            "Session evidence reference(s):\n"
            f"{support.EVIDENCE_A}\n"
            "~~~\n",
        )

        for body in bodies:
            with self.subTest(body=body):
                self.assertIsNone(
                    validate._extract_field(
                        body,
                        "Session evidence reference(s)",
                    )
                )

    def test_field_immediately_after_fence_is_still_recognised(self):
        body = (
            "```text\n"
            "Session evidence reference(s):\n"
            "example-only\n"
            "```\n"
            "Session evidence reference(s): "
            f"{support.EVIDENCE_A}\n"
        )

        self.assertEqual(
            validate._extract_field(
                body,
                "Session evidence reference(s)",
            ),
            support.EVIDENCE_A,
        )

    def test_inline_code_label_is_not_a_field_declaration(self):
        body = (
            "The example label is "
            "`Session evidence reference(s):` "
            "and is not a declaration.\n"
        )

        self.assertIsNone(
            validate._extract_field(
                body,
                "Session evidence reference(s)",
            )
        )

    def test_unclosed_fence_does_not_hide_prior_declaration(self):
        body = (
            "Session evidence reference(s): "
            f"{support.EVIDENCE_A}\n"
            "\n"
            "```text\n"
            "Session evidence reference(s):\n"
            "example-only"
        )

        self.assertEqual(
            validate._extract_field(
                body,
                "Session evidence reference(s)",
            ),
            support.EVIDENCE_A,
        )

    def test_unclosed_fence_hides_declarations_after_its_opening(self):
        body = (
            "```text\n"
            "example-only\n"
            "Session evidence reference(s):\n"
            f"{support.EVIDENCE_A}\n"
        )

        self.assertIsNone(
            validate._extract_field(
                body,
                "Session evidence reference(s)",
            )
        )
