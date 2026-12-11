"""Regression tests for PR #4022 P0/P1 hardening fixes."""

from __future__ import annotations

import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from scripts.ci.fast_track import owner_ack_validator
from scripts.ci.fast_track import path_owner_resolver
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
        self.assertEqual(wf_text.count("uses: actions/checkout@"), 1)
        self.assertIn("ref: ${{ github.event.pull_request.base.sha || github.base_ref }}", wf_text)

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
        self.assertIn("actions/upload-artifact@v4", wf_text)
        self.assertIn("path: fast-track-compensation-manifest.json", wf_text)


if __name__ == "__main__":
    unittest.main()
