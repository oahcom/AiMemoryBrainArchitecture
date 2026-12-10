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
- Source revision: 6b9da66e2fc859ddbbacaf607942801d1f6b1f59

# Event Store 5-Tuple `CanonicalCommitCursor`, `STORAGE_IO_FAILURE`, Schema Upcasting & Bilingual Parity Contract (SR11-03)

## 1. Scope, Invariants & Stage-2 Deferral
- **Scope**: Closes `#3274` (`SR11-03`) resolving five contract gaps in `04-memory-compiler/phase-1-event-store-contract.md`: 5-tuple commit cursor handoff, `STORAGE_IO_FAILURE` FSM registration, versioned read-only schema upcasting, Outbox Forget resurrection guard, late-arriving ambient event handling, and 91.4%-truncated bilingual mirror parity.
- **Invariants**: Enforces `I-01`, `I-05`, `I-15`, `I-16`, `I-20`, and `I-23`/`I-24`. Direct back-edits to `phase-1-event-store-contract.md` and cleanup of duplicate `*-zh-CN.md` mirrors are deferred to Stage 2 after `#3511` merges to guarantee zero file collision.

## 2. Five-Tuple `CanonicalCommitCursor` Handoff
- Handoff from Event Store to `05-memory-runtime` MUST emit the full 5-tuple `CanonicalCommitCursor = (authority_identity, epoch_or_incarnation, tenant_id, shard_id, sequence)` aligned with `03-memory-brain/commit-cursor-semantics.md`.
- Raw scalar `commit_watermark` handoff is FORBIDDEN (Phase 1 single-partition sequence numbers serve ONLY as the `sequence` component). Cross-partition cursor comparisons MUST deterministically return `CROSS_PARTITION_CURSOR_NOT_COMPARABLE`.

## 3. `STORAGE_IO_FAILURE` Transition, Upcasting & Outbox/Late-Event Guards
- **Append Failure FSM**: Register transition `DEDUP_CHECKED -> APPEND_FAILED` and canonical error code `STORAGE_IO_FAILURE` for durable storage write errors.
- **Schema Version Proof & Pure Upcasting**: Extend the event signature proof tuple to include `schema_version`. Schema evolution MUST run through a pure-function read-only **Upcaster Chain** at read/replay time; in-place mutation of persisted historical events is strictly FORBIDDEN.
- **Startup Outbox Forget Guard (`I-20`)**: Startup Outbox backfill MUST filter strictly on `NOT forgotten AND state == Pending` so forgotten historical events CANNOT be resurrected.
- **Pruned Idempotency Replay vs Fresh Late-Arriving Ambient Events (`I-15`)**:
  - Replays of already-pruned idempotency keys MUST be rejected with `IDEMPOTENCY_WINDOW_EXPIRED`.
  - Fresh late-arriving ambient events (no prior idempotency key) MUST be accepted and explicitly tagged with staleness using `event_time` vs `recorded_time` (aligning with `01-system-architecture/data-flows.md`).

## 4. Bilingual Mirror Parity Closure (`I-23`/`I-24`)
- Redundant mirror duplicates (`docs/en/04-memory-compiler/phase-1-event-store-contract-zh-CN.md` and `docs/zh-CN/04-memory-compiler/phase-1-event-store-contract-zh-CN.md`) MUST be retired.
- `docs/{en,zh-CN}/04-memory-compiler/phase-1-event-store-contract.md` MUST maintain `>= 0.85` line-ratio parity against the canonical root (`151+` lines) and match the root `Draft` lifecycle status (eliminating stale `Status: DECIDED semantics`).

## 5. Falsifiable CI Verification Gates
| Gate ID | Scenario | Pass Criterion |
| --- | --- | --- |
| `CI-SR11-03-CURSOR-5TUPLE` | Event Store -> Runtime cursor handoff & cross-partition compare | Full 5-tuple `CanonicalCommitCursor` required; cross-partition compare returns `CROSS_PARTITION_CURSOR_NOT_COMPARABLE`. |
| `CI-SR11-03-OUTBOX-FORGET-GUARD` | Startup recovery with `forgotten=true` historical events | Outbox backfill resurrects `0` forgotten records (`NOT forgotten AND state == Pending`). |
| `CI-SR11-03-BILINGUAL-PARITY` | Bilingual lint on `phase-1-event-store-contract` mirrors | EN/zh-CN line ratio `>= 0.85`, status matches `Draft`, `0` duplicate `*-zh-CN.md` residuals. |
