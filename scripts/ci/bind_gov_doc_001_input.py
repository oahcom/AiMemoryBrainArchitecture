#!/usr/bin/env python3
"""Bind GOV-DOC-001's PR-body input to this job's Check Run output.summary.

`capture` calls no API at all: it reads the values the workflow resolved from
the event payload (PR_NUMBER, PR_BODY, HEAD_SHA) or the trusted local
merge-group resolver. Only `finalize` talks to GitHub, and those calls are the
binding itself (Check Runs, workflow jobs, the summary PATCH): quota exhaustion
there is reported as a retryable transport failure, distinctly from a real
binding defect.
"""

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

import github_api

MARKER = "AI-GATE-INPUT-SHA256:"
DIGEST_RE = re.compile(r"^[0-9a-f]{64}$")
CHECK_RUN_NAME = "GOV-DOC-001 structural checks"

# The summary PATCH above is read-after-write lagging: an immediate GET can
# still return the pre-PATCH summary. Poll instead of failing on the first read.
VERIFY_ATTEMPTS = 6
VERIFY_DELAY_SECONDS = 2.0

# Retry transient GitHub API authorization/rate-limit responses through the
# shared transport in github_api, so this gate and the required-context drift
# checker cannot drift apart: three retries with 1s/4s/16s backoff, then a
# failure that names quota exhaustion instead of looking like a real defect.
HTTP_RETRY_STATUSES = frozenset({403, 429})
HTTP_MAX_RETRIES = len(github_api.BACKOFF_SECONDS)
HTTP_DIAGNOSTIC_BODY_BYTES = 512

PR_BODY_QUERY = """
query($owner: String!, $name: String!, $number: Int!) {
  repository(owner: $owner, name: $name) {
    pullRequest(number: $number) {
      body
    }
  }
}
"""

# Only this exact installation throttle may downgrade the binding to a warning.
INSTALLATION_RATE_LIMIT_MESSAGE = "api rate limit exceeded for installation"


class BindingError(Exception):
    """Raised when the gate input cannot be bound to its Check Run."""


class RateLimitExhausted(BindingError):
    """Raised when quota exhaustion, not a real binding defect, stopped the bind."""


class BindingEnvironmentUnavailable(BindingError):
    """Check Run discovery is throttled, so the binding cannot be attempted."""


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


def is_check_runs_discovery_request(repository: str, method: str, path: str) -> bool:
    """Limit environmental classification to the Check Runs discovery call."""
    return (
        method == "GET"
        and path.startswith(f"/repos/{repository}/commits/")
        and "/check-runs?" in path
    )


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

    def _send(
        self,
        request: urllib.request.Request,
        method: str,
        path: str,
    ) -> tuple[dict[str, Any], dict[str, str]]:
        """Send one request under the shared retry policy."""

        def attempt() -> tuple[dict[str, Any], dict[str, str]]:
            try:
                with urllib.request.urlopen(request, timeout=30) as response:
                    raw = response.read()
                    result = json.loads(raw.decode("utf-8")) if raw else {}
                    if not isinstance(result, dict):
                        raise BindingError(
                            "GitHub API returned a non-object response"
                        )
                    return result, dict(response.headers.items())

            except urllib.error.HTTPError as exc:
                # The diagnostic keeps the status, the bounded body and the
                # rate-limit headers, so a quota failure is never mistaken for
                # a real binding defect.
                raise github_api.ApiError(
                    self._http_error_diagnostic(exc),
                    status=exc.code,
                ) from exc

            except (urllib.error.URLError, TimeoutError) as exc:
                raise github_api.TransportError(
                    f"GitHub API {method} {path} failed: {exc}"
                ) from exc

            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise github_api.TransportError(
                    f"GitHub API {method} {path} returned invalid JSON"
                ) from exc

        def retryable(exc: BaseException) -> bool:
            return getattr(exc, "status", None) in HTTP_RETRY_STATUSES

        def log_retry(exc: Exception, delay: float) -> None:
            print(
                "::warning::GitHub API "
                f"{method} {path} returned HTTP {getattr(exc, 'status', '?')}; "
                f"retry after {delay:g}s; {exc}",
                file=sys.stderr,
            )

        try:
            return github_api.with_retries(
                attempt,
                sleep=time.sleep,
                retryable=retryable,
                on_retry=log_retry,
            )
        except github_api.RateLimitError as exc:
            status = getattr(exc, "status", None)
            detail = str(exc).lower()
            # An exhausted installation throttle on Check Runs discovery is an
            # environment fault, not a gate verdict. Every other quota failure,
            # including a permission 403, stays fatal.
            if is_check_runs_discovery_request(self.repository, method, path) and (
                status == 429
                or (status == 403 and INSTALLATION_RATE_LIMIT_MESSAGE in detail)
            ):
                raise BindingEnvironmentUnavailable(
                    f"Check Runs discovery unavailable after HTTP {status} "
                    f"retry exhaustion: {exc}"
                ) from exc
            raise RateLimitExhausted(
                f"quota exhausted, not a binding defect: {exc}"
            ) from exc
        except github_api.ApiError as exc:
            raise BindingError(
                f"GitHub API {method} {path} failed: {exc}"
            ) from exc
        except github_api.TransportError as exc:
            raise BindingError(str(exc)) from exc

    def request(
        self,
        method: str,
        path: str,
        payload: dict[str, Any] | None = None,
    ) -> tuple[dict[str, Any], dict[str, str]]:
        data = None if payload is None else json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(
            self.api_url + path,
            data=data,
            method=method,
            headers={
                "Accept": "application/vnd.github+json",
                "Authorization": "Bearer " + self.token,
                "X-GitHub-Api-Version": "2022-11-28",
                **({"Content-Type": "application/json"} if data is not None else {}),
            },
        )
        return self._send(request, method, path)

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

    def _pull_body_graphql(self, pull_number: int) -> str:
        owner, _, name = self.repository.partition("/")
        request = urllib.request.Request(
            self.api_url + github_api.GRAPHQL_PATH,
            data=json.dumps(
                {
                    "query": PR_BODY_QUERY,
                    "variables": {
                        "owner": owner,
                        "name": name,
                        "number": pull_number,
                    },
                }
            ).encode("utf-8"),
            method="POST",
            headers={
                "Accept": "application/vnd.github+json",
                "Authorization": "Bearer " + self.token,
                "X-GitHub-Api-Version": "2022-11-28",
                "Content-Type": "application/json",
            },
        )
        result, _ = self._send(request, "POST", github_api.GRAPHQL_PATH)
        if result.get("errors"):
            raise BindingError(f"GraphQL returned errors: {result['errors']}")
        data = result.get("data")
        repository = data.get("repository") if isinstance(data, dict) else None
        pull = (
            repository.get("pullRequest")
            if isinstance(repository, dict)
            else None
        )
        if not isinstance(pull, dict):
            raise BindingError("GraphQL response carries no pullRequest")
        body = pull.get("body")
        if body is None:
            return ""
        if not isinstance(body, str):
            raise BindingError("GraphQL pullRequest.body is not a string")
        return body

    def get_pull_body(self, pull_number: int) -> str:
        """Read the live PR body: GraphQL first, REST only as the fallback."""
        try:
            return self._pull_body_graphql(pull_number)
        except RateLimitExhausted:
            raise
        except BindingError as graphql_error:
            print(
                "::warning::GraphQL PR body read failed; falling back to REST: "
                f"{graphql_error}",
                file=sys.stderr,
            )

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


def report_environment_degradation(exc: BindingEnvironmentUnavailable) -> None:
    """Record an auditable warning without claiming the binding succeeded."""
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if not summary_path:
        raise BindingError(
            "GITHUB_STEP_SUMMARY is unavailable; "
            "cannot audit the Check Run binding environment failure"
        )

    summary = (
        "## GOV-DOC-001 input binding: environment unavailable\n\n"
        "**Status:** NOT BOUND — Check Runs discovery was rate-limited.\n\n"
        "**Content validation:** independently continued and must pass.\n\n"
        "**Reason:**\n\n"
        "```text\n"
        + str(exc).replace("```", "'''")
        + "\n```\n"
    )

    try:
        with open(summary_path, "a", encoding="utf-8") as stream:
            stream.write(summary)
            stream.write("\n")
    except OSError as write_error:
        raise BindingError(
            "cannot write GOV-DOC-001 environment failure summary: "
            f"{write_error}"
        ) from write_error

    print(
        "::warning::GOV-DOC-001 input binding was not completed because "
        "Check Runs discovery was rate-limited. Independent content/input "
        "validation continues. " + str(exc),
        file=sys.stderr,
    )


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

    # Binding is best-effort only for a confirmed installation/secondary rate
    # limit on Check Runs discovery. Identity and content verification below
    # stay mandatory, so a real failure still fails.
    binding_unavailable: BindingEnvironmentUnavailable | None = None

    try:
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

    except BindingEnvironmentUnavailable as exc:
        binding_unavailable = exc

    # Deliberately outside the handler above: a changed body still yields rc=3.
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

    if binding_unavailable is not None:
        report_environment_degradation(binding_unavailable)
        print("GOV_DOC_001_INPUT_VALIDATED_BINDING_UNAVAILABLE")
        print("AI-GATE-INPUT-SHA256: " + expected_digest)
        return 0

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
    except RateLimitExhausted as exc:
        print(
            "::error::GOV-DOC-001 input binding failed: QUOTA EXHAUSTED "
            f"(retryable transport failure, not a binding defect): {exc}",
            file=sys.stderr,
        )
        return 2
    except Exception as exc:
        print(f"::error::GOV-DOC-001 input binding failed: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
