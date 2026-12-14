#!/usr/bin/env python3
"""Detect required check runs that were red when a PR was merged into main.

Exit codes:
  0: no new red findings
  1: one or more new red findings
  2: evidence is incomplete or ambiguous
"""
from __future__ import annotations

import argparse
import base64
import concurrent.futures
import datetime as dt
import http.client
import json
import os
import ssl
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Callable, Iterable, Sequence, TypeVar

_CI_DIR = str(Path(__file__).resolve().parent)
if _CI_DIR not in sys.path:
    sys.path.insert(0, _CI_DIR)

from failure_set_diff import (  # noqa: E402
    Failure,
    FailureSetError,
    compare_failure_sets,
    make_failure_key,
)
from github_retry import (  # noqa: E402
    DEFAULT_MAX_DELAY,
    RateLimitExceededError,
    is_rate_limit_http_error,
    parse_retry_after,
)
from red_required_merges_models import (  # noqa: E402
    CHECKER,
    DEFAULT_BASELINE,
    DEFAULT_DEBT,
    DEFAULT_LIMIT,
    DEFAULT_REPOSITORY,
    DEFAULT_REQUIRED_CONTEXTS,
    DEFAULT_WINDOW_DAYS,
    INPUT_IDENTITY_MARKER,
    INPUT_IDENTITY_RE,
    REQUIRED_CONTEXTS,
    SHA_RE,
    SUPERSESSION_TYPE,
    VIOLATION_TYPE,
    CheckRun,
    DebtKey,
    Finding,
    Incomplete,
    RequiredContextInventory,
    SupersessionFinding,
    _debt_timestamp,
    _parse_inventory_payload,
    _pr_fields,
    _required_contexts,
    _validate_contexts,
    classify_new_failures,
    debt_key_for_finding,
    findings_for_pull,
    input_identity,
    isoformat_z,
    load_baseline,
    load_debt,
    parse_timestamp,
    positive_int,
    required_contexts_for_merge,
    select_latest_runs,
    supersession_findings_for_pull,
    utc_now,
)

API_ROOT = "https://api.github.com"
PER_PAGE = 100
MAX_ATTEMPTS = 3
DEFAULT_MAX_WORKERS = 4
RETRY_BACKOFF_SECONDS = (1, 2)
RATE_LIMIT_BACKOFF_SECONDS = (5, 15, 45)
_T = TypeVar("_T")
_R = TypeVar("_R")


def _run_concurrent_ordered(
    items: Sequence[_T],
    worker: Callable[[_T], _R],
    max_workers: int,
) -> list[_R]:
    if len(items) <= 1 or max_workers <= 1:
        return [worker(item) for item in items]

    results: list[_R | None] = [None] * len(items)
    executor = concurrent.futures.ThreadPoolExecutor(max_workers=max_workers)
    future_to_index = {
        executor.submit(worker, item): idx
        for idx, item in enumerate(items)
    }
    try:
        for future in concurrent.futures.as_completed(future_to_index):
            idx = future_to_index[future]
            results[idx] = future.result()
    except BaseException:
        for future in future_to_index:
            future.cancel()
        executor.shutdown(wait=False, cancel_futures=True)
        raise
    else:
        executor.shutdown(wait=True)
    return results  # type: ignore[return-value]


class GitHubAPI:
    def __init__(
        self,
        token: str,
        repository: str = DEFAULT_REPOSITORY,
        timeout: float = 30.0,
        max_workers: int = DEFAULT_MAX_WORKERS,
    ) -> None:
        if not token:
            raise Incomplete("GITHUB_TOKEN is missing")
        if "/" not in repository:
            raise Incomplete(f"invalid repository: {repository!r}")
        self.token = token
        self.repository = repository
        self.timeout = timeout
        self.max_workers = max(1, max_workers)
        self.filtered_out_of_window = 0
        self._cache_lock = threading.Lock()
        self._rate_limit_lock = threading.Lock()
        self._rate_limit_until = 0.0
        self._inventory_cache: dict[
            tuple[str, str, str],
            tuple[RequiredContextInventory, ...] | None,
        ] = {}

    def _wait_for_rate_limit_gate(self, observed_gate: float) -> float:
        with self._rate_limit_lock:
            gate_until = self._rate_limit_until
        if gate_until > observed_gate:
            remaining = gate_until - time.monotonic()
            if remaining > 0.0:
                time.sleep(remaining)
            return gate_until
        return observed_gate

    def _record_rate_limit_backoff(self, delay: float) -> float:
        target = time.monotonic() + max(0.0, delay)
        with self._rate_limit_lock:
            if target > self._rate_limit_until:
                self._rate_limit_until = target
            return self._rate_limit_until

    @staticmethod
    def _is_retryable_transport_error(exc: BaseException) -> bool:
        return isinstance(
            exc,
            (
                http.client.HTTPException,
                ConnectionError,
                ssl.SSLError,
                TimeoutError,
                OSError,
            ),
        )

    @staticmethod
    def _read_http_error_body(exc: urllib.error.HTTPError) -> str:
        try:
            return exc.read().decode("utf-8", errors="replace")
        except (
            http.client.HTTPException,
            ConnectionError,
            ssl.SSLError,
            TimeoutError,
            OSError,
        ):
            return ""

    def request(
        self,
        url: str,
        *,
        allow_not_found: bool = False,
    ) -> dict[str, Any] | None:
        request = urllib.request.Request(
            url,
            headers={
                "Accept": "application/vnd.github+json",
                "Authorization": f"Bearer {self.token}",
                "X-GitHub-Api-Version": "2022-11-28",
                "User-Agent": "check-red-required-merges",
            },
        )

        rate_limit_retries = 0
        http_5xx_attempt = 0
        transport_attempt = 0
        observed_gate = 0.0

        while True:
            observed_gate = self._wait_for_rate_limit_gate(observed_gate)
            try:
                with urllib.request.urlopen(
                    request,
                    timeout=self.timeout,
                ) as response:
                    raw = response.read()

            except urllib.error.HTTPError as exc:
                body = self._read_http_error_body(exc)

                if exc.code == 404 and allow_not_found:
                    return None

                reason_and_body = f"{getattr(exc, 'reason', '')} {body}"
                if is_rate_limit_http_error(
                    exc.code, reason_and_body, exc.headers
                ):
                    if rate_limit_retries < len(RATE_LIMIT_BACKOFF_SECONDS):
                        try:
                            retry_after = parse_retry_after(
                                exc.headers,
                                max_delay=DEFAULT_MAX_DELAY,
                                raise_on_exceed=True,
                            )
                        except RateLimitExceededError as rl_exc:
                            raise Incomplete(
                                "GitHub API rate limit wait exceeds cap "
                                f"(HTTP {exc.code}): {rl_exc}"
                            ) from exc
                        delay = (
                            retry_after
                            if retry_after is not None
                            else RATE_LIMIT_BACKOFF_SECONDS[rate_limit_retries]
                        )
                        gate_until = self._record_rate_limit_backoff(delay)
                        effective_delay = max(
                            max(0.0, delay),
                            max(0.0, gate_until - time.monotonic()),
                        )
                        time.sleep(effective_delay)
                        observed_gate = gate_until
                        rate_limit_retries += 1
                        continue
                    raise Incomplete(
                        "GitHub API rate limit remained active after "
                        f"{rate_limit_retries} retries (HTTP {exc.code}): "
                        f"{body[:500]}"
                    ) from exc

                if 500 <= exc.code <= 599:
                    if http_5xx_attempt + 1 < MAX_ATTEMPTS:
                        retry_after = parse_retry_after(exc.headers)
                        delay = (
                            retry_after
                            if retry_after is not None
                            else RETRY_BACKOFF_SECONDS[http_5xx_attempt]
                        )
                        http_5xx_attempt += 1
                        time.sleep(delay)
                        continue
                    raise Incomplete(
                        f"GitHub API returned HTTP {exc.code} after "
                        f"{MAX_ATTEMPTS} attempts: {body[:500]}"
                    ) from exc

                raise Incomplete(
                    f"GitHub API returned HTTP {exc.code}: {body[:500]}"
                ) from exc

            except (
                http.client.HTTPException,
                ConnectionError,
                ssl.SSLError,
                TimeoutError,
                OSError,
            ) as exc:
                if transport_attempt + 1 < MAX_ATTEMPTS:
                    time.sleep(RETRY_BACKOFF_SECONDS[transport_attempt])
                    transport_attempt += 1
                    continue
                raise Incomplete(
                    "GitHub API response was incomplete or transport failed "
                    f"after {MAX_ATTEMPTS} attempts: {exc}"
                ) from exc

            try:
                payload = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise Incomplete(
                    f"GitHub API returned invalid JSON for {url}"
                ) from exc

            if not isinstance(payload, dict):
                raise Incomplete(
                    f"GitHub API returned a non-object JSON payload: {url}"
                )
            return payload

    @staticmethod
    def _items(
        payload: dict[str, Any],
        url: str,
    ) -> tuple[list[Any], int]:
        collection = None
        for key in ("check_runs", "items", "pulls"):
            if key in payload:
                collection = payload[key]
                break
        if not isinstance(collection, list):
            raise Incomplete(f"GitHub API response has no item list: {url}")

        total_count = payload.get("total_count")
        if (
            not isinstance(total_count, int)
            or isinstance(total_count, bool)
            or total_count < 0
        ):
            raise Incomplete(
                f"GitHub API response has invalid total_count: {url}"
            )
        return collection, total_count

    def paginated(
        self,
        url: str,
        *,
        limit: int | None = None,
    ) -> list[dict[str, Any]]:
        """Read pages until a short page or an explicit result limit."""
        if limit is not None and limit < 1:
            raise Incomplete(
                "pagination limit must be greater than or equal to 1"
            )

        parsed = urllib.parse.urlparse(url)
        query = urllib.parse.parse_qs(parsed.query, keep_blank_values=True)
        query["per_page"] = [str(PER_PAGE)]
        query["page"] = ["1"]
        page_url = urllib.parse.urlunparse(
            parsed._replace(query=urllib.parse.urlencode(query, doseq=True))
        )

        received: list[dict[str, Any]] = []
        expected_total: int | None = None
        page_number = 1
        intentionally_limited = False

        while True:
            payload = self.request(page_url)
            assert payload is not None
            items, total_count = self._items(payload, page_url)

            if expected_total is None:
                expected_total = total_count

            for item in items:
                if not isinstance(item, dict):
                    raise Incomplete(
                        f"GitHub API page {page_number} contains a malformed item"
                    )
                received.append(item)

            if limit is not None and len(received) >= limit:
                received = received[:limit]
                intentionally_limited = True
                break

            if len(items) < PER_PAGE:
                break

            page_number += 1
            next_query = dict(query)
            next_query["page"] = [str(page_number)]
            page_url = urllib.parse.urlunparse(
                parsed._replace(
                    query=urllib.parse.urlencode(next_query, doseq=True)
                )
            )

        assert expected_total is not None
        if not intentionally_limited and len(received) < expected_total:
            raise Incomplete(
                "GitHub API pagination incomplete: "
                f"received {len(received)} items but total_count lower bound "
                f"is {expected_total}"
            )
        return received

    def _fetch_pull_detail(self, number: int) -> dict[str, Any]:
        detail = self.request(
            f"{API_ROOT}/repos/{self.repository}/pulls/{number}"
        )
        assert detail is not None
        return detail

    def merged_pull_requests(
        self,
        since: dt.datetime,
        until: dt.datetime,
        limit: int = DEFAULT_LIMIT,
    ) -> list[dict[str, Any]]:
        """Search by day, then enforce the exact inclusive UTC window locally."""
        query = (
            f"repo:{self.repository} is:pr is:merged "
            f"merged:>={since.date().isoformat()} "
            f"merged:<={until.date().isoformat()}"
        )
        url = f"{API_ROOT}/search/issues?{urllib.parse.urlencode({'q': query})}"
        items = self.paginated(url, limit=limit)
        numbers: list[int] = []
        for item in items:
            number = item.get("number")
            if not isinstance(number, int) or isinstance(number, bool):
                raise Incomplete(
                    f"search result has invalid PR number: {item!r}"
                )
            numbers.append(number)

        details = _run_concurrent_ordered(
            numbers,
            self._fetch_pull_detail,
            self.max_workers,
        )

        pulls: list[dict[str, Any]] = []
        self.filtered_out_of_window = 0
        for detail in details:
            _, _, _, merged_at = _pr_fields(detail)
            if not since <= merged_at <= until:
                self.filtered_out_of_window += 1
                continue
            pulls.append(detail)

        return pulls

    def check_runs_for_head(self, head_sha: str) -> list[dict[str, Any]]:
        if not SHA_RE.fullmatch(head_sha):
            raise Incomplete(f"invalid PR head SHA: {head_sha!r}")
        url = (
            f"{API_ROOT}/repos/{self.repository}/commits/"
            f"{head_sha}/check-runs"
        )
        return self.paginated(url)

    def required_contexts_at(
        self,
        path: str,
        merge_sha: str,
    ) -> tuple[RequiredContextInventory, ...] | None:
        """Load all inventory intervals from the audited commit tree.

        None means only that the contents API returned HTTP 404 for this path
        at this commit. Malformed or inaccessible evidence is Incomplete.
        """
        if not SHA_RE.fullmatch(merge_sha):
            raise Incomplete(f"invalid merge commit SHA: {merge_sha!r}")
        if (
            not isinstance(path, str)
            or not path.strip()
            or path.startswith("/")
            or "\x00" in path
            or any(part in ("", ".", "..") for part in path.split("/"))
        ):
            raise Incomplete(
                f"invalid required-context inventory repository path: {path!r}"
            )

        cache_key = (self.repository, path, merge_sha)
        with self._cache_lock:
            if cache_key in self._inventory_cache:
                return self._inventory_cache[cache_key]

        encoded_path = urllib.parse.quote(path, safe="/")
        encoded_repository = urllib.parse.quote(self.repository, safe="/")
        url = (
            f"{API_ROOT}/repos/{encoded_repository}/contents/"
            f"{encoded_path}?ref={urllib.parse.quote(merge_sha, safe='')}"
        )
        payload = self.request(url, allow_not_found=True)

        if payload is None:
            with self._cache_lock:
                self._inventory_cache[cache_key] = None
            return None

        if payload.get("type") != "file":
            raise Incomplete(
                "required-context inventory path is not a file "
                f"at merge commit {merge_sha}"
            )

        encoding = payload.get("encoding")
        content = payload.get("content")
        if encoding != "base64" or not isinstance(content, str):
            raise Incomplete(
                "required-context inventory contents response has "
                "unsupported encoding or missing content"
            )

        try:
            raw = base64.b64decode("".join(content.split()), validate=True)
            decoded = raw.decode("utf-8")
            inventory_payload = json.loads(decoded)
        except (
            ValueError,
            UnicodeDecodeError,
            json.JSONDecodeError,
        ) as exc:
            raise Incomplete(
                "required-context inventory at merge commit "
                f"{merge_sha} is not valid base64 UTF-8 JSON: {exc}"
            ) from exc

        result = _parse_inventory_payload(inventory_payload)
        with self._cache_lock:
            self._inventory_cache[cache_key] = result
        return result


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--repo",
        "--repository",
        dest="repository",
        default=DEFAULT_REPOSITORY,
        help=f"GitHub repository (default: {DEFAULT_REPOSITORY})",
    )
    parser.add_argument(
        "--days",
        type=positive_int,
        default=DEFAULT_WINDOW_DAYS,
        help="fallback lookback window when --since is omitted",
    )
    parser.add_argument(
        "--since",
        help="inclusive ISO8601 lower bound; takes precedence over --days",
    )
    parser.add_argument(
        "--until",
        help="inclusive ISO8601 upper bound (default: current UTC time)",
    )
    parser.add_argument(
        "--limit",
        type=positive_int,
        default=DEFAULT_LIMIT,
        help=f"maximum number of merged PRs to inspect (default: {DEFAULT_LIMIT})",
    )
    parser.add_argument(
        "--baseline",
        default=DEFAULT_BASELINE,
        help=f"baseline file (default: {DEFAULT_BASELINE})",
    )
    parser.add_argument(
        "--debt",
        default=DEFAULT_DEBT,
        help=f"historical debt ledger (default: {DEFAULT_DEBT})",
    )
    parser.add_argument(
        "--required-contexts",
        default=DEFAULT_REQUIRED_CONTEXTS,
        help=(
            "repository path to the required-context inventory, "
            "resolved in each PR merge commit tree"
        ),
    )
    parser.add_argument(
        "--format",
        choices=("text", "schema"),
        default="text",
        help="output format (default: text)",
    )
    parser.add_argument("--diff-base")
    parser.add_argument("--commit")
    parser.add_argument(
        "--token-env",
        default="GITHUB_TOKEN",
        help="environment variable containing the GitHub token",
    )
    parser.add_argument("--token", help=argparse.SUPPRESS)
    return parser


def _red_findings(findings: Iterable[Finding]) -> list[Finding]:
    return [finding for finding in findings if finding.conclusion != "MISSING"]


def _schema_output(
    since: dt.datetime,
    until: dt.datetime,
    repository: str,
    limit: int,
    findings: list[Finding],
    supersessions: list[SupersessionFinding],
    new_failures: list[Failure],
    filtered_out_of_window: int,
    baselined_count: int,
    unrecorded_inventories: list[dict[str, str]],
) -> dict[str, Any]:
    new_keys = {failure.key for failure in new_failures}
    new_findings = [
        finding
        for finding in findings
        if finding.conclusion != "MISSING"
        and finding.as_failure().key in new_keys
    ]
    missing_count = sum(finding.conclusion == "MISSING" for finding in findings)
    red_count = len(findings) - missing_count

    return {
        "schema_version": 1,
        "checker": CHECKER,
        "repository": repository,
        "since": isoformat_z(since),
        "until": isoformat_z(until),
        "limit": limit,
        "finding_count": len(findings),
        "red_count": red_count,
        "missing_count": missing_count,
        "baselined_count": baselined_count,
        "new_finding_count": len(new_findings),
        "filtered_out_of_window": filtered_out_of_window,
        "findings": [finding.to_dict() for finding in findings],
        "new_findings": [finding.to_dict() for finding in new_findings],
        "supersession_count": len(supersessions),
        "supersessions": [event.to_dict() for event in supersessions],
        "unrecorded_inventory_count": len(unrecorded_inventories),
        "unrecorded_inventories": unrecorded_inventories,
    }


def _fetch_inventory_for_merge(
    api: GitHubAPI,
    number: int,
    merge_sha: str,
    required_contexts_path: str,
) -> tuple[RequiredContextInventory, ...] | None:
    try:
        return api.required_contexts_at(required_contexts_path, merge_sha)
    except Incomplete as exc:
        raise Incomplete(f"PR #{number}: {exc}") from exc


def _fetch_check_runs_for_pull(
    api: GitHubAPI,
    number: int,
    head_sha: str,
    inventories: tuple[RequiredContextInventory, ...] | None,
) -> list[dict[str, Any]] | None:
    if inventories is None:
        return None
    try:
        return api.check_runs_for_head(head_sha)
    except Incomplete as exc:
        raise Incomplete(f"PR #{number}: {exc}") from exc


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.diff_base is not None:
            if not args.commit:
                raise Incomplete("--diff-base requires --commit")
            raise Incomplete(
                "--diff-base is fail-closed: live REST Check Runs cannot "
                "reconstruct immutable historical base/candidate snapshots"
            )

        if args.commit and args.diff_base is None:
            raise Incomplete("--commit may only be used with --diff-base")

        until = parse_timestamp(args.until) if args.until else utc_now()
        since = (
            parse_timestamp(args.since)
            if args.since
            else until - dt.timedelta(days=args.days)
        )
        if since > until:
            raise Incomplete("--since is later than --until")

        baseline = load_baseline(args.baseline)
        debt = load_debt(args.debt)
        token = args.token or os.environ.get(args.token_env)
        api = GitHubAPI(token or "", args.repository)

        pulls = api.merged_pull_requests(since, until, limit=args.limit)

        observed: list[Finding] = []
        supersessions: list[SupersessionFinding] = []
        unrecorded_inventories: list[dict[str, str]] = []

        parsed_pulls = [_pr_fields(pull_item) for pull_item in pulls]
        unique_merges: list[tuple[int, str]] = []
        seen_merge_shas: set[str] = set()
        for number, merge_sha, _, _ in parsed_pulls:
            if merge_sha not in seen_merge_shas:
                seen_merge_shas.add(merge_sha)
                unique_merges.append((number, merge_sha))

        raw_workers = getattr(api, "max_workers", None)
        max_workers = (
            max(1, raw_workers)
            if isinstance(raw_workers, int) and not isinstance(raw_workers, bool)
            else 1
        )

        unique_inventories = _run_concurrent_ordered(
            unique_merges,
            lambda item: _fetch_inventory_for_merge(
                api, item[0], item[1], args.required_contexts
            ),
            max_workers,
        )
        inventories_by_merge = dict(
            zip(
                (merge_sha for _, merge_sha in unique_merges),
                unique_inventories,
            )
        )

        check_runs_list = _run_concurrent_ordered(
            parsed_pulls,
            lambda fields: _fetch_check_runs_for_pull(
                api, fields[0], fields[2], inventories_by_merge[fields[1]]
            ),
            max_workers,
        )

        for pull_item, (number, merge_sha, _, merged_at), check_runs in zip(
            pulls, parsed_pulls, check_runs_list
        ):
            inventories = inventories_by_merge[merge_sha]
            try:
                if inventories is None:
                    unrecorded_inventories.append(
                        {
                            "merge_sha": merge_sha,
                            "merged_at": isoformat_z(merged_at),
                            "pr_number": str(number),
                            "path": args.required_contexts,
                        }
                    )
                    continue

                assert check_runs is not None
                contexts = required_contexts_for_merge(inventories, merged_at)
                observed.extend(findings_for_pull(pull_item, check_runs, contexts))
                supersessions.extend(
                    supersession_findings_for_pull(pull_item, check_runs, contexts)
                )
            except Incomplete as exc:
                raise Incomplete(f"PR #{number}: {exc}") from exc

        red_observed = _red_findings(observed)
        new_failures = classify_new_failures(baseline, debt, red_observed)
        baselined_count = len(red_observed) - len(new_failures)
        missing_count = len(observed) - len(red_observed)

        if args.format == "schema":
            print(
                json.dumps(
                    _schema_output(
                        since,
                        until,
                        args.repository,
                        args.limit,
                        observed,
                        supersessions,
                        new_failures,
                        api.filtered_out_of_window,
                        baselined_count,
                        unrecorded_inventories,
                    ),
                    ensure_ascii=False,
                    sort_keys=True,
                )
            )
        else:
            for finding in observed:
                print(finding.render())
            for event in supersessions:
                print(event.render())
            for item in unrecorded_inventories:
                print(
                    "REQUIRED_CONTEXT_INVENTORY unrecorded "
                    f"merge_sha={item['merge_sha']} "
                    f"pr=#{item['pr_number']} "
                    f"merged_at={item['merged_at']} "
                    f"path={item['path']}"
                )
            print(
                "RED_REQUIRED_MERGES_SUMMARY "
                f"total={len(observed)} "
                f"red={len(red_observed)} "
                f"missing={missing_count} "
                f"baselined={baselined_count} "
                f"new={len(new_failures)} "
                f"supersessions={len(supersessions)} "
                f"filtered_out_of_window={api.filtered_out_of_window} "
                f"unrecorded_inventories={len(unrecorded_inventories)}"
            )

        return 1 if new_failures else 0

    except (
        Incomplete,
        FailureSetError,
        IndexError,
        TypeError,
    ) as exc:
        print(f"INCOMPLETE: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
