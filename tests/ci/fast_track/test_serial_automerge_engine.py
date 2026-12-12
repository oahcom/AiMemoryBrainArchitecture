"""Unit tests for scripts.ci.fast_track.serial_automerge_engine."""

from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import tempfile
import types
import unittest
from unittest import mock

from scripts.ci.fast_track.receipt_signer import verify_fast_track_receipt
from scripts.ci.fast_track.serial_automerge_engine import (
    ACK_VERDICT_SCHEMA_VERSION,
    AutomergeError,
    CasShaMismatchError,
    GitHubRestTransport,
    REQUIRED_CI_CHECKS,
    execute_serial_automerge,
    main,
)

def _make_repo_diffs() -> tuple[str, str]:
    """Return (diff-tree diff without index lines, `git diff` with index lines)."""
    with tempfile.TemporaryDirectory() as td:
        def git(*args: str) -> subprocess.CompletedProcess[str]:
            return subprocess.run(
                ["git", "-C", td, *args], check=True, text=True, capture_output=True
            )

        git("init", "-q")
        git("config", "user.email", "t@example.com")
        git("config", "user.name", "T")
        Path(td, "a.txt").write_text("one\n", encoding="utf-8")
        git("add", "-A")
        git("commit", "-q", "-m", "c1")
        Path(td, "a.txt").write_text("two\n", encoding="utf-8")
        git("commit", "-q", "-am", "c2")
        diff_tree = git("diff-tree", "--no-commit-id", "-p", "--binary", "HEAD").stdout
        diff_index = git("diff", "HEAD^", "HEAD").stdout
        return diff_tree, diff_index

def _patch_id_of(diff_text: str) -> str:
    proc = subprocess.run(
        ["git", "patch-id", "--stable"],
        input=diff_text,
        text=True,
        capture_output=True,
        check=True,
    )
    return proc.stdout.split()[0]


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
        authoritative_verdict: dict | None = None,
    ) -> None:
        self.pr = pr
        self.check_runs = check_runs
        self.merge_response = merge_response or {"merged": True, "sha": "f" * 40}
        self.merge_error = merge_error
        self.patch_id = patch_id
        self.receipt_commit_sha = receipt_commit_sha
        self.authoritative_verdict = authoritative_verdict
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

    def verify_owner_acks(self, repo: str, pr_number: int) -> dict:
        if self.authoritative_verdict is not None:
            return dict(self.authoritative_verdict)
        head_sha = self.pr.get("head_sha", "2" * 40)
        return {
            "schema_version": ACK_VERDICT_SCHEMA_VERSION,
            "fast_track_eligible": True,
            "repo": repo,
            "pr_number": pr_number,
            "base_branch": self.pr.get("base_branch", "release/2026-12-10"),
            "head_sha": head_sha,
            "required_owners": ["alice", "bob"],
            "acks": [
                {
                    "owner": "alice",
                    "head_sha": head_sha,
                    "approved": True,
                    "owner_session_id": "11111111-1111-4111-8111-111111111111",
                },
                {
                    "owner": "bob",
                    "head_sha": head_sha,
                    "approved": True,
                    "owner_session_id": "22222222-2222-4222-8222-222222222222",
                },
            ],
        }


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
            "repo": self.REPO,
            "pr_number": self.PR_NUMBER,
            "base_branch": "release/2026-12-10",
            "head_sha": self.HEAD_SHA,
            "required_owners": ["alice", "bob"],
            "acks": [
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
            automerge_actor_id="41898282",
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
                automerge_actor_id="41898282",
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
                automerge_actor_id="41898282",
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
                automerge_actor_id="41898282",
            )
        self.assertEqual(ctx.exception.code, "L03_CAS_SHA_MISMATCH")
        self.assertEqual(len(transport.persisted_refs), 0)

    def test_p0_2_non_numeric_automerge_actor_id_rejected_before_merge(self) -> None:
        transport = MockFastTrackTransport(
            pr=self._base_pr(), check_runs=_all_green_checks()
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
        self.assertEqual(ctx.exception.code, "INVALID_AUTOMERGE_ACTOR_ID")
        self.assertEqual(len(transport.merge_calls), 0)

    def test_p0_2_cli_rejects_non_numeric_automerge_actor_id(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            verdict_path = os.path.join(td, "verdict.json")
            with open(verdict_path, "w", encoding="utf-8") as fh:
                json.dump({"schema_version": ACK_VERDICT_SCHEMA_VERSION}, fh)
            with self.assertRaises(SystemExit) as ctx:
                main(
                    [
                        "--repo",
                        self.REPO,
                        "--pr-number",
                        str(self.PR_NUMBER),
                        "--verdict-path",
                        verdict_path,
                        "--worker-session-id",
                        "worker-3858",
                        "--automerge-actor-id",
                        "octocat",
                    ]
                )
        self.assertEqual(ctx.exception.code, 2)

    def test_p1_6_string_ack_rejected_before_merge(self) -> None:
        transport = MockFastTrackTransport(
            pr=self._base_pr(), check_runs=_all_green_checks()
        )
        with self.assertRaises(AutomergeError) as ctx:
            execute_serial_automerge(
                transport=transport,
                repo=self.REPO,
                pr_number=self.PR_NUMBER,
                verdict=self._base_verdict(acks=["alice", "bob"]),
                hmac_secret=self.SECRET,
                worker_session_id="worker-3858",
                automerge_actor_id="41898282",
            )
        self.assertEqual(ctx.exception.code, "INVALID_ACK_VERDICT")
        self.assertEqual(len(transport.merge_calls), 0)

    def test_p1_6_ack_without_owner_session_id_rejected_before_merge(self) -> None:
        transport = MockFastTrackTransport(
            pr=self._base_pr(), check_runs=_all_green_checks()
        )
        with self.assertRaises(AutomergeError) as ctx:
            execute_serial_automerge(
                transport=transport,
                repo=self.REPO,
                pr_number=self.PR_NUMBER,
                verdict=self._base_verdict(
                    acks=[
                        {"owner": "alice", "head_sha": self.HEAD_SHA, "approved": True},
                        {"owner": "bob", "head_sha": self.HEAD_SHA, "approved": True},
                    ]
                ),
                hmac_secret=self.SECRET,
                worker_session_id="worker-3858",
                automerge_actor_id="41898282",
            )
        self.assertEqual(ctx.exception.code, "INVALID_ACK_VERDICT")
        self.assertEqual(len(transport.merge_calls), 0)

    def test_compute_expected_patch_id_matches_git_patch_id_stable(self) -> None:
        diff_tree, diff_index = _make_repo_diffs()
        expected = _patch_id_of(diff_tree)
        self.assertEqual(len(expected), 40)

        transport = GitHubRestTransport(token="test-token")
        transport._request = lambda *a, **k: ("", diff_tree)  # type: ignore[assignment]
        self.assertEqual(
            transport.compute_expected_patch_id(
                self.REPO, self.PR_NUMBER, base_sha=self.BASE_SHA, head_sha=self.HEAD_SHA
            ),
            expected,
        )

        # REST PR diffs carry `index` lines; git patch-id --stable must ignore them.
        transport._request = lambda *a, **k: ("", diff_index)  # type: ignore[assignment]
        self.assertEqual(_patch_id_of(diff_index), expected)
        self.assertEqual(
            transport.compute_expected_patch_id(
                self.REPO, self.PR_NUMBER, base_sha=self.BASE_SHA, head_sha=self.HEAD_SHA
            ),
            expected,
        )

    def test_compute_expected_patch_id_fails_closed_on_nonzero_exit(self) -> None:
        transport = GitHubRestTransport(token="test-token")
        transport._request = lambda *a, **k: ("", "diff --git a/x b/x\n")  # type: ignore[assignment]
        failed = subprocess.CompletedProcess(args=[], returncode=1, stdout="", stderr="boom")
        with mock.patch(
            "scripts.ci.fast_track.serial_automerge_engine.subprocess.run",
            return_value=failed,
        ):
            with self.assertRaises(AutomergeError) as ctx:
                transport.compute_expected_patch_id(
                    self.REPO, self.PR_NUMBER, base_sha=self.BASE_SHA, head_sha=self.HEAD_SHA
                )
        self.assertEqual(ctx.exception.code, "PATCH_ID_COMPUTE_FAILED")

    def test_compute_expected_patch_id_fails_closed_on_empty_or_invalid_output(self) -> None:
        transport = GitHubRestTransport(token="test-token")
        transport._request = lambda *a, **k: ("", "diff --git a/x b/x\n")  # type: ignore[assignment]
        for stdout in ("", "   \n", "not-a-sha deadbeef\n"):
            fake = subprocess.CompletedProcess(args=[], returncode=0, stdout=stdout, stderr="")
            with mock.patch(
                "scripts.ci.fast_track.serial_automerge_engine.subprocess.run",
                return_value=fake,
            ):
                with self.assertRaises(AutomergeError) as ctx:
                    transport.compute_expected_patch_id(
                        self.REPO, self.PR_NUMBER, base_sha=self.BASE_SHA, head_sha=self.HEAD_SHA
                    )
            self.assertEqual(ctx.exception.code, "PATCH_ID_COMPUTE_FAILED")

    def _run_main_with_env(self, env: dict[str, str]) -> str:
        captured: dict = {}
        fake_result = types.SimpleNamespace(
            repo=self.REPO,
            pr_number=self.PR_NUMBER,
            base_branch="release/2026-12-10",
            head_sha=self.HEAD_SHA,
            merge_commit_sha=self.MERGE_SHA,
            expected_patch_id="c" * 40,
            receipt_ref="refs/fast-track/receipts/x",
            receipt_commit_sha="d" * 40,
            receipt=types.SimpleNamespace(payload_sha256="e" * 64),
        )

        def fake_execute(**kwargs):
            captured.update(kwargs)
            return fake_result

        fake_transport = types.SimpleNamespace(
            verify_owner_acks=lambda repo, pr_num: self._base_verdict(repo=repo, pr_number=pr_num)
        )
        with mock.patch.dict(os.environ, env, clear=False), mock.patch(
            "scripts.ci.fast_track.serial_automerge_engine.GitHubRestTransport",
            return_value=fake_transport,
        ), mock.patch(
            "scripts.ci.fast_track.serial_automerge_engine.execute_serial_automerge",
            side_effect=fake_execute,
        ):
            rc = main(
                [
                    "--repo",
                    self.REPO,
                    "--pr-number",
                    str(self.PR_NUMBER),
                    "--worker-session-id",
                    "worker-3858",
                    "--automerge-actor-id",
                    "41898282",
                ]
            )
        self.assertEqual(rc, 0)
        return captured["hmac_secret"]

    def test_main_prefers_fast_track_hmac_secret(self) -> None:
        secret = self._run_main_with_env(
            {
                "FAST_TRACK_HMAC_SECRET": "primary-secret",
                "FAST_TRACK_RECEIPT_HMAC_SECRET": "legacy-secret",
            }
        )
        self.assertEqual(secret, "primary-secret")

    def test_main_falls_back_to_legacy_hmac_secret(self) -> None:
        secret = self._run_main_with_env(
            {
                "FAST_TRACK_HMAC_SECRET": "",
                "FAST_TRACK_RECEIPT_HMAC_SECRET": "legacy-secret",
            }
        )
        self.assertEqual(secret, "legacy-secret")

    def test_main_defaults_to_empty_hmac_secret(self) -> None:
        secret = self._run_main_with_env(
            {"FAST_TRACK_HMAC_SECRET": "", "FAST_TRACK_RECEIPT_HMAC_SECRET": ""}
        )
        self.assertEqual(secret, "")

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

if __name__ == "__main__":
    unittest.main()
