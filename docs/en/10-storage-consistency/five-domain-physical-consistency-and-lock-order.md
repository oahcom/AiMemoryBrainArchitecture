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
- Source revision: d391cad8a7f434286ffa5ce200f4236475f1f363
- Chinese counterpart: [五域物理一致性与跨库全局锁序规范](../../zh-CN/10-storage-consistency/five-domain-physical-consistency-and-lock-order.md)

**Authority & Scope:** Companion physical-consistency specification under `10-storage-consistency/` tracking Issue #3132 (related: #1867, #3102). Complements `storage-physical-consistency-contract.md` without modifying it, and strictly honors the V3 OD-01 Phase 1 single-file `brain.sqlite` + unified `SqliteUnitOfWork` freeze.

## 1. Five Storage Domains and Phase 1 vs. Phase 2+ Physical Layout

The memory platform governs state across five logical/physical storage domains. Per **V3 OD-01**, in **Phase 1 (Local-First)**, Domains D1 (Primary canonical tables), D2 (SQLite FTS5), and D4 (Event Store tables) co-locate inside the single `brain.sqlite` file and commit atomically through the unified `SqliteUnitOfWork` (one physical WAL file). Multi-file or cross-engine separation of D1 and D4 (e.g., PostgreSQL + dedicated Event Store) applies strictly to **Phase 2+** deployments. In all phases, only D1 and D4 hold durable write-ahead authority; D2, D3, and D5 are derived or externally referenced and MUST NEVER override canonical truth or resurrect forgotten state.

| Domain ID | Storage Domain | Phase 1 (V3 OD-01) Placement | Phase 2+ Placement | Durability Role & Consistency Class |
|---|---|---|---|---|
| **D1** | Primary Canonical Store | `brain.sqlite` (`SqliteUnitOfWork`) | Dedicated primary DB (e.g., PostgreSQL) | Authoritative canonical memory, `commit_watermark`, `forget_fence_generation`, and outbox state (Phase 1 SQLite: ACID, `WAL`, `synchronous=FULL`, `foreign_keys=ON`; Phase 2+: backend-equivalent ACID, durable commit, and referential integrity) |
| **D2** | Lexical Index (FTS5) | Co-located in `brain.sqlite` | Co-located or detached lexical engine | Derived lexical projection synchronized via `commit_watermark` and `forget_fence_generation`; rebuildable from D1 |
| **D3** | Vector Shard Index | Detached local vector shard / index | Distributed vector shard | Asynchronous derived projection gated by `forget_fence_generation`; MUST filter/drop stale or forgotten entries |
| **D4** | Event Store | Co-located in `brain.sqlite` (`SqliteUnitOfWork`) | Dedicated Event Store DB | Authoritative source-Event ingress custody and idempotency ledger (Phase 1 SQLite: `BEGIN IMMEDIATE` and ACID; Phase 2+: backend-equivalent ACID, durable commit, and enforced idempotency constraints) |
| **D5** | External Artifact / Carrier Stores | External file/backup carriers | External object/backup carriers | Content-addressed immutable reference; carrier presence never overrides D1 Forget tombstones |

## 2. WAL, Checkpoint, and Crash-Recovery Boundaries

1. **Commit Durability Floor:** Phase 1 MUST use the unified `brain.sqlite` file with `journal_mode=WAL`, `synchronous=FULL`, and `foreign_keys=ON`; a write is durable only after the SQLite WAL commit frames are fsynced and commit returns `OK`. In Phase 2+ separated deployments, D1 and D4 MUST each provide backend-independent equivalent guarantees: ACID transactions, durable commit to stable storage (WAL/fsync or equivalent persistence semantics), and enforced foreign-key/referential integrity. These Phase 2+ requirements are semantic guarantees and MUST NOT be interpreted as requiring SQLite-specific PRAGMAs on non-SQLite backends.
2. **Checkpoint Truncation Safety:** `PASSIVE` or `RESTART` WAL checkpoints MUST NOT truncate WAL frames still pinned by an active read snapshot or an in-flight restore verification. Checkpoint failure or busy contention is non-fatal to committed data and MUST NEVER roll back a committed transaction.
3. **Crash Between D1 Commit and Derived Projection (D2/D3):** If a crash occurs after D1 commits `commit_watermark = W` and before detached D3 (or Phase 2+ detached D2) projections catch up, startup recovery MUST keep D1 authoritative and replay/rebuild derived projections up to `W` while enforcing the highest persisted `forget_fence_generation`. Derived domains MUST NOT serve entries above D1's committed `commit_watermark`. The object-side generation field is `object_generation`, carried by each object-bearing D1 record and its D2/D3/D5 projection or reference; `object_generation` and `D1.forget_fence_generation` MUST be issued by D1 from the same single, monotonically increasing ForgetFence generation sequence within the same tenant/partition namespace. Implementations MUST NOT directly compare an independent object-local revision counter with `D1.forget_fence_generation`; if an object has a separate local revision, its `object_generation` MUST still be retained and issued from that same D1 ForgetFence sequence for fence comparisons. For an active fence, a consumer MUST reject an object when `object_generation < D1.forget_fence_generation`; equality is not “below” the fence. ForgetFence visibility comparisons MUST be limited to the target object's applicable ForgetFence scope; consumers MUST NOT reject an unrelated object because of a Forget operation on another object or a partition-global high-water mark. If the same object is recreated after Forget, its new `object_generation` MUST be strictly greater than the applicable ForgetFence generation. A missing, malformed, or namespace-ambiguous `object_generation` or fence value MUST fail closed, and implementations MUST NOT substitute a shard-local generation, `commit_watermark`, timestamp, or arrival order for this comparison.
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
| `SC-5D-01` | Crash after D1 commits Forget fence `G+1` in `brain.sqlite` before D3 Vector Shard purges target | D3 MUST immediately fail closed for the target when its `object_generation < D1.forget_fence_generation` (here, `< G+1`) in the same tenant/partition namespace and from the same single, monotonically increasing D1 ForgetFence generation sequence; D3 MUST NOT compare an independent object-local revision counter with the D1 fence. The visibility comparison MUST be limited to the target object's applicable ForgetFence scope; an unrelated object's Forget operation or a partition-global high-water mark MUST NOT cause rejection of this target. If this same object is recreated after Forget, its new `object_generation` MUST be strictly greater than the applicable ForgetFence generation. A D3-persisted `forget_fence_generation >= G+1` proves fence propagation only and MUST NOT replace the per-object comparison. Background reconciliation MUST converge D3; missing/ambiguous generation or fence data MUST remain unreadable; zero resurrection. |
| `SC-5D-02` | Power loss during WAL checkpoint on `brain.sqlite` while active read snapshot exists | Committed `SqliteUnitOfWork` state remains intact after WAL recovery; zero torn pages; active snapshot consistency preserved. |
| `SC-5D-03` | Concurrent D4 ingress and D1 Forget propagation (Phase 1 `SqliteUnitOfWork` or Phase 2+ separated stores) | Both respect Rank `D4 -> D1 -> D2 -> D3 -> D5` (or outbox handoff); zero AB-BA deadlock. |
| `SC-5D-04` | Phase 2+ D1 and D4 commit independently and exactly one side succeeds | A single-owner recovery coordinator MUST declare either path terminally abandoned/failed only after a non-retryable permanent error or explicit retry-budget exhaustion; its ownership MUST be fenced by the operation idempotency key and a lease fence so it cannot race with a retry. (a) **D1 succeeds / D4 fails:** D1 MUST retain the durable result as non-readable `PENDING_D4`; D1 canonical reads and D5 references MUST NOT expose the artifact. Retry D4 idempotently with the same operation/idempotency key. If retry succeeds, the operation MUST become visible only after recovery confirms durable matching outcomes in both stores; each store's local visibility transition MUST be atomic within that store; Retry-budget exhaustion MUST NOT be treated as proof that D4 did not commit (for example, when its commit acknowledgement was lost). Before writing a terminal D1 compensation/tombstone, the single recovery coordinator MUST verify D4's durable outcome under the same idempotency key OR establish a durable terminal fence/abort record in D4. If D4 has already committed, both stores MUST converge through idempotent compensation/abort records, and stale coordinators or late retries MUST be prevented from recommitting. If terminally abandoned, MUST write an idempotent D1 compensation/tombstone that removes the pending canonical visibility, then mark any unreferenced D5 artifact as GC-eligible. (b) **D4 succeeds / D1 fails:** D4 MUST retain its durable source event/idempotency record as `PENDING_D1`; it MUST NOT publish a D1 canonical reference or make D5 readable. Recovery MUST retry D1 idempotently from the durable D4 record; on success, reconcile to committed visibility. Retry-budget exhaustion MUST NOT be treated as proof that D1 did not commit (for example, when its commit acknowledgement was lost). Before writing a terminal D4 compensation/abort record, the single recovery coordinator MUST verify D1's durable outcome under the same idempotency key OR establish a durable terminal fence/abort record in D1. If D1 has already committed, both stores MUST converge through idempotent compensation/abort records, and the terminal fence MUST prevent stale coordinators or late retries from recommitting. On terminal failure, the coordinator MUST append an idempotent D4 compensation/abort outcome while retaining the original event for audit, and mark unreferenced D5 artifacts GC-eligible. In both directions, the successful store MUST NOT be rolled back or silently discarded; D5 artifacts MUST remain unreferenced and invisible until both D1 and D4 have durable matching outcomes, and cleanup MUST be idempotent. Any compensation MUST itself be idempotent and MUST remain retryable until its durable effects are confirmed and recovery state has durably converged. |
