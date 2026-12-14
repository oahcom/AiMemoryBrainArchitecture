#!/usr/bin/env python3
"""Read-only verification helpers for Issue #1759 claim reconciliation.

Enforces:
  - P1-01: CLAIM_RELEASED events MUST verify predecessor PR state is CLOSED (unmerged)
    before clearing an active PR binding (Fail-Closed on OPEN, MERGED, or API error).
  - P1-02: Owner decision references in post-migration verification MUST be verified
    against real read-only GitHub comment/commit evidence (author authority, approval
    decision, step/work-item binding, and SHA-256 digest for structured attestations).
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import unicodedata
from datetime import datetime
from typing import Any, Callable

APPROVED_ISSUE_RE = re.compile(r"^([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)#([1-9][0-9]*)$")
COMMENT_URL_RE = re.compile(
    r"^https://github\.com/([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)/(?:issues|pull)/([1-9][0-9]*)#issuecomment-([1-9][0-9]*)$"
)
COMMIT_URL_RE = re.compile(
    r"^https://github\.com/([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)/commit/([0-9a-f]{40})$"
)
SHA256_HEX_RE = re.compile(r"^[0-9a-f]{64}$")
DEFAULT_EXPECTED_REPO = "oahcom/AiMemoryBrainArchitecture"
DEFAULT_PROTECTED_BRANCHES = frozenset({"main"})
TRUSTED_OWNER_ASSOCIATIONS = frozenset({"OWNER"})
TRUSTED_COMMIT_PERMISSIONS = frozenset({"admin", "owner"})
_APPROVE_WORD_RE = re.compile(r"(?<![A-Za-z0-9_-])APPROVE(?:D)?(?![A-Za-z0-9_-])", re.IGNORECASE)
_DENY_WORD_RE = re.compile(
    r"(?:(?<![A-Za-z0-9_-])(?:"
    r"DO[\s_-]+NOT[\s_-]+APPROVE(?:D)?|DON'T[\s_-]+APPROVE(?:D)?|"
    r"CANNOT[\s_-]+APPROVE(?:D)?|CAN'T[\s_-]+APPROVE(?:D)?|"
    r"WILL[\s_-]+NOT[\s_-]+APPROVE(?:D)?|WON'T[\s_-]+APPROVE(?:D)?|"
    r"MUST[\s_-]+NOT[\s_-]+APPROVE(?:D)?|SHALL[\s_-]+NOT[\s_-]+APPROVE(?:D)?|"
    r"SHOULD[\s_-]+NOT[\s_-]+APPROVE(?:D)?|NEVER[\s_-]+APPROVE(?:D)?|"
    r"NOT[\s_-]+APPROVE(?:D)?|NO[\s_-]+APPROVAL|WITHOUT[\s_-]+APPROVAL|"
    r"WITHHOLD(?:ING)?[\s_-]+APPROVAL|(?:DIS|UN|NON)[\s_-]*APPROVE(?:D)?|"
    r"REQUEST[\s_-]+CHANGES|CHANGES[\s_-]+REQUESTED|REJECT|REJECTED|"
    r"DENY|DENIED|BLOCK|BLOCKED|VETO(?:ED)?"
    r")(?![A-Za-z0-9_-])|不通过|不同意|不批准|未批准|拒绝|驳回|否决)",
    re.IGNORECASE,
)


_UNICODE_DASH_EXTRA = frozenset({"\u2212", "\u2015", "\u2043", "\u00ad"})
_UNICODE_APOSTROPHES = frozenset({"\u2018", "\u2019", "\u02bc", "\u2032", "\uff07"})


def _normalize_approval_text(text: str) -> str:
    """Normalize Unicode compatibility forms, dashes, apostrophes, and format chars fail-closed."""
    nfkc = unicodedata.normalize("NFKC", text)
    out: list[str] = []
    for ch in nfkc:
        cat = unicodedata.category(ch)
        if cat == "Pd" or cat == "Cf" or ch in _UNICODE_DASH_EXTRA:
            out.append("-")
        elif ch in _UNICODE_APOSTROPHES:
            out.append("'")
        else:
            out.append(ch)
    return "".join(out)


def has_unambiguous_approval(text: str) -> bool:
    """Return True only when text contains an affirmative approval without any negation/denial."""
    if not isinstance(text, str) or not text.strip():
        return False
    normalized = _normalize_approval_text(text)
    if _DENY_WORD_RE.search(normalized):
        return False
    return bool(_APPROVE_WORD_RE.search(normalized))


def _is_positive_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def fetch_pr_state_readonly(pr_number: int, repository: str | None = None) -> str:
    """Read-only PR liveness lookup matching work_item_claim_events contract.

    Returns 'CLOSED' ONLY for closed-unmerged PRs; returns 'MERGED', 'OPEN', or 'UNAVAILABLE'.
    """
    cmd = ["gh", "pr", "view", str(pr_number), "--json", "state,mergedAt"]
    if repository:
        cmd.extend(["-R", repository])
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
    except Exception:
        return "UNAVAILABLE"
    if res.returncode != 0 or not res.stdout.strip():
        return "UNAVAILABLE"
    try:
        data = json.loads(res.stdout)
    except json.JSONDecodeError:
        return "UNAVAILABLE"
    state = str(data.get("state") or "").strip().upper()
    if state == "MERGED" or (state == "CLOSED" and data.get("mergedAt")):
        return "MERGED"
    if state in ("OPEN", "CLOSED"):
        return state
    return "UNAVAILABLE"


def default_comment_fetcher(repo: str, comment_id: int) -> dict[str, Any] | None:
    """Read-only GitHub issue comment fetch via gh api."""
    try:
        res = subprocess.run(
            ["gh", "api", f"repos/{repo}/issues/comments/{comment_id}"],
            capture_output=True,
            text=True,
            timeout=15,
        )
    except Exception:
        return None
    if res.returncode != 0 or not res.stdout.strip():
        return None
    try:
        data = json.loads(res.stdout)
    except json.JSONDecodeError:
        return None
    return data if isinstance(data, dict) else None


def default_commit_fetcher(repo: str, commit_sha: str) -> dict[str, Any] | None:
    """Read-only GitHub commit fetch via gh api."""
    try:
        res = subprocess.run(
            ["gh", "api", f"repos/{repo}/commits/{commit_sha}"],
            capture_output=True,
            text=True,
            timeout=15,
        )
    except Exception:
        return None
    if res.returncode != 0 or not res.stdout.strip():
        return None
    try:
        data = json.loads(res.stdout)
    except json.JSONDecodeError:
        return None
    return data if isinstance(data, dict) else None


def default_collaborator_permission_fetcher(repo: str, username: str) -> str | None:
    """Read-only GitHub collaborator permission lookup via gh api (Fail-Closed)."""
    if not username or not re.fullmatch(r"[A-Za-z0-9-]+", username):
        return None
    try:
        res = subprocess.run(
            ["gh", "api", f"repos/{repo}/collaborators/{username}/permission"],
            capture_output=True,
            text=True,
            timeout=15,
        )
    except Exception:
        return None
    if res.returncode != 0 or not res.stdout.strip():
        return None
    try:
        data = json.loads(res.stdout)
    except json.JSONDecodeError:
        return None
    if not isinstance(data, dict):
        return None
    perm = str(data.get("permission") or "").strip().lower()
    return perm or None


def default_commit_branch_checker(
    repo: str,
    commit_sha: str,
    protected_branches: frozenset[str] = DEFAULT_PROTECTED_BRANCHES,
) -> tuple[bool, str]:
    """Verify commit_sha is an ancestor of at least one protected branch (Fail-Closed)."""
    if not protected_branches:
        return False, "no protected branches configured"
    for branch in sorted(protected_branches):
        b = branch.strip()
        if not b:
            continue
        try:
            res = subprocess.run(
                ["gh", "api", f"repos/{repo}/compare/{b}...{commit_sha}"],
                capture_output=True,
                text=True,
                timeout=15,
            )
        except Exception:
            continue
        if res.returncode != 0 or not res.stdout.strip():
            continue
        try:
            data = json.loads(res.stdout)
        except json.JSONDecodeError:
            continue
        if isinstance(data, dict) and str(data.get("status") or "").strip().lower() in ("identical", "behind"):
            return True, b
    return False, f"commit {repo}@{commit_sha[:12]} is not in protected branch history {sorted(protected_branches)}"


def _contains_token(body: str, token: str) -> bool:
    cleaned = (token or "").strip()
    if not cleaned:
        return False
    pattern = re.compile(
        r"(?<![A-Za-z0-9_:-])" + re.escape(cleaned) + r"(?![A-Za-z0-9_-])",
        re.IGNORECASE,
    )
    return bool(pattern.search(body))


def _matches_target(body: str, step_key: str, work_item_id: str | None) -> bool:
    if not isinstance(body, str) or not body:
        return False
    if step_key and _contains_token(body, step_key):
        return True
    if work_item_id and _contains_token(body, work_item_id):
        return True
    # Also accept subject token after first ':' in step_key (e.g. 'AID-2026-500' from 'E:AID-2026-500')
    if step_key and ":" in step_key:
        subj = step_key.split(":", 1)[1].strip()
        if subj and _contains_token(body, subj):
            return True
    return False


def verify_owner_decision_evidence(
    raw_ref: Any,
    *,
    step_key: str,
    work_item_id: str | None = None,
    expected_repo: str = DEFAULT_EXPECTED_REPO,
    protected_branches: frozenset[str] = DEFAULT_PROTECTED_BRANCHES,
    comment_fetcher: Callable[[str, int], dict[str, Any] | None] | None = None,
    commit_fetcher: Callable[[str, str], dict[str, Any] | None] | None = None,
    permission_fetcher: Callable[[str, str], str | None] | None = None,
    commit_branch_checker: Callable[[str, str, frozenset[str]], tuple[bool, str]] | None = None,
    allowed_associations: frozenset[str] = TRUSTED_OWNER_ASSOCIATIONS,
    allowed_approvers: frozenset[str] | None = None,
) -> tuple[bool, str]:
    """Fail-Closed verification of Owner decision evidence against GitHub comment/commit.

    Enforces:
      - P1-01: Extracted repo MUST match ``expected_repo`` (rejects cross-repo forgery).
      - P1-02: Commit-based approvals MUST verify both commit author authority AND
        protected-branch ancestry (rejects unauthorized authors and unmerged/fork commits).
    """
    c_fetch = comment_fetcher or default_comment_fetcher
    k_fetch = commit_fetcher or default_commit_fetcher
    p_fetch = permission_fetcher or default_collaborator_permission_fetcher
    b_check = commit_branch_checker or default_commit_branch_checker
    expected_repo_norm = (expected_repo or "").strip().lower()
    if not expected_repo_norm or "/" not in expected_repo_norm:
        return False, "invalid expected_repo configuration"

    repo: str | None = None
    comment_id: int | None = None
    commit_sha: str | None = None
    expected_approver: str | None = None
    expected_sha256: str | None = None

    if isinstance(raw_ref, str):
        s = raw_ref.strip()
        m_c = COMMENT_URL_RE.fullmatch(s)
        m_k = COMMIT_URL_RE.fullmatch(s)
        if m_c:
            repo, comment_id = m_c.group(1), int(m_c.group(3))
        elif m_k:
            repo, commit_sha = m_k.group(1), m_k.group(2)
        else:
            return False, "invalid owner_decision_ref URL format"
    elif isinstance(raw_ref, dict):
        issue = raw_ref.get("issue")
        cid = raw_ref.get("comment_id")
        approver = raw_ref.get("approver")
        sha = raw_ref.get("evidence_sha256")
        m_i = APPROVED_ISSUE_RE.fullmatch(issue) if isinstance(issue, str) else None
        if not (
            m_i
            and _is_positive_int(cid)
            and isinstance(approver, str) and approver.strip()
            and isinstance(sha, str) and SHA256_HEX_RE.fullmatch(sha)
        ):
            return False, "invalid structured owner_decision_ref attestation"
        repo = m_i.group(1)
        comment_id = int(cid)
        expected_approver = approver.strip().lower()
        expected_sha256 = sha.strip().lower()
    else:
        return False, "missing or unsupported owner_decision_ref"

    if not repo or repo.strip().lower() != expected_repo_norm:
        return False, f"owner_decision_ref repository {repo!r} does not match expected repository {expected_repo!r}"

    if comment_id is not None and repo is not None:
        comment = c_fetch(repo, comment_id)
        if not isinstance(comment, dict):
            return False, f"comment {repo}#issuecomment-{comment_id} not found or unreadable"
        body = str(comment.get("body") or "")
        if not body.strip():
            return False, f"comment {repo}#issuecomment-{comment_id} has empty body"
        assoc = str(comment.get("author_association") or "").strip().upper()
        user_obj = comment.get("user")
        author = (
            str(user_obj.get("login") or "").strip().lower()
            if isinstance(user_obj, dict)
            else str(comment.get("author") or "").strip().lower()
        )
        if not author:
            return False, f"comment {repo}#issuecomment-{comment_id} missing author"
        if allowed_approvers is not None:
            authorized = author in {a.lower() for a in allowed_approvers}
        else:
            authorized = assoc in allowed_associations
        if not authorized:
            return False, f"comment author {author!r} (association={assoc!r}) is not an authorized Owner"
        if expected_approver is not None and author != expected_approver:
            return False, f"attestation approver mismatch: got {author!r}, expected {expected_approver!r}"
        if expected_sha256 is not None:
            actual_sha = hashlib.sha256(body.encode("utf-8")).hexdigest()
            if actual_sha != expected_sha256:
                return False, f"attestation evidence_sha256 mismatch: got {actual_sha}, expected {expected_sha256}"
        if not has_unambiguous_approval(body):
            return False, f"comment {repo}#issuecomment-{comment_id} lacks unambiguous APPROVE decision"
        if not _matches_target(body, step_key, work_item_id):
            return False, f"comment {repo}#issuecomment-{comment_id} does not bind step {step_key}"
        return True, "ok"

    if commit_sha is not None and repo is not None:
        commit_obj = k_fetch(repo, commit_sha)
        if not isinstance(commit_obj, dict):
            return False, f"commit {repo}@{commit_sha[:12]} not found or unreadable"
        actual_sha = str(commit_obj.get("sha") or "").strip().lower()
        if actual_sha != commit_sha.lower():
            return False, f"commit sha mismatch: got {actual_sha!r}, expected {commit_sha!r}"
        author_obj = commit_obj.get("author")
        author = (
            str(author_obj.get("login") or "").strip().lower()
            if isinstance(author_obj, dict)
            else str(commit_obj.get("author_login") or "").strip().lower()
        )
        if not author:
            return False, f"commit {repo}@{commit_sha[:12]} missing verified GitHub author"
        assoc = str(commit_obj.get("author_association") or "").strip().upper()
        if allowed_approvers is not None:
            authorized = author in {a.lower() for a in allowed_approvers}
        elif assoc in allowed_associations:
            authorized = True
        else:
            perm = p_fetch(repo, author)
            authorized = isinstance(perm, str) and perm.strip().lower() in TRUSTED_COMMIT_PERMISSIONS
        if not authorized:
            return False, f"commit author {author!r} is not an authorized Owner/approver for {repo}"
        on_protected, branch_detail = b_check(repo, commit_sha, protected_branches)
        if not on_protected:
            return False, f"commit {repo}@{commit_sha[:12]} failed protected-branch check: {branch_detail}"
        commit_inner = commit_obj.get("commit")
        msg = (
            str(commit_inner.get("message") or "")
            if isinstance(commit_inner, dict)
            else str(commit_obj.get("message") or "")
        )
        if not has_unambiguous_approval(msg):
            return False, f"commit {repo}@{commit_sha[:12]} lacks unambiguous APPROVE decision"
        if not _matches_target(msg, step_key, work_item_id):
            return False, f"commit {repo}@{commit_sha[:12]} does not bind step {step_key}"
        return True, "ok"

    return False, "unverifiable owner_decision_ref"


OWNER_DECISION_URL_RE = re.compile(
    r"^https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/(?:(?:issues|pull)/[1-9][0-9]*#issuecomment-[1-9][0-9]*|commit/[0-9a-f]{40})$"
)
AID_RE = re.compile(r"^AID-\d{4}-\d{3,}$")
EVENT_ID_RE = re.compile(r"^[0-9A-Za-z-]+$")
HEX40_RE = re.compile(r"^[0-9a-f]{40}$")
ISO_UTC_TS_FRAC_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?Z$")
EVENT_TYPES = frozenset({"RENEWED", "PR_BOUND", "CLAIM_RELEASED", "ABANDONED", "EXPIRED"})
EVENT_REQUIRED_FIELDS = (
    "work_item_id", "event_type", "actor", "created_at", "reason", "related_pr", "claim_ref_sha",
)


def _validate_owner_decision_ref(
    raw_ref: Any,
    *,
    expected_repo: str = DEFAULT_EXPECTED_REPO,
) -> str | dict[str, Any] | None:
    """Validate canonical Owner decision evidence URL or structured attestation dict."""
    expected_norm = (expected_repo or "").strip().lower()
    if not expected_norm or "/" not in expected_norm:
        return None
    if isinstance(raw_ref, str):
        s = raw_ref.strip()
        m_c = COMMENT_URL_RE.fullmatch(s)
        m_k = COMMIT_URL_RE.fullmatch(s)
        m = m_c or m_k
        if m and m.group(1).strip().lower() == expected_norm:
            return s
        return None
    if isinstance(raw_ref, dict):
        issue = raw_ref.get("issue")
        cid = raw_ref.get("comment_id")
        approver = raw_ref.get("approver")
        sha = raw_ref.get("evidence_sha256")
        m_i = APPROVED_ISSUE_RE.fullmatch(issue) if isinstance(issue, str) else None
        if (
            m_i and m_i.group(1).strip().lower() == expected_norm
            and _is_positive_int(cid)
            and isinstance(approver, str) and approver.strip()
            and isinstance(sha, str) and SHA256_HEX_RE.fullmatch(sha)
        ):
            return {
                "issue": issue.strip(),
                "comment_id": int(cid),
                "approver": approver.strip(),
                "evidence_sha256": sha.strip().lower(),
            }
    return None


def validate_claim_event(data: Any, aid: str, event_id: str, blob_spec: str, err_cls: type[Exception]) -> dict[str, Any]:
    """Validate an Authority A claim-event YAML payload (Fail-Closed)."""
    if not isinstance(data, dict):
        raise err_cls(f"A_EVENT_INVALID: {blob_spec}: not a YAML mapping")
    missing = [key for key in EVENT_REQUIRED_FIELDS if key not in data]
    if missing:
        raise err_cls(f"A_EVENT_INVALID: {blob_spec}: missing {', '.join(missing)}")
    version = data.get("schema_version", 1)
    if type(version) is not int or version not in (1, 2):
        raise err_cls(f"A_EVENT_INVALID: {blob_spec}: schema_version must be 1 or 2")
    if version == 2:
        if "issue_number" not in data:
            raise err_cls(f"A_EVENT_INVALID: {blob_spec}: v2 event missing issue_number")
        issue = data.get("issue_number")
        if issue is not None and not _is_positive_int(issue):
            raise err_cls(f"A_EVENT_INVALID: {blob_spec}: invalid v2 issue_number")
        branch = data.get("source_branch")
        if not isinstance(branch, str) or not branch.strip():
            raise err_cls(f"A_EVENT_INVALID: {blob_spec}: invalid v2 source_branch")
    if data.get("work_item_id") != aid:
        raise err_cls(f"A_EVENT_INVALID: {blob_spec}: work_item_id mismatch")
    if data.get("event_type") not in EVENT_TYPES:
        raise err_cls(f"A_EVENT_INVALID: {blob_spec}: invalid event_type")
    if not isinstance(data.get("actor"), str) or not data["actor"].strip():
        raise err_cls(f"A_EVENT_INVALID: {blob_spec}: invalid actor")
    if not isinstance(data.get("reason"), str) or not data["reason"].strip():
        raise err_cls(f"A_EVENT_INVALID: {blob_spec}: invalid reason")
    created_at = data.get("created_at")
    if not isinstance(created_at, str) or ISO_UTC_TS_FRAC_RE.fullmatch(created_at) is None:
        raise err_cls(f"A_EVENT_INVALID: {blob_spec}: invalid created_at")
    try:
        datetime.fromisoformat(created_at.replace("Z", "+00:00"))
    except ValueError as exc:
        raise err_cls(f"A_EVENT_INVALID: {blob_spec}: unparseable created_at") from exc
    if not _is_positive_int(data.get("related_pr")):
        raise err_cls(f"A_EVENT_INVALID: {blob_spec}: related_pr must be positive int")
    claim_ref_sha = data.get("claim_ref_sha")
    if not isinstance(claim_ref_sha, str) or HEX40_RE.fullmatch(claim_ref_sha) is None:
        raise err_cls(f"A_EVENT_INVALID: {blob_spec}: invalid claim_ref_sha")
    if data.get("event_id", event_id) != event_id:
        raise err_cls(f"A_EVENT_INVALID: {blob_spec}: event_id mismatch")
    if "repository" in data and (not isinstance(data["repository"], str) or not data["repository"].strip()):
        raise err_cls(f"A_EVENT_INVALID: {blob_spec}: invalid repository")
    return data


