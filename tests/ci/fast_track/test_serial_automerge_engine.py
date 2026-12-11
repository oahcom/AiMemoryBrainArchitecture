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

from scripts.ci.fast_track.owner_ack_models import sign_verdict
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

    def _base_verdict(
        self,
        *,
        sign: bool = True,
        ack_ts: str | None = None,
        signed_at: str | None = None,
        **overrides,
    ) -> dict:
        fresh_ts = ack_ts or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        data = {
            "schema_version": ACK_VERDICT_SCHEMA_VERSION,
            "fast_track_eligible": True,
            "repo": self.REPO,
            "pr_number": self.PR_NUMBER,
            "base_branch": "release/2026-12-10",
            "base_sha": self.BASE_SHA,
            "ack_ttl_hours": 168,
            "head_sha": self.HEAD_SHA,
            "required_owners": ["alice", "bob"],
            "acks": [
                {
                    "owner": "alice",
                    "head_sha": self.HEAD_SHA,
                    "approved": True,
                    "owner_session_id": "11111111-1111-4111-8111-111111111111",
                    "ack_timestamp": fresh_ts,
                },
                {
                    "owner": "bob",
                    "head_sha": self.HEAD_SHA,
                    "approved": True,
                    "owner_session_id": "22222222-2222-4222-8222-222222222222",
                    "ack_timestamp": fresh_ts,
                },
            ],
        }
        data.update(overrides)
        if sign and "verdict_provenance" not in overrides:
            data = sign_verdict(data, self.SECRET, signed_at=signed_at or fresh_ts)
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
            verdict=self._base_verdict(ack_ts="2026-12-10T14:30:00Z"),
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

    def test_p1_cross_repo_verdict_replay_rejected(self) -> None:
        for bad_repo, expected_code in (
            ("oahcom/OtherRepo", "VERDICT_REPO_MISMATCH"),
            ("", "INVALID_VERDICT_REPO"),
            (None, "INVALID_VERDICT_REPO"),
        ):
            transport = MockFastTrackTransport(
                pr=self._base_pr(), check_runs=_all_green_checks()
            )
            verdict = self._base_verdict()
            if bad_repo is None:
                verdict.pop("repo", None)
            else:
                verdict["repo"] = bad_repo
            with self.assertRaises(AutomergeError) as ctx:
                execute_serial_automerge(
                    transport=transport,
                    repo=self.REPO,
                    pr_number=self.PR_NUMBER,
                    verdict=verdict,
                    hmac_secret=self.SECRET,
                    worker_session_id="worker-3858",
                    automerge_actor_id="41898282",
                )
            self.assertEqual(ctx.exception.code, expected_code)
            self.assertEqual(len(transport.merge_calls), 0)
            self.assertEqual(len(transport.persisted_refs), 0)

    def test_p1_cross_pr_verdict_replay_rejected(self) -> None:
        for bad_pr, expected_code in (
            (self.PR_NUMBER + 1, "VERDICT_PR_NUMBER_MISMATCH"),
            (True, "INVALID_VERDICT_PR_NUMBER"),
            (0, "INVALID_VERDICT_PR_NUMBER"),
            (None, "INVALID_VERDICT_PR_NUMBER"),
        ):
            transport = MockFastTrackTransport(
                pr=self._base_pr(), check_runs=_all_green_checks()
            )
            verdict = self._base_verdict()
            if bad_pr is None:
                verdict.pop("pr_number", None)
            else:
                verdict["pr_number"] = bad_pr
            with self.assertRaises(AutomergeError) as ctx:
                execute_serial_automerge(
                    transport=transport,
                    repo=self.REPO,
                    pr_number=self.PR_NUMBER,
                    verdict=verdict,
                    hmac_secret=self.SECRET,
                    worker_session_id="worker-3858",
                    automerge_actor_id="41898282",
                )
            self.assertEqual(ctx.exception.code, expected_code)
            self.assertEqual(len(transport.merge_calls), 0)
            self.assertEqual(len(transport.persisted_refs), 0)

    def test_p1_cross_base_branch_verdict_replay_rejected(self) -> None:
        transport = MockFastTrackTransport(
            pr=self._base_pr(), check_runs=_all_green_checks()
        )
        with self.assertRaises(AutomergeError) as ctx_mismatch:
            execute_serial_automerge(
                transport=transport,
                repo=self.REPO,
                pr_number=self.PR_NUMBER,
                verdict=self._base_verdict(base_branch="release/2026-12-11"),
                hmac_secret=self.SECRET,
                worker_session_id="worker-3858",
                automerge_actor_id="41898282",
                base_branch="release/2026-12-10",
            )
        self.assertEqual(ctx_mismatch.exception.code, "VERDICT_BASE_BRANCH_MISMATCH")
        self.assertEqual(len(transport.merge_calls), 0)

        verdict_missing = self._base_verdict()
        verdict_missing.pop("base_branch", None)
        with self.assertRaises(AutomergeError) as ctx_missing:
            execute_serial_automerge(
                transport=transport,
                repo=self.REPO,
                pr_number=self.PR_NUMBER,
                verdict=verdict_missing,
                hmac_secret=self.SECRET,
                worker_session_id="worker-3858",
                automerge_actor_id="41898282",
            )
        self.assertEqual(ctx_missing.exception.code, "INVALID_BASE_BRANCH")
        self.assertEqual(len(transport.merge_calls), 0)

    def test_p1_strict_owner_review_required_verdict_rejected(self) -> None:
        transport = MockFastTrackTransport(
            pr=self._base_pr(), check_runs=_all_green_checks()
        )
        with self.assertRaises(AutomergeError) as ctx:
            execute_serial_automerge(
                transport=transport,
                repo=self.REPO,
                pr_number=self.PR_NUMBER,
                verdict=self._base_verdict(requires_strict_owner_review=True),
                hmac_secret=self.SECRET,
                worker_session_id="worker-3858",
                automerge_actor_id="41898282",
            )
        self.assertEqual(ctx.exception.code, "STRICT_OWNER_REVIEW_REQUIRED")
        self.assertEqual(len(transport.merge_calls), 0)

    def test_p1_workflow_yaml_security_and_strict_gate_regression(self) -> None:
        repo_root = Path(__file__).resolve().parents[3]
        automerge_yml = (repo_root / ".github/workflows/fast-track-automerge.yml").read_text(
            encoding="utf-8"
        )
        train_verify_yml = (repo_root / ".github/workflows/fast-track-train-verify.yml").read_text(
            encoding="utf-8"
        )

        # Ensure no ${{ inputs.* }} or ${{ vars.* }} interpolation inside run: scripts.
        in_run = False
        run_indent = 0
        for line in automerge_yml.splitlines():
            stripped = line.lstrip()
            indent = len(line) - len(stripped)
            if stripped.startswith("run:"):
                in_run = True
                run_indent = indent
                self.assertNotIn("${{ inputs.", line)
                self.assertNotIn("${{ vars.", line)
                continue
            if in_run:
                if stripped and indent <= run_indent:
                    in_run = False
                else:
                    self.assertNotIn("${{ inputs.", line)
                    self.assertNotIn("${{ vars.", line)

        self.assertIn('--base-branch "${INPUT_BASE_BRANCH}"', automerge_yml)
        self.assertIn("steps.verify_verdict.outputs.fast_track_eligible == 'true'", automerge_yml)
        self.assertIn("steps.verify_verdict.outputs.requires_strict_owner_review == 'false'", automerge_yml)
        self.assertIn("--fail-on-strict", train_verify_yml)

        in_run_tv = False
        run_indent_tv = 0
        for line in train_verify_yml.splitlines():
            stripped = line.lstrip()
            indent = len(line) - len(stripped)
            if stripped.startswith("run:"):
                in_run_tv = True
                run_indent_tv = indent
                self.assertNotIn("${{ github.head_ref", line)
                self.assertNotIn("${{ github.base_ref", line)
                continue
            if in_run_tv:
                if stripped and indent <= run_indent_tv:
                    in_run_tv = False
                else:
                    self.assertNotIn("${{ github.head_ref", line)
                    self.assertNotIn("${{ github.base_ref", line)

    def test_p1_owner_ack_validator_emits_base_branch_for_engine_binding(self) -> None:
        from scripts.ci.fast_track.owner_ack_validator import validate_owner_acks

        verdict = validate_owner_acks(
            repo=self.REPO,
            pr_number=self.PR_NUMBER,
            base_branch="release/2026-12-12",
            head_sha=self.HEAD_SHA,
            head_commit_timestamp="2026-12-11T00:00:00Z",
            pr_author="worker-user",
            required_owners=["A"],
            reviews=[],
            comments=[],
        )
        self.assertEqual(verdict["base_branch"], "release/2026-12-12")
        self.assertEqual(verdict["repo"], self.REPO)
        self.assertEqual(verdict["pr_number"], self.PR_NUMBER)

    def test_p1_fallback_status_verdict_rejected_by_engine(self) -> None:
        transport = MockFastTrackTransport(
            pr=self._base_pr(), check_runs=_all_green_checks()
        )
        with self.assertRaises(AutomergeError) as ctx:
            execute_serial_automerge(
                transport=transport,
                repo=self.REPO,
                pr_number=self.PR_NUMBER,
                verdict=self._base_verdict(fast_track_status="FALLBACK_TO_TRAIN_STRICT_REVIEW"),
                hmac_secret=self.SECRET,
                worker_session_id="worker-3858",
                automerge_actor_id="41898282",
            )
        self.assertEqual(ctx.exception.code, "VERDICT_NOT_ELIGIBLE")
        self.assertEqual(len(transport.merge_calls), 0)

    def test_p1_missing_or_mismatched_pr_number_fails_closed(self) -> None:
        for bad_num in (None, True, self.PR_NUMBER + 1):
            pr = self._base_pr()
            if bad_num is None:
                pr.pop("number", None)
            else:
                pr["number"] = bad_num
            transport = MockFastTrackTransport(pr=pr, check_runs=_all_green_checks())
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
            self.assertEqual(ctx.exception.code, "PR_NUMBER_MISMATCH")
            self.assertEqual(len(transport.merge_calls), 0)
            self.assertEqual(len(transport.persisted_refs), 0)



    def test_rejects_missing_verdict_provenance(self) -> None:
        transport = MockFastTrackTransport(pr=self._base_pr(), check_runs=_all_green_checks())
        verdict = self._base_verdict(sign=False)
        with self.assertRaises(AutomergeError) as ctx:
            execute_serial_automerge(
                transport=transport,
                repo=self.REPO,
                pr_number=self.PR_NUMBER,
                verdict=verdict,
                hmac_secret=self.SECRET,
                worker_session_id="w-1",
                automerge_actor_id="41898282",
            )
        self.assertEqual(ctx.exception.code, "INVALID_VERDICT_PROVENANCE")
        self.assertEqual(transport.merge_calls, [])

    def test_rejects_forged_verdict_signature(self) -> None:
        transport = MockFastTrackTransport(pr=self._base_pr(), check_runs=_all_green_checks())
        verdict = self._base_verdict()
        verdict["fast_track_status"] = "TAMPERED"
        with self.assertRaises(AutomergeError) as ctx:
            execute_serial_automerge(
                transport=transport,
                repo=self.REPO,
                pr_number=self.PR_NUMBER,
                verdict=verdict,
                hmac_secret=self.SECRET,
                worker_session_id="w-1",
                automerge_actor_id="41898282",
            )
        self.assertEqual(ctx.exception.code, "FORGED_VERDICT_SIGNATURE")
        self.assertEqual(transport.merge_calls, [])

    def test_rejects_expired_ack_ttl_l07(self) -> None:
        transport = MockFastTrackTransport(pr=self._base_pr(), check_runs=_all_green_checks())
        now_dt = datetime(2026, 12, 12, 12, 0, 0, tzinfo=timezone.utc)
        expired_acks = [
            {
                "owner": "alice",
                "head_sha": self.HEAD_SHA,
                "approved": True,
                "owner_session_id": "11111111-1111-4111-8111-111111111111",
                "ack_timestamp": "2026-12-05T11:00:00Z",
            },
            {
                "owner": "bob",
                "head_sha": self.HEAD_SHA,
                "approved": True,
                "owner_session_id": "22222222-2222-4222-8222-222222222222",
                "ack_timestamp": "2026-12-12T11:00:00Z",
            },
        ]
        verdict = self._base_verdict(
            acks=expired_acks,
            ack_ttl_hours=168,
            signed_at="2026-12-12T11:30:00Z",
        )
        with self.assertRaises(AutomergeError) as ctx:
            execute_serial_automerge(
                transport=transport,
                repo=self.REPO,
                pr_number=self.PR_NUMBER,
                verdict=verdict,
                hmac_secret=self.SECRET,
                worker_session_id="w-1",
                automerge_actor_id="41898282",
                now=now_dt,
            )
        self.assertEqual(ctx.exception.code, "L07_ACK_TTL_EXPIRED")
        self.assertEqual(transport.merge_calls, [])

    def test_rejects_stale_base_sha_l07(self) -> None:
        drifted_pr = self._base_pr()
        drifted_pr["base_sha"] = "9" * 40
        transport = MockFastTrackTransport(pr=drifted_pr, check_runs=_all_green_checks())
        verdict = self._base_verdict()
        with self.assertRaises(AutomergeError) as ctx:
            execute_serial_automerge(
                transport=transport,
                repo=self.REPO,
                pr_number=self.PR_NUMBER,
                verdict=verdict,
                hmac_secret=self.SECRET,
                worker_session_id="w-1",
                automerge_actor_id="41898282",
            )
        self.assertEqual(ctx.exception.code, "L07_BASE_SHA_STALE")
        self.assertEqual(transport.merge_calls, [])

    def test_rejects_future_ack_timestamp(self) -> None:
        transport = MockFastTrackTransport(pr=self._base_pr(), check_runs=_all_green_checks())
        now_dt = datetime(2026, 12, 12, 12, 0, 0, tzinfo=timezone.utc)
        future_acks = [
            {
                "owner": "alice",
                "head_sha": self.HEAD_SHA,
                "approved": True,
                "owner_session_id": "11111111-1111-4111-8111-111111111111",
                "ack_timestamp": "2026-12-12T13:00:00Z",
            },
            {
                "owner": "bob",
                "head_sha": self.HEAD_SHA,
                "approved": True,
                "owner_session_id": "22222222-2222-4222-8222-222222222222",
                "ack_timestamp": "2026-12-12T11:55:00Z",
            },
        ]
        verdict = self._base_verdict(
            acks=future_acks,
            signed_at="2026-12-12T11:30:00Z",
        )
        with self.assertRaises(AutomergeError) as ctx:
            execute_serial_automerge(
                transport=transport,
                repo=self.REPO,
                pr_number=self.PR_NUMBER,
                verdict=verdict,
                hmac_secret=self.SECRET,
                worker_session_id="w-1",
                automerge_actor_id="41898282",
                now=now_dt,
            )
        self.assertEqual(ctx.exception.code, "ACK_TIMESTAMP_IN_FUTURE")
        self.assertEqual(transport.merge_calls, [])


    def test_rejects_untrusted_verdict_provenance_issuer(self) -> None:
        transport = MockFastTrackTransport(pr=self._base_pr(), check_runs=_all_green_checks())
        unsigned = self._base_verdict(sign=False)
        forged = sign_verdict(unsigned, self.SECRET, issuer="untrusted-third-party")
        with self.assertRaises(AutomergeError) as ctx:
            execute_serial_automerge(
                transport=transport,
                repo=self.REPO,
                pr_number=self.PR_NUMBER,
                verdict=forged,
                hmac_secret=self.SECRET,
                worker_session_id="w-1",
                automerge_actor_id="41898282",
            )
        self.assertEqual(ctx.exception.code, "INVALID_VERDICT_PROVENANCE")
        self.assertEqual(transport.merge_calls, [])

    def test_rejects_tampered_verdict_provenance_signed_at(self) -> None:
        transport = MockFastTrackTransport(pr=self._base_pr(), check_runs=_all_green_checks())
        verdict = self._base_verdict()
        verdict["verdict_provenance"]["signed_at"] = "2026-12-12T00:00:01Z"
        with self.assertRaises(AutomergeError) as ctx:
            execute_serial_automerge(
                transport=transport,
                repo=self.REPO,
                pr_number=self.PR_NUMBER,
                verdict=verdict,
                hmac_secret=self.SECRET,
                worker_session_id="w-1",
                automerge_actor_id="41898282",
            )
        self.assertEqual(ctx.exception.code, "FORGED_VERDICT_SIGNATURE")
        self.assertEqual(transport.merge_calls, [])

    def test_rejects_expired_verdict_provenance_signed_at(self) -> None:
        transport = MockFastTrackTransport(pr=self._base_pr(), check_runs=_all_green_checks())
        now_dt = datetime(2026, 12, 12, 12, 0, 0, tzinfo=timezone.utc)
        verdict = self._base_verdict(
            ack_ts="2026-12-12T11:30:00Z",
            signed_at="2026-12-11T11:59:59Z",
        )
        with self.assertRaises(AutomergeError) as ctx:
            execute_serial_automerge(
                transport=transport,
                repo=self.REPO,
                pr_number=self.PR_NUMBER,
                verdict=verdict,
                hmac_secret=self.SECRET,
                worker_session_id="w-1",
                automerge_actor_id="41898282",
                now=now_dt,
            )
        self.assertEqual(ctx.exception.code, "VERDICT_PROVENANCE_TTL_EXPIRED")
        self.assertEqual(transport.merge_calls, [])

    def test_rejects_future_verdict_provenance_signed_at(self) -> None:
        transport = MockFastTrackTransport(pr=self._base_pr(), check_runs=_all_green_checks())
        now_dt = datetime(2026, 12, 12, 12, 0, 0, tzinfo=timezone.utc)
        verdict = self._base_verdict(
            ack_ts="2026-12-12T11:30:00Z",
            signed_at="2026-12-12T12:06:00Z",
        )
        with self.assertRaises(AutomergeError) as ctx:
            execute_serial_automerge(
                transport=transport,
                repo=self.REPO,
                pr_number=self.PR_NUMBER,
                verdict=verdict,
                hmac_secret=self.SECRET,
                worker_session_id="w-1",
                automerge_actor_id="41898282",
                now=now_dt,
            )
        self.assertEqual(ctx.exception.code, "VERDICT_PROVENANCE_SIGNED_AT_IN_FUTURE")
        self.assertEqual(transport.merge_calls, [])

    def test_accepts_verdict_provenance_signed_at_within_clock_skew(self) -> None:
        transport = MockFastTrackTransport(
            pr=self._base_pr(),
            check_runs=_all_green_checks(),
            merge_response={"merged": True, "sha": self.MERGE_SHA},
        )
        now_dt = datetime(2026, 12, 12, 12, 0, 0, tzinfo=timezone.utc)
        verdict = self._base_verdict(
            ack_ts="2026-12-12T11:30:00Z",
            signed_at="2026-12-12T12:04:00Z",
        )
        result = execute_serial_automerge(
            transport=transport,
            repo=self.REPO,
            pr_number=self.PR_NUMBER,
            verdict=verdict,
            hmac_secret=self.SECRET,
            worker_session_id="w-1",
            automerge_actor_id="41898282",
            now=now_dt,
        )
        self.assertEqual(result.merge_commit_sha, self.MERGE_SHA)

    def test_rejects_whitespace_only_hmac_secret(self) -> None:
        transport = MockFastTrackTransport(pr=self._base_pr(), check_runs=_all_green_checks())
        verdict = self._base_verdict()
        for bad_secret in ("", "   ", "\t\n", b"   "):
            with self.assertRaises(AutomergeError) as ctx:
                execute_serial_automerge(
                    transport=transport,
                    repo=self.REPO,
                    pr_number=self.PR_NUMBER,
                    verdict=verdict,
                    hmac_secret=bad_secret,
                    worker_session_id="w-1",
                    automerge_actor_id="41898282",
                )
            self.assertEqual(ctx.exception.code, "INVALID_VERDICT_PROVENANCE")
            self.assertEqual(transport.merge_calls, [])

    def test_cli_main_rejects_whitespace_only_hmac_secret(self) -> None:
        import json as _json
        import os as _os
        import tempfile as _tempfile
        from unittest import mock as _mock
        from scripts.ci.fast_track import serial_automerge_engine as _eng

        transport = MockFastTrackTransport(pr=self._base_pr(), check_runs=_all_green_checks())
        verdict = self._base_verdict()
        with _tempfile.TemporaryDirectory() as tmpdir:
            vpath = _os.path.join(tmpdir, "verdict.json")
            with open(vpath, "w", encoding="utf-8") as fh:
                _json.dump(verdict, fh)
            with _mock.patch.dict(
                _os.environ,
                {
                    "GITHUB_TOKEN": "ghs_test_token",
                    "FAST_TRACK_HMAC_SECRET": "   \t\n ",
                    "FAST_TRACK_RECEIPT_HMAC_SECRET": "",
                },
                clear=False,
            ), _mock.patch.object(_eng, "GitHubRestTransport", return_value=transport):
                with self.assertRaises(AutomergeError) as ctx:
                    _eng.main(
                        [
                            "--repo",
                            self.REPO,
                            "--pr-number",
                            str(self.PR_NUMBER),
                            "--verdict-path",
                            vpath,
                            "--worker-session-id",
                            "w-1",
                            "--automerge-actor-id",
                            "41898282",
                        ]
                    )
        self.assertEqual(ctx.exception.code, "INVALID_VERDICT_PROVENANCE")
        self.assertEqual(transport.merge_calls, [])

if __name__ == "__main__":
    unittest.main()
