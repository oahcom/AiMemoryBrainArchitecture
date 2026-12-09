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
- Source revision: 0e87f715324fc228916af78e643bc314bb9fa842
- Chinese counterpart: [五域物理一致性与跨库全局锁序规范](../../zh-CN/10-storage-consistency/five-domain-physical-consistency-and-lock-order.md)

**Authority & Scope:** Companion physical-consistency specification under `10-storage-consistency/` tracking Issue #3132 (related: #1867, #3102). Complements `storage-physical-consistency-contract.md` without modifying it, and honors the V3 OD-01 Phase 1 single-file `brain.sqlite` + unified `SqliteUnitOfWork` freeze.

## 1. Five Storage Domains (Phase 1 vs. Phase 2+)

Per **V3 OD-01**, **Phase 1 (Local-First)** co-locates D1, D2, and D4 inside one `brain.sqlite` file committing atomically via `SqliteUnitOfWork` (single WAL). Cross-store separation of D1 and D4 applies strictly to **Phase 2+**. In all phases, only D1 and D4 hold durable write-ahead authority; D2, D3, and D5 are derived/external and MUST NEVER override canonical truth or resurrect forgotten state.

| Domain | Storage Domain | Phase 1 (V3 OD-01) | Phase 2+ | Durability & Consistency Role |
|---|---|---|---|---|
| **D1** | Primary Canonical Store | `brain.sqlite` (`SqliteUnitOfWork`) | Dedicated primary DB | Authoritative canonical memory, `commit_watermark`, D-issued ForgetFence persistence/enforcement (never minting/advancing), and outbox state (Phase 1: ACID, `WAL`, `synchronous=FULL`, `foreign_keys=ON`; Phase 2+: backend-equivalent ACID, durable commit, referential integrity) |
| **D2** | Lexical Index (FTS5) | Co-located in `brain.sqlite` | Co-located or detached | Derived lexical projection gated by `commit_watermark` and applicable D-issued ForgetFence; rebuildable from D1 |
| **D3** | Vector Shard Index | Detached local vector shard | Distributed vector shard | Async derived projection gated by applicable D-issued ForgetFence; MUST filter/drop stale or forgotten entries |
| **D4** | Event Store | Co-located in `brain.sqlite` (`SqliteUnitOfWork`) | Dedicated Event Store DB | Authoritative source-Event ingress custody and idempotency ledger (Phase 1: `BEGIN IMMEDIATE` + ACID; Phase 2+: backend-equivalent ACID, durable commit, enforced idempotency) |
| **D5** | External Artifact / Carrier | External file/backup carriers | External object/backup carriers | Immutable content-addressed references; carrier presence never overrides D1 Forget tombstones |

## 2. Durability, Fence, and Crash-Recovery Boundaries

1. **Commit Durability Floor:** Phase 1 MUST run `brain.sqlite` with `journal_mode=WAL`, `synchronous=FULL`, `foreign_keys=ON` (durable only after WAL fsync returns `OK`). Phase 2+ separated D1/D4 MUST provide backend-independent equivalent ACID, durable stable-storage commit, and referential integrity (never requiring SQLite PRAGMAs on non-SQLite backends).
2. **Checkpoint Safety:** `PASSIVE`/`RESTART` checkpoints MUST NOT truncate WAL frames pinned by an active read snapshot or restore verification; checkpoint contention MUST NEVER roll back committed data.
3. **Single-Issuer ForgetFence & Projection Catch-Up:** After crash between D1 commit (`commit_watermark = W`) and detached D2/D3 catch-up, D1 remains authoritative and projections replay up to `W`. Owner D is the sole ForgetFence and `object_generation` issuer from the same D-defined namespace and sequence; D1 only persists/enforces D-issued values and MUST NOT mint, increment, reconstruct, substitute, or renumber them. Every consumer MUST resolve the latest applicable fence by exact `(TenantId, PartitionId, ForgetTargetScopeDigest)` binding and compare `object_generation` only within that D-defined namespace (a partition-wide high-water proves propagation/provenance only and MUST NOT reject an unrelated target; recreated objects require strictly greater D-issued `object_generation`). Consumers MUST NOT compare an independent object-local revision with a ForgetFence generation and MUST NOT substitute a shard-local counter, storage-local sequence, `commit_watermark`, timestamp, or arrival order for the D-issued generation. Missing, malformed, unverifiable, or scope/namespace-ambiguous fence/generation data MUST fail closed; derived domains MUST NOT serve entries above `W` or rejected by the applicable fence.
4. **External Carrier (D5) & Restore-Fenced Startup:** Unreferenced D5 artifacts written before D1/D4 commit remain invisible; D1 Forget tombstones render D5 references immediately unreadable (fail-closed) before async sweep. On post-restore/crash startup, any domain disagreeing with D1 or the external Witness high-water mark MUST remain `RESTORE_FENCED` (fail-closed) until reconciled.
5. **Phase 2+ Split-Commit Recovery & JF-10 2PC Composition (`fencing_epoch` & Stable Operation Identity):** When separated D1 and D4 participate in a cross-store commit under `storage-physical-consistency-contract.md` and `phase-3.6.2-jf10-cross-authority-recovery-protocol.md` (JF-10 v2), D1 and D4 act as durable 2PC participants recording durable prepare records and votes in `Prepare-Hidden` state (ascending rank `D4 -> D1`), while the **Owner I policy-domain sequencer** (JF-10 coordinator decision log) is the **sole durable terminal `COMMIT`/`ABORT` decision authority**. Execution order is strictly: (i) durable `Prepare-Hidden` votes on D4/D1 -> (ii) single durable `COMMIT`/`ABORT` decision at the Owner I sequencer -> (iii) idempotent, epoch-fenced convergence on D1/D4 (with D5 isolated until both confirm). A single-owner recovery coordinator drives convergence to that Owner I decision under a strictly monotonic, durably persisted `fencing_epoch` allocated by a durable linearizable lease authority (enforced alongside JF-10 `LeaseEpoch`, never self-minted, and MUST NEVER override a committed Owner I terminal decision). Logical operation identity (`PublicationOperationId` + `RequestDigest`, per `phase-3.6.2-jf10-cross-authority-recovery-protocol.md`) is strictly distinct from coordinator tenure (`fencing_epoch`): unknown-outcome recovery MUST reuse the exact same `(PublicationOperationId, RequestDigest)` (never minting a new ID; reusing an ID with a different digest or security-binding tuple MUST fail closed as a hard conflict). Before a successor mutates either store, D1 and D4 MUST durably adopt the strictly higher `fencing_epoch` and the lease authority MUST NOT activate the tenure until both confirm; unavailability fails closed. Every D1/D4 `commit`, `visibility_transition` (promotion to readable/published), `compensation`, and `abort` transaction MUST atomically validate `presented_fencing_epoch == store_accepted_epoch` inside the same transaction (stale/missing/unverifiable epoch fails closed; the higher active epoch resumes the same `(PublicationOperationId, RequestDigest)`). For either asymmetry—D1 succeeds / D4 fails (`PENDING_D4`) or D4 succeeds / D1 fails (`PENDING_D1`)—neither store nor D5 may transition to external visibility until both D1 and D4 hold matching durable outcomes for the same `(PublicationOperationId, RequestDigest)`, and the active coordinator retries the failed side with the original `(PublicationOperationId, RequestDigest)` under the current `fencing_epoch`. On `UNKNOWN` or unilateral success, recovery MUST reconcile strictly against the Owner I sequencer terminal decision (`COMMIT` drives idempotent completion on the lagging store; `ABORT` drives idempotent compensation). A path becomes terminal `ABORT` only when no Owner I `COMMIT` decision exists and either a non-retryable permanent error occurs or retry budget is exhausted; because exhaustion does not prove non-commit, the coordinator MUST verify the Owner I decision and counterpart outcome or install a durable epoch-fenced terminal fence/abort before appending an idempotent compensation/tombstone (never rolling back the succeeded store), after which unreferenced D5 becomes GC-eligible.

## 3. Global Lock Acquisition Order

All multi-domain writers MUST acquire locks in strictly ascending rank order to eliminate AB-BA deadlocks:

`Rank 1: D4 (Event Store) -> Rank 2: D1 (Primary Canonical) -> Rank 3: D2 (FTS5) -> Rank 4: D3 (Vector Shard) -> Rank 5: D5 (External Carrier)`

1. **Phase 1 (V3 OD-01):** D4, D1, and D2 share `brain.sqlite` in one `BEGIN IMMEDIATE` `SqliteUnitOfWork` (zero nested SQLite file locks); rank order constrains logical mutation order and handoff to detached D3/D5.
2. **Phase 2+ Multi-Store:** Cross-domain consistency uses transactional outbox handoff and monotonic `commit_watermark` / `forget_fence_generation` fences; any multi-store critical section MUST follow ascending rank with zero reverse acquisition.
3. **Contention Fail-Closed:** Exceeding `busy_timeout` (5s baseline) MUST abort cleanly with `STORAGE_BUSY_RETRYABLE` and zero partial visibility.

## 4. Falsifiable Consistency and Recovery Acceptance Vectors

| Vector ID | Fault / Concurrency Scenario | Expected Outcome | Status |
|---|---|---|---|
| `SC-5D-01` | D issues target-scope fence `G+1`, D1 persists it, crash precedes D3 purge (§2.3) | D3 resolves `(TenantId, PartitionId, ForgetTargetScopeDigest)`, rejects `object_generation < G+1` without rejecting unrelated targets, and converges with zero resurrection | `NOT RUN` |
| `SC-5D-02` | Power loss during `brain.sqlite` WAL checkpoint with active read snapshot (§2.2) | Committed `SqliteUnitOfWork` state survives WAL recovery with zero torn pages and intact snapshot | `NOT RUN` |
| `SC-5D-03` | Concurrent D4 ingress and D1 Forget propagation (§3) | Strictly follows Rank `D4 -> D1 -> D2 -> D3 -> D5` (or outbox handoff); zero AB-BA deadlock | `NOT RUN` |
| `SC-5D-04` | Phase 2+ split commit (`PENDING_D4` / `PENDING_D1`) under JF-10 2PC (`Prepare-Hidden` + Owner I terminal decision), late stale-epoch coordinator, failover to higher epoch, or digest/tuple conflict (§2.5) | D4/D1 record durable `Prepare-Hidden` votes; Owner I sequencer holds the sole terminal `COMMIT`/`ABORT` decision; linearizable `fencing_epoch` dual-store adoption + atomic epoch validation on every `commit`, `visibility_transition`, `compensation`, and `abort` rejects stale/late coordinators even at final publication; higher-epoch successor resumes the exact same `(PublicationOperationId, RequestDigest)` (same ID with different digest/security-binding tuple fails closed as hard conflict); never roll back succeeded store and forbid external visibility (D1/D4/D5) until dual-store durable outcomes match. (a) `PENDING_D4`: retain unreadable D1 result, retry D4 with original `(PublicationOperationId, RequestDigest)` and active epoch; on terminal failure, verify D4 outcome or install durable epoch-fenced D4 terminal fence/abort before idempotent D1 compensation/tombstone, then D5 GC. (b) `PENDING_D1`: durably retain D4 source Event & idempotency record without publishing D1/D5, retry D1 with original `(PublicationOperationId, RequestDigest)` and active epoch; on terminal failure, verify D1 outcome or install durable epoch-fenced D1 terminal fence/abort before appending idempotent D4 compensation/abort (preserving original Event), then D5 GC | `NOT RUN` |
