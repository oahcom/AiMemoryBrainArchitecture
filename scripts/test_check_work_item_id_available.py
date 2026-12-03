#!/usr/bin/env python3
"""Tests for check_work_item_id_available.py."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts.ci.check_work_item_id_available import (
    ProbeResult,
    probe_remote_claim_ref,
    verdict,
)


REPO_ID = "oahcom/AiMemoryBrainArchitecture"
WORK_ITEM_ID = "AID-2026-982"

SCRIPT_PATH = (
    Path(__file__).resolve().parent
    / "ci"
    / "check_work_item_id_available.py"
)

INDEX_PATH = "14-ai-development/work-items/INDEX.md"

WORK_ITEM_PATH = (
    f"14-ai-development/work-items/{WORK_ITEM_ID}"
)


class WorkItemAvailabilityTests(unittest.TestCase):

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.work = self.root / "work"
        self.remote = self.root / "remote.git"

        self.work.mkdir()

        self.git(self.work, "init")
        self.git(self.work, "config", "user.name", "Test")
        self.git(
            self.work,
            "config",
            "user.email",
            "test@example.invalid",
        )

        self.git(
            self.root,
            "init",
            "--bare",
            str(self.remote),
        )

        self.git(
            self.work,
            "remote",
            "add",
            "origin",
            str(self.remote),
        )

        self.commit_tree()

    def tearDown(self) -> None:
        self.temp.cleanup()

    @staticmethod
    def git(
        cwd: Path,
        *args: str,
        expected: int = 0,
    ) -> subprocess.CompletedProcess[str]:

        result = subprocess.run(
            ["git", *args],
            cwd=str(cwd),
            text=True,
            encoding="utf-8",
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )

        if result.returncode != expected:
            raise AssertionError(
                f"git {args!r} returned {result.returncode}; "
                f"expected {expected}\n{result.stderr}"
            )

        return result

    def commit_tree(
        self,
        *,
        add_work_item_dir: bool = False,
        index_text: str = "",
    ) -> None:

        index_file = self.work / INDEX_PATH
        index_file.parent.mkdir(
            parents=True,
            exist_ok=True,
        )
        index_file.write_text(
            index_text,
            encoding="utf-8",
        )

        if add_work_item_dir:
            item_dir = self.work / WORK_ITEM_PATH
            item_dir.mkdir(
                parents=True,
                exist_ok=True,
            )

            (item_dir / "existing.txt").write_text(
                "existing",
                encoding="utf-8",
            )

        self.git(self.work, "add", ".")
        self.git(
            self.work,
            "commit",
            "-m",
            "fixture",
        )

    def run_check(
        self,
        *,
        remote: str | None = None,
        json_output: bool = False,
    ) -> subprocess.CompletedProcess[str]:

        command = [
            sys.executable,
            str(SCRIPT_PATH),
            "--work-item-id",
            WORK_ITEM_ID,
            "--repository",
            REPO_ID,
            "--remote",
            remote if remote is not None else "origin",
            "--repo-root",
            str(self.work),
        ]

        if json_output:
            command.append("--json")

        # Force deterministic UTF-8 output on Windows and Unix.
        # Keep strict decoding so genuine encoding problems remain visible.
        child_env = os.environ.copy()
        child_env["PYTHONIOENCODING"] = "utf-8"

        # The working directory deliberately differs from --repo-root.
        return subprocess.run(
            command,
            cwd=str(self.root),
            env=child_env,
            text=True,
            encoding="utf-8",
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )

    def push_claim_ref(self) -> None:
        ref = (
            f"refs/heads/aid-claims/{WORK_ITEM_ID}"
        )

        self.git(
            self.work,
            "update-ref",
            ref,
            "HEAD",
        )

        self.git(
            self.work,
            "push",
            "origin",
            f"{ref}:{ref}",
        )

    def test_available(self) -> None:
        result = self.run_check()

        self.assertEqual(
            result.returncode,
            0,
            result.stderr,
        )

        lines = result.stdout.splitlines()

        self.assertEqual(
            lines[0],
            "RESULT\tAVAILABLE\t-",
        )

        self.assertIn("AVAILABLE", lines[1])

    def test_taken_by_remote_claim_ref(self) -> None:
        self.push_claim_ref()

        result = self.run_check()

        self.assertEqual(
            result.returncode,
            3,
            result.stderr,
        )

        self.assertEqual(
            result.stdout.splitlines()[0],
            "RESULT\tTAKEN\tremote_claim_ref_exists",
        )

    def test_taken_by_tree_directory(self) -> None:
        self.commit_tree(add_work_item_dir=True)

        result = self.run_check()

        self.assertEqual(
            result.returncode,
            3,
            result.stderr,
        )

        self.assertEqual(
            result.stdout.splitlines()[0],
            "RESULT\tTAKEN\ttree_path_exists",
        )

    def test_taken_by_index_entry(self) -> None:
        self.commit_tree(
            index_text=(
                f"| [{WORK_ITEM_ID}]"
                f"({WORK_ITEM_ID}/manifest.yaml) "
                "| Title | OWNER | TYPE | DISPATCHED |\n"
            )
        )

        result = self.run_check()

        self.assertEqual(
            result.returncode,
            3,
            result.stderr,
        )

        self.assertEqual(
            result.stdout.splitlines()[0],
            "RESULT\tTAKEN\tindex_entry_exists",
        )

    def test_unverifiable_remote_does_not_exist(self) -> None:
        result = self.run_check(
            remote="missing-remote",
        )

        self.assertEqual(
            result.returncode,
            2,
            result.stderr,
        )

        self.assertEqual(
            result.stdout.splitlines()[0],
            "RESULT\tUNVERIFIABLE\tremote_probe_failed",
        )

    def test_unverifiable_ls_remote_failure(self) -> None:
        result = probe_remote_claim_ref(
            "definitely-not-a-valid-remote://invalid",
            WORK_ITEM_ID,
            cwd=self.work,
        )

        self.assertEqual(
            result.state,
            "unverifiable",
        )

        self.assertEqual(
            result.reason,
            "remote_probe_failed",
        )

        combined = verdict(
            result,
            ProbeResult("absent"),
            ProbeResult("absent"),
        )

        self.assertEqual(
            combined.status,
            "UNVERIFIABLE",
        )

    def test_json_available(self) -> None:
        result = self.run_check(json_output=True)

        self.assertEqual(
            result.returncode,
            0,
            result.stderr,
        )

        payload = json.loads(result.stdout)

        self.assertEqual(
            payload["status"],
            "AVAILABLE",
        )

        self.assertEqual(
            payload["reasons"],
            [],
        )

        self.assertEqual(
            payload["work_item_id"],
            WORK_ITEM_ID,
        )

        self.assertEqual(
            payload["repository"],
            REPO_ID,
        )

    def test_tiny_prefix_does_not_match_full_id(self) -> None:
        index_file = self.work / INDEX_PATH

        index_file.write_text(
            "| [AID-2026-950]"
            "(AID-2026-950/manifest.yaml) | Title |\n",
            encoding="utf-8",
        )

        self.git(self.work, "add", ".")
        self.git(
            self.work,
            "commit",
            "-m",
            "prefix fixture",
        )

        result = self.run_check()

        self.assertEqual(
            result.returncode,
            0,
            result.stderr,
        )

    def test_longer_numeric_id_does_not_match(self) -> None:
        index_file = self.work / INDEX_PATH

        index_file.write_text(
            "| [AID-2026-9820]"
            "(AID-2026-9820/manifest.yaml) | Title |\n",
            encoding="utf-8",
        )

        self.git(self.work, "add", ".")
        self.git(
            self.work,
            "commit",
            "-m",
            "long fixture",
        )

        result = self.run_check()

        self.assertEqual(
            result.returncode,
            0,
            result.stderr,
        )


if __name__ == "__main__":
    unittest.main()
