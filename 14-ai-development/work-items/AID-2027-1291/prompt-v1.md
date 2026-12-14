---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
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
        - "14-ai-development/work-items/AID-2027-1291/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-13"
      last_verification_note: "Prompt snapshot for Issue #4135 / #4109 C-05 (AID-2027-1291)."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Executed prompt snapshot for Issue #4135 / #4109 C-05 (AID-2027-1291)."
    canonical_scope_id: "ai-development/aid-2027-1291-prompt-v1"
    canonical_scope_keywords:
      - "prompt"
      - "issue-4135"
      - "issue-4109"
      - "cm18-05"
      - "aid-2027-1291"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Executed Prompt Snapshot — AID-2027-1291 (Issue #4135 / #4109 C-05)

Open and synchronize an isolated pure-architecture documentation PR (#4134) targeting `release/2026-12-13` (`2cf0ae521e10e93bd58289a4d2dc4d00aa0838f3`) for Issue `#4135` (tracking umbrella `#4109` item C-05: CM18-05 threshold alignment) without modifying `06-memory-context/context-versioning.md` (or its mirrors) and with zero `crates/**`, `benchmarks/**`, `*.rs`, or `Cargo.*` changes:

1. `06-memory-context/context-delta-retention-snapshot-hash-and-gap-fallback-contract.md`
2. `docs/en/06-memory-context/context-delta-retention-snapshot-hash-and-gap-fallback-contract.md`
3. `docs/zh-CN/06-memory-context/context-delta-retention-snapshot-hash-and-gap-fallback-contract.md`

Explicitly declare that Phase 1 normative effective fallback thresholds are governed by `06-memory-context/context-versioning.md` §7 (`C_span > 50`, `C_bytes >= 0.70`), and that `max_delta_chain_len_for_catchup: 128 [TO_VALIDATE]` and `max_cumulative_delta_to_snapshot_bytes_ratio: 0.75 [TO_VALIDATE]` serve solely as conservative upper bounds pending calibration and MUST NOT relax the governing contract's effective thresholds. Sync the `Source revision` / `源版本` bilingual mirror headers and verify all assertions in `06-memory-context/reference-model/test_context_delta_retention_contract.py` pass.

Register Work Item `AID-2027-1291` backed by PR-bound atomic claim ref `refs/heads/aid-claims/AID-2027-1291` (`pull_request_number: 4134`), author `manifest.yaml`, `prompt-v1.md`, and `session-evidence.md` with exact blob/SHA-256/byte pins, verify all local governance and conformance gates, update PR #4134 body with complete Session Evidence metadata referencing `#4135`, and push cleanly.
