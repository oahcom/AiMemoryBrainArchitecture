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
import email.utils
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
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
# checker cannot drift apart. The delay is the server's own Retry-After (or the
# secondary-limit floor), not a fixed backoff: one retry, because a secondary
# limit asks for tens of seconds and a CI job cannot wait for three of them.
HTTP_RETRY_STATUSES = frozenset({403, 429})
HTTP_MAX_RETRIES = 1
SECONDARY_RATE_LIMIT_MIN_DELAY = 60.0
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


def is_check_runs_discovery_request(repository: str, method: str, path: str) -> bool:
    """Limit environmental classification to the GETs that discover the Check Run."""
    if method != "GET":
        return False
    repo_prefix = f"/repos/{repository}/"
    if path.startswith(repo_prefix + "commits/") and "/check-runs?" in path:
        return True
    return (
        re.fullmatch(
            rf"/repos/{re.escape(repository)}/(?:check-runs/[0-9]+"
            rf"|actions/runs/[0-9]+/attempts/[0-9]+/jobs\?[^#]*)",
            path,
        )
        is not None
    )


class GitHubAPI:
    def __init__(self, token: str, repository: str, api_url: str):
        if not token or not repository or "/" not in repository:
            raise BindingError("GITHUB_TOKEN or GITHUB_REPOSITORY is unavailable")
        self.token = token
        self.repository = repository
        self.api_url = api_url.rstrip("/")

        parsed = urllib.parse.urlsplit(self.api_url)
        if parsed.scheme not in ("https", "http") or not parsed.netloc:
            raise BindingError("GITHUB_API_URL is invalid")
        if parsed.username or parsed.password or parsed.query or parsed.fragment:
            raise BindingError("GITHUB_API_URL contains unsupported components")
        self.api_origin = f"{parsed.scheme}://{parsed.netloc}"
        self.api_base_path = parsed.path.rstrip("/")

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
    def _http_error_details(
        cls,
        exc: urllib.error.HTTPError,
    ) -> tuple[str, dict[str, str], str]:
        """Return the bounded body, the raw rate-limit headers and a diagnostic.

        The body and the raw header values are what tell a secondary rate limit
        apart from a permission failure; the diagnostic is what the operator
        reads, with absent headers spelled out.
        """
        try:
            raw_body = exc.read(HTTP_DIAGNOSTIC_BODY_BYTES)
        except OSError:
            raw_body = b""

        body = raw_body.decode("utf-8", errors="replace")

        rate_headers = {
            name: cls._header(exc.headers, name)
            for name in (
                "X-RateLimit-Limit",
                "X-RateLimit-Remaining",
                "X-RateLimit-Reset",
                "X-RateLimit-Resource",
                "Retry-After",
            )
        }

        diagnostic_body = body.replace("\r", "\\r").replace("\n", "\\n")
        return (
            body,
            rate_headers,
            f"HTTP {exc.code}; "
            f"body[0:{HTTP_DIAGNOSTIC_BODY_BYTES}]={diagnostic_body!r}; "
            "rate_headers="
            + json.dumps(
                {
                    name: value or "<absent>"
                    for name, value in rate_headers.items()
                },
                sort_keys=True,
            ),
        )

    @staticmethod
    def _rate_limit_retry_delay(
        status: int,
        headers: dict[str, str],
        body: str,
    ) -> float | None:
        """Return a retry delay only for a positively identified rate limit.

        Primary exhaustion (X-RateLimit-Remaining: 0) is terminal: retrying it
        burns the job's remaining minutes and still fails.

        HTTP 403 is retryable only when its body names secondary rate limiting
        or abuse detection. Retry-After alone is not evidence: a plain
        permission failure is not helped by waiting.

        HTTP 429 is a rate limit unless primary exhaustion says otherwise.
        """
        remaining = headers.get("X-RateLimit-Remaining", "").strip()
        if remaining == "0":
            return None

        if status == 403:
            message = body.lower()
            if not any(
                marker in message
                for marker in (
                    "secondary rate limit",
                    "secondary rate limits",
                    "abuse detection",
                )
            ):
                return None
        elif status != 429:
            return None

        retry_after = headers.get("Retry-After", "").strip()
        if retry_after:
            try:
                seconds = float(retry_after)
                if seconds >= 0:
                    return seconds
            except ValueError:
                try:
                    parsed = email.utils.parsedate_to_datetime(retry_after)
                    if parsed.tzinfo is None:
                        parsed = parsed.replace(tzinfo=timezone.utc)
                    return max(
                        0.0,
                        (parsed - datetime.now(timezone.utc)).total_seconds(),
                    )
                except (TypeError, ValueError, OverflowError):
                    pass

        return SECONDARY_RATE_LIMIT_MIN_DELAY

    @staticmethod
    def _rate_limit_response(exc: github_api.ApiError) -> bool:
        """Return True when a terminal failure is still a rate limit, not a defect."""
        if getattr(exc, "status", None) not in HTTP_RETRY_STATUSES:
            return False
        headers = getattr(exc, "rate_headers", {}) or {}
        if headers.get("X-RateLimit-Remaining", "").strip() == "0":
            return True
        body = (getattr(exc, "body", "") or "").lower()
        return "rate limit" in body or "abuse detection" in body

    def _rate_limit_failure(
        self,
        exc: github_api.ApiError,
        method: str,
        path: str,
        exhausted: bool,
        *,
        allow_environment_degradation: bool = True,
    ) -> BindingError | None:
        """Classify a quota failure; None means it is a plain HTTP failure."""
        status = getattr(exc, "status", None)
        detail = str(exc).lower()

        # An exhausted installation throttle on Check Run discovery is an
        # environment fault, not a gate verdict. Every other quota failure,
        # including a permission 403, stays fatal.
        if (
            allow_environment_degradation
            and is_check_runs_discovery_request(self.repository, method, path)
            and status in (403, 429)
            and INSTALLATION_RATE_LIMIT_MESSAGE in detail
        ):
            return BindingEnvironmentUnavailable(
                f"Check Runs discovery unavailable after HTTP {status} "
                f"retry exhaustion: {exc}"
            )
        if exhausted or self._rate_limit_response(exc):
            return RateLimitExhausted(
                f"quota exhausted, not a binding defect: {exc}"
            )
        return None

    def _send(
        self,
        request: urllib.request.Request,
        method: str,
        path: str,
        *,
        allow_environment_degradation: bool = True,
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
                # Carry the body and the raw rate-limit headers on the error so
                # the retry policy can tell a secondary limit (wait as GitHub
                # asks) from a permission 403 (fail immediately).
                body, rate_headers, diagnostic = self._http_error_details(exc)
                error = github_api.ApiError(diagnostic, status=exc.code)
                error.body = body
                error.rate_headers = rate_headers
                raise error from exc

            except (urllib.error.URLError, TimeoutError) as exc:
                raise github_api.TransportError(
                    f"GitHub API {method} {path} failed: {exc}"
                ) from exc

            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise github_api.TransportError(
                    f"GitHub API {method} {path} returned invalid JSON"
                ) from exc

        def retry_delay(exc: BaseException) -> float | None:
            return self._rate_limit_retry_delay(
                getattr(exc, "status", 0),
                getattr(exc, "rate_headers", {}) or {},
                getattr(exc, "body", ""),
            )

        def retryable(exc: BaseException) -> bool:
            return retry_delay(exc) is not None

        def delay_for(exc: BaseException) -> float:
            return retry_delay(exc) or 0.0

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
                delay_for=delay_for,
                max_retries=HTTP_MAX_RETRIES,
            )
        except github_api.RateLimitError as exc:
            raise self._rate_limit_failure(
                exc,
                method,
                path,
                exhausted=True,
                allow_environment_degradation=allow_environment_degradation,
            ) from exc
        except github_api.ApiError as exc:
            failure = self._rate_limit_failure(
                exc,
                method,
                path,
                exhausted=False,
                allow_environment_degradation=allow_environment_degradation,
            )
            if failure is not None:
                raise failure from exc
            raise BindingError(
                f"GitHub API {method} {path} failed: {exc}"
                "; response is not safely retryable"
            ) from exc
        except github_api.TransportError as exc:
            raise BindingError(str(exc)) from exc

    def request(
        self,
        method: str,
        path: str,
        payload: dict[str, Any] | None = None,
        *,
        allow_environment_degradation: bool = True,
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
        return self._send(request, method, path, allow_environment_degradation=allow_environment_degradation)

    def _check_run_path_from_job_url(self, value: Any) -> tuple[int, str]:
        """Return (Check Run id, API path) from this job's check_run_url.

        The job payload is the only trustworthy statement of which Check Run
        belongs to the current attempt: enumerating Check Runs by SHA and name
        can pick a sibling from another attempt. Fail closed on anything that
        leaves the configured API origin, repository, or path shape.
        """
        if not isinstance(value, str) or not value:
            raise BindingError("current workflow job has no check_run_url")

        parsed = urllib.parse.urlsplit(value)

        if (
            parsed.scheme != urllib.parse.urlsplit(self.api_url).scheme
            or parsed.netloc.lower()
            != urllib.parse.urlsplit(self.api_url).netloc.lower()
        ):
            raise BindingError("Check Run URL left the API origin")
        if parsed.username or parsed.password or parsed.query or parsed.fragment:
            raise BindingError("current workflow job has an invalid check_run_url")

        expected = f"{self.api_base_path}/repos/{self.repository}/check-runs/"
        if not parsed.path.startswith(expected):
            raise BindingError("Check Run URL left the configured repository")

        suffix = parsed.path[len(expected):]
        if re.fullmatch(r"[0-9]+", suffix) is None:
            raise BindingError("current workflow job has an invalid check_run_url")

        return int(suffix), parsed.path[len(self.api_base_path):]

    def find_current_check_run(
        self,
        head_sha: str,
        run_id: str,
        run_attempt: str,
        check_name: str,
    ) -> tuple[int, str]:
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

        run_check_id, check_run_path = self._check_run_path_from_job_url(
            current_jobs[0].get("check_run_url")
        )

        # The current attempt's job URL is the sole source of the Check Run ID.
        # Never enumerate all Check Runs for the SHA.
        result, _ = self.request("GET", check_run_path)

        returned_id = result.get("id")
        if (
            not isinstance(returned_id, int)
            or isinstance(returned_id, bool)
            or returned_id != run_check_id
        ):
            raise BindingError(
                "Check Run response ID differs from current workflow job"
            )
        if result.get("head_sha") != head_sha:
            raise BindingError(
                "current Check Run head_sha differs from captured head SHA"
            )
        if result.get("name") != check_name:
            raise BindingError(
                "current Check Run name differs from expected check name"
            )

        output = result.get("output")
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
            allow_environment_degradation=False,
        )
        output = result.get("output")
        if not isinstance(output, dict):
            raise BindingError("Check Run verification response has no output object")
        summary = output.get("summary")
        if not isinstance(summary, str):
            raise BindingError("Check Run verification response has no string output.summary")
        return summary
