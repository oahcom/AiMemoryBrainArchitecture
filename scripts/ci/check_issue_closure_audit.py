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
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

_CI_DIR = str(Path(__file__).resolve().parent)
if _CI_DIR not in sys.path:
    sys.path.insert(0, _CI_DIR)

from github_retry import (  # noqa: E402
    DEFAULT_BASE_DELAY,
    DEFAULT_MAX_DELAY,
    DEFAULT_MAX_RETRIES,
    RateLimitExceededError,
    compute_backoff_delay,
    is_retryable_http_error,
    parse_retry_after,
)
from issue_closure_evidence import (  # noqa: E402
    REOPEN_LABEL,
    WAIVER_LABELS,
    WAIVER_STATE_REASONS,
    AuditContext,
    AuditError,
    AuditResult,
    AuditState,
    FixtureClient,
    PermanentAuditError,
    RetryableAuditError,
    StaleGenerationError,
    TimelineEvidence,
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
    _parse_timestamp,
    _positive_int,
    _timestamp_text,
)


API_VERSION = "2022-11-28"
USER_AGENT = "issue-closure-audit/1.1"
PER_PAGE = 100
MAX_TIMELINE_PAGES = 1000
MAX_ISSUE_LIST_PAGES = 20
SEARCH_API_MAX_PAGES = 10
DEFAULT_MAX_ISSUES = 100
READ_ONLY_HTTP_METHODS = frozenset({"GET", "HEAD"})
SEARCH_FALLBACK_STATUS_MARKERS = (
    "HTTP 403",
    "HTTP 429",
    "HTTP 404",
    "HTTP 422",
    "HTTP 500",
    "HTTP 502",
    "HTTP 503",
    "HTTP 504",
    "transport failure",
    "timed out",
)


def _should_fallback_from_search(exc: Exception) -> bool:
    message = str(exc)
    if any(marker in message for marker in SEARCH_FALLBACK_STATUS_MARKERS):
        return True
    lowered = message.lower()
    return bool(re.search(r"\bHTTP 5\d\d\b", message)) or "timeout" in lowered or "timed out" in lowered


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
        max_retries: int = DEFAULT_MAX_RETRIES,
        base_delay: float = DEFAULT_BASE_DELAY,
        max_delay: float = DEFAULT_MAX_DELAY,
        sleep: Callable[[float], None] | None = None,
    ) -> None:
        self.api_url = api_url.rstrip("/")
        self.timeout = timeout
        self.token = token
        self.max_retries = max(0, max_retries)
        self.base_delay = max(0.0, base_delay)
        self.max_delay = max(0.0, max_delay)
        self._sleep = sleep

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

        sleep_fn = self._sleep or time.sleep
        is_read_only = method.upper() in READ_ONLY_HTTP_METHODS
        max_attempts = (self.max_retries + 1) if is_read_only else 1
        for attempt in range(max_attempts):
            request = urllib.request.Request(
                url, data=data, headers=headers, method=method
            )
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
                reason_and_body = f"{getattr(exc, 'reason', '')} {resp_body}"
                if is_retryable_http_error(status, reason_and_body, exc.headers):
                    if attempt + 1 < max_attempts:
                        try:
                            retry_after = parse_retry_after(
                                exc.headers,
                                max_delay=self.max_delay,
                                raise_on_exceed=True,
                            )
                        except RateLimitExceededError as rl_exc:
                            raise RetryableAuditError(f"{message} ({rl_exc})") from exc
                        sleep_fn(
                            compute_backoff_delay(
                                attempt,
                                base_delay=self.base_delay,
                                max_delay=self.max_delay,
                                retry_after=retry_after,
                            )
                        )
                        continue
                    raise RetryableAuditError(message) from exc
                if status == 403:
                    raise RetryableAuditError(message) from exc
                raise PermanentAuditError(message) from exc
            except http.client.HTTPException as exc:
                if attempt + 1 < max_attempts:
                    sleep_fn(
                        compute_backoff_delay(
                            attempt,
                            base_delay=self.base_delay,
                            max_delay=self.max_delay,
                        )
                    )
                    continue
                raise RetryableAuditError(
                    f"GitHub API transport failure: {exc}"
                ) from exc
            except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
                if attempt + 1 < max_attempts:
                    sleep_fn(
                        compute_backoff_delay(
                            attempt,
                            base_delay=self.base_delay,
                            max_delay=self.max_delay,
                        )
                    )
                    continue
                raise RetryableAuditError(
                    f"GitHub API transport failure: {exc}"
                ) from exc

            if not raw:
                return {}, link_header
            try:
                payload = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                if attempt + 1 < max_attempts:
                    sleep_fn(
                        compute_backoff_delay(
                            attempt,
                            base_delay=self.base_delay,
                            max_delay=self.max_delay,
                        )
                    )
                    continue
                raise RetryableAuditError(
                    f"GitHub API returned invalid JSON: {exc}"
                ) from exc
            return payload, link_header
        raise RetryableAuditError("GitHub API request exhausted retries")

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
        query = urllib.parse.quote(f"repo:{repo} is:issue is:closed", safe=":+/")
        search_url = (
            f"{self.api_url}/search/issues"
            f"?q={query}&sort=updated&order=desc&per_page={PER_PAGE}&page=1"
        )
        fallback_url = (
            f"{self.api_url}/repos/{repo}/issues"
            f"?state=closed&sort=updated&direction=desc&per_page={PER_PAGE}&page=1"
        )
        url = search_url
        using_search = True
        found: list[dict[str, Any]] = []
        seen_numbers: set[int] = set()
        page = 1
        while len(found) < max_issues and page <= MAX_ISSUE_LIST_PAGES:
            try:
                payload, link_header = self._request(url)
            except (PermanentAuditError, RetryableAuditError) as exc:
                if using_search and _should_fallback_from_search(exc):
                    using_search = False
                    url = fallback_url
                    page = 1
                    continue
                raise
            if isinstance(payload, dict) and isinstance(payload.get("items"), list):
                if using_search and payload.get("incomplete_results") is True:
                    using_search = False
                    url = fallback_url
                    found = []
                    seen_numbers = set()
                    page = 1
                    continue
                items = payload["items"]
            elif isinstance(payload, list):
                using_search = False
                items = payload
            else:
                raise RetryableAuditError(
                    "closed Issues API response is not a JSON array"
                )
            if not items:
                break
            for issue in items:
                if not isinstance(issue, dict):
                    raise PermanentAuditError(
                        "closed Issues response contains a non-object"
                    )
                if "pull_request" not in issue and issue.get("state") == "closed":
                    issue_num = issue.get("number")
                    if isinstance(issue_num, int) and not isinstance(issue_num, bool):
                        if issue_num in seen_numbers:
                            continue
                        seen_numbers.add(issue_num)
                    found.append(issue)
                    if len(found) >= max_issues:
                        break
            next_url = _next_page_url(link_header)
            if (
                using_search
                and len(found) < max_issues
                and page >= SEARCH_API_MAX_PAGES
                and (
                    next_url is not None
                    or (
                        len(items) >= PER_PAGE
                        and isinstance(payload, dict)
                        and isinstance(payload.get("total_count"), int)
                        and payload["total_count"] > page * PER_PAGE
                    )
                )
            ):
                using_search = False
                url = fallback_url
                page = 1
                continue
            if (
                not next_url
                or len(items) < PER_PAGE
                or page >= MAX_ISSUE_LIST_PAGES
            ):
                break
            page += 1
            url = self._validate_next_page_url(next_url)
        return found[:max_issues]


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
