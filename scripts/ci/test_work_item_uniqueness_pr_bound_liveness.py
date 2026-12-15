"""Liveness and cross-system parity tests for PR-bound work-item claims."""

from __future__ import annotations

import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(os.path.dirname(HERE))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import check_work_item_uniqueness as checker
from test_work_item_uniqueness_pr_bound import (
    AID,
    CLAIM_SHA,
    EVENT_ID,
    GitRemote,
    build_claim,
    publish_event,
    read_events,
    yaml_text,
)


class AClaimLivenessAndReleaseTests(unittest.TestCase):
    """CLAIM_RELEASED and ordered single-PR claim binding state machine tests."""

    WORK_ITEM_ID = "AID-2026-465"
    CLAIM_REF_SHA = "1" * 40

    def make_record(self, pull_request_number: int | None = 42) -> dict:
        return {
            "work_item_id": self.WORK_ITEM_ID,
            "status": "CLAIMED",
            "claim": {
                "principal": "oahcom",
                "actor": "oahcom",
                "issue_number": 1765,
                "pull_request_number": pull_request_number,
                "source_branch": "fix/issue-1765-claim-liveness-uniqueness",
            },
        }

    def make_event(
        self,
        pull_request: int,
        claim_ref_sha: str | None = None,
        event_type: str = "PR_BOUND",
        work_item_id: str | None = None,
        created_at: str | None = None,
    ) -> dict:
        event = {
            "event_type": event_type,
            "work_item_id": work_item_id or self.WORK_ITEM_ID,
            "related_pr": pull_request,
            "claim_ref_sha": claim_ref_sha or self.CLAIM_REF_SHA,
        }
        if created_at is not None:
            event["created_at"] = created_at
        return event

    def test_claim_released_revokes_recorded_pr_binding(self):
        record = self.make_record(pull_request_number=42)
        events = {
            self.WORK_ITEM_ID: [
                self.make_event(pull_request=42, event_type="CLAIM_RELEASED"),
            ],
        }
        self.assertFalse(
            checker.a_claim_authorises(
                record,
                42,
                events=events,
                claim_ref_sha=self.CLAIM_REF_SHA,
                pr_state_fn=lambda _pr, _repo: "CLOSED",
            )
        )

    def test_claim_released_then_pr_bound_authorises_replacement_only(self):
        record = self.make_record(pull_request_number=42)
        events = {
            self.WORK_ITEM_ID: [
                self.make_event(
                    pull_request=42,
                    event_type="CLAIM_RELEASED",
                    created_at="2026-12-12T01:00:00Z",
                ),
                self.make_event(
                    pull_request=99,
                    event_type="PR_BOUND",
                    created_at="2026-12-12T02:00:00Z",
                ),
            ],
        }
        closed_lookup = lambda _pr, _repo: "CLOSED"
        self.assertFalse(
            checker.a_claim_authorises(
                record,
                42,
                events=events,
                claim_ref_sha=self.CLAIM_REF_SHA,
                pr_state_fn=closed_lookup,
            )
        )
        self.assertTrue(
            checker.a_claim_authorises(
                record,
                99,
                events=events,
                claim_ref_sha=self.CLAIM_REF_SHA,
                pr_state_fn=closed_lookup,
            )
        )

    def test_claim_released_for_other_sha_ignored_but_mismatched_pr_fails_closed(self):
        """Unrelated claim_ref_sha is ignored; contradictory PR on same ref fails closed."""
        record = self.make_record(pull_request_number=42)
        events_other_sha = {
            self.WORK_ITEM_ID: [
                self.make_event(
                    pull_request=42,
                    claim_ref_sha="2" * 40,
                    event_type="CLAIM_RELEASED",
                ),
            ],
        }
        events_other_pr = {
            self.WORK_ITEM_ID: [
                self.make_event(pull_request=41, event_type="CLAIM_RELEASED"),
            ],
        }
        self.assertTrue(
            checker.a_claim_authorises(
                record,
                42,
                events=events_other_sha,
                claim_ref_sha=self.CLAIM_REF_SHA,
            )
        )
        self.assertFalse(
            checker.a_claim_authorises(
                record,
                42,
                events=events_other_pr,
                claim_ref_sha=self.CLAIM_REF_SHA,
            )
        )

    def test_claim_released_when_already_unbound_fails_closed(self):
        record = self.make_record(pull_request_number=42)
        events = {
            self.WORK_ITEM_ID: [
                self.make_event(
                    pull_request=42,
                    event_type="CLAIM_RELEASED",
                    created_at="2026-12-12T01:00:00Z",
                ),
                self.make_event(
                    pull_request=42,
                    event_type="CLAIM_RELEASED",
                    created_at="2026-12-12T02:00:00Z",
                ),
                self.make_event(
                    pull_request=99,
                    event_type="PR_BOUND",
                    created_at="2026-12-12T03:00:00Z",
                ),
            ],
        }
        self.assertFalse(
            checker.a_claim_authorises(
                record,
                99,
                events=events,
                claim_ref_sha=self.CLAIM_REF_SHA,
            )
        )

    def test_read_aid_claim_events_accepts_claim_released(self):
        from unittest import mock

        event_yaml = (
            "schema_version: 2\n"
            f"work_item_id: {self.WORK_ITEM_ID}\n"
            "event_type: CLAIM_RELEASED\n"
            "issue_number: 1701\n"
            "source_branch: 'feat/test'\n"
            "actor: oahcom\n"
            "created_at: '2026-12-12T00:00:00Z'\n"
            "reason: 'PR #42 closed unmerged'\n"
            "related_pr: 42\n"
            f"claim_ref_sha: '{self.CLAIM_REF_SHA}'\n"
        )
        fake_proc = subprocess.CompletedProcess(
            args=["git", "show"],
            returncode=0,
            stdout=event_yaml.encode("utf-8"),
            stderr=b"",
        )
        with unittest.mock.patch.object(checker, "run_git", return_value=fake_proc):
            parsed, problems = checker.read_aid_claim_events(
                {self.WORK_ITEM_ID: {"20261212T000000Z-rel001": "a" * 40}},
                {self.WORK_ITEM_ID: self.CLAIM_REF_SHA},
            )
        self.assertEqual(problems, [])
        self.assertEqual(len(parsed[self.WORK_ITEM_ID]), 1)
        self.assertEqual(parsed[self.WORK_ITEM_ID][0]["event_type"], "CLAIM_RELEASED")

    def test_pr_bound_transfer_revokes_reopened_predecessor_without_release(self):
        """A PR_BOUND transfer to #99 revokes #42 even if #42 is later reopened."""
        record = self.make_record(pull_request_number=42)
        events = {
            self.WORK_ITEM_ID: [
                self.make_event(
                    pull_request=99,
                    event_type="PR_BOUND",
                    created_at="2026-12-12T01:00:00Z",
                ),
            ],
        }
        closed_lookup = lambda _pr, _repo: "CLOSED"
        self.assertFalse(
            checker.a_claim_authorises(
                record,
                42,
                events=events,
                claim_ref_sha=self.CLAIM_REF_SHA,
                pr_state_fn=closed_lookup,
            )
        )
        self.assertTrue(
            checker.a_claim_authorises(
                record,
                99,
                events=events,
                claim_ref_sha=self.CLAIM_REF_SHA,
                pr_state_fn=closed_lookup,
            )
        )

    def test_claim_released_after_pr_bound_revokes_event_bound_pr(self):
        """A CLAIM_RELEASED after PR_BOUND(99) revokes #99 even if list is unordered."""
        record = self.make_record(pull_request_number=42)
        events = {
            self.WORK_ITEM_ID: [
                self.make_event(
                    pull_request=99,
                    event_type="CLAIM_RELEASED",
                    created_at="2026-12-12T02:00:00Z",
                ),
                self.make_event(
                    pull_request=99,
                    event_type="PR_BOUND",
                    created_at="2026-12-12T01:00:00Z",
                ),
            ],
        }
        closed_lookup = lambda _pr, _repo: "CLOSED"
        self.assertFalse(
            checker.a_claim_authorises(
                record,
                99,
                events=events,
                claim_ref_sha=self.CLAIM_REF_SHA,
                pr_state_fn=closed_lookup,
            )
        )
        self.assertFalse(
            checker.a_claim_authorises(
                record,
                42,
                events=events,
                claim_ref_sha=self.CLAIM_REF_SHA,
                pr_state_fn=closed_lookup,
            )
        )

    def test_competing_pr_bound_events_without_release_fail_closed(self):
        """Two PR_BOUND events without an intervening CLAIM_RELEASED fail closed."""
        record = self.make_record(pull_request_number=42)
        events = {
            self.WORK_ITEM_ID: [
                self.make_event(
                    pull_request=99,
                    event_type="PR_BOUND",
                    created_at="2026-12-12T01:00:00Z",
                ),
                self.make_event(
                    pull_request=100,
                    event_type="PR_BOUND",
                    created_at="2026-12-12T02:00:00Z",
                ),
            ],
        }
        for candidate in (42, 99, 100):
            self.assertFalse(
                checker.a_claim_authorises(
                    record,
                    candidate,
                    events=events,
                    claim_ref_sha=self.CLAIM_REF_SHA,
                )
            )



class CrossSystemClaimLivenessParityTests(unittest.TestCase):
    """System A (work_item_claim_events) and System B (work_item_claim_liveness) parity."""

    WORK_ITEM_ID = "AID-2026-465"
    CLAIM_REF_SHA = "1" * 40

    def make_record(self, pull_request_number: int | None = 42) -> dict:
        return {
            "work_item_id": self.WORK_ITEM_ID,
            "status": "CLAIMED",
            "claim": {
                "pull_request_number": pull_request_number,
                "issue_number": 1765,
                "source_branch": "work/aid-465",
            },
        }

    def make_event(
        self,
        pull_request: int,
        *,
        event_type: str = "PR_BOUND",
        created_at: str = "2026-12-12T00:00:00Z",
        event_id: str | None = None,
    ) -> dict:
        return {
            "work_item_id": self.WORK_ITEM_ID,
            "event_type": event_type,
            "related_pr": pull_request,
            "claim_ref_sha": self.CLAIM_REF_SHA,
            "schema_version": 2,
            "issue_number": 1765,
            "source_branch": "work/aid-465",
            "created_at": created_at,
            "event_id": event_id or f"{created_at}-{event_type}-{pull_request}",
        }

    def test_contradictory_claim_released_fails_closed_in_both_systems(self):
        from scripts.ci import work_item_claim_events as sys_a
        from scripts.ci import work_item_claim_liveness as sys_b

        record = self.make_record(pull_request_number=42)
        ev = self.make_event(41, event_type="CLAIM_RELEASED")
        eff_a, probs_a = sys_a.resolve_binding(
            record,
            work_item_id=self.WORK_ITEM_ID,
            claim_ref_sha=self.CLAIM_REF_SHA,
            events=[ev],
            repository="oahcom/AiMemoryBrainArchitecture",
            pr_state_fn=lambda pr, repo: "CLOSED",
        )
        eff_b = sys_b.resolve_effective_bound_pr(
            record,
            events={self.WORK_ITEM_ID: [ev]},
            claim_ref_sha=self.CLAIM_REF_SHA,
        )
        self.assertIsNone(eff_a)
        self.assertTrue(probs_a)
        self.assertIsNone(eff_b)

    def test_pr_bound_then_claim_released_revokes_event_bound_pr_in_both_systems(self):
        from scripts.ci import work_item_claim_events as sys_a
        from scripts.ci import work_item_claim_liveness as sys_b

        record = self.make_record(pull_request_number=42)
        # Intentionally unordered input list: release happens after PR_BOUND(99)
        events = [
            self.make_event(
                99,
                event_type="CLAIM_RELEASED",
                created_at="2026-12-12T02:00:00Z",
            ),
            self.make_event(
                99,
                event_type="PR_BOUND",
                created_at="2026-12-12T01:00:00Z",
            ),
        ]
        eff_a, probs_a = sys_a.resolve_binding(
            record,
            work_item_id=self.WORK_ITEM_ID,
            claim_ref_sha=self.CLAIM_REF_SHA,
            events=events,
            repository="oahcom/AiMemoryBrainArchitecture",
            pr_state_fn=lambda pr, repo: "CLOSED",
        )
        eff_b = sys_b.resolve_effective_bound_pr(
            record,
            events={self.WORK_ITEM_ID: events},
            claim_ref_sha=self.CLAIM_REF_SHA,
        )
        self.assertEqual(eff_a, -1, probs_a)
        self.assertEqual(probs_a, [])
        self.assertIsNone(eff_b)

    def test_reopened_predecessor_never_restores_authority_and_fails_closed(self):
        from scripts.ci import work_item_claim_events as sys_a
        from scripts.ci import work_item_claim_liveness as sys_b

        record = self.make_record(pull_request_number=42)
        ev = self.make_event(99, event_type="PR_BOUND")
        # Predecessor #42 reopened (state=OPEN): System A fails closed (authorizes neither),
        # System B revokes #42 (never restores predecessor authority).
        eff_a, probs_a = sys_a.resolve_binding(
            record,
            work_item_id=self.WORK_ITEM_ID,
            claim_ref_sha=self.CLAIM_REF_SHA,
            events=[ev],
            repository="oahcom/AiMemoryBrainArchitecture",
            pr_state_fn=lambda pr, repo: "OPEN" if pr == 42 else "OPEN",
        )
        self.assertIsNone(eff_a)
        self.assertTrue(probs_a)
        self.assertFalse(
            checker.a_claim_authorises(
                record,
                42,
                events={self.WORK_ITEM_ID: [ev]},
                claim_ref_sha=self.CLAIM_REF_SHA,
                pr_state_fn=lambda pr, repo: "OPEN",
            )
        )
        self.assertFalse(
            checker.a_claim_authorises(
                record,
                99,
                events={self.WORK_ITEM_ID: [ev]},
                claim_ref_sha=self.CLAIM_REF_SHA,
                pr_state_fn=lambda pr, repo: "OPEN",
            )
        )

    def test_system_b_pr_bound_transfer_enforces_closed_unmerged_predecessor(self):
        """P1-2: System B PR_BOUND transfer fails closed for OPEN, MERGED, or unavailable predecessor."""
        record = self.make_record(pull_request_number=42)
        ev = self.make_event(99, event_type="PR_BOUND", created_at="2026-12-12T01:00:00Z")
        events = {self.WORK_ITEM_ID: [ev]}

        for state in ("OPEN", "MERGED"):
            with self.subTest(predecessor_state=state):
                lookup = lambda _pr, _repo, _s=state: _s
                self.assertFalse(
                    checker.a_claim_authorises(
                        record, 99, events=events, claim_ref_sha=self.CLAIM_REF_SHA, pr_state_fn=lookup
                    )
                )
                self.assertFalse(
                    checker.a_claim_authorises(
                        record, 42, events=events, claim_ref_sha=self.CLAIM_REF_SHA, pr_state_fn=lookup
                    )
                )

        # Unavailable PR state lookup (None or raising) fails closed.
        self.assertFalse(
            checker.a_claim_authorises(
                record, 99, events=events, claim_ref_sha=self.CLAIM_REF_SHA, pr_state_fn=None
            )
        )
        def failing_lookup(_pr, _repo):
            raise RuntimeError("GitHub API unavailable")
        self.assertFalse(
            checker.a_claim_authorises(
                record, 99, events=events, claim_ref_sha=self.CLAIM_REF_SHA, pr_state_fn=failing_lookup
            )
        )

        # Only CLOSED (unmerged) predecessor allows transfer to #99.
        self.assertTrue(
            checker.a_claim_authorises(
                record,
                99,
                events=events,
                claim_ref_sha=self.CLAIM_REF_SHA,
                pr_state_fn=lambda _pr, _repo: "CLOSED",
            )
        )

    def test_system_a_and_b_full_transition_chain_parity(self):
        """P1-1: System A and System B return identical authorization across full lifecycle chains."""
        from scripts.ci import work_item_claim_events as sys_a
        from scripts.ci import work_item_claim_liveness as sys_b

        record = self.make_record(pull_request_number=42)
        scenarios = [
            (
                "chained_transfer_via_release_closed",
                [
                    self.make_event(99, event_type="PR_BOUND", created_at="2026-12-12T01:00:00Z"),
                    self.make_event(99, event_type="CLAIM_RELEASED", created_at="2026-12-12T02:00:00Z"),
                    self.make_event(100, event_type="PR_BOUND", created_at="2026-12-12T03:00:00Z"),
                ],
                {42: "CLOSED", 99: "CLOSED"},
                100,
            ),
            (
                "chained_transfer_open_event_bound_release_rejected",
                [
                    self.make_event(99, event_type="PR_BOUND", created_at="2026-12-12T01:00:00Z"),
                    self.make_event(99, event_type="CLAIM_RELEASED", created_at="2026-12-12T02:00:00Z"),
                    self.make_event(100, event_type="PR_BOUND", created_at="2026-12-12T03:00:00Z"),
                ],
                {42: "CLOSED", 99: "OPEN"},
                None,
            ),
            (
                "direct_transfer_merged_predecessor_rejected",
                [self.make_event(99, event_type="PR_BOUND", created_at="2026-12-12T01:00:00Z")],
                {42: "MERGED"},
                None,
            ),
        ]
        for name, ev_list, states, expected_pr in scenarios:
            with self.subTest(scenario=name):
                lookup = lambda pr, _repo, _st=states: _st[pr]
                eff_a, probs_a = sys_a.resolve_binding(
                    record,
                    work_item_id=self.WORK_ITEM_ID,
                    claim_ref_sha=self.CLAIM_REF_SHA,
                    events=ev_list,
                    repository="oahcom/AiMemoryBrainArchitecture",
                    pr_state_fn=lookup,
                )
                auth_a = eff_a if (not probs_a and isinstance(eff_a, int) and eff_a > 0) else None
                auth_b = sys_b.resolve_effective_bound_pr(
                    record,
                    events={self.WORK_ITEM_ID: ev_list},
                    claim_ref_sha=self.CLAIM_REF_SHA,
                    pr_state_fn=lookup,
                    repository="oahcom/AiMemoryBrainArchitecture",
                )
                self.assertEqual(auth_a, expected_pr)
                self.assertEqual(auth_b, expected_pr)


    def test_system_a_validate_record_rejects_released_claim_without_pr_bound(self):
        """P1-1: System A validate_record must reject bound==-1 for any PR until re-bound."""
        from scripts.ci import check_work_item_claims as claims_mod

        record = {
            "work_item_id": self.WORK_ITEM_ID,
            "status": "CLAIMED",
            "claim": {
                "principal": "oahcom",
                "actor": "oahcom",
                "issue_number": 1765,
                "pull_request_number": 42,
                "source_branch": "work/aid-465",
                "claimed_at": "2026-12-12T00:00:00Z",
                "updated_at": "2026-12-12T00:00:00Z",
                "expires_at": "2026-12-26T00:00:00Z",
            },
            "target": {
                "manifest_path": f"07-governance/work-items/{self.WORK_ITEM_ID}/manifest.yaml",
            },
            "provenance": {"claim_commit": "SELF"},
        }
        for candidate_pr in (42, 99):
            probs = claims_mod.validate_record(
                record,
                work_item_id=self.WORK_ITEM_ID,
                ref_sha=self.CLAIM_REF_SHA,
                pull_request=candidate_pr,
                effective_pull_request=-1,
            )
            self.assertTrue(
                any("CLAIM_RELEASED" in p for p in probs),
                f"expected CLAIM_RELEASED rejection for PR #{candidate_pr}, got {probs}",
            )
        # Post-merge push (pull_request=None) remains structural.
        push_probs = claims_mod.validate_record(
            record,
            work_item_id=self.WORK_ITEM_ID,
            ref_sha=self.CLAIM_REF_SHA,
            pull_request=None,
            effective_pull_request=-1,
        )
        self.assertFalse(any("CLAIM_RELEASED" in p for p in push_probs), push_probs)

    def test_same_second_events_and_revoked_pr_rebind_fail_closed(self) -> None:
        from scripts.ci import work_item_claim_liveness as liveness_mod
        record = {
            "status": "CLAIMED",
            "claim": {
                "pull_request_number": 42,
                "issue_number": 1765,
                "source_branch": "work/aid-465",
            },
        }
        ts_same = "2026-12-12T01:00:00Z"
        ev_bound = {
            "event_type": "PR_BOUND",
            "event_id": "20261212T010000Z-ffffffffffff",
            "work_item_id": self.WORK_ITEM_ID,
            "claim_ref_sha": self.CLAIM_REF_SHA,
            "related_pr": 42,
            "created_at": ts_same,
        }
        ev_rel = {
            "event_type": "CLAIM_RELEASED",
            "event_id": "20261212T010000Z-000000000000",
            "work_item_id": self.WORK_ITEM_ID,
            "claim_ref_sha": self.CLAIM_REF_SHA,
            "related_pr": 42,
            "created_at": ts_same,
        }
        eff, probs = liveness_mod.replay_claim_binding_events(
            record,
            work_item_id=self.WORK_ITEM_ID,
            claim_ref_sha=self.CLAIM_REF_SHA,
            events=[ev_bound, ev_rel],
            pr_state_fn=lambda pr, _repo: "CLOSED",
            repository="oahcom/AiMemoryBrainArchitecture",
        )
        self.assertIsNone(eff)
        self.assertTrue(any("same-second" in p for p in probs), probs)

        # Even with distinct timestamps, re-binding an already-released PR fails closed
        ev_bound_later = dict(ev_bound, created_at="2026-12-12T01:00:02Z", event_id="20261212T010002Z-bbbbbbbbbbbb")
        eff2, probs2 = liveness_mod.replay_claim_binding_events(
            record,
            work_item_id=self.WORK_ITEM_ID,
            claim_ref_sha=self.CLAIM_REF_SHA,
            events=[ev_rel, ev_bound_later],
            pr_state_fn=lambda pr, _repo: "CLOSED",
            repository="oahcom/AiMemoryBrainArchitecture",
        )
        self.assertIsNone(eff2)
        self.assertTrue(any("CLAIM_RELEASED" in p for p in probs2), probs2)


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


if __name__ == "__main__":
    unittest.main()
