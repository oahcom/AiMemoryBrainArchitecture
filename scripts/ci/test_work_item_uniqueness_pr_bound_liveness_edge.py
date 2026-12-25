"""Edge-case and schema-version fail-closed tests for PR-bound work-item claims."""

from __future__ import annotations

import os
import sys
import unittest
import unittest.mock

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(os.path.dirname(HERE))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import check_work_item_uniqueness as checker


class ExistingManifestAndNullBoundBProjectionTests(unittest.TestCase):
    """P1 regressions: null-bound B fallback and malformed events on existing manifests."""

    WORK_ITEM_ID = "AID-2026-465"
    CLAIM_REF_SHA = "1" * 40
    REPO = "oahcom/AiMemoryBrainArchitecture"

    def _null_bound_b_claim(self) -> dict:
        return {
            "work_item_id": self.WORK_ITEM_ID,
            "status": "CLAIMED",
            "pull_request": None,
            "repository": self.REPO,
            "reservation": {
                "ref": f"refs/heads/aid-claims/{self.WORK_ITEM_ID}",
                "ref_commit_sha": self.CLAIM_REF_SHA,
            },
        }

    def _a_record(self, pull_request_number: int | None = 42) -> dict:
        return {
            "work_item_id": self.WORK_ITEM_ID,
            "status": "CLAIMED",
            "claim": {
                "pull_request_number": pull_request_number,
                "issue_number": 1765,
                "source_branch": "work/aid-465",
            },
        }

    def test_is_own_claim_revoked_when_a_transferred_or_released(self) -> None:
        b_claim = self._null_bound_b_claim()
        a_record = self._a_record(pull_request_number=42)

        # Without events, legacy null-bound B fallback matches PR #42 on source_branch.
        self.assertTrue(
            checker.is_own_claim(
                b_claim, 42, self.REPO, a_record, "work/aid-465",
                events={}, claim_ref_sha=self.CLAIM_REF_SHA,
            )
        )

        # After PR_BOUND transfer to #99, #42 MUST be denied even with null-bound B & matching branch.
        transfer_events = {
            self.WORK_ITEM_ID: [{
                "work_item_id": self.WORK_ITEM_ID,
                "event_type": "PR_BOUND",
                "related_pr": 99,
                "claim_ref_sha": self.CLAIM_REF_SHA,
                "schema_version": 2,
                "issue_number": 1765,
                "source_branch": "work/aid-465",
                "created_at": "2026-12-12T01:00:00Z",
                "event_id": "20261212T010000Z-transfer99",
            }]
        }
        self.assertFalse(
            checker.is_own_claim(
                b_claim, 42, self.REPO, a_record, "work/aid-465",
                events=transfer_events,
                claim_ref_sha=self.CLAIM_REF_SHA,
                pr_state_fn=lambda _pr, _repo: "CLOSED",
            )
        )

        # After CLAIM_RELEASED on #42, #42 MUST be denied even with null-bound B & matching branch.
        release_events = {
            self.WORK_ITEM_ID: [{
                "work_item_id": self.WORK_ITEM_ID,
                "event_type": "CLAIM_RELEASED",
                "related_pr": 42,
                "claim_ref_sha": self.CLAIM_REF_SHA,
                "schema_version": 2,
                "issue_number": 1765,
                "source_branch": "work/aid-465",
                "created_at": "2026-12-12T01:00:00Z",
                "event_id": "20261212T010000Z-release42",
            }]
        }
        self.assertFalse(
            checker.is_own_claim(
                b_claim, 42, self.REPO, a_record, "work/aid-465",
                events=release_events,
                claim_ref_sha=self.CLAIM_REF_SHA,
                pr_state_fn=lambda _pr, _repo: "CLOSED",
            )
        )

        # Malformed event evidence for the AID MUST also fail closed in is_own_claim.
        self.assertFalse(
            checker.is_own_claim(
                b_claim, 42, self.REPO, a_record, "work/aid-465",
                events={},
                claim_ref_sha=self.CLAIM_REF_SHA,
                event_problems_by_id={
                    self.WORK_ITEM_ID: [f"CLAIM_EVENT_INVALID {self.WORK_ITEM_ID}/bad: corrupt"]
                },
            )
        )

    def test_fractional_vs_whole_second_created_at_ordering(self) -> None:
        from scripts.ci import work_item_claim_liveness as liveness

        a_record = self._a_record(pull_request_number=42)
        # Whole-second release happens BEFORE fractional-second PR_BOUND transfer.
        # Raw lexicographical string sort would invert them because '.' < 'Z'.
        events = [
            {
                "work_item_id": self.WORK_ITEM_ID,
                "event_type": "PR_BOUND",
                "related_pr": 99,
                "claim_ref_sha": self.CLAIM_REF_SHA,
                "schema_version": 2,
                "issue_number": 1765,
                "source_branch": "work/aid-465",
                "created_at": "2026-12-12T01:00:00.500Z",
                "event_id": "ev-fractional-bind-99",
            },
            {
                "work_item_id": self.WORK_ITEM_ID,
                "event_type": "CLAIM_RELEASED",
                "related_pr": 42,
                "claim_ref_sha": self.CLAIM_REF_SHA,
                "schema_version": 2,
                "issue_number": 1765,
                "source_branch": "work/aid-465",
                "created_at": "2026-12-12T01:00:00Z",
                "event_id": "ev-whole-release-42",
            },
        ]
        effective_pr, problems = liveness.replay_claim_binding_events(
            a_record,
            work_item_id=self.WORK_ITEM_ID,
            claim_ref_sha=self.CLAIM_REF_SHA,
            events=events,
            pr_state_fn=lambda pr, _repo: "CLOSED" if pr == 42 else "OPEN",
            repository=self.REPO,
        )
        self.assertEqual(problems, [])
        self.assertEqual(effective_pr, 99)

        # Equivalent UTC instants with 'Z' vs '+00:00' MUST fail closed as ambiguous.
        same_instant_events = [
            dict(events[1], created_at="2026-12-12T01:00:00Z"),
            dict(events[0], created_at="2026-12-12T01:00:00+00:00"),
        ]
        amb_pr, amb_problems = liveness.replay_claim_binding_events(
            a_record,
            work_item_id=self.WORK_ITEM_ID,
            claim_ref_sha=self.CLAIM_REF_SHA,
            events=same_instant_events,
            pr_state_fn=lambda pr, _repo: "CLOSED" if pr == 42 else "OPEN",
            repository=self.REPO,
        )
        self.assertIsNone(amb_pr)
        self.assertTrue(any("ambiguous same-second" in msg for msg in amb_problems))

    def test_is_own_claim_explicit_b_binding_does_not_bypass_a_revocation(self) -> None:
        stale_b_claim = {
            "work_item_id": self.WORK_ITEM_ID,
            "status": "CLAIMED",
            "repository": self.REPO,
            "pull_request": 42,
            "reservation": {"ref": f"refs/heads/aid-claims/{self.WORK_ITEM_ID}"},
        }
        a_record = self._a_record(pull_request_number=42)

        # Still active with no revoking events -> own claim.
        self.assertTrue(
            checker.is_own_claim(
                stale_b_claim, 42, self.REPO, a_record, "work/aid-465",
                events={}, claim_ref_sha=self.CLAIM_REF_SHA,
            )
        )

        # Stale B-registry row MUST NOT bypass A-side CLAIM_RELEASED revocation.
        release_events = {
            self.WORK_ITEM_ID: [{
                "work_item_id": self.WORK_ITEM_ID,
                "event_type": "CLAIM_RELEASED",
                "related_pr": 42,
                "claim_ref_sha": self.CLAIM_REF_SHA,
                "schema_version": 2,
                "issue_number": 1765,
                "source_branch": "work/aid-465",
                "created_at": "2026-12-12T01:00:00Z",
                "event_id": "20261212T010000Z-release42",
            }]
        }
        self.assertFalse(
            checker.is_own_claim(
                stale_b_claim, 42, self.REPO, a_record, "work/aid-465",
                events=release_events,
                claim_ref_sha=self.CLAIM_REF_SHA,
                pr_state_fn=lambda _pr, _repo: "CLOSED",
            )
        )

        # Stale B-registry row MUST NOT bypass A-side PR_BOUND transfer to another PR.
        transfer_events = {
            self.WORK_ITEM_ID: [{
                "work_item_id": self.WORK_ITEM_ID,
                "event_type": "PR_BOUND",
                "related_pr": 99,
                "claim_ref_sha": self.CLAIM_REF_SHA,
                "schema_version": 2,
                "issue_number": 1765,
                "source_branch": "work/aid-465",
                "created_at": "2026-12-12T01:00:00.250Z",
                "event_id": "20261212T010000Z-transfer99",
            }]
        }
        self.assertFalse(
            checker.is_own_claim(
                stale_b_claim, 42, self.REPO, a_record, "work/aid-465",
                events=transfer_events,
                claim_ref_sha=self.CLAIM_REF_SHA,
                pr_state_fn=lambda _pr, _repo: "CLOSED",
            )
        )

        # Malformed event evidence MUST also fail closed for explicit B bindings.
        self.assertFalse(
            checker.is_own_claim(
                stale_b_claim, 42, self.REPO, a_record, "work/aid-465",
                events={},
                claim_ref_sha=self.CLAIM_REF_SHA,
                event_problems_by_id={
                    self.WORK_ITEM_ID: [f"CLAIM_EVENT_INVALID {self.WORK_ITEM_ID}/bad: corrupt"]
                },
            )
        )

    def test_existing_manifest_edit_fails_closed_on_malformed_event_and_revoked_b_fallback(self) -> None:
        manifest_path = f"14-ai-development/work-items/{self.WORK_ITEM_ID}/manifest.yaml"
        base_map = {self.WORK_ITEM_ID: [manifest_path]}
        head_map = {self.WORK_ITEM_ID: [manifest_path]}
        b_claim = self._null_bound_b_claim()
        a_record = self._a_record(pull_request_number=42)

        # Case 1: Malformed event for AID-2026-465 must fail closed on existing-manifest modification.
        with (
            unittest.mock.patch.object(checker, "resolve_commit", side_effect=["base_sha", "head_sha"]),
            unittest.mock.patch.object(checker, "git", return_value=""),
            unittest.mock.patch.object(checker, "blob_at", return_value=None),
            unittest.mock.patch.object(checker, "build_id_map", side_effect=[(base_map, []), (head_map, [])]),
            unittest.mock.patch.object(checker, "load_authoritative_registry", return_value=([b_claim], "origin/work-item-claims")),
            unittest.mock.patch.object(checker, "list_aid_claim_refs", return_value={self.WORK_ITEM_ID: self.CLAIM_REF_SHA}),
            unittest.mock.patch.object(checker, "fetch_aid_claim_refs", return_value=None),
            unittest.mock.patch.object(checker, "list_aid_event_refs", return_value={self.WORK_ITEM_ID: {"bad": "2" * 40}}),
            unittest.mock.patch.object(checker, "fetch_aid_event_refs", return_value=None),
            unittest.mock.patch.object(
                checker,
                "read_aid_claim_events",
                return_value=({}, [f"CLAIM_EVENT_INVALID {self.WORK_ITEM_ID}/bad: corrupt payload"]),
            ),
            unittest.mock.patch.object(checker, "read_aid_claim_records", return_value=({self.WORK_ITEM_ID: a_record}, [])),
            unittest.mock.patch.object(checker, "changed_manifest_paths", return_value=[("M", manifest_path, manifest_path)]),
        ):
            rc = checker.check(
                "base", "head",
                registry_ref="origin/work-item-claims",
                remote="origin",
                pull_request=42,
                repository=self.REPO,
                pull_request_head_ref="work/aid-465",
            )
            self.assertEqual(rc, 1)

        # Case 2: CLAIM_RELEASED on #42 revokes existing-manifest edit even when B is null-bound & branch matches.
        release_events = {
            self.WORK_ITEM_ID: [{
                "work_item_id": self.WORK_ITEM_ID,
                "event_type": "CLAIM_RELEASED",
                "related_pr": 42,
                "claim_ref_sha": self.CLAIM_REF_SHA,
                "schema_version": 2,
                "issue_number": 1765,
                "source_branch": "work/aid-465",
                "created_at": "2026-12-12T01:00:00Z",
                "event_id": "20261212T010000Z-release42",
            }]
        }
        with (
            unittest.mock.patch.object(checker, "resolve_commit", side_effect=["base_sha", "head_sha"]),
            unittest.mock.patch.object(checker, "git", return_value=""),
            unittest.mock.patch.object(checker, "blob_at", return_value=None),
            unittest.mock.patch.object(checker, "build_id_map", side_effect=[(base_map, []), (head_map, [])]),
            unittest.mock.patch.object(checker, "load_authoritative_registry", return_value=([b_claim], "origin/work-item-claims")),
            unittest.mock.patch.object(checker, "list_aid_claim_refs", return_value={self.WORK_ITEM_ID: self.CLAIM_REF_SHA}),
            unittest.mock.patch.object(checker, "fetch_aid_claim_refs", return_value=None),
            unittest.mock.patch.object(checker, "list_aid_event_refs", return_value={self.WORK_ITEM_ID: {"rel": "3" * 40}}),
            unittest.mock.patch.object(checker, "fetch_aid_event_refs", return_value=None),
            unittest.mock.patch.object(checker, "read_aid_claim_events", return_value=(release_events, [])),
            unittest.mock.patch.object(checker, "read_aid_claim_records", return_value=({self.WORK_ITEM_ID: a_record}, [])),
            unittest.mock.patch.object(checker, "changed_manifest_paths", return_value=[("M", manifest_path, manifest_path)]),
        ):
            rc = checker.check(
                "base", "head",
                registry_ref="origin/work-item-claims",
                remote="origin",
                pull_request=42,
                repository=self.REPO,
                pull_request_head_ref="work/aid-465",
            )
            self.assertEqual(rc, 1)



class SchemaVersionFailClosedTests(unittest.TestCase):
    """Ensure non-int / bool / out-of-range schema_version never bypasses v2 identity checks."""

    def test_event_matches_claim_identity_rejects_bool_and_invalid_versions(self) -> None:
        from scripts.ci.work_item_claim_liveness import event_matches_claim_identity

        claim = {"issue_number": 1765, "source_branch": "work/aid-465"}
        for bad_version in (True, False, 0, -1, 3, "1", "2", 1.0, None):
            event = {
                "schema_version": bad_version,
                "issue_number": 9999,
                "source_branch": "work/other",
            }
            self.assertFalse(
                event_matches_claim_identity(event, claim),
                f"schema_version={bad_version!r} must fail closed",
            )
        # v2 issue_number bool vs int 1, missing key, and non-positive/non-int values must fail closed
        self.assertFalse(
            event_matches_claim_identity(
                {"schema_version": 2, "issue_number": True, "source_branch": "work/aid-465"},
                {"issue_number": 1, "source_branch": "work/aid-465"},
            )
        )
        self.assertFalse(
            event_matches_claim_identity(
                {"schema_version": 2, "source_branch": "work/aid-465"},
                {"source_branch": "work/aid-465"},
            )
        )
        for bad_issue in (0, -1, 1.0, "1765", True, False):
            self.assertFalse(
                event_matches_claim_identity(
                    {"schema_version": 2, "issue_number": bad_issue, "source_branch": "work/aid-465"},
                    {"issue_number": bad_issue, "source_branch": "work/aid-465"},
                )
            )
        # Valid v1 legacy and v2 matching remain allowed
        self.assertTrue(event_matches_claim_identity({"schema_version": 1}, claim))
        self.assertTrue(
            event_matches_claim_identity(
                {"schema_version": 2, "issue_number": 1765, "source_branch": "work/aid-465"},
                claim,
            )
        )

    def test_event_values_valid_and_validate_record_reject_bool_schema_version(self) -> None:
        from scripts.ci import check_work_item_claims as claims_checker
        from scripts.ci import work_item_claim_events as claim_events

        base_event = {
            "work_item_id": "AID-2026-465",
            "event_type": "PR_BOUND",
            "actor": "oahcom",
            "created_at": "2026-12-12T00:00:00Z",
            "reason": "bind",
            "related_pr": 42,
            "claim_ref_sha": "a" * 40,
            "event_id": "ev1",
        }
        for bad_version in (True, False, 0, 1.0, "1", 3):
            ev = dict(base_event, schema_version=bad_version)
            self.assertFalse(claim_events._event_values_valid(ev, "ev1"))
        self.assertTrue(claim_events._event_values_valid(dict(base_event, schema_version=1), "ev1"))

        bad_record = {
            "schema_version": True,
            "work_item_id": "AID-2026-465",
            "status": "CLAIMED",
            "claim": {
                "principal": "u",
                "actor": "oahcom",
                "created_at": "2026-12-12T00:00:00Z",
                "expires_at": "2026-12-19T00:00:00Z",
                "nonce": "n",
            },
        }
        problems = claims_checker.validate_record(
            bad_record, work_item_id="AID-2026-465", ref_sha="a" * 40, pull_request=42
        )
        self.assertTrue(any("schema_version" in msg for msg in problems))

    def test_read_aid_claim_events_rejects_yaml_bool_schema_version(self) -> None:
        from scripts.ci import work_item_claim_refs as uniq_claims

        yaml_body = (
            "schema_version: true\n"
            "work_item_id: AID-2026-465\n"
            "event_type: PR_BOUND\n"
            "actor: oahcom\n"
            "created_at: 2026-12-12T00:00:00Z\n"
            "reason: bind\n"
            "related_pr: 42\n"
            "claim_ref_sha: " + ("a" * 40) + "\n"
        )
        fake_res = unittest.mock.Mock(returncode=0, stdout=yaml_body.encode("utf-8"), stderr=b"")
        with unittest.mock.patch.object(uniq_claims, "_active_run_git", return_value=lambda *a, **kw: fake_res):
            parsed, problems = uniq_claims.read_aid_claim_events(
                {"AID-2026-465": {"ev1": "b" * 40}},
                {"AID-2026-465": "a" * 40},
            )
        self.assertEqual(parsed, {})
        self.assertTrue(problems)



class SingleEventTimestampAndReleaseIdentityTests(unittest.TestCase):
    """Fail-closed tests for single-event invalid calendar dates and CLAIM_RELEASED identity mismatches."""

    WORK_ITEM_ID = "AID-2026-465"
    CLAIM_SHA = "a" * 40

    def test_single_event_invalid_calendar_date_rejected_by_refs_and_liveness(self) -> None:
        from scripts.ci import work_item_claim_liveness as liveness
        from scripts.ci import work_item_claim_refs as uniq_claims

        # System B: read_aid_claim_events must reject impossible calendar date 2026-99-99T99:99:99Z
        bad_yaml = (
            "schema_version: 2\n"
            f"work_item_id: {self.WORK_ITEM_ID}\n"
            "event_type: PR_BOUND\n"
            "actor: oahcom\n"
            "created_at: \"2026-99-99T99:99:99Z\"\n"
            "reason: bind\n"
            "related_pr: 99\n"
            f"claim_ref_sha: {self.CLAIM_SHA}\n"
            "issue_number: 1765\n"
            "source_branch: work/aid-465\n"
        )
        fake_res = unittest.mock.Mock(returncode=0, stdout=bad_yaml, stderr="")
        with unittest.mock.patch.object(uniq_claims, "_active_run_git", return_value=lambda *a, **kw: fake_res):
            parsed, problems = uniq_claims.read_aid_claim_events(
                {self.WORK_ITEM_ID: {"ev-bad-date": "b" * 40}},
                {self.WORK_ITEM_ID: self.CLAIM_SHA},
            )
        self.assertEqual(parsed, {})
        self.assertTrue(any("CLAIM_EVENT_INVALID" in p for p in problems), problems)

        # Liveness state machine: single PR_BOUND event with impossible calendar date must fail closed
        record = {
            "work_item_id": self.WORK_ITEM_ID,
            "status": "CLAIMED",
            "claim": {
                "pull_request_number": 42,
                "issue_number": 1765,
                "source_branch": "work/aid-465",
            },
        }
        single_bad_event = [{
            "work_item_id": self.WORK_ITEM_ID,
            "event_type": "PR_BOUND",
            "related_pr": 99,
            "claim_ref_sha": self.CLAIM_SHA,
            "schema_version": 2,
            "issue_number": 1765,
            "source_branch": "work/aid-465",
            "created_at": "2026-99-99T99:99:99Z",
            "event_id": "ev-single-bad",
        }]
        eff_pr, live_problems = liveness.replay_claim_binding_events(
            record,
            work_item_id=self.WORK_ITEM_ID,
            claim_ref_sha=self.CLAIM_SHA,
            events=single_bad_event,
            pr_state_fn=lambda pr, repo: "CLOSED",
        )
        self.assertIsNone(eff_pr)
        self.assertTrue(any("invalid created_at" in p for p in live_problems), live_problems)

    def test_claim_released_identity_mismatch_fails_closed_in_system_a_and_b(self) -> None:
        from scripts.ci import work_item_claim_events as claim_events
        from scripts.ci import work_item_claim_liveness as liveness
        from scripts.ci import work_item_claim_refs as uniq_claims

        record = {
            "work_item_id": self.WORK_ITEM_ID,
            "status": "CLAIMED",
            "claim": {
                "pull_request_number": 42,
                "issue_number": 1765,
                "source_branch": "work/aid-465",
            },
        }
        # System A: read_claim_events must report an integrity problem on identity-mismatched CLAIM_RELEASED
        mismatch_yaml = (
            "schema_version: 2\n"
            f"work_item_id: {self.WORK_ITEM_ID}\n"
            "event_type: CLAIM_RELEASED\n"
            "actor: oahcom\n"
            "created_at: \"2026-12-12T01:00:00Z\"\n"
            "reason: release\n"
            "related_pr: 42\n"
            f"claim_ref_sha: {self.CLAIM_SHA}\n"
            "issue_number: 9999\n"
            "source_branch: work/aid-465\n"
        )
        ok_res = unittest.mock.Mock(returncode=0, stdout=mismatch_yaml, stderr="")
        bound, sys_a_problems = claim_events.read_claim_events(
            {self.WORK_ITEM_ID: {"ev-rel-mismatch": "c" * 40}},
            self.WORK_ITEM_ID,
            self.CLAIM_SHA,
            record,
            try_git_fn=lambda *args: ok_res,
            event_matches_claim_identity_fn=liveness.event_matches_claim_identity,
        )
        self.assertEqual(bound, [])
        self.assertTrue(any("CLAIM_RELEASED contradicts claim identity" in p for p in sys_a_problems), sys_a_problems)

        # System B: replay_claim_binding_events & a_claim_authorises must fail closed (not authorise #42)
        mismatch_event = {
            "work_item_id": self.WORK_ITEM_ID,
            "event_type": "CLAIM_RELEASED",
            "related_pr": 42,
            "claim_ref_sha": self.CLAIM_SHA,
            "schema_version": 2,
            "issue_number": 1765,
            "source_branch": "work/wrong-branch",
            "created_at": "2026-12-12T01:00:00Z",
            "event_id": "ev-rel-wrong-branch",
        }
        eff_pr, live_problems = liveness.replay_claim_binding_events(
            record,
            work_item_id=self.WORK_ITEM_ID,
            claim_ref_sha=self.CLAIM_SHA,
            events=[mismatch_event],
            pr_state_fn=lambda pr, repo: "CLOSED",
        )
        self.assertIsNone(eff_pr)
        self.assertTrue(any("CLAIM_RELEASED" in p and "contradicts claim identity" in p for p in live_problems), live_problems)
        self.assertFalse(
            uniq_claims.a_claim_authorises(
                record,
                42,
                events={self.WORK_ITEM_ID: [mismatch_event]},
                claim_ref_sha=self.CLAIM_SHA,
                pr_state_fn=lambda pr, repo: "CLOSED",
            )
        )

    def test_claim_released_with_mismatched_issue_number_is_rejected(self) -> None:
        from scripts.ci import work_item_claim_liveness as liveness
        from scripts.ci import work_item_claim_refs as uniq_claims

        record = {
            "work_item_id": self.WORK_ITEM_ID,
            "status": "CLAIMED",
            "claim": {
                "pull_request_number": 42,
                "issue_number": 1765,
                "source_branch": "work/demo",
            },
        }
        mismatch_issue_event = {
            "work_item_id": self.WORK_ITEM_ID,
            "event_type": "CLAIM_RELEASED",
            "related_pr": 42,
            "claim_ref_sha": self.CLAIM_SHA,
            "schema_version": 2,
            "issue_number": 9999,
            "source_branch": "work/demo",
            "created_at": "2026-12-12T01:00:00Z",
            "event_id": "ev-rel-wrong-issue",
        }
        eff_pr, live_problems = liveness.replay_claim_binding_events(
            record,
            work_item_id=self.WORK_ITEM_ID,
            claim_ref_sha=self.CLAIM_SHA,
            events=[mismatch_issue_event],
            pr_state_fn=lambda pr, repo: "CLOSED",
        )
        self.assertIsNone(eff_pr)
        self.assertTrue(any("CLAIM_RELEASED" in p and "contradicts claim identity" in p for p in live_problems), live_problems)
        self.assertFalse(
            uniq_claims.a_claim_authorises(
                record,
                42,
                events={self.WORK_ITEM_ID: [mismatch_issue_event]},
                claim_ref_sha=self.CLAIM_SHA,
                pr_state_fn=lambda pr, repo: "CLOSED",
            )
        )


if __name__ == "__main__":
    unittest.main()
