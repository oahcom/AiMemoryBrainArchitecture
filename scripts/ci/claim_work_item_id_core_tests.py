"""Tests for the create-only claim tool, the claim checker and the workflow."""
from __future__ import annotations

import base64
import contextlib
import hashlib
import http.client
import io
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import check_work_item_claims as checker  # noqa: E402
import claim_work_item_id as claim_tool  # noqa: E402
from claim_work_item_id_test_fixtures import (  # noqa: E402
    CountingApi,
    FakeApi,
    GitFixture,
    REPO_ROOT,
    WORKFLOW,
    manifest,
    quarantine_for,
    record_for,
    stage0_manifest,
)

class ClaimToolTests(unittest.TestCase):
    def claim(self, api, **overrides):
        kwargs = dict(
            work_item_id="AID-2026-381",
            manifest_path="14-ai-development/work-items/AID-2026-381/manifest.yaml",
            issue_number=1,
            source_branch="work/x",
            expires_days=14,
            base_ref="main",
        )
        kwargs.update(overrides)
        return claim_tool.claim(api, **kwargs)

    def test_create_status_classification(self):
        self.assertEqual(claim_tool.classify_create(201), "CLAIMED")
        self.assertEqual(claim_tool.classify_create(409), "ALREADY_CLAIMED")
        self.assertEqual(claim_tool.classify_create(422), "ALREADY_CLAIMED")
        with self.assertRaises(claim_tool.ApiError):
            claim_tool.classify_create(500)

    def test_record_is_utc_rfc3339_and_complete(self):
        text = claim_tool.render_record(
            work_item_id="AID-2026-381",
            principal="alice",
            actor="alice",
            issue_number=None,
            source_branch="work/x",
            created_at=claim_tool.utc_now(),
            expires_at=claim_tool.utc_now(),
            nonce="abc",
            manifest_path="14-ai-development/work-items/AID-2026-381/manifest.yaml",
        )
        data = yaml.safe_load(text)
        self.assertEqual(data["schema_version"], 1)
        self.assertEqual(data["status"], "CLAIMED")
        self.assertIsNone(data["claim"]["issue_number"])
        self.assertRegex(data["claim"]["created_at"], r"Z$")
        self.assertRegex(data["claim"]["expires_at"], r"Z$")
        self.assertEqual(data["provenance"]["claim_commit"], "SELF")
        # This null-binding record is only the historical tombstone shape. The
        # claim flow itself must now refuse to create one: claim refs are
        # immutable, so an unbound record can never be bound later.
        self.assertTrue(
            claim_tool.validate_request(
                "AID-2026-381",
                "14-ai-development/work-items/AID-2026-381/manifest.yaml",
                None,
                "work/x",
                14,
                "alice",
                None,
                None,
            )
        )

    def test_claim_happy_path_creates_ref_and_cleans_candidate(self):
        api = FakeApi({"refs/heads/main": "base"})
        code, report = self.claim(api, nonce="a" * 32)
        self.assertEqual(code, 0, report)
        self.assertEqual(report["result"], "CLAIMED")
        self.assertIn("refs/heads/aid-claims/AID-2026-381", api.refs)
        self.assertEqual(report["candidate_cleanup_status"], 204)
        self.assertNotIn(report["candidate_ref"], api.refs)

    def test_already_claimed_is_read_only(self):
        api = FakeApi(
            {
                "refs/heads/main": "base",
                "refs/heads/aid-claims/AID-2026-381": "existing",
            }
        )
        code, report = self.claim(api, nonce="b" * 32)
        self.assertEqual(code, 3)
        self.assertEqual(report["result"], "ALREADY_CLAIMED")
        self.assertEqual(api.refs["refs/heads/aid-claims/AID-2026-381"], "existing")
        self.assertEqual(report["existing"]["sha"], "existing")

    def test_race_has_exactly_one_winner_and_never_a_third_sha(self):
        api = FakeApi({"refs/heads/main": "base"})
        results: list[tuple[int, dict]] = []
        lock = threading.Lock()

        def run(nonce: str) -> None:
            outcome = self.claim(api, nonce=nonce)
            with lock:
                results.append(outcome)

        threads = [
            threading.Thread(target=run, args=("1" * 32,)),
            threading.Thread(target=run, args=("2" * 32,)),
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()

        codes = sorted(code for code, _ in results)
        self.assertEqual(codes, [0, 3], results)
        winner = next(report for code, report in results if code == 0)
        loser = next(report for code, report in results if code == 3)
        final = api.refs["refs/heads/aid-claims/AID-2026-381"]
        self.assertIn(final, {winner["candidate_sha"], loser["candidate_sha"]})
        self.assertEqual(final, winner["candidate_sha"])
        # A third attempt with a different base cannot move the ref.
        before = dict(api.refs)
        code, _ = self.claim(api, nonce="3" * 32)
        self.assertEqual(code, 3)
        self.assertEqual(api.refs, before)

    def test_principal_mismatch_is_rejected_before_any_write(self):
        api = FakeApi({"refs/heads/main": "base"})
        code, report = self.claim(api, declared_principal="mallory")
        self.assertEqual(code, 2)
        self.assertEqual(report["result"], "ERROR")
        self.assertEqual(api.create_calls, [])

    def test_invalid_id_and_manifest_path_are_rejected(self):
        api = FakeApi({"refs/heads/main": "base"})
        code, _ = self.claim(api, work_item_id="AID-26-1")
        self.assertEqual(code, 2)
        code, _ = self.claim(
            api,
            manifest_path="14-ai-development/work-items/AID-2026-999/manifest.yaml",
        )
        self.assertEqual(code, 2)
        self.assertEqual(api.create_calls, [])

    def test_claim_without_binding_target_writes_nothing(self):
        """The orphan-claim source: no PR and no issue must be refused."""
        api = FakeApi({"refs/heads/main": "base"})
        code, report = self.claim(
            api, issue_number=None, pull_request_number=None
        )
        self.assertEqual(code, 2, report)
        self.assertEqual(report["result"], "ERROR")
        self.assertTrue(
            any("immutable" in problem for problem in report["problems"]), report
        )
        self.assertNotIn("record", report)
        self.assertEqual(api.create_calls, [])
        self.assertEqual(api.blobs, {})
        self.assertEqual(api.refs, {"refs/heads/main": "base"})

    def test_pull_request_only_claim_records_the_binding(self):
        api = FakeApi({"refs/heads/main": "base"})
        code, report = self.claim(
            api, issue_number=None, pull_request_number=1843
        )
        self.assertEqual(code, 0, report)
        data = yaml.safe_load(report["record"])
        self.assertEqual(data["claim"]["pull_request_number"], 1843)
        self.assertIsNone(data["claim"]["issue_number"])

    def test_issue_only_claim_keeps_issue_origin_shape(self):
        api = FakeApi({"refs/heads/main": "base"})
        code, report = self.claim(
            api, issue_number=1532, pull_request_number=None
        )
        self.assertEqual(code, 0, report)
        data = yaml.safe_load(report["record"])
        self.assertEqual(data["claim"]["issue_number"], 1532)
        self.assertIsNone(data["claim"]["pull_request_number"])

    def test_tree_preflight_recognizes_approved_stage0_nested_proposed_id(self):
        work_item_id = "AID-2026-381"
        api = FakeApi(
            tree={
                (
                    "14-ai-development/work-items/"
                    "AID-2026-900/manifest.yaml"
                ): stage0_manifest(
                    work_item_id,
                    identifier_status=(
                        "coordinator_verified_unique_see_identifier_evidence"
                    ),
                )
            }
        )

        with self.assertRaises(claim_tool.IdAlreadyPresentInTree) as raised:
            claim_tool.check_id_absent_from_tree(
                api,
                base_sha="base",
                work_item_id=work_item_id,
            )

        self.assertIn(work_item_id, str(raised.exception))
        self.assertIn("AID-2026-900/manifest.yaml", str(raised.exception))


    def test_tree_preflight_rejects_matching_stage0_nested_id_without_identifier_status(self):
        work_item_id = "AID-2026-381"
        api = FakeApi(
            tree={
                (
                    "14-ai-development/work-items/"
                    "AID-2026-900/manifest.yaml"
                ): stage0_manifest(
                    work_item_id,
                    identifier_status=None,
                )
            }
        )

        with self.assertRaises(claim_tool.ApiError) as raised:
            claim_tool.check_id_absent_from_tree(
                api,
                base_sha="base",
                work_item_id=work_item_id,
            )

        self.assertIn("unverified STAGE_0 work_item.proposed_id", str(raised.exception))
        self.assertIn("identifier_status", str(raised.exception))
        self.assertNotIn(
            "ID_ALREADY_PRESENT_IN_BASE_TREE",
            str(raised.exception),
        )
        self.assertEqual(api.create_calls, [])


    def test_tree_preflight_rejects_matching_stage0_nested_id_with_wrong_identifier_status(self):
        work_item_id = "AID-2026-381"
        api = FakeApi(
            tree={
                (
                    "14-ai-development/work-items/"
                    "AID-2026-900/manifest.yaml"
                ): stage0_manifest(
                    work_item_id,
                    identifier_status="unverified",
                )
            }
        )

        with self.assertRaises(claim_tool.ApiError) as raised:
            claim_tool.check_id_absent_from_tree(
                api,
                base_sha="base",
                work_item_id=work_item_id,
            )

        self.assertIn("unverified STAGE_0 work_item.proposed_id", str(raised.exception))
        self.assertIn("identifier_status", str(raised.exception))
        self.assertNotIn(
            "ID_ALREADY_PRESENT_IN_BASE_TREE",
            str(raised.exception),
        )
        self.assertEqual(api.create_calls, [])


    def test_tree_preflight_preserves_flat_manifest_work_item_id_and_aid_behavior(self):
        work_item_id = "AID-2026-381"

        flat_manifests = (
            (
                "14-ai-development/work-items/"
                "AID-2026-900/manifest.yaml",
                f"work_item_id: {work_item_id}\ntitle: flat work_item_id\n",
            ),
            (
                "14-ai-development/work-items/"
                "AID-2026-901/manifest.yaml",
                f"aid: {work_item_id}\ntitle: flat aid\n",
            ),
        )

        for path, content in flat_manifests:
            with self.subTest(path=path):
                api = FakeApi(tree={path: content})

                with self.assertRaises(claim_tool.IdAlreadyPresentInTree) as raised:
                    claim_tool.check_id_absent_from_tree(
                        api,
                        base_sha="base",
                        work_item_id=work_item_id,
                    )

                self.assertIn(work_item_id, str(raised.exception))
                self.assertIn(path, str(raised.exception))

class CheckerTests(unittest.TestCase):
    def setUp(self):
        self.fixture = GitFixture()
        self.fixture.write("README.md", "base\n")
        self.base = self.fixture.commit("base")
        self.aid = "AID-2026-381"

    def tearDown(self):
        self.fixture.close()

    def head_with_manifest(self, work_item_id: str | None = None) -> str:
        work_item_id = work_item_id or self.aid
        self.fixture.write(
            f"14-ai-development/work-items/{work_item_id}/manifest.yaml",
            manifest(work_item_id),
        )
        return self.fixture.commit("add manifest")

    def run_checker(self, head: str, **kwargs) -> int:
        args = dict(
            base_ref=self.base,
            head_ref=head,
            remote=self.fixture.path,
            pull_request=None,
            verify_all=False,
            repo=self.fixture.path,
        )
        args.update(kwargs)
        return checker.check(**args)

    def test_valid_claim_passes(self):
        self.fixture.claim(self.aid, record_for(self.aid))
        head = self.head_with_manifest()
        self.assertEqual(self.run_checker(head), 0)

    def test_unclaimed_id_fails(self):
        head = self.head_with_manifest()
        self.assertEqual(self.run_checker(head), 1)

    def test_terminal_status_is_not_reusable(self):
        for status in ("ABANDONED", "EXPIRED", "MERGED"):
            with self.subTest(status=status):
                fixture = GitFixture()
                try:
                    fixture.write("README.md", "base\n")
                    base = fixture.commit("base")
                    fixture.claim(self.aid, record_for(self.aid, status=status))
                    fixture.write(
                        f"14-ai-development/work-items/{self.aid}/manifest.yaml",
                        manifest(self.aid),
                    )
                    head = fixture.commit("add manifest")
                    code = checker.check(
                        base_ref=base,
                        head_ref=head,
                        remote=fixture.path,
                        pull_request=None,
                        verify_all=False,
                        repo=fixture.path,
                    )
                    self.assertEqual(code, 1, status)
                finally:
                    fixture.close()

    def test_record_id_mismatch_is_invalid(self):
        self.fixture.claim(self.aid, record_for("AID-2026-999"))
        head = self.head_with_manifest()
        self.assertEqual(self.run_checker(head), 1)

    def test_manifest_path_mismatch_is_invalid(self):
        self.fixture.claim(
            self.aid,
            record_for(
                self.aid,
                target={"manifest_path": "14-ai-development/work-items/AID-2026-999/manifest.yaml"},
            ),
        )
        head = self.head_with_manifest()
        self.assertEqual(self.run_checker(head), 1)

    def test_pull_request_binding_mismatch_is_invalid(self):
        self.fixture.claim(
            self.aid,
            record_for(self.aid, claim={"pull_request_number": 111}),
        )
        head = self.head_with_manifest()
        self.assertEqual(
            self.run_checker(head, pull_request=222), 1
        )
        self.assertEqual(
            self.run_checker(head, pull_request=111), 0
        )

    def test_missing_record_on_claim_commit_is_invalid(self):
        self.fixture.write("other.txt", "x\n")
        sha = self.fixture.commit("claim without record")
        self.fixture.git("update-ref", f"refs/heads/aid-claims/{self.aid}", sha)
        head = self.head_with_manifest()
        self.assertEqual(self.run_checker(head), 1)

    def test_unreadable_ledger_fails_closed(self):
        head = self.head_with_manifest()
        code = checker.check(
            base_ref=self.base,
            head_ref=head,
            remote=os.path.join(self.fixture.path, "does-not-exist"),
            pull_request=None,
            verify_all=False,
            repo=self.fixture.path,
        )
        self.assertEqual(code, 2)

    def test_verify_all_requires_every_manifest_to_be_claimed(self):
        self.fixture.claim(self.aid, record_for(self.aid))
        head = self.head_with_manifest()
        self.assertEqual(self.run_checker(head, verify_all=True), 0)
        self.fixture.write(
            "14-ai-development/work-items/AID-2026-382/manifest.yaml",
            manifest("AID-2026-382"),
        )
        head2 = self.fixture.commit("second manifest")
        self.assertEqual(self.run_checker(head2, verify_all=True), 1)




class QuarantineVerdictTests(unittest.TestCase):
    """A quarantined id must not read as "no record at all" (defect 2)."""

    def setUp(self):
        self.fixture = GitFixture()
        self.fixture.write("README.md", "base\n")
        self.base = self.fixture.commit("base")
        self.aid = "AID-2026-566"

    def tearDown(self):
        self.fixture.close()

    def run_checker(self) -> tuple[int, str]:
        self.fixture.write(
            f"14-ai-development/work-items/{self.aid}/manifest.yaml",
            manifest(self.aid),
        )
        head = self.fixture.commit("add manifest")
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = checker.check(
                base_ref=self.base,
                head_ref=head,
                remote=self.fixture.path,
                pull_request=None,
                verify_all=False,
                repo=self.fixture.path,
            )
        return code, buffer.getvalue()

    def test_quarantine_is_its_own_verdict_and_still_fails(self):
        self.fixture.attest(self.aid, quarantine_for(self.aid))
        code, output = self.run_checker()
        # The direction is unchanged: a quarantined id never authorises a use.
        self.assertEqual(code, 1, output)
        self.assertIn(f"QUARANTINED {self.aid}", output)
        self.assertIn("reason=UNUSED_CLAIM_NO_PROJECTION", output)
        self.assertIn("quarantined_at=2026-12-02T10:33:57Z", output)
        self.assertIn("quarantined=1", output)
        # The whole point: it is no longer the generic unreadable-record verdict.
        self.assertNotIn(f"CLAIM_INVALID {self.aid}", output)

    def test_unreadable_record_without_attestation_stays_claim_invalid(self):
        self.fixture.write("other.txt", "x\n")
        sha = self.fixture.commit("claim without record")
        self.fixture.git("update-ref", f"refs/heads/aid-claims/{self.aid}", sha)
        self.fixture.git("reset", "-q", "--hard", "HEAD~1")
        code, output = self.run_checker()
        self.assertEqual(code, 1, output)
        self.assertIn(f"CLAIM_INVALID {self.aid}", output)
        self.assertNotIn("QUARANTINED", output)
        self.assertIn("quarantined=0", output)


class EmptyRunVerdictTests(unittest.TestCase):
    """A run that checked nothing must not print PASS (defect 3)."""

    def setUp(self):
        self.fixture = GitFixture()
        self.fixture.write("README.md", "base\n")
        self.base = self.fixture.commit("base")

    def tearDown(self):
        self.fixture.close()

    def test_empty_changed_set_is_not_applicable(self):
        self.fixture.write("docs/note.md", "no work item here\n")
        head = self.fixture.commit("unrelated")
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = checker.check(
                base_ref=self.base,
                head_ref=head,
                remote=self.fixture.path,
                pull_request=None,
                verify_all=False,
                repo=self.fixture.path,
            )
        output = buffer.getvalue()
        # Nothing to check is not a failure, but it is not a pass either.
        self.assertEqual(code, 0, output)
        self.assertIn("NOT_APPLICABLE (checked=0)", output)
        self.assertNotIn("PASS", output)
