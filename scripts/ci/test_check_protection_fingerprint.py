import contextlib
import io
import json
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import patch

import check_protection_fingerprint as checker


CONTEXTS = [
    "GOV-DOC-001 structural checks",
    "Branch freshness vs base",
    "audit",
    "GOV-DOC-002 metadata checks",
    "BMCP protocol index (hard gate)",
    "BMCP conformance suite (hard gate)",
    "Schema non-empty audit (hard gate)",
    "Bilingual docs coverage (ratchet)",
    "Rust clippy (hard gate)",
    "Repository hygiene (hard gate)",
    "Rust format (hard gate)",
    "Rust doctests (hard gate)",
    "Session Evidence",
    "Session Evidence self-test (base)",
    "Session Evidence self-test (head)",
    "rust-workspace-test",
    "Session identity ratchet",
    "Work-item claim uniqueness",
    "Session identity preflight",
    "Required context drift",
    "Merge group coverage",
    "Claim authority drift",
    "Merge group payload dependencies",
]
EXPERIMENT = {
    "pr": "#1038",
    "head": "b5cf4f2578de0e9aa2ba3e7e86a110ce1d8f69d9",
    "run": "138943464904",
    "date": "2026-11-25",
}


def payload():
    return {
        "url": "https://api.github.com/repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection",
        "required_status_checks": {
            "strict": True,
            "contexts": list(CONTEXTS),
            "checks": [{"context": name, "app_id": 15368} for name in CONTEXTS],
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


def summary_payload():
    return {
        "protection": {
            "enabled": True,
            "required_status_checks": {
                "contexts": list(CONTEXTS),
                "enforcement_level": "everyone",
            },
        }
    }


def fingerprint():
    return checker.extract_fingerprint(payload())


def summary_fingerprint():
    return checker.extract_summary_fingerprint(summary_payload())


def baseline_document():
    return {
        "schema_version": 4,
        "fingerprint": fingerprint(),
        "summary_fingerprint": summary_fingerprint(),
        "experiment": dict(EXPERIMENT),
    }


class ProtectionFingerprintTests(unittest.TestCase):
    def setUp(self):
        self.live_payload = payload()
        self.live = checker.extract_fingerprint(self.live_payload)
        self.recorded = dict(self.live)
        self.live_summary_payload = summary_payload()
        self.live_summary = checker.extract_summary_fingerprint(
            self.live_summary_payload
        )
        fixture_dir = tempfile.TemporaryDirectory()
        self.addCleanup(fixture_dir.cleanup)
        self.fixture_dir = Path(fixture_dir.name)
        # A --write must reconcile against a config; give every write test a
        # fixture that agrees with the live payload unless the test overrides it.
        self.required_contexts_config = self.write_config(CONTEXTS)

    def write_config(self, contexts, name="required-contexts.json"):
        """Write an inventory whose active entry carries `contexts`."""
        path = self.fixture_dir / name
        path.write_text(
            json.dumps(
                {
                    "schema_version": "1",
                    "inventories": [
                        {
                            "effective_from": "2026-12-01T00:00:00Z",
                            "effective_until": None,
                            "source": "test fixture",
                            "contexts": list(contexts),
                        }
                    ],
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        return path

    def make_baseline(self, path):
        Path(path).write_text(
            json.dumps(baseline_document(), indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )

    def run_main(
        self, argv, fetcher=None, directory=None, summary_fetcher=None,
        graphql_fetcher=None, environ=None,
    ):
        output = io.StringIO()
        errors = io.StringIO()
        fetcher = fetcher or (lambda repo, branch, token: self.live_payload)
        summary_fetcher = summary_fetcher or (
            lambda repo, branch, token: self.live_summary_payload
        )
        if graphql_fetcher is None:
            def graphql_fetcher(repo, branch, token):
                raise checker.ApiError(
                    "GraphQL fallback disabled by offline test harness",
                    401,
                )
        args = list(argv)
        if directory is not None:
            args += ["--fingerprint", str(Path(directory) / "fingerprint.json")]
        if "--write" in args and "--required-contexts" not in args:
            args += ["--required-contexts", str(self.required_contexts_config)]
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
            code = checker.main(
                args,
                payload_fetcher=fetcher,
                summary_payload_fetcher=summary_fetcher,
                graphql_payload_fetcher=graphql_fetcher,
                environ={"GITHUB_TOKEN": "test-token"} if environ is None else environ,
            )
        return code, output.getvalue(), errors.getvalue()

    def test_auto_401_403_404_fail_closed_and_list_unverifiable_fields(self):
        for status in (401, 403, 404):
            with self.subTest(status=status):
                def unavailable(repo, branch, token, status=status):
                    raise checker.ApiError(
                        f"GitHub protection API HTTP {status}", status
                    )

                with tempfile.TemporaryDirectory() as directory:
                    path = Path(directory) / "baseline.json"
                    self.make_baseline(path)

                    code, out, err = self.run_main(
                        ["--fingerprint", str(path)],
                        fetcher=unavailable,
                    )

                self.assertEqual(code, 2, out + err)
                self.assertEqual(err, "")
                self.assertIn(
                    f"DEGRADED: /protection returned HTTP {status}",
                    out,
                )
                self.assertIn("INCOMPLETE:", out)

                lines = [
                    line for line in out.splitlines()
                    if line.startswith("UNVERIFIABLE ")
                ]
                self.assertEqual(len(lines), 11, out)
                self.assertEqual(
                    [line.split()[1] for line in lines],
                    list(checker.UNVERIFIABLE_FIELDS),
                )
                self.assertIn(
                    "full-fingerprint field(s) unverifiable",
                    out,
                )

    def test_auto_429_degrades_to_graphql_success(self):
        graphql_node = {
            "pattern": "main",
            "isAdminEnforced": True,
            "requiresStrictStatusChecks": True,
            "requiresStatusCheckContexts": True,
            "requiresApprovingReviews": False,
            "requiresConversationResolution": False,
            "requiredStatusCheckContexts": list(CONTEXTS),
        }

        def unavailable(repo, branch, token):
            raise checker.ApiError("GitHub protection API HTTP 429", 429)

        def graphql_success(repo, branch, token):
            return graphql_node

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "baseline.json"
            self.make_baseline(path)
            code, out, err = self.run_main(
                ["--fingerprint", str(path)],
                fetcher=unavailable,
                graphql_fetcher=graphql_success,
            )

        self.assertEqual(code, 0, msg=out + err)
        self.assertIn("REST_QUOTA_EXHAUSTED", out)
        self.assertIn("PROTECTION SOURCE: GraphQL", out)
        self.assertNotIn("LOOSENED", out)

    def test_auto_429_graphql_failure_fails_closed(self):
        def unavailable(repo, branch, token):
            raise checker.ApiError("GitHub protection API HTTP 429", 429)

        def graphql_failure(repo, branch, token):
            raise checker.ApiError("GitHub GraphQL API HTTP 429", 429)

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "baseline.json"
            self.make_baseline(path)
            code, out, err = self.run_main(
                ["--fingerprint", str(path)],
                fetcher=unavailable,
                graphql_fetcher=graphql_failure,
            )

        self.assertEqual(code, 2, msg=out + err)
        self.assertIn("REST_QUOTA_EXHAUSTED", out)
        self.assertIn("GRAPHQL_DEGRADED", out)
        self.assertIn("INCOMPLETE", out)

    def test_http_errors_close_response_for_rest_and_graphql(self):
        cases = (
            (
                "REST",
                lambda: checker._request_json(
                    "https://api.github.com/test",
                    "test-token",
                    "protection",
                ),
            ),
            (
                "GraphQL",
                lambda: checker.fetch_graphql_payload(
                    "oahcom/AiMemoryBrainArchitecture",
                    "main",
                    "test-token",
                ),
            ),
        )

        for label, invoke in cases:
            with self.subTest(endpoint=label):
                response_body = io.BytesIO(b"unauthorized")
                http_error = urllib.error.HTTPError(
                    url="https://api.github.com/test",
                    code=401,
                    msg="Unauthorized",
                    hdrs=None,
                    fp=response_body,
                )

                with patch.object(
                    checker.urllib.request,
                    "urlopen",
                    side_effect=http_error,
                ):
                    with self.assertRaises(checker.ApiError) as raised:
                        invoke()

                self.assertEqual(raised.exception.status, 401)
                self.assertTrue(response_body.closed)

    def test_run_main_uses_offline_graphql_fallback_by_default(self):
        def unauthorized(repo, branch, token):
            raise checker.ApiError("HTTP 401", 401)

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "baseline.json"
            self.make_baseline(path)

            code, out, err = self.run_main(
                ["--fingerprint", str(path)],
                fetcher=unauthorized,
            )

        self.assertEqual(code, 2, out + err)
        self.assertEqual(err, "")
        self.assertIn("DEGRADED:", out)
        self.assertIn(
            "GRAPHQL_DEGRADED: GraphQL fallback disabled by offline test harness",
            out,
        )
        self.assertIn("UNVERIFIABLE strict", out)

    def test_http_200_strict_true_to_false_fails_full_comparison(self):
        live = payload()
        live["required_status_checks"]["strict"] = False

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "baseline.json"
            self.make_baseline(path)

            code, out, err = self.run_main(
                ["--endpoint", "full", "--fingerprint", str(path)],
                fetcher=lambda repo, branch, token: live,
            )

        self.assertEqual(code, 1, out + err)
        self.assertEqual(err, "")
        self.assertIn(
            "FIELD strict: recorded=true live=false DIRECTION=LOOSENED",
            out,
        )
        self.assertIn(
            "PROTECTION FINGERPRINT: 1 field(s) changed, "
            "1 loosened, 0 tightened",
            out,
        )
        self.assertNotIn("UNVERIFIABLE strict", out)

    def test_http_200_required_reviews_removal_fails_full_comparison(self):
        recorded = baseline_document()
        recorded["fingerprint"]["required_pull_request_reviews"] = {
            "required_approving_review_count": 2,
            "dismiss_stale_reviews": True,
            "require_code_owner_reviews": True,
        }

        live = payload()
        live.pop("required_pull_request_reviews", None)

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "baseline.json"
            Path(path).write_text(
                json.dumps(recorded, indent=2, sort_keys=True) + "\n",
                encoding="utf-8",
            )

            code, out, err = self.run_main(
                ["--endpoint", "full", "--fingerprint", str(path)],
                fetcher=lambda repo, branch, token: live,
            )

        self.assertEqual(code, 1, out + err)
        self.assertEqual(err, "")
        self.assertIn(
            "FIELD required_pull_request_reviews:",
            out,
        )
        self.assertIn("DIRECTION=LOOSENED", out)
        self.assertIn("1 loosened", out)

    def test_http_200_required_reviews_weakening_fails_full_comparison(self):
        recorded = baseline_document()
        recorded["fingerprint"]["required_pull_request_reviews"] = {
            "required_approving_review_count": 2,
            "dismiss_stale_reviews": True,
            "require_code_owner_reviews": True,
        }

        live = payload()
        live["required_pull_request_reviews"] = {
            "required_approving_review_count": 1,
            "dismiss_stale_reviews": False,
            "require_code_owner_reviews": False,
        }

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "baseline.json"
            Path(path).write_text(
                json.dumps(recorded, indent=2, sort_keys=True) + "\n",
                encoding="utf-8",
            )

            code, out, err = self.run_main(
                ["--endpoint", "full", "--fingerprint", str(path)],
                fetcher=lambda repo, branch, token: live,
            )

        self.assertEqual(code, 1, out + err)
        self.assertEqual(err, "")
        self.assertIn(
            "FIELD required_pull_request_reviews:",
            out,
        )
        self.assertIn("DIRECTION=LOOSENED", out)

    def test_http_200_required_reviews_unchanged_passes(self):
        live = payload()
        live["required_pull_request_reviews"] = {
            "required_approving_review_count": 2,
            "dismiss_stale_reviews": True,
        }

        recorded = baseline_document()
        recorded["fingerprint"]["required_pull_request_reviews"] = {
            "required_approving_review_count": 2,
            "dismiss_stale_reviews": True,
        }

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "baseline.json"
            Path(path).write_text(
                json.dumps(recorded, indent=2, sort_keys=True) + "\n",
                encoding="utf-8",
            )

            code, out, err = self.run_main(
                ["--endpoint", "full", "--fingerprint", str(path)],
                fetcher=lambda repo, branch, token: live,
            )

        self.assertEqual(code, 0, out + err)
        self.assertEqual(err, "")
        self.assertIn(
            "FIELD required_pull_request_reviews:",
            out,
        )
        self.assertIn("DIRECTION=UNCHANGED", out)
        self.assertIn(
            "PROTECTION FINGERPRINT: 0 field(s) changed, "
            "0 loosened, 0 tightened",
            out,
        )

    def test_explicit_summary_endpoint_is_never_full_compliance_success(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "baseline.json"
            self.make_baseline(path)

            code, out, err = self.run_main(
                ["--endpoint", "summary", "--fingerprint", str(path)],
            )

        self.assertEqual(code, 2, out + err)
        self.assertEqual(err, "")

        lines = [
            line for line in out.splitlines()
            if line.startswith("UNVERIFIABLE ")
        ]
        self.assertEqual(len(lines), 11, out)
        self.assertIn("SUMMARY-ONLY", out)
        self.assertIn("INCOMPLETE:", out)

    def test_degraded_write_fails_and_preserves_entire_baseline(self):
        def forbidden(repo, branch, token):
            raise checker.ApiError("HTTP 403", 403)

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "baseline.json"
            self.make_baseline(path)
            before = path.read_bytes()

            args = [
                "--write",
                "--fingerprint", str(path),
                "--experiment-pr", EXPERIMENT["pr"],
                "--experiment-head", EXPERIMENT["head"],
                "--experiment-run", EXPERIMENT["run"],
                "--experiment-date", EXPERIMENT["date"],
            ]

            code, out, err = self.run_main(args, fetcher=forbidden)
            after = path.read_bytes()

        self.assertEqual(code, 2, out + err)
        self.assertEqual(before, after)
        self.assertIn("UNVERIFIABLE strict", out)
        self.assertIn("INCOMPLETE:", out)
        self.assertIn("refusing to write a partial baseline", err)

    def test_no_changes_pass(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fingerprint.json"
            self.make_baseline(path)
            code, out, err = self.run_main(["--fingerprint", str(path)])
        self.assertEqual(code, 0)
        self.assertIn("0 field(s) changed, 0 loosened, 0 tightened", out)
        self.assertEqual(err, "")

    def test_strict_true_to_false_is_loosened(self):
        self.recorded["strict"] = True
        live = dict(self.recorded, strict=False)
        self.assertEqual(
            checker.classify_field("strict", self.recorded["strict"], live["strict"]),
            "LOOSENED",
        )

    def test_enforce_admins_true_to_false_is_loosened(self):
        self.assertEqual(checker.classify_field("enforce_admins", True, False), "LOOSENED")

    def test_allow_force_pushes_false_to_true_is_loosened(self):
        self.assertEqual(checker.classify_field("allow_force_pushes", False, True), "LOOSENED")

    def test_allow_deletions_false_to_true_is_loosened(self):
        self.assertEqual(checker.classify_field("allow_deletions", False, True), "LOOSENED")

    def test_block_creations_true_to_false_is_loosened(self):
        self.assertEqual(checker.classify_field("block_creations", True, False), "LOOSENED")

    def test_required_reviews_present_to_absent_is_loosened(self):
        self.assertEqual(
            checker.classify_field(
                "required_pull_request_reviews",
                {"required_approving_review_count": 1},
                None,
            ),
            "LOOSENED",
        )

    def test_context_removal_is_loosened(self):
        self.assertEqual(checker.classify_contexts(CONTEXTS, CONTEXTS[:-1]), "LOOSENED")

    def test_context_addition_is_tightened(self):
        self.assertEqual(
            checker.classify_contexts(CONTEXTS, CONTEXTS + ["New required check"]),
            "TIGHTENED",
        )

    def test_context_mixed_addition_and_removal_is_loosened(self):
        changed = CONTEXTS[:-1] + ["Replacement required check"]
        self.assertEqual(checker.classify_contexts(CONTEXTS, changed), "LOOSENED")

    def test_required_linear_history_false_to_true_is_tightened(self):
        self.assertEqual(
            checker.classify_field("required_linear_history", False, True), "TIGHTENED"
        )

    def test_required_conversation_resolution_false_to_true_is_tightened(self):
        self.assertEqual(
            checker.classify_field("required_conversation_resolution", False, True),
            "TIGHTENED",
        )

    def test_lock_branch_false_to_true_is_tightened(self):
        self.assertEqual(checker.classify_field("lock_branch", False, True), "TIGHTENED")

    def test_allow_fork_syncing_true_to_false_is_tightened(self):
        self.assertEqual(checker.classify_field("allow_fork_syncing", True, False), "TIGHTENED")

    def test_required_signatures_false_to_true_is_tightened(self):
        self.assertEqual(checker.classify_field("required_signatures", False, True), "TIGHTENED")

    def test_required_reviews_absent_to_present_is_tightened(self):
        self.assertEqual(
            checker.classify_field(
                "required_pull_request_reviews",
                None,
                {"required_approving_review_count": 1},
            ),
            "TIGHTENED",
        )

    def test_approving_review_count_increase_is_tightened(self):
        self.assertEqual(
            checker.classify_reviews(
                {"required_approving_review_count": 1},
                {"required_approving_review_count": 2},
            ),
            "TIGHTENED",
        )

    def test_approving_review_count_decrease_is_loosened(self):
        self.assertEqual(
            checker.classify_reviews(
                {"required_approving_review_count": 2},
                {"required_approving_review_count": 1},
            ),
            "LOOSENED",
        )

    def test_allow_force_pushes_true_to_false_is_tightened(self):
        self.assertEqual(checker.classify_field("allow_force_pushes", True, False), "TIGHTENED")

    def test_allow_deletions_true_to_false_is_tightened(self):
        self.assertEqual(checker.classify_field("allow_deletions", True, False), "TIGHTENED")

    def test_strict_false_to_true_is_tightened(self):
        self.assertEqual(checker.classify_field("strict", False, True), "TIGHTENED")

    def test_enforce_admins_false_to_true_is_tightened(self):
        self.assertEqual(checker.classify_field("enforce_admins", False, True), "TIGHTENED")

    def test_required_linear_history_true_to_false_is_loosened(self):
        self.assertEqual(
            checker.classify_field("required_linear_history", True, False), "LOOSENED"
        )

    def test_block_creations_false_to_true_is_tightened(self):
        self.assertEqual(checker.classify_field("block_creations", False, True), "TIGHTENED")

    def test_required_conversation_resolution_true_to_false_is_loosened(self):
        self.assertEqual(
            checker.classify_field("required_conversation_resolution", True, False),
            "LOOSENED",
        )

    def test_allow_fork_syncing_false_to_true_is_loosened(self):
        self.assertEqual(checker.classify_field("allow_fork_syncing", False, True), "LOOSENED")

    def test_required_signatures_true_to_false_is_loosened(self):
        self.assertEqual(checker.classify_field("required_signatures", True, False), "LOOSENED")

    def test_lock_branch_true_to_false_is_loosened(self):
        self.assertEqual(checker.classify_field("lock_branch", True, False), "LOOSENED")

    def test_tightening_emits_baseline_sync_notice(self):
        recorded = dict(self.live)
        live = dict(self.live)
        live["required_linear_history"] = True
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            checker.compare(recorded, live)
        self.assertIn("TIGHTENED", output.getvalue())
        self.assertIn("synchronize the fingerprint baseline", output.getvalue())

    def test_http_403_is_incomplete_exit_two(self):
        def forbidden(repo, branch, token):
            raise checker.ApiError("GitHub protection API HTTP 403: Forbidden", 403)
        code, out, err = self.run_main(
            ["--endpoint", "full", "--fingerprint", "unused.json"],
            fetcher=forbidden,
        )
        self.assertEqual(code, 2)
        self.assertIn("HTTP 403", err)
        self.assertNotIn("PROTECTION FINGERPRINT:", out)

    def test_http_404_is_incomplete_exit_two(self):
        def missing(repo, branch, token):
            raise checker.ApiError("GitHub protection API HTTP 404: Not Found", 404)
        code, out, err = self.run_main(
            ["--endpoint", "full", "--fingerprint", "unused.json"],
            fetcher=missing,
        )
        self.assertEqual(code, 2)
        self.assertIn("HTTP 404", err)
        self.assertNotIn("PROTECTION FINGERPRINT:", out)

    def test_missing_live_field_is_incomplete_exit_two(self):
        broken = payload()
        del broken["lock_branch"]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fingerprint.json"
            self.make_baseline(path)
            code, out, err = self.run_main(
                ["--fingerprint", str(path)],
                fetcher=lambda repo, branch, token: broken,
            )
        self.assertEqual(code, 2)
        self.assertIn("lock_branch", err)
        self.assertNotIn("PROTECTION FINGERPRINT:", out)

    def test_wrong_live_field_type_is_incomplete(self):
        broken = payload()
        broken["enforce_admins"]["enabled"] = "true"
        with self.assertRaises(checker.IncompleteError):
            checker.extract_fingerprint(broken)

    def test_missing_baseline_field_is_incomplete(self):
        baseline = baseline_document()
        del baseline["fingerprint"]["allow_fork_syncing"]
        with self.assertRaises(checker.IncompleteError):
            checker.validate_baseline(baseline)

    def test_reviews_absent_is_recorded_as_null(self):
        self.assertIsNone(self.live["required_pull_request_reviews"])

    def test_reviews_present_object_is_stably_extracted(self):
        current = payload()
        current["required_pull_request_reviews"] = {
            "required_approving_review_count": 2,
            "dismiss_stale_reviews": True,
        }
        extracted = checker.extract_fingerprint(current)
        self.assertEqual(
            extracted["required_pull_request_reviews"],
            {"dismiss_stale_reviews": True, "required_approving_review_count": 2},
        )

    def test_reviews_present_null_is_incomplete_not_absent(self):
        current = payload()
        current["required_pull_request_reviews"] = None
        with self.assertRaises(checker.IncompleteError):
            checker.extract_fingerprint(current)

    def test_write_without_experiment_parameters_is_exit_two(self):
        code, out, err = self.run_main(["--write"])
        self.assertEqual(code, 2)
        self.assertIn("--experiment-pr", err)
        self.assertEqual(out, "")

    def test_write_is_idempotent_byte_for_byte(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fingerprint.json"
            self.make_baseline(path)
            args = [
                "--write", "--fingerprint", str(path),
                "--experiment-pr", EXPERIMENT["pr"],
                "--experiment-head", EXPERIMENT["head"],
                "--experiment-run", EXPERIMENT["run"],
                "--experiment-date", EXPERIMENT["date"],
            ]
            first, _, err1 = self.run_main(args)
            first_bytes = path.read_bytes()
            second, _, err2 = self.run_main(args)
            second_bytes = path.read_bytes()
        self.assertEqual(first, 0)
        self.assertEqual(second, 0)
        self.assertEqual(err1, "")
        self.assertEqual(err2, "")
        self.assertEqual(first_bytes, second_bytes)

    def test_missing_token_is_exit_two(self):
        code, _, _ = self.run_main(
            ["--endpoint", "full", "--fingerprint", "unused.json"],
            environ={},
        )
        self.assertEqual(code, 2)

    def test_live_context_order_does_not_change_fingerprint(self):
        shuffled = payload()
        shuffled["required_status_checks"]["contexts"] = list(reversed(CONTEXTS))
        self.assertEqual(checker.extract_fingerprint(shuffled)["contexts"], sorted(CONTEXTS))

    def test_auto_403_degrades_but_unchanged_summary_still_fails_closed(self):
        def forbidden(repo, branch, token):
            raise checker.ApiError("HTTP 403", 403)

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "baseline.json"
            self.make_baseline(path)

            code, out, err = self.run_main(
                ["--fingerprint", str(path)],
                fetcher=forbidden,
            )

        self.assertEqual(code, 2, out + err)
        self.assertEqual(err, "")
        self.assertIn("DEGRADED:", out)
        self.assertIn("DIRECTION=UNCHANGED", out)
        self.assertIn("UNVERIFIABLE strict", out)

    def test_degraded_context_removal_exits_one(self):
        def forbidden(repo, branch, token):
            raise checker.ApiError("HTTP 403", 403)
        summary = summary_payload()
        summary["protection"]["required_status_checks"]["contexts"].pop()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "baseline.json"
            self.make_baseline(path)
            code, out, _ = self.run_main(
                ["--fingerprint", str(path)],
                fetcher=forbidden,
                summary_fetcher=lambda repo, branch, token: summary,
            )
        self.assertEqual(code, 2)
        self.assertIn("UNVERIFIABLE strict", out)
        self.assertIn("FIELD contexts:", out)
        self.assertIn("DIRECTION=LOOSENED", out)

    def test_degraded_enforcement_downgrade_exits_one(self):
        def forbidden(repo, branch, token):
            raise checker.ApiError("HTTP 403", 403)
        summary = summary_payload()
        summary["protection"]["required_status_checks"]["enforcement_level"] = "non_admins"
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "baseline.json"
            self.make_baseline(path)
            code, out, _ = self.run_main(
                ["--fingerprint", str(path)],
                fetcher=forbidden,
                summary_fetcher=lambda repo, branch, token: summary,
            )
        self.assertEqual(code, 2)
        self.assertIn("UNVERIFIABLE strict", out)
        self.assertIn("FIELD enforcement_level:", out)
        self.assertIn("DIRECTION=LOOSENED", out)

    def test_degraded_output_lists_all_eleven_unverifiable_fields(self):
        def forbidden(repo, branch, token):
            raise checker.ApiError("HTTP 403", 403)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "baseline.json"
            self.make_baseline(path)
            code, out, _ = self.run_main(
                ["--fingerprint", str(path)], fetcher=forbidden
            )
        lines = [line for line in out.splitlines() if line.startswith("UNVERIFIABLE ")]
        self.assertEqual(len(lines), 11)
        self.assertEqual(
            [line.split()[1] for line in lines],
            list(checker.UNVERIFIABLE_FIELDS),
        )
        self.assertIn(
            "PROTECTION FINGERPRINT: DEGRADED "
            "3 summary field(s) compared, "
            "11 full-fingerprint field(s) unverifiable",
            out,
        )
        self.assertIn("INCOMPLETE:", out)

    def test_full_endpoint_403_exits_two(self):
        def forbidden(repo, branch, token):
            raise checker.ApiError("HTTP 403", 403)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "baseline.json"
            self.make_baseline(path)
            code, out, err = self.run_main(
                ["--endpoint", "full", "--fingerprint", str(path)],
                fetcher=forbidden,
            )
        self.assertEqual(code, 2)
        self.assertIn("HTTP 403", err)
        self.assertNotIn("DEGRADED MODE", out)

    def test_summary_endpoint_does_not_call_full_endpoint(self):
        calls = []
        def full(repo, branch, token):
            calls.append("full")
            raise AssertionError("full endpoint must not be called")
        def summary(repo, branch, token):
            calls.append("summary")
            return self.live_summary_payload
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "baseline.json"
            self.make_baseline(path)
            code, _, _ = self.run_main(
                ["--endpoint", "summary", "--fingerprint", str(path)],
                fetcher=full, summary_fetcher=summary,
            )
        self.assertEqual(code, 2)
        self.assertEqual(calls, ["summary"])

    def test_auto_401_degrades_but_exits_incomplete(self):
        def unauthorized(repo, branch, token):
            raise checker.ApiError("HTTP 401", 401)

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "baseline.json"
            self.make_baseline(path)

            code, out, err = self.run_main(
                ["--fingerprint", str(path)],
                fetcher=unauthorized,
                environ={},
            )

        self.assertEqual(code, 2, out + err)
        self.assertIn("DEGRADED:", out)
        self.assertIn("UNVERIFIABLE strict", out)

    def test_auto_404_degrades_but_exits_incomplete(self):
        def missing(repo, branch, token):
            raise checker.ApiError("HTTP 404", 404)

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "baseline.json"
            self.make_baseline(path)

            code, out, err = self.run_main(
                ["--fingerprint", str(path)],
                fetcher=missing,
            )

        self.assertEqual(code, 2, out + err)
        self.assertIn("DEGRADED:", out)
        self.assertIn("UNVERIFIABLE strict", out)

    def test_auto_non_auth_http_error_does_not_degrade(self):
        def unavailable(repo, branch, token):
            raise checker.ApiError("HTTP 500", 500)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "baseline.json"
            self.make_baseline(path)
            code, out, err = self.run_main(
                ["--fingerprint", str(path)], fetcher=unavailable
            )
        self.assertEqual(code, 2)
        self.assertIn("HTTP 500", err)
        self.assertNotIn("DEGRADED MODE", out)

    def test_unknown_summary_enforcement_is_incomplete(self):
        broken = summary_payload()
        broken["protection"]["required_status_checks"]["enforcement_level"] = "admins"
        with self.assertRaises(checker.IncompleteError):
            checker.extract_summary_fingerprint(broken)

    def test_summary_enabled_false_is_loosened(self):
        self.assertEqual(
            checker.compare_summary(
                self.live_summary,
                dict(self.live_summary, enabled=False),
                False,
            )[1],
            1,
        )

    def test_summary_enabled_false_to_true_is_tightened(self):
        self.assertEqual(
            checker.classify_enforcement("non_admins", "everyone"),
            "TIGHTENED",
        )

    def test_baseline_requires_both_sections(self):
        broken = baseline_document()
        del broken["summary_fingerprint"]
        with self.assertRaises(checker.IncompleteError):
            checker.validate_baseline(broken)

    def test_baseline_summary_requires_all_fields(self):
        broken = baseline_document()
        del broken["summary_fingerprint"]["enforcement_level"]
        with self.assertRaises(checker.IncompleteError):
            checker.validate_baseline(broken)

    def test_full_write_preserves_summary_section(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "baseline.json"
            self.make_baseline(path)
            before = json.loads(path.read_text())["summary_fingerprint"]
            args = [
                "--endpoint", "full", "--write", "--fingerprint", str(path),
                "--experiment-pr", EXPERIMENT["pr"],
                "--experiment-head", EXPERIMENT["head"],
                "--experiment-run", EXPERIMENT["run"],
                "--experiment-date", EXPERIMENT["date"],
            ]
            code, _, _ = self.run_main(args)
            after = json.loads(path.read_text())["summary_fingerprint"]
        self.assertEqual(code, 0)
        self.assertEqual(before, after)

    def test_summary_write_fails_without_modifying_baseline(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "baseline.json"
            self.make_baseline(path)
            before = path.read_bytes()

            args = [
                "--endpoint", "summary", "--write",
                "--fingerprint", str(path),
                "--experiment-pr", EXPERIMENT["pr"],
                "--experiment-head", EXPERIMENT["head"],
                "--experiment-run", EXPERIMENT["run"],
                "--experiment-date", EXPERIMENT["date"],
            ]

            code, out, err = self.run_main(args)
            after = path.read_bytes()

        self.assertEqual(code, 2, out + err)
        self.assertEqual(before, after)
        self.assertIn("UNVERIFIABLE strict", out)
        self.assertIn("refusing to write a partial baseline", err)

    def test_stable_baseline_bytes_rejects_divergent_contexts(self):
        full = fingerprint()
        divergent = dict(summary_fingerprint(), contexts=CONTEXTS[:3])
        with self.assertRaises(checker.IncompleteError) as raised:
            checker.stable_baseline_bytes(full, dict(EXPERIMENT), divergent)
        message = str(raised.exception)
        self.assertIn("self-contradictory baseline", message)
        self.assertIn(f"{len(CONTEXTS)} context(s)", message)
        self.assertIn("3", message)

    def test_write_refuses_divergent_endpoints_on_fresh_baseline(self):
        divergent_summary = summary_payload()
        divergent_summary["protection"]["required_status_checks"]["contexts"] = (
            CONTEXTS[:3]
        )
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fingerprint.json"
            args = [
                "--endpoint", "full", "--write", "--fingerprint", str(path),
                "--experiment-pr", EXPERIMENT["pr"],
                "--experiment-head", EXPERIMENT["head"],
                "--experiment-run", EXPERIMENT["run"],
                "--experiment-date", EXPERIMENT["date"],
            ]
            code, out, err = self.run_main(
                args,
                summary_fetcher=lambda repo, branch, token: divergent_summary,
            )
            written = path.exists()
        self.assertEqual(code, 2, out + err)
        self.assertFalse(written)
        self.assertIn("self-contradictory baseline", err)

    def test_full_write_refuses_to_persist_divergent_summary(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fingerprint.json"
            document = baseline_document()
            document["summary_fingerprint"]["contexts"] = CONTEXTS[:3]
            path.write_text(
                json.dumps(document, indent=2, sort_keys=True) + "\n",
                encoding="utf-8",
            )
            before = path.read_bytes()
            args = [
                "--endpoint", "full", "--write", "--fingerprint", str(path),
                "--experiment-pr", EXPERIMENT["pr"],
                "--experiment-head", EXPERIMENT["head"],
                "--experiment-run", EXPERIMENT["run"],
                "--experiment-date", EXPERIMENT["date"],
            ]
            code, out, err = self.run_main(args)
            after = path.read_bytes()
        self.assertEqual(code, 2, out + err)
        self.assertEqual(before, after)
        self.assertIn("self-contradictory baseline", err)

    def write_args(self, path, config=None):
        return [
            "--endpoint", "full", "--write", "--fingerprint", str(path),
            "--required-contexts", str(config or self.required_contexts_config),
            "--experiment-pr", EXPERIMENT["pr"],
            "--experiment-head", EXPERIMENT["head"],
            "--experiment-run", EXPERIMENT["run"],
            "--experiment-date", EXPERIMENT["date"],
        ]

    def check_args(self, path, config=None):
        return [
            "--endpoint", "full", "--fingerprint", str(path),
            "--required-contexts", str(config or self.required_contexts_config),
        ]

    def test_write_refuses_config_missing_a_context(self):
        config = self.write_config(CONTEXTS[:3], "short.json")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fingerprint.json"
            code, out, err = self.run_main(self.write_args(path, config))
            written = path.exists()
        self.assertEqual(code, 2, out + err)
        self.assertFalse(written)
        self.assertIn("refusing to write a baseline that contradicts", err)
        self.assertIn(str(config), err)
        self.assertIn("config has 3 context(s)", err)
        self.assertIn(f"but /protection returned {len(CONTEXTS)}", err)
        self.assertIn("missing_from_protection=", err)

    def test_write_refuses_config_with_an_unknown_context(self):
        config = self.write_config([*CONTEXTS, "Ghost gate"], "extra.json")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fingerprint.json"
            code, out, err = self.run_main(self.write_args(path, config))
            written = path.exists()
        self.assertEqual(code, 2, out + err)
        self.assertFalse(written)
        self.assertIn("refusing to write a baseline that contradicts", err)
        self.assertIn("'Ghost gate'", err)
        self.assertIn("missing_from_config=", err)

    def test_write_refuses_config_missing_a_context_preserving_existing_baseline(self):
        config = self.write_config(list(reversed(CONTEXTS[1:])), "short-existing.json")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fingerprint.json"
            self.make_baseline(path)
            before = path.read_bytes()
            code, out, err = self.run_main(self.write_args(path, config))
            after = path.read_bytes()
        self.assertEqual(code, 2, out + err)
        self.assertEqual(before, after)

    def test_write_allows_config_whose_order_differs(self):
        config = self.write_config(list(reversed(CONTEXTS)), "reordered.json")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fingerprint.json"
            code, out, err = self.run_main(self.write_args(path, config))
            written = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(code, 0, out + err)
        self.assertEqual(written["fingerprint"]["contexts"], sorted(CONTEXTS))

    def test_write_and_check_pass_against_the_same_config(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fingerprint.json"
            write_code, out, err = self.run_main(self.write_args(path))
            self.assertEqual(write_code, 0, out + err)
            check_code, out, err = self.run_main(self.check_args(path))
        self.assertEqual(check_code, 0, out + err)

    def test_write_is_incomplete_when_the_config_is_absent(self):
        missing = self.fixture_dir / "absent-required-contexts.json"
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fingerprint.json"
            code, out, err = self.run_main(self.write_args(path, missing))
            written = path.exists()
        self.assertEqual(code, 2, out + err)
        self.assertFalse(written)
        self.assertIn("INCOMPLETE:", err)
        self.assertIn(str(missing), err)
        self.assertIn("is missing", err)
        self.assertNotIn("PROTECTION FINGERPRINT: full baseline written", out)

    def test_summary_context_order_follows_fingerprint(self):
        reversed_summary = summary_payload()
        reversed_summary["protection"]["required_status_checks"]["contexts"] = list(
            reversed(CONTEXTS)
        )
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fingerprint.json"
            args = [
                "--endpoint", "full", "--write", "--fingerprint", str(path),
                "--experiment-pr", EXPERIMENT["pr"],
                "--experiment-head", EXPERIMENT["head"],
                "--experiment-run", EXPERIMENT["run"],
                "--experiment-date", EXPERIMENT["date"],
            ]
            code, out, err = self.run_main(
                args,
                summary_fetcher=lambda repo, branch, token: reversed_summary,
            )
            written = json.loads(path.read_text())
        self.assertEqual(code, 0, out + err)
        self.assertEqual(
            written["summary_fingerprint"]["contexts"],
            written["fingerprint"]["contexts"],
        )
        self.assertEqual(
            set(written["summary_fingerprint"]["contexts"]),
            set(written["fingerprint"]["contexts"]),
        )

    def test_context_normalization_applies_to_summary(self):
        shuffled = summary_payload()
        shuffled["protection"]["required_status_checks"]["contexts"] = list(reversed(CONTEXTS))
        self.assertEqual(
            checker.extract_summary_fingerprint(shuffled)["contexts"],
            sorted(CONTEXTS),
        )

    def test_auto_full_success_does_not_call_summary(self):
        calls = []
        def full(repo, branch, token):
            calls.append("full")
            return self.live_payload
        def summary(repo, branch, token):
            calls.append("summary")
            return self.live_summary_payload
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "baseline.json"
            self.make_baseline(path)
            code, _, _ = self.run_main(
                ["--fingerprint", str(path)],
                fetcher=full, summary_fetcher=summary,
            )
        self.assertEqual(code, 0)
        self.assertEqual(calls, ["full"])

    def test_current_required_context_inventory_matches_full_baseline(self):
        root = Path(__file__).resolve().parents[2]
        baseline = json.loads(
            (root / "scripts/ci/baselines/protection-fingerprint.json").read_text()
        )
        active = checker.load_active_required_contexts(
            root / "scripts/ci/config/main-required-contexts.json"
        )
        # Six contexts since #2633 added rt-gates and crate-layering to the
        # inventory and to branch protection; the pin was left at the prior four.
        self.assertEqual(len(active), 6)
        self.assertEqual(set(active), set(baseline["fingerprint"]["contexts"]))
        self.assertEqual(set(active), set(baseline["summary_fingerprint"]["contexts"]))

    def test_missing_required_context_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            required = Path(directory) / "required.json"
            required.write_text(json.dumps({
                "schema_version": "1",
                "inventories": [{
                    "effective_from": "2020-01-01T00:00:00Z",
                    "effective_until": None,
                    "source": "test",
                    "contexts": CONTEXTS,
                }],
            }))
            baseline = Path(directory) / "baseline.json"
            self.make_baseline(baseline)
            for context in CONTEXTS:
                live = payload()
                live["required_status_checks"]["contexts"] = [
                    item for item in CONTEXTS if item != context
                ]
                code, _, _ = self.run_main(
                    ["--fingerprint", str(baseline), "--required-contexts", str(required)],
                    fetcher=lambda repo, branch, token, p=live: p,
                )
                self.assertEqual(code, 1, context)

    def test_extra_context_is_not_silently_accepted(self):
        live = payload()
        live["required_status_checks"]["contexts"] = CONTEXTS + ["unexpected context"]
        with tempfile.TemporaryDirectory() as directory:
            required = Path(directory) / "required.json"
            required.write_text(json.dumps({
                "schema_version": "1",
                "inventories": [{
                    "effective_from": "2020-01-01T00:00:00Z",
                    "effective_until": None,
                    "source": "test",
                    "contexts": CONTEXTS,
                }],
            }))
            baseline = Path(directory) / "baseline.json"
            self.make_baseline(baseline)
            code, out, _ = self.run_main(
                ["--fingerprint", str(baseline), "--required-contexts", str(required)],
                fetcher=lambda repo, branch, token: live,
            )
        self.assertEqual(code, 1)
        self.assertIn("POLICY_VIOLATION", out)

    def test_duplicate_context_is_incomplete(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "required.json"
            path.write_text(json.dumps({
                "schema_version": "1",
                "inventories": [{
                    "effective_from": "2020-01-01T00:00:00Z",
                    "effective_until": None,
                    "source": "test",
                    "contexts": CONTEXTS + [CONTEXTS[0]],
                }],
            }))
            with self.assertRaises(checker.IncompleteError):
                checker.load_active_required_contexts(path)

    def test_empty_context_is_incomplete(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "required.json"
            path.write_text(json.dumps({
                "schema_version": "1",
                "inventories": [{
                    "effective_from": "2020-01-01T00:00:00Z",
                    "effective_until": None,
                    "source": "test",
                    "contexts": CONTEXTS + [""],
                }],
            }))
            with self.assertRaises(checker.IncompleteError):
                checker.load_active_required_contexts(path)

    def test_strict_false_is_not_a_policy_violation(self):
        # strict is tracked by the baseline comparison, not required as a policy
        # (PR-GOVERNANCE-001 §4: requiresStrictStatusChecks=false).
        live = payload()
        live["required_status_checks"]["strict"] = False
        doc = baseline_document()
        doc["fingerprint"]["strict"] = False
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "baseline.json"
            path.write_text(json.dumps(doc))
            code, out, _ = self.run_main(
                ["--fingerprint", str(path)],
                fetcher=lambda repo, branch, token: live,
            )
        self.assertEqual(code, 0)
        self.assertNotIn("POLICY_VIOLATION", out)

    def test_strict_true_to_false_is_loosened_without_policy_violation(self):
        live = payload()
        live["required_status_checks"]["strict"] = False
        doc = baseline_document()
        doc["fingerprint"]["strict"] = True
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "baseline.json"
            path.write_text(json.dumps(doc))
            code, out, _ = self.run_main(
                ["--fingerprint", str(path)],
                fetcher=lambda repo, branch, token: live,
            )
        self.assertEqual(code, 1)
        self.assertIn("DIRECTION=LOOSENED", out)
        self.assertNotIn("POLICY_VIOLATION", out)

    def test_enforce_admins_false_fails_even_when_baseline_false(self):
        live = payload()
        live["enforce_admins"]["enabled"] = False
        doc = baseline_document()
        doc["fingerprint"]["enforce_admins"] = False
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "baseline.json"
            path.write_text(json.dumps(doc))
            code, out, _ = self.run_main(
                ["--fingerprint", str(path)],
                fetcher=lambda repo, branch, token: live,
            )
        self.assertEqual(code, 1)
        self.assertIn("POLICY_VIOLATION: live enforce_admins must be True", out)

    def test_recorded_enforce_admins_false_fails_when_live_true(self):
        doc = baseline_document()
        doc["fingerprint"]["enforce_admins"] = False
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "baseline.json"
            path.write_text(json.dumps(doc))
            code, out, _ = self.run_main(["--fingerprint", str(path)])
        self.assertEqual(code, 1)
        self.assertIn("POLICY_VIOLATION: recorded enforce_admins must be True", out)

    def test_strict_or_admins_missing_or_non_boolean_is_incomplete(self):
        for field in ("strict", "enforce_admins"):
            for value in (None, "true", 1):
                live = payload()
                if field == "strict":
                    target = live["required_status_checks"]
                    key = "strict"
                else:
                    target = live["enforce_admins"]
                    key = "enabled"
                if value is None:
                    target.pop(key, None)
                else:
                    target[key] = value
                with self.subTest(field=field, value=value):
                    with self.assertRaises(checker.IncompleteError):
                        checker.extract_fingerprint(live)

    def test_summary_22_vs_inventory_23_is_incomplete(self):
        self.assertEqual(len(CONTEXTS), 23)
        summary = summary_payload()
        summary["protection"]["required_status_checks"]["contexts"] = CONTEXTS[:-1]
        self.assertEqual(
            len(summary["protection"]["required_status_checks"]["contexts"]), 22
        )
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "baseline.json"
            self.make_baseline(path)
            code, out, _ = self.run_main(
                ["--fingerprint", str(path), "--endpoint", "summary"],
                fetcher=None,
                summary_fetcher=lambda repo, branch, token: summary,
            )
        self.assertEqual(code, 2)
        self.assertIn("FIELD contexts:", out)
        self.assertIn("DIRECTION=LOOSENED", out)

    def test_summary_never_claims_strict_or_admin_enforcement(self):
        sp = summary_payload()
        sp["protection"]["required_status_checks"]["contexts"] = CONTEXTS
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "baseline.json"
            self.make_baseline(path)
            code, out, _ = self.run_main(
                ["--fingerprint", str(path), "--endpoint", "summary"],
                fetcher=None,
                summary_fetcher=lambda repo, branch, token: sp,
            )
        self.assertEqual(code, 2)
        self.assertIn("UNVERIFIABLE strict", out)
        self.assertIn("UNVERIFIABLE enforce_admins", out)

    def test_inventory_no_active_entry_and_overlapping_entries_fail_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "required.json"
            entry = {
                "effective_from": "2000-01-01T00:00:00Z",
                "effective_until": "2001-01-01T00:00:00Z",
                "source": "test",
                "contexts": CONTEXTS,
            }
            path.write_text(json.dumps({
                "schema_version": "1",
                "inventories": [entry],
            }))
            with self.assertRaises(checker.IncompleteError):
                checker.load_active_required_contexts(path)
            first_active = dict(entry, effective_until=None)
            overlap = dict(entry)
            overlap["effective_from"] = "2000-06-01T00:00:00Z"
            overlap["effective_until"] = None
            path.write_text(json.dumps({
                "schema_version": "1",
                "inventories": [first_active, overlap],
            }))
            with self.assertRaises(checker.IncompleteError):
                checker.load_active_required_contexts(path)

    def test_baseline_contexts_mutated_to_match_weak_live_policy_still_fail(self):
        live = payload()
        live["required_status_checks"]["contexts"] = CONTEXTS[:-1]
        doc = baseline_document()
        doc["fingerprint"]["contexts"] = CONTEXTS[:-1]
        with tempfile.TemporaryDirectory() as directory:
            required = Path(directory) / "required.json"
            required.write_text(json.dumps({
                "schema_version": "1",
                "inventories": [{
                    "effective_from": "2020-01-01T00:00:00Z",
                    "effective_until": None,
                    "source": "test",
                    "contexts": CONTEXTS,
                }],
            }))
            path = Path(directory) / "baseline.json"
            path.write_text(json.dumps(doc))
            code, out, _ = self.run_main(
                ["--fingerprint", str(path), "--required-contexts", str(required)],
                fetcher=lambda repo, branch, token: live,
            )
        self.assertEqual(code, 1)
        self.assertIn("POLICY_VIOLATION", out)

    def test_checker_exit_1_and_exit_2_are_preserved_by_workflow_contract(self):
        root = Path(__file__).resolve().parents[2]
        workflow = (root / ".github/workflows/protection-fingerprint.yml").read_text()
        self.assertIn('exit "$checker_status"', workflow)
        self.assertIn('"$checker_status" -eq 2', workflow)
        self.assertIn("::error::", workflow)


if __name__ == "__main__":
    unittest.main()
