#!/usr/bin/env python3
"""Bounded GitHub CLI retries and complete paginated JSON flattening."""
from __future__ import annotations

import json
import math
import os
import re
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Any, Callable, Mapping, Sequence

try:
    from . import github_api
except ImportError:
    import github_api

ApiError = github_api.ApiError
RateLimitError = github_api.RateLimitError
BACKOFF_SECONDS = github_api.BACKOFF_SECONDS

_HTTP_STATUS_RE = re.compile(r"\bHTTP\s+(\d{3})\b", re.IGNORECASE)
_RETRY_AFTER_RE = re.compile(
    r"^\s*Retry-After\s*:\s*(.*?)\s*$",
    re.IGNORECASE | re.MULTILINE,
)
_RATE_LIMIT_MARKERS = (
    "rate limit",
    "secondary rate limit",
    "abuse detection",
)
_RETRYABLE_STATUSES = frozenset({429, 500, 502, 503, 504})


def _gh_command_is_read_only(
    command: Sequence[str],
    input_text: str | None = None,
) -> bool:
    """Return True only for explicitly recognized, read-only gh commands."""
    if not command or os.path.basename(str(command[0])) != "gh":
        return False

    args = [str(arg) for arg in command[1:]]
    if not args:
        return False

    group = args[0]
    if group == "api":
        method: str | None = None
        implicit_post = False
        has_input_body = input_text is not None
        index = 1

        while index < len(args):
            token = args[index]
            if token == "--":
                break

            if token in ("-X", "--method"):
                if index + 1 >= len(args):
                    return False
                method = args[index + 1].upper()
                index += 2
                continue

            if token.startswith("--method="):
                method = token.split("=", 1)[1].upper()
                if not method:
                    return False
                index += 1
                continue

            # gh accepts the short method form -XPOST.
            if token.startswith("-X") and len(token) > 2:
                method = token[2:].upper()
                if not method:
                    return False
                index += 1
                continue

            if token in ("--input",):
                has_input_body = True
                index += 2
                continue
            if token.startswith("--input="):
                has_input_body = True
                index += 1
                continue

            if token in ("-f", "-F", "--field", "--raw-field"):
                implicit_post = True
                index += 2
                continue
            if (
                token.startswith("--field=")
                or token.startswith("--raw-field=")
                or (token.startswith("-f") and len(token) > 2)
                or (token.startswith("-F") and len(token) > 2)
            ):
                implicit_post = True
                index += 1
                continue

            index += 1

        if has_input_body:
            return False
        if method is not None:
            return method in ("GET", "HEAD")
        return not implicit_post

    if group == "auth":
        return len(args) >= 2 and args[1] == "status"
    if group == "status":
        return True

    readonly_subcommands = {
        "pr": {"view", "list", "status", "diff", "checks"},
        "issue": {"view", "list", "status"},
        "release": {"view", "list"},
        "repo": {"view", "list"},
        "run": {"view", "list"},
    }
    return (
        group in readonly_subcommands
        and len(args) >= 2
        and args[1] in readonly_subcommands[group]
    )


def _http_status(message: str) -> int | None:
    match = _HTTP_STATUS_RE.search(message)
    return int(match.group(1)) if match else None


def _is_retryable_http(status: int | None, message: str) -> bool:
    if status in _RETRYABLE_STATUSES:
        return True
    if status == 403:
        lowered = message.lower()
        return any(marker in lowered for marker in _RATE_LIMIT_MARKERS)
    return False


def _retry_after_seconds(
    message: str,
    maximum: float,
) -> float | None:
    """Parse integer Retry-After or HTTP-date and clamp it to the limit."""
    match = _RETRY_AFTER_RE.search(message)
    if not match:
        return None

    value = match.group(1).strip()
    if re.fullmatch(r"\d+", value):
        return min(float(value), maximum)

    try:
        retry_at = parsedate_to_datetime(value)
        if retry_at.tzinfo is None:
            retry_at = retry_at.replace(tzinfo=timezone.utc)
        seconds = (retry_at - datetime.now(timezone.utc)).total_seconds()
        return min(max(0.0, seconds), maximum)
    except (TypeError, ValueError, OverflowError):
        return None


def run_command_with_retries(
    args: Sequence[str],
    *,
    runner: Callable[..., Any],
    input_text: str | None = None,
    cwd: str | None = None,
    env: Mapping[str, str] | None = None,
    timeout: float | None = None,
    sleep: Callable[[float], None] = time.sleep,
    max_retries: int | None = None,
    max_retry_after_seconds: float = 120.0,
    allow_retry: bool | None = None,
) -> str:
    """Run a command, retrying only recognized transient gh HTTP failures.

    The runner is injected so callers retain subprocess.run monkeypatch
    compatibility. Non-gh commands never receive HTTP retry treatment.
    """
    command = [str(arg) for arg in args]
    if not command:
        raise ValueError("command args must not be empty")

    if allow_retry is not None and not isinstance(allow_retry, bool):
        raise TypeError("allow_retry must be bool or None")

    is_gh = (
        command[0] == "gh"
        or os.path.basename(command[0]) == "gh"
    )

    if (
        isinstance(max_retry_after_seconds, bool)
        or not isinstance(max_retry_after_seconds, (int, float))
        or not math.isfinite(float(max_retry_after_seconds))
        or max_retry_after_seconds < 0
    ):
        raise ValueError("max_retry_after_seconds must be finite and non-negative")

    if max_retries is not None and (
        isinstance(max_retries, bool)
        or not isinstance(max_retries, int)
        or max_retries < 0
    ):
        raise ValueError("max_retries must be a non-negative integer")

    # ponytail: omit None kwargs so existing monkeypatched subprocess.run
    # assertions keep an exact call shape; drop the filter only if a caller
    # needs explicit None forwarding.
    run_kwargs: dict[str, Any] = {"text": True, "capture_output": True}
    if input_text is not None:
        run_kwargs["input"] = input_text
    if cwd is not None:
        run_kwargs["cwd"] = cwd
    if env is not None:
        run_kwargs["env"] = dict(env)
    if timeout is not None:
        run_kwargs["timeout"] = timeout

    if not is_gh:
        proc = runner(command, **run_kwargs)
        if proc.returncode != 0:
            detail = (proc.stderr or proc.stdout or "").strip()
            raise RuntimeError(
                f"Command failed ({proc.returncode}): "
                f"{' '.join(command)}\n{detail}"
            )
        return proc.stdout or ""

    retry_enabled = (
        _gh_command_is_read_only(command, input_text)
        if allow_retry is None
        else allow_retry
    )
    retries = (
        len(BACKOFF_SECONDS)
        if max_retries is None
        else max_retries
    ) if retry_enabled else 0
    fallback_index = 0

    def operation() -> dict[str, str]:
        proc = runner(command, **run_kwargs)
        if proc.returncode == 0:
            return {"stdout": proc.stdout or ""}

        stdout = proc.stdout or ""
        stderr = proc.stderr or ""
        response_text = f"{stderr}\n{stdout}"
        message = (
            f"Command failed ({proc.returncode}): "
            f"{' '.join(command)}\n{response_text}"
        )
        status = _http_status(response_text)
        if _is_retryable_http(status, response_text):
            raise ApiError(
                f"HTTP {status}: {response_text}",
                status=status,
            )
        raise RuntimeError(message)

    def retryable(exc: BaseException) -> bool:
        return _is_retryable_http(
            getattr(exc, "status", None),
            str(exc),
        )

    def delay_for(exc: BaseException) -> float:
        nonlocal fallback_index

        index = fallback_index
        fallback_index += 1

        supplied = _retry_after_seconds(
            str(exc),
            float(max_retry_after_seconds),
        )
        if supplied is not None:
            return supplied

        return BACKOFF_SECONDS[
            min(index, len(BACKOFF_SECONDS) - 1)
        ]

    try:
        result = github_api.with_retries(
            operation,
            sleep=sleep,
            retryable=retryable,
            delay_for=delay_for,
            max_retries=retries,
        )
    except ApiError as exc:
        raise RuntimeError(
            f"GitHub CLI request failed after bounded retry policy: {exc}"
        ) from exc

    return result["stdout"]


def flatten_paginated_check_runs(
    raw_json: str,
) -> list[dict[str, Any]]:
    """Flatten single-page or --paginate --slurp check-runs responses."""
    try:
        payload = json.loads(raw_json)
    except (TypeError, json.JSONDecodeError) as exc:
        raise ValueError("Invalid check-runs JSON") from exc

    pages = payload if isinstance(payload, list) else [payload]
    flattened: list[dict[str, Any]] = []

    for page_number, page in enumerate(pages, start=1):
        if not isinstance(page, dict):
            raise ValueError(
                f"Check-runs page {page_number} is not an object"
            )
        runs = page.get("check_runs")
        if runs is None:
            runs = []
        if not isinstance(runs, list):
            raise ValueError(
                f"Check-runs page {page_number} has invalid check_runs"
            )
        for run in runs:
            if not isinstance(run, dict):
                raise ValueError(
                    f"Check-runs page {page_number} contains a non-object item"
                )
            flattened.append(run)

    return flattened


def flatten_paginated_items(
    raw_json: str,
) -> list[dict[str, Any]]:
    """Flatten single-page arrays or --paginate --slurp arrays of arrays."""
    try:
        payload = json.loads(raw_json)
    except (TypeError, json.JSONDecodeError) as exc:
        raise ValueError("Invalid paginated items JSON") from exc

    if not isinstance(payload, list):
        raise ValueError("Paginated items response must be a JSON array")

    if not payload:
        return []

    if all(isinstance(item, dict) for item in payload):
        pages = [payload]
    elif all(isinstance(page, list) for page in payload):
        pages = payload
    else:
        raise ValueError(
            "Paginated items must be an array of objects "
            "or an array of object arrays"
        )

    flattened: list[dict[str, Any]] = []
    for page_number, page in enumerate(pages, start=1):
        for item in page:
            if not isinstance(item, dict):
                raise ValueError(
                    f"Items page {page_number} contains a non-object item"
                )
            flattened.append(item)

    return flattened
