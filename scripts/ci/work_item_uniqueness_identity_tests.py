"""Split test module for scripts/ci/test_work_item_uniqueness.py."""
from __future__ import annotations

import contextlib
import io
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
import unittest
import unittest.mock
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import check_work_item_uniqueness as checker  # noqa: E402
from check_work_item_uniqueness import a_claim_authorises  # noqa: E402
from work_item_uniqueness_test_fixtures import (  # noqa: E402
    FIRST_PARENT_WINDOW,
    ITEM,
    LEDGER,
    LEGACY,
    OLD_RULE_FALSE_POSITIVE_IDS,
    OTHER_ITEM,
    OTHER_RECORD,
    RECORD,
    REPO,
    REPOSITORY,
    SCRIPT,
    WORKFLOW,
    WorkItemUniquenessTests as _WorkItemUniquenessTestBase,
    allocated_projection,
    check_with_authority,
    claimed_record,
    commit_file,
    delete_path,
    git,
    init_repo,
    invoke,
    ledger,
    record,
    run_checker,
)

class WorkItemUniquenessTests(_WorkItemUniquenessTestBase):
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


class SharedIdHistoryRegression(unittest.TestCase):
    """Old rule versus new rule on the pinned first-parent window of main.

    The old rule counted a modified or deleted path under a shared id as a
    competing declaration. The new rule must pass those commits and must still
    reject a candidate tree that declares one id twice.
    """

    @classmethod
    def setUpClass(cls):
        missing = [
            sha
            for head, base in FIRST_PARENT_WINDOW
            for sha in (head, base)
            if subprocess.run(
                ["git", "cat-file", "-e", f"{sha}^{{commit}}"],
                cwd=REPO,
                capture_output=True,
            ).returncode
        ]
        if missing:
            raise RuntimeError(
                "the pinned regression window is not present in this clone "
                f"(missing {missing[0]}); CI must fetch full history with "
                "fetch-depth: 0 rather than skip this regression"
            )

        cls.rows = []

        with ThreadPoolExecutor(max_workers=4) as executor:
            futures = [
                (
                    head,
                    base,
                    executor.submit(run_checker, LEGACY, REPO, base, head, echo=False),
                    executor.submit(run_checker, SCRIPT, REPO, base, head, echo=False),
                )
                for head, base in FIRST_PARENT_WINDOW
            ]
            cls.rows = [
                (head, base, old_future.result(), new_future.result())
                for head, base, old_future, new_future in futures
            ]

        print("\ncommit     base       verdict_old  verdict_new  triggering_ids")
        for head, base, old, new in cls.rows:
            ids = [
                line.split(": ", 1)[1].split(" ", 1)[0]
                for line in old.stdout.splitlines()
                if line.startswith("VIOLATION: ")
            ]
            print(
                f"{head[:9]}  {base[:9]}  "
                f"{'VIOLATION' if old.returncode == 1 else 'PASS':<12}"
                f"{'VIOLATION' if new.returncode == 1 else 'PASS':<12}"
                f"{len(ids)} id(s)"
            )
            for work_item_id in ids:
                print(f"    {work_item_id}")

        cls.old_red = {
            head: old
            for head, _, old, _ in cls.rows
            if old.returncode != 0
        }
        cls.new_red = {
            head: new
            for head, _, _, new in cls.rows
            if new.returncode != 0
        }

        print(
            f"[regression] rows={len(cls.rows)} "
            f"old_red={len(cls.old_red)} old_pass={len(cls.rows) - len(cls.old_red)} "
            f"new_red={len(cls.new_red)} new_pass={len(cls.rows) - len(cls.new_red)}"
        )

    def test_old_rule_rejected_exactly_the_pinned_commits(self):
        self.assertEqual(
            set(self.old_red),
            set(OLD_RULE_FALSE_POSITIVE_IDS),
            "the old rule's verdicts on this window changed; re-measure before "
            "trusting the comparison",
        )

    def test_old_rule_false_positives_are_shared_id_changes(self):
        for head, output in self.old_red.items():
            self.assertEqual(
                output.returncode,
                1,
                f"{head}: expected the old rule to reject",
            )
            self.assertIn(
                "modifies or deletes a record the target branch already owns",
                output.stdout,
                f"{head}: expected a shared-id M/D verdict",
            )

    def test_new_rule_passes_every_commit_in_the_window(self):
        self.assertEqual(
            self.new_red,
            {},
            "the new rule rejected a commit: "
            + "; ".join(
                f"{head}: {output.stdout.strip()}"
                for head, output in self.new_red.items()
            ),
        )

    def test_new_rule_reports_no_duplicate_declarations(self):
        for head, _, _, new in self.rows:
            self.assertIn("duplicate_declarations=0", new.stdout)
        self.assertNotIn(
            "VIOLATION",
            "".join(new.stdout for _, _, _, new in self.rows),
        )


