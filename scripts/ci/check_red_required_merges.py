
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
import datetime as dt
import http.client
import json
import os
import re
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, replace
from typing import Any, Iterable

from failure_set_diff import (
    Failure,
    FailureSetError,
    compare_failure_sets,
    make_failure_key,
)


API_ROOT = "https://api.github.com"
DEFAULT_REPOSITORY = "oahcom/AiMemoryBrainArchitecture"
DEFAULT_WINDOW_DAYS = 30
DEFAULT_LIMIT = 200
DEFAULT_BASELINE = "scripts/ci/baselines/red-required-merges.txt"
DEFAULT_REQUIRED_CONTEXTS = "scripts/ci/config/main-required-contexts.json"
PER_PAGE = 100
MAX_ATTEMPTS = 3
RETRY_BACKOFF_SECONDS = (1, 2)
RATE_LIMIT_BACKOFF_SECONDS = (5, 15, 45)
CHECKER = "red-required-merges"
VIOLATION_TYPE = "RED_REQUIRED_MERGE"

DEFAULT_CONTEXT_PRODUCERS = "scripts/ci/config/context-producers.json"

CLASSIFICATION_RED = "RED_REQUIRED_MERGE"
CLASSIFICATION_MISSING = "MISSING_REQUIRED_CHECK"
CLASSIFICATION_NOT_YET_INTRODUCED = "NOT_YET_INTRODUCED"
CLASSIFICATION_UNVERIFIABLE_PRODUCER = "UNVERIFIABLE_PRODUCER"
CLASSIFICATION_UNVERIFIABLE_REQUIRED = (
    "UNVERIFIABLE_REQUIRED_APPLICABILITY"
)

REQUIRED_CONTEXTS = (
    "GOV-DOC-001 structural checks",
    "Branch freshness vs base",
    "audit",
    "GOV-DOC-002 metadata checks",
    "BMCP protocol index (hard gate)",
    "BMCP conformance suite (hard gate)",
    "Schema non-empty audit (hard gate)",
    "Bilingual docs coverage (ratchet)",
    "Rust clippy (hard gate)",
    "Repository hygiene (hard gate)",
    "Rust format (hard gate)",
    "Rust doctests (hard gate)",
    "Session Evidence",
    "Session Evidence self-test (base)",
    "Session Evidence self-test (head)",
    "rust-workspace-test",
    "Session identity ratchet",
    "Work-item claim uniqueness",
    "Session identity preflight",
)

SHA_RE = re.compile(r"^[0-9a-f]{40}$")
SUPERSESSION_TYPE = "REQUIRED_CONTEXT_SUPERSESSION"
INPUT_IDENTITY_MARKER = "AI-GATE-INPUT-SHA256:"
INPUT_IDENTITY_RE = re.compile(
    r"^AI-GATE-INPUT-SHA256: ([0-9a-f]{64})$"
)


class Incomplete(Exception):
    """Raised when the evidence cannot support a trustworthy verdict."""


def parse_timestamp(value: str) -> dt.datetime:
    if not isinstance(value, str) or not value:
        raise Incomplete(f"invalid timestamp: {value!r}")
    try:
        parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (TypeError, ValueError) as exc:
        raise Incomplete(f"invalid timestamp: {value!r}") from exc
    if parsed.tzinfo is None:
        raise Incomplete(f"timestamp has no timezone: {value!r}")
    return parsed.astimezone(dt.timezone.utc)


def utc_now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def isoformat_z(value: dt.datetime) -> str:
    return value.astimezone(dt.timezone.utc).isoformat().replace("+00:00", "Z")


def positive_int(value: str) -> int:
    try:
        parsed = int(value)
    except (TypeError, ValueError) as exc:
        raise argparse.ArgumentTypeError("must be an integer") from exc
    if parsed < 1:
        raise argparse.ArgumentTypeError("must be greater than or equal to 1")
    return parsed


@dataclass(frozen=True)
class RequiredContextInventory:
    effective_from: dt.datetime
    effective_until: dt.datetime | None
    contexts: tuple[str, ...]

    def contains(self, merged_at: dt.datetime) -> bool:
        return (
            self.effective_from <= merged_at
            and (
                self.effective_until is None
                or merged_at < self.effective_until
            )
        )


@dataclass(frozen=True)
class CheckRun:
    name: str
    run_id: int
    status: str
    conclusion: str | None
    started_at: str | None
    completed_at: str | None
    output_summary: str | None = None

    @classmethod
    def from_api(cls, item: dict[str, Any]) -> "CheckRun":
        try:
            name = item["name"]
            run_id = item["id"]
            status = item["status"]
        except (KeyError, TypeError) as exc:
            raise Incomplete(f"malformed check run: {item!r}") from exc

        if not isinstance(name, str):
            raise Incomplete(f"check run has invalid name: {item!r}")
        if not isinstance(run_id, int) or isinstance(run_id, bool):
            raise Incomplete(f"check run has invalid id: {item!r}")
        if not isinstance(status, str):
            raise Incomplete(f"check run has invalid status: {item!r}")

        conclusion = item.get("conclusion")
        started_at = item.get("started_at")
        completed_at = item.get("completed_at")
        output = item.get("output")

        if output is None:
            output_summary = None
        elif isinstance(output, dict):
            output_summary = output.get("summary")
            if output_summary is not None and not isinstance(
                output_summary, str
            ):
                raise Incomplete(
                    f"check run has invalid output.summary: {item!r}"
                )
        else:
            raise Incomplete(f"check run has invalid output: {item!r}")

        if conclusion is not None and not isinstance(conclusion, str):
            raise Incomplete(f"check run has invalid conclusion: {item!r}")
        if started_at is not None and not isinstance(started_at, str):
            raise Incomplete(f"check run has invalid started_at: {item!r}")
        if completed_at is not None and not isinstance(completed_at, str):
            raise Incomplete(f"check run has invalid completed_at: {item!r}")

        return cls(
            name=name,
            run_id=run_id,
            status=status,
            conclusion=conclusion,
            started_at=started_at,
            completed_at=completed_at,
            output_summary=output_summary,
        )


@dataclass(frozen=True)
class Finding:
    merge_sha: str
    head_sha: str
    context: str
    conclusion: str
    completed_at: str
    merged_at: str
    classification: str = "UNCLASSIFIED"
    producer_first_add_at: str = "UNAVAILABLE"
    required_applicability: str = "UNVERIFIED"

    def render(self) -> str:
        label = (
            self.classification
            if self.classification != "UNCLASSIFIED"
            else VIOLATION_TYPE
        )
        return (
            f"{label} {self.merge_sha} {self.context} "
            f"{self.conclusion} {self.completed_at} {self.merged_at}"
        )

    def as_failure(self) -> Failure:
        return Failure(
            key=make_failure_key(
                CHECKER,
                VIOLATION_TYPE,
                self.merge_sha,
                self.context,
                self.conclusion,
            ),
            evidence={
                "head_sha": self.head_sha,
                "completed_at": self.completed_at,
                "merged_at": self.merged_at,
            },
        )

    def to_dict(self) -> dict[str, str]:
        return {
            "type": VIOLATION_TYPE,
            "classification": self.classification,
            "raw_conclusion": self.conclusion,
            "producer_first_add_at": self.producer_first_add_at,
            "required_applicability": self.required_applicability,
            "merge_sha": self.merge_sha,
            "head_sha": self.head_sha,
            "context": self.context,
            "conclusion": self.conclusion,
            "completed_at": self.completed_at,
            "merged_at": self.merged_at,
        }


@dataclass(frozen=True)
class SupersessionFinding:
    merge_sha: str
    head_sha: str
    context: str
    earlier_run_id: int
    earlier_conclusion: str
    earlier_completed_at: str
    later_run_id: int
    later_conclusion: str
    later_completed_at: str
    earlier_input_identity: str
    later_input_identity: str
    merged_at: str

    @property
    def same_verified_input(self) -> bool:
        return (
            self.earlier_input_identity != "UNAVAILABLE"
            and self.later_input_identity != "UNAVAILABLE"
            and self.earlier_input_identity == self.later_input_identity
        )

    def render(self) -> str:
        return (
            f"{SUPERSESSION_TYPE} "
            f"merge_sha={self.merge_sha} "
            f"head_sha={self.head_sha} "
            f"context={json.dumps(self.context, ensure_ascii=False)} "
            f"earlier_run_id={self.earlier_run_id} "
            f"earlier_conclusion={self.earlier_conclusion} "
            f"earlier_completed_at={self.earlier_completed_at} "
            f"later_run_id={self.later_run_id} "
            f"later_conclusion={self.later_conclusion} "
            f"later_completed_at={self.later_completed_at} "
            f"earlier_input_identity={self.earlier_input_identity} "
            f"later_input_identity={self.later_input_identity} "
            f"same_verified_input={str(self.same_verified_input).lower()} "
            f"merged_at={self.merged_at}"
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "type": SUPERSESSION_TYPE,
            "merge_sha": self.merge_sha,
            "head_sha": self.head_sha,
            "context": self.context,
            "earlier_run_id": self.earlier_run_id,
            "earlier_conclusion": self.earlier_conclusion,
            "earlier_completed_at": self.earlier_completed_at,
            "later_run_id": self.later_run_id,
            "later_conclusion": self.later_conclusion,
            "later_completed_at": self.later_completed_at,
            "earlier_input_identity": self.earlier_input_identity,
            "later_input_identity": self.later_input_identity,
            "same_verified_input": self.same_verified_input,
            "merged_at": self.merged_at,
        }


class GitHubAPI:
    def __init__(
        self,
        token: str,
        repository: str = DEFAULT_REPOSITORY,
        timeout: float = 30.0,
    ) -> None:
        if not token:
            raise Incomplete("GITHUB_TOKEN is missing")
        if "/" not in repository:
            raise Incomplete(f"invalid repository: {repository!r}")
        self.token = token
        self.repository = repository
        self.timeout = timeout
        self.filtered_out_of_window = 0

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

        while True:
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

                if exc.code == 403 and "rate limit" in body.lower():
                    if rate_limit_retries < len(RATE_LIMIT_BACKOFF_SECONDS):
                        time.sleep(
                            RATE_LIMIT_BACKOFF_SECONDS[rate_limit_retries]
                        )
                        rate_limit_retries += 1
                        continue
                    raise Incomplete(
                        "GitHub API rate limit remained active after "
                        f"{rate_limit_retries} retries (HTTP 403): "
                        f"{body[:500]}"
                    ) from exc

                if 500 <= exc.code <= 599:
                    attempt = getattr(self, "_http_5xx_attempt", 0)
                    if attempt + 1 < MAX_ATTEMPTS:
                        self._http_5xx_attempt = attempt + 1
                        time.sleep(RETRY_BACKOFF_SECONDS[attempt])
                        continue
                    self._http_5xx_attempt = 0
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
                attempt = getattr(self, "_transport_attempt", 0)
                if attempt + 1 < MAX_ATTEMPTS:
                    self._transport_attempt = attempt + 1
                    time.sleep(RETRY_BACKOFF_SECONDS[attempt])
                    continue
                self._transport_attempt = 0
                raise Incomplete(
                    "GitHub API response was incomplete or transport failed "
                    f"after {MAX_ATTEMPTS} attempts: {exc}"
                ) from exc

            self._transport_attempt = 0
            self._http_5xx_attempt = 0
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
        pulls: list[dict[str, Any]] = []
        self.filtered_out_of_window = 0

        for item in items:
            number = item.get("number")
            if not isinstance(number, int) or isinstance(number, bool):
                raise Incomplete(
                    f"search result has invalid PR number: {item!r}"
                )
            detail = self.request(
                f"{API_ROOT}/repos/{self.repository}/pulls/{number}"
            )
            assert detail is not None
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

        encoded_path = urllib.parse.quote(path, safe="/")
        encoded_repository = urllib.parse.quote(self.repository, safe="/")
        url = (
            f"{API_ROOT}/repos/{encoded_repository}/contents/"
            f"{encoded_path}?ref={urllib.parse.quote(merge_sha, safe='')}"
        )
        payload = self.request(url, allow_not_found=True)

        if payload is None:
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

        return _parse_inventory_payload(inventory_payload)


def _validate_contexts(contexts: Any) -> tuple[str, ...]:
    if not isinstance(contexts, list) or not contexts:
        raise Incomplete(
            "required-context inventory has no non-empty contexts list"
        )
    if any(
        not isinstance(item, str) or not item.strip()
        for item in contexts
    ):
        raise Incomplete(
            "required-context inventory contains an invalid context"
        )
    if len(set(contexts)) != len(contexts):
        raise Incomplete(
            "required-context inventory contains duplicate contexts"
        )
    return tuple(contexts)


def _parse_inventory_payload(
    payload: Any,
) -> tuple[RequiredContextInventory, ...]:
    """Parse inventory intervals without merging or rewriting their semantics."""
    if not isinstance(payload, dict):
        raise Incomplete(
            "required-context inventory must be a JSON object"
        )

    if "contexts" in payload:
        contexts = _validate_contexts(payload.get("contexts"))
        return (
            RequiredContextInventory(
                effective_from=dt.datetime.min.replace(
                    tzinfo=dt.timezone.utc
                ),
                effective_until=None,
                contexts=contexts,
            ),
        )

    raw_inventories = payload.get("inventories")
    if not isinstance(raw_inventories, list) or not raw_inventories:
        raise Incomplete(
            "required-context inventory has no non-empty inventories list"
        )

    schema_version = payload.get("schema_version")
    if schema_version is not None and schema_version != "1":
        raise Incomplete(
            "unsupported required-context inventory schema_version: "
            f"{schema_version!r}"
        )

    inventories: list[RequiredContextInventory] = []

    for index, raw_inventory in enumerate(raw_inventories, start=1):
        if not isinstance(raw_inventory, dict):
            raise Incomplete(
                f"required-context inventory entry {index} must be an object"
            )

        effective_from = parse_timestamp(
            raw_inventory.get("effective_from")
        )
        effective_until_value = raw_inventory.get("effective_until")
        effective_until = (
            None
            if effective_until_value is None
            else parse_timestamp(effective_until_value)
        )

        if (
            effective_until is not None
            and effective_until <= effective_from
        ):
            raise Incomplete(
                f"required-context inventory entry {index} has an invalid "
                "effective interval"
            )

        contexts = _validate_contexts(raw_inventory.get("contexts"))
        inventories.append(
            RequiredContextInventory(
                effective_from=effective_from,
                effective_until=effective_until,
                contexts=contexts,
            )
        )

    return tuple(inventories)


def _required_contexts(
    path: str | None,
) -> tuple[RequiredContextInventory, ...]:
    """Load a local inventory document, retaining every declared interval."""
    if path is None:
        return (
            RequiredContextInventory(
                effective_from=dt.datetime.min.replace(
                    tzinfo=dt.timezone.utc
                ),
                effective_until=None,
                contexts=REQUIRED_CONTEXTS,
            ),
        )

    try:
        with open(path, "r", encoding="utf-8") as handle:
            payload = json.load(handle)
    except (OSError, json.JSONDecodeError) as exc:
        raise Incomplete(
            f"cannot read required-context inventory: {exc}"
        ) from exc

    return _parse_inventory_payload(payload)


def required_contexts_for_merge(
    inventories: Iterable[RequiredContextInventory],
    merged_at: dt.datetime,
) -> tuple[str, ...]:
    """Select the unique inventory active at merge time; never union fallback."""
    inventory_list = tuple(inventories)
    matches = [
        inventory
        for inventory in inventory_list
        if inventory.contains(merged_at)
    ]

    if len(matches) > 1:
        raise Incomplete(
            "required-context inventories overlap at "
            f"{isoformat_z(merged_at)}"
        )
    if len(matches) == 1:
        return matches[0].contexts

    raise Incomplete(
        "no required-context inventory is effective at "
        f"{isoformat_z(merged_at)}"
    )


def _pr_fields(
    pull: dict[str, Any],
) -> tuple[int, str, str, dt.datetime]:
    number = pull.get("number")
    merge_sha = pull.get("merge_commit_sha")
    head = pull.get("head")
    merged_at_value = pull.get("merged_at")

    if not isinstance(number, int) or isinstance(number, bool):
        raise Incomplete(f"PR has invalid number: {pull!r}")
    if not isinstance(merge_sha, str) or not SHA_RE.fullmatch(merge_sha):
        raise Incomplete(f"PR #{number} has invalid merge_commit_sha")
    if not isinstance(head, dict):
        raise Incomplete(f"PR #{number} has no head object")

    head_sha = head.get("sha")
    if not isinstance(head_sha, str) or not SHA_RE.fullmatch(head_sha):
        raise Incomplete(f"PR #{number} has invalid head.sha")

    merged_at = parse_timestamp(merged_at_value)
    return number, merge_sha, head_sha, merged_at


def select_latest_runs(
    runs: Iterable[CheckRun],
    merged_at: dt.datetime,
) -> dict[str, CheckRun]:
    """Select the latest eligible run per context deterministically."""
    candidates: dict[str, list[tuple[dt.datetime, CheckRun]]] = {}

    for run in runs:
        if run.status != "completed":
            continue
        if run.completed_at is None:
            raise Incomplete(
                f"completed run has no completed_at for context {run.name!r}"
            )

        completed_at = parse_timestamp(run.completed_at)
        if completed_at > merged_at:
            continue
        if run.conclusion is None:
            raise Incomplete(
                f"completed run has no conclusion for context {run.name!r}"
            )

        candidates.setdefault(run.name, []).append((completed_at, run))

    selected: dict[str, CheckRun] = {}

    for context, entries in candidates.items():
        latest_time = max(timestamp for timestamp, _ in entries)
        latest_runs = [
            run for timestamp, run in entries
            if timestamp == latest_time
        ]

        conclusions = {run.conclusion for run in latest_runs}
        if len(conclusions) != 1:
            details = [
                {
                    "id": run.run_id,
                    "conclusion": run.conclusion,
                    "completed_at": run.completed_at,
                }
                for run in sorted(
                    latest_runs,
                    key=lambda item: item.run_id,
                )
            ]
            raise Incomplete(
                f"PR has ambiguous latest runs for context {context!r}: "
                f"{json.dumps(details, ensure_ascii=False, sort_keys=True)}"
            )

        selected[context] = max(
            latest_runs,
            key=lambda item: item.run_id,
        )

    return selected


def input_identity(run: CheckRun) -> str:
    """Extract the unique, strictly formatted gate input identity."""
    summary = run.output_summary
    if summary is None:
        return "UNAVAILABLE"

    matching_lines = [
        line.strip()
        for line in summary.splitlines()
        if INPUT_IDENTITY_MARKER in line
    ]

    if not matching_lines:
        return "UNAVAILABLE"
    if len(matching_lines) != 1:
        raise Incomplete(
            f"check run {run.run_id} has duplicate input identity markers"
        )

    match = INPUT_IDENTITY_RE.fullmatch(matching_lines[0])
    if match is None:
        raise Incomplete(
            f"check run {run.run_id} has a malformed input identity marker"
        )

    return match.group(1)


def supersession_findings_for_pull(
    pull: dict[str, Any],
    raw_runs: Iterable[dict[str, Any]],
    required_contexts: Iterable[str],
) -> list[SupersessionFinding]:
    """Report every pre-merge failure followed by its first later success."""
    _, merge_sha, head_sha, merged_at = _pr_fields(pull)
    runs = [CheckRun.from_api(item) for item in raw_runs]
    required = set(required_contexts)
    candidates: dict[str, list[tuple[dt.datetime, CheckRun]]] = {}

    for run in runs:
        if run.name not in required or run.status != "completed":
            continue
        if run.completed_at is None:
            raise Incomplete(
                f"completed run has no completed_at for context {run.name!r}"
            )
        if run.conclusion is None:
            raise Incomplete(
                f"completed run has no conclusion for context {run.name!r}"
            )

        completed_at = parse_timestamp(run.completed_at)
        if completed_at > merged_at:
            continue

        input_identity(run)
        candidates.setdefault(run.name, []).append(
            (completed_at, run)
        )

    events: list[SupersessionFinding] = []

    for context, entries in candidates.items():
        ordered = sorted(
            entries,
            key=lambda entry: (entry[0], entry[1].run_id),
        )

        for index, (earlier_at, earlier_run) in enumerate(ordered):
            if earlier_run.conclusion == "success":
                continue

            later = next(
                (
                    (later_at, later_run)
                    for later_at, later_run in ordered[index + 1:]
                    if later_run.conclusion == "success"
                ),
                None,
            )

            if later is None:
                continue

            later_at, later_run = later
            events.append(
                SupersessionFinding(
                    merge_sha=merge_sha,
                    head_sha=head_sha,
                    context=context,
                    earlier_run_id=earlier_run.run_id,
                    earlier_conclusion=earlier_run.conclusion,
                    earlier_completed_at=isoformat_z(earlier_at),
                    later_run_id=later_run.run_id,
                    later_conclusion=later_run.conclusion,
                    later_completed_at=isoformat_z(later_at),
                    earlier_input_identity=input_identity(earlier_run),
                    later_input_identity=input_identity(later_run),
                    merged_at=isoformat_z(merged_at),
                )
            )

    return events


def findings_for_pull(
    pull: dict[str, Any],
    raw_runs: Iterable[dict[str, Any]],
    required_contexts: Iterable[str],
) -> list[Finding]:
    _, merge_sha, head_sha, merged_at = _pr_fields(pull)
    runs = [CheckRun.from_api(item) for item in raw_runs]
    latest = select_latest_runs(runs, merged_at)

    findings: list[Finding] = []

    for context in required_contexts:
        run = latest.get(context)

        if run is None:
            findings.append(
                Finding(
                    merge_sha=merge_sha,
                    head_sha=head_sha,
                    context=context,
                    conclusion="MISSING",
                    completed_at="MISSING",
                    merged_at=isoformat_z(merged_at),
                )
            )
        elif run.conclusion != "success":
            assert run.completed_at is not None
            findings.append(
                Finding(
                    merge_sha=merge_sha,
                    head_sha=head_sha,
                    context=context,
                    conclusion=run.conclusion,
                    completed_at=isoformat_z(
                        parse_timestamp(run.completed_at)
                    ),
                    merged_at=isoformat_z(merged_at),
                )
            )

    return findings


def load_baseline(path: str | None) -> list[Failure]:
    if path is None:
        return []

    try:
        with open(path, "r", encoding="utf-8") as handle:
            lines = handle.readlines()
    except OSError as exc:
        raise Incomplete(f"cannot read baseline: {exc}") from exc

    failures: list[Failure] = []

    for line_number, raw_line in enumerate(lines, start=1):
        line = raw_line.rstrip("\r\n")
        if not line or line.startswith("#"):
            continue

        parts = line.split(" ", 2)
        if len(parts) != 3 or parts[0] != VIOLATION_TYPE:
            raise Incomplete(
                f"invalid baseline line {line_number}: {line!r}"
            )

        merge_sha = parts[1]
        tail = parts[2].rsplit(" ", 3)
        if len(tail) != 4:
            raise Incomplete(
                f"invalid baseline line {line_number}: {line!r}"
            )

        context, conclusion, completed_at, merged_at = tail

        if not SHA_RE.fullmatch(merge_sha):
            raise Incomplete(
                f"invalid baseline merge SHA on line {line_number}"
            )
        if not context.strip() or not conclusion.strip():
            raise Incomplete(
                f"invalid baseline identity on line {line_number}"
            )

        failures.append(
            Failure(
                key=make_failure_key(
                    CHECKER,
                    VIOLATION_TYPE,
                    merge_sha,
                    context,
                    conclusion,
                ),
                evidence={
                    "completed_at": completed_at,
                    "merged_at": merged_at,
                },
            )
        )

    return failures


def load_context_producers(
    path: str | None,
) -> dict[str, dict[str, Any]]:
    """Load and validate the context -> workflow producer registry."""
    if path is None:
        raise Incomplete("context-producers registry path is required")

    try:
        with open(path, "r", encoding="utf-8") as handle:
            payload = json.load(handle)
    except (OSError, json.JSONDecodeError) as exc:
        raise Incomplete(
            f"cannot read context-producers registry: {exc}"
        ) from exc

    if not isinstance(payload, dict):
        raise Incomplete(
            "context-producers registry must be a JSON object"
        )

    if payload.get("schema_version") != "1":
        raise Incomplete(
            "unsupported context-producers schema_version: "
            f"{payload.get('schema_version')!r}"
        )

    raw_producers = payload.get("producers")
    if not isinstance(raw_producers, list) or not raw_producers:
        raise Incomplete(
            "context-producers registry has no non-empty producers list"
        )

    producers: dict[str, dict[str, Any]] = {}

    required_string_fields = (
        "context",
        "workflow",
        "workflow_name",
        "producer_kind",
        "producer_name",
        "producer_display_name",
        "first_add_commit",
        "first_add_at",
        "evidence",
    )

    allowed_producer_kinds = {"job", "job-or-step"}

    for index, raw in enumerate(raw_producers, start=1):
        if not isinstance(raw, dict):
            raise Incomplete(
                f"context producer entry {index} must be an object"
            )

        for field in required_string_fields:
            value = raw.get(field)
            if not isinstance(value, str) or not value.strip():
                raise Incomplete(
                    f"context producer entry {index} has invalid {field}"
                )

        context = raw["context"]
        if context in producers:
            raise Incomplete(
                "context-producers registry has duplicate context: "
                f"{context!r}"
            )

        workflow = raw["workflow"]
        if (
            not workflow.startswith(".github/workflows/")
            or not workflow.endswith((".yml", ".yaml"))
            or ".." in workflow.split("/")
        ):
            raise Incomplete(
                f"context producer entry {index} has invalid workflow path"
            )

        if raw["producer_kind"] not in allowed_producer_kinds:
            raise Incomplete(
                f"context producer entry {index} has invalid producer_kind: "
                f"{raw['producer_kind']!r}"
            )

        if not SHA_RE.fullmatch(raw["first_add_commit"]):
            raise Incomplete(
                f"context producer entry {index} has invalid "
                "first_add_commit"
            )

        first_add_at = parse_timestamp(raw["first_add_at"])
        if isoformat_z(first_add_at) != raw["first_add_at"]:
            raise Incomplete(
                f"context producer entry {index} first_add_at must be "
                "canonical UTC ISO8601 ending in Z"
            )

        producers[context] = dict(raw)

    return producers


def classify_finding(
    finding: Finding,
    producers: dict[str, dict[str, str]],
    *,
    required_applicability_verified: bool,
) -> str:
    if not isinstance(required_applicability_verified, bool):
        raise Incomplete(
            "required_applicability_verified must be a boolean"
        )

    producer = producers.get(finding.context)
    if producer is None:
        return CLASSIFICATION_UNVERIFIABLE_PRODUCER

    first_add_at = parse_timestamp(producer["first_add_at"])
    merged_at = parse_timestamp(finding.merged_at)

    if merged_at < first_add_at:
        return CLASSIFICATION_NOT_YET_INTRODUCED

    if not required_applicability_verified:
        return CLASSIFICATION_UNVERIFIABLE_REQUIRED

    if finding.conclusion == "MISSING":
        return CLASSIFICATION_MISSING

    return CLASSIFICATION_RED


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
        "--required-contexts",
        default=DEFAULT_REQUIRED_CONTEXTS,
        help=(
            "repository path to the required-context inventory, "
            "resolved in each PR merge commit tree"
        ),
    )
    parser.add_argument(
        "--context-producers",
        default=DEFAULT_CONTEXT_PRODUCERS,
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
    return [
        finding
        for finding in findings
        if (
            finding.classification == CLASSIFICATION_RED
            and finding.conclusion != "MISSING"
        )
    ]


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
        if (
            finding.classification == CLASSIFICATION_RED
            and finding.conclusion != "MISSING"
            and finding.as_failure().key in new_keys
        )
    ]

    missing_count = sum(
        finding.conclusion == "MISSING"
        for finding in findings
    )
    missing_required_check_count = sum(
        finding.classification == CLASSIFICATION_MISSING
        for finding in findings
    )
    not_yet_introduced_count = sum(
        finding.classification == CLASSIFICATION_NOT_YET_INTRODUCED
        for finding in findings
    )
    unverifiable_producer_count = sum(
        finding.classification == CLASSIFICATION_UNVERIFIABLE_PRODUCER
        for finding in findings
    )
    unverifiable_required_applicability_count = sum(
        finding.classification == CLASSIFICATION_UNVERIFIABLE_REQUIRED
        for finding in findings
    )
    red_count = sum(
        finding.classification == CLASSIFICATION_RED
        for finding in findings
    )

    return {
        "schema_version": 1,
        "checker": CHECKER,
        "repository": repository,
        "since": isoformat_z(since),
        "until": isoformat_z(until),
        "limit": limit,
        "finding_count": len(findings),
        "red_count": red_count,
        "missing_required_check_count": missing_required_check_count,
        "not_yet_introduced_count": not_yet_introduced_count,
        "unverifiable_producer_count": unverifiable_producer_count,
        "unverifiable_required_applicability_count": (
            unverifiable_required_applicability_count
        ),
        "missing_count": missing_count,
        "baselined_count": baselined_count,
        "new_finding_count": len(new_findings),
        "filtered_out_of_window": filtered_out_of_window,
        "findings": [
            finding.to_dict()
            for finding in findings
        ],
        "new_findings": [
            finding.to_dict()
            for finding in new_findings
        ],
        "supersession_count": len(supersessions),
        "supersessions": [
            event.to_dict()
            for event in supersessions
        ],
        "unrecorded_inventory_count": len(unrecorded_inventories),
        "unrecorded_inventories": unrecorded_inventories,
    }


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
            raise Incomplete(
                "--commit may only be used with --diff-base"
            )

        until = (
            parse_timestamp(args.until)
            if args.until
            else utc_now()
        )
        since = (
            parse_timestamp(args.since)
            if args.since
            else until - dt.timedelta(days=args.days)
        )

        if since > until:
            raise Incomplete("--since is later than --until")

        baseline = load_baseline(args.baseline)
        token = args.token or os.environ.get(args.token_env)
        api = GitHubAPI(token or "", args.repository)
        context_producers = load_context_producers(args.context_producers)

        pulls = api.merged_pull_requests(
            since,
            until,
            limit=args.limit,
        )

        observed: list[Finding] = []
        supersessions: list[SupersessionFinding] = []
        unrecorded_inventories: list[dict[str, str]] = []

        # Inventory content is immutable for a merge SHA. Keep the complete
        # interval tuple in the cache; select the active interval per PR.
        inventory_cache: dict[
            str,
            tuple[RequiredContextInventory, ...] | None,
        ] = {}

        for pull_item in pulls:
            number, merge_sha, head_sha, merged_at = _pr_fields(
                pull_item
            )

            try:
                if merge_sha not in inventory_cache:
                    inventory_cache[merge_sha] = (
                        api.required_contexts_at(
                            args.required_contexts,
                            merge_sha,
                        )
                    )

                inventories = inventory_cache[merge_sha]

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

                contexts = required_contexts_for_merge(
                    inventories,
                    merged_at,
                )

                check_runs = api.check_runs_for_head(head_sha)

                pull_findings = findings_for_pull(
                    pull_item,
                    check_runs,
                    contexts,
                )

                for finding in pull_findings:
                    producer = context_producers.get(finding.context)

                    # The merge-tree inventory proves that this context was
                    # listed in the repository's required-context inventory
                    # at merge time. It does not prove historical
                    # branch-protection or ruleset enforcement. Keep this
                    # False until an authoritative historical enforcement
                    # source is wired in.
                    applicability_verified = False

                    classification = classify_finding(
                        finding,
                        context_producers,
                        required_applicability_verified=applicability_verified,
                    )

                    observed.append(
                        replace(
                            finding,
                            classification=classification,
                            producer_first_add_at=(
                                "UNAVAILABLE"
                                if producer is None
                                else producer["first_add_at"]
                            ),
                            required_applicability=(
                                "UNVERIFIED"
                                if not applicability_verified
                                else "VERIFIED"
                            ),
                        )
                    )

                supersessions.extend(
                    supersession_findings_for_pull(
                        pull_item,
                        check_runs,
                        contexts,
                    )
                )

            except Incomplete as exc:
                raise Incomplete(
                    f"PR #{number}: {exc}"
                ) from exc

        # MISSING remains observable but is deliberately outside the ratchet.
        # Supersession events and unrecorded inventories are observational.
        red_observed = _red_findings(observed)

        unverifiable_producer_count = sum(
            finding.classification == CLASSIFICATION_UNVERIFIABLE_PRODUCER
            for finding in observed
        )
        unverifiable_applicability_count = sum(
            finding.classification == CLASSIFICATION_UNVERIFIABLE_REQUIRED
            for finding in observed
        )
        has_unverifiable_evidence = (
            unverifiable_producer_count > 0
            or unverifiable_applicability_count > 0
        )

        red_baseline = [
            failure
            for failure in baseline
            if failure.key.subject[2] != "MISSING"
        ]

        new_failures = compare_failure_sets(
            red_baseline,
            [
                finding.as_failure()
                for finding in red_observed
            ],
        )

        baselined_count = (
            len(red_observed) - len(new_failures)
        )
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

            print(f"red_count={len(red_observed)}")
            print(
                "missing_required_check_count="
                f"{sum(f.classification == CLASSIFICATION_MISSING for f in observed)}"
            )
            print(
                "not_yet_introduced_count="
                f"{sum(f.classification == CLASSIFICATION_NOT_YET_INTRODUCED for f in observed)}"
            )
            print(
                "unverifiable_producer_count="
                f"{unverifiable_producer_count}"
            )
            print(
                "unverifiable_required_applicability_count="
                f"{unverifiable_applicability_count}"
            )
            print(
                f"unrecorded_inventory_count={len(unrecorded_inventories)}"
            )

        if unrecorded_inventories or has_unverifiable_evidence:
            return 2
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
