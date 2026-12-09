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
- Source revision: 27aa2ab53e611a070de71f1f2cd60f688c1d3102
- Chinese counterpart: [五域物理一致性与跨库全局锁序规范](../../zh-CN/10-storage-consistency/five-domain-physical-consistency-and-lock-order.md)

**Authority & Scope:** Companion physical-consistency specification under `10-storage-consistency/` tracking Issue #3132 (related: #1867, #3102). Complements `storage-physical-consistency-contract.md` without modifying it, and strictly honors the V3 OD-01 Phase 1 single-file `brain.sqlite` + unified `SqliteUnitOfWork` freeze.

## 1. Five Storage Domains and Phase 1 vs. Phase 2+ Physical Layout

The memory platform governs state across five logical/physical storage domains. Per **V3 OD-01**, in **Phase 1 (Local-First)**, Domains D1 (Primary canonical tables), D2 (SQLite FTS5), and D4 (Event Store tables) co-locate inside the single `brain.sqlite` file and commit atomically through the unified `SqliteUnitOfWork` (one physical WAL file). Multi-file or cross-engine separation of D1 and D4 (e.g., PostgreSQL + dedicated Event Store) applies strictly to **Phase 2+** deployments. In all phases, only D1 and D4 hold durable write-ahead authority; D2, D3, and D5 are derived or externally referenced and MUST NEVER override canonical truth or resurrect forgotten state.

| Domain ID | Storage Domain | Phase 1 (V3 OD-01) Placement | Phase 2+ Placement | Durability Role & Consistency Class |
|---|---|---|---|---|
| **D1** | Primary Canonical Store | `brain.sqlite` (`SqliteUnitOfWork`) | Dedicated primary DB (e.g., PostgreSQL) | Authoritative canonical memory, `commit_watermark`, D-issued ForgetFence values persisted/enforced without minting or advancing them, and outbox state (Phase 1 SQLite: ACID, `WAL`, `synchronous=FULL`, `foreign_keys=ON`; Phase 2+: backend-equivalent ACID, durable commit, and referential integrity) |
| **D2** | Lexical Index (FTS5) | Co-located in `brain.sqlite` | Co-located or detached lexical engine | Derived lexical projection synchronized via `commit_watermark` and the latest applicable D-issued ForgetFence for `(TenantId, PartitionId, ForgetTargetScopeDigest)`; rebuildable from D1 |
| **D3** | Vector Shard Index | Detached local vector shard / index | Distributed vector shard | Asynchronous derived projection gated by the latest applicable D-issued ForgetFence for `(TenantId, PartitionId, ForgetTargetScopeDigest)`; MUST filter/drop stale or forgotten entries |
| **D4** | Event Store | Co-located in `brain.sqlite` (`SqliteUnitOfWork`) | Dedicated Event Store DB | Authoritative source-Event ingress custody and idempotency ledger (Phase 1 SQLite: `BEGIN IMMEDIATE` and ACID; Phase 2+: backend-equivalent ACID, durable commit, and enforced idempotency constraints) |
| **D5** | External Artifact / Carrier Stores | External file/backup carriers | External object/backup carriers | Content-addressed immutable reference; carrier presence never overrides D1 Forget tombstones |

## 2. WAL, Checkpoint, and Crash-Recovery Boundaries

1. **Commit Durability Floor:** Phase 1 MUST use the unified `brain.sqlite` file with `journal_mode=WAL`, `synchronous=FULL`, and `foreign_keys=ON`; a write is durable only after the SQLite WAL commit frames are fsynced and commit returns `OK`. In Phase 2+ separated deployments, D1 and D4 MUST each provide backend-independent equivalent guarantees: ACID transactions, durable commit to stable storage (WAL/fsync or equivalent persistence semantics), and enforced foreign-key/referential integrity. These Phase 2+ requirements are semantic guarantees and MUST NOT be interpreted as requiring SQLite-specific PRAGMAs on non-SQLite backends.
2. **Checkpoint Truncation Safety:** `PASSIVE` or `RESTART` WAL checkpoints MUST NOT truncate WAL frames still pinned by an active read snapshot or an in-flight restore verification. Checkpoint failure or busy contention is non-fatal to committed data and MUST NEVER roll back a committed transaction.
3. **Crash Between D1 Commit and Derived Projection (D2/D3):** If a crash occurs after D1 commits `commit_watermark = W` and before detached D3 (or Phase 2+ detached D2) projections catch up, startup recovery MUST keep D1 authoritative and replay/rebuild derived projections up to `W`. Owner D is the exclusive logical ForgetFence generation issuer/advancer under the Fence/Cursor single-issuer contract. D1 MUST only durably persist and enforce the exact D-issued value; it MUST NOT mint, increment, reconstruct, substitute, or renumber it. The object-side `object_generation`, carried by each object-bearing D1 record and D2/D3/D5 projection/reference, is also D-issued from the same D-defined sequence used for fence comparisons; D1 only persists/enforces it. For each target object, consumers MUST resolve the latest applicable D-issued fence using the exact `(TenantId, PartitionId, ForgetTargetScopeDigest)` binding, whose digest identifies the canonical target scope/target set applicable to that object or governed lineage. Compare `object_generation` only with that applicable fence in the same D-defined namespace. A partition-wide generation high-water is a namespace provenance/bound check, not a substitute for resolving the target object's applicable fence. A fence for another object or non-applicable scope MUST NOT reject this object. Never compare an independent object-local revision with a ForgetFence generation. A recreated object MUST have a strictly greater D-issued `object_generation` than its applicable fence. Missing, malformed, unverifiable, or scope/namespace-ambiguous fence/generation data MUST fail closed; never substitute a shard-local counter, storage-local sequence, `commit_watermark`, timestamp, or arrival order. Derived domains MUST NOT serve entries above D1's committed `commit_watermark` or entries rejected by the applicable D-issued fence.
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
| `SC-5D-01` | Owner D issues target-scope Forget fence `G+1` and D1 persists it, then a crash occurs before D3 purges the target | D3 MUST resolve the latest applicable fence using exact `(TenantId, PartitionId, ForgetTargetScopeDigest)` binding and compare target `object_generation` only with that D-issued fence in the same namespace; reject when `object_generation < G+1`. D1 only persists/enforces and MUST NOT issue or advance the generation. An unrelated object fence or partition-global high-water lacking target-scope applicability MUST NOT reject this target. D3 high-water proves propagation only; it MUST NOT replace per-object applicable-fence comparison. Recreated objects require strictly greater D-issued `object_generation`; missing/ambiguous scope or generation remains unreadable. Reconciliation MUST converge D3; zero resurrection. |
| `SC-5D-02` | Power loss during WAL checkpoint on `brain.sqlite` while active read snapshot exists | Committed `SqliteUnitOfWork` state remains intact after WAL recovery; zero torn pages; active snapshot consistency preserved. |
| `SC-5D-03` | Concurrent D4 ingress and D1 Forget propagation (Phase 1 `SqliteUnitOfWork` or Phase 2+ separated stores) | Both respect Rank `D4 -> D1 -> D2 -> D3 -> D5` (or outbox handoff); zero AB-BA deadlock. |
| `SC-5D-04` | Phase 2+ D1 and D4 commit independently and exactly one side succeeds | A single-owner recovery coordinator may declare a path terminal only after a non-retryable permanent error or explicit retry-budget exhaustion. Its lease MUST carry a strictly monotonically increasing, durably persisted `fencing_epoch` per recovery operation, allocated by a durable linearizable lease authority rather than by the coordinator process; each new coordinator tenure advances it, never reuses/decreases it. Before a successor performs recovery mutations, D1 and D4 MUST each durably advance/persist the currently accepted epoch. The lease authority MUST NOT treat the successor tenure as active until both stores confirm adoption; if either adoption or current-lease validation is unavailable, recovery mutations fail closed. Every D1 and D4 `commit`, `compensation`, and `abort` transaction MUST atomically validate the presented epoch against that store's currently accepted epoch in the same transaction as the state change. Stale/missing epochs, unavailable epoch authority, or inability to validate atomically MUST fail closed. Bind the operation idempotency key to the lease/epoch. These checks MUST prevent expired coordinators and delayed retries from committing after a successor obtains a higher epoch. (a) **D1 succeeds / D4 fails:** retain D1 result as unreadable `PENDING_D4`; retry D4 with the same idempotency key and current epoch. Visibility requires durable matching outcomes in both stores and each local visibility transition is atomic and epoch-fenced. Retry exhaustion does not prove D4 did not commit. Before D1 compensation/tombstone, verify D4 outcome or establish a durable D4 terminal fence/abort under atomic current-epoch validation. If D4 committed, converge via idempotent compensation/abort and block stale commits. Terminal abandonment requires idempotent D1 compensation/tombstone with atomic epoch validation, then D5 GC eligibility. (b) **D4 succeeds / D1 fails:** retain D4 source event/idempotency record as `PENDING_D1`; do not publish D1 reference or expose D5. Retry D1 from durable D4 record with same key/current epoch. Retry exhaustion does not prove D1 did not commit. Before D4 compensation/abort, verify D1 outcome or establish durable D1 terminal fence/abort under atomic current-epoch validation. If D1 committed, converge idempotently and block stale commits. Terminal failure appends idempotent D4 compensation/abort retaining the original event, with atomic epoch validation, then marks unreferenced D5 GC-eligible. Never roll back/discard the successful store; D5 stays invisible until matching durable outcomes; compensation is idempotent, epoch-fenced and retryable until durable convergence. |
