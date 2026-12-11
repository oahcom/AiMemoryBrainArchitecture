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
- Source revision: 4723bfca95e4248d8ac460059c313b056535b244

# Event Store 5-Tuple `CanonicalCommitCursor`, `STORAGE_IO_FAILURE`, Schema Upcasting & Bilingual Parity Contract (SR11-03)

## 1. Scope, Authority Boundary & Stage-2 Follow-Up
- **Scope**: Closes `#3274` (`SR11-03`) as a `Draft` / `Non-Canonical` incremental companion contract (`supersedes: []`) extending `04-memory-compiler/phase-1-event-store-contract.md` (§2.2, §5, §6) without mutating or superseding it in place. Covers five contract gaps: 5-tuple commit cursor handoff, additive `STORAGE_IO_FAILURE` FSM transition, versioned read-only schema upcasting with fail-closed incompatibility handling, Outbox Forget resurrection guard, late-arriving ambient event handling, and bilingual mirror parity requirements.
- **Invariants & Stage-2 Boundary**: Enforces `I-01`, `I-05`, `I-15`, `I-16`, `I-20`, and `I-23`/`I-24`. Built atop current `release/2026-12-10` baseline (`04-memory-compiler/phase-1-event-store-contract.md`); direct back-edits to `phase-1-event-store-contract.md`, full 151-line sync of `docs/{en,zh-CN}/04-memory-compiler/phase-1-event-store-contract.md` (which exceeds the `+460` single-PR net-line cap), and retirement of duplicate `*-zh-CN.md` mirrors are explicitly scoped to a Stage-2 follow-up PR.

## 2. Five-Tuple `CanonicalCommitCursor` Handoff
- Handoff from Event Store to `05-memory-runtime` MUST emit the full 5-tuple `CanonicalCommitCursor = (authority_identity, epoch_or_incarnation, tenant_id, shard_id, sequence)` aligned with `03-memory-brain/commit-cursor-semantics.md`.
- **Compatible Extension of `phase-1-event-store-contract.md` §5**: Preserves Phase-1 intra-partition monotonic `commit_watermark` strictly as the `sequence` component inside `CanonicalCommitCursor` (incremental companion extension, not supersession); emitting a bare scalar `commit_watermark` without the enclosing 5-tuple at the runtime handoff boundary is FORBIDDEN. Cross-partition cursor comparisons MUST deterministically return `CROSS_PARTITION_CURSOR_NOT_COMPARABLE`.

## 3. `STORAGE_IO_FAILURE` Transition, Fail-Closed Upcasting & Outbox/Late-Event Guards
- **Additive Append Failure FSM (`phase-1-event-store-contract.md` §2.2 Compatible Extension)**: Additively registers `DEDUP_CHECKED -> APPEND_FAILED` (`STORAGE_IO_FAILURE`) for durable storage I/O errors alongside existing `RECEIVED -> APPEND_FAILED` (`STORAGE_BUSY_RETRYABLE`) without altering prior §2.2 transitions; both transitions MUST atomically roll back with `0` receipt and `0` cursor advance.
- **Schema Version Proof & Pure Fail-Closed Upcasting**: Extends the §1 immutable submission proof tuple by appending `schema_version` (without altering idempotency key derivation). Schema evolution MUST run through a pure-function read-only **Upcaster Chain** at read/replay time; in-place mutation of persisted historical events is strictly FORBIDDEN. Upcasting incompatibility boundaries MUST fail closed with zero partial projection writes and zero cursor advance:
  - Unknown or unsupported `schema_version` MUST fail closed with `ERR_UPCAST_UNSUPPORTED_SCHEMA_VERSION`.
  - Missing upcaster step or broken/incomplete contiguous version chain MUST fail closed with `ERR_UPCAST_CHAIN_INCOMPLETE`.
  - Upcaster execution failure, nondeterministic output, or post-upcast schema validation failure MUST fail closed with `ERR_UPCAST_EXECUTION_FAILED`.
- **Startup Outbox Forget Guard (`I-20`)**: Aligning with `FORGOTTEN_TOMBSTONE` precedence, startup Outbox backfill MUST filter strictly on `NOT forgotten AND state == Pending` so forgotten historical events CANNOT be resurrected.
- **Pruned Idempotency Replay vs Fresh Late-Arriving Ambient Events (`I-15`)**:
  - Replays of already-pruned `(producer_actor_ref, idempotency_key)` keys MUST be rejected with `IDEMPOTENCY_WINDOW_EXPIRED`.
  - Fresh late-arriving ambient events (previously unseen key with valid fresh attestation) MUST be accepted and explicitly tagged with staleness using `event_time` vs `recorded_time` (aligning with `01-system-architecture/data-flows.md`).

## 4. Bilingual Mirror Parity Closure (`I-23`/`I-24`)
- In Stage 2 on top of `release/2026-12-10`, redundant mirror duplicates (`docs/en/04-memory-compiler/phase-1-event-store-contract-zh-CN.md` and `docs/zh-CN/04-memory-compiler/phase-1-event-store-contract-zh-CN.md`) MUST be retired.
- `docs/{en,zh-CN}/04-memory-compiler/phase-1-event-store-contract.md` MUST maintain `>= 0.85` line-ratio parity against the canonical root (`151+` lines) and match the root `Draft` lifecycle status (eliminating stale `Status: DECIDED semantics`).

## 5. Falsifiable CI Verification Gates
| Gate ID | Scenario | Pass Criterion |
| --- | --- | --- |
| `CI-SR11-03-CURSOR-5TUPLE` | Event Store -> Runtime cursor handoff & cross-partition compare | Full 5-tuple `CanonicalCommitCursor` emitted with `commit_watermark` mapped to `sequence`; cross-partition compare returns `CROSS_PARTITION_CURSOR_NOT_COMPARABLE`. |
| `CI-SR11-03-UPCAST-FAIL-CLOSED` | Unknown `schema_version`, missing chain step, or upcaster execution error | Deterministically fails closed with `ERR_UPCAST_UNSUPPORTED_SCHEMA_VERSION`, `ERR_UPCAST_CHAIN_INCOMPLETE`, or `ERR_UPCAST_EXECUTION_FAILED`; `0` mutation and `0` cursor advance. |
| `CI-SR11-03-OUTBOX-FORGET-GUARD` | Startup recovery with `forgotten=true` historical events | Outbox backfill resurrects `0` forgotten records (`NOT forgotten AND state == Pending`). |
| `CI-SR11-03-BILINGUAL-PARITY` | Bilingual lint on `phase-1-event-store-contract` mirrors | EN/zh-CN line ratio `>= 0.85`, status matches `Draft`, `0` duplicate `*-zh-CN.md` residuals. |
