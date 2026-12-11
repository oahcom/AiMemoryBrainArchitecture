#!/usr/bin/env python3
"""Bounded-window closed-Issue pagination and reconciliation helpers."""

from __future__ import annotations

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
    url = (
        f"{client.api_url}/repos/{repo}/issues"
        f"?state=closed&sort=updated&direction=desc&per_page={per_page}&page=1"
    )
    if since is not None:
        url += f"&since={urllib.parse.quote(since, safe='')}"
    found: list[dict[str, Any]] = []
    page = 1
    while page <= max_pages:
        payload, link_header = client._request(url)
        if not isinstance(payload, list):
            raise retryable_error_cls("closed Issues API response is not a JSON array")
        if not payload:
            break
        for issue in payload:
            if not isinstance(issue, dict):
                raise permanent_error_cls("closed Issues response contains a non-object")
            if "pull_request" not in issue and issue.get("state") == "closed":
                if len(found) >= max_issues:
                    if since is not None:
                        raise retryable_error_cls(
                            f"closed Issues reconciliation truncated at max_issues={max_issues}; "
                            "more matching closed issues exist in the requested window"
                        )
                    return found[:max_issues]
                found.append(issue)
        next_url = next_page_url_fn(link_header)
        if not next_url or len(payload) < per_page:
            break
        if len(found) >= max_issues:
            if since is not None:
                raise retryable_error_cls(
                    f"closed Issues reconciliation truncated at max_issues={max_issues}; "
                    "additional pages remain in the requested window"
                )
            break
        if page >= max_pages:
            if since is not None:
                raise retryable_error_cls(
                    f"closed Issues reconciliation truncated at max_pages={max_pages}; "
                    "additional pages remain in the requested window"
                )
            break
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
            ts_raw = issue.get("updated_at") or issue.get("closed_at")
            if ts_raw is not None and parse_ts_fn(ts_raw, "issue timestamp") < since_dt:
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
