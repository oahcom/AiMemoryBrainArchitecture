"""Retry and fail-closed tests for Session Evidence GitHub API reads."""

import io
import json
import os
import unittest
from http.client import IncompleteRead
from unittest import mock

from scripts.governance.session_evidence import validate


class FakeResponse:
    def __init__(
        self,
        payload: bytes,
        headers: dict[str, str] | None = None,
    ) -> None:
        self.payload = payload
        self.headers = headers or {}

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def read(self) -> bytes:
        return self.payload


class RequestJsonRetryTests(unittest.TestCase):
    endpoint = "/repos/example/repo/git/trees/abc?recursive=1"

    def setUp(self) -> None:
        self.token_patch = mock.patch.dict(
            os.environ,
            {"GITHUB_TOKEN": "test-token"},
        )
        self.token_patch.start()
        self.addCleanup(self.token_patch.stop)

        self.sleep_patch = mock.patch.object(
            validate,
            "SLEEP",
            lambda _seconds: None,
        )
        self.sleep_patch.start()
        self.addCleanup(self.sleep_patch.stop)

    def test_incomplete_read_once_then_success(self) -> None:
        expected = {"tree": [{"path": "README.md"}]}
        calls = []

        def fake_urlopen(request, timeout):
            calls.append(request.full_url)
            if len(calls) == 1:
                raise IncompleteRead(
                    b'{"tree":',
                    12,
                )
            return FakeResponse(
                json.dumps(expected).encode("utf-8")
            )

        with mock.patch.object(
            validate.urllib.request,
            "urlopen",
            side_effect=fake_urlopen,
        ):
            result = validate._request_json(self.endpoint)

        self.assertEqual(result, expected)
        self.assertEqual(len(calls), 2)
        self.assertTrue(
            calls[0].endswith("/git/trees/abc?recursive=1")
        )

    def test_persistent_incomplete_read_fails_closed(self) -> None:
        calls = []

        def fake_urlopen(request, timeout):
            calls.append(request.full_url)
            raise IncompleteRead(
                b'{"tree":',
                12,
            )

        with mock.patch.object(
            validate.urllib.request,
            "urlopen",
            side_effect=fake_urlopen,
        ):
            with self.assertRaises(
                validate.IncompleteValidationError
            ) as caught:
                validate._request_json(self.endpoint)

        self.assertEqual(
            len(calls),
            validate.API_MAX_ATTEMPTS,
        )
        message = str(caught.exception)
        self.assertIn("retries exhausted", message)
        self.assertIn("attempt 4/4", message)
        self.assertIn("/repos/example/repo/git/trees/abc", message)
        self.assertIn("IncompleteRead", message)

    def test_http_5xx_once_then_success(self) -> None:
        calls = []
        expected = {"ok": True}

        def fake_urlopen(request, timeout):
            calls.append(request.full_url)
            if len(calls) == 1:
                raise __import__("urllib.error").error.HTTPError(
                    request.full_url,
                    503,
                    "Service Unavailable",
                    {},
                    io.BytesIO(b"temporary failure"),
                )
            return FakeResponse(
                json.dumps(expected).encode("utf-8")
            )

        with mock.patch.object(
            validate.urllib.request,
            "urlopen",
            side_effect=fake_urlopen,
        ):
            result = validate._request_json(self.endpoint)

        self.assertEqual(result, expected)
        self.assertEqual(len(calls), 2)

    def test_http_404_fails_without_retry(self) -> None:
        calls = []

        def fake_urlopen(request, timeout):
            calls.append(request.full_url)
            raise __import__("urllib.error").error.HTTPError(
                request.full_url,
                404,
                "Not Found",
                {},
                io.BytesIO(b"not found"),
            )

        with mock.patch.object(
            validate.urllib.request,
            "urlopen",
            side_effect=fake_urlopen,
        ):
            with self.assertRaises(
                validate.IncompleteValidationError
            ) as caught:
                validate._request_json(self.endpoint)

        self.assertEqual(len(calls), 1)
        self.assertIn("HTTP 404", str(caught.exception))
        self.assertIn("attempt 1/4", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
