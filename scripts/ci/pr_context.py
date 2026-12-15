#!/usr/bin/env python3
"""Resolve CI context for pull_request, merge_group and push events.

The merge queue payload does not contain a pull_request object. For merge_group
events, PR_NUMBER and PR_BODY are therefore resolved through GitHub's
commit-associated-pull-requests API.

A push event has no pull request at all. Its changed set is derived from the
payload's `before`/`after` commits, and PR_BODY is empty by construction: every
body-dependent exemption (BILINGUAL-MANIFEST, BILINGUAL-EXCEPTION) is absent,
so the consumer takes its strict path instead of a skipped one.

Resolution is fail-closed: missing, ambiguous, malformed, or inaccessible
context never becomes an empty successful result.

Usage:
    python3 scripts/ci/pr_context.py --github-env
    python3 scripts/ci/pr_context.py --json
"""

from __future__ import annotations

import argparse
import json
import os
import re
import ssl
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any


class PrContextError(Exception):
    """Raised when the current event's PR context cannot be resolved."""


SLEEP = time.sleep
HTTP_FETCHER = None

SHA_PATTERN = re.compile(r"^[0-9a-f]{40}$")
RATE_LIMIT_DELAYS = (5, 15, 45)
HTTP_RETRY_STATUSES = frozenset({403, 429})

# GitHub sends this as `before` for a push that created a branch.
ZERO_SHA = "0" * 40

REPO_ROOT = Path(__file__).resolve().parents[2]

CONTEXT_FIELDS = (
    "PR_NUMBER",
    "PR_BODY",
    "BASE_SHA",
    "HEAD_SHA",
)
OPTIONAL_CONTEXT_FIELDS = (
    "PR_HEAD_REF",
)


def _required_string(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value:
        raise PrContextError(f"{field} is missing or invalid")
    return value


def _required_sha(value: Any, field: str) -> str:
    value = _required_string(value, field)
    if not SHA_PATTERN.fullmatch(value):
        raise PrContextError(f"{field} is not a valid SHA")
    return value


def _required_number(value: Any) -> str:
    if isinstance(value, bool):
        raise PrContextError("PR_NUMBER is missing or invalid")

    if isinstance(value, int):
        number = value
    elif isinstance(value, str) and value.isdigit():
        number = int(value)
    else:
        raise PrContextError("PR_NUMBER is missing or invalid")

    if number < 1:
        raise PrContextError("PR_NUMBER is missing or invalid")

    return str(number)


def _payload_object(value: Any, field: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise PrContextError(f"{field} is missing or invalid")
    return value


def _nested_value(
    value: dict[str, Any],
    *keys: str,
) -> Any:
    current: Any = value

    for key in keys:
        if not isinstance(current, dict):
            return None
        current = current.get(key)

    return current


def read_event_payload() -> dict[str, Any]:
    event_path = os.environ.get("GITHUB_EVENT_PATH", "").strip()

    if not event_path:
        raise PrContextError("GITHUB_EVENT_PATH is missing")

    try:
        raw = Path(event_path).read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        raise PrContextError(
            f"cannot read GitHub event payload: {exc}"
        ) from exc

    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise PrContextError(
            "GitHub event payload contains invalid JSON"
        ) from exc

    if not isinstance(payload, dict):
        raise PrContextError(
            "GitHub event payload must be a JSON object"
        )

    return payload


def _api_url() -> str:
    value = os.environ.get(
        "GITHUB_API_URL",
        "https://api.github.com",
    ).rstrip("/")

    if not value.startswith(("https://", "http://")):
        raise PrContextError("GITHUB_API_URL is invalid")

    return value


def _repository() -> tuple[str, str]:
    repository = os.environ.get("GITHUB_REPOSITORY", "").strip()

    parts = repository.split("/")

    if len(parts) != 2 or not all(parts):
        raise PrContextError(
            "GITHUB_REPOSITORY must be owner/repository"
        )

    return parts[0], parts[1]


def _default_http_fetcher(
    url: str,
    headers: dict[str, str],
    context: ssl.SSLContext | None,
    timeout: int,
) -> tuple[int, bytes]:
    request = urllib.request.Request(
        url,
        method="GET",
        headers=headers,
    )

    try:
        with urllib.request.urlopen(
            request,
            timeout=timeout,
            context=context,
        ) as response:
            return response.status, response.read()

    except urllib.error.HTTPError as exc:
        try:
            return exc.code, exc.read()
        finally:
            exc.close()

    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise PrContextError(
            f"GitHub API request failed: {exc}"
        ) from exc


def _fetch_associated_pulls(head_sha: str) -> list[dict[str, Any]]:
    token = os.environ.get("GITHUB_TOKEN", "").strip()

    if not token:
        raise PrContextError(
            "GITHUB_TOKEN is required to resolve merge-group PR context"
        )

    owner, repository = _repository()

    url = (
        f"{_api_url()}/repos/{owner}/{repository}"
        f"/commits/{head_sha}/pulls"
    )

    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": "Bearer " + token,
        "X-GitHub-Api-Version": "2022-11-28",
    }

    context = None
    if os.environ.get("GITHUB_API_INSECURE") == "1":
        context = ssl._create_unverified_context()

    fetcher = HTTP_FETCHER or _default_http_fetcher

    for attempt in range(len(RATE_LIMIT_DELAYS) + 1):
        try:
            status, raw = fetcher(
                url,
                headers,
                context,
                30,
            )
        except PrContextError:
            raise
        except Exception as exc:
            raise PrContextError(
                f"GitHub API request failed: {exc}"
            ) from exc

        if not isinstance(status, int) or not isinstance(raw, bytes):
            raise PrContextError(
                "GitHub API fetcher returned an invalid response"
            )

        if status == 200:
            try:
                result = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise PrContextError(
                    "GitHub API returned invalid JSON"
                ) from exc

            if not isinstance(result, list):
                raise PrContextError(
                    "GitHub API returned a non-array pull request response"
                )

            if not all(isinstance(item, dict) for item in result):
                raise PrContextError(
                    "GitHub API returned an invalid pull request entry"
                )

            return result

        if status == 401:
            raise PrContextError(
                "GitHub API authentication failed (HTTP 401)"
            )

        if status in HTTP_RETRY_STATUSES or status >= 500:
            if attempt < len(RATE_LIMIT_DELAYS):
                SLEEP(RATE_LIMIT_DELAYS[attempt])
                continue

            if status == 403:
                raise PrContextError(
                    "GitHub API access forbidden (HTTP 403)"
                )

            raise PrContextError(
                f"GitHub API returned HTTP {status}"
            )

        raise PrContextError(
            f"GitHub API returned HTTP {status}"
        )

    raise PrContextError(
        "GitHub API rate limit persisted after retries"
    )


def _resolve_associated_pull(
    head_sha: str,
) -> dict[str, Any]:
    candidates = _fetch_associated_pulls(head_sha)

    if len(candidates) == 1:
        return candidates[0]

    if not candidates:
        raise PrContextError(
            "no pull request is associated with the merge-group HEAD_SHA"
        )

    matching: list[dict[str, Any]] = []

    for candidate in candidates:
        merge_sha = candidate.get("merge_commit_sha")
        candidate_head_sha = _nested_value(
            candidate,
            "head",
            "sha",
        )

        if merge_sha == head_sha or candidate_head_sha == head_sha:
            matching.append(candidate)

    if len(matching) != 1:
        raise PrContextError(
            "multiple associated pull requests cannot be uniquely identified "
            "by HEAD_SHA"
        )

    return matching[0]


def _fetch_pull_request(number: str) -> dict[str, Any]:
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    if not token:
        raise PrContextError(
            "GITHUB_TOKEN is required to fetch live pull request data"
        )

    owner, repository = _repository()
    url = f"{_api_url()}/repos/{owner}/{repository}/pulls/{number}"
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    context = (
        ssl._create_unverified_context()
        if os.environ.get("GITHUB_API_INSECURE") == "1"
        else None
    )
    fetcher = HTTP_FETCHER or _default_http_fetcher

    for attempt in range(len(RATE_LIMIT_DELAYS) + 1):
        try:
            status, raw = fetcher(url, headers, context, 30)
        except Exception as exc:
            raise PrContextError(
                f"Unable to fetch live pull request data: {exc}"
            ) from exc

        if status == 200:
            try:
                data = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise PrContextError(
                    f"GitHub pull request API returned invalid JSON: {exc}"
                ) from exc
            if not isinstance(data, dict):
                raise PrContextError(
                    "GitHub pull request API returned a non-object JSON response"
                )
            return data

        retryable = status in HTTP_RETRY_STATUSES or status >= 500
        if retryable and attempt < len(RATE_LIMIT_DELAYS):
            SLEEP(RATE_LIMIT_DELAYS[attempt])
            continue

        raise PrContextError(
            f"GitHub pull request API request failed with HTTP {status}"
        )

    raise PrContextError("Unable to fetch live pull request data")


def _pull_request_values(
    pull_request: dict[str, Any],
) -> dict[str, str]:
    number = _required_number(pull_request.get("number"))

    body = pull_request.get("body")
    if body is None:
        body = ""

    if not isinstance(body, str):
        raise PrContextError("PR_BODY is missing or invalid")

    base_sha = _required_sha(
        _nested_value(pull_request, "base", "sha"),
        "BASE_SHA",
    )

    head_sha = _required_sha(
        _nested_value(pull_request, "head", "sha"),
        "HEAD_SHA",
    )

    values = {
        "PR_NUMBER": number,
        "PR_BODY": body,
        "BASE_SHA": base_sha,
        "HEAD_SHA": head_sha,
    }
    head_ref = _nested_value(pull_request, "head", "ref")
    if head_ref is not None:
        if not isinstance(head_ref, str) or not head_ref.strip():
            raise PrContextError("PR_HEAD_REF is invalid")
        values["PR_HEAD_REF"] = head_ref.strip()
    return values


def _git(*args: str) -> subprocess.CompletedProcess[bytes]:
    try:
        return subprocess.run(
            ["git", *args],
            cwd=REPO_ROOT,
            check=False,
            capture_output=True,
        )
    except OSError as exc:
        raise PrContextError(f"cannot run git: {exc}") from exc


def _commit_sha(revision: str) -> str | None:
    """Resolve a revision to a commit SHA, or None when it does not exist."""
    completed = _git("rev-parse", "--verify", f"{revision}^{{commit}}")
    if completed.returncode != 0:
        return None
    sha = completed.stdout.decode("utf-8", "replace").strip()
    return sha if SHA_PATTERN.fullmatch(sha) else None


def _diff_changed_paths(
    base_sha: str,
    head_sha: str,
) -> list[str] | None:
    """Changed paths between two commits, or None when the range is unusable."""
    completed = _git(
        "diff",
        "--name-status",
        "--no-renames",
        base_sha,
        head_sha,
    )
    if completed.returncode != 0:
        return None

    paths: list[str] = []
    for line in completed.stdout.decode("utf-8", "replace").splitlines():
        fields = line.split("\t", 1)
        if len(fields) != 2 or fields[0] not in {"A", "M", "D"}:
            raise PrContextError(
                f"unexpected name-status record in push diff: {line!r}"
            )
        paths.append(fields[1])
    return paths


def _is_ancestor(ancestor_sha: str, descendant_sha: str) -> bool:
    """Return True iff ancestor_sha is an ancestor of descendant_sha."""
    completed = _git("merge-base", "--is-ancestor", ancestor_sha, descendant_sha)
    return completed.returncode == 0


def _is_merge_commit(commit_sha: str) -> bool:
    """Return True iff commit_sha has at least two parent commits."""
    completed = _git("rev-list", "--parents", "-n", "1", commit_sha)
    if completed.returncode != 0:
        return False
    tokens = completed.stdout.decode("utf-8", "replace").split()
    return len(tokens) >= 3 and tokens[0] == commit_sha


def resolve_push_context(payload: dict[str, Any]) -> dict[str, Any]:
    """Derive a push event's changed set from its `before`/`after` commits.

    A push carries no pull request, so `pr_body` is None and every declaration
    that would have to be read from a body is absent. That is the strict
    direction: the consumer must judge the change without an exemption.

    The base commit is the payload's `before`. A branch creation sends an
    all-zero `before`, so it degrades to `after^` and then to `HEAD~1`; if no
    valid distinct-commit range can be read, this fails closed. A verified
    distinct-commit range must satisfy `base` being an ancestor of `head`
    (rejecting force-push rollbacks and non-fast-forward ranges). An empty
    two-dot tree diff resolves with `changed_paths == []` only when `head` is
    a verified merge commit (>= 2 parents); non-merge `--allow-empty` commits
    fail closed.
    """
    after = _required_sha(payload.get("after"), "push.after")

    raw_before = payload.get("before")
    before = (
        _required_sha(raw_before, "push.before")
        if raw_before is not None
        else ""
    )

    if before and before == after:
        raise PrContextError(
            "push event before and after commits are identical"
        )

    if _commit_sha(after) is None:
        raise PrContextError(
            f"push.after commit does not exist in Git history: {after}"
        )

    candidates: list[tuple[str, str]] = []
    if before and before != ZERO_SHA:
        candidates.append((before, after))
    candidates.append((f"{after}^", after))
    candidates.append(("HEAD~1", "HEAD"))

    for base_revision, head_revision in candidates:
        base_sha = _commit_sha(base_revision)
        head_sha = _commit_sha(head_revision)
        if base_sha is None or head_sha is None or base_sha == head_sha:
            continue
        if not _is_ancestor(base_sha, head_sha):
            raise PrContextError(
                "push event base commit is not an ancestor of head commit "
                f"({base_sha}..{head_sha}); refusing non-fast-forward or "
                "force-push rollback range"
            )
        paths = _diff_changed_paths(base_sha, head_sha)
        if paths is None:
            continue
        if not paths and not _is_merge_commit(head_sha):
            raise PrContextError(
                "push event diff is empty and head commit is not a verified "
                f"merge commit ({base_sha}..{head_sha})"
            )
        return {
            "event": "push",
            "before": before or None,
            "base_sha": base_sha,
            "head_sha": head_sha,
            "changed_paths": paths,
            "pr_body": None,
        }

    raise PrContextError(
        "push event changed set cannot be derived from before/after, "
        "after^..after, or HEAD~1..HEAD"
    )


def resolve_context(live_pr: bool = False) -> dict[str, Any]:
    event_name = os.environ.get("GITHUB_EVENT_NAME", "").strip()

    if event_name not in {"pull_request", "merge_group", "push"}:
        raise PrContextError(
            f"unsupported GitHub event type: {event_name!r}"
        )

    payload = read_event_payload()

    if event_name == "push":
        # No pull request exists on push. PR_BODY is forced empty so a stray
        # environment value cannot reintroduce an exemption the event cannot
        # carry, and PR_NUMBER is left unset rather than invented.
        push = resolve_push_context(payload)
        return {
            "PR_BODY": "",
            "BASE_SHA": push["base_sha"],
            "HEAD_SHA": push["head_sha"],
            "changed_paths": push["changed_paths"],
        }

    result: dict[str, str] = {}

    # Existing canonical environment variables have highest priority.
    # An explicitly present empty PR_BODY is preserved as an empty string.
    for field in CONTEXT_FIELDS:
        if field in os.environ:
            result[field] = os.environ[field]
    for field in OPTIONAL_CONTEXT_FIELDS:
        env_val = os.environ.get(field)
        if env_val is not None and env_val.strip():
            result[field] = env_val.strip()

    if event_name == "pull_request":
        pull_request = _payload_object(
            payload.get("pull_request"),
            "pull_request",
        )

        payload_values = _pull_request_values(pull_request)

        for field in CONTEXT_FIELDS:
            if field not in result:
                result[field] = payload_values[field]
        for field in OPTIONAL_CONTEXT_FIELDS:
            if field not in result and field in payload_values:
                result[field] = payload_values[field]

        if live_pr:
            # Manual debugging only: PR workflows must not rely on this path.
            # The extra REST GET /pulls/{n} hits the installation token's
            # secondary rate limit, while bind_gov_doc_001_input.py already
            # reads the live body over GraphQL and fails closed on a change.
            live_pr_obj = _fetch_pull_request(payload_values["PR_NUMBER"])
            result["PR_BODY"] = _pull_request_values(live_pr_obj)["PR_BODY"]

    elif event_name == "merge_group":
        merge_group = _payload_object(
            payload.get("merge_group"),
            "merge_group",
        )

        # These aliases are supplied by the workflows using the event's
        # pull_request-or-merge_group expressions. The merge-group payload
        # remains the authoritative fallback for queue base and head.
        if "BASE_SHA" not in result:
            alias_base = os.environ.get("PR_BASE_SHA")
            if alias_base is not None:
                result["BASE_SHA"] = alias_base
            else:
                result["BASE_SHA"] = _required_sha(
                    merge_group.get("base_sha"),
                    "BASE_SHA",
                )

        if "HEAD_SHA" not in result:
            alias_head = os.environ.get("PR_HEAD_SHA")
            if alias_head is not None:
                result["HEAD_SHA"] = alias_head
            else:
                result["HEAD_SHA"] = _required_sha(
                    merge_group.get("head_sha"),
                    "HEAD_SHA",
                )

        result["BASE_SHA"] = _required_sha(
            result["BASE_SHA"],
            "BASE_SHA",
        )
        result["HEAD_SHA"] = _required_sha(
            result["HEAD_SHA"],
            "HEAD_SHA",
        )

        missing_pr_fields = (
            "PR_NUMBER" not in result,
            "PR_BODY" not in result,
        )

        if any(missing_pr_fields):
            candidate = _resolve_associated_pull(
                result["HEAD_SHA"]
            )

            number = _required_number(candidate.get("number"))

            body = candidate.get("body")
            if body is None:
                body = ""

            if not isinstance(body, str):
                raise PrContextError(
                    "associated pull request PR_BODY is invalid"
                )

            # Validate the associated PR's base SHA as part of validating
            # the API candidate. It never replaces the merge-group base.
            _required_sha(
                _nested_value(candidate, "base", "sha"),
                "associated pull request base.sha",
            )

            head_ref = _nested_value(candidate, "head", "ref")
            if not isinstance(head_ref, str) or not head_ref.strip():
                raise PrContextError(
                    "associated pull request head.ref is missing or invalid"
                )
            if "PR_HEAD_REF" not in result:
                result["PR_HEAD_REF"] = head_ref.strip()

            if "PR_NUMBER" not in result:
                result["PR_NUMBER"] = number

            if "PR_BODY" not in result:
                result["PR_BODY"] = body

    result["PR_NUMBER"] = _required_number(
        result.get("PR_NUMBER")
    )

    if not isinstance(result.get("PR_BODY"), str):
        raise PrContextError("PR_BODY is missing or invalid")

    result["BASE_SHA"] = _required_sha(
        result.get("BASE_SHA"),
        "BASE_SHA",
    )

    result["HEAD_SHA"] = _required_sha(
        result.get("HEAD_SHA"),
        "HEAD_SHA",
    )

    return result


def write_github_env(values: dict[str, str]) -> None:
    path = os.environ.get("GITHUB_ENV", "").strip()

    if not path:
        raise PrContextError("GITHUB_ENV is missing")

    lines: list[str] = []

    for field in (*CONTEXT_FIELDS, *OPTIONAL_CONTEXT_FIELDS):
        value = values.get(field)

        # Push events carry no pull request, so PR_NUMBER is absent instead of
        # being invented; only the fields the event actually resolved are written.
        if value is None:
            continue

        if "\n" not in value and "\r" not in value:
            lines.append(f"{field}={value}\n")
            continue

        delimiter = "PR_CONTEXT_" + os.urandom(16).hex()

        while delimiter in value:
            delimiter = "PR_CONTEXT_" + os.urandom(16).hex()

        lines.append(f"{field}<<{delimiter}\n")
        lines.append(value)
        lines.append("\n")
        lines.append(f"{delimiter}\n")

    try:
        with open(path, "a", encoding="utf-8", newline="\n") as handle:
            handle.writelines(lines)
    except OSError as exc:
        raise PrContextError(
            f"cannot write GitHub environment file: {exc}"
        ) from exc


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Resolve pull-request context for GitHub Actions."
    )

    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--github-env",
        action="store_true",
        help="Write resolved values to GITHUB_ENV.",
    )
    mode.add_argument(
        "--json",
        action="store_true",
        help="Print resolved context as JSON.",
    )
    parser.add_argument(
        "--live-pr",
        action="store_true",
        help="Fetch live PR body from GitHub API on pull_request events "
        "(manual debugging only: costs an extra REST call the PR workflows "
        "must not depend on).",
    )

    args = parser.parse_args(argv)

    try:
        values = resolve_context(live_pr=args.live_pr)

        if args.github_env:
            write_github_env(values)
        else:
            print(
                json.dumps(
                    values,
                    ensure_ascii=False,
                    sort_keys=True,
                )
            )

        return 0

    except PrContextError as exc:
        print(f"::error::PR context resolution failed: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:
        print(
            f"::error::PR context resolution failed: "
            f"unexpected error: {exc}",
            file=sys.stderr,
        )
        return 2


if __name__ == "__main__":
    sys.exit(main())
