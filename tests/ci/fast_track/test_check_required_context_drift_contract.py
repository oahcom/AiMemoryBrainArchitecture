"""Contract and boundary tests for scripts/ci/check_required_context_drift.py (stdlib-only)."""

from __future__ import annotations

from datetime import date, timedelta
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.ci import check_required_context_drift as rcd
from scripts.ci import github_api

SCRIPT_PATH = REPO_ROOT / "scripts" / "ci" / "check_required_context_drift.py"


def _make_snapshot_json(contexts: list[str], *, closed_contexts: list[str] | None = None) -> str:
    inventories: list[dict[str, object]] = []
    if closed_contexts is not None:
        inventories.append(
            {
                "effective_from": "2026-01-01T00:00:00Z",
                "effective_until": "2026-06-01T00:00:00Z",
                "contexts": closed_contexts,
            }
        )
    inventories.append(
        {
            "effective_from": "2026-06-01T00:00:00Z",
            "effective_until": None,
            "contexts": contexts,
        }
    )
    return json.dumps({"schema_version": "1", "inventories": inventories})


def _make_declaration_md(contexts: list[str]) -> str:
    body = "\n".join(contexts)
    return f"# PR Governance\n\n<!-- declared-check-contexts -->\n```text\n{body}\n```\n"


def _make_baseline_yaml(entries: list[dict[str, str]]) -> str:
    if not entries:
        return "[]\n"
    blocks = [
        "\n".join(
            [
                f"- context: {e['context']}",
                f"  violation_type: {e['violation_type']}",
                f"  reason: {e['reason']}",
                f"  work_item_id: {e['work_item_id']}",
                f"  expires_on: {e['expires_on']}",
            ]
        )
        for e in entries
    ]
    return "\n".join(blocks) + "\n"


def _write_repo_fixtures(
    root: Path,
    *,
    snapshot_contexts: list[str],
    declared_contexts: list[str],
    baseline_text: str = "[]\n",
) -> tuple[Path, Path, Path]:
    snap = root / rcd.SNAPSHOT_PATH
    decl = root / rcd.DOC_PATH
    base = root / rcd.BASELINE_PATH
    for p in (snap, decl, base):
        p.parent.mkdir(parents=True, exist_ok=True)
    snap.write_text(_make_snapshot_json(snapshot_contexts), encoding="utf-8")
    decl.write_text(_make_declaration_md(declared_contexts), encoding="utf-8")
    base.write_text(baseline_text, encoding="utf-8")
    return snap, decl, base


class TestPayloadAndGraphQLExtraction(unittest.TestCase):
    def test_contexts_from_payload_flat_and_nested_shapes(self) -> None:
        self.assertEqual(
            rcd._contexts_from_payload(
                {"required_status_checks": {"contexts": ["gate-a", "gate-b"]}},
                "Protection endpoint",
                nested=False,
            ),
            ["gate-a", "gate-b"],
        )
        self.assertEqual(
            rcd._contexts_from_payload(
                {"protection": {"required_status_checks": {"contexts": ["gate-a"]}}},
                "Branch-summary fallback",
                nested=True,
            ),
            ["gate-a"],
        )
        bad_cases = [
            (["not-a-dict"], False, "not a JSON object"),
            ({}, True, "does not contain a protection object"),
            ({"protection": None}, True, "does not contain a protection object"),
            ({"required_status_checks": None}, False, "missing, null, or not an object"),
            ({"required_status_checks": {"contexts": []}}, False, "non-empty list"),
            ({"required_status_checks": {"contexts": "gate-a"}}, False, "non-empty list"),
            ({"required_status_checks": {"contexts": ["gate-a", ""]}}, False, "non-empty strings"),
            ({"required_status_checks": {"contexts": ["gate-a", 123]}}, False, "non-empty strings"),
        ]
        for payload, nested, expected_err in bad_cases:
            with self.subTest(payload=payload, nested=nested):
                with self.assertRaisesRegex(rcd.IncompleteError, expected_err):
                    rcd._contexts_from_payload(payload, "Test endpoint", nested=nested)  # type: ignore[arg-type]

    def test_graphql_required_contexts_validation_and_node_selection(self) -> None:
        with self.assertRaisesRegex(rcd.IncompleteError, "owner/name"):
            rcd._graphql_required_contexts("invalid-repo-slug", lambda *_: {})
        with self.assertRaisesRegex(rcd.IncompleteError, "owner/name"):
            rcd._graphql_required_contexts("owner/", lambda *_: {})

        captured: list[tuple[str, dict]] = []

        def api_post(path: str, payload: dict) -> dict:
            captured.append((path, payload))
            return {
                "data": {
                    "repository": {
                        "branchProtectionRules": {
                            "nodes": [
                                "not-a-dict",
                                {"requiredStatusCheckContexts": []},
                                {"requiredStatusCheckContexts": ["ok", ""]},
                                {"requiredStatusCheckContexts": ["gate-a", "gate-b"]},
                            ]
                        }
                    }
                }
            }

        contexts = rcd._graphql_required_contexts("oahcom/AiMemoryBrainArchitecture", api_post)
        self.assertEqual(contexts, ["gate-a", "gate-b"])
        self.assertEqual(captured[0][0], github_api.GRAPHQL_PATH)
        self.assertEqual(captured[0][1]["variables"], {"owner": "oahcom", "name": "AiMemoryBrainArchitecture"})

        error_payloads = [
            ({"errors": [{"message": "forbidden"}]}, "GraphQL returned errors"),
            ({}, "no data object"),
            ({"data": {}}, "no repository object"),
            ({"data": {"repository": {"branchProtectionRules": {"nodes": []}}}}, "no nodes"),
            (
                {"data": {"repository": {"branchProtectionRules": {"nodes": [{"requiredStatusCheckContexts": []}]}}}},
                "no usable requiredStatusCheckContexts",
            ),
        ]
        for resp, expected_err in error_payloads:
            with self.subTest(expected_err=expected_err):
                with self.assertRaisesRegex(rcd.IncompleteError, expected_err):
                    rcd._graphql_required_contexts("oahcom/repo", lambda *_: resp)


class TestTransportFallbackAndRetry(unittest.TestCase):
    def test_direct_protection_success_skips_fallbacks(self) -> None:
        calls: list[str] = []

        def api_get(path: str) -> dict:
            calls.append(path)
            return {"required_status_checks": {"contexts": ["gate-a"]}}

        def gql_post(*_args) -> dict:
            raise AssertionError("GraphQL fallback must not be called")

        contexts, source = rcd._fetch_required_contexts(
            "oahcom/repo", "main", api_get, gql_post, lambda _: None
        )
        self.assertEqual((contexts, source), (["gate-a"], "protection"))
        self.assertEqual(calls, ["/repos/oahcom/repo/branches/main/protection"])

    def test_non_fallback_http_500_and_generic_error_fail_closed_without_fallback(self) -> None:
        gql_called = False

        def gql_post(*_args) -> dict:
            nonlocal gql_called
            gql_called = True
            return {}

        def raise_500(_path: str) -> dict:
            raise github_api.ApiError("HTTP 500 internal error", status=500)

        with self.assertRaisesRegex(rcd.IncompleteError, "Protection endpoint failed"):
            rcd._fetch_required_contexts("oahcom/repo", "main", raise_500, gql_post, lambda _: None)
        self.assertFalse(gql_called)

        def raise_runtime(_path: str) -> dict:
            raise RuntimeError("boom")

        with self.assertRaisesRegex(rcd.IncompleteError, "Protection endpoint failed: boom"):
            rcd._fetch_required_contexts("oahcom/repo", "main", raise_runtime, gql_post, lambda _: None)
        self.assertFalse(gql_called)

    def test_fallback_chain_protection_to_branch_summary_to_graphql(self) -> None:
        def api_get_summary(path: str) -> dict:
            if path.endswith("/protection"):
                raise github_api.ApiError("Not Found", status=404)
            return {"protection": {"required_status_checks": {"contexts": ["gate-a"]}}}

        self.assertEqual(
            rcd._fetch_required_contexts("oahcom/repo", "main", api_get_summary, lambda *_: {}, lambda _: None),
            (["gate-a"], "branch-summary-fallback"),
        )

        def api_get_bad_summary(path: str) -> dict:
            if path.endswith("/protection"):
                raise github_api.ApiError("Forbidden", status=403)
            return {"protection": {"required_status_checks": None}}

        gql_ok = lambda _p, _b: {
            "data": {"repository": {"branchProtectionRules": {"nodes": [{"requiredStatusCheckContexts": ["gate-gql"]}]}}}
        }
        self.assertEqual(
            rcd._fetch_required_contexts("oahcom/repo", "main", api_get_bad_summary, gql_ok, lambda _: None),
            (["gate-gql"], "graphql-fallback"),
        )

    def test_rate_limit_retries_use_shared_backoff_and_exhaustion_reports_all_failures(self) -> None:
        sleeps: list[float] = []
        attempts = {"n": 0}

        def api_get_flaky(_path: str) -> dict:
            attempts["n"] += 1
            if attempts["n"] <= 3:
                raise github_api.ApiError("HTTP 429 too many requests", status=429)
            return {"required_status_checks": {"contexts": ["gate-retry"]}}

        contexts, source = rcd._fetch_required_contexts(
            "oahcom/repo", "main", api_get_flaky, lambda *_: {}, sleeps.append
        )
        self.assertEqual((contexts, source), (["gate-retry"], "protection"))
        self.assertEqual(sleeps, list(github_api.BACKOFF_SECONDS))

        sleeps_all: list[float] = []

        def api_get_always_429(_path: str) -> dict:
            raise github_api.ApiError("API rate limit exceeded", status=403)

        gql_fail = lambda _p, _b: {"errors": [{"message": "rate limited"}]}
        with self.assertRaisesRegex(
            rcd.IncompleteError,
            "Protection endpoint, branch-summary fallback, and GraphQL fallback all failed",
        ):
            rcd._fetch_required_contexts(
                "oahcom/repo", "main", api_get_always_429, gql_fail, sleeps_all.append
            )
        self.assertEqual(sleeps_all, list(github_api.BACKOFF_SECONDS) * 2)


class TestDriftCalculationAndDebtPolicy(unittest.TestCase):
    def test_duplicate_drift_and_debt_key_contracts(self) -> None:
        self.assertEqual(
            rcd._duplicate_violations(["b", "a", "b", "c", "a", "a"]),
            ["duplicate_in_declaration: a", "duplicate_in_declaration: b"],
        )
        self.assertEqual(rcd._duplicate_violations(["a", "b"]), [])

        offline_v, offline_d = rcd._drift_violations(["gate-a", "gate-b"], ["gate-a", "gate-extra-decl"], None)
        self.assertEqual(offline_v, ["missing_from_declaration: gate-b"])
        self.assertEqual(offline_d, ["declared_only=gate-extra-decl"])

        online_v, online_d = rcd._drift_violations(
            ["gate-a", "gate-stale"], ["gate-a", "gate-doc-only"], ["gate-a", "gate-live-only"]
        )
        self.assertEqual(
            online_v,
            [
                "missing_from_declaration: gate-stale",
                "missing_from_snapshot: gate-live-only",
                "extra_in_snapshot: gate-stale",
            ],
        )
        self.assertEqual(online_d, ["declared_only=gate-doc-only"])

        self.assertEqual(
            rcd._debt_key("missing_from_snapshot: Test reachability"),
            ("Test reachability", "missing_from_snapshot"),
        )
        self.assertIsNone(rcd._debt_key("duplicate_in_declaration: gate-a"))
        self.assertIsNone(rcd._debt_key("unknown_type: gate-a"))
        self.assertIsNone(rcd._debt_key("no-separator"))

    def test_evaluate_debt_expiry_boundary_stale_and_require_clean(self) -> None:
        fixed_today = date(2026, 12, 24)
        yesterday = (fixed_today - timedelta(days=1)).isoformat()
        today_str = fixed_today.isoformat()
        tomorrow = (fixed_today + timedelta(days=1)).isoformat()

        baseline = [
            {"context": "ctx-today", "violation_type": "missing_from_snapshot", "reason": "r1", "work_item_id": "AID-1", "expires_on": today_str},
            {"context": "ctx-future", "violation_type": "extra_in_snapshot", "reason": "r2", "work_item_id": "AID-2", "expires_on": tomorrow},
            {"context": "ctx-expired", "violation_type": "missing_from_declaration", "reason": "r3", "work_item_id": "AID-3", "expires_on": yesterday},
            {"context": "ctx-stale", "violation_type": "missing_from_snapshot", "reason": "r4", "work_item_id": "AID-4", "expires_on": tomorrow},
        ]
        debts = [
            "missing_from_snapshot: ctx-today",
            "extra_in_snapshot: ctx-future",
            "missing_from_declaration: ctx-expired",
            "missing_from_snapshot: ctx-undeclared",
        ]

        with mock.patch.object(rcd, "_utc_today", return_value=fixed_today):
            blocking, accepted = rcd._evaluate_debt(debts, baseline, require_clean=False)
            self.assertEqual(
                accepted,
                [
                    f"BASELINE-DEBT-ACCEPTED extra_in_snapshot: ctx-future expires_on={tomorrow} work_item_id=AID-2",
                    f"BASELINE-DEBT-ACCEPTED missing_from_snapshot: ctx-today expires_on={today_str} work_item_id=AID-1",
                ],
            )
            self.assertEqual(
                blocking,
                [
                    f"EXPIRED_BASELINE_DEBT: missing_from_declaration: ctx-expired expires_on={yesterday}",
                    "UNDECLARED_BASELINE_DEBT: missing_from_snapshot: ctx-undeclared",
                    "STALE_BASELINE_DEBT: missing_from_snapshot: ctx-stale work_item_id=AID-4",
                ],
            )

            blocking_clean, accepted_clean = rcd._evaluate_debt(debts, baseline, require_clean=True)
            self.assertEqual(accepted_clean, [])
            self.assertIn("UNDECLARED_BASELINE_DEBT: extra_in_snapshot: ctx-future", blocking_clean)
            self.assertIn("UNDECLARED_BASELINE_DEBT: missing_from_snapshot: ctx-today", blocking_clean)
            self.assertIn("STALE_BASELINE_DEBT: missing_from_snapshot: ctx-stale work_item_id=AID-4", blocking_clean)


class TestEvaluateContracts(unittest.TestCase):
    def test_diff_base_with_offline_is_incomplete_without_io(self) -> None:
        def forbid_api(_path: str) -> dict:
            raise AssertionError("API must not be called")

        result = rcd.evaluate(
            root="/nonexistent-root-never-read",
            snapshot_path=rcd.SNAPSHOT_PATH,
            declaration_path=rcd.DOC_PATH,
            offline=True,
            diff_base="origin/main",
            api_get=forbid_api,
        )
        self.assertEqual((result["status"], result["mode"], result["source"]), ("INCOMPLETE", "ratchet", "offline"))
        self.assertTrue(any("--diff-base cannot be combined with --offline" in d for d in result["diagnostics"]))

    def test_absolute_mode_clean_and_violation_with_accepted_debt(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            snap, decl, base = _write_repo_fixtures(
                root,
                snapshot_contexts=["gate-a", "gate-b"],
                declared_contexts=["gate-a", "gate-b", "gate-extra"],
            )
            api_get = lambda _p: {"required_status_checks": {"contexts": ["gate-a", "gate-b"]}}
            res = rcd.evaluate(root, snap, decl, baseline_path=base, api_get=api_get)
            self.assertEqual((res["status"], res["mode"], res["source"]), ("PASS", "absolute", "protection"))
            self.assertEqual(res["diagnostics"], ["declared_only=gate-extra"])
            self.assertEqual(res["violations"], [])

            future = (date.today() + timedelta(days=30)).isoformat()
            base.write_text(
                _make_baseline_yaml(
                    [
                        {
                            "context": "gate-c",
                            "violation_type": "missing_from_snapshot",
                            "reason": "'quoted''s reason'",
                            "work_item_id": '"AID-2026-999"',
                            "expires_on": future,
                        }
                    ]
                ),
                encoding="utf-8",
            )
            api_drift = lambda _p: {"required_status_checks": {"contexts": ["gate-a", "gate-b", "gate-c"]}}
            res2 = rcd.evaluate(root, snap, decl, baseline_path=base, api_get=api_drift)
            self.assertEqual(res2["status"], "VIOLATION")
            self.assertEqual(res2["violations"], ["missing_from_snapshot: gate-c"])
            self.assertEqual(len(res2["accepted_debts"]), 1)
            self.assertIn("work_item_id=AID-2026-999", res2["accepted_debts"][0])

    def test_ratchet_mode_shared_observation_debt_new_and_candidate_duplicates(self) -> None:
        future = (date.today() + timedelta(days=30)).isoformat()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _, decl, _ = _write_repo_fixtures(
                root,
                snapshot_contexts=["gate-a"],
                declared_contexts=["gate-a"],
                baseline_text=_make_baseline_yaml(
                    [
                        {
                            "context": "gate-b",
                            "violation_type": "missing_from_snapshot",
                            "reason": "tracked debt",
                            "work_item_id": "AID-100",
                            "expires_on": future,
                        }
                    ]
                ),
            )
            base_files = {
                rcd.SNAPSHOT_PATH: _make_snapshot_json(["gate-a"]),
                rcd.DOC_PATH: _make_declaration_md(["gate-a"]),
            }
            api_calls = {"n": 0}

            def api_get(_path: str) -> dict:
                api_calls["n"] += 1
                return {"required_status_checks": {"contexts": ["gate-a", "gate-b"]}}

            res_pass = rcd.evaluate(
                root, rcd.SNAPSHOT_PATH, rcd.DOC_PATH, diff_base="origin/main",
                read_ref_file=lambda _ref, rel: base_files[rel],
                baseline_path=rcd.BASELINE_PATH, api_get=api_get,
            )
            self.assertEqual(res_pass["status"], "PASS")
            self.assertEqual(api_calls["n"], 1)
            self.assertEqual(res_pass["baseline_violations"], ["missing_from_snapshot: gate-b"])
            self.assertEqual(res_pass["debt_violations"], ["missing_from_snapshot: gate-b"])
            self.assertEqual(res_pass["new_violations"], [])
            self.assertEqual(len(res_pass["accepted_debts"]), 1)

            decl.write_text(_make_declaration_md(["gate-a", "gate-a"]), encoding="utf-8")
            base_files[rcd.DOC_PATH] = _make_declaration_md(["gate-a", "gate-a"])
            res_dup = rcd.evaluate(
                root, rcd.SNAPSHOT_PATH, rcd.DOC_PATH, diff_base="origin/main",
                read_ref_file=lambda _ref, rel: base_files[rel],
                baseline_path=rcd.BASELINE_PATH, api_get=api_get,
            )
            self.assertEqual(res_dup["status"], "VIOLATION")
            self.assertEqual(res_dup["violations"], ["duplicate_in_declaration: gate-a"])
            self.assertNotIn("duplicate_in_declaration: gate-a", res_dup["debt_violations"])

    def test_ratchet_mode_fail_closed_on_base_errors_and_outside_root(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as other_tmp:
            root = Path(tmp)
            _write_repo_fixtures(root, snapshot_contexts=["gate-a"], declared_contexts=["gate-a"])
            outside_snap = Path(other_tmp) / "snap.json"
            outside_snap.write_text(_make_snapshot_json(["gate-a"]), encoding="utf-8")
            api_ok = lambda _p: {"required_status_checks": {"contexts": ["gate-a"]}}

            res_outside = rcd.evaluate(
                root, outside_snap, rcd.DOC_PATH, diff_base="origin/main",
                read_ref_file=lambda _r, _p: "", api_get=api_ok,
            )
            self.assertEqual(res_outside["status"], "INCOMPLETE")
            self.assertTrue(any("outside repository root" in d for d in res_outside["diagnostics"]))

            res_bad_base = rcd.evaluate(
                root, rcd.SNAPSHOT_PATH, rcd.DOC_PATH, diff_base="origin/main",
                read_ref_file=lambda _r, rel: "{bad" if rel == rcd.SNAPSHOT_PATH else _make_declaration_md(["gate-a"]),
                api_get=api_ok,
            )
            self.assertEqual(res_bad_base["status"], "INCOMPLETE")
            self.assertTrue(any("Base snapshot is invalid" in d for d in res_bad_base["diagnostics"]))

            def missing_decl(_ref: str, rel: str) -> str:
                if rel == rcd.DOC_PATH:
                    raise rcd.IncompleteError("path not in tree")
                return _make_snapshot_json(["gate-a"])

            res_no_decl = rcd.evaluate(
                root, rcd.SNAPSHOT_PATH, rcd.DOC_PATH, diff_base="origin/main",
                read_ref_file=missing_decl, api_get=api_ok,
            )
            self.assertEqual(res_no_decl["status"], "INCOMPLETE")
            self.assertTrue(any("Base declaration is unavailable" in d for d in res_no_decl["diagnostics"]))

    def test_baseline_parser_rejects_malformed_yaml_constructs(self) -> None:
        bad_baselines = [
            ("\ufeff[]\n", "UTF-8 BOM"),
            ("# comment only\n   \n", "empty"),
            ("- context: a\n  violation_type: missing_from_snapshot\n", "missing fields"),
            (
                "- context: a\n  context: b\n  violation_type: missing_from_snapshot\n"
                "  reason: r\n  work_item_id: W\n  expires_on: 2027-01-01\n",
                "duplicate field",
            ),
            (
                "- context: a\n  violation_type: missing_from_snapshot\n"
                "  reason: r\n  work_item_id: W\n  expires_on: 2027-01-01\n  extra_k: v\n",
                "unknown field",
            ),
            (
                "- context: a\n  violation_type: missing_from_snapshot\n"
                "  reason: r\n  work_item_id: W\n  expires_on: 2026-02-30\n",
                "not a valid date",
            ),
            (
                "- context: a\n  violation_type: missing_from_snapshot\n"
                "  reason: [not, scalar]\n  work_item_id: W\n  expires_on: 2027-01-01\n",
                "unsupported YAML scalar",
            ),
            (
                "- context: a\n  violation_type: missing_from_snapshot\n"
                "  reason: null\n  work_item_id: W\n  expires_on: 2027-01-01\n",
                "must be a string scalar",
            ),
            (
                "- context: a\n  violation_type: missing_from_snapshot\n"
                "  reason: r1\n  work_item_id: W1\n  expires_on: 2027-01-01\n"
                "- context: a\n  violation_type: missing_from_snapshot\n"
                "  reason: r2\n  work_item_id: W2\n  expires_on: 2027-01-02\n",
                "duplicate",
            ),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _, _, base = _write_repo_fixtures(root, snapshot_contexts=["gate-a"], declared_contexts=["gate-a"])
            for content, expected_err in bad_baselines:
                with self.subTest(expected_err=expected_err):
                    base.write_text(content, encoding="utf-8")
                    res = rcd.evaluate(root, rcd.SNAPSHOT_PATH, rcd.DOC_PATH, offline=True)
                    self.assertEqual(res["status"], "INCOMPLETE")
                    self.assertTrue(any(expected_err in d for d in res["diagnostics"]), res["diagnostics"])


class TestPrintResultAnnotations(unittest.TestCase):
    def test_print_result_ratchet_deduplicates_new_and_annotates_blocking(self) -> None:
        buf = io.StringIO()
        rcd.print_result(
            {
                "status": "VIOLATION",
                "mode": "ratchet",
                "source": "protection",
                "diagnostics": ["declared_only=opt-gate"],
                "baseline_violations": ["missing_from_snapshot: old-gate"],
                "accepted_debts": [
                    "BASELINE-DEBT-ACCEPTED missing_from_snapshot: old-gate expires_on=2027-01-01 work_item_id=AID-1"
                ],
                "new_violations": ["extra_in_snapshot: bad-gate"],
                "violations": ["duplicate_in_declaration: dup-gate", "extra_in_snapshot: bad-gate"],
            },
            stream=buf,
        )
        lines = buf.getvalue().splitlines()
        self.assertIn("mode=ratchet", lines)
        self.assertIn("source=protection", lines)
        self.assertIn("BASELINE missing_from_snapshot: old-gate", lines)
        self.assertNotIn("::error::BASELINE missing_from_snapshot: old-gate", lines)
        self.assertEqual(lines.count("NEW extra_in_snapshot: bad-gate"), 1)
        self.assertEqual(lines.count("::error::NEW extra_in_snapshot: bad-gate"), 1)
        self.assertNotIn("extra_in_snapshot: bad-gate", lines)
        self.assertNotIn("::error::extra_in_snapshot: bad-gate", lines)
        self.assertIn("duplicate_in_declaration: dup-gate", lines)
        self.assertIn("::error::duplicate_in_declaration: dup-gate", lines)
        self.assertEqual(lines[-1], "REQUIRED CONTEXT DRIFT: VIOLATION")


class TestCliSubprocessContract(unittest.TestCase):
    def _run_cli(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "-S", str(SCRIPT_PATH), *args],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )

    def test_cli_offline_pass_violation_and_incomplete_exit_codes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _, decl, base = _write_repo_fixtures(
                root, snapshot_contexts=["gate-a", "gate-b"], declared_contexts=["gate-a", "gate-b"]
            )

            p_pass = self._run_cli("--root", str(root), "--offline")
            self.assertEqual(p_pass.returncode, 0, p_pass.stderr)
            self.assertIn("mode=absolute", p_pass.stderr)
            self.assertIn("source=offline", p_pass.stderr)
            self.assertIn("REQUIRED CONTEXT DRIFT: PASS", p_pass.stderr)

            p_combo = self._run_cli("--root", str(root), "--offline", "--diff-base", "HEAD")
            self.assertEqual(p_combo.returncode, 2, p_combo.stderr)
            self.assertIn("REQUIRED CONTEXT DRIFT: INCOMPLETE", p_combo.stderr)

            decl.write_text(_make_declaration_md(["gate-a"]), encoding="utf-8")
            p_viol = self._run_cli("--root", str(root), "--offline", "--require-clean")
            self.assertEqual(p_viol.returncode, 1, p_viol.stderr)
            self.assertIn("::error::missing_from_declaration: gate-b", p_viol.stderr)
            self.assertIn("::error::UNDECLARED_BASELINE_DEBT: missing_from_declaration: gate-b", p_viol.stderr)
            self.assertIn("REQUIRED CONTEXT DRIFT: VIOLATION", p_viol.stderr)

            base.unlink()
            p_nobase = self._run_cli("--root", str(root), "--offline")
            self.assertEqual(p_nobase.returncode, 2, p_nobase.stderr)
            self.assertIn("Baseline file does not exist", p_nobase.stderr)
            self.assertIn("REQUIRED CONTEXT DRIFT: INCOMPLETE", p_nobase.stderr)


if __name__ == "__main__":
    unittest.main()
