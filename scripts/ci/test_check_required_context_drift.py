#!/usr/bin/env python3
"""Offline regression tests for required-context drift detection."""
from __future__ import annotations

import io
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from check_required_context_drift import (
    ApiError,
    evaluate,
    print_result,
)


class RequiredContextDriftTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.root = Path(self.temp_dir.name)
        self.snapshot_path = Path("snapshot.json")
        self.declaration_path = Path("governance.md")
        self.baseline_path = Path("baseline.yaml")
        self.write_baseline([])

    def write_snapshot(self, contexts, path=None):
        path = path or self.snapshot_path
        payload = {
            "schema_version": "1",
            "inventories": [
                {
                    "effective_from": "2026-11-28T00:00:00Z",
                    "effective_until": None,
                    "contexts": contexts,
                }
            ],
        }
        destination = self.root / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(
            json.dumps(payload),
            encoding="utf-8",
        )

    def snapshot_text(self, contexts):
        return json.dumps({
            "schema_version": "1",
            "inventories": [
                {
                    "effective_from": "2026-11-28T00:00:00Z",
                    "effective_until": None,
                    "contexts": contexts,
                }
            ],
        })

    def declaration_text(self, contexts):
        return (
            "<!-- declared-check-contexts: test fixture -->\n"
            "```text\n"
            + "\n".join(contexts)
            + "\n```\n"
        )

    def write_declaration(self, contexts, path=None):
        path = path or self.declaration_path
        destination = self.root / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(
            self.declaration_text(contexts),
            encoding="utf-8",
        )

    def write_missing_marker(self):
        (self.root / self.declaration_path).write_text(
            "# Governance document\nNo declaration block here.\n",
            encoding="utf-8",
        )

    @staticmethod
    def payload(contexts):
        return {
            "protection": {
                "required_status_checks": {
                    "contexts": contexts,
                }
            }
        }

    @staticmethod
    def protection_payload(contexts):
        return {
            "required_status_checks": {
                "strict": True,
                "contexts": contexts,
                "checks": [],
            },
            "enforce_admins": {
                "enabled": True,
            },
        }

    @staticmethod
    def unavailable_graphql(path, payload):
        raise ApiError("HTTP 404 GraphQL unavailable", status=404)

    def run_evaluation(
        self,
        api_get=None,
        offline=False,
        diff_base=None,
        read_ref_file=None,
        require_clean=False,
        graphql_post=None,
        sleep=None,
    ):
        result = evaluate(
            root=self.root,
            snapshot_path=self.snapshot_path,
            declaration_path=self.declaration_path,
            offline=offline,
            api_get=api_get,
            diff_base=diff_base,
            read_ref_file=read_ref_file,
            baseline_path=self.baseline_path,
            require_clean=require_clean,
            graphql_post=graphql_post or self.unavailable_graphql,
            sleep=sleep or (lambda _seconds: None),
        )
        output = io.StringIO()
        print_result(result, output)

        exit_code = {
            "PASS": 0,
            "VIOLATION": 1,
            "INCOMPLETE": 2,
        }[result["status"]]

        return exit_code, output.getvalue(), result

    def base_reader(self, snapshot, declaration):
        files = {
            "snapshot.json": self.snapshot_text(snapshot),
            "governance.md": self.declaration_text(declaration),
        }
        calls = []

        def read_ref_file(ref, path):
            calls.append((ref, path))
            if path not in files:
                raise FileNotFoundError(path)
            return files[path]

        return read_ref_file, calls

    def ratchet(
        self,
        base_snapshot,
        base_declaration,
        candidate_snapshot,
        candidate_declaration,
        required,
        api_get=None,
    ):
        self.write_snapshot(candidate_snapshot)
        self.write_declaration(candidate_declaration)
        reader, read_calls = self.base_reader(
            base_snapshot,
            base_declaration,
        )
        api_calls = []

        if api_get is None:
            def api_get(path):
                api_calls.append(path)
                return self.payload(required)
        else:
            original_api_get = api_get

            def counted_api_get(path):
                api_calls.append(path)
                return original_api_get(path)

            api_get = counted_api_get

        code, output, result = self.run_evaluation(
            api_get=api_get,
            diff_base="origin/main",
            read_ref_file=reader,
        )

        self.assertEqual(
            len(read_calls),
            2,
            "Both base files must be read exactly once",
        )
        self.assertEqual(
            len(api_calls),
            1,
            "The platform protection observation must be fetched exactly once",
        )

        return code, output, result

    def write_baseline(self, entries):
        destination = self.root / self.baseline_path
        destination.parent.mkdir(parents=True, exist_ok=True)

        if not entries:
            destination.write_text("[]\n", encoding="utf-8")
            return

        lines = []
        for entry in entries:
            lines.append("- context: " + json.dumps(entry["context"]))
            lines.append(
                "  violation_type: "
                + json.dumps(entry["violation_type"])
            )
            lines.append("  reason: " + json.dumps(entry["reason"]))
            lines.append(
                "  work_item_id: " + json.dumps(entry["work_item_id"])
            )
            lines.append("  expires_on: " + json.dumps(entry["expires_on"]))

        destination.write_text(
            "\n".join(lines) + "\n",
            encoding="utf-8",
        )

    @staticmethod
    def baseline_entry(
        context="Context B",
        violation_type="missing_from_snapshot",
        reason="Tracked debt for regression testing",
        work_item_id="AID-2026-477",
        expires_on=None,
    ):
        if expires_on is None:
            expires_on = (
                datetime.now(timezone.utc).date()
                + timedelta(days=7)
            ).isoformat()

        return {
            "context": context,
            "violation_type": violation_type,
            "reason": reason,
            "work_item_id": work_item_id,
            "expires_on": expires_on,
        }

    # Original twelve regression cases.

    def test_branch_summary_is_the_first_source(self):
        contexts = ["Context A", "Context B"]
        self.write_snapshot(contexts)
        self.write_declaration(contexts)

        def api_get(path):
            self.assertEqual(
                path,
                "/repos/oahcom/AiMemoryBrainArchitecture/branches/main",
            )
            return self.payload(contexts)

        code, output, _ = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 0)
        self.assertIn("source=branch-summary", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: PASS", output)

    def test_protection_top_level_payload_shape(self):
        contexts = ["Context A", "Context B"]
        self.write_snapshot(contexts)
        self.write_declaration(contexts)

        def api_get(path):
            if path.endswith("/protection"):
                return self.protection_payload(contexts)
            raise ApiError("HTTP 403 Forbidden", status=403)

        code, output, _ = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 0)
        self.assertIn("source=protection-fallback", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: PASS", output)

    def test_protection_null_required_status_checks_returns_incomplete(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        def api_get(path):
            if path.endswith("/protection"):
                return {"required_status_checks": None}
            return {
                "protection": {
                    "required_status_checks": None,
                }
            }

        code, output, _ = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 2)
        self.assertIn("required_status_checks is missing, null", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: INCOMPLETE", output)

    def test_missing_context_from_snapshot(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A", "Context B"])

        def api_get(path):
            return self.payload(["Context A", "Context B"])

        code, output, _ = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 1)
        self.assertIn("missing_from_snapshot: Context B", output)
        self.assertIn(
            "::error::missing_from_snapshot: Context B",
            output,
        )
        self.assertIn("REQUIRED CONTEXT DRIFT: VIOLATION", output)

    def test_declared_only_context_is_allowed(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A", "Protection fingerprint"])

        def api_get(path):
            return self.payload(["Context A"])

        code, output, _ = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 0)
        self.assertIn("declared_only=Protection fingerprint", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: PASS", output)

    def test_bidirectional_snapshot_difference(self):
        self.write_snapshot(["Context A", "Context C"])
        self.write_declaration(["Context A", "Context B", "Context C"])

        def api_get(path):
            return self.payload(["Context A", "Context B"])

        code, output, _ = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 1)
        self.assertIn("missing_from_snapshot: Context B", output)
        self.assertIn("extra_in_snapshot: Context C", output)
        self.assertIn(
            "::error::missing_from_snapshot: Context B",
            output,
        )
        self.assertIn(
            "::error::extra_in_snapshot: Context C",
            output,
        )
        self.assertIn("REQUIRED CONTEXT DRIFT: VIOLATION", output)

    def test_http_401_returns_incomplete(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        def api_get(path):
            raise ApiError("HTTP 401 Unauthorized", status=401)

        code, output, result = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 2)
        self.assertEqual(result["status"], "INCOMPLETE")
        self.assertIn("branch-summary", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: INCOMPLETE", output)
        self.assertNotIn("REQUIRED CONTEXT DRIFT: PASS", output)
        self.assertNotIn("REQUIRED CONTEXT DRIFT: VIOLATION", output)

    def test_http_403_rate_limit_returns_incomplete(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        def api_get(path):
            raise ApiError(
                "HTTP 403: API rate limit exceeded",
                status=403,
            )

        code, output, result = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 2)
        self.assertEqual(result["status"], "INCOMPLETE")
        self.assertIn("branch-summary", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: INCOMPLETE", output)
        self.assertNotIn("REQUIRED CONTEXT DRIFT: PASS", output)
        self.assertNotIn("REQUIRED CONTEXT DRIFT: VIOLATION", output)

    def test_403_rate_limit_retries_then_passes(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])
        attempts = []
        delays = []

        def api_get(path):
            attempts.append(path)
            if len(attempts) <= 2:
                raise ApiError(
                    "HTTP 403: API rate limit exceeded for installation",
                    status=403,
                )
            return self.payload(["Context A"])

        code, output, result = self.run_evaluation(
            api_get=api_get,
            sleep=delays.append,
        )

        self.assertEqual(code, 0)
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(len(attempts), 3)
        self.assertTrue(
            all(
                path.endswith("/branches/main")
                for path in attempts
            )
        )
        self.assertEqual(delays, [1.0, 4.0])
        self.assertIn("source=branch-summary", output)

    def test_429_retries_then_passes(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])
        attempts = []
        delays = []

        def api_get(path):
            attempts.append(path)
            if len(attempts) <= 2:
                raise ApiError("HTTP 429 Too Many Requests", status=429)
            return self.payload(["Context A"])

        code, output, result = self.run_evaluation(
            api_get=api_get,
            sleep=delays.append,
        )

        self.assertEqual(code, 0)
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(len(attempts), 3)
        self.assertTrue(
            all(
                path.endswith("/branches/main")
                for path in attempts
            )
        )
        self.assertEqual(delays, [1.0, 4.0])
        self.assertIn("source=branch-summary", output)

    def test_403_rate_limit_exhausted_and_graphql_failure_is_incomplete(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])
        attempts = []
        graphql_calls = []

        def api_get(path):
            attempts.append(path)
            raise ApiError(
                "HTTP 403: API rate limit exceeded for installation",
                status=403,
            )

        def graphql_post(path, payload):
            graphql_calls.append(path)
            raise ApiError("HTTP 403: API rate limit exceeded", status=403)

        code, output, result = self.run_evaluation(
            api_get=api_get,
            graphql_post=graphql_post,
        )

        self.assertEqual(code, 2)
        self.assertEqual(result["status"], "INCOMPLETE")
        self.assertEqual(len(graphql_calls), 1)
        self.assertEqual(
            len(
                [
                    p
                    for p in attempts
                    if p.endswith("/branches/main")
                ]
            ),
            4,
        )
        self.assertEqual(
            len([p for p in attempts if p.endswith("/protection")]),
            4,
        )
        self.assertIn(
            "Branch-summary endpoint, protection fallback, and "
            "GraphQL fallback all failed",
            output,
        )
        self.assertIn("REQUIRED CONTEXT DRIFT: INCOMPLETE", output)

    def test_rest_failures_fall_back_to_graphql(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])
        graphql_paths = []

        def api_get(path):
            raise ApiError("HTTP 404 Not Found", status=404)

        def graphql_post(path, payload):
            graphql_paths.append(path)
            return {
                "data": {
                    "repository": {
                        "branchProtectionRules": {
                            "nodes": [
                                {
                                    "requiresStrictStatusChecks": True,
                                    "requiredStatusCheckContexts": [
                                        "Context A"
                                    ],
                                }
                            ]
                        }
                    }
                }
            }

        code, output, result = self.run_evaluation(
            api_get=api_get,
            graphql_post=graphql_post,
        )

        self.assertEqual(code, 0)
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["source"], "graphql-fallback")
        self.assertEqual(graphql_paths, ["/graphql"])
        self.assertIn("source=graphql-fallback", output)

    def test_invalid_json_response_returns_incomplete(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        def api_get(path):
            raise json.JSONDecodeError(
                "Expecting value",
                "invalid response",
                0,
            )

        code, output, _ = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 2)
        self.assertIn("REQUIRED CONTEXT DRIFT: INCOMPLETE", output)

    def test_offline_missing_declaration_context_does_not_call_api(self):
        self.write_snapshot(["Context A", "Context B"])
        self.write_declaration(["Context A"])

        def forbidden_api_get(path):
            raise AssertionError(
                "Offline evaluation must not call the GitHub API"
            )

        code, output, _ = self.run_evaluation(
            api_get=forbidden_api_get,
            offline=True,
        )

        self.assertEqual(code, 1)
        self.assertIn("source=offline", output)
        self.assertIn("missing_from_declaration: Context B", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: VIOLATION", output)

    def test_offline_subset_does_not_run_platform_drift_checks(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A", "Protection fingerprint"])

        api_calls = []

        def forbidden_api_get(path):
            api_calls.append(path)
            raise AssertionError(
                "Offline evaluation must not call the GitHub API"
            )

        code, output, result = self.run_evaluation(
            api_get=forbidden_api_get,
            offline=True,
        )

        self.assertEqual(code, 0)
        self.assertEqual(api_calls, [])
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["violations"], [])
        self.assertIn("mode=absolute", output)
        self.assertIn("source=offline", output)
        self.assertIn("declared_only=Protection fingerprint", output)
        self.assertNotIn("missing_from_snapshot:", output)
        self.assertNotIn("extra_in_snapshot:", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: PASS", output)

    def test_snapshot_contexts_string_returns_incomplete(self):
        payload = {
            "schema_version": "1",
            "inventories": [
                {
                    "effective_from": "2026-11-28T00:00:00Z",
                    "effective_until": None,
                    "contexts": "Context A",
                }
            ],
        }
        (self.root / self.snapshot_path).write_text(
            json.dumps(payload),
            encoding="utf-8",
        )
        self.write_declaration(["Context A"])

        code, output, _ = self.run_evaluation(offline=True)

        self.assertEqual(code, 2)
        self.assertIn(
            "Effective snapshot inventory contexts must be a",
            output,
        )
        self.assertIn("REQUIRED CONTEXT DRIFT: INCOMPLETE", output)

    def test_missing_declaration_marker_returns_incomplete(self):
        self.write_snapshot(["Context A"])
        self.write_missing_marker()

        code, output, _ = self.run_evaluation(offline=True)

        self.assertEqual(code, 2)
        self.assertIn("Declaration marker", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: INCOMPLETE", output)

    # Ratchet regression cases.

    def test_same_violation_on_both_sides_passes(self):
        self.write_baseline([self.baseline_entry()])

        code, output, result = self.ratchet(
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A", "Context B"],
        )

        self.assertEqual(code, 0)
        self.assertIn(
            "BASELINE missing_from_snapshot: Context B",
            output,
        )
        self.assertNotIn("NEW ", output)
        self.assertEqual(result["status"], "PASS")
        self.assertIn(
            "BASELINE-DEBT-ACCEPTED missing_from_snapshot: Context B",
            output,
        )
        self.assertIn("work_item_id=AID-2026-477", output)

    def test_repaired_base_violation_passes(self):
        code, output, result = self.ratchet(
            ["Context A"],
            ["Context A"],
            ["Context A", "Context B"],
            ["Context A", "Context B"],
            ["Context A", "Context B"],
        )

        self.assertEqual(code, 0)
        self.assertIn("mode=ratchet", output)
        self.assertIn(
            "BASELINE missing_from_snapshot: Context B",
            output,
        )
        self.assertNotIn("NEW ", output)
        self.assertEqual(
            result["baseline_violations"],
            ["missing_from_snapshot: Context B"],
        )
        self.assertEqual(result["new_violations"], [])
        self.assertEqual(result["status"], "PASS")
        self.assertIn("REQUIRED CONTEXT DRIFT: PASS", output)

    def test_new_candidate_violation_produces_exactly_one_new_line(self):
        code, output, result = self.ratchet(
            ["Context A", "Context B"],
            ["Context A", "Context B"],
            ["Context A"],
            ["Context A"],
            ["Context A", "Context B"],
        )

        self.assertEqual(code, 1)
        new_lines = [
            line for line in output.splitlines()
            if line.startswith("NEW ")
        ]
        self.assertEqual(
            new_lines,
            ["NEW missing_from_snapshot: Context B"],
        )
        self.assertIn(
            "::error::NEW missing_from_snapshot: Context B",
            output,
        )
        self.assertEqual(
            result["baseline_violations"],
            [],
        )
        self.assertEqual(
            result["new_violations"],
            ["missing_from_snapshot: Context B"],
        )
        self.assertEqual(result["status"], "VIOLATION")
        self.assertIn("REQUIRED CONTEXT DRIFT: VIOLATION", output)

        # The public blocking collection must retain the new violation.
        self.assertIn(
            "missing_from_snapshot: Context B",
            result["violations"],
        )
        self.assertEqual(
            sum(
                line.startswith("NEW ")
                for line in output.splitlines()
            ),
            1,
        )

    def test_different_base_and_candidate_violations(self):
        code, output, result = self.ratchet(
            ["Context A", "Old"],
            ["Context A", "Old"],
            ["Context A", "New"],
            ["Context A", "New"],
            ["Context A"],
        )

        self.assertEqual(code, 1)
        self.assertIn("BASELINE extra_in_snapshot: Old", output)
        self.assertIn("NEW extra_in_snapshot: New", output)
        self.assertNotIn("NEW extra_in_snapshot: Old", output)
        self.assertNotIn("BASELINE extra_in_snapshot: New", output)
        self.assertEqual(
            result["new_violations"],
            ["extra_in_snapshot: New"],
        )

    def test_unresolved_base_ref_returns_incomplete(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        def missing_ref(ref, path):
            raise FileNotFoundError(
                f"unknown ref or path: {ref}:{path}"
            )

        api_calls = []

        def api_get(path):
            api_calls.append(path)
            return self.payload(["Context A"])

        code, output, result = self.run_evaluation(
            api_get=api_get,
            diff_base="does-not-exist",
            read_ref_file=missing_ref,
        )

        self.assertEqual(code, 2)
        self.assertIn("Base snapshot is unavailable", output)
        self.assertEqual(api_calls, [])
        self.assertEqual(result["status"], "INCOMPLETE")

    def test_missing_base_snapshot_returns_incomplete(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        def reader(ref, path):
            if path == "snapshot.json":
                raise FileNotFoundError(path)
            return self.declaration_text(["Context A"])

        code, output, result = self.run_evaluation(
            api_get=lambda path: self.payload(["Context A"]),
            diff_base="origin/main",
            read_ref_file=reader,
        )

        self.assertEqual(code, 2)
        self.assertIn("Base snapshot is unavailable", output)
        self.assertEqual(result["status"], "INCOMPLETE")

    def test_missing_base_declaration_returns_incomplete(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        def reader(ref, path):
            if path == "governance.md":
                raise FileNotFoundError(path)
            return self.snapshot_text(["Context A"])

        code, output, result = self.run_evaluation(
            api_get=lambda path: self.payload(["Context A"]),
            diff_base="origin/main",
            read_ref_file=reader,
        )

        self.assertEqual(code, 2)
        self.assertIn("Base declaration is unavailable", output)
        self.assertEqual(result["status"], "INCOMPLETE")

    def test_ratchet_http_401_returns_incomplete(self):
        reader, _ = self.base_reader(
            ["Context A"],
            ["Context A"],
        )
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        def api_get(path):
            if path.endswith("/protection"):
                raise ApiError("HTTP 401 Unauthorized", status=401)
            return {
                "protection": {
                    "required_status_checks": None,
                }
            }

        code, output, result = self.run_evaluation(
            api_get=api_get,
            diff_base="origin/main",
            read_ref_file=reader,
        )

        self.assertEqual(code, 2)
        self.assertEqual(result["status"], "INCOMPLETE")
        self.assertIn(
            "Branch-summary endpoint required_status_checks "
            "is missing, null, or not an object",
            output,
        )
        self.assertIn("REQUIRED CONTEXT DRIFT: INCOMPLETE", output)
        self.assertNotIn("REQUIRED CONTEXT DRIFT: PASS", output)
        self.assertNotIn("REQUIRED CONTEXT DRIFT: VIOLATION", output)

    def test_ratchet_http_403_returns_incomplete(self):
        reader, _ = self.base_reader(
            ["Context A"],
            ["Context A"],
        )
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        def api_get(path):
            if path.endswith("/protection"):
                raise ApiError(
                    "HTTP 403 API rate limit exceeded",
                    status=403,
                )
            return {
                "protection": {
                    "required_status_checks": None,
                }
            }

        code, output, result = self.run_evaluation(
            api_get=api_get,
            diff_base="origin/main",
            read_ref_file=reader,
        )

        self.assertEqual(code, 2)
        self.assertEqual(result["status"], "INCOMPLETE")
        self.assertIn(
            "Branch-summary endpoint required_status_checks "
            "is missing, null, or not an object",
            output,
        )
        self.assertIn("REQUIRED CONTEXT DRIFT: INCOMPLETE", output)
        self.assertNotIn("REQUIRED CONTEXT DRIFT: PASS", output)
        self.assertNotIn("REQUIRED CONTEXT DRIFT: VIOLATION", output)

    def test_ratchet_non_json_response_returns_incomplete(self):
        reader, _ = self.base_reader(
            ["Context A"],
            ["Context A"],
        )
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        def api_get(path):
            raise json.JSONDecodeError(
                "Expecting value",
                "not-json",
                0,
            )

        code, output, _ = self.run_evaluation(
            api_get=api_get,
            diff_base="origin/main",
            read_ref_file=reader,
        )

        self.assertEqual(code, 2)
        self.assertIn("INCOMPLETE", output)

    def test_absolute_mode_is_reported(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        code, output, _ = self.run_evaluation(
            api_get=lambda path: self.payload(["Context A"]),
        )

        self.assertEqual(code, 0)
        self.assertIn("mode=absolute", output)
        self.assertLess(
            output.index("mode=absolute"),
            output.index("source=branch-summary"),
        )

    def test_ratchet_mode_is_reported(self):
        code, output, _ = self.ratchet(
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A"],
        )

        self.assertEqual(code, 0)
        self.assertIn("mode=ratchet", output)
        self.assertLess(
            output.index("mode=ratchet"),
            output.index("source=branch-summary"),
        )

    def test_ratchet_offline_combination_is_incomplete(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        api_calls = []

        def api_get(path):
            api_calls.append(path)
            return self.payload(["Context A"])

        code, output, result = self.run_evaluation(
            api_get=api_get,
            offline=True,
            diff_base="origin/main",
            read_ref_file=lambda ref, path: "",
        )

        self.assertEqual(code, 2)
        self.assertIn("--diff-base cannot be combined with --offline", output)
        self.assertEqual(api_calls, [])
        self.assertEqual(result["mode"], "ratchet")

    def test_candidate_duplicate_remains_violation_in_ratchet(self):
        code, output, result = self.ratchet(
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A", "Context A"],
            ["Context A"],
        )

        self.assertEqual(code, 1)
        self.assertIn(
            "duplicate_in_declaration: Context A",
            output,
        )
        self.assertNotIn(
            "NEW duplicate_in_declaration: Context A",
            output,
        )
        self.assertEqual(
            result["new_violations"],
            [],
        )

    def test_absolute_mode_duplicate_remains_violation(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A", "Context A"])

        code, output, _ = self.run_evaluation(
            api_get=lambda path: self.payload(["Context A"]),
        )

        self.assertEqual(code, 1)
        self.assertIn(
            "duplicate_in_declaration: Context A",
            output,
        )

    def test_ratchet_base_files_are_read_once_and_api_once(self):
        code, output, _ = self.ratchet(
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A"],
        )

        self.assertEqual(code, 0)
        self.assertIn("REQUIRED CONTEXT DRIFT: PASS", output)

    # Baseline debt regression cases.

    def test_ratchet_debt_without_baseline_entry_is_violation(self):
        self.write_baseline([])

        code, output, result = self.ratchet(
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A", "Context B"],
        )

        self.assertEqual(code, 1)
        self.assertEqual(result["status"], "VIOLATION")
        self.assertIn(
            "UNDECLARED_BASELINE_DEBT: missing_from_snapshot: Context B",
            output,
        )
        self.assertIn(
            "::error::UNDECLARED_BASELINE_DEBT: "
            "missing_from_snapshot: Context B",
            output,
        )
        self.assertEqual(
            result["debt_violations"],
            ["missing_from_snapshot: Context B"],
        )

    def test_unexpired_baseline_entry_accepts_matching_debt(self):
        entry = self.baseline_entry()
        self.write_baseline([entry])

        code, output, result = self.ratchet(
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A", "Context B"],
        )

        self.assertEqual(code, 0)
        self.assertEqual(result["status"], "PASS")
        self.assertIn(
            "BASELINE-DEBT-ACCEPTED missing_from_snapshot: Context B "
            f"expires_on={entry['expires_on']} "
            "work_item_id=AID-2026-477",
            output,
        )
        self.assertEqual(result["violations"], [])
        self.assertEqual(len(result["accepted_debts"]), 1)

    def test_expired_baseline_entry_is_violation(self):
        yesterday = (
            datetime.now(timezone.utc).date() - timedelta(days=1)
        ).isoformat()
        self.write_baseline([
            self.baseline_entry(expires_on=yesterday)
        ])

        code, output, result = self.ratchet(
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A", "Context B"],
        )

        self.assertEqual(code, 1)
        self.assertEqual(result["status"], "VIOLATION")
        self.assertIn(
            "EXPIRED_BASELINE_DEBT: missing_from_snapshot: Context B",
            output,
        )
        self.assertIn(
            f"expires_on={yesterday}",
            output,
        )

    def test_stale_baseline_entry_is_violation(self):
        entry = self.baseline_entry(
            context="Context Z",
            work_item_id="AID-2026-477",
        )
        self.write_baseline([entry])

        code, output, result = self.ratchet(
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A"],
        )

        self.assertEqual(code, 1)
        self.assertEqual(result["status"], "VIOLATION")
        self.assertIn(
            "STALE_BASELINE_DEBT: missing_from_snapshot: Context Z "
            "work_item_id=AID-2026-477",
            output,
        )
        self.assertIn(
            "::error::STALE_BASELINE_DEBT: missing_from_snapshot: "
            "Context Z work_item_id=AID-2026-477",
            output,
        )

    def test_expiration_date_equal_to_today_remains_valid(self):
        today = datetime.now(timezone.utc).date().isoformat()
        entry = self.baseline_entry(expires_on=today)
        self.write_baseline([entry])

        code, output, result = self.ratchet(
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A", "Context B"],
        )

        self.assertEqual(code, 0)
        self.assertEqual(result["status"], "PASS")
        self.assertIn(
            "BASELINE-DEBT-ACCEPTED missing_from_snapshot: Context B "
            f"expires_on={today} work_item_id=AID-2026-477",
            output,
        )

    def test_invalid_expiration_date_returns_incomplete(self):
        for invalid_date in ("2026-13-45", "2026/12/15"):
            with self.subTest(expires_on=invalid_date):
                self.write_snapshot(["Context A"])
                self.write_declaration(["Context A"])
                self.write_baseline([
                    self.baseline_entry(expires_on=invalid_date)
                ])
                reader, _ = self.base_reader(
                    ["Context A"],
                    ["Context A"],
                )

                code, output, result = self.run_evaluation(
                    api_get=lambda path: self.payload(
                        ["Context A"]
                    ),
                    diff_base="origin/main",
                    read_ref_file=reader,
                )

                self.assertEqual(code, 2)
                self.assertEqual(result["status"], "INCOMPLETE")
                self.assertIn("expires_on", output)
                self.assertIn(
                    "REQUIRED CONTEXT DRIFT: INCOMPLETE",
                    output,
                )

    def test_require_clean_without_debt_passes(self):
        self.write_baseline([])

        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        code, output, result = self.run_evaluation(
            api_get=lambda path: self.payload(["Context A"]),
            require_clean=True,
        )

        self.assertEqual(code, 0)
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["debt_violations"], [])
        self.assertEqual(result["violations"], [])
        self.assertIn("REQUIRED CONTEXT DRIFT: PASS", output)

    def test_require_clean_blocks_debt_even_with_unexpired_entry(self):
        entry = self.baseline_entry()
        self.write_baseline([entry])

        code, output, result = self.ratchet(
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A", "Context B"],
        )

        # Re-evaluate with require_clean enabled, retaining the same fixtures.
        reader, _ = self.base_reader(
            ["Context A"],
            ["Context A"],
        )
        code, output, result = self.run_evaluation(
            api_get=lambda path: self.payload(
                ["Context A", "Context B"]
            ),
            diff_base="origin/main",
            read_ref_file=reader,
            require_clean=True,
        )

        self.assertEqual(code, 1)
        self.assertEqual(result["status"], "VIOLATION")
        self.assertIn(
            "UNDECLARED_BASELINE_DEBT: missing_from_snapshot: Context B",
            output,
        )
        self.assertNotIn("BASELINE-DEBT-ACCEPTED", output)

    def test_absolute_mode_debt_without_baseline_is_violation(self):
        self.write_baseline([])
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A", "Context B"])

        code, output, result = self.run_evaluation(
            api_get=lambda path: self.payload(
                ["Context A", "Context B"]
            ),
        )

        self.assertEqual(code, 1)
        self.assertEqual(result["status"], "VIOLATION")
        self.assertIn("mode=absolute", output)
        self.assertIn(
            "UNDECLARED_BASELINE_DEBT: missing_from_snapshot: Context B",
            output,
        )
        self.assertIn(
            "::error::UNDECLARED_BASELINE_DEBT: "
            "missing_from_snapshot: Context B",
            output,
        )

    def test_missing_baseline_file_returns_incomplete(self):
        (self.root / self.baseline_path).unlink()
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        code, output, result = self.run_evaluation(
            api_get=lambda path: self.payload(["Context A"]),
        )

        self.assertEqual(code, 2)
        self.assertEqual(result["status"], "INCOMPLETE")
        self.assertIn("Baseline file does not exist", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: INCOMPLETE", output)

    def test_baseline_entry_missing_required_field_returns_incomplete(self):
        destination = self.root / self.baseline_path
        destination.write_text(
            "- context: Context B\n"
            "  violation_type: missing_from_snapshot\n"
            "  work_item_id: AID-2026-477\n"
            "  expires_on: 2026-12-31\n",
            encoding="utf-8",
        )
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        code, output, result = self.run_evaluation(
            api_get=lambda path: self.payload(["Context A"]),
        )

        self.assertEqual(code, 2)
        self.assertEqual(result["status"], "INCOMPLETE")
        self.assertIn("missing fields: reason", output)

    def test_baseline_invalid_violation_type_returns_incomplete(self):
        entry = self.baseline_entry(
            violation_type="not_a_valid_violation",
        )
        self.write_baseline([entry])
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        code, output, result = self.run_evaluation(
            api_get=lambda path: self.payload(["Context A"]),
        )

        self.assertEqual(code, 2)
        self.assertEqual(result["status"], "INCOMPLETE")
        self.assertIn("invalid violation_type", output)


if __name__ == "__main__":
    unittest.main()
