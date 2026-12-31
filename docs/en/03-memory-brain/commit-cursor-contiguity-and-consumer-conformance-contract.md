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
      last_verification_note: "Draft/Candidate Stage 1 EN mirror for Issue #3737; pinned to Root blob e434d570ff36d4a6eef19edd49e30eab085ce559; Owner acceptance and executable verification remain pending."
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
- Source revision: e434d570ff36d4a6eef19edd49e30eab085ce559
- Tracking issue: `#3737` (`Wave SR24-01`, Owner D; co-signers E / F / G / H / I)
- Stage 1 zero-collision boundary: introduces this standalone contract and its EN/ZH-CN mirrors only; Stage 2 minimal cross-reference pointer updates to `03-memory-brain/commit-cursor-semantics.md` and `13-engineering-decisions/decision-register.md` (`L168`, §5.1, `C-DEC-011`) are deferred to a follow-up PR. Subordinate to the sole authoritative four-axis `IndexWatermark` and verification state-machine SSOT in `10-storage-consistency/authoritative-four-axis-watermark-and-version-fence-contract.md` (`#3222`) and active `05-memory-runtime/` contracts; aligned with `SR17-02` (`#3411`) and `SR18-02` (`#3440`) on the subordinate operational `watermark_health` sub-status (`HEALTHY | LAGGING | GAP_HEALING | STALLED_GAP | REBUILDING`, where `GAP_HEALING`/`STALLED_GAP`/`REBUILDING` map to `has_gap == true` / `GapBlocked` in `#3222` §5.1) and `CommittedNoOpCoverageCredential` gap closure; orthogonal to `SR20-02` (`#3469`) and `SR21-01` (`#3514`). Zero modifications to `crates/**`, `scripts/**`, `00-governance/**`, or `14-ai-development/work-items/INDEX.md`.
## 1. Purpose, Invariants, and Authority Boundary
This Draft/Candidate specification defines a proposed normative contract addressing the `OPEN` storage-engine and E/F/G consumer conformance gaps in `03-memory-brain/commit-cursor-semantics.md` (`L55`, `L61-73`, `L77-85`, `L112-123`) and enforcing `C-DEC-011` (`13-engineering-decisions/decision-register.md:L168 / §5.1`, citing `10-storage-consistency/storage-physical-consistency-contract.md §6.4 Entry 1 and Entry 2`) by defining: (a) `canonical_commit_allocation_record` with strict anti-`AUTOINCREMENT`/anti-implicit-`rowid` isolation; (b) `AtomicMultiAggregateCommitEnvelope` binding partition-scoped multi-aggregate revisions and per-Memory `LifecycleEventCursor` progression; and (c) partition-keyed `consumer_cursor_conformance_state` for bounded out-of-order staging, `ForgetFence` revalidation, and exclusive snapshot-to-delta resume (implementation conformance and Owner acceptance remain `OPEN`).
- **Invariants enforced:**
  - `I-01`: Brain is logical authority for canonical memory assets and memory context; Owner D is the sole logical issuer of partition-scoped `CanonicalCommitCursor` boundaries.
  - `I-04`: Event, Memory, Fact, Entity, Relation, and Evidence are distinct domain concepts.
  - `I-05`: Every derived memory retains provenance to its source evidence or explicitly records why provenance is unavailable.
  - `I-15`: Event time, recording time, and validity time are not conflated.
  - `I-16`: Retries and replay of protocol and recovery operations MUST be idempotent under their defined idempotency scope, enforcing exclusive resume (`sequence > snapshot_base_cursor`) without silent `reset-to-latest`.
  - `I-17`: A context or partition sequence has one authoritative ordering; concurrent changes and multi-aggregate mutations MUST be serialized with explicit concurrency control and typed cursor namespace isolation.
  - `I-20`: Forgetting and retention governance cover derived records and secondary representations; cursor contiguity, staging drain, snapshot installation, and delta replay MUST revalidate authoritative `ForgetFence` boundaries without resurrection.
## 2. `canonical_commit_allocation_record` (D Single-Issuer & Anti-AUTOINCREMENT Firewall)
1. Owner D's serialized per-partition commit sequencer MUST allocate `assigned_commit_sequence == previous_commit_sequence + 1` inside the same atomic durable transaction **only after** all domain invariants, CAS preconditions, and `ForgetFence` checks pass; reaching `u64::MAX` exhaustion MUST fail closed or trigger an explicit epoch/incarnation transition, and wrapping or sequence reuse MUST NOT occur.
2. Aborted, rejected, or CAS-failed transactions MUST roll back atomically with zero cursor consumption (`rollback_consumes_cursor: false`), zero partial aggregate revisions, zero lifecycle events, and zero outbox visibility.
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
1. Within a single `partition_key` `(authority_identity, epoch_or_incarnation, tenant_id, shard_id)`, a multi-aggregate transaction MUST receive exactly one partition-scoped `CanonicalCommitCursor`, while each affected aggregate advances its own `AggregateRevision` and backfills `enclosing_commit_sequence`; per `01-system-architecture/system-boundaries.md` §15.6 and `03-memory-brain/commit-cursor-semantics.md` §10, cross-shard atomic transactions MUST allocate one partition-scoped `CanonicalCommitCursor` per participating shard and carry one globally unique immutable `commit_identity` binding every participating partition to its exact target cursor (`commit_identity` MUST NOT act as a global ordering cursor).
2. Per-Memory `LifecycleEventCursor` sequences MUST advance contiguously per `memory_id` within the same atomic commit boundary.
3. Namespace isolation assertions MUST hold: `commit_cursor_not_derived_from_aggregate_revision: true`, `lifecycle_cursor_not_interchangeable_with_index_watermark: true`, and `forget_fence_generation_independent_of_commit_cursor: true`.
4. Readers at `as_of` MUST observe either all aggregate revisions and lifecycle events bound to `enclosing_commit_sequence` (or the full participating shard cursor set for cross-shard cuts) or none (`ERR_MULTI_AGGREGATE_CURSOR_MISMATCH`), and consumers MUST NOT expose partial cross-partition incremental commits before the full participating cursor set for `commit_identity` is committed.
5. **Cross-Shard Idempotent Replay & Three-Way Outcome (`§15.6` / `I-16`)**: Cross-shard replay MUST key on the original `commit_identity` and return the original per-partition cursor set without duplicate writes; crash/timeout recovery MUST distinguish `Committed`, `Aborted/Failed`, and `Unknown`, and `Unknown` MUST NOT be guessed as success or failure.
## 4. `consumer_cursor_conformance_state` (E/F/G Bounded Out-of-Order Staging & Exclusive Resume)
1. **Partition Binding & Gap Stall Rule**: Consumers (E, F, G) MUST bind `last_contiguous_applied_cursor`, the staging buffer, `authority_min_retained_cursor`, and snapshot resume cursors independently to `partition_key` `(authority_identity, epoch_or_incarnation, tenant_id, shard_id)`, and MUST advance `last_contiguous_applied_cursor` across `commit_sequence == last_contiguous_applied_cursor + 1` ONLY via two legal paths aligned with `SR17-02` §4 and `SR18-02` §2: (a) receiving and applying the complete committed event batch for that `commit_sequence` (`RESOLVED_APPLIED`), or (b) verifying an `Owner D`-signed `CommittedNoOpCoverageCredential` bound to the exact `consumer_id`, `partition_key`, and committed sequence range (`RESOLVED_COMMITTED_NO_OP` per `SR18-02` §2.1; `ABORTED` tombstones MUST NOT be emitted or accepted).
2. Events arriving with `commit_sequence > last_contiguous_applied_cursor + 1` MUST be placed into a bounded per-partition out-of-order staging buffer (`max_staged_events [TO_VALIDATE]`, `max_sequence_span [TO_VALIDATE]`, `max_staging_bytes [TO_VALIDATE]`, `max_gap_stall_duration_ms [TO_VALIDATE]`) and MUST NOT advance the contiguous watermark over an unfilled gap.
3. **Same-Sequence Batch Completeness, Replay Idempotency & Conflict Detection (`I-16`)**: Multi-aggregate commits MAY emit multiple distinct `event_id` entries under one `commit_sequence`, and each such multi-event commit MUST carry an explicit batch-completeness boundary (`commit_event_count` or contiguous per-commit ordinals with `is_commit_terminal`); consumers MUST NOT advance `last_contiguous_applied_cursor` for that `commit_sequence` until all events in the batch have arrived, preventing silent loss of late same-sequence events. Duplicate delivery matching an already-applied or staged `(partition_key, commit_sequence, event_id)` with identical payload digest MUST be treated as an idempotent no-op, whereas delivery of the same `(partition_key, commit_sequence, event_id)` with a conflicting payload digest MUST fail closed with `ERR_MULTI_AGGREGATE_CURSOR_MISMATCH`.
4. **Authoritative `ForgetFence` Revalidation (`I-20`)**: Before applying drained staged events, installing a recovery snapshot, or resuming delta replay, consumers MUST revalidate current authoritative Owner D `ForgetFence` boundaries so forgotten targets are suppressed without resurrection.
5. Staging overflow MUST transition the partition consumer to subordinate operational `watermark_health = STALLED_GAP` (mapping to `has_gap == true` / `GapBlocked` in `10-storage-consistency/authoritative-four-axis-watermark-and-version-fence-contract.md` §5.1; superseding earlier alias `STALLED_GAP_REPAIR_REQUIRED`; emitting `ERR_CONSUMER_STAGING_BUFFER_OVERFLOW`), trigger bounded reconciliation, and escalate to `REBUILDING` (`SnapshotBootstrapHandshake` per `SR17-02` §3–§4) if the gap remains unresolved.
6. When `N + 1 < authority_min_retained_cursor`, incremental replay MUST be blocked (`ERR_CURSOR_HISTORY_EXPIRED_SNAPSHOT_REQUIRED`) and the consumer MUST enter subordinate operational `watermark_health = REBUILDING` (mapping to `has_gap == true` / `GapBlocked` in `10-storage-consistency/authoritative-four-axis-watermark-and-version-fence-contract.md` §5.1; superseding earlier alias `SNAPSHOT_BOOTSTRAP_REQUIRED`, executing `SnapshotBootstrapHandshake` per `SR17-02` §3–§4), load a consistent snapshot carrying per-partition `snapshot_base_cursor = S` (preserving multi-partition snapshot identity, participant cursor set, and common-cut proof when spanning multiple partitions), and resume strictly with exclusive semantics (`> S`).
7. Silent `reset-to-latest` without a verified consistent snapshot is permanently forbidden (`silent_reset_to_latest_policy: FORBIDDEN`, `ERR_CONSUMER_SILENT_RESET_TO_LATEST_FORBIDDEN`).
## 5. Fail-Closed Error Codes
| Error Code | Trigger Condition | Mandatory Action |
| --- | --- | --- |
| `ERR_CURSOR_AUTHORITY_VIOLATION` | Storage `AUTOINCREMENT`/`rowid` or non-D component attempts cursor issuance/overwrite | Abort write immediately and emit security audit |
| `ERR_CURSOR_CONTIGUITY_GAP_AT_COMMIT` | Persistence detects `assigned_commit_sequence != persisted_head + 1` | Reject commit and roll back transaction |
| `ERR_CURSOR_NAMESPACE_CONFLATION` | Cross-namespace implicit cast or reporting `LifecycleEventCursor` as `IndexWatermark` | Reject request or projection update |
| `ERR_MULTI_AGGREGATE_CURSOR_MISMATCH` | Inconsistent `enclosing_commit_sequence` across aggregates, partial read, or conflicting duplicate sequence payload | Reject commit, abort read, or fail-closed replay |
| `ERR_CONSUMER_GAP_WATERMARK_ADVANCE_DENIED` | Attempt to advance `last_contiguous_applied_cursor` across an unfilled gap | Deny advance and preserve gap alarm |
| `ERR_CONSUMER_STAGING_BUFFER_OVERFLOW` | Out-of-order staging exceeds `[TO_VALIDATE]` bounds | Enter `watermark_health = STALLED_GAP` and reconcile (escalate to `REBUILDING` if unresolved) |
| `ERR_CURSOR_HISTORY_EXPIRED_SNAPSHOT_REQUIRED` | Resume cursor `N + 1 < authority_min_retained_cursor` | Block incremental replay; enter `watermark_health = REBUILDING` (`SnapshotBootstrapHandshake`) |
| `ERR_CONSUMER_SILENT_RESET_TO_LATEST_FORBIDDEN` | Attempt to jump to latest cursor without a valid consistent snapshot | Permanently reject and raise alert |
## 6. Falsifiable Acceptance Gates (`GATE-SR24-01-01..06`)
- `GATE-SR24-01-01`: Concurrent CAS conflict and transaction rollback stress test (zero gaps in committed sequence, zero partial aggregate/lifecycle/outbox side effects on abort, and zero logical cursor drift after `VACUUM`).
- `GATE-SR24-01-02`: Anti-`AUTOINCREMENT`/`rowid` authority injection test (omitting explicit D cursor or attempting `rowid` backfill MUST return `ERR_CURSOR_AUTHORITY_VIOLATION`).
- `GATE-SR24-01-03`: Partition-scoped and cross-shard multi-aggregate `as_of` atomic visibility, `commit_identity` binding, idempotent cross-shard replay (returning original participant cursor set without duplicate writes), three-way crash/timeout outcome (`Committed`, `Aborted/Failed`, `Unknown` without guessing), and namespace isolation negative test (cross-namespace conflation MUST return `ERR_CURSOR_NAMESPACE_CONFLATION`).
- `GATE-SR24-01-04`: Out-of-order delivery (`ticdc#5508` pattern), same-`commit_sequence` multi-event batch-completeness barrier (zero watermark advance until all `commit_event_count` / `is_commit_terminal` events arrive, preventing silent loss of late same-sequence events), duplicate/conflicting replay, and stale-`ForgetFence` staged-drain gate (zero watermark jump before late event arrives; contiguous drain after gap fill with authoritative `ForgetFence` revalidation and zero resurrection).
- `GATE-SR24-01-05`: Staging overflow, `CommittedNoOpCoverageCredential` (`RESOLVED_COMMITTED_NO_OP` per `SR18-02` §2.1), and expired-history exclusive snapshot resume test (overflow enters `watermark_health = STALLED_GAP` escalating to `REBUILDING`; expired history enters `REBUILDING` via `SnapshotBootstrapHandshake`; multi-partition snapshot preserves participant cursor set and common-cut proof; silent `reset-to-latest` MUST return `ERR_CONSUMER_SILENT_RESET_TO_LATEST_FORBIDDEN`).
- `GATE-SR24-01-06`: Bilingual mirror parity and `decision-register.md:L168 / §5.1` (`C-DEC-011`) cross-reference audit gate (enforcing `I-23`/`I-24`).
