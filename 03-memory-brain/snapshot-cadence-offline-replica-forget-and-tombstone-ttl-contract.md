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
        - "Issue #3456 (SR19-02): Canonical snapshot cadence, anti-resurrection tombstone TTL, and offline replica forget completion contract (DF-04)"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-Arch Stage-1 normative contract resolving Issue #3456 (SR19-02); runtime conformance remains OPEN/Unverified."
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
    source: null
    en: "docs/en/03-memory-brain/snapshot-cadence-offline-replica-forget-and-tombstone-ttl-contract.md"
    zh-CN: "docs/zh-CN/03-memory-brain/snapshot-cadence-offline-replica-forget-and-tombstone-ttl-contract.md"
  steward: "Owner D (Primary: Memory Brain / Governance / ForgetFence), Owner I, Owner G, Owner A"
---

# Canonical Snapshot Cadence, Anti-Resurrection Tombstone TTL, and Offline Replica Forget Completion Contract (`SR19-02` / `DF-04`)

> **Status**: `Under-Review` / `Unverified` (Pure-Architecture Stage-1 Normative Contract for Issue `#3456` / `SR19-02`)
> **Authority & Boundaries**: Closes the four explicit `OPEN` / `PENDING` items across `03-memory-brain/canonical-memory-store.md`, `03-memory-brain/memory-lifecycle-manager.md`, and `01-system-architecture/data-flows.md` (`DF-04`) via a zero-collision Stage-1 standalone contract (deferred Stage-2 back-links; zero touch on `#3254`). Exports the canonical 64-bit `authoritative_forget_fence_generation` to `SR19-01`/`SR19-03`/`SR19-06`. Strictly binds to canonical invariants `I-16`, `I-20`, `I-22`, and `GOV-DOC-001`/`GOV-DOC-002`; does **not** introduce `I-25`.

## 1. Joint D/I Anti-Resurrection Tombstone TTL Invariant (`I-20`)

- **Hard Retention Inequality**: `tombstone_retention_ttl >= max_backup_retention_ttl + safety_margin`, where `safety_margin >= 7d` (default `30d + 7d = 37d`). Configurations violating this bound MUST be statically rejected at admission.
- **Restore Fence Filtering (`RESTORE_FENCE_FILTERING`)**: Any backup snapshot whose timestamp precedes `now_utc - tombstone_retention_ttl` MUST be `FAIL_CLOSED` rejected from direct mounting so forgotten records can never resurrect.

## 2. Dual-Trigger Logical Snapshot Cadence and `I-22` RTO Binding

- **Dual-Trigger Cadence (`OR` logic, whichever arrives first)**:
  - `max_commits_between_snapshots = 10000` **OR** `max_snapshot_interval_sec = 3600`.
- **Six-Tuple `I-22` RTO Budget Binding**: Snapshot cadence parameters MUST be sized against the 6-tuple recovery profile `(commit_replay_rate, snapshot_bytes, object_count, replay_concurrency, storage_iops, target_rto_upper_bound)` so crash or cold recovery stays strictly within the `I-22` RTO ceiling.

## 3. Tri-State Offline Replica Forget Completion Semantics (`DF-04`)

| Completion State | Normative Semantics |
|---|---|
| `ONLINE_ACKED` | Online replica executes physical erasure and acknowledges within the active lease window |
| `OFFLINE_LEASE_EXPIRED_FENCED` | Offline replica lease expires; authority marks it fenced. Upon reconnect, its read path MUST `FAIL_CLOSED` returning `ERR_FENCE_GENERATION_STALE` until catch-up satisfies `local_applied_fence_generation >= authoritative_forget_fence_generation` |
| `IMMUTABLE_BACKUP_REPLAY_FILTERED` | Immutable cold backups are never mutated in place; any restore MUST filter through `MinimalAuditTombstone` to block resurrection |

## 4. Zero-Plaintext `MinimalAuditTombstone` Schema

`MinimalAuditTombstone` MUST store **only** domain-separated salted HMAC-SHA256 digests and non-sensitive metadata: `{ tombstone_digest, tenant_id_hash, authoritative_forget_fence_generation, erased_at_utc, ttl_expires_at_utc }`. Storing plaintext content, summaries, vector embeddings, or raw PII is strictly forbidden (`I-20`).

## 5. Falsifiable Acceptance Gates (`GATE-SR19-02-01`..`06`)

1. **`GATE-SR19-02-01`**: Any configuration with `tombstone_retention_ttl < max_backup_retention_ttl + 7d` is statically rejected.
2. **`GATE-SR19-02-02`**: Restoring an expired backup triggers `FAIL_CLOSED`; restoring an in-window backup achieves forgotten-ID resurrection rate `= 0`.
3. **`GATE-SR19-02-03`**: Reconnecting offline replicas with `local_applied_fence_generation < authoritative_forget_fence_generation` return `ERR_FENCE_GENERATION_STALE` 100% of the time.
4. **`GATE-SR19-02-04`**: Serialization scan of `MinimalAuditTombstone` confirms zero plaintext PII, content, summaries, or vector embeddings.
5. **`GATE-SR19-02-05`**: Dual-trigger snapshot parameters (`10000` commits / `3600s`) satisfy the `I-22` RTO budget under baseline recovery load.
6. **`GATE-SR19-02-06`**: `docs/en/` and `docs/zh-CN/` mirrors pass bilingual parity and anchor integrity checks (`GOV-DOC-001`/`GOV-DOC-002`).
