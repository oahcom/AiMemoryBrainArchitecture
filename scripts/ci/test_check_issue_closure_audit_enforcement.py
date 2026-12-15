#!/usr/bin/env python3
"""Active enforcement tests for the GitHub Issue closure audit."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from check_issue_closure_audit import (
    WAIVER_LABELS,
    FixtureClient,
    GitHubClient,
    PermanentAuditError,
    RetryableAuditError,
    audit_issue,
)
import issue_closure_evidence


class ActiveEnforcementTestCase(unittest.TestCase):
    def _base_fixture(self, **overrides):
        fixture = {
            "issue": {
                "number": 2692,
                "state": "closed",
                "closed_at": "2026-12-04T06:00:00Z",
                "labels": [],
            },
            "timeline_pages": [
                [
                    {
                        "id": 777001,
                        "event": "closed",
                        "created_at": "2026-12-04T06:00:00Z",
                        "actor": {"id": 42},
                    }
                ]
            ],
        }
        fixture.update(overrides)
        return fixture

    def test_enforce_reopens_issue_without_evidence(self):
        client = FixtureClient(self._base_fixture())
        result = audit_issue(
            client, "oahcom/AiMemoryBrainArchitecture", 2692, enforce=True
        )
        self.assertEqual(result.verdict, "ENFORCED_REOPENED")
        self.assertEqual(result.enforcement_action, "REOPENED_MISSING_EVIDENCE")
        self.assertEqual(client.reopened_issues, [2692])
        self.assertEqual(client.added_labels, [(2692, ["closure-audit-reopened"])])
        self.assertEqual(len(client.comments), 1)
        self.assertIn("aimba-closure-audit:gen=777001", client.comments[0]["body"])

    def test_enforce_keeps_closed_when_commit_evidence_present(self):
        fixture = self._base_fixture(
            compare_statuses={"abc123def456": "ahead"},
            timeline_pages=[
                [
                    {
                        "id": 777002,
                        "event": "closed",
                        "created_at": "2026-12-04T06:00:00Z",
                        "actor": {"id": 42},
                        "commit_id": "abc123def456",
                    }
                ]
            ]
        )
        client = FixtureClient(fixture)
        result = audit_issue(
            client, "oahcom/AiMemoryBrainArchitecture", 2692, enforce=True
        )
        self.assertEqual(result.verdict, "VERIFIED")
        self.assertEqual(result.enforcement_action, "ENFORCE_EVIDENCE_OK")
        self.assertEqual(result.evidence_status, "EVIDENCE_COMMIT_IN_MAIN:abc123def456")
        self.assertEqual(client.reopened_issues, [])

    def test_enforce_reopens_when_commit_not_in_main(self):
        fixture = self._base_fixture(
            compare_statuses={"deadbeef0001": "behind"},
            timeline_pages=[
                [
                    {
                        "id": 777010,
                        "event": "closed",
                        "created_at": "2026-12-12T01:00:00Z",
                        "actor": {"id": 42},
                        "commit_id": "deadbeef0001",
                    }
                ]
            ],
        )
        client = FixtureClient(fixture)
        result = audit_issue(
            client, "oahcom/AiMemoryBrainArchitecture", 2692, enforce=True
        )
        self.assertEqual(result.verdict, "ENFORCED_REOPENED")
        self.assertEqual(result.enforcement_action, "REOPENED_MISSING_EVIDENCE")
        self.assertEqual(result.evidence_status, "COMMIT_NOT_IN_MAIN:deadbeef0001")
        self.assertEqual(client.reopened_issues, [2692])
        self.assertIn("non-`main` branch", client.comments[0]["body"])

    def test_enforce_reopens_when_pr_merged_only_to_release_branch(self):
        fixture = self._base_fixture(
            pull_requests={
                "3940": {
                    "number": 3940,
                    "state": "closed",
                    "merged_at": "2026-12-12T01:00:00Z",
                    "base": {"ref": "release/2026-12-12"},
                    "merge_commit_sha": "relsha123456",
                }
            },
            compare_statuses={"relsha123456": "behind"},
            timeline_pages=[
                [
                    {
                        "event": "cross-referenced",
                        "source": {
                            "issue": {
                                "number": 3940,
                                "state": "closed",
                                "pull_request": {
                                    "url": "https://api.github.com/repos/oahcom/AiMemoryBrainArchitecture/pulls/3940",
                                    "merged_at": "2026-12-12T01:00:00Z",
                                },
                            }
                        },
                    },
                    {
                        "id": 777011,
                        "event": "closed",
                        "created_at": "2026-12-12T01:00:05Z",
                        "actor": {"id": 42},
                    },
                ]
            ],
        )
        client = FixtureClient(fixture)
        result = audit_issue(
            client, "oahcom/AiMemoryBrainArchitecture", 2692, enforce=True
        )
        self.assertEqual(result.verdict, "ENFORCED_REOPENED")
        self.assertEqual(result.enforcement_action, "REOPENED_MISSING_EVIDENCE")
        self.assertEqual(
            result.evidence_status,
            "PR_MERGED_TO_NON_MAIN_ONLY:#3940->release/2026-12-12",
        )
        self.assertEqual(client.reopened_issues, [2692])
        self.assertIn("PR_MERGED_TO_NON_MAIN_ONLY:#3940->release/2026-12-12", client.comments[0]["body"])

    def test_enforce_reopens_when_connected_pr_merged_only_to_release_branch(self):
        fixture = self._base_fixture(
            pull_requests={
                "3941": {
                    "number": 3941,
                    "state": "closed",
                    "merged_at": "2026-12-12T01:00:00Z",
                    "base": {"ref": "release/2026-12-12"},
                    "merge_commit_sha": "relsha999999",
                }
            },
            compare_statuses={"relsha999999": "diverged"},
            timeline_pages=[
                [
                    {
                        "id": 777012,
                        "event": "connected",
                        "source": {
                            "issue": {
                                "number": 3941,
                                "pull_request": {
                                    "url": "https://api.github.com/repos/oahcom/AiMemoryBrainArchitecture/pulls/3941",
                                },
                            }
                        },
                    },
                    {
                        "id": 777013,
                        "event": "closed",
                        "created_at": "2026-12-12T01:00:05Z",
                        "actor": {"id": 42},
                    },
                ]
            ],
        )
        client = FixtureClient(fixture)
        result = audit_issue(
            client, "oahcom/AiMemoryBrainArchitecture", 2692, enforce=True
        )
        self.assertEqual(result.verdict, "ENFORCED_REOPENED")
        self.assertEqual(
            result.evidence_status,
            "PR_MERGED_TO_NON_MAIN_ONLY:#3941->release/2026-12-12",
        )
        self.assertEqual(client.reopened_issues, [2692])

    def test_enforce_keeps_closed_when_pr_merged_directly_to_main(self):
        fixture = self._base_fixture(
            pull_requests={
                "3950": {
                    "number": 3950,
                    "state": "closed",
                    "merged_at": "2026-12-12T02:00:00Z",
                    "base": {"ref": "main"},
                    "merge_commit_sha": "mainsha12345",
                }
            },
            timeline_pages=[
                [
                    {
                        "event": "cross-referenced",
                        "source": {
                            "issue": {
                                "number": 3950,
                                "state": "closed",
                                "pull_request": {
                                    "url": "https://api.github.com/repos/oahcom/AiMemoryBrainArchitecture/pulls/3950",
                                    "merged_at": "2026-12-12T02:00:00Z",
                                },
                            }
                        },
                    },
                    {
                        "id": 777014,
                        "event": "closed",
                        "created_at": "2026-12-12T02:00:05Z",
                        "actor": {"id": 42},
                    },
                ]
            ],
        )
        client = FixtureClient(fixture)
        result = audit_issue(
            client, "oahcom/AiMemoryBrainArchitecture", 2692, enforce=True
        )
        self.assertEqual(result.verdict, "VERIFIED")
        self.assertEqual(result.enforcement_action, "ENFORCE_EVIDENCE_OK")
        self.assertEqual(result.evidence_status, "EVIDENCE_PR_MERGED_TO_MAIN:#3950")
        self.assertEqual(client.reopened_issues, [])

    def test_enforce_keeps_closed_when_release_pr_merge_commit_promoted_to_main(self):
        fixture = self._base_fixture(
            pull_requests={
                "3951": {
                    "number": 3951,
                    "state": "closed",
                    "merged_at": "2026-12-12T02:00:00Z",
                    "base": {"ref": "release/2026-12-12"},
                    "merge_commit_sha": "promotedsha99",
                }
            },
            compare_statuses={"promotedsha99": "identical"},
            timeline_pages=[
                [
                    {
                        "event": "cross-referenced",
                        "source": {
                            "issue": {
                                "number": 3951,
                                "state": "closed",
                                "pull_request": {
                                    "url": "https://api.github.com/repos/oahcom/AiMemoryBrainArchitecture/pulls/3951",
                                    "merged_at": "2026-12-12T02:00:00Z",
                                },
                            }
                        },
                    },
                    {
                        "id": 777015,
                        "event": "closed",
                        "created_at": "2026-12-12T02:00:05Z",
                        "actor": {"id": 42},
                    },
                ]
            ],
        )
        client = FixtureClient(fixture)
        result = audit_issue(
            client, "oahcom/AiMemoryBrainArchitecture", 2692, enforce=True
        )
        self.assertEqual(result.verdict, "VERIFIED")
        self.assertEqual(result.enforcement_action, "ENFORCE_EVIDENCE_OK")
        self.assertEqual(
            result.evidence_status,
            "EVIDENCE_PR_PROMOTED_TO_MAIN:#3951:promotedsha9",
        )
        self.assertEqual(client.reopened_issues, [])

    def test_enforce_reopens_when_cross_referenced_pr_is_closed_but_unmerged(self):
        fixture = self._base_fixture(
            timeline_pages=[
                [
                    {
                        "event": "cross-referenced",
                        "source": {
                            "issue": {
                                "number": 3960,
                                "state": "closed",
                                "pull_request": {
                                    "url": "https://api.github.com/repos/oahcom/AiMemoryBrainArchitecture/pulls/3960",
                                    "merged_at": None,
                                },
                            }
                        },
                    },
                    {
                        "id": 777016,
                        "event": "closed",
                        "created_at": "2026-12-12T02:10:00Z",
                        "actor": {"id": 42},
                    },
                ]
            ],
        )
        client = FixtureClient(fixture)
        result = audit_issue(
            client, "oahcom/AiMemoryBrainArchitecture", 2692, enforce=True
        )
        self.assertEqual(result.verdict, "ENFORCED_REOPENED")
        self.assertEqual(result.enforcement_action, "REOPENED_MISSING_EVIDENCE")
        self.assertEqual(result.evidence_status, "PR_NOT_MERGED:#3960")
        self.assertEqual(client.reopened_issues, [2692])

    def test_enforce_reopens_when_cross_repo_pr_snippet_collides_with_local_pr_number(
        self,
    ):
        for url_field, url_value in (
            ("url", "https://api.github.com/repos/other-org/other-repo/pulls/3950"),
            ("html_url", "https://github.com/other-org/other-repo/pull/3950"),
        ):
            with self.subTest(url_field=url_field):
                fixture = self._base_fixture(
                    pull_requests={
                        "3950": {
                            "number": 3950,
                            "state": "closed",
                            "merged_at": "2026-12-12T02:00:00Z",
                            "base": {"ref": "main"},
                            "merge_commit_sha": "mainsha12345",
                        }
                    },
                    timeline_pages=[
                        [
                            {
                                "event": "cross-referenced",
                                "source": {
                                    "issue": {
                                        "number": 3950,
                                        "state": "closed",
                                        "pull_request": {
                                            url_field: url_value,
                                            "merged_at": "2026-12-12T02:00:00Z",
                                        },
                                    }
                                },
                            },
                            {
                                "id": 777016,
                                "event": "closed",
                                "created_at": "2026-12-12T02:00:05Z",
                                "actor": {"id": 42},
                            },
                        ]
                    ],
                )
                client = FixtureClient(fixture)
                result = audit_issue(
                    client, "oahcom/AiMemoryBrainArchitecture", 2692, enforce=True
                )
                self.assertEqual(result.verdict, "ENFORCED_REOPENED")
                self.assertEqual(result.enforcement_action, "REOPENED_MISSING_EVIDENCE")
                self.assertEqual(result.evidence_status, "MISSING_CLOSURE_EVIDENCE")
                self.assertEqual(client.reopened_issues, [2692])

    def test_github_client_compare_commit_to_main_and_not_found(self):
        client = GitHubClient(token="test-token")
        with patch.object(client, "_request", return_value=({"status": "ahead"}, None)) as req:
            self.assertEqual(
                client.compare_commit_to_main("oahcom/AiMemoryBrainArchitecture", "abc123"),
                "ahead",
            )
        self.assertEqual(
            req.call_args.args[0],
            "https://api.github.com/repos/oahcom/AiMemoryBrainArchitecture/compare/abc123...main",
        )

        with patch.object(
            client,
            "_request",
            side_effect=PermanentAuditError("GitHub API HTTP 404: Not Found"),
        ):
            self.assertEqual(
                client.compare_commit_to_main("oahcom/AiMemoryBrainArchitecture", "missing000"),
                "not_found",
            )

    def test_enforce_keeps_closed_when_waiver_label_present(self):
        fixture = self._base_fixture()
        fixture["issue"]["labels"] = [{"name": "closure-waived"}]
        client = FixtureClient(fixture)
        result = audit_issue(
            client, "oahcom/AiMemoryBrainArchitecture", 2692, enforce=True
        )
        self.assertEqual(result.verdict, "VERIFIED")
        self.assertEqual(result.enforcement_action, "ENFORCE_WAIVED")
        self.assertEqual(client.reopened_issues, [])

    def test_enforce_is_idempotent_when_marker_exists_and_issue_already_open(self):
        fixture = self._base_fixture(
            comments=[{"id": 100, "body": "<!-- aimba-closure-audit:gen=777001 -->"}],
            pre_write_issue={"number": 2692, "state": "open", "closed_at": None},
        )
        client = FixtureClient(fixture)
        result = audit_issue(client, "oahcom/AiMemoryBrainArchitecture", 2692, enforce=True)
        self.assertEqual(result.verdict, "VERIFIED")
        self.assertEqual(result.enforcement_action, "SKIPPED_ALREADY_ENFORCED")
        self.assertEqual(client.reopened_issues, [])
        self.assertEqual(len(client.comments), 1)

    def test_enforce_recovers_and_reopens_when_marker_exists_but_issue_still_closed(self):
        """Crash recovery: pre-existing generation marker with Issue still closed must still reopen without duplicating comment."""
        fixture = self._base_fixture(
            comments=[{"id": 100, "body": "<!-- aimba-closure-audit:gen=777001 -->"}]
        )
        client = FixtureClient(fixture)
        result = audit_issue(client, "oahcom/AiMemoryBrainArchitecture", 2692, enforce=True)
        self.assertEqual(result.verdict, "ENFORCED_REOPENED")
        self.assertEqual(result.enforcement_action, "REOPENED_MISSING_EVIDENCE")
        self.assertEqual(client.reopened_issues, [2692])
        self.assertEqual(len(client.comments), 1)

    def test_enforce_aborts_when_stale_before_write(self):
        fixture = self._base_fixture(
            pre_write_issue={"number": 2692, "state": "open", "closed_at": None}
        )
        client = FixtureClient(fixture)
        result = audit_issue(client, "oahcom/AiMemoryBrainArchitecture", 2692, enforce=True)
        self.assertEqual(result.verdict, "STALE_GENERATION")
        self.assertTrue(result.stale_generation)
        self.assertEqual(client.reopened_issues, [])
        self.assertEqual(client.comments, [])

    def test_enforce_reopens_before_writing_marker_so_reopen_failure_leaves_no_marker(self):
        fixture = self._base_fixture(simulate_error={"reopen": "http_503"})
        client = FixtureClient(fixture)
        result = audit_issue(client, "oahcom/AiMemoryBrainArchitecture", 2692, enforce=True)
        self.assertEqual(result.verdict, "RETRYABLE_FAILURE")
        self.assertEqual(client.reopened_issues, [])
        self.assertEqual(client.deleted_comment_ids, [])
        self.assertEqual(client.comments, [])

    def test_enforce_does_not_waive_needs_owner_triage_label(self):
        self.assertNotIn("needs-owner-triage", WAIVER_LABELS)
        fixture = self._base_fixture()
        fixture["issue"]["labels"] = [{"name": "needs-owner-triage"}]
        client = FixtureClient(fixture)
        result = audit_issue(
            client, "oahcom/AiMemoryBrainArchitecture", 2692, enforce=True
        )
        self.assertEqual(result.verdict, "ENFORCED_REOPENED")
        self.assertEqual(result.enforcement_action, "REOPENED_MISSING_EVIDENCE")
        self.assertEqual(client.reopened_issues, [2692])

    def test_enforce_aborts_on_same_timestamp_different_closed_event_id_toctou(self):
        fixture = self._base_fixture(
            pre_write_issue={
                "number": 2692,
                "state": "closed",
                "closed_at": "2026-12-04T06:00:00Z",
                "labels": [],
            },
            pre_write_timeline_pages=[
                [
                    {
                        "id": 777002,
                        "event": "closed",
                        "created_at": "2026-12-04T06:00:00Z",
                        "actor": {"id": 42},
                    },
                ]
            ],
        )
        client = FixtureClient(fixture)
        result = audit_issue(
            client, "oahcom/AiMemoryBrainArchitecture", 2692, enforce=True
        )
        self.assertEqual(result.verdict, "STALE_GENERATION")
        self.assertTrue(result.stale_generation)
        self.assertEqual(client.reopened_issues, [])
        self.assertEqual(client.comments, [])

    def test_enforce_aborts_on_same_timestamp_different_actor_id_toctou(self):
        fixture = self._base_fixture(
            pre_write_issue={
                "number": 2692,
                "state": "closed",
                "closed_at": "2026-12-04T06:00:00Z",
                "labels": [],
            },
            pre_write_timeline_pages=[
                [
                    {
                        "id": 777001,
                        "event": "closed",
                        "created_at": "2026-12-04T06:00:00Z",
                        "actor": {"id": 99},
                    }
                ]
            ],
        )
        client = FixtureClient(fixture)
        result = audit_issue(
            client, "oahcom/AiMemoryBrainArchitecture", 2692, enforce=True
        )
        self.assertEqual(result.verdict, "STALE_GENERATION")
        self.assertTrue(result.stale_generation)
        self.assertEqual(client.reopened_issues, [])
        self.assertEqual(client.comments, [])

    def test_enforce_fails_closed_on_pr_lookup_http_401_and_403_without_reopen(self):
        """HTTP 401/403 on get_pull_request must fail-closed and never reopen."""
        for err_kind in ("http_401", "http_403"):
            with self.subTest(err_kind=err_kind):
                fixture = self._base_fixture(
                    timeline_pages=[
                        [
                            {
                                "id": 777020,
                                "event": "cross-referenced",
                                "created_at": "2026-12-12T02:00:00Z",
                                "source": {
                                    "issue": {
                                        "number": 3999,
                                        "pull_request": {
                                            "url": "https://api.github.com/repos/oahcom/AiMemoryBrainArchitecture/pulls/3999"
                                        },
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
                    simulate_error={"get_pull_request": err_kind},
                )
                client = FixtureClient(fixture)
                result = audit_issue(
                    client, "oahcom/AiMemoryBrainArchitecture", 2692, enforce=True
                )
                self.assertEqual(result.verdict, "RETRYABLE_FAILURE")
                self.assertEqual(client.reopened_issues, [])
                self.assertEqual(client.comments, [])

    def test_enforce_fails_closed_on_non_404_422_permanent_pr_error(self):
        """Non-404/422 PermanentAuditError from get_pull_request must not cache None or reopen."""
        fixture = self._base_fixture(
            timeline_pages=[
                [
                    {
                        "id": 777025,
                        "event": "cross-referenced",
                        "created_at": "2026-12-12T02:00:00Z",
                        "source": {
                            "issue": {
                                "number": 3997,
                                "pull_request": {
                                    "url": "https://api.github.com/repos/oahcom/AiMemoryBrainArchitecture/pulls/3997"
                                },
                            }
                        },
                    },
                    {
                        "id": 777026,
                        "event": "closed",
                        "created_at": "2026-12-12T02:00:05Z",
                        "actor": {"id": 42},
                    },
                ]
            ],
        )
        client = FixtureClient(fixture)
        with patch.object(
            client,
            "get_pull_request",
            side_effect=PermanentAuditError("GitHub API HTTP 401: Bad credentials"),
        ):
            result = audit_issue(
                client, "oahcom/AiMemoryBrainArchitecture", 2692, enforce=True
            )
        self.assertEqual(result.verdict, "PERMANENT_FAILURE")
        self.assertEqual(client.reopened_issues, [])
        self.assertEqual(client.comments, [])

    def test_enforce_fails_closed_on_pr_lookup_http_404_and_422(self):
        """HTTP 404/422 on get_pull_request must fail-closed and never reopen."""
        for err_kind in ("http_404", "http_422"):
            with self.subTest(err_kind=err_kind):
                fixture = self._base_fixture(
                    timeline_pages=[
                        [
                            {
                                "id": 777030,
                                "event": "cross-referenced",
                                "created_at": "2026-12-12T02:00:00Z",
                                "source": {
                                    "issue": {
                                        "number": 3998,
                                        "pull_request": {
                                            "url": "https://api.github.com/repos/oahcom/AiMemoryBrainArchitecture/pulls/3998"
                                        },
                                    }
                                },
                            },
                            {
                                "id": 777031,
                                "event": "closed",
                                "created_at": "2026-12-12T02:00:05Z",
                                "actor": {"id": 42},
                            },
                        ]
                    ],
                    simulate_error={"get_pull_request": err_kind},
                )
                client = FixtureClient(fixture)
                result = audit_issue(
                    client, "oahcom/AiMemoryBrainArchitecture", 2692, enforce=True
                )
                self.assertEqual(result.verdict, "PERMANENT_FAILURE")
                self.assertEqual(client.reopened_issues, [])
                self.assertEqual(client.comments, [])

    def test_enforce_skips_reopen_when_waiver_label_added_before_write(self):
        """Adding closure-waived between final audit and pre-write recheck must skip reopen."""
        fixture = self._base_fixture(
            pre_write_issue={
                "number": 2692,
                "state": "closed",
                "closed_at": "2026-12-04T06:00:00Z",
                "labels": [{"name": "closure-waived"}],
            },
        )
        client = FixtureClient(fixture)
        result = audit_issue(
            client, "oahcom/AiMemoryBrainArchitecture", 2692, enforce=True
        )
        self.assertEqual(result.verdict, "VERIFIED")
        self.assertEqual(result.enforcement_action, "SKIPPED_WAIVED_BEFORE_WRITE")
        self.assertEqual(client.reopened_issues, [])
        self.assertEqual(client.comments, [])
        self.assertEqual(client.added_labels, [])

    def test_enforce_skips_reopen_when_waiver_state_reason_set_before_write(self):
        """Changing state_reason to not_planned/duplicate before write must skip reopen."""
        for reason in ("not_planned", "duplicate"):
            with self.subTest(state_reason=reason):
                fixture = self._base_fixture(
                    pre_write_issue={
                        "number": 2692,
                        "state": "closed",
                        "state_reason": reason,
                        "closed_at": "2026-12-04T06:00:00Z",
                        "labels": [],
                    },
                )
                client = FixtureClient(fixture)
                result = audit_issue(
                    client, "oahcom/AiMemoryBrainArchitecture", 2692, enforce=True
                )
                self.assertEqual(result.verdict, "VERIFIED")
                self.assertEqual(result.enforcement_action, "SKIPPED_WAIVED_BEFORE_WRITE")
                self.assertEqual(client.reopened_issues, [])
                self.assertEqual(client.comments, [])
                self.assertEqual(client.added_labels, [])

    def test_enforce_skips_reopen_when_main_closure_evidence_arrives_before_write(self):
        """Linked PR merged to main appearing on pre-write timeline must skip reopen."""
        fixture = self._base_fixture(
            pre_write_timeline_pages=[
                [
                    {
                        "id": 777000,
                        "event": "cross-referenced",
                        "created_at": "2026-12-04T05:59:59Z",
                        "source": {
                            "issue": {
                                "number": 4100,
                                "pull_request": {
                                    "url": "https://api.github.com/repos/oahcom/AiMemoryBrainArchitecture/pulls/4100",
                                    "merged_at": "2026-12-04T05:59:58Z",
                                },
                            }
                        },
                    },
                    {
                        "id": 777001,
                        "event": "closed",
                        "created_at": "2026-12-04T06:00:00Z",
                        "actor": {"id": 42},
                    },
                ]
            ],
            pull_requests={
                "4100": {
                    "number": 4100,
                    "merged_at": "2026-12-04T05:59:58Z",
                    "merge_commit_sha": "abc123def4567890abc123def4567890abc123de",
                    "base": {"ref": "main"},
                }
            },
        )
        client = FixtureClient(fixture)
        result = audit_issue(
            client, "oahcom/AiMemoryBrainArchitecture", 2692, enforce=True
        )
        self.assertEqual(result.verdict, "VERIFIED")
        self.assertEqual(
            result.enforcement_action, "SKIPPED_EVIDENCE_FOUND_BEFORE_WRITE"
        )
        self.assertEqual(result.evidence_status, "EVIDENCE_PR_MERGED_TO_MAIN:#4100")
        self.assertEqual(client.reopened_issues, [])
        self.assertEqual(client.comments, [])
        self.assertEqual(client.added_labels, [])

    def test_workflow_audit_job_declares_pull_requests_read(self):
        wf_text = (
            Path(__file__).resolve().parents[2]
            / ".github"
            / "workflows"
            / "issue-closure-audit.yml"
        ).read_text(encoding="utf-8")
        self.assertIn("pull-requests: read", wf_text)

    def test_enforce_aborts_reopen_when_generation_changes_after_evidence_check(self):
        """A generation change occurring during cross-network evidence checks must abort reopen."""
        fixture = self._base_fixture(
            pull_requests={
                "3940": {
                    "number": 3940,
                    "state": "closed",
                    "merged_at": "2026-12-12T01:00:00Z",
                    "base": {"ref": "release/2026-12-12"},
                    "merge_commit_sha": "relsha123456",
                }
            },
            compare_statuses={"relsha123456": "behind"},
            timeline_pages=[
                [
                    {
                        "event": "cross-referenced",
                        "source": {
                            "issue": {
                                "number": 3940,
                                "state": "closed",
                                "pull_request": {
                                    "url": "https://api.github.com/repos/oahcom/AiMemoryBrainArchitecture/pulls/3940",
                                    "merged_at": "2026-12-12T01:00:00Z",
                                },
                            }
                        },
                    },
                    {
                        "id": 777001,
                        "event": "closed",
                        "created_at": "2026-12-04T06:00:00Z",
                        "actor": {"id": 42},
                    },
                ]
            ],
        )
        client = FixtureClient(fixture)
        orig_get_issue = client.get_issue
        orig_get_timeline = client.get_timeline
        get_issue_calls = {"count": 0}

        def racing_get_issue(repo, issue_number):
            get_issue_calls["count"] += 1
            data = orig_get_issue(repo, issue_number)
            if get_issue_calls["count"] >= 4:
                data["closed_at"] = "2026-12-15T06:30:00Z"
            return data

        def racing_get_timeline(repo, issue_number):
            ev = orig_get_timeline(repo, issue_number)
            if get_issue_calls["count"] >= 4:
                ev.events.append(
                    {
                        "id": 777999,
                        "event": "closed",
                        "created_at": "2026-12-15T06:30:00Z",
                        "actor": {"id": 99},
                    }
                )
            return ev

        with patch.object(client, "get_issue", side_effect=racing_get_issue), patch.object(
            client, "get_timeline", side_effect=racing_get_timeline
        ):
            result = audit_issue(
                client, "oahcom/AiMemoryBrainArchitecture", 2692, enforce=True
            )

        self.assertEqual(result.verdict, "STALE_GENERATION")
        self.assertTrue(result.stale_generation)
        self.assertEqual(result.enforcement_action, "ABORTED_STALE_BEFORE_WRITE")
        self.assertEqual(client.reopened_issues, [])
        self.assertEqual(client.comments, [])
        self.assertEqual(client.added_labels, [])

    def test_enforce_skips_reopen_when_waiver_added_after_evidence_check(self):
        """Adding closure-waived during cross-network evidence checks must skip reopen."""
        client = FixtureClient(self._base_fixture())
        orig_get_issue = client.get_issue
        get_issue_calls = {"count": 0}

        def racing_get_issue(repo, issue_number):
            get_issue_calls["count"] += 1
            data = orig_get_issue(repo, issue_number)
            if get_issue_calls["count"] >= 4:
                data["labels"] = [{"name": "closure-waived"}]
            return data

        with patch.object(client, "get_issue", side_effect=racing_get_issue):
            result = audit_issue(
                client, "oahcom/AiMemoryBrainArchitecture", 2692, enforce=True
            )

        self.assertEqual(result.verdict, "VERIFIED")
        self.assertEqual(result.enforcement_action, "SKIPPED_WAIVED_BEFORE_WRITE")
        self.assertEqual(result.evidence_status, "WAIVED_LABEL:closure-waived")
        self.assertEqual(client.reopened_issues, [])
        self.assertEqual(client.comments, [])
        self.assertEqual(client.added_labels, [])

    def test_enforce_skips_reopen_when_main_merge_evidence_appears_in_confirm_snapshot(self):
        """Merged-to-main evidence appearing only in final confirm snapshot must abort reopen."""
        fixture = self._base_fixture(
            pull_requests={
                "4100": {
                    "number": 4100,
                    "merged_at": "2026-12-04T05:59:58Z",
                    "merge_commit_sha": "abc123def4567890abc123def4567890abc123de",
                    "base": {"ref": "main"},
                }
            }
        )
        client = FixtureClient(fixture)
        orig_get_timeline = client.get_timeline
        timeline_calls = {"count": 0}

        def racing_get_timeline(repo, issue_number):
            timeline_calls["count"] += 1
            ev = orig_get_timeline(repo, issue_number)
            if timeline_calls["count"] >= 4:
                ev.events.insert(
                    0,
                    {
                        "event": "cross-referenced",
                        "source": {
                            "issue": {
                                "number": 4100,
                                "state": "closed",
                                "pull_request": {
                                    "url": "https://api.github.com/repos/oahcom/AiMemoryBrainArchitecture/pulls/4100",
                                    "merged_at": "2026-12-04T05:59:58Z",
                                },
                            }
                        },
                    },
                )
            return ev

        with patch.object(client, "get_timeline", side_effect=racing_get_timeline):
            result = audit_issue(
                client, "oahcom/AiMemoryBrainArchitecture", 2692, enforce=True
            )

        self.assertEqual(timeline_calls["count"], 4)
        self.assertEqual(result.verdict, "VERIFIED")
        self.assertEqual(
            result.enforcement_action, "SKIPPED_EVIDENCE_FOUND_BEFORE_WRITE"
        )
        self.assertEqual(result.evidence_status, "EVIDENCE_PR_MERGED_TO_MAIN:#4100")
        self.assertEqual(client.reopened_issues, [])
        self.assertEqual(client.comments, [])
        self.assertEqual(client.added_labels, [])

    def test_enforce_retries_transient_create_comment_failure_after_reopen(self):
        """A transient create_comment failure after reopen should retry and succeed."""
        client = FixtureClient(self._base_fixture())
        orig_create_comment = client.create_comment
        attempts = {"count": 0}

        def flaky_create_comment(repo, issue_number, body):
            attempts["count"] += 1
            if attempts["count"] == 1:
                raise RetryableAuditError("GitHub API HTTP 503: transient")
            return orig_create_comment(repo, issue_number, body)

        with patch.object(client, "create_comment", side_effect=flaky_create_comment), self.assertLogs(
            issue_closure_evidence.logger.name, level="WARNING"
        ) as logs:
            result = audit_issue(
                client, "oahcom/AiMemoryBrainArchitecture", 2692, enforce=True
            )

        self.assertEqual(attempts["count"], 2)
        self.assertEqual(result.verdict, "ENFORCED_REOPENED")
        self.assertEqual(result.enforcement_action, "REOPENED_MISSING_EVIDENCE")
        self.assertEqual(client.reopened_issues, [2692])
        self.assertEqual(len(client.comments), 1)
        self.assertIn("aimba-closure-audit:gen=777001", client.comments[0]["body"])
        self.assertEqual(client.added_labels, [(2692, ["closure-audit-reopened"])])
        self.assertTrue(any("create_comment retry 1/2 failed" in msg for msg in logs.output))

    def test_enforce_fails_closed_with_alert_when_create_comment_exhausts_retries(self):
        """Exhausting create_comment retries after reopen must fail closed and emit alert."""
        client = FixtureClient(self._base_fixture())
        attempts = {"count": 0}

        def failing_create_comment(repo, issue_number, body):
            attempts["count"] += 1
            raise RetryableAuditError("GitHub API HTTP 503: still down")

        with patch.object(
            client, "create_comment", side_effect=failing_create_comment
        ), self.assertLogs(issue_closure_evidence.logger.name, level="WARNING") as logs:
            result = audit_issue(
                client, "oahcom/AiMemoryBrainArchitecture", 2692, enforce=True
            )

        self.assertEqual(attempts["count"], 2)
        self.assertEqual(result.verdict, "RETRYABLE_FAILURE")
        self.assertIn("reopened without audit marker comment", result.error or "")
        self.assertEqual(client.reopened_issues, [2692])
        self.assertEqual(client.comments, [])
        self.assertEqual(client.added_labels, [])
        self.assertTrue(any("COMPENSATION_ALERT:" in msg for msg in logs.output))

    def test_enforce_fails_closed_when_create_comment_raises_permanent_error(self):
        """Non-retryable create_comment failure after reopen must fail closed without retrying."""
        client = FixtureClient(self._base_fixture())
        attempts = {"count": 0}

        def permanent_fail(repo, issue_number, body):
            attempts["count"] += 1
            raise PermanentAuditError("GitHub API HTTP 403: forbidden")

        with patch.object(
            client, "create_comment", side_effect=permanent_fail
        ), self.assertLogs(issue_closure_evidence.logger.name, level="WARNING") as logs:
            result = audit_issue(
                client, "oahcom/AiMemoryBrainArchitecture", 2692, enforce=True
            )

        self.assertEqual(attempts["count"], 1)
        self.assertEqual(result.verdict, "PERMANENT_FAILURE")
        self.assertIn("reopened without audit marker comment", result.error or "")
        self.assertEqual(client.reopened_issues, [2692])
        self.assertEqual(client.comments, [])
        self.assertEqual(client.added_labels, [])
        self.assertTrue(any("COMPENSATION_ALERT:" in msg for msg in logs.output))


if __name__ == "__main__":
    unittest.main()
