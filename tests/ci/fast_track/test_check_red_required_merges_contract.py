"""Contract and boundary tests for scripts/ci/check_red_required_merges.py (stdlib-only)."""

from __future__ import annotations

import base64
import contextlib
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock
import urllib.parse

REPO_ROOT = Path(__file__).resolve().parents[3]
CI_DIR = REPO_ROOT / "scripts" / "ci"
SCRIPT_PATH = CI_DIR / "check_red_required_merges.py"

if str(CI_DIR) not in sys.path:
    sys.path.insert(0, str(CI_DIR))

import check_red_required_merges as mod  # noqa: E402

MERGE_SHA_1 = "1" * 40
MERGE_SHA_2 = "2" * 40
HEAD_SHA_1 = "a" * 40
HEAD_SHA_2 = "b" * 40
INPUT_SHA_A = "c" * 64


def _b64_contents(payload: object, *, kind: str = "file", encoding: str = "base64") -> dict[str, object]:
    raw = json.dumps(payload).encode("utf-8")
    return {
        "type": kind,
        "encoding": encoding,
        "content": base64.b64encode(raw).decode("ascii"),
    }


def _inventory_doc(
    contexts: list[str],
    effective_from: str = "2026-11-01T00:00:00Z",
    effective_until: str | None = None,
) -> dict[str, object]:
    return {
        "schema_version": "1",
        "inventories": [
            {
                "effective_from": effective_from,
                "effective_until": effective_until,
                "contexts": contexts,
            }
        ],
    }


def _pull_payload(
    number: int,
    *,
    merge_sha: str = MERGE_SHA_1,
    head_sha: str = HEAD_SHA_1,
    merged_at: str = "2026-12-20T10:00:00Z",
) -> dict[str, object]:
    return {
        "number": number,
        "merge_commit_sha": merge_sha,
        "head": {"sha": head_sha},
        "merged_at": merged_at,
    }


def _check_run(
    run_id: int,
    name: str,
    *,
    status: str = "completed",
    conclusion: str | None = "success",
    completed_at: str | None = "2026-12-20T09:50:00Z",
    output_summary: str | None = None,
) -> dict[str, object]:
    return {
        "id": run_id,
        "name": name,
        "status": status,
        "conclusion": conclusion,
        "started_at": "2026-12-20T09:45:00Z",
        "completed_at": completed_at,
        "output": None if output_summary is None else {"summary": output_summary},
    }


class _StubGitHubServer:
    """Thread-safe local HTTP server exercising real urllib transport and headers."""

    def __init__(self, responder) -> None:
        self.responder = responder
        self.requests: list[tuple[str, dict[str, str]]] = []
        self._lock = threading.Lock()
        parent = self

        class _Handler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:  # noqa: N802
                headers_lower = {k.lower(): v for k, v in self.headers.items()}
                with parent._lock:
                    parent.requests.append((self.path, headers_lower))
                status, resp_headers, body = parent.responder(self.path, headers_lower)
                if isinstance(body, (dict, list)):
                    raw = json.dumps(body).encode("utf-8")
                elif isinstance(body, str):
                    raw = body.encode("utf-8")
                else:
                    raw = body
                self.send_response(status)
                for hk, hv in (resp_headers or {}).items():
                    self.send_header(hk, hv)
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def log_message(self, format: str, *args: object) -> None:  # noqa: A002
                return

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        self.base_url = f"http://127.0.0.1:{self._server.server_port}"
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)

    def __enter__(self) -> "_StubGitHubServer":
        self._thread.start()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self._server.shutdown()
        self._server.server_close()
        self._thread.join(timeout=5)


class TestCLISubprocessContract(unittest.TestCase):
    def _run_cli(self, *args: str, env_override: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
        env = {k: v for k, v in os.environ.items() if k != "GITHUB_TOKEN"}
        if env_override:
            env.update(env_override)
        return subprocess.run(
            [sys.executable, "-S", str(SCRIPT_PATH), *args],
            capture_output=True,
            text=True,
            env=env,
            timeout=30,
            check=False,
        )

    def test_diff_base_and_commit_fail_closed_contract(self) -> None:
        r1 = self._run_cli("--diff-base", "abc")
        self.assertEqual(r1.returncode, 2)
        self.assertIn("INCOMPLETE: --diff-base requires --commit", r1.stderr)

        r2 = self._run_cli("--diff-base", "abc", "--commit", "def")
        self.assertEqual(r2.returncode, 2)
        self.assertIn("INCOMPLETE: --diff-base is fail-closed", r2.stderr)

        r3 = self._run_cli("--commit", "def")
        self.assertEqual(r3.returncode, 2)
        self.assertIn("INCOMPLETE: --commit may only be used with --diff-base", r3.stderr)

    def test_window_token_repo_and_baseline_validation(self) -> None:
        r_window = self._run_cli(
            "--since", "2026-12-24T12:00:00Z",
            "--until", "2026-12-24T11:00:00Z",
        )
        self.assertEqual(r_window.returncode, 2)
        self.assertIn("--since is later than --until", r_window.stderr)

        with tempfile.TemporaryDirectory() as tmp:
            baseline = Path(tmp) / "baseline.txt"
            baseline.write_text("# empty baseline\n", encoding="utf-8")
            debt = Path(tmp) / "missing-debt.json"

            r_tok = self._run_cli(
                "--baseline", str(baseline),
                "--debt", str(debt),
                "--token-env", "UNSET_CONTRACT_TOKEN",
            )
            self.assertEqual(r_tok.returncode, 2)
            self.assertIn("GITHUB_TOKEN is missing", r_tok.stderr)

            r_repo = self._run_cli(
                "--baseline", str(baseline),
                "--debt", str(debt),
                "--repo", "invalid-repo-no-slash",
                "--token-env", "CONTRACT_TOKEN",
                env_override={"CONTRACT_TOKEN": "tok"},
            )
            self.assertEqual(r_repo.returncode, 2)
            self.assertIn("invalid repository", r_repo.stderr)

            r_missing_base = self._run_cli("--baseline", str(Path(tmp) / "nope.txt"))
            self.assertEqual(r_missing_base.returncode, 2)
            self.assertIn("cannot read baseline", r_missing_base.stderr)

    def test_positive_int_cli_guards(self) -> None:
        for flag in ("--days", "--limit"):
            r = self._run_cli(flag, "0")
            self.assertEqual(r.returncode, 2)
            self.assertIn("must be greater than or equal to 1", r.stderr)


class TestHelpersAndParserContract(unittest.TestCase):
    def test_parser_defaults_and_repo_alias(self) -> None:
        parser = mod.build_parser()
        args = parser.parse_args([])
        self.assertEqual(args.repository, mod.DEFAULT_REPOSITORY)
        self.assertEqual(args.days, mod.DEFAULT_WINDOW_DAYS)
        self.assertEqual(args.limit, mod.DEFAULT_LIMIT)
        self.assertEqual(args.format, "text")
        self.assertEqual(args.token_env, "GITHUB_TOKEN")

        args_repo = parser.parse_args(["--repo", "org/repo", "--format", "schema"])
        self.assertEqual(args_repo.repository, "org/repo")
        self.assertEqual(args_repo.format, "schema")

        args_repository = parser.parse_args(["--repository", "org/other"])
        self.assertEqual(args_repository.repository, "org/other")

    def test_run_concurrent_ordered_preserves_order_and_propagates_errors(self) -> None:
        self.assertEqual(mod._run_concurrent_ordered([], lambda x: x, 4), [])
        self.assertEqual(mod._run_concurrent_ordered([7], lambda x: x * 2, 4), [14])
        self.assertEqual(mod._run_concurrent_ordered([1, 2, 3], lambda x: x + 1, 1), [2, 3, 4])

        # Reverse sleep durations force out-of-order completion; output must stay ordered.
        def _worker(n: int) -> int:
            time.sleep((4 - n) * 0.01)
            return n * 10

        self.assertEqual(mod._run_concurrent_ordered([1, 2, 3, 4], _worker, 4), [10, 20, 30, 40])

        def _failing_worker(n: int) -> int:
            if n == 2:
                raise mod.Incomplete("boom-2")
            return n

        with self.assertRaisesRegex(mod.Incomplete, "boom-2"):
            mod._run_concurrent_ordered([1, 2, 3], _failing_worker, 3)

    def test_red_findings_and_schema_output_counts(self) -> None:
        f_red = mod.Finding(MERGE_SHA_1, HEAD_SHA_1, "ctx-a", "failure", "2026-12-20T09:50:00Z", "2026-12-20T10:00:00Z")
        f_miss = mod.Finding(MERGE_SHA_1, HEAD_SHA_1, "ctx-b", "MISSING", "MISSING", "2026-12-20T10:00:00Z")
        self.assertEqual(mod._red_findings([f_red, f_miss]), [f_red])

        since = mod.parse_timestamp("2026-12-19T00:00:00Z")
        until = mod.parse_timestamp("2026-12-21T00:00:00Z")
        schema = mod._schema_output(
            since=since,
            until=until,
            repository="oahcom/AiMemoryBrainArchitecture",
            limit=50,
            findings=[f_red, f_miss],
            supersessions=[],
            new_failures=[f_red.as_failure()],
            filtered_out_of_window=3,
            baselined_count=0,
            unrecorded_inventories=[{"merge_sha": MERGE_SHA_2, "pr_number": "99", "merged_at": "2026-12-20T08:00:00Z", "path": "p"}],
        )
        self.assertEqual(schema["schema_version"], 1)
        self.assertEqual(schema["checker"], mod.CHECKER)
        self.assertEqual(schema["finding_count"], 2)
        self.assertEqual(schema["red_count"], 1)
        self.assertEqual(schema["missing_count"], 1)
        self.assertEqual(schema["new_finding_count"], 1)
        self.assertEqual(schema["filtered_out_of_window"], 3)
        self.assertEqual(schema["unrecorded_inventory_count"], 1)
        self.assertEqual(len(schema["new_findings"]), 1)
        self.assertEqual(schema["new_findings"][0]["context"], "ctx-a")


class TestGitHubAPITransportAndPaginationContract(unittest.TestCase):
    def test_constructor_validation_and_worker_clamping(self) -> None:
        with self.assertRaisesRegex(mod.Incomplete, "GITHUB_TOKEN is missing"):
            mod.GitHubAPI("", "org/repo")
        with self.assertRaisesRegex(mod.Incomplete, "invalid repository"):
            mod.GitHubAPI("tok", "noslash")
        api = mod.GitHubAPI("tok", "org/repo", max_workers=0)
        self.assertEqual(api.max_workers, 1)

    def test_request_headers_404_and_non_retryable_401_403(self) -> None:
        def responder(path: str, headers: dict[str, str]):
            if path == "/ok":
                return 200, {"Content-Type": "application/json"}, {"ok": True}
            if path == "/missing":
                return 404, {}, {"message": "Not Found"}
            if path == "/unauth":
                return 401, {}, {"message": "Bad credentials"}
            if path == "/forbidden":
                return 403, {}, {"message": "Resource not accessible by integration"}
            if path == "/bad-json":
                return 200, {}, "{not-json"
            if path == "/non-obj":
                return 200, {}, [1, 2, 3]
            return 500, {}, {}

        with _StubGitHubServer(responder) as srv:
            api = mod.GitHubAPI("secret-tok", "org/repo")
            res = api.request(f"{srv.base_url}/ok")
            self.assertEqual(res, {"ok": True})
            _, req_headers = srv.requests[0]
            self.assertEqual(req_headers["authorization"], "Bearer secret-tok")
            self.assertEqual(req_headers["accept"], "application/vnd.github+json")
            self.assertEqual(req_headers["x-github-api-version"], "2022-11-28")
            self.assertEqual(req_headers["user-agent"], "check-red-required-merges")

            self.assertIsNone(api.request(f"{srv.base_url}/missing", allow_not_found=True))
            with self.assertRaisesRegex(mod.Incomplete, "HTTP 404"):
                api.request(f"{srv.base_url}/missing", allow_not_found=False)

            before = len(srv.requests)
            with self.assertRaisesRegex(mod.Incomplete, "HTTP 401"):
                api.request(f"{srv.base_url}/unauth")
            self.assertEqual(len(srv.requests) - before, 1)

            before = len(srv.requests)
            with self.assertRaisesRegex(mod.Incomplete, "HTTP 403"):
                api.request(f"{srv.base_url}/forbidden")
            self.assertEqual(len(srv.requests) - before, 1)

            with self.assertRaisesRegex(mod.Incomplete, "invalid JSON"):
                api.request(f"{srv.base_url}/bad-json")
            with self.assertRaisesRegex(mod.Incomplete, "non-object JSON"):
                api.request(f"{srv.base_url}/non-obj")

    def test_retry_on_5xx_429_rate_limit_cap_and_transport_errors(self) -> None:
        counters = {"5xx_recover": 0, "5xx_fail": 0, "rl_recover": 0, "rl_exhaust": 0}

        def responder(path: str, _headers: dict[str, str]):
            if path == "/5xx-recover":
                counters["5xx_recover"] += 1
                if counters["5xx_recover"] < 3:
                    return 503, {"Retry-After": "1"}, {"message": "unavailable"}
                return 200, {}, {"recovered": True}
            if path == "/5xx-fail":
                counters["5xx_fail"] += 1
                return 502, {}, {"message": "bad gateway"}
            if path == "/rl-recover":
                counters["rl_recover"] += 1
                if counters["rl_recover"] == 1:
                    return 429, {"Retry-After": "2"}, {"message": "too many requests"}
                return 200, {}, {"rl_ok": True}
            if path == "/rl-cap":
                return 429, {"Retry-After": "999"}, {"message": "rate limit exceeded"}
            if path == "/rl-exhaust":
                counters["rl_exhaust"] += 1
                return 403, {"X-RateLimit-Remaining": "0"}, {"message": "API rate limit exceeded"}
            return 404, {}, {}

        with _StubGitHubServer(responder) as srv, mock.patch.object(mod.time, "sleep") as sleep_mock:
            api = mod.GitHubAPI("tok", "org/repo")
            self.assertEqual(api.request(f"{srv.base_url}/5xx-recover"), {"recovered": True})
            self.assertEqual(counters["5xx_recover"], 3)

            with self.assertRaisesRegex(mod.Incomplete, "HTTP 502 after 3 attempts"):
                api.request(f"{srv.base_url}/5xx-fail")
            self.assertEqual(counters["5xx_fail"], 3)

            self.assertEqual(api.request(f"{srv.base_url}/rl-recover"), {"rl_ok": True})
            self.assertEqual(counters["rl_recover"], 2)

            with self.assertRaisesRegex(mod.Incomplete, "rate limit wait exceeds cap"):
                api.request(f"{srv.base_url}/rl-cap")

            with self.assertRaisesRegex(mod.Incomplete, "rate limit remained active after 3 retries"):
                api.request(f"{srv.base_url}/rl-exhaust")
            self.assertEqual(counters["rl_exhaust"], 4)
            self.assertGreater(sleep_mock.call_count, 0)

        # Transport error retry exhaustion
        with mock.patch.object(
            mod.urllib.request,
            "urlopen",
            side_effect=http.client.RemoteDisconnected("closed"),
        ) as urlopen_mock, mock.patch.object(mod.time, "sleep"):
            api = mod.GitHubAPI("tok", "org/repo")
            with self.assertRaisesRegex(mod.Incomplete, "transport failed after 3 attempts"):
                api.request("https://api.github.com/test")
            self.assertEqual(urlopen_mock.call_count, 3)

    def test_paginated_multipage_limit_and_fail_closed_truncation(self) -> None:
        def responder(path: str, _headers: dict[str, str]):
            parsed = urllib.parse.urlparse(path)
            page = int(urllib.parse.parse_qs(parsed.query).get("page", ["1"])[0])
            if parsed.path == "/complete":
                pages = {
                    1: {"total_count": 3, "items": [{"id": 1}, {"id": 2}]},
                    2: {"total_count": 3, "items": [{"id": 3}]},
                }
                return 200, {}, pages[page]
            if parsed.path == "/truncated":
                return 200, {}, {"total_count": 5, "items": [{"id": 1}]}
            if parsed.path == "/bad-item":
                return 200, {}, {"total_count": 1, "items": ["not-a-dict"]}
            if parsed.path == "/bad-total":
                return 200, {}, {"total_count": True, "items": []}
            if parsed.path == "/no-list":
                return 200, {}, {"total_count": 0}
            return 404, {}, {}

        with _StubGitHubServer(responder) as srv, mock.patch.object(mod, "PER_PAGE", 2):
            api = mod.GitHubAPI("tok", "org/repo")
            with self.assertRaisesRegex(mod.Incomplete, "limit must be greater than or equal to 1"):
                api.paginated(f"{srv.base_url}/complete", limit=0)

            self.assertEqual(
                api.paginated(f"{srv.base_url}/complete"),
                [{"id": 1}, {"id": 2}, {"id": 3}],
            )
            # Explicit limit stops early without triggering incomplete pagination error.
            self.assertEqual(
                api.paginated(f"{srv.base_url}/complete", limit=2),
                [{"id": 1}, {"id": 2}],
            )
            with self.assertRaisesRegex(mod.Incomplete, "pagination incomplete"):
                api.paginated(f"{srv.base_url}/truncated")
            with self.assertRaisesRegex(mod.Incomplete, "malformed item"):
                api.paginated(f"{srv.base_url}/bad-item")
            with self.assertRaisesRegex(mod.Incomplete, "invalid total_count"):
                api.paginated(f"{srv.base_url}/bad-total")
            with self.assertRaisesRegex(mod.Incomplete, "no item list"):
                api.paginated(f"{srv.base_url}/no-list")


class TestGitHubAPIDomainMethodsContract(unittest.TestCase):
    def test_merged_pull_requests_filters_exact_window_and_tracks_count(self) -> None:
        pulls_by_num = {
            10: _pull_payload(10, merged_at="2026-12-20T09:59:59Z"),  # before since
            11: _pull_payload(11, merged_at="2026-12-20T10:00:00Z"),  # exact since
            12: _pull_payload(12, merged_at="2026-12-20T12:00:00Z"),  # exact until
            13: _pull_payload(13, merged_at="2026-12-20T12:00:01Z"),  # after until
        }

        def responder(path: str, _headers: dict[str, str]):
            if path.startswith("/search/issues"):
                return 200, {}, {
                    "total_count": 4,
                    "items": [{"number": 10}, {"number": 11}, {"number": 12}, {"number": 13}],
                }
            if path.startswith("/repos/org/repo/pulls/"):
                num = int(path.rsplit("/", 1)[-1])
                return 200, {}, pulls_by_num[num]
            return 404, {}, {}

        with _StubGitHubServer(responder) as srv, mock.patch.object(mod, "API_ROOT", srv.base_url):
            api = mod.GitHubAPI("tok", "org/repo", max_workers=2)
            since = mod.parse_timestamp("2026-12-20T10:00:00Z")
            until = mod.parse_timestamp("2026-12-20T12:00:00Z")
            result = api.merged_pull_requests(since, until, limit=10)
            self.assertEqual([p["number"] for p in result], [11, 12])
            self.assertEqual(api.filtered_out_of_window, 2)

    def test_check_runs_for_head_and_required_contexts_at_caching_and_guards(self) -> None:
        contents_calls = 0

        def responder(path: str, _headers: dict[str, str]):
            nonlocal contents_calls
            parsed = urllib.parse.urlparse(path)
            if parsed.path.endswith("/contents/scripts/ci/config/main-required-contexts.json"):
                contents_calls += 1
                ref = urllib.parse.parse_qs(parsed.query).get("ref", [""])[0]
                if ref == MERGE_SHA_1:
                    return 200, {}, _b64_contents(_inventory_doc(["gate-a"]))
                if ref == MERGE_SHA_2:
                    return 404, {}, {"message": "Not Found"}
                if ref == "3" * 40:
                    return 200, {}, _b64_contents(_inventory_doc(["gate-a"]), kind="dir")
                if ref == "4" * 40:
                    return 200, {}, {"type": "file", "encoding": "none", "content": "{}"}
                if ref == "5" * 40:
                    return 200, {}, {"type": "file", "encoding": "base64", "content": "%%%invalid%%%"}
            if parsed.path.endswith(f"/commits/{HEAD_SHA_1}/check-runs"):
                return 200, {}, {"total_count": 1, "check_runs": [_check_run(1, "gate-a")]}
            return 404, {}, {}

        with _StubGitHubServer(responder) as srv, mock.patch.object(mod, "API_ROOT", srv.base_url):
            api = mod.GitHubAPI("tok", "org/repo")

            with self.assertRaisesRegex(mod.Incomplete, "invalid PR head SHA"):
                api.check_runs_for_head("not-a-sha")
            runs = api.check_runs_for_head(HEAD_SHA_1)
            self.assertEqual(len(runs), 1)

            with self.assertRaisesRegex(mod.Incomplete, "invalid merge commit SHA"):
                api.required_contexts_at("scripts/ci/config/main-required-contexts.json", "short")
            for bad_path in ("", "/abs/path.json", "a/../b.json", "a//b.json", "a\x00b.json"):
                with self.assertRaisesRegex(mod.Incomplete, "invalid required-context inventory repository path"):
                    api.required_contexts_at(bad_path, MERGE_SHA_1)

            inv1 = api.required_contexts_at("scripts/ci/config/main-required-contexts.json", MERGE_SHA_1)
            inv2 = api.required_contexts_at("scripts/ci/config/main-required-contexts.json", MERGE_SHA_1)
            self.assertIsNotNone(inv1)
            self.assertEqual(inv1, inv2)
            self.assertEqual(contents_calls, 1)

            # 404 None result is also cached.
            self.assertIsNone(api.required_contexts_at("scripts/ci/config/main-required-contexts.json", MERGE_SHA_2))
            self.assertIsNone(api.required_contexts_at("scripts/ci/config/main-required-contexts.json", MERGE_SHA_2))
            self.assertEqual(contents_calls, 2)

            with self.assertRaisesRegex(mod.Incomplete, "not a file"):
                api.required_contexts_at("scripts/ci/config/main-required-contexts.json", "3" * 40)
            with self.assertRaisesRegex(mod.Incomplete, "unsupported encoding"):
                api.required_contexts_at("scripts/ci/config/main-required-contexts.json", "4" * 40)
            with self.assertRaisesRegex(mod.Incomplete, "not valid base64 UTF-8 JSON"):
                api.required_contexts_at("scripts/ci/config/main-required-contexts.json", "5" * 40)


class TestMainEndToEndContract(unittest.TestCase):
    def _run_main(self, argv: list[str]) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = mod.main(argv)
        return rc, out.getvalue(), err.getvalue()

    def test_end_to_end_red_missing_supersession_unrecorded_and_post_merge_anchor(self) -> None:
        # PR 101: ctx-red failed pre-merge (09:50) then reran green post-merge (10:05 -> ignored!),
        #         ctx-super failed (09:40) then succeeded pre-merge (09:55 -> supersession event),
        #         ctx-missing has no pre-merge run -> MISSING (not counted as new red).
        # PR 102: unrecorded inventory (404) -> recorded in unrecorded_inventories, check-runs skipped.
        # PR 103: merged outside exact window -> counted in filtered_out_of_window.
        pr101 = _pull_payload(101, merge_sha=MERGE_SHA_1, head_sha=HEAD_SHA_1, merged_at="2026-12-20T10:00:00Z")
        pr102 = _pull_payload(102, merge_sha=MERGE_SHA_2, head_sha=HEAD_SHA_2, merged_at="2026-12-20T10:30:00Z")
        pr103 = _pull_payload(103, merge_sha="3" * 40, head_sha="e" * 40, merged_at="2026-12-20T08:00:00Z")

        pr101_runs = [
            _check_run(1, "ctx-red", conclusion="failure", completed_at="2026-12-20T09:50:00Z"),
            _check_run(2, "ctx-red", conclusion="success", completed_at="2026-12-20T10:05:00Z"),
            _check_run(
                3, "ctx-super", conclusion="failure", completed_at="2026-12-20T09:40:00Z",
                output_summary=f"AI-GATE-INPUT-SHA256: {INPUT_SHA_A}",
            ),
            _check_run(
                4, "ctx-super", conclusion="success", completed_at="2026-12-20T09:55:00Z",
                output_summary=f"AI-GATE-INPUT-SHA256: {INPUT_SHA_A}",
            ),
        ]
        check_run_requests: list[str] = []

        def responder(path: str, _headers: dict[str, str]):
            parsed = urllib.parse.urlparse(path)
            if parsed.path == "/search/issues":
                return 200, {}, {"total_count": 3, "items": [{"number": 101}, {"number": 102}, {"number": 103}]}
            if parsed.path == "/repos/org/repo/pulls/101":
                return 200, {}, pr101
            if parsed.path == "/repos/org/repo/pulls/102":
                return 200, {}, pr102
            if parsed.path == "/repos/org/repo/pulls/103":
                return 200, {}, pr103
            if parsed.path.endswith("/contents/inv.json"):
                ref = urllib.parse.parse_qs(parsed.query).get("ref", [""])[0]
                if ref == MERGE_SHA_1:
                    return 200, {}, _b64_contents(_inventory_doc(["ctx-red", "ctx-super", "ctx-missing"]))
                return 404, {}, {"message": "Not Found"}
            if parsed.path.endswith("/check-runs"):
                check_run_requests.append(parsed.path)
                if HEAD_SHA_1 in parsed.path:
                    return 200, {}, {"total_count": len(pr101_runs), "check_runs": pr101_runs}
                return 200, {}, {"total_count": 0, "check_runs": []}
            return 404, {}, {}

        with tempfile.TemporaryDirectory() as tmp:
            baseline_path = Path(tmp) / "baseline.txt"
            baseline_path.write_text("# empty\n", encoding="utf-8")
            debt_path = Path(tmp) / "debt.json"
            debt_path.write_text(json.dumps({"schema_version": 1, "records": []}), encoding="utf-8")

            base_argv = [
                "--repo", "org/repo",
                "--since", "2026-12-20T09:00:00Z",
                "--until", "2026-12-20T11:00:00Z",
                "--baseline", str(baseline_path),
                "--debt", str(debt_path),
                "--required-contexts", "inv.json",
                "--token", "tok",
            ]

            with _StubGitHubServer(responder) as srv, mock.patch.object(mod, "API_ROOT", srv.base_url):
                rc_schema, out_schema, err_schema = self._run_main([*base_argv, "--format", "schema"])
                self.assertEqual(rc_schema, 1, err_schema)
                data = json.loads(out_schema)
                self.assertEqual(data["finding_count"], 2)
                self.assertEqual(data["red_count"], 1)
                self.assertEqual(data["missing_count"], 1)
                self.assertEqual(data["new_finding_count"], 1)
                self.assertEqual(data["baselined_count"], 0)
                self.assertEqual(data["supersession_count"], 1)
                self.assertTrue(data["supersessions"][0]["same_verified_input"])
                self.assertEqual(data["unrecorded_inventory_count"], 1)
                self.assertEqual(data["unrecorded_inventories"][0]["pr_number"], "102")
                self.assertEqual(data["filtered_out_of_window"], 1)
                # PR 102 had unrecorded inventory, so check-runs must not be fetched for HEAD_SHA_2.
                self.assertEqual(check_run_requests, [f"/repos/org/repo/commits/{HEAD_SHA_1}/check-runs"])

                rc_text, out_text, err_text = self._run_main([*base_argv, "--format", "text"])
                self.assertEqual(rc_text, 1, err_text)
                self.assertIn(f"RED_REQUIRED_MERGE {MERGE_SHA_1} ctx-red failure", out_text)
                self.assertIn(f"RED_REQUIRED_MERGE {MERGE_SHA_1} ctx-missing MISSING", out_text)
                self.assertIn("REQUIRED_CONTEXT_SUPERSESSION", out_text)
                self.assertIn(f"REQUIRED_CONTEXT_INVENTORY unrecorded merge_sha={MERGE_SHA_2} pr=#102", out_text)
                self.assertIn(
                    "RED_REQUIRED_MERGES_SUMMARY total=2 red=1 missing=1 baselined=0 new=1 "
                    "supersessions=1 filtered_out_of_window=1 unrecorded_inventories=1",
                    out_text,
                )

                # Adding the exact red finding to the debt ledger suppresses it -> exit 0.
                debt_path.write_text(
                    json.dumps(
                        {
                            "schema_version": 1,
                            "records": [
                                {
                                    "merge_sha": MERGE_SHA_1,
                                    "check_name": "ctx-red",
                                    "failure_timestamp": "2026-12-20T09:50:00Z",
                                    "merge_timestamp": "2026-12-20T10:00:00Z",
                                    "debt_status": "active",
                                    "evidence_reference": "contract-test",
                                }
                            ],
                        }
                    ),
                    encoding="utf-8",
                )
                rc_debt, out_debt, err_debt = self._run_main([*base_argv, "--format", "schema"])
                self.assertEqual(rc_debt, 0, err_debt)
                debt_data = json.loads(out_debt)
                self.assertEqual(debt_data["new_finding_count"], 0)
                self.assertEqual(debt_data["baselined_count"], 1)

    def test_end_to_end_deduplicates_shared_merge_sha_and_wraps_pr_errors(self) -> None:
        pr201 = _pull_payload(201, merge_sha=MERGE_SHA_1, head_sha=HEAD_SHA_1, merged_at="2026-12-20T10:00:00Z")
        pr202 = _pull_payload(202, merge_sha=MERGE_SHA_1, head_sha=HEAD_SHA_2, merged_at="2026-12-20T10:01:00Z")
        contents_fetches = 0

        def responder(path: str, _headers: dict[str, str]):
            nonlocal contents_fetches
            parsed = urllib.parse.urlparse(path)
            if parsed.path == "/search/issues":
                return 200, {}, {"total_count": 2, "items": [{"number": 201}, {"number": 202}]}
            if parsed.path == "/repos/org/repo/pulls/201":
                return 200, {}, pr201
            if parsed.path == "/repos/org/repo/pulls/202":
                return 200, {}, pr202
            if parsed.path.endswith("/contents/inv.json"):
                contents_fetches += 1
                return 200, {}, _b64_contents(_inventory_doc(["gate-a"]))
            if parsed.path.endswith(f"/commits/{HEAD_SHA_1}/check-runs"):
                return 200, {}, {"total_count": 1, "check_runs": [_check_run(1, "gate-a")]}
            if parsed.path.endswith(f"/commits/{HEAD_SHA_2}/check-runs"):
                # Completed run without conclusion triggers Incomplete wrapped with PR #202.
                return 200, {}, {
                    "total_count": 1,
                    "check_runs": [_check_run(2, "gate-a", conclusion=None)],
                }
            return 404, {}, {}

        with tempfile.TemporaryDirectory() as tmp:
            baseline_path = Path(tmp) / "baseline.txt"
            baseline_path.write_text("# empty\n", encoding="utf-8")
            with _StubGitHubServer(responder) as srv, mock.patch.object(mod, "API_ROOT", srv.base_url):
                rc, _out, err = self._run_main(
                    [
                        "--repo", "org/repo",
                        "--since", "2026-12-20T09:00:00Z",
                        "--until", "2026-12-20T11:00:00Z",
                        "--baseline", str(baseline_path),
                        "--debt", str(Path(tmp) / "no-debt.json"),
                        "--required-contexts", "inv.json",
                        "--token", "tok",
                    ]
                )
        self.assertEqual(rc, 2)
        self.assertIn("INCOMPLETE: PR #202:", err)
        self.assertEqual(contents_fetches, 1)


if __name__ == "__main__":
    unittest.main()
