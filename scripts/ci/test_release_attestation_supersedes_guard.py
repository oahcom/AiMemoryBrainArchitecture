#!/usr/bin/env python3
"""Unit tests for Issue #4432 retroactive attestation and supersedes PR Gate rules."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_pr_base_release_guard as guard

SHA_A = "a" * 40
SHA_B = "b" * 40
SHA_C = "c" * 40
ACTIVE_RELEASE = "release/2026-12-21"
TODAY = date(2026, 12, 21)


def _make_event(
    *,
    number: int = 4450,
    base_ref: str = ACTIVE_RELEASE,
    head_ref: str = "fix/sample",
    title: str = "fix(ci): sample change",
    body: str = "",
    labels: list[str] | None = None,
) -> dict:
    return {
        "number": number,
        "base_ref": base_ref,
        "head_ref": head_ref,
        "base_sha": None,
        "head_sha": None,
        "labels": [l.casefold() for l in (labels or [])],
        "title": title,
        "body": body,
        "is_same_repo": True,
    }


def _attest_block(commits: list[str], reason: str = "converge history") -> str:
    payload = json.dumps({"version": 1, "attested_commits": commits, "reason": reason})
    return f"<!-- aimba-retroactive-attestation: {payload} -->"


class TestReleaseAttestationAndSupersedesGuard(unittest.TestCase):
    # --- Normal non-attestation PRs ---
    def test_ordinary_multi_issue_patch_pr_allowed(self) -> None:
        ev = _make_event(
            title="fix(ci): shared workflow fix (Refs #101, #202)",
            body="Closes #101\nFixes #202\nNo retroactive attestation here.",
        )
        code, msg = guard.evaluate(ev, ACTIVE_RELEASE, today=TODAY)
        self.assertEqual(code, 0, msg)

    def test_ordinary_zero_issue_pr_allowed(self) -> None:
        ev = _make_event(body="Routine maintenance without attestation.", labels=["no-issue-required"])
        code, msg = guard.evaluate(ev, ACTIVE_RELEASE, today=TODAY)
        self.assertEqual(code, 0, msg)

    # --- Rule A: Allowed retroactive attestation cases ---
    def test_single_commit_attestation_across_multiple_issues_allowed(self) -> None:
        ev = _make_event(
            title="chore: attest single legacy commit",
            body=f"Refs #101, #202\n{_attest_block([SHA_A])}",
        )
        code, msg = guard.evaluate(ev, ACTIVE_RELEASE, today=TODAY)
        self.assertEqual(code, 0, msg)

    def test_single_commit_attestation_with_zero_issues_allowed(self) -> None:
        ev = _make_event(
            title="chore: attest single legacy commit",
            body=_attest_block([SHA_A]),
            labels=["no-issue-required"],
        )
        code, msg = guard.evaluate(ev, ACTIVE_RELEASE, today=TODAY)
        self.assertEqual(code, 0, msg)

    def test_multi_commit_attestation_within_single_issue_allowed(self) -> None:
        ev = _make_event(
            title="chore: attest single-issue chain",
            body=f"Refs #4432\n{_attest_block([SHA_A, SHA_B, SHA_C])}",
        )
        code, msg = guard.evaluate(
            ev,
            ACTIVE_RELEASE,
            today=TODAY,
            commit_messages=["fix: part 1 (Refs #4432)", "fix: part 2 (Closes #4432)"],
            attested_commit_reader=lambda sha: "fix: earlier step (Refs #4432)",
        )
        self.assertEqual(code, 0, msg)

    # --- Rule A: Blocked retroactive attestation cases ---
    def test_multi_commit_attestation_across_multiple_issues_blocked(self) -> None:
        ev = _make_event(
            title="chore: omnibus attestation",
            body=f"Refs #101, #202\n{_attest_block([SHA_A, SHA_B])}",
            labels=["allow-omnibus-attestation", "no-issue-required"],
        )
        code, msg = guard.evaluate(ev, ACTIVE_RELEASE, today=TODAY)
        self.assertEqual(code, 1)
        self.assertIn("2 retroactively attested commits", msg)
        self.assertIn("#101", msg)
        self.assertIn("#202", msg)

    def test_multi_commit_attestation_with_zero_issues_blocked_even_with_labels(self) -> None:
        ev = _make_event(
            title="chore: unbound omnibus attestation",
            body=_attest_block([SHA_A, SHA_B]),
            labels=["no-issue-required", "allow-main-base"],
        )
        code, msg = guard.evaluate(ev, ACTIVE_RELEASE, today=TODAY)
        self.assertEqual(code, 1)
        self.assertIn("0 linked issues", msg)

    def test_multi_commit_attestation_in_commit_message_blocked_when_cross_issue(self) -> None:
        ev = _make_event(title="chore: clean body", body="Refs #101")
        code, msg = guard.evaluate(
            ev,
            ACTIVE_RELEASE,
            today=TODAY,
            commit_messages=[f"chore: hidden attest\n\nRefs #202\n{_attest_block([SHA_A, SHA_B])}"],
        )
        self.assertEqual(code, 1)
        self.assertIn("2 linked issues", msg)

    def test_multi_commit_attestation_cross_issue_via_attested_commit_history_blocked(self) -> None:
        ev = _make_event(
            title="chore: single issue in body only",
            body=f"Refs #101\n{_attest_block([SHA_A, SHA_B])}",
        )
        history = {
            SHA_A: "fix: first commit\n\nCloses #101",
            SHA_B: "fix: sneaky second commit\n\nFixes #999",
        }
        code, msg = guard.evaluate(
            ev,
            ACTIVE_RELEASE,
            today=TODAY,
            attested_commit_reader=history.get,
        )
        self.assertEqual(code, 1)
        self.assertIn("#101", msg)
        self.assertIn("#999", msg)

    def test_malformed_attestation_block_fails_closed(self) -> None:
        ev = _make_event(
            body='Refs #4432\n<!-- aimba-retroactive-attestation: {"version": 1, "attested_commits": ["not-a-sha"]} -->'
        )
        code, msg = guard.evaluate(ev, ACTIVE_RELEASE, today=TODAY)
        self.assertEqual(code, 1)
        self.assertIn("invalid aimba-retroactive-attestation", msg)

    # --- Rule B: Ban Aimba-Supersedes-Commit ---
    def test_supersedes_trailer_in_pr_body_blocked(self) -> None:
        ev = _make_event(
            body=f"Refs #4432\n\nAimba-Supersedes-Commit: {SHA_A}",
        )
        code, msg = guard.evaluate(ev, ACTIVE_RELEASE, today=TODAY)
        self.assertEqual(code, 1)
        self.assertIn("Aimba-Supersedes-Commit", msg)
        self.assertIn("PR body", msg)

    def test_supersedes_html_marker_in_pr_body_blocked(self) -> None:
        ev = _make_event(
            body=f"Refs #4432\n<!-- aimba-supersedes-commit: {SHA_A} -->",
        )
        code, msg = guard.evaluate(ev, ACTIVE_RELEASE, today=TODAY)
        self.assertEqual(code, 1)
        self.assertIn("Aimba-Supersedes-Commit", msg)

    def test_supersedes_in_pr_title_blocked(self) -> None:
        ev = _make_event(
            title=f"fix: replace old PR <!-- aimba-supersedes-commit: {SHA_A} -->",
            body="Refs #4432",
        )
        code, msg = guard.evaluate(ev, ACTIVE_RELEASE, today=TODAY)
        self.assertEqual(code, 1)
        self.assertIn("PR title", msg)

    def test_supersedes_in_commit_message_blocked(self) -> None:
        ev = _make_event(body="Refs #4432")
        code, msg = guard.evaluate(
            ev,
            ACTIVE_RELEASE,
            today=TODAY,
            commit_messages=[f"fix: replacement\n\nAimba-Supersedes-Commit: {SHA_A}"],
        )
        self.assertEqual(code, 1)
        self.assertIn("commit #1", msg)

    # --- Code-span exemption (documentation/PR descriptions mentioning the rule) ---
    def test_fenced_and_inline_code_examples_are_ignored(self) -> None:
        ev = _make_event(
            title="feat(governance): ban `Aimba-Supersedes-Commit` (Refs #4432)",
            body=(
                "Refs #4432\n\n"
                "We now reject `Aimba-Supersedes-Commit` and `<!-- aimba-supersedes-commit: ... -->`.\n\n"
                "```markdown\n"
                f"Aimba-Supersedes-Commit: {SHA_A}\n"
                f"{_attest_block([SHA_A, SHA_B])}\n"
                "```\n"
            ),
        )
        code, msg = guard.evaluate(ev, ACTIVE_RELEASE, today=TODAY)
        self.assertEqual(code, 0, msg)

    # --- CLI end-to-end test via main() ---
    def test_main_blocks_supersedes_on_release_pr(self) -> None:
        event_json = {
            "pull_request": {
                "number": 4451,
                "title": "fix: bad replacement",
                "body": f"Refs #4432\nAimba-Supersedes-Commit: {SHA_A}",
                "labels": [],
                "base": {"ref": ACTIVE_RELEASE, "repo": {"full_name": "oahcom/AiMemoryBrainArchitecture"}},
                "head": {"ref": "fix/replace", "repo": {"full_name": "oahcom/AiMemoryBrainArchitecture"}},
            }
        }
        with tempfile.TemporaryDirectory() as tmp:
            ev_path = Path(tmp) / "event.json"
            ev_path.write_text(json.dumps(event_json), encoding="utf-8")
            with (
                mock.patch.object(guard, "current_cst_date", return_value=TODAY),
                mock.patch.object(guard, "discover_remote_releases", return_value=(ACTIVE_RELEASE, None, [])),
            ):
                rc = guard.main([str(ev_path)])
        self.assertEqual(rc, 1)


if __name__ == "__main__":
    unittest.main()
