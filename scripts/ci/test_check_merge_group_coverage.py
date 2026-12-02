#!/usr/bin/env python3
"""Offline unit tests for check_merge_group_coverage."""

from __future__ import annotations

import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import check_merge_group_coverage as checker


def protection_payload(contexts):
    """Return the normalized PAYLOAD_FETCHER contract."""
    return {
        "required_status_checks": {
            "contexts": contexts,
            "strict": True,
        }
    }


def graphql_payload(
    contexts,
    pattern="main",
    requires=True,
):
    """Build a raw GraphQL response for fetch_protection_payload tests."""
    return {
        "data": {
            "repository": {
                "branchProtectionRules": {
                    "nodes": [
                        {
                            "pattern": pattern,
                            "requiresStatusChecks": requires,
                            "requiredStatusCheckContexts": contexts,
                        }
                    ]
                }
            }
        }
    }


class FakeHTTPResponse:
    """Minimal context-manager response accepted by urllib.request.urlopen."""

    def __init__(self, document, status=200, headers=None):
        self.document = document
        self.status = status
        self.headers = headers if headers is not None else {}

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        return False

    def read(self):
        return json.dumps(self.document).encode("utf-8")

class MergeGroupCoverageTests(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

        self.workflow_dir = self.root / "workflows"
        self.workflow_dir.mkdir()

        self.governance_dir = self.root / "14-ai-development"
        self.governance_dir.mkdir()

        self.governance_file = (
            self.governance_dir / "PR-GOVERNANCE-001.md"
        )
        self.governance_file.write_text("", encoding="utf-8")

    def tearDown(self):
        self.temp.cleanup()

    def write_workflow(self, filename, content):
        path = self.workflow_dir / filename
        path.write_text(content, encoding="utf-8")
        return path

    def write_valid_workflow(self, context="Context A"):
        return self.write_workflow("checks.yml", f"""
name: Checks
on:
  pull_request:
  merge_group:
    types: [checks_requested]
jobs:
  first:
    name: {context}
    runs-on: ubuntu-latest
""")

    def run_checker(
        self,
        contexts=None,
        extra_args=None,
        fetcher=None,
        sleep=None,
        event="merge_group",
    ):
        args = ["--workflow-dir", str(self.workflow_dir)]

        if extra_args:
            args.extend(extra_args)

        if contexts is not None and fetcher is None:
            fetcher = lambda repo, branch, token: protection_payload(
                contexts
            )

        output = io.StringIO()

        with (
            patch.dict(os.environ, {"GITHUB_EVENT_NAME": event}),
            patch.object(
                checker,
                "PAYLOAD_FETCHER",
                fetcher or (
                    lambda repo, branch, token: protection_payload(
                        ["Context A"]
                    )
                ),
            ),
            patch.object(
                checker,
                "SLEEP",
                sleep or (lambda seconds: None),
            ),
            contextlib.redirect_stdout(output),
        ):
            result = checker.main(args)

        return result, output.getvalue()

    def call_graphql_fetcher(self, document):
        """Exercise GraphQL parsing at the HTTP-fetch layer, not the seam."""
        response = FakeHTTPResponse(document)
        with patch.object(
            checker.urllib.request,
            "urlopen",
            return_value=response,
        ):
            return checker.fetch_protection_payload(
                "oahcom/AiMemoryBrainArchitecture",
                "main",
                "test-token",
            )

    def test_full_coverage_passes(self):
        self.write_workflow("checks.yml", """
name: Checks
on:
  pull_request:
  merge_group:
    types: [checks_requested]
jobs:
  first:
    name: Context A
    runs-on: ubuntu-latest
""")

        result, output = self.run_checker(["Context A"])

        self.assertEqual(result, 0)
        self.assertIn(
            "MERGE GROUP COVERAGE: PASS 1 context(s)",
            output,
        )

    def test_missing_merge_group_reports_context_and_filename(self):
        self.write_workflow("checks.yml", """
name: Checks
on:
  pull_request:
jobs:
  first:
    name: Context A
    runs-on: ubuntu-latest
""")

        result, output = self.run_checker(["Context A"])

        self.assertEqual(result, 1)
        self.assertIn(
            "MISSING_MERGE_GROUP Context A (checks.yml)",
            output,
        )
        self.assertIn("VIOLATION", output)

    def test_missing_provider(self):
        result, output = self.run_checker(["Platform Only Context"])

        self.assertEqual(result, 1)
        self.assertIn("MISSING_PROVIDER Platform Only Context", output)

    def test_short_form_on_push(self):
        self.write_workflow("push.yml", """
name: Push
on: push
jobs:
  first:
    name: Context A
    runs-on: ubuntu-latest
""")

        result, output = self.run_checker(["Context A"])

        self.assertEqual(result, 1)
        self.assertIn("MISSING_MERGE_GROUP", output)

    def test_on_list(self):
        self.write_workflow("list.yml", """
name: List
on: [push, pull_request, merge_group]
jobs:
  first:
    name: Context A
    runs-on: ubuntu-latest
""")

        result, output = self.run_checker(["Context A"])

        self.assertEqual(result, 0)
        self.assertIn("MERGE GROUP COVERAGE: PASS", output)

    def test_on_mapping_with_merge_group(self):
        self.write_workflow("mapping.yml", """
name: Mapping
on:
  pull_request:
    types: [opened, synchronize]
  merge_group:
    types: [checks_requested]
jobs:
  first:
    name: Context A
    runs-on: ubuntu-latest
""")

        result, output = self.run_checker(["Context A"])

        self.assertEqual(result, 0)
        self.assertIn("MERGE GROUP COVERAGE: PASS", output)

    def test_http_401_is_incomplete(self):
        def fake_fetcher(repo, branch, token):
            raise checker.ProtectionHTTPError(401, "Bad credentials")

        result, output = self.run_checker(fetcher=fake_fetcher)

        self.assertEqual(result, 2)
        self.assertIn("INCOMPLETE", output)
        self.assertNotIn("VIOLATION", output)

    def test_rate_limited_403_retries_three_times(self):
        calls = []
        delays = []

        def fake_fetcher(repo, branch, token):
            calls.append((repo, branch, token))
            raise checker.ProtectionHTTPError(
                403,
                "API rate limit exceeded",
            )

        result, output = self.run_checker(
            fetcher=fake_fetcher,
            sleep=delays.append,
        )

        self.assertEqual(result, 2)
        self.assertEqual(len(calls), 4)
        self.assertEqual(delays, [5, 15, 45])
        self.assertIn("INCOMPLETE", output)

    def test_non_json_response_is_incomplete(self):
        def fake_fetcher(repo, branch, token):
            raise checker.ProtectionPayloadError(
                "response is not valid JSON"
            )

        result, output = self.run_checker(fetcher=fake_fetcher)

        self.assertEqual(result, 2)
        self.assertIn("INCOMPLETE", output)

    def test_null_contexts_are_incomplete(self):
        payload = protection_payload(None)
        result, output = self.run_checker(fetcher=lambda *args: payload)

        self.assertEqual(result, 2)
        self.assertIn("INCOMPLETE", output)

    def test_non_string_context_is_incomplete(self):
        payload = protection_payload(["Valid", 123])
        result, output = self.run_checker(fetcher=lambda *args: payload)

        self.assertEqual(result, 2)
        self.assertIn("INCOMPLETE", output)

    def test_offline_reads_declared_contexts(self):
        self.write_workflow("checks.yml", """
name: Checks
on:
  pull_request:
  merge_group:
jobs:
  first:
    name: Context A
    runs-on: ubuntu-latest
""")

        self.governance_file.write_text(
            """# Governance

<!-- declared-check-contexts -->

```text
Context A
Context B
```

Other documentation.
""",
            encoding="utf-8",
        )

        previous = Path.cwd()
        try:
            os.chdir(self.root)
            result, output = self.run_checker(
                extra_args=["--offline"],
            )
        finally:
            os.chdir(previous)

        self.assertEqual(result, 1)
        self.assertIn("MISSING_PROVIDER Context B", output)
        self.assertNotIn("MISSING_MERGE_GROUP Context A", output)

    def test_offline_accepts_real_declaration_marker_with_description(self):
        self.write_workflow("checks.yml", """
name: Checks
on:
  pull_request:
  merge_group:
jobs:
  first:
    name: Context A
    runs-on: ubuntu-latest
""")

        self.governance_file.write_text(
            """# Governance

<!-- declared-check-contexts: read by scripts/check_declared_check_contexts.py -->

```text
# Required contexts
Context A

# Additional declaration
Context B
```

Other documentation.
""",
            encoding="utf-8",
        )

        previous = Path.cwd()
        try:
            os.chdir(self.root)
            result, output = self.run_checker(
                extra_args=["--offline"],
            )
        finally:
            os.chdir(previous)

        self.assertEqual(result, 1)
        self.assertIn("MISSING_PROVIDER Context B", output)
        self.assertNotIn("MISSING_MERGE_GROUP Context A", output)
        self.assertNotIn("MISSING_PROVIDER Context A", output)

    def test_offline_rejects_versioned_marker_variant(self):
        self.governance_file.write_text(
            """# Governance

<!-- declared-check-contexts-v2: read by scripts/check_declared_check_contexts.py -->

```text
Context A
```
""",
            encoding="utf-8",
        )

        previous = Path.cwd()
        try:
            os.chdir(self.root)
            result, output = self.run_checker(
                extra_args=["--offline"],
            )
        finally:
            os.chdir(previous)

        self.assertEqual(result, 2)
        self.assertIn("INCOMPLETE", output)
        self.assertIn(
            "declared-check-contexts marker not found",
            output,
        )

    def test_offline_empty_context_list_is_incomplete(self):
        self.governance_file.write_text(
            """# Governance

<!-- declared-check-contexts -->

```text
# No declared contexts
```
""",
            encoding="utf-8",
        )

        previous = Path.cwd()
        try:
            os.chdir(self.root)
            result, output = self.run_checker(
                extra_args=["--offline"],
            )
        finally:
            os.chdir(previous)

        self.assertEqual(result, 2)
        self.assertIn("INCOMPLETE", output)

    def test_dispatch_provider_does_not_override_queue_provider(self):
        self.write_workflow("queue.yml", """
name: Queue
on:
  pull_request:
  merge_group:
jobs:
  audit:
    name: audit
    runs-on: ubuntu-latest
""")

        self.write_workflow("dispatch.yml", """
name: Dispatch
on:
  workflow_dispatch:
jobs:
  audit:
    name: audit
    runs-on: ubuntu-latest
""")

        result, output = self.run_checker(["audit"])

        self.assertEqual(result, 0)
        self.assertIn("MERGE GROUP COVERAGE: PASS", output)
        self.assertNotIn("MISSING_MERGE_GROUP", output)

    def test_dispatch_only_provider_does_not_count_as_coverage(self):
        self.write_workflow("dispatch.yml", """
name: Dispatch
on:
  workflow_dispatch:
jobs:
  audit:
    name: audit
    runs-on: ubuntu-latest
""")

        result, output = self.run_checker(["audit"])

        self.assertEqual(result, 1)
        self.assertIn(
            "MISSING_MERGE_GROUP audit (dispatch.yml)",
            output,
        )

    def test_unrelated_job_is_not_a_required_context_violation(self):
        self.write_workflow("checks.yml", """
name: Checks
on:
  pull_request:
  merge_group:
jobs:
  required:
    name: Required Context
    runs-on: ubuntu-latest
  optional:
    name: Work item ID claim
    runs-on: ubuntu-latest
""")

        result, output = self.run_checker(["Required Context"])

        self.assertEqual(result, 0)
        self.assertNotIn("Work item ID claim", output)

    def test_yaml_parse_error_is_incomplete(self):
        self.write_workflow("broken.yml", """
name: Broken
on: [
jobs:
""")

        result, output = self.run_checker(["Context A"])

        self.assertEqual(result, 2)
        self.assertIn("INCOMPLETE workflow parsing", output)

    def test_protection_file_debug_input(self):
        protection_file = self.root / "protection.json"
        protection_file.write_text(
            json.dumps(protection_payload(["Context A"])),
            encoding="utf-8",
        )

        self.write_workflow("checks.yml", """
name: Checks
on:
  pull_request:
  merge_group:
jobs:
  first:
    name: Context A
    runs-on: ubuntu-latest
""")

        result, output = self.run_checker(
            extra_args=["--protection-file", str(protection_file)],
        )

        self.assertEqual(result, 0)
        self.assertIn("MERGE GROUP COVERAGE: PASS", output)

    def test_rate_limited_403_has_distinct_incomplete_category(self):
        calls = []
        delays = []

        def fake_fetcher(repo, branch, token):
            calls.append((repo, branch, token))
            raise checker.ProtectionRateLimitedError(
                403,
                '{"message":"API rate limit exceeded"}',
                1234567890,
            )

        result, output = self.run_checker(
            fetcher=fake_fetcher,
            sleep=delays.append,
        )

        self.assertEqual(result, 2)
        self.assertEqual(len(calls), 4)
        self.assertEqual(delays, [5, 15, 45])
        self.assertIn("INCOMPLETE RATE_LIMITED", output)
        self.assertIn(
            "MERGE GROUP COVERAGE: INCOMPLETE RATE_LIMITED",
            output,
        )
        self.assertIn("reset_at=1234567890", output)

    def test_forbidden_non_rate_limit_is_immediately_incomplete(self):
        calls = []

        def fake_fetcher(repo, branch, token):
            calls.append((repo, branch, token))
            raise checker.ProtectionHTTPError(
                403,
                "Resource not accessible by integration",
            )

        result, output = self.run_checker(
            fetcher=fake_fetcher,
            sleep=lambda _seconds: self.fail(
                "403 without rate-limit body must not sleep"
            ),
        )

        self.assertEqual(result, 2)
        self.assertEqual(len(calls), 1)
        self.assertIn("INCOMPLETE ", output)
        self.assertNotIn("INCOMPLETE RATE_LIMITED", output)
        self.assertNotIn("VIOLATION", output)

    def test_http_429_retries_with_bounded_backoff(self):
        calls = []
        delays = []

        def fake_fetcher(repo, branch, token):
            calls.append((repo, branch, token))
            raise checker.ProtectionHTTPError(429, "Too Many Requests")

        result, output = self.run_checker(
            fetcher=fake_fetcher,
            sleep=delays.append,
        )

        self.assertEqual(result, 2)
        self.assertEqual(len(calls), 4)
        self.assertEqual(delays, [5, 15, 45])
        self.assertIn("INCOMPLETE", output)
        self.assertIn("HTTP 429", output)
        self.assertNotIn("VIOLATION", output)

    def test_http_5xx_retries_with_bounded_backoff(self):
        calls = []
        delays = []

        def fake_fetcher(repo, branch, token):
            calls.append((repo, branch, token))
            raise checker.ProtectionHTTPError(503, "Service Unavailable")

        result, output = self.run_checker(
            fetcher=fake_fetcher,
            sleep=delays.append,
        )

        self.assertEqual(result, 2)
        self.assertEqual(len(calls), 4)
        self.assertEqual(delays, [5, 15, 45])
        self.assertIn("INCOMPLETE", output)
        self.assertIn("HTTP 503", output)
        self.assertNotIn("VIOLATION", output)

    def test_pull_request_event_is_not_applicable_without_fetch(self):
        def forbidden(*args):
            self.fail("pull_request event must not call protection fetcher")

        result, output = self.run_checker(
            fetcher=forbidden,
            event="pull_request",
        )

        self.assertEqual(result, 0)
        self.assertIn("NOT_APPLICABLE event=pull_request", output)
        self.assertIn("MERGE GROUP COVERAGE: NOT_APPLICABLE", output)

    def test_merge_group_rate_limit_remains_hard_incomplete(self):
        calls = []
        delays = []

        def rate_limited(*args):
            calls.append(args)
            raise checker.ProtectionRateLimitedError(
                403,
                "API rate limit exceeded",
                1234567890,
            )

        result, output = self.run_checker(
            fetcher=rate_limited,
            sleep=delays.append,
            event="merge_group",
        )

        self.assertEqual(result, 2)
        self.assertEqual(len(calls), 4)
        self.assertEqual(delays, [5, 15, 45])
        self.assertIn("INCOMPLETE RATE_LIMITED", output)

    def test_graphql_exact_rule_validation(self):
        document = graphql_payload(["Context A"])
        normalized = self.call_graphql_fetcher(document)

        self.assertEqual(
            normalized,
            {"required_status_checks": {"contexts": ["Context A"]}},
        )

        self.write_valid_workflow("Context A")
        result, output = self.run_checker(
            fetcher=lambda *args: normalized,
        )

        self.assertEqual(result, 0)
        self.assertIn("MERGE GROUP COVERAGE: PASS 1 context(s)", output)

    def test_graphql_duplicate_rule_is_incomplete(self):
        document = graphql_payload(["Context A"])
        rule = document["data"]["repository"][
            "branchProtectionRules"
        ]["nodes"][0]
        document["data"]["repository"][
            "branchProtectionRules"
        ]["nodes"].append(dict(rule))

        with self.assertRaises(checker.ProtectionPayloadError) as caught:
            self.call_graphql_fetcher(document)

        self.assertIn("duplicate branch protection rules", str(caught.exception))

    def test_graphql_missing_rule_is_incomplete(self):
        document = graphql_payload(["Context A"], pattern="release")

        with self.assertRaises(checker.ProtectionPayloadError) as caught:
            self.call_graphql_fetcher(document)

        self.assertIn(
            "branch protection rule for 'main' is missing",
            str(caught.exception),
        )

    def test_graphql_disabled_required_checks_is_incomplete(self):
        document = graphql_payload(["Context A"], requires=False)

        with self.assertRaises(checker.ProtectionPayloadError) as caught:
            self.call_graphql_fetcher(document)

        self.assertIn(
            "does not require status checks",
            str(caught.exception),
        )


if __name__ == "__main__":
    unittest.main()
