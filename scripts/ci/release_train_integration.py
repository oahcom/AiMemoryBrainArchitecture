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



def fetch_release_branch(
    fetch_refspec: Callable[[str], Any],
    verify_ref: Callable[[str], str],
    branch: str,
) -> str:
    """Fetch a release branch into an explicit remote-tracking ref and verify it."""
    ref = f"refs/remotes/origin/{branch}"
    fetch_refspec(f"refs/heads/{branch}:{ref}")
    sha = str(verify_ref(ref) or "").strip()
    if not sha:
        raise RuntimeError(f"Fetched release branch ref is missing: {ref}")
    return sha


def replay_verified_commits(
    verified: Sequence[Mapping[str, Any]],
    run_git: Callable[[Sequence[str]], Any],
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Cherry-pick audited commits in order; isolate conflicts and keep later commits eligible."""
    replayed: List[Dict[str, Any]] = []
    ejected: List[Dict[str, Any]] = []
    for item in verified:
        commit = item.get("commit")
        sha = str(commit.get("sha") or "").strip() if isinstance(commit, Mapping) else ""
        number = item.get("pr_number")
        if not sha:
            ejected.append({"number": number, "reason": "verified commit has no SHA"})
            continue
        proc = run_git([
            "-c", "user.name=aimba-release-train",
            "-c", "user.email=release-train@aimba.local",
            "cherry-pick", "--no-edit", sha,
        ])
        if getattr(proc, "returncode", 1) == 0:
            replayed.append(dict(item))
            continue
        run_git(["cherry-pick", "--abort"])
        ejected.append({
            "number": number,
            "commit": sha,
            "reason": "cherry_pick_conflict_after_main_hotfix",
        })
    return replayed, ejected

def initialize_staging_branch(
    staging_branch: str,
    main_sha: str,
    verified: Sequence[Mapping[str, Any]],
    run_git: Callable[[Sequence[str]], Any],
) -> Tuple[str, List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Always anchor staging at main; replay only commits that passed the audit."""
    checkout = run_git(["checkout", "-B", staging_branch, main_sha])
    if getattr(checkout, "returncode", 1) != 0:
        raise RuntimeError(f"Could not initialize {staging_branch} at main {main_sha}")
    replayed, ejected = replay_verified_commits(verified, run_git)
    head = run_git(["rev-parse", "HEAD"])
    if getattr(head, "returncode", 1) != 0:
        raise RuntimeError(f"Could not resolve staging HEAD for {staging_branch}")
    return str(head.stdout).strip(), replayed, ejected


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


def sync_release_branch_to_main(
    gh: Any,
    branch: str,
    *,
    locked: bool = False,
    base_branch: str = "main",
) -> Dict[str, Any]:
    """Safely fast-forward an unlocked release branch when it is behind main."""
    if locked:
        return {
            "branch": branch,
            "status": "skipped_locked",
            "fast_forwarded": False,
            "warning": None,
        }

    comparison = gh.compare_branches(branch, base_branch)
    if not isinstance(comparison, dict):
        raise RuntimeError(f"Invalid comparison response for branch {branch}")

    status = comparison.get("status")
    ahead_by = comparison.get("ahead_by")
    behind_by = comparison.get("behind_by")

    if status == "identical":
        return {
            "branch": branch,
            "status": "up_to_date",
            "fast_forwarded": False,
            "warning": None,
        }

    if status == "ahead" and behind_by == 0 and isinstance(ahead_by, int) and ahead_by > 0:
        commits = comparison.get("commits") or []
        target_sha = ""
        if commits and isinstance(commits[-1], Mapping):
            target_sha = str(commits[-1].get("sha") or "").strip()
        if not target_sha:
            target_sha = str(gh.get_branch_sha(base_branch) or "").strip()
        if not target_sha:
            raise RuntimeError(f"Unable to resolve target SHA for {base_branch}")
        gh.fast_forward_branch(branch, target_sha)
        return {
            "branch": branch,
            "status": "fast_forwarded",
            "fast_forwarded": True,
            "target_sha": target_sha,
            "warning": None,
        }

    if status == "behind" and ahead_by == 0 and isinstance(behind_by, int) and behind_by > 0:
        return {
            "branch": branch,
            "status": "ahead_of_main",
            "fast_forwarded": False,
            "warning": None,
        }

    if status == "diverged" or (
        isinstance(ahead_by, int)
        and isinstance(behind_by, int)
        and ahead_by > 0
        and behind_by > 0
    ):
        warning = (
            f"{branch} diverged from {base_branch} "
            f"(ahead_by={ahead_by}, behind_by={behind_by}); "
            "manual/train reconciliation is required; no force-push attempted"
        )
        return {
            "branch": branch,
            "status": "diverged_warning",
            "fast_forwarded": False,
            "warning": warning,
        }

    raise RuntimeError(
        f"Unexpected comparison state for {branch} against {base_branch}: "
        f"status={status!r}, ahead_by={ahead_by!r}, behind_by={behind_by!r}"
    )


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
