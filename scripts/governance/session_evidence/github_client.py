"""GitHub REST and GraphQL client with retry/backoff for Session Evidence.

Extracted from ``scripts/governance/session_evidence/validate.py`` to keep that
module within size bounds while preserving full API compatibility.
"""
from __future__ import annotations

import http.client
import json
import os
import re
import random
import sys
import time
import urllib.error
import urllib.request
from typing import Any

from .models import (
    ApiObjectMissing,
    IncompleteValidationError,
    ValidationError,
    facade_attr,
)

_API_ROOT = "https://api.github.com"
_API_VERSION = "2022-11-28"
_TREE_CACHE: dict[tuple[str, str], list[dict]] = {}
_BLOB_CACHE: dict[tuple[str, str, str], str] = {}
_BLOB_BYTES_CACHE: dict[tuple[str, str, str], bytes] = {}

API_MAX_ATTEMPTS = 4
API_RETRY_BASE_SECONDS = 0.5
API_RETRY_JITTER_RATIO = 0.25
API_ERROR_SUMMARY_LIMIT = 300
SLEEP = time.sleep


def _api_endpoint(path: str) -> str:
    if path.startswith("https://"):
        remainder = path.split("://", 1)[1]
        slash = remainder.find("/")
        return remainder[slash:] if slash >= 0 else "/"
    return path


def _api_error_summary(exc: BaseException) -> str:
    summary = f"{type(exc).__name__}: {exc}"
    return summary[:API_ERROR_SUMMARY_LIMIT]


def _api_retry_delay(retry_index: int) -> float:
    base = API_RETRY_BASE_SECONDS * (2 ** retry_index)
    jitter = random.uniform(
        0.0,
        base * API_RETRY_JITTER_RATIO,
    )
    return base + jitter


def _is_rate_limit(status: int, body: str) -> bool:
    """Identify quota rejections so they cannot become content verdicts."""
    if status == 429:
        return True
    if status != 403:
        return False
    return "rate limit" in (body or "").lower()


def _retry_delay(exc: BaseException, retry_index: int) -> float:
    """Honor GitHub's retry instruction before using exponential backoff."""
    headers = getattr(exc, "headers", None)
    retry_after = None
    if headers is not None:
        try:
            retry_after = headers.get("Retry-After")
        except Exception:
            retry_after = None

    if retry_after:
        try:
            return max(0.0, min(float(retry_after), 60.0))
        except (TypeError, ValueError):
            pass

    return _api_retry_delay(retry_index)


def _request_json(path: str, allow_missing: bool = False) -> Any:
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise IncompleteValidationError("GITHUB_TOKEN is missing")

    url = path if path.startswith("https://") else _API_ROOT + path
    endpoint = _api_endpoint(path)
    request = facade_attr("urllib", urllib).request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "X-GitHub-Api-Version": _API_VERSION,
            "User-Agent": "session-evidence-gate",
        },
        method="GET",
    )

    last_error: BaseException | None = None

    for attempt in range(1, API_MAX_ATTEMPTS + 1):
        try:
            with facade_attr("urllib", urllib).request.urlopen(
                request,
                timeout=20,
            ) as response:
                raw = response.read()

        except facade_attr("urllib", urllib).error.HTTPError as exc:
            status = exc.code
            try:
                body = exc.read().decode(
                    "utf-8",
                    errors="replace",
                )
            except Exception:
                body = ""

            summary = _api_error_summary(
                RuntimeError(body or str(exc))
            )

            if allow_missing and status == 404:
                raise ApiObjectMissing(endpoint) from exc

            if (
                not _is_rate_limit(status, body)
                and not 500 <= status <= 599
            ):
                raise IncompleteValidationError(
                    f"GitHub API request failed: endpoint={endpoint}; "
                    f"HTTP {status}; attempt {attempt}/"
                    f"{API_MAX_ATTEMPTS}; {summary}"
                ) from exc

            last_error = exc
            if attempt == API_MAX_ATTEMPTS:
                if _is_rate_limit(status, body):
                    raise IncompleteValidationError(
                        f"GitHub API rate limit: endpoint={endpoint}; "
                        f"HTTP {status}; attempt {attempt}/"
                        f"{API_MAX_ATTEMPTS}; retryable; {summary}"
                    ) from exc

                raise IncompleteValidationError(
                    f"GitHub API retries exhausted: "
                    f"endpoint={endpoint}; HTTP {status}; "
                    f"attempt {attempt}/{API_MAX_ATTEMPTS}; "
                    f"{summary}"
                ) from exc

        except (
            http.client.HTTPException,
            OSError,
            TimeoutError,
            facade_attr("urllib", urllib).error.URLError,
        ) as exc:
            last_error = exc
            summary = _api_error_summary(exc)

            if attempt == API_MAX_ATTEMPTS:
                raise IncompleteValidationError(
                    f"GitHub API retries exhausted: "
                    f"endpoint={endpoint}; attempt "
                    f"{attempt}/{API_MAX_ATTEMPTS}; {summary}"
                ) from exc

        else:
            try:
                return json.loads(
                    raw.decode("utf-8")
                )
            except (
                ValueError,
                UnicodeDecodeError,
            ) as exc:
                raise IncompleteValidationError(
                    f"GitHub API response could not be decoded: "
                    f"endpoint={endpoint}; attempt "
                    f"{attempt}/{API_MAX_ATTEMPTS}; "
                    f"{_api_error_summary(exc)}"
                ) from exc

        delay = _retry_delay(
            last_error or RuntimeError("unknown error"),
            attempt - 1,
        )
        status_text = (
            f" HTTP {last_error.code}"
            if isinstance(last_error, facade_attr("urllib", urllib).error.HTTPError)
            else ""
        )
        print(
            f"NOTICE GitHub API transient failure: "
            f"endpoint={endpoint};{status_text} "
            f"attempt {attempt}/{API_MAX_ATTEMPTS}; "
            f"retry in {delay:.3f}s; "
            f"{_api_error_summary(last_error)}"
        )
        facade_attr("SLEEP", SLEEP)(delay)

    raise IncompleteValidationError(
        f"GitHub API retries exhausted: endpoint={endpoint}; "
        f"attempt {API_MAX_ATTEMPTS}/{API_MAX_ATTEMPTS}; "
        f"{_api_error_summary(last_error or RuntimeError('unknown error'))}"
    )


def gh_api(path: str, allow_missing: bool = False) -> dict:
    """GET a GitHub API endpoint, following Link-header pagination."""
    result = _request_json(path, allow_missing=allow_missing)
    if not isinstance(result, list):
        if not isinstance(result, dict):
            raise IncompleteValidationError(
                f"Unexpected GitHub API response type for {path}"
            )
        return result

    items = list(result)
    url = path if path.startswith("https://") else _API_ROOT + path
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise IncompleteValidationError("GITHUB_TOKEN is missing")

    while True:
        request = facade_attr("urllib", urllib).request.Request(
            url,
            headers={
                "Accept": "application/vnd.github+json",
                "Authorization": f"Bearer {token}",
                "X-GitHub-Api-Version": _API_VERSION,
                "User-Agent": "session-evidence-gate",
            },
            method="GET",
        )

        links = ""
        last_error: BaseException | None = None

        for attempt in range(1, API_MAX_ATTEMPTS + 1):
            try:
                with facade_attr("urllib", urllib).request.urlopen(
                    request,
                    timeout=20,
                ) as response:
                    links = response.headers.get("Link", "")
                break

            except facade_attr("urllib", urllib).error.HTTPError as exc:
                last_error = exc
                try:
                    exc_body = exc.read().decode(
                        "utf-8",
                        errors="replace",
                    )
                except Exception:
                    exc_body = ""

                if (
                    not _is_rate_limit(exc.code, exc_body)
                    and not 500 <= exc.code <= 599
                ):
                    raise IncompleteValidationError(
                        f"GitHub pagination failed: endpoint="
                        f"{_api_endpoint(url)}; HTTP {exc.code}; "
                        f"attempt {attempt}/{API_MAX_ATTEMPTS}; "
                        f"{_api_error_summary(exc)}"
                    ) from exc

                if (
                    _is_rate_limit(exc.code, exc_body)
                    and attempt == API_MAX_ATTEMPTS
                ):
                    raise IncompleteValidationError(
                        f"GitHub pagination rate limit: endpoint="
                        f"{_api_endpoint(url)}; HTTP {exc.code}; "
                        f"attempt {attempt}/{API_MAX_ATTEMPTS}; "
                        f"retryable; {_api_error_summary(exc)}"
                    ) from exc

            except (
                http.client.HTTPException,
                OSError,
                TimeoutError,
                facade_attr("urllib", urllib).error.URLError,
            ) as exc:
                last_error = exc

            if attempt == API_MAX_ATTEMPTS:
                status_text = (
                    f"; HTTP {last_error.code}"
                    if isinstance(
                        last_error,
                        facade_attr("urllib", urllib).error.HTTPError,
                    )
                    else ""
                )
                raise IncompleteValidationError(
                    f"GitHub pagination retries exhausted: "
                    f"endpoint={_api_endpoint(url)}"
                    f"{status_text}; attempt "
                    f"{attempt}/{API_MAX_ATTEMPTS}; "
                    f"{_api_error_summary(last_error or RuntimeError('unknown error'))}"
                ) from last_error

            delay = _retry_delay(
                last_error or RuntimeError("unknown error"),
                attempt - 1,
            )
            print(
                f"NOTICE GitHub pagination transient failure: "
                f"endpoint={_api_endpoint(url)}; "
                f"attempt {attempt}/{API_MAX_ATTEMPTS}; "
                f"retry in {delay:.3f}s; "
                f"{_api_error_summary(last_error or RuntimeError('unknown error'))}"
            )
            facade_attr("SLEEP", SLEEP)(delay)

        next_url = None
        for part in links.split(","):
            if 'rel="next"' in part:
                match = re.search(r"<([^>]+)>", part)
                if match:
                    next_url = match.group(1)
                    break

        if not next_url:
            break

        page = _request_json(next_url)
        if not isinstance(page, list):
            raise IncompleteValidationError(
                "Unexpected paginated GitHub API response"
            )
        items.extend(page)
        url = next_url

    return {"items": items}


def gh_graphql(query: str, variables: dict[str, Any]) -> dict:
    """Execute a GitHub GraphQL query and return its data object.

    GraphQL errors, HTTP failures, malformed responses, and missing data
    are incomplete evidence. Partial GraphQL data is never accepted.
    """
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise IncompleteValidationError("GITHUB_TOKEN is missing")

    payload = json.dumps(
        {
            "query": query,
            "variables": variables,
        }
    ).encode("utf-8")

    request = facade_attr("urllib", urllib).request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "X-GitHub-Api-Version": _API_VERSION,
            "Content-Type": "application/json",
            "User-Agent": "session-evidence-gate",
        },
        method="POST",
    )

    try:
        with facade_attr("urllib", urllib).request.urlopen(request, timeout=20) as response:
            raw = response.read()
        decoded = raw.decode("utf-8")
        result = json.loads(decoded)
    except facade_attr("urllib", urllib).error.HTTPError as exc:
        raise IncompleteValidationError(
            f"GitHub GraphQL HTTP {exc.code}"
        ) from exc
    except (
        facade_attr("urllib", urllib).error.URLError,
        TimeoutError,
        ValueError,
        UnicodeDecodeError,
    ) as exc:
        raise IncompleteValidationError(
            f"GitHub GraphQL request failed: {exc}"
        ) from exc

    if not isinstance(result, dict):
        raise IncompleteValidationError(
            "GitHub GraphQL response is not an object"
        )

    errors = result.get("errors")
    if errors:
        if not isinstance(errors, list):
            raise IncompleteValidationError(
                "GitHub GraphQL returned malformed errors"
            )

        messages = []
        for error in errors:
            if not isinstance(error, dict):
                raise IncompleteValidationError(
                    "GitHub GraphQL returned a malformed error entry"
                )

            message = error.get("message")
            if not isinstance(message, str) or not message.strip():
                raise IncompleteValidationError(
                    "GitHub GraphQL returned an error without a message"
                )

            messages.append(message.strip())

        raise IncompleteValidationError(
            "GitHub GraphQL query failed: " + "; ".join(messages)
        )

    data = result.get("data")
    if not isinstance(data, dict):
        raise IncompleteValidationError(
            "GitHub GraphQL response has no complete data object"
        )

    return data
