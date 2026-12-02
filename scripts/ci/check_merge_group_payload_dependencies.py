#!/usr/bin/env python3
"""Detect pull-request-only payload dependencies in merge-group providers.

Live branch protection facts are fetched through GraphQL. Non-merge_group
events return NOT_APPLICABLE before any API request.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

import yaml


DEFAULT_REPO = "oahcom/AiMemoryBrainArchitecture"
DEFAULT_BRANCH = "main"
DEFAULT_WORKFLOW_DIR = ".github/workflows"
DEFAULT_ALLOWLIST = "scripts/ci/config/merge-group-payload-allowlist.yaml"
RATE_LIMIT_DELAYS = (5, 15, 45)
API_TIMEOUT_SECONDS = 20
MERGE_GROUP_EVENT = "merge_group"

DIRECT_TOKENS = (
    "github.event.pull_request",
    "github.event.number",
    "github.head_ref",
    "github.base_ref",
)
ENV_TOKENS = ("PR_BODY", "PR_NUMBER", "PR_TITLE")
PR_FIELD_PATTERN = re.compile(
    r"\b(?:github\.event\.pull_request(?:\.[A-Za-z_][\w.-]*)?"
    r"|github\.event\.number|github\.head_ref|github\.base_ref)\b"
)
JOB_LINE_PATTERN = re.compile(
    r"^  ([A-Za-z0-9_.-]+):(?:[ \t]*(?:#.*)?)$"
)
EXEMPTION_PATTERN = re.compile(
    r"#\s*merge-group:\s*not-supported\s*\(([^)]*)\)"
)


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


class WorkflowLoader(yaml.BaseLoader):
    pass


@dataclass(frozen=True)
class JobBlock:
    job_id: str
    visible_name: str
    start: int
    end: int
    lines: tuple[str, ...]


@dataclass(frozen=True)
class Finding:
    context: str
    filename: str
    line: int
    token: str

    @property
    def allowlist_key(self) -> tuple[str, str]:
        return self.context, self.token


@dataclass(frozen=True)
class AllowlistEntry:
    job: str
    token: str
    reason: str
    work_item_id: str
    expires_on: dt.date

    @property
    def key(self) -> tuple[str, str]:
        return self.job, self.token


def _is_rate_limit(status: int, body: str) -> bool:
    text = body.lower()
    return status in (403, 429) and any(
        item in text
        for item in (
            "rate limit", "secondary rate", "abuse detection",
            "resource exhausted", "rate_limited",
        )
    )


def fetch_protection_payload(
    repo: str, branch: str, token: str | None
) -> Any:
    if "/" not in repo:
        raise ProtectionPayloadError("repository must be owner/name")
    owner, name = repo.split("/", 1)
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
    request_body = {
        "query": query,
        "variables": {"owner": owner, "name": name},
    }
    headers = {
        "Accept": "application/vnd.github+json",
        "Content-Type": "application/json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "check-merge-group-payload-dependencies",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps(request_body).encode("utf-8"),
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
    errors = document.get("errors")
    if errors is not None:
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
        message = "; ".join(messages)
        if limited:
            raise ProtectionRateLimitedError(200, message)
        raise ProtectionPayloadError(f"GraphQL errors: {message}")

    data = document.get("data")
    repository = data.get("repository") if isinstance(data, dict) else None
    if not isinstance(repository, dict):
        raise ProtectionPayloadError("GraphQL repository is missing")
    connection = repository.get("branchProtectionRules")
    if not isinstance(connection, dict):
        raise ProtectionPayloadError("branchProtectionRules is missing")
    nodes = connection.get("nodes")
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
        raise ProtectionPayloadError("requiresStatusChecks must be boolean")
    if rule["requiresStatusChecks"] is not True:
        raise ProtectionPayloadError("required status checks are disabled")
    contexts = rule.get("requiredStatusCheckContexts")
    if not isinstance(contexts, list) or not all(
        isinstance(value, str) for value in contexts
    ):
        raise ProtectionPayloadError(
            "requiredStatusCheckContexts must be a string list"
        )
    if not contexts:
        raise ProtectionPayloadError("requiredStatusCheckContexts is empty")
    if len(set(contexts)) != len(contexts):
        raise ProtectionPayloadError("required contexts contain duplicates")
    return {"required_status_checks": {"contexts": contexts}}


PAYLOAD_FETCHER: Callable[[str, str, str | None], Any] = (
    fetch_protection_payload
)
SLEEP: Callable[[float], None] = time.sleep
TODAY: Callable[[], dt.date] = dt.date.today


def fetch_with_retry(
    repo: str, branch: str, token: str | None
) -> Any:
    for attempt in range(len(RATE_LIMIT_DELAYS) + 1):
        try:
            return PAYLOAD_FETCHER(repo, branch, token)
        except ProtectionRateLimitedError as exc:
            if attempt == len(RATE_LIMIT_DELAYS):
                raise ProtectionRateLimitedError(
                    exc.status,
                    f"{exc.body[:300]} (retries exhausted)",
                    exc.reset_at,
                ) from exc
            delay = RATE_LIMIT_DELAYS[attempt]
            print(
                f"NOTICE GraphQL rate limited; retry "
                f"{attempt + 1}/3 in {delay}s"
            )
            SLEEP(delay)
        except ProtectionHTTPError as exc:
            if _is_rate_limit(exc.status, exc.body):
                if attempt == len(RATE_LIMIT_DELAYS):
                    raise ProtectionRateLimitedError(
                        exc.status,
                        f"{exc.body[:300]} (retries exhausted)",
                    ) from exc
                delay = RATE_LIMIT_DELAYS[attempt]
                print(
                    f"NOTICE GraphQL rate limited; retry "
                    f"{attempt + 1}/3 in {delay}s"
                )
                SLEEP(delay)
                continue
            if exc.status == 429 or 500 <= exc.status <= 599:
                if attempt == len(RATE_LIMIT_DELAYS):
                    raise ProtectionPayloadError(
                        f"GraphQL HTTP {exc.status}; retries exhausted: "
                        f"{exc.body[:300]}"
                    ) from exc
                delay = RATE_LIMIT_DELAYS[attempt]
                print(
                    f"NOTICE GraphQL transient HTTP {exc.status}; "
                    f"retry {attempt + 1}/3 in {delay}s"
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


def validate_protection_payload(payload: Any) -> list[str]:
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


def read_contexts_file(path: Path) -> list[str]:
    return [
        value for line in path.read_text(encoding="utf-8").splitlines()
        if (value := line.split("#", 1)[0].strip())
    ]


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


def extract_job_blocks(
    content: str, jobs: list[tuple[str, str]], path: Path
) -> list[JobBlock]:
    lines = content.splitlines()
    jobs_header = next(
        (
            index for index, line in enumerate(lines)
            if re.match(r"^jobs:\s*(?:#.*)?$", line)
        ),
        None,
    )
    if jobs_header is None:
        raise ValueError(f"{path}: cannot locate top-level jobs block")
    positions = {}
    for index in range(jobs_header + 1, len(lines)):
        match = JOB_LINE_PATTERN.match(lines[index])
        if match:
            positions[match.group(1)] = index
    blocks = []
    for job_id, visible_name in jobs:
        if job_id not in positions:
            raise ValueError(f"{path}: cannot locate source block for {job_id}")
        start = positions[job_id]
        end = len(lines)
        for index in range(start + 1, len(lines)):
            line = lines[index]
            if JOB_LINE_PATTERN.match(line):
                end = index
                break
            if line and not line[0].isspace() and not line.lstrip().startswith("#"):
                end = index
                break
        blocks.append(
            JobBlock(
                job_id, visible_name, start + 1, end,
                tuple(lines[start:end]),
            )
        )
    return blocks


def scan_workflows(
    workflow_dir: Path, contexts: set[str]
) -> tuple[list[tuple[str, JobBlock]], list[str]]:
    selected = []
    errors = []
    if not workflow_dir.is_dir():
        return selected, [f"workflow directory not found: {workflow_dir}"]
    files = sorted(
        list(workflow_dir.glob("*.yml"))
        + list(workflow_dir.glob("*.yaml"))
    )
    if not files:
        return selected, [f"no workflow files found: {workflow_dir}"]
    for path in files:
        try:
            content = path.read_text(encoding="utf-8")
            document = yaml.load(content, Loader=WorkflowLoader)
            events = parse_events(document, path)
            jobs = parse_jobs(document, path)
            if MERGE_GROUP_EVENT not in events:
                continue
            for block in extract_job_blocks(content, jobs, path):
                if block.visible_name in contexts:
                    selected.append((path.name, block))
        except (
            OSError, UnicodeError, yaml.YAMLError, ValueError, TypeError
        ) as exc:
            errors.append(f"{path.name}: {exc}")
    return selected, errors


def has_valid_job_exemption(block: JobBlock) -> bool:
    return any(
        match.group(1).strip()
        for line in block.lines
        for match in EXEMPTION_PATTERN.finditer(line)
    )


def safe_expression_fallback(
    line: str, start: int, end: int
) -> bool:
    expression_start = line.rfind("${{", 0, start)
    if expression_start < 0:
        return False
    expression_end = line.find("}}", end)
    if expression_end < 0:
        return False
    expression = line[expression_start + 3:expression_end]
    relative_end = end - (expression_start + 3)
    fallback = re.search(r"\|\|([\s\S]*)$", expression[relative_end:])
    if fallback is None:
        return False
    operand = fallback.group(1).strip()
    return bool(operand) and operand.lower() not in {
        "''", '""', "null", "0"
    }


def add_match(
    findings: list[Finding],
    context: str,
    filename: str,
    line_number: int,
    line: str,
    token: str,
    start: int,
    end: int,
) -> None:
    if not safe_expression_fallback(line, start, end):
        findings.append(Finding(context, filename, line_number, token))


def scan_job(filename: str, block: JobBlock) -> list[Finding]:
    if has_valid_job_exemption(block):
        return []
    findings = []
    for offset, line in enumerate(block.lines):
        line_number = block.start + offset
        for token in DIRECT_TOKENS:
            pattern = re.compile(
                re.escape(token) + r"(?![A-Za-z0-9_])"
            )
            for match in pattern.finditer(line):
                add_match(
                    findings, block.visible_name, filename, line_number,
                    line, token, match.start(), match.end(),
                )
        for token in ENV_TOKENS:
            if re.match(rf"^\s*{re.escape(token)}\s*:", line):
                findings.append(
                    Finding(block.visible_name, filename, line_number, token)
                )
        for token in ("HEAD_SHA", "BASE_SHA"):
            match = re.match(rf"^\s*{token}\s*:\s*(.*)$", line)
            if match and PR_FIELD_PATTERN.search(match.group(1)):
                findings.append(
                    Finding(block.visible_name, filename, line_number, token)
                )
        if re.search(r"\bgh\s+pr\s+view\b", line):
            findings.append(
                Finding(block.visible_name, filename, line_number, "gh pr view")
            )
        if re.search(r"pulls/(?:\{number\}|\$\{\{)", line):
            findings.append(
                Finding(block.visible_name, filename, line_number, "pulls/{number}")
            )
    return findings


def load_allowlist(path: Path) -> list[AllowlistEntry]:
    if not path.exists():
        return []
    try:
        document = yaml.load(
            path.read_text(encoding="utf-8"), Loader=WorkflowLoader
        )
    except (OSError, UnicodeError, yaml.YAMLError) as exc:
        raise ValueError(f"cannot read allowlist: {exc}") from exc
    if document is None:
        return []
    raw_entries = document.get("entries") if isinstance(document, dict) else document
    if not isinstance(raw_entries, list):
        raise ValueError("allowlist must be a list or contain an entries list")
    entries = []
    required = ("job", "token", "reason", "work_item_id", "expires_on")
    for index, raw in enumerate(raw_entries):
        if not isinstance(raw, dict) or not all(
            isinstance(raw.get(field), str) for field in required
        ):
            raise ValueError(
                f"allowlist entry {index + 1} has missing or non-string fields"
            )
        expires_text = raw["expires_on"]
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", expires_text):
            raise ValueError(
                f"allowlist entry {index + 1} has invalid expires_on"
            )
        try:
            expires = dt.date.fromisoformat(expires_text)
        except ValueError as exc:
            raise ValueError(
                f"allowlist entry {index + 1} has invalid expires_on"
            ) from exc
        entries.append(
            AllowlistEntry(
                raw["job"].strip(), raw["token"].strip(),
                raw["reason"].strip(), raw["work_item_id"].strip(), expires,
            )
        )
    return entries


def evaluate_findings(
    findings: list[Finding],
    entries: list[AllowlistEntry],
    today: dt.date,
) -> tuple[list[Finding], list[AllowlistEntry], list[AllowlistEntry]]:
    matched = {finding.allowlist_key for finding in findings}
    active = {
        entry.key: entry for entry in entries
        if entry.reason and entry.work_item_id
    }
    expired = [
        entry for entry in active.values()
        if entry.expires_on <= today and entry.key in matched
    ]
    stale = [
        entry for entry in active.values() if entry.key not in matched
    ]
    exempt = {
        entry.key for entry in active.values()
        if entry.expires_on > today and entry.key in matched
    }
    remaining = [
        finding for finding in findings
        if finding.allowlist_key not in exempt
    ]
    return remaining, expired, stale


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Detect PR-only payload dependencies in merge-group checks."
    )
    parser.add_argument(
        "--repo", default=os.environ.get("GITHUB_REPOSITORY", DEFAULT_REPO)
    )
    parser.add_argument("--branch", default=DEFAULT_BRANCH)
    parser.add_argument("--workflow-dir", default=DEFAULT_WORKFLOW_DIR)
    parser.add_argument("--contexts-file")
    parser.add_argument("--protection-file")
    parser.add_argument("--allowlist-file", default=DEFAULT_ALLOWLIST)
    parser.add_argument("--offline", action="store_true")
    return parser


def incomplete(message: str) -> int:
    print(f"INCOMPLETE {message}")
    print(f"MERGE GROUP PAYLOAD DEPENDENCIES: INCOMPLETE {message}")
    return 2


def not_applicable(event_name: str) -> int:
    print(f"NOT_APPLICABLE event={event_name}")
    print("MERGE GROUP PAYLOAD DEPENDENCIES: NOT_APPLICABLE")
    return 0


def main(argv: list[str] | None = None) -> int:
    event_name = os.environ.get("GITHUB_EVENT_NAME")
    if event_name and event_name != MERGE_GROUP_EVENT:
        return not_applicable(event_name)

    args = build_parser().parse_args(argv)
    if args.offline and args.protection_file:
        return incomplete("--protection-file cannot be combined with --offline")
    try:
        if args.offline:
            if not args.contexts_file:
                return incomplete("--offline requires --contexts-file")
            contexts = read_contexts_file(Path(args.contexts_file))
        elif args.contexts_file:
            contexts = read_contexts_file(Path(args.contexts_file))
        elif args.protection_file:
            try:
                payload = json.loads(
                    Path(args.protection_file).read_text(encoding="utf-8")
                )
            except (OSError, UnicodeError, json.JSONDecodeError) as exc:
                raise ProtectionPayloadError(
                    f"cannot read protection file: {exc}"
                ) from exc
            contexts = validate_protection_payload(payload)
        else:
            contexts = validate_protection_payload(
                fetch_with_retry(
                    args.repo, args.branch, os.environ.get("GITHUB_TOKEN")
                )
            )
    except ProtectionRateLimitedError as exc:
        return incomplete(
            f"RATE_LIMITED HTTP {exc.status}: {exc.body[:300]}"
        )
    except (
        OSError, UnicodeError, ValueError, ProtectionPayloadError
    ) as exc:
        return incomplete(str(exc))

    if not contexts:
        return incomplete("required context list is empty")
    if len(set(contexts)) != len(contexts):
        contexts = list(dict.fromkeys(contexts))

    selected, parse_errors = scan_workflows(
        Path(args.workflow_dir), set(contexts)
    )
    if parse_errors:
        for error in parse_errors:
            print(f"INCOMPLETE workflow parsing: {error}")
        return incomplete(f"{len(parse_errors)} workflow parsing error(s)")

    findings = []
    for filename, block in selected:
        findings.extend(scan_job(filename, block))

    try:
        entries = load_allowlist(Path(args.allowlist_file))
    except ValueError as exc:
        return incomplete(str(exc))

    remaining, expired, stale = evaluate_findings(
        findings, entries, TODAY()
    )
    for finding in remaining:
        print(
            f"PAYLOAD_DEPENDENCY {finding.context} "
            f"({finding.filename}:{finding.line}) {finding.token}"
        )
    for entry in expired:
        print(
            f"ALLOWLIST expired job={entry.job} token={entry.token} "
            f"expires_on={entry.expires_on.isoformat()}"
        )
    for entry in stale:
        print(f"ALLOWLIST stale job={entry.job} token={entry.token}")

    violations = len(remaining) + len(expired) + len(stale)
    if violations:
        print(
            "MERGE GROUP PAYLOAD DEPENDENCIES: "
            f"VIOLATION {violations} violation(s) across {len(contexts)} context(s)"
        )
        return 1
    print(
        f"MERGE GROUP PAYLOAD DEPENDENCIES: PASS {len(contexts)} context(s)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
