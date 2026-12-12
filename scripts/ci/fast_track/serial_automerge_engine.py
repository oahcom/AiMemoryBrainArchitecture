"""Controlled serial automerge engine for release/* fast-track PRs."""

from __future__ import annotations

import argparse
import base64
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
from typing import Any, Callable, Mapping, Protocol, Sequence
import urllib.error
import urllib.request

if __package__ in (None, ""):
    _REPO_ROOT = Path(__file__).resolve().parents[3]
    if str(_REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(_REPO_ROOT))

from scripts.ci.fast_track.receipt_signer import (
    FastTrackReceipt,
    RELEASE_BRANCH_RE,
    ReceiptValidationError,
    SHA40_RE,
    _validate_owner_coverage,
    build_receipt_ref,
    format_utc_timestamp,
    sign_fast_track_receipt,
    validate_hmac_secret,
    validate_receipt_signing_inputs,
)

ACK_VERDICT_SCHEMA_VERSION = "fast_track_ack_verdict.v1"

REQUIRED_CI_CHECKS: tuple[str, ...] = (
    "rust-workspace-test",
    "BMCP conformance suite (hard gate)",
    "GOV-DOC-001 structural checks",
    "Test reachability",
    "rt-gates",
    "crate-layering",
    "Session Evidence",
    "enforce-release-base",
)

BLOCKING_LABELS: frozenset[str] = frozenset(
    {
        "do-not-merge",
        "hold",
        "release-ejected",
    }
)

DEFAULT_RECEIPT_TTL_SECONDS = 86400
DEFAULT_PERSIST_MAX_ATTEMPTS = 3
MAX_API_PAGES = 20

# Mirrors .github/workflows/rust-phase1.yml scope filter verbatim (fail-closed).
RUST_SCOPE_RE = re.compile(
    r"(^crates/|^benchmarks/|^08-bmcp-protocol/|(^|/)Cargo\.(toml|lock)$|"
    r"^rust-toolchain|^\.?rustfmt\.toml$|^\.?clippy\.toml$|\.rs$|^\.cargo/|"
    r"^scripts/check_fmt|^scripts/test_check_fmt|"
    r"^\.github/workflows/rust-phase1\.yml$)"
)


class AutomergeError(RuntimeError):
    """Structured error raised when a fast-track gate or merge operation fails."""

    def __init__(self, code: str, message: str) -> None:
        self.code = code
        super().__init__(f"[{code}] {message}")


class CasShaMismatchError(AutomergeError):
    """Raised when GitHub Merge API rejects the CAS head SHA (HTTP 409/405)."""

    def __init__(self, message: str) -> None:
        super().__init__("L03_CAS_SHA_MISMATCH", message)


@dataclass(frozen=True)
class AutomergeResult:
    """Result of a completed fast-track serial automerge and receipt persistence."""

    repo: str
    pr_number: int
    base_branch: str
    head_sha: str
    merge_commit_sha: str
    expected_patch_id: str
    receipt_ref: str
    receipt_commit_sha: str
    receipt: FastTrackReceipt


class FastTrackTransport(Protocol):
    """Mockable Git/GitHub transport interface for the serial automerge engine."""

    def get_pull_request(self, repo: str, pr_number: int) -> Mapping[str, Any]:
        """Fetch PR metadata (base_branch, base_sha, head_sha, draft, mergeable, labels)."""

    def list_check_runs(self, repo: str, head_sha: str) -> Sequence[Mapping[str, Any]]:
        """Fetch CI check runs for head_sha."""

    def merge_pull_request(
        self,
        repo: str,
        pr_number: int,
        *,
        expected_head_sha: str,
        merge_method: str = "squash",
        commit_title: str | None = None,
        commit_message: str | None = None,
    ) -> Mapping[str, Any]:
        """Execute atomic CAS merge with sha=expected_head_sha and merge_method='squash'."""

    def compute_expected_patch_id(
        self,
        repo: str,
        pr_number: int,
        *,
        base_sha: str,
        head_sha: str,
    ) -> str:
        """Compute deterministic expected_patch_id for the merged PR diff."""

    def persist_receipt_ref(
        self,
        repo: str,
        *,
        ref_name: str,
        receipt_json: str,
        commit_message: str,
    ) -> str:
        """Persist signed receipt JSON to protected Git Ref and return commit SHA."""

    def verify_owner_acks(self, repo: str, pr_number: int) -> Mapping[str, Any]:
        """Independently recompute and verify Owner ACKs via the GitHub API."""


class GitHubRestTransport:
    """Production GitHub REST API v3 transport using Python stdlib urllib."""

    def __init__(
        self,
        token: str,
        *,
        api_base_url: str = "https://api.github.com",
        timeout_seconds: float = 30.0,
    ) -> None:
        if not token or not token.strip():
            raise AutomergeError("MISSING_GITHUB_TOKEN", "GitHub token must be non-empty.")
        self._token = token.strip()
        self._api_base = api_base_url.rstrip("/")
        self._timeout = timeout_seconds

    def _request(
        self,
        method: str,
        path: str,
        *,
        body: Mapping[str, Any] | None = None,
        accept: str = "application/vnd.github+json",
    ) -> tuple[int, Any]:
        url = f"{self._api_base}{path}"
        data_bytes = None
        headers = {
            "Authorization": f"Bearer {self._token}",
            "Accept": accept,
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "aimba-fast-track-automerge/1.0",
        }
        if body is not None:
            data_bytes = json.dumps(body, separators=(",", ":")).encode("utf-8")
            headers["Content-Type"] = "application/json"

        req = urllib.request.Request(url, data=data_bytes, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=self._timeout) as resp:
                raw = resp.read()
                if accept == "application/vnd.github.v3.diff":
                    return resp.status, raw.decode("utf-8", errors="replace")
                return resp.status, json.loads(raw.decode("utf-8")) if raw else {}
        except urllib.error.HTTPError as exc:
            err_body = exc.read().decode("utf-8", errors="replace")
            if exc.code in (405, 409) and path.endswith("/merge"):
                raise CasShaMismatchError(
                    f"GitHub Merge API returned HTTP {exc.code} for {path}: {err_body}"
                ) from exc
            raise AutomergeError(
                "GITHUB_API_ERROR",
                f"GitHub API {method} {path} failed with HTTP {exc.code}: {err_body}",
            ) from exc
        except urllib.error.URLError as exc:
            raise AutomergeError(
                "GITHUB_TRANSPORT_ERROR",
                f"GitHub API {method} {path} network error: {exc.reason}",
            ) from exc

    def get_pull_request(self, repo: str, pr_number: int) -> Mapping[str, Any]:
        _, data = self._request("GET", f"/repos/{repo}/pulls/{pr_number}")
        mergeable_raw = data.get("mergeable")
        if mergeable_raw is True:
            mergeable_state = "MERGEABLE"
        elif mergeable_raw is False:
            mergeable_state = "CONFLICTING"
        else:
            mergeable_state = "UNKNOWN"

        return {
            "number": data["number"],
            "base_branch": data["base"]["ref"],
            "base_sha": data["base"]["sha"],
            "head_sha": data["head"]["sha"],
            "draft": bool(data.get("draft", False)),
            "mergeable": mergeable_state,
            "labels": [lbl["name"] for lbl in data.get("labels", []) if isinstance(lbl, Mapping) and "name" in lbl],
            "state": data.get("state", ""),
        }

    def list_check_runs(self, repo: str, head_sha: str) -> Sequence[Mapping[str, Any]]:
        check_runs: list[Mapping[str, Any]] = []
        page = 1
        while True:
            if page > MAX_API_PAGES:
                raise AutomergeError(
                    "CHECK_RUNS_PAGINATION_LIMIT",
                    f"check-runs pagination exceeded {MAX_API_PAGES} pages for {head_sha}.",
                )
            _, data = self._request(
                "GET",
                f"/repos/{repo}/commits/{head_sha}/check-runs?per_page=100&page={page}",
            )
            batch = data.get("check_runs", [])
            check_runs.extend(batch)
            if len(batch) < 100:
                break
            page += 1
        return check_runs

    def list_pull_request_files(self, repo: str, pr_number: int) -> list[str]:
        paths: list[str] = []
        page = 1
        while True:
            if page > MAX_API_PAGES:
                raise AutomergeError(
                    "PR_FILES_PAGINATION_LIMIT",
                    f"PR #{pr_number} files pagination exceeded {MAX_API_PAGES} pages.",
                )
            _, batch = self._request(
                "GET",
                f"/repos/{repo}/pulls/{pr_number}/files?per_page=100&page={page}",
            )
            if not isinstance(batch, list):
                raise AutomergeError(
                    "PR_FILES_INVALID_RESPONSE",
                    f"PR #{pr_number} files endpoint did not return a list.",
                )
            for item in batch:
                if isinstance(item, Mapping):
                    filename = item.get("filename")
                    if isinstance(filename, str) and filename:
                        paths.append(filename)
                    prev = item.get("previous_filename")
                    if isinstance(prev, str) and prev:
                        paths.append(prev)
            if len(batch) < 100:
                break
            page += 1
        return paths

    def merge_pull_request(
        self,
        repo: str,
        pr_number: int,
        *,
        expected_head_sha: str,
        merge_method: str = "squash",
        commit_title: str | None = None,
        commit_message: str | None = None,
    ) -> Mapping[str, Any]:
        payload: dict[str, Any] = {
            "sha": expected_head_sha,
            "merge_method": merge_method,
        }
        if commit_title:
            payload["commit_title"] = commit_title
        if commit_message:
            payload["commit_message"] = commit_message
        _, data = self._request("PUT", f"/repos/{repo}/pulls/{pr_number}/merge", body=payload)
        return data

    def compute_expected_patch_id(
        self,
        repo: str,
        pr_number: int,
        *,
        base_sha: str,
        head_sha: str,
    ) -> str:
        _, diff_text = self._request(
            "GET",
            f"/repos/{repo}/pulls/{pr_number}",
            accept="application/vnd.github.v3.diff",
        )
        proc = subprocess.run(
            ["git", "patch-id", "--stable"],
            input=str(diff_text),
            text=True,
            capture_output=True,
            check=False,
        )
        if proc.returncode != 0:
            raise AutomergeError(
                "PATCH_ID_COMPUTE_FAILED",
                f"git patch-id --stable exited {proc.returncode}: {proc.stderr.strip()}",
            )
        for token in proc.stdout.split():
            if SHA40_RE.fullmatch(token):
                return token.lower()
        raise AutomergeError(
            "PATCH_ID_COMPUTE_FAILED",
            f"git patch-id --stable produced no 40-char hex patch id: {proc.stdout!r}",
        )

    def persist_receipt_ref(
        self,
        repo: str,
        *,
        ref_name: str,
        receipt_json: str,
        commit_message: str,
    ) -> str:
        short_ref = ref_name[len("refs/"):] if ref_name.startswith("refs/") else ref_name
        encoded = base64.b64encode(receipt_json.encode("utf-8")).decode("ascii")
        _, blob = self._request(
            "POST",
            f"/repos/{repo}/git/blobs",
            body={"content": encoded, "encoding": "base64"},
        )
        _, tree = self._request(
            "POST",
            f"/repos/{repo}/git/trees",
            body={
                "tree": [
                    {
                        "path": "receipt.json",
                        "mode": "100644",
                        "type": "blob",
                        "sha": blob["sha"],
                    }
                ]
            },
        )
        _, commit = self._request(
            "POST",
            f"/repos/{repo}/git/commits",
            body={
                "message": commit_message,
                "tree": tree["sha"],
                "parents": [],
            },
        )
        commit_sha = commit["sha"]
        try:
            _, ref_resp = self._request(
                "POST",
                f"/repos/{repo}/git/refs",
                body={
                    "ref": f"refs/{short_ref}",
                    "sha": commit_sha,
                },
            )
        except AutomergeError as exc:
            if exc.code == "GITHUB_API_ERROR" and (
                "HTTP 422" in str(exc) or "Reference already exists" in str(exc)
            ):
                return self._verify_existing_receipt_ref(
                    repo,
                    short_ref=short_ref,
                    expected_receipt_json=receipt_json,
                )
            raise
        return ref_resp.get("object", {}).get("sha", commit_sha)

    def _verify_existing_receipt_ref(
        self,
        repo: str,
        *,
        short_ref: str,
        expected_receipt_json: str,
    ) -> str:
        _, existing_ref = self._request("GET", f"/repos/{repo}/git/ref/{short_ref}")
        existing_commit_sha = str(existing_ref.get("object", {}).get("sha", ""))
        if not existing_commit_sha:
            raise AutomergeError(
                "RECEIPT_REF_CONFLICT",
                f"Existing ref refs/{short_ref} has no commit SHA.",
            )
        _, commit_obj = self._request("GET", f"/repos/{repo}/git/commits/{existing_commit_sha}")
        tree_sha = str(commit_obj.get("tree", {}).get("sha", ""))
        if not tree_sha:
            raise AutomergeError(
                "RECEIPT_REF_CONFLICT",
                f"Existing receipt commit {existing_commit_sha} has no tree SHA.",
            )
        _, tree_obj = self._request("GET", f"/repos/{repo}/git/trees/{tree_sha}")
        receipt_blob_sha = ""
        for entry in tree_obj.get("tree", []):
            if isinstance(entry, Mapping) and entry.get("path") == "receipt.json" and entry.get("type") == "blob":
                receipt_blob_sha = str(entry.get("sha", ""))
                break
        if not receipt_blob_sha:
            raise AutomergeError(
                "RECEIPT_REF_CONFLICT",
                f"Existing ref refs/{short_ref} ({existing_commit_sha}) is missing receipt.json blob.",
            )
        _, blob_obj = self._request("GET", f"/repos/{repo}/git/blobs/{receipt_blob_sha}")
        if blob_obj.get("encoding") == "base64":
            existing_json = base64.b64decode(str(blob_obj.get("content", ""))).decode("utf-8")
        else:
            existing_json = str(blob_obj.get("content", ""))
        if existing_json != expected_receipt_json:
            raise AutomergeError(
                "RECEIPT_REF_CONFLICT",
                f"Existing ref refs/{short_ref} ({existing_commit_sha}) receipt JSON does not match expected signed receipt.",
            )
        return existing_commit_sha

    def verify_owner_acks(self, repo: str, pr_number: int) -> Mapping[str, Any]:
        """Independently recompute and verify Owner ACKs via the GitHub API."""
        from scripts.ci.fast_track.owner_ack_validator import (
            GitHubContextError,
            PathResolutionError,
            STATUS_FALLBACK,
            SessionIdentityRatchetContext,
            _load_context_from_github,
            resolve_owners_for_changes,
            validate_owner_acks,
        )

        try:
            ctx = _load_context_from_github(repo, pr_number, self._token)
        except GitHubContextError as exc:
            raise AutomergeError("OWNER_ACK_CONTEXT_ERROR", str(exc)) from exc

        pr_labels = ctx.get("pr_labels") or []
        try:
            resolution = resolve_owners_for_changes(
                changed_files=ctx.get("changed_files") or [],
                pr_labels=pr_labels,
            )
            required_owners: Sequence[str] = resolution.required_owners
            path_failures: list[str] = []
        except PathResolutionError as exc:
            required_owners = ()
            path_failures = [f"path_resolution_error:{exc}"]

        ratchet_raw = ctx.get("ratchet_context") or {}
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
            repo=ctx["repo"],
            pr_number=int(ctx["pr_number"]),
            head_sha=ctx["head_sha"],
            head_commit_timestamp=ctx["head_commit_timestamp"],
            pr_author=ctx["pr_author"],
            required_owners=required_owners,
            reviews=ctx.get("reviews") or (),
            comments=ctx.get("comments") or (),
            ratchet_context=ratchet_ctx,
            diff_text=ctx.get("diff_text"),
        )
        if path_failures:
            verdict["failures"] = sorted(set(verdict.get("failures") or ()) | set(path_failures))
            verdict["eligible"] = False
            verdict["fast_track_eligible"] = False
            verdict["fast_track_status"] = STATUS_FALLBACK
        return verdict


def _extract_label_names(raw_labels: Sequence[Any]) -> set[str]:
    names: set[str] = set()
    for item in raw_labels:
        if isinstance(item, str):
            names.add(item.strip().lower())
        elif isinstance(item, Mapping) and isinstance(item.get("name"), str):
            names.add(item["name"].strip().lower())
    return names


def is_docs_only_fast_track_pr(changed_files: Sequence[Any] | None) -> bool:
    """Return True only when changed_files is non-empty and touches zero Rust/Cargo scope paths."""
    if not changed_files or not isinstance(changed_files, Sequence) or isinstance(changed_files, (str, bytes)):
        return False
    extracted: list[str] = []
    for entry in changed_files:
        if isinstance(entry, str):
            path = entry.strip()
            if not path:
                return False
            extracted.append(path)
        elif isinstance(entry, Mapping):
            filename = entry.get("filename")
            if not isinstance(filename, str) or not filename.strip():
                return False
            extracted.append(filename.strip())
            prev = entry.get("previous_filename")
            if prev is not None:
                if not isinstance(prev, str) or not prev.strip():
                    return False
                extracted.append(prev.strip())
        else:
            return False
    if not extracted:
        return False
    for path in extracted:
        normalized = path.replace("\\", "/")
        if normalized.startswith("/") or ".." in normalized.split("/"):
            return False
        if RUST_SCOPE_RE.search(normalized):
            return False
    return True


def _normalize_ack_key(ack: Mapping[str, Any]) -> tuple[str, str, str, str]:
    owner = str(ack.get("owner", "")).strip()
    if owner.startswith("owner:"):
        owner = owner.split(":", 1)[1].strip()
    return (
        owner,
        str(ack.get("owner_login", "")).strip().lower(),
        str(ack.get("owner_session_id", "")).strip().lower(),
        str(ack.get("head_sha", "")).strip().lower(),
    )


def _validate_single_verdict_shape(
    verdict: Mapping[str, Any],
    *,
    expected_repo: str | None = None,
    expected_pr_number: int | None = None,
    source_label: str = "Verdict",
) -> str:
    if not isinstance(verdict, Mapping):
        raise AutomergeError("INVALID_VERDICT", f"{source_label} must be a mapping.")
    if verdict.get("schema_version") != ACK_VERDICT_SCHEMA_VERSION:
        raise AutomergeError(
            "INVALID_VERDICT_SCHEMA",
            f"{source_label} expected schema_version={ACK_VERDICT_SCHEMA_VERSION!r}, "
            f"got {verdict.get('schema_version')!r}.",
        )
    if verdict.get("fast_track_eligible") is not True:
        raise AutomergeError(
            "VERDICT_NOT_ELIGIBLE",
            f"{source_label} fast_track_eligible must be strictly True.",
        )
    if expected_repo is not None:
        verdict_repo = verdict.get("repo")
        if not isinstance(verdict_repo, str) or verdict_repo.strip() != expected_repo:
            raise AutomergeError(
                "VERDICT_REPO_MISMATCH",
                f"{source_label} repo {verdict_repo!r} does not match expected repo {expected_repo!r}.",
            )
    if expected_pr_number is not None:
        verdict_pr = verdict.get("pr_number")
        if isinstance(verdict_pr, bool) or verdict_pr != expected_pr_number:
            raise AutomergeError(
                "VERDICT_PR_NUMBER_MISMATCH",
                f"{source_label} pr_number {verdict_pr!r} does not match expected PR #{expected_pr_number}.",
            )
    head_sha = verdict.get("head_sha")
    if not isinstance(head_sha, str) or not SHA40_RE.fullmatch(head_sha):
        raise AutomergeError(
            "INVALID_HEAD_SHA",
            f"{source_label} head_sha must be an exact 40-char hex SHA, got {head_sha!r}.",
        )
    try:
        _validate_owner_coverage(
            verdict.get("required_owners", ()),
            verdict.get("acks", ()),
            head_sha,
        )
    except ReceiptValidationError as exc:
        raise AutomergeError("INVALID_ACK_VERDICT", str(exc)) from exc
    return head_sha.lower()


def validate_ack_verdict(
    verdict: Mapping[str, Any],
    *,
    expected_repo: str | None = None,
    expected_pr_number: int | None = None,
    authoritative_verdict: Mapping[str, Any] | None = None,
    require_authoritative: bool = False,
) -> str:
    """Validate fast_track_ack_verdict.v1 and cross-check against authoritative GitHub API verdict."""
    head_sha = _validate_single_verdict_shape(
        verdict,
        expected_repo=expected_repo,
        expected_pr_number=expected_pr_number,
        source_label="Verdict",
    )
    if require_authoritative and authoritative_verdict is None:
        raise AutomergeError(
            "UNVERIFIED_VERDICT_SOURCE",
            "Authoritative GitHub API owner-ack verification is required before fast-track automerge.",
        )
    if authoritative_verdict is not None:
        auth_head_sha = _validate_single_verdict_shape(
            authoritative_verdict,
            expected_repo=expected_repo,
            expected_pr_number=expected_pr_number,
            source_label="Authoritative GitHub API verdict",
        )
        if head_sha != auth_head_sha:
            raise AutomergeError(
                "VERDICT_AUTHORITY_MISMATCH",
                f"Caller verdict head_sha {head_sha!r} does not match authoritative GitHub API head_sha {auth_head_sha!r}.",
            )
        req_caller = {str(o).strip() for o in verdict.get("required_owners", ())}
        req_auth = {str(o).strip() for o in authoritative_verdict.get("required_owners", ())}
        if req_caller != req_auth:
            raise AutomergeError(
                "VERDICT_AUTHORITY_MISMATCH",
                f"Caller required_owners {sorted(req_caller)!r} do not match authoritative {sorted(req_auth)!r}.",
            )
        auth_acks = {
            _normalize_ack_key(a)
            for a in authoritative_verdict.get("acks", ())
            if isinstance(a, Mapping) and a.get("approved") is True
        }
        caller_acks = {
            _normalize_ack_key(a)
            for a in verdict.get("acks", ())
            if isinstance(a, Mapping) and a.get("approved") is True
        }
        if not caller_acks or not caller_acks.issubset(auth_acks):
            raise AutomergeError(
                "VERDICT_AUTHORITY_MISMATCH",
                "Caller verdict acks are not backed by authoritative GitHub API owner approvals.",
            )
    return head_sha


def validate_required_ci_checks(
    check_runs: Sequence[Mapping[str, Any]],
    *,
    allow_rust_workspace_skipped: bool = False,
) -> None:
    """Enforce Fail-Closed COMPLETED + SUCCESS for all 8 required CI checks.

    When `allow_rust_workspace_skipped=True` (strictly verified docs-only PR with
    zero Rust/Cargo scope changes matching rust-phase1.yml), `rust-workspace-test`
    may have conclusion `SKIPPED`; all other checks always require `SUCCESS`.
    """
    latest_by_name: dict[str, Mapping[str, Any]] = {}
    for run in check_runs:
        if not isinstance(run, Mapping):
            continue
        name = run.get("name")
        if not isinstance(name, str) or not name:
            continue
        existing = latest_by_name.get(name)
        if existing is None:
            latest_by_name[name] = run
        else:
            existing_id = int(existing.get("id", 0) or 0)
            current_id = int(run.get("id", 0) or 0)
            if current_id >= existing_id:
                latest_by_name[name] = run

    missing: list[str] = []
    failed: list[str] = []
    for required_name in REQUIRED_CI_CHECKS:
        run = latest_by_name.get(required_name)
        if run is None:
            missing.append(required_name)
            continue
        status = str(run.get("status", "")).upper()
        conclusion = str(run.get("conclusion", "")).upper()
        allowed_conclusions = (
            ("SUCCESS", "SKIPPED")
            if (allow_rust_workspace_skipped and required_name == "rust-workspace-test")
            else ("SUCCESS",)
        )
        if status != "COMPLETED" or conclusion not in allowed_conclusions:
            failed.append(f"{required_name} (status={status or 'NONE'}, conclusion={conclusion or 'NONE'})")

    if missing or failed:
        details: list[str] = []
        if missing:
            details.append(f"missing: {', '.join(missing)}")
        if failed:
            details.append(f"non-passing: {', '.join(failed)}")
        raise AutomergeError(
            "L06_REQUIRED_CI_GATE_FAILED",
            f"Required CI whitelist failed closed: {'; '.join(details)}.",
        )


def validate_pr_state(
    pr: Mapping[str, Any],
    *,
    expected_head_sha: str,
    expected_base_branch: str | None = None,
) -> tuple[str, str]:
    """Validate PR draft status, mergeability, labels, base branch, and head SHA."""
    base_branch = str(pr.get("base_branch", ""))
    if not RELEASE_BRANCH_RE.fullmatch(base_branch):
        raise AutomergeError(
            "INVALID_BASE_BRANCH",
            f"PR base_branch {base_branch!r} does not match ^release/\\d{{4}}-\\d{{2}}-\\d{{2}}$.",
        )
    if expected_base_branch is not None and base_branch != expected_base_branch:
        raise AutomergeError(
            "BASE_BRANCH_MISMATCH",
            f"PR base_branch {base_branch!r} does not match verdict base_branch {expected_base_branch!r}.",
        )

    pr_head_sha = str(pr.get("head_sha", "")).lower()
    if not SHA40_RE.fullmatch(pr_head_sha) or pr_head_sha != expected_head_sha.lower():
        raise CasShaMismatchError(
            f"PR head_sha {pr_head_sha!r} does not match verified verdict head_sha {expected_head_sha!r}."
        )

    if pr.get("draft") is True or pr.get("is_draft") is True:
        raise AutomergeError("PR_IS_DRAFT", "Draft pull requests cannot be fast-track merged.")

    mergeable = str(pr.get("mergeable", "")).upper()
    if mergeable != "MERGEABLE":
        raise AutomergeError(
            "PR_NOT_MERGEABLE",
            f"PR mergeable must be 'MERGEABLE', got {pr.get('mergeable')!r}.",
        )

    labels = _extract_label_names(pr.get("labels", ()))
    blocked = sorted(labels & BLOCKING_LABELS)
    if blocked:
        raise AutomergeError(
            "BLOCKING_LABEL_PRESENT",
            f"PR has blocking label(s): {', '.join(blocked)}.",
        )

    base_sha = str(pr.get("base_sha", "")).lower()
    if not SHA40_RE.fullmatch(base_sha):
        raise AutomergeError("INVALID_BASE_SHA", f"PR base_sha must be 40-char hex, got {base_sha!r}.")

    return base_branch, base_sha


def execute_serial_automerge(
    *,
    transport: FastTrackTransport,
    repo: str,
    pr_number: int,
    verdict: Mapping[str, Any],
    hmac_secret: bytes | str,
    worker_session_id: str,
    automerge_actor_id: str,
    expected_base_branch: str | None = None,
    authoritative_verdict: Mapping[str, Any] | None = None,
    require_authoritative_verdict: bool = True,
    now: datetime | None = None,
    ttl_seconds: int = DEFAULT_RECEIPT_TTL_SECONDS,
    persist_max_attempts: int = DEFAULT_PERSIST_MAX_ATTEMPTS,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> AutomergeResult:
    """Execute fail-closed verification, CAS squash merge, and receipt ref persistence."""
    if not isinstance(automerge_actor_id, str) or not automerge_actor_id.strip().isdigit():
        raise AutomergeError(
            "INVALID_AUTOMERGE_ACTOR_ID",
            f"automerge_actor_id must be a numeric GitHub actor ID, got {automerge_actor_id!r}.",
        )
    try:
        validate_hmac_secret(hmac_secret)
    except ReceiptValidationError as exc:
        raise AutomergeError(exc.code, str(exc)) from exc

    resolved_authoritative = authoritative_verdict
    if resolved_authoritative is None and hasattr(transport, "verify_owner_acks"):
        resolved_authoritative = transport.verify_owner_acks(repo, pr_number)
    verified_head_sha = validate_ack_verdict(
        verdict,
        expected_repo=repo,
        expected_pr_number=pr_number,
        authoritative_verdict=resolved_authoritative,
        require_authoritative=require_authoritative_verdict,
    )
    verdict_base_branch = verdict.get("base_branch")
    if verdict_base_branch is not None and not isinstance(verdict_base_branch, str):
        raise AutomergeError("INVALID_BASE_BRANCH", "verdict.base_branch must be a string if provided.")

    if expected_base_branch is not None:
        if not isinstance(expected_base_branch, str) or not RELEASE_BRANCH_RE.fullmatch(expected_base_branch):
            raise AutomergeError(
                "INVALID_BASE_BRANCH",
                f"expected_base_branch {expected_base_branch!r} does not match ^release/\\d{{4}}-\\d{{2}}-\\d{{2}}$.",
            )
        if verdict_base_branch is not None and verdict_base_branch != expected_base_branch:
            raise AutomergeError(
                "BASE_BRANCH_MISMATCH",
                f"verdict base_branch {verdict_base_branch!r} does not match expected_base_branch {expected_base_branch!r}.",
            )

    pr = transport.get_pull_request(repo, pr_number)
    effective_expected_base = expected_base_branch if expected_base_branch is not None else verdict_base_branch
    base_branch, base_sha = validate_pr_state(
        pr,
        expected_head_sha=verified_head_sha,
        expected_base_branch=effective_expected_base,
    )

    check_runs = transport.list_check_runs(repo, verified_head_sha)
    rust_skipped = any(
        isinstance(run, Mapping)
        and run.get("name") == "rust-workspace-test"
        and str(run.get("status", "")).upper() == "COMPLETED"
        and str(run.get("conclusion", "")).upper() == "SKIPPED"
        for run in check_runs
    )
    changed_files: Sequence[Any] | None = None
    if rust_skipped:
        if hasattr(transport, "list_pull_request_files"):
            changed_files = transport.list_pull_request_files(repo, pr_number)
        else:
            pr_changed = pr.get("changed_files")
            if isinstance(pr_changed, Sequence) and not isinstance(pr_changed, (str, bytes)):
                changed_files = pr_changed
    allow_rust_skipped = is_docs_only_fast_track_pr(changed_files)
    validate_required_ci_checks(
        check_runs,
        allow_rust_workspace_skipped=allow_rust_skipped,
    )

    # Compute expected_patch_id BEFORE merging so any diff/patch-id failure aborts
    # cleanly without leaving an unreceipted merge commit on release/*.
    expected_patch_id = transport.compute_expected_patch_id(
        repo,
        pr_number,
        base_sha=base_sha,
        head_sha=verified_head_sha,
    )
    if not isinstance(expected_patch_id, str) or not expected_patch_id.strip():
        raise AutomergeError(
            "PATCH_ID_COMPUTE_FAILED",
            f"Computed expected_patch_id must be a non-empty string, got {expected_patch_id!r}.",
        )

    issued_dt = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    expires_dt = issued_dt + timedelta(seconds=ttl_seconds)
    required_owners = verdict.get("required_owners", ())
    acks = verdict.get("acks", ())

    try:
        validate_receipt_signing_inputs(
            secret=hmac_secret,
            repo=repo,
            base_branch=base_branch,
            pr_number=pr_number,
            head_sha=verified_head_sha,
            expected_patch_id=expected_patch_id,
            worker_session_id=worker_session_id,
            required_owners=required_owners,
            acks=acks,
            automerge_actor_id=automerge_actor_id,
            issued_at=format_utc_timestamp(issued_dt),
            expires_at=format_utc_timestamp(expires_dt),
        )
    except ReceiptValidationError as exc:
        raise AutomergeError(exc.code, str(exc)) from exc

    merge_resp = transport.merge_pull_request(
        repo,
        pr_number,
        expected_head_sha=verified_head_sha,
        merge_method="squash",
    )
    if merge_resp.get("merged") is False:
        raise CasShaMismatchError(
            f"Merge API returned merged=False for PR #{pr_number}: {merge_resp.get('message', '')}"
        )

    merge_commit_sha = str(merge_resp.get("sha", "")).lower()
    if not SHA40_RE.fullmatch(merge_commit_sha):
        raise AutomergeError(
            "INVALID_MERGE_COMMIT_SHA",
            f"Merge API did not return a valid 40-char merge_commit_sha: {merge_resp!r}",
        )

    receipt = sign_fast_track_receipt(
        secret=hmac_secret,
        repo=repo,
        base_branch=base_branch,
        pr_number=pr_number,
        head_sha=verified_head_sha,
        merge_commit_sha=merge_commit_sha,
        expected_patch_id=expected_patch_id,
        worker_session_id=worker_session_id,
        required_owners=required_owners,
        acks=acks,
        automerge_actor_id=automerge_actor_id,
        issued_at=format_utc_timestamp(issued_dt),
        expires_at=format_utc_timestamp(expires_dt),
    )

    receipt_ref = build_receipt_ref(pr_number, verified_head_sha)
    attempts = max(1, int(persist_max_attempts))
    receipt_json = receipt.to_json()
    commit_message = f"fast-track receipt PR #{pr_number} ({verified_head_sha[:12]})"
    last_exc: Exception | None = None
    receipt_commit_sha = ""
    for attempt in range(1, attempts + 1):
        try:
            receipt_commit_sha = transport.persist_receipt_ref(
                repo,
                ref_name=receipt_ref,
                receipt_json=receipt_json,
                commit_message=commit_message,
            )
            last_exc = None
            break
        except AutomergeError as exc:
            last_exc = exc
            if exc.code == "RECEIPT_REF_CONFLICT":
                break
            if attempt < attempts:
                sleep_fn(0.5 * attempt)
        except Exception as exc:  # noqa: BLE001 - bounded retry with explicit post-merge error
            last_exc = exc
            if attempt < attempts:
                sleep_fn(0.5 * attempt)
    if last_exc is not None:
        raise AutomergeError(
            "RECEIPT_PERSIST_FAILED_AFTER_MERGE",
            f"PR #{pr_number} merged as {merge_commit_sha} on {base_branch}, but persisting "
            f"{receipt_ref} failed after {attempts} attempt(s): {last_exc}",
        ) from last_exc

    return AutomergeResult(
        repo=repo,
        pr_number=pr_number,
        base_branch=base_branch,
        head_sha=verified_head_sha,
        merge_commit_sha=merge_commit_sha,
        expected_patch_id=expected_patch_id,
        receipt_ref=receipt_ref,
        receipt_commit_sha=receipt_commit_sha,
        receipt=receipt,
    )


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Execute serial fast-track automerge for a release/* PR.")
    parser.add_argument("--repo", required=True, help="Target repository in owner/name format.")
    parser.add_argument("--pr-number", required=True, type=int, help="Pull request number.")
    parser.add_argument(
        "--base-branch",
        default=None,
        help="Expected target release/* branch (enforced against live PR baseRefName to bind concurrency.group).",
    )
    parser.add_argument(
        "--verdict-path",
        default="",
        help="Optional workspace-relative path to fast_track_ack_verdict.v1 JSON file (cross-checked against GitHub API).",
    )
    parser.add_argument("--worker-session-id", required=True, help="Worker session identifier.")
    parser.add_argument("--automerge-actor-id", required=True, help="Automerge actor identifier.")
    parser.add_argument("--ttl-seconds", type=int, default=DEFAULT_RECEIPT_TTL_SECONDS, help="Receipt TTL in seconds.")
    parser.add_argument(
        "--require-live-owner-ack",
        action="store_true",
        default=True,
        help="Always verify owner approvals directly via GitHub API (default: enabled, fail-closed).",
    )
    args = parser.parse_args(argv)
    if not args.automerge_actor_id.strip().isdigit():
        parser.error("--automerge-actor-id must be a numeric GitHub actor ID (e.g. 41898282).")

    github_token = os.environ.get("GITHUB_TOKEN", "")
    hmac_secret = os.environ.get("FAST_TRACK_HMAC_SECRET") or os.environ.get(
        "FAST_TRACK_RECEIPT_HMAC_SECRET", ""
    )
    transport = GitHubRestTransport(token=github_token)
    authoritative_verdict = transport.verify_owner_acks(args.repo, args.pr_number)
    verdict_path = str(args.verdict_path or "").strip()
    if verdict_path:
        norm_vp = verdict_path.replace("\\", "/")
        if norm_vp.startswith("/") or ".." in norm_vp.split("/"):
            raise AutomergeError(
                "UNSAFE_VERDICT_PATH",
                f"verdict_path must be a safe workspace-relative path, got {verdict_path!r}.",
            )
        with open(verdict_path, "r", encoding="utf-8") as fh:
            verdict = json.load(fh)
    else:
        verdict = authoritative_verdict
    result = execute_serial_automerge(
        transport=transport,
        repo=args.repo,
        pr_number=args.pr_number,
        verdict=verdict,
        expected_base_branch=args.base_branch,
        authoritative_verdict=authoritative_verdict,
        require_authoritative_verdict=True,
        hmac_secret=hmac_secret,
        worker_session_id=args.worker_session_id,
        automerge_actor_id=args.automerge_actor_id.strip(),
        ttl_seconds=args.ttl_seconds,
    )
    print(
        json.dumps(
            {
                "repo": result.repo,
                "pr_number": result.pr_number,
                "base_branch": result.base_branch,
                "head_sha": result.head_sha,
                "merge_commit_sha": result.merge_commit_sha,
                "expected_patch_id": result.expected_patch_id,
                "receipt_ref": result.receipt_ref,
                "receipt_commit_sha": result.receipt_commit_sha,
                "payload_sha256": result.receipt.payload_sha256,
            },
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
