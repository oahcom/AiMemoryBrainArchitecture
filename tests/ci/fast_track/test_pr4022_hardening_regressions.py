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


class TestPR4022HardeningRegressions(unittest.TestCase):
    def test_p0_1_non_fast_track_pr_short_circuits_before_ratchet_and_graphql(self) -> None:
        pr_payload = {
            "labels": [{"name": "docs"}, {"name": "size/S"}],
            "base": {"ref": "release/2026-12-12", "sha": "b" * 40},
            "head": {"sha": "a" * 40},
            "user": {"login": "alice"},
        }
        with (
            mock.patch.object(
                owner_ack_validator,
                "_github_api_request",
                return_value=pr_payload,
            ) as req_mock,
            mock.patch.object(
                owner_ack_validator,
                "_github_api_paginate",
                side_effect=AssertionError("must not paginate non-fast-track PR"),
            ),
            mock.patch.object(
                owner_ack_validator,
                "_enrich_comments_minimized_via_graphql",
                side_effect=AssertionError("must not call GraphQL for non-fast-track PR"),
            ),
            mock.patch.object(
                owner_ack_validator,
                "_load_ratchet_context_from_github",
                side_effect=AssertionError("must not load ratchet context for non-fast-track PR"),
            ),
        ):
            ctx = owner_ack_validator._load_context_from_github(
                "oahcom/AiMemoryBrainArchitecture", 4022, "tok"
            )
            self.assertEqual(req_mock.call_count, 1)
            self.assertTrue(ctx["fast_track_skipped"])
            self.assertFalse(ctx["fast_track_opted_in"])

        with tempfile.TemporaryDirectory() as tmpdir:
            out_json = Path(tmpdir) / "verdict.json"
            with (
                mock.patch.object(
                    owner_ack_validator,
                    "_load_context_from_github",
                    return_value=ctx,
                ),
                mock.patch.dict(
                    os.environ,
                    {"GITHUB_TOKEN": "tok", "GITHUB_RUN_ID": "987654321"},
                    clear=False,
                ),
                mock.patch("sys.stdout", new_callable=io.StringIO),
            ):
                rc = owner_ack_validator.main(
                    [
                        "--repo",
                        "oahcom/AiMemoryBrainArchitecture",
                        "--pr-number",
                        "4022",
                        "--output-json",
                        str(out_json),
                        "--strict",
                    ]
                )
            self.assertEqual(rc, 0)
            verdict = json.loads(out_json.read_text(encoding="utf-8"))
            self.assertFalse(verdict["eligible"])
            self.assertEqual(verdict["failures"], ["fast_track_label_absent"])
            self.assertEqual(verdict["ack_run_id"], "987654321")

    def test_p0_2_train_verify_workflow_never_executes_untrusted_pr_head(self) -> None:
        wf_text = (
            REPO_ROOT / ".github" / "workflows" / "fast-track-train-verify.yml"
        ).read_text(encoding="utf-8")
        self.assertNotIn("_bootstrap_head", wf_text)
        self.assertIn("- 'release/*'", wf_text)
        self.assertIn("  verify-release-train:", wf_text)
        unit_block, verify_block = wf_text.split("  verify-release-train:", 1)
        self.assertIn("  fast-track-unit-tests:", unit_block)
        self.assertNotIn("secrets.", unit_block)
        self.assertIn("persist-credentials: false", unit_block)
        self.assertEqual(verify_block.count("uses: actions/checkout@"), 1)
        self.assertIn("ref: ${{ github.event.pull_request.base.sha || github.base_ref }}", verify_block)
        self.assertIn("github.base_ref == 'main' && startsWith(github.head_ref, 'release/')", verify_block)

    def test_p1_1_ack_run_id_emitted_and_verified_in_automerge_workflow(self) -> None:
        verdict = owner_ack_validator.validate_owner_acks(
            repo="oahcom/AiMemoryBrainArchitecture",
            pr_number=4022,
            base_branch="release/2026-12-12",
            base_sha="b" * 40,
            head_sha="a" * 40,
            head_commit_timestamp="2026-12-11T00:00:00Z",
            pr_author="alice",
            required_owners=["I"],
            reviews=[],
            comments=[],
            ack_run_id="123456789",
        )
        self.assertEqual(verdict["ack_run_id"], "123456789")

        wf_text = (
            REPO_ROOT / ".github" / "workflows" / "fast-track-automerge.yml"
        ).read_text(encoding="utf-8")
        self.assertIn("INPUT_ACK_RUN_ID", wf_text)
        self.assertIn('verdict.get("ack_run_id")', wf_text)
        self.assertIn("verdict_ack_run_id != expected_ack_run_id", wf_text)

    def test_p1_2_tests_owner_follows_release_owners_ssot(self) -> None:
        self.assertNotIn("tests", path_owner_resolver._SUPPLEMENTAL_DIRECTORY_OWNERS)
        cfg = json.loads(
            Path(path_owner_resolver.RELEASE_OWNERS_CONFIG_PATH).read_text(encoding="utf-8")
        )
        self.assertIn("tests/", cfg["owners"]["I"]["path_prefixes"])
        res = path_owner_resolver.resolve_owners_for_changes(["tests/unit/sample.py"])
        self.assertEqual(res.required_owners, ("I",))

    def test_p1_3_compensation_manifest_persisted_and_uploaded(self) -> None:
        manifest_payload = {
            "error": "receipt_persistence_failed",
            "pr_number": 4022,
            "merge_commit_sha": "c" * 40,
        }
        with tempfile.TemporaryDirectory() as tmpdir:
            verdict_path = Path(tmpdir) / "verdict.json"
            verdict_path.write_text(json.dumps({"eligible": True}), encoding="utf-8")
            comp_path = Path(tmpdir) / "nested" / "fast-track-compensation-manifest.json"
            with (
                mock.patch.object(
                    serial_automerge_engine,
                    "execute_serial_automerge",
                    side_effect=serial_automerge_engine.ReceiptPersistenceError(
                        "push failed",
                        compensation_manifest=manifest_payload,
                    ),
                ),
                mock.patch.dict(
                    os.environ,
                    {
                        "GITHUB_TOKEN": "tok",
                        "FAST_TRACK_HMAC_SECRET": "x" * 64,
                    },
                    clear=False,
                ),
                mock.patch("sys.stderr", new_callable=io.StringIO),
            ):
                rc = serial_automerge_engine.main(
                    [
                        "--repo",
                        "oahcom/AiMemoryBrainArchitecture",
                        "--pr-number",
                        "4022",
                        "--verdict-path",
                        str(verdict_path),
                        "--worker-session-id",
                        "11111111-1111-4111-8111-111111111111",
                        "--automerge-actor-id",
                        "41898282",
                        "--compensation-manifest-path",
                        str(comp_path),
                    ]
                )
            self.assertEqual(rc, 1)
            self.assertTrue(comp_path.exists())
            saved = json.loads(comp_path.read_text(encoding="utf-8"))
            self.assertEqual(saved, manifest_payload)

        wf_text = (
            REPO_ROOT / ".github" / "workflows" / "fast-track-automerge.yml"
        ).read_text(encoding="utf-8")
        self.assertIn("COMPENSATION_MANIFEST_PATH: fast-track-compensation-manifest.json", wf_text)
        self.assertIn('--compensation-manifest-path "$COMPENSATION_MANIFEST_PATH"', wf_text)
        self.assertIn("actions/upload-artifact@65c4c4a1ddee5b72f698fdd19549f0f0fb45cf08 # v4", wf_text)
        self.assertIn("path: fast-track-compensation-manifest.json", wf_text)

    def test_p1_4_empty_run_pr_numbers_fails_closed_in_automerge_workflow(self) -> None:
        wf_text = (
            REPO_ROOT / ".github" / "workflows" / "fast-track-automerge.yml"
        ).read_text(encoding="utf-8")
        match = re.search(
            r"Verify verdict strong binding to Owner ACK run.*?python3 - <<'EOF'\n(.*?)\n\s*EOF",
            wf_text,
            re.DOTALL,
        )
        self.assertIsNotNone(match, "Could not locate verdict binding python snippet in workflow")
        raw_script = match.group(1)
        lines = raw_script.splitlines()
        non_empty = [ln for ln in lines if ln.strip()]
        indent = min(len(ln) - len(ln.lstrip(" ")) for ln in non_empty)
        script = "\n".join(ln[indent:] if len(ln) >= indent else "" for ln in lines)

        head_sha = "a" * 40
        base_sha = "b" * 40
        verdict_obj = {
            "schema_version": "fast_track_ack_verdict.v1",
            "fast_track_status": "FAST_TRACK_ELIGIBLE",
            "eligible": True,
            "repo": "oahcom/AiMemoryBrainArchitecture",
            "pr_number": 4022,
            "base_branch": "release/2026-12-12",
            "base_sha": base_sha,
            "head_sha": head_sha,
            "ack_run_id": "777888999",
        }
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            verdict_file = tmp / "fast_track_ack_verdict.v1.json"
            verdict_file.write_text(json.dumps(verdict_obj), encoding="utf-8")
            base_env = {
                **os.environ,
                "RUN_EVENT": "pull_request",
                "RUN_HEAD_SHA": head_sha,
                "RUN_PR_NUMBERS": "[]",
                "INPUT_PR_NUMBER": "4022",
                "INPUT_ACK_RUN_ID": "777888999",
                "VERDICT_PATH": str(verdict_file),
            }
            for bad_pr_list in ("[]", "[9999]", "[true]"):
                res = subprocess.run(
                    [sys.executable, "-c", script],
                    cwd=tmpdir,
                    env={**base_env, "RUN_PR_NUMBERS": bad_pr_list},
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertNotEqual(
                    res.returncode,
                    0,
                    f"Expected fail-closed for RUN_PR_NUMBERS={bad_pr_list}, stdout={res.stdout}",
                )
                self.assertIn("Cross-PR/unbound artifact rejected", res.stderr)

            ok_res = subprocess.run(
                [sys.executable, "-c", script],
                cwd=tmpdir,
                env={**base_env, "RUN_PR_NUMBERS": "[4022]"},
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(ok_res.returncode, 0, f"Expected pass, stderr={ok_res.stderr}")

    def test_p1_5_ack_replay_rejected_across_pr_bool_and_head_sha(self) -> None:
        head_sha = "a" * 40
        stale_sha = "f" * 40
        sid = "22222222-2222-4222-8222-222222222222"

        def _make_review(pr_val: object, sha_val: str, repo_val: str = "oahcom/AiMemoryBrainArchitecture") -> dict[str, object]:
            payload = {
                "owner": "I",
                "repo": repo_val,
                "pr_number": pr_val,
                "head_sha": sha_val,
                "owner_session_id": sid,
                "owner_role": "owner:I",
                "ack_timestamp": "2026-12-12T08:00:00Z",
            }
            return {
                "id": 101,
                "user": {"login": "reviewer-i"},
                "state": "APPROVED",
                "commit_id": head_sha,
                "submitted_at": "2026-12-12T08:00:00Z",
                "body": f"<!-- AIMBA_OWNER_ACK {json.dumps(payload)} -->",
            }

        ratchet_ctx = owner_ack_validator.SessionIdentityRatchetContext(
            trusted_logins_by_owner={"I": frozenset({"reviewer-i"})},
            allowed_roles_by_owner={"I": frozenset({"owner:i"})},
        )
        # Cross-PR replay (#4021 replayed on #4022)
        v_cross_pr = owner_ack_validator.validate_owner_acks(
            repo="oahcom/AiMemoryBrainArchitecture",
            pr_number=4022,
            base_branch="release/2026-12-12",
            base_sha="b" * 40,
            head_sha=head_sha,
            head_commit_timestamp="2026-12-12T07:00:00Z",
            pr_author="alice",
            required_owners=["I"],
            reviews=[_make_review(4021, head_sha)],
            comments=[],
            ratchet_context=ratchet_ctx,
        )
        self.assertFalse(v_cross_pr["eligible"])
        self.assertIn("owner:I:pr_number_mismatch", v_cross_pr["failures"])

        # Boolean spoofing (True == 1 in Python)
        v_bool_pr = owner_ack_validator.validate_owner_acks(
            repo="oahcom/AiMemoryBrainArchitecture",
            pr_number=1,
            base_branch="release/2026-12-12",
            base_sha="b" * 40,
            head_sha=head_sha,
            head_commit_timestamp="2026-12-12T07:00:00Z",
            pr_author="alice",
            required_owners=["I"],
            reviews=[_make_review(True, head_sha)],
            comments=[],
            ratchet_context=ratchet_ctx,
        )
        self.assertFalse(v_bool_pr["eligible"])
        self.assertIn("owner:I:pr_number_mismatch", v_bool_pr["failures"])

        # Stale head_sha replay
        v_stale = owner_ack_validator.validate_owner_acks(
            repo="oahcom/AiMemoryBrainArchitecture",
            pr_number=4022,
            base_branch="release/2026-12-12",
            base_sha="b" * 40,
            head_sha=head_sha,
            head_commit_timestamp="2026-12-12T07:00:00Z",
            pr_author="alice",
            required_owners=["I"],
            reviews=[_make_review(4022, stale_sha)],
            comments=[],
            ratchet_context=ratchet_ctx,
        )
        self.assertFalse(v_stale["eligible"])
        self.assertIn("owner:I:head_sha_mismatch", v_stale["failures"])

        # Valid ACK carries pr_number and repo; tampered ACK rejected by receipt_signer
        v_ok = owner_ack_validator.validate_owner_acks(
            repo="oahcom/AiMemoryBrainArchitecture",
            pr_number=4022,
            base_branch="release/2026-12-12",
            base_sha="b" * 40,
            head_sha=head_sha,
            head_commit_timestamp="2026-12-12T07:00:00Z",
            pr_author="alice",
            required_owners=["I"],
            reviews=[_make_review(4022, head_sha)],
            comments=[],
            ratchet_context=ratchet_ctx,
        )
        self.assertTrue(v_ok["eligible"])
        self.assertEqual(v_ok["acks"][0]["pr_number"], 4022)
        self.assertEqual(v_ok["acks"][0]["repo"], "oahcom/AiMemoryBrainArchitecture")

        tampered_acks = [{**v_ok["acks"][0], "pr_number": 4021}]
        with self.assertRaises(receipt_signer.ReceiptError):
            receipt_signer._validate_owner_coverage(
                ["I"],
                tampered_acks,
                head_sha,
                expected_pr_number=4022,
                expected_repo="oahcom/AiMemoryBrainArchitecture",
            )

    def test_p1_6_non_atomic_base_sha_merge_race_toctou_rejected(self) -> None:
        head_sha = "a" * 40
        base_sha = "b" * 40
        drifted_base_sha = "d" * 40
        merge_sha = "c" * 40
        verdict = {
            "schema_version": "fast_track_ack_verdict.v1",
            "fast_track_status": "FAST_TRACK_ELIGIBLE",
            "eligible": True,
            "fast_track_eligible": True,
            "repo": "oahcom/AiMemoryBrainArchitecture",
            "pr_number": 4022,
            "base_branch": "release/2026-12-12",
            "base_sha": base_sha,
            "head_sha": head_sha,
            "required_owners": ["owner:I"],
            "acks": [
                {
                    "owner": "I",
                    "repo": "oahcom/AiMemoryBrainArchitecture",
                    "pr_number": 4022,
                    "owner_login": "reviewer-i",
                    "owner_session_id": "22222222-2222-4222-8222-222222222222",
                    "head_sha": head_sha,
                    "approved": True,
                }
            ],
        }

        # Case A: base_sha drifts between initial check and pre-merge re-check
        class _PreMergeDriftTransport:
            def __init__(self) -> None:
                self.pr_calls = 0
                self.merge_called = False

            def get_pull_request(self, repo: str, pr_number: int) -> dict[str, object]:
                self.pr_calls += 1
                cur_base = base_sha if self.pr_calls == 1 else drifted_base_sha
                return {
                    "number": pr_number,
                    "state": "open",
                    "draft": False,
                    "merged": False,
                    "mergeable": "MERGEABLE",
                    "base_branch": "release/2026-12-12",
                    "base_sha": cur_base,
                    "head_sha": head_sha,
                    "labels": ["fast-track"],
                }

            def list_pull_request_files(self, repo: str, pr_number: int) -> list[dict[str, object]]:
                return [{"filename": "scripts/ci/sample.py", "status": "modified"}]

            def list_check_runs(self, repo: str, head_sha: str) -> list[dict[str, object]]:
                return [
                    {"name": name, "status": "completed", "conclusion": "success"}
                    for name in serial_automerge_engine.REQUIRED_CI_CHECKS
                ]

            def merge_pull_request(
                self,
                repo: str,
                pr_number: int,
                *,
                expected_head_sha: str,
                expected_base_sha: str | None = None,
                base_branch: str | None = None,
                merge_method: str = "squash",
                commit_title: str | None = None,
                commit_message: str | None = None,
            ) -> dict[str, object]:
                self.merge_called = True
                return {"merged": True, "sha": merge_sha, "parent_sha": base_sha}

            def compute_expected_patch_id(
                self,
                repo: str,
                pr_number: int,
                *,
                base_sha: str,
                head_sha: str,
                merge_commit_sha: str | None = None,
            ) -> str:
                return "1" * 40

            def persist_receipt_ref(
                self,
                repo: str,
                *,
                ref_name: str,
                receipt_json: str,
                commit_message: str,
            ) -> str:
                return "e" * 40

        t_drift = _PreMergeDriftTransport()
        with self.assertRaises(serial_automerge_engine.AutomergeError) as ctx_drift:
            serial_automerge_engine.execute_serial_automerge(
                repo="oahcom/AiMemoryBrainArchitecture",
                pr_number=4022,
                verdict=verdict,
                hmac_secret="x" * 64,
                worker_session_id="11111111-1111-4111-8111-111111111111",
                automerge_actor_id="41898282",
                transport=t_drift,
            )
        self.assertEqual(ctx_drift.exception.code, "BASE_SHA_MISMATCH")
        self.assertFalse(t_drift.merge_called)

        # Case B: post-merge commit parent_sha != verified base_sha -> BASE_SHA_RACE_DETECTED
        class _PostMergeRaceTransport(_PreMergeDriftTransport):
            def get_pull_request(self, repo: str, pr_number: int) -> dict[str, object]:
                return {
                    "number": pr_number,
                    "state": "open",
                    "draft": False,
                    "merged": False,
                    "mergeable": "MERGEABLE",
                    "base_branch": "release/2026-12-12",
                    "base_sha": base_sha,
                    "head_sha": head_sha,
                    "labels": ["fast-track"],
                }

            def merge_pull_request(
                self,
                repo: str,
                pr_number: int,
                *,
                expected_head_sha: str,
                expected_base_sha: str | None = None,
                base_branch: str | None = None,
                merge_method: str = "squash",
                commit_title: str | None = None,
                commit_message: str | None = None,
            ) -> dict[str, object]:
                self.merge_called = True
                return {"merged": True, "sha": merge_sha, "parent_sha": drifted_base_sha}

        t_race = _PostMergeRaceTransport()
        with tempfile.TemporaryDirectory() as tmpdir:
            race_manifest_path = Path(tmpdir) / "recovery" / "base_race_manifest.json"
            with self.assertRaises(serial_automerge_engine.ReceiptPersistenceError) as ctx_race:
                serial_automerge_engine.execute_serial_automerge(
                    repo="oahcom/AiMemoryBrainArchitecture",
                    pr_number=4022,
                    verdict=verdict,
                    hmac_secret="x" * 64,
                    worker_session_id="11111111-1111-4111-8111-111111111111",
                    automerge_actor_id="41898282",
                    transport=t_race,
                    compensation_manifest_path=race_manifest_path,
                )
            self.assertEqual(ctx_race.exception.code, "BASE_SHA_RACE_DETECTED")
            self.assertTrue(race_manifest_path.is_file())
            persisted = json.loads(race_manifest_path.read_text(encoding="utf-8"))
            self.assertEqual(persisted["reason"], "BASE_SHA_RACE_DETECTED")
            self.assertEqual(persisted["pr_number"], 4022)
            self.assertEqual(persisted["merge_sha"], merge_sha)
            self.assertEqual(persisted["expected_base_sha"], base_sha)
            self.assertEqual(persisted["actual_parent_sha"], drifted_base_sha)
            self.assertEqual(persisted["head_sha"], head_sha)
            self.assertEqual(ctx_race.exception.compensation_manifest["merge_sha"], merge_sha)

        # Case C: GitHubRestTransport checks live ref before PUT /merge and parent after
        rest = serial_automerge_engine.GitHubRestTransport(token="tok")
        with mock.patch.object(
            rest,
            "_request",
            return_value=(200, {"object": {"sha": drifted_base_sha}}),
        ) as api_mock:
            with self.assertRaises(serial_automerge_engine.AutomergeError) as ctx_rest:
                rest.merge_pull_request(
                    repo="oahcom/AiMemoryBrainArchitecture",
                    pr_number=4022,
                    expected_head_sha=head_sha,
                    expected_base_sha=base_sha,
                    base_branch="release/2026-12-12",
                )
            self.assertEqual(ctx_rest.exception.code, "BASE_SHA_MISMATCH")
            self.assertEqual(api_mock.call_count, 1)

        with mock.patch.object(
            rest,
            "_request",
            side_effect=[
                (200, {"object": {"sha": base_sha}}),
                (200, {"merged": True, "sha": merge_sha}),
                (200, {"parents": [{"sha": drifted_base_sha}, {"sha": head_sha}]}),
            ],
        ) as api_mock2:
            with self.assertRaises(serial_automerge_engine.AutomergeError) as ctx_rest2:
                rest.merge_pull_request(
                    repo="oahcom/AiMemoryBrainArchitecture",
                    pr_number=4022,
                    expected_head_sha=head_sha,
                    expected_base_sha=base_sha,
                    base_branch="release/2026-12-12",
                )
            self.assertEqual(ctx_rest2.exception.code, "BASE_SHA_RACE_DETECTED")
            put_call = api_mock2.call_args_list[1]
            self.assertEqual(put_call.args[0], "PUT")
            self.assertEqual(put_call.kwargs["body"]["sha"], head_sha)

        # Case D: PUT /merge succeeds but GET /git/commits/{merge_sha} fails transiently ->
        # fail-closed ReceiptPersistenceError(code="POST_MERGE_PARENT_LOOKUP_FAILED") with persisted manifest & no receipt
        class _PostMergeParentLookupFailTransport(_PostMergeRaceTransport):
            def __init__(self) -> None:
                super().__init__()
                self.receipt_persisted = False
                self._rest = serial_automerge_engine.GitHubRestTransport(token="tok")

            def merge_pull_request(
                self,
                repo: str,
                pr_number: int,
                *,
                expected_head_sha: str,
                expected_base_sha: str | None = None,
                base_branch: str | None = None,
                merge_method: str = "squash",
                commit_title: str | None = None,
                commit_message: str | None = None,
            ) -> dict[str, object]:
                self.merge_called = True
                with mock.patch.object(
                    self._rest,
                    "_request",
                    side_effect=[
                        (200, {"object": {"sha": base_sha}}),
                        (200, {"merged": True, "sha": merge_sha}),
                        serial_automerge_engine.AutomergeError(
                            "GITHUB_API_HTTP_503", "HTTP 503 Service Unavailable"
                        ),
                    ],
                ):
                    return self._rest.merge_pull_request(
                        repo,
                        pr_number,
                        expected_head_sha=expected_head_sha,
                        expected_base_sha=expected_base_sha,
                        base_branch=base_branch,
                        merge_method=merge_method,
                        commit_title=commit_title,
                        commit_message=commit_message,
                    )

            def persist_receipt_ref(
                self,
                repo: str,
                *,
                ref_name: str,
                receipt_json: str,
                commit_message: str,
            ) -> str:
                self.receipt_persisted = True
                return "e" * 40

        t_lookup_fail = _PostMergeParentLookupFailTransport()
        with tempfile.TemporaryDirectory() as tmpdir:
            lookup_manifest_path = Path(tmpdir) / "recovery" / "parent_lookup_failed.json"
            with self.assertRaises(serial_automerge_engine.ReceiptPersistenceError) as ctx_lookup:
                serial_automerge_engine.execute_serial_automerge(
                    repo="oahcom/AiMemoryBrainArchitecture",
                    pr_number=4022,
                    verdict=verdict,
                    hmac_secret="x" * 64,
                    worker_session_id="11111111-1111-4111-8111-111111111111",
                    automerge_actor_id="41898282",
                    transport=t_lookup_fail,
                    compensation_manifest_path=lookup_manifest_path,
                )
            self.assertEqual(ctx_lookup.exception.code, "POST_MERGE_PARENT_LOOKUP_FAILED")
            self.assertNotEqual(ctx_lookup.exception.code, "BASE_SHA_RACE_DETECTED")
            self.assertFalse(t_lookup_fail.receipt_persisted)
            self.assertTrue(lookup_manifest_path.is_file())
            persisted_lookup = json.loads(lookup_manifest_path.read_text(encoding="utf-8"))
            self.assertEqual(persisted_lookup["reason"], "POST_MERGE_PARENT_LOOKUP_FAILED")
            self.assertEqual(persisted_lookup["parent_verification_status"], "incomplete")
            self.assertEqual(persisted_lookup["pr_number"], 4022)
            self.assertEqual(persisted_lookup["merge_sha"], merge_sha)
            self.assertEqual(persisted_lookup["merge_commit_sha"], merge_sha)
            self.assertEqual(persisted_lookup["expected_base_sha"], base_sha)
            self.assertIsNone(persisted_lookup["actual_parent_sha"])
            self.assertEqual(persisted_lookup["head_sha"], head_sha)
            self.assertIn("503", persisted_lookup["error"])

    def test_p1_7_symlink_owner_validation_bypass_fails_closed(self) -> None:
        # 1. Symlink escaping repo root
        with self.assertRaises(path_owner_resolver.PathResolutionError):
            path_owner_resolver.resolve_owners_for_changes(
                [{"filename": "scripts/ci/evil_link", "mode": "120000", "symlink_target": "../../../../etc/passwd"}]
            )

        # 2. Absolute symlink target
        with self.assertRaises(path_owner_resolver.PathResolutionError):
            path_owner_resolver.resolve_owners_for_changes(
                [{"filename": "scripts/ci/abs_link", "mode": "120000", "symlink_target": "/etc/passwd"}]
            )

        # 3. Symlink mode 120000 without target metadata
        with self.assertRaises(path_owner_resolver.PathResolutionError):
            path_owner_resolver.resolve_owners_for_changes(
                [{"filename": "scripts/ci/blind_link", "mode": "120000"}]
            )

        # 4. Patch-based symlink crossing Owner boundary (scripts/ [I] -> 09-security-governance/ [different])
        cross_owner_patch = (
            "new file mode 120000\n"
            "@@ -0,0 +1 @@\n"
            "+../09-security-governance/policy.md\n"
            "\\ No newline at end of file"
        )
        with self.assertRaises(path_owner_resolver.PathResolutionError):
            path_owner_resolver.resolve_owners_for_changes(
                [{"filename": "scripts/sneaky_link.md", "patch": cross_owner_patch}]
            )

        # 5. Patch-based symlink targeting forbidden crates/ or fast-track workflow
        for forbidden_target in ("../crates/core/src/lib.rs", "../.github/workflows/fast-track-automerge.yml"):
            bad_patch = f"new file mode 120000\n@@ -0,0 +1 @@\n+{forbidden_target}"
            with self.assertRaises(path_owner_resolver.PathResolutionError):
                path_owner_resolver.resolve_owners_for_changes(
                    [{"filename": "scripts/bad_link", "patch": bad_patch}]
                )

        # 6. On-disk symlink parent directory / escaping symlink via repo_root
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir) / "repo"
            outside = Path(tmpdir) / "outside"
            (root / "scripts").mkdir(parents=True)
            outside.mkdir()
            (outside / "secret.txt").write_text("top-secret", encoding="utf-8")
            os.symlink(str(outside), str(root / "scripts" / "escape_dir"))
            with self.assertRaises(path_owner_resolver.PathResolutionError):
                path_owner_resolver.resolve_owners_for_changes(
                    ["scripts/escape_dir/secret.txt"],
                    repo_root=root,
                )

        # 7. Intra-owner safe symlink (scripts/a.py -> b.py, both Owner I) succeeds
        safe_res = path_owner_resolver.resolve_owners_for_changes(
            [{"filename": "tests/unit/safe_link.py", "mode": "120000", "symlink_target": "other.py"}]
        )
        self.assertEqual(safe_res.required_owners, ("I",))


    def test_p1_8_github_api_adapter_enriches_symlink_from_git_tree_when_patch_absent(self) -> None:
        head_sha = "c" * 40
        base_sha = "d" * 40
        blob_sha = "e" * 40
        pr_payload = {
            "labels": [{"name": "fast-track"}],
            "base": {"ref": "release/2026-12-12", "sha": base_sha},
            "head": {"sha": head_sha},
            "user": {"login": "alice"},
            "changed_files": 1,
        }
        files_payload = [
            {
                "filename": "scripts/sneaky_link.md",
                "previous_filename": None,
                "status": "added",
                "patch": None,
            }
        ]

        def fake_request(url: str, token: str):
            if url.endswith("/pulls/4022"):
                return pr_payload
            if url.endswith(f"/commits/{head_sha}"):
                return {
                    "commit": {"committer": {"date": "2026-12-12T10:00:00Z"}},
                    "author": {"login": "alice"},
                    "committer": {"login": "alice"},
                }
            if f"/git/trees/{head_sha}?recursive=1" in url:
                return {
                    "truncated": False,
                    "tree": [
                        {
                            "path": "scripts/sneaky_link.md",
                            "mode": "120000",
                            "type": "blob",
                            "sha": blob_sha,
                        }
                    ],
                }
            if url.endswith(f"/git/blobs/{blob_sha}"):
                encoded = base64.b64encode(b"../09-security-governance/policy.md").decode("ascii")
                return {"encoding": "base64", "content": encoded}
            raise AssertionError(f"Unexpected URL: {url}")

        def fake_paginate(url: str, token: str, **kwargs):
            if "/files?" in url:
                return files_payload
            return []

        with (
            mock.patch.object(owner_ack_validator, "_github_api_request", side_effect=fake_request),
            mock.patch.object(owner_ack_validator, "_github_api_paginate", side_effect=fake_paginate),
            mock.patch.object(owner_ack_validator, "_github_api_get_text", return_value=""),
            mock.patch.object(owner_ack_validator, "_load_ratchet_context_from_github", return_value={}),
        ):
            ctx = owner_ack_validator._load_context_from_github(
                "oahcom/AiMemoryBrainArchitecture", 4022, "tok"
            )

        self.assertEqual(ctx["changed_files"][0]["mode"], "120000")
        self.assertEqual(
            ctx["changed_files"][0]["symlink_target"],
            "../09-security-governance/policy.md",
        )
        with self.assertRaises(path_owner_resolver.PathResolutionError):
            path_owner_resolver.resolve_owners_for_changes(ctx["changed_files"])

    def test_p1_8_github_api_adapter_intra_owner_symlink_and_fail_closed_tree_errors(self) -> None:
        head_sha = "a" * 40
        blob_sha = "b" * 40
        files_data = [{"filename": "tests/unit/safe_link.py", "status": "modified", "patch": "truncated"}]

        def ok_request(url: str, token: str):
            if "/git/trees/" in url:
                return {
                    "truncated": False,
                    "tree": [{"path": "tests/unit/safe_link.py", "mode": "120000", "sha": blob_sha}],
                }
            if f"/git/blobs/{blob_sha}" in url:
                return {"encoding": "base64", "content": base64.b64encode(b"other.py").decode("ascii")}
            raise AssertionError(f"Unexpected URL: {url}")

        with mock.patch.object(owner_ack_validator, "_github_api_request", side_effect=ok_request):
            enriched = owner_ack_validator._enrich_changed_files_with_git_tree(
                "oahcom/AiMemoryBrainArchitecture", head_sha, files_data, "tok"
            )
        res = path_owner_resolver.resolve_owners_for_changes(enriched)
        self.assertEqual(res.required_owners, ("I",))

        # Fail-closed when tree entry is missing
        with mock.patch.object(
            owner_ack_validator,
            "_github_api_request",
            return_value={"truncated": False, "tree": []},
        ):
            with self.assertRaises(owner_ack_validator.GitHubContextError):
                owner_ack_validator._enrich_changed_files_with_git_tree(
                    "oahcom/AiMemoryBrainArchitecture", head_sha, files_data, "tok"
                )

        # Fail-closed when symlink blob is empty
        def empty_blob_req(url: str, token: str):
            if "/git/trees/" in url:
                return {
                    "truncated": False,
                    "tree": [{"path": "tests/unit/safe_link.py", "mode": "120000", "sha": blob_sha}],
                }
            return {"encoding": "base64", "content": base64.b64encode(b"   ").decode("ascii")}

        with mock.patch.object(owner_ack_validator, "_github_api_request", side_effect=empty_blob_req):
            with self.assertRaises(owner_ack_validator.GitHubContextError):
                owner_ack_validator._enrich_changed_files_with_git_tree(
                    "oahcom/AiMemoryBrainArchitecture", head_sha, files_data, "tok"
                )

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



class TestSerialAutomergeModuleSplit(unittest.TestCase):
    """Ensure automerge_validators split preserves facade exports and <1000-line ceiling."""

    def test_facade_reexports_match_validators_module(self) -> None:
        from scripts.ci.fast_track import automerge_validators as av
        from scripts.ci.fast_track import serial_automerge_engine as sae

        for name in (
            "ACK_VERDICT_SCHEMA_VERSION",
            "BLOCKING_LABELS",
            "DEFAULT_RECEIPT_TTL_SECONDS",
            "REQUIRED_CI_CHECKS",
            "AutomergeError",
            "AutomergeResult",
            "CasShaMismatchError",
            "ReceiptPersistenceError",
            "build_receipt_ref",
            "validate_ack_verdict",
            "validate_pr_changed_files_for_fast_track",
            "validate_pr_state",
            "validate_required_ci_checks",
        ):
            self.assertIs(getattr(sae, name), getattr(av, name))

    def test_all_fast_track_production_modules_under_1000_lines(self) -> None:
        fast_track_dir = Path(__file__).resolve().parents[3] / "scripts" / "ci" / "fast_track"
        for py_file in sorted(fast_track_dir.glob("*.py")):
            line_count = len(py_file.read_text(encoding="utf-8").splitlines())
            self.assertLess(
                line_count,
                1000,
                f"{py_file.name} has {line_count} lines (must be < 1000)",
            )


if __name__ == "__main__":
    unittest.main()
