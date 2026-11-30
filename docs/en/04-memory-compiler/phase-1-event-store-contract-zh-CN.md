---
document_metadata:
  steward: "E — Memory Compiler Architect"
  domain: memory-compiler
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: null
      decision_date: null
      approved_version:
        scheme: git
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "No approval record exists in this repository; recorded as NOT_RECORDED rather than inferred."
    usage_status: Active
    modification_status: Unchanged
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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "04-memory-compiler/phase-1-event-store-contract-zh-CN.md"
    source_absence_reason: null
    en: null
    zh-CN: "docs/zh-CN/04-memory-compiler/phase-1-event-store-contract-zh-CN.md"
    mirrors: []
---
# Phase 1 Event Store Contract

Status: DECIDED semantics / CANDIDATE implementation seam.

The Event Store is the durable custody boundary for source Events. Accepted means Event metadata, payload reference/integrity, idempotency identity, receipt and recoverable processing intent are durably committed. Accepted does not mean compiled, verified, indexed or canonical.

The contract requires explicit Scope, producer identity, payload digest and idempotency key. The SQLite candidate defines the idempotency identity as `(producer_actor_ref, idempotency_key)`: same identity plus same digest returns the original receipt; same identity plus a different digest conflicts. Scope authorization is checked before receipt replay.

The candidate persists the complete envelope, declared payload reference/digest, acceptance time, receipt identity, initial `Pending` processing state and one durable compile-intent outbox row in the same transaction. The outbox row is keyed by the accepted event and is an intent ledger, not a dispatched queue item. Startup initialization transactionally backfills missing intent rows for previously accepted events. It does not store or independently hash payload bytes; payload digest correctness remains an upstream assertion. `replay` returns the original receipt unchanged and does not create duplicate intent or execute work. Queue dispatch/delivery, worker leases, processing-state transitions, retention/Forget authorization and versioned schema migration remain outside this adapter.

Replay reuses the original Event identity and recorded acceptance time. Forget/retention checks remain separate policy authority.

The candidate file-backed SQLite adapter uses WAL, synchronous=FULL, foreign_keys=ON and a 5-second busy timeout; in-memory mode retains SQLite's in-memory journal behavior. No dispatcher, worker delivery/lease, distributed transaction, throughput target, versioned schema migration or production durability proof is included in this unit.
