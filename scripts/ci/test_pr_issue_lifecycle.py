"""Regression tests for PR/Issue lifecycle policy."""
import datetime as dt
import json
import os
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from scripts.ci.pr_issue_lifecycle import (
    GitHubIssueClient, LifecycleEvent, LifecycleSyncEngine, STAGE_LABELS, ValidationError, main,
    event_from_payload, parse_issue_reference_details, parse_issue_references,
    render_status_comment, validate_pr_issue_links,
)


class FakeIssueClient:
    def __init__(self):
        self.issues = {1: {"state": "open"}, 2: {"state": "open"}}
        self.labels = {1: set(), 2: set()}
        self.comments = {1: [], 2: []}
        self.closed_issue_calls = []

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

    def close_issue(self, issue_number):
        self.closed_issue_calls.append(issue_number)
        self.issues[issue_number]["state"] = "closed"

    def pulls_for_commit(self, _sha):
        return list(getattr(self, "pull_requests", []))


SHA = "0123456789abcdef0123456789abcdef01234567"


def event(stage="linked_in_review", issues=(1,), sha=SHA, closing_issues=()):
    return LifecycleEvent(
        pr_number=42, issue_numbers=issues, stage=stage,
        branch="feature/work", commit_sha=sha,
        pr_url="https://github.com/oahcom/AiMemoryBrainArchitecture/pull/42",
        reason="CI verified", tags=("ci", "release-train"),
        timestamp=dt.datetime(2026, 12, 8, tzinfo=dt.timezone.utc),
        closing_issue_numbers=closing_issues,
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

    def test_top_level_four_space_indented_code_is_ignored(self):
        self.assertEqual(parse_issue_references("Example:\n\n    Closes #123"), ())

    def test_top_level_tab_indented_code_is_ignored(self):
        self.assertEqual(parse_issue_references("Example:\n\n\tFixes #456"), ())

    def test_blockquote_indented_code_is_ignored(self):
        body = "> Example:\n>\n>     Closes #789"
        self.assertEqual(parse_issue_references(body), ())

    def test_heading_followed_immediately_by_indented_code_is_ignored(self):
        self.assertEqual(parse_issue_references("## Example\n    Closes #123"), ())

    def test_thematic_break_followed_immediately_by_indented_code_is_ignored(self):
        self.assertEqual(parse_issue_references("---\n    Closes #123"), ())

    def test_fenced_code_followed_immediately_by_indented_code_is_ignored(self):
        self.assertEqual(parse_issue_references("```\nexample\n```\n    Closes #123"), ())

    def test_space_then_tab_indentation_uses_commonmark_tab_stops(self):
        self.assertEqual(parse_issue_references(" \tCloses #123"), ())

    def test_bullet_list_issue_reference_remains_valid(self):
        self.assertEqual(parse_issue_reference_details("- Closes #2829"), ((2829, True),))

    def test_nested_bullet_list_issue_reference_remains_valid(self):
        self.assertEqual(parse_issue_references("- intro\n  - Refs #123"), (123,))

    def test_single_blockquote_tilde_fence_is_ignored(self):
        self.assertEqual(parse_issue_references("> ~~~\n> Closes #999\n> ~~~\nRefs #5"), (5,))

    def test_nested_blockquote_backtick_fence_is_ignored(self):
        fence = chr(96) * 3
        self.assertEqual(parse_issue_references("> > " + fence + "\n> > Closes #888\n> > " + fence), ())

    def test_leaving_blockquote_ends_its_fenced_block(self):
        body = "> ```\n> code\nCloses #7"
        self.assertEqual(parse_issue_references(body), (7,))

    def test_nonclosing_fence_with_info_text_does_not_end_fenced_code(self):
        fence = chr(96) * 3
        body = (
            "Example:\n" + fence + "md\n"
            + fence + "not-a-closing-fence\n"
            + "Closes #999\n"
            + fence + "\nRefs #5"
        )
        self.assertEqual(parse_issue_references(body), (5,))

    def test_reference_keywords_retain_closing_semantics(self):
        self.assertEqual(
            parse_issue_reference_details("Closes #1; Fixes #2; Resolves #3; Refs #4"),
            ((1, True), (2, True), (3, True), (4, False)),
        )

    def test_closing_semantics_win_when_issue_is_referenced_twice(self):
        self.assertEqual(
            parse_issue_reference_details("Refs #5; Closes #5"),
            ((5, True),),
        )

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


class ValidateOnlyCLITests(unittest.TestCase):
    def invoke(self, issue_response):
        payload = {"action": "opened", "pull_request": {
            "number": 42, "body": "Closes #999", "labels": [],
            "base": {"ref": "release/2026-12-09"},
            "head": {"ref": "feature/test", "sha": SHA},
            "html_url": "https://github.com/oahcom/AiMemoryBrainArchitecture/pull/42",
        }}
        with tempfile.NamedTemporaryFile("w", encoding="utf-8") as event_file:
            json.dump(payload, event_file); event_file.flush()
            with mock.patch.dict(os.environ, {"GITHUB_TOKEN": "", "GITHUB_REPOSITORY": ""}, clear=False):
                with mock.patch("scripts.ci.pr_issue_lifecycle.GitHubIssueClient") as client_type:
                    client_type.return_value.get_issue.return_value = issue_response
                    result = main(["--validate-only", "--repo", "oahcom/AiMemoryBrainArchitecture",
                                   "--event-path", event_file.name])
        client_type.assert_called_once_with("oahcom/AiMemoryBrainArchitecture", token=None)
        client_type.return_value.get_issue.assert_called_once_with(999)
        return result

    def test_validate_only_resolves_issue_without_token(self):
        self.assertEqual(self.invoke({"state": "open"}), 0)

    def test_validate_only_fails_closed_for_missing_issue(self):
        self.assertEqual(self.invoke(None), 1)

    def test_validate_only_fails_closed_for_pr_masquerading_as_issue(self):
        self.assertEqual(self.invoke({"state": "open", "pull_request": {}}), 1)

    def test_unauthenticated_issue_client_omits_authorization_header(self):
        client = GitHubIssueClient("oahcom/AiMemoryBrainArchitecture", token=None)
        with mock.patch("scripts.ci.pr_issue_lifecycle.urllib.request.urlopen") as urlopen:
            response = mock.MagicMock()
            response.__enter__.return_value.read.return_value = b'{"state":"open"}'
            urlopen.return_value = response
            self.assertEqual(client.get_issue(12), {"state": "open"})
            request = urlopen.call_args.args[0]
            self.assertIsNone(request.get_header("Authorization"))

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

    def test_released_to_main_closes_closes_fixes_and_resolves_issues(self):
        for keyword in ("Closes", "Fixes", "Resolves"):
            with self.subTest(keyword=keyword):
                payload = {
                    "action": "closed",
                    "pull_request": {
                        "number": 42,
                        "body": f"{keyword} #1",
                        "labels": [],
                        "merged": True,
                        "base": {"ref": "main"},
                        "head": {"ref": "feature/work", "sha": SHA},
                        "html_url": "https://github.com/oahcom/AiMemoryBrainArchitecture/pull/42",
                    },
                }
                lifecycle_event = event_from_payload(payload, "released_to_main")
                client = FakeIssueClient()
                LifecycleSyncEngine(client).sync(lifecycle_event)
                self.assertEqual(client.issues[1]["state"], "closed")
                self.assertEqual(client.closed_issue_calls, [1])

    def test_explicit_released_to_main_rejects_unmerged_or_non_main_pr(self):
        unmerged_payload = {
            "action": "workflow_dispatch",
            "pull_request": {
                "number": 42, "body": "Closes #1", "labels": [], "merged": False,
                "base": {"ref": "main"}, "head": {"ref": "feature/work", "sha": SHA},
                "html_url": "https://github.com/oahcom/AiMemoryBrainArchitecture/pull/42",
            },
        }
        with self.assertRaisesRegex(ValidationError, "requires a merged pull request"):
            event_from_payload(unmerged_payload, "released_to_main")

        wrong_base_payload = {
            "action": "workflow_dispatch",
            "pull_request": {
                "number": 42, "body": "Closes #1", "labels": [], "merged": True,
                "base": {"ref": "release/2026-12-09"}, "head": {"ref": "feature/work", "sha": SHA},
                "html_url": "https://github.com/oahcom/AiMemoryBrainArchitecture/pull/42",
            },
        }
        with self.assertRaisesRegex(ValidationError, "requires base branch 'main'"):
            event_from_payload(wrong_base_payload, "released_to_main")

    def test_explicit_integrated_daily_branch_rejects_unmerged_or_non_release_pr(self):
        unmerged = {
            "action": "workflow_dispatch",
            "pull_request": {
                "number": 42, "body": "Closes #1", "labels": [], "merged": False,
                "base": {"ref": "release/2026-12-09"}, "head": {"ref": "feature/work", "sha": SHA},
                "html_url": "https://github.com/oahcom/AiMemoryBrainArchitecture/pull/42",
            },
        }
        with self.assertRaisesRegex(ValidationError, "requires a merged pull request"):
            event_from_payload(unmerged, "integrated_daily_branch")

        non_release = {
            "action": "workflow_dispatch",
            "pull_request": {
                "number": 42, "body": "Closes #1", "labels": [], "merged": True,
                "base": {"ref": "main"}, "head": {"ref": "feature/work", "sha": SHA},
                "html_url": "https://github.com/oahcom/AiMemoryBrainArchitecture/pull/42",
            },
        }
        with self.assertRaisesRegex(ValidationError, r"requires a 'release/\*' base branch"):
            event_from_payload(non_release, "integrated_daily_branch")

    def test_release_push_filters_open_wrong_base_and_foreign_merge_prs(self):
        other_sha = "b" * 40
        open_pr = {
            "number": 101, "body": "Closes #1", "labels": [], "merged_at": None,
            "base": {"ref": "release/2026-12-09"}, "head": {"ref": "feat/open", "sha": SHA},
            "merge_commit_sha": SHA,
            "html_url": "https://github.com/oahcom/AiMemoryBrainArchitecture/pull/101",
        }
        wrong_base_pr = {
            "number": 102, "body": "Closes #1", "labels": [], "merged_at": "2026-12-08T10:00:00Z",
            "base": {"ref": "release/2026-12-08"}, "head": {"ref": "feat/old", "sha": SHA},
            "merge_commit_sha": SHA,
            "html_url": "https://github.com/oahcom/AiMemoryBrainArchitecture/pull/102",
        }
        foreign_merge_pr = {
            "number": 103, "body": "Closes #1", "labels": [], "merged_at": "2026-12-08T10:00:00Z",
            "base": {"ref": "release/2026-12-09"}, "head": {"ref": "feat/foreign", "sha": SHA},
            "merge_commit_sha": other_sha,
            "html_url": "https://github.com/oahcom/AiMemoryBrainArchitecture/pull/103",
        }
        qualifying_pr = {
            "number": 104, "body": "Closes #2", "labels": [], "merged_at": "2026-12-08T11:00:00Z",
            "base": {"ref": "release/2026-12-09"}, "head": {"ref": "feat/valid", "sha": SHA},
            "merge_commit_sha": SHA,
            "html_url": "https://github.com/oahcom/AiMemoryBrainArchitecture/pull/104",
        }
        client = FakeIssueClient()
        client.pull_requests = [open_pr, wrong_base_pr, foreign_merge_pr, qualifying_pr]
        push_payload = {
            "ref": "refs/heads/release/2026-12-09",
            "commits": [{"id": SHA}],
            "head_commit": {"id": SHA},
            "after": SHA,
        }
        with tempfile.NamedTemporaryFile("w", encoding="utf-8") as event_file:
            json.dump(push_payload, event_file)
            event_file.flush()
            with mock.patch.dict(os.environ, {
                "GITHUB_EVENT_NAME": "push", "GITHUB_TOKEN": "test-token",
                "GITHUB_REPOSITORY": "oahcom/AiMemoryBrainArchitecture",
            }, clear=False), mock.patch(
                "scripts.ci.pr_issue_lifecycle.GitHubIssueClient", return_value=client
            ):
                self.assertEqual(main(["--event-path", event_file.name]), 0)
        self.assertEqual(client.comments[1], [])
        self.assertEqual(client.labels[1], set())
        self.assertEqual(len(client.comments[2]), 1)
        self.assertEqual(client.labels[2], {STAGE_LABELS["integrated_daily_branch"]})

    def test_released_to_main_does_not_close_refs_issue(self):
        payload = {
            "action": "closed",
            "pull_request": {
                "number": 42,
                "body": "Refs #1",
                "labels": [],
                "merged": True,
                "base": {"ref": "main"},
                "head": {"ref": "feature/work", "sha": SHA},
                "html_url": "https://github.com/oahcom/AiMemoryBrainArchitecture/pull/42",
            },
        }
        lifecycle_event = event_from_payload(payload, "released_to_main")
        client = FakeIssueClient()
        LifecycleSyncEngine(client).sync(lifecycle_event)
        self.assertEqual(client.issues[1]["state"], "open")
        self.assertEqual(client.closed_issue_calls, [])

    def test_released_to_main_skips_already_closed_issue(self):
        client = FakeIssueClient()
        client.issues[1]["state"] = "closed"
        LifecycleSyncEngine(client).sync(event("released_to_main", closing_issues=(1,)))
        self.assertEqual(client.closed_issue_calls, [])

    def test_rejects_malformed_sha(self):
        with self.assertRaisesRegex(ValueError, "40 hexadecimal"):
            event(sha="bad")

    def test_pull_request_target_maps_all_five_lifecycle_transitions(self):
        cases = (
            ("opened", False, "release/2026-12-09", [], "linked_in_review"),
            ("edited", False, "release/2026-12-09", [], "linked_in_review"),
            ("synchronize", False, "release/2026-12-09", [], "linked_in_review"),
            ("reopened", False, "release/2026-12-09", [], "linked_in_review"),
            ("labeled", False, "release/2026-12-09", [{"name": "release-train"}], "in_release_train"),
            ("unlabeled", False, "release/2026-12-09", [{"name": "owner-blocked"}], "returned_blocked"),
            ("closed", False, "release/2026-12-09", [], "returned_blocked"),
            ("closed", True, "release/2026-12-09", [], "integrated_daily_branch"),
            ("closed", True, "main", [], "released_to_main"),
        )
        for action, merged, base, labels, expected in cases:
            with self.subTest(action=action, base=base, labels=labels):
                payload = {"action": action, "pull_request": {
                    "number": 42, "body": "Closes #1", "labels": labels,
                    "merged": merged, "base": {"ref": base},
                    "head": {"ref": "feature/work", "sha": SHA},
                    "html_url": "https://github.com/oahcom/AiMemoryBrainArchitecture/pull/42",
                }}
                with mock.patch.dict(os.environ, {"GITHUB_EVENT_NAME": "pull_request_target"}):
                    lifecycle_event = event_from_payload(payload)
                self.assertEqual(lifecycle_event.stage, expected)

    def test_pull_request_target_merged_close_is_idempotent_with_main_push(self):
        pull_request = {
            "number": 42, "body": "Closes #1", "labels": [], "merged": True,
            "base": {"ref": "main"},
            "head": {"ref": "feature/work", "sha": SHA},
            "html_url": "https://github.com/oahcom/AiMemoryBrainArchitecture/pull/42",
        }
        client = FakeIssueClient()
        client.pull_requests = [pull_request]
        with tempfile.NamedTemporaryFile("w", encoding="utf-8") as event_file:
            json.dump({"action": "closed", "pull_request": pull_request}, event_file)
            event_file.flush()
            with mock.patch.dict(os.environ, {
                "GITHUB_EVENT_NAME": "pull_request_target", "GITHUB_TOKEN": "test-token",
                "GITHUB_REPOSITORY": "oahcom/AiMemoryBrainArchitecture",
            }, clear=False), mock.patch(
                "scripts.ci.pr_issue_lifecycle.GitHubIssueClient", return_value=client
            ):
                self.assertEqual(main(["--event-path", event_file.name]), 0)
        push_payload = {
            "ref": "refs/heads/main", "commits": [{"id": SHA}],
            "head_commit": {"id": SHA}, "after": SHA,
        }
        with tempfile.NamedTemporaryFile("w", encoding="utf-8") as event_file:
            json.dump(push_payload, event_file)
            event_file.flush()
            with mock.patch.dict(os.environ, {
                "GITHUB_EVENT_NAME": "push", "GITHUB_TOKEN": "test-token",
                "GITHUB_REPOSITORY": "oahcom/AiMemoryBrainArchitecture",
            }, clear=False), mock.patch(
                "scripts.ci.pr_issue_lifecycle.GitHubIssueClient", return_value=client
            ):
                self.assertEqual(main(["--event-path", event_file.name]), 0)
        self.assertEqual(len(client.comments[1]), 1)
        self.assertEqual(client.labels[1], {STAGE_LABELS["released_to_main"]})
        self.assertEqual(client.closed_issue_calls, [1])


class WorkflowSecurityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.workflow = (
            Path(__file__).resolve().parents[2]
            / ".github" / "workflows" / "pr-issue-lifecycle.yml"
        ).read_text(encoding="utf-8")

    def job_section(self, name):
        match = re.search(
            rf"(?ms)^  {re.escape(name)}:\n(.*?)(?=^  [A-Za-z0-9_-]+:\n|\Z)",
            self.workflow,
        )
        self.assertIsNotNone(match, f"missing workflow job {name}")
        return match.group(1)

    def test_pull_request_validation_job_has_no_write_token(self):
        top_permissions = re.search(
            r"(?m)^permissions:\n(?P<body>(?:^ {2}[^ ].*\n)+)", self.workflow
        )
        self.assertIsNotNone(top_permissions)
        self.assertRegex(top_permissions.group("body"), r"(?m)^  contents: read$")
        self.assertNotRegex(top_permissions.group("body"), r"issues:\s*write")

        job = self.job_section("validate-pr-issue-link")
        self.assertIn("github.event_name == 'pull_request'", job)
        self.assertIn("github.event_name == 'workflow_dispatch'", job)
        self.assertIn("permissions:", job)
        self.assertRegex(job, r"(?m)^      contents: read$")
        self.assertNotIn("issues: write", job)
        self.assertNotIn("GITHUB_TOKEN", job)
        self.assertIn("--validate-only --repo \"${GITHUB_REPOSITORY}\"", job)
        self.assertIn("persist-credentials: false", job)

    def test_validate_job_uses_trusted_base_for_actual_linkage_gate(self):
        job = self.job_section("validate-pr-issue-link")
        self.assertIn("ref: " + "$" + "{{ github.event.pull_request.base.sha }}", job)
        self.assertIn("path: .trusted-base", job)
        self.assertIn(".trusted-base/scripts/ci/pr_issue_lifecycle.py", job)
        self.assertIn("Bootstrap mode: validator not yet present on base SHA", job)
        self.assertGreaterEqual(job.count("persist-credentials: false"), 2)
        self.assertNotIn("GITHUB_TOKEN", job)
        self.assertLess(job.index("Run lifecycle unit tests"), job.index("Checkout trusted base validator"))
        self.assertIn("GITHUB_EVENT_PATH: ${{ github.event_path }}", job)
        self.assertIn("shell: bash", job)
        self.assertIn("run: |", job)
        self.assertNotIn("GITHUB_TOKEN", job)

    def test_write_token_is_confined_to_trusted_sync_job(self):
        self.assertRegex(
            self.workflow,
            r"(?ms)^  pull_request_target:\n    branches: \[main, \"release/\*\"\]\n    types: \[opened, edited, synchronize, reopened, labeled, unlabeled, closed\]",
        )
        job = self.job_section("sync-issue-lifecycle")
        self.assertIn("github.event_name == 'pull_request_target'", job)
        self.assertIn("github.event_name == 'push'", job)
        self.assertIn("github.event_name == 'workflow_dispatch'", job)
        self.assertIn("issues: write", job)
        self.assertIn("pull-requests: read", job)
        self.assertIn("GITHUB_TOKEN", job)
        self.assertIn("ref: ${{ github.event_name == 'pull_request_target' && github.event.pull_request.base.sha || github.ref }}", job)
        self.assertIn("github.ref", job)
        self.assertIn("persist-credentials: false", job)
        self.assertNotIn("pull_request.head", job)
        self.assertNotIn("head.sha", job)
        self.assertNotIn("head.ref", job)
        for untrusted_field in ("github.event.pull_request.title", "github.event.pull_request.body", "github.event.pull_request.head"):
            self.assertNotIn(untrusted_field, job)
        run_scripts = re.findall(r"(?ms)^        run: \|\n(.*?)(?=^\S|\Z)", job)
        self.assertTrue(run_scripts)
        for script in run_scripts:
            self.assertNotRegex(script, r"\$\{\{[^}]*github\.event\.pull_request\.(?:title|body|head)")


if __name__ == "__main__":
    unittest.main()
