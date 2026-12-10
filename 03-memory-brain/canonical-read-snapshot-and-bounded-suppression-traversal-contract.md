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
        - "Issue #3604 (SR23-05): CanonicalReadSnapshotHandleV1, SnapshotFenceRevalidationAndExpiryContractV1, and BoundedSuppressionGraphTraversalCursorV1"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-Arch Stage-1 normative contract resolving Issue #3604 (SR23-05); runtime conformance remains OPEN/Unverified."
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
    canonical_status: "Canonical"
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
    source: null
    en: "docs/en/03-memory-brain/canonical-read-snapshot-and-bounded-suppression-traversal-contract.md"
    zh-CN: "docs/zh-CN/03-memory-brain/canonical-read-snapshot-and-bounded-suppression-traversal-contract.md"
  steward: "Owner D (Primary: Memory Brain), Owner A, Owner E, Owner F, Owner G, Owner I"
---

# Canonical Read Snapshot Lease, Fence-Advance Abort, and Bounded Suppression Traversal Contract (`SR23-05`)

> **Status**: `Under-Review` / `Unverified` (Pure-Architecture Stage-1 Normative Contract for Issue `#3604` / `SR23-05`)
> **Authority & Boundaries**: Complements `05-memory-runtime/runtime-overview.md` (snapshot-read section) and `03-memory-brain/memory-lifecycle-manager.md` (suppression-traversal section) via deferred Stage-2 back-links for zero file collision. Zero-overlap delegation: `SR18-04` (`#3442`) owns embedded journal checkpoint starvation caps; `SR20-02` (`#3469`) owns append-only version layout & keyset pagination; `SR21-05` (`#3518`) owns archived restore prechecks. Strictly binds to `I-13`, `I-16`, `I-20`, `I-22`, `I-23`, `I-24`; does **not** introduce `I-25`.

## 1. `CanonicalReadSnapshotHandleV1` (`I-13`, `I-20`, `I-22`)

- **Normative Fields**: `(snapshot_id, tenant_id, workspace_id, snapshot_commit_cursor, forget_fence_gen, permission_epoch, max_snapshot_lease_ms: 5000/30000 [TO_VALIDATE], handle_mac)`.
- **No-Renewal & Logical-Cursor Default**: Enforces **No-Renewal Policy** (expired handles MUST be re-acquired) and defaults to `LOGICAL_CURSOR_ONLY` mode so read sessions NEVER pin underlying physical storage journal or MVCC transactions.

## 2. `SnapshotFenceRevalidationAndExpiryContractV1` (`I-13`, `I-20`)

- **Per-Hop Forward Revalidation**: Bounded by `max_read_hops: 8 [TO_VALIDATE]`.
- **Safety Strictly Overrides Snapshot Stability**:
  - `observed_forget_fence_gen > handle.forget_fence_gen` MUST abort with `ERR_SNAP_FENCE_ADVANCE_ABORT` (`I-20`).
  - Advancing `permission_epoch` MUST abort with `ERR_SNAP_PERM_EPOCH_REVOKED` (`I-13`).
  - Lease expiry or GC'd history MUST return `ERR_SNAP_EXPIRED_REACQUIRE` and MUST NEVER silently degrade to `READ COMMITTED`.

## 3. `BoundedSuppressionGraphTraversalCursorV1` & 10 Error Codes (`I-16`, `I-20`, `I-22`)

- **Two-Phase Bounded Traversal**:
  - **Phase 0**: `O(1)` atomic installation of `ActiveSuppressionFence` (immediate visibility block).
  - **Phase 1**: Persisted batched BFS with `[TO_VALIDATE]` hard caps: `max_nodes_per_batch: 500`, `max_edges_per_batch: 2000`, `max_traversal_depth: 16`, `max_in_memory_frontier_nodes: 4096`, `max_total_nodes_per_job: 100000`, `inter_batch_yield_ms: 20`.
  - **Idempotent & Fail-Closed Fence**: State transitions obey `I-16`; `ActiveSuppressionFence` MUST NOT be disarmed until `COMPLETED` (remains armed on `FAILED_NEEDS_INTERVENTION`).
- **10 Explicit Error Codes**: `ERR_SNAP_EXPIRED_REACQUIRE`, `ERR_SNAP_FENCE_ADVANCE_ABORT`, `ERR_SNAP_PERM_EPOCH_REVOKED`, `ERR_SNAP_INVALID_OR_TAMPERED`, `ERR_SNAP_HOP_BUDGET_EXCEEDED`, `ERR_SUPP_TRAV_BATCH_TIMEOUT`, `ERR_SUPP_TRAV_BACKPRESSURE_PAUSED`, `ERR_SUPP_TRAV_DEPTH_LIMIT_EXCEEDED`, `ERR_SUPP_TRAV_NODE_CAP_EXCEEDED`, `ERR_SUPP_TRAV_LEASE_CONFLICT`.

## 4. Falsifiable Acceptance Gates (`GATE-SR23-05-01`..`06`)

- `GATE-SR23-05-01`: `LOGICAL_CURSOR_ONLY` snapshot lease does not block concurrent storage journal checkpoint or background compaction/VACUUM.
- `GATE-SR23-05-02`: Mid-read `forget_fence_gen` or `permission_epoch` advance aborts immediately with `ERR_SNAP_FENCE_ADVANCE_ABORT` / `ERR_SNAP_PERM_EPOCH_REVOKED` (zero stale leakage).
- `GATE-SR23-05-03`: Post-expiry read returns `ERR_SNAP_EXPIRED_REACQUIRE` with zero silent `READ COMMITTED` fallback.
- `GATE-SR23-05-04`: Deep/wide graph suppression enforces batch/frontier/depth caps and supports idempotent restart (`I-16`).
- `GATE-SR23-05-05`: Failure transitioning to `FAILED_NEEDS_INTERVENTION` keeps `ActiveSuppressionFence` armed (`I-20`).
- `GATE-SR23-05-06`: Bilingual `docs/en/` & `docs/zh-CN/` parity (`I-23`/`I-24`) passes.
