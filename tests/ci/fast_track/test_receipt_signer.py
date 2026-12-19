"""Unit tests for scripts.ci.fast_track.receipt_signer."""

from __future__ import annotations

from datetime import datetime, timezone
import unittest

from scripts.ci.fast_track.receipt_signer import (
    ReceiptValidationError,
    ReceiptVerificationError,
    SCHEMA_VERSION,
    sign_fast_track_receipt,
    verify_fast_track_receipt,
)


class ReceiptSignerTest(unittest.TestCase):
    SECRET = b"aimba-fast-track-secret-key-32bytes!"
    HEAD_SHA = "a" * 40
    MERGE_SHA = "b" * 40
    PATCH_ID = "c" * 40

    def _sign_valid(self, **overrides):
        kwargs = {
            "secret": self.SECRET,
            "repo": "oahcom/AiMemoryBrainArchitecture",
            "base_branch": "release/2026-12-10",
            "pr_number": 3858,
            "head_sha": self.HEAD_SHA,
            "merge_commit_sha": self.MERGE_SHA,
            "expected_patch_id": self.PATCH_ID,
            "worker_session_id": "worker-session-3858",
            "required_owners": ["alice", "bob"],
            "acks": [
                {
                    "owner": "@Alice",
                    "head_sha": self.HEAD_SHA,
                    "approved": True,
                    "owner_session_id": "11111111-1111-4111-8111-111111111111",
                },
                {
                    "owner": "bob",
                    "head_sha": self.HEAD_SHA,
                    "approved": True,
                    "owner_session_id": "22222222-2222-4222-8222-222222222222",
                },
            ],
            "automerge_actor_id": "github-actions[bot]",
            "issued_at": "2026-12-10T10:00:00Z",
            "expires_at": "2026-12-11T10:00:00Z",
        }
        kwargs.update(overrides)
        return sign_fast_track_receipt(**kwargs)

    def test_sign_and_verify_success(self) -> None:
        receipt = self._sign_valid()
        self.assertEqual(receipt.schema_version, SCHEMA_VERSION)
        self.assertEqual(len(receipt.payload_sha256), 64)
        self.assertEqual(len(receipt.hmac_sha256), 64)

        verified = verify_fast_track_receipt(
            receipt.to_json(),
            secret=self.SECRET,
            now=datetime(2026, 12, 10, 12, 0, 0, tzinfo=timezone.utc),
            expected_repo="oahcom/AiMemoryBrainArchitecture",
            expected_base_branch="release/2026-12-10",
            expected_pr_number=3858,
            expected_head_sha=self.HEAD_SHA,
        )
        self.assertEqual(verified.payload_sha256, receipt.payload_sha256)
        self.assertEqual(verified.hmac_sha256, receipt.hmac_sha256)

    def test_rejects_short_hmac_secret(self) -> None:
        with self.assertRaises(ReceiptValidationError) as ctx:
            self._sign_valid(secret=b"too-short-secret")
        self.assertEqual(ctx.exception.code, "WEAK_HMAC_SECRET")

    def test_tampered_payload_rejected(self) -> None:
        receipt = self._sign_valid()
        tampered = receipt.to_dict()
        tampered["pr_number"] = 9999

        with self.assertRaises(ReceiptVerificationError) as ctx:
            verify_fast_track_receipt(
                tampered,
                secret=self.SECRET,
                now="2026-12-10T12:00:00Z",
            )
        self.assertEqual(ctx.exception.code, "PAYLOAD_HASH_MISMATCH")

    def test_tampered_hmac_rejected(self) -> None:
        receipt = self._sign_valid()
        tampered = receipt.to_dict()
        flipped = ("0" if tampered["hmac_sha256"][0] != "0" else "1") + tampered["hmac_sha256"][1:]
        tampered["hmac_sha256"] = flipped

        with self.assertRaises(ReceiptVerificationError) as ctx:
            verify_fast_track_receipt(
                tampered,
                secret=self.SECRET,
                now="2026-12-10T12:00:00Z",
            )
        self.assertEqual(ctx.exception.code, "INVALID_HMAC_SIGNATURE")

    def test_incomplete_owner_coverage_rejected(self) -> None:
        with self.assertRaises(ReceiptValidationError) as ctx:
            self._sign_valid(
                required_owners=["alice", "bob", "carol"],
                acks=[
                    {
                        "owner": "alice",
                        "head_sha": self.HEAD_SHA,
                        "approved": True,
                        "owner_session_id": "11111111-1111-4111-8111-111111111111",
                    },
                    {
                        "owner": "bob",
                        "head_sha": self.HEAD_SHA,
                        "approved": True,
                        "owner_session_id": "22222222-2222-4222-8222-222222222222",
                    },
                ],
            )
        self.assertEqual(ctx.exception.code, "OWNER_COVERAGE_INCOMPLETE")

    def test_owner_prefix_required_owner_matches_bare_ack_owner(self) -> None:
        receipt = self._sign_valid(
            required_owners=["owner:I"],
            acks=[
                {
                    "owner": "I",
                    "head_sha": self.HEAD_SHA,
                    "approved": True,
                    "owner_session_id": "11111111-1111-4111-8111-111111111111",
                }
            ],
        )
        verified = verify_fast_track_receipt(
            receipt.to_json(),
            secret=self.SECRET,
            now=datetime(2026, 12, 10, 12, 0, 0, tzinfo=timezone.utc),
        )
        self.assertEqual(verified.pr_number, 3858)

    def test_owner_prefix_normalization_is_case_and_at_sign_insensitive(self) -> None:
        receipt = self._sign_valid(
            required_owners=["@Owner:I"],
            acks=[
                {
                    "login": "i",
                    "head_sha": self.HEAD_SHA,
                    "approved": True,
                    "owner_session_id": "11111111-1111-4111-8111-111111111111",
                }
            ],
        )
        verified = verify_fast_track_receipt(
            receipt.to_json(),
            secret=self.SECRET,
            now=datetime(2026, 12, 10, 12, 0, 0, tzinfo=timezone.utc),
        )
        self.assertEqual(verified.pr_number, 3858)

    def test_p1_6_bare_string_ack_rejected(self) -> None:
        with self.assertRaises(ReceiptValidationError) as ctx:
            self._sign_valid(acks=["alice", "bob"])
        self.assertEqual(ctx.exception.code, "INVALID_ACK_ENTRY")

    def test_p1_6_ack_requires_head_sha(self) -> None:
        with self.assertRaises(ReceiptValidationError) as ctx:
            self._sign_valid(
                acks=[
                    {"owner": "alice", "approved": True, "owner_session_id": "11111111-1111-4111-8111-111111111111"},
                    {"owner": "bob", "approved": True, "owner_session_id": "22222222-2222-4222-8222-222222222222"},
                ]
            )
        self.assertEqual(ctx.exception.code, "INVALID_ACK_SHA")

    def test_p1_6_ack_head_sha_mismatch_rejected(self) -> None:
        with self.assertRaises(ReceiptValidationError) as ctx:
            self._sign_valid(
                acks=[
                    {
                        "owner": "alice",
                        "head_sha": "9" * 40,
                        "approved": True,
                        "owner_session_id": "11111111-1111-4111-8111-111111111111",
                    },
                    {
                        "owner": "bob",
                        "head_sha": self.HEAD_SHA,
                        "approved": True,
                        "owner_session_id": "22222222-2222-4222-8222-222222222222",
                    },
                ]
            )
        self.assertEqual(ctx.exception.code, "ACK_SHA_MISMATCH")

    def test_p1_6_ack_requires_owner_session_id(self) -> None:
        with self.assertRaises(ReceiptValidationError) as ctx:
            self._sign_valid(
                acks=[
                    {"owner": "alice", "head_sha": self.HEAD_SHA, "approved": True},
                    {"owner": "bob", "head_sha": self.HEAD_SHA, "approved": True},
                ]
            )
        self.assertEqual(ctx.exception.code, "MISSING_OWNER_SESSION_ID")

    def test_p1_6_ack_requires_approved_true(self) -> None:
        with self.assertRaises(ReceiptValidationError) as ctx:
            self._sign_valid(
                acks=[
                    {
                        "owner": "alice",
                        "head_sha": self.HEAD_SHA,
                        "approved": False,
                        "owner_session_id": "11111111-1111-4111-8111-111111111111",
                    },
                    {
                        "owner": "bob",
                        "head_sha": self.HEAD_SHA,
                        "approved": True,
                        "owner_session_id": "22222222-2222-4222-8222-222222222222",
                    },
                ]
            )
        self.assertEqual(ctx.exception.code, "ACK_NOT_APPROVED")

        with self.assertRaises(ReceiptValidationError) as ctx_missing:
            self._sign_valid(
                acks=[
                    {
                        "owner": "alice",
                        "head_sha": self.HEAD_SHA,
                        "owner_session_id": "11111111-1111-4111-8111-111111111111",
                    },
                    {
                        "owner": "bob",
                        "head_sha": self.HEAD_SHA,
                        "approved": True,
                        "owner_session_id": "22222222-2222-4222-8222-222222222222",
                    },
                ]
            )
        self.assertEqual(ctx_missing.exception.code, "ACK_NOT_APPROVED")

    def test_l07_expired_receipt_rejected(self) -> None:
        receipt = self._sign_valid()
        with self.assertRaises(ReceiptVerificationError) as ctx:
            verify_fast_track_receipt(
                receipt,
                secret=self.SECRET,
                now="2026-12-11T10:00:00Z",
            )
        self.assertEqual(ctx.exception.code, "L07_RECEIPT_EXPIRED")

    def test_invalid_or_mismatched_base_branch_rejected(self) -> None:
        with self.assertRaises(ReceiptValidationError) as ctx:
            self._sign_valid(base_branch="main")
        self.assertEqual(ctx.exception.code, "INVALID_BASE_BRANCH")

        receipt = self._sign_valid(base_branch="release/2026-12-10")
        with self.assertRaises(ReceiptVerificationError) as ctx_mismatch:
            verify_fast_track_receipt(
                receipt,
                secret=self.SECRET,
                now="2026-12-10T12:00:00Z",
                expected_base_branch="release/2026-12-11",
            )
        self.assertEqual(ctx_mismatch.exception.code, "BASE_BRANCH_MISMATCH")


if __name__ == "__main__":
    unittest.main()
