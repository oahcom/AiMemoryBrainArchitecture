---
document_metadata:
  steward: "user-authorized operator (delegated by account owner)"
  domain: consistency-recovery
  role: design-specification
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Pending Owner review"
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "research_reports/ARCH_FREEZE_2180_2186_V3.md"
        - "OWNER_RULING_20261201.md"
        - "OWNER_SESSION_RULING_20261202_B.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Plan only. Repository state facts were measured at origin/main 97f68978b7 in this session; no RT gate is claimed passed and no implementation or conformance evidence is claimed."
    usage_status: Active
    modification_status: Unchanged
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "M20 V3 execution backlog: RT-01..RT-20 dependency DAG, work items, acceptance commands, milestones and calibration placeholders"
    canonical_scope_id: null
    canonical_scope_keywords:
      - m20-v3
      - execution-backlog
      - rt-gates
      - dependency-dag
      - calibration-placeholders
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# M20-V3-BACKLOG: an executable backlog for the frozen V3 contract

Status: CANDIDATE

**Baseline**: `origin/main @ 97f68978b7` (measured head when this file was written). **Environment**: Windows PowerShell; WSL and `bash.exe` are out of bounds. **Nature**: planning document. It contains **no paste-ready Rust implementation** — only symbol names, contract criteria and acceptance commands. It **claims no `RT` gate as passed**.

**Authoritative inputs**: `research_reports/ARCH_FREEZE_2180_2186_V3.md` (`OD-01..04`, `BR-01..07`, `NT-01..10`, `RT-01..RT-20`), `OWNER_RULING_20261201.md`, `OWNER_SESSION_RULING_20261202_B.md` (including the 18:10 amendment).

---

## 0. Execution rules

### 0.1 Frozen principles

1. `OD-01..OD-04` are not reopened and the `#2180..#2186` responsibility boundaries are not changed.
2. A local projection never substitutes for D Authority; the four cursor/epoch domains are never merged, compared, max-combined or default-synthesized.
3. No external index, vector store or cache may bypass the single physical `brain.sqlite` and `SqliteUnitOfWork`.
4. Until `SC-04..18` and `TAB-G1..G5` are all cleared, FTS5 stays **non-production by default**: offline shadow evaluation only, never returning results and never participating in admission.
5. Every numeric parameter stays `[to be calibrated]`; none may be presented as a measured default.
6. The existence of an integration test file is **not** evidence that any `RT` passes.

### 0.2 Status vocabulary

| Status | Meaning |
|---|---|
| `Pending` | No reviewed implementation yet |
| `runnable verification` | Code, test entry point and fixtures exist so the acceptance command can run |
| `Blocked` | A declared prerequisite work item is incomplete |
| `NOT_AVAILABLE` | The infrastructure or evidence needed for proof is absent |

No `RT` is pre-assigned `Passed`.

### 0.3 Single-step change constraints

1. One work item = one independently reviewable PR; never bundle several `RT` gates into a PR that cannot be reverted alone.
2. The diff cap counts added, modified and deleted lines in absolute value; exceeding it forces a split, never a generated file or compressed formatting.
3. Uniform rollback: **revert the single PR and keep the previous work item's artifacts**.
4. `crates/`, `.github/`, `scripts/` and `baseline` are not modified (this lane is documentation only).

---

## 1. Dependency DAG and waves

### 1.1 Wave graph

```text
W0  base isolation      RT-19 · RT-20a (dependency-matrix baseline)     no prerequisite
W1  domain and evidence RT-05 · RT-04 · RT-06                            W0
W2  tx and index safety RT-01 · RT-02 · RT-03 · RT-07                    W1
W3  forget and context  RT-08 · RT-12 · RT-13 · RT-14                    W1,W2
W4  cache and BMCP      RT-09 · RT-10 · RT-11 · RT-15 · RT-16 · RT-17 · RT-18   W2,W3
W5  system acceptance   RT-20b (stress/DAG/crash recovery)              all of W1..W4 runnable
```

`RT-20` splits into two different kinds of work: dependency-matrix governance (startable in W0) and system-level stress acceptance (W5). Merging them would let a missing stress run hold the machine-checkable matrix hostage indefinitely.

### 1.2 Wave assignment

| Wave | RT | Main deliverable |
|---|---|---|
| W0 | `RT-19`, `RT-20a` | compiler de-SQLite-ization; 14-crate dependency-matrix baseline |
| W1 | `RT-05`, `RT-04`, `RT-06` | unique domain types; sealed evidence; epoch-advance invalidation |
| W2 | `RT-01`, `RT-02`, `RT-03`, `RT-07` | single UoW with 7 ports; FTS under D Authority; concurrent fail-closed; single watermark conversion |
| W3 | `RT-08`, `RT-12`, `RT-13`, `RT-14` | four Region stages; T1/T2 split; physical-erasure audit |
| W4 | `RT-09`, `RT-10`, `RT-11`, `RT-15`, `RT-16`, `RT-17`, `RT-18` | ThinkingView; CachePolicy; BMCP identity/authorization/taint/parity |
| W5 | `RT-20b` | all 14 crates plus `brain-bench` dependency and concurrency acceptance |

### 1.3 Blocking edges

| Prerequisite | Successor | Reason |
|---|---|---|
| `RT-19` | `RT-20b` | the compiler must leave the SQLite dependency the frozen DAG does not contain |
| `RT-05` | `RT-04` | evidence field ownership must be fixed before sealing |
| `RT-05` | `RT-01` | fences inside the transaction need the single domain type |
| `RT-05` | `RT-07` | removing duplicate definitions precedes the watermark conversion |
| `RT-04` | `RT-01` | without checked evidence construction the single-tx authority check has no input |
| `RT-01` | `RT-02` | FTS writes must join the shared `ActiveWriteTx` |
| `RT-01` | `RT-03` | concurrent fail-closed depends on one commit boundary |
| `RT-07` | `RT-03` | index consistency decisions must preserve gap/unknown |
| `RT-06` | `RT-03` | concurrent stale-evidence rejection needs one epoch semantics |
| `RT-01` | `RT-12` | T1 must land inside the correct transaction boundary |
| `RT-03` | `RT-12` | "fail-closed immediately after commit" depends on the concurrency semantics |
| `RT-12` | `RT-13` | T2 retry builds on T1 completion semantics |
| `RT-13` | `RT-14` | erasure evidence must separate logical from physical completion |
| `RT-08` | `RT-09`, `RT-10`, `RT-11` | wrong stage semantics invalidates cache and read-back semantics |
| `RT-09` | `RT-17` | one content-trust model first, then taint has a carrier |
| `RT-15` | `RT-16`, `RT-18` | identity derivation is the only input to authorization and catalog Authz |
| `RT-16` | `RT-17` | the trusted-read boundary must constrain both authorization and taint |
| `RT-17` | `RT-18` | the tool output contract must carry provenance and taint |

### 1.4 Parallelizable work

Parallel design or construction is allowed without crossing the edges above: `RT-19` with `RT-20a`; review of `RT-04` with `RT-05`; `RT-08` with `RT-12`; `RT-14` audit format with `RT-13` retry policy; `RT-15` identity derivation with `RT-08` stage structure; `RT-18` parity design with `RT-17` taint-tracing design.

Parallel means separately reviewable, **not** that a successor `RT` may be declared runnable early.

---

## 2. Work items

Fixed fields: goal / crates and symbols / acceptance command / diff cap / prerequisite / rollback. Test files marked `[to create]` do not exist at this baseline and are part of that work item's deliverable.

### 2.1 W0 base isolation

| Field | W-RT-19a |
|---|---|
| Goal | Remove `rusqlite`, the optional SQLite adapters and `default = ["sqlite"]` from `memory-compiler` |
| Crates / symbols | `memory-compiler`: `Cargo.toml` `default`, `sqlite` feature, `rusqlite`, `memory-event-store-sqlite`, `memory-storage-sqlite`; `final_publication_gate` re-routed through ports |
| Acceptance | `cargo clippy -p memory-compiler --all-targets -- -D warnings`; `cargo test -p memory-compiler --lib`; `powershell -NoProfile -Command "Select-String -Path crates/memory-compiler/Cargo.toml -Pattern 'rusqlite|memory-event-store-sqlite|memory-storage-sqlite|default *= *\[.sqlite.\]'"` expecting zero hits |
| Diff cap | 120 lines |
| Prerequisite | none |
| Rollback | revert the single PR and keep the previous work item's artifacts |

Criteria: no direct SQLite dependency; no default `sqlite` feature; the 8 `AdmissionStore` table DDLs move to `memory-event-store-sqlite`; the business gate `final_publication_gate` stays but only via ports; no existing compiler behavior may be silently dropped (the `feature_matrix` test must state what is kept and what is removed).

| Field | W-RT-20a |
|---|---|
| Goal | Turn the frozen 14-crate (plus `brain-bench`) DAG into a machine-checked dependency matrix with cycle detection |
| Crates / symbols | workspace `Cargo.toml`; `crates/*/Cargo.toml`; `benchmarks/brain-bench`; dependency direction of `memory-context`, `memory-runtime`, `agent-integration`, `bmcp-server`, `brain-cli` |
| Acceptance | `cargo metadata --format-version 1 --no-deps > "%TEMP%\opencode\meta.json"` then compare against the expected edge set with `[to create] scripts/ci/check_dependency_dag.ps1`; `cargo clippy --workspace --all-targets -- -D warnings` |
| Diff cap | 180 lines (matrix and checker only, no code moves) |
| Prerequisite | none (`RT-19` gates `RT-20b`, not this item) |
| Rollback | revert the single PR and keep the previous work item's artifacts |

Criteria: every edge is explicit (`A -> B`); no workspace-wide optional feature may silently restore a forbidden dependency; `brain-bench` becomes a workspace member; `memory-context` must not depend on SQLite adapters; deviations are listed as `expected` versus `current` so they are public before migration.

### 2.2 W1 domain types and evidence authority

| Field | W-RT-05a |
|---|---|
| Goal | Make `PermissionEpoch`, `ForgetFenceCursor`, `CanonicalCommitCursor`, `LifecycleEventCursor` and `CanonicalFenceTargetKind` unique to `memory-domain` |
| Crates / symbols | `memory-domain` (sole owner); `memory-runtime`, `memory-authorization`, `memory-event-store-sqlite`, `memory-storage-sqlite` (import only); current duplicate sites are in section 8 |
| Acceptance | `cargo test -p memory-domain --lib`; `cargo clippy -p memory-runtime -p memory-authorization -p memory-event-store-sqlite -p memory-storage-sqlite -- -D warnings`; PowerShell duplicate scan `Get-ChildItem crates -Recurse -Filter *.rs \| Select-String -Pattern "pub struct (PermissionEpoch\|ForgetFenceCursor\|CanonicalCommitCursor\|LifecycleEventCursor)\b\|pub enum CanonicalFenceTargetKind"` expecting one hit per type |
| Diff cap | 220 lines |
| Prerequisite | none |
| Rollback | revert the single PR and keep the previous work item's artifacts |

Criteria: each of the five types exists exactly once; no cross-domain comparison, `max`/`default` synthesis or implicit `From<u64>`; an index `generation` never stands in for `CanonicalCommitCursor`; cross principal/tenant/scope replay uses its own domain identifier.

| Field | W-RT-04a |
|---|---|
| Goal | Security evidence can only be constructed and verified through checked authority paths |
| Crates / symbols | `AuthorizationEvidence` (`memory-authorization`), `ForgetFenceEvidence`/`CommitEvidence` (`memory-store`), `VerifiedReadAuthority::verify` (`memory-runtime`), `DAuthorityPort` (`memory-event-store`) |
| Acceptance | `cargo test -p memory-authorization --lib`; `cargo test -p memory-runtime --lib`; `cargo test -p memory-store --test facade_contract`; PowerShell `Select-String -Path crates/*/src/*.rs -Pattern "AuthorityProvider\|new_unchecked\|impl From<u64>"` expecting zero hits (the `AuthorityProvider: Sealed` trap must be deleted) |
| Diff cap | 200 lines |
| Prerequisite | `W-RT-05a` |
| Rollback | revert the single PR and keep the previous work item's artifacts |

Criteria: evidence fields private; **no** `#[derive(Deserialize)]` and `Serialize` forbidden by default; `verify` checks all seven dimensions `Principal`/`Tenant`/`Scope`/`Operation`/`PermissionEpoch`/`ForgetFence`/`CanonicalCommit`; any mismatch, staleness or unknown field fails closed; evidence cannot be rebuilt from a generation, digest or bare `u64`.

| Field | W-RT-06a |
|---|---|
| Goal | A `PermissionEpoch` advance is the single explicit boundary that invalidates old permission evidence |
| Crates / symbols | `PermissionEpoch` (`memory-domain`), `VerifiedReadAuthority` (`memory-runtime`), `epoch_registry`/`delegation_validity` (`memory-authorization`) |
| Acceptance | `cargo test -p memory-authorization --test epoch_monotonic_authorization`; `cargo test -p memory-runtime --lib`; new negative case `[to create] memory-runtime/tests/epoch_advance_invalidates_evidence.rs` |
| Diff cap | 160 lines |
| Prerequisite | `W-RT-05a`, `W-RT-04a` |
| Rollback | revert the single PR and keep the previous work item's artifacts |

Criteria: after an epoch advance no old evidence may authorize; a cached old generation never substitutes for the current epoch; failing to read the current authoritative epoch fails closed; the epoch is never compared against any cursor.

### 2.3 W2 single UoW and index safety

| Field | W-RT-01a |
|---|---|
| Goal | D Fence, storage projection, canonical mutation and index invalidation collapse into one `&mut ActiveWriteTx`; `memory-event-store` gains the 7 ports |
| Crates / symbols | `memory-event-store`: `EventAcceptancePort`, `DAuthorityPort`, `CanonicalCommitPort`, `CompileOutboxPort`, `AdmissionLedgerPort`, `PublicationDecisionPort`, `GidDecisionPort`; `memory-event-store-sqlite`: `AuthoritativeForgetFence`, `SqliteUnitOfWork`, `ActiveWriteTx`; `memory-storage-sqlite`: `StorageFenceProjection` |
| Acceptance | `cargo test -p memory-event-store --test trait_guarantees`; `cargo test -p memory-event-store-sqlite --test forget_fence_real_schema`; `cargo test -p memory-storage-sqlite --test sc_physical_evidence`; PowerShell transaction scan `Select-String -Path crates/memory-event-store-sqlite/src/*.rs,crates/memory-storage-sqlite/src/*.rs -Pattern "transaction_with_behavior\|Connection::open"` allowed only in the `SqliteUnitOfWork` implementation file |
| Diff cap | 300 lines |
| Prerequisite | `W-RT-05a`, `W-RT-04a` |
| Rollback | revert the single PR and keep the previous work item's artifacts |

Criteria: fixed order validate, write D Fence, sync projection, mutate canonical, record index invalidation, COMMIT; one physical `brain.sqlite`; `memory-event-store-sqlite -> memory-storage-sqlite` shares only `SqliteUnitOfWork`; no second connection, no nested transaction, no separate commit; `StorageFenceProjection <= AuthorityFence`; any intermediate failure rolls back every participating table.

| Field | W-RT-02a |
|---|---|
| Goal | Remove the path where FTS5 decides its own write permission from the local projection |
| Crates / symbols | `memory-storage-sqlite`: `upsert_fts5_entry`, `advance_fts5_watermark`, `rebuild_fts5_index`, `erase_and_reindex`, `is_fenced`; `memory-event-store-sqlite`: `DAuthorityPort` |
| Acceptance | `cargo test -p memory-storage-sqlite --test sc_fts5_erasure`; `cargo test -p memory-storage-sqlite --test fts5_erasure_consistency`; PowerShell scan showing no `transaction_with_behavior` inside those four functions and `is_fenced` reading only an authoritative snapshot |
| Diff cap | 200 lines |
| Prerequisite | `W-RT-01a`, `W-RT-04a` |
| Rollback | revert the single PR and keep the previous work item's artifacts |

Criteria: FTS writes use the current D authority; the local projection is read-only observation and never authorizes a write alone; no write transaction bypasses `ActiveWriteTx`; FTS5 remains non-production by default.

| Field | W-RT-03a |
|---|---|
| Goal | Fail-closed, zero split-brain boundary across concurrent Forget, Read and Index |
| Crates / symbols | `VerifiedReadAuthority`, `ActiveWriteTx`, `StorageFenceProjection`, `IndexWatermark`; the fence read path in `memory-event-store-sqlite` |
| Acceptance | `cargo test -p memory-event-store-sqlite --test resilience`; `cargo test -p bmcp-server --test rt_scenarios`; new concurrency fixture `[to create] memory-storage-sqlite/tests/concurrent_forget_read_index.rs` |
| Diff cap | 240 lines |
| Prerequisite | `W-RT-01a`, `W-RT-06a`, `W-RT-07a` |
| Rollback | revert the single PR and keep the previous work item's artifacts |

Criteria: no successful result may return forgotten content under concurrency; no old content may be republished; uncertain authority state fails closed; conflicts leave auditable evidence.

| Field | W-RT-07a |
|---|---|
| Goal | Split persisted and runtime watermarks into two types with one faithful conversion |
| Crates / symbols | `memory-storage::IndexWatermark` (persisted, unique); `memory-runtime::DerivedIndexWatermark` (runtime); `VerifiedReadAuthority` |
| Acceptance | `cargo test -p memory-runtime --lib`; `cargo test -p memory-storage-sqlite --lib`; PowerShell duplicate scan for `pub struct IndexWatermark` expecting one hit |
| Diff cap | 180 lines |
| Prerequisite | `W-RT-05a`, `W-RT-04a` |
| Rollback | revert the single PR and keep the previous work item's artifacts |

Criteria: one auditable pure conversion; `verified_generation` never fabricated; `has_gap` never defaulted to `false`; unknown/gap preserved verbatim; the `AuthorityProvider: Sealed` alternative authority path is deleted.

### 2.4 W3 context lifecycle and Forget

| Field | W-RT-08a |
|---|---|
| Goal | Establish the four-stage enum, the legacy serde reverse mapping and localized Region promotion |
| Crates / symbols | `memory-context`: `Stage0Full`, `Stage1Compressed`, `Stage2Pointer`, `Stage3Offloaded`, `promote`/`demote`/`classify`, `RegionDigest`, `new_entity_or_symbol_jump` |
| Acceptance | `cargo test -p memory-context --lib`; `cargo test -p memory-context --test content_hash_integrity`; new mapping case `[to create] memory-context/tests/stage_legacy_serde_mapping.rs` |
| Diff cap | 220 lines |
| Prerequisite | none |
| Rollback | revert the single PR and keep the previous work item's artifacts |

Criteria: `Stage0Full -> Stage1Compressed -> Stage2Pointer -> Stage3Offloaded`; `promote` is `Stage3 -> Stage0`, `demote` is `Stage0 -> Stage3`; legacy mapping fixed as old `S0 -> Stage3Offloaded`, `S1 -> Stage2Pointer`, `S2 -> Stage1Compressed`, `S3 -> Stage0Full`; localized promotion never resets unrelated regions; multi-turn User/Assistant ordering is unchanged by stage changes.

| Field | W-RT-12a |
|---|---|
| Goal | Fully decouple T1 online logical suppression from physical erasure |
| Crates / symbols | `AuthoritativeForgetFence`, `StorageFenceProjection`, `SqliteUnitOfWork`, durable cleanup-task table |
| Acceptance | `cargo test -p memory-storage-sqlite --test sc_physical_evidence`; `cargo test -p memory-event-store-sqlite --test forget_fence_real_schema`; new `[to create] memory-storage-sqlite/tests/t1_does_not_wait_for_vacuum.rs` |
| Diff cap | 220 lines |
| Prerequisite | `W-RT-01a`, `W-RT-03a` |
| Rollback | revert the single PR and keep the previous work item's artifacts |

Criteria: T1 completes at the authoritative fence plus projection commit; it waits for neither `VACUUM` nor a checkpoint, does not close all connections and does not wait for background erasure; immediately after commit the old authorization and index evidence are unusable. The millisecond target is `[to be calibrated]`.

| Field | W-RT-13a |
|---|---|
| Goal | An independent, interruptible, retryable T2 physical-erasure worker |
| Crates / symbols | T2 worker; FTS5 `'delete'`/`rebuild` call sites; `PRAGMA secure_delete` and the FTS5 `'secure-delete'` runtime version check |
| Acceptance | `cargo test -p memory-storage-sqlite --test sc_physical_evidence`; `cargo test -p memory-event-store-sqlite --test resilience`; new `[to create] memory-storage-sqlite/tests/t2_retry_under_long_reader.rs` |
| Diff cap | 260 lines |
| Prerequisite | `W-RT-12a` |
| Rollback | revert the single PR and keep the previous work item's artifacts |

Criteria: never claim physical erasure while a long reader blocks; retry cleanly; a retry never resurrects data the fence forbids; T2 never blocks T1; T1 completion time is not equated with physical-erasure completion.

| Field | W-RT-14a |
|---|---|
| Goal | Independent physical-erasure evidence for the main database, WAL, SHM, Journal and Backup |
| Crates / symbols | erasure-state record table; backup and snapshot purge audit; canary zero-hit proof bit |
| Acceptance | `cargo test -p memory-storage-sqlite --test sc_physical_evidence`; `cargo test -p memory-storage-sqlite --test sc18_backup_restore_profile`; audit script `[to create] scripts/ci/check_erasure_artifact_states.ps1` |
| Diff cap | 220 lines |
| Prerequisite | `W-RT-13a` |
| Rollback | revert the single PR and keep the previous work item's artifacts |

Criteria: five artifact classes recorded and audited independently; a deleted database row is never proof that every physical medium was purged; plaintext SQLite may claim at most `L3`.

### 2.5 W4 cache, ThinkingView and BMCP

| Field | W-RT-09a |
|---|---|
| Goal | Isolate Host Thinking read-back from historical Assistant text with sound digest invalidation |
| Crates / symbols | `memory-context`: `ThinkingView`, `ViewId`, `ViewRef`, `ViewLifecycle`, `HostMessageAnchor`, `BodyAlias`, `CacheBreakpoint`; the `memory-runtime` read boundary |
| Acceptance | `cargo test -p memory-context --lib`; `cargo test -p memory-runtime --lib`; new `[to create] memory-context/tests/thinking_readback_isolation.rs` |
| Diff cap | 200 lines |
| Prerequisite | `W-RT-08a` |
| Rollback | revert the single PR and keep the previous work item's artifacts |

Criteria: `HostMessageAnchor` is locator and audit only, never authoritative body; `BodyAlias` reads re-verify D Fence and Permission Epoch; `ThinkingWindow.k` is separate from `RetentionPolicy`; `CacheBreakpoint` is structured metadata (`provider`/`model`/`prefix_digest`/`schema_digest`/`cache_policy`) and never a fake chat message; no silent truncation.

| Field | W-RT-10a |
|---|---|
| Goal | `Balanced` default plus the five semantic-equivalence invariants across the three policies |
| Crates / symbols | `CachePolicy::{HighCache, Balanced, LowCache}`; cache execution path; projection threshold entry |
| Acceptance | `cargo test -p memory-context --lib`; `cargo test -p memory-runtime --lib`; new `[to create] memory-context/tests/cache_policy_semantic_equivalence.rs` |
| Diff cap | 220 lines |
| Prerequisite | `W-RT-08a`, `W-RT-09a` |
| Rollback | revert the single PR and keep the previous work item's artifacts |

Criteria: all three policies agree on Authorization, Forget Visibility, Canonical Data, Conversation Ordering and Trust/Taint; security gates never trade off for recall or cache hit rate; provider cache thresholds live in Adapter Capability tables, not global constants.

| Field | W-RT-11a |
|---|---|
| Goal | High-Cache tail rotation removes whole `ConversationTurn` units |
| Crates / symbols | `ConversationTurn`, `ToolCall`, `ToolResult`, tail rotation entry |
| Acceptance | `cargo test -p memory-context --lib`; new `[to create] memory-context/tests/high_cache_turn_rotation.rs` |
| Diff cap | 160 lines |
| Prerequisite | `W-RT-08a`, `W-RT-10a` |
| Rollback | revert the single PR and keep the previous work item's artifacts |

Criteria: a single turn is never split; `ToolCall`/`ToolResult` stay paired; a budget change never reorders history; no silent truncation to fit the cap.

| Field | W-RT-15a |
|---|---|
| Goal | Caller identity is decided solely by `AuthenticatedCaller` derived from `TransportContext` |
| Crates / symbols | `bmcp-server`: `TransportContext`, `CallerAuthenticator`, `AuthenticatedCaller`; `bmcp-protocol` `params.principal_id` as plain data only |
| Acceptance | `cargo test -p bmcp-server --test rt_scenarios`; `cargo test -p bmcp-server --test tool_dispatch`; new `[to create] bmcp-server/tests/caller_identity_from_transport.rs` |
| Diff cap | 220 lines |
| Prerequisite | `W-RT-05a`, `W-RT-04a` |
| Rollback | revert the single PR and keep the previous work item's artifacts |

Criteria: `AuthenticatedCaller` fields private and derived only from a trusted `TransportContext` (HTTP / mTLS / controlled stdio process identity); `params.principal_id` and client namespace fields never establish identity and never override `AuthenticatedCaller`; missing identity or failed derivation rejects the call.

| Field | W-RT-16a |
|---|---|
| Goal | The Search/Read authorization boundary fails closed for unauthorized cross-tenant principals |
| Crates / symbols | `AuthenticatedCaller`, authorization decision, `VerifiedReadAuthority`, `tenant`/`scope`/`principal` |
| Acceptance | `cargo test -p bmcp-server --test rt_scenarios`; `cargo test -p memory-authorization --lib`; new `[to create] bmcp-server/tests/cross_tenant_denied.rs` |
| Diff cap | 180 lines |
| Prerequisite | `W-RT-15a`, `W-RT-06a` |
| Rollback | revert the single PR and keep the previous work item's artifacts |

Criteria: unauthorized cross-tenant requests fail closed; authorization is never derived from client parameters; a denied request returns no partial content; a missing authorization context never falls back to a default principal.

| Field | W-RT-17a |
|---|---|
| Goal | `Untrusted` taint propagates irreversibly through Search, Read, Compression and Projection |
| Crates / symbols | `ProvenanceRecord`, `ContentTrust`, `TaintSet` (`untrusted_source`/`derived_from_untrusted`); the `memory-runtime` read pipeline; `memory-context` compression and projection |
| Acceptance | `cargo test -p memory-runtime --lib`; `cargo test -p memory-context --lib`; `cargo test -p bmcp-server --test rt_scenarios`; new `[to create] memory-context/tests/taint_survives_compression.rs` |
| Diff cap | 240 lines |
| Prerequisite | `W-RT-04a`, `W-RT-09a`, `W-RT-15a` |
| Rollback | revert the single PR and keep the previous work item's artifacts |

Criteria: both `memory.search_candidates` and `memory.read_verified` attach `ProvenanceRecord`, `ContentTrust` and `TaintSet`; compression, summarization, projection, caching and agent hops never clear taint; an undeterminable source never raises the trust level.

| Field | W-RT-18a |
|---|---|
| Goal | A single `tool_catalog.rs` drives `tools/list`, `tools/call` dispatch and Authz, with 8+ parity checks |
| Crates / symbols | `bmcp-server`: `tool_catalog.rs`, `ToolDescriptor` (`ToolIdentity`/`InputSchema`/`OutputSchema`/`RequiredCapability`/`RequiredPrincipalClass`/`RequiredScope`/`AllowedPhase`/`ExecutionHandler`/`OutputTaintPolicy`); `Phase 1` exposes only `ProtocolDiagnostics` and the two `MemoryRead` tools |
| Acceptance | `cargo test -p bmcp-server --test protocol_parity`; `cargo test -p bmcp-server --test tool_dispatch`; parity script `[to create] scripts/ci/check_tool_catalog_parity.ps1` |
| Diff cap | 260 lines |
| Prerequisite | `W-RT-15a`, `W-RT-16a`, `W-RT-17a` |
| Rollback | revert the single PR and keep the previous work item's artifacts |

Criteria: at least eight checks — `Schema<->Dispatch`, `Catalog<->Authz`, `OutputSchema<->ActualReturn`, `InputParity`, `PhaseParity`, `IdentityParity`, `EffectParity`, unknown/unauthorized tool deny; `tools/list` visibility never substitutes for `tools/call` runtime re-authorization; CI never silently skips a parity step.

### 2.6 W5 system acceptance

| Field | W-RT-20b |
|---|---|
| Goal | All 14 crates (plus `brain-bench`) dependency graph, concurrency stress and crash recovery pass CI |
| Crates / symbols | `benchmarks/brain-bench` scenario set (concurrent Forget+Read/Index, multi-tenant scan, oversized scope, long-reader WAL growth, T1/T2 latency, crash recovery, idempotent retry) |
| Acceptance | `cargo metadata --format-version 1 --no-deps` plus `[to create] scripts/ci/check_dependency_dag.ps1`; `cargo clippy --workspace --all-targets -- -D warnings`; `cargo test --workspace --all-targets`; `cargo run -p brain-bench --release -- [to be calibrated] scenario list` |
| Diff cap | 300 lines (scenarios and criteria, no implementation changes) |
| Prerequisite | `W-RT-19a`, `W-RT-20a` and all of W1..W4 at runnable verification |
| Rollback | revert the single PR and keep the previous work item's artifacts |

Criteria: the dependency graph matches the frozen matrix edge by edge; no scenario proves production safety by bypassing `memory-runtime`; a benchmark launch is not a completed long run.

---

## 3. Milestones

Milestones are cut by deliverable capability, not by PR count or line count. The wording is always **runnable verification**, never "passed".

### M1 domain structure and dependency isolation

Contains `W-RT-19a`, `W-RT-20a`, `W-RT-05a`, `W-RT-04a`, `W-RT-06a`.

| RT | What is **runnable verification** at the end |
|---|---|
| `RT-04` | Evidence rejects deserialization and unchecked construction (negative cases green) |
| `RT-05` | Five types unique; cross-domain replay rejected |
| `RT-06` | An epoch advance invalidates old evidence |
| `RT-19` | compiler SQLite dependency scan returns nothing and clippy passes |
| `RT-20` (partial) | Dependency matrix and workspace structure checks execute |

M1 does **not** prove transaction atomicity, concurrency safety or physical erasure.

### M2 authoritative transactions and index consistency

Contains `W-RT-01a`, `W-RT-02a`, `W-RT-03a`, `W-RT-07a`.

| RT | Runnable verification |
|---|---|
| `RT-01` | Single UoW, 7 ports, multi-table rollback and commit order |
| `RT-02` | FTS writes constrained by D Authority |
| `RT-03` | Concurrent Forget/Read/Index fail closed |
| `RT-07` | Single watermark conversion preserves gap/unknown |

M2 does **not** prove full consistency under power loss, process crash or multi-process scheduling.

### M3 lifecycle, Forget and context

Contains `W-RT-08a`, `W-RT-12a`, `W-RT-13a`, `W-RT-14a`, `W-RT-09a`, `W-RT-10a`, `W-RT-11a`.

| RT | Runnable verification |
|---|---|
| `RT-08` | Stage mapping, legacy compatibility, stable ordering, localized promotion |
| `RT-09` | Thinking read-back isolation and digest invalidation |
| `RT-10` | Three policies, five equivalences |
| `RT-11` | Whole-turn rotation and tool pairing |
| `RT-12` | T1 does not wait for physical erasure |
| `RT-13` | T2 long-reader blocking and retry |
| `RT-14` | Five artifact classes audited independently |

M3 does **not** prove that real disk media, filesystem snapshots and backup systems were physically purged.

### M4 BMCP trusted reads and system integration

Contains `W-RT-15a`, `W-RT-16a`, `W-RT-17a`, `W-RT-18a`, `W-RT-20b`.

| RT | Runnable verification |
|---|---|
| `RT-15` | `TransportContext` identity derivation and parameter ignoring |
| `RT-16` | Cross-tenant denial |
| `RT-17` | Taint preserved across the whole path |
| `RT-18` | Catalog and 8+ parity checks |
| `RT-20` (complete) | DAG, concurrency stress and crash-recovery records in place |

At the end of M4, fault injection, crash recovery and long-run benchmark results must still be recorded separately; **ordinary CI cannot stand in for them**.

---

## 4. What this round cannot prove

The properties below cannot be proven by `cargo test` or static review alone; their `RT` status this round can only be `NOT_AVAILABLE` or `Pending`.

| RT | Unprovable property | Required verification | Required infrastructure |
|---|---|---|---|
| `RT-01` | Atomic rollback of every participating table when any step crashes | Staged fault injection, process kill, post-restart database inspection | Disposable SQLite directory, injection points, independent process driver |
| `RT-02` | D Authority and FTS writes always agree under contention | Forget/FTS contention and interruption injection | Concurrent workers, transaction-contention fixtures |
| `RT-03` | No split-brain under threads and processes | High-concurrency randomized scheduling plus fault injection | Multi-process stress environment, reproducible seeds |
| `RT-12` | Real online latency meets the millisecond target | Latency measurement on production-scale data | Performance host, controlled load, `[to be calibrated]` target |
| `RT-13` | Retry works under long reads, checkpoints and worker kills | Long-read lock holding plus worker kill/restart | Independent processes and lock contention |
| `RT-14` | Every physical medium and backup copy is purged | Real filesystem and backup restore inspection | Separate backup environment, filesystem audit tooling |
| `RT-20` | Correct under long-running concurrency and resource exhaustion | Multi-round long runs, resource exhaustion, monitored archival | Dedicated stress host, datasets, monitoring and result archive |

Partially provable boundaries that must be recorded separately:

- `RT-04` can prove API unreachability with compile-fail tests, but "cross-process evidence cannot be forged" needs runtime attack tests.
- `RT-05`/`RT-06` need principal/tenant/scope combination matrices and persisted-evidence replay facilities.
- `RT-07` needs property-based tests proving gap/unknown never degrades over time.
- `RT-08`/`RT-11` need long-dialogue random stage transforms and tool-turn stress generators.
- `RT-10` needs fixed datasets and repeatable benchmarks; every value is `[to be calibrated]`.
- `RT-15`/`RT-16`/`RT-17` need multi-transport attack tests and concurrent identity switching.
- `RT-18` needs negative CI: deliberately drift parity and verify CI must fail.

Every unprovable property must record: environment version, data scale, injection location, execution count, actual observation, uncovered scenarios, and log plus raw result files. Missing key evidence keeps the status at `Pending` / `NOT_AVAILABLE`.

---

## 5. `[to be calibrated]` parameters and no-hardcoding list

### 5.1 Numeric parameters (all `[to be calibrated]`)

| Parameter | RT | What must be measured | Constraint |
|---|---|---|---|
| T1 suppression latency target | `RT-12` | Online suppression latency distribution | Never substitute `VACUUM` time |
| T2 retry interval / count / concurrency | `RT-13` | Retry budget and lock contention under long readers | Three separate measurements |
| checkpoint policy | `RT-13`, `RT-14` | WAL cleanup impact on readers and writers | T1 never waits for it |
| fallback scan bytes / versions / tokens / candidates / timeout | `RT-02` | `Lexical Fallback` budget | All five are hard caps |
| watermark advance frequency | `RT-07` | Persisted-to-runtime sync cost | — |
| Region promotion thresholds / `ProjectionThresholds` | `RT-08` | Compression and read cost | — |
| `ThinkingWindow.k` / View lifecycle budget | `RT-09` | Lifecycle and reclamation cost | Separate from `RetentionPolicy` |
| three-policy budgets / provider cache thresholds | `RT-10` | Memory, latency, tokens, cache capacity | Thresholds belong to Adapter Capability tables |
| High-Cache tail budget | `RT-11` | Retained turn budget | Whole turns only |
| Prompt/Wire two-layer capacity budget | `RT-09`, `RT-10` | Serialization capacity | Over budget triggers replanning or fail-closed |
| Search candidate cap / Read content cap | `RT-15`, `RT-16`, `RT-17` | Return budget | — |
| concurrency scale / benchmark data scale / significance bounds | `RT-03`, `RT-20` | Stress and statistics | — |

### 5.2 Behavioral assumptions that must not be hardcoded

| Assumption | RT | Correct behavior |
|---|---|---|
| The projection always equals the authoritative fence | `RT-01`, `RT-02` | Only `<=` is allowed |
| `generation` can stand for every cursor | `RT-05`, `RT-07` | Distinct domain types |
| Missing gap information means no gap | `RT-07` | Preserve unknown |
| Deserialized evidence is inherently trusted | `RT-04` | Re-verify through the authority path |
| Forget completion means physical file erasure | `RT-12`, `RT-14` | Separate T1/T2 |
| T1 may wait for a checkpoint | `RT-12` | Forbidden |
| FTS5 is production-usable by default | `RT-02` | Default `Lexical Fallback` |
| Old Assistant text is Host Thinking | `RT-09` | Isolate |
| `CacheBreakpoint` is a chat message | `RT-09` | Structured metadata |
| `params.principal_id` authenticates the caller | `RT-15` | Trust only `TransportContext` |
| Compression may clear taint | `RT-17` | Irreversible propagation |
| An unknown tool may use default dispatch | `RT-18` | Deny |
| Missing security evidence permits continuation | `RT-03`, `RT-16` | Fail closed |

---

## 6. FTS5 non-production default and Phase 2 external vector store

### 6.1 FTS5 non-production default

Until `SC-04..18` and `TAB-G1..G5` are all satisfied, production retrieval always uses `Lexical Fallback`; FTS5 is offline shadow evaluation only, never returning results and never participating in admission.

| Checkpoint | Machine-checkable requirement | RT |
|---|---|---|
| Production return disabled | Production retrieval never consumes FTS5 results | `RT-02` |
| Production admission disabled | FTS5 never participates in admission decisions | `RT-02` |
| Shadow only | Shadow results never enter the real return path | `RT-02` |
| Writes bound to D authority | FTS writes depend on current authority | `RT-01`, `RT-02` |
| Bounded fallback | All five caps present | `RT-02` |
| Security filtering | Scope/Lifecycle/Fence/Epoch all filtered | `RT-02`, `RT-03` |
| Deterministic ordering | Same input and snapshot give stable order | `RT-02` |
| Re-verify before return | Authority snapshot re-verified before returning | `RT-02`, `RT-03` |

Commands (for construction acceptance; anything absent from the repository is marked `[to create]`):

```powershell
powershell -NoProfile -Command "Select-String -Path crates/memory-storage-sqlite/src/*.rs -Pattern 'upsert_fts5_entry|rebuild_fts5_index|erase_and_reindex|search_fts5'"
powershell -NoProfile -Command "Get-ChildItem crates -Recurse -Filter *.rs | Select-String -Pattern 'fts5_search|search_fts5'"
```

`Lexical Fallback` fixed contract: bounded scan, Scope filter, Lifecycle filter, Fence filter, Epoch filter, deterministic ordering, and authority-snapshot re-verification before returning. Any failure means refusing to return unverified content.

### 6.2 Phase 2 external vector store

The current `SqliteVectorIndex` state (self-started transactions in `vector_index.rs`, its own `vector_forget_fences` table) is **debt to be governed**, not a reason to add a second authority. Phase 1 checkpoints:

- `brain.sqlite` is the only physical authority database;
- the vector index owns no Forget authority;
- no separate `vector_forget_fences` may become a second fence source;
- index invalidation is recorded inside the unified transaction boundary;
- vector results never bypass Scope/Lifecycle/Fence/Epoch validation.

Phase 2 admission checkpoints: unique authority / external index updates have auditable post-transaction state / external watermarks never fabricate `verified_generation` / external results re-verify D authority before return / taint preserved / T1 and T2 separately auditable / an unavailable external index never endangers authoritative data / rebuild from authoritative data only, never resurrecting forgotten data.

Machine checks:

```powershell
powershell -NoProfile -Command "Get-ChildItem crates -Recurse -Filter *.rs | Select-String -Pattern 'vector_forget_fences'"
powershell -NoProfile -Command "Get-ChildItem crates -Recurse -Filter *.rs | Select-String -Pattern 'transaction_with_behavior'"
cargo metadata --format-version 1 --no-deps
```

These commands only surface offending entry points; they are **not** Phase 2 admission evidence. Phase 2 wiring, deployment, migration, recovery and performance evaluation are out of scope this round.

---

## 7. First three work items

The three are not prerequisites of each other and may run sequentially or in parallel worktrees.

1. **`W-RT-19a` (P0)**: `rusqlite` plus `default = ["sqlite"]` are measured present; the item depends on no D Authority, fence, UoW or FTS5 work; the change is confined to `memory-compiler/Cargo.toml` and the dependency usage surface; it compiles, tests and reverts independently.
2. **`W-RT-08a` (P0)**: the four-stage enum and legacy mapping are internal to `memory-context`; their absence is measured; no SQLite transaction, BMCP identity or FTS5 dependency; it gives `RT-09`/`RT-10`/`RT-11` a stable base. This item builds stage semantics and compatibility structure only and does not pre-implement cache policy.
3. **`W-RT-20a` (P0)**: dependency-direction deviations and the missing `brain-bench` are measured; inventorying the matrix waits on no business implementation; it can publish a machine-readable expected graph early and expose downstream blocking edges. This item fixes the matrix and checking method only and **must not invent dependency edges beyond the frozen matrix**.

---

## 8. Measured baseline appendix (2026-12-02)

The facts below were measured at `origin/main @ 97f68978b7` while translating the contract into work items, so reviewers can re-check directly.

| # | Fact | Location | Gate |
|---|---|---|---|
| 1 | `rusqlite 0.43` (optional) plus two optional SQLite adapters plus `default = ["sqlite"]` | `crates/memory-compiler/Cargo.toml` | `RT-19` |
| 2 | `upsert_fts5_entry`/`advance_fts5_watermark`/`rebuild_fts5_index`/`erase_and_reindex` each start `transaction_with_behavior(Immediate)`; `is_fenced` reads the local projection (`memory-storage-sqlite/src/lib.rs:174`) | `crates/memory-storage-sqlite/src/fts5.rs:116/216/300/402` | `RT-02`, `BR-01` |
| 3 | `vector_index.rs` starts its own transactions at 229/333/564/628 and keeps a separate `vector_forget_fences` table | `crates/memory-storage-sqlite/src/vector_index.rs` | `#2206` addendum, `RT-02` |
| 4 | `memory-event-store` exposes one trait `EventStore` (`accept`/`status`/`replay`) and no 7 ports | `crates/memory-event-store/src/lib.rs` | `BR-07`, `RT-01` |
| 5 | `D_AUTHORITY_ISSUER: &str = "D"` with bare-string issuer comparisons (252/299/427/574/640…) | `crates/memory-event-store-sqlite/src/authoritative_fence.rs:58` | `BR-02`, `RT-04` |
| 6 | `brain-cli` ships `restore-authoritative`, which writes `issuer: D_AUTHORITY_ISSUER` itself | `crates/brain-cli/src/main.rs:522/1251/1306/1881` | `BR-02` |
| 7 | `authoritative_fence.rs` exists **three times**: event-store-sqlite (issuer column), storage-sqlite (`AuthoritativeCanonicalFence` with no issuer field), memory-compiler (forwarding adapter) | each crate's `src/authoritative_fence.rs` | `RT-01`, `RT-05` |
| 8 | `CanonicalFenceTargetKind` defined twice | `memory-event-store-sqlite/src/authoritative_fence.rs:77`, `memory-storage-sqlite/src/authoritative_fence.rs:6` | `RT-05` |
| 9 | `observe_fence`/`install_fence` self-increment `fence_generation` and `protocol_sequence`; `final_publication_gate` self-increments inside the same SQLite serialization domain | `crates/memory-compiler/src/admission.rs:901/913/927-931/952/1018` | `#2181`, `RT-01` |
| 10 | The four cursors live in runtime (21/25/27) and `PermissionEpoch(u64)` in authorization (176), none in `memory-domain` | `memory-runtime/src/lib.rs`, `memory-authorization/src/lib.rs:176` | `RT-05` |
| 11 | `IndexWatermark` defined twice; `DerivedIndexWatermark` in runtime; `AuthorityProvider: Sealed` still present | `memory-storage/src/lib.rs:30`, `memory-storage-sqlite/src/fts5.rs:10`, `memory-runtime/src/verified_read.rs:62/167/194` | `RT-07`, `BR-02` |
| 12 | Measured dependency deviations: `bmcp-server` depends only on `bmcp-protocol`; `memory-runtime` only on `memory-authorization`; `agent-integration` not on `memory-runtime`; `memory-context` depends back on three SQLite/store crates; `brain-cli` depends on `memory-compiler`; no `benchmarks/brain-bench` member | each `Cargo.toml` | `RT-20` |
| 13 | `Stage0Full`/`Stage3Offloaded` do not exist in `memory-context` | `crates/memory-context/src` | `RT-08` (and the 09/10/11 prerequisite) |
| 14 | About 80 integration test files exist (including `sc_fts5_erasure`, `sc_physical_evidence`, `forget_fence_real_schema`, `resilience`, `sc_restore_anti_rollback`, `rt_scenarios`) | `crates/*/tests/` | Runnable-verification entry points only, **not** a pass |

The core deviation in item 12: the frozen matrix says `memory-context` depends only on `memory-domain`, yet it depends back on the SQLite layer; `bmcp-server` and `memory-runtime` have a far smaller dependency surface than the frozen definition; `agent-integration` is not wired to `memory-runtime`. `RT-20a` exists to publish these deviations, not to fix them in passing.

---

## 9. Definition of done

Before final governance acceptance, all of the following must hold:

1. `RT-01..RT-20` each have an independent work item and a traceable PR.
2. Every work item has explicit acceptance commands that run directly under Windows PowerShell.
3. Every `RT` security invariant has a matching negative test, not only a happy path.
4. No unexplained cross-domain conversion; no second Forget Authority; no index write that bypasses the UoW.
5. T1/T2 completion is independently auditable; plaintext SQLite never claims `L4`.
6. FTS5 stays non-production by default until a separate admission review.
7. `CachePolicy` and every numeric parameter have measured justification.
8. BMCP identity, authorization, provenance, content trust and taint form a closed loop.
9. The 14-crate DAG and `brain-bench` have machine-verifiable dependency checks.
10. Fault injection, crash recovery and long-run benchmark gaps each have their own result record.

**Ruling principle**: structural completion is not a security proof; a runnable test is not a passing test; a passing test is not production admission; T1 completion is not T2 physical erasure. This document is not a claim that any `RT` passes.
