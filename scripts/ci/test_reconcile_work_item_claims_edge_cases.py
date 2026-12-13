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
import unittest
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
            rc = rec.main(["--repo-root", str(repo), "--policy", str(policy_path)])
            self.assertEqual(rc, 0)
            a_records, _ = rec.read_authority_a(repo)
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
        self.assertEqual(rec.verify_post_migration(clean_report, {"schema_version": 1, "source_boundary": sb, "plan_digest": good_digest, "steps": steps}), [])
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

if __name__ == "__main__":
    unittest.main()
