#!/usr/bin/env python3
"""Tests for check_work_item_id_available.py."""

from __future__ import annotations

import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts.ci import check_work_item_id_available as mod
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
        work_item_ids: tuple[str, ...] = (),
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

        ids_to_add = list(work_item_ids)
        if add_work_item_dir:
            ids_to_add.append(WORK_ITEM_ID)
        for wid in ids_to_add:
            item_dir = self.work / mod.TREE_MANIFEST_ROOT / wid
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
            "--allow-empty",
            "-m",
            "fixture",
        )

    def run_check(
        self,
        *,
        work_item_id: str = WORK_ITEM_ID,
        repository: str = REPO_ID,
        remote: str | None = None,
        repo_root: Path | None = None,
        json_output: bool = False,
    ) -> subprocess.CompletedProcess[str]:

        command = [
            sys.executable,
            str(SCRIPT_PATH),
            "--work-item-id",
            work_item_id,
            "--repository",
            repository,
            "--remote",
            remote if remote is not None else "origin",
            "--repo-root",
            str(repo_root if repo_root is not None else self.work),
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

    def push_claim_ref(self, work_item_id: str = WORK_ITEM_ID) -> None:
        ref = (
            f"refs/heads/aid-claims/{work_item_id}"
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

    def test_available_3digit_and_4digit_ids_pass(self) -> None:
        for wid in ("AID-2026-982", "AID-2026-1000"):
            proc = self.run_check(work_item_id=wid, json_output=True)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            payload = json.loads(proc.stdout)
            self.assertEqual(payload["status"], "AVAILABLE")
            self.assertEqual(payload["reasons"], [])
            self.assertEqual(payload["work_item_id"], wid)
            self.assertEqual(payload["repository"], REPO_ID)

    def test_taken_by_remote_claim_ref_3digit_and_4digit(self) -> None:
        for wid in ("AID-2026-982", "AID-2026-1042"):
            self.push_claim_ref(wid)
            probe = mod.probe_remote_claim_ref("origin", wid, cwd=self.work)
            self.assertEqual(probe.state, "present")
            self.assertEqual(probe.reason, "remote_claim_ref_exists")

            proc = self.run_check(work_item_id=wid, json_output=True)
            self.assertEqual(proc.returncode, 3, proc.stderr)
            payload = json.loads(proc.stdout)
            self.assertEqual(payload["status"], "TAKEN")
            self.assertEqual(payload["reasons"], ["remote_claim_ref_exists"])

    def test_taken_by_head_tree_directory_direct_probe(self) -> None:
        wid = "AID-2026-777"
        self.commit_tree(work_item_ids=(wid,))
        probe = mod.probe_tree(self.work, wid)
        self.assertEqual(probe.state, "present")
        self.assertEqual(probe.reason, "tree_path_exists")

        proc = self.run_check(work_item_id=wid)
        self.assertEqual(proc.returncode, 3, proc.stderr)
        self.assertEqual(proc.stdout.splitlines()[0], "RESULT\tTAKEN\ttree_path_exists")

    def test_taken_by_index_yaml_and_yml_extensions(self) -> None:
        self.commit_tree(
            index_text=(
                "| [AID-2026-301](AID-2026-301/manifest.yaml) | Title |\n"
                "| [AID-2026-1302](AID-2026-1302/manifest.yml) | Title |\n"
            )
        )
        for wid in ("AID-2026-301", "AID-2026-1302"):
            probe = mod.probe_index(self.work, wid)
            self.assertEqual(probe.state, "present")
            self.assertEqual(probe.reason, "index_entry_exists")

            proc = self.run_check(work_item_id=wid, json_output=True)
            self.assertEqual(proc.returncode, 3, proc.stderr)
            self.assertEqual(json.loads(proc.stdout)["reasons"], ["index_entry_exists"])

    def test_taken_aggregates_all_three_probes_in_order(self) -> None:
        wid = "AID-2026-888"
        self.commit_tree(
            index_text=f"| [{wid}]({wid}/manifest.yaml) | All three |\n",
            work_item_ids=(wid,),
        )
        self.push_claim_ref(wid)
        proc = self.run_check(work_item_id=wid, json_output=True)
        self.assertEqual(proc.returncode, 3, proc.stderr)
        payload = json.loads(proc.stdout)
        self.assertEqual(payload["status"], "TAKEN")
        self.assertEqual(
            payload["reasons"],
            ["remote_claim_ref_exists", "tree_path_exists", "index_entry_exists"],
        )

    def test_taken_wins_over_unverifiable_remote_in_cli(self) -> None:
        wid = "AID-2026-612"
        self.commit_tree(work_item_ids=(wid,))
        proc = self.run_check(
            work_item_id=wid,
            remote="nonexistent-remote",
            json_output=True,
        )
        self.assertEqual(proc.returncode, 3, proc.stderr)
        payload = json.loads(proc.stdout)
        self.assertEqual(payload["status"], "TAKEN")
        self.assertEqual(payload["reasons"], ["tree_path_exists"])

    def test_index_mismatched_link_and_superstring_do_not_match(self) -> None:
        self.commit_tree(
            index_text=(
                "| [AID-2026-982](AID-2026-983/manifest.yaml) | Mismatch |\n"
                "| [AID-2026-9820](AID-2026-9820/manifest.yaml) | Longer |\n"
                "| [AID-2026-981](AID-2026-981/manifest.yaml) | Neighbor |\n"
            )
        )
        self.assertEqual(mod.probe_index(self.work, "AID-2026-982").state, "absent")
        proc = self.run_check(work_item_id="AID-2026-982")
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_uncommitted_working_tree_changes_do_not_trigger_taken(self) -> None:
        wid = "AID-2026-555"
        uncommitted_dir = self.work / mod.TREE_MANIFEST_ROOT / wid
        uncommitted_dir.mkdir(parents=True, exist_ok=True)
        (uncommitted_dir / "manifest.yaml").write_text("id: AID-2026-555\n", encoding="utf-8")
        (self.work / INDEX_PATH).write_text(
            f"| [{wid}]({wid}/manifest.yaml) | Dirty |\n",
            encoding="utf-8",
        )
        self.assertEqual(mod.probe_tree(self.work, wid).state, "absent")
        self.assertEqual(mod.probe_index(self.work, wid).state, "absent")
        proc = self.run_check(work_item_id=wid)
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_unverifiable_on_missing_remote_missing_index_and_non_git_dir(self) -> None:
        proc = self.run_check(remote="no-such-remote", json_output=True)
        self.assertEqual(proc.returncode, 2, proc.stderr)
        payload = json.loads(proc.stdout)
        self.assertEqual(payload["status"], "UNVERIFIABLE")
        self.assertEqual(payload["reasons"], ["remote_probe_failed"])

        self.git(self.work, "rm", INDEX_PATH)
        self.git(self.work, "commit", "-m", "remove index")
        idx_probe = mod.probe_index(self.work, "AID-2026-982")
        self.assertEqual(idx_probe.state, "unverifiable")
        self.assertEqual(idx_probe.reason, "index_probe_failed")

        plain_dir = self.root / "not-a-repo"
        plain_dir.mkdir()
        self.assertEqual(mod.probe_tree(plain_dir, "AID-2026-982").reason, "tree_probe_failed")
        self.assertEqual(mod.probe_index(plain_dir, "AID-2026-982").reason, "index_probe_failed")

        empty_repo = self.root / "empty-repo"
        empty_repo.mkdir()
        self.git(empty_repo, "init")
        self.assertEqual(mod.probe_tree(empty_repo, "AID-2026-982").reason, "tree_probe_failed")
        self.assertEqual(mod.probe_index(empty_repo, "AID-2026-982").reason, "index_probe_failed")

    def test_invalid_work_item_id_formats_rejected(self) -> None:
        invalid_ids = (
            "",
            "AID-2026-12",
            "AID-2026-12345",
            "aid-2026-123",
            "WI-2026-123",
            "AID-26-123",
            "AID-2026-12A",
            "AID-2026-123\n",
            " AID-2026-123",
        )
        for bad_id in invalid_ids:
            with self.subTest(bad_id=bad_id):
                proc = self.run_check(work_item_id=bad_id)
                self.assertEqual(proc.returncode, 2, f"expected exit 2 for {bad_id!r}")
                self.assertIn("--work-item-id", proc.stderr)

    def test_invalid_repository_and_blank_remote_rejected(self) -> None:
        for bad_repo in ("", "noslash", "a/b/c", "owner/repo name", "owner/repo\n"):
            with self.subTest(bad_repo=bad_repo):
                proc = self.run_check(repository=bad_repo)
                self.assertEqual(proc.returncode, 2, f"expected exit 2 for {bad_repo!r}")
                self.assertIn("--repository", proc.stderr)

        proc_blank = self.run_check(remote="   ")
        self.assertEqual(proc_blank.returncode, 2)
        self.assertIn("--remote", proc_blank.stderr)

    def test_direct_main_entrypoint_return_codes(self) -> None:
        out_buf = io.StringIO()
        with contextlib.redirect_stdout(out_buf):
            rc_ok = mod.main(
                [
                    "--work-item-id",
                    "AID-2026-990",
                    "--repository",
                    REPO_ID,
                    "--remote",
                    "origin",
                    "--repo-root",
                    str(self.work),
                    "--json",
                ]
            )
        self.assertEqual(rc_ok, 0)
        self.assertEqual(json.loads(out_buf.getvalue())["status"], "AVAILABLE")

        err_buf = io.StringIO()
        with contextlib.redirect_stderr(err_buf), self.assertRaises(SystemExit) as ctx:
            mod.main(
                [
                    "--work-item-id",
                    "INVALID",
                    "--repository",
                    REPO_ID,
                    "--repo-root",
                    str(self.work),
                ]
            )
        self.assertEqual(ctx.exception.code, 2)
        self.assertIn("--work-item-id", err_buf.getvalue())


class ProbeResultAndVerdictTests(unittest.TestCase):
    """Direct unit tests for ProbeResult validation and verdict precedence."""

    def test_probe_result_rejects_invalid_state(self) -> None:
        with self.assertRaises(ValueError):
            mod.ProbeResult("unknown")

    def test_verdict_available_when_all_probes_absent(self) -> None:
        v = mod.verdict(
            mod.ProbeResult("absent"),
            mod.ProbeResult("absent"),
            mod.ProbeResult("absent"),
        )
        self.assertEqual(v.status, "AVAILABLE")
        self.assertEqual(v.reasons, ())

    def test_verdict_taken_overrides_unverifiable_and_aggregates_reasons(self) -> None:
        v = mod.verdict(
            mod.ProbeResult("unverifiable", "remote_probe_failed"),
            mod.ProbeResult("present", "tree_path_exists"),
            mod.ProbeResult("present", "index_entry_exists"),
        )
        self.assertEqual(v.status, "TAKEN")
        self.assertEqual(v.reasons, ("tree_path_exists", "index_entry_exists"))

    def test_verdict_unverifiable_collects_all_failures_with_default_reason(self) -> None:
        v = mod.verdict(
            mod.ProbeResult("unverifiable", "remote_probe_failed"),
            mod.ProbeResult("absent"),
            mod.ProbeResult("unverifiable"),
        )
        self.assertEqual(v.status, "UNVERIFIABLE")
        self.assertEqual(v.reasons, ("remote_probe_failed", "probe_failed"))


if __name__ == "__main__":
    unittest.main()
