#!/usr/bin/env python3
"""Check that every required status context is available to GitHub merge queue.

A workflow is a queue provider when it declares pull_request or
pull_request_target. For a required context with multiple providers, coverage
is satisfied when at least one queue provider also declares merge_group.
Other providers for the same context do not invalidate that coverage.

A provider that runs only on push, schedule, or workflow_dispatch is not a
queue provider and cannot satisfy merge_group coverage. If no provider for
a required context declares merge_group, the context is reported as a
violation.

This distinction is intentional: some contexts have multiple providers.
For example, an audit job can be provided by both a pull_request /
merge_group workflow and a workflow_dispatch-only workflow. The latter must
not cause a false violation when the former provides the required queue check.

Offline mode reads required contexts from --contexts-file or from the first
text code fence following the declared-check-contexts marker in
14-ai-development/PR-GOVERNANCE-001.md. This is a local preflight only;
the declaration block is not authoritative platform protection state.

--protection-file reads a local JSON protection payload instead of contacting
GitHub. It is intended exclusively for local debugging and reproduction.

The payload fetcher is replaceable through PAYLOAD_FETCHER. Its signature is
(repo, branch, token) -> Any. Tests can replace it without network access.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Callable

import yaml


DEFAULT_REPO = "oahcom/AiMemoryBrainArchitecture"
DEFAULT_BRANCH = "main"
DEFAULT_WORKFLOW_DIR = ".github/workflows"
DECLARED_CONTEXTS_PATH = (
    "14-ai-development/PR-GOVERNANCE-001.md"
)

QUEUE_EVENTS = frozenset({
    "pull_request",
    "pull_request_target",
})

MERGE_GROUP_EVENT = "merge_group"

RATE_LIMIT_DELAYS = (5, 15, 45)

API_TIMEOUT_SECONDS = 20


class ProtectionHTTPError(Exception):
    """An HTTP error returned by the GitHub protection endpoint."""

    def __init__(
        self,
        status: int,
        body: str,
    ) -> None:
        self.status = status
        self.body = body
        super().__init__(
            f"HTTP {status}: {body[:300]}"
        )


class ProtectionRateLimitedError(ProtectionHTTPError):
    """GitHub explicitly reported API rate-limit exhaustion."""

    def __init__(
        self,
        status: int,
        body: str,
        reset_at: int | None = None,
    ) -> None:
        self.reset_at = reset_at
        super().__init__(status, body)


class ProtectionPayloadError(Exception):
    """The protection endpoint returned an unusable payload."""


def fetch_protection_payload(
    repo: str,
    branch: str,
    token: str | None,
) -> Any:
    """Fetch the branch protection JSON payload from GitHub."""

    encoded_branch = urllib.parse.quote(
        branch,
        safe="",
    )

    url = (
        "https://api.github.com/repos/"
        f"{repo}/branches/{encoded_branch}/protection"
    )

    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "check-merge-group-coverage",
    }

    if token:
        headers["Authorization"] = f"Bearer {token}"

    request = urllib.request.Request(
        url,
        headers=headers,
        method="GET",
    )

    try:
        with urllib.request.urlopen(
            request,
            timeout=API_TIMEOUT_SECONDS,
        ) as response:
            raw = response.read()

    except urllib.error.HTTPError as exc:
        try:
            body = exc.read().decode(
                "utf-8",
                errors="replace",
            )
        except Exception:
            body = ""

        reset_at = None
        reset_header = exc.headers.get(
            "x-ratelimit-reset",
            "",
        ) if exc.headers else ""

        if reset_header.isdigit():
            reset_at = int(reset_header)

        if (
            exc.code == 403
            and "rate limit" in body.lower()
        ):
            raise ProtectionRateLimitedError(
                exc.code,
                body,
                reset_at,
            ) from exc

        raise ProtectionHTTPError(
            exc.code,
            body,
        ) from exc

    except (
        urllib.error.URLError,
        TimeoutError,
        OSError,
    ) as exc:
        raise ProtectionPayloadError(
            f"network failure: {exc}"
        ) from exc

    try:
        return json.loads(raw.decode("utf-8"))
    except (
        UnicodeDecodeError,
        json.JSONDecodeError,
    ) as exc:
        raise ProtectionPayloadError(
            f"response is not valid JSON: {exc}"
        ) from exc


PAYLOAD_FETCHER: Callable[
    [str, str, str | None],
    Any,
] = fetch_protection_payload

SLEEP: Callable[[float], None] = time.sleep


class WorkflowLoader(yaml.BaseLoader):
    """Parse GitHub Actions YAML without YAML 1.1 boolean coercion."""


def parse_events(document: Any, path: Path) -> set[str]:
    """Extract workflow trigger event names from all supported forms."""

    if not isinstance(document, dict):
        raise ValueError(
            f"{path}: workflow root must be a mapping"
        )

    if "on" not in document:
        raise ValueError(
            f"{path}: missing workflow on declaration"
        )

    triggers = document["on"]

    if isinstance(triggers, str):
        return {triggers}

    if isinstance(triggers, list):
        if not all(
            isinstance(event, str)
            for event in triggers
        ):
            raise ValueError(
                f"{path}: on list contains non-string event"
            )

        return set(triggers)

    if isinstance(triggers, dict):
        if not all(
            isinstance(event, str)
            for event in triggers
        ):
            raise ValueError(
                f"{path}: on mapping contains non-string event"
            )

        return set(triggers.keys())

    raise ValueError(
        f"{path}: unsupported on declaration"
    )


def parse_jobs(
    document: Any,
    path: Path,
) -> list[tuple[str, str]]:
    """Return (job_id, externally visible job name) pairs."""

    if not isinstance(document, dict):
        raise ValueError(
            f"{path}: workflow root must be a mapping"
        )

    jobs = document.get("jobs")

    if not isinstance(jobs, dict) or not jobs:
        raise ValueError(
            f"{path}: jobs must be a non-empty mapping"
        )

    result: list[tuple[str, str]] = []

    for job_id, job_config in jobs.items():
        if not isinstance(job_id, str):
            raise ValueError(
                f"{path}: job id must be a string"
            )

        if not isinstance(job_config, dict):
            raise ValueError(
                f"{path}: job {job_id} must be a mapping"
            )

        name = job_config.get("name", job_id)

        if not isinstance(name, str):
            raise ValueError(
                f"{path}: job {job_id} name must be a string"
            )

        result.append(
            (job_id, name)
        )

    return result


def scan_workflows(
    workflow_dir: Path,
) -> tuple[
    dict[str, list[tuple[str, set[str]]]],
    list[str],
]:
    """Build a mapping of visible job names to workflow providers.

    Each provider is represented as (relative filename, declared events).
    YAML parsing and workflow structural failures are returned separately.
    """

    providers: dict[
        str,
        list[tuple[str, set[str]]],
    ] = {}

    errors: list[str] = []

    if not workflow_dir.is_dir():
        return (
            providers,
            [f"workflow directory not found: {workflow_dir}"],
        )

    files = sorted(
        list(workflow_dir.glob("*.yml"))
        + list(workflow_dir.glob("*.yaml"))
    )

    for path in files:
        try:
            content = path.read_text(
                encoding="utf-8"
            )

            document = yaml.load(
                content,
                Loader=WorkflowLoader,
            )

            events = parse_events(
                document,
                path,
            )

            jobs = parse_jobs(
                document,
                path,
            )

            filename = path.name

            for _job_id, visible_name in jobs:
                providers.setdefault(
                    visible_name,
                    [],
                ).append(
                    (filename, events)
                )

        except (
            OSError,
            UnicodeError,
            yaml.YAMLError,
            ValueError,
            TypeError,
        ) as exc:
            errors.append(
                f"{path.name}: {exc}"
            )

    return providers, errors


def read_contexts_file(path: Path) -> list[str]:
    """Read one required context per line."""

    contexts: list[str] = []

    content = path.read_text(
        encoding="utf-8"
    )

    for line in content.splitlines():
        value = line.split("#", 1)[0].strip()

        if value:
            contexts.append(value)

    return contexts


def read_declared_contexts(path: Path) -> list[str]:
    """Read the first text fence after the governance declaration marker."""

    content = path.read_text(
        encoding="utf-8"
    )

    marker = re.search(
        r"<!--\s*declared-check-contexts(?![-\w])[^\n]*?-->",
        content,
    )

    if marker is None:
        raise ValueError(
            "declared-check-contexts marker not found"
        )

    fence = re.search(
        r"```text\s*\n(.*?)```",
        content[marker.end():],
        flags=re.DOTALL,
    )

    if fence is None:
        raise ValueError(
            "text fence after declared-check-contexts marker not found"
        )

    contexts: list[str] = []

    for line in fence.group(1).splitlines():
        value = line.split("#", 1)[0].strip()

        if value:
            contexts.append(value)

    return contexts


def load_offline_contexts(
    contexts_file: str | None,
) -> list[str]:
    """Load the offline context list."""

    if contexts_file:
        return read_contexts_file(
            Path(contexts_file)
        )

    return read_declared_contexts(
        Path(DECLARED_CONTEXTS_PATH)
    )


def validate_protection_payload(
    payload: Any,
) -> list[str]:
    """Validate and extract required_status_checks.contexts."""

    if not isinstance(payload, dict):
        raise ProtectionPayloadError(
            "protection response must be a JSON object"
        )

    required = payload.get(
        "required_status_checks"
    )

    if not isinstance(required, dict):
        raise ProtectionPayloadError(
            "required_status_checks is missing or invalid"
        )

    contexts = required.get("contexts")

    if not isinstance(contexts, list):
        raise ProtectionPayloadError(
            "required_status_checks.contexts must be a string list"
        )

    if not all(
        isinstance(context, str)
        for context in contexts
    ):
        raise ProtectionPayloadError(
            "required_status_checks.contexts contains non-string values"
        )

    return contexts


def fetch_with_retry(
    repo: str,
    branch: str,
    token: str | None,
) -> Any:
    """Fetch protection state with bounded, classified retries."""

    total_attempts = len(RATE_LIMIT_DELAYS) + 1

    for attempt in range(1, total_attempts + 1):
        try:
            return PAYLOAD_FETCHER(
                repo,
                branch,
                token,
            )

        except ProtectionRateLimitedError as exc:
            if attempt < total_attempts:
                delay = RATE_LIMIT_DELAYS[attempt - 1]
                reset_text = (
                    str(exc.reset_at)
                    if exc.reset_at is not None
                    else "unknown"
                )
                print(
                    "NOTICE rate-limited GitHub protection API "
                    f"HTTP {exc.status}; retry "
                    f"{attempt}/{len(RATE_LIMIT_DELAYS)} "
                    f"in {delay}s; reset_at={reset_text}"
                )
                SLEEP(delay)
                continue

            raise ProtectionRateLimitedError(
                exc.status,
                (
                    f"{exc.body[:300]} "
                    f"(retries exhausted; attempt "
                    f"{attempt}/{total_attempts})"
                ),
                exc.reset_at,
            ) from exc

        except ProtectionHTTPError as exc:
            is_rate_limited = (
                exc.status == 403
                and "rate limit" in exc.body.lower()
            )

            if is_rate_limited:
                reset_at = getattr(exc, "reset_at", None)

                if attempt < total_attempts:
                    delay = RATE_LIMIT_DELAYS[attempt - 1]
                    reset_text = (
                        str(reset_at)
                        if reset_at is not None
                        else "unknown"
                    )
                    print(
                        "NOTICE rate-limited GitHub protection API "
                        f"HTTP 403; retry "
                        f"{attempt}/{len(RATE_LIMIT_DELAYS)} "
                        f"in {delay}s; reset_at={reset_text}"
                    )
                    SLEEP(delay)
                    continue

                raise ProtectionRateLimitedError(
                    403,
                    (
                        f"{exc.body[:300]} "
                        f"(retries exhausted; attempt "
                        f"{attempt}/{total_attempts})"
                    ),
                    reset_at,
                ) from exc

            retryable = (
                exc.status == 429
                or 500 <= exc.status <= 599
            )

            if not retryable:
                raise ProtectionPayloadError(
                    f"GitHub protection API returned HTTP "
                    f"{exc.status}: {exc.body[:300]}; "
                    f"attempt {attempt}/{total_attempts}"
                ) from exc

            if attempt < total_attempts:
                delay = RATE_LIMIT_DELAYS[attempt - 1]
                category = (
                    "HTTP 429 rate-limit response"
                    if exc.status == 429
                    else f"HTTP {exc.status} server error"
                )
                print(
                    "NOTICE transient GitHub protection API "
                    f"{category}; retry "
                    f"{attempt}/{len(RATE_LIMIT_DELAYS)} "
                    f"in {delay}s"
                )
                SLEEP(delay)
                continue

            raise ProtectionPayloadError(
                f"GitHub protection API HTTP {exc.status}; "
                f"retries exhausted; attempt "
                f"{attempt}/{total_attempts}: {exc.body[:300]}"
            ) from exc

        except ProtectionPayloadError:
            raise

        except Exception as exc:
            raise ProtectionPayloadError(
                f"protection fetch failed: {exc}"
            ) from exc

    raise ProtectionPayloadError(
        f"protection fetch exhausted retries; "
        f"attempt {total_attempts}/{total_attempts}"
    )


def load_live_payload(
    args: argparse.Namespace,
) -> Any:
    """Load live protection state or a local debugging payload."""

    if args.protection_file:
        try:
            return json.loads(
                Path(args.protection_file).read_text(
                    encoding="utf-8"
                )
            )
        except (
            OSError,
            UnicodeError,
            json.JSONDecodeError,
        ) as exc:
            raise ProtectionPayloadError(
                f"cannot read protection file: {exc}"
            ) from exc

    token = os.environ.get(
        "GITHUB_TOKEN"
    )

    return fetch_with_retry(
        args.repo,
        args.branch,
        token,
    )


def check_coverage(
    contexts: list[str],
    providers: dict[
        str,
        list[tuple[str, set[str]]],
    ],
) -> tuple[list[str], list[str]]:
    """Return missing-provider and missing-merge-group violations.

    A required context is covered if at least one provider that can run for
    pull_request or pull_request_target also declares merge_group.

    Providers restricted to push, schedule, or workflow_dispatch cannot
    satisfy merge queue coverage. They are reported when no qualifying
    merge_group provider exists.
    """

    missing_provider: list[str] = []
    missing_merge_group: list[str] = []

    for context in contexts:
        matches = providers.get(
            context,
            [],
        )

        if not matches:
            missing_provider.append(
                context
            )
            continue

        queue_providers = [
            provider
            for provider in matches
            if provider[1].intersection(QUEUE_EVENTS)
        ]

        covered = any(
            MERGE_GROUP_EVENT in events
            for _filename, events in queue_providers
        )

        if covered:
            continue

        # When PR-capable providers exist, report those providers:
        # dispatch-only or push-only duplicates are not queue competitors.
        # If no PR-capable provider exists, report all providers because
        # none of them can produce a merge_group check.
        relevant_providers = (
            queue_providers
            if queue_providers
            else matches
        )

        for filename, _events in relevant_providers:
            missing_merge_group.append(
                f"{context} ({filename})"
            )

    return (
        missing_provider,
        missing_merge_group,
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Check required status context coverage "
            "for GitHub merge queue."
        )
    )

    parser.add_argument(
        "--repo",
        default=os.environ.get(
            "GITHUB_REPOSITORY",
            DEFAULT_REPO,
        ),
        help="GitHub repository in owner/name format",
    )

    parser.add_argument(
        "--branch",
        default=DEFAULT_BRANCH,
        help="Protected branch name",
    )

    parser.add_argument(
        "--workflow-dir",
        default=DEFAULT_WORKFLOW_DIR,
        help="Directory containing GitHub Actions workflows",
    )

    parser.add_argument(
        "--contexts-file",
        default=None,
        help="Offline required-context list, one context per line",
    )

    parser.add_argument(
        "--offline",
        action="store_true",
        help="Use a local declaration instead of GitHub protection",
    )

    parser.add_argument(
        "--protection-file",
        default=None,
        help=(
            "Read a local protection JSON payload "
            "for debugging instead of contacting GitHub"
        ),
    )

    return parser


def incomplete(message: str) -> int:
    print(
        f"INCOMPLETE {message}"
    )
    print(
        "MERGE GROUP COVERAGE: INCOMPLETE"
    )
    return 2


def incomplete_rate_limited(
    message: str,
    reset_at: int | None,
) -> int:
    reset_text = (
        str(reset_at)
        if reset_at is not None
        else "unknown"
    )
    print(
        f"INCOMPLETE RATE_LIMITED {message}; "
        f"reset_at={reset_text}"
    )
    print(
        "MERGE GROUP COVERAGE: INCOMPLETE RATE_LIMITED"
    )
    return 2


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.offline and args.protection_file:
        return incomplete(
            "--protection-file cannot be combined with --offline"
        )

    try:
        if args.offline:
            contexts = load_offline_contexts(
                args.contexts_file
            )

        else:
            payload = load_live_payload(
                args
            )

            contexts = validate_protection_payload(
                payload
            )

    except ProtectionRateLimitedError as exc:
        return incomplete_rate_limited(
            str(exc),
            exc.reset_at,
        )

    except (
        OSError,
        UnicodeError,
        ValueError,
        ProtectionPayloadError,
    ) as exc:
        return incomplete(
            str(exc)
        )

    if not contexts:
        return incomplete(
            "required context list is empty"
        )

    providers, parse_errors = scan_workflows(
        Path(args.workflow_dir)
    )

    for error in parse_errors:
        print(
            f"INCOMPLETE workflow parsing: {error}"
        )

    missing_provider, missing_merge_group = check_coverage(
        contexts,
        providers,
    )

    for context in missing_provider:
        print(
            f"MISSING_PROVIDER {context}"
        )

    for entry in missing_merge_group:
        print(
            f"MISSING_MERGE_GROUP {entry}"
        )

    if parse_errors:
        print(
            "MERGE GROUP COVERAGE: INCOMPLETE "
            f"{len(parse_errors)} workflow parsing error(s)"
        )
        return 2

    violations = (
        len(missing_provider)
        + len(missing_merge_group)
    )

    if violations:
        print(
            "MERGE GROUP COVERAGE: VIOLATION "
            f"{violations} violation(s) across "
            f"{len(contexts)} context(s)"
        )
        return 1

    print(
        "MERGE GROUP COVERAGE: PASS "
        f"{len(contexts)} context(s)"
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
