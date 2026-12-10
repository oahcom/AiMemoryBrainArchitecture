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
  steward: "Owner D (Primary: Memory Brain), Owner A, Owner E, Owner F, Owner G, Owner I"
---

# Canonical Read Snapshot Lease, Fence-Advance Abort, and Bounded Suppression Traversal Contract (`SR23-05`)

- Source: [Canonical root contract](../../../03-memory-brain/canonical-read-snapshot-and-bounded-suppression-traversal-contract.md)
- Source revision: 886729df5c52e411d391f23153fee48a1c90fd09
- Chinese counterpart: [权威读快照租约、围栏前进中止与有界抑制传播图遍历契约](../../zh-CN/03-memory-brain/canonical-read-snapshot-and-bounded-suppression-traversal-contract.md)
- Status: `Under-Review` / `Unverified` (Stage-1 Pure-Arch Contract for Issue `#3604` / `SR23-05`; binds to `I-13`, `I-16`, `I-20`, `I-22`, `I-23`, `I-24`; no `I-25`).

## 1. Logical Snapshot Lease & Fence-Advance Abort

- `CanonicalReadSnapshotHandleV1` binds `(snapshot_id, tenant_id, workspace_id, snapshot_commit_cursor, forget_fence_gen, permission_epoch, max_snapshot_lease_ms: 5000/30000 [TO_VALIDATE], handle_mac)` under No-Renewal Policy and `LOGICAL_CURSOR_ONLY` (no physical journal/MVCC pinning).
- `SnapshotFenceRevalidationAndExpiryContractV1` enforces per-hop revalidation (`max_read_hops: 8 [TO_VALIDATE]`): safety overrides snapshot stability (`ERR_SNAP_FENCE_ADVANCE_ABORT`, `ERR_SNAP_PERM_EPOCH_REVOKED`, `ERR_SNAP_EXPIRED_REACQUIRE`; never silent `READ COMMITTED`).

## 2. Two-Phase Bounded Suppression Cursor & Gates (`GATE-SR23-05-01`..`06`)

- `BoundedSuppressionGraphTraversalCursorV1`: Phase 0 `O(1)` `ActiveSuppressionFence` (armed until `COMPLETED`, even on `FAILED_NEEDS_INTERVENTION`); Phase 1 persisted batched BFS (`500` nodes / `2000` edges / depth `16` / frontier `4096` / total `100000` / yield `20ms`, all `[TO_VALIDATE]`); 10 `ERR_SNAP_*` / `ERR_SUPP_TRAV_*` codes.
- `GATE-SR23-05-01..06` verify non-blocking journal-checkpoint/compaction, fence/epoch abort, expiry without fallback, bounded idempotent traversal, armed fence on failure, and `I-23`/`I-24`.
