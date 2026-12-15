#!/usr/bin/env python3
"""Regression tests for merge-base manifest ownership diffing (PR #4042)."""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from test_work_item_uniqueness_baselines import TouchedManifestOwnershipTests
from work_item_uniqueness_test_helpers import (
    RECORD,
    check_with_authority,
    claimed_record,
    commit_file,
    delete_path,
    git,
    init_repo,
    record,
)


class MergeBaseManifestOwnershipTests(unittest.TestCase):
    """Merge-base ownership diffing and concurrent-addition collision checks."""

    def make_existing(self, repo: Path) -> tuple[str, str]:
        return TouchedManifestOwnershipTests.make_existing(self, repo)

    def test_manifest_added_on_base_after_merge_base_is_not_flagged_as_deletion(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            merge_base, _ = self.make_existing(repo)
            git(repo, "checkout", "-b", "lagging-pr", merge_base)
            head = commit_file(repo, "README.md", "lagging pr change\n", "pr change")
            git(repo, "checkout", "-b", "advanced-base", merge_base)
            other_id = "AID-2027-999"
            other_path = f"14-ai-development/work-items/{other_id}/manifest.yaml"
            base = commit_file(repo, other_path, record(other_id), "merged other PR")
            result, output = check_with_authority(
                repo, base, head,
                a_records={other_id: claimed_record(other_id, 7)},
                a_claims={other_id: "c" * 40},
            )
            self.assertEqual(result, 0, output)
            self.assertNotIn("WORK_ITEM_MANIFEST_NOT_OWNED", output)

    def test_genuine_deletion_relative_to_merge_base_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            merge_base, work_item_id = self.make_existing(repo)
            git(repo, "checkout", "-b", "lagging-pr", merge_base)
            head = delete_path(repo, RECORD, "unauthorized delete")
            git(repo, "checkout", "-b", "advanced-base", merge_base)
            other_id = "AID-2027-999"
            other_path = f"14-ai-development/work-items/{other_id}/manifest.yaml"
            base = commit_file(repo, other_path, record(other_id), "merged other PR")
            result, output = check_with_authority(
                repo, base, head,
                a_records={
                    work_item_id: claimed_record(work_item_id, 7),
                    other_id: claimed_record(other_id, 8),
                },
                a_claims={work_item_id: "a" * 40, other_id: "c" * 40},
            )
            self.assertEqual(result, 1, output)
            self.assertIn("WORK_ITEM_MANIFEST_NOT_OWNED", output)
            self.assertIn(work_item_id, output)
            self.assertIn("action=D", output)
            self.assertNotIn(other_id, output)

    def test_genuine_unauthorized_modification_relative_to_merge_base_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            merge_base, work_item_id = self.make_existing(repo)
            git(repo, "checkout", "-b", "lagging-pr", merge_base)
            head = commit_file(repo, RECORD, record(work_item_id, "tampered"), "unauthorized modify")
            git(repo, "checkout", "-b", "advanced-base", merge_base)
            other_id = "AID-2027-999"
            other_path = f"14-ai-development/work-items/{other_id}/manifest.yaml"
            base = commit_file(repo, other_path, record(other_id), "merged other PR")
            result, output = check_with_authority(
                repo, base, head,
                a_records={
                    work_item_id: claimed_record(work_item_id, 7),
                    other_id: claimed_record(other_id, 8),
                },
                a_claims={work_item_id: "a" * 40, other_id: "c" * 40},
            )
            self.assertEqual(result, 1, output)
            self.assertIn("WORK_ITEM_MANIFEST_NOT_OWNED", output)
            self.assertIn(work_item_id, output)
            self.assertIn("action=M", output)
            self.assertNotIn(other_id, output)

    def test_unresolvable_merge_base_fails_closed(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            base, _ = self.make_existing(repo)
            git(repo, "checkout", "--orphan", "unrelated-history")
            git(repo, "rm", "-rf", ".")
            head = commit_file(repo, "README.md", "orphan\n", "orphan commit")
            result, output = check_with_authority(repo, base, head)
            self.assertEqual(result, 2, output)
            self.assertIn("INCOMPLETE", output)
            self.assertIn("merge-base", output)

    def test_concurrent_addition_of_base_merged_manifest_by_non_owner_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            merge_base, _ = self.make_existing(repo)
            other_id = "AID-2027-999"
            other_path = f"14-ai-development/work-items/{other_id}/manifest.yaml"
            git(repo, "checkout", "-b", "lagging-pr", merge_base)
            head = commit_file(
                repo, other_path, record(other_id, "lagging pr collision"), "add colliding manifest"
            )
            git(repo, "checkout", "-b", "advanced-base", merge_base)
            base = commit_file(repo, other_path, record(other_id), "merged owner PR")
            result, output = check_with_authority(
                repo, base, head,
                a_records={other_id: claimed_record(other_id, 7)},
                a_claims={other_id: "c" * 40},
            )
            self.assertEqual(result, 1, output)
            self.assertIn("WORK_ITEM_MANIFEST_NOT_OWNED", output)
            self.assertIn(other_id, output)
            self.assertIn("action=A", output)

    def test_concurrent_addition_of_base_merged_manifest_by_owner_is_allowed(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            merge_base, _ = self.make_existing(repo)
            other_id = "AID-2027-999"
            other_path = f"14-ai-development/work-items/{other_id}/manifest.yaml"
            git(repo, "checkout", "-b", "lagging-pr", merge_base)
            head = commit_file(repo, other_path, record(other_id, "owner update"), "add owned manifest")
            git(repo, "checkout", "-b", "advanced-base", merge_base)
            base = commit_file(repo, other_path, record(other_id), "base manifest")
            result, output = check_with_authority(
                repo, base, head,
                a_records={other_id: claimed_record(other_id, 42)},
                a_claims={other_id: "c" * 40},
            )
            self.assertEqual(result, 0, output)
            self.assertNotIn("WORK_ITEM_MANIFEST_NOT_OWNED", output)


    def test_crisscross_multiple_merge_bases_fails_closed(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            root_sha = git(repo, "rev-parse", "HEAD")
            other_id = "AID-2027-998"
            other_path = f"14-ai-development/work-items/{other_id}/manifest.yaml"

            # Branch A adds a manifest; Branch B modifies an unrelated file.
            git(repo, "checkout", "-b", "branch-a", root_sha)
            a1 = commit_file(repo, other_path, record(other_id), "add manifest on a")
            git(repo, "checkout", "-b", "branch-b", root_sha)
            b1 = commit_file(repo, "README.md", "branch-b\n", "edit readme on b")

            # Criss-cross merges: base merges B into A; head merges A into B and deletes manifest.
            git(repo, "checkout", "-b", "cc-base", a1)
            git(repo, "merge", "--no-ff", "-m", "merge b into a", b1)
            base = git(repo, "rev-parse", "HEAD")

            git(repo, "checkout", "-b", "cc-head", b1)
            git(repo, "merge", "--no-ff", "-m", "merge a into b", a1)
            (repo / other_path).unlink()
            git(repo, "add", "-A")
            git(repo, "commit", "-m", "delete manifest on head")
            head = git(repo, "rev-parse", "HEAD")

            mbs = git(repo, "merge-base", "--all", base, head).splitlines()
            self.assertGreater(len(mbs), 1)

            result, output = check_with_authority(
                repo, base, head,
                a_records={other_id: claimed_record(other_id, 7)},
                a_claims={other_id: "c" * 40},
            )
            self.assertEqual(result, 2, output)
            self.assertIn("INCOMPLETE", output)
            self.assertIn("merge-base", output)

    def test_lagging_pr_delete_or_modify_after_base_yaml_to_yml_rename_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            merge_base, work_item_id = self.make_existing(repo)

            git(repo, "checkout", "-b", "lagging-pr-delete", merge_base)
            head_delete = delete_path(repo, RECORD, "unauthorized delete of old manifest.yaml")

            git(repo, "checkout", "-b", "lagging-pr-modify", merge_base)
            head_modify = commit_file(
                repo, RECORD, record(work_item_id, "tampered"), "unauthorized modify of old manifest.yaml"
            )

            git(repo, "checkout", "-b", "advanced-base", merge_base)
            renamed_path = f"14-ai-development/work-items/{work_item_id}/manifest.yml"
            git(repo, "mv", RECORD, renamed_path)
            git(repo, "commit", "-m", "rename manifest.yaml to manifest.yml on base")
            base = git(repo, "rev-parse", "HEAD")

            for action, head in (("action=D", head_delete), ("action=M", head_modify)):
                result, output = check_with_authority(
                    repo, base, head,
                    a_records={work_item_id: claimed_record(work_item_id, 7)},
                    a_claims={work_item_id: "a" * 40},
                )
                self.assertEqual(result, 1, output)
                self.assertIn("WORK_ITEM_MANIFEST_NOT_OWNED", output)
                self.assertIn(work_item_id, output)
                self.assertIn(action, output)

if __name__ == "__main__":
    unittest.main()
