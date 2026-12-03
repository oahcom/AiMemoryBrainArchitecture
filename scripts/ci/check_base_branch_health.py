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

Judgment semantics (CONTRACT_VERSION 2) separate four things that the first
version conflated:

    SUCCESS      completed and conclusion in {success, neutral, skipped}
    FAILURE      completed and failed for a real reason -> violation, and the
                 only state a dated exemption can cover
    CANCELLED    cancelled by concurrency; not evidence of a red check. It is
                 also not evidence of a green one: without a same-SHA healthy
                 successor the commit cannot be certified (INCOMPLETE)
    MISSING      a registered context produced no run on this commit. Only
                 PATH_FILTERED is benign, and only when this commit's own
                 workflow push paths and changed files prove it
    UNRUNNABLE   the check ran but could not do its job: its annotations show
                 a GitHub API permission denial (HTTP 403 / "Resource not
                 accessible by integration"). Not a red check, not certifiable
    INCOMPLETE   pending, missing evidence, or truncated evidence

Every state is printed. Nothing is silently absorbed.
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


CONTRACT_VERSION = "2"
HEALTHY_CONCLUSIONS = {"success", "neutral", "skipped"}
REQUIRED_ALLOWLIST_FIELDS = {
    "context",
    "reason",
    "work_item_id",
    "expires_on",
}
ALLOWLIST_TOP_LEVEL_KEYS = {"version", "contexts", "entries"}
REQUIRED_CONTEXT_FIELDS = {"workflow", "job"}
WORKFLOW_PATH_RE = re.compile(
    r"^\.github/workflows/[A-Za-z0-9._-]+\.ya?ml$"
)
DEFAULT_WAIT_SECONDS = 480
POLL_INTERVAL_SECONDS = 15
ANNOTATION_PAGE_SIZE = 100
ANNOTATION_MAX_PAGES = 5
ANNOTATION_MAX_RUNS = 25
COMMIT_FILES_TRUNCATION = 300

# A 403 inside a check's own annotations means the check could not do its job.
PERMISSION_DENIAL_MARKERS = (
    "resource not accessible by integration",
    "github api access forbidden",
    "http 403",
    "403 forbidden",
)

# A rate-limited 403 is a transient observation gap, not a broken check.
RATE_LIMIT_MARKERS = ("rate limit",)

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
) -> tuple[
    list[dict[str, Any]],
    dict[str, dict[str, str]],
    str | None,
]:
    try:
        with open(path, "r", encoding="utf-8") as handle:
            document = yaml.safe_load(handle)
    except (OSError, UnicodeError, yaml.YAMLError) as exc:
        return [], {}, f"allowlist unreadable or malformed: {exc}"

    if not isinstance(document, dict):
        return [], {}, "allowlist must be a YAML mapping"

    if set(document) != ALLOWLIST_TOP_LEVEL_KEYS:
        return [], {}, (
            "allowlist must contain exactly version, contexts and entries"
        )

    if document["version"] != 2:
        return [], {}, "allowlist version must be 2"

    contexts, contexts_error = _validate_contexts(document["contexts"])
    if contexts_error:
        return [], {}, contexts_error

    entries = document["entries"]
    if not isinstance(entries, list):
        return [], {}, "allowlist entries must be a list"

    validated: list[dict[str, Any]] = []

    for index, entry in enumerate(entries):
        if not isinstance(entry, dict):
            return [], {}, f"allowlist entry {index} must be a mapping"

        if set(entry) != REQUIRED_ALLOWLIST_FIELDS:
            return [], {}, (
                f"allowlist entry {index} must contain exactly "
                "context, reason, work_item_id, expires_on"
            )

        for field in REQUIRED_ALLOWLIST_FIELDS - {"expires_on"}:
            if not isinstance(entry[field], str) or not entry[field].strip():
                return [], {}, (
                    f"allowlist entry {index} has an invalid {field}"
                )

        expires_on = entry["expires_on"]
        if (
            not isinstance(expires_on, str)
            or re.fullmatch(r"\d{4}-\d{2}-\d{2}", expires_on) is None
        ):
            return [], {}, (
                f"allowlist entry {index} has a non-YYYY-MM-DD expires_on"
            )

        try:
            dt.date.fromisoformat(expires_on)
        except ValueError:
            return [], {}, (
                f"allowlist entry {index} has an invalid expires_on date"
            )

        validated.append(entry)

    return validated, contexts, None


def _validate_contexts(
    raw: object,
) -> tuple[dict[str, dict[str, str]], str | None]:
    if not isinstance(raw, dict):
        return {}, "allowlist contexts must be a YAML mapping"

    validated: dict[str, dict[str, str]] = {}

    for name, spec in raw.items():
        if not isinstance(name, str) or not name.strip():
            return {}, "allowlist context name must be a non-empty string"

        if not isinstance(spec, dict) or set(spec) != REQUIRED_CONTEXT_FIELDS:
            return {}, (
                f"context {name} must contain exactly workflow and job"
            )

        workflow = spec["workflow"]
        job = spec["job"]

        if not isinstance(workflow, str) or WORKFLOW_PATH_RE.fullmatch(
            workflow
        ) is None:
            return {}, (
                f"context {name} has an invalid workflow path"
            )

        if not isinstance(job, str) or not job.strip():
            return {}, f"context {name} has an invalid job"

        validated[name] = {"workflow": workflow, "job": job}

    return validated, None


def _validate_check_runs_payload(
    payload: object,
) -> list[dict[str, Any]]:
    """Return the check runs of a complete observation or raise.

    A payload that cannot prove its own completeness (missing `total_count`,
    empty list, `total_count` larger than the returned rows) is not evidence
    of a healthy or unhealthy base; it is an incomplete observation.
    """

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


def _api_headers() -> dict[str, str]:
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    return headers


def _api_url() -> str:
    return os.environ.get(
        "GITHUB_API_URL",
        "https://api.github.com",
    ).rstrip("/")


def _fetch_json(url: str, context: str) -> object:
    fetcher = HTTP_FETCHER or _default_http_fetcher

    try:
        status, body = fetcher(url, _api_headers(), context, 30)
    except Exception as exc:
        raise IncompleteVerdict(
            "HTTP_UNAVAILABLE",
            _safe_detail(exc),
        ) from exc

    if status != 200:
        raise IncompleteVerdict("HTTP_STATUS_INVALID", str(status))

    try:
        return json.loads(body)
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise IncompleteVerdict(
            "HTTP_UNPARSEABLE",
            _safe_detail(exc),
        ) from exc


def _fetch_check_runs(
    repo: str,
    base_sha: str,
) -> list[dict[str, Any]]:
    url = (
        f"{_api_url()}/repos/{repo}/commits/{base_sha}"
        "/check-runs?filter=latest&per_page=100"
    )

    fetcher = HTTP_FETCHER or _default_http_fetcher
    retry_delays = (5, 15, 45)

    for attempt in range(4):
        try:
            status, body = fetcher(
                url,
                _api_headers(),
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

        return _validate_check_runs_payload(payload)

    raise IncompleteVerdict("RATE_LIMITED", "exhausted_retries")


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


def _classify(run: dict[str, Any]) -> str:
    if run.get("status") != "completed":
        return "INCOMPLETE"

    conclusion = run.get("conclusion")

    if conclusion == "cancelled":
        return "CANCELLED"

    if conclusion in HEALTHY_CONCLUSIONS:
        return "SUCCESS"

    return "FAILURE"


def _run_unhealthy_label(run: dict[str, Any]) -> str:
    conclusion = run.get("conclusion")
    return str(conclusion) if conclusion is not None else "null"


def _annotation_text(annotation: object) -> str:
    if not isinstance(annotation, dict):
        return ""

    return " ".join(
        str(annotation.get(field) or "")
        for field in ("title", "message", "raw_details")
    ).lower()


def _annotations_have(
    annotations: list[Any],
    markers: tuple[str, ...],
) -> bool:
    return any(
        marker in _annotation_text(annotation)
        for annotation in annotations
        for marker in markers
    )


def _annotation_page_url(run: dict[str, Any], page: int) -> str | None:
    url = run.get("url")
    if not isinstance(url, str) or not url:
        return None

    base = url.split("?", 1)[0]
    return (
        f"{base}/annotations"
        f"?per_page={ANNOTATION_PAGE_SIZE}&page={page}"
    )


def _fetch_annotations(run: dict[str, Any]) -> list[Any] | None:
    """Return every annotation, or None when completeness cannot be proven."""

    collected: list[Any] = []

    for page in range(1, ANNOTATION_MAX_PAGES + 1):
        url = _annotation_page_url(run, page)
        if url is None:
            return None

        try:
            payload = _fetch_json(url, "base-branch-health-annotations")
        except IncompleteVerdict:
            return None

        if not isinstance(payload, list):
            return None

        collected.extend(payload)

        if len(payload) < ANNOTATION_PAGE_SIZE:
            return collected

    return None


def _attach_annotations(
    check_runs: list[dict[str, Any]],
    offline: bool,
) -> None:
    """Attach annotations evidence to every completed non-green run."""

    fetched = 0

    for run in check_runs:
        if _classify(run) not in {"FAILURE", "UNRUNNABLE"}:
            continue

        if offline:
            annotations = run.get("annotations")
            complete = run.get("annotations_complete") is True
            if complete and isinstance(annotations, list):
                run["_annotations"] = annotations
            else:
                run["_annotations"] = None
            continue

        if fetched >= ANNOTATION_MAX_RUNS:
            run["_annotations"] = None
            continue

        fetched += 1
        run["_annotations"] = _fetch_annotations(run)


def _load_changed_files(
    path: str,
    base_sha: str,
) -> set[str] | None:
    try:
        with open(path, "r", encoding="utf-8") as handle:
            payload = json.load(handle)
    except (OSError, json.JSONDecodeError, UnicodeError) as exc:
        raise IncompleteVerdict(
            "CHANGED_FILES_UNPARSEABLE",
            _safe_detail(exc),
        ) from exc

    if not isinstance(payload, dict):
        raise IncompleteVerdict(
            "CHANGED_FILES_INVALID",
            "payload_must_be_object",
        )

    if payload.get("base_sha") != base_sha:
        raise IncompleteVerdict(
            "CHANGED_FILES_BASE_SHA_MISMATCH",
            _safe_detail(payload.get("base_sha")),
        )

    files = payload.get("files")
    if not isinstance(files, list):
        raise IncompleteVerdict(
            "CHANGED_FILES_INVALID",
            "files_must_be_list",
        )

    if payload.get("truncated") is True:
        return None

    validated: set[str] = set()

    for item in files:
        if not isinstance(item, str) or not item:
            raise IncompleteVerdict(
                "CHANGED_FILES_INVALID",
                "file_must_be_non_empty_string",
            )

        if (
            item.startswith("/")
            or item.startswith("\\")
            or re.match(r"^[A-Za-z]:", item)
            or ".." in item.split("/")
        ):
            raise IncompleteVerdict(
                "CHANGED_FILES_INVALID",
                "path_must_be_repo_relative",
            )

        validated.add(item)

    return validated


def _fetch_changed_files(
    repo: str,
    base_sha: str,
) -> set[str] | None:
    payload = _fetch_json(
        f"{_api_url()}/repos/{repo}/commits/{base_sha}",
        "base-branch-health-commit",
    )

    if not isinstance(payload, dict):
        raise IncompleteVerdict(
            "CHANGED_FILES_INVALID",
            "payload_must_be_object",
        )

    files = payload.get("files")
    if not isinstance(files, list):
        return None

    if len(files) >= COMMIT_FILES_TRUNCATION:
        return None

    return {
        entry["filename"]
        for entry in files
        if isinstance(entry, dict)
        and isinstance(entry.get("filename"), str)
    }


def _load_workflow_doc(
    workflows_dir: str,
    workflow: str,
) -> dict[str, Any] | None:
    path = os.path.join(workflows_dir, os.path.basename(workflow))

    try:
        with open(path, "r", encoding="utf-8") as handle:
            document = yaml.safe_load(handle)
    except (OSError, UnicodeError, yaml.YAMLError):
        return None

    return document if isinstance(document, dict) else None


def _workflow_on(document: dict[str, Any]) -> object:
    if True in document:
        return document[True]
    return document.get("on")


def _push_trigger(document: dict[str, Any]) -> dict[str, Any] | None:
    on = _workflow_on(document)

    if isinstance(on, str):
        return {} if on == "push" else None

    if isinstance(on, list):
        return {} if "push" in on else None

    if isinstance(on, dict):
        push = on.get("push")
        if push is None:
            return None
        return push if isinstance(push, dict) else {}

    return None


class UnsupportedGlob(Exception):
    """A path pattern that this checker refuses to guess about."""


def _glob_to_regex(pattern: str) -> str:
    if "[" in pattern or "]" in pattern or "{" in pattern or "}" in pattern:
        raise UnsupportedGlob(pattern)

    if "\\" in pattern:
        raise UnsupportedGlob(pattern)

    out: list[str] = []

    index = 0
    while index < len(pattern):
        char = pattern[index]

        if char == "*":
            if pattern[index:index + 2] == "**":
                out.append(".*")
                index += 2
                continue
            out.append("[^/]*")
            index += 1
            continue

        if char == "?":
            out.append("[^/]")
            index += 1
            continue

        out.append(re.escape(char))
        index += 1

    return "^" + "".join(out) + "$"


def _paths_match(patterns: list[str], path: str) -> bool:
    matched = False

    for pattern in patterns:
        if not isinstance(pattern, str) or not pattern:
            raise UnsupportedGlob(str(pattern))

        negated = pattern.startswith("!")
        if negated:
            pattern = pattern[1:]

        if re.fullmatch(_glob_to_regex(pattern), path):
            matched = not negated

    return matched


def _trigger_paths(trigger: dict[str, Any]) -> tuple[list[str], list[str]]:
    paths = trigger.get("paths") or []
    ignore = trigger.get("paths-ignore") or []

    if not isinstance(paths, list) or not isinstance(ignore, list):
        raise UnsupportedGlob("paths_must_be_list")

    return paths, ignore


def _branches_include_main(trigger: dict[str, Any]) -> bool:
    branches = trigger.get("branches")

    if branches is None:
        return True

    if not isinstance(branches, list):
        raise UnsupportedGlob("branches_must_be_list")

    return any(
        isinstance(branch, str)
        and re.fullmatch(_glob_to_regex(branch), "main") is not None
        for branch in branches
    )


def _missing_kind(
    spec: dict[str, str],
    changed_paths: set[str] | None,
    workflows_dir: str,
) -> str:
    """Return PATH_FILTERED, REQUIRED_BUT_ABSENT, or UNKNOWN."""

    document = _load_workflow_doc(workflows_dir, spec["workflow"])
    if document is None:
        return "UNKNOWN"

    jobs = document.get("jobs")
    if not isinstance(jobs, dict) or spec["job"] not in jobs:
        return "UNKNOWN"

    trigger = _push_trigger(document)
    if trigger is None:
        return "REQUIRED_BUT_ABSENT"

    if changed_paths is None:
        return "UNKNOWN"

    try:
        if not _branches_include_main(trigger):
            return "PATH_FILTERED"

        paths, ignore = _trigger_paths(trigger)

        if paths and not any(
            _paths_match(paths, path) for path in changed_paths
        ):
            return "PATH_FILTERED"

        if ignore and not any(
            not _paths_match(ignore, path) for path in changed_paths
        ):
            return "PATH_FILTERED"
    except UnsupportedGlob:
        return "UNKNOWN"

    return "REQUIRED_BUT_ABSENT"


def _evaluate(
    check_runs: list[dict[str, Any]],
    entries: list[dict[str, Any]],
    contexts: dict[str, dict[str, str]],
    base_sha: str,
    today: dt.date,
    changed_paths: set[str] | None,
    workflows_dir: str,
) -> int:
    if _has_pending_runs(check_runs):
        return _incomplete("CHECK_RUNS_NOT_COMPLETED", "pending_status")

    unresolved = 0
    violations = 0

    by_name: dict[str, list[dict[str, Any]]] = {}
    for run in check_runs:
        name = run.get("name")
        if isinstance(name, str) and name:
            by_name.setdefault(name, []).append(run)

    states: dict[str, str] = {}

    for name, runs in by_name.items():
        runs = sorted(
            runs,
            key=lambda run: (
                str(run.get("started_at") or ""),
                str(run.get("id") or ""),
            ),
        )

        for superseded in runs[:-1]:
            if superseded.get("conclusion") == "cancelled":
                print(
                    "CANCELLED_BASE "
                    f"{name} "
                    f"{_completed_at(superseded)} "
                    "SUPERSEDED_BY_SAME_SHA_RUN"
                )

        run = runs[-1]
        state = _classify(run)
        states[name] = state

        if state == "SUCCESS":
            continue

        if state == "CANCELLED":
            print(
                "CANCELLED_BASE "
                f"{name} {_completed_at(run)} NO_SUCCESSOR_EVIDENCE"
            )
            unresolved += 1
            continue

        if state == "INCOMPLETE":
            print(
                "BASE_BRANCH_HEALTH INCOMPLETE "
                f"CHECK_RUNS_NOT_COMPLETED {name}"
            )
            unresolved += 1
            continue

        annotations = run.get("_annotations")
        run_id = run.get("id")

        if not isinstance(annotations, list):
            print(
                "UNHEALTHY_BASE "
                f"{_run_unhealthy_label(run)} {name} {_completed_at(run)}"
            )
            print(
                "BASE_BRANCH_HEALTH INCOMPLETE ANNOTATIONS_UNAVAILABLE "
                f"{_safe_detail(run_id)}"
            )
            unresolved += 1
            continue

        if _annotations_have(annotations, RATE_LIMIT_MARKERS):
            print(
                "BASE_BRANCH_HEALTH INCOMPLETE ANNOTATIONS_RATE_LIMITED "
                f"{_safe_detail(run_id)}"
            )
            unresolved += 1
            continue

        if _annotations_have(annotations, PERMISSION_DENIAL_MARKERS):
            print(
                "UNRUNNABLE_BASE "
                f"{name} GITHUB_API_PERMISSION_DENIED "
                f"{_safe_detail(run_id)}"
            )
            unresolved += 1
            continue

        print(
            "UNHEALTHY_BASE "
            f"{_run_unhealthy_label(run)} {name} {_completed_at(run)}"
        )

    for name, spec in contexts.items():
        if name in states:
            continue

        kind = _missing_kind(spec, changed_paths, workflows_dir)

        if kind == "PATH_FILTERED":
            print(
                f"MISSING_BASE {name} PATH_FILTERED {spec['workflow']}"
            )
            continue

        if kind == "REQUIRED_BUT_ABSENT":
            print(
                f"MISSING_BASE {name} REQUIRED_BUT_ABSENT {spec['workflow']}"
            )
            violations += 1
            continue

        print(
            "BASE_BRANCH_HEALTH INCOMPLETE "
            f"MISSING_EVIDENCE_UNAVAILABLE {name}"
        )
        unresolved += 1

    exempted: set[str] = set()

    for entry in entries:
        context = entry["context"]
        expires_on = dt.date.fromisoformat(entry["expires_on"])
        state = states.get(context)

        if expires_on < today:
            print(
                "EXPIRED_BASE_HEALTH_EXEMPTION "
                f"{context} {entry['expires_on']}"
            )
            violations += 1
            continue

        if state == "SUCCESS":
            print(
                "STALE_BASE_HEALTH_EXEMPTION "
                f"{context} {entry['expires_on']}"
            )
            violations += 1
            continue

        if state == "FAILURE":
            print(f"EXEMPTED_BASE {context} {entry['expires_on']}")
            exempted.add(context)
            continue

        # A cancelled, unrunnable or missing context neither repays a debt nor
        # creates one. Print the unusable exemption instead of hiding it.
        print(
            "BASE_HEALTH_EXEMPTION_UNUSABLE "
            f"{context} {state or 'MISSING'} {entry['expires_on']}"
        )

    for name, state in states.items():
        if state == "FAILURE" and name not in exempted:
            violations += 1

    if unresolved:
        print(
            "BASE_BRANCH_HEALTH INCOMPLETE "
            f"UNRESOLVED {unresolved} VIOLATIONS {violations} {base_sha}"
        )
        return 2

    if violations:
        print(
            f"BASE_BRANCH_HEALTH VIOLATION {violations} {base_sha}"
        )
        return 1

    print(f"BASE_BRANCH_HEALTH PASS 0 {base_sha}")
    return 0


def _completed_at(run: dict[str, Any]) -> str:
    completed_at = run.get("completed_at")
    if not isinstance(completed_at, str) or not completed_at:
        return "n/a"
    return completed_at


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
    parser.add_argument("--changed-files-file")
    parser.add_argument(
        "--workflows-dir",
        default=".github/workflows",
    )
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

    entries, contexts, allowlist_error = _load_allowlist(args.allowlist)
    if allowlist_error:
        return _incomplete(
            "ALLOWLIST_INVALID",
            _safe_detail(allowlist_error),
        )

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

        _attach_annotations(check_runs, offline)

        observed = {
            run["name"]
            for run in check_runs
            if isinstance(run.get("name"), str)
        }
        needs_paths = any(name not in observed for name in contexts)

        changed_paths: set[str] | None = None

        if needs_paths:
            if args.changed_files_file:
                changed_paths = _load_changed_files(
                    args.changed_files_file,
                    base_sha,
                )
            elif not offline:
                changed_paths = _fetch_changed_files(args.repo, base_sha)

    except IncompleteVerdict as exc:
        return _incomplete(exc.reason, exc.detail)
    except (OSError, UnicodeError) as exc:
        return _incomplete(
            "CHECK_RUNS_UNAVAILABLE",
            _safe_detail(exc),
        )

    return _evaluate(
        check_runs,
        entries,
        contexts,
        base_sha,
        today,
        changed_paths,
        args.workflows_dir,
    )


if __name__ == "__main__":
    sys.exit(main())
