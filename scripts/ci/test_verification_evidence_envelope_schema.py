#!/usr/bin/env python3
"""Positive and negative regression tests for verification-evidence-envelope.schema.yaml."""

from __future__ import annotations

import base64
import copy
import io
import json
import subprocess
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from scripts.ci.validate_verification_evidence_envelope import (
    DEFAULT_SCHEMA_PATH,
    canonicalize_jcs,
    dsse_pae,
    load_schema,
    main as validator_main,
    parse_envelope_str,
    sign_statement_dsse,
    validate_envelope,
)

SHA_A = "a" * 40
SHA_B = "b" * 40
SHA_SPEC = "c" * 40
DIGEST_64 = "0" * 64
KEY_ID = "aimba-ci-ed25519-test-key-1"

_TEST_PRIVATE_KEY = Ed25519PrivateKey.from_private_bytes(bytes(range(32)))
_TEST_PUBLIC_KEY = _TEST_PRIVATE_KEY.public_key()
_OTHER_PRIVATE_KEY = Ed25519PrivateKey.from_private_bytes(bytes(range(32, 64)))
TRUSTED_KEYS = {KEY_ID: _TEST_PUBLIC_KEY}


def resign_envelope(env: dict, *, private_key: Ed25519PrivateKey = _TEST_PRIVATE_KEY, keyid: str = KEY_ID, urlsafe: bool = False) -> dict:
    env["dsse_envelope"] = sign_statement_dsse(env["statement"], private_key, keyid, urlsafe=urlsafe)
    return env


def make_valid_pass_envelope(proof_depth: str = "TESTED", *, urlsafe: bool = False) -> dict:
    statement: dict = {
        "_type": "https://in-toto.io/Statement/v1",
        "subject": [{"name": "aimba-core", "digest": {"gitCommit": SHA_A, "sha256": DIGEST_64}}],
        "predicateType": "https://slsa.dev/spec/v1.0/provenance",
        "predicate": {
            "buildDefinition": {
                "buildType": "https://aimba.dev/layer12/v1",
                "externalParameters": {"git_commit_sha": SHA_A},
            },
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
    }
    if proof_depth in ("DST_CHECKED", "PROVEN"):
        statement["predicate"]["layer12_evidence"]["dst_simulation_ref"] = {
            "commit_sha": SHA_A,
            "harness": "aimba-dst-v1",
            "seed_range": "0..999",
            "fault_profiles": ["crash-recovery"],
            "invariant_violation_count": 0,
            "reachability_witness_count": 3,
        }
    if proof_depth == "PROVEN":
        statement["predicate"]["layer12_evidence"]["formal_proof_ref"] = {
            "tool": "Quint",
            "spec_path": "specs/invariants.qnt",
            "spec_blob_sha": SHA_SPEC,
            "counterexample_count": 0,
            "reachability_properties_witnessed": 2,
        }
    return {
        "dsse_envelope": sign_statement_dsse(statement, _TEST_PRIVATE_KEY, KEY_ID, urlsafe=urlsafe),
        "statement": statement,
    }


class VerificationEvidenceEnvelopeSchemaTests(unittest.TestCase):
    def test_schema_is_valid_draft_2020_12(self) -> None:
        schema = load_schema(DEFAULT_SCHEMA_PATH)
        self.assertEqual(schema["$schema"], "https://json-schema.org/draft/2020-12/schema")
        self.assertEqual(schema["schema_version"], "1.1.0")

    def test_valid_tested_dst_and_proven_envelopes_full_dsse(self) -> None:
        for depth in ("TESTED", "DST_CHECKED", "PROVEN"):
            for urlsafe in (False, True):
                with self.subTest(depth=depth, urlsafe=urlsafe):
                    env = make_valid_pass_envelope(depth, urlsafe=urlsafe)
                    self.assertEqual(
                        validate_envelope(
                            env,
                            trusted_keys=TRUSTED_KEYS,
                            expected_subject_commit_sha=SHA_A,
                            expected_spec_commit_sha=SHA_SPEC,
                            expected_spec_blob_sha=SHA_SPEC if depth == "PROVEN" else None,
                        ),
                        [],
                    )

    def test_rejects_placeholder_payload_and_sig_even_in_structure_only(self) -> None:
        env = make_valid_pass_envelope("TESTED")
        env["dsse_envelope"]["payload"] = "e30="
        env["dsse_envelope"]["signatures"][0]["sig"] = "c2ln"
        errors = validate_envelope(
            env,
            require_signature_verification=False,
            require_external_sha_binding=False,
        )
        self.assertTrue(any("DSSE-01" in e for e in errors), errors)
        self.assertTrue(any("DSSE-02" in e for e in errors), errors)

    def test_rejects_invalid_base64_payload_dsse_01(self) -> None:
        env = make_valid_pass_envelope("TESTED")
        env["dsse_envelope"]["payload"] = "!!!not-base64!!!"
        errors = validate_envelope(env, trusted_keys=TRUSTED_KEYS)
        self.assertTrue(any("DSSE-01" in e for e in errors), errors)

    def test_rejects_statement_payload_mismatch_and_non_jcs_payload_dsse_01(self) -> None:
        env = make_valid_pass_envelope("TESTED")
        env["statement"]["predicate"]["runDetails"]["metadata"]["invocationId"] = "inv-tampered"
        errors = validate_envelope(env, trusted_keys=TRUSTED_KEYS)
        self.assertTrue(any("DSSE-01" in e for e in errors), errors)

        env2 = make_valid_pass_envelope("TESTED")
        non_jcs = json.dumps(env2["statement"], indent=2).encode("utf-8")
        env2["dsse_envelope"]["payload"] = base64.b64encode(non_jcs).decode("ascii")
        pae = dsse_pae(env2["dsse_envelope"]["payloadType"], non_jcs)
        env2["dsse_envelope"]["signatures"][0]["sig"] = base64.b64encode(
            _TEST_PRIVATE_KEY.sign(pae)
        ).decode("ascii")
        errors2 = validate_envelope(env2, trusted_keys=TRUSTED_KEYS)
        self.assertTrue(any("DSSE-01" in e and "RFC 8785 JCS" in e for e in errors2), errors2)

    def test_rejects_tampered_signature_untrusted_key_and_missing_trust_root_dsse_03(self) -> None:
        env = make_valid_pass_envelope("TESTED")
        raw_sig = bytearray(base64.b64decode(env["dsse_envelope"]["signatures"][0]["sig"]))
        raw_sig[0] ^= 0xFF
        env["dsse_envelope"]["signatures"][0]["sig"] = base64.b64encode(bytes(raw_sig)).decode("ascii")
        errors = validate_envelope(env, trusted_keys=TRUSTED_KEYS)
        self.assertTrue(any("DSSE-03" in e for e in errors), errors)

        env_wrong_key = resign_envelope(make_valid_pass_envelope("TESTED"), private_key=_OTHER_PRIVATE_KEY, keyid="unknown-key")
        errors_unknown = validate_envelope(env_wrong_key, trusted_keys=TRUSTED_KEYS)
        self.assertTrue(any("DSSE-03" in e for e in errors_unknown), errors_unknown)

        env_valid = make_valid_pass_envelope("TESTED")
        errors_no_root = validate_envelope(env_valid, trusted_keys=None, require_signature_verification=True)
        self.assertTrue(any("DSSE-03" in e for e in errors_no_root), errors_no_root)

    def test_rejects_subject_gitcommit_mismatch_cfi_01(self) -> None:
        env = make_valid_pass_envelope("TESTED")
        env["statement"]["subject"][0]["digest"]["gitCommit"] = SHA_B
        resign_envelope(env)
        errors = validate_envelope(env, trusted_keys=TRUSTED_KEYS)
        self.assertTrue(any("CFI-01" in e for e in errors), errors)

    def test_rejects_provenance_git_commit_sha_missing_invalid_or_mismatch_cfi_06(self) -> None:
        env_missing = make_valid_pass_envelope("TESTED")
        del env_missing["statement"]["predicate"]["buildDefinition"]["externalParameters"]["git_commit_sha"]
        resign_envelope(env_missing)
        errors_missing = validate_envelope(env_missing, trusted_keys=TRUSTED_KEYS)
        self.assertTrue(any("git_commit_sha" in e for e in errors_missing), errors_missing)

        env_short = make_valid_pass_envelope("TESTED")
        env_short["statement"]["predicate"]["buildDefinition"]["externalParameters"]["git_commit_sha"] = "deadbeef"
        resign_envelope(env_short)
        errors_short = validate_envelope(env_short, trusted_keys=TRUSTED_KEYS)
        self.assertTrue(any("SCHEMA" in e and "externalParameters.git_commit_sha" in e for e in errors_short), errors_short)

        env_mismatch = make_valid_pass_envelope("TESTED")
        env_mismatch["statement"]["predicate"]["buildDefinition"]["externalParameters"]["git_commit_sha"] = SHA_B
        resign_envelope(env_mismatch)
        errors_mismatch = validate_envelope(env_mismatch, trusted_keys=TRUSTED_KEYS)
        self.assertTrue(any("CFI-06" in e for e in errors_mismatch), errors_mismatch)

    def test_rejects_acceptance_envelope_commit_sha_mismatch_cfi_02(self) -> None:
        env = make_valid_pass_envelope("TESTED")
        env["statement"]["predicate"]["layer12_evidence"]["acceptance_envelope"]["subject_commit_sha"] = SHA_B
        resign_envelope(env)
        errors = validate_envelope(env, trusted_keys=TRUSTED_KEYS)
        self.assertTrue(any("CFI-02" in e for e in errors), errors)

    def test_rejects_case_counts_arithmetic_mismatch_cfi_03(self) -> None:
        env = make_valid_pass_envelope("TESTED")
        env["statement"]["predicate"]["layer12_evidence"]["acceptance_envelope"]["case_counts"]["total"] = 12
        resign_envelope(env)
        errors = validate_envelope(env, trusted_keys=TRUSTED_KEYS)
        self.assertTrue(any("CFI-03" in e for e in errors), errors)

        env2 = make_valid_pass_envelope("TESTED")
        env2["statement"]["predicate"]["layer12_evidence"]["acceptance_envelope"]["case_counts"]["passed"] = 9
        resign_envelope(env2)
        errors2 = validate_envelope(env2, trusted_keys=TRUSTED_KEYS)
        self.assertTrue(any("CFI-03" in e for e in errors2), errors2)

    def test_rejects_case_counts_vs_execution_metrics_mismatch_cfi_04(self) -> None:
        env = make_valid_pass_envelope("TESTED")
        env["statement"]["predicate"]["layer12_evidence"]["execution_metrics"]["executed_test_count"] = 8
        resign_envelope(env)
        errors = validate_envelope(env, trusted_keys=TRUSTED_KEYS)
        self.assertTrue(any("CFI-04" in e for e in errors), errors)

    def test_rejects_pass_with_zero_passed(self) -> None:
        env = make_valid_pass_envelope("TESTED")
        env["statement"]["predicate"]["layer12_evidence"]["acceptance_envelope"]["case_counts"]["passed"] = 0
        resign_envelope(env)
        errors = validate_envelope(env, trusted_keys=TRUSTED_KEYS)
        self.assertTrue(len(errors) >= 1, errors)

    def test_rejects_tested_without_pass(self) -> None:
        env = make_valid_pass_envelope("TESTED")
        l12 = env["statement"]["predicate"]["layer12_evidence"]
        l12["axis_verdicts"]["axis_2_execution_integrity"] = "NOT_RUN"
        l12["execution_metrics"]["executed_test_count"] = 0
        l12["acceptance_envelope"] = None
        resign_envelope(env)
        errors = validate_envelope(env, trusted_keys=TRUSTED_KEYS)
        self.assertTrue(len(errors) >= 1, errors)

    def test_rejects_dst_checked_without_dst_simulation_ref(self) -> None:
        env = make_valid_pass_envelope("DST_CHECKED")
        del env["statement"]["predicate"]["layer12_evidence"]["dst_simulation_ref"]
        resign_envelope(env)
        errors = validate_envelope(env, trusted_keys=TRUSTED_KEYS)
        self.assertTrue(len(errors) >= 1, errors)

    def test_rejects_proven_without_formal_proof_or_frozen_spec(self) -> None:
        env = make_valid_pass_envelope("PROVEN")
        env["statement"]["predicate"]["layer12_evidence"]["axis_verdicts"]["axis_1_spec_readiness"] = "TO_VALIDATE"
        resign_envelope(env)
        self.assertTrue(len(validate_envelope(env, trusted_keys=TRUSTED_KEYS)) >= 1)

        env2 = copy.deepcopy(make_valid_pass_envelope("PROVEN"))
        del env2["statement"]["predicate"]["layer12_evidence"]["formal_proof_ref"]
        resign_envelope(env2)
        self.assertTrue(len(validate_envelope(env2, trusted_keys=TRUSTED_KEYS)) >= 1)

    def test_cli_distinguishes_full_crypto_and_structure_only_modes(self) -> None:
        env = make_valid_pass_envelope("PROVEN")
        pub_pem = _TEST_PUBLIC_KEY.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo,
        ).decode("ascii")
        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = Path(tmpdir) / "envelope.json"
            trust_path = Path(tmpdir) / "trust-root.json"
            env_path.write_text(json.dumps(env), encoding="utf-8")
            trust_path.write_text(
                json.dumps({"keys": [{"keyid": KEY_ID, "alg": "Ed25519", "public_key": pub_pem}]}),
                encoding="utf-8",
            )

            out_full, err_full = io.StringIO(), io.StringIO()
            with redirect_stdout(out_full), redirect_stderr(err_full):
                rc_full = validator_main(
                    [
                        str(env_path),
                        "--trust-root",
                        str(trust_path),
                        "--expected-subject-commit-sha",
                        SHA_A,
                        "--expected-spec-commit-sha",
                        SHA_SPEC,
                        "--expected-spec-blob-sha",
                        SHA_SPEC,
                    ]
                )
            self.assertEqual(rc_full, 0, err_full.getvalue())
            payload_full = json.loads(out_full.getvalue())
            self.assertEqual(payload_full["verification_mode"], "FULL_CRYPTOGRAPHIC_DSSE")
            self.assertTrue(payload_full["cryptographic_signature_verified"])
            self.assertTrue(payload_full["external_sha_binding_verified"])

            # Default CLI mode without external expected SHAs must fail closed (CFI-07..09)
            out_no_ext, err_no_ext = io.StringIO(), io.StringIO()
            with redirect_stdout(out_no_ext), redirect_stderr(err_no_ext):
                rc_no_ext = validator_main([str(env_path), "--trust-root", str(trust_path)])
            self.assertEqual(rc_no_ext, 1)
            self.assertEqual(out_no_ext.getvalue(), "")
            self.assertIn("CFI-07", err_no_ext.getvalue())
            self.assertIn("CFI-08", err_no_ext.getvalue())
            self.assertIn("CFI-09", err_no_ext.getvalue())

            # Default CLI mode on PROVEN envelope without --expected-spec-blob-sha or --repo-root must fail closed
            out_no_blob, err_no_blob = io.StringIO(), io.StringIO()
            with redirect_stdout(out_no_blob), redirect_stderr(err_no_blob):
                rc_no_blob = validator_main(
                    [
                        str(env_path),
                        "--trust-root",
                        str(trust_path),
                        "--expected-subject-commit-sha",
                        SHA_A,
                        "--expected-spec-commit-sha",
                        SHA_SPEC,
                    ]
                )
            self.assertEqual(rc_no_blob, 1)
            self.assertIn("CFI-09", err_no_blob.getvalue())

            out_struct, err_struct = io.StringIO(), io.StringIO()
            with redirect_stdout(out_struct), redirect_stderr(err_struct):
                rc_struct = validator_main([str(env_path), "--structure-only"])
            self.assertEqual(rc_struct, 0, err_struct.getvalue())
            payload_struct = json.loads(out_struct.getvalue())
            self.assertEqual(payload_struct["verification_mode"], "STRUCTURE_AND_PAYLOAD_ONLY")
            self.assertFalse(payload_struct["cryptographic_signature_verified"])
            self.assertFalse(payload_struct["external_sha_binding_verified"])

            out_fail, err_fail = io.StringIO(), io.StringIO()
            with redirect_stdout(out_fail), redirect_stderr(err_fail):
                rc_fail = validator_main([str(env_path)])
            self.assertEqual(rc_fail, 1)
            self.assertIn("DSSE-03", err_fail.getvalue())

    def test_jcs_canonicalization_utf16_key_order_and_zero_normalization(self) -> None:
        raw = canonicalize_jcs({"b": -0.0, "a": 1, "\u00e9": True, "\U0001f600": False})
        self.assertEqual(raw.decode("utf-8"), '{"a":1,"b":0,"\u00e9":true,"\U0001f600":false}')

    def test_jcs_rfc8785_numeric_boundaries_and_unsafe_integer_rejection(self) -> None:
        # RFC 8785 Section 3.2.2.3 / ECMA-262 Number::toString boundary vectors
        cases = {
            "small_fixed": (1e-6, "0.000001"),
            "small_exp": (1e-7, "1e-7"),
            "neg_small_fixed": (-1e-6, "-0.000001"),
            "neg_small_exp": (-1e-7, "-1e-7"),
            "large_fixed": (1e20, "100000000000000000000"),
            "large_exp": (1e21, "1e+21"),
            "zero_neg": (-0.0, "0"),
            "roundtrip": (333333333.33333329, "333333333.3333333"),
            "max_safe": (9007199254740991, "9007199254740991"),
            "min_safe": (-9007199254740991, "-9007199254740991"),
            "pow2_53": (2**53, "9007199254740992"),
            "neg_pow2_53": (-(2**53), "-9007199254740992"),
            "pow2_68": (2**68, "295147905179352830000"),
            "pow2_70": (2**70, "1.1805916207174113e+21"),
        }
        for label, (val, expected) in cases.items():
            encoded = canonicalize_jcs({"v": val}).decode("utf-8")
            self.assertEqual(encoded, f'{{"v":{expected}}}', f"mismatch for {label}")

        for unsafe in (9007199254740993, -9007199254740993, (2**68) + 1, 10**400):
            with self.assertRaises(ValueError):
                canonicalize_jcs({"v": unsafe})

        # End-to-end envelope check: 1e-6 signed with non-RFC-8785 '1e-06' must fail DSSE-01
        env = make_valid_pass_envelope("TESTED")
        env["statement"]["predicate"]["buildDefinition"]["externalParameters"]["epsilon"] = 1e-6
        resign_envelope(env)
        self.assertEqual(
            validate_envelope(
                env,
                trusted_keys=TRUSTED_KEYS,
                expected_subject_commit_sha=SHA_A,
                expected_spec_commit_sha=SHA_SPEC,
            ),
            [],
        )
        self.assertIn(b'"epsilon":0.000001', base64.b64decode(env["dsse_envelope"]["payload"]))

        # Unsafe integer inside externalParameters must be rejected as DSSE-01
        env_unsafe = make_valid_pass_envelope("TESTED")
        env_unsafe["statement"]["predicate"]["buildDefinition"]["externalParameters"]["unsafe_int"] = 9007199254740993
        non_canonical = json.dumps(env_unsafe["statement"], separators=(",", ":")).encode("utf-8")
        env_unsafe["dsse_envelope"]["payload"] = base64.b64encode(non_canonical).decode("ascii")
        errs = validate_envelope(env_unsafe, trusted_keys=TRUSTED_KEYS)
        self.assertTrue(any("DSSE-01" in err for err in errs), errs)

    def test_rejects_non_utc_issued_at_utc(self) -> None:
        env = make_valid_pass_envelope("TESTED")
        env["statement"]["predicate"]["layer12_evidence"]["acceptance_envelope"]["issued_at_utc"] = (
            "2026-12-16T09:00:00+09:00"
        )
        resign_envelope(env)
        errs = validate_envelope(env, trusted_keys=TRUSTED_KEYS)
        self.assertTrue(any("issued_at_utc" in err for err in errs), errs)

    def test_rejects_duplicate_keys_in_outer_json_and_yaml_envelopes(self) -> None:
        env = make_valid_pass_envelope("PROVEN")
        pub_pem = _TEST_PUBLIC_KEY.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo,
        ).decode("ascii")
        raw_json = json.dumps(env)
        dup_json = raw_json.replace(
            '"axis_1_spec_readiness": "DESIGN_FROZEN"',
            '"axis_1_spec_readiness": "DESIGN_FROZEN", "axis_1_spec_readiness": "TO_VALIDATE"',
            1,
        )
        self.assertNotEqual(dup_json, raw_json)
        with self.assertRaises(Exception):
            parse_envelope_str(dup_json)

        dup_yaml = (
            "dsse_envelope:\n"
            f"  envelope_version: {env['dsse_envelope']['envelope_version']}\n"
            f"  payloadType: {env['dsse_envelope']['payloadType']}\n"
            f"  payload: {env['dsse_envelope']['payload']}\n"
            f"  canonicalization: {env['dsse_envelope']['canonicalization']}\n"
            "  signatures:\n"
            f"    - keyid: {KEY_ID}\n"
            "      alg: Ed25519\n"
            f"      sig: {env['dsse_envelope']['signatures'][0]['sig']}\n"
            "statement:\n"
            "  predicate:\n"
            "    layer12_evidence:\n"
            "      axis_verdicts:\n"
            "        axis_1_spec_readiness: DESIGN_FROZEN\n"
            "        axis_1_spec_readiness: TO_VALIDATE\n"
        )
        with self.assertRaises(Exception):
            parse_envelope_str(dup_yaml)

        with tempfile.TemporaryDirectory() as tmpdir:
            json_path = Path(tmpdir) / "dup_envelope.json"
            yaml_path = Path(tmpdir) / "dup_envelope.yaml"
            trust_path = Path(tmpdir) / "trust-root.json"
            json_path.write_text(dup_json, encoding="utf-8")
            yaml_path.write_text(dup_yaml, encoding="utf-8")
            trust_path.write_text(
                json.dumps({"keys": [{"keyid": KEY_ID, "alg": "Ed25519", "public_key": pub_pem}]}),
                encoding="utf-8",
            )
            for bad_path in (json_path, yaml_path):
                out, err = io.StringIO(), io.StringIO()
                with redirect_stdout(out), redirect_stderr(err):
                    rc = validator_main([str(bad_path), "--trust-root", str(trust_path)])
                self.assertEqual(rc, 1)
                self.assertEqual(out.getvalue(), "")
                self.assertIn("duplicate key", err.getvalue())

    def test_rejects_duplicate_keys_in_signed_dsse_payload(self) -> None:
        env = make_valid_pass_envelope("PROVEN")
        canonical_text = canonicalize_jcs(env["statement"]).decode("utf-8")
        dup_payload_text = canonical_text.replace(
            '"axis_1_spec_readiness":"DESIGN_FROZEN"',
            '"axis_1_spec_readiness":"DESIGN_FROZEN","axis_1_spec_readiness":"TO_VALIDATE"',
            1,
        )
        self.assertNotEqual(dup_payload_text, canonical_text)
        dup_payload_bytes = dup_payload_text.encode("utf-8")
        pae = dsse_pae(env["dsse_envelope"]["payloadType"], dup_payload_bytes)
        env["dsse_envelope"]["payload"] = base64.b64encode(dup_payload_bytes).decode("ascii")
        env["dsse_envelope"]["signatures"][0]["sig"] = base64.b64encode(
            _TEST_PRIVATE_KEY.sign(pae)
        ).decode("ascii")
        # Even with a valid Ed25519 signature over the duplicate-key payload,
        # strict JSON parsing must fail closed with DSSE-01.
        errors = validate_envelope(env, trusted_keys=TRUSTED_KEYS)
        self.assertTrue(any("DSSE-01" in e and "duplicate JSON key" in e for e in errors), errors)

    def test_independent_subject_spec_blob_and_dst_bindings_cfi_07_to_10(self) -> None:
        env = make_valid_pass_envelope("PROVEN")
        self.assertEqual(
            validate_envelope(
                env,
                trusted_keys=TRUSTED_KEYS,
                expected_subject_commit_sha=SHA_A,
                expected_spec_commit_sha=SHA_SPEC,
                expected_spec_blob_sha=SHA_SPEC,
            ),
            [],
        )

        # Default fail-closed mode rejects omitted external expected SHAs (CFI-07..09)
        errs_missing_ext = validate_envelope(env, trusted_keys=TRUSTED_KEYS)
        self.assertTrue(any("CFI-07" in e for e in errs_missing_ext), errs_missing_ext)
        self.assertTrue(any("CFI-08" in e for e in errs_missing_ext), errs_missing_ext)
        self.assertTrue(any("CFI-09" in e for e in errs_missing_ext), errs_missing_ext)

        # CFI-07: mismatched or invalid expected_subject_commit_sha fails closed
        errs_subj = validate_envelope(env, trusted_keys=TRUSTED_KEYS, expected_subject_commit_sha=SHA_B)
        self.assertTrue(any("CFI-07" in e for e in errs_subj), errs_subj)
        errs_subj_zero = validate_envelope(env, trusted_keys=TRUSTED_KEYS, expected_subject_commit_sha="0" * 40)
        self.assertTrue(any("CFI-07" in e for e in errs_subj_zero), errs_subj_zero)

        # CFI-08: self-declared spec_sha_fresh=true cannot override mismatched expected_spec_commit_sha
        errs_spec = validate_envelope(env, trusted_keys=TRUSTED_KEYS, expected_spec_commit_sha=SHA_B)
        self.assertTrue(any("CFI-08" in e for e in errs_spec), errs_spec)

        # CFI-08: AV-06 vs execution_metrics.spec_sha_fresh disagreement fails closed
        env_av = make_valid_pass_envelope("TESTED")
        env_av["statement"]["predicate"]["layer12_evidence"]["axis_verdicts"]["axis_2_execution_integrity"] = "BLOCKED"
        env_av["statement"]["predicate"]["layer12_evidence"]["axis_verdicts"]["axis_3_proof_depth"] = "UNVERIFIED"
        env_av["statement"]["predicate"]["layer12_evidence"]["anti_vacuous_checks"]["AV-06_spec_commit_sha_fresh"] = True
        env_av["statement"]["predicate"]["layer12_evidence"]["execution_metrics"]["spec_sha_fresh"] = False
        resign_envelope(env_av)
        errs_av = validate_envelope(env_av, trusted_keys=TRUSTED_KEYS)
        self.assertTrue(any("CFI-08" in e for e in errs_av), errs_av)

        # CFI-09: mismatched expected_spec_blob_sha fails closed
        errs_blob = validate_envelope(env, trusted_keys=TRUSTED_KEYS, expected_spec_blob_sha=SHA_B)
        self.assertTrue(any("CFI-09" in e for e in errs_blob), errs_blob)

        # CFI-10: dst_simulation_ref.commit_sha mismatch or omission fails closed
        env_dst_mismatch = make_valid_pass_envelope("DST_CHECKED")
        env_dst_mismatch["statement"]["predicate"]["layer12_evidence"]["dst_simulation_ref"]["commit_sha"] = SHA_B
        resign_envelope(env_dst_mismatch)
        errs_dst = validate_envelope(env_dst_mismatch, trusted_keys=TRUSTED_KEYS)
        self.assertTrue(any("CFI-10" in e for e in errs_dst), errs_dst)

        env_dst_missing = make_valid_pass_envelope("DST_CHECKED")
        del env_dst_missing["statement"]["predicate"]["layer12_evidence"]["dst_simulation_ref"]["commit_sha"]
        resign_envelope(env_dst_missing)
        errs_dst_missing = validate_envelope(env_dst_missing, trusted_keys=TRUSTED_KEYS)
        self.assertTrue(any("commit_sha" in e for e in errs_dst_missing), errs_dst_missing)

        # All-zero SHA rejected in schema and CFI
        env_zero = make_valid_pass_envelope("PROVEN")
        env_zero["statement"]["predicate"]["layer12_evidence"]["spec_commit_sha"] = "0" * 40
        resign_envelope(env_zero)
        errs_zero = validate_envelope(env_zero, trusted_keys=TRUSTED_KEYS)
        self.assertTrue(any("CFI-08" in e for e in errs_zero), errs_zero)
        self.assertTrue(any("SCHEMA" in e for e in errs_zero), errs_zero)

    def test_repo_root_verifies_formal_proof_spec_blob_sha_against_git_cfi_09(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            repo = Path(tmpdir)
            subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
            subprocess.run(["git", "config", "user.email", "ci@example.com"], cwd=repo, check=True)
            subprocess.run(["git", "config", "user.name", "CI"], cwd=repo, check=True)
            spec_file = repo / "specs" / "invariants.qnt"
            spec_file.parent.mkdir(parents=True, exist_ok=True)
            spec_file.write_text("module invariants {}\n", encoding="utf-8")
            subprocess.run(["git", "add", "specs/invariants.qnt"], cwd=repo, check=True)
            subprocess.run(["git", "commit", "-q", "-m", "add spec"], cwd=repo, check=True)
            spec_commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()
            blob_sha = subprocess.check_output(
                ["git", "rev-parse", f"{spec_commit}:specs/invariants.qnt"], cwd=repo, text=True
            ).strip()

            env = make_valid_pass_envelope("PROVEN")
            env["statement"]["predicate"]["layer12_evidence"]["spec_commit_sha"] = spec_commit
            env["statement"]["predicate"]["layer12_evidence"]["formal_proof_ref"]["spec_blob_sha"] = blob_sha
            resign_envelope(env)
            self.assertEqual(
                validate_envelope(
                    env,
                    trusted_keys=TRUSTED_KEYS,
                    expected_subject_commit_sha=SHA_A,
                    expected_spec_commit_sha=spec_commit,
                    repo_root=repo,
                ),
                [],
            )

            # Tampered spec_blob_sha fails closed against real git object
            env["statement"]["predicate"]["layer12_evidence"]["formal_proof_ref"]["spec_blob_sha"] = SHA_B
            resign_envelope(env)
            errs = validate_envelope(env, trusted_keys=TRUSTED_KEYS, repo_root=repo)
            self.assertTrue(any("CFI-09" in e and "git blob SHA" in e for e in errs), errs)


if __name__ == "__main__":
    unittest.main()
