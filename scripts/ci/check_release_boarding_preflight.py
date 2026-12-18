#!/usr/bin/env python3
"""Fail-closed release-train boarding preflight for non-draft release/* PRs."""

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
        compute_pr_diff_fingerprint,
        is_git_ancestor,
        pr_diff_fingerprint_matches,
    )
except ModuleNotFoundError:
    from scripts.ci.markdown_strip import parse_iso_calendar_date, strip_markdown_blocks
    from scripts.ci.release_diff_fingerprint import (
        compute_pr_diff_fingerprint,
        is_git_ancestor,
        pr_diff_fingerprint_matches,
    )

DEFAULT_API_URL = "https://api.github.com"
TIMEOUT_SECONDS = 20
MAX_COMMENT_PAGES = 50
GIT_REPO_ROOT_ENV = "AIMBA_GIT_REPO_ROOT"
BASE_REF_ENV = "AIMBA_BASE_REF"
TRUSTED_COMMENT_ASSOCIATIONS = frozenset({"OWNER", "MEMBER", "COLLABORATOR"})
DEFAULT_TRUSTED_LOGINS = frozenset({"oahcom", "aimba-release-train", "github-actions[bot]"})
TRUSTED_LOGINS_ENV = "AIMBA_BOARDING_PREFLIGHT_TRUSTED_LOGINS"
OWNER_GATE_TRUSTED_LOGINS_ENV = "AIMBA_OWNER_GATE_TRUSTED_LOGINS"

BLOCKING_LABELS = frozenset({
    "release-ejected",
    "release-train-ejected",
    "do-not-merge",
    "needs-owner-triage",
    "owner-reject",
    "owner-rejected",
})
READY_FOR_RELEASE_LABEL = "ready-for-release"
REQUIRED_VERDICT = "APPROVE_2X"

SHA_RE = re.compile(r"^[0-9a-fA-F]{40}$")
SYNC_BRANCH_RE = re.compile(r"^sync/main-to-release-(\d{4}-\d{2}-\d{2})$")
SESSION_UUID_RE = re.compile(
    r"^(?:so-mcp:)?(?P<uuid>[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12})$",
    re.IGNORECASE,
)
NIL_UUID = "00000000-0000-0000-0000-000000000000"
CONV_SESSION_RE = re.compile(r"^conv_[0-9a-fA-F]{32,}$", re.IGNORECASE)
SES_SESSION_RE = re.compile(r"^ses_[A-Za-z0-9]{26}$")
NAMED_WORKER_SESSION_RE = re.compile(
    r"^(?:opencode|gemini|independent-coldstart)-(?P<suffix>[A-Za-z0-9][A-Za-z0-9._-]{2,63})$",
    re.IGNORECASE,
)
NAMED_REVIEWER_SESSION_RE = re.compile(
    r"^(?:gemini|independent-coldstart)-(?P<suffix>[A-Za-z0-9][A-Za-z0-9._-]{2,63})$",
    re.IGNORECASE,
)
NAMED_SESSION_RE = NAMED_WORKER_SESSION_RE
EVIDENCE_LINE_RE = re.compile(
    r"^[ \t]*<!--\s*AIMBA_REVIEW_EVIDENCE:\s*(?P<payload>\{[^\r\n]*\})\s*-->[ \t]*$"
)
PLACEHOLDER_RE = re.compile(r"^(?:<[^>]+>|tbd|todo|n/a|none|null|placeholder|unknown)$", re.IGNORECASE)


class PreflightError(Exception):
    """Fail-closed metadata or GitHub API error."""


@dataclass(frozen=True)
class ReviewEvidence:
    head_sha: str
    worker_session: str
    reviewer_1: str
    reviewer_2: str
    verdict: str


def _req_str(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        raise PreflightError(f"Invalid {field}")
    return value


def _parse_labels(raw_labels: Any) -> list[str]:
    if not isinstance(raw_labels, list):
        raise PreflightError("Invalid pull_request.labels")
    labels: list[str] = []
    for item in raw_labels:
        if not isinstance(item, dict) or not isinstance(item.get("name"), str):
            raise PreflightError("Invalid pull_request.labels entry")
        name = item["name"].strip().lower()
        if name:
            labels.append(name)
    return labels


def parse_event(path: str) -> dict[str, Any]:
    """Load and validate GitHub pull_request event payload."""
    try:
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise PreflightError(f"Cannot read event JSON {path!r}: {exc}") from exc
    pr = raw.get("pull_request") if isinstance(raw, dict) else None
    if not isinstance(pr, dict):
        raise PreflightError("Missing pull_request object in event payload")
    number = pr.get("number")
    if not isinstance(number, int) or isinstance(number, bool) or number <= 0:
        raise PreflightError("Invalid pull_request.number")
    base, head = pr.get("base"), pr.get("head")
    if not isinstance(base, dict) or not isinstance(head, dict):
        raise PreflightError("Missing pull_request.base or pull_request.head")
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
        raise PreflightError(f"Invalid pull_request.head.sha: {head_sha!r}")
    base_repo = _req_str(
        (base.get("repo") or {}).get("full_name") if isinstance(base.get("repo"), dict) else None,
        "pull_request.base.repo.full_name",
    )
    head_repo = _req_str(
        (head.get("repo") or {}).get("full_name") if isinstance(head.get("repo"), dict) else None,
        "pull_request.head.repo.full_name",
    )
    draft = pr.get("draft", False)
    if not isinstance(draft, bool):
        raise PreflightError("Invalid pull_request.draft")
    labels = _parse_labels(pr.get("labels", []))
    return {
        "number": number,
        "base_ref": base_ref,
        "base_sha": base_sha,
        "head_ref": head_ref,
        "head_sha": head_sha.lower(),
        "repo": base_repo,
        "is_same_repo": head_repo.casefold() == base_repo.casefold(),
        "draft": draft,
        "labels": labels,
    }


def is_valid_sync_branch(ref: str) -> bool:
    """Return True iff ref matches sync/main-to-release-YYYY-MM-DD with a real calendar date."""
    match = SYNC_BRANCH_RE.fullmatch(ref)
    return bool(match and parse_iso_calendar_date(match.group(1)) is not None)


def _github_headers(token: str) -> dict[str, str]:
    return {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token.strip()}",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "aimba-release-boarding-preflight",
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
        raise PreflightError("GITHUB_TOKEN is required to read PR comments for AIMBA_REVIEW_EVIDENCE")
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
            raise PreflightError(f"Failed to fetch PR comments (page {page}): {exc}") from exc
        if not isinstance(data, list):
            raise PreflightError(f"Unexpected GitHub API comments response on page {page}")
        all_comments.extend(data)
        if len(data) < 100:
            return all_comments
    raise PreflightError(f"PR comment pagination exceeded {MAX_COMMENT_PAGES} pages")


def trusted_logins_from_env() -> frozenset[str]:
    """Return normalized lowercase trusted GitHub logins for evidence comments."""
    extra_raw = ",".join(
        os.environ.get(env_name, "")
        for env_name in (TRUSTED_LOGINS_ENV, OWNER_GATE_TRUSTED_LOGINS_ENV)
    )
    return DEFAULT_TRUSTED_LOGINS | {s.strip().lower() for s in extra_raw.split(",") if s.strip()}


def is_trusted_evidence_comment(
    comment: Any,
    trusted_logins: frozenset[str] | None = None,
) -> bool:
    """Return True iff comment comes from an authorized repository association or trusted login."""
    if not isinstance(comment, dict):
        return False
    assoc = str(comment.get("author_association") or "").strip().upper()
    if assoc in TRUSTED_COMMENT_ASSOCIATIONS:
        return True
    user = comment.get("user")
    login = user.get("login").strip().lower() if isinstance(user, dict) and isinstance(user.get("login"), str) else ""
    logins = DEFAULT_TRUSTED_LOGINS if trusted_logins is None else trusted_logins
    return bool(login) and login in logins


def _canonical_session_key(session_id: str) -> str:
    match = SESSION_UUID_RE.fullmatch(session_id)
    if match:
        return match.group("uuid").lower()
    return session_id.casefold()


def _valid_session_id(value: Any, field: str) -> tuple[str | None, str | None]:
    if not isinstance(value, str):
        return None, f"{field} must be a non-empty string"
    cleaned = value.strip()
    if not cleaned or PLACEHOLDER_RE.fullmatch(cleaned):
        return None, f"{field} is empty or placeholder ({value!r})"
    uuid_match = SESSION_UUID_RE.fullmatch(cleaned)
    if uuid_match:
        if uuid_match.group("uuid").lower() == NIL_UUID:
            return None, f"{field} must not be the nil UUID ({value!r})"
        return cleaned, None
    if CONV_SESSION_RE.fullmatch(cleaned) or SES_SESSION_RE.fullmatch(cleaned):
        return cleaned, None
    named_re = NAMED_WORKER_SESSION_RE if field == "worker_session" else NAMED_REVIEWER_SESSION_RE
    named_match = named_re.fullmatch(cleaned)
    if named_match:
        if PLACEHOLDER_RE.fullmatch(named_match.group("suffix")):
            return None, f"{field} is empty or placeholder ({value!r})"
        return cleaned, None
    return None, f"{field} must be a valid UUID or recognized session identifier, got {value!r}"


def validate_evidence_payload(raw_json: str) -> tuple[ReviewEvidence | None, str | None]:
    """Validate a single-line AIMBA_REVIEW_EVIDENCE JSON object."""
    try:
        payload = json.loads(raw_json)
    except json.JSONDecodeError as exc:
        return None, f"invalid JSON ({exc.msg})"
    if not isinstance(payload, dict):
        return None, "payload must be a JSON object"

    verdict = payload.get("verdict")
    if verdict != REQUIRED_VERDICT:
        return None, f"verdict must be {REQUIRED_VERDICT!r}, got {verdict!r}"

    head_sha = payload.get("head_sha")
    if not isinstance(head_sha, str) or not SHA_RE.fullmatch(head_sha.strip()):
        return None, f"head_sha must be a 40-char hex SHA, got {head_sha!r}"

    sessions: dict[str, str] = {}
    for field in ("worker_session", "reviewer_1", "reviewer_2"):
        val, err = _valid_session_id(payload.get(field), field)
        if err is not None or val is None:
            return None, err or f"invalid {field}"
        sessions[field] = val

    normalized = {
        _canonical_session_key(sessions["worker_session"]),
        _canonical_session_key(sessions["reviewer_1"]),
        _canonical_session_key(sessions["reviewer_2"]),
    }
    if len(normalized) != 3:
        return None, "worker_session, reviewer_1, and reviewer_2 must be pairwise distinct"

    r1_account = payload.get("reviewer_1_account")
    r2_account = payload.get("reviewer_2_account")
    if (
        isinstance(r1_account, str)
        and isinstance(r2_account, str)
        and r1_account.strip()
        and r2_account.strip()
        and r1_account.strip().casefold() == r2_account.strip().casefold()
    ):
        return None, "reviewer_1_account and reviewer_2_account must be distinct"

    r1_reply_sha = payload.get("reviewer_1_reply_sha256")
    r2_reply_sha = payload.get("reviewer_2_reply_sha256")
    if (
        isinstance(r1_reply_sha, str)
        and isinstance(r2_reply_sha, str)
        and r1_reply_sha.strip()
        and r2_reply_sha.strip()
        and r1_reply_sha.strip().lower() == r2_reply_sha.strip().lower()
    ):
        return None, "reviewer_1_reply_sha256 and reviewer_2_reply_sha256 must be distinct"

    return (
        ReviewEvidence(
            head_sha=head_sha.strip().lower(),
            worker_session=sessions["worker_session"],
            reviewer_1=sessions["reviewer_1"],
            reviewer_2=sessions["reviewer_2"],
            verdict=REQUIRED_VERDICT,
        ),
        None,
    )


def _extract_raw_head_sha(raw_json: str) -> str | None:
    try:
        payload = json.loads(raw_json)
    except json.JSONDecodeError:
        return None
    if not isinstance(payload, dict):
        return None
    head_sha = payload.get("head_sha")
    if isinstance(head_sha, str) and SHA_RE.fullmatch(head_sha.strip()):
        return head_sha.strip().lower()
    return None


def extract_review_evidence(
    comments: list[dict[str, Any]],
    *,
    trusted_logins: frozenset[str] | None = None,
) -> tuple[list[ReviewEvidence], list[str]]:
    """Extract structurally valid AIMBA_REVIEW_EVIDENCE entries and parse/validation errors."""
    valid, errors, _ = extract_review_evidence_with_timeline(comments, trusted_logins=trusted_logins)
    return valid, errors


def extract_review_evidence_with_timeline(
    comments: list[dict[str, Any]],
    *,
    trusted_logins: frozenset[str] | None = None,
) -> tuple[list[ReviewEvidence], list[str], list[tuple[str | None, str | None]]]:
    """Extract valid AIMBA_REVIEW_EVIDENCE entries, errors, and ordered (head_sha, error) timeline."""
    valid: list[ReviewEvidence] = []
    errors: list[str] = []
    timeline: list[tuple[str | None, str | None]] = []
    for comment in comments:
        if not isinstance(comment, dict):
            continue
        if not is_trusted_evidence_comment(comment, trusted_logins):
            continue
        body = comment.get("body")
        if not isinstance(body, str) or not body:
            continue
        for line in strip_markdown_blocks(body):
            match = EVIDENCE_LINE_RE.fullmatch(line)
            if not match:
                continue
            raw_json = match.group("payload")
            evidence, err = validate_evidence_payload(raw_json)
            if evidence is not None:
                valid.append(evidence)
                timeline.append((evidence.head_sha, None))
            elif err is not None:
                errors.append(err)
                timeline.append((_extract_raw_head_sha(raw_json), err))
    return valid, errors, timeline

def evaluate_preflight(
    event: dict[str, Any],
    *,
    comments_loader: Callable[[], list[dict[str, Any]]] | None = None,
    repo_root: Path | str | None = None,
    base_ref: str | None = None,
    trusted_logins: frozenset[str] | None = None,
) -> tuple[int, str]:
    """Evaluate release-train boarding preflight rules."""
    if event["draft"]:
        return 0, f"Skipped: PR #{event['number']} is a draft."

    pr_num = event["number"]
    pr_head = event["head_sha"].lower()
    labels = set(event["labels"])

    blocking_present = sorted(BLOCKING_LABELS & labels)
    if blocking_present:
        return 1, (
            f"BLOCKED: PR #{pr_num} targeting {event['base_ref']} carries blocking label(s): {', '.join(blocking_present)}. "
            "Resolve the underlying ejection/rejection/triage issue and remove all blocking labels before merge or boarding the release train."
        )

    if not event["base_ref"].startswith("release/"):
        return 0, f"Skipped: base_ref {event['base_ref']!r} is not a release/* branch (no blocking labels)."

    if READY_FOR_RELEASE_LABEL not in labels:
        return 0, (
            f"PASSED (WIP): PR #{pr_num} targeting {event['base_ref']} has no blocking labels and is not yet "
            f"labeled '{READY_FOR_RELEASE_LABEL}'. Pending items before boarding the release train: "
            f"(1) post a single-line AIMBA_REVIEW_EVIDENCE comment bound to current HEAD {pr_head[:12]} "
            "with verdict='APPROVE_2X' and 3 distinct sessions (worker_session, reviewer_1, reviewer_2); "
            f"(2) add the '{READY_FOR_RELEASE_LABEL}' label."
        )

    if comments_loader is None:
        raise PreflightError("comments_loader is required when ready-for-release label is present")
    comments = comments_loader()
    logins = trusted_logins_from_env() if trusted_logins is None else trusted_logins
    valid, errors, timeline = extract_review_evidence_with_timeline(
        comments, trusted_logins=logins
    )

    def _subsequent_rejection(after_idx: int) -> tuple[int, str] | None:
        for sha, err in reversed(timeline[after_idx + 1 :]):
            if err is None:
                continue
            if sha is None:
                return 1, (
                    f"BLOCKED: PR #{pr_num} subsequent AIMBA_REVIEW_EVIDENCE "
                    f"has invalid/missing head_sha ({err})."
                )
            if sha == pr_head or is_git_ancestor(repo_root, sha, pr_head):
                scope = "current" if sha == pr_head else "ancestor"
                return 1, (
                    f"BLOCKED: PR #{pr_num} latest AIMBA_REVIEW_EVIDENCE for {scope} HEAD "
                    f"{sha[:12]} is invalid/rejected ({err})."
                )
        return None

    head_timeline = [entry for entry in timeline if entry[0] == pr_head]
    if head_timeline and head_timeline[-1][1] is not None:
        return 1, (
            f"BLOCKED: PR #{pr_num} latest AIMBA_REVIEW_EVIDENCE for current HEAD {pr_head[:12]} "
            f"is invalid/rejected ({head_timeline[-1][1]})."
        )

    matching = [ev for ev in valid if ev.head_sha == pr_head]
    if matching:
        chosen = matching[-1]
        chosen_idx = max(
            idx
            for idx, entry in enumerate(timeline)
            if entry[0] == pr_head and entry[1] is None
        )
        blocked = _subsequent_rejection(chosen_idx)
        if blocked is not None:
            return blocked
        return 0, (
            f"PASSED: PR #{pr_num} boarding preflight satisfied "
            f"(no blocking labels, '{READY_FOR_RELEASE_LABEL}' present, valid AIMBA_REVIEW_EVIDENCE "
            f"with verdict={chosen.verdict} bound to HEAD {pr_head[:12]})."
        )

    if valid:
        latest = valid[-1]
        latest_idx = max(
            idx
            for idx, entry in enumerate(timeline)
            if entry[0] == latest.head_sha and entry[1] is None
        )
        blocked = _subsequent_rejection(latest_idx)
        if blocked is not None:
            return blocked
        eff_base_ref = (base_ref or "").strip() or event.get("base_sha") or f"origin/{event['base_ref']}"
        if is_git_ancestor(repo_root, latest.head_sha, pr_head):
            ev_fp = compute_pr_diff_fingerprint(repo_root, eff_base_ref, latest.head_sha)
            cur_fp = compute_pr_diff_fingerprint(repo_root, eff_base_ref, pr_head)
            if pr_diff_fingerprint_matches(ev_fp, cur_fp):
                assert cur_fp is not None
                return 0, (
                    f"PASSED: PR #{pr_num} boarding preflight satisfied via pure sync diff-fingerprint inheritance "
                    f"(no blocking labels, '{READY_FOR_RELEASE_LABEL}' present, valid AIMBA_REVIEW_EVIDENCE "
                    f"with verdict={latest.verdict} inherited from ancestor {latest.head_sha[:12]} "
                    f"to HEAD {pr_head[:12]}, fp={cur_fp[:12]})."
                )
        sync_hint = (
            " This looks like a pure sync branch; refresh/re-bind AIMBA_REVIEW_EVIDENCE for the synced HEAD before boarding."
            if (event["is_same_repo"] and is_valid_sync_branch(event["head_ref"]))
            else " If HEAD changed due to a pure base sync/rebase, refresh and re-post AIMBA_REVIEW_EVIDENCE for the current HEAD."
        )
        return 1, (
            f"BLOCKED: PR #{pr_num} is labeled '{READY_FOR_RELEASE_LABEL}', but the latest valid "
            f"AIMBA_REVIEW_EVIDENCE is bound to head_sha={latest.head_sha[:12]} instead of current PR HEAD {pr_head[:12]}."
            f"{sync_hint}"
        )

    if errors:
        summary = "; ".join(dict.fromkeys(errors))
        return 1, (
            f"BLOCKED: PR #{pr_num} is labeled '{READY_FOR_RELEASE_LABEL}', but found no valid "
            f"AIMBA_REVIEW_EVIDENCE comment (validation errors: {summary})."
        )

    untrusted_evidence_present = any(
        isinstance(comment, dict)
        and not is_trusted_evidence_comment(comment, logins)
        and isinstance(comment.get("body"), str)
        and any(EVIDENCE_LINE_RE.fullmatch(line) for line in strip_markdown_blocks(comment["body"]))
        for comment in comments
    )
    if untrusted_evidence_present:
        return 1, (
            f"BLOCKED: PR #{pr_num} is labeled '{READY_FOR_RELEASE_LABEL}', but found no trusted "
            "AIMBA_REVIEW_EVIDENCE comment (only untrusted comment author(s) were ignored). "
            f"Post a valid '<!-- AIMBA_REVIEW_EVIDENCE: {{...}} -->' comment from an authorized "
            f"repository collaborator/owner with verdict='{REQUIRED_VERDICT}', 3 distinct valid "
            f"sessions, and head_sha={pr_head}."
        )

    return 1, (
        f"BLOCKED: PR #{pr_num} is labeled '{READY_FOR_RELEASE_LABEL}', but no single-line "
        f"AIMBA_REVIEW_EVIDENCE comment was found. Post a valid '<!-- AIMBA_REVIEW_EVIDENCE: {{...}} -->' "
        f"comment with verdict='{REQUIRED_VERDICT}', 3 distinct sessions, and head_sha={pr_head}."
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
        print("::error::Release Boarding Preflight failed closed: GITHUB_EVENT_PATH is not set.", file=sys.stderr)
        return 1
    try:
        event = parse_event(event_path)
        token = os.environ.get("GITHUB_TOKEN", "")
        api_url = os.environ.get("GITHUB_API_URL", DEFAULT_API_URL)
        repo_root = (os.environ.get(GIT_REPO_ROOT_ENV) or "").strip() or os.getcwd()
        base_ref = (
            (os.environ.get(BASE_REF_ENV) or "").strip()
            or event.get("base_sha")
            or f"origin/{event['base_ref']}"
        )
        code, msg = evaluate_preflight(
            event,
            comments_loader=lambda: fetch_pr_comments(
                repo=event["repo"],
                pr_number=event["number"],
                token=token,
                api_url=api_url,
            ),
            repo_root=repo_root,
            base_ref=base_ref,
        )
    except PreflightError as exc:
        msg = f"Release Boarding Preflight failed closed: {exc}"
        print(f"::error::{msg}", file=sys.stderr)
        _write_summary(f"### Release Boarding Preflight: FAILED CLOSED\n\n{msg}\n")
        return 1
    if code != 0:
        print(f"::error::{msg}", file=sys.stderr)
        _write_summary(f"### Release Boarding Preflight: BLOCKED\n\n{msg}\n")
    else:
        print(msg)
        _write_summary(f"### Release Boarding Preflight: PASSED\n\n{msg}\n")
    return code


if __name__ == "__main__":
    sys.exit(main())
