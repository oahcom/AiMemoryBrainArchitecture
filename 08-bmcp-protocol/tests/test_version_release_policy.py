from __future__ import annotations

import contextlib
import copy
import hashlib
import io
import json
import subprocess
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
        "signature_ref": (
            "14-ai-development/adr/"
            "OWNER-RULING-architecture-baseline-2026-12-01.md"
            "#ruling-2-baseline"
        ),
    },
    {
        "role": "ARCHITECTURE_OWNER",
        "identity": "Architecture Owner",
        "signed_on": "2026-12-01",
        "signature_ref": (
            "14-ai-development/adr/"
            "OWNER-RULING-architecture-baseline-2026-12-01.md"
            "#ruling-2-phase-2-demotion"
        ),
    },
]

ADR_PATH = (
    "14-ai-development/adr/OWNER-RULING-architecture-baseline-2026-12-01.md"
)
HEAD_DOCS = {
    ADR_PATH: (
        "## 裁决 2：BMCP 协议基线锁定为 1.2.17\n"
        "\n"
        '<a id="ruling-2-baseline"></a>\n'
        "\n"
        "BMCP 1.2.17 is the sole Phase 1 protocol baseline.\n"
        "\n"
        '<a id="ruling-2-phase-2-demotion"></a>\n'
        "\n"
        "### 超出 1.2.17 的特性降标\n"
    ),
}


def _schema_id(family: str, version: str) -> str:
    return f"https://example.invalid/{family}/{version}"


def _filename(family: str, version: str) -> str:
    return f"{family}-{version}.schema.json"


def _artifact(
    family: str,
    version: str,
    status: str = "CANDIDATE",
) -> dict[str, Any]:
    fname = _filename(family, version)
    item: dict[str, Any] = {
        "version": version,
        "filename": fname,
        "artifact_path": f"08-bmcp-protocol/schemas/{fname}",
        "schema_id": _schema_id(family, version),
        "status": status,
        "lifecycle_state": "ACTIVE" if status == "DECIDED" else "CANDIDATE",
        "sha256": "0" * 64,
        "frozen_at_utc": "2026-12-01T00:00:00Z" if status == "DECIDED" else None,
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
        "policy_version": "1.1.0",
        "policy_status": "DECIDED_BASELINE_RULE_DRAFT",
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
        "allowed_lifecycle_states": [
            "DRAFT",
            "CANDIDATE",
            "ACTIVE",
            "DEPRECATED",
            "RETIRED",
            "SUPERSEDED",
        ],
        "required_signatories": ["H_OWNER", "ARCHITECTURE_OWNER"],
        "signature_requirements": {
            "require_distinct_signer_records": True,
            "require_signer_identity": True,
            "require_signing_date": True,
            "require_signature_evidence_reference": True,
            "require_decision_evidence_reference": True,
            "require_record_signature": True,
            "cryptographic_verification": "SPECIFIED_PENDING_RUNTIME",
            "verification_contract": {
                "trust_root": "CONFIGURED_ACTIVE_ANCHOR_REQUIRED",
                "identity_binding": "AUTHENTICATED_SIGNER_MUST_MATCH_REQUIRED_SIGNATORY",
                "key_versioning": "REGISTERED_ACTIVE_VERSION_OR_BOUNDED_OVERLAP",
                "algorithm_policy": "SUPPORTED_ALLOWLIST_NO_DOWNGRADE",
                "revocation": "CURRENT_AUTHORITATIVE_STATE_REQUIRED",
                "freshness": "BOUNDED_SIGNED_TIME_AND_EXPIRY_REQUIRED",
                "anti_replay": "UNIQUE_UNEXPIRED_NONCE_OR_REQUEST_ID_REQUIRED",
                "verification_service_unavailable": "DENY",
                "indeterminate_result": "DENY",
                "runtime_implementation_status": "SPECIFIED_PENDING_RUNTIME",
            },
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
                "evidence_anchor": f"{ADR_PATH}#ruling-2-baseline",
            }
        ],
        "phase1_baseline_declaration": {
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
        "canonical_current_declaration": {
            "status": "UNDECLARED",
            "artifact": None,
            "decision_reference": None,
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
        patcher = mock.patch.object(
            checker,
            "_head_file_text",
            side_effect=lambda root, relative: HEAD_DOCS.get(relative),
        )
        patcher.start()
        self.addCleanup(patcher.stop)
        self._write_all_schemas()
        self._write_policy()

        # Deliberately do not create protocol-index.md. The checker must not
        # depend on it or attempt to read it.

    def _write_all_schemas(self) -> None:
        for family_record in self.policy["families"]:
            for artifact in family_record["artifacts"]:
                schema = {
                    "$schema": "https://json-schema.org/draft/2020-12/schema",
                    "$id": artifact["schema_id"],
                    "type": "object",
                }
                path = self.schemas_dir / artifact["filename"]
                raw = (json.dumps(schema, ensure_ascii=False) + "\n").encode("utf-8")
                path.write_bytes(raw)
                artifact["sha256"] = hashlib.sha256(raw).hexdigest()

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
        self.assertEqual(result["phase1_baseline"], "bmcp.sample-1.2.10")
        self.assertEqual(result["phase1_baseline_status"], "DECIDED")
        self.assertEqual(result["canonical_current"], "UNDECLARED")

    def test_verification_contract_denies_when_service_is_unavailable(self) -> None:
        contract = self.policy["signature_requirements"]["verification_contract"]
        contract["verification_service_unavailable"] = "ALLOW"
        self._write_policy()
        self._assert_error(
            "signature_requirements.verification_contract.verification_service_unavailable must be DENY"
        )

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
        self.policy["phase1_baseline_declaration"]["decision_reference"] = (
            "OWNER_RULING_20261201#9"
        )
        self.policy["phase_scope"]["phase_1"]["decision_reference"] = (
            "OWNER_RULING_20261201#9"
        )
        self._write_policy()
        self._assert_error("decision_reference is not registered")

    def test_decided_with_missing_signatory_fails(self) -> None:
        self._find_artifact("1.2.10")["signers"] = [copy.deepcopy(SIGNERS[0])]
        self.policy["phase1_baseline_declaration"]["signers"] = [
            copy.deepcopy(SIGNERS[0])
        ]
        self._write_policy()
        self._assert_error("does not cover required signatories")

    def test_decided_with_same_signer_identity_fails(self) -> None:
        repeated = copy.deepcopy(SIGNERS)
        repeated[1]["identity"] = repeated[0]["identity"]
        self._find_artifact("1.2.10")["signers"] = repeated
        self.policy["phase1_baseline_declaration"]["signers"] = copy.deepcopy(repeated)
        self._write_policy()
        self._assert_error("reuses the same signer identity")

    def test_decided_with_missing_signing_date_fails(self) -> None:
        signers = copy.deepcopy(SIGNERS)
        signers[0].pop("signed_on")
        self._find_artifact("1.2.10")["signers"] = signers
        self.policy["phase1_baseline_declaration"]["signers"] = copy.deepcopy(signers)
        self._write_policy()
        self._assert_error("signed_on must be a valid")

    def test_distinct_signature_evidence_references_pass(self) -> None:
        signers = copy.deepcopy(SIGNERS)
        self._find_artifact("1.2.10")["signers"] = signers
        self.policy["phase1_baseline_declaration"]["signers"] = copy.deepcopy(
            signers
        )
        self._write_policy()

        errors = self._audit()["errors"]

        self.assertFalse(
            any(
                "reuses the same signature evidence reference" in error
                for error in errors
            ),
            msg=(
                "distinct signature evidence references must not trigger "
                f"the duplicate-evidence diagnostic; got: {errors!r}"
            ),
        )

    def test_duplicate_signature_evidence_reference_fails(self) -> None:
        signers = copy.deepcopy(SIGNERS)
        signers[1]["signature_ref"] = signers[0]["signature_ref"]

        self._find_artifact("1.2.10")["signers"] = signers
        self.policy["phase1_baseline_declaration"]["signers"] = copy.deepcopy(
            signers
        )
        self._write_policy()

        self._assert_error(
            "reuses the same signature evidence reference"
        )

    def test_decided_with_missing_signature_reference_fails(self) -> None:
        signers = copy.deepcopy(SIGNERS)
        signers[0]["signature_ref"] = ""
        self._find_artifact("1.2.10")["signers"] = signers
        self.policy["phase1_baseline_declaration"]["signers"] = copy.deepcopy(signers)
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
        self.policy["phase1_baseline_declaration"]["artifact"] = "bmcp.missing-1.0.0"
        self._write_policy()
        self._assert_error("phase1_baseline_declaration.artifact is not registered")

    def test_canonical_artifact_not_decided_fails(self) -> None:
        self._find_artifact("1.2.10")["status"] = "CANDIDATE"
        self._find_artifact("1.2.10").pop("decision_reference")
        self._find_artifact("1.2.10").pop("signers")
        self._write_policy()
        self._assert_error("phase1_baseline_declaration.artifact status is not DECIDED")

    def test_canonical_reference_not_registered_fails(self) -> None:
        self.policy["phase1_baseline_declaration"]["decision_reference"] = (
            "OWNER_RULING_20261201#77"
        )
        self._write_policy()
        self._assert_error("phase1_baseline_declaration has missing, invalid, or unregistered")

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
                "compatibility_diff_ref": f"{ADR_PATH}#ruling-2-baseline",
                "migration_guide_ref": f"{ADR_PATH}#ruling-2-baseline",
                "conformance_vector_ref": f"{ADR_PATH}#ruling-2-baseline",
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
                "compatibility_diff_ref": f"{ADR_PATH}#ruling-2-baseline",
                "migration_guide_ref": f"{ADR_PATH}#ruling-2-baseline",
                "conformance_vector_ref": f"{ADR_PATH}#ruling-2-baseline",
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
                "compatibility_diff_ref": f"{ADR_PATH}#ruling-2-baseline",
                "migration_guide_ref": f"{ADR_PATH}#ruling-2-baseline",
                "conformance_vector_ref": f"{ADR_PATH}#ruling-2-baseline",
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

    def test_phase1_baseline_must_match_baseline_declaration_artifact(self) -> None:
        self.policy["phase_scope"]["phase_1"]["baseline_artifact"] = (
            "bmcp.sample-1.2.9"
        )
        self._write_policy()
        self._assert_error(
            "phase_scope.phase_1.baseline_artifact differs from phase1_baseline_declaration.artifact"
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


    def test_frozen_artifact_sha256_mismatch_fails(self) -> None:
        frozen_path = self.schemas_dir / "bmcp.sample-1.2.10.schema.json"
        content = frozen_path.read_text(encoding="utf-8")
        frozen_path.write_text(content + " ", encoding="utf-8")
        self._assert_error("FROZEN_ARTIFACT_SHA256_MISMATCH")
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            exit_code = checker.main(["--root", str(self.root)])
        self.assertEqual(exit_code, 1)
        self.assertIn("FROZEN_ARTIFACT_SHA256_MISMATCH", output.getvalue())

    def test_supersession_missing_triple_evidence_fails(self) -> None:
        self.policy["supersession_records"] = [
            {
                "record_id": "sup-missing-triple",
                "artifact": "bmcp.sample-1.2.9",
                "successor": "bmcp.sample-1.2.10",
                "signed_on": "2026-12-01",
                "evidence_refs": ["decision-evidence"],
                "content_summary": "Replacement",
                "superseded_sha256": self._find_artifact("1.2.9")["sha256"],
                "successor_sha256": self._find_artifact("1.2.10")["sha256"],
                "record_signature": "signature-evidence",
                "signers": copy.deepcopy(SIGNERS),
            }
        ]
        self._write_policy()
        self._assert_error("compatibility_diff_ref")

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


    def test_artifact_missing_artifact_path_fails(self) -> None:
        self._find_artifact("1.2.10").pop("artifact_path")
        self._write_policy()
        self._assert_error("missing required key: artifact_path")

    def test_artifact_mismatched_artifact_path_fails(self) -> None:
        self._find_artifact("1.2.10")["artifact_path"] = (
            "08-bmcp-protocol/schemas/bmcp.sample-1.2.9.schema.json"
        )
        self._write_policy()
        self._assert_error("artifact_path must match 08-bmcp-protocol/schemas/bmcp.sample-1.2.10.schema.json")

    def test_artifact_path_traversal_fails(self) -> None:
        self._find_artifact("1.2.10")["artifact_path"] = (
            "../08-bmcp-protocol/schemas/bmcp.sample-1.2.10.schema.json"
        )
        self._write_policy()
        self._assert_error("artifact_path must be a safe repository-relative path")

    def test_artifact_absolute_path_fails(self) -> None:
        self._find_artifact("1.2.10")["artifact_path"] = (
            "/08-bmcp-protocol/schemas/bmcp.sample-1.2.10.schema.json"
        )
        self._write_policy()
        self._assert_error("artifact_path must be a safe repository-relative path")



class BaselineCanonicalSplitTests(unittest.TestCase):
    """O-16 (#2186): Phase 1 baseline is DECIDED; canonical-current is NOT DECLARED."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.root = Path(self.temp_dir.name)
        self.protocol_dir = self.root / "08-bmcp-protocol"
        self.schemas_dir = self.protocol_dir / "schemas"
        self.schemas_dir.mkdir(parents=True)
        self.policy_path = self.protocol_dir / "version-release-policy.yaml"
        self.policy = _make_policy()
        patcher = mock.patch.object(
            checker,
            "_head_file_text",
            side_effect=lambda root, relative: HEAD_DOCS.get(relative),
        )
        patcher.start()
        self.addCleanup(patcher.stop)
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
                raw = (json.dumps(schema, ensure_ascii=False) + "\n").encode("utf-8")
                path.write_bytes(raw)
                artifact["sha256"] = hashlib.sha256(raw).hexdigest()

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

    def test_baseline_decided_and_canonical_current_not_declared(self) -> None:
        result = self._audit()
        self.assertEqual(result["errors"], [])
        self.assertEqual(result["decided"], 1)
        self.assertEqual(result["phase1_baseline_status"], "DECIDED")
        self.assertEqual(result["canonical_current"], "UNDECLARED")

    def test_canonical_current_invalid_status_fails(self) -> None:
        self.policy["canonical_current_declaration"]["status"] = "INVALID_STATUS"
        self._write_policy()
        self._assert_error("canonical_current_declaration.status must be one of:")

    def test_canonical_current_declared_requires_artifact_and_decision_ref(self) -> None:
        self.policy["canonical_current_declaration"]["status"] = "DECLARED"
        self._write_policy()
        self._assert_error("canonical_current_declaration.artifact is not registered in families")

    def test_canonical_current_cannot_name_an_artifact(self) -> None:
        self.policy["canonical_current_declaration"]["artifact"] = "bmcp.sample-1.2.10"
        self._write_policy()
        self._assert_error("canonical_current_declaration.artifact must be null while status is UNDECLARED")

    def test_canonical_current_cannot_name_a_decision_reference(self) -> None:
        self.policy["canonical_current_declaration"]["decision_reference"] = (
            "OWNER_RULING_20261201#2"
        )
        self._write_policy()
        self._assert_error(
            "canonical_current_declaration.decision_reference must be null while status is UNDECLARED"
        )

    def test_baseline_status_must_stay_decided(self) -> None:
        self.policy["phase1_baseline_declaration"]["status"] = "CANDIDATE"
        self._write_policy()
        self._assert_error("phase1_baseline_declaration.status must be DECIDED")

    def test_signature_ref_anchor_must_resolve(self) -> None:
        self.policy["phase1_baseline_declaration"]["signers"][0]["signature_ref"] = (
            f"{ADR_PATH}#ruling-does-not-exist"
        )
        self._write_policy()
        self._assert_error("anchor does not resolve in HEAD")

    def test_signature_ref_file_must_exist_in_head(self) -> None:
        self.policy["phase1_baseline_declaration"]["signers"][0]["signature_ref"] = (
            "14-ai-development/adr/absent-ruling.md#ruling-2-baseline"
        )
        self._write_policy()
        self._assert_error("does not exist in HEAD")

    def test_signature_ref_reused_across_identities_fails(self) -> None:
        shared = f"{ADR_PATH}#ruling-2-baseline"
        for signer in self.policy["phase1_baseline_declaration"]["signers"]:
            signer["signature_ref"] = shared
        self._write_policy()
        self._assert_error("reuses signature_ref across different identities")

    def test_heading_slug_anchor_resolves(self) -> None:
        # GitHub's slug for "## 裁决 2：BMCP 协议基线锁定为 1.2.17".
        slug_ref = f"{ADR_PATH}#裁决-2bmcp-协议基线锁定为-1217"
        self.policy["phase1_baseline_declaration"]["signers"][1]["signature_ref"] = slug_ref
        self.policy["families"][0]["artifacts"][-1]["signers"][1]["signature_ref"] = slug_ref
        self._write_policy()
        self.assertEqual(self._audit()["errors"], [])

    def test_decision_reference_requires_a_resolvable_anchor(self) -> None:
        self.policy["decision_references"][0].pop("evidence_anchor")
        self._write_policy()
        self._assert_error("decision_references[0] is missing required key: evidence_anchor")

    def test_decision_reference_anchor_must_resolve(self) -> None:
        self.policy["decision_references"][0]["evidence_anchor"] = (
            f"{ADR_PATH}#no-such-ruling"
        )
        self._write_policy()
        self._assert_error("decision_references[0].evidence_anchor anchor does not resolve")

    def test_duplicate_policy_keys_fail_closed(self) -> None:
        self.policy_path.write_text(
            '{"policy_version": "1.0.0", "policy_version": "2.0.0"}\n',
            encoding="utf-8",
        )
        self._assert_error("duplicate policy key: policy_version")

    def test_signature_ref_path_traversal_fails_before_head_lookup(self) -> None:
        seen_paths: list[str] = []
        with mock.patch.object(
            checker,
            "_head_file_text",
            side_effect=lambda root, relative: (seen_paths.append(relative), HEAD_DOCS.get(relative))[1],
        ):
            self.policy["phase1_baseline_declaration"]["signers"][0]["signature_ref"] = (
                "../outside/ruling.md#ruling-2-baseline"
            )
            self._write_policy()
            self._assert_error("must be a repository-relative path or EXTERNAL_UNVERIFIED:<id>")
        self.assertNotIn("../outside/ruling.md", seen_paths)

    def test_empty_external_unverified_and_missing_fragment_fail_closed(self) -> None:
        self.policy["phase1_baseline_declaration"]["signers"][0]["signature_ref"] = (
            "EXTERNAL_UNVERIFIED:   "
        )
        self.policy["decision_references"][0]["evidence_anchor"] = ADR_PATH
        self._write_policy()
        errors = self._audit()["errors"]
        self.assertTrue(
            any("empty external evidence identifier" in err for err in errors),
            errors,
        )
        self.assertTrue(
            any("must name a resolvable anchor (path#anchor)" in err for err in errors),
            errors,
        )

    def test_cli_subprocess_from_external_cwd_succeeds(self) -> None:
        repo_root = Path(__file__).resolve().parents[2]
        script_path = repo_root / "08-bmcp-protocol" / "scripts" / "check_version_release_policy.py"
        with tempfile.TemporaryDirectory() as external_cwd:
            result = subprocess.run(
                [sys.executable, str(script_path), "--root", str(repo_root)],
                cwd=external_cwd,
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("PASS", result.stdout)

    def test_importing_checker_does_not_mutate_sys_path(self) -> None:
        repo_root = Path(__file__).resolve().parents[2]
        script_path = repo_root / "08-bmcp-protocol" / "scripts" / "check_version_release_policy.py"
        scripts_dir = str(script_path.parent.resolve())
        probe = (
            "import importlib.util, sys; "
            "before = list(sys.path); "
            f"spec = importlib.util.spec_from_file_location('isolated_checker', {str(script_path)!r}); "
            "mod = importlib.util.module_from_spec(spec); "
            "spec.loader.exec_module(mod); "
            "assert sys.path == before, (before, sys.path); "
            f"assert {scripts_dir!r} not in sys.path, sys.path; "
            "assert hasattr(mod, 'audit_repository')"
        )
        with tempfile.TemporaryDirectory() as external_cwd:
            result = subprocess.run(
                [sys.executable, "-c", probe],
                cwd=external_cwd,
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)



    def test_deprecated_artifact_rejected_as_canonical_current(self) -> None:
        fam = self.policy["families"][0]
        decided = fam["artifacts"][-1]
        decided["lifecycle_state"] = "DEPRECATED"
        self.policy["canonical_current_declaration"] = {
            "status": "DECLARED",
            "artifact": f"{fam['family']}-{decided['version']}",
            "decision_reference": self.policy["phase1_baseline_declaration"]["decision_reference"],
        }
        self._write_policy()
        self._assert_error("canonical_current_declaration.artifact lifecycle_state must be ACTIVE")

    def test_supersession_rejects_non_superseded_old_artifact(self) -> None:
        fam = self.policy["families"][0]
        arts = fam["artifacts"]
        old_art, new_art = arts[-2], arts[-1]
        old_art["status"] = "DECIDED"
        old_art["lifecycle_state"] = "ACTIVE"
        new_art["lifecycle_state"] = "ACTIVE"
        self.policy["supersession_records"] = [{
            "record_id": "SUP-NEG-OLD",
            "artifact": f"{fam['family']}-{old_art['version']}",
            "successor": f"{fam['family']}-{new_art['version']}",
            "signed_on": "2026-12-12",
            "evidence_refs": ["08-bmcp-protocol/version-release-policy.yaml"],
            "compatibility_diff_ref": "08-bmcp-protocol/version-release-policy.yaml",
            "migration_guide_ref": "08-bmcp-protocol/version-release-policy.yaml",
            "conformance_vector_ref": "08-bmcp-protocol/version-release-policy.yaml",
            "content_summary": "test",
            "record_signature": "sig-test",
            "superseded_sha256": old_art["sha256"],
            "successor_sha256": new_art["sha256"],
            "signers": [],
        }]
        self._write_policy()
        self._assert_error("must have status SUPERSEDED and lifecycle_state SUPERSEDED")

    def test_supersession_rejects_non_active_successor_artifact(self) -> None:
        fam = self.policy["families"][0]
        arts = fam["artifacts"]
        old_art, new_art = arts[-2], arts[-1]
        old_art["status"] = "SUPERSEDED"
        old_art["lifecycle_state"] = "SUPERSEDED"
        new_art["lifecycle_state"] = "DEPRECATED"
        self.policy["supersession_records"] = [{
            "record_id": "SUP-NEG-NEW",
            "artifact": f"{fam['family']}-{old_art['version']}",
            "successor": f"{fam['family']}-{new_art['version']}",
            "signed_on": "2026-12-12",
            "evidence_refs": ["08-bmcp-protocol/version-release-policy.yaml"],
            "compatibility_diff_ref": "08-bmcp-protocol/version-release-policy.yaml",
            "migration_guide_ref": "08-bmcp-protocol/version-release-policy.yaml",
            "conformance_vector_ref": "08-bmcp-protocol/version-release-policy.yaml",
            "content_summary": "test",
            "record_signature": "sig-test",
            "superseded_sha256": old_art["sha256"],
            "successor_sha256": new_art["sha256"],
            "signers": [],
        }]
        self._write_policy()
        self._assert_error("successor must have lifecycle_state ACTIVE")

    def test_supersession_rejects_external_unverified_triple_evidence(self) -> None:
        fam = self.policy["families"][0]
        arts = fam["artifacts"]
        old_art, new_art = arts[-2], arts[-1]
        old_art["status"] = "SUPERSEDED"
        old_art["lifecycle_state"] = "SUPERSEDED"
        new_art["lifecycle_state"] = "ACTIVE"
        self.policy["supersession_records"] = [{
            "record_id": "SUP-NEG-EXT",
            "artifact": f"{fam['family']}-{old_art['version']}",
            "successor": f"{fam['family']}-{new_art['version']}",
            "signed_on": "2026-12-12",
            "evidence_refs": ["08-bmcp-protocol/version-release-policy.yaml"],
            "compatibility_diff_ref": "EXTERNAL_UNVERIFIED:diff-1",
            "migration_guide_ref": f"{ADR_PATH}#ruling-2-baseline",
            "conformance_vector_ref": "08-bmcp-protocol/version-release-policy.yaml",
            "content_summary": "test",
            "record_signature": "sig-test",
            "superseded_sha256": old_art["sha256"],
            "successor_sha256": new_art["sha256"],
            "signers": copy.deepcopy(SIGNERS),
        }]
        self._write_policy()
        self._assert_error("EXTERNAL_UNVERIFIED is not permitted")

    def test_supersession_rejects_duplicate_triple_evidence_refs(self) -> None:
        fam = self.policy["families"][0]
        arts = fam["artifacts"]
        old_art, new_art = arts[-2], arts[-1]
        old_art["status"] = "SUPERSEDED"
        old_art["lifecycle_state"] = "SUPERSEDED"
        new_art["lifecycle_state"] = "ACTIVE"
        for refs in (
            (f"{ADR_PATH}#ruling-2-baseline", f"{ADR_PATH}#ruling-2-baseline", f"{ADR_PATH}#ruling-2-baseline"),
            (f"{ADR_PATH}#ruling-2-baseline", f"{ADR_PATH}#ruling-1", f"./{ADR_PATH}#ruling-3"),
        ):
            self.policy["supersession_records"] = [{
                "record_id": "SUP-NEG-DUP",
                "artifact": f"{fam['family']}-{old_art['version']}",
                "successor": f"{fam['family']}-{new_art['version']}",
                "signed_on": "2026-12-12",
                "evidence_refs": ["08-bmcp-protocol/version-release-policy.yaml"],
                "compatibility_diff_ref": refs[0],
                "migration_guide_ref": refs[1],
                "conformance_vector_ref": refs[2],
                "content_summary": "test",
                "record_signature": "sig-test",
                "superseded_sha256": old_art["sha256"],
                "successor_sha256": new_art["sha256"],
                "signers": copy.deepcopy(SIGNERS),
            }]
            self._write_policy()
            self._assert_error("must reference distinct repository artifacts")


if __name__ == "__main__":
    unittest.main()
