#!/usr/bin/env python3
"""Shared GitHub REST retry-policy helpers (Retry-After + exponential backoff)."""

from __future__ import annotations

from datetime import timezone
import email.utils
import math
import time
from typing import Any, Mapping

DEFAULT_MAX_RETRIES = 3
DEFAULT_BASE_DELAY = 1.0
DEFAULT_MAX_DELAY = 60.0
RETRYABLE_HTTP_STATUSES = frozenset({429, 500, 502, 503, 504})
RATE_LIMIT_MARKER = "rate limit"


class RateLimitExceededError(Exception):
    """Raised when a GitHub rate-limit wait exceeds the configured max_delay."""

    def __init__(
        self,
        wait_seconds: float,
        max_delay: float,
        *,
        reset_epoch: float | None = None,
        source: str = "X-RateLimit-Reset",
    ) -> None:
        self.wait_seconds = wait_seconds
        self.max_delay = max_delay
        self.reset_epoch = reset_epoch
        self.source = source
        super().__init__(
            f"GitHub rate limit wait {wait_seconds:.1f}s ({source}) exceeds "
            f"max_delay {max_delay:.1f}s"
        )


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


def _apply_delay_cap(
    wait_seconds: float,
    max_delay: float | None,
    *,
    raise_on_exceed: bool,
    reset_epoch: float | None = None,
    source: str = "Retry-After",
) -> float:
    if max_delay is not None and math.isfinite(max_delay) and wait_seconds > max_delay:
        if raise_on_exceed:
            raise RateLimitExceededError(
                wait_seconds,
                max_delay,
                reset_epoch=reset_epoch,
                source=source,
            )
        return max_delay
    return wait_seconds


def parse_retry_after(
    headers: Any,
    *,
    max_delay: float | None = DEFAULT_MAX_DELAY,
    now_epoch: float | None = None,
    raise_on_exceed: bool = False,
) -> float | None:
    """Parse Retry-After (seconds or HTTP-date) or X-RateLimit-Reset when exhausted."""
    raw_retry_after = _header_value(headers, "Retry-After")
    if raw_retry_after is not None:
        stripped = raw_retry_after.strip()
        try:
            seconds = float(stripped)
        except ValueError:
            parsed_dt = None
            try:
                parsed_dt = email.utils.parsedate_to_datetime(stripped)
            except (TypeError, ValueError, OverflowError):
                parsed_dt = None
            if parsed_dt is not None:
                if parsed_dt.tzinfo is None:
                    parsed_dt = parsed_dt.replace(tzinfo=timezone.utc)
                current = time.time() if now_epoch is None else now_epoch
                reset_epoch = parsed_dt.timestamp()
                wait_seconds = max(0.0, reset_epoch - current)
                if math.isfinite(wait_seconds):
                    return _apply_delay_cap(
                        wait_seconds,
                        max_delay,
                        raise_on_exceed=raise_on_exceed,
                        reset_epoch=reset_epoch,
                        source="Retry-After",
                    )
        else:
            if math.isfinite(seconds) and seconds >= 0.0:
                return _apply_delay_cap(
                    seconds,
                    max_delay,
                    raise_on_exceed=raise_on_exceed,
                    source="Retry-After",
                )

    remaining = _header_value(headers, "X-RateLimit-Remaining")
    reset_raw = _header_value(headers, "X-RateLimit-Reset")
    if remaining is not None and remaining.strip() == "0" and reset_raw is not None:
        try:
            reset_epoch = float(reset_raw.strip())
        except ValueError:
            return None
        if not math.isfinite(reset_epoch):
            return None
        current = time.time() if now_epoch is None else now_epoch
        wait_seconds = max(0.0, reset_epoch - current)
        if not math.isfinite(wait_seconds):
            return None
        return _apply_delay_cap(
            wait_seconds,
            max_delay,
            raise_on_exceed=raise_on_exceed,
            reset_epoch=reset_epoch,
            source="X-RateLimit-Reset",
        )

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
    if retry_after is not None and math.isfinite(retry_after):
        return min(max(0.0, retry_after), max_delay)
    exponent = max(0, attempt)
    return min(base_delay * (2**exponent), max_delay)
