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
      archival_reason: null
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
- Source revision: 6c7aeea5ced5f9368670480515941b24ebec1f48
- Chinese counterpart: [快照节奏、防复活 Tombstone TTL 与离线副本遗忘处置契约](../../zh-CN/03-memory-brain/snapshot-cadence-offline-replica-forget-and-tombstone-ttl-contract.md)
- Status: `Draft` / `Non-Canonical` / `Unverified` (Pure-Architecture Stage-1 Companion Contract for Issue `#3456` / `SR19-02`; pending joint Owner D / Owner I ratification)
- Authority & Boundaries: Proposes closure for the four explicit `OPEN` / `PENDING` items across `03-memory-brain/canonical-memory-store.md`, `03-memory-brain/memory-lifecycle-manager.md`, and `01-system-architecture/data-flows.md` (`DF-04`) via a zero-collision Stage-1 companion contract (deferred Stage-2 back-links; zero touch on `#3254`). Exports the monotonic 64-bit `authoritative_forget_fence_generation` to `SR19-01`/`SR19-03`/`SR19-06` and explicitly inherits `I-16` idempotency keyed by `ForgetOperation ID` with monotonic fence installation. Strictly binds to canonical invariants `I-16`, `I-20`, `I-22`, and `GOV-DOC-001`/`GOV-DOC-002`; does **not** introduce new top-level invariants beyond `I-24`.

## 1. Proposed Joint D/I Anti-Resurrection Tombstone TTL Invariant (`I-20`)

- **Proposed Hard Retention Inequality (Pending Joint Owner D/I Ratification; unified with `09-security-governance/forget-anti-rollback-recovery-addendum.md` §3 `AntiResurrectionRetentionAttestation` & `AID-2026-001` §4)**: `tombstone_retention_ttl_ms > max_backup_retention_ttl_ms + max_offline_witness_sync_lease_ms` (closing offline witness-lease resurrection windows under `I-20`) and `max_backup_retention_ttl_ms >= dek_rup_grace_ttl_ms`. Separately, as non-binding operational guidance outside the binding inequality, deployments are recommended to provision an additional `7d [TO_VALIDATE]` operational buffer above the minimum bound. This joint inequality remains **Pending Joint Owner D/I Ratification** (non-binding until explicitly ratified by both Owners D and I); upon bilateral ratification, configurations violating either bound MUST be statically rejected fail-closed at admission.
- **Owner I Unknown/Unbounded Backup Quarantine**: Preserving Owner I anti-rollback policy, any unknown, unbounded, non-positive, or unattested `max_backup_retention_ttl` ceiling MUST fail closed and enter quarantine (`QUARANTINE_FAIL_STOP` / `RestoreFenced`); restore activation MUST remain blocked until an attested finite positive bound is verified.
- **Restore Fence Filtering (`RESTORE_FENCE_FILTERING`)**: Any backup snapshot whose timestamp precedes `now_utc - tombstone_retention_ttl` MUST be `FAIL_CLOSED` rejected from direct mounting so forgotten records can never resurrect.
- **No Early Tombstone Garbage Collection (`NO_EARLY_TOMBSTONE_GC`)**: `ttl_expires_at_utc` is measured in UTC seconds from `erased_at_utc` (`ttl_expires_at_utc = erased_at_utc + tombstone_retention_ttl`). A canonical `Tombstone` or its required restore-fence / `MinimalAuditTombstone` projection MUST NOT be garbage-collected while `now_utc < ttl_expires_at_utc` or while any retained backup snapshot or un-converged offline replica replay path could still reintroduce the forgotten record; attempted early GC MUST fail closed (`ERR_TOMBSTONE_TTL_ACTIVE`).

## 2. Dual-Trigger Logical Snapshot Cadence and `I-22` RTO Binding

- **Dual-Trigger Cadence (`OR` logic, whichever arrives first)**:
  - `max_commits_between_snapshots = 10000 [TO_VALIDATE]` **OR** `max_snapshot_interval_sec = 3600 [TO_VALIDATE]`.
- **Six-Tuple `I-22` RTO Budget Binding**: Snapshot cadence parameters MUST be sized against the 6-tuple recovery profile `(commit_replay_rate, snapshot_bytes, object_count, replay_concurrency, storage_iops, target_rto_upper_bound)` so crash or cold recovery stays strictly within `target_rto_upper_bound <= 300s [TO_VALIDATE]` under the reproducible baseline workload (`10000` commits, `1 GiB` snapshot, `100000` objects, `4` replay workers, `3000` IOPS NVMe).

## 3. Tri-State Offline Replica Forget Disposition and Containment Semantics (`DF-04`)

| Replica State | Normative Disposition & Completion Boundary |
|---|---|
| `ONLINE_ACKED` | **Erasure-acked (contributes to completion)**: Online replica executes idempotent (`I-16` by `ForgetOperation ID`) physical/cryptographic erasure and acknowledges within the active lease window. |
| `OFFLINE_LEASE_EXPIRED_FENCED` | **Fail-closed access-suppression / containment ONLY (NOT Global Forget Completion)**: Offline replica lease expires; authority marks it fenced. Upon reconnect, its read path MUST `FAIL_CLOSED` returning `ERR_FENCE_GENERATION_STALE` until catch-up satisfies `local_applied_fence_generation >= authoritative_forget_fence_generation`. Lease expiry or fencing MUST NOT satisfy or auto-advance Global Forget Completion, which requires physical/cryptographic erasure evidence under Owner D/I joint completion rules. |
| `IMMUTABLE_BACKUP_REPLAY_FILTERED` | **Immutable cold-backup restore filter**: Immutable cold backups are never mutated in place; any restore MUST filter through the canonical Tombstone / `MinimalAuditTombstone` fence to block resurrection. |

## 4. Zero-Plaintext `MinimalAuditTombstone` Projection Schema

`MinimalAuditTombstone` is a **zero-plaintext audit summary projection** derived from — and strictly distinct from, never replacing or shrinking — the frozen canonical `Tombstone` record in `03-memory-brain/canonical-memory-store.md` §9 (which retains `partition_id`, `target_type`, `forget_operation_id`, `target_set_digest`, `i_permission_epoch`, and related governance fields). `MinimalAuditTombstone` MUST store **only** domain-separated salted HMAC-SHA256 digests and non-sensitive audit metadata: `{ tombstone_digest, tenant_id_hash, authoritative_forget_fence_generation, erased_at_utc, ttl_expires_at_utc }`. Storing plaintext content, summaries, vector embeddings, or raw PII is strictly forbidden (`I-20`).

## 5. Falsifiable Acceptance Gates (`GATE-SR19-02-01`..`07`)

1. **`GATE-SR19-02-01`**: Any configuration violating `tombstone_retention_ttl_ms > max_backup_retention_ttl_ms + max_offline_witness_sync_lease_ms` or `max_backup_retention_ttl_ms >= dek_rup_grace_ttl_ms` (upon joint D/I ratification; the recommended `7d [TO_VALIDATE]` operational buffer remains separate non-binding operational guidance), or presenting an unknown/unbounded/non-positive/unattested `max_backup_retention_ttl_ms` ceiling, is statically rejected or quarantined fail-closed (`I-20`).
2. **`GATE-SR19-02-02`**: Restoring an expired backup triggers `FAIL_CLOSED`; restoring an in-window backup achieves forgotten-ID resurrection rate `= 0`.
3. **`GATE-SR19-02-03`**: Reconnecting offline replicas with `local_applied_fence_generation < authoritative_forget_fence_generation` return `ERR_FENCE_GENERATION_STALE` 100% of the time, and `OFFLINE_LEASE_EXPIRED_FENCED` never advances Global Forget Completion.
4. **`GATE-SR19-02-04`**: Serialization scan of `MinimalAuditTombstone` confirms zero plaintext PII, content, summaries, or vector embeddings while preserving canonical §9 `Tombstone` compatibility.
5. **`GATE-SR19-02-05`**: Under the reproducible baseline profile (`10000` commits, `1 GiB` snapshot, `100000` objects, `4` workers, `3000` IOPS), cold/crash recovery satisfies `target_rto_upper_bound <= 300s [TO_VALIDATE]` (`I-22`).
6. **`GATE-SR19-02-06`**: `docs/en/` and `docs/zh-CN/` mirrors pass bilingual parity and anchor integrity checks (`GOV-DOC-001`/`GOV-DOC-002`).
7. **`GATE-SR19-02-07`**: Attempting to garbage-collect a canonical `Tombstone` or its restore-fence / `MinimalAuditTombstone` projection before `now_utc >= ttl_expires_at_utc` (or while an in-window backup or un-converged offline replica replay path remains) is rejected fail-closed with `ERR_TOMBSTONE_TTL_ACTIVE` 100% of the time.
