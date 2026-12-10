#!/usr/bin/env python3
"""Claim authority drift gate (#1733).

A work-item claim has two independently stored representations:

* A: refs/heads/aid-claims/<AID>, whose tip contains the immutable claim record.
* B: refs/heads/work-item-claims, whose tip contains the claim registry.

The projection introduced by #1733 writes A into B as a saga. A successful
write to A does not prove that the projection reached B, and the existing
claim checkers independently validate their own authority. Neither can detect
a disagreement between them.

This gate compares both authorities without using the GitHub API. The Git
objects are the evidence: a remote-tracking ref identifies the A claim commit,
and the ledger ref identifies the B registry commit.

A newly created A-only claim is allowed 24 hours for its projection to arrive.
Projection writes are a saga, and failures—including interrupted or abandoned
parallel sessions—are a normal operational occurrence. The 24-hour window is
the boundary within which a human is expected to discover the failure and
repair the missing projection during one working day. A shorter window
repeatedly reports recoverable operational lag as a repository-wide violation;
a longer window would allow genuinely lost projections to remain invisible
for too long. After 24 hours, an unresolved A-only claim is drift.

The A-side claim record is immutable after creation, so its status remains
CLAIMED. Terminal status is projected in the B ledger and represented by
append-only A-side event refs; therefore A=CLAIMED with a terminal B status
is a normal terminal projection, not status drift.

Known historical drift is recorded in a ratchet baseline. New drift fails.
Resolved baseline entries are reported as BASELINE_STALE but deliberately do
not fail: removing an old disagreement is not work that the PR introducing
this gate owns. Unlike gate_ratchet.py, stale baseline entries therefore have
no adverse exit-code meaning.

A B tombstone is not an active disagreement merely because A no longer has
a matching row. Tombstones preserve historical occupancy and are not reusable.

    python scripts/ci/check_claim_authority_drift.py

Exit: 0 authorities agree, drift is baselined, or A-only is in flight;
       1 unbaselined drift;
       2 the authorities cannot be read or validated.

Exit 2 is never 0: unreadable evidence must not certify the authorities.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections import Counter
from datetime import date, datetime, time, timezone
from pathlib import Path
from typing import Any

import yaml


REPO_ROOT = Path.cwd()

DEFAULT_CLAIMS_REF_PREFIX = "refs/remotes/origin/aid-claims"
DEFAULT_LEDGER_REF = "refs/remotes/origin/work-item-claims"
DEFAULT_LEDGER_PATH = "14-ai-development/work-items/registry/work-item-claims.yaml"
DEFAULT_RECORDS_DIR = "scripts/ci/aid-claims/records"
DEFAULT_ATTESTATIONS_DIR = "scripts/ci/aid-claims/attestations"
DEFAULT_BASELINE = "scripts/ci/baselines/claim-authority-drift.txt"
DEFAULT_ORPHAN_BASELINE = "scripts/ci/baselines/aid-claim-orphan-refs.txt"
DEFAULT_GRACE_HOURS = 24.0

QUARANTINED = "QUARANTINED"
TOMBSTONE_STATUSES = {"MERGED", "ABANDONED", "EXPIRED"}
BASELINE_KINDS = {
    "A_ONLY",
    "B_ONLY_ACTIVE",
    "STATUS_MISMATCH",
    "BINDING_MISMATCH",
}

ATTESTATION_TEMPLATE = (
    "work_item_id",
    "status",
    "authorization_established",
    "approved_issue",
    "original_tip_sha",
    "reason",
    "quarantined_at",
)

A_REQUIRED_FIELDS = (
    "work_item_id",
    "status",
    "principal",
    "actor",
    "created_at",
    "expires_at",
    "nonce",
    "manifest_path",
)


class IncompleteError(Exception):
    """The evidence cannot support a comparison."""


def git(*args: str) -> subprocess.CompletedProcess[str]:
    """Read committed objects rather than trusting a working-tree projection."""
    return subprocess.run(
        ["git", *args],
        cwd=REPO_ROOT,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        check=False,
    )


def undecidable(reason: str) -> int:
    print(f"::error::claim authority drift cannot be determined: {reason}")
    print("CLAIM-AUTHORITY-DRIFT: INCOMPLETE")
    return 2


def parse_yaml(raw: str, description: str) -> Any:
    try:
        return yaml.safe_load(raw)
    except yaml.YAMLError as exc:
        raise IncompleteError(
            f"{description} contains invalid YAML: {str(exc)[:300]}"
        ) from exc


def read_git_file(ref: str, path: str, description: str) -> str:
    result = git("show", f"{ref}:{path}")
    if result.returncode != 0:
        raise IncompleteError(
            f"cannot read {description} {ref}:{path}: "
            f"{result.stderr.strip()[:300]}"
        )
    return result.stdout


def parse_timestamp(value: Any, description: str) -> datetime:
    """Parse supported YAML/Python timestamp representations as UTC.

    PyYAML's YAML 1.1 resolver turns unquoted ISO date/time scalars into
    datetime.datetime or datetime.date objects. Accept those native values
    as well as explicitly quoted ISO-8601 strings.
    """
    if isinstance(value, datetime):
        parsed = value
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)

    if isinstance(value, date):
        parsed = datetime.combine(value, time.min, tzinfo=timezone.utc)
        return parsed

    if not isinstance(value, str) or not value.strip():
        raise IncompleteError(f"{description} is missing or is not a timestamp")

    timestamp_text = value.strip()
    try:
        parsed = datetime.fromisoformat(
            timestamp_text[:-1] + "+00:00"
            if timestamp_text.endswith("Z")
            else timestamp_text
        )
    except ValueError as exc:
        raise IncompleteError(
            f"{description} is not a valid ISO-8601 timestamp: {value!r}"
        ) from exc

    if parsed.tzinfo is None:
        raise IncompleteError(f"{description} has no timezone")

    return parsed.astimezone(timezone.utc)


def load_a_record(raw: str, expected_id: str, description: str) -> dict[str, Any]:
    record = parse_yaml(raw, description)
    if not isinstance(record, dict):
        raise IncompleteError(f"{description} is not a YAML mapping")

    for field in ("work_item_id", "status", "target", "claim"):
        if field not in record:
            raise IncompleteError(f"{description} is missing required field {field}")

    claim = record["claim"]
    target = record["target"]
    if not isinstance(claim, dict):
        raise IncompleteError(f"{description} claim is not a mapping")
    if not isinstance(target, dict):
        raise IncompleteError(f"{description} target is not a mapping")

    for field in A_REQUIRED_FIELDS:
        if field in ("principal", "actor", "created_at", "expires_at", "nonce"):
            value = claim.get(field)
            if field not in claim:
                raise IncompleteError(
                    f"{description} is missing required field claim.{field}"
                )
        elif field == "manifest_path":
            value = target.get(field)
            if field not in target:
                raise IncompleteError(
                    f"{description} is missing required field target.manifest_path"
                )
        else:
            value = record.get(field)

        if field != "expires_at" and (
            value is None or (isinstance(value, str) and not value.strip())
        ):
            raise IncompleteError(
                f"{description} has an empty required field {field}"
            )

    if record["work_item_id"] != expected_id:
        raise IncompleteError(
            f"{description} work_item_id {record['work_item_id']!r} "
            f"does not match ref id {expected_id!r}"
        )

    parse_timestamp(claim["created_at"], f"{description} claim.created_at")
    parse_timestamp(claim["expires_at"], f"{description} claim.expires_at")

    if not isinstance(record["status"], str):
        raise IncompleteError(f"{description} status is not a string")
    if not isinstance(claim["principal"], str):
        raise IncompleteError(f"{description} claim.principal is not a string")
    if not isinstance(claim["actor"], str):
        raise IncompleteError(f"{description} claim.actor is not a string")
    if not isinstance(claim["nonce"], str):
        raise IncompleteError(f"{description} claim.nonce is not a string")
    if not isinstance(target["manifest_path"], str):
        raise IncompleteError(
            f"{description} target.manifest_path is not a string"
        )

    return record


def load_a_quarantine_attestation(
    raw: str,
    expected_id: str,
    description: str,
    ref: str,
) -> None:
    """Validate a quarantine attestation without granting A-side authority."""
    record = parse_yaml(raw, description)
    if not isinstance(record, dict):
        raise IncompleteError(f"{description} is not a YAML mapping")

    if type(record.get("schema_version")) is not int or record["schema_version"] != 1:
        raise IncompleteError(
            f"{description} schema_version must be integer 1"
        )

    if record.get("work_item_id") != expected_id:
        raise IncompleteError(
            f"{description} work_item_id does not match ref id {expected_id!r}"
        )

    if record.get("status") != QUARANTINED:
        raise IncompleteError(
            f"{description} status must be {QUARANTINED}"
        )

    if record.get("authorization_established") is not False:
        raise IncompleteError(
            f"{description} authorization_established must be false"
        )

    approved_issue = record.get("approved_issue")
    if (
        not isinstance(approved_issue, str)
        or re.fullmatch(
            r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+#[1-9][0-9]*",
            approved_issue,
        ) is None
    ):
        raise IncompleteError(
            f"{description} approved_issue is invalid"
        )

    attestation = record.get("attestation")
    if not isinstance(attestation, dict):
        raise IncompleteError(
            f"{description} attestation is not a mapping"
        )

    original_tip_sha = attestation.get("original_tip_sha")
    if (
        not isinstance(original_tip_sha, str)
        or re.fullmatch(r"[0-9a-f]{40}", original_tip_sha) is None
    ):
        raise IncompleteError(
            f"{description} original_tip_sha must be 40 lowercase hex characters"
        )

    parent_result = git("rev-list", "--parents", "-n", "1", ref)
    if parent_result.returncode != 0:
        raise IncompleteError(
            f"{description} cannot read claim ref parent: "
            f"{parent_result.stderr.strip()[:300]}"
        )

    commit_and_parents = parent_result.stdout.split()
    if len(commit_and_parents) != 2:
        raise IncompleteError(
            f"{description} claim ref must have exactly one parent"
        )

    if original_tip_sha != commit_and_parents[1]:
        raise IncompleteError(
            f"{description} original_tip_sha does not match the sole parent"
        )

    reason = attestation.get("reason")
    if not isinstance(reason, str) or not reason.strip():
        raise IncompleteError(
            f"{description} attestation.reason must be a non-empty string"
        )

    quarantined_at = attestation.get("quarantined_at")
    if (
        not isinstance(quarantined_at, str)
        or re.fullmatch(
            r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z",
            quarantined_at,
        ) is None
    ):
        raise IncompleteError(
            f"{description} attestation.quarantined_at has invalid format"
        )

    parse_timestamp(
        quarantined_at,
        f"{description} attestation.quarantined_at",
    )


def load_a_authority(args: argparse.Namespace) -> dict[str, dict[str, Any]]:
    records: dict[str, dict[str, Any]] = {}

    if args.offline:
        records_directory = REPO_ROOT / args.records_dir
        attestations_directory = REPO_ROOT / args.attestations_dir

        for directory, label in (
            (records_directory, "offline records"),
            (attestations_directory, "offline attestations"),
        ):
            if directory.exists() and not directory.is_dir():
                raise IncompleteError(
                    f"{label} path is not a directory: {directory}"
                )

        record_paths = (
            {
                path.stem: path
                for path in sorted(records_directory.glob("*.yaml"))
            }
            if records_directory.is_dir()
            else {}
        )
        attestation_paths = (
            {
                path.stem: path
                for path in sorted(attestations_directory.glob("*.yaml"))
            }
            if attestations_directory.is_dir()
            else {}
        )

        for work_item_id in sorted(set(record_paths) | set(attestation_paths)):
            if work_item_id in record_paths and work_item_id in attestation_paths:
                raise IncompleteError(
                    f"AID {work_item_id} has both a record and an attestation"
                )
            if work_item_id in attestation_paths:
                raise IncompleteError(
                    "offline quarantine attestation cannot certify authority "
                    "without its remote claim ref tip"
                )

            path = record_paths[work_item_id]
            try:
                raw = path.read_text(encoding="utf-8")
            except OSError as exc:
                raise IncompleteError(
                    f"cannot read offline A record {path}: {exc}"
                ) from exc

            records[work_item_id] = load_a_record(
                raw, work_item_id, f"A record {path}"
            )
        return records

    prefix = args.claims_ref_prefix.rstrip("/")
    refs_result = git("for-each-ref", "--format=%(refname)", prefix + "/")
    if refs_result.returncode != 0:
        raise IncompleteError(
            "cannot enumerate A claim refs: "
            + refs_result.stderr.strip()[:300]
        )

    refs = sorted(ref for ref in refs_result.stdout.splitlines() if ref)
    orphans = parse_orphan_baseline(REPO_ROOT / args.orphan_baseline)
    for ref in refs:
        work_item_id = ref.rsplit("/", 1)[-1]
        if not work_item_id:
            raise IncompleteError(f"invalid empty A claim ref: {ref}")

        if work_item_id in orphans:
            tip_result = git("rev-parse", "--verify", f"{ref}^{{commit}}")
            if tip_result.returncode != 0:
                raise IncompleteError(
                    f"cannot resolve A claim ref {ref}: "
                    f"{tip_result.stderr.strip()[:300]}"
                )
            tip = tip_result.stdout.strip()
            if orphans[work_item_id] == tip:
                print(f"LEGACY_UNBOUND {work_item_id} tip={tip}")
                continue

        record_path = (
            f"{args.records_dir.rstrip('/')}/{work_item_id}.yaml"
        )
        attestation_path = (
            f"{args.attestations_dir.rstrip('/')}/{work_item_id}.yaml"
        )

        record_probe = git("cat-file", "-t", f"{ref}:{record_path}")
        attestation_probe = git("cat-file", "-t", f"{ref}:{attestation_path}")

        has_record = (
            record_probe.returncode == 0 and record_probe.stdout.strip() == "blob"
        )
        has_attestation = (
            attestation_probe.returncode == 0
            and attestation_probe.stdout.strip() == "blob"
        )

        if has_record == has_attestation:
            raise IncompleteError(
                f"AID {work_item_id} must have exactly one of "
                f"{record_path} or {attestation_path} in {ref}"
            )

        if has_record:
            raw = read_git_file(ref, record_path, "A claim record")
            records[work_item_id] = load_a_record(
                raw, work_item_id, f"A record {ref}:{record_path}"
            )
        else:
            raw = read_git_file(ref, attestation_path, "A quarantine attestation")
            load_a_quarantine_attestation(
                raw,
                work_item_id,
                f"A quarantine attestation {ref}:{attestation_path}",
                ref,
            )
            # QUARANTINED reserves the AID but establishes no A-side authority.
            continue

    return records


def load_b_authority(args: argparse.Namespace) -> dict[str, dict[str, Any]]:
    if args.offline:
        path = REPO_ROOT / args.ledger_path
        try:
            raw = path.read_text(encoding="utf-8")
        except OSError as exc:
            raise IncompleteError(
                f"cannot read offline B ledger {path}: {exc}"
            ) from exc
    else:
        raw = read_git_file(
            args.ledger_ref, args.ledger_path, "B claim ledger"
        )

    ledger = parse_yaml(raw, "B claim ledger")
    if not isinstance(ledger, dict):
        raise IncompleteError("B ledger top-level YAML value is not a mapping")

    claims = ledger.get("claims")
    if not isinstance(claims, list):
        raise IncompleteError("B ledger claims is not a list")

    records: dict[str, dict[str, Any]] = {}

    for index, row in enumerate(claims):
        description = f"B ledger claims[{index}]"
        if not isinstance(row, dict):
            raise IncompleteError(f"{description} is not a mapping")

        work_item_id = row.get("work_item_id")
        if not isinstance(work_item_id, str) or not work_item_id.strip():
            raise IncompleteError(f"{description} has no valid work_item_id")

        if work_item_id in records:
            raise IncompleteError(
                f"duplicate work_item_id in B ledger: {work_item_id}"
            )

        status = row.get("status")
        if not isinstance(status, str) or not status.strip():
            raise IncompleteError(f"{description} has no valid status")

        if "pull_request" not in row:
            raise IncompleteError(
                f"{description} is missing required field pull_request"
            )

        owner = row.get("owner_work_item")
        if not isinstance(owner, str) or not owner.strip():
            raise IncompleteError(
                f"{description} has no valid owner_work_item"
            )

        records[work_item_id] = row

    return records


def parse_orphan_baseline(path: Path) -> dict[str, str]:
    """Registered claim refs whose tip is not a claim carrier.

    A claim ref is immutable and a ref that never carried records/ or
    attestations/ cannot be repaired without fabricating provenance, so the
    exact tip sha is pinned here. A different tip on the same AID is new drift.
    """
    entries: dict[str, str] = {}
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        # Absence of the ledger is not an exemption: every orphan ref then
        # fails closed. Only a present-but-malformed file is INCOMPLETE.
        return entries
    except OSError as exc:
        raise IncompleteError(
            f"cannot read orphan baseline {path}: {exc}"
        ) from exc

    for number, raw in enumerate(lines, 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        if len(parts) != 2:
            raise IncompleteError(
                f"orphan baseline line {number} must contain exactly AID and sha"
            )
        work_item_id, sha = parts
        entries[work_item_id] = sha

    return entries


def parse_baseline(path: Path) -> set[tuple[str, str]]:
    entries: set[tuple[str, str]] = set()
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        raise IncompleteError(f"cannot read baseline {path}: {exc}") from exc

    for number, raw in enumerate(lines, 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        if len(parts) != 2:
            raise IncompleteError(
                f"baseline line {number} must contain exactly KIND and id"
            )
        kind, work_item_id = parts
        if kind not in BASELINE_KINDS:
            raise IncompleteError(
                f"baseline line {number} has unknown kind {kind!r}"
            )
        entries.add((kind, work_item_id))

    return entries


def current_time(value: str | None) -> datetime:
    if value is None:
        return datetime.now(timezone.utc)
    return parse_timestamp(value, "--now")


def compare_authorities(
    a_records: dict[str, dict[str, Any]],
    b_records: dict[str, dict[str, Any]],
    now: datetime,
    grace_hours: float,
) -> tuple[list[str], list[str]]:
    """Return report lines and A-only records still inside the saga window."""
    lines: list[str] = []
    in_flight: list[str] = []

    a_ids = set(a_records)
    b_ids = set(b_records)

    for work_item_id in sorted(a_ids - b_ids):
        record = a_records[work_item_id]
        created = parse_timestamp(
            record["claim"]["created_at"],
            f"A record {work_item_id} claim.created_at",
        )
        age_hours = (now - created).total_seconds() / 3600.0

        if age_hours <= grace_hours:
            line = (
                f"IN_FLIGHT {work_item_id} "
                f"created_at={record['claim']['created_at']} "
                f"age_hours={age_hours:.2f}"
            )
            lines.append(line)
            in_flight.append(line)
        else:
            lines.append(f"A_ONLY {work_item_id}")

    for work_item_id in sorted(b_ids - a_ids):
        row = b_records[work_item_id]
        if row["status"] not in TOMBSTONE_STATUSES:
            lines.append(
                f"B_ONLY_ACTIVE {work_item_id} {row['status']}"
            )

    for work_item_id in sorted(a_ids & b_ids):
        a_record = a_records[work_item_id]
        b_record = b_records[work_item_id]

        a_status = a_record["status"]
        b_status = b_record["status"]

        if a_status == "CLAIMED" and b_status in TOMBSTONE_STATUSES:
            lines.append(
                f"PROJECTED_TERMINAL {work_item_id} "
                f"claim={a_status} ledger={b_status}"
            )
        elif a_status != b_status:
            lines.append(
                f"STATUS_MISMATCH {work_item_id} "
                f"claim={a_status} ledger={b_status}"
            )

        a_pr = a_record["claim"].get("pull_request_number")
        b_pr = b_record["pull_request"]
        if (
            b_status not in TOMBSTONE_STATUSES
            and a_pr is not None
            and a_pr != b_pr
        ):
            lines.append(
                f"BINDING_MISMATCH {work_item_id} pr "
                f"claim={a_pr if a_pr is not None else 'null'} "
                f"ledger={b_pr if b_pr is not None else 'null'}"
            )

        a_path = a_record["target"]["manifest_path"]
        b_path = (
            "14-ai-development/work-items/"
            f"{b_record['owner_work_item']}/manifest.yaml"
        )
        if a_path != b_path:
            lines.append(
                f"BINDING_MISMATCH {work_item_id} work_item "
                f"claim={a_path} ledger={b_path}"
            )

    return lines, in_flight


def identity(line: str) -> tuple[str, str] | None:
    parts = line.split()
    if len(parts) < 2:
        return None
    if parts[0] in BASELINE_KINDS:
        return parts[0], parts[1]
    return None


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Compare the AID claim refs with the work-item claim registry."
    )
    parser.add_argument(
        "--claims-ref-prefix",
        default=DEFAULT_CLAIMS_REF_PREFIX,
    )
    parser.add_argument("--ledger-ref", default=DEFAULT_LEDGER_REF)
    parser.add_argument("--ledger-path", default=DEFAULT_LEDGER_PATH)
    parser.add_argument("--records-dir", default=DEFAULT_RECORDS_DIR)
    parser.add_argument(
        "--attestations-dir",
        default=DEFAULT_ATTESTATIONS_DIR,
    )
    parser.add_argument("--baseline", default=DEFAULT_BASELINE)
    parser.add_argument(
        "--orphan-baseline", default=DEFAULT_ORPHAN_BASELINE
    )
    parser.add_argument("--grace-hours", type=float, default=DEFAULT_GRACE_HOURS)
    parser.add_argument("--now", default=None)
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--format", choices=("text", "schema"), default="text")
    args = parser.parse_args()

    if args.grace_hours < 0:
        return undecidable("--grace-hours must not be negative")

    try:
        now = current_time(args.now)
        a_records = load_a_authority(args)
        b_records = load_b_authority(args)
        baseline = parse_baseline(REPO_ROOT / args.baseline)

        lines, in_flight = compare_authorities(
            a_records, b_records, now, args.grace_hours
        )

        for line in lines:
            print(line)

        drift = {
            key: line
            for line in lines
            if (key := identity(line)) is not None
        }

        observed = set(drift)
        baselined = observed & baseline
        unbaselined = observed - baseline
        stale = baseline - observed

        for kind, work_item_id in sorted(baselined):
            print(f"BASELINED {kind} {work_item_id}")

        for kind, work_item_id in sorted(stale):
            print(f"BASELINE_STALE {kind} {work_item_id}")

        violations = [
            drift[key] for key in sorted(unbaselined)
        ]

        for line in violations:
            print(f"::error::{line}")

        verdict = "VIOLATION" if violations else "PASS"

        if args.format == "schema":
            counts = Counter(kind for kind, _ in observed)
            schema = {
                "verdict": verdict,
                "a_count": len(a_records),
                "b_count": len(b_records),
                "in_flight": in_flight,
                "violations": violations,
                "baselined": [
                    drift[key] for key in sorted(baselined)
                ],
                "baseline_stale": [
                    f"{kind} {work_item_id}"
                    for kind, work_item_id in sorted(stale)
                ],
                "counts_by_kind": dict(sorted(counts.items())),
            }
            print(json.dumps(schema, sort_keys=True))

        if verdict == "PASS":
            print(
                f"claim authorities agree within policy: "
                f"A={len(a_records)} B={len(b_records)} "
                f"in_flight={len(in_flight)} "
                f"baselined={len(baselined)}"
            )
            print("CLAIM-AUTHORITY-DRIFT: PASS")
            return 0

        print("CLAIM-AUTHORITY-DRIFT: VIOLATION")
        return 1

    except (IncompleteError, OSError, ValueError) as exc:
        return undecidable(str(exc))


if __name__ == "__main__":
    sys.exit(main())
