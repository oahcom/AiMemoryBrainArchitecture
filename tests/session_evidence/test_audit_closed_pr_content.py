#!/usr/bin/env python3
"""Self-check for scripts/ci/audit_closed_pr_content.py.

Every case builds a facts dict by hand, so the verdicts state what the audit
promises rather than what today's repository happens to contain. No network and
no git: ``classify`` is pure, which is the whole point of keeping it separate
from ``collect``.

The last case is the one that matters operationally: a LOST PR touching
``crates/`` must be reported as ``LOST-crates``, because that is the only
signal that the "never close a crates PR" boundary was bypassed through the
refs/pull channel instead of through a worktree.

It lives under tests/session_evidence because that discovery root is the only
one large enough to run a governance self-check without editing a workflow;
scripts/ci has no ``discover -s ... -p "test_*.py"`` root and a new unreachable
test file fails check_test_reachability.py.
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "ci"))

import audit_closed_pr_content as audit


def facts(**overrides):
    base = {
        "number": 1000,
        "title": "feat(storage): add a thing",
        "closed_at": "2026-12-03T04:00:00Z",
        "sha": "0" * 40,
        "merge_base": "1" * 40,
        "files": ["crates/memory-store/src/lib.rs"],
        "absent_in_main": [],
        "has_crates": False,
        "insertions": 120,
        "deletions": 4,
        "added_lines": 40,
        "surviving_lines": 0,
        "survival": 0.0,
        "ancestor": False,
        "all_identical": False,
        "superseders": [],
    }
    base.update(overrides)
    return base


class Verdicts(unittest.TestCase):
    def test_01_already_merged_is_equivalent(self):
        verdict, reason = audit.classify(facts(ancestor=True))
        self.assertEqual("MERGED-EQUIVALENT", verdict)
        self.assertIn("ancestor", reason)

    def test_02_rewritten_by_later_merged_pr_is_superseded(self):
        verdict, reason = audit.classify(facts(
            survival=0.35,
            superseders=[{"number": 2421, "overlap": 1.0, "subject": "x"}]))
        self.assertEqual("SUPERSEDED", verdict)
        self.assertIn("#2421", reason)

    def test_02b_shared_hot_file_without_landing_is_not_superseded(self):
        # The binder/main.rs case: a later fix touched the same files but only
        # 5% of this PR's lines landed. Calling that SUPERSEDED would bury real
        # work, so it must stay LOST.
        verdict, _ = audit.classify(facts(
            survival=0.05,
            superseders=[{"number": 2385, "overlap": 1.0, "subject": "x"}]))
        self.assertEqual("LOST", verdict)

    def test_03_substantive_absent_content_is_lost(self):
        verdict, reason = audit.classify(facts(
            files=["scripts/ci/bind_gov_doc_001_input.py"],
            absent_in_main=["scripts/ci/bind_gov_doc_001_input.py"],
            survival=0.05))
        self.assertEqual("LOST", verdict)
        self.assertIn("absent from main", reason)

    def test_04_crates_lost_is_flagged_separately(self):
        verdict, _ = audit.classify(facts(
            files=["crates/memory-runtime/src/verified_read.rs"],
            has_crates=True,
            absent_in_main=["crates/memory-runtime/src/new_file.rs"],
            survival=0.41))
        self.assertEqual("LOST-crates", verdict)

    def test_05_tiny_change_is_stale(self):
        verdict, reason = audit.classify(facts(insertions=2, deletions=2))
        self.assertEqual("STALE", verdict)
        self.assertIn("<=20", reason)

    def test_06_absorbed_content_is_equivalent(self):
        verdict, reason = audit.classify(facts(survival=0.70))
        self.assertEqual("MERGED-EQUIVALENT", verdict)
        self.assertIn("survive", reason)


class RescueRef(unittest.TestCase):
    def test_ref_is_stable_and_bounded(self):
        ref = audit.rescue_ref(facts(
            number=2417,
            title="fix(ci): stop retrying exhausted rate limits and bind the "
                  "exact Check Run"))
        self.assertEqual("rescue/pr2417-fix-ci-stop-retrying-exhausted-rate", ref)
        self.assertLessEqual(len(ref), len("rescue/pr2417-") + 40)


if __name__ == "__main__":
    unittest.main()
