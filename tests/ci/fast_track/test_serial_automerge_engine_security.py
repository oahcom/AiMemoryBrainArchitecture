"""Security, fail-closed, and integration tests for scripts.ci.fast_track.serial_automerge_engine."""

from __future__ import annotations

from datetime import datetime, timezone
import base64
import json
import os
from pathlib import Path
import subprocess
import tempfile
import types
import unittest
from unittest import mock

from scripts.ci.fast_track.receipt_signer import verify_fast_track_receipt
from scripts.ci.fast_track.receipt_signer import build_receipt_ref
from scripts.ci.fast_track.serial_automerge_engine import (
    ACK_VERDICT_SCHEMA_VERSION,
    AutomergeError,
    CasShaMismatchError,
    GitHubRestTransport,
    REQUIRED_CI_CHECKS,
    execute_serial_automerge,
    main,
)
from tests.ci.fast_track.test_serial_automerge_engine import (
    MockFastTrackTransport,
    _SerialAutomergeEngineTestMixin,
    _all_green_checks,
    _make_repo_diffs,
    _patch_id_of,
)


class SerialAutomergeEngineSecurityTest(_SerialAutomergeEngineTestMixin, unittest.TestCase):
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
                automerge_actor_id="41898282",
            )
        self.assertEqual(ctx.exception.code, "BLOCKING_LABEL_PRESENT")
        self.assertEqual(len(transport.merge_calls), 0)
        self.assertEqual(len(transport.persisted_refs), 0)

    def test_r1_weak_hmac_secret_rejected_before_merge(self) -> None:
        transport = MockFastTrackTransport(
            pr=self._base_pr(),
            check_runs=_all_green_checks(),
        )
        with self.assertRaises(AutomergeError) as ctx:
            execute_serial_automerge(
                transport=transport,
                repo=self.REPO,
                pr_number=self.PR_NUMBER,
                verdict=self._base_verdict(),
                hmac_secret="short-secret",
                worker_session_id="worker-3858",
                automerge_actor_id="41898282",
            )
        self.assertEqual(ctx.exception.code, "WEAK_HMAC_SECRET")
        self.assertEqual(len(transport.merge_calls), 0)

    def test_r1_verdict_repo_and_pr_mismatch_rejected_before_merge(self) -> None:
        transport = MockFastTrackTransport(
            pr=self._base_pr(),
            check_runs=_all_green_checks(),
        )
        with self.assertRaises(AutomergeError) as ctx_repo:
            execute_serial_automerge(
                transport=transport,
                repo=self.REPO,
                pr_number=self.PR_NUMBER,
                verdict=self._base_verdict(repo="other/repo"),
                hmac_secret=self.SECRET,
                worker_session_id="worker-3858",
                automerge_actor_id="41898282",
            )
        self.assertEqual(ctx_repo.exception.code, "VERDICT_REPO_MISMATCH")
        self.assertEqual(len(transport.merge_calls), 0)

        with self.assertRaises(AutomergeError) as ctx_pr:
            execute_serial_automerge(
                transport=transport,
                repo=self.REPO,
                pr_number=self.PR_NUMBER,
                verdict=self._base_verdict(pr_number=9999),
                hmac_secret=self.SECRET,
                worker_session_id="worker-3858",
                automerge_actor_id="41898282",
            )
        self.assertEqual(ctx_pr.exception.code, "VERDICT_PR_NUMBER_MISMATCH")
        self.assertEqual(len(transport.merge_calls), 0)

    def test_r1_patch_id_failure_aborts_before_merge(self) -> None:
        transport = MockFastTrackTransport(
            pr=self._base_pr(),
            check_runs=_all_green_checks(),
        )
        transport.compute_expected_patch_id = mock.Mock(  # type: ignore[method-assign]
            side_effect=AutomergeError("PATCH_ID_COMPUTE_FAILED", "diff api down")
        )
        with self.assertRaises(AutomergeError) as ctx:
            execute_serial_automerge(
                transport=transport,
                repo=self.REPO,
                pr_number=self.PR_NUMBER,
                verdict=self._base_verdict(),
                hmac_secret=self.SECRET,
                worker_session_id="worker-3858",
                automerge_actor_id="41898282",
            )
        self.assertEqual(ctx.exception.code, "PATCH_ID_COMPUTE_FAILED")
        self.assertEqual(len(transport.merge_calls), 0)

    def test_r1_persist_receipt_retries_and_reports_post_merge_failure(self) -> None:
        calls = {"n": 0}
        sleeps: list[float] = []

        class FlakyPersistTransport(MockFastTrackTransport):
            def persist_receipt_ref(self, repo, *, ref_name, receipt_json, commit_message):
                calls["n"] += 1
                if calls["n"] == 1:
                    raise AutomergeError("GITHUB_TRANSPORT_ERROR", "transient 503")
                return super().persist_receipt_ref(
                    repo,
                    ref_name=ref_name,
                    receipt_json=receipt_json,
                    commit_message=commit_message,
                )

        t1 = FlakyPersistTransport(
            pr=self._base_pr(),
            check_runs=_all_green_checks(),
            merge_response={"merged": True, "sha": self.MERGE_SHA},
        )
        res = execute_serial_automerge(
            transport=t1,
            repo=self.REPO,
            pr_number=self.PR_NUMBER,
            verdict=self._base_verdict(),
            hmac_secret=self.SECRET,
            worker_session_id="worker-3858",
            automerge_actor_id="41898282",
            sleep_fn=sleeps.append,
        )
        self.assertEqual(calls["n"], 2)
        self.assertEqual(sleeps, [0.5])
        self.assertEqual(res.merge_commit_sha, self.MERGE_SHA)

        class AlwaysFailPersistTransport(MockFastTrackTransport):
            def persist_receipt_ref(self, repo, *, ref_name, receipt_json, commit_message):
                raise AutomergeError("GITHUB_API_ERROR", "HTTP 500")

        t2 = AlwaysFailPersistTransport(
            pr=self._base_pr(),
            check_runs=_all_green_checks(),
            merge_response={"merged": True, "sha": self.MERGE_SHA},
        )
        with self.assertRaises(AutomergeError) as ctx:
            execute_serial_automerge(
                transport=t2,
                repo=self.REPO,
                pr_number=self.PR_NUMBER,
                verdict=self._base_verdict(),
                hmac_secret=self.SECRET,
                worker_session_id="worker-3858",
                automerge_actor_id="41898282",
                persist_max_attempts=2,
                sleep_fn=lambda _: None,
            )
        self.assertEqual(ctx.exception.code, "RECEIPT_PERSIST_FAILED_AFTER_MERGE")
        self.assertIn(self.MERGE_SHA, str(ctx.exception))

    def test_r1_docs_only_pr_allows_skipped_rust_test_but_rust_pr_fails_closed(self) -> None:
        skipped_rust_checks = _all_green_checks()
        for chk in skipped_rust_checks:
            if chk["name"] == "rust-workspace-test":
                chk["conclusion"] = "SKIPPED"

        docs_transport = MockFastTrackTransport(
            pr=self._base_pr(changed_files=["docs/en/00-governance/policy.md"]),
            check_runs=skipped_rust_checks,
            merge_response={"merged": True, "sha": self.MERGE_SHA},
        )
        result = execute_serial_automerge(
            transport=docs_transport,
            repo=self.REPO,
            pr_number=self.PR_NUMBER,
            verdict=self._base_verdict(),
            hmac_secret=self.SECRET,
            worker_session_id="worker-3858",
            automerge_actor_id="41898282",
        )
        self.assertEqual(result.merge_commit_sha, self.MERGE_SHA)
        self.assertEqual(len(docs_transport.merge_calls), 1)

        rust_transport = MockFastTrackTransport(
            pr=self._base_pr(changed_files=["docs/en/00-governance/policy.md", "Cargo.toml"]),
            check_runs=skipped_rust_checks,
        )
        with self.assertRaises(AutomergeError) as ctx_rust:
            execute_serial_automerge(
                transport=rust_transport,
                repo=self.REPO,
                pr_number=self.PR_NUMBER,
                verdict=self._base_verdict(),
                hmac_secret=self.SECRET,
                worker_session_id="worker-3858",
                automerge_actor_id="41898282",
            )
        self.assertEqual(ctx_rust.exception.code, "L06_REQUIRED_CI_GATE_FAILED")
        self.assertEqual(len(rust_transport.merge_calls), 0)


    def test_blank_worker_session_id_fails_closed_before_merge(self) -> None:
        for bad_session in ("", "   ", "\t\n "):
            transport = MockFastTrackTransport(
                pr=self._base_pr(),
                check_runs=_all_green_checks(),
                merge_response={"merged": True, "sha": self.MERGE_SHA},
            )
            with self.subTest(worker_session_id=bad_session):
                with self.assertRaises(AutomergeError) as ctx:
                    execute_serial_automerge(
                        transport=transport,
                        repo=self.REPO,
                        pr_number=self.PR_NUMBER,
                        verdict=self._base_verdict(),
                        hmac_secret=self.SECRET,
                        worker_session_id=bad_session,
                        automerge_actor_id="41898282",
                    )
                self.assertEqual(ctx.exception.code, "MISSING_FIELD")
                self.assertEqual(len(transport.merge_calls), 0)

    def test_invalid_receipt_ttl_fails_closed_before_merge(self) -> None:
        transport = MockFastTrackTransport(
            pr=self._base_pr(),
            check_runs=_all_green_checks(),
            merge_response={"merged": True, "sha": self.MERGE_SHA},
        )
        with self.assertRaises(AutomergeError) as ctx:
            execute_serial_automerge(
                transport=transport,
                repo=self.REPO,
                pr_number=self.PR_NUMBER,
                verdict=self._base_verdict(),
                hmac_secret=self.SECRET,
                worker_session_id="worker-3858",
                automerge_actor_id="41898282",
                ttl_seconds=0,
            )
        self.assertEqual(ctx.exception.code, "L07_INVALID_TTL")
        self.assertEqual(len(transport.merge_calls), 0)

    def test_rejects_unverified_verdict_source_when_transport_lacks_live_check(self) -> None:
        class NoLiveAckTransport:
            def get_pull_request(self, repo: str, pr_number: int) -> dict:
                return {}

            def list_check_runs(self, repo: str, head_sha: str) -> list[dict]:
                return []

            def merge_pull_request(self, *args, **kwargs) -> dict:
                raise AssertionError("must not merge without live owner-ack check")

            def compute_expected_patch_id(self, *args, **kwargs) -> str:
                return "d" * 40

            def persist_receipt_ref(self, *args, **kwargs) -> str:
                return "e" * 40

        with self.assertRaises(AutomergeError) as ctx:
            execute_serial_automerge(
                transport=NoLiveAckTransport(),
                repo=self.REPO,
                pr_number=self.PR_NUMBER,
                verdict=self._base_verdict(),
                hmac_secret=self.SECRET,
                worker_session_id="worker-3858",
                automerge_actor_id="41898282",
            )
        self.assertEqual(ctx.exception.code, "UNVERIFIED_VERDICT_SOURCE")

    def test_rejects_forged_caller_verdict_mismatching_authoritative_github_verdict(self) -> None:
        # Case 1: Authoritative GitHub API says NOT eligible while caller forges eligible=True
        ineligible_auth = self._base_verdict(fast_track_eligible=False)
        transport_ineligible = MockFastTrackTransport(
            pr=self._base_pr(),
            check_runs=_all_green_checks(),
            authoritative_verdict=ineligible_auth,
        )
        with self.assertRaises(AutomergeError) as ctx1:
            execute_serial_automerge(
                transport=transport_ineligible,
                repo=self.REPO,
                pr_number=self.PR_NUMBER,
                verdict=self._base_verdict(),
                hmac_secret=self.SECRET,
                worker_session_id="worker-3858",
                automerge_actor_id="41898282",
            )
        self.assertEqual(ctx1.exception.code, "VERDICT_NOT_ELIGIBLE")
        self.assertEqual(len(transport_ineligible.merge_calls), 0)

        # Case 2: Caller omits an owner required by authoritative GitHub API
        auth_more_owners = self._base_verdict(
            required_owners=["alice", "bob", "charlie"],
            acks=[
                *self._base_verdict()["acks"],
                {
                    "owner": "charlie",
                    "head_sha": self.HEAD_SHA,
                    "approved": True,
                    "owner_session_id": "33333333-3333-4333-8333-333333333333",
                },
            ],
        )
        transport_owners = MockFastTrackTransport(
            pr=self._base_pr(),
            check_runs=_all_green_checks(),
            authoritative_verdict=auth_more_owners,
        )
        with self.assertRaises(AutomergeError) as ctx2:
            execute_serial_automerge(
                transport=transport_owners,
                repo=self.REPO,
                pr_number=self.PR_NUMBER,
                verdict=self._base_verdict(),
                hmac_secret=self.SECRET,
                worker_session_id="worker-3858",
                automerge_actor_id="41898282",
            )
        self.assertEqual(ctx2.exception.code, "VERDICT_AUTHORITY_MISMATCH")
        self.assertEqual(len(transport_owners.merge_calls), 0)

        # Case 3: Caller forges a different owner_session_id
        forged_session = self._base_verdict(
            acks=[
                {
                    "owner": "alice",
                    "head_sha": self.HEAD_SHA,
                    "approved": True,
                    "owner_session_id": "99999999-9999-4999-8999-999999999999",
                },
                {
                    "owner": "bob",
                    "head_sha": self.HEAD_SHA,
                    "approved": True,
                    "owner_session_id": "22222222-2222-4222-8222-222222222222",
                },
            ]
        )
        transport_session = MockFastTrackTransport(
            pr=self._base_pr(),
            check_runs=_all_green_checks(),
        )
        with self.assertRaises(AutomergeError) as ctx3:
            execute_serial_automerge(
                transport=transport_session,
                repo=self.REPO,
                pr_number=self.PR_NUMBER,
                verdict=forged_session,
                hmac_secret=self.SECRET,
                worker_session_id="worker-3858",
                automerge_actor_id="41898282",
            )
        self.assertEqual(ctx3.exception.code, "VERDICT_AUTHORITY_MISMATCH")
        self.assertEqual(len(transport_session.merge_calls), 0)

    def test_main_rejects_unsafe_verdict_path_traversal(self) -> None:
        fake_transport = types.SimpleNamespace(
            verify_owner_acks=lambda repo, pr_num: self._base_verdict(repo=repo, pr_number=pr_num)
        )
        for bad_path in ("../forged.json", "/tmp/forged.json", "sub/../../forged.json"):
            with self.subTest(verdict_path=bad_path), mock.patch(
                "scripts.ci.fast_track.serial_automerge_engine.GitHubRestTransport",
                return_value=fake_transport,
            ):
                with self.assertRaises(AutomergeError) as ctx:
                    main(
                        [
                            "--repo",
                            self.REPO,
                            "--pr-number",
                            str(self.PR_NUMBER),
                            "--verdict-path",
                            bad_path,
                            "--worker-session-id",
                            "worker-3858",
                            "--automerge-actor-id",
                            "41898282",
                        ]
                    )
                self.assertEqual(ctx.exception.code, "UNSAFE_VERDICT_PATH")

    def test_github_rest_transport_verify_owner_acks_real_integration(self) -> None:
        """Verify GitHubRestTransport.verify_owner_acks against real owner_ack_validator without mocking it."""
        from scripts.ci.fast_track.owner_ack_validator import (
            compute_semantic_patch_hash,
        )

        now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        diff_text = (
            "diff --git a/00-governance/policy.md b/00-governance/policy.md\n"
            "--- a/00-governance/policy.md\n"
            "+++ b/00-governance/policy.md\n"
            "@@ -1 +1 @@\n"
            "-old\n"
            "+new\n"
        )
        patch_hash = compute_semantic_patch_hash(diff_text)
        ack_payload = {
            "owner": "I",
            "owner_login": "reviewer-i",
            "owner_session_id": "44444444-4444-4444-8444-444444444444",
            "owner_role": "owner-I",
            "head_sha": self.HEAD_SHA,
            "repo": self.REPO,
            "pr_number": self.PR_NUMBER,
            "ack_timestamp": now_iso,
            "semantic_patch_hash": patch_hash,
        }
        review_body = f"LGTM\n<!-- AIMBA_OWNER_ACK {json.dumps(ack_payload)} -->"
        ratchet_yaml = (
            "worker_session_id: 11111111-1111-4111-8111-111111111111\n"
            "allowed_roles_by_owner:\n"
            "  I:\n"
            "    - owner-I\n"
        )

        class _FakeResp:
            def __init__(self, body: str) -> None:
                self._body = body.encode("utf-8")
                self.headers = {"Link": ""}

            def read(self) -> bytes:
                return self._body

            def __enter__(self) -> "_FakeResp":
                return self

            def __exit__(self, *exc: object) -> bool:
                return False

        def _fake_urlopen(req, timeout=30):  # noqa: ANN001
            url = req.full_url
            accept = req.get_header("Accept") or ""
            if "/pulls/3858/files" in url:
                return _FakeResp(
                    json.dumps(
                        [{"filename": "00-governance/policy.md", "status": "modified"}]
                    )
                )
            if "/pulls/3858/reviews" in url:
                return _FakeResp(
                    json.dumps(
                        [
                            {
                                "state": "APPROVED",
                                "commit_id": self.HEAD_SHA,
                                "submitted_at": now_iso,
                                "user": {"login": "reviewer-i"},
                                "body": review_body,
                            }
                        ]
                    )
                )
            if "/issues/3858/comments" in url:
                return _FakeResp(json.dumps([]))
            if "/commits/" in url:
                return _FakeResp(
                    json.dumps(
                        {
                            "commit": {"committer": {"date": now_iso}},
                            "author": {"login": "worker-bot"},
                            "committer": {"login": "committer-bot"},
                        }
                    )
                )
            if "/contents/.governance/session-ratchet.yaml" in url:
                return _FakeResp(ratchet_yaml)
            if url.endswith("/pulls/3858") and "diff" in accept:
                return _FakeResp(diff_text)
            if url.endswith("/pulls/3858"):
                return _FakeResp(
                    json.dumps(
                        {
                            "number": self.PR_NUMBER,
                            "changed_files": 1,
                            "user": {"login": "oahcom"},
                            "base": {"sha": self.BASE_SHA},
                            "head": {"sha": self.HEAD_SHA},
                            "labels": [{"name": "fast-track"}],
                        }
                    )
                )
            raise AssertionError(f"unexpected URL in integration test: {url} ({accept})")

        transport = GitHubRestTransport(token="test-token")
        with mock.patch("urllib.request.urlopen", side_effect=_fake_urlopen):
            verdict = transport.verify_owner_acks(self.REPO, self.PR_NUMBER)

        self.assertEqual(verdict["schema_version"], ACK_VERDICT_SCHEMA_VERSION)
        self.assertTrue(verdict["fast_track_eligible"], verdict)
        self.assertEqual(verdict["repo"], self.REPO)
        self.assertEqual(verdict["pr_number"], self.PR_NUMBER)
        self.assertEqual(verdict["head_sha"], self.HEAD_SHA)
        self.assertEqual(verdict["required_owners"], ["owner:I"])
        self.assertEqual(len(verdict["acks"]), 1)
        self.assertEqual(verdict["acks"][0]["owner"], "I")

    def test_skipped_rust_test_ignores_caller_verdict_changed_files_and_uses_authoritative_api(
        self,
    ) -> None:
        skipped_rust_checks = _all_green_checks()
        for chk in skipped_rust_checks:
            if chk["name"] == "rust-workspace-test":
                chk["conclusion"] = "SKIPPED"

        class AuthoritativeFilesTransport(MockFastTrackTransport):
            def __init__(self, *, pr_files: list[str], **kwargs) -> None:
                super().__init__(**kwargs)
                self._pr_files = pr_files
                self.files_calls = 0

            def list_pull_request_files(self, repo: str, pr_number: int) -> list[str]:
                self.files_calls += 1
                return list(self._pr_files)

        # Case 1: Caller forges docs-only verdict["changed_files"], but authoritative API reports Cargo.toml -> MUST reject.
        forged_verdict = self._base_verdict(changed_files=["docs/en/00-governance/policy.md"])
        rust_api_transport = AuthoritativeFilesTransport(
            pr=self._base_pr(changed_files=2),
            check_runs=skipped_rust_checks,
            pr_files=["docs/en/00-governance/policy.md", "Cargo.toml"],
        )
        with self.assertRaises(AutomergeError) as ctx_forged:
            execute_serial_automerge(
                transport=rust_api_transport,
                repo=self.REPO,
                pr_number=self.PR_NUMBER,
                verdict=forged_verdict,
                hmac_secret=self.SECRET,
                worker_session_id="worker-3858",
                automerge_actor_id="41898282",
            )
        self.assertEqual(ctx_forged.exception.code, "L06_REQUIRED_CI_GATE_FAILED")
        self.assertEqual(rust_api_transport.files_calls, 1)
        self.assertEqual(len(rust_api_transport.merge_calls), 0)

        # Case 2: Transport lacks list_pull_request_files and pr has no file list, caller forges verdict["changed_files"] -> MUST reject.
        no_files_transport = MockFastTrackTransport(
            pr=self._base_pr(),
            check_runs=skipped_rust_checks,
        )
        with self.assertRaises(AutomergeError) as ctx_no_api:
            execute_serial_automerge(
                transport=no_files_transport,
                repo=self.REPO,
                pr_number=self.PR_NUMBER,
                verdict=forged_verdict,
                hmac_secret=self.SECRET,
                worker_session_id="worker-3858",
                automerge_actor_id="41898282",
            )
        self.assertEqual(ctx_no_api.exception.code, "L06_REQUIRED_CI_GATE_FAILED")
        self.assertEqual(len(no_files_transport.merge_calls), 0)

        # Case 3: Authoritative API confirms docs-only files (even when pr["changed_files"] is an int count) -> MUST allow.
        docs_api_transport = AuthoritativeFilesTransport(
            pr=self._base_pr(changed_files=1),
            check_runs=skipped_rust_checks,
            pr_files=["docs/en/00-governance/policy.md"],
            merge_response={"merged": True, "sha": self.MERGE_SHA},
        )
        res = execute_serial_automerge(
            transport=docs_api_transport,
            repo=self.REPO,
            pr_number=self.PR_NUMBER,
            verdict=self._base_verdict(),
            hmac_secret=self.SECRET,
            worker_session_id="worker-3858",
            automerge_actor_id="41898282",
        )
        self.assertEqual(docs_api_transport.files_calls, 1)
        self.assertEqual(res.merge_commit_sha, self.MERGE_SHA)

    def test_expected_base_branch_mismatch_rejected_fail_closed(self) -> None:
        transport = MockFastTrackTransport(
            pr=self._base_pr(base_branch="release/2026-12-12"),
            check_runs=_all_green_checks(),
            merge_response={"merged": True, "sha": self.MERGE_SHA},
        )
        with self.assertRaises(AutomergeError) as ctx_mismatch:
            execute_serial_automerge(
                transport=transport,
                repo=self.REPO,
                pr_number=self.PR_NUMBER,
                verdict=self._base_verdict(),
                expected_base_branch="release/2026-12-13",
                hmac_secret=self.SECRET,
                worker_session_id="worker-3974",
                automerge_actor_id="41898282",
            )
        self.assertEqual(ctx_mismatch.exception.code, "BASE_BRANCH_MISMATCH")
        self.assertEqual(len(transport.merge_calls), 0)

        with self.assertRaises(AutomergeError) as ctx_invalid:
            execute_serial_automerge(
                transport=transport,
                repo=self.REPO,
                pr_number=self.PR_NUMBER,
                verdict=self._base_verdict(),
                expected_base_branch="forged-concurrency-group",
                hmac_secret=self.SECRET,
                worker_session_id="worker-3974",
                automerge_actor_id="41898282",
            )
        self.assertEqual(ctx_invalid.exception.code, "INVALID_BASE_BRANCH")
        self.assertEqual(len(transport.merge_calls), 0)

    def test_persist_receipt_ref_idempotent_after_lost_response_and_fails_closed_on_mismatch(
        self,
    ) -> None:
        class SimulatedGitHubTransport(GitHubRestTransport):
            def __init__(self, *, outer: "SerialAutomergeSecurityTests", lost_first_ref_post: bool = False, preseed_mismatch: bool = False) -> None:
                super().__init__(token="test-token")
                self._outer = outer
                self._lost_first_ref_post = lost_first_ref_post
                self._preseed_mismatch = preseed_mismatch
                self.blobs: dict[str, dict] = {}
                self.trees: dict[str, dict] = {}
                self.commits: dict[str, dict] = {}
                self.refs: dict[str, str] = {}
                self.post_ref_calls = 0
                self._seq = 0

                if preseed_mismatch:
                    bad_b64 = base64.b64encode(b'{"tampered":true}').decode("ascii")
                    self.blobs["b_bad"] = {"content": bad_b64, "encoding": "base64"}
                    self.trees["t_bad"] = {"tree": [{"path": "receipt.json", "type": "blob", "sha": "b_bad"}]}
                    self.commits["c_bad"] = {"sha": "c_bad", "tree": {"sha": "t_bad"}}
                    r_name = build_receipt_ref(outer.PR_NUMBER, outer.HEAD_SHA)
                    self.refs[r_name if r_name.startswith("refs/") else f"refs/{r_name}"] = "c_bad"

            def get_pull_request(self, repo: str, pr_number: int):
                return self._outer._base_pr()

            def list_check_runs(self, repo: str, head_sha: str):
                return _all_green_checks()

            def verify_owner_acks(self, repo: str, pr_number: int):
                return self._outer._base_verdict()

            def compute_expected_patch_id(self, repo: str, pr_number: int, *, base_sha: str, head_sha: str) -> str:
                return "d" * 40

            def merge_pull_request(self, repo: str, pr_number: int, *, expected_head_sha: str, merge_method: str = "squash", commit_title=None, commit_message=None):
                return {"merged": True, "sha": self._outer.MERGE_SHA}

            def _request(self, method: str, path: str, *, body=None, accept: str = "application/vnd.github+json"):
                self._seq += 1
                if method == "POST" and path.endswith("/git/blobs"):
                    sha = f"blob_{self._seq}"
                    self.blobs[sha] = dict(body or {})
                    return 201, {"sha": sha}
                if method == "POST" and path.endswith("/git/trees"):
                    sha = f"tree_{self._seq}"
                    self.trees[sha] = dict(body or {})
                    return 201, {"sha": sha}
                if method == "POST" and path.endswith("/git/commits"):
                    sha = f"commit_{self._seq}"
                    self.commits[sha] = {"sha": sha, "tree": {"sha": (body or {})["tree"]}}
                    return 201, {"sha": sha}
                if method == "POST" and path.endswith("/git/refs"):
                    self.post_ref_calls += 1
                    ref = str((body or {})["ref"])
                    sha = str((body or {})["sha"])
                    if ref in self.refs:
                        raise AutomergeError(
                            "GITHUB_API_ERROR",
                            f'GitHub API POST {path} failed with HTTP 422: {{"message":"Reference already exists"}}',
                        )
                    self.refs[ref] = sha
                    if self._lost_first_ref_post and self.post_ref_calls == 1:
                        raise AutomergeError(
                            "GITHUB_TRANSPORT_ERROR",
                            f"GitHub API POST {path} network error: timed out",
                        )
                    return 201, {"ref": ref, "object": {"sha": sha}}
                if method == "GET" and "/git/ref/" in path:
                    short_ref = path.split("/git/ref/", 1)[1]
                    full_ref = f"refs/{short_ref}"
                    if full_ref not in self.refs:
                        raise AutomergeError("GITHUB_API_ERROR", f"GitHub API GET {path} failed with HTTP 404: Not Found")
                    return 200, {"ref": full_ref, "object": {"sha": self.refs[full_ref]}}
                if method == "GET" and "/git/commits/" in path:
                    sha = path.rsplit("/", 1)[-1]
                    return 200, self.commits[sha]
                if method == "GET" and "/git/trees/" in path:
                    sha = path.rsplit("/", 1)[-1]
                    return 200, self.trees[sha]
                if method == "GET" and "/git/blobs/" in path:
                    sha = path.rsplit("/", 1)[-1]
                    return 200, self.blobs[sha]
                raise AssertionError(f"Unexpected request: {method} {path}")

        # Case 1: Attempt 1 creates the ref on server, response times out; Attempt 2 gets 422, verifies receipt JSON matches, succeeds idempotently.
        sleeps: list[float] = []
        t_ok = SimulatedGitHubTransport(outer=self, lost_first_ref_post=True)
        res = execute_serial_automerge(
            transport=t_ok,
            repo=self.REPO,
            pr_number=self.PR_NUMBER,
            verdict=self._base_verdict(),
            hmac_secret=self.SECRET,
            worker_session_id="worker-3974",
            automerge_actor_id="41898282",
            sleep_fn=sleeps.append,
        )
        self.assertEqual(t_ok.post_ref_calls, 2)
        self.assertEqual(sleeps, [0.5])
        full_ref = res.receipt_ref if res.receipt_ref.startswith("refs/") else f"refs/{res.receipt_ref}"
        first_commit_sha = t_ok.refs[full_ref]
        self.assertEqual(res.receipt_commit_sha, first_commit_sha)

        # Case 2: Existing ref holds a different/mismatched receipt JSON -> fail closed immediately without retrying.
        sleeps_bad: list[float] = []
        t_bad = SimulatedGitHubTransport(outer=self, preseed_mismatch=True)
        with self.assertRaises(AutomergeError) as ctx_bad:
            execute_serial_automerge(
                transport=t_bad,
                repo=self.REPO,
                pr_number=self.PR_NUMBER,
                verdict=self._base_verdict(),
                hmac_secret=self.SECRET,
                worker_session_id="worker-3974",
                automerge_actor_id="41898282",
                persist_max_attempts=3,
                sleep_fn=sleeps_bad.append,
            )
        self.assertEqual(ctx_bad.exception.code, "RECEIPT_PERSIST_FAILED_AFTER_MERGE")
        self.assertIsInstance(ctx_bad.exception.__cause__, AutomergeError)
        self.assertEqual(ctx_bad.exception.__cause__.code, "RECEIPT_REF_CONFLICT")
        self.assertEqual(t_bad.post_ref_calls, 1)
        self.assertEqual(sleeps_bad, [])


if __name__ == "__main__":
    unittest.main()
