---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-compiler
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: null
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
    source: "04-memory-compiler/event-store-cursor-io-failure-upcasting-and-parity-contract.md"
    en: null
    zh-CN: "docs/zh-CN/04-memory-compiler/event-store-cursor-io-failure-upcasting-and-parity-contract.md"
---

- Source: [04-memory-compiler/event-store-cursor-io-failure-upcasting-and-parity-contract.md](../../../04-memory-compiler/event-store-cursor-io-failure-upcasting-and-parity-contract.md)
- Source revision: 7722a1c806005e716729c1239538be4f67ea63ed

# Event Store 5-Tuple `CanonicalCommitCursor`, `STORAGE_IO_FAILURE`, Schema Upcasting & Bilingual Parity Contract (SR11-03)

## 1. Scope, Invariants & Stage-2 Deferral
- **Scope**: Closes `#3274` (`SR11-03`) resolving five contract gaps in `04-memory-compiler/phase-1-event-store-contract.md`: 5-tuple commit cursor handoff, `STORAGE_IO_FAILURE` FSM registration, versioned read-only schema upcasting, Outbox Forget resurrection guard, late-arriving ambient event handling, and 91.4%-truncated bilingual mirror parity.
- **Invariants**: Enforces `I-01`, `I-05`, `I-15`, `I-16`, `I-20`, and `I-23`/`I-24`. Direct back-edits to `phase-1-event-store-contract.md` and cleanup of duplicate `*-zh-CN.md` mirrors are deferred to Stage 2 after `#3511` merges to guarantee zero file collision.

## 2. Five-Tuple `CanonicalCommitCursor` Handoff
- Handoff from Event Store to `05-memory-runtime` MUST emit the full 5-tuple `CanonicalCommitCursor = (authority_identity, epoch_or_incarnation, tenant_id, shard_id, sequence)` aligned with `03-memory-brain/commit-cursor-semantics.md`.
- **Alignment with `phase-1-event-store-contract.md` §5**: Supersedes bare scalar `commit_watermark` handoff; raw scalar `commit_watermark` handoff is FORBIDDEN, and Phase 1 single-partition monotonic `commit_watermark` maps strictly to the `sequence` component of `CanonicalCommitCursor`. Cross-partition cursor comparisons MUST deterministically return `CROSS_PARTITION_CURSOR_NOT_COMPARABLE`.

## 3. `STORAGE_IO_FAILURE` Transition, Upcasting & Outbox/Late-Event Guards
- **Append Failure FSM (`phase-1-event-store-contract.md` §2.2 Alignment)**: Register `DEDUP_CHECKED -> APPEND_FAILED` (`STORAGE_IO_FAILURE`) for durable storage I/O errors alongside `RECEIVED -> APPEND_FAILED` (`STORAGE_BUSY_RETRYABLE`); both transitions MUST atomically roll back with `0` receipt and `0` cursor advance.
- **Schema Version Proof & Pure Upcasting**: Extend the §1 immutable submission proof tuple by appending `schema_version` (without altering idempotency key derivation). Schema evolution MUST run through a pure-function read-only **Upcaster Chain** at read/replay time; in-place mutation of persisted historical events is strictly FORBIDDEN.
- **Startup Outbox Forget Guard (`I-20`)**: Aligning with `FORGOTTEN_TOMBSTONE` precedence, startup Outbox backfill MUST filter strictly on `NOT forgotten AND state == Pending` so forgotten historical events CANNOT be resurrected.
- **Pruned Idempotency Replay vs Fresh Late-Arriving Ambient Events (`I-15`)**:
  - Replays of already-pruned `(producer_actor_ref, idempotency_key)` keys MUST be rejected with `IDEMPOTENCY_WINDOW_EXPIRED`.
  - Fresh late-arriving ambient events (previously unseen key with valid fresh attestation) MUST be accepted and explicitly tagged with staleness using `event_time` vs `recorded_time` (aligning with `01-system-architecture/data-flows.md`).

## 4. Bilingual Mirror Parity Closure (`I-23`/`I-24`)
- Redundant mirror duplicates (`docs/en/04-memory-compiler/phase-1-event-store-contract-zh-CN.md` and `docs/zh-CN/04-memory-compiler/phase-1-event-store-contract-zh-CN.md`) MUST be retired.
- `docs/{en,zh-CN}/04-memory-compiler/phase-1-event-store-contract.md` MUST maintain `>= 0.85` line-ratio parity against the canonical root (`151+` lines) and match the root `Draft` lifecycle status (eliminating stale `Status: DECIDED semantics`).

## 5. Falsifiable CI Verification Gates
| Gate ID | Scenario | Pass Criterion |
| --- | --- | --- |
| `CI-SR11-03-CURSOR-5TUPLE` | Event Store -> Runtime cursor handoff & cross-partition compare | Full 5-tuple `CanonicalCommitCursor` required; cross-partition compare returns `CROSS_PARTITION_CURSOR_NOT_COMPARABLE`. |
| `CI-SR11-03-OUTBOX-FORGET-GUARD` | Startup recovery with `forgotten=true` historical events | Outbox backfill resurrects `0` forgotten records (`NOT forgotten AND state == Pending`). |
| `CI-SR11-03-BILINGUAL-PARITY` | Bilingual lint on `phase-1-event-store-contract` mirrors | EN/zh-CN line ratio `>= 0.85`, status matches `Draft`, `0` duplicate `*-zh-CN.md` residuals. |
