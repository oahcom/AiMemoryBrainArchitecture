#!/usr/bin/env python3
"""Caller-level fail-closed contract tests for Git cat-file batch failures."""
from __future__ import annotations

import contextlib
import io
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))

import _manifest_base_pointers_git as base_git
import check_manifest_base_pointers as base_checker
import check_manifest_blob_pins as blob_checker
import check_prompt_commit_trace as prompt_checker
import manifest_blob_pin_types as blob_types
from git_batch_reader import GitBatchEOFError


class _EOFReader:
    def batch_check(self, _spec):
        raise GitBatchEOFError("unexpected EOF from test git cat-file")

    def batch_read(self, _spec):
        raise GitBatchEOFError("unexpected EOF from test git cat-file")

    def read_blob(self, _spec):
        raise GitBatchEOFError("unexpected EOF from test git cat-file")

    def close(self):
        pass


def init_repo(root: Path, files: dict[str, str]) -> str:
    def git(*args: str) -> str:
        return subprocess.run(
            ["git", *args], cwd=root, check=True, capture_output=True, text=True
        ).stdout.strip()

    git("init", "-q")
    git("config", "user.name", "Batch Contract Tests")
    git("config", "user.email", "batch-contract@example.invalid")
    for name, content in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    git("add", ".")
    git("commit", "-q", "-m", "fixture")
    return git("rev-parse", "HEAD")


class GitBatchCallerExceptionContractTests(unittest.TestCase):
    def test_eof_error_preserves_both_exception_contracts(self):
        error = GitBatchEOFError("unexpected EOF")
        self.assertIsInstance(error, EOFError)
        self.assertIsInstance(error, RuntimeError)

    def test_base_pointer_caller_translates_eof_and_cli_returns_two(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            sha = init_repo(root, {
                "14-ai-development/work-items/AID-2026-901/manifest.yaml":
                    "work_item_id: AID-2026-901\nbase_commit_sha: " + "a" * 40 + "\n",
            })
            with mock.patch.object(base_git, "GitBatchReader", return_value=_EOFReader()):
                git = base_git.Git(root)
                with self.assertRaises(base_git.GitFailure):
                    git.read_blob(sha, "14-ai-development/work-items/AID-2026-901/manifest.yaml")
                stdout = io.StringIO()
                with contextlib.redirect_stdout(stdout):
                    code = base_checker.main(["--root", str(root), "--commit", sha])
            self.assertEqual(code, 2, stdout.getvalue())
            self.assertIn("INCOMPLETE ", stdout.getvalue())

    def test_manifest_blob_caller_translates_eof_to_incomplete(self):
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.object(blob_types, "GitBatchReader", return_value=_EOFReader()):
                git = blob_types.Git(Path(td))
                with self.assertRaises(blob_types.Incomplete):
                    git._batch_check_query("deadbeef")
                with self.assertRaises(blob_types.Incomplete):
                    git._batch_read_blob("deadbeef:path")

    def test_prompt_trace_cli_translates_eof_to_exit_two(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            init_repo(root, {"README.md": "fixture\n"})
            stderr = io.StringIO()
            with mock.patch("prompt_commit_trace_git.GitBatchReader", return_value=_EOFReader()):
                with contextlib.redirect_stderr(stderr):
                    code = prompt_checker.main([
                        "--root", str(root), "--commit", "HEAD", "--base", "HEAD", "--audit-only"
                    ])
            self.assertEqual(code, 2, stderr.getvalue())
            self.assertIn("INCOMPLETE:", stderr.getvalue())

    def test_invalid_batch_environment_is_incomplete_exit_two(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            sha = init_repo(root, {"README.md": "fixture\n"})
            for name, value in (("GIT_BATCH_READ_TIMEOUT_SECONDS", "not-a-number"), ("GIT_BATCH_CLOSE_GRACE_SECONDS", "11")):
                with self.subTest(variable=name):
                    stderr = io.StringIO()
                    with mock.patch.dict("os.environ", {name: value}):
                        with contextlib.redirect_stderr(stderr):
                            code = blob_checker.main(["--root", str(root), "--commit", sha])
                    self.assertEqual(code, 2, stderr.getvalue())
                    self.assertIn("INCOMPLETE:", stderr.getvalue())
                    self.assertIn(name, stderr.getvalue())


if __name__ == "__main__":
    unittest.main(verbosity=2)
