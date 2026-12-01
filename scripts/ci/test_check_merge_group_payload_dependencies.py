#!/usr/bin/env python3
"""Offline unit tests for check_merge_group_payload_dependencies."""

from __future__ import annotations

import contextlib
import datetime as dt
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import check_merge_group_payload_dependencies as checker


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


def line_of(content, needle):
    """Return the 1-based physical line containing an exact fixture token."""
    matches = [
        index
        for index, line in enumerate(content.splitlines(), start=1)
        if needle in line
    ]

    if len(matches) != 1:
        raise AssertionError(
            f"expected exactly one line containing {needle!r}, "
            f"found {len(matches)}"
        )

    return matches[0]


class MergeGroupPayloadDependencyTests(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.workflow_dir = self.root / "workflows"
        self.workflow_dir.mkdir()
        self.allowlist_file = self.root / "merge-group-payload-allowlist.yaml"
        self.context = "Payload Check"

    def tearDown(self):
        self.temp.cleanup()

    def write_workflow(self, content, filename="checks.yml"):
        path = self.workflow_dir / filename
        path.write_text(content, encoding="utf-8")
        return path

    def workflow(self, job_body, events=None):
        events = events or """
  pull_request:
  merge_group:
    types: [checks_requested]
"""
        return (
            "name: Checks\n"
            "on:\n"
            f"{events}"
            "jobs:\n"
            "  check:\n"
            f"    name: {self.context}\n"
            "    runs-on: ubuntu-latest\n"
            f"{job_body}"
        )

    def run_checker(
        self,
        contexts=None,
        extra_args=None,
        fetcher=None,
        sleep=None,
        today=None,
        event="merge_group",
    ):
        args = [
            "--workflow-dir",
            str(self.workflow_dir),
            "--allowlist-file",
            str(self.allowlist_file),
        ]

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
                        [self.context]
                    )
                ),
            ),
            patch.object(
                checker,
                "SLEEP",
                sleep or (lambda seconds: None),
            ),
            patch.object(
                checker,
                "TODAY",
                today or (lambda: dt.date(2026, 11, 30)),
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

    def write_allowlist(self, entries):
        self.allowlist_file.write_text(
            "entries:\n"
            + "\n".join(
                "  - job: "
                + json.dumps(entry["job"])
                + "\n    token: "
                + json.dumps(entry["token"])
                + "\n    reason: "
                + json.dumps(entry["reason"])
                + "\n    work_item_id: "
                + json.dumps(entry["work_item_id"])
                + "\n    expires_on: "
                + json.dumps(entry["expires_on"])
                for entry in entries
            )
            + "\n",
            encoding="utf-8",
        )

    def valid_allowlist_entry(
        self,
        token="github.event.pull_request",
        expires_on="2026-12-31",
    ):
        return {
            "job": self.context,
            "token": token,
            "reason": "Legacy integration pending migration",
            "work_item_id": "AID-2026-999",
            "expires_on": expires_on,
        }

    def test_all_safe_references_pass(self):
        content = self.workflow(
            "    steps:\n"
            "      - run: echo \"${{ github.event.pull_request.head.sha || github.event.merge_group.head_sha }}\"\n"
            "      - run: echo \"${{ github.event.pull_request.body || github.sha }}\"\n"
            "      - run: echo \"${{ github.sha }}\"\n"
        )
        self.write_workflow(content)

        result, output = self.run_checker([self.context])

        self.assertEqual(result, 0)
        self.assertIn(
            "MERGE GROUP PAYLOAD DEPENDENCIES: PASS 1 context(s)",
            output,
        )
        self.assertNotIn("PAYLOAD_DEPENDENCY", output)

    def test_pull_request_reference_without_fallback_reports_line(self):
        content = self.workflow(
            "    steps:\n"
            "      - name: Read PR\n"
            "        run: echo \"${{ github.event.pull_request.head.sha }}\"\n"
        )
        self.write_workflow(content)

        result, output = self.run_checker([self.context])

        self.assertEqual(result, 1)
        line = line_of(content, "github.event.pull_request.head.sha")
        self.assertIn(
            f"PAYLOAD_DEPENDENCY {self.context} "
            f"(checks.yml:{line}) github.event.pull_request",
            output,
        )

    def test_merge_group_fallback_passes(self):
        content = self.workflow(
            "    steps:\n"
            "      - run: echo \"${{ github.event.pull_request.head.sha || github.event.merge_group.head_sha }}\"\n"
        )
        self.write_workflow(content)

        result, output = self.run_checker([self.context])

        self.assertEqual(result, 0)
        self.assertNotIn("PAYLOAD_DEPENDENCY", output)

    def test_github_sha_fallback_passes(self):
        content = self.workflow(
            "    steps:\n"
            "      - run: echo \"${{ github.event.pull_request.body || github.sha }}\"\n"
        )
        self.write_workflow(content)

        result, output = self.run_checker([self.context])

        self.assertEqual(result, 0)
        self.assertIn("MERGE GROUP PAYLOAD DEPENDENCIES: PASS", output)

    def test_empty_fallback_is_a_violation(self):
        content = self.workflow(
            "    steps:\n"
            "      - run: echo \"${{ github.event.pull_request.body || '' }}\"\n"
        )
        self.write_workflow(content)

        result, output = self.run_checker([self.context])

        self.assertEqual(result, 1)
        line = line_of(content, "github.event.pull_request.body")
        self.assertIn(
            f"PAYLOAD_DEPENDENCY {self.context} "
            f"(checks.yml:{line}) github.event.pull_request",
            output,
        )

    def test_pr_body_environment_injection_is_a_violation(self):
        content = self.workflow(
            "    env:\n"
            "      PR_BODY: ${{ github.event.merge_group.head_ref }}\n"
        )
        self.write_workflow(content)

        result, output = self.run_checker([self.context])

        self.assertEqual(result, 1)
        line = line_of(content, "PR_BODY:")
        self.assertIn(
            f"PAYLOAD_DEPENDENCY {self.context} "
            f"(checks.yml:{line}) PR_BODY",
            output,
        )

    def test_head_sha_pr_binding_violates_but_merge_group_binding_passes(self):
        content = self.workflow(
            "    env:\n"
            "      HEAD_SHA: ${{ github.event.pull_request.head.sha }}\n"
        )
        self.write_workflow(content)

        result, output = self.run_checker([self.context])

        self.assertEqual(result, 1)
        line = line_of(content, "HEAD_SHA:")
        self.assertIn(
            f"PAYLOAD_DEPENDENCY {self.context} "
            f"(checks.yml:{line}) HEAD_SHA",
            output,
        )

        safe_content = self.workflow(
            "    env:\n"
            "      HEAD_SHA: ${{ github.event.merge_group.head_sha }}\n"
        )
        self.workflow_dir.joinpath("checks.yml").write_text(
            safe_content,
            encoding="utf-8",
        )

        result, output = self.run_checker([self.context])

        self.assertEqual(result, 0)
        self.assertNotIn("PAYLOAD_DEPENDENCY", output)

    def test_gh_pr_view_and_pulls_number_are_violations(self):
        content = self.workflow(
            "    steps:\n"
            "      - run: gh pr view 123 --json body\n"
            "      - run: curl \"https://api.github.com/repos/oahcom/repo/pulls/{number}\"\n"
        )
        self.write_workflow(content)

        result, output = self.run_checker([self.context])

        self.assertEqual(result, 1)
        gh_line = line_of(content, "gh pr view")
        pulls_line = line_of(content, "pulls/{number}")

        self.assertIn(
            f"PAYLOAD_DEPENDENCY {self.context} "
            f"(checks.yml:{gh_line}) gh pr view",
            output,
        )
        self.assertIn(
            f"PAYLOAD_DEPENDENCY {self.context} "
            f"(checks.yml:{pulls_line}) pulls/{{number}}",
            output,
        )

    def test_job_exemption_and_empty_reason(self):
        content = self.workflow(
            "    steps:\n"
            "      - run: echo \"${{ github.event.pull_request.head.sha }}\" # merge-group: not-supported (legacy provider)\n"
        )
        self.write_workflow(content)

        result, output = self.run_checker([self.context])

        self.assertEqual(result, 0)
        self.assertNotIn("PAYLOAD_DEPENDENCY", output)

        empty_reason_content = self.workflow(
            "    steps:\n"
            "      - run: echo \"${{ github.event.pull_request.head.sha }}\" # merge-group: not-supported ()\n"
        )
        self.workflow_dir.joinpath("checks.yml").write_text(
            empty_reason_content,
            encoding="utf-8",
        )

        result, output = self.run_checker([self.context])

        self.assertEqual(result, 1)
        line = line_of(
            empty_reason_content,
            "github.event.pull_request.head.sha",
        )
        self.assertIn(
            f"PAYLOAD_DEPENDENCY {self.context} "
            f"(checks.yml:{line}) github.event.pull_request",
            output,
        )

    def test_allowlist_valid_expired_and_stale_entries(self):
        content = self.workflow(
            "    steps:\n"
            "      - run: echo \"${{ github.event.pull_request.head.sha }}\"\n"
        )
        self.write_workflow(content)

        self.write_allowlist([self.valid_allowlist_entry()])

        result, output = self.run_checker([self.context])

        self.assertEqual(result, 0)
        self.assertNotIn("PAYLOAD_DEPENDENCY", output)

        self.write_allowlist([
            self.valid_allowlist_entry(expires_on="2026-11-30")
        ])

        result, output = self.run_checker([self.context])

        self.assertEqual(result, 1)
        self.assertIn("ALLOWLIST expired", output)
        line = line_of(content, "github.event.pull_request.head.sha")
        self.assertIn(
            f"PAYLOAD_DEPENDENCY {self.context} "
            f"(checks.yml:{line}) github.event.pull_request",
            output,
        )

        self.write_allowlist([
            self.valid_allowlist_entry(token="PR_BODY")
        ])

        result, output = self.run_checker([self.context])

        self.assertEqual(result, 1)
        self.assertIn("ALLOWLIST stale", output)

    def test_http_401_returns_incomplete(self):
        def fetcher(repo, branch, token):
            raise checker.ProtectionHTTPError(401, "Bad credentials")

        self.write_workflow(
            self.workflow("    steps:\n      - run: echo safe\n")
        )

        result, output = self.run_checker(fetcher=fetcher)

        self.assertEqual(result, 2)
        self.assertIn("INCOMPLETE", output)
        self.assertIn(
            "MERGE GROUP PAYLOAD DEPENDENCIES: INCOMPLETE",
            output,
        )

    def test_rate_limit_retries_three_times_then_returns_incomplete(self):
        calls = []
        delays = []

        def fetcher(repo, branch, token):
            calls.append((repo, branch, token))
            raise checker.ProtectionHTTPError(
                403,
                "API rate limit exceeded",
            )

        self.write_workflow(
            self.workflow("    steps:\n      - run: echo safe\n")
        )

        result, output = self.run_checker(
            fetcher=fetcher,
            sleep=delays.append,
        )

        self.assertEqual(result, 2)
        self.assertEqual(len(calls), 4)
        self.assertEqual(delays, [5, 15, 45])
        self.assertIn("INCOMPLETE", output)

    def test_offline_requires_context_file_and_accepts_explicit_file(self):
        self.write_workflow(
            self.workflow("    steps:\n      - run: echo safe\n")
        )

        result, output = self.run_checker(extra_args=["--offline"])

        self.assertEqual(result, 2)
        self.assertIn("--offline requires --contexts-file", output)

        contexts_file = self.root / "contexts.txt"
        contexts_file.write_text(
            "# Required checks\nPayload Check\n",
            encoding="utf-8",
        )

        result, output = self.run_checker(
            extra_args=[
                "--offline",
                "--contexts-file",
                str(contexts_file),
            ]
        )

        self.assertEqual(result, 0)
        self.assertIn(
            "MERGE GROUP PAYLOAD DEPENDENCIES: PASS 1 context(s)",
            output,
        )

    def test_ci_workflow_does_not_downgrade_nonzero_exit_to_warning(self):
        repository_root = Path(__file__).resolve().parents[2]
        workflow = (
            repository_root
            / ".github"
            / "workflows"
            / "merge-group-payload-dependencies.yml"
        )

        self.assertTrue(
            workflow.is_file(),
            f"required CI workflow is missing: {workflow}",
        )

        lines = workflow.read_text(encoding="utf-8").splitlines()
        step_sections = []
        current_section = []

        for line in lines:
            if line.startswith("      - name:"):
                if current_section:
                    step_sections.append(current_section)
                current_section = [line]
            elif current_section:
                current_section.append(line)

        if current_section:
            step_sections.append(current_section)

        detector_sections = [
            section
            for section in step_sections
            if any(
                "scripts/ci/check_merge_group_payload_dependencies.py"
                in line
                for line in section
            )
        ]

        self.assertEqual(
            len(detector_sections),
            1,
            "expected exactly one workflow step invoking the "
            "merge group payload dependency detector",
        )

        detector_lines = detector_sections[0]
        detector_step = "\n".join(detector_lines)

        self.assertNotIn("::warning::", detector_step)
        self.assertNotIn("continue-on-error", detector_step)

        invocation_start = next(
            (
                index
                for index, line in enumerate(detector_lines)
                if line.strip().startswith(
                    "python scripts/ci/"
                    "check_merge_group_payload_dependencies.py"
                )
            ),
            None,
        )
        invocation_end = next(
            (
                index
                for index, line in enumerate(detector_lines)
                if line.strip().startswith("status=${PIPESTATUS[0]}")
            ),
            None,
        )

        self.assertIsNotNone(
            invocation_start,
            "detector invocation start line is missing",
        )
        self.assertIsNotNone(
            invocation_end,
            "detector PIPESTATUS capture line is missing",
        )

        invocation_text = "\n".join(
            detector_lines[invocation_start:invocation_end + 1]
        )

        self.assertTrue(
            invocation_text.strip(),
            "detector invocation slice must not be empty",
        )

        for forbidden in (
            "|| true",
            "|| echo",
            "|| exit 0",
            "continue-on-error",
        ):
            with self.subTest(forbidden=forbidden):
                self.assertNotIn(forbidden, invocation_text)

        self.assertFalse(
            any(
                "set +e" in line
                for line in invocation_text.splitlines()
            ),
            "detector invocation must not disable shell error handling "
            "on the same line",
        )

        branch_start = next(
            (
                index
                for index, line in enumerate(detector_lines)
                if line.strip() == "1)"
            ),
            None,
        )

        self.assertIsNotNone(
            branch_start,
            "detector step must contain a line-anchored case branch "
            "for exit status 1",
        )

        branch_end = next(
            (
                index
                for index in range(branch_start + 1, len(detector_lines))
                if detector_lines[index].strip() == ";;"
            ),
            None,
        )

        self.assertIsNotNone(
            branch_end,
            "exit status 1 branch must terminate at a case ;; line",
        )

        status_one_branch = "\n".join(
            detector_lines[branch_start:branch_end + 1]
        )

        self.assertIn(
            "exit 1",
            status_one_branch,
            "detector exit status 1 must terminate the workflow step "
            "with exit 1",
        )
        self.assertNotIn(
            "exit 0",
            status_one_branch,
            "detector exit status 1 must not be converted to exit 0",
        )

    def test_detector_workflow_does_not_read_pull_request_payload(self):
        repository_root = Path(__file__).resolve().parents[2]
        workflow = (
            repository_root
            / ".github"
            / "workflows"
            / "merge-group-payload-dependencies.yml"
        )

        if not workflow.is_file():
            self.skipTest(
                "merge-group payload dependency workflow is not present"
            )

        content = workflow.read_text(encoding="utf-8")

        forbidden = (
            "github.event.pull_request",
            "PR_BODY",
            "github.event.number",
            "github.head_ref",
            "gh pr view",
        )

        for token in forbidden:
            with self.subTest(token=token):
                self.assertNotIn(token, content)

    def test_pull_request_event_is_not_applicable_without_fetch(self):
        def forbidden(*args):
            self.fail("pull_request event must not call protection fetcher")

        result, output = self.run_checker(
            fetcher=forbidden,
            event="pull_request",
        )

        self.assertEqual(result, 0)
        self.assertIn("NOT_APPLICABLE event=pull_request", output)
        self.assertIn(
            "MERGE GROUP PAYLOAD DEPENDENCIES: NOT_APPLICABLE",
            output,
        )

    def test_merge_group_rate_limit_remains_hard_incomplete(self):
        calls = []
        delays = []

        def rate_limited(*args):
            calls.append(args)
            raise checker.ProtectionHTTPError(
                403,
                "API rate limit exceeded",
            )

        self.write_workflow(
            self.workflow("    steps:\n      - run: echo safe\n")
        )

        result, output = self.run_checker(
            fetcher=rate_limited,
            sleep=delays.append,
            event="merge_group",
        )

        self.assertEqual(result, 2)
        self.assertEqual(len(calls), 4)
        self.assertEqual(delays, [5, 15, 45])
        self.assertIn("RATE_LIMITED", output)
        self.assertIn(
            "MERGE GROUP PAYLOAD DEPENDENCIES: INCOMPLETE",
            output,
        )

    def test_graphql_exact_rule_is_accepted(self):
        document = graphql_payload([self.context])
        normalized = self.call_graphql_fetcher(document)

        self.assertEqual(
            normalized,
            {"required_status_checks": {"contexts": [self.context]}},
        )

        self.write_workflow(
            self.workflow("    steps:\n      - run: echo safe\n")
        )
        result, output = self.run_checker(
            fetcher=lambda *args: normalized,
        )

        self.assertEqual(result, 0)
        self.assertIn(
            "MERGE GROUP PAYLOAD DEPENDENCIES: PASS 1 context(s)",
            output,
        )

    def test_graphql_missing_duplicate_or_disabled_rule_is_incomplete(self):
        self.write_workflow(
            self.workflow("    steps:\n      - run: echo safe\n")
        )

        missing = graphql_payload(
            [self.context],
            pattern="release",
        )
        disabled = graphql_payload(
            [self.context],
            requires=False,
        )
        duplicate = graphql_payload([self.context])
        rule = duplicate["data"]["repository"][
            "branchProtectionRules"
        ]["nodes"][0]
        duplicate["data"]["repository"][
            "branchProtectionRules"
        ]["nodes"].append(dict(rule))

        cases = (
            (
                missing,
                "branch protection rule for 'main' is missing",
            ),
            (
                disabled,
                "required status checks are disabled",
            ),
            (
                duplicate,
                "duplicate branch protection rules",
            ),
        )

        for document, expected_error in cases:
            with self.subTest(expected_error=expected_error):
                with self.assertRaises(
                    checker.ProtectionPayloadError
                ) as caught:
                    self.call_graphql_fetcher(document)

                self.assertIn(expected_error, str(caught.exception))


if __name__ == "__main__":
    unittest.main()
