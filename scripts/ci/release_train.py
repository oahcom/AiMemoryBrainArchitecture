#!/usr/bin/env python3
"""Daily Release Train for oahcom/AiMemoryBrainArchitecture.

Lifecycle (22:00 CST daily):
1. Acquire exclusive local POSIX flock so two release trains can never overlap.
2. Keep `main` and `release` locked (`lock_branch=True`) throughout the release window;
   only unlock a branch for the brief ~1s git push and unconditionally re-lock in `finally`.
3. Reset `release` to current `origin/main` (`last_good_sha`).
4. For each OPEN, non-Draft PR targeting `main` with label `ready-for-release` (oldest first):
   - Verify all 6 required checks are SUCCESS on PR HEAD.
   - Attempt `git merge --no-ff <pr_head_sha>` onto `last_good_sha`.
   - On conflict: abort merge, eject PR (remove `ready-for-release`, add `release-ejected`, comment).
   - On clean merge: push to `release`, wait for all 6 required checks on `release` HEAD.
   - On 6/6 SUCCESS: advance `last_good_sha = candidate_sha`.
   - On failure/timeout: revert `release` back to `last_good_sha`, eject PR, continue.
5. After all candidates are processed, if `last_good_sha != main_sha`:
   - Fast-forward `main` to `last_good_sha` (NEVER `--force`), immediately re-locking `main`.
"""
from __future__ import annotations

import argparse
import contextlib
import fcntl
import json
import os
import subprocess
import tempfile
import time
import urllib.parse
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Dict, Iterator, List, Optional, Sequence, Tuple

REQUIRED_CHECKS: Tuple[str, ...] = (
    "BMCP conformance suite (hard gate)",
    "GOV-DOC-001 structural checks",
    "Test reachability",
    "rust-workspace-test",
    "rt-gates",
    "crate-layering",
)

READY_LABEL = "ready-for-release"

CST = timezone(timedelta(hours=8))


def daily_release_branches(now: Optional[datetime] = None) -> Tuple[str, str]:
    """Return (today_release_branch, next_release_branch) in CST (UTC+8)."""
    cur = (now or datetime.now(CST)).astimezone(CST)
    nxt = cur + timedelta(days=1)
    return f"release/{cur.strftime('%Y-%m-%d')}", f"release/{nxt.strftime('%Y-%m-%d')}"

EJECTED_LABEL = "release-ejected"


@dataclass
class CandidatePR:
    number: int
    title: str
    head_sha: str
    created_at: str
    is_draft: bool
    labels: List[str]
    checks: Dict[str, str] = field(default_factory=dict)


def evaluate_checks(check_runs: Sequence[Dict[str, Any]], required: Sequence[str] = REQUIRED_CHECKS) -> Tuple[str, List[str]]:
    """Return ('SUCCESS' | 'PENDING' | 'FAILURE', details).

    Uses the latest completed or in-progress run per required check name.
    """
    latest: Dict[str, Tuple[str, str]] = {}
    for run in check_runs or []:
        name = run.get("name") or ""
        if name not in required:
            continue
        status = (run.get("status") or "").lower()
        conclusion = (run.get("conclusion") or "").lower()
        # Keep the latest entry in list order (or prefer completed success/failure over queued if same name)
        latest[name] = (status, conclusion)

    missing_or_pending: List[str] = []
    failed: List[str] = []
    for req in required:
        if req not in latest:
            missing_or_pending.append(f"{req}:missing")
            continue
        status, conclusion = latest[req]
        if status != "completed":
            missing_or_pending.append(f"{req}:{status or 'pending'}")
        elif conclusion != "success":
            failed.append(f"{req}:{conclusion or 'unknown'}")

    if failed:
        return "FAILURE", failed
    if missing_or_pending:
        return "PENDING", missing_or_pending
    return "SUCCESS", []


def select_eligible_prs(prs: Sequence[CandidatePR], required: Sequence[str] = REQUIRED_CHECKS) -> Tuple[List[CandidatePR], List[Tuple[int, str]]]:
    """Filter non-draft PRs with ready-for-release and 6/6 green checks, sorted oldest first."""
    eligible: List[CandidatePR] = []
    skipped: List[Tuple[int, str]] = []
    for pr in sorted(prs, key=lambda p: (p.created_at, p.number)):
        if pr.is_draft:
            skipped.append((pr.number, "draft"))
            continue
        if READY_LABEL not in pr.labels:
            skipped.append((pr.number, f"missing label {READY_LABEL}"))
            continue
        missing_or_bad = [r for r in required if (pr.checks.get(r) or "").lower() != "success"]
        if missing_or_bad:
            skipped.append((pr.number, "pr head checks not all green: " + ", ".join(missing_or_bad)))
            continue
        eligible.append(pr)
    return eligible, skipped


class GitHubCLI:
    def __init__(self, repo: str, dry_run: bool = False) -> None:
        self.repo = repo
        self.dry_run = dry_run

    def _run(self, args: Sequence[str], *, input_text: Optional[str] = None, cwd: Optional[str] = None) -> str:
        proc = subprocess.run(
            list(args),
            input=input_text,
            text=True,
            capture_output=True,
            cwd=cwd,
        )
        if proc.returncode != 0:
            raise RuntimeError(f"Command failed ({proc.returncode}): {' '.join(args)}\n{proc.stderr.strip()}")
        return proc.stdout

    def ensure_branch(self, branch: str, sha: str) -> None:
        if self.dry_run:
            return
        check = subprocess.run(
            ["gh", "api", f"repos/{self.repo}/git/ref/heads/{branch}"],
            text=True,
            capture_output=True,
        )
        if check.returncode != 0:
            self._run([
                "gh", "api", "-X", "POST", f"repos/{self.repo}/git/refs",
                "-f", f"ref=refs/heads/{branch}",
                "-f", f"sha={sha}",
            ])

    def protect_and_lock_release_branch(self, branch: str) -> None:
        if self.dry_run:
            return
        payload = {
            "required_status_checks": None,
            "enforce_admins": True,
            "required_pull_request_reviews": None,
            "restrictions": None,
            "required_linear_history": False,
            "allow_force_pushes": False,
            "allow_deletions": False,
            "block_creations": False,
            "required_conversation_resolution": False,
            "lock_branch": True,
            "allow_fork_syncing": False,
        }
        self._run(
            ["gh", "api", "-X", "PUT", f"repos/{self.repo}/branches/{urllib.parse.quote(branch, safe='')}/protection", "--input", "-"],
            input_text=json.dumps(payload),
        )

    def get_branch_protection(self, branch: str) -> Dict[str, Any]:
        out = self._run(["gh", "api", f"repos/{self.repo}/branches/{urllib.parse.quote(branch, safe='')}/protection"])
        return json.loads(out)

    def set_branch_lock(self, branch: str, locked: bool) -> None:
        if self.dry_run:
            return
        cur = self.get_branch_protection(branch)
        rsc = cur.get("required_status_checks")
        payload: Dict[str, Any] = {
            "required_status_checks": (
                {"strict": bool(rsc.get("strict", False)), "checks": rsc.get("checks", [])}
                if rsc
                else None
            ),
            "enforce_admins": bool((cur.get("enforce_admins") or {}).get("enabled", True)),
            "required_pull_request_reviews": None,
            "restrictions": None,
            "required_linear_history": bool((cur.get("required_linear_history") or {}).get("enabled", False)),
            "allow_force_pushes": bool((cur.get("allow_force_pushes") or {}).get("enabled", False)),
            "allow_deletions": bool((cur.get("allow_deletions") or {}).get("enabled", False)),
            "block_creations": bool((cur.get("block_creations") or {}).get("enabled", False)),
            "required_conversation_resolution": bool((cur.get("required_conversation_resolution") or {}).get("enabled", False)),
            "lock_branch": locked,
            "allow_fork_syncing": bool((cur.get("allow_fork_syncing") or {}).get("enabled", False)),
        }
        self._run(
            ["gh", "api", "-X", "PUT", f"repos/{self.repo}/branches/{urllib.parse.quote(branch, safe='')}/protection", "--input", "-"],
            input_text=json.dumps(payload),
        )

    def set_branch_force_push(self, branch: str, allow_force: bool, locked: bool) -> None:
        if self.dry_run:
            return
        cur = self.get_branch_protection(branch)
        rsc = cur.get("required_status_checks")
        payload: Dict[str, Any] = {
            "required_status_checks": (
                {"strict": bool(rsc.get("strict", False)), "checks": rsc.get("checks", [])}
                if rsc
                else None
            ),
            "enforce_admins": bool((cur.get("enforce_admins") or {}).get("enabled", True)),
            "required_pull_request_reviews": None,
            "restrictions": None,
            "required_linear_history": bool((cur.get("required_linear_history") or {}).get("enabled", False)),
            "allow_force_pushes": allow_force,
            "allow_deletions": bool((cur.get("allow_deletions") or {}).get("enabled", False)),
            "block_creations": bool((cur.get("block_creations") or {}).get("enabled", False)),
            "required_conversation_resolution": bool((cur.get("required_conversation_resolution") or {}).get("enabled", False)),
            "lock_branch": locked,
            "allow_fork_syncing": bool((cur.get("allow_fork_syncing") or {}).get("enabled", False)),
        }
        self._run(
            ["gh", "api", "-X", "PUT", f"repos/{self.repo}/branches/{urllib.parse.quote(branch, safe='')}/protection", "--input", "-"],
            input_text=json.dumps(payload),
        )

    @contextlib.contextmanager
    def brief_unlock(self, branch: str, *, allow_force_push: bool = False) -> Iterator[None]:
        if self.dry_run:
            yield
            return
        if allow_force_push:
            self.set_branch_force_push(branch, allow_force=True, locked=False)
        else:
            self.set_branch_lock(branch, locked=False)
        try:
            yield
        finally:
            if allow_force_push:
                self.set_branch_force_push(branch, allow_force=False, locked=True)
            else:
                self.set_branch_lock(branch, locked=True)

    def list_ready_prs(self) -> List[CandidatePR]:
        out = self._run([
            "gh", "pr", "list", "-R", self.repo,
            "--base", "main",
            "--state", "open",
            "--label", READY_LABEL,
            "--limit", "100",
            "--json", "number,title,headRefOid,createdAt,isDraft,labels,statusCheckRollup",
        ])
        raw = json.loads(out)
        result: List[CandidatePR] = []
        for item in raw:
            checks: Dict[str, str] = {}
            for c in item.get("statusCheckRollup") or []:
                name = c.get("name") or ""
                if name:
                    checks[name] = (c.get("conclusion") or "").lower()
            result.append(
                CandidatePR(
                    number=int(item["number"]),
                    title=str(item.get("title") or ""),
                    head_sha=str(item["headRefOid"]),
                    created_at=str(item.get("createdAt") or ""),
                    is_draft=bool(item.get("isDraft", False)),
                    labels=[lb.get("name", "") for lb in (item.get("labels") or [])],
                    checks=checks,
                )
            )
        return result

    def get_check_runs(self, sha: str) -> List[Dict[str, Any]]:
        out = self._run(["gh", "api", f"repos/{self.repo}/commits/{sha}/check-runs?per_page=100"])
        return json.loads(out).get("check_runs", [])

    def eject_pr(self, pr_number: int, reason: str) -> None:
        if self.dry_run:
            return
        self._run(
            ["gh", "api", "-X", "DELETE", f"repos/{self.repo}/issues/{pr_number}/labels/{READY_LABEL}"],
        )
        self._run(
            ["gh", "api", "-X", "POST", f"repos/{self.repo}/issues/{pr_number}/labels", "--input", "-"],
            input_text=json.dumps({"labels": [EJECTED_LABEL]}),
        )
        self._run(
            ["gh", "api", "-X", "POST", f"repos/{self.repo}/issues/{pr_number}/comments", "--input", "-"],
            input_text=json.dumps({
                "body": f"**[Release Train Ejected]** Removed `{READY_LABEL}` and reverted `release` cleanly (main untouched).\n\nReason: {reason}"
            }),
        )


def wait_for_required_checks(
    fetch_runs: Callable[[str], List[Dict[str, Any]]],
    sha: str,
    *,
    timeout_seconds: int = 2700,
    poll_interval_seconds: int = 20,
    sleep_fn: Callable[[float], None] = time.sleep,
    clock_fn: Callable[[], float] = time.monotonic,
) -> Tuple[bool, List[str]]:
    deadline = clock_fn() + timeout_seconds
    last_details: List[str] = []
    while True:
        runs = fetch_runs(sha)
        state, details = evaluate_checks(runs)
        last_details = details
        if state == "SUCCESS":
            return True, []
        if state == "FAILURE":
            return False, details
        if clock_fn() >= deadline:
            return False, [f"timeout after {timeout_seconds}s: " + ", ".join(last_details)]
        sleep_fn(poll_interval_seconds)


def run_release_train(
    repo: str,
    *,
    dry_run: bool = False,
    lock_file: str = "/var/lib/aimba/release-train.lock",
    timeout_per_pr: int = 2700,
) -> Dict[str, Any]:
    lock_path = Path(lock_file)
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with open(lock_path, "w", encoding="utf-8") as lf:
        try:
            fcntl.flock(lf.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise RuntimeError(f"Another release train is already running ({lock_file})") from exc

        today_branch, next_branch = daily_release_branches()
        gh = GitHubCLI(repo, dry_run=dry_run)
        prs = gh.list_ready_prs()
        eligible, skipped = select_eligible_prs(prs)

        if dry_run:
            return {
                "mode": "dry_run",
                "repo": repo,
                "today_branch": today_branch,
                "next_branch": next_branch,
                "eligible_prs": [p.number for p in eligible],
                "skipped_prs": [{"number": n, "reason": r} for n, r in skipped],
            }

        # Enforce freeze on main before starting.
        gh.set_branch_lock("main", True)

        accepted: List[int] = []
        ejected: List[Dict[str, Any]] = []
        with tempfile.TemporaryDirectory(prefix="aimba-release-train-") as tmpdir:
            repo_url = f"https://github.com/{repo}.git"
            gh._run(["git", "clone", "--no-tags", "--branch", "main", repo_url, tmpdir])
            gh._run(["git", "config", "user.name", "aimba-release-train"], cwd=tmpdir)
            gh._run(["git", "config", "user.email", "release-train@aimba.local"], cwd=tmpdir)

            main_sha = gh._run(["git", "rev-parse", "HEAD"], cwd=tmpdir).strip()
            last_good_sha = main_sha

            # Ensure today's dated release branch exists and is locked before pushing candidates.
            gh.ensure_branch(today_branch, main_sha)
            gh.protect_and_lock_release_branch(today_branch)

            # Align today's release branch cleanly to current main.
            gh._run(["git", "checkout", "-B", today_branch, main_sha], cwd=tmpdir)
            with gh.brief_unlock(today_branch, allow_force_push=True):
                gh._run(["git", "push", "--force", "origin", f"{today_branch}:refs/heads/{today_branch}"], cwd=tmpdir)

            for pr in eligible:
                gh._run(["git", "fetch", "origin", f"pull/{pr.number}/head:pr-{pr.number}"], cwd=tmpdir)
                pr_sha = gh._run(["git", "rev-parse", f"pr-{pr.number}"], cwd=tmpdir).strip()
                if pr_sha != pr.head_sha:
                    gh.eject_pr(pr.number, f"PR HEAD moved after check verification ({pr.head_sha[:9]} -> {pr_sha[:9]})")
                    ejected.append({"number": pr.number, "reason": "head_moved"})
                    continue

                merge_proc = subprocess.run(
                    ["git", "merge", "--no-ff", "-m", f"Release train ({today_branch}): merge PR #{pr.number}", f"pr-{pr.number}"],
                    cwd=tmpdir,
                    text=True,
                    capture_output=True,
                )
                if merge_proc.returncode != 0:
                    subprocess.run(["git", "merge", "--abort"], cwd=tmpdir, capture_output=True)
                    gh._run(["git", "reset", "--hard", last_good_sha], cwd=tmpdir)
                    gh.eject_pr(pr.number, f"Merge conflict against {today_branch}")
                    ejected.append({"number": pr.number, "reason": "merge_conflict"})
                    continue

                cand_sha = gh._run(["git", "rev-parse", "HEAD"], cwd=tmpdir).strip()
                with gh.brief_unlock(today_branch, allow_force_push=False):
                    gh._run(["git", "push", "origin", f"{today_branch}:refs/heads/{today_branch}"], cwd=tmpdir)

                ok, details = wait_for_required_checks(gh.get_check_runs, cand_sha, timeout_seconds=timeout_per_pr)
                if ok:
                    last_good_sha = cand_sha
                    accepted.append(pr.number)
                else:
                    # Revert today's release branch cleanly back to last_good_sha
                    gh._run(["git", "reset", "--hard", last_good_sha], cwd=tmpdir)
                    with gh.brief_unlock(today_branch, allow_force_push=True):
                        gh._run(["git", "push", "--force", "origin", f"{today_branch}:refs/heads/{today_branch}"], cwd=tmpdir)
                    gh.eject_pr(pr.number, f"Required checks failed on {today_branch}: " + "; ".join(details))
                    ejected.append({"number": pr.number, "reason": "checks_failed", "details": details})

            promoted = False
            if last_good_sha != main_sha:
                # Strict fast-forward promotion of verified release/YYYY-MM-DD -> main (NEVER --force on main)
                with gh.brief_unlock("main", allow_force_push=False):
                    gh._run(["git", "push", "origin", f"{last_good_sha}:refs/heads/main"], cwd=tmpdir)
                promoted = True

            # Immediately create & lock tomorrow's release branch off the latest main SHA;
            # today's release branch remains permanently locked as an immutable release snapshot.
            gh.ensure_branch(next_branch, last_good_sha)
            gh.protect_and_lock_release_branch(next_branch)

        return {
            "mode": "execute",
            "repo": repo,
            "today_branch": today_branch,
            "next_branch": next_branch,
            "main_before": main_sha,
            "main_after": last_good_sha,
            "promoted": promoted,
            "accepted_prs": accepted,
            "ejected_prs": ejected,
            "skipped_prs": [{"number": n, "reason": r} for n, r in skipped],
        }


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Run daily AIMBA release train (release -> main)")
    parser.add_argument("--repo", default="oahcom/AiMemoryBrainArchitecture")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--lock-file", default="/var/lib/aimba/release-train.lock")
    parser.add_argument("--timeout-per-pr", type=int, default=2700)
    args = parser.parse_args(argv)
    summary = run_release_train(
        args.repo,
        dry_run=args.dry_run,
        lock_file=args.lock_file,
        timeout_per_pr=args.timeout_per_pr,
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
