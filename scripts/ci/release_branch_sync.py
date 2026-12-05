#!/usr/bin/env python3
"""Safely fast-forward active release/YYYY-MM-DD branches to main."""
from __future__ import annotations

import argparse
import json
import logging
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Dict, List, Optional, Sequence

CST = timezone(timedelta(hours=8))
LOG = logging.getLogger("release_branch_sync")


class GitHubAPIError(RuntimeError):
    def __init__(self, status: Optional[int], message: str):
        super().__init__(message)
        self.status = status


class GitHubAPI:
    """Small injectable GitHub REST transport."""

    def __init__(
        self,
        repo: str,
        *,
        token: Optional[str] = None,
        api_url: Optional[str] = None,
        request: Optional[Callable[..., Any]] = None,
    ):
        self.repo = repo
        self.token = (
            token or os.environ.get("GITHUB_TOKEN")
            or os.environ.get("GH_TOKEN") or ""
        )
        self.api_url = (
            api_url or os.environ.get("GITHUB_API_URL")
            or "https://api.github.com"
        ).rstrip("/")
        self.request_callable = request

    def request(
        self, method: str, path: str,
        payload: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        if self.request_callable is not None:
            return self.request_callable(method, path, payload)

        url = self.api_url + path
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "aimba-release-branch-sync",
        }
        if self.token:
            headers["Authorization"] = "Bearer " + self.token

        data = None
        if payload is not None:
            headers["Content-Type"] = "application/json"
            data = json.dumps(payload).encode("utf-8")

        req = urllib.request.Request(
            url, data=data, headers=headers, method=method,
        )
        try:
            with urllib.request.urlopen(req, timeout=20) as response:
                raw = response.read()
                return json.loads(raw.decode("utf-8")) if raw else {}
        except urllib.error.HTTPError as exc:
            message = exc.read().decode("utf-8", errors="replace")
            raise GitHubAPIError(exc.code, message) from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise GitHubAPIError(None, str(exc)) from exc
        except (ValueError, UnicodeError) as exc:
            raise GitHubAPIError(None, "Invalid GitHub JSON response") from exc

    def path(self, suffix: str) -> str:
        return "/repos/{}/{}".format(self.repo, suffix)

    def get_branch(self, branch: str) -> Dict[str, Any]:
        encoded = urllib.parse.quote(branch, safe="")
        return self.request("GET", self.path("git/ref/heads/" + encoded))

    def get_tag(self, tag: str) -> Dict[str, Any]:
        encoded = urllib.parse.quote(tag, safe="")
        return self.request("GET", self.path("git/ref/tags/" + encoded))

    def get_protection(self, branch: str) -> Dict[str, Any]:
        encoded = urllib.parse.quote(branch, safe="")
        return self.request("GET", self.path("branches/" + encoded + "/protection"))

    def compare(self, branch: str, main_sha: str) -> Dict[str, Any]:
        base = urllib.parse.quote(branch, safe="")
        head = urllib.parse.quote(main_sha, safe="")
        return self.request(
            "GET", self.path("compare/{}...{}".format(base, head))
        )

    def update_ref(self, branch: str, main_sha: str) -> Dict[str, Any]:
        encoded = urllib.parse.quote(branch, safe="")
        return self.request(
            "PATCH",
            self.path("git/refs/heads/" + encoded),
            {"sha": main_sha, "force": False},
        )


def _result(
    branch: str, main_sha: str, status: str,
    *, updated: bool = False, ahead_by: int = 0,
    behind_by: int = 0, warning: Optional[str] = None,
) -> Dict[str, Any]:
    return {
        "branch": branch,
        "main_sha": main_sha,
        "status": status,
        "updated": updated,
        "ahead_by": ahead_by,
        "behind_by": behind_by,
        "warning": warning,
    }


def _api(client: Any, method: str, path: str,
         payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Support GitHubAPI and simple offline request fakes."""
    return client.request(method, path, payload)


def _branch_path(client: Any, branch: str) -> str:
    encoded = urllib.parse.quote(branch, safe="")
    return client.path("git/ref/heads/" + encoded)


def _protection_path(client: Any, branch: str) -> str:
    encoded = urllib.parse.quote(branch, safe="")
    return client.path("branches/" + encoded + "/protection")


def sync_release_branch_to_main(
    repo: str,
    branch: str,
    main_sha: str,
    *,
    client: Optional[Any] = None,
    request: Optional[Callable[..., Any]] = None,
    locked: bool = False,
    dry_run: bool = False,
) -> Dict[str, Any]:
    """Synchronize one release branch without rewriting or dropping commits."""
    api = client or GitHubAPI(repo, request=request)

    if locked:
        return _result(branch, main_sha, "locked_branch_skip")

    try:
        branch_ref = _api(api, "GET", _branch_path(api, branch))
    except GitHubAPIError as exc:
        if exc.status == 404:
            return _result(branch, main_sha, "branch_not_found")
        raise

    branch_sha = (
        (branch_ref.get("object") or {}).get("sha")
        if isinstance(branch_ref, dict) else None
    )
    if not branch_sha:
        raise GitHubAPIError(None, "Branch response has no object.sha")

    try:
        protection = _api(api, "GET", _protection_path(api, branch))
    except GitHubAPIError as exc:
        # GitHub returns 404 when branch protection is not configured.
        if exc.status == 404:
            protection = {}
        else:
            raise

    lock = protection.get("lock_branch")
    if isinstance(lock, dict) and lock.get("enabled") is True:
        return _result(branch, main_sha, "locked_branch_skip")

    if branch_sha == main_sha:
        return _result(branch, main_sha, "identical")

    def compare() -> Dict[str, Any]:
        encoded_branch = urllib.parse.quote(branch, safe="")
        encoded_sha = urllib.parse.quote(main_sha, safe="")
        return _api(
            api, "GET",
            api.path("compare/{}...{}".format(encoded_branch, encoded_sha)),
        )

    try:
        comparison = compare()
    except GitHubAPIError as exc:
        if exc.status == 404:
            return _result(branch, main_sha, "branch_not_found")
        raise

    status = comparison.get("status")
    ahead = int(comparison.get("ahead_by", 0))
    behind = int(comparison.get("behind_by", 0))

    if status == "identical" or (ahead == 0 and behind == 0):
        return _result(branch, main_sha, "identical")

    if status == "behind" and ahead == 0 and behind > 0:
        return _result(
            branch, main_sha, "branch_ahead_of_main",
            ahead_by=ahead, behind_by=behind,
        )

    if status == "diverged" or (ahead > 0 and behind > 0):
        warning = (
            "Refusing to update divergent branch {}: "
            "ahead_by={}, behind_by={}".format(branch, ahead, behind)
        )
        LOG.warning("%s", warning)
        return _result(
            branch, main_sha, "diverged",
            ahead_by=ahead, behind_by=behind, warning=warning,
        )

    if status != "ahead" or behind != 0 or ahead <= 0:
        raise GitHubAPIError(
            None,
            "Unexpected compare response: status={!r}, ahead_by={}, "
            "behind_by={}".format(status, ahead, behind),
        )

    if dry_run:
        return _result(
            branch, main_sha, "dry_run",
            ahead_by=ahead, behind_by=behind,
        )

    # Re-read immediately before writing. The update itself remains
    # force=False, so GitHub rejects a non-fast-forward update.
    latest = _api(api, "GET", _branch_path(api, branch))
    latest_sha = (latest.get("object") or {}).get("sha")
    if not latest_sha:
        raise GitHubAPIError(None, "Latest branch response has no object.sha")

    if latest_sha != branch_sha:
        if latest_sha == main_sha:
            return _result(branch, main_sha, "identical")
        warning = (
            "Branch moved during synchronization; refusing stale update: "
            "{}".format(branch)
        )
        LOG.warning("%s", warning)
        return _result(
            branch, main_sha, "concurrent_update",
            ahead_by=ahead, behind_by=behind, warning=warning,
        )

    # Recheck ancestry against the latest observed ref.
    try:
        fresh = compare()
    except GitHubAPIError as exc:
        if exc.status == 404:
            return _result(branch, main_sha, "branch_not_found")
        raise

    fresh_ahead = int(fresh.get("ahead_by", 0))
    fresh_behind = int(fresh.get("behind_by", 0))
    if (
        fresh.get("status") == "identical"
        or (fresh_ahead == 0 and fresh_behind == 0)
    ):
        return _result(branch, main_sha, "identical")

    if (
        fresh.get("status") != "ahead"
        or fresh_ahead <= 0
        or fresh_behind != 0
    ):
        warning = "Compare changed before PATCH; refusing update: " + branch
        LOG.warning("%s", warning)
        return _result(
            branch, main_sha, "concurrent_update",
            ahead_by=fresh_ahead, behind_by=fresh_behind,
            warning=warning,
        )

    try:
        _api(
            api, "PATCH",
            api.path(
                "git/refs/heads/" + urllib.parse.quote(branch, safe="")
            ),
            {"sha": main_sha, "force": False},
        )
    except GitHubAPIError as exc:
        if (
            exc.status == 422
            and "required status check" in str(exc).lower()
        ):
            warning = (
                "GitHub deferred release branch update because required "
                "status checks are pending: {}".format(branch)
            )
            LOG.warning(
                "%s",
                warning,
                extra={
                    "event": "pending_required_checks",
                    "branch": branch,
                    "main_sha": main_sha,
                    "ahead_by": fresh_ahead,
                    "behind_by": fresh_behind,
                    "http_status": 422,
                },
            )
            return _result(
                branch, main_sha, "pending_required_checks",
                updated=False,
                ahead_by=fresh_ahead,
                behind_by=fresh_behind,
                warning=warning,
            )
        raise
    return _result(
        branch, main_sha, "fast_forwarded",
        updated=True, ahead_by=fresh_ahead, behind_by=fresh_behind,
    )


def _today_branches(now: Optional[datetime] = None) -> List[str]:
    current = (now or datetime.now(CST)).astimezone(CST)
    tomorrow = current + timedelta(days=1)
    return [
        "release/" + current.strftime("%Y-%m-%d"),
        "release/" + tomorrow.strftime("%Y-%m-%d"),
    ]


def sync_active_release_branches_to_main(
    repo: str,
    main_sha: str,
    *,
    client: Optional[Any] = None,
    request: Optional[Callable[..., Any]] = None,
    branches: Optional[Sequence[str]] = None,
    now: Optional[datetime] = None,
    dry_run: bool = False,
) -> List[Dict[str, Any]]:
    api = client or GitHubAPI(repo, request=request)
    active_branches = _today_branches(now)
    selected = (
        list(branches) if branches is not None else active_branches
    )
    results = []

    for branch in selected:
        if not re.fullmatch(r"release/\d{4}-\d{2}-\d{2}", branch):
            raise ValueError(
                "Only release/YYYY-MM-DD branches are allowed"
            )
        try:
            datetime.strptime(branch[len("release/"):], "%Y-%m-%d")
        except ValueError as exc:
            raise ValueError(
                "Invalid release branch calendar date: " + branch
            ) from exc

        tag = "v" + branch[len("release/"):].replace("-", ".")
        try:
            api.get_tag(tag)
            results.append(_result(branch, main_sha, "archived_branch_skip"))
            continue
        except GitHubAPIError as exc:
            if exc.status != 404:
                raise

        results.append(sync_release_branch_to_main(
            repo, branch, main_sha,
            client=api, dry_run=dry_run,
        ))
    return results


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Safely synchronize active daytime release branches to main"
    )
    parser.add_argument("--repo", default=os.environ.get(
        "GITHUB_REPOSITORY", "oahcom/AiMemoryBrainArchitecture"
    ))
    parser.add_argument("--main-sha", default=None)
    parser.add_argument("--branch", help="Synchronize one explicit release branch")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=logging.WARNING,
        format="%(levelname)s: %(message)s",
    )
    try:
        api = GitHubAPI(args.repo)
        main_sha = args.main_sha
        if not main_sha:
            ref = api.get_branch("main")
            main_sha = ref["object"]["sha"]

        if args.branch:
            results = sync_active_release_branches_to_main(
                args.repo, main_sha,
                client=api,
                branches=[args.branch],
                dry_run=args.dry_run,
            )
        else:
            results = sync_active_release_branches_to_main(
                args.repo, main_sha,
                client=api,
                dry_run=args.dry_run,
            )

        output = {"repo": args.repo, "main_sha": main_sha, "results": results}
        if args.json:
            print(json.dumps(output, ensure_ascii=False, indent=2))
        else:
            for item in results:
                print(json.dumps(item, ensure_ascii=False))
        return 1 if any(
            item["status"] in ("diverged", "concurrent_update")
            for item in results
        ) else 0
    except (GitHubAPIError, KeyError, ValueError) as exc:
        print("release branch synchronization failed: {}".format(exc),
              file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
