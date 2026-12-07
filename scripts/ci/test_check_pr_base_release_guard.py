#!/usr/bin/env python3
"""Unit tests for check_pr_base_release_guard.py."""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import check_pr_base_release_guard as guard


SHA = "a" * 40
ACTIVE = "release/2026-12-07"
REPO = "oahcom/AiMemoryBrainArchitecture"


def ref(branch: str) -> str:
    return f"{SHA}\trefs/heads/{branch}"


def make_event(
    base: str = "main",
    head: str = "feature/example",
    number: int = 42,
    labels: list[str] | None = None,
    head_repo: str | None = REPO,
) -> dict:
    head_metadata = {"ref": head}
    if head_repo is not None:
        head_metadata["repo"] = {"full_name": head_repo}
    return {
        "pull_request": {
            "number": number,
            "base": {"ref": base, "repo": {"full_name": REPO}},
            "head": head_metadata,
            "labels": [{"name": x} for x in (labels or [])],
        }
    }


class GuardTests(unittest.TestCase):

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.event_path = Path(self.temp.name) / "event.json"
        self.summary_path = Path(self.temp.name) / "summary.md"

    def run_guard(
        self,
        event: dict | str,
        refs: str = "",
        git_error: Exception | None = None,
    ) -> tuple[int, str, str]:
        if isinstance(event, str):
            self.event_path.write_text(event, encoding="utf-8")
        else:
            self.event_path.write_text(
                json.dumps(event), encoding="utf-8"
            )

        completed = subprocess.CompletedProcess(
            args=["git"],
            returncode=0,
            stdout=refs,
            stderr="",
        )

        with patch.dict(
            os.environ,
            {"GITHUB_STEP_SUMMARY": str(self.summary_path)},
        ):
            with patch.object(
                guard.subprocess,
                "run",
                return_value=completed,
            ) as mocked:
                if git_error:
                    mocked.side_effect = git_error

                from contextlib import redirect_stdout, redirect_stderr
                from io import StringIO

                stdout = StringIO()
                stderr = StringIO()

                with redirect_stdout(stdout), redirect_stderr(stderr):
                    code = guard.main([str(self.event_path)])

                return code, stdout.getvalue(), stderr.getvalue()

    def test_latest_valid_date_and_invalid_names(self) -> None:
        output = "\n".join([
            ref("release/2026-12-04"),
            ref("release/2026-12-06"),
            ref(ACTIVE),
            ref("release/2026-02-30"),
            ref("release/hotfix"),
        ])

        parsed = guard.parse_remote_refs(output)

        self.assertEqual(parsed[0][1], ACTIVE)
        self.assertEqual(len(parsed), 3)
        self.assertEqual(parsed[0][0].isoformat(), "2026-12-07")

    def test_non_release_remote_ref_is_rejected(self) -> None:
        output = ref("feature/2026-12-31")

        with self.assertRaises(guard.MetadataError):
            guard.parse_remote_refs(output)

    def test_no_active_release_allows(self) -> None:
        code, out, err = self.run_guard(
            make_event(), ref("release/hotfix")
        )
        self.assertEqual(code, 0)
        self.assertIn("no valid active release", out)
        self.assertEqual(err, "")

    def test_daily_pr_to_main_is_blocked(self) -> None:
        code, out, err = self.run_guard(
            make_event(number=42), ref(ACTIVE)
        )
        self.assertEqual(code, 1)
        self.assertIn(
            "gh pr edit 42 --base release/2026-12-07", err
        )
        self.assertIn(ACTIVE, err)
        self.assertIn("allow-main-base", err)

    def test_allow_main_base_case_insensitive(self) -> None:
        for label in (
            "allow-main-base",
            "ALLOW-MAIN-BASE",
            " Allow-Main-Base ",
        ):
            with self.subTest(label=label):
                code, _, _ = self.run_guard(
                    make_event(labels=[label]), ref(ACTIVE)
                )
                self.assertEqual(code, 0)

    def test_release_promotion_is_allowed(self) -> None:
        for branch in (ACTIVE, "release/2026-12-06"):
            with self.subTest(branch=branch):
                code, out, _ = self.run_guard(
                    make_event(head=branch), ref(ACTIVE)
                )
                self.assertEqual(code, 0)
                self.assertIn("promotion", out)

    def test_release_promotion_repository_name_casefold(self) -> None:
        code, out, err = self.run_guard(
            make_event(
                head=ACTIVE,
                head_repo="OAHCOM/aimemorybrainarchitecture",
            ),
            ref(ACTIVE),
        )
        self.assertEqual(code, 0)
        self.assertIn("promotion", out)
        self.assertEqual(err, "")

    def test_release_hotfix_head_is_blocked(self) -> None:
        code, _, err = self.run_guard(
            make_event(head="release/hotfix"), ref(ACTIVE)
        )
        self.assertEqual(code, 1)
        self.assertIn("active release branch", err)

    def test_invalid_date_release_head_is_blocked(self) -> None:
        code, _, err = self.run_guard(
            make_event(head="release/2026-02-30"), ref(ACTIVE)
        )
        self.assertEqual(code, 1)
        self.assertIn("active release branch", err)

    def test_fork_release_head_is_blocked(self) -> None:
        code, _, err = self.run_guard(
            make_event(
                head=ACTIVE,
                head_repo="fork-owner/AiMemoryBrainArchitecture",
            ),
            ref(ACTIVE),
        )
        self.assertEqual(code, 1)
        self.assertIn("active release branch", err)

    def test_old_release_base_is_blocked_with_exact_rebase_command(self) -> None:
        code, _, err = self.run_guard(
            make_event(base="release/2026-12-06", number=81),
            ref("release/2026-12-06") + "\n" + ref(ACTIVE),
        )
        self.assertEqual(code, 1)
        self.assertIn("stale release base", err)
        self.assertIn("gh pr edit 81 --base release/2026-12-07", err)

    def test_active_release_base_is_allowed(self) -> None:
        code, out, err = self.run_guard(
            make_event(base=ACTIVE), ref(ACTIVE)
        )
        self.assertEqual(code, 0)
        self.assertIn("active release branch", out)
        self.assertEqual(err, "")

    def test_non_release_non_main_base_is_allowed_without_git(self) -> None:
        code, out, _ = self.run_guard(
            make_event(base="develop"),
            git_error=OSError("Git must not run"),
        )
        self.assertEqual(code, 0)
        self.assertIn("not main or a release branch", out)

    def test_whitespace_base_and_head_refs_fail_closed(self) -> None:
        events = (
            make_event(base=" main "),
            make_event(base="   "),
            make_event(head=" feature/example "),
            make_event(head="\t"),
        )
        for event in events:
            with self.subTest(event=event):
                code, _, err = self.run_guard(event)
                self.assertEqual(code, 2)
                self.assertIn("surrounding whitespace", err)

    def test_missing_head_repo_fails_closed(self) -> None:
        event = make_event(head=ACTIVE)
        del event["pull_request"]["head"]["repo"]
        code, _, err = self.run_guard(event, ref(ACTIVE))
        self.assertEqual(code, 2)
        self.assertIn("head.repo.full_name", err)

    def test_null_head_repo_fails_closed(self) -> None:
        event = make_event(head=ACTIVE)
        event["pull_request"]["head"]["repo"] = None
        code, _, err = self.run_guard(event, ref(ACTIVE))
        self.assertEqual(code, 2)
        self.assertIn("head.repo.full_name", err)

    def test_missing_head_repo_full_name_fails_closed(self) -> None:
        event = make_event(head=ACTIVE)
        event["pull_request"]["head"]["repo"] = {}
        code, _, err = self.run_guard(event, ref(ACTIVE))
        self.assertEqual(code, 2)
        self.assertIn("head.repo.full_name", err)

    def test_git_failure_is_fail_closed(self) -> None:
        code, _, err = self.run_guard(
            make_event(),
            git_error=subprocess.CalledProcessError(128, "git"),
        )
        self.assertEqual(code, 2)
        self.assertIn("infrastructure failure", err)

    def test_malformed_event_json_is_fail_closed(self) -> None:
        code, _, err = self.run_guard("{invalid json")
        self.assertEqual(code, 2)
        self.assertIn("event JSON", err)

    def test_missing_pull_request_metadata_is_fail_closed(self) -> None:
        code, _, err = self.run_guard({"action": "opened"})
        self.assertEqual(code, 2)
        self.assertIn("pull_request", err)

    def test_missing_base_repository_metadata_is_fail_closed(self) -> None:
        event = make_event()
        del event["pull_request"]["base"]["repo"]
        code, _, err = self.run_guard(event)
        self.assertEqual(code, 2)
        self.assertIn("base.repo.full_name", err)

    def test_malformed_remote_metadata_is_fail_closed(self) -> None:
        with self.assertRaises(guard.MetadataError):
            guard.parse_remote_refs("not-a-valid-git-ref")

    def test_summary_written_when_blocked(self) -> None:
        code, _, _ = self.run_guard(
            make_event(number=77), ref(ACTIVE)
        )
        self.assertEqual(code, 1)

        summary = self.summary_path.read_text(encoding="utf-8")
        self.assertIn("BLOCKED", summary)
        self.assertIn("gh pr edit 77 --base", summary)

    def test_summary_written_when_allowed(self) -> None:
        code, _, _ = self.run_guard(make_event(), "")

        self.assertEqual(code, 0)

        summary = self.summary_path.read_text(encoding="utf-8")
        self.assertIn("PASSED", summary)

    def test_workflow_checkout_credentials_and_label_triggers(self) -> None:
        workflow = (
            Path(__file__).resolve().parents[2]
            / ".github" / "workflows" / "pr-base-release-guard.yml"
        ).read_text(encoding="utf-8")
        self.assertIn("uses: actions/checkout@v4", workflow)
        self.assertIn('branches: [main, "release/**"]', workflow)
        self.assertIn("      - labeled", workflow)
        self.assertIn("      - unlabeled", workflow)
        self.assertIn("persist-credentials: false", workflow)
        self.assertIn("permissions:\n  contents: read\n  pull-requests: read", workflow)


if __name__ == "__main__":
    unittest.main(verbosity=2)
