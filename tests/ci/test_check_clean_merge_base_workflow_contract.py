#!/usr/bin/env python3
"""Workflow contracts used by the clean merge-base fast-pass detector."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "scripts" / "ci"))
import check_clean_merge_base_skip as fp  # noqa: E402


class CleanMergeBaseWorkflowContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        import yaml

        cls.workflow = yaml.safe_load((REPO_ROOT / ".github/workflows/pr-gate.yml").read_text(encoding="utf-8"))

    def test_fast_pass_aggregators_and_issue_linkage_use_trusted_checkout(self) -> None:
        reach_steps = self.workflow["jobs"]["test-reachability"]["steps"]
        base_checkout = next(step for step in reach_steps if step.get("id") == "checkout_base")
        self.assertEqual(base_checkout["with"]["path"], "_trusted_base")
        self.assertNotIn("fast_pass", base_checkout.get("if", ""))

        reach_aggregator = next(
            step for step in reach_steps
            if step.get("name") == "Aggregate Test reachability verdict (hard-gate vs advisory)"
        )
        self.assertIn("aggregator=_trusted_base/scripts/ci/aggregate_test_reachability_verdict.sh", reach_aggregator["run"])
        self.assertIn('if [ "$FAST_PASS" = "true" ]', reach_aggregator["run"])
        self.assertIn('bash "$aggregator"', reach_aggregator["run"])

        gov_steps = self.workflow["jobs"]["gov-doc-001"]["steps"]
        gov_aggregator = next(
            step for step in gov_steps
            if step.get("name") == "Aggregate GOV-DOC-001 structural checks verdict (hard-gate vs advisory)"
        )
        # GOV aggregation is intentionally skipped on fast-pass; the audit log
        # is the GOV job's fast-pass evidence, unlike Test reachability's verdict.
        self.assertIn("fast_pass != 'true'", gov_aggregator["if"])

        linkage = next(step for step in reach_steps if step.get("id") == "pr_issue_linkage")
        self.assertIn("git -C _trusted_base", linkage["run"])
        self.assertIn("ls-remote --exit-code --refs origin", linkage["run"])
        self.assertNotIn("git ls-remote --exit-code --refs origin", linkage["run"])
        self.assertIn(
            'git -C "$repo_root" -c "http.https://github.com/.extraheader=${auth_hdr}" fetch --no-tags origin',
            linkage["run"],
        )
        self.assertIn('--repo-root "$repo_root" --unverified-index-ref "refs/remotes/origin/ci/unverified-index"', linkage["run"])
        self.assertNotIn('--repo-root _trusted_base', linkage["run"])
        self.assertEqual(linkage["env"]["PR_BASE_REF"], "${{ github.event.pull_request.base.ref }}")
        self.assertEqual(linkage["env"]["PR_HEAD_SHA"], "${{ github.event.pull_request.head.sha }}")

    def test_fast_pass_aggregator_executes_without_workspace_checkout(self) -> None:
        reach_steps = self.workflow["jobs"]["test-reachability"]["steps"]
        aggregator_step = next(
            step for step in reach_steps
            if step.get("name") == "Aggregate Test reachability verdict (hard-gate vs advisory)"
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir)
            trusted_script = workspace / "_trusted_base/scripts/ci/aggregate_test_reachability_verdict.sh"
            trusted_script.parent.mkdir(parents=True)
            shutil.copy2(REPO_ROOT / "scripts/ci/aggregate_test_reachability_verdict.sh", trusted_script)
            summary = workspace / "summary.md"
            env = os.environ.copy()
            env.update({
                "GITHUB_STEP_SUMMARY": str(summary),
                "GITHUB_EVENT_NAME": "pull_request",
                "FAST_PASS": "true",
                "PR_BASE_REF": "release/2026-12-20",
                "PR_HEAD_REF": "fix/issue-4406-pr-gate-fail-closed",
                "PR_IS_DRAFT": "false",
                "AIMBA_REQUIRE_UNVERIFIED_INDEX": "1",
                "OUT_CHECKOUT_HEAD": "skipped",
                "OUT_SETUP_PYTHON": "skipped",
                "OUT_PYTHON_DEPS": "skipped",
                "OUT_CHECKOUT_BASE": "success",
                "OUT_PR_BASE_RELEASE_GUARD": "skipped",
                "OUT_TEST_REACHABILITY": "skipped",
                "OUT_CLEAN_MERGE_BASE_TESTS": "skipped",
                "OUT_REQUIRED_CONTEXT_EXECUTION_TESTS": "skipped",
                "OUT_ISSUE_CLOSURE_UNIT_TESTS": "skipped",
                "OUT_FAST_TRACK_WORKFLOW_TESTS": "skipped",
                "OUT_RELEASE_BOARDING_PREFLIGHT_TESTS": "skipped",
                "OUT_RELEASE_PR_OWNER_GATE_TESTS": "skipped",
                "OUT_RELEASE_BOARDING_PREFLIGHT": "success",
                "OUT_RELEASE_PR_OWNER_GATE": "success",
                "OUT_PR_ISSUE_LINKAGE_UNIT_TESTS": "skipped",
                "OUT_PR_ISSUE_LINKAGE": "success",
                "OUT_PR_ISSUE_LINKAGE_REMEDIATION_ENFORCED": "false",
                "OUT_PR_FILE_OVERLAP_GUARD": "skipped",
                "OUT_BRANCH_FRESHNESS": "skipped",
                "OUT_REQUIRED_CONTEXT_DRIFT": "skipped",
                "OUT_SE_SELFTEST": "skipped",
                "OUT_SE_VALIDATE": "skipped",
                "OUT_SE_BIND": "skipped",
                "OUT_SESSION_IDENTITY_RATCHET": "skipped",
                "OUT_FAST_TRACK_OWNER_ACK": "skipped",
                "OUT_UPLOAD_FAST_TRACK_OWNER_ACK": "skipped",
            })
            result = subprocess.run(
                ["bash", "-euo", "pipefail", "-c", aggregator_step["run"]],
                cwd=workspace,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr or result.stdout)
            self.assertIn("Required hard gate Test reachability passed", result.stdout)

    def test_issue_linkage_remote_works_from_trusted_checkout_only(self) -> None:
        reach_steps = self.workflow["jobs"]["test-reachability"]["steps"]
        linkage = next(step for step in reach_steps if step.get("id") == "pr_issue_linkage")
        run = linkage["run"]
        self.assertIn('git -C "$repo_root" -c "http.https://github.com/.extraheader=${auth_hdr}" fetch', run)
        self.assertIn('--repo-root "$repo_root" --unverified-index-ref "refs/remotes/origin/ci/unverified-index"', run)

        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir)
            remote = workspace / "origin.git"
            seed = workspace / "seed"
            trusted = workspace / "_trusted_base"
            subprocess.run(["git", "init", "--bare", str(remote)], check=True, capture_output=True)
            subprocess.run(["git", "init", str(seed)], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(seed), "config", "user.email", "ci@example.invalid"], check=True)
            subprocess.run(["git", "-C", str(seed), "config", "user.name", "CI Test"], check=True)
            index = {
                "schema_version": 1,
                "release_branch": "release/2026-12-20",
                "watermark_sha": "a" * 40,
                "entries": [],
            }
            import json
            (seed / "unverified-index.json").write_text(json.dumps(index) + "\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(seed), "add", "unverified-index.json"], check=True)
            subprocess.run(["git", "-C", str(seed), "commit", "-m", "seed index"], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(seed), "branch", "-M", "ci/unverified-index"], check=True)
            subprocess.run(["git", "-C", str(seed), "remote", "add", "origin", str(remote)], check=True)
            subprocess.run(["git", "-C", str(seed), "push", "origin", "ci/unverified-index"], check=True, capture_output=True)
            subprocess.run(["git", "clone", str(remote), str(trusted)], check=True, capture_output=True)
            self.assertFalse((workspace / ".git").exists())

            auth = "AUTHORIZATION: basic dGVzdA=="
            fetch = subprocess.run(
                [
                    "git", "-C", "_trusted_base",
                    "-c", f"http.https://github.com/.extraheader={auth}",
                    "fetch", "--depth=1", "origin",
                    "refs/heads/ci/unverified-index:refs/remotes/origin/ci/unverified-index",
                ],
                cwd=workspace,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(fetch.returncode, 0, fetch.stderr)
            resolved = subprocess.run(
                ["git", "-C", "_trusted_base", "rev-parse", "--verify", "refs/remotes/origin/ci/unverified-index"],
                cwd=workspace,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(resolved.returncode, 0, resolved.stderr)
            self.assertTrue(resolved.stdout.strip())

            from unverified_index import load_unverified_index_from_git_ref

            loaded = load_unverified_index_from_git_ref(
                trusted, "refs/remotes/origin/ci/unverified-index",
                expected_release_branch="release/2026-12-20",
            )
            self.assertIsNotNone(loaded)
            self.assertEqual(loaded.release_branch, "release/2026-12-20")

    def test_required_rest_steps_are_completed_success_and_not_continue_on_error(self) -> None:
        jobs = self.workflow["jobs"]
        required_by_job = {
            "gov-doc-001": fp._GOV_DOC_FULL_STEPS,
            "bmcp-conformance": fp._BMCP_FULL_STEPS,
            "test-reachability": fp._REACHABILITY_FULL_STEPS + fp._REACHABILITY_FAST_PASS_STEPS,
        }
        for job_id, required_names in required_by_job.items():
            steps = {step.get("name"): step for step in jobs[job_id]["steps"]}
            for name in required_names:
                with self.subTest(job=job_id, step=name):
                    self.assertIn(name, steps)
                    self.assertNotIn("continue-on-error", steps[name])

        # This guard is advisory on non-protected bases. The job verdict
        # aggregator enforces it on protected bases; REST has no pre-mask outcome.
        self.assertNotIn("PR Base Release Guard (enforce-release-base)", fp._REACHABILITY_FULL_STEPS)

    def test_pr_issue_linkage_real_path_shallow_trusted_base_normal_and_fast_pass(self) -> None:
        """Real-path test (no mocks): depth-1 _trusted_base + behind-base watermark_sha + remediation PR."""
        import json
        from remediation_net_diff import compute_net_diff

        reach_steps = self.workflow["jobs"]["test-reachability"]["steps"]
        linkage = next(step for step in reach_steps if step.get("id") == "pr_issue_linkage")
        run_script = linkage["run"]
        release_branch = "release/2026-12-21"

        with tempfile.TemporaryDirectory() as temp_dir:
            tmp = Path(temp_dir)
            remote = tmp / "origin.git"
            seed = tmp / "seed"
            subprocess.run(["git", "init", "--bare", str(remote)], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(remote), "config", "uploadpack.allowAnySHA1InWant", "true"], check=True)

            subprocess.run(["git", "init", str(seed)], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(seed), "config", "user.email", "ci@example.invalid"], check=True)
            subprocess.run(["git", "-C", str(seed), "config", "user.name", "CI Test"], check=True)
            subprocess.run(["git", "-C", str(seed), "checkout", "-b", release_branch], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(seed), "remote", "add", "origin", str(remote)], check=True)

            # C0: watermark commit (behind base_sha)
            (seed / "pkg").mkdir()
            (seed / "pkg/fix.py").write_text("v = 0\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(seed), "add", "pkg/fix.py"], check=True)
            subprocess.run(["git", "-C", str(seed), "commit", "-m", "chore: initial baseline"], check=True, capture_output=True)
            watermark_sha = subprocess.check_output(["git", "-C", str(seed), "rev-parse", "HEAD"], text=True).strip()

            # C1: unverified predecessor PR #101 for issue #500
            (seed / "pkg/fix.py").write_text("v = 1\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(seed), "add", "pkg/fix.py"], check=True)
            subprocess.run(["git", "-C", str(seed), "commit", "-m", "fix: initial attempt (#101)\n\nFixes #500"], check=True, capture_output=True)
            pred_sha = subprocess.check_output(["git", "-C", str(seed), "rev-parse", "HEAD"], text=True).strip()

            # C2: base_sha ahead of watermark_sha and pred_sha
            (seed / "pkg/other.py").write_text("x = 1\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(seed), "add", "pkg/other.py"], check=True)
            subprocess.run(["git", "-C", str(seed), "commit", "-m", "chore: unrelated base commit"], check=True, capture_output=True)
            base_sha = subprocess.check_output(["git", "-C", str(seed), "rev-parse", "HEAD"], text=True).strip()
            subprocess.run(["git", "-C", str(seed), "push", "origin", f"HEAD:refs/heads/{release_branch}"], check=True, capture_output=True)

            # PR head commit (remediation PR #102 for issue #500, remediating #101)
            subprocess.run(["git", "-C", str(seed), "checkout", "-b", "fix/remediate-500"], check=True, capture_output=True)
            (seed / "pkg/fix.py").write_text("v = 2\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(seed), "add", "pkg/fix.py"], check=True)
            subprocess.run(["git", "-C", str(seed), "commit", "-m", "fix: remediate issue 500"], check=True, capture_output=True)
            pr_head_sha = subprocess.check_output(["git", "-C", str(seed), "rev-parse", "HEAD"], text=True).strip()
            subprocess.run(["git", "-C", str(seed), "push", "origin", "HEAD:refs/heads/fix/remediate-500"], check=True, capture_output=True)

            expected_net = compute_net_diff(
                seed,
                predecessor_commits=[pred_sha],
                pr_base_sha=base_sha,
                pr_head_sha=pr_head_sha,
            )

            # Publish unverified-index.json on refs/heads/ci/unverified-index
            idx_seed = tmp / "idx_seed"
            subprocess.run(["git", "init", str(idx_seed)], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(idx_seed), "config", "user.email", "ci@example.invalid"], check=True)
            subprocess.run(["git", "-C", str(idx_seed), "config", "user.name", "CI Test"], check=True)
            index_doc = {
                "schema_version": 1,
                "release_branch": release_branch,
                "watermark_sha": watermark_sha,
                "entries": [
                    {
                        "pr": 101,
                        "commit_sha": pred_sha,
                        "parent_sha": watermark_sha,
                        "issues": [500],
                        "files": ["pkg/fix.py"],
                    }
                ],
            }
            (idx_seed / "unverified-index.json").write_text(json.dumps(index_doc) + "\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(idx_seed), "add", "unverified-index.json"], check=True)
            subprocess.run(["git", "-C", str(idx_seed), "commit", "-m", "seed index"], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(idx_seed), "remote", "add", "origin", str(remote)], check=True)
            subprocess.run(["git", "-C", str(idx_seed), "push", "origin", "HEAD:refs/heads/ci/unverified-index"], check=True, capture_output=True)

            ci_scripts = (
                "pr_issue_lifecycle.py",
                "same_issue_remediation_gate.py",
                "unverified_index.py",
                "remediation_net_diff.py",
                "markdown_strip.py",
            )

            def _setup_workspace(name: str, *, include_workspace_git: bool) -> Path:
                ws = tmp / name
                if include_workspace_git:
                    subprocess.run(["git", "clone", f"file://{remote}", str(ws)], check=True, capture_output=True)
                    subprocess.run(["git", "-C", str(ws), "checkout", pr_head_sha], check=True, capture_output=True)
                else:
                    ws.mkdir()
                trusted = ws / "_trusted_base"
                subprocess.run(
                    ["git", "clone", "--depth=1", "--branch", release_branch, f"file://{remote}", str(trusted)],
                    check=True,
                    capture_output=True,
                )
                self.assertTrue((trusted / ".git" / "shallow").is_file(), "_trusted_base must be depth-1 shallow")
                tb_ci = trusted / "scripts" / "ci"
                tb_ci.mkdir(parents=True, exist_ok=True)
                for fname in ci_scripts:
                    shutil.copy2(REPO_ROOT / "scripts" / "ci" / fname, tb_ci / fname)
                return ws

            for mode, include_git in (("normal", True), ("fast_pass", False)):
                ws = _setup_workspace(f"ws_{mode}", include_workspace_git=include_git)
                gh_out = tmp / f"gh_out_{mode}.txt"

                # 1) Unrelated issue #600: must pass end-to-end (exit 0) without WatermarkScanError
                ev_clear = tmp / f"event_clear_{mode}.json"
                ev_clear.write_text(
                    json.dumps({
                        "action": "synchronize",
                        "pull_request": {
                            "number": 103,
                            "html_url": "https://github.com/oahcom/AiMemoryBrainArchitecture/pull/103",
                            "title": "feat: unrelated change",
                            "body": "Fixes #600\n",
                            "base": {"ref": release_branch, "sha": base_sha},
                            "head": {"ref": "fix/remediate-500", "sha": pr_head_sha},
                        },
                    }),
                    encoding="utf-8",
                )
                gh_out.write_text("", encoding="utf-8")
                env = os.environ.copy()
                env.update({
                    "GITHUB_TOKEN": "test-token",
                    "GITHUB_REPOSITORY": "",
                    "GITHUB_EVENT_PATH": str(ev_clear),
                    "GITHUB_OUTPUT": str(gh_out),
                    "PR_BASE_REF": release_branch,
                    "PR_HEAD_SHA": pr_head_sha,
                    "AIMBA_UNVERIFIED_INDEX_REF": "refs/heads/ci/unverified-index",
                    "AIMBA_REQUIRE_UNVERIFIED_INDEX": "1",
                    "AIMBA_SESSION_PROVENANCE_DB": "",
                })
                res_clear = subprocess.run(["bash", "-c", run_script], cwd=ws, env=env, capture_output=True, text=True, check=False)
                with self.subTest(mode=mode, case="clear_behind_watermark"):
                    self.assertEqual(res_clear.returncode, 0, res_clear.stderr or res_clear.stdout)
                    self.assertIn("PR-Issue validation passed: #600", res_clear.stdout)
                    self.assertIn("CLEAR: no unverified same-issue predecessors found.", res_clear.stdout)
                    self.assertIn("remediation_enforced=true", gh_out.read_text(encoding="utf-8"))
                    self.assertFalse((ws / "_issue_linkage_repo").exists(), "temp linkage repo must be cleaned up")

                # 2) Remediation PR #102 for issue #500: must pass scan_watermark_delta AND compute_net_diff
                #    (zero WatermarkScanError / NetDiffError), reaching evidence check with exact net_diff_sha256.
                ev_rem = tmp / f"event_rem_{mode}.json"
                ev_rem.write_text(
                    json.dumps({
                        "action": "synchronize",
                        "pull_request": {
                            "number": 102,
                            "html_url": "https://github.com/oahcom/AiMemoryBrainArchitecture/pull/102",
                            "title": "fix: remediate issue 500",
                            "body": "Fixes #500\nRemediates: #101\n",
                            "base": {"ref": release_branch, "sha": base_sha},
                            "head": {"ref": "fix/remediate-500", "sha": pr_head_sha},
                        },
                    }),
                    encoding="utf-8",
                )
                gh_out.write_text("", encoding="utf-8")
                env["GITHUB_EVENT_PATH"] = str(ev_rem)
                res_rem = subprocess.run(["bash", "-c", run_script], cwd=ws, env=env, capture_output=True, text=True, check=False)
                with self.subTest(mode=mode, case="remediation_net_diff_isolated"):
                    combined = res_rem.stdout + res_rem.stderr
                    self.assertNotIn("Watermark incremental scan failed", combined)
                    self.assertNotIn("Net diff isolation failed", combined)
                    self.assertIn(f"remediation_base_sha={expected_net.remediation_base_sha}", combined)
                    self.assertIn(f"net_diff_sha256={expected_net.net_diff_sha256}", combined)
                    self.assertFalse((ws / "_issue_linkage_repo").exists(), "temp linkage repo must be cleaned up")

                # 3) Direct pr_issue_lifecycle.py --validate-only (without --require-remediation-evidence)
                #    confirming REMEDIATION_ADMITTED exits 0 with decoupled --unverified-index + --repo-root.
                idx_extract = tmp / f"extracted_{mode}.json"
                idx_extract.write_text(json.dumps(index_doc) + "\n", encoding="utf-8")
                if include_git:
                    val_root = ws
                else:
                    val_root = tmp / f"fast_pass_val_repo_{mode}"
                    subprocess.run(["git", "init", "-q", str(val_root)], check=True)
                    subprocess.run(["git", "-C", str(val_root), "remote", "add", "origin", f"file://{remote}"], check=True)
                    subprocess.run(
                        ["git", "-C", str(val_root), "fetch", "--no-tags", "origin", f"+refs/heads/{release_branch}:refs/remotes/origin/{release_branch}", pr_head_sha],
                        check=True,
                        capture_output=True,
                    )
                res_admit = subprocess.run(
                    [
                        sys.executable,
                        str(ws / "_trusted_base" / "scripts" / "ci" / "pr_issue_lifecycle.py"),
                        "--validate-only",
                        "--event-path", str(ev_rem),
                        "--repo", "",
                        "--repo-root", str(val_root),
                        "--unverified-index", str(idx_extract),
                        "--require-unverified-index",
                    ],
                    cwd=ws,
                    capture_output=True,
                    text=True,
                    check=False,
                )
                with self.subTest(mode=mode, case="remediation_admitted_exit_0"):
                    self.assertEqual(res_admit.returncode, 0, res_admit.stderr or res_admit.stdout)
                    self.assertIn("REMEDIATION_ADMITTED: PR #102 covers all predecessor(s) [#101]", res_admit.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
