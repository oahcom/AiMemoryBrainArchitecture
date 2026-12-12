#!/usr/bin/env python3
"""Regression tests for Issue #1831 stale work-item claim ref lifecycle.

Verifies:
1. Already-registered base-tree IDs whose immutable ``aid-claims/AID-*`` refs
   remain are logically retired as ``RETIRED_HISTORICAL`` when attributed to a
   merged PR, and manifest-only updates are accepted as ``HISTORICAL_CLAIM``
   rather than misclassified as new claims or ``CLAIM_TREE_MISMATCH``.
2. Transferred claims (via ``PR_BOUND``) whose replacement PR merged are
   classified ``RETIRED_HISTORICAL`` and pass ``check_work_item_claims``.
3. Contested open/closed-unmerged and unattributed in-base claims are flagged
   as ``STALE_CONTESTED`` / ``STALE_UNVERIFIED`` with actionable diagnostics.
4. Duplicate-ID, unclaimed-ID, active-claim collision, and terminal-tombstone
   enforcement remain intact.
"""
from __future__ import annotations

import contextlib
import io
import json
import os
import sys
import unittest

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import audit_stale_work_item_claims as auditor  # noqa: E402
import check_work_item_claims as checker  # noqa: E402
from test_claim_work_item_id import GitFixture, manifest, record_for  # noqa: E402


class StaleWorkItemClaimLifecycleTests(unittest.TestCase):
    ITEM_ROOT = "14-ai-development/work-items"
    REPO = "oahcom/AiMemoryBrainArchitecture"

    def setUp(self) -> None:
        self.fixture = GitFixture()
        self.fixture.write("README.md", "base\n")
        self.base = self.fixture.commit("initial base")

    def tearDown(self) -> None:
        self.fixture.close()

    def _register_on_base(self, aid: str) -> str:
        self.fixture.write(f"{self.ITEM_ROOT}/{aid}/manifest.yaml", manifest(aid))
        self.fixture.write(
            f"{self.ITEM_ROOT}/INDEX.md",
            f"| [{aid}]({aid}/manifest.yaml) | registered |\n",
        )
        self.base = self.fixture.commit(f"register {aid} on base")
        return self.base

    def _run_checker(
        self,
        *,
        base: str,
        head: str,
        pull_request: int,
        pr_states: dict[int, str],
        branch_prs: dict[str, int] | None = None,
    ) -> tuple[int, str]:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = checker.check(
                base_ref=base,
                head_ref=head,
                remote=self.fixture.path,
                pull_request=pull_request,
                verify_all=False,
                repo=self.fixture.path,
                repository=self.REPO,
                pr_states=pr_states,
                branch_prs=branch_prs or {},
            )
        return rc, buf.getvalue()

    def test_retired_merged_claim_and_manifest_only_update_pass(self) -> None:
        aid = "AID-2026-400"
        self._register_on_base(aid)
        self.fixture.claim(
            aid,
            record_for(aid, claim={"pull_request_number": 1689, "source_branch": "feat/400"}),
        )
        # Manifest-only update to already-registered work item must not be treated as a new claim.
        self.fixture.write(
            f"{self.ITEM_ROOT}/{aid}/manifest.yaml",
            manifest(aid) + "note: metadata-refresh\n",
        )
        head = self.fixture.commit("manifest-only update on already registered AID")

        report = auditor.audit_claims(
            base_ref=self.base,
            remote=self.fixture.path,
            repository=self.REPO,
            repo=self.fixture.path,
            pr_states={1689: "MERGED"},
        )
        self.assertEqual(report["stale_count"], 0)
        self.assertEqual(report["counts"].get(auditor.RETIRED_HISTORICAL), 1)
        self.assertEqual(report["records"][0]["work_item_id"], aid)
        self.assertIn("HISTORICAL_CLAIM", report["records"][0]["diagnostic"])

        rc, out = self._run_checker(
            base=self.base,
            head=head,
            pull_request=1704,
            pr_states={1689: "MERGED"},
        )
        self.assertEqual(rc, 0, out)
        self.assertIn("HISTORICAL_CLAIM 1 merged claim(s)", out)
        self.assertIn("checked=0 historical=1", out)

    def test_transferred_pr_bound_merged_claim_is_retired_historical(self) -> None:
        aid = "AID-2026-438"
        self._register_on_base(aid)
        claim_sha = self.fixture.claim(
            aid,
            record_for(aid, claim={"pull_request_number": 1767, "source_branch": "feat/438-old"}),
        )
        self.fixture.write_event(
            aid,
            "evt-001",
            {
                "schema_version": 1,
                "event_type": "PR_BOUND",
                "event_id": "evt-001",
                "work_item_id": aid,
                "claim_ref_sha": claim_sha,
                "previous_pull_request_number": 1767,
                "related_pr": 1780,
                "created_at": "2026-11-30T15:00:00Z",
                "principal": "user:tester",
                "actor": "tester",
                "nonce": "deadbeef" * 4,
                "source_branch": "feat/438-rebound",
                "reason": "rebound after closed PR #1767",
            },
        )
        report = auditor.audit_claims(
            base_ref=self.base,
            remote=self.fixture.path,
            repository=self.REPO,
            repo=self.fixture.path,
            pr_states={1767: "CLOSED", 1780: "MERGED"},
        )
        self.assertEqual(report["stale_count"], 0)
        self.assertEqual(report["counts"].get(auditor.RETIRED_HISTORICAL), 1)

    def test_open_or_closed_unmerged_in_base_claim_is_stale_contested(self) -> None:
        aid = "AID-2026-437"
        self._register_on_base(aid)
        self.fixture.claim(
            aid,
            record_for(aid, claim={"pull_request_number": 1739, "source_branch": "feat/437"}),
        )
        self.fixture.write(
            f"{self.ITEM_ROOT}/{aid}/manifest.yaml",
            manifest(aid) + "note: edit\n",
        )
        head = self.fixture.commit("touch contested AID")

        report = auditor.audit_claims(
            base_ref=self.base,
            remote=self.fixture.path,
            repository=self.REPO,
            repo=self.fixture.path,
            pr_states={1739: "OPEN"},
        )
        self.assertEqual(report["stale_count"], 1)
        self.assertEqual(report["counts"].get(auditor.STALE_CONTESTED), 1)
        self.assertIn("CLAIM_TREE_MISMATCH", report["records"][0]["diagnostic"])

        rc, out = self._run_checker(
            base=self.base,
            head=head,
            pull_request=1704,
            pr_states={1739: "OPEN"},
        )
        self.assertEqual(rc, 1, out)
        self.assertIn("CLAIM_TREE_MISMATCH", out)

    def test_unattributed_in_base_claim_is_stale_unverified(self) -> None:
        aid = "AID-2026-439"
        self._register_on_base(aid)
        self.fixture.claim(
            aid,
            record_for(aid, claim={"pull_request_number": None, "source_branch": ""}),
        )
        report = auditor.audit_claims(
            base_ref=self.base,
            remote=self.fixture.path,
            repository=self.REPO,
            repo=self.fixture.path,
            pr_states={},
        )
        self.assertEqual(report["stale_count"], 1)
        self.assertEqual(report["counts"].get(auditor.STALE_UNVERIFIED), 1)
        self.assertIn("CLAIM_UNVERIFIED", report["records"][0]["diagnostic"])

    def test_active_collision_unclaimed_and_duplicate_id_preserved(self) -> None:
        active_aid = "AID-2027-9001"
        tombstone_aid = "AID-2027-9002"
        self.fixture.claim(
            active_aid,
            record_for(active_aid, claim={"pull_request_number": 9001}),
        )
        self.fixture.claim(
            tombstone_aid,
            record_for(tombstone_aid, status="ABANDONED", claim={"pull_request_number": 9002}),
        )

        # Audit classifies both unregistered refs accurately.
        report = auditor.audit_claims(
            base_ref=self.base,
            remote=self.fixture.path,
            repository=self.REPO,
            repo=self.fixture.path,
            pr_states={},
        )
        self.assertEqual(report["stale_count"], 0)
        self.assertEqual(report["counts"].get(auditor.ACTIVE_UNREGISTERED), 1)
        self.assertEqual(report["counts"].get(auditor.TERMINAL_UNREGISTERED), 1)

        # Competing PR attempting to use active_aid must fail with CLAIM_INVALID.
        self.fixture.write(f"{self.ITEM_ROOT}/{active_aid}/manifest.yaml", manifest(active_aid))
        head_collision = self.fixture.commit("competing PR steals active claim")
        rc, out = self._run_checker(
            base=self.base,
            head=head_collision,
            pull_request=9999,
            pr_states={9001: "OPEN"},
        )
        self.assertEqual(rc, 1, out)
        self.assertIn("CLAIM_INVALID", out)

        # Duplicate declaration of the same AID in two directories fails with CLAIM_TREE_MISMATCH.
        self.fixture.write(f"{self.ITEM_ROOT}/AID-2027-9099/manifest.yaml", manifest(active_aid))
        head_dup = self.fixture.commit("duplicate AID in second directory")
        rc_dup, out_dup = self._run_checker(
            base=self.base,
            head=head_dup,
            pull_request=9001,
            pr_states={9001: "OPEN"},
        )
        self.assertEqual(rc_dup, 1, out_dup)
        self.assertIn("CLAIM_TREE_MISMATCH", out_dup)

    def test_cli_json_offline_and_fail_on_stale_exit_codes(self) -> None:
        aid = "AID-2026-400"
        self._register_on_base(aid)
        self.fixture.claim(aid, record_for(aid, claim={"pull_request_number": 1689}))

        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = auditor.main(
                [
                    "--base-ref",
                    self.base,
                    "--remote",
                    self.fixture.path,
                    "--repo",
                    self.fixture.path,
                    "--aid",
                    aid,
                    "--offline",
                    "--json",
                    "--fail-on-stale",
                ]
            )
        self.assertEqual(rc, 1, buf.getvalue())
        payload = json.loads(buf.getvalue())
        self.assertEqual(payload["audited_count"], 1)
        self.assertEqual(payload["stale_count"], 1)
        self.assertEqual(payload["records"][0]["lifecycle_state"], auditor.STALE_UNVERIFIED)


    def test_malformed_in_base_claim_with_merged_pr_fails_closed_as_stale_invalid(self) -> None:
        cases = [
            (
                "missing_schema_version",
                "AID-2026-441",
                lambda r: r.pop("schema_version", None),
                "schema_version",
            ),
            (
                "unsupported_schema_version",
                "AID-2026-442",
                lambda r: r.__setitem__("schema_version", 99),
                "schema_version",
            ),
            (
                "mismatched_work_item_id",
                "AID-2026-443",
                lambda r: r.__setitem__("work_item_id", "AID-2026-999"),
                "does not match ref",
            ),
            (
                "invalid_status",
                "AID-2026-444",
                lambda r: r.__setitem__("status", "BOGUS_STATUS"),
                "invalid claim status",
            ),
            (
                "invalid_claim_pr_number_type",
                "AID-2026-445",
                lambda r: r["claim"].__setitem__("pull_request_number", True),
                "pull_request_number",
            ),
            (
                "missing_claim_block",
                "AID-2026-446",
                lambda r: r.pop("claim", None),
                "claim block is missing",
            ),
            (
                "missing_claim_principal",
                "AID-2026-447",
                lambda r: r["claim"].pop("principal", None),
                "claim.principal",
            ),
            (
                "missing_claim_actor",
                "AID-2026-448",
                lambda r: r["claim"].pop("actor", None),
                "claim.actor",
            ),
            (
                "missing_claim_created_at",
                "AID-2026-449",
                lambda r: r["claim"].pop("created_at", None),
                "claim.created_at",
            ),
            (
                "invalid_claim_expires_at_format",
                "AID-2026-450",
                lambda r: r["claim"].__setitem__("expires_at", "2026-12-12 00:00:00"),
                "not UTC RFC 3339",
            ),
            (
                "missing_claim_nonce",
                "AID-2026-451",
                lambda r: r["claim"].pop("nonce", None),
                "claim.nonce",
            ),
            (
                "missing_target_block",
                "AID-2026-452",
                lambda r: r.pop("target", None),
                "target block is missing",
            ),
            (
                "mismatched_target_manifest_path",
                "AID-2026-453",
                lambda r: r["target"].__setitem__(
                    "manifest_path", "14-ai-development/work-items/AID-2026-999/manifest.yaml"
                ),
                "target.manifest_path",
            ),
            (
                "missing_provenance_block",
                "AID-2026-454",
                lambda r: r.pop("provenance", None),
                "provenance block is missing",
            ),
            (
                "mismatched_provenance_claim_commit",
                "AID-2026-455",
                lambda r: r["provenance"].__setitem__("claim_commit", "0" * 40),
                "provenance.claim_commit",
            ),
        ]
        for label, aid, mutator, expected_diag in cases:
            with self.subTest(case=label, aid=aid):
                self._register_on_base(aid)
                rec = yaml.safe_load(
                    record_for(
                        aid,
                        claim={"pull_request_number": 1689, "source_branch": f"feat/{aid}"},
                    )
                )
                mutator(rec)
                self.fixture.claim(aid, yaml.safe_dump(rec, sort_keys=False))

                report = auditor.audit_claims(
                    base_ref=self.base,
                    remote=self.fixture.path,
                    repository=self.REPO,
                    aids=[aid],
                    repo=self.fixture.path,
                    pr_states={1689: "MERGED"},
                )
                self.assertEqual(report["stale_count"], 1, report)
                self.assertEqual(report["counts"].get(auditor.STALE_INVALID), 1, report)
                self.assertEqual(report["counts"].get(auditor.RETIRED_HISTORICAL, 0), 0, report)
                entry = report["records"][0]
                self.assertEqual(entry["lifecycle_state"], auditor.STALE_INVALID)
                self.assertIn("CLAIM_INVALID", entry["diagnostic"])
                self.assertIn(expected_diag, entry["diagnostic"])

                # Offline audit must also fail closed as STALE_INVALID (not STALE_UNVERIFIED).
                offline_report = auditor.audit_claims(
                    base_ref=self.base,
                    remote=self.fixture.path,
                    repository=self.REPO,
                    aids=[aid],
                    offline=True,
                    repo=self.fixture.path,
                )
                self.assertEqual(
                    offline_report["records"][0]["lifecycle_state"],
                    auditor.STALE_INVALID,
                )


if __name__ == "__main__":
    unittest.main()
