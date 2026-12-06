from __future__ import annotations

import hashlib
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from aimba_fingerprint_v1 import (
    MAX_SAFE_INTEGER,
    MIN_SAFE_INTEGER,
    AuthHandle,
    IncompleteError,
    canonicalize_jcs,
    compute_evidence_digest,
    compute_protection_fingerprint,
    loads_strict_json,
    normalize_protection_snapshot,
    resolve_bypass_actor,
    validate_evidence_v1,
    verify_same_auth_handle,
)


def _make_valid_live_evidence() -> dict:
    handle = AuthHandle("secret-token-value", "oah-bot", 12345, "pat")
    snapshot = {
        "checks": [{"context": "ci/build", "app_id": 1}],
        "contexts": ["ci/build"],
        "bypass_actors": [
            {"actor_type": "OrganizationAdmin", "actor_id": 1, "bypass_mode": "exempt"}
        ],
        "rulesets": [
            {
                "ruleset_id": 10,
                "rules": [{"type": "pull_request", "parameters": {"required_approving_review_count": 2}}],
            }
        ],
    }
    fp = compute_protection_fingerprint(snapshot)
    ev = {
        "schema_version": "AIMBA-EV-V1",
        "target_commit_sha": "a" * 40,
        "verification_id": "V12",
        "verification_layer": "LIVE-VERIFY",
        "result": "LIVE_PASS",
        "observed_at": "2026-12-05T10:00:00Z",
        "protection_fingerprint": fp,
        "protection_observed_at": "2026-12-05T09:59:59Z",
        "observed_protection_scope": {
            "classic_protection_url": "https://api.github.com/repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection",
            "ruleset_ids": [10],
            "target_ref": "refs/heads/main",
        },
        "observed_executor_identity": handle.to_executor_identity(),
    }
    ev["evidence_digest"] = compute_evidence_digest(ev)
    return ev


def _make_valid_non_live_evidence() -> dict:
    ev = {
        "schema_version": "AIMBA-EV-V1",
        "target_commit_sha": "b" * 40,
        "verification_id": "V01",
        "verification_layer": "LOCAL-FAST",
        "result": "LOCAL_PASS",
        "observed_at": "2026-12-05T10:00:00Z",
    }
    ev["evidence_digest"] = compute_evidence_digest(ev)
    return ev


class TestJCSCanonicalization(unittest.TestCase):
    def test_utf16_key_ordering_bmp_vs_supplementary(self) -> None:
        obj = {"\uffff": 1, "\U00010000": 2, "a": 3, "\ue000": 4}
        jcs_bytes = canonicalize_jcs(obj)
        expected = '{"a":3,"\U00010000":2,"\ue000":4,"\uffff":1}'.encode("utf-8")
        self.assertEqual(jcs_bytes, expected)
        self.assertFalse(jcs_bytes.startswith(b"\xef\xbb\xbf"))

    def test_safe_integer_boundaries(self) -> None:
        self.assertEqual(MAX_SAFE_INTEGER, 2**53 - 1)
        self.assertEqual(MIN_SAFE_INTEGER, -(2**53 - 1))
        self.assertEqual(canonicalize_jcs({"n": 2**53 - 1}), b'{"n":9007199254740991}')
        self.assertEqual(canonicalize_jcs({"n": -(2**53 - 1)}), b'{"n":-9007199254740991}')
        for bad in (2**53, 2**53 + 1, -(2**53), -(2**53 + 1)):
            with self.assertRaises(IncompleteError):
                canonicalize_jcs({"n": bad})
            with self.assertRaises(IncompleteError):
                loads_strict_json(f'{{"n": {bad}}}')

    def test_reject_floats_negative_zero_non_finite_and_surrogates(self) -> None:
        for bad_val in (0.0, -0.0, 1.5, float("nan"), float("inf"), float("-inf")):
            with self.assertRaises(IncompleteError):
                canonicalize_jcs(bad_val)
        for bad_json in ('{"x": -0}', '{"x": 1.0}', '{"x": 1e2}', '{"x": NaN}', '{"x": Infinity}'):
            with self.assertRaises(IncompleteError):
                loads_strict_json(bad_json)
        with self.assertRaises(IncompleteError):
            canonicalize_jcs({"bad\ud800": 1})
        with self.assertRaises(IncompleteError):
            canonicalize_jcs({"k": "lone\udfff"})


class TestDuplicateJSONKeyInterception(unittest.TestCase):
    def test_top_level_and_nested_duplicate_key_rejected(self) -> None:
        with self.assertRaises(IncompleteError):
            loads_strict_json('{"a": 1, "a": 2}')
        with self.assertRaises(IncompleteError):
            loads_strict_json('{"outer": {"inner": [1, {"dup": true, "dup": false}]}}')


class TestBusinessArraysAndConflicts(unittest.TestCase):
    def test_checks_and_contexts_and_entities(self) -> None:
        snap = normalize_protection_snapshot(
            {
                "checks": [
                    {"context": "lint", "app_id": 2},
                    {"context": "build", "app_id": None},
                    {"context": "build", "app_id": 1},
                ],
                "contexts": ["b", "a", "b"],
            }
        )
        self.assertEqual(snap["contexts"], ["a", "b"])
        self.assertEqual([c["context"] for c in snap["checks"]], ["build", "build", "lint"])
        with self.assertRaises(IncompleteError):
            normalize_protection_snapshot({"checks": [{"context": "build", "app_id": 1}, {"context": "build", "app_id": 1}]})
        for field in ("users", "teams", "apps"):
            with self.assertRaises(IncompleteError):
                normalize_protection_snapshot({field: [{"id": 10}, {"id": 10}]})

    def test_bypass_actors_all_types_modes_and_conflicts(self) -> None:
        valid_actors = [
            {"actor_type": "Integration", "actor_id": 1, "bypass_mode": "always"},
            {"actor_type": "OrganizationAdmin", "actor_id": 2, "bypass_mode": "exempt"},
            {"actor_type": "RepositoryRole", "actor_id": 5, "bypass_mode": "pull_request"},
            {"actor_type": "Team", "actor_id": 99, "bypass_mode": "always"},
            {"actor_type": "DeployKey", "actor_id": 77, "bypass_mode": "exempt"},
            {"actor_type": "User", "actor_id": 88, "bypass_mode": "pull_request"},
        ]
        self.assertEqual(len(normalize_protection_snapshot({"bypass_actors": valid_actors})["bypass_actors"]), 6)
        with self.assertRaises(IncompleteError):
            normalize_protection_snapshot({"bypass_actors": [{"actor_type": "OrganizationAdmin", "actor_id": 2, "bypass_mode": "always"}, {"actor_type": "OrganizationAdmin", "actor_id": 2, "bypass_mode": "exempt"}]})
        with self.assertRaises(IncompleteError):
            normalize_protection_snapshot({"bypass_actors": [{"actor_type": "User", "actor_id": 88, "bypass_mode": "always"}, {"actor_type": "User", "actor_id": 88, "bypass_mode": "always"}]})

    def test_duplicate_ruleset_id_and_duplicate_rule_rejected(self) -> None:
        with self.assertRaises(IncompleteError):
            normalize_protection_snapshot({"rulesets": [{"ruleset_id": 1, "rules": []}, {"ruleset_id": 1, "rules": []}]})
        with self.assertRaises(IncompleteError):
            normalize_protection_snapshot({"rulesets": [{"ruleset_id": 1, "rules": [{"type": "pull_request", "parameters": {"a": 1, "b": 2}}, {"type": "pull_request", "parameters": {"b": 2, "a": 1}}]}]})


class TestEvidenceSchemaAndEightInvalidationCounterexamples(unittest.TestCase):
    def test_valid_live_and_non_live_evidence(self) -> None:
        live_ev = _make_valid_live_evidence()
        self.assertEqual(validate_evidence_v1(json.dumps(live_ev))["evidence_digest"], live_ev["evidence_digest"])
        non_live_ev = _make_valid_non_live_evidence()
        self.assertEqual(validate_evidence_v1(json.dumps(non_live_ev))["evidence_digest"], non_live_ev["evidence_digest"])

    def test_invalidation_1_evidence_digest_mismatch(self) -> None:
        ev = _make_valid_live_evidence()
        ev["result"] = "INCOMPLETE"
        with self.assertRaises(IncompleteError):
            validate_evidence_v1(ev)

    def test_invalidation_2_auth_handle_mismatch_between_git_and_api(self) -> None:
        h_git = AuthHandle("same-raw-token", "oah-bot", 101, "pat")
        h_api = AuthHandle("same-raw-token", "oah-bot", 101, "pat")
        self.assertNotEqual(h_git.credential_instance_id, h_api.credential_instance_id)
        self.assertNotIn("same-raw-token", repr(h_git))
        self.assertNotIn(hashlib.sha256(b"same-raw-token").hexdigest(), json.dumps(h_git.to_executor_identity()))
        self.assertEqual(verify_same_auth_handle(h_git, h_git), h_git.credential_instance_id)
        with self.assertRaises(IncompleteError):
            verify_same_auth_handle(h_git, h_api)

    def test_invalidation_3_unobservable_or_unknown_bypass_actor(self) -> None:
        for bad_actor in (
            {"actor_type": "OrganizationAdmin", "actor_id": None, "bypass_mode": "exempt"},
            {"actor_type": "GhostActor", "actor_id": 1, "bypass_mode": "always"},
            {"actor_type": "User", "actor_id": 1, "bypass_mode": "bypass_all"},
        ):
            with self.assertRaises(IncompleteError):
                resolve_bypass_actor(bad_actor)

    def test_invalidation_4_deploy_key_with_pull_request_mode(self) -> None:
        with self.assertRaises(IncompleteError):
            resolve_bypass_actor({"actor_type": "DeployKey", "actor_id": 55, "bypass_mode": "pull_request"})

    def test_invalidation_5_non_live_layer_contains_live_fields(self) -> None:
        ev = _make_valid_non_live_evidence()
        ev["protection_fingerprint"] = "0" * 64
        ev["evidence_digest"] = compute_evidence_digest(ev)
        with self.assertRaises(IncompleteError):
            validate_evidence_v1(ev)

    def test_invalidation_6_live_layer_missing_required_live_field(self) -> None:
        ev = _make_valid_live_evidence()
        del ev["observed_executor_identity"]
        ev["evidence_digest"] = compute_evidence_digest(ev)
        with self.assertRaises(IncompleteError):
            validate_evidence_v1(ev)

    def test_invalidation_7_closed_schema_extra_nested_field_or_dup_key(self) -> None:
        ev = _make_valid_live_evidence()
        ev["observed_protection_scope"]["extra_unclosed"] = "nope"
        ev["evidence_digest"] = compute_evidence_digest(ev)
        with self.assertRaises(IncompleteError):
            validate_evidence_v1(ev)
        raw_with_dup = json.dumps(_make_valid_live_evidence()).replace('"result": "LIVE_PASS"', '"result": "LIVE_PASS", "result": "INCOMPLETE"')
        with self.assertRaises(IncompleteError):
            validate_evidence_v1(raw_with_dup)

    def test_invalidation_8_bad_schema_version_or_unsafe_integer(self) -> None:
        ev = _make_valid_live_evidence()
        ev["schema_version"] = "AIMBA-EV-V2"
        ev["evidence_digest"] = compute_evidence_digest(ev)
        with self.assertRaises(IncompleteError):
            validate_evidence_v1(ev)
        ev_bad_int = _make_valid_live_evidence()
        ev_bad_int["observed_executor_identity"]["actor_id"] = 2**53
        with self.assertRaises(IncompleteError):
            validate_evidence_v1(ev_bad_int)


if __name__ == "__main__":
    unittest.main()
