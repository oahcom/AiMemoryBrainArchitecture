#!/usr/bin/env python3
"""Unit and CLI tests for scripts/ci/check_work_item_id_available.py."""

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

CI_DIR = Path(__file__).resolve().parent
if str(CI_DIR) not in sys.path:
    sys.path.insert(0, str(CI_DIR))

import check_work_item_id_available as mod  # noqa: E402

SCRIPT_PATH = CI_DIR / "check_work_item_id_available.py"
REPO_ID = "oahcom/AiMemoryBrainArchitecture"
INDEX_REL = mod.TREE_INDEX_PATH
ITEMS_REL = mod.TREE_MANIFEST_ROOT


def _git(cwd: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    proc = subprocess.run(
        ["git", *args],
        cwd=str(cwd),
        text=True,
        encoding="utf-8",
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if check and proc.returncode != 0:
        raise AssertionError(f"git {args!r} failed ({proc.returncode}): {proc.stderr}")
    return proc


class _RepoFixtureMixin:
    """Create a real temporary Git worktree paired with a local bare remote."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.work = self.root / "work"
        self.remote = self.root / "remote.git"
        self.work.mkdir()
        _git(self.work, "init")
        _git(self.work, "config", "user.name", "CI Test")
        _git(self.work, "config", "user.email", "ci-test@example.invalid")
        _git(self.root, "init", "--bare", str(self.remote))
        _git(self.work, "remote", "add", "origin", str(self.remote))
        self.commit_state()

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def commit_state(
        self,
        *,
        index_text: str | None = "# Work Items Index\n",
        item_dirs: tuple[str, ...] = (),
    ) -> None:
        if index_text is not None:
            index_file = self.work / INDEX_REL
            index_file.parent.mkdir(parents=True, exist_ok=True)
            index_file.write_text(index_text, encoding="utf-8")
        for item_id in item_dirs:
            item_dir = self.work / ITEMS_REL / item_id
            item_dir.mkdir(parents=True, exist_ok=True)
            (item_dir / "manifest.yaml").write_text(f"id: {item_id}\n", encoding="utf-8")
        _git(self.work, "add", "-A")
        _git(self.work, "commit", "--allow-empty", "-m", "fixture commit")

    def push_claim(self, work_item_id: str) -> None:
        ref = f"{mod.CLAIM_REF_PREFIX}{work_item_id}"
        _git(self.work, "update-ref", ref, "HEAD")
        _git(self.work, "push", "origin", f"{ref}:{ref}")

    def run_cli(
        self,
        *,
        work_item_id: str = "AID-2026-982",
        repository: str = REPO_ID,
        remote: str = "origin",
        repo_root: Path | None = None,
        as_json: bool = False,
    ) -> subprocess.CompletedProcess[str]:
        cmd = [
            sys.executable,
            str(SCRIPT_PATH),
            "--work-item-id",
            work_item_id,
            "--repository",
            repository,
            "--remote",
            remote,
            "--repo-root",
            str(repo_root if repo_root is not None else self.work),
        ]
        if as_json:
            cmd.append("--json")
        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"
        return subprocess.run(
            cmd,
            cwd=str(self.root),
            env=env,
            text=True,
            encoding="utf-8",
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )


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


class AvailabilityProbeAndCliTests(_RepoFixtureMixin, unittest.TestCase):
    """Real Git repository and CLI tests covering available, taken, and boundary cases."""

    def test_available_3digit_and_4digit_ids_pass(self) -> None:
        for wid in ("AID-2026-982", "AID-2026-1000"):
            proc = self.run_cli(work_item_id=wid, as_json=True)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            payload = json.loads(proc.stdout)
            self.assertEqual(payload["status"], "AVAILABLE")
            self.assertEqual(payload["reasons"], [])
            self.assertEqual(payload["work_item_id"], wid)
            self.assertEqual(payload["repository"], REPO_ID)

    def test_available_text_output_format(self) -> None:
        proc = self.run_cli(work_item_id="AID-2026-982", as_json=False)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        lines = proc.stdout.splitlines()
        self.assertEqual(lines[0], "RESULT\tAVAILABLE\t-")
        self.assertIn("AVAILABLE", lines[1])

    def test_taken_by_remote_claim_ref_3digit_and_4digit(self) -> None:
        for wid in ("AID-2026-982", "AID-2026-1042"):
            self.push_claim(wid)
            probe = mod.probe_remote_claim_ref("origin", wid, cwd=self.work)
            self.assertEqual(probe.state, "present")
            self.assertEqual(probe.reason, "remote_claim_ref_exists")

            proc = self.run_cli(work_item_id=wid, as_json=True)
            self.assertEqual(proc.returncode, 3, proc.stderr)
            payload = json.loads(proc.stdout)
            self.assertEqual(payload["status"], "TAKEN")
            self.assertEqual(payload["reasons"], ["remote_claim_ref_exists"])

    def test_taken_by_head_tree_directory(self) -> None:
        wid = "AID-2026-777"
        self.commit_state(item_dirs=(wid,))
        probe = mod.probe_tree(self.work, wid)
        self.assertEqual(probe.state, "present")
        self.assertEqual(probe.reason, "tree_path_exists")

        proc = self.run_cli(work_item_id=wid)
        self.assertEqual(proc.returncode, 3, proc.stderr)
        self.assertEqual(proc.stdout.splitlines()[0], "RESULT\tTAKEN\ttree_path_exists")

    def test_taken_by_index_yaml_and_yml_extensions(self) -> None:
        self.commit_state(
            index_text=(
                "| [AID-2026-301](AID-2026-301/manifest.yaml) | Title |\n"
                "| [AID-2026-1302](AID-2026-1302/manifest.yml) | Title |\n"
            )
        )
        for wid in ("AID-2026-301", "AID-2026-1302"):
            probe = mod.probe_index(self.work, wid)
            self.assertEqual(probe.state, "present")
            self.assertEqual(probe.reason, "index_entry_exists")

            proc = self.run_cli(work_item_id=wid, as_json=True)
            self.assertEqual(proc.returncode, 3, proc.stderr)
            self.assertEqual(json.loads(proc.stdout)["reasons"], ["index_entry_exists"])

    def test_taken_aggregates_all_three_probes_in_order(self) -> None:
        wid = "AID-2026-888"
        self.commit_state(
            index_text=f"| [{wid}]({wid}/manifest.yaml) | All three |\n",
            item_dirs=(wid,),
        )
        self.push_claim(wid)
        proc = self.run_cli(work_item_id=wid, as_json=True)
        self.assertEqual(proc.returncode, 3, proc.stderr)
        payload = json.loads(proc.stdout)
        self.assertEqual(payload["status"], "TAKEN")
        self.assertEqual(
            payload["reasons"],
            ["remote_claim_ref_exists", "tree_path_exists", "index_entry_exists"],
        )

    def test_taken_wins_over_unverifiable_remote_in_cli(self) -> None:
        wid = "AID-2026-612"
        self.commit_state(item_dirs=(wid,))
        proc = self.run_cli(work_item_id=wid, remote="nonexistent-remote", as_json=True)
        self.assertEqual(proc.returncode, 3, proc.stderr)
        payload = json.loads(proc.stdout)
        self.assertEqual(payload["status"], "TAKEN")
        self.assertEqual(payload["reasons"], ["tree_path_exists"])

    def test_index_mismatched_link_and_superstring_do_not_match(self) -> None:
        self.commit_state(
            index_text=(
                "| [AID-2026-982](AID-2026-983/manifest.yaml) | Mismatch |\n"
                "| [AID-2026-9820](AID-2026-9820/manifest.yaml) | Longer |\n"
                "| [AID-2026-981](AID-2026-981/manifest.yaml) | Neighbor |\n"
            )
        )
        self.assertEqual(mod.probe_index(self.work, "AID-2026-982").state, "absent")
        proc = self.run_cli(work_item_id="AID-2026-982")
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_uncommitted_working_tree_changes_do_not_trigger_taken(self) -> None:
        wid = "AID-2026-555"
        uncommitted_dir = self.work / ITEMS_REL / wid
        uncommitted_dir.mkdir(parents=True, exist_ok=True)
        (uncommitted_dir / "manifest.yaml").write_text("id: AID-2026-555\n", encoding="utf-8")
        (self.work / INDEX_REL).write_text(
            f"| [{wid}]({wid}/manifest.yaml) | Dirty |\n",
            encoding="utf-8",
        )
        self.assertEqual(mod.probe_tree(self.work, wid).state, "absent")
        self.assertEqual(mod.probe_index(self.work, wid).state, "absent")
        proc = self.run_cli(work_item_id=wid)
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_unverifiable_on_missing_remote_missing_index_and_non_git_dir(self) -> None:
        proc = self.run_cli(remote="no-such-remote", as_json=True)
        self.assertEqual(proc.returncode, 2, proc.stderr)
        payload = json.loads(proc.stdout)
        self.assertEqual(payload["status"], "UNVERIFIABLE")
        self.assertEqual(payload["reasons"], ["remote_probe_failed"])

        _git(self.work, "rm", INDEX_REL)
        _git(self.work, "commit", "-m", "remove index")
        idx_probe = mod.probe_index(self.work, "AID-2026-982")
        self.assertEqual(idx_probe.state, "unverifiable")
        self.assertEqual(idx_probe.reason, "index_probe_failed")

        plain_dir = self.root / "not-a-repo"
        plain_dir.mkdir()
        self.assertEqual(mod.probe_tree(plain_dir, "AID-2026-982").reason, "tree_probe_failed")
        self.assertEqual(mod.probe_index(plain_dir, "AID-2026-982").reason, "index_probe_failed")

        empty_repo = self.root / "empty-repo"
        empty_repo.mkdir()
        _git(empty_repo, "init")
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
                proc = self.run_cli(work_item_id=bad_id)
                self.assertEqual(proc.returncode, 2, f"expected exit 2 for {bad_id!r}")
                self.assertIn("--work-item-id", proc.stderr)

    def test_invalid_repository_and_blank_remote_rejected(self) -> None:
        for bad_repo in ("", "noslash", "a/b/c", "owner/repo name", "owner/repo\n"):
            with self.subTest(bad_repo=bad_repo):
                proc = self.run_cli(repository=bad_repo)
                self.assertEqual(proc.returncode, 2, f"expected exit 2 for {bad_repo!r}")
                self.assertIn("--repository", proc.stderr)

        proc_blank = self.run_cli(remote="   ")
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


if __name__ == "__main__":
    unittest.main()
