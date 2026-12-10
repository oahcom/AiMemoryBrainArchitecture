---
document_metadata:
  domain: "memory-brain"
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
        - "Issue #3456 (SR19-02): English mirror of canonical snapshot cadence, anti-resurrection tombstone TTL, and offline replica forget completion contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "English mirror for Issue #3456 (SR19-02); runtime verification remains OPEN/Unverified."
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
    canonical_scope: "Joint D/I anti-resurrection tombstone TTL invariant, dual-trigger snapshot cadence bound to I-22 RTO, tri-state offline replica forget completion (DF-04), and zero-plaintext MinimalAuditTombstone"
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

# Canonical Snapshot Cadence, Anti-Resurrection Tombstone TTL, and Offline Replica Forget Completion Contract (`SR19-02` / `DF-04`)

- Source: [Canonical root contract](../../../03-memory-brain/snapshot-cadence-offline-replica-forget-and-tombstone-ttl-contract.md)
- Source revision: d72639111adfc71d7a7b31d6fa9824401424b565
- Chinese counterpart: [权威快照节奏、防复活 Tombstone TTL 与离线副本遗忘完成契约](../../zh-CN/03-memory-brain/snapshot-cadence-offline-replica-forget-and-tombstone-ttl-contract.md)
- Status: `Under-Review` / `Unverified` (Pure-Architecture Stage-1 Normative Contract for Issue `#3456` / `SR19-02`; binds to `I-16`, `I-20`, `I-22`, `GOV-DOC-001`/`002`; does not introduce `I-25`).

## 1. Anti-Resurrection Tombstone TTL and Dual-Trigger Snapshot Cadence

- **Tombstone TTL (`I-20`)**: Configurations violating `tombstone_retention_ttl >= max_backup_retention_ttl + safety_margin` (`safety_margin >= 7d`, default `30d + 7d = 37d`) MUST be statically rejected at admission. Backups older than `now_utc - tombstone_retention_ttl` MUST `FAIL_CLOSED` under `RESTORE_FENCE_FILTERING`.
- **Snapshot Cadence (`I-22`)**: Trigger logical snapshots at `max_commits_between_snapshots = 10000` **OR** `max_snapshot_interval_sec = 3600`; cadence parameters MUST be sized against the 6-tuple RTO profile `(commit_replay_rate, snapshot_bytes, object_count, replay_concurrency, storage_iops, target_rto_upper_bound)`.

## 2. Tri-State Offline Forget (`DF-04`) and Zero-Plaintext `MinimalAuditTombstone`

- **Tri-State Completion**: `ONLINE_ACKED` (online physical erasure acked in lease), `OFFLINE_LEASE_EXPIRED_FENCED` (reconnecting replica reads MUST `FAIL_CLOSED` with `ERR_FENCE_GENERATION_STALE` until `local_applied_fence_generation >= authoritative_forget_fence_generation`), and `IMMUTABLE_BACKUP_REPLAY_FILTERED` (any restore MUST filter through `MinimalAuditTombstone` to block resurrection).
- **`MinimalAuditTombstone`**: MUST store ONLY domain-separated salted HMAC-SHA256 digests and metadata (`tombstone_digest`, `tenant_id_hash`, `authoritative_forget_fence_generation`, `erased_at_utc`, `ttl_expires_at_utc`); strictly forbids plaintext content, summaries, embeddings, or raw PII.

## 3. Falsifiable Acceptance Gates (`GATE-SR19-02-01`..`06`)

- `GATE-SR19-02-01`: Statically reject `tombstone_retention_ttl < max_backup_retention_ttl + 7d`.
- `GATE-SR19-02-02`: Expired backups fail closed; in-window backup restores yield `0` forgotten-ID resurrections.
- `GATE-SR19-02-03`: Stale reconnecting offline replicas return `ERR_FENCE_GENERATION_STALE` 100%.
- `GATE-SR19-02-04`: `MinimalAuditTombstone` scan confirms zero plaintext PII/content/embeddings.
- `GATE-SR19-02-05`: Dual-trigger snapshot parameters satisfy `I-22` RTO budget under baseline load.
- `GATE-SR19-02-06`: Bilingual parity and anchor integrity checks pass (`GOV-DOC-001`/`002`).
