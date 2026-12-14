#!/usr/bin/env python3
"""Read-only lifecycle auditor for immutable ``refs/heads/aid-claims/AID-*`` refs.

Repository branch rulesets prohibit deleting ``refs/heads/aid-claims/AID-*``
references. Once a work item's manifest is registered on the base tree, its
claim ref is retired logically rather than deleted:

  RETIRED_HISTORICAL     ID is on the base tree and its effective PR (after
                         resolving ``PR_BOUND`` / ``CLAIM_RELEASED`` events)
                         is verified ``MERGED``. The ref is historical merge
                         evidence and can no longer authorise a new use.
  STALE_CONTESTED        ID is on the base tree, but the effective PR is still
                         ``OPEN`` or ``CLOSED`` (unmerged): ``CLAIM_TREE_MISMATCH``.
  STALE_UNVERIFIED       ID is on the base tree, but no PR merge state can be
                         attributed (or offline mode skipped PR lookup):
                         ``CLAIM_UNVERIFIED``.
  STALE_INVALID          ID is on the base tree, but the claim record or event
                         chain is structurally invalid: ``CLAIM_INVALID``.
  QUARANTINED            Claim ref carries a ``QUARANTINED`` attestation and
                         permanently blocks reuse.
  ACTIVE_UNREGISTERED    ID is not yet on the base tree and record status is
                         ``CLAIMED``.
  TERMINAL_UNREGISTERED  ID is not on the base tree and record status is a
                         permanent tombstone (``MERGED``/``ABANDONED``/``EXPIRED``).
  INVALID_UNREGISTERED   ID is not on the base tree and record is unreadable or
                         has an unknown status.
  UNVERIFIED_UNREGISTERED
                         ID is not on the base tree and offline mode skipped live
                         GitHub PR state/attribution lookup.

Exit codes:
  0  Audit completed (and no stale in-base violations when ``--fail-on-stale``
     is set).
  1  ``--fail-on-stale`` was set and at least one ``STALE_*`` finding exists.
  2  ``INCOMPLETE``: git refs, trees, or required GitHub API state could not
     be read.
"""
from __future__ import annotations

import argparse
import json
import re
from datetime import datetime
import sys
from dataclasses import asdict, dataclass

try:  # direct invocation: python3 scripts/ci/audit_stale_work_item_claims.py
    import check_work_item_claims as _claims
    import work_item_claim_events as _events
except ImportError:  # package import: scripts.ci.audit_stale_work_item_claims
    from scripts.ci import check_work_item_claims as _claims
    from scripts.ci import work_item_claim_events as _events

RETIRED_HISTORICAL = "RETIRED_HISTORICAL"
STALE_CONTESTED = "STALE_CONTESTED"
STALE_UNVERIFIED = "STALE_UNVERIFIED"
STALE_INVALID = "STALE_INVALID"
QUARANTINED = "QUARANTINED"
ACTIVE_UNREGISTERED = "ACTIVE_UNREGISTERED"
TERMINAL_UNREGISTERED = "TERMINAL_UNREGISTERED"
INVALID_UNREGISTERED = "INVALID_UNREGISTERED"
UNVERIFIED_UNREGISTERED = "UNVERIFIED_UNREGISTERED"

STALE_STATES = frozenset({STALE_CONTESTED, STALE_UNVERIFIED, STALE_INVALID})
VALID_RECORD_STATUSES = frozenset({"CLAIMED"}) | frozenset(_claims.TERMINAL_STATUSES)
REQUIRED_CLAIM_IDENTITY_FIELDS = (
    "principal",
    "actor",
    "created_at",
    "expires_at",
    "nonce",
)
UTC_RFC3339_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?Z$")


def _valid_utc_timestamp(value: object) -> bool:
    """Require the repository's UTC RFC3339 spelling and a real calendar time."""
    if not isinstance(value, str) or UTC_RFC3339_RE.fullmatch(value) is None:
        return False
    try:
        datetime.fromisoformat(value[:-1] + "+00:00")
    except ValueError:
        return False
    return True


def _validate_claim_record(
    record: object, work_item_id: str, ref_sha: str | None = None
) -> str | None:
    """Validate structural invariants of a parsed claim record before classification.

    Returns a ``CLAIM_INVALID`` diagnostic string when malformed, or ``None`` when valid.
    """
    if not isinstance(record, dict):
        return (
            f"CLAIM_INVALID {work_item_id}: claim record must be a mapping, "
            f"got {type(record).__name__}"
        )

    schema_version = record.get("schema_version")
    if (
        isinstance(schema_version, bool)
        or not isinstance(schema_version, int)
        or schema_version != 1
    ):
        return (
            f"CLAIM_INVALID {work_item_id}: missing or unsupported "
            f"schema_version={schema_version!r} (expected 1)"
        )

    rec_aid = record.get("work_item_id")
    if not isinstance(rec_aid, str) or rec_aid != work_item_id:
        return (
            f"CLAIM_INVALID {work_item_id}: record work_item_id={rec_aid!r} "
            f"does not match ref {work_item_id!r}"
        )

    status = record.get("status")
    if not isinstance(status, str) or status not in VALID_RECORD_STATUSES:
        return (
            f"CLAIM_INVALID {work_item_id}: invalid claim status={status!r} "
            f"(allowed: {sorted(VALID_RECORD_STATUSES)})"
        )

    claim = record.get("claim")
    if not isinstance(claim, dict):
        return (
            f"CLAIM_INVALID {work_item_id}: claim block is missing or not a mapping, "
            f"got {type(claim).__name__}"
        )
    for key in REQUIRED_CLAIM_IDENTITY_FIELDS:
        val = claim.get(key)
        if not isinstance(val, str) or not val.strip():
            return f"CLAIM_INVALID {work_item_id}: claim.{key} is missing or invalid"
    for key in ("created_at", "expires_at"):
        val = claim[key]
        if not _valid_utc_timestamp(val):
            return (
                f"CLAIM_INVALID {work_item_id}: claim.{key}={val!r} "
                "is not a valid UTC RFC 3339 timestamp"
            )
    pr_num = claim.get("pull_request_number")
    if pr_num is not None and (
        isinstance(pr_num, bool) or not isinstance(pr_num, int) or pr_num <= 0
    ):
        return (
            f"CLAIM_INVALID {work_item_id}: claim.pull_request_number={pr_num!r} "
            "must be a positive integer or null"
        )

    target = record.get("target")
    expected_manifest = f"{_claims.MANIFEST_ROOT}/{work_item_id}/manifest.yaml"
    if not isinstance(target, dict):
        return (
            f"CLAIM_INVALID {work_item_id}: target block is missing or not a mapping, "
            f"got {type(target).__name__}"
        )
    if target.get("manifest_path") != expected_manifest:
        return (
            f"CLAIM_INVALID {work_item_id}: target.manifest_path="
            f"{target.get('manifest_path')!r}, expected {expected_manifest!r}"
        )

    provenance = record.get("provenance")
    if not isinstance(provenance, dict):
        return (
            f"CLAIM_INVALID {work_item_id}: provenance block is missing or not a mapping, "
            f"got {type(provenance).__name__}"
        )
    declared_commit = provenance.get("claim_commit")
    allowed_commits = (None, "SELF", ref_sha) if ref_sha is not None else (None, "SELF")
    if declared_commit not in allowed_commits:
        return (
            f"CLAIM_INVALID {work_item_id}: provenance.claim_commit={declared_commit!r} "
            f"neither SELF nor ref object SHA {ref_sha!r}"
        )

    return None


@dataclass(frozen=True)
class ClaimLifecycleRecord:
    work_item_id: str
    ref: str
    ref_sha: str
    in_base: bool
    base_paths: list[str]
    lifecycle_state: str
    record_status: str | None
    diagnostic: str


def _classify_in_base(
    *,
    work_item_id: str,
    ref_sha: str,
    base_paths: list[str],
    event_refs: dict[str, dict[str, str]],
    repository: str | None,
    offline: bool,
) -> ClaimLifecycleRecord:
    ref = f"{_claims.CLAIM_REF_PREFIX}{work_item_id}"
    record, reason = _claims.read_record(ref_sha, work_item_id)
    if record is None:
        message, is_quarantined = _claims.unreadable_claim(
            work_item_id, ref_sha, reason
        )
        return ClaimLifecycleRecord(
            work_item_id=work_item_id,
            ref=ref,
            ref_sha=ref_sha,
            in_base=True,
            base_paths=base_paths,
            lifecycle_state=QUARANTINED if is_quarantined else STALE_INVALID,
            record_status=QUARANTINED if is_quarantined else None,
            diagnostic=message,
        )

    rec_status = record.get("status")
    struct_err = _validate_claim_record(record, work_item_id, ref_sha=ref_sha)
    if struct_err is not None:
        return ClaimLifecycleRecord(
            work_item_id=work_item_id,
            ref=ref,
            ref_sha=ref_sha,
            in_base=True,
            base_paths=base_paths,
            lifecycle_state=STALE_INVALID,
            record_status=rec_status if isinstance(rec_status, str) else None,
            diagnostic=struct_err,
        )

    if offline:
        return ClaimLifecycleRecord(
            work_item_id=work_item_id,
            ref=ref,
            ref_sha=ref_sha,
            in_base=True,
            base_paths=base_paths,
            lifecycle_state=STALE_UNVERIFIED,
            record_status=rec_status if isinstance(rec_status, str) else None,
            diagnostic=(
                f"offline audit: {work_item_id} is registered on base at "
                f"{base_paths}; live PR merge-state verification skipped"
            ),
        )

    is_historical, violation = _events.check_in_base_claim(
        work_item_id=work_item_id,
        ref_sha=ref_sha,
        base_paths=base_paths,
        record=record,
        event_refs=event_refs,
        pull_request=None,
        repository=repository,
        try_git_fn=_claims.try_git,
        pr_state_fn=_claims.pr_state,
        claim_pr_fn=_claims.claim_pull_request,
        event_matches_claim_identity_fn=_claims.event_matches_claim_identity,
        incomplete_cls=_claims.Incomplete,
    )
    if is_historical:
        return ClaimLifecycleRecord(
            work_item_id=work_item_id,
            ref=ref,
            ref_sha=ref_sha,
            in_base=True,
            base_paths=base_paths,
            lifecycle_state=RETIRED_HISTORICAL,
            record_status=rec_status if isinstance(rec_status, str) else None,
            diagnostic=(
                f"HISTORICAL_CLAIM: registered at {base_paths} with verified "
                "MERGED pull request; logically retired"
            ),
        )

    diag = violation or "unknown in-base claim mismatch"
    if diag.startswith("CLAIM_TREE_MISMATCH"):
        state = STALE_CONTESTED
    elif diag.startswith("CLAIM_UNVERIFIED"):
        state = STALE_UNVERIFIED
    else:
        state = STALE_INVALID
    return ClaimLifecycleRecord(
        work_item_id=work_item_id,
        ref=ref,
        ref_sha=ref_sha,
        in_base=True,
        base_paths=base_paths,
        lifecycle_state=state,
        record_status=rec_status if isinstance(rec_status, str) else None,
        diagnostic=diag,
    )


class _OfflinePrLookupSkipped(Exception):
    """Internal sentinel when --offline skips a GitHub PR lookup."""


def _offline_pr_state(_number: int, _repository: str | None) -> str:
    raise _OfflinePrLookupSkipped()


def _classify_unregistered(
    *,
    work_item_id: str,
    ref_sha: str,
    event_refs: dict[str, dict[str, str]],
    repository: str | None,
    offline: bool = False,
) -> ClaimLifecycleRecord:
    ref = f"{_claims.CLAIM_REF_PREFIX}{work_item_id}"
    record, reason = _claims.read_record(ref_sha, work_item_id)
    if record is None:
        message, is_quarantined = _claims.unreadable_claim(
            work_item_id, ref_sha, reason
        )
        return ClaimLifecycleRecord(
            work_item_id=work_item_id,
            ref=ref,
            ref_sha=ref_sha,
            in_base=False,
            base_paths=[],
            lifecycle_state=QUARANTINED if is_quarantined else INVALID_UNREGISTERED,
            record_status=QUARANTINED if is_quarantined else None,
            diagnostic=message,
        )

    status = record.get("status")
    struct_err = _validate_claim_record(record, work_item_id, ref_sha=ref_sha)
    if struct_err is not None:
        return ClaimLifecycleRecord(
            work_item_id=work_item_id,
            ref=ref,
            ref_sha=ref_sha,
            in_base=False,
            base_paths=[],
            lifecycle_state=INVALID_UNREGISTERED,
            record_status=status if isinstance(status, str) else None,
            diagnostic=struct_err,
        )

    bound_events, event_problems = _events.read_claim_events(
        event_refs,
        work_item_id,
        ref_sha,
        record,
        try_git_fn=_claims.try_git,
        event_matches_claim_identity_fn=_claims.event_matches_claim_identity,
    )
    try:
        effective, binding_problems = _events.resolve_binding(
            record,
            work_item_id=work_item_id,
            claim_ref_sha=ref_sha,
            events=bound_events,
            repository=repository,
            pr_state_fn=_offline_pr_state if offline else _claims.pr_state,
        )
    except _OfflinePrLookupSkipped:
        return ClaimLifecycleRecord(
            work_item_id=work_item_id,
            ref=ref,
            ref_sha=ref_sha,
            in_base=False,
            base_paths=[],
            lifecycle_state=UNVERIFIED_UNREGISTERED,
            record_status=status if isinstance(status, str) else None,
            diagnostic=(
                f"offline audit: {work_item_id} requires live GitHub PR state "
                "verification (skipped in --offline mode)"
            ),
        )
    integrity_problems = []
    if event_problems:
        integrity_problems.append("corrupt claim event chain: " + "; ".join(event_problems))
    if binding_problems:
        integrity_problems.append("conflicting claim event chain: " + "; ".join(binding_problems))

    terminal_events = [
        event for event in bound_events
        if event.get("event_type") in {"ABANDONED", "EXPIRED"}
    ]
    if len(terminal_events) > 1:
        integrity_problems.append(
            "conflicting terminal claim events: "
            + ", ".join(sorted(str(event.get("event_type")) for event in terminal_events))
        )

    if terminal_events:
        terminal_event = terminal_events[0]
        terminal_at = datetime.fromisoformat(terminal_event["created_at"][:-1] + "+00:00")
        later_events = [
            event for event in bound_events
            if event is not terminal_event
            and datetime.fromisoformat(event["created_at"][:-1] + "+00:00") >= terminal_at
        ]
        if later_events:
            integrity_problems.append(
                "lifecycle event(s) occur at or after the terminal event: "
                + ", ".join(sorted(str(event.get("event_type")) for event in later_events))
            )
        terminal_status = terminal_event["event_type"]
        if status in _claims.TERMINAL_STATUSES and status != terminal_status:
            integrity_problems.append(
                f"record terminal status {status} conflicts with {terminal_status} event"
            )
        if effective == -1:
            integrity_problems.append("terminal event conflicts with released claim")
        elif effective is None and not binding_problems:
            if offline:
                return ClaimLifecycleRecord(
                    work_item_id=work_item_id,
                    ref=ref,
                    ref_sha=ref_sha,
                    in_base=False,
                    base_paths=[],
                    lifecycle_state=UNVERIFIED_UNREGISTERED,
                    record_status=status if isinstance(status, str) else None,
                    diagnostic=(
                        f"offline audit: {work_item_id} terminal {terminal_status} event "
                        "requires live GitHub PR attribution (skipped in --offline mode)"
                    ),
                )
            claim = record.get("claim")
            effective, why = _claims.claim_pull_request(
                claim if isinstance(claim, dict) else {}, repository
            )
            if effective is None:
                integrity_problems.append(
                    f"terminal event cannot be attributed to a pull request: {why}"
                )
        if effective is not None and (
            isinstance(effective, bool)
            or not isinstance(effective, int)
            or effective <= 0
        ):
            integrity_problems.append(f"effective claim PR {effective!r} is invalid")
        related_pr = terminal_events[0].get("related_pr")
        if (
            isinstance(effective, int)
            and not isinstance(effective, bool)
            and effective > 0
            and related_pr != effective
        ):
            integrity_problems.append(
                f"{terminal_status} event PR {related_pr} conflicts with effective claim PR {effective}"
            )
        if integrity_problems:
            return ClaimLifecycleRecord(
                work_item_id=work_item_id,
                ref=ref,
                ref_sha=ref_sha,
                in_base=False,
                base_paths=[],
                lifecycle_state=INVALID_UNREGISTERED,
                record_status=status if isinstance(status, str) else None,
                diagnostic=f"CLAIM_INVALID {work_item_id}: " + "; ".join(integrity_problems),
            )
        return ClaimLifecycleRecord(
            work_item_id=work_item_id,
            ref=ref,
            ref_sha=ref_sha,
            in_base=False,
            base_paths=[],
            lifecycle_state=TERMINAL_UNREGISTERED,
            record_status=terminal_status,
            diagnostic=f"terminal {terminal_status} event; permanent tombstone, never reissued",
        )

    if integrity_problems:
        return ClaimLifecycleRecord(
            work_item_id=work_item_id,
            ref=ref,
            ref_sha=ref_sha,
            in_base=False,
            base_paths=[],
            lifecycle_state=INVALID_UNREGISTERED,
            record_status=status if isinstance(status, str) else None,
            diagnostic=f"CLAIM_INVALID {work_item_id}: " + "; ".join(integrity_problems),
        )

    if status == "CLAIMED":
        return ClaimLifecycleRecord(
            work_item_id=work_item_id,
            ref=ref,
            ref_sha=ref_sha,
            in_base=False,
            base_paths=[],
            lifecycle_state=ACTIVE_UNREGISTERED,
            record_status=status,
            diagnostic="active reservation awaiting manifest registration",
        )
    if status in _claims.TERMINAL_STATUSES:
        return ClaimLifecycleRecord(
            work_item_id=work_item_id,
            ref=ref,
            ref_sha=ref_sha,
            in_base=False,
            base_paths=[],
            lifecycle_state=TERMINAL_UNREGISTERED,
            record_status=status,
            diagnostic=f"permanent tombstone status={status}; never reissued",
        )
    return ClaimLifecycleRecord(
        work_item_id=work_item_id,
        ref=ref,
        ref_sha=ref_sha,
        in_base=False,
        base_paths=[],
        lifecycle_state=INVALID_UNREGISTERED,
        record_status=status if isinstance(status, str) else None,
        diagnostic=f"unknown claim status {status!r}",
    )


def audit_claims(
    *,
    base_ref: str | None = None,
    remote: str = "origin",
    repository: str | None = None,
    aids: list[str] | None = None,
    offline: bool = False,
    repo: str | None = None,
    pr_states: dict[int, str] | None = None,
    branch_prs: dict[str, int | list[dict[str, object]]] | None = None,
) -> dict:
    """Classify all (or selected) ``aid-claims/AID-*`` refs against ``base_ref``."""
    if not base_ref:
        raise _claims.Incomplete(
            "an explicit --base-ref is required; refusing to default to origin/main"
        )
    _claims._GIT_CWD = repo
    _claims._PR_STATES = pr_states
    _claims._BRANCH_PRS = branch_prs

    base_sha = _claims.resolve(base_ref, "base")
    claims = _claims.list_claim_refs(remote)
    _claims.fetch_claim_refs(remote, claims)
    event_refs = _claims.list_event_refs(remote)
    _claims.fetch_event_refs(remote, event_refs)
    base_ids, _ = _claims.manifest_map_at(base_sha)

    selected = sorted(claims)
    missing_aids: list[str] = []
    if aids:
        wanted = set(aids)
        missing_aids = sorted(wanted - set(claims))
        selected = [aid for aid in selected if aid in wanted]

    records: list[ClaimLifecycleRecord] = []
    counts: dict[str, int] = {}
    for work_item_id in selected:
        ref_sha = claims[work_item_id]
        if work_item_id in base_ids:
            entry = _classify_in_base(
                work_item_id=work_item_id,
                ref_sha=ref_sha,
                base_paths=base_ids[work_item_id],
                event_refs=event_refs,
                repository=repository,
                offline=offline,
            )
        else:
            entry = _classify_unregistered(
                work_item_id=work_item_id,
                ref_sha=ref_sha,
                event_refs=event_refs,
                repository=repository,
                offline=offline,
            )
        records.append(entry)
        counts[entry.lifecycle_state] = counts.get(entry.lifecycle_state, 0) + 1

    stale = [r for r in records if r.lifecycle_state in STALE_STATES]
    return {
        "base_ref": base_ref,
        "base_sha": base_sha,
        "total_claim_refs": len(claims),
        "audited_count": len(records),
        "in_base_count": sum(1 for r in records if r.in_base),
        "stale_count": len(stale),
        "missing_aids": missing_aids,
        "missing_aid_count": len(missing_aids),
        "diagnostics": [
            f"CLAIM_REF_MISSING {aid}: no {_claims.CLAIM_REF_PREFIX}{aid} ref exists"
            for aid in missing_aids
        ],
        "counts": counts,
        "records": [asdict(r) for r in records],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-ref", default=None, help="required base tree/ref to audit")
    parser.add_argument("--remote", default="origin")
    parser.add_argument("--repository", default=None)
    parser.add_argument("--repo", default=None, help="git repository path")
    parser.add_argument(
        "--aid",
        action="append",
        dest="aids",
        default=None,
        help="restrict audit to specific AID(s); repeatable",
    )
    parser.add_argument(
        "--offline",
        action="store_true",
        help="skip GitHub PR merge-state lookup for in-base refs",
    )
    parser.add_argument("--json", action="store_true", dest="as_json")
    parser.add_argument(
        "--fail-on-stale",
        action="store_true",
        help="exit 1 if any STALE_CONTESTED/STALE_UNVERIFIED/STALE_INVALID ref is found",
    )
    args = parser.parse_args(argv)

    try:
        report = audit_claims(
            base_ref=args.base_ref,
            remote=args.remote,
            repository=args.repository,
            aids=args.aids,
            offline=args.offline,
            repo=args.repo,
        )
    except _claims.Incomplete as exc:
        print(f"STALE CLAIM AUDIT: INCOMPLETE ({exc})")
        return 2

    if args.as_json:
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        for rec in report["records"]:
            print(
                f"{rec['lifecycle_state']} {rec['work_item_id']} "
                f"in_base={rec['in_base']} status={rec['record_status']} "
                f"ref={rec['ref']} sha={rec['ref_sha'][:12]}: {rec['diagnostic']}"
            )
        print(
            f"STALE CLAIM AUDIT: base={report['base_sha']} "
            f"audited={report['audited_count']} in_base={report['in_base_count']} "
            f"stale={report['stale_count']} counts={report['counts']}"
        )

    for diagnostic in report.get("diagnostics", []):
        print(diagnostic, file=sys.stderr)
    if report.get("missing_aid_count", 0):
        return 2
    if args.fail_on_stale and report["stale_count"] > 0:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
