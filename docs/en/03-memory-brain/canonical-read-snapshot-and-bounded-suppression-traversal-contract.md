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
        - "Issue #3604 (SR23-05): English mirror of canonical read snapshot lease, fence-advance abort, and bounded suppression traversal contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "English mirror for Issue #3604 (SR23-05); runtime verification remains OPEN/Unverified."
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
    canonical_scope: "Logical-cursor canonical read snapshot lease (no physical journal/MVCC pinning), safety-over-stability fence-advance abort, and two-phase batched suppression traversal cursor"
    canonical_scope_id: "memory-brain/canonical-read-snapshot-bounded-suppression-traversal"
    canonical_scope_keywords:
      - "canonical-read-snapshot"
      - "fence-advance-abort"
      - "bounded-suppression"
      - "sr23-05"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "03-memory-brain/canonical-read-snapshot-and-bounded-suppression-traversal-contract.md"
    en: null
    zh-CN: "docs/zh-CN/03-memory-brain/canonical-read-snapshot-and-bounded-suppression-traversal-contract.md"
  steward: "Architecture Governance"
---

# Canonical Read Snapshot Lease, Fence-Advance Abort, and Bounded Suppression Traversal Contract (`SR23-05`)

- Source: [Canonical root contract](../../../03-memory-brain/canonical-read-snapshot-and-bounded-suppression-traversal-contract.md)
- Source revision: cd1d7a8cd64a5e0404ef98fc0ea41142dec8c7b8
- Chinese counterpart: [权威读快照租约、围栏前进中止与有界抑制传播图遍历契约](../../zh-CN/03-memory-brain/canonical-read-snapshot-and-bounded-suppression-traversal-contract.md)
- Status: `Under-Review` / `Unverified` (Stage-1 Pure-Arch Contract for Issue `#3604` / `SR23-05`; binds to `I-13`, `I-16`, `I-20`, `I-22`, `I-23`, `I-24`).

## 1. Logical Snapshot Lease & Fence-Advance Abort

- `CanonicalReadSnapshotHandleV1` (aligned with `commit-cursor-semantics.md` §3.1/§10.1) binds `(snapshot_id, tenant_id, workspace_id, snapshot_commit_cursor, forget_fence_gen, permission_epoch, default_read_snapshot_lease_ms: 5000 [TO_VALIDATE], max_read_snapshot_ttl_ms: 30000, handle_mac)` — default lease `5000 ms [TO_VALIDATE]`, authoritative hard ceiling `max_read_snapshot_ttl = 30s` (`30000 ms`, never exceeded) — under No-Renewal Policy (expired handles MUST be re-acquired) and `LOGICAL_CURSOR_ONLY` (no physical journal/MVCC pinning).
- `SnapshotFenceRevalidationAndExpiryContractV1` enforces per-hop revalidation (`max_read_hops: 8 [TO_VALIDATE]`) with 1:1 mapping to `commit-cursor-semantics.md` §3.1: advancing `forget_fence_gen` MUST abort (`ERR_SNAP_FENCE_ADVANCE_ABORT`, canonical class `SNAPSHOT_EXPIRED`), advancing `permission_epoch` MUST abort (`ERR_SNAP_PERM_EPOCH_REVOKED`, canonical class `EPOCH_FENCED`), and expiry or exceeding `30s` MUST return `ERR_SNAP_EXPIRED_REACQUIRE` (canonical class `SNAPSHOT_EXPIRED`) and MUST NOT silently degrade to `READ COMMITTED`.

## 2. Two-Phase Bounded Suppression Cursor & Gates (`GATE-SR23-05-01`..`06`)

- `BoundedSuppressionGraphTraversalCursorV1` (unified 1:1 with `archived-restore-evidence-expiry-and-suppression-traversal-contract.md` §2): Phase 0 (`FENCE_ARMED`) `O(1)` `ActiveSuppressionFence`; Phase 1 (`DRAINING_CHUNKED_FENCED`) deterministic cycle-safe lexicographic BFS with persisted `checkpoint_frontier_cursor`, `visited` set, `cycle_edges_detected`, and `[TO_VALIDATE]` caps (`max_traversal_depth: 16`, `max_visited_nodes` / `max_total_nodes_per_job: 100000`, `max_traversal_wall_clock_ms`, `500` nodes / `2000` edges / frontier `4096` / yield `20ms`); overflow enters `SUPPRESSION_TRAVERSAL_OVERFLOW_FENCED` -> Tier 1 chunked drain or Tier 2 `SCOPE_QUARANTINE_FENCED` (alias `FAILED_NEEDS_INTERVENTION`, P0 alert), keeping `ActiveSuppressionFence` armed until `COMPLETED`.
- **All 10 explicit error codes**: `ERR_SNAP_EXPIRED_REACQUIRE`, `ERR_SNAP_FENCE_ADVANCE_ABORT`, `ERR_SNAP_PERM_EPOCH_REVOKED`, `ERR_SNAP_INVALID_OR_TAMPERED`, `ERR_SNAP_HOP_BUDGET_EXCEEDED`, `ERR_SUPP_TRAV_BATCH_TIMEOUT`, `ERR_SUPP_TRAV_BACKPRESSURE_PAUSED`, `ERR_SUPP_TRAV_DEPTH_LIMIT_EXCEEDED`, `ERR_SUPP_TRAV_NODE_CAP_EXCEEDED`, `ERR_SUPP_TRAV_LEASE_CONFLICT`.
- **Acceptance gates**:
  - `GATE-SR23-05-01`: `LOGICAL_CURSOR_ONLY` leases do not block journal checkpoint or background compaction/VACUUM.
  - `GATE-SR23-05-02`: Mid-read forget-fence or permission-epoch advance aborts with the corresponding safety error (zero stale leakage).
  - `GATE-SR23-05-03`: Expired snapshots return `ERR_SNAP_EXPIRED_REACQUIRE`, never silent `READ COMMITTED` fallback.
  - `GATE-SR23-05-04`: Deep/wide suppression traversal enforces batch/frontier/depth caps and idempotent restart (`I-16`).
  - `GATE-SR23-05-05`: `SUPPRESSION_TRAVERSAL_OVERFLOW_FENCED` and `SCOPE_QUARANTINE_FENCED` (`FAILED_NEEDS_INTERVENTION`) keep `ActiveSuppressionFence` armed (`I-20`).
  - `GATE-SR23-05-06`: EN/ZH-CN parity satisfies `I-23`/`I-24`.
<!-- Aimba-Supersedes-Reconciliation: #3918 (077af476a51a7694ba823cc90ae14c69aeaf7672) -->
