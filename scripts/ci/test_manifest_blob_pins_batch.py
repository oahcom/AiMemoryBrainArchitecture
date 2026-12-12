#!/usr/bin/env python3
"""Tests for batched git cat-file --batch manifest blob pin lookups."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))

import check_manifest_blob_pins as checker


class BatchManifestBlobFetchTests(unittest.TestCase):
    def test_manifest_blobs_for_revisions_batches_present_and_missing_in_single_cat_file_call(self):
        with tempfile.TemporaryDirectory() as tempdir:
            root = Path(tempdir)

            def run_git(*args):
                subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)

            run_git("init", "-q")
            run_git("config", "user.email", "test@example.com")
            run_git("config", "user.name", "Test")
            m1 = root / "14-ai-development/work-items/AID-2027-001/manifest.yaml"
            m2 = root / "14-ai-development/work-items/AID-2027-002/manifest.yaml"
            m1.parent.mkdir(parents=True, exist_ok=True)
            m1.write_text("id: AID-2027-001\nversion: 1\n", encoding="utf-8")
            run_git("add", ".")
            run_git("commit", "-q", "-m", "c1")
            c1 = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()

            m1.write_text("id: AID-2027-001\nversion: 2\n", encoding="utf-8")
            m2.parent.mkdir(parents=True, exist_ok=True)
            m2.write_text("id: AID-2027-002\nversion: 1\n", encoding="utf-8")
            run_git("add", ".")
            run_git("commit", "-q", "-m", "c2")
            c2 = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()

            git = checker.Git(root)
            cat_file_calls = 0
            real_run = subprocess.run

            def counting_run(cmd, *args, **kwargs):
                nonlocal cat_file_calls
                if isinstance(cmd, list) and len(cmd) >= 3 and cmd[:3] == ["git", "cat-file", "--batch"]:
                    cat_file_calls += 1
                return real_run(cmd, *args, **kwargs)

            paths = [
                "14-ai-development/work-items/AID-2027-001/manifest.yaml",
                "14-ai-development/work-items/AID-2027-002/manifest.yaml",
            ]
            with patch.object(checker.subprocess, "run", side_effect=counting_run):
                blobs = git.manifest_blobs_for_revisions(c1, c2, paths)

            self.assertEqual(cat_file_calls, 1)
            self.assertEqual(blobs[(c1, paths[0])], b"id: AID-2027-001\nversion: 1\n")
            self.assertEqual(blobs[(c2, paths[0])], b"id: AID-2027-001\nversion: 2\n")
            self.assertIsNone(blobs[(c1, paths[1])])
            self.assertEqual(blobs[(c2, paths[1])], b"id: AID-2027-002\nversion: 1\n")

    def test_manifest_blobs_for_revisions_fails_closed_on_non_blob_or_malformed_batch_output(self):
        with tempfile.TemporaryDirectory() as tempdir:
            root = Path(tempdir)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=root, check=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=root, check=True)
            (root / "a.txt").write_text("hi\n", encoding="utf-8")
            subprocess.run(["git", "add", "."], cwd=root, check=True)
            subprocess.run(["git", "commit", "-q", "-m", "c1"], cwd=root, check=True)
            c1 = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()

            git = checker.Git(root)
            bad_outputs = [
                b"0" * 40 + b" tree 2\nhi\n" + b"0" * 40 + b" blob 2\nhi\n",
                b"0" * 40 + b" blob 10\nshort\n",
                b"not-a-valid-header\n",
            ]
            for stdout in bad_outputs:
                fake = subprocess.CompletedProcess(["git", "cat-file", "--batch"], 0, stdout=stdout, stderr=b"")
                with patch.object(checker.subprocess, "run", return_value=fake):
                    with patch.object(git, "resolve_commit", return_value=c1):
                        with self.assertRaises(checker.Incomplete):
                            git.manifest_blobs_for_revisions(c1, c1, ["a.txt"])


class FailClosedBatchBlobTests(unittest.TestCase):
    def test_mismatched_missing_header_raises_incomplete(self) -> None:
        git = checker.Git(Path("."))
        with mock.patch.object(
            git,
            "resolve_commit",
            side_effect=lambda rev, _ctx="": "a" * 40 if rev == "p" else "b" * 40,
        ):
            fake_proc = subprocess.CompletedProcess(
                args=["git", "cat-file", "--batch"],
                returncode=0,
                stdout=b"unrelated-spec missing\n" + ("b" * 40 + ":x/manifest.yaml missing\n").encode("utf-8"),
                stderr=b"",
            )
            with mock.patch("subprocess.run", return_value=fake_proc):
                with self.assertRaises(checker.Incomplete):
                    git.manifest_blobs_for_revisions("p", "c", ["x/manifest.yaml"])

    def test_missing_after_blob_raises_incomplete_fail_closed(self) -> None:
        fake_git = mock.Mock()
        fake_git.first_parent_commits.return_value = ["b" * 40]
        fake_git.changed_manifest_paths.return_value = [
            "14-ai-development/work-items/AID-2026-001/manifest.yaml"
        ]
        fake_git.manifest_blobs_for_revisions.return_value = {
            ("a" * 40, "14-ai-development/work-items/AID-2026-001/manifest.yaml"): b"work_item_id: AID-2026-001\n",
            ("b" * 40, "14-ai-development/work-items/AID-2026-001/manifest.yaml"): None,
        }
        with self.assertRaises(checker.Incomplete):
            checker.verify_unledgered_history(
                fake_git,
                "a" * 40,
                "b" * 40,
                [],
                set(),
            )


    def test_has_path_uses_ls_tree_and_fails_closed_on_tree_error(self) -> None:
        with tempfile.TemporaryDirectory() as tempdir:
            root = Path(tempdir)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=root, check=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=root, check=True)
            m = root / "14-ai-development/work-items/AID-2027-001/manifest.yaml"
            m.parent.mkdir(parents=True, exist_ok=True)
            m.write_text("work_item_id: AID-2027-001\n", encoding="utf-8")
            subprocess.run(["git", "add", "."], cwd=root, check=True)
            subprocess.run(["git", "commit", "-q", "-m", "c1"], cwd=root, check=True)
            c1 = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()

            git = checker.Git(root)
            rel = "14-ai-development/work-items/AID-2027-001/manifest.yaml"
            self.assertTrue(git.has_path(c1, rel))
            self.assertFalse(git.has_path(c1, "14-ai-development/work-items/AID-2027-999/manifest.yaml"))

            # Simulate corrupt/unreadable git ls-tree error -> fail-closed Incomplete
            failed_proc = subprocess.CompletedProcess(["git", "ls-tree"], 128, stdout=b"", stderr=b"fatal: bad tree object")
            with patch.object(checker.subprocess, "run", return_value=failed_proc):
                with patch.object(git, "resolve_commit", return_value=c1):
                    with self.assertRaises(checker.Incomplete):
                        git.has_path(c1, rel)

    def test_batch_missing_header_for_existing_tree_path_raises_incomplete_fail_closed(self) -> None:
        git = checker.Git(Path("."))
        rel = "14-ai-development/work-items/AID-2027-001/manifest.yaml"
        p_sha, c_sha = "a" * 40, "b" * 40
        stdout = (
            f"{p_sha}:{rel} missing\n"
            f"{c_sha}:{rel} missing\n"
        ).encode("utf-8")
        fake_proc = subprocess.CompletedProcess(["git", "cat-file", "--batch"], 0, stdout=stdout, stderr=b"")
        with mock.patch.object(
            git,
            "resolve_commit",
            side_effect=lambda rev, _ctx="": p_sha if rev == "p" else c_sha,
        ):
            with mock.patch.object(git, "has_path", return_value=True):
                with mock.patch("subprocess.run", return_value=fake_proc):
                    with self.assertRaisesRegex(checker.Incomplete, "exists in tree but blob is missing"):
                        git.manifest_blobs_for_revisions("p", "c", [rel])

    def test_iter_changed_manifest_pin_maps_fails_closed_when_parent_blob_unreadable(self) -> None:
        fake_git = mock.Mock()
        rel = "14-ai-development/work-items/AID-2027-001/manifest.yaml"
        fake_git.first_parent_commits.return_value = ["b" * 40]
        fake_git.changed_manifest_paths.return_value = [rel]
        fake_git.manifest_blobs_for_revisions.return_value = {
            ("a" * 40, rel): None,
            ("b" * 40, rel): b"work_item_id: AID-2027-001\n",
        }
        fake_git.has_path.return_value = True
        with self.assertRaisesRegex(checker.Incomplete, "missing parent manifest blob"):
            checker.verify_unledgered_history(fake_git, "a" * 40, "b" * 40, [], set())

if __name__ == "__main__":
    unittest.main(verbosity=2)
