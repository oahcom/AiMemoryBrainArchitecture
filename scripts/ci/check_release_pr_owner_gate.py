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

DEFAULT_API_URL = "https://api.github.com"
TIMEOUT_SECONDS = 20
MAX_COMMENT_PAGES = 50
MAX_OWNER_RUNS = 2
SYNC_BRANCH_PREFIX = "sync/main-to-release-"
SHA_RE = re.compile(r"^[0-9a-fA-F]{40}$")
RECEIPT_RE = re.compile(
    r"<!--\s*aimba-owner-gate:\s*"
    r"run=(?P<run>[1-9]\d*)/2\s+"
    r"head=(?P<head>[0-9a-fA-F]{40})\s+"
    r"status=(?P<status>passed|changes_requested|auto_bypassed)\s*-->"
)
TRUSTED_ASSOCIATIONS = frozenset({"OWNER", "MEMBER", "COLLABORATOR"})
DEFAULT_TRUSTED_BOTS = frozenset({"github-actions[bot]"})


class GateError(Exception):
    """Fail-closed metadata or GitHub API error."""


@dataclass(frozen=True)
class OwnerReceipt:
    run: int
    head: str
    status: str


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
    head_ref = _req_str(head.get("ref"), "pull_request.head.ref")
    head_sha = _req_str(head.get("sha"), "pull_request.head.sha")
    if not SHA_RE.fullmatch(head_sha):
        raise GateError(f"Invalid pull_request.head.sha: {head_sha!r}")
    base_repo = _req_str((base.get("repo") or {}).get("full_name") if isinstance(base.get("repo"), dict) else None, "pull_request.base.repo.full_name")
    head_repo = _req_str((head.get("repo") or {}).get("full_name") if isinstance(head.get("repo"), dict) else None, "pull_request.head.repo.full_name")
    draft = pr.get("draft", False)
    if not isinstance(draft, bool):
        raise GateError("Invalid pull_request.draft")
    return {
        "number": number,
        "base_ref": base_ref,
        "head_ref": head_ref,
        "head_sha": head_sha.lower(),
        "repo": base_repo,
        "is_same_repo": head_repo.casefold() == base_repo.casefold(),
        "draft": draft,
    }


def _trusted_bots_from_env() -> frozenset[str]:
    extra = os.environ.get("AIMBA_OWNER_GATE_TRUSTED_BOTS", "")
    return DEFAULT_TRUSTED_BOTS | {s.strip().casefold() for s in extra.split(",") if s.strip()}


def is_trusted_comment(comment: Any, trusted_bots: frozenset[str]) -> bool:
    if not isinstance(comment, dict):
        return False
    assoc = comment.get("author_association")
    if isinstance(assoc, str) and assoc.upper() in TRUSTED_ASSOCIATIONS:
        return True
    user = comment.get("user")
    return isinstance(user, dict) and isinstance(user.get("login"), str) and user["login"].strip().casefold() in trusted_bots


def extract_trusted_receipts(comments: list[dict[str, Any]], trusted_bots: frozenset[str] | None = None) -> list[OwnerReceipt]:
    """Extract valid owner-gate machine receipts from trusted PR comments."""
    bots = DEFAULT_TRUSTED_BOTS if trusted_bots is None else trusted_bots
    receipts: list[OwnerReceipt] = []
    for comment in comments:
        if not is_trusted_comment(comment, bots):
            continue
        body = comment.get("body")
        if not isinstance(body, str) or not body:
            continue
        for match in RECEIPT_RE.finditer(body):
            receipts.append(OwnerReceipt(int(match.group("run")), match.group("head").lower(), match.group("status")))
    return receipts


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
    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token.strip()}",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "aimba-release-owner-gate",
    }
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


def check_skip(event: dict[str, Any]) -> tuple[int, str] | None:
    """Return (0, reason) if PR is exempt from release Owner gate, else None."""
    if not event["base_ref"].startswith("release/"):
        return 0, f"Skipped: base_ref {event['base_ref']!r} is not a release/* branch."
    if event["draft"]:
        return 0, f"Skipped: PR #{event['number']} is a draft."
    if event["head_ref"].startswith(SYNC_BRANCH_PREFIX) and event["is_same_repo"]:
        return 0, f"Skipped: same-repo sync PR ({event['head_ref']} -> {event['base_ref']})."
    return None


def evaluate_receipts(event: dict[str, Any], receipts: list[OwnerReceipt]) -> tuple[int, str]:
    """Evaluate release PR Owner gate state machine."""
    pr_num, pr_head = event["number"], event["head_sha"].lower()
    if not receipts:
        return 1, (
            f"BLOCKED: PR #{pr_num} targeting {event['base_ref']} has 0/{MAX_OWNER_RUNS} trusted Owner gate receipts; "
            "waiting for initial PR creation Owner review (0/2)."
        )
    latest = receipts[-1]
    run_count = max(len(receipts), latest.run)
    if latest.status in {"passed", "auto_bypassed"}:
        return 0, (
            f"PASSED: PR #{pr_num} Owner gate satisfied by trusted receipt "
            f"(run={latest.run}/{MAX_OWNER_RUNS}, status={latest.status}, head={latest.head[:12]})."
        )
    if run_count == 1:
        return 1, (
            f"BLOCKED: PR #{pr_num} initial Owner review returned changes_requested (1/{MAX_OWNER_RUNS}). "
            "Push fixes and comment '/owner-review' or add label 'owner-review-retry' to trigger "
            f"the single allowed retry (max {MAX_OWNER_RUNS} runs)."
        )
    if pr_head == latest.head:
        return 1, (
            f"BLOCKED: PR #{pr_num} Owner review returned changes_requested at run {run_count}/{MAX_OWNER_RUNS} "
            f"on current HEAD {pr_head[:12]}. Push a new fix commit before merge."
        )
    return 0, (
        f"AUTO-PASSED: PR #{pr_num} exceeded the {MAX_OWNER_RUNS}-run Owner review cap "
        f"(run={run_count}/{MAX_OWNER_RUNS}, last reviewed {latest.head[:12]}, current HEAD {pr_head[:12]}). "
        "Auto-bypassing release/* PR Owner gate; final release/* -> main promotion still runs full "
        "Owner + Chief Owner A review."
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
        skipped = check_skip(event)
        if skipped is not None:
            code, msg = skipped
        else:
            comments = fetch_pr_comments(
                repo=event["repo"],
                pr_number=event["number"],
                token=os.environ.get("GITHUB_TOKEN", ""),
                api_url=os.environ.get("GITHUB_API_URL", DEFAULT_API_URL),
            )
            code, msg = evaluate_receipts(event, extract_trusted_receipts(comments, _trusted_bots_from_env()))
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
