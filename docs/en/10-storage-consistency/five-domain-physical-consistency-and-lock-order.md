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
- Source revision: 8faf6e4301a0478acc255e77578cdb8b97dfd1a3
- Chinese counterpart: [五域物理一致性与跨库全局锁序规范](../../zh-CN/10-storage-consistency/five-domain-physical-consistency-and-lock-order.md)

**Authority & Scope:** Companion physical-consistency specification under `10-storage-consistency/` tracking Issue #3132 (related: #1867, #3102). Complements `storage-physical-consistency-contract.md` without modifying it, and strictly honors the V3 OD-01 Phase 1 single-file `brain.sqlite` + unified `SqliteUnitOfWork` freeze.

## 1. Five Storage Domains and Phase 1 vs. Phase 2+ Physical Layout

The memory platform governs state across five logical/physical storage domains. Per **V3 OD-01**, in **Phase 1 (Local-First)**, Domains D1 (Primary canonical tables), D2 (SQLite FTS5), and D4 (Event Store tables) co-locate inside the single `brain.sqlite` file and commit atomically through the unified `SqliteUnitOfWork` (one physical WAL file). Multi-file or cross-engine separation of D1 and D4 (e.g., PostgreSQL + dedicated Event Store) applies strictly to **Phase 2+** deployments. In all phases, only D1 and D4 hold durable write-ahead authority; D2, D3, and D5 are derived or externally referenced and MUST NEVER override canonical truth or resurrect forgotten state.

| Domain ID | Storage Domain | Phase 1 (V3 OD-01) Placement | Phase 2+ Placement | Durability Role & Consistency Class |
|---|---|---|---|---|
| **D1** | Primary Canonical Store | `brain.sqlite` (`SqliteUnitOfWork`) | Dedicated primary DB (e.g., PostgreSQL) | Authoritative canonical memory, `commit_watermark`, `forget_fence_generation`, and outbox state (ACID, `WAL`, `synchronous=FULL`, `foreign_keys=ON`) |
| **D2** | Lexical Index (FTS5) | Co-located in `brain.sqlite` | Co-located or detached lexical engine | Derived lexical projection synchronized via `commit_watermark` and `forget_fence_generation`; rebuildable from D1 |
| **D3** | Vector Shard Index | Detached local vector shard / index | Distributed vector shard | Asynchronous derived projection gated by `forget_fence_generation`; MUST filter/drop stale or forgotten entries |
| **D4** | Event Store | Co-located in `brain.sqlite` (`SqliteUnitOfWork`) | Dedicated Event Store DB | Authoritative source-Event ingress custody and idempotency ledger (`BEGIN IMMEDIATE`, ACID) |
| **D5** | External Artifact / Carrier Stores | External file/backup carriers | External object/backup carriers | Content-addressed immutable reference; carrier presence never overrides D1 Forget tombstones |

## 2. WAL, Checkpoint, and Crash-Recovery Boundaries

1. **Commit Durability Floor:** In Phase 1, the unified `brain.sqlite` file MUST commit with `journal_mode=WAL`, `synchronous=FULL`, and `foreign_keys=ON`; in Phase 2+ separated deployments, both D1 and D4 independently uphold this durability floor. A write is durable if and only if commit returns `OK` after WAL frame fsync.
2. **Checkpoint Truncation Safety:** `PASSIVE` or `RESTART` WAL checkpoints MUST NOT truncate WAL frames still pinned by an active read snapshot or an in-flight restore verification. Checkpoint failure or busy contention is non-fatal to committed data and MUST NEVER roll back a committed transaction.
3. **Crash Between D1 Commit and Derived Projection (D2/D3):** If a crash occurs after D1 commits `commit_watermark = W` and before detached D3 (or Phase 2+ detached D2) projections catch up, startup recovery MUST keep D1 authoritative and replay/rebuild derived projections up to `W` while enforcing the highest persisted `forget_fence_generation`. Derived domains MUST NOT serve entries above D1's committed `commit_watermark` or below an active Forget fence.
4. **Crash During External Carrier Write (D5):** Orphaned D5 artifacts written before D1/D4 commit are unreferenced garbage and MUST NOT become visible to reads. Conversely, if D1 records a Forget tombstone, D5 references MUST immediately become unreadable (fail-closed) even before asynchronous physical sweep completes.
5. **Restore-Fenced Startup Boundary:** On startup after restore or crash, any domain whose persisted watermark or fence generation disagrees with D1 or the external Witness high-water mark MUST remain `RESTORE_FENCED` (fail-closed) until reconciliation completes.

## 3. Global Lock Acquisition Order (Phase 1 Logical & Phase 2+ Cross-Store)

To eliminate AB-BA deadlocks across multi-domain operations (compile-publish, Forget propagation, restore reconciliation), all multi-domain writers MUST acquire domain/table locks in strictly ascending rank order:

`Rank 1: D4 (Event Store) -> Rank 2: D1 (Primary Canonical) -> Rank 3: D2 (FTS5) -> Rank 4: D3 (Vector Shard) -> Rank 5: D5 (External Carrier)`

1. **Phase 1 Single-File Discipline (V3 OD-01):** Within Phase 1, D4, D1, and D2 share the single `brain.sqlite` file via `SqliteUnitOfWork` (one `BEGIN IMMEDIATE` transaction; zero nested physical SQLite file locks). The rank order constrains logical table/statement mutation order inside `SqliteUnitOfWork` and the handoff boundary to detached D3/D5 resources.
2. **Phase 2+ Multi-Store Discipline:** In separated multi-store deployments, cross-domain consistency MUST rely on transactional outbox handoff and monotonic `commit_watermark` / `forget_fence_generation` fences; any blocking critical section spanning multiple stores MUST strictly obey ascending rank order with zero reverse acquisition.
3. **Lock Contention Fail-Closed:** Exceeding the bounded `busy_timeout` (5 seconds baseline) MUST abort the attempt cleanly with `STORAGE_BUSY_RETRYABLE` and zero partial visibility.

## 4. Falsifiable Consistency and Recovery Acceptance Vectors

| Vector ID | Fault / Concurrency Scenario | Expected Outcome |
|---|---|---|
| `SC-5D-01` | Crash after D1 commits Forget fence `G+1` in `brain.sqlite` before D3 Vector Shard purges target | D3 read path filters/blocks target immediately via `forget_fence_generation >= G+1`; background reconciliation converges D3; zero resurrection. |
| `SC-5D-02` | Power loss during WAL checkpoint on `brain.sqlite` while active read snapshot exists | Committed `SqliteUnitOfWork` state remains intact after WAL recovery; zero torn pages; active snapshot consistency preserved. |
| `SC-5D-03` | Concurrent D4 ingress and D1 Forget propagation (Phase 1 `SqliteUnitOfWork` or Phase 2+ separated stores) | Both respect Rank `D4 -> D1 -> D2 -> D3 -> D5` (or outbox handoff); zero AB-BA deadlock. |
| `SC-5D-04` | D5 external carrier artifact written before D4 commit crashes | Unreferenced D5 blob remains invisible to all canonical reads and eligible for GC. |
