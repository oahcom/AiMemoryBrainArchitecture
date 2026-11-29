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
        - "14-ai-development/work-items/AID-2026-407/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-28"
      last_verification_note: "The session identifier is recorded as supplied. Original prompt and response transcripts were not preserved as verbatim records. Prompt provenance remains NOT_VERIFIED."
    usage_status: Active
    modification_status: Modified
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
    canonical_scope: "Session evidence record for the AID-2026-407 manifest blob-pin ratchet repair."
    canonical_scope_id: "ai-development/aid-2026-407-session-evidence"
    canonical_scope_keywords:
      - "AID-2026-407"
      - "session evidence"
      - "manifest blob pins"
      - "repository hygiene"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    source_absence_reason: null
    en: null
    zh-CN: null
    mirrors: []
  steward: "Architecture Governance"
---

# Session Evidence — AID-2026-407

## Session role / use case

- Role: IMPLEMENTER.
- Use case: repository hygiene CI repair covering manifest blob-pin diagnostic filtering, failure-set ratchet wiring, unresolved-ledger ratchet wiring, and regression tests.

## Actual AI input

NOT_RECORDED

The original implementation-session input transcript was not preserved as a verbatim record.

The original executed prompt is therefore not reproduced in this evidence artifact. The associated prompt snapshot file transparently records this absence and does not claim to be a reconstruction of the original platform transmission.

Prompt provenance remains `NOT_VERIFIED`.

## AI-visible output

NOT_RECORDED

The original implementation-session output transcript was not preserved as a verbatim record.

The exact patch content submitted in PR #1634 is the authoritative proposed repository change. This evidence file does not claim to reproduce an unavailable historical model response.

## Implementing session

The implementing session identity recorded for this work is:

implementing_ai_session: 6b0bbdf7-6a50-83ec-b206-84863132cfdc

The session identifier is recorded as supplied. This document does not claim independent verification of the platform session transcript.

## Work-item identity

The work item is registered under:

- Work item: `AID-2026-407`
- Tracking Issue: `#1350`
- Pull request: `#1634`
- Repository: `oahcom/AiMemoryBrainArchitecture`

The earlier provisional work-item identity `AID-2026-404` belongs to the separate #1626 historical Issue declaration validation work item merged through PR #1641. This repository hygiene work is registered separately as AID-2026-407.

## Execution-side work and measurements

The execution-side implementation and test operations are associated with PR #1634.

The following implementation scope is recorded:

- Diagnostic filtering separates blob-pin findings from unresolved-ledger findings.
- The unresolved baseline ratchet is wired into the repository hygiene workflow.
- Wrapped-command exit 2 is classified as INCOMPLETE.
- Unclassified checker output is classified as INCOMPLETE.
- The candidate differential scan, advisory historical-base measurement, and candidate exit-1 tolerance are preserved.

The following files are recorded as implementation files:

- `.github/workflows/repository-hygiene.yml`
- `scripts/ci/filter_manifest_blob_pin_diagnostics.py`
- `scripts/ci/test_repository_hygiene_ratchet.py`
- `scripts/ci/gate_ratchet.py`

No claim is made in this record that the final post-conflict package has passed all CI checks.

No independent review, merge, or Owner acceptance is asserted.

## Scope boundary

The checker classification and existing baseline entries remain unchanged.

The following files are outside the implementation scope:

- `scripts/ci/check_manifest_blob_pins.py`
- `scripts/ci/baselines/manifest-blob-pins.txt`
- `scripts/ci/baselines/manifest-blob-pins-unresolved.txt`
- AID-2026-268 and all other Work Item manifests.
