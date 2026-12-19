"""Regression tests for PR #4022 P0/P1 hardening fixes."""

from __future__ import annotations

import base64
from datetime import datetime, timezone
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from typing import Any
import unittest
from unittest import mock

from scripts.ci.fast_track import owner_ack_validator
from scripts.ci.fast_track import path_owner_resolver
from scripts.ci.fast_track import receipt_signer
from scripts.ci.fast_track import serial_automerge_engine


REPO_ROOT = Path(__file__).resolve().parents[3]


FIXED_NOW = datetime(2026, 12, 12, 9, 0, 0, tzinfo=timezone.utc)


class TestPR4022IdentityAndReleaseBranchRegressions(unittest.TestCase):
    def test_r2_p1_cross_account_non_owner_impersonation_rejected(self) -> None:
        head_sha = "a" * 40
        sid = "44444444-4444-4444-8444-444444444444"
        payload = {
            "owner": "I",
            "repo": "oahcom/AiMemoryBrainArchitecture",
            "pr_number": 4022,
            "head_sha": head_sha,
            "owner_login": "random-collaborator",
            "owner_session_id": sid,
            "owner_role": "owner:I",
            "ack_timestamp": "2026-12-12T08:00:00Z",
        }
        reviews = [
            {
                "id": 201,
                "user": {"login": "random-collaborator"},
                "state": "APPROVED",
                "commit_id": head_sha,
                "submitted_at": "2026-12-12T08:00:00Z",
                "body": f"<!-- AIMBA_OWNER_ACK {json.dumps(payload)} -->",
            }
        ]
        # Case 1: configured trusted_logins_by_owner excludes collaborator
        v_untrusted = owner_ack_validator.validate_owner_acks(
            repo="oahcom/AiMemoryBrainArchitecture",
            pr_number=4022,
            base_branch="release/2026-12-12",
            base_sha="b" * 40,
            head_sha=head_sha,
            head_commit_timestamp="2026-12-12T07:00:00Z",
            pr_author="alice",
            required_owners=["I"],
            reviews=reviews,
            comments=[],
            ratchet_context=owner_ack_validator.SessionIdentityRatchetContext(
                trusted_logins_by_owner={"I": frozenset({"oahcom"})},
                allowed_roles_by_owner={"I": frozenset({"owner:i"})},
            ),
            now=FIXED_NOW,
        )
        self.assertFalse(v_untrusted["eligible"])
        self.assertEqual(v_untrusted["fast_track_status"], "FALLBACK_TO_TRAIN_STRICT_REVIEW")
        self.assertIn("owner:I:untrusted_owner_login:random-collaborator", v_untrusted["failures"])

        # Case 2: empty trusted_logins_by_owner also fails closed (no fallback)
        v_empty = owner_ack_validator.validate_owner_acks(
            repo="oahcom/AiMemoryBrainArchitecture",
            pr_number=4022,
            base_branch="release/2026-12-12",
            base_sha="b" * 40,
            head_sha=head_sha,
            head_commit_timestamp="2026-12-12T07:00:00Z",
            pr_author="alice",
            required_owners=["I"],
            reviews=reviews,
            comments=[],
            ratchet_context=owner_ack_validator.SessionIdentityRatchetContext(
                allowed_roles_by_owner={"I": frozenset({"owner:i"})},
            ),
            now=FIXED_NOW,
        )
        self.assertFalse(v_empty["eligible"])
        self.assertEqual(v_empty["fast_track_status"], "FALLBACK_TO_TRAIN_STRICT_REVIEW")
        self.assertIn("owner:I:untrusted_owner_login:random-collaborator", v_empty["failures"])

    def test_r2_p1_shared_account_unbound_owner_session_impersonation_rejected(self) -> None:
        head_sha = "a" * 40
        bound_sid = "66666666-6666-4666-8666-666666666666"
        unbound_sid = "77777777-7777-4777-8777-777777777777"
        payload = {
            "owner": "I",
            "repo": "oahcom/AiMemoryBrainArchitecture",
            "pr_number": 4022,
            "head_sha": head_sha,
            "owner_login": "oahcom",
            "owner_session_id": unbound_sid,
            "owner_role": "owner:I",
            "ack_timestamp": "2026-12-12T08:00:00Z",
        }
        comments = [
            {
                "id": 301,
                "user": {"login": "oahcom"},
                "created_at": "2026-12-12T08:00:00Z",
                "is_minimized": False,
                "body": f"<!-- AIMBA_OWNER_ACK {json.dumps(payload)} -->",
            }
        ]
        # Case 1: trusted login, but session_id is not bound to owner I
        v_unbound = owner_ack_validator.validate_owner_acks(
            repo="oahcom/AiMemoryBrainArchitecture",
            pr_number=4022,
            base_branch="release/2026-12-12",
            base_sha="b" * 40,
            head_sha=head_sha,
            head_commit_timestamp="2026-12-12T07:00:00Z",
            pr_author="oahcom",
            required_owners=["I"],
            reviews=[],
            comments=comments,
            ratchet_context=owner_ack_validator.SessionIdentityRatchetContext(
                worker_session_id="11111111-1111-4111-8111-111111111111",
                trusted_logins_by_owner={"I": frozenset({"oahcom"})},
                trusted_session_ids_by_owner={"I": frozenset({bound_sid})},
                allowed_roles_by_owner={"I": frozenset({"owner:i"})},
            ),
            now=FIXED_NOW,
        )
        self.assertFalse(v_unbound["eligible"])
        self.assertEqual(v_unbound["fast_track_status"], "FALLBACK_TO_TRAIN_STRICT_REVIEW")
        self.assertIn("owner:I:unbound_shared_owner_session_id", v_unbound["failures"])

        # Case 2: missing trusted_session_ids_by_owner fails closed
        v_missing_map = owner_ack_validator.validate_owner_acks(
            repo="oahcom/AiMemoryBrainArchitecture",
            pr_number=4022,
            base_branch="release/2026-12-12",
            base_sha="b" * 40,
            head_sha=head_sha,
            head_commit_timestamp="2026-12-12T07:00:00Z",
            pr_author="oahcom",
            required_owners=["I"],
            reviews=[],
            comments=comments,
            ratchet_context=owner_ack_validator.SessionIdentityRatchetContext(
                worker_session_id="11111111-1111-4111-8111-111111111111",
                trusted_logins_by_owner={"I": frozenset({"oahcom"})},
                allowed_roles_by_owner={"I": frozenset({"owner:i"})},
            ),
            now=FIXED_NOW,
        )
        self.assertFalse(v_missing_map["eligible"])
        self.assertEqual(v_missing_map["fast_track_status"], "FALLBACK_TO_TRAIN_STRICT_REVIEW")
        self.assertIn("owner:I:unbound_shared_owner_session_id", v_missing_map["failures"])

        # Case 3: missing allowed_roles_by_owner fails closed even with bound session
        payload_bound = {**payload, "owner_session_id": bound_sid}
        comments_bound = [{**comments[0], "body": f"<!-- AIMBA_OWNER_ACK {json.dumps(payload_bound)} -->"}]
        v_no_role = owner_ack_validator.validate_owner_acks(
            repo="oahcom/AiMemoryBrainArchitecture",
            pr_number=4022,
            base_branch="release/2026-12-12",
            base_sha="b" * 40,
            head_sha=head_sha,
            head_commit_timestamp="2026-12-12T07:00:00Z",
            pr_author="oahcom",
            required_owners=["I"],
            reviews=[],
            comments=comments_bound,
            ratchet_context=owner_ack_validator.SessionIdentityRatchetContext(
                worker_session_id="11111111-1111-4111-8111-111111111111",
                trusted_logins_by_owner={"I": frozenset({"oahcom"})},
                trusted_session_ids_by_owner={"I": frozenset({bound_sid})},
            ),
            now=FIXED_NOW,
        )
        self.assertFalse(v_no_role["eligible"])
        self.assertEqual(v_no_role["fast_track_status"], "FALLBACK_TO_TRAIN_STRICT_REVIEW")
        self.assertIn("owner:I:role_mismatch:owner:I", v_no_role["failures"])

    def test_r3_p1_1_cross_owner_reused_login_native_approved_review_cannot_bypass_binding(
        self,
    ) -> None:
        """P1-1: login trusted for 2+ owners is treated as shared and cannot bypass owner session binding via native APPROVED review."""
        head_sha = "a" * 40
        bound_sid_a = "11111111-1111-4111-8111-111111111111"
        bound_sid_i = "66666666-6666-4666-8666-666666666666"
        unbound_sid = "77777777-7777-4777-8777-777777777777"
        worker_sid = "22222222-2222-4222-8222-222222222222"

        ctx = owner_ack_validator.SessionIdentityRatchetContext(
            worker_session_id=worker_sid,
            trusted_logins_by_owner={
                "A": frozenset({"oahcom", "owner-a"}),
                "I": frozenset({"oahcom", "owner-i"}),
            },
            trusted_session_ids_by_owner={
                "A": frozenset({bound_sid_a}),
                "I": frozenset({bound_sid_i}),
            },
            allowed_roles_by_owner={
                "A": frozenset({"owner:a"}),
                "I": frozenset({"owner:i"}),
            },
        )
        shared = ctx.shared_or_producer_logins("alice")
        self.assertIn("oahcom", shared)
        self.assertIn("alice", shared)
        self.assertNotIn("owner-a", shared)
        self.assertNotIn("owner-i", shared)

        def _review_with_sid(sid: str) -> list[dict[str, Any]]:
            payload = {
                "owner": "I",
                "repo": "oahcom/AiMemoryBrainArchitecture",
                "pr_number": 4022,
                "head_sha": head_sha,
                "owner_login": "oahcom",
                "owner_session_id": sid,
                "owner_role": "owner:I",
                "ack_timestamp": "2026-12-12T08:00:00Z",
            }
            return [
                {
                    "id": 401,
                    "user": {"login": "oahcom"},
                    "state": "APPROVED",
                    "commit_id": head_sha,
                    "submitted_at": "2026-12-12T08:00:00Z",
                    "body": f"<!-- AIMBA_OWNER_ACK {json.dumps(payload)} -->",
                }
            ]

        # Case 1: unbound UUID via native APPROVED review from cross-owner login -> rejected
        v_unbound = owner_ack_validator.validate_owner_acks(
            repo="oahcom/AiMemoryBrainArchitecture",
            pr_number=4022,
            base_branch="release/2026-12-12",
            base_sha="b" * 40,
            head_sha=head_sha,
            head_commit_timestamp="2026-12-12T07:00:00Z",
            pr_author="alice",
            required_owners=["I"],
            reviews=_review_with_sid(unbound_sid),
            comments=[],
            ratchet_context=ctx,
            now=FIXED_NOW,
        )
        self.assertFalse(v_unbound["eligible"])
        self.assertIn("owner:I:unbound_shared_owner_session_id", v_unbound["failures"])

        # Case 2: Owner A's bound session ID used to impersonate Owner I -> rejected
        v_cross_owner = owner_ack_validator.validate_owner_acks(
            repo="oahcom/AiMemoryBrainArchitecture",
            pr_number=4022,
            base_branch="release/2026-12-12",
            base_sha="b" * 40,
            head_sha=head_sha,
            head_commit_timestamp="2026-12-12T07:00:00Z",
            pr_author="alice",
            required_owners=["I"],
            reviews=_review_with_sid(bound_sid_a),
            comments=[],
            ratchet_context=ctx,
            now=FIXED_NOW,
        )
        self.assertFalse(v_cross_owner["eligible"])
        self.assertIn("owner:I:unbound_shared_owner_session_id", v_cross_owner["failures"])

        # Case 3: Missing producer session IDs on cross-owner native APPROVED review -> rejected
        ctx_no_producer = owner_ack_validator.SessionIdentityRatchetContext(
            trusted_logins_by_owner={
                "A": frozenset({"oahcom"}),
                "I": frozenset({"oahcom"}),
            },
            trusted_session_ids_by_owner={"I": frozenset({bound_sid_i})},
            allowed_roles_by_owner={"I": frozenset({"owner:i"})},
        )
        v_no_producer = owner_ack_validator.validate_owner_acks(
            repo="oahcom/AiMemoryBrainArchitecture",
            pr_number=4022,
            base_branch="release/2026-12-12",
            base_sha="b" * 40,
            head_sha=head_sha,
            head_commit_timestamp="2026-12-12T07:00:00Z",
            pr_author="alice",
            required_owners=["I"],
            reviews=_review_with_sid(bound_sid_i),
            comments=[],
            ratchet_context=ctx_no_producer,
            now=FIXED_NOW,
        )
        self.assertFalse(v_no_producer["eligible"])
        self.assertIn("owner:I:missing_ratchet_producer_session_ids", v_no_producer["failures"])

        # Case 4: Valid Owner-I-bound session ID + producer session IDs -> accepted
        v_valid = owner_ack_validator.validate_owner_acks(
            repo="oahcom/AiMemoryBrainArchitecture",
            pr_number=4022,
            base_branch="release/2026-12-12",
            base_sha="b" * 40,
            head_sha=head_sha,
            head_commit_timestamp="2026-12-12T07:00:00Z",
            pr_author="alice",
            required_owners=["I"],
            reviews=_review_with_sid(bound_sid_i),
            comments=[],
            ratchet_context=ctx,
            now=FIXED_NOW,
        )
        self.assertTrue(v_valid["eligible"])
        self.assertEqual(
            v_valid["approved_records"]["I"]["ack_channel"],
            "shared_account_approved_review",
        )

    def test_r3_p1_2_release_branch_date_cst_upper_bound_and_remote_existence(
        self,
    ) -> None:
        """P1-2: reject future/invalid calendar release branches and non-existent remote release branches."""
        # 2026-12-12T16:40:00Z == 2026-12-13 00:40:00 CST (UTC+8)
        now_utc = datetime(2026, 12, 12, 16, 40, 0, tzinfo=timezone.utc)
        head_sha = "a" * 40
        base_sha = "b" * 40

        def _make_verdict(branch: str) -> dict[str, Any]:
            return {
                "schema_version": "fast_track_ack_verdict.v1",
                "fast_track_eligible": True,
                "repo": "oahcom/AiMemoryBrainArchitecture",
                "pr_number": 4022,
                "base_branch": branch,
                "base_sha": base_sha,
                "head_sha": head_sha,
                "required_owners": ["owner:I"],
                "acks": [
                    {
                        "owner": "I",
                        "repo": "oahcom/AiMemoryBrainArchitecture",
                        "pr_number": 4022,
                        "head_sha": head_sha,
                        "approved": True,
                        "owner_session_id": "66666666-6666-4666-8666-666666666666",
                    }
                ],
            }

        def _make_pr(branch: str) -> dict[str, Any]:
            return {
                "number": 4022,
                "base_branch": branch,
                "base_sha": base_sha,
                "head_sha": head_sha,
                "draft": False,
                "mergeable": "MERGEABLE",
                "labels": [],
            }

        # Valid CST today (2026-12-13) and historical (2026-12-12)
        self.assertEqual(
            serial_automerge_engine.validate_ack_verdict(
                _make_verdict("release/2026-12-13"),
                expected_repo="oahcom/AiMemoryBrainArchitecture",
                expected_pr_number=4022,
                now=now_utc,
            ),
            head_sha,
        )
        self.assertEqual(
            serial_automerge_engine.validate_pr_state(
                _make_pr("release/2026-12-12"),
                expected_head_sha=head_sha,
                expected_base_branch="release/2026-12-12",
                expected_base_sha=base_sha,
                now=now_utc,
            ),
            ("release/2026-12-12", base_sha),
        )

        # Future dates (2099-01-01 and tomorrow CST 2026-12-14) and invalid calendar dates (2026-02-30, 2026-13-01)
        for bad_branch in (
            "release/2099-01-01",
            "release/2026-12-14",
            "release/2026-12-11",
            "release/2026-12-04",
            "release/2026-02-30",
            "release/2026-13-01",
        ):
            with self.assertRaises(serial_automerge_engine.AutomergeError) as v_ctx:
                serial_automerge_engine.validate_ack_verdict(
                    _make_verdict(bad_branch),
                    expected_repo="oahcom/AiMemoryBrainArchitecture",
                    expected_pr_number=4022,
                    now=now_utc,
                )
            self.assertEqual(v_ctx.exception.code, "INVALID_BASE_BRANCH")

            with self.assertRaises(serial_automerge_engine.AutomergeError) as pr_ctx:
                serial_automerge_engine.validate_pr_state(
                    _make_pr(bad_branch),
                    expected_head_sha=head_sha,
                    expected_base_branch=bad_branch,
                    expected_base_sha=base_sha,
                    now=now_utc,
                )
            self.assertEqual(pr_ctx.exception.code, "INVALID_BASE_BRANCH")

        # Non-existent remote release branch fails closed with REMOTE_RELEASE_BRANCH_NOT_FOUND
        transport = serial_automerge_engine.GitHubRestTransport(token="ghp_test_token")
        with mock.patch.object(
            transport,
            "_request",
            side_effect=serial_automerge_engine.AutomergeError(
                "GITHUB_API_ERROR",
                "GitHub API GET /repos/oahcom/AiMemoryBrainArchitecture/git/ref/heads/release/2026-12-13 failed with HTTP 404: Not Found",
            ),
        ):
            with self.assertRaises(serial_automerge_engine.AutomergeError) as ref_ctx:
                transport.get_branch_ref_sha(
                    "oahcom/AiMemoryBrainArchitecture", "release/2026-12-13"
                )
            self.assertEqual(ref_ctx.exception.code, "REMOTE_RELEASE_BRANCH_NOT_FOUND")

        class _MissingRemoteBranchTransport:
            def get_pull_request(self, repo: str, pr_number: int) -> dict[str, Any]:
                return _make_pr("release/2026-12-13")

            def get_branch_ref_sha(self, repo: str, branch: str) -> str:
                return ""

            def list_pull_request_files(self, repo: str, pr_number: int) -> list[dict[str, Any]]:
                return [{"filename": "docs/example.md"}]

            def list_check_runs(self, repo: str, head_sha: str) -> list[dict[str, Any]]:
                return []

            def merge_pull_request(self, *args: Any, **kwargs: Any) -> dict[str, Any]:
                raise AssertionError("merge_pull_request must not be called")

            def compute_expected_patch_id(self, *args: Any, **kwargs: Any) -> str:
                raise AssertionError("compute_expected_patch_id must not be called")

            def persist_receipt_ref(self, *args: Any, **kwargs: Any) -> str:
                raise AssertionError("persist_receipt_ref must not be called")

        with self.assertRaises(serial_automerge_engine.AutomergeError) as exec_ctx:
            serial_automerge_engine.execute_serial_automerge(
                transport=_MissingRemoteBranchTransport(),
                repo="oahcom/AiMemoryBrainArchitecture",
                pr_number=4022,
                verdict=_make_verdict("release/2026-12-13"),
                hmac_secret=b"aimba-fast-track-engine-secret-32b!",
                worker_session_id="worker-4022",
                automerge_actor_id="41898282",
                now=now_utc,
            )
        self.assertEqual(exec_ctx.exception.code, "REMOTE_RELEASE_BRANCH_NOT_FOUND")


if __name__ == "__main__":
    unittest.main()
