"""Unit tests for scripts.ci.fast_track.serial_automerge_engine."""

from __future__ import annotations

from datetime import datetime, timezone
import unittest

from scripts.ci.fast_track.receipt_signer import verify_fast_track_receipt
from scripts.ci.fast_track.serial_automerge_engine import (
    ACK_VERDICT_SCHEMA_VERSION,
    AutomergeError,
    CasShaMismatchError,
    REQUIRED_CI_CHECKS,
    execute_serial_automerge,
)


class MockFastTrackTransport:
    def __init__(
        self,
        *,
        pr: dict,
        check_runs: list[dict],
        merge_response: dict | None = None,
        merge_error: Exception | None = None,
        patch_id: str = "d" * 40,
        receipt_commit_sha: str = "e" * 40,
    ) -> None:
        self.pr = pr
        self.check_runs = check_runs
        self.merge_response = merge_response or {"merged": True, "sha": "f" * 40}
        self.merge_error = merge_error
        self.patch_id = patch_id
        self.receipt_commit_sha = receipt_commit_sha
        self.merge_calls: list[dict] = []
        self.persisted_refs: list[dict] = []

    def get_pull_request(self, repo: str, pr_number: int) -> dict:
        return dict(self.pr)

    def list_check_runs(self, repo: str, head_sha: str) -> list[dict]:
        return list(self.check_runs)

    def merge_pull_request(
        self,
        repo: str,
        pr_number: int,
        *,
        expected_head_sha: str,
        merge_method: str = "squash",
        commit_title: str | None = None,
        commit_message: str | None = None,
    ) -> dict:
        self.merge_calls.append(
            {
                "repo": repo,
                "pr_number": pr_number,
                "expected_head_sha": expected_head_sha,
                "merge_method": merge_method,
            }
        )
        if self.merge_error is not None:
            raise self.merge_error
        return dict(self.merge_response)

    def compute_expected_patch_id(
        self,
        repo: str,
        pr_number: int,
        *,
        base_sha: str,
        head_sha: str,
    ) -> str:
        return self.patch_id

    def persist_receipt_ref(
        self,
        repo: str,
        *,
        ref_name: str,
        receipt_json: str,
        commit_message: str,
    ) -> str:
        self.persisted_refs.append(
            {
                "repo": repo,
                "ref_name": ref_name,
                "receipt_json": receipt_json,
                "commit_message": commit_message,
            }
        )
        return self.receipt_commit_sha


def _all_green_checks() -> list[dict]:
    return [
        {
            "id": idx + 1,
            "name": name,
            "status": "COMPLETED",
            "conclusion": "SUCCESS",
        }
        for idx, name in enumerate(REQUIRED_CI_CHECKS)
    ]


class SerialAutomergeEngineTest(unittest.TestCase):
    REPO = "oahcom/AiMemoryBrainArchitecture"
    PR_NUMBER = 3858
    BASE_SHA = "1" * 40
    HEAD_SHA = "2" * 40
    MERGE_SHA = "3" * 40
    SECRET = b"aimba-fast-track-engine-secret-32b!"

    def _base_verdict(self, **overrides) -> dict:
        data = {
            "schema_version": ACK_VERDICT_SCHEMA_VERSION,
            "fast_track_eligible": True,
            "base_branch": "release/2026-12-10",
            "head_sha": self.HEAD_SHA,
            "required_owners": ["alice", "bob"],
            "acks": [
                {"owner": "alice", "head_sha": self.HEAD_SHA, "approved": True},
                {"owner": "bob", "head_sha": self.HEAD_SHA, "approved": True},
            ],
        }
        data.update(overrides)
        return data

    def _base_pr(self, **overrides) -> dict:
        data = {
            "number": self.PR_NUMBER,
            "base_branch": "release/2026-12-10",
            "base_sha": self.BASE_SHA,
            "head_sha": self.HEAD_SHA,
            "draft": False,
            "mergeable": "MERGEABLE",
            "labels": ["fast-track"],
        }
        data.update(overrides)
        return data

    def test_all_green_cas_merge_and_receipt_persisted(self) -> None:
        transport = MockFastTrackTransport(
            pr=self._base_pr(),
            check_runs=_all_green_checks(),
            merge_response={"merged": True, "sha": self.MERGE_SHA},
        )
        now = datetime(2026, 12, 10, 15, 0, 0, tzinfo=timezone.utc)

        result = execute_serial_automerge(
            transport=transport,
            repo=self.REPO,
            pr_number=self.PR_NUMBER,
            verdict=self._base_verdict(),
            hmac_secret=self.SECRET,
            worker_session_id="worker-3858",
            automerge_actor_id="github-actions[bot]",
            now=now,
        )

        self.assertEqual(len(transport.merge_calls), 1)
        self.assertEqual(transport.merge_calls[0]["expected_head_sha"], self.HEAD_SHA)
        self.assertEqual(transport.merge_calls[0]["merge_method"], "squash")

        expected_ref = f"refs/fast-track/receipts/{self.PR_NUMBER}-{self.HEAD_SHA}"
        self.assertEqual(result.receipt_ref, expected_ref)
        self.assertEqual(len(transport.persisted_refs), 1)
        self.assertEqual(transport.persisted_refs[0]["ref_name"], expected_ref)

        verified = verify_fast_track_receipt(
            transport.persisted_refs[0]["receipt_json"],
            secret=self.SECRET,
            now=now,
            expected_repo=self.REPO,
            expected_base_branch="release/2026-12-10",
            expected_pr_number=self.PR_NUMBER,
            expected_head_sha=self.HEAD_SHA,
        )
        self.assertEqual(verified.merge_commit_sha, self.MERGE_SHA)

    def test_l06_missing_or_skipped_required_ci_rejected(self) -> None:
        missing_checks = [c for c in _all_green_checks() if c["name"] != "rt-gates"]
        transport_missing = MockFastTrackTransport(
            pr=self._base_pr(),
            check_runs=missing_checks,
        )
        with self.assertRaises(AutomergeError) as ctx_missing:
            execute_serial_automerge(
                transport=transport_missing,
                repo=self.REPO,
                pr_number=self.PR_NUMBER,
                verdict=self._base_verdict(),
                hmac_secret=self.SECRET,
                worker_session_id="worker-3858",
                automerge_actor_id="github-actions[bot]",
            )
        self.assertEqual(ctx_missing.exception.code, "L06_REQUIRED_CI_GATE_FAILED")
        self.assertEqual(len(transport_missing.merge_calls), 0)

        skipped_checks = _all_green_checks()
        skipped_checks[0]["conclusion"] = "SKIPPED"
        transport_skipped = MockFastTrackTransport(
            pr=self._base_pr(),
            check_runs=skipped_checks,
        )
        with self.assertRaises(AutomergeError) as ctx_skipped:
            execute_serial_automerge(
                transport=transport_skipped,
                repo=self.REPO,
                pr_number=self.PR_NUMBER,
                verdict=self._base_verdict(),
                hmac_secret=self.SECRET,
                worker_session_id="worker-3858",
                automerge_actor_id="github-actions[bot]",
            )
        self.assertEqual(ctx_skipped.exception.code, "L06_REQUIRED_CI_GATE_FAILED")
        self.assertEqual(len(transport_skipped.merge_calls), 0)

    def test_l03_409_sha_conflict_aborts_without_receipt(self) -> None:
        transport = MockFastTrackTransport(
            pr=self._base_pr(),
            check_runs=_all_green_checks(),
            merge_error=CasShaMismatchError("HTTP 409 Head branch was modified"),
        )
        with self.assertRaises(CasShaMismatchError) as ctx:
            execute_serial_automerge(
                transport=transport,
                repo=self.REPO,
                pr_number=self.PR_NUMBER,
                verdict=self._base_verdict(),
                hmac_secret=self.SECRET,
                worker_session_id="worker-3858",
                automerge_actor_id="github-actions[bot]",
            )
        self.assertEqual(ctx.exception.code, "L03_CAS_SHA_MISMATCH")
        self.assertEqual(len(transport.persisted_refs), 0)

    def test_hold_label_blocks_merge(self) -> None:
        transport = MockFastTrackTransport(
            pr=self._base_pr(labels=["fast-track", "hold"]),
            check_runs=_all_green_checks(),
        )
        with self.assertRaises(AutomergeError) as ctx:
            execute_serial_automerge(
                transport=transport,
                repo=self.REPO,
                pr_number=self.PR_NUMBER,
                verdict=self._base_verdict(),
                hmac_secret=self.SECRET,
                worker_session_id="worker-3858",
                automerge_actor_id="github-actions[bot]",
            )
        self.assertEqual(ctx.exception.code, "BLOCKING_LABEL_PRESENT")
        self.assertEqual(len(transport.merge_calls), 0)
        self.assertEqual(len(transport.persisted_refs), 0)


if __name__ == "__main__":
    unittest.main()
