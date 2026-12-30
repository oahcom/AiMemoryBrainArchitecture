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
      last_verification_note: "Draft/Candidate Stage 1 normative design specification and falsifiable acceptance gates for Issue #3411 (SR17-02); Owner D/F/E review and executable harness verification remain pending."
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
    canonical_scope: "Normative design contract for Canonical Delta API, four-phase SnapshotBootstrapHandshake, and six-tuple IndexWatermark gap-healing state machine (Issue #3411 / SR17-02)"
    canonical_scope_id: "memory-brain/canonical-delta-api-and-snapshot-replay"
    canonical_scope_keywords:
      - canonical-delta-api
      - snapshot-bootstrap-handshake
      - index-watermark
      - gap-healing
      - commit-cursor
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "03-memory-brain/canonical-delta-api-and-snapshot-replay-contract.md"
    en: null
    zh-CN: "docs/zh-CN/03-memory-brain/canonical-delta-api-and-snapshot-replay-contract.md"
---

# Canonical Delta API, Consistent Snapshot Bootstrap Handshake, and IndexWatermark Gap-Healing Contract

- Version: 1.0.0-draft | Status: **Draft / Candidate** (not final SSOT until accepted by Owners D, F, E) | Issue: `#3411` (`SR17-02`)
- Source: [Normative source specification](../../../03-memory-brain/canonical-delta-api-and-snapshot-replay-contract.md) | Source revision: b3fe00f62c25737f46638c6c12414872bcc55b8c
- Stage 1 boundary: standalone contract + EN/ZH-CN mirrors only; Stage 2 pointer updates (`03-memory-brain/commit-cursor-semantics.md` L54, L65–72, L83–95; `05-memory-runtime/retrieval-engine.md` §11, L125–132, L166) are deferred. Orthogonal to `SR15-01` (`#3335`, read-only `min_retained_cursor`) and `CM14-05` (`#3394`). Zero edits to `crates/**` or `INDEX.md`.

## 1. Purpose, Invariants, and Ownership
Closes `OPEN: canonical delta API, watermark granularity` across Memory Brain (Owner D: canonical `CanonicalCommitCursor`, `CanonicalDeltaRead`, snapshot pin leases), Derived Indexing (Owner E: consumer projection without redefining order), and Memory Runtime (Owner F: `IndexWatermark`, gap-healing, read-through policy).
- `I-16`: Retries and snapshot-to-delta replay MUST be idempotent (`sequence > base_cursor.sequence`) with `commit_digest` verification.
- `I-20`: Retention/forget MUST cover derived records; `reset to latest` is banned; overlays/rebuilds MUST apply `DELETE`/`TOMBSTONE`/`POLICY_REVOKE` masking.
- `I-22`: Thresholds MUST be validated reproducibly; `I-23`/`I-24`: Root/EN/ZH-CN MUST keep semantic, identifier, status, and blob-revision parity (strictly within `I-01`–`I-24`).

## 2. CanonicalCommitCursor Preservation and CanonicalDeltaRead API
`CanonicalCommitCursor = (authority_identity, epoch_or_incarnation, tenant_id, shard_id, sequence)` (`commit-cursor-semantics.md:65`). Implementations MUST NOT alter arity or compare cursors across differing `(authority_identity, epoch_or_incarnation, tenant_id, shard_id)` prefixes; integrity uses `commit_digest: bytes32`.

| Field | Dir | Type / Bounds | Normative Semantics |
|---|---|---|---|
| `after_cursor` | Req | `CanonicalCommitCursor` | Exclusive lower bound; server MUST return only `sequence > after_cursor.sequence` in matching prefix. |
| `up_to_sequence` | Req | `Optional<u64>` | Inclusive upper bound; if `< after_cursor.sequence`, server MUST reject. |
| `max_commits` / `max_bytes` | Req | `u32` (`512`, cap `2048`) / `u64` (`4 MiB`, cap `16 MiB`) | Exceeding `2048` MUST clamp or fail closed. If commit at `after_cursor.sequence + 1` alone exceeds `max_bytes`, server MUST return that single commit with `SINGLE_COMMIT_EXCEEDS_MAX_BYTES` to prevent HoL deadlock. |
| `caller_role` / `deadline_ms` | Req | `INDEX_CONSUMER \| RETRIEVAL_READ_THROUGH \| GAP_HEALER` / `u32 > 0` | Controls queuing/quota; MUST NOT weaken partition/digest checks. Non-positive `deadline_ms` MUST be rejected. |
| `records[]` / `next_cursor` | Resp | `List<CanonicalCommitRecord>` / `CanonicalCommitCursor` | Ascending `sequence`; each record MUST carry `cursor`, `commit_digest`, payload, and `DELETE`/`TOMBSTONE`/`POLICY_REVOKE` markers. |
| `min_retained_cursor` / `has_more` / `flags` | Resp | `CanonicalCommitCursor` / `bool` / `Set<Flag>` | Read-only `SR15-01` floor; remaining-commit indicator and `SINGLE_COMMIT_EXCEEDS_MAX_BYTES`. |

Every `CanonicalDeltaRead` failure MUST return one typed error (no silent truncation or implicit reset):
- `HISTORY_COMPACTED` (`after_cursor.sequence + 1 < min_retained_cursor.sequence`, includes `min_retained_cursor`): consumer MUST enter `watermark_health = REBUILDING` (`BOOTSTRAPPING` phase) and run `SnapshotBootstrapHandshake`; `reset to latest` MUST NOT run.
- `GAP_DETECTED` (missing `[expected, observed - 1]`): MUST enter `GAP_HEALING` via `GAP_HEALER`.
- `EPOCH_MISMATCH`: MUST halt replay, re-anchor authority, and re-bootstrap if continuity is unproven.
- `CURSOR_DIGEST_MISMATCH` / `PARTITION_MISMATCH` / `FUTURE_CURSOR`: MUST fail closed (quarantine divergent state / reject cross-partition without leaking counts / never fabricate commits).

## 3. Four-Phase `SnapshotBootstrapHandshake` Protocol
1. **`BeginSnapshotBootstrap`**: Owner D freezes partition snapshot and returns `(snapshot_id, base_cursor, coverage_version, snapshot_pin_expires_at)` with monotonic `coverage_version` and finite `snapshot_pin_ttl_ms` lease.
2. **`ReadSnapshotChunk`**: Consumer streams deterministic chunks, verifies digests, and keeps `TOMBSTONE`/`POLICY_REVOKE` markers; expiry returns `SNAPSHOT_PIN_EXPIRED` and releases lease.
3. **`CommitSnapshotBaseline`**: After manifest digest check, consumer atomically publishes `coverage_version`, sets `IndexWatermark.applied_through = base_cursor`, and releases lease; partial state MUST NOT become visible early.
4. **`ExclusiveDeltaReplay`**: Consumer resumes `CanonicalDeltaRead` with `after_cursor = base_cursor` (`sequence > base_cursor.sequence`); `reset to latest` MUST NOT be permitted in any phase.

## 4. Authoritative Four-Axis `IndexWatermark` SSOT Binding, Gap-Healing, and Read-Through Policy
**Single Authoritative `IndexWatermark` SSOT**: The sole authoritative definition of `IndexWatermark` (four independent monotonic axes `applied_through: CanonicalCommitCursor`, `applied_fence_cursor: Option<ForgetFenceCursor>`, `permission_epoch: Option<PermissionEpoch>`, `applied_lifecycle_cursor: Option<LifecycleEventCursor>`, plus local derived metadata `index_generation`, `schema_version`, `has_gap`) and its verification state machine (`UnverifiedReported -> AuthorityVerified | GapBlocked | FenceRejected | FailClosedUnavailable`) is governed by `10-storage-consistency/authoritative-four-axis-watermark-and-version-fence-contract.md` (`#3222`) together with active `05-memory-runtime/` contracts (`05-memory-runtime/retrieval-engine.md`, `05-memory-runtime/fence-aware-retrieval-and-cache-convergence-contract.md`, `05-memory-runtime/phase-3.5-forget-suppression-and-cursor-consumption.md`). This document does **not** define a competing or forked `IndexWatermark` schema or verification FSM. Per `(index_id, partition_id)`, Owner F pairs that SSOT `IndexWatermark` (`applied_through`, `coverage_version: u64`, `schema_version`) with the subordinate consumer-local operational gap-healing sub-status `watermark_health ∈ {HEALTHY, LAGGING, GAP_HEALING, STALLED_GAP, REBUILDING}` (aligned with `SR18-02` & `SR24-01`; `GAP_HEALING`/`STALLED_GAP`/`REBUILDING` map to `has_gap == true` / `GapBlocked` in `#3222` §5.1 and MUST NOT admit `AuthorityVerified` production reads; `DEGRADED_STALE` is strictly an orthogonal read-response `freshness_status`). `IndexWatermark` MUST NOT be compared across partitions or treated as Forget proof.
- **`HEALTHY` / `LAGGING` / `STALLED_GAP` / `REBUILDING`**: Contiguous within SLO / contiguous catch-up / unresolved gap budget exhausted (`applied_through` frozen) / full or range snapshot-bootstrap rebuild (`BOOTSTRAPPING` phase of `SnapshotBootstrapHandshake` maps directly to `REBUILDING`).
- **`GAP_HEALING`**: On observing `k + 1` while `k` is missing, consumer MUST pin `applied_through` at `k - 1` and buffer `k + 1..` in a bounded reorder buffer; the gap closes ONLY via (1) `GAP_HEALER` backfill applying the missing committed event(s) (`RESOLVED_APPLIED`) OR (2) verifying an `Owner D`-signed `CommittedNoOpCoverageCredential` bound to the exact `consumer_id`, partition, and sequence range (`RESOLVED_COMMITTED_NO_OP` per `SR18-02` §2.1; `ABORTED` tombstones MUST NOT be emitted or accepted). On backfill failure, timeout, `HISTORY_COMPACTED`, or buffer overflow, consumer MUST transition through `STALLED_GAP` and escalate to `REBUILDING` (`SnapshotBootstrapHandshake`) and MUST NOT skip gaps or tombstones.
- **Read-through & Unified Read Modes (aligned with `SR18-02` §4)**: Under ALL read modes, if authoritative multi-lineage `active_forget_fences` is unverifiable or any active lineage is missing/lagging on the partition, Runtime MUST fail closed immediately with `REJECTED_FORGET_FENCE` (`I-20`, never degrading to stale). Only when full multi-lineage typed `ForgetFence` parity holds: in `STRICT_CONSISTENT` (unified with `SR18-02` `STRICT_RYW`), Runtime MAY execute bounded `RETRIEVAL_READ_THROUGH` and MUST apply `DELETE`/`TOMBSTONE`/`POLICY_REVOKE` masking (`I-20`), or fail closed with `INDEX_STALE_RETRYABLE` on deadline/budget exhaustion; in `BOUNDED_STALE_ALLOWED` (unified with `SR18-02` `BOUNDED_WAIT_OR_STALE_FLAG`), Runtime MAY serve bounded-stale results only with `freshness_status = DEGRADED_STALE` (canonical tag; supersedes informal `STALE_FLAG`), `served_cursor = applied_through`, and `lag_commits`—a lagging index MUST NOT masquerade as `FRESH`.

## 5. Falsifiable Acceptance Gates (`GATE-SR-DELTA-01`..`06`, `SPECIFIED / NOT RUN`)
| Gate | Scenario | Falsifiable Pass Criterion |
|---|---|---|
| `GATE-SR-DELTA-01` | 100k backlog + 6 MiB commit (`max_bytes=4 MiB`, `max_commits=512`, 64 consumers) | 100% normal batches obey caps; 6 MiB commit delivered via `SINGLE_COMMIT_EXCEEDS_MAX_BYTES`, 0 HoL deadlock/OOM. |
| `GATE-SR-DELTA-02` | `SnapshotBootstrapHandshake` under 2,000 TPS `UPSERT` + `DELETE`/`TOMBSTONE` | Replay starts at `base_cursor.sequence + 1`; bit-exact convergence, 0 lost events, 0 tombstone resurrection. |
| `GATE-SR-DELTA-03` | `min_retained_cursor` truncation + stalled snapshot past `snapshot_pin_expires_at` | 100% `HISTORY_COMPACTED` with floor; 100% `reset to latest` rejected; 100% `SNAPSHOT_PIN_EXPIRED` + GC resume. |
| `GATE-SR-DELTA-04` | Injected epoch bumps, cross-partition cursors, future seqs, tampered `commit_digest` | 100% fail closed with `EPOCH_MISMATCH`, `PARTITION_MISMATCH`, `FUTURE_CURSOR`, `CURSOR_DIGEST_MISMATCH`. |
| `GATE-SR-DELTA-05` | Drop commit `k`, deliver `k+1..k+50` (in-window vs exhausted) | `applied_through` pinned at `k - 1`; in-window heals contiguously via `RESOLVED_APPLIED` or `SR18-02` `CommittedNoOpCoverageCredential` (`RESOLVED_COMMITTED_NO_OP`); exhausted transitions through `STALLED_GAP` to `REBUILDING` (`SnapshotBootstrapHandshake`). |
| `GATE-SR-DELTA-06` | Read-through masking, honest degradation, EN/ZH-CN parity | 100% tombstone/revoke masking, 0% silent `FRESH`, 100% strict `INDEX_STALE_RETRYABLE`, 100% parity. |

## 6. Authoritative Primary References
- [PostgreSQL Streaming Replication](https://www.postgresql.org/docs/current/protocol-replication.html) | [Admin Functions](https://www.postgresql.org/docs/current/functions-admin.html) | [CockroachDB `CREATE CHANGEFEED`](https://docs.cockroachlabs.com/docs/stable/create-changefeed) & [a104309](https://docs.cockroachlabs.com/docs/advisories/a104309)
- [Debezium DDD-3](https://github.com/debezium/debezium-design-documents/blob/main/DDD-3.md) | [FoundationDB Read/Write](https://apple.github.io/foundationdb/read-write-path.html) | [Kafka 4.1 Consumer](https://kafka.apache.org/41/configuration/consumer-configs/) | [etcd v3.6 API](https://etcd.io/docs/v3.6/learning/api/) | [SQLite WAL](https://www.sqlite.org/wal.html) & [Session](https://www.sqlite.org/sessionintro.html)
