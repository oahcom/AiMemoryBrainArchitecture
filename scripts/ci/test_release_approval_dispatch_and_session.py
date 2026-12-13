#!/usr/bin/env python3
"""Unit tests for canonical A-I Owner release approval gate (scripts/ci/release_approval.py)."""

from __future__ import annotations

import os
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import release_approval as ra  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[2]
SHA = "a" * 40



class ReleaseApprovalDispatchAndSessionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.config = ra.load_release_owners()

    def test_owner_eval_timeout_defaults_and_environment_override(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(ra._resolve_owner_eval_timeout(None), 2400)
            with patch.object(ra.subprocess, "run", return_value=unittest.mock.Mock(stdout="", stderr="")) as run:
                ra.dispatch_chatgpt_owner_eval_with_session(["fake"], "prompt", require_session_id=False)
                self.assertEqual(run.call_args.kwargs["timeout"], 2400)
        with patch.dict(os.environ, {"AIMBA_OWNER_EVAL_TIMEOUT_SECONDS": "3600"}, clear=True):
            self.assertEqual(ra._resolve_owner_eval_timeout(None), 3600)
            with patch.object(ra.subprocess, "run", return_value=unittest.mock.Mock(stdout="", stderr="")) as run:
                ra.dispatch_chatgpt_owner_eval_with_session(["fake"], "prompt", require_session_id=False)
                self.assertEqual(run.call_args.kwargs["timeout"], 3600)
        self.assertEqual(ra._resolve_owner_eval_timeout(900), 900)

    def test_owner_eval_timeout_invalid_environment_fails_loudly(self) -> None:
        for value in ("abc", "59", "0", "-1", ""):
            with self.subTest(value=value), patch.dict(
                os.environ, {"AIMBA_OWNER_EVAL_TIMEOUT_SECONDS": value}, clear=True
            ):
                with self.assertRaisesRegex(ValueError, "AIMBA_OWNER_EVAL_TIMEOUT_SECONDS"):
                    ra._resolve_owner_eval_timeout(None)

    def test_outcome_unknown_retry_configuration_defaults_and_overrides(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(ra._resolve_outcome_unknown_retries(None), 2)
        with patch.dict(
            os.environ, {"AIMBA_OWNER_EVAL_OUTCOME_UNKNOWN_RETRIES": "5"}, clear=True
        ):
            self.assertEqual(ra._resolve_outcome_unknown_retries(None), 5)
        self.assertEqual(ra._resolve_outcome_unknown_retries(0), 0)
        self.assertEqual(ra._resolve_outcome_unknown_retries(3), 3)

    def test_outcome_unknown_retry_configuration_rejects_invalid_values(self) -> None:
        for value in ("abc", "", "-1", "6", "1.5"):
            with self.subTest(value=value), patch.dict(
                os.environ,
                {"AIMBA_OWNER_EVAL_OUTCOME_UNKNOWN_RETRIES": value},
                clear=True,
            ):
                with self.assertRaisesRegex(
                    ValueError, "AIMBA_OWNER_EVAL_OUTCOME_UNKNOWN_RETRIES"
                ):
                    ra._resolve_outcome_unknown_retries(None)
        for value in (-1, 6, True, 1.5):
            with self.subTest(explicit=value), self.assertRaises(ValueError):
                ra._resolve_outcome_unknown_retries(value)

    def test_dispatcher_retries_transient_outcome_unknown_and_sleeps_linearly(self) -> None:
        sid = "11111111-1111-4111-8111-111111111111"
        transient = subprocess.CalledProcessError(
            1, ["fake"], stderr="temporary OUTCOME_UNKNOWN"
        )
        success = unittest.mock.Mock(
            stdout="approval output",
            stderr=f"verified_conversation_id={sid}",
        )
        sleeps = []
        with patch.object(
            ra.subprocess, "run", side_effect=[transient, transient, success]
        ) as run:
            output, got_sid = ra.dispatch_chatgpt_owner_eval_with_session(
                ["fake"], "prompt",
                max_outcome_unknown_retries=2,
                retry_delay_seconds=3,
                sleep_fn=sleeps.append,
            )
        self.assertEqual(output, "approval output")
        self.assertEqual(got_sid, sid)
        self.assertEqual(run.call_count, 3)
        self.assertEqual(sleeps, [3, 6])

    def test_dispatcher_exhausted_outcome_unknown_retries_fail_closed(self) -> None:
        transient = subprocess.CalledProcessError(
            1, ["fake"], stderr="OUTCOME_UNKNOWN: receipt pending"
        )
        with patch.object(ra.subprocess, "run", side_effect=transient) as run:
            with self.assertRaisesRegex(
                RuntimeError, r"OUTCOME_UNKNOWN after 3 attempts"
            ):
                ra.dispatch_chatgpt_owner_eval_with_session(
                    ["fake"], "prompt",
                    require_session_id=False,
                    max_outcome_unknown_retries=2,
                    retry_delay_seconds=0,
                )
        self.assertEqual(run.call_count, 3)

    def test_dispatcher_does_not_retry_non_outcome_unknown_errors(self) -> None:
        failure = subprocess.CalledProcessError(
            7, ["fake"], stderr="authentication failed"
        )
        with patch.object(ra.subprocess, "run", side_effect=failure) as run:
            with self.assertRaisesRegex(RuntimeError, "authentication failed"):
                ra.dispatch_chatgpt_owner_eval_with_session(
                    ["fake"], "prompt",
                    require_session_id=False,
                    max_outcome_unknown_retries=5,
                    retry_delay_seconds=0,
                )
        run.assert_called_once()

    def test_dispatcher_does_not_retry_outcome_unknown_with_fatal_authentication_stderr(self) -> None:
        failure = subprocess.CalledProcessError(
            1,
            ["fake"],
            stderr="Authentication failed; previous OUTCOME_UNKNOWN receipt unavailable",
        )
        with patch.object(ra.subprocess, "run", side_effect=failure) as run:
            with self.assertRaisesRegex(RuntimeError, "Authentication failed"):
                ra.dispatch_chatgpt_owner_eval_with_session(
                    ["fake"],
                    "prompt",
                    require_session_id=False,
                    max_outcome_unknown_retries=5,
                    retry_delay_seconds=0,
                )
        run.assert_called_once()

    def test_dispatcher_does_not_retry_when_outcome_unknown_appears_only_in_stdout(self) -> None:
        failure = subprocess.CalledProcessError(
            1,
            ["fake"],
            output="OUTCOME_UNKNOWN",
            stderr="",
        )
        with patch.object(ra.subprocess, "run", side_effect=failure) as run:
            with self.assertRaisesRegex(RuntimeError, "OUTCOME_UNKNOWN"):
                ra.dispatch_chatgpt_owner_eval_with_session(
                    ["fake"],
                    "prompt",
                    require_session_id=False,
                    max_outcome_unknown_retries=5,
                    retry_delay_seconds=0,
                )
        run.assert_called_once()

    def test_dispatcher_does_not_retry_permission_or_syntax_errors_with_outcome_unknown(self) -> None:
        failures = (
            "PermissionError: [Errno 13] Operation not permitted\nOUTCOME_UNKNOWN",
            "invalid syntax near OUTCOME_UNKNOWN",
        )
        for stderr in failures:
            with self.subTest(stderr=stderr):
                failure = subprocess.CalledProcessError(
                    1, ["fake"], stderr=stderr
                )
                with patch.object(
                    ra.subprocess, "run", side_effect=failure
                ) as run:
                    with self.assertRaises(RuntimeError):
                        ra.dispatch_chatgpt_owner_eval_with_session(
                            ["fake"],
                            "prompt",
                            require_session_id=False,
                            max_outcome_unknown_retries=5,
                            retry_delay_seconds=0,
                        )
                run.assert_called_once()

    def test_build_prompt_contains_anti_bias_independent_verification_directives(self) -> None:
        prompt = ra.build_owner_review_prompt(
            REPO_ROOT,
            "D",
            self.config,
            release_branch="release/2026-12-05",
            release_sha=SHA,
            pr_numbers=[2808],
            changed_files=["crates/memory-storage-sqlite/src/lib.rs"],
            diff_summary="storage change",
        )
        self.assertIn("Anti-Bias & Independent Verification", prompt)
        self.assertIn("skeptical and adversarial", prompt)
        self.assertIn("Do NOT anchor on green CI checks", prompt)
        self.assertIn("exact repository file paths, symbols", prompt)
        self.assertIn("ANY real defect or material unverified risk", prompt)
        self.assertIn("session_id: NOT_AVAILABLE\n", prompt)
        self.assertNotIn("session_id: NOT_AVAILABLE (", prompt)
        block_start = prompt.index("AIMBA_RELEASE_APPROVAL:\n")
        sample_reply = (
            prompt[block_start:]
            .replace("verdict: APPROVE or REJECT", "verdict: APPROVE")
            .replace("rejected_prs: <comma-separated PR numbers if REJECT, else none>", "rejected_prs: none")
            .replace("summary: <concise one-line rationale>", "summary: Verified crates/memory-storage-sqlite/src/lib.rs invariants.")
        )
        parsed_sample, sample_reason = ra.parse_owner_approval(
            sample_reply,
            expected_owner="D",
            expected_sha=SHA,
            expected_session_id="11111111-1111-4111-8111-111111111199",
        )
        self.assertIsNotNone(parsed_sample, sample_reason)
        self.assertEqual(parsed_sample.session_id, "11111111-1111-4111-8111-111111111199")
        self.assertIn("Never fabricate a session UUID", prompt)
        self.assertIn("trusted dispatcher binds your verified `session_id` automatically", prompt)

    def test_approve_summary_rejects_boilerplate_and_short_text_but_accepts_technical_rationale(self) -> None:
        sid = "11111111-1111-4111-8111-111111111101"

        def approval(summary: str) -> str:
            return (
                "AIMBA_RELEASE_APPROVAL:\n"
                "owner: D\n"
                f"release_sha: {SHA}\n"
                f"session_id: {sid}\n"
                "verdict: APPROVE\n"
                "rejected_prs: none\n"
                f"summary: {summary}\n"
            )

        for summary in ("ok", "Looks good!", "ship it", "fine", "short"):
            with self.subTest(summary=summary):
                parsed, reason = ra.parse_owner_approval(
                    approval(summary), expected_owner="D", expected_sha=SHA, expected_session_id=sid
                )
                self.assertIsNone(parsed)
                self.assertEqual(
                    reason,
                    "Owner D: summary must cite concrete review rationale (boilerplate/too short)",
                )

        parsed, status = ra.parse_owner_approval(
            approval("SQLite transaction rollback preserves the forget fence invariant."),
            expected_owner="D",
            expected_sha=SHA,
            expected_session_id=sid,
        )
        self.assertEqual(status, "OK")
        self.assertIsNotNone(parsed)

    def test_all_nine_baseline_owner_prompts_exist(self) -> None:
        self.assertEqual(set(self.config["owners"].keys()), set("ABCDEFGHI"))
        for owner_id, spec in self.config["owners"].items():
            prompt_path = REPO_ROOT / spec["prompt_path"]
            self.assertTrue(
                prompt_path.is_file(),
                f"Missing baseline prompt for Owner {owner_id}: {prompt_path}",
            )

    def test_resolve_impacted_owners_maps_crates_and_bilateral_i(self) -> None:
        module_owners, chief = ra.resolve_impacted_owners(
            [
                "crates/memory-domain/src/lib.rs",
                "crates/memory-storage-sqlite/src/forget_fence.rs",
                "crates/bmcp-server/src/main.rs",
                "scripts/ci/check_test_reachability.py",
            ],
            self.config,
        )
        self.assertEqual(chief, "A")
        # B (memory-domain), D (memory-storage-sqlite), H (bmcp-server),
        # I (bilateral forget/fence co-trigger).
        self.assertEqual(module_owners, ["B", "D", "H", "I"])

    def test_build_prompt_reuses_baseline_prompt_and_exact_sha(self) -> None:
        prompt = ra.build_owner_review_prompt(
            REPO_ROOT,
            "D",
            self.config,
            release_branch="release/2026-12-04",
            release_sha=SHA,
            pr_numbers=[2705],
            changed_files=["crates/memory-store/src/lib.rs"],
            diff_summary="1 file changed, 10 insertions(+)",
        )
        self.assertIn(SHA, prompt)
        self.assertIn("AIMBA_RELEASE_APPROVAL:", prompt)
        self.assertIn("Owner D", prompt)

    def test_parse_owner_approval_strict_sha_and_reject_prs(self) -> None:
        sid_d = "11111111-1111-4111-8111-111111111102"
        sid_i = "11111111-1111-4111-8111-111111111103"
        good_text = (
            "Reviewed diff.\n\n"
            "AIMBA_RELEASE_APPROVAL:\n"
            "owner: D\n"
            f"release_sha: {SHA}\n"
            f"session_id: {sid_d}\n"
            "verdict: APPROVE\n"
            "rejected_prs: none\n"
            "summary: Storage persistence and invariants verified.\n"
        )
        parsed, status = ra.parse_owner_approval(
            good_text, expected_owner="D", expected_sha=SHA, expected_session_id=sid_d
        )
        self.assertEqual(status, "OK")
        assert parsed is not None
        self.assertEqual(parsed.verdict, "APPROVE")

        # SHA mismatch must Fail-Closed
        bad_sha, status = ra.parse_owner_approval(
            good_text, expected_owner="D", expected_sha="b" * 40, expected_session_id=sid_d
        )
        self.assertIsNone(bad_sha)
        self.assertIn("release_sha mismatch", status)

        # REJECT extracts offending PR numbers
        reject_text = (
            "AIMBA_RELEASE_APPROVAL:\n"
            "owner: I\n"
            f"release_sha: {SHA}\n"
            f"session_id: {sid_i}\n"
            "verdict: REJECT\n"
            "rejected_prs: #2710, #2712\n"
            "summary: Missing fence check.\n"
        )
        rej, status = ra.parse_owner_approval(
            reject_text, expected_owner="I", expected_sha=SHA, expected_session_id=sid_i
        )
        self.assertEqual(status, "OK")
        assert rej is not None
        self.assertEqual(rej.verdict, "REJECT")
        self.assertEqual(rej.rejected_prs, (2710, 2712))

    def test_not_available_session_id_is_bound_to_trusted_dispatcher_session(self) -> None:
        trusted_sid = "11111111-1111-4111-8111-111111111111"
        block = (
            "AIMBA_RELEASE_APPROVAL:\n"
            "owner: D\n"
            f"release_sha: {SHA}\n"
            "session_id: NOT_AVAILABLE\n"
            "verdict: APPROVE\n"
            "rejected_prs: none\n"
            "summary: SQLite transaction rollback preserves the forget fence invariant.\n"
        )
        parsed, reason = ra.parse_owner_approval(
            block,
            expected_owner="D",
            expected_sha=SHA,
            expected_session_id=trusted_sid,
            require_expected_session_id=True,
        )
        self.assertEqual(reason, "OK")
        self.assertIsNotNone(parsed)
        self.assertEqual(parsed.session_id, trusted_sid)

    def test_mismatched_session_id_is_rejected_even_with_trusted_dispatcher_session(self) -> None:
        trusted_sid = "11111111-1111-4111-8111-111111111111"
        fake_sid = "22222222-2222-4222-8222-222222222222"
        block = (
            "AIMBA_RELEASE_APPROVAL:\n"
            "owner: D\n"
            f"release_sha: {SHA}\n"
            f"session_id: {fake_sid}\n"
            "verdict: APPROVE\n"
            "rejected_prs: none\n"
            "summary: SQLite transaction rollback preserves the forget fence invariant.\n"
        )
        parsed, reason = ra.parse_owner_approval(
            block,
            expected_owner="D",
            expected_sha=SHA,
            expected_session_id=trusted_sid,
            require_expected_session_id=True,
        )
        self.assertIsNone(parsed)
        self.assertIn("session_id mismatch", reason)

    def test_not_available_session_id_is_rejected_without_trusted_dispatcher_session(self) -> None:
        block = (
            "AIMBA_RELEASE_APPROVAL:\n"
            "owner: D\n"
            f"release_sha: {SHA}\n"
            "session_id: NOT_AVAILABLE\n"
            "verdict: APPROVE\n"
            "rejected_prs: none\n"
            "summary: SQLite transaction rollback preserves the forget fence invariant.\n"
        )
        # Default fail-closed requires dispatcher expected_session_id
        parsed_default, reason_default = ra.parse_owner_approval(
            block,
            expected_owner="D",
            expected_sha=SHA,
        )
        self.assertIsNone(parsed_default)
        self.assertIn("missing required dispatcher expected_session_id", reason_default)

        # Even with explicit opt-out, placeholder session_id is still rejected
        parsed, reason = ra.parse_owner_approval(
            block,
            expected_owner="D",
            expected_sha=SHA,
            require_expected_session_id=False,
        )
        self.assertIsNone(parsed)
        self.assertIn("missing valid session_id", reason)

    def test_verify_all_owners_requires_bi_plus_chief_a_distinct_sessions(self) -> None:
        sid_b = "11111111-1111-4111-8111-11111111111b"
        sid_d = "11111111-1111-4111-8111-11111111111d"
        sid_a = "11111111-1111-4111-8111-11111111111a"
        sid_worker = "99999999-9999-4999-8999-999999999991"
        sid_same = "22222222-2222-4222-8222-222222222222"
        approvals = [
            ra.OwnerApproval("B", SHA, sid_b, "APPROVE", (), "ok"),
            ra.OwnerApproval("D", SHA, sid_d, "APPROVE", (), "ok"),
            ra.OwnerApproval("A", SHA, sid_a, "APPROVE", (), "ok"),
        ]
        ok = ra.verify_all_owner_approvals(
            ["B", "D"], "A", approvals, expected_sha=SHA, forbidden_sessions=[sid_worker]
        )
        self.assertTrue(ok.approved)

        # Missing Chief Owner A must block
        no_a = ra.verify_all_owner_approvals(
            ["B", "D"], "A", approvals[:2], expected_sha=SHA, forbidden_sessions=[sid_worker]
        )
        self.assertFalse(no_a.approved)
        self.assertEqual(no_a.missing_owners, ("A",))

        # Reused session across owners must block
        dup = [
            ra.OwnerApproval("B", SHA, sid_same, "APPROVE", (), "ok"),
            ra.OwnerApproval("D", SHA, sid_same, "APPROVE", (), "ok"),
            ra.OwnerApproval("A", SHA, sid_a, "APPROVE", (), "ok"),
        ]
        dup_res = ra.verify_all_owner_approvals(["B", "D"], "A", dup, expected_sha=SHA, forbidden_sessions=[sid_worker])
        self.assertFalse(dup_res.approved)

        # Any owner REJECT blocks and returns offending PRs
        rej = [
            ra.OwnerApproval("B", SHA, sid_b, "APPROVE", (), "ok"),
            ra.OwnerApproval("D", SHA, sid_d, "REJECT", (2715,), "conflict"),
            ra.OwnerApproval("A", SHA, sid_a, "APPROVE", (), "ok"),
        ]
        rej_res = ra.verify_all_owner_approvals(["B", "D"], "A", rej, expected_sha=SHA, forbidden_sessions=[sid_worker])
        self.assertFalse(rej_res.approved)
        self.assertEqual(rej_res.rejected_owners, ("D",))
        self.assertEqual(rej_res.rejected_prs, (2715,))


if __name__ == "__main__":
    unittest.main()
