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
        - "Issue #3514 (SR21-01): English mirror of canonical sequence partitioning and transactional outbox atomicity contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "English mirror for Issue #3514 (SR21-01); runtime verification remains OPEN/Unverified."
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
    source: "03-memory-brain/canonical-sequence-partitioning-and-transactional-outbox-contract.md"
    en: null
    zh-CN: "docs/zh-CN/03-memory-brain/canonical-sequence-partitioning-and-transactional-outbox-contract.md"
  steward: "Owner D (Primary: Memory Brain / ForgetFence), Owner G (Storage / Context), Owner E (Memory Compiler), Owner I (Security / Isolation)"
---

# Canonical Sequence Partitioning and Transactional Outbox Atomicity Contract (`SR21-01`)

- Source: [Canonical root contract](../../../03-memory-brain/canonical-sequence-partitioning-and-transactional-outbox-contract.md)
- Source revision: 3d82962efc1f6bd6bb3b3f25406cd6a4382dc677
- Chinese counterpart: [权威序列分区键、租户间隔离定序与同事务 Outbox 原子派发契约](../../zh-CN/03-memory-brain/canonical-sequence-partitioning-and-transactional-outbox-contract.md)
- Status: `Under-Review` / `Unverified` (Stage-1 Pure-Arch Contract for Issue `#3514` / `SR21-01`; binds to `I-13`, `I-16`, `I-20`, `I-22`, `I-23`, `I-24`; no new invariant beyond `I-24`).

## 1. `CanonicalSequencePartitionContract` & `TransactionalOutboxAtomicityContract`

- Partitioned by `sequence_partition_key = (policy_domain_id, scope_partition_id)` with SHA-256 `partition_routing_hash` and gap-free per-partition `commit_seq: uint64` (`sequence_epoch = 1` single-store exclusive-write transaction, `>= 2` sharded log); explicitly no cross-tenant global total order (`I-13`).
- `OutboxEventEnvelope` (11 mandatory fields, 6 `dispatch_state` values) MUST commit or abort atomically inside the same local ACID txn (zero dual-write); `idempotency_key` + `payload_digest_sha256` mismatch MUST fail closed with `SECURITY_INTEGRITY_VIOLATION` (`I-16`).
- `Forget` MUST synchronously clear undispatched Outbox rows (`payload_bytes = NULL`, `SUPPRESSED_FORGET_TOMBSTONE`) and relays MUST re-verify `forget_fence_generation` (`I-20`); retention/batch/CDC ceilings stay `TO_VALIDATE` (`I-22`).

## 2. Falsifiable Acceptance Gates (`GATE-SR21-01-01`..`06`)

- `GATE-SR21-01-01..06` verify `I-13` zero cross-tenant sequence side-channels, same-txn commit/rollback atomicity, `I-16` crash-replay & `SECURITY_INTEGRITY_VIOLATION`, `I-20` `SUPPRESSED_FORGET_TOMBSTONE` zero leakage, `I-22` `TO_VALIDATE` honesty, and `I-23`/`I-24` parity.
