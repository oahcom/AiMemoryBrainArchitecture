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

# ADR-TEC-002: Canonical Persistence, Outbox, and Disaster-Recovery Layout

- **Status**: `PROPOSED` (candidate only; pending independent Owner review and freeze sign-off; authoring implies neither approval nor implementation)
- **Related Issue**: `#3142`, `#1865`, `#3340`; register §6
- **Bilingual Counterpart**: [ADR-TEC-002.md](./ADR-TEC-002.md) (Shape-3 co-located 1:1 bilingual pair; `document_metadata.bilingual_counterpart` remains `null` per GOV-DOC-002 DM-12 until `docs/{en,zh-CN}/` mirrors are established)

## Context

Local canonical persistence and disaster recovery must satisfy three hard constraints with low operational overhead: (1) atomic commits spanning authoritative records and the transactional outbox; (2) 100% deterministic event-sourcing replay across schema evolution (aligned with `I-05`, `I-14`); and (3) honest `RPO > 0` and single-writer split-brain boundaries for asynchronous WAL archiving (aligned with `I-16`, `I-17`), while strictly obeying the `ARCHITECTURE_ROADMAP.md` governance rule prohibiting `CANDIDATE` items from being presented as approved requirements.

## Decision

In strict compliance with `ARCHITECTURE_ROADMAP.md` (L383/L756) and register §6, all backend and disaster-recovery mechanisms not yet frozen by independent Owner sign-off remain strictly **`PROPOSED / CANDIDATE` options** (never approved requirements):

- **Phase 1 Local Single-Node Candidate Layout (`PROPOSED / CANDIDATE`)**: Proposes content-addressed local files with metadata indexing (register `RECOMMENDED`), a transactional outbox with lease-claimed idempotent workers (`CANDIDATE`), and an optional asynchronous WAL PITR candidate (e.g. Litestream v0.5, `CANDIDATE`, explicit `RPO > 0`). SQLite Outbox atomicity and the four SQLite production failure guardrails (WAL `64/256 MiB`, `max_read_snapshot_ttl = 30s`, `busy_timeout = 5000`, full rollback on `SQLITE_BUSY_SNAPSHOT(517)`, and `READ_ONLY_DEGRADED` on `SQLITE_FULL`) uniformly follow `ADR-TEC-001`.
- **Phase 2 Evolution Candidate Layout (`CANDIDATE`)**: PostgreSQL CDC / a durable message queue remain Phase 2 candidates pending Owner review, not settled choices; backend selection remains open under Storage candidate contract §2.3.

### 1. Event-Sourcing Pure-Function Schema Upcasting Contract (Aligned with `I-05`, `I-14`)

To guarantee immutability and 100% deterministic replay as event schemas evolve, all persisted events must obey the following immutable envelope and read-time pure upcasting contract:

1. **Strict Historical Immutability**: Committed historical event logs are strictly append-only; in-place mutation, overwriting, or deletion of historical event payloads to fit newer schemas is prohibited.
2. **Standard Immutable Envelope `EventEnvelopeV1`**:

| Field | Type | Semantic Constraint |
| --- | --- | --- |
| `event_id` | Globally unique immutable identifier | Primary key for idempotent deduplication and audit lineage; invariant across replays |
| `event_type` | Non-empty canonical event type name | Forms the upcaster-chain routing key together with `schema_version` |
| `schema_version` | Monotonic positive integer (`u32 >= 1`) | Identifies the exact schema version at write time; immutable once persisted |
| `payload` | Immutable versioned payload bytes/object | Original event body validated against `schema_version` at commit time |
| `upcaster_registry_digest` | Deterministic cryptographic digest | Identifies the bound upcaster-registry snapshot for replay-rule consistency verification |

3. **Pure-Function Upcaster Chain Rules**:
   - Every upcaster must be a strictly pure function: zero disk or network I/O, zero wall-clock reads, zero non-deterministic randomness, and zero mutable external state.
   - Read and replay paths must execute stepwise chains `v -> v + 1` until reaching the target runtime version; implicit multi-version skipping is prohibited.
   - **Unknown-Version Fail-Closed**: Encountering an unregistered or broken `(event_type, schema_version)` chain must immediately fail closed with `UPCAST_UNSUPPORTED` and halt consumption/replay; silently dropping unknown fields or substituting implicit defaults is prohibited.
   - **Determinism Assertion**: Under the same `upcaster_registry_digest`, two independent replays of any historical corpus (e.g. `v1 -> v3`) must produce 100% identical state hashes.

### 2. Outbox Poison-Pill Isolation and DLQ Replay-Storm Breaker Boundary (Aligned with `I-16`, `I-17`)

The transactional outbox persistence and delivery boundary enforces the following fail-safe controls (detailed compiler delivery state machines are owned by `04-memory-compiler/compiler-state-and-producer-admission.md`):

- **Fast Poison-Pill Isolation**: Retryable transient errors must be strictly separated from unrecoverable poison errors (`POISON_*`, such as permanent schema-validation failure, contract-invariant violation, or `UPCAST_UNSUPPORTED`); any `POISON_*` record must be quarantined to the DLQ immediately at `attempt = 1`, with exponential-backoff retries strictly forbidden.
- **DLQ Replay-Storm Circuit Breaker**: Batch DLQ replay is hard-capped at `<= 20%` of normal write-path throughput quota and `<= 20 items/s`; if the sliding-window error rate reaches `>= 30%`, the breaker transitions to `OPEN` and halts replay, admitting only a single `1-canary` probe into `HALF_OPEN` after cooldown.

### 3. Asynchronous WAL Replication RPO and Single-Writer Split-Brain Guardrail (`CANDIDATE` Constraint)

If the Owner approves enabling an asynchronous WAL archiving candidate (e.g. Litestream v0.5 `CANDIDATE`), both physical guardrails below are mandatory:

- **Explicit Non-Zero RPO Declaration**: Marketing asynchronous WAL replication as zero-loss HA is prohibited; deployments must explicitly declare and alert on RPO targets (normal `<= 10s`, degraded `<= 60s`).
- **Single-Writer Lease Epoch Fence (`writer_lease_epoch`)**: Multi-instance or failover deployments must enforce a monotonically increasing `writer_lease_epoch` ensuring at most one authorized writer at any instant; dual-primary writes to the same WAL or concurrent shipping to the same remote WAL archive prefix are strictly prohibited.

## Considered Options

- **Rejected:** Dual-writing an external queue (non-atomic with the primary store, producing ghost jobs or state drift).
- **Rejected:** Marketing asynchronous WAL replication candidates such as Litestream as zero-loss HA (contradicts async WAL shipping physics).
- **Rejected:** In-place mutation of historical event tables for schema migration (breaks `I-05`/`I-14` immutable provenance auditability and deterministic replay, and makes rollback irreversible).
- **Rejected:** Applying standard exponential backoff to `POISON_*` payloads or unthrottled batch DLQ replays (causes outbox starvation and cascading write-path collapse).

## Consequences

Retains versioned SQL migrations and compatibility checks; cross-authority D/E/Storage atomic publication remains governed by its normative contracts. Restoring explicit `CANDIDATE` qualification resolves the governance violation against `ARCHITECTURE_ROADMAP.md` L383/L756; adopting `EventEnvelopeV1` and pure upcaster chains requires every new event schema change to register a deterministic upcaster alongside it.

## Assumptions & Verification Gates

- Local filesystem honors `fsync` semantics; if an asynchronous WAL archiving candidate is enabled, remote object storage must reside in a failure domain independent of the primary host.
- **Falsifiable Verification Gates**:
  - `Gate-SR15-06-A`: Run two independent replays over a `v1 -> v3` historical event corpus and assert 100% identical state hashes; inject an unknown `v99` event and assert 100% `UPCAST_UNSUPPORTED` rejection.
  - `Gate-SR15-06-B`: Inject `10%` `POISON_*` payloads into the outbox and assert 100% DLQ quarantine at `attempt = 1`; inject `40%` downstream failures during replay and assert breaker transition to `OPEN` with `< 10%` primary write-path p99 degradation.
  - `Gate-SR15-06-C`: Inject stale `writer_lease_epoch` split-brain writes alongside the four `ADR-TEC-001` SQLite failure scenarios and assert 100% expected rejection/breaker behavior with zero corruption after restart.
