#!/usr/bin/env python3
"""Verify actual execution of required PR check contexts on an exact head.

Verdicts:
    EXECUTED    all required contexts completed successfully
    ABSENT      a required context has no run after the freshness window
    STALE       GitHub reports mergeable_state=dirty
    FAILED      a latest completed run has a non-success conclusion
    MERGE_REF_STALE         refs/pull/N/merge does not witness the current head
    MERGE_REF_UNAVAILABLE   refs/pull/N/merge cannot be read
    INCOMPLETE  execution is not yet established or evidence is unavailable

Exit codes:
    0 EXECUTED
    1 ABSENT / STALE / FAILED / MERGE_REF_STALE / MERGE_REF_UNAVAILABLE
    2 INCOMPLETE

`--all-open` aggregates every listed pull request with those same codes; it
never reports a repository-level summary and exits 0 regardless of what it
found. The aggregate is the worst (highest) code over the listed pull requests,
and an unlistable open-pull-request listing is 2.

A required context is bound to the App that produces it. `--expected-app-id`
supplies that binding; `--require-app-id` loads it from the repository-controlled
config and fails closed (2) when the config is missing, malformed, or contradicted
by a caller-supplied value.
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
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

DEFAULT_REPO = "oahcom/AiMemoryBrainArchitecture"
DEFAULT_API = "https://api.github.com"
TIMEOUT_SECONDS = 20
API_TRANSPORT_ATTEMPTS = 3
API_TRANSPORT_RETRY_DELAY = 2.0
DEFAULT_MIN_AGE_SECONDS = 600
DOC_PATH = Path("14-ai-development/PR-GOVERNANCE-001.md")
# The trusted App binding lives in repository-controlled config, never in the
# input of the pull request being audited. `required_check_app_id` records the
# app id GitHub reports for every required status check in
# `GET /repos/{repo}/branches/main/protection` (measured 15368 for all entries
# on 2026-12-01; recorded in 14-ai-development/work-items/AID-2026-074).
APP_ID_CONFIG_PATH = Path("scripts/ci/config/main-required-contexts.json")
APP_ID_CONFIG_KEY = "required_check_app_id"
# INCOMPLETE reasons that can settle on their own with more time. Every other
# reason (api-error in particular) is a hard stop.
SETTLEABLE_INCOMPLETE_REASONS = {
    "not-yet-scheduled",
    "pending",
    "unknown-state",
}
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
# The merge ref is therefore not an audit target; it is a freshness witness. A
# merge ref whose second parent is not the current head means the platform
# could not build the test merge, which is exactly the state in which
# `pull_request` workflows are suppressed.
CHECK_RUNS_PAGE_LIMIT = 10


class IncompleteError(Exception):
    """Required evidence could not be established."""


class _ApiResponse:
    """Decoded API payload with the HTTP evidence needed by validators."""

    def __init__(self, payload: Any, status: int, excerpt: str):
        self.payload = payload
        self.status = status
        self.excerpt = excerpt


def _response_excerpt(value: Any) -> str:
    """Return a whitespace-collapsed response excerpt of at most 203 chars."""
    if isinstance(value, bytes):
        text = value.decode("utf-8", errors="replace")
    elif isinstance(value, str):
        text = value
    else:
        text = json.dumps(value, ensure_ascii=False, default=str)
    collapsed = " ".join(text.split())
    if len(collapsed) > 200:
        return collapsed[:200] + "..."
    return collapsed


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


def _api_get(path: str, token: str) -> Any:
    """GET a GitHub REST API endpoint and decode its JSON payload."""
    request = urllib.request.Request(
        f"{os.environ.get('GITHUB_API_URL', DEFAULT_API).rstrip('/')}/{path.lstrip('/')}",
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "required-context-execution-audit",
        },
    )

    # A truncated response is a transport fault, not a verdict: the open
    # pull-request listing is large enough that urllib occasionally raises
    # IncompleteRead part-way through the body. Retry a bounded number of times
    # before declaring the evidence unavailable.
    body = b""
    status = 200

    for attempt in range(API_TRANSPORT_ATTEMPTS):
        try:
            with urllib.request.urlopen(
                request, timeout=TIMEOUT_SECONDS
            ) as response:
                status = getattr(response, "status", 200)
                body = response.read()
            break
        except urllib.error.HTTPError as exc:
            excerpt = _response_excerpt(exc.read())
            raise IncompleteError(
                f"GitHub API request failed for {path}: "
                f"HTTP {exc.code}: {exc.reason}; body={excerpt!r}"
            ) from exc
        except urllib.error.URLError as exc:
            raise IncompleteError(
                f"GitHub API transport failed for {path}: {exc.reason}"
            ) from exc
        except (
            http.client.HTTPException,
            ConnectionError,
            TimeoutError,
            OSError,
        ) as exc:
            if attempt == API_TRANSPORT_ATTEMPTS - 1:
                raise IncompleteError(
                    f"GitHub API transport truncated for {path}: "
                    f"{type(exc).__name__}: {exc}; "
                    f"attempts={API_TRANSPORT_ATTEMPTS}"
                ) from exc

            time.sleep(API_TRANSPORT_RETRY_DELAY)

    excerpt = _response_excerpt(body)
    try:
        payload = json.loads(body.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise IncompleteError(
            f"GitHub API returned invalid JSON for {path}: "
            f"HTTP {status}; body={excerpt!r}"
        ) from exc

    return _ApiResponse(payload, status, excerpt)


def _api_get_object(path: str, token: str) -> dict[str, Any]:
    """GET a GitHub REST endpoint that must return a JSON object."""
    response = _api_get(path, token)
    payload = response.payload if isinstance(response, _ApiResponse) else response

    if not isinstance(payload, dict):
        status = response.status if isinstance(response, _ApiResponse) else "unknown"
        excerpt = (
            response.excerpt
            if isinstance(response, _ApiResponse)
            else _response_excerpt(payload)
        )
        raise IncompleteError(
            f"GitHub API returned a non-object payload for {path}: "
            f"HTTP {status}; body={excerpt!r}"
        )

    return payload


def _api_get_list(path: str, token: str) -> list[Any]:
    """GET a GitHub REST endpoint that must return a JSON array."""
    response = _api_get(path, token)
    payload = response.payload if isinstance(response, _ApiResponse) else response

    if not isinstance(payload, list):
        status = response.status if isinstance(response, _ApiResponse) else "unknown"
        excerpt = (
            response.excerpt
            if isinstance(response, _ApiResponse)
            else _response_excerpt(payload)
        )
        raise IncompleteError(
            f"GitHub API returned a non-list payload for {path}: "
            f"HTTP {status}; body={excerpt!r}"
        )

    return payload


def configured_app_id(root: Path | None = None) -> int:
    """Read the trusted required-check App id from controlled config.

    Fail-closed: a missing file, a missing key, or a value that is not a
    positive integer is an IncompleteError, never "do not check the App".
    """
    path = (
        root or Path(__file__).resolve().parents[2]
    ) / APP_ID_CONFIG_PATH

    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        raise IncompleteError(
            f"cannot read trusted App config {APP_ID_CONFIG_PATH}: "
            f"{type(exc).__name__}: {exc}"
        ) from exc

    value = (
        payload.get(APP_ID_CONFIG_KEY)
        if isinstance(payload, dict)
        else None
    )

    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise IncompleteError(
            f"{APP_ID_CONFIG_PATH} has no valid positive integer "
            f"{APP_ID_CONFIG_KEY!r}"
        )

    return value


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


def _head_age(
    repo: str,
    pr: int,
    sha: str,
    pr_data: dict[str, Any],
    token: str,
    api_get: Callable[[str, str], dict[str, Any]],
    now: datetime,
) -> tuple[float | None, str | None]:
    """Get head age from commit date, falling back to PR updated_at."""
    commit_date = None

    try:
        commit_data = api_get(
            f"repos/{repo}/commits/{sha}",
            token,
        )
        commit = commit_data.get("commit")
        if isinstance(commit, dict):
            committer = commit.get("committer")
            if isinstance(committer, dict):
                commit_date = _parse_timestamp(
                    committer.get("date")
                )
    except Exception:
        # A commit endpoint failure does not itself make the audit
        # incomplete if the PR updated_at fallback is available.
        commit_date = None

    if commit_date is not None:
        source = "commit.committer.date"
        timestamp = commit_date
    else:
        timestamp = _parse_timestamp(pr_data.get("updated_at"))
        source = "pull.updated_at"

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
) -> dict[str, Any]:
    return {
        "verdict": verdict,
        "head_sha": head_sha,
        "mergeable_state": mergeable_state,
        "merge_sha": merge_sha,
        "merge_ref_head_sha": merge_ref_head_sha,
        "merge_ref_fresh": merge_ref_fresh,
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
    api_get: Callable[[str, str], dict[str, Any]] | None = None,
    sleep: Callable[[float], None] | None = None,
    now: Callable[[], datetime] | None = None,
    expected_app_id: int | None = None,
) -> dict[str, Any]:
    """Evaluate one PR with injectable API, clock and sleep dependencies."""
    api_get = api_get or _api_get_object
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
    pr_data = None

    try:
        pr_path = f"repos/{repo}/pulls/{pr}"
        pr_data = api_get(pr_path, token)

        if not isinstance(pr_data.get("head"), dict):
            raise IncompleteError(
                "PR response has no valid head object"
            )

        head_sha = pr_data["head"].get("sha")
        mergeable_state = pr_data.get("mergeable_state")

        if not isinstance(head_sha, str) or not head_sha:
            raise IncompleteError("PR response has no head.sha")

        # Unknown is a lazy GitHub mergeability computation state,
        # never evidence of execution or staleness.
        while mergeable_state == "unknown" and retries_used < retries:
            sleep(retry_delay)
            retries_used += 1

            pr_data = api_get(pr_path, token)

            if not isinstance(pr_data.get("head"), dict):
                raise IncompleteError(
                    "PR response has no valid head object"
                )

            refreshed_sha = pr_data["head"].get("sha")

            if refreshed_sha != head_sha:
                raise IncompleteError(
                    "PR head changed while waiting for mergeability"
                )

            mergeable_state = pr_data.get("mergeable_state")

        if mergeable_state == "unknown":
            return _result(
                "INCOMPLETE",
                head_sha=head_sha,
                mergeable_state=mergeable_state,
                retries_used=retries_used,
                reason="unknown-state",
                error="mergeable_state remained unknown after retries",
            )

        if not isinstance(mergeable_state, str) or not mergeable_state:
            raise IncompleteError(
                "PR response has no valid mergeable_state"
            )

        # Dirty takes precedence over all run and freshness results.
        if mergeable_state == "dirty":
            return _result(
                "STALE",
                head_sha=head_sha,
                mergeable_state=mergeable_state,
                stale=list(contexts),
                retries_used=retries_used,
            )

        runs: list[Any] = []

        # Follow pagination: a full page means there may be another one, and
        # truncating at 100 silently hides the newest run of a context.
        for page in range(1, CHECK_RUNS_PAGE_LIMIT + 1):
            response = api_get(
                f"repos/{repo}/commits/{head_sha}/check-runs"
                f"?per_page=100&page={page}",
                token,
            )

            page_runs = response.get("check_runs")

            if not isinstance(page_runs, list):
                raise IncompleteError(
                    "check-runs response has no valid check_runs list"
                )

            runs.extend(page_runs)

            if len(page_runs) < 100:
                break

        latest_by_name: dict[str, dict[str, Any]] = {}

        for run in runs:
            if not isinstance(run, dict):
                raise IncompleteError(
                    "check_runs contains a non-object entry"
                )

            name = run.get("name")

            if not isinstance(name, str):
                raise IncompleteError(
                    "check run has no valid name"
                )

            # A required context is bound to the App that produces it. A
            # same-named run from another App is not evidence of execution.
            if expected_app_id is not None:
                app = run.get("app")

                if (
                    not isinstance(app, dict)
                    or app.get("id") != expected_app_id
                ):
                    continue

            started_at = run.get("started_at")

            if (
                started_at is not None
                and not isinstance(started_at, str)
            ):
                raise IncompleteError(
                    f"invalid started_at for check run {name!r}"
                )

            previous = latest_by_name.get(name)

            # Do not rely on API response ordering.
            if (
                previous is None
                or (started_at or "")
                > (previous.get("started_at") or "")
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
            started_at = run.get("started_at")
            run_id = run.get("id")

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
            age, age_source = _head_age(
                repo=repo,
                pr=pr,
                sha=head_sha,
                pr_data=pr_data,
                token=token,
                api_get=api_get,
                now=now(),
            )

            if age is None:
                return _result(
                    "INCOMPLETE",
                    head_sha=head_sha,
                    mergeable_state=mergeable_state,
                    missing=missing,
                    failed=failed,
                    pending=pending,
                    retries_used=retries_used,
                    checks=check_details,
                    reason="api-error",
                    error="cannot determine head age from commit date or PR updated_at",
                )

            if (
                age < min_age_seconds
                and mergeable_state in SCHEDULABLE_STATES
            ):
                return _result(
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
                )

            return _result(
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
            )

        if pending:
            return _result(
                "INCOMPLETE",
                head_sha=head_sha,
                mergeable_state=mergeable_state,
                pending=pending,
                retries_used=retries_used,
                checks=check_details,
                reason="pending",
            )

        if failed:
            return _result(
                "FAILED",
                head_sha=head_sha,
                mergeable_state=mergeable_state,
                failed=failed,
                retries_used=retries_used,
                checks=check_details,
            )

        return _result(
            "EXECUTED",
            head_sha=head_sha,
            mergeable_state=mergeable_state,
            retries_used=retries_used,
            checks=check_details,
        )

    except Exception as exc:
        return _result(
            "INCOMPLETE",
            head_sha=head_sha,
            mergeable_state=mergeable_state,
            retries_used=retries_used,
            reason="api-error",
            error=f"{type(exc).__name__}: {exc}",
        )


def merge_ref_freshness(
    pr: int,
    head_sha: str,
    repo: str = DEFAULT_REPO,
    token: str | None = None,
    api_get: Callable[[str, str], dict[str, Any]] | None = None,
) -> tuple[str | None, str | None, bool | None, str | None]:
    """Resolve `refs/pull/N/merge` and report whether it witnesses `head_sha`.

    Returns (merge_sha, merge_ref_head_sha, fresh, error). `fresh` is None when
    the merge ref could not be read at all.
    """
    api_get = api_get or _api_get_object

    try:
        ref = api_get(f"repos/{repo}/git/ref/pull/{pr}/merge", token)
    except Exception as exc:
        return None, None, None, f"merge ref unavailable: {exc}"

    obj = ref.get("object") if isinstance(ref, dict) else None

    if not isinstance(obj, dict) or not isinstance(obj.get("sha"), str):
        return None, None, None, "merge ref response has no object.sha"

    merge_sha = obj["sha"]

    try:
        commit = api_get(f"repos/{repo}/commits/{merge_sha}", token)
    except Exception as exc:
        return merge_sha, None, None, f"merge commit unreadable: {exc}"

    parents = commit.get("parents") if isinstance(commit, dict) else None

    if not isinstance(parents, list) or len(parents) < 2:
        return merge_sha, None, False, "merge commit has fewer than two parents"

    second = parents[1].get("sha") if isinstance(parents[1], dict) else None

    if not isinstance(second, str):
        return merge_sha, None, None, "merge commit has no readable second parent"

    return merge_sha, second, second == head_sha, None


def evaluate_pr(
    pr: int,
    repo: str = DEFAULT_REPO,
    token: str | None = None,
    require_test_merge: bool = False,
    expected_app_id: int | None = None,
    **kwargs: Any,
) -> dict[str, Any]:
    """`evaluate` plus the merge-ref freshness witness.

    A pull request whose merge ref is missing or whose second parent is not the
    current head cannot be audited as healthy: `pull_request` workflows are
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

    api_get = kwargs.get("api_get") or _api_get_object

    merge_sha, ref_head, fresh, error = merge_ref_freshness(
        pr=pr,
        head_sha=result["head_sha"],
        repo=repo,
        token=token,
        api_get=api_get,
    )

    result["merge_sha"] = merge_sha
    result["merge_ref_head_sha"] = ref_head
    result["merge_ref_fresh"] = fresh

    if fresh is True:
        return result

    if result["verdict"] != "EXECUTED":
        # Already blocking; the merge-ref witness is diagnosis, not the verdict.
        return result

    if fresh is None:
        result["verdict"] = "MERGE_REF_UNAVAILABLE"
        result["reason"] = "merge-ref-unavailable"
        result["error"] = error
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
    api_get: Callable[[str, str], dict[str, Any]] | None = None,
) -> list[int]:
    """List every open pull request number, following pagination."""
    api_get = api_get or _api_get_list

    numbers: list[int] = []

    for page in range(1, CHECK_RUNS_PAGE_LIMIT + 1):
        batch = api_get(
            f"repos/{repo}/pulls?state=open&per_page=100&page={page}",
            token,
        )

        if not isinstance(batch, list):
            raise IncompleteError(
                "open pull request listing is not a list"
            )

        for item in batch:
            if isinstance(item, dict) and isinstance(
                item.get("number"), int
            ):
                numbers.append(item["number"])

        if len(batch) < 100:
            break

    return numbers


def _aggregate(
    results: list[dict[str, Any]],
) -> tuple[int, bool]:
    """Worst exit code over the audited pull requests, and whether it can settle.

    The aggregate is the highest code, so a repository with one hard failure
    and one incomplete audit exits 2 (evidence is incomplete and something is
    failing) rather than 1.
    """
    worst = 0
    unsettled = False

    for result in results:
        worst = max(worst, EXIT_CODES[result["verdict"]])

        if (
            result["verdict"] == "INCOMPLETE"
            and result.get("reason") in SETTLEABLE_INCOMPLETE_REASONS
        ):
            unsettled = True

    return worst, unsettled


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
            "Also require refs/pull/N/merge to witness the current head "
            "(MERGE_REF_STALE / MERGE_REF_UNAVAILABLE otherwise)"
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
        help=(
            "Bind required contexts to the App id in "
            f"{APP_ID_CONFIG_PATH}; missing or malformed config, or a "
            "conflicting --expected-app-id, is INCOMPLETE (exit 2)"
        ),
    )
    parser.add_argument(
        "--all-open-wait-seconds",
        type=float,
        default=0.0,
        help=(
            "In --all-open, sleep this long once and re-audit when every "
            "remaining verdict is INCOMPLETE for a settleable reason "
            "(default: 0, no second pass)"
        ),
    )
    parser.add_argument("--repo", default=DEFAULT_REPO)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--retries", type=int, default=5)
    parser.add_argument("--retry-delay", type=float, default=5.0)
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
        or args.all_open_wait_seconds < 0
    ):
        parser.error(
            "--retries, --retry-delay, --min-age-seconds and "
            "--all-open-wait-seconds must be non-negative"
        )

    token = (
        os.environ.get("GITHUB_TOKEN")
        or os.environ.get("GH_TOKEN")
    )

    # The App binding is a controlled-config value, not caller input: a
    # conflicting --expected-app-id is refused rather than trusted, and an
    # unreadable config never degrades into "do not check the App".
    expected_app_id = args.expected_app_id

    if args.require_app_id:
        try:
            trusted_app_id = configured_app_id()
        except IncompleteError as exc:
            print(f"INCOMPLETE: {exc}", file=sys.stderr)
            return 2

        if (
            expected_app_id is not None
            and expected_app_id != trusted_app_id
        ):
            print(
                "INCOMPLETE: --expected-app-id "
                f"{expected_app_id} conflicts with the trusted config value "
                f"{trusted_app_id} in {APP_ID_CONFIG_PATH}",
                file=sys.stderr,
            )
            return 2

        expected_app_id = trusted_app_id

    options = dict(
        repo=args.repo,
        token=token,
        require_test_merge=args.require_test_merge,
        expected_app_id=expected_app_id,
        retries=args.retries,
        retry_delay=args.retry_delay,
        min_age_seconds=args.min_age_seconds,
    )

    if args.all_open:
        try:
            numbers = open_pull_requests(repo=args.repo, token=token)
        except Exception as exc:
            print(
                f"INCOMPLETE: cannot list open pull requests: {exc}",
                file=sys.stderr,
            )
            return 2

        # One re-audit at most: an INCOMPLETE that can settle gets a bounded
        # second chance, and still fails if it has not settled by then.
        passes = 2 if args.all_open_wait_seconds > 0 else 1
        results: list[dict[str, Any]] = []
        worst = 0
        unsettled = False

        for attempt in range(passes):
            results = []

            for number in numbers:
                result = evaluate_pr(pr=number, **options)
                results.append({"pr": number, **result})

                if not args.json:
                    print(
                        f"#{number} {result['verdict']} "
                        f"head={result['head_sha'] or 'UNAVAILABLE'} "
                        f"mergeable={result['mergeable_state'] or 'UNAVAILABLE'}"
                        f" reason={result.get('reason') or 'NONE'}"
                        + (
                            f" merge_ref_fresh={result['merge_ref_fresh']}"
                            if args.require_test_merge
                            else ""
                        )
                    )

            worst, unsettled = _aggregate(results)

            if worst == 0 or not unsettled or attempt == passes - 1:
                break

            print(
                "ALL-OPEN: every remaining verdict is a settleable "
                f"INCOMPLETE; re-auditing in {args.all_open_wait_seconds}s",
                file=sys.stderr,
            )
            time.sleep(args.all_open_wait_seconds)

        if args.json:
            print(json.dumps(results, ensure_ascii=False, indent=2))

        # Every listed pull request is audited and the worst result is the
        # exit code. Printing the worst result and returning 0 is what made
        # this audit pass while nothing had been audited.
        print(
            "ALL-OPEN SUMMARY: "
            f"pull_requests={len(results)} "
            f"worst_per_pull_request={worst} "
            f"verdict={'EXECUTED' if worst == 0 else 'NOT-EXECUTED'}",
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
