---
document_metadata:
  domain: "architecture"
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
        - "Issue #3515 (SR21-02): English mirror of delta retention horizon, full-snapshot fallback threshold, and fence-preserving snapshot compaction contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "English mirror for Issue #3515 (SR21-02); runtime verification remains OPEN/Unverified."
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
    canonical_scope: "Per-scope delta retention bounds, 3-clause deterministic full-snapshot fallback, resumable chunk codes, and fence-preserving snapshot compaction"
    canonical_scope_id: "architecture/delta-retention-horizon-snapshot-fallback-compaction"
    canonical_scope_keywords:
      - "delta-retention"
      - "snapshot-fallback"
      - "forget-fence-compaction"
      - "sr21-02"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "01-system-architecture/delta-retention-horizon-and-snapshot-fallback-compaction-contract.md"
    en: null
    zh-CN: "docs/zh-CN/01-system-architecture/delta-retention-horizon-and-snapshot-fallback-compaction-contract.md"
  steward: "Architecture Governance"
---

# Delta Retention Horizon, Full-Snapshot Fallback Threshold, and Fence-Preserving Snapshot Compaction Contract (`SR21-02`)

- Source: [Canonical root contract](../../../01-system-architecture/delta-retention-horizon-and-snapshot-fallback-compaction-contract.md)
- Source: [01-system-architecture/delta-retention-horizon-and-snapshot-fallback-compaction-contract.md](../../../01-system-architecture/delta-retention-horizon-and-snapshot-fallback-compaction-contract.md)
- Source revision: 510102b0334b3178daa3a23ccf16355f0896ec4e
- Chinese counterpart: [增量历史保留视界、全量快照回退阈值与围栏保真快照压缩契约](../../zh-CN/01-system-architecture/delta-retention-horizon-and-snapshot-fallback-compaction-contract.md)
- Status: `Under-Review` / `Unverified` (Pure-Architecture Stage-1 Normative Contract for Issue `#3515` / `SR21-02`, closing `DF-03`; complements `01-system-architecture/data-flows.md` §4.3/§12 and `07-agent-integration/applied-evidence-contract.md` `AE-02-03`; binds to `I-10`, `I-13`, `I-16`, `I-20`, `I-22`, `I-23`, `I-24`; does **not** introduce any new invariant beyond `I-01..I-24`).

## 1. `DeltaRetentionHorizonContract` (`I-13`, `I-22`)

- **Per-Scope Dual Floors & Hard Byte Cap**: Isolated strictly by `scope_key` (`I-13`), each delta log enforces `min_delta_retention_commits`, `min_delta_retention_window_s`, `max_delta_log_bytes`, and `max_pin_lease_s` (all explicitly tagged `TO_VALIDATE` per `I-22`).
- **Compaction Safety Invariant**: `compacted_through_version <= latest_snapshot_version` MUST hold unconditionally; compacting past the latest durable snapshot is strictly forbidden.
- **Retention-Floor / Pin / Byte-Cap Conflict Policy (Fail-Closed)**: Compaction MUST NEVER violate `compacted_through_version <= latest_snapshot_version`. Pins whose lease exceeds `max_pin_lease_s` MUST expire and be reclaimed automatically. If active unexpired pins or retention floors prevent compaction while `max_delta_log_bytes` is reached for a `scope_key`, new delta ingestion for that `scope_key` MUST fail closed with `ERR_DELTA_LOG_BYTE_CAP_EXCEEDED`, preserve all already-committed delta history, and trigger urgent snapshot sealing.
- **Deterministic Out-of-Horizon Rejection**: Any delta fetch requesting a version at or below `compacted_through_version` MUST return `ERR_DELTA_HISTORY_COMPACTED` carrying `(compacted_through_version, latest_snapshot_version, authoritative_forget_fence_generation)`.

## 2. `FullSnapshotFallbackThresholdContract` (`I-10`, `I-16`)

- **3-Clause Deterministic Fallback Predicate (Projection of `DF-03` 6-Condition OR SSOT, Issue `#4246`)**: Aligned normatively with `01-system-architecture/data-flows.md` §4.3 and `06-memory-context/context-versioning.md` §7.1 (`#3200`), the 3 clauses below are the compaction/horizon projection of the sole normative `DF-03` 6-condition OR predicate `C_fence | C_integrity | C_schema | C_span(>50) | C_bytes(>=0.70) | C_replay(>50ms)` (with `DF-03` defaults `snapshot_fallback_commit_threshold = 50` and `crossover_ratio = 0.70` `[TO_VALIDATE]` for empirical tuning, and default 3D retention `100 entries / 24h / max(4 * full_snapshot_bytes, 16 MiB)`). A consumer MUST switch from incremental delta catch-up to full-snapshot fallback whenever `C_fence`, `C_integrity`, `C_schema`, `C_replay(>50ms)`, or ANY of the three clauses below holds:
  1. `requested_version <= compacted_through_version`, OR
  2. `lag_commits > snapshot_fallback_commit_threshold` (`TO_VALIDATE`), OR
  3. `delta_bytes >= snapshot_bytes * crossover_ratio` (`TO_VALIDATE`; `snapshot_bytes == 0` fails closed to `true`, matching `DF-03` `C_bytes(>=0.70)`).
- **No Silent `Applied` Advancement (`I-10`, `AE-02-03`)**: Version gaps MUST NOT silently advance `Applied`. The Adapter is the authoritative issuer of explicit `SNAPSHOT_APPLIED_ACK`, which MUST bind `(adapter_id, scope_key, snapshot_id, snapshot_commit_cursor, manifest_sha256)`. Per `07-agent-integration/applied-evidence-contract.md` (`AE-02-03`), durable receipt of explicit `SNAPSHOT_APPLIED_ACK` is **necessary but not sufficient** to advance `Applied`; all remaining `I-10` verification conditions MUST also hold.
- **Resumable Chunk Idempotency (`I-16`)**: Chunked snapshot transfer uses idempotency key `(snapshot_session_id, chunk_index)` scoped to `(scope_key, snapshot_id)` with `chunk_sha256` content verification:
  - Replaying an identical `(snapshot_session_id, chunk_index, chunk_sha256)` MUST be a one-effect no-op returning `ACK_DUPLICATE_OK`.
  - A repeated `(snapshot_session_id, chunk_index)` carrying a mismatched `chunk_sha256` or corrupted payload MUST fail closed with `ERR_SNAPSHOT_CHUNK_CORRUPT` without mutating committed state.
  - A chunk targeting an expired or mismatched `snapshot_session_id` MUST fail closed with `ERR_SNAPSHOT_SESSION_EXPIRED`.

## 3. `FencePreservingSnapshotCompactionContract` (`I-20`)

- **Mandatory Pre-Seal Scrub**: Sealing a snapshot requires `scrub_verified == true` confirming all forgotten payloads have been physically purged before manifest generation.
- **Canonical Fence-Bound Manifest Digest**: `manifest_sha256` MUST be computed as the lowercase hex SHA-256 over the deterministic RFC 8785 (JCS) canonical UTF-8 JSON object containing `(scope_key, snapshot_commit_cursor, authoritative_forget_fence_generation, permission_epoch_floor, scrub_verified)`.
- **Monotonic Install Guard**: Installing a snapshot whose `authoritative_forget_fence_generation` is below the local fence generation MUST fail closed with `ERR_STALE_FORGET_FENCE`.

## 4. Falsifiable Acceptance Gates (`GATE-SR21-02-01`..`06`)

- `GATE-SR21-02-01`: Verifies per-`scope_key` isolation (`I-13`), `min_delta_retention_commits` and `min_delta_retention_window_s` floors, `max_pin_lease_s` expiration/reclamation, fail-closed `ERR_DELTA_LOG_BYTE_CAP_EXCEEDED` at `max_delta_log_bytes`, and `compacted_through_version <= latest_snapshot_version` under concurrent compaction and snapshot sealing.
- `GATE-SR21-02-02`: Verifies out-of-horizon delta fetches return `ERR_DELTA_HISTORY_COMPACTED` with `(compacted_through_version, latest_snapshot_version, authoritative_forget_fence_generation)`, never silently advance `Applied`, and enforce durable Adapter-issued `SNAPSHOT_APPLIED_ACK` bound to `(adapter_id, scope_key, snapshot_id, snapshot_commit_cursor, manifest_sha256)` as necessary-but-not-sufficient for `Applied` (`I-10`, `AE-02-03`).
- `GATE-SR21-02-03`: Verifies the 3-clause snapshot fallback predicate triggers deterministically—including the exact `0.70` (`>=`) crossover boundary (`delta_bytes == snapshot_bytes * 0.70` triggers full-snapshot fallback, `< 0.70` stays on delta, and `snapshot_bytes == 0` fails closed)—with all numeric thresholds tagged `TO_VALIDATE` (`I-22`).
- `GATE-SR21-02-04`: Verifies `(snapshot_session_id, chunk_index)` idempotency under `(scope_key, snapshot_id)`: identical `chunk_sha256` replay is a one-effect no-op returning `ACK_DUPLICATE_OK`, conflicting `chunk_sha256` or corrupted payload fails closed with `ERR_SNAPSHOT_CHUNK_CORRUPT` without state mutation, and expired/mismatched sessions return `ERR_SNAPSHOT_SESSION_EXPIRED` (`I-16`).
- `GATE-SR21-02-05`: Verifies unscrubbed snapshots (`scrub_verified != true`) cannot seal, canonical RFC 8785 JCS `manifest_sha256` is independently reproducible and rejects any single-field tamper across `(scope_key, snapshot_commit_cursor, authoritative_forget_fence_generation, permission_epoch_floor, scrub_verified)`, and stale-fence installs fail closed with `ERR_STALE_FORGET_FENCE` (`I-20`).
- `GATE-SR21-02-06`: Verifies Pure-Architecture compliance and `I-23`/`I-24` trilingual normative and stable-identifier parity across Root, `docs/en/`, and `docs/zh-CN/`.
