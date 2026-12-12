"""Split test module for scripts/ci/test_work_item_uniqueness.py."""
from __future__ import annotations

import contextlib
import io
import os
import subprocess
import sys
import tempfile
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

class OrphanClaimRefBaselineTests(unittest.TestCase):
    """A claim ref that never carried a record is exempt only when pinned."""

    def read_records(
        self, repo: Path, sha: str, baseline: str
    ) -> tuple[dict, list[str]]:
        path = repo / checker.ORPHAN_BASELINE
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(baseline, encoding="utf-8")
        previous = Path.cwd()
        os.chdir(repo)
        try:
            return checker.read_aid_claim_records({"AID-2026-279": sha})
        finally:
            os.chdir(previous)

    def orphan_tip(self, repo: Path) -> str:
        sha = commit_file(repo, "marker.txt", "orphan\n", "orphan tip")
        git(repo, "update-ref", "refs/heads/aid-claims/AID-2026-279", sha)
        return sha

    def test_registered_orphan_ref_is_skipped(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            sha = self.orphan_tip(repo)
            records, problems = self.read_records(
                repo, sha, f"AID-2026-279 {sha}\n"
            )
            self.assertEqual(problems, [])
            self.assertEqual(records, {})

    def test_unregistered_orphan_ref_is_still_invalid(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            sha = self.orphan_tip(repo)
            records, problems = self.read_records(repo, sha, "")
            self.assertEqual(records, {})
            self.assertTrue(
                any("exactly one of records/" in p for p in problems), problems
            )

    def test_orphan_exemption_pinned_to_the_wrong_tip_is_invalid(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            sha = self.orphan_tip(repo)
            records, problems = self.read_records(
                repo, sha, f"AID-2026-279 {'0' * 40}\n"
            )
            self.assertEqual(records, {})
            self.assertTrue(
                any("exactly one of records/" in p for p in problems), problems
            )

    def test_aid_2027_1054_exact_sha_pin_passes_and_wrong_sha_fails_closed(self):
        pinned_sha = "6981b9e68e08f44008cd4b823d2a2f4e0d14cde4"
        baseline = f"AID-2027-1054 {pinned_sha}\n"
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            real_sha = commit_file(repo, "marker.txt", "orphan-1054\n", "orphan 1054")
            git(repo, "update-ref", "refs/heads/aid-claims/AID-2027-1054", real_sha)
            path = repo / checker.ORPHAN_BASELINE
            path.parent.mkdir(parents=True, exist_ok=True)
            previous = Path.cwd()
            os.chdir(repo)
            try:
                # Exact tip SHA pin passes cleanly.
                path.write_text(f"AID-2027-1054 {real_sha}\n", encoding="utf-8")
                records, problems = checker.read_aid_claim_records(
                    {"AID-2027-1054": real_sha}
                )
                self.assertEqual(problems, [])
                self.assertEqual(records, {})

                # Any different tip SHA still fails closed with CLAIM_INVALID.
                path.write_text(baseline, encoding="utf-8")
                self.assertNotEqual(real_sha, pinned_sha)
                records_bad, problems_bad = checker.read_aid_claim_records(
                    {"AID-2027-1054": real_sha}
                )
                self.assertEqual(records_bad, {})
                self.assertTrue(
                    any(
                        "CLAIM_INVALID AID-2027-1054" in p
                        and "exactly one of records/" in p
                        for p in problems_bad
                    ),
                    problems_bad,
                )
            finally:
                os.chdir(previous)



    def test_aid_2027_1066_exact_sha_pin_passes_and_wrong_sha_fails_closed(self):
        pinned_sha = "c72d25639571977d978ce85e9683b10e2ee5b4bd"
        baseline = f"AID-2027-1066 {pinned_sha}\n"
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            real_sha = commit_file(repo, "marker.txt", "orphan-1066\n", "orphan 1066")
            git(repo, "update-ref", "refs/heads/aid-claims/AID-2027-1066", real_sha)
            path = repo / checker.ORPHAN_BASELINE
            path.parent.mkdir(parents=True, exist_ok=True)
            previous = Path.cwd()
            os.chdir(repo)
            try:
                path.write_text(f"AID-2027-1066 {real_sha}\n", encoding="utf-8")
                records, problems = checker.read_aid_claim_records(
                    {"AID-2027-1066": real_sha}
                )
                self.assertEqual(problems, [])
                self.assertEqual(records, {})

                path.write_text(baseline, encoding="utf-8")
                self.assertNotEqual(real_sha, pinned_sha)
                records_bad, problems_bad = checker.read_aid_claim_records(
                    {"AID-2027-1066": real_sha}
                )
                self.assertEqual(records_bad, {})
                self.assertTrue(
                    any(
                        "CLAIM_INVALID AID-2027-1066" in p
                        and "exactly one of records/" in p
                        for p in problems_bad
                    ),
                    problems_bad,
                )
            finally:
                os.chdir(previous)


    def test_production_orphan_baseline_pins_aid_2027_1054_and_1066(self):
        baseline_path = (
            Path(__file__).resolve().parent / "baselines" / "aid-claim-orphan-refs.txt"
        )
        entries = {}
        for raw_line in baseline_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split()
            self.assertEqual(len(parts), 2, f"Malformed baseline entry: {raw_line!r}")
            entries[parts[0]] = parts[1]
        self.assertEqual(
            entries.get("AID-2027-1054"),
            "6981b9e68e08f44008cd4b823d2a2f4e0d14cde4",
        )
        self.assertEqual(
            entries.get("AID-2027-1066"),
            "c72d25639571977d978ce85e9683b10e2ee5b4bd",
        )


class LegacyLowercaseClaimedBaselineTests(unittest.TestCase):
    """Legacy lowercase status: claimed is exempt only when exact SHA is pinned."""

    def read_records(
        self, repo: Path, work_item_id: str, sha: str, baseline: dict[str, str]
    ) -> tuple[dict, list[str]]:
        previous = Path.cwd()
        os.chdir(repo)
        try:
            with unittest.mock.patch.dict(
                checker.LEGACY_LOWERCASE_CLAIMED_BASELINE, baseline, clear=True
            ):
                return checker.read_aid_claim_records({work_item_id: sha})
        finally:
            os.chdir(previous)

    def lowercase_claimed_tip(self, repo: Path, work_item_id: str) -> str:
        record_path = f"scripts/ci/aid-claims/records/{work_item_id}.yaml"
        sha = commit_file(
            repo,
            record_path,
            f"work_item_id: {work_item_id}\nstatus: claimed\npull_request: 17\n",
            "legacy lowercase claimed tip",
        )
        git(repo, "update-ref", f"refs/heads/aid-claims/{work_item_id}", sha)
        return sha

    def test_pinned_lowercase_claimed_ref_is_normalized_and_accepted(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            work_item_id = "AID-2027-201"
            sha = self.lowercase_claimed_tip(repo, work_item_id)
            records, problems = self.read_records(
                repo, work_item_id, sha, {work_item_id: sha}
            )
            self.assertEqual(problems, [])
            self.assertEqual(records[work_item_id]["status"], "CLAIMED")

    def test_wrong_sha_for_lowercase_claimed_ref_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            work_item_id = "AID-2027-201"
            sha = self.lowercase_claimed_tip(repo, work_item_id)
            records, problems = self.read_records(
                repo, work_item_id, sha, {work_item_id: "0" * 40}
            )
            self.assertEqual(records, {})
            self.assertTrue(
                any("unknown status 'claimed'" in p for p in problems), problems
            )

    def test_unregistered_lowercase_claimed_ref_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            work_item_id = "AID-2026-279"
            sha = self.lowercase_claimed_tip(repo, work_item_id)
            records, problems = self.read_records(repo, work_item_id, sha, {})
            self.assertEqual(records, {})
            self.assertTrue(
                any("unknown status 'claimed'" in p for p in problems), problems
            )


    def test_pinned_aid_2027_902_lowercase_claimed_ref_is_accepted(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            work_item_id = "AID-2027-902"
            sha = self.lowercase_claimed_tip(repo, work_item_id)
            records, problems = self.read_records(
                repo, work_item_id, sha, {work_item_id: sha}
            )
            self.assertEqual(problems, [])
            self.assertEqual(records[work_item_id]["status"], "CLAIMED")

    def test_wrong_sha_for_aid_2027_902_lowercase_claimed_ref_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            work_item_id = "AID-2027-902"
            sha = self.lowercase_claimed_tip(repo, work_item_id)
            records, problems = self.read_records(
                repo, work_item_id, sha, {work_item_id: "1" * 40}
            )
            self.assertEqual(records, {})
            self.assertTrue(
                any("unknown status 'claimed'" in p for p in problems), problems
            )


