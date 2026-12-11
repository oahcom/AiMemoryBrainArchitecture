"""AIMBA Fast-Track Full Owner Ack Validator (PEP 420 namespace package, stdlib only).

Implements:
- validate_owner_acks(...): dual-channel verification supporting:
  1. Cross-account GitHub native APPROVED review + structured <!-- AIMBA_OWNER_ACK {...} -->
  2. Shared-account AI Owner non-minimized comment <!-- AIMBA_OWNER_ACK {...} -->
     strictly proven by SessionIdentityRatchetContext (valid standard UUID
     owner_session_id distinct from worker/author/committer & other owners,
     not retired, and role matching with worker/author/committer roles forbidden).
- Blocks pr_body injection and is_minimized=true comments.
- Mandatory checks: 40-char hex head_sha, repo, pr_number, ack_timestamp >= head_commit_timestamp,
  unresolved CHANGES_REQUESTED veto, and ACK_TTL_HOURS (default 168h) expiration.
- compute_semantic_patch_hash(diff_text) & detect_semantic_diff_drift(...) for L-05.
- CLI entry point outputting fast_track_ack_verdict.v1 JSON and idempotent PR status Markdown.

Fail-closed GitHub transport (P1-2): every list endpoint follows the `Link: rel="next"`
pagination chain and PR `files` collection is cross-checked against the PR's declared
`changed_files` count (plus the hard 3000-file GitHub cap), so an Owner can never be
silently dropped because a PR exceeds one page of results.

Governed ratchet context (P1-3): the CI path loads `SessionIdentityRatchetContext` from
`.governance/session-ratchet.yaml` when that governed file exists, otherwise from the
`AID-*/session-evidence.md` files touched by the PR plus commit/event identities, and
passes `allowed_roles_by_owner` through to the validator.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import http.client
import json
import os
import re
import sys
from typing import Any, Mapping, Sequence
from urllib.parse import quote
import urllib.error
import urllib.request
import uuid
from scripts.ci.fast_track.owner_ack_models import (
    IDEMPOTENT_COMMENT_MARKER,
    STATUS_ELIGIBLE,
    STATUS_FALLBACK,
    GitHubContextError,
    SessionIdentityRatchetContext,
    _FORBIDDEN_OWNER_ROLES,
    _first,
    _is_aid_session_evidence_path,
    _parse_session_ratchet_yaml,
    _ratchet_context_dict,
    render_status_markdown,
)

from scripts.ci.fast_track.path_owner_resolver import (
    PathResolutionError,
    resolve_owners_for_changes,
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
_DECISION_REVIEW_STATES: frozenset[str] = frozenset({"APPROVED", "CHANGES_REQUESTED"})
_LINK_NEXT_RE = re.compile(r'<([^>]+)>\s*;\s*rel="next"')
_EVIDENCE_SESSION_RE = re.compile(
    r"^\s*(?:-\s*)?implementing_ai_session\s*[:：]\s*"
    r"([0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12})\s*$",
    re.MULTILINE,
)

# GitHub hard-caps a PR's `files` listing at 3000 entries; beyond that the API
# truncates silently, so hitting the cap must fall back rather than pass.
PR_FILES_MAX = 3000
PER_PAGE = 100
_GOVERNED_RATCHET_PATH = ".governance/session-ratchet.yaml"

# Every key defined by scripts/ci/fast_track/schemas/owner_ack.v1.schema.json.
# Anything else inside a `<!-- AIMBA_OWNER_ACK {...} -->` block is a malformed
# payload and must surface as a diagnostic instead of being skipped (P1-4).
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
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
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
    """Determine each reviewer's latest decision review (APPROVED/CHANGES_REQUESTED)."""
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

    if not isinstance(head_sha, str) or not _SHA40_RE.match(head_sha):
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
            if commit_id is not None and str(commit_id).strip() != head_sha:
                continue
            approved_reviews[login_norm] = review

    if veto_reviewers:
        failures.append(
            f"unresolved_changes_requested_veto:{','.join(sorted(veto_reviewers))}"
        )

    candidates: list[tuple[str, str, str | None, dict[str, Any]]] = []

    for login_norm, review in approved_reviews.items():
        body = str(review.get("body") or "")
        submitted = review.get("submitted_at") or review.get("created_at")
        payloads, malformed = _extract_ack_payloads(body)
        failures.extend(malformed)
        for payload in payloads:
            candidates.append(
                ("review", login_norm, str(submitted) if submitted else None, payload)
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
        body = str(comment.get("body") or "")
        payloads, malformed = _extract_ack_payloads(body)
        failures.extend(malformed)
        if (payloads or malformed) and minimized_flag is not False:
            failures.append(f"comment_minimized_status_unknown:{login_norm}")
            continue
        for payload in payloads:
            candidates.append(
                ("comment", login_norm, str(created) if created else None, payload)
            )

    shared_logins = ctx.shared_or_producer_logins(pr_author)
    forbidden_sids = ctx.forbidden_session_ids()
    ttl_delta = timedelta(hours=ack_ttl_hours)

    approved_by_owner: dict[str, dict[str, Any]] = {}
    used_owner_session_ids: dict[str, str] = {}

    for source_kind, author_login_norm, fallback_ts, payload in candidates:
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
        has_cross_account_approved_review = (
            not is_shared_account and author_login_norm in approved_reviews
        )

        if has_cross_account_approved_review:
            ack_channel = "cross_account_approved_review"
        elif is_shared_account and source_kind == "comment":
            if not ctx.has_producer_session_ids():
                failures.append(
                    f"owner:{owner}:missing_ratchet_producer_session_ids"
                )
                continue
            ack_channel = "shared_account_ratchet_comment"
        else:
            failures.append(
                f"owner:{owner}:missing_native_approved_review_for_{author_login_norm}"
            )
            continue

        ack_login = payload.get("owner_login")
        if ack_login is not None and str(ack_login).strip().lower() != author_login_norm:
            failures.append(f"owner:{owner}:owner_login_mismatch")
            continue

        ack_sha = payload.get("head_sha")
        if not isinstance(ack_sha, str) or not _SHA40_RE.match(ack_sha) or ack_sha != head_sha:
            failures.append(f"owner:{owner}:head_sha_mismatch")
            continue

        if payload.get("repo") != repo:
            failures.append(f"owner:{owner}:repo_mismatch")
            continue

        if payload.get("pr_number") != pr_number:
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
            approved_by_owner[owner] = {
                "owner": owner,
                "owner_login": author_login_norm,
                "owner_session_id": owner_sid_clean,
                "owner_role": owner_role,
                "ack_channel": ack_channel,
                "ack_timestamp": ack_dt.isoformat(),
                "head_sha": ack_sha,
            }

    missing_owners = [owner for owner in norm_required if owner not in approved_by_owner]
    eligible = (
        len(norm_required) > 0
        and len(missing_owners) == 0
        and len(veto_reviewers) == 0
        and _SHA40_RE.match(head_sha or "") is not None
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


def _github_api_request(
    url: str,
    token: str,
    *,
    method: str = "GET",
    payload: dict[str, Any] | None = None,
) -> Any:
    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token}",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "aimba-fast-track-owner-ack-validator",
    }
    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=30) as resp:
        raw = resp.read().decode("utf-8")
        return json.loads(raw) if raw else None


def _github_api_get_text(url: str, token: str, accept: str) -> str:
    headers = {
        "Accept": accept,
        "Authorization": f"Bearer {token}",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "aimba-fast-track-owner-ack-validator",
    }
    req = urllib.request.Request(url, headers=headers, method="GET")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8", errors="replace")


def _github_api_paginate(
    url: str,
    token: str,
    *,
    max_items: int = 10_000,
    max_pages: int = 100,
) -> list[Any]:
    """Collect every page of a GitHub list endpoint by following `Link: rel="next"`.

    Fail-closed (GitHubContextError) when the payload is not a JSON list, when the
    page chain exceeds `max_pages`, or when the collection exceeds `max_items`.
    """
    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token}",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "aimba-fast-track-owner-ack-validator",
    }
    items: list[Any] = []
    next_url: str | None = url
    pages = 0
    while next_url:
        pages += 1
        if pages > max_pages:
            raise GitHubContextError(f"github_pagination_page_limit_exceeded:{max_pages}")
        req = urllib.request.Request(next_url, headers=headers, method="GET")
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read().decode("utf-8")
            link_header = resp.headers.get("Link", "") if resp.headers else ""
        payload = json.loads(raw) if raw else []
        if not isinstance(payload, list):
            raise GitHubContextError("github_pagination_payload_not_a_list")
        items.extend(payload)
        if len(items) > max_items:
            raise GitHubContextError(f"github_pagination_item_limit_exceeded:{max_items}")
        match = _LINK_NEXT_RE.search(link_header)
        next_url = match.group(1) if match else None
    return items


def _upsert_idempotent_comment(
    repo: str, pr_number: int, token: str, body_markdown: str
) -> None:
    comments_url = (
        f"https://api.github.com/repos/{repo}/issues/{pr_number}/comments?per_page={PER_PAGE}"
    )
    existing = _github_api_paginate(comments_url, token)
    target_comment_id = None
    for comment in existing:
        if IDEMPOTENT_COMMENT_MARKER in str(comment.get("body", "")):
            target_comment_id = comment.get("id")
            break
    if target_comment_id is not None:
        patch_url = f"https://api.github.com/repos/{repo}/issues/comments/{target_comment_id}"
        _github_api_request(patch_url, token, method="PATCH", payload={"body": body_markdown})
    else:
        post_url = f"https://api.github.com/repos/{repo}/issues/{pr_number}/comments"
        _github_api_request(post_url, token, method="POST", payload={"body": body_markdown})


def _fetch_governed_ratchet_context(
    repo: str, token: str, ref: str
) -> dict[str, Any] | None:
    """Load `.governance/session-ratchet.yaml` at `ref`, or None when absent."""
    url = (
        f"https://api.github.com/repos/{repo}/contents/"
        f"{quote(_GOVERNED_RATCHET_PATH)}?ref={ref}"
    )
    try:
        raw = _github_api_get_text(url, token, "application/vnd.github.raw")
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return None
        raise GitHubContextError(f"session_ratchet_fetch_failed:HTTP_{exc.code}") from exc
    parsed = _parse_session_ratchet_yaml(raw)
    return _ratchet_context_dict(parsed)


def _load_ratchet_context_from_github(
    repo: str,
    token: str,
    *,
    base_sha: str,
    head_sha: str,
    changed_files: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Build ratchet context strictly from protected base_sha sources (P1-1 / P1-3).

    Precedence: `.governance/session-ratchet.yaml` strictly at the protected
    `base_sha` (never from untrusted PR `head_sha`), else existing governed
    `session-evidence.md` files at `base_sha`. If neither exists on `base_sha`,
    fail closed instead of trusting PR `head_sha` self-attestation.
    """
    if not isinstance(base_sha, str) or not _SHA40_RE.match(base_sha.strip()):
        raise GitHubContextError("invalid_or_missing_base_sha")
    clean_base = base_sha.strip()
    governed = _fetch_governed_ratchet_context(repo, token, clean_base)
    if governed is not None:
        return governed

    producer_sessions: list[str] = []
    for entry in changed_files:
        filename = str(entry.get("filename") or "")
        if not filename.endswith("/session-evidence.md"):
            continue
        if not _is_aid_session_evidence_path(filename):
            continue
        contents_url = (
            f"https://api.github.com/repos/{repo}/contents/"
            f"{quote(filename)}?ref={clean_base}"
        )
        try:
            evidence = _github_api_get_text(
                contents_url, token, "application/vnd.github.raw"
            )
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                continue
            raise GitHubContextError(
                f"session_evidence_fetch_failed:{filename}:HTTP_{exc.code}"
            ) from exc
        for session in _EVIDENCE_SESSION_RE.findall(evidence):
            cleaned = session.strip()
            if cleaned and cleaned.lower() not in {s.lower() for s in producer_sessions}:
                producer_sessions.append(cleaned)

    if not producer_sessions:
        raise GitHubContextError("missing_governed_session_ratchet_on_base")

    return {
        "worker_session_id": producer_sessions[0] if producer_sessions else None,
        "author_session_id": (
            producer_sessions[1] if len(producer_sessions) > 1 else None
        ),
        "committer_session_id": (
            producer_sessions[2] if len(producer_sessions) > 2 else None
        ),
        "worker_login": None,
        "committer_login": None,
        "retired_session_ids": [],
        "allowed_roles_by_owner": {},
    }


def _enrich_comments_minimized_via_graphql(
    comments: Sequence[Mapping[str, Any]],
    token: str,
) -> list[dict[str, Any]]:
    """Populate `is_minimized` / `isMinimized` on REST comments via GitHub GraphQL.

    Fail-closed: raises GitHubContextError if a comment lacks a GraphQL `node_id`
    or if the GraphQL lookup fails or omits any requested comment node.
    """
    enriched: list[dict[str, Any]] = [dict(c) for c in comments]
    pending_indices: list[tuple[int, str]] = []
    for idx, comment in enumerate(enriched):
        if "is_minimized" in comment or "isMinimized" in comment:
            continue
        node_id = comment.get("node_id")
        if not isinstance(node_id, str) or not node_id.strip():
            raise GitHubContextError("comment_missing_node_id_for_minimized_check")
        pending_indices.append((idx, node_id.strip()))

    if not pending_indices:
        return enriched

    query = (
        "query($ids: [ID!]!) { "
        "nodes(ids: $ids) { ... on IssueComment { id isMinimized } } "
        "}"
    )
    minimized_by_id: dict[str, bool] = {}
    batch_size = 100
    for offset in range(0, len(pending_indices), batch_size):
        batch_ids = [nid for _, nid in pending_indices[offset : offset + batch_size]]
        resp = _github_api_request(
            "https://api.github.com/graphql",
            token,
            method="POST",
            payload={"query": query, "variables": {"ids": batch_ids}},
        )
        if not isinstance(resp, Mapping) or resp.get("errors"):
            raise GitHubContextError("graphql_comment_minimized_lookup_failed")
        nodes = (resp.get("data") or {}).get("nodes")
        if not isinstance(nodes, list):
            raise GitHubContextError("graphql_comment_minimized_invalid_response")
        for node in nodes:
            if isinstance(node, Mapping) and isinstance(node.get("id"), str):
                is_min = node.get("isMinimized")
                if isinstance(is_min, bool):
                    minimized_by_id[node["id"]] = is_min

    for idx, node_id in pending_indices:
        if node_id not in minimized_by_id:
            raise GitHubContextError(f"graphql_comment_minimized_missing_node:{node_id}")
        enriched[idx]["is_minimized"] = minimized_by_id[node_id]
    return enriched


def _load_context_from_github(repo: str, pr_number: int, token: str) -> dict[str, Any]:
    base = f"https://api.github.com/repos/{repo}/pulls/{pr_number}"
    pr_data = _github_api_request(base, token)
    pr_labels = [
        lbl["name"]
        for lbl in (pr_data.get("labels") or [])
        if isinstance(lbl, Mapping) and "name" in lbl
    ]
    if "fast-track" not in pr_labels:
        base_obj = pr_data.get("base") or {}
        head_obj = pr_data.get("head") or {}
        return {
            "repo": repo,
            "pr_number": pr_number,
            "base_branch": str(base_obj.get("ref") or "").strip(),
            "base_sha": str(base_obj.get("sha") or "").strip(),
            "head_sha": str(head_obj.get("sha") or "").strip(),
            "head_commit_timestamp": "",
            "pr_author": (pr_data.get("user") or {}).get("login") or "",
            "pr_labels": pr_labels,
            "fast_track_opted_in": False,
            "fast_track_skipped": True,
            "changed_files": [],
            "reviews": [],
            "comments": [],
            "diff_text": "",
            "ratchet_context": {},
        }
    files_data = _github_api_paginate(
        f"{base}/files?per_page={PER_PAGE}", token, max_items=PR_FILES_MAX
    )
    reviews_data = _github_api_paginate(f"{base}/reviews?per_page={PER_PAGE}", token)
    comments_data = _github_api_paginate(
        f"https://api.github.com/repos/{repo}/issues/{pr_number}/comments"
        f"?per_page={PER_PAGE}",
        token,
    )
    if comments_data:
        comments_data = _enrich_comments_minimized_via_graphql(comments_data, token)

    declared_files = pr_data.get("changed_files")
    if isinstance(declared_files, int) and declared_files > PR_FILES_MAX:
        # GitHub truncates a PR's `files` listing at 3000 entries: refuse to
        # treat a capped collection as a complete Owner set.
        raise GitHubContextError(
            f"changed_files_exceed_github_pr_files_cap:{PR_FILES_MAX}"
        )
    if isinstance(declared_files, int) and declared_files != len(files_data):
        # Pagination truncation must never look complete.
        raise GitHubContextError(
            "changed_files_count_mismatch:"
            f"declared={declared_files}:loaded={len(files_data)}"
        )

    base_obj = pr_data.get("base") or {}
    base_sha = str(base_obj.get("sha") or "").strip()
    base_branch = str(base_obj.get("ref") or "").strip()
    if not _SHA40_RE.match(base_sha):
        raise GitHubContextError("invalid_or_missing_base_sha")
    if not base_branch:
        raise GitHubContextError("missing_base_branch")

    head_sha = pr_data["head"]["sha"]
    commit_data = _github_api_request(
        f"https://api.github.com/repos/{repo}/commits/{head_sha}", token
    )
    head_commit_ts = commit_data["commit"]["committer"]["date"]
    diff_text = _github_api_get_text(base, token, "application/vnd.github.v3.diff")

    nested_changed_files = [
        {
            "filename": f["filename"],
            "previous_filename": f.get("previous_filename"),
            "status": f.get("status"),
        }
        for f in files_data
    ]

    commit_author = commit_data.get("author") or {}
    commit_committer = commit_data.get("committer") or {}
    pr_author = (pr_data.get("user") or {}).get("login") or ""

    ratchet_context = _load_ratchet_context_from_github(
        repo,
        token,
        base_sha=base_sha,
        head_sha=head_sha,
        changed_files=nested_changed_files,
    )
    ratchet_context["worker_login"] = (
        commit_author.get("login") if isinstance(commit_author, Mapping) else None
    )
    ratchet_context["committer_login"] = (
        commit_committer.get("login") if isinstance(commit_committer, Mapping) else None
    )

    return {
        "repo": repo,
        "pr_number": pr_number,
        "base_branch": base_branch,
        "base_sha": base_sha,
        "head_sha": head_sha,
        "head_commit_timestamp": head_commit_ts,
        "pr_author": pr_author,
        "pr_labels": [lbl["name"] for lbl in pr_data.get("labels", []) if "name" in lbl],
        "changed_files": nested_changed_files,
        "reviews": reviews_data,
        "comments": comments_data,
        "diff_text": diff_text,
        "ratchet_context": ratchet_context,
    }



def _emit_fallback_verdict(
    *,
    repo: str,
    pr_number: int,
    failures: Sequence[str],
    output_json: str | None = None,
    output_markdown: str | None = None,
) -> None:
    fallback = {
        "schema_version": VERDICT_SCHEMA_VERSION,
        "fast_track_status": STATUS_FALLBACK,
        "eligible": False,
        "fast_track_eligible": False,
        "repo": repo,
        "pr_number": pr_number,
        "base_branch": "",
        "base_sha": "",
        "failures": list(failures),
    }
    fallback_json = json.dumps(fallback, indent=2, sort_keys=True)
    if output_json:
        with open(output_json, "w", encoding="utf-8") as fh:
            fh.write(fallback_json + "\n")
    if output_markdown:
        with open(output_markdown, "w", encoding="utf-8") as fh:
            fh.write(render_status_markdown(fallback))
    print(fallback_json)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="AIMBA Fast-Track Full Owner ACK Validator CLI"
    )
    parser.add_argument("--input-json", help="Path to local JSON payload for offline evaluation.")
    parser.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", ""))
    parser.add_argument("--pr-number", type=int, default=0)
    parser.add_argument("--ack-ttl-hours", type=int, default=ACK_TTL_HOURS)
    parser.add_argument("--output-json", help="Write fast_track_ack_verdict.v1 JSON to path.")
    parser.add_argument("--output-markdown", help="Write idempotent status Markdown to path.")
    parser.add_argument(
        "--post-comment",
        action="store_true",
        help="Create or update the idempotent status comment on the GitHub PR.",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Exit non-zero when an opted-in fast-track PR is not ELIGIBLE.",
    )
    args = parser.parse_args(argv)

    token = os.environ.get("GITHUB_TOKEN", "")
    context_error: str | None = None
    force_nonzero = False
    pr_num = args.pr_number
    if args.input_json:
        with open(args.input_json, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    else:
        if not pr_num and os.environ.get("GITHUB_EVENT_PATH"):
            with open(os.environ["GITHUB_EVENT_PATH"], "r", encoding="utf-8") as fh:
                ev = json.load(fh)
            pr_obj = ev.get("pull_request") or ev.get("issue") or {}
            pr_num = int(pr_obj.get("number") or 0)
        if not args.repo or not pr_num or not token:
            _emit_fallback_verdict(
                repo=args.repo,
                pr_number=pr_num,
                failures=["missing_github_context_or_input_json"],
                output_json=args.output_json,
                output_markdown=args.output_markdown,
            )
            return 1 if args.strict else 0
        try:
            data = _load_context_from_github(args.repo, pr_num, token)
        except GitHubContextError as exc:
            context_error = f"github_context_error:{exc}"
            force_nonzero = True
            data = {}
        except urllib.error.HTTPError as exc:
            context_error = f"github_http_error:HTTP_{exc.code}"
            force_nonzero = True
            data = {}
        except urllib.error.URLError as exc:
            context_error = f"github_url_error:{exc.reason}"
            force_nonzero = True
            data = {}
        except (TimeoutError, OSError, http.client.HTTPException) as exc:
            context_error = f"github_transport_error:{type(exc).__name__}:{exc}"
            force_nonzero = True
            data = {}

    if context_error is not None:
        _emit_fallback_verdict(
            repo=args.repo,
            pr_number=pr_num,
            failures=[context_error],
            output_json=args.output_json,
            output_markdown=args.output_markdown,
        )
        return 1 if (force_nonzero or args.strict) else 0

    pr_labels = data.get("pr_labels") or []
    is_fast_track_pr = "fast-track" in pr_labels or bool(data.get("fast_track_opted_in", False))
    env_ack_run_id = str(os.environ.get("GITHUB_RUN_ID") or "").strip()
    raw_ack_run_id = data.get("ack_run_id") or (env_ack_run_id if env_ack_run_id.isdigit() and int(env_ack_run_id) > 0 else None)

    if data.get("fast_track_skipped") is True and not is_fast_track_pr:
        verdict = {
            "schema_version": VERDICT_SCHEMA_VERSION,
            "fast_track_status": STATUS_FALLBACK,
            "eligible": False,
            "fast_track_eligible": False,
            "repo": str(data.get("repo") or args.repo or ""),
            "pr_number": int(data.get("pr_number") or pr_num),
            "base_branch": str(data.get("base_branch") or ""),
            "base_sha": str(data.get("base_sha") or "").lower(),
            "head_sha": str(data.get("head_sha") or ""),
            "bound_head_sha": str(data.get("head_sha") or ""),
            "ack_run_id": str(raw_ack_run_id) if raw_ack_run_id is not None else None,
            "required_owners": [],
            "approved_owners": [],
            "missing_owners": [],
            "vetoed_by_changes_requested": [],
            "semantic_patch_hash": None,
            "ack_ttl_hours": args.ack_ttl_hours,
            "evaluated_at": datetime.now(timezone.utc).isoformat(),
            "acks": [],
            "approved_records": {},
            "failures": ["fast_track_label_absent"],
        }
        verdict_json = json.dumps(verdict, indent=2, sort_keys=True)
        if args.output_json:
            with open(args.output_json, "w", encoding="utf-8") as fh:
                fh.write(verdict_json + "\n")
        if args.output_markdown:
            with open(args.output_markdown, "w", encoding="utf-8") as fh:
                fh.write(render_status_markdown(verdict))
        print(verdict_json)
        return 0

    try:
        resolution = resolve_owners_for_changes(
            changed_files=data.get("changed_files") or [],
            pr_labels=pr_labels,
        )
        required_owners: Sequence[str] = resolution.required_owners
        path_failures: list[str] = []
    except PathResolutionError as exc:
        required_owners = ()
        path_failures = [f"path_resolution_error:{exc}"]

    ratchet_raw = data.get("ratchet_context") or {}
    allowed_roles_raw = ratchet_raw.get("allowed_roles_by_owner") or {}
    allowed_roles_by_owner: dict[str, frozenset[str]] = {}
    if isinstance(allowed_roles_raw, Mapping):
        for owner_key, roles in allowed_roles_raw.items():
            if isinstance(roles, str):
                roles = [roles]
            if isinstance(roles, Sequence):
                allowed_roles_by_owner[str(owner_key)] = frozenset(
                    str(role) for role in roles
                )
    ratchet_ctx = SessionIdentityRatchetContext(
        worker_session_id=ratchet_raw.get("worker_session_id"),
        author_session_id=ratchet_raw.get("author_session_id"),
        committer_session_id=ratchet_raw.get("committer_session_id"),
        worker_login=ratchet_raw.get("worker_login"),
        committer_login=ratchet_raw.get("committer_login"),
        retired_session_ids=frozenset(ratchet_raw.get("retired_session_ids") or ()),
        allowed_roles_by_owner=allowed_roles_by_owner,
    )

    verdict = validate_owner_acks(
        repo=data["repo"],
        pr_number=int(data["pr_number"]),
        base_branch=str(data.get("base_branch") or ""),
        base_sha=str(data.get("base_sha") or ""),
        head_sha=data["head_sha"],
        head_commit_timestamp=data["head_commit_timestamp"],
        pr_author=data["pr_author"],
        required_owners=required_owners,
        reviews=data.get("reviews") or (),
        comments=data.get("comments") or (),
        ratchet_context=ratchet_ctx,
        ack_ttl_hours=args.ack_ttl_hours,
        diff_text=data.get("diff_text"),
        ack_run_id=raw_ack_run_id,
    )
    if path_failures:
        verdict["failures"] = sorted(set(verdict["failures"]) | set(path_failures))
        verdict["eligible"] = False
        verdict["fast_track_eligible"] = False
        verdict["fast_track_status"] = STATUS_FALLBACK

    markdown = render_status_markdown(verdict)
    verdict_json = json.dumps(verdict, indent=2, sort_keys=True)

    if args.output_json:
        with open(args.output_json, "w", encoding="utf-8") as fh:
            fh.write(verdict_json + "\n")
    if args.output_markdown:
        with open(args.output_markdown, "w", encoding="utf-8") as fh:
            fh.write(markdown)
    if args.post_comment and token and data.get("repo") and data.get("pr_number"):
        _upsert_idempotent_comment(data["repo"], int(data["pr_number"]), token, markdown)

    print(verdict_json)
    if args.strict and is_fast_track_pr and not verdict["eligible"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
