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
        - "14-ai-development/work-items/AID-2027-1240/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-13"
      last_verification_note: "Prompt snapshot for Issue #3101 (AID-2027-1240)."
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
    canonical_scope: "Executed prompt snapshot for Issue #3101 (AID-2027-1240)."
    canonical_scope_id: "ai-development/aid-2027-1240-prompt-v1"
    canonical_scope_keywords:
      - "prompt"
      - "issue-3101"
      - "aid-2027-1240"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Executed Prompt Snapshot — AID-2027-1240 (Issue #3101)

Close the remaining pure-architecture convergence gaps for P0 Issue `#3101` on `origin/release/2026-12-13` (`858b0ca823d97bb715ff71c214cf31b658b41359`):

1. Add normative `§15.1` (`#partial-scope-projection-and-anti-leakage`) to `09-security-governance/scope-and-revocation-policy.md` and `docs/zh-CN/09-security-governance/scope-and-revocation-policy.md`, formally recording `#1191` Option C (`claim_revision_refs` as sole authoritative membership set) and resolving the dangling `#partial-scope-projection-and-anti-leakage` anchor from `09-security-governance/partial-scope-projection-addendum.md`.
2. Update `05-memory-runtime/working-set-and-cache.md` and `docs/zh-CN/05-memory-runtime/working-set-and-cache.md` (§7) to require `projection_kind` (`CANONICAL | PARTIAL_SCOPE_PROJECTION`) and `authorized_scope_fingerprint` cache-key isolation and immediate invalidation on `PERMISSION_EPOCH_RESYNC_FAILED`.
3. Update `08-bmcp-protocol/mcp-transport-and-memory-read-contract.md` and `08-bmcp-protocol/mcp-transport-and-memory-read-contract.en.md` (§4.5) to mandate `MemoryReadPort` non-canonical projection discrimination (`projection_mode: "PARTIAL_SCOPE_PROJECTION"`, `is_canonical_memory_version: false`, `aggregate_derivation_policy: "DERIVED_FROM_AUTHORIZED_CLAIMS_ONLY"`, fail-closed `NON_CANONICAL_PROJECTION_CONTRACT_VIOLATION` / `SCOPE_PROJECTION_DENIED`).
4. Register `14-ai-development/work-items/AID-2027-1240/{manifest.yaml,prompt-v1.md,session-evidence.md}` and pass all local governance gates (`check_document_management.py`, `check_bilingual_docs.py`, `check_repository_hygiene.py`, `check_work_item_uniqueness.py`).
