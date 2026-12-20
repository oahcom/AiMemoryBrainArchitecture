#!/usr/bin/env python3
"""Validate immutable quarantine attestations used by claim reconciliation."""
from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Callable, Pattern, Type

import yaml


def validate_quarantine_attestation(
    repo_root: Path,
    raw: str,
    expected_id: str,
    att_spec: str,
    refname: str,
    *,
    git_runner: Callable,
    incomplete_error: Type[RuntimeError],
    approved_issue_re: Pattern[str],
    hex40_re: Pattern[str],
    iso_utc_ts_re: Pattern[str],
) -> None:
    """Enforce canonical quarantine schema and sole-parent binding fail-closed."""
    try:
        att = yaml.safe_load(raw)
    except Exception as exc:
        raise incomplete_error(f"A_ATTESTATION_CORRUPT_YAML: {att_spec}: {exc}") from exc
    if not isinstance(att, dict):
        raise incomplete_error(f"A_ATTESTATION_INVALID: {att_spec}: not a YAML mapping")
    if type(att.get("schema_version")) is not int or att["schema_version"] != 1:
        raise incomplete_error(f"A_ATTESTATION_INVALID: {att_spec}: schema_version must be integer 1")
    if att.get("work_item_id") != expected_id:
        raise incomplete_error(f"A_ATTESTATION_INVALID: {att_spec}: work_item_id mismatch")
    if att.get("status") != "QUARANTINED":
        raise incomplete_error(f"A_ATTESTATION_INVALID: {att_spec}: status must be QUARANTINED")
    if att.get("authorization_established") is not False:
        raise incomplete_error(f"A_ATTESTATION_INVALID: {att_spec}: authorization_established must be false")

    approved_issue = att.get("approved_issue")
    if not isinstance(approved_issue, str) or approved_issue_re.fullmatch(approved_issue) is None:
        raise incomplete_error(f"A_ATTESTATION_INVALID: {att_spec}: approved_issue is invalid")
    nested = att.get("attestation")
    if not isinstance(nested, dict):
        raise incomplete_error(f"A_ATTESTATION_INVALID: {att_spec}: attestation must be a mapping")
    original_tip_sha = nested.get("original_tip_sha")
    if not isinstance(original_tip_sha, str) or hex40_re.fullmatch(original_tip_sha) is None:
        raise incomplete_error(
            f"A_ATTESTATION_INVALID: {att_spec}: original_tip_sha must be 40 lowercase hex chars"
        )

    parent_proc = git_runner(repo_root, "rev-list", "--parents", "-n", "1", refname)
    if parent_proc.returncode != 0:
        raise incomplete_error(
            f"A_ATTESTATION_INVALID: {att_spec}: cannot read claim ref parent: {parent_proc.stderr.strip()}"
        )
    commit_and_parents = parent_proc.stdout.split()
    if len(commit_and_parents) != 2:
        raise incomplete_error(f"A_ATTESTATION_INVALID: {att_spec}: claim ref must have exactly one parent")
    if original_tip_sha != commit_and_parents[1]:
        raise incomplete_error(
            f"A_ATTESTATION_INVALID: {att_spec}: original_tip_sha does not match sole parent"
        )

    reason = nested.get("reason")
    if not isinstance(reason, str) or not reason.strip():
        raise incomplete_error(f"A_ATTESTATION_INVALID: {att_spec}: attestation.reason must be non-empty")
    quarantined_at = nested.get("quarantined_at")
    if not isinstance(quarantined_at, str) or iso_utc_ts_re.fullmatch(quarantined_at) is None:
        raise incomplete_error(
            f"A_ATTESTATION_INVALID: {att_spec}: attestation.quarantined_at has invalid format"
        )
    try:
        datetime.fromisoformat(quarantined_at.replace("Z", "+00:00"))
    except ValueError as exc:
        raise incomplete_error(
            f"A_ATTESTATION_INVALID: {att_spec}: attestation.quarantined_at is not a valid timestamp"
        ) from exc
