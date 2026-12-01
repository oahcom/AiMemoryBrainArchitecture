#!/usr/bin/env python3
"""Detect pull-request-only payload dependencies in merge_group providers.

Only workflows that provide a required status context and declare
merge_group are inspected. Pull-request-only references are violations unless
they have a non-empty same-expression fallback or a valid, unexpired
allowlist entry.

The protection API fetch/retry implementation intentionally mirrors
check_merge_group_coverage.py rather than importing it. This keeps the
PAYLOAD_FETCHER, SLEEP, and TODAY test seams independent and avoids coupling
the detector's tests to the coverage checker's module state.

Offline mode requires an explicit --contexts-file. Governance documentation
is deliberately not used as a substitute for authoritative protection state.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

import yaml


DEFAULT_REPO = "oahcom/AiMemoryBrainArchitecture"
DEFAULT_BRANCH = "main"
DEFAULT_WORKFLOW_DIR = ".github/workflows"
DEFAULT_ALLOWLIST = (
    "scripts/ci/config/merge-group-payload-allowlist.yaml"
)

RATE_LIMIT_DELAYS = (5, 15, 45)
API_TIMEOUT_SECONDS = 20

MERGE_GROUP_EVENT = "merge_group"

DIRECT_TOKENS = (
    "github.event.pull_request",
    "github.event.number",
    "github.head_ref",
    "github.base_ref",
)

ENV_TOKENS = (
    "PR_BODY",
    "PR_NUMBER",
    "PR_TITLE",
)

PR_FIELD_PATTERN = re.compile(
    r"\b(?:"
    r"github\.event\.pull_request(?:\.[A-Za-z_][\w.-]*)?"
    r"|github\.event\.number"
    r"|github\.head_ref"
    r"|github\.base_ref"
    r")\b"
)

JOB_LINE_PATTERN = re.compile(
    r"^  ([A-Za-z0-9_.-]+):(?:[ \t]*(?:#.*)?)$"
)

EXEMPTION_PATTERN = re.compile(
    r"#\s*merge-group:\s*not-supported\s*\(([^)]*)\)"
)


class ProtectionHTTPError(Exception):
    """An HTTP error returned by the GitHub protection endpoint."""

    def __init__(self, status: int, body: str) -> None:
        self.status = status
        self.body = body
        super().__init__(f"HTTP {status}: {body[:300]}")


class ProtectionPayloadError(Exception):
    """The protection endpoint returned an unusable payload."""


class WorkflowLoader(yaml.BaseLoader):
    """Parse GitHub Actions YAML without YAML 1.1 boolean coercion."""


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
        return (self.context, self.token)


@dataclass(frozen=True)
class AllowlistEntry:
    job: str
    token: str
    reason: str
    work_item_id: str
    expires_on: dt.date

    @property
    def key(self) -> tuple[str, str]:
        return (self.job, self.token)


def fetch_protection_payload(
    repo: str,
    branch: str,
    token: str | None,
) -> Any:
    """Fetch the branch protection JSON payload from GitHub."""

    encoded_branch = urllib.parse.quote(branch, safe="")
    url = (
        "https://api.github.com/repos/"
        f"{repo}/branches/{encoded_branch}/protection"
    )

    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "check-merge-group-payload-dependencies",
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

        raise ProtectionHTTPError(exc.code, body) from exc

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


# Replaceable test seams.
PAYLOAD_FETCHER: Callable[
    [str, str, str | None],
    Any,
] = fetch_protection_payload

SLEEP: Callable[[float], None] = time.sleep

TODAY: Callable[[], dt.date] = dt.date.today


def fetch_with_retry(
    repo: str,
    branch: str,
    token: str | None,
) -> Any:
    """Fetch protection state with bounded rate-limit retries."""

    for attempt in range(len(RATE_LIMIT_DELAYS) + 1):
        try:
            return PAYLOAD_FETCHER(repo, branch, token)

        except ProtectionHTTPError as exc:
            is_rate_limited = (
                exc.status == 403
                and "rate limit" in exc.body.lower()
            )

            if (
                is_rate_limited
                and attempt < len(RATE_LIMIT_DELAYS)
            ):
                delay = RATE_LIMIT_DELAYS[attempt]
                print(
                    "NOTICE rate limit encountered; "
                    f"retry {attempt + 1}/3 in {delay}s"
                )
                SLEEP(delay)
                continue

            raise ProtectionPayloadError(
                f"GitHub protection API returned HTTP "
                f"{exc.status}: {exc.body[:300]}"
            ) from exc

        except ProtectionPayloadError:
            raise

        except Exception as exc:
            raise ProtectionPayloadError(
                f"protection fetch failed: {exc}"
            ) from exc

    raise ProtectionPayloadError(
        "protection fetch exhausted retries"
    )


def validate_protection_payload(payload: Any) -> list[str]:
    """Validate and extract required status contexts."""

    if not isinstance(payload, dict):
        raise ProtectionPayloadError(
            "protection response must be a JSON object"
        )

    required = payload.get("required_status_checks")

    if not isinstance(required, dict):
        raise ProtectionPayloadError(
            "required_status_checks is missing or invalid"
        )

    contexts = required.get("contexts")

    if not isinstance(contexts, list):
        raise ProtectionPayloadError(
            "required_status_checks.contexts must be a string list"
        )

    if not all(isinstance(context, str) for context in contexts):
        raise ProtectionPayloadError(
            "required_status_checks.contexts contains non-string values"
        )

    return contexts


def read_contexts_file(path: Path) -> list[str]:
    """Read one required context per line, allowing # comments."""

    content = path.read_text(encoding="utf-8")
    contexts = []

    for line in content.splitlines():
        value = line.split("#", 1)[0].strip()
        if value:
            contexts.append(value)

    return contexts


def parse_events(document: Any, path: Path) -> set[str]:
    """Extract workflow trigger event names."""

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
        if not all(isinstance(event, str) for event in triggers):
            raise ValueError(
                f"{path}: on list contains non-string event"
            )
        return set(triggers)

    if isinstance(triggers, dict):
        if not all(isinstance(event, str) for event in triggers):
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
    """Return (job id, externally visible job name) pairs."""

    if not isinstance(document, dict):
        raise ValueError(
            f"{path}: workflow root must be a mapping"
        )

    jobs = document.get("jobs")

    if not isinstance(jobs, dict) or not jobs:
        raise ValueError(
            f"{path}: jobs must be a non-empty mapping"
        )

    result = []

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

        result.append((job_id, name))

    return result


def extract_job_blocks(
    content: str,
    jobs: list[tuple[str, str]],
    path: Path,
) -> list[JobBlock]:
    """Map parsed jobs to their original physical source lines."""

    lines = content.splitlines()
    jobs_header = None

    for index, line in enumerate(lines):
        if re.match(r"^jobs:\s*(?:#.*)?$", line):
            jobs_header = index
            break

    if jobs_header is None:
        raise ValueError(
            f"{path}: cannot locate top-level jobs block"
        )

    positions: dict[str, int] = {}

    for index in range(jobs_header + 1, len(lines)):
        match = JOB_LINE_PATTERN.match(lines[index])
        if match:
            positions[match.group(1)] = index

    blocks = []

    for job_id, visible_name in jobs:
        if job_id not in positions:
            raise ValueError(
                f"{path}: cannot locate source block for job {job_id}"
            )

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
                job_id=job_id,
                visible_name=visible_name,
                start=start + 1,
                end=end,
                lines=tuple(lines[start:end]),
            )
        )

    return blocks


def scan_workflows(
    workflow_dir: Path,
    contexts: set[str],
) -> tuple[list[tuple[str, JobBlock]], list[str]]:
    """Return only required-context jobs that declare merge_group."""

    selected: list[tuple[str, JobBlock]] = []
    errors: list[str] = []

    if not workflow_dir.is_dir():
        return (
            selected,
            [f"workflow directory not found: {workflow_dir}"],
        )

    files = sorted(
        list(workflow_dir.glob("*.yml"))
        + list(workflow_dir.glob("*.yaml"))
    )

    if not files:
        return (
            selected,
            [f"no workflow files found: {workflow_dir}"],
        )

    for path in files:
        try:
            content = path.read_text(encoding="utf-8")
            document = yaml.load(
                content,
                Loader=WorkflowLoader,
            )

            events = parse_events(document, path)
            jobs = parse_jobs(document, path)

            if MERGE_GROUP_EVENT not in events:
                continue

            blocks = extract_job_blocks(
                content,
                jobs,
                path,
            )

            for block in blocks:
                if block.visible_name in contexts:
                    selected.append((path.name, block))

        except (
            OSError,
            UnicodeError,
            yaml.YAMLError,
            ValueError,
            TypeError,
        ) as exc:
            errors.append(f"{path.name}: {exc}")

    return selected, errors


def has_valid_job_exemption(block: JobBlock) -> bool:
    """Return whether the job contains a non-empty exemption reason."""

    for line in block.lines:
        for match in EXEMPTION_PATTERN.finditer(line):
            if match.group(1).strip():
                return True

    return False


def safe_expression_fallback(
    line: str,
    start: int,
    end: int,
) -> bool:
    """Recognize a non-empty || fallback in the same expression and line."""

    expression_start = line.rfind("${{", 0, start)

    if expression_start < 0:
        return False

    expression_end = line.find("}}", end)

    if expression_end < 0:
        return False

    expression = line[expression_start + 3:expression_end]
    relative_end = end - (expression_start + 3)
    remainder = expression[relative_end:]

    fallback = re.search(r"\|\|([\s\S]*)$", remainder)

    if fallback is None:
        return False

    operand = fallback.group(1).strip()

    if not operand:
        return False

    if operand.lower() in {
        "''",
        '""',
        "null",
        "0",
    }:
        return False

    return True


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
    if safe_expression_fallback(line, start, end):
        return

    findings.append(
        Finding(
            context=context,
            filename=filename,
            line=line_number,
            token=token,
        )
    )


def scan_job(
    filename: str,
    block: JobBlock,
) -> list[Finding]:
    """Scan a single raw job block and preserve physical line numbers."""

    if has_valid_job_exemption(block):
        return []

    findings: list[Finding] = []

    for offset, line in enumerate(block.lines):
        line_number = block.start + offset

        for token in DIRECT_TOKENS:
            pattern = re.compile(
                re.escape(token)
                + (
                    r"(?![A-Za-z0-9_])"
                    if token != "github.event.pull_request"
                    else r"(?![A-Za-z0-9_])"
                )
            )

            for match in pattern.finditer(line):
                add_match(
                    findings,
                    block.visible_name,
                    filename,
                    line_number,
                    line,
                    token,
                    match.start(),
                    match.end(),
                )

        for token in ENV_TOKENS:
            match = re.match(
                rf"^\s*{re.escape(token)}\s*:",
                line,
            )
            if match:
                findings.append(
                    Finding(
                        block.visible_name,
                        filename,
                        line_number,
                        token,
                    )
                )

        for token in ("HEAD_SHA", "BASE_SHA"):
            match = re.match(
                rf"^\s*{token}\s*:\s*(.*)$",
                line,
            )
            if match:
                value = match.group(1)
                pr_match = PR_FIELD_PATTERN.search(value)

                if pr_match:
                    findings.append(
                        Finding(
                            block.visible_name,
                            filename,
                            line_number,
                            token,
                        )
                    )

        for match in re.finditer(
            r"\bgh\s+pr\s+view\b",
            line,
        ):
            findings.append(
                Finding(
                    block.visible_name,
                    filename,
                    line_number,
                    "gh pr view",
                )
            )

        for match in re.finditer(
            r"pulls/(?:\{number\}|\$\{\{)",
            line,
        ):
            findings.append(
                Finding(
                    block.visible_name,
                    filename,
                    line_number,
                    "pulls/{number}",
                )
            )

    return findings


def load_allowlist(path: Path) -> list[AllowlistEntry]:
    """Load and validate allowlist entries."""

    if not path.exists():
        return []

    try:
        document = yaml.load(
            path.read_text(encoding="utf-8"),
            Loader=WorkflowLoader,
        )
    except (
        OSError,
        UnicodeError,
        yaml.YAMLError,
    ) as exc:
        raise ValueError(
            f"cannot read allowlist: {exc}"
        ) from exc

    if document is None:
        return []

    if isinstance(document, dict):
        raw_entries = document.get("entries")
    else:
        raw_entries = document

    if not isinstance(raw_entries, list):
        raise ValueError(
            "allowlist must be a list or contain an entries list"
        )

    entries = []

    for index, raw in enumerate(raw_entries):
        if not isinstance(raw, dict):
            raise ValueError(
                f"allowlist entry {index + 1} must be a mapping"
            )

        required_fields = (
            "job",
            "token",
            "reason",
            "work_item_id",
            "expires_on",
        )

        if not all(
            isinstance(raw.get(field), str)
            for field in required_fields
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
            expires_on = dt.date.fromisoformat(expires_text)
        except ValueError as exc:
            raise ValueError(
                f"allowlist entry {index + 1} has invalid expires_on"
            ) from exc

        entries.append(
            AllowlistEntry(
                job=raw["job"].strip(),
                token=raw["token"].strip(),
                reason=raw["reason"].strip(),
                work_item_id=raw["work_item_id"].strip(),
                expires_on=expires_on,
            )
        )

    return entries


def evaluate_findings(
    findings: list[Finding],
    entries: list[AllowlistEntry],
    today: dt.date,
) -> tuple[list[Finding], list[AllowlistEntry], list[AllowlistEntry]]:
    """Apply valid exemptions and identify expired and stale entries."""

    matched_keys = {
        finding.allowlist_key
        for finding in findings
    }

    active_entries = {
        entry.key: entry
        for entry in entries
        if entry.reason and entry.work_item_id
    }

    expired_entries = [
        entry
        for entry in active_entries.values()
        if entry.expires_on <= today
        and entry.key in matched_keys
    ]

    stale_entries = [
        entry
        for entry in active_entries.values()
        if entry.key not in matched_keys
    ]

    exempt_keys = {
        entry.key
        for entry in active_entries.values()
        if entry.expires_on > today
        and entry.key in matched_keys
    }

    remaining = [
        finding
        for finding in findings
        if finding.allowlist_key not in exempt_keys
    ]

    return remaining, expired_entries, stale_entries


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Detect pull-request-only payload dependencies "
            "in merge_group required-check providers."
        )
    )

    parser.add_argument(
        "--repo",
        default=os.environ.get(
            "GITHUB_REPOSITORY",
            DEFAULT_REPO,
        ),
    )
    parser.add_argument(
        "--branch",
        default=DEFAULT_BRANCH,
    )
    parser.add_argument(
        "--workflow-dir",
        default=DEFAULT_WORKFLOW_DIR,
    )
    parser.add_argument(
        "--contexts-file",
        default=None,
    )
    parser.add_argument(
        "--protection-file",
        default=None,
    )
    parser.add_argument(
        "--allowlist-file",
        default=DEFAULT_ALLOWLIST,
    )
    parser.add_argument(
        "--offline",
        action="store_true",
    )

    return parser


def incomplete(message: str) -> int:
    print(f"INCOMPLETE {message}")
    print(
        "MERGE GROUP PAYLOAD DEPENDENCIES: "
        f"INCOMPLETE {message}"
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
            if not args.contexts_file:
                return incomplete(
                    "--offline requires --contexts-file"
                )

            contexts = read_contexts_file(
                Path(args.contexts_file)
            )

        elif args.contexts_file:
            contexts = read_contexts_file(
                Path(args.contexts_file)
            )

        elif args.protection_file:
            try:
                payload = json.loads(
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

            contexts = validate_protection_payload(payload)

        else:
            payload = fetch_with_retry(
                args.repo,
                args.branch,
                os.environ.get("GITHUB_TOKEN"),
            )
            contexts = validate_protection_payload(payload)

    except (
        OSError,
        UnicodeError,
        ValueError,
        ProtectionPayloadError,
    ) as exc:
        return incomplete(str(exc))

    if not contexts:
        return incomplete("required context list is empty")

    if len(set(contexts)) != len(contexts):
        contexts = list(dict.fromkeys(contexts))

    selected, parse_errors = scan_workflows(
        Path(args.workflow_dir),
        set(contexts),
    )

    if parse_errors:
        for error in parse_errors:
            print(f"INCOMPLETE workflow parsing: {error}")

        return incomplete(
            f"{len(parse_errors)} workflow parsing error(s)"
        )

    findings = []

    for filename, block in selected:
        findings.extend(
            scan_job(filename, block)
        )

    try:
        entries = load_allowlist(
            Path(args.allowlist_file)
        )
    except ValueError as exc:
        return incomplete(str(exc))

    remaining, expired_entries, stale_entries = evaluate_findings(
        findings,
        entries,
        TODAY(),
    )

    for finding in remaining:
        print(
            f"PAYLOAD_DEPENDENCY {finding.context} "
            f"({finding.filename}:{finding.line}) "
            f"{finding.token}"
        )

    for entry in expired_entries:
        print(
            f"ALLOWLIST expired job={entry.job} "
            f"token={entry.token} expires_on="
            f"{entry.expires_on.isoformat()}"
        )

    for entry in stale_entries:
        print(
            f"ALLOWLIST stale job={entry.job} "
            f"token={entry.token}"
        )

    violations = (
        len(remaining)
        + len(expired_entries)
        + len(stale_entries)
    )

    if violations:
        print(
            "MERGE GROUP PAYLOAD DEPENDENCIES: "
            f"VIOLATION {violations} violation(s) across "
            f"{len(contexts)} context(s)"
        )
        return 1

    print(
        "MERGE GROUP PAYLOAD DEPENDENCIES: PASS "
        f"{len(contexts)} context(s)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
