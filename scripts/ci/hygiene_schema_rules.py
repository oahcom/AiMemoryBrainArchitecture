"""Exact-path schema admission rules extracted from check_repository_hygiene.py."""

import re

# Issue #3202 (COG-20261209-06): architecture evaluation benchmark manifest schema.
BRAIN_BENCH_MANIFEST_SCHEMA_RE = re.compile(
    r"01-system-architecture/schemas/brain-bench-manifest\.schema\.json"
)

# PG2-06 (#3369): canonical Verification Evidence Envelope schema.
VERIFICATION_EVIDENCE_ENVELOPE_SCHEMA_RE = re.compile(
    r"00-governance/schemas/verification-evidence-envelope\.schema\.yaml"
)

# AID-2027-962: canonical release-approval and review-evidence JSON schemas.
AIMBA_RELEASE_APPROVAL_SCHEMA_RE = re.compile(
    r"00-governance/schemas/aimba-release-approval\.schema\.json"
)
AIMBA_REVIEW_EVIDENCE_SCHEMA_RE = re.compile(
    r"00-governance/schemas/aimba-review-evidence\.schema\.json"
)

# Issue #3328 (AID-2027-1025): RT Verdict v2 three-axis JSON schema.
RT_VERDICT_V2_SCHEMA_RE = re.compile(
    r"scripts/ci/schemas/rt_verdict_v2\.schema\.json"
)

_SCHEMA_PATH_PATTERNS = (
    BRAIN_BENCH_MANIFEST_SCHEMA_RE,
    VERIFICATION_EVIDENCE_ENVELOPE_SCHEMA_RE,
    AIMBA_RELEASE_APPROVAL_SCHEMA_RE,
    AIMBA_REVIEW_EVIDENCE_SCHEMA_RE,
    RT_VERDICT_V2_SCHEMA_RE,
)


def is_allowed_hygiene_schema_path(path: str) -> bool:
    """Return True if path matches an exact-path admitted schema asset."""
    return any(pattern.fullmatch(path) for pattern in _SCHEMA_PATH_PATTERNS)
