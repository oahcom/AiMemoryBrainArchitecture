#!/usr/bin/env python3
"""Split module from scripts/ci/test_work_item_uniqueness.py."""
from __future__ import annotations

import contextlib
import io
import os
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

_CI_DIR = str(Path(__file__).resolve().parent)
if _CI_DIR not in sys.path:
    sys.path.insert(0, _CI_DIR)

from work_item_uniqueness_test_support import (  # noqa: E402
    FIRST_PARENT_WINDOW, ITEM, LEDGER, LEGACY, OLD_RULE_FALSE_POSITIVE_IDS, OTHER_ITEM, OTHER_RECORD, RECORD, REPO, REPOSITORY, SCRIPT, WORKFLOW, a_claim_authorises, allocated_projection, check_with_authority, checker, claimed_record, commit_file, delete_path, git, init_repo, invoke, ledger, record, run_checker,
)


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
    unittest.main()
