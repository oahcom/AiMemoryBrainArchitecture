from __future__ import annotations

import contextlib
import copy
import hashlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock


SCRIPT_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))

import check_version_release_policy as checker  # noqa: E402


SIGNERS = [
    {
        "role": "H_OWNER",
        "identity": "H Owner",
        "signed_on": "2026-12-01",
        "signature_ref": "EXTERNAL_UNVERIFIED:OWNER_RULING_20261201#2",
    },
    {
        "role": "ARCHITECTURE_OWNER",
        "identity": "Architecture Owner",
        "signed_on": "2026-12-01",
        "signature_ref": "EXTERNAL_UNVERIFIED:ARCHITECTURE_RULING_20261201#2",
    },
]


def _schema_id(family: str, version: str) -> str:
    return f"https://example.invalid/{family}/{version}"


def _filename(family: str, version: str) -> str:
    return f"{family}-{version}.schema.json"


def _artifact(
    family: str,
    version: str,
    status: str = "CANDIDATE",
) -> dict[str, Any]:
    item: dict[str, Any] = {
        "version": version,
        "filename": _filename(family, version),
        "schema_id": _schema_id(family, version),
        "status": status,
    }
    if status == "DECIDED":
        item["decision_reference"] = "OWNER_RULING_20261201#2"
        item["signers"] = copy.deepcopy(SIGNERS)
    return item


def _make_policy(
    versions: list[str] | None = None,
) -> dict[str, Any]:
    family = "bmcp.sample"
    versions = versions or ["1.2.9", "1.2.10"]
    artifacts = [
        _artifact(
            family,
            version,
            "DECIDED" if version == versions[-1] else "CANDIDATE",
        )
        for version in versions
    ]
    canonical_id = f"{family}-{versions[-1]}"

    return {
        "policy_version": "1.0.0",
        "policy_status": "DECIDED_BASELINE_RULE_DRAFT",
        "decision_state": "DECIDED",
        "format": "restricted-json-compatible-yaml",
        "version_ordering": {
            "scheme": "semver-major-minor-patch",
            "comparison": "numeric-tuple",
            "components": ["major", "minor", "patch"],
            "allow_lexicographic_comparison": False,
            "require_ascending_registration": True,
            "require_contiguous_patch_series": True,
        },
        "artifact_identity": {
            "filename_pattern": (
                r"^bmcp\.(?P<family>[a-z0-9-]+)-"
                r"(?P<version>(?:0|[1-9][0-9]*)\."
                r"(?:0|[1-9][0-9]*)\."
                r"(?:0|[1-9][0-9]*))"
                r"(?:-(?P<suffix>[a-z0-9-]+))?\.schema\.json$"
            ),
            "digest_algorithm": "sha256",
            "digest_encoding": "lowercase-hex",
            "digest_input": "exact-artifact-file-bytes",
            "schema_id_validation": "exact-registered-value",
        },
        "default_artifact_status": "CANDIDATE",
        "allowed_artifact_statuses": [
            "CANDIDATE",
            "DECIDED",
            "SUPERSEDED",
            "ARCHIVED",
        ],
        "required_signatories": ["H_OWNER", "ARCHITECTURE_OWNER"],
        "signature_requirements": {
            "require_distinct_signer_records": True,
            "require_signer_identity": True,
            "require_signing_date": True,
            "require_signature_evidence_reference": True,
            "require_decision_evidence_reference": True,
            "require_record_signature": True,
            "cryptographic_verification": "NOT_IMPLEMENTED",
        },
        "decision_references": [
            {
                "id": "OWNER_RULING_20261201#2",
                "ruling_name": "Owner Ruling 2026-12-01, Ruling 2",
                "date": "2026-12-01",
                "applicable_scope": (
                    f"Phase 1 sole baseline: {canonical_id}; "
                    "associated work items #2062 and #1999"
                ),
                "basis": "Locks the Phase 1 baseline.",
            }
        ],
        "canonical_declaration": {
            "artifact": canonical_id,
            "status": "DECIDED",
            "decision_reference": "OWNER_RULING_20261201#2",
            "signed_on": "2026-12-01",
            "evidence_refs": [
                "#2062",
                "#1999",
                "OWNER_RULING_20261201#2",
            ],
            "signers": copy.deepcopy(SIGNERS),
        },
        "supersession_records": [],
        "equivalence_required_families": [
            "bmcp.recovery-cutoff",
            "bmcp.recovery-join",
            "bmcp.i-owner-snapshot-attestation",
        ],
        "phase_scope": {
            "phase_1": {
                "baseline_artifact": canonical_id,
                "decision_reference": "OWNER_RULING_20261201#2",
                "exclusive_decided_baseline": True,
            },
            "phase_2_candidates": [
                {
                    "feature_scope": "Features beyond the 1.2.17 baseline",
                    "version_line": "1.3.0",
                    "status": "CANDIDATE",
                    "phase": "Phase-2",
                    "phase_1_blocking": False,
                    "registered_schema_artifact": False,
                    "decision_reference": None,
                }
            ],
        },
        "families": [
            {
                "family": family,
                "artifacts": artifacts,
            }
        ],
    }


def _make_withdrawn_policy() -> dict[str, Any]:
    policy = _make_policy()
    policy["decision_state"] = "WITHDRAWN"
    policy["allowed_artifact_statuses"] = [
        *policy["allowed_artifact_statuses"],
        "WITHDRAWN",
    ]
    policy["withdrawal_record"] = {
        "artifact": "bmcp.sample-1.2.10",
        "withdrawn_on": "2026-12-02",
        "reason_code": "UNVERIFIABLE_APPROVAL_EVIDENCE",
        "reason": "The asserted approval is not verifiable from repository evidence.",
        "prior_decision_reference": "OWNER_RULING_20261201#2",
        "withdrawal_evidence_ref": "08-bmcp-protocol/decisions/withdrawal.md",
    }
    decided_artifact = policy["families"][0]["artifacts"][-1]
    decided_artifact["status"] = "WITHDRAWN"
    decided_artifact.pop("signers", None)
    canonical = policy["canonical_declaration"]
    canonical["status"] = "WITHDRAWN"
    canonical["signers"] = []
    policy["phase_scope"]["phase_1"]["exclusive_decided_baseline"] = False
    return policy


class VersionReleasePolicyTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.root = Path(self.temp_dir.name)
        self.protocol_dir = self.root / "08-bmcp-protocol"
        self.schemas_dir = self.protocol_dir / "schemas"
        self.schemas_dir.mkdir(parents=True)
        self.policy_path = self.protocol_dir / "version-release-policy.yaml"
        self.policy = _make_policy()
        self._write_all_schemas()
        self._write_policy()

        # Deliberately do not create protocol-index.md. The checker must not
        # depend on it or attempt to read it.

    def _write_all_schemas(self) -> None:
        for family_record in self.policy["families"]:
            family = family_record["family"]
            for artifact in family_record["artifacts"]:
                schema = {
                    "$schema": "https://json-schema.org/draft/2020-12/schema",
                    "$id": artifact["schema_id"],
                    "type": "object",
                }
                path = self.schemas_dir / artifact["filename"]
                path.write_text(
                    json.dumps(schema, ensure_ascii=False) + "\n",
                    encoding="utf-8",
                )

    def _write_policy(self) -> None:
        self.policy_path.write_text(
            json.dumps(self.policy, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    def _audit(self) -> dict[str, Any]:
        return checker.audit_repository(self.root)

    def _assert_error(self, fragment: str) -> None:
        errors = self._audit()["errors"]
        self.assertTrue(
            any(fragment in error for error in errors),
            msg=f"expected error containing {fragment!r}; got: {errors!r}",
        )

    def _find_artifact(self, version: str) -> dict[str, Any]:
        return self.policy["families"][0]["artifacts"][
            next(
                index
                for index, artifact in enumerate(
                    self.policy["families"][0]["artifacts"]
                )
                if artifact["version"] == version
            )
        ]

    def test_valid_policy_passes_without_protocol_index(self) -> None:
        self.assertFalse((self.protocol_dir / "protocol-index.md").exists())
        result = self._audit()
        self.assertEqual(result["errors"], [])
        self.assertEqual(result["families"], 1)
        self.assertEqual(result["artifacts"], 2)
        self.assertEqual(result["decided"], 1)
        self.assertEqual(result["canonical"], "bmcp.sample-1.2.10")

    def test_numeric_version_order_accepts_1_2_10_after_1_2_9(self) -> None:
        result = self._audit()
        self.assertFalse(
            any("numeric ascending order" in error for error in result["errors"]),
            msg=result["errors"],
        )
        self.assertEqual(result["errors"], [])

    def test_reversed_numeric_version_order_fails(self) -> None:
        artifacts = self.policy["families"][0]["artifacts"]
        artifacts.reverse()
        self._write_policy()
        self._assert_error("not in numeric ascending order")

    def test_patch_gap_fails(self) -> None:
        self.policy = _make_policy(["1.2.8", "1.2.10"])
        self._write_all_schemas()
        self._write_policy()
        self._assert_error("has a version gap")

    def test_decided_without_decision_reference_fails(self) -> None:
        artifact = self._find_artifact("1.2.10")
        artifact.pop("decision_reference")
        self._write_policy()
        self._assert_error("DECIDED artifact has missing or invalid decision_reference")

    def test_decided_with_unregistered_decision_reference_fails(self) -> None:
        self._find_artifact("1.2.10")["decision_reference"] = "OWNER_RULING_20261201#9"
        self.policy["canonical_declaration"]["decision_reference"] = (
            "OWNER_RULING_20261201#9"
        )
        self.policy["phase_scope"]["phase_1"]["decision_reference"] = (
            "OWNER_RULING_20261201#9"
        )
        self._write_policy()
        self._assert_error("decision_reference is not registered")

    def test_decided_with_missing_signatory_fails(self) -> None:
        self._find_artifact("1.2.10")["signers"] = [copy.deepcopy(SIGNERS[0])]
        self.policy["canonical_declaration"]["signers"] = [
            copy.deepcopy(SIGNERS[0])
        ]
        self._write_policy()
        self._assert_error("does not cover required signatories")

    def test_decided_with_same_signer_identity_fails(self) -> None:
        repeated = copy.deepcopy(SIGNERS)
        repeated[1]["identity"] = repeated[0]["identity"]
        self._find_artifact("1.2.10")["signers"] = repeated
        self.policy["canonical_declaration"]["signers"] = copy.deepcopy(repeated)
        self._write_policy()
        self._assert_error("reuses the same signer identity")

    def test_decided_with_missing_signing_date_fails(self) -> None:
        signers = copy.deepcopy(SIGNERS)
        signers[0].pop("signed_on")
        self._find_artifact("1.2.10")["signers"] = signers
        self.policy["canonical_declaration"]["signers"] = copy.deepcopy(signers)
        self._write_policy()
        self._assert_error("signed_on must be a valid")

    def test_decided_with_missing_signature_reference_fails(self) -> None:
        signers = copy.deepcopy(SIGNERS)
        signers[0]["signature_ref"] = ""
        self._find_artifact("1.2.10")["signers"] = signers
        self.policy["canonical_declaration"]["signers"] = copy.deepcopy(signers)
        self._write_policy()
        self._assert_error("signature_ref must be a non-empty")

    def test_missing_status_fails(self) -> None:
        self._find_artifact("1.2.9").pop("status")
        self._write_policy()
        self._assert_error("status is missing or not in allowed_artifact_statuses")

    def test_unknown_status_fails(self) -> None:
        self._find_artifact("1.2.9")["status"] = "RELEASED"
        self._write_policy()
        self._assert_error("status is missing or not in allowed_artifact_statuses")

    def test_unregistered_disk_artifact_fails(self) -> None:
        (self.schemas_dir / "bmcp.sample-1.2.11.schema.json").write_text(
            json.dumps({"$id": _schema_id("bmcp.sample", "1.2.11")}),
            encoding="utf-8",
        )
        self._assert_error("unknown on-disk schema artifact")

    def test_registered_artifact_missing_from_disk_fails(self) -> None:
        (self.schemas_dir / "bmcp.sample-1.2.9.schema.json").unlink()
        self._assert_error("registered artifact is missing from schemas/")

    def test_filename_registration_mismatch_fails(self) -> None:
        self._find_artifact("1.2.9")["filename"] = "bmcp.sample-1.2.8.schema.json"
        self._write_policy()
        errors = self._audit()["errors"]
        self.assertTrue(
            any("filename family/version does not match" in error for error in errors)
            or any("registered artifact is missing" in error for error in errors),
            msg=errors,
        )

    def test_schema_id_mismatch_fails(self) -> None:
        path = self.schemas_dir / "bmcp.sample-1.2.9.schema.json"
        path.write_text(
            json.dumps({"$id": "https://wrong.invalid/schema"}),
            encoding="utf-8",
        )
        self._assert_error("schema_id mismatch")

    def test_canonical_artifact_not_registered_fails(self) -> None:
        self.policy["canonical_declaration"]["artifact"] = "bmcp.missing-1.0.0"
        self._write_policy()
        self._assert_error("canonical_declaration.artifact is not registered")

    def test_canonical_artifact_not_decided_fails(self) -> None:
        self._find_artifact("1.2.10")["status"] = "CANDIDATE"
        self._find_artifact("1.2.10").pop("decision_reference")
        self._find_artifact("1.2.10").pop("signers")
        self._write_policy()
        self._assert_error("canonical_declaration.artifact status is not DECIDED")

    def test_canonical_reference_not_registered_fails(self) -> None:
        self.policy["canonical_declaration"]["decision_reference"] = (
            "OWNER_RULING_20261201#77"
        )
        self._write_policy()
        self._assert_error("canonical_declaration has missing, invalid, or unregistered")

    def test_supersession_missing_signers_and_evidence_fails(self) -> None:
        self.policy["supersession_records"] = [
            {
                "record_id": "sup-1",
                "artifact": "bmcp.sample-1.2.9",
                "successor": "bmcp.sample-1.2.10",
                "signed_on": "2026-12-01",
                "evidence_refs": [],
                "content_summary": "Replacement",
                "superseded_sha256": "0" * 64,
                "successor_sha256": "1" * 64,
                "record_signature": "",
                "signers": [copy.deepcopy(SIGNERS[0])],
            }
        ]
        self._write_policy()
        errors = self._audit()["errors"]
        self.assertTrue(any("evidence_refs must be a non-empty" in e for e in errors))
        self.assertTrue(any("does not cover required signatories" in e for e in errors))
        self.assertTrue(any("record_signature is missing" in e for e in errors))

    def test_supersession_unknown_artifact_fails(self) -> None:
        self.policy["supersession_records"] = [
            {
                "record_id": "sup-unknown",
                "artifact": "bmcp.sample-1.2.8",
                "successor": "bmcp.sample-1.2.10",
                "signed_on": "2026-12-01",
                "evidence_refs": ["decision-evidence"],
                "content_summary": "Replacement",
                "superseded_sha256": "0" * 64,
                "successor_sha256": "1" * 64,
                "record_signature": "signature-evidence",
                "signers": copy.deepcopy(SIGNERS),
            }
        ]
        self._write_policy()
        self._assert_error("artifact references an unregistered artifact")

    def test_supersession_self_reference_fails(self) -> None:
        self.policy["supersession_records"] = [
            {
                "record_id": "sup-self",
                "artifact": "bmcp.sample-1.2.9",
                "successor": "bmcp.sample-1.2.9",
                "signed_on": "2026-12-01",
                "evidence_refs": ["decision-evidence"],
                "content_summary": "Invalid self replacement",
                "superseded_sha256": "0" * 64,
                "successor_sha256": "0" * 64,
                "record_signature": "signature-evidence",
                "signers": copy.deepcopy(SIGNERS),
            }
        ]
        self._write_policy()
        self._assert_error("self-referential supersession")

    def test_phase_2_candidate_cannot_block_phase_1(self) -> None:
        self.policy["phase_scope"]["phase_2_candidates"][0][
            "phase_1_blocking"
        ] = True
        self._write_policy()
        self._assert_error("phase_1_blocking must be false")

    def test_decided_artifact_cannot_be_phase_2_candidate(self) -> None:
        candidate = self.policy["phase_scope"]["phase_2_candidates"][0]
        candidate["version_line"] = "1.2.10"
        self._write_policy()
        self._assert_error("overlaps DECIDED artifact")

    def test_phase_1_baseline_must_match_canonical_artifact(self) -> None:
        self.policy["phase_scope"]["phase_1"]["baseline_artifact"] = (
            "bmcp.sample-1.2.9"
        )
        self._write_policy()
        self._assert_error(
            "phase_scope.phase_1.baseline_artifact differs from canonical_declaration.artifact"
        )

    def test_duplicate_policy_key_fails_closed(self) -> None:
        self.policy_path.write_text(
            '{"policy_version":"1.0.0","policy_version":"2.0.0"}',
            encoding="utf-8",
        )
        self._assert_error("duplicate policy key")

    def test_malformed_policy_fails_closed(self) -> None:
        self.policy_path.write_text('{"policy_version":', encoding="utf-8")
        self._assert_error("policy is not valid restricted JSON-compatible YAML")

    def test_unknown_top_level_key_fails(self) -> None:
        self.policy["unexpected"] = True
        self._write_policy()
        self._assert_error("policy contains unknown key")

    def test_missing_required_top_level_key_fails(self) -> None:
        self.policy.pop("phase_scope")
        self._write_policy()
        self._assert_error("policy is missing required key: phase_scope")

    def test_invalid_policy_type_fails(self) -> None:
        self.policy["families"] = "not-an-array"
        self._write_policy()
        self._assert_error("families must be an array")

    def test_decided_policy_still_requires_exclusive_baseline(self) -> None:
        self.policy["phase_scope"]["phase_1"]["exclusive_decided_baseline"] = False
        self._write_policy()
        self._assert_error(
            "phase_scope.phase_1.exclusive_decided_baseline must be true"
        )

    def test_decided_policy_still_requires_exactly_one_decided_artifact(self) -> None:
        self.policy["families"][0]["artifacts"][0].update(
            {
                "status": "DECIDED",
                "decision_reference": "OWNER_RULING_20261201#2",
                "signers": copy.deepcopy(SIGNERS),
            }
        )
        self._write_policy()
        self._assert_error("requires exactly one DECIDED artifact")

    def test_decided_policy_still_requires_verified_signatures(self) -> None:
        signers = copy.deepcopy(SIGNERS)
        for signer in signers:
            signer["signature_ref"] = "08-bmcp-protocol/decisions/absent.md"
        self._find_artifact("1.2.10")["signers"] = signers
        self.policy["canonical_declaration"]["signers"] = copy.deepcopy(signers)
        self._write_policy()
        self._assert_error("does not exist in HEAD")

    def test_decided_policy_still_requires_matching_canonical_signers(self) -> None:
        self.policy["canonical_declaration"]["signers"] = [
            copy.deepcopy(SIGNERS[0]),
            {**copy.deepcopy(SIGNERS[1]), "identity": "Other Owner"},
        ]
        self._write_policy()
        self._assert_error("canonical_declaration signers differ from artifact registration")

    def test_main_returns_failure_exit_code_for_invalid_policy(self) -> None:
        self.policy["phase_scope"]["phase_2_candidates"][0][
            "phase_1_blocking"
        ] = True
        self._write_policy()
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            exit_code = checker.main(["--root", str(self.root)])
        self.assertEqual(exit_code, 1)
        self.assertIn("FAIL", output.getvalue())


class WithdrawnPolicyTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.root = Path(self.temp_dir.name)
        self.protocol_dir = self.root / "08-bmcp-protocol"
        self.schemas_dir = self.protocol_dir / "schemas"
        self.schemas_dir.mkdir(parents=True)
        self.policy_path = self.protocol_dir / "version-release-policy.yaml"
        self.policy = _make_withdrawn_policy()
        self._write_all_schemas()
        self._write_policy()

    def _write_all_schemas(self) -> None:
        for family_record in self.policy["families"]:
            for artifact in family_record["artifacts"]:
                schema = {
                    "$schema": "https://json-schema.org/draft/2020-12/schema",
                    "$id": artifact["schema_id"],
                    "type": "object",
                }
                path = self.schemas_dir / artifact["filename"]
                path.write_text(
                    json.dumps(schema, ensure_ascii=False) + "\n",
                    encoding="utf-8",
                )

    def _write_policy(self) -> None:
        self.policy_path.write_text(
            json.dumps(self.policy, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    def _audit(self, anchor_present: bool = True) -> dict[str, Any]:
        with mock.patch.object(
            checker, "_path_exists_in_head", return_value=anchor_present
        ):
            return checker.audit_repository(self.root)

    def _assert_error(self, fragment: str) -> None:
        errors = self._audit()["errors"]
        self.assertTrue(
            any(fragment in error for error in errors),
            msg=f"expected error containing {fragment!r}; got: {errors!r}",
        )

    def test_withdrawn_policy_passes_with_repository_anchor(self) -> None:
        result = self._audit()
        self.assertEqual(result["errors"], [])
        self.assertEqual(result["warnings"], [])

    def test_withdrawn_policy_reports_zero_decided(self) -> None:
        result = self._audit()
        self.assertEqual(result["decided"], 0)
        self.assertEqual(result["canonical"], "<none>")

    def test_withdrawn_policy_preserves_historical_decision_reference(self) -> None:
        result = self._audit()
        self.assertEqual(
            self.policy["canonical_declaration"]["decision_reference"],
            "OWNER_RULING_20261201#2",
        )
        self.assertEqual(result["errors"], [])

    def test_withdrawn_policy_does_not_require_signers(self) -> None:
        self.assertNotIn("signers", self.policy["families"][0]["artifacts"][-1])
        self.assertEqual(self.policy["canonical_declaration"]["signers"], [])
        self.assertEqual(self._audit()["errors"], [])

    def test_withdrawn_policy_fails_when_decided_count_is_one(self) -> None:
        self.policy["families"][0]["artifacts"][0].update(
            {
                "status": "DECIDED",
                "decision_reference": "OWNER_RULING_20261201#2",
                "signers": copy.deepcopy(SIGNERS),
            }
        )
        self._write_policy()
        self._assert_error("requires decided_count == 0")

    def test_withdrawn_policy_fails_when_canonical_remains_decided(self) -> None:
        self.policy["canonical_declaration"]["status"] = "DECIDED"
        self._write_policy()
        self._assert_error(
            "canonical_declaration.status must be WITHDRAWN when decision_state is WITHDRAWN"
        )

    def test_withdrawn_policy_fails_when_artifact_remains_decided(self) -> None:
        self.policy["families"][0]["artifacts"][-1]["status"] = "DECIDED"
        self._write_policy()
        self._assert_error("canonical_declaration.artifact status is not WITHDRAWN")

    def test_withdrawn_policy_fails_without_withdrawal_record(self) -> None:
        self.policy.pop("withdrawal_record")
        self._write_policy()
        self._assert_error("withdrawal_record must be an object")

    def test_withdrawn_policy_fails_without_withdrawal_anchor(self) -> None:
        self.policy["withdrawal_record"].pop("withdrawal_evidence_ref")
        self._write_policy()
        self._assert_error(
            "withdrawal_record is missing required key: withdrawal_evidence_ref"
        )

    def test_withdrawn_policy_fails_when_anchor_missing_from_head(self) -> None:
        errors = self._audit(anchor_present=False)["errors"]
        self.assertTrue(
            any("does not exist in HEAD" in error for error in errors), msg=errors
        )

    def test_withdrawn_policy_fails_when_anchor_is_absolute_path(self) -> None:
        self.policy["withdrawal_record"]["withdrawal_evidence_ref"] = (
            "C:/records/withdrawal.md"
        )
        self._write_policy()
        self._assert_error("must be a repository-relative path")

    def test_withdrawn_policy_fails_when_prior_reference_mismatches(self) -> None:
        self.policy["withdrawal_record"]["prior_decision_reference"] = (
            "OWNER_RULING_20261201#3"
        )
        self._write_policy()
        self._assert_error(
            "canonical_declaration.decision_reference differs from "
            "withdrawal_record.prior_decision_reference"
        )

    def test_withdrawn_policy_fails_when_withdrawn_artifact_mismatches(self) -> None:
        self.policy["withdrawal_record"]["artifact"] = "bmcp.sample-1.2.9"
        self._write_policy()
        self._assert_error(
            "canonical_declaration.artifact differs from withdrawal_record.artifact"
        )

    def test_withdrawn_policy_fails_when_signers_are_retained(self) -> None:
        self.policy["canonical_declaration"]["signers"] = copy.deepcopy(SIGNERS)
        self._write_policy()
        self._assert_error(
            "canonical_declaration.signers must be empty for a withdrawn decision"
        )

    def test_withdrawn_policy_fails_when_exclusive_baseline_is_true(self) -> None:
        self.policy["phase_scope"]["phase_1"]["exclusive_decided_baseline"] = True
        self._write_policy()
        self._assert_error(
            "phase_scope.phase_1.exclusive_decided_baseline must be false "
            "when decision_state is WITHDRAWN"
        )

    def test_external_unverified_withdrawal_anchor_emits_warning(self) -> None:
        self.policy["withdrawal_record"]["withdrawal_evidence_ref"] = (
            "EXTERNAL_UNVERIFIED:WITHDRAWAL_20261202"
        )
        self._write_policy()
        result = checker.audit_repository(self.root)
        self.assertEqual(result["errors"], [])
        self.assertTrue(
            any(
                "EXTERNAL_UNVERIFIED: WITHDRAWAL_20261202" in warning
                for warning in result["warnings"]
            ),
            msg=result["warnings"],
        )


if __name__ == "__main__":
    unittest.main()
