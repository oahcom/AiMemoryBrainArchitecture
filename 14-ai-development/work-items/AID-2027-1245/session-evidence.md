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
      last_verification_note: "Records Issue #4087 / PR #4083 04-memory-compiler event-store-contract handoff binding and AID-2027-1245 registration; not Owner ratification."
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
    canonical_scope: "Informative worker-session provenance for Issue #4087 and AID-2027-1245."
    canonical_scope_id: "ai-development/aid-2027-1245-session-evidence"
    canonical_scope_keywords:
      - "session-evidence"
      - "issue-4087"
      - "pr-4083"
      - "aid-2027-1245"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Session Evidence — AID-2027-1245 (Issue #4087 / PR #4083)

## Work item

- **Work Item ID:** `AID-2027-1245`
- **Issue:** `#4087`
- **Pull Request:** `#4083`
- **Base Branch / SHA:** `release/2026-12-13` (`858b0ca823d97bb715ff71c214cf31b658b41359`)
- **Source Branch:** `feat/issue-3120-event-store-contract`
- **Claim Ref:** `refs/heads/aid-claims/AID-2027-1245` (`b0f29ef3c28a128a9459b7054d021b839fbdbcf0`)
- **Date:** `2026-12-13`

## Session role / use case

AI-assisted normative documentation ratification and Work Item provenance registration for Issue `#4087` / PR `#4083` (`AID-2027-1245`) targeting `release/2026-12-13`.

## Session identity

- `implementing_ai_session`: `NOT_EXPOSED_BY_PLATFORM` (platform session ID not exposed to the worker execution environment; see `manifest.yaml` `session_reference_status: NOT_RECORDED`).

## Actual AI input

Captured verbatim in `14-ai-development/work-items/AID-2027-1245/prompt-v1.md` (SHA-256 `49cdc81c41cd0dd66c3a801080c2527aa84c6b05a5c9fefd28360ad1820810a8`, 2584 bytes, Git blob `657b8701c441be26907cab6f3eb453e3e985709f`).

## AI-visible output

1. Bound §5.1 cross-module `commit_watermark` handoff (citing `10-storage-consistency/sqlite-durability-profile-v1-intent-lease-fencing-contract.md` as `Draft` / `Informative`) and `ES-NEG-07` (`ATTESTATION_REJECTED`, mapping missing attestation to registered `INVALID_REQUEST_SYNTAX` and cryptographic failure to `SIGNATURE_INVALID`, preserving both `gateway-attested` and `producer-signed` modes, and adding §2.1/§2.2 state machine transitions and precedence) across the active normative successor and bilingual mirrors (preserving frozen DM-14 archive files untouched):
   - `04-memory-compiler/event-store-contract.md` (blob `53eec73bc25898c3254a37690d18d10bf701a3bb`)
   - `docs/en/04-memory-compiler/event-store-contract.md` (blob `ff6636d710af6db346b768441603fda145e49e95`)
   - `docs/zh-CN/04-memory-compiler/event-store-contract.md` (blob `369dde65806138c9c477d096e61f466d93cf168e`)
2. Registered Work Item bundle `14-ai-development/work-items/AID-2027-1245/manifest.yaml`, `14-ai-development/work-items/AID-2027-1245/prompt-v1.md`, and `14-ai-development/work-items/AID-2027-1245/session-evidence.md`, bound to PR `#4083` via `refs/heads/aid-claims/AID-2027-1245` (`b0f29ef3c28a128a9459b7054d021b839fbdbcf0`) and tracking Issue `#4087`.
