"""Declared-context and GraphQL payload parsers for required-context execution checks.

Split from scripts/ci/check_required_context_execution.py to keep each module
strictly below 1000 LOC while preserving full backward compatibility.
"""

from __future__ import annotations

import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

try:
    from .required_context_graphql_client import IncompleteError, PR_QUERY
except ImportError:
    from required_context_graphql_client import IncompleteError, PR_QUERY

DOC_PATH = Path("14-ai-development/PR-GOVERNANCE-001.md")
MARKER = "<!-- declared-check-contexts"
FENCE_RE = re.compile(r"^```")
CHECK_RUNS_PAGE_LIMIT = 10

# GraphQL `mergeable` is binary, so the REST `mergeable_state` values that the
# verdicts consume are derived from it. `unstable`/`behind`/`blocked` all mean
# "mergeable but not necessarily green", which is a schedulable state.
MERGEABLE_STATES = {
    "MERGEABLE": "clean",
    "CONFLICTING": "dirty",
    "UNKNOWN": "unknown",
}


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
    page_limit: int = CHECK_RUNS_PAGE_LIMIT,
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

        if followed > page_limit:
            raise IncompleteError(
                "check-run pagination exceeded "
                f"{page_limit} pages"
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
