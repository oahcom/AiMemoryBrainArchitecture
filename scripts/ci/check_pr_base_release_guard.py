#!/usr/bin/env python3
"""Fail-closed PR base guard for daily release branches."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable

try:
    from markdown_strip import parse_iso_calendar_date, strip_markdown_blocks
except ModuleNotFoundError:
    from scripts.ci.markdown_strip import parse_iso_calendar_date, strip_markdown_blocks


REF_PREFIX = "refs/heads/release/"
DATE_RE = re.compile(r"^release/(\d{4}-\d{2}-\d{2})$")
HOTFIX_RE = re.compile(r"^hotfix/(\d{4}-\d{2}-\d{2})(?:-[a-z0-9._-]+)?$")
SHA_RE = re.compile(r"^(?:[0-9a-fA-F]{40}|[0-9a-fA-F]{64})$")
CST_TZ = timezone(timedelta(hours=8))
CARRYOVER_LABEL = "allow-stale-release-carryover"
CARRYOVER_REASON_RE = re.compile(
    r"(?im)^[ \t]*STALE_RELEASE_CARRYOVER_REASON[ \t]*:[ \t]*(\S.*)$"
)
HTML_COMMENT_RE = re.compile(r"<!--.*?(?:-->|\Z)", re.DOTALL)
CARRYOVER_PLACEHOLDERS = frozenset({
    "<reason>",
    "<原因>",
    "tbd",
    "todo",
    "n/a",
})
_HTML_OR_INLINE_CODE_RE = re.compile(r"(<!--[\s\S]*?-->)|`[^`\n]*`")
_HEX40_RE = re.compile(r"^[0-9a-f]{40}$")
_RETROACTIVE_ATTESTATION_MARKER_RE = re.compile(
    r"<!--\s*aimba-retroactive-attestation\b|aimba-retroactive-attestation\s*:",
    re.IGNORECASE,
)
_RETROACTIVE_ATTESTATION_BLOCK_RE = re.compile(
    r"<!--\s*aimba-retroactive-attestation\s*:\s*(\{.*?\})\s*-->",
    re.DOTALL | re.IGNORECASE,
)
_ALLOWED_ATTESTATION_KEYS = frozenset({"version", "attested_commits", "reason"})
_SUPERSEDES_HTML_RE = re.compile(r"<!--\s*aimba-supersedes-commit\b", re.IGNORECASE)
_SUPERSEDES_TRAILER_RE = re.compile(r"(?i)\bAimba-Supersedes-Commit\s*:")
_ISSUE_TOKEN_PATTERN = (
    r"(?:\[\s*`?(?:[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)?#\d+`?\s*\]\(\s*https?://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/issues/\d+\s*\)"
    r"|[`*_]*(?:https?://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/issues/\d+"
    r"|(?:[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)?#\d+)[`*_]*)"
)
_ISSUE_CLAUSE_RE = re.compile(
    r"(?i)(?:\b(?:close[sd]?|fix(?:es|ed)?|resolve[sd]?|ref(?:s|erences?)?|part[\s-]+of|related[\s-]+to|tracks?|issues?)\b|(?:关联|关闭|修复|解决))"
    r"\s*[:=：]?\s*\(?\s*"
    + _ISSUE_TOKEN_PATTERN
    + r"(?:\s*\)?\s*(?:[,;/&+，、]\s*(?:\band\b|[和与及])?|(?:\band\b|[和与及])|[ \t]+)\s*\(?\s*"
    + _ISSUE_TOKEN_PATTERN
    + r")*\s*\)?"
)
_ISSUE_NUM_RE = re.compile(
    r"(?:https?://github\.com/([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)/issues/(\d+)"
    r"|(?:([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+))?#(\d+))\b",
    re.IGNORECASE,
)


def current_cst_date() -> date:
    """Return the current calendar date in CST (UTC+08:00)."""
    return datetime.now(CST_TZ).date()


class MetadataError(Exception):
    """Invalid event metadata or remote Git response."""


def _load_event(path: str) -> dict[str, Any]:
    try:
        event = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise MetadataError(f"Cannot read event JSON: {exc}") from exc
    if not isinstance(event, dict): raise MetadataError("Event must be a JSON object")
    return event


def _pull_request(event: dict[str, Any]) -> dict[str, Any]:
    pr = event.get("pull_request")
    if not isinstance(pr, dict): raise MetadataError("Missing pull_request object")
    return pr


def _repo_name(value: Any, field: str) -> str:
    if (not isinstance(value, dict) or not isinstance(value.get("full_name"), str)
        or not value["full_name"].strip() or value["full_name"] != value["full_name"].strip()):
        raise MetadataError(f"Invalid pull_request.{field}.repo.full_name")
    return value["full_name"]


def _event_refs(pr: dict[str, Any]) -> tuple[str, str]:
    base, head = pr.get("base"), pr.get("head")
    if not isinstance(base, dict) or not isinstance(base.get("ref"), str): raise MetadataError("Invalid pull_request.base.ref")
    if not isinstance(head, dict) or not isinstance(head.get("ref"), str): raise MetadataError("Invalid pull_request.head.ref")
    return base["ref"], head["ref"]


def _event_sha(ref_obj: dict[str, Any], field: str) -> str | None:
    raw = ref_obj.get("sha")
    if raw is None:
        return None
    if not isinstance(raw, str) or not SHA_RE.fullmatch(raw):
        raise MetadataError(f"Invalid pull_request.{field}.sha")
    return raw


def _validate_ref_whitespace(base_ref: str, head_ref: str) -> None:
    for key, ref in (("base", base_ref), ("head", head_ref)):
        if not ref or ref != ref.strip(): raise MetadataError(f"Invalid pull_request.{key}.ref: empty or surrounding whitespace")


def _event_labels(pr: dict[str, Any]) -> list[str]:
    labels = pr.get("labels")
    if not isinstance(labels, list): raise MetadataError("Invalid pull_request.labels")
    names = []
    for label in labels:
        if not isinstance(label, dict) or not isinstance(label.get("name"), str): raise MetadataError("Invalid pull request label metadata")
        names.append(label["name"].strip().casefold())
    return names


def parse_event(path: str) -> dict[str, Any]:
    """Load and validate the GitHub pull_request event."""
    pr = _pull_request(_load_event(path))
    number = pr.get("number")
    if not isinstance(number, int) or isinstance(number, bool) or number <= 0: raise MetadataError("Invalid pull request number")
    base_ref, head_ref = _event_refs(pr)
    if not isinstance(pr.get("labels"), list): raise MetadataError("Invalid pull_request.labels")
    title = pr.get("title", "")
    if title is None: title = ""
    elif not isinstance(title, str): raise MetadataError("Invalid pull_request.title")
    body = pr.get("body", "")
    if body is None: body = ""
    elif not isinstance(body, str): raise MetadataError("Invalid pull_request.body")
    base_repo = _repo_name(pr.get("base", {}).get("repo"), "base")
    head_repo = _repo_name(pr.get("head", {}).get("repo"), "head")
    base_sha = _event_sha(pr["base"], "base")
    head_sha = _event_sha(pr["head"], "head")
    labels = _event_labels(pr)
    _validate_ref_whitespace(base_ref, head_ref)
    return {"number": number, "base_ref": base_ref, "head_ref": head_ref,
            "base_sha": base_sha, "head_sha": head_sha,
            "base_repo": base_repo.casefold(),
            "labels": labels, "title": title, "body": body,
            "is_same_repo": head_repo.casefold() == base_repo.casefold()}


def valid_release_branch(ref: str) -> date | None:
    """Return the date only for an exact, valid release/YYYY-MM-DD ref."""
    match = DATE_RE.fullmatch(ref)
    return parse_iso_calendar_date(match.group(1)) if match else None


def parse_remote_refs_with_shas(output: str) -> list[tuple[date, str, str]]:
    """Parse git ls-remote output with commit SHAs, rejecting malformed metadata."""
    releases = []

    for line in output.splitlines():
        if not line.strip():
            continue

        fields = line.split()
        if len(fields) != 2:
            raise MetadataError(f"Malformed git ref response: {line!r}")

        sha, ref = fields
        if not SHA_RE.fullmatch(sha):
            raise MetadataError("Malformed commit SHA in git ref response")
        if not ref.startswith(REF_PREFIX):
            raise MetadataError(f"Unexpected remote ref: {ref!r}")

        branch = ref[len("refs/heads/"):]

        parsed = valid_release_branch(branch)
        if parsed is not None:
            releases.append((parsed, branch, sha))

    return sorted(releases, key=lambda item: item[0], reverse=True)


def parse_remote_refs(output: str) -> list[tuple[date, str]]:
    """Parse git ls-remote output, rejecting malformed metadata."""
    return [(parsed, branch) for parsed, branch, _ in parse_remote_refs_with_shas(output)]


def discover_remote_releases(
    today: date | None = None,
) -> tuple[str | None, str | None, list[tuple[date, str, str]]]:
    """Return (active_release, fail_closed_reason, all_valid_remote_releases)."""
    result = subprocess.run(
        [
            "git", "ls-remote", "--heads", "origin",
            "refs/heads/release/*",
        ],
        check=True,
        capture_output=True,
        text=True,
        timeout=20,
    )

    today_cst = today if today is not None else current_cst_date()
    all_releases = parse_remote_refs_with_shas(result.stdout)
    releases = [
        (item[0], item[1]) for item in all_releases
        if item[0] <= today_cst
    ]

    if not releases:
        return (
            None,
            "No valid active release could be verified from remote refs.",
            all_releases,
        )

    active_date, active_ref = releases[0]
    active_age = today_cst - active_date

    if active_age > timedelta(days=1):
        return (
            None,
            f"Active release expired: {active_ref} is "
            f"{active_age.days} CST days old; maximum allowed age is 1 day.",
            all_releases,
        )

    return active_ref, None, all_releases


def discover_active_release(
    today: date | None = None,
) -> tuple[str | None, str | None]:
    """Return a remotely verified active release and any fail-closed reason."""
    active_ref, active_problem, _ = discover_remote_releases(today=today)
    return active_ref, active_problem


def _top_level_prose(body: str) -> str:
    cleaned = HTML_COMMENT_RE.sub("", body)
    lines, fence_char, fence_length = [], None, 0
    for line in cleaned.splitlines():
        if fence_char:
            closing = re.match(r"^ {0,3}(`+|~+)[ \t]*$", line)
            if closing and closing.group(1)[0] == fence_char and len(closing.group(1)) >= fence_length:
                fence_char, fence_length = None, 0
            continue
        if line.startswith(("    ", "\t")): continue
        opening = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", line)
        if opening and (opening.group(1)[0] == "~" or "`" not in opening.group(2)):
            fence_char, fence_length = opening.group(1)[0], len(opening.group(1))
            continue
        lines.append(line)
    return "\n".join(lines)


def _has_non_placeholder_reason(prose: str) -> bool:
    for match in CARRYOVER_REASON_RE.finditer(prose):
        reason = match.group(1).strip()
        if reason and reason.casefold() not in CARRYOVER_PLACEHOLDERS: return True
    return False


def has_stale_carryover_exception(event: dict[str, Any]) -> bool:
    """Return True when an older release carryover defect exception is explicitly declared."""
    if CARRYOVER_LABEL in event["labels"]: return True
    body = event.get("body", "")
    return isinstance(body, str) and bool(body) and _has_non_placeholder_reason(_top_level_prose(body))


def write_summary(message: str) -> None:
    """Append a report when running in GitHub Actions."""
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as stream:
            stream.write(message.rstrip() + "\n")


def _invalid_release_ref(number: int, ref: str, role: str) -> tuple[int, str] | None:
    if ref.startswith("release/") and valid_release_branch(ref) is None:
        verb = "targets" if role == "base" else "uses"
        return 1, (f"PR #{number} {verb} invalid release branch {ref!r}.\n"
                   "Reason: branches under release/ must use an exact valid calendar date format release/YYYY-MM-DD.")
    return None


def _future_release_ref(number: int, ref: str, parsed: date | None, today: date, role: str) -> tuple[int, str] | None:
    if parsed is None or parsed <= today: return None
    if role == "base":
        return 1, (f"PR #{number} targets future release branch {ref} (today CST is {today.isoformat()}).\n"
                   "Reason: pre-creating or targeting a next-day/future release/YYYY-MM-DD branch is strictly forbidden.\n"
                   f"Fix: retarget PR #{number} to today's active release branch (<= release/{today.isoformat()}).")
    return 1, (f"PR #{number} uses future release branch {ref} (today CST is {today.isoformat()}).\n"
               "Reason: pre-creating or using a next-day/future release/YYYY-MM-DD branch is strictly forbidden.")


def _release_base_result(number: int, base: str, active: str | None, problem: str | None) -> tuple[int, str] | None:
    parsed = valid_release_branch(base)
    if parsed is None: return None
    if base == active: return 0, f"Allowed: PR base is the active release branch {active}."
    desc = active or "no active release branch could be verified"
    msg = (f"PR #{number} targets stale release base {base!r}; active release is {desc}.\n"
           "Reason: release bases must be today's active release branch; older or non-active release bases are blocked fail-closed.")
    if problem: msg += f"\nActive release status: {problem}"
    msg += f"\nFix: gh pr edit {number} --base {active}" if active is not None else (
        "\nFix: verify or create the active release branch, then run "
        f"gh pr edit {number} --base <verified active release>.")
    return 1, msg


def _release_promotion_result(event: dict[str, Any], active: str | None, today: date, problem: str | None) -> tuple[int, str] | None:
    head = event["head_ref"]; parsed = valid_release_branch(head)
    if parsed is None: return None
    number = event["number"]
    if not event["is_same_repo"]:
        return 1, (f"PR #{number} attempts to promote fork release branch {head} into main.\n"
                   "Reason: only same-repository release branches may be promoted into main.")
    if parsed == today and head != active:
        msg = (f"PR #{number} promotes same-day release branch {head} into main, but it is not the remotely verified active release.\n"
               "Reason: promotion requires the verified active release branch; the active release could not be confirmed or has expired.")
        if problem: msg += f"\nActive release status: {problem}"
        return 1, msg + "\nFix: verify or create today's release branch and point this PR's head at it; do not change the PR base away from main, then re-run this guard."
    if head == active:
        kind = "same-day" if parsed == today else "active"
        return 0, f"Allowed: {kind} release promotion PR ({head} -> main)."
    if has_stale_carryover_exception(event):
        return 0, f"Allowed: stale release defect-carryover PR ({head} -> main) with explicit carryover declaration."
    msg = (f"PR #{number} attempts to merge non-same-day release branch {head} into main (today CST is {today.isoformat()}).\n"
           "Reason: only today's release branch may be promoted into main.\n"
           "Exception (unresolved defect carryover on an older release): "
           f"add label '{CARRYOVER_LABEL}' or include a non-empty 'STALE_RELEASE_CARRYOVER_REASON: <reason>' line in the PR body.")
    if problem: msg += f"\nActive release status: {problem}"
    return 1, msg



def valid_hotfix_branch(ref: str) -> date | None:
    """Return the calendar date only for a valid hotfix/YYYY-MM-DD[-suffix] ref."""
    match = HOTFIX_RE.fullmatch(ref)
    return parse_iso_calendar_date(match.group(1)) if match else None


def _invalid_hotfix_ref(number: int, ref: str, role: str) -> tuple[int, str] | None:
    if ref.startswith("hotfix/") and valid_hotfix_branch(ref) is None:
        verb = "targets" if role == "base" else "uses"
        return 1, (f"PR #{number} {verb} invalid hotfix branch {ref!r}.\n"
                   "Reason: branches under hotfix/ must use a valid calendar date format hotfix/YYYY-MM-DD[-suffix].")
    return None


def _future_hotfix_ref(number: int, ref: str, parsed: date | None, today: date, role: str) -> tuple[int, str] | None:
    if parsed is None or parsed <= today:
        return None
    verb = "targets" if role == "base" else "uses"
    return 1, (f"PR #{number} {verb} future hotfix branch {ref} (today CST is {today.isoformat()}).\n"
               "Reason: pre-creating or using a next-day/future hotfix/YYYY-MM-DD branch is strictly forbidden.")


def _run_git(args: list[str], *, check: bool = True, timeout: int = 20) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        check=check,
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def _has_commit(sha: str) -> bool:
    return _run_git(["cat-file", "-e", f"{sha}^{{commit}}"], check=False).returncode == 0


def discover_remote_main_sha() -> str:
    """Resolve the current remote refs/heads/main commit SHA fail-closed."""
    proc = _run_git(["ls-remote", "--heads", "origin", "refs/heads/main"])
    lines = [line.strip() for line in proc.stdout.splitlines() if line.strip()]
    if len(lines) != 1:
        raise MetadataError(
            f"Expected exactly 1 remote refs/heads/main entry from git ls-remote, got {len(lines)}."
        )
    parts = lines[0].split()
    if len(parts) != 2 or parts[1] != "refs/heads/main" or not SHA_RE.fullmatch(parts[0]):
        raise MetadataError(f"Malformed remote refs/heads/main output: {lines[0]!r}")
    return parts[0].lower()


def _ensure_hotfix_git_objects(
    base_sha: str,
    head_sha: str,
    head_ref: str,
    release_tips: list[tuple[date, str, str]],
    live_main_sha: str | None = None,
) -> None:
    shallow_proc = _run_git(["rev-parse", "--is-shallow-repository"])
    if shallow_proc.stdout.strip().lower() == "true":
        _run_git(["fetch", "--no-tags", "--unshallow", "origin"], timeout=90)

    main_shas = [base_sha]
    if live_main_sha and live_main_sha != base_sha:
        main_shas.append(live_main_sha)
    if any(not _has_commit(sha) for sha in main_shas):
        _run_git(["fetch", "--no-tags", "origin", "refs/heads/main"], timeout=90)
        for sha in main_shas:
            if not _has_commit(sha):
                raise MetadataError(f"Cannot verify hotfix main commit {sha}: commit not found locally.")

    if not _has_commit(head_sha):
        _run_git(["fetch", "--no-tags", "origin", f"refs/heads/{head_ref}"], timeout=90)
        if not _has_commit(head_sha):
            raise MetadataError(f"Cannot verify hotfix head commit {head_sha}: commit not found locally.")

    missing_releases = [
        (rel_branch, rel_sha)
        for _, rel_branch, rel_sha in release_tips
        if not _has_commit(rel_sha)
    ]
    if missing_releases:
        _run_git(
            ["fetch", "--no-tags", "origin", "+refs/heads/release/*:refs/remotes/origin/release/*"],
            timeout=90,
        )
        for rel_branch, rel_sha in missing_releases:
            if not _has_commit(rel_sha):
                raise MetadataError(
                    f"Cannot verify release branch {rel_branch} ({rel_sha}): commit not found locally."
                )


def verify_hotfix_lineage(
    number: int,
    head_ref: str,
    base_sha: str | None,
    head_sha: str | None,
    release_tips: list[tuple[date, str, str]],
) -> tuple[int, str] | None:
    """Fail-closed Git-topology lineage verification for hotfix/* -> main PRs.

    Enforces the automated CI topology boundary (PR-GOVERNANCE-001 §11.2):
    live remote `main` and event `base_sha` ancestry, strictly linear
    `main..head` history (no merge commits), and zero unpromoted `release/*`
    shared ancestors. Semantic diff minimality ("only the minimal necessary
    linear fix commit(s)") is verified by independent human/dual-blind review.
    """
    if not base_sha or not head_sha:
        raise MetadataError(
            f"PR #{number} hotfix promotion ({head_ref} -> main) is missing verified base/head SHA metadata."
        )

    live_main_sha = discover_remote_main_sha()
    _ensure_hotfix_git_objects(base_sha, head_sha, head_ref, release_tips, live_main_sha=live_main_sha)

    for main_label, main_sha in (("remote main", live_main_sha), ("base", base_sha)):
        anc_proc = _run_git(["merge-base", "--is-ancestor", main_sha, head_sha], check=False)
        if anc_proc.returncode == 1:
            return 1, (
                f"PR #{number} hotfix branch {head_ref} is not based on latest main "
                f"({main_label} commit {main_sha[:12]} is not an ancestor of {head_sha[:12]}).\n"
                "Reason: hotfix/* branches targeting main must be cut directly from latest main "
                "so they do not carry a stale base or diverge from main.\n"
                "Fix: rebase or recreate the hotfix/* branch from latest main and cherry-pick only the minimal required fix commit(s)."
            )
        if anc_proc.returncode != 0:
            raise MetadataError(
                f"git merge-base --is-ancestor failed for {main_sha} and {head_sha}: {anc_proc.stderr.strip()}"
            )

    merges_proc = _run_git(["rev-list", "--merges", f"{live_main_sha}..{head_sha}"])
    merge_commits = [line.strip() for line in merges_proc.stdout.splitlines() if line.strip()]
    if merge_commits:
        short_list = ", ".join(sha[:12] for sha in merge_commits[:5])
        return 1, (
            f"PR #{number} hotfix branch {head_ref} contains merge commit(s) ({short_list}).\n"
            "Reason: hotfix/* branches targeting main must maintain a strictly linear history "
            "branched directly from latest main without merging release/* or other branches.\n"
            "Fix: recreate the hotfix/* branch from latest main and cherry-pick only the minimal required fix commit(s)."
        )

    for _, rel_branch, rel_sha in release_tips:
        rel_anc_proc = _run_git(["merge-base", "--is-ancestor", rel_sha, live_main_sha], check=False)
        if rel_anc_proc.returncode == 0:
            continue
        if rel_anc_proc.returncode != 1:
            raise MetadataError(
                f"git merge-base --is-ancestor failed for {rel_branch} ({rel_sha}) and {live_main_sha}: {rel_anc_proc.stderr.strip()}"
            )
        mb_proc = _run_git(["merge-base", "--all", rel_sha, head_sha], check=False)
        if mb_proc.returncode == 1:
            continue
        if mb_proc.returncode != 0:
            raise MetadataError(
                f"git merge-base failed for {rel_branch} ({rel_sha}) and {head_sha}: {mb_proc.stderr.strip()}"
            )
        for mb in (line.strip() for line in mb_proc.stdout.splitlines() if line.strip()):
            anc_proc = _run_git(["merge-base", "--is-ancestor", mb, live_main_sha], check=False)
            if anc_proc.returncode == 0:
                continue
            if anc_proc.returncode == 1:
                return 1, (
                    f"PR #{number} hotfix branch {head_ref} includes unpromoted commit(s) from {rel_branch} "
                    f"(shared ancestor {mb[:12]} is not on main).\n"
                    "Reason: hotfix/* branches targeting main must branch directly from latest main; "
                    "branching from or including release/* history causes commit smuggling and patch-id drift.\n"
                    "Fix: recreate the hotfix/* branch from latest main and cherry-pick only the minimal required fix commit(s)."
                )
            raise MetadataError(
                f"git merge-base --is-ancestor failed for {mb} and {live_main_sha}: {anc_proc.stderr.strip()}"
            )

    return None


def _hotfix_promotion_result(
    event: dict[str, Any],
    release_tips: list[tuple[date, str, str]] | None = None,
    lineage_checker: Callable[
        [int, str, str | None, str | None, list[tuple[date, str, str]]],
        tuple[int, str] | None,
    ] | None = None,
) -> tuple[int, str] | None:
    head = event["head_ref"]
    if not head.startswith("hotfix/"):
        return None
    number = event["number"]
    if valid_hotfix_branch(head) is None:
        return 1, (f"PR #{number} uses invalid hotfix branch {head!r}.\n"
                   "Reason: branches under hotfix/ must use a valid calendar date format hotfix/YYYY-MM-DD[-suffix].")
    if not event["is_same_repo"]:
        return 1, (f"PR #{number} attempts to promote fork hotfix branch {head} into main.\n"
                   "Reason: only same-repository hotfix branches may be promoted into main.")
    checker = lineage_checker if lineage_checker is not None else verify_hotfix_lineage
    lineage_failure = checker(
        number,
        head,
        event.get("base_sha"),
        event.get("head_sha"),
        release_tips if release_tips is not None else [],
    )
    if lineage_failure is not None:
        return lineage_failure
    return 0, (
        f"Allowed: same-repo hotfix promotion PR ({head} -> main) with verified clean main lineage "
        "(Git topology verified; minimal fix scope requires independent review)."
    )


def _main_base_result(event: dict[str, Any], active: str | None, problem: str | None) -> tuple[int, str]:
    number = event["number"]
    if active is None:
        msg = (f"PR #{number} targets main, but no valid active release branch could be verified.\n"
               "Reason: main-base PRs are blocked fail-closed when the active release cannot be determined.")
        if problem: msg += f"\nActive release status: {problem}"
        return 1, msg + "\nFix: create or verify the active release branch, then run " + f"gh pr edit {number} --base <verified active release>."
    return 1, (f"PR #{number} targets main, but the active release branch is {active}.\n"
               "Reason: daily business PRs must target the active release train.\n"
               f"Fix: gh pr edit {number} --base {active}")


def _strip_markdown_prose(text: str) -> str:
    return _HTML_OR_INLINE_CODE_RE.sub(
        lambda m: m.group(1) or "", "\n".join(strip_markdown_blocks(text))
    )


def _has_supersedes_declaration(text: str, *, strip_markdown: bool) -> bool:
    if not text or "aimba-supersedes-commit" not in text.lower():
        return False
    target = _strip_markdown_prose(text) if strip_markdown else text
    return bool(_SUPERSEDES_HTML_RE.search(target) or _SUPERSEDES_TRAILER_RE.search(target))


def _load_json_no_duplicate_keys(raw_json: str) -> Any:
    def _reject_dups(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        obj: dict[str, Any] = {}
        for key, value in pairs:
            if key in obj:
                raise ValueError(f"duplicate JSON key: {key}")
            obj[key] = value
        return obj
    return json.loads(raw_json, object_pairs_hook=_reject_dups)


def _parse_attestation_commits_strict(
    text: str, *, strip_markdown: bool
) -> tuple[bool, frozenset[str], str | None]:
    """Return (found_marker, commits, error_reason) fail-closed."""
    if not text or "aimba-retroactive-attestation" not in text.lower():
        return False, frozenset(), None
    target = _strip_markdown_prose(text) if strip_markdown else text
    marker_hits = _RETROACTIVE_ATTESTATION_MARKER_RE.findall(target)
    if not marker_hits:
        return False, frozenset(), None
    blocks = _RETROACTIVE_ATTESTATION_BLOCK_RE.findall(target)
    if len(blocks) != len(marker_hits):
        return True, frozenset(), "malformed or unclosed aimba-retroactive-attestation block"
    commits: set[str] = set()
    for raw_json in blocks:
        try:
            data = _load_json_no_duplicate_keys(raw_json)
        except (ValueError, TypeError):
            return True, frozenset(), "invalid JSON in aimba-retroactive-attestation block"
        if not isinstance(data, dict):
            return True, frozenset(), "aimba-retroactive-attestation payload must be a JSON object"
        keys = set(data.keys())
        if not ({"version", "attested_commits"} <= keys <= _ALLOWED_ATTESTATION_KEYS):
            return True, frozenset(), "aimba-retroactive-attestation keys are invalid"
        if data.get("version") != 1 or isinstance(data.get("version"), bool):
            return True, frozenset(), "aimba-retroactive-attestation version must be 1"
        if "reason" in data and (not isinstance(data["reason"], str) or not data["reason"].strip()):
            return True, frozenset(), "aimba-retroactive-attestation reason must be a non-empty string"
        raw_commits = data.get("attested_commits")
        if not isinstance(raw_commits, list) or not raw_commits:
            return True, frozenset(), "aimba-retroactive-attestation attested_commits must be a non-empty list"
        if any(not isinstance(sha, str) or not _HEX40_RE.fullmatch(sha) for sha in raw_commits):
            return True, frozenset(), "aimba-retroactive-attestation contains invalid 40-char lowercase SHA"
        commits.update(raw_commits)
    return True, frozenset(commits), None


def _extract_linked_issue_numbers(
    sources: list[tuple[str, bool]], *, default_repo: str = ""
) -> set[tuple[str, int]]:
    issues: set[tuple[str, int]] = set()
    norm_default = default_repo.casefold().strip()
    for text, strip_md in sources:
        if not text:
            continue
        target = "\n".join(strip_markdown_blocks(text)) if strip_md else text
        for clause in _ISSUE_CLAUSE_RE.finditer(target):
            for m in _ISSUE_NUM_RE.finditer(clause.group(0)):
                if m.group(2):
                    repo, num = m.group(1).casefold(), m.group(2)
                else:
                    repo, num = (m.group(3) or norm_default).casefold(), m.group(4)
                if num:
                    issues.add((repo or norm_default, int(num)))
    return issues


def _read_pr_commit_messages(base_sha: str | None, head_sha: str | None) -> list[str]:
    if not base_sha or not head_sha:
        raise MetadataError(
            "Cannot verify release/* PR commits: missing pull_request.base.sha or pull_request.head.sha."
        )
    for label, sha in (("base", base_sha), ("head", head_sha)):
        if not _has_commit(sha):
            raise MetadataError(
                f"Cannot verify release/* PR commits: {label} commit {sha[:12]} not found locally."
            )
    proc = _run_git(["log", "--format=%B%x1e", f"{base_sha}..{head_sha}"], check=False)
    if proc.returncode != 0:
        raise MetadataError(
            f"Cannot verify release/* PR commits: git log {base_sha[:12]}..{head_sha[:12]} failed: {proc.stderr.strip()}"
        )
    return [chunk.strip() for chunk in proc.stdout.split("\x1e") if chunk.strip()]


def _read_commit_message(sha: str) -> str | None:
    if not _has_commit(sha):
        return None
    proc = _run_git(["show", "-s", "--format=%B", sha], check=False)
    return proc.stdout if proc.returncode == 0 else None


def _release_attestation_and_supersedes_result(
    event: dict[str, Any],
    *,
    commit_messages: list[str] | None = None,
    attested_commit_reader: Callable[[str], str | None] | None = None,
) -> tuple[int, str] | None:
    """Enforce Issue #4432 hard gates for PRs targeting release/*."""
    number = event["number"]
    title = event.get("title", "") if isinstance(event.get("title"), str) else ""
    body = event.get("body", "") if isinstance(event.get("body"), str) else ""
    msgs = list(commit_messages) if commit_messages is not None else []
    scan_sources: list[tuple[str, str, bool]] = [
        ("PR title", title, True),
        ("PR body", body, True),
        *((f"commit #{idx + 1}", msg, False) for idx, msg in enumerate(msgs)),
    ]

    # Rule B: ban Aimba-Supersedes-Commit PR-replacement bypasses (title, body, commits).
    for source_name, text, strip_md in scan_sources:
        if _has_supersedes_declaration(text, strip_markdown=strip_md):
            return 1, (
                f"PR #{number} contains a forbidden Aimba-Supersedes-Commit declaration in {source_name}.\n"
                "Reason: replacing or abandoning older PRs via Aimba-Supersedes-Commit is prohibited (Issue #4432).\n"
                "Fix: remove Aimba-Supersedes-Commit and converge the issue via additive patch commits in the same unit."
            )

    # Rule A: restrict retroactive attestation PRs (title, body, commits; no label exemptions).
    found_attestation = False
    attested_commits: set[str] = set()
    for source_name, text, strip_md in scan_sources:
        found, commits, err = _parse_attestation_commits_strict(text, strip_markdown=strip_md)
        if err is not None:
            return 1, (
                f"PR #{number} has invalid aimba-retroactive-attestation block in {source_name}: {err}.\n"
                "Reason: retroactive attestation declarations are validated fail-closed (Issue #4432)."
            )
        if found:
            found_attestation = True
            attested_commits.update(commits)

    if not found_attestation:
        return None

    # Allow if attesting <= 1 commit OR scoped strictly to exactly 1 linked issue.
    if len(attested_commits) <= 1:
        return None

    issue_sources: list[tuple[str, bool]] = [
        (title, True),
        (body, True),
        *((msg, False) for msg in msgs),
    ]
    unreadable_shas: list[str] = []
    for sha in sorted(attested_commits):
        attested_msg = attested_commit_reader(sha) if attested_commit_reader is not None else None
        if attested_msg is None:
            unreadable_shas.append(sha[:12])
        else:
            issue_sources.append((attested_msg, False))
    if unreadable_shas:
        return 1, (
            f"PR #{number} attests {len(attested_commits)} commits, but attested commit(s) "
            f"{', '.join(unreadable_shas)} could not be read locally to verify single-issue scope.\n"
            "Reason: multi-commit retroactive attestation fails closed when attested commit metadata "
            "is unavailable (Issue #4432).\n"
            "Fix: ensure all attested commit SHAs exist in local Git history or split into single-commit PRs."
        )

    base_repo = event.get("base_repo", "") if isinstance(event.get("base_repo"), str) else ""
    linked_issues = sorted(_extract_linked_issue_numbers(issue_sources, default_repo=base_repo))
    if len(linked_issues) == 1:
        return None

    issue_desc = (
        "0 linked issues (no-issue / unbound)"
        if not linked_issues
        else f"{len(linked_issues)} linked issues ({', '.join(f'{r}#{i}' if r else f'#{i}' for r, i in linked_issues)})"
    )
    return 1, (
        f"PR #{number} bundles {len(attested_commits)} retroactively attested commits across {issue_desc}.\n"
        "Reason: retroactive attestation PRs targeting release/* must either attest <= 1 commit "
        "or bind strictly to exactly 1 issue (no label exemptions; Issue #4432).\n"
        "Fix: split retroactive attestations into single-issue PRs (or single-commit PRs) and link the issue explicitly."
    )

def evaluate(event: dict[str, Any], active: str | None, today: date | None = None,
             active_problem: str | None = None,
             release_tips: list[tuple[date, str, str]] | None = None,
             lineage_checker: Callable[
                 [int, str, str | None, str | None, list[tuple[date, str, str]]],
                 tuple[int, str] | None,
             ] | None = None,
             commit_messages: list[str] | None = None,
             attested_commit_reader: Callable[[str], str | None] | None = None) -> tuple[int, str]:
    """Return (exit code, explanation)."""
    today = today if today is not None else current_cst_date()
    base, head = event["base_ref"], event["head_ref"]
    for result in (_invalid_release_ref(event["number"], base, "base"),
                   _invalid_release_ref(event["number"], head, "head"),
                   _future_release_ref(event["number"], base, valid_release_branch(base), today, "base"),
                   _future_release_ref(event["number"], head, valid_release_branch(head), today, "head"),
                   _invalid_hotfix_ref(event["number"], base, "base"),
                   _invalid_hotfix_ref(event["number"], head, "head"),
                   _future_hotfix_ref(event["number"], base, valid_hotfix_branch(base), today, "base"),
                   _future_hotfix_ref(event["number"], head, valid_hotfix_branch(head), today, "head")):
        if result is not None: return result
    release_base = _release_base_result(event["number"], base, active, active_problem)
    if release_base is not None:
        if release_base[0] != 0:
            return release_base
        governance_block = _release_attestation_and_supersedes_result(
            event,
            commit_messages=commit_messages,
            attested_commit_reader=attested_commit_reader,
        )
        if governance_block is not None:
            return governance_block
        return release_base
    if base != "main": return 0, f"Allowed: PR base is {base!r}, not main or a release branch."
    promotion = _release_promotion_result(event, active, today, active_problem)
    if promotion is not None: return promotion
    hotfix = _hotfix_promotion_result(event, release_tips=release_tips, lineage_checker=lineage_checker)
    if hotfix is not None: return hotfix
    return _main_base_result(event, active, active_problem)


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]

    if len(args) != 1:
        print("Usage: check_pr_base_release_guard.py EVENT_JSON", file=sys.stderr)
        return 2

    try:
        event = parse_event(args[0])
        today_cst = current_cst_date()

        base_ref = event["base_ref"]
        base_date = valid_release_branch(base_ref)
        # Invalid/future release or hotfix refs are rejected locally before any network call.
        head_ref = event["head_ref"]
        head_ref_invalid = (
            _invalid_release_ref(event["number"], head_ref, "head") is not None
            or _future_release_ref(event["number"], head_ref, valid_release_branch(head_ref), today_cst, "head") is not None
            or _invalid_hotfix_ref(event["number"], head_ref, "head") is not None
            or _future_hotfix_ref(event["number"], head_ref, valid_hotfix_branch(head_ref), today_cst, "head") is not None
        )
        if (
            (base_ref == "main" and not head_ref_invalid)
            or (base_date is not None and base_date <= today_cst and not head_ref_invalid)
        ):
            active, active_problem, release_tips = discover_remote_releases(
                today=today_cst
            )
        else:
            active = None
            active_problem = None
            release_tips = []

        is_active_release_base = (
            base_date is not None and base_date <= today_cst and base_ref == active
        )
        pr_commit_messages = (
            _read_pr_commit_messages(event.get("base_sha"), event.get("head_sha"))
            if is_active_release_base
            else []
        )
        code, message = evaluate(
            event,
            active,
            today=today_cst,
            active_problem=active_problem,
            release_tips=release_tips,
            commit_messages=pr_commit_messages,
            attested_commit_reader=_read_commit_message if is_active_release_base else None,
        )

        if code == 1:
            print(f"::error::{message.replace(chr(10), ' ')}", file=sys.stderr)
            print(message, file=sys.stderr)
            write_summary(
                "## PR Base Release Guard: BLOCKED\n\n"
                f"```\n{message}\n```\n"
            )
        else:
            print(message)
            write_summary(
                "## PR Base Release Guard: PASSED\n\n"
                f"{message}\n"
            )

        return code

    except (
        MetadataError,
        OSError,
        subprocess.SubprocessError,
        UnicodeError,
    ) as exc:
        message = f"PR Base Release Guard infrastructure failure: {exc}"
        print(f"::error::{message}", file=sys.stderr)
        print(message, file=sys.stderr)

        try:
            write_summary(
                "## PR Base Release Guard: INFRASTRUCTURE FAILURE\n\n"
                f"{message}\n"
            )
        except OSError as summary_error:
            print(f"Cannot write step summary: {summary_error}", file=sys.stderr)

        return 2


if __name__ == "__main__":
    sys.exit(main())
