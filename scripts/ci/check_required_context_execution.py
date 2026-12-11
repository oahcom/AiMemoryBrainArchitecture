#!/usr/bin/env python3
"""Verify actual execution of required PR check contexts on an exact head.

Verdicts:
    EXECUTED    all required contexts completed successfully
    ABSENT      a required context has no run after the freshness window
    STALE       GitHub reports mergeable_state=dirty
    FAILED      a latest completed run has a non-success conclusion
    MERGE_REF_STALE         the pull request merge commit does not witness the current head
    MERGE_REF_UNAVAILABLE   the pull request merge commit cannot be read
    INCOMPLETE  execution is not yet established or evidence is unavailable

Exit codes:
    0 EXECUTED
    1 ABSENT / STALE / FAILED / MERGE_REF_STALE / MERGE_REF_UNAVAILABLE
    2 INCOMPLETE

Reads go through the GraphQL API (primary rate-limit bucket) so that a
saturated REST core budget cannot turn an audit into a 403. Every response is
validated: missing fields, malformed nodes and truncated pagination are
INCOMPLETE, never PASS.
"""

from __future__ import annotations

import argparse
import http.client
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

DEFAULT_REPO = "oahcom/AiMemoryBrainArchitecture"
DEFAULT_GRAPHQL = "https://api.github.com/graphql"
TIMEOUT_SECONDS = 20
DEFAULT_MIN_AGE_SECONDS = 600
REQUIRED_CONTEXTS_CONFIG_PATH = Path(
    "scripts/ci/config/main-required-contexts.json"
)
DOC_PATH = Path("14-ai-development/PR-GOVERNANCE-001.md")
MARKER = "<!-- declared-check-contexts"
FENCE_RE = re.compile(r"^```")

SCHEDULABLE_STATES = {"clean", "unstable", "behind", "blocked"}

EXIT_CODES = {
    "EXECUTED": 0,
    "ABSENT": 1,
    "STALE": 1,
    "FAILED": 1,
    "MERGE_REF_STALE": 1,
    "MERGE_REF_UNAVAILABLE": 1,
    "INCOMPLETE": 2,
}

# Check runs attach to the pull request head SHA in this repository: a measured
# head carried 28 check runs while its `refs/pull/N/merge` commit carried 0.
# The merge commit is therefore not an audit target; it is a freshness witness.
# A merge commit whose second parent is not the current head means the platform
# could not build the test merge, which is exactly the state in which
# `pull_request` workflows are suppressed.
CHECK_RUNS_PAGE_LIMIT = 10
OPEN_PR_PAGE_LIMIT = 50
PAGE_SIZE = 100
MAX_CONCURRENCY = 8
DEFAULT_MAX_WORKERS = 4
DEFAULT_MAX_WAIT_SECONDS = 300.0

# GraphQL `mergeable` is binary, so the REST `mergeable_state` values that the
# verdicts consume are derived from it. `unstable`/`behind`/`blocked` all mean
# "mergeable but not necessarily green", which is a schedulable state.
MERGEABLE_STATES = {
    "MERGEABLE": "clean",
    "CONFLICTING": "dirty",
    "UNKNOWN": "unknown",
}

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


def declared_contexts(doc_text: str) -> list[str]:
    """Parse the canonical fenced declaration."""
    lines = doc_text.splitlines()

    start = next(
        (
            i for i, line in enumerate(lines)
            if line.lstrip().startswith(MARKER)
        ),
        None,
    )

    if start is None:
        raise IncompleteError(
            f"declaration marker missing in {DOC_PATH}"
        )

    opening = next(
        (
            i for i in range(start, len(lines))
            if FENCE_RE.match(lines[i])
        ),
        None,
    )

    if opening is None:
        raise IncompleteError(
            f"declaration opening fence missing in {DOC_PATH}"
        )

    contexts = []
    closing_found = False

    for line in lines[opening + 1:]:
        if FENCE_RE.match(line):
            closing_found = True
            break

        name = line.strip()
        if name:
            contexts.append(name)

    if not closing_found or not contexts:
        raise IncompleteError(
            f"declaration fence is incomplete or empty in {DOC_PATH}"
        )

    if len(contexts) != len(set(contexts)):
        raise IncompleteError(
            f"duplicate required contexts in {DOC_PATH}"
        )

    return contexts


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


def _parse_timestamp(value: Any) -> datetime | None:
    """Parse an ISO-8601 timestamp into an aware UTC datetime."""
    if not isinstance(value, str) or not value:
        return None

    try:
        parsed = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    except (ValueError, TypeError):
        return None


def _object(value: Any, label: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise IncompleteError(f"{label} is not a JSON object")
    return value


def _page_info(container: dict[str, Any], label: str) -> tuple[bool, str | None]:
    """Validate `pageInfo`; a missing cursor for a further page is fatal."""
    info = _object(container.get("pageInfo"), f"{label}.pageInfo")
    has_next = info.get("hasNextPage")

    if not isinstance(has_next, bool):
        raise IncompleteError(
            f"{label}.pageInfo.hasNextPage is missing or not a boolean"
        )

    cursor = info.get("endCursor")

    if cursor is not None and not isinstance(cursor, str):
        raise IncompleteError(f"{label}.pageInfo.endCursor is not a string")

    if has_next and not cursor:
        raise IncompleteError(
            f"{label} reports another page but returned no usable endCursor"
        )

    return has_next, cursor


def _split_repo(repo: str) -> tuple[str, str]:
    parts = repo.split("/")

    if len(parts) != 2 or not all(parts):
        raise IncompleteError(f"invalid repository name {repo!r}")

    return parts[0], parts[1]


def _pull_page(
    graphql: Callable[[str, dict[str, Any]], dict[str, Any]],
    repo: str,
    number: int,
    cursor: str | None,
) -> dict[str, Any]:
    owner, name = _split_repo(repo)
    return graphql(
        PR_QUERY,
        {
            "owner": owner,
            "name": name,
            "number": number,
            "mergeRef": f"refs/pull/{number}/merge",
            "cursor": cursor,
        },
    )


def _repository(page: dict[str, Any]) -> dict[str, Any]:
    return _object(page.get("repository"), "GraphQL data.repository")


def _pull_node(repository: dict[str, Any], number: int) -> dict[str, Any]:
    pull = repository.get("pullRequest")

    if pull is None:
        raise IncompleteError(
            f"pull request #{number} is unreadable or not open"
        )

    node = _object(pull, f"pull request #{number} payload")

    if node.get("number") != number:
        raise IncompleteError(
            f"pull request payload is bound to #{node.get('number')!r}, "
            f"expected #{number}"
        )

    return node


def _head_sha(node: dict[str, Any]) -> str:
    head_sha = node.get("headRefOid")

    if not isinstance(head_sha, str) or not head_sha:
        raise IncompleteError(
            "pull request response has no headRefOid"
        )

    return head_sha


def _mergeable_state(node: dict[str, Any]) -> str:
    mergeable = node.get("mergeable")

    if not isinstance(mergeable, str) or mergeable not in MERGEABLE_STATES:
        raise IncompleteError(
            "pull request response has no valid mergeable state: "
            f"{mergeable!r}"
        )

    return MERGEABLE_STATES[mergeable]


def _merge_witness(
    merge_ref: Any,
    head_sha: str,
) -> tuple[str | None, str | None, bool | None, str | None]:
    """Report whether `refs/pull/N/merge` witnesses `head_sha`.

    Returns (merge_sha, merge_ref_head_sha, fresh, error). `fresh` is None when
    the merge ref could not be read at all.
    """
    if not isinstance(merge_ref, dict):
        return None, None, None, "merge ref unavailable: no merge commit"

    merge_sha = merge_ref.get("oid")

    if not isinstance(merge_sha, str) or not merge_sha:
        return None, None, None, "merge ref response has no object.sha"

    parents = merge_ref.get("parents")
    nodes = parents.get("nodes") if isinstance(parents, dict) else None

    if not isinstance(nodes, list) or len(nodes) < 2:
        return merge_sha, None, False, "merge commit has fewer than two parents"

    second = nodes[1].get("oid") if isinstance(nodes[1], dict) else None

    if not isinstance(second, str) or not second:
        return merge_sha, None, None, "merge commit has no readable second parent"

    return merge_sha, second, second == head_sha, None


def _contexts_page(
    node: dict[str, Any],
    head_sha: str,
) -> dict[str, Any]:
    """Return the check-run contexts page bound to the audited head."""
    commits = _object(node.get("commits"), "pull request commits")
    nodes = commits.get("nodes")

    if not isinstance(nodes, list) or not nodes:
        raise IncompleteError("pull request has no readable head commit")

    commit = _object(
        nodes[-1].get("commit") if isinstance(nodes[-1], dict) else None,
        "pull request head commit",
    )
    oid = commit.get("oid")

    if oid != head_sha:
        raise IncompleteError(
            f"check-run evidence is bound to {oid!r}, "
            f"expected head {head_sha!r}"
        )

    rollup = commit.get("statusCheckRollup")

    if rollup is None:
        return {
            "nodes": [],
            "pageInfo": {"hasNextPage": False, "endCursor": None},
        }

    rollup = _object(rollup, "statusCheckRollup")
    contexts = rollup.get("contexts")

    if contexts is None:
        return {
            "nodes": [],
            "pageInfo": {"hasNextPage": False, "endCursor": None},
        }

    return _object(contexts, "statusCheckRollup.contexts")


def _collect_runs(
    graphql: Callable[[str, dict[str, Any]], dict[str, Any]],
    repo: str,
    number: int,
    page: dict[str, Any],
    head_sha: str,
) -> list[Any]:
    """Collect every check-run context, following GraphQL cursors."""
    runs: list[Any] = []
    container = _contexts_page(page, head_sha)
    followed = 0

    while True:
        nodes = container.get("nodes")

        if not isinstance(nodes, list):
            raise IncompleteError(
                "statusCheckRollup.contexts.nodes is not a list"
            )

        runs.extend(nodes)

        has_next, cursor = _page_info(
            container, "statusCheckRollup.contexts"
        )

        if not has_next:
            return runs

        followed += 1

        if followed > CHECK_RUNS_PAGE_LIMIT:
            raise IncompleteError(
                "check-run pagination exceeded "
                f"{CHECK_RUNS_PAGE_LIMIT} pages"
            )

        page = _pull_page(graphql, repo, number, cursor)
        node = _pull_node(_repository(page), number)
        container = _contexts_page(node, head_sha)


def _head_age(
    node: dict[str, Any],
    now: datetime,
) -> tuple[float | None, str | None]:
    """Head age from the head commit date, falling back to updatedAt."""
    timestamp = None
    source = None

    commits = node.get("commits")
    nodes = commits.get("nodes") if isinstance(commits, dict) else None

    if isinstance(nodes, list) and nodes and isinstance(nodes[-1], dict):
        commit = nodes[-1].get("commit")
        if isinstance(commit, dict):
            timestamp = _parse_timestamp(commit.get("committedDate"))
            if timestamp is not None:
                source = "commit.committedDate"

    if timestamp is None:
        head_ref = node.get("headRef")
        target = head_ref.get("target") if isinstance(head_ref, dict) else None
        if isinstance(target, dict):
            timestamp = _parse_timestamp(target.get("committedDate"))
            if timestamp is not None:
                source = "headRef.target.committedDate"

    if timestamp is None:
        timestamp = _parse_timestamp(node.get("updatedAt"))
        source = "pull.updatedAt"

    if timestamp is None:
        return None, None

    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)

    age = max(
        0.0,
        (now.astimezone(timezone.utc) - timestamp).total_seconds(),
    )

    return age, source


def _result(
    verdict: str,
    head_sha: str | None = None,
    mergeable_state: str | None = None,
    missing: list[str] | None = None,
    failed: list[str] | None = None,
    pending: list[str] | None = None,
    stale: list[str] | None = None,
    retries_used: int = 0,
    checks: list[dict[str, Any]] | None = None,
    error: str | None = None,
    head_age_seconds: float | None = None,
    head_age_source: str | None = None,
    reason: str | None = None,
    merge_sha: str | None = None,
    merge_ref_head_sha: str | None = None,
    merge_ref_fresh: bool | None = None,
    merge_ref_error: str | None = None,
) -> dict[str, Any]:
    return {
        "verdict": verdict,
        "head_sha": head_sha,
        "mergeable_state": mergeable_state,
        "merge_sha": merge_sha,
        "merge_ref_head_sha": merge_ref_head_sha,
        "merge_ref_fresh": merge_ref_fresh,
        "merge_ref_error": merge_ref_error,
        "missing": missing or [],
        "failed": failed or [],
        "pending": pending or [],
        "stale": stale or [],
        "retries_used": retries_used,
        "checks": checks or [],
        "head_age_seconds": head_age_seconds,
        "head_age_source": head_age_source,
        "reason": reason,
        "error": error,
    }


def evaluate(
    pr: int,
    repo: str = DEFAULT_REPO,
    token: str | None = None,
    retries: int = 5,
    retry_delay: float = 5.0,
    min_age_seconds: float = DEFAULT_MIN_AGE_SECONDS,
    root: Path | None = None,
    graphql: Callable[[str, dict[str, Any]], dict[str, Any]] | None = None,
    sleep: Callable[[float], None] | None = None,
    now: Callable[[], datetime] | None = None,
    expected_app_id: int | None = None,
) -> dict[str, Any]:
    """Evaluate one PR with injectable GraphQL, clock and sleep dependencies."""
    sleep = sleep or time.sleep
    now = now or (lambda: datetime.now(timezone.utc))

    if not token:
        return _result(
            "INCOMPLETE",
            reason="api-error",
            error="GITHUB_TOKEN or GH_TOKEN is required",
        )

    if (
        retries < 0
        or retry_delay < 0
        or min_age_seconds < 0
    ):
        return _result(
            "INCOMPLETE",
            reason="api-error",
            error=(
                "retries, retry-delay and min-age-seconds "
                "must be non-negative"
            ),
        )

    if graphql is None:
        graphql = GraphQLClient(
            token,
            sleep=sleep,
            max_attempts=retries + 1,
            retry_delay=retry_delay,
        )

    try:
        doc_path = (
            root or Path(__file__).resolve().parents[2]
        ) / DOC_PATH

        contexts = declared_contexts(
            doc_path.read_text(encoding="utf-8")
        )
    except Exception as exc:
        return _result(
            "INCOMPLETE",
            reason="api-error",
            error=(
                f"cannot read required contexts: "
                f"{type(exc).__name__}: {exc}"
            ),
        )

    retries_used = 0
    head_sha = None
    mergeable_state = None
    merge_sha = None
    merge_ref_head = None
    merge_fresh = None
    merge_error = None

    def final(result: dict[str, Any]) -> dict[str, Any]:
        result.update(
            merge_sha=merge_sha,
            merge_ref_head_sha=merge_ref_head,
            merge_ref_fresh=merge_fresh,
            merge_ref_error=merge_error,
        )
        return result

    try:
        page = _pull_page(graphql, repo, pr, None)
        repository = _repository(page)
        node = _pull_node(repository, pr)
        head_sha = _head_sha(node)
        mergeable_state = _mergeable_state(node)

        # Unknown is a lazy GitHub mergeability computation state,
        # never evidence of execution or staleness.
        while mergeable_state == "unknown" and retries_used < retries:
            sleep(retry_delay)
            retries_used += 1

            page = _pull_page(graphql, repo, pr, None)
            repository = _repository(page)
            node = _pull_node(repository, pr)

            if _head_sha(node) != head_sha:
                raise IncompleteError(
                    "PR head changed while waiting for mergeability"
                )

            mergeable_state = _mergeable_state(node)

        merge_sha, merge_ref_head, merge_fresh, merge_error = (
            _merge_witness(repository.get("mergeRef"), head_sha)
        )

        if mergeable_state == "unknown":
            return final(_result(
                "INCOMPLETE",
                head_sha=head_sha,
                mergeable_state=mergeable_state,
                retries_used=retries_used,
                reason="unknown-state",
                error="mergeable remained UNKNOWN after retries",
            ))

        # Dirty takes precedence over all run and freshness results.
        if mergeable_state == "dirty":
            return final(_result(
                "STALE",
                head_sha=head_sha,
                mergeable_state=mergeable_state,
                stale=list(contexts),
                retries_used=retries_used,
            ))

        runs = _collect_runs(graphql, repo, pr, node, head_sha)

        latest_by_name: dict[str, dict[str, Any]] = {}

        for run in runs:
            if not isinstance(run, dict):
                raise IncompleteError(
                    "check_runs contains a non-object entry"
                )

            typename = run.get("__typename")

            # Legacy commit statuses are not check runs and were never
            # evidence of execution in the REST implementation.
            if typename == "StatusContext":
                continue

            if typename not in (None, "CheckRun"):
                raise IncompleteError(
                    f"unexpected status context type {typename!r}"
                )

            name = run.get("name")

            if not isinstance(name, str) or not name:
                raise IncompleteError(
                    "check run has no valid name"
                )

            # A required context is bound to the App that produces it. A
            # same-named run from another App is not evidence of execution.
            if expected_app_id is not None:
                suite = run.get("checkSuite")
                app = suite.get("app") if isinstance(suite, dict) else None
                app_id = (
                    app.get("databaseId")
                    if isinstance(app, dict)
                    else None
                )

                if app_id != expected_app_id:
                    continue

            started_at = run.get("startedAt")

            if (
                started_at is not None
                and not isinstance(started_at, str)
            ):
                raise IncompleteError(
                    f"invalid startedAt for check run {name!r}"
                )

            previous = latest_by_name.get(name)

            # Do not rely on API response ordering.
            if (
                previous is None
                or (started_at or "")
                > (previous.get("startedAt") or "")
            ):
                latest_by_name[name] = run

        missing: list[str] = []
        failed: list[str] = []
        pending: list[str] = []
        check_details: list[dict[str, Any]] = []

        for name in contexts:
            run = latest_by_name.get(name)

            if run is None:
                missing.append(name)
                check_details.append({
                    "name": name,
                    "status": None,
                    "conclusion": None,
                    "started_at": None,
                    "run_id": None,
                })
                continue

            status = run.get("status")
            conclusion = run.get("conclusion")
            started_at = run.get("startedAt")
            run_id = run.get("databaseId")

            status = status.lower() if isinstance(status, str) else status
            conclusion = (
                conclusion.lower()
                if isinstance(conclusion, str)
                else conclusion
            )

            check_details.append({
                "name": name,
                "status": status,
                "conclusion": conclusion,
                "started_at": started_at,
                "run_id": run_id,
            })

            if status != "completed":
                pending.append(name)
            elif conclusion != "success":
                failed.append(name)

        # Missing execution is ambiguous until the head is old enough.
        if missing:
            age, age_source = _head_age(node, now())

            if age is None:
                return final(_result(
                    "INCOMPLETE",
                    head_sha=head_sha,
                    mergeable_state=mergeable_state,
                    missing=missing,
                    failed=failed,
                    pending=pending,
                    retries_used=retries_used,
                    checks=check_details,
                    reason="api-error",
                    error=(
                        "cannot determine head age from commit date "
                        "or pull updatedAt"
                    ),
                ))

            if (
                age < min_age_seconds
                and mergeable_state in SCHEDULABLE_STATES
            ):
                return final(_result(
                    "INCOMPLETE",
                    head_sha=head_sha,
                    mergeable_state=mergeable_state,
                    missing=missing,
                    failed=failed,
                    pending=pending,
                    retries_used=retries_used,
                    checks=check_details,
                    head_age_seconds=age,
                    head_age_source=age_source,
                    reason="not-yet-scheduled",
                ))

            return final(_result(
                "ABSENT",
                head_sha=head_sha,
                mergeable_state=mergeable_state,
                missing=missing,
                failed=failed,
                pending=pending,
                retries_used=retries_used,
                checks=check_details,
                head_age_seconds=age,
                head_age_source=age_source,
            ))

        if pending:
            return final(_result(
                "INCOMPLETE",
                head_sha=head_sha,
                mergeable_state=mergeable_state,
                pending=pending,
                retries_used=retries_used,
                checks=check_details,
                reason="pending",
            ))

        if failed:
            return final(_result(
                "FAILED",
                head_sha=head_sha,
                mergeable_state=mergeable_state,
                failed=failed,
                retries_used=retries_used,
                checks=check_details,
            ))

        return final(_result(
            "EXECUTED",
            head_sha=head_sha,
            mergeable_state=mergeable_state,
            retries_used=retries_used,
            checks=check_details,
        ))

    except Exception as exc:
        return final(_result(
            "INCOMPLETE",
            head_sha=head_sha,
            mergeable_state=mergeable_state,
            retries_used=retries_used,
            reason="api-error",
            error=f"{type(exc).__name__}: {exc}",
        ))


def evaluate_pr(
    pr: int,
    repo: str = DEFAULT_REPO,
    token: str | None = None,
    require_test_merge: bool = False,
    expected_app_id: int | None = None,
    **kwargs: Any,
) -> dict[str, Any]:
    """`evaluate` plus the merge-commit freshness witness.

    A pull request whose merge commit is missing or whose second parent is not
    the current head cannot be audited as healthy: `pull_request` workflows are
    suppressed in exactly that state, so a head full of successes is not
    evidence that the current merge result was tested.
    """
    result = evaluate(
        pr=pr,
        repo=repo,
        token=token,
        expected_app_id=expected_app_id,
        **kwargs,
    )

    if not require_test_merge or not result["head_sha"]:
        return result

    if result["merge_ref_fresh"] is True:
        return result

    if result["verdict"] != "EXECUTED":
        # Already blocking; the merge witness is diagnosis, not the verdict.
        return result

    if result["merge_ref_fresh"] is None:
        result["verdict"] = "MERGE_REF_UNAVAILABLE"
        result["reason"] = "merge-ref-unavailable"
        result["error"] = (
            result["merge_ref_error"] or "merge ref unavailable"
        )
        return result

    result["verdict"] = "MERGE_REF_STALE"
    result["reason"] = (
        "merge-conflict"
        if result["mergeable_state"] == "dirty"
        else "merge-ref-unsynchronised"
    )
    result["stale"] = [check["name"] for check in result["checks"]]
    return result


def print_human(result: dict[str, Any]) -> None:
    print(f"Verdict: {result['verdict']}")
    print(f"Head SHA: {result['head_sha'] or 'UNAVAILABLE'}")
    print(
        "Mergeable state: "
        f"{result['mergeable_state'] or 'UNAVAILABLE'}"
    )

    if result.get("merge_ref_fresh") is not None or result.get("merge_sha"):
        print(f"Merge SHA: {result.get('merge_sha') or 'UNAVAILABLE'}")
        print(
            "Merge ref head SHA: "
            f"{result.get('merge_ref_head_sha') or 'UNAVAILABLE'}"
        )
        print(f"Merge ref fresh: {result.get('merge_ref_fresh')}")

    print(f"Retries used: {result['retries_used']}")

    if result["head_age_seconds"] is not None:
        print(
            f"Head age: {result['head_age_seconds']:.1f}s "
            f"(source={result['head_age_source']})"
        )

    if result["reason"]:
        print(f"Reason: {result['reason']}")

    print()

    for check in result["checks"]:
        print(
            f"{check['name']} | "
            f"status={check['status'] or 'ABSENT'} | "
            f"conclusion={check['conclusion'] or 'NONE'} | "
            f"started_at={check['started_at'] or 'NONE'} | "
            f"run_id={check['run_id'] if check['run_id'] is not None else 'NONE'}"
        )

    for category in ("missing", "pending", "failed", "stale"):
        values = result[category]
        if values:
            print(f"{category.upper()}: {', '.join(values)}")

    if result["error"]:
        print(f"Error: {result['error']}", file=sys.stderr)


def open_pull_requests(
    repo: str = DEFAULT_REPO,
    token: str | None = None,
    graphql: Callable[[str, dict[str, Any]], dict[str, Any]] | None = None,
) -> list[int]:
    """List every open pull request number, following GraphQL cursors."""
    if graphql is None:
        if not token:
            raise IncompleteError(
                "GITHUB_TOKEN or GH_TOKEN is required"
            )
        graphql = GraphQLClient(token)

    owner, name = _split_repo(repo)
    numbers: list[int] = []
    cursor = None

    for _ in range(OPEN_PR_PAGE_LIMIT):
        data = graphql(
            OPEN_PRS_QUERY,
            {"owner": owner, "name": name, "cursor": cursor},
        )
        repository = _object(
            data.get("repository"), "GraphQL data.repository"
        )
        connection = _object(
            repository.get("pullRequests"), "repository.pullRequests"
        )
        nodes = connection.get("nodes")

        if not isinstance(nodes, list):
            raise IncompleteError(
                "open pull request listing is not a list"
            )

        for item in nodes:
            number = item.get("number") if isinstance(item, dict) else None

            if (
                not isinstance(number, int)
                or isinstance(number, bool)
            ):
                raise IncompleteError(
                    "open pull request listing has no valid number"
                )

            numbers.append(number)

        has_next, cursor = _page_info(connection, "repository.pullRequests")

        if not has_next:
            if len(numbers) != len(set(numbers)):
                raise IncompleteError(
                    "open pull request listing has duplicates"
                )

            return numbers

    raise IncompleteError(
        f"open pull request listing exceeded {OPEN_PR_PAGE_LIMIT} pages"
    )


def load_expected_app_id(
    config_path: Path | None = None,
) -> int:
    config_path = (
        REQUIRED_CONTEXTS_CONFIG_PATH if config_path is None else config_path
    )
    try:
        config = json.loads(config_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise IncompleteError(
            f"cannot read required-context config {config_path}: {exc}"
        ) from exc

    if not isinstance(config, dict):
        raise IncompleteError("required-context config must be a JSON object")

    inventories = config.get("inventories")
    if not isinstance(inventories, list):
        raise IncompleteError(
            "required-context config inventories must be a list"
        )

    active = [
        inventory
        for inventory in inventories
        if isinstance(inventory, dict)
        and inventory.get("effective_until") is None
    ]
    if len(active) != 1:
        raise IncompleteError(
            "required-context config must contain exactly one active inventory"
        )

    app_id = active[0].get("expected_app_id")
    if type(app_id) is not int or app_id <= 0:
        raise IncompleteError(
            "active required-context inventory must define a positive integer "
            "expected_app_id"
        )

    return app_id


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Audit actual execution of all required PR check contexts."
        )
    )

    parser.add_argument("--pr", type=int)
    parser.add_argument(
        "--all-open",
        action="store_true",
        help="Audit every open pull request instead of a single --pr",
    )
    parser.add_argument(
        "--require-test-merge",
        action="store_true",
        help=(
            "Also require the pull request merge commit to witness the "
            "current head (MERGE_REF_STALE / MERGE_REF_UNAVAILABLE otherwise)"
        ),
    )
    parser.add_argument(
        "--expected-app-id",
        type=int,
        default=None,
        help="Ignore check runs produced by any other App id",
    )
    parser.add_argument(
        "--require-app-id",
        action="store_true",
        help="Require expected_app_id from repository-controlled config",
    )
    parser.add_argument("--repo", default=DEFAULT_REPO)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--retries", type=int, default=5)
    parser.add_argument("--retry-delay", type=float, default=5.0)
    parser.add_argument(
        "--max-retry-wait",
        type=float,
        default=DEFAULT_MAX_WAIT_SECONDS,
        help=(
            "Longest single rate-limit wait before failing closed "
            f"(default: {DEFAULT_MAX_WAIT_SECONDS:.0f}s)"
        ),
    )
    parser.add_argument(
        "--max-workers",
        type=int,
        default=DEFAULT_MAX_WORKERS,
        help=(
            "Bounded concurrency for --all-open "
            f"(default: {DEFAULT_MAX_WORKERS}, max: {MAX_CONCURRENCY})"
        ),
    )
    parser.add_argument(
        "--min-age-seconds",
        type=float,
        default=DEFAULT_MIN_AGE_SECONDS,
        help="Minimum head age before missing contexts become ABSENT (default: 600)",
    )

    args = parser.parse_args(argv)

    if args.all_open and args.pr is not None:
        parser.error("--all-open and --pr are mutually exclusive")

    if not args.all_open and args.pr is None:
        parser.error("one of --pr or --all-open is required")

    if args.pr is not None and args.pr <= 0:
        parser.error("--pr must be a positive integer")

    if (
        args.retries < 0
        or args.retry_delay < 0
        or args.min_age_seconds < 0
        or args.max_retry_wait < 0
    ):
        parser.error(
            "--retries, --retry-delay, --max-retry-wait and "
            "--min-age-seconds must be non-negative"
        )

    if args.max_workers < 1:
        parser.error("--max-workers must be a positive integer")

    expected_app_id = args.expected_app_id
    if args.require_app_id:
        try:
            configured_app_id = load_expected_app_id()
        except IncompleteError as exc:
            print(f"INCOMPLETE: {exc}", file=sys.stderr)
            return 2

        if (
            expected_app_id is not None
            and expected_app_id != configured_app_id
        ):
            print(
                "INCOMPLETE: --expected-app-id contradicts the "
                f"repository-controlled expected_app_id ({configured_app_id})",
                file=sys.stderr,
            )
            return 2

        expected_app_id = configured_app_id

    token = (
        os.environ.get("GITHUB_TOKEN")
        or os.environ.get("GH_TOKEN")
    )

    client = None

    if token:
        client = GraphQLClient(
            token,
            max_attempts=args.retries + 1,
            retry_delay=args.retry_delay,
            max_wait=args.max_retry_wait,
        )

    options = dict(
        repo=args.repo,
        token=token,
        graphql=client,
        require_test_merge=args.require_test_merge,
        expected_app_id=expected_app_id,
        retries=args.retries,
        retry_delay=args.retry_delay,
        min_age_seconds=args.min_age_seconds,
    )

    if args.all_open:
        try:
            numbers = open_pull_requests(
                repo=args.repo, token=token, graphql=client
            )
        except Exception as exc:
            print(
                f"INCOMPLETE: cannot list open pull requests: {exc}",
                file=sys.stderr,
            )
            return 2

        def audit(number: int) -> dict[str, Any]:
            try:
                return {"pr": number, **evaluate_pr(pr=number, **options)}
            except Exception as exc:
                return {
                    "pr": number,
                    **_result(
                        "INCOMPLETE",
                        reason="api-error",
                        error=f"{type(exc).__name__}: {exc}",
                    ),
                }

        workers = min(
            args.max_workers, MAX_CONCURRENCY, max(1, len(numbers))
        )

        with ThreadPoolExecutor(max_workers=workers) as pool:
            results = list(pool.map(audit, numbers))

        worst = 0

        for result in results:
            worst = max(worst, EXIT_CODES[result["verdict"]])

            if not args.json:
                print(
                    f"#{result['pr']} {result['verdict']} "
                    f"head={result['head_sha'] or 'UNAVAILABLE'} "
                    f"mergeable={result['mergeable_state'] or 'UNAVAILABLE'}"
                    + (
                        f" merge_ref_fresh={result['merge_ref_fresh']}"
                        if args.require_test_merge
                        else ""
                    )
                )

        if args.json:
            print(json.dumps(results, ensure_ascii=False, indent=2))

        readiness = sum(
            1 for result in results
            if EXIT_CODES[result["verdict"]] == 1
        )
        integrity = sum(
            1 for result in results
            if EXIT_CODES[result["verdict"]] == 2
        )
        print(
            f"Audited {len(results)} open pull request(s): "
            f"{readiness} readiness failure(s), "
            f"{integrity} incomplete; "
            f"GraphQL requests={getattr(client, 'requests', 0)}",
            file=sys.stderr,
        )

        return worst

    result = evaluate_pr(pr=args.pr, **options)

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print_human(result)

    return EXIT_CODES[result["verdict"]]


if __name__ == "__main__":
    sys.exit(main())
