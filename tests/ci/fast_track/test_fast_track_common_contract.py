"""Contract and boundary tests for scripts/ci/fast_track/common.py (stdlib-only)."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.ci.fast_track import common


class TestReleaseBranchDateWindow(unittest.TestCase):
    def test_cst_rollover_window_accepts_today_and_yesterday(self) -> None:
        # 2026-12-23T16:30:00Z == 2026-12-24 00:30:00 CST (UTC+8)
        now_utc = datetime(2026, 12, 23, 16, 30, 0, tzinfo=timezone.utc)
        self.assertEqual(
            common.validate_release_branch_date("release/2026-12-24", now=now_utc),
            date(2026, 12, 24),
        )
        self.assertEqual(
            common.validate_release_branch_date("release/2026-12-23", now=now_utc),
            date(2026, 12, 23),
        )
        # Naive datetime is treated as UTC
        naive_utc = datetime(2026, 12, 23, 16, 30, 0)
        self.assertEqual(
            common.validate_release_branch_date("release/2026-12-24", now=naive_utc),
            date(2026, 12, 24),
        )

    def test_rejects_future_stale_invalid_and_negative_rollover(self) -> None:
        now_utc = datetime(2026, 12, 23, 16, 30, 0, tzinfo=timezone.utc)
        with self.assertRaisesRegex(ValueError, "exceeds current CST"):
            common.validate_release_branch_date("release/2026-12-25", now=now_utc)
        with self.assertRaisesRegex(ValueError, "older than active CST"):
            common.validate_release_branch_date("release/2026-12-22", now=now_utc)
        with self.assertRaisesRegex(ValueError, "older than active CST"):
            common.validate_release_branch_date(
                "release/2026-12-23", now=now_utc, max_rollover_days=0
            )
        with self.assertRaisesRegex(ValueError, "non-negative"):
            common.validate_release_branch_date(
                "release/2026-12-24", now=now_utc, max_rollover_days=-1
            )
        with self.assertRaisesRegex(ValueError, "does not match"):
            common.validate_release_branch_date("main", now=now_utc)
        with self.assertRaisesRegex(ValueError, "invalid calendar date"):
            common.validate_release_branch_date("release/2026-02-30", now=now_utc)


class TestCanonicalJsonHmacAndIsoUtc(unittest.TestCase):
    def test_canonicalization_excludes_hash_and_hmac_fields(self) -> None:
        base = {"b": 2, "a": "中文"}
        with_sig = {**base, "payload_sha256": "0" * 64, "hmac_sha256": "f" * 64}
        self.assertEqual(common.canonical_json_str(base), '{"a":"中文","b":2}')
        self.assertEqual(
            common.compute_payload_sha256(base),
            common.compute_payload_sha256(with_sig),
        )
        digest = common.compute_payload_sha256(base)
        mac1 = common.compute_hmac_sha256(b"s" * 32, digest)
        mac2 = common.compute_hmac_sha256(b"t" * 32, digest)
        self.assertRegex(mac1, r"^[0-9a-f]{64}$")
        self.assertNotEqual(mac1, mac2)

    def test_parse_and_format_iso_utc(self) -> None:
        dt_z = common.parse_iso_utc("2026-12-24T05:30:15Z", require_tz=True)
        dt_cst = common.parse_iso_utc("2026-12-24T13:30:15+08:00", require_tz=True)
        self.assertEqual(dt_z, dt_cst)
        self.assertEqual(common.format_iso_utc(dt_cst.replace(microsecond=987654)), "2026-12-24T05:30:15Z")

        naive_parsed = common.parse_iso_utc("2026-12-24T05:30:15", require_tz=False)
        self.assertEqual(naive_parsed, dt_z)
        with self.assertRaisesRegex(ValueError, "explicit timezone"):
            common.parse_iso_utc("2026-12-24T05:30:15", require_tz=True)
        with self.assertRaisesRegex(ValueError, "non-empty"):
            common.parse_iso_utc("   ")
        with self.assertRaisesRegex(ValueError, "timezone-aware"):
            common.format_iso_utc(datetime(2026, 12, 24, 5, 30, 0))


class TestOwnersAndPatchId(unittest.TestCase):
    def test_normalize_and_extract_approved_ack_owners(self) -> None:
        self.assertEqual(common.normalize_owner_identifier(" @Owner:Alice "), "alice")
        self.assertEqual(common.normalize_owner_identifier("@@BOB"), "bob")

        head = "A" * 40
        acks = [
            "not-a-mapping",
            {"approved": 1, "head_sha": head, "owner_session_id": "s1", "owner": "ignored-int"},
            {"approved": True, "head_sha": "b" * 40, "owner_session_id": "s2", "owner": "wrong-sha"},
            {"approved": True, "head_sha": head, "owner_session_id": "  ", "owner": "no-sid"},
            {"approved": True, "head_sha": head.lower(), "owner_session_id": "s3", "owner": "@Owner:Alice"},
            {"approved": True, "head_sha": head, "owner_session_id": "s4", "login": "alice"},
            {"approved": True, "head_sha": head, "owner_session_id": "s5", "actor": "@Bob"},
            {"approved": True, "head_sha": head, "owner_session_id": "s6", "reviewer": "Carol"},
        ]
        self.assertEqual(
            common.extract_approved_ack_owners(acks, head),
            ("alice", "bob", "carol"),
        )

    def test_compute_commit_patch_id_in_real_git_repo(self) -> None:
        with self.assertRaisesRegex(ValueError, "40-character hexadecimal"):
            common.compute_commit_patch_id("short-sha")

        with tempfile.TemporaryDirectory() as tmp:
            env = {
                **os.environ,
                "GIT_AUTHOR_NAME": "Test Bot",
                "GIT_AUTHOR_EMAIL": "test@example.com",
                "GIT_COMMITTER_NAME": "Test Bot",
                "GIT_COMMITTER_EMAIL": "test@example.com",
            }
            subprocess.run(["git", "init", "-q"], cwd=tmp, check=True, env=env)
            target = Path(tmp) / "hello.txt"
            target.write_text("v1\n", encoding="utf-8")
            subprocess.run(["git", "add", "hello.txt"], cwd=tmp, check=True, env=env)
            subprocess.run(["git", "commit", "-q", "-m", "c1"], cwd=tmp, check=True, env=env)
            target.write_text("v2\n", encoding="utf-8")
            subprocess.run(["git", "add", "hello.txt"], cwd=tmp, check=True, env=env)
            subprocess.run(["git", "commit", "-q", "-m", "c2"], cwd=tmp, check=True, env=env)
            sha = subprocess.run(
                ["git", "rev-parse", "HEAD"],
                cwd=tmp,
                check=True,
                capture_output=True,
                text=True,
                env=env,
            ).stdout.strip()

            patch_id = common.compute_commit_patch_id(sha.upper(), repo_dir=tmp)
            self.assertRegex(patch_id, r"^[0-9a-f]{40}$")
            self.assertEqual(patch_id, common.compute_commit_patch_id(sha, repo_dir=tmp))

            with self.assertRaisesRegex(ValueError, "git diff-tree failed"):
                common.compute_commit_patch_id("0" * 40, repo_dir=tmp)


class TestParentShaManifestsAndRequiredChecks(unittest.TestCase):
    def test_extract_reported_parent_sha_variants(self) -> None:
        self.assertEqual(
            common.extract_reported_parent_sha({"parent_sha": " ABC123 "}),
            "abc123",
        )
        self.assertEqual(
            common.extract_reported_parent_sha({"parents": [{"sha": " DEF456 "}]}),
            "def456",
        )
        self.assertEqual(
            common.extract_reported_parent_sha({"parents": [" 789AAA "]}),
            "789aaa",
        )
        self.assertIsNone(common.extract_reported_parent_sha({"parents": []}))
        self.assertIsNone(common.extract_reported_parent_sha({}))

    def test_compensation_manifests_and_persistence(self) -> None:
        race = common.build_base_sha_race_manifest(
            repo="oahcom/AiMemoryBrainArchitecture",
            pr_number=4770,
            base_branch="release/2026-12-24",
            head_sha="1" * 40,
            merge_sha="2" * 40,
            expected_base_sha="3" * 40,
            actual_parent_sha="4" * 40,
        )
        self.assertEqual(race["reason"], "BASE_SHA_RACE_DETECTED")
        self.assertFalse(race["idempotent_backfill_supported"])
        self.assertEqual(race["merge_commit_sha"], "2" * 40)

        lookup = common.build_post_merge_parent_lookup_manifest(
            repo="oahcom/AiMemoryBrainArchitecture",
            pr_number=4770,
            base_branch="release/2026-12-24",
            head_sha="1" * 40,
            merge_sha="2" * 40,
            expected_base_sha="3" * 40,
            error="HTTP 502",
        )
        self.assertEqual(lookup["parent_verification_status"], "incomplete")
        self.assertFalse(lookup["idempotent_backfill_supported"])
        self.assertIsNone(lookup["actual_parent_sha"])

        persist_fail = common.build_receipt_persist_failure_manifest(
            failed_stage="push_receipt_ref",
            repo="oahcom/AiMemoryBrainArchitecture",
            pr_number=4770,
            base_branch="release/2026-12-24",
            head_sha="1" * 40,
            merge_commit_sha="2" * 40,
            expected_patch_id="5" * 40,
            worker_session_id="ws-1",
            automerge_actor_id="bot",
            issued_at="2026-12-24T05:00:00Z",
            expires_at="2026-12-24T06:00:00Z",
            receipt_ref="refs/aimba/receipts/4770",
            commit_message="receipt",
            receipt_payload_sha256="6" * 64,
            receipt_dict={"pr_number": 4770},
            error="ref locked",
        )
        self.assertTrue(persist_fail["idempotent_backfill_supported"])
        self.assertEqual(persist_fail["status"], "MERGE_SUCCEEDED_RECEIPT_PERSIST_FAILED")

        self.assertIsNone(common.persist_compensation_manifest(None, race))
        with tempfile.TemporaryDirectory() as tmp:
            out_path = Path(tmp) / "nested" / "manifest.json"
            written = common.persist_compensation_manifest(out_path, persist_fail)
            self.assertEqual(written, out_path)
            raw_text = out_path.read_text(encoding="utf-8")
            self.assertTrue(raw_text.endswith("\n"))
            self.assertEqual(json.loads(raw_text)["pr_number"], 4770)

    def test_load_required_ci_checks_selects_active_and_deduplicates(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Path(tmp) / "contexts.json"
            cfg.write_text(
                json.dumps(
                    {
                        "schema_version": "1",
                        "inventories": [
                            {"effective_until": "2026-01-01T00:00:00Z", "contexts": ["old"]},
                            {"effective_until": None, "contexts": ["gate-a", "gate-b", "gate-a"]},
                        ],
                    }
                ),
                encoding="utf-8",
            )
            checks = common.load_required_ci_checks(cfg, extra_checks=("gate-b", "gate-c", "  "))
            self.assertEqual(checks, ("gate-a", "gate-b", "gate-c"))

            bad_cfg = Path(tmp) / "bad.json"
            bad_cfg.write_text(json.dumps({"inventories": []}), encoding="utf-8")
            with self.assertRaisesRegex(RuntimeError, "Invalid main-required-contexts config"):
                common.load_required_ci_checks(bad_cfg)

            empty_ctx = Path(tmp) / "empty.json"
            empty_ctx.write_text(
                json.dumps({"inventories": [{"effective_until": None, "contexts": []}]}),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(RuntimeError, "has no required contexts"):
                common.load_required_ci_checks(empty_ctx)


if __name__ == "__main__":
    unittest.main()
