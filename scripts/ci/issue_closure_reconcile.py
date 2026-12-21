#!/usr/bin/env python3
"""Bounded-window closed-Issue pagination and reconciliation helpers."""

from __future__ import annotations

import re
import urllib.parse
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Mapping


def compute_since_timestamp(
    since_hours: float | None,
    *,
    error_cls: type[Exception],
    timestamp_text_fn: Callable[[datetime], str],
) -> str | None:
    if since_hours is None:
        return None
    if since_hours <= 0:
        raise error_cls("--since-hours must be positive")
    return timestamp_text_fn(datetime.now(timezone.utc) - timedelta(hours=since_hours))


def _parse_iso_utc(value: Any) -> datetime | None:
    """Parse a timezone-aware ISO-8601 timestamp into UTC, or return None if invalid."""
    if not isinstance(value, str) or not value.strip():
        return None
    candidate = value.strip()
    if candidate.endswith("Z"):
        candidate = candidate[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(candidate)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return None
    return parsed.astimezone(timezone.utc)


def _closed_at_within_window(issue: Mapping[str, Any], since_dt: datetime) -> bool:
    """Strictly enforce closed_at >= since_dt; conservatively skip missing or unparseable closed_at."""
    closed_dt = _parse_iso_utc(issue.get("closed_at"))
    if closed_dt is None:
        return False
    return closed_dt >= since_dt


SEARCH_API_MAX_PAGES = 10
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


def _list_closed_issues_search_with_fallback(
    client: Any,
    repo: str,
    max_issues: int,
    *,
    per_page: int,
    max_pages: int,
    next_page_url_fn: Callable[[str | None], str | None],
    retryable_error_cls: type[Exception],
    permanent_error_cls: type[Exception],
) -> list[dict[str, Any]]:
    query = urllib.parse.quote(f"repo:{repo} is:issue is:closed", safe=":+/")
    search_url = (
        f"{client.api_url}/search/issues"
        f"?q={query}&sort=updated&order=desc&per_page={per_page}&page=1"
    )
    fallback_url = (
        f"{client.api_url}/repos/{repo}/issues"
        f"?state=closed&sort=updated&direction=desc&per_page={per_page}&page=1"
    )
    url = search_url
    using_search = True
    found: list[dict[str, Any]] = []
    seen_numbers: set[int] = set()
    page = 1
    while len(found) < max_issues and page <= max_pages:
        try:
            payload, link_header = client._request(url)
        except (permanent_error_cls, retryable_error_cls) as exc:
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
            raise retryable_error_cls("closed Issues API response is not a JSON array")
        if not items:
            break
        for issue in items:
            if not isinstance(issue, dict):
                raise permanent_error_cls("closed Issues response contains a non-object")
            if "pull_request" not in issue and issue.get("state") == "closed":
                issue_num = issue.get("number")
                if isinstance(issue_num, int) and not isinstance(issue_num, bool):
                    if issue_num in seen_numbers:
                        continue
                    seen_numbers.add(issue_num)
                found.append(issue)
                if len(found) >= max_issues:
                    break
        next_url = next_page_url_fn(link_header)
        if (
            using_search
            and len(found) < max_issues
            and page >= SEARCH_API_MAX_PAGES
            and (
                next_url is not None
                or (
                    len(items) >= per_page
                    and isinstance(payload, dict)
                    and isinstance(payload.get("total_count"), int)
                    and payload["total_count"] > page * per_page
                )
            )
        ):
            using_search = False
            url = fallback_url
            page = 1
            continue
        if not next_url or len(items) < per_page or page >= max_pages:
            break
        page += 1
        url = client._validate_next_page_url(next_url)
    return found[:max_issues]


def list_closed_issues_paginated(
    client: Any,
    repo: str,
    max_issues: int,
    *,
    since: str | None = None,
    per_page: int,
    max_pages: int,
    next_page_url_fn: Callable[[str | None], str | None],
    retryable_error_cls: type[Exception],
    permanent_error_cls: type[Exception],
) -> list[dict[str, Any]]:
    if since is None:
        return _list_closed_issues_search_with_fallback(
            client,
            repo,
            max_issues,
            per_page=per_page,
            max_pages=max_pages,
            next_page_url_fn=next_page_url_fn,
            retryable_error_cls=retryable_error_cls,
            permanent_error_cls=permanent_error_cls,
        )
    since_dt = _parse_iso_utc(since)
    if since_dt is None:
        raise permanent_error_cls(f"invalid since timestamp: {since!r}")
    url = (
        f"{client.api_url}/repos/{repo}/issues"
        f"?state=closed&sort=updated&direction=desc&per_page={per_page}&page=1"
        f"&since={urllib.parse.quote(since, safe='')}"
    )
    found: list[dict[str, Any]] = []
    page = 1
    while page <= max_pages:
        payload, link_header = client._request(url)
        if not isinstance(payload, list):
            raise retryable_error_cls("closed Issues API response is not a JSON array")
        for issue in payload:
            if not isinstance(issue, dict):
                raise permanent_error_cls("closed Issues response contains a non-object")
            if "pull_request" not in issue and issue.get("state") == "closed":
                if not _closed_at_within_window(issue, since_dt):
                    continue
                if len(found) >= max_issues:
                    raise retryable_error_cls(
                        f"closed Issues reconciliation truncated at max_issues={max_issues}; "
                        "more matching closed issues exist in the requested window"
                    )
                found.append(issue)
        next_url = next_page_url_fn(link_header)
        if not next_url:
            break
        if len(found) >= max_issues:
            raise retryable_error_cls(
                f"closed Issues reconciliation truncated at max_issues={max_issues}; "
                "additional pages remain in the requested window"
            )
        if page >= max_pages:
            raise retryable_error_cls(
                f"closed Issues reconciliation truncated at max_pages={max_pages}; "
                "additional pages remain in the requested window"
            )
        page += 1
        url = client._validate_next_page_url(next_url)
    return found[:max_issues]

def filter_fixture_closed_issues(
    fixture: Mapping[str, Any],
    max_issues: int,
    *,
    since: str | None = None,
    parse_ts_fn: Callable[[Any, str], datetime],
    permanent_error_cls: type[Exception],
) -> list[dict[str, Any]]:
    since_dt = parse_ts_fn(since, "since") if since is not None else None
    issues = fixture.get("issues")
    if issues is None:
        issue = fixture.get("issue")
        issues = [issue] if isinstance(issue, dict) else []
    if not isinstance(issues, list):
        raise permanent_error_cls("fixture issues must be an array")
    filtered: list[dict[str, Any]] = []
    for issue in issues:
        if not (
            isinstance(issue, dict)
            and issue.get("state") == "closed"
            and "pull_request" not in issue
        ):
            continue
        if since_dt is not None:
            if not _closed_at_within_window(issue, since_dt):
                continue
        filtered.append(dict(issue))
    return filtered[:max_issues]


def lookup_fixture_issue(
    fixture: Mapping[str, Any], issue_number: int
) -> Mapping[str, Any] | None:
    issues = fixture.get("issues")
    if isinstance(issues, list):
        for candidate in issues:
            if isinstance(candidate, Mapping) and str(candidate.get("number")) == str(issue_number):
                return candidate
    return None
