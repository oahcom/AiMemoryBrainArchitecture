#!/usr/bin/env python3
"""Fail closed when an ordinary pull request targets main instead of the active release."""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import date

RELEASE_RE = re.compile(r"release/([0-9]{4}-[0-9]{2}-[0-9]{2})\Z")
REPOSITORY_RE = re.compile(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+\Z")
PAGE_SIZE = 100


class GuardError(RuntimeError):
    """Raised when required GitHub evidence is unavailable or malformed."""


def release_date(branch: str) -> date | None:
    match = RELEASE_RE.fullmatch(branch) if isinstance(branch, str) else None
    if not match:
        return None
    try:
        return date.fromisoformat(match.group(1))
    except ValueError:
        return None


def latest_release(branches: list[str]) -> str | None:
    candidates = [(release_date(name), name) for name in branches]
    valid = [(day, name) for day, name in candidates if day is not None]
    return max(valid)[1] if valid else None


def read_release_branches(repository: str, token: str, api_url: str) -> list[str]:
    if not REPOSITORY_RE.fullmatch(repository):
        raise GuardError("GITHUB_REPOSITORY is missing or malformed")
    if not token:
        raise GuardError("GITHUB_TOKEN is unavailable; cannot establish active release")
    names: list[str] = []
    page = 1
    while True:
        url = (
            f"{api_url.rstrip('/')}/repos/{repository}/branches"
            f"?per_page={PAGE_SIZE}&page={page}"
        )
        request = urllib.request.Request(
            url,
            headers={
                "Accept": "application/vnd.github+json",
                "Authorization": f"Bearer {token}",
                "X-GitHub-Api-Version": "2022-11-28",
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                payload = json.loads(response.read())
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError,
                OSError, json.JSONDecodeError) as exc:
            raise GuardError(f"cannot read repository branches (page {page}): {exc}") from exc
        if not isinstance(payload, list):
            raise GuardError(f"GitHub returned an invalid branches response on page {page}")
        for item in payload:
            if not isinstance(item, dict) or not isinstance(item.get("name"), str):
                raise GuardError(f"GitHub returned a malformed branch on page {page}")
            names.append(item["name"])
        if len(payload) < PAGE_SIZE:
            return names
        page += 1
        if page > 1000:
            raise GuardError("branch pagination exceeded the safety limit")


def evaluate(
    event: dict, branches: list[str], repository: str | None = None
) -> tuple[bool, str]:
    pull = event.get("pull_request") if isinstance(event, dict) else None
    if not isinstance(pull, dict):
        raise GuardError("pull_request event payload is missing pull_request")
    base = pull.get("base")
    head = pull.get("head")
    labels = pull.get("labels")
    if not isinstance(base, dict) or not isinstance(base.get("ref"), str):
        raise GuardError("pull_request base ref is missing or malformed")
    if not isinstance(head, dict) or not isinstance(head.get("ref"), str):
        raise GuardError("pull_request head ref is missing or malformed")
    if not isinstance(labels, list):
        raise GuardError("pull_request labels are missing or malformed")

    base_ref = base["ref"]
    head_ref = head["ref"]
    base_repo = base.get("repo")
    if isinstance(base_repo, dict):
        target_repository = base_repo.get("full_name")
        if not isinstance(target_repository, str) or not REPOSITORY_RE.fullmatch(target_repository):
            raise GuardError("pull_request base repository is missing or malformed")
    elif base_repo is None:
        target_repository = repository or os.environ.get("GITHUB_REPOSITORY", "")
        if not isinstance(target_repository, str) or not REPOSITORY_RE.fullmatch(target_repository):
            raise GuardError("target repository is missing or malformed")
    else:
        raise GuardError("pull_request base repository is malformed")
    if not base_ref.strip() or base_ref != base_ref.strip():
        raise GuardError("pull_request base ref is empty or contains surrounding whitespace")
    if not head_ref.strip() or head_ref != head_ref.strip():
        raise GuardError("pull_request head ref is empty or contains surrounding whitespace")
    label_names = {
        item["name"] for item in labels
        if isinstance(item, dict) and isinstance(item.get("name"), str)
    }
    active = latest_release(branches)
    if active is None:
        if base_ref == "main":
            return True, "no valid release/YYYY-MM-DD branch exists; guard is not applicable"
        return True, f"PR base is {base_ref!r}; no valid release branch exists"

    if base_ref.startswith("release/") and base_ref != active:
        return False, (
            f"pull requests must target the latest release branch {active}, not {base_ref}. "
            f"Run: gh pr edit {pull.get('number', '<PR_NUMBER>')} --base {active}"
        )
    if base_ref != "main":
        return True, f"PR base is {base_ref!r}; no main-base violation"
    if "allow-main-base" in label_names:
        return True, "allow-main-base label explicitly permits this infrastructure PR"
    head_repo = head.get("repo")
    head_repository = head_repo.get("full_name") if isinstance(head_repo, dict) else None
    same_repository = (
        isinstance(head_repository, str)
        and REPOSITORY_RE.fullmatch(head_repository) is not None
        and head_repository.casefold() == target_repository.casefold()
    )
    if release_date(head_ref) is not None and same_repository:
        return True, f"release promotion from {head_ref} is permitted"

    return False, (
        f"ordinary pull requests must target {active}, not main. "
        f"Run: gh pr edit {pull.get('number', '<PR_NUMBER>')} --base {active}"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--event", required=True, help="GitHub pull_request event JSON")
    args = parser.parse_args()
    try:
        with open(args.event, encoding="utf-8") as stream:
            event = json.load(stream)
        repository = os.environ.get("GITHUB_REPOSITORY", "")
        branches = read_release_branches(
            repository,
            os.environ.get("GITHUB_TOKEN", ""),
            os.environ.get("GITHUB_API_URL", "https://api.github.com"),
        )
        allowed, message = evaluate(event, branches, repository=repository)
    except (OSError, json.JSONDecodeError, GuardError) as exc:
        print(f"::error::{exc}", file=sys.stderr)
        return 2
    print(message)
    if not allowed:
        print(f"::error::{message}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
