#!/usr/bin/env python3
"""Unit tests for PR context resolution.

All GitHub API interactions are replaced with an injected fetcher.
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import pr_context


HEAD_SHA = "a" * 40
BASE_SHA = "b" * 40
PR_BASE_SHA = "c" * 40


class PrContextTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.event_path = os.path.join(
            self.tempdir.name,
            "event.json",
        )

        self.env = {
            "GITHUB_EVENT_PATH": self.event_path,
            "GITHUB_EVENT_NAME": "pull_request",
            "GITHUB_REPOSITORY": "oahcom/AiMemoryBrainArchitecture",
            "GITHUB_TOKEN": "test-token",
        }

        self.environment = mock.patch.dict(
            os.environ,
            self.env,
            clear=True,
        )
        self.environment.start()

        self.fetch_calls = []
        self.sleep_calls = []
        self.responses = []

        self.fetcher_patch = mock.patch.object(
            pr_context,
            "HTTP_FETCHER",
            self.fake_fetcher,
        )
        self.sleep_patch = mock.patch.object(
            pr_context,
            "SLEEP",
            self.fake_sleep,
        )

        self.fetcher_patch.start()
        self.sleep_patch.start()

    def tearDown(self) -> None:
        self.sleep_patch.stop()
        self.fetcher_patch.stop()
        self.environment.stop()
        self.tempdir.cleanup()

    def write_payload(self, payload: dict) -> None:
        with open(
            self.event_path,
            "w",
            encoding="utf-8",
        ) as handle:
            json.dump(payload, handle)

    def set_merge_group(self) -> None:
        os.environ["GITHUB_EVENT_NAME"] = "merge_group"

    def fake_fetcher(
        self,
        url,
        headers,
        context,
        timeout,
    ):
        self.fetch_calls.append(
            (url, headers, context, timeout)
        )

        if not self.responses:
            raise AssertionError("unexpected HTTP fetch")

        return self.responses.pop(0)

    def fake_sleep(self, seconds: int) -> None:
        self.sleep_calls.append(seconds)

    def associated_pull(
        self,
        number: int = 123,
        body: str = "documentation changes",
        head_sha: str = HEAD_SHA,
        head_ref: str | None = "feat/queue-member",
        base_sha: str = PR_BASE_SHA,
        merge_commit_sha: str | None = None,
    ) -> dict:
        head: dict[str, object] = {"sha": head_sha}
        if head_ref is not None:
            head["ref"] = head_ref
        return {
            "number": number,
            "body": body,
            "merge_commit_sha": merge_commit_sha,
            "base": {
                "sha": base_sha,
            },
            "head": head,
        }

    def response(self, status: int, value) -> tuple[int, bytes]:
        if isinstance(value, bytes):
            raw = value
        else:
            raw = json.dumps(value).encode("utf-8")

        return status, raw

    def test_pull_request_uses_injected_and_payload_values_without_http(
        self,
    ) -> None:
        payload = {
            "pull_request": {
                "number": 123,
                "body": "payload body",
                "base": {"sha": BASE_SHA},
                "head": {"sha": HEAD_SHA},
            }
        }

        self.write_payload(payload)

        # The injected values take priority independently.
        os.environ["PR_NUMBER"] = "456"
        os.environ["PR_BODY"] = "injected body"
        os.environ["HEAD_SHA"] = "e" * 40

        injected_result = pr_context.resolve_context()

        self.assertEqual(
            injected_result,
            {
                "PR_NUMBER": "456",
                "PR_BODY": "injected body",
                "BASE_SHA": BASE_SHA,
                "HEAD_SHA": "e" * 40,
            },
        )

        # Without injected values, the event payload supplies all four.
        for field in (
            "PR_NUMBER",
            "PR_BODY",
            "BASE_SHA",
            "HEAD_SHA",
        ):
            os.environ.pop(field, None)

        payload_result = pr_context.resolve_context()

        self.assertEqual(
            payload_result,
            {
                "PR_NUMBER": "123",
                "PR_BODY": "payload body",
                "BASE_SHA": BASE_SHA,
                "HEAD_SHA": HEAD_SHA,
            },
        )

        self.assertEqual(len(self.fetch_calls), 0)

    def test_merge_group_resolves_associated_pull_request(self) -> None:
        self.set_merge_group()

        self.write_payload(
            {
                "merge_group": {
                    "base_sha": BASE_SHA,
                    "head_sha": HEAD_SHA,
                }
            }
        )

        self.responses = [
            self.response(
                200,
                [
                    self.associated_pull(
                        number=123,
                        body="queue member body",
                    )
                ],
            )
        ]

        result = pr_context.resolve_context()

        self.assertEqual(
            result,
            {
                "PR_NUMBER": "123",
                "PR_BODY": "queue member body",
                "BASE_SHA": BASE_SHA,
                "HEAD_SHA": HEAD_SHA,
                "PR_HEAD_REF": "feat/queue-member",
            },
        )

        self.assertEqual(len(self.fetch_calls), 1)
        self.assertIn(
            f"/commits/{HEAD_SHA}/pulls",
            self.fetch_calls[0][0],
        )

    def test_merge_group_resolves_associated_pull_request_head_ref(self) -> None:
        self.set_merge_group()
        self.write_payload(
            {
                "merge_group": {
                    "base_sha": BASE_SHA,
                    "head_sha": HEAD_SHA,
                    "head_ref": "refs/heads/gh-readonly-queue/release/2026-12-14/pr-3929-abc",
                }
            }
        )
        assoc = self.associated_pull(number=123, body="queue member body")
        assoc["head"]["ref"] = "rollup/2026-12-14-batch"
        self.responses = [self.response(200, [assoc])]

        result = pr_context.resolve_context()
        self.assertEqual(result["PR_HEAD_REF"], "rollup/2026-12-14-batch")

        env_file = Path(self.tempdir.name) / "github.env"
        os.environ["GITHUB_ENV"] = str(env_file)
        pr_context.write_github_env(result)
        env_text = env_file.read_text(encoding="utf-8")
        self.assertIn("PR_HEAD_REF=rollup/2026-12-14-batch\n", env_text)

    def test_merge_group_invalid_associated_head_ref_fails_closed(self) -> None:
        self.set_merge_group()
        self.write_payload(
            {
                "merge_group": {
                    "base_sha": BASE_SHA,
                    "head_sha": HEAD_SHA,
                    "head_ref": "refs/heads/gh-readonly-queue/release/2026-12-14/pr-3929-abc",
                }
            }
        )
        assoc = self.associated_pull(number=123, body="queue member body")
        assoc["head"]["ref"] = "   "
        self.responses = [self.response(200, [assoc])]

        with self.assertRaisesRegex(
            pr_context.PrContextError,
            "associated pull request head.ref is missing or invalid",
        ):
            pr_context.resolve_context()

    def test_merge_group_missing_associated_head_ref_fails_closed(self) -> None:
        self.set_merge_group()
        self.write_payload(
            {
                "merge_group": {
                    "base_sha": BASE_SHA,
                    "head_sha": HEAD_SHA,
                    "head_ref": "refs/heads/gh-readonly-queue/release/2026-12-14/pr-3929-abc",
                }
            }
        )
        assoc = self.associated_pull(
            number=123, body="queue member body", head_ref=None
        )
        self.responses = [self.response(200, [assoc])]

        with self.assertRaisesRegex(
            pr_context.PrContextError,
            "associated pull request head.ref is missing or invalid",
        ):
            pr_context.resolve_context()

    def test_zero_associated_pulls_fails_closed(self) -> None:
        self.set_merge_group()

        self.write_payload(
            {
                "merge_group": {
                    "base_sha": BASE_SHA,
                    "head_sha": HEAD_SHA,
                }
            }
        )

        self.responses = [
            self.response(200, [])
        ]

        with self.assertRaises(pr_context.PrContextError):
            pr_context.resolve_context()

        # The CLI must expose the failure as exit 2.
        stderr = io.StringIO()

        with contextlib.redirect_stderr(stderr):
            self.assertEqual(
                pr_context.main(["--json"]),
                2,
            )

        self.assertIn("::error::", stderr.getvalue())

    def test_multiple_unmatched_associated_pulls_fail_closed(
        self,
    ) -> None:
        self.set_merge_group()

        self.write_payload(
            {
                "merge_group": {
                    "base_sha": BASE_SHA,
                    "head_sha": HEAD_SHA,
                }
            }
        )

        self.responses = [
            self.response(
                200,
                [
                    self.associated_pull(
                        number=123,
                        head_sha="1" * 40,
                        merge_commit_sha="2" * 40,
                    ),
                    self.associated_pull(
                        number=456,
                        head_sha="3" * 40,
                        merge_commit_sha="4" * 40,
                    ),
                ],
            )
        ]

        with self.assertRaises(pr_context.PrContextError):
            pr_context.resolve_context()

    def test_http_401_fails_closed(self) -> None:
        self.set_merge_group()

        self.write_payload(
            {
                "merge_group": {
                    "base_sha": BASE_SHA,
                    "head_sha": HEAD_SHA,
                }
            }
        )

        self.responses = [
            self.response(
                401,
                {"message": "Bad credentials"},
            )
        ]

        with self.assertRaises(pr_context.PrContextError):
            pr_context.resolve_context()

        self.assertEqual(len(self.fetch_calls), 1)
        self.assertEqual(self.sleep_calls, [])

    def test_rate_limit_retries_three_times_then_fails(self) -> None:
        self.set_merge_group()

        self.write_payload(
            {
                "merge_group": {
                    "base_sha": BASE_SHA,
                    "head_sha": HEAD_SHA,
                }
            }
        )

        rate_limited = self.response(
            403,
            {"message": "API rate limit exceeded"},
        )

        self.responses = [
            rate_limited,
            rate_limited,
            rate_limited,
            rate_limited,
        ]

        with self.assertRaises(pr_context.PrContextError):
            pr_context.resolve_context()

        self.assertEqual(
            self.sleep_calls,
            [5, 15, 45],
        )
        self.assertEqual(len(self.fetch_calls), 4)

    def test_empty_body_is_valid_when_pull_request_exists(self) -> None:
        self.set_merge_group()

        self.write_payload(
            {
                "merge_group": {
                    "base_sha": BASE_SHA,
                    "head_sha": HEAD_SHA,
                }
            }
        )

        self.responses = [
            self.response(
                200,
                [
                    self.associated_pull(
                        number=789,
                        body="",
                    )
                ],
            )
        ]

        result = pr_context.resolve_context()

        self.assertEqual(result["PR_NUMBER"], "789")
        self.assertEqual(result["PR_BODY"], "")
        self.assertEqual(result["BASE_SHA"], BASE_SHA)
        self.assertEqual(result["HEAD_SHA"], HEAD_SHA)

        # An empty body is valid only because an associated PR was found.
        self.assertEqual(len(self.fetch_calls), 1)

    def test_pull_request_live_pr_fetches_live_body(self) -> None:
        self.write_payload(
            {
                "pull_request": {
                    "number": 123,
                    "body": "stale-body",
                    "base": {"sha": BASE_SHA},
                    "head": {"sha": HEAD_SHA},
                }
            }
        )
        self.responses = [
            self.response(
                200,
                self.associated_pull(number=123, body="live-body"),
            )
        ]
        os.environ["PR_BODY"] = "stale-env-body"

        result = pr_context.resolve_context(live_pr=True)

        self.assertEqual(result["PR_BODY"], "live-body")
        self.assertEqual(len(self.fetch_calls), 1)

    def test_pull_request_live_pr_fails_closed_on_api_error(self) -> None:
        self.write_payload(
            {
                "pull_request": {
                    "number": 123,
                    "body": "stale-body",
                    "base": {"sha": BASE_SHA},
                    "head": {"sha": HEAD_SHA},
                }
            }
        )
        self.responses = [
            self.response(404, {"message": "not found"})
        ]

        with self.assertRaises(pr_context.PrContextError):
            pr_context.resolve_context(live_pr=True)

    def test_pull_request_retries_abuse_detection_403(self) -> None:
        pull_request = self.associated_pull(
            number=123,
            body="live-body",
        )
        self.responses = [
            (403, b"blocked"),
            self.response(200, pull_request),
        ]

        result = pr_context._fetch_pull_request("123")

        self.assertEqual(result, pull_request)
        self.assertEqual(self.sleep_calls, [5])
        self.assertEqual(len(self.fetch_calls), 2)

    def test_pull_request_403_retries_exhausted(self) -> None:
        self.responses = [
            (403, b"blocked"),
            (403, b"blocked"),
            (403, b"blocked"),
            (403, b"blocked"),
        ]

        with self.assertRaisesRegex(
            pr_context.PrContextError,
            "HTTP 403",
        ):
            pr_context._fetch_pull_request("123")

        self.assertEqual(self.sleep_calls, [5, 15, 45])
        self.assertEqual(len(self.fetch_calls), 4)

    def test_pull_request_401_fails_without_retry(self) -> None:
        self.responses = [
            self.response(401, {"message": "Bad credentials"}),
        ]

        with self.assertRaisesRegex(
            pr_context.PrContextError,
            "HTTP 401",
        ):
            pr_context._fetch_pull_request("123")

        self.assertEqual(self.sleep_calls, [])
        self.assertEqual(len(self.fetch_calls), 1)

    def test_workflow_step_resolves_pr_context_from_payload(self) -> None:
        # The workflow must not add a REST read of the PR body: the extra
        # GET /pulls/{n} 403s under the installation token's secondary rate
        # limit, and bind_gov_doc_001_input.py reads the live body over
        # GraphQL and fails closed (exit 3) when it differs from the capture.
        workflow = (
            Path(__file__).resolve().parents[2]
            / ".github"
            / "workflows"
            / "bilingual-docs.yml"
        ).read_text(encoding="utf-8")

        lines = workflow.splitlines()
        start = next(
            index
            for index, line in enumerate(lines)
            if line.strip() == "- name: Resolve current PR context"
        )

        step: list[str] = []
        for line in lines[start:]:
            if step and line.startswith("      - name:"):
                break
            step.append(line)

        run_line = next(
            line for line in step if line.strip().startswith("run:")
        )

        self.assertIn("pr_context.py", run_line)
        self.assertIn("--github-env", run_line)
        self.assertNotIn("--live-pr", run_line)
        self.assertIn("bind_gov_doc_001_input.py capture", workflow)

    def test_pull_request_default_body_comes_from_payload(self) -> None:
        self.write_payload(
            {
                "pull_request": {
                    "number": 123,
                    "body": "payload-body",
                    "base": {"sha": BASE_SHA},
                    "head": {"sha": HEAD_SHA},
                }
            }
        )

        result = pr_context.resolve_context()

        self.assertEqual(result["PR_BODY"], "payload-body")
        self.assertEqual(self.fetch_calls, [])

    def test_rerun_ignores_frozen_payload_body(self) -> None:
        self.write_payload(
            {
                "pull_request": {
                    "number": 123,
                    "body": "body frozen at event time",
                    "base": {"sha": BASE_SHA},
                    "head": {"sha": HEAD_SHA},
                }
            }
        )
        os.environ["GITHUB_RUN_ATTEMPT"] = "2"

        # Without --live-pr the payload body is what capture hashes; finalize
        # still re-reads the live body over GraphQL and exits 3 on a change,
        # so a rerun after an edit fails closed instead of silently passing.
        self.assertEqual(
            pr_context.resolve_context()["PR_BODY"],
            "body frozen at event time",
        )

        self.responses = [
            self.response(
                200,
                self.associated_pull(number=123, body="current body"),
            )
        ]

        self.assertEqual(
            pr_context.resolve_context(live_pr=True)["PR_BODY"],
            "current body",
        )


class PushContextTests(unittest.TestCase):
    """push events: changed set from before/after, and no PR body at all."""

    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.root = Path(self.tempdir.name)
        self.event_path = self.root / "event.json"
        self.env_file = self.root / "github_env.txt"

        self.git("init", "-q")
        self.git("config", "user.email", "push@example.invalid")
        self.git("config", "user.name", "push-test")
        self.git("config", "commit.gpgsign", "false")

        self.base = self.commit("seed.txt", "seed\n", "seed")

        self.environment = mock.patch.dict(
            os.environ,
            {
                "GITHUB_EVENT_PATH": str(self.event_path),
                "GITHUB_EVENT_NAME": "push",
                "GITHUB_REPOSITORY": "oahcom/AiMemoryBrainArchitecture",
                # clear=True drops PATH, and the fixture needs git to build
                # its commits.
                "PATH": os.environ.get("PATH", ""),
                "SystemRoot": os.environ.get("SystemRoot", ""),
            },
            clear=True,
        )
        self.environment.start()

        self.root_patch = mock.patch.object(
            pr_context,
            "REPO_ROOT",
            self.root,
        )
        self.root_patch.start()

    def tearDown(self) -> None:
        self.root_patch.stop()
        self.environment.stop()
        self.tempdir.cleanup()

    def git(self, *args: str) -> str:
        result = subprocess.run(
            ["git", "-C", str(self.root), *args],
            check=True,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
        )
        return result.stdout.strip()

    def commit(self, path: str, content: str, message: str) -> str:
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8", newline="\n")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)
        return self.git("rev-parse", "HEAD")

    def write_payload(self, payload: dict) -> None:
        self.event_path.write_text(
            json.dumps(payload),
            encoding="utf-8",
        )

    def test_push_resolves_changed_paths_and_has_no_body(self) -> None:
        head = self.commit(
            "00-governance/policy.md",
            "# policy\n",
            "add policy",
        )
        self.commit("seed.txt", "seed changed\n", "touch seed")

        self.write_payload({"before": self.base, "after": self.git("rev-parse", "HEAD")})

        push = pr_context.resolve_push_context(
            json.loads(self.event_path.read_text(encoding="utf-8"))
        )
        self.assertEqual(
            push["changed_paths"],
            ["00-governance/policy.md", "seed.txt"],
        )
        self.assertIsNone(push["pr_body"])

        result = pr_context.resolve_context()
        self.assertEqual(result["PR_BODY"], "")
        self.assertEqual(result["BASE_SHA"], self.base)
        self.assertEqual(result["HEAD_SHA"], self.git("rev-parse", "HEAD"))
        self.assertEqual(len(result["changed_paths"]), 2)
        self.assertNotIn("PR_NUMBER", result)

        # The env file carries no invented PR_NUMBER for a push.
        os.environ["GITHUB_ENV"] = str(self.env_file)
        self.assertEqual(pr_context.main(["--github-env"]), 0)
        written = self.env_file.read_text(encoding="utf-8")
        self.assertIn("PR_BODY=\n", written)
        self.assertNotIn("PR_NUMBER=", written)
        self.assertTrue(head)

    def test_push_branch_creation_degrades_to_after_parent(self) -> None:
        self.commit(
            "00-governance/policy.md",
            "# policy\n",
            "add policy",
        )
        head = self.git("rev-parse", "HEAD")

        self.write_payload({"before": pr_context.ZERO_SHA, "after": head})

        result = pr_context.resolve_context()

        self.assertEqual(result["BASE_SHA"], self.base)
        self.assertEqual(result["HEAD_SHA"], head)
        self.assertEqual(
            result["changed_paths"],
            ["00-governance/policy.md"],
        )

    def test_push_without_body_fails_closed_on_normative_change(self) -> None:
        self.commit(
            "00-governance/policy.md",
            "# policy\n",
            "add policy",
        )
        self.write_payload(
            {
                "before": self.base,
                "after": self.git("rev-parse", "HEAD"),
            }
        )

        # A stray PR_BODY is not trusted on push: the event cannot carry one.
        os.environ["PR_BODY"] = "BILINGUAL-MANIFEST: COMPLETE"

        result = pr_context.resolve_context()

        self.assertEqual(result["PR_BODY"], "")

        # The real gate judges that empty body: normative change + no COMPLETE
        # manifest + no approved exception is a failure, not a skip.
        spec = importlib.util.spec_from_file_location(
            "check_bilingual_docs_for_push_mode",
            Path(__file__).resolve().parents[1] / "check_bilingual_docs.py",
        )
        self.assertIsNotNone(spec)
        self.assertIsNotNone(spec.loader)
        gate = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(gate)

        complete, exception = gate.manifest_status(result["PR_BODY"])
        self.assertFalse(complete)
        self.assertFalse(exception)

        errors = gate.declaration_errors(
            set(result["changed_paths"]),
            complete,
            exception,
        )
        self.assertTrue(errors)
        self.assertIn("BILINGUAL-MANIFEST: COMPLETE", errors[0])

    def test_unknown_event_type_still_fails_closed(self) -> None:
        os.environ["GITHUB_EVENT_NAME"] = "workflow_dispatch"
        self.write_payload({})

        with self.assertRaises(pr_context.PrContextError):
            pr_context.resolve_context()

        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            self.assertEqual(pr_context.main(["--json"]), 2)

        self.assertIn("unsupported GitHub event type", stderr.getvalue())

    def test_push_non_empty_merge_commit_resolves_changed_paths(self) -> None:
        default_branch = self.git("rev-parse", "--abbrev-ref", "HEAD")
        self.git("checkout", "-q", "-b", "side-branch")
        self.commit("side.txt", "from side\n", "side change")
        self.git("checkout", "-q", default_branch)
        before = self.commit("main.txt", "from main\n", "main change")
        self.git("merge", "--no-ff", "-q", "-m", "merge side-branch", "side-branch")
        merge_sha = self.git("rev-parse", "HEAD")

        self.write_payload({"before": before, "after": merge_sha})

        result = pr_context.resolve_context()
        self.assertEqual(result["BASE_SHA"], before)
        self.assertEqual(result["HEAD_SHA"], merge_sha)
        self.assertEqual(result["changed_paths"], ["side.txt"])
        self.assertEqual(result["PR_BODY"], "")

    def test_push_verified_empty_diff_merge_commit_resolves_cleanly(self) -> None:
        default_branch = self.git("rev-parse", "--abbrev-ref", "HEAD")
        self.git("checkout", "-q", "-b", "main-sync")
        self.commit("shared.txt", "identical content\n", "commit on main-sync")
        self.git("checkout", "-q", default_branch)
        before = self.commit("shared.txt", "identical content\n", "same content on release")
        self.git("merge", "--no-ff", "-q", "-m", "chore(release-train): merge main", "main-sync")
        merge_sha = self.git("rev-parse", "HEAD")

        self.assertNotEqual(before, merge_sha)
        self.assertEqual(self.git("diff", "--name-only", before, merge_sha), "")

        # Case 1: explicit before/after push payload.
        self.write_payload({"before": before, "after": merge_sha})
        result = pr_context.resolve_context()
        self.assertEqual(result["BASE_SHA"], before)
        self.assertEqual(result["HEAD_SHA"], merge_sha)
        self.assertEqual(result["changed_paths"], [])
        self.assertEqual(result["PR_BODY"], "")

        # Case 2: branch-creation push (ZERO_SHA before) degrades to after^..after.
        self.write_payload({"before": pr_context.ZERO_SHA, "after": merge_sha})
        branch_create_result = pr_context.resolve_context()
        self.assertEqual(branch_create_result["BASE_SHA"], before)
        self.assertEqual(branch_create_result["HEAD_SHA"], merge_sha)
        self.assertEqual(branch_create_result["changed_paths"], [])

    def test_push_missing_after_commit_fails_closed(self) -> None:
        self.commit("seed.txt", "second commit\n", "second")
        missing_sha = "f" * 40
        self.write_payload({"before": self.base, "after": missing_sha})

        with self.assertRaises(pr_context.PrContextError) as ctx:
            pr_context.resolve_context()
        self.assertIn("does not exist", str(ctx.exception))

        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            self.assertEqual(pr_context.main(["--json"]), 2)

    def test_push_invalid_sha_and_identical_before_after_fail_closed(self) -> None:
        head = self.commit("seed.txt", "second commit\n", "second")

        self.write_payload({"before": "not-a-sha", "after": head})
        with self.assertRaises(pr_context.PrContextError):
            pr_context.resolve_context()

        self.write_payload({"before": head, "after": head})
        with self.assertRaises(pr_context.PrContextError) as ctx:
            pr_context.resolve_context()
        self.assertIn("identical", str(ctx.exception))

    def test_push_root_commit_without_parent_fails_closed(self) -> None:
        self.write_payload({"before": pr_context.ZERO_SHA, "after": self.base})
        with self.assertRaises(pr_context.PrContextError):
            pr_context.resolve_context()

    def test_push_force_push_rollback_fails_closed(self) -> None:
        # HEAD (after) is an ancestor of BASE (before), so three-dot
        # before...after is empty while two-dot before..after is non-empty.
        newer = self.commit("00-governance/rollback.md", "# rollback\n", "add doc")
        self.assertEqual(
            self.git("diff", "--name-only", f"{newer}...{self.base}"),
            "",
        )
        self.assertEqual(
            self.git("diff", "--name-only", newer, self.base),
            "00-governance/rollback.md",
        )
        self.write_payload({"before": newer, "after": self.base})

        with self.assertRaises(pr_context.PrContextError) as ctx:
            pr_context.resolve_context()
        self.assertIn("not an ancestor", str(ctx.exception))

        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            self.assertEqual(pr_context.main(["--json"]), 2)
        self.assertIn("not an ancestor", stderr.getvalue())

    def test_push_non_merge_allow_empty_commit_fails_closed(self) -> None:
        before = self.commit("seed.txt", "before empty\n", "before empty")
        self.git("commit", "--allow-empty", "-q", "-m", "non-merge empty commit")
        empty_head = self.git("rev-parse", "HEAD")
        self.assertEqual(
            len(self.git("rev-list", "--parents", "-n", "1", empty_head).split()),
            2,
        )
        self.assertEqual(self.git("diff", "--name-only", before, empty_head), "")

        # Case 1: explicit before/after payload.
        self.write_payload({"before": before, "after": empty_head})
        with self.assertRaises(pr_context.PrContextError) as ctx:
            pr_context.resolve_context()
        self.assertIn("not a verified merge commit", str(ctx.exception))

        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            self.assertEqual(pr_context.main(["--json"]), 2)

        # Case 2: branch-creation push (ZERO_SHA) degrades to after^..after and
        # still rejects a non-merge --allow-empty commit.
        self.write_payload({"before": pr_context.ZERO_SHA, "after": empty_head})
        with self.assertRaises(pr_context.PrContextError) as ctx:
            pr_context.resolve_context()
        self.assertIn("not a verified merge commit", str(ctx.exception))

    def test_pull_request_empty_diff_merge_not_exempted_from_gate(self) -> None:
        default_branch = self.git("rev-parse", "--abbrev-ref", "HEAD")
        self.git("checkout", "-q", "-b", "main-sync")
        self.commit("shared.txt", "identical content\n", "commit on main-sync")
        self.git("checkout", "-q", default_branch)
        before = self.commit("shared.txt", "identical content\n", "same on base")
        self.git("merge", "--no-ff", "-q", "-m", "merge main-sync", "main-sync")
        merge_sha = self.git("rev-parse", "HEAD")

        os.environ["GITHUB_EVENT_NAME"] = "pull_request"
        self.write_payload(
            {
                "pull_request": {
                    "number": 4164,
                    "body": "",
                    "base": {"sha": before},
                    "head": {"sha": merge_sha},
                }
            }
        )
        result = pr_context.resolve_context()
        self.assertEqual(result["BASE_SHA"], before)
        self.assertEqual(result["HEAD_SHA"], merge_sha)
        self.assertNotIn("changed_paths", result)

        spec = importlib.util.spec_from_file_location(
            "check_bilingual_docs_for_pr_empty_merge",
            Path(__file__).resolve().parents[1] / "check_bilingual_docs.py",
        )
        self.assertIsNotNone(spec)
        self.assertIsNotNone(spec.loader)
        gate = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(gate)

        with (
            mock.patch.object(gate, "ROOT", self.root),
            mock.patch.dict(
                os.environ,
                {
                    "GITHUB_EVENT_NAME": "pull_request",
                    "BASE_SHA": result["BASE_SHA"],
                    "HEAD_SHA": result["HEAD_SHA"],
                },
            ),
        ):
            self.assertEqual(gate.changed_status(), {})
            self.assertFalse(gate._is_verified_empty_push_range())


if __name__ == "__main__":
    unittest.main()
