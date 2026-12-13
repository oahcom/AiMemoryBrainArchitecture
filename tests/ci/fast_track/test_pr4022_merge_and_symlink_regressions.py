"""Regression tests for PR #4022 P0/P1 hardening fixes."""

from __future__ import annotations

import base64
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import threading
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


class TestPR4022MergeAndSymlinkRegressions(unittest.TestCase):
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
                now=datetime(2026, 12, 12, 12, 0, tzinfo=timezone.utc),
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
                    now=datetime(2026, 12, 12, 12, 0, tzinfo=timezone.utc),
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

        # Case C: GitHubRestTransport checks PR metadata & live ref before PUT /merge and parent after
        rest = serial_automerge_engine.GitHubRestTransport(token="tok")
        pr_meta_ok = (200, {"head": {"sha": head_sha}, "base": {"sha": base_sha, "ref": "release/2026-12-12"}})
        with mock.patch.object(
            rest,
            "_request",
            side_effect=[
                pr_meta_ok,
                (200, {"object": {"sha": drifted_base_sha}}),
            ],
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
            self.assertEqual(api_mock.call_count, 2)

        with mock.patch.object(
            rest,
            "_request",
            side_effect=[
                pr_meta_ok,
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
            put_call = api_mock2.call_args_list[2]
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
                        (200, {"head": {"sha": head_sha}, "base": {"sha": base_sha, "ref": base_branch or "release/2026-12-12"}}),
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
                    now=datetime(2026, 12, 12, 12, 0, tzinfo=timezone.utc),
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
            "+../02-domain-model/core.md\n"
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
                encoded = base64.b64encode(b"../02-domain-model/core.md").decode("ascii")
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
            "../02-domain-model/core.md",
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


    def test_p1_2_merge_pull_request_locks_base_and_head_before_put_merge_via_http(self) -> None:
        head_sha = "a" * 40
        base_sha = "b" * 40
        drifted_sha = "d" * 40
        merge_sha = "e" * 40
        state: dict[str, Any] = {
            "pr_head": head_sha,
            "pr_base": base_sha,
            "pr_base_ref": "release/2026-12-14",
            "ref_sha": base_sha,
            "pr_get_count": 0,
            "put_bodies": [],
        }

        class _Handler(BaseHTTPRequestHandler):
            def log_message(self, fmt: str, *args: Any) -> None:
                return

            def do_GET(self) -> None:
                if self.path == "/repos/oahcom/AiMemoryBrainArchitecture/pulls/4022":
                    state["pr_get_count"] += 1
                    payload = {"head": {"sha": state["pr_head"]}, "base": {"sha": state["pr_base"], "ref": state["pr_base_ref"]}}
                elif self.path == "/repos/oahcom/AiMemoryBrainArchitecture/git/ref/heads/release/2026-12-14":
                    payload = {"object": {"sha": state["ref_sha"]}}
                elif self.path == f"/repos/oahcom/AiMemoryBrainArchitecture/git/commits/{merge_sha}":
                    payload = {"parents": [{"sha": base_sha}, {"sha": head_sha}]}
                else:
                    self.send_response(404)
                    self.end_headers()
                    return
                body = json.dumps(payload).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_PUT(self) -> None:
                length = int(self.headers.get("Content-Length") or "0")
                raw = self.rfile.read(length).decode("utf-8")
                state["put_bodies"].append(json.loads(raw))
                body = json.dumps({"merged": True, "sha": merge_sha}).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            rest = serial_automerge_engine.GitHubRestTransport(
                token="tok",
                api_base_url=f"http://127.0.0.1:{server.server_address[1]}",
            )
            # 1) Base drift detected BEFORE PUT /merge even when base_branch is omitted
            state["ref_sha"] = drifted_sha
            with self.assertRaises(serial_automerge_engine.AutomergeError) as ctx_base:
                rest.merge_pull_request(
                    repo="oahcom/AiMemoryBrainArchitecture",
                    pr_number=4022,
                    expected_head_sha=head_sha,
                    expected_base_sha=base_sha,
                )
            self.assertEqual(ctx_base.exception.code, "BASE_SHA_MISMATCH")
            self.assertEqual(state["put_bodies"], [])

            # 2) Head drift detected BEFORE PUT /merge when expected_base_sha is omitted
            state["ref_sha"] = base_sha
            state["pr_head"] = drifted_sha
            with self.assertRaises(serial_automerge_engine.CasShaMismatchError):
                rest.merge_pull_request(
                    repo="oahcom/AiMemoryBrainArchitecture",
                    pr_number=4022,
                    expected_head_sha=head_sha,
                )
            self.assertEqual(state["put_bodies"], [])

            # 3) Base branch retarget detected BEFORE PUT /merge even when BOTH expected_base_sha and base_branch are passed
            state["pr_head"] = head_sha
            state["pr_base_ref"] = "main"
            prev_gets = state["pr_get_count"]
            with self.assertRaises(serial_automerge_engine.AutomergeError) as ctx_branch:
                rest.merge_pull_request(
                    repo="oahcom/AiMemoryBrainArchitecture",
                    pr_number=4022,
                    expected_head_sha=head_sha,
                    expected_base_sha=base_sha,
                    base_branch="release/2026-12-14",
                )
            self.assertEqual(ctx_branch.exception.code, "BASE_BRANCH_MISMATCH")
            self.assertEqual(state["pr_get_count"], prev_gets + 1)
            self.assertEqual(state["put_bodies"], [])

            # 4) Matching base, base_branch, and head reads PR metadata then sends PUT /merge with sha=head_sha
            state["pr_base_ref"] = "release/2026-12-14"
            prev_gets = state["pr_get_count"]
            res = rest.merge_pull_request(
                repo="oahcom/AiMemoryBrainArchitecture",
                pr_number=4022,
                expected_head_sha=head_sha,
                expected_base_sha=base_sha,
                base_branch="release/2026-12-14",
            )
            self.assertTrue(res["merged"])
            self.assertEqual(state["pr_get_count"], prev_gets + 1)
            self.assertEqual(len(state["put_bodies"]), 1)
            self.assertEqual(state["put_bodies"][0]["sha"], head_sha)
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
