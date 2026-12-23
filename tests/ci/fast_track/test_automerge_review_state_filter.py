"""Regression test for automerge decision-state review filtering (100% stdlib-only)."""

from __future__ import annotations

import textwrap
import unittest

from tests.ci.fast_track.test_fast_track_workflows_security import (
    AUTOMERGE_WF,
    _parse_workflow_steps,
)


class TestAutomergeReviewStateFilter(unittest.TestCase):
    def test_automerge_review_state_filter_blocks_commented_veto_bypass_and_preserves_approval(
        self,
    ) -> None:
        raw = AUTOMERGE_WF.read_text(encoding="utf-8")
        steps = _parse_workflow_steps(raw)
        binding_steps = [
            s for s in steps if s.get("name") == "Verify verdict strong binding to Owner ACK run"
        ]
        self.assertEqual(len(binding_steps), 1)
        run_script = str(binding_steps[0].get("run") or "")

        candidate_start_markers = (
            '_DECISION_REVIEW_STATES = frozenset({"APPROVED", "CHANGES_REQUESTED", "DISMISSED"})',
            'decision_review_states = {"APPROVED", "CHANGES_REQUESTED", "DISMISSED"}',
        )
        start_marker = next((m for m in candidate_start_markers if m in run_script), None)
        end_marker = "veto_users = sorted("
        self.assertIsNotNone(
            start_marker,
            f"Expected one of {candidate_start_markers!r} in automerge binding script",
        )
        self.assertIn(end_marker, run_script)

        assert start_marker is not None
        start_idx = run_script.index(start_marker)
        end_line_idx = run_script.index("\n", run_script.index(end_marker))
        snippet = textwrap.dedent(run_script[start_idx : end_line_idx + 1])

        head_sha = "a" * 40
        # Case 1: CHANGES_REQUESTED followed by COMMENTED must NOT bypass veto.
        ns_veto = {
            "reviews": [
                {"state": "CHANGES_REQUESTED", "user": {"login": "Alice"}, "commit_id": head_sha},
                {"state": "COMMENTED", "user": {"login": "Alice"}, "commit_id": head_sha},
                {"state": "PENDING", "user": {"login": "Alice"}, "commit_id": head_sha},
            ],
            "live_head_sha": head_sha,
        }
        exec(snippet, {}, ns_veto)
        self.assertEqual(ns_veto["veto_users"], ["alice"])
        self.assertEqual(ns_veto["latest_review_by_user"].get("alice"), "CHANGES_REQUESTED")

        # Case 2: APPROVED on live_head_sha followed by COMMENTED must remain valid.
        ns_approve = {
            "reviews": [
                {"state": "APPROVED", "user": {"login": "Bob"}, "commit_id": head_sha},
                {"state": "COMMENTED", "user": {"login": "Bob"}, "commit_id": head_sha},
            ],
            "live_head_sha": head_sha,
        }
        exec(snippet, {}, ns_approve)
        self.assertEqual(ns_approve["veto_users"], [])
        self.assertIn("bob", ns_approve["active_approved_on_head"])
        self.assertEqual(ns_approve["latest_review_by_user"].get("bob"), "APPROVED")

        # Case 3: APPROVED followed by DISMISSED must revoke approval.
        ns_dismiss = {
            "reviews": [
                {"state": "APPROVED", "user": {"login": "Bob"}, "commit_id": head_sha},
                {"state": "DISMISSED", "user": {"login": "Bob"}, "commit_id": head_sha},
            ],
            "live_head_sha": head_sha,
        }
        exec(snippet, {}, ns_dismiss)
        self.assertEqual(ns_dismiss["veto_users"], [])
        self.assertNotIn("bob", ns_dismiss["active_approved_on_head"])
        self.assertEqual(ns_dismiss["latest_review_by_user"].get("bob"), "DISMISSED")


if __name__ == "__main__":
    unittest.main()
