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
        - "14-ai-development/work-items/AID-2027-1206/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-12"
      last_verification_note: "Prompt snapshot for Issue #3947 / PR #4044 (AID-2027-1206)."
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
    canonical_scope: "Executed prompt snapshot for Issue #3947 / PR #4044 (AID-2027-1206)."
    canonical_scope_id: "ai-development/aid-2027-1206-prompt-v1"
    canonical_scope_keywords:
      - "prompt"
      - "issue-3947"
      - "pr-4044"
      - "aid-2027-1206"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Executed Prompt Snapshot — AID-2027-1206 (Issue #3947 / PR #4044)

Open the deferred 2-file follow-up PR for Issue #3947 aligning `ForgetFenceCursor` to the 4-tuple `(fence_scope_key, forget_operation_id, fence_generation, target_set_digest)` across the active `08-bmcp-protocol` H-RJ-HW-01 bilingual contract pair targeting `release/2026-12-12` (`a36c675db317fcd6d68529ceed2d7e8904271d22`):

1. `08-bmcp-protocol/h-rj-hw-01-typed-watermark-and-fence-binding-contract.md` (1 occurrence)
2. `08-bmcp-protocol/h-rj-hw-01-typed-watermark-and-fence-binding-contract.zh-CN.md` (1 occurrence + update `源版本` to the new English root blob SHA)

Explicitly exclude the frozen DM-14 historical archive `08-bmcp-protocol/phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract.md` (preserve verbatim in-place; superseded by the active bilingual contract pair above).

Claim a fresh `AID-2027-*` work item ID bound directly to PR #4044 via `scripts/ci/claim_work_item.py`, author `14-ai-development/work-items/AID-2027-1206/manifest.yaml`, `14-ai-development/work-items/AID-2027-1206/prompt-v1.md`, and `14-ai-development/work-items/AID-2027-1206/session-evidence.md` with exact blob/SHA-256/byte pins, and run repository hygiene, work-item manifest schema, work-item claims, and work-item uniqueness validators.
