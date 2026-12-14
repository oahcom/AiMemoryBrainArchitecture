"""Core owner ACK parsing, semantic diff hashing, and verdict evaluation (stdlib only)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import hashlib
import json
import re
from typing import Any, Mapping, Sequence
import uuid

from scripts.ci.fast_track.owner_ack_models import (
    STATUS_ELIGIBLE,
    STATUS_FALLBACK,
    SessionIdentityRatchetContext,
    _FORBIDDEN_OWNER_ROLES,
    _first,
    _ratchet_context_dict,
)

ACK_TTL_HOURS: int = 168
VERDICT_SCHEMA_VERSION = "fast_track_ack_verdict.v1"
_SHA40_RE = re.compile(r"^[0-9a-f]{40}$")
_ACK_BLOCK_RE = re.compile(
    r"<!--\s*AIMBA_OWNER_ACK\s+(\{.*?\})\s*-->",
    re.DOTALL,
)
_OWNER_NORM_RE = re.compile(r"^(?:owner:)?([A-I])$")
_HUNK_HEADER_RE = re.compile(r"^@@ -\d+(?:,\d+)? \+\d+(?:,\d+)? @@(.*)$")
_DECISION_REVIEW_STATES: frozenset[str] = frozenset({"APPROVED", "CHANGES_REQUESTED", "DISMISSED"})
_KNOWN_ACK_KEYS: frozenset[str] = frozenset(
    {
        "schema_version",
        "owner",
        "repo",
        "pr_number",
        "head_sha",
        "owner_session_id",
        "owner_role",
        "role",
        "verdict",
        "approved",
        "owner_login",
        "ack_timestamp",
        "semantic_patch_hash",
        "rationale",
        "evidence_refs",
    }
)
ACK_CLOCK_SKEW = timedelta(minutes=5)


def _is_valid_uuid(value: str) -> bool:
    """Validate canonical standard UUID string format."""
    if not isinstance(value, str):
        return False
    cleaned = value.strip()
    if len(cleaned) != 36:
        return False
    try:
        parsed = uuid.UUID(cleaned)
    except ValueError:
        return False
    return str(parsed) == cleaned.lower()


def parse_iso_timestamp(value: str) -> datetime:
    """Parse an ISO-8601 timestamp string into a timezone-aware UTC datetime."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Timestamp must be a non-empty ISO-8601 string.")
    normalized = value.strip()
    if normalized.endswith("Z"):
        normalized = normalized[:-1] + "+00:00"
    dt = datetime.fromisoformat(normalized)
    if dt.tzinfo is None or dt.utcoffset() is None:
        raise ValueError("Timestamp must include an explicit timezone offset.")
    return dt.astimezone(timezone.utc)


def _normalize_owner_id(raw_owner: Any) -> str | None:
    if not isinstance(raw_owner, str):
        return None
    match = _OWNER_NORM_RE.match(raw_owner.strip())
    if not match:
        return None
    return match.group(1)


def compute_semantic_patch_hash(diff_text: str) -> str:
    """Compute a deterministic SHA-256 hash of semantic diff content.

    Ignores volatile git index hashes and line-number offsets in @@ hunk headers
    so clean rebases preserve the semantic hash, while any added/removed line or
    file-path change alters the hash (L-05).
    """
    if not isinstance(diff_text, str):
        raise ValueError("diff_text must be a string.")
    normalized_lines: list[str] = []
    for raw_line in diff_text.replace("\r\n", "\n").split("\n"):
        if raw_line.startswith("index "):
            continue
        hunk_match = _HUNK_HEADER_RE.match(raw_line)
        if hunk_match:
            context_tail = hunk_match.group(1).strip()
            normalized_lines.append(f"@@ {context_tail}" if context_tail else "@@")
            continue
        if raw_line.startswith(("diff --git ", "--- ", "+++ ", "rename from ", "rename to ")):
            normalized_lines.append(raw_line)
        elif raw_line.startswith(("+", "-")):
            normalized_lines.append(raw_line)
    canonical = "\n".join(normalized_lines)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def detect_semantic_diff_drift(expected_hash: str, diff_text: str) -> tuple[bool, str]:
    """Return (has_drift, actual_hash) comparing expected_hash against diff_text."""
    actual_hash = compute_semantic_patch_hash(diff_text)
    if not isinstance(expected_hash, str) or not expected_hash.strip():
        return True, actual_hash
    return actual_hash != expected_hash.strip().lower(), actual_hash


def _extract_ack_payloads(body: str) -> tuple[list[dict[str, Any]], list[str]]:
    """Extract JSON dicts from <!-- AIMBA_OWNER_ACK {...} --> blocks.

    Returns (payloads, malformed_diagnostics). A block that cannot be decoded is
    reported as a diagnostic instead of being silently ignored (P1-4).
    """
    if not isinstance(body, str) or not body:
        return [], []
    payloads: list[dict[str, Any]] = []
    malformed: list[str] = []
    for match in _ACK_BLOCK_RE.finditer(body):
        raw_json = match.group(1)
        try:
            parsed = json.loads(raw_json)
        except json.JSONDecodeError:
            malformed.append("malformed_owner_ack_payload:invalid_json")
            continue
        if not isinstance(parsed, dict):
            malformed.append("malformed_owner_ack_payload:not_a_json_object")
            continue
        payloads.append(parsed)
    return payloads, malformed


def _active_reviews_by_reviewer(
    reviews: Sequence[Mapping[str, Any]],
) -> dict[str, Mapping[str, Any]]:
    """Determine each reviewer's latest decision review (APPROVED/CHANGES_REQUESTED/DISMISSED)."""
    latest: dict[str, tuple[datetime, int, Mapping[str, Any]]] = {}
    for idx, review in enumerate(reviews):
        state = str(review.get("state", "")).strip().upper()
        if state not in _DECISION_REVIEW_STATES:
            continue
        user = review.get("user")
        login = (
            review.get("author_login")
            or (user.get("login") if isinstance(user, Mapping) else None)
            or ""
        )
        login_norm = str(login).strip().lower()
        if not login_norm:
            continue
        submitted_raw = review.get("submitted_at") or review.get("created_at")
        if not submitted_raw:
            continue
        try:
            submitted_dt = parse_iso_timestamp(str(submitted_raw))
        except ValueError:
            continue
        prev = latest.get(login_norm)
        if prev is None or (submitted_dt, idx) > (prev[0], prev[1]):
            latest[login_norm] = (submitted_dt, idx, review)
    return {login: item[2] for login, item in latest.items()}


def validate_owner_acks(
    *,
    repo: str,
    pr_number: int,
    head_sha: str,
    head_commit_timestamp: str,
    pr_author: str,
    required_owners: Sequence[str],
    reviews: Sequence[Mapping[str, Any]],
    comments: Sequence[Mapping[str, Any]],
    base_branch: str = "",
    base_sha: str = "",
    ratchet_context: SessionIdentityRatchetContext | None = None,
    ack_ttl_hours: int = ACK_TTL_HOURS,
    now: datetime | None = None,
    diff_text: str | None = None,
    pr_body: str | None = None,
    ack_run_id: str | int | None = None,
) -> dict[str, Any]:
    """Validate full Owner ACKs for a PR and return a fast_track_ack_verdict.v1 dict."""
    _ = pr_body  # Explicitly ignored: PR body must never be parsed for ACK blocks (L-02).
    eval_now = now.astimezone(timezone.utc) if now else datetime.now(timezone.utc)
    ctx = ratchet_context or SessionIdentityRatchetContext()
    failures: list[str] = []

    norm_required: list[str] = []
    for raw_owner in required_owners:
        norm = _normalize_owner_id(raw_owner)
        if not norm:
            failures.append(f"invalid_required_owner:{raw_owner}")
        elif norm not in norm_required:
            norm_required.append(norm)
    norm_required.sort()

    if not norm_required:
        failures.append("empty_required_owners")

    valid_pr_number = (
        isinstance(pr_number, int)
        and not isinstance(pr_number, bool)
        and pr_number > 0
    )
    if not valid_pr_number:
        failures.append("invalid_pr_number")

    head_sha_norm = head_sha.strip().lower() if isinstance(head_sha, str) else ""
    if not _SHA40_RE.match(head_sha_norm):
        failures.append("invalid_head_sha_format")

    try:
        head_commit_dt = parse_iso_timestamp(head_commit_timestamp)
    except ValueError as exc:
        failures.append(f"invalid_head_commit_timestamp:{exc}")
        head_commit_dt = eval_now

    expected_patch_hash: str | None = None
    if diff_text is not None:
        expected_patch_hash = compute_semantic_patch_hash(diff_text)

    active_reviews = _active_reviews_by_reviewer(reviews)
    veto_reviewers: list[str] = []
    approved_reviews: dict[str, Mapping[str, Any]] = {}

    for login_norm, review in active_reviews.items():
        state = str(review.get("state", "")).strip().upper()
        if state == "CHANGES_REQUESTED":
            veto_reviewers.append(login_norm)
        elif state == "APPROVED":
            commit_id = review.get("commit_id")
            if commit_id is not None:
                commit_id_norm = str(commit_id).strip().lower()
                if not _SHA40_RE.match(commit_id_norm) or commit_id_norm != head_sha_norm:
                    continue
            elif not _SHA40_RE.match(head_sha_norm):
                continue
            approved_reviews[login_norm] = review

    if veto_reviewers:
        failures.append(
            f"unresolved_changes_requested_veto:{','.join(sorted(veto_reviewers))}"
        )

    candidates: list[tuple[str, str, str | None, dict[str, Any], str | None, str]] = []

    def _canonical_payload_sha256(obj: Mapping[str, Any]) -> str:
        return hashlib.sha256(
            json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()

    for login_norm, review in approved_reviews.items():
        body = str(review.get("body") or "")
        submitted = review.get("submitted_at") or review.get("created_at")
        review_node_id = str(review.get("node_id") or "").strip() or None
        payloads, malformed = _extract_ack_payloads(body)
        failures.extend(malformed)
        for payload in payloads:
            candidates.append(
                (
                    "review",
                    login_norm,
                    str(submitted) if submitted else None,
                    payload,
                    review_node_id,
                    _canonical_payload_sha256(payload),
                )
            )

    for comment in comments:
        if "is_minimized" in comment:
            minimized_flag = comment.get("is_minimized")
        elif "isMinimized" in comment:
            minimized_flag = comment.get("isMinimized")
        else:
            minimized_flag = None
        if minimized_flag is True:
            continue
        user = comment.get("user")
        login = (
            comment.get("author_login")
            or (user.get("login") if isinstance(user, Mapping) else None)
            or ""
        )
        login_norm = str(login).strip().lower()
        if not login_norm:
            continue
        created = comment.get("created_at") or comment.get("updated_at")
        comment_node_id = str(comment.get("node_id") or "").strip() or None
        body = str(comment.get("body") or "")
        payloads, malformed = _extract_ack_payloads(body)
        failures.extend(malformed)
        if (payloads or malformed) and minimized_flag is not False:
            failures.append(f"comment_minimized_status_unknown:{login_norm}")
            continue
        for payload in payloads:
            candidates.append(
                (
                    "comment",
                    login_norm,
                    str(created) if created else None,
                    payload,
                    comment_node_id,
                    _canonical_payload_sha256(payload),
                )
            )

    shared_logins = ctx.shared_or_producer_logins(pr_author)
    forbidden_sids = ctx.forbidden_session_ids()
    ttl_delta = timedelta(hours=ack_ttl_hours)

    approved_by_owner: dict[str, dict[str, Any]] = {}
    used_owner_session_ids: dict[str, str] = {}

    for source_kind, author_login_norm, fallback_ts, payload, source_node_id, payload_sha256 in candidates:
        unknown_keys = sorted(set(payload) - _KNOWN_ACK_KEYS)
        if unknown_keys:
            failures.append(
                "malformed_owner_ack_payload:unknown_keys:" + ",".join(unknown_keys)
            )
            continue

        owner = _normalize_owner_id(payload.get("owner"))
        if not owner:
            failures.append(
                "malformed_owner_ack_payload:missing_or_invalid_owner:"
                f"{source_kind}:{author_login_norm}"
            )
            continue
        if owner not in norm_required:
            continue

        is_shared_account = author_login_norm in shared_logins
        has_native_approved_review = author_login_norm in approved_reviews
        has_cross_account_approved_review = (
            not is_shared_account and has_native_approved_review
        )

        if has_cross_account_approved_review:
            ack_channel = "cross_account_approved_review"
        elif is_shared_account and (
            source_kind == "comment"
            or (source_kind == "review" and has_native_approved_review)
        ):
            if not ctx.has_producer_session_ids():
                failures.append(
                    f"owner:{owner}:missing_ratchet_producer_session_ids"
                )
                continue
            ack_channel = (
                "shared_account_approved_review"
                if source_kind == "review"
                else "shared_account_ratchet_comment"
            )
        else:
            failures.append(
                f"owner:{owner}:missing_native_approved_review_for_{author_login_norm}"
            )
            continue

        if not ctx.is_login_trusted_for_owner(owner, author_login_norm):
            failures.append(
                f"owner:{owner}:untrusted_owner_login:{author_login_norm}"
            )
            continue

        ack_login = payload.get("owner_login")
        if ack_login is not None and str(ack_login).strip().lower() != author_login_norm:
            failures.append(f"owner:{owner}:owner_login_mismatch")
            continue

        ack_sha = payload.get("head_sha")
        ack_sha_clean = ack_sha.strip().lower() if isinstance(ack_sha, str) else ""
        if not _SHA40_RE.match(ack_sha_clean) or ack_sha_clean != head_sha_norm:
            failures.append(f"owner:{owner}:head_sha_mismatch")
            continue

        ack_repo = payload.get("repo")
        if not isinstance(ack_repo, str) or ack_repo.strip() != repo:
            failures.append(f"owner:{owner}:repo_mismatch")
            continue

        ack_pr = payload.get("pr_number")
        if (
            isinstance(ack_pr, bool)
            or not isinstance(ack_pr, int)
            or ack_pr <= 0
            or ack_pr != pr_number
        ):
            failures.append(f"owner:{owner}:pr_number_mismatch")
            continue

        raw_ts = payload.get("ack_timestamp") or fallback_ts
        try:
            ack_dt = parse_iso_timestamp(str(raw_ts))
        except ValueError:
            failures.append(f"owner:{owner}:invalid_ack_timestamp")
            continue

        if ack_dt > eval_now + ACK_CLOCK_SKEW:
            failures.append(f"owner:{owner}:ack_timestamp_in_future")
            continue

        if ack_dt < head_commit_dt:
            failures.append(f"owner:{owner}:ack_before_head_commit")
            continue

        if (eval_now - ack_dt) > ttl_delta:
            failures.append(f"owner:{owner}:ack_ttl_expired")
            continue

        if expected_patch_hash is not None:
            ack_patch_hash = payload.get("semantic_patch_hash")
            if (
                not isinstance(ack_patch_hash, str)
                or ack_patch_hash.strip().lower() != expected_patch_hash
            ):
                failures.append(f"owner:{owner}:semantic_patch_hash_drift")
                continue

        owner_sid = payload.get("owner_session_id")
        if not isinstance(owner_sid, str) or not _is_valid_uuid(owner_sid):
            failures.append(f"owner:{owner}:invalid_or_missing_owner_session_uuid")
            continue
        owner_sid_clean = owner_sid.strip().lower()
        if owner_sid_clean in forbidden_sids:
            failures.append(f"owner:{owner}:session_id_collision_or_retired")
            continue
        if (
            is_shared_account
            and not ctx.is_shared_session_bound_to_owner(owner, owner_sid_clean)
        ):
            failures.append(f"owner:{owner}:unbound_shared_owner_session_id")
            continue

        owner_role = str(payload.get("owner_role") or payload.get("role") or "")
        if not ctx.is_role_allowed(owner, owner_role):
            failures.append(f"owner:{owner}:role_mismatch:{owner_role}")
            continue

        colliding_owner = next(
            (
                other_owner
                for other_owner, sid in used_owner_session_ids.items()
                if sid == owner_sid_clean and other_owner != owner
            ),
            None,
        )
        if colliding_owner is not None:
            failures.append(
                f"owner:{owner}:duplicate_owner_session_id_with_{colliding_owner}"
            )
            continue

        if owner not in approved_by_owner:
            used_owner_session_ids[owner] = owner_sid_clean
            ack_entry: dict[str, Any] = {
                "owner": owner,
                "repo": repo,
                "pr_number": pr_number,
                "owner_login": author_login_norm,
                "owner_session_id": owner_sid_clean,
                "owner_role": owner_role,
                "ack_channel": ack_channel,
                "ack_timestamp": ack_dt.isoformat(),
                "head_sha": ack_sha_clean,
                "ack_payload_sha256": payload_sha256,
            }
            if source_node_id:
                ack_entry["source_node_id"] = source_node_id
            approved_by_owner[owner] = ack_entry

    missing_owners = [owner for owner in norm_required if owner not in approved_by_owner]
    eligible = (
        len(norm_required) > 0
        and len(missing_owners) == 0
        and len(veto_reviewers) == 0
        and valid_pr_number
        and _SHA40_RE.match(head_sha_norm) is not None
    )

    normalized_ack_run_id: str | None = None
    if ack_run_id is not None and not isinstance(ack_run_id, bool):
        candidate_run_id = str(ack_run_id).strip()
        if candidate_run_id.isdigit() and int(candidate_run_id) > 0:
            normalized_ack_run_id = candidate_run_id

    return {
        "schema_version": VERDICT_SCHEMA_VERSION,
        "fast_track_status": STATUS_ELIGIBLE if eligible else STATUS_FALLBACK,
        "eligible": eligible,
        "fast_track_eligible": eligible,
        "repo": repo,
        "pr_number": pr_number,
        "base_branch": str(base_branch or "").strip(),
        "base_sha": str(base_sha or "").strip().lower(),
        "head_sha": head_sha,
        "bound_head_sha": head_sha,
        "ack_run_id": normalized_ack_run_id,
        "required_owners": [f"owner:{o}" for o in norm_required],
        "approved_owners": [f"owner:{o}" for o in sorted(approved_by_owner)],
        "missing_owners": [f"owner:{o}" for o in missing_owners],
        "vetoed_by_changes_requested": sorted(veto_reviewers),
        "semantic_patch_hash": expected_patch_hash,
        "ack_ttl_hours": ack_ttl_hours,
        "evaluated_at": eval_now.isoformat(),
        "acks": [
            {"owner": rec["owner"], "head_sha": rec["head_sha"], "approved": True, **rec}
            for rec in approved_by_owner.values()
        ],
        "approved_records": approved_by_owner,
        "failures": sorted(set(failures)),
    }
