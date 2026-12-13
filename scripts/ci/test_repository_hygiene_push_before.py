"""Regression tests for push-before SHA resolution in repository-hygiene.yml and pr-gate.yml."""

from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]


def _init_repo_with_main_and_staging(tmpdir: Path) -> tuple[str, str]:
    def git(*args: str) -> str:
        proc = subprocess.run(
            ["git", *args],
            cwd=tmpdir,
            capture_output=True,
            text=True,
            check=True,
        )
        return proc.stdout.strip()

    git("init", "-b", "main")
    git("config", "user.email", "test@example.com")
    git("config", "user.name", "Test")
    (tmpdir / "README.md").write_text("base\n", encoding="utf-8")
    git("add", "README.md")
    git("commit", "-m", "base on main")
    main_sha = git("rev-parse", "HEAD")
    git("update-ref", "refs/remotes/origin/main", main_sha)

    git("checkout", "-b", "release-staging/split-2026-12-12-test")
    (tmpdir / "staged.txt").write_text("split\n", encoding="utf-8")
    git("add", "staged.txt")
    git("commit", "-m", "staged split commit")
    head_sha = git("rev-parse", "HEAD")
    return main_sha, head_sha


class RepositoryHygienePushBeforeTests(unittest.TestCase):
    WORKFLOW_PATH = (
        REPO_ROOT
        / ".github"
        / "workflows"
        / "repository-hygiene.yml"
    )

    def _load_push_before_step(self) -> dict:
        wf = yaml.safe_load(self.WORKFLOW_PATH.read_text(encoding="utf-8"))
        steps = wf["jobs"]["repository-hygiene"]["steps"]
        for step in steps:
            if step.get("id") == "push-before":
                return step
        self.fail("step id 'push-before' not found in repository-hygiene.yml")

    def _init_repo_with_main_and_staging(self, tmpdir: Path) -> tuple[str, str]:
        return _init_repo_with_main_and_staging(tmpdir)

    def _run_push_before_step(
        self, tmpdir: Path, step_run: str, env_overrides: dict[str, str]
    ) -> tuple[subprocess.CompletedProcess[str], dict[str, str]]:
        gh_output = tmpdir / "github_output.txt"
        gh_output.write_text("", encoding="utf-8")
        env = dict(os.environ)
        env["GITHUB_OUTPUT"] = str(gh_output)
        env.update(env_overrides)
        proc = subprocess.run(
            ["bash", "-c", step_run],
            cwd=tmpdir,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        outputs: dict[str, str] = {}
        for line in gh_output.read_text(encoding="utf-8").splitlines():
            if "=" in line:
                key, value = line.split("=", 1)
                outputs[key] = value
        return proc, outputs

    def test_workflow_step_wires_event_forced_ref_name_and_head_sha(self) -> None:
        step = self._load_push_before_step()
        step_env = step.get("env") or {}
        self.assertEqual(step_env.get("GITHUB_EVENT_NAME"), "${{ github.event_name }}")
        self.assertEqual(step_env.get("EVENT_BEFORE"), "${{ github.event.before || '' }}")
        self.assertEqual(step_env.get("EVENT_FORCED"), "${{ github.event.forced }}")
        self.assertEqual(step_env.get("REF_NAME"), "${{ github.ref_name }}")
        self.assertEqual(step_env.get("HEAD_SHA"), "${{ github.sha }}")

    def test_release_staging_force_push_or_unreachable_before_falls_back_to_origin_main_merge_base(
        self,
    ) -> None:
        step = self._load_push_before_step()
        missing_before = "2" * 40
        with tempfile.TemporaryDirectory() as td:
            tmpdir = Path(td)
            main_sha, head_sha = self._init_repo_with_main_and_staging(tmpdir)
            for forced_val, before_val in (
                ("true", missing_before),
                ("false", missing_before),
                ("true", head_sha),
            ):
                with self.subTest(event_forced=forced_val, event_before=before_val):
                    proc, outputs = self._run_push_before_step(
                        tmpdir,
                        step["run"],
                        {
                            "GITHUB_EVENT_NAME": "push",
                            "EVENT_BEFORE": before_val,
                            "EVENT_FORCED": forced_val,
                            "REF_NAME": "release-staging/split-2026-12-12-test",
                            "HEAD_SHA": head_sha,
                        },
                    )
                    self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
                    self.assertEqual(outputs.get("before_sha"), main_sha)

    def test_main_and_release_unreachable_before_remain_fail_closed_exit_2(
        self,
    ) -> None:
        step = self._load_push_before_step()
        missing_before = "3" * 40
        with tempfile.TemporaryDirectory() as td:
            tmpdir = Path(td)
            main_sha, head_sha = self._init_repo_with_main_and_staging(tmpdir)
            for ref_name in ("main", "release/2026-12-12"):
                for forced_val in ("true", "false"):
                    with self.subTest(ref_name=ref_name, event_forced=forced_val):
                        proc, _ = self._run_push_before_step(
                            tmpdir,
                            step["run"],
                            {
                                "GITHUB_EVENT_NAME": "push",
                                "EVENT_BEFORE": missing_before,
                                "EVENT_FORCED": forced_val,
                                "REF_NAME": ref_name,
                                "HEAD_SHA": head_sha,
                            },
                        )
                        self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
                        self.assertIn(
                            "push before commit is unavailable",
                            proc.stdout + proc.stderr,
                        )

            # Reachable EVENT_BEFORE on main and release/* resolves directly.
            for ref_name in ("main", "release/2026-12-12"):
                with self.subTest(reachable_ref=ref_name):
                    proc_ok, outputs_ok = self._run_push_before_step(
                        tmpdir,
                        step["run"],
                        {
                            "GITHUB_EVENT_NAME": "push",
                            "EVENT_BEFORE": main_sha,
                            "EVENT_FORCED": "false",
                            "REF_NAME": ref_name,
                            "HEAD_SHA": head_sha,
                        },
                    )
                    self.assertEqual(proc_ok.returncode, 0, proc_ok.stdout + proc_ok.stderr)
                    self.assertEqual(outputs_ok.get("before_sha"), main_sha)

    def test_all_zero_push_before_still_resolves_origin_main_merge_base(self) -> None:
        step = self._load_push_before_step()
        with tempfile.TemporaryDirectory() as td:
            tmpdir = Path(td)
            main_sha, head_sha = self._init_repo_with_main_and_staging(tmpdir)
            proc, outputs = self._run_push_before_step(
                tmpdir,
                step["run"],
                {
                    "GITHUB_EVENT_NAME": "push",
                    "EVENT_BEFORE": "0" * 40,
                    "EVENT_FORCED": "false",
                    "REF_NAME": "release/2026-12-12",
                    "HEAD_SHA": head_sha,
                },
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertEqual(outputs.get("before_sha"), main_sha)

    def test_non_push_event_passes_through_without_error(self) -> None:
        step = self._load_push_before_step()
        with tempfile.TemporaryDirectory() as td:
            tmpdir = Path(td)
            _, head_sha = self._init_repo_with_main_and_staging(tmpdir)
            proc, outputs = self._run_push_before_step(
                tmpdir,
                step["run"],
                {
                    "GITHUB_EVENT_NAME": "pull_request",
                    "EVENT_BEFORE": "",
                    "EVENT_FORCED": "",
                    "REF_NAME": "123/merge",
                    "HEAD_SHA": head_sha,
                },
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertEqual(outputs.get("before_sha"), "")

    def test_orphan_history_merge_base_failure_fails_closed_exit_2(self) -> None:
        step = self._load_push_before_step()
        with tempfile.TemporaryDirectory() as td:
            tmpdir = Path(td)
            self._init_repo_with_main_and_staging(tmpdir)

            def git(*args: str) -> str:
                proc = subprocess.run(
                    ["git", *args],
                    cwd=tmpdir,
                    capture_output=True,
                    text=True,
                    check=True,
                )
                return proc.stdout.strip()

            git("checkout", "--orphan", "release-staging/orphan-2026-12-12")
            git("rm", "-rf", ".")
            (tmpdir / "orphan.txt").write_text("orphan\n", encoding="utf-8")
            git("add", "orphan.txt")
            git("commit", "-m", "orphan commit with no common ancestor")
            orphan_head = git("rev-parse", "HEAD")

            proc, outputs = self._run_push_before_step(
                tmpdir,
                step["run"],
                {
                    "GITHUB_EVENT_NAME": "push",
                    "EVENT_BEFORE": "4" * 40,
                    "EVENT_FORCED": "true",
                    "REF_NAME": "release-staging/orphan-2026-12-12",
                    "HEAD_SHA": orphan_head,
                },
            )
            self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
            self.assertIn(
                "failed to resolve authoritative merge-base against origin/main",
                proc.stdout + proc.stderr,
            )
            self.assertEqual(outputs, {})


class CiSegmentLibPushBeforeTests(unittest.TestCase):
    PR_GATE_WORKFLOW_PATH = REPO_ROOT / ".github" / "workflows" / "pr-gate.yml"
    CI_SEGMENT_LIB_PATH = REPO_ROOT / "scripts" / "ci" / "ci_segment_lib.sh"

    def _load_pr_gate_step(self, step_id: str) -> dict:
        wf = yaml.safe_load(self.PR_GATE_WORKFLOW_PATH.read_text(encoding="utf-8"))
        steps = wf["jobs"]["gov-doc-001"]["steps"]
        for step in steps:
            if step.get("id") == step_id:
                return step
        self.fail(f"step id '{step_id}' not found in pr-gate.yml")

    def _run_resolve_push_before_sha(
        self, tmpdir: Path, env_overrides: dict[str, str]
    ) -> tuple[subprocess.CompletedProcess[str], dict[str, str], dict[str, str]]:
        gh_output = tmpdir / "github_output.txt"
        gh_env = tmpdir / "github_env.txt"
        gh_output.write_text("", encoding="utf-8")
        gh_env.write_text("", encoding="utf-8")
        env = dict(os.environ)
        env["GITHUB_OUTPUT"] = str(gh_output)
        env["GITHUB_ENV"] = str(gh_env)
        env.update(env_overrides)
        script = f'source "{self.CI_SEGMENT_LIB_PATH}" && resolve_push_before_sha'
        proc = subprocess.run(
            ["bash", "-c", script],
            cwd=tmpdir,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        outputs: dict[str, str] = {}
        for line in gh_output.read_text(encoding="utf-8").splitlines():
            if "=" in line:
                key, value = line.split("=", 1)
                outputs[key] = value
        env_out: dict[str, str] = {}
        for line in gh_env.read_text(encoding="utf-8").splitlines():
            if "=" in line:
                key, value = line.split("=", 1)
                env_out[key] = value
        return proc, outputs, env_out

    def test_pr_gate_wires_push_before_env_and_unit_test(self) -> None:
        step = self._load_pr_gate_step("push_before")
        step_env = step.get("env") or {}
        self.assertEqual(step_env.get("GITHUB_EVENT_NAME"), "${{ github.event_name }}")
        self.assertEqual(step_env.get("EVENT_BEFORE"), "${{ github.event.before || '' }}")
        self.assertEqual(step_env.get("EVENT_FORCED"), "${{ github.event.forced }}")
        self.assertEqual(step_env.get("REF_NAME"), "${{ github.ref_name }}")
        self.assertEqual(step_env.get("HEAD_SHA"), "${{ github.sha }}")
        self.assertIn("resolve_push_before_sha", step.get("run", ""))

        hygiene_step = self._load_pr_gate_step("seg_repository_hygiene")
        self.assertIn(
            "scripts.ci.test_repository_hygiene_push_before",
            hygiene_step.get("run", ""),
        )

    def test_ci_segment_lib_release_staging_force_push_fallback(self) -> None:
        missing_before = "2" * 40
        with tempfile.TemporaryDirectory() as td:
            tmpdir = Path(td)
            main_sha, head_sha = _init_repo_with_main_and_staging(tmpdir)
            for forced_val, before_val in (
                ("true", missing_before),
                ("false", missing_before),
                ("true", head_sha),
            ):
                with self.subTest(event_forced=forced_val, event_before=before_val):
                    proc, outputs, _ = self._run_resolve_push_before_sha(
                        tmpdir,
                        {
                            "GITHUB_EVENT_NAME": "push",
                            "EVENT_BEFORE": before_val,
                            "EVENT_FORCED": forced_val,
                            "REF_NAME": "release-staging/split-2026-12-12-test",
                            "HEAD_SHA": head_sha,
                        },
                    )
                    self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
                    self.assertEqual(outputs.get("before_sha"), main_sha)

    def test_ci_segment_lib_main_and_release_fail_closed_exit_2(self) -> None:
        missing_before = "3" * 40
        with tempfile.TemporaryDirectory() as td:
            tmpdir = Path(td)
            main_sha, head_sha = _init_repo_with_main_and_staging(tmpdir)
            for ref_name in ("main", "release/2026-12-13"):
                for forced_val in ("true", "false"):
                    with self.subTest(ref_name=ref_name, event_forced=forced_val):
                        proc, _, _ = self._run_resolve_push_before_sha(
                            tmpdir,
                            {
                                "GITHUB_EVENT_NAME": "push",
                                "EVENT_BEFORE": missing_before,
                                "EVENT_FORCED": forced_val,
                                "REF_NAME": ref_name,
                                "HEAD_SHA": head_sha,
                            },
                        )
                        self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
                        self.assertIn(
                            "push before commit is unavailable",
                            proc.stdout + proc.stderr,
                        )
                with self.subTest(reachable_ref=ref_name):
                    proc_ok, outputs_ok, _ = self._run_resolve_push_before_sha(
                        tmpdir,
                        {
                            "GITHUB_EVENT_NAME": "push",
                            "EVENT_BEFORE": main_sha,
                            "EVENT_FORCED": "false",
                            "REF_NAME": ref_name,
                            "HEAD_SHA": head_sha,
                        },
                    )
                    self.assertEqual(proc_ok.returncode, 0, proc_ok.stdout + proc_ok.stderr)
                    self.assertEqual(outputs_ok.get("before_sha"), main_sha)

    def test_ci_segment_lib_all_zero_push_and_orphan_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmpdir = Path(td)
            main_sha, head_sha = _init_repo_with_main_and_staging(tmpdir)
            proc, outputs, _ = self._run_resolve_push_before_sha(
                tmpdir,
                {
                    "GITHUB_EVENT_NAME": "push",
                    "EVENT_BEFORE": "0" * 40,
                    "EVENT_FORCED": "false",
                    "REF_NAME": "release/2026-12-13",
                    "HEAD_SHA": head_sha,
                },
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertEqual(outputs.get("before_sha"), main_sha)

            subprocess.run(
                ["git", "checkout", "--orphan", "release-staging/orphan-2026-12-13"],
                cwd=tmpdir,
                check=True,
                capture_output=True,
            )
            subprocess.run(["git", "rm", "-rf", "."], cwd=tmpdir, check=True, capture_output=True)
            (tmpdir / "orphan.txt").write_text("orphan\n", encoding="utf-8")
            subprocess.run(["git", "add", "orphan.txt"], cwd=tmpdir, check=True, capture_output=True)
            subprocess.run(
                ["git", "commit", "-m", "orphan commit"],
                cwd=tmpdir,
                check=True,
                capture_output=True,
            )
            orphan_head = subprocess.run(
                ["git", "rev-parse", "HEAD"],
                cwd=tmpdir,
                check=True,
                capture_output=True,
                text=True,
            ).stdout.strip()

            proc_orphan, outputs_orphan, _ = self._run_resolve_push_before_sha(
                tmpdir,
                {
                    "GITHUB_EVENT_NAME": "push",
                    "EVENT_BEFORE": "4" * 40,
                    "EVENT_FORCED": "true",
                    "REF_NAME": "release-staging/orphan-2026-12-13",
                    "HEAD_SHA": orphan_head,
                },
            )
            self.assertEqual(proc_orphan.returncode, 2, proc_orphan.stdout + proc_orphan.stderr)
            self.assertIn(
                "failed to resolve authoritative merge-base against origin/main",
                proc_orphan.stdout + proc_orphan.stderr,
            )
            self.assertEqual(outputs_orphan, {})

    def test_ci_segment_lib_workflow_dispatch_and_pull_request(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmpdir = Path(td)
            main_sha, head_sha = _init_repo_with_main_and_staging(tmpdir)
            proc_pr, outputs_pr, _ = self._run_resolve_push_before_sha(
                tmpdir,
                {
                    "GITHUB_EVENT_NAME": "pull_request",
                    "EVENT_BEFORE": "",
                    "EVENT_FORCED": "",
                    "REF_NAME": "123/merge",
                    "HEAD_SHA": head_sha,
                },
            )
            self.assertEqual(proc_pr.returncode, 0, proc_pr.stdout + proc_pr.stderr)
            self.assertEqual(outputs_pr.get("before_sha"), "")

            proc_wd, outputs_wd, env_wd = self._run_resolve_push_before_sha(
                tmpdir,
                {
                    "GITHUB_EVENT_NAME": "workflow_dispatch",
                    "EVENT_BEFORE": "",
                    "HEAD_SHA": head_sha,
                    "GITHUB_SHA": head_sha,
                },
            )
            self.assertEqual(proc_wd.returncode, 0, proc_wd.stdout + proc_wd.stderr)
            self.assertEqual(outputs_wd.get("before_sha"), main_sha)
            self.assertEqual(env_wd.get("BASE_SHA"), main_sha)
            self.assertEqual(env_wd.get("HEAD_SHA"), head_sha)


if __name__ == "__main__":
    unittest.main()
