"""Contract tests for scripts/ci/check_protection_fingerprint.py (stdlib-only)."""

from __future__ import annotations

import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock
import urllib.error

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.ci import check_protection_fingerprint as cpf


def _full_payload(
    contexts: list[str] | None = None,
    *,
    enforce_admins: bool = True,
    linear_history: bool = True,
) -> dict[str, object]:
    return {
        "required_status_checks": {
            "strict": False,
            "contexts": contexts if contexts is not None else ["gate-b", "gate-a"],
        },
        "required_signatures": {"enabled": True},
        "enforce_admins": {"enabled": enforce_admins},
        "required_linear_history": {"enabled": linear_history},
        "allow_force_pushes": {"enabled": False},
        "allow_deletions": {"enabled": False},
        "block_creations": {"enabled": False},
        "required_conversation_resolution": {"enabled": True},
        "lock_branch": {"enabled": False},
        "allow_fork_syncing": {"enabled": False},
        "required_pull_request_reviews": {
            "required_approving_review_count": 1,
            "dismiss_stale_reviews": True,
        },
    }


def _summary_payload(
    contexts: list[str] | None = None,
    *,
    enforcement_level: str = "everyone",
) -> dict[str, object]:
    return {
        "protection": {
            "enabled": True,
            "required_status_checks": {
                "contexts": contexts if contexts is not None else ["gate-a", "gate-b"],
                "enforcement_level": enforcement_level,
            },
        }
    }


def _graphql_node(
    pattern: str = "main",
    contexts: list[str] | None = None,
    *,
    is_admin_enforced: bool = True,
    requires_conversation_resolution: bool = True,
) -> dict[str, object]:
    return {
        "pattern": pattern,
        "isAdminEnforced": is_admin_enforced,
        "requiresStrictStatusChecks": False,
        "requiresStatusChecks": True,
        "requiresApprovingReviews": True,
        "requiresConversationResolution": requires_conversation_resolution,
        "requiredStatusCheckContexts": (
            contexts if contexts is not None else ["gate-b", "gate-a"]
        ),
    }


def _write_inventory(path: Path, contexts: list[str]) -> Path:
    doc = {
        "schema_version": "1",
        "inventories": [{
            "effective_from": "2026-01-01T00:00:00Z",
            "effective_until": None,
            "source": "contract-test",
            "contexts": contexts,
        }],
    }
    path.write_text(json.dumps(doc), encoding="utf-8")
    return path


def _write_v4_baseline(
    path: Path, contexts: list[str] | None = None, *, enforce_admins: bool = True
) -> Path:
    fp = cpf.extract_fingerprint(
        _full_payload(contexts=contexts, enforce_admins=enforce_admins)
    )
    summary = cpf.extract_summary_fingerprint(_summary_payload(contexts=contexts))
    exp = {"pr": "#100", "head": "a" * 40, "run": "9001", "date": "2026-12-24"}
    cpf.write_baseline(path, fp, exp, summary)
    return path


class _FakeResponse:
    def __init__(self, payload: bytes) -> None:
        self._payload = payload

    def read(self) -> bytes:
        return self._payload

    def __enter__(self) -> _FakeResponse:
        return self

    def __exit__(self, exc_type: object, exc: object, tb: object) -> bool:
        return False


def _http_error(code: int, reason: str = "Forbidden") -> urllib.error.HTTPError:
    return urllib.error.HTTPError(
        "https://api.github.com/test", code, reason, None, io.BytesIO(b"")
    )


def _run_main(
    argv: list[str],
    *,
    environ: dict[str, str] | None = None,
    payload_fetcher: object = None,
    summary_payload_fetcher: object = None,
    graphql_payload_fetcher: object = None,
) -> tuple[int, str, str]:
    stdout, stderr = io.StringIO(), io.StringIO()
    kwargs: dict[str, object] = {"environ": environ if environ is not None else {}}
    if payload_fetcher is not None:
        kwargs["payload_fetcher"] = payload_fetcher
    if summary_payload_fetcher is not None:
        kwargs["summary_payload_fetcher"] = summary_payload_fetcher
    if graphql_payload_fetcher is not None:
        kwargs["graphql_payload_fetcher"] = graphql_payload_fetcher
    with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
        rc = cpf.main(argv, **kwargs)  # type: ignore[arg-type]
    return rc, stdout.getvalue(), stderr.getvalue()


class TestUrlAndHttpTransport(unittest.TestCase):
    def test_api_url_and_parser_defaults(self) -> None:
        url = cpf._api_url("oahcom/repo", "release/2026-12-24", "/protection")
        self.assertEqual(
            url,
            "https://api.github.com/repos/oahcom/repo/branches/"
            "release%2F2026-12-24/protection",
        )
        for bad_repo in ("", "noslash", "/missing-owner", "missing-repo/"):
            with self.assertRaisesRegex(cpf.IncompleteError, "owner/repository"):
                cpf._api_url(bad_repo, "main")

        parsed = cpf.build_parser().parse_args([])
        self.assertEqual(parsed.repo, cpf.DEFAULT_REPO)
        self.assertEqual(parsed.branch, cpf.DEFAULT_BRANCH)
        self.assertEqual(parsed.endpoint, "auto")
        self.assertFalse(parsed.write)

    def test_request_json_headers_and_error_translation(self) -> None:
        captured: list[tuple[object, int]] = []

        def fake_urlopen(req: object, timeout: int = 0) -> _FakeResponse:
            captured.append((req, timeout))
            return _FakeResponse(json.dumps({"ok": True}).encode("utf-8"))

        with mock.patch("urllib.request.urlopen", side_effect=fake_urlopen):
            self.assertEqual(cpf.fetch_payload("oahcom/repo", "main", "tok-1"), {"ok": True})
            self.assertEqual(cpf.fetch_summary_payload("oahcom/repo", "main", ""), {"ok": True})

        req_tok, timeout_1 = captured[0]
        req_no_tok, _ = captured[1]
        self.assertEqual(timeout_1, 30)
        self.assertEqual(req_tok.get_header("Authorization"), "Bearer tok-1")
        self.assertIsNone(req_no_tok.get_header("Authorization"))

        with mock.patch("urllib.request.urlopen", side_effect=_http_error(403, "Denied")):
            with self.assertRaises(cpf.ApiError) as ctx:
                cpf.fetch_payload("oahcom/repo", "main", "tok")
            self.assertEqual(ctx.exception.status, 403)

        with mock.patch("urllib.request.urlopen", side_effect=urllib.error.URLError("dns")):
            with self.assertRaises(cpf.ApiError) as ctx:
                cpf.fetch_summary_payload("oahcom/repo", "main", "")
            self.assertIsNone(ctx.exception.status)

        with mock.patch("urllib.request.urlopen", return_value=_FakeResponse(b"not-json")):
            with self.assertRaisesRegex(cpf.IncompleteError, "invalid JSON"):
                cpf.fetch_payload("oahcom/repo", "main", "tok")

        with mock.patch("urllib.request.urlopen", return_value=_FakeResponse(b"[1, 2]")):
            with self.assertRaisesRegex(cpf.IncompleteError, "JSON object"):
                cpf.fetch_payload("oahcom/repo", "main", "tok")

    def test_fetch_graphql_payload_validation_and_exact_pattern_match(self) -> None:
        with self.assertRaisesRegex(cpf.IncompleteError, "owner/repository"):
            cpf.fetch_graphql_payload("badrepo", "main", "tok")
        with self.assertRaisesRegex(cpf.IncompleteError, "GITHUB_TOKEN is required"):
            cpf.fetch_graphql_payload("oahcom/repo", "main", "")

        gql_ok = {
            "data": {"repository": {"branchProtectionRules": {
                "nodes": [_graphql_node("other"), _graphql_node("main")]
            }}}
        }
        with mock.patch(
            "urllib.request.urlopen",
            return_value=_FakeResponse(json.dumps(gql_ok).encode("utf-8")),
        ) as m_open:
            node = cpf.fetch_graphql_payload("oahcom/repo", "main", "tok-gql")
            self.assertEqual(node["pattern"], "main")
            req = m_open.call_args[0][0]
            self.assertEqual(req.get_method(), "POST")
            self.assertEqual(req.get_header("Authorization"), "bearer tok-gql")

        bad_cases = (
            ({"errors": [{"message": "rate limit"}]}, "returned errors"),
            ({"data": None}, "data must be an object"),
            ({"data": {"repository": None}}, "repository was not found"),
            ({"data": {"repository": {}}}, "branchProtectionRules is missing"),
            ({"data": {"repository": {"branchProtectionRules": {"nodes": "x"}}}}, "nodes is invalid"),
            ({"data": {"repository": {"branchProtectionRules": {"nodes": []}}}}, "found 0"),
            (
                {"data": {"repository": {"branchProtectionRules": {
                    "nodes": [_graphql_node("main"), _graphql_node("main")]
                }}}},
                "found 2",
            ),
        )
        for payload, pattern in bad_cases:
            with mock.patch(
                "urllib.request.urlopen",
                return_value=_FakeResponse(json.dumps(payload).encode("utf-8")),
            ):
                with self.assertRaisesRegex(cpf.IncompleteError, pattern):
                    cpf.fetch_graphql_payload("oahcom/repo", "main", "tok")


class TestWriteLiveBaselineAndCliWrite(unittest.TestCase):
    def test_write_live_baseline_existing_and_new_files(self) -> None:
        exp = {"pr": "#101", "head": "b" * 40, "run": "42", "date": "2026-12-24"}
        with tempfile.TemporaryDirectory() as tmp:
            inv = _write_inventory(Path(tmp) / "req.json", ["gate-a", "gate-b"])
            dest = Path(tmp) / "baseline.json"
            live_full = cpf.extract_fingerprint(_full_payload())

            cpf._write_live_baseline(
                dest, "full", live_full, exp, "oahcom/repo", "main", "tok",
                lambda r, b, t: _summary_payload(),
                lambda r, b, t: _full_payload(),
                inv,
            )
            doc = cpf.load_baseline_document(dest)
            self.assertEqual(doc["fingerprint"]["contexts"], ["gate-a", "gate-b"])
            self.assertEqual(doc["summary_fingerprint"]["enforcement_level"], "everyone")

            updated_summary = cpf.extract_summary_fingerprint(
                _summary_payload(enforcement_level="non_admins")
            )
            cpf._write_live_baseline(
                dest, "summary", updated_summary, exp, "oahcom/repo", "main", "",
                lambda r, b, t: _summary_payload(),
                lambda r, b, t: _full_payload(),
                inv,
            )
            self.assertEqual(
                cpf.load_baseline_document(dest)["summary_fingerprint"]["enforcement_level"],
                "non_admins",
            )

            absent_sum = Path(tmp) / "absent_sum.json"
            with self.assertRaisesRegex(cpf.IncompleteError, "without a token"):
                cpf._write_live_baseline(
                    absent_sum, "summary", updated_summary, exp, "oahcom/repo", "main", "",
                    lambda r, b, t: _summary_payload(),
                    lambda r, b, t: _full_payload(),
                    inv,
                )

    def test_cli_write_requires_experiment_args_and_full_rest_endpoint(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "baseline.json"
            inv = _write_inventory(Path(tmp) / "req.json", ["gate-a", "gate-b"])
            called = False

            def boom(*_args: object) -> dict[str, object]:
                nonlocal called
                called = True
                return {}

            rc, _, err = _run_main(
                ["--write", "--fingerprint", str(dest)],
                environ={"GITHUB_TOKEN": "tok"},
                payload_fetcher=boom,
            )
            self.assertEqual(rc, 2)
            self.assertIn("--write requires --experiment-pr", err)
            self.assertFalse(called)

            write_args = [
                "--write", "--fingerprint", str(dest), "--required-contexts", str(inv),
                "--experiment-pr", "#200", "--experiment-head", "c" * 40,
                "--experiment-run", "77", "--experiment-date", "2026-12-24",
            ]

            rc, _, err = _run_main(
                ["--endpoint", "summary", *write_args],
                environ={"GITHUB_TOKEN": "tok"},
                summary_payload_fetcher=lambda r, b, t: _summary_payload(),
            )
            self.assertEqual(rc, 2)
            self.assertIn("refusing to write a partial baseline", err)
            self.assertFalse(dest.exists())

            rc, _, err = _run_main(
                ["--endpoint", "auto", *write_args],
                environ={"GITHUB_TOKEN": "tok"},
                payload_fetcher=lambda r, b, t: (_ for _ in ()).throw(cpf.ApiError("403", 403)),
                graphql_payload_fetcher=lambda r, b, t: _graphql_node("main"),
            )
            self.assertEqual(rc, 2)
            self.assertIn("refusing to write a partial baseline", err)
            self.assertFalse(dest.exists())

            rc, out, err = _run_main(
                ["--endpoint", "full", *write_args],
                environ={"GITHUB_TOKEN": "tok"},
                payload_fetcher=lambda r, b, t: _full_payload(),
                summary_payload_fetcher=lambda r, b, t: _summary_payload(),
            )
            self.assertEqual(rc, 0, msg=err)
            self.assertIn("full baseline written", out)
            self.assertTrue(dest.exists())


class TestCliCheckModesAndFallback(unittest.TestCase):
    def test_full_endpoint_pass_loosening_policy_violation_and_missing_token(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            baseline = _write_v4_baseline(Path(tmp) / "base.json")
            inv = _write_inventory(Path(tmp) / "req.json", ["gate-a", "gate-b"])

            rc, _, err = _run_main(
                ["--endpoint", "full", "--fingerprint", str(baseline)],
                environ={},
            )
            self.assertEqual(rc, 2)
            self.assertIn("GITHUB_TOKEN is required for --endpoint full", err)

            rc, out, err = _run_main(
                ["--endpoint", "full", "--fingerprint", str(baseline),
                 "--required-contexts", str(inv)],
                environ={"GITHUB_TOKEN": "tok"},
                payload_fetcher=lambda r, b, t: _full_payload(),
            )
            self.assertEqual(rc, 0, msg=err)
            self.assertIn("FIELD strict:", out)
            self.assertNotIn("POLICY_VIOLATION:", out)

            rc, _, _ = _run_main(
                ["--endpoint", "full", "--fingerprint", str(baseline)],
                environ={"GITHUB_TOKEN": "tok"},
                payload_fetcher=lambda r, b, t: _full_payload(linear_history=False),
            )
            self.assertEqual(rc, 1)

            rc, out, _ = _run_main(
                ["--endpoint", "full", "--fingerprint", str(baseline)],
                environ={"GITHUB_TOKEN": "tok"},
                payload_fetcher=lambda r, b, t: _full_payload(enforce_admins=False),
            )
            self.assertEqual(rc, 1)
            self.assertIn("POLICY_VIOLATION: live enforce_admins must be True", out)

    def test_auto_mode_graphql_fallback_summary_fallback_and_non_fallback_errors(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            baseline = _write_v4_baseline(Path(tmp) / "base.json")

            rc, out, err = _run_main(
                ["--endpoint", "auto", "--fingerprint", str(baseline)],
                environ={"GITHUB_TOKEN": "tok"},
                payload_fetcher=lambda r, b, t: (_ for _ in ()).throw(cpf.ApiError("429", 429)),
                graphql_payload_fetcher=lambda r, b, t: _graphql_node("main"),
            )
            self.assertEqual(rc, 0, msg=err)
            self.assertIn("REST_QUOTA_EXHAUSTED: /protection returned HTTP 429", out)
            self.assertIn("PROTECTION SOURCE: GraphQL branchProtectionRules", out)

            rc, out, _ = _run_main(
                ["--endpoint", "auto", "--fingerprint", str(baseline)],
                environ={"GITHUB_TOKEN": "tok"},
                payload_fetcher=lambda r, b, t: (_ for _ in ()).throw(cpf.ApiError("404", 404)),
                graphql_payload_fetcher=lambda r, b, t: _graphql_node(
                    "main", requires_conversation_resolution=False
                ),
            )
            self.assertEqual(rc, 1)
            self.assertIn("REST_DEGRADED: /protection returned HTTP 404", out)

            rc, out, _ = _run_main(
                ["--endpoint", "auto", "--fingerprint", str(baseline)],
                environ={"GITHUB_TOKEN": "tok"},
                payload_fetcher=lambda r, b, t: (_ for _ in ()).throw(cpf.ApiError("403", 403)),
                graphql_payload_fetcher=lambda r, b, t: (_ for _ in ()).throw(
                    cpf.IncompleteError("gql down")
                ),
                summary_payload_fetcher=lambda r, b, t: _summary_payload(),
            )
            self.assertEqual(rc, 2)
            self.assertIn("GRAPHQL_DEGRADED: gql down", out)

            gql_called = False

            def should_not_run(*_args: object) -> dict[str, object]:
                nonlocal gql_called
                gql_called = True
                return {}

            rc, _, err = _run_main(
                ["--endpoint", "auto", "--fingerprint", str(baseline)],
                environ={"GITHUB_TOKEN": "tok"},
                payload_fetcher=lambda r, b, t: (_ for _ in ()).throw(cpf.ApiError("500", 500)),
                graphql_payload_fetcher=should_not_run,
            )
            self.assertEqual(rc, 2)
            self.assertIn("INCOMPLETE: 500", err)
            self.assertFalse(gql_called)

    def test_summary_endpoint_and_unexpected_errors_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            baseline = _write_v4_baseline(Path(tmp) / "base.json")

            rc, _, _ = _run_main(
                ["--endpoint", "summary", "--fingerprint", str(baseline)],
                summary_payload_fetcher=lambda r, b, t: _summary_payload(),
            )
            self.assertEqual(rc, 2)

            rc, _, err = _run_main(
                ["--endpoint", "auto", "--fingerprint", str(baseline)],
                environ={"GITHUB_TOKEN": "tok"},
                payload_fetcher=lambda r, b, t: (_ for _ in ()).throw(RuntimeError("boom")),
            )
            self.assertEqual(rc, 2)
            self.assertIn("INCOMPLETE: unexpected checker error: boom", err)


if __name__ == "__main__":
    unittest.main()
