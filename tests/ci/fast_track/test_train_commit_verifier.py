from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
import subprocess
import tempfile
from typing import Any
import unittest
from unittest import mock

from scripts.ci.fast_track.train_commit_verifier import (
    PullRequestInfo,
    REASON_L01_OWNER_INCOMPLETE,
    REASON_L04_DIFF_TAMPERED,
    REASON_L04_DIRECT_PUSH,
    REASON_L06_HMAC_MISMATCH,
    REASON_L06_INVALID_RECEIPT,
    REASON_L06_MANUAL_MERGE,
    REASON_L06_NO_RECEIPT,
    REASON_L07_BRANCH_MISMATCH,
    REASON_L07_RECEIPT_EXPIRED,
    REASON_L07_REPO_MISMATCH,
    REASON_VERIFIED,
    SCHEMA_VERSION_V1,
    SubprocessGitClient,
    TrainCommitVerifier,
    TrainVerificationIncompleteError,
    build_receipt_ref,
    compute_payload_sha256,
    compute_receipt_hmac_from_payload_sha256,
)

TEST_SECRET = "super-secret-fast-track-hmac-key"
TEST_ACTOR_ID = "41898282"
TEST_REPO = "oahcom/AiMemoryBrainArchitecture"
FIXED_NOW = datetime(2026, 12, 11, 10, 0, 0, tzinfo=timezone.utc)


class FakeTrainGitClient:
    def __init__(self) -> None:
        self.commits: list[str] = []
        self.prs_by_commit: dict[str, list[PullRequestInfo]] = {}
        self.receipts: dict[str, str] = {}
        self.patch_ids: dict[str, str] = {}

    def list_first_parent_commits(self, base_ref: str, head_ref: str) -> list[str]:
        return list(self.commits)

    def get_associated_prs(self, commit_sha: str) -> list[PullRequestInfo]:
        return list(self.prs_by_commit.get(commit_sha, []))

    def read_receipt_ref(self, ref_name: str) -> str | None:
        return self.receipts.get(ref_name)

    def compute_patch_id(self, commit_sha: str) -> str:
        return self.patch_ids.get(commit_sha, "")


def _make_signed_receipt_json(
    *,
    pr_number: int,
    head_sha: str,
    repo: str = TEST_REPO,
    base_branch: str = "release/2026-12-11",
    merge_commit_sha: str = "",
    expected_patch_id: str = "patch-id-101",
    worker_session_id: str = "ws-3858-01",
    required_owners: list[str] | tuple[str, ...] = ("@alice", "@bob"),
    acks: list[Any] | None = None,
    automerge_actor_id: str = TEST_ACTOR_ID,
    expires_at: str | None = None,
    schema_version: str = SCHEMA_VERSION_V1,
    secret: str = TEST_SECRET,
    override_payload_sha256: str | None = None,
    override_hmac_sha256: str | None = None,
) -> str:
    exp = expires_at or (FIXED_NOW + timedelta(hours=4)).isoformat()
    ack_list = (
        acks
        if acks is not None
        else [
            {
                "owner": "@alice",
                "head_sha": head_sha,
                "approved": True,
                "owner_session_id": "11111111-1111-4111-8111-111111111111",
            },
            {
                "login": "@bob",
                "head_sha": head_sha,
                "approved": True,
                "owner_session_id": "22222222-2222-4222-8222-222222222222",
            },
        ]
    )
    payload_dict: dict[str, Any] = {
        "schema_version": schema_version,
        "repo": repo,
        "base_branch": base_branch,
        "pr_number": pr_number,
        "head_sha": head_sha,
        "merge_commit_sha": merge_commit_sha,
        "expected_patch_id": expected_patch_id,
        "worker_session_id": worker_session_id,
        "required_owners": list(required_owners),
        "acks": ack_list,
        "automerge_actor_id": automerge_actor_id,
        "issued_at": (FIXED_NOW - timedelta(minutes=15)).isoformat(),
        "expires_at": exp,
    }
    payload_sha256 = (
        override_payload_sha256
        if override_payload_sha256 is not None
        else compute_payload_sha256(payload_dict)
    )
    hmac_sha256 = (
        override_hmac_sha256
        if override_hmac_sha256 is not None
        else compute_receipt_hmac_from_payload_sha256(payload_sha256, secret)
    )
    full_doc = dict(payload_dict)
    full_doc["payload_sha256"] = payload_sha256
    full_doc["hmac_sha256"] = hmac_sha256
    return json.dumps(full_doc)


class TestTrainCommitVerifier(unittest.TestCase):
    def setUp(self) -> None:
        self.git = FakeTrainGitClient()
        self.verifier = TrainCommitVerifier(
            git_client=self.git,
            hmac_secret=TEST_SECRET,
            controlled_automerge_actor_id=TEST_ACTOR_ID,
            expected_repo=TEST_REPO,
            now_provider=lambda: FIXED_NOW,
        )

    def test_valid_controlled_automerge_skips_strict_review(self) -> None:
        commit = "c101"
        head = "h101"
        self.git.commits = [commit]
        self.git.prs_by_commit[commit] = [
            PullRequestInfo(pr_number=101, head_sha=head, merged_by_id=TEST_ACTOR_ID)
        ]
        self.git.patch_ids[commit] = "patch-id-101"
        self.git.receipts[build_receipt_ref(101, head)] = _make_signed_receipt_json(
            pr_number=101,
            head_sha=head,
            merge_commit_sha=commit,
            acks=[
                {
                    "actor": "@alice",
                    "head_sha": head,
                    "approved": True,
                    "owner_session_id": "11111111-1111-4111-8111-111111111111",
                },
                {
                    "owner": "@bob",
                    "head_sha": head,
                    "approved": True,
                    "owner_session_id": "22222222-2222-4222-8222-222222222222",
                },
            ],
        )

        results = self.verifier.verify_train("main", "release/2026-12-11", "release/2026-12-11")
        self.assertEqual(len(results), 1)
        self.assertTrue(results[0].verified)
        self.assertEqual(results[0].reason_code, REASON_VERIFIED)
        self.assertEqual(results[0].pr_number, 101)

    def test_l04_direct_push_without_pr_fails_closed(self) -> None:
        commit = "c_direct"
        self.git.commits = [commit]
        self.git.prs_by_commit[commit] = []

        result = self.verifier.verify_commit(commit, "release/2026-12-11")
        self.assertFalse(result.verified)
        self.assertIsNone(result.pr_number)
        self.assertEqual(result.reason_code, REASON_L04_DIRECT_PUSH)

    def test_l04_multiple_associated_prs_fails_closed(self) -> None:
        commit = "c_multi"
        self.git.commits = [commit]
        self.git.prs_by_commit[commit] = [
            PullRequestInfo(pr_number=201, head_sha="h201", merged_by_id=TEST_ACTOR_ID),
            PullRequestInfo(pr_number=202, head_sha="h202", merged_by_id=TEST_ACTOR_ID),
        ]

        result = self.verifier.verify_commit(commit, "release/2026-12-11")
        self.assertFalse(result.verified)
        self.assertEqual(result.reason_code, REASON_L04_DIRECT_PUSH)

    def test_l04_commit_diff_tampered_rejected(self) -> None:
        commit = "c_tampered"
        head = "h301"
        self.git.commits = [commit]
        self.git.prs_by_commit[commit] = [
            PullRequestInfo(pr_number=301, head_sha=head, merged_by_id=TEST_ACTOR_ID)
        ]
        self.git.patch_ids[commit] = "actual-rebased-patch-id"
        self.git.receipts[build_receipt_ref(301, head)] = _make_signed_receipt_json(
            pr_number=301,
            head_sha=head,
            merge_commit_sha=commit,
            expected_patch_id="original-patch-id",
        )

        result = self.verifier.verify_commit(commit, "release/2026-12-11")
        self.assertFalse(result.verified)
        self.assertEqual(result.reason_code, REASON_L04_DIFF_TAMPERED)

    def test_l06_manual_merge_forbidden_strips_exemption(self) -> None:
        commit = "c_manual"
        head = "h401"
        self.git.commits = [commit]
        self.git.prs_by_commit[commit] = [
            PullRequestInfo(pr_number=401, head_sha=head, merged_by_id="9999999")
        ]
        self.git.patch_ids[commit] = "patch-id-401"
        self.git.receipts[build_receipt_ref(401, head)] = _make_signed_receipt_json(
            pr_number=401, head_sha=head, expected_patch_id="patch-id-401"
        )

        result = self.verifier.verify_commit(commit, "release/2026-12-11")
        self.assertFalse(result.verified)
        self.assertEqual(result.reason_code, REASON_L06_MANUAL_MERGE)

    def test_l06_forged_hmac_signature_rejected(self) -> None:
        commit = "c_forged"
        head = "h501"
        self.git.commits = [commit]
        self.git.prs_by_commit[commit] = [
            PullRequestInfo(pr_number=501, head_sha=head, merged_by_id=TEST_ACTOR_ID)
        ]
        self.git.patch_ids[commit] = "patch-id-501"
        self.git.receipts[build_receipt_ref(501, head)] = _make_signed_receipt_json(
            pr_number=501,
            head_sha=head,
            expected_patch_id="patch-id-501",
            override_hmac_sha256="0" * 64,
        )

        result = self.verifier.verify_commit(commit, "release/2026-12-11")
        self.assertFalse(result.verified)
        self.assertEqual(result.reason_code, REASON_L06_HMAC_MISMATCH)

    def test_l06_tampered_payload_sha256_rejected(self) -> None:
        commit = "c_bad_sha"
        head = "h502"
        self.git.commits = [commit]
        self.git.prs_by_commit[commit] = [
            PullRequestInfo(pr_number=502, head_sha=head, merged_by_id=TEST_ACTOR_ID)
        ]
        self.git.patch_ids[commit] = "patch-id-502"
        self.git.receipts[build_receipt_ref(502, head)] = _make_signed_receipt_json(
            pr_number=502,
            head_sha=head,
            expected_patch_id="patch-id-502",
            override_payload_sha256="f" * 64,
        )

        result = self.verifier.verify_commit(commit, "release/2026-12-11")
        self.assertFalse(result.verified)
        self.assertEqual(result.reason_code, REASON_L06_HMAC_MISMATCH)

    def test_l06_unsupported_schema_version_rejected(self) -> None:
        commit = "c_bad_schema"
        head = "h503"
        self.git.commits = [commit]
        self.git.prs_by_commit[commit] = [
            PullRequestInfo(pr_number=503, head_sha=head, merged_by_id=TEST_ACTOR_ID)
        ]
        self.git.receipts[build_receipt_ref(503, head)] = _make_signed_receipt_json(
            pr_number=503,
            head_sha=head,
            schema_version="aimba.fast_track.receipt.v0",
        )

        result = self.verifier.verify_commit(commit, "release/2026-12-11")
        self.assertFalse(result.verified)
        self.assertEqual(result.reason_code, REASON_L06_INVALID_RECEIPT)

    def test_l06_missing_receipt_returns_no_receipt(self) -> None:
        commit = "c_legacy"
        self.git.commits = [commit]
        self.git.prs_by_commit[commit] = [
            PullRequestInfo(pr_number=550, head_sha="h550", merged_by_id=TEST_ACTOR_ID)
        ]

        result = self.verifier.verify_commit(commit, "release/2026-12-11")
        self.assertFalse(result.verified)
        self.assertEqual(result.reason_code, REASON_L06_NO_RECEIPT)

    def test_l01_incomplete_required_owners_or_unapproved_ack_rejected(self) -> None:
        commit = "c_owners"
        head = "h601"
        self.git.commits = [commit]
        self.git.prs_by_commit[commit] = [
            PullRequestInfo(pr_number=601, head_sha=head, merged_by_id=TEST_ACTOR_ID)
        ]
        self.git.patch_ids[commit] = "patch-id-601"
        self.git.receipts[build_receipt_ref(601, head)] = _make_signed_receipt_json(
            pr_number=601,
            head_sha=head,
            expected_patch_id="patch-id-601",
            merge_commit_sha=commit,
            required_owners=("@alice", "@bob"),
            acks=[
                {
                    "reviewer": "@alice",
                    "head_sha": head,
                    "approved": True,
                    "owner_session_id": "11111111-1111-4111-8111-111111111111",
                },
                {
                    "reviewer": "@bob",
                    "head_sha": head,
                    "approved": False,
                    "owner_session_id": "22222222-2222-4222-8222-222222222222",
                },
            ],
        )

        result = self.verifier.verify_commit(commit, "release/2026-12-11")
        self.assertFalse(result.verified)
        self.assertEqual(result.reason_code, REASON_L01_OWNER_INCOMPLETE)

    def test_owner_prefix_required_matches_bare_ack_owner(self) -> None:
        commit = "c_owner_prefix"
        head = "h901"
        self.git.commits = [commit]
        self.git.prs_by_commit[commit] = [
            PullRequestInfo(pr_number=901, head_sha=head, merged_by_id=TEST_ACTOR_ID)
        ]
        self.git.patch_ids[commit] = "patch-id-901"
        self.git.receipts[build_receipt_ref(901, head)] = _make_signed_receipt_json(
            pr_number=901,
            head_sha=head,
            expected_patch_id="patch-id-901",
            merge_commit_sha=commit,
            required_owners=("owner:I",),
            acks=[
                {
                    "owner": "I",
                    "head_sha": head,
                    "approved": True,
                    "owner_session_id": "11111111-1111-4111-8111-111111111111",
                }
            ],
        )

        result = self.verifier.verify_commit(commit, "release/2026-12-11")
        self.assertTrue(result.verified)
        self.assertEqual(result.reason_code, REASON_VERIFIED)

    def test_owner_prefix_normalization_is_case_and_at_sign_insensitive(self) -> None:
        commit = "c_owner_case"
        head = "h902"
        self.git.commits = [commit]
        self.git.prs_by_commit[commit] = [
            PullRequestInfo(pr_number=902, head_sha=head, merged_by_id=TEST_ACTOR_ID)
        ]
        self.git.patch_ids[commit] = "patch-id-902"
        self.git.receipts[build_receipt_ref(902, head)] = _make_signed_receipt_json(
            pr_number=902,
            head_sha=head,
            expected_patch_id="patch-id-902",
            merge_commit_sha=commit,
            required_owners=("@Owner:I",),
            acks=[
                {
                    "reviewer": "i",
                    "head_sha": head,
                    "approved": True,
                    "owner_session_id": "11111111-1111-4111-8111-111111111111",
                }
            ],
        )

        result = self.verifier.verify_commit(commit, "release/2026-12-11")
        self.assertTrue(result.verified)
        self.assertEqual(result.reason_code, REASON_VERIFIED)

    def test_p1_1_receipt_bound_to_other_merge_commit_rejected(self) -> None:
        commit = "c_merge_mismatch"
        head = "h903"
        self.git.commits = [commit]
        self.git.prs_by_commit[commit] = [
            PullRequestInfo(pr_number=903, head_sha=head, merged_by_id=TEST_ACTOR_ID)
        ]
        self.git.patch_ids[commit] = "patch-id-903"
        self.git.receipts[build_receipt_ref(903, head)] = _make_signed_receipt_json(
            pr_number=903,
            head_sha=head,
            merge_commit_sha="9" * 40,
            expected_patch_id="patch-id-903",
        )

        result = self.verifier.verify_commit(commit, "release/2026-12-11")
        self.assertFalse(result.verified)
        self.assertEqual(result.reason_code, REASON_L04_DIRECT_PUSH)

    def test_p1_1_receipt_without_merge_commit_binding_rejected(self) -> None:
        commit = "c_merge_empty"
        head = "h904"
        self.git.commits = [commit]
        self.git.prs_by_commit[commit] = [
            PullRequestInfo(pr_number=904, head_sha=head, merged_by_id=TEST_ACTOR_ID)
        ]
        self.git.patch_ids[commit] = "patch-id-904"
        self.git.receipts[build_receipt_ref(904, head)] = _make_signed_receipt_json(
            pr_number=904,
            head_sha=head,
            merge_commit_sha="",
            expected_patch_id="patch-id-904",
        )

        result = self.verifier.verify_commit(commit, "release/2026-12-11")
        self.assertFalse(result.verified)
        self.assertEqual(result.reason_code, REASON_L04_DIRECT_PUSH)

    def test_p1_6_bare_string_ack_does_not_cover_owner(self) -> None:
        commit = "c_string_ack"
        head = "h905"
        self.git.commits = [commit]
        self.git.prs_by_commit[commit] = [
            PullRequestInfo(pr_number=905, head_sha=head, merged_by_id=TEST_ACTOR_ID)
        ]
        self.git.patch_ids[commit] = "patch-id-905"
        self.git.receipts[build_receipt_ref(905, head)] = _make_signed_receipt_json(
            pr_number=905,
            head_sha=head,
            merge_commit_sha=commit,
            expected_patch_id="patch-id-905",
            required_owners=("@alice",),
            acks=["@alice"],
        )

        result = self.verifier.verify_commit(commit, "release/2026-12-11")
        self.assertFalse(result.verified)
        self.assertEqual(result.reason_code, REASON_L01_OWNER_INCOMPLETE)

    def test_p1_6_ack_without_owner_session_id_not_approved(self) -> None:
        commit = "c_no_sid"
        head = "h906"
        self.git.commits = [commit]
        self.git.prs_by_commit[commit] = [
            PullRequestInfo(pr_number=906, head_sha=head, merged_by_id=TEST_ACTOR_ID)
        ]
        self.git.patch_ids[commit] = "patch-id-906"
        self.git.receipts[build_receipt_ref(906, head)] = _make_signed_receipt_json(
            pr_number=906,
            head_sha=head,
            merge_commit_sha=commit,
            expected_patch_id="patch-id-906",
            required_owners=("@alice",),
            acks=[{"owner": "@alice", "head_sha": head, "approved": True}],
        )

        result = self.verifier.verify_commit(commit, "release/2026-12-11")
        self.assertFalse(result.verified)
        self.assertEqual(result.reason_code, REASON_L01_OWNER_INCOMPLETE)

    def test_p1_6_ack_head_sha_mismatch_not_approved(self) -> None:
        commit = "c_ack_sha"
        head = "h907"
        self.git.commits = [commit]
        self.git.prs_by_commit[commit] = [
            PullRequestInfo(pr_number=907, head_sha=head, merged_by_id=TEST_ACTOR_ID)
        ]
        self.git.patch_ids[commit] = "patch-id-907"
        self.git.receipts[build_receipt_ref(907, head)] = _make_signed_receipt_json(
            pr_number=907,
            head_sha=head,
            merge_commit_sha=commit,
            expected_patch_id="patch-id-907",
            required_owners=("@alice",),
            acks=[
                {
                    "owner": "@alice",
                    "head_sha": "9" * 40,
                    "approved": True,
                    "owner_session_id": "11111111-1111-4111-8111-111111111111",
                }
            ],
        )

        result = self.verifier.verify_commit(commit, "release/2026-12-11")
        self.assertFalse(result.verified)
        self.assertEqual(result.reason_code, REASON_L01_OWNER_INCOMPLETE)

    def test_l07_cross_train_branch_replay_rejected(self) -> None:
        commit = "c_replay"
        head = "h701"
        self.git.commits = [commit]
        self.git.prs_by_commit[commit] = [
            PullRequestInfo(pr_number=701, head_sha=head, merged_by_id=TEST_ACTOR_ID)
        ]
        self.git.patch_ids[commit] = "patch-id-701"
        self.git.receipts[build_receipt_ref(701, head)] = _make_signed_receipt_json(
            pr_number=701,
            head_sha=head,
            base_branch="release/2026-12-10",
            merge_commit_sha=commit,
            expected_patch_id="patch-id-701",
        )

        result = self.verifier.verify_commit(commit, "release/2026-12-11")
        self.assertFalse(result.verified)
        self.assertEqual(result.reason_code, REASON_L07_BRANCH_MISMATCH)

    def test_l07_cross_repo_replay_rejected(self) -> None:
        commit = "c_repo_replay"
        head = "h702"
        self.git.commits = [commit]
        self.git.prs_by_commit[commit] = [
            PullRequestInfo(pr_number=702, head_sha=head, merged_by_id=TEST_ACTOR_ID)
        ]
        self.git.patch_ids[commit] = "patch-id-702"
        self.git.receipts[build_receipt_ref(702, head)] = _make_signed_receipt_json(
            pr_number=702,
            head_sha=head,
            repo="other-org/other-repo",
            merge_commit_sha=commit,
            expected_patch_id="patch-id-702",
        )

        result = self.verifier.verify_commit(commit, "release/2026-12-11")
        self.assertFalse(result.verified)
        self.assertEqual(result.reason_code, REASON_L07_REPO_MISMATCH)

    def test_l07_expired_receipt_rejected(self) -> None:
        commit = "c_expired"
        head = "h801"
        self.git.commits = [commit]
        self.git.prs_by_commit[commit] = [
            PullRequestInfo(pr_number=801, head_sha=head, merged_by_id=TEST_ACTOR_ID)
        ]
        self.git.patch_ids[commit] = "patch-id-801"
        self.git.receipts[build_receipt_ref(801, head)] = _make_signed_receipt_json(
            pr_number=801,
            head_sha=head,
            merge_commit_sha=commit,
            expected_patch_id="patch-id-801",
            expires_at=(FIXED_NOW - timedelta(seconds=1)).isoformat(),
        )

        result = self.verifier.verify_commit(commit, "release/2026-12-11")
        self.assertFalse(result.verified)
        self.assertEqual(result.reason_code, REASON_L07_RECEIPT_EXPIRED)

    def test_p1_8_exact_expiry_boundary_and_short_secret_rejected(self) -> None:
        commit = "c_boundary"
        head = "h802"
        self.git.commits = [commit]
        self.git.prs_by_commit[commit] = [
            PullRequestInfo(pr_number=802, head_sha=head, merged_by_id=TEST_ACTOR_ID, merge_commit_sha=commit)
        ]
        self.git.patch_ids[commit] = "patch-id-802"
        self.git.receipts[build_receipt_ref(802, head)] = _make_signed_receipt_json(
            pr_number=802,
            head_sha=head,
            merge_commit_sha=commit,
            expected_patch_id="patch-id-802",
            expires_at=FIXED_NOW.isoformat(),
        )
        result = self.verifier.verify_commit(commit, "release/2026-12-11")
        self.assertFalse(result.verified)
        self.assertEqual(result.reason_code, REASON_L07_RECEIPT_EXPIRED)

        weak_verifier = TrainCommitVerifier(
            git_client=self.git,
            hmac_secret="short-secret-under-32-bytes",
            controlled_automerge_actor_id=TEST_ACTOR_ID,
            expected_repo=TEST_REPO,
            now_provider=lambda: FIXED_NOW,
        )
        weak_res = weak_verifier.verify_commit(commit, "release/2026-12-11")
        self.assertFalse(weak_res.verified)
        self.assertEqual(weak_res.reason_code, REASON_L06_HMAC_MISMATCH)

    def test_p1_8_subprocess_client_gh_api_failure_pagination_and_merge_commit_filter(self) -> None:
        client = SubprocessGitClient(repo_dir=".", github_repo=TEST_REPO)
        target_commit = "a" * 40
        other_commit = "b" * 40

        # Non-zero gh api exit raises TrainVerificationIncompleteError (INCOMPLETE).
        failed = subprocess.CompletedProcess(args=[], returncode=1, stdout="", stderr="HTTP 503")
        with mock.patch.object(client, "_run", return_value=failed):
            with self.assertRaises(TrainVerificationIncompleteError):
                client.get_associated_prs(target_commit)

        # Paginated --slurp response filters strictly by merge_commit_sha == commit_sha.
        pages_json = json.dumps(
            [
                [
                    {
                        "number": 10,
                        "merged_at": "2026-12-11T08:00:00Z",
                        "merge_commit_sha": other_commit,
                        "merged_by": {"id": 41898282},
                        "head": {"sha": "1" * 40},
                        "base": {"ref": "release/2026-12-11"},
                    }
                ],
                [
                    {
                        "number": 11,
                        "merged_at": "2026-12-11T09:00:00Z",
                        "merge_commit_sha": target_commit,
                        "merged_by": {"id": 41898282},
                        "head": {"sha": "2" * 40},
                        "base": {"ref": "release/2026-12-11"},
                    }
                ],
            ]
        )
        ok = subprocess.CompletedProcess(args=[], returncode=0, stdout=pages_json, stderr="")
        with mock.patch.object(client, "_run", return_value=ok) as mocked_run:
            prs = client.get_associated_prs(target_commit)
        self.assertIn("--paginate", mocked_run.call_args[0][0])
        self.assertIn("--slurp", mocked_run.call_args[0][0])
        self.assertEqual(len(prs), 1)
        self.assertEqual(prs[0].pr_number, 11)
        self.assertEqual(prs[0].merge_commit_sha, target_commit)

class SubprocessGitClientReceiptRefTest(unittest.TestCase):
    """P0-1: the receipt ref stores a JSON blob at receipt.json, not a commit object."""

    HEAD_SHA = "a" * 40

    @staticmethod
    def _git(repo: str, *args: str, input_text: str | None = None) -> str:
        proc = subprocess.run(
            ["git", "-C", repo, *args],
            input=input_text,
            check=True,
            text=True,
            capture_output=True,
        )
        return proc.stdout

    def _init_repo(self, repo: str) -> None:
        self._git(repo, "init", "-q")
        self._git(repo, "config", "user.email", "t@example.com")
        self._git(repo, "config", "user.name", "T")

    def test_read_receipt_ref_returns_blob_json(self) -> None:
        with tempfile.TemporaryDirectory() as repo:
            self._init_repo(repo)
            receipt_json = _make_signed_receipt_json(
                pr_number=900,
                head_sha=self.HEAD_SHA,
                merge_commit_sha="b" * 40,
                expected_patch_id="patch-id-900",
            )
            blob = self._git(repo, "hash-object", "-w", "--stdin", input_text=receipt_json).strip()
            tree = self._git(
                repo, "mktree", input_text="100644 blob %s\treceipt.json\n" % blob
            ).strip()
            commit = self._git(repo, "commit-tree", tree, "-m", "receipt").strip()
            ref_name = build_receipt_ref(900, self.HEAD_SHA)
            self._git(repo, "update-ref", ref_name, commit)

            client = SubprocessGitClient(repo_dir=repo)
            raw = client.read_receipt_ref(ref_name)
            self.assertIsNotNone(raw)
            self.assertEqual(json.loads(raw), json.loads(receipt_json))

    def test_read_receipt_ref_missing_or_non_blob_returns_none(self) -> None:
        with tempfile.TemporaryDirectory() as repo:
            self._init_repo(repo)
            self._git(repo, "commit", "--allow-empty", "-q", "-m", "c")
            commit = self._git(repo, "rev-parse", "HEAD").strip()
            ref_name = build_receipt_ref(901, self.HEAD_SHA)
            self._git(repo, "update-ref", ref_name, commit)

            client = SubprocessGitClient(repo_dir=repo)
            self.assertIsNone(client.read_receipt_ref(ref_name))
            self.assertIsNone(client.read_receipt_ref(build_receipt_ref(902, self.HEAD_SHA)))

    def test_r2_p1_4_compute_patch_id_value_error_raises_incomplete(self) -> None:
        with tempfile.TemporaryDirectory() as repo:
            self._init_repo(repo)
            with open(f"{repo}/a.txt", "w", encoding="utf-8") as fh:
                fh.write("one\n")
            self._git(repo, "add", "-A")
            self._git(repo, "commit", "-q", "-m", "c1")
            commit = self._git(repo, "rev-parse", "HEAD").strip()
            client = SubprocessGitClient(repo_dir=repo)
            with mock.patch(
                "scripts.ci.fast_track.train_commit_verifier.compute_commit_patch_id",
                side_effect=ValueError("malformed patch-id output"),
            ):
                with self.assertRaises(TrainVerificationIncompleteError):
                    client.compute_patch_id(commit)

    def test_r3_p2_2_naive_expires_at_timestamp_rejected(self) -> None:
        # parse_iso_utc(..., require_tz=True) must reject timezone-naive timestamps.
        from scripts.ci.fast_track.receipt_signer import parse_iso_utc

        with self.assertRaises(ValueError):
            parse_iso_utc("2026-12-11T12:00:00", require_tz=True)

    def test_r4_p2_2_verify_commit_rejects_naive_expires_at_end_to_end(self) -> None:
        commit_sha = "c" * 40
        head_sha = "d" * 40
        pr_number = 905
        target_branch = "release/2026-12-11"
        receipt_json = _make_signed_receipt_json(
            pr_number=pr_number,
            head_sha=head_sha,
            base_branch=target_branch,
            merge_commit_sha=commit_sha,
            expected_patch_id="patch-id-905",
            expires_at="2026-12-11T12:00:00",
        )
        client = FakeTrainGitClient()
        client.prs_by_commit[commit_sha] = [
            PullRequestInfo(
                pr_number=pr_number,
                head_sha=head_sha,
                base_branch=target_branch,
                merge_commit_sha=commit_sha,
                merged_by_id=TEST_ACTOR_ID,
            )
        ]
        client.receipts[build_receipt_ref(pr_number, head_sha)] = receipt_json
        client.patch_ids[commit_sha] = "patch-id-905"

        verifier = TrainCommitVerifier(
            git_client=client,
            hmac_secret=TEST_SECRET,
            controlled_automerge_actor_id=TEST_ACTOR_ID,
            expected_repo=TEST_REPO,
            now_provider=lambda: FIXED_NOW,
        )
        res = verifier.verify_commit(commit_sha, target_branch=target_branch)
        self.assertFalse(res.verified)
        self.assertEqual(res.reason_code, REASON_L06_INVALID_RECEIPT)


    def test_pr4022_verify_commit_enforces_active_cst_release_branch_window(self) -> None:
        """P1-01 regression: reject stale release branches outside active CST rollover window."""
        eval_now = datetime(2026, 12, 13, 5, 11, 0, tzinfo=timezone.utc)
        expires_at = "2026-12-13T05:12:00Z"

        cases = [
            ("release/2026-12-11", False, REASON_L07_BRANCH_MISMATCH),
            ("release/2026-12-12", True, REASON_VERIFIED),
            ("release/2026-12-13", True, REASON_VERIFIED),
        ]
        for idx, (branch, expected_verified, expected_reason) in enumerate(cases, start=1):
            commit_sha = f"{idx:040x}"
            head_sha = f"{(idx + 100):040x}"
            pr_number = 910 + idx
            receipt_json = _make_signed_receipt_json(
                pr_number=pr_number,
                head_sha=head_sha,
                base_branch=branch,
                merge_commit_sha=commit_sha,
                expected_patch_id=f"patch-id-{pr_number}",
                expires_at=expires_at,
            )
            client = FakeTrainGitClient()
            client.prs_by_commit[commit_sha] = [
                PullRequestInfo(
                    pr_number=pr_number,
                    head_sha=head_sha,
                    base_branch=branch,
                    merge_commit_sha=commit_sha,
                    merged_by_id=TEST_ACTOR_ID,
                )
            ]
            client.receipts[build_receipt_ref(pr_number, head_sha)] = receipt_json
            client.patch_ids[commit_sha] = f"patch-id-{pr_number}"

            verifier = TrainCommitVerifier(
                git_client=client,
                hmac_secret=TEST_SECRET,
                controlled_automerge_actor_id=TEST_ACTOR_ID,
                expected_repo=TEST_REPO,
                now_provider=lambda: eval_now,
            )
            res = verifier.verify_commit(commit_sha, target_branch=branch)
            self.assertEqual(res.verified, expected_verified, f"branch={branch} detail={res.detail}")
            self.assertEqual(res.reason_code, expected_reason, f"branch={branch} detail={res.detail}")

if __name__ == "__main__":
    unittest.main()
