---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: NOT_ASSIGNED
      decision_date: null
      approved_version:
        scheme: content-hash
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-523/prompt-v1.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Authored task snapshot; original platform prompt transmission and provenance are not independently verified."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "AID-2026-523"
      - "Protection fingerprint"
      - "HTTPError response cleanup"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# AID-2026-523 — Close HTTPError response bodies in Protection Fingerprint API handlers

## Task

Implement a narrowly scoped resource-lifecycle correction in:

`oahcom/AiMemoryBrainArchitecture`

Work Item:

`AID-2026-523`

Base branch:

`main`

Exact base commit:

`3d39fdedb59f06a4d7568d8849ee3bcc98b0317f`

Implementation branch:

`fix/aid-2026-523-protection-fingerprint-httperror`

Date:

`2026-11-30`

Tracking Issue:

`NOT_ASSIGNED`

## Objective

Fix the ResourceWarning emitted when the Protection Fingerprint checker
handles an HTTPError response.

Both existing HTTPError handlers must explicitly close the HTTPError response
object before raising ApiError:

1. REST JSON request handler `_request_json` in
   `scripts/ci/check_protection_fingerprint.py`.
2. GraphQL request handler `fetch_graphql_payload` in
   `scripts/ci/check_protection_fingerprint.py`.

Preserve the existing error diagnostic, HTTP status, exception chaining,
fail-closed behavior, and checker exit-code contract.

## Measured source

The REST handler on the specified base is:

