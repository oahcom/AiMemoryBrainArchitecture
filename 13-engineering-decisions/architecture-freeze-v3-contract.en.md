---
document_metadata:
  domain: architecture
  role: decision-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "oahcom"
      decision_date: "2026-12-04"
      approved_version:
        scheme: content-hash
        value: "4b2702045a3e203361dcfc8899d5ad39561c1cd8a1ff24172f02359e9915d2fc"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "09-security-governance/approval-records/APR-2026-0008.yaml"
      revocation: null
    evidence_verification:
      verification_status: "Verified"
      last_verified_date: "2026-12-09"
    usage_status: Active
    modification_status: Pending-Reapproval
  authority:
    canonical_status: Canonical
    normative_status: Normative
    canonical_conflict_status: None
    canonical_scope_id: "architecture/architecture-freeze-v3-contract"
    canonical_scope: "Architecture freeze v3 bilingual contract (Normative SSOT)"
    canonical_scope_keywords:
      - "architecture-freeze"
      - "v3-contract"
      - "bilingual-ssot"
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Sources and Status

## Source Documents and Evidence Boundary
The source decision record is:

- `D:\code\opencode-supervisor\research_reports\ARCH_FREEZE_2180_2186_V3.md` — 169 lines, read-only and not ingested into the repository.
- Supporting records: `OWNER_RULING_20261201.md` and `FREEZE_ARCH_REVIEW_20261202.md` (the latter is marked `LIFTED`).

The source files above are external read-only materials and are not distributed with the repository. This document is the sole verifiable carrier of the frozen decisions within the repository. It records the approved requirements and their applicability; it does not claim that implementation or verification has been completed.

## Approval and Freeze Status
- Historical Owner approval time: `2026-12-02 18:10` (Owner comment `7342121372` on issue #2180).
- Historical version-specific approval record: `APR-2026-0008` (for this English normative SSOT `.en.md`; paired Chinese informative mirror record is `APR-2026-0007`), approved by `oahcom` at `2026-12-04 14:00 +08:00`; its external anchor is issue #2686 comment `7402952042`.
- Current document version status: `Under-Review` / `Not-Applicable-To-Current-Version` / `Pending-Reapproval` (verified on `2026-12-09` under Issue #3116 SSOT convergence, incorporating PR #2746 Known Debt content, PR #2832 Appendix D reconciliation and BR-06 provenance verdict, and the #3116 bilingual governance alignment; awaiting Owner re-approval to supersede historical record `APR-2026-0008`).
- Architecture review freeze order: `LIFTED`.
- Approved scope: the complete V3 decision set, including OD-01–OD-04 and the per-issue decisions #2180–#2186.
- Baseline recorded by the source: `origin/main @ 5df3a0daba`.
- Latest tracked baseline recorded by the source, including #2206: `origin/main @ 44b05c15dc`.

The V3 decision set incorporates the negotiation chain, red-team findings BR-01–BR-07 and NT-01–NT-10, and acceptance gates RT-01–RT-20. Historical Owner approval (`APR-2026-0008`) authorized execution against the frozen V3 baseline; the current revision (including PR #2746's Known Debt registration, PR #2832's Appendix D reconciliation, and Issue #3116's SSOT convergence) is `Under-Review` / `Not-Applicable-To-Current-Version` / `Pending-Reapproval` awaiting Owner re-approval. Neither historical approval nor pending re-approval waives evidence requirements or red-team acceptance gates, and does not mean that any acceptance gate has passed. Every acceptance gate must still be verified item by item against actual implementation and test evidence.

# §1 Scope, Authority and Applicability

## 1.1 Scope
This document records the V3 architecture decisions for the `oahcom/AiMemoryBrainArchitecture` repository. Its scope covers:

- The workspace architecture and dependency boundaries across all 14 crates, together with `benchmarks/brain-bench`.
- The single-SQLite-file transaction and write-coordination model.
- The authority boundary for Forget, canonical data, index invalidation, and verified reads.
- The T1/T2 Forget lifecycle and the associated erasure guarantees.
- Projection stages, ThinkingView, prompt-region semantics, and provider wire adaptation.
- The calibration obligations, temporal semantics, revision model, and CAS/Lease commit requirements.
- BMCP caller authentication, tool-catalog consistency, and trust/taint propagation.
- The RT-01–RT-20 red-team acceptance gates.

## 1.2 Authority
The V3 decisions were historically approved by the Owner (`APR-2026-0008`) and remain normative within their stated scope. The current document body—including the #2746 Known Debt registration, the #2832 Appendix D reconciliation, and the #3116 SSOT governance convergence—is `Under-Review` (`Not-Applicable-To-Current-Version`, `Pending-Reapproval`) as verified on `2026-12-09` and awaits Owner re-approval. Where an implementation, document, test, or existing interface conflicts with these frozen V3 decisions, this contract governs unless Architecture Governance or the Owner explicitly approves a subsequent change.

This document is `Canonical` and `Normative` as the in-repository SSOT for the V3 architecture freeze contract. It carries the approved decisions into the repository; it does not replace the external read-only source record or claim to be the canonical source of every implementation detail.

## 1.3 Applicability and Verification Status
The decisions apply to the current approved V3 architecture and its implementation work. Approval and execution authorization must not be confused with implementation completion or evidence verification.

In particular:

- A frozen requirement is not considered implemented merely because it is documented.
- A red-team gate is not considered passed without its required test evidence.
- Numeric parameters marked `[pending empirical calibration]` must be determined through the designated calibration work; they must not be replaced with invented constants.
- Phase 2 capabilities must not be treated as Phase 1 permissions.
- Security and authority invariants must not be weakened to improve recall, cache hit rate, latency, or other performance metrics.

# §2 Owner Sign-Off Decisions (OD-01–OD-04)

## OD-01 — Single Physical SQLite File and Unified Write Transaction
**Decision: Approved.**

Phase 1 uses one physical `brain.sqlite` file for canonical data, D Fence state, accepted events, `compile_outbox`, and the admission ledger. These records must participate in one `SqliteUnitOfWork` so that the relevant authority and canonical mutations share a single transaction boundary.

A multi-file SQLite design is rejected for Phase 1. SQLite WAL does not provide the required cross-file atomic commit guarantees for this architecture.

The normal dependency from `memory-event-store-sqlite` to `memory-storage-sqlite` is permitted solely to share the `SqliteUnitOfWork` boundary. It does not grant the event-store adapter a second transaction coordinator or an independent write authority.

The governance and delivery obligations for `benchmarks/brain-bench` are part of this decision. The benchmark suite must exercise the architecture through its authorized runtime boundaries rather than bypassing them.

## OD-02 — Two-Stage Forget and Erasure Guarantees
**Decision: Approved.**

Forget is divided into two distinct stages:

- **T1 — Atomic logical suppression and invalidation:** D Fence advancement, the corresponding storage projection update, index invalidation, and durable cleanup enqueue must be committed atomically. Once T1 commits, affected reads and writes must fail closed immediately.
- **T2 — Asynchronous physical purge:** A durable maintenance worker performs physical cleanup of indexes and SQLite artifacts, including the applicable WAL, SHM, journal, backup, and snapshot scope.

T1 must not wait for `VACUUM`, WAL checkpoint truncation, or global connection closure. T2 must be retryable and independently auditable.

Plaintext SQLite may claim no more than L3 erasure. L4, Media-Level Irrecoverability, requires validated encryption and key destruction. A plaintext SQLite deployment must never claim L4.

The exact service-level targets and latency thresholds remain `[pending empirical calibration]`. Backup and snapshot coverage must be explicitly defined and verified rather than assumed.

## OD-03 — Cache Policy and Calibration-Driven Runtime Parameters
**Decision: Approved.**

`CachePolicy::Balanced` is the default policy.

The following runtime parameters are not assigned invented fixed values by this decision and must be established through the calibration suite:

- The `Ephemeral` versus K-turn policy and its default.
- `ThinkingWindow.k`.
- `ProjectionThresholds`.
- `ModelProfile` and provider-specific cache thresholds.
- Statistical significance and sample-size bounds.
- Concurrency limits and P95 latency caps.

These values are `[pending empirical calibration]` and must be measured and recorded through `benchmarks/brain-bench` and the #2184 Calibration Suite.

Calibration may evaluate recovery fidelity, Forget latency and completeness, token and storage cost, cache behavior, and P95 latency. It must not trade away authorization, Forget visibility, canonical-data correctness, or other hard safety invariants.

## OD-04 — Phase 1 Time Semantics and Read-Only BMCP
**Decision: Approved.**

Phase 1 adopts the minimal time model and read-only BMCP capabilities.

Full bitemporal support, including separate `valid-time` and `system-time` query semantics, is deferred to Phase 2. Phase 1 must nevertheless clarify Event Time semantics, including timezone and uncertainty handling.

Trusted BMCP transports are limited to explicitly controlled transport boundaries, including HTTP with mTLS and controlled stdio with a trusted process identity. Caller authentication and credential lifecycle must be enforced at those boundaries.

BMCP write operations and the multi-agent principal registry are Phase 2 capabilities. They must not be enabled by treating protocol branch counts, tool visibility, or client-supplied identity fields as authorization.

# §3 Per-Issue Frozen Decisions

## #2180 — Workspace Architecture, Dependency DAG and Single Write Coordinator
### 1. Workspace Scope
The frozen workspace consists of all 14 workspace crates plus `benchmarks/brain-bench`. The dependency graph and the responsibility boundaries below are normative. Implementations must not introduce dependencies that bypass the designated domain, storage, event, authorization, or runtime boundaries.

### 2. Domain Value Objects and Cursor Separation
The following pure domain value objects belong in `memory-domain`:

- `PermissionEpoch`
- `ForgetFenceCursor`
- `CanonicalCommitCursor`
- `LifecycleEventCursor`
- `CanonicalFenceTargetKind`

The four cursor/epoch domains are distinct and non-interchangeable. They must not be compared across domains, synthesized using `max`, replaced with defaults, or aliased to one another.

In particular, an index generation or index watermark must never be used as a substitute for `CanonicalCommitCursor`.

### 3. Frozen Crate Responsibilities and Dependency Boundaries
| Crate / component | Layer | Frozen dependency and responsibility boundary |
|---|---:|---|
| `memory-domain` | L0 | No dependencies. Owns pure domain types and the frozen value objects. |
| `memory-storage` | L1 | Depends on `memory-domain`. Sole owner of the `IndexWatermark` abstraction. |
| `memory-event-store` | L1 | Depends on `memory-domain`. Defines the seven Ports split out of BR-07: `EventAcceptancePort`, `DAuthorityPort`, `CanonicalCommitPort`, `CompileOutboxPort`, `AdmissionLedgerPort`, `PublicationDecisionPort`, and `GidDecisionPort`. |
| `memory-authorization` | L1 | Depends on `memory-domain`. Issues `AuthorizationEvidence`; has no D Fence persistence authority. |
| `memory-context` | L1 | Depends on `memory-domain`. Owns context-domain responsibilities without direct SQLite access. |
| `memory-storage-sqlite` | L2 | Depends on `memory-storage` and `memory-domain`. Owns `SqliteUnitOfWork`, canonical tables, FTS5 tables, and read-only Fence projections. |
| `memory-event-store-sqlite` | L3 | Depends on `memory-event-store`, `memory-storage-sqlite`, and `memory-domain`. Sole physical adapter for the seven Ports, including `AuthoritativeForgetFence` and the migrated `AdmissionStore` tables. Its dependency on `memory-storage-sqlite` exists strictly to share the UoW handle. |
| `memory-store` | L3 | Depends on `memory-storage`, `memory-event-store`, and `memory-domain`. Provides the Port-composition facade and issues `ForgetFenceEvidence` and `CommitEvidence`. No unguarded raw storage write may bypass the D Fence. |
| `memory-runtime` | L4 | Depends on `memory-domain`, `memory-authorization`, and `memory-store`. Sole `VerifiedReadAuthority` verification boundary; owns `DerivedIndexWatermark`. |
| `memory-compiler` | L4 | Depends on `memory-domain`, `memory-context`, `memory-authorization`, `memory-store`, and `memory-event-store`. Removes `rusqlite`, `memory-event-store-sqlite`, and `default = ["sqlite"]`. Moves the eight `AdmissionStore` SQLite table DDL definitions to `memory-event-store-sqlite`, while retaining `final_publication_gate` through Ports. |
| `agent-integration` | L4 | Depends on `memory-domain` and `memory-runtime`, and may use validated context boundaries from `memory-context`. Must not access SQLite directly. |
| `bmcp-protocol` | Protocol | Pure protocol/schema crate. Its permitted dependencies are `serde`, `serde_json`, and `sha2` only. It must not depend on Memory, Authorization, or Storage crates. |
| `bmcp-server` | Composition root | Composition root with the dependencies specified by the frozen architecture. Phase 2 adds `memory-compiler`; this does not authorize Phase 1 BMCP writes. |
| `brain-cli` | Composition root | Calls the `memory-runtime` Application Facade and wires adapters. It must not expose direct SQLite adapters as business APIs or reimplement Forget or VerifiedRead. |
| `benchmarks/brain-bench` | Test / Benchmark | No normal dependencies; six dev-dependencies: `bmcp-server`, `memory-compiler`, `memory-domain`, `memory-storage`, `memory-storage-sqlite`, `memory-store`. Calibration code resides under `benches/`. `memory-runtime` is intentionally absent because benchmarks directly measure storage, store, compiler, and server components without claiming production-runtime safety. |

### 4. Single SQLite Write Coordinator (BR-01, NT-06)
The architecture must distinguish three separate concepts:

1. **Same physical file**
2. **Same connection and transaction**
3. **Same logical authority**

Sharing a physical SQLite file alone does not establish a shared transaction or a shared authority boundary.

One coordinator creates the `SqliteUnitOfWork`. One `BEGIN IMMEDIATE` establishes the active write transaction and exposes `&mut ActiveWriteTx` to the participating adapters. Adapters must not start nested transactions, implicitly open a second connection for the same logical write, or commit independently.

The following are mandatory verification areas:

- Lock-timeout behavior.
- Busy-retry behavior.
- WAL initialization.
- Migration write-lock behavior.
- Full-table rollback verification.

Their exact operational values and thresholds are `[pending empirical calibration]`.

### 5. Mandatory `brain-bench` Stress Scenarios (NT-10)
The benchmark and test suite must include, at minimum:

- Concurrent Forget, Read, and Index operations.
- Multi-tenant scans.
- Oversized scopes.
- Long-reader WAL growth.
- T1 and T2 latency.
- Crash recovery.
- Idempotent retry.

These scenarios must exercise the runtime and authorized transaction boundaries. A benchmark that bypasses `memory-runtime` cannot establish compliance with the frozen architecture.

## #2181 — D Fence Authority, Read-Only Projections and Verified Read Evidence
### 1. Sole D Fence Authority
`memory-event-store-sqlite` is the sole persistence authority for D Fence/Cursor state, exposed through `AuthoritativeForgetFence` and `DAuthorityPort`. The architectural constraint requires D to be the sole Fence/Cursor issuer; however, the current production implementation still contains the two local-minting debt items S1 and S2 registered in this section.

The following structures in `memory-storage-sqlite` are strictly read-only, derived projections:

- `authoritative_canonical_fences`
- `canonical_forget_fences`
- `canonical_authority_watermarks`

A storage projection must never outrank or independently replace the authoritative D Fence:

`StorageFenceProjection <= AuthorityFence`

`memory-authorization::ForgetFence` performs pure policy evaluation. It does not persist or independently establish D Fence authority.

### 2. Atomic Forget / Canonical / Index Write Sequence
Forget, canonical mutation, and index invalidation must participate in the same `ActiveWriteTx`. The required sequence is:

1. Validate the caller, Scope, Epoch, and D Authority.
2. Write or advance the authoritative D Fence.
3. Synchronize the read-only storage projection.
4. Perform the fenced canonical mutation.
5. Record index invalidation or the rebuild-required state.
6. Commit the transaction.

No step may escape the shared transaction boundary.

An adapter must not re-query a potentially stale local projection to decide whether an operation is authorized. In particular, the `fts5.rs` pattern that uses `Self::is_fenced` against local state and starts its own `transaction_with_behavior` is prohibited: it loses independent D Authority and creates a nested transaction boundary.

### 3. BR-02 — Unforgeable Verified Read Authority Evidence
The external `AuthorityProvider: Sealed` trap must be removed.

Evidence types must enforce their authority boundary through construction and serialization rules:

- Evidence fields remain private.
- Deserialization must be forbidden.
- Serialization must be forbidden by default unless explicitly justified by the approved design.
- `new_unchecked` and `From<u64>` construction paths are forbidden.

`VerifiedReadAuthority::verify` must validate all seven dimensions:

1. Principal
2. Tenant
3. Scope
4. Operation
5. `PermissionEpoch`
6. Forget Fence
7. `CanonicalCommit`

A mismatch, stale value, or unknown field must fail closed. Evidence must not be accepted merely because it can be constructed or replayed by a caller.

### 4. BR-02b — Separate Persisted and Verified Index Watermarks
The persisted `memory-storage::IndexWatermark` and runtime-verified `memory-runtime::DerivedIndexWatermark` are distinct types with distinct responsibilities.

There must be one auditable, explicit, pure conversion boundary between them. The conversion must preserve gaps and unknown states rather than fabricating `verified_generation` or defaulting `has_gap` to `false`.

Neither type may be substituted for the other, and a persisted watermark alone must not be treated as proof of verified index freshness.

## Known Debt: Local Minting of D Fence/Cursor Values (KNOWN DEBT)
### 1. Debt Definition and Violated Architectural Constraint
The V3 architecture contract establishes that **D is the sole issuer of Fence/Cursor values**. D Fence and D Commit Cursor values must be issued by D Authority. The Storage layer may consume, validate, and project D-issued authoritative values, but must not independently mint D values.

The current implementation still contains two local minting paths in production code. These paths are inconsistent with the above architectural constraint.

They are formally recorded here as known architectural debt. This registration does not mean that either issue has been fixed, nor does it grant an exemption from the normative architecture constraint.

### 2. The Two Named Debt Items
**S1 — Local Minting of D Commit Cursor**

Location: `crates/memory-storage-sqlite/src/authority.rs:220-246`.

The core SQL is at `:223-224`:

```sql
UPDATE canonical_commit_authority
SET max_d_commit_cursor = max_d_commit_cursor + 1
WHERE singleton = 1
```

`advance_commit_cursor()` generates a new D Commit Cursor by incrementing the local `max_d_commit_cursor`, rather than receiving a Cursor issued by D Authority.

Production callers:

- `crates/memory-storage-sqlite/src/lib.rs:601`
- `crates/memory-storage-sqlite/src/lib.rs:1042`
- These calls go through `advance_commit_cursor(tx)` at `uow_ports.rs:38-40`.

**S2 — Local Minting of D Fence Generation**

Location: `crates/memory-storage-sqlite/src/authority.rs:307-315`.

The core logic is:

```rust
let current = crate::SqliteMemoryStorage::read_watermarks(connection)?;
let generation = current
    .max_d_fence_generation
    .checked_add(1)
    .ok_or(StorageError::InvalidSchema)?;
```

`advance_fence_for_target()` reads `max_d_fence_generation` from the local watermark and generates a new D Fence Generation using `checked_add(1)`.

Production callers:

- `crates/memory-storage-sqlite/src/forget.rs:289`
- `crates/memory-storage-sqlite/src/lib.rs:1206`

Both items therefore affect production execution paths; they are not merely legacy implementations confined to tests.

### 3. Why These Items Cannot Yet Be Deleted
The actual D-issued path, which consumes D-issued values rather than minting them locally in Storage, is not yet connected to production callers:

1. `DAuthorityPort::advance_fence(tx, &AuthoritativeCanonicalFence)` (the relevant interface and implementation boundary at `authority.rs:52` and `:132`) currently has test callers only and no production caller.
2. `AuthoritativeForgetFence::apply_projection(...)` at `crates/memory-event-store-sqlite/src/authoritative_fence.rs:330` also has test callers only and no production caller.
3. The CLI does not provide an alternative operator-supplied D-authority value channel. At `crates/brain-cli/src/main.rs:1615-1622`, `--d-fence-generation`, `--d-commit-cursor`, and `--i-permission-epoch` are all rejected. The CLI explicitly requires a D signing channel.
4. The current production Forget path still depends on locally generated Fence values. At `crates/memory-storage-sqlite/src/forget.rs:344`, the absence of a corresponding fence sequence results in `StorageError::InvalidReference`. The path fails closed instead of allowing execution to proceed without a Fence.

Consequently, simply deleting S1 and S2 now would break existing production call paths without establishing a complete D-authoritative issuance and consumption flow.

Both items must remain explicitly registered as debt. Their existence must not be represented as compliance with the sole D issuer constraint.

### 4. Conditions Required Before Debt Removal
Both local minting implementations may be deleted only after **all seven** conditions below have been satisfied:

1. **D signing channel is operational:** A production D signer for `DAuthorityPort::advance_fence` must be available. Production paths must consume D-issued Fence/Cursor values instead of generating them locally in Storage.
2. **Signature verification:** D-issued Fence/Cursor values must be verifiable and unforgeable. Unverified values must fail closed.
3. **Idempotency and replay protection:** Duplicate delivery and replay must not generate new D values or cause duplicate authority advancement or rollback.
4. **Cross-process consistency:** D values must remain monotonic and unique across concurrent processes and connections. Duplicate issuance and split-brain must be prevented.
5. **Restore anti-rollback:** Backup restoration must not cause D Fence Generation or D Commit Cursor to move backwards or invalidate previously effective D authority.
6. **Watermark migration:** Existing local `max_d_*` values must be migrated into the D-authoritative ledger while preserving continuity. Migration must not create duplicate or regressing D values.
7. **SC-11 evidence:** Complete, auditable SC-11 acceptance evidence must cover migration, issuance, verification, idempotency, concurrency, and restore anti-rollback.

No individual activity, including deploying a signing channel, changing interface definitions, adding tests, or modifying the local SQL implementation, is sufficient to satisfy the complete deletion requirements.

### 5. CI Gate and Debt Visibility
`scripts/ci/check_fence_issuer.py` must continue to manage both items through named `KNOWN_DEBT` entries.

The existing registrations must preserve these exact matching conditions:

| Item | Path | Line interval | Shape | Anchor |
|---|---|---|---|---|
| S1 | `crates/memory-storage-sqlite/src/authority.rs` | 224-224 | `max_d_commit_cursor_mint` | `SET max_d_commit_cursor = max_d_commit_cursor + 1` |
| S2 | `crates/memory-storage-sqlite/src/authority.rs` | 313-313 | `max_d_fence_generation_mint` | `.max_d_fence_generation` |

Matching must require exact agreement on path, line interval, shape, and anchor. The ordinary `ALLOWLIST` must remain empty. A broader generic allowlist must not be used to conceal new local minting behavior.

The gate must preserve the following behavior:

- While both registered debt items remain present and match exactly, the checker prints their corresponding `KNOWN_DEBT` entries and may pass (`exit 0`).
- Any similarly shaped local minting behavior at any other location must be reported as an unauthorized violation and fail the check.
- If a registered debt item disappears while its `KNOWN_DEBT` entry remains, the checker must print `STALE KNOWN_DEBT` and return `exit 1`, requiring the stale registration to be removed.

Passing this gate means only that known debt remains precisely registered and visible. It does not mean that the debt has been resolved.

### 6. Status Declaration
**S1 and S2 remain unresolved production architectural debt.**

This section records the actual gap between the current implementation and the target architecture in the V3 normative root, and specifies the complete requirements for eventual debt removal.

Until all seven deletion conditions have been implemented and supported by verified SC-11 evidence, neither `KNOWN_DEBT` entry may be removed. The production implementation must not be represented as already having D as its actual sole Fence/Cursor issuer, and the existing local minting behavior must not be described as fixed.

## #2182 — Two-Stage Forget, Physical Erasure and Lexical Fallback
### 1. T1 — Atomic Logical Suppression and Invalidation
T1 must execute within one write transaction. The following operations must be committed atomically:

1. Advance the authoritative D Fence.
2. Update the Memory lifecycle state to `Forgotten`.
3. Synchronize the corresponding Storage Fence projection.
4. Invalidate the vector index.
5. Delete the external-content FTS5 documents using the exact original `rowid` and indexed column values, through per-document `'delete'` operations.
6. Persist the payload tombstone.
7. Enqueue durable physical-cleanup work.
8. Commit the transaction.

Only after this transaction commits may the operation be considered T1-complete. From that point onward, all affected reads and writes must fail closed immediately.

T1 MUST NOT wait for `VACUUM`, WAL checkpoint `TRUNCATE`, or global connection closure. The per-document FTS5 `'delete'` in T1 is part of transactional index invalidation; it does not mean that T1 performs physical file compaction or complete physical reclamation.

### 2. T2 — Physical Erasure
T2 is a separate physical-cleanup entry point. It requires the corresponding T1 Forget Fence to have committed; without that Fence, it must fail closed.

The current implementation performs the following operations:

1. Enable `PRAGMA secure_delete=ON`, applying SQLite secure deletion to ordinary tables, including FTS5 shadow tables.
2. Call `erase_and_reindex()` to execute per-document FTS5 `'delete'` operations using the exact original `rowid` and indexed column values for Forgotten or fenced memories, and commit that write transaction.
3. Persist the payload tombstone.
4. Execute WAL checkpoint `TRUNCATE`.
5. Execute `VACUUM`, never inside an active transaction.
6. Execute WAL checkpoint `TRUNCATE` again.
7. Mark the corresponding cleanup task as `done`.
8. Perform the Canary byte-scan zero-hit proof.

The current SQLite build does not support the FTS5 table-level `'secure-delete=1'` option. Therefore, `PRAGMA secure_delete=ON` must not be represented as that FTS5 table-level option, and the implementation must not claim that FTS5 `'secure-delete'=1` has been configured or verified.

The current `erase_and_reindex()` implementation performs per-document `'delete'`, transaction commit, WAL checkpoint and `VACUUM`. It does not execute FTS5 `'rebuild'`. The documentation must not describe `'rebuild'` as an operation performed by the current T2 implementation.

Long-running readers must not cause an already committed T1 transaction to be rolled back. Retry and alert behavior for blocked physical maintenance belongs to the applicable maintenance scheduling mechanism.

T1 and T2 must retain independent completion conditions, execution windows and SLAs. Completion of T2 physical cleanup must never be a prerequisite for T1 Forget effectiveness.

### 3. Erasure Levels and Claims
The erasure levels are distinguished as follows:

- **L1 — Logical suppression:** The authoritative D Fence prevents affected data from being read or written through authorized paths.
- **L2 — Index erasure:** The affected indexed material has been removed from the applicable indexes.
- **L3 — SQLite artifact purge:** Cleanup covers the controlled database and its WAL, SHM, and journal artifacts.
- **L4 — Media-Level Irrecoverability:** Requires validated encryption and key destruction.

L3 does not automatically cover operating-system snapshots, SSD wear-leveling, or unmanaged backups. These are excluded unless explicitly included in the governed purge scope.

Plaintext SQLite MUST NEVER claim L4. L4 requires an independently validated encryption and key-destruction mechanism.

### 4. FTS5 Production Use Restriction
Until FTS5 clears SC-04–SC-18, TAB-G1–G5, and the applicable erasure gates, ALL production search paths MUST use Lexical Fallback.

During this period:

- FTS5 is permitted only for offline or shadow evaluation.
- FTS5 must never return production search results.
- FTS5 must never participate in admission decisions.
- No feature flag, environment variable, or alternate execution path may bypass this restriction.

### 5. NT-05 — Bounded Lexical Fallback
Lexical Fallback must enforce bounded resource consumption. The following limits remain `[pending empirical calibration]`:

- Maximum scan bytes.
- Maximum versions.
- Maximum tokens.
- Maximum candidates.
- Maximum execution time.

The fallback must enforce Scope, Lifecycle, D Fence, and Epoch filtering. It must use deterministic ordering and a deterministic tie-breaker.

Before returning results, it must re-verify the authority snapshot. If the Epoch or Fence changes during the scan, the operation must abort or fail closed; it must not return results based on a stale authority snapshot.

## #2183 — Projection Stages, ThinkingView and Provider Wire Adaptation
### 1. Projection Stage Ordering and Migration
The canonical projection stage ordering is:

1. `Stage0Full` — Full
2. `Stage1Compressed` — Compressed
3. `Stage2Pointer` — Pointer
4. `Stage3Offloaded` — Offloaded

Promotion proceeds from `Stage3Offloaded` toward `Stage0Full`; demotion proceeds from `Stage0Full` toward `Stage3Offloaded`.

The implementation and documentation must be aligned with this ordering. Promotion, demotion, classification, region-granular state, `RegionDigest`, and their tests must all use the same canonical semantics.

Legacy serialized stage values must be mapped explicitly, in the same direction as the historical enumeration (`S0` was the fullest projection, `S3` the offloaded one):

| Legacy value | Canonical stage |
|---|---|
| Old S0 | `Stage0Full` |
| Old S1 | `Stage1Compressed` |
| Old S2 | `Stage2Pointer` |
| Old S3 | `Stage3Offloaded` |

> **Correction (2026-12-03)**: an earlier version of this table mapped `Old S0` to `Stage3Offloaded`, which inverts the historical enumeration (`07-agent-integration/context-staging-and-cache-policy.md` §2: `S0 = Full content`, 100% tokens; `S3 = Absent from active context`, 0%). The mapping is corrected to the historical semantics. This is a correction of a specification error, not a new decision, and it does not change the canonical `Stage0Full..Stage3Offloaded` ordering.
>
> Repository-side data audit: LANE-AUDIT-S0 (`REPO_SCOPE_ZERO_HIT`: 3298 tracked files / 583 structured data files / 0 real database files / positive control 72 hits). Production databases, Event Store payloads, snapshots, backups, and offline import packages are unreachable and unaudited, so zero hits on the production side are not claimed. If data was written under the inverted decode, a separate migration is required; this correction contains no data migration.

### 2. Region-Scoped Promotion
`new_entity_or_symbol_jump` must upgrade only the affected Region toward `Stage0Full`.

It MUST NOT globally reset unrelated Regions. A local semantic change must not cause unrelated prompt regions to be regenerated or their provider cache prefixes to be unnecessarily invalidated. This avoids unnecessary KV-cache busting.

### 3. ThinkingView Lifecycle, Recoverability and Authority

`ThinkingView` must preserve the existing `RecoverableRef`, `ThinkingWindow`, and `RetentionPolicy` concepts.

It must add:

- `ViewId` and `ViewRef`.
- `ViewLifecycle`, with `Active`, `Expired`, and `Archived` states.

Reference resolvability, body recoverability, and body authority are orthogonal states. They must be represented separately:

- `ReferenceResolvable`
- `BodyRecoverable`
- `BodyAuthoritative`
- `BodyForgotten`

`HostMessageAnchor` is a locator and audit reference only. It must never be treated as an authoritative source of message body content.

`BodyAlias` is the authoritative recovery path. Any recovery through it MUST re-verify the D Fence and Permission Epoch.

`ThinkingWindow.k` controls the prompt window. `RetentionPolicy` controls storage TTL. These are separate concerns and must not be conflated.

### 4. Two-Layer Prompt Architecture

The prompt architecture consists of two layers.

#### Layer 1 — Semantic Regions

The semantic Regions must appear in this exact order:

1. `00 SYSTEM_DEVELOPER`
2. `01 STABLE_MEMORY_ANCHORS`
3. `02 CACHE_BREAKPOINT`
4. `03 MEMORY_PROJECTION`
5. `04 ZONE_B_RECALL`
6. `05 THINKING_WINDOW`
7. `06 HOST_STATE_READBACK` (turn-bound)
8. `07 CONVERSATION_HISTORY`
9. `08 CURRENT_USER_REQUEST`
10. `09 FINAL_RESPONSE_CONSTRAINTS`

These Regions define semantic content and ordering independently of any provider's wire format.

#### Layer 2 — Provider Wire Adapter

The Provider Wire Adapter maps semantic Regions to valid provider messages.

It must preserve:

- Alternating User and Assistant message ordering.
- Intact ToolCall and ToolResult pairing.
- Turn-bound Host State Read-Back, with `Visible`, `Redacted`, and `Hidden` states. Host State Read-Back must never be represented as historical Assistant output.
- Structural `CacheBreakpoint` metadata, including provider, model, `prefix_digest`, `schema_digest`, and `cache_policy`.

`CacheBreakpoint` is structural metadata. It must never be fabricated as a chat message.

### 5. NT-09 — Cache Policy Semantic Equivalence

`High-Cache`, `Balanced`, and `Low-Cache` must satisfy identical invariants for:

1. Authorization.
2. Forget Visibility.
3. Canonical Data.
4. Conversation Ordering.
5. Trust/Taint.

High-Cache tail rotation must operate on whole `ConversationTurn` units only. It must never split a ToolCall from its corresponding ToolResult.

Provider cache thresholds must be defined through Adapter Capability tables. They remain `[pending empirical calibration]` and must not be treated as universal global constants.

### 6. No Silent Truncation and Digest Invalidation

The system must not silently truncate protected prompt content.

When the prompt exceeds its budget, Brain must either replan or fail closed. Host Adapters must never silently drop protected entries.

After Forget or Epoch invalidation, the system must execute the complete 10-step cleanup process before regenerating `RegionDigest`. Digest regeneration must not occur against stale or incompletely invalidated Region state.

## #2184 — Calibration Suite and Empirical Runtime Parameters

### 1. Frozen Structure and Safety Invariants

The architecture structure, required metrics, and hard safety invariants are frozen.

Runtime numeric parameters are not thereby frozen to arbitrary values. They must be empirically calibrated and recorded. The following remain `[pending empirical calibration]`:

- The default choice and thresholds for `Ephemeral` versus K-turn.
- `ThinkingWindow.k`.
- `ProjectionThresholds`.
- Search, context, and token budgets.
- Candidate caps.
- Timeouts.
- P95 latency limits.
- T1 and T2 service-level targets.
- Provider cache thresholds.
- Statistical significance and sample-size bounds.

The absence of calibrated numeric values does not authorize implementations to omit the corresponding controls or safety checks.

### 2. Ephemeral versus K-Turn Calibration

The `Ephemeral` versus K-turn policy must be selected through the Calibration Suite.

The evaluation must measure the trade-offs across:

- Recovery fidelity.
- Forget latency and completeness.
- Token cost.
- Storage cost.
- P95 latency.

The selected policy and its thresholds must be supported by measured results rather than assumptions.

Security gates MUST NEVER be traded off for improved recall or cache hit rate. Authorization, Forget visibility, canonical-data correctness, and trust/taint guarantees remain hard invariants under every calibrated configuration.

### 3. Concurrent Stress as a Mandatory Calibration Input

The concurrent stress scenarios defined by NT-10 in `benchmarks/brain-bench` are mandatory inputs to calibration.

Calibration must account for concurrent Forget, Read, and Index activity; multi-tenant scans; oversized scopes; long-reader WAL growth; T1/T2 latency; crash recovery; and idempotent retry.

A calibration result that omits these stress conditions is insufficient to establish the runtime parameters or the safety and performance properties required by the frozen architecture.

## #2185 — Temporal Semantics, Claim Revisions and Commit-Time Revalidation

### 1. Phase 1 Time Semantics

Phase 1 separates three distinct time and ordering concepts:

- **Event Time:** The time at which an event occurred in the world.
- **Recorded Time:** The time at which the system ingested and recorded the event.
- **Logical Commit Order:** The authoritative order represented by `CanonicalCommitCursor`.

Client-provided timestamps MUST NEVER determine logical commit order. Logical commit order is established by the system's canonical commit boundary, not by client clocks or event timestamps.

### 2. FactRevision to ClaimRevision

The revision model changes from `FactRevision` to `ClaimRevision`, with a one-to-many relationship:

`FactRevision -> ClaimRevision 1:N`

Claim revisions must be governed by Canonical Commit and Authorization boundaries. Provenance, Trust, and Taint information must be preserved across revisions and must not be lost or weakened through revision creation, transformation, or replacement.

### 3. CAS / Lease Commit-Time Revalidation

CAS and Lease writes must revalidate all relevant concurrency and authority conditions inside the commit boundary, within the same `ActiveWriteTx`.

The mandatory revalidation dimensions are:

- `PermissionEpoch`
- `ForgetFenceCursor`
- `ExpectedAggregateRevision`

Validation performed only during preparation or an earlier read is insufficient. The conditions must be checked again at commit time to prevent stale authority, stale Forget state, or concurrent aggregate changes from being accepted.

### 4. Full Bitemporal Query Semantics Deferred to Phase 2

Full bitemporal query support, including separate `valid-time` and `system-time` semantics, is deferred to Phase 2 unless the Owner explicitly prioritizes it.

This deferral does not remove the Phase 1 requirement to distinguish Event Time, Recorded Time, and Logical Commit Order.

## #2186 — BMCP Phase Boundaries, Caller Authentication and Tool Catalog

### 1. Phase 1 BMCP Scope

The `bmcp-protocol` version `1.2.17` branch count is not the BMCP Server Tool Catalog and must not be used to infer the number or authorization scope of available tools.

Phase 1 exposes ONLY:

- `ProtocolDiagnostics`
- Authorized MemoryRead operations:
  - `memory.search_candidates`
  - `memory.read_verified`

Phase 1 explicitly forbids:

- Write operations.
- Publish operations.
- Principal switching.
- Administrative operations.

Phase 2 may add the following capabilities behind the designated Port boundaries:

- Compiler writes.
- Agent Principal Registry.
- Provenance Admission.
- Outbox/ACK.
- Recompile Orchestration.

Phase 2 capabilities must not be exposed or enabled through Phase 1 tool registration or dispatch.

### 2. BR-05 — Trusted Caller Authentication

`CallerAuthenticator` must derive an `AuthenticatedCaller` from a trusted `TransportContext`. The resulting `AuthenticatedCaller` must have private fields and must be established only through the trusted authentication boundary.

Supported trusted identity sources include:

- HTTP with mTLS.
- Controlled stdio with a trusted process identity.

The following inputs are untrusted and MUST NEVER establish caller identity or override `AuthenticatedCaller`:

- JSON-RPC `params.principal_id`.
- Client-supplied namespace fields.

Caller identity must come from the trusted transport boundary, not from request parameters.

### 3. BR-05b — Verified Read Does Not Mean Trusted Content

A verified read establishes authorization and read-boundary validity. It does not establish that the returned content is trusted.

`memory.search_candidates` and `memory.read_verified` must attach:

- `ProvenanceRecord`
- `ContentTrust`
- `TaintSet`

The TaintSet must support, at minimum:

- `untrusted_source`
- `derived_from_untrusted`

Taint propagation is irreversible. Taint must persist through search, read, compression, summary, projection, caching, and agent hops. A transformation, summary, or cache operation must not silently remove or downgrade inherited Taint.

### 4. NT-07 / NT-08 — Single Tool Catalog and Generated Consistency

There must be one `tool_catalog.rs` as the source of truth for BMCP tool definitions and dispatch metadata.

Each `ToolDescriptor` must contain:

- `ToolIdentity`
- `InputSchema`
- `OutputSchema`
- `RequiredCapability`
- `RequiredPrincipalClass`
- `RequiredScope`
- `AllowedPhase`
- `ExecutionHandler`
- `OutputTaintPolicy`

The catalog must generate or govern:

- `tools/list`.
- `tools/call` dispatch.
- Authorization rules.

Visibility in `tools/list` is not a substitute for runtime re-authorization in `tools/call`. Every call must re-authenticate and re-authorize at execution time.

Parity CI must check:

- Schema <-> Dispatch.
- Catalog <-> Authorization.
- OutputSchema <-> ActualReturn.
- `InputParity` (input definition parity).
- `PhaseParity` (phase restriction parity).
- `IdentityParity` (identity requirement parity).
- `EffectParity` (operation effect parity).

Unknown or unauthorized tools must fail closed.

# §4 Red-Team Acceptance Gates (RT-01–RT-20)

All gates below are acceptance requirements. Their status remains `Pending` until supported by the required implementation and verification evidence.

| Gate | Requirement Summary | Primary Issues | Status |
|---|---|---|---|
| `RT-01` | D Fence + Storage Projection + 7 Ports in single UoW; no 2nd conn / nested tx / full rollback proof | `#2180`, `#2181`, `#2182` | Pending |
| `RT-02` | FTS writes gated by current D Authority; no local projection self-decision | `#2181`, `#2182` | Pending |
| `RT-03` | Concurrent Forget/Read/Index fails closed with zero split-brain | `#2181`, `#2182`, `#2185` | Pending |
| `RT-04` | Evidence structs reject `serde` deserialization & unchecked construction | `#2181` | Pending |
| `RT-05` | Four cursor/epoch domains isolated; cross-principal/tenant/scope replay rejected | `#2181`, `#2185` | Pending |
| `RT-06` | PermissionEpoch advance invalidates stale Evidence | `#2181`, `#2185` | Pending |
| `RT-07` | IndexWatermark -> DerivedIndexWatermark single auditable conversion preserving gaps/unknowns | `#2181` | Pending |
| `RT-08` | Multi-turn User/Assistant history ordering intact across Region Stage changes | `#2183`, `#2184` | Pending |
| `RT-09` | Host Thinking Read-Back isolated from historical Assistant text; digest invalidation sound | `#2183` | Pending |
| `RT-10` | High-Cache / Balanced / Low-Cache satisfy 5 semantic-equivalence invariants | `#2183`, `#2184` | Pending |
| `RT-11` | High-Cache tail rotation rotates whole `ConversationTurn`s preserving `ToolCall`/`ToolResult` | `#2183`, `#2184` | Pending |
| `RT-12` | T1 online Forget completes without waiting for VACUUM or global connection close | `#2182`, `#2184` | Pending |
| `RT-13` | T2 maintenance retries cleanly when blocked by long-running readers | `#2182` | Pending |
| `RT-14` | WAL / SHM / Journal / Backup purge state independently auditable | `#2182` | Pending |
| `RT-15` | BMCP rejects/ignores untrusted `params.principal_id`; uses `TransportContext` identity | `#2186` | Pending |
| `RT-16` | Unauthorized principal blocked from cross-tenant search/read (fail-closed) | `#2186` | Pending |
| `RT-17` | Untrusted Taint persists across Search, Read, Compression, Projection | `#2184`, `#2186` | Pending |
| `RT-18` | BMCP Schema<->Dispatch<->Authz, OutputSchema<->Return, and unknown-tool deny CI parity | `#2186` | Pending |
| `RT-19` | `memory-compiler` removes `rusqlite` & `default = ["sqlite"]` | `#2180` | Pending |
| `RT-20` | Full 14-crate (+ `brain-bench`) dependency graph & concurrent stress checks pass CI | `#2180`, `#2184`, `#2186` | Pending |

# §5 Hard Constraints That Remain Effective After Unfreezing

Setting `ARCHITECTURE_REVIEW_FREEZE` to `LIFTED` authorizes execution. It does not cancel, weaken, or supersede the approved architecture decisions or their hard safety constraints.

The following constraints remain in effect:

1. **Single authority and transaction boundary:** The target D Fence/Cursor persistence authority is `memory-event-store-sqlite`, and D remains the sole intended Fence/Cursor issuer. The registered S1 and S2 production local-minting debt remains unresolved until all deletion conditions in the Known Debt section are satisfied. Applicable canonical, projection, and index-invalidation writes must share the single `SqliteUnitOfWork` transaction boundary.
2. **No independent adapter authority:** Storage projections remain read-only and derived. FTS5 or other adapters must not use local projections as independent authority decisions.
3. **Immediate Forget visibility:** Once T1 commits, affected reads and writes must fail closed. T1 must not wait for T2 physical cleanup.
4. **No unsupported erasure claims:** Plaintext SQLite must never claim L4 Media-Level Irrecoverability.
5. **Production FTS5 restriction:** Until the required FTS5 and erasure gates are cleared, all production search paths must use Lexical Fallback; FTS5 remains limited to offline or shadow evaluation.
6. **No silent truncation:** Protected prompt entries must not be silently dropped. Over-budget handling must replan or fail closed.
7. **Cache-policy equivalence:** `High-Cache`, `Balanced`, and `Low-Cache` must preserve the same authorization, Forget visibility, canonical data, conversation ordering, and trust/taint semantics.
8. **Trusted caller identity:** BMCP identity must derive from trusted `TransportContext`, never from client-supplied principal or namespace fields.
9. **Verified read and content trust remain separate:** Verified authorization does not remove content Taint. Taint must propagate irreversibly through all applicable transformations and agent boundaries.
10. **Phase boundaries remain binding:** Phase 1 BMCP remains read-only. Phase 2 capabilities require their designated boundaries and authorization controls.
11. **Calibration cannot weaken safety:** Runtime parameters may be calibrated, but security and authority invariants must never be traded off for recall, cache hit rate, or performance.
12. **Evidence remains mandatory:** Approval, implementation, and verification are separate states. A gate remains pending until its evidence requirements are met.

# §6 Unverified Claims and Evidence Status

This document records approved decisions and required verification. It does not claim that the corresponding implementation, integration tests, crash recovery tests, physical erasure procedures, or performance benchmarks have passed.

Unless separately supported by verifiable evidence:

- No integration test is claimed to have passed.
- No crash-recovery injection is claimed to have passed.
- No physical artifact purge is claimed to have passed.
- No KV-cache benchmark or semantic-equivalence result is claimed to have passed.
- No RT-01–RT-20 acceptance gate is claimed to have passed merely because it appears in this document.
- No runtime numeric parameter marked `[pending empirical calibration]` is claimed to have been calibrated.

The document metadata `evidence_verification.verification_status` is `"Verified"` solely for contract-text and metadata consistency (last verified `2026-12-09` under `#3116`). Implementation, integration tests, crash-recovery checks, physical erasure, benchmarks, and all `RT-01`–`RT-20` gates remain unverified (`Pending`) until supported by reproducible evidence.

# Appendix A — Red-Team Findings (BR-01–BR-07)

## BR-01 — Single SQLite Write Coordinator

All participating writes must use one `SqliteUnitOfWork` and one active write transaction. Adapters must not create nested transactions, implicitly use a second connection for the same logical write, or commit independently. The same physical database file alone does not prove that a shared transaction or authority boundary exists.

## BR-02 — Unforgeable Verified Read Evidence

Verified read evidence must not be forgeable through external construction, deserialization, or unchecked conversion. Evidence fields must remain private; deserialization and unchecked constructors must be forbidden. `VerifiedReadAuthority::verify` must validate Principal, Tenant, Scope, Operation, PermissionEpoch, Forget Fence, and Canonical Commit, failing closed on mismatches, stale values, or unknown fields.

## BR-02b — Persisted and Verified Index Watermark Separation

`memory-storage::IndexWatermark` and `memory-runtime::DerivedIndexWatermark` are distinct. Their conversion must occur through one auditable pure boundary that preserves gaps and unknown states. A persisted watermark must not be promoted to verified runtime evidence by fabricating `verified_generation` or defaulting `has_gap` to `false`.

## BR-03 — D Fence Authority and Read-Only Storage Projections

`memory-event-store-sqlite` is the sole D Fence authority. The Fence structures in `memory-storage-sqlite` are read-only derived projections and must never independently authorize or reject a write based on potentially stale local state. Forget, canonical mutation, projection synchronization, and index invalidation must follow the shared transaction sequence.

## BR-04 — Two-Stage Forget and Physical Erasure

T1 must atomically establish logical suppression, synchronize the projection, invalidate indexes, and enqueue durable cleanup. T2 performs asynchronous physical purge and must be retryable and independently auditable. Plaintext SQLite is limited to L3 erasure claims; L4 requires validated encryption and key destruction.

## BR-05 — Trusted BMCP Caller Authentication

`CallerAuthenticator` must derive private-field `AuthenticatedCaller` from a trusted `TransportContext`, including HTTP/mTLS or controlled stdio process identity. Client-supplied `params.principal_id` and namespace fields are untrusted and must never establish or override caller identity.

## BR-05b — Verified Read Does Not Establish Content Trust

Verified reads must attach `ProvenanceRecord`, `ContentTrust`, and `TaintSet`. Taint such as `untrusted_source` and `derived_from_untrusted` must propagate irreversibly across search, read, compression, summary, projection, caching, and agent hops.

## BR-06 — Red-Team Finding Details

The available frozen decision material does not provide a separate, independently specified BR-06 finding text. No additional BR-06 requirement is inferred or fabricated here. Any more detailed BR-06 wording must be taken from the authoritative red-team source rather than reconstructed from an issue number or neighboring findings.

**Status: `NOT-IN-REPO` — the original BR-06 text is not present in this repository; it stays pending verification against the authoritative red-team source.**

## BR-07 — Seven Explicit Event-Store Ports

The event-store boundary must be split into seven explicit Ports:

1. `EventAcceptancePort`
2. `DAuthorityPort`
3. `CanonicalCommitPort`
4. `CompileOutboxPort`
5. `AdmissionLedgerPort`
6. `PublicationDecisionPort`
7. `GidDecisionPort`

The physical SQLite adapter in `memory-event-store-sqlite` is the sole adapter for these Ports. Their transaction participation must use the shared `SqliteUnitOfWork`.

# Appendix B — Non-Negotiable Technical Requirements (NT-01–NT-10)

## NT-01 — Single Physical SQLite Database

Phase 1 must use one physical `brain.sqlite` file for canonical data, D Fence state, accepted events, `compile_outbox`, and the admission ledger. The required atomicity must be provided by one shared `SqliteUnitOfWork`, not by an assumed cross-file transaction.

## NT-02 — One Write Coordinator and Active Transaction

One coordinator creates the UoW and begins the write transaction. Participating adapters receive the active transaction boundary and must not start nested transactions, open implicit second connections, or commit independently.

## NT-03 — Sole D Fence Authority

`memory-event-store-sqlite` owns authoritative D Fence persistence through `DAuthorityPort`. `memory-storage-sqlite` contains read-only derived projections and cannot establish independent D Fence authority.

## NT-04 — T1/T2 Forget Separation

T1 atomically commits D Fence advancement, projection synchronization, index invalidation, and durable cleanup enqueue. T2 performs asynchronous physical cleanup. T1 must not wait for `VACUUM`, WAL checkpoint truncation, or global connection closure.

## NT-05 — Bounded, Fail-Closed Lexical Fallback

Lexical Fallback must enforce bounded scan bytes, versions, tokens, candidates, and execution time. These limits remain `[pending empirical calibration]`. It must filter by Scope, Lifecycle, D Fence, and Epoch; use deterministic ordering and tie-breaking; and re-verify the authority snapshot before returning results. If authority changes during scanning, it must abort or fail closed.

## NT-06 — Full Transaction and Rollback Verification

The implementation must verify lock-timeout behavior, busy retries, WAL initialization, migration write locks, and full-table rollback behavior. Participating writes must share one transaction and must not escape the coordinator boundary.

## NT-07 — One BMCP Tool Catalog

A single `tool_catalog.rs` must define the tool descriptors used for listing, dispatch, and authorization. Each descriptor must specify identity, schemas, required capability, principal class, scope, allowed phase, execution handler, and output Taint policy.

## NT-08 — BMCP Catalog and Runtime Parity

CI must verify parity across Schema and Dispatch, Catalog and Authorization, OutputSchema and actual return values, `InputParity` (input definitions), `PhaseParity` (phase restrictions), `IdentityParity` (identity requirements), and `EffectParity` (operation effects). Listing a tool does not replace runtime authorization. Unknown or unauthorized tools must fail closed.

## NT-09 — Cache Policy Semantic Equivalence

`High-Cache`, `Balanced`, and `Low-Cache` must preserve identical authorization, Forget visibility, canonical data, conversation ordering, and trust/taint semantics. High-Cache tail rotation must preserve complete `ConversationTurn` units and intact ToolCall/ToolResult pairs. Provider cache thresholds remain `[pending empirical calibration]` and must be specified by Adapter Capability tables.

## NT-10 — Concurrent Stress and Recovery Tests

`benchmarks/brain-bench` must exercise concurrent Forget, Read, and Index operations; multi-tenant scans; oversized scopes; long-reader WAL growth; T1/T2 latency; crash recovery; and idempotent retry. These tests must use authorized runtime boundaries and must not bypass `memory-runtime`.

# Appendix C — #2206 SqliteVectorIndex Addendum

## 1. Verified Implementation Scope

The following implementation was verified in `crates/memory-storage-sqlite/src/vector_index.rs` on `origin/main @ 44b05c15dc`.

`SqliteVectorIndex` stores caller-provided `embedding_json` in the following SQLite tables:

- `vector_documents`
- `vector_watermarks`
- `vector_forget_fences`

It performs brute-force cosine similarity over the stored embeddings.

This implementation is **not** an external ANN/vector database and does **not** include a local embedding model. Under R13, external vector databases, ANN infrastructure, and embedding runtime remain Phase 2 capabilities.

## 2. Required Alignment with the Frozen Authority Model

Under #2180, #2181, and #2182, `SqliteVectorIndex` MUST adopt the same single-authority discipline required of `fts5.rs`.

In particular, it must:

- Eliminate standalone `vector_forget_fences` authority divergence.
- Eliminate self-started transactions using `self.connection.transaction_with_behavior(...)`.
- Bind all vector-index writes and Forget operations to the shared `SqliteUnitOfWork`.
- Use `DAuthorityPort` as the authoritative D Fence boundary.
- Treat `StorageFenceProjection <= AuthorityFence` as a strict authority invariant.

`SqliteVectorIndex` must not establish an independent Forget authority, make authorization decisions from a stale local projection, or commit vector-index mutations outside the shared transaction boundary.

---

# Appendix D — Dependency Matrix Reconciliation

## D.1 Authority and Current Measured Baseline

The `#2180` V3 dependency matrix is the sole normative authority for the production dependency-edge set of this repository. Its basis is the Owner-approved freeze decision three.

This appendix distinguishes three separate facts:

1. Dependencies required by the V3 freeze decision.
2. Normal, optional, and dev edges registered in `scripts/ci/crate_layers.json`.
3. Dependencies actually declared in each crate's `Cargo.toml` at the specified commit.

These facts must not be used interchangeably. In particular:

- A dev-dependency is not a production dependency.
- A rule exception does not mean that the Cargo dependency has been implemented.
- An edge missing from the baseline does not prove that the dependency is absent from code.
- A historical baseline is not the current baseline.

Current reproducible `release/2026-12-09` review measurement baseline:

`e79da3c732b4161564c0b482b62dc3da96e72ef7`

Historical `origin/main` reference baseline: `40afc35eb83761aa0f64dac893198bb064542a49` (retained for historical context only; no longer labeled as the current review baseline).

Measured `scripts/ci/crate_layers.json` at `e79da3c732b4161564c0b482b62dc3da96e72ef7` (deterministic read-only check: `git show e79da3c732b4161564c0b482b62dc3da96e72ef7:scripts/ci/crate_layers.json`, reading `rules_version` and `baseline.declared_normal_edges` / `declared_optional_edges` / `dev_edges` / `known_violations`):

| Item | Count |
|---|---:|
| `rules_version` | 4 |
| `declared_normal_edges` | 38 |
| `declared_optional_edges` | 0 |
| `dev_edges` | 19 |
| `known_violations` | 0 |

The historical reconciliation baseline `origin/main @ c70edbf8e6` (2026-12-02) remains historical evidence and must not be presented as the current state.

This reconciliation changes documentation only. It does not modify crates, Cargo manifests, layering rules, or baseline values.

## D.2 Disposition Vocabulary

| Disposition | Meaning |
|---|---|
| `Retain V3` | The V3 dependency requirement remains normative, but the production dependency is not implemented or exists only as a development dependency |
| `Retire legacy` | The old rule or dependency permission must no longer be used to introduce a dependency that V3 does not allow |
| `SUPERSEDED` | The original pending, registration, or conflict description has been replaced by subsequent implementation or current facts; this does not remove a V3 requirement |

Every edge must record both its baseline status and its Cargo declaration status. Neither alone is sufficient to establish an implemented production dependency.

## D.3 Group A — Rule-Level Conflict (1)

| Edge | Original legacy verdict | V3 verdict | Current fact | Disposition |
|---|---|---|---|---|
| `agent-integration -> memory-runtime` | Forbidden by `DEP-UP-04` | Required by freeze decision three | `rules_version: 4` contains the sole exception for this edge; Cargo does not currently declare the production dependency | `SUPERSEDED` (rule conflict only) |

The rule narrowing has already landed:

- `crate_layers.json` contains exactly one exception on `DEP-UP-04`.
- The exception points precisely to `agent-integration -> memory-runtime`.
- Its reason explicitly cites V3 `#2180` freeze decision three.
- All other L3 -> L4 combinations remain subject to `DEP-UP-04`.

Important distinction:

**The rule exception has landed; this does not mean that `agent-integration` has declared `memory-runtime` as a Cargo production dependency.**

Therefore:

1. Retain the normative dependency requirement in freeze decision three.
2. Retain the existing `DEP-UP-04` exception.
3. Do not describe rule narrowing as pending work.
4. Do not describe the dependency as implemented.
5. Do not modify `crate_layers.json`.

## D.4 Group B — V3 Requirements Reconciled Against Current Implementation (12)

The following table records the actual state at the specified commit.

| # | Edge | Baseline | Cargo declaration | Disposition |
|---|---|---|---|---|
| 1 | `bmcp-server -> memory-authorization` | dev | dev-dependency | Retain V3 |
| 2 | `bmcp-server -> memory-domain` | normal | normal dependency | SUPERSEDED |
| 3 | `bmcp-server -> memory-event-store` | unregistered | undeclared | Retain V3 |
| 4 | `bmcp-server -> memory-event-store-sqlite` | unregistered | undeclared | Retain V3 |
| 5 | `bmcp-server -> memory-runtime` | dev | dev-dependency | Retain V3 |
| 6 | `bmcp-server -> memory-storage` | dev | dev-dependency | Retain V3 |
| 7 | `bmcp-server -> memory-storage-sqlite` | normal | normal dependency | SUPERSEDED |
| 8 | `bmcp-server -> memory-store` | normal | normal dependency | SUPERSEDED |
| 9 | `memory-compiler -> memory-authorization` | unregistered | undeclared | Retain V3 |
| 10 | `memory-compiler -> memory-store` | normal | normal dependency | SUPERSEDED |
| 11 | `memory-event-store-sqlite -> memory-storage-sqlite` | normal | normal dependency | SUPERSEDED |
| 12 | `memory-runtime -> memory-store` | normal | normal dependency | SUPERSEDED |

Disposition rules:

- `Retain V3`: the required production dependency is not implemented, or only a dev-dependency exists.
- `SUPERSEDED`: the original pending-registration status has been replaced by a normal dependency in the current implementation.
- A dev-dependency must never be interpreted as a completed production dependency.
- The baseline must not be modified in advance merely to eliminate historical differences.

In particular:

`memory-event-store-sqlite -> memory-storage-sqlite` remains strictly limited to the shared `SqliteUnitOfWork` handle. It does not authorize arbitrary Storage responsibilities.

Additional item:

`memory-compiler -> memory-event-store` is registered in both `declared_normal_edges` and `dev_edges`, and is not registered in `declared_optional_edges` (that baseline's `declared_optional_edges` array is empty). `crates/memory-compiler/Cargo.toml` declares the dependency under `[dependencies]` and declares it again under `[dev-dependencies]` with the `testing` feature enabled. Therefore, this edge is neither unregistered nor optional-only: the normal dependency already exists, while the dev-dependency declaration enables the testing surface. No baseline registration change is needed for this edge.

## D.5 Group C — Historical Conflicts Between Legacy Acceptance and V3 (3)

| Edge | Original appendix description | Current commit evidence | Disposition |
|---|---|---|---|
| `agent-integration -> memory-context` | Not explicitly listed by V3 | Normal baseline edge and normal Cargo dependency | SUPERSEDED |
| `memory-compiler -> memory-storage` | Legacy normal edge | Unregistered in baseline and undeclared in Cargo | SUPERSEDED |
| `memory-runtime -> memory-storage` | Legacy normal edge | Unregistered in baseline and undeclared in Cargo | SUPERSEDED |

### D.5.1 `agent-integration -> memory-context`

Freeze decision three permits the use of validated context boundaries from `memory-context`.

The normal dependency already exists.

This appendix no longer classifies this edge as a conflict awaiting an Owner decision.

The dependency does not authorize bypassing the `memory-runtime` authority boundary or directly accessing SQLite.

### D.5.2 `memory-compiler -> memory-storage`

This dependency does not exist at the current commit.

The Compiler dependency list in freeze decision three, line 197, does not include `memory-storage`.

The historical appendix entry must not be presented as current fact or used to reintroduce the dependency.

### D.5.3 `memory-runtime -> memory-storage`

The migration landed in:

`9f3f3e8ae7`

Commit title:

`refactor(memory-runtime): depend on memory-store instead of memory-storage (#2621) (#2643)`

At the current commit:

- `memory-runtime -> memory-store` is normal.
- `memory-runtime -> memory-storage` is no longer registered.
- `memory-runtime/Cargo.toml` does not declare `memory-storage`.

The original legacy blind spot has therefore disappeared and no longer requires an Owner decision.

### D.5.4 Non-Conflict Item: `memory-compiler -> memory-event-store-sqlite`

This edge is not counted among the 16 conflicts.

Freeze decision three explicitly requires its removal. The existing `DEP-ADAPTER-02` ratchet remains in force.

Do not:

- Delete the ratchet.
- Re-register this dependency as a normal production dependency.
- Interpret unrelated development-test dependencies as production permission for this edge.

## D.6 Baseline and Mirror Differences

Current reproducible measurement baseline:

`release/2026-12-09 @ e79da3c732b4161564c0b482b62dc3da96e72ef7` (historical reference: `origin/main @ 40afc35eb83761aa0f64dac893198bb064542a49`)

Measured values (`rules_version=4`, `known_violations=0`):

- 38 normal
- 0 optional
- 19 dev

This appendix does not modify these values or `crate_layers.json`.

Historical layer-label differences between the Chinese and English freeze matrices must be resolved against the complete dependency list in freeze decision three. This appendix must not independently rewrite matrix layer assignments.

This change only reconciles historical Appendix D descriptions with current facts. It does not change the normative dependency requirements of freeze decision three.

## D.7 `check_crate_dag.py` (PR #2303, Closed) — Not Landed

- Source: `origin/feat/m20-crate-dag-check @ 3b01660fa7`, `scripts/check_crate_dag.py`, 1527 lines.
- Measured on `origin/main @ c70edbf8e6`: `actual=32 expected=32 unexpected=4 missing=13 layer_violations=0`, exit 1. The 13 `MISSING_EDGE` entries are group A (1) plus group B (12); the 4 `UNEXPECTED_EDGE` entries are the three group C conflicts plus the optional `memory-compiler -> memory-event-store-sqlite`.
- Decision: **do not land**. The script re-walks `cargo metadata` and hard-codes the V3 matrix as a second implementation with no ratchet or baseline concept. Even reduced to print-only with exit 0, it would publish a verdict on "is V3 implemented yet" that duplicates the group B registration duty of `check_crate_layering.py`, adding a permanently red report to every PR for no gate value. Its analysis is preserved here; take the implementation back from that branch if it is ever needed, but do not run it as a second gate beside `check_crate_layering.py`.

<!-- BEGIN #3116-V3-CLAUSE-DISPOSITION-LEDGER -->
## #3116 Bilingual Alignment & Clause Disposition Ledger (`V3-CL-01` .. `V3-CL-13`)

### Bilingual Authority & Fail-Closed Conflict Arbitration
- **Normative SSOT**: `13-engineering-decisions/architecture-freeze-v3-contract.en.md` (`canonical_status: Canonical`, `normative_status: Normative`, `decision_status: Under-Review`, `modification_status: Pending-Reapproval`, `approval_applicability: Not-Applicable-To-Current-Version`, `usage_status: Active`).
- **Informative Mirror**: `13-engineering-decisions/architecture-freeze-v3-contract.md` (`canonical_status: Non-Canonical`, `normative_status: Informative`, `decision_status: Under-Review`, `modification_status: Pending-Reapproval`, `approval_applicability: Not-Applicable-To-Current-Version`, `usage_status: Active`).
- **Fail-Closed Arbitration Rule**: Measured on `origin/release/2026-12-20` (`cd84910d7818f7a6f4a1b071615864a873e807ad`), the pre-reconciliation baseline is `.md` **1,792L** (1,200 non-blank, 592 blank) vs `.en.md` **1,146L** (771 non-blank, 375 blank) — an exact **+646L** structural delta (**+429** non-blank + **+217** blank lines), with **0** divergent `OD-*`/`BR-*`/`NT-*`/`RT-*`/`V3-CL-*` IDs. In any ambiguity, translation discrepancy, or coverage gap, `.en.md` MUST prevail as the sole Normative SSOT. `.en.md` MUST NOT be downgraded to `Informative`; unpromoted legacy Chinese draft wording not incorporated into `.en.md` is retired under `RETIRE_AS_SUPERSEDED`.
- **Parity Gaps Closed in This Revision (`#3116`)**: (1) Reconciled `§6` metadata contradiction (`verification_status: "Verified"` for document/metadata consistency vs `Pending` runtime tests/gates); (2) promoted exact identifier `ARCHITECTURE_REVIEW_FREEZE` (`LIFTED`) to `§5`; (3) promoted `verified_generation` to `§3 #2181` (`BR-02b`) and Appendix A `BR-02b`; (4) promoted `InputParity`, `PhaseParity`, `IdentityParity`, `EffectParity` to `§3 #2186` (`NT-07/NT-08`) and Appendix B `NT-08`.

### 1-to-1 Clause Disposition Ledger

| Clause ID | Topic | EN Range (Lines) | ZH Range (Lines) | Delta (L / Non-Blank) | Disposition | Arbitration & Notes |
| --- | --- | --- | --- | --- | --- | --- |
| `V3-CL-01` | Sources & Approval Provenance | `1–61` (61L) | `1–58` (58L) | `-3L` / `-5 nb` | `INFORMATIVE_ONLY` | Provenance metadata only; authoritative status defers to `document_metadata`. |
| `V3-CL-02` | Scope, Authority & Phase 1/2 Applicability | `62–91` (30L) | `59–98` (40L) | `+10L` / `+7 nb` | `PROMOTE_TO_EN_SSOT` | Enforces Phase 1/2 boundary; ZH `§1.4` prose expansion is `INFORMATIVE_ONLY`. |
| `V3-CL-03` | Owner Sign-Off Decisions `OD-01..OD-04` | `92–147` (56L) | `99–153` (55L) | `-1L` / `0 nb` | `PROMOTE_TO_EN_SSOT` | Exact non-blank parity (`33 nb` each) for `OD-01..OD-04`. |
| `V3-CL-04` | `#2180` Workspace DAG & Single `SqliteUnitOfWork` | `148–219` (72L) | `154–230` (77L) | `+5L` / `+3 nb` | `PROMOTE_TO_EN_SSOT` | Bound to `.en.md` `§3 #2180`; ZH `验收门禁` recap is `INFORMATIVE_ONLY`. |
| `V3-CL-05` | `#2181` D Fence Authority & `BR-02`/`BR-02b` + Known Debt | `220–382` (163L) | `231–393` (163L) | `0L` / `+2 nb` | `PROMOTE_TO_EN_SSOT` | `verified_generation` promoted to EN `BR-02b`; Known Debt 1-to-1 aligned. |
| `V3-CL-06` | `#2182` Two-Stage Forget (`T1/T2`), `L1-L4` & Lexical Fallback | `383–456` (74L) | `394–504` (111L) | `+37L` / `+20 nb` | `PROMOTE_TO_EN_SSOT` | Verbose ZH step formatting (`+17` blank, `+20 nb`) is `INFORMATIVE_ONLY`. |
| `V3-CL-07` | `#2183` Projection Stages, `ThinkingView` & Two-Layer Prompt/Wire | `457–565` (109L) | `505–673` (169L) | `+60L` / `+40 nb` | `PROMOTE_TO_EN_SSOT` | Verbose ZH sub-tables/bullets (`+20` blank, `+40 nb`) are `INFORMATIVE_ONLY`. |
| `V3-CL-08` | `#2184` Calibration Suite & `[pending empirical calibration]` | `566–610` (45L) | `674–723` (50L) | `+5L` / `+3 nb` | `PROMOTE_TO_EN_SSOT` | Explicit `[pending empirical calibration]` markers governed by `.en.md` `§3 #2184`. |
| `V3-CL-09` | `#2185` Temporal Semantics, `FactRevision -> ClaimRevision` & CAS/Lease | `611–648` (38L) | `724–787` (64L) | `+26L` / `+15 nb` | `PROMOTE_TO_EN_SSOT` | Verbose ZH phrasing (`+11` blank, `+15 nb`) is `INFORMATIVE_ONLY`. |
| `V3-CL-10` | `#2186` BMCP Phase 1 Read-Only, `BR-05`/`BR-05b` & `NT-07`/`NT-08` | `649–747` (99L) | `788–913` (126L) | `+27L` / `+20 nb` | `PROMOTE_TO_EN_SSOT` | `InputParity`/`PhaseParity`/`IdentityParity`/`EffectParity` promoted to EN `NT-08`. |
| `V3-CL-11` | `RT-01..RT-20`, Post-Unfreeze Hard Constraints & Verification Status | `748–808` (61L) | `914–1055` (142L) | `+81L` / `+57 nb` | `PROMOTE_TO_EN_SSOT` | `ARCHITECTURE_REVIEW_FREEZE` promoted to EN `§5`; `§6` metadata contradiction fixed. |
| `V3-CL-12` | Appendices A/B/C (`BR-01..07`, `NT-01..10`, `#2206`) | `809–932` (124L) | `1056–1578` (523L) | `+399L` / `+267 nb` | `PROMOTE_TO_EN_SSOT` | `61.8%` of total delta: expanded ZH commentary on identical IDs (`BR-01..07`, `NT-01..10`, `#2206`) is `INFORMATIVE_ONLY`; `verified_generation` & 4 `NT-08` parity names promoted to EN. |
| `V3-CL-13` | Appendix D Dependency Matrix Reconciliation & Retired `check_crate_dag.py` | `933–1146` (214L) | `1579–1792` (214L) | `0L` / `0 nb` | `INFORMATIVE_ONLY` / `RETIRE_AS_SUPERSEDED` | Exact line/non-blank parity (`214L`, `143 nb` each); unpromoted legacy draft phrasing retired under `RETIRE_AS_SUPERSEDED`. |
| **Total** | **All 13 Clauses (Pre-Reconciliation Baseline)** | **`1–1146` (1,146L)** | **`1–1792` (1,792L)** | **`+646L` / `+429 nb` (`+217` blank)** | **100% Accounted** | **100% of 646L delta reconciled; `0` missing normative IDs.** |
<!-- END #3116-V3-CLAUSE-DISPOSITION-LEDGER -->
