#!/usr/bin/env python3
"""Shared GitHub API transport: one retry schedule, one GraphQL entry point.

Two gates in this directory need the same three behaviours:

* an installation-level quota failure (HTTP 429, or HTTP 403 whose body reports
  a rate limit) is a retryable transport condition, not missing evidence;
* retries follow BACKOFF_SECONDS, and only exhaustion is a failure;
* a rate-limit failure is reported as such, distinctly from a real failure.

Keeping one copy of that policy is the point of this module. It uses only the
standard library and performs no I/O at import time.
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from typing import Callable

DEFAULT_API = "https://api.github.com"
TIMEOUT_SECONDS = 20
BACKOFF_SECONDS = (1.0, 4.0, 16.0)
RATE_LIMIT_MARKER = "rate limit"
GRAPHQL_PATH = "/graphql"


class ApiError(Exception):
    """A GitHub API request failed with a known HTTP status."""

    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.status = status


class TransportError(Exception):
    """A GitHub API request failed without an HTTP status."""


class RateLimitError(ApiError):
    """Quota exhaustion survived every retry."""


def is_rate_limited(exc: BaseException) -> bool:
    """Return True when a failure is installation-level quota exhaustion."""
    status = getattr(exc, "status", None)
    if status == 429:
        return True
    return status == 403 and RATE_LIMIT_MARKER in str(exc).lower()


def with_retries(
    operation: Callable[[], dict],
    sleep: Callable[[float], None] = time.sleep,
    retryable: Callable[[BaseException], bool] | None = None,
    on_retry: Callable[[Exception, float], None] | None = None,
    delay_for: Callable[[BaseException], float] | None = None,
    max_retries: int | None = None,
) -> dict:
    """Run one API operation, retrying retryable failures with backoff.

    `delay_for` lets a caller whose server told it how long to wait use that
    number instead of BACKOFF_SECONDS; it must return a delay for every error
    `retryable` accepts. `max_retries` caps the attempts for such callers.
    """
    retryable = retryable or is_rate_limited
    retries = len(BACKOFF_SECONDS) if max_retries is None else max_retries
    for attempt in range(retries + 1):
        try:
            return operation()
        except ApiError as exc:
            if not retryable(exc):
                raise
            if attempt == retries:
                raise RateLimitError(
                    f"{exc}; exhausted {retries} retries",
                    status=getattr(exc, "status", None),
                ) from exc
            delay = BACKOFF_SECONDS[attempt] if delay_for is None else delay_for(exc)
            if on_retry is not None:
                on_retry(exc, delay)
            sleep(delay)
    raise AssertionError("unreachable")  # pragma: no cover


def api_base() -> str:
    """Return the API root, honouring GITHUB_API_URL."""
    return (os.environ.get("GITHUB_API_URL") or DEFAULT_API).rstrip("/")


def api_url(path: str) -> str:
    """Return an absolute API URL for a path."""
    return f"{api_base()}/{path.lstrip('/')}"


def api_headers(token: str | None = None) -> dict:
    """Return the headers shared by every request, with an optional token."""
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "aimb-ci",
    }
    token = token or os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def request_json(
    request: urllib.request.Request,
) -> tuple[dict, dict]:
    """Send one request and return its JSON object plus the response headers."""
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            raw = response.read()
            payload = json.loads(raw.decode("utf-8")) if raw else {}
            headers = dict(response.headers.items())
    except urllib.error.HTTPError as exc:
        try:
            body = exc.read().decode("utf-8", errors="replace")
        except Exception:
            body = ""
        detail = body.strip() or str(exc)
        raise ApiError(
            f"GitHub API returned HTTP {exc.code}: {detail}",
            status=exc.code,
        ) from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise TransportError(f"GitHub API request failed: {exc}") from exc
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise TransportError(
            f"GitHub API response is not valid JSON: {exc}"
        ) from exc

    if not isinstance(payload, dict):
        raise TransportError("GitHub API response is not a JSON object")
    return payload, headers


def get_json(path: str, token: str | None = None) -> tuple[dict, dict]:
    """GET one endpoint. Callers apply with_retries around this."""
    return request_json(
        urllib.request.Request(api_url(path), headers=api_headers(token))
    )


def post_json(
    path: str,
    payload: dict,
    token: str | None = None,
) -> tuple[dict, dict]:
    """POST one JSON body. Callers apply with_retries around this."""
    headers = api_headers(token)
    headers["Content-Type"] = "application/json"
    return request_json(
        urllib.request.Request(
            api_url(path),
            data=json.dumps(payload).encode("utf-8"),
            headers=headers,
            method="POST",
        )
    )


def graphql(
    query: str,
    variables: dict,
    token: str | None = None,
) -> dict:
    """POST one GraphQL query and return the whole response object."""
    payload, _ = post_json(
        GRAPHQL_PATH,
        {"query": query, "variables": variables},
        token=token,
    )
    return payload
