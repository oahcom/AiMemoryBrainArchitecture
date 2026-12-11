from __future__ import annotations

import json
import unittest

from scripts.ci.fast_track.train_commit_verifier import (
    PullRequestInfo,
    REASON_L04_DIFF_TAMPERED,
    REASON_L04_DIRECT_PUSH,
    REASON_L06_MANUAL_MERGE,
    REASON_L06_NO_RECEIPT,
    REASON_VERIFIED,
    TrainCommitVerifier,
    build_receipt_ref,
)
from scripts.ci.fast_track.train_exempt_gate import (
    DECISION_SKIP,
    DECISION_STRICT,
    TrainExemptGate,
)
from tests.ci.fast_track.test_train_commit_verifier import (
    FIXED_NOW,
    FakeTrainGitClient,
    TEST_ACTOR_ID,
    TEST_REPO,
    TEST_SECRET,
    _make_signed_receipt_json,
)


class TestTrainExemptGate(unittest.TestCase):
    def setUp(self) -> None:
        self.git = FakeTrainGitClient()
        self.verifier = TrainCommitVerifier(
            git_client=self.git,
            hmac_secret=TEST_SECRET,
            controlled_automerge_actor_id=TEST_ACTOR_ID,
            expected_repo=TEST_REPO,
            now_provider=lambda: FIXED_NOW,
        )
        self.gate = TrainExemptGate(verifier=self.verifier)

    def _register_valid_fast_track_pr(
        self, commit_sha: str, pr_number: int, head_sha: str, base_branch: str
    ) -> None:
        self.git.commits.append(commit_sha)
        self.git.prs_by_commit[commit_sha] = [
            PullRequestInfo(
                pr_number=pr_number, head_sha=head_sha, merged_by_id=TEST_ACTOR_ID
            )
        ]
        patch_id = f"patch-{pr_number}"
        self.git.patch_ids[commit_sha] = patch_id
        self.git.receipts[build_receipt_ref(pr_number, head_sha)] = _make_signed_receipt_json(
            pr_number=pr_number,
            head_sha=head_sha,
            base_branch=base_branch,
            merge_commit_sha=commit_sha,
            expected_patch_id=patch_id,
        )

    def test_mixed_train_two_fast_track_and_one_legacy_pr(self) -> None:
        target = "release/2026-12-11"
        self._register_valid_fast_track_pr("c1", 1001, "h1001", target)
        self._register_valid_fast_track_pr("c2", 1002, "h1002", target)

        self.git.commits.append("c3")
        self.git.prs_by_commit["c3"] = [
            PullRequestInfo(pr_number=1003, head_sha="h1003", merged_by_id="123456")
        ]

        manifest = self.gate.evaluate_train("main", target, target)
        self.assertEqual(manifest.total_commits, 3)
        self.assertEqual(manifest.total_prs, 3)
        self.assertEqual(manifest.skipped_pr_count, 2)
        self.assertEqual(manifest.strict_pr_count, 1)
        self.assertTrue(manifest.requires_strict_owner_review)

        by_pr = {d.pr_number: d for d in manifest.pr_decisions}
        self.assertEqual(by_pr[1001].decision, DECISION_SKIP)
        self.assertEqual(by_pr[1001].reason_code, REASON_VERIFIED)
        self.assertEqual(by_pr[1002].decision, DECISION_SKIP)
        self.assertEqual(by_pr[1002].reason_code, REASON_VERIFIED)
        self.assertEqual(by_pr[1003].decision, DECISION_STRICT)
        self.assertEqual(by_pr[1003].reason_code, REASON_L06_MANUAL_MERGE)

    def test_all_legacy_historical_train_100_percent_smooth_fallback(self) -> None:
        target = "release/2026-12-11"
        self.git.commits = ["leg1", "leg2", "leg3"]
        self.git.prs_by_commit["leg1"] = [
            PullRequestInfo(pr_number=2001, head_sha="hl1", merged_by_id="777777")
        ]
        self.git.prs_by_commit["leg2"] = [
            PullRequestInfo(pr_number=2002, head_sha="hl2", merged_by_id=TEST_ACTOR_ID)
        ]
        self.git.prs_by_commit["leg3"] = [
            PullRequestInfo(pr_number=2003, head_sha="hl3", merged_by_id="888888")
        ]

        manifest = self.gate.evaluate_train("main", target, target)
        self.assertEqual(manifest.total_commits, 3)
        self.assertEqual(manifest.total_prs, 3)
        self.assertEqual(manifest.skipped_pr_count, 0)
        self.assertEqual(manifest.strict_pr_count, 3)
        self.assertTrue(manifest.requires_strict_owner_review)

        by_pr = {d.pr_number: d for d in manifest.pr_decisions}
        self.assertEqual(by_pr[2001].decision, DECISION_STRICT)
        self.assertEqual(by_pr[2001].reason_code, REASON_L06_MANUAL_MERGE)
        self.assertEqual(by_pr[2002].decision, DECISION_STRICT)
        self.assertEqual(by_pr[2002].reason_code, REASON_L06_NO_RECEIPT)
        self.assertEqual(by_pr[2003].decision, DECISION_STRICT)
        self.assertEqual(by_pr[2003].reason_code, REASON_L06_MANUAL_MERGE)

        parsed = json.loads(manifest.to_json())
        self.assertEqual(parsed["strict_pr_count"], 3)
        self.assertEqual(parsed["skipped_pr_count"], 0)

    def test_multi_commit_pr_fails_closed_if_any_commit_unbound(self) -> None:
        target = "release/2026-12-11"
        self._register_valid_fast_track_pr("c_ok", 3001, "h3001", target)
        self.git.commits.append("c_bad")
        self.git.prs_by_commit["c_bad"] = [
            PullRequestInfo(pr_number=3001, head_sha="h3001", merged_by_id=TEST_ACTOR_ID)
        ]
        self.git.patch_ids["c_bad"] = "tampered-patch-id"

        manifest = self.gate.evaluate_train("main", target, target)
        self.assertEqual(manifest.total_commits, 2)
        self.assertEqual(manifest.total_prs, 1)
        self.assertEqual(manifest.skipped_pr_count, 0)
        self.assertEqual(manifest.strict_pr_count, 1)
        self.assertEqual(manifest.pr_decisions[0].decision, DECISION_STRICT)
        # P1-1: a receipt binds exactly one merge commit; the extra commit in the
        # same PR is therefore an unbound/direct-push commit and fails closed.
        self.assertEqual(manifest.pr_decisions[0].reason_code, REASON_L04_DIRECT_PUSH)

    def test_unbound_direct_push_commit_forces_strict_review(self) -> None:
        target = "release/2026-12-11"
        self._register_valid_fast_track_pr("c_ft", 4001, "h4001", target)
        self.git.commits.append("c_unbound")
        self.git.prs_by_commit["c_unbound"] = []

        manifest = self.gate.evaluate_train("main", target, target)
        self.assertEqual(manifest.skipped_pr_count, 1)
        self.assertEqual(manifest.strict_pr_count, 1)
        self.assertTrue(manifest.requires_strict_owner_review)
        unbound_decisions = [d for d in manifest.pr_decisions if d.pr_number is None]
        self.assertEqual(len(unbound_decisions), 1)
        self.assertEqual(unbound_decisions[0].decision, DECISION_STRICT)
        self.assertEqual(unbound_decisions[0].reason_code, REASON_L04_DIRECT_PUSH)



class TrainExemptGateMainWhitespaceSecretTest(unittest.TestCase):
    """R1-01: train_exempt_gate.main must fail closed when FAST_TRACK_HMAC_SECRET is whitespace-only."""

    def test_main_fails_closed_on_ascii_and_unicode_whitespace_env_secret(self) -> None:
        from unittest import mock
        from scripts.ci.fast_track import train_exempt_gate

        target = "release/2026-12-11"
        commit_sha = "c" * 40
        head_sha = "h" * 40
        patch_id = "patch-id-gate-ws"
        receipt_json = _make_signed_receipt_json(
            pr_number=5001,
            head_sha=head_sha,
            merge_commit_sha=commit_sha,
            expected_patch_id=patch_id,
            base_branch=target,
        )
        fake_git = FakeTrainGitClient()
        fake_git.commits = [commit_sha]
        fake_git.prs_by_commit[commit_sha] = [
            PullRequestInfo(
                pr_number=5001,
                head_sha=head_sha,
                merged_by_id=TEST_ACTOR_ID,
            )
        ]
        fake_git.patch_ids[commit_sha] = patch_id
        fake_git.receipts[build_receipt_ref(5001, head_sha)] = receipt_json
        for bad_secret in ("   ", "\t\n ", "\u00a0", "\u3000", " \u00a0\u3000 "):
            with self.subTest(secret=repr(bad_secret)):
                with (
                    mock.patch.dict("os.environ", {"FAST_TRACK_HMAC_SECRET": bad_secret}, clear=False),
                    mock.patch.object(train_exempt_gate, "SubprocessGitClient", return_value=fake_git),
                ):
                    rc = train_exempt_gate.main(
                        [
                            "--base-ref",
                            "main",
                            "--head-ref",
                            target,
                            "--target-branch",
                            target,
                            "--github-repo",
                            "oahcom/AiMemoryBrainArchitecture",
                            "--actor-id",
                            TEST_ACTOR_ID,
                            "--fail-on-strict",
                        ]
                    )
                    self.assertEqual(rc, 1)

if __name__ == "__main__":
    unittest.main()
