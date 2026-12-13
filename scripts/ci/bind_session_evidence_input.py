#!/usr/bin/env python3
"""Bind Session Evidence's judged input to its current GitHub Check Run."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

MARKER = "AI-GATE-INPUT-SHA256:"
CHECK_RUN_NAME = "Session Evidence"


def active_check_run_name() -> str:
    """Return the active Check Run name, honoring CHECK_RUN_NAME env override."""
    override = os.environ.get("CHECK_RUN_NAME", "").strip()
    return override or CHECK_RUN_NAME
DIGEST_RE = re.compile(r"^[0-9a-f]{64}$")
VERIFY_ATTEMPTS = 6
VERIFY_DELAY_SECONDS = 2.0


class BindingError(Exception):
    """The input identity cannot safely be bound to the Check Run."""


class BodyChanged(BindingError):
    """The PR body changed after validation."""


def body_digest(body: str) -> str:
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


def marker_digest(summary: str) -> str | None:
    lines = [line.strip() for line in summary.splitlines()
             if MARKER in line]
    if not lines:
        return None
    if len(lines) != 1:
        raise BindingError("duplicate input identity markers in Check Run summary")
    match = re.fullmatch(re.escape(MARKER) + r" ([0-9a-f]{64})", lines[0])
    if match is None:
        raise BindingError("malformed input identity marker in Check Run summary")
    return match.group(1)


def snapshot_path() -> Path:
    directory = os.environ.get("RUNNER_TEMP")
    if not directory:
        raise BindingError("RUNNER_TEMP is required")
    return Path(directory) / "session-evidence-input.json"


def queue_digest_from_file(path: str | Path) -> str:
    try:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise BindingError(f"cannot read merge-group member manifest: {exc}") from exc
    if not isinstance(payload, dict):
        raise BindingError("merge-group manifest must be an object")
    required = (
        "repository", "tail_pr", "base_ref", "head_ref",
        "base_sha", "candidate_sha", "members",
    )
    if any(key not in payload for key in required):
        raise BindingError("merge-group manifest is missing required fields")
    members = payload["members"]
    if not isinstance(members, list) or not members:
        raise BindingError("merge-group manifest has no members")
    normalized = []
    positions: set[int] = set()
    numbers: set[int] = set()
    for member in members:
        if not isinstance(member, dict):
            raise BindingError("invalid merge-group member record")
        position = member.get("position")
        number = member.get("number")
        head_sha = member.get("head_sha")
        body = member.get("body")
        digest = member.get("body_sha256")
        if (not isinstance(position, int) or isinstance(position, bool)
                or position < 0 or position in positions):
            raise BindingError("invalid or duplicate merge-group member position")
        if (not isinstance(number, int) or isinstance(number, bool)
                or number <= 0 or number in numbers):
            raise BindingError("invalid or duplicate merge-group PR number")
        if not isinstance(head_sha, str) or not head_sha:
            raise BindingError("invalid merge-group member head_sha")
        if not isinstance(body, str) or not isinstance(digest, str):
            raise BindingError("merge-group member body or digest is missing")
        if not DIGEST_RE.fullmatch(digest) or body_digest(body) != digest:
            raise BindingError(
                f"merge-group member body digest mismatch for PR #{number}"
            )
        positions.add(position)
        numbers.add(number)
        normalized.append({
            "position": position,
            "number": number,
            "head_sha": head_sha,
            "body": body,
            "body_sha256": digest,
        })
    normalized.sort(key=lambda item: item["position"])
    canonical = {key: payload[key] for key in required if key != "members"}
    canonical["members"] = normalized
    encoded = json.dumps(
        canonical, sort_keys=True, separators=(",", ":"), ensure_ascii=True
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def capture() -> None:
    event = os.environ.get("GITHUB_EVENT_NAME", "")
    head_sha = os.environ.get("HEAD_SHA", "")
    if not head_sha:
        raise BindingError("HEAD_SHA is required")
    if event == "merge_group":
        candidate_sha = os.environ.get("MERGE_GROUP_HEAD_SHA", "")
        if not candidate_sha or candidate_sha != head_sha:
            raise BindingError("merge-group candidate SHA does not match HEAD_SHA")
        manifest = Path(os.environ.get("RUNNER_TEMP", "")) / "merge-group-members.json"
        digest = queue_digest_from_file(manifest)
        identity = {
            "event": event,
            "head_sha": head_sha,
            "digest": digest,
            "candidate_sha": candidate_sha,
        }
    elif event == "pull_request":
        digest = os.environ.get("BODY_SHA256", "")
        if not DIGEST_RE.fullmatch(digest):
            raise BindingError("BODY_SHA256 must be a lowercase SHA-256 digest")
        pr_number = os.environ.get("PR_NUMBER", "")
        if not pr_number.isdigit() or int(pr_number) <= 0:
            raise BindingError("PR_NUMBER is required for pull_request")
        identity = {
            "event": event,
            "head_sha": head_sha,
            "digest": digest,
            "pr_number": int(pr_number),
        }
    else:
        raise BindingError(f"unsupported event: {event!r}")
    path = snapshot_path()
    path.write_text(
        json.dumps(identity, sort_keys=True) + "\n", encoding="utf-8"
    )


class GitHubAPI:
    def __init__(self) -> None:
        token = os.environ.get("GITHUB_TOKEN")
        repository = os.environ.get("GITHUB_REPOSITORY")
        api_url = os.environ.get("GITHUB_API_URL", "https://api.github.com")
        if not token or not repository:
            raise BindingError("GITHUB_TOKEN and GITHUB_REPOSITORY are required")
        self.repository = repository
        self.root = api_url.rstrip("/")
        self.headers = {
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "session-evidence-input-binding",
        }

    def request(
        self,
        method: str,
        url: str,
        payload: dict[str, Any] | None = None,
    ) -> Any:
        data = None if payload is None else json.dumps(payload).encode("utf-8")
        headers = dict(self.headers)
        if data is not None:
            headers["Content-Type"] = "application/json"
        request = urllib.request.Request(
            url, data=data, headers=headers, method=method
        )
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                raw = response.read()
                if not raw:
                    return None
                return json.loads(raw.decode("utf-8"))
        except (
            urllib.error.URLError,
            TimeoutError,
            OSError,
            UnicodeError,
            json.JSONDecodeError,
        ) as exc:
            raise BindingError(f"GitHub API {method} failed: {exc}") from exc

    def find_current_check_run(self, head_sha: str) -> tuple[int, str]:
        run_id = os.environ.get("GITHUB_RUN_ID", "")
        attempt = os.environ.get("GITHUB_RUN_ATTEMPT", "")
        if not run_id.isdigit() or not attempt.isdigit():
            raise BindingError("GITHUB_RUN_ID and GITHUB_RUN_ATTEMPT are required")
        jobs_url = (
            f"{self.root}/repos/{self.repository}/actions/runs/{run_id}"
            f"/attempts/{attempt}/jobs?per_page=100"
        )
        jobs = self.request("GET", jobs_url)
        if not isinstance(jobs, dict) or not isinstance(jobs.get("jobs"), list):
            raise BindingError("invalid workflow jobs response")
        matching_jobs = [
            job for job in jobs["jobs"]
            if isinstance(job, dict) and job.get("name") == active_check_run_name()
        ]
        if len(matching_jobs) != 1:
            raise BindingError(
                "missing or ambiguous current-attempt Session Evidence job"
            )
        check_url = matching_jobs[0].get("check_run_url")
        if not isinstance(check_url, str):
            raise BindingError("current-attempt job has no check_run_url")
        parsed_url = urllib.parse.urlparse(check_url)
        match = re.fullmatch(
            r"/repos/[^/]+/[^/]+/check-runs/([0-9]+)", parsed_url.path
        )
        if (
            parsed_url.scheme != "https"
            or not parsed_url.netloc
            or parsed_url.query
            or parsed_url.fragment
            or match is None
        ):
            raise BindingError("invalid current-attempt check_run_url")
        check_id = int(match.group(1))
        if check_id <= 0:
            raise BindingError("invalid current-attempt check_run_url")
        checks_url = (
            f"{self.root}/repos/{self.repository}/commits/"
            f"{urllib.parse.quote(head_sha, safe='')}/check-runs"
            f"?check_name={urllib.parse.quote(active_check_run_name())}&per_page=100"
        )
        checks = self.request("GET", checks_url)
        if (
            not isinstance(checks, dict)
            or not isinstance(checks.get("check_runs"), list)
        ):
            raise BindingError("invalid Check Runs response")
        found = [
            item for item in checks["check_runs"]
            if isinstance(item, dict)
            and item.get("id") == check_id
            and item.get("name") == active_check_run_name()
            and item.get("head_sha") == head_sha
        ]
        if len(found) != 1:
            raise BindingError(
                "current-attempt Session Evidence Check Run is missing or ambiguous"
            )
        output = found[0].get("output")
        if not isinstance(output, dict):
            raise BindingError("Check Run output is invalid")
        summary = output.get("summary")
        if summary is None:
            summary = ""
        if not isinstance(summary, str):
            raise BindingError("Check Run output.summary is not a string")
        return check_id, summary

    def patch_check_run_summary(self, check_id: int, summary: str) -> None:
        url = f"{self.root}/repos/{self.repository}/check-runs/{check_id}"
        self.request("PATCH", url, {
            "name": active_check_run_name(),
            "output": {
                "title": "Session Evidence input binding",
                "summary": summary,
            },
        })

    def get_check_run_summary(self, check_id: int) -> str:
        url = f"{self.root}/repos/{self.repository}/check-runs/{check_id}"
        payload = self.request("GET", url)
        try:
            summary = payload["output"]["summary"]
        except (TypeError, KeyError) as exc:
            raise BindingError("Check Run response has no output.summary") from exc
        if summary is None:
            summary = ""
        if not isinstance(summary, str):
            raise BindingError("Check Run output.summary is not a string")
        return summary

    def get_pull_body(self, number: int) -> str:
        url = f"{self.root}/repos/{self.repository}/pulls/{number}"
        payload = self.request("GET", url)
        if not isinstance(payload, dict) or "body" not in payload:
            raise BindingError("PR response has no body field")
        body = payload["body"]
        if body is None:
            return ""
        if not isinstance(body, str):
            raise BindingError("PR body is not a string")
        return body


def verify_summary_marker(
    api: GitHubAPI,
    check_id: int,
    expected: str,
) -> None:
    for attempt in range(VERIFY_ATTEMPTS):
        actual = marker_digest(api.get_check_run_summary(check_id))
        if actual == expected:
            return
        if attempt + 1 < VERIFY_ATTEMPTS:
            time.sleep(VERIFY_DELAY_SECONDS)
    raise BindingError(
        "Check Run summary marker did not become visible with expected digest"
    )


def finalize(api: GitHubAPI | None = None) -> None:
    try:
        identity = json.loads(
            snapshot_path().read_text(encoding="utf-8")
        )
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise BindingError(
            f"cannot read captured Session Evidence input: {exc}"
        ) from exc
    if not isinstance(identity, dict):
        raise BindingError("captured Session Evidence input is invalid")
    digest = identity.get("digest")
    head_sha = identity.get("head_sha")
    if not isinstance(digest, str) or not DIGEST_RE.fullmatch(digest):
        raise BindingError("captured input digest is invalid")
    if not isinstance(head_sha, str) or head_sha != os.environ.get("HEAD_SHA"):
        raise BindingError(
            "captured HEAD_SHA does not match current workflow event"
        )
    api = api or GitHubAPI()
    check_id, old_summary = api.find_current_check_run(head_sha)
    existing = marker_digest(old_summary)
    if existing is not None and existing != digest:
        raise BindingError("Check Run already binds a different input digest")
    if existing is None:
        separator = "" if not old_summary or old_summary.endswith("\n") else "\n"
        new_summary = old_summary + separator + f"{MARKER} {digest}\n"
        api.patch_check_run_summary(check_id, new_summary)
    verify_summary_marker(api, check_id, digest)
    if identity.get("event") == "pull_request":
        number = identity.get("pr_number")
        if not isinstance(number, int) or isinstance(number, bool):
            raise BindingError("captured PR number is invalid")
        if body_digest(api.get_pull_body(number)) != digest:
            raise BodyChanged(
                "PR body changed after Session Evidence validation"
            )
    elif identity.get("event") == "merge_group":
        manifest = (
            Path(os.environ.get("RUNNER_TEMP", ""))
            / "merge-group-members.json"
        )
        if queue_digest_from_file(manifest) != digest:
            raise BodyChanged(
                "merge-group membership or member input changed after validation"
            )
    else:
        raise BindingError("captured event type is invalid")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("operation", choices=("capture", "finalize"))
    args = parser.parse_args()
    try:
        if args.operation == "capture":
            capture()
        else:
            finalize()
    except BindingError as exc:
        print(f"Session Evidence input binding: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
