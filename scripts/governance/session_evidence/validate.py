"""Read-only GitHub PR Session Evidence Gate.

The validator reads trusted workflow code from the PR base revision and
resolves every evidence file exclusively against the PR head Git tree.
It never checks out or executes PR-head code.

Scope: this gate proves structure only. It proves that the declared fields
exist, that each declared reference resolves to a non-empty regular file in
the PR head tree, and that the recorded byte count and SHA-256 match that
blob. It does not prove that the evidence is truthful, complete or
sufficient, and it does not prove which model produced it. A
``AI-SESSION-EVIDENCE: PRESENT`` verdict means "the files exist and their
bytes are unchanged", nothing more.

Evidence-state vocabulary: an evidence section may instead carry one state
word, and the three states are three distinct claims:

* ``NOT_AVAILABLE``: the platform or interface does not provide the content.
* ``NOT_RECORDED``: the content was obtainable, but was not recorded at the
  time.
* ``REDACTED``: the original content exists, but the repository copy is
  redacted because of sensitive information; the redaction scope and reason
  must be stated.

The gate enforces the enum, and that every state word is accompanied by a
non-empty explanation of what could not be obtained and why. ``REDACTED``
additionally owes its scope and reason; this document records that obligation
but, beyond the same non-emptiness, the gate does not machine-check it. The
gate does not adjudicate which state is factually correct -- only the author
can know whether the platform withheld the content or the author failed to
record it. The three are therefore distinct as claims and indistinguishable
only in that the gate cannot verify the claim. The two spellings
``NOT_AVAILABLE`` and ``NOT_RECORDED`` are kept because the Work Item manifest
already uses them for ``executed_prompt_provenance`` and
``session_reference_status``.

Check numbering
---------------

Check numbers are stable historical identifiers, not a contiguous sequence,
and no call site depends on the gaps. Issue #799 states its requirements in
prose and numbers none of them, so this table names the requirement each
check enforces instead of borrowing an ordinal that does not exist::

    01  check_01_pr_fields_and_issue_references
        PR body: AI-assisted work YES requires evidence references, NO
        requires N/A; the Related Issues list is parsed.

    02  check_02_pr_declaration_and_references
        No independent requirement: re-parses the PR declaration whose
        status and references the later checks scope their work by.

    03  check_03_issue_policy_declarations
        Every linked Issue carries a declaration matching its PR mapping
        row; LEGACY_UNDECLARED only for an Issue created before the policy.

    04  check_04_head_tree_evidence_paths
        Every declared evidence path resolves to a regular, non-empty blob
        in the PR head tree.

    06  check_06_all_references_individually
        Each reference uses the canonical evidence path form, is not a
        duplicate within its own declaration scope, and resolves.

    09  check_09_manifest_and_evidence_entries
        Manifest session_evidence entries: issue_refs point at linked
        Issues, each evidence document has the required shape, and the
        OD-A2/OD-A3 mapping consistency holds.

    11  check_11_prompt_snapshot_hashes
    12  check_12_blob_pin_integrity
        Every declared blob identity resolves to committed bytes in the
        candidate tree, or to an explicitly declared and verified source
        commit for historical source pins.
        executed_prompt_sha256 and executed_prompt_bytes match the executed
        prompt snapshot blob.

``05`` and ``08`` were never written; ``07`` and ``10`` were deleted in
#1031 as unreachable duplicates of rules the manifest parser still enforces.
"""

from __future__ import annotations

import base64
import hashlib
import http.client
import json
import os
import random
import re
import sys
import time
import urllib.error
import urllib.request

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import PurePosixPath
from typing import Any

from .blob_pins import BlobPinError, verify_blob_pins


class ValidationError(Exception):
    """A confirmed evidence or policy violation."""


class IncompleteValidationError(ValidationError):
    """Required GitHub or Git evidence could not be established."""


# ---------------------------------------------------------------------------
# GitHub API
# ---------------------------------------------------------------------------

_API_ROOT = "https://api.github.com"
_API_VERSION = "2022-11-28"
_TREE_CACHE: dict[tuple[str, str], list[dict]] = {}
_BLOB_CACHE: dict[tuple[str, str, str], str] = {}
_BLOB_BYTES_CACHE: dict[tuple[str, str, str], bytes] = {}

API_MAX_ATTEMPTS = 4
API_RETRY_BASE_SECONDS = 0.5
API_RETRY_JITTER_RATIO = 0.25
API_ERROR_SUMMARY_LIMIT = 300
SLEEP = time.sleep


def _api_endpoint(path: str) -> str:
    if path.startswith("https://"):
        remainder = path.split("://", 1)[1]
        slash = remainder.find("/")
        return remainder[slash:] if slash >= 0 else "/"
    return path


def _api_error_summary(exc: BaseException) -> str:
    summary = f"{type(exc).__name__}: {exc}"
    return summary[:API_ERROR_SUMMARY_LIMIT]


def _api_retry_delay(retry_index: int) -> float:
    base = API_RETRY_BASE_SECONDS * (2 ** retry_index)
    jitter = random.uniform(
        0.0,
        base * API_RETRY_JITTER_RATIO,
    )
    return base + jitter


def _is_rate_limit(status: int, body: str) -> bool:
    """True when the response is a quota rejection, never a content verdict.

    GitHub answers an exhausted REST quota with 403 in some code paths and
    429 in others. Both mean "the read did not happen", which the gate must
    report as INCOMPLETE rather than as a concrete missing evidence item.
    """
    if status == 429:
        return True
    if status != 403:
        return False
    return "rate limit" in (body or "").lower()


def _retry_delay(exc: BaseException, retry_index: int) -> float:
    retry_after = None
    headers = getattr(exc, "headers", None)
    if headers is not None:
        try:
            retry_after = headers.get("Retry-After")
        except Exception:
            retry_after = None
    if retry_after:
        try:
            return max(0.0, min(float(retry_after), 60.0))
        except (TypeError, ValueError):
            pass
    return _api_retry_delay(retry_index)


def _request_json(path: str) -> Any:
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise IncompleteValidationError("GITHUB_TOKEN is missing")

    url = path if path.startswith("https://") else _API_ROOT + path
    endpoint = _api_endpoint(path)
    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "X-GitHub-Api-Version": _API_VERSION,
            "User-Agent": "session-evidence-gate",
        },
        method="GET",
    )

    last_error: BaseException | None = None

    for attempt in range(1, API_MAX_ATTEMPTS + 1):
        try:
            with urllib.request.urlopen(
                request,
                timeout=20,
            ) as response:
                raw = response.read()

        except urllib.error.HTTPError as exc:
            status = exc.code
            try:
                body = exc.read().decode(
                    "utf-8",
                    errors="replace",
                )
            except Exception:
                body = ""

            summary = _api_error_summary(
                RuntimeError(body or str(exc))
            )

            if not _is_rate_limit(status, body) and not 500 <= status <= 599:
                raise IncompleteValidationError(
                    f"GitHub API request failed: endpoint={endpoint}; "
                    f"HTTP {status}; attempt {attempt}/"
                    f"{API_MAX_ATTEMPTS}; {summary}"
                ) from exc

            last_error = exc
            if attempt == API_MAX_ATTEMPTS:
                if _is_rate_limit(status, body):
                    raise IncompleteValidationError(
                        f"GitHub API rate limit: endpoint={endpoint}; "
                        f"HTTP {status}; attempt {attempt}/"
                        f"{API_MAX_ATTEMPTS}; retryable; {summary}"
                    ) from exc
                raise IncompleteValidationError(
                    f"GitHub API retries exhausted: "
                    f"endpoint={endpoint}; HTTP {status}; "
                    f"attempt {attempt}/{API_MAX_ATTEMPTS}; "
                    f"{summary}"
                ) from exc

        except (
            http.client.HTTPException,
            OSError,
            TimeoutError,
            urllib.error.URLError,
        ) as exc:
            last_error = exc
            summary = _api_error_summary(exc)

            if attempt == API_MAX_ATTEMPTS:
                raise IncompleteValidationError(
                    f"GitHub API retries exhausted: "
                    f"endpoint={endpoint}; attempt "
                    f"{attempt}/{API_MAX_ATTEMPTS}; {summary}"
                ) from exc

        else:
            try:
                return json.loads(
                    raw.decode("utf-8")
                )
            except (
                ValueError,
                UnicodeDecodeError,
            ) as exc:
                raise IncompleteValidationError(
                    f"GitHub API response could not be decoded: "
                    f"endpoint={endpoint}; attempt "
                    f"{attempt}/{API_MAX_ATTEMPTS}; "
                    f"{_api_error_summary(exc)}"
                ) from exc

        delay = _retry_delay(
            last_error or RuntimeError("unknown error"),
            attempt - 1,
        )
        status_text = (
            f" HTTP {last_error.code}"
            if isinstance(last_error, urllib.error.HTTPError)
            else ""
        )
        print(
            f"NOTICE GitHub API transient failure: "
            f"endpoint={endpoint};{status_text} "
            f"attempt {attempt}/{API_MAX_ATTEMPTS}; "
            f"retry in {delay:.3f}s; "
            f"{_api_error_summary(last_error)}"
        )
        SLEEP(delay)

    raise IncompleteValidationError(
        f"GitHub API retries exhausted: endpoint={endpoint}; "
        f"attempt {API_MAX_ATTEMPTS}/{API_MAX_ATTEMPTS}; "
        f"{_api_error_summary(last_error or RuntimeError('unknown error'))}"
    )


def gh_api(path: str) -> dict:
    """GET a GitHub API endpoint, following Link-header pagination."""
    result = _request_json(path)
    if not isinstance(result, list):
        if not isinstance(result, dict):
            raise IncompleteValidationError(
                f"Unexpected GitHub API response type for {path}"
            )
        return result

    items = list(result)
    url = path if path.startswith("https://") else _API_ROOT + path
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise IncompleteValidationError("GITHUB_TOKEN is missing")

    while True:
        request = urllib.request.Request(
            url,
            headers={
                "Accept": "application/vnd.github+json",
                "Authorization": f"Bearer {token}",
                "X-GitHub-Api-Version": _API_VERSION,
                "User-Agent": "session-evidence-gate",
            },
            method="GET",
        )

        links = ""
        last_error: BaseException | None = None

        for attempt in range(1, API_MAX_ATTEMPTS + 1):
            try:
                with urllib.request.urlopen(
                    request,
                    timeout=20,
                ) as response:
                    links = response.headers.get("Link", "")
                break

            except urllib.error.HTTPError as exc:
                last_error = exc
                try:
                    exc_body = exc.read().decode(
                        "utf-8",
                        errors="replace",
                    )
                except Exception:
                    exc_body = ""
                if not _is_rate_limit(
                    exc.code,
                    exc_body,
                ) and not 500 <= exc.code <= 599:
                    raise IncompleteValidationError(
                        f"GitHub pagination failed: endpoint="
                        f"{_api_endpoint(url)}; HTTP {exc.code}; "
                        f"attempt {attempt}/{API_MAX_ATTEMPTS}; "
                        f"{_api_error_summary(exc)}"
                    ) from exc
                if (
                    _is_rate_limit(exc.code, exc_body)
                    and attempt == API_MAX_ATTEMPTS
                ):
                    raise IncompleteValidationError(
                        f"GitHub pagination rate limit: endpoint="
                        f"{_api_endpoint(url)}; HTTP {exc.code}; "
                        f"attempt {attempt}/{API_MAX_ATTEMPTS}; "
                        f"retryable; {_api_error_summary(exc)}"
                    ) from exc

            except (
                http.client.HTTPException,
                OSError,
                TimeoutError,
                urllib.error.URLError,
            ) as exc:
                last_error = exc

            if attempt == API_MAX_ATTEMPTS:
                status_text = (
                    f"; HTTP {last_error.code}"
                    if isinstance(
                        last_error,
                        urllib.error.HTTPError,
                    )
                    else ""
                )
                raise IncompleteValidationError(
                    f"GitHub pagination retries exhausted: "
                    f"endpoint={_api_endpoint(url)}"
                    f"{status_text}; attempt "
                    f"{attempt}/{API_MAX_ATTEMPTS}; "
                    f"{_api_error_summary(last_error or RuntimeError('unknown error'))}"
                ) from last_error

            delay = _retry_delay(
                last_error or RuntimeError("unknown error"),
                attempt - 1,
            )
            print(
                f"NOTICE GitHub pagination transient failure: "
                f"endpoint={_api_endpoint(url)}; "
                f"attempt {attempt}/{API_MAX_ATTEMPTS}; "
                f"retry in {delay:.3f}s; "
                f"{_api_error_summary(last_error or RuntimeError('unknown error'))}"
            )
            SLEEP(delay)

        next_url = None
        for part in links.split(","):
            if 'rel="next"' in part:
                match = re.search(r"<([^>]+)>", part)
                if match:
                    next_url = match.group(1)
                    break

        if not next_url:
            break

        page = _request_json(next_url)
        if not isinstance(page, list):
            raise IncompleteValidationError(
                "Unexpected paginated GitHub API response"
            )
        items.extend(page)
        url = next_url

    return {"items": items}


def gh_graphql(query: str, variables: dict[str, Any]) -> dict:
    """Execute a GitHub GraphQL query and return its data object.

    GraphQL errors, HTTP failures, malformed responses, and missing data
    are incomplete evidence. Partial GraphQL data is never accepted.
    """
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise IncompleteValidationError("GITHUB_TOKEN is missing")

    payload = json.dumps(
        {
            "query": query,
            "variables": variables,
        }
    ).encode("utf-8")

    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "X-GitHub-Api-Version": _API_VERSION,
            "Content-Type": "application/json",
            "User-Agent": "session-evidence-gate",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            raw = response.read()
        decoded = raw.decode("utf-8")
        result = json.loads(decoded)
    except urllib.error.HTTPError as exc:
        raise IncompleteValidationError(
            f"GitHub GraphQL HTTP {exc.code}"
        ) from exc
    except (
        urllib.error.URLError,
        TimeoutError,
        ValueError,
        UnicodeDecodeError,
    ) as exc:
        raise IncompleteValidationError(
            f"GitHub GraphQL request failed: {exc}"
        ) from exc

    if not isinstance(result, dict):
        raise IncompleteValidationError(
            "GitHub GraphQL response is not an object"
        )

    errors = result.get("errors")
    if errors:
        if not isinstance(errors, list):
            raise IncompleteValidationError(
                "GitHub GraphQL returned malformed errors"
            )

        messages = []
        for error in errors:
            if not isinstance(error, dict):
                raise IncompleteValidationError(
                    "GitHub GraphQL returned a malformed error entry"
                )

            message = error.get("message")
            if not isinstance(message, str) or not message.strip():
                raise IncompleteValidationError(
                    "GitHub GraphQL returned an error without a message"
                )

            messages.append(message.strip())

        raise IncompleteValidationError(
            "GitHub GraphQL query failed: " + "; ".join(messages)
        )

    data = result.get("data")
    if not isinstance(data, dict):
        raise IncompleteValidationError(
            "GitHub GraphQL response has no complete data object"
        )

    return data


def _issue_cross_reference_at_rest(
    repo: str,
    issue_number: int,
    pr_number: int,
) -> datetime:
    """Return the first REST timeline cross-reference time for this PR."""
    response = gh_api(
        f"/repos/{repo}/issues/{issue_number}/timeline?per_page=100"
    )

    if isinstance(response, list):
        events = response
    elif isinstance(response, dict):
        events = response.get("items")
    else:
        events = None

    if not isinstance(events, list):
        raise IncompleteValidationError(
            f"Issue #{issue_number}: timeline response has no complete "
            "events list"
        )

    reference_times = []

    for event in events:
        if not isinstance(event, dict):
            raise IncompleteValidationError(
                f"Issue #{issue_number}: malformed timeline event"
            )

        if event.get("event") != "cross-referenced":
            continue

        source = event.get("source")
        source_issue = (
            source.get("issue")
            if isinstance(source, dict)
            else None
        )

        if not isinstance(source_issue, dict):
            continue

        if source_issue.get("number") != pr_number:
            continue

        if not isinstance(source_issue.get("pull_request"), dict):
            continue

        reference_times.append(
            _parse_api_timestamp(
                event.get("created_at"),
                (
                    f"Issue #{issue_number} PR #{pr_number} "
                    "cross-reference"
                ),
            )
        )

    if not reference_times:
        raise IncompleteValidationError(
            f"Issue #{issue_number}: no cross-reference event found "
            f"for PR #{pr_number}"
        )

    return min(reference_times)


_TIMELINE_QUERY = """
query IssueCrossReferencedEvents(
  $owner: String!,
  $name: String!,
  $number: Int!,
  $after: String
) {
  repository(owner: $owner, name: $name) {
    issue(number: $number) {
      timelineItems(
        itemTypes: [CROSS_REFERENCED_EVENT],
        first: 100,
        after: $after
      ) {
        pageInfo {
          hasNextPage
          endCursor
        }
        nodes {
          __typename
          ... on CrossReferencedEvent {
            createdAt
            source {
              __typename
              ... on PullRequest {
                number
              }
            }
          }
        }
      }
    }
  }
}
"""


def _issue_cross_reference_times_graphql(
    repo: str,
    issue_number: int,
    pr_number: int,
) -> list[datetime]:
    """Read the PR cross-reference times from the GraphQL timeline.

    GraphQL spends a different quota from REST, so an exhausted REST core
    budget leaves this path available. Anything short of a complete,
    well-formed page sequence is incomplete evidence.
    """
    if "/" not in repo:
        raise IncompleteValidationError(
            f"Invalid repository name for GraphQL lookup: {repo!r}"
        )

    owner, name = repo.split("/", 1)
    if not owner or not name:
        raise IncompleteValidationError(
            f"Invalid repository name for GraphQL lookup: {repo!r}"
        )

    after = None
    seen_cursors = set()
    reference_times = []

    while True:
        data = gh_graphql(
            _TIMELINE_QUERY,
            {
                "owner": owner,
                "name": name,
                "number": issue_number,
                "after": after,
            },
        )

        repository = data.get("repository")
        issue = (
            repository.get("issue")
            if isinstance(repository, dict)
            else None
        )
        if not isinstance(issue, dict):
            raise IncompleteValidationError(
                f"Issue #{issue_number}: GraphQL Issue lookup returned "
                "no Issue object"
            )

        connection = issue.get("timelineItems")
        if not isinstance(connection, dict):
            raise IncompleteValidationError(
                f"Issue #{issue_number}: GraphQL timelineItems "
                "connection is missing"
            )

        nodes = connection.get("nodes")
        if not isinstance(nodes, list):
            raise IncompleteValidationError(
                f"Issue #{issue_number}: GraphQL timelineItems nodes "
                "are missing or malformed"
            )

        for node in nodes:
            if not isinstance(node, dict):
                raise IncompleteValidationError(
                    f"Issue #{issue_number}: malformed GraphQL "
                    "timeline node"
                )

            if node.get("__typename") != "CrossReferencedEvent":
                continue

            source = node.get("source")
            if not isinstance(source, dict):
                raise IncompleteValidationError(
                    f"Issue #{issue_number}: cross-referenced event has "
                    "no source object"
                )

            if source.get("__typename") != "PullRequest":
                continue

            if source.get("number") != pr_number:
                continue

            try:
                reference_times.append(
                    _parse_api_timestamp(
                        node.get("createdAt"),
                        (
                            f"Issue #{issue_number} PR #{pr_number} "
                            "GraphQL cross-reference"
                        ),
                    )
                )
            except ValidationError as exc:
                raise IncompleteValidationError(
                    f"Issue #{issue_number}: unreadable GraphQL "
                    f"cross-reference timestamp: {exc}"
                ) from exc

        page_info = connection.get("pageInfo")
        if not isinstance(page_info, dict):
            raise IncompleteValidationError(
                f"Issue #{issue_number}: GraphQL timelineItems pageInfo "
                "is missing"
            )

        has_next = page_info.get("hasNextPage")
        if not isinstance(has_next, bool):
            raise IncompleteValidationError(
                f"Issue #{issue_number}: GraphQL timelineItems "
                "hasNextPage is missing or malformed"
            )

        if not has_next:
            break

        cursor = page_info.get("endCursor")
        if not isinstance(cursor, str) or not cursor:
            raise IncompleteValidationError(
                f"Issue #{issue_number}: GraphQL timelineItems "
                "endCursor is missing"
            )

        if cursor in seen_cursors:
            raise IncompleteValidationError(
                f"Issue #{issue_number}: GraphQL timelineItems "
                "pagination loop"
            )

        seen_cursors.add(cursor)
        after = cursor

    if not reference_times:
        raise IncompleteValidationError(
            f"Issue #{issue_number}: no cross-reference event found "
            f"for PR #{pr_number}"
        )

    return reference_times


def _issue_first_cross_reference_at(
    repo: str,
    issue_number: int,
    pr_number: int,
) -> datetime:
    """Return the first cross-reference time, REST first, GraphQL fallback.

    A REST quota rejection (403/429) says nothing about the pull request's
    content, so it must never end the read: the GraphQL timeline spends a
    separate budget and answers the same question. Only when both transports
    fail is the evidence INCOMPLETE, and the diagnostic keeps the REST cause
    so a quota error stays recognisable as a quota error.
    """
    try:
        return _issue_cross_reference_at_rest(
            repo,
            issue_number,
            pr_number,
        )
    except IncompleteValidationError as exc:
        rest_error = str(exc)
        print(
            f"NOTICE Issue #{issue_number}: REST timeline read incomplete; "
            f"degrading to GraphQL: {rest_error}"
        )

    try:
        reference_times = _issue_cross_reference_times_graphql(
            repo,
            issue_number,
            pr_number,
        )
    except IncompleteValidationError as graphql_error:
        raise IncompleteValidationError(
            f"Issue #{issue_number}: neither REST nor GraphQL could "
            f"establish the PR #{pr_number} cross-reference; "
            f"REST: {rest_error}; GraphQL: {graphql_error}"
        ) from graphql_error

    print(
        f"NOTICE Issue #{issue_number}: "
        "SESSION-EVIDENCE SOURCE: GraphQL timelineItems"
    )
    return min(reference_times)


def _issue_user_content_edit_times(
    repo: str,
    issue_number: int,
) -> list[datetime]:
    """Return every Issue user-content edit timestamp from GraphQL.

    The userContentEdits connection is fully paginated. A missing connection,
    malformed page, missing timestamp, pagination loop, GraphQL error, or
    count mismatch is incomplete evidence.

    The edit diff is intentionally not read or reversed.
    """
    if "/" not in repo:
        raise IncompleteValidationError(
            f"Invalid repository name for GraphQL lookup: {repo!r}"
        )

    owner, name = repo.split("/", 1)
    if not owner or not name:
        raise IncompleteValidationError(
            f"Invalid repository name for GraphQL lookup: {repo!r}"
        )

    query = """
    query IssueUserContentEdits(
      $owner: String!,
      $name: String!,
      $number: Int!,
      $after: String
    ) {
      repository(owner: $owner, name: $name) {
        issue(number: $number) {
          userContentEdits(first: 100, after: $after) {
            totalCount
            nodes {
              editedAt
            }
            pageInfo {
              hasNextPage
              endCursor
            }
          }
        }
      }
    }
    """

    after = None
    seen_cursors = set()
    edit_times = []
    expected_total = None

    while True:
        data = gh_graphql(
            query,
            {
                "owner": owner,
                "name": name,
                "number": issue_number,
                "after": after,
            },
        )

        repository = data.get("repository")
        issue = (
            repository.get("issue")
            if isinstance(repository, dict)
            else None
        )

        if not isinstance(issue, dict):
            raise IncompleteValidationError(
                f"Issue #{issue_number}: GraphQL Issue lookup returned "
                "no Issue object"
            )

        connection = issue.get("userContentEdits")
        if not isinstance(connection, dict):
            raise IncompleteValidationError(
                f"Issue #{issue_number}: GraphQL userContentEdits "
                "connection is missing"
            )

        total_count = connection.get("totalCount")
        if (
            isinstance(total_count, bool)
            or not isinstance(total_count, int)
            or total_count < 0
        ):
            raise IncompleteValidationError(
                f"Issue #{issue_number}: invalid userContentEdits totalCount"
            )

        if expected_total is None:
            expected_total = total_count
        elif total_count != expected_total:
            raise IncompleteValidationError(
                f"Issue #{issue_number}: userContentEdits totalCount "
                "changed during pagination"
            )

        nodes = connection.get("nodes")
        if not isinstance(nodes, list):
            raise IncompleteValidationError(
                f"Issue #{issue_number}: userContentEdits nodes "
                "are missing or malformed"
            )

        for node in nodes:
            if not isinstance(node, dict):
                raise IncompleteValidationError(
                    f"Issue #{issue_number}: malformed userContentEdits node"
                )

            edit_times.append(
                _parse_api_timestamp(
                    node.get("editedAt"),
                    f"Issue #{issue_number} userContentEdits.editedAt",
                )
            )

        page_info = connection.get("pageInfo")
        if not isinstance(page_info, dict):
            raise IncompleteValidationError(
                f"Issue #{issue_number}: userContentEdits pageInfo "
                "is missing"
            )

        has_next_page = page_info.get("hasNextPage")
        if not isinstance(has_next_page, bool):
            raise IncompleteValidationError(
                f"Issue #{issue_number}: invalid userContentEdits "
                "hasNextPage"
            )

        if not has_next_page:
            break

        next_cursor = page_info.get("endCursor")
        if not isinstance(next_cursor, str) or not next_cursor:
            raise IncompleteValidationError(
                f"Issue #{issue_number}: userContentEdits has another page "
                "but no endCursor"
            )

        if next_cursor in seen_cursors:
            raise IncompleteValidationError(
                f"Issue #{issue_number}: userContentEdits pagination "
                "cursor repeated"
            )

        seen_cursors.add(next_cursor)
        after = next_cursor

    if expected_total != len(edit_times):
        raise IncompleteValidationError(
            f"Issue #{issue_number}: userContentEdits is incomplete; "
            f"expected {expected_total} nodes, received {len(edit_times)}"
        )

    return sorted(edit_times)


def _load_issue_temporal_metadata(
    repo: str,
    issue_number: int,
    pr_number: int,
) -> tuple[datetime, datetime | None]:
    """Return (first PR cross-reference time, first edit at/after it).

    An edit at exactly the cross-reference timestamp is treated as
    ambiguous and therefore unsafe, just like an edit after that timestamp.
    """
    reference_at = _issue_first_cross_reference_at(
        repo,
        issue_number,
        pr_number,
    )

    edit_times = _issue_user_content_edit_times(
        repo,
        issue_number,
    )

    edits_at_or_after_reference = [
        edited_at
        for edited_at in edit_times
        if edited_at >= reference_at
    ]

    first_post_reference_edit = (
        min(edits_at_or_after_reference)
        if edits_at_or_after_reference
        else None
    )

    return reference_at, first_post_reference_edit


def gh_pr_files_paths(
    repo: str,
    pr_number: int,
) -> set[str]:
    """Return paths changed by this pull request, including rename origins.

    The pull-request files endpoint reports the PR's own file list rather
    than a Base-to-Head comparison. GitHub paginates this endpoint and
    exposes at most 3000 files. A result at that ceiling is treated as
    potentially truncated and therefore fails closed.

    gh_api() normally wraps list responses as {"items": [...]}. Accepting
    a direct list as well keeps this helper compatible with simple API
    fakes and alternate list-response adapters.
    """
    if (
        isinstance(pr_number, bool)
        or not isinstance(pr_number, int)
        or pr_number <= 0
    ):
        raise ValidationError(
            "unable to determine changed paths: "
            "pull request number is missing or invalid"
        )

    response = gh_api(
        f"/repos/{repo}/pulls/{pr_number}/files?per_page=100"
    )

    if isinstance(response, list):
        files = response
        truncated = False
    elif isinstance(response, dict):
        truncated = bool(response.get("truncated"))
        files = response.get("items")
    else:
        raise ValidationError(
            "unable to determine changed paths: "
            "invalid pull request files response"
        )

    if truncated:
        raise ValidationError(
            "unable to determine changed paths: "
            "GitHub pull request files result is truncated"
        )

    if not isinstance(files, list):
        raise ValidationError(
            "unable to determine changed paths: "
            "pull request files response has no files list"
        )

    if len(files) >= 3000:
        raise ValidationError(
            "unable to determine changed paths: "
            "pull request files result reached the 3000-file limit "
            "and may be truncated"
        )

    changed: set[str] = set()

    for item in files:
        if not isinstance(item, dict):
            raise ValidationError(
                "unable to determine changed paths: "
                "invalid pull request file entry"
            )

        path = item.get("filename")
        if not isinstance(path, str) or not path:
            raise ValidationError(
                "unable to determine changed paths: "
                "pull request file entry has no filename"
            )

        changed.add(path)

        previous_path = item.get("previous_filename")
        if previous_path is not None:
            if not isinstance(previous_path, str) or not previous_path:
                raise ValidationError(
                    "unable to determine changed paths: "
                    "pull request rename entry has an invalid "
                    "previous_filename"
                )
            changed.add(previous_path)
        elif item.get("status") == "renamed":
            raise ValidationError(
                "unable to determine changed paths: "
                "renamed pull request file entry has no previous_filename"
            )

    return changed


def gh_compare_paths(
    repo: str,
    base_sha: str,
    head_sha: str,
) -> set[str]:
    """Return paths added or changed between the PR Base and Head trees.

    GitHub's compare endpoint exposes at most 300 changed files. A response
    at that limit is treated as potentially truncated and therefore fails
    closed. No file-content diff is requested or inspected.
    """
    if not isinstance(base_sha, str) or not re.fullmatch(
        r"[0-9a-fA-F]{40,64}", base_sha
    ):
        raise ValidationError(
            "unable to determine changed paths: PR Base SHA is missing or invalid"
        )

    if not isinstance(head_sha, str) or not re.fullmatch(
        r"[0-9a-fA-F]{40,64}", head_sha
    ):
        raise ValidationError(
            "unable to determine changed paths: PR Head SHA is missing or invalid"
        )

    response = gh_api(
        f"/repos/{repo}/compare/{base_sha}...{head_sha}"
    )

    if not isinstance(response, dict):
        raise ValidationError(
            "unable to determine changed paths: invalid compare response"
        )

    if response.get("truncated"):
        raise ValidationError(
            "unable to determine changed paths: GitHub compare result is truncated"
        )

    files = response.get("files")
    if not isinstance(files, list):
        raise ValidationError(
            "unable to determine changed paths: compare response has no files list"
        )

    if len(files) >= 300:
        raise ValidationError(
            "unable to determine changed paths: compare result reached "
            "the 300-file limit and may be truncated"
        )

    changed = set()
    for item in files:
        if not isinstance(item, dict):
            raise ValidationError(
                "unable to determine changed paths: invalid file entry"
            )

        path = item.get("filename")
        if not isinstance(path, str) or not path:
            raise ValidationError(
                "unable to determine changed paths: file entry has no filename"
            )

        changed.add(path)

    return changed


def gh_tree(repo: str, sha: str) -> list[dict]:
    """Read the recursive Git tree for an exact commit SHA."""
    key = (repo, sha)
    if key in _TREE_CACHE:
        return _TREE_CACHE[key]

    try:
        response = gh_api(
            f"/repos/{repo}/git/trees/{sha}?recursive=1"
        )
    except IncompleteValidationError:
        raise
    except Exception as exc:
        raise IncompleteValidationError(
            f"Git tree API read failed for {sha}: {exc}"
        ) from exc

    tree = response.get("tree") if isinstance(response, dict) else None
    if not isinstance(tree, list):
        raise IncompleteValidationError(
            f"Git tree response is incomplete for commit {sha}"
        )
    if response.get("truncated"):
        raise IncompleteValidationError(
            f"Git tree for {sha} is truncated; refusing partial validation"
        )

    _TREE_CACHE[key] = tree
    return tree

def gh_blob_bytes(repo: str, sha: str, path: str) -> bytes:
    """Read original bytes from a blob SHA obtained from the PR Head tree."""
    key = (repo, sha, path)
    if key in _BLOB_BYTES_CACHE:
        return _BLOB_BYTES_CACHE[key]

    if not isinstance(sha, str) or not re.fullmatch(
        r"[0-9a-fA-F]{40,64}", sha
    ):
        raise ValidationError(f"Invalid Git blob SHA for {path}")

    try:
        response = gh_api(f"/repos/{repo}/git/blobs/{sha}")
    except IncompleteValidationError:
        raise
    except Exception as exc:
        raise IncompleteValidationError(
            f"Git blob API read failed for {path}: {exc}"
        ) from exc

    if not isinstance(response, dict):
        raise IncompleteValidationError(
            f"Git blob response is incomplete for {path}"
        )
    if response.get("encoding") != "base64":
        raise IncompleteValidationError(
            f"Unsupported or missing blob encoding: {path}"
        )

    try:
        content = response["content"]
        if not isinstance(content, str):
            raise TypeError("blob content is not a string")
        raw = base64.b64decode(
            "".join(content.split()),
            validate=True,
        )
    except (KeyError, ValueError, TypeError) as exc:
        raise IncompleteValidationError(
            f"Cannot read or decode blob bytes: {path}"
        ) from exc

    _BLOB_BYTES_CACHE[key] = raw
    return raw

def gh_blob_text(repo: str, sha: str, path: str) -> str:
    """Read UTF-8 text from a blob SHA obtained from the PR Head tree."""
    key = (repo, sha, path)
    if key in _BLOB_CACHE:
        return _BLOB_CACHE[key]

    try:
        result = gh_blob_bytes(repo, sha, path).decode("utf-8")
    except IncompleteValidationError:
        raise
    except UnicodeDecodeError as exc:
        raise ValidationError(
            f"Cannot decode text blob as UTF-8: {path}"
        ) from exc

    _BLOB_CACHE[key] = result
    return result

# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------

@dataclass
class IssueRecord:
    number: int
    url: str
    created_at: datetime
    body: str
    is_historical: bool
    reference_at: datetime | None = None
    post_reference_edit_at: datetime | None = None
    temporal_check_complete: bool = False
    temporal_check_source: str | None = "pre_cutoff_current_body_only"


@dataclass
class ValidationContext:
    repo: str
    pr_number: int
    pr: dict
    body: str
    head_sha: str
    tree: list[dict]
    tree_by_path: dict[str, dict]
    effective_at: datetime
    issues: dict[int, IssueRecord]
    pr_created_at: datetime


# ---------------------------------------------------------------------------
# Common parsing
# ---------------------------------------------------------------------------

FIELD_ALIASES = {
    "ai-assisted work": "ai-assisted work",
    "session evidence reference(s)": "session evidence reference(s)",
    "session evidence references": "session evidence reference(s)",
    # The short form names the same PR field, not a different evidence type.
    # The alias only widens the *label*; the value requirements (YES needs a
    # reference, NO needs N/A, every reference must resolve in the Head tree)
    # are unchanged.
    "session evidence": "session evidence reference(s)",
    "related issue(s)": "related issue(s)",
    "related issues": "related issue(s)",
    "owning issue": "related issue(s)",
    # The PR template shipped this spelling; it names the same field.
    "owning issue url": "related issue(s)",
}

# The labels the validator reads. A line carrying one of them starts a new
# field, so it ends the block of the field above it even without a heading:
# the PR template stacks its fields as consecutive "- Label: value" bullets.
FIELD_LABELS = frozenset(
    {
        "work item id",
        "related issue(s)",
        "ai-assisted work",
        "session evidence reference(s)",
        "related pr(s)",
        "session id / prompt id + version + sha-256",
        "accountable owner",
        "implementing session / author",
        "independent reviewer (github login)",
        "integration / acceptance authority",
        "pr-governance-001 status / 标准状态",
    }
)


# Aliases that name a field only in the inline "Label: value" form. A
# Markdown heading is also how a document names a *section*, and "Session
# evidence" is a natural section title. Treating that heading as the field
# would capture the section's prose as the reference list.
INLINE_ONLY_ALIASES = frozenset({"session evidence"})


# Guidance appended to PR-scope field errors. It names the exact labels the
# validator reads; it never supplies a value and never relaxes a check.
PR_FIELD_GUIDANCE = (
    "\nRequired PR fields:\n"
    "- Related issue(s)\n"
    "- AI-assisted work\n"
    "- Session evidence reference(s)"
)

PR_MAPPING_TABLE_GUIDANCE = (
    "\nRequired per-Issue mapping table:\n"
    "| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |\n"
    "| --- | --- | --- |\n"
    "| #NNN | YES or NO | path, or N/A |\n"
    "Exactly one row is required for each Related Issue."
)


def _normalise_label(value: str) -> str:
    # A Markdown list marker is presentation, not part of the field name.
    # The repository's own PR template writes every field as "- Label: value".
    value = re.sub(r"^[-*+]\s+", "", value.strip())
    # Markdown emphasis around a field label is presentation as well:
    # "- **AI-assisted work:** YES" and "## **AI-assisted work**" name the
    # same field as their plain forms. Only the outer emphasis pair is
    # removed; nothing inside the label is rewritten.
    value = re.sub(r"^(?:\*\*|__)", "", value)
    value = re.sub(r"(?:\*\*|__)$", "", value)
    return re.sub(r"\s+", " ", value.lower())
def _normalise_field_label(value: str) -> str | None:
    """Normalize a field label without accepting inline-code labels."""
    value = value.strip()
    if "`" in value:
        return None

    for marker in ("**", "__"):
        if value.startswith(marker) and value.endswith(marker):
            value = value[len(marker):-len(marker)].strip()
            break
        if value.startswith(marker) and not value.endswith(marker):
            value = value + marker
            value = value[len(marker):-len(marker)].strip()
            break

    normalised = _normalise_label(value)
    return FIELD_ALIASES.get(normalised, normalised)


def _normalise_field_label_before_colon(value: str) -> str:
    """Normalize a field label when its closing emphasis marker follows ':'.

    For example, '**AI-assisted work:** YES' has a label whose closing
    '**' is located immediately after the colon.
    """
    value = value.strip()

    if value.startswith("**") and not value.endswith("**"):
        value = value + "**"
    elif value.startswith("__") and not value.endswith("__"):
        value = value + "__"

    value = re.sub(r"^\*\*(.*?)\*\*$", r"\1", value)
    value = re.sub(r"^__(.*?)__$", r"\1", value)

    return _normalise_label(value)

def _is_field_boundary_line(line: str) -> bool:
    """Return whether a line syntactically resembles a known field label.

    Inline-code labels count as block boundaries so they cannot be
    swallowed by the preceding field, but they are not accepted as
    declarations by _extract_field.
    """
    stripped = line.strip()

    heading = re.fullmatch(
        r"#{1,6}\s+(.+?)\s*#*\s*",
        stripped,
    )
    if heading:
        candidate = heading.group(1).strip()
        candidate = candidate.replace("`", "")
        candidate = _normalise_field_label_before_colon(candidate)
        candidate = FIELD_ALIASES.get(candidate, candidate)
        return candidate in FIELD_LABELS

    match = re.match(
        r"^\s*([^:]+?)\s*:\s*(.*?)\s*$",
        stripped,
    )
    if not match:
        return False

    candidate = match.group(1).strip()

    # This is boundary detection only. Removing backticks here must not
    # make the line a valid declaration in _extract_field.
    candidate = candidate.replace("`", "")
    candidate = _normalise_field_label_before_colon(candidate)
    candidate = FIELD_ALIASES.get(candidate, candidate)

    return candidate in FIELD_LABELS
def _markdown_list_content_indent(
    lines: list[str],
    index: int,
) -> int | None:
    """Return the content indentation of the enclosing Markdown list item.

    Blank lines do not end a list item. A non-list, non-indented line does.
    The returned indentation includes the list marker and its following
    whitespace, so continuation lines retain their original indentation.
    """
    if index < 0 or index >= len(lines):
        return None

    current = lines[index]
    if not current.strip():
        return None

    current_indent = len(current) - len(current.lstrip(" "))
    if current_indent < 2:
        return None

    for previous_index in range(index - 1, -1, -1):
        previous = lines[previous_index]

        if not previous.strip():
            continue

        item = re.match(
            r"^( *)(?:[-+*]|\d+[.)])([ \t]+)",
            previous,
        )
        if item:
            marker_indent = len(item.group(1))
            marker_end = item.end()
            content_indent = marker_end

            if current_indent >= content_indent:
                return content_indent

            return None

        previous_indent = len(previous) - len(previous.lstrip(" "))

        # An indented line may itself be a continuation of the list item.
        if previous_indent >= 2:
            continue

        # A root-level non-list line ends the enclosing list context.
        return None

    return None
def _field_value_from_lines(
    lines: list[str],
    index: int,
    inline_value: str | None = None,
) -> str:
    """Resolve a field value from its inline text or its following block.

    Preserve the original indentation of nonblank continuation lines.
    Only leading and trailing blank lines are removed.
    """
    if inline_value is not None and inline_value.strip():
        return inline_value.strip()

    block: list[str] = []

    for following in lines[index + 1:]:
        stripped = following.strip()

        if re.fullmatch(r"#{1,6}\s+.*", stripped):
            break

        if stripped.startswith("|"):
            break

        if _is_field_boundary_line(following):
            break

        block.append(following)

    start = 0
    while start < len(block) and not block[start].strip():
        start += 1

    if start == len(block):
        return ""

    end = len(block)
    while end > start and not block[end - 1].strip():
        end -= 1

    return "\n".join(block[start:end])
def _field_lines_without_fenced_code(
    lines: list[str],
) -> list[str]:
    """Blank fenced code and root-level indented code without shifting lines.

    Fences may be nested in Markdown list items. Their indentation is
    interpreted relative to the enclosing list item's content indentation.
    List continuation lines are retained verbatim, including indentation.
    """
    result: list[str] = []
    fence_char: str | None = None
    fence_length = 0
    fence_base_indent = 0

    for index, line in enumerate(lines):
        if fence_char is not None:
            leading = len(line) - len(line.lstrip(" "))
            closing_indent = leading - fence_base_indent

            closing = (
                0 <= closing_indent <= 3
                and re.fullmatch(
                    rf"{re.escape(fence_char)}"
                    rf"{{{fence_length},}}[ \t]*",
                    line[leading:],
                )
                is not None
            )

            result.append("")

            if closing:
                fence_char = None
                fence_length = 0
                fence_base_indent = 0

            continue

        list_content_indent = _markdown_list_content_indent(
            lines,
            index,
        )

        leading = len(line) - len(line.lstrip(" "))
        base_indent = (
            list_content_indent
            if list_content_indent is not None
            else 0
        )
        relative_indent = leading - base_indent

        opening = None
        if 0 <= relative_indent <= 3:
            opening = re.match(
                r"(`{3,}|~{3,})(.*)$",
                line[leading:],
            )

        if opening:
            marker = opening.group(1)
            info = opening.group(2)

            # CommonMark does not allow backticks in a backtick-fence
            # info string.
            if marker[0] == "`" and "`" in info:
                result.append(line)
                continue

            fence_char = marker[0]
            fence_length = len(marker)
            fence_base_indent = base_indent
            result.append("")
            continue

        if not line.strip():
            result.append("")
            continue

        # Root-level indented code is excluded. Indented list continuation
        # text is not: preserve the original line, including its spaces.
        if leading >= 4 and list_content_indent is None:
            result.append("")
            continue

        result.append(line)

    return result
def _mask_inline_code_spans(line: str) -> str:
    """Mask same-line backtick-delimited spans without changing offsets."""
    pattern = re.compile(
        r"(?<!`)(`+)(?!`).*?(?<!`)\1(?!`)"
    )
    return pattern.sub(
        lambda match: " " * (match.end() - match.start()),
        line,
    )
def _extract_field(body: str, label: str) -> str | None:
    """Read either a Markdown heading field or a Label: value field.

    Fenced code and inline-code spans cannot declare fields. The original
    lines are retained for value extraction so inline code in a value is
    not destroyed.
    """
    wanted_raw = _normalise_field_label_before_colon(label)
    wanted = FIELD_ALIASES.get(wanted_raw, wanted_raw)

    original_lines = body.splitlines()
    lines = _field_lines_without_fenced_code(original_lines)

    # Heading form: ## Label followed by its value.
    for index, line in enumerate(lines):
        scan_line = _mask_inline_code_spans(line)

        heading = re.fullmatch(
            r"#{1,6}\s+(.+?)\s*#*\s*",
            scan_line.strip(),
        )
        if not heading:
            continue

        raw_label = _normalise_label(heading.group(1))
        heading_label = FIELD_ALIASES.get(raw_label, raw_label)
        if heading_label != wanted:
            continue

        if raw_label in INLINE_ONLY_ALIASES:
            # "## Session evidence" is a section title, not the field.
            continue

        return _field_value_from_lines(
            lines,
            index,
        )

    # Inline form: Label: value
    for index, line in enumerate(lines):
        scan_line = _mask_inline_code_spans(line)
        # Emphasis markers around the label are presentation too. Replace
        # each pair with two spaces so the offsets still index the original
        # line, while "- **Label:** value" matches as "- Label: value". The
        # value itself is read back from the original line, so emphasis
        # never leaks into a path or into the YES/NO enumeration check.
        match_line = re.sub(r"\*\*|__", "  ", scan_line)
        match = re.match(
            r"^\s*([^:]+?)\s*:\s*(.*?)\s*$",
            match_line,
        )
        if not match:
            continue

        label_text = match.group(1)

        # A label containing backticks is never a valid declaration.
        if "`" in label_text:
            continue

        found_raw = _normalise_field_label_before_colon(
            label_text
        )
        found = FIELD_ALIASES.get(found_raw, found_raw)

        if found != wanted:
            continue

        inline_value = line[match.start(2):match.end(2)]

        # In **Label:** value, the closing emphasis marker is on the
        # value side of the colon. It belongs to the label, not the value.
        if (
            label_text.strip().startswith("**")
            and not label_text.strip().endswith("**")
            and inline_value.startswith("**")
        ):
            inline_value = inline_value[2:].lstrip()

        elif (
            label_text.strip().startswith("__")
            and not label_text.strip().endswith("__")
            and inline_value.startswith("__")
        ):
            inline_value = inline_value[2:].lstrip()

        return _field_value_from_lines(
            lines,
            index,
            inline_value,
        )

    return None
def _related_issue_field_counts(
    body: str,
) -> tuple[int, int, bool]:
    """Count canonical and aliased Related Issue fields and detect NONE.

    Scan every field instead of relying on _extract_field(), which returns
    only the first matching field. This prevents a second or aliased field
    from turning an ambiguous declaration into an accepted NONE.
    """
    canonical_count = 0
    total_count = 0
    contains_none = False
    lines = _field_lines_without_fenced_code(body.splitlines())

    for index, line in enumerate(lines):
        scan_line = _mask_inline_code_spans(line)
        heading = re.fullmatch(
            r"#{1,6}\s+(.+?)\s*#*\s*",
            scan_line.strip(),
        )

        if heading:
            # Headings must use the canonical label; aliases are counted
            # separately so they cannot authorize a NONE declaration.
            label = _normalise_label(heading.group(1))
            inline_value = None
        else:
            match = re.match(
                r"^\s*([^:]+?)\s*:\s*(.*?)\s*$",
                scan_line,
            )
            if not match:
                continue

            label = _normalise_field_label_before_colon(
                match.group(1)
            )
            inline_value = line[match.start(2):match.end(2)]

        if FIELD_ALIASES.get(label, label) != "related issue(s)":
            continue

        total_count += 1
        if label == "related issue(s)":
            canonical_count += 1

        value = _field_value_from_lines(
            lines,
            index,
            inline_value,
        )
        visible_value = "\n".join(
            _mask_inline_code_spans(item)
            for item in value.splitlines()
        )
        if re.search(r"\bNONE\b", visible_value, flags=re.IGNORECASE):
            contains_none = True

    return canonical_count, total_count, contains_none


def _explicit_no_related_issue_declaration(body: str) -> bool:
    """Accept only one canonical Related issue(s): NONE declaration."""
    canonical_count, total_count, contains_none = (
        _related_issue_field_counts(body)
    )

    if not contains_none:
        return False

    field = _extract_field(body, "Related issue(s)")
    if field is None or field.strip() != "NONE":
        raise ValidationError(
            "PR description: malformed no-related-Issue declaration; "
            "use the exact value NONE"
        )

    if canonical_count != 1 or total_count != 1:
        raise ValidationError(
            "PR description: NONE requires exactly one canonical "
            "Related issue(s) field and no aliases or duplicates"
        )

    return True


def _parse_status(value: str | None, location: str) -> str:
    if value is None:
        raise ValidationError(
            f"{location}: missing AI-assisted work declaration"
            + (PR_FIELD_GUIDANCE if location == "PR" else "")
        )

    result = value.strip().upper()
    if result not in ("YES", "NO"):
        raise ValidationError(
            f"{location}: AI-assisted work must be YES or NO"
        )
    return result


def _parse_reference_lines(
    value: str | None,
    location: str,
) -> list[str]:
    if value is None:
        raise ValidationError(
            f"{location}: missing Session evidence reference(s)"
            + (PR_FIELD_GUIDANCE if location == "PR" else "")
        )

    normalised = re.sub(
        r"<br\s*/?>",
        "\n",
        value,
        flags=re.IGNORECASE,
    )

    refs = []

    for raw_line in normalised.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        line = re.sub(r"^[-*+]\s+", "", line).strip()

        if line.startswith("|"):
            line = line.strip("|").strip()

        # A semicolon is an established same-line reference separator.
        # Parse each item independently so malformed individual references
        # remain errors rather than being accepted as one combined path.
        parts = line.split(";")

        for part in parts:
            reference = part.strip()
            if not reference:
                raise ValidationError(
                    f"{location}: malformed evidence reference"
                )

            # Remove sentence punctuation before unwrapping Markdown
            # delimiters, so a trailing period after inline code is harmless.
            reference = reference.rstrip(".,;:").strip()

            markdown_link = re.fullmatch(
                r"\[([^\]]+)\]\(([^)]+)\)",
                reference,
            )
            if markdown_link:
                reference = markdown_link.group(1).strip()

            html_code = re.fullmatch(
                r"<code>(.*?)</code>",
                reference,
                flags=re.IGNORECASE | re.DOTALL,
            )
            if html_code:
                reference = html_code.group(1).strip()

            bold = re.fullmatch(
                r"\*\*(.+?)\*\*",
                reference,
                flags=re.DOTALL,
            )
            if bold:
                reference = bold.group(1).strip()

            inline_code = re.fullmatch(
                r"`([^`\n]+)`",
                reference,
            )
            if inline_code:
                reference = inline_code.group(1).strip()

            if (
                not reference
                or "`" in reference
                or "<" in reference
                or ">" in reference
                or any(char.isspace() for char in reference)
            ):
                raise ValidationError(
                    f"{location}: malformed evidence reference: {part.strip()}"
                )

            refs.append(reference)

    if not refs:
        raise ValidationError(
            f"{location}: no evidence references"
        )

    if any(reference.upper() == "N/A" for reference in refs):
        if len(refs) != 1 or refs[0].upper() != "N/A":
            raise ValidationError(
                f"{location}: N/A cannot be combined with evidence paths"
            )
        return []

    if len(refs) != len(set(refs)):
        raise ValidationError(
            f"{location}: duplicate evidence references"
        )

    return refs
def _contains_joined_values(value: str) -> bool:
    """Detect forbidden attempts to encode multiple values in one field."""
    if not isinstance(value, str):
        return False
    return bool(re.search(r"[,;+]|\s", value.strip()))


def _check_single_value(value: Any, location: str) -> None:
    if isinstance(value, bool):
        raise ValidationError(
            f"{location}: required single value is missing"
        )

    if isinstance(value, int):
        if value < 0:
            raise ValidationError(
                f"{location}: integer value must be nonnegative"
            )
        return

    if not isinstance(value, str) or not value.strip():
        raise ValidationError(
            f"{location}: required single value is missing"
        )

    if _contains_joined_values(value):
        raise ValidationError(
            f"{location}: joined multi-value field is forbidden; "
            "use separate session_evidence entries"
        )


# ---------------------------------------------------------------------------
# Timestamp and path validation
# ---------------------------------------------------------------------------

def parse_utc_timestamp(value: str) -> datetime:
    if not isinstance(value, str) or not re.fullmatch(
        r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z",
        value,
    ):
        raise ValidationError(
            "Effective timestamp must be UTC ISO-8601 ending in Z"
        )

    try:
        return datetime.strptime(
            value,
            "%Y-%m-%dT%H:%M:%SZ",
        ).replace(tzinfo=timezone.utc)
    except ValueError as exc:
        raise ValidationError(
            "Invalid effective UTC timestamp"
        ) from exc


def _parse_api_timestamp(
    value: str,
    location: str,
) -> datetime:
    if not isinstance(value, str):
        raise ValidationError(
            f"{location}: missing created_at"
        )

    try:
        result = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )
    except ValueError as exc:
        raise ValidationError(
            f"{location}: invalid created_at timestamp"
        ) from exc

    if result.tzinfo is None:
        raise ValidationError(
            f"{location}: created_at must include a timezone"
        )

    return result.astimezone(timezone.utc)


def validate_canonical_evidence_path(
    path: str,
    location: str,
) -> str:
    if not isinstance(path, str) or not path:
        raise ValidationError(
            f"{location}: empty evidence path"
        )

    if path != path.strip():
        raise ValidationError(
            f"{location}: surrounding whitespace in path"
        )

    if "\\" in path:
        raise ValidationError(
            f"{location}: backslash is forbidden"
        )

    if path.startswith("/"):
        raise ValidationError(
            f"{location}: absolute path is forbidden"
        )

    if re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:", path):
        raise ValidationError(
            f"{location}: URL scheme is forbidden"
        )

    if "%" in path:
        raise ValidationError(
            f"{location}: percent encoding is forbidden"
        )

    parts = path.split("/")

    if any(part == "" for part in parts):
        raise ValidationError(
            f"{location}: empty path segment"
        )

    if any(part in (".", "..") for part in parts):
        raise ValidationError(
            f"{location}: dot path segment is forbidden"
        )

    if PurePosixPath(path).is_absolute():
        raise ValidationError(
            f"{location}: absolute POSIX path"
        )

    if path != "/".join(parts):
        raise ValidationError(
            f"{location}: noncanonical path"
        )

    return path


def _tree_index(tree: list[dict]) -> dict[str, dict]:
    result = {}

    for item in tree:
        path = item.get("path")
        if not isinstance(path, str):
            raise ValidationError(
                "Git tree contains an invalid path"
            )

        if path in result:
            raise ValidationError(
                f"Duplicate Git tree path: {path}"
            )

        result[path] = item

    return result


def _validate_regular_file(
    path: str,
    tree_index: dict[str, dict],
    location: str,
) -> dict:
    validate_canonical_evidence_path(path, location)
    item = tree_index.get(path)

    if item is None:
        raise ValidationError(
            f"{location}: path does not exist in PR Head Git tree: {path}"
        )

    if item.get("type") != "blob":
        raise ValidationError(
            f"{location}: target is not a Git blob: {path}"
        )

    if item.get("mode") not in ("100644", "100755"):
        raise ValidationError(
            f"{location}: target is not a regular file "
            f"(mode {item.get('mode')}): {path}"
        )

    if (
        not isinstance(item.get("size"), int)
        or item["size"] <= 0
    ):
        raise ValidationError(
            f"{location}: evidence file is empty: {path}"
        )

    if not isinstance(item.get("sha"), str) or not item["sha"]:
        raise ValidationError(
            f"{location}: missing Git blob SHA: {path}"
        )

    return item


# ---------------------------------------------------------------------------
# Issue references
# ---------------------------------------------------------------------------

def _normalise_issue_reference(
    value: str,
    repo: str,
) -> int:
    value = value.strip()

    if re.fullmatch(r"#\d+", value):
        return int(value[1:])

    expected = re.fullmatch(
        r"https://github\.com/([^/]+)/([^/]+)/issues/(\d+)/?",
        value,
    )
    if not expected:
        raise ValidationError(
            f"Invalid GitHub Issue reference: {value}"
        )

    actual_repo = (
        f"{expected.group(1)}/{expected.group(2)}"
    )
    if actual_repo.lower() != repo.lower():
        raise ValidationError(
            f"Issue reference belongs to another repository: {value}"
        )

    return int(expected.group(3))


def _canonical_issue_url(number: int, repo: str) -> str:
    return f"https://github.com/{repo}/issues/{number}"


def parse_related_issues(
    body: str,
    repo: str,
) -> list[int]:
    if _explicit_no_related_issue_declaration(body):
        return []

    field = _extract_field(body, "Related issue(s)")

    if field is None:
        raise ValidationError(
            "PR description: missing Related issue(s)"
            + PR_FIELD_GUIDANCE
        )

    values = re.findall(
        r"https://github\.com/[^/\s]+/[^/\s]+/issues/\d+/?|(?<![\\#\w])#\d+",
        "\n".join(_mask_inline_code_spans(line) for line in field.splitlines()).replace(r"\#", "  "),
    )

    if not values:
        raise ValidationError(
            "PR description: no parseable Related Issues"
        )

    numbers = [
        _normalise_issue_reference(value, repo)
        for value in values
    ]

    if len(numbers) != len(set(numbers)):
        raise ValidationError(
            "PR description: duplicate Related Issue"
        )

    return numbers
def _parse_issue_declaration(
    body: str,
    number: int,
) -> tuple[str, list[str]] | None:
    status_value = _extract_field(
        body,
        "AI-assisted work",
    )
    refs_value = _extract_field(
        body,
        "Session evidence reference(s)",
    )

    if status_value is None and refs_value is None:
        return None

    if status_value is None or refs_value is None:
        raise ValidationError(
            f"Issue #{number}: incomplete AI-assisted work declaration"
        )

    status = _parse_status(
        status_value,
        f"Issue #{number}",
    )
    refs = _parse_reference_lines(
        refs_value,
        f"Issue #{number}",
    )

    if status == "YES" and not refs:
        raise ValidationError(
            f"Issue #{number}: YES requires evidence references"
        )

    if status == "NO" and refs:
        raise ValidationError(
            f"Issue #{number}: NO requires N/A"
        )

    return status, refs


# ---------------------------------------------------------------------------
# PR Issue mapping
# ---------------------------------------------------------------------------

def parse_pr_issue_table(
    body: str,
    repo: str,
) -> dict[int, tuple[str, list[str]]]:
    lines = _field_lines_without_fenced_code(body.splitlines())
    header_index = None

    for index, line in enumerate(lines):
        line = _mask_inline_code_spans(line)
        if (
            "Related Issue" in line
            and "Issue AI-assisted work" in line
            and "Evidence refs for this Issue" in line
        ):
            header_index = index
            break

    if header_index is None:
        raise ValidationError(
            "PR description: missing per-Issue mapping table"
            + PR_MAPPING_TABLE_GUIDANCE
        )

    result = {}
    index = header_index + 1
    separator_seen = False

    while index < len(lines):
        stripped = lines[index].strip()

        if not stripped.startswith("|"):
            if result:
                break
            index += 1
            continue

        # A table row may continue over multiple physical lines when
        # a cell contains newline-separated evidence paths. Keep joining
        # until the row has its closing pipe delimiter.
        row = stripped
        while not row.rstrip().endswith("|"):
            index += 1
            if index >= len(lines):
                raise ValidationError(
                    "PR mapping table: unterminated table row"
                )

            continuation = lines[index].strip()
            if not continuation:
                continue

            row += "\n" + continuation

        raw_cells = row.split("|")
        if raw_cells and raw_cells[0].strip() == "":
            raw_cells = raw_cells[1:]
        if raw_cells and raw_cells[-1].strip() == "":
            raw_cells = raw_cells[:-1]

        cells = [cell.strip() for cell in raw_cells]

        if len(cells) != 3:
            raise ValidationError(
                "PR mapping table: each row must have exactly three columns"
            )

        if all(
            re.fullmatch(r":?-{3,}:?", cell)
            for cell in cells
        ):
            if separator_seen:
                raise ValidationError(
                    "PR mapping table: duplicate separator row"
                )
            separator_seen = True
            index += 1
            continue

        issue_cell, status_cell, refs_cell = cells

        try:
            number = _normalise_issue_reference(
                issue_cell,
                repo,
            )
        except ValidationError as exc:
            raise ValidationError(
                f"PR mapping table: invalid Related Issue cell: {issue_cell}"
            ) from exc

        if number in result:
            raise ValidationError(
                f"PR mapping: duplicate row for Issue #{number}"
            )

        status = status_cell.upper()
        if status not in (
            "YES",
            "NO",
            "LEGACY_UNDECLARED",
        ):
            raise ValidationError(
                f"Issue #{number}: invalid mapping status {status}"
            )

        # A non-YES status cannot carry evidence. Report that status
        # violation even when the supplied paths are duplicates.
        try:
            row_refs = _parse_reference_lines(
                refs_cell,
                f"Issue #{number} mapping",
            )
        except ValidationError as exc:
            if (
                status in ("NO", "LEGACY_UNDECLARED")
                and "duplicate evidence references" in str(exc)
            ):
                raise ValidationError(
                    f"Issue #{number}: {status} requires N/A"
                ) from exc
            raise

        if status == "YES" and not row_refs:
            raise ValidationError(
                f"Issue #{number}: YES requires evidence references"
            )

        if status in ("NO", "LEGACY_UNDECLARED") and row_refs:
            raise ValidationError(
                f"Issue #{number}: {status} requires N/A"
            )

        result[number] = (status, row_refs)
        index += 1

    no_related_issues = _explicit_no_related_issue_declaration(body)

    if not result:
        if no_related_issues and separator_seen:
            return {}
        raise ValidationError(
            "PR mapping table has no Issue rows"
        )

    if no_related_issues:
        raise ValidationError(
            "PR mapping table: NONE cannot be combined with Issue rows"
        )

    return result


# ---------------------------------------------------------------------------
# Manifest parsing
# ---------------------------------------------------------------------------

MANIFEST_FIELDS = (
    "implementing_ai_session",
    "executed_prompt_snapshot_file",
    "executed_prompt_sha256",
    "executed_prompt_bytes",
    "executed_prompt_provenance",
    "session_reference_status",
    "session_evidence_ref",
)

ALLOWED_PROVENANCE = {
    "VERIFIED",
    "NOT_VERIFIED",
    "NOT_AVAILABLE",
}

ALLOWED_SESSION_STATUS = {
    "RECORDED",
    "NOT_AVAILABLE",
    "NOT_RECORDED",
}


def _yaml_scalar(value: str) -> Any:
    value = value.strip()

    if (
        len(value) >= 2
        and value[0] == value[-1]
        and value[0] in ("'", '"')
    ):
        return value[1:-1]

    if value in ("null", "Null", "NULL", "~"):
        return None

    if re.fullmatch(r"\d+", value):
        return int(value)

    return value


def parse_manifest_session_entries(
    manifest: str,
    manifest_path: str,
) -> list[dict]:
    lines = manifest.splitlines()

    if not any(
        re.match(r"^session_evidence\s*:", line)
        for line in lines
    ):
        # Legacy reader: all seven fields must be present together.
        legacy = {}

        for line in lines:
            match = re.match(
                r"^([a-z0-9_]+)\s*:\s*(.*?)\s*$",
                line,
            )
            if match and match.group(1) in MANIFEST_FIELDS:
                legacy[match.group(1)] = _yaml_scalar(
                    match.group(2)
                )

        if not legacy:
            raise ValidationError(
                f"{manifest_path}: no session_evidence entries or legacy fields"
            )

        missing = set(MANIFEST_FIELDS) - set(legacy)
        if missing:
            raise ValidationError(
                f"{manifest_path}: incomplete legacy manifest; missing "
                + ", ".join(sorted(missing))
            )

        entry = {
            "role": "LEGACY",
            "issue_refs": [],
            **legacy,
        }
        _validate_manifest_entry(
            entry,
            manifest_path,
            legacy=True,
        )
        return [entry]

    # New entries and top-level legacy aliases must never become two
    # independently mutable sources of truth.
    top_level_legacy = []
    for line in lines:
        if line.startswith("  ") or line.startswith("\t"):
            continue

        match = re.match(r"^([a-z0-9_]+)\s*:", line)
        if match and match.group(1) in MANIFEST_FIELDS:
            top_level_legacy.append(match.group(1))

    if top_level_legacy:
        raise ValidationError(
            f"{manifest_path}: top-level legacy fields conflict with "
            "session_evidence entries"
        )

    entries = []
    current = None
    in_issue_refs = False
    issue_refs_seen = False

    for line in lines:
        if re.match(r"^session_evidence\s*:", line):
            continue

        start = re.match(
            r"^\s{2}-\s+role\s*:\s*(.*?)\s*$",
            line,
        )
        if start:
            if current is not None:
                entries.append(current)

            current = {
                "role": _yaml_scalar(start.group(1)),
                "issue_refs": [],
            }
            in_issue_refs = False
            issue_refs_seen = False
            continue

        if current is None:
            continue

        # `issue_refs` is a declared field, not a generic scalar. Both legal
        # spellings must reach it: an empty inline list (`issue_refs: []`) and
        # a block list (`issue_refs:` followed by `- "#N"` items). The key is
        # pre-seeded on the entry, so the generic branch below used to report
        # a spurious "duplicate field" for `issue_refs: []`. `issue_refs_seen`
        # keeps duplicate declarations an error while making the empty list
        # legal.
        issue_decl = re.match(r"^\s{4}issue_refs\s*:(.*)$", line)
        if issue_decl:
            if issue_refs_seen:
                raise ValidationError(
                    f"{manifest_path}: duplicate field issue_refs"
                )
            issue_refs_seen = True
            remainder = issue_decl.group(1).strip()

            if remainder == "":
                in_issue_refs = True
                continue

            if re.fullmatch(r"\[\s*\]", remainder):
                in_issue_refs = False
                continue

            raise ValidationError(
                f"{manifest_path}: unsupported inline issue_refs value; "
                "declare issue_refs as a block list or as []"
            )

        issue_item = re.match(
            r"^\s{6,}-\s*(.*?)\s*$",
            line,
        )
        if issue_item and in_issue_refs:
            current["issue_refs"].append(
                _yaml_scalar(issue_item.group(1))
            )
            continue

        field = re.match(
            r"^\s{4}([a-z0-9_]+)\s*:\s*(.*?)\s*$",
            line,
        )
        if field:
            in_issue_refs = False
            key = field.group(1)

            if key in current:
                raise ValidationError(
                    f"{manifest_path}: duplicate field {key}"
                )

            current[key] = _yaml_scalar(field.group(2))

    if current is not None:
        entries.append(current)

    if not entries:
        raise ValidationError(
            f"{manifest_path}: session_evidence contains no entries"
        )

    for index, entry in enumerate(entries, start=1):
        _validate_manifest_entry(
            entry,
            f"{manifest_path} entry #{index}",
        )

    return entries


def _validate_manifest_entry(
    entry: dict,
    location: str,
    legacy: bool = False,
) -> None:
    required = ("role",) + MANIFEST_FIELDS

    for key in required:
        if key not in entry or entry[key] is None:
            raise ValidationError(
                f"{location}: missing required field {key}"
            )

    if (
        not isinstance(entry["role"], str)
        or not entry["role"].strip()
    ):
        raise ValidationError(
            f"{location}: invalid role"
        )

    refs = entry.get("issue_refs")
    if not isinstance(refs, list):
        raise ValidationError(
            f"{location}: issue_refs must be a list"
        )

    # OD-A3 permits an entry whose evidence is declared at PR scope
    # without attribution to any linked Issue.
    if len(refs) != len(set(refs)):
        raise ValidationError(
            f"{location}: duplicate issue_refs"
        )

    for ref in refs:
        if not isinstance(ref, str):
            raise ValidationError(
                f"{location}: invalid issue_refs value"
            )

    for field in MANIFEST_FIELDS:
        value = entry[field]

        if field == "executed_prompt_bytes":
            if (
                isinstance(value, bool)
                or not isinstance(value, int)
                or value < 0
            ):
                raise ValidationError(
                    f"{location}: executed_prompt_bytes must be "
                    "a nonnegative integer"
                )
            continue

        if not isinstance(value, str) or not value.strip():
            raise ValidationError(
                f"{location}: invalid {field}"
            )

        _check_single_value(
            value,
            f"{location}.{field}",
        )

    if entry["executed_prompt_provenance"] not in ALLOWED_PROVENANCE:
        raise ValidationError(
            f"{location}: invalid executed_prompt_provenance"
        )

    if entry["session_reference_status"] not in ALLOWED_SESSION_STATUS:
        raise ValidationError(
            f"{location}: invalid session_reference_status"
        )

    digest = entry["executed_prompt_sha256"]
    if not re.fullmatch(r"[0-9a-fA-F]{64}", digest):
        raise ValidationError(
            f"{location}: executed_prompt_sha256 must be "
            "64 hexadecimal characters"
        )


# ---------------------------------------------------------------------------
# Evidence document validation
# ---------------------------------------------------------------------------

def _parse_evidence_region(
    text: str,
    heading: str,
    path: str,
) -> None:
    heading_norm = _normalise_label(heading)

    lines = text.splitlines()
    start = None

    for index, line in enumerate(lines):
        match = re.fullmatch(
            r"#{1,6}\s+(.+?)\s*#*\s*",
            line.strip(),
        )
        if not match:
            continue

        found = _normalise_label(match.group(1))
        if found == heading_norm:
            start = index + 1
            break

    if start is None:
        raise ValidationError(
            f"{path}: missing required section {heading}"
        )

    section = []
    for line in lines[start:]:
        if re.fullmatch(r"#{1,6}\s+.*", line.strip()):
            break
        section.append(line)

    content = "\n".join(section).strip()

    if not content:
        raise ValidationError(
            f"{path}: empty section {heading}"
        )

    state_match = re.search(
        r"(?m)^\s*(NOT_AVAILABLE|NOT_RECORDED|REDACTED)\s*$",
        content,
    )

    if state_match:
        state = state_match.group(1)
        explanation = content[state_match.end():].strip()
        if not explanation:
            if state == "REDACTED":
                raise ValidationError(
                    f"{path}: REDACTED requires explanation of scope and reason"
                )
            raise ValidationError(
                f"{path}: {state} requires an explanation of what could "
                "not be obtained and why"
            )
        return

    # Actual recorded content is acceptable. A retrospective summary
    # alone cannot substitute for the input or output section.
    if re.search(
        r"(?i)^\s*(summary|摘要|事后摘要)\s*[:：]",
        content,
    ):
        raise ValidationError(
            f"{path}: summary cannot replace actual {heading}"
        )


def _validate_evidence_document(
    text: str,
    path: str,
) -> None:
    if not isinstance(text, str) or not text.strip():
        raise ValidationError(
            f"{path}: evidence document is empty"
        )

    role_present = bool(
        re.search(
            r"(?im)^#{1,6}\s*(session role|session role / use case|role)\b",
            text,
        )
    )
    if not role_present:
        raise ValidationError(
            f"{path}: missing Session role / use case"
        )

    _parse_evidence_region(
        text,
        "Actual AI input",
        path,
    )
    _parse_evidence_region(
        text,
        "AI-visible output",
        path,
    )


# ---------------------------------------------------------------------------
# Individual requirement checks
# ---------------------------------------------------------------------------

def check_01_pr_fields_and_issue_references(
    ctx: ValidationContext,
) -> list[int]:
    status = _parse_status(
        _extract_field(ctx.body, "AI-assisted work"),
        "PR",
    )
    refs = _parse_reference_lines(
        _extract_field(ctx.body, "Session evidence reference(s)"),
        "PR",
    )

    if status == "YES" and not refs:
        raise ValidationError(
            "PR: YES requires evidence references"
        )

    if status == "NO" and refs:
        raise ValidationError(
            "PR: NO requires N/A"
        )

    return parse_related_issues(
        ctx.body,
        ctx.repo,
    )


def check_02_pr_declaration_and_references(
    ctx: ValidationContext,
) -> tuple[str, list[str]]:
    status = _parse_status(
        _extract_field(ctx.body, "AI-assisted work"),
        "PR",
    )
    refs = _parse_reference_lines(
        _extract_field(ctx.body, "Session evidence reference(s)"),
        "PR",
    )

    # Policy for PR-level YES/NO lives in check_01, which runs first.
    # Duplicating it here made these branches unreachable and gave the
    # same condition two different messages.
    return status, refs


def check_03_issue_policy_declarations(
    ctx: ValidationContext,
    mapping: dict[int, tuple[str, list[str]]],
) -> None:
    is_new_pr = ctx.pr_created_at >= ctx.effective_at

    for number, issue in ctx.issues.items():
        row = mapping.get(number)
        if row is None:
            raise ValidationError(
                f"Issue #{number}: missing PR mapping row"
            )

        row_status, row_refs = row

        if is_new_pr:
            if not issue.temporal_check_complete:
                raise IncompleteValidationError(
                    f"Issue #{number}: PR #{ctx.pr_number} requires a "
                    "complete Issue body-edit history check"
                )

            if not isinstance(issue.reference_at, datetime):
                raise IncompleteValidationError(
                    f"Issue #{number}: PR #{ctx.pr_number} has no verified "
                    "cross-reference timestamp"
                )

            if (
                issue.temporal_check_source
                != "github_timeline_and_graphql_user_content_edits"
            ):
                raise IncompleteValidationError(
                    f"Issue #{number}: unsupported temporal evidence source"
                )

            if issue.post_reference_edit_at is not None:
                raise IncompleteValidationError(
                    f"Issue #{number}: Issue body was edited at or after "
                    "this PR's first cross-reference; declaration at "
                    "reference time cannot be established "
                    f"(PR=#{ctx.pr_number}, "
                    f"reference_at={issue.reference_at.isoformat()}, "
                    f"edited_at="
                    f"{issue.post_reference_edit_at.isoformat()}, "
                    f"source={issue.temporal_check_source})"
                )
        else:
            # Explicit pre-cutoff coverage: no historical timeline or
            # GraphQL body-edit evidence is requested. This is the #1641
            # retroactive-declaration exemption, not a missing check.
            # Current Issue content cannot establish what was declared at
            # the PR's first cross-reference. Preserve historical
            # LEGACY_UNDECLARED mappings even if the Issue was filled later.
            if (
                issue.temporal_check_source
                != "pre_cutoff_current_body_only"
            ):
                raise IncompleteValidationError(
                    f"Issue #{number}: unsupported pre-cutoff temporal "
                    "coverage source"
                )
            if (
                issue.temporal_check_complete
                or issue.reference_at is not None
                or issue.post_reference_edit_at is not None
            ):
                raise IncompleteValidationError(
                    f"Issue #{number}: inconsistent pre-cutoff temporal "
                    "coverage metadata"
                )

        declared = _parse_issue_declaration(
            issue.body,
            number,
        )

        if row_status == "LEGACY_UNDECLARED":
            if not issue.is_historical or row_refs:
                raise ValidationError(
                    f"Issue #{number}: LEGACY_UNDECLARED requires a "
                    "pre-policy Issue and N/A"
                )
            # #1641 contract: a historical Issue may acquire a declaration
            # after the PR was opened. Without historical edit evidence,
            # retain LEGACY_UNDECLARED; do not retroactively infer the
            # declaration at the PR's first cross-reference from today's body.
            continue

        if declared is None:
            if not issue.is_historical:
                raise ValidationError(
                    f"Issue #{number}: policy-effective Issue "
                    "has no declaration"
                )

            if row_status != "LEGACY_UNDECLARED" or row_refs:
                raise ValidationError(
                    f"Issue #{number}: undeclared historical Issue "
                    "must use LEGACY_UNDECLARED and N/A"
                )
            continue

        actual_status, actual_refs = declared

        if row_status != actual_status:
            raise ValidationError(
                f"Issue #{number}: PR mapping status differs "
                "from Issue declaration "
                f"(PR=#{ctx.pr_number}, "
                f"reference_at="
                f"{issue.reference_at.isoformat() if issue.reference_at else 'legacy'}, "
                f"source="
                f"{issue.temporal_check_source or 'legacy'})"
            )


def check_04_head_tree_evidence_paths(
    ctx: ValidationContext,
    paths: list[str],
) -> None:
    for path in paths:
        _validate_regular_file(
            path,
            ctx.tree_by_path,
            "PR/Issue evidence reference",
        )



def check_06_all_references_individually(
    ctx: ValidationContext,
    paths: list[str],
) -> None:
    """Reject duplicates within one declaration scope only."""
    seen = set()

    for path in paths:
        validate_canonical_evidence_path(
            path,
            "Evidence reference",
        )

        if path in seen:
            raise ValidationError(
                f"Duplicate evidence reference: {path}"
            )

        seen.add(path)

        _validate_regular_file(
            path,
            ctx.tree_by_path,
            "Evidence reference",
        )


def check_09_manifest_and_evidence_entries(
    ctx: ValidationContext,
    manifest_path: str,
    mapping: dict[int, tuple[str, list[str]]],
    pr_paths: list[str],
    changed_paths: set[str] | None = None,
) -> list[dict]:
    """Validate the manifest's session_evidence entries.

    ``changed_paths`` is the set of paths this pull request added or
    modified; ``None`` means it could not be determined. It scopes the two
    rules that ask "was this written by this pull request?": the legacy
    manifest migration requirement, and the requirement that an entry's
    ``issue_refs`` name only linked Issues. The latter also applies to an
    entry this pull request *cites*: an entry nobody touched and nobody
    cited was written by an earlier session and is not this author's to
    answer for -- a cumulative manifest would otherwise demand that every
    later pull request link every Issue any earlier session ever named.
    """
    manifest_item = _validate_regular_file(
        manifest_path,
        ctx.tree_by_path,
        "Work Item manifest",
    )

    # Resolve the manifest exclusively through the PR Head tree.
    # Pass the resulting blob SHA, not the commit SHA, to gh_blob_text.
    manifest_blob_sha = manifest_item["sha"]
    manifest_text = gh_blob_text(
        ctx.repo,
        manifest_blob_sha,
        manifest_path,
    )

    has_canonical_entries = any(
        re.match(r"^session_evidence\s*:", line)
        for line in manifest_text.splitlines()
    )
    is_legacy_manifest = not has_canonical_entries

    def changed_by_this_pr(path: str) -> bool:
        """Whether this pull request is the one that wrote ``path``.

        An undetermined changed-path set means nothing is known to be an
        earlier session's file, so every path counts as this pull
        request's: not knowing must never widen an exemption.
        """
        return changed_paths is None or path in changed_paths

    if is_legacy_manifest and changed_by_this_pr(manifest_path):
        raise ValidationError(
            f"{manifest_path}: updated manifest must use the canonical "
            "session_evidence entries"
        )

    entries = parse_manifest_session_entries(
        manifest_text,
        manifest_path,
    )

    linked_numbers = set(ctx.issues)
    entry_paths = set()

    # Preserve each Issue row's independently parsed reference list.
    # There is deliberately no fallback to PR-level references.
    issue_paths_by_number = {
        number: list(row[1])
        for number, row in mapping.items()
    }

    # What this pull request cites: its PR-level references plus every
    # Issue row's references. Naming a path here is a claim on it, even
    # when the file itself is untouched.
    cited_paths = set(pr_paths)
    for row_paths in issue_paths_by_number.values():
        cited_paths.update(row_paths)

    entry_issue_numbers: dict[str, set[int]] = {}

    for index, entry in enumerate(entries, start=1):
        location = f"{manifest_path} entry #{index}"

        refs = entry["issue_refs"]
        numbers = set()

        evidence_path = validate_canonical_evidence_path(
            entry["session_evidence_ref"],
            location,
        )

        if evidence_path in entry_paths:
            raise ValidationError(
                f"{location}: duplicate session_evidence_ref "
                f"{evidence_path}"
            )

        entry_paths.add(evidence_path)
        entry_written_here = changed_by_this_pr(evidence_path)
        entry_cited_here = evidence_path in cited_paths

        for issue_ref in refs:
            number = _normalise_issue_reference(
                issue_ref,
                ctx.repo,
            )

            # An entry answers for its Issue links when this pull request
            # wrote it *or* cited it -- the union, because each half alone
            # leaves a hole. Write-only lets a pull request borrow another
            # session's evidence document by citing it at PR level while
            # linking none of the Issues that document is attributed to.
            # Cite-only lets a pull request rewrite a historical entry's
            # issue_refs to name an unlinked Issue without citing it. An
            # entry that is neither written nor cited belongs to an earlier
            # session; demanding every later pull request relink it would
            # grow the requirement by one Issue per session, forever.
            if number not in linked_numbers and (
                entry_written_here or entry_cited_here
            ):
                raise ValidationError(
                    f"{location}: issue_refs contains "
                    f"unlinked Issue #{number}"
                )

            numbers.add(number)

        entry_issue_numbers[evidence_path] = numbers

        evidence_item = _validate_regular_file(
            evidence_path,
            ctx.tree_by_path,
            location,
        )

        # Read evidence through the blob SHA resolved from the same
        # PR Head tree, never through a Contents API ref lookup.
        evidence_text = gh_blob_text(
            ctx.repo,
            evidence_item["sha"],
            evidence_path,
        )
        _validate_evidence_document(
            evidence_text,
            evidence_path,
        )

        # Which Issue this session's work belongs to (issue_refs) and
        # whether AI was used on that Issue (its own declaration) are
        # separate facts the specification keeps independent. A canonical
        # entry may therefore name a row that is YES or LEGACY_UNDECLARED:
        # the latter means no declaration exists because the Issue
        # predates the policy, not that no AI was used. Attribution is
        # granted by the explicit allow-list below, never by a status that
        # merely fails to be NO: a new status must be added here
        # deliberately before it gains the right to be attributed.
        if not is_legacy_manifest:
            for number in numbers:
                # An unchanged entry may name an Issue this pull request
                # does not link (the scoped relaxation above), and such a
                # number has no mapping row to judge. The NO rule below
                # still applies to every Issue this pull request does link:
                # it forbids attributing evidence to an Issue that
                # declares no AI involvement, whoever wrote the entry.
                if number not in mapping:
                    continue

                row_status, row_paths = mapping[number]

                if row_status not in ("YES", "LEGACY_UNDECLARED"):
                    raise ValidationError(
                        f"{location}: issue_refs Issue #{number} maps to "
                        f"{row_status}; evidence may be attributed only to "
                        "an Issue that declares YES or to a pre-policy Issue "
                        "with no declaration"
                    )

                # A LEGACY_UNDECLARED row carries N/A by construction, so
                # only a YES row can list and corroborate the path.
                if (
                    row_status == "YES"
                    and evidence_path not in set(row_paths)
                ):
                    raise ValidationError(
                        f"Issue #{number} path '{evidence_path}': "
                        "manifest entry is not listed in the Issue mapping"
                    )

    # OD-A2 two-way consistency applies to canonical entries. An unchanged
    # legacy manifest is exempt from Issue attribution, but not from its
    # field, file, evidence, prompt-hash, or byte-count validation.
    if not is_legacy_manifest:
        for number, (status, _) in mapping.items():
            row_paths = issue_paths_by_number[number]

            for path in row_paths:
                matches = [
                    entry
                    for entry in entries
                    if entry["session_evidence_ref"] == path
                ]

                if not matches:
                    raise ValidationError(
                        f"Issue #{number} path '{path}': "
                        "mapping has no matching manifest entry issue_refs"
                    )

                if not any(
                    _normalise_issue_reference(ref, ctx.repo) == number
                    for entry in matches
                    for ref in entry["issue_refs"]
                ):
                    raise ValidationError(
                        f"Issue #{number} path '{path}': "
                        "mapping has no matching manifest entry issue_refs"
                    )

    # OD-A3: PR-level references are a separate scope. They may refer
    # to the same path as an Issue row without constituting a duplicate.
    # A PR-only entry may have empty issue_refs.
    for path in pr_paths:
        if path not in entry_paths:
            raise ValidationError(
                f"path '{path}': PR evidence reference has no matching "
                "manifest Session Evidence entry"
            )

    # Every Issue YES mapping must be represented in the manifest for
    # canonical entries. Legacy manifests retain their attribution waiver.
    if not is_legacy_manifest:
        for number, (status, _) in mapping.items():
            if status == "YES" and not issue_paths_by_number[number]:
                raise ValidationError(
                    f"Issue #{number}: YES has no Session Evidence entries"
                )

    return entries


def check_11_prompt_snapshot_hashes(
    ctx: ValidationContext,
    entries: list[dict],
) -> None:
    for index, entry in enumerate(entries, start=1):
        path = validate_canonical_evidence_path(
            entry["executed_prompt_snapshot_file"],
            f"entry #{index} prompt snapshot",
        )

        item = ctx.tree_by_path.get(path)
        if item is None:
            # Prompt snapshots that are not available are governed by
            # provenance/status; a claimed usable digest cannot be verified.
            if (
                entry["executed_prompt_provenance"] == "VERIFIED"
                or entry["session_reference_status"] == "RECORDED"
            ):
                raise ValidationError(
                    f"path '{path}': verified prompt snapshot is missing"
                )
            continue

        _validate_regular_file(
            path,
            ctx.tree_by_path,
            f"entry #{index} prompt snapshot",
        )

        # Hash the original blob bytes, not decoded/re-encoded text.
        raw = gh_blob_bytes(
            ctx.repo,
            item["sha"],
            path,
        )
        actual_hash = hashlib.sha256(raw).hexdigest()
        expected_hash = entry["executed_prompt_sha256"].lower()

        if actual_hash != expected_hash:
            raise ValidationError(
                f"path '{path}': executed_prompt_sha256 mismatch "
                f"in manifest entry #{index}"
            )

        if len(raw) != entry["executed_prompt_bytes"]:
            raise ValidationError(
                f"path '{path}': executed_prompt_bytes mismatch "
                f"in manifest entry #{index}"
            )


def check_12_blob_pin_integrity(
    ctx: ValidationContext,
    manifest_path: str,
) -> None:
    """Verify every declared blob pin against committed bytes.

    The candidate tree is always ctx.head_sha's tree. Historical source
    pins are limited to d_source_blobs entries with a sibling
    d_source_commit. A branch declaration alone is not an exemption:
    resolving an unpinned mutable branch would make the result unstable.
    The exact source commit must be retrievable through the GitHub API,
    and its complete recursive tree must be available.

    Tree SHA and recomputed Git blob SHA are both checked. The former
    establishes the path-to-object binding in the selected commit tree;
    the latter establishes that the returned original bytes really are
    that Git object. SHA-256 pins are additionally checked against bytes.
    """
    manifest_item = _validate_regular_file(
        manifest_path,
        ctx.tree_by_path,
        "Work Item manifest blob-pin validation",
    )
    manifest_text = gh_blob_text(
        ctx.repo,
        manifest_item["sha"],
        manifest_path,
    )

    def read_blob(blob_sha: str, path: str) -> bytes:
        return gh_blob_bytes(ctx.repo, blob_sha, path)

    def resolve_source_tree(commit_sha: str) -> dict[str, dict]:
        if not isinstance(commit_sha, str) or not re.fullmatch(
            r"[0-9a-fA-F]{40,64}", commit_sha
        ):
            raise ValidationError(
                f"historical blob source has invalid commit SHA: "
                f"{commit_sha!r}"
            )

        response = gh_api(
            f"/repos/{ctx.repo}/commits/{commit_sha}"
        )
        if not isinstance(response, dict):
            raise ValidationError(
                f"historical blob source commit is unavailable: {commit_sha}"
            )

        resolved_sha = response.get("sha")
        if (
            not isinstance(resolved_sha, str)
            or resolved_sha.lower() != commit_sha.lower()
        ):
            raise ValidationError(
                f"historical blob source commit did not resolve exactly: "
                f"{commit_sha}"
            )

        # gh_tree rejects truncated trees. Indexing also rejects duplicate
        # paths, so a partial or ambiguous source cannot grant an exemption.
        return _tree_index(gh_tree(ctx.repo, commit_sha))

    try:
        verify_blob_pins(
            manifest_text,
            ctx.tree_by_path,
            read_blob,
            source_tree_resolver=resolve_source_tree,
        )
    except BlobPinError as exc:
        raise ValidationError(
            f"{manifest_path}: blob-pin integrity: {exc}"
        ) from exc


# ---------------------------------------------------------------------------
# Context loading and orchestration
# ---------------------------------------------------------------------------

def _manifest_path_from_pr(body: str) -> str | None:
    """Resolve the declared Work Item manifest path; None means NONE.

    A declared Work Item ID field wins over every other AID-YYYY-NNN in
    the body: prose that mentions another work item above the declaration
    would otherwise validate the wrong manifest. That is the #1042 defect
    this field exists to fix.

    An absent field falls back to the first AID-YYYY-NNN in the body
    instead of failing, because absence is still the common shape: 15 of
    30 sampled merged pull requests carry no Work Item ID field, and every
    one of them declares AI-assisted work. Making the field mandatory
    would therefore be a retroactive requirement -- a policy change, not a
    bug fix -- and #1042's repair point 2 only asks how "no work item" is
    expressed, which is the NONE literal below. So absence is announced on
    stdout and resolved, not refused: a repository-wide notice can be
    tightened into a hard requirement later, as its own change, once those
    bodies are corrected.
    """
    value = _extract_field(body, "Work Item ID")

    if value is not None and value.strip():
        identifier = value.strip().upper()

        if identifier == "NONE":
            # A pull request with no work item is legitimate -- a register
            # correction opens none -- but only when it declares no
            # AI-assisted work: a YES declaration owes a canonical
            # session_evidence entry, and the manifest is where that entry
            # is validated. check_01 has already enforced that NO carries
            # N/A references.
            if _parse_status(
                _extract_field(body, "AI-assisted work"),
                "PR",
            ) != "NO":
                raise ValidationError(
                    "PR description: Work Item ID NONE is only valid when "
                    "AI-assisted work is NO with N/A references; a pull "
                    "request that declares AI-assisted work YES must name a "
                    "work item, because its session evidence entry is "
                    "validated against that work item's manifest"
                )
            return None

        # Anything else in the field is a declaration that binds nothing,
        # so it is refused rather than silently ignored: a typo here used
        # to fall through to a prose mention and validate another work item.
        if not re.fullmatch(r"AID-\d{4}-\d{3}", identifier):
            raise ValidationError(
                f"PR description: Work Item ID {value.strip()!r} is neither "
                "AID-YYYY-NNN nor NONE"
            )

        return (
            "14-ai-development/work-items/"
            + identifier
            + "/manifest.yaml"
        )

    # Field absent (or present but empty): the pre-field shape. Search the
    # whole body with the resolver's original pattern, which is
    # case-sensitive on purpose -- the fallback reproduces the old
    # behaviour exactly rather than widening what prose may bind.
    match = re.search(r"\bAID-\d{4}-\d{3}\b", body)

    if match is None:
        raise ValidationError(
            "PR description: missing Work Item ID field and no AID-YYYY-NNN "
            "identifier anywhere in the body (use NONE when the pull request "
            "has no work item)"
        )

    identifier = match.group(0).upper()

    # Announced, not refused: the run continues against the identifier the
    # prose supplied, so an old body keeps validating while the missing
    # declaration stays visible in the job log.
    print(
        "::notice::PR description: missing Work Item ID field; using "
        f"{identifier} found in the body. Add '- Work Item ID: {identifier}' "
        "to declare it explicitly."
    )

    return (
        "14-ai-development/work-items/"
        + identifier
        + "/manifest.yaml"
    )


def _changed_paths_for_manifest(
    ctx: ValidationContext,
    manifest_path: str,
) -> set[str] | None:
    is_merge_group = (
        os.environ.get("GITHUB_EVENT_NAME") == "merge_group"
    )

    if is_merge_group:
        base = ctx.pr.get("base") or {}
        base_sha = base.get("sha") if isinstance(base, dict) else None

        if not isinstance(base_sha, str) or not re.fullmatch(
            r"[0-9a-fA-F]{40,64}", base_sha
        ):
            raise IncompleteValidationError(
                f"unable to determine changed paths for {manifest_path}: "
                "PR Base SHA is missing or invalid"
            )

        try:
            return gh_compare_paths(
                ctx.repo,
                base_sha,
                ctx.head_sha,
            )
        except IncompleteValidationError:
            raise
        except ValidationError as exc:
            message = str(exc)
            raise IncompleteValidationError(
                f"unable to determine changed paths for {manifest_path}: "
                f"{message}"
            ) from exc
        except Exception as exc:
            raise IncompleteValidationError(
                f"unable to determine changed paths for {manifest_path}: "
                f"{type(exc).__name__}: {exc}"
            ) from exc

    try:
        return gh_pr_files_paths(
            ctx.repo,
            ctx.pr_number,
        )
    except IncompleteValidationError:
        raise
    except ValidationError as exc:
        message = str(exc)
        raise ValidationError(
            f"unable to determine changed paths for {manifest_path}: "
            f"{message}"
        ) from exc
    except Exception as exc:
        raise ValidationError(
            f"unable to determine changed paths for {manifest_path}: "
            f"{type(exc).__name__}: {exc}"
        ) from exc
def _check_manifest_entries(
    ctx: ValidationContext,
    manifest_path: str,
    mapping: dict,
    pr_paths: list[str],
) -> None:
    """Run checks 09 and 11, scoping the entry rules to this PR's changes."""
    changed_paths = _changed_paths_for_manifest(ctx, manifest_path)
    # An unknown base means "everything changed", so no legacy exemption
    # is granted, the canonical structure is required, and every manifest
    # entry counts as this pull request's to answer for. Passing the set
    # whole -- not just {manifest_path} -- is what lets check_09 tell an
    # entry this pull request wrote from one an earlier session wrote.
    entries = check_09_manifest_and_evidence_entries(
        ctx,
        manifest_path,
        mapping,
        pr_paths,
        changed_paths,
    )
    check_11_prompt_snapshot_hashes(ctx, entries)
    check_12_blob_pin_integrity(ctx, manifest_path)


_PULL_REQUEST_QUERY = """
query PullRequestRecord($owner: String!, $name: String!, $number: Int!) {
  repository(owner: $owner, name: $name) {
    pullRequest(number: $number) {
      number
      body
      createdAt
      state
      headRefOid
      baseRefOid
    }
  }
}
"""


def _pull_request_record_graphql(
    repo: str,
    pr_number: int,
) -> dict:
    """Read the pull-request record over GraphQL, spending a separate quota."""
    if "/" not in repo:
        raise IncompleteValidationError(
            f"Invalid repository name for GraphQL lookup: {repo!r}"
        )

    owner, name = repo.split("/", 1)
    if not owner or not name:
        raise IncompleteValidationError(
            f"Invalid repository name for GraphQL lookup: {repo!r}"
        )

    data = gh_graphql(
        _PULL_REQUEST_QUERY,
        {
            "owner": owner,
            "name": name,
            "number": pr_number,
        },
    )

    repository = data.get("repository")
    node = (
        repository.get("pullRequest")
        if isinstance(repository, dict)
        else None
    )
    if not isinstance(node, dict):
        raise IncompleteValidationError(
            f"PR #{pr_number}: GraphQL lookup returned no Pull Request"
        )

    if node.get("number") != pr_number:
        raise IncompleteValidationError(
            f"PR #{pr_number}: GraphQL returned a mismatched Pull Request"
        )

    head_sha = node.get("headRefOid")
    base_sha = node.get("baseRefOid")
    if not isinstance(head_sha, str) or not head_sha:
        raise IncompleteValidationError(
            f"PR #{pr_number}: GraphQL headRefOid is missing"
        )
    if not isinstance(base_sha, str) or not base_sha:
        raise IncompleteValidationError(
            f"PR #{pr_number}: GraphQL baseRefOid is missing"
        )

    state = node.get("state")
    return {
        "number": pr_number,
        "body": node.get("body") or "",
        "created_at": node.get("createdAt"),
        "state": state.lower() if isinstance(state, str) else state,
        "head": {"sha": head_sha},
        "base": {"sha": base_sha},
    }


def gh_pull_request(repo: str, pr_number: int) -> dict:
    """Read the pull request from REST, degrading to GraphQL on quota errors."""
    try:
        return gh_api(f"/repos/{repo}/pulls/{pr_number}")
    except IncompleteValidationError as rest_error:
        print(
            f"NOTICE PR #{pr_number}: REST pull request read incomplete; "
            f"degrading to GraphQL: {rest_error}"
        )

    record = _pull_request_record_graphql(repo, pr_number)
    print(
        f"NOTICE PR #{pr_number}: "
        "SESSION-EVIDENCE SOURCE: GraphQL pullRequest"
    )
    return record


def _load_context(
    body_override: str | None = None,
    candidate_sha: str | None = None,
    expected_pr_head_sha: str | None = None,
) -> ValidationContext:
    repo = os.environ.get(
        "GITHUB_REPOSITORY",
        "",
    ).strip()
    number_text = os.environ.get(
        "PR_NUMBER",
        "",
    ).strip()
    effective_text = os.environ.get(
        "AI_SESSION_EVIDENCE_EFFECTIVE_AT_UTC",
        "",
    )

    if not repo or not re.fullmatch(r"[^/]+/[^/]+", repo):
        raise IncompleteValidationError(
            "GITHUB_REPOSITORY is missing or invalid"
        )

    if not number_text.isdigit() or int(number_text) <= 0:
        raise IncompleteValidationError(
            "PR_NUMBER is missing or invalid"
        )

    effective_at = parse_utc_timestamp(effective_text)
    pr_number = int(number_text)

    try:
        pr = gh_pull_request(repo, pr_number)
    except IncompleteValidationError:
        raise
    except Exception as exc:
        raise IncompleteValidationError(
            f"PR #{pr_number}: cannot read Pull Request: {exc}"
        ) from exc

    if not isinstance(pr, dict) or pr.get("number") != pr_number:
        raise IncompleteValidationError(
            f"PR #{pr_number}: GitHub returned an invalid or mismatched Pull Request"
        )

    pr_created_at = _parse_api_timestamp(
        pr.get("created_at"),
        f"PR #{pr_number}",
    )

    if body_override is None:
        body = pr.get("body") or ""
    else:
        if not isinstance(body_override, str):
            raise IncompleteValidationError(
                f"PR #{pr_number}: body_override is not text"
            )
        body = body_override

    # All downstream consumers, including _manifest_path_from_pr(ctx.body)
    # and check_01, must see the exact queue-member body.
    pr["body"] = body

    head = pr.get("head") or {}
    head_sha = head.get("sha") if isinstance(head, dict) else None

    if not isinstance(head_sha, str) or not re.fullmatch(
        r"[0-9a-fA-F]{40,64}",
        head_sha,
    ):
        raise IncompleteValidationError(
            f"PR #{pr_number}: PR Head SHA is missing or invalid"
        )
    head_sha = head_sha.lower()

    if expected_pr_head_sha is not None:
        if not isinstance(expected_pr_head_sha, str) or not re.fullmatch(
            r"[0-9a-fA-F]{40,64}",
            expected_pr_head_sha,
        ):
            raise IncompleteValidationError(
                f"PR #{pr_number}: queue head SHA is missing or invalid"
            )
        if head_sha != expected_pr_head_sha.lower():
            raise IncompleteValidationError(
                "QUEUE_MEMBERSHIP_INCOMPLETE: PR API head SHA does not match "
                f"queue headRefOid for PR #{pr_number}"
            )

    if candidate_sha is not None:
        if not isinstance(candidate_sha, str) or not re.fullmatch(
            r"[0-9a-fA-F]{40,64}",
            candidate_sha,
        ):
            raise IncompleteValidationError(
                "GIT_GRAPH_INCOMPLETE: candidate_sha is missing or invalid"
            )
        tree_sha = candidate_sha.lower()
    else:
        tree_sha = head_sha

    try:
        tree = gh_tree(repo, tree_sha)
    except IncompleteValidationError:
        raise
    except Exception as exc:
        raise IncompleteValidationError(
            f"Cannot read Git tree {tree_sha}: {exc}"
        ) from exc

    tree_index = _tree_index(tree)

    numbers = parse_related_issues(body, repo)
    issues = {}

    is_new_pr = pr_created_at >= effective_at

    for number in numbers:
        try:
            issue = gh_api(f"/repos/{repo}/issues/{number}")
        except IncompleteValidationError:
            raise
        except Exception as exc:
            raise IncompleteValidationError(
                f"Issue #{number}: cannot read Issue: {exc}"
            ) from exc

        if not isinstance(issue, dict):
            raise IncompleteValidationError(
                f"Issue #{number}: GitHub returned an invalid response"
            )

        if issue.get("pull_request"):
            raise ValidationError(
                f"Issue #{number}: reference does not resolve to an Issue"
            )

        created_at = _parse_api_timestamp(
            issue.get("created_at"),
            f"Issue #{number}",
        )

        reference_at = None
        post_reference_edit_at = None
        temporal_check_complete = False

        # Pre-cutoff coverage is explicitly current-body-only. Do not
        # request historical timeline or GraphQL edit evidence: #1641
        # intentionally exempts historical Issues from retroactive
        # declaration validation.
        temporal_check_source = "pre_cutoff_current_body_only"

        if is_new_pr:
            (
                reference_at,
                post_reference_edit_at,
            ) = _load_issue_temporal_metadata(
                repo,
                number,
                pr_number,
            )

            temporal_check_complete = True
            temporal_check_source = (
                "github_timeline_and_graphql_user_content_edits"
            )

        body_value = issue.get("body")
        if body_value is None:
            body_value = ""
        elif not isinstance(body_value, str):
            raise IncompleteValidationError(
                f"Issue #{number}: Issue body is not text"
            )

        issues[number] = IssueRecord(
            number=number,
            url=issue.get(
                "html_url",
                _canonical_issue_url(number, repo),
            ),
            created_at=created_at,
            body=body_value,
            is_historical=created_at < effective_at,
            reference_at=reference_at,
            post_reference_edit_at=post_reference_edit_at,
            temporal_check_complete=temporal_check_complete,
            temporal_check_source=temporal_check_source,
        )

    return ValidationContext(
        repo=repo,
        pr_number=pr_number,
        pr=pr,
        body=body,
        head_sha=tree_sha,
        tree=tree,
        tree_by_path=tree_index,
        effective_at=effective_at,
        issues=issues,
        pr_created_at=pr_created_at,
    )

def _validate_member_body_digest(
    member: dict,
    number: int,
    body: str,
) -> None:
    expected_body_sha256 = member.get("body_sha256")

    if (
        not isinstance(expected_body_sha256, str)
        or re.fullmatch(r"[0-9a-f]{64}", expected_body_sha256) is None
    ):
        raise IncompleteValidationError(
            "QUEUE_MEMBERSHIP_INCOMPLETE: "
            f"PR #{number} is missing a valid body_sha256"
        )

    actual_body_sha256 = hashlib.sha256(
        body.encode("utf-8")
    ).hexdigest()

    if expected_body_sha256 != actual_body_sha256:
        raise IncompleteValidationError(
            "QUEUE_MEMBERSHIP_INCOMPLETE: "
            f"PR #{number} body does not match the resolved body digest"
        )


def _load_merge_group_contexts() -> tuple[list[ValidationContext], str, str]:
    path = os.environ.get("MERGE_GROUP_MEMBERS_JSON", "").strip()
    if not path:
        raise IncompleteValidationError(
            "QUEUE_MEMBERSHIP_INCOMPLETE: MERGE_GROUP_MEMBERS_JSON is missing"
        )

    try:
        with open(path, "r", encoding="utf-8") as stream:
            document = json.load(stream)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise IncompleteValidationError(
            f"QUEUE_MEMBERSHIP_INCOMPLETE: cannot read member JSON: {exc}"
        ) from exc

    if not isinstance(document, dict):
        raise IncompleteValidationError(
            "QUEUE_MEMBERSHIP_INCOMPLETE: member JSON root is not an object"
        )

    base_sha = document.get("base_sha")
    candidate_sha = document.get("candidate_sha")
    members = document.get("members")

    if not isinstance(base_sha, str) or not re.fullmatch(
        r"[0-9a-fA-F]{40,64}", base_sha
    ):
        raise IncompleteValidationError(
            "GIT_GRAPH_INCOMPLETE: member JSON base_sha is missing or invalid"
        )
    if not isinstance(candidate_sha, str) or not re.fullmatch(
        r"[0-9a-fA-F]{40,64}", candidate_sha
    ):
        raise IncompleteValidationError(
            "GIT_GRAPH_INCOMPLETE: member JSON candidate_sha is missing or invalid"
        )
    if not isinstance(members, list) or not members:
        raise IncompleteValidationError(
            "QUEUE_MEMBERSHIP_INCOMPLETE: member JSON has no candidate prefix"
        )

    repository = document.get("repository")
    expected_repository = os.environ.get("GITHUB_REPOSITORY", "")
    if repository != expected_repository:
        raise IncompleteValidationError(
            "QUEUE_MEMBERSHIP_INCOMPLETE: member JSON repository does not "
            "match GITHUB_REPOSITORY"
        )

    base_ref = document.get("base_ref")
    if base_ref is not None:
        if not isinstance(base_ref, str) or not base_ref.strip():
            raise IncompleteValidationError(
                "QUEUE_MEMBERSHIP_INCOMPLETE: member JSON base_ref is invalid"
            )
        expected_base_ref = os.environ.get("MERGE_GROUP_BASE_REF", "")
        if expected_base_ref:
            match = re.fullmatch(r"refs/heads/(.+)", expected_base_ref)
            if not match or match.group(1) != base_ref:
                raise IncompleteValidationError(
                    "QUEUE_MEMBERSHIP_INCOMPLETE: member JSON base_ref does "
                    "not match merge_group.base_ref"
                )

    contexts = []
    seen_numbers = set()
    seen_positions = set()

    for member in members:
        if not isinstance(member, dict):
            raise IncompleteValidationError(
                "QUEUE_MEMBERSHIP_INCOMPLETE: member entry is not an object"
            )

        number = member.get("number")
        position = member.get("position")
        body = member.get("body")
        head_sha = member.get("head_sha")

        if (
            not isinstance(number, int)
            or isinstance(number, bool)
            or number <= 0
            or number in seen_numbers
        ):
            raise IncompleteValidationError(
                "QUEUE_MEMBERSHIP_INCOMPLETE: member PR number is invalid "
                "or duplicated"
            )
        if (
            not isinstance(position, int)
            or isinstance(position, bool)
            or position <= 0
            or position in seen_positions
        ):
            raise IncompleteValidationError(
                "QUEUE_MEMBERSHIP_INCOMPLETE: member position is invalid "
                "or duplicated"
            )
        if not isinstance(body, str):
            raise IncompleteValidationError(
                f"QUEUE_MEMBERSHIP_INCOMPLETE: PR #{number} body is missing"
            )
        if not isinstance(head_sha, str) or not re.fullmatch(
            r"[0-9a-fA-F]{40,64}", head_sha
        ):
            raise IncompleteValidationError(
                f"QUEUE_MEMBERSHIP_INCOMPLETE: PR #{number} head_sha is invalid"
            )

        seen_numbers.add(number)
        seen_positions.add(position)

        previous_number = os.environ.get("PR_NUMBER")
        previous_body = os.environ.get("PR_BODY")
        os.environ["PR_NUMBER"] = str(number)
        os.environ["PR_BODY"] = body

        try:
            ctx = _load_context(
                body_override=body,
                candidate_sha=candidate_sha,
                expected_pr_head_sha=head_sha,
            )
        finally:
            if previous_number is None:
                os.environ.pop("PR_NUMBER", None)
            else:
                os.environ["PR_NUMBER"] = previous_number

            if previous_body is None:
                os.environ.pop("PR_BODY", None)
            else:
                os.environ["PR_BODY"] = previous_body

        # Every member uses the same base for changed-path comparisons.
        # The candidate tree was loaded directly by _load_context above.
        _validate_member_body_digest(
            member=member,
            number=number,
            body=body,
        )

        if ctx.pr.get("state") != "open":
            raise IncompleteValidationError(
                f"QUEUE_MEMBERSHIP_INCOMPLETE: PR #{number} is no longer open"
            )

        if base_ref is not None:
            member_base = ctx.pr.get("base")
            member_base_ref = (
                member_base.get("ref")
                if isinstance(member_base, dict)
                else None
            )
            if member_base_ref != base_ref:
                raise ValidationError(
                    f"PR_BASE_MISMATCH: PR #{number} targets "
                    f"{member_base_ref!r}, candidate base is {base_ref!r}"
                )

        ctx.pr["base"] = {"sha": base_sha}
        contexts.append(ctx)

    if [item["position"] for item in members] != sorted(seen_positions):
        raise IncompleteValidationError(
            "QUEUE_MEMBERSHIP_INCOMPLETE: member JSON is not ordered by position"
        )

    return contexts, base_sha.lower(), candidate_sha.lower()

def _member_fingerprint(ctx: ValidationContext) -> dict:
    """Identify the exact member bytes and head this verdict was made on."""
    head = ctx.pr.get("head")
    head_sha = head.get("sha") if isinstance(head, dict) else None
    return {
        "number": ctx.pr_number,
        "head_sha": head_sha if isinstance(head_sha, str) else "unknown",
        "body_sha256": hashlib.sha256(ctx.body.encode("utf-8")).hexdigest(),
    }

def _run_merge_group_checks(
    contexts: list[ValidationContext],
) -> tuple[str, list[dict]]:
    results = []
    saw_violation = False
    saw_incomplete = False

    for ctx in contexts:
        record = _member_fingerprint(ctx)
        try:
            _run_checks(ctx)
            results.append(
                {
                    **record,
                    "status": "PRESENT",
                    "detail": "session evidence valid",
                }
            )
        except IncompleteValidationError as exc:
            saw_incomplete = True
            results.append(
                {
                    **record,
                    "status": "INCOMPLETE",
                    "detail": str(exc),
                }
            )
        except ValidationError as exc:
            saw_violation = True
            results.append(
                {
                    **record,
                    "status": "VIOLATION",
                    "detail": str(exc),
                }
            )
        except Exception as exc:
            saw_incomplete = True
            results.append(
                {
                    **record,
                    "status": "INCOMPLETE",
                    "detail": (
                        f"unexpected validation error: "
                        f"{type(exc).__name__}: {exc}"
                    ),
                }
            )

    # An incomplete member prevents a complete candidate verdict, even if
    # another member has already produced a confirmed violation.
    if saw_incomplete:
        return "AI-SESSION-EVIDENCE: INCOMPLETE", results
    if saw_violation:
        return "AI-SESSION-EVIDENCE: VIOLATION", results
    return "AI-SESSION-EVIDENCE: PRESENT", results


def _write_merge_group_summary(
    verdict: str,
    results: list[dict],
) -> None:
    if verdict not in {
        "AI-SESSION-EVIDENCE: PRESENT",
        "AI-SESSION-EVIDENCE: VIOLATION",
        "AI-SESSION-EVIDENCE: INCOMPLETE",
    }:
        raise ValueError(f"invalid merge-group verdict: {verdict!r}")

    lines = [verdict]
    for result in results:
        lines.append(
            f"PR #{result['number']}: {result['status']}: "
            f"head={result.get('head_sha', 'unknown')} "
            f"body_sha256={result.get('body_sha256', 'unknown')}: "
            f"{result['detail']}"
        )

    # Always emit the complete member detail to stdout.
    for line in lines:
        print(line)

    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if not path:
        return

    try:
        with open(path, "a", encoding="utf-8") as stream:
            for line in lines:
                stream.write(line + "\n")
    except OSError:
        # Do not swallow the failure: main() must return INCOMPLETE/2.
        raise


SUMMARY_SCOPE_NOTE = (
    "Scope: a PRESENT verdict proves only that the declared files exist in "
    "the head tree and that their bytes are unchanged; it does not prove "
    "that the evidence is authentic, complete, or produced by the model it "
    "claims."
)


def _write_summary(verdict: str) -> None:
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if not path:
        return

    try:
        with open(path, "a", encoding="utf-8") as stream:
            stream.write(verdict + "\n")
            # Only PRESENT needs the boundary spelled out; the workflow
            # greps for lines starting with the verdict prefix, so this
            # note deliberately does not.
            if verdict.startswith("AI-SESSION-EVIDENCE: PRESENT"):
                stream.write(SUMMARY_SCOPE_NOTE + "\n")
    except OSError as exc:
        print(
            f"MISSING: cannot write GITHUB_STEP_SUMMARY: {exc}"
        )


def _historical_not_applicable(
    ctx: ValidationContext,
) -> bool:
    if not ctx.issues:
        return False

    for issue in ctx.issues.values():
        if not issue.is_historical:
            return False

        if _parse_issue_declaration(
            issue.body,
            issue.number,
        ) is not None:
            return False

    return True


def _validate_reference_scopes(
    ctx: ValidationContext,
    pr_paths: list[str],
    mapping: dict[int, tuple[str, list[str]]],
) -> None:
    """Validate duplicates separately for PR scope and each Issue row.

    A path may legally occur once in the PR declaration and once in one
    or more Issue rows. Reuse across scopes is not a duplicate.
    """
    check_06_all_references_individually(
        ctx,
        pr_paths,
    )

    for _, row_paths in mapping.values():
        check_06_all_references_individually(
            ctx,
            row_paths,
        )


def _not_applicable_verdict(ctx: ValidationContext) -> str:
    number = min(ctx.issues)
    return (
        "AI-SESSION-EVIDENCE: NOT_APPLICABLE "
        f"(linked issue #{number} predates "
        f"{os.environ['AI_SESSION_EVIDENCE_EFFECTIVE_AT_UTC']})"
    )


def _run_checks(ctx: ValidationContext) -> str:
    # Issue #1026: check_01 enforces the PR-body declaration, so the
    # historical guard below used to be unreachable for a PR that
    # declares nothing. The guard must never run against an empty map,
    # because it would then return False and the gate would validate
    # nothing (the #1003 fail-open).
    #
    # Anti-fail-open precondition: the body declares Issues and
    # ctx.issues is empty, so the resolution dropped what the body
    # declared. #1076 deleted the previous check here because it
    # compared parse_related_issues(ctx.body) against ctx.issues and
    # both sides came from the identical pr["body"] string, making the
    # condition X != X. This one compares a fact the body carries
    # against a fact _load_context resolved, so it can fire. A field
    # that is absent or blank is left to check_01, which rejects it as
    # a declaration error rather than a resolution error.
    related_field = _extract_field(ctx.body, "Related issue(s)")

    if related_field and related_field.strip() and not ctx.issues and not _explicit_no_related_issue_declaration(ctx.body):
        raise ValidationError(
            "Internal error: declared Related issue(s) were not "
            "resolved before validation"
        )

    # The declaration is required unconditionally. The #1026 ceiling used
    # to exempt a PR opened before the effective time whose Issues were
    # all historical and whose body carried neither field -- silence read
    # as "no AI work". That is a fail-open hole: #1275, #1266 and #1220
    # passed while declaring nothing, so the requirement was opt-in by
    # omission. It is closed here rather than in _parse_status, which
    # already raises on a missing field; the hole was this early return.
    # A body that declares NO with N/A references still passes.

    related = check_01_pr_fields_and_issue_references(ctx)
    pr_status, pr_paths = check_02_pr_declaration_and_references(ctx)

    work_item_id = _extract_field(ctx.body, "Work Item ID")
    if (
        work_item_id is not None
        and work_item_id.strip().upper() == "NONE"
        and not related
    ):
        raise ValidationError(
            "Work Item ID NONE requires at least one related Issue"
        )

    mapping = parse_pr_issue_table(
        ctx.body,
        ctx.repo,
    )

    if set(mapping) != set(related):
        missing = sorted(set(related) - set(mapping))
        extra = sorted(set(mapping) - set(related))
        raise ValidationError(
            "PR mapping Issue set mismatch: "
            f"missing={missing}, extra={extra}"
        )

    check_03_issue_policy_declarations(
        ctx,
        mapping,
    )

    # Historical undeclared Issues are not evidence of NO. The PR's
    # declaration is checked independently and remains in its own scope.
    if _historical_not_applicable(ctx):
        if pr_status == "YES":
            check_04_head_tree_evidence_paths(
                ctx,
                pr_paths,
            )
            _validate_reference_scopes(
                ctx,
                pr_paths,
                mapping,
            )

            manifest_path = _manifest_path_from_pr(
                ctx.body
            )
            # pr_status is YES here, and NONE with AI-assisted work YES is
            # rejected by _manifest_path_from_pr, so a path always comes back.
            _check_manifest_entries(
                ctx,
                manifest_path,
                mapping,
                pr_paths,
            )

        return _not_applicable_verdict(ctx)

    # File existence/type checks may operate over the concatenated
    # references because they do not impose cross-scope uniqueness.
    all_paths = list(pr_paths)
    for _, row_paths in mapping.values():
        all_paths.extend(row_paths)

    check_04_head_tree_evidence_paths(
        ctx,
        all_paths,
    )

    # Uniqueness is enforced independently in the PR declaration and
    # each Issue row, never across these separate declaration scopes.
    _validate_reference_scopes(
        ctx,
        pr_paths,
        mapping,
    )


    manifest_path = _manifest_path_from_pr(
        ctx.body
    )

    if manifest_path is None:
        # The PR declares AI-assisted work NO with N/A references, which
        # check_01 has already enforced, so there is no evidence reference
        # and no session_evidence entry to validate. Nothing to read.
        return (
            "AI-SESSION-EVIDENCE: PRESENT "
            "(no Work Item declared; manifest and session-evidence entry "
            "checks not applicable)"
        )

    _check_manifest_entries(
        ctx,
        manifest_path,
        mapping,
        pr_paths,
    )

    return "AI-SESSION-EVIDENCE: PRESENT"


def main(argv: list[str] | None = None) -> int:
    del argv

    _TREE_CACHE.clear()
    _BLOB_CACHE.clear()
    _BLOB_BYTES_CACHE.clear()

    if os.environ.get("GITHUB_EVENT_NAME") == "merge_group":
        try:
            contexts, _, _ = _load_merge_group_contexts()
            verdict, results = _run_merge_group_checks(contexts)

            try:
                _write_merge_group_summary(verdict, results)
            except OSError as exc:
                print(
                    "AI-SESSION-EVIDENCE: INCOMPLETE",
                    file=sys.stdout,
                )
                print(
                    f"INCOMPLETE: cannot write GITHUB_STEP_SUMMARY: {exc}",
                    file=sys.stderr,
                )
                return 2

            if verdict == "AI-SESSION-EVIDENCE: PRESENT":
                return 0
            if verdict == "AI-SESSION-EVIDENCE: VIOLATION":
                return 1
            return 2

        except IncompleteValidationError as exc:
            verdict = "AI-SESSION-EVIDENCE: INCOMPLETE"
            results = [
                {
                    "number": os.environ.get("PR_NUMBER", "unknown"),
                    "status": "INCOMPLETE",
                    "detail": str(exc),
                }
            ]
            try:
                _write_merge_group_summary(verdict, results)
            except OSError as summary_exc:
                print(
                    f"INCOMPLETE: cannot write GITHUB_STEP_SUMMARY: "
                    f"{summary_exc}",
                    file=sys.stderr,
                )
            return 2

        except ValidationError as exc:
            verdict = "AI-SESSION-EVIDENCE: VIOLATION"
            results = [
                {
                    "number": os.environ.get("PR_NUMBER", "unknown"),
                    "status": "VIOLATION",
                    "detail": str(exc),
                }
            ]
            try:
                _write_merge_group_summary(verdict, results)
            except OSError as summary_exc:
                print(
                    f"INCOMPLETE: cannot write GITHUB_STEP_SUMMARY: "
                    f"{summary_exc}",
                    file=sys.stderr,
                )
                return 2
            return 1

        except Exception as exc:
            verdict = "AI-SESSION-EVIDENCE: INCOMPLETE"
            results = [
                {
                    "number": os.environ.get("PR_NUMBER", "unknown"),
                    "status": "INCOMPLETE",
                    "detail": (
                        f"unexpected validation error: "
                        f"{type(exc).__name__}: {exc}"
                    ),
                }
            ]
            try:
                _write_merge_group_summary(verdict, results)
            except OSError as summary_exc:
                print(
                    f"INCOMPLETE: cannot write GITHUB_STEP_SUMMARY: "
                    f"{summary_exc}",
                    file=sys.stderr,
                )
            return 2

    # Single-PR path: preserve the established output and exit semantics.
    try:
        ctx = _load_context()
        verdict = _run_checks(ctx)
        print(verdict)
        _write_summary(verdict)
        return 0

    # IncompleteValidationError subclasses ValidationError, so it must be
    # caught first. Catching the base class here is what turned an exhausted
    # REST quota (HTTP 403 "rate limit exceeded") into a concrete MISSING
    # finding, sending authors to edit pull-request bodies that were correct.
    except IncompleteValidationError as exc:
        message = str(exc)
        print(f"INCOMPLETE: {message}")
        _write_summary("AI-SESSION-EVIDENCE: INCOMPLETE")
        return 2

    except ValidationError as exc:
        message = str(exc)
        print(f"MISSING: {message}")
        _write_summary("AI-SESSION-EVIDENCE: MISSING")
        return 1

    except Exception as exc:
        message = (
            f"unexpected validation error: "
            f"{type(exc).__name__}: {exc}"
        )
        print(f"INCOMPLETE: {message}")
        _write_summary("AI-SESSION-EVIDENCE: INCOMPLETE")
        return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
