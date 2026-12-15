"""Unit tests for scripts.ci.fast_track.owner_ack_validator (stdlib unittest)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
import os
import tempfile
import unittest
import urllib.error
from unittest import mock

from scripts.ci.fast_track.owner_ack_validator import (
    ACK_TTL_HOURS,
    IDEMPOTENT_COMMENT_MARKER,
    STATUS_ELIGIBLE,
    STATUS_FALLBACK,
    GitHubContextError,
    SessionIdentityRatchetContext,
    _load_context_from_github,
    _load_ratchet_context_from_github,
    _parse_session_ratchet_yaml,
    compute_semantic_patch_hash,
    detect_semantic_diff_drift,
    main as cli_main,
    render_status_markdown,
    validate_owner_acks,
)
from tests.ci.fast_track.test_owner_ack_validator import (
    _base_ratchet_ctx,
    _make_ack_comment_body,
)

from tests.ci.fast_track._owner_ack_test_helpers import (
    ACK_TS,
    ALT_SHA,
    BASE_BRANCH,
    BASE_SHA,
    EVAL_NOW,
    HEAD_SHA,
    HEAD_TS,
    PR_NUMBER,
    REPO,
    UUID_AUTHOR,
    UUID_COMMITTER,
    UUID_OWNER_A,
    UUID_OWNER_D,
    UUID_OWNER_I,
    UUID_RETIRED,
    UUID_WORKER,
    _FakeHttpResponse,
    _commit_payload,
    _fake_urlopen,
    _pr_payload,
)


class TestOwnerAckValidatorP1EnrichmentAndDismissalFixes(unittest.TestCase):
    def test_r2_p1_6_graphql_enrichment_fail_closed_paths(self) -> None:
        ack_body = _make_ack_comment_body(
            owner="A",
            owner_login="oahcom",
            owner_session_id=UUID_OWNER_A,
        )
        base_routes = [
            ("/commits/", _commit_payload(), ""),
            ("contents/.governance/session-ratchet.yaml", f"worker_session_id: {UUID_WORKER}\n", ""),
            (f"/pulls/{PR_NUMBER}/files?per_page=100", json.dumps([{"filename": "00-governance/a.md"}]), ""),
            (f"/pulls/{PR_NUMBER}/reviews?per_page=100", "[]", ""),
            (f"/pulls/{PR_NUMBER}", _pr_payload(1), ""),
        ]
        # 1. GraphQL non-empty errors fails closed.
        routes_err = [
            *base_routes[:-1],
            (
                f"/issues/{PR_NUMBER}/comments?per_page=100",
                json.dumps([{"node_id": "IC_1", "user": {"login": "oahcom"}, "created_at": ACK_TS, "body": ack_body}]),
                "",
            ),
            ("/graphql", json.dumps({"data": {"nodes": []}, "errors": [{"message": "forbidden"}]}), ""),
            base_routes[-1],
        ]
        with mock.patch(
            "scripts.ci.fast_track.owner_ack_validator.urllib.request.urlopen",
            side_effect=_fake_urlopen(routes_err),
        ):
            with self.assertRaises(GitHubContextError) as exc_err:
                _load_context_from_github(REPO, PR_NUMBER, "token")
        self.assertIn("graphql_comment_minimized_lookup_failed", str(exc_err.exception))

        # 2. GraphQL missing node (null entry) fails closed.
        routes_missing_node = [
            *base_routes[:-1],
            (
                f"/issues/{PR_NUMBER}/comments?per_page=100",
                json.dumps([{"node_id": "IC_1", "user": {"login": "oahcom"}, "created_at": ACK_TS, "body": ack_body}]),
                "",
            ),
            ("/graphql", json.dumps({"data": {"nodes": [None]}}), ""),
            base_routes[-1],
        ]
        with mock.patch(
            "scripts.ci.fast_track.owner_ack_validator.urllib.request.urlopen",
            side_effect=_fake_urlopen(routes_missing_node),
        ):
            with self.assertRaises(GitHubContextError) as exc_node:
                _load_context_from_github(REPO, PR_NUMBER, "token")
        self.assertIn("graphql_comment_minimized_missing_node:IC_1", str(exc_node.exception))

        # 3. Comment missing node_id fails closed.
        routes_no_id = [
            *base_routes[:-1],
            (
                f"/issues/{PR_NUMBER}/comments?per_page=100",
                json.dumps([{"user": {"login": "oahcom"}, "created_at": ACK_TS, "body": ack_body}]),
                "",
            ),
            base_routes[-1],
        ]
        with mock.patch(
            "scripts.ci.fast_track.owner_ack_validator.urllib.request.urlopen",
            side_effect=_fake_urlopen(routes_no_id),
        ):
            with self.assertRaises(GitHubContextError) as exc_no_id:
                _load_context_from_github(REPO, PR_NUMBER, "token")
        self.assertIn("node_id", str(exc_no_id.exception))

    def test_r2_p1_3_context_error_uses_resolved_pr_num_and_path_failure_clears_fast_track_eligible(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            event_path = os.path.join(tmpdir, "event.json")
            with open(event_path, "w", encoding="utf-8") as fh:
                json.dump({"pull_request": {"number": PR_NUMBER}}, fh)
            out_err = os.path.join(tmpdir, "ctx_err.json")
            with mock.patch.dict(
                os.environ,
                {"GITHUB_TOKEN": "tok", "GITHUB_REPOSITORY": REPO, "GITHUB_EVENT_PATH": event_path},
                clear=False,
            ), mock.patch(
                "scripts.ci.fast_track.owner_ack_validator._load_context_from_github",
                side_effect=GitHubContextError("boom"),
            ):
                rc = cli_main(["--strict", "--output-json", out_err])
            self.assertEqual(rc, 1)
            with open(out_err, "r", encoding="utf-8") as fh:
                v_err = json.load(fh)
            self.assertEqual(v_err["pr_number"], PR_NUMBER)

            # Unmapped path must set both eligible=False and fast_track_eligible=False.
            in_path = os.path.join(tmpdir, "unmapped.json")
            out_path = os.path.join(tmpdir, "unmapped_out.json")
            payload = {
                "repo": REPO,
                "pr_number": PR_NUMBER,
                "base_branch": BASE_BRANCH,
                "head_sha": HEAD_SHA,
                "head_commit_timestamp": HEAD_TS,
                "pr_author": "oahcom",
                "pr_labels": ["fast-track"],
                "changed_files": [{"filename": "README.md"}],
                "reviews": [],
                "comments": [],
                "ratchet_context": {"worker_session_id": UUID_WORKER},
            }
            with open(in_path, "w", encoding="utf-8") as fh:
                json.dump(payload, fh)
            rc_path = cli_main(["--input-json", in_path, "--output-json", out_path, "--strict"])
            self.assertEqual(rc_path, 1)
            with open(out_path, "r", encoding="utf-8") as fh:
                v_path = json.load(fh)
            self.assertFalse(v_path["eligible"])
            self.assertFalse(v_path["fast_track_eligible"])

    def test_r3_p1_1_and_p2_3_base_sha_bound_and_timeout_or_context_error_always_exit_1(self) -> None:
        ack_body = _make_ack_comment_body(
            owner="A",
            owner_login="oahcom",
            owner_session_id=UUID_OWNER_A,
        )
        verdict = validate_owner_acks(
            repo=REPO,
            pr_number=PR_NUMBER,
            base_branch=BASE_BRANCH,
            base_sha=BASE_SHA,
            head_sha=HEAD_SHA,
            head_commit_timestamp=HEAD_TS,
            pr_author="oahcom",
            required_owners=["A"],
            reviews=[],
            comments=[{"author_login": "oahcom", "created_at": ACK_TS, "is_minimized": False, "body": ack_body}],
            ratchet_context=_base_ratchet_ctx(),
            now=EVAL_NOW,
        )
        self.assertEqual(verdict["base_sha"], BASE_SHA)

        with tempfile.TemporaryDirectory() as tmpdir:
            # GitHubContextError exits 1 even WITHOUT --strict.
            out_ctx = os.path.join(tmpdir, "ctx_no_strict.json")
            with mock.patch.dict(os.environ, {"GITHUB_TOKEN": "tok"}, clear=False), mock.patch(
                "scripts.ci.fast_track.owner_ack_validator._load_context_from_github",
                side_effect=GitHubContextError("missing_governed_session_ratchet_on_base"),
            ):
                rc_ctx = cli_main(["--repo", REPO, "--pr-number", str(PR_NUMBER), "--output-json", out_ctx])
            self.assertEqual(rc_ctx, 1)

            # TimeoutError exits 1 and writes fallback verdict JSON.
            out_to = os.path.join(tmpdir, "timeout.json")
            with mock.patch.dict(os.environ, {"GITHUB_TOKEN": "tok"}, clear=False), mock.patch(
                "scripts.ci.fast_track.owner_ack_validator._load_context_from_github",
                side_effect=TimeoutError("read timed out"),
            ):
                rc_to = cli_main(["--repo", REPO, "--pr-number", str(PR_NUMBER), "--output-json", out_to])
            self.assertEqual(rc_to, 1)
            with open(out_to, "r", encoding="utf-8") as fh:
                v_to = json.load(fh)
            self.assertEqual(v_to["fast_track_status"], STATUS_FALLBACK)
            self.assertTrue(any("github_transport_error:TimeoutError" in f for f in v_to["failures"]))

    def test_p1_9_cli_strict_missing_args_and_http_url_errors_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            out_json = os.path.join(tmpdir, "verdict.json")
            with mock.patch.dict(os.environ, {"GITHUB_TOKEN": "", "GITHUB_REPOSITORY": ""}, clear=False):
                rc = cli_main(["--strict", "--output-json", out_json])
            self.assertEqual(rc, 1)
            with open(out_json, "r", encoding="utf-8") as fh:
                verdict = json.load(fh)
            self.assertFalse(verdict["eligible"])
            self.assertIn("missing_github_context_or_input_json", verdict["failures"])

            # HTTPError emits fail-closed fallback verdict and exits non-zero.
            out_http = os.path.join(tmpdir, "http_verdict.json")
            with mock.patch.dict(os.environ, {"GITHUB_TOKEN": "tok"}, clear=False), mock.patch(
                "scripts.ci.fast_track.owner_ack_validator._load_context_from_github",
                side_effect=urllib.error.HTTPError("https://api.github.com", 502, "Bad Gateway", None, None),
            ):
                rc_http = cli_main(["--repo", REPO, "--pr-number", str(PR_NUMBER), "--output-json", out_http])
            self.assertEqual(rc_http, 1)
            with open(out_http, "r", encoding="utf-8") as fh:
                v_http = json.load(fh)
            self.assertEqual(v_http["fast_track_status"], STATUS_FALLBACK)
            self.assertIn("github_http_error:HTTP_502", v_http["failures"])

            # URLError emits fail-closed fallback verdict and exits non-zero.
            out_url = os.path.join(tmpdir, "url_verdict.json")
            with mock.patch.dict(os.environ, {"GITHUB_TOKEN": "tok"}, clear=False), mock.patch(
                "scripts.ci.fast_track.owner_ack_validator._load_context_from_github",
                side_effect=urllib.error.URLError("connection refused"),
            ):
                rc_url = cli_main(["--repo", REPO, "--pr-number", str(PR_NUMBER), "--output-json", out_url])
            self.assertEqual(rc_url, 1)
            with open(out_url, "r", encoding="utf-8") as fh:
                v_url = json.load(fh)
            self.assertEqual(v_url["fast_track_status"], STATUS_FALLBACK)
            self.assertIn("github_url_error:connection refused", v_url["failures"])


    def test_p1_10_dismissed_after_approved_revokes_owner_approval(self) -> None:
        ack_body = _make_ack_comment_body(
            owner="A",
            owner_session_id=UUID_OWNER_A,
            owner_login="owner-a",
        )
        verdict = validate_owner_acks(
            repo=REPO,
            pr_number=PR_NUMBER,
            base_branch=BASE_BRANCH,
            base_sha=BASE_SHA,
            head_sha=HEAD_SHA,
            head_commit_timestamp=HEAD_TS,
            pr_author="oahcom",
            required_owners=["A"],
            reviews=[
                {
                    "author_login": "owner-a",
                    "state": "APPROVED",
                    "commit_id": HEAD_SHA,
                    "submitted_at": "2026-12-10T11:00:00Z",
                    "body": ack_body,
                },
                {
                    "author_login": "owner-a",
                    "state": "DISMISSED",
                    "commit_id": HEAD_SHA,
                    "submitted_at": "2026-12-10T11:10:00Z",
                    "body": "Dismissed stale approval",
                },
            ],
            comments=[],
            ratchet_context=_base_ratchet_ctx(),
            now=EVAL_NOW,
        )
        self.assertFalse(verdict["eligible"])
        self.assertEqual(verdict["fast_track_status"], STATUS_FALLBACK)
        self.assertNotIn("owner:A", verdict["approved_owners"])
        self.assertIn("owner:A", verdict["missing_owners"])

    def test_p1_11_dismissed_after_changes_requested_clears_veto_without_approving(self) -> None:
        # Case 1: Single reviewer CHANGES_REQUESTED -> DISMISSED clears veto, does not approve.
        verdict_no_approval = validate_owner_acks(
            repo=REPO,
            pr_number=PR_NUMBER,
            base_branch=BASE_BRANCH,
            base_sha=BASE_SHA,
            head_sha=HEAD_SHA,
            head_commit_timestamp=HEAD_TS,
            pr_author="oahcom",
            required_owners=["A"],
            reviews=[
                {
                    "author_login": "owner-a",
                    "state": "CHANGES_REQUESTED",
                    "commit_id": HEAD_SHA,
                    "submitted_at": "2026-12-10T10:30:00Z",
                    "body": "Needs fixes",
                },
                {
                    "author_login": "owner-a",
                    "state": "DISMISSED",
                    "commit_id": HEAD_SHA,
                    "submitted_at": "2026-12-10T10:40:00Z",
                    "body": "Dismissed",
                },
            ],
            comments=[],
            ratchet_context=_base_ratchet_ctx(),
            now=EVAL_NOW,
        )
        self.assertFalse(verdict_no_approval["eligible"])
        self.assertEqual(verdict_no_approval["fast_track_status"], STATUS_FALLBACK)
        self.assertFalse(
            any(f.startswith("unresolved_changes_requested_veto:") for f in verdict_no_approval["failures"])
        )
        self.assertIn("owner:A", verdict_no_approval["missing_owners"])

        # Case 2: Another reviewer's dismissed CHANGES_REQUESTED no longer vetoes valid approval.
        ack_body = _make_ack_comment_body(
            owner="A",
            owner_session_id=UUID_OWNER_A,
            owner_login="owner-a",
        )
        verdict_unblocked = validate_owner_acks(
            repo=REPO,
            pr_number=PR_NUMBER,
            base_branch=BASE_BRANCH,
            base_sha=BASE_SHA,
            head_sha=HEAD_SHA,
            head_commit_timestamp=HEAD_TS,
            pr_author="oahcom",
            required_owners=["A"],
            reviews=[
                {
                    "author_login": "veto-reviewer",
                    "state": "CHANGES_REQUESTED",
                    "commit_id": HEAD_SHA,
                    "submitted_at": "2026-12-10T10:30:00Z",
                    "body": "Blocking issue",
                },
                {
                    "author_login": "veto-reviewer",
                    "state": "DISMISSED",
                    "commit_id": HEAD_SHA,
                    "submitted_at": "2026-12-10T10:40:00Z",
                    "body": "Veto dismissed",
                },
                {
                    "author_login": "owner-a",
                    "state": "APPROVED",
                    "commit_id": HEAD_SHA,
                    "submitted_at": "2026-12-10T11:00:00Z",
                    "body": ack_body,
                },
            ],
            comments=[],
            ratchet_context=_base_ratchet_ctx(),
            now=EVAL_NOW,
        )
        self.assertTrue(verdict_unblocked["eligible"])
        self.assertEqual(verdict_unblocked["fast_track_status"], STATUS_ELIGIBLE)
        self.assertEqual(verdict_unblocked["approved_owners"], ["owner:A"])

    def test_p1_12_commented_after_approved_preserves_owner_approval(self) -> None:
        ack_body = _make_ack_comment_body(
            owner="A",
            owner_session_id=UUID_OWNER_A,
            owner_login="owner-a",
        )
        verdict = validate_owner_acks(
            repo=REPO,
            pr_number=PR_NUMBER,
            base_branch=BASE_BRANCH,
            base_sha=BASE_SHA,
            head_sha=HEAD_SHA,
            head_commit_timestamp=HEAD_TS,
            pr_author="oahcom",
            required_owners=["A"],
            reviews=[
                {
                    "author_login": "owner-a",
                    "state": "APPROVED",
                    "commit_id": HEAD_SHA,
                    "submitted_at": "2026-12-10T11:00:00Z",
                    "body": ack_body,
                },
                {
                    "author_login": "owner-a",
                    "state": "COMMENTED",
                    "commit_id": HEAD_SHA,
                    "submitted_at": "2026-12-10T11:15:00Z",
                    "body": "Follow-up non-blocking note",
                },
            ],
            comments=[],
            ratchet_context=_base_ratchet_ctx(),
            now=EVAL_NOW,
        )
        self.assertTrue(verdict["eligible"])
        self.assertEqual(verdict["fast_track_status"], STATUS_ELIGIBLE)
        self.assertEqual(verdict["approved_owners"], ["owner:A"])


class TestOwnerAckBaseShaToctouFailClosed(unittest.TestCase):
    """Regression tests for trust-chain base_sha TOCTOU fail-closed enforcement."""

    def test_load_context_rejects_base_sha_drift(self) -> None:
        from unittest import mock
        from scripts.ci.fast_track import owner_ack_validator as validator

        b0 = "a" * 40
        b1 = "b" * 40
        fake_pr = {
            "labels": [{"name": "fast-track"}],
            "changed_files": 0,
            "base": {"sha": b1, "ref": "release/2026-12-14"},
            "head": {"sha": "c" * 40},
            "user": {"login": "alice"},
        }
        with (
            mock.patch.object(validator, "_github_api_request", return_value=fake_pr),
            mock.patch.object(validator, "_github_api_paginate", return_value=[]),
        ):
            with self.assertRaises(validator.GitHubContextError) as ctx:
                validator._load_context_from_github(
                    "oahcom/AiMemoryBrainArchitecture",
                    4022,
                    "tok",
                    expected_base_sha=b0,
                )
        self.assertIn("base_sha_mismatch", str(ctx.exception))
        self.assertIn(b0, str(ctx.exception))
        self.assertIn(b1, str(ctx.exception))

    def test_load_context_rejects_invalid_expected_base_sha(self) -> None:
        from unittest import mock
        from scripts.ci.fast_track import owner_ack_validator as validator

        fake_pr = {
            "labels": [{"name": "fast-track"}],
            "changed_files": 0,
            "base": {"sha": "b" * 40, "ref": "release/2026-12-14"},
            "head": {"sha": "c" * 40},
            "user": {"login": "alice"},
        }
        with (
            mock.patch.object(validator, "_github_api_request", return_value=fake_pr),
            mock.patch.object(validator, "_github_api_paginate", return_value=[]),
        ):
            with self.assertRaises(validator.GitHubContextError) as ctx:
                validator._load_context_from_github(
                    "oahcom/AiMemoryBrainArchitecture",
                    4022,
                    "tok",
                    expected_base_sha="not-a-sha",
                )
        self.assertIn("invalid_expected_base_sha", str(ctx.exception))

    def test_cli_fails_closed_on_expected_base_sha_drift(self) -> None:
        import json, os, tempfile
        from pathlib import Path
        from unittest import mock
        from scripts.ci.fast_track import owner_ack_validator as validator

        b0 = "a" * 40
        b1 = "b" * 40
        fake_pr = {
            "labels": [{"name": "fast-track"}],
            "changed_files": 0,
            "base": {"sha": b1, "ref": "release/2026-12-14"},
            "head": {"sha": "c" * 40},
            "user": {"login": "alice"},
        }
        with tempfile.TemporaryDirectory() as tmpdir:
            out_json = Path(tmpdir) / "verdict.json"
            with (
                mock.patch.dict(os.environ, {"GITHUB_TOKEN": "tok"}),
                mock.patch.object(validator, "_github_api_request", return_value=fake_pr),
                mock.patch.object(validator, "_github_api_paginate", return_value=[]),
            ):
                rc = validator.main([
                    "--repo", "oahcom/AiMemoryBrainArchitecture",
                    "--pr-number", "4022",
                    "--expected-base-sha", b0,
                    "--output-json", str(out_json),
                ])
            self.assertEqual(rc, 1)
            verdict = json.loads(out_json.read_text(encoding="utf-8"))
            self.assertFalse(verdict["eligible"])
            self.assertFalse(verdict["fast_track_eligible"])
            self.assertTrue(any("base_sha_mismatch" in f for f in verdict["failures"]))

    def test_workflow_passes_expected_base_sha_to_validator(self) -> None:
        from pathlib import Path

        repo_root = Path(__file__).resolve().parents[3]
        wf = (repo_root / ".github/workflows/fast-track-owner-ack.yml").read_text(encoding="utf-8")
        self.assertIn("EXPECTED_BASE_SHA: ${{ steps.pr_meta.outputs.base_sha }}", wf)
        self.assertIn('--expected-base-sha "${EXPECTED_BASE_SHA}"', wf)


if __name__ == "__main__":
    unittest.main()
