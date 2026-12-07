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
from typing import Any


REF_PREFIX = "refs/heads/release/"
DATE_RE = re.compile(r"^release/(\d{4}-\d{2}-\d{2})$")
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


def current_cst_date() -> date:
    """Return the current calendar date in CST (UTC+08:00)."""
    return datetime.now(CST_TZ).date()


class MetadataError(Exception):
    """Invalid event metadata or remote Git response."""


def parse_event(path: str) -> dict[str, Any]:
    """Load and validate the GitHub pull_request event."""
    try:
        event = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise MetadataError(f"Cannot read event JSON: {exc}") from exc

    if not isinstance(event, dict):
        raise MetadataError("Event must be a JSON object")

    pr = event.get("pull_request")
    if not isinstance(pr, dict):
        raise MetadataError("Missing pull_request object")

    number = pr.get("number")
    base = pr.get("base")
    head = pr.get("head")
    labels = pr.get("labels")
    body = pr.get("body", "")

    if not isinstance(number, int) or isinstance(number, bool) or number <= 0:
        raise MetadataError("Invalid pull request number")
    if not isinstance(base, dict) or not isinstance(base.get("ref"), str):
        raise MetadataError("Invalid pull_request.base.ref")
    if not isinstance(head, dict) or not isinstance(head.get("ref"), str):
        raise MetadataError("Invalid pull_request.head.ref")
    if not isinstance(labels, list):
        raise MetadataError("Invalid pull_request.labels")
    if body is None:
        body = ""
    elif not isinstance(body, str):
        raise MetadataError("Invalid pull_request.body")

    base_repo = base.get("repo")
    if (
        not isinstance(base_repo, dict)
        or not isinstance(base_repo.get("full_name"), str)
        or not base_repo["full_name"].strip()
        or base_repo["full_name"] != base_repo["full_name"].strip()
    ):
        raise MetadataError("Invalid pull_request.base.repo.full_name")
    # GitHub may set head.repo to null for deleted/unavailable repositories.
    # Missing repository identity is invalid metadata, never an implicit fork.
    head_repo = head.get("repo")
    if (
        not isinstance(head_repo, dict)
        or not isinstance(head_repo.get("full_name"), str)
        or not head_repo["full_name"].strip()
        or head_repo["full_name"] != head_repo["full_name"].strip()
    ):
        raise MetadataError("Invalid pull_request.head.repo.full_name")
    is_same_repo = (
        head_repo["full_name"].casefold()
        == base_repo["full_name"].casefold()
    )

    names = []
    for label in labels:
        if not isinstance(label, dict) or not isinstance(label.get("name"), str):
            raise MetadataError("Invalid pull request label metadata")
        names.append(label["name"].strip().casefold())

    if not base["ref"] or base["ref"] != base["ref"].strip():
        raise MetadataError(
            "Invalid pull_request.base.ref: empty or surrounding whitespace"
        )
    if not head["ref"] or head["ref"] != head["ref"].strip():
        raise MetadataError(
            "Invalid pull_request.head.ref: empty or surrounding whitespace"
        )

    return {
        "number": number,
        "base_ref": base["ref"],
        "head_ref": head["ref"],
        "labels": names,
        "body": body,
        "is_same_repo": is_same_repo,
    }


def valid_release_branch(ref: str) -> date | None:
    """Return the date only for an exact, valid release/YYYY-MM-DD ref."""
    match = DATE_RE.fullmatch(ref)
    if not match:
        return None

    try:
        parsed = date.fromisoformat(match.group(1))
    except ValueError:
        return None

    if parsed.isoformat() != match.group(1):
        return None

    return parsed


def parse_remote_refs(output: str) -> list[tuple[date, str]]:
    """Parse git ls-remote output, rejecting malformed metadata."""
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
            releases.append((parsed, branch))

    return sorted(releases, key=lambda item: item[0], reverse=True)


def discover_active_release(
    today: date | None = None,
) -> tuple[str | None, str | None]:
    """Return a remotely verified active release and any fail-closed reason."""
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
    releases = [
        item for item in parse_remote_refs(result.stdout)
        if item[0] <= today_cst
    ]

    if not releases:
        return (
            None,
            "No valid active release could be verified from remote refs.",
        )

    active_date, active_ref = releases[0]
    active_age = today_cst - active_date

    if active_age > timedelta(days=1):
        return (
            None,
            f"Active release expired: {active_ref} is "
            f"{active_age.days} CST days old; maximum allowed age is 1 day.",
        )

    return active_ref, None


def has_stale_carryover_exception(event: dict[str, Any]) -> bool:
    """Return True when an older release carryover defect exception is explicitly declared."""
    if CARRYOVER_LABEL in event["labels"]:
        return True
    body = event.get("body", "")
    if not isinstance(body, str) or not body:
        return False
    cleaned_body = HTML_COMMENT_RE.sub("", body)
    # Only top-level prose is an authorization signal. Markdown examples and
    # indented code must never manufacture a carryover declaration.
    prose_lines: list[str] = []
    fence_char: str | None = None
    fence_length = 0
    for line in cleaned_body.splitlines():
        if fence_char is not None:
            closing = re.match(r"^ {0,3}(`+|~+)[ \t]*$", line)
            if (
                closing
                and closing.group(1)[0] == fence_char
                and len(closing.group(1)) >= fence_length
            ):
                fence_char = None
                fence_length = 0
            continue

        if line.startswith(("    ", "\t")):
            continue
        opening = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", line)
        if opening:
            marker = opening.group(1)
            info = opening.group(2)
            if marker[0] == "~" or "`" not in info:
                fence_char = marker[0]
                fence_length = len(marker)
                continue
        prose_lines.append(line)

    for match in CARRYOVER_REASON_RE.finditer("\n".join(prose_lines)):
        reason = match.group(1).strip()
        if reason and reason.casefold() not in CARRYOVER_PLACEHOLDERS:
            return True
    return False


def write_summary(message: str) -> None:
    """Append a report when running in GitHub Actions."""
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as stream:
            stream.write(message.rstrip() + "\n")


def evaluate(
    event: dict[str, Any],
    active: str | None,
    today: date | None = None,
    active_problem: str | None = None,
) -> tuple[int, str]:
    """Return (exit code, explanation)."""
    today_cst = today if today is not None else current_cst_date()
    number = event["number"]
    base_ref = event["base_ref"]
    head_ref = event["head_ref"]
    base_date = valid_release_branch(base_ref)
    head_date = valid_release_branch(head_ref)

    if base_ref.startswith("release/") and base_date is None:
        message = (
            f"PR #{number} targets invalid release branch {base_ref!r}.\n"
            "Reason: branches under release/ must use an exact valid calendar "
            "date format release/YYYY-MM-DD."
        )
        return 1, message

    if head_ref.startswith("release/") and head_date is None:
        message = (
            f"PR #{number} uses invalid release branch {head_ref!r}.\n"
            "Reason: branches under release/ must use an exact valid calendar "
            "date format release/YYYY-MM-DD."
        )
        return 1, message

    if base_date is not None and base_date > today_cst:
        message = (
            f"PR #{number} targets future release branch {event['base_ref']} "
            f"(today CST is {today_cst.isoformat()}).\n"
            "Reason: pre-creating or targeting a next-day/future release/YYYY-MM-DD "
            "branch is strictly forbidden.\n"
            f"Fix: retarget PR #{number} to today's active release branch "
            f"(<= release/{today_cst.isoformat()})."
        )
        return 1, message

    if head_date is not None and head_date > today_cst:
        message = (
            f"PR #{number} uses future release branch {event['head_ref']} "
            f"(today CST is {today_cst.isoformat()}).\n"
            "Reason: pre-creating or using a next-day/future release/YYYY-MM-DD "
            "branch is strictly forbidden."
        )
        return 1, message

    if base_date is not None and base_ref != active:
        active_description = active or "no active release branch could be verified"
        message = (
            f"PR #{number} targets stale release base {base_ref!r}; "
            f"active release is {active_description}.\n"
            "Reason: release bases must be today's active release branch; "
            "older or non-active release bases are blocked fail-closed."
        )
        if active_problem:
            message += f"\nActive release status: {active_problem}"
        if active is not None:
            message += f"\nFix: gh pr edit {number} --base {active}"
        else:
            message += (
                "\nFix: verify or create the active release branch, then run "
                f"gh pr edit {number} --base <verified active release>."
            )
        return 1, message

    if base_date is not None and base_ref == active:
        return 0, f"Allowed: PR base is the active release branch {active}."

    if base_ref != "main":
        return 0, f"Allowed: PR base is {base_ref!r}, not main or a release branch."

    if head_date is not None:
        if not event["is_same_repo"]:
            message = (
                f"PR #{number} attempts to promote fork release branch "
                f"{head_ref} into main.\n"
                "Reason: only same-repository release branches may be "
                "promoted into main."
            )
            return 1, message
        if head_date == today_cst and head_ref != active:
            message = (
                f"PR #{number} promotes same-day release branch {head_ref} "
                "into main, but it is not the remotely verified active release.\n"
                "Reason: promotion requires the verified active release branch; "
                "the active release could not be confirmed or has expired."
            )
            if active_problem:
                message += f"\nActive release status: {active_problem}"
            message += (
                "\nFix: verify or create today's release branch and point this "
                "PR's head at it; do not change the PR base away from main, then "
                "re-run this guard."
            )
            return 1, message
        if head_ref == active:
            if head_date == today_cst:
                return 0, f"Allowed: same-day release promotion PR ({head_ref} -> main)."
            return 0, f"Allowed: active release promotion PR ({head_ref} -> main)."
        if has_stale_carryover_exception(event):
            return (
                0,
                f"Allowed: stale release defect-carryover PR ({head_ref} -> main) "
                "with explicit carryover declaration.",
            )
        message = (
            f"PR #{number} attempts to merge non-same-day release branch "
            f"{head_ref} into main (today CST is {today_cst.isoformat()}).\n"
            "Reason: only today's release branch may be promoted into main.\n"
            "Exception (unresolved defect carryover on an older release): "
            f"add label '{CARRYOVER_LABEL}' or include a non-empty "
            "'STALE_RELEASE_CARRYOVER_REASON: <reason>' line in the PR body."
        )
        if active_problem:
            message += f"\nActive release status: {active_problem}"
        return 1, message

    if "allow-main-base" in event["labels"]:
        return 0, "Allowed: explicit allow-main-base label."

    if active is None:
        message = (
            f"PR #{number} targets main, but no valid active release branch "
            "could be verified.\n"
            "Reason: main-base PRs are blocked fail-closed when the active "
            "release cannot be determined.\n"
            "Infrastructure PR exception: add the allow-main-base label."
        )
        if active_problem:
            message += f"\nActive release status: {active_problem}"
        message += (
            "\nFix: create or verify the active release branch, then run "
            f"gh pr edit {number} --base <verified active release>."
        )
        return 1, message

    command = f"gh pr edit {number} --base {active}"

    message = (
        f"PR #{number} targets main, but the active release branch is "
        f"{active}.\n"
        f"Reason: daily business PRs must target the active release train.\n"
        f"Fix: {command}\n"
        "Infrastructure PR exception: add the allow-main-base label."
    )
    return 1, message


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
        # Invalid/future release refs are rejected locally before any network call.
        if base_ref == "main" or (
            base_date is not None and base_date <= today_cst
        ):
            active, active_problem = discover_active_release(
                today=today_cst
            )
        else:
            active = None
            active_problem = None

        code, message = evaluate(
            event,
            active,
            today=today_cst,
            active_problem=active_problem,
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
