#!/usr/bin/env python3
"""Edge-case and adversarial unit tests for Issue #1759 work-item claim reconciliation tooling.

Split from scripts/ci/test_reconcile_work_item_claims.py to keep each module < 1000 lines
without weakening or altering any assertion.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import hashlib
import unittest
from unittest import mock
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))

import reconcile_work_item_claims as rec  # noqa: E402
from test_reconcile_work_item_claims import (  # noqa: E402
    _base_policy,
    _commit_files,
    _create_orphan_ref,
    _init_fixture_repo,
    _run_git,
)


class TestReconcileWorkItemClaimsEdgeCases(unittest.TestCase):
    def test_malformed_b_ledger_rows_fail_closed_including_post_migration(self) -> None:
        """R2 P1-1: Malformed B-ledger rows (null/non-string status, missing owner_work_item/pull_request) MUST fail closed."""
        malformed_rows = [
            {"work_item_id": "AID-2026-910", "status": None, "pull_request": 910, "owner_work_item": "AID-2026-910", "history": []},
            {"work_item_id": "AID-2026-911", "status": 123, "pull_request": 911, "owner_work_item": "AID-2026-911", "history": []},
            {"work_item_id": "AID-2026-912", "status": "MERGED", "pull_request": 912, "history": []},
            {"work_item_id": "AID-2026-913", "status": "MERGED", "owner_work_item": "AID-2026-913", "history": []},
        ]
        for idx, bad_row in enumerate(malformed_rows):
            with self.subTest(case=idx, row=bad_row):
                with tempfile.TemporaryDirectory() as td:
                    tmp = Path(td)
                    repo = _init_fixture_repo(tmp)
                    _commit_files(repo, {"README.md": "init\n"}, "init")
                    policy_path = tmp / "policy.yaml"
                    policy_path.write_text(yaml.safe_dump(_base_policy()), encoding="utf-8")
                    _create_orphan_ref(
                        repo,
                        rec.DEFAULT_B_REF,
                        {rec.DEFAULT_B_PATH: yaml.safe_dump({"schema_version": 2, "claims": [bad_row]})},
                        f"bad-b-{idx}",
                    )
                    plan_path = tmp / "plan.json"
                    plan_path.write_text(json.dumps({"schema_version": 1, "steps": []}), encoding="utf-8")
                    rc = rec.main([
                        "--repo-root", str(repo),
                        "--policy", str(policy_path),
                        "--verify-post-migration", str(plan_path),
                    ])
                    self.assertEqual(rc, 2)

        # Direct verify_post_migration guard against UNKNOWN status bucket
        synth_report = {
            "totals": {"b_status_counts": {"UNKNOWN": 1}},
            "cardinality_violations": [],
            "slices": {
                "A_ref_only": [], "B_tree_only": [], "C_null_pr": [],
                "D_multi_aid_prs": [], "E_stale_claimed": [], "F_abandoned_no_history": [],
            },
        }
        errs = rec.verify_post_migration(synth_report, {"schema_version": 1, "steps": []})
        self.assertTrue(any("UNKNOWN" in e for e in errs), f"Expected UNKNOWN status error, got {errs}")

    def test_dual_carrier_record_and_attestation_fails_closed(self) -> None:
        """R2 P1-2: A ref carrying BOTH records/<AID>.yaml and attestations/<AID>.yaml MUST fail closed (exit 2)."""
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            repo = _init_fixture_repo(tmp)
            _commit_files(repo, {"README.md": "init\n"}, "init")
            policy_path = tmp / "policy.yaml"
            policy_path.write_text(yaml.safe_dump(_base_policy()), encoding="utf-8")
            _create_orphan_ref(
                repo,
                rec.DEFAULT_B_REF,
                {rec.DEFAULT_B_PATH: yaml.safe_dump({"schema_version": 2, "claims": []})},
                "empty-b",
            )
            _create_orphan_ref(
                repo,
                f"{rec.DEFAULT_A_PREFIX}/AID-2026-457",
                {
                    "scripts/ci/aid-claims/records/AID-2026-457.yaml": yaml.safe_dump({
                        "schema_version": 1,
                        "work_item_id": "AID-2026-457",
                        "status": "CLAIMED",
                        "claim": {
                            "issue_number": 1759,
                            "pull_request_number": 457,
                            "source_branch": "feat/dual-carrier",
                            "created_at": "2026-12-12T00:00:00Z",
                        },
                    }),
                    "scripts/ci/aid-claims/attestations/AID-2026-457.yaml": yaml.safe_dump({
                        "schema_version": 1,
                        "work_item_id": "AID-2026-457",
                        "status": "QUARANTINED",
                        "authorization_established": False,
                        "approved_issue": "oahcom/AiMemoryBrainArchitecture#1810",
                        "attestation": {
                            "original_tip_sha": "a" * 40,
                            "reason": "Quarantined",
                            "quarantined_at": "2026-12-12T00:00:00Z",
                        },
                    }),
                },
                "dual-carrier",
            )
            rc = rec.main(["--repo-root", str(repo), "--policy", str(policy_path)])
            self.assertEqual(rc, 2)

    def test_v2_pr_bound_identity_mismatch_fails_closed(self) -> None:
        """P1: v2 PR_BOUND must match authoritative record issue_number and source_branch (v1 remains compatible)."""
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            repo = _init_fixture_repo(root)
            _commit_files(repo, {"scripts/ci/baselines/aid-claim-orphan-refs.txt": ""}, "init")
            claim_sha = _create_orphan_ref(
                repo,
                "refs/remotes/origin/aid-claims/AID-2026-960",
                {
                    "scripts/ci/aid-claims/records/AID-2026-960.yaml": yaml.safe_dump(
                        {
                            "schema_version": 1,
                            "work_item_id": "AID-2026-960",
                            "claim": {
                                "issue_number": 1759,
                                "pull_request_number": None,
                                "source_branch": "feat/issue-1759",
                            },
                        },
                        sort_keys=False,
                    )
                },
                "claim AID-2026-960",
            )
            _create_orphan_ref(
                repo,
                "refs/remotes/origin/work-item-claims",
                {
                    "14-ai-development/work-items/registry/work-item-claims.yaml": yaml.safe_dump(
                        {"claims": []}, sort_keys=False
                    )
                },
                "empty B",
            )
            policy_path = root / "policy.json"
            policy_path.write_text(json.dumps(_base_policy()), encoding="utf-8")

            # Mismatched issue_number on v2 PR_BOUND -> exit 2
            _create_orphan_ref(
                repo,
                "refs/remotes/origin/aid-claim-events/AID-2026-960/20261212T010000Z-v2badissue",
                {
                    "scripts/ci/aid-claims/events/AID-2026-960/20261212T010000Z-v2badissue.yaml": yaml.safe_dump(
                        {
                            "schema_version": 2,
                            "event_id": "20261212T010000Z-v2badissue",
                            "work_item_id": "AID-2026-960",
                            "event_type": "PR_BOUND",
                            "actor": "tester",
                            "created_at": "2026-12-12T01:00:00Z",
                            "reason": "bind pr",
                            "related_pr": 7777,
                            "claim_ref_sha": claim_sha,
                            "issue_number": 9999,
                            "source_branch": "feat/issue-1759",
                        },
                        sort_keys=False,
                    )
                },
                "v2 PR_BOUND bad issue",
            )
            rc = rec.main(["--repo-root", str(repo), "--policy", str(policy_path)])
            self.assertEqual(rc, 2)

            # Mismatched source_branch on v2 PR_BOUND -> exit 2
            _run_git(repo, "update-ref", "-d", "refs/remotes/origin/aid-claim-events/AID-2026-960/20261212T010000Z-v2badissue")
            _create_orphan_ref(
                repo,
                "refs/remotes/origin/aid-claim-events/AID-2026-960/20261212T010001Z-v2badbranch",
                {
                    "scripts/ci/aid-claims/events/AID-2026-960/20261212T010001Z-v2badbranch.yaml": yaml.safe_dump(
                        {
                            "schema_version": 2,
                            "event_id": "20261212T010001Z-v2badbranch",
                            "work_item_id": "AID-2026-960",
                            "event_type": "PR_BOUND",
                            "actor": "tester",
                            "created_at": "2026-12-12T01:00:01Z",
                            "reason": "bind pr",
                            "related_pr": 7777,
                            "claim_ref_sha": claim_sha,
                            "issue_number": 1759,
                            "source_branch": "feat/other-branch",
                        },
                        sort_keys=False,
                    )
                },
                "v2 PR_BOUND bad branch",
            )
            rc2 = rec.main(["--repo-root", str(repo), "--policy", str(policy_path)])
            self.assertEqual(rc2, 2)

            # Matching v2 PR_BOUND -> succeeds (exit 0)
            _run_git(repo, "update-ref", "-d", "refs/remotes/origin/aid-claim-events/AID-2026-960/20261212T010001Z-v2badbranch")
            _create_orphan_ref(
                repo,
                "refs/remotes/origin/aid-claim-events/AID-2026-960/20261212T010002Z-v2ok",
                {
                    "scripts/ci/aid-claims/events/AID-2026-960/20261212T010002Z-v2ok.yaml": yaml.safe_dump(
                        {
                            "schema_version": 2,
                            "event_id": "20261212T010002Z-v2ok",
                            "work_item_id": "AID-2026-960",
                            "event_type": "PR_BOUND",
                            "actor": "tester",
                            "created_at": "2026-12-12T01:00:02Z",
                            "reason": "bind pr",
                            "related_pr": 7777,
                            "claim_ref_sha": claim_sha,
                            "issue_number": 1759,
                            "source_branch": "feat/issue-1759",
                        },
                        sort_keys=False,
                    )
                },
                "v2 PR_BOUND ok",
            )
            rc3 = rec.main(["--repo-root", str(repo), "--policy", str(policy_path)])
            self.assertEqual(rc3, 0)

    def test_b_ledger_unknown_status_fails_closed(self) -> None:
        """P1: Unknown status enum in Authority B ledger MUST fail closed (exit 2)."""
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            repo = _init_fixture_repo(root)
            _commit_files(repo, {"scripts/ci/baselines/aid-claim-orphan-refs.txt": ""}, "init")
            _create_orphan_ref(
                repo,
                "refs/remotes/origin/work-item-claims",
                {
                    "14-ai-development/work-items/registry/work-item-claims.yaml": yaml.safe_dump(
                        {
                            "claims": [
                                {
                                    "work_item_id": "AID-2026-961",
                                    "status": "UNKNOWN_BOGUS_STATUS",
                                    "pull_request": 7778,
                                    "owner_work_item": "14-ai-development/work-items/AID-2026-961/manifest.yaml",
                                }
                            ]
                        },
                        sort_keys=False,
                    )
                },
                "unknown status in B",
            )
            policy_path = root / "policy.json"
            policy_path.write_text(json.dumps(_base_policy()), encoding="utf-8")
            rc = rec.main(["--repo-root", str(repo), "--policy", str(policy_path)])
            self.assertEqual(rc, 2)

    def test_lifecycle_events_sort_by_parsed_utc_datetime_not_raw_string(self) -> None:
        """P1: Mixed fractional (.500Z) and whole-second (Z) timestamps MUST sort chronologically."""
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            repo = _init_fixture_repo(root)
            _commit_files(repo, {"scripts/ci/baselines/aid-claim-orphan-refs.txt": ""}, "init")
            _create_orphan_ref(repo, "refs/remotes/origin/work-item-claims", {"14-ai-development/work-items/registry/work-item-claims.yaml": "claims: []\n"}, "empty B")
            claim_sha = _create_orphan_ref(
                repo,
                "refs/remotes/origin/aid-claims/AID-2026-962",
                {
                    "scripts/ci/aid-claims/records/AID-2026-962.yaml": yaml.safe_dump(
                        {
                            "schema_version": 1,
                            "work_item_id": "AID-2026-962",
                            "claim": {
                                "issue_number": 1759,
                                "pull_request_number": 7779,
                                "source_branch": "feat/issue-1759",
                            },
                        },
                        sort_keys=False,
                    )
                },
                "claim A",
            )
            # Chronologically: 01:00:00Z (CLAIM_RELEASED 7779) precedes 01:00:00.500Z (PR_BOUND 7780).
            # Raw ASCII string sort would put ".500Z" before "Z" and fail with A_EVENT_CONFLICT.
            _create_orphan_ref(
                repo,
                "refs/remotes/origin/aid-claim-events/AID-2026-962/20261212T010000Z-a-release",
                {
                    "scripts/ci/aid-claims/events/AID-2026-962/20261212T010000Z-a-release.yaml": yaml.safe_dump(
                        {
                            "schema_version": 1,
                            "event_id": "20261212T010000Z-a-release",
                            "work_item_id": "AID-2026-962",
                            "event_type": "CLAIM_RELEASED",
                            "actor": "tester",
                            "created_at": "2026-12-12T01:00:00Z",
                            "reason": "release old pr",
                            "related_pr": 7779,
                            "claim_ref_sha": claim_sha,
                        },
                        sort_keys=False,
                    )
                },
                "release at whole second",
            )
            _create_orphan_ref(
                repo,
                "refs/remotes/origin/aid-claim-events/AID-2026-962/20261212T010000Z-b-bind",
                {
                    "scripts/ci/aid-claims/events/AID-2026-962/20261212T010000Z-b-bind.yaml": yaml.safe_dump(
                        {
                            "schema_version": 2,
                            "event_id": "20261212T010000Z-b-bind",
                            "work_item_id": "AID-2026-962",
                            "event_type": "PR_BOUND",
                            "actor": "tester",
                            "created_at": "2026-12-12T01:00:00.500Z",
                            "reason": "rebind new pr",
                            "related_pr": 7780,
                            "claim_ref_sha": claim_sha,
                            "issue_number": 1759,
                            "source_branch": "feat/issue-1759",
                        },
                        sort_keys=False,
                    )
                },
                "rebind at fractional second",
            )
            policy_path = root / "policy.json"
            policy_path.write_text(json.dumps(_base_policy()), encoding="utf-8")
            with mock.patch("claim_reconciliation_verify.fetch_pr_state_readonly", return_value="CLOSED"):
                with mock.patch.object(rec, "fetch_pr_state_readonly", return_value="CLOSED"):
                    rc = rec.main(["--repo-root", str(repo), "--policy", str(policy_path)])
            self.assertEqual(rc, 0)
            a_records, _ = rec.read_authority_a(repo, pr_state_fn=lambda _pr, _r: "CLOSED")
            self.assertEqual(a_records["AID-2026-962"]["effective_pull_request_number"], 7780)


    def test_tree_manifest_id_mismatch_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            subprocess.run(["git", "init", "-b", "main", str(repo)], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(repo), "config", "user.email", "t@e.com"], check=True)
            subprocess.run(["git", "-C", str(repo), "config", "user.name", "T"], check=True)
            m = repo / "14-ai-development/work-items/AID-2027-9991/manifest.yaml"
            m.parent.mkdir(parents=True, exist_ok=True)
            m.write_text("work_item_id: AID-2027-9992\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
            subprocess.run(["git", "-C", str(repo), "commit", "-m", "bad"], check=True, capture_output=True)
            with self.assertRaises(rec.AuthorityIncompleteError):
                rec.read_tree_work_items(repo, tree_ref="HEAD")

    def test_repeated_resume_preserves_completed_steps(self) -> None:
        report = {
            "measurement_boundary": {"tree_commit": "a" * 40},
            "slices": {
                "A_ref_only": [{"work_item_id": "AID-2027-1001", "disposition": "APPROVED_BATCH"}],
                "B_tree_only": [], "C_null_pr": [], "D_multi_aid_prs": [],
                "E_stale_claimed": [], "F_abandoned_no_history": [],
            },
            "multi_aid_prs": [],
        }
        p1 = rec.build_resumable_plan(report, prior_checkpoint={"source_boundary": {"tree_commit": "a" * 40}, "steps": [{"step_key": "A:AID-2027-1001", "state": "COMPLETED"}, "bad"]})
        self.assertEqual(p1["steps"][0]["state"], "COMPLETED_SKIPPED_ON_RESUME")
        p2 = rec.build_resumable_plan(report, prior_checkpoint=p1)
        self.assertEqual(p2["steps"][0]["state"], "COMPLETED_SKIPPED_ON_RESUME")


    def test_resume_rejects_mismatched_boundary_and_unsigned_owner_step(self) -> None:
        boundary = {"tree_commit": "b" * 40}
        report = {
            "measurement_boundary": boundary,
            "totals": {"b_status_counts": {}},
            "cardinality_violations": [],
            "slices": {
                "A_ref_only": [{"work_item_id": "AID-2027-1002", "disposition": "OWNER_DECISION_REQUIRED"}],
                "B_tree_only": [], "C_null_pr": [], "D_multi_aid_prs": [],
                "E_stale_claimed": [], "F_abandoned_no_history": [],
            },
        }
        with self.assertRaises(rec.AuthorityIncompleteError):
            rec.build_resumable_plan(report, prior_checkpoint={"source_boundary": {"tree_commit": "c" * 40}, "steps": []})
        # Spoofed COMPLETED without owner_decision_ref MUST stay BLOCKED_OWNER_DECISION
        plan = rec.build_resumable_plan(
            report,
            prior_checkpoint={"source_boundary": boundary, "steps": [{"step_key": "A:AID-2027-1002", "state": "COMPLETED"}]},
        )
        self.assertEqual(plan["steps"][0]["state"], "BLOCKED_OWNER_DECISION")
        # verify_post_migration MUST reject COMPLETED non-APPROVED_BATCH step lacking owner_decision_ref
        errs = rec.verify_post_migration(
            report,
            {"schema_version": 1, "steps": [{"step_key": "A:AID-2027-1002", "disposition": "OWNER_DECISION_REQUIRED", "state": "COMPLETED"}]},
        )
        self.assertTrue(any("INVALID_OR_MISSING_OWNER_DECISION_REF" in e for e in errs), errs)
        # Arbitrary non-canonical owner_decision_ref MUST be rejected on both resume and post-migration
        plan_spoof = rec.build_resumable_plan(
            report,
            prior_checkpoint={"source_boundary": boundary, "steps": [{"step_key": "A:AID-2027-1002", "state": "COMPLETED", "owner_decision_ref": "fake-owner-approval"}]},
        )
        self.assertEqual(plan_spoof["steps"][0]["state"], "BLOCKED_OWNER_DECISION")
        errs_spoof = rec.verify_post_migration(
            report,
            {"schema_version": 1, "steps": [{"step_key": "A:AID-2027-1002", "disposition": "OWNER_DECISION_REQUIRED", "state": "COMPLETED", "owner_decision_ref": "fake-owner-approval"}]},
        )
        self.assertTrue(any("INVALID_OR_MISSING_OWNER_DECISION_REF" in e for e in errs_spoof), errs_spoof)

    def test_load_policy_rejects_malformed_nested_types(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p1 = Path(td) / "bad_abp.yaml"
            p1.write_text(yaml.safe_dump({"schema_version": 1, "approved_batch_prs": ["not-a-dict"]}), encoding="utf-8")
            with self.assertRaises(rec.AuthorityIncompleteError):
                rec.load_policy(p1)
            p2 = Path(td) / "bad_oaq.yaml"
            p2.write_text(yaml.safe_dump({"schema_version": 1, "owner_adjudication_queue": ["not-a-dict"]}), encoding="utf-8")
            with self.assertRaises(rec.AuthorityIncompleteError):
                rec.load_policy(p2)

    def test_verify_post_migration_validates_source_boundary_and_plan_digest(self) -> None:
        sb = {
            "authority_a_digest": "a" * 64,
            "authority_b_commit": "b" * 40,
            "authority_b_digest": "c" * 64,
            "tree_commit": "d" * 40,
        }
        clean_report = {
            "measurement_boundary": sb,
            "totals": {"b_status_counts": {"MERGED": 1}},
            "cardinality_violations": [],
            "slices": {
                "A_ref_only": [], "B_tree_only": [], "C_null_pr": [],
                "D_multi_aid_prs": [], "E_stale_claimed": [], "F_abandoned_no_history": [],
            },
        }
        steps = [{"step_key": "E:AID-2026-500", "state": "COMPLETED", "owner_decision_ref": "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/1759#issuecomment-100500"}]
        good_digest = rec._sha256_text(json.dumps({"source_boundary": sb, "steps": steps}, sort_keys=True))
        ok_fetch = lambda _r, _cid: {"author_association": "OWNER", "user": {"login": "oahcom"}, "body": "APPROVE E:AID-2026-500"}
        self.assertEqual(rec.verify_post_migration(clean_report, {"schema_version": 1, "source_boundary": sb, "plan_digest": good_digest, "steps": steps}, comment_fetcher=ok_fetch), [])
        errs_no_sb = rec.verify_post_migration(clean_report, {"schema_version": 1, "plan_digest": good_digest, "steps": steps})
        self.assertIn("INVALID_OR_MISSING_SOURCE_BOUNDARY", errs_no_sb)
        bad_sb = dict(sb, tree_commit="")
        errs_bad_sb = rec.verify_post_migration(clean_report, {"schema_version": 1, "source_boundary": bad_sb, "plan_digest": good_digest, "steps": steps})
        self.assertIn("INVALID_OR_MISSING_SOURCE_BOUNDARY", errs_bad_sb)
        tampered_steps = [{"step_key": "E:AID-2026-501", "state": "COMPLETED", "owner_decision_ref": "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/1759#issuecomment-100500"}]
        errs_tampered = rec.verify_post_migration(clean_report, {"schema_version": 1, "source_boundary": sb, "plan_digest": good_digest, "steps": tampered_steps})
        self.assertIn("INVALID_OR_MISMATCHED_PLAN_DIGEST", errs_tampered)

    def test_duplicate_branch_issue_reported_even_when_both_in_b(self) -> None:
        a_records = {
            "AID-2027-2001": {"work_item_id": "AID-2027-2001", "source_branch": "feat/shared", "issue_number": 999, "pull_request_number": 5001},
            "AID-2027-2002": {"work_item_id": "AID-2027-2002", "source_branch": "feat/shared", "issue_number": 999, "pull_request_number": 5002},
        }
        b_rows = {
            "AID-2027-2001": {"work_item_id": "AID-2027-2001", "status": "MERGED", "pull_request": 5001},
            "AID-2027-2002": {"work_item_id": "AID-2027-2002", "status": "MERGED", "pull_request": 5002},
        }
        report = rec.build_reconciliation_report(
            a_records, b_rows, {"AID-2027-2001", "AID-2027-2002"}, _base_policy(),
            a_digest="a" * 64, b_commit="b" * 40, b_digest="c" * 64, tree_commit="d" * 40,
        )
        self.assertEqual(report["slices"]["A_ref_only"], [])
        self.assertEqual(report["totals"]["duplicate_branch_issue_reservations"], 1)
        dups = report["duplicate_branch_issue_reservations"]
        self.assertEqual(len(dups), 1)
        self.assertEqual(dups[0]["aids"], ["AID-2027-2001", "AID-2027-2002"])
        self.assertTrue(dups[0]["all_in_b"])
        self.assertEqual(dups[0]["disposition"], "OWNER_DECISION_REQUIRED")

    def test_verify_post_migration_rejects_forged_approved_batch_and_duplicates(self) -> None:
        sb = {
            "authority_a_digest": "a" * 64,
            "authority_b_commit": "b" * 40,
            "authority_b_digest": "c" * 64,
            "tree_commit": "d" * 40,
        }
        clean_report = rec.build_reconciliation_report(
            {}, {}, set(), _base_policy(),
            a_digest="e" * 64, b_commit="f" * 40, b_digest="0" * 64, tree_commit="1" * 40,
        )
        forged_steps = [
            {"step_key": "A:AID-2026-447", "disposition": "APPROVED_BATCH", "state": "COMPLETED"},
            {"step_key": "D:PR-1685", "disposition": "APPROVED_BATCH", "state": "COMPLETED"},
        ]
        forged_digest = rec._sha256_text(json.dumps({"source_boundary": sb, "steps": forged_steps}, sort_keys=True))
        errs = rec.verify_post_migration(
            clean_report,
            {"schema_version": 1, "source_boundary": sb, "plan_digest": forged_digest, "step_count": 2, "steps": forged_steps},
            policy=_base_policy(),
        )
        self.assertIn("UNAPPROVED_BATCH_DISPOSITION_FORGERY: A:AID-2026-447", errs)
        self.assertIn("UNAPPROVED_BATCH_DISPOSITION_FORGERY: D:PR-1685", errs)

        dup_steps = [
            {"step_key": "D:PR-354", "disposition": "APPROVED_BATCH", "state": "COMPLETED"},
            {"step_key": "D:PR-354", "disposition": "APPROVED_BATCH", "state": "COMPLETED"},
        ]
        dup_digest = rec._sha256_text(json.dumps({"source_boundary": sb, "steps": dup_steps}, sort_keys=True))
        dup_errs = rec.verify_post_migration(
            clean_report,
            {"schema_version": 1, "source_boundary": sb, "plan_digest": dup_digest, "step_count": 2, "steps": dup_steps},
            policy=_base_policy(),
        )
        self.assertIn("DUPLICATE_PLAN_STEP_KEY: D:PR-354", dup_errs)


    def test_p1_01_claim_released_requires_closed_unmerged_pr_state(self) -> None:
        """P1-01: CLAIM_RELEASED MUST fail closed when predecessor PR is OPEN, MERGED, or UNAVAILABLE."""
        rec_a = {"work_item_id": "AID-2026-970", "commit_sha": "a" * 40, "pull_request_number": 7001, "repository": "oahcom/AiMemoryBrainArchitecture"}
        events = [{
            "event_type": "CLAIM_RELEASED",
            "work_item_id": "AID-2026-970",
            "claim_ref_sha": "a" * 40,
            "related_pr": 7001,
            "created_at": "2026-12-12T01:00:00Z",
            "_event_id": "ev1",
        }]
        for bad_state in ("OPEN", "MERGED", "UNAVAILABLE"):
            with self.subTest(state=bad_state):
                with self.assertRaises(rec.AuthorityIncompleteError):
                    rec._resolve_effective_a_pr("AID-2026-970", rec_a, events, pr_state_fn=lambda _pr, _repo: bad_state)
        self.assertIsNone(rec._resolve_effective_a_pr("AID-2026-970", rec_a, events, pr_state_fn=lambda _pr, _repo: "CLOSED"))

    def test_p1_02_verify_post_migration_enforces_real_owner_decision_evidence(self) -> None:
        """P1-02: Forged URLs, non-Owner authors, non-approval text, unbound targets, and bad SHA-256 MUST fail closed."""
        sb = {
            "authority_a_digest": "a" * 64,
            "authority_b_commit": "b" * 40,
            "authority_b_digest": "c" * 64,
            "tree_commit": "d" * 40,
        }
        clean_report = {
            "totals": {"b_status_counts": {"MERGED": 1}},
            "cardinality_violations": [],
            "slices": {
                "A_ref_only": [], "B_tree_only": [], "C_null_pr": [],
                "D_multi_aid_prs": [], "E_stale_claimed": [], "F_abandoned_no_history": [],
            },
        }
        url_ref = "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/1759#issuecomment-555"
        steps_url = [{"step_key": "E:AID-2026-500", "state": "COMPLETED", "owner_decision_ref": url_ref}]
        plan_url = {"schema_version": 1, "source_boundary": sb, "plan_digest": rec._sha256_text(json.dumps({"source_boundary": sb, "steps": steps_url}, sort_keys=True)), "steps": steps_url}

        # 1. Missing comment
        errs_missing = rec.verify_post_migration(clean_report, plan_url, comment_fetcher=lambda _r, _c: None)
        self.assertTrue(any("not found" in e for e in errs_missing), errs_missing)
        # 2. Non-Owner author
        errs_non_owner = rec.verify_post_migration(
            clean_report, plan_url,
            comment_fetcher=lambda _r, _c: {"author_association": "NONE", "user": {"login": "stranger"}, "body": "APPROVE E:AID-2026-500"},
        )
        self.assertTrue(any("not an authorized Owner" in e for e in errs_non_owner), errs_non_owner)
        # 3. Wrong decision content (REJECT)
        errs_reject = rec.verify_post_migration(
            clean_report, plan_url,
            comment_fetcher=lambda _r, _c: {"author_association": "OWNER", "user": {"login": "oahcom"}, "body": "REJECT E:AID-2026-500"},
        )
        self.assertTrue(any("unambiguous APPROVE" in e for e in errs_reject), errs_reject)
        # 4. Unbound target
        errs_unbound = rec.verify_post_migration(
            clean_report, plan_url,
            comment_fetcher=lambda _r, _c: {"author_association": "OWNER", "user": {"login": "oahcom"}, "body": "APPROVE unrelated"},
        )
        self.assertTrue(any("does not bind step" in e for e in errs_unbound), errs_unbound)
        # 5. Structured attestation with forged digest fails, real digest passes
        real_body = "OWNER APPROVE E:AID-2026-500"
        real_sha = hashlib.sha256(real_body.encode("utf-8")).hexdigest()
        bad_att = {"issue": "oahcom/AiMemoryBrainArchitecture#1759", "comment_id": 555, "approver": "oahcom", "evidence_sha256": "0" * 64}
        steps_bad = [{"step_key": "E:AID-2026-500", "state": "COMPLETED", "owner_decision_ref": bad_att}]
        plan_bad = {"schema_version": 1, "source_boundary": sb, "plan_digest": rec._sha256_text(json.dumps({"source_boundary": sb, "steps": steps_bad}, sort_keys=True)), "steps": steps_bad}
        errs_bad_sha = rec.verify_post_migration(
            clean_report, plan_bad,
            comment_fetcher=lambda _r, _c: {"author_association": "OWNER", "user": {"login": "oahcom"}, "body": real_body},
        )
        self.assertTrue(any("evidence_sha256 mismatch" in e for e in errs_bad_sha), errs_bad_sha)

        good_att = dict(bad_att, evidence_sha256=real_sha)
        steps_good = [{"step_key": "E:AID-2026-500", "state": "COMPLETED", "owner_decision_ref": good_att}]
        plan_good = {"schema_version": 1, "source_boundary": sb, "plan_digest": rec._sha256_text(json.dumps({"source_boundary": sb, "steps": steps_good}, sort_keys=True)), "steps": steps_good}
        self.assertEqual(
            rec.verify_post_migration(
                clean_report, plan_good,
                comment_fetcher=lambda _r, _c: {"author_association": "OWNER", "user": {"login": "oahcom"}, "body": real_body},
            ),
            [],
        )



    def test_p1_01_rejects_cross_repo_comment_commit_and_issue_attestations(self) -> None:
        sb = {
            "authority_a_digest": "a" * 64,
            "authority_b_commit": "b" * 40,
            "authority_b_digest": "c" * 64,
            "tree_commit": "d" * 40,
        }
        clean_report = {
            "totals": {"b_status_counts": {"MERGED": 1}},
            "cardinality_violations": [],
            "slices": {
                "A_ref_only": [], "B_tree_only": [], "C_null_pr": [],
                "D_multi_aid_prs": [], "E_stale_claimed": [], "F_abandoned_no_history": [],
            },
        }
        # 1. Cross-repo comment URL (attacker is OWNER of attacker/evil) MUST fail closed
        evil_comment_url = "https://github.com/attacker/evil/issues/1#issuecomment-999"
        steps_c = [{"step_key": "E:AID-2026-500", "state": "COMPLETED", "owner_decision_ref": evil_comment_url}]
        plan_c = {"schema_version": 1, "source_boundary": sb, "plan_digest": rec._sha256_text(json.dumps({"source_boundary": sb, "steps": steps_c}, sort_keys=True)), "steps": steps_c}
        errs_c = rec.verify_post_migration(
            clean_report, plan_c,
            comment_fetcher=lambda _r, _cid: {"author_association": "OWNER", "user": {"login": "attacker"}, "body": "APPROVE E:AID-2026-500"},
        )
        self.assertTrue(any("does not match expected repository" in e for e in errs_c), errs_c)
        self.assertIsNone(rec._validate_owner_decision_ref(evil_comment_url))

        # 2. Cross-repo commit URL MUST fail closed
        evil_commit_url = f"https://github.com/attacker/evil/commit/{'1' * 40}"
        steps_k = [{"step_key": "E:AID-2026-500", "state": "COMPLETED", "owner_decision_ref": evil_commit_url}]
        plan_k = {"schema_version": 1, "source_boundary": sb, "plan_digest": rec._sha256_text(json.dumps({"source_boundary": sb, "steps": steps_k}, sort_keys=True)), "steps": steps_k}
        errs_k = rec.verify_post_migration(
            clean_report, plan_k,
            commit_fetcher=lambda _r, sha: {"sha": sha, "author": {"login": "oahcom"}, "commit": {"message": "APPROVE E:AID-2026-500"}},
            permission_fetcher=lambda _r, _u: "admin",
            commit_branch_checker=lambda _r, _s, _b: (True, "main"),
        )
        self.assertTrue(any("does not match expected repository" in e for e in errs_k), errs_k)
        self.assertIsNone(rec._validate_owner_decision_ref(evil_commit_url))

        # 3. Cross-repo structured issue attestation MUST fail closed
        real_body = "OWNER APPROVE E:AID-2026-500"
        real_sha = hashlib.sha256(real_body.encode("utf-8")).hexdigest()
        evil_att = {"issue": "attacker/evil#1", "comment_id": 999, "approver": "attacker", "evidence_sha256": real_sha}
        steps_i = [{"step_key": "E:AID-2026-500", "state": "COMPLETED", "owner_decision_ref": evil_att}]
        plan_i = {"schema_version": 1, "source_boundary": sb, "plan_digest": rec._sha256_text(json.dumps({"source_boundary": sb, "steps": steps_i}, sort_keys=True)), "steps": steps_i}
        errs_i = rec.verify_post_migration(
            clean_report, plan_i,
            comment_fetcher=lambda _r, _cid: {"author_association": "OWNER", "user": {"login": "attacker"}, "body": real_body},
        )
        self.assertTrue(any("does not match expected repository" in e for e in errs_i), errs_i)
        self.assertIsNone(rec._validate_owner_decision_ref(evil_att))

    def test_p1_02_commit_approval_requires_authorized_author_and_protected_branch(self) -> None:
        sb = {
            "authority_a_digest": "a" * 64,
            "authority_b_commit": "b" * 40,
            "authority_b_digest": "c" * 64,
            "tree_commit": "d" * 40,
        }
        clean_report = {
            "totals": {"b_status_counts": {"MERGED": 1}},
            "cardinality_violations": [],
            "slices": {
                "A_ref_only": [], "B_tree_only": [], "C_null_pr": [],
                "D_multi_aid_prs": [], "E_stale_claimed": [], "F_abandoned_no_history": [],
            },
        }
        sha = "a" * 40
        commit_url = f"https://github.com/oahcom/AiMemoryBrainArchitecture/commit/{sha}"
        steps = [{"step_key": "E:AID-2026-500", "state": "COMPLETED", "owner_decision_ref": commit_url}]
        plan = {"schema_version": 1, "source_boundary": sb, "plan_digest": rec._sha256_text(json.dumps({"source_boundary": sb, "steps": steps}, sort_keys=True)), "steps": steps}

        # 1. Missing GitHub author -> fail closed
        errs_no_author = rec.verify_post_migration(
            clean_report, plan,
            commit_fetcher=lambda _r, s: {"sha": s, "commit": {"message": "APPROVE E:AID-2026-500"}},
            permission_fetcher=lambda _r, _u: "admin",
            commit_branch_checker=lambda _r, _s, _b: (True, "main"),
        )
        self.assertTrue(any("missing verified GitHub author" in e for e in errs_no_author), errs_no_author)

        # 2. Unauthorized commit author (permission=read) -> fail closed
        errs_unauth = rec.verify_post_migration(
            clean_report, plan,
            commit_fetcher=lambda _r, s: {"sha": s, "author": {"login": "stranger"}, "commit": {"message": "APPROVE E:AID-2026-500"}},
            permission_fetcher=lambda _r, _u: "read",
            commit_branch_checker=lambda _r, _s, _b: (True, "main"),
        )
        self.assertTrue(any("not an authorized Owner/approver" in e for e in errs_unauth), errs_unauth)

        # 3. Authorized author but commit NOT on protected branch (e.g. unmerged fork/branch) -> fail closed
        errs_branch = rec.verify_post_migration(
            clean_report, plan,
            commit_fetcher=lambda _r, s: {"sha": s, "author": {"login": "oahcom"}, "commit": {"message": "APPROVE E:AID-2026-500"}},
            permission_fetcher=lambda _r, _u: "admin",
            commit_branch_checker=lambda _r, _s, _b: (False, "not in protected branch history ['main']"),
        )
        self.assertTrue(any("failed protected-branch check" in e for e in errs_branch), errs_branch)

        # 4. Positive path: target repo + authorized author + protected branch + unambiguous APPROVE -> PASS
        self.assertEqual(
            rec.verify_post_migration(
                clean_report, plan,
                commit_fetcher=lambda _r, s: {"sha": s, "author": {"login": "oahcom"}, "commit": {"message": "APPROVE E:AID-2026-500"}},
                permission_fetcher=lambda _r, _u: "admin",
                commit_branch_checker=lambda _r, _s, _b: (True, "main"),
            ),
            [],
        )

    def test_p1_structured_owner_decision_ref_idempotent_double_resume_and_verify(self) -> None:
        """P1-1: Structured attestation dict survives double build_resumable_plan and passes verify_post_migration."""
        import copy
        real_body = "OWNER APPROVE E:AID-2026-500"
        real_sha = hashlib.sha256(real_body.encode("utf-8")).hexdigest()
        att_dict = {
            "issue": "oahcom/AiMemoryBrainArchitecture#1759",
            "comment_id": 777,
            "approver": "oahcom",
            "evidence_sha256": real_sha,
        }
        b_rows = {
            "AID-2026-500": {"work_item_id": "AID-2026-500", "status": "CLAIMED", "pull_request": 500},
        }
        report = rec.build_reconciliation_report(
            {}, b_rows, {"AID-2026-500"}, _base_policy(),
            a_digest="a" * 64, b_commit="b" * 40, b_digest="c" * 40, tree_commit="d" * 40,
        )
        plan0 = rec.build_resumable_plan(report)
        self.assertTrue(any(s["step_key"] == "E:AID-2026-500" for s in plan0["steps"]))

        resume1 = copy.deepcopy(plan0)
        for step in resume1["steps"]:
            if step["step_key"] == "E:AID-2026-500":
                step["state"] = "COMPLETED"
                step["owner_decision_ref"] = dict(att_dict)
            else:
                step["state"] = "COMPLETED"
                step["owner_decision_ref"] = "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/1759#issuecomment-778"

        plan1 = rec.build_resumable_plan(report, prior_checkpoint=resume1)
        e_step1 = next(s for s in plan1["steps"] if s["step_key"] == "E:AID-2026-500")
        self.assertEqual(e_step1["state"], "COMPLETED_SKIPPED_ON_RESUME")
        self.assertIsInstance(e_step1["owner_decision_ref"], dict)
        self.assertEqual(e_step1["owner_decision_ref"], att_dict)

        plan2 = rec.build_resumable_plan(report, prior_checkpoint=plan1)
        e_step2 = next(s for s in plan2["steps"] if s["step_key"] == "E:AID-2026-500")
        self.assertEqual(e_step2["state"], "COMPLETED_SKIPPED_ON_RESUME")
        self.assertIsInstance(e_step2["owner_decision_ref"], dict)
        self.assertEqual(e_step2["owner_decision_ref"], att_dict)

        clean_report = rec.build_reconciliation_report(
            {"AID-2026-500": {"work_item_id": "AID-2026-500", "status": "MERGED", "pull_request": 500}},
            {"AID-2026-500": {"work_item_id": "AID-2026-500", "status": "MERGED", "pull_request": 500}},
            {"AID-2026-500"}, _base_policy(),
            a_digest="a" * 64, b_commit="b" * 40, b_digest="c" * 40, tree_commit="d" * 40,
        )

        def fake_fetch(repo: str, comment_id: int) -> dict[str, Any]:
            if comment_id == 777:
                return {"user": {"login": "oahcom"}, "author_association": "OWNER", "body": real_body}
            return {"user": {"login": "oahcom"}, "author_association": "OWNER", "body": "OWNER APPROVE C:AID-2026-500"}

        errors = rec.verify_post_migration(
            clean_report, plan2,
            expected_repo="oahcom/AiMemoryBrainArchitecture",
            comment_fetcher=fake_fetch,
        )
        self.assertEqual(errors, [])

    def test_p1_read_authority_a_forwards_repository_to_pr_state_fn(self) -> None:
        """P1-2: read_authority_a retains repository and forwards it to pr_state_fn even from non-default cwd."""
        with tempfile.TemporaryDirectory() as td, tempfile.TemporaryDirectory() as other_cwd:
            repo = Path(td) / "repo"
            repo.mkdir()
            _run_git(repo, "init", "-b", "main", "-q")
            _run_git(repo, "config", "user.email", "test@example.com")
            _run_git(repo, "config", "user.name", "Test")
            (repo / "README.md").write_text("hi\n", encoding="utf-8")
            (repo / "scripts" / "ci" / "baselines").mkdir(parents=True, exist_ok=True)
            (repo / "scripts" / "ci" / "baselines" / "aid-claim-orphan-refs.txt").write_text("# empty\n", encoding="utf-8")
            _run_git(repo, "add", "README.md", "scripts/ci/baselines/aid-claim-orphan-refs.txt")
            _run_git(repo, "commit", "-m", "init", "-q")

            claim_sha1 = _create_orphan_ref(
                repo,
                "refs/remotes/origin/aid-claims/AID-2026-888",
                {
                    "scripts/ci/aid-claims/records/AID-2026-888.yaml": yaml.safe_dump(
                        {
                            "schema_version": 2,
                            "work_item_id": "AID-2026-888",
                            "status": "CLAIMED",
                            "repository": "custom-org/custom-repo",
                            "claim": {
                                "issue_number": 1759,
                                "pull_request_number": 888,
                                "source_branch": "feat/issue-1759",
                            },
                        },
                        sort_keys=False,
                    )
                },
                "add claim record 888",
            )
            _create_orphan_ref(
                repo,
                "refs/remotes/origin/aid-claim-events/AID-2026-888/20261212T010000Z-a-release",
                {
                    "scripts/ci/aid-claims/events/AID-2026-888/20261212T010000Z-a-release.yaml": yaml.safe_dump(
                        {
                            "schema_version": 1,
                            "event_id": "20261212T010000Z-a-release",
                            "work_item_id": "AID-2026-888",
                            "event_type": "CLAIM_RELEASED",
                            "actor": "tester",
                            "created_at": "2026-12-12T01:00:00Z",
                            "reason": "release old pr",
                            "related_pr": 888,
                            "repository": "custom-org/event-repo",
                            "claim_ref_sha": claim_sha1,
                        },
                        sort_keys=False,
                    )
                },
                "release 888",
            )

            seen_calls: list[tuple[int, str | None]] = []

            def spy_state_fn(pr_num: int, repo_slug: str | None) -> str:
                seen_calls.append((pr_num, repo_slug))
                return "CLOSED"

            old_cwd = os.getcwd()
            try:
                os.chdir(other_cwd)
                records, _digest = rec.read_authority_a(repo, pr_state_fn=spy_state_fn)
            finally:
                os.chdir(old_cwd)

            self.assertIn("AID-2026-888", records)
            self.assertEqual(records["AID-2026-888"].get("repository"), "custom-org/custom-repo")
            self.assertEqual(seen_calls, [(888, "custom-org/event-repo")])

            claim_sha2 = _create_orphan_ref(
                repo,
                "refs/remotes/origin/aid-claims/AID-2026-889",
                {
                    "scripts/ci/aid-claims/records/AID-2026-889.yaml": yaml.safe_dump(
                        {
                            "schema_version": 2,
                            "work_item_id": "AID-2026-889",
                            "status": "CLAIMED",
                            "claim": {
                                "issue_number": 1759,
                                "pull_request_number": 889,
                                "source_branch": "feat/issue-1759",
                                "repository": "custom-org/fallback-repo",
                            },
                        },
                        sort_keys=False,
                    )
                },
                "add claim record 889",
            )
            _create_orphan_ref(
                repo,
                "refs/remotes/origin/aid-claim-events/AID-2026-889/20261212T010000Z-a-release",
                {
                    "scripts/ci/aid-claims/events/AID-2026-889/20261212T010000Z-a-release.yaml": yaml.safe_dump(
                        {
                            "schema_version": 1,
                            "event_id": "20261212T010000Z-a-release",
                            "work_item_id": "AID-2026-889",
                            "event_type": "CLAIM_RELEASED",
                            "actor": "tester",
                            "created_at": "2026-12-12T01:00:00Z",
                            "reason": "release old pr",
                            "related_pr": 889,
                            "claim_ref_sha": claim_sha2,
                        },
                        sort_keys=False,
                    )
                },
                "release 889",
            )
            seen_calls.clear()
            old_cwd = os.getcwd()
            try:
                os.chdir(other_cwd)
                records2, _digest2 = rec.read_authority_a(repo, pr_state_fn=spy_state_fn)
            finally:
                os.chdir(old_cwd)
            self.assertIn((889, "custom-org/fallback-repo"), seen_calls)
            self.assertEqual(records2["AID-2026-889"].get("repository"), "custom-org/fallback-repo")


    def test_owner_authority_rejects_member_collaborator_and_negated_approval_text(self) -> None:
        """P1-01 & P1-02: MEMBER/COLLABORATOR/write cannot self-approve; negated text fails closed."""
        import claim_reconciliation_verify as v

        comment_url = "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/1759#issuecomment-77777"
        commit_url = "https://github.com/oahcom/AiMemoryBrainArchitecture/commit/" + ("a" * 40)

        for bad_assoc in ("MEMBER", "COLLABORATOR"):
            ok, reason = v.verify_owner_decision_evidence(
                comment_url,
                step_key="E:AID-2026-500",
                work_item_id="AID-2026-500",
                comment_fetcher=lambda _r, _cid, _a=bad_assoc: {
                    "body": "APPROVED E:AID-2026-500",
                    "author_association": _a,
                    "user": {"login": "regular-dev"},
                },
            )
            self.assertFalse(ok, f"expected {bad_assoc} to be denied: {reason}")

        for bad_perm in ("write", "maintain"):
            ok, reason = v.verify_owner_decision_evidence(
                commit_url,
                step_key="E:AID-2026-500",
                work_item_id="AID-2026-500",
                commit_fetcher=lambda _r, _sha: {
                    "sha": "a" * 40,
                    "author": {"login": "regular-dev"},
                    "commit": {"message": "APPROVED E:AID-2026-500"},
                },
                permission_fetcher=lambda _r, _u, _p=bad_perm: _p,
                commit_branch_checker=lambda _r, _sha, _b: (True, "ok"),
            )
            self.assertFalse(ok, f"expected commit perm {bad_perm} to be denied: {reason}")

        ok_wl, reason_wl = v.verify_owner_decision_evidence(
            comment_url,
            step_key="E:AID-2026-500",
            work_item_id="AID-2026-500",
            allowed_approvers=frozenset({"owner-i-lead"}),
            comment_fetcher=lambda _r, _cid: {
                "body": "APPROVED E:AID-2026-500",
                "author_association": "MEMBER",
                "user": {"login": "owner-i-lead"},
            },
        )
        self.assertTrue(ok_wl, reason_wl)

        for negated in (
            "DO NOT APPROVE E:AID-2026-500",
            "Do not approved E:AID-2026-500",
            "Cannot approve E:AID-2026-500",
            "NOT APPROVED E:AID-2026-500",
            "不同意 APPROVE E:AID-2026-500",
        ):
            ok_c, _ = v.verify_owner_decision_evidence(
                comment_url,
                step_key="E:AID-2026-500",
                work_item_id="AID-2026-500",
                comment_fetcher=lambda _r, _cid, _b=negated: {
                    "body": _b,
                    "author_association": "OWNER",
                    "user": {"login": "oahcom"},
                },
            )
            self.assertFalse(ok_c, f"expected negated comment denied: {negated}")
            ok_k, _ = v.verify_owner_decision_evidence(
                commit_url,
                step_key="E:AID-2026-500",
                work_item_id="AID-2026-500",
                commit_fetcher=lambda _r, _sha, _b=negated: {
                    "sha": "a" * 40,
                    "author": {"login": "oahcom"},
                    "commit": {"message": _b},
                },
                permission_fetcher=lambda _r, _u: "admin",
                commit_branch_checker=lambda _r, _sha, _b: (True, "ok"),
            )
            self.assertFalse(ok_k, f"expected negated commit denied: {negated}")

if __name__ == "__main__":
    unittest.main()
