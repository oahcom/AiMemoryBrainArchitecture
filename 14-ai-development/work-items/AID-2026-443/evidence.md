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
        - "14-ai-development/work-items/AID-2026-443/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "The implementation and checker results are operator-reported. This evidence record does not claim independent reproduction, independent review, or Owner acceptance."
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
    canonical_scope: "Implementation decisions, restrictions, and verification boundaries for the AID-2026-443 repair of Issue #1655."
    canonical_scope_id: "ai-development/aid-2026-438-evidence"
    canonical_scope_keywords:
      - "AID-2026-443"
      - "Issue #1655"
      - "manifest blob-pin checker"
      - "implementation evidence"
      - "path-exists validation"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "user-authorized operator (delegated by account owner)"
---

# AID-2026-443 — Implementation Evidence

## Issue

Issue #1655 identifies a fail-open condition in the manifest blob-pin
checker: declared executed-prompt snapshot paths are not checked when
both digest and byte-count metadata are absent.

## Owner decision

Path existence is an independent declaration.

A missing path is permitted only when the entry explicitly declares
NOT_VERIFIED or NOT_AVAILABLE provenance and NOT_RECORDED session status.

A missing path with VERIFIED provenance, RECORDED status, or missing
provenance/status fails closed.

The exact AID-2026-261 sentinel predicate remains unchanged.

## Implementation

Introduce a path-exists pin for session-evidence snapshot declarations
without digest metadata.

Use canonical evidence-path validation and exact audited Git tree
membership.

Represent missing paths through the existing PATH_MISSING Finding
and FailureSet mechanism.

## Restrictions

- Do not modify AID-2026-261.
- Do not modify manifest-blob-pins.txt.
- Do not modify manifest-pin-ledger.md.
- Do not modify other work items.
- Do not broaden the historical sentinel exception.

## Verification

Execution results must be appended after actual local verification.

No independent review or Owner acceptance is claimed by this record.
