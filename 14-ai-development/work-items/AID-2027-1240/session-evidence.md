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
        - "14-ai-development/work-items/AID-2027-1240/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-13"
      last_verification_note: "Records Issue #3101 cross-layer PermissionEpoch & #1191 Option C convergence and AID-2027-1240 registration; not Owner ratification."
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
    canonical_scope: "Informative worker-session provenance for Issue #3101 and AID-2027-1240."
    canonical_scope_id: "ai-development/aid-2027-1240-session-evidence"
    canonical_scope_keywords:
      - "session-evidence"
      - "issue-3101"
      - "aid-2027-1240"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Session Evidence — AID-2027-1240 (Issue #3101)

## Work item

- **Work Item ID:** `AID-2027-1240`
- **Issue:** `#3101` (tracking Issue `#4085`)
- **Pull Request:** `#4080`
- **Base Branch / SHA:** `release/2026-12-13` (`858b0ca823d97bb715ff71c214cf31b658b41359`)
- **Source Branch:** `docs/issue-3101-permission-epoch-partial-scope`
- **Claim Ref:** `refs/heads/aid-claims/AID-2027-1240` (`28a8cbeb5bd9bea58b6f8386325c49e1cecf5c04`)
- **PR Binding Event Ref:** `refs/heads/aid-claim-events/AID-2027-1240/20261213T013115Z-67a5cae33efc` (`d1d0952bab3cef53512ce41e157d916f628c3d83`)
- **Date:** `2026-12-13`

## Session role / use case

Pure-architecture specification convergence for P0 Issue `#3101` (`09-security-governance`, `05-memory-runtime`, `08-bmcp-protocol`) and Work Item provenance registration (`AID-2027-1240`) targeting `release/2026-12-13`.

## Session identity

- `implementing_ai_session`: `NOT_EXPOSED_BY_PLATFORM` (platform session ID not exposed to the worker execution environment; see `manifest.yaml` `session_reference_status: NOT_RECORDED`).

## Actual AI input

Captured verbatim in `14-ai-development/work-items/AID-2027-1240/prompt-v1.md` (SHA-256 `4994fe0454de032dbc18f9b7134bf06f68567e567307d2b5d01a548e8ee15060`, 3003 bytes, Git blob `5fcfb63de35b3fe9f016edd6a713e7c2f17c6f3f`).

## AI-visible output

1. Added normative `§15.1` (`#partial-scope-projection-and-anti-leakage`) to `09-security-governance/scope-and-revocation-policy.md` (blob `43feacc12206bae4efa8f369a47ea415929047f8`), `docs/en/09-security-governance/scope-and-revocation-policy.md` (blob `55d25c36034eca23c4844925ffe2c894d61a2b03`), and `docs/zh-CN/09-security-governance/scope-and-revocation-policy.md` (blob `26fc79263cf441a639abfea241a77c11743780f7`), formally recording `#1191` Option C, clarifying that the security governance boundary (I) owns the anti-oracle `RESOURCE_NOT_FOUND` vs. `SCOPE_PROJECTION_DENIED` decision, and resolving the dangling `#partial-scope-projection-and-anti-leakage` anchor from `09-security-governance/partial-scope-projection-addendum.md`.
2. Updated `05-memory-runtime/working-set-and-cache.md` (blob `7f4d2019bafc4c6d61cd0ef4d1022dde616f6b81`), `docs/en/05-memory-runtime/working-set-and-cache.md` (blob `c975ef461dad98161f911dfa54d400f7f32028e4`), and `docs/zh-CN/05-memory-runtime/working-set-and-cache.md` (blob `fdc56277e5686b7bf80f925870ff521a414185ed`) to require `projection_kind` (`CANONICAL | PARTIAL_SCOPE_PROJECTION`) and `authorized_scope_fingerprint` cache-key isolation and immediate invalidation on `PERMISSION_EPOCH_RESYNC_FAILED`, positioned at the end of `## 8` before `## 9. Permission Revocation` so existing `AID-2026-345` carrier anchor line 106 remains unshifted.
3. Updated `08-bmcp-protocol/mcp-transport-and-memory-read-contract.md` (blob `110da7c90d8a90ae0d29e4c766ebddf2a9e94495`) and `08-bmcp-protocol/mcp-transport-and-memory-read-contract.en.md` (blob `988ca19d3ff10a1659fea558f64200134201bf6f`) §4.5 to mandate `MemoryReadPort` non-canonical projection discrimination (`projection_mode`, `is_canonical_memory_version: false`, `aggregate_derivation_policy`, fail-closed `NON_CANONICAL_PROJECTION_CONTRACT_VIOLATION`, and preserving Layer-09 anti-oracle `RESOURCE_NOT_FOUND` / `SCOPE_PROJECTION_DENIED` decisions without override).
4. Registered Work Item files `14-ai-development/work-items/AID-2027-1240/manifest.yaml`, `14-ai-development/work-items/AID-2027-1240/prompt-v1.md`, and `14-ai-development/work-items/AID-2027-1240/session-evidence.md` bound to `refs/heads/aid-claims/AID-2027-1240` and PR `#4080` (`refs/heads/aid-claim-events/AID-2027-1240/20261213T013115Z-67a5cae33efc`).
