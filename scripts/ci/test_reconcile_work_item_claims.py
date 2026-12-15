#!/usr/bin/env python3
"""Adversarial unit tests for Issue #1759 work-item claim reconciliation tooling."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))

import claim_reconciliation_verify  # noqa: E402
import reconcile_work_item_claims as rec  # noqa: E402


def _run_git(repo: Path, *args: str) -> str:
    res = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        check=True,
    )
    return res.stdout.strip()


def _init_fixture_repo(root: Path) -> Path:
    repo = root / "repo"
    repo.mkdir()
    _run_git(repo, "init", "-b", "main")
    _run_git(repo, "config", "user.name", "Test Bot")
    _run_git(repo, "config", "user.email", "test@example.com")
    baseline = repo / rec.DEFAULT_ORPHAN_BASELINE
    baseline.parent.mkdir(parents=True, exist_ok=True)
    baseline.write_text("# test orphan ref baseline\n", encoding="utf-8")
    return repo


def _commit_files(repo: Path, files: dict[str, str], msg: str) -> str:
    for rel, content in files.items():
        p = repo / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
    _run_git(repo, "add", "-A")
    _run_git(repo, "commit", "-m", msg)
    return _run_git(repo, "rev-parse", "HEAD")


def _create_orphan_ref(repo: Path, ref_name: str, files: dict[str, str], msg: str) -> str:
    _run_git(repo, "checkout", "--orphan", "tmp-orphan")
    _run_git(repo, "rm", "-rf", "--ignore-unmatch", ".")
    for rel, content in files.items():
        p = repo / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
    _run_git(repo, "add", "-A")
    _run_git(repo, "commit", "-m", msg)
    sha = _run_git(repo, "rev-parse", "HEAD")
    _run_git(repo, "update-ref", ref_name, sha)
    _run_git(repo, "checkout", "-f", "main")
    _run_git(repo, "branch", "-D", "tmp-orphan")
    return sha


def _base_policy() -> dict:
    return {
        "schema_version": 1,
        "policy_id": "TEST-POLICY",
        "cardinality": {"default_max_aids_per_pr": 1, "fail_closed_on_unapproved_multi_aid": True},
        "approved_batch_prs": {
            354: {"disposition": "APPROVED_BATCH", "aids": ["AID-2026-023", "AID-2026-024"]},
        },
        "owner_adjudication_queue": [
            {"id": "Q01", "slice": "SLICE_A_REF_ONLY", "aids": ["AID-2026-447", "AID-2026-449"]},
            {"id": "Q06", "slice": "SLICE_D_MULTI_AID_PR", "prs": [1329], "aids": ["AID-2026-151", "AID-2026-174"]},
        ],
    }


class TestReconcileWorkItemClaims(unittest.TestCase):
    def test_real_repo_policy_loads_and_covers_all_12_questions(self) -> None:
        repo_root = Path(__file__).resolve().parents[2]
        policy = rec.load_policy(None)
        self.assertEqual(policy["issue_ref"], "#1759")
        q_ids = [q["id"] for q in policy["owner_adjudication_queue"]]
        self.assertEqual(q_ids, [f"Q{i:02d}" for i in range(1, 13)])
        for batch_pr in (354, 625, 1056, 1067):
            self.assertIn(batch_pr, policy["approved_batch_prs"])

    def test_fail_closed_exit_2_on_missing_or_corrupt_authorities(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = _init_fixture_repo(Path(td))
            policy_path = repo / "policy.yaml"
            policy_path.write_text(yaml.safe_dump(_base_policy()), encoding="utf-8")
            _commit_files(repo, {"README.md": "init\n"}, "init")

            # Missing B ref -> exit 2
            rc = rec.main(["--repo-root", str(repo), "--policy", str(policy_path)])
            self.assertEqual(rc, 2)

            # Corrupt B YAML -> exit 2
            _create_orphan_ref(repo, rec.DEFAULT_B_REF, {rec.DEFAULT_B_PATH: "claims: [unterminated"}, "bad-b")
            rc = rec.main(["--repo-root", str(repo), "--policy", str(policy_path)])
            self.assertEqual(rc, 2)

            # Duplicate work_item_id in B -> exit 2
            dup_b = yaml.safe_dump({
                "schema_version": 2,
                "claims": [
                    {"work_item_id": "AID-2026-001", "status": "MERGED", "pull_request": 1, "owner_work_item": "AID-2026-001"},
                    {"work_item_id": "AID-2026-001", "status": "CLAIMED", "pull_request": 2, "owner_work_item": "AID-2026-001"},
                ],
            })
            _create_orphan_ref(repo, rec.DEFAULT_B_REF, {rec.DEFAULT_B_PATH: dup_b}, "dup-b")
            rc = rec.main(["--repo-root", str(repo), "--policy", str(policy_path)])
            self.assertEqual(rc, 2)

            # Valid B, corrupt A record -> exit 2
            good_b = yaml.safe_dump({"schema_version": 2, "claims": []})
            _create_orphan_ref(repo, rec.DEFAULT_B_REF, {rec.DEFAULT_B_PATH: good_b}, "good-b")
            _create_orphan_ref(
                repo,
                f"{rec.DEFAULT_A_PREFIX}/AID-2026-999",
                {"scripts/ci/aid-claims/records/AID-2026-999.yaml": "work_item_id: AID-2026-WRONG\n"},
                "bad-a",
            )
            rc = rec.main(["--repo-root", str(repo), "--policy", str(policy_path)])
            self.assertEqual(rc, 2)

    def test_all_six_slices_cardinality_enforcement_and_resumable_plan(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            repo = _init_fixture_repo(tmp)
            policy_path = repo / "policy.yaml"
            policy_path.write_text(yaml.safe_dump(_base_policy()), encoding="utf-8")

            # Tree manifests: AID-2026-900 (tree-only), AID-2026-500 (stale claimed), AID-2026-023/024 (approved batch)
            _commit_files(
                repo,
                {
                    "14-ai-development/work-items/AID-2026-900/manifest.yaml": "work_item_id: AID-2026-900\n",
                    "14-ai-development/work-items/AID-2026-500/manifest.yaml": "work_item_id: AID-2026-500\n",
                    "14-ai-development/work-items/AID-2026-023/manifest.yaml": "work_item_id: AID-2026-023\n",
                    "14-ai-development/work-items/AID-2026-024/manifest.yaml": "work_item_id: AID-2026-024\n",
                },
                "manifests",
            )

            # Authority A: 447 & 449 share branch+issue (Slice A duplicate), 448 null-issue
            for aid, issue, branch in (
                ("AID-2026-447", 719, "fix/branch-freshness-doctrine"),
                ("AID-2026-449", 719, "fix/branch-freshness-doctrine"),
                ("AID-2026-448", None, "manual"),
            ):
                a_yaml = yaml.safe_dump({
                    "schema_version": 1,
                    "work_item_id": aid,
                    "status": "CLAIMED",
                    "claim": {
                        "issue_number": issue,
                        "pull_request_number": None,
                        "source_branch": branch,
                        "created_at": "2026-11-29T00:00:00Z",
                    },
                })
                _create_orphan_ref(
                    repo,
                    f"{rec.DEFAULT_A_PREFIX}/{aid}",
                    {f"scripts/ci/aid-claims/records/{aid}.yaml": a_yaml},
                    f"claim-{aid}",
                )

            # Authority B ledger covering Slices C, D (approved + pending + unapproved), E, F
            b_yaml = yaml.safe_dump({
                "schema_version": 2,
                "claims": [
                    {"work_item_id": "AID-2026-004", "status": "MERGED", "pull_request": None, "owner_work_item": "AID-2026-004", "merge_commit_sha": "abc123", "history": []},
                    {"work_item_id": "AID-2026-262", "status": "CLAIMED", "pull_request": None, "owner_work_item": "AID-2026-262", "merge_commit_sha": None, "history": []},
                    {"work_item_id": "AID-2026-023", "status": "MERGED", "pull_request": 354, "owner_work_item": "AID-2026-023", "history": []},
                    {"work_item_id": "AID-2026-024", "status": "MERGED", "pull_request": 354, "owner_work_item": "AID-2026-024", "history": []},
                    {"work_item_id": "AID-2026-151", "status": "MERGED", "pull_request": 1329, "owner_work_item": "AID-2026-151", "history": []},
                    {"work_item_id": "AID-2026-174", "status": "MERGED", "pull_request": 1329, "owner_work_item": "AID-2026-174", "history": []},
                    {"work_item_id": "AID-2026-701", "status": "CLAIMED", "pull_request": 9999, "owner_work_item": "AID-2026-701", "history": []},
                    {"work_item_id": "AID-2026-702", "status": "CLAIMED", "pull_request": 9999, "owner_work_item": "AID-2026-702", "history": []},
                    {"work_item_id": "AID-2026-500", "status": "CLAIMED", "pull_request": 500, "owner_work_item": "AID-2026-500", "history": []},
                    {"work_item_id": "AID-2026-187", "status": "ABANDONED", "pull_request": 187, "owner_work_item": "AID-2026-187", "history": []},
                ],
            })
            _create_orphan_ref(repo, rec.DEFAULT_B_REF, {rec.DEFAULT_B_PATH: b_yaml}, "b-ledger")

            # Read-only dry-run succeeds (RC=0) without --enforce-cardinality
            plan1_path = tmp / "plan1.json"
            rc_dry = rec.main(["--repo-root", str(repo), "--policy", str(policy_path), "--emit-plan", str(plan1_path)])
            self.assertEqual(rc_dry, 0)

            # With --enforce-cardinality, unapproved PR #9999 MUST fail closed (RC=1)
            rc_enforce = rec.main(["--repo-root", str(repo), "--policy", str(policy_path), "--enforce-cardinality"])
            self.assertEqual(rc_enforce, 1)

            # Inspect deterministic report structure directly
            policy = rec.load_policy(policy_path)
            a_recs, a_dig = rec.read_authority_a(repo)
            b_rows, b_com, b_dig = rec.read_authority_b(repo)
            tree_aids, tree_com = rec.read_tree_work_items(repo)
            report = rec.build_reconciliation_report(
                a_recs, b_rows, tree_aids, policy,
                a_digest=a_dig, b_commit=b_com, b_digest=b_dig, tree_commit=tree_com,
            )

            self.assertEqual(report["totals"]["slice_a_ref_only"], 3)
            self.assertEqual(report["totals"]["slice_b_tree_only"], 1)
            self.assertEqual(report["totals"]["slice_c_null_pr"], 2)
            self.assertEqual(report["totals"]["slice_d_multi_aid_prs"], 3)
            self.assertEqual(report["totals"]["slice_d_unapproved_violations"], 2)
            self.assertEqual([v["pull_request"] for v in report["cardinality_violations"]], [1329, 9999])
            self.assertEqual(report["totals"]["slice_e_stale_claimed"], 1)
            self.assertEqual(report["totals"]["slice_f_abandoned_no_history"], 1)

            # Verify Slice A flags
            by_a = {item["work_item_id"]: item for item in report["slices"]["A_ref_only"]}
            self.assertIn("DUPLICATE_BRANCH_ISSUE_RESERVATION", by_a["AID-2026-447"]["flags"])
            self.assertIn("NULL_ISSUE", by_a["AID-2026-448"]["flags"])

            # Verify resumable checkpoint skips completed steps
            plan1 = json.loads(plan1_path.read_text(encoding="utf-8"))
            plan1["steps"][0]["state"] = "COMPLETED"
            plan1["steps"][0]["owner_decision_ref"] = "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/1759#issuecomment-100001"
            completed_key = plan1["steps"][0]["step_key"]
            plan1_path.write_text(json.dumps(plan1), encoding="utf-8")

            plan2_path = tmp / "plan2.json"
            rec.main([
                "--repo-root", str(repo),
                "--policy", str(policy_path),
                "--resume-from", str(plan1_path),
                "--emit-plan", str(plan2_path),
            ])
            plan2 = json.loads(plan2_path.read_text(encoding="utf-8"))
            self.assertEqual(plan2["completed_on_resume"], 1)
            resumed_step = next(s for s in plan2["steps"] if s["step_key"] == completed_key)
            self.assertEqual(resumed_step["state"], "COMPLETED_SKIPPED_ON_RESUME")

            # Verify post-migration check FAILS (RC=1) when completed step is still present in live state
            rc_post_fail = rec.main([
                "--repo-root", str(repo),
                "--policy", str(policy_path),
                "--verify-post-migration", str(plan1_path),
            ])
            self.assertEqual(rc_post_fail, 1)

    def test_verify_post_migration_passes_when_reconciled(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            repo = _init_fixture_repo(tmp)
            policy_path = repo / "policy.yaml"
            policy_path.write_text(yaml.safe_dump(_base_policy()), encoding="utf-8")
            _commit_files(
                repo,
                {"14-ai-development/work-items/AID-2026-500/manifest.yaml": "work_item_id: AID-2026-500\n"},
                "manifest",
            )
            # Clean B ledger: AID-2026-500 transitioned to MERGED, PR #354 approved batch, no violations
            clean_b = yaml.safe_dump({
                "schema_version": 2,
                "claims": [
                    {"work_item_id": "AID-2026-500", "status": "MERGED", "pull_request": 500, "owner_work_item": "AID-2026-500", "history": [{"from": "CLAIMED", "to": "MERGED"}]},
                ],
            })
            _create_orphan_ref(repo, rec.DEFAULT_B_REF, {rec.DEFAULT_B_PATH: clean_b}, "clean-b")
            plan_path = tmp / "completed-plan.json"
            sb = {
                "authority_a_digest": "a" * 64,
                "authority_b_commit": "b" * 40,
                "authority_b_digest": "c" * 64,
                "tree_commit": "d" * 40,
            }
            steps = [{"step_key": "E:AID-2026-500", "state": "COMPLETED", "owner_decision_ref": "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/1759#issuecomment-100500"}]
            plan_digest = rec._sha256_text(json.dumps({"source_boundary": sb, "steps": steps}, sort_keys=True))
            plan_path.write_text(
                json.dumps({"schema_version": 1, "source_boundary": sb, "plan_digest": plan_digest, "steps": steps}),
                encoding="utf-8",
            )
            def _ok_comment(_repo: str, cid: int) -> dict:
                return {
                    "id": cid,
                    "author_association": "OWNER",
                    "user": {"login": "oahcom"},
                    "body": "OWNER APPROVE E:AID-2026-500 reconciliation step",
                }

            orig_verify = rec.verify_owner_decision_evidence
            with mock.patch.object(
                rec,
                "verify_owner_decision_evidence",
                side_effect=lambda raw_ref, **kw: orig_verify(raw_ref, comment_fetcher=_ok_comment, **{k: v for k, v in kw.items() if k != "comment_fetcher"}),
            ):
                rc = rec.main([
                    "--repo-root", str(repo),
                    "--policy", str(policy_path),
                    "--verify-post-migration", str(plan_path),
                ])
            self.assertEqual(rc, 0)


    def test_quarantine_attestation_and_orphan_baseline_handling(self) -> None:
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
            original_tip = _create_orphan_ref(
                repo,
                "refs/remotes/origin/aid-claims/AID-2026-456",
                {"scripts/ci/aid-claims/records/AID-2026-456.yaml": "work_item_id: AID-2026-456\n"},
                "original-claim-tip",
            )
            att_yaml = yaml.safe_dump({
                "schema_version": 1,
                "work_item_id": "AID-2026-456",
                "status": "QUARANTINED",
                "authorization_established": False,
                "approved_issue": "oahcom/AiMemoryBrainArchitecture#1810",
                "attestation": {
                    "original_tip_sha": original_tip,
                    "reason": "Quarantined legacy unverified claim ref",
                    "quarantined_at": "2026-12-12T00:00:00Z",
                },
            })
            blob_sha = subprocess.check_output(
                ["git", "hash-object", "-w", "--stdin"], cwd=repo, input=att_yaml, text=True
            ).strip()
            index_env = os.environ.copy()
            index_env["GIT_INDEX_FILE"] = str(tmp / "att.index")
            subprocess.run(
                [
                    "git", "update-index", "--add", "--cacheinfo",
                    f"100644,{blob_sha},scripts/ci/aid-claims/attestations/AID-2026-456.yaml",
                ],
                cwd=repo, env=index_env, check=True, capture_output=True,
            )
            tree_sha = subprocess.check_output(
                ["git", "write-tree"], cwd=repo, env=index_env, text=True
            ).strip()
            quarantine_commit = subprocess.check_output(
                ["git", "commit-tree", tree_sha, "-p", original_tip, "-m", "quarantined"],
                cwd=repo, text=True,
            ).strip()
            subprocess.run(
                ["git", "update-ref", "refs/remotes/origin/aid-claims/AID-2026-456", quarantine_commit],
                cwd=repo, check=True, capture_output=True,
            )
            orphan_sha = _create_orphan_ref(
                repo,
                "refs/remotes/origin/aid-claims/AID-2026-957",
                {"README.md": "legacy branch head\n"},
                "orphan",
            )
            rc_fail = rec.main(["--repo-root", str(repo), "--policy", str(policy_path)])
            self.assertEqual(rc_fail, 2)
            baseline = repo / "scripts/ci/baselines/aid-claim-orphan-refs.txt"
            baseline.parent.mkdir(parents=True, exist_ok=True)
            baseline.write_text(f"AID-2026-957 {orphan_sha}\n", encoding="utf-8")
            rc_ok = rec.main(["--repo-root", str(repo), "--policy", str(policy_path)])
            self.assertEqual(rc_ok, 0)

    def test_pending_pr_with_extra_unauthorized_aid_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            repo = _init_fixture_repo(tmp)
            _commit_files(repo, {"README.md": "init\n"}, "init")
            policy_path = tmp / "policy.yaml"
            policy_path.write_text(yaml.safe_dump(_base_policy()), encoding="utf-8")
            b_yaml = yaml.safe_dump({
                "schema_version": 2,
                "claims": [
                    {"work_item_id": "AID-2026-151", "status": "MERGED", "pull_request": 1329, "owner_work_item": "AID-2026-151", "history": []},
                    {"work_item_id": "AID-2026-174", "status": "MERGED", "pull_request": 1329, "owner_work_item": "AID-2026-174", "history": []},
                    {"work_item_id": "AID-2026-888", "status": "CLAIMED", "pull_request": 1329, "owner_work_item": "AID-2026-888", "history": []},
                ],
            })
            _create_orphan_ref(repo, rec.DEFAULT_B_REF, {rec.DEFAULT_B_PATH: b_yaml}, "pending-extra")
            rc = rec.main(["--repo-root", str(repo), "--policy", str(policy_path), "--enforce-cardinality"])
            self.assertEqual(rc, 1)

    def test_fail_closed_exit_2_on_missing_orphan_baseline_or_malformed_a_ref(self) -> None:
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
            # Missing orphan baseline -> exit 2
            baseline = repo / rec.DEFAULT_ORPHAN_BASELINE
            baseline.unlink()
            rc_missing = rec.main(["--repo-root", str(repo), "--policy", str(policy_path)])
            self.assertEqual(rc_missing, 2)

            # Restore baseline, then add malformed A-ref name -> exit 2
            baseline.write_text("# test orphan ref baseline\n", encoding="utf-8")
            _create_orphan_ref(
                repo,
                f"{rec.DEFAULT_A_PREFIX}/not-a-valid-aid",
                {"README.md": "bad ref\n"},
                "bad-a-ref",
            )
            rc_bad_ref = rec.main(["--repo-root", str(repo), "--policy", str(policy_path)])
            self.assertEqual(rc_bad_ref, 2)

    def test_malformed_quarantine_attestation_fails_closed(self) -> None:
        """P1-01 regression: incomplete or parent-mismatched quarantine attestation MUST fail-closed (exit 2)."""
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
            # Orphan commit with incomplete quarantine attestation (missing attestation block & sole parent)
            _create_orphan_ref(
                repo,
                "refs/remotes/origin/aid-claims/AID-2026-456",
                {
                    "scripts/ci/aid-claims/attestations/AID-2026-456.yaml": yaml.safe_dump({
                        "work_item_id": "AID-2026-456",
                        "status": "QUARANTINED",
                        "authorization_established": False,
                    }),
                },
                "malformed-quarantine",
            )
            rc = rec.main(["--repo-root", str(repo), "--policy", str(policy_path)])
            self.assertEqual(rc, 2)

    def test_verify_post_migration_fails_closed_on_blocked_plan_with_zero_completed(self) -> None:
        """P1-02 regression: plan with only BLOCKED_OWNER_DECISION (0 completed) MUST NOT return exit 0."""
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            repo = _init_fixture_repo(tmp)
            policy_path = repo / "policy.yaml"
            policy_path.write_text(yaml.safe_dump(_base_policy()), encoding="utf-8")
            _commit_files(
                repo,
                {"14-ai-development/work-items/AID-2026-500/manifest.yaml": "work_item_id: AID-2026-500\n"},
                "manifest",
            )
            dirty_b = yaml.safe_dump({
                "schema_version": 2,
                "claims": [
                    {"work_item_id": "AID-2026-500", "status": "CLAIMED", "pull_request": None, "owner_work_item": "AID-2026-500", "history": []},
                ],
            })
            _create_orphan_ref(repo, rec.DEFAULT_B_REF, {rec.DEFAULT_B_PATH: dirty_b}, "dirty-b")
            blocked_plan = tmp / "blocked-plan.json"
            blocked_plan.write_text(
                json.dumps({
                    "schema_version": 1,
                    "steps": [{"step_key": "C:AID-2026-500", "state": "BLOCKED_OWNER_DECISION"}],
                }),
                encoding="utf-8",
            )
            rc = rec.main([
                "--repo-root", str(repo),
                "--policy", str(policy_path),
                "--verify-post-migration", str(blocked_plan),
            ])
            self.assertEqual(rc, 1)

    def test_pr_bound_event_included_in_pr_to_aid_cardinality_and_enforced(self) -> None:
        """R1 P1: PR_BOUND transfer events under aid-claim-events/<AID>/<event_id> MUST count toward PR-to-AID cardinality."""
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            repo = _init_fixture_repo(tmp)
            _commit_files(repo, {"README.md": "init\n"}, "init")
            policy_path = tmp / "policy.yaml"
            policy_path.write_text(yaml.safe_dump(_base_policy()), encoding="utf-8")

            b_yaml = yaml.safe_dump({
                "schema_version": 2,
                "claims": [
                    {
                        "work_item_id": "AID-2026-801",
                        "status": "CLAIMED",
                        "pull_request": 7777,
                        "owner_work_item": "AID-2026-801",
                        "history": [],
                    },
                ],
            })
            _create_orphan_ref(repo, rec.DEFAULT_B_REF, {rec.DEFAULT_B_PATH: b_yaml}, "b-801")

            a_yaml = yaml.safe_dump({
                "schema_version": 1,
                "work_item_id": "AID-2026-802",
                "status": "CLAIMED",
                "claim": {
                    "issue_number": 1759,
                    "pull_request_number": 6666,
                    "source_branch": "feat/transfer-802",
                    "created_at": "2026-12-12T00:00:00Z",
                },
            })
            a_sha = _create_orphan_ref(
                repo,
                f"{rec.DEFAULT_A_PREFIX}/AID-2026-802",
                {"scripts/ci/aid-claims/records/AID-2026-802.yaml": a_yaml},
                "a-802",
            )

            ev_id = "20261212T000001Z-bind7777"
            ev_yaml = yaml.safe_dump({
                "schema_version": 1,
                "event_type": "PR_BOUND",
                "event_id": ev_id,
                "work_item_id": "AID-2026-802",
                "actor": "oahcom",
                "created_at": "2026-12-12T00:00:01Z",
                "reason": "Transfer claim from closed PR #6666 to replacement PR #7777",
                "related_pr": 7777,
                "claim_ref_sha": a_sha,
            })
            _create_orphan_ref(
                repo,
                f"refs/remotes/origin/aid-claim-events/AID-2026-802/{ev_id}",
                {f"scripts/ci/aid-claims/events/AID-2026-802/{ev_id}.yaml": ev_yaml},
                "ev-802",
            )

            rc = rec.main(["--repo-root", str(repo), "--policy", str(policy_path), "--enforce-cardinality"])
            self.assertEqual(rc, 1)

    def test_conflicting_or_malformed_claim_events_fail_closed(self) -> None:
        """R1 P1: Multi-event PR_BOUND conflicts, contradictory CLAIM_RELEASED, and corrupt event refs MUST fail closed (exit 2)."""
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
            a_yaml = yaml.safe_dump({
                "schema_version": 1,
                "work_item_id": "AID-2026-803",
                "status": "CLAIMED",
                "claim": {
                    "issue_number": 1759,
                    "pull_request_number": 7001,
                    "source_branch": "feat/conflict-803",
                    "created_at": "2026-12-12T00:00:00Z",
                },
            })
            a_sha = _create_orphan_ref(
                repo,
                f"{rec.DEFAULT_A_PREFIX}/AID-2026-803",
                {"scripts/ci/aid-claims/records/AID-2026-803.yaml": a_yaml},
                "a-803",
            )
            for idx, (ev_id, pr_num) in enumerate(
                (("20261212T000001Z-ev1", 7002), ("20261212T000002Z-ev2", 7003)), start=1
            ):
                ev_yaml = yaml.safe_dump({
                    "schema_version": 1,
                    "event_type": "PR_BOUND",
                    "event_id": ev_id,
                    "work_item_id": "AID-2026-803",
                    "actor": "oahcom",
                    "created_at": f"2026-12-12T00:00:0{idx}Z",
                    "reason": "Conflicting PR_BOUND",
                    "related_pr": pr_num,
                    "claim_ref_sha": a_sha,
                })
                _create_orphan_ref(
                    repo,
                    f"refs/remotes/origin/aid-claim-events/AID-2026-803/{ev_id}",
                    {f"scripts/ci/aid-claims/events/AID-2026-803/{ev_id}.yaml": ev_yaml},
                    f"ev-conflict-{idx}",
                )
            rc_conflict = rec.main(["--repo-root", str(repo), "--policy", str(policy_path)])
            self.assertEqual(rc_conflict, 2)

        # Contradictory CLAIM_RELEASED (wrong PR) MUST fail closed (exit 2)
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
            a_yaml = yaml.safe_dump({
                "schema_version": 1,
                "work_item_id": "AID-2026-804",
                "status": "CLAIMED",
                "claim": {
                    "issue_number": 1759,
                    "pull_request_number": 7010,
                    "source_branch": "feat/release-mismatch",
                    "created_at": "2026-12-12T00:00:00Z",
                },
            })
            a_sha = _create_orphan_ref(
                repo,
                f"{rec.DEFAULT_A_PREFIX}/AID-2026-804",
                {"scripts/ci/aid-claims/records/AID-2026-804.yaml": a_yaml},
                "a-804",
            )
            ev_id = "20261212T000001Z-badrel"
            ev_yaml = yaml.safe_dump({
                "schema_version": 1,
                "event_type": "CLAIM_RELEASED",
                "event_id": ev_id,
                "work_item_id": "AID-2026-804",
                "actor": "oahcom",
                "created_at": "2026-12-12T00:00:01Z",
                "reason": "Wrong PR release",
                "related_pr": 9999,
                "claim_ref_sha": a_sha,
            })
            _create_orphan_ref(
                repo,
                f"refs/remotes/origin/aid-claim-events/AID-2026-804/{ev_id}",
                {f"scripts/ci/aid-claims/events/AID-2026-804/{ev_id}.yaml": ev_yaml},
                "ev-bad-rel",
            )
            rc_bad_rel = rec.main(["--repo-root", str(repo), "--policy", str(policy_path)])
            self.assertEqual(rc_bad_rel, 2)

        # Corrupt/unreadable event ref MUST fail closed (exit 2)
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
                "refs/remotes/origin/aid-claim-events/AID-2026-805/20261212T000001Z-missing",
                {"README.md": "missing event yaml\n"},
                "ev-missing-yaml",
            )
            rc_corrupt = rec.main(["--repo-root", str(repo), "--policy", str(policy_path)])
            self.assertEqual(rc_corrupt, 2)

    def test_matches_target_rejects_work_item_prefix_collisions_in_comment_and_commit(self) -> None:
        """P1: _matches_target must require token boundaries and reject prefix collisions like AID-2026-500 vs AID-2026-5000."""
        import claim_reconciliation_verify as v

        comment_url = "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/1759#issuecomment-500500"
        commit_url = "https://github.com/oahcom/AiMemoryBrainArchitecture/commit/" + ("b" * 40)

        for good_body in (
            "APPROVE E:AID-2026-500",
            "APPROVE (AID-2026-500)",
            "APPROVE `E:AID-2026-500`.",
            "APPROVE 'AID-2026-500': ok",
            "AID-2026-500 APPROVED",
        ):
            with self.subTest(good_body=good_body):
                ok_c, reason_c = v.verify_owner_decision_evidence(
                    comment_url,
                    step_key="E:AID-2026-500",
                    work_item_id="AID-2026-500",
                    comment_fetcher=lambda _r, _cid, _b=good_body: {
                        "body": _b,
                        "author_association": "OWNER",
                        "user": {"login": "oahcom"},
                    },
                )
                self.assertTrue(ok_c, f"expected valid token accepted: {good_body} -> {reason_c}")

        for colliding_body in (
            "APPROVE E:AID-2026-5000",
            "APPROVE AID-2026-5000",
            "APPROVE E:AID-2026-500-extra",
            "APPROVE AID-2026-500_2",
            "APPROVE F:AID-2026-500",
            "APPROVE XAID-2026-500",
        ):
            with self.subTest(colliding_body=colliding_body):
                ok_c, _ = v.verify_owner_decision_evidence(
                    comment_url,
                    step_key="E:AID-2026-500",
                    work_item_id="AID-2026-500",
                    comment_fetcher=lambda _r, _cid, _b=colliding_body: {
                        "body": _b,
                        "author_association": "OWNER",
                        "user": {"login": "oahcom"},
                    },
                )
                self.assertFalse(ok_c, f"expected colliding comment rejected: {colliding_body}")

                ok_k, _ = v.verify_owner_decision_evidence(
                    commit_url,
                    step_key="E:AID-2026-500",
                    work_item_id="AID-2026-500",
                    commit_fetcher=lambda _r, _sha, _b=colliding_body: {
                        "sha": "b" * 40,
                        "author": {"login": "oahcom"},
                        "commit": {"message": _b},
                    },
                    permission_fetcher=lambda _r, _u: "admin",
                    commit_branch_checker=lambda _r, _sha, _b: (True, "main"),
                )
                self.assertFalse(ok_k, f"expected colliding commit rejected: {colliding_body}")

        # Also verify PR step_key prefix collision (D:PR-1685 vs D:PR-16850)
        self.assertTrue(v._matches_target("APPROVE D:PR-1685", "D:PR-1685", None))
        self.assertFalse(v._matches_target("APPROVE D:PR-16850", "D:PR-1685", None))



    def test_hyphenated_and_underscored_negations_are_rejected_fail_closed(self) -> None:
        """P1: hyphenated/underscored negations like NOT-APPROVED / DO-NOT-APPROVE must never pass as approvals."""
        import claim_reconciliation_verify as v

        comment_url = "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/1759#issuecomment-500501"
        commit_url = "https://github.com/oahcom/AiMemoryBrainArchitecture/commit/" + ("c" * 40)

        for neg_body in (
            "NOT-APPROVED E:AID-2026-500",
            "DO-NOT-APPROVE E:AID-2026-500",
            "DO_NOT_APPROVE E:AID-2026-500",
            "UN-APPROVED E:AID-2026-500",
            "NON-APPROVED E:AID-2026-500",
            "DIS-APPROVED E:AID-2026-500",
            "CANNOT-APPROVE E:AID-2026-500",
            "APPROVE E:AID-2026-500 (REQUEST-CHANGES)",
        ):
            with self.subTest(neg_body=neg_body):
                self.assertFalse(v.has_unambiguous_approval(neg_body))
                ok_c, reason_c = v.verify_owner_decision_evidence(
                    comment_url,
                    step_key="E:AID-2026-500",
                    work_item_id="AID-2026-500",
                    comment_fetcher=lambda _repo, _cid, b=neg_body: {
                        "body": b,
                        "author_association": "OWNER",
                        "user": {"login": "oahcom"},
                    },
                )
                self.assertFalse(ok_c, f"unexpected comment pass for {neg_body}: {reason_c}")
                self.assertIn("lacks unambiguous APPROVE decision", reason_c)
                ok_m, reason_m = v.verify_owner_decision_evidence(
                    commit_url,
                    step_key="E:AID-2026-500",
                    work_item_id="AID-2026-500",
                    commit_fetcher=lambda _repo, _sha, b=neg_body: {
                        "sha": _sha,
                        "commit": {"message": b},
                        "author": {"login": "oahcom"},
                    },
                    permission_fetcher=lambda _repo, _login: "admin",
                    commit_branch_checker=lambda _repo, _sha, _branches: (True, "ok"),
                )
                self.assertFalse(ok_m, f"unexpected commit pass for {neg_body}: {reason_m}")
                self.assertIn("lacks unambiguous APPROVE decision", reason_m)


    def test_unicode_dashes_apostrophes_and_invisible_negations_are_rejected_fail_closed(self) -> None:
        """P1 F-01 regression: Unicode dashes, curly apostrophes, and zero-width chars must not bypass negation checks."""
        import claim_reconciliation_verify as v

        comment_url = "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/1759#issuecomment-500502"
        commit_url = "https://github.com/oahcom/AiMemoryBrainArchitecture/commit/" + ("d" * 40)

        for neg_body in (
            "NOT\u2013APPROVED E:AID-2026-500",
            "NOT\u2014APPROVED E:AID-2026-500",
            "NOT\u2011APPROVED E:AID-2026-500",
            "DO\u2010NOT\u2010APPROVE E:AID-2026-500",
            "UN\u2212APPROVED E:AID-2026-500",
            "NON\uff0dAPPROVED E:AID-2026-500",
            "DIS\u00adAPPROVED E:AID-2026-500",
            "NOT\u200bAPPROVED E:AID-2026-500",
            "DON\u2019T APPROVE E:AID-2026-500",
            "CAN\u2019T APPROVE E:AID-2026-500",
            "APPROVE E:AID-2026-500 (REQUEST\u2013CHANGES)",
        ):
            with self.subTest(neg_body=neg_body):
                self.assertFalse(v.has_unambiguous_approval(neg_body))
                ok_c, reason_c = v.verify_owner_decision_evidence(
                    comment_url,
                    step_key="E:AID-2026-500",
                    work_item_id="AID-2026-500",
                    comment_fetcher=lambda _repo, _cid, b=neg_body: {
                        "body": b,
                        "author_association": "OWNER",
                        "user": {"login": "oahcom"},
                    },
                )
                self.assertFalse(ok_c, f"unexpected comment pass for {neg_body!r}: {reason_c}")
                self.assertIn("lacks unambiguous APPROVE decision", reason_c)
                ok_m, reason_m = v.verify_owner_decision_evidence(
                    commit_url,
                    step_key="E:AID-2026-500",
                    work_item_id="AID-2026-500",
                    commit_fetcher=lambda _repo, _sha, b=neg_body: {
                        "sha": _sha,
                        "commit": {"message": b},
                        "author": {"login": "oahcom"},
                    },
                    permission_fetcher=lambda _repo, _login: "admin",
                    commit_branch_checker=lambda _repo, _sha, _branches: (True, "ok"),
                )
                self.assertFalse(ok_m, f"unexpected commit pass for {neg_body!r}: {reason_m}")
                self.assertIn("lacks unambiguous APPROVE decision", reason_m)


if __name__ == "__main__":
    unittest.main()
