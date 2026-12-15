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
        - "14-ai-development/work-items/AID-2027-1244/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-13"
      last_verification_note: "Prompt snapshot for Issue #4086 / PR #4082 (AID-2027-1244)."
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
    canonical_scope: "Executed prompt snapshot for Issue #4086 / PR #4082 (AID-2027-1244)."
    canonical_scope_id: "ai-development/aid-2027-1244-prompt-v1"
    canonical_scope_keywords:
      - "prompt"
      - "issue-4086"
      - "pr-4082"
      - "aid-2027-1244"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Executed Prompt Snapshot — AID-2027-1244 (Issue #4086 / PR #4082)

Complete compliance remediation for PR #4082 (tracking Issue #4086, re-anchoring `02-domain-model/scope-and-permission-model.md` §17.3 Structural Compatibility Truth Table `SP-STR-01`..`SP-STR-05`, `SP-NEG-02`, and `SP-NEG-04` on `release/2026-12-13` `858b0ca823d97bb715ff71c214cf31b658b41359`):

1. Calibrate `Source revision` / `源版本` pointers in `docs/en/02-domain-model/scope-and-permission-model.md` and `docs/zh-CN/02-domain-model/scope-and-permission-model.md` to exact root blob SHA `8347cecd6b5e5ab4be2ac5d068434174bc4f2813`.
2. Atomically claim `AID-2027-1244` bound to PR #4082 via `scripts/ci/claim_work_item.py` (`refs/heads/aid-claims/AID-2027-1244` + `work-item-claims` B-ledger projection).
3. Author `14-ai-development/work-items/AID-2027-1244/manifest.yaml`, `14-ai-development/work-items/AID-2027-1244/prompt-v1.md`, and `14-ai-development/work-items/AID-2027-1244/session-evidence.md` bound solely to tracking Issue `#4086`, with pre-review `PENDING` review block and exact blob/SHA-256/byte pins.
4. Update PR #4082 body with `BILINGUAL-MANIFEST: COMPLETE`, `Closes #4086`, `Related issue(s): #4086`, and Session Evidence block, and verify all 8 local governance gates pass (`EXIT=0`).
