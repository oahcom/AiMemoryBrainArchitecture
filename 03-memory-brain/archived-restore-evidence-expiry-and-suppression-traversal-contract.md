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
        - "Issue #3518 (SR21-05): ArchivedRestoreAndEvidenceExpiryContract and BoundedSuppressionTraversalContract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-Arch Stage-1 normative contract resolving Issue #3518 (SR21-05); runtime conformance remains OPEN/Unverified."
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
    canonical_status: "Candidate"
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
    source: null
    en: "docs/en/03-memory-brain/archived-restore-evidence-expiry-and-suppression-traversal-contract.md"
    zh-CN: "docs/zh-CN/03-memory-brain/archived-restore-evidence-expiry-and-suppression-traversal-contract.md"
  steward: "Architecture Governance"
---

# Archived Restore Prechecks, Evidence Expiry Quarantine, and Bounded Suppression Traversal Contract (`SR21-05`)

> **Status**: `Under-Review` / `Unverified` (Pure-Architecture Stage-1 Normative Contract for Issue `#3518` / `SR21-05`)
> **Authority & Boundaries**: Complements `03-memory-brain/memory-lifecycle-manager.md` (restore-precheck and suppression-traversal sections) via deferred Stage-2 back-links for zero file collision. Strictly binds to `I-05`, `I-06`, `I-13`, `I-16`, `I-20`, `I-22`, `I-23`, `I-24`; does **not** introduce new invariants beyond `I-01..I-24`.

## 1. `ArchivedRestoreAndEvidenceExpiryContract` (`I-05`, `I-06`, `I-13`, `I-16`, `I-20`)

- **Strict Fail-Closed Precheck Sequence**:
  1. **Provenance Integrity (`I-05`)**: Verify `provenance_parent_ids` chain completeness; corruption MUST fail with `ERR_RESTORE_PROVENANCE_UNVERIFIABLE`.
  2. **Live Scope & Epoch Check (`I-13`)**: Evaluate live `caller_scope_id` and `current_permission_epoch` (ignoring stale archived ACLs); denial MUST return `ERR_RESTORE_SCOPE_OR_EPOCH_DENIED`.
  3. **Transitive ForgetFence Check (`I-20`)**: Verify target and all transitive ancestors against `evaluated_forget_fence_gen`; any forgotten/revoked ancestor MUST set `EvidenceExpiryStatus = FORGOTTEN_OR_REVOKED_BLOCKED` and reject with `ERR_RESTORE_BLOCKED_BY_FORGET_OR_REVOKED_EVIDENCE` (preventing Zombie-Restore).
  4. **Evidence Expiry & Atomic CAS (`I-06`, `I-16`)**: `EXPIRED_REQUIRES_REVALIDATION` MUST set the orthogonal restore quarantine disposition `RestoreDisposition = RESTORED_NEEDS_REVALIDATION` with an `Owner E` `revalidation_ticket_id` while keeping `MemoryLifecycle = Archived` (excluded from verified fact retrieval; `RESTORED_NEEDS_REVALIDATION` is strictly a `RestoreDisposition` / quarantine status and MUST NOT be modeled as an 8th `MemoryLifecycle` state). Only `VALID_CURRENT` permits atomic CAS `Archived -> Active`; concurrent fence/epoch races return `ERR_RESTORE_CONCURRENT_FENCE_OR_EPOCH_CONFLICT`.

## 2. `BoundedSuppressionTraversalContract` (`I-16`, `I-20`, `I-22`)

- **Unified State Machine Alignment**: Shares one canonical bounded suppression traversal state machine and error taxonomy (`ERR_SUPP_TRAV_*`) with `03-memory-brain/canonical-read-snapshot-and-bounded-suppression-traversal-contract.md` §3: Phase 0 `FENCE_ARMED` (`O(1)` atomic `ActiveSuppressionFence` installation) -> Phase 1 `DRAINING_CHUNKED_FENCED` -> `COMPLETED`, with fail-closed overflow/escalation states `SUPPRESSION_TRAVERSAL_OVERFLOW_FENCED` and `SCOPE_QUARANTINE_FENCED` (alias `FAILED_NEEDS_INTERVENTION`). `ActiveSuppressionFence` MUST remain armed until `COMPLETED`.
- **Deterministic Cycle-Safe BFS**: Lexicographically ordered out-edges, global `visited` set, and `cycle_edges_detected` counter.
- **Unified `[TO_VALIDATE]` Capacity Caps (`I-22`)**: `max_traversal_depth` (`16`), `max_visited_nodes` (alias `max_total_nodes_per_job`: `100000`), `max_traversal_wall_clock_ms` (with per-batch bounds `max_nodes_per_batch: 500`, `max_edges_per_batch: 2000`, `max_in_memory_frontier_nodes: 4096`, `inter_batch_yield_ms: 20`).
- **`I-20` Fail-Closed Overflow Escalation**: Exceeding any cap MUST NOT silently truncate and return `OK`; it MUST atomically transition to `SUPPRESSION_TRAVERSAL_OVERFLOW_FENCED` (emitting the corresponding `ERR_SUPP_TRAV_*` diagnostic and keeping `ActiveSuppressionFence` armed to block downstream reads/restores) with 2-tier recovery:
  - **Tier 1 (`DRAINING_CHUNKED_FENCED`)**: Idempotent chunked drain via persisted `checkpoint_frontier_cursor` until 100% suppression reaches `COMPLETED` (`I-16`).
  - **Tier 2 (`SCOPE_QUARANTINE_FENCED` / `FAILED_NEEDS_INTERVENTION`)**: Retry exhaustion or unrecoverable failure escalates to scope-level quarantine, keeps `ActiveSuppressionFence` armed, and triggers a P0 alert.

## 3. Falsifiable Acceptance Gates (`GATE-SR21-05-01`..`06`)

- `GATE-SR21-05-01`: Zombie-restore blocked when a 3-hop transitive ancestor is forgotten (`ERR_RESTORE_BLOCKED_BY_FORGET_OR_REVOKED_EVIDENCE`, `I-05`/`I-20`).
- `GATE-SR21-05-02`: Expired-evidence restore sets `RestoreDisposition = RESTORED_NEEDS_REVALIDATION` while preserving `MemoryLifecycle = Archived` (never creating an 8th lifecycle state) and is excluded from verified fact retrieval (`I-06`).
- `GATE-SR21-05-03`: Stale `PermissionEpoch` rejected and concurrent `Forget`/restore CAS races preserve idempotent replay (`I-13`/`I-16`/`I-20`).
- `GATE-SR21-05-04`: Self-loop and 3-cycle dependency graphs terminate deterministically under cycle-safe BFS with zero nondeterminism (`I-20`/`I-22`).
- `GATE-SR21-05-05`: Depth, node, and wall-clock overflows all enter `SUPPRESSION_TRAVERSAL_OVERFLOW_FENCED` while blocking deep-descendant reads/restores (`I-20`).
- `GATE-SR21-05-06`: Chunked-drain crash recovery idempotence, retry-exhaustion `SCOPE_QUARANTINE_FENCED` escalation, and `I-23`/`I-24` bilingual parity pass.
<!-- Aimba-Supersedes-Reconciliation: #3918 (077af476a51a7694ba823cc90ae14c69aeaf7672) -->
