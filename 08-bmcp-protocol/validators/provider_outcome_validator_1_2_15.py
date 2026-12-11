"""Compatibility shim delegating BMCP 1.2.15 Provider Outcome validation to canonical_validator.py.

Production ingress MUST call validate_authenticated_provider_outcome() from
gateway_attestation_validator.py first, then supply real owner-authority verifiers.
"""
from __future__ import annotations

from canonical_validator import (  # noqa: F401
    AuthorityChecks,
    BMCP_SCHEMA_ID,
    C_OBJECT_SCHEMA_ID,
    C_OBJECT_SCHEMA_URI,
    C_PROFILE_ID,
    DuplicateJSONKey,
    WIRE_SCHEMA_VERSION,
    WIRE_TO_C,
    _candidate_digest_and_preimage,
    _p0,
    _schema_errors,
    _semantic_errors,
    parse_strict_json,
    validate_provider_outcome_for_revision,
    validate_raw_provider_outcome_for_revision,
)

SCHEMA_ARTIFACT_REVISION = "1.2.15"
BMCP_SCHEMA_URI = "https://schemas.aimemorybrainarchitecture.invalid/bmcp.coc-jf10-unified/1.2.15"


def validate_provider_outcome(
    envelope: dict,
    c_object: dict,
    envelope_schema: dict,
    c_object_schema: dict,
    checks: AuthorityChecks,
) -> dict:
    return validate_provider_outcome_for_revision(
        envelope,
        c_object,
        envelope_schema,
        c_object_schema,
        checks,
        schema_artifact_revision=SCHEMA_ARTIFACT_REVISION,
        bmcp_schema_uri=BMCP_SCHEMA_URI,
        schema_errors_fn=_schema_errors,
        semantic_errors_fn=_semantic_errors,
        digest_preimage_fn=_candidate_digest_and_preimage,
    )


def validate_raw_provider_outcome(
    envelope_raw: bytes,
    c_object_raw: bytes,
    envelope_schema: dict,
    c_object_schema: dict,
    checks: AuthorityChecks,
) -> dict:
    return validate_raw_provider_outcome_for_revision(
        envelope_raw,
        c_object_raw,
        envelope_schema,
        c_object_schema,
        checks,
        schema_artifact_revision=SCHEMA_ARTIFACT_REVISION,
        bmcp_schema_uri=BMCP_SCHEMA_URI,
        schema_errors_fn=_schema_errors,
        semantic_errors_fn=_semantic_errors,
        digest_preimage_fn=_candidate_digest_and_preimage,
    )
