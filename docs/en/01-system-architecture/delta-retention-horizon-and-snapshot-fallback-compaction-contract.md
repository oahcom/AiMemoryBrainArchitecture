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
  steward: "Owner G (Primary: Storage / Context), Owner D (Memory Brain / ForgetFence), Owner F (Memory Runtime), Owner C (Agent Integration)"
---

# Delta Retention Horizon, Full-Snapshot Fallback Threshold, and Fence-Preserving Snapshot Compaction Contract (`SR21-02`)

- Source: [Canonical root contract](../../../01-system-architecture/delta-retention-horizon-and-snapshot-fallback-compaction-contract.md)
- Source: [01-system-architecture/delta-retention-horizon-and-snapshot-fallback-compaction-contract.md](../../../01-system-architecture/delta-retention-horizon-and-snapshot-fallback-compaction-contract.md)
- Source revision: 18dc2fde143ecd2f0e59382e7620807ea56da258
- Chinese counterpart: [增量历史保留视界、全量快照回退阈值与围栏保真快照压缩契约](../../zh-CN/01-system-architecture/delta-retention-horizon-and-snapshot-fallback-compaction-contract.md)
- Status: `Under-Review` / `Unverified` (Stage-1 Pure-Arch Contract for Issue `#3515` / `SR21-02`, closing `DF-03`; binds to `I-10`, `I-13`, `I-16`, `I-20`, `I-22`, `I-23`, `I-24`; no `I-25`).

## 1. Delta Retention Horizon & Full-Snapshot Fallback

- Per-`scope_key` (`I-13`) bounds (`min_delta_retention_commits`, `min_delta_retention_window_s`, `max_delta_log_bytes`, `max_pin_lease_s`, all `TO_VALIDATE` `I-22`); invariant `compacted_through_version <= latest_snapshot_version` MUST hold unconditionally; out-of-horizon fetches MUST return `ERR_DELTA_HISTORY_COMPACTED` carrying `(compacted_through_version, latest_snapshot_version, authoritative_forget_fence_generation)`.
- Consumers MUST switch to 3-clause fallback (`requested_version <= compacted_through_version` OR `lag_commits > snapshot_fallback_commit_threshold` (`TO_VALIDATE`) OR `delta_bytes > snapshot_bytes * crossover_ratio` (`TO_VALIDATE`)); version gaps MUST NOT silently advance `Applied`, which advances only on `SNAPSHOT_APPLIED_ACK` (`I-10`); chunk codes `ACK_DUPLICATE_OK`, `ERR_SNAPSHOT_CHUNK_CORRUPT`, `ERR_SNAPSHOT_SESSION_EXPIRED` (`I-16`).

## 2. Fence-Preserving Compaction & Acceptance Gates (`GATE-SR21-02-01`..`06`)

- Requires `scrub_verified == true`, binds `(scope_key, snapshot_commit_cursor, authoritative_forget_fence_generation, permission_epoch_floor)` into `manifest_sha256`, and stale installs MUST fail closed via `ERR_STALE_FORGET_FENCE` (`I-20`).
- `GATE-SR21-02-01..06` verify compaction safety, `ERR_DELTA_HISTORY_COMPACTED` + `I-10`, 3-clause `TO_VALIDATE` fallback, `I-16` chunk codes, `I-20` scrub/`ERR_STALE_FORGET_FENCE`, and `I-23`/`I-24` parity.
