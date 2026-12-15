"""Shared test fixtures and HTTP mocks for test_owner_ack_validator_p1*."""

from __future__ import annotations

from datetime import datetime, timezone
import json

HEAD_SHA = "a" * 40
ALT_SHA = "b" * 40
BASE_SHA = "c" * 40
BASE_BRANCH = "release/2026-12-12"
REPO = "oahcom/AiMemoryBrainArchitecture"
PR_NUMBER = 3857
HEAD_TS = "2026-12-10T10:00:00Z"
ACK_TS = "2026-12-10T11:00:00Z"
EVAL_NOW = datetime(2026, 12, 10, 12, 0, 0, tzinfo=timezone.utc)

UUID_WORKER = "11111111-1111-4111-8111-111111111111"
UUID_AUTHOR = "22222222-2222-4222-8222-222222222222"
UUID_COMMITTER = "33333333-3333-4333-8333-333333333333"
UUID_OWNER_A = "44444444-4444-4444-8444-444444444444"
UUID_OWNER_D = "55555555-5555-4555-8555-555555555555"
UUID_OWNER_I = "66666666-6666-4666-8666-666666666666"
UUID_RETIRED = "99999999-9999-4999-8999-999999999999"

class _FakeHttpResponse:
    def __init__(self, body: str, link: str = "") -> None:
        self._body = body.encode("utf-8")
        self.headers = {"Link": link}

    def read(self) -> bytes:
        return self._body

    def __enter__(self) -> "_FakeHttpResponse":
        return self

    def __exit__(self, *exc: object) -> bool:
        return False


def _fake_urlopen(routes: list[tuple[str, str, str]]):
    """routes: ordered (url_substring, body, link_header) triples."""

    def _open(req, timeout=30):  # noqa: ANN001 - mirrors urlopen signature.
        url = req.full_url
        for needle, body, link in routes:
            if needle in url:
                return _FakeHttpResponse(body, link)
        raise AssertionError(f"unexpected GitHub URL: {url}")

    return _open


def _pr_payload(changed_files: int) -> str:
    return json.dumps(
        {
            "number": PR_NUMBER,
            "changed_files": changed_files,
            "user": {"login": "oahcom"},
            "base": {"sha": BASE_SHA, "ref": BASE_BRANCH},
            "head": {"sha": HEAD_SHA},
            "labels": [{"name": "fast-track"}],
        }
    )


def _commit_payload() -> str:
    return json.dumps(
        {
            "commit": {"committer": {"date": HEAD_TS}},
            "author": {"login": "worker-bot"},
            "committer": {"login": "committer-bot"},
        }
    )
