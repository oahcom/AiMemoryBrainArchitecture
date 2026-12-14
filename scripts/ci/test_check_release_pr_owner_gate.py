#!/usr/bin/env python3
"""Unit tests for scripts/ci/check_release_pr_owner_gate.py."""

from __future__ import annotations

import io
import json
import os
import sys
import tempfile
import unittest
import urllib.error
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_release_pr_owner_gate as gate

SHA_1 = "1" * 40
SHA_2 = "2" * 40
SHA_3 = "3" * 40
SHA_MIXED = "aAbBcCdDeEfF0123456789aAbBcCdDeEfF012345"
REPO = "oahcom/AiMemoryBrainArchitecture"


def make_event(
    *,
    number: int = 4200,
    base_ref: str = "release/2026-12-13",
    head_ref: str = "feat/demo",
    head_sha: str = SHA_1,
    base_repo: str = REPO,
    head_repo: str = REPO,
    author: str = "contributor-user",
    draft: bool = False,
) -> dict:
    return {
        "pull_request": {
            "number": number,
            "draft": draft,
            "user": {"login": author},
            "base": {"ref": base_ref, "repo": {"full_name": base_repo}},
            "head": {"ref": head_ref, "sha": head_sha, "repo": {"full_name": head_repo}},
        }
    }


def make_comment(body: str, *, assoc: str = "OWNER", login: str = "oahcom") -> dict:
    return {"body": body, "author_association": assoc, "user": {"login": login}}


def receipt_marker(run: int, head: str, status: str, *, fp: str | None = None, fp_before_status: bool = False) -> str:
    if fp is None:
        return f"<!-- aimba-owner-gate: run={run}/2 head={head} status={status} -->"
    if fp_before_status:
        return f"<!-- aimba-owner-gate: run={run}/2 head={head} fp={fp} status={status} -->"
    return f"<!-- aimba-owner-gate: run={run}/2 head={head} status={status} fp={fp} -->"


def make_commit(author: str | None = "oahcom", committer: str | None = "web-flow") -> dict:
    return {
        "author": {"login": author} if author is not None else None,
        "committer": {"login": committer} if committer is not None else None,
    }


class FakeResponse:
    def __init__(self, payload: object, *, headers: dict[str, str] | None = None) -> None:
        self._raw = json.dumps(payload).encode("utf-8")
        self.headers = headers or {}

    def read(self) -> bytes:
        return self._raw

    def __enter__(self) -> FakeResponse:
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        return False


class ReleasePrOwnerGateTests(unittest.TestCase):
    def run_main(
        self,
        event: dict | None,
        comments: list[dict] | None = None,
        *,
        commits: list[dict] | None = None,
        commits_overflow: bool = False,
        commits_side_effect: Exception | None = None,
        token: str = "test-token",
        fetch_side_effect: Exception | None = None,
        extra_env: dict[str, str] | None = None,
    ) -> tuple[int, str, str]:
        with tempfile.TemporaryDirectory() as tmp:
            env = {
                "GITHUB_TOKEN": token,
                "GITHUB_API_URL": "https://api.github.test",
                gate.TRUSTED_LOGINS_ENV: "",
            }
            if extra_env:
                env.update(extra_env)
            if event is not None:
                event_path = Path(tmp) / "event.json"
                event_path.write_text(json.dumps(event), encoding="utf-8")
                env["GITHUB_EVENT_PATH"] = str(event_path)
            else:
                env["GITHUB_EVENT_PATH"] = ""

            out_buf, err_buf = io.StringIO(), io.StringIO()
            with mock.patch.dict(os.environ, env, clear=False):
                if fetch_side_effect is not None:
                    comments_patcher = mock.patch.object(gate, "fetch_pr_comments", side_effect=fetch_side_effect)
                elif comments is not None:
                    comments_patcher = mock.patch.object(gate, "fetch_pr_comments", return_value=comments)
                else:
                    comments_patcher = mock.patch.object(
                        gate, "fetch_pr_comments", side_effect=AssertionError("API must not be called")
                    )
                if commits_side_effect is not None:
                    commits_patcher = mock.patch.object(gate, "fetch_pr_commits", side_effect=commits_side_effect)
                elif commits_overflow:
                    commits_patcher = mock.patch.object(gate, "fetch_pr_commits", return_value=None)
                elif commits is not None:
                    commits_patcher = mock.patch.object(gate, "fetch_pr_commits", return_value=commits)
                else:
                    commits_patcher = mock.patch.object(
                        gate, "fetch_pr_commits", side_effect=AssertionError("commits API must not be called")
                    )
                with comments_patcher, commits_patcher, redirect_stdout(out_buf), redirect_stderr(err_buf):
                    rc = gate.main([])
            return rc, out_buf.getvalue(), err_buf.getvalue()

    def test_skip_non_release_bases_without_api(self) -> None:
        for base in ("main", "hotfix/2026-12-13", "develop"):
            with self.subTest(base=base):
                rc, out, err = self.run_main(make_event(base_ref=base))
                self.assertEqual(rc, 0)
                self.assertIn("Skipped:", out)
                self.assertEqual(err, "")

    def test_skip_draft_pr_without_api(self) -> None:
        rc, out, err = self.run_main(make_event(draft=True))
        self.assertEqual(rc, 0)
        self.assertIn("draft", out)
        self.assertEqual(err, "")

    def test_skip_trusted_same_repo_valid_sync_branch_requires_all_trusted_commits(self) -> None:
        for author in ("oahcom", "aimba-release-train", "github-actions[bot]"):
            with self.subTest(author=author):
                rc, out, err = self.run_main(
                    make_event(head_ref="sync/main-to-release-2026-12-13", author=author),
                    commits=[make_commit(author=author, committer="web-flow"), make_commit(author="oahcom", committer="oahcom")],
                )
                self.assertEqual(rc, 0)
                self.assertIn("trusted same-repo sync PR", out)
                self.assertEqual(err, "")

    def test_trusted_sync_pr_with_untrusted_commit_author_is_not_exempt(self) -> None:
        rc, _, err = self.run_main(
            make_event(head_ref="sync/main-to-release-2026-12-13", author="oahcom"),
            comments=[],
            commits=[
                make_commit(author="oahcom", committer="web-flow"),
                make_commit(author="regular-collaborator", committer="web-flow"),
            ],
        )
        self.assertEqual(rc, 1)
        self.assertIn("0/2", err)

    def test_trusted_sync_pr_rejects_missing_author_untrusted_committer_and_overflow(self) -> None:
        bad_commit_cases = (
            ("missing_author", [make_commit(author=None, committer="web-flow")]),
            ("untrusted_committer", [make_commit(author="oahcom", committer="regular-collaborator")]),
            ("missing_committer", [make_commit(author="oahcom", committer=None)]),
            ("empty_commits", []),
        )
        for label, bad_commits in bad_commit_cases:
            with self.subTest(case=label):
                rc, _, err = self.run_main(
                    make_event(head_ref="sync/main-to-release-2026-12-13", author="oahcom"),
                    comments=[],
                    commits=bad_commits,
                )
                self.assertEqual(rc, 1)
                self.assertIn("0/2", err)

        rc_ov, _, err_ov = self.run_main(
            make_event(head_ref="sync/main-to-release-2026-12-13", author="oahcom"),
            comments=[],
            commits_overflow=True,
        )
        self.assertEqual(rc_ov, 1)
        self.assertIn("0/2", err_ov)

    def test_fetch_pr_commits_handles_normal_empty_overflow_and_errors(self) -> None:
        one_commit = [make_commit("oahcom", "web-flow")]
        self.assertEqual(
            gate.fetch_pr_commits(REPO, 4200, "tok", opener=lambda req, timeout=20: FakeResponse(one_commit)),
            one_commit,
        )
        self.assertIsNone(gate.fetch_pr_commits(REPO, 4200, "tok", opener=lambda req, timeout=20: FakeResponse([])))
        self.assertIsNone(
            gate.fetch_pr_commits(REPO, 4200, "tok", opener=lambda req, timeout=20: FakeResponse(one_commit * 100))
        )
        self.assertIsNone(
            gate.fetch_pr_commits(
                REPO,
                4200,
                "tok",
                opener=lambda req, timeout=20: FakeResponse(one_commit, headers={"Link": '<https://api.github.test/p2>; rel="next"'}),
            )
        )
        with self.assertRaises(gate.GateError):
            gate.fetch_pr_commits(REPO, 4200, "")
        with self.assertRaises(gate.GateError):
            gate.fetch_pr_commits(REPO, 4200, "tok", opener=lambda req, timeout=20: (_ for _ in ()).throw(urllib.error.URLError("down")))

    def test_untrusted_author_sync_branch_is_not_exempt(self) -> None:
        rc, _, err = self.run_main(
            make_event(head_ref="sync/main-to-release-2026-12-13", author="regular-collaborator"),
            comments=[],
        )
        self.assertEqual(rc, 1)
        self.assertIn("0/2", err)

    def test_invalid_date_or_fork_sync_branch_is_not_exempt(self) -> None:
        cases = (
            make_event(head_ref="sync/main-to-release-2026-02-30", author="oahcom"),
            make_event(head_ref="sync/main-to-release-2026-12-13-extra", author="oahcom"),
            make_event(
                head_ref="sync/main-to-release-2026-12-13",
                author="oahcom",
                head_repo="attacker/AiMemoryBrainArchitecture",
            ),
        )
        for ev in cases:
            with self.subTest(head_ref=ev["pull_request"]["head"]["ref"]):
                rc, _, err = self.run_main(ev, comments=[])
                self.assertEqual(rc, 1)
                self.assertIn("0/2", err)

    def test_zero_receipts_blocks(self) -> None:
        rc, _, err = self.run_main(make_event(), comments=[])
        self.assertEqual(rc, 1)
        self.assertIn("0/2", err)

    def test_passed_receipt_matching_head_allows(self) -> None:
        comments = [make_comment(f"LGTM\n{receipt_marker(1, SHA_1, 'passed')}", login="oahcom")]
        rc, out, err = self.run_main(make_event(head_sha=SHA_1), comments=comments)
        self.assertEqual(rc, 0)
        self.assertIn("PASSED:", out)
        self.assertEqual(err, "")

    def test_passed_receipt_stale_head_without_matching_fp_blocks(self) -> None:
        comments = [make_comment(f"LGTM\n{receipt_marker(1, SHA_1, 'passed')}", login="oahcom")]
        rc, out, err = self.run_main(make_event(head_sha=SHA_2), comments=comments)
        self.assertEqual(rc, 1)
        self.assertEqual(out, "")
        self.assertIn("stale", err)
        self.assertIn(SHA_1[:12], err)
        self.assertIn(SHA_2[:12], err)

    def test_passed_receipt_stale_head_with_matching_fp_allows(self) -> None:
        fp_hex = "a1b2c3d4e5f60123456789abcdef0123"
        for fp_before in (False, True):
            with self.subTest(fp_before=fp_before):
                comments = [
                    make_comment(
                        receipt_marker(1, SHA_1, "passed", fp=fp_hex.upper(), fp_before_status=fp_before),
                        login="oahcom",
                    )
                ]
                rc, out, err = self.run_main(
                    make_event(head_sha=SHA_2),
                    comments=comments,
                    extra_env={gate.DIFF_FP_ENV: fp_hex.lower()},
                )
                self.assertEqual(rc, 0)
                self.assertIn("matching diff fingerprint", out)
                self.assertEqual(err, "")

    def test_passed_receipt_stale_head_with_mismatched_fp_blocks(self) -> None:
        comments = [make_comment(receipt_marker(1, SHA_1, "passed", fp="deadbeef1234"), login="oahcom")]
        rc, _, err = self.run_main(
            make_event(head_sha=SHA_2),
            comments=comments,
            extra_env={gate.DIFF_FP_ENV: "cafebabe5678"},
        )
        self.assertEqual(rc, 1)
        self.assertIn("stale", err)
        self.assertIn("deadbeef1234", err)

    def test_evaluate_receipts_accepts_diff_fingerprint_argument_and_event_field(self) -> None:
        receipt = gate.OwnerReceipt(1, SHA_1, "passed", fp="abcdef0123456789")
        event = {
            "number": 4200,
            "base_ref": "release/2026-12-14",
            "head_sha": SHA_2,
        }
        rc_arg, msg_arg = gate.evaluate_receipts(event, [receipt], diff_fingerprint="ABCDEF0123456789")
        self.assertEqual(rc_arg, 0)
        self.assertIn("matching diff fingerprint", msg_arg)

        event_with_fp = {**event, "diff_fingerprint": "abcdef0123456789"}
        rc_ev, msg_ev = gate.evaluate_receipts(event_with_fp, [receipt])
        self.assertEqual(rc_ev, 0)
        self.assertIn("matching diff fingerprint", msg_ev)

        rc_no_fp, msg_no_fp = gate.evaluate_receipts(event, [receipt])
        self.assertEqual(rc_no_fp, 1)
        self.assertIn("stale", msg_no_fp)

    def test_duplicate_fp_in_receipt_line_is_ignored(self) -> None:
        bad_line = f"<!-- aimba-owner-gate: run=1/2 head={SHA_1} fp=aaaa1111 status=passed fp=aaaa1111 -->"
        receipts = gate.extract_trusted_receipts([make_comment(bad_line, login="oahcom")])
        self.assertEqual(receipts, [])

    def test_auto_bypassed_receipt_allows(self) -> None:
        comments = [make_comment(receipt_marker(2, SHA_2, "auto_bypassed"), login="aimba-release-train")]
        rc, out, _ = self.run_main(make_event(head_sha=SHA_2), comments=comments)
        self.assertEqual(rc, 0)
        self.assertIn("status=auto_bypassed", out)

    def test_run_1_changes_requested_blocks_with_retry_hint(self) -> None:
        comments = [make_comment(receipt_marker(1, SHA_1, "changes_requested"), login="oahcom")]
        rc, _, err = self.run_main(make_event(head_sha=SHA_2), comments=comments)
        self.assertEqual(rc, 1)
        self.assertIn("/owner-review", err)
        self.assertIn("owner-review-retry", err)

    def test_run_2_changes_requested_same_head_blocks_case_insensitive_sha(self) -> None:
        comments = [
            make_comment(receipt_marker(1, SHA_1, "changes_requested"), login="oahcom"),
            make_comment(receipt_marker(2, SHA_MIXED.upper(), "changes_requested"), login="oahcom"),
        ]
        rc, _, err = self.run_main(make_event(head_sha=SHA_MIXED.lower()), comments=comments)
        self.assertEqual(rc, 1)
        self.assertIn("Push a new fix commit", err)

    def test_run_2_changes_requested_new_head_auto_passes(self) -> None:
        comments = [
            make_comment(receipt_marker(1, SHA_1, "changes_requested"), login="oahcom"),
            make_comment(receipt_marker(2, SHA_MIXED.lower(), "changes_requested"), login="oahcom"),
        ]
        rc, out, err = self.run_main(make_event(head_sha=SHA_3), comments=comments)
        self.assertEqual(rc, 0)
        self.assertIn("AUTO-PASSED:", out)
        self.assertIn("Chief Owner A", out)
        self.assertEqual(err, "")

    def test_single_comment_multiple_receipts_uses_last(self) -> None:
        body = "\n".join([
            "Run 1:",
            receipt_marker(1, SHA_1, "changes_requested"),
            "Run 2:",
            receipt_marker(2, SHA_2, "passed"),
        ])
        rc, out, err = self.run_main(make_event(head_sha=SHA_2), comments=[make_comment(body, login="oahcom")])
        self.assertEqual(rc, 0)
        self.assertIn("run=2/2", out)
        self.assertEqual(err, "")

    def test_untrusted_member_collaborator_and_external_forgeries_ignored(self) -> None:
        comments = [
            make_comment(receipt_marker(1, SHA_1, "passed"), assoc="MEMBER", login="some-member"),
            make_comment(receipt_marker(1, SHA_1, "passed"), assoc="COLLABORATOR", login="some-collab"),
            make_comment(receipt_marker(1, SHA_1, "passed"), assoc="NONE", login="random-attacker"),
            make_comment(receipt_marker(2, SHA_1, "auto_bypassed"), assoc="FIRST_TIME_CONTRIBUTOR", login="ext2"),
        ]
        rc, _, err = self.run_main(make_event(head_sha=SHA_1), comments=comments)
        self.assertEqual(rc, 1)
        self.assertIn("0/2", err)

    def test_markdown_code_blocks_blockquotes_inline_and_run_3_ignored(self) -> None:
        forged_body = "\n".join([
            "```markdown",
            receipt_marker(1, SHA_1, "passed"),
            "```",
            "~~~",
            receipt_marker(1, SHA_1, "passed"),
            "~~~",
            f"> {receipt_marker(1, SHA_1, 'passed')}",
            "> quoted intro",
            receipt_marker(1, SHA_1, "passed"),
            "",
            f"    {receipt_marker(1, SHA_1, 'passed')}",
            f"inline text {receipt_marker(1, SHA_1, 'passed')}",
            f"<!-- aimba-owner-gate: run=3/2 head={SHA_1} status=passed -->",
        ])
        rc, _, err = self.run_main(make_event(head_sha=SHA_1), comments=[make_comment(forged_body, login="oahcom")])
        self.assertEqual(rc, 1)
        self.assertIn("0/2", err)

    def test_trusted_bot_and_env_override_logins_accepted(self) -> None:
        comments_bot = [make_comment(receipt_marker(1, SHA_1, "passed"), assoc="NONE", login="github-actions[bot]")]
        rc1, out1, _ = self.run_main(make_event(head_sha=SHA_1), comments=comments_bot)
        self.assertEqual(rc1, 0)
        self.assertIn("PASSED:", out1)

        comments_extra = [make_comment(receipt_marker(1, SHA_1, "passed"), assoc="NONE", login="Aimba-Bot[bot]")]
        rc2, out2, _ = self.run_main(
            make_event(head_sha=SHA_1),
            comments=comments_extra,
            extra_env={gate.TRUSTED_LOGINS_ENV: "aimba-bot[bot]"},
        )
        self.assertEqual(rc2, 0)
        self.assertIn("PASSED:", out2)

    def test_fetch_pr_comments_pagination_and_overflow_fails_closed(self) -> None:
        page1 = [make_comment(f"noise {i}", assoc="NONE", login="u") for i in range(100)]
        page2 = [make_comment(receipt_marker(1, SHA_1, "passed"), login="oahcom")]
        requested_urls: list[str] = []

        def fake_opener(req, timeout=20):
            requested_urls.append(req.full_url)
            if req.full_url.endswith("&page=1"):
                return FakeResponse(page1)
            if req.full_url.endswith("&page=2"):
                return FakeResponse(page2)
            raise AssertionError(f"Unexpected page URL: {req.full_url}")

        fetched = gate.fetch_pr_comments(REPO, 4200, "tok", api_url="https://api.github.test", opener=fake_opener)
        self.assertEqual(len(requested_urls), 2)
        self.assertEqual(len(fetched), 101)
        receipts = gate.extract_trusted_receipts(fetched)
        self.assertEqual(len(receipts), 1)
        self.assertEqual(receipts[0].status, "passed")

        def endless_opener(req, timeout=20):
            return FakeResponse(page1)

        with self.assertRaises(gate.GateError) as ctx:
            gate.fetch_pr_comments(REPO, 4200, "tok", api_url="https://api.github.test", opener=endless_opener)
        self.assertIn("exceeded 50 pages", str(ctx.exception))

    def test_api_failure_and_missing_event_or_token_fail_closed(self) -> None:
        def failing_opener(req, timeout=20):
            raise urllib.error.URLError("network down")

        with self.assertRaises(gate.GateError):
            gate.fetch_pr_comments(REPO, 4200, "tok", opener=failing_opener)

        rc, _, err = self.run_main(make_event(), fetch_side_effect=gate.GateError("HTTP 500"))
        self.assertEqual(rc, 1)
        self.assertIn("failed closed", err)

        rc_empty, _, err_empty = self.run_main(None)
        self.assertEqual(rc_empty, 1)
        self.assertIn("GITHUB_EVENT_PATH", err_empty)

        with tempfile.TemporaryDirectory() as tmp:
            missing = str(Path(tmp) / "does-not-exist.json")
            out_buf, err_buf = io.StringIO(), io.StringIO()
            with mock.patch.dict(os.environ, {"GITHUB_EVENT_PATH": missing, "GITHUB_TOKEN": "tok"}, clear=False):
                with redirect_stdout(out_buf), redirect_stderr(err_buf):
                    rc_missing = gate.main([])
            self.assertEqual(rc_missing, 1)
            self.assertIn("Cannot read event JSON", err_buf.getvalue())

        with self.assertRaises(gate.GateError):
            gate.fetch_pr_comments(REPO, 4200, "")

    def test_pr_gate_workflow_wires_trusted_base_hard_gate(self) -> None:
        pr_gate = (Path(__file__).resolve().parents[2] / ".github" / "workflows" / "pr-gate.yml").read_text(
            encoding="utf-8"
        )
        unit_step = pr_gate.split("- name: Release PR Owner Gate unit tests", 1)[1].split("- name: Release PR Owner Gate", 1)[0]
        gate_step = pr_gate.split("- name: Release PR Owner Gate\n", 1)[1].split("- name: Aggregate Test reachability verdict", 1)[0]
        agg_step = pr_gate.split("- name: Aggregate Test reachability verdict", 1)[1]

        self.assertIn("_trusted_base/scripts/ci/test_check_release_pr_owner_gate.py", unit_step)
        self.assertIn("python3 scripts/ci/test_check_release_pr_owner_gate.py", unit_step)
        self.assertNotIn("continue-on-error: true", unit_step)

        self.assertIn("python3 _trusted_base/scripts/ci/check_release_pr_owner_gate.py", gate_step)
        self.assertIn("origin/main:${rel}", gate_step)
        self.assertNotIn("python3 scripts/ci/check_release_pr_owner_gate.py", gate_step)
        self.assertIn("AIMBA_OWNER_GATE_TRUSTED_LOGINS", gate_step)
        self.assertNotIn("continue-on-error: true", gate_step)

        self.assertIn("release_pr_owner_gate_tests=${{ steps.release_pr_owner_gate_tests.outcome }}", agg_step)
        self.assertIn("release_pr_owner_gate=${{ steps.release_pr_owner_gate.outcome }}", agg_step)


    def test_duplicate_run_1_receipts_with_new_head_still_blocks_for_run_2(self) -> None:
        comments = [
            make_comment(receipt_marker(1, SHA_1, "changes_requested"), login="oahcom"),
            make_comment(receipt_marker(1, SHA_1, "changes_requested"), login="oahcom"),
        ]
        rc, _, err = self.run_main(make_event(head_sha=SHA_2), comments=comments)
        self.assertEqual(rc, 1)
        self.assertIn("1/2", err)
        self.assertIn("/owner-review", err)

    def test_unicode_line_separators_cannot_bypass_blockquote_or_code(self) -> None:
        marker = receipt_marker(1, SHA_1, "passed")
        for sep in ("\u2028", "\u2029", "\u0085", "\x0b", "\x0c"):
            with self.subTest(sep=repr(sep)):
                body = f"> quoted{sep}{marker}\n    code{sep}{marker}\n```\n```{sep}{marker}"
                rc, _, err = self.run_main(make_event(head_sha=SHA_1), comments=[make_comment(body, login="oahcom")])
                self.assertEqual(rc, 1)
                self.assertIn("0/2", err)

if __name__ == "__main__":
    unittest.main(verbosity=2)
