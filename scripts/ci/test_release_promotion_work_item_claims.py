#!/usr/bin/env python3
"""Boundary and anti-forgery tests for release-promotion work-item claim carryover."""

from __future__ import annotations

import contextlib
import io
import os
import subprocess
import sys
import tempfile
from datetime import date
import unittest
from pathlib import Path
from unittest.mock import patch

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_CI = Path(__file__).resolve().parent
if str(SCRIPTS_CI) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_CI))

try:
    from scripts.ci import check_work_item_claims as claim_gate
    from scripts.ci import check_work_item_uniqueness as uniqueness_gate
    from scripts.ci import release_promotion_claim as promo
except ImportError:
    import check_work_item_claims as claim_gate  # type: ignore[no-redef]
    import check_work_item_uniqueness as uniqueness_gate  # type: ignore[no-redef]
    import release_promotion_claim as promo  # type: ignore[no-redef]


def _git(cwd: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=cwd,
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    return result.stdout.strip()


class _PromotionFixture:
    """Real git repo + bare remote simulating feature PR -> release -> main."""

    AID = "AID-2027-866"
    REPO = "oahcom/AiMemoryBrainArchitecture"
    MANIFEST_REL = f"14-ai-development/work-items/{AID}/manifest.yaml"
    CLAIM_RECORD_REL = f"scripts/ci/aid-claims/records/{AID}.yaml"
    LEDGER_REL = "14-ai-development/work-items/registry/work-item-claims.yaml"

    def __init__(self, tmp: Path) -> None:
        self.root = tmp
        self.remote = tmp / "origin.git"
        self.work = tmp / "work"
        _git(tmp, "init", "--bare", str(self.remote))
        _git(tmp, "init", str(self.work))
        _git(self.work, "config", "user.email", "test@example.com")
        _git(self.work, "config", "user.name", "Test User")
        _git(self.work, "remote", "add", "origin", str(self.remote))

        # Base main commit
        (self.work / "14-ai-development/work-items").mkdir(parents=True, exist_ok=True)
        (self.work / "README.md").write_text("base\n", encoding="utf-8")
        (self.work / "14-ai-development/work-items/.gitkeep").write_text("", encoding="utf-8")
        _git(self.work, "add", ".")
        _git(self.work, "commit", "-m", "init main")
        _git(self.work, "branch", "-M", "main")
        self.main_sha = _git(self.work, "rev-parse", "HEAD")
        _git(self.work, "push", "origin", "main")

        # Create release/2026-12-11 from main and add an unrelated commit
        _git(self.work, "checkout", "-b", "release/2026-12-11", "main")
        (self.work / "unrelated.txt").write_text("prep\n", encoding="utf-8")
        _git(self.work, "add", "unrelated.txt")
        _git(self.work, "commit", "-m", "unrelated release commit")
        self.unrelated_sha = _git(self.work, "rev-parse", "HEAD")

        # Feature PR #3834 merged into release/2026-12-11 introducing AID-2027-866
        manifest = self.work / self.MANIFEST_REL
        manifest.parent.mkdir(parents=True, exist_ok=True)
        manifest.write_text(
            yaml.safe_dump(
                {
                    "work_item_id": self.AID,
                    "title": "Harden RT stdout parser",
                    "status": "ACTIVE",
                },
                sort_keys=False,
            ),
            encoding="utf-8",
        )
        _git(self.work, "add", self.MANIFEST_REL)
        _git(self.work, "commit", "-m", "fix(ci): harden RT parser (#3834)")
        self.feature_merge_sha = _git(self.work, "rev-parse", "HEAD")

        # Follow-up commit on release/2026-12-11
        (self.work / "wave2.txt").write_text("wave2\n", encoding="utf-8")
        _git(self.work, "add", "wave2.txt")
        _git(self.work, "commit", "-m", "fix(owner-gate): wave2 (#3885)")
        self.release_head_sha = _git(self.work, "rev-parse", "HEAD")
        _git(self.work, "push", "origin", "release/2026-12-11")

        # Diverged commit descending from feature_merge_sha but NOT on origin/release/2026-12-11
        _git(self.work, "checkout", "-b", "forged-release-head", self.feature_merge_sha)
        (self.work / "forged.txt").write_text("unpushed\n", encoding="utf-8")
        _git(self.work, "add", "forged.txt")
        _git(self.work, "commit", "-m", "forged commit not on origin/release/2026-12-11")
        self.diverged_sha = _git(self.work, "rev-parse", "HEAD")

        # Synthetic PR merge commit: merge(main, release_head_sha) simulating github.sha
        _git(self.work, "checkout", "main")
        (self.work / "main-only.txt").write_text("main-advance\n", encoding="utf-8")
        _git(self.work, "add", "main-only.txt")
        _git(self.work, "commit", "-m", "main advance")
        self.main_sha = _git(self.work, "rev-parse", "HEAD")
        _git(self.work, "push", "origin", "main")
        _git(self.work, "checkout", "-b", "synthetic-pr-merge", "main")
        _git(self.work, "merge", "--no-ff", "-m", "synthetic merge", self.release_head_sha)
        self.synthetic_merge_sha = _git(self.work, "rev-parse", "HEAD")

        # Create a cherry-picked branch (same tree, NOT descendant of feature_merge_sha)
        _git(self.work, "checkout", "-b", "promote/release-2026-12-11-wave2", "main")
        (self.work / "unrelated.txt").write_text("prep\n", encoding="utf-8")
        manifest.parent.mkdir(parents=True, exist_ok=True)
        manifest.write_text(
            yaml.safe_dump(
                {
                    "work_item_id": self.AID,
                    "title": "Harden RT stdout parser",
                    "status": "ACTIVE",
                },
                sort_keys=False,
            ),
            encoding="utf-8",
        )
        (self.work / "wave2.txt").write_text("wave2\n", encoding="utf-8")
        _git(self.work, "add", ".")
        _git(self.work, "commit", "-m", "cherry-picked promotion")
        self.cherry_pick_sha = _git(self.work, "rev-parse", "HEAD")

        # Create A-claim orphan ref refs/heads/aid-claims/AID-2027-866 bound to PR #3834
        _git(self.work, "checkout", "--orphan", f"aid-claims/{self.AID}")
        _git(self.work, "rm", "-rf", ".")
        claim_file = self.work / self.CLAIM_RECORD_REL
        claim_file.parent.mkdir(parents=True, exist_ok=True)
        claim_record = {
            "schema_version": 1,
            "work_item_id": self.AID,
            "status": "CLAIMED",
            "claim": {
                "principal": "test-principal",
                "actor": "test-bot",
                "created_at": "2026-12-11T06:00:00Z",
                "expires_at": "2026-12-18T06:00:00Z",
                "nonce": "0123456789abcdef0123456789abcdef",
                "claimed_at": "2026-12-11T06:00:00Z",
                "claimed_by": "test-bot",
                "repository": self.REPO,
                "pull_request_number": 3834,
                "source_branch": "fix/rt-stdout-parser-hardening",
                "issue_number": 3833,
            },
            "target": {
                "manifest_path": self.MANIFEST_REL,
            },
            "provenance": {
                "claim_commit": "SELF",
            },
        }
        claim_file.write_text(yaml.safe_dump(claim_record, sort_keys=False), encoding="utf-8")
        _git(self.work, "add", self.CLAIM_RECORD_REL)
        _git(self.work, "commit", "-m", f"claim {self.AID} for PR #3834")
        self.claim_ref_sha = _git(self.work, "rev-parse", "HEAD")
        _git(self.work, "push", "origin", f"HEAD:refs/heads/aid-claims/{self.AID}")

        # Create B-ledger orphan ref refs/heads/work-item-claims projecting A-claim
        _git(self.work, "checkout", "--orphan", "work-item-claims")
        _git(self.work, "rm", "-rf", ".")
        ledger_file = self.work / self.LEDGER_REL
        ledger_file.parent.mkdir(parents=True, exist_ok=True)
        ledger = {
            "schema_version": 1,
            "claims": [
                {
                    "work_item_id": self.AID,
                    "status": "CLAIMED",
                    "repository": self.REPO,
                    "pull_request": 3834,
                    "reservation": {
                        "ref": f"refs/heads/aid-claims/{self.AID}",
                        "ref_commit_sha": self.claim_ref_sha,
                    },
                }
            ],
        }
        ledger_file.write_text(yaml.safe_dump(ledger, sort_keys=False), encoding="utf-8")
        _git(self.work, "add", self.LEDGER_REL)
        _git(self.work, "commit", "-m", f"project {self.AID}")
        _git(self.work, "push", "origin", "HEAD:refs/heads/work-item-claims")
        _git(self.work, "fetch", "origin", "+refs/heads/work-item-claims:refs/remotes/origin/work-item-claims")

        # Return to main
        _git(self.work, "checkout", "main")

    def pr_info_merged(self, *, base_ref: str = "release/2026-12-11", merge_sha: str | None = None):
        sha = merge_sha or self.feature_merge_sha
        return lambda pr, repo: {
            "number": pr,
            "state": "closed",
            "merged_at": "2026-12-11T06:47:16Z",
            "merge_commit_sha": sha,
            "base": {
                "ref": base_ref,
                "repo": {"full_name": repo},
            },
        }

    def run_claim_gate(
        self,
        *,
        head_ref: str,
        pull_request: int = 3924,
        base_branch: str | None = "main",
        head_branch: str | None = "release/2026-12-11",
        head_repository: str | None = REPO,
        pr_head_sha: str | None = None,
        pr_info_fn=None,
        resolve_promotion_from_pr: bool = False,
    ) -> tuple[int, str]:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = claim_gate.check(
                base_ref=self.main_sha,
                head_ref=head_ref,
                remote="origin",
                pull_request=pull_request,
                verify_all=False,
                repo=str(self.work),
                repository=self.REPO,
                base_branch=base_branch,
                head_branch=head_branch,
                head_repository=head_repository,
                pr_head_sha=pr_head_sha,
                pr_info_fn=pr_info_fn,
                resolve_promotion_from_pr=resolve_promotion_from_pr,
            )
        return code, buf.getvalue()

    def run_uniqueness_gate(
        self,
        *,
        head_ref: str,
        pull_request: int = 3924,
        base_branch: str | None = "main",
        head_branch: str | None = "release/2026-12-11",
        head_repository: str | None = REPO,
        pr_head_sha: str | None = None,
        pr_info_fn=None,
        resolve_promotion_from_pr: bool = False,
    ) -> tuple[int, str]:
        buf = io.StringIO()
        old_cwd = Path.cwd()
        try:
            os.chdir(self.work)
            with contextlib.redirect_stdout(buf):
                code = uniqueness_gate.check(
                    base_ref=self.main_sha,
                    head_ref=head_ref,
                    registry=self.LEDGER_REL,
                    pull_request=pull_request,
                    repository=self.REPO,
                    registry_ref="refs/remotes/origin/work-item-claims",
                    remote="origin",
                    pull_request_head_ref=head_branch,
                    pull_request_base_ref=base_branch,
                    pull_request_head_repo=head_repository,
                    pull_request_head_sha=pr_head_sha,
                    pr_info_fn=pr_info_fn,
                    resolve_promotion_from_pr=resolve_promotion_from_pr,
                )
        finally:
            os.chdir(old_cwd)
        return code, buf.getvalue()


class ReleasePromotionWorkItemClaimTests(unittest.TestCase):
    FROZEN_CST_TODAY = date(2026, 12, 12)

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.fx = _PromotionFixture(Path(self._tmp.name))
        cst_patcher = patch.object(
            promo, "current_cst_date", return_value=self.FROZEN_CST_TODAY
        )
        cst_patcher.start()
        self.addCleanup(cst_patcher.stop)
        alt_promo = sys.modules.get("scripts.ci.release_promotion_claim")
        if alt_promo is not None and alt_promo is not promo:
            alt_patcher = patch.object(
                alt_promo, "current_cst_date", return_value=self.FROZEN_CST_TODAY
            )
            alt_patcher.start()
            self.addCleanup(alt_patcher.stop)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_valid_release_promotion_passes_both_gates(self) -> None:
        info_fn = self.fx.pr_info_merged()
        c_code, c_out = self.fx.run_claim_gate(
            head_ref=self.fx.release_head_sha,
            pr_info_fn=info_fn,
        )
        self.assertEqual(c_code, 0, c_out)
        self.assertIn("RELEASE_PROMOTION_CLAIM", c_out)
        self.assertIn("WORK ITEM ID CLAIM: PASS", c_out)

        u_code, u_out = self.fx.run_uniqueness_gate(
            head_ref=self.fx.release_head_sha,
            pr_info_fn=info_fn,
        )
        self.assertEqual(u_code, 0, u_out)
        self.assertIn("RELEASE_PROMOTION_CARRYOVER", u_out)
        self.assertIn("WORK-ITEM UNIQUENESS: PASS", u_out)

    def test_spoofed_non_release_head_branch_rejected(self) -> None:
        info_fn = self.fx.pr_info_merged()
        for bad_branch in (
            "promote/release-2026-12-11-wave2",
            "feat/release-2026-12-11",
            "release/2026-02-30",
            "release/latest",
        ):
            with self.subTest(head_branch=bad_branch):
                c_code, c_out = self.fx.run_claim_gate(
                    head_ref=self.fx.release_head_sha,
                    head_branch=bad_branch,
                    pr_info_fn=info_fn,
                )
                self.assertEqual(c_code, 1, c_out)
                self.assertIn("CLAIM_INVALID", c_out)

                u_code, u_out = self.fx.run_uniqueness_gate(
                    head_ref=self.fx.release_head_sha,
                    head_branch=bad_branch,
                    pr_info_fn=info_fn,
                )
                self.assertEqual(u_code, 1, u_out)
                self.assertIn("AID_ALREADY_CLAIMED", u_out)

    def test_fork_repo_spoofing_release_branch_rejected(self) -> None:
        info_fn = self.fx.pr_info_merged()
        c_code, c_out = self.fx.run_claim_gate(
            head_ref=self.fx.release_head_sha,
            head_repository="attacker/AiMemoryBrainArchitecture",
            pr_info_fn=info_fn,
        )
        self.assertEqual(c_code, 1, c_out)

        u_code, u_out = self.fx.run_uniqueness_gate(
            head_ref=self.fx.release_head_sha,
            head_repository="attacker/AiMemoryBrainArchitecture",
            pr_info_fn=info_fn,
        )
        self.assertEqual(u_code, 1, u_out)

    def test_unmerged_claiming_pr_rejected(self) -> None:
        for state in ("open", "closed"):
            unmerged_fn = lambda pr, repo, st=state: {
                "number": pr,
                "state": st,
                "merged_at": None,
                "merge_commit_sha": self.fx.feature_merge_sha,
                "base": {
                    "ref": "release/2026-12-11",
                    "repo": {"full_name": repo},
                },
            }
            with self.subTest(state=state):
                c_code, c_out = self.fx.run_claim_gate(
                    head_ref=self.fx.release_head_sha,
                    pr_info_fn=unmerged_fn,
                )
                self.assertEqual(c_code, 1, c_out)

                u_code, u_out = self.fx.run_uniqueness_gate(
                    head_ref=self.fx.release_head_sha,
                    pr_info_fn=unmerged_fn,
                )
                self.assertEqual(u_code, 1, u_out)

    def test_non_ancestor_cherry_picked_commit_rejected(self) -> None:
        info_fn = self.fx.pr_info_merged()
        c_code, c_out = self.fx.run_claim_gate(
            head_ref=self.fx.cherry_pick_sha,
            pr_info_fn=info_fn,
        )
        self.assertEqual(c_code, 1, c_out)

        u_code, u_out = self.fx.run_uniqueness_gate(
            head_ref=self.fx.cherry_pick_sha,
            pr_info_fn=info_fn,
        )
        self.assertEqual(u_code, 1, u_out)

    def test_claiming_pr_merged_into_non_release_base_rejected(self) -> None:
        info_fn = self.fx.pr_info_merged(base_ref="feature/other")
        c_code, c_out = self.fx.run_claim_gate(
            head_ref=self.fx.release_head_sha,
            pr_info_fn=info_fn,
        )
        self.assertEqual(c_code, 1, c_out)

        u_code, u_out = self.fx.run_uniqueness_gate(
            head_ref=self.fx.release_head_sha,
            pr_info_fn=info_fn,
        )
        self.assertEqual(u_code, 1, u_out)

    def test_claiming_pr_without_manifest_in_merge_commit_rejected(self) -> None:
        # unrelated_sha is an ancestor of release_head_sha, but lacks AID-2027-866/manifest.yaml
        info_fn = self.fx.pr_info_merged(merge_sha=self.fx.unrelated_sha)
        c_code, c_out = self.fx.run_claim_gate(
            head_ref=self.fx.release_head_sha,
            pr_info_fn=info_fn,
        )
        self.assertEqual(c_code, 1, c_out)

        u_code, u_out = self.fx.run_uniqueness_gate(
            head_ref=self.fx.release_head_sha,
            pr_info_fn=info_fn,
        )
        self.assertEqual(u_code, 1, u_out)

    def test_cross_pr_grabbing_targeting_release_branch_rejected(self) -> None:
        # Another PR targeting release/2026-12-11 (not promoting to main) must be rejected
        info_fn = self.fx.pr_info_merged()
        c_code, c_out = self.fx.run_claim_gate(
            head_ref=self.fx.release_head_sha,
            pull_request=3999,
            base_branch="release/2026-12-11",
            head_branch="feat/steal-aid",
            pr_info_fn=info_fn,
        )
        self.assertEqual(c_code, 1, c_out)

        u_code, u_out = self.fx.run_uniqueness_gate(
            head_ref=self.fx.release_head_sha,
            pull_request=3999,
            base_branch="release/2026-12-11",
            head_branch="feat/steal-aid",
            pr_info_fn=info_fn,
        )
        self.assertEqual(u_code, 1, u_out)

    def test_api_unavailable_fails_closed_incomplete(self) -> None:
        def boom(pr: int, repo: str):
            raise promo.PromotionVerificationIncomplete("simulated GitHub API outage")

        c_code, c_out = self.fx.run_claim_gate(
            head_ref=self.fx.release_head_sha,
            pr_info_fn=boom,
        )
        self.assertEqual(c_code, 2, c_out)
        self.assertIn("INCOMPLETE", c_out)

        u_code, u_out = self.fx.run_uniqueness_gate(
            head_ref=self.fx.release_head_sha,
            pr_info_fn=boom,
        )
        self.assertEqual(u_code, 2, u_out)
        self.assertIn("INCOMPLETE", u_out)

    def test_workflows_wire_release_promotion_context(self) -> None:
        claim_wf = (REPO_ROOT / ".github/workflows/work-item-id-claim.yml").read_text(
            encoding="utf-8"
        )
        self.assertIn("--base-branch", claim_wf)
        self.assertIn("--head-branch", claim_wf)
        self.assertIn("--pr-head-sha", claim_wf)
        self.assertIn("--head-repository", claim_wf)
        self.assertIn("test_release_promotion_work_item_claims.py", claim_wf)

        doc_wf = (REPO_ROOT / ".github/workflows/document-management.yml").read_text(
            encoding="utf-8"
        )
        self.assertEqual(doc_wf.count("--pull-request-base-ref"), 2)
        self.assertEqual(doc_wf.count("--pull-request-head-repo"), 2)
        self.assertEqual(doc_wf.count("--pull-request-head-sha"), 2)
        self.assertIn("test_release_promotion_work_item_claims.py", doc_wf)

        pr_gate_wf = (REPO_ROOT / ".github/workflows/pr-gate.yml").read_text(
            encoding="utf-8"
        )
        pr_gate_seg456 = (
            REPO_ROOT / "scripts/ci/run_pr_gate_segments_456.sh"
        ).read_text(encoding="utf-8")
        pr_gate_all = pr_gate_wf + "\n" + pr_gate_seg456
        self.assertIn("scripts/ci/run_pr_gate_segments_456.sh", pr_gate_wf)
        self.assertIn("--pull-request-base-ref", pr_gate_all)
        self.assertIn("--pull-request-head-repo", pr_gate_all)
        self.assertIn("--pull-request-head-sha", pr_gate_all)
        self.assertIn("--base-branch", pr_gate_wf)
        self.assertIn("--head-branch", pr_gate_wf)
        self.assertIn("--pr-head-sha", pr_gate_wf)
        self.assertIn("--head-repository", pr_gate_wf)
        self.assertIn("test_release_promotion_work_item_claims.py", pr_gate_wf)
        seg6_anchor = "id: seg_gov_doc_002" if "id: seg_gov_doc_002" in pr_gate_wf else "id: seg_repository_hygiene"
        seg6_block = pr_gate_wf.split(seg6_anchor, 1)[1].split(
            "id: seg_pure_arch_guard", 1
        )[0]
        seg8_block = pr_gate_wf.split("id: seg_work_item_id_claim", 1)[1].split(
            "id: seg_cm18_03_contract", 1
        )[0]
        for seg_name, seg_block in (("Segment 6", seg6_block), ("Segment 8", seg8_block)):
            self.assertTrue(
                "GITHUB_TOKEN: ${{ github.token }}" in seg_block
                or "GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}" in seg_block,
                seg_name,
            )
            self.assertTrue(
                "GH_TOKEN: ${{ github.token }}" in seg_block
                or "GH_TOKEN: ${{ secrets.GITHUB_TOKEN }}" in seg_block,
                seg_name,
            )

    def test_synthetic_merge_commit_requires_real_pr_head_sha(self) -> None:
        info_fn = self.fx.pr_info_merged()
        # With real pr_head_sha, synthetic github.sha merge commit passes both gates.
        c_code, c_out = self.fx.run_claim_gate(
            head_ref=self.fx.synthetic_merge_sha,
            pr_head_sha=self.fx.release_head_sha,
            pr_info_fn=info_fn,
        )
        self.assertEqual(c_code, 0, c_out)
        u_code, u_out = self.fx.run_uniqueness_gate(
            head_ref=self.fx.synthetic_merge_sha,
            pr_head_sha=self.fx.release_head_sha,
            pr_info_fn=info_fn,
        )
        self.assertEqual(u_code, 0, u_out)

        # Without pr_head_sha, synthetic merge commit is NOT an ancestor of remote tip -> rejected.
        c_code_bad, c_out_bad = self.fx.run_claim_gate(
            head_ref=self.fx.synthetic_merge_sha,
            pr_info_fn=info_fn,
        )
        self.assertEqual(c_code_bad, 1, c_out_bad)
        u_code_bad, u_out_bad = self.fx.run_uniqueness_gate(
            head_ref=self.fx.synthetic_merge_sha,
            pr_info_fn=info_fn,
        )
        self.assertEqual(u_code_bad, 1, u_out_bad)

    def test_diverged_head_not_ancestor_of_remote_release_branch_rejected(self) -> None:
        info_fn = self.fx.pr_info_merged()
        c_code, c_out = self.fx.run_claim_gate(
            head_ref=self.fx.diverged_sha,
            pr_head_sha=self.fx.diverged_sha,
            pr_info_fn=info_fn,
        )
        self.assertEqual(c_code, 1, c_out)
        u_code, u_out = self.fx.run_uniqueness_gate(
            head_ref=self.fx.diverged_sha,
            pr_head_sha=self.fx.diverged_sha,
            pr_info_fn=info_fn,
        )
        self.assertEqual(u_code, 1, u_out)

    def test_remote_ls_remote_empty_malformed_and_error_fail_closed(self) -> None:
        def run_with_ls_remote(res: subprocess.CompletedProcess[str] | None):
            def fake_git(*args: str):
                if args[:2] == ("ls-remote", "--heads"):
                    return res
                return subprocess.run(
                    ["git", *args],
                    cwd=self.fx.work,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                )
            return promo.verify_release_promotion_carryover(
                work_item_id=self.fx.AID,
                claiming_pr=3834,
                head_commit=self.fx.release_head_sha,
                pr_head_sha=self.fx.release_head_sha,
                base_branch="main",
                head_branch="release/2026-12-11",
                repository=self.fx.REPO,
                head_repository=self.fx.REPO,
                remote="origin",
                manifest_path=self.fx.MANIFEST_REL,
                try_git_fn=fake_git,
                pr_info_fn=self.fx.pr_info_merged(),
            )

        # Empty ls-remote stdout -> rejected (False)
        ok, reason = run_with_ls_remote(
            subprocess.CompletedProcess(["git"], 0, stdout="", stderr="")
        )
        self.assertFalse(ok, reason)

        # Malformed non-40-hex SHA -> rejected (False)
        ok, reason = run_with_ls_remote(
            subprocess.CompletedProcess(
                ["git"], 0, stdout="not-a-sha\trefs/heads/release/2026-12-11\n", stderr=""
            )
        )
        self.assertFalse(ok, reason)

        # Duplicate conflicting refs -> rejected (False)
        ok, reason = run_with_ls_remote(
            subprocess.CompletedProcess(
                ["git"],
                0,
                stdout=(
                    f"{self.fx.release_head_sha}\trefs/heads/release/2026-12-11\n"
                    f"{self.fx.unrelated_sha}\trefs/heads/release/2026-12-11\n"
                ),
                stderr="",
            )
        )
        self.assertFalse(ok, reason)

        # ls-remote command failure -> PromotionVerificationIncomplete (fail-closed)
        with self.assertRaises(promo.PromotionVerificationIncomplete):
            run_with_ls_remote(
                subprocess.CompletedProcess(["git"], 128, stdout="", stderr="network error")
            )
        with self.assertRaises(promo.PromotionVerificationIncomplete):
            run_with_ls_remote(None)


    def test_claiming_pr_merged_into_different_release_branch_rejected(self) -> None:
        info_fn = self.fx.pr_info_merged(base_ref="release/2026-12-10")
        c_code, c_out = self.fx.run_claim_gate(
            head_ref=self.fx.release_head_sha,
            pr_info_fn=info_fn,
        )
        self.assertEqual(c_code, 1, c_out)

        u_code, u_out = self.fx.run_uniqueness_gate(
            head_ref=self.fx.release_head_sha,
            pr_info_fn=info_fn,
        )
        self.assertEqual(u_code, 1, u_out)

    def test_merge_group_resolves_real_pr_identity_and_passes_both_gates(self) -> None:
        claiming_info = self.fx.pr_info_merged()

        def api_fn(pr: int, repo: str):
            if pr == 3924:
                return {
                    "number": 3924,
                    "base": {"ref": "main", "repo": {"full_name": repo}},
                    "head": {
                        "ref": "release/2026-12-11",
                        "sha": self.fx.release_head_sha,
                        "repo": {"full_name": repo},
                    },
                }
            return claiming_info(pr, repo)

        c_code, c_out = self.fx.run_claim_gate(
            head_ref=self.fx.synthetic_merge_sha,
            base_branch=None,
            head_branch=None,
            head_repository=None,
            pr_head_sha=None,
            pr_info_fn=api_fn,
            resolve_promotion_from_pr=True,
        )
        self.assertEqual(c_code, 0, c_out)
        self.assertIn("RELEASE_PROMOTION_CLAIM", c_out)

        u_code, u_out = self.fx.run_uniqueness_gate(
            head_ref=self.fx.synthetic_merge_sha,
            base_branch=None,
            head_branch="gh-readonly-queue/main/pr-3924-abc123",
            head_repository=None,
            pr_head_sha=None,
            pr_info_fn=api_fn,
            resolve_promotion_from_pr=True,
        )
        self.assertEqual(u_code, 0, u_out)
        self.assertIn("RELEASE_PROMOTION_CARRYOVER", u_out)

    def test_merge_group_rejects_forged_fork_or_non_release_pr(self) -> None:
        claiming_info = self.fx.pr_info_merged()

        def fork_api(pr: int, repo: str):
            if pr == 3924:
                return {
                    "number": 3924,
                    "base": {"ref": "main", "repo": {"full_name": repo}},
                    "head": {
                        "ref": "release/2026-12-11",
                        "sha": self.fx.release_head_sha,
                        "repo": {"full_name": "attacker/AiMemoryBrainArchitecture"},
                    },
                }
            return claiming_info(pr, repo)

        c_code, c_out = self.fx.run_claim_gate(
            head_ref=self.fx.synthetic_merge_sha,
            base_branch=None,
            head_branch=None,
            head_repository=None,
            pr_head_sha=None,
            pr_info_fn=fork_api,
            resolve_promotion_from_pr=True,
        )
        self.assertEqual(c_code, 1, c_out)

        u_code, u_out = self.fx.run_uniqueness_gate(
            head_ref=self.fx.synthetic_merge_sha,
            base_branch=None,
            head_branch="gh-readonly-queue/main/pr-3924-abc123",
            head_repository=None,
            pr_head_sha=None,
            pr_info_fn=fork_api,
            resolve_promotion_from_pr=True,
        )
        self.assertEqual(u_code, 1, u_out)

    def test_merge_group_api_failure_fails_closed_incomplete(self) -> None:
        def broken_api(pr: int, repo: str):
            raise promo.PromotionVerificationIncomplete("simulated merge_group API failure")

        c_code, c_out = self.fx.run_claim_gate(
            head_ref=self.fx.synthetic_merge_sha,
            base_branch=None,
            head_branch=None,
            head_repository=None,
            pr_head_sha=None,
            pr_info_fn=broken_api,
            resolve_promotion_from_pr=True,
        )
        self.assertEqual(c_code, 2, c_out)

        u_code, u_out = self.fx.run_uniqueness_gate(
            head_ref=self.fx.synthetic_merge_sha,
            base_branch=None,
            head_branch="gh-readonly-queue/main/pr-3924-abc123",
            head_repository=None,
            pr_head_sha=None,
            pr_info_fn=broken_api,
            resolve_promotion_from_pr=True,
        )
        self.assertEqual(u_code, 2, u_out)

    def test_workflows_wire_merge_group_promotion_resolution(self) -> None:
        repo_root = Path(__file__).resolve().parents[2]
        claim_wf = (repo_root / ".github/workflows/work-item-id-claim.yml").read_text(encoding="utf-8")
        doc_wf = (repo_root / ".github/workflows/document-management.yml").read_text(encoding="utf-8")
        self.assertIn("PROMOTION_ARGS+=(--resolve-promotion-from-pr)", claim_wf)
        self.assertEqual(doc_wf.count("--resolve-promotion-from-pr"), 2)
        pr_gate_wf = (repo_root / ".github/workflows/pr-gate.yml").read_text(encoding="utf-8")
        pr_gate_seg456 = (repo_root / "scripts/ci/run_pr_gate_segments_456.sh").read_text(encoding="utf-8")
        self.assertIn("scripts/ci/run_pr_gate_segments_456.sh", pr_gate_wf)
        self.assertEqual((pr_gate_wf + "\n" + pr_gate_seg456).count("--resolve-promotion-from-pr"), 2)



class TestReleasePromotionDateWindowSSOT(unittest.TestCase):
    """Positive and negative boundary tests for Active Release CST date-window SSOT."""

    TODAY = date(2026, 12, 12)
    REPO = "oahcom/AiMemoryBrainArchitecture"

    def test_future_release_branch_rejected_even_with_carryover_auth(self) -> None:
        future_ref = "release/2099-12-31"
        ok, reason = promo.validate_release_branch_window(
            future_ref,
            today=self.TODAY,
            stale_carryover_authorized=True,
            promotion_pr_event={
                "labels": ["allow-stale-release-carryover"],
                "body": "STALE_RELEASE_CARRYOVER_REASON: hotfix #9999",
            },
        )
        self.assertFalse(ok)
        self.assertIn("future release branch", reason)
        self.assertFalse(
            promo.is_release_promotion_context(
                base_branch="main",
                head_branch=future_ref,
                repository=self.REPO,
                head_repository=self.REPO,
                today=self.TODAY,
                stale_carryover_authorized=True,
            )
        )

    def test_active_window_same_day_and_one_day_old_allowed(self) -> None:
        for ref in ("release/2026-12-12", "release/2026-12-11"):
            ok, _ = promo.validate_release_branch_window(ref, today=self.TODAY)
            self.assertTrue(ok, ref)
            self.assertTrue(
                promo.is_release_promotion_context(
                    base_branch="main",
                    head_branch=ref,
                    repository=self.REPO,
                    head_repository=self.REPO,
                    today=self.TODAY,
                ),
                ref,
            )

    def test_stale_release_branch_rejected_without_carryover_auth(self) -> None:
        stale_ref = "release/2026-12-10"
        ok, reason = promo.validate_release_branch_window(stale_ref, today=self.TODAY)
        self.assertFalse(ok)
        self.assertIn("expired release branch", reason)
        self.assertFalse(
            promo.is_release_promotion_context(
                base_branch="main",
                head_branch=stale_ref,
                repository=self.REPO,
                head_repository=self.REPO,
                today=self.TODAY,
            )
        )

    def test_stale_release_branch_allowed_with_label_or_valid_reason_not_placeholder(self) -> None:
        stale_ref = "release/2026-12-10"
        ok_label, _ = promo.validate_release_branch_window(
            stale_ref,
            today=self.TODAY,
            promotion_pr_event={"labels": ["allow-stale-release-carryover"], "body": ""},
        )
        self.assertTrue(ok_label)
        ok_reason, _ = promo.validate_release_branch_window(
            stale_ref,
            today=self.TODAY,
            promotion_pr_event={
                "labels": [],
                "body": "STALE_RELEASE_CARRYOVER_REASON: carry unresolved P1 fix #3933",
            },
        )
        self.assertTrue(ok_reason)
        ok_placeholder, _ = promo.validate_release_branch_window(
            stale_ref,
            today=self.TODAY,
            promotion_pr_event={
                "labels": [],
                "body": "STALE_RELEASE_CARRYOVER_REASON: TBD",
            },
        )
        self.assertFalse(ok_placeholder)

    def test_merge_group_resolve_promotion_preserves_labels_and_body_authorization(self) -> None:
        """merge_group resolution preserves PR labels/body and enforces stale carryover auth."""
        aid = "AID-2027-950"
        stale_branch = "release/2026-12-10"
        manifest_path = f"14-ai-development/work-items/{aid}/manifest.yaml"
        head_sha = "a" * 40
        merge_sha = "b" * 40
        record = {"status": "CLAIMED", "claim": {"pull_request_number": 3834}}

        def fake_try_git(*args: str, **_kwargs):
            if args[:2] == ("ls-remote", "--heads"):
                return subprocess.CompletedProcess(
                    args, 0, stdout=f"{head_sha}\trefs/heads/{stale_branch}\n", stderr=""
                )
            if args[:2] in (("cat-file", "-t"), ("cat-file", "-e"), ("rev-parse", "--verify")):
                return subprocess.CompletedProcess(args, 0, stdout=f"{head_sha}\n", stderr="")
            if args[:2] == ("merge-base", "--is-ancestor"):
                return subprocess.CompletedProcess(args, 0, stdout="", stderr="")
            if args[:1] == ("show",) and args[1] == f"{merge_sha}:{manifest_path}":
                return subprocess.CompletedProcess(
                    args, 0, stdout=f"work_item_id: {aid}\n", stderr=""
                )
            return subprocess.CompletedProcess(args, 1, stdout="", stderr="unexpected git call")

        def make_pr_info(labels, body: str):
            def _fetch(pr_num: int, repo: str) -> dict:
                self.assertEqual(repo, self.REPO)
                if pr_num == 3933:
                    return {
                        "base": {"ref": "main"},
                        "head": {"ref": stale_branch, "sha": head_sha, "repo": {"full_name": self.REPO}},
                        "labels": labels,
                        "body": body,
                    }
                if pr_num == 3834:
                    return {
                        "merged_at": "2026-12-10T12:00:00Z",
                        "base": {"ref": stale_branch, "repo": {"full_name": self.REPO}},
                        "merge_commit_sha": merge_sha,
                    }
                raise AssertionError(f"unexpected pr_num={pr_num}")
            return _fetch

        # 1) Authorized via GitHub API label object on merge_group PR resolution -> PASS
        v_pr, v_eff, note = promo.resolve_claim_validation_pr(
            record=record,
            work_item_id=aid,
            pull_request=3933,
            effective=3834,
            head_commit=head_sha,
            base_branch=None,
            head_branch=None,
            repository=self.REPO,
            head_repository=None,
            remote="origin",
            manifest_path=manifest_path,
            try_git_fn=fake_try_git,
            pr_info_fn=make_pr_info([{"name": "allow-stale-release-carryover"}], ""),
            resolve_promotion_from_pr=True,
            today=self.TODAY,
        )
        self.assertIsNone(v_pr)
        self.assertIsNone(v_eff)
        self.assertIsNotNone(note)
        self.assertIn("verified release promotion", note)

        # 2) Authorized via PR body STALE_RELEASE_CARRYOVER_REASON on merge_group -> PASS
        v_pr_b, v_eff_b, note_b = promo.resolve_claim_validation_pr(
            record=record,
            work_item_id=aid,
            pull_request=3933,
            effective=3834,
            head_commit=head_sha,
            base_branch=None,
            head_branch=None,
            repository=self.REPO,
            head_repository=None,
            remote="origin",
            manifest_path=manifest_path,
            try_git_fn=fake_try_git,
            pr_info_fn=make_pr_info([], "STALE_RELEASE_CARRYOVER_REASON: carry P1 fix #3933"),
            resolve_promotion_from_pr=True,
            today=self.TODAY,
        )
        self.assertIsNone(v_pr_b)
        self.assertIsNone(v_eff_b)
        self.assertIsNotNone(note_b)
        self.assertIn("verified release promotion", note_b)

        # 3) Unauthorized (no label, no valid reason / placeholder) on merge_group -> REJECTED
        for bad_labels, bad_body in (([], ""), ([], "STALE_RELEASE_CARRYOVER_REASON: TBD")):
            r_pr, r_eff, r_note = promo.resolve_claim_validation_pr(
                record=record,
                work_item_id=aid,
                pull_request=3933,
                effective=3834,
                head_commit=head_sha,
                base_branch=None,
                head_branch=None,
                repository=self.REPO,
                head_repository=None,
                remote="origin",
                manifest_path=manifest_path,
                try_git_fn=fake_try_git,
                pr_info_fn=make_pr_info(bad_labels, bad_body),
                resolve_promotion_from_pr=True,
                today=self.TODAY,
            )
            self.assertEqual(r_pr, 3933)
            self.assertEqual(r_eff, 3834)
            self.assertIsNone(r_note)


if __name__ == "__main__":
    unittest.main()
