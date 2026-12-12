#!/usr/bin/env python3
"""Generation-aware GitHub Issue closure audit with optional active enforcement.

By default (read-only mode), the audit never writes to GitHub. It identifies the
latest closure event, then re-reads both the Issue and its timeline to detect
reopen/close races.

When `--enforce` is enabled (used on `issues: [closed]` and opt-in
`workflow_dispatch`, never on `schedule`), verified closures that lack a merged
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


API_VERSION = "2022-11-28"
USER_AGENT = "issue-closure-audit/1.1"
PER_PAGE = 100
MAX_TIMELINE_PAGES = 1000
MAX_ISSUE_LIST_PAGES = 20
DEFAULT_MAX_ISSUES = 100
REOPEN_LABEL = "closure-audit-reopened"
WAIVER_LABELS = frozenset({
    "closure-waived",
    "duplicate",
    "invalid",
    "wontfix",
    "needs-owner-triage",
})
WAIVER_STATE_REASONS = frozenset({"not_planned", "duplicate"})


class AuditState(str, Enum):
    OBSERVED_CLOSED = "OBSERVED_CLOSED"
    CLOSURE_GENERATION_IDENTIFIED = "CLOSURE_GENERATION_IDENTIFIED"
    AUDIT_PENDING = "AUDIT_PENDING"
    AUDIT_VERIFIED = "AUDIT_VERIFIED"
    AUDIT_ENFORCED_REOPENED = "AUDIT_ENFORCED_REOPENED"
    AUDIT_RETRYABLE_FAILURE = "AUDIT_RETRYABLE_FAILURE"
    AUDIT_PERMANENT_FAILURE = "AUDIT_PERMANENT_FAILURE"


class AuditError(Exception):
    """Base class for classified audit failures."""


class RetryableAuditError(AuditError):
    """The audit could not complete and may safely be retried."""


class PermanentAuditError(AuditError):
    """The supplied target or its evidence cannot pass this audit."""


class StaleGenerationError(AuditError):
    """The Issue changed generation while the audit was running."""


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
class TimelineEvidence:
    events: list[dict[str, Any]]
    pages_fetched: int
    events_seen: int
    duplicate_events_skipped: int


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


def _parse_timestamp(value: Any, field_name: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise PermanentAuditError(f"missing or invalid {field_name} timestamp")
    candidate = value.strip()
    if candidate.endswith("Z"):
        candidate = candidate[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(candidate)
    except ValueError as exc:
        raise PermanentAuditError(
            f"malformed {field_name} timestamp: {value!r}"
        ) from exc
    if parsed.tzinfo is None:
        raise PermanentAuditError(f"{field_name} timestamp has no timezone")
    return parsed.astimezone(timezone.utc)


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


def _parse_link_header(value: str | None) -> dict[str, str]:
    """Parse RFC 8288 Link relations sufficiently for GitHub pagination."""
    links: dict[str, str] = {}
    if not value:
        return links

    for part in value.split(","):
        match = re.match(r'\s*<([^>]+)>\s*;(.*)$', part.strip())
        if not match:
            continue
        url, parameters = match.groups()
        rel_match = re.search(r'\brel\s*=\s*"?([^";]+)"?', parameters)
        if rel_match:
            for relation in rel_match.group(1).split():
                links[relation] = url
    return links


def _next_page_url(link_header: str | None) -> str | None:
    return _parse_link_header(link_header).get("next")


class GitHubClient:
    """GitHub REST client supporting read-only audit and gated enforcement writes."""

    def __init__(
        self,
        token: str | None,
        api_url: str = "https://api.github.com",
        timeout: float = 20.0,
    ) -> None:
        self.api_url = api_url.rstrip("/")
        self.timeout = timeout
        self.token = token

    def _validate_next_page_url(self, next_url: str) -> str:
        """Reject pagination URLs that would send credentials to another origin."""
        try:
            expected = urllib.parse.urlsplit(self.api_url)
            candidate = urllib.parse.urlsplit(next_url)
            expected_port = expected.port
            candidate_port = candidate.port
        except ValueError as exc:
            raise PermanentAuditError(
                f"pagination URL has an invalid origin: {next_url!r}"
            ) from exc

        def normalized_port(parsed: urllib.parse.SplitResult, port: int | None) -> int | None:
            if port is not None:
                return port
            if parsed.scheme.lower() == "https":
                return 443
            if parsed.scheme.lower() == "http":
                return 80
            return None

        if (
            not candidate.scheme
            or not candidate.hostname
            or candidate.username is not None
            or candidate.password is not None
            or candidate.scheme.lower() != expected.scheme.lower()
            or candidate.hostname.lower() != (expected.hostname or "").lower()
            or normalized_port(candidate, candidate_port)
            != normalized_port(expected, expected_port)
        ):
            raise PermanentAuditError(
                f"pagination URL is not same-origin with the GitHub API: {next_url!r}"
            )
        return next_url

    def _request(
        self,
        url: str,
        method: str = "GET",
        body: Mapping[str, Any] | None = None,
    ) -> tuple[Any, str | None]:
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": API_VERSION,
            "User-Agent": USER_AGENT,
        }
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"

        data: bytes | None = None
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"

        request = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                raw = response.read()
                link_header = response.headers.get("Link")
        except urllib.error.HTTPError as exc:
            status = exc.code
            resp_body = ""
            try:
                resp_body = exc.read(2048).decode("utf-8", errors="replace")
            except Exception:
                pass
            message = f"GitHub API HTTP {status}"
            if resp_body:
                message += f": {resp_body}"
            if status in (403, 429) or status >= 500:
                raise RetryableAuditError(message) from exc
            if status in (404, 410, 422, 401):
                raise PermanentAuditError(message) from exc
            raise PermanentAuditError(message) from exc
        except http.client.HTTPException as exc:
            raise RetryableAuditError(
                f"GitHub API transport failure: {exc}"
            ) from exc
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
            raise RetryableAuditError(
                f"GitHub API transport failure: {exc}"
            ) from exc

        if not raw:
            return {}, link_header
        try:
            payload = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise RetryableAuditError(
                f"GitHub API returned invalid JSON: {exc}"
            ) from exc
        return payload, link_header

    def get_issue(self, repo: str, issue_number: int) -> dict[str, Any]:
        url = f"{self.api_url}/repos/{repo}/issues/{issue_number}"
        payload, _ = self._request(url)
        if not isinstance(payload, dict):
            raise RetryableAuditError("Issue API response is not a JSON object")
        return payload

    def list_comments(self, repo: str, issue_number: int) -> list[dict[str, Any]]:
        url = (
            f"{self.api_url}/repos/{repo}/issues/{issue_number}/comments"
            f"?per_page={PER_PAGE}&page=1"
        )
        comments: list[dict[str, Any]] = []
        pages = 0
        while pages < 20:
            payload, link_header = self._request(url)
            pages += 1
            if not isinstance(payload, list):
                raise RetryableAuditError("comments API response is not a JSON array")
            comments.extend(c for c in payload if isinstance(c, dict))
            next_url = _next_page_url(link_header)
            if not next_url or len(payload) < PER_PAGE:
                break
            url = self._validate_next_page_url(next_url)
        return comments

    def create_comment(self, repo: str, issue_number: int, body: str) -> int:
        url = f"{self.api_url}/repos/{repo}/issues/{issue_number}/comments"
        payload, _ = self._request(url, method="POST", body={"body": body})
        if not isinstance(payload, dict) or not isinstance(payload.get("id"), int):
            raise RetryableAuditError("create comment response missing integer id")
        return int(payload["id"])

    def delete_comment(self, repo: str, comment_id: int) -> None:
        url = f"{self.api_url}/repos/{repo}/issues/comments/{comment_id}"
        self._request(url, method="DELETE")

    def reopen_issue(self, repo: str, issue_number: int) -> dict[str, Any]:
        url = f"{self.api_url}/repos/{repo}/issues/{issue_number}"
        payload, _ = self._request(url, method="PATCH", body={"state": "open"})
        if not isinstance(payload, dict):
            raise RetryableAuditError("reopen Issue response is not a JSON object")
        return payload

    def add_labels(self, repo: str, issue_number: int, labels: Sequence[str]) -> None:
        url = f"{self.api_url}/repos/{repo}/issues/{issue_number}/labels"
        self._request(url, method="POST", body={"labels": list(labels)})

    def compare_commit_to_main(
        self,
        repo: str,
        commit_sha: str,
        main_branch: str = "main",
    ) -> str:
        base = urllib.parse.quote(commit_sha.strip(), safe="")
        head = urllib.parse.quote(main_branch.strip(), safe="")
        url = f"{self.api_url}/repos/{repo}/compare/{base}...{head}"
        try:
            payload, _ = self._request(url)
        except PermanentAuditError as exc:
            message = str(exc)
            if "HTTP 404" in message or "HTTP 422" in message:
                return "not_found"
            raise
        if not isinstance(payload, dict):
            raise RetryableAuditError("compare API response is not a JSON object")
        status = payload.get("status")
        if not isinstance(status, str) or not status.strip():
            raise RetryableAuditError("compare API response missing status")
        return status.strip().lower()

    def get_pull_request(self, repo: str, pr_number: int) -> dict[str, Any]:
        url = f"{self.api_url}/repos/{repo}/pulls/{pr_number}"
        payload, _ = self._request(url)
        if not isinstance(payload, dict):
            raise RetryableAuditError("pull request API response is not a JSON object")
        return payload

    def get_timeline(self, repo: str, issue_number: int) -> TimelineEvidence:
        url = (
            f"{self.api_url}/repos/{repo}/issues/{issue_number}/timeline"
            f"?per_page={PER_PAGE}&page=1"
        )
        events: list[dict[str, Any]] = []
        seen_ids: set[Any] = set()
        pages_fetched = 0
        events_seen = 0
        duplicates = 0
        page_number = 1

        while True:
            if pages_fetched >= MAX_TIMELINE_PAGES:
                raise RetryableAuditError(
                    f"timeline pagination exceeded {MAX_TIMELINE_PAGES} pages"
                )

            payload, link_header = self._request(url)
            pages_fetched += 1
            if not isinstance(payload, list):
                raise RetryableAuditError(
                    "timeline API response is not a JSON array"
                )
            if not payload:
                break

            for event in payload:
                events_seen += 1
                if not isinstance(event, dict):
                    raise PermanentAuditError(
                        "timeline contains a non-object event"
                    )
                event_id = event.get("id")
                is_closed_event = event.get("event") == "closed"
                if is_closed_event and (
                    not isinstance(event_id, int) or isinstance(event_id, bool)
                ):
                    raise PermanentAuditError(
                        "closed event is missing a valid id"
                    )
                if isinstance(event_id, int) and not isinstance(event_id, bool):
                    if event_id in seen_ids:
                        duplicates += 1
                        continue
                    seen_ids.add(event_id)
                events.append(event)

            next_url = _next_page_url(link_header)
            if next_url:
                url = self._validate_next_page_url(next_url)
                page_number += 1
                continue

            if len(payload) < PER_PAGE:
                break

            page_number += 1
            parsed = urllib.parse.urlsplit(url)
            query = urllib.parse.parse_qs(parsed.query)
            query["page"] = [str(page_number)]
            url = urllib.parse.urlunsplit((
                parsed.scheme,
                parsed.netloc,
                parsed.path,
                urllib.parse.urlencode(query, doseq=True),
                parsed.fragment,
            ))

        return TimelineEvidence(
            events=events,
            pages_fetched=pages_fetched,
            events_seen=events_seen,
            duplicate_events_skipped=duplicates,
        )

    def list_closed_issues(
        self,
        repo: str,
        max_issues: int,
    ) -> list[dict[str, Any]]:
        url = (
            f"{self.api_url}/repos/{repo}/issues"
            f"?state=closed&per_page={PER_PAGE}&page=1"
        )
        found: list[dict[str, Any]] = []
        page = 1
        while len(found) < max_issues and page <= MAX_ISSUE_LIST_PAGES:
            payload, link_header = self._request(url)
            if not isinstance(payload, list):
                raise RetryableAuditError(
                    "closed Issues API response is not a JSON array"
                )
            if not payload:
                break
            for issue in payload:
                if not isinstance(issue, dict):
                    raise PermanentAuditError(
                        "closed Issues response contains a non-object"
                    )
                if "pull_request" not in issue and issue.get("state") == "closed":
                    found.append(issue)
                    if len(found) >= max_issues:
                        break
            next_url = _next_page_url(link_header)
            if (
                not next_url
                or len(payload) < PER_PAGE
                or page >= MAX_ISSUE_LIST_PAGES
            ):
                break
            page += 1
            url = self._validate_next_page_url(next_url)
        return found[:max_issues]


class FixtureClient:
    """Deterministic fixture-backed client used by unit tests and local runs."""

    def __init__(self, fixture: Mapping[str, Any]) -> None:
        self.fixture = fixture
        self.phase_calls: dict[int, int] = {}
        self.timeline_calls: dict[int, int] = {}
        self.comments: list[dict[str, Any]] = [
            dict(c) for c in fixture.get("comments", []) if isinstance(c, Mapping)
        ]
        self.deleted_comment_ids: list[int] = []
        self.reopened_issues: list[int] = []
        self.added_labels: list[tuple[int, list[str]]] = []
        self._next_comment_id = 9000

    def _error(self, issue_number: int, phase: str) -> None:
        del issue_number
        configured = self.fixture.get("simulate_error")
        if not configured:
            return
        if isinstance(configured, str):
            kind = configured
        elif isinstance(configured, Mapping):
            kind = configured.get(phase) or configured.get("all")
        else:
            kind = None
        if not kind:
            return
        if kind in ("network", "network_unreachable", "timeout", "dns", "url"):
            raise RetryableAuditError(f"fixture simulated {kind}")
        if kind in ("invalid_json", "http_429", "http_403", "http_500", "http_503"):
            raise RetryableAuditError(f"fixture simulated {kind}")
        if kind in ("http_404", "http_410", "http_422", "invalid_parameters"):
            raise PermanentAuditError(f"fixture simulated {kind}")
        if kind == "missing_issue":
            raise PermanentAuditError("fixture Issue not found")
        raise PermanentAuditError(f"unknown fixture error: {kind}")

    def get_issue(self, repo: str, issue_number: int) -> dict[str, Any]:
        del repo
        call = self.phase_calls.get(issue_number, 0)
        if call == 0:
            phase = "initial"
        elif call == 1:
            phase = "final"
        else:
            phase = "pre_write"
        self._error(issue_number, phase)
        self.phase_calls[issue_number] = call + 1

        if call == 0:
            issue = self.fixture.get("issue")
        elif call == 1:
            issue = self.fixture.get("recheck_issue", self.fixture.get("issue"))
        else:
            issue = self.fixture.get(
                "pre_write_issue",
                self.fixture.get("recheck_issue", self.fixture.get("issue")),
            )

        if (
            isinstance(issue, Mapping)
            and str(issue.get("number", issue_number)) != str(issue_number)
        ):
            raise PermanentAuditError(
                "fixture Issue number does not match request"
            )
        if not isinstance(issue, Mapping):
            raise PermanentAuditError("fixture is missing Issue object")
        return dict(issue)

    def list_comments(self, repo: str, issue_number: int) -> list[dict[str, Any]]:
        del repo
        self._error(issue_number, "list_comments")
        return [dict(c) for c in self.comments]

    def create_comment(self, repo: str, issue_number: int, body: str) -> int:
        del repo
        self._error(issue_number, "create_comment")
        self._next_comment_id += 1
        cid = self._next_comment_id
        self.comments.append({"id": cid, "body": body})
        return cid

    def delete_comment(self, repo: str, comment_id: int) -> None:
        del repo
        self.deleted_comment_ids.append(comment_id)
        self.comments = [c for c in self.comments if c.get("id") != comment_id]

    def reopen_issue(self, repo: str, issue_number: int) -> dict[str, Any]:
        del repo
        self._error(issue_number, "reopen")
        self.reopened_issues.append(issue_number)
        return {"number": issue_number, "state": "open"}

    def add_labels(self, repo: str, issue_number: int, labels: Sequence[str]) -> None:
        del repo
        self._error(issue_number, "add_labels")
        self.added_labels.append((issue_number, list(labels)))

    def compare_commit_to_main(
        self,
        repo: str,
        commit_sha: str,
        main_branch: str = "main",
    ) -> str:
        del repo, main_branch
        self._error(0, "compare")
        sha = commit_sha.strip()
        statuses = self.fixture.get("compare_statuses")
        if isinstance(statuses, Mapping) and sha in statuses:
            return str(statuses[sha]).strip().lower()
        commits_in_main = self.fixture.get("commits_in_main")
        if isinstance(commits_in_main, list) and sha in commits_in_main:
            return "ahead"
        return "behind"

    def get_pull_request(self, repo: str, pr_number: int) -> dict[str, Any]:
        del repo
        self._error(pr_number, "get_pull_request")
        prs = self.fixture.get("pull_requests")
        if isinstance(prs, Mapping):
            for key in (str(pr_number), pr_number):
                if key in prs and isinstance(prs[key], Mapping):
                    return dict(prs[key])
        raise PermanentAuditError(f"fixture PR #{pr_number} not found")

    def get_timeline(self, repo: str, issue_number: int) -> TimelineEvidence:
        del repo
        call = self.timeline_calls.get(issue_number, 0)
        phase = "initial" if call == 0 else "final"
        self._error(issue_number, phase)
        self.timeline_calls[issue_number] = call + 1

        if call == 0:
            pages = self.fixture.get(
                "initial_pages",
                self.fixture.get("timeline_pages"),
            )
        else:
            pages = self.fixture.get(
                "final_pages",
                self.fixture.get(
                    "recheck_timeline_pages",
                    self.fixture.get("timeline_pages"),
                ),
            )
        if pages is None:
            raise PermanentAuditError("fixture is missing timeline pages")
        if isinstance(pages, list) and (
            not pages or isinstance(pages[0], dict)
        ):
            if not pages:
                normalized_pages: list[list[dict[str, Any]]] = [[]]
            else:
                normalized_pages = [pages]
        elif isinstance(pages, list):
            normalized_pages = pages
        else:
            raise PermanentAuditError(
                "fixture timeline pages must be an array"
            )

        events: list[dict[str, Any]] = []
        seen: set[Any] = set()
        events_seen = 0
        duplicates = 0
        for page in normalized_pages:
            if not isinstance(page, list):
                raise PermanentAuditError(
                    "fixture timeline page must be an array"
                )
            for event in page:
                events_seen += 1
                if not isinstance(event, dict):
                    raise PermanentAuditError(
                        "fixture event must be an object"
                    )
                event_id = event.get("id")
                is_closed_event = event.get("event") == "closed"
                if is_closed_event and (
                    not isinstance(event_id, int) or isinstance(event_id, bool)
                ):
                    raise PermanentAuditError(
                        "fixture closed event is missing a valid id"
                    )
                if isinstance(event_id, int) and not isinstance(event_id, bool):
                    if event_id in seen:
                        duplicates += 1
                        continue
                    seen.add(event_id)
                events.append(event)

        return TimelineEvidence(
            events=events,
            pages_fetched=len(normalized_pages),
            events_seen=events_seen,
            duplicate_events_skipped=duplicates,
        )

    def list_closed_issues(
        self,
        repo: str,
        max_issues: int,
    ) -> list[dict[str, Any]]:
        del repo
        issues = self.fixture.get("issues")
        if issues is None:
            issue = self.fixture.get("issue")
            issues = [issue] if isinstance(issue, dict) else []
        if not isinstance(issues, list):
            raise PermanentAuditError("fixture issues must be an array")
        return [
            dict(issue) for issue in issues
            if isinstance(issue, dict)
            and issue.get("state") == "closed"
            and "pull_request" not in issue
        ][:max_issues]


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
        issues = client.list_closed_issues(repo, args.max_issues)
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
