#!/usr/bin/env python3
"""Deterministic Git-history tests for the work-item uniqueness gate.

Run: python3 scripts/ci/test_work_item_uniqueness.py
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

_CI_DIR = str(Path(__file__).resolve().parent)
if _CI_DIR not in sys.path:
    sys.path.insert(0, _CI_DIR)

import check_work_item_uniqueness as checker
from work_item_uniqueness_test_helpers import (
    ITEM,
    LEDGER,
    OTHER_ITEM,
    OTHER_RECORD,
    RECORD,
    REPOSITORY,
    UniquenessAssertionsMixin,
    commit_file,
    delete_path,
    git,
    init_repo,
    invoke,
    ledger,
    record,
)


class WorkItemUniquenessTests(UniquenessAssertionsMixin, unittest.TestCase):

    def test_new_unoccupied_record_passes(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, base = init_repo(Path(temp))

            head = commit_file(
                repo,
                RECORD,
                record("AID-2026-279"),
                "new item",
            )

            result = invoke(repo, base, head)

            self.assertPass(result)
            self.assertIn("introduced=1", result.stdout)

    def test_additive_file_under_existing_record_passes(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))

            base = commit_file(
                repo,
                RECORD,
                record("AID-2026-279"),
                "existing",
            )

            head = commit_file(
                repo,
                f"{ITEM}/evidence.md",
                "additive\n",
                "add evidence",
            )

            result = invoke(repo, base, head)

            self.assertPass(result)
            self.assertIn("introduced=0", result.stdout)
            self.assertIn("shared=1", result.stdout)

    # The same record path, same id, content changed, is a legal modification.
    def test_same_path_modification_passes(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))

            base = commit_file(
                repo,
                RECORD,
                record("AID-2026-279", "before"),
                "existing",
            )

            head = commit_file(
                repo,
                RECORD,
                record("AID-2026-279", "after"),
                "retitle",
            )

            result = invoke(repo, base, head)

            self.assertPass(result)
            self.assertIn("introduced=0", result.stdout)
            self.assertIn("duplicate_declarations=0", result.stdout)

    # A deletion removes a declaration. It does not create one.
    def test_deletion_of_shared_record_passes(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))

            base = commit_file(
                repo,
                RECORD,
                record("AID-2026-279"),
                "existing",
            )

            head = delete_path(repo, RECORD, "remove record")

            result = invoke(repo, base, head)

            self.assertPass(result)
            self.assertIn("candidate_ids=0", result.stdout)
            self.assertIn("shared=0", result.stdout)

    # Legacy identity shapes are supported, and are read from content.
    def test_legacy_aid_field_is_read(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, base = init_repo(Path(temp))

            head = commit_file(
                repo,
                RECORD,
                "aid: AID-2026-279\ntitle: t\n",
                "legacy aid field",
            )

            result = invoke(repo, base, head)

            self.assertPass(result)
            self.assertIn("candidate_ids=1", result.stdout)

    def test_approved_nested_proposed_id_is_read(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, base = init_repo(Path(temp))

            head = commit_file(
                repo,
                RECORD,
                (
                    "record_type: STAGE_0_WORK_ITEM_REGISTRATION\n"
                    "work_item:\n"
                    "  proposed_id: AID-2026-279\n"
                    "  identifier_status: "
                    "coordinator_verified_unique_see_identifier_evidence\n"
                ),
                "approved nested identity",
            )

            result = invoke(repo, base, head)

            self.assertPass(result)
            self.assertIn("candidate_ids=1", result.stdout)
            self.assertIn("introduced=1", result.stdout)

    def test_nested_proposed_id_without_identifier_status_is_violation(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, base = init_repo(Path(temp))

            head = commit_file(
                repo,
                RECORD,
                (
                    "record_type: STAGE_0_WORK_ITEM_REGISTRATION\n"
                    "work_item:\n"
                    "  proposed_id: AID-2026-279\n"
                ),
                "nested identity without approval status",
            )

            result = invoke(repo, base, head)

            self.assertViolation(result)
            self.assertIn("WORK_ITEM_ID_MISSING", result.stdout)
            self.assertIn("work_item.proposed_id", result.stdout)
            self.assertIn("identifier_status is missing", result.stdout)
            self.assertNotIn("candidate_ids=1", result.stdout)

    def test_nested_proposed_id_with_wrong_identifier_status_is_violation(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, base = init_repo(Path(temp))

            head = commit_file(
                repo,
                RECORD,
                (
                    "record_type: STAGE_0_WORK_ITEM_REGISTRATION\n"
                    "work_item:\n"
                    "  proposed_id: AID-2026-279\n"
                    "  identifier_status: pending_review\n"
                ),
                "nested identity with unapproved status",
            )

            result = invoke(repo, base, head)

            self.assertViolation(result)
            self.assertIn("WORK_ITEM_ID_MISSING", result.stdout)
            self.assertIn("work_item.proposed_id", result.stdout)
            self.assertIn("identifier_status must equal", result.stdout)
            self.assertNotIn("candidate_ids=1", result.stdout)

    def test_top_level_identity_ignores_unapproved_nested_proposed_id(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, base = init_repo(Path(temp))

            head = commit_file(
                repo,
                RECORD,
                (
                    "work_item_id: AID-2026-279\n"
                    "record_type: STAGE_0_WORK_ITEM_REGISTRATION\n"
                    "work_item:\n"
                    "  proposed_id: AID-2026-280\n"
                    "  identifier_status: pending_review\n"
                ),
                "top-level identity with unapproved nested candidate",
            )

            result = invoke(repo, base, head)

            self.assertPass(result)
            self.assertIn("candidate_ids=1", result.stdout)
            self.assertIn("introduced=1", result.stdout)
            self.assertNotIn("WORK_ITEM_ID_MISSING", result.stdout)
            self.assertNotIn("WORK_ITEM_PATH_ID_MISMATCH", result.stdout)

    def test_flat_work_item_id_and_aid_remain_supported(self):
        cases = (
            (
                "work_item_id: AID-2026-279\n",
                "flat work_item_id",
            ),
            (
                "aid: AID-2026-279\n",
                "flat aid",
            ),
            (
                "work_item_id: AID-2026-279\n"
                "aid: AID-2026-279\n",
                "matching flat identity aliases",
            ),
        )

        for manifest, message in cases:
            with self.subTest(message=message):
                with tempfile.TemporaryDirectory() as temp:
                    repo, base = init_repo(Path(temp))

                    head = commit_file(
                        repo,
                        RECORD,
                        manifest,
                        message,
                    )

                    result = invoke(repo, base, head)

                    self.assertPass(result)
                    self.assertIn("candidate_ids=1", result.stdout)

    def test_duplicate_flat_identity_is_still_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, base = init_repo(Path(temp))

            head = commit_file(
                repo,
                RECORD,
                "work_item_id: AID-2026-279\n",
                "first declaration",
            )

            head = commit_file(
                repo,
                OTHER_RECORD,
                "aid: AID-2026-279\n",
                "second declaration",
            )

            result = invoke(repo, base, head)

            self.assertViolation(result)
            self.assertIn("DUPLICATE_WORK_ITEM_ID", result.stdout)
            self.assertIn("duplicate_declarations=1", result.stdout)
            self.assertIn(RECORD, result.stdout)
            self.assertIn(OTHER_RECORD, result.stdout)

    def test_fix_identifier_is_accepted(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, base = init_repo(Path(temp))

            head = commit_file(
                repo,
                "14-ai-development/work-items/FIX-2026-P1-T1/manifest.yaml",
                record("FIX-2026-P1-T1"),
                "fix record",
            )

            result = invoke(repo, base, head)

            self.assertPass(result)
            self.assertIn("candidate_ids=1", result.stdout)

    def test_record_without_identity_is_a_violation(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, base = init_repo(Path(temp))

            head = commit_file(
                repo,
                RECORD,
                "title: no identity here\n",
                "missing identity",
            )

            result = invoke(repo, base, head)

            self.assertViolation(result)
            self.assertIn("WORK_ITEM_ID_MISSING", result.stdout)

    def test_directory_identity_mismatch_is_a_violation(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, base = init_repo(Path(temp))

            head = commit_file(
                repo,
                RECORD,
                record("AID-2026-280"),
                "mislabelled directory",
            )

            result = invoke(repo, base, head)

            self.assertViolation(result)
            self.assertIn("WORK_ITEM_PATH_ID_MISMATCH", result.stdout)

    # Duplicate detection and path-identity detection are independent and are
    # both reported for one input.
    def test_duplicate_and_path_mismatch_are_both_reported(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, base = init_repo(Path(temp))

            head = commit_file(
                repo,
                RECORD,
                record("AID-2026-279"),
                "correct record",
            )
            head = commit_file(
                repo,
                OTHER_RECORD,
                record("AID-2026-279"),
                "second path, wrong directory",
            )

            result = invoke(repo, base, head)

            self.assertViolation(result)
            self.assertIn("DUPLICATE_WORK_ITEM_ID", result.stdout)
            self.assertIn("WORK_ITEM_PATH_ID_MISMATCH", result.stdout)

    # Positive case: two different work-item directories declaring one id.
    def test_two_work_item_directories_declaring_one_id_are_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, base = init_repo(Path(temp))

            head = commit_file(
                repo,
                RECORD,
                record("AID-2026-279"),
                "first directory",
            )
            head = commit_file(
                repo,
                OTHER_RECORD,
                record("AID-2026-279"),
                "second directory, same id",
            )

            result = invoke(repo, base, head)

            self.assertViolation(result)
            self.assertIn("duplicate_declarations=1", result.stdout)

    # Positive case: the id is already owned by the base tip and the candidate
    # adds a second record path for it. The evaluated tree is the merge
    # candidate the workflow checks, so it contains both records.
    def test_merge_candidate_with_two_paths_for_one_id_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))

            base = commit_file(
                repo,
                RECORD,
                record("AID-2026-279"),
                "target owns the id",
            )

            git(repo, "checkout", "-b", "topic")
            commit_file(
                repo,
                OTHER_RECORD,
                record("AID-2026-279"),
                "candidate re-declares it elsewhere",
            )

            git(repo, "checkout", "-")
            git(repo, "merge", "--no-ff", "topic", "-m", "merge candidate")

            candidate = git(repo, "rev-parse", "HEAD")

            result = invoke(repo, base, candidate)

            self.assertViolation(result)
            self.assertIn("duplicate_declarations=1", result.stdout)
            self.assertIn(RECORD, result.stdout)
            self.assertIn(OTHER_RECORD, result.stdout)

    def test_race_replay_rejects_second_candidate_on_fresh_base(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, old_base = init_repo(Path(temp))

            git(repo, "branch", "candidate-a", old_base)
            git(repo, "branch", "candidate-b", old_base)

            git(repo, "checkout", "candidate-a")
            head_a = commit_file(
                repo,
                RECORD,
                record("AID-2026-279"),
                "candidate A",
            )

            git(repo, "checkout", "candidate-b")
            commit_file(
                repo,
                OTHER_RECORD,
                record("AID-2026-279"),
                "candidate B",
            )

            first = invoke(repo, old_base, head_a)
            self.assertPass(first)

            git(repo, "checkout", "-b", "main-after-a", head_a)
            latest = git(repo, "rev-parse", "HEAD")

            git(repo, "merge", "--no-ff", "candidate-b", "-m", "merge candidate B")
            merged = git(repo, "rev-parse", "HEAD")

            fresh_second = invoke(repo, latest, merged)

            self.assertViolation(fresh_second)
            self.assertIn("duplicate_declarations=1", fresh_second.stdout)

    # Positive case: a blocking claim owned by another pull request.
    def test_id_claimed_by_another_pull_request_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))

            base = commit_file(
                repo,
                LEDGER,
                ledger(("AID-2026-279", "CLAIMED", 9999, REPOSITORY)),
                "ledger",
            )

            head = commit_file(
                repo,
                RECORD,
                record("AID-2026-279"),
                "candidate declares a claimed id",
            )

            result = invoke(repo, base, head)

            self.assertViolation(result)
            self.assertIn("is already CLAIMED in the claim ledger", result.stdout)

    # ABANDONED is a permanent tombstone, not a release: the id is never
    # reissued (DUAL-AUTHORITY Q1/Q5).
    def test_abandoned_claim_blocks_forever(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))

            base = commit_file(
                repo,
                LEDGER,
                ledger(("AID-2026-279", "ABANDONED", 9999, REPOSITORY)),
                "ledger",
            )

            head = commit_file(
                repo,
                RECORD,
                record("AID-2026-279"),
                "candidate",
            )

            result = invoke(repo, base, head)

            self.assertViolation(result)
            self.assertIn("ABANDONED", result.stdout)

    def test_own_claim_is_not_a_conflict(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))

            base = commit_file(
                repo,
                LEDGER,
                ledger(("AID-2026-279", "CLAIMED", 42, REPOSITORY)),
                "ledger",
            )

            head = commit_file(
                repo,
                RECORD,
                record("AID-2026-279"),
                "candidate",
            )

            result = invoke(
                repo,
                base,
                head,
                extra=["--pull-request", "42", "--repository", REPOSITORY],
            )

            self.assertPass(result)

    def test_same_pull_request_number_in_another_repository_is_not_exempt(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))

            base = commit_file(
                repo,
                LEDGER,
                ledger(("AID-2026-279", "CLAIMED", 42, REPOSITORY)),
                "ledger",
            )

            head = commit_file(
                repo,
                RECORD,
                record("AID-2026-279"),
                "candidate",
            )

            result = invoke(
                repo,
                base,
                head,
                extra=["--pull-request", "42", "--repository", "other/repo"],
            )

            self.assertViolation(result)


REPO = Path(__file__).resolve().parents[2]


class TestFacadeExportsAndImportHygiene(unittest.TestCase):
    def test_yaml_cache_facade_reflects_core_after_load_yaml(self):
        parsed = checker.load_yaml(b"work_item_id: AID-2026-279\n")
        self.assertEqual(parsed, {"work_item_id": "AID-2026-279"})
        self.assertIsNotNone(checker._YAML_MODULE)
        self.assertIsNotNone(checker._YAML_SAFE_LOADER)
        self.assertIs(checker._YAML_MODULE, checker._core._YAML_MODULE)
        self.assertIs(checker._YAML_SAFE_LOADER, checker._core._YAML_SAFE_LOADER)
        with self.assertRaises(AttributeError):
            _ = checker._NON_EXISTENT_FACADE_ATTR

    def test_package_import_does_not_pollute_sys_path(self):
        script_dir = str((REPO / "scripts" / "ci").resolve())
        code = (
            "import sys\n"
            f"script_dir = {script_dir!r}\n"
            "sys.path[:] = [p for p in sys.path if p != script_dir]\n"
            "before = list(sys.path)\n"
            "import scripts.ci.work_item_uniqueness_core as core\n"
            "import scripts.ci.work_item_claim_refs as refs\n"
            "import scripts.ci.check_work_item_uniqueness as facade\n"
            "assert sys.path == before, f'sys.path mutated: {sys.path!r} != {before!r}'\n"
            "assert script_dir not in sys.path, f'script_dir injected: {sys.path!r}'\n"
            "assert facade.load_yaml(b'a: 1') == {'a': 1}\n"
            "assert facade._YAML_MODULE is core._YAML_MODULE\n"
            "assert facade._YAML_SAFE_LOADER is core._YAML_SAFE_LOADER\n"
            "assert facade._YAML_MODULE is not None\n"
            "assert facade._YAML_SAFE_LOADER is not None\n"
        )
        env = dict(os.environ)
        env.pop("PYTHONPATH", None)
        result = subprocess.run(
            [sys.executable, "-c", code],
            cwd=str(REPO),
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(
            result.returncode,
            0,
            f"subprocess failed:\nstdout={result.stdout}\nstderr={result.stderr}",
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
