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
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
import re
import sys
from typing import Any, Mapping, Sequence
from urllib.parse import quote
import urllib.error
import urllib.request
import uuid

try:  # Optional: governed ratchet YAML is parsed strictly if PyYAML is present.
    import yaml as _yaml
except ImportError:  # pragma: no cover - exercised only on stdlib-only runners.
    _yaml = None

from scripts.ci.fast_track.path_owner_resolver import (
    PathResolutionError,
    resolve_owners_for_changes,
)

ACK_TTL_HOURS: int = 168
VERDICT_SCHEMA_VERSION = "fast_track_ack_verdict.v1"
STATUS_ELIGIBLE = "ELIGIBLE"
STATUS_FALLBACK = "FALLBACK_TO_TRAIN_STRICT_REVIEW"
IDEMPOTENT_COMMENT_MARKER = "<!-- AIMBA_FAST_TRACK_STATUS_COMMENT -->"

_SHA40_RE = re.compile(r"^[0-9a-f]{40}$")
_ACK_BLOCK_RE = re.compile(
    r"<!--\s*AIMBA_OWNER_ACK\s+(\{.*?\})\s*-->",
    re.DOTALL,
)
_OWNER_NORM_RE = re.compile(r"^(?:owner:)?([A-I])$")
_HUNK_HEADER_RE = re.compile(r"^@@ -\d+(?:,\d+)? \+\d+(?:,\d+)? @@(.*)$")
_FORBIDDEN_OWNER_ROLES: frozenset[str] = frozenset({"worker", "author", "committer"})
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


class GitHubContextError(RuntimeError):
    """Fail-closed error raised when GitHub context cannot be trusted in full."""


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


@dataclass(frozen=True)
class SessionIdentityRatchetContext:
    """Identity ratchet context enforcing L-02 session & role isolation."""

    worker_session_id: str | None = None
    author_session_id: str | None = None
    committer_session_id: str | None = None
    worker_login: str | None = None
    committer_login: str | None = None
    retired_session_ids: frozenset[str] = field(default_factory=frozenset)
    allowed_roles_by_owner: Mapping[str, frozenset[str]] = field(default_factory=dict)
    default_allowed_roles: frozenset[str] = field(
        default_factory=lambda: frozenset({"owner", "architect"})
    )

    def has_producer_session_ids(self) -> bool:
        return any(
            isinstance(sid, str) and bool(sid.strip())
            for sid in (
                self.worker_session_id,
                self.author_session_id,
                self.committer_session_id,
            )
        )

    def forbidden_session_ids(self) -> set[str]:
        ids: set[str] = {s.strip().lower() for s in self.retired_session_ids if s and s.strip()}
        for sid in (
            self.worker_session_id,
            self.author_session_id,
            self.committer_session_id,
        ):
            if sid and sid.strip():
                ids.add(sid.strip().lower())
        return ids

    def shared_or_producer_logins(self, pr_author: str) -> set[str]:
        logins: set[str] = set()
        for login in (pr_author, self.worker_login, self.committer_login):
            if login and login.strip():
                logins.add(login.strip().lower())
        return logins

    def is_role_allowed(self, owner: str, role: str) -> bool:
        norm_role = role.strip().lower()
        if not norm_role or norm_role in _FORBIDDEN_OWNER_ROLES:
            return False
        if owner in self.allowed_roles_by_owner:
            allowed = {
                r.strip().lower()
                for r in self.allowed_roles_by_owner[owner]
                if r.strip().lower() not in _FORBIDDEN_OWNER_ROLES
            }
        else:
            allowed = {r.strip().lower() for r in self.default_allowed_roles}
            allowed.add(f"owner:{owner.lower()}")
        return norm_role in allowed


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
    """Determine each reviewer's latest non-dismissed review ordered by submitted_at."""
    latest: dict[str, tuple[datetime, int, Mapping[str, Any]]] = {}
    for idx, review in enumerate(reviews):
        state = str(review.get("state", "")).strip().upper()
        if state == "DISMISSED":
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
    ratchet_context: SessionIdentityRatchetContext | None = None,
    ack_ttl_hours: int = ACK_TTL_HOURS,
    now: datetime | None = None,
    diff_text: str | None = None,
    pr_body: str | None = None,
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
        if bool(comment.get("is_minimized", False)):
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

    return {
        "schema_version": VERDICT_SCHEMA_VERSION,
        "fast_track_status": STATUS_ELIGIBLE if eligible else STATUS_FALLBACK,
        "eligible": eligible,
        "fast_track_eligible": eligible,
        "repo": repo,
        "pr_number": pr_number,
        "head_sha": head_sha,
        "bound_head_sha": head_sha,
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


def render_status_markdown(verdict: Mapping[str, Any]) -> str:
    """Render idempotent PR status summary Markdown from a verdict dict."""
    status = verdict.get("fast_track_status", STATUS_FALLBACK)
    missing = verdict.get("missing_owners") or []
    missing_str = ", ".join(missing) if missing else "NONE"
    bound_sha = verdict.get("bound_head_sha", "")
    required_str = ", ".join(verdict.get("required_owners") or []) or "NONE"
    approved_str = ", ".join(verdict.get("approved_owners") or []) or "NONE"
    failures = verdict.get("failures") or []

    lines = [
        IDEMPOTENT_COMMENT_MARKER,
        "### AIMBA Fast-Track Owner ACK Status",
        "",
        f"- `FAST_TRACK_STATUS: {status}`",
        f"- `MISSING_OWNERS: {missing_str}`",
        f"- `BOUND_HEAD_SHA: {bound_sha}`",
        f"- `REQUIRED_OWNERS: {required_str}`",
        f"- `APPROVED_OWNERS: {approved_str}`",
    ]
    if verdict.get("semantic_patch_hash"):
        lines.append(f"- `SEMANTIC_PATCH_HASH: {verdict['semantic_patch_hash']}`")
    if failures:
        lines.append(f"- `DIAGNOSTICS: {', '.join(failures)}`")
    return "\n".join(lines) + "\n"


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


def _parse_session_ratchet_yaml(text: str) -> dict[str, Any]:
    """Parse the governed session-ratchet YAML into a plain mapping.

    PyYAML is used when available; otherwise only the documented subset is
    accepted (`key: scalar`, inline `[a, b]` lists and one nested mapping level).
    Anything outside that subset raises GitHubContextError (fail-closed).
    """
    if _yaml is not None:
        try:
            parsed = _yaml.safe_load(text) or {}
        except Exception as exc:  # noqa: BLE001 - surfaced as a diagnostic.
            raise GitHubContextError(
                f"unparsable_session_ratchet_yaml:{type(exc).__name__}"
            ) from exc
        if not isinstance(parsed, dict):
            raise GitHubContextError("session_ratchet_yaml_not_a_mapping")
        return parsed

    data: dict[str, Any] = {}
    nested: dict[str, Any] | None = None
    for raw_line in text.replace("\r\n", "\n").split("\n"):
        line = raw_line.split("#", 1)[0].rstrip()
        if not line.strip():
            continue
        indent = len(line) - len(line.lstrip(" "))
        key, sep, value = line.strip().partition(":")
        if not sep or not key.strip():
            raise GitHubContextError(
                f"unsupported_session_ratchet_yaml_line:{line.strip()!r}"
            )
        key = key.strip()
        value = value.strip()
        if indent == 0:
            nested = None
            if value:
                data[key] = _yaml_scalar(value)
            else:
                nested = {}
                data[key] = nested
        elif nested is not None:
            nested[key] = _yaml_scalar(value)
        else:
            raise GitHubContextError(
                f"unsupported_session_ratchet_yaml_line:{line.strip()!r}"
            )
    return data


def _yaml_scalar(value: str) -> Any:
    raw = value.strip()
    if raw.startswith("[") and raw.endswith("]"):
        inner = raw[1:-1].strip()
        return [_yaml_scalar(part) for part in inner.split(",")] if inner else []
    if raw in ("", "null", "Null", "NULL", "~"):
        return None
    if len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in "\"'":
        return raw[1:-1]
    return raw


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


def _ratchet_context_dict(raw: Mapping[str, Any]) -> dict[str, Any]:
    """Normalize a governed ratchet mapping into SessionIdentityRatchetContext kwargs."""
    allowed_raw = raw.get("allowed_roles_by_owner") or {}
    if not isinstance(allowed_raw, Mapping):
        raise GitHubContextError("allowed_roles_by_owner_not_a_mapping")
    allowed_roles_by_owner: dict[str, list[str]] = {}
    for owner, roles in allowed_raw.items():
        if isinstance(roles, str):
            roles = [roles]
        if not isinstance(roles, Sequence):
            raise GitHubContextError("allowed_roles_by_owner_entry_not_a_list")
        allowed_roles_by_owner[str(owner)] = [str(role) for role in roles]

    def _sessions(key: str) -> list[str]:
        value = raw.get(key)
        if value is None:
            return []
        if isinstance(value, str):
            value = [value]
        if not isinstance(value, Sequence):
            raise GitHubContextError(f"{key}_not_a_list")
        return [str(item).strip() for item in value if str(item).strip()]

    return {
        "worker_session_id": _first(raw.get("worker_session_id")),
        "author_session_id": _first(raw.get("author_session_id")),
        "committer_session_id": _first(raw.get("committer_session_id")),
        "worker_login": _first(raw.get("worker_login")),
        "committer_login": _first(raw.get("committer_login")),
        "retired_session_ids": _sessions("retired_session_ids"),
        "allowed_roles_by_owner": allowed_roles_by_owner,
    }


def _first(value: Any) -> str | None:
    if isinstance(value, str) and value.strip():
        return value.strip()
    return None


def _load_ratchet_context_from_github(
    repo: str,
    token: str,
    *,
    head_sha: str,
    changed_files: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Build ratchet context from governed sources, never from PR free text (P1-3).

    Precedence: `.governance/session-ratchet.yaml` at `head_sha` when it exists,
    else the `session-evidence.md` files this PR touches (`implementing_ai_session`
    lines). `allowed_roles_by_owner` only ever comes from the governed YAML; the
    evidence fallback keeps the validator's documented default role set.
    """
    governed = _fetch_governed_ratchet_context(repo, token, head_sha)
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
            f"{quote(filename)}?ref={head_sha}"
        )
        try:
            evidence = _github_api_get_text(
                contents_url, token, "application/vnd.github.raw"
            )
        except urllib.error.HTTPError as exc:
            raise GitHubContextError(
                f"session_evidence_fetch_failed:{filename}:HTTP_{exc.code}"
            ) from exc
        for session in _EVIDENCE_SESSION_RE.findall(evidence):
            cleaned = session.strip()
            if cleaned and cleaned.lower() not in {s.lower() for s in producer_sessions}:
                producer_sessions.append(cleaned)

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


def _is_aid_session_evidence_path(filename: str) -> bool:
    """Accept only work-item evidence paths (`AID-*` or work-items/<AID-*>/...)."""
    parts = filename.split("/")
    if len(parts) < 2 or parts[-1] != "session-evidence.md":
        return False
    if any(part in ("", ".", "..") for part in parts):
        return False
    for index, part in enumerate(parts[:-1]):
        if part.startswith("AID-"):
            return True
        if part == "work-items" and index + 1 < len(parts):
            return parts[index + 1].startswith("AID-")
    return False


def _load_context_from_github(repo: str, pr_number: int, token: str) -> dict[str, Any]:
    base = f"https://api.github.com/repos/{repo}/pulls/{pr_number}"
    pr_data = _github_api_request(base, token)
    files_data = _github_api_paginate(
        f"{base}/files?per_page={PER_PAGE}", token, max_items=PR_FILES_MAX
    )
    reviews_data = _github_api_paginate(f"{base}/reviews?per_page={PER_PAGE}", token)
    comments_data = _github_api_paginate(
        f"https://api.github.com/repos/{repo}/issues/{pr_number}/comments"
        f"?per_page={PER_PAGE}",
        token,
    )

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
    if args.input_json:
        with open(args.input_json, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    else:
        pr_num = args.pr_number
        if not pr_num and os.environ.get("GITHUB_EVENT_PATH"):
            with open(os.environ["GITHUB_EVENT_PATH"], "r", encoding="utf-8") as fh:
                ev = json.load(fh)
            pr_obj = ev.get("pull_request") or ev.get("issue") or {}
            pr_num = int(pr_obj.get("number") or 0)
        if not args.repo or not pr_num or not token:
            print(
                json.dumps(
                    {
                        "schema_version": VERDICT_SCHEMA_VERSION,
                        "fast_track_status": STATUS_FALLBACK,
                        "eligible": False,
                        "failures": ["missing_github_context_or_input_json"],
                    }
                )
            )
            return 0
        try:
            data = _load_context_from_github(args.repo, pr_num, token)
        except GitHubContextError as exc:
            context_error = f"github_context_error:{exc}"
            data = {}

    if context_error is not None:
        fallback = {
            "schema_version": VERDICT_SCHEMA_VERSION,
            "fast_track_status": STATUS_FALLBACK,
            "eligible": False,
            "fast_track_eligible": False,
            "repo": args.repo,
            "pr_number": args.pr_number,
            "failures": [context_error],
        }
        fallback_json = json.dumps(fallback, indent=2, sort_keys=True)
        if args.output_json:
            with open(args.output_json, "w", encoding="utf-8") as fh:
                fh.write(fallback_json + "\n")
        if args.output_markdown:
            with open(args.output_markdown, "w", encoding="utf-8") as fh:
                fh.write(render_status_markdown(fallback))
        print(fallback_json)
        return 1 if args.strict else 0

    pr_labels = data.get("pr_labels") or []
    is_fast_track_pr = "fast-track" in pr_labels or bool(data.get("fast_track_opted_in", False))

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
        head_sha=data["head_sha"],
        head_commit_timestamp=data["head_commit_timestamp"],
        pr_author=data["pr_author"],
        required_owners=required_owners,
        reviews=data.get("reviews") or (),
        comments=data.get("comments") or (),
        ratchet_context=ratchet_ctx,
        ack_ttl_hours=args.ack_ttl_hours,
        diff_text=data.get("diff_text"),
    )
    if path_failures:
        verdict["failures"] = sorted(set(verdict["failures"]) | set(path_failures))
        verdict["eligible"] = False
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
