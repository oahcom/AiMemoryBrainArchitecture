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
        - "Issue #3514 (SR21-01): CanonicalSequencePartitionContract and TransactionalOutboxAtomicityContract (closes canonical-memory-store sequence partitioning and data-flows transactional outbox sections)"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-Arch Stage-1 normative contract resolving Issue #3514 (SR21-01); runtime conformance remains OPEN/Unverified."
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
    canonical_status: "Candidate"
    canonical_scope: "Per-tenant CanonicalSequencePartitionContract eliminating HOL blocking and sequence side-channels, and same-transaction TransactionalOutboxAtomicityContract with Forget suppression"
    canonical_scope_id: "memory-brain/canonical-sequence-partitioning-transactional-outbox"
    canonical_scope_keywords:
      - "sequence-partitioning"
      - "transactional-outbox"
      - "forget-suppression"
      - "sr21-01"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: null
    en: "docs/en/03-memory-brain/canonical-sequence-partitioning-and-transactional-outbox-contract.md"
    zh-CN: "docs/zh-CN/03-memory-brain/canonical-sequence-partitioning-and-transactional-outbox-contract.md"
  steward: "Architecture Governance"
---

# Canonical Sequence Partitioning and Transactional Outbox Atomicity Contract (`SR21-01`)

> **Status**: `Under-Review` / `Unverified` (Pure-Architecture Stage-1 Normative Contract for Issue `#3514` / `SR21-01`)
> **Authority & Boundaries**: Complements `03-memory-brain/canonical-memory-store.md` (sequence-partitioning section) and `01-system-architecture/data-flows.md` (transactional-outbox section) via deferred Stage-2 back-links for zero file collision. Never touches `#3254`. Strictly binds to `I-13`, `I-16`, `I-20`, `I-22`, `I-23`, `I-24` without introducing any new invariant beyond `I-24`.

## 1. `CanonicalSequencePartitionContract` (`I-13`)

- **Partition Key, Monotonic Sequence & 5-Tuple `CanonicalCommitCursor` Bijection (`SR11-03` §2)**: Every canonical sequence counter is strictly partitioned by `sequence_partition_key = (policy_domain_id, scope_partition_id)`, deriving `partition_routing_hash` (SHA-256). Within each partition, `commit_seq: uint64` is strictly monotonic and gap-free. **Owner D** is the sole authoritative issuer and mapping authority for the exact canonical bijection from `(sequence_partition_key, sequence_epoch, commit_seq)` to the authoritative 5-tuple `CanonicalCommitCursor = (authority_identity, epoch_or_incarnation, tenant_id, shard_id, sequence)`: `authority_identity` = `Owner D` store authority, `epoch_or_incarnation` = `sequence_epoch`, `tenant_id` = canonical tenant bound to Owner I-governed `policy_domain_id`, `shard_id` = Owner D-assigned `scope_partition_id`, and `sequence` = `commit_seq` (downstream modules E/F/G/H MUST treat the D-issued 5-tuple as authoritative and MUST NOT independently synthesize or reinterpret the mapping; cross-partition comparison is forbidden and MUST return `CROSS_PARTITION_CURSOR_NOT_COMPARABLE`).
- **Evolution Epochs**: `sequence_epoch = 1` runs on Phase-1 single-store exclusive-write transaction counter rows inside the same `UnitOfWork`; `sequence_epoch >= 2` runs on Phase-2+ sharded partition logs.
- **No Cross-Tenant Global Total Order**: The system explicitly **does not** provide cross-tenant global total ordering, eliminating multi-tenant head-of-line (HOL) blocking and preventing low-privilege tenants from inferring peer activity via `commit_seq` gaps (`I-13`).

## 2. `TransactionalOutboxAtomicityContract` (`I-16`, `I-20`, `I-22`)

- **Mandatory `OutboxEventEnvelope` Fields**: `outbox_event_id`, `sequence_partition_key`, `commit_seq`, `event_ordinal`, `forget_fence_generation`, `idempotency_key`, `payload_digest_sha256`, `dispatch_state ∈ {PENDING, IN_FLIGHT, RETRY_SCHEDULED, DISPATCHED, SUPPRESSED_FORGET_TOMBSTONE, DEAD_LETTERED}`, `payload_bytes`, `attempt_count`, `lease_expires_at_utc`.
- **Same-Transaction Append (Zero Dual-Write)**: Canonical state mutation and Outbox row insertion MUST commit or abort atomically within the same local database transaction. Relays perform ordered at-least-once per-partition delivery; downstream consumers enforce an idempotency deduplication ledger (`I-16`). A duplicate `idempotency_key` carrying a mismatched `payload_digest_sha256` MUST fail closed with `SECURITY_INTEGRITY_VIOLATION`.
- **ForgetFence Erasure Coupling (`I-20`)**: Within the `Forget` transaction itself, all undispatched Outbox rows for the forgotten scope MUST synchronously clear `payload_bytes = NULL` and transition to `dispatch_state = SUPPRESSED_FORGET_TOMBSTONE`. Relays MUST re-verify `forget_fence_generation` immediately before emitting any event.
- **Measurement Honesty (`I-22`)**: All Outbox retention windows, relay batch sizes, and journal/CDC relay slot ceilings remain explicitly marked `TO_VALIDATE`.

## 3. Falsifiable Acceptance Gates (`GATE-SR21-01-01`..`06`)

- `GATE-SR21-01-01`: Per-partition `sequence_partition_key` isolation proves zero cross-tenant `commit_seq` gap side-channels and zero HOL blocking (`I-13`).
- `GATE-SR21-01-02`: Fault-injection on commit/rollback proves strict same-txn state + Outbox atomicity (zero ghost events, zero missed events).
- `GATE-SR21-01-03`: Relay crash-replay proves `I-16` idempotent consumption and fail-closed `SECURITY_INTEGRITY_VIOLATION` on `payload_digest_sha256` mismatch.
- `GATE-SR21-01-04`: Concurrent `Forget` atomically scrubs undispatched Outbox payloads to `NULL` / `SUPPRESSED_FORGET_TOMBSTONE` with zero relay leakage (`I-20`).
- `GATE-SR21-01-05`: All retention, batch-size, and CDC slot ceilings are explicitly marked `TO_VALIDATE` (`I-22`).
- `GATE-SR21-01-06`: Pure-Architecture compliance (zero `crates/**`, no new invariants beyond `I-24`, authoritative Owners A–I) and `I-23`/`I-24` bilingual mirror parity pass.
