---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: NOT_ASSIGNED
      decision_date: "2026-12-03"
      approved_version:
        scheme: content-hash
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-988/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-03"
      last_verification_note: "The authoring input and recorded cargo checks are documented, but calibration sampling remains insufficient and independent verification has not been established."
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
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "AID-2026-988"
      - "NT-10"
      - "concurrency benchmark"
      - "offline calibration"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# 任务：在 `benchmarks/brain-bench` 交付 #2184 离线校准套件的第一批代码（可通过 cargo check 的完整文件）

仓库 `oahcom/AiMemoryBrainArchitecture`，基线 `origin/main @ 8ab8ba8761c179ddcda6f73235b659998bb94773`。Owner 已批准 V3 并解除冻结（`ARCH_FREEZE_2180_2186_V3.md`，`V3_APPROVED_EXECUTION_UNLOCKED`），本批只做 #2184 的 `NT-10` 并发压测与校准骨架，**不修改任何 `crates/` 生产代码**，也不得声称任何 `[待实测校准]` 参数已定值。

## V3 对 #2184 的硬约束（原文要点）

- 结构、指标与硬安全不变量已冻结；运行期数值参数一律保留 `[待实测校准]`：`Ephemeral vs K-turn` 默认值、`ThinkingWindow.k`、`ProjectionThresholds`、检索/上下文/token 预算、候选上限、超时、P95 延迟、T1/T2 SLA、Provider 缓存阈值、显著性/样本量。
- `NT-10`：`benchmarks/brain-bench` 必须覆盖「并发 Forget+Read / 并发 Forget+Index / 多租户扫描 / 超大 Scope / 长读事务+WAL 增长 / T1 在线延迟 / T2 物理清理延迟 / 断电或崩溃恢复 / 幂等重试」；**不得**用绕过 `memory-runtime` 的方式证明生产安全。
- 相关验收门：`RT-08`（多轮 User/Assistant 顺序在 Region Stage 变化下不变）、`RT-10`（High/Balanced/Low-Cache 五条语义等价不变量）、`RT-11`（High-Cache 尾部轮转以整 `ConversationTurn` 为单位，不拆 `ToolCall`/`ToolResult`）、`RT-12`（T1 在线 Forget 不等待 `VACUUM` 或全局连接关闭）、`RT-17`（Untrusted 污点跨 Search/Read/Compression/Projection 保持）、`RT-20`（14 crate + bench 依赖图与并发压力检查过 CI）。

## 现有 `benchmarks/brain-bench`

```toml
# Cargo.toml
[package]
name = "brain-bench"
version = "0.1.0"
edition = "2021"
license = "UNLICENSED"
publish = false

[dev-dependencies]
bmcp-server = { path = "../../crates/bmcp-server" }
memory-compiler = { path = "../../crates/memory-compiler" }
memory-domain = { path = "../../crates/memory-domain" }
memory-storage-sqlite = { path = "../../crates/memory-storage-sqlite" }
memory-store = { path = "../../crates/memory-store" }
criterion = "0.5"

[[bench]]
name = "core"
harness = false
```

`src/lib.rs` 目前只有 crate 文档注释；`benches/core.rs` 已有 237 行的既有基准（见下面的 API 摘要，里面有全文）。

## 真实 API 摘要（唯一可信来源，禁止臆造签名）

# API digest — `benchmarks/brain-bench` calibration/concurrency crate

Worktree: `D:\code\_lcs\pilla14` · repo `oahcom/AiMemoryBrainArchitecture` · branch `docs/agent-integration-pillar-a-alignment` · head `1f6cb4118`.

All paths below are relative to the worktree root. **Verify every "DOES NOT EXIST" claim before designing around it** — several names in the task brief are not in the tree.

---

## 0. Reality check up front (read this before anything else)

| Name in brief | Status |
|---|---|
| `Memory`, `MemoryVersion`, `MemoryLifecycle`, `ScopeRef`, `ScopeKind`, `OpaqueId` | exist in `memory-domain` |
| `PermissionEpoch` | **NOT in `memory-domain`** — `memory-authorization/src/lib.rs:175`, re-exported by `memory-runtime` (`lib.rs:18`) |
| `ForgetFenceCursor`, `CanonicalCommitCursor`, `LifecycleEventCursor` | **NOT in `memory-domain`** — `memory-runtime/src/lib.rs:21-27` (plain `pub struct X(pub u64)`) |
| `CanonicalFenceTargetKind` | **two independent copies**: `memory-storage-sqlite/src/authoritative_fence.rs:6` and `memory-event-store-sqlite/src/authoritative_fence.rs:77` (not shared) |
| `ForgetFenceEvidence`, `CommitEvidence` | **DO NOT EXIST** anywhere in `crates/**` (grep-verified) |
| `SqliteUnitOfWork`, `ActiveWriteTx` | **DO NOT EXIST** anywhere in `crates/**` (grep-verified). `SqliteMemoryStorage.connection` is **private**; there is no transaction/UoW handle exposed. |
| `DAuthorityPort` | **DOES NOT EXIST** as a trait. The D-authority surface is `AuthoritativeForgetFence` (`memory-event-store-sqlite`) + `apply_authoritative_forget_fence` (`memory-storage-sqlite`). |
| `Stage` / `Stage0..Stage3` | **actual names**: `ProjectionStage::{S0,S1,S2,S3}` (`memory-context/src/orthogonal/memory_projection.rs:11`) |
| `Region`, `Recovery` (in memory-context) | **DO NOT EXIST** in `memory-context`. Closest: `ContextTier::{P0..P3}` (`memory-context/src/lib.rs:63`), `RecoveryProfile`/`RecoveryReport` (`memory-storage-sqlite/src/crash_recovery_profile.rs`, re-exported at `lib.rs:4378`) |

Dev-deps of the bench today (`benchmarks/brain-bench/Cargo.toml:8-14`): `bmcp-server`, `memory-compiler`, `memory-domain`, `memory-storage-sqlite`, `memory-store`, `criterion = "0.5"`. **`memory-storage`, `memory-runtime`, `memory-authorization`, `memory-context`, `rusqlite` are NOT available** — adding any of them is a `Cargo.toml` edit (allowed, but then the digest's "dev-deps already include" claim is stale).

Threading fact (derived, not stated in code): `rusqlite::Connection` is `Send + !Sync`, therefore `SqliteMemoryStorage` and `MemoryStore<SqliteMemoryStorage>` are `Send + !Sync`. Concurrency = one handle per thread, or `Arc<Mutex<…>>`; never `Arc<…>` shared by reference.

---

## 1. `crates/memory-domain/src/**` — public store-facing types

File `crates/memory-domain/src/lib.rs` unless noted. No `#[non_exhaustive]`, no builders, **no `Default` impls for any of these** (all fields public; construct with struct literals).

```rust
// memory-domain/src/lib.rs:26
#[derive(serde::Serialize, serde::Deserialize, Clone, Debug, Eq, Hash, Ord, PartialEq, PartialOrd)]
pub struct OpaqueId(String);                 // field PRIVATE

// :29  — the only constructor; empty ⇒ Err(DomainError::EmptyId)
pub fn new(value: impl Into<String>) -> Result<Self, DomainError>;
// :37
pub fn as_str(&self) -> &str;

// :43 — non-exhaustive by convention only (no #[non_exhaustive]); 30 variants, e.g.
// EmptyId, EmptyRequiredField(&'static str), InvalidVersionNumber, InvalidParent,
// StaleVersion, CrossScopeReference, MissingOutcomeEvidence, ConflictingIdempotencyPayload,
// MissingClaimRevision, MissingFactEvidence, MissingFactProvenance, MissingAuthorizationDecision,
// MissingRevisionReason, MissingIdentityLineage, IncompleteProvenanceLineage,
// InvalidRelationEndpoint, UnregisteredRelationType, DuplicateRelationType, InvalidMergeState,
// DuplicateClaimRevisionRef, UnknownClaimRevision, InvalidCanonicalCommitField(&'static str),
// ReinstatementRequiresAppend, ReinstatementRequiresNewProvenance
pub enum DomainError { /* … */ }

// :95 — all fields public
#[derive(serde::Serialize, serde::Deserialize, Clone, Debug, Eq, PartialEq)]
pub struct ScopeRef {
    pub scope_id: OpaqueId,
    pub scope_kind: ScopeKind,
    pub namespace_key: String,     // must be non-empty (validate)
}

// :102
pub enum ScopeKind { User, Project, Agent, AgentInstance, Task, Session, Environment, System }

// :113
impl ScopeRef { pub fn validate(&self) -> Result<(), DomainError>; }   // only checks namespace_key

// :436 — MemoryVersion (a.k.a. `memory_store::MemoryRevision`)
#[derive(serde::Serialize, serde::Deserialize, Clone, Debug, Eq, PartialEq)]
pub struct MemoryVersion {
    pub memory_version_id: OpaqueId,
    pub memory_id: OpaqueId,
    pub version_number: u64,          // 0 ⇒ InvalidVersionNumber
    pub parent_version_id: Option<OpaqueId>,
    pub created_at: String,
    pub author_kind: String,
    pub change_reason: String,        // non-empty required by validate()
    pub claims: Vec<Claim>,
    pub entity_refs: Vec<OpaqueId>,
    pub relation_refs: Vec<OpaqueId>,
    pub source_refs: Vec<OpaqueId>,
    pub provenance_refs: Vec<OpaqueId>,
    pub content_digest: String,       // non-empty required
    pub schema_version: String,       // non-empty required
}
// :191 (impl block above) / :453
impl MemoryVersion {
    pub fn validate(&self) -> Result<(), DomainError>;                          // :191
    pub fn validate_successor(&self, current: &MemoryVersion) -> Result<(), DomainError>; // :453
}

// :469 — Memory aggregate
#[derive(serde::Serialize, serde::Deserialize, Clone, Debug, Eq, PartialEq)]
pub struct Memory {
    pub memory_id: OpaqueId,
    pub memory_kind: String,          // non-empty
    pub scope_refs: Vec<ScopeRef>,    // non-empty
    pub current_version_id: Option<OpaqueId>,
    pub lifecycle_state: MemoryLifecycle,
    pub retention_class: String,      // non-empty
    pub sensitivity: String,          // non-empty
    pub created_at: String,           // non-empty
    pub updated_at: String,           // non-empty
}
// :167
impl Memory { pub fn validate(&self) -> Result<(), DomainError>; }

// :482
pub enum MemoryLifecycle { Candidate, Consolidated, Active, Superseded, Archived, Forgotten }

// :514 / :519 / :525 — free functions the storage layer uses for visibility
pub fn scopes_intersect(left: &[ScopeRef], right: &[ScopeRef]) -> bool;
pub fn scope_set_contains_all(container: &[ScopeRef], required: &[ScopeRef]) -> bool;
pub fn validate_cross_scope_reference(
    source_scopes: &[ScopeRef], target_scopes: &[ScopeRef], explicitly_shared: bool,
) -> Result<(), DomainError>;
```

`Claim` (`:267`) is needed only if the bench wants claim-level filtering; it has `claim_id, subject_ref, predicate, object_value, polarity, epistemic_status, temporal_ref, asserted_at, scope_refs, qualifiers, evidence_refs` (all public). A ready-made literal lives at `memory-store/tests/forget_e2e.rs:51-64`.

Cursors/epoch (NOT domain):

```rust
// memory-runtime/src/lib.rs:18
pub use memory_authorization::PermissionEpoch;

// memory-authorization/src/lib.rs:174
#[derive(Clone, Copy, Debug, Eq, Ord, PartialEq, PartialOrd)]
pub struct PermissionEpoch(u64);                 // field PRIVATE
impl PermissionEpoch {
    pub const fn new(value: u64) -> Self;        // :178 — infallible
    pub const fn value(self) -> u64;             // :182
}

// memory-runtime/src/lib.rs:20-27 — four distinct tuple structs, deliberately
// non-interchangeable (see the `compile_fail` doctests at :3-8 and :8-20)
pub struct CanonicalCommitCursor(pub u64);
pub struct AggregateRevision(pub u64);
pub struct LifecycleEventCursor(pub u64);
pub struct ForgetFenceCursor(pub u64);
```

---

## 2. `crates/memory-store/src/**` — `MemoryStore` facade

```rust
// memory-store/src/lib.rs:21
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum MemoryStoreError {
    InvalidDomain(memory_domain::DomainError),
    Storage(memory_storage::StorageError),
    MemoryIdentityMismatch,
}

// :33
pub type MemoryRevision = MemoryVersion;

// :35 — NO derives at all: not Clone, not Debug, not Default. Fields public.
pub struct RevisionWrite {
    pub memory_id: OpaqueId,
    pub expected_current_version: Option<OpaqueId>,
    pub revision: MemoryRevision,
    pub idempotency_key: String,
    pub request_digest: String,
}

// :43
pub struct MemoryStore<S: MemoryStorage> { storage: S }   // field PRIVATE

impl<S: MemoryStorage> MemoryStore<S> {
    pub fn new(storage: S) -> Self;                    // :48
    pub fn into_storage(self) -> S;                    // :52 — consumes the facade
    pub fn create_memory(&mut self, memory: Memory, scope: &[ScopeRef]) -> Result<(), MemoryStoreError>;            // :56
    pub fn read_current(&self, memory_id: &OpaqueId, scope: &[ScopeRef]) -> Result<Option<MemoryRevision>, MemoryStoreError>; // :67
    pub fn read_memory(&self, memory_id: &OpaqueId, scope: &[ScopeRef]) -> Result<Option<Memory>, MemoryStoreError>;          // :76
    pub fn read_revision(&self, memory_id: &OpaqueId, revision_id: &OpaqueId, scope: &[ScopeRef])
        -> Result<Option<MemoryRevision>, MemoryStoreError>;                                                     // :85
    pub fn write_revision(&mut self, write: RevisionWrite, scope: &[ScopeRef])
        -> Result<CommitReceipt, MemoryStoreError>;                                                              // :95
    pub fn prepare_version(&mut self, request: PrepareRequest, scope: &[ScopeRef])
        -> Result<PreparedCommitReceipt, MemoryStoreError>;                                                      // :129
    pub fn publish_prepared(&mut self, publication_id: &str, expected_current_version: Option<OpaqueId>, scope: &[ScopeRef])
        -> Result<CommitReceipt, MemoryStoreError>;                                                              // :145
    pub fn publication_state(&self, publication_id: &str, scope: &[ScopeRef])
        -> Result<Option<PublicationState>, MemoryStoreError>;                                                   // :163
    pub fn resolve_idempotency(&self, key: &str, request_digest: &str, scope: &[ScopeRef])
        -> Result<Option<CommitReceipt>, MemoryStoreError>;                                                      // :172
    pub fn forget_memory(&mut self, memory_id: &OpaqueId, reason_digest: &str, scope: &[ScopeRef]) -> Result<i64, MemoryStoreError>;  // :190
    pub fn forget_version(&mut self, memory_id: &OpaqueId, version_id: &OpaqueId, reason_digest: &str, scope: &[ScopeRef])
        -> Result<i64, MemoryStoreError>;                                                                        // :203
}
```

Notes that matter for a bench:
- The facade has **no `list_changes`**, no `commit_version`. `list_changes` exists only on the `MemoryStorage` port (`memory-storage/src/lib.rs:167`), reachable only by adding `memory-storage` as a dep and using `SqliteMemoryStorage` directly (or `store.into_storage()` and give up the facade).
- Every write takes `&mut self`; every read takes `&self`. `MemoryStore` is not `Clone`, not `Default`.
- `validate_scope` (`:217`) rejects an empty slice with `InvalidDomain(EmptyRequiredField("scope"))` before touching storage.
- `write_revision` returns `MemoryIdentityMismatch` if `write.memory_id != write.revision.memory_id`, before storage.
- `forget_memory` doc (`:184-189`): `reason_digest` is opaque, repeat calls return the **original** fence sequence (idempotent), and a forgotten memory reads as `Ok(None)` — deliberately not an error.
- `create_memory` is `Result<(), _>`; the first `write_revision` sets `current_version_id`.

Port types the facade moves around (`crates/memory-storage/src/lib.rs`):

```rust
// :7
#[derive(serde::Serialize, serde::Deserialize, Clone, Debug, Eq, PartialEq)]
pub enum StorageError {
    NotFoundOrNotVisible, StaleVersion, IdempotencyConflict, VersionImmutable, InvalidReference,
    ScopeMismatch, PermissionDenied, InvalidSchema, ProvenanceIncomplete, ContentDigestMismatch,
    HistoryUnavailable, TransactionUnavailable, PublicationStateConflict, Forgotten,
}

// :25 — all public, plain literal
pub struct CommitRequest {
    pub memory_id: OpaqueId,
    pub expected_current_version: Option<OpaqueId>,
    pub new_version: MemoryVersion,
    pub idempotency_key: String,
    pub request_digest: String,
}
// :34
pub struct CommitReceipt {
    pub memory_id: OpaqueId,
    pub resulting_version_id: OpaqueId,
    pub commit_sequence: CommitSequence,
    pub idempotency_key: String,
}
// :42
pub struct PrepareRequest {
    pub memory_id: OpaqueId,
    pub expected_current_version: Option<OpaqueId>,
    pub new_version: MemoryVersion,
    pub idempotency_key: String,
    pub request_digest: String,
    pub publication_id: String,
    pub generation: u64,
}
// :53
pub struct PreparedCommitReceipt {
    pub memory_id: OpaqueId, pub prepared_version_id: OpaqueId,
    pub publication_id: String, pub generation: u64, pub idempotency_key: String,
}
// :64
#[derive(…, Copy, Ord, PartialOrd)]
pub struct CommitSequence(pub u64);
// :69
pub enum PublicationState { PreparedHidden, Published, Suppressed }
// :76 / :83
pub struct ChangeRecord { pub commit_sequence: CommitSequence, pub memory_id: OpaqueId, pub version_id: OpaqueId }
pub struct ChangePage { pub records: Vec<ChangeRecord>, pub next_cursor: Option<CommitSequence> }

// :88 — the port
pub trait MemoryStorage {
    fn create_memory(&mut self, memory: Memory, scope: &[ScopeRef]) -> Result<(), StorageError>;
    fn read_current(&self, memory_id: &OpaqueId, scope: &[ScopeRef]) -> Result<Option<MemoryVersion>, StorageError>;
    fn read_memory(&self, memory_id: &OpaqueId, scope: &[ScopeRef]) -> Result<Option<Memory>, StorageError>;
    fn read_version(&self, memory_id: &OpaqueId, version_id: &OpaqueId, scope: &[ScopeRef]) -> Result<Option<MemoryVersion>, StorageError>;
    fn commit_version(&mut self, request: CommitRequest, scope: &[ScopeRef]) -> Result<CommitReceipt, StorageError>;
    fn prepare_version(&mut self, request: PrepareRequest, scope: &[ScopeRef]) -> Result<PreparedCommitReceipt, StorageError>;
    fn publish_prepared(&mut self, publication_id: &str, expected_current_version: Option<OpaqueId>, scope: &[ScopeRef]) -> Result<CommitReceipt, StorageError>;
    fn publication_state(&self, publication_id: &str, scope: &[ScopeRef]) -> Result<Option<PublicationState>, StorageError>;
    fn forget_memory(&mut self, memory_id: &OpaqueId, reason_digest: &str, scope: &[ScopeRef]) -> Result<i64, StorageError>;
    fn forget_version(&mut self, memory_id: &OpaqueId, version_id: &OpaqueId, reason_digest: &str, scope: &[ScopeRef]) -> Result<i64, StorageError>;
    fn list_changes(&self, after: Option<CommitSequence>, scope: &[ScopeRef], limit: usize) -> Result<ChangePage, StorageError>;
    fn resolve_idempotency(&self, idempotency_key: &str, request_digest: &str, scope: &[ScopeRef]) -> Result<Option<CommitReceipt>, StorageError>;
}
```

Also in the crate: `AuthorizedMemoryStore` / `AuthorizationContext` / `AuthorizedOutcome` / `AuthorizedStoreError` (`memory-store/src/lib.rs:5-7`, `src/authorized.rs`) and `ComposedMemoryStore` / `ComposedCommit` / `ComposedReceipt` / `ComposedView` / `CompositionError` (`:12-14`, `src/composition.rs`). Not needed unless the bench targets the auth path.

---

## 3. `crates/memory-storage-sqlite/src/**`

### 3.1 `SqliteMemoryStorage` — `lib.rs`

```rust
// lib.rs:44
pub struct SqliteMemoryStorage { connection: Connection }   // PRIVATE field, no accessor

impl SqliteMemoryStorage {
    pub fn open(path: impl AsRef<std::path::Path>) -> Result<Self, StorageError>;   // :49
    pub fn in_memory() -> Result<Self, StorageError>;                               // :68
    fn initialize(&self) -> Result<(), StorageError>;                               // :86 (private, called by both)
}
```

`open` sequence (`:49-66`) — this is the whole pragma profile, quoted exactly:
1. `Connection::open(path)` → `TransactionUnavailable` on failure
2. `busy_timeout(Duration::from_secs(5))`
3. `enable_wal(&connection)` (`:21-42`): `PRAGMA journal_mode = WAL;` retried on `DatabaseBusy|DatabaseLocked` for up to **5 s**, backoff 10 ms → 100 ms. (Reason: concurrent opens contend.)
4. `execute_batch("PRAGMA synchronous = FULL; PRAGMA foreign_keys = ON; PRAGMA busy_timeout = 5000;")`
5. `initialize()` → `init_fts5_schema` + one big `execute_batch` creating `memories`, `versions`, `idempotency`, `versions_memory_idx`, `commit_log`, `publication_preparations`, `publication_preparations_memory_idx`, `canonical_forget_fences`, `authoritative_canonical_fences`, `canonical_authority_watermarks` (with `INSERT OR IGNORE … VALUES (1,0,0)`).

Pinned pragma expectations (`lib.rs:2521-2546`): `journal_mode == "wal"`, `synchronous == 2` (FULL), `foreign_keys == 1`, `busy_timeout == 5000`.

**`in_memory()` deliberately does NOT set WAL or `busy_timeout` differently** — it sets the same `synchronous=FULL, foreign_keys=ON, busy_timeout=5000` batch but *no* `journal_mode` pragma (`:71-80`). In-memory DB = one `Connection`, no cross-connection concurrency. Any concurrency/isolation benchmark must use `open(path)`.

Schema fragments a benchmark author will trip over:
- visibility is enforced by `NOT EXISTS (SELECT 1 FROM canonical_forget_fences … UNION … authoritative_canonical_fences …)` inside `read_version_row` (`:241-299`) — i.e. forget is a **filter**, reads return `Ok(None)`, never `Err(Forgotten)`.
- `ensure_not_forgotten` (`:191-214`) is the **write**-path gate: memory fence, target version fence, and **parent** version fence each ⇒ `StorageError::Forgotten`.
- `is_fenced` (`:174`) and `next_fence_sequence` (`:216`, `COALESCE(MAX(fence_sequence),0)+1`).
- `recorded_at()` (`:233`) = `format!("{}.{:09}Z", secs, nanos)` — not RFC3339, just for internal rows.

### 3.2 No unit-of-work type

There is no `SqliteUnitOfWork`/`ActiveWriteTx`; the crate never exposes transactions. Internal writes use `self.connection.transaction_with_behavior(TransactionBehavior::Immediate)` (e.g. `fts5.rs:114`, `authoritative_fence.rs:151`). A benchmark that wants raw SQL must open its **own** `rusqlite::Connection::open(path)` (requires adding `rusqlite = { version = "0.43.0", features = ["bundled"] }` as a dev-dep **and** the same version as the adapters, else two `Connection` types).

Because `synchronous = FULL`, every `commit_version`/`forget_memory` is an fsync. That is the number a calibration bench measures.

### 3.3 `fts5.rs` — public API (all on `impl SqliteMemoryStorage`)

```rust
// fts5.rs:9
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct IndexWatermark {
    pub partition_id: String,
    pub generation: i64,
    pub applied_canonical_cursor: i64,
    pub applied_lifecycle_cursor: i64,
    pub schema_version: String,          // must equal "2" (const FTS_SCHEMA_VERSION, :7)
}
// :18 / :24 — `#[derive(Debug, Clone, Copy, PartialEq, Eq)]`, no serde
pub enum Fts5ConsistencyMode { Strict, NonStrict }
pub enum Fts5SearchCompleteness { Complete, Partial }
// :30 / :38 / :45 — `#[derive(Debug, Clone)]`
pub struct Fts5SearchRequest { pub partition_id: String, pub query: String, pub limit: usize, pub consistency: Fts5ConsistencyMode }
pub struct Fts5SearchHit { pub memory_id: String, pub version_id: String, pub content_text: String }
pub struct Fts5SearchResponse { pub hits: Vec<Fts5SearchHit>, pub completeness: Fts5SearchCompleteness }

impl SqliteMemoryStorage {
    pub fn init_fts5_schema(conn: &Connection) -> Result<(), StorageError>;                      // :52
    pub fn upsert_fts5_entry(&mut self, memory_id: &str, version_id: &str, content_text: &str,
                             scope: &[ScopeRef]) -> Result<(), StorageError>;                     // :105
    pub fn advance_fts5_watermark(&mut self, watermark: &IndexWatermark) -> Result<(), StorageError>; // :202
    pub fn fts5_watermark(&self, partition_id: &str) -> Result<Option<IndexWatermark>, StorageError>; // :263
    pub fn rebuild_fts5_index(&mut self, partition_id: &str, canonical_cursor: i64,
                              lifecycle_cursor: i64) -> Result<(), StorageError>;                 // :288
    pub fn erase_and_reindex(&mut self, memory_ids: &[OpaqueId]) -> Result<usize, StorageError>;  // :399
    pub fn fts5_indexed_match_count(&self, query: &str) -> Result<usize, StorageError>;           // :508
    pub fn search_fts5(&self, request: &Fts5SearchRequest, scope: &[ScopeRef])
        -> Result<Fts5SearchResponse, StorageError>;                                              // :520
}
```

Behaviour worth pinning in a bench:
- `upsert_fts5_entry` refuses fenced targets with `StorageError::Forgotten` (`:119-123`).
- `advance_fts5_watermark` rejects any regression in `generation` / canonical / lifecycle cursor with `StorageError::StaleVersion` (`:230-237`).
- `search_fts5` treats "no watermark row" or wrong `schema_version` as stale; **`Strict` mode returns `Err(StorageError::StaleVersion)`** (`:543-550`). `limit` is clamped to `1..=1000` (`:552`).
- FTS table is external-content (`content='fts5_documents'`), tokenizer `unicode61`; the old plain FTS table is dropped on init (`:63-73`).

### 3.4 `vector_index.rs` — standalone index (own connection, own file)

```rust
// :7 — 11 variants, no serde
pub enum VectorIndexError { Sqlite(String), CorruptedEntry(String), InvalidQuery(String), IndexGap,
    CommitLag, FenceLag, PermissionEpochMismatch, GenerationMismatch, ScopeMismatch, Forgotten }
// impl Display (:21), impl std::error::Error (:43), impl From<rusqlite::Error> (:45)

// :51 / :61 / :92 / :104 — all `#[derive(Clone, Debug, …, Serialize, Deserialize)]`
pub struct VectorWatermark { pub partition_id: String, pub applied_through: u64,
    pub applied_fence_cursor: u64, pub permission_epoch: u64, pub verified_generation: u64, pub has_gap: bool }
pub struct VectorDocument { pub memory_id: OpaqueId, pub version_id: OpaqueId, pub scope_refs: Vec<ScopeRef>,
    pub canonical_cursor: u64, pub forget_fence_cursor: u64, pub permission_epoch: u64, pub embedding: Vec<f32> }
pub struct VectorSearchQuery { pub partition_id: String, pub caller_scopes: Vec<ScopeRef>,
    pub query_embedding: Vec<f32>, pub limit: usize, pub required_commit_cursor: u64,
    pub required_fence_cursor: u64, pub required_permission_epoch: u64, pub required_verified_generation: u64 }
pub struct VectorSearchHit { pub memory_id: OpaqueId, pub version_id: OpaqueId, pub canonical_cursor: u64,
    pub forget_fence_cursor: u64, pub permission_epoch: u64, pub score: f32 }

// :114
pub struct SqliteVectorIndex { connection: Connection }   // PRIVATE, own DB, independent of SqliteMemoryStorage

impl SqliteVectorIndex {
    pub fn open(path: impl AsRef<std::path::Path>) -> Result<Self, VectorIndexError>;   // :156 — WAL + foreign_keys=ON
    pub fn in_memory() -> Result<Self, VectorIndexError>;                              // :167 — journal_mode=MEMORY
    pub fn set_watermark(&mut self, watermark: VectorWatermark) -> Result<(), VectorIndexError>;      // :213
    pub fn verify_and_clear_gap(&mut self, recovered_watermark: VectorWatermark)
        -> Result<(), VectorIndexError>;                                                              // :305 — Err(IndexGap) if has_gap
    pub fn load_watermark(&self, partition_id: &str) -> Result<Option<VectorWatermark>, VectorIndexError>; // :474
    pub fn upsert_document(&mut self, partition_id: &str, doc: &VectorDocument) -> Result<(), VectorIndexError>; // :539
    pub fn record_forget_fence(&mut self, memory_id: &OpaqueId, fence_cursor: u64) -> Result<(), VectorIndexError>; // :620
    pub fn search(&self, query: &VectorSearchQuery) -> Result<Vec<VectorSearchHit>, VectorIndexError>; // :647
}
```

`search` checks, in order: blank partition → `InvalidQuery`; empty scopes → `InvalidQuery`; `limit == 0` → `InvalidQuery`; no watermark → `IndexGap`; `has_gap` → `IndexGap`; commit lag → `CommitLag`; fence lag → `FenceLag`; epoch ≠ → `PermissionEpochMismatch`; generation ≠ → `GenerationMismatch` (`:651-692`). `upsert_document`: `CommitLag` if an existing doc has a higher cursor, `Forgotten` if a fence row exists (`:576-590`). Embeddings must be non-empty, finite, non-zero norm (`:118-137`).

### 3.5 Other public storage APIs (available, not in the brief)

```rust
// authoritative_fence.rs (module `mod` at lib.rs:4357, re-exported :4358)
pub enum CanonicalFenceTargetKind { Memory, Version }               // :6 (Copy, no serde)
pub struct AuthoritativeCanonicalFence {                            // :21
    pub target_kind: CanonicalFenceTargetKind, pub target_id: OpaqueId, pub memory_id: OpaqueId,
    pub d_fence_generation: u64, pub d_commit_cursor: u64, pub i_permission_epoch: u64,
    pub reason_digest: String }
pub struct CanonicalAuthorityWatermarks { pub max_d_fence_generation: u64, pub max_i_permission_epoch: u64 } // :32

impl SqliteMemoryStorage {
    pub fn init_authoritative_fence_schema(connection: &Connection) -> Result<(), StorageError>;   // :38
    pub fn canonical_authority_watermarks(&self) -> Result<CanonicalAuthorityWatermarks, StorageError>; // :81
    pub fn is_canonical_target_fenced(&self, target_kind: CanonicalFenceTargetKind, target_id: &str)
        -> Result<bool, StorageError>;                                                              // :88 — blank id ⇒ InvalidReference
    pub fn max_canonical_commit_cursor(&self) -> Result<u64, StorageError>;                         // :112
    pub fn apply_authoritative_forget_fence(&mut self, fence: &AuthoritativeCanonicalFence, scope: &[ScopeRef])
        -> Result<CanonicalAuthorityWatermarks, StorageError>;                                       // :126
}
```

`apply_authoritative_forget_fence` is the "advance a fence" primitive on the canonical store: monotonic per watermark (`StaleVersion` on regression, `:212-216`), exact replay returns the watermarks (`:197-207`), same target with different values ⇒ `IdempotencyConflict` (`:208`), `Memory` target with `target_id != memory_id` ⇒ `InvalidReference` (`:145`), and for `Memory` targets it rewrites `memories.memory_json.lifecycle_state = Forgotten` in the same `Immediate` tx (`:252-262`). Scope must intersect (`:166`).

Also public: `projection_gate` module (`lib.rs:4365-4366`): `init_projection_schema`, `record_projection(&mut self, key, generation, d_commit_cursor, d_fence_generation, payload_digest, scope)`, `mark_projection_corrupt`, `projection_gate(&self, key, required_d_commit_cursor, required_d_fence_generation, scope)`, `rebuild_projection_from_authority`; enums `ProjectionGateReason::{Fresh,Missing,Stale,Corrupt,Underscoped,MissingDAuthority}`, `ProjectionState`, `ProjectionGateDecision { may_serve, reason }`.
`replica_visibility` (`:4362-4363`): `AppliedPosition { commit_sequence, d_fence_generation, i_permission_epoch }`, `ReplicaServingDecision::{Serve,DenyMissingAppliedPosition,DenyStaleCommitSequence{applied,authoritative},DenyStaleFence{…},DenyStalePermissionEpoch{…}}`, `record_replica_applied_position`, `replica_applied_position`, `replica_serving_decision`, `authoritative_serving_position`.
`restore_gate` (`:4368-4369`), `gid_ledger` (`:4371-4372`), `crash_recovery_profile` (`:4377-4378`: `RecoveryProfile`, `RecoveryReport`, `reconcile_recovery`).
Standalone stores with their own `open`/`in_memory`: `SqliteConflictStore` (`conflict_store.rs:62,76`), `SqliteContextVersionStore` (`context_version_store.rs:189,202`).

---

## 4. `crates/memory-event-store-sqlite/src/**` — D-authority fence surface

Module is `pub mod authoritative_fence;` (`lib.rs:992`), `pub mod forget_fence;` (`:994`), `pub mod payload;` (`:6`, `pub use payload::{PayloadEventStoreExt, StoredEvent}`). **No `pub use` of the fence types at crate root** — import as `memory_event_store_sqlite::authoritative_fence::{…}`.

```rust
// authoritative_fence.rs:8
#[derive(Debug)]
pub enum AuthoritativeFenceError {
    Sqlite(rusqlite::Error), Io(std::io::Error),
    InvalidProjection(&'static str), AuthorityConflict(&'static str), AuthorityRegression(&'static str),
    NonAuthoritativeIssuer(&'static str), StaleProjection(&'static str), InvalidScope(i64),
    MissingSchema(&'static str), Integrity(String),
}
// Display :33, std::error::Error :52, From<rusqlite::Error> :21, From<std::io::Error> :27

pub const D_AUTHORITY_ISSUER: &str = "D";                             // :58

// :61 / :94 — plain literals, all fields public
pub struct AuthoritativeFenceProjection {
    pub namespace_key: String, pub issuer: String,
    pub d_fence_generation: u64, pub d_commit_cursor: u64, pub i_permission_epoch: u64,
    pub reason_digest: String,
}
pub struct AuthoritativeTargetFenceProjection {
    pub target_kind: CanonicalFenceTargetKind, pub target_id: String, pub namespace_key: String,
    pub issuer: String, pub d_fence_generation: u64, pub d_commit_cursor: u64,
    pub i_permission_epoch: u64, pub reason_digest: String,
}
pub struct AuthorityRestoreGate { pub required_projections: Vec<AuthoritativeFenceProjection>,
                                  pub required_targets: Vec<AuthoritativeTargetFenceProjection> }  // :71

pub enum CanonicalFenceTargetKind { Memory, Version }                 // :77 (Copy; private as_str)

// :106 — handle holds only a path; every call reopens a Connection
pub struct AuthoritativeForgetFence { path: PathBuf }                 // field PRIVATE

impl AuthoritativeForgetFence {
    pub fn open(path: impl AsRef<Path>) -> Result<Self, AuthoritativeFenceError>;   // :111 — creates parent dirs, WAL + synchronous=FULL + foreign_keys=ON, CREATE TABLEs, DROP TABLE authority_watermarks
    pub fn projection_for(&self, namespace_key: &str)
        -> Result<Option<AuthoritativeFenceProjection>, AuthoritativeFenceError>;    // :177
    pub fn projections(&self) -> Result<Vec<AuthoritativeFenceProjection>, AuthoritativeFenceError>; // :204
    pub fn is_namespace_fenced(&self, namespace_key: &str) -> Result<bool, AuthoritativeFenceError>; // :227
    pub fn apply_projection(&self, projection: &AuthoritativeFenceProjection)
        -> Result<(), AuthoritativeFenceError>;                                     // :242  ← "advance the fence"
    pub fn is_target_fenced(&self, target_kind: CanonicalFenceTargetKind, target_id: &str)
        -> Result<bool, AuthoritativeFenceError>;                                   // :385
    pub fn apply_target_projection(&self, projection: &AuthoritativeTargetFenceProjection)
        -> Result<(), AuthoritativeFenceError>;                                     // :411
    pub fn restore_backup_with_gate(/* … */) -> Result<…, AuthoritativeFenceError>;  // :556
}
```

`apply_projection` rules (evidence issuance path): non-empty `namespace_key`; `issuer` **must** be `"D"` else `NonAuthoritativeIssuer`; non-empty `reason_digest`; each of the three counters must be `1..=i64::MAX` else `InvalidProjection`; exact replay (same gen+cursor+epoch+digest) is a no-op `Ok(())`; a lower `d_fence_generation` or lower `d_commit_cursor` ⇒ `AuthorityRegression`; a higher one is an `Immediate`-tx upsert (`:242-383`). **It takes `&self`, not `&mut self`** — each call opens a fresh connection, so N threads can advance the same fence; that is the concurrency surface to benchmark.

There is no "evidence" struct that gets returned: what stands in for evidence is the **persisted projection row** read back via `projection_for` / `projections` / `is_namespace_fenced` / `is_target_fenced`.

Sibling module `forget_fence.rs`: `ForgetFenceError` (`:16`), `ForgetFence` (`:49`), `open` (`:55`), `open_existing` (`:81`), `record_forget` (`:102`), `restore_backup` (`:114`).

Event store proper (`lib.rs:41` `SqliteEventStore`, `open` `:163`, `in_memory` `:182`, `pending_compile_intents` `:331`) uses the identical pragma profile (5 s busy_timeout, WAL with retry, `synchronous=FULL`, `foreign_keys=ON`) and runs its `initialize()` inside an explicit `BEGIN IMMEDIATE … COMMIT` (`:200-228`).

---

## 5. `crates/memory-runtime/src/**` — harness entry points

### 5.1 `verified_read.rs`

```rust
pub struct VerifiedIndexGeneration(pub u64);                  // :22 (Copy, Default, Ord)
pub struct ResolvedPrincipal { pub principal_id: String, pub tenant_id: String }  // :26
impl ResolvedPrincipal { pub fn new(principal_id: impl Into<String>, tenant_id: impl Into<String>)
        -> Result<Self, VerifiedReadError>; }                 // :32
pub enum IndexPartitionKind { Fts5, Vector }                  // :55
pub struct DerivedIndexWatermark {                            // :62
    pub partition_id: String, pub partition_kind: IndexPartitionKind,
    pub applied_through: CanonicalCommitCursor, pub applied_fence_cursor: ForgetFenceCursor,
    pub permission_epoch: PermissionEpoch, pub verified_generation: VerifiedIndexGeneration, pub has_gap: bool }
pub struct IsolationKey { pub principal: ResolvedPrincipal, pub scopes: BTreeSet<String>,
    pub permission_epoch: PermissionEpoch, pub fence_cursor: ForgetFenceCursor,
    pub commit_cursor: CanonicalCommitCursor, pub index_generation: VerifiedIndexGeneration }
pub struct VerifiedReadRequest {                               // :85
    pub principal: ResolvedPrincipal, pub scopes: BTreeSet<String>,
    pub permission_epoch: PermissionEpoch, pub fence_cursor: ForgetFenceCursor,
    pub commit_cursor: CanonicalCommitCursor, pub index_generation: VerifiedIndexGeneration }
impl VerifiedReadRequest { pub fn new(principal, scopes, permission_epoch, fence_cursor, commit_cursor, index_generation) -> Self; } // :95

pub enum AuthorityKnowledge { Known, Unknown }                // :116
pub enum AuthorityProviderError { Unknown, Unavailable, InvalidSnapshot }  // :123

pub struct VerifiedAuthorityStamp { /* 7 PRIVATE fields */ }  // :156 — cannot be constructed outside the crate
pub trait AuthorityProvider: private::Sealed {                                  // :194 — SEALED
    fn issue_snapshot(&self, request: &VerifiedReadRequest) -> Result<VerifiedAuthorityStamp, AuthorityProviderError>;
}
pub trait TrustedPartitionRegistry { fn kind_for(&self, partition_id: &str) -> Option<IndexPartitionKind>; } // :274

pub struct VerifiedReadAuthority { /* 7 PRIVATE fields */ }   // :219
impl VerifiedReadAuthority {
    pub fn from_provider<P: AuthorityProvider + ?Sized>(provider: &P, request: &VerifiedReadRequest)
        -> Result<Self, VerifiedReadError>;                    // :231
}
pub struct VerifiedReadContext { /* 3 PRIVATE fields */ }      // :349
impl VerifiedReadContext {
    pub fn isolation_key(&self) -> &IsolationKey;              // :356
    pub fn fts5_watermark(&self) -> &DerivedIndexWatermark;    // :360
    pub fn vector_watermark(&self) -> &DerivedIndexWatermark;  // :364
    pub fn verify_with_partitions(request: &VerifiedReadRequest, authority: &VerifiedReadAuthority,
        watermarks: &[DerivedIndexWatermark], expected_partitions: (&str, &str),
        registry: &dyn TrustedPartitionRegistry) -> Result<Self, VerifiedReadError>;   // :372
    pub fn admit_candidates(&self, candidates: &[CandidateRecord])
        -> Result<Vec<CandidateRecord>, VerifiedReadError>;    // :556
}
```

**Blocker for a benchmark:** `AuthorityProvider` is sealed with a private module (`:166-168`) and `VerifiedAuthorityStamp`'s fields are private, so **no external crate — including the bench — can construct a `VerifiedReadAuthority`**. `from_provider` is unusable from `benchmarks/brain-bench` no matter what dev-deps are added. The in-crate tests get around it with a test-only provider; from outside, `verify_with_partitions` can only be exercised against an authority obtained… from nowhere. Plan the benchmark on `candidate_generation` / `apply_suppression_checkpoint` / `emit_results` / `activation_policy` / `index_healing` instead, which are plain functions on plain data.

`VerifiedReadError` (`:280`) is 34 variants, `Copy`: `AuthorityProvider`, `UnknownAuthority`, `MissingPrincipal`, `MissingScopes`, `MissingPermissionEpoch`, `MissingFenceCursor`, `MissingCommitCursor`, `MissingIndexGeneration`, `InvalidPrincipal`, `InvalidTenant`, `InvalidScope`, `EmptyScopes`, `PrincipalMismatch`, `ScopeNotAuthorized`, `PermissionEpochMismatch`, `FenceCursorMismatch`, `CommitCursorMismatch`, `IndexGenerationMismatch`, `MissingFts5Partition`, `MissingVectorPartition`, `DuplicatePartition`, `InvalidPartitionId`, `SamePartitionId`, `MissingExpectedPartition`, `UnregisteredPartition`, `PartitionIdMismatch`, `PartitionKindMismatch`, `IndexGap`, `PartitionPermissionEpochMismatch`, `PartitionFenceBehind`, `PartitionCommitBehind`, `PartitionGenerationMismatch`, `CrossPartitionInconsistency`, `CandidateBeyondCommitCursor`, `CandidateScopeNotAuthorized`, `CandidatePermissionEpochMismatch`, `CandidateBeyondFenceCursor`, `CandidateFenceBehind`, `CandidateMissingFenceCursor`.

### 5.2 `forget_fence_activation.rs` (whole file is 276 lines, no I/O)

```rust
pub struct ForgetFenceGeneration(String);        // :6 PRIVATE field
impl ForgetFenceGeneration { pub fn new(value: impl Into<String>) -> Result<Self, GenerationFormatError>; } // :12
// rejects empty, "00"/"01" (leading zero when len>1), and any non-ASCII-digit byte
pub struct GenerationFormatError;                // :8 (Copy, Display, std::error::Error)

pub struct ForgetFenceBinding {                  // :34 all public
    pub owner_id: String, pub namespace_key: String, pub operation_id: String,
    pub target_set_digest: String, pub generation: ForgetFenceGeneration }
pub struct SchemaArtifactFacts {                 // :44
    pub has_forget_fence_generation: bool, pub has_forget_fence_currentness_proof: bool }
pub enum FenceAuthorityState { Current(Option<ForgetFenceBinding>), Unknown }   // :51
pub struct ActivationCandidate { pub binding: Option<ForgetFenceBinding> }      // :58
pub enum ActivationDecision { Eligible, RejectedFenceCovered, RejectedGenerationMismatch,
    RejectedSchemaDefinitionMissing, RejectedCurrentnessUnknown }               // :63

pub fn decide_activation(schema: SchemaArtifactFacts, candidate: &ActivationCandidate,
    authority: &FenceAuthorityState, fence_covers_candidate: bool) -> ActivationDecision;  // :86
```

Precedence (`:92-115`): missing schema artifact → `RejectedSchemaDefinitionMissing`; no/partial candidate binding → `RejectedCurrentnessUnknown`; authority not `Current(Some(..))` or binding mismatch (owner/namespace/operation/target_set) → `RejectedCurrentnessUnknown`; generation mismatch → `RejectedGenerationMismatch`; `fence_covers_candidate` → `RejectedFenceCovered`; else `Eligible`. Fully in-memory ⇒ ideal calibration micro-bench.

### 5.3 `activation_policy.rs`

```rust
pub enum ActivationOutcome { RecommendNow, RecommendDeferred, Exclude, RequireExplicitRecall } // :7
pub enum ActivationReasonCode { AuthorizedAndRelevant, AuthorityUnknown, MissingFenceProof,
    InvalidCandidateIdentity, ForgetFenced, PermissionEpochMismatch, ScopeDenied, CommitCursorLag,
    IndexGapOrUnverified, LifecycleIneligible, ExpiredFreshness, ExplicitRecallRequired,
    HighRiskRequiresRecall, UnresolvedConflictPreserved, DuplicateAlreadyInContext,
    OverBudgetDeferred, LowRelevanceExcluded }                                  // :16
pub struct ActivationFeatures { /* 13 fields, all public, Default */ }          // :41
pub struct ActivationCandidate { pub memory_id: String, pub version_id: String, pub scope_id: String,
    pub canonical_cursor: CanonicalCommitCursor, pub forget_fence_cursor: Option<ForgetFenceCursor>,
    pub permission_epoch: PermissionEpoch, pub conflict_set_id: Option<String>,
    pub evaluated_at_unix_secs: u64, pub expires_at_unix_secs: Option<u64>, pub features: ActivationFeatures } // :59
pub struct ActivationGateContext { pub required_scopes: BTreeSet<String>,
    pub required_permission_epoch: PermissionEpoch, pub required_commit_cursor: CanonicalCommitCursor,
    pub active_forget_fence_cursor: ForgetFenceCursor, pub fenced_memory_ids: BTreeSet<String>,
    pub verified_index_has_gap: bool, pub authority_verified: bool,
    pub require_candidate_fence_proof: bool, pub now_unix_secs: u64 }          // :74
pub struct ActivationPolicyConfig { pub policy_id: String, pub policy_version: String,
    pub recommend_now_threshold_milli: u16, pub defer_threshold_milli: u16,
    pub max_risk_for_auto_inject_milli: u16, pub remaining_token_budget: usize } // :91
impl ActivationPolicyConfig { pub fn validate(&self) -> Result<(), ActivationPolicyConfigError>; } // :110
pub enum ActivationPolicyConfigError { EmptyPolicyId, EmptyPolicyVersion, ScoreOutOfRange,
    DeferThresholdAboveRecommendNow }                                          // :101
pub struct ActivationDecision { /* 12 pub fields */ }                          // :132
impl ActivationDecision { pub fn to_audit_record(&self) -> ActivationAuditRecord; }  // :149
pub struct ActivationAuditRecord { /* same 12 fields */ }                      // :169
pub struct ActivationPolicyEngine { config: ActivationPolicyConfig }           // :186 PRIVATE field
impl ActivationPolicyEngine {
    pub fn new(config: ActivationPolicyConfig) -> Result<Self, ActivationPolicyConfigError>;      // :191
    pub fn evaluate_candidate(&self, candidate: &ActivationCandidate, gate: &ActivationGateContext)
        -> ActivationDecision;                                                                   // :200
    pub fn evaluate_batch(&self, candidates: &[ActivationCandidate], gate: &ActivationGateContext)
        -> Vec<ActivationDecision>;                                                              // :212 — one shared budget, only RecommendNow consumes
}
```

### 5.4 `index_healing.rs`

```rust
pub enum IndexHealthState { Healthy, Quarantined, CatchingUp, ShadowRebuilding, Verifying }  // :6
pub struct IndexAuthoritySnapshot { pub commit_cursor: CanonicalCommitCursor,
    pub forget_fence_cursor: ForgetFenceCursor, pub permission_epoch: PermissionEpoch,
    pub fenced_memory_ids: BTreeSet<String> }                                  // :16
pub struct IndexReplicaProgress { pub partition_id: String, pub applied_through: CanonicalCommitCursor,
    pub applied_fence_cursor: ForgetFenceCursor, pub permission_epoch: PermissionEpoch, pub has_gap: bool } // :25
pub struct ShadowIndexSnapshot { pub replicas: Vec<IndexReplicaProgress>, pub memory_ids: BTreeSet<String> } // :35
pub enum IndexHealingError { NoReplicas, InvalidPartitionId, DuplicatePartition, MissingRequiredPartition,
    UnexpectedPartition, IndexGap, CommitLag, FenceLag, PermissionEpochMismatch, NotQuarantined,
    NotCatchingUp, NotShadowRebuilding, NotVerifying, NotCaughtUp, MissingShadowIndex,
    FencedMemoryResurrection, GenerationOverflow, ReadServiceQuarantined }     // :41

pub struct IndexHealingController { /* 6 PRIVATE fields */ }                   // :72
impl IndexHealingController {
    pub fn new(generation: VerifiedIndexGeneration, expected_partitions: BTreeSet<String>)
        -> Result<Self, IndexHealingError>;                                    // :82
    pub fn state(&self) -> IndexHealthState;                                   // :107
    pub fn generation(&self) -> VerifiedIndexGeneration;                       // :111
    pub fn ensure_readable(&self) -> Result<(), IndexHealingError>;            // :116 — only Healthy
    pub fn detect_drift(&mut self, authority: &IndexAuthoritySnapshot, replicas: &[IndexReplicaProgress])
        -> Result<(), IndexHealingError>;                                      // :129 — drift ⇒ immediate quarantine
    pub fn begin_catching_up(&mut self) -> Result<(), IndexHealingError>;      // :159
    pub fn mark_caught_up(&mut self, replicas: &[IndexReplicaProgress]) -> Result<(), IndexHealingError>; // :174
    pub fn begin_shadow_rebuilding(&mut self) -> Result<(), IndexHealingError>; // :196
    pub fn record_shadow_index(&mut self, snapshot: ShadowIndexSnapshot) -> Result<(), IndexHealingError>; // :214
    pub fn begin_verifying(&mut self) -> Result<(), IndexHealingError>;        // :248
    pub fn atomic_switch(&mut self, latest_authority: &IndexAuthoritySnapshot)
        -> Result<VerifiedIndexGeneration, IndexHealingError>;                 // :288
}
```

Recovery ladder is strictly ordered; a clean `detect_drift` after quarantine returns `NotQuarantined` (`:139-141`) — do not write a bench loop that expects self-healing.

### 5.5 `lib.rs` cursors + suppression pipeline

```rust
pub fn candidate_generation(filter: &RetrievalScopeFilter, watermark: &IndexWatermark,
    raw_candidates: &[CandidateRecord]) -> Result<CandidateBatch, RuntimeSuppressionError>;   // :89
pub fn apply_suppression_checkpoint(batch: CandidateBatch, checkpoint: &mut SuppressionCheckpoint,
    authority: &SuppressionAuthorityState) -> Result<CheckedBatch, RuntimeSuppressionError>;   // :121
pub fn emit_results(checked: CheckedBatch, checkpoint: &SuppressionCheckpoint,
    final_authority: &SuppressionAuthorityState) -> Result<Vec<CandidateRecord>, RuntimeSuppressionError>; // :166
pub fn verified_suppression_pipeline(request: &VerifiedReadRequest, authority: &VerifiedReadAuthority,
    watermarks: &[DerivedIndexWatermark], expected_partitions: (&str, &str),
    registry: &dyn TrustedPartitionRegistry, candidates: &[CandidateRecord],
    checkpoint: &mut SuppressionCheckpoint, final_authority: &SuppressionAuthorityState)
    -> Result<Vec<CandidateRecord>, VerifiedSuppressionError>;                                 // :218

pub enum RuntimeSuppressionError { EmptyPrincipal, EmptyTrustedScopes, IndexGap, IndexStale,
    AuthorityIndeterminate, CursorRegression }                                                  // :80
pub enum VerifiedSuppressionError { VerifiedRead(VerifiedReadError), Suppression(RuntimeSuppressionError) } // :211
pub struct IndexWatermark { pub partition_id: String, pub applied_through: CanonicalCommitCursor, pub has_gap: bool } // :30
pub struct RetrievalScopeFilter { pub trusted_scopes: Vec<String>, pub principal_id: String,
    pub required_cursor: CanonicalCommitCursor }                                                // :37
pub struct CandidateRecord { pub memory_id: String, pub version_id: String, pub scope_id: String,
    pub canonical_cursor: CanonicalCommitCursor, pub forget_fence_cursor: Option<ForgetFenceCursor>,
    pub permission_epoch: PermissionEpoch }                                                     // :44
pub enum SuppressionAuthorityState { Current { active_fence_cursor: ForgetFenceCursor,
    fenced_memory_ids: Vec<String>, current_permission_epoch: PermissionEpoch }, Unknown }      // :54
pub struct SuppressionCheckpoint { pub suppressed_memory_ids: BTreeSet<String>,
    pub observed_fence_cursor: Option<ForgetFenceCursor> }   // :64 — derives Default
pub struct CandidateBatch { pub candidates: Vec<CandidateRecord> }   // :70
pub struct CheckedBatch { pub candidates: Vec<CandidateRecord> }     // :75
```

`apply_suppression_checkpoint` is stateful: it mutates `checkpoint`, latches suppressed ids forever, and returns `CursorRegression` if the authority fence cursor goes backwards (`:135-140`). Reusing one checkpoint across `b.iter()` iterations means iteration 2 sees everything suppressed — a bench must rebuild the checkpoint per iteration.

---

## 6. `crates/memory-context/src/**`

`lib.rs` (156 KB) has `ContextBudget`, `ContextIdentity`, `ContextTier::{P0,P1,P2,P3}` (`:63`), `ContextCandidate` (`:71`), `ContextEntry`, `ContextTombstone`, `ContextSnapshot`, `ChangeSet*`, `select_within_budget` (`:1324`), `build_context` (`:1524`), `prepare_delivery_intent` (`:1618`), `ContextError` (`:1632`), `commit_change_set` (`:2072`), `plan_rollback` (`:2330`), `supersede_version` (`:2433`), etc.

The four "orthogonal" objects, `src/orthogonal/` (`mod.rs` re-exports nothing; `pub mod` each):

```rust
// orthogonal/memory_projection.rs:11 — this is the "Stage0..Stage3"
pub enum ProjectionStage { S0, S1, S2, S3 }          // Copy, serde
pub struct ProjectionInputs {                         // :44
    pub current_stage: ProjectionStage, pub consecutive_same_direction_steps: u32,
    pub unresolved_disagreements: u32, pub new_entity_or_symbol_jump: bool }
pub struct ProjectionThresholds {                     // :60  ← "ProjectionThresholds"
    pub promote_after_steps: u32, pub demote_at_disagreements: u32 }
pub fn classify(inputs: ProjectionInputs, thresholds: ProjectionThresholds) -> ProjectionStage; // :79
// precedence: jump ⇒ S0; disagreements >= demote ⇒ demote; steps >= promote ⇒ promote; else stay.
// comparisons are >= ; S0.demote()==S0, S3.promote()==S3

// orthogonal/thinking_view.rs
pub enum RecoverableRef { HostMessageAnchor { message_id: String }, BodyAlias { alias: String },
    InlineBody { content: String }, DigestOnly { content_hash: String } }        // :13
pub enum RetentionPolicy { RetainSteps(u32), RetainUntilUnix(i64), SessionScoped } // :52 — Default = SessionScoped
pub struct ThinkingView { pub summary: String, pub recoverable_ref: RecoverableRef,
    pub retention: RetentionPolicy }                                             // :72
pub enum ThinkingViewError { DigestOnlyNotRecoverable, EmptyRecoverableReference } // :83
impl ThinkingView { pub fn new(summary: String, recoverable_ref: RecoverableRef, retention: RetentionPolicy)
        -> Result<Self, ThinkingViewError>; }                                    // :92 — rejects DigestOnly + empty refs
pub struct ThinkingWindow { pub k: usize, pub views: Vec<ThinkingView> }          // :115
impl ThinkingWindow {
    pub fn new(k: usize) -> Self;                                                // :124
    pub fn trim_to_k(&mut self);                                                 // :134 — drains OLDEST, keeps newest k
}

// orthogonal/cache_policy.rs
pub enum CachePolicy { Balanced, HighCache, LowCache }                            // :18 — Default = Balanced
pub enum ReorderAllowance { None, Finite, Unrestricted }                          // :37
pub struct CacheLayout { pub stable_prefix_required: bool, pub tail_rotation_only: bool,
    pub post_breakpoint_simplification: bool, pub post_breakpoint_reordering: ReorderAllowance } // :48
impl CachePolicy { pub fn layout(&self) -> CacheLayout; }                         // :61
pub enum ToolLoopTrigger { ReasoningDirectionShift, WorkingHypothesisChanged,
    NewEntityOrSymbolJump, ConsecutiveErrorBlock }                                // :87
pub enum ToolLoopPolicy { Enabled { cooldown_steps: u32 } }                       // :103 — only variant; "Disabled" fails serde
impl ToolLoopPolicy { pub fn triggers(&self) -> &'static [ToolLoopTrigger];       // :117
                      pub fn cooldown_steps(&self) -> u32; }                      // :129
pub struct OrthogonalConfig { pub thinking_window_k: usize, pub cooldown_steps: u32,
    pub s0_s3_thresholds: ProjectionThresholds, pub cache_policy: CachePolicy,
    pub tool_loop_policy: ToolLoopPolicy }                                        // :141
impl Default for OrthogonalConfig                                      // :164 — k=3, cooldown=3, thresholds 3/2, Balanced, Enabled{3}

// orthogonal/forget_currentness.rs — read-only, no mutation API
pub enum ForgetState { Clear, Requested { request_id: String }, Completed { high_water: u64 } }  // :13
pub enum AuthorizationState { Granted { epoch: u64 }, Revoked, Unknown }          // :30
pub struct CurrentnessSnapshot { pub forget: ForgetState, pub authorization: AuthorizationState } // :47
impl CurrentnessSnapshot { pub fn is_visible(&self) -> bool;                      // :58
                           pub fn requires_recheck(&self) -> bool; }              // :67
```

Test-side construction idioms (useful calibration defaults): `ProjectionThresholds { promote_after_steps: 3, demote_at_disagreements: 2 }` (`memory_projection.rs:99-104`), `ThinkingWindow::new(3)` + `views.push(view)` (`thinking_view.rs:206-212`), `CachePolicy::default() == Balanced` (`cache_policy.rs:197`).

---

## 7. `benchmarks/brain-bench/benches/core.rs` — verbatim (237 lines)

```rust
use bmcp_server::handle_request_body;
use criterion::{black_box, criterion_group, criterion_main, BatchSize, Criterion};
use memory_compiler::{AcceptedEvent, Identity, IngestionStage};
use memory_domain::{Memory, MemoryLifecycle, MemoryVersion, OpaqueId, ScopeKind, ScopeRef};
use memory_storage_sqlite::SqliteMemoryStorage;
use memory_store::{MemoryStore, RevisionWrite};
use std::fs;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::{Arc, Mutex};

const FIXED_TIMESTAMP: &str = "2026-12-01T00:00:00Z";
const FIXED_DIGEST: &str =
    "sha256:ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad";

static NEXT_ID: AtomicU64 = AtomicU64::new(0);

fn next_id(prefix: &str) -> String {
    let sequence = NEXT_ID.fetch_add(1, Ordering::Relaxed);
    format!("{prefix}-{sequence}")
}

fn database_path(label: &str) -> PathBuf {
    let sequence = NEXT_ID.fetch_add(1, Ordering::Relaxed);
    std::env::temp_dir().join(format!(
        "aimb-benchmark-{label}-{}-{sequence}.sqlite",
        std::process::id()
    ))
}

fn remove_database(path: &Path) {
    let _ = fs::remove_file(path);

    for suffix in ["-wal", "-shm"] {
        let mut sidecar = path.as_os_str().to_os_string();
        sidecar.push(suffix);
        let _ = fs::remove_file(PathBuf::from(sidecar));
    }
}

fn open_store(label: &str) -> (PathBuf, MemoryStore<SqliteMemoryStorage>) {
    let path = database_path(label);
    let storage = SqliteMemoryStorage::open(&path).expect("open benchmark SQLite storage");
    (path, MemoryStore::new(storage))
}

fn benchmark_scope() -> ScopeRef {
    ScopeRef {
        scope_id: OpaqueId::new("benchmark-user").expect("valid scope id"),
        scope_kind: ScopeKind::User,
        namespace_key: "benchmark-user".to_owned(),
    }
}

fn write_fixture(
    store: &mut MemoryStore<SqliteMemoryStorage>,
    memory_id: &str,
    scope: &ScopeRef,
) -> OpaqueId {
    let id = OpaqueId::new(memory_id).expect("valid memory id");
    let version_id = OpaqueId::new(format!("version-{memory_id}")).expect("valid version id");

    let memory = Memory {
        memory_id: id.clone(),
        memory_kind: "fact".to_owned(),
        scope_refs: vec![scope.clone()],
        current_version_id: None,
        lifecycle_state: MemoryLifecycle::Active,
        retention_class: "standard".to_owned(),
        sensitivity: "normal".to_owned(),
        created_at: FIXED_TIMESTAMP.to_owned(),
        updated_at: FIXED_TIMESTAMP.to_owned(),
    };

    let revision = MemoryVersion {
        memory_version_id: version_id,
        memory_id: id.clone(),
        version_number: 1,
        parent_version_id: None,
        created_at: FIXED_TIMESTAMP.to_owned(),
        author_kind: "benchmark".to_owned(),
        change_reason: "initial".to_owned(),
        claims: Vec::new(),
        entity_refs: Vec::new(),
        relation_refs: Vec::new(),
        source_refs: Vec::new(),
        provenance_refs: Vec::new(),
        content_digest: FIXED_DIGEST.to_owned(),
        schema_version: "1".to_owned(),
    };

    store
        .create_memory(memory, std::slice::from_ref(scope))
        .expect("create benchmark memory");

    store
        .write_revision(
            RevisionWrite {
                memory_id: id.clone(),
                expected_current_version: None,
                revision,
                idempotency_key: format!("revision-{memory_id}"),
                request_digest: FIXED_DIGEST.to_owned(),
            },
            std::slice::from_ref(scope),
        )
        .expect("write benchmark revision");

    id
}

fn bench_memory_store_write(c: &mut Criterion) {
    let (path, mut store) = open_store("write");
    let scope = benchmark_scope();

    c.bench_function("memory_store/create_memory_and_write_revision", |b| {
        b.iter(|| {
            let memory_id = next_id("write");
            black_box(write_fixture(&mut store, &memory_id, &scope));
        });
    });

    drop(store);
    remove_database(&path);
}

fn bench_memory_store_read_current(c: &mut Criterion) {
    let (path, mut store) = open_store("read-current");
    let scope = benchmark_scope();
    let memory_id = next_id("read-current");
    let id = write_fixture(&mut store, &memory_id, &scope);

    c.bench_function("memory_store/read_current", |b| {
        b.iter(|| {
            let _ = black_box(
                store.read_current(black_box(&id), black_box(std::slice::from_ref(&scope))),
            );
        });
    });

    drop(store);
    remove_database(&path);
}

fn bench_memory_store_read_memory(c: &mut Criterion) {
    let (path, mut store) = open_store("read-memory");
    let scope = benchmark_scope();
    let memory_id = next_id("read-memory");
    let id = write_fixture(&mut store, &memory_id, &scope);

    c.bench_function("memory_store/read_memory", |b| {
        b.iter(|| {
            let _ = black_box(
                store.read_memory(black_box(&id), black_box(std::slice::from_ref(&scope))),
            );
        });
    });

    drop(store);
    remove_database(&path);
}

fn bench_memory_store_forget(c: &mut Criterion) {
    let generated_paths = Arc::new(Mutex::new(Vec::<PathBuf>::new()));
    let setup_paths = Arc::clone(&generated_paths);

    c.bench_function("memory_store/forget_memory", |b| {
        b.iter_batched(
            || {
                let (path, mut store) = open_store("forget");
                let scope = benchmark_scope();
                let memory_id = next_id("forget");
                let id = write_fixture(&mut store, &memory_id, &scope);

                setup_paths
                    .lock()
                    .expect("lock benchmark path list")
                    .push(path);

                (store, id, scope)
            },
            |(mut store, id, scope)| {
                let _ = black_box(store.forget_memory(
                    black_box(&id),
                    black_box(FIXED_DIGEST),
                    black_box(std::slice::from_ref(&scope)),
                ));
            },
            BatchSize::SmallInput,
        );
    });

    for path in generated_paths
        .lock()
        .expect("lock benchmark path list")
        .iter()
    {
        remove_database(path);
    }
}

fn bench_memory_compiler_ingestion(c: &mut Criterion) {
    let event = AcceptedEvent {
        event_id: Identity::new("benchmark-event").expect("valid event identity"),
        receipt_id: Identity::new("benchmark-receipt").expect("valid receipt identity"),
        payload_digest: FIXED_DIGEST.to_owned(),
        payload: "abc".to_owned(),
        compile_intent_durable: true,
    };

    c.bench_function("memory_compiler/ingestion_single_event", |b| {
        b.iter(|| {
            let _ = black_box(IngestionStage::run(black_box(event.clone()), black_box(1)));
        });
    });
}

fn bench_bmcp_tools_call(c: &mut Criterion) {
    let request = br#"{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"validate_applied_delivery_evidence","arguments":{"evidence":{}}}}"#;

    c.bench_function("bmcp_server/tools_call", |b| {
        b.iter(|| {
            black_box(handle_request_body(black_box(request)));
        });
    });
}

criterion_group!(
    core_benchmarks,
    bench_memory_store_write,
    bench_memory_store_read_current,
    bench_memory_store_read_memory,
    bench_memory_store_forget,
    bench_memory_compiler_ingestion,
    bench_bmcp_tools_call
);
criterion_main!(core_benchmarks);
```

Supporting facts about this file: `[[bench]] name = "core", harness = false` (`benchmarks/brain-bench/Cargo.toml:16-18`); `src/lib.rs` is a 3-line doc-only lib; not a single `#[allow]`, not a single `unsafe`. `criterion::black_box` is a re-export that newer criterion marks deprecated in favour of `std::hint::black_box` — it compiles on 0.5 with a warning; leave it or switch, don't mix both in one file.

---

## 8. Concurrency test patterns to copy

### (a) Temp-file path + cleanup helpers

`crates/memory-storage-sqlite/tests/sc12_projection_fail_closed.rs:39-51` (the tidiest version):

```rust
fn path() -> PathBuf {
    std::env::temp_dir().join(format!(
        "sc12-{}-{}.sqlite", std::process::id(), NEXT.fetch_add(1, Ordering::SeqCst)
    ))
}
fn cleanup(path: &PathBuf) {
    let _ = std::fs::remove_file(path);
    let _ = std::fs::remove_file(format!("{}-wal", path.display()));
    let _ = std::fs::remove_file(format!("{}-shm", path.display()));
}
```

Variant with sqlite schema init before opening the store (`sc12…:53-62`, same as `sc10_replica_visibility.rs:71-77`):

```rust
fn initialized_store() -> (PathBuf, SqliteMemoryStorage) {
    let db = path();
    {
        let connection = Connection::open(&db).unwrap();
        SqliteMemoryStorage::init_projection_schema(&connection).unwrap();
    }
    let mut store = SqliteMemoryStorage::open(&db).unwrap();
    store.create_memory(memory(), &[scope("s1")]).unwrap();
    (db, store)
}
```

In-crate version uses a nanos nonce and `with_extension` for sidecars (`crates/memory-storage-sqlite/src/lib.rs:1477-1492`):

```rust
fn temp_db_path(label: &str) -> std::path::PathBuf {
    let nonce = std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).unwrap().as_nanos();
    std::env::temp_dir().join(format!("memory-brain-{label}-{}-{nonce}.sqlite", std::process::id()))
}
fn remove_db_files(path: &std::path::Path) {
    let _ = std::fs::remove_file(path);
    let _ = std::fs::remove_file(path.with_extension("sqlite-wal"));
    let _ = std::fs::remove_file(path.with_extension("sqlite-shm"));
}
```

### (b) Write racing write, fail-closed on the loser — `crates/memory-storage-sqlite/src/lib.rs:1623-1691`

```rust
let first_store = SqliteMemoryStorage::open(&path).unwrap();
let second_store = SqliteMemoryStorage::open(&path).unwrap();
let barrier = Arc::new(Barrier::new(2));

let first_barrier = barrier.clone();
let first = thread::spawn(move || {
    let mut store = first_store;
    first_barrier.wait();
    store.commit_version(CommitRequest { memory_id: id("m1"), expected_current_version: None,
        new_version: version("v-race-a", 1, None), idempotency_key: "race-a".into(),
        request_digest: "race-a-digest".into() }, &[scope()])
});
let second_barrier = barrier.clone();
let second = thread::spawn(move || { /* same with v-race-b / race-b */ });

let first_result = first.join().unwrap();
let second_result = second.join().unwrap();
let successes = usize::from(first_result.is_ok()) + usize::from(second_result.is_ok());
assert_eq!(successes, 1, "exactly one CAS writer may commit");
let loser = match first_result { Err(error) => error, Ok(_) => second_result.unwrap_err() };
assert_eq!(loser, StorageError::StaleVersion);

let reopened = SqliteMemoryStorage::open(&path).unwrap();
let changes = reopened.list_changes(None, &[scope()], 10).unwrap();
assert_eq!(changes.records.len(), 1);
```

Same shape: idempotency replay race (`:1694-1759`, both threads get the **same** `CommitReceipt`), conflicting-payload race (`:2443-2519`, loser = `IdempotencyConflict`), conflict-store CAS race (`tests/conflict_set_persistence.rs:356-413`, loser = `ConflictStoreError::VersionConflict`, winner version 2), 6-writer event-store race (`memory-event-store-sqlite/tests/resilience.rs:183-227`, `Barrier::new(6)`, asserts strictly increasing sequences).

### (c) Forgotten-then-read fail-closed (no thread) — `crates/memory-storage-sqlite/tests/sc10_replica_visibility.rs:328-341`

```rust
let mut store = create_store();
commit(&mut store, "v1", 1, None);
store.forget_memory(&id("m1"), "forget-reason", &[scope()]).unwrap();
assert!(store.read_current(&id("m1"), &[scope()]).unwrap().is_none());
assert!(store.read_memory(&id("m1"), &[scope()]).unwrap().is_none());
assert!(store.read_version(&id("m1"), &id("v1"), &[scope()]).unwrap().is_none());
```

Plus the error-typed variant (`memory-store/tests/forget_e2e.rs:97-114`): forgetting an unknown id ⇒ `Err(MemoryStoreError::Storage(StorageError::NotFoundOrNotVisible))`; and the sibling-survives case (`:116-149`).

**No existing test races `forget_memory` against a read.** If the bench needs that, the pattern is: thread A holds `Arc<Mutex<MemoryStore>>` (or its own handle on the same file), calls `forget_memory`; thread B calls `read_current` in a loop on its own handle and asserts the only two acceptable outcomes are `Ok(Some(v))` or `Ok(None)` — never `Err`, and never a resurrected version after the forget returns.

---

## 9. Workspace `Cargo.toml`

```toml
[workspace]
resolver = "2"
members = ["crates/bmcp-server", "crates/memory-domain", "crates/memory-authorization",
  "crates/memory-storage", "crates/memory-storage-sqlite", "crates/memory-event-store",
  "crates/memory-event-store-sqlite", "crates/memory-store", "crates/memory-context",
  "crates/memory-compiler", "crates/memory-runtime", "crates/agent-integration",
  "crates/bmcp-protocol", "crates/brain-cli", "benchmarks/brain-bench"]
```

The whole file is those 3 lines. Facts:
- **`rust-version`: absent** — here and in every member `Cargo.toml`. No `rust-toolchain(.toml)` in the tree. Nothing pins a compiler.
- **`edition = "2021"`** on every member, declared per-crate (no `[workspace.package]`).
- **No `[workspace.dependencies]`** section, so no workspace-level `criterion`. `criterion = "0.5"` exists only as a dev-dependency of `benchmarks/brain-bench` (`Cargo.toml:14`). It is **not** a workspace dependency.
- `[[bench]] name = "core", harness = false` — a second bench file needs its own `[[bench]]` entry; a second criterion group in the same file does not.
- Shared third-party pins relevant to a new bench: `rusqlite = "0.43.0"` with `features = ["bundled"]` (both sqlite adapters), `serde = "1"` + `serde_json = "1"`. Adding `rusqlite` to the bench must match `0.43.0`/`bundled` or the `Connection` types won't unify.


## 输出（严格按顺序，每个文件一个 `rust` / `toml` / `markdown` 块，块前一行用 `// FILE: <相对路径>` 或 `# FILE: <相对路径>` 注明）

1. `benchmarks/brain-bench/Cargo.toml` 全文（补齐 `[[bench]] name = "nt10"`，依赖按摘要里真实存在的 crate 增补；不要引入 criterion 之外的新第三方依赖，`rand`/`tempfile` 之类若未在 workspace 依赖中就自己用 `std` 实现）
2. `benchmarks/brain-bench/src/lib.rs` 全文（声明 `pub mod calibration;` 等，保留原 crate 文档）
3. `benchmarks/brain-bench/src/calibration/mod.rs` 全文（公共设施：临时 SQLite 路径、作用域/租户构造、并发栅栏、结果结构 `ScenarioOutcome`、`[待实测校准]` 常量集中定义、`std::time::Instant` 采样与 p50/p95/p99 计算）
4. `benchmarks/brain-bench/benches/nt10.rs` 全文（criterion `harness = false`；9 个场景各一个 bench group，全部确定性、离线、不触网；每个场景用真实 `memory-runtime` / `memory-store` / `memory-storage-sqlite` API，若某场景在现有 API 下无法表达，则该场景输出 `ScenarioOutcome::Unsupported { reason }` 并在注释里写清楚缺哪个 API，**不得**伪造通过）
5. `benchmarks/brain-bench/README.md` 全文（如何 `cargo bench -p brain-bench --bench nt10`、每个场景测什么、哪些数字是 `[待实测校准]`、如何记录结果 CSV）

## 自检（输出前逐条确认）

- 每个用到的类型/函数都在上面的 API 摘要里出现过；摘要标 `DOES NOT EXIST` 的名字一律不用。
- 不出现 `unwrap()`（测试/基准里用 `expect`），不出现 `todo!()`。
- 没有硬编码的"通过"结论；基准只测量。
- 不在 `crates/` 下新增或修改任何文件。
- 所有可调参数写成 `const ... : ... = ...; // [待实测校准]`，并集中在一处。
