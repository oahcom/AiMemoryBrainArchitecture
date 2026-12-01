---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Executed prompt snapshot

# 任务：产出一个 Rust 集成测试文件的逐字代码块

仓库：`oahcom/AiMemoryBrainArchitecture`（Rust workspace，edition 2021）。
目标文件（新建）：`crates/brain-cli/tests/sc_isolation_and_domain_boundary.rs`

输出要求（硬性）：

1. 只输出 **一个** ```rust 围栏代码块，块内是**完整文件内容**（从第一行注释到最后一个 `}`），块外不要任何解释、标题、前后语。
2. 不许新增依赖，不许用 `rusqlite`，不许改 `src/`。只能用下面列出的 crate 的公开 API。
3. 文件第一行必须**逐字**是下面这一行（英文，含 em dash 与句号）：
```
// Produces reproducible evidence for SC-09/SC-14/SC-15. It does not establish PASS — those rows remain DOCUMENTED_ONLY pending Owner acceptance.
```
4. 代码必须能在 `cargo check --tests` 下编译通过（workspace 内已有依赖：`memory-domain`、`memory-storage`、`memory-storage-sqlite`、`memory-event-store`、`memory-event-store-sqlite`、`memory-compiler`、`serde`、`serde_json`、`sha2`）。
5. 测试必须确定性、可重复、不依赖时序与网络、不 `sleep`、不 `poll`。线程只允许 `std::thread` + `std::sync::{Arc, Barrier}`。
6. 临时 sqlite 路径：`std::env::temp_dir()` 拼接 `std::process::id()` 与 `SystemTime::now().duration_since(UNIX_EPOCH).unwrap().as_nanos()`，文件名带场景前缀。清理时同时删除主文件、`-wal`、`-shm` 三个路径（用显式后缀拼接，不要 `with_extension`）。
7. 单个测试文件总行数 ≤ 400。允许写小 helper（`fn id(...)`, `fn scope()`, `fn memory(...)`, `fn version(...)`, `fn temp_db_path(...)`, `fn remove_db_files(...)`, `fn sha256_digest(...)`），但不要引入抽象层。
8. 断言失败消息必须能指出**哪个字段**出了问题（例如 `"storage fabricated cursor: receipt.commit_sequence={:?}"`）。
9. 如果某个断言用下面列出的 API 无法表达，不要编造：在该处写 `// UNSUPPORTED: <原因>` 注释并跳过该断言。
10. 不要 `#[ignore]`（下面第 3 个测试有可观察的 E 侧状态，不需要 ignore）。

---

## 已核对的真实 API（严格照用，不要改名、不要臆造字段）

### `memory_storage`（`crates/memory-storage/src/lib.rs`）

```rust
pub enum StorageError {
    NotFoundOrNotVisible, StaleVersion, IdempotencyConflict, InvalidReference,
    ScopeMismatch, PermissionDenied, InvalidSchema, ProvenanceIncomplete,
    ContentDigestMismatch, HistoryUnavailable, TransactionUnavailable,
    PublicationStateConflict, Forgotten,
} // derives: Serialize, Deserialize, Clone, Debug, Eq, PartialEq

pub struct CommitRequest {
    pub memory_id: OpaqueId,
    pub expected_current_version: Option<OpaqueId>,
    pub new_version: MemoryVersion,
    pub idempotency_key: String,
    pub request_digest: String,
}

pub struct CommitReceipt {
    pub memory_id: OpaqueId,
    pub resulting_version_id: OpaqueId,
    pub commit_sequence: CommitSequence,
    pub idempotency_key: String,
}

pub struct PrepareRequest {
    pub memory_id: OpaqueId,
    pub expected_current_version: Option<OpaqueId>,
    pub new_version: MemoryVersion,
    pub idempotency_key: String,
    pub request_digest: String,
    pub publication_id: String,
    pub generation: u64,
}

pub struct PreparedCommitReceipt {
    pub memory_id: OpaqueId,
    pub prepared_version_id: OpaqueId,
    pub publication_id: String,
    pub generation: u64,
    pub idempotency_key: String,
}

pub struct CommitSequence(pub u64); // Copy, Ord, Eq, Debug

pub enum PublicationState { PreparedHidden, Published, Suppressed }

pub struct ChangeRecord {
    pub commit_sequence: CommitSequence,
    pub memory_id: OpaqueId,
    pub version_id: OpaqueId,
}

pub struct ChangePage {
    pub records: Vec<ChangeRecord>,
    pub next_cursor: Option<CommitSequence>,
}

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

`SqliteMemoryStorage::commit_version` 的实际语义（已读源码确认，可作为断言依据）：

- `idempotency_key` 或 `request_digest` 为空 → 返回 `Err(StorageError::InvalidSchema)`，且在写任何状态之前返回。
- `expected_current_version` 与当前指针不一致（包括“当前已是 Some 而期望 None”）→ `Err(StorageError::StaleVersion)`，不写任何状态。
- 成功时：版本行、current 指针、`commit_log` 行、idempotency receipt 在同一事务内；`receipt.resulting_version_id` 恰等于调用方传入的 `new_version.memory_version_id`；`receipt.commit_sequence` 就是写入 `commit_log` 的那一行的序列，`list_changes` 读回同一条记录。
- `prepare_version` 在 `publication_id` 为空或 `generation > i64::MAX` 时 → `Err(StorageError::InvalidSchema)`。

### `memory_domain`（`crates/memory-domain/src/lib.rs`）

```rust
pub struct OpaqueId(String);           // OpaqueId::new(v: impl Into<String>) -> Result<Self, DomainError>；空串报错
impl OpaqueId { pub fn as_str(&self) -> &str; }

pub enum ScopeKind { User, Project, Agent, AgentInstance, Task, Session, Environment, System }

pub struct ScopeRef { pub scope_id: OpaqueId, pub scope_kind: ScopeKind, pub namespace_key: String }

pub enum MemoryLifecycle { Candidate, Consolidated, Active, Superseded, Archived, Forgotten }

pub struct Memory {
    pub memory_id: OpaqueId,
    pub memory_kind: String,
    pub scope_refs: Vec<ScopeRef>,
    pub current_version_id: Option<OpaqueId>,
    pub lifecycle_state: MemoryLifecycle,
    pub retention_class: String,
    pub sensitivity: String,
    pub created_at: String,
    pub updated_at: String,
}

pub struct MemoryVersion {
    pub memory_version_id: OpaqueId,
    pub memory_id: OpaqueId,
    pub version_number: u64,
    pub parent_version_id: Option<OpaqueId>,
    pub created_at: String,
    pub author_kind: String,
    pub change_reason: String,
    pub claims: Vec<Claim>,
    pub entity_refs: Vec<OpaqueId>,
    pub relation_refs: Vec<OpaqueId>,
    pub source_refs: Vec<OpaqueId>,
    pub provenance_refs: Vec<OpaqueId>,
    pub content_digest: String,
    pub schema_version: String,
}
```

`create_memory` 要求 `current_version_id` 为 `None`，`memory_kind`/`retention_class`/`sensitivity`/`created_at`/`updated_at` 非空，`scope_refs` 非空且每个 `namespace_key` 非空。`MemoryVersion::validate` 要求 `version_number >= 1`、`created_at`/`author_kind`/`change_reason`/`content_digest` 非空（`schema_version` 也照抄非空）。首个版本必须 `version_number == 1` 且 `parent_version_id == None`；后继版本必须 `version_number == 上一版 + 1` 且 `parent_version_id == Some(上一版 id)`。

### `memory_storage_sqlite`（`crates/memory-storage-sqlite/src/lib.rs`）

```rust
pub struct SqliteMemoryStorage { /* 私有字段 */ }
impl SqliteMemoryStorage {
    pub fn open(path: impl AsRef<std::path::Path>) -> Result<Self, StorageError>;
    pub fn in_memory() -> Result<Self, StorageError>;
}
```

`open` 会设置 `busy_timeout = 5s`、WAL、`synchronous = FULL`，同一文件路径可以开多个连接（真并发写入，写入用 `BEGIN IMMEDIATE`）。

### `memory_event_store`（`crates/memory-event-store/src/lib.rs`）

```rust
pub enum EventClassification { Observed, Reported, Planned, Predicted, Attempted, Outcome, Administrative, Unknown }

pub struct EventEnvelope {
    pub event_kind: String,
    pub source_type: String,
    pub source_id: OpaqueId,
    pub producer_actor_ref: OpaqueId,
    pub scope_refs: Vec<ScopeRef>,
    pub event_time: Option<TimeValue>,
    pub payload_ref: String,
    pub payload_digest: String,
    pub classification: EventClassification,
    pub idempotency_key: String,
    pub retention_class: String,
    pub correlation_id: OpaqueId,
}

pub struct AcceptedReceipt {
    pub event_id: OpaqueId,
    pub receipt_id: OpaqueId,
    pub accepted_at: String,
    pub payload_digest: String,
    pub processing_state: ProcessingState,
} // Clone, Debug, Eq, PartialEq

pub enum ProcessingState { Pending, Suppressed, Processing, Compiled, DeadLetter }

pub enum EventStoreError { CapacityUnavailable, IdempotencyConflict, ScopeMismatch, PermissionDenied, InvalidEnvelope, PayloadIntegrityMismatch, NotFoundOrNotVisible, TransactionUnavailable }

pub trait EventStore {
    fn accept(&mut self, envelope: EventEnvelope, scope: &[ScopeRef]) -> Result<AcceptedReceipt, EventStoreError>;
    fn status(&self, event_id: &OpaqueId, scope: &[ScopeRef]) -> Result<Option<AcceptedReceipt>, EventStoreError>;
    fn replay(&mut self, event_id: &OpaqueId, scope: &[ScopeRef]) -> Result<AcceptedReceipt, EventStoreError>;
}
```

`event_time: Option<TimeValue>` 直接用 `None` 即可。

### `memory_event_store_sqlite`（`crates/memory-event-store-sqlite/src/lib.rs` + `payload.rs`）

```rust
pub struct SqliteEventStore { /* 私有 */ }
impl SqliteEventStore {
    pub fn open(path: impl AsRef<std::path::Path>) -> Result<Self, EventStoreError>;
    pub fn in_memory() -> Result<Self, EventStoreError>;
    pub fn pending_compile_intents(&self) -> Result<Vec<PendingCompileIntent>, EventStoreError>;
}

pub struct PendingCompileIntent { /* 私有 */ } // Clone, Debug, Eq, PartialEq
impl PendingCompileIntent {
    pub fn outbox_row(&self) -> i64;
    pub fn event_row(&self) -> i64;
    pub fn intent_kind(&self) -> &str;      // 恒为 "compile"
    pub fn created_at(&self) -> &str;
    pub fn receipt(&self) -> &AcceptedReceipt;
    pub fn envelope(&self) -> &EventEnvelope;
    pub fn payload_bytes(&self) -> Vec<u8>;
}

pub struct StoredEvent {
    pub sequence: i64,
    pub envelope: EventEnvelope,
    pub payload_bytes: Vec<u8>,
    pub receipt: AcceptedReceipt,
}

pub trait PayloadEventStoreExt {
    fn accept_with_payload(&mut self, envelope: EventEnvelope, payload_bytes: &[u8], scope: &[ScopeRef]) -> Result<AcceptedReceipt, EventStoreError>;
    fn read_after(&self, after_sequence: i64, limit: usize, scope: &[ScopeRef]) -> Result<Vec<StoredEvent>, EventStoreError>;
}
```

`accept_with_payload` 实际语义：若 `envelope.payload_digest != "sha256:<payload_bytes 的 lowercase hex>"` → `Err(EventStoreError::PayloadIntegrityMismatch)`；成功时在同一事务里写 `accepted_events` + `event_payloads` + `compile_outbox`，返回 `AcceptedReceipt`，其 `processing_state == ProcessingState::Pending`。`pending_compile_intents` 是只读快照（不消费），按 `created_at ASC, outbox_row ASC` 排序，并会重新校验 payload digest。

### `memory_event_store_sqlite::authoritative_fence`

```rust
pub enum AuthoritativeFenceError {
    Sqlite(rusqlite::Error), Io(std::io::Error),
    InvalidProjection(&'static str), AuthorityConflict(&'static str),
    AuthorityRegression(&'static str), StaleProjection(&'static str),
    InvalidScope(i64), MissingSchema(&'static str), Integrity(String),
} // Debug + Display + Error，没有 PartialEq

pub struct AuthoritativeFenceProjection {
    pub namespace_key: String,
    pub d_fence_generation: u64,
    pub d_commit_cursor: u64,
    pub i_permission_epoch: u64,
    pub reason_digest: String,
}

pub struct AuthorityWatermarks {
    pub max_d_fence_generation: u64,
    pub max_i_permission_epoch: u64,
} // Copy, Eq, Debug

pub struct AuthoritativeForgetFence { /* 私有 */ }
impl AuthoritativeForgetFence {
    pub fn open(path: impl AsRef<std::path::Path>) -> Result<Self, AuthoritativeFenceError>;
    pub fn authority_watermarks(&self) -> Result<AuthorityWatermarks, AuthoritativeFenceError>;
    pub fn is_namespace_fenced(&self, namespace_key: &str) -> Result<bool, AuthoritativeFenceError>;
    pub fn apply_projection(&self, projection: &AuthoritativeFenceProjection) -> Result<AuthorityWatermarks, AuthoritativeFenceError>;
}
```

`apply_projection` 实际语义（可作断言依据）：

- 空 `namespace_key` / 空 `reason_digest` / 任一数值为 0 或 > i64::MAX → `Err(InvalidProjection(_))`，不落盘。
- 同 namespace 已存在**完全相同**的投影（四个值全等）→ 幂等成功，返回当前 watermarks，不递增任何本地序列。
- 同 namespace 已存在**不同**投影 → `Err(AuthorityConflict(_))`，不覆盖。
- 新 namespace 的 `d_fence_generation` 或 `i_permission_epoch` 低于当前 watermark → `Err(AuthorityRegression(_))`，不落盘。
- 成功时 watermarks = 逐字段取 max。

### `memory_compiler`（`crates/memory-compiler/src/lib.rs`，默认 feature `sqlite` 已启用）

```rust
pub struct Identity(pub String);

pub struct AcceptedEvent {
    pub event_id: Identity,
    pub receipt_id: Identity,
    pub payload_digest: String,
    pub payload: String,
    pub compile_intent_durable: bool,
} // Clone, Debug, Eq, PartialEq

pub fn accepted_event_from(intent: &memory_event_store_sqlite::PendingCompileIntent)
    -> Result<AcceptedEvent, CompilerError>;
```

`accepted_event_from` 用 intent 里的 receipt/envelope/payload 重新计算 digest；不一致返回 `CompilerError::PayloadDigestMismatch { declared, computed }`。

---

## 要写的 3 个测试

### 1) `sc_09_conflicting_cas_writes_serialize_or_conflict_deterministically`

目标：对同一资源做竞争 CAS 写，结果必须是「恰好一个成功 + 另一个确定性冲突」，不是两者都成功，也不是静默覆盖。

实现：

- 文件 DB（`SqliteMemoryStorage::open`），**不要** `in_memory()`。
- 20 轮（`for round in 0..20`），每轮：
  - 用一个主连接创建独立 memory `m-cas-{round}`，并串行提交 base 版本：`memory_version_id = v-base-{round}`，`version_number = 1`，`parent_version_id = None`，`expected_current_version = None`，`idempotency_key = base-{round}`，`request_digest = base-digest-{round}`。
  - 起两个线程（各自 `SqliteMemoryStorage::open(&path)` 得到独立连接），用 `Arc<Barrier>` 对齐后各自提交 `version_number = 2`、`parent_version_id = Some(base)`、`expected_current_version = Some(base)` 的后继版本：线程 A 写 `v-a-{round}`，线程 B 写 `v-b-{round}`，idempotency key / digest 带轮次与方向后缀。
  - `join` 后断言：`ok_count == 1`；失败方错误**精确等于** `StorageError::StaleVersion`；赢家的 `resulting_version_id` 属于 `{v-a-{round}, v-b-{round}}`。
  - 用主连接 `read_current` 断言当前指针等于赢家 id；`list_changes(None, &[scope], 100)` 中该 memory 的记录恰好 2 条（base + winner），且顺序/序列严格递增。
  - 断言失败方的 `resolve_idempotency` 返回 `None`（失败 CAS 没有铸造 receipt），成功方返回 `Some(receipt)` 且与线程返回值逐字段相等。
- 20 轮全部结束后，额外断言一次：用最早的 base 作为 `expected_current_version` 再提交一次 → `Err(StorageError::StaleVersion)`（旧期望值不会静默覆盖已推进的指针）。
- 注释说明：线程调度决定「谁」赢，不决定「结果」；断言的是集合级不变量，因此可重复。
- 结尾 drop 所有连接并清理主文件与 `-wal`/`-shm`。

### 2) `sc_14_storage_persists_only_supplied_cursor_and_identity`

目标：Storage 只持久化调用方提供的 identity / cursor / outbox 值；缺失或非法输入必须报错，而不是自造。

分三部分（同一个 `#[test]` 内）：

A. 回读逐字段相等（用 `SqliteMemoryStorage::in_memory()`）：

- 建 memory `m-14`，提交 `v-14`（version_number 1，parent None，`idempotency_key = "op-14"`，`request_digest = "digest-14"`，`content_digest = "content-14"`）。
- 断言 `receipt.memory_id.as_str() == "m-14"`、`receipt.resulting_version_id.as_str() == "v-14"`、`receipt.idempotency_key == "op-14"`。
- `read_current` 返回的 `memory_version_id`、`version_number`、`parent_version_id`、`content_digest` 与传入值逐字段相等。
- `list_changes(None, ..)` 唯一记录的 `version_id == receipt.resulting_version_id`、`memory_id == receipt.memory_id`、`commit_sequence == receipt.commit_sequence`；`next_cursor == Some(receipt.commit_sequence)`（cursor 来自同一条 D 变更记录，不是另铸一个）。
- `resolve_idempotency("op-14", "digest-14", ..) == Some(receipt.clone())`。

B. 非法/空缺输入必须拒绝而不是自造（同一个 store）：

- `commit_version` 传 `idempotency_key = ""` → `Err(StorageError::InvalidSchema)`；随后断言 `read_current` 仍为 `None`、`list_changes` 为空、`resolve_idempotency("", "")` 为 `None`（失败消息指明是 idempotency_key 被自造的风险）。
- `commit_version` 传 `request_digest = ""` → `Err(StorageError::InvalidSchema)`。
- 当前指针已是 `Some(v-14)` 时传 `expected_current_version = None` → `Err(StorageError::StaleVersion)`，且 `read_current` 仍是 `v-14`（Storage 不会自动推进/自造 cursor）。
- `prepare_version` 传 `publication_id = ""` → `Err(StorageError::InvalidSchema)`，且 `publication_state("")` 为 `None`。

C. D 授权投影只存被提供值（用文件 DB + `AuthoritativeForgetFence::open`，路径同样 temp_dir+pid+nanos，结尾清理）：

- 提交 `AuthoritativeFenceProjection { namespace_key: "ns-14", d_fence_generation: 7, d_commit_cursor: 11, i_permission_epoch: 3, reason_digest: "reason-14" }`，断言返回与 `authority_watermarks()` 都等于 `{ max_d_fence_generation: 7, max_i_permission_epoch: 3 }`，`is_namespace_fenced("ns-14") == true`。
- 再提交完全相同的投影 → 幂等，watermarks 不变（证明没有本地自增）。
- 同 namespace 改 `d_commit_cursor: 12` → `Err(AuthorityConflict(_))`（用 `matches!` 判定，因为该错误类型没有 PartialEq），随后 watermarks 仍为 `{7, 3}`。
- 新 namespace `"ns-zero"`，`d_fence_generation: 0` → `Err(InvalidProjection(_))`，且 `is_namespace_fenced("ns-zero") == false`。
- 新 namespace `"ns-regress"`，`d_fence_generation: 2, i_permission_epoch: 3, d_commit_cursor: 11` → `Err(AuthorityRegression(_))`（低于 watermark 7），且 `is_namespace_fenced("ns-regress") == false`。

### 3) `sc_15_compile_acceptance_is_not_promoted_by_storage_commit`

目标：E 侧（Event Store / compiler）的 Accepted / compile intent 状态只由 E 的接受路径改变；D 侧 Storage commit 不得提升或改写它。**不要 `#[ignore]`**，因为 `ProcessingState` 与 `pending_compile_intents` 是可观察状态。

实现（两个独立 DB 文件：`e-15.sqlite` 与 `d-15.sqlite`，同一 temp 目录前缀）：

1. E：`SqliteEventStore::open(&e_path)`。
   - 接受前：`pending_compile_intents()` 为空；`status(&id("event:1"), &[scope])` 返回 `Ok(None)`。
   - 构造 payload `b"sc-15 accepted payload"`，`sha256_digest(payload)` 得到 `"sha256:<hex>"`，用它填 `envelope.payload_digest`；`accept_with_payload(envelope.clone(), payload, &[scope])` → receipt。
   - 断言 `receipt.processing_state == ProcessingState::Pending`，`pending_compile_intents().len() == 1`，intent 的 `intent_kind() == "compile"`、`payload_bytes() == payload`、`receipt() == &receipt`。
   - 记录 E 侧快照：`intents_before = store.pending_compile_intents().unwrap()`，`status_before = store.status(&receipt.event_id, &[scope]).unwrap()`，`stored_before = store.read_after(0, 10, &[scope]).unwrap()`。
   - `accepted_before = memory_compiler::accepted_event_from(&intents_before[0]).unwrap()`，断言 `compile_intent_durable == true`、`event_id.0 == receipt.event_id.as_str()`、`receipt_id.0 == receipt.receipt_id.as_str()`、`payload_digest == sha256_digest(payload)`。
2. D：`SqliteMemoryStorage::open(&d_path)`，建 `m-15`，提交 `v-15`（version_number 1，parent None，`content_digest` 用同一个 sha256 字符串，`idempotency_key = "op-15"`）。断言 D 的 `receipt.resulting_version_id.as_str() == "v-15"`。
3. D commit 之后重新读取 E（同一个 store 句柄，不要 reopen 也可以；断言不依赖缓存）：
   - `pending_compile_intents()` 与 `intents_before` **整体相等**（`PendingCompileIntent: Eq`）：长度仍为 1、`outbox_row`/`event_row`/`created_at`/`receipt` 全部相同。失败消息写明“D commit 不得消费或重写 E 的 compile intent”。
   - `status` 仍等于 `status_before`，且 `processing_state` 仍是 `Pending`（D commit 不得把 E 的 Accepted 提升为 Compiled/Suppressed）。
   - `read_after(0, 10, ..)` 仍等于 `stored_before`（E 的事件行没有被 D 的 commit 追加或改写）。
   - `accepted_event_from(&intents_after[0]).unwrap() == accepted_before`（compiler 侧接受证据完全由 E 的行派生，不因 D commit 改变）。
4. 结尾 drop 两个 store，清理两个 DB 及其 `-wal`/`-shm`。

文件末尾可以加一个简短的 `// ponytail:` 注释说明测试只覆盖单进程本地 SQLite、未覆盖跨库原子性（可选，但不要写成新的测试）。

再次强调：**只输出一个 ```rust 代码块**，块内是完整可编译文件。
