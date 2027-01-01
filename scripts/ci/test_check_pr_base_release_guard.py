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



class HotfixReviewBoundaryGitTests(unittest.TestCase):
    """Self-contained real-Git tests for #4299 §11.2 review-boundary notice (main + release safe)."""

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        base = Path(self.temp.name)
        self.origin = base / "origin.git"
        self.work = base / "work"
        self.event_path = base / "event.json"
        self.summary_path = base / "summary.md"
        self._git(base, "init", "--bare", str(self.origin))
        self._git(base, "clone", str(self.origin), str(self.work))
        self._git(self.work, "config", "user.name", "Test Bot")
        self._git(self.work, "config", "user.email", "test@example.com")
        self._git(self.work, "checkout", "-b", "main")
        self.main_sha = self._commit("README.md", "base\n", "initial main")
        self._git(self.work, "push", "-u", "origin", "main")

    def _git(self, cwd: Path, *args: str) -> str:
        proc = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True)
        return proc.stdout.strip()

    def _commit(self, relpath: str, content: str, message: str) -> str:
        target = self.work / relpath
        target.write_text(content, encoding="utf-8")
        self._git(self.work, "add", relpath)
        self._git(self.work, "commit", "-m", message)
        return self._git(self.work, "rev-parse", "HEAD")

    def _run_real_guard(self, head_ref: str, base_sha: str, head_sha: str) -> tuple[int, str, str]:
        event = make_event(base="main", head=head_ref, base_sha=base_sha, head_sha=head_sha)
        self.event_path.write_text(json.dumps(event), encoding="utf-8")
        prev_cwd = os.getcwd()
        try:
            os.chdir(self.work)
            with patch.dict(os.environ, {"GITHUB_STEP_SUMMARY": str(self.summary_path)}):
                with patch.object(guard, "current_cst_date", return_value=date(2026, 12, 24)):
                    from contextlib import redirect_stderr, redirect_stdout
                    from io import StringIO

                    out, err = StringIO(), StringIO()
                    with redirect_stdout(out), redirect_stderr(err):
                        code = guard.main([str(self.event_path)])
                    return code, out.getvalue(), err.getvalue()
        finally:
            os.chdir(prev_cwd)

    def test_single_commit_clean_hotfix_emits_review_boundary_notice(self) -> None:
        self._git(self.work, "checkout", "-b", "hotfix/2026-12-24-single", "main")
        head_sha = self._commit("fix.txt", "minimal hotfix\n", "single hotfix commit")
        self._git(self.work, "push", "-u", "origin", "hotfix/2026-12-24-single")

        code, out, err = self._run_real_guard("hotfix/2026-12-24-single", self.main_sha, head_sha)
        self.assertEqual(code, 0, msg=err)
        self.assertIn("verified clean main lineage", out)
        self.assertIn("Git topology verified; minimal fix scope requires independent review", out)
        self.assertEqual(err, "")

    def test_linear_multi_commit_hotfix_emits_review_boundary_notice(self) -> None:
        self._git(self.work, "checkout", "-b", "hotfix/2026-12-24-multi", "main")
        self._commit("fix_part1.txt", "hotfix part 1\n", "hotfix commit 1")
        head_sha = self._commit("fix_part2.txt", "hotfix part 2\n", "hotfix commit 2")
        self._git(self.work, "push", "-u", "origin", "hotfix/2026-12-24-multi")

        code, out, err = self._run_real_guard("hotfix/2026-12-24-multi", self.main_sha, head_sha)
        self.assertEqual(code, 0, msg=err)
        self.assertIn("Git topology verified; minimal fix scope requires independent review", out)
        self.assertEqual(err, "")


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

    def test_no_active_release_main_base_fails_closed_without_label(self) -> None:
        code, out, err = self.run_guard(
            make_event(), ref("release/hotfix")
        )
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertIn("no valid active release branch could be verified", err)
        self.assertNotIn("allow-main-base", err)

    def test_no_active_release_main_base_blocks_allow_main_base_label(self) -> None:
        code, out, err = self.run_guard(
            make_event(labels=["allow-main-base"]), ref("release/hotfix")
        )
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertIn("no valid active release branch could be verified", err)
        self.assertNotIn("allow-main-base", err)

    def test_daily_pr_to_main_is_blocked(self) -> None:
        code, out, err = self.run_guard(
            make_event(number=42), ref(ACTIVE)
        )
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertIn(
            "gh pr edit 42 --base release/2026-12-07", err
        )
        self.assertIn(ACTIVE, err)
        self.assertNotIn("allow-main-base", err)

    def test_allow_main_base_variants_all_blocked_fail_closed(self) -> None:
        for refs in (ref(ACTIVE), ""):
            for label in (
                "allow-main-base",
                "ALLOW-MAIN-BASE",
                " Allow-Main-Base ",
            ):
                with self.subTest(refs=refs, label=label):
                    code, out, err = self.run_guard(
                        make_event(labels=[label]), refs
                    )
                    self.assertEqual(code, 1)
                    self.assertEqual(out, "")
                    self.assertNotIn("allow-main-base", err)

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
        code, _, err = self.run_guard(make_event(number=99), refs)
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

    def test_expired_active_release_blocks_main_base_fail_closed(self) -> None:
        """D+2 must not silently promote main-base PRs."""
        day_d2 = date(2026, 12, 9)
        branch_d = "release/2026-12-07"

        code, out, err = self.run_guard(
            make_event(base="main", number=92),
            ref(branch_d),
            today=day_d2,
        )

        self.assertEqual(code, 1)
        self.assertIn("no valid active release branch", err)
        self.assertIn("Active release expired", err)
        self.assertIn(branch_d, err)
        self.assertNotIn("allow-main-base", err)
        self.assertEqual(out, "")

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
        code, _, _ = self.run_guard(
            make_event(head=ACTIVE), ref(ACTIVE)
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
        import yaml

        wf_dir = Path(__file__).resolve().parents[2] / ".github" / "workflows"
        workflow = (wf_dir / "pr-base-release-guard.yml").read_text(encoding="utf-8")
        pr_gate = (wf_dir / "pr-gate.yml").read_text(encoding="utf-8")
        workflow_doc = yaml.safe_load(workflow)
        pr_gate_doc = yaml.safe_load(pr_gate)

        self.assertRegex(workflow, r"uses:\s+actions/checkout@[0-9a-f]{40}\b")
        self.assertRegex(workflow, r"uses:\s+actions/setup-python@[0-9a-f]{40}\b")
        self.assertIn("persist-credentials: false", workflow)
        self.assertEqual(workflow_doc.get("permissions"), {"contents": "read"})

        on_block = pr_gate_doc.get("on", pr_gate_doc.get(True))
        pr_trigger = on_block["pull_request"]
        self.assertEqual(pr_trigger["branches"], ["main", "release/**", "hotfix/**"])
        pr_types = pr_trigger["types"]
        for required_type in ("opened", "synchronize", "reopened", "edited", "labeled", "unlabeled", "ready_for_review"):
            self.assertIn(required_type, pr_types)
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

    def test_same_repo_hotfix_to_main_is_allowed_with_verified_lineage(self) -> None:
        with patch.object(guard, "verify_hotfix_lineage", return_value=None):
            code, out, err = self.run_guard(
                make_event(
                    base="main",
                    head="hotfix/2026-12-13",
                    base_sha="1" * 40,
                    head_sha="2" * 40,
                ),
                ref("release/2026-12-13"),
                today=date(2026, 12, 13),
            )
        self.assertEqual(code, 0)
        self.assertIn("hotfix promotion", out)
        self.assertEqual(err, "")

    def test_hotfix_missing_sha_metadata_fails_closed(self) -> None:
        code, _, err = self.run_guard(
            make_event(base="main", head="hotfix/2026-12-13", base_sha=None, head_sha=None),
            ref("release/2026-12-13"),
            today=date(2026, 12, 13),
        )
        self.assertEqual(code, 2)
        self.assertIn("missing verified base/head SHA metadata", err)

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
                    git_error=OSError("Git must not run"),
                    today=date(2026, 12, 13),
                )
                self.assertEqual(code, 1)
                self.assertIn("invalid hotfix branch", err)

    def test_future_hotfix_head_is_blocked_without_git(self) -> None:
        for bad_head, today_val in (
            ("hotfix/2026-12-16-urgent", date(2026, 12, 15)),
            ("hotfix/2099-01-01-evil", date(2026, 12, 13)),
        ):
            with self.subTest(bad_head=bad_head):
                code, _, err = self.run_guard(
                    make_event(base="main", head=bad_head),
                    git_error=OSError("Git must not run"),
                    today=today_val,
                )
                self.assertEqual(code, 1)
                self.assertIn(f"future hotfix branch {bad_head}", err)

    def test_future_hotfix_base_is_blocked_without_git(self) -> None:
        for bad_base, today_val in (
            ("hotfix/2026-12-16", date(2026, 12, 15)),
            ("hotfix/2099-01-01-future", date(2026, 12, 13)),
        ):
            with self.subTest(bad_base=bad_base):
                code, _, err = self.run_guard(
                    make_event(base=bad_base, head="fix/urgent-patch"),
                    git_error=OSError("Git must not run"),
                    today=today_val,
                )
                self.assertEqual(code, 1)
                self.assertIn(f"future hotfix branch {bad_base}", err)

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

    def test_hotfix_release_tip_is_ancestor_error_fails_closed(self) -> None:
        def _failing_git(args, *, check=True, timeout=20):
            if args[:2] == ["merge-base", "--is-ancestor"] and args[2] == "3" * 40:
                return subprocess.CompletedProcess(
                    ["git", *args], 128, stdout="", stderr="fatal: bad object"
                )
            if args[:2] == ["merge-base", "--is-ancestor"]:
                return subprocess.CompletedProcess(["git", *args], 0, stdout="", stderr="")
            if args[:2] == ["rev-list", "--merges"]:
                return subprocess.CompletedProcess(["git", *args], 0, stdout="", stderr="")
            raise AssertionError(f"Unexpected git command: {args}")

        with (
            patch.object(guard, "discover_remote_main_sha", return_value="1" * 40),
            patch.object(guard, "_ensure_hotfix_git_objects", return_value=None),
            patch.object(guard, "_run_git", side_effect=_failing_git),
        ):
            with self.assertRaises(guard.MetadataError) as ctx:
                guard.verify_hotfix_lineage(
                    4814,
                    "hotfix/2026-12-13-urgent",
                    "1" * 40,
                    "2" * 40,
                    [(date(2026, 12, 13), "release/2026-12-13", "3" * 40)],
                )
        self.assertIn("merge-base --is-ancestor failed", str(ctx.exception))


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

    def test_real_git_clean_hotfix_passes_after_remote_release_force_push(self) -> None:
        self._git(self.work, "checkout", "-b", "hotfix/2026-12-15-clean", "main")
        head_sha = self._commit("fix.txt", "minimal fix\n", "minimal hotfix")
        self._git(self.work, "push", "-u", "origin", "hotfix/2026-12-15-clean")

        # Rewrite release/2026-12-15 non-fast-forward from a separate clone so self.work
        # retains the stale origin/release/2026-12-15 tracking ref and lacks the new commit.
        other = Path(self.temp.name) / "other"
        self._git(Path(self.temp.name), "clone", str(self.origin), str(other))
        self._git(other, "config", "user.name", "Other Bot")
        self._git(other, "config", "user.email", "other@example.com")
        self._git(other, "checkout", "-B", "release/2026-12-15", "origin/main")
        (other / "rel.txt").write_text("rewritten release history\n", encoding="utf-8")
        self._git(other, "add", "rel.txt")
        self._git(other, "commit", "-m", "rewrite release branch")
        self._git(other, "push", "--force", "origin", "release/2026-12-15")
        rewritten_rel_sha = self._git(other, "rev-parse", "HEAD")
        self.assertNotEqual(rewritten_rel_sha, self.release_sha)

        prev_cwd = os.getcwd()
        try:
            os.chdir(self.work)
            result = guard.verify_hotfix_lineage(
                4793,
                "hotfix/2026-12-15-clean",
                self.main_sha,
                head_sha,
                [(date(2026, 12, 15), "release/2026-12-15", rewritten_rel_sha)],
            )
        finally:
            os.chdir(prev_cwd)
        self.assertIsNone(result)

        code, out, err = self._run_real_guard("hotfix/2026-12-15-clean", self.main_sha, head_sha)
        self.assertEqual(code, 0, msg=err)
        self.assertIn("verified clean main lineage", out)
        self.assertEqual(err, "")

    def test_real_git_merged_release_tip_is_pruned_and_does_not_block_clean_hotfix(self) -> None:
        # Create an earlier release branch and merge it into main so its tip is an ancestor of live main.
        self._git(self.work, "checkout", "-b", "release/2026-12-14", "main")
        self._commit("rel_old.txt", "old release work\n", "old release commit")
        merged_rel_sha = self._rev_parse("HEAD")
        self._git(self.work, "push", "-u", "origin", "release/2026-12-14")

        self._git(self.work, "checkout", "main")
        self._git(self.work, "merge", "--no-ff", "release/2026-12-14", "-m", "promote release/2026-12-14")
        merged_main_sha = self._rev_parse("HEAD")
        self._git(self.work, "push", "origin", "main")

        # Cut a clean hotfix directly from updated main after the release merge.
        self._git(self.work, "checkout", "-b", "hotfix/2026-12-15-post-merge", "main")
        head_sha = self._commit("fix.txt", "post-merge fix\n", "clean hotfix after release merge")
        self._git(self.work, "push", "-u", "origin", "hotfix/2026-12-15-post-merge")

        code, out, err = self._run_real_guard("hotfix/2026-12-15-post-merge", merged_main_sha, head_sha)
        self.assertEqual(code, 0, msg=err)
        self.assertIn("verified clean main lineage", out)
        self.assertEqual(err, "")

        # Verify directly that an already-merged release tip is pruned even when passed explicitly.
        prev_cwd = os.getcwd()
        try:
            os.chdir(self.work)
            result = guard.verify_hotfix_lineage(
                4793,
                "hotfix/2026-12-15-post-merge",
                merged_main_sha,
                head_sha,
                [
                    (date(2026, 12, 15), "release/2026-12-15", self.release_sha),
                    (date(2026, 12, 14), "release/2026-12-14", merged_rel_sha),
                ],
            )
        finally:
            os.chdir(prev_cwd)
        self.assertIsNone(result)

    def test_real_git_shallow_clone_unshallows_and_verifies_hotfix_cleanly(self) -> None:
        self._git(self.origin, "symbolic-ref", "HEAD", "refs/heads/main")
        self._git(self.work, "checkout", "main")
        self._commit("main_extra.txt", "m1\n", "extra main commit so depth=1 is truly shallow")
        latest_main_sha = self._rev_parse("HEAD")
        self._git(self.work, "push", "origin", "main")

        self._git(self.work, "checkout", "-b", "hotfix/2026-12-15-shallow", "main")
        head_sha = self._commit("fix_shallow.txt", "shallow fix\n", "hotfix for shallow clone test")
        self._git(self.work, "push", "-u", "origin", "hotfix/2026-12-15-shallow")

        shallow_work = Path(self.temp.name) / "shallow_work"
        self._git(Path(self.temp.name), "clone", "--no-local", "--depth", "1", str(self.origin), str(shallow_work))
        self.assertEqual(self._git(shallow_work, "rev-parse", "--is-shallow-repository"), "true")

        event = make_event(
            base="main",
            head="hotfix/2026-12-15-shallow",
            base_sha=latest_main_sha,
            head_sha=head_sha,
        )
        self.event_path.write_text(json.dumps(event), encoding="utf-8")
        old_cwd = os.getcwd()
        os.chdir(shallow_work)
        try:
            with patch.dict(os.environ, {"GITHUB_STEP_SUMMARY": str(self.summary_path)}):
                with patch.object(guard, "current_cst_date", return_value=date(2026, 12, 15)):
                    from contextlib import redirect_stdout, redirect_stderr
                    from io import StringIO

                    stdout = StringIO()
                    stderr = StringIO()
                    with redirect_stdout(stdout), redirect_stderr(stderr):
                        code = guard.main([str(self.event_path)])
        finally:
            os.chdir(old_cwd)

        self.assertEqual(code, 0, msg=stderr.getvalue())
        self.assertIn("verified clean main lineage", stdout.getvalue())
        self.assertEqual(stderr.getvalue(), "")
        self.assertEqual(self._git(shallow_work, "rev-parse", "--is-shallow-repository"), "false")


class WorkflowContractTests(unittest.TestCase):
    """YAML-parsed workflow contract and real bash aggregate verdict tests."""

    @classmethod
    def setUpClass(cls) -> None:
        import yaml

        cls.repo_root = Path(__file__).resolve().parents[2]
        cls.wf_dir = cls.repo_root / ".github" / "workflows"
        cls.pr_gate_raw = (cls.wf_dir / "pr-gate.yml").read_text(encoding="utf-8")
        cls.pr_gate = yaml.safe_load(cls.pr_gate_raw)
        cls.legacy_raw = (cls.wf_dir / "pr-base-release-guard.yml").read_text(encoding="utf-8")
        cls.legacy = yaml.safe_load(cls.legacy_raw)
        cls.verdict_script_path = cls.repo_root / "scripts" / "ci" / "aggregate_test_reachability_verdict.sh"

    def test_pr_gate_trusted_base_guard_contract(self) -> None:
        self.assertNotIn("allow-main-base", self.pr_gate_raw)
        steps = self.pr_gate["jobs"]["test-reachability"]["steps"]
        by_id = {step.get("id"): (idx, step) for idx, step in enumerate(steps) if step.get("id")}
        self.assertIn("checkout_base", by_id)
        self.assertIn("pr_base_release_guard", by_id)

        base_idx, _ = by_id["checkout_base"]
        guard_idx, guard_step = by_id["pr_base_release_guard"]
        self.assertGreater(guard_idx, base_idx, "pr_base_release_guard must run after checkout_base")
        self.assertEqual(
            guard_step.get("continue-on-error"),
            "${{ !(startsWith(github.base_ref, 'release/') || startsWith(github.base_ref, 'hotfix/') || github.base_ref == 'main') }}",
        )
        guard_if = str(guard_step.get("if", ""))
        self.assertIn("github.base_ref == 'main'", guard_if)
        self.assertNotIn("github.base_ref == 'main' && startsWith(github.head_ref, 'hotfix/')", guard_if)
        run_script = guard_step.get("run", "")
        self.assertIn("steps.checkout_base.outcome", run_script)
        self.assertIn(
            'env -u PYTHONPATH python3 _trusted_base/scripts/ci/check_pr_base_release_guard.py "$GH_EVENT_PATH"',
            run_script,
        )

    def test_legacy_workflow_has_no_dead_pr_conditions_or_allow_main_base(self) -> None:
        self.assertNotIn("allow-main-base", self.legacy_raw)
        self.assertNotIn("github.event.action", self.legacy_raw)
        self.assertNotIn("github.event.changes", self.legacy_raw)
        self.assertNotIn("github.event.label", self.legacy_raw)
        self.assertNotIn('check_pr_base_release_guard.py "$GH_EVENT_PATH"', self.legacy_raw)
        self.assertNotIn("pull-requests:", self.legacy_raw)

        on_block = self.legacy.get("on", self.legacy.get(True))
        self.assertEqual(list(on_block.keys()), ["workflow_dispatch"])
        guard_job = self.legacy["jobs"]["guard"]
        self.assertNotIn("if", guard_job)
        steps = guard_job["steps"]
        setup_idx = next(i for i, s in enumerate(steps) if "actions/setup-python@" in str(s.get("uses", "")))
        pip_idx = next(i for i, s in enumerate(steps) if "PyYAML==6.0.2" in str(s.get("run", "")))
        test_idx = next(i for i, s in enumerate(steps) if "test_check_pr_base_release_guard.py" in str(s.get("run", "")))
        self.assertLess(setup_idx, pip_idx)
        self.assertLess(pip_idx, test_idx)
        self.assertEqual(steps[setup_idx]["with"]["python-version"], "3.13")

    def _run_aggregate_script(
        self,
        event_name: str,
        pr_base_ref: str,
        pr_head_ref: str,
        overrides: dict[str, str],
    ) -> tuple[int, str, str, str]:
        with tempfile.TemporaryDirectory() as tmp:
            summary_file = Path(tmp) / "summary.md"
            env = os.environ.copy()
            env.update({
                "GITHUB_EVENT_NAME": event_name,
                "FAST_PASS": "false",
                "PR_BASE_REF": pr_base_ref,
                "PR_HEAD_REF": pr_head_ref,
                "PR_IS_DRAFT": "false",
                "AIMBA_REQUIRE_UNVERIFIED_INDEX": "1",
                "GITHUB_STEP_SUMMARY": str(summary_file),
                "OUT_CHECKOUT_HEAD": "success",
                "OUT_SETUP_PYTHON": "success",
                "OUT_PYTHON_DEPS": "success",
                "OUT_PR_CONTEXT": "success",
                "OUT_CHECKOUT_BASE": "success",
                "OUT_PR_BASE_RELEASE_GUARD": "success",
                "OUT_TEST_REACHABILITY": "success",
                "OUT_CLEAN_MERGE_BASE_TESTS": "success",
                "OUT_REQUIRED_CONTEXT_EXECUTION_TESTS": "success",
                "OUT_ISSUE_CLOSURE_UNIT_TESTS": "success",
                "OUT_FAST_TRACK_WORKFLOW_TESTS": "success",
                "OUT_RELEASE_BOARDING_PREFLIGHT_TESTS": "success",
                "OUT_RELEASE_PR_OWNER_GATE_TESTS": "success",
                "OUT_RELEASE_BOARDING_PREFLIGHT": "success",
                "OUT_RELEASE_PR_OWNER_GATE": "skipped" if pr_base_ref != "release/2026-12-25" else "success",
                "OUT_PR_ISSUE_LINKAGE_UNIT_TESTS": "success",
                "OUT_PR_ISSUE_LINKAGE": "success",
                "OUT_PR_FILE_OVERLAP_GUARD": "success",
                "OUT_BRANCH_FRESHNESS": "success",
                "OUT_REQUIRED_CONTEXT_DRIFT": "success",
                "OUT_SE_SELFTEST": "success",
                "OUT_SE_VALIDATE": "success",
                "OUT_SE_BIND": "success",
                "OUT_SESSION_IDENTITY_RATCHET": "success",
                "OUT_FAST_TRACK_OWNER_ACK": "success",
                "OUT_UPLOAD_FAST_TRACK_OWNER_ACK": "success",
            })
            env.update(overrides)
            proc = subprocess.run(
                ["bash", str(self.verdict_script_path)],
                env=env,
                text=True,
                capture_output=True,
                timeout=20,
            )
            summary = summary_file.read_text(encoding="utf-8") if summary_file.exists() else ""
            return proc.returncode, proc.stdout, proc.stderr, summary

    def test_aggregate_verdict_hard_gates_all_main_base_prs_including_non_hotfix(self) -> None:
        for base_ref, head_ref in (
            ("main", "fix/foo"),
            ("main", "hotfix/2026-12-25-urgent"),
            ("main", "release/2026-12-25"),
            ("release/2026-12-25", "feat/bar"),
        ):
            for outcome, expected_rc in (("failure", 1), ("skipped", 1), ("success", 0)):
                with self.subTest(base_ref=base_ref, head_ref=head_ref, pr_base_release_guard=outcome):
                    rc, _, _, summary = self._run_aggregate_script(
                        "pull_request",
                        base_ref,
                        head_ref,
                        {"OUT_PR_BASE_RELEASE_GUARD": outcome},
                    )
                    self.assertEqual(rc, expected_rc, msg=summary)

    def test_aggregate_verdict_keeps_non_protected_feature_base_advisory_and_push_skippable(self) -> None:
        rc_adv, _, _, summary_adv = self._run_aggregate_script(
            "pull_request",
            "develop",
            "fix/foo",
            {"OUT_PR_BASE_RELEASE_GUARD": "failure"},
        )
        self.assertEqual(rc_adv, 0, msg=summary_adv)
        self.assertIn("PR Base Release Guard", summary_adv)

        rc_push, _, _, summary_push = self._run_aggregate_script(
            "push",
            "main",
            "",
            {
                "OUT_CHECKOUT_BASE": "skipped",
                "OUT_PR_ISSUE_LINKAGE": "skipped",
                "OUT_PR_BASE_RELEASE_GUARD": "skipped",
                "OUT_RELEASE_BOARDING_PREFLIGHT": "skipped",
                "OUT_RELEASE_PR_OWNER_GATE": "skipped",
            },
        )
        self.assertEqual(rc_push, 0, msg=summary_push)


if __name__ == "__main__":
    unittest.main(verbosity=2)
