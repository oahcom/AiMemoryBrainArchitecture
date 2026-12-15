#!/usr/bin/env python3
"""Manifest ownership, baseline exemptions, and schema-version tests for work-item uniqueness.

Run: python3 scripts/ci/test_work_item_uniqueness_baselines.py
"""
from __future__ import annotations

import contextlib
import io
import os
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

_CI_DIR = str(Path(__file__).resolve().parent)
if _CI_DIR not in sys.path:
    sys.path.insert(0, _CI_DIR)

import check_work_item_uniqueness as checker
from check_work_item_uniqueness import a_claim_authorises
from work_item_uniqueness_test_helpers import (
    OTHER_RECORD,
    RECORD,
    REPOSITORY,
    WORKFLOW,
    allocated_projection,
    check_with_authority,
    claimed_record,
    commit_file,
    delete_path,
    git,
    init_repo,
    record,
)


class TouchedManifestOwnershipTests(unittest.TestCase):
    """Ownership is required only for touched existing manifests in PR mode."""

    def make_existing(self, repo: Path) -> tuple[str, str]:
        base = commit_file(
            repo, RECORD, record("AID-2026-279"), "existing manifest",
        )
        return base, "AID-2026-279"

    def test_non_owner_pr_cannot_modify_shared_manifest(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            base, work_item_id = self.make_existing(repo)
            head = commit_file(
                repo, RECORD, record(work_item_id, "changed"), "modify",
            )
            result, output = check_with_authority(
                repo, base, head,
                a_records={work_item_id: claimed_record(work_item_id, 7)},
                a_claims={work_item_id: "a" * 40},
            )
            self.assertEqual(result, 1, output)
            self.assertIn("WORK_ITEM_MANIFEST_NOT_OWNED", output)

    def test_unclaimed_pr_cannot_modify_legacy_manifest(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            base, work_item_id = self.make_existing(repo)
            head = commit_file(
                repo, RECORD, record(work_item_id, "changed"), "modify",
            )
            result, output = check_with_authority(repo, base, head)
            self.assertEqual(result, 1, output)
            self.assertIn("WORK_ITEM_MANIFEST_NOT_OWNED", output)

    def test_non_owner_pr_cannot_delete_manifest(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            base, work_item_id = self.make_existing(repo)
            head = delete_path(repo, RECORD, "delete")
            result, output = check_with_authority(
                repo, base, head,
                a_records={work_item_id: claimed_record(work_item_id, 7)},
                a_claims={work_item_id: "a" * 40},
            )
            self.assertEqual(result, 1, output)
            self.assertIn("WORK_ITEM_MANIFEST_NOT_OWNED", output)
            self.assertIn("action=D", output)

    def test_rename_requires_old_owner_and_new_allocation(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            base, old_id = self.make_existing(repo)
            new_id = "AID-2026-280"
            new_path = f"14-ai-development/work-items/{new_id}/manifest.yaml"
            (repo / new_path).parent.mkdir(parents=True, exist_ok=True)
            git(repo, "mv", RECORD, new_path)
            git(repo, "commit", "-m", "rename manifest")
            head = git(repo, "rev-parse", "HEAD")
            sha = "b" * 40
            result, output = check_with_authority(
                repo, base, head,
                a_records={new_id: claimed_record(new_id, 42)},
                a_claims={new_id: sha},
                claims=[allocated_projection(new_id, sha)],
            )
            self.assertEqual(result, 1, output)
            self.assertIn("WORK_ITEM_MANIFEST_NOT_OWNED", output)
            self.assertIn(old_id, output)

    def test_owner_pr_can_modify_its_manifest(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            base, work_item_id = self.make_existing(repo)
            head = commit_file(
                repo, RECORD, record(work_item_id, "changed"), "modify",
            )
            result, output = check_with_authority(
                repo, base, head,
                a_records={work_item_id: claimed_record(work_item_id, 42)},
                a_claims={work_item_id: "a" * 40},
            )
            self.assertEqual(result, 0, output)

    def test_owner_pr_can_delete_its_manifest(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            base, work_item_id = self.make_existing(repo)
            head = delete_path(repo, RECORD, "delete")
            result, output = check_with_authority(
                repo, base, head,
                a_records={work_item_id: claimed_record(work_item_id, 42)},
                a_claims={work_item_id: "a" * 40},
            )
            self.assertEqual(result, 0, output)

    def test_trusted_write_maintainer_can_make_existing_manifest_maintenance_edit(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            base, work_item_id = self.make_existing(repo)
            head = commit_file(
                repo, RECORD, record(work_item_id, "maintenance"), "maintain",
            )
            result, output = check_with_authority(
                repo, base, head,
                a_records={work_item_id: claimed_record(work_item_id, 7)},
                a_claims={work_item_id: "a" * 40},
                maintenance_authorized=True,
            )
            self.assertEqual(result, 0, output)

    def test_unchanged_manifest_does_not_require_ownership_check(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, _ = init_repo(Path(temp))
            base, _ = self.make_existing(repo)
            result, output = check_with_authority(repo, base, base)
            self.assertEqual(result, 0, output)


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




class SchemaVersionBoolConfusionTests(unittest.TestCase):
    """P1-01 regression: YAML boolean true/false must not pass int schema_version checks."""

    def test_event_matches_claim_identity_rejects_bool_schema_version_missing_v2_fields(self):
        from work_item_claim_refs import event_matches_claim_identity

        claim = {"issue_number": 1801, "source_branch": "feat/demo"}
        for bad_version in (True, False, 1.0, 2.0, "1", 0, 3):
            with self.subTest(schema_version=bad_version):
                event = {
                    "schema_version": bad_version,
                    "event_type": "PR_BOUND",
                    "work_item_id": "AID-2027-083",
                    "related_pr": 42,
                    "claim_ref_sha": "1" * 40,
                }
                self.assertFalse(event_matches_claim_identity(event, claim))

    def test_read_aid_claim_events_rejects_bool_schema_version_missing_v2_fields(self):
        import os
        import tempfile
        from work_item_claim_refs import read_aid_claim_events
        from work_item_uniqueness_core import EVENT_RECORD_TEMPLATE
        from work_item_uniqueness_test_helpers import git, init_repo

        with tempfile.TemporaryDirectory() as tmp:
            repo, _base = init_repo(Path(tmp))
            git(repo, "checkout", "--orphan", "aid-claim-events")
            git(repo, "rm", "-rf", ".")
            rel_path = EVENT_RECORD_TEMPLATE.format(
                work_item_id="AID-2027-083", event_id="ev-bool-bypass"
            )
            ev_path = repo / rel_path
            ev_path.parent.mkdir(parents=True, exist_ok=True)
            claim_sha = "1" * 40
            ev_path.write_text(
                "schema_version: true\n"
                "event_id: ev-bool-bypass\n"
                "event_type: PR_BOUND\n"
                "work_item_id: AID-2027-083\n"
                "actor: tester\n"
                "created_at: '2026-12-13T00:00:00Z'\n"
                "reason: bind pr\n"
                "related_pr: 42\n"
                f"claim_ref_sha: {claim_sha}\n",
                encoding="utf-8",
            )
            git(repo, "add", "-A")
            git(repo, "commit", "-qm", "bool schema_version event")
            ev_sha = git(repo, "rev-parse", "HEAD").strip()
            old_cwd = os.getcwd()
            try:
                os.chdir(repo)
                parsed, problems = read_aid_claim_events(
                    {"AID-2027-083": {"ev-bool-bypass": ev_sha}},
                    {"AID-2027-083": claim_sha},
                )
            finally:
                os.chdir(old_cwd)
            self.assertEqual(parsed, {})
            self.assertTrue(
                any("CLAIM_EVENT_INVALID AID-2027-083/ev-bool-bypass" in p for p in problems),
                problems,
            )

    def test_load_authoritative_registry_rejects_bool_schema_version(self):
        import os
        import tempfile
        from work_item_uniqueness_core import Incomplete, load_authoritative_registry
        from work_item_uniqueness_test_helpers import git, init_repo

        with tempfile.TemporaryDirectory() as tmp:
            repo, _base = init_repo(Path(tmp))
            git(repo, "checkout", "--orphan", "work-item-claims")
            git(repo, "rm", "-rf", ".")
            reg_path = repo / "work-item-claims.yaml"
            reg_path.write_text("schema_version: true\nclaims: []\n", encoding="utf-8")
            git(repo, "add", "-A")
            git(repo, "commit", "-qm", "bool ledger schema_version")
            old_cwd = os.getcwd()
            try:
                os.chdir(repo)
                with self.assertRaises(Incomplete):
                    load_authoritative_registry(
                        "refs/heads/work-item-claims", "work-item-claims.yaml"
                    )
            finally:
                os.chdir(old_cwd)


if __name__ == "__main__":
    unittest.main(verbosity=2)
