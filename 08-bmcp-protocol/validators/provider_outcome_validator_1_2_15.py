"""Compatibility shim for BMCP 1.2.15 C Provider Outcome validator.

Authoritative validation logic now lives in ``canonical_validator.py``
(Issue #3323 / PG1-01). This module preserves the historical 1.2.15 constants
and import surface for ``gateway_attestation_validator.py`` and conformance
tests without duplicating implementation code.

Production ingress MUST still authenticate the outer envelope via
``gateway_attestation_validator.py`` first and supply real owner-authority
callbacks.
"""
from __future__ import annotations

try:
    import canonical_validator as _canonical
except ImportError:  # pragma: no cover
    from . import canonical_validator as _canonical

SCHEMA_ARTIFACT_REVISION = "1.2.15"
WIRE_SCHEMA_VERSION = _canonical.WIRE_SCHEMA_VERSION
BMCP_SCHEMA_ID = _canonical.BMCP_SCHEMA_ID
BMCP_SCHEMA_URI = _canonical.BMCP_SCHEMA_URI_TEMPLATE.format(
    revision=SCHEMA_ARTIFACT_REVISION
)
C_OBJECT_SCHEMA_ID = _canonical.C_OBJECT_SCHEMA_ID
C_OBJECT_SCHEMA_URI = _canonical.C_OBJECT_SCHEMA_URI
C_PROFILE_ID = _canonical.C_PROFILE_ID
WIRE_TO_C = _canonical.WIRE_TO_C

AuthorityChecks = _canonical.AuthorityChecks
DuplicateJSONKey = _canonical.DuplicateJSONKey
parse_strict_json = _canonical.parse_strict_json
_schema_errors = _canonical._schema_errors
_semantic_errors = _canonical._semantic_errors
_p0 = _canonical._p0
_candidate_digest_and_preimage = _canonical._candidate_digest_and_preimage


def validate_provider_outcome(
    envelope: dict,
    c_object: dict,
    envelope_schema: dict,
    c_object_schema: dict,
    checks: AuthorityChecks,
) -> dict:
    """Delegate BMCP 1.2.15 C Provider Outcome validation to canonical_validator."""
    return _canonical.validate_provider_outcome(
        envelope,
        c_object,
        envelope_schema,
        c_object_schema,
        checks,
        schema_artifact_revision=SCHEMA_ARTIFACT_REVISION,
        bmcp_schema_uri=BMCP_SCHEMA_URI,
        _schema_errors_fn=_schema_errors,
        _semantic_errors_fn=_semantic_errors,
        _digest_fn=_candidate_digest_and_preimage,
    )


def validate_raw_provider_outcome(
    envelope_raw: bytes,
    c_object_raw: bytes,
    envelope_schema: dict,
    c_object_schema: dict,
    checks: AuthorityChecks,
) -> dict:
    """Delegate strict raw JSON parsing + BMCP 1.2.15 validation to canonical_validator."""
    return _canonical.validate_raw_provider_outcome(
        envelope_raw,
        c_object_raw,
        envelope_schema,
        c_object_schema,
        checks,
        schema_artifact_revision=SCHEMA_ARTIFACT_REVISION,
        bmcp_schema_uri=BMCP_SCHEMA_URI,
        _schema_errors_fn=_schema_errors,
        _semantic_errors_fn=_semantic_errors,
        _digest_fn=_candidate_digest_and_preimage,
    )
