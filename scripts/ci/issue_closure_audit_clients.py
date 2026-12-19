"""GitHub API transport client and reporting helpers for issue-closure audit."""

from __future__ import annotations

import http.client
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

if __package__:
    from scripts.ci.github_retry import (
        DEFAULT_BASE_DELAY,
        DEFAULT_MAX_DELAY,
        DEFAULT_MAX_RETRIES,
        RateLimitExceededError,
        compute_backoff_delay,
        is_retryable_http_error,
        parse_retry_after,
    )
    from scripts.ci.issue_closure_evidence import (
        AuditError,
        FixtureClient,
        PermanentAuditError,
        REOPEN_LABEL,
        RetryableAuditError,
        StaleGenerationError,
        TimelineEvidence,
        WAIVER_LABELS,
        WAIVER_STATE_REASONS,
        _parse_timestamp,
    )
    from scripts.ci.issue_closure_reconcile import (
        filter_fixture_closed_issues,
        list_closed_issues_paginated,
        lookup_fixture_issue,
    )
else:
    from github_retry import (
        DEFAULT_BASE_DELAY,
        DEFAULT_MAX_DELAY,
        DEFAULT_MAX_RETRIES,
        RateLimitExceededError,
        compute_backoff_delay,
        is_retryable_http_error,
        parse_retry_after,
    )
    from issue_closure_evidence import (
        AuditError,
        FixtureClient,
        PermanentAuditError,
        REOPEN_LABEL,
        RetryableAuditError,
        StaleGenerationError,
        TimelineEvidence,
        WAIVER_LABELS,
        WAIVER_STATE_REASONS,
        _parse_timestamp,
    )
    from issue_closure_reconcile import (
        filter_fixture_closed_issues,
        list_closed_issues_paginated,
        lookup_fixture_issue,
    )

API_VERSION = "2022-11-28"
USER_AGENT = "issue-closure-audit/1.1"
PER_PAGE = 100
MAX_TIMELINE_PAGES = 1000
MAX_ISSUE_LIST_PAGES = 20
MAX_COMMENT_PAGES = 20
DEFAULT_MAX_ISSUES = 100
SEARCH_API_MAX_PAGES = 10
READ_ONLY_HTTP_METHODS = frozenset({"GET", "HEAD"})
SEARCH_FALLBACK_STATUS_MARKERS = ("HTTP 403", "HTTP 429", "HTTP 404", "HTTP 422")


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
                if status in (401, 403):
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
        while True:
            if pages >= MAX_COMMENT_PAGES:
                raise RetryableAuditError(
                    f"comments pagination exceeded {MAX_COMMENT_PAGES} pages"
                )
            payload, link_header = self._request(url)
            pages += 1
            if not isinstance(payload, list):
                raise RetryableAuditError("comments API response is not a JSON array")
            comments.extend(c for c in payload if isinstance(c, dict))
            next_url = _next_page_url(link_header)
            if not next_url:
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
        self, repo: str, max_issues: int, *, since: str | None = None
    ) -> list[dict[str, Any]]:
        return list_closed_issues_paginated(
            self, repo, max_issues, since=since, per_page=PER_PAGE,
            max_pages=MAX_ISSUE_LIST_PAGES, next_page_url_fn=_next_page_url,
            retryable_error_cls=RetryableAuditError, permanent_error_cls=PermanentAuditError,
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


def _step_summary(results: Sequence[Any], *, enforce: bool = False) -> str:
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
    results: Sequence[Any],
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
