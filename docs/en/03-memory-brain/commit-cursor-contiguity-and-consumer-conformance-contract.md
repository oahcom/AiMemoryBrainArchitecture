---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-brain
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
      last_verification_note: "Draft/Candidate Stage 1 EN mirror for Issue #3737; Owner acceptance and executable verification remain pending."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Candidate
    canonical_scope: "Normative design contract for CanonicalCommitCursor contiguity, anti-AUTOINCREMENT authority isolation, and E/F/G consumer conformance (Issue #3737 / Wave SR24-01)"
    canonical_scope_id: "memory-brain/commit-cursor-contiguity-and-consumer-conformance"
    canonical_scope_keywords:
      - canonical-commit-cursor
      - anti-autoincrement
      - consumer-conformance
      - snapshot-resume
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "03-memory-brain/commit-cursor-contiguity-and-consumer-conformance-contract.md"
    en: null
    zh-CN: "docs/zh-CN/03-memory-brain/commit-cursor-contiguity-and-consumer-conformance-contract.md"
---

# Commit Cursor Contiguity, Anti-AUTOINCREMENT Authority Isolation & E/F/G Consumer Conformance Contract

- Version: 1.0.0-draft
- Status: **Draft / Candidate** (proposed normative architecture contract; not final SSOT until merged and accepted by Owners D, E, F, G, H, and I)
- Source: [Normative source specification](../../../03-memory-brain/commit-cursor-contiguity-and-consumer-conformance-contract.md)
- Source revision: 9f1fe3eb61daf20becc18b46229a5c649f6c58d8
- Tracking issue: `#3737` (`Wave SR24-01`, Owner D; co-signers E / F / G / H / I)
- Stage 1 zero-collision boundary: introduces this standalone contract and its EN/ZH-CN mirrors only; Stage 2 minimal cross-reference pointer updates to `03-memory-brain/commit-cursor-semantics.md` and `13-engineering-decisions/decision-register.md` (`L90` dangling `§6.4` -> `§6.1` / `§10`) are deferred to a follow-up PR. Orthogonal to `SR18-02` (`#3440`), `SR20-02` (`#3469`), and `SR21-01` (`#3514`). Zero modifications to `crates/**`, `scripts/**`, `00-governance/**`, or `14-ai-development/work-items/INDEX.md`.

## 1. Purpose, Invariants, and Authority Boundary

This specification closes the `OPEN` storage-engine and E/F/G consumer conformance gaps in `03-memory-brain/commit-cursor-semantics.md` (`L55`, `L61-73`, `L77-85`, `L112-123`) and enforces `C-DEC-011` (`13-engineering-decisions/decision-register.md:L90`) by defining: (a) `canonical_commit_allocation_record` with strict anti-`AUTOINCREMENT`/anti-implicit-`rowid` isolation; (b) `AtomicMultiAggregateCommitEnvelope` binding multi-aggregate revisions and per-Memory `LifecycleEventCursor` progression; and (c) `consumer_cursor_conformance_state` for bounded out-of-order staging and exclusive snapshot-to-delta resume.

- **Invariants enforced:**
  - `I-04`: Canonical commits and multi-aggregate mutations MUST expose all-or-none visibility at exact partition-scoped `CanonicalCommitCursor` boundaries.
  - `I-05`: Per-aggregate `AggregateRevision` and per-Memory `LifecycleEventCursor` MUST remain strictly typed and independently ordered within their owning entity/memory scope.
  - `I-15`: Typed cursor namespaces MUST NOT be conflated, cast across partitions, or substituted for `IndexWatermark` or `ForgetFenceGeneration`.
  - `I-16`: Replay and recovery MUST be idempotent, enforcing exclusive resume (`sequence > snapshot_base_cursor`) without silent `reset-to-latest`.
  - `I-20`: Cursor contiguity and replay MUST preserve `ForgetFence` suppression boundaries without resurrection.

## 2. `canonical_commit_allocation_record` (D Single-Issuer & Anti-AUTOINCREMENT Firewall)

1. Owner D's serialized commit sequencer MUST allocate `assigned_commit_sequence == previous_commit_sequence + 1` inside the same atomic durable transaction **only after** all domain invariants, CAS preconditions, and `ForgetFence` checks pass.
2. Aborted, rejected, or CAS-failed transactions MUST consume zero commit cursors (`rollback_consumes_cursor: false`).
3. The storage layer MUST enforce `require_explicit_cursor_bind: true`, `reject_gap_or_regression: true`, and `vacuum_resilient: true`.
4. `SQLITE_AUTOINCREMENT`, `SQLITE_IMPLICIT_ROWID`, `NON_TRANSACTIONAL_DB_SEQUENCE`, and `TRANSPORT_PRIVATE_OFFSET` MUST NOT act as logical commit-cursor authority; any write omitting an explicit Owner D cursor or attempting `rowid` backfill MUST fail closed with `ERR_CURSOR_AUTHORITY_VIOLATION`.

| Field | Type / Constraint | Normative Requirement |
| --- | --- | --- |
| `partition_key` | `(authority_identity, epoch_or_incarnation, tenant_id, shard_id)` | MUST match exact D authority partition |
| `assigned_commit_sequence` | `u64` | MUST equal `previous_commit_sequence + 1` |
| `rollback_consumes_cursor` | `bool` (`false`) | MUST NOT advance on abort/CAS failure |
| `require_explicit_cursor_bind` | `bool` (`true`) | Storage MUST reject implicit/auto-generated sequence |
| `vacuum_resilient` | `bool` (`true`) | Logical cursor MUST NOT drift across `VACUUM` |

## 3. `AtomicMultiAggregateCommitEnvelope` & Namespace Isolation

1. A single multi-aggregate transaction MUST receive exactly one `CanonicalCommitCursor`, while each affected aggregate advances its own `AggregateRevision` and backfills `enclosing_commit_sequence`.
2. Per-Memory `LifecycleEventCursor` sequences MUST advance contiguously per `memory_id` within the same atomic commit boundary.
3. Namespace isolation assertions MUST hold: `commit_cursor_not_derived_from_aggregate_revision: true`, `lifecycle_cursor_not_interchangeable_with_index_watermark: true`, and `forget_fence_generation_independent_of_commit_cursor: true`.
4. Readers at `as_of` MUST observe either all aggregate revisions and lifecycle events bound to `enclosing_commit_sequence` or none (`ERR_MULTI_AGGREGATE_CURSOR_MISMATCH`).

## 4. `consumer_cursor_conformance_state` (E/F/G Bounded Out-of-Order Staging & Exclusive Resume)

1. **Gap Stall Rule**: Consumers (E, F, G) MUST advance `last_contiguous_applied_cursor` only when `commit_sequence == last_contiguous_applied_cursor + 1`.
2. Events arriving with `commit_sequence > last_contiguous_applied_cursor + 1` MUST be placed into a bounded out-of-order staging buffer (`max_staged_events [TO_VALIDATE]`, `max_sequence_span [TO_VALIDATE]`, `max_staging_bytes [TO_VALIDATE]`, `max_gap_stall_duration_ms [TO_VALIDATE]`) and MUST NOT advance the contiguous watermark over an unfilled gap.
3. Staging overflow MUST transition the consumer to `STALLED_GAP_REPAIR_REQUIRED` (`ERR_CONSUMER_STAGING_BUFFER_OVERFLOW`) and trigger bounded reconciliation.
4. When `N + 1 < authority_min_retained_cursor`, incremental replay MUST be blocked (`ERR_CURSOR_HISTORY_EXPIRED_SNAPSHOT_REQUIRED`) and the consumer MUST enter `SNAPSHOT_BOOTSTRAP_REQUIRED`, load a consistent snapshot carrying `snapshot_base_cursor = S`, and resume strictly with exclusive semantics (`> S`).
5. Silent `reset-to-latest` without a verified consistent snapshot is permanently forbidden (`silent_reset_to_latest_policy: FORBIDDEN`, `ERR_CONSUMER_SILENT_RESET_TO_LATEST_FORBIDDEN`).

## 5. Fail-Closed Error Codes

| Error Code | Trigger Condition | Mandatory Action |
| --- | --- | --- |
| `ERR_CURSOR_AUTHORITY_VIOLATION` | Storage `AUTOINCREMENT`/`rowid` or non-D component attempts cursor issuance/overwrite | Abort write immediately and emit security audit |
| `ERR_CURSOR_CONTIGUITY_GAP_AT_COMMIT` | Persistence detects `assigned_commit_sequence != persisted_head + 1` | Reject commit and roll back transaction |
| `ERR_CURSOR_NAMESPACE_CONFLATION` | Cross-namespace implicit cast or reporting `LifecycleEventCursor` as `IndexWatermark` | Reject request or projection update |
| `ERR_MULTI_AGGREGATE_CURSOR_MISMATCH` | Inconsistent `enclosing_commit_sequence` across aggregates or partial read | Reject commit or abort read |
| `ERR_CONSUMER_GAP_WATERMARK_ADVANCE_DENIED` | Attempt to advance `last_contiguous_applied_cursor` across an unfilled gap | Deny advance and preserve gap alarm |
| `ERR_CONSUMER_STAGING_BUFFER_OVERFLOW` | Out-of-order staging exceeds `[TO_VALIDATE]` bounds | Enter `STALLED_GAP_REPAIR_REQUIRED` and reconcile |
| `ERR_CURSOR_HISTORY_EXPIRED_SNAPSHOT_REQUIRED` | Resume cursor `N + 1 < authority_min_retained_cursor` | Block incremental replay; require snapshot bootstrap |
| `ERR_CONSUMER_SILENT_RESET_TO_LATEST_FORBIDDEN` | Attempt to jump to latest cursor without a valid consistent snapshot | Permanently reject and raise alert |

## 6. Falsifiable Acceptance Gates (`GATE-SR24-01-01..06`)

- `GATE-SR24-01-01`: Concurrent CAS conflict and transaction rollback stress test (zero gaps in committed sequence; zero logical cursor drift after `VACUUM`).
- `GATE-SR24-01-02`: Anti-`AUTOINCREMENT`/`rowid` authority injection test (omitting explicit D cursor or attempting `rowid` backfill MUST return `ERR_CURSOR_AUTHORITY_VIOLATION`).
- `GATE-SR24-01-03`: Multi-aggregate `as_of` atomic visibility and namespace isolation negative test (cross-namespace conflation MUST return `ERR_CURSOR_NAMESPACE_CONFLATION`).
- `GATE-SR24-01-04`: Out-of-order delivery (`ticdc#5508` pattern) gap-stall gate (zero watermark jump before late event arrives; contiguous drain after gap fill).
- `GATE-SR24-01-05`: Staging overflow and expired-history exclusive snapshot resume test (overflow enters `STALLED_GAP_REPAIR_REQUIRED`; silent `reset-to-latest` MUST return `ERR_CONSUMER_SILENT_RESET_TO_LATEST_FORBIDDEN`).
- `GATE-SR24-01-06`: Bilingual mirror parity and `decision-register.md:L90` dangling `§6.4` cross-reference audit gate (enforcing `I-22`/`I-23`/`I-24`).
