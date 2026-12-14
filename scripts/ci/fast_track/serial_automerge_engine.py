"""Controlled serial automerge engine for release/* fast-track PRs."""

from __future__ import annotations

import argparse
import base64
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import inspect
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from typing import Any, Mapping, Protocol, Sequence
import urllib.error
from urllib.parse import quote
import urllib.request

if __package__ in (None, ""):
    _REPO_ROOT = Path(__file__).resolve().parents[3]
    if str(_REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(_REPO_ROOT))

from scripts.ci.fast_track.common import (
    build_base_sha_race_manifest,
    build_post_merge_parent_lookup_manifest,
    build_receipt_persist_failure_manifest,
    extract_reported_parent_sha,
    load_required_ci_checks,
    persist_compensation_manifest,
    validate_release_branch_date,
)
from scripts.ci.fast_track.receipt_signer import (
    FastTrackReceipt,
    RELEASE_BRANCH_RE,
    REPO_RE,
    ReceiptValidationError,
    SHA40_RE,
    _validate_owner_coverage,
    compute_commit_patch_id,
    format_utc_timestamp,
    sign_fast_track_receipt,
    validate_hmac_secret,
)

from scripts.ci.fast_track.automerge_validators import (
    ACK_VERDICT_SCHEMA_VERSION,
    MAIN_REQUIRED_CONTEXTS_CONFIG_PATH,
    FAST_TRACK_EXTRA_CI_CHECKS,
    _load_required_ci_checks,
    REQUIRED_CI_CHECKS,
    BLOCKING_LABELS,
    DEFAULT_RECEIPT_TTL_SECONDS,
    AutomergeError,
    CasShaMismatchError,
    ReceiptPersistenceError,
    AutomergeResult,
    _extract_label_names,
    validate_ack_verdict,
    validate_required_ci_checks,
    validate_pr_state,
    FORBIDDEN_FAST_TRACK_WORKFLOW_PREFIX,
    PR_FILES_MAX,
    validate_pr_changed_files_for_fast_track,
    build_receipt_ref,
)


class FastTrackTransport(Protocol):
    """Mockable Git/GitHub transport interface for the serial automerge engine."""

    def get_pull_request(self, repo: str, pr_number: int) -> Mapping[str, Any]:
        """Fetch PR metadata (base_branch, base_sha, head_sha, draft, mergeable, labels)."""

    def list_pull_request_files(self, repo: str, pr_number: int) -> Sequence[Mapping[str, Any]]:
        """Fetch changed file entries for the pull request."""

    def list_check_runs(self, repo: str, head_sha: str) -> Sequence[Mapping[str, Any]]:
        """Fetch CI check runs for head_sha."""

    def merge_pull_request(
        self,
        repo: str,
        pr_number: int,
        *,
        expected_head_sha: str,
        expected_base_sha: str | None = None,
        base_branch: str | None = None,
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
        merge_commit_sha: str | None = None,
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


class GitHubRestTransport:
    """Production GitHub REST API v3 transport using Python stdlib urllib."""

    def __init__(
        self,
        token: str,
        *,
        api_base_url: str = "https://api.github.com",
        timeout_seconds: float = 30.0,
        repo_dir: str = ".",
    ) -> None:
        if not token or not token.strip():
            raise AutomergeError("MISSING_GITHUB_TOKEN", "GitHub token must be non-empty.")
        self._token = token.strip()
        self._api_base = api_base_url.rstrip("/")
        self._timeout = timeout_seconds
        self._repo_dir = repo_dir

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
            "changed_files": data.get("changed_files"),
        }

    def list_pull_request_files(self, repo: str, pr_number: int) -> Sequence[Mapping[str, Any]]:
        files: list[Mapping[str, Any]] = []
        page = 1
        while True:
            _, batch = self._request(
                "GET",
                f"/repos/{repo}/pulls/{pr_number}/files?per_page=100&page={page}",
            )
            if not isinstance(batch, list):
                raise AutomergeError(
                    "INVALID_PR_FILES_RESPONSE",
                    f"Expected list from PR files API for PR #{pr_number}.",
                )
            files.extend(batch)
            if len(files) >= PR_FILES_MAX:
                raise AutomergeError(
                    "PR_CHANGED_FILES_LIMIT_EXCEEDED",
                    f"PR #{pr_number} reached or exceeded GitHub REST {PR_FILES_MAX}-file "
                    "truncation cap; refusing fast-track automerge fail-closed.",
                )
            if len(batch) < 100:
                break
            page += 1
        return files

    def list_check_runs(self, repo: str, head_sha: str) -> Sequence[Mapping[str, Any]]:
        check_runs: list[Mapping[str, Any]] = []
        page = 1
        while True:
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

    def get_branch_ref_sha(self, repo: str, branch: str) -> str:
        """Verify that a remote branch ref exists on GitHub and return its 40-char commit SHA."""
        try:
            _, ref_data = self._request(
                "GET",
                f"/repos/{repo}/git/ref/heads/{quote(branch, safe='/')}",
            )
        except AutomergeError as exc:
            if exc.code == "GITHUB_API_ERROR" and "HTTP 404" in str(exc):
                raise AutomergeError(
                    "REMOTE_RELEASE_BRANCH_NOT_FOUND",
                    f"Target release branch {branch!r} does not exist as an active remote branch on {repo}.",
                ) from exc
            raise
        live_sha = str(((ref_data or {}).get("object") or {}).get("sha") or "").strip().lower()
        if not SHA40_RE.fullmatch(live_sha):
            raise AutomergeError(
                "REMOTE_RELEASE_BRANCH_NOT_FOUND",
                f"Target release branch {branch!r} on {repo} did not resolve to a valid 40-char commit SHA.",
            )
        return live_sha

    def merge_pull_request(
        self,
        repo: str,
        pr_number: int,
        *,
        expected_head_sha: str,
        expected_base_sha: str | None = None,
        base_branch: str | None = None,
        merge_method: str = "squash",
        commit_title: str | None = None,
        commit_message: str | None = None,
    ) -> Mapping[str, Any]:
        if not isinstance(expected_head_sha, str) or not SHA40_RE.fullmatch(expected_head_sha.strip()):
            raise CasShaMismatchError(
                f"expected_head_sha must be a 40-char hex SHA, got {expected_head_sha!r}."
            )
        clean_head_sha = expected_head_sha.strip().lower()
        clean_base_sha: str | None = None
        effective_base_branch = base_branch.strip() if isinstance(base_branch, str) and base_branch.strip() else None
        if expected_base_sha is not None:
            if not isinstance(expected_base_sha, str) or not SHA40_RE.fullmatch(expected_base_sha.strip()):
                raise AutomergeError(
                    "INVALID_BASE_SHA",
                    f"expected_base_sha must be a 40-char hex SHA, got {expected_base_sha!r}.",
                )
            clean_base_sha = expected_base_sha.strip().lower()
        _, pr_data = self._request("GET", f"/repos/{repo}/pulls/{pr_number}")
        pr_head_sha = str((((pr_data or {}).get("head") or {}).get("sha")) or "").strip().lower()
        if pr_head_sha != clean_head_sha:
            raise CasShaMismatchError(
                f"PR #{pr_number} head moved to {pr_head_sha!r} != expected {clean_head_sha!r} before merge."
            )
        pr_base = (pr_data or {}).get("base") or {}
        pr_base_sha = str(pr_base.get("sha") or "").strip().lower()
        pr_base_ref = str(pr_base.get("ref") or "").strip()
        if clean_base_sha is None:
            if not SHA40_RE.fullmatch(pr_base_sha):
                raise AutomergeError(
                    "INVALID_BASE_SHA",
                    f"PR #{pr_number} base.sha must be a 40-char hex SHA, got {pr_base_sha!r}.",
                )
            clean_base_sha = pr_base_sha
        elif pr_base_sha != clean_base_sha:
            raise AutomergeError(
                "BASE_SHA_MISMATCH",
                f"PR #{pr_number} base_sha moved to {pr_base_sha!r} != expected {clean_base_sha!r} "
                "immediately before merge; aborting to prevent TOCTOU race.",
            )
        if not pr_base_ref:
            raise AutomergeError(
                "BASE_BRANCH_MISMATCH",
                f"PR #{pr_number} base.ref is missing immediately before merge; aborting fail-closed.",
            )
        if effective_base_branch is None:
            effective_base_branch = pr_base_ref
        elif pr_base_ref != effective_base_branch:
            raise AutomergeError(
                "BASE_BRANCH_MISMATCH",
                f"PR #{pr_number} base branch moved to {pr_base_ref!r} != expected {effective_base_branch!r} "
                "immediately before merge; aborting to prevent TOCTOU race.",
            )
        if effective_base_branch:
            _, ref_data = self._request(
                "GET",
                f"/repos/{repo}/git/ref/heads/{quote(effective_base_branch, safe='/')}",
            )
            live_base_sha = str(((ref_data or {}).get("object") or {}).get("sha") or "").strip().lower()
            if live_base_sha != clean_base_sha:
                raise AutomergeError(
                    "BASE_SHA_MISMATCH",
                    f"Base branch {effective_base_branch!r} moved to {live_base_sha!r} != expected {clean_base_sha!r} "
                    "immediately before merge; aborting to prevent TOCTOU race.",
                )
        base_branch = effective_base_branch
        payload: dict[str, Any] = {
            "sha": clean_head_sha,
            "merge_method": merge_method,
        }
        if commit_title:
            payload["commit_title"] = commit_title
        if commit_message:
            payload["commit_message"] = commit_message
        _, data = self._request("PUT", f"/repos/{repo}/pulls/{pr_number}/merge", body=payload)
        if clean_base_sha is not None and isinstance(data, Mapping) and data.get("merged") is True:
            merge_sha = str(data.get("sha") or "").strip().lower()
            if SHA40_RE.fullmatch(merge_sha):
                try:
                    _, commit_data = self._request("GET", f"/repos/{repo}/git/commits/{merge_sha}")
                except Exception as exc:  # noqa: BLE001 - merge already committed; fail-closed with manifest.
                    manifest = build_post_merge_parent_lookup_manifest(
                        repo=repo, pr_number=pr_number, base_branch=base_branch,
                        head_sha=clean_head_sha, merge_sha=merge_sha, expected_base_sha=clean_base_sha, error=str(exc),
                    )
                    raise ReceiptPersistenceError(
                        f"PR #{pr_number} merged as {merge_sha} but post-merge parent commit lookup failed: {exc}",
                        code="POST_MERGE_PARENT_LOOKUP_FAILED", compensation_manifest=manifest,
                    ) from exc
                parents = (commit_data or {}).get("parents") or []
                first_parent_sha = (
                    str(parents[0].get("sha") or "").strip().lower() if parents and isinstance(parents[0], Mapping) else ""
                )
                if first_parent_sha != clean_base_sha:
                    manifest = build_base_sha_race_manifest(
                        repo=repo, pr_number=pr_number, base_branch=base_branch,
                        head_sha=clean_head_sha, merge_sha=merge_sha,
                        expected_base_sha=clean_base_sha, actual_parent_sha=first_parent_sha,
                    )
                    raise ReceiptPersistenceError(
                        f"Merge commit {merge_sha} parent {first_parent_sha!r} != verified base_sha {clean_base_sha!r}; base branch advanced concurrently during merge.",
                        code="BASE_SHA_RACE_DETECTED", compensation_manifest=manifest,
                    )
        return data

    def compute_expected_patch_id(
        self,
        repo: str,
        pr_number: int,
        *,
        base_sha: str,
        head_sha: str,
        merge_commit_sha: str | None = None,
    ) -> str:
        if not isinstance(merge_commit_sha, str) or not SHA40_RE.fullmatch(merge_commit_sha):
            raise AutomergeError(
                "PATCH_ID_COMPUTE_FAILED",
                f"merge_commit_sha must be a valid 40-char hex SHA (got {merge_commit_sha!r}).",
            )
        target_sha = merge_commit_sha.lower()
        check_proc = subprocess.run(
            ["git", "cat-file", "-e", f"{target_sha}^{{commit}}"],
            cwd=self._repo_dir,
            text=True,
            capture_output=True,
            check=False,
        )
        if check_proc.returncode != 0:
            fetch_env = os.environ.copy()
            if self._token:
                basic_auth = base64.b64encode(
                    f"x-access-token:{self._token}".encode("utf-8")
                ).decode("ascii")
                fetch_env["GIT_CONFIG_COUNT"] = "1"
                fetch_env["GIT_CONFIG_KEY_0"] = "http.https://github.com/.extraheader"
                fetch_env["GIT_CONFIG_VALUE_0"] = f"AUTHORIZATION: basic {basic_auth}"
            fetch_cmd = ["git", "fetch", "--no-tags", "--depth=2", "origin", target_sha]
            retry_delays = (1.0, 2.0)
            fetch_proc: subprocess.CompletedProcess[str] | None = None
            for attempt in range(len(retry_delays) + 1):
                fetch_proc = subprocess.run(
                    fetch_cmd,
                    cwd=self._repo_dir,
                    env=fetch_env,
                    text=True,
                    capture_output=True,
                    check=False,
                )
                if fetch_proc.returncode == 0:
                    break
                if attempt < len(retry_delays):
                    time.sleep(retry_delays[attempt])
            if fetch_proc is None or fetch_proc.returncode != 0:
                rc = fetch_proc.returncode if fetch_proc is not None else -1
                stderr = fetch_proc.stderr.strip() if fetch_proc is not None else ""
                raise AutomergeError(
                    "PATCH_ID_COMPUTE_FAILED",
                    f"git fetch failed for merge commit {target_sha} (rc={rc}): {stderr}",
                )
        try:
            return compute_commit_patch_id(target_sha, repo_dir=self._repo_dir)
        except ReceiptValidationError as exc:
            raise AutomergeError("PATCH_ID_COMPUTE_FAILED", str(exc)) from exc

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
        _, ref_resp = self._request(
            "POST",
            f"/repos/{repo}/git/refs",
            body={
                "ref": f"refs/{short_ref}",
                "sha": commit_sha,
            },
        )
        return ref_resp.get("object", {}).get("sha", commit_sha)



def verify_local_head_matches_base_sha(
    expected_base_sha: str,
    *,
    repo_root: str | Path | None = None,
) -> str:
    """Verify local git checkout HEAD matches the pinned 40-char base_sha (fail-closed)."""
    normalized_expected = str(expected_base_sha or "").strip().lower()
    if not SHA40_RE.fullmatch(normalized_expected):
        raise AutomergeError(
            "INVALID_EXPECTED_BASE_SHA",
            f"Expected base_sha must be a 40-char hex SHA, got {expected_base_sha!r}.",
        )
    proc = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=str(repo_root) if repo_root is not None else None,
        text=True,
        capture_output=True,
        check=False,
    )
    if proc.returncode != 0:
        raise AutomergeError(
            "LOCAL_HEAD_UNREADABLE",
            f"Failed to read local git HEAD: {proc.stderr.strip() or proc.stdout.strip()}",
        )
    local_head = proc.stdout.strip().lower()
    if not SHA40_RE.fullmatch(local_head):
        raise AutomergeError(
            "LOCAL_HEAD_UNREADABLE",
            f"Local git HEAD is not a valid 40-char hex SHA: {local_head!r}.",
        )
    if local_head != normalized_expected:
        raise AutomergeError(
            "LOCAL_HEAD_MISMATCH",
            f"Local checkout HEAD {local_head!r} != verified base_sha {normalized_expected!r}; aborting on TOCTOU mismatch.",
        )
    return local_head


def execute_serial_automerge(
    *,
    transport: FastTrackTransport,
    repo: str,
    pr_number: int,
    verdict: Mapping[str, Any],
    hmac_secret: bytes | str,
    worker_session_id: str,
    automerge_actor_id: str,
    now: datetime | None = None,
    ttl_seconds: int = DEFAULT_RECEIPT_TTL_SECONDS,
    compensation_manifest_path: str | Path | None = None,
    expected_base_sha: str | None = None,
    local_repo_root: str | Path | None = None,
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

    if isinstance(ttl_seconds, bool) or not isinstance(ttl_seconds, int) or ttl_seconds <= 0:
        raise AutomergeError(
            "L07_INVALID_TTL",
            f"ttl_seconds must be a positive integer, got {ttl_seconds!r}.",
        )

    verified_head_sha = validate_ack_verdict(
        verdict,
        expected_repo=repo,
        expected_pr_number=pr_number,
        now=now,
    )
    verdict_base_branch = str(verdict["base_branch"]).strip()
    verdict_base_sha = str(verdict["base_sha"]).strip().lower()
    if expected_base_sha is not None:
        pinned_base_sha = verify_local_head_matches_base_sha(
            expected_base_sha,
            repo_root=local_repo_root,
        )
        if pinned_base_sha != verdict_base_sha:
            raise AutomergeError(
                "BASE_SHA_MISMATCH",
                f"Verified checkout base_sha {pinned_base_sha!r} != verdict base_sha {verdict_base_sha!r}.",
            )

    pr = transport.get_pull_request(repo, pr_number)
    base_branch, base_sha = validate_pr_state(
        pr,
        expected_head_sha=verified_head_sha,
        expected_base_branch=verdict_base_branch,
        expected_base_sha=verdict_base_sha,
        now=now,
    )

    get_branch_ref = getattr(transport, "get_branch_ref_sha", None)
    if callable(get_branch_ref):
        live_ref_sha = str(get_branch_ref(repo, base_branch) or "").strip().lower()
        if not SHA40_RE.fullmatch(live_ref_sha):
            raise AutomergeError(
                "REMOTE_RELEASE_BRANCH_NOT_FOUND",
                f"Target release branch {base_branch!r} does not exist as an active remote branch on {repo}.",
            )
        if live_ref_sha != base_sha:
            raise AutomergeError(
                "BASE_SHA_MISMATCH",
                f"Remote release branch {base_branch!r} head {live_ref_sha!r} != verified base_sha {base_sha!r}.",
            )

    changed_files = transport.list_pull_request_files(repo, pr_number)
    declared_count = pr.get("changed_files")
    validate_pr_changed_files_for_fast_track(
        changed_files,
        declared_changed_files=(
            declared_count
            if (isinstance(declared_count, int) and not isinstance(declared_count, bool))
            else None
        ),
    )

    check_runs = transport.list_check_runs(repo, verified_head_sha)
    validate_required_ci_checks(check_runs)

    issued_dt = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    expires_dt = issued_dt + timedelta(seconds=ttl_seconds)
    issued_at_str = format_utc_timestamp(issued_dt)
    expires_at_str = format_utc_timestamp(expires_dt)
    required_owners = verdict.get("required_owners", ())
    acks = verdict.get("acks", ())

    # Pre-build and validate the receipt before mutating the branch via merge.
    try:
        sign_fast_track_receipt(
            secret=hmac_secret,
            repo=repo,
            base_branch=base_branch,
            pr_number=pr_number,
            head_sha=verified_head_sha,
            merge_commit_sha="0" * 40,
            expected_patch_id="0" * 40,
            worker_session_id=worker_session_id,
            required_owners=required_owners,
            acks=acks,
            automerge_actor_id=automerge_actor_id,
            issued_at=issued_at_str,
            expires_at=expires_at_str,
        )
    except ReceiptValidationError as exc:
        raise AutomergeError(exc.code, str(exc)) from exc

    # Re-verify PR head_sha and base_sha immediately before merge to narrow TOCTOU race window.
    pr_pre_merge = transport.get_pull_request(repo, pr_number)
    validate_pr_state(
        pr_pre_merge,
        expected_head_sha=verified_head_sha,
        expected_base_branch=verdict_base_branch,
        expected_base_sha=verdict_base_sha,
        now=now,
    )

    merge_kwargs: dict[str, Any] = {
        "expected_head_sha": verified_head_sha,
        "merge_method": "squash",
    }
    try:
        merge_params = inspect.signature(transport.merge_pull_request).parameters
    except (TypeError, ValueError):
        merge_params = {}
    if "expected_base_sha" in merge_params or any(
        p.kind == inspect.Parameter.VAR_KEYWORD for p in merge_params.values()
    ):
        merge_kwargs["expected_base_sha"] = base_sha
    if "base_branch" in merge_params or any(
        p.kind == inspect.Parameter.VAR_KEYWORD for p in merge_params.values()
    ):
        merge_kwargs["base_branch"] = base_branch

    receipt_ref = build_receipt_ref(pr_number, verified_head_sha)
    try:
        merge_resp = transport.merge_pull_request(repo, pr_number, **merge_kwargs)
    except ReceiptPersistenceError as exc:
        if exc.code in ("BASE_SHA_RACE_DETECTED", "POST_MERGE_PARENT_LOOKUP_FAILED"):
            enriched = {**exc.compensation_manifest, "worker_session_id": worker_session_id, "automerge_actor_id": automerge_actor_id, "issued_at": issued_at_str, "expires_at": expires_at_str, "receipt_ref": receipt_ref}
            persist_compensation_manifest(compensation_manifest_path, enriched)
            raise ReceiptPersistenceError(str(exc), code=exc.code, compensation_manifest=enriched) from exc
        raise
    if merge_resp.get("merged") is not True:
        raise CasShaMismatchError(
            f"Merge API did not confirm merged=True for PR #{pr_number} "
            f"(got merged={merge_resp.get('merged')!r}): {merge_resp.get('message', '')}"
        )

    merge_commit_sha = str(merge_resp.get("sha", "")).lower()
    reported_parent_sha = extract_reported_parent_sha(merge_resp)
    if reported_parent_sha is not None and reported_parent_sha != base_sha:
        race_manifest = build_base_sha_race_manifest(
            repo=repo, pr_number=pr_number, base_branch=base_branch,
            head_sha=verified_head_sha, merge_sha=merge_commit_sha,
            expected_base_sha=base_sha, actual_parent_sha=reported_parent_sha,
            worker_session_id=worker_session_id, automerge_actor_id=automerge_actor_id,
            issued_at=issued_at_str, expires_at=expires_at_str, receipt_ref=receipt_ref,
        )
        persist_compensation_manifest(compensation_manifest_path, race_manifest)
        raise ReceiptPersistenceError(
            f"Merge commit parent {reported_parent_sha!r} != verified base_sha {base_sha!r}; base branch advanced concurrently during merge.",
            code="BASE_SHA_RACE_DETECTED", compensation_manifest=race_manifest,
        )

    if not SHA40_RE.fullmatch(merge_commit_sha):
        raise AutomergeError(
            "INVALID_MERGE_COMMIT_SHA",
            f"Merge API did not return a valid 40-char merge_commit_sha: {merge_resp!r}",
        )

    commit_message = f"fast-track receipt PR #{pr_number} ({verified_head_sha[:12]})"
    expected_patch_id: str | None = None
    receipt: FastTrackReceipt | None = None
    failed_stage = "compute_expected_patch_id"
    try:
        expected_patch_id = transport.compute_expected_patch_id(
            repo,
            pr_number,
            base_sha=base_sha,
            head_sha=verified_head_sha,
            merge_commit_sha=merge_commit_sha,
        )
        failed_stage = "sign_fast_track_receipt"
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
            issued_at=issued_at_str,
            expires_at=expires_at_str,
        )
        failed_stage = "persist_receipt_ref"
        receipt_commit_sha = transport.persist_receipt_ref(
            repo,
            ref_name=receipt_ref,
            receipt_json=receipt.to_json(),
            commit_message=commit_message,
        )
    except Exception as exc:  # noqa: BLE001 - fail-closed with compensation manifest.
        compensation_manifest = build_receipt_persist_failure_manifest(
            failed_stage=failed_stage, repo=repo, pr_number=pr_number, base_branch=base_branch,
            head_sha=verified_head_sha, merge_commit_sha=merge_commit_sha, expected_patch_id=expected_patch_id,
            worker_session_id=worker_session_id, automerge_actor_id=automerge_actor_id,
            issued_at=issued_at_str, expires_at=expires_at_str, receipt_ref=receipt_ref, commit_message=commit_message,
            receipt_payload_sha256=receipt.payload_sha256 if receipt is not None else None,
            receipt_dict=receipt.to_dict() if receipt is not None else None, error=str(exc),
        )
        persist_compensation_manifest(compensation_manifest_path, compensation_manifest)
        raise ReceiptPersistenceError(
            f"PR #{pr_number} merged as {merge_commit_sha} but post-merge {failed_stage} for {receipt_ref} failed: {exc}",
            compensation_manifest=compensation_manifest,
        ) from exc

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
    parser.add_argument("--verdict-path", required=True, help="Path to fast_track_ack_verdict.v1 JSON file.")
    parser.add_argument("--worker-session-id", required=True, help="Worker session identifier.")
    parser.add_argument("--automerge-actor-id", required=True, help="Automerge actor identifier.")
    parser.add_argument("--ttl-seconds", type=int, default=DEFAULT_RECEIPT_TTL_SECONDS, help="Receipt TTL in seconds.")
    parser.add_argument(
        "--expected-base-sha",
        default=None,
        help="Optional pinned 40-char base_sha that local git HEAD must match (TOCTOU guard).",
    )
    parser.add_argument(
        "--compensation-manifest-path",
        default=None,
        help="Optional output path to persist compensation_manifest JSON when receipt persistence fails.",
    )
    args = parser.parse_args(argv)
    if not args.automerge_actor_id.strip().isdigit():
        parser.error("--automerge-actor-id must be a numeric GitHub actor ID (e.g. 41898282).")

    github_token = os.environ.get("GITHUB_TOKEN", "")
    hmac_secret = os.environ.get("FAST_TRACK_HMAC_SECRET") or os.environ.get(
        "FAST_TRACK_RECEIPT_HMAC_SECRET", ""
    )
    with open(args.verdict_path, "r", encoding="utf-8") as fh:
        verdict = json.load(fh)

    transport = GitHubRestTransport(token=github_token)
    try:
        result = execute_serial_automerge(
            transport=transport,
            repo=args.repo,
            pr_number=args.pr_number,
            verdict=verdict,
            hmac_secret=hmac_secret,
            worker_session_id=args.worker_session_id,
            automerge_actor_id=args.automerge_actor_id.strip(),
            ttl_seconds=args.ttl_seconds,
            compensation_manifest_path=args.compensation_manifest_path,
            expected_base_sha=args.expected_base_sha,
        )
    except ReceiptPersistenceError as exc:
        persist_compensation_manifest(args.compensation_manifest_path, exc.compensation_manifest)
        print(json.dumps(exc.compensation_manifest, sort_keys=True), file=sys.stderr)
        return 1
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
