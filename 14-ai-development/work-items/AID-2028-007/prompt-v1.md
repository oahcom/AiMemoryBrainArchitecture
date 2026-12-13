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
        - "14-ai-development/work-items/AID-2028-007/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-13"
      last_verification_note: "Prompt snapshot for Issue #4126 (AID-2028-007)."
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
    canonical_scope: "Executed prompt snapshot for Issue #4126 (AID-2028-007)."
    canonical_scope_id: "ai-development/aid-2028-007-prompt-v1"
    canonical_scope_keywords:
      - "prompt"
      - "adr"
      - "stateless-authorization"
      - "issue-4126"
      - "aid-2028-007"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Prompt Snapshot — AID-2028-007 (Issue #4126)

## Executed Instruction

Align `09-security-governance/phase1-stateless-authorization-ruling-and-adr.md` and its `docs/en/` and `docs/zh-CN/` mirrors on `origin/release/2026-12-13` for Issue `#4126` (replacing stale closed PR `#3054` pointers with `#4126 / #3229`, adding `02-domain-model/scope-and-permission-model.md` to Section 6 sync tracking, clarifying historical `e479371c` line-anchor attribution vs PR `#3353` merge-base `dee449a0`, and documenting explicit Owner I `ScopeBinding` tuple inheritance), claim and register Work Item `AID-2028-007` bound to Issue `#4126`, and verify all local governance gates pass with zero edits to `crates/**` or historical `AID-2027-110`.
