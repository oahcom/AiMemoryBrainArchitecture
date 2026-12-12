---
document_metadata:
  domain: ai-development
  role: work-record
  steward: NOT_ASSIGNED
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
      last_verification_note: "Records Issue #3947 / PR #4044 08-bmcp-protocol ForgetFenceCursor 4-tuple alignment and AID-2027-1206 registration; not Owner ratification."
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
    canonical_scope: "Informative worker-session provenance for Issue #3947 and AID-2027-1206."
    canonical_scope_id: "ai-development/aid-2027-1206-session-evidence"
    canonical_scope_keywords:
      - "session-evidence"
      - "issue-3947"
      - "pr-4044"
      - "aid-2027-1206"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Session Evidence — AID-2027-1206 (Issue #3947 / PR #4044)

## Work item

- **Work Item ID:** `AID-2027-1206`
- **Issue:** `#3947` (deferred `08-bmcp-protocol` follow-up from PR `#3950`)
- **Pull Request:** `#4044`
- **Base Branch / SHA:** `release/2026-12-12` (`d3e905a7ae05f081f820192fbeb14b87ca3b11b0`)
- **Source Branch:** `docs/issue-3947-bmcp-fence-cursor-4tuple`
- **Claim Ref:** `refs/heads/aid-claims/AID-2027-1206` (`1c9af347f68d40da8903123b18a8637ad763a559`)
- **Date:** `2026-12-12`

## Session role / use case

AI-assisted normative documentation alignment and Work Item provenance registration for Issue #3947 / PR #4044 (`AID-2027-1206`) targeting `release/2026-12-12`.

## Session identity

- `implementing_ai_session`: `NOT_EXPOSED_BY_PLATFORM` (platform session ID not exposed to the worker execution environment; see `manifest.yaml` `session_reference_status: NOT_RECORDED`).

## Actual AI input

Captured verbatim in `14-ai-development/work-items/AID-2027-1206/prompt-v1.md` (SHA-256 `a1417d92796e50e6dc3923ae4d8e46fa21f926233287b10fc8a1a4284a1f6896`, 2663 bytes, Git blob `66858d564bbb9cb379c79d9bf52c6626ca316098`).

## AI-visible output

1. Aligned `ForgetFenceCursor` from 3-tuple `(forget_operation_id, fence_generation, target_set_digest)` to canonical 4-tuple `(fence_scope_key, forget_operation_id, fence_generation, target_set_digest)` across the active `08-bmcp-protocol` H-RJ-HW-01 bilingual contract pair:
   - `08-bmcp-protocol/h-rj-hw-01-typed-watermark-and-fence-binding-contract.md` (blob `f0f47d4d0b2a356a8a1a4b565ff61f64e88946ca`)
   - `08-bmcp-protocol/h-rj-hw-01-typed-watermark-and-fence-binding-contract.zh-CN.md` (blob `75a643659240dd6b3c02b17c053758d849da7814`, `源版本` updated to `f0f47d4d0b2a356a8a1a4b565ff61f64e88946ca`)
   - Note: `08-bmcp-protocol/phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract.md` (2,826L) is a frozen DM-14 `historical-archive` document preserved verbatim in-place (superseded by the active bilingual pair above).
2. Registered Work Item bundle `14-ai-development/work-items/AID-2027-1206/manifest.yaml`, `14-ai-development/work-items/AID-2027-1206/prompt-v1.md`, and `14-ai-development/work-items/AID-2027-1206/session-evidence.md`, bound to PR `#4044` via `refs/heads/aid-claims/AID-2027-1206`.
