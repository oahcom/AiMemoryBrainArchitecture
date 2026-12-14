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


try:
    from .required_context_graphql_client import (
        DEFAULT_GRAPHQL,
        DEFAULT_MAX_WAIT_SECONDS,
        DEFAULT_MAX_WORKERS,
        MAX_CONCURRENCY,
        OPEN_PRS_QUERY,
        PAGE_SIZE,
        PR_QUERY,
        RETRYABLE_STATUSES,
        TIMEOUT_SECONDS,
        TRANSIENT_EXCEPTIONS,
        TRANSIENT_STATUSES,
        GraphQLClient,
        IncompleteError,
        _as_float,
        _graphql_transport,
        _has_rate_limit_error,
        _header,
        _payload_message,
    )
    from .required_context_parsing import (
        CHECK_RUNS_PAGE_LIMIT,
        DOC_PATH,
        FENCE_RE,
        MARKER,
        MERGEABLE_STATES,
        _collect_runs,
        _contexts_page,
        _head_age,
        _head_sha,
        _merge_witness,
        _mergeable_state,
        _object,
        _page_info,
        _parse_timestamp,
        _pull_node,
        _pull_page,
        _repository,
        _result,
        _split_repo,
        declared_contexts,
        print_human,
    )
except ImportError:
    from required_context_graphql_client import (
        DEFAULT_GRAPHQL,
        DEFAULT_MAX_WAIT_SECONDS,
        DEFAULT_MAX_WORKERS,
        MAX_CONCURRENCY,
        OPEN_PRS_QUERY,
        PAGE_SIZE,
        PR_QUERY,
        RETRYABLE_STATUSES,
        TIMEOUT_SECONDS,
        TRANSIENT_EXCEPTIONS,
        TRANSIENT_STATUSES,
        GraphQLClient,
        IncompleteError,
        _as_float,
        _graphql_transport,
        _has_rate_limit_error,
        _header,
        _payload_message,
    )
    from required_context_parsing import (
        CHECK_RUNS_PAGE_LIMIT,
        DOC_PATH,
        FENCE_RE,
        MARKER,
        MERGEABLE_STATES,
        _collect_runs,
        _contexts_page,
        _head_age,
        _head_sha,
        _merge_witness,
        _mergeable_state,
        _object,
        _page_info,
        _parse_timestamp,
        _pull_node,
        _pull_page,
        _repository,
        _result,
        _split_repo,
        declared_contexts,
        print_human,
    )

DEFAULT_REPO = "oahcom/AiMemoryBrainArchitecture"
DEFAULT_MIN_AGE_SECONDS = 600
REQUIRED_CONTEXTS_CONFIG_PATH = Path(
    "scripts/ci/config/main-required-contexts.json"
)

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

OPEN_PR_PAGE_LIMIT = 50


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

        runs = _collect_runs(
            graphql, repo, pr, node, head_sha, page_limit=CHECK_RUNS_PAGE_LIMIT
        )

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

            if typename != "CheckRun":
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

            run_db_id = run.get("databaseId")
            if run_db_id is not None and (
                isinstance(run_db_id, bool) or not isinstance(run_db_id, int)
            ):
                raise IncompleteError(
                    f"invalid databaseId for check run {name!r}"
                )

            previous = latest_by_name.get(name)

            # Do not rely on API response ordering; fail-closed by prioritizing
            # active/queued runs (which may have startedAt=None) over older completed runs.
            def _run_recency_key(item: dict[str, Any]) -> tuple[int, str, int, int]:
                st = str(item.get("status") or "").upper()
                is_active = 1 if st != "COMPLETED" else 0
                db_id = item.get("databaseId")
                tie_id = (
                    db_id
                    if isinstance(db_id, int) and not isinstance(db_id, bool)
                    else -1
                )
                conclusion = str(item.get("conclusion") or "").upper()
                fail_closed_rank = 1 if conclusion != "SUCCESS" else 0
                return (is_active, item.get("startedAt") or "", tie_id, fail_closed_rank)

            if (
                previous is None
                or _run_recency_key(run) > _run_recency_key(previous)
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
