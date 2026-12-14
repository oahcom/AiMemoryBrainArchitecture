#!/usr/bin/env python3
"""Shared GitHub REST retry-policy helpers (Retry-After + exponential backoff)."""

from __future__ import annotations

import time
from typing import Any, Mapping

DEFAULT_MAX_RETRIES = 3
DEFAULT_BASE_DELAY = 1.0
DEFAULT_MAX_DELAY = 60.0
RETRYABLE_HTTP_STATUSES = frozenset({429, 500, 502, 503, 504})
RATE_LIMIT_MARKER = "rate limit"


def _header_value(headers: Any, name: str) -> str | None:
    if headers is None:
        return None
    target = name.lower()
    if isinstance(headers, Mapping):
        for key, value in headers.items():
            if isinstance(key, str) and key.lower() == target:
                return str(value)
        return None
    getter = getattr(headers, "get", None)
    if callable(getter):
        val = getter(name)
        if val is not None:
            return str(val)
        val = getter(target)
        if val is not None:
            return str(val)
    return None


def parse_retry_after(
    headers: Any,
    *,
    max_delay: float = DEFAULT_MAX_DELAY,
    now_epoch: float | None = None,
) -> float | None:
    """Parse Retry-After (seconds) or X-RateLimit-Reset when quota is exhausted."""
    raw_retry_after = _header_value(headers, "Retry-After")
    if raw_retry_after is not None:
        try:
            seconds = float(raw_retry_after.strip())
        except ValueError:
            seconds = -1.0
        if seconds >= 0.0:
            return min(seconds, max_delay)

    remaining = _header_value(headers, "X-RateLimit-Remaining")
    reset_raw = _header_value(headers, "X-RateLimit-Reset")
    if remaining is not None and remaining.strip() == "0" and reset_raw is not None:
        try:
            reset_epoch = float(reset_raw.strip())
        except ValueError:
            return None
        current = time.time() if now_epoch is None else now_epoch
        wait_seconds = max(0.0, reset_epoch - current)
        return min(wait_seconds, max_delay)

    return None


def is_rate_limit_http_error(
    status: int,
    body_or_reason: str = "",
    headers: Any = None,
) -> bool:
    """Return True for HTTP 429 or HTTP 403 rate-limit responses."""
    if status == 429:
        return True
    if status != 403:
        return False
    if RATE_LIMIT_MARKER in body_or_reason.lower():
        return True
    remaining = _header_value(headers, "X-RateLimit-Remaining")
    if remaining is not None and remaining.strip() == "0":
        return True
    return _header_value(headers, "Retry-After") is not None


def is_retryable_http_error(
    status: int,
    body_or_reason: str = "",
    headers: Any = None,
) -> bool:
    """Return True for 429, 403 rate-limit, and 5xx transient responses."""
    if status in RETRYABLE_HTTP_STATUSES or status >= 500:
        return True
    return is_rate_limit_http_error(status, body_or_reason, headers)


def compute_backoff_delay(
    attempt: int,
    *,
    base_delay: float = DEFAULT_BASE_DELAY,
    max_delay: float = DEFAULT_MAX_DELAY,
    retry_after: float | None = None,
) -> float:
    """Compute bounded delay in seconds, honoring Retry-After if provided."""
    if retry_after is not None:
        return min(max(0.0, retry_after), max_delay)
    exponent = max(0, attempt)
    return min(base_delay * (2**exponent), max_delay)
