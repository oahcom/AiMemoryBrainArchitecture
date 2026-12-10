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
        - "Issue #3515 (SR21-02): DeltaRetentionHorizonContract, FullSnapshotFallbackThresholdContract, and FencePreservingSnapshotCompactionContract (closes DF-03 & data-flows §4.3/§12)"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-Arch Stage-1 normative contract resolving Issue #3515 (SR21-02); runtime conformance remains OPEN/Unverified."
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
    canonical_status: "Canonical"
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
    source: null
    en: "docs/en/01-system-architecture/delta-retention-horizon-and-snapshot-fallback-compaction-contract.md"
    zh-CN: "docs/zh-CN/01-system-architecture/delta-retention-horizon-and-snapshot-fallback-compaction-contract.md"
  steward: "Owner G (Primary: Storage / Context), Owner D (Memory Brain / ForgetFence), Owner F (Memory Runtime), Owner C (Agent Integration)"
---

# Delta Retention Horizon, Full-Snapshot Fallback Threshold, and Fence-Preserving Snapshot Compaction Contract (`SR21-02`)

> **Status**: `Under-Review` / `Unverified` (Pure-Architecture Stage-1 Normative Contract for Issue `#3515` / `SR21-02`, closing `DF-03`)
> **Authority & Boundaries**: Complements `01-system-architecture/data-flows.md` (§4.3 Reconnect, offline, and version mismatch, §12 Open questions `DF-03`) via deferred Stage-2 back-links for zero file collision. Strictly binds to `I-10`, `I-13`, `I-16`, `I-20`, `I-22`, `I-23`, `I-24`; does **not** introduce `I-25`.

## 1. `DeltaRetentionHorizonContract` (`I-13`, `I-22`)

- **Per-Scope Dual Floors & Hard Byte Cap**: Isolated strictly by `scope_key` (`I-13`), each delta log enforces `min_delta_retention_commits`, `min_delta_retention_window_s`, `max_delta_log_bytes`, and `max_pin_lease_s` (all explicitly tagged `TO_VALIDATE` per `I-22`).
- **Compaction Safety Invariant**: `compacted_through_version <= latest_snapshot_version` MUST hold unconditionally; compacting past the latest durable snapshot is strictly forbidden.
- **Deterministic Out-of-Horizon Rejection**: Any delta fetch requesting a version at or below `compacted_through_version` MUST return `ERR_DELTA_HISTORY_COMPACTED` carrying `(compacted_through_version, latest_snapshot_version, authoritative_forget_fence_generation)`.

## 2. `FullSnapshotFallbackThresholdContract` (`I-10`, `I-16`)

- **3-Clause Deterministic Fallback Predicate**: A consumer MUST switch from incremental delta catch-up to full-snapshot fallback whenever ANY of the three clauses holds:
  1. `requested_version <= compacted_through_version`, OR
  2. `lag_commits > snapshot_fallback_commit_threshold` (`TO_VALIDATE`), OR
  3. `delta_bytes > snapshot_bytes * crossover_ratio` (`TO_VALIDATE`).
- **No Silent `Applied` Advancement (`I-10`)**: Version gaps MUST NEVER silently advance `Applied`; `Applied` advances ONLY upon durable receipt of explicit `SNAPSHOT_APPLIED_ACK`.
- **Resumable Chunk Idempotency (`I-16`)**: Chunked snapshot transfer uses deterministic status codes `ACK_DUPLICATE_OK`, `ERR_SNAPSHOT_CHUNK_CORRUPT`, and `ERR_SNAPSHOT_SESSION_EXPIRED`.

## 3. `FencePreservingSnapshotCompactionContract` (`I-20`)

- **Mandatory Pre-Seal Scrub**: Sealing a snapshot requires `scrub_verified == true` confirming all forgotten payloads have been physically purged before manifest generation.
- **Fence-Bound Manifest Digest**: Snapshot manifests bind `(scope_key, snapshot_commit_cursor, authoritative_forget_fence_generation, permission_epoch_floor)` into `manifest_sha256`.
- **Monotonic Install Guard**: Installing a snapshot whose `authoritative_forget_fence_generation` is below the local fence generation MUST fail closed with `ERR_STALE_FORGET_FENCE`.

## 4. Falsifiable Acceptance Gates (`GATE-SR21-02-01`..`06`)

- `GATE-SR21-02-01`: `compacted_through_version <= latest_snapshot_version` holds under concurrent compaction and snapshot sealing.
- `GATE-SR21-02-02`: Out-of-horizon delta fetches return `ERR_DELTA_HISTORY_COMPACTED` and never silently advance `Applied` (`I-10`).
- `GATE-SR21-02-03`: The 3-clause snapshot fallback predicate triggers deterministically with all numeric thresholds tagged `TO_VALIDATE` (`I-22`).
- `GATE-SR21-02-04`: Duplicate, corrupted, and expired snapshot chunk transfers emit `ACK_DUPLICATE_OK`, `ERR_SNAPSHOT_CHUNK_CORRUPT`, and `ERR_SNAPSHOT_SESSION_EXPIRED` (`I-16`).
- `GATE-SR21-02-05`: Unscrubbed snapshots (`scrub_verified != true`) cannot seal, and stale snapshots fail closed with `ERR_STALE_FORGET_FENCE` (`I-20`).
- `GATE-SR21-02-06`: Pure-Architecture compliance and `I-23`/`I-24` bilingual mirror parity pass.
