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
    MAIN_REQUIRED_CONTEXTS_CONFIG_PATH,
    PR_FILES_MAX,
    REQUIRED_CI_CHECKS,
    ReceiptPersistenceError,
    execute_serial_automerge,
    main,
    validate_pr_changed_files_for_fast_track,
)
from scripts.ci.fast_track.train_commit_verifier import SubprocessGitClient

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
        persist_error: Exception | None = None,
        patch_id_error: Exception | None = None,
        patch_id: str = "d" * 40,
        receipt_commit_sha: str = "e" * 40,
        changed_files: list[dict] | None = None,
    ) -> None:
        self.pr = pr
        self.check_runs = check_runs
        self.merge_response = merge_response or {"merged": True, "sha": "f" * 40}
        self.merge_error = merge_error
        self.persist_error = persist_error
        self.patch_id_error = patch_id_error
        self.patch_id = patch_id
        self.receipt_commit_sha = receipt_commit_sha
        self.changed_files = (
            changed_files
            if changed_files is not None
            else [{"filename": "01-system-architecture/spec.md", "status": "modified"}]
        )
        self.merge_calls: list[dict] = []
        self.persisted_refs: list[dict] = []

    def get_pull_request(self, repo: str, pr_number: int) -> dict:
        return dict(self.pr)

    def list_pull_request_files(self, repo: str, pr_number: int) -> list[dict]:
        return list(self.changed_files)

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
        merge_commit_sha: str | None = None,
    ) -> str:
        if self.patch_id_error is not None:
            raise self.patch_id_error
        return self.patch_id

    def persist_receipt_ref(
        self,
        repo: str,
        *,
        ref_name: str,
        receipt_json: str,
        commit_message: str,
    ) -> str:
        if self.persist_error is not None:
            raise self.persist_error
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
    DEFAULT_NOW = datetime(2026, 12, 10, 15, 0, 0, tzinfo=timezone.utc)

    def _base_verdict(self, **overrides) -> dict:
        data = {
            "schema_version": ACK_VERDICT_SCHEMA_VERSION,
            "fast_track_eligible": True,
            "repo": self.REPO,
            "pr_number": self.PR_NUMBER,
            "base_branch": "release/2026-12-10",
            "base_sha": self.BASE_SHA,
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
        missing_checks = _all_green_checks()[1:]
        transport_missing = MockFastTrackTransport(
            pr=self._base_pr(),
            check_runs=missing_checks,
        )
        with self.assertRaises(AutomergeError) as ctx_missing:
            execute_serial_automerge(
                now=self.DEFAULT_NOW,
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
                now=self.DEFAULT_NOW,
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
                now=self.DEFAULT_NOW,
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
                now=self.DEFAULT_NOW,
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
                now=self.DEFAULT_NOW,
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
                now=self.DEFAULT_NOW,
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
        # Real git repo with advancing base branch + binary file: issuer and verifier match exactly.
        with tempfile.TemporaryDirectory() as td:
            def git(*args: str) -> str:
                return subprocess.run(
                    ["git", "-C", td, *args], check=True, text=True, capture_output=True
                ).stdout.strip()

            git("init", "-q")
            git("config", "user.email", "t@example.com")
            git("config", "user.name", "T")
            Path(td, "a.txt").write_text("one\n", encoding="utf-8")
            Path(td, "bin.dat").write_bytes(b"\x00\x01\x02\x03")
            git("add", "-A")
            git("commit", "-q", "-m", "base")
            base_sha = git("rev-parse", "HEAD")
            # Simulate squash merge commit touching text + binary.
            Path(td, "a.txt").write_text("two\n", encoding="utf-8")
            Path(td, "bin.dat").write_bytes(b"\x00\x01\x04\x05\xff")
            git("add", "-A")
            git("commit", "-q", "-m", "squash-pr")
            merge_sha = git("rev-parse", "HEAD")

            transport = GitHubRestTransport(token="test-token", repo_dir=td)
            issuer_patch_id = transport.compute_expected_patch_id(
                self.REPO,
                self.PR_NUMBER,
                base_sha=base_sha,
                head_sha=self.HEAD_SHA,
                merge_commit_sha=merge_sha,
            )
            verifier_patch_id = SubprocessGitClient(repo_dir=td).compute_patch_id(merge_sha)
            self.assertEqual(len(issuer_patch_id), 40)
            self.assertEqual(issuer_patch_id, verifier_patch_id)

    def test_compute_expected_patch_id_fails_closed_on_nonzero_exit(self) -> None:
        transport = GitHubRestTransport(token="test-token")
        ok_cat = subprocess.CompletedProcess(args=[], returncode=0, stdout="", stderr="")
        ok_diff = subprocess.CompletedProcess(args=[], returncode=0, stdout="diff --git a/x b/x\n", stderr="")
        failed_pid = subprocess.CompletedProcess(args=[], returncode=1, stdout="", stderr="boom")
        with mock.patch(
            "subprocess.run",
            side_effect=[ok_cat, ok_diff, failed_pid],
        ):
            with self.assertRaises(AutomergeError) as ctx:
                transport.compute_expected_patch_id(
                    self.REPO,
                    self.PR_NUMBER,
                    base_sha=self.BASE_SHA,
                    head_sha=self.HEAD_SHA,
                    merge_commit_sha=self.MERGE_SHA,
                )
        self.assertEqual(ctx.exception.code, "PATCH_ID_COMPUTE_FAILED")

    def test_compute_expected_patch_id_fails_closed_on_empty_or_invalid_output(self) -> None:
        transport = GitHubRestTransport(token="test-token")
        ok_cat = subprocess.CompletedProcess(args=[], returncode=0, stdout="", stderr="")
        ok_diff = subprocess.CompletedProcess(args=[], returncode=0, stdout="diff --git a/x b/x\n", stderr="")
        for stdout in ("", "   \n", "not-a-sha deadbeef\n"):
            fake = subprocess.CompletedProcess(args=[], returncode=0, stdout=stdout, stderr="")
            with mock.patch(
                "subprocess.run",
                side_effect=[ok_cat, ok_diff, fake],
            ):
                with self.assertRaises(AutomergeError) as ctx:
                    transport.compute_expected_patch_id(
                        self.REPO,
                        self.PR_NUMBER,
                        base_sha=self.BASE_SHA,
                        head_sha=self.HEAD_SHA,
                        merge_commit_sha=self.MERGE_SHA,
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

        with tempfile.TemporaryDirectory() as td:
            verdict_path = os.path.join(td, "verdict.json")
            with open(verdict_path, "w", encoding="utf-8") as fh:
                json.dump({"schema_version": ACK_VERDICT_SCHEMA_VERSION}, fh)
            with mock.patch.dict(os.environ, env, clear=False), mock.patch(
                "scripts.ci.fast_track.serial_automerge_engine.GitHubRestTransport",
                return_value=object(),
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
                        "--verdict-path",
                        verdict_path,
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
                now=self.DEFAULT_NOW,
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

    def test_p0_3_weak_secret_and_preflight_rejected_before_merge(self) -> None:
        transport = MockFastTrackTransport(
            pr=self._base_pr(),
            check_runs=_all_green_checks(),
        )
        with self.assertRaises(AutomergeError) as ctx_short:
            execute_serial_automerge(
                now=self.DEFAULT_NOW,
                transport=transport,
                repo=self.REPO,
                pr_number=self.PR_NUMBER,
                verdict=self._base_verdict(),
                hmac_secret="too-short",
                worker_session_id="worker-3858",
                automerge_actor_id="41898282",
            )
        self.assertEqual(ctx_short.exception.code, "WEAK_HMAC_SECRET")
        self.assertEqual(len(transport.merge_calls), 0)

        with self.assertRaises(AutomergeError) as ctx_worker:
            execute_serial_automerge(
                now=self.DEFAULT_NOW,
                transport=transport,
                repo=self.REPO,
                pr_number=self.PR_NUMBER,
                verdict=self._base_verdict(),
                hmac_secret=self.SECRET,
                worker_session_id="   ",
                automerge_actor_id="41898282",
            )
        self.assertEqual(ctx_worker.exception.code, "MISSING_FIELD")
        self.assertEqual(len(transport.merge_calls), 0)

    def test_p0_3_persist_receipt_failure_raises_compensation_manifest(self) -> None:
        transport = MockFastTrackTransport(
            pr=self._base_pr(),
            check_runs=_all_green_checks(),
            merge_response={"merged": True, "sha": self.MERGE_SHA},
            persist_error=AutomergeError("GITHUB_API_ERROR", "HTTP 500 ref write failed"),
        )
        now = datetime(2026, 12, 10, 15, 0, 0, tzinfo=timezone.utc)
        with self.assertRaises(ReceiptPersistenceError) as ctx:
            execute_serial_automerge(
                transport=transport,
                repo=self.REPO,
                pr_number=self.PR_NUMBER,
                verdict=self._base_verdict(),
                hmac_secret=self.SECRET,
                worker_session_id="worker-3858",
                automerge_actor_id="41898282",
                now=now,
            )
        self.assertEqual(ctx.exception.code, "RECEIPT_PERSIST_FAILED")
        manifest = ctx.exception.compensation_manifest
        self.assertEqual(manifest["status"], "MERGE_SUCCEEDED_RECEIPT_PERSIST_FAILED")
        self.assertTrue(manifest["idempotent_backfill_supported"])
        self.assertEqual(manifest["merge_commit_sha"], self.MERGE_SHA)
        self.assertEqual(manifest["receipt_ref"], f"refs/fast-track/receipts/{self.PR_NUMBER}-{self.HEAD_SHA}")
        verified = verify_fast_track_receipt(
            manifest["receipt"],
            secret=self.SECRET,
            now=now,
            expected_repo=self.REPO,
            expected_pr_number=self.PR_NUMBER,
            expected_head_sha=self.HEAD_SHA,
        )
        self.assertEqual(verified.merge_commit_sha, self.MERGE_SHA)

    def test_p0_11_and_p1_6_verdict_binding_enforced_before_merge(self) -> None:
        transport = MockFastTrackTransport(
            pr=self._base_pr(),
            check_runs=_all_green_checks(),
        )
        # Missing base_branch rejected
        verdict_no_branch = self._base_verdict()
        verdict_no_branch.pop("base_branch")
        with self.assertRaises(AutomergeError) as ctx_branch:
            execute_serial_automerge(
                now=self.DEFAULT_NOW,
                transport=transport,
                repo=self.REPO,
                pr_number=self.PR_NUMBER,
                verdict=verdict_no_branch,
                hmac_secret=self.SECRET,
                worker_session_id="worker-3858",
                automerge_actor_id="41898282",
            )
        self.assertEqual(ctx_branch.exception.code, "MISSING_BASE_BRANCH")
        self.assertEqual(len(transport.merge_calls), 0)

        # Cross-repo forged verdict rejected
        with self.assertRaises(AutomergeError) as ctx_repo:
            execute_serial_automerge(
                now=self.DEFAULT_NOW,
                transport=transport,
                repo=self.REPO,
                pr_number=self.PR_NUMBER,
                verdict=self._base_verdict(repo="attacker/other-repo"),
                hmac_secret=self.SECRET,
                worker_session_id="worker-3858",
                automerge_actor_id="41898282",
            )
        self.assertEqual(ctx_repo.exception.code, "VERDICT_REPO_MISMATCH")
        self.assertEqual(len(transport.merge_calls), 0)

        # Cross-PR forged verdict rejected
        with self.assertRaises(AutomergeError) as ctx_pr:
            execute_serial_automerge(
                now=self.DEFAULT_NOW,
                transport=transport,
                repo=self.REPO,
                pr_number=self.PR_NUMBER,
                verdict=self._base_verdict(pr_number=self.PR_NUMBER + 1),
                hmac_secret=self.SECRET,
                worker_session_id="worker-3858",
                automerge_actor_id="41898282",
            )
        self.assertEqual(ctx_pr.exception.code, "VERDICT_PR_NUMBER_MISMATCH")
        self.assertEqual(len(transport.merge_calls), 0)

    def test_p1_13_required_ci_checks_matches_main_required_contexts_ssot(self) -> None:
        raw = json.loads(MAIN_REQUIRED_CONTEXTS_CONFIG_PATH.read_text(encoding="utf-8"))
        active = [inv for inv in raw["inventories"] if inv.get("effective_until") is None][-1]
        for ctx_name in active["contexts"]:
            self.assertIn(ctx_name, REQUIRED_CI_CHECKS)
        self.assertEqual(
            REQUIRED_CI_CHECKS,
            (
                "BMCP conformance suite (hard gate)",
                "GOV-DOC-001 structural checks",
                "Test reachability",
            ),
        )
        self.assertNotIn("Session Evidence", REQUIRED_CI_CHECKS)
        self.assertNotIn("enforce-release-base", REQUIRED_CI_CHECKS)

    def test_r2_p0_2_post_merge_patch_id_failure_raises_compensation_manifest(self) -> None:
        transport = MockFastTrackTransport(
            pr=self._base_pr(),
            check_runs=_all_green_checks(),
            merge_response={"merged": True, "sha": self.MERGE_SHA},
            patch_id_error=AutomergeError("GIT_DIFF_FAILED", "merge commit not yet visible"),
        )
        now = datetime(2026, 12, 10, 15, 0, 0, tzinfo=timezone.utc)
        with self.assertRaises(ReceiptPersistenceError) as ctx:
            execute_serial_automerge(
                transport=transport,
                repo=self.REPO,
                pr_number=self.PR_NUMBER,
                verdict=self._base_verdict(),
                hmac_secret=self.SECRET,
                worker_session_id="worker-3858",
                automerge_actor_id="41898282",
                now=now,
            )
        manifest = ctx.exception.compensation_manifest
        self.assertEqual(manifest["status"], "MERGE_SUCCEEDED_RECEIPT_PERSIST_FAILED")
        self.assertEqual(manifest["failed_stage"], "compute_expected_patch_id")
        self.assertTrue(manifest["idempotent_backfill_supported"])
        self.assertEqual(manifest["merge_commit_sha"], self.MERGE_SHA)
        self.assertIsNone(manifest["expected_patch_id"])
        self.assertIsNone(manifest["receipt"])

    def test_r2_p1_6_and_p2_1_compute_expected_patch_id_fetches_missing_object_with_env_auth_and_retries(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            remote = Path(td, "remote.git")
            work = Path(td, "work")
            local = Path(td, "local")
            subprocess.run(["git", "init", "--bare", "-q", str(remote)], check=True)
            subprocess.run(["git", "clone", "-q", str(remote), str(work)], check=True)
            subprocess.run(["git", "-C", str(work), "config", "user.email", "t@example.com"], check=True)
            subprocess.run(["git", "-C", str(work), "config", "user.name", "T"], check=True)
            Path(work, "a.txt").write_text("one\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(work), "add", "-A"], check=True)
            subprocess.run(["git", "-C", str(work), "commit", "-q", "-m", "c1"], check=True)
            subprocess.run(["git", "-C", str(work), "push", "-q", "origin", "HEAD:refs/heads/main"], check=True)

            # Clone local BEFORE commit c2 exists so local lacks c2.
            subprocess.run(["git", "clone", "-q", str(remote), str(local)], check=True)

            # Push c2 to remote.
            Path(work, "a.txt").write_text("two\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(work), "commit", "-q", "-am", "c2"], check=True)
            c2_sha = subprocess.run(
                ["git", "-C", str(work), "rev-parse", "HEAD"],
                check=True,
                text=True,
                capture_output=True,
            ).stdout.strip()
            subprocess.run(["git", "-C", str(work), "push", "-q", "origin", "HEAD:refs/heads/main"], check=True)
            expected = SubprocessGitClient(repo_dir=str(work)).compute_patch_id(c2_sha)

            transport = GitHubRestTransport(token="ghs_secret_token_123", repo_dir=str(local))
            real_run = subprocess.run
            fetch_calls: list[tuple[list[str], dict[str, str] | None]] = []
            attempts = {"fetch": 0}

            def spy_run(cmd, *args, **kwargs):
                if len(cmd) >= 4 and cmd[0] == "git" and "fetch" in cmd:
                    attempts["fetch"] += 1
                    fetch_calls.append((list(cmd), kwargs.get("env")))
                    if attempts["fetch"] == 1:
                        return subprocess.CompletedProcess(cmd, 1, stdout="", stderr="transient network error")
                return real_run(cmd, *args, **kwargs)

            with mock.patch("scripts.ci.fast_track.serial_automerge_engine.subprocess.run", side_effect=spy_run), mock.patch(
                "scripts.ci.fast_track.serial_automerge_engine.time.sleep"
            ) as mock_sleep:
                got = transport.compute_expected_patch_id(
                    self.REPO,
                    self.PR_NUMBER,
                    base_sha="0" * 40,
                    head_sha="1" * 40,
                    merge_commit_sha=c2_sha,
                )
            self.assertEqual(got, expected)
            self.assertEqual(attempts["fetch"], 2)
            mock_sleep.assert_called_once_with(1.0)
            for cmd, env in fetch_calls:
                # P2-1: token must NEVER appear on command line, only in GIT_CONFIG_* env.
                self.assertNotIn("-c", cmd)
                self.assertFalse(any("ghs_secret_token_123" in part for part in cmd))
                self.assertIsNotNone(env)
                self.assertEqual(env.get("GIT_CONFIG_COUNT"), "1")
                self.assertEqual(env.get("GIT_CONFIG_KEY_0"), "http.https://github.com/.extraheader")
                self.assertTrue(str(env.get("GIT_CONFIG_VALUE_0", "")).startswith("AUTHORIZATION: basic "))

            # Exhausted fetch retries raise AutomergeError("PATCH_ID_COMPUTE_FAILED").
            missing_sha = "9" * 40
            with mock.patch(
                "scripts.ci.fast_track.serial_automerge_engine.subprocess.run",
                return_value=subprocess.CompletedProcess(["git"], 1, stdout="", stderr="not found"),
            ), mock.patch("scripts.ci.fast_track.serial_automerge_engine.time.sleep") as mock_sleep2:
                with self.assertRaises(AutomergeError) as err_ctx:
                    transport.compute_expected_patch_id(
                        self.REPO,
                        self.PR_NUMBER,
                        base_sha="0" * 40,
                        head_sha="1" * 40,
                        merge_commit_sha=missing_sha,
                    )
            self.assertEqual(err_ctx.exception.code, "PATCH_ID_COMPUTE_FAILED")
            self.assertEqual(mock_sleep2.call_count, 2)

    def test_r3_p0_2_rejects_pr_modifying_fast_track_workflow_files(self) -> None:
        for bad_files in (
            [{"filename": ".github/workflows/fast-track-owner-ack.yml", "status": "modified"}],
            [
                {
                    "filename": "01-system-architecture/spec.md",
                    "previous_filename": ".github/workflows/fast-track-automerge.yml",
                    "status": "renamed",
                }
            ],
            [{"filename": "./.GITHUB/WORKFLOWS/FAST-TRACK-TRAIN-VERIFY.YML", "status": "modified"}],
        ):
            transport = MockFastTrackTransport(
                pr=self._base_pr(),
                check_runs=_all_green_checks(),
                changed_files=bad_files,
            )
            with self.assertRaises(AutomergeError) as ctx:
                execute_serial_automerge(
                    now=self.DEFAULT_NOW,
                    transport=transport,
                    repo=self.REPO,
                    pr_number=self.PR_NUMBER,
                    verdict=self._base_verdict(),
                    hmac_secret=self.SECRET,
                    worker_session_id="worker-3858",
                    automerge_actor_id="41898282",
                )
            self.assertEqual(ctx.exception.code, "FORBIDDEN_FAST_TRACK_WORKFLOW_MODIFICATION")
            self.assertEqual(len(transport.merge_calls), 0)

    def test_r3_p1_1_rejects_verdict_base_sha_mismatch_replay(self) -> None:
        transport = MockFastTrackTransport(
            pr=self._base_pr(base_sha="9" * 40),
            check_runs=_all_green_checks(),
        )
        with self.assertRaises(AutomergeError) as ctx:
            execute_serial_automerge(
                now=self.DEFAULT_NOW,
                transport=transport,
                repo=self.REPO,
                pr_number=self.PR_NUMBER,
                verdict=self._base_verdict(base_sha=self.BASE_SHA),
                hmac_secret=self.SECRET,
                worker_session_id="worker-3858",
                automerge_actor_id="41898282",
            )
        self.assertEqual(ctx.exception.code, "BASE_SHA_MISMATCH")
        self.assertEqual(len(transport.merge_calls), 0)

        # Missing base_sha in verdict is also rejected fail-closed.
        verdict_no_base_sha = self._base_verdict()
        verdict_no_base_sha.pop("base_sha")
        with self.assertRaises(AutomergeError) as ctx_missing:
            execute_serial_automerge(
                now=self.DEFAULT_NOW,
                transport=transport,
                repo=self.REPO,
                pr_number=self.PR_NUMBER,
                verdict=verdict_no_base_sha,
                hmac_secret=self.SECRET,
                worker_session_id="worker-3858",
                automerge_actor_id="41898282",
            )
        self.assertEqual(ctx_missing.exception.code, "INVALID_VERDICT_BASE_SHA")
        self.assertEqual(len(transport.merge_calls), 0)

    def test_r3_p2_4_merge_api_missing_or_non_true_merged_flag_fails_closed(self) -> None:
        for bad_resp in (
            {"sha": self.MERGE_SHA},
            {"merged": None, "sha": self.MERGE_SHA},
            {"merged": "true", "sha": self.MERGE_SHA},
            {"merged": False, "sha": self.MERGE_SHA},
        ):
            transport = MockFastTrackTransport(
                pr=self._base_pr(),
                check_runs=_all_green_checks(),
                merge_response=bad_resp,
            )
            with self.assertRaises(CasShaMismatchError):
                execute_serial_automerge(
                    now=self.DEFAULT_NOW,
                    transport=transport,
                    repo=self.REPO,
                    pr_number=self.PR_NUMBER,
                    verdict=self._base_verdict(),
                    hmac_secret=self.SECRET,
                    worker_session_id="worker-3858",
                    automerge_actor_id="41898282",
                )

    def test_r4_p2_1_declared_changed_files_bool_ignored_and_3000_cap_fails_closed(self) -> None:
        # bool is a subclass of int in Python; declared_changed_files=True must NOT be treated as int 1.
        validate_pr_changed_files_for_fast_track(
            [{"filename": "docs/a.md"}, {"filename": "docs/b.md"}],
            declared_changed_files=True,  # type: ignore[arg-type]
        )

        # Hitting GitHub REST 3000-file cap in validate_pr_changed_files_for_fast_track fails closed.
        files_3000 = [{"filename": f"docs/f{i}.md"} for i in range(PR_FILES_MAX)]
        with self.assertRaises(AutomergeError) as ctx_len:
            validate_pr_changed_files_for_fast_track(files_3000)
        self.assertEqual(ctx_len.exception.code, "PR_CHANGED_FILES_LIMIT_EXCEEDED")

        with self.assertRaises(AutomergeError) as ctx_decl:
            validate_pr_changed_files_for_fast_track(
                [{"filename": "docs/a.md"}],
                declared_changed_files=PR_FILES_MAX,
            )
        self.assertEqual(ctx_decl.exception.code, "PR_CHANGED_FILES_LIMIT_EXCEEDED")

        # GitHubRestTransport.list_pull_request_files fails closed when pagination reaches 3000 files.
        transport = GitHubRestTransport(token="ghp_test")
        full_page = [{"filename": f"docs/p_{i}.md"} for i in range(100)]
        with mock.patch.object(transport, "_request", return_value=(200, full_page)):
            with self.assertRaises(AutomergeError) as ctx_rest:
                transport.list_pull_request_files(self.REPO, self.PR_NUMBER)
        self.assertEqual(ctx_rest.exception.code, "PR_CHANGED_FILES_LIMIT_EXCEEDED")


if __name__ == "__main__":
    unittest.main()
