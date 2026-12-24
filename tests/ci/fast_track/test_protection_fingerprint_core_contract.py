"""Contract and boundary tests for scripts/ci/_protection_fingerprint_core.py (stdlib-only)."""

from __future__ import annotations

import contextlib
from datetime import datetime, timezone
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.ci import _protection_fingerprint_core as pfc


def _sample_full_payload(contexts: list[str] | None = None) -> dict[str, object]:
    return {
        "required_status_checks": {
            "strict": False,
            "contexts": contexts if contexts is not None else ["gate-b", "gate-a"],
        },
        "required_signatures": {"enabled": True},
        "enforce_admins": {"enabled": True},
        "required_linear_history": {"enabled": True},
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


def _sample_summary_payload(contexts: list[str] | None = None) -> dict[str, object]:
    return {
        "protection": {
            "enabled": True,
            "required_status_checks": {
                "contexts": contexts if contexts is not None else ["gate-a", "gate-b"],
                "enforcement_level": "everyone",
            },
        }
    }


def _sample_experiment() -> dict[str, str]:
    return {
        "pr": "#4771",
        "head": "a" * 40,
        "run": "12345",
        "date": "2026-12-24",
    }


class TestActiveRequiredContextsInventory(unittest.TestCase):
    def test_loads_single_active_window_and_enforces_boundaries(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Path(tmp) / "contexts.json"
            cfg.write_text(
                json.dumps(
                    {
                        "schema_version": "1",
                        "inventories": [
                            {
                                "effective_from": "2026-01-01T00:00:00Z",
                                "effective_until": "2026-06-01T00:00:00Z",
                                "source": "PR #1",
                                "contexts": ["old-gate"],
                            },
                            {
                                "effective_from": "2026-06-01T00:00:00Z",
                                "effective_until": None,
                                "source": "PR #2",
                                "contexts": ["gate-b", "gate-a"],
                            },
                        ],
                    }
                ),
                encoding="utf-8",
            )
            # Exclusive upper bound / inclusive lower bound at exact boundary
            at_boundary = datetime(2026, 6, 1, 0, 0, 0, tzinfo=timezone.utc)
            self.assertEqual(
                pfc.load_active_required_contexts(cfg, at=at_boundary),
                ["gate-a", "gate-b"],
            )
            before_all = datetime(2025, 12, 31, 23, 59, 59, tzinfo=timezone.utc)
            with self.assertRaisesRegex(pfc.IncompleteError, "found 0"):
                pfc.load_active_required_contexts(cfg, at=before_all)

            with self.assertRaisesRegex(pfc.IncompleteError, "timezone-aware"):
                pfc.load_active_required_contexts(cfg, at=datetime(2026, 6, 1, 0, 0, 0))

    def test_rejects_overlapping_windows_non_utc_and_bad_schema(self) -> None:
        with self.assertRaisesRegex(pfc.IncompleteError, "must use UTC"):
            pfc._parse_utc_timestamp("2026-12-24T08:00:00+08:00", "effective_from")

        with tempfile.TemporaryDirectory() as tmp:
            overlap = Path(tmp) / "overlap.json"
            overlap.write_text(
                json.dumps(
                    {
                        "schema_version": "1",
                        "inventories": [
                            {
                                "effective_from": "2026-01-01T00:00:00Z",
                                "effective_until": None,
                                "source": "A",
                                "contexts": ["c1"],
                            },
                            {
                                "effective_from": "2026-02-01T00:00:00Z",
                                "effective_until": None,
                                "source": "B",
                                "contexts": ["c2"],
                            },
                        ],
                    }
                ),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(pfc.IncompleteError, "found 2"):
                pfc.load_active_required_contexts(
                    overlap, at=datetime(2026, 3, 1, tzinfo=timezone.utc)
                )

            bad_schema = Path(tmp) / "bad.json"
            bad_schema.write_text(json.dumps({"schema_version": "2"}), encoding="utf-8")
            with self.assertRaisesRegex(pfc.IncompleteError, "schema_version must be '1'"):
                pfc.load_active_required_contexts(bad_schema)


class TestExtractionValidationAndPolicyInvariants(unittest.TestCase):
    def test_validate_bool_and_normalize_contexts(self) -> None:
        self.assertIs(pfc.validate_bool(True, "f"), True)
        with self.assertRaisesRegex(pfc.IncompleteError, "must be a boolean"):
            pfc.validate_bool(1, "f")
        self.assertEqual(pfc.normalize_contexts(["b", "a"], "c"), ["a", "b"])
        with self.assertRaisesRegex(pfc.IncompleteError, "duplicates"):
            pfc.normalize_contexts(["a", "a"], "c")
        with self.assertRaisesRegex(pfc.IncompleteError, "non-empty strings"):
            pfc.normalize_contexts(["a", ""], "c")

    def test_extract_full_summary_and_graphql_fingerprints(self) -> None:
        fp = pfc.extract_fingerprint(_sample_full_payload())
        self.assertEqual(set(fp.keys()), set(pfc.FINGERPRINT_FIELDS))
        self.assertEqual(fp["contexts"], ["gate-a", "gate-b"])

        summary = pfc.extract_summary_fingerprint(_sample_summary_payload())
        self.assertEqual(set(summary.keys()), set(pfc.SUMMARY_FIELDS))
        self.assertEqual(summary["enforcement_level"], "everyone")

        gql = pfc.extract_graphql_fingerprint(
            {
                "requiresStrictStatusChecks": False,
                "requiredStatusCheckContexts": ["gate-b", "gate-a"],
                "isAdminEnforced": True,
                "requiresConversationResolution": True,
                "requiresApprovingReviews": True,
            }
        )
        self.assertEqual(gql["contexts"], ["gate-a", "gate-b"])
        self.assertIs(gql["enforce_admins"], True)
        self.assertIsNone(gql["lock_branch"])

        with self.assertRaisesRegex(pfc.IncompleteError, "unknown enforcement_level"):
            bad_sum = _sample_summary_payload()
            bad_sum["protection"]["required_status_checks"]["enforcement_level"] = "invalid"  # type: ignore[index]
            pfc.extract_summary_fingerprint(bad_sum)

        with self.assertRaisesRegex(pfc.IncompleteError, "is missing"):
            pfc.extract_graphql_fingerprint({"requiresStrictStatusChecks": True})

    def test_check_policy_invariants_detects_admin_and_context_violations(self) -> None:
        fp = pfc.extract_fingerprint(_sample_full_payload())
        self.assertEqual(
            pfc.check_policy_invariants(fp, fp, inventory_contexts=["gate-a", "gate-b"]),
            [],
        )
        broken_live = {**fp, "enforce_admins": False, "contexts": ["gate-a", "extra"]}
        violations = pfc.check_policy_invariants(
            fp, broken_live, inventory_contexts=["gate-a", "gate-b"]
        )
        self.assertEqual(len(violations), 2)
        self.assertTrue(any("live enforce_admins must be True" in v for v in violations))
        self.assertTrue(any("missing=['gate-b'], extra=['extra']" in v for v in violations))


class TestClassifiersReconciliationAndCompare(unittest.TestCase):
    def test_direction_classifiers(self) -> None:
        self.assertEqual(pfc.classify_boolean("enforce_admins", False, True), "TIGHTENED")
        self.assertEqual(pfc.classify_boolean("enforce_admins", True, False), "LOOSENED")
        self.assertEqual(pfc.classify_boolean("allow_force_pushes", True, False), "TIGHTENED")
        self.assertEqual(pfc.classify_boolean("allow_force_pushes", False, True), "LOOSENED")

        self.assertEqual(pfc.classify_contexts(["a"], ["a", "b"]), "TIGHTENED")
        self.assertEqual(pfc.classify_contexts(["a", "b"], ["a", "c"]), "LOOSENED")
        self.assertEqual(pfc.classify_enforcement("non_admins", "everyone"), "TIGHTENED")
        self.assertEqual(pfc.classify_enforcement("everyone", "off"), "LOOSENED")

        self.assertEqual(pfc.classify_reviews(None, True), "TIGHTENED")
        self.assertEqual(pfc.classify_reviews(None, False), "UNCHANGED")
        self.assertEqual(
            pfc.classify_reviews({"required_approving_review_count": 1}, False),
            "LOOSENED",
        )
        self.assertEqual(
            pfc.classify_reviews(
                {"required_approving_review_count": 1},
                {"required_approving_review_count": 2},
            ),
            "TIGHTENED",
        )
        with self.assertRaisesRegex(pfc.IncompleteError, "no direction rule"):
            pfc.classify_field("unknown_field", True, False)

    def test_baseline_write_reconciliation_and_partial_section_update(self) -> None:
        fp = pfc.extract_fingerprint(_sample_full_payload())
        summary = pfc.extract_summary_fingerprint(_sample_summary_payload())
        exp = _sample_experiment()

        # Self-contradictory summary vs full contexts fails closed
        bad_summary = {**summary, "contexts": ["gate-a"]}
        with self.assertRaisesRegex(pfc.IncompleteError, "self-contradictory baseline"):
            pfc.reconcile_summary_contexts(fp, bad_summary)

        with tempfile.TemporaryDirectory() as tmp:
            cfg = Path(tmp) / "required.json"
            cfg.write_text(
                json.dumps(
                    {
                        "schema_version": "1",
                        "inventories": [
                            {
                                "effective_from": "2026-01-01T00:00:00Z",
                                "effective_until": None,
                                "source": "SSOT",
                                "contexts": ["gate-a", "gate-b"],
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            baseline_path = Path(tmp) / "baseline.json"
            pfc.write_baseline(baseline_path, fp, exp, summary, required_contexts_config=cfg)
            loaded = pfc.load_baseline_document(baseline_path)
            self.assertEqual(loaded["fingerprint"], fp)
            self.assertEqual(loaded["summary_fingerprint"], summary)

            # Partial update preserving fingerprint while tightening enforcement_level
            updated_summary = {**summary, "enforcement_level": "non_admins"}
            pfc.write_baseline_section(
                baseline_path, "summary_fingerprint", updated_summary, exp, cfg
            )
            reloaded = pfc.load_baseline_document(baseline_path)
            self.assertEqual(reloaded["summary_fingerprint"]["enforcement_level"], "non_admins")
            self.assertEqual(reloaded["fingerprint"], fp)

            # Config mismatch fails closed
            drifted_fp = {**fp, "contexts": ["gate-a"]}
            with self.assertRaisesRegex(pfc.IncompleteError, "contradicts the required-contexts"):
                pfc.reconcile_with_required_contexts_config(drifted_fp["contexts"], cfg)

    def test_compare_and_compare_summary_counts(self) -> None:
        recorded = pfc.extract_fingerprint(_sample_full_payload())
        live = {
            **recorded,
            "strict": True,  # TIGHTENED
            "enforce_admins": False,  # LOOSENED
        }
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            counts = pfc.compare(
                recorded,
                live,
                unverifiable=frozenset({"lock_branch"}),
            )
        self.assertEqual(counts, (2, 1, 1))
        self.assertIn("UNVERIFIABLE lock_branch", buf.getvalue())

        rec_sum = pfc.extract_summary_fingerprint(_sample_summary_payload())
        live_sum = {**rec_sum, "enforcement_level": "non_admins"}
        buf2 = io.StringIO()
        with contextlib.redirect_stdout(buf2):
            sum_counts = pfc.compare_summary(rec_sum, live_sum, degraded=True)
        self.assertEqual(sum_counts, (1, 1, 0))
        self.assertIn("DEGRADED", buf2.getvalue())


if __name__ == "__main__":
    unittest.main()
