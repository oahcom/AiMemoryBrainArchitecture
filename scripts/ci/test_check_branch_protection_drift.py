#!/usr/bin/env python3
"""Unit tests for scripts/ci/check_branch_protection_drift.py (AID-2026-2857)."""

from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

import check_branch_protection_drift as drift  # noqa: E402
import check_protection_fingerprint as cpf  # noqa: E402


def _make_baseline_doc(
    contexts: list[str] | None = None,
    *,
    strict: bool = False,
    enforce_admins: bool = True,
) -> dict[str, Any]:
    ctx = list(
        contexts
        if contexts is not None
        else [
            "BMCP conformance suite (hard gate)",
            "GOV-DOC-001 structural checks",
            "Test reachability",
        ]
    )
    return {
        "schema_version": 4,
        "experiment": {
            "date": "2026-12-09",
            "head": "ff99958870000000000000000000000000000000",
            "pr": "#1946",
            "run": "1",
        },
        "fingerprint": {
            "allow_deletions": False,
            "allow_force_pushes": False,
            "allow_fork_syncing": False,
            "block_creations": False,
            "contexts": sorted(ctx),
            "enforce_admins": enforce_admins,
            "lock_branch": False,
            "required_conversation_resolution": False,
            "required_linear_history": False,
            "required_pull_request_reviews": None,
            "required_signatures": False,
            "strict": strict,
        },
        "summary_fingerprint": {
            "contexts": sorted(ctx),
            "enabled": True,
            "enforcement_level": "everyone",
        },
    }


def _make_rest_payload(
    contexts: list[str],
    *,
    strict: bool = False,
    enforce_admins: bool = True,
) -> dict[str, Any]:
    return {
        "required_status_checks": {
            "strict": strict,
            "contexts": list(contexts),
        },
        "enforce_admins": {"enabled": enforce_admins},
        "required_linear_history": {"enabled": False},
        "allow_force_pushes": {"enabled": False},
        "allow_deletions": {"enabled": False},
        "block_creations": {"enabled": False},
        "required_conversation_resolution": {"enabled": False},
        "lock_branch": {"enabled": False},
        "allow_fork_syncing": {"enabled": False},
        "required_signatures": {"enabled": False},
    }


def _make_graphql_node(
    contexts: list[str],
    *,
    strict: bool = False,
    enforce_admins: bool = True,
) -> dict[str, Any]:
    return {
        "pattern": "main",
        "requiresStatusChecks": True,
        "requiresStrictStatusChecks": strict,
        "requiredStatusCheckContexts": list(contexts),
        "isAdminEnforced": enforce_admins,
        "requiresApprovingReviews": False,
        "requiredApprovingReviewCount": 0,
        "dismissesStaleReviews": False,
        "requiresCodeOwnerReviews": False,
        "requireLastPushApproval": False,
        "requiresLinearHistory": False,
        "allowsForcePushes": False,
        "allowsDeletions": False,
        "blocksCreations": False,
        "requiresConversationResolution": False,
        "lockBranch": False,
        "lockAllowsFetchAndMerge": False,
        "requiresCommitSignatures": False,
    }


def _make_summary_payload(contexts: list[str]) -> dict[str, Any]:
    return {
        "protection": {
            "enabled": True,
            "required_status_checks": {
                "enforcement_level": "everyone",
                "contexts": list(contexts),
            },
        }
    }


class BranchProtectionDriftTests(unittest.TestCase):
    def _write_baseline(self, tmpdir: str, doc: dict[str, Any]) -> str:
        path = Path(tmpdir) / "protection-fingerprint.json"
        path.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
        return str(path)

    def _run_main(self, argv: list[str], **kwargs: Any) -> tuple[int, str, str]:
        out = io.StringIO()
        err = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = drift.main(argv, **kwargs)
        return code, out.getvalue(), err.getvalue()

    def test_rest_exact_match_passes(self) -> None:
        doc = _make_baseline_doc()
        contexts = doc["fingerprint"]["contexts"]
        with tempfile.TemporaryDirectory() as tmp:
            fp_path = self._write_baseline(tmp, doc)
            code, out, _ = self._run_main(
                ["--fingerprint", fp_path, "--endpoint", "full"],
                environ={"GITHUB_TOKEN": "tok"},
                payload_fetcher=lambda _r, _b, _t: _make_rest_payload(contexts),
            )
        self.assertEqual(code, 0)
        self.assertIn("ONLY_BASE (0): (none)", out)
        self.assertIn("ONLY_LIVE (0): (none)", out)
        self.assertIn("BASE_COUNT: 3 / LIVE_COUNT: 3", out)
        self.assertIn("RESULT: PASS", out)

    def test_rest_loosened_missing_context_fails(self) -> None:
        doc = _make_baseline_doc()
        live_contexts = doc["fingerprint"]["contexts"][:-1]
        with tempfile.TemporaryDirectory() as tmp:
            fp_path = self._write_baseline(tmp, doc)
            code, out, _ = self._run_main(
                ["--fingerprint", fp_path, "--endpoint", "full"],
                environ={"GITHUB_TOKEN": "tok"},
                payload_fetcher=lambda _r, _b, _t: _make_rest_payload(live_contexts),
            )
        self.assertEqual(code, 1)
        self.assertIn("ONLY_BASE (1): Test reachability", out)
        self.assertIn("ONLY_LIVE (0): (none)", out)
        self.assertIn("BASE_COUNT: 3 / LIVE_COUNT: 2", out)
        self.assertIn("RESULT: FAIL", out)

    def test_rest_tightened_extra_context_fails_closed(self) -> None:
        doc = _make_baseline_doc()
        live_contexts = doc["fingerprint"]["contexts"] + ["Injected extra context"]
        with tempfile.TemporaryDirectory() as tmp:
            fp_path = self._write_baseline(tmp, doc)
            code, out, _ = self._run_main(
                ["--fingerprint", fp_path, "--endpoint", "full"],
                environ={"GITHUB_TOKEN": "tok"},
                payload_fetcher=lambda _r, _b, _t: _make_rest_payload(live_contexts),
            )
        self.assertEqual(code, 1)
        self.assertIn("ONLY_BASE (0): (none)", out)
        self.assertIn("ONLY_LIVE (1): Injected extra context", out)
        self.assertIn("BASE_COUNT: 3 / LIVE_COUNT: 4", out)
        self.assertIn("RESULT: FAIL", out)

    def test_rest_tightened_boolean_strict_fails_closed(self) -> None:
        doc = _make_baseline_doc(strict=False)
        contexts = doc["fingerprint"]["contexts"]
        with tempfile.TemporaryDirectory() as tmp:
            fp_path = self._write_baseline(tmp, doc)
            code, out, _ = self._run_main(
                ["--fingerprint", fp_path, "--endpoint", "full"],
                environ={"GITHUB_TOKEN": "tok"},
                payload_fetcher=lambda _r, _b, _t: _make_rest_payload(
                    contexts, strict=True
                ),
            )
        self.assertEqual(code, 1)
        self.assertIn("RESULT: FAIL", out)

    def test_graphql_fallback_with_unverifiable_fields_returns_exit_two(self) -> None:
        doc = _make_baseline_doc()
        contexts = doc["fingerprint"]["contexts"]
        with tempfile.TemporaryDirectory() as tmp:
            fp_path = self._write_baseline(tmp, doc)

            def rest_403(_r: str, _b: str, _t: str) -> dict[str, Any]:
                raise cpf.ApiError("HTTP 403", status=403)

            code, out, _ = self._run_main(
                ["--fingerprint", fp_path, "--endpoint", "auto"],
                environ={"GITHUB_TOKEN": "tok"},
                payload_fetcher=rest_403,
                graphql_payload_fetcher=lambda _r, _b, _t: _make_graphql_node(contexts),
            )
        self.assertEqual(code, 2)
        self.assertIn("PROTECTION SOURCE: GraphQL branchProtectionRules", out)
        self.assertIn("INCOMPLETE: unverifiable field(s)", out)
        self.assertIn("RESULT: INCOMPLETE", out)
        self.assertNotIn("RESULT: PASS", out)

    def test_graphql_reviews_dict_marks_incomplete_even_without_other_unverifiable(
        self,
    ) -> None:
        doc = _make_baseline_doc()
        doc["fingerprint"]["required_pull_request_reviews"] = {
            "required_approving_review_count": 2,
            "dismiss_stale_reviews": False,
            "require_code_owner_reviews": False,
        }
        live_fp = dict(doc["fingerprint"])
        live_fp["required_pull_request_reviews"] = True
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            changed, _, _, violations = drift.evaluate_drift(
                doc["fingerprint"],
                live_fp,
                unverifiable=frozenset(),
                graphql_source=True,
            )
        self.assertEqual(changed, 0)
        self.assertEqual(violations, [])
        self.assertIn("RESULT: INCOMPLETE", out.getvalue())
        self.assertNotIn("RESULT: PASS", out.getvalue())

    def test_graphql_fallback_tightened_extra_context_fails_closed(self) -> None:
        doc = _make_baseline_doc()
        live_contexts = doc["fingerprint"]["contexts"] + ["Unrecorded context"]
        with tempfile.TemporaryDirectory() as tmp:
            fp_path = self._write_baseline(tmp, doc)

            def rest_403(_r: str, _b: str, _t: str) -> dict[str, Any]:
                raise cpf.ApiError("HTTP 403", status=403)

            code, out, _ = self._run_main(
                ["--fingerprint", fp_path, "--endpoint", "auto"],
                environ={"GITHUB_TOKEN": "tok"},
                payload_fetcher=rest_403,
                graphql_payload_fetcher=lambda _r, _b, _t: _make_graphql_node(
                    live_contexts
                ),
            )
        self.assertEqual(code, 1)
        self.assertIn("ONLY_LIVE (1): Unrecorded context", out)
        self.assertIn("RESULT: FAIL", out)

    def test_degraded_summary_fallback_stays_exit_two(self) -> None:
        doc = _make_baseline_doc()
        contexts = doc["fingerprint"]["contexts"]
        with tempfile.TemporaryDirectory() as tmp:
            fp_path = self._write_baseline(tmp, doc)

            def rest_403(_r: str, _b: str, _t: str) -> dict[str, Any]:
                raise cpf.ApiError("HTTP 403", status=403)

            def gql_fail(_r: str, _b: str, _t: str) -> dict[str, Any]:
                raise cpf.ApiError("GraphQL 403", status=403)

            code, out, _ = self._run_main(
                ["--fingerprint", fp_path, "--endpoint", "auto"],
                environ={"GITHUB_TOKEN": "tok"},
                payload_fetcher=rest_403,
                graphql_payload_fetcher=gql_fail,
                summary_payload_fetcher=lambda _r, _b, _t: _make_summary_payload(
                    contexts
                ),
            )
        self.assertEqual(code, 2)
        self.assertIn("RESULT: INCOMPLETE", out)

    def test_missing_token_for_full_endpoint_is_exit_two(self) -> None:
        doc = _make_baseline_doc()
        with tempfile.TemporaryDirectory() as tmp:
            fp_path = self._write_baseline(tmp, doc)
            code, _, err = self._run_main(
                ["--fingerprint", fp_path, "--endpoint", "full"],
                environ={},
            )
        self.assertEqual(code, 2)
        self.assertIn("INCOMPLETE:", err)

    def test_missing_token_for_auto_endpoint_short_circuits_without_requests(
        self,
    ) -> None:
        doc = _make_baseline_doc()
        calls = {"rest": 0, "graphql": 0, "summary": 0}

        def rest_fetcher(_r: str, _b: str, _t: str) -> dict[str, Any]:
            calls["rest"] += 1
            raise AssertionError("REST fetcher should not be called without token")

        def gql_fetcher(_r: str, _b: str, _t: str) -> dict[str, Any]:
            calls["graphql"] += 1
            raise AssertionError("GraphQL fetcher should not be called without token")

        def summary_fetcher(_r: str, _b: str, _t: str) -> dict[str, Any]:
            calls["summary"] += 1
            raise AssertionError("Summary fetcher should not be called without token")

        with tempfile.TemporaryDirectory() as tmp:
            fp_path = self._write_baseline(tmp, doc)
            code, _, err = self._run_main(
                ["--fingerprint", fp_path, "--endpoint", "auto"],
                environ={},
                payload_fetcher=rest_fetcher,
                graphql_payload_fetcher=gql_fetcher,
                summary_payload_fetcher=summary_fetcher,
            )
        self.assertEqual(code, 2)
        self.assertEqual(calls, {"rest": 0, "graphql": 0, "summary": 0})
        self.assertIn("GITHUB_TOKEN is required for --endpoint auto", err)

    def test_summary_endpoint_observed_drift_returns_exit_one(self) -> None:
        doc = _make_baseline_doc()
        drifted_contexts = doc["fingerprint"]["contexts"][:-1]
        with tempfile.TemporaryDirectory() as tmp:
            fp_path = self._write_baseline(tmp, doc)
            code, out, _ = self._run_main(
                ["--fingerprint", fp_path, "--endpoint", "summary"],
                environ={},
                summary_payload_fetcher=lambda _r, _b, _t: _make_summary_payload(
                    drifted_contexts
                ),
            )
        self.assertEqual(code, 1)
        self.assertIn("ONLY_BASE (1): Test reachability", out)
        self.assertIn("RESULT: FAIL", out)
        self.assertNotIn("RESULT: INCOMPLETE", out)

    def test_degraded_summary_fallback_observed_drift_returns_exit_one(self) -> None:
        doc = _make_baseline_doc()
        drifted_contexts = doc["fingerprint"]["contexts"] + ["Injected summary context"]
        with tempfile.TemporaryDirectory() as tmp:
            fp_path = self._write_baseline(tmp, doc)

            def rest_403(_r: str, _b: str, _t: str) -> dict[str, Any]:
                raise cpf.ApiError("HTTP 403", status=403)

            def gql_fail(_r: str, _b: str, _t: str) -> dict[str, Any]:
                raise cpf.ApiError("GraphQL 403", status=403)

            code, out, _ = self._run_main(
                ["--fingerprint", fp_path, "--endpoint", "auto"],
                environ={"GITHUB_TOKEN": "tok"},
                payload_fetcher=rest_403,
                graphql_payload_fetcher=gql_fail,
                summary_payload_fetcher=lambda _r, _b, _t: _make_summary_payload(
                    drifted_contexts
                ),
            )
        self.assertEqual(code, 1)
        self.assertIn("ONLY_LIVE (1): Injected summary context", out)
        self.assertIn("RESULT: FAIL", out)


if __name__ == "__main__":
    unittest.main()
