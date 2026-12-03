#!/usr/bin/env python3
"""Focused tests for event-base selection and first-baseline bootstrap."""
from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path

import check_approved_status_provenance as checker


def git(root: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=root, check=True, capture_output=True, text=True,
    ).stdout.strip()


class EventBaseResolutionTests(unittest.TestCase):
    def test_pull_request_uses_only_pr_base(self):
        sha = "1" * 40
        self.assertEqual(checker.resolve_baseline_base(
            "pull_request", pr_base_sha=sha,
            merge_group_base_sha="2" * 40, push_before="3" * 40,
        ), sha)

    def test_merge_group_uses_only_merge_group_base(self):
        sha = "2" * 40
        self.assertEqual(checker.resolve_baseline_base(
            "merge_group", pr_base_sha="1" * 40,
            merge_group_base_sha=sha, push_before="3" * 40,
        ), sha)

    def test_push_uses_only_before_sha(self):
        sha = "3" * 40
        self.assertEqual(checker.resolve_baseline_base(
            "push", pr_base_sha="1" * 40,
            merge_group_base_sha="2" * 40, push_before=sha,
        ), sha)

    def test_missing_selected_event_sha_does_not_fall_back(self):
        with self.assertRaises(checker.IncompleteError):
            checker.resolve_baseline_base(
                "pull_request", merge_group_base_sha="2" * 40,
                push_before="3" * 40,
            )

    def test_zero_and_unsupported_event_are_incomplete(self):
        with self.assertRaises(checker.IncompleteError):
            checker.resolve_baseline_base("push", push_before="0" * 40)
        with self.assertRaises(checker.IncompleteError):
            checker.resolve_baseline_base("workflow_dispatch", push_before="3" * 40)


class BaselineBootstrapTests(unittest.TestCase):
    def make_repo(self, root: Path) -> str:
        git(root, "init", "-q")
        git(root, "config", "user.email", "test@example.invalid")
        git(root, "config", "user.name", "Test")
        (root / "README.md").write_text("base\n", encoding="utf-8")
        git(root, "add", "README.md")
        git(root, "commit", "-qm", "base without provenance baseline")
        return git(root, "rev-parse", "HEAD")

    def test_missing_baseline_in_valid_base_is_empty_for_first_introduction(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            base = self.make_repo(root)
            self.assertEqual(
                checker.base_baseline(root, base, checker.DEFAULT_BASELINE), None,
            )
            digest = "a" * 64
            expected = {"doc.md": (digest, "2026-12-03")}
            self.assertEqual(
                checker.bootstrap_baseline_problems(expected, {"doc.md": digest}), [],
            )
            self.assertEqual(
                checker.bootstrap_baseline_problems(
                    {**expected, "future.md": ("b" * 64, "2026-12-03")},
                    {"doc.md": digest},
                ),
                [("future.md", "bootstrap entry is not an exact current finding")],
            )

    def test_existing_base_baseline_is_read_and_invalid_ref_is_not_bootstrap(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            base = self.make_repo(root)
            baseline = root / checker.DEFAULT_BASELINE
            baseline.parent.mkdir(parents=True)
            baseline.write_text("doc.md\t" + "a" * 64 + "\t2026-12-03\n", encoding="utf-8")
            git(root, "add", checker.DEFAULT_BASELINE)
            git(root, "commit", "-qm", "add baseline")
            head = git(root, "rev-parse", "HEAD")
            self.assertEqual(
                checker.base_baseline(root, head, checker.DEFAULT_BASELINE),
                {"doc.md": ("a" * 64, "2026-12-03")},
            )
            with self.assertRaises(checker.IncompleteError):
                checker.base_baseline(root, "f" * 40, checker.DEFAULT_BASELINE)


if __name__ == "__main__":
    unittest.main()
