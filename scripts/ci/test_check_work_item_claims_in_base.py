#!/usr/bin/env python3
"""Unit tests for in-base claim-event resolution in check_work_item_claims.py.

Pins the root-cause fix for the ``if in_base:`` branch: existing base-tree work
items whose claims were transferred via ``PR_BOUND`` (or released via
``CLAIM_RELEASED``) must resolve their effective pull request through
``read_claim_events()`` + ``resolve_binding()`` instead of reading
``record["claim"]`` directly.
"""
from __future__ import annotations

import contextlib
import io
import os
import sys
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import check_work_item_claims as checker  # noqa: E402
from test_claim_work_item_id import GitFixture, manifest, record_for  # noqa: E402


class InBaseClaimEventResolutionTests(unittest.TestCase):
    """Verify claim-event resolution when the work-item ID is already on base."""

    AID = "AID-2026-551"
    OLD_PR = 1933
    NEW_PR = 1963
    TOUCHING_PR = 2988
    ITEM = "14-ai-development/work-items"
    REPO = "oahcom/AiMemoryBrainArchitecture"

    def setUp(self) -> None:
        self.fixture = GitFixture()
        self.fixture.write("README.md", "base\n")
        self.base = self.fixture.commit("base")

    def tearDown(self) -> None:
        self.fixture.close()

    def _setup_base_and_touch(self, claim: dict) -> tuple[str, str]:
        """Put AID on base, create claim ref, then edit the manifest on head."""
        self.fixture.write(
            f"{self.ITEM}/{self.AID}/manifest.yaml", manifest(self.AID)
        )
        self.fixture.write(
            f"{self.ITEM}/INDEX.md",
            f"| [{self.AID}]({self.AID}/manifest.yaml) | t |\n",
        )
        self.base = self.fixture.commit("base owns AID")
        claim_sha = self.fixture.claim(self.AID, record_for(self.AID, claim=claim))
        self.fixture.write(
            f"{self.ITEM}/{self.AID}/manifest.yaml",
            manifest(self.AID) + "note: refreshed\n",
        )
        head = self.fixture.commit("touch existing manifest")
        return claim_sha, head

    def _event(
        self,
        event_id: str,
        related_pr: int,
        claim_sha: str,
        event_type: str = "PR_BOUND",
    ) -> dict:
        pfx = event_id.split("-", 1)[0]
        created_at = (
            f"{pfx[0:4]}-{pfx[4:6]}-{pfx[6:8]}T{pfx[9:11]}:{pfx[11:13]}:{pfx[13:15]}Z"
            if len(pfx) == 16 and pfx[8] == "T" and pfx[15] == "Z"
            else "2026-12-01T10:00:00Z"
        )
        event = {
            "schema_version": 2 if event_type == "CLAIM_RELEASED" else 1,
            "event_type": event_type,
            "event_id": event_id,
            "work_item_id": self.AID,
            "actor": "oahcom",
            "created_at": created_at,
            "reason": "SALVAGE carrier replaces closed predecessor",
            "related_pr": related_pr,
            "claim_ref_sha": claim_sha,
            "repository": self.REPO,
        }
        if event_type == "CLAIM_RELEASED":
            event["issue_number"] = 1
            event["source_branch"] = "work/x"
        return event

    def _check(self, head: str, **overrides) -> tuple[int, str]:
        kwargs = dict(
            base_ref=self.base,
            head_ref=head,
            remote=self.fixture.path,
            pull_request=self.TOUCHING_PR,
            verify_all=False,
            repo=self.fixture.path,
            repository=self.REPO,
        )
        kwargs.update(overrides)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = checker.check(**kwargs)
        return code, buf.getvalue()

    def test_pr_bound_closed_unmerged_1933_to_merged_1963_is_historical(self) -> None:
        """Exact AID-2026-551 scenario: #1933 CLOSED -> PR_BOUND #1963 MERGED."""
        claim_sha, head = self._setup_base_and_touch(
            {"pull_request_number": self.OLD_PR}
        )
        self.fixture.write_event(
            self.AID,
            "20261201T100000Z-aaaa1111bbbb",
            self._event("20261201T100000Z-aaaa1111bbbb", self.NEW_PR, claim_sha),
        )
        code, output = self._check(
            head, pr_states={self.OLD_PR: "CLOSED", self.NEW_PR: "MERGED"}
        )
        self.assertEqual(code, 0, output)
        self.assertIn("HISTORICAL_CLAIM 1", output)
        self.assertNotIn("CLAIM_TREE_MISMATCH", output)

    def test_pr_bound_transferred_to_open_pr_still_fails_tree_mismatch(self) -> None:
        claim_sha, head = self._setup_base_and_touch(
            {"pull_request_number": self.OLD_PR}
        )
        self.fixture.write_event(
            self.AID,
            "20261201T100000Z-aaaa1111cccc",
            self._event("20261201T100000Z-aaaa1111cccc", self.NEW_PR, claim_sha),
        )
        code, output = self._check(
            head, pr_states={self.OLD_PR: "CLOSED", self.NEW_PR: "OPEN"}
        )
        self.assertEqual(code, 1, output)
        self.assertIn("CLAIM_TREE_MISMATCH", output)
        self.assertIn(f"pull request #{self.NEW_PR} still holds it (state=OPEN)", output)

    def test_pr_bound_from_open_predecessor_fails_claim_invalid(self) -> None:
        claim_sha, head = self._setup_base_and_touch(
            {"pull_request_number": self.OLD_PR}
        )
        self.fixture.write_event(
            self.AID,
            "20261201T100000Z-aaaa1111dddd",
            self._event("20261201T100000Z-aaaa1111dddd", self.NEW_PR, claim_sha),
        )
        code, output = self._check(
            head, pr_states={self.OLD_PR: "OPEN", self.NEW_PR: "MERGED"}
        )
        self.assertEqual(code, 1, output)
        self.assertIn("CLAIM_INVALID", output)
        self.assertIn("is not authorised", output)

    def test_pr_bound_from_merged_predecessor_fails_claim_invalid(self) -> None:
        claim_sha, head = self._setup_base_and_touch(
            {"pull_request_number": self.OLD_PR}
        )
        self.fixture.write_event(
            self.AID,
            "20261201T100000Z-aaaa1111eeee",
            self._event("20261201T100000Z-aaaa1111eeee", self.NEW_PR, claim_sha),
        )
        code, output = self._check(
            head, pr_states={self.OLD_PR: "MERGED", self.NEW_PR: "MERGED"}
        )
        self.assertEqual(code, 1, output)
        self.assertIn("CLAIM_INVALID", output)
        self.assertIn("is not authorised", output)

    def test_duplicate_pr_bound_events_fail_claim_invalid(self) -> None:
        claim_sha, head = self._setup_base_and_touch(
            {"pull_request_number": self.OLD_PR}
        )
        self.fixture.write_event(
            self.AID,
            "20261201T100000Z-dup111111111",
            self._event("20261201T100000Z-dup111111111", self.NEW_PR, claim_sha),
        )
        self.fixture.write_event(
            self.AID,
            "20261201T100001Z-dup222222222",
            self._event("20261201T100001Z-dup222222222", self.NEW_PR + 1, claim_sha),
        )
        code, output = self._check(
            head,
            pr_states={
                self.OLD_PR: "CLOSED",
                self.NEW_PR: "MERGED",
                self.NEW_PR + 1: "MERGED",
            },
        )
        self.assertEqual(code, 1, output)
        self.assertIn("CLAIM_INVALID", output)
        self.assertIn("2 PR_BOUND events", output)

    def test_malformed_event_fails_claim_invalid(self) -> None:
        claim_sha, head = self._setup_base_and_touch(
            {"pull_request_number": self.OLD_PR}
        )
        broken = self._event("20261201T100000Z-bad000000000", self.NEW_PR, claim_sha)
        broken.pop("reason")
        self.fixture.write_event(self.AID, "20261201T100000Z-bad000000000", broken)
        code, output = self._check(
            head, pr_states={self.OLD_PR: "CLOSED", self.NEW_PR: "MERGED"}
        )
        self.assertEqual(code, 1, output)
        self.assertIn("CLAIM_INVALID", output)
        self.assertIn("missing reason", output)

    def test_claim_released_without_replacement_fails_claim_unverified(self) -> None:
        claim_sha, head = self._setup_base_and_touch(
            {"pull_request_number": self.OLD_PR}
        )
        self.fixture.write_event(
            self.AID,
            "20261201T100000Z-rel111111111",
            self._event(
                "20261201T100000Z-rel111111111",
                self.OLD_PR,
                claim_sha,
                event_type="CLAIM_RELEASED",
            ),
        )
        code, output = self._check(head, pr_states={self.OLD_PR: "CLOSED"})
        self.assertEqual(code, 1, output)
        self.assertIn("CLAIM_UNVERIFIED", output)
        self.assertIn("released with no replacement", output)

    def test_claim_released_then_rebound_to_merged_pr_is_historical(self) -> None:
        claim_sha, head = self._setup_base_and_touch(
            {"pull_request_number": self.OLD_PR}
        )
        self.fixture.write_event(
            self.AID,
            "20261201T100000Z-rel222222222",
            self._event(
                "20261201T100000Z-rel222222222",
                self.OLD_PR,
                claim_sha,
                event_type="CLAIM_RELEASED",
            ),
        )
        self.fixture.write_event(
            self.AID,
            "20261201T100001Z-bnd222222222",
            self._event(
                "20261201T100001Z-bnd222222222",
                self.NEW_PR,
                claim_sha,
                event_type="PR_BOUND",
            ),
        )
        code, output = self._check(
            head, pr_states={self.OLD_PR: "CLOSED", self.NEW_PR: "MERGED"}
        )
        self.assertEqual(code, 0, output)
        self.assertIn("HISTORICAL_CLAIM 1", output)

    def test_unreadable_predecessor_state_fails_claim_unverified(self) -> None:
        claim_sha, head = self._setup_base_and_touch(
            {"pull_request_number": self.OLD_PR}
        )
        self.fixture.write_event(
            self.AID,
            "20261201T100000Z-inc111111111",
            self._event("20261201T100000Z-inc111111111", self.NEW_PR, claim_sha),
        )
        code, output = self._check(head, repository=None, pr_states={})
        self.assertEqual(code, 1, output)
        self.assertIn("CLAIM_UNVERIFIED", output)
        self.assertNotIn("CLAIM_INVALID", output)

    def test_boolean_pull_request_number_is_rejected(self) -> None:
        _claim_sha, head = self._setup_base_and_touch({"pull_request_number": True})
        code, output = self._check(head, pr_states={1: "MERGED"})
        self.assertEqual(code, 1, output)
        self.assertIn("CLAIM_INVALID", output)

    def test_boolean_recorded_pr_cannot_bypass_pr_bound_for_pr_1(self) -> None:
        """Regression: True == 1 in Python must not bypass resolve_binding()."""
        claim_sha, head = self._setup_base_and_touch({"pull_request_number": True})
        self.fixture.write_event(
            self.AID,
            "20261201T100000Z-bool11111111",
            self._event("20261201T100000Z-bool11111111", 1, claim_sha),
        )
        code, output = self._check(head, pr_states={1: "MERGED"})
        self.assertEqual(code, 1, output)
        self.assertIn("CLAIM_INVALID", output)
        self.assertIn("not a positive integer", output)

    def test_mismatched_claim_ref_sha_event_is_ignored(self) -> None:
        _claim_sha, head = self._setup_base_and_touch(
            {"pull_request_number": self.OLD_PR}
        )
        self.fixture.write_event(
            self.AID,
            "20261201T100000Z-sha999999999",
            self._event("20261201T100000Z-sha999999999", self.NEW_PR, "0" * 40),
        )
        code, output = self._check(
            head, pr_states={self.OLD_PR: "CLOSED", self.NEW_PR: "MERGED"}
        )
        self.assertEqual(code, 1, output)
        self.assertIn("CLAIM_TREE_MISMATCH", output)
        self.assertIn(f"pull request #{self.OLD_PR} still holds it (state=CLOSED)", output)



class PrStateFailClosedTests(unittest.TestCase):
    """P1 regression: pr_state() must fail closed (Incomplete) on missing/unknown state."""

    def _call_with_payload(self, payload: object) -> str:
        with (
            mock.patch.object(checker, "_PR_STATES", None),
            mock.patch.object(checker, "_token", return_value="tok"),
            mock.patch.object(checker, "_api", return_value=payload),
        ):
            return checker.pr_state(42, "oahcom/AiMemoryBrainArchitecture")

    def test_valid_open_closed_and_merged_payloads(self) -> None:
        self.assertEqual(self._call_with_payload({"state": "open", "merged_at": None}), "OPEN")
        self.assertEqual(self._call_with_payload({"state": "closed", "merged_at": None}), "CLOSED")
        self.assertEqual(
            self._call_with_payload({"state": "closed", "merged_at": "2026-12-14T00:00:00Z"}),
            "MERGED",
        )

    def test_missing_none_empty_or_unknown_state_raises_incomplete(self) -> None:
        bad_payloads = [
            {},
            {"state": None},
            {"state": ""},
            {"state": "unknown"},
            {"state": "OPEN"},
            {"state": "CLOSED"},
            {"state": 123},
            {"merged_at": None},
        ]
        for payload in bad_payloads:
            with self.subTest(payload=payload):
                with self.assertRaises(checker.Incomplete):
                    self._call_with_payload(payload)

    def test_merged_at_with_missing_invalid_or_contradictory_state_raises_incomplete(self) -> None:
        bad_payloads = [
            {"merged_at": "2026-12-14T00:00:00Z"},
            {"state": None, "merged_at": "2026-12-14T00:00:00Z"},
            {"state": "", "merged_at": "2026-12-14T00:00:00Z"},
            {"state": "unknown", "merged_at": "2026-12-14T00:00:00Z"},
            {"state": "open", "merged_at": "2026-12-14T00:00:00Z"},
            {"state": "closed", "merged_at": True},
            {"state": "closed", "merged_at": False},
            {"state": "closed", "merged_at": 0},
            {"state": "closed", "merged_at": ""},
            {"state": "closed", "merged_at": "   "},
            {"state": "closed", "merged_at": []},
            {"state": "closed", "merged_at": {}},
        ]
        for payload in bad_payloads:
            with self.subTest(payload=payload):
                with self.assertRaises(checker.Incomplete):
                    self._call_with_payload(payload)


    def test_claim_released_requires_schema_v2_and_fractional_timestamp_parity(self) -> None:
        import subprocess
        from unittest import mock
        import yaml
        import check_work_item_uniqueness as uniq_mod
        import work_item_claim_events as events_mod

        claim_sha = "a" * 40
        base_event = {
            "event_id": "20261214T000000Z-rel001",
            "work_item_id": "AID-2026-999",
            "event_type": "CLAIM_RELEASED",
            "actor": "oahcom",
            "created_at": "2026-12-14T00:00:00.500Z",
            "reason": "explicit release after close",
            "related_pr": 42,
            "claim_ref_sha": claim_sha,
        }
        v1_release = dict(base_event, event_id="20261214T000000Z-rel001-v1", schema_version=1)
        self.assertFalse(
            events_mod._event_values_valid(v1_release, "20261214T000000Z-rel001-v1")
        )

        v2_release = dict(
            base_event,
            schema_version=2,
            issue_number=1765,
            source_branch="fix/issue-1765",
        )
        self.assertTrue(
            events_mod._event_values_valid(v2_release, "20261214T000000Z-rel001")
        )

        def fake_run_git(*args):
            spec = args[-1]
            payload = v1_release if "rel001-v1" in spec else v2_release
            return subprocess.CompletedProcess(
                args=["git", *args],
                returncode=0,
                stdout=yaml.safe_dump(payload, sort_keys=False).encode("utf-8"),
                stderr=b"",
            )

        with mock.patch.object(uniq_mod, "run_git", side_effect=fake_run_git):
            parsed, problems = uniq_mod.read_aid_claim_events(
                {
                    "AID-2026-999": {
                        "20261214T000000Z-rel001-v1": "b" * 40,
                        "20261214T000000Z-rel001": "c" * 40,
                    }
                },
                {"AID-2026-999": claim_sha},
            )
        self.assertEqual(len(parsed["AID-2026-999"]), 1)
        self.assertEqual(parsed["AID-2026-999"][0]["schema_version"], 2)
        self.assertEqual(
            parsed["AID-2026-999"][0]["created_at"], "2026-12-14T00:00:00.500Z"
        )
        self.assertEqual(len(problems), 1)
        self.assertIn("CLAIM_EVENT_INVALID", problems[0])


if __name__ == "__main__":
    unittest.main()
