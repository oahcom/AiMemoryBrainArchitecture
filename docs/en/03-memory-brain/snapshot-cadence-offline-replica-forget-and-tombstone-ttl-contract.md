---
document_metadata:
  domain: "memory-brain"
  role: "design-specification"
  lifecycle:
    approval:
      decision_status: "Draft"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #3456 (SR19-02): English mirror of proposed snapshot cadence, anti-resurrection tombstone TTL, and offline replica forget disposition contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "English mirror for Issue #3456 (SR19-02); pending joint Owner D/I ratification and runtime verification."
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archived_reason: null
      archival_reference: null
  authority:
    canonical_status: "Non-Canonical"
    canonical_scope: "Proposed joint D/I anti-resurrection tombstone TTL invariant, dual-trigger snapshot cadence bound to I-22 RTO, tri-state offline replica forget disposition (DF-04), and zero-plaintext MinimalAuditTombstone projection"
    canonical_scope_id: "memory-brain/snapshot-cadence-offline-replica-forget-tombstone-ttl"
    canonical_scope_keywords:
      - "memory-brain"
      - "snapshot-cadence"
      - "tombstone-ttl"
      - "offline-replica-forget"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "03-memory-brain/snapshot-cadence-offline-replica-forget-and-tombstone-ttl-contract.md"
    en: null
    zh-CN: "docs/zh-CN/03-memory-brain/snapshot-cadence-offline-replica-forget-and-tombstone-ttl-contract.md"
  steward: "Owner D (Primary: Memory Brain / Governance / ForgetFence), Owner I, Owner G, Owner A"
---

# Snapshot Cadence, Anti-Resurrection Tombstone TTL, and Offline Replica Forget Disposition Contract (`SR19-02` / `DF-04`)

- Source: [Root contract](../../../03-memory-brain/snapshot-cadence-offline-replica-forget-and-tombstone-ttl-contract.md)
- Source revision: abd6d7f726a414fa13872735fc31e84817807dbd
- Chinese counterpart: [快照节奏、防复活 Tombstone TTL 与离线副本遗忘处置契约](../../zh-CN/03-memory-brain/snapshot-cadence-offline-replica-forget-and-tombstone-ttl-contract.md)
- Status: `Draft` / `Non-Canonical` / `Unverified` (Pure-Architecture Stage-1 Companion Contract for Issue `#3456` / `SR19-02`; pending joint Owner D/I ratification; binds to `I-16` idempotency by `ForgetOperation ID`, `I-20`, `I-22`, `GOV-DOC-001`/`002`; does not introduce `I-25`).

## 1. Proposed Anti-Resurrection Tombstone TTL and Dual-Trigger Snapshot Cadence

- **Proposed Tombstone TTL (`I-20`, Pending Joint Owner D/I Ratification)**: Enforce `tombstone_retention_ttl >= max_backup_retention_ttl + safety_margin` (`safety_margin >= 7d [TO_VALIDATE]`, default `30d + 7d = 37d [TO_VALIDATE]`). Unknown, unbounded, non-positive, or unattested `max_backup_retention_ttl` MUST fail closed into quarantine (`QUARANTINE_FAIL_STOP` / `RestoreFenced`). Backups older than `now_utc - tombstone_retention_ttl` MUST `FAIL_CLOSED` under `RESTORE_FENCE_FILTERING`.
- **Snapshot Cadence (`I-22`)**: Trigger logical snapshots at `max_commits_between_snapshots = 10000 [TO_VALIDATE]` **OR** `max_snapshot_interval_sec = 3600 [TO_VALIDATE]`, bound to the 6-tuple RTO profile `(commit_replay_rate, snapshot_bytes, object_count, replay_concurrency, storage_iops, target_rto_upper_bound)` targeting `target_rto_upper_bound <= 300s [TO_VALIDATE]` on the baseline profile (`10000` commits, `1 GiB`, `100000` objects, `4` workers, `3000` IOPS NVMe).

## 2. Tri-State Offline Forget Disposition (`DF-04`) and `MinimalAuditTombstone` Projection

- **Tri-State Disposition**: `ONLINE_ACKED` (online idempotent `I-16` physical/cryptographic erasure acked in lease; contributes to completion), `OFFLINE_LEASE_EXPIRED_FENCED` (**fail-closed access-suppression / containment ONLY — NOT Global Forget Completion**; reconnecting replica reads `FAIL_CLOSED` with `ERR_FENCE_GENERATION_STALE` until `local_applied_fence_generation >= authoritative_forget_fence_generation`), and `IMMUTABLE_BACKUP_REPLAY_FILTERED` (immutable backups filtered via canonical Tombstone / `MinimalAuditTombstone` on restore).
- **`MinimalAuditTombstone` Projection**: Zero-plaintext audit summary projection derived from — never replacing or shrinking — the frozen canonical `Tombstone` record in `canonical-memory-store.md` §9 (`partition_id`, `target_type`, `forget_operation_id`, `target_set_digest`, `i_permission_epoch`). Stores ONLY domain-separated salted HMAC-SHA256 digests and metadata (`tombstone_digest`, `tenant_id_hash`, `authoritative_forget_fence_generation`, `erased_at_utc`, `ttl_expires_at_utc`); strictly forbids plaintext content, summaries, embeddings, or raw PII.

## 3. Falsifiable Acceptance Gates (`GATE-SR19-02-01`..`06`)

- `GATE-SR19-02-01`: Statically reject `tombstone_retention_ttl < max_backup_retention_ttl + 7d [TO_VALIDATE]` and quarantine unknown/unbounded/non-positive backup retention ceilings.
- `GATE-SR19-02-02`: Expired backups fail closed; in-window backup restores yield `0` forgotten-ID resurrections.
- `GATE-SR19-02-03`: Stale reconnecting offline replicas return `ERR_FENCE_GENERATION_STALE` 100%, and `OFFLINE_LEASE_EXPIRED_FENCED` never advances Global Forget Completion.
- `GATE-SR19-02-04`: `MinimalAuditTombstone` scan confirms zero plaintext PII/content/embeddings while preserving canonical §9 `Tombstone` compatibility.
- `GATE-SR19-02-05`: Reproducible baseline recovery (`10000` commits, `1 GiB`, `100000` objects, `4` workers, `3000` IOPS) satisfies `target_rto_upper_bound <= 300s [TO_VALIDATE]` (`I-22`).
- `GATE-SR19-02-06`: Bilingual parity and anchor integrity checks pass (`GOV-DOC-001`/`002`).
