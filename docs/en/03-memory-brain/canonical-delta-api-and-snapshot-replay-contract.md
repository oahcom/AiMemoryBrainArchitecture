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

- Version: 1.0.0-draft
- Status: **Draft / Candidate** (proposed normative architecture contract; not final SSOT until merged and accepted by Owners D, F, and E)
- Source: [Normative source specification](../../../03-memory-brain/canonical-delta-api-and-snapshot-replay-contract.md)
- Source revision: d7734af0bd9f714f15ccbe2e6703bd6f6380dc20
- Tracking issue: `#3411` (`SR17-02`)
- Stage 1 zero-collision boundary: introduces this standalone contract and its EN/ZH-CN mirrors only; Stage 2 minimal cross-reference pointer updates to `03-memory-brain/commit-cursor-semantics.md` (L54, L65–72, L83–95) and `05-memory-runtime/retrieval-engine.md` (§11, L125–132, L166) are deferred to a follow-up PR after in-flight PRs merge. Orthogonal to `SR15-01` (`#3335`, read-only consumption of `min_retained_cursor`) and `CM14-05` (`#3394`). Zero modifications to `crates/**`, `14-ai-development/work-items/INDEX.md`, or CI workflows.

## 1. Purpose, Invariants, and Ownership

This specification closes the `OPEN: canonical delta API, watermark granularity` contract gap between Memory Brain (Owner D), Derived Indexing (Owner E), and Memory Runtime (Owner F) by defining: (a) a bounded, integrity-checked `CanonicalDeltaRead` API preserving the exact five-tuple `CanonicalCommitCursor`; (b) a four-phase `SnapshotBootstrapHandshake` with bounded GC-protection leases; and (c) a six-tuple `IndexWatermark` with a deterministic lag and gap-healing state machine.

- **Invariants enforced:**
  - `I-16`: State-changing retries and snapshot-to-delta replay MUST be idempotent, enforcing strict exclusive replay (`sequence > base_cursor.sequence`) and `commit_digest` verification.
  - `I-20`: Forgetting and retention governance MUST cover all derived records and secondary representations; `reset to latest` log-skipping is permanently prohibited, and read-through overlays and snapshot rebuilds MUST apply `DELETE`, `TOMBSTONE`, and `POLICY_REVOKE` masking to prevent resurrection.
  - `I-22`: Performance, read-through quota, and gap-healing latency thresholds MUST be validated through reproducible measurement on declared hardware and workloads.
  - `I-23` / `I-24`: Root, EN, and ZH-CN specifications MUST maintain semantic parity, stable-identifier parity, matching decision status, and traceable source blob revisions; no `I-25` is introduced.
- **Ownership boundary:** Owner D is the sole canonical authority for `CanonicalCommitCursor`, `CanonicalDeltaRead`, and snapshot pin leases; Owner F owns `IndexWatermark`, lag/gap-healing transitions, and retrieval read-through degradation policy; Owner E consumes `CanonicalDeltaRead` and `SnapshotBootstrapHandshake` for derived index projection without redefining canonical order.

## 2. CanonicalCommitCursor Preservation and CanonicalDeltaRead API

### 2.1 Five-Tuple Cursor Preservation and Integrity Digest

`CanonicalCommitCursor` MUST preserve the exact five-tuple defined in `03-memory-brain/commit-cursor-semantics.md:65`:

```text
CanonicalCommitCursor = (
  authority_identity,
  epoch_or_incarnation,
  tenant_id,
  shard_id,
  sequence
)
```

Implementations MUST NOT alter the arity of `CanonicalCommitCursor` and MUST NOT perform scalar comparison or synthetic ordering across cursors whose `(authority_identity, epoch_or_incarnation, tenant_id, shard_id)` prefix differs. Integrity verification is carried separately via `commit_digest: bytes32` on each `CanonicalCommitRecord` and response header.

### 2.2 `CanonicalDeltaReadRequest` and `CanonicalDeltaReadResponse`

| Field | Direction | Type / Bounds | Normative Semantics |
|---|---|---|---|
| `after_cursor` | Request | `CanonicalCommitCursor` | Strict exclusive lower bound; server MUST return only commits with `sequence > after_cursor.sequence` within the exact matching partition prefix. |
| `up_to_sequence` | Request | `Optional<u64>` | Optional inclusive upper bound; if present and `< after_cursor.sequence`, server MUST reject as invalid range. |
| `max_commits` | Request | `u32` (default `512`, hard cap `2048`) | Upper bound on returned commit records per call; requests exceeding `2048` MUST be clamped or rejected fail-closed. |
| `max_bytes` | Request | `u64` (default `4 MiB`, hard cap `16 MiB`) | Soft/hard payload byte budget. If the first eligible commit at `after_cursor.sequence + 1` alone exceeds `max_bytes`, the server MUST still return that single commit and set response flag `SINGLE_COMMIT_EXCEEDS_MAX_BYTES` to guarantee forward progress without head-of-line deadlock. |
| `caller_role` | Request | `INDEX_CONSUMER \| RETRIEVAL_READ_THROUGH \| GAP_HEALER` | Governs priority queuing, quota accounting, and telemetry attribution; MUST NOT weaken partition or digest checks. |
| `deadline_ms` | Request | `u32` (finite, `> 0`) | Explicit finite request budget in milliseconds; zero or non-finite values MUST be rejected before read execution. |
| `records[]` | Response | `List<CanonicalCommitRecord>` | Strictly ascending by `sequence`; each record MUST carry its five-tuple `cursor`, `commit_digest: bytes32`, mutation payload, and `DELETE`/`TOMBSTONE`/`POLICY_REVOKE` markers. |
| `next_cursor` | Response | `CanonicalCommitCursor` | Cursor of the last record in `records[]` (or `after_cursor` if empty). |
| `min_retained_cursor` | Response | `CanonicalCommitCursor` | Read-only retention floor sourced from `SR15-01` compaction metadata. |
| `has_more` / `flags` | Response | `bool` / `Set<Flag>` | Indicates remaining commits beyond `next_cursor`; includes `SINGLE_COMMIT_EXCEEDS_MAX_BYTES` when the oversized-commit exemption fires. |

### 2.3 Strongly Typed Error Contract

Every failure from `CanonicalDeltaRead` MUST return one of the following typed errors (silent truncation or implicit cursor reset is forbidden):

| Error Code | Trigger Condition | Mandatory Consumer Action |
|---|---|---|
| `HISTORY_COMPACTED` | `after_cursor.sequence + 1 < min_retained_cursor.sequence` (compaction reclaimed required history). Response MUST include `min_retained_cursor`. | MUST transition to `BOOTSTRAPPING` and execute `SnapshotBootstrapHandshake`. `reset to latest` MUST NOT be executed. |
| `GAP_DETECTED` | Consumer or server detects missing committed sequence `[expected, observed - 1]` within the same partition. | MUST enter `GAP_HEALING` and request exact-range backfill via `GAP_HEALER`. |
| `EPOCH_MISMATCH` | `after_cursor.epoch_or_incarnation` does not match the active partition authority epoch. | MUST halt incremental replay, re-anchor authority metadata, and re-bootstrap if continuity cannot be proven. |
| `CURSOR_DIGEST_MISMATCH` | Supplied expected `commit_digest` disagrees with the canonical record digest at the matching cursor. | MUST fail closed, quarantine the divergent consumer state, and emit an integrity alert. |
| `PARTITION_MISMATCH` | Request attempts cross-tenant, cross-shard, or cross-authority comparison or range read. | MUST reject immediately without exposing foreign partition cursors or counts. |
| `FUTURE_CURSOR` | `after_cursor.sequence` exceeds the partition's durably committed head sequence. | MUST fail closed; consumer MUST NOT fabricate commits or advance watermark. |

## 3. Four-Phase `SnapshotBootstrapHandshake` Protocol

When a consumer initializes a new index partition, encounters `HISTORY_COMPACTED`, or exhausts gap-healing retries, it MUST execute the four-phase `SnapshotBootstrapHandshake` in strict order:

1. **`BeginSnapshotBootstrap`**: Owner D atomically freezes a consistent point-in-time snapshot within the target partition and returns `(snapshot_id, base_cursor, coverage_version, snapshot_pin_expires_at)`. `base_cursor` is a valid five-tuple `CanonicalCommitCursor`, `coverage_version` is strictly monotonic per `(index_id, partition_id)`, and `snapshot_pin_expires_at` is derived from a finite `snapshot_pin_ttl_ms` lease (modeled on CockroachDB `gc_protect_expires_after`) that protects snapshot history from cold compaction without allowing a stalled consumer to block GC indefinitely.
2. **`ReadSnapshotChunk`**: The consumer streams snapshot chunks in deterministic key order, verifying each chunk's cryptographic digest and retaining active `TOMBSTONE`/`POLICY_REVOKE` suppression markers. If `snapshot_pin_expires_at` elapses before completion, the server MUST return `SNAPSHOT_PIN_EXPIRED` and immediately release the GC-protection lease.
3. **`CommitSnapshotBaseline`**: After verifying the manifest digest across all chunks, the consumer atomically publishes the new `coverage_version`, sets `IndexWatermark.applied_through = base_cursor`, and explicitly releases the snapshot pin lease. Partial snapshot state MUST NOT become query-visible prior to atomic commit.
4. **`ExclusiveDeltaReplay`**: The consumer resumes `CanonicalDeltaRead` using `after_cursor = base_cursor`, strictly replaying commits with `sequence > base_cursor.sequence` (never `>=`). Any `reset to latest` shortcut MUST NOT be permitted in any phase of the handshake.

## 4. Six-Tuple `IndexWatermark` and Lag / Gap-Healing State Machine

### 4.1 Six-Tuple Structure

Owner F MUST maintain `IndexWatermark` per `(index_id, partition_id)` as a six-tuple:

```text
IndexWatermark = (
  index_id,
  partition_id,
  applied_through: CanonicalCommitCursor,
  coverage_version: u64,
  schema_version: u32,
  gap_state: HEALTHY | LAGGING | GAP_HEALING | BOOTSTRAPPING | DEGRADED_STALE
)
```

`IndexWatermark` is a single-partition freshness and contiguous-prefix signal only; it MUST NOT be compared across partitions or treated as proof of Forget completion.

### 4.2 State Transitions and HoL Gap-Healing Rules

- **`HEALTHY`**: `applied_through` is contiguous and within the configured freshness lag threshold.
- **`LAGGING`**: `applied_through` is contiguous but behind the partition commit head; normal `INDEX_CONSUMER` delta catch-up proceeds within bounded `max_commits` / `max_bytes`.
- **`GAP_HEALING`**: Entered immediately upon observing out-of-order commit `k + 1` while `k` is missing. The consumer MUST pin `applied_through` at `k - 1`, stage `k + 1..` inside a bounded reorder buffer, and issue exact-range `GAP_HEALER` reads for the missing interval. If the missing interval is healed within the configured retry and buffer window, the consumer folds buffered commits in strict sequence order and advances `applied_through`. If backfill fails, times out, hits `HISTORY_COMPACTED`, or exceeds the reorder buffer bound, the consumer MUST escalate to `BOOTSTRAPPING` and MUST NOT skip the gap or bypass tombstones.
- **`BOOTSTRAPPING`**: Executing `SnapshotBootstrapHandshake`; incremental watermark advancement is paused until `CommitSnapshotBaseline` succeeds.
- **`DEGRADED_STALE`**: Lag or healing has exceeded the retrieval freshness SLO; state is explicitly propagated to retrieval callers.

### 4.3 Retrieval Read-Through Overlay and Honest Degradation Policy

- **`STRICT_CONSISTENT` mode**: When `applied_through` lags the required read cursor, Runtime MAY perform a bounded canonical delta read-through (`caller_role = RETRIEVAL_READ_THROUGH`) within `max_commits`, `max_bytes`, and `deadline_ms`. The read-through overlay MUST apply `DELETE`, `TOMBSTONE`, and `POLICY_REVOKE` records to mask stale index hits before candidate emission (`I-20`). If the read-through budget or deadline is exceeded, Runtime MUST fail closed with `INDEX_STALE_RETRYABLE`.
- **`BOUNDED_STALE_ALLOWED` mode**: Runtime MAY return candidates from a lagging index only if it explicitly populates `freshness_status = DEGRADED_STALE`, `served_cursor = applied_through`, and `lag_commits`. A lagging or healing index MUST NEVER masquerade as `FRESH`.

## 5. Falsifiable Stress and Chaos Acceptance Gates (`GATE-SR-DELTA-01`..`06`)

All six gates below are **`SPECIFIED / NOT RUN`** in this Stage 1 pure-architecture contract; no implementation or benchmark pass is claimed.

| Gate ID | Verification Scenario | Falsifiable Pass Criterion |
|---|---|---|
| `GATE-SR-DELTA-01` | Bounded throttling & oversized-commit anti-deadlock: inject 100,000 backlogged commits including a 6 MiB single commit under 64 concurrent consumers (`max_bytes = 4 MiB`, `max_commits = 512`). | 100% of normal batches enforce both `max_commits` and `max_bytes` ceilings; the 6 MiB commit is delivered via `SINGLE_COMMIT_EXCEEDS_MAX_BYTES` with zero HoL deadlock and zero OOM. |
| `GATE-SR-DELTA-02` | Snapshot-to-delta switchover zero-loss / zero-resurrection: execute `SnapshotBootstrapHandshake` under 2,000 TPS concurrent `UPSERT` and `DELETE`/`TOMBSTONE` mutations. | Exclusive replay starts strictly at `base_cursor.sequence + 1`; converged index is bit-exact with canonical state with zero lost events, zero time-travel overwrites, and zero tombstone resurrection (`I-16`, `I-20`). |
| `GATE-SR-DELTA-03` | Cold-compaction truncation & `reset to latest` prohibition: advance `min_retained_cursor` past consumer cursor; separately stall a snapshot consumer past `snapshot_pin_expires_at`. | 100% of truncated delta reads return `HISTORY_COMPACTED` with `min_retained_cursor`; 100% of `reset to latest` attempts are rejected; expired snapshot consumers receive `SNAPSHOT_PIN_EXPIRED` and GC resumes immediately. |
| `GATE-SR-DELTA-04` | Epoch transition, cross-partition, & digest tampering interception: inject `epoch_or_incarnation` bumps, cross-`tenant_id`/`shard_id` cursors, future sequences, and mutated `commit_digest`. | 100% of injected faults fail closed with `EPOCH_MISMATCH`, `PARTITION_MISMATCH`, `FUTURE_CURSOR`, or `CURSOR_DIGEST_MISMATCH` respectively. |
| `GATE-SR-DELTA-05` | Gap HoL self-healing & bounded escalation: drop commit `k` while delivering `k+1..k+50`; test both in-window backfill recovery and out-of-window exhaustion. | `applied_through` stays pinned at `k - 1` throughout; in-window backfill heals contiguously; out-of-window exhaustion escalates to `BOOTSTRAPPING` with zero gap-skipping. |
| `GATE-SR-DELTA-06` | Read-through masking, honest degradation, & bilingual parity: verify `TOMBSTONE`/`POLICY_REVOKE` overlay masking, `STRICT_CONSISTENT` fail-closed `INDEX_STALE_RETRYABLE`, `BOUNDED_STALE_ALLOWED` explicit `DEGRADED_STALE`, and EN/ZH-CN parity. | 100% tombstone/revoke masking, 0% silent `FRESH` masquerade, 100% fail-closed on strict budget exhaustion, and 100% `docs/{en,zh-CN}/` structural and semantic parity (`I-20`, `I-23`, `I-24`). |

## 6. Authoritative Primary References

- [PostgreSQL Streaming Replication Protocol (`SNAPSHOT 'export'`)](https://www.postgresql.org/docs/current/protocol-replication.html) and [System Administration Functions](https://www.postgresql.org/docs/current/functions-admin.html)
- [CockroachDB `CREATE CHANGEFEED`](https://docs.cockroachlabs.com/docs/stable/create-changefeed) and [Technical Advisory a104309](https://docs.cockroachlabs.com/docs/advisories/a104309)
- [Debezium DDD-3 — Incremental Snapshots (DBLog)](https://github.com/debezium/debezium-design-documents/blob/main/DDD-3.md)
- [FoundationDB Read/Write Path & MVCC Window](https://apple.github.io/foundationdb/read-write-path.html)
- [Apache Kafka Consumer Configurations 4.1](https://kafka.apache.org/41/configuration/consumer-configs/)
- [etcd v3.6 Watch & Compaction API](https://etcd.io/docs/v3.6/learning/api/)
- [SQLite WAL Mode](https://www.sqlite.org/wal.html) and [SQLite Session Extension](https://www.sqlite.org/sessionintro.html)
