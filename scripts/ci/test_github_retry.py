#!/usr/bin/env python3
"""Unit tests for scripts/ci/github_retry.py."""

from __future__ import annotations

import email.utils
import math
import sys
import unittest
from pathlib import Path

_CI_DIR = str(Path(__file__).resolve().parent)
if _CI_DIR not in sys.path:
    sys.path.insert(0, _CI_DIR)

from github_retry import (  # noqa: E402
    DEFAULT_MAX_DELAY,
    RateLimitExceededError,
    compute_backoff_delay,
    is_rate_limit_http_error,
    is_retryable_http_error,
    parse_retry_after,
)


class ParseRetryAfterTests(unittest.TestCase):
    def test_numeric_seconds_and_cap(self) -> None:
        self.assertEqual(parse_retry_after({"Retry-After": "12"}), 12.0)
        self.assertEqual(parse_retry_after({"retry-after": " 0 "}), 0.0)
        self.assertEqual(
            parse_retry_after({"Retry-After": "120"}, max_delay=60.0), 60.0
        )
        self.assertEqual(
            parse_retry_after({"Retry-After": "120"}, max_delay=None), 120.0
        )

    def test_rejects_nan_inf_and_negative_retry_after(self) -> None:
        for raw in ("nan", "NaN", "inf", "+inf", "-inf", "-5", "-0.1", "invalid"):
            with self.subTest(raw=raw):
                self.assertIsNone(parse_retry_after({"Retry-After": raw}))

    def test_rejects_nan_and_inf_rate_limit_reset(self) -> None:
        for raw in ("nan", "inf", "-inf", "not-a-timestamp"):
            with self.subTest(raw=raw):
                headers = {
                    "X-RateLimit-Remaining": "0",
                    "X-RateLimit-Reset": raw,
                }
                self.assertIsNone(
                    parse_retry_after(headers, now_epoch=1_700_000_000.0)
                )

    def test_http_date_retry_after(self) -> None:
        now = 1_700_000_000.0
        future_date = email.utils.formatdate(now + 25.0, usegmt=True)
        past_date = email.utils.formatdate(now - 10.0, usegmt=True)
        far_future_date = email.utils.formatdate(now + 600.0, usegmt=True)

        self.assertAlmostEqual(
            parse_retry_after({"Retry-After": future_date}, now_epoch=now),
            25.0,
            places=3,
        )
        self.assertEqual(
            parse_retry_after({"Retry-After": past_date}, now_epoch=now), 0.0
        )
        self.assertEqual(
            parse_retry_after(
                {"Retry-After": far_future_date},
                max_delay=60.0,
                now_epoch=now,
            ),
            60.0,
        )
        with self.assertRaises(RateLimitExceededError) as ctx:
            parse_retry_after(
                {"Retry-After": far_future_date},
                max_delay=60.0,
                now_epoch=now,
                raise_on_exceed=True,
            )
        self.assertEqual(ctx.exception.source, "Retry-After")
        self.assertGreater(ctx.exception.wait_seconds, 60.0)

    def test_primary_rate_limit_reset_short_vs_exceeding_max_delay(self) -> None:
        now = 1_700_000_000.0
        short_headers = {
            "X-RateLimit-Remaining": "0",
            "X-RateLimit-Reset": str(int(now + 15)),
        }
        self.assertEqual(
            parse_retry_after(
                short_headers,
                max_delay=60.0,
                now_epoch=now,
                raise_on_exceed=True,
            ),
            15.0,
        )

        long_headers = {
            "X-RateLimit-Remaining": "0",
            "X-RateLimit-Reset": str(int(now + 1800)),
        }
        self.assertEqual(
            parse_retry_after(
                long_headers,
                max_delay=60.0,
                now_epoch=now,
                raise_on_exceed=False,
            ),
            60.0,
        )
        with self.assertRaises(RateLimitExceededError) as ctx:
            parse_retry_after(
                long_headers,
                max_delay=60.0,
                now_epoch=now,
                raise_on_exceed=True,
            )
        self.assertEqual(ctx.exception.source, "X-RateLimit-Reset")
        self.assertEqual(ctx.exception.wait_seconds, 1800.0)
        self.assertEqual(ctx.exception.max_delay, 60.0)

    def test_non_zero_remaining_ignores_reset(self) -> None:
        headers = {
            "X-RateLimit-Remaining": "42",
            "X-RateLimit-Reset": "1700001800",
        }
        self.assertIsNone(parse_retry_after(headers, now_epoch=1_700_000_000.0))


class BackoffAndStatusTests(unittest.TestCase):
    def test_compute_backoff_delay_handles_non_finite_retry_after(self) -> None:
        self.assertEqual(
            compute_backoff_delay(0, base_delay=2.0, retry_after=math.nan), 2.0
        )
        self.assertEqual(
            compute_backoff_delay(1, base_delay=2.0, retry_after=math.inf), 4.0
        )
        self.assertEqual(
            compute_backoff_delay(0, base_delay=2.0, retry_after=7.5), 7.5
        )
        self.assertEqual(
            compute_backoff_delay(10, base_delay=2.0, max_delay=DEFAULT_MAX_DELAY),
            DEFAULT_MAX_DELAY,
        )

    def test_rate_limit_and_retryable_classification(self) -> None:
        self.assertTrue(is_rate_limit_http_error(429))
        self.assertTrue(
            is_rate_limit_http_error(403, "API rate limit exceeded")
        )
        self.assertTrue(
            is_rate_limit_http_error(403, "", {"X-RateLimit-Remaining": "0"})
        )
        self.assertFalse(is_rate_limit_http_error(403, "Forbidden"))
        self.assertTrue(is_retryable_http_error(503))
        self.assertFalse(is_retryable_http_error(404))


if __name__ == "__main__":
    unittest.main()
