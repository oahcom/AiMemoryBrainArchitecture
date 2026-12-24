#!/usr/bin/env python3
"""Generation-aware GitHub Issue closure audit with optional active enforcement.

By default (read-only mode), the audit never writes to GitHub. It identifies the
latest closure event, then re-reads both the Issue and its timeline to detect
reopen/close races.

When `--enforce` is enabled (used on `issues: [closed]`, scheduled
`--reconcile-closed` sweeps, and opt-in `workflow_dispatch`), verified closures that lack a merged
PR/commit reference and lack an explicit waiver are actively reopened using:
  1. Live state & idempotency check against generation-scoped marker comments
     (if a marker already exists while the Issue is still closed, crash-recovery continues).
  2. Pre-write generation recheck immediately before any mutation.
  3. Reopen Issue first -> write completion marker comment (if absent) -> label `closure-audit-reopened`.
"""

from __future__ import annotations

import argparse
import http.client
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Mapping, Sequence

_CI_DIR = str(Path(__file__).resolve().parent)
if _CI_DIR not in sys.path:
    sys.path.insert(0, _CI_DIR)

if __package__:
    from scripts.ci.issue_closure_reconcile import (
        compute_since_timestamp,
        filter_fixture_closed_issues,
        list_closed_issues_paginated,
        lookup_fixture_issue,
    )
else:
    from issue_closure_reconcile import (
        compute_since_timestamp,
        filter_fixture_closed_issues,
        list_closed_issues_paginated,
        lookup_fixture_issue,
    )

if __package__:
    from scripts.ci.issue_closure_audit_clients import (
    _write_json,
    _step_summary,
    _append_step_summary,
    _load_fixture,
    _validate_repo,
    API_VERSION,
    USER_AGENT,
    PER_PAGE,
    MAX_TIMELINE_PAGES,
    MAX_ISSUE_LIST_PAGES,
    DEFAULT_MAX_ISSUES,
    REOPEN_LABEL,
    WAIVER_LABELS,
    WAIVER_STATE_REASONS,
    AuditError,
    RetryableAuditError,
    PermanentAuditError,
    StaleGenerationError,
    _parse_timestamp,
    _parse_link_header,
    _next_page_url,
    TimelineEvidence,
    GitHubClient,
    FixtureClient,
)
else:
    from issue_closure_audit_clients import (
    _write_json,
    _step_summary,
    _append_step_summary,
    _load_fixture,
    _validate_repo,
    API_VERSION,
    USER_AGENT,
    PER_PAGE,
    MAX_TIMELINE_PAGES,
    MAX_ISSUE_LIST_PAGES,
    DEFAULT_MAX_ISSUES,
    REOPEN_LABEL,
    WAIVER_LABELS,
    WAIVER_STATE_REASONS,
    AuditError,
    RetryableAuditError,
    PermanentAuditError,
    StaleGenerationError,
    _parse_timestamp,
    _parse_link_header,
    _next_page_url,
    TimelineEvidence,
    GitHubClient,
    FixtureClient,
)


if __package__:
    from scripts.ci.issue_closure_evidence import (
        AuditContext,
        AuditResult,
        AuditState,
        _enforce_missing_evidence,
        _event_generation,
        _extract_pr_number,
        _extract_repo_from_pr_url,
        _generation_from_observation,
        _generation_marker,
        _has_closure_evidence,
        _is_other_repo_source,
        _issue_generation,
        _issue_label_names,
        _normalize_repo_name,
        _positive_int,
        _timestamp_text,
    )
else:
    from issue_closure_evidence import (
        AuditContext,
        AuditResult,
        AuditState,
        _enforce_missing_evidence,
        _event_generation,
        _extract_pr_number,
        _extract_repo_from_pr_url,
        _generation_from_observation,
        _generation_marker,
        _has_closure_evidence,
        _is_other_repo_source,
        _issue_generation,
        _issue_label_names,
        _normalize_repo_name,
        _positive_int,
        _timestamp_text,
    )


def _failed_result(
    issue_number: int,
    context: AuditContext,
    verdict: str,
    error: str,
    closure_generation: dict[str, Any] | None = None,
    start_generation: dict[str, Any] | None = None,
    end_generation: dict[str, Any] | None = None,
    pages_fetched: int = 0,
    events_seen: int = 0,
    duplicates: int = 0,
    stale: bool = False,
    enforcement_action: str | None = None,
    evidence_status: str | None = None,
) -> AuditResult:
    return AuditResult(
        issue_number=issue_number,
        state=context.state or AuditState.AUDIT_PERMANENT_FAILURE,
        verdict=verdict,
        closure_generation=closure_generation,
        start_generation=start_generation,
        end_generation=end_generation,
        state_history=list(context.state_history),
        pages_fetched=pages_fetched,
        events_seen=events_seen,
        duplicate_events_skipped=duplicates,
        stale_generation=stale,
        error=error,
        enforcement_action=enforcement_action,
        evidence_status=evidence_status,
    )


def audit_issue(
    client: GitHubClient | FixtureClient,
    repo: str,
    issue_number: int,
    *,
    enforce: bool = False,
) -> AuditResult:
    """Audit one Issue using two complete observations, optionally enforcing."""
    context = AuditContext()
    pages_fetched = 0
    events_seen = 0
    duplicates = 0
    start_generation: dict[str, Any] | None = None
    end_generation: dict[str, Any] | None = None
    closure_generation: dict[str, Any] | None = None
    enforcement_action: str | None = None
    evidence_status: str | None = None

    try:
        first_issue = client.get_issue(repo, issue_number)
        if first_issue.get("state") != "closed":
            raise PermanentAuditError(
                f"Issue is not closed (state={first_issue.get('state')!r})"
            )
        context.transition(AuditState.OBSERVED_CLOSED)

        first_timeline = client.get_timeline(repo, issue_number)
        pages_fetched += first_timeline.pages_fetched
        events_seen += first_timeline.events_seen
        duplicates += first_timeline.duplicate_events_skipped
        start_generation = _generation_from_observation(
            first_issue,
            first_timeline.events,
        )
        closure_generation = _event_generation(
            first_issue,
            first_timeline.events,
        )
        context.transition(AuditState.CLOSURE_GENERATION_IDENTIFIED)
        context.transition(AuditState.AUDIT_PENDING)

        second_issue = client.get_issue(repo, issue_number)
        if second_issue.get("state") != "closed":
            raise StaleGenerationError(
                f"Issue was reopened during audit (state={second_issue.get('state')!r})"
            )

        second_timeline = client.get_timeline(repo, issue_number)
        pages_fetched += second_timeline.pages_fetched
        events_seen += second_timeline.events_seen
        duplicates += second_timeline.duplicate_events_skipped
        end_generation = _generation_from_observation(
            second_issue,
            second_timeline.events,
        )

        if start_generation != end_generation:
            raise StaleGenerationError(
                "Issue closure generation changed during audit"
            )

        context.transition(AuditState.AUDIT_VERIFIED)
        if enforce:
            has_evidence, evidence_status = _has_closure_evidence(
                second_issue,
                second_timeline.events,
                client=client,
                repo=repo,
            )
            if has_evidence:
                enforcement_action = (
                    "ENFORCE_WAIVED"
                    if evidence_status.startswith("WAIVED_")
                    else "ENFORCE_EVIDENCE_OK"
                )
            else:
                enforcement_action, evidence_status = _enforce_missing_evidence(
                    client,
                    repo,
                    issue_number,
                    end_generation,
                    evidence_status=evidence_status,
                )
                if enforcement_action == "REOPENED_MISSING_EVIDENCE":
                    context.transition(AuditState.AUDIT_ENFORCED_REOPENED)
                    return AuditResult(
                        issue_number=issue_number,
                        state=AuditState.AUDIT_ENFORCED_REOPENED,
                        verdict="ENFORCED_REOPENED",
                        closure_generation=closure_generation,
                        start_generation=start_generation,
                        end_generation=end_generation,
                        state_history=list(context.state_history),
                        pages_fetched=pages_fetched,
                        events_seen=events_seen,
                        duplicate_events_skipped=duplicates,
                        stale_generation=False,
                        error=None,
                        enforcement_action=enforcement_action,
                        evidence_status=evidence_status,
                    )

        return AuditResult(
            issue_number=issue_number,
            state=AuditState.AUDIT_VERIFIED,
            verdict="VERIFIED",
            closure_generation=closure_generation,
            start_generation=start_generation,
            end_generation=end_generation,
            state_history=list(context.state_history),
            pages_fetched=pages_fetched,
            events_seen=events_seen,
            duplicate_events_skipped=duplicates,
            stale_generation=False,
            error=None,
            enforcement_action=enforcement_action,
            evidence_status=evidence_status,
        )

    except StaleGenerationError as exc:
        if context.state is None:
            context.transition(AuditState.OBSERVED_CLOSED)
        if context.state != AuditState.AUDIT_PENDING:
            context.transition(AuditState.AUDIT_PENDING)
        return _failed_result(
            issue_number,
            context,
            "STALE_GENERATION",
            str(exc),
            closure_generation,
            start_generation,
            end_generation,
            pages_fetched,
            events_seen,
            duplicates,
            stale=True,
            enforcement_action="ABORTED_STALE_BEFORE_WRITE" if enforce else None,
            evidence_status=evidence_status,
        )
    except RetryableAuditError as exc:
        context.transition(AuditState.AUDIT_RETRYABLE_FAILURE)
        return _failed_result(
            issue_number,
            context,
            "RETRYABLE_FAILURE",
            str(exc),
            closure_generation,
            start_generation,
            end_generation,
            pages_fetched,
            events_seen,
            duplicates,
            enforcement_action=enforcement_action,
            evidence_status=evidence_status,
        )
    except PermanentAuditError as exc:
        context.transition(AuditState.AUDIT_PERMANENT_FAILURE)
        return _failed_result(
            issue_number,
            context,
            "PERMANENT_FAILURE",
            str(exc),
            closure_generation,
            start_generation,
            end_generation,
            pages_fetched,
            events_seen,
            duplicates,
            enforcement_action=enforcement_action,
            evidence_status=evidence_status,
        )
    except Exception as exc:
        context.transition(AuditState.AUDIT_PERMANENT_FAILURE)
        return _failed_result(
            issue_number,
            context,
            "PERMANENT_FAILURE",
            f"unexpected audit failure: {type(exc).__name__}: {exc}",
            closure_generation,
            start_generation,
            end_generation,
            pages_fetched,
            events_seen,
            duplicates,
            enforcement_action=enforcement_action,
            evidence_status=evidence_status,
        )



def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Generation-aware GitHub Issue closure audit with optional enforcement."
    )
    parser.add_argument(
        "--repo",
        default=os.environ.get("GITHUB_REPOSITORY"),
        help="GitHub repository in OWNER/REPOSITORY form",
    )
    parser.add_argument(
        "--issue-number",
        type=int,
        help="Audit one Issue number",
    )
    parser.add_argument(
        "--reconcile-closed",
        action="store_true",
        help="Audit a bounded list of currently closed Issues",
    )
    parser.add_argument(
        "--max-issues",
        type=int,
        default=DEFAULT_MAX_ISSUES,
        help="Maximum Issues to reconcile (default: 100)",
    )
    parser.add_argument(
        "--since-hours",
        type=float,
        help="Bounded time window in hours for --reconcile-closed (filters via GitHub issues ?since=)",
    )
    parser.add_argument(
        "--enforce",
        action="store_true",
        help="Actively reopen verified closures that lack merged PR/commit evidence or waiver",
    )
    parser.add_argument(
        "--fixture",
        help="Use a JSON fixture instead of the GitHub API",
    )
    parser.add_argument(
        "--output-json",
        help="Write structured results to this JSON file",
    )
    parser.add_argument(
        "--step-summary",
        help="Append a Markdown summary to this file",
    )
    parser.add_argument(
        "--api-url",
        default="https://api.github.com",
        help="GitHub REST API base URL",
    )
    return parser


def _run(args: argparse.Namespace) -> int:
    if not args.repo:
        raise PermanentAuditError("--repo is required")
    repo = _validate_repo(args.repo)

    if args.issue_number is not None:
        if args.issue_number <= 0:
            raise PermanentAuditError("--issue-number must be positive")
        if args.reconcile_closed:
            raise PermanentAuditError(
                "--issue-number and --reconcile-closed cannot be combined"
            )
    elif not args.reconcile_closed:
        raise PermanentAuditError(
            "specify --issue-number or --reconcile-closed"
        )

    if args.max_issues <= 0:
        raise PermanentAuditError("--max-issues must be positive")

    since_param = compute_since_timestamp(
        args.since_hours, error_cls=PermanentAuditError, timestamp_text_fn=_timestamp_text
    )

    if args.fixture:
        client: GitHubClient | FixtureClient = _load_fixture(args.fixture)
    else:
        client = GitHubClient(
            token=os.environ.get("GITHUB_TOKEN"),
            api_url=args.api_url,
        )

    if args.issue_number is not None:
        issue_numbers = [args.issue_number]
    else:
        issues = client.list_closed_issues(repo, args.max_issues, since=since_param)
        issue_numbers = []
        for issue in issues:
            number = issue.get("number")
            issue_numbers.append(_positive_int(number, "Issue number"))

    results = [
        audit_issue(client, repo, number, enforce=bool(args.enforce))
        for number in issue_numbers
    ]

    summary: dict[str, Any] = {
        "repository": repo,
        "read_only": not bool(args.enforce),
        "results": [result.as_dict() for result in results],
        "totals": {
            "issues_audited": len(results),
            "verified": sum(r.verdict == "VERIFIED" for r in results),
            "enforced_reopened": sum(r.verdict == "ENFORCED_REOPENED" for r in results),
            "stale_generation": sum(r.stale_generation for r in results),
            "retryable_failures": sum(
                r.state == AuditState.AUDIT_RETRYABLE_FAILURE for r in results
            ),
            "permanent_failures": sum(
                r.state == AuditState.AUDIT_PERMANENT_FAILURE for r in results
            ),
            "pages_fetched": sum(r.pages_fetched for r in results),
            "events_seen": sum(r.events_seen for r in results),
            "duplicate_events_skipped": sum(
                r.duplicate_events_skipped for r in results
            ),
        },
    }

    if args.output_json:
        _write_json(args.output_json, summary)
    _append_step_summary(args.step_summary, results, enforce=bool(args.enforce))

    print(json.dumps(summary, indent=2, sort_keys=True))

    if any(r.state == AuditState.AUDIT_RETRYABLE_FAILURE for r in results):
        return 2
    if any(r.state == AuditState.AUDIT_PERMANENT_FAILURE for r in results):
        return 1
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        return _run(args)
    except RetryableAuditError as exc:
        print(f"retryable audit failure: {exc}", file=sys.stderr)
        return 2
    except PermanentAuditError as exc:
        print(f"permanent audit failure: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
