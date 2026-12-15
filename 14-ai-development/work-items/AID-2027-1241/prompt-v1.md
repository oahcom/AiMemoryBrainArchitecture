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
        - "14-ai-development/work-items/AID-2027-1241/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-13"
      last_verification_note: "Prompt snapshot for Issue #3223 (AID-2027-1241)."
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
    canonical_scope: "Executed prompt snapshot for Issue #3223 (AID-2027-1241)."
    canonical_scope_id: "ai-development/aid-2027-1241-prompt-v1"
    canonical_scope_keywords:
      - "prompt"
      - "issue-3223"
      - "aid-2027-1241"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Prompt Snapshot — AID-2027-1241 (Issue #3223)

## Executed Instruction

Complete Issue #3223 (`08-bmcp-protocol`/`09-security-governance`) pure-architecture contract closure against `origin/release/2026-12-13` (`858b0ca823d97bb715ff71c214cf31b658b41359`): add the 1-to-1 Zero-Byte Fail-Closed Deterministic Error Code Mapping SSOT (§5.2) and machine-checkable State Transition Table & Negative Boundary Matrix (§6.1) to `08-bmcp-protocol/production-read-path-authority-and-restore-fence-gating-contract.md` and its `docs/en/` and `docs/zh-CN/` mirrors, add machine-checkable unit test `scripts/ci/test_bmcp_read_path_restore_fence_contract.py`, and register `AID-2027-1241` (`manifest.yaml`, `prompt-v1.md`, `session-evidence.md`) without touching `crates/**`.
