---
document_metadata:
  domain: architecture
  role: decision-record
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# ADR-TEC-001: Primary Transactional Database and Transaction Model

- **Status**: `PROPOSED` (candidate only; pending independent Owner review and freeze sign-off; authoring implies neither approval nor implementation)
- **Related Issue**: `#3142`, `#1865`, `#3373`, `#3340`; register §6
- **Bilingual Counterpart**: [ADR-TEC-001.md](./ADR-TEC-001.md) (Shape-3 co-located 1:1 bilingual pair; `document_metadata.bilingual_counterpart` remains `null` per GOV-DOC-002 DM-12 until `docs/{en,zh-CN}/` mirrors are established)

## Context

Phase 1 requires local ACID transactions without external services; Phase 2 multi-writer cloud deployment requires mature MVCC and HA tooling. A high-level choice of "SQLite for Phase 1, PostgreSQL as a Phase 2+ candidate" is insufficient to enforce cross-backend semantic equivalence: without a unified transaction-context contract, explicit `SERIALIZABLE` retry bounds, zero-loss online migration/rollback gates, and SQLite production failure guardrails, cross-phase upgrades and live operations risk silent degradation, lock-upgrade deadlocks, unbounded WAL growth, or disk-full startup loops.

## Decision

The Phase 1 local single-node prototype/design baseline proposes following `SQLiteDurabilityProfile-V1` from Storage candidate contract §2.3 (SQLite WAL on a single `brain.sqlite`, short physical transactions, and a persistent Intent/Lease state machine), preserving the blueprint and register §6 `CANDIDATE / TO_VALIDATE` qualification pending independent Owner review, prototype validation, and formal freeze; Phase 2 multi-backend evolution selection (e.g. PostgreSQL) likewise remains `CANDIDATE`, open, and unselected. Turso/libSQL is not a core dependency.

On top of this candidate baseline, this ADR proposes a unified cross-backend transaction model, five-stage zero-loss online migration gates, and four SQLite production failure guardrails for Owner review and freeze.

### 1. Unified Cross-Backend `TxContext` Contract

Every persistence read or write traversing the storage port must carry a strongly typed `TxContext` created and propagated by the application-layer Unit of Work (see `ADR-TEC-009`):

| Field | Type / Enum | Semantic Constraint |
| --- | --- | --- |
| `isolation_class` | `SERIALIZABLE_RW \| SNAPSHOT_RO \| SNAPSHOT_RO_DEFERRABLE` | Write transactions must declare `SERIALIZABLE_RW`; read-only transactions declare `SNAPSHOT_RO`, or `SNAPSHOT_RO_DEFERRABLE` for long reporting/export scans |
| `fence_epoch` | `u64` (strictly monotonic) | Before commit, every write must verify the persisted epoch fence inside the same physical transaction; any write carrying a stale `fence_epoch` must be atomically rejected to prevent dual-writer split-brain |
| `idempotency_key` | Non-empty opaque token (required for writes) | Binds the business write intent so bounded retries triggered by `40001`/`40P01` or `SQLITE_BUSY_SNAPSHOT(517)` never produce duplicate side effects |
| `tx_deadline_ms` | `u64` (monotonically decreasing remaining budget) | Total physical execution plus retry duration must stay within this budget; budget exhaustion must abort and roll back immediately without resetting or extending deadlines downstream |

### 2. Cross-Backend Equivalent Transaction Semantics

| Dimension | SQLite (Phase 1 `CANDIDATE`) | PostgreSQL (Phase 2 `CANDIDATE`) |
| --- | --- | --- |
| Engine & Durability Baseline | Requires SQLite `>= 3.51.3` (avoiding the `3.7.0–3.51.2` WAL-reset defect); enforces `PRAGMA journal_mode = WAL` and `PRAGMA synchronous = FULL`; local block storage only, strictly prohibiting WAL on NFS/SMB or shared filesystems | Managed or HA PostgreSQL instance with `synchronous_commit = on` (or stricter) |
| Write Start & Isolation | Every `SERIALIZABLE_RW` transaction must explicitly start with `BEGIN IMMEDIATE` to acquire the reserved write lock, prohibiting `DEFERRED` read-to-write upgrades; network or coordinator waits inside physical transactions are forbidden | Enforces `ISOLATION LEVEL SERIALIZABLE` (SSI); maps `SNAPSHOT_RO_DEFERRABLE` to `READ ONLY DEFERRABLE` |
| Contention & Bounded Retry | `PRAGMA busy_timeout = 5000`; on `SQLITE_BUSY_SNAPSHOT(517)`, waiting in place or continuing to write is forbidden—must execute a full `ROLLBACK` and perform a bounded retry from `BEGIN IMMEDIATE` with the same `idempotency_key` | On `SQLSTATE 40001` (`serialization_failure`) or `SQLSTATE 40P01` (`deadlock_detected`), must execute a full rollback and bounded idempotent retry with jittered exponential backoff within `tx_deadline_ms` |
| Monotonic Commit Cursor | Logical commit cursor allocated monotonically inside the write transaction from the authoritative metadata table | Logical transaction sequence maintained via an authoritative commit table/monotonic allocator; relying on database `SEQUENCE` for gapless monotonicity is strictly forbidden (zero gapless `SEQUENCE` assumption) |

### 3. Five-Stage Zero-Loss Online Migration and Reversible Rollback Gates (`G0..G4`)

If the Owner approves evolving from Phase 1 (SQLite) to Phase 2 (e.g. PostgreSQL), online migration must pass all five falsifiable gates sequentially, guaranteeing `RPO = 0`, `RTO <= 30s`, and a fence-protected reversible rollback path:

1. **`G0` Preflight**: Verify source SQLite `>= 3.51.3`, target `SERIALIZABLE` capability, schema version compatibility, commit-cursor monotonicity, and dual-side checksum tooling; any failure blocks progression.
2. **`G1` Backfill**: Backfill historical canonical records and event envelopes from a fixed snapshot watermark in batches, verifying row counts and content-digest hashes per batch with 100% parity between source and target.
3. **`G2` Catch-up & Shadow Read**: Stream incremental changes and run shadow read comparisons; replication lag must remain `lag <= 1s` continuously for `24h` with zero semantic divergence before cutover approval.
4. **`G3` Fenced Cutover**: Drain the old writer, advance the authoritative fence monotonically to `fence_epoch = E + 1` in the target store, and verify 100% rejection of stale writes carrying `<= E`; hard cutover targets are `RTO <= 30s` and `RPO = 0`.
5. **`G4` 72h Soak & Reverse Sync**: Maintain at least a `72h` soak window with active reverse incremental sync back to the origin store; any rollback within the window must advance the fence monotonically to `fence_epoch = E + 2` before switching back (reusing prior epochs is prohibited); reverse sync may be disabled only after `72h` with zero P0/P1 consistency anomalies.

### 4. Four SQLite Production Failure Guardrails (Aligned with `I-14`, `I-16`, `I-17`, `I-20`)

This section establishes the repository's single authoritative anchor for production SQLite WAL size, read-snapshot TTL, and lock-handling thresholds (to be honored uniformly across storage, compiler, and runtime specifications):

1. **WAL Bloat Guardrail**:
   - Default `PRAGMA wal_autocheckpoint = 1000` (~`4 MiB`), `PRAGMA journal_size_limit = 67108864` (`64 MiB`), and enforce `max_read_snapshot_ttl = 30s` on all read-only transactions (aborting expired read snapshots so long readers cannot pin checkpoints).
   - `wal_bytes >= 64 MiB` triggers a soft alert and proactive checkpoint (`PASSIVE` / controlled `RESTART`).
   - `wal_bytes >= 256 MiB` triggers a hard circuit breaker that rejects new routine non-safety writes, admitting only erasure/cleanup and safety-audit writes until WAL drops below the soft threshold.
2. **Lock Contention Guardrail (`SQLITE_BUSY` vs `SQLITE_BUSY_SNAPSHOT(517)`)**:
   - Standardize `PRAGMA busy_timeout = 5000` (`5000 ms`) for transient lock contention.
   - Upon catching `SQLITE_BUSY_SNAPSHOT` (extended code `517`), because a stale snapshot cannot be upgraded in place via `busy_timeout`, continuing to write or retrying a single statement is forbidden: the caller must issue a full `ROLLBACK` and restart the entire transaction from `BEGIN IMMEDIATE`.
3. **Replication RPO and Split-Brain Guardrail**:
   - If Phase 1 enables an asynchronous WAL replication candidate (such as the Litestream `CANDIDATE` option in `ADR-TEC-002`), it must declare an explicit non-zero RPO target (normal `<= 10s` / degraded `<= 60s`) and enforce a single-writer `writer_lease_epoch` fence; dual-primary writes to the same WAL are strictly prohibited.
4. **Disk-Exhaustion Guardrail (`SQLITE_FULL`)**:
   - When free volume space falls `< 10%` or any operation catches `SQLITE_FULL`, the node must immediately transition into `READ_ONLY_DEGRADED` mode: rejecting routine writes while permitting only local cleanup, erasure-metadata reclamation, and read-only diagnostics, preventing crash-restart startup loops on a full disk. Aligned with the `AuditAndErasureLedger` contract in `ADR-TEC-009`, when the primary data volume is physically exhausted, safety-audit and erasure-proof writes must route to a dedicated reserved safety partition or an independent durable audit channel (isolated from primary-store disk quota); if even that independent audit channel is unwritable, the system must **fail closed** and block all writes and sensitive operations—silently dropping safety-audit events is strictly prohibited.

## Considered Options

- **Rejected:** Neither libSQL (the separate SQLite fork) nor Turso Database (the distinct Rust rewrite) is adopted as a core dependency: Turso Database remains pre-1.0, its individual features are experimental, and it has not reached 1.0 GA. Its maturity and stability risks, together with post-acquisition roadmap and governance uncertainty, make it unsuitable as a core dependency; raw embedded KV stores are also rejected (lack relational constraints and atomic transactional outbox).
- **Rejected:** Relying on database `SEQUENCE` for gapless monotonic cursors (PostgreSQL `SEQUENCE` produces gaps across rollbacks and crash recovery, breaking contiguous commit-cursor assumptions).
- **Rejected:** Implicit `BEGIN DEFERRED` read-to-write lock upgrades in SQLite (causes `SQLITE_BUSY_SNAPSHOT(517)` deadlock loops under concurrency).

## Consequences

Phase 1 strictly prohibits holding SQLite write locks across network or coordinator waits, decoupling via persistent Intent/Lease state machines; the storage-port abstraction permits smooth migration via `G0..G4` if the Owner approves the PostgreSQL candidate. Production operations must continuously monitor `wal_bytes`, read-snapshot duration, `517` rollback rate, free disk space, and `fence_epoch` rejection counters.

## Assumptions & Verification Gates

- Single-node write concurrency is bounded by SQLite's single-writer model (acceptable for Phase 1); if the Owner later selects PostgreSQL, migration must preserve upper-layer domain contracts.
- **Falsifiable Verification Gates**:
  - `G-VAL-02`: SQLite `>= 3.51.3`, `BEGIN IMMEDIATE`, `synchronous=FULL`, and PostgreSQL `40001`/`40P01` bounded retry rules are enforced with zero gapless `SEQUENCE` assumptions.
  - `G-VAL-03`: Five-stage migration drills (`G0..G4`) satisfy `RPO = 0`, `RTO <= 30s`, and `fence_epoch = E + 1` (plus rollback `E + 2`) split-brain rejection criteria.
  - `Gate-SR15-06-C`: Chaos injection of pinned readers (WAL `>= 64/256 MiB`), concurrent upgrades triggering `517`, stale `writer_lease_epoch` split-brain writes, and small-partition `SQLITE_FULL` triggers 100% expected breaker/rollback/`READ_ONLY_DEGRADED` behavior with zero corruption after restart.
