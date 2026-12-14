"""GraphQL transport and rate-limit client for required-context execution checks.

Split from scripts/ci/check_required_context_execution.py to keep each module
strictly below 1000 LOC while preserving full backward compatibility.
"""

from __future__ import annotations

import http.client
import json
import os
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from typing import Any, Callable

DEFAULT_GRAPHQL = "https://api.github.com/graphql"
TIMEOUT_SECONDS = 20
PAGE_SIZE = 100
MAX_CONCURRENCY = 8
DEFAULT_MAX_WORKERS = 4
DEFAULT_MAX_WAIT_SECONDS = 300.0

RETRYABLE_STATUSES = {403, 429, 500, 502, 503, 504}
TRANSIENT_STATUSES = {500, 502, 503, 504}
TRANSIENT_EXCEPTIONS = (
    urllib.error.URLError,
    http.client.HTTPException,
    ConnectionError,
    TimeoutError,
    OSError,
)

OPEN_PRS_QUERY = """
query($owner: String!, $name: String!, $cursor: String) {
  repository(owner: $owner, name: $name) {
    pullRequests(states: OPEN, first: 100, after: $cursor) {
      pageInfo { hasNextPage endCursor }
      nodes { number }
    }
  }
  rateLimit { remaining resetAt cost }
}
"""

# One request per PR page: head identity, mergeability, the merge-ref witness
# and the first page of check runs all come back bound to the same PR number.
# `PullRequest.mergeCommit` is null for an open pull request, so the witness is
# the real `refs/pull/N/merge` object, read through a rev-parse expression.
PR_QUERY = """
query($owner: String!, $name: String!, $number: Int!, $mergeRef: String!, $cursor: String) {
  repository(owner: $owner, name: $name) {
    pullRequest(number: $number) {
      number
      headRefOid
      mergeable
      updatedAt
      headRef { target { ... on Commit { committedDate } } }
      commits(last: 1) {
        nodes {
          commit {
            oid
            committedDate
            statusCheckRollup {
              contexts(first: 100, after: $cursor) {
                pageInfo { hasNextPage endCursor }
                nodes {
                  __typename
                  ... on CheckRun {
                    name
                    status
                    conclusion
                    startedAt
                    databaseId
                    checkSuite { app { databaseId } }
                  }
                }
              }
            }
          }
        }
      }
    }
    mergeRef: object(expression: $mergeRef) {
      oid
      ... on Commit {
        parents(first: 2) { nodes { oid } }
      }
    }
  }
  rateLimit { remaining resetAt cost }
}
"""


class IncompleteError(Exception):
    """Required evidence could not be established."""


def _header(headers: Any, name: str) -> Any:
    """Case-insensitive header lookup over a mapping of headers."""
    try:
        items = dict(headers or {}).items()
    except (TypeError, ValueError):
        return None

    wanted = name.lower()

    for key, value in items:
        if str(key).lower() == wanted:
            return value

    return None


def _as_float(value: Any) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _payload_message(payload: Any) -> str | None:
    """Extract the human message from an error payload."""
    if isinstance(payload, dict):
        message = payload.get("message")
        if isinstance(message, str) and message:
            return message

        errors = payload.get("errors")
        if isinstance(errors, list):
            parts = [
                error["message"]
                for error in errors
                if isinstance(error, dict)
                and isinstance(error.get("message"), str)
            ]
            if parts:
                return "; ".join(parts)

    if isinstance(payload, str) and payload:
        return payload[:200]

    return None


def _has_rate_limit_error(errors: Any) -> bool:
    if not isinstance(errors, list):
        return False

    for error in errors:
        if not isinstance(error, dict):
            continue

        kind = error.get("type")
        if isinstance(kind, str) and "RATE_LIMITED" in kind.upper():
            return True

        message = error.get("message")
        if isinstance(message, str) and "rate limit" in message.lower():
            return True

    return False


def _graphql_transport(
    query: str,
    variables: dict[str, Any],
    token: str,
) -> tuple[int, dict[str, Any], Any]:
    """POST one GraphQL request; return (status, headers, decoded payload)."""
    endpoint = (
        os.environ.get("GITHUB_GRAPHQL_URL", DEFAULT_GRAPHQL).rstrip("/")
    )

    request = urllib.request.Request(
        endpoint,
        data=json.dumps(
            {"query": query, "variables": variables}
        ).encode("utf-8"),
        method="POST",
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "required-context-execution-audit",
        },
    )

    try:
        with urllib.request.urlopen(
            request, timeout=TIMEOUT_SECONDS
        ) as response:
            status = getattr(response, "status", 200)
            headers = dict(response.headers or {})
            raw = response.read()
    except urllib.error.HTTPError as exc:
        headers = dict(exc.headers or {})
        raw = exc.read()
        try:
            payload = json.loads(raw.decode("utf-8") or "null")
        except ValueError:
            payload = None
        return exc.code, headers, payload

    try:
        payload = json.loads(raw.decode("utf-8") or "null")
    except ValueError as exc:
        raise IncompleteError(
            f"GitHub GraphQL returned invalid JSON: {exc}"
        ) from exc

    return status, headers, payload


class GraphQLClient:
    """GraphQL client with bounded retries on rate limits and 5xx.

    - `Retry-After` is honoured verbatim.
    - A primary-bucket exhaustion is honoured through `x-ratelimit-reset`.
    - A secondary throttle falls back to bounded exponential backoff.
    - A wait larger than `max_wait` fails closed instead of sleeping forever.
    """

    def __init__(
        self,
        token: str,
        transport: Callable[..., Any] | None = None,
        sleep: Callable[[float], None] | None = None,
        clock: Callable[[], float] | None = None,
        max_attempts: int = 3,
        retry_delay: float = 2.0,
        max_wait: float = DEFAULT_MAX_WAIT_SECONDS,
    ) -> None:
        self.token = token
        self.transport = transport or _graphql_transport
        self.sleep = sleep or time.sleep
        self.clock = clock or time.time
        self.max_attempts = max(1, int(max_attempts))
        self.retry_delay = max(0.0, float(retry_delay))
        self.max_wait = max(0.0, float(max_wait))
        self._lock = threading.Lock()
        self.requests = 0
        self.last_rate_limit: dict[str, Any] | None = None

    def __call__(
        self,
        query: str,
        variables: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        return self.execute(query, variables)

    def execute(
        self,
        query: str,
        variables: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        payload: Any = None
        status = 0

        for attempt in range(self.max_attempts):
            with self._lock:
                self.requests += 1

            try:
                status, headers, payload = self.transport(
                    query, variables or {}, self.token
                )
            except TRANSIENT_EXCEPTIONS as exc:
                delay = self._retry_delay(
                    attempt,
                    retry_after=None,
                    reset_at=None,
                )
                if attempt + 1 >= self.max_attempts:
                    raise IncompleteError(
                        "GitHub GraphQL transport failed after "
                        f"{self.max_attempts} attempt(s): "
                        f"{type(exc).__name__}: {exc}"
                    ) from exc
                if delay is None:
                    raise IncompleteError(
                        "GitHub GraphQL transport retry wait exceeds "
                        f"the bounded maximum of {self.max_wait:.0f}s: "
                        f"{type(exc).__name__}: {exc}"
                    ) from exc
                self.sleep(delay)
                continue

            message = _payload_message(payload)
            errors = (
                payload.get("errors")
                if isinstance(payload, dict)
                else None
            )
            remaining = _header(headers, "x-ratelimit-remaining")

            rate_limited = _has_rate_limit_error(errors) or (
                status in (403, 429) and (
                    (message is not None and "rate limit" in message.lower())
                    or remaining in ("0", 0)
                )
            )
            transient = status in TRANSIENT_STATUSES

            if not rate_limited and not transient:
                if status != 200:
                    raise IncompleteError(
                        f"GitHub GraphQL HTTP {status}: "
                        f"{message or 'no message'}"
                    )

                if not isinstance(payload, dict):
                    raise IncompleteError(
                        "GitHub GraphQL payload is not a JSON object"
                    )

                if errors:
                    raise IncompleteError(
                        "GitHub GraphQL errors: "
                        f"{message or 'unspecified'}"
                    )

                data = payload.get("data")

                if not isinstance(data, dict):
                    raise IncompleteError(
                        "GitHub GraphQL response has no data object"
                    )

                rate_limit = data.get("rateLimit")
                with self._lock:
                    self.last_rate_limit = (
                        rate_limit if isinstance(rate_limit, dict) else None
                    )

                return data

            delay = self._retry_delay(
                attempt,
                retry_after=_as_float(
                    _header(headers, "retry-after")
                ),
                reset_at=_as_float(
                    _header(headers, "x-ratelimit-reset")
                ),
            )

            if attempt + 1 >= self.max_attempts:
                raise IncompleteError(
                    "GitHub GraphQL gave up after "
                    f"{self.max_attempts} attempt(s): HTTP {status}: "
                    f"{message or 'rate limited'}"
                )

            if delay is None:
                raise IncompleteError(
                    "GitHub GraphQL retry wait exceeds the bounded "
                    f"maximum of {self.max_wait:.0f}s: HTTP {status}: "
                    f"{message or 'rate limited'}"
                )

            self.sleep(delay)

        raise IncompleteError(
            "GitHub GraphQL gave up: "
            f"HTTP {status}: {_payload_message(payload) or 'no response'}"
        )

    def _retry_delay(
        self,
        attempt: int,
        retry_after: float | None,
        reset_at: float | None,
    ) -> float | None:
        if retry_after is not None:
            delay = retry_after
        elif reset_at is not None:
            delay = max(0.0, reset_at - self.clock())
        else:
            delay = self.retry_delay * (2 ** attempt)

        if delay > self.max_wait:
            return None

        return delay
