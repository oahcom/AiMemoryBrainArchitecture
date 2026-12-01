"""Quota errors must be INCOMPLETE, never a fabricated MISSING finding.

The Session Evidence gate read Issue timelines and pull requests over REST.
When the REST budget was exhausted GitHub answered 403 "API rate limit
exceeded", the validator caught IncompleteValidationError through its
ValidationError base class, and printed ``MISSING: ...`` plus the MISSING
verdict. Authors of correct pull requests were then told a concrete evidence
item was absent and spent more quota editing bodies that were already right.

These tests pin the two halves of the fix:

* the verdict mapping: an incomplete read is INCOMPLETE (exit 2) and names
  the rate limit, and it never prints a MISSING line;
* the read path: REST first, GraphQL fallback, which spends a separate quota.

Mapping a quota rejection to PASS (returning 0 without judging) fails
test_quota_rejection_is_incomplete_and_never_missing.
"""

import contextlib
import io
import json
import os
import tempfile
import unittest
import urllib.error
from unittest import mock

from scripts.governance.session_evidence import validate
from tests.session_evidence.support import (
    EFFECTIVE_AT,
    ISSUE_BODY_UNDECLARED,
    REPOSITORY,
    make_valid_world,
)

PR_NUMBER = 101
TIMELINE_PATH = (
    f"/repos/{REPOSITORY}/issues/{PR_NUMBER}/timeline?per_page=100"
)
PULL_PATH = f"/repos/{REPOSITORY}/pulls/{PR_NUMBER}"
REFERENCE_AT = "2030-01-01T00:00:00Z"
RATE_LIMIT_BODY = (
    '{"message":"API rate limit exceeded for user ID 81014746.",'
    '"documentation_url":"https://docs.github.com/rest/overview/'
    'resources/rate-limiting-for-the-rest-api"}'
)


def rate_limit_error(path, status=403):
    return validate.IncompleteValidationError(
        f"GitHub API rate limit: endpoint={path}; HTTP {status}; "
        f"attempt 4/4; retryable; RuntimeError: {RATE_LIMIT_BODY}"
    )


def rest_timeline_payload():
    return {
        "items": [
            {
                "event": "cross-referenced",
                "created_at": REFERENCE_AT,
                "source": {
                    "issue": {
                        "number": PR_NUMBER,
                        "pull_request": {"url": PULL_PATH},
                    }
                },
            }
        ]
    }


def graphql_timeline_payload(created_at=REFERENCE_AT, after_page=None):
    nodes = [
        {
            "__typename": "CrossReferencedEvent",
            "createdAt": created_at,
            "source": {"__typename": "PullRequest", "number": PR_NUMBER},
        }
    ]
    return {
        "repository": {
            "issue": {
                "timelineItems": {
                    "nodes": nodes,
                    "pageInfo": {
                        "hasNextPage": after_page is not None,
                        "endCursor": after_page,
                    },
                }
            }
        }
    }


class TransportHarness(unittest.TestCase):
    def setUp(self):
        self.environment = mock.patch.dict(
            os.environ,
            {
                "AI_SESSION_EVIDENCE_EFFECTIVE_AT_UTC": EFFECTIVE_AT,
                "GITHUB_TOKEN": "offline-test-token",
                "GITHUB_REPOSITORY": REPOSITORY,
                "PR_NUMBER": str(PR_NUMBER),
            },
            clear=False,
        )
        self.environment.start()
        self.addCleanup(self.environment.stop)
        os.environ.pop("GITHUB_STEP_SUMMARY", None)

    def patch(self, name, value):
        patcher = mock.patch.object(validate, name, value)
        patcher.start()
        self.addCleanup(patcher.stop)


class ReadPathTests(TransportHarness):
    """The timeline and pull-request reads degrade to GraphQL."""

    # 1. The GraphQL path answers with the same time the REST path produced.
    def test_graphql_timeline_matches_the_rest_resolution(self):
        self.patch("gh_api", lambda path: rest_timeline_payload())
        rest_value = validate._issue_first_cross_reference_at(
            REPOSITORY, PR_NUMBER, PR_NUMBER
        )

        self.patch(
            "gh_api",
            mock.Mock(side_effect=rate_limit_error(TIMELINE_PATH)),
        )
        self.patch(
            "gh_graphql",
            lambda query, variables: graphql_timeline_payload(),
        )
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            graphql_value = validate._issue_first_cross_reference_at(
                REPOSITORY, PR_NUMBER, PR_NUMBER
            )

        self.assertEqual(rest_value, graphql_value)
        self.assertEqual(
            graphql_value,
            validate._parse_api_timestamp(REFERENCE_AT, "reference"),
        )
        self.assertIn(
            "SESSION-EVIDENCE SOURCE: GraphQL timelineItems",
            output.getvalue(),
        )

    # 3. REST 429, GraphQL answers: an ordinary successful read.
    def test_rest_429_then_graphql_fallback_succeeds(self):
        rest = mock.Mock(
            side_effect=rate_limit_error(TIMELINE_PATH, 429)
        )
        pages = [None]

        def graphql(query, variables):
            self.assertEqual(query, validate._TIMELINE_QUERY)
            return graphql_timeline_payload(after_page=pages.pop(0))

        self.patch("gh_api", rest)
        self.patch("gh_graphql", graphql)

        with contextlib.redirect_stdout(io.StringIO()):
            value = validate._issue_first_cross_reference_at(
                REPOSITORY, PR_NUMBER, PR_NUMBER
            )

        self.assertEqual(
            value,
            validate._parse_api_timestamp(REFERENCE_AT, "reference"),
        )
        self.assertEqual(rest.call_count, 1)

    def test_graphql_timeline_paginates(self):
        self.patch(
            "gh_api",
            mock.Mock(side_effect=rate_limit_error(TIMELINE_PATH)),
        )
        cursors = []

        def graphql(query, variables):
            cursors.append(variables["after"])
            return graphql_timeline_payload(
                created_at=(
                    "2030-01-02T00:00:00Z"
                    if variables["after"] is None
                    else REFERENCE_AT
                ),
                after_page=(
                    "cursor-1" if variables["after"] is None else None
                ),
            )

        self.patch("gh_graphql", graphql)

        with contextlib.redirect_stdout(io.StringIO()):
            value = validate._issue_first_cross_reference_at(
                REPOSITORY, PR_NUMBER, PR_NUMBER
            )

        self.assertEqual(cursors, [None, "cursor-1"])
        self.assertEqual(
            value,
            validate._parse_api_timestamp(REFERENCE_AT, "reference"),
        )

    def test_pull_request_degrades_to_graphql(self):
        self.patch(
            "gh_api",
            mock.Mock(side_effect=rate_limit_error(PULL_PATH)),
        )
        self.patch(
            "gh_graphql",
            lambda query, variables: {
                "repository": {
                    "pullRequest": {
                        "number": PR_NUMBER,
                        "body": "body text",
                        "createdAt": REFERENCE_AT,
                        "state": "OPEN",
                        "headRefOid": "a" * 40,
                        "baseRefOid": "b" * 40,
                    }
                }
            },
        )

        with contextlib.redirect_stdout(io.StringIO()):
            record = validate.gh_pull_request(REPOSITORY, PR_NUMBER)

        self.assertEqual(record["number"], PR_NUMBER)
        self.assertEqual(record["body"], "body text")
        self.assertEqual(record["head"]["sha"], "a" * 40)
        self.assertEqual(record["base"]["sha"], "b" * 40)
        self.assertEqual(record["state"], "open")

    def test_graphql_timeline_failure_is_incomplete(self):
        self.patch(
            "gh_api",
            mock.Mock(side_effect=rate_limit_error(TIMELINE_PATH)),
        )
        self.patch(
            "gh_graphql",
            mock.Mock(
                side_effect=validate.IncompleteValidationError(
                    "GitHub GraphQL HTTP 403: rate limit exceeded"
                )
            ),
        )

        with contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(
                validate.IncompleteValidationError
            ) as caught:
                validate._issue_first_cross_reference_at(
                    REPOSITORY, PR_NUMBER, PR_NUMBER
                )

        message = str(caught.exception)
        self.assertIn("rate limit", message)
        self.assertIn("neither REST nor GraphQL", message)


class VerdictMappingTests(TransportHarness):
    """The single-PR exit path never fabricates a missing evidence item."""

    def run_validator(self):
        return validate.main([])

    def capture(self, context):
        self.patch("_load_context", context)
        output = io.StringIO()
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "summary.md")
            os.environ["GITHUB_STEP_SUMMARY"] = path
            try:
                with contextlib.redirect_stdout(output):
                    result = self.run_validator()
                with open(path, encoding="utf-8") as stream:
                    summary = stream.read()
            finally:
                os.environ.pop("GITHUB_STEP_SUMMARY", None)
        return result, output.getvalue(), summary

    # 2. Quota rejection: INCOMPLETE, rate limit named, no MISSING line.
    def test_quota_rejection_is_incomplete_and_never_missing(self):
        def context():
            raise rate_limit_error(TIMELINE_PATH, 403)

        result, output, summary = self.capture(context)

        self.assertEqual(result, 2, output)
        self.assertNotIn("MISSING", output)
        self.assertIn("AI-SESSION-EVIDENCE: INCOMPLETE", summary)
        self.assertNotIn("AI-SESSION-EVIDENCE: MISSING", summary)
        self.assertIn("rate limit", output)
        self.assertIn("HTTP 403", output)

    # 4. A real content gap stays MISSING even though the quota path exists.
    def test_genuine_content_gap_still_missing(self):
        def context():
            raise validate.ValidationError(
                "PR description: missing AI-assisted work declaration"
            )

        result, output, summary = self.capture(context)

        self.assertEqual(result, 1, output)
        self.assertIn("MISSING:", output)
        self.assertIn("AI-SESSION-EVIDENCE: MISSING", summary)
        self.assertNotIn("rate limit", output)

    def test_unexpected_error_is_incomplete_not_missing(self):
        def context():
            raise RuntimeError("socket closed")

        result, output, summary = self.capture(context)

        self.assertEqual(result, 2, output)
        self.assertNotIn("MISSING", output)
        self.assertIn("AI-SESSION-EVIDENCE: INCOMPLETE", summary)


class OfflineWorldTests(TransportHarness):
    """A real content defect in a fixture world still fails as MISSING."""

    def install_world(self, world):
        self.patch("gh_api", world["api"])
        self.patch("gh_graphql", world["graphql"])
        self.patch("gh_tree", world["tree"])
        self.patch("gh_blob_text", world["blob_text"])

    def test_undeclared_issue_in_world_still_missing(self):
        self.install_world(make_valid_world(issue_body=ISSUE_BODY_UNDECLARED))

        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            result = validate.main([])

        self.assertEqual(result, 1, output.getvalue())
        self.assertIn("MISSING:", output.getvalue())


class HttpClassificationTests(unittest.TestCase):
    """The HTTP layer tells a quota rejection apart from an access failure."""

    def request_403(self, body):
        def failing(request, timeout):
            raise urllib.error.HTTPError(
                request.full_url,
                403,
                "Forbidden",
                {},
                io.BytesIO(body.encode("utf-8")),
            )

        with mock.patch.object(
            validate.urllib.request,
            "urlopen",
            side_effect=failing,
        ), mock.patch.dict(
            os.environ,
            {"GITHUB_TOKEN": "offline-test-token"},
        ), mock.patch.object(validate, "SLEEP", lambda _s: None):
            with self.assertRaises(
                validate.IncompleteValidationError
            ) as caught:
                validate._request_json("/rate_limit")

        return str(caught.exception)

    def test_http_403_rate_limit_body_is_classified(self):
        message = self.request_403(RATE_LIMIT_BODY)
        self.assertIn("rate limit", message)
        self.assertIn("HTTP 403", message)
        self.assertIn("retryable", message)
        self.assertNotIn("MISSING", message)

    def test_http_403_without_rate_limit_body_is_not_quota(self):
        message = self.request_403(
            json.dumps({"message": "Resource not accessible by integration"})
        )
        self.assertIn("HTTP 403", message)
        self.assertNotIn("rate limit", message)


if __name__ == "__main__":
    unittest.main()
