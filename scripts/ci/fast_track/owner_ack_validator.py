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
import base64
from datetime import datetime, timedelta, timezone
import hashlib
import http.client
import json
import os
import re
import subprocess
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

from scripts.ci.fast_track.owner_ack_core import (
    ACK_CLOCK_SKEW,
    ACK_TTL_HOURS,
    VERDICT_SCHEMA_VERSION,
    _ACK_BLOCK_RE,
    _DECISION_REVIEW_STATES,
    _HUNK_HEADER_RE,
    _KNOWN_ACK_KEYS,
    _OWNER_NORM_RE,
    _SHA40_RE,
    _active_reviews_by_reviewer,
    _extract_ack_payloads,
    _is_valid_uuid,
    _normalize_owner_id,
    compute_semantic_patch_hash,
    detect_semantic_diff_drift,
    parse_iso_timestamp,
    validate_owner_acks,
)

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


_RELEASE_OWNERS_PATH = "scripts/ci/config/release-owners.json"


def _fetch_trusted_logins_from_release_owners(
    repo: str, token: str, ref: str
) -> dict[str, list[str]]:
    """Load per-owner trusted GitHub logins strictly from protected base ref."""
    url = (
        f"https://api.github.com/repos/{repo}/contents/"
        f"{quote(_RELEASE_OWNERS_PATH)}?ref={ref}"
    )
    try:
        raw = _github_api_get_text(url, token, "application/vnd.github.raw")
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return {}
        raise GitHubContextError(f"release_owners_fetch_failed:HTTP_{exc.code}") from exc
    try:
        parsed = json.loads(raw)
    except ValueError as exc:
        raise GitHubContextError(f"invalid_release_owners_json:{exc}") from exc
    owners_map = parsed.get("owners") if isinstance(parsed, Mapping) else None
    if not isinstance(owners_map, Mapping):
        raise GitHubContextError("invalid_release_owners_schema")
    out: dict[str, list[str]] = {}
    for owner_id, cfg in owners_map.items():
        if not isinstance(cfg, Mapping):
            continue
        raw_logins = cfg.get("trusted_logins")
        if isinstance(raw_logins, str):
            raw_logins = [raw_logins]
        if isinstance(raw_logins, Sequence):
            clean = [str(x).strip().lower() for x in raw_logins if str(x).strip()]
            if clean:
                out[str(owner_id).strip().upper()] = clean
    return out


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
    trusted_logins = _fetch_trusted_logins_from_release_owners(repo, token, clean_base)
    governed = _fetch_governed_ratchet_context(repo, token, clean_base)
    if governed is not None:
        if not governed.get("trusted_logins_by_owner") and trusted_logins:
            governed["trusted_logins_by_owner"] = trusted_logins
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
        "trusted_logins_by_owner": trusted_logins,
        "trusted_session_ids_by_owner": {},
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



def _enrich_changed_files_with_git_tree(
    repo: str,
    head_sha: str,
    files_data: Sequence[Mapping[str, Any]],
    token: str,
) -> list[dict[str, Any]]:
    """Populate Git tree mode and decoded symlink_target for PR head files (fail-closed)."""
    if not files_data:
        return []
    tree_url = (
        f"https://api.github.com/repos/{repo}/git/trees/{head_sha}?recursive=1"
    )
    tree_data = _github_api_request(tree_url, token)
    if not isinstance(tree_data, Mapping) or not isinstance(tree_data.get("tree"), list):
        raise GitHubContextError("invalid_or_missing_head_git_tree")

    tree_truncated = bool(tree_data.get("truncated"))
    tree_by_path: dict[str, Mapping[str, Any]] = {}
    for item in tree_data["tree"]:
        if isinstance(item, Mapping) and isinstance(item.get("path"), str):
            tree_by_path[item["path"]] = item

    enriched: list[dict[str, Any]] = []
    for f in files_data:
        fname = f["filename"]
        status_lower = str(f.get("status") or "").strip().lower()
        entry: dict[str, Any] = {
            "filename": fname,
            "previous_filename": f.get("previous_filename"),
            "status": f.get("status"),
            "patch": f.get("patch"),
        }
        if status_lower != "removed":
            tree_entry = tree_by_path.get(fname)
            if tree_entry is None:
                if tree_truncated:
                    raise GitHubContextError(f"truncated_head_tree_missing_path:{fname}")
                raise GitHubContextError(f"missing_head_tree_entry:{fname}")
            mode = str(tree_entry.get("mode") or "").strip()
            if mode:
                entry["mode"] = mode
            if mode == "120000":
                blob_sha = str(tree_entry.get("sha") or "").strip()
                if not blob_sha:
                    raise GitHubContextError(f"missing_symlink_blob_sha:{fname}")
                blob_data = _github_api_request(
                    f"https://api.github.com/repos/{repo}/git/blobs/{blob_sha}",
                    token,
                )
                if not isinstance(blob_data, Mapping):
                    raise GitHubContextError(f"invalid_symlink_blob_response:{fname}")
                raw_content = blob_data.get("content")
                encoding = str(blob_data.get("encoding") or "").strip().lower()
                if not isinstance(raw_content, str) or encoding != "base64":
                    raise GitHubContextError(f"invalid_symlink_blob_encoding:{fname}")
                try:
                    target = base64.b64decode(raw_content, validate=False).decode("utf-8")
                except Exception as exc:
                    raise GitHubContextError(
                        f"symlink_blob_decode_error:{fname}:{exc}"
                    ) from exc
                if not target.strip():
                    raise GitHubContextError(f"empty_symlink_blob_target:{fname}")
                entry["symlink_target"] = target
        enriched.append(entry)
    return enriched


_ZERO_CHANGE_NO_PATCH_STATUSES = frozenset(
    {"renamed", "added", "removed", "changed", "unchanged", "copied"}
)


def _is_explicit_zero_change_entry(entry: Mapping[str, Any], status: str) -> bool:
    """Return True only when GitHub explicitly reports zero line changes for a metadata-only entry."""
    if status not in _ZERO_CHANGE_NO_PATCH_STATUSES:
        return False
    changes = entry.get("changes")
    additions = entry.get("additions")
    deletions = entry.get("deletions")
    return (
        isinstance(changes, int)
        and not isinstance(changes, bool)
        and changes == 0
        and isinstance(additions, int)
        and not isinstance(additions, bool)
        and additions == 0
        and isinstance(deletions, int)
        and not isinstance(deletions, bool)
        and deletions == 0
    )


def _reconstruct_diff_from_files(files_data: Sequence[Mapping[str, Any]]) -> str:
    """Reconstruct unified diff text from GitHub PR /files pagination entries (fail-closed on missing patch)."""
    chunks: list[str] = []
    for entry in files_data:
        filename = str(entry.get("filename") or "")
        if not filename:
            raise GitHubContextError("pr_diff_file_entry_missing_filename")
        prev = str(entry.get("previous_filename") or "")
        status = str(entry.get("status") or "")
        patch = entry.get("patch")
        has_patch = isinstance(patch, str) and bool(patch.strip())
        if not has_patch and not _is_explicit_zero_change_entry(entry, status):
            raise GitHubContextError(f"pr_diff_patch_missing:{filename}")
        old_name = prev or filename
        chunks.append(f"diff --git a/{old_name} b/{filename}")
        if prev and status == "renamed":
            chunks.append(f"rename from {prev}")
            chunks.append(f"rename to {filename}")
        elif prev and status == "copied":
            chunks.append(f"copy from {prev}")
            chunks.append(f"copy to {filename}")
        if has_patch:
            old_hdr = "/dev/null" if status == "added" else f"a/{old_name}"
            new_hdr = "/dev/null" if status == "removed" else f"b/{filename}"
            chunks.append(f"--- {old_hdr}")
            chunks.append(f"+++ {new_hdr}")
            chunks.append(patch.rstrip("\n"))
    return "\n".join(chunks) + ("\n" if chunks else "")


def _load_pr_diff_text(
    base_url: str,
    token: str,
    *,
    base_sha: str,
    head_sha: str,
    files_data: Sequence[Mapping[str, Any]],
) -> str:
    """Fetch PR diff text, falling back to local git diff or /files patches on HTTP 406/413."""
    try:
        return _github_api_get_text(base_url, token, "application/vnd.github.v3.diff")
    except urllib.error.HTTPError as exc:
        if exc.code not in (406, 413):
            raise GitHubContextError(f"pr_diff_fetch_failed:HTTP_{exc.code}") from exc

    if _SHA40_RE.match(base_sha or "") and _SHA40_RE.match(head_sha or ""):
        try:
            proc = subprocess.run(
                ["git", "diff", "--no-color", f"{base_sha}...{head_sha}"],
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
        except (OSError, subprocess.SubprocessError):
            proc = None
        if proc is not None and proc.returncode == 0 and proc.stdout:
            return proc.stdout

    return _reconstruct_diff_from_files(files_data)




def _load_context_from_github(
    repo: str,
    pr_number: int,
    token: str,
    *,
    expected_base_sha: str | None = None,
) -> dict[str, Any]:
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
    if expected_base_sha is not None and expected_base_sha.strip():
        exp_sha = expected_base_sha.strip()
        if not _SHA40_RE.match(exp_sha):
            raise GitHubContextError("invalid_expected_base_sha")
        if base_sha.lower() != exp_sha.lower():
            raise GitHubContextError(
                f"base_sha_mismatch:expected={exp_sha.lower()}:actual={base_sha.lower()}"
            )

    head_sha = pr_data["head"]["sha"]
    commit_data = _github_api_request(
        f"https://api.github.com/repos/{repo}/commits/{head_sha}", token
    )
    head_commit_ts = commit_data["commit"]["committer"]["date"]
    base_sha = str((pr_data.get("base") or {}).get("sha") or "")
    diff_text = _load_pr_diff_text(
        base,
        token,
        base_sha=base_sha,
        head_sha=head_sha,
        files_data=files_data,
    )

    nested_changed_files = _enrich_changed_files_with_git_tree(
        repo, head_sha, files_data, token
    )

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
    parser.add_argument(
        "--expected-base-sha",
        default=os.environ.get("EXPECTED_BASE_SHA", ""),
        help="40-hex base commit SHA checked out by the trusted workflow (fail-closed on drift).",
    )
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
            data = _load_context_from_github(
                args.repo,
                pr_num,
                token,
                expected_base_sha=args.expected_base_sha or None,
            )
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
    def _freeze_owner_map(raw_map: Any, *, lower_values: bool) -> dict[str, frozenset[str]]:
        out: dict[str, frozenset[str]] = {}
        if isinstance(raw_map, Mapping):
            for k, vals in raw_map.items():
                if isinstance(vals, str):
                    vals = [vals]
                if isinstance(vals, Sequence):
                    out[str(k).strip().upper()] = frozenset(
                        str(v).strip().lower() if lower_values else str(v).strip()
                        for v in vals
                        if str(v).strip()
                    )
        return out

    ratchet_ctx = SessionIdentityRatchetContext(
        worker_session_id=ratchet_raw.get("worker_session_id"),
        author_session_id=ratchet_raw.get("author_session_id"),
        committer_session_id=ratchet_raw.get("committer_session_id"),
        worker_login=ratchet_raw.get("worker_login"),
        committer_login=ratchet_raw.get("committer_login"),
        retired_session_ids=frozenset(ratchet_raw.get("retired_session_ids") or ()),
        allowed_roles_by_owner=allowed_roles_by_owner,
        trusted_logins_by_owner=_freeze_owner_map(
            ratchet_raw.get("trusted_logins_by_owner"), lower_values=True
        ),
        trusted_session_ids_by_owner=_freeze_owner_map(
            ratchet_raw.get("trusted_session_ids_by_owner"), lower_values=True
        ),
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
