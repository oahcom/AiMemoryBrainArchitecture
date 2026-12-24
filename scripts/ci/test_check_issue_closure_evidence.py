#!/usr/bin/env python3
"""Regression tests for connected-event pull_request marker enforcement."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

_CI_DIR = str(Path(__file__).resolve().parent)
if _CI_DIR not in sys.path:
    sys.path.insert(0, _CI_DIR)

import check_issue_closure_audit
import issue_closure_evidence
from check_issue_closure_audit import (
    FixtureClient,
    _is_other_repo_source,
    audit_issue,
)


TARGET_REPO = "oahcom/AiMemoryBrainArchitecture"


class ConnectedEventPullRequestMarkerTestCase(unittest.TestCase):
    def _base_fixture(self, **overrides):
        fixture = {
            "issue": {
                "number": 10,
                "state": "closed",
                "closed_at": "2026-12-12T02:00:05Z",
                "labels": [],
            },
            "timeline_pages": [
                [
                    {
                        "id": 777001,
                        "event": "closed",
                        "created_at": "2026-12-12T02:00:05Z",
                        "actor": {"id": 42},
                    }
                ]
            ],
        }
        fixture.update(overrides)
        return fixture

    def test_enforce_reopens_when_connected_ordinary_issue_number_collides_with_merged_pr(
        self,
    ):
        fixture = self._base_fixture(
            pull_requests={
                "77": {
                    "number": 77,
                    "state": "closed",
                    "merged_at": "2026-12-12T01:00:00Z",
                    "base": {"ref": "main"},
                    "merge_commit_sha": "mainsha777777",
                }
            },
            timeline_pages=[
                [
                    {
                        "id": 777020,
                        "event": "connected",
                        "source": {
                            "issue": {
                                "number": 77,
                                "state": "closed",
                            }
                        },
                    },
                    {
                        "id": 777021,
                        "event": "closed",
                        "created_at": "2026-12-12T02:00:05Z",
                        "actor": {"id": 42},
                    },
                ]
            ],
        )
        client = FixtureClient(fixture)
        with patch.object(
            client, "get_pull_request", wraps=client.get_pull_request
        ) as get_pr:
            result = audit_issue(
                client, "oahcom/AiMemoryBrainArchitecture", 10, enforce=True
            )
        get_pr.assert_not_called()
        self.assertEqual(result.verdict, "ENFORCED_REOPENED")
        self.assertEqual(result.enforcement_action, "REOPENED_MISSING_EVIDENCE")
        self.assertEqual(result.evidence_status, "MISSING_CLOSURE_EVIDENCE")
        self.assertEqual(client.reopened_issues, [10])

    def test_enforce_keeps_closed_when_connected_pr_with_marker_merged_to_main(self):
        fixture = self._base_fixture(
            pull_requests={
                "77": {
                    "number": 77,
                    "state": "closed",
                    "merged_at": "2026-12-12T01:00:00Z",
                    "base": {"ref": "main"},
                    "merge_commit_sha": "mainsha777777",
                }
            },
            timeline_pages=[
                [
                    {
                        "id": 777022,
                        "event": "connected",
                        "source": {
                            "issue": {
                                "number": 77,
                                "state": "closed",
                                "pull_request": {
                                    "url": "https://api.github.com/repos/oahcom/AiMemoryBrainArchitecture/pulls/77",
                                },
                            }
                        },
                    },
                    {
                        "id": 777023,
                        "event": "closed",
                        "created_at": "2026-12-12T02:00:05Z",
                        "actor": {"id": 42},
                    },
                ]
            ],
        )
        client = FixtureClient(fixture)
        result = audit_issue(
            client, "oahcom/AiMemoryBrainArchitecture", 10, enforce=True
        )
        self.assertEqual(result.verdict, "VERIFIED")
        self.assertEqual(result.enforcement_action, "ENFORCE_EVIDENCE_OK")
        self.assertEqual(result.evidence_status, "EVIDENCE_PR_MERGED_TO_MAIN:#77")
        self.assertEqual(client.reopened_issues, [])

    def test_connected_top_level_pull_request_same_repo_base_full_name_keeps_closed(
        self,
    ):
        fixture = self._base_fixture(
            timeline_pages=[
                [
                    {
                        "id": 777024,
                        "event": "connected",
                        "pull_request": {
                            "number": 77,
                            "merged_at": "2026-12-12T01:00:00Z",
                            "base": {
                                "ref": "main",
                                "repo": {"full_name": TARGET_REPO},
                            },
                        },
                    },
                    {
                        "id": 777025,
                        "event": "closed",
                        "created_at": "2026-12-12T02:00:05Z",
                        "actor": {"id": 42},
                    },
                ]
            ],
        )
        client = FixtureClient(fixture)
        result = audit_issue(client, TARGET_REPO, 10, enforce=True)
        self.assertEqual(result.verdict, "VERIFIED")
        self.assertEqual(result.enforcement_action, "ENFORCE_EVIDENCE_OK")
        self.assertEqual(result.evidence_status, "EVIDENCE_PR_MERGED_TO_MAIN:#77")
        self.assertEqual(client.reopened_issues, [])

    def test_connected_top_level_pull_request_cross_repo_base_full_name_reopens(self):
        fixture = self._base_fixture(
            pull_requests={
                "77": {
                    "number": 77,
                    "state": "closed",
                    "merged_at": "2026-12-12T01:00:00Z",
                    "base": {"ref": "main"},
                    "merge_commit_sha": "mainsha777777",
                }
            },
            timeline_pages=[
                [
                    {
                        "id": 777026,
                        "event": "connected",
                        "pull_request": {
                            "number": 77,
                            "merged_at": "2026-12-12T01:00:00Z",
                            "base": {
                                "ref": "main",
                                "repo": {"full_name": "other-org/other-repo"},
                            },
                        },
                    },
                    {
                        "id": 777027,
                        "event": "closed",
                        "created_at": "2026-12-12T02:00:05Z",
                        "actor": {"id": 42},
                    },
                ]
            ],
        )
        client = FixtureClient(fixture)
        with patch.object(
            client, "get_pull_request", wraps=client.get_pull_request
        ) as get_pr:
            result = audit_issue(client, TARGET_REPO, 10, enforce=True)
        get_pr.assert_not_called()
        self.assertEqual(result.verdict, "ENFORCED_REOPENED")
        self.assertEqual(result.enforcement_action, "REOPENED_MISSING_EVIDENCE")
        self.assertEqual(result.evidence_status, "MISSING_CLOSURE_EVIDENCE")
        self.assertEqual(client.reopened_issues, [10])

    def test_non_mapping_pull_request_fields_are_ignored_safely(self):
        for bad_pr in (
            True,
            77,
            f"https://api.github.com/repos/{TARGET_REPO}/pulls/77",
            [],
        ):
            for event_shape in ("source_issue", "top_level"):
                with self.subTest(bad_pr=bad_pr, event_shape=event_shape):
                    if event_shape == "source_issue":
                        connected_event = {
                            "id": 777030,
                            "event": "connected",
                            "source": {
                                "issue": {
                                    "number": 77,
                                    "pull_request": bad_pr,
                                }
                            },
                        }
                    else:
                        connected_event = {
                            "id": 777030,
                            "event": "connected",
                            "pull_request": bad_pr,
                        }
                    fixture = self._base_fixture(
                        pull_requests={
                            "77": {
                                "number": 77,
                                "state": "closed",
                                "merged_at": "2026-12-12T01:00:00Z",
                                "base": {"ref": "main"},
                            }
                        },
                        timeline_pages=[
                            [
                                connected_event,
                                {
                                    "id": 777031,
                                    "event": "closed",
                                    "created_at": "2026-12-12T02:00:05Z",
                                    "actor": {"id": 42},
                                },
                            ]
                        ],
                    )
                    client = FixtureClient(fixture)
                    with patch.object(
                        client, "get_pull_request", wraps=client.get_pull_request
                    ) as get_pr:
                        result = audit_issue(client, TARGET_REPO, 10, enforce=True)
                    get_pr.assert_not_called()
                    self.assertEqual(result.verdict, "ENFORCED_REOPENED")
                    self.assertEqual(result.evidence_status, "MISSING_CLOSURE_EVIDENCE")
                    self.assertEqual(client.reopened_issues, [10])

    def test_empty_pull_request_without_repo_metadata_fails_closed(self):
        fixture = self._base_fixture(
            pull_requests={
                "77": {
                    "number": 77,
                    "state": "closed",
                    "merged_at": "2026-12-12T01:00:00Z",
                    "base": {"ref": "main"},
                }
            },
            timeline_pages=[
                [
                    {
                        "id": 777032,
                        "event": "connected",
                        "source": {
                            "issue": {
                                "number": 77,
                                "pull_request": {},
                            }
                        },
                    },
                    {
                        "id": 777033,
                        "event": "closed",
                        "created_at": "2026-12-12T02:00:05Z",
                        "actor": {"id": 42},
                    },
                ]
            ],
        )
        client = FixtureClient(fixture)
        with patch.object(
            client, "get_pull_request", wraps=client.get_pull_request
        ) as get_pr:
            result = audit_issue(client, TARGET_REPO, 10, enforce=True)
        get_pr.assert_not_called()
        self.assertEqual(result.verdict, "ENFORCED_REOPENED")
        self.assertEqual(result.evidence_status, "MISSING_CLOSURE_EVIDENCE")
        self.assertEqual(client.reopened_issues, [10])


class RepositoryOwnershipFailClosedTestCase(unittest.TestCase):
    def test_src_issue_url_and_html_url_ownership(self):
        self.assertFalse(
            _is_other_repo_source(
                {"url": f"https://api.github.com/repos/{TARGET_REPO}/issues/77"},
                TARGET_REPO,
                {},
            )
        )
        self.assertFalse(
            _is_other_repo_source(
                {"html_url": f"https://github.com/{TARGET_REPO}/pull/77"},
                TARGET_REPO,
                {},
            )
        )
        self.assertTrue(
            _is_other_repo_source(
                {"url": "https://api.github.com/repos/other-org/other-repo/issues/77"},
                TARGET_REPO,
                {},
            )
        )
        self.assertTrue(
            _is_other_repo_source(
                {"html_url": "https://github.com/other-org/other-repo/pull/77"},
                TARGET_REPO,
                {},
            )
        )
        self.assertTrue(
            _is_other_repo_source(
                {"url": "https://example.com/not-a-github-issue"},
                TARGET_REPO,
                {},
            )
        )

    def test_malformed_or_cross_repo_repository_url_fails_closed(self):
        self.assertFalse(
            _is_other_repo_source(
                {"repository_url": f"https://api.github.com/repos/{TARGET_REPO}"},
                TARGET_REPO,
                {},
            )
        )
        for bad_repo_url in (
            f"https://github.com/{TARGET_REPO}",
            "https://example.com/no-repos-segment",
            "https://api.github.com/repos/other-org/other-repo",
            "https://api.github.com/repos/only-owner",
            "",
        ):
            with self.subTest(bad_repo_url=bad_repo_url):
                self.assertTrue(
                    _is_other_repo_source(
                        {"repository_url": bad_repo_url},
                        TARGET_REPO,
                        {},
                    )
                )

    def test_unparseable_pr_urls_and_empty_metadata_fail_closed(self):
        for pr_snippet in (
            {},
            {"url": "https://example.com/not-a-pr-url"},
            {"html_url": "https://github.com/oahcom/AiMemoryBrainArchitecture/commits/abc"},
            {"url": "https://api.github.com/repos/other-org/other-repo/pulls/77"},
            {"base": "not-a-mapping"},
            {"base": {"ref": "main"}},
            {"base": {"ref": "main", "repo": {}}},
            {"base": {"ref": "main", "repo": {"full_name": "other-org/other-repo"}}},
        ):
            with self.subTest(pr_snippet=pr_snippet):
                self.assertTrue(
                    _is_other_repo_source(None, TARGET_REPO, pr_snippet)
                )

    def test_top_level_pr_base_repo_and_conflict_checks(self):
        self.assertFalse(
            _is_other_repo_source(
                None,
                TARGET_REPO,
                {"base": {"ref": "main", "repo": {"full_name": TARGET_REPO}}},
            )
        )
        self.assertTrue(
            _is_other_repo_source(
                {"repository": {"full_name": TARGET_REPO}},
                TARGET_REPO,
                {"url": "https://api.github.com/repos/other-org/other-repo/pulls/77"},
            )
        )
        self.assertTrue(
            _is_other_repo_source(
                {"repository": {"full_name": TARGET_REPO}},
                None,
                {},
            )
        )


class FacadeExportsConsistencyTestCase(unittest.TestCase):
    def test_check_issue_closure_audit_reexports_all_evidence_symbols(self):
        defined_symbols = sorted(
            name
            for name, obj in vars(issue_closure_evidence).items()
            if not name.startswith("__")
            and (
                getattr(obj, "__module__", None) == issue_closure_evidence.__name__
                or name.isupper()
            )
        )
        self.assertTrue(defined_symbols)
        for symbol in defined_symbols:
            with self.subTest(symbol=symbol):
                self.assertTrue(
                    hasattr(check_issue_closure_audit, symbol),
                    f"check_issue_closure_audit missing re-export: {symbol}",
                )
                self.assertIs(
                    getattr(check_issue_closure_audit, symbol),
                    getattr(issue_closure_evidence, symbol),
                )


if __name__ == "__main__":
    unittest.main()
