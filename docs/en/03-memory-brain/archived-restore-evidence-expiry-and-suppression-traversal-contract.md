---
document_metadata:
  domain: "memory-brain"
  role: "design-specification"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #3518 (SR21-05): English mirror of archived restore prechecks, evidence expiry quarantine, and bounded suppression traversal contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "English mirror for Issue #3518 (SR21-05); runtime verification remains OPEN/Unverified."
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Non-Canonical"
    canonical_scope: "Fail-closed archived memory restore precheck sequence, expired-evidence quarantine, and cycle-safe bounded suppression traversal closing memory-lifecycle-manager restore-precheck and suppression-traversal sections"
    canonical_scope_id: "memory-brain/archived-restore-evidence-expiry-suppression-traversal"
    canonical_scope_keywords:
      - "archived-restore"
      - "evidence-expiry"
      - "suppression-traversal"
      - "sr21-05"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "03-memory-brain/archived-restore-evidence-expiry-and-suppression-traversal-contract.md"
    en: null
    zh-CN: "docs/zh-CN/03-memory-brain/archived-restore-evidence-expiry-and-suppression-traversal-contract.md"
  steward: "Architecture Governance"
---

# Archived Restore Prechecks, Evidence Expiry Quarantine, and Bounded Suppression Traversal Contract (`SR21-05`)

- Source: [Canonical root contract](../../../03-memory-brain/archived-restore-evidence-expiry-and-suppression-traversal-contract.md)
- Source revision: 87b071e74b7bfd8d787845a556f935291d87957a
- Chinese counterpart: [归档记忆恢复前置校验、证据过期隔离与有界抑制依赖图遍历契约](../../zh-CN/03-memory-brain/archived-restore-evidence-expiry-and-suppression-traversal-contract.md)
- Status: `Under-Review` / `Unverified` (Stage-1 Pure-Arch Contract for Issue `#3518` / `SR21-05`; binds to `I-05`, `I-06`, `I-13`, `I-16`, `I-20`, `I-22`, `I-23`, `I-24`; invariant set unchanged).

## 1. Archived Restore Prechecks & Evidence Expiry Quarantine

- Fail-closed order: (1) `provenance_parent_ids` (`ERR_RESTORE_PROVENANCE_UNVERIFIABLE`), (2) live `caller_scope_id` + `current_permission_epoch` (`ERR_RESTORE_SCOPE_OR_EPOCH_DENIED`), (3) transitive `evaluated_forget_fence_gen` (`FORGOTTEN_OR_REVOKED_BLOCKED` / `ERR_RESTORE_BLOCKED_BY_FORGET_OR_REVOKED_EVIDENCE`), (4) `EXPIRED_REQUIRES_REVALIDATION` sets orthogonal `RestoreDisposition = RESTORED_NEEDS_REVALIDATION` with `Owner E` `revalidation_ticket_id` while keeping `MemoryLifecycle = Archived` (never an 8th lifecycle state, `I-06`); only `VALID_CURRENT` permits CAS `Archived -> Active` (`ERR_RESTORE_CONCURRENT_FENCE_OR_EPOCH_CONFLICT`).

## 2. Bounded Suppression Traversal & Gates (`GATE-SR21-05-01`..`06`)

- Shares one canonical bounded suppression traversal state machine and `ERR_SUPP_TRAV_*` error taxonomy with `03-memory-brain/canonical-read-snapshot-and-bounded-suppression-traversal-contract.md` §3: Phase 0 `FENCE_ARMED` (`O(1)` atomic `ActiveSuppressionFence`) -> Phase 1 `DRAINING_CHUNKED_FENCED` (deterministic cycle-safe BFS with `[TO_VALIDATE]` caps `max_traversal_depth: 16`, `max_visited_nodes` / `max_total_nodes_per_job: 100000`, `max_traversal_wall_clock_ms`, and per-batch `500/2000/4096/20ms`) -> `COMPLETED`. Overflow enters `SUPPRESSION_TRAVERSAL_OVERFLOW_FENCED` -> Tier 1 `DRAINING_CHUNKED_FENCED` (`checkpoint_frontier_cursor`) -> Tier 2 `SCOPE_QUARANTINE_FENCED` (alias `FAILED_NEEDS_INTERVENTION`, P0 alert), keeping `ActiveSuppressionFence` armed until `COMPLETED`.
- `GATE-SR21-05-01..06` verify 3-hop zombie block, expired quarantine, CAS/epoch races, cycle BFS, fenced overflow, and crash recovery + `I-23`/`I-24`.
<!-- Aimba-Supersedes-Reconciliation: #3918 (077af476a51a7694ba823cc90ae14c69aeaf7672) -->
