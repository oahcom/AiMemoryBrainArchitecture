from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = REPO_ROOT / "scripts"
CI_DIR = SCRIPTS_DIR / "ci"

for candidate in (str(SCRIPTS_DIR), str(CI_DIR)):
    if candidate not in sys.path:
        sys.path.insert(0, candidate)

import check_protection_fingerprint as checker


class ProtectionGraphqlFallbackTests(unittest.TestCase):

    def _full_payload(self):
        contexts = ["audit", "Session Evidence"]
        return {
            "required_status_checks": {
                "strict": True,
                "contexts": contexts,
            },
            "required_signatures": {"enabled": False},
            "enforce_admins": {"enabled": True},
            "required_linear_history": {"enabled": False},
            "allow_force_pushes": {"enabled": False},
            "allow_deletions": {"enabled": False},
            "block_creations": {"enabled": False},
            "required_conversation_resolution": {"enabled": False},
            "lock_branch": {"enabled": False},
            "allow_fork_syncing": {"enabled": False},
        }

    def _graphql_node(self, strict=True):
        return {
            "pattern": "main",
            "isAdminEnforced": True,
            "requiresStrictStatusChecks": strict,
            "requiresStatusChecks": True,
            "requiresApprovingReviews": False,
            "requiresConversationResolution": False,
            "requiredStatusCheckContexts": ["audit", "Session Evidence"],
        }

    def _summary_payload(self):
        return {
            "protection": {
                "enabled": True,
                "required_status_checks": {
                    "contexts": ["audit", "Session Evidence"],
                    "enforcement_level": "everyone",
                },
            }
        }

    def _baseline(self, path):
        fingerprint = checker.extract_fingerprint(self._full_payload())
        fingerprint["allow_deletions"] = True
        fingerprint["required_pull_request_reviews"] = None
        summary = checker.extract_summary_fingerprint(self._summary_payload())
        document = {
            "schema_version": 4,
            "fingerprint": fingerprint,
            "summary_fingerprint": summary,
            "experiment": {
                "pr": "#1845",
                "head": "2b308d158",
                "run": "offline",
                "date": "2026-11-30",
            },
        }
        path.write_text(
            json.dumps(document, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )

    def _raise_incomplete(self):
        raise checker.IncompleteError(
            "simulated GraphQL incomplete response"
        )

    def _run(self, graphql_fetcher, strict=True):
        self.tmp_path = Path(
            self.enterContext(tempfile.TemporaryDirectory())
        )
        baseline = self.tmp_path / "fingerprint.json"
        self._baseline(baseline)
        output = io.StringIO()

        def rest_failure(repo, branch, token):
            raise checker.ApiError("REST quota exhausted", 403)

        def graphql_fetch(repo, branch, token):
            if graphql_fetcher == "success":
                return self._graphql_node(strict)
            return self._raise_incomplete()

        with contextlib.redirect_stdout(output):
            code = checker.main(
                ["--endpoint", "auto", "--fingerprint", str(baseline)],
                payload_fetcher=rest_failure,
                summary_payload_fetcher=(
                    lambda repo, branch, token: self._summary_payload()
                ),
                graphql_payload_fetcher=graphql_fetch,
                environ={"GITHUB_TOKEN": "offline-test-token"},
            )
        return code, output.getvalue()

    def test_rest_403_graphql_success_uses_graphql_values(self):
        code, output = self._run("success", strict=False)

        self.assertEqual(code, 1)
        self.assertIn("REST_QUOTA_EXHAUSTED", output)
        self.assertIn("LOOSENED", output)
        self.assertIn("PROTECTION SOURCE: GraphQL", output)

    def test_rest_403_graphql_failure_fails_closed(self):
        code, output = self._run("failure")

        self.assertEqual(code, 2)
        self.assertIn("REST_QUOTA_EXHAUSTED", output)
        self.assertIn("GRAPHQL_DEGRADED", output)
        self.assertIn("INCOMPLETE:", output)

    def test_graphql_unverifiable_fields_do_not_affect_verdict(self):
        code, output = self._run("success", strict=True)

        self.assertEqual(code, 0)
        self.assertIn(
            "UNVERIFIABLE allow_deletions "
            "(GraphQL does not expose this field)",
            output,
        )
        self.assertIn(
            "UNVERIFIABLE required_signatures "
            "(GraphQL does not expose this field)",
            output,
        )
        self.assertIn(
            "UNVERIFIABLE allow_fork_syncing "
            "(GraphQL does not expose this field)",
            output,
        )
        self.assertNotIn("LOOSENED", output)


if __name__ == "__main__":
    unittest.main()
