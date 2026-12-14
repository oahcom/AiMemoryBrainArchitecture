"""Shared schema constants, UTC helpers, owner normalization, and patch-id logic for fast-track."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
import hashlib
import hmac
import json
from pathlib import Path
import re
import subprocess
from typing import Any, Mapping, Sequence

RECEIPT_SCHEMA_VERSION_V1 = "aimba.fast_track.receipt.v1"
MIN_HMAC_SECRET_BYTES = 32
RELEASE_BRANCH_RE = re.compile(r"^release/\d{4}-\d{2}-\d{2}$")
CST_TIMEZONE = timezone(timedelta(hours=8))
RELEASE_BRANCH_ROLLOVER_DAYS = 1
SHA40_RE = re.compile(r"^[0-9a-fA-F]{40}$")
REPO_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")


def validate_release_branch_date(
    base_branch: str,
    *,
    now: datetime | None = None,
    max_rollover_days: int = RELEASE_BRANCH_ROLLOVER_DAYS,
) -> date:
    """Validate release/YYYY-MM-DD syntax, calendar date, and active CST (UTC+8) release window."""
    if not isinstance(base_branch, str) or not RELEASE_BRANCH_RE.fullmatch(base_branch):
        raise ValueError(
            f"base_branch {base_branch!r} does not match ^release/\\d{{4}}-\\d{{2}}-\\d{{2}}$."
        )
    date_part = base_branch.split("/", 1)[1]
    try:
        branch_date = date.fromisoformat(date_part)
    except ValueError as exc:
        raise ValueError(
            f"base_branch {base_branch!r} has an invalid calendar date {date_part!r}."
        ) from exc
    eval_now = now if now is not None else datetime.now(timezone.utc)
    if eval_now.tzinfo is None:
        eval_now = eval_now.replace(tzinfo=timezone.utc)
    today_cst = eval_now.astimezone(CST_TIMEZONE).date()
    if branch_date > today_cst:
        raise ValueError(
            f"base_branch {base_branch!r} date {branch_date.isoformat()} exceeds current CST (UTC+8) date {today_cst.isoformat()}."
        )
    if max_rollover_days < 0:
        raise ValueError("max_rollover_days must be non-negative.")
    earliest_active_cst = today_cst - timedelta(days=max_rollover_days)
    if branch_date < earliest_active_cst:
        raise ValueError(
            f"base_branch {base_branch!r} date {branch_date.isoformat()} is older than active CST (UTC+8) release window "
            f"[{earliest_active_cst.isoformat()}, {today_cst.isoformat()}]."
        )
    return branch_date

REQUIRED_RECEIPT_FIELDS: tuple[str, ...] = (
    "schema_version",
    "repo",
    "base_branch",
    "pr_number",
    "head_sha",
    "merge_commit_sha",
    "expected_patch_id",
    "worker_session_id",
    "required_owners",
    "acks",
    "automerge_actor_id",
    "issued_at",
    "expires_at",
    "payload_sha256",
    "hmac_sha256",
)


def canonical_json_bytes(data: Mapping[str, Any]) -> bytes:
    """Serialize a mapping to canonical UTF-8 JSON bytes."""
    return json.dumps(
        data,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")


def canonical_json_str(data: Mapping[str, Any]) -> str:
    """Serialize a mapping to a canonical JSON string."""
    return canonical_json_bytes(data).decode("utf-8")


def canonicalize_receipt_payload(payload_dict: Mapping[str, Any]) -> bytes:
    """Canonicalize unsigned receipt payload bytes (excluding hash/signature fields)."""
    filtered = {
        k: v
        for k, v in payload_dict.items()
        if k not in ("payload_sha256", "hmac_sha256")
    }
    return canonical_json_bytes(filtered)


def compute_payload_sha256(payload_dict: Mapping[str, Any]) -> str:
    """Compute SHA-256 hex digest of canonical unsigned receipt payload."""
    return hashlib.sha256(canonicalize_receipt_payload(payload_dict)).hexdigest()


def compute_hmac_sha256(secret_bytes: bytes, payload_sha256: str) -> str:
    """Compute HMAC-SHA256 hex digest over payload_sha256 ASCII bytes."""
    return hmac.new(
        secret_bytes, payload_sha256.encode("ascii"), hashlib.sha256
    ).hexdigest()


def parse_iso_utc(value: str, *, require_tz: bool = False) -> datetime:
    """Parse an ISO-8601 timestamp string into a timezone-aware UTC datetime."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Timestamp must be a non-empty ISO-8601 string.")
    normalized = value.strip()
    if normalized.endswith("Z"):
        normalized = normalized[:-1] + "+00:00"
    dt = datetime.fromisoformat(normalized)
    if dt.tzinfo is None:
        if require_tz:
            raise ValueError(f"Timestamp must include explicit timezone offset or 'Z': {value!r}")
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def format_iso_utc(dt: datetime) -> str:
    """Format a timezone-aware datetime as canonical UTC ISO-8601 with 'Z' suffix."""
    if dt.tzinfo is None:
        raise ValueError("Datetime must be timezone-aware.")
    return dt.astimezone(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def normalize_owner_identifier(owner: str) -> str:
    """Normalize an owner identifier (strip whitespace, leading '@', and 'owner:' prefix)."""
    cleaned = str(owner).strip().lstrip("@").lower()
    return cleaned[6:] if cleaned.startswith("owner:") else cleaned


def extract_approved_ack_owners(
    acks: Sequence[Any], expected_head_sha: str
) -> tuple[str, ...]:
    """Return normalized owners from ACK records satisfying L-01/L-02 bindings."""
    approved: list[str] = []
    seen: set[str] = set()
    expected_lower = expected_head_sha.lower()
    for ack in acks:
        if not isinstance(ack, Mapping):
            continue
        if ack.get("approved") is not True:
            continue
        ack_head = ack.get("head_sha")
        if not isinstance(ack_head, str) or ack_head.lower() != expected_lower:
            continue
        owner_session_id = ack.get("owner_session_id")
        if not isinstance(owner_session_id, str) or not owner_session_id.strip():
            continue
        owner = ""
        for key in ("owner", "login", "actor", "reviewer"):
            candidate = ack.get(key)
            if isinstance(candidate, str) and candidate.strip():
                owner = normalize_owner_identifier(candidate)
                break
        if owner and owner not in seen:
            seen.add(owner)
            approved.append(owner)
    return tuple(approved)


def compute_commit_patch_id(commit_sha: str, *, repo_dir: str = ".") -> str:
    """Compute canonical stable git patch-id for a commit via 2-dot diff-tree --binary."""
    if not isinstance(commit_sha, str) or not SHA40_RE.fullmatch(commit_sha):
        raise ValueError(
            f"commit_sha must be an exact 40-character hexadecimal SHA (got {commit_sha!r})."
        )
    normalized_sha = commit_sha.lower()
    diff_proc = subprocess.run(
        ["git", "diff-tree", "--no-commit-id", "-p", "--binary", normalized_sha],
        cwd=repo_dir,
        text=True,
        capture_output=True,
        check=False,
    )
    if diff_proc.returncode != 0:
        raise ValueError(
            f"git diff-tree failed for {normalized_sha} (rc={diff_proc.returncode}): {diff_proc.stderr.strip()}"
        )
    patch_proc = subprocess.run(
        ["git", "patch-id", "--stable"],
        cwd=repo_dir,
        input=diff_proc.stdout,
        text=True,
        capture_output=True,
        check=False,
    )
    if patch_proc.returncode != 0:
        raise ValueError(
            f"git patch-id --stable exited {patch_proc.returncode}: {patch_proc.stderr.strip()}"
        )
    for token in patch_proc.stdout.split():
        if SHA40_RE.fullmatch(token):
            return token.lower()
    raise ValueError(
        f"git patch-id --stable produced no 40-char hex patch id for {normalized_sha}: {patch_proc.stdout!r}"
    )


def extract_reported_parent_sha(merge_resp: Mapping[str, Any]) -> str | None:
    """Extract first parent SHA if surfaced by a merge response payload."""
    if isinstance(merge_resp.get("parent_sha"), str):
        return merge_resp["parent_sha"].strip().lower()
    parents = merge_resp.get("parents")
    if isinstance(parents, list) and parents:
        first_p = parents[0]
        if isinstance(first_p, Mapping) and isinstance(first_p.get("sha"), str):
            return first_p["sha"].strip().lower()
        if isinstance(first_p, str):
            return first_p.strip().lower()
    return None


def build_base_sha_race_manifest(
    *,
    repo: str,
    pr_number: int,
    base_branch: str | None,
    head_sha: str,
    merge_sha: str,
    expected_base_sha: str,
    actual_parent_sha: str,
    worker_session_id: str | None = None,
    automerge_actor_id: str | None = None,
    issued_at: str | None = None,
    expires_at: str | None = None,
    receipt_ref: str | None = None,
) -> dict[str, Any]:
    """Build structured auditable recovery manifest for post-merge BASE_SHA_RACE_DETECTED."""
    return {
        "reason": "BASE_SHA_RACE_DETECTED",
        "status": "MERGE_SUCCEEDED_BASE_SHA_RACE_DETECTED",
        "failed_stage": "verify_merge_parent_sha",
        "idempotent_backfill_supported": False,
        "repo": repo,
        "pr_number": pr_number,
        "base_branch": base_branch,
        "head_sha": head_sha,
        "merge_sha": merge_sha,
        "merge_commit_sha": merge_sha,
        "expected_base_sha": expected_base_sha,
        "actual_parent_sha": actual_parent_sha,
        "worker_session_id": worker_session_id,
        "automerge_actor_id": automerge_actor_id,
        "issued_at": issued_at,
        "expires_at": expires_at,
        "receipt_ref": receipt_ref,
    }


def build_post_merge_parent_lookup_manifest(
    *,
    repo: str,
    pr_number: int,
    base_branch: str | None,
    head_sha: str,
    merge_sha: str,
    expected_base_sha: str,
    error: str,
    worker_session_id: str | None = None,
    automerge_actor_id: str | None = None,
    issued_at: str | None = None,
    expires_at: str | None = None,
    receipt_ref: str | None = None,
) -> dict[str, Any]:
    """Build structured recovery manifest when post-merge parent commit lookup fails."""
    return {
        "reason": "POST_MERGE_PARENT_LOOKUP_FAILED",
        "status": "MERGE_SUCCEEDED_PARENT_LOOKUP_FAILED",
        "failed_stage": "verify_merge_parent_sha",
        "parent_verification_status": "incomplete",
        "idempotent_backfill_supported": False,
        "repo": repo,
        "pr_number": pr_number,
        "base_branch": base_branch,
        "head_sha": head_sha,
        "merge_sha": merge_sha,
        "merge_commit_sha": merge_sha,
        "expected_base_sha": expected_base_sha,
        "actual_parent_sha": None,
        "worker_session_id": worker_session_id,
        "automerge_actor_id": automerge_actor_id,
        "issued_at": issued_at,
        "expires_at": expires_at,
        "receipt_ref": receipt_ref,
        "error": error,
    }


def build_receipt_persist_failure_manifest(
    *,
    failed_stage: str,
    repo: str,
    pr_number: int,
    base_branch: str,
    head_sha: str,
    merge_commit_sha: str,
    expected_patch_id: str | None,
    worker_session_id: str,
    automerge_actor_id: str,
    issued_at: str,
    expires_at: str,
    receipt_ref: str,
    commit_message: str,
    receipt_payload_sha256: str | None,
    receipt_dict: dict[str, Any] | None,
    error: str,
) -> dict[str, Any]:
    """Build compensation manifest when post-merge receipt signing or ref persistence fails."""
    return {
        "status": "MERGE_SUCCEEDED_RECEIPT_PERSIST_FAILED",
        "failed_stage": failed_stage,
        "idempotent_backfill_supported": True,
        "repo": repo,
        "pr_number": pr_number,
        "base_branch": base_branch,
        "head_sha": head_sha,
        "merge_commit_sha": merge_commit_sha,
        "expected_patch_id": expected_patch_id,
        "worker_session_id": worker_session_id,
        "automerge_actor_id": automerge_actor_id,
        "issued_at": issued_at,
        "expires_at": expires_at,
        "receipt_ref": receipt_ref,
        "commit_message": commit_message,
        "receipt_payload_sha256": receipt_payload_sha256,
        "receipt": receipt_dict,
        "error": error,
    }


def persist_compensation_manifest(
    manifest_path: str | Path | None,
    manifest: Mapping[str, Any],
) -> Path | None:
    """Persist compensation/recovery manifest JSON to disk when a path is provided."""
    if not manifest_path:
        return None
    target = Path(manifest_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(dict(manifest), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return target


def load_required_ci_checks(
    config_path: Path,
    extra_checks: Sequence[str] = (),
) -> tuple[str, ...]:
    """Load active main required contexts from SSOT config plus extra fast-track gates."""
    raw = json.loads(config_path.read_text(encoding="utf-8"))
    inventories = raw.get("inventories")
    if not isinstance(inventories, list) or not inventories:
        raise RuntimeError(f"Invalid main-required-contexts config at {config_path}")
    active = [inv for inv in inventories if isinstance(inv, Mapping) and inv.get("effective_until") is None]
    selected = active[-1] if active else inventories[-1]
    contexts = selected.get("contexts")
    if not isinstance(contexts, list) or not contexts:
        raise RuntimeError(f"Active inventory in {config_path} has no required contexts")
    ordered: list[str] = []
    for name in (*contexts, *extra_checks):
        if isinstance(name, str) and name.strip() and name not in ordered:
            ordered.append(name)
    return tuple(ordered)
