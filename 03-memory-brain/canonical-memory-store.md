---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-brain
  role: design-specification
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "db2dc8e5439190280334186a944021277c2d360cd3ef626f7d35a8e4e426bf75"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-150/manifest.yaml"
        - "14-ai-development/work-items/AID-2026-242/evidence.md"
        - "Source branch session-d-memory-brain-2026-11-16 @ b525e1f8fee2471a131e4a38efda99804045e424"
        - "AID-2026-089 / PR #1232 — D-only logical Fence authority"
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: null
      last_verification_note: "§17 rewritten in-place to bind Forget Fence authority solely to AID-2026-089 and 01-system-architecture/forget-fence-and-completion-contract.md; temporary conflict banner removed. Candidate only; no D Owner acceptance, cross-owner acceptance, implementation or production conformance is asserted."
    usage_status: Active
    modification_status: Pending-Reapproval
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
    canonical_scope: "D canonical Memory identity, immutable version, lifecycle and canonical commit/change-feed semantics (Forget Fence authority bound solely to AID-2026-089 and 01-system-architecture/forget-fence-and-completion-contract.md)"
    canonical_scope_id: "memory-brain/canonical-memory-store"
    canonical_scope_keywords:
      - canonical-memory-store
      - memory-version
      - canonical-commit-cursor
      - index-watermark
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    en: "docs/en/03-memory-brain/canonical-memory-store.md"
    zh-CN: "docs/zh-CN/03-memory-brain/canonical-memory-store.md"
---
# Canonical Memory Store

**Status:** Authority and immutability DECIDED; detailed record layouts and transaction implementation CANDIDATE pending engineering validation.  
**Related blockers:** INT-P0-01, INT-P0-02, INT-P0-03, INT-P0-04, INT-P1-02, INT-P1-06; DM-001..DM-013.

## 1. Purpose

Persist the authoritative identities and immutable versions of Memory assets and their typed links. Provide exact historical reads, atomic canonical commits, lifecycle state authority, provenance visibility, and a recoverable change feed. It is not a vector database, event-ingestion system, or mutable “latest facts” table.

## 2. Scope

Owns Memory identity, MemoryVersion, canonical Claim revision references (subject to ADR), Entity/Relation canonical references, Evidence/Provenance links, LifecycleEvent, ConflictSet and canonical Forget records. It does not own Event ingestion, extraction, ranking, Context versions, policy evaluation, physical erasure or external replicas.

## 3. Responsibilities

- Allocate stable opaque IDs and enforce uniqueness.
- Append immutable MemoryVersion snapshots; never overwrite historical content.
- Maintain a CAS-protected current-version pointer and a monotonic commit sequence independently within each tenant/shard partition.
- Validate references, scope compatibility, required evidence/provenance and schema versions.
- Commit canonical data and publication intent atomically or through a recoverable transaction/outbox.
- Support exact version reads and bitemporal “valid at T, known by T2” queries.
- Expose canonical change feed and rebuildable projection checkpoints.

## 4. Non-Responsibilities

No independent truth adjudication, extraction, embedding generation, retrieval ranking, context assembly, Agent reasoning, global authorization policy, backup lifecycle, or physical deletion execution.

## 5. Domain Objects

**MemoryIdentity:** memory_id, owner_scope_ref, applicability_scope_refs, created_at, created_by_actor_ref, schema_family, identity_status. ID is stable and never reused.

**MemoryVersion:** memory_version_id, memory_id, sequence, parent_version_id, commit_sequence, content_digest, immutable_payload_ref/snapshot, claim_refs, entity_refs, relation_refs, evidence_refs, provenance_refs, lifecycle_projection, change_reason, author_actor_ref, recorded_at, schema_version. All fields describe a fixed committed snapshot. lifecycle_projection is a convenience snapshot only; authoritative transition history is LifecycleEvent.

**CanonicalCommit:** operation_id, idempotency_key, request_digest, expected_version_id, resulting_version_id, commit_sequence, outcome, committed_at. It makes retries deterministic.

**LifecycleEvent:** event_id, memory_id, from_state, to_state, actor_ref, scope_refs, reason, policy_decision_ref, related_version_id, occurred_at, sequence. Append-only and the sole authority for lifecycle transitions; current lifecycle state is a projection of this ordered stream.

**OutboxRecord:** event_id, aggregate_ref, aggregate_version, event_kind, payload_ref/digest, created_at, publication_state. A durable publication intent, not a second source of canonical truth.

## 6. Data Model

All records have typed IDs, schema_version, ownership ScopeRef, applicable ScopeRefs, actor/time metadata and content digest where content-bearing. A version snapshot stores canonical object references as typed references, not free-form IDs. Sensitive Evidence content may be stored separately behind stricter authorization; the MemoryVersion stores only authorized ContentRefs and integrity digests.

The semantic model for Claim and Fact is converged by landed `02-domain-model/adr/ADR-001-fact-claim-canonical-model.md` (Option A + I1: `Claim` vs `Fact` separation with stable identity, mutable aggregate `aggregate_revision`, and immutable `ClaimRevision`/`FactRevision` linked to `MemoryVersion`s). Physical DDL, storage table layout, and cross-module wire encoding remain **OPEN** until physical schema ratification; until then, non-frozen interfaces continue using the neutral `PropositionRef`/opaque proposal envelope (`03-memory-brain/proposition-envelope-and-claim-revision-storage-contract.md`, `SR22-01`) with zero premature DDL or wire freeze.

## 7. State Machine

Commit: Draft proposal → Validated → Committed or Rejected/Deferred. Only Committed creates a MemoryVersion and advances current pointer. Retry with same idempotency key and same request digest returns original commit; same key with different digest is IDEMPOTENCY_CONFLICT.

Lifecycle is not a mutable column authority: LifecycleEvent append-only stream is authoritative; current state is deterministic fold/materialized projection. MemoryVersion may snapshot the lifecycle state observed at commit for efficient reads but cannot independently change it.

## 8. Operations

CreateMemoryIdentity; CommitVersion(expected_current_version); ReadCurrent; ReadVersion; ReadAsOf(valid_time, known_by_time); ListChanges(after_sequence, scope_filter); ReadLifecycleHistory; RebuildProjection; ResolveIdempotency; AppendLifecycleEvent.

Commit sequence:
1. Authenticate/resolve ActorRef and ScopeRefs.
2. I authorizes operation/resource; Brain validates scope semantics.
3. Validate schema, expected version, references, content digest and provenance completeness.
4. Verify each referenced object is visible and scope-compatible.
5. Atomically persist immutable version, pointer update, idempotency record and outbox event (or equivalent recoverable commit protocol).
6. Return commit receipt and canonical sequence.
7. Projections/indexes consume outbox asynchronously and publish watermarks.

## 9. Invariants

- A Memory ID is stable across versions and never reused.
- A MemoryVersion is immutable and has at most one parent.
- Current pointer references a committed version of the same Memory.
- Commit sequence is monotonic only within the exact authority, epoch and tenant/shard partition; no cross-partition total order exists.
- A stale expected version never overwrites a newer version.
- Required provenance is committed with the target version or is explicitly marked unavailable.
- No cross-scope reference is accepted without explicit authorized sharing.
- Projection lag never changes canonical truth.
- LifecycleEvent is the unique transition authority (resolves DM-008 candidate).
- Forget does not silently rewrite history; governed erasure makes payload unavailable while retaining only a **non-reconstructive Tombstone field set** (zero plaintext, zero reversible payload, embeddings, or snippets) governed under an explicit **bilateral D/I field-authority mapping per `AID-2026-001`** (`14-ai-development/work-items/AID-2026-001/owner-d-i-forget-authority-matrix.md` §§2, 4):
  - **D-owned canonical Tombstone fields (`DECIDED`, Owner D domain only):** `tombstone_id`, `tenant_id`, `partition_id`, `target_type`, `target_id_or_digest`, `forget_operation_id`, `forget_fence_generation`, `target_set_digest`, `created_at_utc`. Owner D owns canonical Tombstone identity, lifecycle, and `ForgetFence` semantics for these fields.
  - **Cross-domain / Owner I-owned fields carried on Tombstone (`PENDING JOINT D/I RATIFICATION` per `AID-2026-001` §§2, 4 — NOT unilaterally `DECIDED` by Owner D):**
    - `i_permission_epoch`: **Owner I-owned** authorization/revocation epoch anchor consumed opaquely by D (Owner D MUST NOT mint, advance, or redefine `i_permission_epoch`; its cross-domain field/authority binding on canonical Tombstone remains pending bilateral D/I ratification).
    - `tombstone_retention_ttl`: **Joint D/I boundary** (Owner D persists the non-reconstructive retention field; **Owner I** owns retention/legal-hold policy and ceiling derivation; its cross-domain binding and acceptance criteria remain pending bilateral D/I ratification).
  - Separately, to prevent zombie data resurrection on old-backup restore, **`tombstone_retention_ttl_ms > max_backup_retention_ttl_ms + max_offline_witness_sync_lease_ms` and `max_backup_retention_ttl_ms >= dek_rup_grace_ttl_ms` (SSOT-6 4-variable inequality; `01-system-architecture/system-boundaries.md` §14.1, Owner G `FGT_FAM_09` + Owner I governance)** is recorded as a **proposed target invariant (Pending Joint D/I Ratification; non-binding until explicitly ratified by both Owner D and Owner I — not unilaterally `DECIDED` by Owner D; see `14-ai-development/work-items/AID-2026-001/owner-d-i-forget-authority-matrix.md` §4)**, where `max_backup_retention_ttl` is defined by **Owner I**'s authoritative retention policy as the explicit, finite, strictly positive maximum retention ceiling (`max(...)`) across all governed backup/snapshot/archive/legal-hold classes attested by verifiable backup-catalog evidence (`09-security-governance/forget-anti-rollback-recovery-addendum.md`). Independently of that unratified joint inequality, unknown, unbounded, or unattested backup retention ceilings are governed solely by **Owner I**'s fail-closed quarantine policy in `09-security-governance/forget-anti-rollback-recovery-addendum.md` (informative cross-reference only; not a D-issued normative requirement). By contrast, under the proposed D/I joint target above (non-binding until explicitly ratified by both Owner D and Owner I), any restore candidate whose backup age is `>= tombstone_retention_ttl` (or whose tombstones have been purged) is proposed to fail closed and remain quarantined upon bilateral ratification; Owner D retains sole authority over D-owned canonical Tombstone semantics and Owner I retains sole authority over `i_permission_epoch`, retention policy, and backup-catalog evidence.

## 10. Interfaces

E submits candidate objects and a proposed parent/base reference; Store returns canonical Memory ID, MemoryVersion ID, commit sequence, lifecycle decision and outbox event ID. E cannot write Store internals or bypass Lifecycle Manager.

F reads current or exact historical versions, with mandatory scope filters and explicit expansion limits. Store returns canonical records plus projection watermark only where relevant; F must not treat a stale projection as canonical.

G references immutable Memory ID + MemoryVersion ID. G owns ContextVersion and ChangeSet; Store does not track Context lifecycle. If G chooses current-at-read, it must pin the resolved version in its committed Context entry.

H receives opaque typed references only; wire representation belongs to H. I supplies authorization decision/policy version and Forget/Retention obligations. Every call has actor, scope, idempotency and correlation metadata.

## 11. Error Handling

NOT_FOUND_OR_NOT_VISIBLE; STALE_VERSION; IDEMPOTENCY_CONFLICT; INVALID_REFERENCE; SCOPE_MISMATCH; PERMISSION_DENIED; INVALID_SCHEMA; PROVENANCE_INCOMPLETE; CONTENT_DIGEST_MISMATCH; LIFECYCLE_EVENT_ORDER_ERROR; OUTBOX_LAG; HISTORY_UNAVAILABLE_DUE_TO_FORGET; SERIALIZATION_CONFLICT; SNAPSHOT_EXPIRED; EPOCH_FENCED. Errors are structured and disclosure-safe.

For typed CAS contention, 4-level outbox backpressure, keyset pagination, and lazy evidence dereference error codes (`CAS_VERSION_CONFLICT`, `CAS_RETRY_EXHAUSTED`, `BACKPRESSURE_ADVISORY`, `OUTBOX_LAG_THROTTLED`, `OUTBOX_SATURATED`, `INVALID_PAGINATION_MODE`, `EVIDENCE_BUDGET_EXCEEDED`, `EVIDENCE_AUTHZ_DENIED`), see `03-memory-brain/canonical-version-layout-cas-contention-and-asof-pagination-contract.md` (`SR20-02`, `#3469`, `Under-Review` / `Unverified` / `Candidate`).

### 11.1 Structured Concurrency, Read-Snapshot Lease, and Epoch Error Enumeration (SR15-01)

Aligned with `03-memory-brain/commit-cursor-semantics.md` §3.1, canonical read/write paths MUST emit the following structured concurrency and lease errors:

| Error code | Trigger condition | Retry / recovery contract |
|---|---|---|
| `SERIALIZATION_CONFLICT` | Lost CAS, expected aggregate-head mismatch, or SSI rw-antidependency conflict on a causal multi-key canonical write. | Caller MAY retry only under the original idempotency key (`commit_identity` / operation ID) after re-reading fresh state; MUST NOT consume a `CanonicalCommitCursor` or `AggregateRevision`. |
| `SNAPSHOT_EXPIRED` | Read transaction or assembled read snapshot exceeded its lease / `max_read_snapshot_ttl` (`30s`, sub-code `ERR_SNAP_EXPIRED_REACQUIRE`), its history retention window expired, or its cut was invalidated by `ForgetFenceCursor` advancement (sub-code `ERR_SNAP_FENCE_ADVANCE_ABORT`). | Caller MUST obtain a fresh cursor/snapshot handle and retry; silent fallback to latest (`READ COMMITTED`) or unbounded WAL/log pinning is forbidden. |
| `EPOCH_FENCED` | Authority `epoch_or_incarnation`, writer lease, or governing `PermissionEpoch` advanced past the caller's stale epoch (read-snapshot sub-code `ERR_SNAP_PERM_EPOCH_REVOKED`). | Permanently rejected for the fenced lease/epoch; automatic blind retry under the stale epoch is **strictly forbidden** (caller must re-acquire current authority/policy epoch). |

## 12. Consistency

Canonical transaction boundary includes identity/version rows, current pointer, commit receipt, lifecycle event if part of the operation, and outbox intent. If the selected storage cannot atomically commit all, use a durable prepare/commit protocol with recovery markers; do not expose a partially committed version as canonical. Outbox consumers are at-least-once; event IDs and aggregate version make processing idempotent. Indexes and graph projections are rebuildable from canonical records plus retained event/provenance history.

For the 4-step single local ACID transaction boundary and zero external RPC/inference rule covering canonical commits, see `03-memory-brain/canonical-version-layout-cas-contention-and-asof-pagination-contract.md` (`SR20-02`, `#3469`, `Under-Review` / `Unverified` / `Candidate`).

### 12.1 SSI Isolation, SQLite WAL Read-Snapshot TTL, Cold Compaction, and Tombstone Decoupling (SR15-01)

1. **Serializable Snapshot Isolation (SSI) conflict boundary (`I-01`, `I-16`, `I-17`):** Plain Snapshot Isolation permits cross-key Write Skew anomalies. Any canonical transaction performing causal multi-key reads and writes within a partition MUST enforce SSI conflict detection (SIRead/rw-antidependency tracking or equivalent serializable CAS validation on expected aggregate heads) before commit; conflicting transactions MUST abort with `SERIALIZATION_CONFLICT` without consuming a `CanonicalCommitCursor` or `AggregateRevision`.
2. **SQLite WAL read-snapshot anti-pinning TTL (`max_read_snapshot_ttl`):** Long-lived read transactions pin SQLite WAL checkpoints and cause unbounded WAL growth. Aligned with SR15-06 WAL bounds (`64 MiB` soft / `256 MiB` hard) and `03-memory-brain/commit-cursor-semantics.md` §3.1, every read transaction and assembled read snapshot enforces a **No-Renewal Policy** with default lease `default_read_snapshot_lease_ms = 5000 [TO_VALIDATE]` and hard ceiling `max_read_snapshot_ttl = 30s` (`30000 ms`, never exceeded). Exceeding the lease or `30s` ceiling MUST immediately invalidate the snapshot and reject further reads with `SNAPSHOT_EXPIRED` (`ERR_SNAP_EXPIRED_REACQUIRE`) so WAL checkpoints can reclaim below the `64 MiB` soft threshold; silent downgrade to latest state or implicit cursor refresh is forbidden.
3. **Cold compaction watermark and non-zero `CanonicalCommitCursor.sequence` invariant (`I-01`, `I-16`, `I-17`):** Cold compaction MAY fold committed historical records into Snapshot Stripes only strictly below an explicit partition-local `compaction_watermark_seq`. Cold compaction MUST NOT reset, zero, or decrement `CanonicalCommitCursor.sequence` — including across full-history compaction or node restart. All post-compaction commits MUST continue strictly monotonically above the highest previously committed sequence in that partition.
4. **Anti-resurrection Canonical Forget Tombstone decoupling (`I-20`, `#3329`/`#3333`):** Canonical Forget Tombstones MUST remain strictly decoupled from cold-compaction Snapshot Stripes and derived ANN/index soft-delete tombstones. Cold compaction MUST NOT physically purge or drop a protected Canonical Forget Tombstone before its statutory/policy retention window and anti-resurrection barrier conditions are satisfied; replaying compacted Snapshot Stripes together with post-watermark commits MUST guarantee zero resurrection of forgotten targets.
5. **Falsifiable verification gates (normative contract criteria; current implementation conformance remains OPEN):**
   - **Gate-SR15-01-A (WAL read-snapshot anti-pinning):** Inject a long-lived read transaction `> 30s` alongside 10,000 concurrent writes; assert termination at `max_read_snapshot_ttl` with `SNAPSHOT_EXPIRED` and WAL reclamation below the `64 MiB` soft threshold within 2 subsequent checkpoint cycles.
   - **Gate-SR15-01-B (Cursor monotonicity & tombstone survival):** Trigger cold compaction and restart recovery; assert `CanonicalCommitCursor.sequence` remains strictly monotonically increasing (never zeroed/decremented) with 100% survival of protected Canonical Forget Tombstones and zero resurrection on replay.
   - **Gate-SR15-01-C (Metadata & bilingual parity):** CI verifies zero `Non-Canonical` / `Normative vs Informative` metadata contradictions and 100% index coverage across `03-memory-brain/` and `docs/{en,zh-CN}/03-memory-brain/`.

## 13. Security / Scope

Scope filter occurs before materializing query candidates. Evidence ContentRef dereference requires independent authorization. No name-based lookup can return identity without scope and permission checks. Forget fence/suppression must be consulted by reads and projection consumers. Cache and index namespaces include principal/scope/environment and policy/grant revision; stale grants invalidate or bypass cache. Memory text is untrusted data (INT-P0-04).

## 14. Performance Considerations

Candidate only: append-only versions plus compact current projections; periodic snapshots may accelerate historical folds but remain derived. Measure write amplification, snapshot size, CAS contention, outbox lag, historical query cost, scope filtering overhead and rebuild throughput. Bound history pagination and avoid loading Evidence payloads unless explicitly requested.

See `03-memory-brain/canonical-version-layout-cas-contention-and-asof-pagination-contract.md` (`SR20-02`, `#3469`, `Under-Review` / `Unverified` / `Candidate`) for the dual-table layout (`memory_versions_append_only` / `memory_current_projection` `<= 2,048 B`), keyset as-of pagination (`OFFSET` forbidden), and lazy `ContentRef` dereference budget (`<= 16` items / `<= 1 MiB`).

## 15. Observability

Record commit sequence, parent/result version, request digest, actor/scope IDs, correlation/causation, idempotency key hash, transaction duration, CAS conflicts, outbox age, consumer watermark and projection rebuild status. Never log raw forgotten content or protected Evidence.

## 16. Failure Scenarios

- Crash before commit: no visible version; retry may proceed.
- Crash after commit before response: idempotency record returns original receipt.
- Outbox publish failure: durable record is replayed.
- Stale writer: reject and require reread/reconciliation.
- Projection corruption: rebuild from canonical source; do not repair canonical records from projection.
- Missing historical payload after governed Forget: return explicit forgotten/unavailable result, not fabricated content.
- Authorization outage: fail closed for protected reads and writes.

## 17. Dependencies

Domain Model (B) for typed semantics; Lifecycle Manager for transitions; E for proposal contract; F for read/projection semantics; G for pinned MemoryVersion references; H for ActorRef/wire identity; I for authorization, global retention/erasure policy, Global Forget Completion, and anti-rollback Witness governance. Forget Fence authority is bound solely to `AID-2026-089` and `01-system-architecture/forget-fence-and-completion-contract.md`: Owner D is the sole logical issuer of `ForgetOperation` identity/state and `ForgetFence` generation/cursor; Storage-local fence rows are D-derived, rebuildable projections; physical storage execution operates under Owners D and I for transaction, backup, and recovery execution without independent Fence authority (no tenth Owner exists outside Owners A–I).

## 18. Open Questions

- RESOLVED (Candidate ADR-001 / §6 alignment, `#4457`): Semantic `Claim` vs `Fact` separation (Option A + I1: mutable aggregate `aggregate_revision` and immutable `ClaimRevision`/`FactRevision` linked to `MemoryVersion`s) is converged per `02-domain-model/adr/ADR-001-fact-claim-canonical-model.md` and §6 of this document; physical DDL, table layout, and wire encoding remain OPEN pending formal Owner freeze sign-off under `ADR-001`.
- CANDIDATE: stable Claim ID + immutable ClaimRevision; confirm with E/F/G.
- OPEN: transaction/outbox implementation and atomicity guarantees.
- DECIDED: `CanonicalCommitCursor` defines a tenant/shard-partition partial order only; cursors from different partitions are incomparable (see `01-system-architecture/system-boundaries.md` §§15.6–15.8 and `03-memory-brain/commit-cursor-semantics.md` §10).
- DECIDED (Phase 1 D-owned non-reconstructive Tombstone field subset only): `tombstone_id`, `tenant_id`, `partition_id`, `target_type`, `target_id_or_digest`, `forget_operation_id`, `forget_fence_generation`, `target_set_digest`, `created_at_utc` (§9).
- PENDING JOINT D/I RATIFICATION (bilateral D/I Tombstone field-authority mapping & cross-authority anti-resurrection retention invariant per `AID-2026-001`): the cross-domain inclusion/binding of Owner I-owned `i_permission_epoch` and policy-governed `tombstone_retention_ttl` on canonical Tombstone, together with the proposed target invariant `tombstone_retention_ttl_ms > max_backup_retention_ttl_ms + max_offline_witness_sync_lease_ms` and `max_backup_retention_ttl_ms >= dek_rup_grace_ttl_ms` (SSOT-6 4-variable inequality; `01-system-architecture/system-boundaries.md` §14.1, Owner G `FGT_FAM_09` + Owner I governance) (§9), remain **Pending Joint D/I Ratification (non-binding until explicitly ratified by both Owner D and Owner I — not unilaterally `DECIDED`)**; `i_permission_epoch` semantics and jurisdiction-specific legal retention overrides remain governed solely by Owner I policy.
- TO_VALIDATE: storage engines, snapshot cadence, read/write and recovery benchmarks.
- CANDIDATE / UNVERIFIED (`SR20-02`, `#3469`): dual-table canonical version layout, CAS contention backoff/coalescing, 4-level outbox backpressure, keyset as-of pagination, and lazy `ContentRef` dereference are specified in `03-memory-brain/canonical-version-layout-cas-contention-and-asof-pagination-contract.md` (`Under-Review` / `Unverified` / `Candidate`, pending Owner D and runtime conformance).


## Phase 3 remediation — normative cursor boundary (2026-11-16)

This section supersedes any earlier untyped use of “sequence”, “watermark” or “generation”. The following are distinct types and MUST NOT be compared, added, substituted or serialized as one generic integer:

| Type | Authority / scope | Meaning and ordering |
|---|---|---|
| `CanonicalCommitCursor` | D Canonical Store; one tenant/shard partition | (authority_identity, epoch_or_incarnation, tenant_id, shard_id, sequence); orders committed transactions only within that partition; cross-partition incomparable. |
| `AggregateRevision` | D; one aggregate identity (Memory, Entity, Relation, etc.) | Monotonic revision number within that aggregate. It is not globally comparable and does not imply a commit-stream position. A committed revision also carries its `CanonicalCommitCursor`. |
| `LifecycleEventCursor` | D; one Memory lifecycle stream | Tuple `(memory_id, lifecycle_event_sequence, event_id)`; sequence is contiguous within that Memory's append-only lifecycle stream. Each event also records its enclosing `CanonicalCommitCursor`. |
| `IndexWatermark` | F; one index/channel/partition | Tuple `(index_id, partition_id, applied_through: CanonicalCommitCursor, coverage/schema metadata)`. It means the partition has accounted for every canonical commit through the stated prefix; it is not a D commit cursor and never proves Forget completion. |
| `ForgetFenceCursor` | D canonical Forget authority; operation + affected target set | Tuple `(fence_scope_key, forget_operation_id, fence_generation, target_set_digest)`; generation is monotonically allocated by D. It establishes a suppression epoch, not a commit position or index watermark. |

A ContextVersion remains G-owned and is not any of the above. BMCP delivery/request identifiers remain H-owned. I's permission/revocation epoch remains I-owned. No D contract defines their wire encoding.

### Canonical transaction visibility and replay

A successful canonical transaction atomically makes visible its canonical object/revision writes, aggregate-head CAS updates, any LifecycleEvent append, a durable CanonicalCommit record, and recoverable outbox intent. The transaction receives exactly one `CanonicalCommitCursor` ordered only within its tenant/shard partition at commit serialization. Aborted/rejected transactions receive no cursor; therefore the committed canonical stream has no holes caused by rolled-back sequence allocation. Readers at an `as_of` cursor observe the whole transaction or none of it. A cursor is visible only after durable commit.

Consumers resume strictly after the last durably applied cursor. Re-delivery is allowed and must be idempotent by stable event/operation ID. A consumer may not advance its contiguous applied prefix past a missing commit, failed transaction application, or unknown schema. Out-of-order work may be staged, but the watermark remains at the last contiguous prefix until the gap is repaired. If retained history no longer covers a requested cursor, the consumer must bootstrap from a consistent snapshot carrying its base cursor and then resume; it must not silently jump to “latest”. Outbox publication may lag or retry, but it cannot change canonical commit order or authority. A projection watermark reports applied coverage only; it never changes canonical truth.

### Lifecycle event cursor

LifecycleEvent sequence is local to a Memory lifecycle stream, allocated only when the event and enclosing canonical transaction commit. Gaps in a consumer's observed sequence mean missing/unapplied lifecycle events and require replay/reconciliation. The event's commit cursor provides cross-aggregate transaction ordering; its lifecycle cursor provides per-Memory lifecycle order. Neither substitutes for the other.


## Phase 3 remediation — canonical commit contract

### Commit cursor decision

**DECIDED (D domain contract):** `CanonicalCommitCursor` is partition-scoped within one tenant/shard partition, not globally ordered within the authority and not a per-aggregate revision. The per-aggregate revision remains a separate `AggregateRevision`. The canonical transaction record is the join point: it records the commit cursor and the exact aggregate revision(s) created by that transaction. A transaction may advance multiple aggregate heads while receiving one commit cursor.

The cursor is allocated in the serialized commit path only after all validation/CAS checks succeed and the transaction is durably committed. The commit record, immutable writes, head changes, LifecycleEvent appends and outbox intent become visible atomically. A rejected CAS or aborted transaction consumes no cursor. Readers never observe a partially committed transaction.

### Gap, replay and outbox

The canonical committed stream is contiguous by definition. A consumer-observed gap is an operational gap (missing publication, failed application or unavailable history), not permission to skip. Consumers persist the last contiguous applied cursor, replay after it with idempotent event IDs, and repair a gap before advancing. If history has expired, a consistent snapshot plus its base cursor is required. Outbox delivery can be delayed, duplicated or retried; it cannot renumber commits. IndexWatermark is F-owned and reports the contiguous canonical prefix applied by one index partition. It is not the outbox's private offset and not a ForgetFenceCursor.

### Transaction visibility tests

1. Commit of a MemoryVersion + aggregate head + LifecycleEvent + outbox intent yields one cursor and all become visible together.
2. CAS failure yields no new revision, event, outbox intent or commit cursor.
3. A crash after durable commit but before outbox publish is recovered by replaying the same committed event IDs and cursor.
4. Duplicate/out-of-order delivery does not duplicate effects or advance a contiguous watermark across a missing commit.
5. A snapshot at cursor N plus replay after N yields the same canonical state as a full replay.
6. Two aggregates committed in one transaction share the transaction cursor but retain independent aggregate revisions.

### Interfaces

- E publishes/consumes its own durable ingress and compile cursors; E receives CanonicalCommitCursor only as D's commit result and registers derived dependencies before visibility.
- F consumes CanonicalCommitCursor and publishes its own per-index IndexWatermark; it revalidates canonical state and ForgetFence before exposure.
- G consumes D lifecycle/change signals and exact MemoryVersion refs; G's ContextVersion is independent.
- H transports opaque typed refs and acknowledgements; D defines no wire encoding.
- I supplies authorization/revocation policy; D defines no policy epoch or global completion rule.


## Architecture convergence addendum — Single-UoW, admission and canonical visibility (2026-12-05)

**Contract status:** normative requirements proposed by this addendum; cross-owner acceptance and implementation conformance remain OPEN. This addendum does not change this document's Candidate authority status or assert production conformance. It supersedes earlier candidate wording that conflicts with the D/I authority split below.

### Single-UoW boundary

The only permitted canonical write unit is one logical operation's **Single Unit of Work (Single-UoW)**. Its indivisible outcome comprises: (a) durable ProducerWork registration and its barrier-count increment, where the operation can produce compile output; (b) binding of the exact request, payload digest, actor and Scope set to the operation; (c) commit-time validation of the current D-issued ForgetFence/Cursor state and the independently I-issued PermissionEpoch; (d) all canonical object/revision writes and aggregate-head compare-and-set changes; (e) any lifecycle transition included in the operation; (f) one canonical commit receipt/cursor; and (g) durable, recoverable outbox intent for the exact committed result. A participant may be absent only when the operation's declared semantics make it inapplicable; omission must be explicit.

The logical participants are the producer/admission authority (including ProducerWork registration and barrier accounting), D as the sole logical ForgetFence/Cursor issuer and canonical commit authority, I as the independent authorization/PermissionEpoch issuer, the canonical Memory Store, and the Storage transaction/recovery coordinator that provides the physical atomicity boundary. Outbox delivery and downstream projections are consumers, not additional canonical commit authorities. Storage MUST NOT mint or advance D or I authority.

### Mandatory read–check–write order

1. Resolve the actor, exact operation identity, payload/request digest and authorized Scope set. Reject an absent or ambiguous binding.
2. Register ProducerWork and increment the applicable publication-barrier count durably **before any corresponding compile-outbox record can become visible**. Registration is idempotent for the same operation identity and cannot be inferred after publication.
3. Read the current D-issued ForgetFence/Cursor anchor and the current I-issued PermissionEpoch independently. They are distinct authority domains and MUST NOT be collapsed into a Storage-local sequence.
4. Enter the Single-UoW serialization boundary. Revalidate both D and I values against their current authoritative state, and recheck actor, Scope, target set, request digest, expected aggregate heads and all domain invariants. A prior or cached proof is insufficient unless bound to this exact operation and still current at the linearization point.
5. Only after every check succeeds, write the canonical revisions and head changes, required lifecycle records, ProducerWork/barrier state, commit receipt and durable outbox intent as one atomic or proven recoverable commit.
6. Make canonical visibility and outbox intent visible only after durable commit. The commit receipt identifies that committed operation; it does not claim downstream application.

A D or I authority change racing with admission MUST serialize before the operation or cause it to fail/retry. A system unable to establish that ordering MUST fail closed. A multi-step prepare/commit protocol is acceptable only if durable recovery prevents partial canonical visibility and is demonstrably equivalent to the Single-UoW boundary; unproven independent writes are not equivalent.

### Failure, rollback and event acceptance

Before commit, any validation, authorization, stale-anchor, CAS, persistence or recovery failure MUST leave no canonical revision/head change, accepted canonical commit cursor, visible compile-outbox event or partially accepted canonical event. ProducerWork/barrier accounting MUST either roll back with the UoW or be durably resolved as rejected/aborted so no barrier leak or phantom in-flight producer remains. A rolled-back operation consumes no canonical commit cursor. After durable commit, a lost response is resolved by the same idempotency identity and digest; it MUST NOT create a second commit.

An event is accepted as a canonical committed event only when its immutable payload identity/digest and operation identity are bound to the successful Single-UoW receipt and durable outbox intent. Outbox delivery may be delayed, duplicated or retried; stable event identity makes replay idempotent. Delivery, acknowledgement, projection application or an index watermark does not itself create or amend canonical truth, prove Forget completion, or substitute for the commit receipt.

### D/I admission and canonical visibility — normative requirements and decision tests

- **#1130 — ProducerWork before compile-outbox visibility.** MUST register ProducerWork and increment the applicable barrier count before the matching compile-outbox event is visible. **PASS:** every visible event has a prior-in-the-same-UoW durable registration and matching barrier accounting; rejection/abort leaves no phantom count. **FAIL:** an event is observable without registration, or the barrier passes while its producer remains unaccounted. Consequence: the event is not eligible for canonical publication; reject the operation.
- **#1132 — no publish_prepared bypass.** A prepared object MUST NOT become visible through any publication entry point unless the exact operation carries current D and I proofs and passes the Single-UoW commit gate. **PASS:** every successful publication is traceable to the same operation-bound proof set and durable commit receipt. **FAIL:** direct or alternate publication exposes prepared content without that proof and gate. Consequence: deny publication; preparation is not authorization.
- **#1133 — no write_revision bypass.** A canonical revision MUST NOT be written outside the authorized Single-UoW commit boundary. **PASS:** every new revision is atomically associated with the exact authorized operation, current D/I proof set, aggregate-head transition and commit receipt. **FAIL:** a direct revision write persists or becomes visible without commit authorization. Consequence: the write is non-canonical and MUST NOT be exposed as a committed MemoryVersion.
- **#1139 — no Scope-filtered content under canonical identity.** A read MUST NOT return a Scope-filtered subset, redacted projection or incomplete payload while labeling it as the canonical MemoryVersion identity/content. **PASS:** canonical identity resolves only to the complete immutable version under caller authorization, or the read is denied/not-visible; any filtered projection has a distinct non-canonical view identity and disclosure contract. **FAIL:** filtered content is returned under the canonical MemoryVersion identity or digest. Consequence: reject the response; do not cache, index, cite or publish it as canonical.

These tests are normative contract criteria, not claims that source code or current deployments pass them. D owns logical Fence/Cursor and canonical Memory identity/commit semantics; I owns authorization and PermissionEpoch; Physical storage execution provides physical transaction, durability and recovery evidence under the applicable Owner D and Owner I contracts; it has no independent domain authority. Cross-owner acceptance remains OPEN.

### Restore dependency

Restore activation and post-restore read/publication gating are governed by the SC-13 Restore Forget Authority Alignment contract in the Storage/Consistency specification. A locally consistent fence projection is not an independent authority source. This document grants no permission to bypass that gate through canonical reads, retrieval, compile publication or Context assembly.

## Partition-scoped commit position and MemoryVersion

CanonicalCommitCursor is partition-scoped, not globally ordered within a Brain authority. Its identity is (authority_identity, epoch_or_incarnation, tenant_id, shard_id, sequence); only sequence values sharing all preceding identity components are ordered. Cross-partition, cross-authority or cross-epoch comparisons are rejected. MemoryVersion remains an immutable content version for one Memory and is not a commit position; each committed MemoryVersion records the exact partition-scoped cursor of its committing transaction.

A multi-partition read MUST use the common snapshot identity and cut proof defined by System Boundaries §15.6–§15.7. A scalar cursor, independently sampled cursor list, or maximum sequence is not a valid cross-partition snapshot. The atomic transaction envelope binds one immutable commit identity to every participant cursor. Replay by that identity is idempotent and returns the original cursor set. Recovery preserves Committed, Aborted/Failed and Unknown as distinct outcomes. Missing participant cursors or invalid/expired max_snapshot_assembly_wait MUST fail closed.
