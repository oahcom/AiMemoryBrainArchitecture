#!/usr/bin/env python3
"""Offline preflight checks for pull-request bodies and local evidence files."""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts.governance.session_evidence.validate import (
    ValidationError,
    _extract_field,
    _parse_reference_lines,
    _parse_status,
    parse_pr_issue_table,
    parse_related_issues,
)

CLAIM_REF = "refs/remotes/origin/work-item-claims"
CLAIM_LEDGER = "14-ai-development/work-items/registry/work-item-claims.yaml"
ALLOCATION_REF_PREFIX = "refs/remotes/origin/aid-claims/"
ALLOCATION_RECORD_TEMPLATE = "scripts/ci/aid-claims/records/{work_item}.yaml"
DEFAULT_REPOSITORY = "oahcom/AiMemoryBrainArchitecture"

DEFAULT_AI_SESSION_EVIDENCE_EFFECTIVE_AT_UTC = "2026-12-01T00:00:00Z"
AI_SESSION_EVIDENCE_EFFECTIVE_AT_ENV = (
    "AI_SESSION_EVIDENCE_EFFECTIVE_AT_UTC"
)

WORK_ITEM_RE = re.compile(r"^AID-\d{4}-\d{3,}$")
CLAIM_ENTRY_RE = re.compile(r"^- work_item_id: (.+?)\s*$")
EXPIRED_STATUSES = {"EXPIRED", "EXPIRED_CLAIM", "CLAIM_EXPIRED"}


def _yaml_scalar(value: str) -> str | None:
    value = value.strip()
    if not value or value.lower() in {"null", "~"}:
        return None
    if len(value) >= 2 and value[0] == value[-1] == "'":
        return value[1:-1].replace("''", "'")
    if len(value) >= 2 and value[0] == value[-1] == '"':
        return value[1:-1].replace(r"\"", '"').replace(r"\\", "\\")
    return value


def _claim_entries(document: str) -> list[dict[str, str | None]]:
    """Parse only the top-level claims list and its four scalar fields."""
    lines = document.splitlines()
    claims_index = next(
        (i for i, line in enumerate(lines) if line.strip() == "claims:"),
        None,
    )
    if claims_index is None:
        raise ValueError("ledger has no claims: list")

    entries: list[dict[str, str | None]] = []
    current: dict[str, str | None] | None = None
    in_claims = False

    for line in lines[claims_index + 1:]:
        if not line.strip() or line.lstrip().startswith("#"):
            continue

        entry_match = CLAIM_ENTRY_RE.match(line)
        if entry_match:
            if current is not None:
                entries.append(current)
            current = {"work_item_id": _yaml_scalar(entry_match.group(1))}
            in_claims = True
            continue

        if not in_claims:
            if not line.startswith(" "):
                break
            continue

        field_match = re.match(
            r"^  (status|expires_at|pull_request|repository):(?:[ \t]*(.*))?$",
            line,
        )
        if field_match and current is not None:
            current[field_match.group(1)] = _yaml_scalar(
                field_match.group(2) or ""
            )

    if current is not None:
        entries.append(current)
    return entries


def _parse_expiry(value: str | None) -> datetime | None:
    if value is None:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"invalid expires_at timestamp {value!r}") from exc
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _parse_effective_at(value: str) -> datetime:
    """Parse the gate's effective instant, interpreting naive timestamps as UTC."""
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(
            f"invalid {AI_SESSION_EVIDENCE_EFFECTIVE_AT_ENV} timestamp "
            f"{value!r}"
        ) from exc

    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _claim_is_expired(
    entry: dict[str, str | None],
) -> tuple[bool, str | None]:
    status = (entry.get("status") or "").strip().upper()
    expiry_text = entry.get("expires_at")
    expiry = _parse_expiry(expiry_text)

    if status in EXPIRED_STATUSES:
        return True, expiry_text
    if expiry is not None and expiry <= datetime.now(timezone.utc):
        return True, expiry_text
    return False, expiry_text


def _format_claim_context(entry: dict[str, str | None]) -> str:
    details = []
    if entry.get("repository"):
        details.append(f"repository={entry['repository']}")
    if entry.get("pull_request"):
        details.append(f"pull_request={entry['pull_request']}")
    return f" ({', '.join(details)})" if details else ""


def _repository_slug_from_remote(remote: str) -> str | None:
    remote = remote.strip()
    if not remote:
        return None

    if remote.startswith("git@github.com:"):
        path = remote.split(":", 1)[1]
    else:
        parsed = urlparse(remote)
        if parsed.hostname not in {"github.com", "www.github.com"}:
            return None
        path = parsed.path.lstrip("/")

    path = path.removesuffix(".git").strip("/")
    parts = path.split("/")
    if len(parts) != 2 or not all(parts):
        return None
    return f"{parts[0]}/{parts[1]}"


def _historical_evidence_is_na(references: list[str]) -> bool:
    """Return whether a parsed mapping evidence cell represents only N/A."""
    if not references:
        return True

    return (
        len(references) == 1
        and references[0].strip().upper() == "N/A"
    )


class Preflight:
    def __init__(
        self,
        body: str,
        work_item: str,
        repo_root: Path,
        pull_request: int | None = None,
        clock: Any = None,
    ) -> None:
        self.body = body
        self.work_item = work_item
        self.repo_root = repo_root.resolve()
        self.pull_request = pull_request
        self.clock = clock or (lambda: datetime.now(timezone.utc))
        self.errors: list[str] = []
        self.warnings: list[str] = []

    def git_output(self, *args: str) -> str | None:
        try:
            result = subprocess.run(
                ["git", "-C", str(self.repo_root), *args],
                check=False,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=5,
            )
        except (OSError, subprocess.TimeoutExpired):
            return None
        if result.returncode:
            return None
        return result.stdout.strip()

    def _read_claim_pr_binding(
        self,
        ref: str,
        path: str,
        field: str,
        authority: str,
    ) -> int | None:
        document = self.git_output("show", f"{ref}:{path}")
        if document is None:
            self.errors.append(
                f"WORK_ITEM_ID_{authority}_UNAVAILABLE: cannot read "
                f"{ref}:{path}"
            )
            return None

        match = re.search(
            rf"^  {re.escape(field)}:[ \t]*(.*?)[ \t]*$",
            document,
            re.MULTILINE,
        )
        value = _yaml_scalar(match.group(1)) if match else None
        if value is None:
            self.errors.append(
                f"WORK_ITEM_ID_{authority}_PR_UNBOUND: "
                f"{self.work_item} has no {field} binding in {ref}:{path}"
            )
            return None

        if not re.fullmatch(r"[1-9]\d*", value):
            self.errors.append(
                f"WORK_ITEM_ID_{authority}_PR_INVALID: invalid "
                f"{field} value {value!r} in {ref}:{path}"
            )
            return None
        return int(value)

    def repository_slug(self) -> str:
        remote = self.git_output("config", "--get", "remote.origin.url")
        return _repository_slug_from_remote(remote or "") or DEFAULT_REPOSITORY

    def check_local_claim(self) -> None:
        """Check both local claim authorities without contacting GitHub."""
        if self.pull_request is None or self.pull_request <= 0:
            self.errors.append(
                "WORK_ITEM_ID_CLAIM_PR_REQUIRED: a positive --pull-request "
                "value is required to verify both claim authorities"
            )
            return

        allocation_ref = f"{ALLOCATION_REF_PREFIX}{self.work_item}"
        allocation_path = ALLOCATION_RECORD_TEMPLATE.format(
            work_item=self.work_item
        )
        if self.git_output(
            "show-ref", "--verify", "--quiet", allocation_ref
        ) is None:
            self.errors.append(
                f"WORK_ITEM_ID_ALLOCATION_UNAVAILABLE: missing "
                f"remote-tracking allocation ref {allocation_ref}"
            )
            return

        allocation_pr = self._read_claim_pr_binding(
            allocation_ref,
            allocation_path,
            "pull_request_number",
            "ALLOCATION",
        )

        if self.git_output("show-ref", "--verify", "--quiet", CLAIM_REF) is None:
            self.errors.append(
                f"WORK_ITEM_ID_CLAIM_LEDGER_UNAVAILABLE: missing "
                f"remote-tracking ledger ref {CLAIM_REF}"
            )
            return

        document = self.git_output("show", f"{CLAIM_REF}:{CLAIM_LEDGER}")
        if document is None:
            self.errors.append(
                f"WORK_ITEM_ID_CLAIM_LEDGER: {CLAIM_REF} does not contain "
                f"{CLAIM_LEDGER}"
            )
            return

        try:
            entries = _claim_entries(document)
        except ValueError as exc:
            self.errors.append(f"WORK_ITEM_ID_CLAIM_LEDGER: {exc}")
            return

        matching = [
            entry for entry in entries
            if entry.get("work_item_id") == self.work_item
        ]
        if not matching:
            self.errors.append(
                f"WORK_ITEM_ID_UNREGISTERED: {self.work_item} has no claim "
                f"in {CLAIM_REF}"
            )
            return

        if len(matching) != 1:
            self.errors.append(
                f"WORK_ITEM_ID_CLAIM_DUPLICATE: {self.work_item} appears "
                f"{len(matching)} times in {CLAIM_REF}"
            )
            return

        entry = matching[0]
        try:
            expired, expiry_text = _claim_is_expired(entry)
        except ValueError as exc:
            self.errors.append(f"WORK_ITEM_ID_CLAIM_LEDGER: {exc}")
            return

        if expired:
            self.errors.append(
                f"WORK_ITEM_ID_CLAIM_EXPIRED: {self.work_item} claim is "
                f"expired (expires_at={expiry_text or 'status marked expired'})"
                f"{_format_claim_context(entry)}"
            )
            return

        ledger_pr_value = entry.get("pull_request")
        if ledger_pr_value is None:
            self.errors.append(
                f"WORK_ITEM_ID_LEDGER_PR_UNBOUND: {self.work_item} has no "
                f"pull_request binding in {CLAIM_REF}"
            )
            return
        if not re.fullmatch(r"[1-9]\d*", ledger_pr_value):
            self.errors.append(
                "WORK_ITEM_ID_CLAIM_LEDGER: invalid pull_request value "
                f"{ledger_pr_value!r} for {self.work_item}"
            )
            return
        ledger_pr = int(ledger_pr_value)

        if allocation_pr is not None and allocation_pr != self.pull_request:
            self.errors.append(
                f"WORK_ITEM_ID_ALLOCATION_PR_MISMATCH: {self.work_item} is "
                f"allocated for PR #{allocation_pr}, not PR "
                f"#{self.pull_request}"
            )
        if ledger_pr != self.pull_request:
            self.errors.append(
                f"WORK_ITEM_ID_CLAIM_PR_MISMATCH: {self.work_item} is "
                f"projected for PR #{ledger_pr}, not PR #{self.pull_request}"
                f"{_format_claim_context(entry)}"
            )
        if allocation_pr is not None and allocation_pr != ledger_pr:
            self.errors.append(
                f"WORK_ITEM_ID_CLAIM_AUTHORITIES_PR_MISMATCH: {self.work_item} "
                f"has A-side PR #{allocation_pr} and B-side PR #{ledger_pr}"
            )

    def _validate_local_evidence_file(self, reference: str) -> None:
        """Validate a relative evidence path against the local worktree."""
        location = "PR Session Evidence"
        if not reference or reference != reference.strip():
            raise ValidationError(f"{location}: empty or whitespace-padded path")
        if "\\" in reference or reference.startswith("/"):
            raise ValidationError(f"{location}: non-canonical path: {reference}")
        parts = reference.split("/")
        if any(part in {"", ".", ".."} for part in parts):
            raise ValidationError(f"{location}: non-canonical path: {reference}")

        candidate = self.repo_root.joinpath(*parts)
        try:
            relative = candidate.relative_to(self.repo_root)
            del relative
            info = candidate.lstat()
        except OSError as exc:
            raise ValidationError(
                f"{location}: path does not exist: {reference}"
            ) from exc

        if candidate.is_symlink() or not candidate.is_file():
            raise ValidationError(
                f"{location}: target is not a regular file: {reference}"
            )
        if info.st_size <= 0:
            raise ValidationError(f"{location}: file is empty: {reference}")

    def _check_historical_issue_mappings(
        self,
        mapping: dict[int, tuple[str, list[str]]],
    ) -> None:
        # This deliberately uses only the effective instant, not guessed Issue
        # creation dates. Before that instant, every Issue is necessarily
        # historical, so the historical mapping rule can be enforced offline.
        # At or after the instant, Issue creation dates are needed to distinguish
        # historical from current Issues. Since this preflight has no network
        # access, it fails explicitly rather than guessing or accepting either
        # status. This avoids duplicating an unknowable GitHub fact locally.
        effective_text = os.environ.get(
            AI_SESSION_EVIDENCE_EFFECTIVE_AT_ENV,
            DEFAULT_AI_SESSION_EVIDENCE_EFFECTIVE_AT_UTC,
        )
        try:
            effective_at = _parse_effective_at(effective_text)
        except ValueError as exc:
            self.errors.append(f"ISSUE_MAPPING_EFFECTIVE_AT: {exc}")
            return

        now = self.clock()
        if now.tzinfo is None:
            now = now.replace(tzinfo=timezone.utc)
        now = now.astimezone(timezone.utc)

        if effective_at <= now:
            for issue_number in sorted(mapping):
                self.errors.append(
                    "ISSUE_MAPPING_CREATION_DATE_REQUIRED: "
                    f"Issue #{issue_number} creation date is unavailable "
                    "offline; cannot determine whether the historical "
                    "Issue mapping rule applies"
                )
            return

        for issue_number, row in sorted(mapping.items()):
            status, evidence_references = row
            if (
                status.strip().upper() != "LEGACY_UNDECLARED"
                or not _historical_evidence_is_na(evidence_references)
            ):
                self.errors.append(
                    "ISSUE_MAPPING_HISTORICAL_RULE: "
                    f"Issue #{issue_number} is historical before "
                    f"{AI_SESSION_EVIDENCE_EFFECTIVE_AT_ENV} "
                    f"({effective_at.isoformat()}); mapping must use "
                    "LEGACY_UNDECLARED and N/A"
                )

    def check_body(self) -> None:
        if not WORK_ITEM_RE.fullmatch(self.work_item):
            self.errors.append(
                f"WORK_ITEM_ID_INVALID: {self.work_item!r} is not a valid "
                "AID work-item ID"
            )

        repo = self.repository_slug()

        try:
            related_issues = parse_related_issues(self.body, repo)
        except (ValidationError, ValueError) as exc:
            self.errors.append(f"RELATED_ISSUES: {exc}")
            related_issues = []

        try:
            ai_value = _extract_field(self.body, "AI-assisted work")
            ai_status = _parse_status(ai_value, "PR description")
        except (ValidationError, ValueError) as exc:
            self.errors.append(f"AI_ASSISTED_WORK: {exc}")
            ai_status = None

        try:
            evidence_value = _extract_field(
                self.body, "Session Evidence reference(s)"
            )
            evidence_refs = _parse_reference_lines(
                evidence_value, "PR Session Evidence"
            )
        except (ValidationError, ValueError) as exc:
            self.errors.append(f"SESSION_EVIDENCE: {exc}")
            evidence_refs = []

        try:
            mapping = parse_pr_issue_table(self.body, repo)
        except (ValidationError, ValueError) as exc:
            self.errors.append(f"ISSUE_MAPPING: {exc}")
            mapping = {}

        if related_issues:
            missing = sorted(set(related_issues) - set(mapping))
            extra = sorted(set(mapping) - set(related_issues))
            if missing:
                self.errors.append(
                    "ISSUE_MAPPING_MISSING: no mapping row for issue(s) "
                    + ", ".join(str(number) for number in missing)
                )
            if extra:
                self.errors.append(
                    "ISSUE_MAPPING_EXTRA: mapping contains issue(s) not "
                    "listed under Related Issues: "
                    + ", ".join(str(number) for number in extra)
                )

        if mapping:
            self._check_historical_issue_mappings(mapping)

        if ai_status == "YES" and not evidence_refs:
            self.errors.append(
                "SESSION_EVIDENCE_REQUIRED: AI-assisted work is YES but "
                "no session evidence references were supplied"
            )
        elif ai_status == "NO" and evidence_refs:
            self.errors.append(
                "SESSION_EVIDENCE_NOT_APPLICABLE: AI-assisted work is NO, "
                "so evidence references must be N/A"
            )

        for reference in evidence_refs:
            try:
                self._validate_local_evidence_file(reference)
            except ValidationError as exc:
                self.errors.append(f"SESSION_EVIDENCE_PATH: {exc}")

    def run(self) -> int:
        self.check_body()
        if WORK_ITEM_RE.fullmatch(self.work_item):
            self.check_local_claim()

        for warning in self.warnings:
            print(warning)
        for error in self.errors:
            print(error)

        if self.errors:
            return 1

        print(
            "LOCAL PR BODY PREFLIGHT: PASS "
            "(body parsing and local evidence paths only)"
        )
        return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run offline PR-body and local evidence preflight checks."
    )
    parser.add_argument("--body", required=True, help="Path to PR body text file")
    parser.add_argument("--work-item", required=True, help="AID work-item ID")
    parser.add_argument(
        "--pull-request",
        type=int,
        default=None,
        help="Optional PR number to compare with the local work-item claim",
    )
    parser.add_argument(
        "--repo-root",
        default=".",
        help="Repository root (default: current directory)",
    )
    args = parser.parse_args(argv)

    body_path = Path(args.body)
    if not body_path.is_absolute():
        body_path = Path.cwd() / body_path
    try:
        body = body_path.read_text(encoding="utf-8")
    except OSError as exc:
        print(f"BODY_FILE: cannot read {body_path}: {exc}")
        return 2

    repo_root = Path(args.repo_root)
    if not repo_root.is_dir():
        print(f"REPO_ROOT: not a directory: {repo_root}")
        return 2

    return Preflight(
        body=body,
        work_item=args.work_item,
        repo_root=repo_root,
        pull_request=args.pull_request,
    ).run()


if __name__ == "__main__":
    raise SystemExit(main())
