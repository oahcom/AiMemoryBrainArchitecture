#!/usr/bin/env python3
"""Data models, inventory parsing, finding analysis, and debt/baseline loaders."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
from dataclasses import dataclass
from typing import Any, Iterable

from failure_set_diff import Failure, make_failure_key

DEFAULT_REPOSITORY = "oahcom/AiMemoryBrainArchitecture"
DEFAULT_WINDOW_DAYS = 30
DEFAULT_LIMIT = 200
DEFAULT_BASELINE = "scripts/ci/baselines/red-required-merges.txt"
DEFAULT_DEBT = "scripts/ci/baselines/red-required-merges-debt.json"
DEFAULT_REQUIRED_CONTEXTS = "scripts/ci/config/main-required-contexts.json"
CHECKER = "red-required-merges"
VIOLATION_TYPE = "RED_REQUIRED_MERGE"
SUPERSESSION_TYPE = "REQUIRED_CONTEXT_SUPERSESSION"
INPUT_IDENTITY_MARKER = "AI-GATE-INPUT-SHA256:"
INPUT_IDENTITY_RE = re.compile(r"^AI-GATE-INPUT-SHA256: ([0-9a-f]{64})$")
SHA_RE = re.compile(r"^[0-9a-f]{40}$")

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
            if output_summary is not None and not isinstance(output_summary, str):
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

    def render(self) -> str:
        return (
            f"{VIOLATION_TYPE} {self.merge_sha} {self.context} "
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


def _validate_contexts(contexts: Any) -> tuple[str, ...]:
    if not isinstance(contexts, list) or not contexts:
        raise Incomplete(
            "required-context inventory has no non-empty contexts list"
        )
    if any(not isinstance(item, str) or not item.strip() for item in contexts):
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
        raise Incomplete("required-context inventory must be a JSON object")

    if "contexts" in payload:
        contexts = _validate_contexts(payload.get("contexts"))
        return (
            RequiredContextInventory(
                effective_from=dt.datetime.min.replace(tzinfo=dt.timezone.utc),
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
        effective_from = parse_timestamp(raw_inventory.get("effective_from"))
        effective_until_value = raw_inventory.get("effective_until")
        effective_until = (
            None
            if effective_until_value is None
            else parse_timestamp(effective_until_value)
        )
        if effective_until is not None and effective_until <= effective_from:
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


def _required_contexts(path: str | None) -> tuple[RequiredContextInventory, ...]:
    """Load a local inventory document, retaining every declared interval."""
    if path is None:
        return (
            RequiredContextInventory(
                effective_from=dt.datetime.min.replace(tzinfo=dt.timezone.utc),
                effective_until=None,
                contexts=REQUIRED_CONTEXTS,
            ),
        )

    try:
        with open(path, "r", encoding="utf-8") as handle:
            payload = json.load(handle)
    except (OSError, json.JSONDecodeError) as exc:
        raise Incomplete(f"cannot read required-context inventory: {exc}") from exc

    return _parse_inventory_payload(payload)


def required_contexts_for_merge(
    inventories: Iterable[RequiredContextInventory],
    merged_at: dt.datetime,
) -> tuple[str, ...]:
    """Select the unique inventory active at merge time; never union fallback."""
    inventory_list = tuple(inventories)
    matches = [inv for inv in inventory_list if inv.contains(merged_at)]
    if len(matches) > 1:
        raise Incomplete(
            f"required-context inventories overlap at {isoformat_z(merged_at)}"
        )
    if len(matches) == 1:
        return matches[0].contexts
    raise Incomplete(
        f"no required-context inventory is effective at {isoformat_z(merged_at)}"
    )


def _pr_fields(pull: dict[str, Any]) -> tuple[int, str, str, dt.datetime]:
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
        latest_runs = [run for timestamp, run in entries if timestamp == latest_time]
        conclusions = {run.conclusion for run in latest_runs}
        if len(conclusions) != 1:
            details = [
                {
                    "id": run.run_id,
                    "conclusion": run.conclusion,
                    "completed_at": run.completed_at,
                }
                for run in sorted(latest_runs, key=lambda item: item.run_id)
            ]
            raise Incomplete(
                f"PR has ambiguous latest runs for context {context!r}: "
                f"{json.dumps(details, ensure_ascii=False, sort_keys=True)}"
            )
        selected[context] = max(latest_runs, key=lambda item: item.run_id)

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
        candidates.setdefault(run.name, []).append((completed_at, run))

    events: list[SupersessionFinding] = []
    for context, entries in candidates.items():
        ordered = sorted(entries, key=lambda entry: (entry[0], entry[1].run_id))
        for index, (_, earlier_run) in enumerate(ordered):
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
                    earlier_completed_at=isoformat_z(
                        parse_timestamp(earlier_run.completed_at)
                    ),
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
                    completed_at=isoformat_z(parse_timestamp(run.completed_at)),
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
            raise Incomplete(f"invalid baseline line {line_number}: {line!r}")
        merge_sha = parts[1]
        tail = parts[2].rsplit(" ", 3)
        if len(tail) != 4:
            raise Incomplete(f"invalid baseline line {line_number}: {line!r}")
        context, conclusion, completed_at, merged_at = tail
        if not SHA_RE.fullmatch(merge_sha):
            raise Incomplete(f"invalid baseline merge SHA on line {line_number}")
        if not context.strip() or not conclusion.strip():
            raise Incomplete(f"invalid baseline identity on line {line_number}")
        failures.append(
            Failure(
                key=make_failure_key(
                    CHECKER, VIOLATION_TYPE, merge_sha, context, conclusion
                ),
                evidence={"completed_at": completed_at, "merged_at": merged_at},
            )
        )
    return failures


DebtKey = tuple[str, str, str]

_DEBT_RECORD_FIELDS = {
    "merge_sha",
    "check_name",
    "failure_timestamp",
    "merge_timestamp",
    "debt_status",
    "evidence_reference",
}


def _debt_timestamp(value: Any, label: str) -> tuple[str, Any]:
    """Validate an explicit-offset timestamp and return canonical UTC key."""
    if not isinstance(value, str):
        raise Incomplete(f"debt {label} must be a timestamp string")
    if not re.search(r"(?:Z|[+-][0-9]{2}:[0-9]{2})$", value):
        raise Incomplete(f"debt {label} must include an explicit timezone")
    try:
        parsed = parse_timestamp(value)
        offset = parsed.utcoffset()
    except (TypeError, ValueError, OverflowError) as exc:
        raise Incomplete(f"debt {label} is not a valid timestamp: {value!r}") from exc
    if offset is None:
        raise Incomplete(f"debt {label} must include an explicit timezone")
    return isoformat_z(parsed), parsed


def load_debt(path: str | None) -> set[DebtKey]:
    """Load owner-maintained exact historical failure-event tombstones."""
    if path is None:
        return set()
    try:
        with open(path, "r", encoding="utf-8") as handle:
            payload = json.load(handle)
    except FileNotFoundError:
        return set()
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise Incomplete(f"cannot read debt ledger: {exc}") from exc

    if not isinstance(payload, dict):
        raise Incomplete("debt ledger must be a JSON object")
    if payload.get("schema_version") != 1:
        raise Incomplete(
            "unsupported debt ledger schema_version: "
            f"{payload.get('schema_version')!r}"
        )
    records = payload.get("records")
    if not isinstance(records, list):
        raise Incomplete("debt ledger records must be a list")

    result: set[DebtKey] = set()
    for index, record in enumerate(records, start=1):
        label = f"record {index}"
        if not isinstance(record, dict):
            raise Incomplete(f"debt {label} must be an object")
        if set(record) != _DEBT_RECORD_FIELDS:
            missing = sorted(_DEBT_RECORD_FIELDS - set(record))
            unknown = sorted(set(record) - _DEBT_RECORD_FIELDS)
            raise Incomplete(
                f"debt {label} has invalid fields "
                f"(missing={missing!r}, unknown={unknown!r})"
            )
        merge_sha = record["merge_sha"]
        check_name = record["check_name"]
        debt_status = record["debt_status"]
        evidence_reference = record["evidence_reference"]
        if not isinstance(merge_sha, str) or not SHA_RE.fullmatch(merge_sha):
            raise Incomplete(f"debt {label} has invalid merge_sha")
        if not isinstance(check_name, str) or not check_name.strip():
            raise Incomplete(f"debt {label} has invalid check_name")
        if debt_status not in ("active", "retired"):
            raise Incomplete(f"debt {label} has invalid debt_status")
        if not isinstance(evidence_reference, str) or not evidence_reference.strip():
            raise Incomplete(f"debt {label} has invalid evidence_reference")
        failure_key_timestamp, failure_dt = _debt_timestamp(
            record["failure_timestamp"], f"{label} failure_timestamp"
        )
        _, merge_dt = _debt_timestamp(
            record["merge_timestamp"], f"{label} merge_timestamp"
        )
        if failure_dt > merge_dt:
            raise Incomplete(
                f"debt {label} failure_timestamp is after merge_timestamp"
            )
        key = (merge_sha, check_name, failure_key_timestamp)
        if key in result:
            raise Incomplete(f"debt ledger contains duplicate event: {key!r}")
        result.add(key)

    return result


def debt_key_for_finding(finding: Finding) -> DebtKey:
    """Return the exact event identity; MISSING is never a debt event."""
    if finding.conclusion == "MISSING":
        raise Incomplete("MISSING cannot be represented as debt")
    failure_timestamp, _ = _debt_timestamp(
        finding.completed_at, "finding completed_at"
    )
    return (finding.merge_sha, finding.context, failure_timestamp)


def classify_new_failures(
    baseline: Iterable[Failure],
    debt: set[DebtKey],
    observed: Iterable[Finding],
) -> list[Failure]:
    """Apply legacy baseline identity and exact historical event debt."""
    baseline_list = [
        failure for failure in baseline if failure.key.subject[2] != "MISSING"
    ]
    baseline_keys = [failure.key for failure in baseline_list]
    if len(set(baseline_keys)) != len(baseline_keys):
        raise Incomplete("baseline contains duplicate failure identities")

    baseline_set = set(baseline_keys)
    seen_events: set[DebtKey] = set()
    new_failures: list[Failure] = []

    for finding in observed:
        if finding.conclusion == "MISSING":
            continue
        event_key = debt_key_for_finding(finding)
        if event_key in seen_events:
            raise Incomplete(f"duplicate observed failure event: {event_key!r}")
        seen_events.add(event_key)
        if finding.as_failure().key in baseline_set:
            continue
        if event_key in debt:
            continue
        new_failures.append(finding.as_failure())

    return new_failures
