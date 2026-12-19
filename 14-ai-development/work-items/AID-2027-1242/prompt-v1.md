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
        - "14-ai-development/work-items/AID-2027-1242/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-13"
      last_verification_note: "Prompt snapshot for Issue #3229 (AID-2027-1242)."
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
    canonical_scope: "Executed prompt snapshot for Issue #3229 (AID-2027-1242)."
    canonical_scope_id: "ai-development/aid-2027-1242-prompt-v1"
    canonical_scope_keywords:
      - "prompt"
      - "issue-3229"
      - "aid-2027-1242"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Prompt Snapshot — AID-2027-1242 (Issue #3229)

## Executed Instruction

Complete Issue #3229 (`02-domain-model`/`09-security-governance`) Phase 1 stateless per-request authorization ruling against `origin/release/2026-12-13` (`858b0ca823d97bb715ff71c214cf31b658b41359`): tag §4.2 Leases and §4 Decision cache entries in `09-security-governance/scope-and-revocation-policy.md` and `09-security-governance/principal-actor-and-authorization-contract.md` (plus `docs/en/` and `docs/zh-CN/` mirrors) as `CANDIDATE (Phase 2)` (prohibited in Phase 1), update `09-security-governance/README.md` and `09-security-governance/phase1-stateless-authorization-ruling-and-adr.md` across mirrors, add machine-checkable conflict-matrix test `scripts/ci/test_phase1_stateless_auth_conflict_matrix.py`, and register `AID-2027-1242` (`manifest.yaml`, `prompt-v1.md`, `session-evidence.md`) without touching `crates/**`.
