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
        branch_prs: dict[str, int | list[dict[str, object]]] | None = None,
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
                "valid UTC RFC 3339 timestamp",
            ),
            (
                "impossible_claim_expiry_calendar_and_clock",
                "AID-2026-456",
                lambda r: r["claim"].__setitem__("expires_at", "2026-02-30T25:99:99Z"),
                "valid UTC RFC 3339 timestamp",
            ),
            (
                "impossible_claim_creation_date",
                "AID-2026-457",
                lambda r: r["claim"].__setitem__("created_at", "2026-02-30T25:99:99Z"),
                "valid UTC RFC 3339 timestamp",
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


    def _write_terminal_event(
        self,
        aid: str,
        claim_sha: str,
        event_type: str,
        event_id: str,
        related_pr: int = 9001,
    ) -> None:
        self.fixture.write_event(
            aid,
            event_id,
            {
                "schema_version": 1,
                "event_type": event_type,
                "event_id": event_id,
                "work_item_id": aid,
                "actor": "tester",
                "created_at": "2026-12-12T10:00:00Z",
                "reason": f"terminal {event_type} event",
                "related_pr": related_pr,
                "claim_ref_sha": claim_sha,
            },
        )

    def test_unregistered_terminal_event_resolves_pr_bound_then_source_branch(self) -> None:
        bound_aid = "AID-2027-9301"
        bound_sha = self.fixture.claim(
            bound_aid,
            record_for(
                bound_aid,
                claim={"pull_request_number": 9001, "source_branch": "feat/shared-head"},
            ),
        )
        self.fixture.write_event(
            bound_aid,
            "evt-binding",
            {
                "schema_version": 1,
                "event_type": "PR_BOUND",
                "event_id": "evt-binding",
                "work_item_id": bound_aid,
                "actor": "tester",
                "created_at": "2026-12-12T09:00:00Z",
                "reason": "closed predecessor; bind replacement",
                "related_pr": 9002,
                "claim_ref_sha": bound_sha,
            },
        )
        self._write_terminal_event(bound_aid, bound_sha, "ABANDONED", "evt-terminal", 9002)

        branch_aid = "AID-2027-9302"
        branch_sha = self.fixture.claim(
            branch_aid,
            record_for(
                branch_aid,
                claim={"pull_request_number": None, "source_branch": "feat/multi-pr"},
            ),
        )
        self._write_terminal_event(branch_aid, branch_sha, "EXPIRED", "evt-terminal", 9003)

        closed_aid = "AID-2027-9305"
        closed_sha = self.fixture.claim(
            closed_aid,
            record_for(
                closed_aid,
                claim={"pull_request_number": None, "source_branch": "feat/closed-only"},
            ),
        )
        self._write_terminal_event(closed_aid, closed_sha, "ABANDONED", "evt-terminal", 9005)

        report = auditor.audit_claims(
            base_ref=self.base,
            remote=self.fixture.path,
            repository=self.REPO,
            repo=self.fixture.path,
            pr_states={9001: "CLOSED"},
            branch_prs={
                "feat/shared-head": [
                    {"number": 9002, "state": "closed"},
                    {"number": 9003, "state": "open"},
                ],
                "feat/multi-pr": [
                    {"number": 9002, "state": "closed"},
                    {"number": 9003, "state": "open"},
                ],
                "feat/closed-only": [
                    {"number": 9002, "state": "closed"},
                    {"number": 9005, "state": "closed"},
                ],
            },
        )
        entries = {row["work_item_id"]: row for row in report["records"]}
        self.assertEqual(entries[bound_aid]["lifecycle_state"], auditor.TERMINAL_UNREGISTERED)
        self.assertEqual(entries[branch_aid]["lifecycle_state"], auditor.TERMINAL_UNREGISTERED)
        self.assertEqual(entries[closed_aid]["lifecycle_state"], auditor.TERMINAL_UNREGISTERED)

    def test_unregistered_terminal_event_without_resolved_pr_fails_closed(self) -> None:
        aid = "AID-2027-9303"
        claim_sha = self.fixture.claim(
            aid,
            record_for(
                aid,
                claim={"pull_request_number": None, "source_branch": "feat/never-opened"},
            ),
        )
        self._write_terminal_event(aid, claim_sha, "ABANDONED", "evt-terminal", 999999)

        report = auditor.audit_claims(
            base_ref=self.base,
            remote=self.fixture.path,
            repository=self.REPO,
            repo=self.fixture.path,
            pr_states={},
            branch_prs={"feat/never-opened": []},
        )
        entry = report["records"][0]
        self.assertEqual(entry["lifecycle_state"], auditor.INVALID_UNREGISTERED)
        self.assertNotEqual(entry["lifecycle_state"], auditor.TERMINAL_UNREGISTERED)
        self.assertIn("cannot be attributed to a pull request", entry["diagnostic"])
        self.assertIn("no pull request was ever opened", entry["diagnostic"])

    def test_unregistered_source_branch_with_multiple_open_prs_fails_closed(self) -> None:
        aid = "AID-2027-9304"
        claim_sha = self.fixture.claim(
            aid,
            record_for(
                aid,
                claim={"pull_request_number": None, "source_branch": "feat/ambiguous"},
            ),
        )
        self._write_terminal_event(aid, claim_sha, "EXPIRED", "evt-terminal", 9004)

        with self.assertRaises(checker.Incomplete) as ctx:
            auditor.audit_claims(
                base_ref=self.base,
                remote=self.fixture.path,
                repository=self.REPO,
                repo=self.fixture.path,
                pr_states={},
                branch_prs={
                    "feat/ambiguous": [
                        {"number": 9004, "state": "open"},
                        {"number": 9005, "state": "open"},
                        {"number": 9003, "state": "closed"},
                    ]
                },
            )
        self.assertIn("multiple open pull requests: 9004, 9005", str(ctx.exception))

    def test_unregistered_terminal_event_incomplete_propagates_and_exits_2(self) -> None:
        aid = "AID-2027-9305"
        claim_sha = self.fixture.claim(
            aid,
            record_for(
                aid,
                claim={"pull_request_number": None, "source_branch": "feat/needs-repo"},
            ),
        )
        self._write_terminal_event(aid, claim_sha, "ABANDONED", "evt-terminal", 9006)

        with self.assertRaises(checker.Incomplete):
            auditor.audit_claims(
                base_ref=self.base,
                remote=self.fixture.path,
                repository=None,
                repo=self.fixture.path,
                pr_states=None,
                branch_prs=None,
            )

        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = auditor.main([
                "--base-ref", self.base,
                "--remote", self.fixture.path,
                "--repo", self.fixture.path,
                "--aid", aid,
                "--fail-on-stale",
            ])
        self.assertEqual(rc, 2)
        self.assertIn("INCOMPLETE", buf.getvalue())

    def test_offline_skips_github_lookup_for_unregistered_events_and_terminal_claims(self) -> None:
        released_aid = "AID-2027-9306"
        released_sha = self.fixture.claim(
            released_aid,
            record_for(
                released_aid,
                claim={
                    "issue_number": None,
                    "pull_request_number": 9010,
                    "source_branch": "feat/offline-release",
                },
            ),
        )
        self.fixture.write_event(
            released_aid,
            "evt-release",
            {
                "schema_version": 2,
                "event_type": "CLAIM_RELEASED",
                "event_id": "evt-release",
                "work_item_id": released_aid,
                "actor": "tester",
                "created_at": "2026-12-13T00:01:00Z",
                "reason": "released PR 9010",
                "related_pr": 9010,
                "claim_ref_sha": released_sha,
                "issue_number": None,
                "source_branch": "feat/offline-release",
            },
        )

        term_aid = "AID-2027-9307"
        term_sha = self.fixture.claim(
            term_aid,
            record_for(
                term_aid,
                claim={"pull_request_number": None, "source_branch": "feat/offline-term"},
            ),
        )
        self._write_terminal_event(term_aid, term_sha, "ABANDONED", "evt-terminal", 9011)

        report = auditor.audit_claims(
            base_ref=self.base,
            remote=self.fixture.path,
            repository=None,
            repo=self.fixture.path,
            offline=True,
            pr_states=None,
            branch_prs=None,
        )
        entries = {row["work_item_id"]: row for row in report["records"]}
        self.assertEqual(entries[released_aid]["lifecycle_state"], auditor.UNVERIFIED_UNREGISTERED)
        self.assertIn("--offline", entries[released_aid]["diagnostic"])
        self.assertEqual(entries[term_aid]["lifecycle_state"], auditor.UNVERIFIED_UNREGISTERED)
        self.assertIn("--offline", entries[term_aid]["diagnostic"])

    def test_unregistered_bad_events_cannot_be_hidden_by_terminal_event_order(self) -> None:
        cases = (
            ("corrupt-first", "corrupt", True),
            ("corrupt-last", "corrupt", False),
            ("mismatch-first", "mismatch", True),
            ("mismatch-last", "mismatch", False),
        )
        for index, (label, kind, bad_first) in enumerate(cases, start=1):
            with self.subTest(case=label):
                aid = f"AID-2027-931{index}"
                claim_sha = self.fixture.claim(
                    aid,
                    record_for(aid, claim={"pull_request_number": 9001}),
                )
                bad_id = "a-bad" if bad_first else "z-bad"
                terminal_id = "z-terminal" if bad_first else "a-terminal"
                bad_event = {
                    "schema_version": 1,
                    "event_type": "PR_BOUND",
                    "event_id": bad_id,
                    "work_item_id": aid if kind == "corrupt" else "AID-2027-9999",
                    "actor": "tester",
                    "created_at": (
                        "2026-02-30T25:99:99Z"
                        if kind == "corrupt"
                        else "2026-12-12T09:00:00Z"
                    ),
                    "reason": "additional event",
                    "related_pr": 9001,
                    "claim_ref_sha": claim_sha,
                }
                self.fixture.write_event(aid, bad_id, bad_event)
                self._write_terminal_event(aid, claim_sha, "ABANDONED", terminal_id)

                report = auditor.audit_claims(
                    base_ref=self.base,
                    remote=self.fixture.path,
                    repository=self.REPO,
                    repo=self.fixture.path,
                    pr_states={},
                )
                entry = next(row for row in report["records"] if row["work_item_id"] == aid)
                self.assertEqual(entry["lifecycle_state"], auditor.INVALID_UNREGISTERED)
                self.assertNotEqual(entry["lifecycle_state"], auditor.TERMINAL_UNREGISTERED)
                self.assertIn("CLAIM_INVALID", entry["diagnostic"])
                if kind == "corrupt":
                    self.assertIn("violates the event contract", entry["diagnostic"])
                else:
                    self.assertIn("expected", entry["diagnostic"])

    def test_unregistered_conflicting_terminal_events_fail_closed_in_both_orders(self) -> None:
        for index, ids in enumerate(
            (("a-abandoned", "z-expired"), ("z-abandoned", "a-expired")),
            start=1,
        ):
            with self.subTest(event_ref_order=ids):
                aid = f"AID-2027-932{index}"
                claim_sha = self.fixture.claim(
                    aid,
                    record_for(aid, claim={"pull_request_number": 9001}),
                )
                self._write_terminal_event(aid, claim_sha, "ABANDONED", ids[0])
                self._write_terminal_event(aid, claim_sha, "EXPIRED", ids[1])
                report = auditor.audit_claims(
                    base_ref=self.base,
                    remote=self.fixture.path,
                    repository=self.REPO,
                    repo=self.fixture.path,
                    pr_states={},
                )
                entry = next(row for row in report["records"] if row["work_item_id"] == aid)
                self.assertEqual(entry["lifecycle_state"], auditor.INVALID_UNREGISTERED)
                self.assertIn("conflicting terminal claim events", entry["diagnostic"])

    def test_unregistered_duplicate_bindings_with_terminal_fail_closed_in_both_orders(self) -> None:
        cases = (
            (("a-binding", "b-binding"), "z-terminal"),
            (("y-binding", "z-binding"), "a-terminal"),
        )
        for index, (binding_ids, terminal_id) in enumerate(cases, start=1):
            with self.subTest(binding_ref_order=binding_ids, terminal_ref=terminal_id):
                aid = f"AID-2027-933{index}"
                claim_sha = self.fixture.claim(
                    aid,
                    record_for(aid, claim={"pull_request_number": 9001}),
                )
                for event_id, related_pr in zip(binding_ids, (9002, 9003)):
                    self.fixture.write_event(
                        aid,
                        event_id,
                        {
                            "schema_version": 1,
                            "event_type": "PR_BOUND",
                            "event_id": event_id,
                            "work_item_id": aid,
                            "actor": "tester",
                            "created_at": "2026-12-12T09:00:00Z",
                            "reason": "conflicting binding",
                            "related_pr": related_pr,
                            "claim_ref_sha": claim_sha,
                        },
                    )
                self._write_terminal_event(aid, claim_sha, "ABANDONED", terminal_id)
                report = auditor.audit_claims(
                    base_ref=self.base,
                    remote=self.fixture.path,
                    repository=self.REPO,
                    repo=self.fixture.path,
                    pr_states={},
                )
                entry = next(row for row in report["records"] if row["work_item_id"] == aid)
                self.assertEqual(entry["lifecycle_state"], auditor.INVALID_UNREGISTERED)
                self.assertIn("ambiguous same-second claim events", entry["diagnostic"])

    def test_unregistered_claimed_record_projects_abandoned_and_expired_events(self) -> None:
        for index, event_type in enumerate(("ABANDONED", "EXPIRED"), start=1):
            with self.subTest(event_type=event_type):
                aid = f"AID-2027-91{index:02d}"
                claim_sha = self.fixture.claim(
                    aid,
                    record_for(aid, claim={"pull_request_number": 9001, "source_branch": f"feat/{aid}"}),
                )
                self._write_terminal_event(aid, claim_sha, event_type, f"evt-terminal-{index}")
                report = auditor.audit_claims(
                    base_ref=self.base,
                    remote=self.fixture.path,
                    repository=self.REPO,
                    repo=self.fixture.path,
                    pr_states={},
                )
                entry = next(row for row in report["records"] if row["work_item_id"] == aid)
                self.assertEqual(entry["lifecycle_state"], auditor.TERMINAL_UNREGISTERED)
                self.assertEqual(entry["record_status"], event_type)
                self.assertIn(f"terminal {event_type} event", entry["diagnostic"])

    def test_unregistered_corrupt_and_conflicting_terminal_event_chains_fail_closed(self) -> None:
        corrupt_aid = "AID-2027-9201"
        corrupt_sha = self.fixture.claim(
            corrupt_aid,
            record_for(corrupt_aid, claim={"pull_request_number": 9001, "source_branch": "feat/corrupt"}),
        )
        self.fixture.write_event(
            corrupt_aid,
            "evt-corrupt",
            {
                "schema_version": 1,
                "event_type": "ABANDONED",
                "event_id": "evt-corrupt",
                "work_item_id": corrupt_aid,
                "actor": "tester",
                "created_at": "2026-02-30T25:99:99Z",
                "reason": "invalid timestamp",
                "related_pr": 9001,
                "claim_ref_sha": corrupt_sha,
            },
        )
        conflict_aid = "AID-2027-9202"
        conflict_sha = self.fixture.claim(
            conflict_aid,
            record_for(conflict_aid, claim={"pull_request_number": 9001, "source_branch": "feat/conflict"}),
        )
        self._write_terminal_event(conflict_aid, conflict_sha, "ABANDONED", "evt-abandoned")
        self._write_terminal_event(conflict_aid, conflict_sha, "EXPIRED", "evt-expired")
        binding_aid = "AID-2027-9203"
        binding_sha = self.fixture.claim(
            binding_aid,
            record_for(binding_aid, claim={"pull_request_number": 9001, "source_branch": "feat/binding"}),
        )
        for event_id, related_pr in (("evt-bind-a", 9002), ("evt-bind-b", 9003)):
            self.fixture.write_event(
                binding_aid,
                event_id,
                {
                    "schema_version": 1,
                    "event_type": "PR_BOUND",
                    "event_id": event_id,
                    "work_item_id": binding_aid,
                    "actor": "tester",
                    "created_at": "2026-12-12T10:00:00Z",
                    "reason": "duplicate binding",
                    "related_pr": related_pr,
                    "claim_ref_sha": binding_sha,
                },
            )

        report = auditor.audit_claims(
            base_ref=self.base,
            remote=self.fixture.path,
            repository=self.REPO,
            repo=self.fixture.path,
            pr_states={},
        )
        entries = {row["work_item_id"]: row for row in report["records"]}
        self.assertEqual(entries[corrupt_aid]["lifecycle_state"], auditor.INVALID_UNREGISTERED)
        self.assertIn("CLAIM_INVALID", entries[corrupt_aid]["diagnostic"])
        self.assertEqual(entries[conflict_aid]["lifecycle_state"], auditor.INVALID_UNREGISTERED)
        self.assertIn("conflicting terminal claim events", entries[conflict_aid]["diagnostic"])
        self.assertEqual(entries[binding_aid]["lifecycle_state"], auditor.INVALID_UNREGISTERED)
        self.assertIn("ambiguous same-second claim events", entries[binding_aid]["diagnostic"])

    def test_boolean_schema_version_in_claim_event_is_rejected(self) -> None:
        for idx, bad_version in enumerate((True, False), start=1):
            aid = f"AID-2027-921{idx}"
            claim_sha = self.fixture.claim(
                aid,
                record_for(aid, claim={"issue_number": 42, "pull_request_number": 9010, "source_branch": f"feat/bool-{idx}"}),
            )
            self.fixture.write_event(
                aid,
                f"evt-bool-{idx}",
                {
                    "schema_version": bad_version,
                    "event_type": "PR_BOUND",
                    "event_id": f"evt-bool-{idx}",
                    "work_item_id": aid,
                    "actor": "tester",
                    "created_at": "2026-12-12T10:00:00Z",
                    "reason": "attempt bool schema_version bypass",
                    "related_pr": 9010,
                    "claim_ref_sha": claim_sha,
                },
            )

        report = auditor.audit_claims(
            base_ref=self.base,
            remote=self.fixture.path,
            repository=self.REPO,
            repo=self.fixture.path,
            pr_states={},
        )
        entries = {row["work_item_id"]: row for row in report["records"]}
        for aid in ("AID-2027-9211", "AID-2027-9212"):
            self.assertEqual(entries[aid]["lifecycle_state"], auditor.INVALID_UNREGISTERED)
            self.assertIn("CLAIM_INVALID", entries[aid]["diagnostic"])

    def test_missing_requested_aid_is_diagnostic_and_cli_fails_closed(self) -> None:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = auditor.main([
                "--base-ref", self.base,
                "--remote", self.fixture.path,
                "--repo", self.fixture.path,
                "--aid", "AID-2027-9999",
                "--offline", "--json",
            ])
        self.assertEqual(rc, 2)
        payload = json.loads(buf.getvalue())
        self.assertEqual(payload["audited_count"], 0)
        self.assertEqual(payload["missing_aids"], ["AID-2027-9999"])
        self.assertEqual(payload["missing_aid_count"], 1)
        self.assertIn("CLAIM_REF_MISSING AID-2027-9999", payload["diagnostics"][0])

    def test_cli_requires_explicit_base_ref_instead_of_origin_main(self) -> None:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = auditor.main(["--remote", self.fixture.path, "--repo", self.fixture.path, "--offline"])
        self.assertEqual(rc, 2)
        self.assertIn("explicit --base-ref is required", buf.getvalue())

    def test_read_claim_events_rejects_mismatched_work_item_id(self) -> None:
        import subprocess as sp
        from scripts.ci import work_item_claim_events as wce

        bad_yaml = (
            "work_item_id: AID-2027-9999\n"
            "event_type: PR_BOUND\n"
            "actor: bot\n"
            "created_at: '2026-12-13T00:00:00Z'\n"
            "reason: transfer\n"
            "related_pr: 4004\n"
            f"claim_ref_sha: {'a' * 40}\n"
        )

        def fake_try_git(*args):
            return sp.CompletedProcess(args, 0, stdout=bad_yaml, stderr="")

        bound, problems = wce.read_claim_events(
            {"AID-2027-1074": {"evt-1": "b" * 40}},
            "AID-2027-1074",
            "a" * 40,
            {"claim": {}},
            try_git_fn=fake_try_git,
            event_matches_claim_identity_fn=lambda e, c: True,
        )
        self.assertEqual(bound, [])
        self.assertTrue(any("expected 'AID-2027-1074'" in p for p in problems))

    def test_pr_state_fail_closed_on_unknown_state_and_bad_merged_at(self) -> None:
        from unittest import mock
        from scripts.ci import check_work_item_claims as claims

        bad_payloads = (
            {"state": "UNKNOWN", "merged_at": None},
            {"merged_at": None},
            {"state": "open", "merged_at": 123},
            {"state": "closed", "merged_at": ""},
            {"state": "open", "merged_at": "not-a-timestamp"},
            {"state": "open", "merged_at": "2026-02-30T00:00:00Z"},
            {"state": "closed", "merged_at": "2026-13-01T00:00:00Z"},
            {"state": "closed", "merged_at": "2026-12-13T25:00:00Z"},
        )
        with mock.patch.object(claims, "_PR_STATES", None), mock.patch.object(
            claims, "_token", return_value="tok"
        ):
            for bad_payload in bad_payloads:
                with self.subTest(payload=bad_payload):
                    with mock.patch.object(claims, "_api", return_value=bad_payload):
                        with self.assertRaises(claims.Incomplete):
                            claims.pr_state(4004, "oahcom/AiMemoryBrainArchitecture")
            with mock.patch.object(
                claims, "_api", return_value={"state": "closed", "merged_at": None}
            ):
                self.assertEqual(
                    claims.pr_state(4004, "oahcom/AiMemoryBrainArchitecture"), "CLOSED"
                )
            with mock.patch.object(
                claims, "_api", return_value={"state": "open", "merged_at": None}
            ):
                self.assertEqual(
                    claims.pr_state(4004, "oahcom/AiMemoryBrainArchitecture"), "OPEN"
                )
            with mock.patch.object(
                claims,
                "_api",
                return_value={"state": "closed", "merged_at": "2026-12-13T00:00:00Z"},
            ):
                self.assertEqual(
                    claims.pr_state(4004, "oahcom/AiMemoryBrainArchitecture"), "MERGED"
                )


if __name__ == "__main__":
    unittest.main()
