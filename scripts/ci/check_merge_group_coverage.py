#!/usr/bin/env python3
"""Fail-closed merge-group required-context coverage checker.

Live protection facts are read through GraphQL. Non-merge_group GitHub
Actions events are explicitly NOT_APPLICABLE and perform no network access.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Callable

import yaml


DEFAULT_REPO = "oahcom/AiMemoryBrainArchitecture"
DEFAULT_BRANCH = "main"
DEFAULT_WORKFLOW_DIR = ".github/workflows"
DECLARED_CONTEXTS_PATH = "14-ai-development/PR-GOVERNANCE-001.md"
QUEUE_EVENTS = frozenset({"pull_request", "pull_request_target"})
MERGE_GROUP_EVENT = "merge_group"
RATE_LIMIT_DELAYS = (5, 15, 45)
API_TIMEOUT_SECONDS = 20


class ProtectionHTTPError(Exception):
    def __init__(self, status: int, body: str) -> None:
        self.status = status
        self.body = body
        super().__init__(f"HTTP {status}: {body[:300]}")


class ProtectionRateLimitedError(ProtectionHTTPError):
    def __init__(
        self, status: int, body: str, reset_at: int | None = None
    ) -> None:
        self.reset_at = reset_at
        super().__init__(status, body)


class ProtectionPayloadError(Exception):
    pass


def _is_rate_limit(status: int, body: str) -> bool:
    text = body.lower()
    return status in (403, 429) and any(
        marker in text
        for marker in (
            "rate limit",
            "secondary rate",
            "abuse detection",
            "resource exhausted",
            "rate_limited",
        )
    )


def _graphql_error(errors: Any) -> None:
    if errors is None:
        return
    if not isinstance(errors, list) or not errors:
        raise ProtectionPayloadError("GraphQL errors field is invalid")
    messages = []
    limited = False
    for error in errors:
        if not isinstance(error, dict):
            raise ProtectionPayloadError("GraphQL error entry is invalid")
        message = str(error.get("message", "GraphQL request failed"))
        messages.append(message)
        extensions = error.get("extensions", {})
        if isinstance(extensions, dict):
            limited |= (
                str(extensions.get("type", "")).upper() == "RATE_LIMITED"
                or str(extensions.get("code", "")).upper() == "RATE_LIMITED"
            )
        limited |= "rate limit" in message.lower()
    body = "; ".join(messages)
    if limited:
        raise ProtectionRateLimitedError(200, body)
    raise ProtectionPayloadError(f"GraphQL errors: {body}")


def fetch_protection_payload(
    repo: str, branch: str, token: str | None
) -> Any:
    """Fetch exactly one branch protection rule and its required contexts."""
    if "/" not in repo:
        raise ProtectionPayloadError("repository must be owner/name")
    owner, name = repo.split("/", 1)
    if not owner or not name:
        raise ProtectionPayloadError("repository must be owner/name")

    query = """
    query MergeGroupRequiredProtection($owner: String!, $name: String!) {
      repository(owner: $owner, name: $name) {
        branchProtectionRules(first: 100) {
          totalCount
          nodes {
            pattern
            requiresStatusChecks
            requiredStatusCheckContexts
          }
        }
      }
    }
    """
    payload = {
        "query": query,
        "variables": {"owner": owner, "name": name},
    }
    headers = {
        "Accept": "application/vnd.github+json",
        "Content-Type": "application/json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "check-merge-group-coverage",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"

    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(
            request, timeout=API_TIMEOUT_SECONDS
        ) as response:
            raw = response.read()
            status = response.status
            response_headers = response.headers
    except urllib.error.HTTPError as exc:
        try:
            body = exc.read().decode("utf-8", errors="replace")
        except Exception:
            body = ""
        reset = None
        if exc.headers:
            value = exc.headers.get("x-ratelimit-reset", "")
            if value.isdigit():
                reset = int(value)
        if _is_rate_limit(exc.code, body):
            raise ProtectionRateLimitedError(
                exc.code, body, reset
            ) from exc
        raise ProtectionHTTPError(exc.code, body) from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise ProtectionPayloadError(f"network failure: {exc}") from exc

    try:
        document = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ProtectionPayloadError(
            f"GraphQL response is not valid JSON: {exc}"
        ) from exc

    if status in (403, 429):
        body = json.dumps(document)
        if _is_rate_limit(status, body):
            reset = None
            value = response_headers.get("x-ratelimit-reset", "")
            if value.isdigit():
                reset = int(value)
            raise ProtectionRateLimitedError(status, body, reset)
        raise ProtectionHTTPError(status, body)

    if not isinstance(document, dict):
        raise ProtectionPayloadError("GraphQL response must be an object")
    _graphql_error(document.get("errors"))

    data = document.get("data")
    if not isinstance(data, dict):
        raise ProtectionPayloadError("GraphQL data is missing or invalid")
    repository = data.get("repository")
    if not isinstance(repository, dict):
        raise ProtectionPayloadError("GraphQL repository is missing")
    rules_connection = repository.get("branchProtectionRules")
    if not isinstance(rules_connection, dict):
        raise ProtectionPayloadError("branchProtectionRules is missing")
    nodes = rules_connection.get("nodes")
    if not isinstance(nodes, list):
        raise ProtectionPayloadError("branchProtectionRules.nodes must be a list")

    matches = [
        node for node in nodes
        if isinstance(node, dict) and node.get("pattern") == branch
    ]
    if len(matches) == 0:
        raise ProtectionPayloadError(
            f"branch protection rule for {branch!r} is missing"
        )
    if len(matches) != 1:
        raise ProtectionPayloadError(
            f"duplicate branch protection rules for {branch!r}: {len(matches)}"
        )

    rule = matches[0]
    if not isinstance(rule.get("requiresStatusChecks"), bool):
        raise ProtectionPayloadError(
            "requiresStatusChecks must be a boolean"
        )
    if rule["requiresStatusChecks"] is not True:
        raise ProtectionPayloadError(
            "branch protection rule does not require status checks"
        )
    contexts = rule.get("requiredStatusCheckContexts")
    if not isinstance(contexts, list) or not all(
        isinstance(value, str) for value in contexts
    ):
        raise ProtectionPayloadError(
            "requiredStatusCheckContexts must be a string list"
        )
    if not contexts:
        raise ProtectionPayloadError(
            "requiredStatusCheckContexts is empty"
        )
    if len(set(contexts)) != len(contexts):
        raise ProtectionPayloadError(
            "requiredStatusCheckContexts contains duplicate contexts"
        )
    return {"required_status_checks": {"contexts": contexts}}


PAYLOAD_FETCHER: Callable[[str, str, str | None], Any] = (
    fetch_protection_payload
)
SLEEP: Callable[[float], None] = time.sleep


class WorkflowLoader(yaml.BaseLoader):
    """Avoid YAML 1.1 boolean coercion."""


def parse_events(document: Any, path: Path) -> set[str]:
    if not isinstance(document, dict) or "on" not in document:
        raise ValueError(f"{path}: missing workflow on declaration")
    triggers = document["on"]
    if isinstance(triggers, str):
        return {triggers}
    if isinstance(triggers, list) and all(
        isinstance(event, str) for event in triggers
    ):
        return set(triggers)
    if isinstance(triggers, dict) and all(
        isinstance(event, str) for event in triggers
    ):
        return set(triggers)
    raise ValueError(f"{path}: unsupported on declaration")


def parse_jobs(document: Any, path: Path) -> list[tuple[str, str]]:
    if not isinstance(document, dict):
        raise ValueError(f"{path}: workflow root must be a mapping")
    jobs = document.get("jobs")
    if not isinstance(jobs, dict) or not jobs:
        raise ValueError(f"{path}: jobs must be a non-empty mapping")
    result = []
    for job_id, config in jobs.items():
        if not isinstance(job_id, str) or not isinstance(config, dict):
            raise ValueError(f"{path}: invalid job definition")
        name = config.get("name", job_id)
        if not isinstance(name, str):
            raise ValueError(f"{path}: job {job_id} name must be a string")
        result.append((job_id, name))
    return result


def scan_workflows(
    workflow_dir: Path,
) -> tuple[dict[str, list[tuple[str, set[str]]]], list[str]]:
    providers: dict[str, list[tuple[str, set[str]]]] = {}
    errors = []
    if not workflow_dir.is_dir():
        return providers, [f"workflow directory not found: {workflow_dir}"]
    files = sorted(
        list(workflow_dir.glob("*.yml"))
        + list(workflow_dir.glob("*.yaml"))
    )
    for path in files:
        try:
            document = yaml.load(
                path.read_text(encoding="utf-8"),
                Loader=WorkflowLoader,
            )
            events = parse_events(document, path)
            jobs = parse_jobs(document, path)
            for _job_id, visible_name in jobs:
                providers.setdefault(visible_name, []).append(
                    (path.name, events)
                )
        except (
            OSError, UnicodeError, yaml.YAMLError, ValueError, TypeError
        ) as exc:
            errors.append(f"{path.name}: {exc}")
    return providers, errors


def read_contexts_file(path: Path) -> list[str]:
    return [
        value
        for line in path.read_text(encoding="utf-8").splitlines()
        if (value := line.split("#", 1)[0].strip())
    ]


def read_declared_contexts(path: Path) -> list[str]:
    content = path.read_text(encoding="utf-8")
    marker = re.search(
        r"<!--\s*declared-check-contexts(?![-\w])[^\n]*?-->",
        content,
    )
    if marker is None:
        raise ValueError("declared-check-contexts marker not found")
    fence = re.search(
        r"```text\s*\n(.*?)```",
        content[marker.end():],
        flags=re.DOTALL,
    )
    if fence is None:
        raise ValueError(
            "text fence after declared-check-contexts marker not found"
        )
    return [
        value
        for line in fence.group(1).splitlines()
        if (value := line.split("#", 1)[0].strip())
    ]


def load_offline_contexts(contexts_file: str | None) -> list[str]:
    if contexts_file:
        return read_contexts_file(Path(contexts_file))
    return read_declared_contexts(Path(DECLARED_CONTEXTS_PATH))


def validate_protection_payload(payload: Any) -> list[str]:
    """Validate normalized GraphQL output or legacy local REST fixtures."""
    if not isinstance(payload, dict):
        raise ProtectionPayloadError("protection response must be an object")
    required = payload.get("required_status_checks")
    if not isinstance(required, dict):
        raise ProtectionPayloadError("required_status_checks is missing")
    contexts = required.get("contexts")
    if not isinstance(contexts, list) or not all(
        isinstance(value, str) for value in contexts
    ):
        raise ProtectionPayloadError(
            "required_status_checks.contexts must be a string list"
        )
    if not contexts:
        raise ProtectionPayloadError("required context list is empty")
    if len(set(contexts)) != len(contexts):
        raise ProtectionPayloadError("required context list has duplicates")
    return contexts


def fetch_with_retry(
    repo: str, branch: str, token: str | None
) -> Any:
    total = len(RATE_LIMIT_DELAYS) + 1
    for attempt in range(1, total + 1):
        try:
            return PAYLOAD_FETCHER(repo, branch, token)
        except ProtectionRateLimitedError as exc:
            if attempt == total:
                raise ProtectionRateLimitedError(
                    exc.status,
                    f"{exc.body[:300]} (retries exhausted)",
                    exc.reset_at,
                ) from exc
            delay = RATE_LIMIT_DELAYS[attempt - 1]
            print(
                f"NOTICE GraphQL rate limited HTTP {exc.status}; "
                f"retry {attempt}/3 in {delay}s"
            )
            SLEEP(delay)
        except ProtectionHTTPError as exc:
            if _is_rate_limit(exc.status, exc.body):
                if attempt == total:
                    raise ProtectionRateLimitedError(
                        exc.status,
                        f"{exc.body[:300]} (retries exhausted)",
                    ) from exc
                delay = RATE_LIMIT_DELAYS[attempt - 1]
                print(
                    f"NOTICE GraphQL rate limited HTTP {exc.status}; "
                    f"retry {attempt}/3 in {delay}s"
                )
                SLEEP(delay)
                continue
            if exc.status == 429 or 500 <= exc.status <= 599:
                if attempt == total:
                    raise ProtectionPayloadError(
                        f"GraphQL HTTP {exc.status}; retries exhausted: "
                        f"{exc.body[:300]}"
                    ) from exc
                delay = RATE_LIMIT_DELAYS[attempt - 1]
                print(
                    f"NOTICE GraphQL transient HTTP {exc.status}; "
                    f"retry {attempt}/3 in {delay}s"
                )
                SLEEP(delay)
                continue
            raise ProtectionPayloadError(
                f"GitHub GraphQL returned HTTP {exc.status}: "
                f"{exc.body[:300]}"
            ) from exc
        except ProtectionPayloadError:
            raise
        except Exception as exc:
            raise ProtectionPayloadError(
                f"protection fetch failed: {exc}"
            ) from exc
    raise ProtectionPayloadError("GraphQL fetch exhausted retries")


def load_live_payload(args: argparse.Namespace) -> Any:
    if args.protection_file:
        try:
            return json.loads(
                Path(args.protection_file).read_text(encoding="utf-8")
            )
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise ProtectionPayloadError(
                f"cannot read protection file: {exc}"
            ) from exc
    return fetch_with_retry(
        args.repo, args.branch, os.environ.get("GITHUB_TOKEN")
    )


def check_coverage(
    contexts: list[str],
    providers: dict[str, list[tuple[str, set[str]]]],
) -> tuple[list[str], list[str]]:
    missing_provider = []
    missing_merge_group = []
    for context in contexts:
        matches = providers.get(context, [])
        if not matches:
            missing_provider.append(context)
            continue
        queue_providers = [
            provider for provider in matches
            if provider[1].intersection(QUEUE_EVENTS)
        ]
        if any(
            MERGE_GROUP_EVENT in events
            for _filename, events in queue_providers
        ):
            continue
        relevant = queue_providers if queue_providers else matches
        for filename, _events in relevant:
            missing_merge_group.append(f"{context} ({filename})")
    return missing_provider, missing_merge_group


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Check required status context coverage for merge queue."
    )
    parser.add_argument(
        "--repo",
        default=os.environ.get("GITHUB_REPOSITORY", DEFAULT_REPO),
    )
    parser.add_argument("--branch", default=DEFAULT_BRANCH)
    parser.add_argument("--workflow-dir", default=DEFAULT_WORKFLOW_DIR)
    parser.add_argument("--contexts-file")
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--protection-file")
    return parser


def incomplete(message: str) -> int:
    print(f"INCOMPLETE {message}")
    print("MERGE GROUP COVERAGE: INCOMPLETE")
    return 2


def incomplete_rate_limited(
    message: str, reset_at: int | None
) -> int:
    print(
        f"INCOMPLETE RATE_LIMITED {message}; "
        f"reset_at={reset_at if reset_at is not None else 'unknown'}"
    )
    print("MERGE GROUP COVERAGE: INCOMPLETE RATE_LIMITED")
    return 2


def not_applicable(event_name: str) -> int:
    print(f"NOT_APPLICABLE event={event_name}")
    print("MERGE GROUP COVERAGE: NOT_APPLICABLE")
    return 0


def main(argv: list[str] | None = None) -> int:
    event_name = os.environ.get("GITHUB_EVENT_NAME")
    if event_name and event_name != MERGE_GROUP_EVENT:
        return not_applicable(event_name)

    args = build_parser().parse_args(argv)
    if args.offline and args.protection_file:
        return incomplete(
            "--protection-file cannot be combined with --offline"
        )
    try:
        if args.offline:
            contexts = load_offline_contexts(args.contexts_file)
        else:
            contexts = validate_protection_payload(load_live_payload(args))
    except ProtectionRateLimitedError as exc:
        return incomplete_rate_limited(str(exc), exc.reset_at)
    except (
        OSError, UnicodeError, ValueError, ProtectionPayloadError
    ) as exc:
        return incomplete(str(exc))

    # An empty context inventory is unavailable protection evidence, not
    # successful coverage of zero required contexts.
    if not contexts:
        return incomplete("required context list is empty")

    providers, parse_errors = scan_workflows(Path(args.workflow_dir))
    for error in parse_errors:
        print(f"INCOMPLETE workflow parsing: {error}")
    missing_provider, missing_merge_group = check_coverage(
        contexts, providers
    )
    for context in missing_provider:
        print(f"MISSING_PROVIDER {context}")
    for entry in missing_merge_group:
        print(f"MISSING_MERGE_GROUP {entry}")

    if parse_errors:
        print(
            "MERGE GROUP COVERAGE: INCOMPLETE "
            f"{len(parse_errors)} workflow parsing error(s)"
        )
        return 2

    violations = len(missing_provider) + len(missing_merge_group)
    if violations:
        print(
            f"MERGE GROUP COVERAGE: VIOLATION {violations} violation(s) "
            f"across {len(contexts)} context(s)"
        )
        return 1

    print(f"MERGE GROUP COVERAGE: PASS {len(contexts)} context(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
