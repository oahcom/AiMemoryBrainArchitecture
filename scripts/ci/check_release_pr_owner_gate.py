#!/usr/bin/env python3
"""Fail-closed Owner review gate for PRs targeting release/* branches."""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

try:
    from markdown_strip import parse_iso_calendar_date, strip_markdown_blocks
    from release_diff_fingerprint import (
        FP_RE,
        compute_pr_diff_fingerprint,
        is_git_ancestor,
        normalize_diff_fingerprint,
        pr_diff_fingerprint_matches,
    )
except ModuleNotFoundError:
    from scripts.ci.markdown_strip import parse_iso_calendar_date, strip_markdown_blocks
    from scripts.ci.release_diff_fingerprint import (
        FP_RE,
        compute_pr_diff_fingerprint,
        is_git_ancestor,
        normalize_diff_fingerprint,
        pr_diff_fingerprint_matches,
    )

DEFAULT_API_URL = "https://api.github.com"
TIMEOUT_SECONDS = 20
MAX_COMMENT_PAGES = 50
MAX_OWNER_RUNS = 2
TRUSTED_LOGINS_ENV = "AIMBA_OWNER_GATE_TRUSTED_LOGINS"
DIFF_FP_ENV = "AIMBA_OWNER_GATE_DIFF_FP"
GIT_REPO_ROOT_ENV = "AIMBA_GIT_REPO_ROOT"
BASE_REF_ENV = "AIMBA_BASE_REF"
DEFAULT_TRUSTED_LOGINS = frozenset({"oahcom", "aimba-release-train", "github-actions[bot]"})

SHA_RE = re.compile(r"^[0-9a-fA-F]{40}$")
SYNC_BRANCH_RE = re.compile(r"^sync/main-to-release-(\d{4}-\d{2}-\d{2})$")
RECEIPT_LINE_RE = re.compile(
    r"^[ \t]*<!--\s*aimba-owner-gate:\s*"
    r"run=(?P<run>[12])/2\s+"
    r"head=(?P<head>[0-9a-fA-F]{40})"
    r"(?:\s+fp=(?P<fp_before>[0-9a-fA-F]{16,64}))?"
    r"\s+status=(?P<status>passed|changes_requested|auto_bypassed|rejected|owner_reject|owner_rejected)"
    r"(?:\s+fp=(?P<fp_after>[0-9a-fA-F]{16,64}))?"
    r"\s*-->[ \t]*$"
)



class GateError(Exception):
    """Fail-closed metadata or GitHub API error."""


@dataclass(frozen=True)
class OwnerReceipt:
    run: int
    head: str
    status: str
    fp: str | None = None


def _req_str(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        raise GateError(f"Invalid {field}")
    return value


def parse_event(path: str) -> dict[str, Any]:
    """Load and validate GitHub pull_request event payload."""
    try:
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise GateError(f"Cannot read event JSON {path!r}: {exc}") from exc
    pr = raw.get("pull_request") if isinstance(raw, dict) else None
    if not isinstance(pr, dict):
        raise GateError("Missing pull_request object in event payload")
    number = pr.get("number")
    if not isinstance(number, int) or isinstance(number, bool) or number <= 0:
        raise GateError("Invalid pull_request.number")
    base, head = pr.get("base"), pr.get("head")
    if not isinstance(base, dict) or not isinstance(head, dict):
        raise GateError("Missing pull_request.base or pull_request.head")
    base_ref = _req_str(base.get("ref"), "pull_request.base.ref")
    raw_base_sha = base.get("sha")
    base_sha = (
        raw_base_sha.strip().lower()
        if isinstance(raw_base_sha, str) and SHA_RE.fullmatch(raw_base_sha.strip())
        else None
    )
    head_ref = _req_str(head.get("ref"), "pull_request.head.ref")
    head_sha = _req_str(head.get("sha"), "pull_request.head.sha")
    if not SHA_RE.fullmatch(head_sha):
        raise GateError(f"Invalid pull_request.head.sha: {head_sha!r}")
    base_repo = _req_str(
        (base.get("repo") or {}).get("full_name") if isinstance(base.get("repo"), dict) else None,
        "pull_request.base.repo.full_name",
    )
    head_repo = _req_str(
        (head.get("repo") or {}).get("full_name") if isinstance(head.get("repo"), dict) else None,
        "pull_request.head.repo.full_name",
    )
    user = pr.get("user")
    author = _req_str(user.get("login") if isinstance(user, dict) else None, "pull_request.user.login").lower()
    draft = pr.get("draft", False)
    if not isinstance(draft, bool):
        raise GateError("Invalid pull_request.draft")
    return {
        "number": number,
        "base_ref": base_ref,
        "base_sha": base_sha,
        "head_ref": head_ref,
        "head_sha": head_sha.lower(),
        "repo": base_repo,
        "author": author,
        "is_same_repo": head_repo.casefold() == base_repo.casefold(),
        "draft": draft,
    }


def trusted_logins_from_env() -> frozenset[str]:
    """Return normalized lowercase trusted GitHub logins."""
    extra = os.environ.get(TRUSTED_LOGINS_ENV, "")
    return DEFAULT_TRUSTED_LOGINS | {s.strip().lower() for s in extra.split(",") if s.strip()}


def is_valid_sync_branch(ref: str) -> bool:
    """Return True iff ref matches sync/main-to-release-YYYY-MM-DD with a real calendar date."""
    match = SYNC_BRANCH_RE.fullmatch(ref)
    return bool(match and parse_iso_calendar_date(match.group(1)) is not None)


def is_trusted_comment(comment: Any, trusted_logins: frozenset[str]) -> bool:
    """Trust comments strictly by explicit login allowlist (never broad MEMBER/COLLABORATOR)."""
    if not isinstance(comment, dict):
        return False
    user = comment.get("user")
    if not isinstance(user, dict):
        return False
    login = user.get("login")
    return isinstance(login, str) and login.strip().lower() in trusted_logins


def extract_trusted_receipts(
    comments: list[dict[str, Any]],
    trusted_logins: frozenset[str] | None = None,
) -> list[OwnerReceipt]:
    """Extract valid standalone owner-gate machine receipts from trusted PR comments."""
    logins = DEFAULT_TRUSTED_LOGINS if trusted_logins is None else trusted_logins
    receipts: list[OwnerReceipt] = []
    for comment in comments:
        if not is_trusted_comment(comment, logins):
            continue
        body = comment.get("body")
        if not isinstance(body, str) or not body:
            continue
        for line in strip_markdown_blocks(body):
            match = RECEIPT_LINE_RE.fullmatch(line)
            if match:
                fp_before = match.group("fp_before")
                fp_after = match.group("fp_after")
                if fp_before and fp_after:
                    continue
                fp_val = (fp_before or fp_after).lower() if (fp_before or fp_after) else None
                receipts.append(
                    OwnerReceipt(
                        int(match.group("run")),
                        match.group("head").lower(),
                        match.group("status"),
                        fp=fp_val,
                    )
                )
    return receipts


def _github_headers(token: str) -> dict[str, str]:
    return {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token.strip()}",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "aimba-release-owner-gate",
    }


def fetch_pr_comments(
    repo: str,
    pr_number: int,
    token: str,
    api_url: str = DEFAULT_API_URL,
    opener: Callable[..., Any] = urllib.request.urlopen,
) -> list[dict[str, Any]]:
    """Fetch all issue comments for a PR with pagination (fail-closed)."""
    if not token or not token.strip():
        raise GateError("GITHUB_TOKEN is required to read PR comments")
    headers = _github_headers(token)
    all_comments: list[dict[str, Any]] = []
    base = api_url.rstrip("/")
    for page in range(1, MAX_COMMENT_PAGES + 1):
        url = f"{base}/repos/{repo}/issues/{pr_number}/comments?per_page=100&page={page}"
        req = urllib.request.Request(url, headers=headers, method="GET")
        try:
            with opener(req, timeout=TIMEOUT_SECONDS) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise GateError(f"Failed to fetch PR comments (page {page}): {exc}") from exc
        if not isinstance(data, list):
            raise GateError(f"Unexpected GitHub API comments response on page {page}")
        all_comments.extend(data)
        if len(data) < 100:
            return all_comments
    raise GateError(f"PR comment pagination exceeded {MAX_COMMENT_PAGES} pages")


def fetch_pr_commits(
    repo: str,
    pr_number: int,
    token: str,
    api_url: str = DEFAULT_API_URL,
    opener: Callable[..., Any] = urllib.request.urlopen,
) -> list[dict[str, Any]] | None:
    """Fetch PR commits (single page, max 100). Return None if empty or paginated overflow."""
    if not token or not token.strip():
        raise GateError("GITHUB_TOKEN is required to verify sync PR commits")
    url = f"{api_url.rstrip('/')}/repos/{repo}/pulls/{pr_number}/commits?per_page=100"
    req = urllib.request.Request(url, headers=_github_headers(token), method="GET")
    try:
        with opener(req, timeout=TIMEOUT_SECONDS) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            headers_obj = getattr(resp, "headers", None)
            link_header = headers_obj.get("Link", "") if headers_obj else ""
    except (urllib.error.URLError, TimeoutError, OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise GateError(f"Failed to fetch PR commits: {exc}") from exc
    if not isinstance(data, list):
        raise GateError("Unexpected GitHub API commits response")
    if not data or len(data) >= 100 or 'rel="next"' in link_header:
        return None
    return data


def all_commits_trusted(commits: list[dict[str, Any]] | None, trusted_logins: frozenset[str]) -> bool:
    """Return True iff commits is non-empty and every commit author/committer is trusted."""
    if not commits:
        return False
    for commit in commits:
        if not isinstance(commit, dict):
            return False
        author = commit.get("author")
        author_login = author.get("login") if isinstance(author, dict) else None
        if not isinstance(author_login, str) or author_login.strip().lower() not in trusted_logins:
            return False
        committer = commit.get("committer")
        committer_login = committer.get("login") if isinstance(committer, dict) else None
        if not isinstance(committer_login, str):
            return False
        norm_committer = committer_login.strip().lower()
        if norm_committer != "web-flow" and norm_committer not in trusted_logins:
            return False
    return True


def check_skip(
    event: dict[str, Any],
    trusted_logins: frozenset[str] | None = None,
    *,
    commits_loader: Callable[[], list[dict[str, Any]] | None] | None = None,
) -> tuple[int, str] | None:
    """Return (0, reason) if PR is exempt from release Owner gate, else None."""
    logins = DEFAULT_TRUSTED_LOGINS if trusted_logins is None else trusted_logins
    if not event["base_ref"].startswith("release/"):
        return 0, f"Skipped: base_ref {event['base_ref']!r} is not a release/* branch."
    if event["draft"]:
        return 0, f"Skipped: PR #{event['number']} is a draft."
    if event["is_same_repo"] and is_valid_sync_branch(event["head_ref"]) and event["author"] in logins:
        commits = commits_loader() if commits_loader is not None else None
        if all_commits_trusted(commits, logins):
            return 0, f"Skipped: trusted same-repo sync PR ({event['head_ref']} -> {event['base_ref']} by {event['author']})."
    return None


def _normalize_fp(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    cleaned = normalize_diff_fingerprint(value)
    return cleaned or None


def evaluate_receipts(
    event: dict[str, Any],
    receipts: list[OwnerReceipt],
    diff_fingerprint: str | None = None,
    *,
    repo_root: Path | str | None = None,
    base_ref: str | None = None,
) -> tuple[int, str]:
    """Evaluate release PR Owner gate state machine."""
    pr_num, pr_head = event["number"], event["head_sha"].lower()
    explicit_fp = _normalize_fp(diff_fingerprint if diff_fingerprint is not None else event.get("diff_fingerprint"))
    if not receipts:
        return 1, (
            f"BLOCKED: PR #{pr_num} targeting {event['base_ref']} has 0/{MAX_OWNER_RUNS} trusted Owner gate receipts; "
            "waiting for initial PR creation Owner review (0/2)."
        )
    latest = receipts[-1]
    run_count = max((r.run for r in receipts), default=0)
    if latest.status == "auto_bypassed":
        if latest.head == pr_head:
            return 0, (
                f"PASSED: PR #{pr_num} Owner gate satisfied by trusted receipt "
                f"(run={latest.run}/{MAX_OWNER_RUNS}, status={latest.status}, head={latest.head[:12]})."
            )
        return 1, (
            f"BLOCKED: PR #{pr_num} latest trusted Owner receipt "
            f"(run={latest.run}/{MAX_OWNER_RUNS}, status={latest.status}) is for stale HEAD {latest.head[:12]}, "
            f"not current HEAD {pr_head[:12]}. Obtain a fresh Owner review receipt for {pr_head[:12]}."
        )
    if latest.status == "passed":
        if latest.head == pr_head:
            return 0, (
                f"PASSED: PR #{pr_num} Owner gate satisfied by trusted receipt "
                f"(run={latest.run}/{MAX_OWNER_RUNS}, status=passed, head={latest.head[:12]})."
            )
        receipt_fp = _normalize_fp(latest.fp)
        eff_base_ref = (base_ref or "").strip() or event.get("base_sha") or f"origin/{event['base_ref']}"
        ancestor_ok = is_git_ancestor(repo_root, latest.head, pr_head)
        current_fp = explicit_fp
        if current_fp is None and ancestor_ok and receipt_fp is not None:
            current_fp = compute_pr_diff_fingerprint(repo_root, eff_base_ref, pr_head)
        if ancestor_ok and receipt_fp is not None and pr_diff_fingerprint_matches(receipt_fp, current_fp):
            assert current_fp is not None
            return 0, (
                f"PASSED: PR #{pr_num} Owner gate satisfied by trusted receipt via matching diff fingerprint "
                f"(run={latest.run}/{MAX_OWNER_RUNS}, status=passed, head={latest.head[:12]}, "
                f"current_head={pr_head[:12]}, fp={current_fp[:12]})."
            )
        if not ancestor_ok:
            fp_detail = (
                f", receipt fp={receipt_fp[:12]}, receipt head is not a verified Git ancestor of current HEAD"
                if receipt_fp
                else ", receipt head is not a verified Git ancestor of current HEAD"
            )
        elif receipt_fp is None:
            fp_detail = ", receipt has no valid diff fingerprint"
        elif current_fp is None:
            fp_detail = f", receipt fp={receipt_fp[:12]}, current diff fingerprint unavailable"
        else:
            fp_detail = f", receipt fp={receipt_fp[:12]} != current fp={current_fp[:12]}"
        return 1, (
            f"BLOCKED: PR #{pr_num} latest passed Owner gate receipt is stale "
            f"(receipt head={latest.head[:12]}, current HEAD={pr_head[:12]}{fp_detail}). "
            "Push-after-approval invalidates the prior receipt; re-run Owner review "
            "(comment '/owner-review' or add label 'owner-review-retry') for the current HEAD."
        )
    if run_count == 1:
        return 1, (
            f"BLOCKED: PR #{pr_num} initial Owner review returned {latest.status} (1/{MAX_OWNER_RUNS}). "
            "Push fixes and comment '/owner-review' or add label 'owner-review-retry' to trigger "
            f"the single allowed retry (max {MAX_OWNER_RUNS} runs)."
        )
    if pr_head == latest.head:
        return 1, (
            f"BLOCKED: PR #{pr_num} Owner review returned {latest.status} at run {run_count}/{MAX_OWNER_RUNS} "
            f"on current HEAD {pr_head[:12]}. Push a new fix commit and obtain a fresh Owner review receipt before merge."
        )
    return 1, (
        f"BLOCKED: PR #{pr_num} Owner review returned {latest.status} at run {run_count}/{MAX_OWNER_RUNS} "
        f"on previous HEAD {latest.head[:12]}. Pushing new HEAD {pr_head[:12]} does not auto-pass; "
        f"obtain a fresh trusted Owner review receipt bound to {pr_head[:12]}."
    )


def _write_summary(message: str) -> None:
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_path:
        try:
            with open(summary_path, "a", encoding="utf-8") as stream:
                stream.write(message.rstrip() + "\n")
        except OSError:
            pass


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    event_path = args[0] if args else os.environ.get("GITHUB_EVENT_PATH", "")
    if not event_path:
        print("::error::Release PR Owner Gate failed closed: GITHUB_EVENT_PATH is not set.", file=sys.stderr)
        return 1
    try:
        event = parse_event(event_path)
        logins = trusted_logins_from_env()
        token = os.environ.get("GITHUB_TOKEN", "")
        api_url = os.environ.get("GITHUB_API_URL", DEFAULT_API_URL)
        skipped = check_skip(
            event,
            logins,
            commits_loader=lambda: fetch_pr_commits(
                repo=event["repo"],
                pr_number=event["number"],
                token=token,
                api_url=api_url,
            ),
        )
        if skipped is not None:
            code, msg = skipped
        else:
            comments = fetch_pr_comments(
                repo=event["repo"],
                pr_number=event["number"],
                token=token,
                api_url=api_url,
            )
            repo_root = (os.environ.get(GIT_REPO_ROOT_ENV) or "").strip() or os.getcwd()
            base_ref = (
                (os.environ.get(BASE_REF_ENV) or "").strip()
                or event.get("base_sha")
                or f"origin/{event['base_ref']}"
            )
            code, msg = evaluate_receipts(
                event,
                extract_trusted_receipts(comments, logins),
                diff_fingerprint=os.environ.get(DIFF_FP_ENV) or None,
                repo_root=repo_root,
                base_ref=base_ref,
            )
    except GateError as exc:
        msg = f"Release PR Owner Gate failed closed: {exc}"
        print(f"::error::{msg}", file=sys.stderr)
        _write_summary(f"### Release PR Owner Gate: FAILED CLOSED\n\n{msg}\n")
        return 1
    if code != 0:
        print(f"::error::{msg}", file=sys.stderr)
        _write_summary(f"### Release PR Owner Gate: BLOCKED\n\n{msg}\n")
    else:
        print(msg)
        _write_summary(f"### Release PR Owner Gate: PASSED\n\n{msg}\n")
    return code


if __name__ == "__main__":
    sys.exit(main())
