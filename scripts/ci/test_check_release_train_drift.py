#!/usr/bin/env python3
"""Real-Git regression tests for the release-train drift preflight."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Dict, Optional, Sequence


REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
SCRIPT_PATH = (
    REPOSITORY_ROOT
    / "scripts"
    / "ci"
    / "check_release_train_drift.py"
)

ENGINE_FILES = (
    "scripts/ci/release_train.py",
    "scripts/ci/release_train_integration.py",
    "scripts/ci/release_approval.py",
)

EXIT_NO_DRIFT = 0
EXIT_ENGINE_DRIFT = 3
EXIT_FAIL_CLOSED = 4


def run_command(
    command: Sequence[str],
    *,
    cwd: Path,
    env: Optional[Dict[str, str]] = None,
) -> subprocess.CompletedProcess:
    """Run a command with deterministic UTF-8 text decoding."""
    child_env = os.environ.copy()
    child_env["PYTHONIOENCODING"] = "utf-8"

    if env:
        child_env.update(env)

    return subprocess.run(
        list(command),
        cwd=str(cwd),
        env=child_env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )


class ReleaseTrainDriftTests(unittest.TestCase):
    """Exercise the gate against temporary repositories and real commits."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory(
            prefix="release-train-drift-"
        )
        self.repo = Path(self.temp_dir.name)

        self.git("init")
        self.git("config", "user.name", "Drift Test")
        self.git("config", "user.email", "drift-test@example.invalid")

        for path in ENGINE_FILES:
            self.write(path, "engine-baseline\n")

        self.write("src/business.py", "business-baseline\n")
        self.git("add", ".")
        self.git("commit", "-m", "baseline engine")

        self.base_commit = self.git(
            "rev-parse", "HEAD"
        ).stdout.strip()

        self.git(
            "branch",
            "main",
            self.base_commit,
        )
        self.git(
            "branch",
            "release/test",
            self.base_commit,
        )

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def git(self, *arguments: str) -> subprocess.CompletedProcess:
        result = run_command(
            ["git", *arguments],
            cwd=self.repo,
        )
        self.assertEqual(
            result.returncode,
            0,
            msg=(
                "Git command failed: {}\nstdout:\n{}\nstderr:\n{}".format(
                    arguments,
                    result.stdout,
                    result.stderr,
                )
            ),
        )
        return result

    def write(self, relative_path: str, content: str) -> None:
        path = self.repo / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8", newline="\n")

    def commit(self, message: str) -> str:
        self.git("add", "-A")
        self.git("commit", "-m", message)
        return self.git("rev-parse", "HEAD").stdout.strip()

    def create_release_commit(self) -> str:
        self.git("checkout", "-B", "release/test", "main")
        return self.git("rev-parse", "HEAD").stdout.strip()

    def run_gate(
        self,
        *arguments: str,
    ) -> subprocess.CompletedProcess:
        return run_command(
            [
                sys.executable,
                str(SCRIPT_PATH),
                "--base-ref",
                "main",
                "--release-ref",
                "release/test",
                *arguments,
            ],
            cwd=self.repo,
        )

    def test_no_engine_drift_returns_zero_and_none(self) -> None:
        result = self.run_gate()

        self.assertEqual(result.returncode, EXIT_NO_DRIFT)
        self.assertIn("ENGINE-DRIFT: NONE", result.stdout)
        self.assertIn("Business-file changes: NO", result.stdout)

    def test_business_drift_does_not_affect_engine_verdict(self) -> None:
        self.git("checkout", "-B", "release/test", "main")
        self.write("src/business.py", "business-updated\n")
        self.commit("business-only change")

        result = self.run_gate()

        self.assertEqual(result.returncode, EXIT_NO_DRIFT)
        self.assertIn("ENGINE-DRIFT: NONE", result.stdout)
        self.assertIn("Business-file changes: YES", result.stdout)
        self.assertIn(
            "do not affect the engine drift verdict",
            result.stdout,
        )

    def test_engine_bootstrap_drift_reports_both_blob_shas(self) -> None:
        self.create_release_commit()
        self.write(
            "scripts/ci/release_train.py",
            "engine-repaired\n",
        )
        self.commit("repair release train engine")

        result = self.run_gate()

        self.assertEqual(result.returncode, EXIT_ENGINE_DRIFT)
        self.assertIn(
            "ENGINE-BOOTSTRAP-DRIFT: scripts/ci/release_train.py",
            result.stdout,
        )
        self.assertIn("main=", result.stdout)
        self.assertIn("release=", result.stdout)
        self.assertIn("22:00 CST", result.stdout)

        main_sha = self.git(
            "rev-parse",
            "main:scripts/ci/release_train.py",
        ).stdout.strip()

        release_sha = self.git(
            "rev-parse",
            "release/test:scripts/ci/release_train.py",
        ).stdout.strip()

        self.assertIn("main=" + main_sha, result.stdout)
        self.assertIn("release=" + release_sha, result.stdout)
        self.assertNotEqual(main_sha, release_sha)

    def test_missing_release_ref_fails_closed(self) -> None:
        result = run_command(
            [
                sys.executable,
                str(SCRIPT_PATH),
                "--base-ref",
                "main",
                "--release-ref",
                "release/does-not-exist",
            ],
            cwd=self.repo,
        )

        self.assertEqual(result.returncode, EXIT_FAIL_CLOSED)
        self.assertIn("FAIL-CLOSED", result.stdout)
        self.assertNotEqual(result.returncode, EXIT_NO_DRIFT)
        self.assertNotIn("ENGINE-DRIFT: NONE", result.stdout)

    def test_partial_engine_tree_fails_closed(self) -> None:
        self.git("checkout", "-B", "release/test", "main")

        missing_path = "scripts/ci/release_approval.py"
        (self.repo / missing_path).unlink()

        self.commit("remove one required engine file")

        result = self.run_gate()

        self.assertEqual(result.returncode, EXIT_FAIL_CLOSED)
        self.assertIn("FAIL-CLOSED", result.stdout)
        self.assertNotIn("ENGINE-DRIFT: NONE", result.stdout)
        self.assertNotIn(
            "ENGINE-BOOTSTRAP-DRIFT:",
            result.stdout,
        )

    def test_json_output_is_parseable_and_matches_human_fields(self) -> None:
        self.git("checkout", "-B", "release/test", "main")
        self.write("src/business.py", "business-json-test\n")
        self.commit("business-only JSON test")

        result = self.run_gate("--json")

        self.assertEqual(result.returncode, EXIT_NO_DRIFT)

        payload = json.loads(result.stdout)

        self.assertEqual(payload["status"], "NO-DRIFT")
        self.assertEqual(payload["exit_code"], EXIT_NO_DRIFT)
        self.assertEqual(payload["base_ref"], "main")
        self.assertEqual(payload["release_ref"], "release/test")
        self.assertTrue(payload["business_drift"])
        self.assertEqual(payload["drift_files"], [])
        self.assertEqual(
            {item["path"] for item in payload["engine_files"]},
            set(ENGINE_FILES),
        )
        self.assertIn(
            "Business-file changes",
            payload["message"],
        )

    def test_self_check_is_offline_and_returns_no_drift(self) -> None:
        result = run_command(
            [
                sys.executable,
                str(SCRIPT_PATH),
                "--self-check",
                "--json",
            ],
            cwd=self.repo,
        )

        self.assertEqual(result.returncode, EXIT_NO_DRIFT)

        payload = json.loads(result.stdout)

        self.assertEqual(payload["status"], "NO-DRIFT")
        self.assertEqual(payload["base_ref"], "HEAD")
        self.assertEqual(payload["release_ref"], "HEAD")
        self.assertEqual(payload["drift_files"], [])
        self.assertEqual(len(payload["engine_files"]), 3)


if __name__ == "__main__":
    unittest.main()
