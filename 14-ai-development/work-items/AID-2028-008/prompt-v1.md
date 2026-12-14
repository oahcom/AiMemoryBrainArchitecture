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
        - "14-ai-development/work-items/AID-2028-008/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-13"
      last_verification_note: "Prompt snapshot for Issue #4105 / PR #4108 (AID-2028-008)."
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
    canonical_scope: "Executed prompt snapshot for Issue #4105 / PR #4108 (AID-2028-008)."
    canonical_scope_id: "ai-development/aid-2028-008-prompt-v1"
    canonical_scope_keywords:
      - "prompt"
      - "security-governance"
      - "grace-rotation"
      - "clock-skew"
      - "issue-4105"
      - "aid-2028-008"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Prompt Snapshot — AID-2028-008 (Issue #4105 / PR #4108)

## Executed Instruction

Align `09-security-governance/threat-model-and-adversarial-test-plan.md` and `09-security-governance/audit-and-exception-governance.md` (plus `docs/en/` and `docs/zh-CN/` mirrors) on `origin/release/2026-12-13` for Issue `#4105` / PR `#4108` (`GRACE` rotation semantics restricted to historical archive/recovery replay verification of unrevoked prior keys, `ACTIVE` key required for signing and live protected requests, `REVOKED` overrides grace, and `uint64` UTC Unix-seconds clock-skew bounds pinned to `max_clock_skew_sec` / `30s` `[TO_VALIDATE]`), claim and register independent Work Item `AID-2028-008` bound to PR `#4108` / Issue `#4105` without modifying historical `AID-2027-081` or `crates/**`, and verify all local governance gates pass.
