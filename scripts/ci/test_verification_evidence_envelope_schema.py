#!/usr/bin/env python3
"""Positive and negative regression tests for verification-evidence-envelope.schema.yaml."""

from __future__ import annotations

import copy
import unittest

from scripts.ci.validate_verification_evidence_envelope import (
    DEFAULT_SCHEMA_PATH,
    load_schema,
    validate_envelope,
)

SHA_A = "a" * 40
SHA_B = "b" * 40
SHA_SPEC = "c" * 40
DIGEST_64 = "0" * 64


def make_valid_pass_envelope(proof_depth: str = "TESTED") -> dict:
    env = {
        "dsse_envelope": {
            "envelope_version": "DSSE-v1",
            "payloadType": "application/vnd.in-toto+json",
            "payload": "e30=",
            "canonicalization": "RFC-8785-JCS",
            "signatures": [{"keyid": "key-1", "alg": "Ed25519", "sig": "c2ln"}],
        },
        "statement": {
            "_type": "https://in-toto.io/Statement/v1",
            "subject": [{"name": "aimba-core", "digest": {"gitCommit": SHA_A, "sha256": DIGEST_64}}],
            "predicateType": "https://slsa.dev/spec/v1.0/provenance",
            "predicate": {
                "buildDefinition": {"buildType": "https://aimba.dev/layer12/v1", "externalParameters": {}},
                "runDetails": {
                    "builder": {"id": "https://aimba.dev/builder/ci"},
                    "metadata": {
                        "invocationId": "inv-001",
                        "startedOn": "2026-12-16T00:00:00Z",
                        "finishedOn": "2026-12-16T00:01:00Z",
                    },
                },
                "layer12_evidence": {
                    "subject_commit_sha": SHA_A,
                    "spec_commit_sha": SHA_SPEC,
                    "target_invariants": ["I-01", "I-22"],
                    "axis_verdicts": {
                        "axis_1_spec_readiness": "DESIGN_FROZEN" if proof_depth == "PROVEN" else "TO_VALIDATE",
                        "axis_2_execution_integrity": "PASS",
                        "axis_3_proof_depth": proof_depth,
                    },
                    "anti_vacuous_checks": {
                        "AV-01_nonzero_executed_tests": True,
                        "AV-02_zero_skipped_tests": True,
                        "AV-03_exact_40hex_commit_sha": True,
                        "AV-04_assertions_negative_and_reachability_witnesses": True,
                        "AV-05_no_production_boundary_bypass": True,
                        "AV-06_spec_commit_sha_fresh": True,
                    },
                    "execution_metrics": {
                        "executed_test_count": 10,
                        "skipped_test_count": 0,
                        "assertion_count": 25,
                        "negative_witness_count": 4,
                        "reachability_witness_count": 2,
                        "production_boundary_bypass_detected": False,
                        "spec_sha_fresh": True,
                    },
                    "acceptance_envelope": {
                        "schema_version": "aimba.acceptance-envelope.v1",
                        "envelope_id": "ENV-20261216-abcdef01",
                        "gate_id": "GATE-GOV-ACC-04",
                        "subject_commit_sha": SHA_A,
                        "evaluated_artifact_digests": [{"path": "docs/spec.md", "sha256": DIGEST_64}],
                        "case_counts": {"total": 10, "executed": 10, "passed": 10, "failed": 0, "skipped": 0},
                        "hardware_workload_profile": {
                            "profile_id": "hw-std-v1",
                            "hardware_spec": "8vCPU/16GB",
                            "workload_spec": "conformance-suite-v1",
                        },
                        "verifier_identity": "github-actions/aimba-ci",
                        "issued_at_utc": "2026-12-16T00:01:00Z",
                    },
                    "redaction_verified": True,
                },
            },
        },
    }
    if proof_depth in ("DST_CHECKED", "PROVEN"):
        env["statement"]["predicate"]["layer12_evidence"]["dst_simulation_ref"] = {
            "harness": "aimba-dst-v1",
            "seed_range": "0..999",
            "fault_profiles": ["crash-recovery"],
            "invariant_violation_count": 0,
            "reachability_witness_count": 3,
        }
    if proof_depth == "PROVEN":
        env["statement"]["predicate"]["layer12_evidence"]["formal_proof_ref"] = {
            "tool": "Quint",
            "spec_path": "specs/invariants.qnt",
            "spec_blob_sha": SHA_SPEC,
            "counterexample_count": 0,
            "reachability_properties_witnessed": 2,
        }
    return env


class VerificationEvidenceEnvelopeSchemaTests(unittest.TestCase):
    def test_schema_is_valid_draft_2020_12(self) -> None:
        schema = load_schema(DEFAULT_SCHEMA_PATH)
        self.assertEqual(schema["$schema"], "https://json-schema.org/draft/2020-12/schema")

    def test_valid_tested_dst_and_proven_envelopes(self) -> None:
        for depth in ("TESTED", "DST_CHECKED", "PROVEN"):
            with self.subTest(depth=depth):
                self.assertEqual(validate_envelope(make_valid_pass_envelope(depth)), [])

    def test_rejects_subject_gitcommit_mismatch_cfi_01(self) -> None:
        env = make_valid_pass_envelope("TESTED")
        env["statement"]["subject"][0]["digest"]["gitCommit"] = SHA_B
        errors = validate_envelope(env)
        self.assertTrue(any("CFI-01" in e for e in errors), errors)

    def test_rejects_acceptance_envelope_commit_sha_mismatch_cfi_02(self) -> None:
        env = make_valid_pass_envelope("TESTED")
        env["statement"]["predicate"]["layer12_evidence"]["acceptance_envelope"]["subject_commit_sha"] = SHA_B
        errors = validate_envelope(env)
        self.assertTrue(any("CFI-02" in e for e in errors), errors)

    def test_rejects_case_counts_arithmetic_mismatch_cfi_03(self) -> None:
        env = make_valid_pass_envelope("TESTED")
        env["statement"]["predicate"]["layer12_evidence"]["acceptance_envelope"]["case_counts"]["total"] = 12
        errors = validate_envelope(env)
        self.assertTrue(any("CFI-03" in e for e in errors), errors)

        env2 = make_valid_pass_envelope("TESTED")
        env2["statement"]["predicate"]["layer12_evidence"]["acceptance_envelope"]["case_counts"]["passed"] = 9
        errors2 = validate_envelope(env2)
        self.assertTrue(any("CFI-03" in e for e in errors2), errors2)

    def test_rejects_case_counts_vs_execution_metrics_mismatch_cfi_04(self) -> None:
        env = make_valid_pass_envelope("TESTED")
        env["statement"]["predicate"]["layer12_evidence"]["execution_metrics"]["executed_test_count"] = 8
        errors = validate_envelope(env)
        self.assertTrue(any("CFI-04" in e for e in errors), errors)

    def test_rejects_pass_with_zero_passed(self) -> None:
        env = make_valid_pass_envelope("TESTED")
        env["statement"]["predicate"]["layer12_evidence"]["acceptance_envelope"]["case_counts"]["passed"] = 0
        errors = validate_envelope(env)
        self.assertTrue(len(errors) >= 1, errors)

    def test_rejects_tested_without_pass(self) -> None:
        env = make_valid_pass_envelope("TESTED")
        l12 = env["statement"]["predicate"]["layer12_evidence"]
        l12["axis_verdicts"]["axis_2_execution_integrity"] = "NOT_RUN"
        l12["execution_metrics"]["executed_test_count"] = 0
        l12["acceptance_envelope"] = None
        errors = validate_envelope(env)
        self.assertTrue(len(errors) >= 1, errors)

    def test_rejects_dst_checked_without_dst_simulation_ref(self) -> None:
        env = make_valid_pass_envelope("DST_CHECKED")
        del env["statement"]["predicate"]["layer12_evidence"]["dst_simulation_ref"]
        errors = validate_envelope(env)
        self.assertTrue(len(errors) >= 1, errors)

    def test_rejects_proven_without_formal_proof_or_frozen_spec(self) -> None:
        env = make_valid_pass_envelope("PROVEN")
        env["statement"]["predicate"]["layer12_evidence"]["axis_verdicts"]["axis_1_spec_readiness"] = "TO_VALIDATE"
        self.assertTrue(len(validate_envelope(env)) >= 1)

        env2 = copy.deepcopy(make_valid_pass_envelope("PROVEN"))
        del env2["statement"]["predicate"]["layer12_evidence"]["formal_proof_ref"]
        self.assertTrue(len(validate_envelope(env2)) >= 1)


if __name__ == "__main__":
    unittest.main()
