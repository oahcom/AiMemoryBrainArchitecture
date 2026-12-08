---
document_metadata:
  steward: "Architecture Governance"
  domain: consistency-recovery
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: "Architecture Governance"
      decision_date: "2026-12-09"
      approved_version:
        scheme: content-hash
        value: "pending-ratification"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3132"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-09"
      last_verification_note: "English mirror of five-domain physical consistency and lock order specification (#3132)."
    usage_status: Active
    modification_status: Pending-Reapproval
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
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "10-storage-consistency/five-domain-physical-consistency-and-lock-order.md"
    en: null
    zh-CN: "docs/zh-CN/10-storage-consistency/five-domain-physical-consistency-and-lock-order.md"
---
# Five-Domain Physical Consistency, Crash-Recovery Boundaries, and Global Lock Order

- Source: [Normative source specification](../../../10-storage-consistency/five-domain-physical-consistency-and-lock-order.md)
- Source revision: 362ed637cfd6bb6048632f0e3502133d904f2bdb
- Chinese counterpart: [五域物理一致性与跨库全局锁序规范](../../zh-CN/10-storage-consistency/five-domain-physical-consistency-and-lock-order.md)

**Authority & Scope:** Companion physical-consistency specification under `10-storage-consistency/` tracking Issue #3132 (related: #1867, #3102). Complements `storage-physical-consistency-contract.md` without modifying it.

## 1. Five Storage Domains and Physical Authority Boundaries

The memory platform persists state across five distinct physical storage domains. Only Domain 1 (Primary SQLite) and Domain 4 (Event Store SQLite) hold durable write-ahead authority; Domains 2, 3, and 5 are strictly derived or externally referenced and MUST NEVER override canonical truth or resurrect forgotten state.

| Domain ID | Physical Storage Domain | Durability Role | Source of Truth / Consistency Class |
|---|---|---|---|
| **D1** | Primary SQLite Canonical Store | Authoritative canonical memory, `commit_watermark`, `forget_fence_generation`, and outbox state | Strong single-transaction ACID (`WAL`, `synchronous=FULL`, `foreign_keys=ON`) |
| **D2** | SQLite FTS5 Lexical Index | Derived lexical index (same-DB or detached rebuildable projection) | Synchronized via `commit_watermark` and `forget_fence_generation`; rebuildable from D1 |
| **D3** | Vector Shard Index | Derived ANN/vector embeddings and metadata projections | Asynchronous projection gated by `forget_fence_generation`; MUST filter/drop stale or forgotten entries |
| **D4** | Event Store SQLite | Authoritative source-Event ingress custody and idempotency ledger | Strong single-transaction ACID (`BEGIN IMMEDIATE`, `WAL`, `synchronous=FULL`, `foreign_keys=ON`) |
| **D5** | External Artifact / Carrier Stores | External blob/file/backup carriers referenced by digest and provenance metadata | Content-addressed immutable reference; carrier presence never overrides D1 Forget tombstones |

## 2. WAL, Checkpoint, and Crash-Recovery Boundaries

1. **Commit Durability Floor:** Both D1 and D4 MUST commit with `journal_mode=WAL`, `synchronous=FULL`, and `foreign_keys=ON`. A write is durable if and only if the SQLite transaction commit returns `OK` after WAL frame fsync.
2. **Checkpoint Truncation Safety:** `PASSIVE` or `RESTART` WAL checkpoints MUST NOT truncate WAL frames still pinned by an active read snapshot or an in-flight restore verification. Checkpoint failure or busy contention is non-fatal to committed data and MUST NEVER roll back a committed transaction.
3. **Crash Between D1 Commit and Derived Projection (D2/D3):** If a crash occurs after D1 commits `commit_watermark = W` and before D2 (FTS5) or D3 (Vector Shard) catches up, startup recovery MUST keep D1 authoritative and replay/rebuild D2/D3 up to `W` while enforcing the highest persisted `forget_fence_generation`. Derived domains MUST NOT serve entries above D1's committed `commit_watermark` or below an active Forget fence.
4. **Crash During External Carrier Write (D5):** Orphaned D5 artifacts written before D1/D4 commit are unreferenced garbage and MUST NOT become visible to reads. Conversely, if D1 records a Forget tombstone, D5 references MUST immediately become unreadable (fail-closed) even before asynchronous physical sweep completes.
5. **Restore-Fenced Startup Boundary:** On startup after restore or crash, any domain whose persisted watermark or fence generation disagrees with D1 or the external Witness high-water mark MUST remain `RESTORE_FENCED` (fail-closed) until reconciliation completes.

## 3. Global Cross-Store Lock Acquisition Order

To eliminate AB-BA deadlocks across multi-domain operations (compile-publish, Forget propagation, restore reconciliation), all multi-domain writers MUST acquire locks in strictly ascending rank order:

`Rank 1: D4 (Event Store) -> Rank 2: D1 (Primary SQLite) -> Rank 3: D2 (FTS5) -> Rank 4: D3 (Vector Shard) -> Rank 5: D5 (External Carrier)`

1. **No Reverse Acquisition:** A code path holding a higher-rank lock (e.g., D1 or D3) MUST NEVER acquire a lower-rank lock (e.g., D4 or D1) within the same blocking critical section.
2. **Single-Store Transactions Preferred:** Cross-domain consistency MUST rely on transactional outbox handoff and monotonic `commit_watermark` / `forget_fence_generation` fences rather than holding nested physical locks across two SQLite files.
3. **Lock Contention Fail-Closed:** Exceeding the bounded `busy_timeout` (5 seconds baseline) MUST abort the attempt cleanly with `STORAGE_BUSY_RETRYABLE` and zero partial visibility.

## 4. Falsifiable Consistency and Recovery Acceptance Vectors

| Vector ID | Fault / Concurrency Scenario | Expected Outcome |
|---|---|---|
| `SC-5D-01` | Crash after D1 commits Forget fence `G+1` before D3 Vector Shard purges target | D3 read path filters/blocks target immediately via `forget_fence_generation >= G+1`; background reconciliation converges D3; zero resurrection. |
| `SC-5D-02` | Power loss during WAL checkpoint while active read snapshot exists | Committed D1/D4 state remains intact after WAL recovery; zero torn pages; active snapshot consistency preserved. |
| `SC-5D-03` | Concurrent D4 ingress and D1 Forget propagation | Both respect Rank `D4 -> D1 -> D2 -> D3 -> D5` (or decoupled outbox handoff); zero AB-BA deadlock. |
| `SC-5D-04` | D5 external carrier artifact written before D4 commit crashes | Unreferenced D5 blob remains invisible to all canonical reads and eligible for GC. |
