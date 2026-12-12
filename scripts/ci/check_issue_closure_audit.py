#!/usr/bin/env python3
"""Generation-aware GitHub Issue closure audit with optional active enforcement.

By default (read-only mode), the audit never writes to GitHub. It identifies the
latest closure event, then re-reads both the Issue and its timeline to detect
reopen/close races.

When `--enforce` is enabled (used on `issues: [closed]`, scheduled
`--reconcile-closed` sweeps, and opt-in `workflow_dispatch`), verified closures that lack a merged
PR/commit reference and lack an explicit waiver are actively reopened using:
  1. Idempotency check against generation-scoped marker comments.
  2. Pre-write generation recheck immediately before any mutation.
  3. Write-ahead marker comment -> reopen Issue -> label `closure-audit-reopened`,
     with automatic marker-comment rollback if reopening fails.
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
from issue_closure_reconcile import (
    compute_since_timestamp,
    filter_fixture_closed_issues,
    list_closed_issues_paginated,
    lookup_fixture_issue,
)


try:
    from scripts.ci.issue_closure_audit_clients import (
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
except ImportError:
    from issue_closure_audit_clients import (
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


class AuditState(str, Enum):
    OBSERVED_CLOSED = "OBSERVED_CLOSED"
    CLOSURE_GENERATION_IDENTIFIED = "CLOSURE_GENERATION_IDENTIFIED"
    AUDIT_PENDING = "AUDIT_PENDING"
    AUDIT_VERIFIED = "AUDIT_VERIFIED"
    AUDIT_ENFORCED_REOPENED = "AUDIT_ENFORCED_REOPENED"
    AUDIT_RETRYABLE_FAILURE = "AUDIT_RETRYABLE_FAILURE"
    AUDIT_PERMANENT_FAILURE = "AUDIT_PERMANENT_FAILURE"


@dataclass
class AuditContext:
    state: AuditState | None = None
    state_history: list[str] = field(default_factory=list)

    def transition(self, state: AuditState) -> None:
        if self.state == state:
            return
        self.state = state
        self.state_history.append(state.value)


@dataclass
class AuditResult:
    issue_number: int
    state: AuditState
    verdict: str
    closure_generation: dict[str, Any] | None
    start_generation: dict[str, Any] | None
    end_generation: dict[str, Any] | None
    state_history: list[str]
    pages_fetched: int
    events_seen: int
    duplicate_events_skipped: int
    stale_generation: bool = False
    error: str | None = None
    enforcement_action: str | None = None
    evidence_status: str | None = None

    def as_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "issue_number": self.issue_number,
            "state": self.state.value,
            "verdict": self.verdict,
            "closure_generation": self.closure_generation,
            "start_generation": self.start_generation,
            "end_generation": self.end_generation,
            "state_history": list(self.state_history),
            "pages_fetched": self.pages_fetched,
            "events_seen": self.events_seen,
            "duplicate_events_skipped": self.duplicate_events_skipped,
            "stale_generation": self.stale_generation,
            "error": self.error,
        }
        if self.enforcement_action is not None:
            payload["enforcement_action"] = self.enforcement_action
        if self.evidence_status is not None:
            payload["evidence_status"] = self.evidence_status
        return payload


def _timestamp_text(value: datetime) -> str:
    return value.isoformat(timespec="microseconds").replace("+00:00", "Z")


def _positive_int(value: Any, field_name: str) -> int:
    if isinstance(value, bool):
        raise PermanentAuditError(f"{field_name} must be a positive integer")
    try:
        parsed = int(value)
    except (TypeError, ValueError) as exc:
        raise PermanentAuditError(
            f"{field_name} must be a positive integer"
        ) from exc
    if parsed <= 0:
        raise PermanentAuditError(f"{field_name} must be a positive integer")
    return parsed


def _issue_generation(issue: Mapping[str, Any]) -> dict[str, Any]:
    if not isinstance(issue, Mapping):
        raise PermanentAuditError("Issue response is not an object")

    state = issue.get("state")
    if state != "closed":
        raise StaleGenerationError(
            f"Issue is no longer closed (state={state!r})"
        )

    closed_at = _parse_timestamp(issue.get("closed_at"), "closed_at")
    return {
        "issue_closed_at": _timestamp_text(closed_at),
    }


def _event_generation(
    issue: Mapping[str, Any],
    events: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Return the latest valid closure generation from a complete timeline."""
    closed_events = [
        event for event in events
        if isinstance(event, Mapping) and event.get("event") == "closed"
    ]
    if not closed_events:
        raise PermanentAuditError("timeline contains no closed event")

    parsed_events: list[tuple[datetime, Mapping[str, Any]]] = []
    for event in closed_events:
        event_id = event.get("id")
        if not isinstance(event_id, int) or isinstance(event_id, bool):
            raise PermanentAuditError("closed event is missing a valid id")
        created_at = _parse_timestamp(event.get("created_at"), "event.created_at")
        parsed_events.append((created_at, event))

    latest_time = max(item[0] for item in parsed_events)
    latest = [event for created, event in parsed_events if created == latest_time]
    if len(latest) != 1:
        raise PermanentAuditError(
            "timeline has ambiguous latest closed events with identical timestamps"
        )

    for timeline_event in events:
        if (
            isinstance(timeline_event, Mapping)
            and timeline_event.get("event") == "reopened"
        ):
            reopened_at = _parse_timestamp(
                timeline_event.get("created_at"),
                "reopened_event.created_at",
            )
            if reopened_at > latest_time:
                raise PermanentAuditError(
                    "timeline contains a reopened event after the latest closed event "
                    "while Issue state is closed"
                )

    event = latest[0]
    actor = event.get("actor")
    if not isinstance(actor, Mapping):
        raise PermanentAuditError("latest closed event is missing actor")
    actor_id = actor.get("id")
    if actor_id is None or isinstance(actor_id, bool):
        raise PermanentAuditError("latest closed event actor is missing id")

    issue_closed_at = _parse_timestamp(issue.get("closed_at"), "closed_at")
    return {
        "latest_closed_event_id": event.get("id"),
        "issue_closed_at": _timestamp_text(issue_closed_at),
        "closed_at": _timestamp_text(latest_time),
        "actor_id": actor_id,
    }


def _generation_from_observation(
    issue: Mapping[str, Any],
    events: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    _issue_generation(issue)
    return _event_generation(issue, events)


def _issue_label_names(issue: Mapping[str, Any]) -> set[str]:
    raw_labels = issue.get("labels")
    if not isinstance(raw_labels, list):
        return set()
    names: set[str] = set()
    for item in raw_labels:
        if isinstance(item, str) and item.strip():
            names.add(item.strip().lower())
        elif isinstance(item, Mapping):
            name = item.get("name")
            if isinstance(name, str) and name.strip():
                names.add(name.strip().lower())
    return names


def _extract_pr_number(
    src_issue: Mapping[str, Any] | None,
    pr: Mapping[str, Any] | None,
) -> int | None:
    for candidate in (
        src_issue.get("number") if isinstance(src_issue, Mapping) else None,
        pr.get("number") if isinstance(pr, Mapping) else None,
    ):
        if isinstance(candidate, int) and not isinstance(candidate, bool) and candidate > 0:
            return candidate
    if isinstance(pr, Mapping):
        for url_key in ("url", "html_url"):
            url_val = pr.get(url_key)
            if isinstance(url_val, str):
                match = re.search(r"/(?:pulls|pull)/(\d+)(?:$|[/?#])", url_val)
                if match:
                    return int(match.group(1))
    return None


def _extract_repo_from_pr_url(url_val: str) -> str | None:
    parsed = urllib.parse.urlparse(url_val.strip())
    path = parsed.path or ""
    api_match = re.search(r"/repos/([^/]+/[^/]+)/(?:pulls|issues)/\d+(?:$|/)", path)
    if api_match:
        return api_match.group(1).strip().lower()
    web_match = re.match(r"^/([^/]+/[^/]+)/(?:pull|pulls|issues)/\d+(?:$|/)", path)
    if web_match:
        return web_match.group(1).strip().lower()
    return None


def _is_other_repo_source(
    src_issue: Mapping[str, Any] | None,
    repo: str | None,
    pr_snippet: Mapping[str, Any] | None = None,
) -> bool:
    if not repo:
        return False
    repo_lower = repo.strip().lower()
    if isinstance(src_issue, Mapping):
        repo_obj = src_issue.get("repository")
        if isinstance(repo_obj, Mapping):
            full_name = repo_obj.get("full_name")
            if isinstance(full_name, str) and full_name.strip():
                if full_name.strip().lower() != repo_lower:
                    return True
        repo_url = src_issue.get("repository_url")
        if isinstance(repo_url, str) and "/repos/" in repo_url:
            tail = repo_url.split("/repos/", 1)[1].strip("/").lower()
            if tail and tail != repo_lower:
                return True
    if isinstance(pr_snippet, Mapping):
        for url_key in ("url", "html_url"):
            url_val = pr_snippet.get(url_key)
            if isinstance(url_val, str) and url_val.strip():
                pr_repo = _extract_repo_from_pr_url(url_val)
                if pr_repo and pr_repo != repo_lower:
                    return True
    return False


def _has_closure_evidence(
    issue: Mapping[str, Any],
    events: Sequence[Mapping[str, Any]],
    *,
    client: GitHubClient | FixtureClient | None = None,
    repo: str | None = None,
    main_branch: str = "main",
) -> tuple[bool, str]:
    """Check whether a closed Issue has verifiable main-branch merge evidence or a waiver."""
    state_reason = str(issue.get("state_reason") or "").strip().lower()
    if state_reason in WAIVER_STATE_REASONS:
        return True, f"WAIVED_STATE_REASON:{state_reason}"

    labels = _issue_label_names(issue)
    waiver_hit = sorted(labels.intersection(WAIVER_LABELS))
    if waiver_hit:
        return True, f"WAIVED_LABEL:{waiver_hit[0]}"

    commit_in_main_cache: dict[str, bool] = {}
    pr_cache: dict[int, dict[str, Any] | None] = {}
    non_main_pr_reason: str | None = None
    non_main_commit_reason: str | None = None
    unmerged_pr_reason: str | None = None

    def _commit_in_main(commit_sha: str) -> bool:
        sha = commit_sha.strip()
        if not sha or client is None or not repo:
            return False
        if sha not in commit_in_main_cache:
            status = client.compare_commit_to_main(repo, sha, main_branch=main_branch)
            commit_in_main_cache[sha] = status in ("ahead", "identical")
        return commit_in_main_cache[sha]

    def _resolve_pr(
        src_issue: Mapping[str, Any] | None,
        pr_snippet: Mapping[str, Any] | None,
    ) -> tuple[int | None, Mapping[str, Any] | None]:
        pr_number = _extract_pr_number(src_issue, pr_snippet)
        if isinstance(pr_snippet, Mapping):
            has_base = isinstance(pr_snippet.get("base"), Mapping) and bool(
                pr_snippet.get("base", {}).get("ref")
            )
            has_merged_at = "merged_at" in pr_snippet
            if has_merged_at and not pr_snippet.get("merged_at"):
                return pr_number, pr_snippet
            if has_base and has_merged_at:
                return pr_number, pr_snippet
        if pr_number is not None and client is not None and repo:
            if pr_number not in pr_cache:
                try:
                    pr_cache[pr_number] = client.get_pull_request(repo, pr_number)
                except PermanentAuditError:
                    pr_cache[pr_number] = None
            fetched = pr_cache[pr_number]
            if isinstance(fetched, Mapping):
                return pr_number, fetched
        return pr_number, pr_snippet if isinstance(pr_snippet, Mapping) else None

    def _evaluate_pr_evidence(
        src_issue: Mapping[str, Any] | None,
        pr_snippet: Mapping[str, Any] | None,
    ) -> tuple[bool, str | None]:
        nonlocal non_main_pr_reason, unmerged_pr_reason
        if _is_other_repo_source(src_issue, repo, pr_snippet):
            return False, None
        pr_number, pr_data = _resolve_pr(src_issue, pr_snippet)
        pr_tag = f"#{pr_number}" if pr_number is not None else "unknown"
        if not isinstance(pr_data, Mapping):
            return False, None

        merged_at = pr_data.get("merged_at")
        if not isinstance(merged_at, str) or not merged_at.strip():
            if unmerged_pr_reason is None:
                unmerged_pr_reason = f"PR_NOT_MERGED:{pr_tag}"
            return False, None

        base = pr_data.get("base")
        base_ref = str(base.get("ref") or "").strip() if isinstance(base, Mapping) else ""
        if base_ref == main_branch:
            return True, f"EVIDENCE_PR_MERGED_TO_MAIN:{pr_tag}"

        merge_commit_sha = pr_data.get("merge_commit_sha")
        if isinstance(merge_commit_sha, str) and merge_commit_sha.strip():
            sha = merge_commit_sha.strip()
            if _commit_in_main(sha):
                return True, f"EVIDENCE_PR_PROMOTED_TO_MAIN:{pr_tag}:{sha[:12]}"

        if non_main_pr_reason is None:
            target = base_ref or "unknown"
            non_main_pr_reason = f"PR_MERGED_TO_NON_MAIN_ONLY:{pr_tag}->{target}"
        return False, None

    for event in events:
        if not isinstance(event, Mapping):
            continue
        kind = event.get("event")
        if kind == "closed":
            commit_id = event.get("commit_id")
            if isinstance(commit_id, str) and commit_id.strip():
                sha = commit_id.strip()
                if _commit_in_main(sha):
                    return True, f"EVIDENCE_COMMIT_IN_MAIN:{sha[:12]}"
                if non_main_commit_reason is None:
                    non_main_commit_reason = f"COMMIT_NOT_IN_MAIN:{sha[:12]}"
            source = event.get("source")
            if isinstance(source, Mapping):
                src_issue = source.get("issue")
                if isinstance(src_issue, Mapping) and isinstance(
                    src_issue.get("pull_request"), Mapping
                ):
                    ok, reason = _evaluate_pr_evidence(
                        src_issue, src_issue.get("pull_request")
                    )
                    if ok and reason:
                        return True, reason
        elif kind == "connected":
            source = event.get("source")
            src_issue = source.get("issue") if isinstance(source, Mapping) else None
            pr_snippet: Mapping[str, Any] | None = None
            if isinstance(src_issue, Mapping) and isinstance(
                src_issue.get("pull_request"), Mapping
            ):
                pr_snippet = src_issue.get("pull_request")
            elif isinstance(event.get("pull_request"), Mapping):
                pr_snippet = event.get("pull_request")
            if pr_snippet is not None or isinstance(src_issue, Mapping):
                ok, reason = _evaluate_pr_evidence(src_issue, pr_snippet)
                if ok and reason:
                    return True, reason
        elif kind == "cross-referenced":
            source = event.get("source")
            if isinstance(source, Mapping):
                src_issue = source.get("issue")
                if isinstance(src_issue, Mapping):
                    pr = src_issue.get("pull_request")
                    if isinstance(pr, Mapping):
                        ok, reason = _evaluate_pr_evidence(src_issue, pr)
                        if ok and reason:
                            return True, reason

    if non_main_pr_reason is not None:
        return False, non_main_pr_reason
    if non_main_commit_reason is not None:
        return False, non_main_commit_reason
    if unmerged_pr_reason is not None:
        return False, unmerged_pr_reason
    return False, "MISSING_CLOSURE_EVIDENCE"


def _generation_marker(latest_closed_event_id: int) -> str:
    return f"<!-- aimba-closure-audit:gen={latest_closed_event_id} -->"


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


def _enforce_missing_evidence(
    client: GitHubClient | FixtureClient,
    repo: str,
    issue_number: int,
    expected_generation: Mapping[str, Any],
    evidence_status: str = "MISSING_CLOSURE_EVIDENCE",
) -> str:
    """Enforce closure gate with idempotency, pre-write recheck, and rollback."""
    event_id = int(expected_generation["latest_closed_event_id"])
    marker = _generation_marker(event_id)

    # 1. Idempotency check: never duplicate enforcement for the same closure generation.
    comments = client.list_comments(repo, issue_number)
    if any(marker in str(c.get("body") or "") for c in comments):
        return "SKIPPED_ALREADY_ENFORCED"

    # 2. Pre-write generation recheck immediately before mutating.
    latest_issue = client.get_issue(repo, issue_number)
    latest_issue_gen = _issue_generation(latest_issue)
    if latest_issue_gen.get("issue_closed_at") != expected_generation.get("issue_closed_at"):
        raise StaleGenerationError(
            "Issue closure generation changed immediately before enforcement write"
        )

    # 3. Write-ahead marker comment -> reopen -> label, rolling back comment if reopen fails.
    if evidence_status.startswith("PR_MERGED_TO_NON_MAIN_ONLY:") or evidence_status.startswith(
        "COMMIT_NOT_IN_MAIN:"
    ):
        reason_line = (
            f"This Issue was closed (closure event `{event_id}`), but the linked PR/commit "
            f"has only landed on a non-`main` branch and has **not** yet been promoted into `main` "
            f"(`{evidence_status}`)."
        )
    elif evidence_status.startswith("PR_NOT_MERGED:"):
        reason_line = (
            f"This Issue was closed (closure event `{event_id}`), but the linked PR was closed "
            f"without being merged into `main` (`{evidence_status}`)."
        )
    else:
        reason_line = (
            f"This Issue was closed (closure event `{event_id}`) without a linked PR/commit "
            f"merged into `main`, or explicit waiver (`not_planned`, `duplicate`, or `closure-waived`) "
            f"(`{evidence_status}`)."
        )

    comment_body = (
        f"{marker}\n"
        f"### Issue Closure Audit — Reopened (Missing `main`-Branch Merge Evidence)\n\n"
        f"{reason_line}\n\n"
        f"To close this Issue validly:\n"
        f"- Promote the linked PR/commit into `main` via the daily release train, **or**\n"
        f"- Close with reason `not_planned`/`duplicate`, or add label `closure-waived`.\n"
    )
    comment_id = client.create_comment(repo, issue_number, comment_body)
    try:
        client.reopen_issue(repo, issue_number)
    except Exception:
        try:
            client.delete_comment(repo, comment_id)
        except Exception:
            pass
        raise

    try:
        client.add_labels(repo, issue_number, [REOPEN_LABEL])
    except Exception:
        # Reopen already succeeded; label addition is best-effort.
        pass
    return "REOPENED_MISSING_EVIDENCE"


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
                enforcement_action = _enforce_missing_evidence(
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


def _write_json(path: str, payload: Mapping[str, Any]) -> None:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_name(destination.name + ".tmp")
    temporary.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    temporary.replace(destination)


def _step_summary(results: Sequence[AuditResult], *, enforce: bool = False) -> str:
    counts: dict[str, int] = {}
    for result in results:
        counts[result.verdict] = counts.get(result.verdict, 0) + 1

    lines = [
        "## Issue Closure Audit",
        "",
        "| Issue | State | Verdict | Closure event | Stale | Error |",
        "|---:|---|---|---:|:---:|---|",
    ]
    for result in results:
        generation = result.closure_generation or {}
        event_id = generation.get("latest_closed_event_id", "")
        error = (result.error or "").replace("|", "\\|").replace("\n", " ")
        lines.append(
            f"| {result.issue_number} | `{result.state.value}` "
            f"| `{result.verdict}` | {event_id} "
            f"| {'yes' if result.stale_generation else 'no'} | {error} |"
        )

    lines.extend(["", "### Totals", ""])
    for verdict in sorted(counts):
        lines.append(f"- `{verdict}`: {counts[verdict]}")
    lines.extend([
        f"- Timeline pages fetched: {sum(r.pages_fetched for r in results)}",
        f"- Timeline events seen: {sum(r.events_seen for r in results)}",
        "- Duplicate events skipped: "
        f"{sum(r.duplicate_events_skipped for r in results)}",
        "",
        (
            "Enforcement mode enabled: closures without merged PR/commit evidence or waiver are reopened."
            if enforce
            else "This workflow performs read-only GitHub API requests."
        ),
        "",
    ])
    return "\n".join(lines)


def _append_step_summary(
    path: str | None,
    results: Sequence[AuditResult],
    *,
    enforce: bool = False,
) -> None:
    if not path:
        return
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("a", encoding="utf-8") as stream:
        stream.write(_step_summary(results, enforce=enforce))


def _load_fixture(path: str) -> FixtureClient:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except OSError as exc:
        raise PermanentAuditError(
            f"cannot read fixture {path!r}: {exc}"
        ) from exc
    except json.JSONDecodeError as exc:
        raise PermanentAuditError(f"fixture is invalid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise PermanentAuditError("fixture root must be a JSON object")
    return FixtureClient(data)


def _validate_repo(repo: str) -> str:
    value = repo.strip()
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", value):
        raise PermanentAuditError(
            "repository must have the OWNER/REPOSITORY form"
        )

    owner, repository = value.split("/", 1)
    if owner in {".", ".."} or repository in {".", ".."}:
        raise PermanentAuditError(
            "repository owner and name must not be dot path segments"
        )
    return value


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
