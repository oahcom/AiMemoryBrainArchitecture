#!/usr/bin/env python3
"""Unit tests for check_pr_base_release_guard.py."""

from __future__ import annotations
# Wave 2 Batch 1 supersedes reconciliation: #4139, #4147, #4150, #4153

import json
import os
import subprocess
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

import check_pr_base_release_guard as guard


SHA = "a" * 40
HEAD_SHA = "b" * 40
ACTIVE = "release/2026-12-07"
TODAY = date(2026, 12, 7)
REPO = "oahcom/AiMemoryBrainArchitecture"


def ref(branch: str) -> str:
    return f"{SHA}\trefs/heads/{branch}"


def make_event(
    base: str = "main",
    head: str = "feature/example",
    number: int = 42,
    labels: list[str] | None = None,
    head_repo: str | None = REPO,
    body: str | None = "",
    base_sha: str | None = SHA,
    head_sha: str | None = HEAD_SHA,
) -> dict:
    head_metadata = {"ref": head}
    if head_repo is not None:
        head_metadata["repo"] = {"full_name": head_repo}
    if head_sha is not None:
        head_metadata["sha"] = head_sha
    base_metadata: dict = {"ref": base, "repo": {"full_name": REPO}}
    if base_sha is not None:
        base_metadata["sha"] = base_sha
    return {
        "pull_request": {
            "number": number,
            "base": base_metadata,
            "head": head_metadata,
            "labels": [{"name": x} for x in (labels or [])],
            "body": body,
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
        today: date = TODAY,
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
            with patch.object(guard, "current_cst_date", return_value=today):
                def _fake_git(cmd, *args, **kwargs):
                    if git_error:
                        raise git_error
                    if isinstance(cmd, list) and len(cmd) >= 2 and cmd[0] == "git":
                        sub = cmd[1]
                        if sub == "ls-remote":
                            if "refs/heads/main" in cmd:
                                return subprocess.CompletedProcess(
                                    cmd, 0, stdout=f"{'a' * 40}\trefs/heads/main\n", stderr=""
                                )
                            return completed
                        if sub == "rev-parse":
                            return subprocess.CompletedProcess(cmd, 0, stdout="false\n", stderr="")
                        if sub == "cat-file":
                            return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")
                        if sub == "rev-list":
                            return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")
                        if sub == "merge-base":
                            return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")
                    return completed

                with patch.object(
                    guard.subprocess,
                    "run",
                    side_effect=_fake_git,
                ):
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

    def test_no_active_release_same_repo_main_base_is_allowed(self) -> None:
        code, out, err = self.run_guard(
            make_event(), ref("release/hotfix")
        )
        self.assertEqual(code, 0)
        self.assertIn("same-repo PR #42 targeting main directly", out)
        self.assertEqual(err, "")

    def test_no_active_release_main_base_allows_explicit_label(self) -> None:
        code, out, err = self.run_guard(
            make_event(labels=["allow-main-base"]), ref("release/hotfix")
        )
        self.assertEqual(code, 0)
        self.assertIn("explicit allow-main-base label", out)
        self.assertEqual(err, "")

    def test_same_repo_pr_to_main_is_allowed_during_dual_track(self) -> None:
        code, out, err = self.run_guard(
            make_event(number=42), ref(ACTIVE)
        )
        self.assertEqual(code, 0)
        self.assertIn("same-repo PR #42 targeting main directly", out)
        self.assertEqual(err, "")

    def test_fork_pr_to_main_is_blocked(self) -> None:
        for labels in ([], ["allow-main-base"]):
            with self.subTest(labels=labels):
                code, out, err = self.run_guard(
                    make_event(
                        number=42,
                        labels=labels,
                        head_repo="fork-owner/AiMemoryBrainArchitecture",
                    ),
                    ref(ACTIVE),
                )
                self.assertEqual(code, 1)
                self.assertIn("fork branch", err)
                self.assertEqual(out, "")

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

    def test_same_day_release_promotion_is_allowed(self) -> None:
        code, out, _ = self.run_guard(
            make_event(head=ACTIVE), ref(ACTIVE)
        )
        self.assertEqual(code, 0)
        self.assertIn("same-day release promotion", out)

    def test_active_release_promotion_is_allowed_after_cst_midnight(self) -> None:
        next_day = date(2026, 12, 8)
        code, out, err = self.run_guard(
            make_event(base="main", head=ACTIVE),
            ref(ACTIVE),
            today=next_day,
        )
        self.assertEqual(code, 0)
        self.assertIn("active release promotion", out)
        self.assertEqual(err, "")

    def test_stale_release_promotion_without_exception_is_blocked(self) -> None:
        code, _, err = self.run_guard(
            make_event(head="release/2026-12-06"), ref(ACTIVE)
        )
        self.assertEqual(code, 1)
        self.assertIn("non-same-day release branch", err)
        self.assertIn("allow-stale-release-carryover", err)

    def test_stale_release_promotion_not_bypassed_by_allow_main_base(self) -> None:
        code, _, err = self.run_guard(
            make_event(head="release/2026-12-06", labels=["allow-main-base"]),
            ref(ACTIVE),
        )
        self.assertEqual(code, 1)
        self.assertIn("non-same-day release branch", err)

    def test_stale_release_promotion_with_carryover_label_is_allowed(self) -> None:
        for label in (
            "allow-stale-release-carryover",
            "ALLOW-STALE-RELEASE-CARRYOVER",
        ):
            with self.subTest(label=label):
                code, out, _ = self.run_guard(
                    make_event(head="release/2026-12-06", labels=[label]),
                    ref(ACTIVE),
                )
                self.assertEqual(code, 0)
                self.assertIn("defect-carryover", out)

    def test_stale_release_promotion_with_carryover_body_marker_is_allowed(self) -> None:
        code, out, _ = self.run_guard(
            make_event(
                head="release/2026-12-06",
                body="Fixes #2948\nSTALE_RELEASE_CARRYOVER_REASON: unresolved P1 defect from 2026-12-06\n",
            ),
            ref(ACTIVE),
        )
        self.assertEqual(code, 0)
        self.assertIn("defect-carryover", out)

    def test_stale_release_carryover_top_level_reason_is_allowed(self) -> None:
        code, out, _ = self.run_guard(
            make_event(
                head="release/2026-12-06",
                body="Summary of unresolved defect.\n"
                "STALE_RELEASE_CARRYOVER_REASON: production P1 remains unresolved\n",
            ),
            ref(ACTIVE),
        )
        self.assertEqual(code, 0)
        self.assertIn("defect-carryover", out)

    def test_stale_release_promotion_with_blank_carryover_marker_is_blocked(self) -> None:
        code, _, err = self.run_guard(
            make_event(
                head="release/2026-12-06",
                body="STALE_RELEASE_CARRYOVER_REASON:    \n",
            ),
            ref(ACTIVE),
        )
        self.assertEqual(code, 1)
        self.assertIn("non-same-day release branch", err)

    def test_stale_release_carryover_marker_does_not_swallow_next_line(self) -> None:
        for body in (
            "STALE_RELEASE_CARRYOVER_REASON:   \nCloses #2948\n",
            "STALE_RELEASE_CARRYOVER_REASON:   \n## Summary\n",
            "STALE_RELEASE_CARRYOVER_REASON:\nactual reason on next line\n",
        ):
            with self.subTest(body=body):
                code, _, err = self.run_guard(
                    make_event(head="release/2026-12-06", body=body),
                    ref(ACTIVE),
                )
                self.assertEqual(code, 1)
                self.assertIn("non-same-day release branch", err)

    def test_stale_release_carryover_rejects_html_comments_and_placeholders(self) -> None:
        rejected_bodies = (
            "<!-- STALE_RELEASE_CARRYOVER_REASON: hidden in comment -->",
            "<!--\nSTALE_RELEASE_CARRYOVER_REASON: multiline comment\n-->",
            "<!-- unclosed comment\nSTALE_RELEASE_CARRYOVER_REASON: still commented",
            "STALE_RELEASE_CARRYOVER_REASON: <!-- only comment -->",
            "STALE_RELEASE_CARRYOVER_REASON: <reason>",
            "STALE_RELEASE_CARRYOVER_REASON: <REASON>",
            "STALE_RELEASE_CARRYOVER_REASON: <原因>",
            "STALE_RELEASE_CARRYOVER_REASON: TBD",
            "STALE_RELEASE_CARRYOVER_REASON: tbd",
            "STALE_RELEASE_CARRYOVER_REASON: TODO",
            "STALE_RELEASE_CARRYOVER_REASON: N/A",
            "STALE_RELEASE_CARRYOVER_REASON: n/a",
        )
        for body in rejected_bodies:
            with self.subTest(body=body):
                code, _, err = self.run_guard(
                    make_event(head="release/2026-12-06", body=body),
                    ref(ACTIVE),
                )
                self.assertEqual(code, 1)
                self.assertIn("non-same-day release branch", err)

    def test_stale_release_carryover_rejects_markdown_code_block_forgery(self) -> None:
        rejected_bodies = (
            "```text\n"
            "STALE_RELEASE_CARRYOVER_REASON: forged in fenced code\n"
            "```\n",
            "~~~markdown\n"
            "STALE_RELEASE_CARRYOVER_REASON: forged in tilde fence\n"
            "~~~\n",
            "```text\n"
            "STALE_RELEASE_CARRYOVER_REASON: forged in unclosed fence\n",
            "    STALE_RELEASE_CARRYOVER_REASON: forged in indented code\n",
            "\tSTALE_RELEASE_CARRYOVER_REASON: forged in tab-indented code\n",
        )
        for body in rejected_bodies:
            with self.subTest(body=body):
                code, _, err = self.run_guard(
                    make_event(head="release/2026-12-06", body=body),
                    ref(ACTIVE),
                )
                self.assertEqual(code, 1)
                self.assertIn("non-same-day release branch", err)

    def test_stale_release_carryover_allows_real_reason_after_comment_or_placeholder(self) -> None:
        allowed_bodies = (
            "<!-- STALE_RELEASE_CARRYOVER_REASON: <reason> -->\n"
            "STALE_RELEASE_CARRYOVER_REASON: unresolved P1 defect from 2026-12-06\n",
            "STALE_RELEASE_CARRYOVER_REASON: <reason>\n"
            "STALE_RELEASE_CARRYOVER_REASON: unresolved P1 defect from 2026-12-06\n",
        )
        for body in allowed_bodies:
            with self.subTest(body=body):
                code, out, _ = self.run_guard(
                    make_event(head="release/2026-12-06", body=body),
                    ref(ACTIVE),
                )
                self.assertEqual(code, 0)
                self.assertIn("defect-carryover", out)

    def test_future_release_base_is_blocked_without_git(self) -> None:
        code, _, err = self.run_guard(
            make_event(base="release/2026-12-08", head="feature/early"),
            git_error=OSError("Git must not run"),
        )
        self.assertEqual(code, 1)
        self.assertIn("future release branch release/2026-12-08", err)

    def test_future_release_head_is_blocked_even_with_allow_main_base(self) -> None:
        for base in ("main", ACTIVE):
            with self.subTest(base=base):
                code, _, err = self.run_guard(
                    make_event(
                        base=base,
                        head="release/2026-12-08",
                        labels=["allow-main-base", "allow-stale-release-carryover"],
                    ),
                    ref(ACTIVE),
                )
                self.assertEqual(code, 1)
                self.assertIn("future release branch release/2026-12-08", err)

    def test_discover_active_release_ignores_future_remote_refs(self) -> None:
        refs = "\n".join([ref("release/2026-12-08"), ref(ACTIVE)])
        code, _, err = self.run_guard(
            make_event(base="release/2026-12-06", number=99), refs
        )
        self.assertEqual(code, 1)
        self.assertIn("gh pr edit 99 --base release/2026-12-07", err)
        self.assertNotIn("release/2026-12-08", err)

    def test_none_body_is_handled_safely_and_non_string_body_fails_closed(self) -> None:
        code, _, _ = self.run_guard(make_event(base=ACTIVE, body=None), ref(ACTIVE))
        self.assertEqual(code, 0)

        bad = make_event(base=ACTIVE)
        bad["pull_request"]["body"] = 123
        code, _, err = self.run_guard(bad)
        self.assertEqual(code, 2)
        self.assertIn("pull_request.body", err)

    def test_release_hotfix_head_is_blocked(self) -> None:
        code, _, err = self.run_guard(
            make_event(head="release/hotfix"), ref(ACTIVE)
        )
        self.assertEqual(code, 1)
        self.assertIn("invalid release branch", err)

    def test_invalid_date_release_head_is_blocked(self) -> None:
        code, _, err = self.run_guard(
            make_event(head="release/2026-02-30"), ref(ACTIVE)
        )
        self.assertEqual(code, 1)
        self.assertIn("invalid release branch", err)

    def test_invalid_release_base_is_blocked_without_git(self) -> None:
        for bad_base in (
            "release/2026-12-08-hotfix",
            "release/2026-02-30",
            "release/2026-12-08/foo",
            "release/hotfix",
        ):
            with self.subTest(base=bad_base):
                code, _, err = self.run_guard(
                    make_event(
                        base=bad_base,
                        head="feature/example",
                        labels=["allow-main-base"],
                    ),
                    git_error=OSError("Git must not run"),
                )
                self.assertEqual(code, 1)
                self.assertIn("invalid release branch", err)

    def test_invalid_release_head_is_blocked_before_any_bypass(self) -> None:
        for base in ("main", ACTIVE):
            for bad_head in (
                "release/2026-12-08-hotfix",
                "release/2026-02-30",
                "release/2026-12-08/foo",
            ):
                with self.subTest(base=base, head=bad_head):
                    code, _, err = self.run_guard(
                        make_event(
                            base=base,
                            head=bad_head,
                            labels=["allow-main-base", "allow-stale-release-carryover"],
                        ),
                        "",
                    )
                    self.assertEqual(code, 1)
                    self.assertIn("invalid release branch", err)

    def test_fork_release_head_is_blocked(self) -> None:
        for head, labels, refs in (
            (ACTIVE, [], ref(ACTIVE)),
            ("release/2026-12-06", ["allow-stale-release-carryover"], ref(ACTIVE)),
            ("release/2026-12-06", ["allow-main-base"], ""),
        ):
            with self.subTest(head=head, labels=labels, refs=refs):
                code, _, err = self.run_guard(
                    make_event(
                        head=head,
                        labels=labels,
                        head_repo="fork-owner/AiMemoryBrainArchitecture",
                    ),
                    refs,
                )
                self.assertEqual(code, 1)
                self.assertIn("fork release branch", err)

    def test_active_release_base_requires_matching_active_ref(self) -> None:
        code, out, _ = self.run_guard(make_event(base=ACTIVE), ref(ACTIVE))
        self.assertEqual(code, 0)
        self.assertIn("active release branch", out)

    def test_active_release_base_remains_allowed_after_cst_midnight(self) -> None:
        next_day = date(2026, 12, 8)
        # No release/2026-12-08 exists yet. The latest valid release
        # remains release/2026-12-07.
        code, out, err = self.run_guard(
            make_event(base=ACTIVE),
            ref(ACTIVE),
            today=next_day,
        )
        self.assertEqual(code, 0)
        self.assertIn("active release branch", out)
        self.assertEqual(err, "")

    def test_expired_active_release_blocks_old_release_promotion(self) -> None:
        """D+2 must block promoting the expired active release into main."""
        day_d2 = date(2026, 12, 9)
        branch_d = "release/2026-12-07"

        code, out, err = self.run_guard(
            make_event(base="main", head=branch_d, number=94),
            ref(branch_d),
            today=day_d2,
        )

        self.assertEqual(code, 1)
        self.assertIn("non-same-day release branch", err)
        self.assertIn("Active release expired", err)
        self.assertIn(branch_d, err)
        self.assertEqual(out, "")

    def test_expired_active_release_blocks_old_release_base(self) -> None:
        """D+2 must reject the old D release as a PR base."""
        day_d2 = date(2026, 12, 9)
        branch_d = "release/2026-12-07"

        code, out, err = self.run_guard(
            make_event(base=branch_d, number=91),
            ref(branch_d),
            today=day_d2,
        )

        self.assertEqual(code, 1)
        self.assertIn("stale release base", err)
        self.assertIn("Active release expired", err)
        self.assertIn(branch_d, err)
        self.assertEqual(out, "")

    def test_expired_active_release_allows_same_repo_main_base(self) -> None:
        """Dual-track allows same-repo normal PRs targeting main even if active release expired."""
        day_d2 = date(2026, 12, 9)
        branch_d = "release/2026-12-07"

        code, out, err = self.run_guard(
            make_event(base="main", number=92),
            ref(branch_d),
            today=day_d2,
        )

        self.assertEqual(code, 0)
        self.assertIn("same-repo PR #92 targeting main directly", out)
        self.assertEqual(err, "")

    def test_newer_remote_release_resets_rollover_age(self) -> None:
        """An existing D+1 remote release becomes active on D+2."""
        day_d2 = date(2026, 12, 9)
        branch_d = "release/2026-12-07"
        branch_d1 = "release/2026-12-08"

        refs = "\n".join([
            ref(branch_d),
            ref(branch_d1),
        ])

        code, out, err = self.run_guard(
            make_event(base=branch_d1, number=93),
            refs,
            today=day_d2,
        )

        self.assertEqual(code, 0)
        self.assertIn("active release branch", out)
        self.assertEqual(err, "")

    def test_git_failure_is_fail_closed(self) -> None:
        for event in (
            make_event(base=ACTIVE),
            make_event(base="main", head=ACTIVE),
        ):
            with self.subTest(base=event["pull_request"]["base"]["ref"], head=event["pull_request"]["head"]["ref"]):
                code, _, err = self.run_guard(
                    event,
                    git_error=subprocess.CalledProcessError(128, "git"),
                )
                self.assertEqual(code, 2)
                self.assertIn("infrastructure failure", err)

    def test_same_repo_main_base_skips_git_ls_remote(self) -> None:
        for labels, expected in (
            ([], "same-repo PR #42 targeting main directly"),
            (["allow-main-base"], "explicit allow-main-base label"),
        ):
            with self.subTest(labels=labels):
                code, out, err = self.run_guard(
                    make_event(base="main", head="feature/example", labels=labels),
                    git_error=OSError("Git must not run"),
                )
                self.assertEqual(code, 0)
                self.assertIn(expected, out)
                self.assertEqual(err, "")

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
            make_event(base="release/2026-12-06", number=77), ref(ACTIVE)
        )
        self.assertEqual(code, 1)

        summary = self.summary_path.read_text(encoding="utf-8")
        self.assertIn("BLOCKED", summary)
        self.assertIn("gh pr edit 77 --base", summary)

    def test_summary_written_when_allowed(self) -> None:
        code, _, _ = self.run_guard(
            make_event(labels=["allow-main-base"]), ""
        )

        self.assertEqual(code, 0)

        summary = self.summary_path.read_text(encoding="utf-8")
        self.assertIn("PASSED", summary)


    def test_same_day_promotion_blocked_without_verified_active(self) -> None:
        """A same-day head cannot be promoted when no active release verifies."""
        code, out, err = self.run_guard(make_event(head=ACTIVE), "")

        self.assertEqual(code, 1)
        self.assertIn("not the remotely verified active release", err)
        self.assertIn("No valid active release", err)
        self.assertIn("do not change the PR base", err)
        self.assertEqual(out, "")

    def test_older_release_head_carryover_still_allowed(self) -> None:
        """Explicit carryover keeps working when a newer release is active."""
        refs = "\n".join([ref("release/2026-12-07"), ref("release/2026-12-08")])
        code, out, err = self.run_guard(
            make_event(
                base="main",
                head="release/2026-12-07",
                number=96,
                labels=["allow-stale-release-carryover"],
            ),
            refs,
            today=date(2026, 12, 9),
        )
        self.assertEqual(code, 0)
        self.assertIn("carryover", out)
        self.assertEqual(err, "")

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

    def test_old_release_base_is_blocked_with_exact_rebase_command(self) -> None:
        code, _, err = self.run_guard(
            make_event(base="release/2026-12-06", number=81),
            ref("release/2026-12-06") + "\n" + ref(ACTIVE),
            today=TODAY,
        )
        self.assertEqual(code, 1)
        self.assertIn("stale release base", err)
        self.assertIn("gh pr edit 81 --base release/2026-12-07", err)

    def test_previous_day_base_blocked_after_rollover_window_advances(self) -> None:
        """Once a newer release exists, the previous day's base is stale."""
        code, _, err = self.run_guard(
            make_event(base="release/2026-12-07", number=95),
            ref("release/2026-12-07") + "\n" + ref("release/2026-12-08"),
            today=date(2026, 12, 9),
        )
        self.assertEqual(code, 1)
        self.assertIn("stale release base", err)
        self.assertIn("gh pr edit 95 --base release/2026-12-08", err)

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

    def test_workflow_checkout_credentials_and_label_triggers(self) -> None:
        wf_dir = Path(__file__).resolve().parents[2] / ".github" / "workflows"
        workflow = (wf_dir / "pr-base-release-guard.yml").read_text(encoding="utf-8")
        pr_gate = (wf_dir / "pr-gate.yml").read_text(encoding="utf-8")
        self.assertRegex(workflow, r"uses:\s+actions/checkout@[0-9a-f]{40}\b")
        self.assertIn("persist-credentials: false", workflow)
        self.assertIn("permissions:\n  contents: read\n  pull-requests: read", workflow)
        self.assertIn("branches: [main, 'release/**', 'hotfix/**']", pr_gate)
        self.assertIn("labeled", pr_gate)
        self.assertIn("unlabeled", pr_gate)
        self.assertIn("check_pr_base_release_guard.py", pr_gate)

    def test_same_repo_hotfix_to_main_is_allowed(self) -> None:
        code, out, err = self.run_guard(
            make_event(base="main", head="hotfix/2026-12-13"),
            ref("release/2026-12-13"),
            today=date(2026, 12, 13),
        )
        self.assertEqual(code, 0)
        self.assertIn("hotfix promotion", out)
        self.assertEqual(err, "")

    def test_fork_hotfix_to_main_is_blocked(self) -> None:
        code, _, err = self.run_guard(
            make_event(
                base="main",
                head="hotfix/2026-12-13",
                head_repo="external-fork/AiMemoryBrainArchitecture",
            ),
            ref("release/2026-12-13"),
            today=date(2026, 12, 13),
        )
        self.assertEqual(code, 1)
        self.assertIn("fork hotfix", err)

    def test_any_branch_to_hotfix_base_is_allowed_without_git(self) -> None:
        code, out, err = self.run_guard(
            make_event(base="hotfix/2026-12-13", head="fix/urgent-patch"),
            git_error=OSError("Git must not run"),
            today=date(2026, 12, 13),
        )
        self.assertEqual(code, 0)
        self.assertIn("not main or a release branch", out)
        self.assertEqual(err, "")

    def test_sync_main_to_active_release_is_allowed(self) -> None:
        code, out, err = self.run_guard(
            make_event(base="release/2026-12-13", head="sync/main-to-release-2026-12-13"),
            ref("release/2026-12-13"),
            today=date(2026, 12, 13),
        )
        self.assertEqual(code, 0)
        self.assertIn("active release branch release/2026-12-13", out)
        self.assertEqual(err, "")

    def test_invalid_calendar_date_hotfix_to_main_is_blocked(self) -> None:
        for bad_head in ("hotfix/2026-02-30", "hotfix/2026-99-99", "hotfix/2026-02-30-urgent"):
            with self.subTest(bad_head=bad_head):
                code, _, err = self.run_guard(
                    make_event(base="main", head=bad_head),
                    ref("release/2026-12-13"),
                    today=date(2026, 12, 13),
                )
                self.assertEqual(code, 1)
                self.assertIn("invalid hotfix branch", err)

    def test_future_hotfix_head_is_blocked_without_git(self) -> None:
        code, _, err = self.run_guard(
            make_event(base="main", head="hotfix/2026-12-16-urgent"),
            git_error=OSError("Git must not run"),
            today=date(2026, 12, 15),
        )
        self.assertEqual(code, 1)
        self.assertIn("future hotfix branch", err)

    def test_future_hotfix_base_is_blocked_without_git(self) -> None:
        code, _, err = self.run_guard(
            make_event(base="hotfix/2026-12-16", head="fix/urgent-patch"),
            git_error=OSError("Git must not run"),
            today=date(2026, 12, 15),
        )
        self.assertEqual(code, 1)
        self.assertIn("future hotfix branch", err)

    def test_invalid_hotfix_base_is_blocked_without_git(self) -> None:
        for bad_base in ("hotfix/dm02-dm12-event-store-contract", "hotfix/2026-02-30"):
            with self.subTest(bad_base=bad_base):
                code, _, err = self.run_guard(
                    make_event(base=bad_base, head="fix/urgent-patch"),
                    git_error=OSError("Git must not run"),
                    today=date(2026, 12, 15),
                )
                self.assertEqual(code, 1)
                self.assertIn("invalid hotfix branch", err)

    def test_hotfix_to_main_missing_sha_fails_closed(self) -> None:
        for kwargs in ({"base_sha": None}, {"head_sha": None}):
            with self.subTest(kwargs=kwargs):
                code, _, err = self.run_guard(
                    make_event(base="main", head="hotfix/2026-12-15-urgent", **kwargs),
                    ref("release/2026-12-15"),
                    today=date(2026, 12, 15),
                )
                self.assertEqual(code, 2)
                self.assertIn("missing verified base/head SHA", err)

    def test_malformed_base_or_head_sha_fails_closed(self) -> None:
        for kwargs in ({"base_sha": "not-a-sha"}, {"head_sha": "12345"}):
            with self.subTest(kwargs=kwargs):
                code, _, err = self.run_guard(
                    make_event(base="main", head="hotfix/2026-12-15-urgent", **kwargs),
                    ref("release/2026-12-15"),
                    today=date(2026, 12, 15),
                )
                self.assertEqual(code, 2)
                self.assertIn(".sha", err)


class HotfixLineageGitIntegrationTests(unittest.TestCase):
    """Real temporary Git repository integration tests for hotfix/* -> main lineage checks."""

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.origin = root / "origin.git"
        self.work = root / "work"
        self.event_path = root / "event.json"
        self.summary_path = root / "summary.md"

        self._git(root, "init", "--bare", str(self.origin))
        self._git(root, "clone", str(self.origin), str(self.work))
        self._git(self.work, "config", "user.name", "Test Bot")
        self._git(self.work, "config", "user.email", "test@example.com")
        self._git(self.work, "checkout", "-b", "main")
        self._commit("base.txt", "base\n", "base commit on main")
        self.main_sha = self._rev_parse("HEAD")
        self._git(self.work, "push", "-u", "origin", "main")

        # Create an active release branch ahead of main by two linear commits.
        self._git(self.work, "checkout", "-b", "release/2026-12-15", "main")
        self._commit("rel1.txt", "r1\n", "release commit 1")
        self.rel_commit_1 = self._rev_parse("HEAD")
        self._commit("rel2.txt", "r2\n", "release commit 2")
        self.release_sha = self._rev_parse("HEAD")
        self._git(self.work, "push", "-u", "origin", "release/2026-12-15")

    def _git(self, cwd: Path, *args: str) -> str:
        proc = subprocess.run(
            ["git", *args],
            cwd=cwd,
            check=True,
            capture_output=True,
            text=True,
        )
        return proc.stdout.strip()

    def _rev_parse(self, rev: str) -> str:
        return self._git(self.work, "rev-parse", rev)

    def _commit(self, rel_path: str, content: str, message: str) -> str:
        path = self.work / rel_path
        path.write_text(content, encoding="utf-8")
        self._git(self.work, "add", rel_path)
        self._git(self.work, "commit", "-m", message)
        return self._rev_parse("HEAD")

    def _run_real_guard(self, head_ref: str, base_sha: str, head_sha: str) -> tuple[int, str, str]:
        event = make_event(
            base="main",
            head=head_ref,
            base_sha=base_sha,
            head_sha=head_sha,
        )
        self.event_path.write_text(json.dumps(event), encoding="utf-8")
        old_cwd = os.getcwd()
        os.chdir(self.work)
        try:
            with patch.dict(os.environ, {"GITHUB_STEP_SUMMARY": str(self.summary_path)}):
                with patch.object(guard, "current_cst_date", return_value=date(2026, 12, 15)):
                    from contextlib import redirect_stdout, redirect_stderr
                    from io import StringIO

                    stdout = StringIO()
                    stderr = StringIO()
                    with redirect_stdout(stdout), redirect_stderr(stderr):
                        code = guard.main([str(self.event_path)])
                    return code, stdout.getvalue(), stderr.getvalue()
        finally:
            os.chdir(old_cwd)

    def test_real_git_clean_hotfix_from_main_passes(self) -> None:
        self._git(self.work, "checkout", "-b", "hotfix/2026-12-15-urgent", "main")
        head_sha = self._commit("fix.txt", "hotfix\n", "minimal hotfix on main")
        self._git(self.work, "push", "-u", "origin", "hotfix/2026-12-15-urgent")

        code, out, err = self._run_real_guard("hotfix/2026-12-15-urgent", self.main_sha, head_sha)
        self.assertEqual(code, 0, msg=err)
        self.assertIn("verified clean main lineage", out)
        self.assertIn("Git topology verified; minimal fix scope requires independent review", out)
        self.assertEqual(err, "")

    def test_real_git_clean_hotfix_with_cherry_pick_from_release_passes(self) -> None:
        self._git(self.work, "checkout", "-b", "hotfix/2026-12-15-cp", "main")
        # Cherry-pick the second release commit onto main (produces a fresh SHA without rel_commit_1 ancestry).
        self._git(self.work, "cherry-pick", self.release_sha)
        head_sha = self._rev_parse("HEAD")
        self.assertNotEqual(head_sha, self.release_sha)
        self._git(self.work, "push", "-u", "origin", "hotfix/2026-12-15-cp")

        code, out, err = self._run_real_guard("hotfix/2026-12-15-cp", self.main_sha, head_sha)
        self.assertEqual(code, 0, msg=err)
        self.assertIn("verified clean main lineage", out)
        self.assertEqual(err, "")

    def test_real_git_linear_multi_commit_hotfix_emits_review_boundary_notice(self) -> None:
        # Multiple linear commits on clean main pass the automated Git-topology guard;
        # semantic minimality is explicitly delegated to independent review.
        self._git(self.work, "checkout", "-b", "hotfix/2026-12-15-multi", "main")
        self._commit("fix_part1.txt", "hotfix part 1\n", "hotfix commit 1")
        head_sha = self._commit("fix_part2.txt", "hotfix part 2\n", "hotfix commit 2")
        self._git(self.work, "push", "-u", "origin", "hotfix/2026-12-15-multi")

        code, out, err = self._run_real_guard("hotfix/2026-12-15-multi", self.main_sha, head_sha)
        self.assertEqual(code, 0, msg=err)
        self.assertIn("Git topology verified; minimal fix scope requires independent review", out)
        self.assertEqual(err, "")

    def test_real_git_hotfix_branched_linearly_from_release_is_blocked(self) -> None:
        self._git(self.work, "checkout", "-b", "hotfix/2026-12-15-smuggle", "release/2026-12-15")
        head_sha = self._commit("fix.txt", "smuggled\n", "hotfix cut from release")
        self._git(self.work, "push", "-u", "origin", "hotfix/2026-12-15-smuggle")

        code, _, err = self._run_real_guard("hotfix/2026-12-15-smuggle", self.main_sha, head_sha)
        self.assertEqual(code, 1)
        self.assertIn("unpromoted commit(s) from release/2026-12-15", err)

    def test_real_git_hotfix_with_merge_commit_is_blocked(self) -> None:
        self._git(self.work, "checkout", "-b", "hotfix/2026-12-15-merged", "main")
        self._commit("fix.txt", "hotfix\n", "hotfix commit")
        self._git(self.work, "merge", "--no-ff", "release/2026-12-15", "-m", "merge release into hotfix")
        head_sha = self._rev_parse("HEAD")
        self._git(self.work, "push", "-u", "origin", "hotfix/2026-12-15-merged")

        code, _, err = self._run_real_guard("hotfix/2026-12-15-merged", self.main_sha, head_sha)
        self.assertEqual(code, 1)
        self.assertIn("merge commit(s)", err)

    def test_real_git_stale_main_hotfix_is_blocked(self) -> None:
        # Branch hotfix from M0, then advance main to M1 so latest main is not an ancestor of hotfix.
        self._git(self.work, "checkout", "-b", "hotfix/2026-12-15-stale", "main")
        head_sha = self._commit("fix.txt", "stale hotfix\n", "hotfix cut from older main")
        self._git(self.work, "push", "-u", "origin", "hotfix/2026-12-15-stale")

        self._git(self.work, "checkout", "main")
        new_main_sha = self._commit("main_advance.txt", "m1\n", "advance main after hotfix cut")
        self._git(self.work, "push", "origin", "main")

        code, _, err = self._run_real_guard("hotfix/2026-12-15-stale", new_main_sha, head_sha)
        self.assertEqual(code, 1)
        self.assertIn("not based on latest main", err)
        self.assertIn(new_main_sha[:12], err)

    def test_real_git_stale_event_base_sha_when_remote_main_advances_is_blocked(self) -> None:
        # Adversarial stale-event test: M0 -> H1, remote main advances to M1, event retains stale base_sha=M0.
        self._git(self.work, "checkout", "-b", "hotfix/2026-12-15-stale-evt", "main")
        head_sha = self._commit("fix.txt", "stale event hotfix\n", "hotfix cut from M0")
        self._git(self.work, "push", "-u", "origin", "hotfix/2026-12-15-stale-evt")

        self._git(self.work, "checkout", "main")
        new_main_sha = self._commit("main_advance_evt.txt", "m1\n", "advance remote main to M1")
        self._git(self.work, "push", "origin", "main")

        code, _, err = self._run_real_guard("hotfix/2026-12-15-stale-evt", self.main_sha, head_sha)
        self.assertEqual(code, 1)
        self.assertIn("not based on latest main", err)
        self.assertIn(new_main_sha[:12], err)

    def test_real_git_hotfix_missing_head_object_fails_closed(self) -> None:
        code, _, err = self._run_real_guard("hotfix/2026-12-15-missing", self.main_sha, "f" * 40)
        self.assertEqual(code, 2)
        self.assertIn("infrastructure failure", err)

if __name__ == "__main__":
    unittest.main(verbosity=2)
