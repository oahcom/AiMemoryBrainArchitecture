"""Regression tests for PR #4022 P0/P1 hardening fixes."""

from __future__ import annotations

import base64
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
import threading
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


class TestPR4022WorkflowAndAckRegressions(unittest.TestCase):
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
        self.assertIn("actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9 # v7.0.2", wf_text)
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
        state: dict[str, Any] = {
            "pr": {
                "state": "open",
                "base": {"ref": "release/2026-12-12", "sha": base_sha},
                "head": {"sha": head_sha},
            },
            "runs_pages": {
                1: [{"id": 777888999, "created_at": "2026-12-13T10:00:00Z", "pull_requests": [{"number": 4022}]}],
            },
            "reviews": [
                {"user": {"login": "owner-i"}, "state": "APPROVED", "commit_id": head_sha},
            ],
            "comments": [],
            "minimized": {},
        }

        class _Handler(BaseHTTPRequestHandler):
            def log_message(self, fmt: str, *args: Any) -> None:
                return

            def do_GET(self) -> None:
                if self.path == "/repos/oahcom/AiMemoryBrainArchitecture/pulls/4022":
                    payload = state["pr"]
                elif self.path.startswith("/repos/oahcom/AiMemoryBrainArchitecture/actions/workflows/fast-track-owner-ack.yml/runs"):
                    from urllib.parse import parse_qs, urlparse
                    page_num = int(parse_qs(urlparse(self.path).query).get("page", ["1"])[0])
                    payload = {"workflow_runs": state["runs_pages"].get(page_num, [])}
                elif self.path.startswith("/repos/oahcom/AiMemoryBrainArchitecture/pulls/4022/reviews"):
                    payload = state["reviews"] if "page=1" in self.path or "page=" not in self.path else []
                elif self.path.startswith("/repos/oahcom/AiMemoryBrainArchitecture/issues/4022/comments"):
                    payload = state["comments"] if "page=1" in self.path or "page=" not in self.path else []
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

            def do_POST(self) -> None:
                if self.path == "/graphql":
                    length = int(self.headers.get("Content-Length") or "0")
                    req_obj = json.loads(self.rfile.read(length).decode("utf-8"))
                    ids = (req_obj.get("variables") or {}).get("ids") or []
                    nodes = [{"id": nid, "isMinimized": bool(state["minimized"].get(nid, False))} for nid in ids]
                    body = json.dumps({"data": {"nodes": nodes}}).encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                    return
                self.send_response(404)
                self.end_headers()

        server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            from datetime import datetime, timedelta, timezone
            fresh_ack_ts = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
            expired_ack_ts = (datetime.now(timezone.utc) - timedelta(hours=169)).isoformat()
            future_ack_ts = (datetime.now(timezone.utc) + timedelta(minutes=30)).isoformat()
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
                "ack_ttl_hours": 168,
                "acks": [
                    {
                        "owner": "I",
                        "owner_login": "owner-i",
                        "ack_channel": "shared_account_approved_review",
                        "head_sha": head_sha,
                        "ack_timestamp": fresh_ack_ts,
                    },
                ],
            }
            with tempfile.TemporaryDirectory() as tmpdir:
                tmp = Path(tmpdir)
                verdict_file = tmp / "fast_track_ack_verdict.v1.json"
                verdict_file.write_text(json.dumps(verdict_obj), encoding="utf-8")
                base_env = {
                    **os.environ,
                    "GITHUB_TOKEN": "tok",
                    "GITHUB_API_URL": f"http://127.0.0.1:{server.server_address[1]}",
                    "INPUT_REPO": "oahcom/AiMemoryBrainArchitecture",
                    "INPUT_BASE_BRANCH": "release/2026-12-12",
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

                # Expired review ACK (>168h) rejected at automerge time
                verdict_obj["acks"][0]["ack_timestamp"] = expired_ack_ts
                verdict_file.write_text(json.dumps(verdict_obj), encoding="utf-8")
                r_expired_rev = subprocess.run(
                    [sys.executable, "-c", script],
                    cwd=tmpdir,
                    env={**base_env, "RUN_PR_NUMBERS": "[4022]"},
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertNotEqual(r_expired_rev.returncode, 0)
                self.assertIn("Expired ACK rejected at automerge time", r_expired_rev.stderr)

                # Future review ACK (>5m skew) rejected at automerge time
                verdict_obj["acks"][0]["ack_timestamp"] = future_ack_ts
                verdict_file.write_text(json.dumps(verdict_obj), encoding="utf-8")
                r_future_rev = subprocess.run(
                    [sys.executable, "-c", script],
                    cwd=tmpdir,
                    env={**base_env, "RUN_PR_NUMBERS": "[4022]"},
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertNotEqual(r_future_rev.returncode, 0)
                self.assertIn("Future ack_timestamp=", r_future_rev.stderr)

                # Restore fresh timestamp for subsequent checks
                verdict_obj["acks"][0]["ack_timestamp"] = fresh_ack_ts
                verdict_file.write_text(json.dumps(verdict_obj), encoding="utf-8")

                # P1-1: Replay rejected when newer fast-track-owner-ack run exists (including across pages > 100)
                state["runs_pages"] = {
                    1: [{"id": 777890000 - i, "pull_requests": [{"number": 9999}]} for i in range(100)],
                    2: [
                        {"id": 777889000, "pull_requests": [{"number": 4022}]},
                        {"id": 777888999, "created_at": "2026-12-13T10:00:00Z", "pull_requests": [{"number": 4022}]},
                    ],
                }
                r_stale_run = subprocess.run(
                    [sys.executable, "-c", script],
                    cwd=tmpdir,
                    env={**base_env, "RUN_PR_NUMBERS": "[4022]"},
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertNotEqual(r_stale_run.returncode, 0)
                self.assertIn("Stale ack_run_id replay rejected", r_stale_run.stderr)

                # P1-1b: Newer issue_comment run with empty pull_requests + newer PR comment activity rejects replay
                state["runs_pages"] = {
                    1: [
                        {"id": 777889100, "event": "issue_comment", "pull_requests": []},
                        {"id": 777888999, "created_at": "2026-12-13T10:00:00Z", "pull_requests": [{"number": 4022}]},
                    ],
                }
                state["comments"] = [
                    {"node_id": "IC_newer", "user": {"login": "owner-i"}, "body": "updated", "updated_at": "2026-12-13T10:05:00Z"},
                ]
                r_ic_stale = subprocess.run(
                    [sys.executable, "-c", script],
                    cwd=tmpdir,
                    env={**base_env, "RUN_PR_NUMBERS": "[4022]"},
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertNotEqual(r_ic_stale.returncode, 0)
                self.assertIn("Stale ack_run_id replay rejected", r_ic_stale.stderr)
                state["comments"] = []

                # Reset runs; test CHANGES_REQUESTED veto blocks replay
                state["runs_pages"] = {
                    1: [{"id": 777888999, "created_at": "2026-12-13T10:00:00Z", "pull_requests": [{"number": 4022}]}],
                }
                state["reviews"] = [
                    {"user": {"login": "owner-i"}, "state": "APPROVED", "commit_id": head_sha},
                    {"user": {"login": "owner-a"}, "state": "CHANGES_REQUESTED", "commit_id": head_sha},
                ]
                r_veto = subprocess.run(
                    [sys.executable, "-c", script],
                    cwd=tmpdir,
                    env={**base_env, "RUN_PR_NUMBERS": "[4022]"},
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertNotEqual(r_veto.returncode, 0)
                self.assertIn("CHANGES_REQUESTED", r_veto.stderr)

                # P1-1a: Non-decision COMMENTED review after CHANGES_REQUESTED must NOT clear veto
                state["reviews"] = [
                    {"user": {"login": "owner-i"}, "state": "APPROVED", "commit_id": head_sha},
                    {"user": {"login": "owner-a"}, "state": "CHANGES_REQUESTED", "commit_id": head_sha},
                    {"user": {"login": "owner-a"}, "state": "COMMENTED", "commit_id": head_sha},
                ]
                r_veto_commented = subprocess.run(
                    [sys.executable, "-c", script],
                    cwd=tmpdir,
                    env={**base_env, "RUN_PR_NUMBERS": "[4022]"},
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertNotEqual(r_veto_commented.returncode, 0)
                self.assertIn("CHANGES_REQUESTED", r_veto_commented.stderr)

                # P1-1b: Non-decision COMMENTED review after APPROVED on head_sha must NOT falsely reject approval
                state["reviews"] = [
                    {"user": {"login": "owner-i"}, "state": "APPROVED", "commit_id": head_sha},
                    {"user": {"login": "owner-i"}, "state": "COMMENTED", "commit_id": head_sha},
                ]
                r_approved_commented = subprocess.run(
                    [sys.executable, "-c", script],
                    cwd=tmpdir,
                    env={**base_env, "RUN_PR_NUMBERS": "[4022]"},
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(
                    r_approved_commented.returncode,
                    0,
                    f"Expected pass after follow-up COMMENTED review, stderr={r_approved_commented.stderr}",
                )

                # P1-2: Unknown or empty ack_channel must be rejected fail-closed (never rc=0)
                for bad_channel in ("", "unknown_channel", "manual_bypass"):
                    bad_verdict = json.loads(json.dumps(verdict_obj))
                    bad_verdict["acks"][0]["ack_channel"] = bad_channel
                    verdict_file.write_text(json.dumps(bad_verdict), encoding="utf-8")
                    r_bad_channel = subprocess.run(
                        [sys.executable, "-c", script],
                        cwd=tmpdir,
                        env={**base_env, "RUN_PR_NUMBERS": "[4022]"},
                        capture_output=True,
                        text=True,
                        check=False,
                    )
                    self.assertNotEqual(
                        r_bad_channel.returncode,
                        0,
                        f"Expected fail-closed rejection for ack_channel={bad_channel!r}",
                    )
                    self.assertIn("ack_channel", r_bad_channel.stderr)
                verdict_file.write_text(json.dumps(verdict_obj), encoding="utf-8")

                # Test review withdrawal (DISMISSED) blocks replay
                state["reviews"] = [
                    {"user": {"login": "owner-i"}, "state": "APPROVED", "commit_id": head_sha},
                    {"user": {"login": "owner-i"}, "state": "DISMISSED", "commit_id": head_sha},
                ]
                r_dismissed = subprocess.run(
                    [sys.executable, "-c", script],
                    cwd=tmpdir,
                    env={**base_env, "RUN_PR_NUMBERS": "[4022]"},
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertNotEqual(r_dismissed.returncode, 0)
                self.assertIn("Withdrawn/stale review ACK rejected", r_dismissed.stderr)

                # Test comment ACK withdrawal, exact source_node_id + payload digest binding, & issue_comment HEAD drift rejection
                import hashlib
                state["reviews"] = []
                valid_ack_payload = {
                    "schema_version": "owner_ack.v1",
                    "owner": "I",
                    "repo": "oahcom/AiMemoryBrainArchitecture",
                    "pr_number": 4022,
                    "head_sha": head_sha,
                    "owner_session_id": "11111111-2222-4333-8444-555555555555",
                    "owner_role": "owner",
                    "verdict": "approve",
                    "approved": True,
                }
                valid_ack_sha256 = hashlib.sha256(
                    json.dumps(valid_ack_payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
                ).hexdigest()
                valid_ack_body = f"<!-- AIMBA_OWNER_ACK {json.dumps(valid_ack_payload)} -->"
                decoy_comment_body = f"AIMBA_OWNER_ACK {head_sha} (invalid decoy)"

                verdict_obj["acks"] = [
                    {
                        "owner": "I",
                        "owner_login": "owner-i",
                        "owner_session_id": "11111111-2222-4333-8444-555555555555",
                        "owner_role": "owner",
                        "ack_channel": "shared_account_ratchet_comment",
                        "head_sha": head_sha,
                        "source_node_id": "IC_min_1",
                        "ack_payload_sha256": valid_ack_sha256,
                        "ack_timestamp": fresh_ack_ts,
                    },
                ]
                verdict_file.write_text(json.dumps(verdict_obj), encoding="utf-8")

                # Deleted original ACK comment rejected even when decoy comment by same author exists
                state["comments"] = [
                    {"node_id": "IC_decoy_2", "user": {"login": "owner-i"}, "body": decoy_comment_body, "updated_at": "2026-12-13T09:50:00Z"},
                ]
                state["minimized"] = {"IC_decoy_2": False}
                r_no_comment = subprocess.run(
                    [sys.executable, "-c", script],
                    cwd=tmpdir,
                    env={**base_env, "RUN_EVENT": "issue_comment", "RUN_PR_NUMBERS": "[4022]"},
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertNotEqual(r_no_comment.returncode, 0)
                self.assertIn("Withdrawn/stale comment ACK rejected", r_no_comment.stderr)

                # Dual-comment withdrawal: original ACK comment minimized while decoy by same author stays unminimized -> REJECTED
                state["comments"] = [
                    {"node_id": "IC_min_1", "user": {"login": "owner-i"}, "body": valid_ack_body, "updated_at": "2026-12-13T09:59:00Z"},
                    {"node_id": "IC_decoy_2", "user": {"login": "owner-i"}, "body": decoy_comment_body, "updated_at": "2026-12-13T09:50:00Z"},
                ]
                state["minimized"] = {"IC_min_1": True, "IC_decoy_2": False}
                r_minimized = subprocess.run(
                    [sys.executable, "-c", script],
                    cwd=tmpdir,
                    env={**base_env, "RUN_EVENT": "issue_comment", "RUN_PR_NUMBERS": "[4022]"},
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertNotEqual(r_minimized.returncode, 0)
                self.assertIn("Minimized/withdrawn comment ACK rejected", r_minimized.stderr)

                # Edited/tampered original ACK comment body rejected via payload digest mismatch
                state["comments"] = [
                    {"node_id": "IC_min_1", "user": {"login": "owner-i"}, "body": decoy_comment_body, "updated_at": "2026-12-13T09:59:00Z"},
                ]
                state["minimized"] = {"IC_min_1": False}
                r_tampered = subprocess.run(
                    [sys.executable, "-c", script],
                    cwd=tmpdir,
                    env={**base_env, "RUN_EVENT": "issue_comment", "RUN_PR_NUMBERS": "[4022]"},
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertNotEqual(r_tampered.returncode, 0)
                self.assertIn("Tampered/mismatched comment ACK payload rejected", r_tampered.stderr)

                # Non-minimized original ACK comment with matching structured payload succeeds
                state["comments"] = [
                    {"node_id": "IC_min_1", "user": {"login": "owner-i"}, "body": valid_ack_body, "updated_at": "2026-12-13T09:59:00Z"},
                    {"node_id": "IC_decoy_2", "user": {"login": "owner-i"}, "body": decoy_comment_body, "updated_at": "2026-12-13T09:50:00Z"},
                ]
                state["minimized"] = {"IC_min_1": False, "IC_decoy_2": False}
                r_comment_ok = subprocess.run(
                    [sys.executable, "-c", script],
                    cwd=tmpdir,
                    env={**base_env, "RUN_EVENT": "issue_comment", "RUN_PR_NUMBERS": "[4022]"},
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(r_comment_ok.returncode, 0, f"Expected pass, stderr={r_comment_ok.stderr}")

                # Expired comment ACK (>168h) rejected at automerge time
                verdict_obj["acks"][0]["ack_timestamp"] = expired_ack_ts
                verdict_file.write_text(json.dumps(verdict_obj), encoding="utf-8")
                r_expired_comment = subprocess.run(
                    [sys.executable, "-c", script],
                    cwd=tmpdir,
                    env={**base_env, "RUN_EVENT": "issue_comment", "RUN_PR_NUMBERS": "[4022]"},
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertNotEqual(r_expired_comment.returncode, 0)
                self.assertIn("Expired ACK rejected at automerge time", r_expired_comment.stderr)
                verdict_obj["acks"][0]["ack_timestamp"] = fresh_ack_ts
                verdict_file.write_text(json.dumps(verdict_obj), encoding="utf-8")

                # With live PR head moved, issue_comment replay fails even if old comment exists
                state["pr"]["head"]["sha"] = "c" * 40
                r_head_moved = subprocess.run(
                    [sys.executable, "-c", script],
                    cwd=tmpdir,
                    env={**base_env, "RUN_EVENT": "issue_comment", "RUN_PR_NUMBERS": "[4022]"},
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertNotEqual(r_head_moved.returncode, 0)
                self.assertIn("Stale ACK rejected", r_head_moved.stderr)
        finally:
            server.shutdown()
            server.server_close()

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
            now=FIXED_NOW,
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
            now=FIXED_NOW,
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
            now=FIXED_NOW,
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
            now=FIXED_NOW,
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

    def test_naive_ack_timestamp_rejected_in_owner_ack_core(self) -> None:
        from scripts.ci.fast_track.owner_ack_core import parse_iso_timestamp, validate_owner_acks
        from scripts.ci.fast_track.owner_ack_models import SessionIdentityRatchetContext

        with self.assertRaises(ValueError):
            parse_iso_timestamp("2026-12-10T11:00:00")

        head_sha = "a" * 40
        payload = {
            "schema_version": "owner_ack.v1",
            "owner": "I",
            "repo": "oahcom/AiMemoryBrainArchitecture",
            "pr_number": 4022,
            "head_sha": head_sha,
            "owner_session_id": "66666666-6666-4666-8666-666666666666",
            "owner_role": "chief-steward",
            "verdict": "approve",
            "approved": True,
            "ack_timestamp": "2026-12-10T11:00:00",
        }
        ratchet = SessionIdentityRatchetContext(
            worker_session_id="11111111-1111-4111-8111-111111111111",
            worker_login="oahcom",
            trusted_logins_by_owner={"I": frozenset({"oahcom"})},
        )
        verdict = validate_owner_acks(
            repo="oahcom/AiMemoryBrainArchitecture",
            pr_number=4022,
            head_sha=head_sha,
            head_commit_timestamp="2026-12-10T10:00:00Z",
            pr_author="oahcom",
            required_owners=["I"],
            reviews=[],
            comments=[
                {
                    "node_id": "IC_naive_1",
                    "user": {"login": "oahcom"},
                    "body": f"<!-- AIMBA_OWNER_ACK {json.dumps(payload)} -->",
                    "created_at": "2026-12-10T11:00:00Z",
                    "is_minimized": False,
                }
            ],
            ratchet_context=ratchet,
            now=parse_iso_timestamp("2026-12-10T12:00:00Z"),
        )
        self.assertFalse(verdict["eligible"])
        self.assertTrue(
            any("invalid_ack_timestamp" in str(f) for f in verdict["failures"]),
            f"Expected invalid_ack_timestamp failure, got {verdict['failures']!r}",
        )


if __name__ == "__main__":
    unittest.main()
