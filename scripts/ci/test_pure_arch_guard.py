"""Regression tests for the trusted-base pure architecture CI entry point."""
from __future__ import annotations

import os
import pathlib
import subprocess
import unittest
from unittest import mock

import pure_arch_guard as guard


BASE = "1" * 40
HEAD = "2" * 40
MERGE_BASE = "3" * 40


class PureArchGuardTests(unittest.TestCase):
    def test_pr_modified_guard_script_is_not_executed(self):
        calls = []

        def fake_run(command, **kwargs):
            calls.append(command)
            outputs = {
                ("git", "rev-parse", "HEAD"): BASE.encode(),
                ("git", "merge-base", BASE, HEAD): MERGE_BASE.encode(),
                ("git", "diff", "--name-status", "-z", "--find-renames", MERGE_BASE, HEAD): b"M\0scripts/ci/pure_arch_guard.py\0",
            }
            return subprocess.CompletedProcess(command, 0, outputs.get(tuple(command), b""), b"")

        with mock.patch.object(guard.subprocess, "run", side_effect=fake_run):
            self.assertEqual(guard.enforce(BASE, HEAD), 0)
        self.assertIn(["git", "fetch", "--no-tags", "origin", HEAD], calls)
        self.assertTrue(all(command[0] == "git" for command in calls))
        self.assertFalse(any("python" in " ".join(command) for command in calls))

    def test_base_advance_uses_merge_base_as_diff_start(self):
        calls = []

        def fake_run(command, **kwargs):
            calls.append(command)
            output = {
                ("git", "rev-parse", "HEAD"): BASE.encode(),
                ("git", "merge-base", BASE, HEAD): MERGE_BASE.encode(),
                ("git", "diff", "--name-status", "-z", "--find-renames", MERGE_BASE, HEAD): b"M\0docs/allowed.md\0",
            }.get(tuple(command), b"")
            return subprocess.CompletedProcess(command, 0, output, b"")

        with mock.patch.object(guard.subprocess, "run", side_effect=fake_run):
            self.assertEqual(guard.enforce(BASE, HEAD), 0)
        self.assertIn(["git", "diff", "--name-status", "-z", "--find-renames", MERGE_BASE, HEAD], calls)
        self.assertNotIn(["git", "diff", "--name-status", "-z", "--find-renames", BASE, HEAD], calls)

    def test_forbidden_paths_fail_closed(self):
        def fake_run(command, **kwargs):
            output = {
                ("git", "rev-parse", "HEAD"): BASE.encode(),
                ("git", "merge-base", BASE, HEAD): MERGE_BASE.encode(),
                ("git", "diff", "--name-status", "-z", "--find-renames", MERGE_BASE, HEAD): b"A\0crates/new/src/lib.rs\0",
            }.get(tuple(command), b"")
            return subprocess.CompletedProcess(command, 0, output, b"")

        with mock.patch.object(guard.subprocess, "run", side_effect=fake_run):
            self.assertEqual(guard.enforce(BASE, HEAD), 1)

    def test_rename_and_copy_records_check_both_paths(self):
        for payload in (
            b"R100\0docs/old.md\0crates/moved/lib.rs\0",
            b"C090\0crates/src/lib.rs\0docs/copied.md\0",
        ):
            def fake_run(command, **kwargs):
                output = {
                    ("git", "rev-parse", "HEAD"): BASE.encode(),
                    ("git", "merge-base", BASE, HEAD): MERGE_BASE.encode(),
                    ("git", "diff", "--name-status", "-z", "--find-renames", MERGE_BASE, HEAD): payload,
                }.get(tuple(command), b"")
                return subprocess.CompletedProcess(command, 0, output, b"")

            with mock.patch.object(guard.subprocess, "run", side_effect=fake_run):
                self.assertEqual(guard.enforce(BASE, HEAD), 1)

    def test_paths_rejects_malformed_status_and_truncated_records(self):
        for bad in (
            b"Afoo\0docs/ok.md\0",
            b"X\0docs/ok.md\0",
            b"Rabc\0a\0b\0",
            b"R100\0only_one_path\0",
            b"M\0",
            b"M\0docs/allowed.md",
        ):
            with self.assertRaises(ValueError):
                guard._paths(bad)

    def test_invalid_sha_and_git_failure_return_exit_code_2_from_main(self):
        with mock.patch.dict(os.environ, {"BASE_SHA": "SHORT", "HEAD_SHA": HEAD}, clear=False):
            self.assertEqual(guard.main(), 2)

        def fail_run(command, **kwargs):
            return subprocess.CompletedProcess(command, 128, b"", b"fatal: bad object")

        with mock.patch.dict(os.environ, {"BASE_SHA": BASE, "HEAD_SHA": HEAD}, clear=False):
            with mock.patch.object(guard.subprocess, "run", side_effect=fail_run):
                self.assertEqual(guard.main(), 2)

    def test_checkout_must_match_trusted_base(self):
        def fake_run(command, **kwargs):
            return subprocess.CompletedProcess(command, 0, b"4" * 40, b"")

        with mock.patch.object(guard.subprocess, "run", side_effect=fake_run):
            with self.assertRaisesRegex(RuntimeError, "trusted checkout mismatch"):
                guard.enforce(BASE, HEAD)

    def test_workflow_controls_main_and_release_and_checks_out_base(self):
        root = pathlib.Path(__file__).resolve().parents[2]
        workflow = (root / ".github/workflows/pure-arch-guard.yml").read_text(encoding="utf-8")
        self.assertIn('branches: ["main", "release/*"]', workflow)
        checkout = workflow.split("- uses: actions/checkout@v4", 1)[1].split("- name:", 1)[0]
        self.assertIn("ref: ${{ github.event.pull_request.base.sha }}", checkout)
        self.assertNotIn("pull_request.head.sha", checkout)


if __name__ == "__main__":
    unittest.main()
