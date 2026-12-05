#!/usr/bin/env python3
"""Pure helpers for the daytime release integration branch lifecycle."""
from __future__ import annotations

import re
from typing import Any, Callable, Dict, List, Mapping, Sequence, Tuple

_PR_SUBJECT_RE = re.compile(r"\(#([1-9][0-9]*)\)")


def build_integration_protection_payload(
    required_checks: Sequence[str], *, locked: bool = False
) -> Dict[str, Any]:
    """Build the canonical protection payload for a release integration branch."""
    if not required_checks:
        raise ValueError("required_checks must not be empty")
    return {
        "required_status_checks": {
            "strict": True,
            "checks": [{"context": str(check), "app_id": 15368} for check in required_checks],
        },
        "enforce_admins": True,
        "required_pull_request_reviews": None,
        "restrictions": None,
        "required_linear_history": True,
        "allow_force_pushes": False,
        "allow_deletions": False,
        "lock_branch": bool(locked),
    }


def extract_pr_numbers_from_commits(subjects: Sequence[str]) -> List[int]:
    """Extract squash-merge PR numbers from commit subjects, preserving order."""
    numbers: List[int] = []
    for subject in subjects:
        numbers.extend(int(match.group(1)) for match in _PR_SUBJECT_RE.finditer(str(subject or "")))
    return numbers


def _commit_subject(commit: Any) -> str:
    if isinstance(commit, str):
        return commit.splitlines()[0] if commit else ""
    if isinstance(commit, Mapping):
        subject = commit.get("subject")
        if subject is not None:
            return str(subject)
        nested = commit.get("commit")
        if isinstance(nested, Mapping):
            return str(nested.get("message") or "").splitlines()[0]
    return ""


def audit_integrated_commits(
    commits: Sequence[Any],
    fetch_pr_meta: Callable[[int], Any],
    verify_evidence: Callable[[Any], Any],
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Fail-closed audit of squash commits already integrated into a release branch.

    ``fetch_pr_meta`` receives the PR number parsed from ``(#N)`` and must return
    its metadata. ``verify_evidence`` receives that metadata and may return a bool
    or ``(bool, reason)``; production callers should bind it to the strict 2/2
    AIMBA_REVIEW_EVIDENCE plus SQLite provenance verifier.
    """
    verified: List[Dict[str, Any]] = []
    unverified: List[Dict[str, Any]] = []
    for commit in commits:
        subject = _commit_subject(commit)
        numbers = extract_pr_numbers_from_commits([subject])
        if not numbers:
            unverified.append({"commit": commit, "pr_number": None, "reason": "commit subject has no (#PR) reference"})
            continue
        # Squash history is expected to be one PR per commit. Multiple references
        # are audited independently and the commit is accepted only if all pass.
        for number in numbers:
            record: Dict[str, Any] = {"commit": commit, "pr_number": number}
            try:
                meta = fetch_pr_meta(number)
                record["pr_meta"] = meta
                commit_sha = str(commit.get("sha") or "").strip() if isinstance(commit, Mapping) else ""
                merge_obj = meta.get("mergeCommit") if isinstance(meta, Mapping) else None
                merge_sha = str((merge_obj or {}).get("oid") or "").strip() if isinstance(merge_obj, Mapping) else ""
                if commit_sha and not merge_sha:
                    record["reason"] = "PR metadata is missing its squash merge commit SHA"
                    unverified.append(record)
                    continue
                if commit_sha and merge_sha != commit_sha:
                    record["reason"] = "integrated commit SHA does not match the PR squash merge commit"
                    unverified.append(record)
                    continue
                outcome = verify_evidence(meta)
                if isinstance(outcome, tuple):
                    ok = bool(outcome[0]) if outcome else False
                    reason = str(outcome[1]) if len(outcome) > 1 else "evidence rejected"
                else:
                    ok, reason = bool(outcome), "evidence rejected"
                if ok:
                    verified.append(record)
                else:
                    record["reason"] = reason
                    unverified.append(record)
            except Exception as exc:  # any lookup/verifier error is a hard audit failure
                record["reason"] = f"audit error: {exc}"
                unverified.append(record)
    return verified, unverified


def should_keep_release_branch_locked(
    branch: str,
    *,
    today_branch: str,
    next_branch: str,
    promoted_today: bool = False,
) -> bool:
    """Archive today's branch only after promotion; keep tomorrow's branch writable."""
    if branch == next_branch:
        return False
    if branch == today_branch:
        return bool(promoted_today)
    return False


def retarget_open_prs(gh: Any, old_base: str, new_base: str) -> List[int]:
    """Retarget every remaining open PR from one base branch to another."""
    if old_base == new_base:
        return []
    prs = gh.list_open_prs_by_base(old_base)
    retargeted: List[int] = []
    for pr in prs:
        number = int(pr["number"] if isinstance(pr, Mapping) else pr)
        gh.retarget_pr_base(number, new_base)
        retargeted.append(number)
    return retargeted
