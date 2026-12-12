"""Transport and error primitives for the release/* fast-track serial automerge engine."""

from __future__ import annotations

import base64
from dataclasses import dataclass
import json
from pathlib import Path
import subprocess
import sys
from typing import Any, Mapping, Protocol, Sequence
import urllib.error
import urllib.request

if __package__ in (None, ""):
    _REPO_ROOT = Path(__file__).resolve().parents[3]
    if str(_REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(_REPO_ROOT))

from scripts.ci.fast_track.receipt_signer import FastTrackReceipt, SHA40_RE

MAX_API_PAGES = 20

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
