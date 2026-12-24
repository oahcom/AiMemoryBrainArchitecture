#!/usr/bin/env python3
"""Unit tests for check_pr_base_release_guard.py."""

from __future__ import annotations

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

    def test_no_active_release_main_base_fails_closed_without_label(self) -> None:
        code, out, err = self.run_guard(
            make_event(), ref("release/hotfix")
        )
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertIn("no valid active release branch could be verified", err)
        self.assertNotIn("allow-main-base", err)

    def test_no_active_release_main_base_blocks_even_with_allow_main_base_label(self) -> None:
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

    def test_allow_main_base_variants_are_blocked_fail_closed(self) -> None:
        for label in (
            "allow-main-base",
            "ALLOW-MAIN-BASE",
            " Allow-Main-Base ",
        ):
            for refs_input in (ref(ACTIVE), ref("release/hotfix")):
                with self.subTest(label=label, refs=refs_input):
                    code, out, err = self.run_guard(
                        make_event(labels=[label]), refs_input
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
            make_event(base=ACTIVE), ref(ACTIVE)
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
        self.assertIn("uses: actions/checkout@v4", workflow)
        self.assertIn("persist-credentials: false", workflow)
        self.assertIn("permissions:\n  contents: read\n  pull-requests: read", workflow)
        self.assertIn("branches: [main, 'release/**', 'hotfix/**']", pr_gate)
        self.assertIn("labeled", pr_gate)
        self.assertIn("unlabeled", pr_gate)
        self.assertIn("check_pr_base_release_guard.py", pr_gate)
        self.assertNotIn("allow-main-base", workflow)
        self.assertNotIn("allow-main-base", pr_gate)
        self.assertIn(
            "continue-on-error: ${{ !(github.base_ref == 'main' || startsWith(github.base_ref, 'release/') || startsWith(github.base_ref, 'hotfix/')) }}",
            pr_gate,
        )
        self.assertIn("PR_BASE_REF: ${{ github.base_ref }}", pr_gate)
        self.assertIn("is_protected_base_guard_target=true", pr_gate)
        self.assertIn(
            'hard_pairs+=("PR Base Release Guard=${{ steps.pr_base_release_guard.outcome }}")',
            pr_gate,
        )
        self.assertIn(
            'if [ "$is_protected_base_guard_target" != "true" ]; then',
            pr_gate,
        )
        self.assertIn(
            'python3 _trusted_base/scripts/ci/check_pr_base_release_guard.py "$GH_EVENT_PATH"',
            pr_gate,
        )
        self.assertLess(
            pr_gate.index("id: checkout_base"),
            pr_gate.index("id: pr_base_release_guard\n"),
        )
        self.assertIn(
            'if [ "${{ steps.checkout_base.outcome }}" != "success" ]; then',
            pr_gate,
        )
        self.assertIn(
            "for rel in scripts/ci/check_pr_base_release_guard.py scripts/ci/markdown_strip.py; do",
            pr_gate,
        )
        self.assertIn(
            'if [ ! -f "_trusted_base/scripts/ci/check_pr_base_release_guard.py" ] || [ ! -f "_trusted_base/scripts/ci/markdown_strip.py" ]; then',
            pr_gate,
        )
        hard_pairs_block = pr_gate.split("hard_pairs=(", 1)[1].split("\n          )", 1)[0]
        advisory_pairs_block = pr_gate.split("advisory_pairs=(", 1)[1].split("\n          )", 1)[0]
        self.assertIn(
            "pr_base_release_guard_tests=${{ steps.pr_base_release_guard_tests.outcome }}",
            hard_pairs_block,
        )
        self.assertNotIn("pr_base_release_guard_tests=", advisory_pairs_block)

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

if __name__ == "__main__":
    unittest.main(verbosity=2)
