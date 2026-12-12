"""Regression tests for repository-hygiene.yml push-before SHA resolution."""

from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

import yaml


class RepositoryHygienePushBeforeTests(unittest.TestCase):
    WORKFLOW_PATH = (
        Path(__file__).resolve().parents[2]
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


if __name__ == "__main__":
    unittest.main()
