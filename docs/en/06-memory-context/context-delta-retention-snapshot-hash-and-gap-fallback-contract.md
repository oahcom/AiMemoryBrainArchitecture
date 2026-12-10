# Context Delta Retention, Snapshot Hash, and Gap Fallback Contract (CM18-05)

- Source: [`06-memory-context/context-delta-retention-snapshot-hash-and-gap-fallback-contract.md`](../../../06-memory-context/context-delta-retention-snapshot-hash-and-gap-fallback-contract.md)
- Source revision: 535c59057add740d4f4c56bebd0182169a21e5e8

## 1. Scope, Non-Overlap, and Invariants
- **Issue / Track**: `#3660` (`CM18-05`, `DF-03`, `MG-OPEN-04`, Owner G).
- **Stage 1 Scope**: Normative standalone contract for context delta retention windows, gap-triggered snapshot fallback, canonical snapshot hashing graduation (`aimba-ctx-snap-sha256-jcs-v1`), and durable applied-state audit ledgers.
- **Explicit Non-Overlap**: Delegates compaction and writer contention to `CM16-04 (#3493)`; delegates offline reconnect choreography to `CM17-06 (#3542)`; aligns JCS canonicalization with `PG6-03 (#3630)`.
- **Governing Invariants**: `I-07`, `I-08`, `I-09`, `I-10`, `I-17`, `I-18`, `I-20`, `I-22`, `I-23`, `I-24`.
- **Calibration Rule**: All uncalibrated retention counts, horizons, ratios, budgets, and golden-vector counts are tagged `[TO_VALIDATE]`.

## 2. ContextDeltaRetentionAndGapFallbackContractV1
1. **Retention & Catch-Up Bounds**:
   - `min_retained_delta_count: 64 [TO_VALIDATE]`, `max_retained_delta_count: 1024 [TO_VALIDATE]`.
   - `min_retention_horizon_seconds: 900 [TO_VALIDATE]`, `max_retention_horizon_seconds: 86400 [TO_VALIDATE]`.
   - `max_delta_chain_len_for_catchup: 128 [TO_VALIDATE]`, `max_cumulative_delta_to_snapshot_bytes_ratio: 0.75 [TO_VALIDATE]`.
   - `max_fallback_retry_budget: 3 [TO_VALIDATE]`, `bookmark_emit_interval_seconds: 60 [TO_VALIDATE]`.
2. **Strict Contiguity & Fence Re-Projection**:
   - `strict_contiguous_version_check: true`; `silent_applied_advance_on_gap: FORBIDDEN`.
   - Any missing or compacted delta MUST trigger full snapshot fallback re-projected against the current `active_forget_fence_epoch`.

## 3. ContextSnapshotHashCanonicalizationGraduationV1
1. **Canonical Hash Algorithm (`aimba-ctx-snap-sha256-jcs-v1`)**:
   - Serializes the snapshot inclusion set using RFC 7493 I-JSON + RFC 8785 JCS (aligned with `PG6-03`), strictly rejecting `-0.0`, `NaN`, `Inf`, and lone UTF-16 surrogates.
   - Inclusion set: `context_id`, `context_version`, `active_forget_fence_epoch`, canonicalized ordered slot entries, and policy digest.
   - Exclusion set: transport timestamps, ephemeral trace IDs, and local cache hints.
2. **Graduation Criteria (`GRAD-01..05`)**:
   - `GRAD-01`: Schema freeze; `GRAD-02`: `>= 24 [TO_VALIDATE]` cross-language golden vectors; `GRAD-03`: negative rejection vectors (`-0.0`/`NaN`/`Inf`/surrogates); `GRAD-04`: dual-hash shadow verification; `GRAD-05`: cutover with zero hash drift.

## 4. DurableAppliedAuditLedgerContractV1
1. **Fsync-Before-Ack Durability**:
   - Enforces `FSYNC_BEFORE_APPLIED_ACK` before acknowledging any applied delta or fallback snapshot.
   - `min_audit_retention_days: 30 [TO_VALIDATE]`.
2. **Hash-Chained Ledger & Protocol Honesty**:
   - Records `prev_entry_hash`, `entry_hash`, `context_version`, `snapshot_hash`, `active_forget_fence_epoch`, and `fallback_reason`.
   - Honors `I-10` and `I-18`: ledger attests protocol-level application only (never claims unverified downstream LLM prompt compliance).

## 5. Normative Error Codes
- `ERR_CTX_VER_GAP_DETECTED`: Non-contiguous `context_version` detected during delta application.
- `ERR_CTX_VER_GAP_COMPACTED`: Requested delta range already compacted beyond retention window.
- `ERR_CTX_VER_FALLBACK_THRESHOLD_EXCEEDED`: Delta chain length or byte ratio exceeds fallback threshold.
- `ERR_CTX_VER_HASH_MISMATCH`: Recomputed `aimba-ctx-snap-sha256-jcs-v1` disagrees with declared `snapshot_hash`.
- `ERR_CTX_VER_CANONICAL_INVALID`: Snapshot violates RFC 7493 / RFC 8785 (`-0.0`, `NaN`, `Inf`, surrogate).
- `ERR_CTX_VER_FENCE_STALE`: Snapshot or delta lags behind `active_forget_fence_epoch`.
- `ERR_CTX_VER_LEDGER_PERSIST_FAILED`: `FSYNC_BEFORE_APPLIED_ACK` ledger write failed.
- `ERR_CTX_VER_FALLBACK_BUDGET_EXHAUSTED`: Snapshot fallback retries exceeded `max_fallback_retry_budget`.

## 6. Verification Gates
- `GATE-CM18-05-01`: Delta retention count/horizon bounds and `strict_contiguous_version_check` gap tests.
- `GATE-CM18-05-02`: Gap-triggered snapshot fallback re-projected to `active_forget_fence_epoch` tests.
- `GATE-CM18-05-03`: `aimba-ctx-snap-sha256-jcs-v1` RFC 7493/8785 rejection (`-0.0`/`NaN`/`Inf`/surrogates) tests.
- `GATE-CM18-05-04`: `GRAD-01..05` graduation and `>= 24 [TO_VALIDATE]` golden vector parity tests.
- `GATE-CM18-05-05`: `FSYNC_BEFORE_APPLIED_ACK` hash-chained ledger persistence and crash-recovery tests.
- `GATE-CM18-05-06`: `max_fallback_retry_budget` exhaustion and `I-10`/`I-18` protocol-only honesty assertions.
