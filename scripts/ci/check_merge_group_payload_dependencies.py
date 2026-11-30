#!/usr/bin/env python3
"""Check required merge_group workflows for pull-request-only payload dependencies.

Only workflows that provide a required status context and declare merge_group
are inspected. Dependencies that cannot be satisfied by a merge_group payload
must be explicitly suppressed or covered by a dated allowlist entry.

Protection fetching, retry behavior, payload validation, and YAML workflow
parsing are shared with check_merge_group_coverage.
"""

from __future__ import annotations

import argparse
import json
import os
import re
from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

import yaml

from check_merge_group_coverage import (
    DEFAULT_BRANCH,
    DEFAULT_REPO,
    DEFAULT_WORKFLOW_DIR,
    ProtectionPayloadError,
    WorkflowLoader,
    parse_events,
    parse_jobs,
    read_contexts_file,
    scan_workflows,
    validate_protection_payload,
)

from yaml.nodes import MappingNode


DEFAULT_ALLOWLIST = (
    "scripts/ci/baselines/merge-group-payload-allowlist.txt"
)

MERGE_GROUP_EVENT = "merge_group"

TODAY = datetime.now(timezone.utc).date()

DEPENDENCY_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "github.event.pull_request",
        re.compile(r"\bgithub\.event\.pull_request\b"),
    ),
    (
        "github.event.number",
        re.compile(r"\bgithub\.event\.number\b"),
    ),
    (
        "github.head_ref",
        re.compile(r"\bgithub\.head_ref\b"),
    ),
    (
        "github.base_ref",
        re.compile(r"\bgithub\.base_ref\b"),
    ),
)

ALWAYS_UNSAFE_ENV = frozenset({
    "PR_BODY",
    "PR_NUMBER",
    "PR_TITLE",
})

CONDITIONAL_ENV = frozenset({
    "HEAD_SHA",
    "BASE_SHA",
})

ENV_ASSIGNMENT_PATTERN = re.compile(
    r"^\s*(PR_BODY|PR_NUMBER|PR_TITLE|HEAD_SHA|BASE_SHA)"
    r"\s*:\s*(.*?)\s*$"
)

PR_FIELD_PATTERN = re.compile(
    r"\bpull_request\b"
    r"|\bgithub\.(?:head_ref|base_ref)\b"
    r"|\bgithub\.event\.number\b"
)

PR_EVENT_REFERENCE = re.compile(
    r"\bgithub\.event\.pull_request\b"
)

MERGE_GROUP_REFERENCE = re.compile(
    r"\bgithub\.event\.merge_group\."
)

DIRECT_PR_READ_PATTERNS: tuple[
    tuple[str, re.Pattern[str]],
    ...
] = (
    (
        "gh pr view",
        re.compile(r"\bgh\s+pr\s+view\b"),
    ),
    (
        "pulls/<number>",
        re.compile(
            r"\bpulls\s*/\s*(?:"
            r"\d+|<[^>]+>|\$\{\{[^}]+\}\}|\$[A-Za-z_][A-Za-z0-9_]*"
            r")"
        ),
    ),
    (
        "/pulls",
        re.compile(r"/pulls(?:[/?#\s]|$)"),
    ),
)

SUPPRESSION_PATTERN = re.compile(
    r"#\s*merge-group:\s*not-supported\s*\(([^)]*)\)",
    re.IGNORECASE,
)

ALLOWLIST_REQUIRED_FIELDS = frozenset({
    "job",
    "token",
    "reason",
    "work_item_id",
    "expires_on",
})

DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")


@dataclass(frozen=True)
class JobSource:
    """Source location and identity for one workflow job."""

    job_id: str
    visible_name: str
    start_line: int
    end_line: int


@dataclass(frozen=True)
class Finding:
    """One pull-request-only dependency in a qualifying job."""

    context: str
    filename: str
    line: int
    token: str
    job_id: str
    visible_name: str


@dataclass(frozen=True)
class AllowlistEntry:
    """A dated exception for one job and dependency token."""

    job: str
    token: str
    reason: str
    work_item_id: str
    expires_on: date
    index: int


@dataclass
class CheckResult:
    """Collected findings and violations from a local scan."""

    findings: list[Finding]
    violations: list[str]
    checked_contexts: set[str]


def _expression_bounds(
    line: str,
    position: int,
) -> tuple[int, int] | None:
    """Return the bounds of the GitHub expression containing a position."""

    start = line.rfind("${{", 0, position + 1)

    if start < 0:
        return None

    end = line.find("}}", position)

    if end < 0:
        return None

    return start + 3, end


def _reference_is_merge_group_fallback(
    expression: str,
    match_start: int,
    match_end: int,
) -> bool:
    """Check whether one PR reference is covered by an in-expression fallback."""

    for operator in re.finditer(r"\|\|", expression[match_end:]):
        operator_position = match_end + operator.start()
        right_side = expression[
            operator_position + len("||"):
        ]

        if MERGE_GROUP_REFERENCE.search(right_side):
            return True

    for colon in re.finditer(r":", expression[match_end:]):
        colon_position = match_end + colon.start()
        right_side = expression[colon_position + 1:]

        if MERGE_GROUP_REFERENCE.search(right_side):
            return True

    return False


def _has_unprotected_pr_event_reference(expression: str) -> bool:
    """Return whether any PR event reference lacks a merge_group fallback."""

    matches = list(PR_EVENT_REFERENCE.finditer(expression))

    if not matches:
        return False

    for match in matches:
        if not _reference_is_merge_group_fallback(
            expression,
            match.start(),
            match.end(),
        ):
            return True

    return False


def _line_has_unprotected_pr_event_reference(line: str) -> bool:
    """Check PR event references independently within each expression."""

    matches = list(PR_EVENT_REFERENCE.finditer(line))

    if not matches:
        return False

    for match in matches:
        bounds = _expression_bounds(
            line,
            match.start(),
        )

        if bounds is None:
            return True

        expression_start, expression_end = bounds
        expression = line[
            expression_start:expression_end
        ]

        relative_start = match.start() - expression_start
        relative_end = match.end() - expression_start

        if not _reference_is_merge_group_fallback(
            expression,
            relative_start,
            relative_end,
        ):
            return True

    return False


def load_protection_payload(args: argparse.Namespace) -> Any:
    """Load a local protection payload or fetch authoritative platform state."""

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
            ValueError,
        ) as exc:
            raise ProtectionPayloadError(
                f"cannot read protection file: {exc}"
            ) from exc

    from check_merge_group_coverage import fetch_with_retry

    return fetch_with_retry(
        args.repo,
        args.branch,
        os.environ.get("GITHUB_TOKEN"),
    )


def load_contexts(args: argparse.Namespace) -> list[str]:
    """Resolve required contexts using the configured source precedence."""

    if args.contexts_file:
        try:
            return read_contexts_file(
                Path(args.contexts_file)
            )
        except (
            OSError,
            UnicodeError,
            ValueError,
        ) as exc:
            raise ProtectionPayloadError(
                f"cannot read contexts file: {exc}"
            ) from exc

    if args.protection_file:
        return validate_protection_payload(
            load_protection_payload(args)
        )

    if args.offline:
        raise ProtectionPayloadError(
            "--offline requires --contexts-file or --protection-file"
        )

    return validate_protection_payload(
        load_protection_payload(args)
    )


def _mapping_value(
    node: MappingNode,
    key: str,
) -> Any | None:
    """Return the YAML mapping value node for a string key."""

    if not isinstance(node, MappingNode):
        return None

    for key_node, value_node in node.value:
        if getattr(key_node, "value", None) == key:
            return value_node

    return None


def extract_job_sources(
    content: str,
    document: Any,
    path: Path,
) -> list[JobSource]:
    """Extract exact job source ranges using YAML source marks."""

    root_node = yaml.compose(
        content,
        Loader=WorkflowLoader,
    )

    if not isinstance(root_node, MappingNode):
        raise ValueError(
            f"{path}: workflow root must be a mapping"
        )

    jobs_node = _mapping_value(
        root_node,
        "jobs",
    )

    if not isinstance(jobs_node, MappingNode):
        raise ValueError(
            f"{path}: jobs must be a mapping"
        )

    parsed_jobs = dict(
        parse_jobs(
            document,
            path,
        )
    )

    lines = content.splitlines()
    result: list[JobSource] = []

    for key_node, value_node in jobs_node.value:
        job_id = getattr(
            key_node,
            "value",
            None,
        )

        if not isinstance(job_id, str):
            raise ValueError(
                f"{path}: job id must be a string"
            )

        if job_id not in parsed_jobs:
            raise ValueError(
                f"{path}: cannot associate job source range: {job_id}"
            )

        visible_name = parsed_jobs[job_id]

        start_line = key_node.start_mark.line + 1
        end_line = value_node.end_mark.line

        if end_line < start_line:
            raise ValueError(
                f"{path}: invalid source range for job {job_id}"
            )

        if start_line > len(lines):
            raise ValueError(
                f"{path}: job source line is outside the workflow"
            )

        result.append(
            JobSource(
                job_id=job_id,
                visible_name=visible_name,
                start_line=start_line,
                end_line=end_line,
            )
        )

    return result


def detect_line_dependencies(line: str) -> list[str]:
    """Find dependency tokens on one original source line.

    Environment variable assignment names take precedence over expression
    tokens on the same line. A merge_group fallback protects PR event
    references only when every occurrence is covered by that fallback.
    """

    env_match = ENV_ASSIGNMENT_PATTERN.match(line)

    if env_match:
        env_name = env_match.group(1)
        expression = env_match.group(2)

        has_unprotected_pr_reference = (
            _line_has_unprotected_pr_event_reference(expression)
        )

        if not has_unprotected_pr_reference:
            if env_name in ALWAYS_UNSAFE_ENV:
                if PR_FIELD_PATTERN.search(expression):
                    return []
                return [env_name]

            if (
                env_name in CONDITIONAL_ENV
                and PR_FIELD_PATTERN.search(expression)
            ):
                return []

        if env_name in ALWAYS_UNSAFE_ENV:
            return [env_name]

        if (
            env_name in CONDITIONAL_ENV
            and PR_FIELD_PATTERN.search(expression)
        ):
            return [env_name]

    tokens: list[str] = []

    for token, pattern in DEPENDENCY_PATTERNS:
        if token == "github.event.pull_request":
            if _line_has_unprotected_pr_event_reference(line):
                tokens.append(token)
        elif pattern.search(line):
            tokens.append(token)

    for token, pattern in DIRECT_PR_READ_PATTERNS:
        if pattern.search(line):
            tokens.append(token)

    return list(dict.fromkeys(tokens))


def _suppression_reason(line: str) -> str | None:
    """Return a non-empty explicit suppression reason, if present."""

    match = SUPPRESSION_PATTERN.search(line)

    if match is None:
        return None

    reason = match.group(1).strip()

    if not reason:
        return None

    return reason


def load_allowlist(path: Path) -> list[AllowlistEntry]:
    """Read and strictly validate the dated YAML allowlist."""

    try:
        content = path.read_text(
            encoding="utf-8"
        )

        document = yaml.load(
            content,
            Loader=WorkflowLoader,
        )

    except (
        OSError,
        UnicodeError,
        yaml.YAMLError,
    ) as exc:
        raise ValueError(
            f"cannot read or parse allowlist {path}: {exc}"
        ) from exc

    if not isinstance(document, dict):
        raise ValueError(
            "allowlist root must be a mapping"
        )

    raw_entries = document.get("entries")

    if not isinstance(raw_entries, list):
        raise ValueError(
            "allowlist entries must be a list"
        )

    entries: list[AllowlistEntry] = []

    for index, raw in enumerate(raw_entries):
        if not isinstance(raw, dict):
            raise ValueError(
                f"allowlist entry {index + 1} must be a mapping"
            )

        missing = ALLOWLIST_REQUIRED_FIELDS.difference(
            raw.keys()
        )

        if missing:
            raise ValueError(
                f"allowlist entry {index + 1} is missing fields: "
                f"{', '.join(sorted(missing))}"
            )

        for field in ALLOWLIST_REQUIRED_FIELDS:
            value = raw[field]

            if not isinstance(value, str) or not value.strip():
                raise ValueError(
                    f"allowlist entry {index + 1} has invalid {field}"
                )

        date_text = raw["expires_on"]

        if DATE_PATTERN.fullmatch(date_text) is None:
            raise ValueError(
                f"allowlist entry {index + 1} expires_on "
                "must be a UTC YYYY-MM-DD date"
            )

        try:
            expires_on = date.fromisoformat(
                date_text
            )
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
                index=index,
            )
        )

    return entries


def _job_is_suppressed(
    source: JobSource,
    lines: list[str],
) -> bool:
    """Check for an explicit suppression within the job or finding line."""

    for line_number in range(
        source.start_line,
        min(source.end_line, len(lines)) + 1,
    ):
        if _suppression_reason(
            lines[line_number - 1]
        ) is not None:
            return True

    return False


def scan_dependencies(
    contexts: list[str],
    workflow_dir: Path,
    allowlist_entries: list[AllowlistEntry],
    today: date | None = None,
) -> CheckResult:
    """Scan qualifying merge_group jobs and apply explicit exceptions."""

    reference_date = today if today is not None else TODAY

    providers, parse_errors = scan_workflows(
        workflow_dir
    )

    if parse_errors:
        raise ValueError(
            "workflow parsing: " + "; ".join(parse_errors)
        )

    workflow_files = sorted(
        list(workflow_dir.glob("*.yml"))
        + list(workflow_dir.glob("*.yaml"))
    )

    if not workflow_files:
        raise ValueError(
            f"no workflow files found in {workflow_dir}"
        )

    findings: list[Finding] = []
    violations: list[str] = []
    checked_contexts: set[str] = set()

    used_allowlist: set[int] = set()
    expired_entries: set[int] = set()

    for entry in allowlist_entries:
        if entry.expires_on < reference_date:
            expired_entries.add(
                entry.index
            )

            violations.append(
                "ALLOWLIST_EXPIRED "
                f"job={entry.job} token={entry.token} "
                f"work_item_id={entry.work_item_id} "
                f"expires_on={entry.expires_on.isoformat()}"
            )

    for path in workflow_files:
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

            if MERGE_GROUP_EVENT not in events:
                continue

            job_sources = extract_job_sources(
                content,
                document,
                path,
            )

        except (
            OSError,
            UnicodeError,
            yaml.YAMLError,
            ValueError,
            TypeError,
        ) as exc:
            raise ValueError(
                f"{path.name}: {exc}"
            ) from exc

        source_lines = content.splitlines()

        for source in job_sources:
            context = source.visible_name

            if context not in contexts:
                continue

            checked_contexts.add(context)

            if not providers.get(context):
                continue

            suppressed = _job_is_suppressed(
                source,
                source_lines,
            )

            line_end = min(
                source.end_line,
                len(source_lines),
            )

            job_findings: list[Finding] = []

            for line_number in range(
                source.start_line,
                line_end + 1,
            ):
                original_line = source_lines[
                    line_number - 1
                ]

                tokens = detect_line_dependencies(
                    original_line
                )

                for token in tokens:
                    job_findings.append(
                        Finding(
                            context=context,
                            filename=path.name,
                            line=line_number,
                            token=token,
                            job_id=source.job_id,
                            visible_name=source.visible_name,
                        )
                    )

            if suppressed:
                continue

            for finding in job_findings:
                matching_entries = [
                    entry
                    for entry in allowlist_entries
                    if (
                        entry.index not in expired_entries
                        and entry.job in {
                            finding.job_id,
                            finding.visible_name,
                        }
                        and entry.token == finding.token
                    )
                ]

                if matching_entries:
                    for entry in matching_entries:
                        used_allowlist.add(
                            entry.index
                        )

                    continue

                findings.append(
                    finding
                )

                violations.append(
                    "PAYLOAD_DEPENDENCY "
                    f"{finding.context} "
                    f"({finding.filename}:{finding.line}) "
                    f"{finding.token}"
                )

    for entry in allowlist_entries:
        if (
            entry.index not in expired_entries
            and entry.index not in used_allowlist
        ):
            violations.append(
                "ALLOWLIST_STALE "
                f"job={entry.job} token={entry.token} "
                f"work_item_id={entry.work_item_id}"
            )

    return CheckResult(
        findings=findings,
        violations=violations,
        checked_contexts=checked_contexts,
    )


def build_parser() -> argparse.ArgumentParser:
    """Build the command-line interface."""

    parser = argparse.ArgumentParser(
        description=(
            "Check required merge_group workflows for "
            "pull-request-only payload dependencies."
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
        help="Required context list, one context per line",
    )

    parser.add_argument(
        "--protection-file",
        default=None,
        help="Local GitHub branch protection JSON payload",
    )

    parser.add_argument(
        "--offline",
        action="store_true",
        help="Only use local workflow and protection/context files",
    )

    parser.add_argument(
        "--allowlist",
        default=DEFAULT_ALLOWLIST,
        help="YAML allowlist for explicitly accepted dependencies",
    )

    return parser


def incomplete(message: str) -> int:
    """Print the required incomplete summary and return its exit status."""

    print(
        f"MERGE GROUP PAYLOAD DEPENDENCIES: INCOMPLETE {message}"
    )

    return 2


def main(argv: list[str] | None = None) -> int:
    """Run the merge_group payload dependency check."""

    args = build_parser().parse_args(argv)

    if args.offline and not (
        args.contexts_file or args.protection_file
    ):
        return incomplete(
            "--offline requires --contexts-file or --protection-file"
        )

    try:
        contexts = load_contexts(
            args
        )

        if not contexts:
            return incomplete(
                "required context list is empty"
            )

        allowlist_entries = load_allowlist(
            Path(args.allowlist)
        )

        result = scan_dependencies(
            contexts=contexts,
            workflow_dir=Path(args.workflow_dir),
            allowlist_entries=allowlist_entries,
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

    for violation in result.violations:
        print(violation)

    if result.violations:
        print(
            "MERGE GROUP PAYLOAD DEPENDENCIES: VIOLATION "
            f"{len(result.violations)} violation(s) across "
            f"{len(result.checked_contexts)} context(s)"
        )

        return 1

    print(
        "MERGE GROUP PAYLOAD DEPENDENCIES: PASS "
        f"{len(result.checked_contexts)} context(s)"
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
