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
        - "14-ai-development/work-items/AID-2027-1245/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-13"
      last_verification_note: "Prompt snapshot for Issue #4087 / PR #4083 (AID-2027-1245)."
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
    canonical_scope: "Executed prompt snapshot for Issue #4087 / PR #4083 (AID-2027-1245)."
    canonical_scope_id: "ai-development/aid-2027-1245-prompt-v1"
    canonical_scope_keywords:
      - "prompt"
      - "issue-4087"
      - "pr-4083"
      - "aid-2027-1245"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Executed Prompt Snapshot — AID-2027-1245 (Issue #4087 / PR #4083)

Complete compliance remediation for PR #4083 (tracking Issue #4087, re-anchoring `04-memory-compiler/event-store-contract.md` §5.1 cross-module `commit_watermark` handoff and `ES-NEG-07` `ATTESTATION_INVALID` on `release/2026-12-13` `858b0ca823d97bb715ff71c214cf31b658b41359`):

1. Verify bilingual `Source revision` freshness across `04-memory-compiler/event-store-contract.md`, `docs/en/04-memory-compiler/event-store-contract.md`, and `docs/zh-CN/04-memory-compiler/event-store-contract.md`.
2. Atomically claim `AID-2027-1245` bound to PR #4083 via `scripts/ci/claim_work_item.py` (`refs/heads/aid-claims/AID-2027-1245` + `work-item-claims` B-ledger projection).
3. Author `14-ai-development/work-items/AID-2027-1245/manifest.yaml`, `14-ai-development/work-items/AID-2027-1245/prompt-v1.md`, and `14-ai-development/work-items/AID-2027-1245/session-evidence.md` bound solely to tracking Issue `#4087`, with pre-review `PENDING` review block and exact blob/SHA-256/byte pins.
4. Update PR #4083 body with `BILINGUAL-MANIFEST: COMPLETE`, `Closes #4087`, `Related issue(s): #4087`, and Session Evidence block, and verify all 8 local governance gates pass (`EXIT=0`).
