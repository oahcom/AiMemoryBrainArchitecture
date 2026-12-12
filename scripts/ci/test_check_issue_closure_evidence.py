#!/usr/bin/env python3
"""Regression tests for connected-event pull_request marker enforcement."""

from __future__ import annotations

import unittest
from unittest.mock import patch

from check_issue_closure_audit import FixtureClient, audit_issue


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


if __name__ == "__main__":
    unittest.main()
