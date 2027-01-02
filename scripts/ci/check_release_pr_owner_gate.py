#!/usr/bin/env python3
"""Fail-closed Owner review gate for PRs targeting release/* branches."""

from __future__ import annotations

import json
import os
import re
import base64
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

try:
    from trusted_main_sync import evaluate_trusted_main_sync
except ModuleNotFoundError:
    from scripts.ci.trusted_main_sync import evaluate_trusted_main_sync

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
    r"(?:\s+sig=(?P<sig>[0-9a-fA-F]{128}))?"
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
    sig: str | None = None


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
        "raw_payload": raw,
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
    *,
    event: dict[str, Any] | None = None,
    signing_pubkey_pem: bytes | None = None,
    require_signature: bool = False,
) -> list[OwnerReceipt]:
    """Extract valid standalone owner-gate machine receipts from trusted PR comments."""
    logins = DEFAULT_TRUSTED_LOGINS if trusted_logins is None else trusted_logins
    enforce_sig = require_signature or signing_pubkey_pem is not None
    if enforce_sig and (signing_pubkey_pem is None or event is None):
        raise GateError("Signature verification requested without public key or event context")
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
                sig_raw = match.group("sig")
                sig_val = sig_raw.lower() if sig_raw else None
                receipt = OwnerReceipt(
                    int(match.group("run")),
                    match.group("head").lower(),
                    match.group("status"),
                    fp=fp_val,
                    sig=sig_val,
                )
                if enforce_sig:
                    assert signing_pubkey_pem is not None and event is not None
                    if not verify_receipt_signature(event, receipt, signing_pubkey_pem):
                        continue
                receipts.append(receipt)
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


def check_skip(
    event: dict[str, Any],
    trusted_logins: frozenset[str] | None = None,
    *,
    repo_root: Path | str | None = None,
    github_token: str | None = None,
    api_url: str = DEFAULT_API_URL,
    main_ref: str = "origin/main",
    commit_fetcher: Callable[[str], dict[str, Any]] | None = None,
) -> tuple[int, str] | None:
    """Return (0, reason) if PR is exempt from release Owner gate, else None."""
    logins = DEFAULT_TRUSTED_LOGINS if trusted_logins is None else trusted_logins
    if not event["base_ref"].startswith("release/"):
        return 0, f"Skipped: base_ref {event['base_ref']!r} is not a release/* branch."
    if event["draft"]:
        return 0, f"Skipped: PR #{event['number']} is a draft."
    if event["is_same_repo"] and is_valid_sync_branch(event["head_ref"]) and event["author"] in logins:
        raw_payload = event.get("raw_payload")
        if not isinstance(raw_payload, dict):
            raw_payload = {
                "pull_request": {
                    "number": event["number"],
                    "user": {"login": event["author"]},
                    "base": {
                        "ref": event["base_ref"],
                        "sha": event.get("base_sha") or "",
                        "repo": {"full_name": event["repo"]},
                    },
                    "head": {
                        "ref": event["head_ref"],
                        "sha": event["head_sha"],
                        "repo": {"full_name": event["repo"] if event["is_same_repo"] else ""},
                    },
                }
            }
        decision = evaluate_trusted_main_sync(
            raw_payload,
            event_name="pull_request",
            repository=str(event.get("repo") or ""),
            repo_root=str(repo_root) if repo_root else os.getcwd(),
            main_ref=main_ref,
            trusted_logins=logins,
            github_token=github_token,
            api_base=api_url,
            commit_fetcher=commit_fetcher,
        )
        if decision.exempt:
            return (
                0,
                f"Skipped: trusted same-repo sync PR ({event['head_ref']} -> {event['base_ref']} "
                f"by {event['author']}; {decision.proof_code}).",
            )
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
    raw_args = list(argv if argv is not None else sys.argv[1:])
    trigger_only = "--trigger-only" in raw_args
    args = [a for a in raw_args if a != "--trigger-only"]
    event_path = args[0] if args else os.environ.get("GITHUB_EVENT_PATH", "")
    if not event_path:
        print("::error::Release PR Owner Gate failed closed: GITHUB_EVENT_PATH is not set.", file=sys.stderr)
        return 1
    try:
        event = parse_event(event_path)
        logins = trusted_logins_from_env()
        token = os.environ.get("GITHUB_TOKEN", "")
        api_url = os.environ.get("GITHUB_API_URL", DEFAULT_API_URL)
        repo_root = (os.environ.get("AIMBA_GIT_REPO_ROOT") or "").strip() or os.getcwd()
        skipped = check_skip(
            event,
            logins,
            repo_root=repo_root,
            github_token=token,
            api_url=api_url,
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
            signing_pubkey_pem, require_sig = signing_policy_from_env()
            repo_root = (os.environ.get(GIT_REPO_ROOT_ENV) or "").strip() or os.getcwd()
            base_ref = (
                (os.environ.get(BASE_REF_ENV) or "").strip()
                or event.get("base_sha")
                or f"origin/{event['base_ref']}"
            )
            receipts = extract_trusted_receipts(
                comments,
                logins,
                event=event,
                signing_pubkey_pem=signing_pubkey_pem,
                require_signature=require_sig,
            )
            code, msg = evaluate_receipts(
                event,
                receipts,
                diff_fingerprint=os.environ.get(DIFF_FP_ENV) or None,
                repo_root=repo_root,
                base_ref=base_ref,
            )
            do_trigger, trig_reason = should_trigger_owner_review(receipts, code)
            if do_trigger:
                triggered, trig_detail = trigger_owner_gate_if_configured(event)
                if triggered:
                    print(f"[owner-gate] Immediate review trigger accepted ({trig_detail}, reason={trig_reason}).")
                    if trigger_only:
                        _write_summary(
                            f"### Release PR Owner Gate OIDC Trigger: ACCEPTED\n\n"
                            f"Immediate review trigger accepted (`{trig_detail}`, reason=`{trig_reason}`).\n"
                        )
                elif trigger_only:
                    if trig_detail == "trigger_url_unset":
                        warn_msg = (
                            f"Release PR Owner Gate OIDC trigger skipped ({trig_detail}, reason={trig_reason}): "
                            f"set {TRIGGER_URL_ENV} to enable immediate OIDC triggering."
                        )
                        print(f"::warning::{warn_msg}", file=sys.stderr)
                        _write_summary(f"### Release PR Owner Gate OIDC Trigger: WARNING\n\n{warn_msg}\n")
                    else:
                        err_msg = (
                            f"Release PR Owner Gate OIDC trigger failed ({trig_detail}, reason={trig_reason}): "
                            f"verify {TRIGGER_URL_ENV}, vm-43-ubuntu 127.0.0.1:8794 health, and GitHub Actions OIDC configuration."
                        )
                        print(f"::error::{err_msg}", file=sys.stderr)
                        _write_summary(f"### Release PR Owner Gate OIDC Trigger: FAILED\n\n{err_msg}\n")
                        return 1
                elif trig_detail != "trigger_url_unset":
                    print(f"[owner-gate] WARNING: immediate review trigger skipped/failed ({trig_detail}).", file=sys.stderr)
            elif trigger_only and code != 0:
                print(f"[owner-gate-trigger] OIDC trigger suppressed ({trig_reason}).")
    except GateError as exc:
        msg = f"Release PR Owner Gate failed closed: {exc}"
        print(f"::error::{msg}", file=sys.stderr)
        _write_summary(f"### Release PR Owner Gate: FAILED CLOSED\n\n{msg}\n")
        return 1
    if trigger_only:
        print(f"[owner-gate-trigger] trigger-only complete (gate_code={code}): {msg}")
        return 0
    if code != 0:
        print(f"::error::{msg}", file=sys.stderr)
        _write_summary(f"### Release PR Owner Gate: BLOCKED\n\n{msg}\n")
    else:
        print(msg)
        _write_summary(f"### Release PR Owner Gate: PASSED\n\n{msg}\n")
    return code




# --- Shared signed-receipt and OIDC trigger implementation -----------------
# Kept in this already-staged script so the trusted-base fallback needs no extra module copies.
import base64
import subprocess
import tempfile
import urllib.parse

DIFF_FP_ENV = "AIMBA_OWNER_GATE_DIFF_FP"
GIT_REPO_ROOT_ENV = "AIMBA_GIT_REPO_ROOT"
BASE_REF_ENV = "AIMBA_BASE_REF"

SIGNING_PUBKEY_ENV = "AIMBA_OWNER_GATE_SIGNING_PUBKEY"
REQUIRE_SIG_ENV = "AIMBA_OWNER_GATE_REQUIRE_SIG"
TRIGGER_URL_ENV = "AIMBA_OWNER_GATE_TRIGGER_URL"
TRIGGER_AUDIENCE_ENV = "AIMBA_OWNER_GATE_OIDC_AUDIENCE"
DEFAULT_TRIGGER_AUDIENCE = "https://so-mcp.oachom0831.xyz/v1/owner-gate/trigger"
_RECEIPT_SIG_DOMAIN = "aimba-owner-gate-receipt-v1"
_SIG_HEX_RE = re.compile(r"^[0-9a-f]{128}$")
_NO_AUTO_TRIGGER_STATUSES = frozenset({"changes_requested", "rejected", "owner_reject", "owner_rejected"})
_TRUTHY = frozenset({"1", "true", "yes", "on"})
SIGNED_RECEIPT_LINE_RE = re.compile(
    r"^[ \t]*<!--\s*aimba-owner-gate:\s*"
    r"run=(?P<run>[12])/2\s+"
    r"head=(?P<head>[0-9a-fA-F]{40})"
    r"(?:\s+fp=(?P<fp_before>[0-9a-fA-F]{16,64}))?"
    r"\s+status=(?P<status>passed|changes_requested|auto_bypassed|rejected|owner_reject|owner_rejected)"
    r"(?:\s+fp=(?P<fp_after>[0-9a-fA-F]{16,64}))?"
    r"(?:\s+sig=(?P<sig>[0-9a-fA-F]{128}))?"
    r"\s*-->[ \t]*$"
)


@dataclass(frozen=True)
class SignedReceipt:
    run: int
    head: str
    status: str
    fp: str | None = None
    sig: str | None = None


def _is_truthy(value: str | None) -> bool:
    return (value or "").strip().lower() in _TRUTHY


def normalize_public_key_pem(raw_pubkey: str) -> bytes:
    """Accept PEM text or base64-encoded PEM text and return PEM bytes."""
    cleaned = (raw_pubkey or "").strip()
    if not cleaned:
        raise GateError("Empty Ed25519 signing public key")
    if "BEGIN PUBLIC KEY" in cleaned:
        return (cleaned + "\n").encode("utf-8")
    try:
        decoded = base64.b64decode(cleaned, validate=True)
    except Exception as exc:
        raise GateError("Invalid AIMBA_OWNER_GATE_SIGNING_PUBKEY format") from exc
    if b"BEGIN PUBLIC KEY" in decoded:
        return decoded
    raise GateError("Unsupported AIMBA_OWNER_GATE_SIGNING_PUBKEY encoding")


def signing_policy_from_env() -> tuple[bytes | None, bool]:
    """Return (public_key_pem_or_none, require_signature) from environment (fail-closed)."""
    require_sig = _is_truthy(os.environ.get(REQUIRE_SIG_ENV))
    raw_pub = (os.environ.get(SIGNING_PUBKEY_ENV) or "").strip()
    if not raw_pub:
        if require_sig:
            raise GateError(f"{REQUIRE_SIG_ENV}=1 requires {SIGNING_PUBKEY_ENV} to be configured")
        return None, False
    return normalize_public_key_pem(raw_pub), True




def _repository_action_variable(name: str) -> str:
    """Read one repository Actions variable using the workflow's actions:read token."""
    token = (os.environ.get("GITHUB_TOKEN") or "").strip()
    repo = (os.environ.get("GITHUB_REPOSITORY") or "").strip()
    api_url = (os.environ.get("GITHUB_API_URL") or "https://api.github.com").rstrip("/")
    if not token or not repo:
        raise GateError("Owner Gate signature policy is not wired and GITHUB_TOKEN/GITHUB_REPOSITORY are unavailable")
    url = f"{api_url}/repos/{repo}/actions/variables/{urllib.parse.quote(name, safe='')}"
    req = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "aimba-release-owner-gate",
        },
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return ""
        raise GateError(f"Failed to read repository Actions variable {name}: HTTP {exc.code}") from exc
    except (urllib.error.URLError, TimeoutError, OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise GateError(f"Failed to read repository Actions variable {name}: {exc}") from exc
    return str(payload.get("value") or "") if isinstance(payload, dict) else ""


def signing_policy_for_runner() -> tuple[bytes | None, bool]:
    """Use wired workflow env when present; otherwise read the same repository Actions variables."""
    if SIGNING_PUBKEY_ENV in os.environ or REQUIRE_SIG_ENV in os.environ:
        return signing_policy_from_env()
    raw_pub = (_repository_action_variable(SIGNING_PUBKEY_ENV) or "").strip()
    require_sig = _is_truthy(_repository_action_variable(REQUIRE_SIG_ENV))
    if not raw_pub:
        if require_sig:
            raise GateError(f"{REQUIRE_SIG_ENV}=1 requires {SIGNING_PUBKEY_ENV} to be configured")
        return None, False
    return normalize_public_key_pem(raw_pub), True


def canonical_receipt_payload(event: dict[str, Any], receipt: SignedReceipt) -> bytes:
    """Build canonical UTF-8 payload matching aimba-release-train's Ed25519 receipt signer."""
    norm_repo = str(event["repo"]).strip().lower()
    pr_number = int(event["number"])
    norm_head = receipt.head.strip().lower()
    norm_status = receipt.status.strip().lower()
    norm_fp = (receipt.fp or "").strip().lower()
    lines = (
        _RECEIPT_SIG_DOMAIN,
        f"repo={norm_repo}",
        f"pr={pr_number}",
        f"run={receipt.run}/2",
        f"head={norm_head}",
        f"status={norm_status}",
        f"fp={norm_fp}",
    )
    return "\n".join(lines).encode("utf-8")


def verify_receipt_signature(event: dict[str, Any], receipt: SignedReceipt, public_key_pem: bytes) -> bool:
    """Verify Ed25519 signature over canonical receipt payload using cryptography or openssl."""
    sig_hex = (receipt.sig or "").strip().lower()
    if not _SIG_HEX_RE.fullmatch(sig_hex):
        return False
    sig_bytes = bytes.fromhex(sig_hex)
    payload = canonical_receipt_payload(event, receipt)
    try:
        from cryptography.exceptions import InvalidSignature
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        from cryptography.hazmat.primitives.serialization import load_pem_public_key

        key = load_pem_public_key(public_key_pem)
        if not isinstance(key, Ed25519PublicKey):
            return False
        try:
            key.verify(sig_bytes, payload)
            return True
        except InvalidSignature:
            return False
    except ImportError:
        pass
    except Exception:
        return False

    with tempfile.TemporaryDirectory(prefix="aimba_verify_") as tmp:
        pub_file = Path(tmp) / "pub.pem"
        msg_file = Path(tmp) / "msg.bin"
        sig_file = Path(tmp) / "sig.bin"
        pub_file.write_bytes(public_key_pem)
        msg_file.write_bytes(payload)
        sig_file.write_bytes(sig_bytes)
        try:
            proc = subprocess.run(
                [
                    "openssl", "pkeyutl", "-verify",
                    "-pubin", "-inkey", str(pub_file),
                    "-rawin", "-in", str(msg_file),
                    "-sigfile", str(sig_file),
                ],
                capture_output=True,
                timeout=10,
                check=False,
            )
        except (OSError, subprocess.SubprocessError):
            return False
        return proc.returncode == 0


def _is_trusted_comment(comment: Any, trusted_logins: frozenset[str]) -> bool:
    if not isinstance(comment, dict):
        return False
    user = comment.get("user")
    if not isinstance(user, dict):
        return False
    login = user.get("login")
    return isinstance(login, str) and login.strip().lower() in trusted_logins


def extract_verified_receipts(
    comments: list[dict[str, Any]],
    trusted_logins: frozenset[str],
    *,
    event: dict[str, Any] | None = None,
    signing_pubkey_pem: bytes | None = None,
    require_signature: bool = False,
) -> list[SignedReceipt]:
    """Parse trusted Owner Gate receipts and enforce Ed25519 when configured."""
    enforce_sig = require_signature or signing_pubkey_pem is not None
    if enforce_sig and (signing_pubkey_pem is None or event is None):
        raise GateError("Signature verification requested without public key or event context")
    receipts: list[SignedReceipt] = []
    for comment in comments:
        if not _is_trusted_comment(comment, trusted_logins):
            continue
        body = comment.get("body")
        if not isinstance(body, str) or not body:
            continue
        for line in strip_markdown_blocks(body):
            match = SIGNED_RECEIPT_LINE_RE.fullmatch(line)
            if not match:
                continue
            fp_before = match.group("fp_before")
            fp_after = match.group("fp_after")
            if fp_before and fp_after:
                continue
            fp_val = (fp_before or fp_after).lower() if (fp_before or fp_after) else None
            sig_raw = match.group("sig")
            receipt = SignedReceipt(
                int(match.group("run")),
                match.group("head").lower(),
                match.group("status"),
                fp=fp_val,
                sig=sig_raw.lower() if sig_raw else None,
            )
            if enforce_sig:
                assert signing_pubkey_pem is not None and event is not None
                if not verify_receipt_signature(event, receipt, signing_pubkey_pem):
                    continue
            receipts.append(receipt)
    return receipts


def should_trigger_owner_review(receipts: list[SignedReceipt], gate_code: int) -> tuple[bool, str]:
    """Decide whether blocked gate state should emit an immediate OIDC review trigger."""
    if gate_code == 0:
        return False, "gate_passed"
    if not receipts:
        return True, "missing_receipt"
    latest_status = receipts[-1].status.strip().lower()
    if latest_status in _NO_AUTO_TRIGGER_STATUSES:
        return False, f"awaiting_human_action:{latest_status}"
    return True, f"stale_{latest_status}"


def trigger_owner_gate_if_configured(
    event: dict[str, Any],
    *,
    opener: Callable[..., Any] = urllib.request.urlopen,
) -> tuple[bool, str]:
    """Send best-effort GitHub Actions OIDC POST to the immediate review trigger endpoint."""
    trigger_url = (os.environ.get(TRIGGER_URL_ENV) or "").strip()
    if not trigger_url:
        return False, "trigger_url_unset"
    oidc_url = (os.environ.get("ACTIONS_ID_TOKEN_REQUEST_URL") or "").strip()
    oidc_req_token = (os.environ.get("ACTIONS_ID_TOKEN_REQUEST_TOKEN") or "").strip()
    if not trigger_url.startswith("https://"):
        return False, "trigger_url_not_https"
    if not oidc_url or not oidc_req_token:
        return False, "oidc_env_unavailable"
    if not oidc_url.startswith("https://"):
        return False, "oidc_url_not_https"
    audience = (os.environ.get(TRIGGER_AUDIENCE_ENV) or "").strip() or DEFAULT_TRIGGER_AUDIENCE
    sep = "&" if "?" in oidc_url else "?"
    token_url = f"{oidc_url}{sep}audience={urllib.parse.quote(audience, safe='')}"
    token_req = urllib.request.Request(
        token_url,
        headers={"Authorization": f"Bearer {oidc_req_token}", "Accept": "application/json"},
        method="GET",
    )
    try:
        with opener(token_req, timeout=8) as resp:
            tok_data = json.loads(resp.read().decode("utf-8"))
        jwt_token = str(tok_data.get("value") or "").strip()
        if not jwt_token:
            return False, "oidc_token_empty"
        body = json.dumps(
            {"repo": event["repo"], "pr_number": event["number"], "head_sha": event["head_sha"]},
            separators=(",", ":"),
        ).encode("utf-8")
        trig_req = urllib.request.Request(
            trigger_url,
            data=body,
            headers={
                "Authorization": f"Bearer {jwt_token}",
                "Content-Type": "application/json",
                "User-Agent": "aimba-release-owner-gate",
            },
            method="POST",
        )
        with opener(trig_req, timeout=8) as resp:
            status = int(getattr(resp, "status", 0))
            return (200 <= status < 300), f"http_{status}"
    except Exception as exc:
        return False, f"trigger_error:{type(exc).__name__}"


def _check_skip(event: dict[str, Any], logins: frozenset[str], *, token: str, api_url: str, repo_root: str) -> tuple[int, str] | None:
    if "evaluate_trusted_main_sync" in globals():
        return check_skip(
            event,
            logins,
            repo_root=repo_root,
            github_token=token,
            api_url=api_url,
        )
    return check_skip(
        event,
        logins,
        commits_loader=lambda: fetch_pr_commits(
            repo=event["repo"],
            pr_number=event["number"],
            token=token,
            api_url=api_url,
        ),
    )


def _evaluate(event: dict[str, Any], receipts: list[Any], *, repo_root: str, base_ref: str) -> tuple[int, str]:
    if "compute_pr_diff_fingerprint" in globals():
        return evaluate_receipts(
            event,
            receipts,
            diff_fingerprint=os.environ.get("AIMBA_OWNER_GATE_DIFF_FP") or None,
            repo_root=repo_root,
            base_ref=base_ref,
        )
    return evaluate_receipts(event, receipts)


def _enforced_main(argv: list[str] | None = None) -> int:
    if "evaluate_trusted_main_sync" in globals():
        # Release layout: use its existing signed entrypoint; signing/OIDC helpers above are shared.
        return main(argv)
    raw_args = list(argv if argv is not None else sys.argv[1:])
    trigger_only = "--trigger-only" in raw_args
    args = [arg for arg in raw_args if arg != "--trigger-only"]
    event_path = args[0] if args else os.environ.get("GITHUB_EVENT_PATH", "")
    if not event_path:
        print("::error::Release PR Owner Gate failed closed: GITHUB_EVENT_PATH is not set.", file=sys.stderr)
        return 1
    try:
        event = parse_event(event_path)
        logins = trusted_logins_from_env()
        token = os.environ.get("GITHUB_TOKEN", "")
        api_url = os.environ.get("GITHUB_API_URL", "https://api.github.com")
        repo_root = (os.environ.get("AIMBA_GIT_REPO_ROOT") or "").strip() or os.getcwd()
        skipped = _check_skip(event, logins, token=token, api_url=api_url, repo_root=repo_root)
        if skipped is not None:
            code, msg = skipped
        else:
            comments = fetch_pr_comments(
                repo=event["repo"],
                pr_number=event["number"],
                token=token,
                api_url=api_url,
            )
            signing_pubkey_pem, require_sig = signing_policy_for_runner()
            base_ref = (
                (os.environ.get("AIMBA_BASE_REF") or "").strip()
                or event.get("base_sha")
                or f"origin/{event['base_ref']}"
            )
            receipts = extract_verified_receipts(
                comments,
                logins,
                event=event,
                signing_pubkey_pem=signing_pubkey_pem,
                require_signature=require_sig,
            )
            code, msg = _evaluate(event, receipts, repo_root=repo_root, base_ref=base_ref)
            do_trigger, trig_reason = should_trigger_owner_review(receipts, code)
            if do_trigger:
                triggered, trig_detail = trigger_owner_gate_if_configured(event)
                if triggered:
                    print(f"[owner-gate] Immediate review trigger accepted ({trig_detail}, reason={trig_reason}).")
                    if trigger_only:
                        _write_summary(
                            f"### Release PR Owner Gate OIDC Trigger: ACCEPTED\n\n"
                            f"Immediate review trigger accepted (`{trig_detail}`, reason=`{trig_reason}`).\n"
                        )
                elif trigger_only:
                    if trig_detail == "trigger_url_unset":
                        warn_msg = (
                            f"Release PR Owner Gate OIDC trigger skipped ({trig_detail}, reason={trig_reason}): "
                            "set AIMBA_OWNER_GATE_TRIGGER_URL to enable immediate OIDC triggering."
                        )
                        print(f"::warning::{warn_msg}", file=sys.stderr)
                        _write_summary(f"### Release PR Owner Gate OIDC Trigger: WARNING\n\n{warn_msg}\n")
                    else:
                        err_msg = (
                            f"Release PR Owner Gate OIDC trigger failed ({trig_detail}, reason={trig_reason}): "
                            "verify AIMBA_OWNER_GATE_TRIGGER_URL, vm-43-ubuntu 127.0.0.1:8794 health, and GitHub Actions OIDC configuration."
                        )
                        print(f"::error::{err_msg}", file=sys.stderr)
                        _write_summary(f"### Release PR Owner Gate OIDC Trigger: FAILED\n\n{err_msg}\n")
                        return 1
                elif trig_detail != "trigger_url_unset":
                    print(f"[owner-gate] WARNING: immediate review trigger skipped/failed ({trig_detail}).", file=sys.stderr)
            elif trigger_only and code != 0:
                print(f"[owner-gate-trigger] OIDC trigger suppressed ({trig_reason}).")
    except GateError as exc:
        msg = f"Release PR Owner Gate failed closed: {exc}"
        print(f"::error::{msg}", file=sys.stderr)
        _write_summary(f"### Release PR Owner Gate: FAILED CLOSED\n\n{msg}\n")
        return 1
    if trigger_only:
        print(f"[owner-gate-trigger] trigger-only complete (gate_code={code}): {msg}")
        return 0
    if code != 0:
        print(f"::error::{msg}", file=sys.stderr)
        _write_summary(f"### Release PR Owner Gate: BLOCKED\n\n{msg}\n")
    else:
        print(msg)
        _write_summary(f"### Release PR Owner Gate: PASSED\n\n{msg}\n")
    return code


if "evaluate_trusted_main_sync" not in globals():
    # Legacy main layout's branch-local main() lacks signing/OIDC; route imports to the signed runner.
    main = _enforced_main

if __name__ == "__main__":
    sys.exit(_enforced_main())
