"""Regression coverage recovered for main from PR #4328.

These cases were added to the large PR #4022 workflow test on the release
branch but are absent from the copy of that test file on main. Keep them in a
standalone module so the release-to-main promotion is additive and does not
re-open the old test-file conflict.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import threading
from typing import Any
import unittest
from urllib.parse import parse_qs, urlparse


REPO_ROOT = Path(__file__).resolve().parents[3]


class TestPR4328ReviewAndAckChannelRegressions(unittest.TestCase):
    def test_nondecision_comments_and_invalid_ack_channels_never_produce_approval(self) -> None:
        workflow = (REPO_ROOT / ".github/workflows/fast-track-automerge.yml").read_text(
            encoding="utf-8"
        )
        match = re.search(
            r"Verify verdict strong binding to Owner ACK run.*?python3 - <<'EOF'\n(.*?)\n\s*EOF",
            workflow,
            re.DOTALL,
        )
        self.assertIsNotNone(match, "Could not locate verdict binding snippet")
        raw_script = match.group(1)
        lines = raw_script.splitlines()
        non_empty = [line for line in lines if line.strip()]
        indent = min(len(line) - len(line.lstrip(" ")) for line in non_empty)
        script = "\n".join(line[indent:] if len(line) >= indent else "" for line in lines)

        head_sha = "a" * 40
        base_sha = "b" * 40
        state: dict[str, Any] = {
            "pr": {
                "state": "open",
                "base": {"ref": "release/2026-12-12", "sha": base_sha},
                "head": {"sha": head_sha},
            },
            "runs_pages": {
                1: [
                    {
                        "id": 777888999,
                        "created_at": "2026-12-13T10:00:00Z",
                        "pull_requests": [{"number": 4022}],
                    }
                ],
            },
            "reviews": [
                {"user": {"login": "owner-i"}, "state": "APPROVED", "commit_id": head_sha},
            ],
            "comments": [],
            "minimized": {},
        }

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, fmt: str, *args: Any) -> None:
                return

            def do_GET(self) -> None:
                if self.path == "/repos/oahcom/AiMemoryBrainArchitecture/pulls/4022":
                    payload = state["pr"]
                elif self.path.startswith(
                    "/repos/oahcom/AiMemoryBrainArchitecture/actions/workflows/"
                    "fast-track-owner-ack.yml/runs"
                ):
                    page = int(
                        parse_qs(urlparse(self.path).query).get("page", ["1"])[0]
                    )
                    payload = {"workflow_runs": state["runs_pages"].get(page, [])}
                elif self.path.startswith(
                    "/repos/oahcom/AiMemoryBrainArchitecture/pulls/4022/reviews"
                ):
                    payload = (
                        state["reviews"]
                        if "page=1" in self.path or "page=" not in self.path
                        else []
                    )
                elif self.path.startswith(
                    "/repos/oahcom/AiMemoryBrainArchitecture/issues/4022/comments"
                ):
                    payload = (
                        state["comments"]
                        if "page=1" in self.path or "page=" not in self.path
                        else []
                    )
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
                    request = json.loads(self.rfile.read(length).decode("utf-8"))
                    ids = (request.get("variables") or {}).get("ids") or []
                    nodes = [
                        {
                            "id": node_id,
                            "isMinimized": bool(state["minimized"].get(node_id, False)),
                        }
                        for node_id in ids
                    ]
                    body = json.dumps({"data": {"nodes": nodes}}).encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                    return
                self.send_response(404)
                self.end_headers()

        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            fresh_ack_ts = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
            verdict: dict[str, Any] = {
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
                verdict_file.write_text(json.dumps(verdict), encoding="utf-8")
                env = {
                    **os.environ,
                    "GITHUB_TOKEN": "tok",
                    "GITHUB_API_URL": f"http://127.0.0.1:{server.server_address[1]}",
                    "INPUT_REPO": "oahcom/AiMemoryBrainArchitecture",
                    "INPUT_BASE_BRANCH": "release/2026-12-12",
                    "RUN_EVENT": "pull_request",
                    "RUN_HEAD_SHA": head_sha,
                    "RUN_PR_NUMBERS": "[4022]",
                    "INPUT_PR_NUMBER": "4022",
                    "INPUT_ACK_RUN_ID": "777888999",
                    "VERDICT_PATH": str(verdict_file),
                }

                def run() -> subprocess.CompletedProcess[str]:
                    return subprocess.run(
                        [sys.executable, "-c", script],
                        cwd=tmpdir,
                        env=env,
                        capture_output=True,
                        text=True,
                        check=False,
                    )

                self.assertEqual(run().returncode, 0)

                # P1-1a: a later COMMENTED review is not a decision and must not
                # clear an existing CHANGES_REQUESTED veto.
                state["reviews"] = [
                    {"user": {"login": "owner-i"}, "state": "APPROVED", "commit_id": head_sha},
                    {"user": {"login": "owner-a"}, "state": "CHANGES_REQUESTED", "commit_id": head_sha},
                    {"user": {"login": "owner-a"}, "state": "COMMENTED", "commit_id": head_sha},
                ]
                veto = run()
                self.assertNotEqual(veto.returncode, 0)
                self.assertIn("CHANGES_REQUESTED", veto.stderr)

                # P1-1b: COMMENTED after an APPROVED review on the same head must
                # not overwrite the approval as if it were a decision review.
                state["reviews"] = [
                    {"user": {"login": "owner-i"}, "state": "APPROVED", "commit_id": head_sha},
                    {"user": {"login": "owner-i"}, "state": "COMMENTED", "commit_id": head_sha},
                ]
                approved = run()
                self.assertEqual(
                    approved.returncode,
                    0,
                    f"follow-up COMMENTED review changed the approval result: {approved.stderr}",
                )

                # P1-2: unknown, absent, and empty ack inputs must never
                # produce approval.
                for channel in ("", "unknown_channel", "manual_bypass", None):
                    bad_verdict = json.loads(json.dumps(verdict))
                    if channel is None:
                        del bad_verdict["acks"][0]["ack_channel"]
                    else:
                        bad_verdict["acks"][0]["ack_channel"] = channel
                    verdict_file.write_text(json.dumps(bad_verdict), encoding="utf-8")
                    invalid = run()
                    self.assertNotEqual(
                        invalid.returncode,
                        0,
                        f"ack_channel={channel!r} produced approval",
                    )
                    self.assertIn("ack_channel", invalid.stderr)

                # An approval claim cannot stand without at least one ack entry.
                empty_acks = json.loads(json.dumps(verdict))
                empty_acks["acks"] = []
                verdict_file.write_text(json.dumps(empty_acks), encoding="utf-8")
                no_acks = run()
                self.assertNotEqual(no_acks.returncode, 0, "empty acks produced approval")
                self.assertIn("non-empty acks", no_acks.stderr)
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
