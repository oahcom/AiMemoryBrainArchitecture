#!/usr/bin/env python3
"""Fail closed when a pull request targets an unhealthy base branch.

Exit codes:
    0: The base branch is healthy, including valid dated exemptions.
    1: The base branch has health violations.
    2: The health verdict is incomplete and cannot be trusted.

Incomplete observations are never evidence of an unhealthy base. INCOMPLETE
and VIOLATION are mutually exclusive verdicts: rate limits, connection
failures, malformed responses, empty results, and truncated results must
produce INCOMPLETE rather than VIOLATION or PASS. Only a complete, non-empty
observation can establish a health verdict.

The completeness boundary is `total_count == len(check_runs)` for the response
being evaluated. This is an observable response-completeness check, not a
claim that GitHub provides a globally atomic snapshot of check-run activity.
"""

from __future__ import annotations

import argparse
import datetime as dt
import importlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Callable

import yaml


CONTRACT_VERSION = "1"
HEALTHY_CONCLUSIONS = {"success", "neutral", "skipped"}
REQUIRED_ALLOWLIST_FIELDS = {
    "context",
    "reason",
    "work_item_id",
    "expires_on",
}
DEFAULT_WAIT_SECONDS = 480
POLL_INTERVAL_SECONDS = 15
CHECK_RUNS_PER_PAGE = 100
MAX_CHECK_RUN_PAGES = 20

HTTP_FETCHER: Callable[
    [str, dict[str, str], str, int],
    tuple[int, bytes],
] | None = None

SLEEP: Callable[[float], None] = time.sleep


class IncompleteVerdict(Exception):
    """The available evidence cannot support a health verdict."""

    def __init__(self, reason: str, detail: str = "") -> None:
        super().__init__(detail)
        self.reason = reason
        self.detail = detail


def _default_http_fetcher(
    url: str,
    headers: dict[str, str],
    context: str,
    timeout: int,
) -> tuple[int, bytes]:
    request = urllib.request.Request(
        url,
        headers=headers,
        method="GET",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as exc:
        try:
            return exc.code, exc.read()
        finally:
            exc.close()


def _incomplete(reason: str, detail: str = "") -> int:
    suffix = f" {detail}" if detail else ""
    print(f"BASE_BRANCH_HEALTH INCOMPLETE {reason}{suffix}")
    return 2


def _safe_detail(value: object) -> str:
    """Keep diagnostic details on one stable, parseable output line."""
    return re.sub(r"\s+", "_", str(value)).strip("_") or "n/a"


def _resolve_base_sha(args: argparse.Namespace) -> str | None:
    if args.base_sha:
        return args.base_sha.strip() or None

    environment_sha = os.environ.get("BASE_SHA", "").strip()
    if environment_sha:
        return environment_sha

    if args.offline or args.check_runs_file:
        return None

    try:
        module = importlib.import_module("pr_context")
        context = module.resolve_context()
        if not isinstance(context, dict):
            return None

        value = context.get("BASE_SHA")
        if isinstance(value, str) and value.strip():
            return value.strip()
    except Exception:
        return None

    return None


def _load_allowlist(
    path: str,
) -> tuple[list[dict[str, Any]] | None, str | None]:
    try:
        with open(path, "r", encoding="utf-8") as handle:
            document = yaml.safe_load(handle)
    except (OSError, UnicodeError, yaml.YAMLError) as exc:
        return None, f"allowlist unreadable or malformed: {exc}"

    if not isinstance(document, dict):
        return None, "allowlist must be a YAML mapping"

    if set(document) != {"entries"}:
        return None, "allowlist must contain exactly the top-level entries key"

    entries = document["entries"]
    if not isinstance(entries, list):
        return None, "allowlist entries must be a list"

    validated: list[dict[str, Any]] = []

    for index, entry in enumerate(entries):
        if not isinstance(entry, dict):
            return None, f"allowlist entry {index} must be a mapping"

        if set(entry) != REQUIRED_ALLOWLIST_FIELDS:
            return None, (
                f"allowlist entry {index} must contain exactly "
                "context, reason, work_item_id, expires_on"
            )

        for field in REQUIRED_ALLOWLIST_FIELDS - {"expires_on"}:
            if not isinstance(entry[field], str) or not entry[field].strip():
                return None, (
                    f"allowlist entry {index} has an invalid {field}"
                )

        expires_on = entry["expires_on"]
        if (
            not isinstance(expires_on, str)
            or re.fullmatch(r"\d{4}-\d{2}-\d{2}", expires_on) is None
        ):
            return None, (
                f"allowlist entry {index} has a non-YYYY-MM-DD expires_on"
            )

        try:
            dt.date.fromisoformat(expires_on)
        except ValueError:
            return None, (
                f"allowlist entry {index} has an invalid expires_on date"
            )

        validated.append(entry)

    return validated, None


def _validate_check_runs_page(
    payload: object,
) -> tuple[int, list[dict[str, Any]]]:
    """Validate a single check-runs API payload page and return (total_count, runs)."""

    if not isinstance(payload, dict):
        raise IncompleteVerdict(
            "CHECK_RUNS_INVALID",
            "payload_must_be_object",
        )

    total_count = payload.get("total_count")
    if (
        isinstance(total_count, bool)
        or not isinstance(total_count, int)
        or total_count < 0
    ):
        raise IncompleteVerdict(
            "CHECK_RUNS_INVALID",
            "total_count_missing_or_invalid",
        )

    check_runs = payload.get("check_runs")
    if not isinstance(check_runs, list):
        raise IncompleteVerdict(
            "CHECK_RUNS_INVALID",
            "check_runs_must_be_list",
        )

    if not all(isinstance(run, dict) for run in check_runs):
        raise IncompleteVerdict(
            "CHECK_RUNS_INVALID",
            "check_runs_contains_non_object",
        )

    return total_count, check_runs


def _validate_check_runs_payload(
    payload: object,
) -> list[dict[str, Any]]:
    """Return the check runs of a complete observation or raise.

    A payload that cannot prove its own completeness (missing `total_count`,
    empty list, `total_count` larger than the returned rows) is not evidence
    of a healthy or unhealthy base; it is an incomplete observation.
    """

    total_count, check_runs = _validate_check_runs_page(payload)

    if not check_runs:
        raise IncompleteVerdict(
            "CHECK_RUNS_EMPTY",
            f"total_count={total_count}",
        )

    if total_count != len(check_runs):
        raise IncompleteVerdict(
            "CHECK_RUNS_TRUNCATED",
            f"total_count={total_count}_returned={len(check_runs)}",
        )

    return check_runs


def _load_check_runs_file(path: str) -> list[dict[str, Any]]:
    try:
        with open(path, "r", encoding="utf-8") as handle:
            payload = json.load(handle)
    except json.JSONDecodeError as exc:
        raise IncompleteVerdict(
            "CHECK_RUNS_UNPARSEABLE",
            f"line={exc.lineno}_column={exc.colno}",
        ) from exc

    return _validate_check_runs_payload(payload)


def _fetch_check_runs_page(
    url: str,
    headers: dict[str, str],
    fetcher: Callable[[str, dict[str, str], str, int], tuple[int, bytes]],
) -> tuple[int, list[dict[str, Any]]]:
    retry_delays = (5, 15, 45)

    for attempt in range(4):
        try:
            status, body = fetcher(
                url,
                headers,
                "base-branch-health",
                30,
            )
        except Exception as exc:
            raise IncompleteVerdict(
                "CHECK_RUNS_UNAVAILABLE",
                _safe_detail(exc),
            ) from exc

        if status == 403 and b"rate limit" in body.lower():
            if attempt < len(retry_delays):
                SLEEP(retry_delays[attempt])
                continue
            raise IncompleteVerdict("RATE_LIMITED", "after_retries")

        if status != 200:
            raise IncompleteVerdict("HTTP_STATUS_INVALID", str(status))

        try:
            payload = json.loads(body)
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise IncompleteVerdict(
                "CHECK_RUNS_UNPARSEABLE",
                _safe_detail(exc),
            ) from exc

        return _validate_check_runs_page(payload)

    raise IncompleteVerdict("RATE_LIMITED", "exhausted_retries")


def _fetch_check_runs(
    repo: str,
    base_sha: str,
) -> list[dict[str, Any]]:
    api_url = os.environ.get(
        "GITHUB_API_URL",
        "https://api.github.com",
    ).rstrip("/")

    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    fetcher = HTTP_FETCHER or _default_http_fetcher
    all_runs: list[dict[str, Any]] = []
    seen_ids: set[int] = set()
    expected_total: int | None = None

    for page in range(1, MAX_CHECK_RUN_PAGES + 1):
        url = (
            f"{api_url}/repos/{repo}/commits/{base_sha}"
            f"/check-runs?filter=latest&per_page={CHECK_RUNS_PER_PAGE}"
            f"&page={page}"
        )
        total_count, page_runs = _fetch_check_runs_page(url, headers, fetcher)

        if expected_total is None:
            expected_total = total_count
        elif total_count != expected_total:
            raise IncompleteVerdict(
                "CHECK_RUNS_TRUNCATED",
                f"total_count_changed_{expected_total}_to_{total_count}",
            )

        if page == 1 and not page_runs:
            raise IncompleteVerdict(
                "CHECK_RUNS_EMPTY",
                f"total_count={total_count}",
            )

        if not page_runs:
            break

        page_ids: set[int] = set()
        for run in page_runs:
            run_id = run.get("id")
            if (
                isinstance(run_id, bool)
                or not isinstance(run_id, int)
                or run_id <= 0
            ):
                raise IncompleteVerdict(
                    "CHECK_RUNS_INVALID",
                    "check_run_id_missing_or_invalid",
                )
            if run_id in seen_ids or run_id in page_ids:
                raise IncompleteVerdict(
                    "CHECK_RUNS_TRUNCATED",
                    f"duplicate_check_run_id={run_id}",
                )
            page_ids.add(run_id)

        seen_ids.update(page_ids)
        all_runs.extend(page_runs)
        if len(all_runs) >= expected_total:
            break

    if len(all_runs) != expected_total:
        raise IncompleteVerdict(
            "CHECK_RUNS_TRUNCATED",
            f"total_count={expected_total}_returned={len(all_runs)}",
        )

    return all_runs


def _is_own_check_run(
    run: dict[str, Any],
    current_run_id: str | None,
) -> bool:
    if (
        current_run_id is None
        or re.fullmatch(r"\d+", current_run_id) is None
    ):
        return False

    details_url = run.get("details_url")
    if not isinstance(details_url, str) or not details_url:
        return False

    try:
        parsed = urllib.parse.urlsplit(details_url)
    except ValueError:
        return False

    if parsed.scheme != "https" or not parsed.netloc:
        return False

    match = re.fullmatch(
        r"/[^/]+/[^/]+/actions/runs/(\d+)/job/(\d+)/?",
        parsed.path,
    )

    return match is not None and match.group(1) == current_run_id


def _exclude_own_check_run(
    check_runs: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    current_run_id = os.environ.get("GITHUB_RUN_ID", "").strip()

    return [
        run
        for run in check_runs
        if not _is_own_check_run(run, current_run_id)
    ]


def _has_pending_runs(check_runs: list[dict[str, Any]]) -> bool:
    return any(
        run.get("status") != "completed"
        for run in check_runs
    )


def _wait_for_completed_check_runs(
    check_runs: list[dict[str, Any]],
    repo: str,
    base_sha: str,
    wait_seconds: int,
) -> list[dict[str, Any]] | None:
    """Poll until every non-self check run is completed.

    Returns None when the waiting budget is exhausted.
    """

    elapsed = 0

    check_runs = _exclude_own_check_run(check_runs)

    while _has_pending_runs(check_runs):
        remaining = wait_seconds - elapsed

        if remaining <= 0:
            return None

        delay = min(POLL_INTERVAL_SECONDS, remaining)
        SLEEP(delay)
        elapsed += delay

        check_runs = _exclude_own_check_run(
            _fetch_check_runs(repo, base_sha)
        )

    return check_runs


def _run_is_healthy(run: dict[str, Any]) -> bool:
    return (
        run.get("status") == "completed"
        and run.get("conclusion") in HEALTHY_CONCLUSIONS
    )


def _run_unhealthy_label(run: dict[str, Any]) -> str:
    conclusion = run.get("conclusion")
    return str(conclusion) if conclusion is not None else "null"


def _evaluate(
    check_runs: list[dict[str, Any]],
    entries: list[dict[str, Any]],
    base_sha: str,
    today: dt.date,
) -> int:
    if _has_pending_runs(check_runs):
        return _incomplete("CHECK_RUNS_NOT_COMPLETED", "pending_status")

    unhealthy_runs = [
        run for run in check_runs if not _run_is_healthy(run)
    ]

    for run in unhealthy_runs:
        conclusion_or_status = _run_unhealthy_label(run)
        name = run.get("name")
        if not isinstance(name, str) or not name:
            name = "n/a"

        completed_at = run.get("completed_at")
        if not isinstance(completed_at, str) or not completed_at:
            completed_at = "n/a"

        print(
            f"UNHEALTHY_BASE {conclusion_or_status} "
            f"{name} {completed_at}"
        )

    unhealthy_contexts = {
        run.get("name")
        for run in unhealthy_runs
        if isinstance(run.get("name"), str)
    }

    matched_contexts: set[str] = set()
    violations = 0

    for entry in entries:
        context = entry["context"]
        expires_on = dt.date.fromisoformat(entry["expires_on"])

        if context not in unhealthy_contexts:
            print(
                f"STALE_BASE_HEALTH_EXEMPTION "
                f"{context} {entry['expires_on']}"
            )
            violations += 1
            continue

        matched_contexts.add(context)

        if expires_on < today:
            print(
                f"EXPIRED_BASE_HEALTH_EXEMPTION "
                f"{context} {entry['expires_on']}"
            )
            violations += 1
        else:
            print(
                f"EXEMPTED_BASE {context} {entry['expires_on']}"
            )

    for run in unhealthy_runs:
        context = run.get("name")

        if not isinstance(context, str) or context not in matched_contexts:
            violations += 1

    if violations:
        print(
            f"BASE_BRANCH_HEALTH VIOLATION {violations} {base_sha}"
        )
        return 1

    print(f"BASE_BRANCH_HEALTH PASS 0 {base_sha}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Check the latest check runs of a pull request base."
    )
    parser.add_argument("--base-sha")
    parser.add_argument(
        "--repo",
        default="oahcom/AiMemoryBrainArchitecture",
    )
    parser.add_argument(
        "--allowlist",
        default="scripts/ci/config/base-health-allowlist.yaml",
    )
    parser.add_argument("--check-runs-file")
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--format", choices=("text",), default="text")
    parser.add_argument("--today")
    parser.add_argument(
        "--wait-seconds",
        type=int,
        default=DEFAULT_WAIT_SECONDS,
        help="Maximum online wait for non-completed check runs (default: 480).",
    )

    args = parser.parse_args(argv)

    if args.wait_seconds < 0:
        return _incomplete("WAIT_SECONDS_INVALID", "negative")

    base_sha = _resolve_base_sha(args)
    if not base_sha:
        return _incomplete("BASE_SHA_UNRESOLVED")

    if args.today:
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", args.today) is None:
            return _incomplete("DATE_INVALID", "today_format")
        try:
            today = dt.date.fromisoformat(args.today)
        except ValueError:
            return _incomplete("DATE_INVALID", "today_calendar")
    else:
        today = dt.datetime.now(dt.timezone.utc).date()

    entries, allowlist_error = _load_allowlist(args.allowlist)
    if allowlist_error:
        return _incomplete(
            "ALLOWLIST_INVALID",
            _safe_detail(allowlist_error),
        )

    assert entries is not None

    offline = bool(args.offline or args.check_runs_file)

    try:
        if args.check_runs_file:
            check_runs = _load_check_runs_file(args.check_runs_file)
        elif args.offline:
            return _incomplete(
                "OFFLINE_PAYLOAD_MISSING",
                "check_runs_file_required",
            )
        else:
            check_runs = _fetch_check_runs(args.repo, base_sha)

        check_runs = _exclude_own_check_run(check_runs)

        if offline:
            if _has_pending_runs(check_runs):
                return _incomplete(
                    "CHECK_RUNS_NOT_COMPLETED",
                    "offline_pending_status",
                )
        else:
            check_runs = _wait_for_completed_check_runs(
                check_runs,
                args.repo,
                base_sha,
                args.wait_seconds,
            )
            if check_runs is None:
                return _incomplete(
                    "CHECK_RUNS_NOT_COMPLETED",
                    f"wait_budget_exhausted_{args.wait_seconds}s",
                )

    except IncompleteVerdict as exc:
        return _incomplete(exc.reason, exc.detail)
    except (OSError, UnicodeError) as exc:
        return _incomplete(
            "CHECK_RUNS_UNAVAILABLE",
            _safe_detail(exc),
        )

    return _evaluate(check_runs, entries, base_sha, today)


if __name__ == "__main__":
    sys.exit(main())
