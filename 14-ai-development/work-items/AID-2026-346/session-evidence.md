---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-346/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Session Evidence structure is aligned to the repository validator; exact-head validation is pending."
    usage_status: Active
    modification_status: Active-Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Implementation-session identity and input/output provenance for AID-2026-346."
    canonical_scope_id: "ai-development/aid-2026-346-session-evidence"
    canonical_scope_keywords:
      - "AID-2026-346"
      - "session identity preflight"
      - "session evidence"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "user-authorized operator (delegated by account owner)"
---

# Session evidence — AID-2026-346

## Session identity

```yaml
implementing_ai_session: 6b0a78a3-b0d4-83ec-b2a0-8f1fdce1a5ea
session_reference_status: RECORDED
```

The identifier above is a UUID v8-form session identifier accepted by
`scripts/ci/check_session_identity.py`. It is the adjudication and authoring session for
this change; it is not a model name, a product name, or an operator label.

## Session role / use case

Implementation session. The session was given the p75 ruling and the measured repository
facts, and was asked to implement the new `Session identity preflight` job, its judgement
logic in `scripts/ci/check_session_identity.py`, and the accompanying tests, then to run
the acceptance commands and report the exact output.

## Actual AI input

```text
Task: implement the p75 ruling for the Session identity preflight.
Repository facts: origin/main = 29dfd1b5f4c4215cabd4df07a2e7998ae9f933d3.
Existing checker: UUID v4/v8 + conv_ parser, three sentinels, RECORDED/NOT_RECORDED.
Constraint: reuse the single parser; do not add a second regex; do not tighten
SENTINELS in stage 1; the baseline may only shrink and is untouched here.
Required assertions: PASS on current main with 89 historical entries; FAIL on a new
human-readable label, on an identity containing spaces, on NOT_AVAILABLE, on
NOT_EXPOSED_BY_PLATFORM, and on a fabricated UUID with no matching evidence record;
PASS on UUID v4, UUID v8, conv_, and NOT_RECORDED.
```

## AI-visible output

```text
scripts/ci/check_session_identity.py      --preflight mode, base/head entry diff,
                                            evidence attestation for RECORDED ids
.github/workflows/session-identity-ratchet.yml
                                          new job "Session identity preflight"
scripts/ci/test_check_session_identity.py 41 tests, all green
```
