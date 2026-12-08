"""Regression tests for PR/Issue lifecycle policy."""
import datetime as dt
import unittest

from scripts.ci.pr_issue_lifecycle import (
    LifecycleEvent, LifecycleSyncEngine, STAGE_LABELS, ValidationError,
    parse_issue_references, render_status_comment, validate_pr_issue_links,
)


class FakeIssueClient:
    def __init__(self):
        self.issues = {1: {"state": "open"}, 2: {"state": "open"}}
        self.labels = {1: set(), 2: set()}
        self.comments = {1: [], 2: []}

    def get_issue(self, number):
        return self.issues.get(number)

    def list_labels(self, number):
        return sorted(self.labels[number])

    def list_comments(self, number):
        return list(self.comments[number])

    def add_comment(self, number, body):
        self.comments[number].append(body)

    def add_label(self, number, label):
        self.labels[number].add(label)

    def remove_label(self, number, label):
        self.labels[number].discard(label)


SHA = "0123456789abcdef0123456789abcdef01234567"


def event(stage="linked_in_review", issues=(1,), sha=SHA):
    return LifecycleEvent(
        pr_number=42, issue_numbers=issues, stage=stage,
        branch="feature/work", commit_sha=sha,
        pr_url="https://github.com/oahcom/AiMemoryBrainArchitecture/pull/42",
        reason="CI verified", tags=("ci", "release-train"),
        timestamp=dt.datetime(2026, 12, 8, tzinfo=dt.timezone.utc),
    )


class ParseTests(unittest.TestCase):
    def test_closes_and_fixes(self):
        self.assertEqual(parse_issue_references("Closes #12; Fixes #13"), (12, 13))

    def test_refs_and_case_insensitive(self):
        self.assertEqual(parse_issue_references("rEfS #7, #8"), (7, 8))

    def test_multi_issue_space_separated(self):
        self.assertEqual(parse_issue_references("Resolves #1 #2, #3"), (1, 2, 3))

    def test_fenced_code_spoofing_is_ignored(self):
        body = "Example:\n```md\nCloses #999\n```\nRefs #5"
        self.assertEqual(parse_issue_references(body), (5,))

    def test_inline_code_spoofing_is_ignored(self):
        self.assertEqual(parse_issue_references("`Closes #99` real Fixes #8"), (8,))

    def test_missing_reference_fails_closed(self):
        with self.assertRaisesRegex(ValidationError, "Closes #123"):
            validate_pr_issue_links("No issue linked")

    def test_invalid_issue_fails_closed(self):
        with self.assertRaisesRegex(ValidationError, "not found"):
            validate_pr_issue_links("Closes #404", resolver=lambda _n: None)

    def test_pull_request_is_not_an_issue(self):
        with self.assertRaisesRegex(ValidationError, "pull request"):
            validate_pr_issue_links("Fixes #5", resolver=lambda _n: {"pull_request": {}})

    def test_closed_issue_is_a_valid_existing_issue(self):
        result = validate_pr_issue_links(
            "Refs #5", resolver=lambda _n: {"state": "closed"}
        )
        self.assertTrue(result.valid)

    def test_exemption_has_audit_trace(self):
        result = validate_pr_issue_links("No link", ["NO-ISSUE-REQUIRED"])
        self.assertTrue(result.exempt)
        self.assertIn("EXEMPTED", result.audit)


class LifecycleTests(unittest.TestCase):
    def test_all_five_stages_have_exclusive_standard_labels(self):
        self.assertEqual(set(STAGE_LABELS), {
            "linked_in_review", "integrated_daily_branch", "in_release_train",
            "released_to_main", "returned_blocked",
        })
        self.assertEqual(len(set(STAGE_LABELS.values())), 5)

    def test_each_stage_updates_comment_and_label(self):
        for stage, label in STAGE_LABELS.items():
            with self.subTest(stage=stage):
                client = FakeIssueClient()
                LifecycleSyncEngine(client).sync(event(stage))
                self.assertEqual(client.labels[1], {label})
                self.assertIn(f"stage={stage}", client.comments[1][0])

    def test_same_node_and_sha_is_deduplicated(self):
        client = FakeIssueClient()
        engine = LifecycleSyncEngine(client)
        engine.sync(event())
        engine.sync(event())
        self.assertEqual(len(client.comments[1]), 1)

    def test_new_sha_creates_a_new_comment(self):
        client = FakeIssueClient()
        engine = LifecycleSyncEngine(client)
        engine.sync(event())
        engine.sync(event(sha="f" * 40))
        self.assertEqual(len(client.comments[1]), 2)

    def test_multi_issue_fanout(self):
        client = FakeIssueClient()
        self.assertEqual(LifecycleSyncEngine(client).sync(event(issues=(1, 2))), (1, 2))
        self.assertEqual(len(client.comments[1]), 1)
        self.assertEqual(len(client.comments[2]), 1)

    def test_returned_blocked_then_reboarded(self):
        client = FakeIssueClient()
        engine = LifecycleSyncEngine(client)
        engine.sync(event("returned_blocked"))
        engine.sync(event("in_release_train"))
        self.assertEqual(client.labels[1], {"issue-sync:in-train"})
        self.assertEqual(len(client.comments[1]), 2)

    def test_comment_contains_required_audit_fields(self):
        rendered = render_status_comment(event())
        for expected in (
            "<!-- aimba-issue-sync:pr=42:stage=linked_in_review:sha=0123456789ab -->",
            "https://github.com/oahcom/AiMemoryBrainArchitecture/pull/42",
            "feature/work", SHA, "2026-12-08T00:00:00Z", "CI verified", "ci, release-train",
        ):
            self.assertIn(expected, rendered)

    def test_rejects_malformed_sha(self):
        with self.assertRaisesRegex(ValueError, "40 hexadecimal"):
            event(sha="bad")


if __name__ == "__main__":
    unittest.main()
