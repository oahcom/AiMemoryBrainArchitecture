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
import urllib.request
import uuid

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


def _extract_ack_payloads(body: str) -> list[dict[str, Any]]:
    """Extract JSON dicts from <!-- AIMBA_OWNER_ACK {...} --> blocks."""
    if not isinstance(body, str) or not body:
        return []
    payloads: list[dict[str, Any]] = []
    for match in _ACK_BLOCK_RE.finditer(body):
        raw_json = match.group(1)
        try:
            parsed = json.loads(raw_json)
        except json.JSONDecodeError:
            continue
        if isinstance(parsed, dict):
            payloads.append(parsed)
    return payloads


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
        for payload in _extract_ack_payloads(body):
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
        for payload in _extract_ack_payloads(body):
            candidates.append(
                ("comment", login_norm, str(created) if created else None, payload)
            )

    shared_logins = ctx.shared_or_producer_logins(pr_author)
    forbidden_sids = ctx.forbidden_session_ids()
    ttl_delta = timedelta(hours=ack_ttl_hours)

    approved_by_owner: dict[str, dict[str, Any]] = {}
    used_owner_session_ids: dict[str, str] = {}

    for source_kind, author_login_norm, fallback_ts, payload in candidates:
        owner = _normalize_owner_id(payload.get("owner"))
        if not owner or owner not in norm_required:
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


def _upsert_idempotent_comment(
    repo: str, pr_number: int, token: str, body_markdown: str
) -> None:
    comments_url = f"https://api.github.com/repos/{repo}/issues/{pr_number}/comments?per_page=100"
    existing = _github_api_request(comments_url, token) or []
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


def _load_context_from_github(repo: str, pr_number: int, token: str) -> dict[str, Any]:
    base = f"https://api.github.com/repos/{repo}/pulls/{pr_number}"
    pr_data = _github_api_request(base, token)
    files_data = _github_api_request(f"{base}/files?per_page=100", token) or []
    reviews_data = _github_api_request(f"{base}/reviews?per_page=100", token) or []
    comments_data = (
        _github_api_request(
            f"https://api.github.com/repos/{repo}/issues/{pr_number}/comments?per_page=100",
            token,
        )
        or []
    )
    head_sha = pr_data["head"]["sha"]
    commit_data = _github_api_request(
        f"https://api.github.com/repos/{repo}/commits/{head_sha}", token
    )
    head_commit_ts = commit_data["commit"]["committer"]["date"]
    diff_text = _github_api_get_text(base, token, "application/vnd.github.v3.diff")

    return {
        "repo": repo,
        "pr_number": pr_number,
        "head_sha": head_sha,
        "head_commit_timestamp": head_commit_ts,
        "pr_author": pr_data["user"]["login"],
        "pr_labels": [lbl["name"] for lbl in pr_data.get("labels", []) if "name" in lbl],
        "changed_files": [
            {
                "filename": f["filename"],
                "previous_filename": f.get("previous_filename"),
                "status": f.get("status"),
            }
            for f in files_data
        ],
        "reviews": reviews_data,
        "comments": comments_data,
        "diff_text": diff_text,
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
        data = _load_context_from_github(args.repo, pr_num, token)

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
    ratchet_ctx = SessionIdentityRatchetContext(
        worker_session_id=ratchet_raw.get("worker_session_id"),
        author_session_id=ratchet_raw.get("author_session_id"),
        committer_session_id=ratchet_raw.get("committer_session_id"),
        worker_login=ratchet_raw.get("worker_login"),
        committer_login=ratchet_raw.get("committer_login"),
        retired_session_ids=frozenset(ratchet_raw.get("retired_session_ids") or ()),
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
