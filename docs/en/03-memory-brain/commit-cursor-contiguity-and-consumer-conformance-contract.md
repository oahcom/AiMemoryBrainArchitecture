# Cross-Consumer CanonicalCommitCursor, Anti-AUTOINCREMENT Authority Isolation, and Replay Conformance Contract (SR24-01)

- Source: [`03-memory-brain/commit-cursor-contiguity-and-consumer-conformance-contract.md`](../../../03-memory-brain/commit-cursor-contiguity-and-consumer-conformance-contract.md)
- Source revision: 7ca57215efe97f5526905dfdf79c5b991044f10f

## 1. Scope, Non-Overlap, and Invariants
- **Issue / Track**: `#3737` (`SR24-01`, Owner D; co-sign Owners E/F/G/H/I).
- **Stage 1 Scope**: Normative standalone contract for zero-gap `CanonicalCommitCursor` allocation under multi-aggregate aborts/CAS failures, `C-DEC-011` anti-`AUTOINCREMENT`/`rowid` authority isolation, bounded out-of-order consumer staging, and exclusive snapshot bootstrap replay.
- **Explicit Non-Overlap**: Delegates `IndexWatermark`/RYW computation to `SR18-02 (#3440)`, append-only layout and hot-entity CAS to `SR20-02 (#3469)`, and partition keys/outbox transport to `SR21-01 (#3514)`. Stage 2 back-links update `03-memory-brain/commit-cursor-semantics.md` and fix `13-engineering-decisions/decision-register.md` (`L90` `§6.4` -> `§6.1 / §10`).
- **Governing Invariants**: `I-04`, `I-05`, `I-15`, `I-16`, `I-17`, `I-20`, `I-22`, `I-23`, `I-24`.
- **Calibration Rule**: All uncalibrated staging and stall thresholds are tagged `[TO_VALIDATE]`.

## 2. `canonical_commit_allocation_record` (D Sole Logical Authority & Anti-AUTOINCREMENT Firewall)
1. **Zero-Gap Atomic Allocation**:
   - Assigned exclusively by Owner D's serialized commit sequencer inside the atomic durable transaction ONLY after all domain invariants, CAS, and `ForgetFence` checks pass, satisfying `assigned_commit_sequence == previous_commit_sequence + 1`.
   - Aborts and CAS failures consume zero sequence numbers (`rollback_consumes_cursor: false`).
2. **Storage-Layer Authority Firewall (`C-DEC-011`)**:
   - Storage enforces `require_explicit_cursor_bind: true`, `reject_gap_or_regression: true`, and `vacuum_resilient: true`.
   - `SQLITE_AUTOINCREMENT`, `SQLITE_IMPLICIT_ROWID`, `NON_TRANSACTIONAL_DB_SEQUENCE`, and `TRANSPORT_PRIVATE_OFFSET` are permanently forbidden as logical cursor authority.

## 3. `AtomicMultiAggregateCommitEnvelope` (Multi-Aggregate & Namespace Isolation)
1. **Single Cursor per Transaction**:
   - Each multi-aggregate transaction allocates exactly one `CanonicalCommitCursor`; each affected aggregate advances `AggregateRevision` with `enclosing_commit_sequence`, and each `memory_id` advances `LifecycleEventCursor` contiguously.
2. **Strict Namespace Isolation & Atomic `as_of`**:
   - Enforces `commit_cursor_not_derived_from_aggregate_revision: true`, `lifecycle_cursor_not_interchangeable_with_index_watermark: true`, and `forget_fence_generation_independent_of_commit_cursor: true`.
   - `as_of` reads MUST expose all-or-nothing multi-aggregate visibility (`I-04`, `I-05`, `I-15`).

## 4. `consumer_cursor_conformance_state` (E/F/G Gap Stall & Snapshot Bootstrap)
1. **Gap Stall Rule & Bounded Out-of-Order Staging**:
   - Consumers advance `last_contiguous_applied_cursor` ONLY when `commit_sequence == last_contiguous_applied_cursor + 1`.
   - Events `> N + 1` are buffered under `[TO_VALIDATE]` caps (`max_staged_events`, `max_sequence_span`, `max_staging_bytes`, `max_gap_stall_duration_ms`); advancing past a gap is strictly forbidden.
2. **Exclusive Snapshot Bootstrap**:
   - Expired history (`N + 1 < authority_min_retained_cursor`) MUST enter `SNAPSHOT_BOOTSTRAP_REQUIRED`, load a consistent snapshot at `snapshot_base_cursor = S`, and resume strictly exclusive (`> S`).
   - `silent_reset_to_latest_policy: FORBIDDEN`.

## 5. Normative Fail-Closed Error Codes
- `ERR_CURSOR_AUTHORITY_VIOLATION`: Storage auto-increment/`rowid` or non-D component attempted cursor issuance/overwrite.
- `ERR_CURSOR_CONTIGUITY_GAP_AT_COMMIT`: Persistence observed `assigned_commit_sequence != persisted_head + 1`.
- `ERR_CURSOR_NAMESPACE_CONFLATION`: Implicit cast across cursor namespaces or `LifecycleEventCursor` reported as `IndexWatermark`.
- `ERR_MULTI_AGGREGATE_CURSOR_MISMATCH`: Mismatched `enclosing_commit_sequence` or torn multi-aggregate read.
- `ERR_CONSUMER_GAP_WATERMARK_ADVANCE_DENIED`: Attempt to advance `last_contiguous_applied_cursor` across an unfilled gap.
- `ERR_CONSUMER_STAGING_BUFFER_OVERFLOW`: Out-of-order staging exceeded `[TO_VALIDATE]` caps -> `STALLED_GAP_REPAIR_REQUIRED`.
- `ERR_CURSOR_HISTORY_EXPIRED_SNAPSHOT_REQUIRED`: Resume cursor `N + 1 < authority_min_retained_cursor`; incremental replay blocked.
- `ERR_CONSUMER_SILENT_RESET_TO_LATEST_FORBIDDEN`: Attempt to jump to latest cursor without a valid consistent snapshot.

## 6. Verification Gates
- `GATE-SR24-01-01`: Concurrent CAS conflict/rollback zero-gap and post-`VACUUM` zero-drift tests.
- `GATE-SR24-01-02`: Anti-`AUTOINCREMENT`/`rowid` authority injection returning `ERR_CURSOR_AUTHORITY_VIOLATION`.
- `GATE-SR24-01-03`: Multi-aggregate atomic `as_of` visibility and `ERR_CURSOR_NAMESPACE_CONFLATION` negative tests.
- `GATE-SR24-01-04`: Out-of-order gap-stall (reproducing `ticdc#5508` pattern) and contiguous drain tests.
- `GATE-SR24-01-05`: Staging overflow (`STALLED_GAP_REPAIR_REQUIRED`), exclusive `> S` snapshot resume, and `ERR_CONSUMER_SILENT_RESET_TO_LATEST_FORBIDDEN` tests.
- `GATE-SR24-01-06`: Bilingual parity and `decision-register.md:L90` dangling `§6.4` check (`I-22`/`I-23`/`I-24`).
