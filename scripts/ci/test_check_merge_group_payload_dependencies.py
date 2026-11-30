#!/usr/bin/env python3
"""Offline unit tests for check_merge_group_payload_dependencies."""

from __future__ import annotations

import contextlib
import io
import json
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

import check_merge_group_coverage as coverage
import check_merge_group_payload_dependencies as checker


CONTEXT = "Payload dependency check"


def protection_payload(contexts: list[str]) -> dict:
    """Build a minimal valid branch protection payload."""

    return {
        "required_status_checks": {
            "contexts": contexts,
            "strict": True,
        }
    }


def workflow(
    job_body: str = "",
    *,
    job_name: str = CONTEXT,
    events: str = "merge_group:\n    types:\n      - checks_requested",
) -> str:
    """Build an inline GitHub Actions workflow fixture."""

    return f"""name: Payload fixture

on:
  pull_request:
    types:
      - opened
  {events}

permissions:
  contents: read

jobs:
  check:
    name: {job_name}
    runs-on: ubuntu-latest
    steps:
      - name: Check
        run: echo ok
{job_body}
"""


def workflow_with_step(
    step_body: str,
    *,
    job_name: str = CONTEXT,
) -> str:
    """Build a workflow with one configurable step."""

    return f"""name: Payload fixture

on:
  pull_request:
    types:
      - opened
  merge_group:
    types:
      - checks_requested

permissions:
  contents: read

jobs:
  check:
    name: {job_name}
    runs-on: ubuntu-latest
    steps:
      - name: Check
{step_body}
"""


class MergeGroupPayloadDependencyTests(unittest.TestCase):

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

        self.workflow_dir = self.root / "workflows"
        self.workflow_dir.mkdir()

        self.contexts_file = self.root / "contexts.txt"
        self.contexts_file.write_text(
            CONTEXT + "\n",
            encoding="utf-8",
        )

        self.protection_file = self.root / "protection.json"
        self.protection_file.write_text(
            json.dumps(
                protection_payload([CONTEXT])
            ),
            encoding="utf-8",
        )

        self.allowlist_file = self.root / "allowlist.txt"
        self.allowlist_file.write_text(
            "entries: []\n",
            encoding="utf-8",
        )

    def tearDown(self) -> None:
        self.temp.cleanup()

    def write_workflow(
        self,
        content: str,
        filename: str = "fixture.yml",
    ) -> Path:
        path = self.workflow_dir / filename

        path.write_text(
            content,
            encoding="utf-8",
        )

        return path

    def write_allowlist(
        self,
        entries: list[dict[str, str]],
    ) -> None:
        import yaml

        self.allowlist_file.write_text(
            yaml.safe_dump(
                {"entries": entries},
                sort_keys=False,
            ),
            encoding="utf-8",
        )

    def allowlist_entry(
        self,
        *,
        job: str = "check",
        token: str = "PR_BODY",
        expires_on: str = "2026-12-01",
    ) -> dict[str, str]:
        return {
            "job": job,
            "token": token,
            "reason": "Legacy dependency pending migration",
            "work_item_id": "AID-2026-467",
            "expires_on": expires_on,
        }

    def run_checker(
        self,
        *,
        extra_args: list[str] | None = None,
        fetcher=None,
        sleep=None,
        today: date = date(2026, 11, 30),
    ) -> tuple[int, str]:
        """Run the CLI with isolated files and optional API test seams."""

        args = [
            "--workflow-dir",
            str(self.workflow_dir),
            "--allowlist",
            str(self.allowlist_file),
        ]

        if extra_args is None:
            args.extend([
                "--offline",
                "--contexts-file",
                str(self.contexts_file),
            ])
        else:
            args.extend(extra_args)

        output = io.StringIO()

        with (
            contextlib.redirect_stdout(output),
            contextlib.redirect_stderr(output),
            patch.object(checker, "TODAY", today),
        ):
            if fetcher is not None:
                with patch.object(
                    coverage,
                    "PAYLOAD_FETCHER",
                    fetcher,
                ):
                    if sleep is not None:
                        with patch.object(
                            coverage,
                            "SLEEP",
                            sleep,
                        ):
                            status = checker.main(args)
                    else:
                        status = checker.main(args)

            elif sleep is not None:
                with patch.object(
                    coverage,
                    "SLEEP",
                    sleep,
                ):
                    status = checker.main(args)

            else:
                status = checker.main(args)

        return status, output.getvalue()

    def test_no_dependencies_passes(self) -> None:
        self.write_workflow(
            workflow_with_step(
                "        run: echo hello\n"
            )
        )

        status, output = self.run_checker()

        self.assertEqual(status, 0)
        self.assertIn(
            "MERGE GROUP PAYLOAD DEPENDENCIES: PASS 1 context(s)",
            output,
        )
        self.assertNotIn(
            "PAYLOAD_DEPENDENCY",
            output,
        )

    def test_pull_request_number_is_detected(self) -> None:
        content = workflow_with_step(
            "        run: echo ${{ github.event.pull_request.number }}\n"
        )
        self.write_workflow(content)

        expected_line = (
            content.splitlines().index(
                "        run: echo ${{ github.event.pull_request.number }}"
            )
            + 1
        )

        status, output = self.run_checker()

        self.assertEqual(status, 1)
        self.assertIn(
            "PAYLOAD_DEPENDENCY",
            output,
        )
        self.assertIn(
            "github.event.pull_request",
            output,
        )
        self.assertIn(
            f"(fixture.yml:{expected_line})",
            output,
        )

    def test_pr_body_environment_injection_is_detected(self) -> None:
        self.write_workflow(
            workflow_with_step(
                "        env:\n"
                "          PR_BODY: ${{ github.event.pull_request.body }}\n"
                "        run: echo test\n"
            )
        )

        status, output = self.run_checker()

        self.assertEqual(status, 1)
        self.assertIn(
            "PR_BODY",
            output,
        )
        self.assertNotIn(
            "github.event.pull_request",
            output,
        )

    def test_github_head_ref_is_detected(self) -> None:
        self.write_workflow(
            workflow_with_step(
                "        run: echo ${{ github.head_ref }}\n"
            )
        )

        status, output = self.run_checker()

        self.assertEqual(status, 1)
        self.assertIn(
            "github.head_ref",
            output,
        )

    def test_job_level_explicit_suppression_passes(self) -> None:
        self.write_workflow(
            """name: Payload fixture

on:
  merge_group:
    types:
      - checks_requested

jobs:
  check:
    name: Payload dependency check
    # merge-group: not-supported (Legacy PR-only integration)
    runs-on: ubuntu-latest
    steps:
      - name: Check
        env:
          PR_BODY: ${{ github.event.pull_request.body }}
        run: echo test
"""
        )

        status, output = self.run_checker()

        self.assertEqual(status, 0)
        self.assertIn(
            "MERGE GROUP PAYLOAD DEPENDENCIES: PASS",
            output,
        )
        self.assertNotIn(
            "PAYLOAD_DEPENDENCY",
            output,
        )

    def test_allowlist_match_passes(self) -> None:
        self.write_workflow(
            workflow_with_step(
                "        env:\n"
                "          PR_BODY: ${{ github.event.pull_request.body }}\n"
                "        run: echo test\n"
            )
        )

        self.write_allowlist([
            self.allowlist_entry()
        ])

        status, output = self.run_checker()

        self.assertEqual(status, 0)
        self.assertIn(
            "MERGE GROUP PAYLOAD DEPENDENCIES: PASS",
            output,
        )
        self.assertNotIn(
            "PAYLOAD_DEPENDENCY",
            output,
        )

    def test_expired_allowlist_entry_is_violation(self) -> None:
        self.write_workflow(
            workflow_with_step(
                "        env:\n"
                "          PR_BODY: ${{ github.event.pull_request.body }}\n"
                "        run: echo test\n"
            )
        )

        self.write_allowlist([
            self.allowlist_entry(
                expires_on="2026-11-29"
            )
        ])

        status, output = self.run_checker()

        self.assertEqual(status, 1)
        self.assertIn(
            "ALLOWLIST_EXPIRED",
            output,
        )
        self.assertIn(
            "2026-11-29",
            output,
        )
        self.assertIn(
            "PAYLOAD_DEPENDENCY",
            output,
        )

    def test_stale_allowlist_entry_is_violation(self) -> None:
        self.write_workflow(
            workflow_with_step(
                "        run: echo no dependency\n"
            )
        )

        self.write_allowlist([
            self.allowlist_entry()
        ])

        status, output = self.run_checker()

        self.assertEqual(status, 1)
        self.assertIn(
            "ALLOWLIST_STALE",
            output,
        )

    def test_protection_file_missing_contexts_is_incomplete(self) -> None:
        self.protection_file.write_text(
            json.dumps({
                "required_status_checks": {
                    "strict": True
                }
            }),
            encoding="utf-8",
        )

        self.write_workflow(
            workflow_with_step(
                "        run: echo ok\n"
            )
        )

        status, output = self.run_checker(
            extra_args=[
                "--protection-file",
                str(self.protection_file),
            ]
        )

        self.assertEqual(status, 2)
        self.assertIn(
            "INCOMPLETE",
            output,
        )

    def test_http_401_is_incomplete(self) -> None:
        self.write_workflow(
            workflow_with_step(
                "        run: echo ok\n"
            )
        )

        def unauthorized(_repo, _branch, _token):
            raise coverage.ProtectionHTTPError(
                401,
                "Bad credentials",
            )

        status, output = self.run_checker(
            extra_args=[
                "--repo",
                "oahcom/AiMemoryBrainArchitecture",
                "--branch",
                "main",
            ],
            fetcher=unauthorized,
        )

        self.assertEqual(status, 2)
        self.assertIn(
            "HTTP 401",
            output,
        )
        self.assertIn(
            "MERGE GROUP PAYLOAD DEPENDENCIES: INCOMPLETE",
            output,
        )

    def test_rate_limit_retries_then_fails_incomplete(self) -> None:
        self.write_workflow(
            workflow_with_step(
                "        run: echo ok\n"
            )
        )

        calls: list[int] = []
        delays: list[float] = []

        def rate_limited(_repo, _branch, _token):
            calls.append(1)

            raise coverage.ProtectionHTTPError(
                403,
                "API rate limit exceeded",
            )

        status, output = self.run_checker(
            extra_args=[
                "--repo",
                "oahcom/AiMemoryBrainArchitecture",
                "--branch",
                "main",
            ],
            fetcher=rate_limited,
            sleep=delays.append,
        )

        self.assertEqual(status, 2)
        self.assertEqual(
            len(calls),
            4,
        )
        self.assertEqual(
            delays,
            [5, 15, 45],
        )
        self.assertIn(
            "HTTP 403",
            output,
        )
        self.assertIn(
            "MERGE GROUP PAYLOAD DEPENDENCIES: INCOMPLETE",
            output,
        )

    def test_offline_without_context_source_is_incomplete(self) -> None:
        self.write_workflow(
            workflow_with_step(
                "        run: echo ok\n"
            )
        )

        status, output = self.run_checker(
            extra_args=[
                "--offline",
            ]
        )

        self.assertEqual(status, 2)
        self.assertIn(
            "--offline requires",
            output,
        )

    def test_workflow_parse_failure_is_incomplete(self) -> None:
        self.write_workflow(
            "name: Broken\n"
            "on:\n"
            "  merge_group: [\n"
            "jobs:\n"
            "  check:\n"
            "    runs-on: ubuntu-latest\n"
        )

        status, output = self.run_checker()

        self.assertEqual(status, 2)
        self.assertIn(
            "INCOMPLETE",
            output,
        )
        self.assertIn(
            "workflow parsing",
            output,
        )

    def test_non_merge_group_workflow_is_not_scanned(self) -> None:
        self.write_workflow(
            """name: PR-only workflow

on:
  pull_request:
    types:
      - opened

jobs:
  check:
    name: Payload dependency check
    runs-on: ubuntu-latest
    steps:
      - name: Check
        env:
          PR_BODY: ${{ github.event.pull_request.body }}
        run: echo test
"""
        )

        status, output = self.run_checker()

        self.assertEqual(status, 0)
        self.assertNotIn(
            "PAYLOAD_DEPENDENCY",
            output,
        )

    def test_head_sha_bound_to_github_sha_is_not_detected(self) -> None:
        self.write_workflow(
            workflow_with_step(
                "        env:\n"
                "          HEAD_SHA: ${{ github.sha }}\n"
                "        run: echo test\n"
            )
        )

        status, output = self.run_checker()

        self.assertEqual(status, 0)
        self.assertNotIn(
            "PAYLOAD_DEPENDENCY",
            output,
        )

    def test_head_sha_bound_to_pull_request_field_is_detected(self) -> None:
        self.write_workflow(
            workflow_with_step(
                "        env:\n"
                "          HEAD_SHA: ${{ github.event.pull_request.head.sha }}\n"
                "        run: echo test\n"
            )
        )

        status, output = self.run_checker()

        self.assertEqual(status, 1)
        self.assertIn(
            "HEAD_SHA",
            output,
        )

    def test_base_sha_bound_to_pull_request_field_is_detected(self) -> None:
        self.write_workflow(
            workflow_with_step(
                "        env:\n"
                "          BASE_SHA: ${{ github.event.pull_request.base.sha }}\n"
                "        run: echo test\n"
            )
        )

        status, output = self.run_checker()

        self.assertEqual(status, 1)
        self.assertIn(
            "BASE_SHA",
            output,
        )

    def test_gh_pr_view_is_detected(self) -> None:
        self.write_workflow(
            workflow_with_step(
                "        run: gh pr view 123 --json body\n"
            )
        )

        status, output = self.run_checker()

        self.assertEqual(status, 1)
        self.assertIn(
            "gh pr view",
            output,
        )

    def test_pull_requests_rest_path_is_detected(self) -> None:
        self.write_workflow(
            workflow_with_step(
                '        run: curl "$API/repos/example/pulls/123"\n'
            )
        )

        status, output = self.run_checker()

        self.assertEqual(status, 1)
        self.assertIn(
            "pulls/<number>",
            output,
        )

    def test_duplicate_token_on_same_line_is_reported_once(self) -> None:
        self.write_workflow(
            workflow_with_step(
                "        run: echo ${{ github.event.pull_request.number }} "
                "&& echo ${{ github.event.pull_request.title }}\n"
            )
        )

        status, output = self.run_checker()

        self.assertEqual(status, 1)
        self.assertEqual(
            output.count("PAYLOAD_DEPENDENCY"),
            1,
        )

    def test_multiple_jobs_are_scanned_independently(self) -> None:
        self.write_workflow(
            """name: Payload fixture

on:
  merge_group:
    types:
      - checks_requested

jobs:
  first:
    name: Payload dependency check
    runs-on: ubuntu-latest
    steps:
      - run: echo ${{ github.head_ref }}
  second:
    name: Payload dependency check
    runs-on: ubuntu-latest
    steps:
      - run: echo ${{ github.head_ref }}
"""
        )

        status, output = self.run_checker()

        self.assertEqual(status, 1)
        self.assertEqual(
            output.count("PAYLOAD_DEPENDENCY"),
            2,
        )

    def test_empty_allowlist_is_valid(self) -> None:
        self.write_workflow(
            workflow_with_step(
                "        run: echo ok\n"
            )
        )

        self.write_allowlist([])

        status, output = self.run_checker()

        self.assertEqual(status, 0)
        self.assertIn(
            "PASS",
            output,
        )

    def test_missing_workflow_directory_is_incomplete(self) -> None:
        self.workflow_dir.rmdir()

        status, output = self.run_checker()

        self.assertEqual(status, 2)
        self.assertIn(
            "INCOMPLETE",
            output,
        )

    def test_empty_workflow_directory_is_incomplete(self) -> None:
        status, output = self.run_checker()

        self.assertEqual(status, 2)
        self.assertIn(
            "no workflow files found",
            output,
        )

    def test_allowlist_expiring_today_is_still_valid(self) -> None:
        self.write_workflow(
            workflow_with_step(
                "        env:\n"
                "          PR_BODY: ${{ github.event.pull_request.body }}\n"
                "        run: echo test\n"
            )
        )

        self.write_allowlist([
            self.allowlist_entry(
                expires_on="2026-11-30"
            )
        ])

        status, output = self.run_checker()

        self.assertEqual(status, 0)
        self.assertNotIn(
            "ALLOWLIST_EXPIRED",
            output,
        )

    def test_invalid_allowlist_is_incomplete(self) -> None:
        self.write_workflow(
            workflow_with_step(
                "        run: echo ok\n"
            )
        )

        self.allowlist_file.write_text(
            "entries:\n"
            "  - job: check\n"
            "    token: PR_BODY\n",
            encoding="utf-8",
        )

        status, output = self.run_checker()

        self.assertEqual(status, 2)
        self.assertIn(
            "missing fields",
            output,
        )

    def test_pull_request_head_sha_or_merge_group_fallback_passes(self) -> None:
        self.write_workflow(
            workflow_with_step(
                "        run: echo ${{ github.event.pull_request.head.sha || github.event.merge_group.head_sha }}\n"
            )
        )

        status, output = self.run_checker()

        self.assertEqual(status, 0)
        self.assertIn(
            "MERGE GROUP PAYLOAD DEPENDENCIES: PASS",
            output,
        )
        self.assertNotIn(
            "PAYLOAD_DEPENDENCY",
            output,
        )

    def test_head_sha_environment_with_merge_group_fallback_passes(self) -> None:
        self.write_workflow(
            workflow_with_step(
                "        env:\n"
                "          HEAD_SHA: ${{ github.event.pull_request.head.sha || github.event.merge_group.head_sha }}\n"
                "        run: echo test\n"
            )
        )

        status, output = self.run_checker()

        self.assertEqual(status, 0)
        self.assertNotIn(
            "PAYLOAD_DEPENDENCY",
            output,
        )

    def test_pull_request_base_sha_or_merge_group_fallback_passes(self) -> None:
        self.write_workflow(
            workflow_with_step(
                "        run: echo ${{ github.event.pull_request.base.sha || github.event.merge_group.base_sha }}\n"
            )
        )

        status, output = self.run_checker()

        self.assertEqual(status, 0)
        self.assertNotIn(
            "PAYLOAD_DEPENDENCY",
            output,
        )

    def test_pull_request_reference_without_fallback_is_violation(self) -> None:
        self.write_workflow(
            workflow_with_step(
                "        run: echo ${{ github.event.pull_request.head.sha }}\n"
            )
        )

        status, output = self.run_checker()

        self.assertEqual(status, 1)
        self.assertIn(
            "PAYLOAD_DEPENDENCY",
            output,
        )
        self.assertIn(
            "github.event.pull_request",
            output,
        )

    def test_parallel_merge_group_expression_does_not_protect_pr_reference(self) -> None:
        self.write_workflow(
            workflow_with_step(
                "        run: echo ${{ github.event.pull_request.head.sha }} ${{ github.event.merge_group.head_sha }}\n"
            )
        )

        status, output = self.run_checker()

        self.assertEqual(status, 1)
        self.assertIn(
            "PAYLOAD_DEPENDENCY",
            output,
        )
        self.assertIn(
            "github.event.pull_request",
            output,
        )

    def test_ternary_merge_group_fallback_passes(self) -> None:
        self.write_workflow(
            workflow_with_step(
                '        run: "echo ${{ github.event_name == \'pull_request\' ? github.event.pull_request.head.sha : github.event.merge_group.head_sha }}"\n'
            )
        )

        status, output = self.run_checker()

        self.assertEqual(status, 0)
        self.assertNotIn(
            "PAYLOAD_DEPENDENCY",
            output,
        )


if __name__ == "__main__":
    unittest.main()
