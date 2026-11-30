#!/usr/bin/env python3
"""Offline regression tests for required-context drift detection."""
from __future__ import annotations

import io
import json
import tempfile
import unittest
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

    def write_snapshot(self, contexts):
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
        (self.root / self.snapshot_path).write_text(
            json.dumps(payload),
            encoding="utf-8",
        )

    def write_declaration(self, contexts):
        body = (
            "<!-- declared-check-contexts: test fixture -->\n"
            "```text\n"
            + "\n".join(contexts)
            + "\n```\n"
        )
        (self.root / self.declaration_path).write_text(
            body,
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

    def run_evaluation(self, api_get=None, offline=False):
        result = evaluate(
            root=self.root,
            snapshot_path=self.snapshot_path,
            declaration_path=self.declaration_path,
            offline=offline,
            api_get=api_get,
        )
        output = io.StringIO()
        print_result(result, output)

        exit_code = {
            "PASS": 0,
            "VIOLATION": 1,
            "INCOMPLETE": 2,
        }[result["status"]]

        return exit_code, output.getvalue()

    def test_three_sources_identical(self):
        contexts = ["Context A", "Context B"]
        self.write_snapshot(contexts)
        self.write_declaration(contexts)

        def api_get(path):
            self.assertEqual(
                path,
                "/repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection",
            )
            return self.protection_payload(contexts)

        code, output = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 0)
        self.assertIn("source=protection", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: PASS", output)

    def test_protection_top_level_payload_shape(self):
        contexts = ["Context A", "Context B"]
        self.write_snapshot(contexts)
        self.write_declaration(contexts)

        def api_get(path):
            self.assertEqual(
                path,
                "/repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection",
            )
            return self.protection_payload(contexts)

        code, output = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 0)
        self.assertIn("source=protection", output)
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

        code, output = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 2)
        self.assertIn("required_status_checks is missing, null", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: INCOMPLETE", output)

    def test_missing_context_from_snapshot(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A", "Context B"])

        def api_get(path):
            return self.protection_payload(["Context A", "Context B"])

        code, output = self.run_evaluation(api_get=api_get)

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
            return self.protection_payload(["Context A"])

        code, output = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 0)
        self.assertIn("declared_only=Protection fingerprint", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: PASS", output)

    def test_bidirectional_snapshot_difference(self):
        self.write_snapshot(["Context A", "Context C"])
        self.write_declaration(["Context A", "Context B", "Context C"])

        def api_get(path):
            return self.protection_payload(["Context A", "Context B"])

        code, output = self.run_evaluation(api_get=api_get)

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

        code, output = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 2)
        self.assertIn("branch-summary", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: INCOMPLETE", output)

    def test_http_403_rate_limit_returns_incomplete(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        def api_get(path):
            raise ApiError(
                "HTTP 403: API rate limit exceeded",
                status=403,
            )

        code, output = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 2)
        self.assertIn("API rate limit exceeded", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: INCOMPLETE", output)

    def test_invalid_json_response_returns_incomplete(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        def api_get(path):
            raise json.JSONDecodeError(
                "Expecting value",
                "invalid response",
                0,
            )

        code, output = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 2)
        self.assertIn("REQUIRED CONTEXT DRIFT: INCOMPLETE", output)

    def test_offline_missing_declaration_context_does_not_call_api(self):
        self.write_snapshot(["Context A", "Context B"])
        self.write_declaration(["Context A"])

        def forbidden_api_get(path):
            raise AssertionError(
                "Offline evaluation must not call the GitHub API"
            )

        code, output = self.run_evaluation(
            api_get=forbidden_api_get,
            offline=True,
        )

        self.assertEqual(code, 1)
        self.assertIn("source=offline", output)
        self.assertIn("missing_from_declaration: Context B", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: VIOLATION", output)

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

        code, output = self.run_evaluation(offline=True)

        self.assertEqual(code, 2)
        self.assertIn(
            "Effective snapshot inventory contexts must be a",
            output,
        )
        self.assertIn("REQUIRED CONTEXT DRIFT: INCOMPLETE", output)

    def test_missing_declaration_marker_returns_incomplete(self):
        self.write_snapshot(["Context A"])
        self.write_missing_marker()

        code, output = self.run_evaluation(offline=True)

        self.assertEqual(code, 2)
        self.assertIn("Declaration marker", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: INCOMPLETE", output)


if __name__ == "__main__":
    unittest.main()
