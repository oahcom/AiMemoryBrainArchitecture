#!/usr/bin/env python3
"""Read-only reconciliation, PR-to-AID cardinality audit, and resumable migration planner (#1759).

Compares all three committed Git surfaces without mutating protected refs or calling
GitHub write APIs:
  - Authority A: refs/remotes/origin/aid-claims/<AID> (scripts/ci/aid-claims/records/<AID>.yaml)
  - Authority B: refs/remotes/origin/work-item-claims (14-ai-development/work-items/registry/work-item-claims.yaml)
  - Target Tree: <tree_ref>:14-ai-development/work-items/<AID>/manifest.yaml

Exit codes:
  0: Inventory/dry-run succeeded (and cardinality/post-migration checks passed when enabled).
  1: Policy violation (e.g., unapproved multi-AID PR cardinality violation or failed post-migration verification).
  2: INCOMPLETE — unreadable or corrupt authority/tree/policy evidence (fail-closed).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import copy
import yaml

try:
    from scripts.ci.claim_reconciliation_policy import DEFAULT_CLAIM_RECONCILIATION_POLICY
except ModuleNotFoundError:
    from claim_reconciliation_policy import DEFAULT_CLAIM_RECONCILIATION_POLICY

DEFAULT_A_PREFIX = "refs/remotes/origin/aid-claims"
DEFAULT_EVENTS_PREFIX = "refs/remotes/origin/aid-claim-events"
DEFAULT_B_REF = "refs/remotes/origin/work-item-claims"
DEFAULT_B_PATH = "14-ai-development/work-items/registry/work-item-claims.yaml"
DEFAULT_A_RECORDS_DIR = "scripts/ci/aid-claims/records"
DEFAULT_A_ATTESTATIONS_DIR = "scripts/ci/aid-claims/attestations"
DEFAULT_EVENTS_DIR = "scripts/ci/aid-claims/events"
DEFAULT_ORPHAN_BASELINE = "scripts/ci/baselines/aid-claim-orphan-refs.txt"
DEFAULT_TREE_REF = "HEAD"
DEFAULT_WORK_ITEMS_DIR = "14-ai-development/work-items"
DEFAULT_POLICY_PATH: str | None = None

AID_RE = re.compile(r"^AID-\d{4}-\d{3,}$")
EVENT_ID_RE = re.compile(r"^[0-9A-Za-z-]+$")
HEX40_RE = re.compile(r"^[0-9a-f]{40}$")
APPROVED_ISSUE_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+#[1-9][0-9]*$")
ISO_UTC_TS_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
ISO_UTC_TS_FRAC_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?Z$")
EVENT_TYPES = frozenset({"RENEWED", "PR_BOUND", "CLAIM_RELEASED", "ABANDONED", "EXPIRED"})
KNOWN_B_STATUSES = frozenset({"CLAIMED", "MERGED", "ABANDONED", "EXPIRED"})
EVENT_REQUIRED_FIELDS = (
    "work_item_id",
    "event_type",
    "actor",
    "created_at",
    "reason",
    "related_pr",
    "claim_ref_sha",
)


OWNER_DECISION_URL_RE = re.compile(
    r"^https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/(?:(?:issues|pull)/[1-9][0-9]*#issuecomment-[1-9][0-9]*|commit/[0-9a-f]{40})$"
)
SHA256_HEX_RE = re.compile(r"^[0-9a-f]{64}$")


def _is_positive_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def _validate_owner_decision_ref(raw_ref: Any) -> str | None:
    """Validate canonical Owner decision evidence URL or structured attestation dict."""
    if isinstance(raw_ref, str):
        s = raw_ref.strip()
        return s if OWNER_DECISION_URL_RE.fullmatch(s) else None
    if isinstance(raw_ref, dict):
        issue = raw_ref.get("issue")
        cid = raw_ref.get("comment_id")
        approver = raw_ref.get("approver")
        sha = raw_ref.get("evidence_sha256")
        if (
            isinstance(issue, str) and APPROVED_ISSUE_RE.fullmatch(issue)
            and _is_positive_int(cid)
            and isinstance(approver, str) and approver.strip()
            and isinstance(sha, str) and SHA256_HEX_RE.fullmatch(sha)
        ):
            return f"{issue}#issuecomment-{cid}:{sha[:12]}"
    return None


def _validate_quarantine_attestation(
    repo_root: Path,
    raw: str,
    expected_id: str,
    att_spec: str,
    refname: str,
) -> None:
    """Enforce canonical quarantine attestation schema & sole-parent binding (Fail-Closed)."""
    try:
        att = yaml.safe_load(raw)
    except Exception as exc:
        raise AuthorityIncompleteError(f"A_ATTESTATION_CORRUPT_YAML: {att_spec}: {exc}") from exc

    if not isinstance(att, dict):
        raise AuthorityIncompleteError(f"A_ATTESTATION_INVALID: {att_spec}: not a YAML mapping")
    if type(att.get("schema_version")) is not int or att["schema_version"] != 1:
        raise AuthorityIncompleteError(f"A_ATTESTATION_INVALID: {att_spec}: schema_version must be integer 1")
    if att.get("work_item_id") != expected_id:
        raise AuthorityIncompleteError(f"A_ATTESTATION_INVALID: {att_spec}: work_item_id mismatch")
    if att.get("status") != "QUARANTINED":
        raise AuthorityIncompleteError(f"A_ATTESTATION_INVALID: {att_spec}: status must be QUARANTINED")
    if att.get("authorization_established") is not False:
        raise AuthorityIncompleteError(f"A_ATTESTATION_INVALID: {att_spec}: authorization_established must be false")

    approved_issue = att.get("approved_issue")
    if not isinstance(approved_issue, str) or APPROVED_ISSUE_RE.fullmatch(approved_issue) is None:
        raise AuthorityIncompleteError(f"A_ATTESTATION_INVALID: {att_spec}: approved_issue is invalid")

    nested = att.get("attestation")
    if not isinstance(nested, dict):
        raise AuthorityIncompleteError(f"A_ATTESTATION_INVALID: {att_spec}: attestation must be a mapping")

    original_tip_sha = nested.get("original_tip_sha")
    if not isinstance(original_tip_sha, str) or HEX40_RE.fullmatch(original_tip_sha) is None:
        raise AuthorityIncompleteError(
            f"A_ATTESTATION_INVALID: {att_spec}: original_tip_sha must be 40 lowercase hex chars"
        )

    parent_proc = _git(repo_root, "rev-list", "--parents", "-n", "1", refname)
    if parent_proc.returncode != 0:
        raise AuthorityIncompleteError(
            f"A_ATTESTATION_INVALID: {att_spec}: cannot read claim ref parent: {parent_proc.stderr.strip()}"
        )
    commit_and_parents = parent_proc.stdout.split()
    if len(commit_and_parents) != 2:
        raise AuthorityIncompleteError(f"A_ATTESTATION_INVALID: {att_spec}: claim ref must have exactly one parent")
    if original_tip_sha != commit_and_parents[1]:
        raise AuthorityIncompleteError(
            f"A_ATTESTATION_INVALID: {att_spec}: original_tip_sha does not match sole parent"
        )

    reason = nested.get("reason")
    if not isinstance(reason, str) or not reason.strip():
        raise AuthorityIncompleteError(f"A_ATTESTATION_INVALID: {att_spec}: attestation.reason must be non-empty")

    quarantined_at = nested.get("quarantined_at")
    if not isinstance(quarantined_at, str) or ISO_UTC_TS_RE.fullmatch(quarantined_at) is None:
        raise AuthorityIncompleteError(
            f"A_ATTESTATION_INVALID: {att_spec}: attestation.quarantined_at has invalid format"
        )
    try:
        datetime.fromisoformat(quarantined_at.replace("Z", "+00:00"))
    except ValueError as exc:
        raise AuthorityIncompleteError(
            f"A_ATTESTATION_INVALID: {att_spec}: attestation.quarantined_at is not a valid timestamp"
        ) from exc


class AuthorityIncompleteError(RuntimeError):
    """Raised when an authority or policy input cannot be read or parsed (fail-closed exit 2)."""


def _git(repo_root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(repo_root), *args],
        capture_output=True,
        text=True,
        check=False,
    )


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _validate_claim_event(data: Any, aid: str, event_id: str, blob_spec: str) -> dict[str, Any]:
    """Validate an Authority A claim-event YAML payload (Fail-Closed)."""
    if not isinstance(data, dict):
        raise AuthorityIncompleteError(f"A_EVENT_INVALID: {blob_spec}: not a YAML mapping")
    missing = [key for key in EVENT_REQUIRED_FIELDS if key not in data]
    if missing:
        raise AuthorityIncompleteError(f"A_EVENT_INVALID: {blob_spec}: missing {', '.join(missing)}")
    version = data.get("schema_version", 1)
    if type(version) is not int or version not in (1, 2):
        raise AuthorityIncompleteError(f"A_EVENT_INVALID: {blob_spec}: schema_version must be 1 or 2")
    if version == 2:
        if "issue_number" not in data:
            raise AuthorityIncompleteError(f"A_EVENT_INVALID: {blob_spec}: v2 event missing issue_number")
        issue = data.get("issue_number")
        if issue is not None and not _is_positive_int(issue):
            raise AuthorityIncompleteError(f"A_EVENT_INVALID: {blob_spec}: invalid v2 issue_number")
        branch = data.get("source_branch")
        if not isinstance(branch, str) or not branch.strip():
            raise AuthorityIncompleteError(f"A_EVENT_INVALID: {blob_spec}: invalid v2 source_branch")
    if data.get("work_item_id") != aid:
        raise AuthorityIncompleteError(f"A_EVENT_INVALID: {blob_spec}: work_item_id mismatch")
    if data.get("event_type") not in EVENT_TYPES:
        raise AuthorityIncompleteError(f"A_EVENT_INVALID: {blob_spec}: invalid event_type")
    if not isinstance(data.get("actor"), str) or not data["actor"].strip():
        raise AuthorityIncompleteError(f"A_EVENT_INVALID: {blob_spec}: invalid actor")
    if not isinstance(data.get("reason"), str) or not data["reason"].strip():
        raise AuthorityIncompleteError(f"A_EVENT_INVALID: {blob_spec}: invalid reason")
    created_at = data.get("created_at")
    if not isinstance(created_at, str) or ISO_UTC_TS_FRAC_RE.fullmatch(created_at) is None:
        raise AuthorityIncompleteError(f"A_EVENT_INVALID: {blob_spec}: invalid created_at")
    try:
        datetime.fromisoformat(created_at.replace("Z", "+00:00"))
    except ValueError as exc:
        raise AuthorityIncompleteError(f"A_EVENT_INVALID: {blob_spec}: unparseable created_at") from exc
    if not _is_positive_int(data.get("related_pr")):
        raise AuthorityIncompleteError(f"A_EVENT_INVALID: {blob_spec}: related_pr must be positive int")
    claim_ref_sha = data.get("claim_ref_sha")
    if not isinstance(claim_ref_sha, str) or HEX40_RE.fullmatch(claim_ref_sha) is None:
        raise AuthorityIncompleteError(f"A_EVENT_INVALID: {blob_spec}: invalid claim_ref_sha")
    if data.get("event_id", event_id) != event_id:
        raise AuthorityIncompleteError(f"A_EVENT_INVALID: {blob_spec}: event_id mismatch")
    if "repository" in data and (not isinstance(data["repository"], str) or not data["repository"].strip()):
        raise AuthorityIncompleteError(f"A_EVENT_INVALID: {blob_spec}: invalid repository")
    return data


def read_authority_a_events(
    repo_root: Path,
    events_prefix: str = DEFAULT_EVENTS_PREFIX,
    events_dir: str = DEFAULT_EVENTS_DIR,
) -> tuple[dict[str, list[dict[str, Any]]], list[str]]:
    """Read immutable Authority A claim-event refs (<events_prefix>/<AID>/<event_id>, Fail-Closed)."""
    res = _git(repo_root, "for-each-ref", "--format=%(refname) %(objectname)", events_prefix)
    if res.returncode != 0:
        raise AuthorityIncompleteError(f"A_EVENT_REF_ENUMERATION_FAILED: {res.stderr.strip()}")

    events_by_aid: dict[str, list[dict[str, Any]]] = defaultdict(list)
    fingerprint_lines: list[str] = []
    prefix_slash = events_prefix.rstrip("/") + "/"
    for line in sorted(res.stdout.splitlines()):
        line = line.strip()
        if not line:
            continue
        parts = line.split(" ", 1)
        if len(parts) != 2:
            raise AuthorityIncompleteError(f"A_EVENT_REF_MALFORMED_LINE: {line}")
        refname, sha = parts
        if not refname.startswith(prefix_slash):
            continue
        suffix = refname[len(prefix_slash):].split("/")
        if len(suffix) != 2 or not AID_RE.fullmatch(suffix[0]) or not EVENT_ID_RE.fullmatch(suffix[1]):
            raise AuthorityIncompleteError(f"A_EVENT_REF_INVALID_NAME: {refname}")
        aid, event_id = suffix
        blob_spec = f"{sha}:{events_dir}/{aid}/{event_id}.yaml"
        show = _git(repo_root, "show", blob_spec)
        if show.returncode != 0:
            raise AuthorityIncompleteError(f"A_EVENT_UNREADABLE: {blob_spec}: {show.stderr.strip()}")
        try:
            parsed = yaml.safe_load(show.stdout)
        except Exception as exc:
            raise AuthorityIncompleteError(f"A_EVENT_CORRUPT_YAML: {blob_spec}: {exc}") from exc
        validated = _validate_claim_event(parsed, aid, event_id, blob_spec)
        enriched = dict(validated)
        enriched["_event_id"] = event_id
        enriched["_ref"] = refname
        enriched["_commit_sha"] = sha
        events_by_aid[aid].append(enriched)
        fingerprint_lines.append(f"event:{aid}/{event_id}:{sha}")
    return dict(events_by_aid), fingerprint_lines


def _parse_utc_timestamp(ts: str) -> datetime:
    dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def _resolve_effective_a_pr(aid: str, rec: dict[str, Any], events: list[dict[str, Any]]) -> int | None:
    """Resolve effective PR binding for an A record from its claim events (Fail-Closed on conflicts)."""
    recorded = rec.get("pull_request_number")
    if recorded is not None and not _is_positive_int(recorded):
        raise AuthorityIncompleteError(f"A_RECORD_INVALID_PR: {aid}: pull_request_number={recorded!r}")

    matching = [e for e in events if e.get("claim_ref_sha") == rec.get("commit_sha")]
    pr_bound_events = [e for e in matching if e.get("event_type") == "PR_BOUND"]
    if len(pr_bound_events) > 1:
        ids = ", ".join(sorted(str(e.get("_event_id", "?")) for e in pr_bound_events))
        raise AuthorityIncompleteError(
            f"A_EVENT_CONFLICT: {aid}: multiple PR_BOUND events ({ids}) on claim_ref_sha={rec.get('commit_sha')}"
        )

    lifecycle = [e for e in matching if e.get("event_type") in ("PR_BOUND", "CLAIM_RELEASED")]
    lifecycle.sort(
        key=lambda e: (
            _parse_utc_timestamp(str(e["created_at"])),
            str(e.get("_event_id", "")),
        )
    )
    active_pr: int | None = recorded
    for event in lifecycle:
        ev_type = event["event_type"]
        rel_pr = event["related_pr"]
        if ev_type == "PR_BOUND":
            if event.get("schema_version", 1) == 2:
                if event.get("issue_number") != rec.get("issue_number"):
                    raise AuthorityIncompleteError(
                        f"A_EVENT_IDENTITY_MISMATCH: {aid}: v2 PR_BOUND issue_number={event.get('issue_number')!r} != record issue_number={rec.get('issue_number')!r}"
                    )
                if event.get("source_branch") != rec.get("source_branch"):
                    raise AuthorityIncompleteError(
                        f"A_EVENT_IDENTITY_MISMATCH: {aid}: v2 PR_BOUND source_branch={event.get('source_branch')!r} != record source_branch={rec.get('source_branch')!r}"
                    )
            active_pr = rel_pr
        elif ev_type == "CLAIM_RELEASED":
            if active_pr is None or rel_pr != active_pr:
                raise AuthorityIncompleteError(
                    f"A_EVENT_CONFLICT: {aid}: contradictory CLAIM_RELEASED for PR #{rel_pr} while active PR is {active_pr}"
                )
            active_pr = None
    return active_pr


def load_policy(policy_path: Path | None) -> dict[str, Any]:
    if policy_path is None:
        data = copy.deepcopy(DEFAULT_CLAIM_RECONCILIATION_POLICY)
    else:
        if not policy_path.is_file():
            raise AuthorityIncompleteError(f"POLICY_MISSING: {policy_path}")
        try:
            data = yaml.safe_load(policy_path.read_text(encoding="utf-8"))
        except Exception as exc:
            raise AuthorityIncompleteError(f"POLICY_PARSE_ERROR: {policy_path}: {exc}") from exc
    if not isinstance(data, dict) or data.get("schema_version") != 1:
        raise AuthorityIncompleteError(f"POLICY_SCHEMA_INVALID: {policy_path}")
    abp = data.get("approved_batch_prs")
    if abp is not None and not isinstance(abp, dict):
        raise AuthorityIncompleteError(f"POLICY_SCHEMA_INVALID: {policy_path}: approved_batch_prs must be a mapping")
    oaq = data.get("owner_adjudication_queue")
    if oaq is not None and (not isinstance(oaq, list) or not all(isinstance(x, dict) for x in oaq)):
        raise AuthorityIncompleteError(f"POLICY_SCHEMA_INVALID: {policy_path}: owner_adjudication_queue must be a list of mappings")
    return data


def load_orphan_ref_baseline(repo_root: Path, rel_path: str = DEFAULT_ORPHAN_BASELINE) -> dict[str, str]:
    """Load pinned legacy orphan aid-claims refs (<AID> <40-hex-sha>)."""
    path = repo_root / rel_path
    if not path.is_file():
        raise AuthorityIncompleteError(f"ORPHAN_BASELINE_MISSING: {path}")
    entries: dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        if len(parts) != 2 or not AID_RE.match(parts[0]) or not re.fullmatch(r"[0-9a-f]{40}", parts[1]):
            raise AuthorityIncompleteError(f"ORPHAN_BASELINE_INVALID_LINE: {line}")
        entries[parts[0]] = parts[1]
    return entries


def read_authority_a(
    repo_root: Path,
    a_prefix: str = DEFAULT_A_PREFIX,
    records_dir: str = DEFAULT_A_RECORDS_DIR,
    attestations_dir: str = DEFAULT_A_ATTESTATIONS_DIR,
    orphan_baseline_path: str = DEFAULT_ORPHAN_BASELINE,
    events_prefix: str = DEFAULT_EVENTS_PREFIX,
    events_dir: str = DEFAULT_EVENTS_DIR,
) -> tuple[dict[str, dict[str, Any]], str]:
    """Read immutable A claim refs from committed Git objects.

    Quarantined attestations (scripts/ci/aid-claims/attestations/<AID>.yaml with
    status=QUARANTINED and authorization_established=false) and SHA-pinned legacy
    orphan refs are validated and excluded from A-side authority, matching
    check_claim_authority_drift.py. Unlisted or corrupt refs fail closed.
    """
    orphan_baseline = load_orphan_ref_baseline(repo_root, orphan_baseline_path)
    res = _git(
        repo_root,
        "for-each-ref",
        "--format=%(refname) %(objectname)",
        a_prefix,
    )
    if res.returncode != 0:
        raise AuthorityIncompleteError(f"A_REF_ENUMERATION_FAILED: {res.stderr.strip()}")

    records: dict[str, dict[str, Any]] = {}
    fingerprint_lines: list[str] = []
    prefix_slash = a_prefix.rstrip("/") + "/"
    for line in sorted(res.stdout.splitlines()):
        line = line.strip()
        if not line:
            continue
        parts = line.split(" ", 1)
        if len(parts) != 2:
            raise AuthorityIncompleteError(f"A_REF_MALFORMED_LINE: {line}")
        refname, sha = parts
        if not refname.startswith(prefix_slash):
            continue
        aid = refname[len(prefix_slash):]
        if not AID_RE.match(aid):
            raise AuthorityIncompleteError(f"A_REF_INVALID_NAME: {refname}")
        fingerprint_lines.append(f"{aid}:{sha}")
        blob_spec = f"{sha}:{records_dir}/{aid}.yaml"
        att_spec = f"{sha}:{attestations_dir}/{aid}.yaml"
        record_probe = _git(repo_root, "cat-file", "-t", blob_spec)
        att_probe = _git(repo_root, "cat-file", "-t", att_spec)
        has_record = record_probe.returncode == 0 and record_probe.stdout.strip() == "blob"
        has_attestation = att_probe.returncode == 0 and att_probe.stdout.strip() == "blob"
        if has_record and has_attestation:
            raise AuthorityIncompleteError(
                f"A_REF_AMBIGUOUS_CARRIER: {refname}: must not carry both {records_dir}/{aid}.yaml and {attestations_dir}/{aid}.yaml"
            )
        if not has_record and not has_attestation:
            if orphan_baseline.get(aid) == sha:
                continue
            raise AuthorityIncompleteError(
                f"A_RECORD_UNREADABLE: {refname}: must carry exactly one of {records_dir}/{aid}.yaml or {attestations_dir}/{aid}.yaml"
            )
        if has_attestation:
            att_show = _git(repo_root, "show", att_spec)
            if att_show.returncode != 0:
                raise AuthorityIncompleteError(f"A_ATTESTATION_UNREADABLE: {att_spec}: {att_show.stderr.strip()}")
            _validate_quarantine_attestation(repo_root, att_show.stdout, aid, att_spec, refname)
            continue
        show = _git(repo_root, "show", blob_spec)
        if show.returncode != 0:
            raise AuthorityIncompleteError(f"A_RECORD_UNREADABLE: {blob_spec}: {show.stderr.strip()}")
        try:
            parsed = yaml.safe_load(show.stdout)
        except Exception as exc:
            raise AuthorityIncompleteError(f"A_RECORD_CORRUPT_YAML: {blob_spec}: {exc}") from exc
        if not isinstance(parsed, dict) or parsed.get("work_item_id") != aid:
            raise AuthorityIncompleteError(f"A_RECORD_INVALID_ID: {blob_spec}")
        claim_block = parsed.get("claim") or {}
        if not isinstance(claim_block, dict):
            raise AuthorityIncompleteError(f"A_RECORD_INVALID_CLAIM_BLOCK: {blob_spec}")
        records[aid] = {
            "work_item_id": aid,
            "ref": refname,
            "commit_sha": sha,
            "status": parsed.get("status"),
            "issue_number": claim_block.get("issue_number"),
            "pull_request_number": claim_block.get("pull_request_number"),
            "source_branch": claim_block.get("source_branch"),
            "created_at": claim_block.get("created_at"),
        }
    events_by_aid, event_fingerprint_lines = read_authority_a_events(
        repo_root,
        events_prefix=events_prefix,
        events_dir=events_dir,
    )
    for aid, rec in records.items():
        rec["effective_pull_request_number"] = _resolve_effective_a_pr(aid, rec, events_by_aid.get(aid, []))
    fingerprint_lines.extend(event_fingerprint_lines)
    return records, _sha256_text("\n".join(fingerprint_lines))

def read_authority_b(
    repo_root: Path,
    b_ref: str = DEFAULT_B_REF,
    b_path: str = DEFAULT_B_PATH,
) -> tuple[dict[str, dict[str, Any]], str, str]:
    """Read B claim ledger YAML from committed Git ref."""
    rev = _git(repo_root, "rev-parse", "--verify", f"{b_ref}^{{commit}}")
    if rev.returncode != 0:
        raise AuthorityIncompleteError(f"B_REF_UNREADABLE: {b_ref}: {rev.stderr.strip()}")
    b_commit = rev.stdout.strip()
    show = _git(repo_root, "show", f"{b_commit}:{b_path}")
    if show.returncode != 0:
        raise AuthorityIncompleteError(f"B_LEDGER_UNREADABLE: {b_commit}:{b_path}: {show.stderr.strip()}")
    try:
        parsed = yaml.safe_load(show.stdout)
    except Exception as exc:
        raise AuthorityIncompleteError(f"B_LEDGER_CORRUPT_YAML: {exc}") from exc
    if not isinstance(parsed, dict) or not isinstance(parsed.get("claims"), list):
        raise AuthorityIncompleteError("B_LEDGER_SCHEMA_INVALID: missing top-level claims list")

    rows: dict[str, dict[str, Any]] = {}
    for idx, entry in enumerate(parsed["claims"]):
        if not isinstance(entry, dict):
            raise AuthorityIncompleteError(f"B_LEDGER_ROW_NOT_MAPPING: index={idx}")
        aid = entry.get("work_item_id")
        if not isinstance(aid, str) or not aid.strip():
            raise AuthorityIncompleteError(f"B_LEDGER_ROW_MISSING_ID: index={idx}")
        if aid in rows:
            raise AuthorityIncompleteError(f"B_LEDGER_DUPLICATE_ID: {aid}")
        status = entry.get("status")
        if not isinstance(status, str) or status not in KNOWN_B_STATUSES:
            raise AuthorityIncompleteError(
                f"B_LEDGER_ROW_INVALID_STATUS: index={idx} aid={aid} status={status!r}"
            )
        if "pull_request" not in entry:
            raise AuthorityIncompleteError(f"B_LEDGER_ROW_MISSING_PR: index={idx} aid={aid}")
        pr_val = entry["pull_request"]
        if pr_val is not None and not _is_positive_int(pr_val):
            raise AuthorityIncompleteError(f"B_LEDGER_ROW_INVALID_PR: index={idx} aid={aid}")
        owner = entry.get("owner_work_item")
        if not isinstance(owner, str) or not owner.strip():
            raise AuthorityIncompleteError(f"B_LEDGER_ROW_INVALID_OWNER: index={idx} aid={aid}")
        rows[aid] = entry
    return rows, b_commit, _sha256_text(show.stdout)


def read_tree_work_items(
    repo_root: Path,
    tree_ref: str = DEFAULT_TREE_REF,
    work_items_dir: str = DEFAULT_WORK_ITEMS_DIR,
) -> tuple[set[str], str]:
    """List AID directories containing manifest.yaml in the target Git tree."""
    rev = _git(repo_root, "rev-parse", "--verify", f"{tree_ref}^{{commit}}")
    if rev.returncode != 0:
        raise AuthorityIncompleteError(f"TREE_REF_UNREADABLE: {tree_ref}: {rev.stderr.strip()}")
    tree_commit = rev.stdout.strip()
    ls = _git(repo_root, "ls-tree", "-r", "--name-only", tree_commit, work_items_dir)
    if ls.returncode != 0:
        raise AuthorityIncompleteError(f"TREE_LIST_FAILED: {tree_commit}: {ls.stderr.strip()}")
    prefix = work_items_dir.rstrip("/") + "/"
    aids: set[str] = set()
    for path in ls.stdout.splitlines():
        if not path.startswith(prefix) or not path.endswith("/manifest.yaml"):
            continue
        rel = path[len(prefix):]
        parts = rel.split("/")
        if len(parts) != 2 or not AID_RE.match(parts[0]):
            continue
        dir_aid = parts[0]
        show = _git(repo_root, "show", f"{tree_commit}:{path}")
        if show.returncode != 0:
            raise AuthorityIncompleteError(
                f"TREE_MANIFEST_UNREADABLE: {path}: {show.stderr.strip()}"
            )
        try:
            doc = yaml.safe_load(show.stdout)
        except Exception as exc:
            raise AuthorityIncompleteError(
                f"TREE_MANIFEST_CORRUPT: {path}: {exc}"
            ) from exc
        if not isinstance(doc, dict):
            raise AuthorityIncompleteError(
                f"TREE_MANIFEST_CORRUPT: {path}: expected mapping"
            )
        declared_aid = str(doc.get("work_item_id") or "").strip()
        if not declared_aid or declared_aid != dir_aid:
            raise AuthorityIncompleteError(
                f"TREE_MANIFEST_ID_MISMATCH: {path}: dir={dir_aid} declared={declared_aid!r}"
            )
        aids.add(declared_aid)
    return aids, tree_commit


def _policy_sets(policy: dict[str, Any]) -> tuple[dict[int, dict[str, Any]], dict[int, set[str]], dict[str, str]]:
    approved_batches: dict[int, dict[str, Any]] = {}
    for pr_key, meta in (policy.get("approved_batch_prs") or {}).items():
        approved_batches[int(pr_key)] = meta
    pending_pr_aids: dict[int, set[str]] = defaultdict(set)
    aid_to_q: dict[str, str] = {}
    for item in policy.get("owner_adjudication_queue") or []:
        qid = str(item.get("id", ""))
        item_aids = [str(aid) for aid in (item.get("aids") or [])]
        for pr in item.get("prs") or []:
            pending_pr_aids[int(pr)].update(item_aids)
        for aid in item_aids:
            aid_to_q[aid] = qid
    return approved_batches, dict(pending_pr_aids), aid_to_q


def build_reconciliation_report(
    a_records: dict[str, dict[str, Any]],
    b_rows: dict[str, dict[str, Any]],
    tree_aids: set[str],
    policy: dict[str, Any],
    *,
    a_digest: str,
    b_commit: str,
    b_digest: str,
    tree_commit: str,
) -> dict[str, Any]:
    """Classify all 6 Issue #1759 slices deterministically and evaluate PR-to-AID cardinality."""
    approved_batches, pending_pr_aids, aid_to_q = _policy_sets(policy)
    max_aids_per_pr = int((policy.get("cardinality") or {}).get("default_max_aids_per_pr", 1))

    # Slice A: ref-only IDs (in A without B) + duplicate branch/issue & null-issue detection
    a_only_ids = sorted(set(a_records) - set(b_rows))
    branch_issue_groups: dict[tuple[Any, Any], list[str]] = defaultdict(list)
    for aid in sorted(a_records):
        rec = a_records[aid]
        if rec.get("source_branch") and rec.get("issue_number") is not None:
            branch_issue_groups[(rec["source_branch"], rec["issue_number"])].append(aid)
    dup_branch_issue = [
        {"source_branch": br, "issue_number": iss, "aids": aids, "all_in_b": all(a in b_rows for a in aids), "disposition": "OWNER_DECISION_REQUIRED"}
        for (br, iss), aids in sorted(branch_issue_groups.items()) if len(aids) > 1
    ]

    slice_a: list[dict[str, Any]] = []
    for aid in a_only_ids:
        rec = a_records[aid]
        flags: list[str] = []
        if rec.get("issue_number") is None:
            flags.append("NULL_ISSUE")
        grp = branch_issue_groups.get((rec.get("source_branch"), rec.get("issue_number")), [])
        if len(grp) > 1:
            flags.append("DUPLICATE_BRANCH_ISSUE_RESERVATION")
        if aid not in tree_aids:
            flags.append("ABSENT_FROM_TREE")
        slice_a.append({
            "work_item_id": aid,
            "in_tree": aid in tree_aids,
            "issue_number": rec.get("issue_number"),
            "pull_request_number": rec.get("pull_request_number"),
            "source_branch": rec.get("source_branch"),
            "flags": flags,
            "disposition": "OWNER_DECISION_REQUIRED",
            "adjudication_id": aid_to_q.get(aid),
        })

    # Slice B: tree-only manifest directories (in tree without B row)
    slice_b = [
        {
            "work_item_id": aid,
            "in_a": aid in a_records,
            "disposition": "OWNER_DECISION_REQUIRED",
            "adjudication_id": aid_to_q.get(aid),
        }
        for aid in sorted(tree_aids - set(b_rows))
    ]

    # Slice C: null-PR B rows
    slice_c: list[dict[str, Any]] = []
    for aid in sorted(b_rows):
        row = b_rows[aid]
        if row.get("pull_request") is None:
            status = row.get("status")
            if status == "MERGED" and row.get("merge_commit_sha"):
                subclass = "LEGACY_PLAIN_COMMIT_ANCHOR"
            elif status == "CLAIMED" and aid not in a_records and aid not in tree_aids:
                subclass = "BOOTSTRAP_OR_ORPHAN_CLAIMED"
            else:
                subclass = "UNBOUND_NULL_PR"
            slice_c.append({
                "work_item_id": aid,
                "status": status,
                "merge_commit_sha": row.get("merge_commit_sha"),
                "in_a": aid in a_records,
                "in_tree": aid in tree_aids,
                "subclass": subclass,
                "disposition": "OWNER_DECISION_REQUIRED",
                "adjudication_id": aid_to_q.get(aid),
            })

    # Slice D: multi-AID PRs (PR-to-AID cardinality across B + A)
    pr_to_aids: dict[int, set[str]] = defaultdict(set)
    for aid, row in b_rows.items():
        pr = row.get("pull_request")
        if _is_positive_int(pr):
            pr_to_aids[pr].add(aid)
    for aid, rec in a_records.items():
        pr = (
            rec["effective_pull_request_number"]
            if "effective_pull_request_number" in rec
            else rec.get("pull_request_number")
        )
        if _is_positive_int(pr):
            pr_to_aids[pr].add(aid)

    slice_d: list[dict[str, Any]] = []
    unapproved_cardinality_violations: list[dict[str, Any]] = []
    for pr in sorted(pr_to_aids):
        aids = sorted(pr_to_aids[pr])
        if len(aids) <= max_aids_per_pr:
            continue
        if pr in approved_batches:
            allowed_aids = sorted(approved_batches[pr].get("aids") or [])
            extra = sorted(set(aids) - set(allowed_aids))
            disposition = "APPROVED_BATCH" if not extra else "UNAPPROVED_MULTI_AID_PR"
        elif pr in pending_pr_aids:
            extra = sorted(set(aids) - pending_pr_aids[pr])
            disposition = "OWNER_DECISION_REQUIRED" if not extra else "UNAPPROVED_MULTI_AID_PR"
        else:
            disposition = "UNAPPROVED_MULTI_AID_PR"
        entry = {
            "pull_request": pr,
            "aids": aids,
            "count": len(aids),
            "disposition": disposition,
        }
        slice_d.append(entry)
        if disposition != "APPROVED_BATCH":
            unapproved_cardinality_violations.append(entry)

    # Slice E: stale CLAIMED rows whose manifest is already in the target tree
    slice_e = [
        {
            "work_item_id": aid,
            "pull_request": b_rows[aid].get("pull_request"),
            "in_a": aid in a_records,
            "disposition": "OWNER_DECISION_REQUIRED",
            "adjudication_id": aid_to_q.get(aid, "Q10"),
        }
        for aid in sorted(b_rows)
        if b_rows[aid].get("status") == "CLAIMED" and aid in tree_aids
    ]

    # Slice F: ABANDONED rows without append-only history
    slice_f = [
        {
            "work_item_id": aid,
            "pull_request": b_rows[aid].get("pull_request"),
            "history_len": len(b_rows[aid].get("history") or []),
            "disposition": "OWNER_DECISION_REQUIRED",
            "adjudication_id": aid_to_q.get(aid, "Q12"),
        }
        for aid in sorted(b_rows)
        if b_rows[aid].get("status") == "ABANDONED" and not (b_rows[aid].get("history") or [])
    ]

    status_counts: dict[str, int] = defaultdict(int)
    for aid, row in b_rows.items():
        status = row.get("status")
        if not isinstance(status, str) or status not in KNOWN_B_STATUSES:
            raise AuthorityIncompleteError(f"B_LEDGER_ROW_INVALID_STATUS: aid={aid} status={status!r}")
        status_counts[status] += 1

    return {
        "schema_version": 1,
        "issue_ref": "#1759",
        "mode": "READ_ONLY_DRY_RUN",
        "measurement_boundary": {
            "authority_a_digest": a_digest,
            "authority_b_commit": b_commit,
            "authority_b_digest": b_digest,
            "tree_commit": tree_commit,
        },
        "totals": {
            "a_refs": len(a_records),
            "b_rows": len(b_rows),
            "b_status_counts": dict(sorted(status_counts.items())),
            "tree_manifests": len(tree_aids),
            "slice_a_ref_only": len(slice_a),
            "slice_b_tree_only": len(slice_b),
            "slice_c_null_pr": len(slice_c),
            "slice_d_multi_aid_prs": len(slice_d),
            "slice_d_unapproved_violations": len(unapproved_cardinality_violations),
            "slice_e_stale_claimed": len(slice_e),
            "slice_f_abandoned_no_history": len(slice_f),
            "duplicate_branch_issue_reservations": len(dup_branch_issue),
        },
        "slices": {
            "A_ref_only": slice_a,
            "B_tree_only": slice_b,
            "C_null_pr": slice_c,
            "D_multi_aid_prs": slice_d,
            "E_stale_claimed": slice_e,
            "F_abandoned_no_history": slice_f,
        },
        "duplicate_branch_issue_reservations": dup_branch_issue,
        "cardinality_violations": unapproved_cardinality_violations,
    }


def build_resumable_plan(
    report: dict[str, Any],
    *,
    prior_checkpoint: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build a deterministic, resumable, idempotent migration plan from a dry-run report.

    Never fabricates historical evidence: every step requiring human adjudication is
    emitted as BLOCKED_OWNER_DECISION until an explicit signed Owner decision is supplied.
    """
    completed_evidence: dict[str, str | None] = {}
    if prior_checkpoint is not None:
        if not isinstance(prior_checkpoint, dict) or prior_checkpoint.get("source_boundary") != report["measurement_boundary"]:
            raise AuthorityIncompleteError("RESUME_BOUNDARY_MISMATCH: prior_checkpoint source_boundary does not match current measurement_boundary")
        for step in prior_checkpoint.get("steps") or []:
            if (
                isinstance(step, dict)
                and step.get("state") in ("COMPLETED", "COMPLETED_SKIPPED_ON_RESUME")
                and step.get("step_key")
            ):
                ref = _validate_owner_decision_ref(step.get("owner_decision_ref"))
                completed_evidence[str(step["step_key"])] = ref

    steps: list[dict[str, Any]] = []

    def add_step(step_key: str, slice_name: str, subject: str, action: str, disposition: str) -> None:
        is_approved = disposition == "APPROVED_BATCH"
        has_completed = step_key in completed_evidence
        owner_ref = completed_evidence.get(step_key)
        can_skip = has_completed and (is_approved or owner_ref is not None)
        state = "COMPLETED_SKIPPED_ON_RESUME" if can_skip else (
            "READY" if is_approved else "BLOCKED_OWNER_DECISION"
        )
        entry: dict[str, Any] = {
            "step_key": step_key,
            "slice": slice_name,
            "subject": subject,
            "action": action,
            "disposition": disposition,
            "state": state,
        }
        if can_skip and owner_ref is not None:
            entry["owner_decision_ref"] = owner_ref
        steps.append(entry)

    for item in report["slices"]["A_ref_only"]:
        aid = item["work_item_id"]
        add_step(f"A:{aid}", "SLICE_A_REF_ONLY", aid, "PROJECT_OR_RELEASE_A_REF", item["disposition"])
    for item in report["slices"]["B_tree_only"]:
        aid = item["work_item_id"]
        add_step(f"B:{aid}", "SLICE_B_TREE_ONLY", aid, "EXEMPT_OR_BACKFILL_B_ROW", item["disposition"])
    for item in report["slices"]["C_null_pr"]:
        aid = item["work_item_id"]
        add_step(f"C:{aid}", "SLICE_C_NULL_PR", aid, f"ADJUDICATE_{item['subclass']}", item["disposition"])
    for item in report["slices"]["D_multi_aid_prs"]:
        pr = item["pull_request"]
        action = "RECORD_APPROVED_BATCH" if item["disposition"] == "APPROVED_BATCH" else "RESOLVE_MULTI_AID_CARDINALITY"
        add_step(f"D:PR-{pr}", "SLICE_D_MULTI_AID_PR", f"PR#{pr}", action, item["disposition"])
    for item in report["slices"]["E_stale_claimed"]:
        aid = item["work_item_id"]
        add_step(f"E:{aid}", "SLICE_E_STALE_CLAIMED", aid, "TRANSITION_CLAIMED_TO_MERGED_OR_RETAIN", item["disposition"])
    for item in report["slices"]["F_abandoned_no_history"]:
        aid = item["work_item_id"]
        add_step(f"F:{aid}", "SLICE_F_ABANDONED_NO_HISTORY", aid, "APPEND_VERIFIED_ABANDONED_HISTORY", item["disposition"])

    plan_digest = _sha256_text(json.dumps({"source_boundary": report["measurement_boundary"], "steps": steps}, sort_keys=True))
    return {
        "schema_version": 1,
        "issue_ref": "#1759",
        "resumable": True,
        "idempotent": True,
        "source_boundary": report["measurement_boundary"],
        "plan_digest": plan_digest,
        "step_count": len(steps),
        "completed_on_resume": sum(1 for s in steps if s["state"] == "COMPLETED_SKIPPED_ON_RESUME"),
        "blocked_owner_decision": sum(1 for s in steps if s["state"] == "BLOCKED_OWNER_DECISION"),
        "steps": steps,
    }


def verify_post_migration(
    report: dict[str, Any], plan: dict[str, Any], *, policy: dict[str, Any] | None = None
) -> list[str]:
    """Independently verify post-migration consistency against a completed migration plan."""
    errors: list[str] = []
    if not isinstance(plan, dict) or not isinstance(plan.get("steps"), list):
        return ["INVALID_MIGRATION_PLAN_SCHEMA"]
    if "schema_version" in plan and (type(plan["schema_version"]) is not int or plan["schema_version"] != 1):
        errors.append("INVALID_MIGRATION_PLAN_SCHEMA_VERSION")
    steps = plan["steps"]
    if "step_count" in plan and (type(plan["step_count"]) is not int or plan["step_count"] != len(steps)):
        errors.append("INVALID_MIGRATION_PLAN_STEP_COUNT")
    sb = plan.get("source_boundary")
    req_sb = ("authority_a_digest", "authority_b_commit", "authority_b_digest", "tree_commit")
    if not isinstance(sb, dict) or any(not isinstance(sb.get(k), str) or not sb[k].strip() for k in req_sb):
        errors.append("INVALID_OR_MISSING_SOURCE_BOUNDARY")
    else:
        exp_digest = _sha256_text(json.dumps({"source_boundary": sb, "steps": steps}, sort_keys=True))
        if not isinstance(plan.get("plan_digest"), str) or plan["plan_digest"] != exp_digest:
            errors.append("INVALID_OR_MISMATCHED_PLAN_DIGEST")
    b_status_counts = (report.get("totals") or {}).get("b_status_counts") or {}
    if "UNKNOWN" in b_status_counts or any(not isinstance(k, str) or not k.strip() for k in b_status_counts):
        errors.append("MALFORMED_B_LEDGER_UNKNOWN_STATUS")
    if report["cardinality_violations"]:
        errors.append(f"UNAPPROVED_MULTI_AID_PRS_REMAIN: {[v['pull_request'] for v in report['cardinality_violations']]}")
    approved_batch_prs, _, _ = _policy_sets(policy if policy is not None else DEFAULT_CLAIM_RECONCILIATION_POLICY)
    completed_states = {"COMPLETED", "COMPLETED_SKIPPED_ON_RESUME"}
    incomplete_steps: list[str] = []
    expected_cleared: set[str] = set()
    seen_keys: set[str] = set()
    for idx, step in enumerate(steps):
        if not isinstance(step, dict) or not isinstance(step.get("step_key"), str) or not step["step_key"].strip():
            errors.append(f"INVALID_PLAN_STEP_AT_INDEX: {idx}")
            continue
        sk = step["step_key"]
        if sk in seen_keys:
            errors.append(f"DUPLICATE_PLAN_STEP_KEY: {sk}")
            continue
        seen_keys.add(sk)
        state = step.get("state")
        if state in completed_states:
            if step.get("disposition") == "APPROVED_BATCH":
                m = re.fullmatch(r"D:PR-([1-9][0-9]*)", sk)
                if not m or int(m.group(1)) not in approved_batch_prs:
                    errors.append(f"UNAPPROVED_BATCH_DISPOSITION_FORGERY: {sk}")
                    continue
            elif _validate_owner_decision_ref(step.get("owner_decision_ref")) is None:
                errors.append(f"INVALID_OR_MISSING_OWNER_DECISION_REF: {sk}")
                continue
            expected_cleared.add(sk)
        else:
            incomplete_steps.append(f"{sk}:{state}")

    if incomplete_steps:
        errors.append(f"INCOMPLETE_OR_BLOCKED_PLAN_STEPS: {sorted(incomplete_steps)}")

    slices = report["slices"]
    remaining_keys = (
        {f"{p}:{i['work_item_id']}" for p, k in (("A", "A_ref_only"), ("B", "B_tree_only"), ("C", "C_null_pr"), ("E", "E_stale_claimed"), ("F", "F_abandoned_no_history")) for i in slices[k]}
        | {f"D:PR-{i['pull_request']}" for i in slices["D_multi_aid_prs"] if i["disposition"] != "APPROVED_BATCH"}
    )

    if not expected_cleared and remaining_keys:
        errors.append(f"NO_COMPLETED_STEPS_WITH_REMAINING_FINDINGS: {sorted(remaining_keys)}")

    still_present = sorted(expected_cleared & remaining_keys)
    if still_present:
        errors.append(f"COMPLETED_STEPS_STILL_PRESENT_AFTER_MIGRATION: {still_present}")
    unplanned_remaining = sorted(remaining_keys - expected_cleared)
    if unplanned_remaining and not incomplete_steps:
        errors.append(f"UNRESOLVED_FINDINGS_REMAIN_AFTER_MIGRATION: {unplanned_remaining}")
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Read-only work-item claim reconciliation, cardinality audit, and resumable migration planner (#1759)."
    )
    parser.add_argument("--repo-root", default=".", help="Git repository root.")
    parser.add_argument("--a-prefix", default=DEFAULT_A_PREFIX, help="Git ref prefix for Authority A claim refs.")
    parser.add_argument("--events-prefix", default=DEFAULT_EVENTS_PREFIX, help="Git ref prefix for Authority A claim event refs.")
    parser.add_argument("--b-ref", default=DEFAULT_B_REF, help="Git ref for Authority B claim ledger.")
    parser.add_argument("--b-path", default=DEFAULT_B_PATH, help="Path to B ledger YAML inside --b-ref.")
    parser.add_argument("--tree-ref", default=DEFAULT_TREE_REF, help="Git commit/ref for work-item manifest tree.")
    parser.add_argument("--policy", default=DEFAULT_POLICY_PATH, help="Path to reconciliation policy YAML.")
    parser.add_argument("--enforce-cardinality", action="store_true", help="Exit 1 if any unapproved multi-AID PR exists.")
    parser.add_argument("--emit-plan", default="", help="Optional path to write resumable migration plan JSON.")
    parser.add_argument("--resume-from", default="", help="Optional prior plan JSON for idempotent checkpoint resume.")
    parser.add_argument("--verify-post-migration", default="", help="Verify live authorities against a migration plan JSON.")
    parser.add_argument("--json", action="store_true", help="Emit full JSON report to stdout.")
    args = parser.parse_args(argv)

    repo_root = Path(args.repo_root).resolve()
    policy_path: Path | None = None
    if args.policy:
        policy_path = Path(args.policy)
        if not policy_path.is_absolute():
            policy_path = repo_root / policy_path

    try:
        policy = load_policy(policy_path)
        a_records, a_digest = read_authority_a(repo_root, args.a_prefix, events_prefix=args.events_prefix)
        b_rows, b_commit, b_digest = read_authority_b(repo_root, args.b_ref, args.b_path)
        tree_aids, tree_commit = read_tree_work_items(repo_root, args.tree_ref)
    except AuthorityIncompleteError as exc:
        print(f"INCOMPLETE: {exc}", file=sys.stderr)
        return 2
    report = build_reconciliation_report(a_records, b_rows, tree_aids, policy, a_digest=a_digest, b_commit=b_commit, b_digest=b_digest, tree_commit=tree_commit)
    if args.emit_plan:
        prior = None
        if args.resume_from:
            try:
                prior = json.loads(Path(args.resume_from).read_text(encoding="utf-8"))
            except Exception as exc:
                print(f"INCOMPLETE: RESUME_PLAN_UNREADABLE: {exc}", file=sys.stderr)
                return 2
        try:
            plan = build_resumable_plan(report, prior_checkpoint=prior)
        except AuthorityIncompleteError as exc:
            print(f"INCOMPLETE: {exc}", file=sys.stderr)
            return 2
        Path(args.emit_plan).write_text(json.dumps(plan, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    if args.verify_post_migration:
        try:
            plan_data = json.loads(Path(args.verify_post_migration).read_text(encoding="utf-8"))
        except Exception as exc:
            print(f"INCOMPLETE: VERIFY_PLAN_UNREADABLE: {exc}", file=sys.stderr)
            return 2
        errors = verify_post_migration(report, plan_data, policy=policy)
        if errors:
            print("\n".join(f"POST_MIGRATION_FAIL: {err}" for err in errors), file=sys.stderr)
            return 1
        print("POST_MIGRATION_VERIFIED: OK")
        return 0

    if args.json:
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        t = report["totals"]
        print(
            f"CLAIM_RECONCILIATION_DRY_RUN: A={t['a_refs']} B={t['b_rows']} TREE={t['tree_manifests']} "
            f"A_ONLY={t['slice_a_ref_only']} TREE_ONLY={t['slice_b_tree_only']} NULL_PR={t['slice_c_null_pr']} "
            f"MULTI_AID_PR={t['slice_d_multi_aid_prs']} (UNAPPROVED={t['slice_d_unapproved_violations']}) "
            f"STALE_CLAIMED={t['slice_e_stale_claimed']} ABANDONED_NO_HIST={t['slice_f_abandoned_no_history']}"
        )

    if args.enforce_cardinality and report["cardinality_violations"]:
        print(
            f"CARDINALITY_VIOLATION: {len(report['cardinality_violations'])} unapproved multi-AID PR(s)",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
