"""Controlled serial automerge engine for release/* fast-track PRs."""

from __future__ import annotations

import argparse
import base64
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import hmac
import json
import os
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

from scripts.ci.fast_track.owner_ack_models import (
    VERDICT_PROVENANCE_ALGORITHM,
    VERDICT_PROVENANCE_ISSUER,
    compute_verdict_hmac,
)
from scripts.ci.fast_track.receipt_signer import (
    FastTrackReceipt,
    RELEASE_BRANCH_RE,
    ReceiptValidationError,
    SHA40_RE,
    _validate_owner_coverage,
    format_utc_timestamp,
    sign_fast_track_receipt,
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
        _, ref_resp = self._request(
            "POST",
            f"/repos/{repo}/git/refs",
            body={
                "ref": f"refs/{short_ref}",
                "sha": commit_sha,
            },
        )
        return ref_resp.get("object", {}).get("sha", commit_sha)


def _extract_label_names(raw_labels: Sequence[Any]) -> set[str]:
    names: set[str] = set()
    for item in raw_labels:
        if isinstance(item, str):
            names.add(item.strip().lower())
        elif isinstance(item, Mapping) and isinstance(item.get("name"), str):
            names.add(item["name"].strip().lower())
    return names


ACK_MAX_TTL_HOURS = 168
ACK_CLOCK_SKEW = timedelta(minutes=5)
VERDICT_PROVENANCE_MAX_TTL_HOURS = 24
VERDICT_PROVENANCE_CLOCK_SKEW = ACK_CLOCK_SKEW


def _parse_utc_iso(value: Any, code: str, field_name: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise AutomergeError(code, f"{field_name} must be a non-empty UTC ISO-8601 timestamp.")
    raw = value.strip()
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(raw)
    except ValueError as exc:
        raise AutomergeError(code, f"Invalid {field_name} timestamp {value!r}.") from exc
    if parsed.tzinfo is None:
        raise AutomergeError(code, f"{field_name} timestamp {value!r} must include timezone.")
    return parsed.astimezone(timezone.utc)


def validate_ack_verdict(
    verdict: Mapping[str, Any],
    *,
    expected_repo: str | None = None,
    expected_pr_number: int | None = None,
    expected_base_branch: str | None = None,
    expected_base_sha: str | None = None,
    hmac_secret: bytes | str | None = None,
    now: datetime | None = None,
) -> str:
    """Validate fast_track_ack_verdict.v1 with provenance HMAC, ACK TTL, and base_sha binding."""
    if not isinstance(verdict, Mapping):
        raise AutomergeError("INVALID_VERDICT", "Verdict must be a mapping.")
    if verdict.get("schema_version") != ACK_VERDICT_SCHEMA_VERSION:
        raise AutomergeError(
            "INVALID_VERDICT_SCHEMA",
            f"Expected schema_version={ACK_VERDICT_SCHEMA_VERSION!r}, got {verdict.get('schema_version')!r}.",
        )
    if (
        verdict.get("fast_track_eligible") is not True
        or verdict.get("eligible") is False
        or verdict.get("fast_track_status") == "FALLBACK_TO_TRAIN_STRICT_REVIEW"
    ):
        raise AutomergeError(
            "VERDICT_NOT_ELIGIBLE",
            "fast_track_eligible must be strictly True and not fallback to strict review.",
        )
    if verdict.get("requires_strict_owner_review") is True:
        raise AutomergeError(
            "STRICT_OWNER_REVIEW_REQUIRED",
            "Verdict requires strict owner review and cannot be fast-track merged.",
        )
    verdict_repo = verdict.get("repo")
    if not isinstance(verdict_repo, str) or not verdict_repo.strip():
        raise AutomergeError(
            "INVALID_VERDICT_REPO",
            "Verdict repo must be a non-empty owner/name string.",
        )
    if expected_repo is not None and verdict_repo.strip() != expected_repo.strip():
        raise AutomergeError(
            "VERDICT_REPO_MISMATCH",
            f"Verdict repo {verdict_repo!r} does not match expected repo {expected_repo!r}.",
        )
    verdict_pr_number = verdict.get("pr_number")
    if isinstance(verdict_pr_number, bool) or not isinstance(verdict_pr_number, int) or verdict_pr_number <= 0:
        raise AutomergeError(
            "INVALID_VERDICT_PR_NUMBER",
            f"Verdict pr_number must be a positive integer, got {verdict_pr_number!r}.",
        )
    if expected_pr_number is not None and verdict_pr_number != expected_pr_number:
        raise AutomergeError(
            "VERDICT_PR_NUMBER_MISMATCH",
            f"Verdict pr_number {verdict_pr_number!r} does not match expected pr_number {expected_pr_number!r}.",
        )
    verdict_base_branch = verdict.get("base_branch")
    if not isinstance(verdict_base_branch, str) or not RELEASE_BRANCH_RE.fullmatch(verdict_base_branch):
        raise AutomergeError(
            "INVALID_BASE_BRANCH",
            f"Verdict base_branch {verdict_base_branch!r} does not match ^release/\\d{{4}}-\\d{{2}}-\\d{{2}}$.",
        )
    if expected_base_branch is not None and verdict_base_branch != expected_base_branch:
        raise AutomergeError(
            "VERDICT_BASE_BRANCH_MISMATCH",
            f"Verdict base_branch {verdict_base_branch!r} does not match expected base_branch {expected_base_branch!r}.",
        )
    head_sha = verdict.get("head_sha")
    if not isinstance(head_sha, str) or not SHA40_RE.fullmatch(head_sha):
        raise AutomergeError(
            "INVALID_HEAD_SHA",
            f"Verdict head_sha must be an exact 40-char hex SHA, got {head_sha!r}.",
        )
    verdict_base_sha = verdict.get("base_sha")
    if not isinstance(verdict_base_sha, str) or not SHA40_RE.fullmatch(verdict_base_sha):
        raise AutomergeError(
            "INVALID_VERDICT_BASE_SHA",
            f"Verdict base_sha must be an exact 40-char hex SHA, got {verdict_base_sha!r}.",
        )
    if expected_base_sha is not None and verdict_base_sha.lower() != expected_base_sha.lower():
        raise AutomergeError(
            "L07_BASE_SHA_STALE",
            f"Verdict base_sha {verdict_base_sha!r} does not match live PR base_sha {expected_base_sha!r}.",
        )

    signed_at_dt: datetime | None = None
    if hmac_secret is not None:
        prov = verdict.get("verdict_provenance")
        if not isinstance(prov, Mapping):
            raise AutomergeError(
                "INVALID_VERDICT_PROVENANCE",
                "Verdict is missing required HMAC verdict_provenance block.",
            )
        if prov.get("algorithm") != VERDICT_PROVENANCE_ALGORITHM:
            raise AutomergeError(
                "INVALID_VERDICT_PROVENANCE",
                f"Unsupported verdict provenance algorithm {prov.get('algorithm')!r}.",
            )
        issuer = prov.get("issuer")
        if issuer != VERDICT_PROVENANCE_ISSUER:
            raise AutomergeError(
                "INVALID_VERDICT_PROVENANCE",
                f"Untrusted verdict provenance issuer {issuer!r}; expected {VERDICT_PROVENANCE_ISSUER!r}.",
            )
        signed_at = prov.get("signed_at")
        signed_at_dt = _parse_utc_iso(
            signed_at, "INVALID_VERDICT_PROVENANCE", "verdict_provenance.signed_at"
        )
        sig = prov.get("signature")
        if not isinstance(sig, str) or len(sig) != 64:
            raise AutomergeError(
                "INVALID_VERDICT_PROVENANCE",
                "Verdict provenance signature must be a 64-char hex HMAC-SHA256 digest.",
            )
        try:
            expected_sig = compute_verdict_hmac(
                verdict,
                hmac_secret,
                algorithm=prov["algorithm"],
                issuer=issuer,
                signed_at=signed_at,
            )
        except ValueError as exc:
            raise AutomergeError("INVALID_VERDICT_PROVENANCE", str(exc)) from exc
        if not hmac.compare_digest(sig.lower(), expected_sig.lower()):
            raise AutomergeError(
                "FORGED_VERDICT_SIGNATURE",
                "Verdict provenance HMAC-SHA256 signature verification failed.",
            )

    try:
        _validate_owner_coverage(
            verdict.get("required_owners", ()),
            verdict.get("acks", ()),
            head_sha,
        )
    except ReceiptValidationError as exc:
        raise AutomergeError("INVALID_ACK_VERDICT", str(exc)) from exc

    raw_ttl = verdict.get("ack_ttl_hours", ACK_MAX_TTL_HOURS)
    if isinstance(raw_ttl, bool) or not isinstance(raw_ttl, int) or raw_ttl <= 0 or raw_ttl > ACK_MAX_TTL_HOURS:
        raise AutomergeError(
            "INVALID_ACK_TTL_HOURS",
            f"Verdict ack_ttl_hours must be an integer in 1..{ACK_MAX_TTL_HOURS}, got {raw_ttl!r}.",
        )
    eval_now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    max_age = timedelta(hours=raw_ttl)
    if signed_at_dt is not None:
        if signed_at_dt > eval_now + VERDICT_PROVENANCE_CLOCK_SKEW:
            raise AutomergeError(
                "VERDICT_PROVENANCE_SIGNED_AT_IN_FUTURE",
                f"Verdict provenance signed_at {signed_at_dt.isoformat()!r} exceeds allowed clock skew.",
            )
        verdict_max_age = min(max_age, timedelta(hours=VERDICT_PROVENANCE_MAX_TTL_HOURS))
        if eval_now - signed_at_dt > verdict_max_age:
            raise AutomergeError(
                "VERDICT_PROVENANCE_TTL_EXPIRED",
                f"Verdict provenance signed_at {signed_at_dt.isoformat()!r} expired (age > {verdict_max_age}).",
            )
    for ack in verdict.get("acks", ()):
        if not isinstance(ack, Mapping):
            continue
        ack_dt = _parse_utc_iso(ack.get("ack_timestamp"), "INVALID_ACK_TIMESTAMP", "ack.ack_timestamp")
        if ack_dt > eval_now + ACK_CLOCK_SKEW:
            raise AutomergeError(
                "ACK_TIMESTAMP_IN_FUTURE",
                f"ACK timestamp {ack.get('ack_timestamp')!r} exceeds allowed clock skew.",
            )
        if eval_now - ack_dt > max_age:
            raise AutomergeError(
                "L07_ACK_TTL_EXPIRED",
                f"ACK for owner {ack.get('owner')!r} expired (age > {raw_ttl}h).",
            )
    return head_sha.lower()


def validate_required_ci_checks(check_runs: Sequence[Mapping[str, Any]]) -> None:
    """Enforce Fail-Closed COMPLETED + SUCCESS for all 8 required CI checks."""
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
        if status != "COMPLETED" or conclusion != "SUCCESS":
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
    expected_pr_number: int | None = None,
) -> tuple[str, str]:
    """Validate PR draft status, mergeability, labels, base branch, and head SHA."""
    pr_number_raw = pr.get("number")
    if expected_pr_number is not None:
        if isinstance(pr_number_raw, bool) or not isinstance(pr_number_raw, int) or pr_number_raw != expected_pr_number:
            raise AutomergeError(
                "PR_NUMBER_MISMATCH",
                f"PR number {pr_number_raw!r} does not match expected pr_number {expected_pr_number!r}.",
            )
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


def build_receipt_ref(pr_number: int, head_sha: str) -> str:
    """Return the protected Git Ref path for a fast-track receipt."""
    return f"refs/fast-track/receipts/{pr_number}-{head_sha.lower()}"


def execute_serial_automerge(
    *,
    transport: FastTrackTransport,
    repo: str,
    pr_number: int,
    verdict: Mapping[str, Any],
    hmac_secret: bytes | str,
    worker_session_id: str,
    automerge_actor_id: str,
    base_branch: str | None = None,
    now: datetime | None = None,
    ttl_seconds: int = DEFAULT_RECEIPT_TTL_SECONDS,
) -> AutomergeResult:
    """Execute fail-closed verification, CAS squash merge, and receipt ref persistence."""
    if not isinstance(automerge_actor_id, str) or not automerge_actor_id.strip().isdigit():
        raise AutomergeError(
            "INVALID_AUTOMERGE_ACTOR_ID",
            f"automerge_actor_id must be a numeric GitHub actor ID, got {automerge_actor_id!r}.",
        )
    if base_branch is not None and (not isinstance(base_branch, str) or not RELEASE_BRANCH_RE.fullmatch(base_branch)):
        raise AutomergeError(
            "INVALID_BASE_BRANCH",
            f"Expected base_branch {base_branch!r} must match ^release/\\d{{4}}-\\d{{2}}-\\d{{2}}$.",
        )
    verified_head_sha = validate_ack_verdict(
        verdict,
        expected_repo=repo,
        expected_pr_number=pr_number,
        expected_base_branch=base_branch,
        hmac_secret=hmac_secret,
        now=now,
    )
    verdict_base_branch = str(verdict["base_branch"])
    verdict_base_sha = str(verdict["base_sha"]).lower()

    pr = transport.get_pull_request(repo, pr_number)
    resolved_base_branch, base_sha = validate_pr_state(
        pr,
        expected_head_sha=verified_head_sha,
        expected_base_branch=verdict_base_branch,
        expected_pr_number=pr_number,
    )
    if base_sha.lower() != verdict_base_sha:
        raise AutomergeError(
            "L07_BASE_SHA_STALE",
            f"PR base_sha {base_sha!r} drifted from verified verdict base_sha {verdict_base_sha!r}.",
        )

    check_runs = transport.list_check_runs(repo, verified_head_sha)
    validate_required_ci_checks(check_runs)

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

    expected_patch_id = transport.compute_expected_patch_id(
        repo,
        pr_number,
        base_sha=base_sha,
        head_sha=verified_head_sha,
    )

    issued_dt = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    expires_dt = issued_dt + timedelta(seconds=ttl_seconds)

    required_owners = verdict.get("required_owners", ())
    acks = verdict.get("acks", ())

    receipt = sign_fast_track_receipt(
        secret=hmac_secret,
        repo=repo,
        base_branch=resolved_base_branch,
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
    receipt_commit_sha = transport.persist_receipt_ref(
        repo,
        ref_name=receipt_ref,
        receipt_json=receipt.to_json(),
        commit_message=f"fast-track receipt PR #{pr_number} ({verified_head_sha[:12]})",
    )

    return AutomergeResult(
        repo=repo,
        pr_number=pr_number,
        base_branch=resolved_base_branch,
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
    parser.add_argument("--base-branch", default=None, help="Expected target release/* branch (release/YYYY-MM-DD).")
    parser.add_argument("--verdict-path", required=True, help="Path to fast_track_ack_verdict.v1 JSON file.")
    parser.add_argument("--worker-session-id", required=True, help="Worker session identifier.")
    parser.add_argument("--automerge-actor-id", required=True, help="Automerge actor identifier.")
    parser.add_argument("--ttl-seconds", type=int, default=DEFAULT_RECEIPT_TTL_SECONDS, help="Receipt TTL in seconds.")
    args = parser.parse_args(argv)
    if not args.automerge_actor_id.strip().isdigit():
        parser.error("--automerge-actor-id must be a numeric GitHub actor ID (e.g. 41898282).")

    github_token = os.environ.get("GITHUB_TOKEN", "")
    hmac_secret = (
        os.environ.get("FAST_TRACK_HMAC_SECRET")
        or os.environ.get("FAST_TRACK_RECEIPT_HMAC_SECRET", "")
    ).strip()
    with open(args.verdict_path, "r", encoding="utf-8") as fh:
        verdict = json.load(fh)

    transport = GitHubRestTransport(token=github_token)
    result = execute_serial_automerge(
        transport=transport,
        repo=args.repo,
        pr_number=args.pr_number,
        verdict=verdict,
        hmac_secret=hmac_secret,
        worker_session_id=args.worker_session_id,
        automerge_actor_id=args.automerge_actor_id.strip(),
        base_branch=args.base_branch,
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
