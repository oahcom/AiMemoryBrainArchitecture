#!/usr/bin/env python3
"""Bind GOV-DOC-001's PR-body input to this job's Check Run output.summary."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

MARKER = "AI-GATE-INPUT-SHA256:"
DIGEST_RE = re.compile(r"^[0-9a-f]{64}$")
CHECK_RUN_NAME = "GOV-DOC-001 structural checks"

# The summary PATCH above is read-after-write lagging: an immediate GET can
# still return the pre-PATCH summary. Poll instead of failing on the first read.
VERIFY_ATTEMPTS = 6
VERIFY_DELAY_SECONDS = 2.0

# Retry transient GitHub API authorization/rate-limit responses.
# Three retries means at most four requests, with delays of 1, 2, and 4 seconds.
HTTP_RETRY_STATUSES = frozenset({403, 429})
HTTP_MAX_RETRIES = 3
HTTP_RETRY_BASE_SECONDS = 1.0
HTTP_DIAGNOSTIC_BODY_BYTES = 512


class BindingError(Exception):
    """Raised when the gate input cannot be bound to its Check Run."""


class BodyChanged(BindingError):
    """Raised when the live PR body differs from the body supplied to the gate."""


def body_digest(body: str) -> str:
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


def marker_digest(summary: str) -> str | None:
    marker_lines = [
        line for line in summary.splitlines()
        if MARKER in line
    ]
    if not marker_lines:
        return None
    if len(marker_lines) != 1:
        raise BindingError("duplicate AI-GATE-INPUT-SHA256 markers in Check Run summary")

    match = re.fullmatch(r"AI-GATE-INPUT-SHA256: ([0-9a-f]{64})", marker_lines[0])
    if match is None or DIGEST_RE.fullmatch(match.group(1)) is None:
        raise BindingError("malformed AI-GATE-INPUT-SHA256 marker in Check Run summary")
    return match.group(1)


def snapshot_path() -> Path:
    runner_temp = os.environ.get("RUNNER_TEMP")
    if not runner_temp:
        raise BindingError("RUNNER_TEMP is unavailable")
    return Path(runner_temp) / "gov-doc-001-input.json"


def run_candidate(output_path: Path) -> None:
    candidate = (
        Path(__file__).resolve().parents[1]
        / "governance"
        / "merge_group"
        / "candidate.py"
    )
    if not candidate.is_file():
        raise BindingError("trusted merge-group candidate.py is unavailable")

    try:
        result = subprocess.run(
            [
                sys.executable,
                str(candidate),
                "--output",
                str(output_path),
            ],
            env=os.environ.copy(),
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError as exc:
        raise BindingError(f"cannot execute merge-group candidate resolver: {exc}") from exc

    if result.returncode != 0:
        detail = (result.stderr or result.stdout or "").strip()
        raise BindingError(
            "merge-group candidate resolver failed with exit "
            + str(result.returncode)
            + (": " + detail if detail else "")
        )


def queue_digest_from_file(path: Path) -> str:
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise BindingError(f"cannot read merge-group candidate output: {exc}") from exc

    if not isinstance(document, dict):
        raise BindingError("merge-group candidate output is not an object")

    repository = document.get("repository")
    tail_pr = document.get("tail_pr")
    base_ref = document.get("base_ref")
    head_ref = document.get("head_ref")
    base_sha = document.get("base_sha")
    candidate_sha = document.get("candidate_sha")
    members = document.get("members")

    if not isinstance(repository, str) or not repository:
        raise BindingError("candidate output has no valid repository")
    if not isinstance(tail_pr, int) or isinstance(tail_pr, bool) or tail_pr < 1:
        raise BindingError("candidate output has no valid tail_pr")
    for label, value in (
        ("base_ref", base_ref),
        ("head_ref", head_ref),
        ("base_sha", base_sha),
        ("candidate_sha", candidate_sha),
    ):
        if not isinstance(value, str) or not value:
            raise BindingError(f"candidate output has no valid {label}")
    if DIGEST_RE.fullmatch(candidate_sha) is None and re.fullmatch(
        r"[0-9a-f]{40,64}", candidate_sha
    ) is None:
        raise BindingError("candidate output has an invalid candidate_sha")
    if not isinstance(members, list) or not members:
        raise BindingError("candidate output has no non-empty members array")

    normalized_members = []
    seen_positions = set()
    seen_numbers = set()

    for member in members:
        if not isinstance(member, dict):
            raise BindingError("candidate output contains a non-object member")

        position = member.get("position")
        number = member.get("number")
        head_sha = member.get("head_sha")
        body = member.get("body")
        body_sha256 = member.get("body_sha256")

        if not isinstance(position, int) or isinstance(position, bool) or position < 1:
            raise BindingError("candidate member has an invalid position")
        if not isinstance(number, int) or isinstance(number, bool) or number < 1:
            raise BindingError("candidate member has an invalid PR number")
        if not isinstance(head_sha, str) or re.fullmatch(
            r"[0-9a-f]{40,64}", head_sha
        ) is None:
            raise BindingError("candidate member has an invalid head_sha")
        if not isinstance(body, str):
            raise BindingError(f"candidate PR #{number} has no string body")
        if not isinstance(body_sha256, str) or DIGEST_RE.fullmatch(body_sha256) is None:
            raise BindingError(f"candidate PR #{number} has an invalid body_sha256")

        actual_body_digest = body_digest(body)
        if actual_body_digest != body_sha256:
            raise BindingError(
                f"candidate PR #{number} body does not match its body_sha256"
            )

        if position in seen_positions or number in seen_numbers:
            raise BindingError("candidate output contains duplicate position or PR number")
        seen_positions.add(position)
        seen_numbers.add(number)

        normalized_members.append(
            {
                "position": position,
                "number": number,
                "head_sha": head_sha,
                "body_sha256": body_sha256,
            }
        )

    normalized_members.sort(key=lambda item: item["position"])
    if normalized_members[0]["position"] < 1:
        raise BindingError("candidate member positions are invalid")

    canonical = {
        "repository": repository,
        "tail_pr": tail_pr,
        "base_ref": base_ref,
        "head_ref": head_ref,
        "base_sha": base_sha,
        "candidate_sha": candidate_sha,
        "members": normalized_members,
    }
    encoded = json.dumps(
        canonical,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


class GitHubAPI:
    def __init__(self, token: str, repository: str, api_url: str):
        if not token or not repository or "/" not in repository:
            raise BindingError("GITHUB_TOKEN or GITHUB_REPOSITORY is unavailable")
        self.token = token
        self.repository = repository
        self.api_url = api_url.rstrip("/")

    @staticmethod
    def _header(headers: Any, name: str) -> str:
        """Read an HTTP header without depending on header-name casing."""
        if headers is None:
            return ""
        for key, value in headers.items():
            if str(key).lower() == name.lower():
                return str(value)
        return ""

    @classmethod
    def _http_error_diagnostic(cls, exc: urllib.error.HTTPError) -> str:
        """Return bounded response diagnostics without hiding the HTTP failure."""
        try:
            raw_body = exc.read(HTTP_DIAGNOSTIC_BODY_BYTES)
        except OSError:
            raw_body = b""

        body = raw_body.decode("utf-8", errors="replace")
        if not body:
            body = "<empty>"
        body = body.replace("\r", "\\r").replace("\n", "\\n")

        headers = exc.headers
        rate_headers = {
            name: cls._header(headers, name) or "<absent>"
            for name in (
                "X-RateLimit-Limit",
                "X-RateLimit-Remaining",
                "X-RateLimit-Reset",
                "X-RateLimit-Resource",
                "Retry-After",
            )
        }

        return (
            f"HTTP {exc.code}; "
            f"body[0:{HTTP_DIAGNOSTIC_BODY_BYTES}]={body!r}; "
            "rate_headers="
            + json.dumps(rate_headers, sort_keys=True)
        )

    def request(
        self,
        method: str,
        path: str,
        payload: dict[str, Any] | None = None,
    ) -> tuple[dict[str, Any], dict[str, str]]:
        url = self.api_url + path
        data = None if payload is None else json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(
            url,
            data=data,
            method=method,
            headers={
                "Accept": "application/vnd.github+json",
                "Authorization": "Bearer " + self.token,
                "X-GitHub-Api-Version": "2022-11-28",
                **({"Content-Type": "application/json"} if data is not None else {}),
            },
        )

        for attempt in range(HTTP_MAX_RETRIES + 1):
            try:
                with urllib.request.urlopen(request, timeout=30) as response:
                    raw = response.read()
                    result = json.loads(raw.decode("utf-8")) if raw else {}
                    if not isinstance(result, dict):
                        raise BindingError("GitHub API returned a non-object response")
                    return result, dict(response.headers.items())

            except urllib.error.HTTPError as exc:
                diagnostic = self._http_error_diagnostic(exc)
                if exc.code in HTTP_RETRY_STATUSES and attempt < HTTP_MAX_RETRIES:
                    delay = HTTP_RETRY_BASE_SECONDS * (2 ** attempt)
                    print(
                        "::warning::GitHub API "
                        f"{method} {path} returned HTTP {exc.code}; "
                        f"retry {attempt + 1}/{HTTP_MAX_RETRIES} "
                        f"after {delay:g}s; {diagnostic}",
                        file=sys.stderr,
                    )
                    time.sleep(delay)
                    continue

                raise BindingError(
                    f"GitHub API {method} {path} failed: {diagnostic}"
                    + (
                        f"; exhausted {HTTP_MAX_RETRIES} retries"
                        if exc.code in HTTP_RETRY_STATUSES
                        else ""
                    )
                ) from exc

            except (urllib.error.URLError, TimeoutError) as exc:
                raise BindingError(
                    f"GitHub API {method} {path} failed: {exc}"
                ) from exc

            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise BindingError(
                    f"GitHub API {method} {path} returned invalid JSON"
                ) from exc

        raise BindingError(
            f"GitHub API {method} {path} failed after retry loop"
        )

    def find_current_check_run(
        self,
        head_sha: str,
        run_id: str,
        run_attempt: str,
        check_name: str,
    ) -> tuple[int, str]:
        # Do not use the server-side check_name filter. Some GitHub token
        # types/permission configurations return 403 for that query parameter.
        # Fetch every page for this commit and apply the identity filter locally.
        path = (
            f"/repos/{self.repository}/commits/{head_sha}/check-runs"
            "?per_page=100"
        )
        check_runs: list[dict[str, Any]] = []
        seen_paths: set[str] = set()

        while path:
            if path in seen_paths:
                raise BindingError("Check Runs pagination returned a repeated URL")
            seen_paths.add(path)

            result, headers = self.request("GET", path)
            items = result.get("check_runs")
            if not isinstance(items, list):
                raise BindingError("Check Runs response has no check_runs array")
            check_runs.extend(
                item for item in items if isinstance(item, dict)
            )

            next_path = None
            link = headers.get("Link") or headers.get("link") or ""
            for part in link.split(","):
                if re.search(r';\s*rel="next"\s*$', part.strip()) is None:
                    continue
                match = re.search(r"<([^>]+)>", part)
                if match is None:
                    raise BindingError("malformed Check Runs pagination Link")
                next_url = match.group(1)
                if not next_url.startswith(self.api_url + "/"):
                    raise BindingError("Check Runs pagination Link left the API origin")
                next_path = next_url[len(self.api_url):]
                break
            path = next_path

        matching = [
            item for item in check_runs
            if item.get("head_sha") == head_sha and item.get("name") == check_name
        ]
        if not matching:
            raise BindingError(
                "current GOV-DOC-001 Check Run was not found for head_sha and name"
            )

        jobs_path = (
            f"/repos/{self.repository}/actions/runs/{run_id}"
            f"/attempts/{run_attempt}/jobs?per_page=100"
        )
        jobs_result, _ = self.request("GET", jobs_path)
        jobs = jobs_result.get("jobs")
        if not isinstance(jobs, list):
            raise BindingError("workflow jobs response has no jobs array")

        current_jobs = [
            job for job in jobs
            if isinstance(job, dict) and job.get("name") == check_name
        ]
        if len(current_jobs) != 1:
            raise BindingError(
                "current workflow attempt does not identify exactly one GOV-DOC-001 job"
            )

        check_run_url = current_jobs[0].get("check_run_url")
        if not isinstance(check_run_url, str):
            raise BindingError("current workflow job has no check_run_url")
        match = re.search(r"/check-runs/([0-9]+)(?:$|[?#])", check_run_url)
        if match is None:
            raise BindingError("current workflow job has an invalid check_run_url")
        run_check_id = int(match.group(1))

        exact = [item for item in matching if item.get("id") == run_check_id]
        if len(exact) != 1:
            raise BindingError(
                "current workflow job Check Run does not uniquely match head_sha and check name"
            )

        output = exact[0].get("output")
        if not isinstance(output, dict):
            output = {}
        summary = output.get("summary")
        if summary is None:
            summary = ""
        if not isinstance(summary, str):
            raise BindingError("current Check Run output.summary is not a string")
        return run_check_id, summary

    def patch_check_run_summary(self, check_run_id: int, summary: str) -> None:
        self.request(
            "PATCH",
            f"/repos/{self.repository}/check-runs/{check_run_id}",
            {
                "output": {
                    "title": "GOV-DOC-001 input binding",
                    "summary": summary,
                }
            },
        )

    def get_pull_body(self, pull_number: int) -> str:
        result, _ = self.request(
            "GET",
            f"/repos/{self.repository}/pulls/{pull_number}",
        )
        body = result.get("body")
        if body is None:
            return ""
        if not isinstance(body, str):
            raise BindingError("GitHub PR body is neither a string nor null")
        return body

    def get_check_run_summary(self, check_run_id: int) -> str:
        result, _ = self.request(
            "GET",
            f"/repos/{self.repository}/check-runs/{check_run_id}",
        )
        output = result.get("output")
        if not isinstance(output, dict):
            raise BindingError("Check Run verification response has no output object")
        summary = output.get("summary")
        if not isinstance(summary, str):
            raise BindingError("Check Run verification response has no string output.summary")
        return summary


def verify_summary_marker(
    api: "GitHubAPI",
    check_run_id: int,
    expected_digest: str,
) -> None:
    """Confirm the PATCHed marker is readable, tolerating read-after-write lag."""
    last_error: Exception | None = None
    for attempt in range(VERIFY_ATTEMPTS):
        if attempt:
            time.sleep(VERIFY_DELAY_SECONDS)
        try:
            digest = marker_digest(api.get_check_run_summary(check_run_id))
        except BindingError as exc:
            last_error = exc
            continue
        if digest == expected_digest:
            return
        last_error = BindingError(
            "Check Run output.summary did not retain the expected input digest"
        )
    raise last_error or BindingError("Check Run output.summary could not be verified")


def capture() -> int:
    event_name = os.environ.get("GITHUB_EVENT_NAME", "")
    path = snapshot_path()
    path.parent.mkdir(parents=True, exist_ok=True)

    if event_name == "pull_request":
        body = os.environ.get("PR_BODY", "")
        pr_number_text = os.environ.get("PR_NUMBER", "")
        head_sha = os.environ.get("HEAD_SHA", "")
        if not pr_number_text.isdigit() or int(pr_number_text) < 1:
            raise BindingError("PR_NUMBER is missing or invalid")
        if not re.fullmatch(r"[0-9a-f]{40}", head_sha):
            raise BindingError("HEAD_SHA is missing or invalid")

        snapshot = {
            "event_name": "pull_request",
            "body_sha256": body_digest(body),
            "head_sha": head_sha,
            "pr_number": int(pr_number_text),
            "check_run_name": CHECK_RUN_NAME,
        }

    elif event_name == "merge_group":
        head_sha = os.environ.get("MERGE_GROUP_HEAD_SHA", "")
        if not re.fullmatch(r"[0-9a-f]{40}", head_sha):
            raise BindingError("MERGE_GROUP_HEAD_SHA is missing or invalid")

        capture_output = Path(os.environ["RUNNER_TEMP"]) / "merge-group-capture.json"
        run_candidate(capture_output)
        queue_digest = queue_digest_from_file(capture_output)

        candidate_document = json.loads(
            capture_output.read_text(encoding="utf-8")
        )
        if candidate_document.get("candidate_sha") != head_sha:
            raise BindingError(
                "candidate output candidate_sha differs from MERGE_GROUP_HEAD_SHA"
            )

        snapshot = {
            "event_name": "merge_group",
            "queue_sha256": queue_digest,
            "head_sha": head_sha,
            "check_run_name": CHECK_RUN_NAME,
        }

    else:
        raise BindingError(
            f"unsupported GOV-DOC-001 event type: {event_name!r}"
        )

    path.write_text(
        json.dumps(snapshot, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print("GOV_DOC_001_INPUT_CAPTURED")
    return 0


def finalize(api: GitHubAPI) -> int:
    path = snapshot_path()
    try:
        snapshot = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise BindingError(f"cannot read GOV-DOC-001 input snapshot: {exc}") from exc

    if not isinstance(snapshot, dict):
        raise BindingError("GOV-DOC-001 input snapshot is not an object")

    event_name = snapshot.get("event_name", "pull_request")
    if event_name == "pull_request":
        expected_digest = snapshot.get("body_sha256")
    elif event_name == "merge_group":
        expected_digest = snapshot.get("queue_sha256")
    else:
        raise BindingError("input snapshot has an unsupported event_name")

    head_sha = snapshot.get("head_sha")
    pr_number = snapshot.get("pr_number")
    check_name = snapshot.get("check_run_name")
    run_id = os.environ.get("GITHUB_RUN_ID", "")
    run_attempt = os.environ.get("GITHUB_RUN_ATTEMPT", "")

    if not isinstance(expected_digest, str) or DIGEST_RE.fullmatch(expected_digest) is None:
        raise BindingError("input snapshot has an invalid input digest")
    if not isinstance(head_sha, str) or not re.fullmatch(r"[0-9a-f]{40}", head_sha):
        raise BindingError("input snapshot has an invalid head_sha")
    if event_name == "pull_request":
        if not isinstance(pr_number, int) or isinstance(pr_number, bool) or pr_number < 1:
            raise BindingError("input snapshot has an invalid PR number")
    if check_name != CHECK_RUN_NAME or not run_id.isdigit() or not run_attempt.isdigit():
        raise BindingError("current workflow run identity is unavailable or invalid")

    if os.environ.get("GITHUB_EVENT_NAME") != event_name:
        raise BindingError("workflow event name differs from captured input event")
    if event_name == "merge_group":
        current_candidate_sha = os.environ.get("MERGE_GROUP_HEAD_SHA", "")
        if current_candidate_sha != head_sha:
            raise BindingError("merge-group candidate SHA differs from captured input")

    check_run_id, old_summary = api.find_current_check_run(
        head_sha,
        run_id,
        run_attempt,
        check_name,
    )

    existing_digest = marker_digest(old_summary)
    if existing_digest is not None and existing_digest != expected_digest:
        raise BindingError("existing Check Run input digest differs from captured gate input")

    marker = MARKER + " " + expected_digest
    if existing_digest is None:
        new_summary = old_summary.rstrip()
        new_summary = (new_summary + "\n\n" if new_summary else "") + marker
    else:
        new_summary = old_summary

    api.patch_check_run_summary(check_run_id, new_summary)

    verify_summary_marker(api, check_run_id, expected_digest)

    if event_name == "pull_request":
        live_body = api.get_pull_body(pr_number)
        live_digest = body_digest(live_body)
        if live_digest != expected_digest:
            raise BodyChanged(
                "PR body changed after GOV-DOC-001 input capture; "
                "the gate result is not bound to the current PR body"
            )

    else:
        runner_temp = Path(os.environ["RUNNER_TEMP"])
        gate_output = runner_temp / "merge-group-members.json"
        gate_digest = queue_digest_from_file(gate_output)

        fresh_output = runner_temp / "merge-group-finalize.json"
        run_candidate(fresh_output)
        fresh_digest = queue_digest_from_file(fresh_output)

        if gate_digest != expected_digest:
            raise BodyChanged(
                "merge-group candidate used by the gate differs from captured queue input"
            )
        if fresh_digest != expected_digest:
            raise BodyChanged(
                "merge-group queue or member PR body changed after input capture"
            )

    print("GOV_DOC_001_INPUT_BOUND")
    print("AI-GATE-INPUT-SHA256: " + expected_digest)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("capture", "finalize"))
    args = parser.parse_args()

    try:
        if args.mode == "capture":
            return capture()

        api = GitHubAPI(
            token=os.environ.get("GITHUB_TOKEN", ""),
            repository=os.environ.get("GITHUB_REPOSITORY", ""),
            api_url=os.environ.get("GITHUB_API_URL", "https://api.github.com"),
        )
        return finalize(api)
    except BodyChanged as exc:
        print(f"::error::{exc}", file=sys.stderr)
        return 3
    except Exception as exc:
        print(f"::error::GOV-DOC-001 input binding failed: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
