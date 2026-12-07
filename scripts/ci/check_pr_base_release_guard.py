#!/usr/bin/env python3
"""Fail-closed PR base guard for daily release branches."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from datetime import date
from pathlib import Path
from typing import Any


REF_PREFIX = "refs/heads/release/"
DATE_RE = re.compile(r"^release/(\d{4}-\d{2}-\d{2})$")
SHA_RE = re.compile(r"^(?:[0-9a-fA-F]{40}|[0-9a-fA-F]{64})$")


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

    if not isinstance(number, int) or isinstance(number, bool) or number <= 0:
        raise MetadataError("Invalid pull request number")
    if not isinstance(base, dict) or not isinstance(base.get("ref"), str):
        raise MetadataError("Invalid pull_request.base.ref")
    if not isinstance(head, dict) or not isinstance(head.get("ref"), str):
        raise MetadataError("Invalid pull_request.head.ref")
    if not isinstance(labels, list):
        raise MetadataError("Invalid pull_request.labels")

    base_ref = base["ref"]
    head_ref = head["ref"]
    if not base_ref or base_ref != base_ref.strip():
        raise MetadataError(
            "Invalid pull_request.base.ref: empty or surrounding whitespace"
        )
    if not head_ref or head_ref != head_ref.strip():
        raise MetadataError(
            "Invalid pull_request.head.ref: empty or surrounding whitespace"
        )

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

    return {
        "number": number,
        "base_ref": base["ref"],
        "head_ref": head["ref"],
        "labels": names,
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


def discover_active_release() -> str | None:
    """Read remote release refs; infrastructure errors must not mean no release."""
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

    releases = parse_remote_refs(result.stdout)
    return releases[0][1] if releases else None


def write_summary(message: str) -> None:
    """Append a report when running in GitHub Actions."""
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as stream:
            stream.write(message.rstrip() + "\n")


def evaluate(event: dict[str, Any], active: str | None) -> tuple[int, str]:
    """Return (exit code, explanation)."""
    base_ref = event["base_ref"]

    if base_ref == "main":
        if active is None:
            return 0, "Allowed: no valid active release branch exists."

        if "allow-main-base" in event["labels"]:
            return 0, "Allowed: explicit allow-main-base label."

        if (
            event["is_same_repo"]
            and valid_release_branch(event["head_ref"]) is not None
        ):
            return 0, "Allowed: release promotion PR."

        number = event["number"]
        command = f"gh pr edit {number} --base {active}"
        message = (
            f"PR #{number} targets main, but the active release branch is "
            f"{active}.\n"
            "Reason: daily business PRs must target the active release train.\n"
            f"Fix: {command}\n"
            "Infrastructure PR exception: add the allow-main-base label."
        )
        return 1, message

    if base_ref.startswith("release/"):
        if active is None:
            return 0, "Allowed: no valid active release branch exists."
        if base_ref != active:
            command = f"gh pr edit {event['number']} --base {active}"
            message = (
                f"PR #{event['number']} targets stale release base {base_ref!r}, "
                f"but the latest valid release branch is {active}.\n"
                "Reason: PRs must target the latest active release train.\n"
                f"Fix: {command}"
            )
            return 1, message
        return 0, f"Allowed: PR base is the active release branch {active}."

    return 0, f"Allowed: PR base is {base_ref!r}, not main or a release branch."


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]

    if len(args) != 1:
        print("Usage: check_pr_base_release_guard.py EVENT_JSON", file=sys.stderr)
        return 2

    try:
        event = parse_event(args[0])

        base_ref = event["base_ref"]
        if base_ref == "main" or base_ref.startswith("release/"):
            active = discover_active_release()
        else:
            active = None
        code, message = evaluate(event, active)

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
