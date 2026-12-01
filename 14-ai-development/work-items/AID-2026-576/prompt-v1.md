# 任务：在 `crates/memory-event-store-sqlite/src/lib.rs` 用类型/API 封堵 Fence 序列分叉（只改这一个文件）

你是唯一的方案与代码作者。请直接产出**可合入的真实 Rust 代码**（完整文件替换，或精确 `old → new` 块），不要产出审计/矩阵/计划。

---

## 1. 仓库与基线

- 仓库：`oahcom/AiMemoryBrainArchitecture`，trunk 分支 `m12/rust-quality`，当前 head `017cc3a90`。
- 规范：`10-storage-consistency/storage-physical-consistency-contract.md`（263 行 + 2026-11-30 附录）。
- 目标 crate：`crates/memory-event-store-sqlite`，rust edition 2021，依赖 `rusqlite`、`serde_json`、`sha2`、`memory-domain`、`memory-event-store`。

## 2. 规范条款（带行号，必须逐条对上）

| 行号 | 原文要点 |
|---|---|
| 85 | 写集包含 "the Owner-issued commit sequence/cursor reference (**Storage persists it but does not mint it**)" |
| 175 | "The receipt MUST NOT fabricate D commit cursors, D ForgetFence generations, ..." |
| 190-198 | §6.1 单一权威：D 是 ForgetOperation/typed target/lineage/Scope/**单调 ForgetFence generation/cursor**/canonical suppression 的唯一逻辑签发者；"Storage-local Fence rows are derived, rebuildable projections. They MUST NOT **allocate an independent sequence/generation/cursor**"；"it never advances the logical generation itself" |
| 202 | 投影缺失/过期/损坏/回滚/覆盖不足 → fail closed；"may not be rebuilt by guessing from **local row order or namespace alone**" |
| 222 | 表格 D 行：Storage 可以 "Atomically persist D's supplied values"，MUST NOT "Mint canonical identity/cursor/Fence generation" |
| 248 | SC-11：PASS iff "D remains the only logical Fence issuer and Storage projection carries D's exact cursor/generation **without a local sequence**" |
| 267 | 现状差异记录：`forget_fence.rs` 的 `next_seq` 与 `memory-storage-sqlite` 的 `next_fence_sequence` 是两套 Storage 自有序列 |
| 287 | "Every accepted write MUST validate the current **D-issued logical fence** and I-issued PermissionEpoch before becoming durable" |
| 288 | "Storage MUST NOT independently generate, increment, reconstruct, or substitute authority sequence numbers" |
| 297 | "D is the sole logical Fence and Cursor issuer. I is the sole PermissionEpoch issuer. Storage is ... not an authority issuer." |
| 299-307 | 协议顺序：取 D 值 → 校验 → 进事务并与并发权威更新串行化 → 原子持久化 → 线性化点复核 → 耐久提交后才返回成功 |
| 309 | "Storage-generated database IDs, transaction counters, and physical sequence values **MUST NOT be exposed or interpreted as logical authority**." |
| 323-330 | `forget_fence.rs` 的 `forget_fence`/`next_seq` 必须改为只接收 D 供值；迁移不得把历史本地序列静默提升为 D 权威 |

## 3. 硬约束（违反即不可合入）

1. **只允许修改 `crates/memory-event-store-sqlite/src/lib.rs` 一个文件。**
   以下文件属于其他并行代理，**绝对禁止修改**：`src/authoritative_fence.rs`、`src/forget_fence.rs`、`crates/memory-event-store/src/lib.rs`、`crates/memory-storage-sqlite/**`、`crates/brain-cli/**`、`crates/memory-compiler/**`、`tests/*.rs`。
   ⇒ 你**不能**改 `ForgetFence`/`AuthoritativeFenceProjection`/`AuthorityRestoreGate` 的定义，也**不能**改 `EventStore` trait 的方法签名。
2. **现有全部调用点必须继续编译**（本 PR 不允许出现下游适配补丁）。必须继续编译的调用点清单见 §6。
3. 单 PR ≤ 400 行 diff。
4. 禁止 `#[allow(...)]` 抑制 clippy；禁止删除/弱化既有测试；禁止 `sleep`/轮询。
5. 验收命令必须全绿：
   ```
   cargo check --test -p memory-event-store-sqlite
   cargo clippy -p memory-event-store-sqlite --all-targets -- -D warnings
   cargo fmt -p memory-event-store-sqlite -- --check
   ```
6. **封堵必须是编译期**（类型系统 / 可见性 / 签名），不是运行时 `panic`、不是运行时 `Err` 兜底。允许在既有入口内部保留既有运行时校验，但"新封堵"本身必须是编译期生效。
7. 允许新增 `pub` 类型、允许把 `pub fn` 收窄为 `pub(crate)`（前提是 §6 的调用点不受影响）、允许把字段改为私有、允许改返回值类型（前提是 §6 调用点仍编译）。

## 4. `lib.rs` 现状（767 行）

结构（行号基于当前 head）：

```
1-7    crate doc + `pub mod payload; pub use payload::{PayloadEventStoreExt, StoredEvent};`
9-15   use memory_domain::{scopes_intersect, OpaqueId, ScopeRef};
       use memory_event_store::{AcceptedReceipt, EventEnvelope, EventStore, EventStoreError, ProcessingState};
17-39  fn enable_wal(&Connection) -> rusqlite::Result<()>            // 私有
41-43  pub struct SqliteEventStore { connection: Connection }         // 字段私有，无 Default/new/Clone
45-95  pub struct PendingCompileIntent {                              // 全部字段私有
           outbox_row: i64, event_row: i64, intent_kind: String,
           created_at: String, receipt: AcceptedReceipt,
           envelope: EventEnvelope, payload_bytes: Vec<u8>,
       }
       impl PendingCompileIntent {
           pub fn outbox_row(&self) -> i64
           pub fn event_row(&self) -> i64
           pub fn intent_kind(&self) -> &str
           pub fn created_at(&self) -> &str
           pub fn receipt(&self) -> &AcceptedReceipt
           pub fn envelope(&self) -> &EventEnvelope
           pub fn payload_bytes(&self) -> Vec<u8>
       }
97-133 impl SqliteEventStore { pub fn open(impl AsRef<Path>) -> Result<Self, EventStoreError>;
                               pub fn in_memory() -> Result<Self, EventStoreError>; }
135-164 fn initialize(&self)   // BEGIN IMMEDIATE; CREATE TABLE accepted_events / event_payloads / compile_outbox;
                               // INSERT OR IGNORE INTO compile_outbox SELECT ... FROM accepted_events; COMMIT;
166-172 fn encode / fn decode
174-179 fn validate_scope
181-201 fn validate_envelope
203-211 fn scope_allowed
213-220 fn row_id(&OpaqueId) -> Result<i64>          // 从 "event:<n>" 前缀解析物理 rowid
222-238 fn receipt(row_id, accepted_at, payload_digest, state_json) -> Result<AcceptedReceipt>
           // event_id = OpaqueId::new(format!("event:{row_id}"))
           // receipt_id = OpaqueId::new(format!("receipt:{row_id}"))
240-246 fn now() -> String { SystemTime::now()...as_nanos().to_string() }
248-323 pub fn pending_compile_intents(&self) -> Result<Vec<PendingCompileIntent>, EventStoreError>
           // SQL: SELECT o.outbox_row, o.event_row, o.intent_kind, o.created_at, e.payload_digest,
           //             e.envelope_json, e.processing_state_json, p.payload_bytes, p.verified_digest
           //      FROM compile_outbox o JOIN accepted_events e JOIN event_payloads p
           //      ORDER BY o.created_at ASC, o.outbox_row ASC
           // 每行重算 payload::digest 与三个 digest 比对，不一致返回 PayloadIntegrityMismatch
326-454 impl EventStore for SqliteEventStore { fn accept(&mut self, EventEnvelope, &[ScopeRef]) -> Result<AcceptedReceipt,_>;
           fn status(&self, &OpaqueId, &[ScopeRef]) -> Result<Option<AcceptedReceipt>,_>;
           fn replay(&mut self, &OpaqueId, &[ScopeRef]) -> Result<AcceptedReceipt,_>; }
           // accept: Immediate 事务 → 幂等查 (producer_actor_ref, idempotency_key) → scope_allowed + digest 比对
           //         → INSERT accepted_events → INSERT compile_outbox → Self::receipt(...) → commit
456-843 #[cfg(test)] mod tests { ... }   // 14 个既有测试，其中 2 个直接访问私有字段：
           //   :537  assert_eq!(intents[0].event_row, first_row);   // first_row: i64
           //   :616  assert_eq!(intents[0].created_at, receipt.accepted_at);
844-848 /// D-authoritative ForgetFence projection ...
           pub mod authoritative_fence;
           pub mod forget_fence;
```

`src/authoritative_fence.rs` 关键签名（**不可改**）：
```rust
pub struct AuthoritativeFenceProjection {   // 全部字段 pub —— 外部可自由构造
    pub namespace_key: String, pub d_fence_generation: u64, pub d_commit_cursor: u64,
    pub i_permission_epoch: u64, pub reason_digest: String,
}
pub struct AuthorityWatermarks { pub max_d_fence_generation: u64, pub max_i_permission_epoch: u64 }
pub struct AuthorityRestoreGate { pub required_d_fence_generation: u64, pub required_i_permission_epoch: u64 }
pub struct AuthoritativeForgetFence { path: PathBuf }
impl AuthoritativeForgetFence {
    pub fn open(impl AsRef<Path>) -> Result<Self, AuthoritativeFenceError>;
    pub fn authority_watermarks(&self) -> Result<AuthorityWatermarks, _>;
    pub fn is_namespace_fenced(&self, &str) -> Result<bool, _>;
    pub fn apply_projection(&self, &AuthoritativeFenceProjection) -> Result<AuthorityWatermarks, _>;
    pub fn restore_backup_with_gate(&self, backup, live, &AuthorityRestoreGate) -> Result<usize, _>;
}
```

`src/forget_fence.rs` 关键签名（**不可改**）：
```rust
pub struct ForgetFence { path: PathBuf }
impl ForgetFence {
    pub fn open(impl AsRef<Path>) -> Result<Self, ForgetFenceError>;
    pub fn open_existing(impl AsRef<Path>) -> Result<Self, ForgetFenceError>;
    pub fn record_forget(&self, namespace_key: &str, reason_digest: &str) -> Result<i64, ForgetFenceError>;
    pub fn restore_backup(&self, backup, live) -> Result<usize, ForgetFenceError>;
}
// 内部 fence_meta.next_seq 是 Storage 自铸的单调序列 —— 这是分叉的一半
```

`crates/memory-event-store/src/lib.rs` 的 trait（**不可改**）：
```rust
pub trait EventStore {
    fn accept(&mut self, envelope: EventEnvelope, scope: &[ScopeRef]) -> Result<AcceptedReceipt, EventStoreError>;
    fn status(&self, event_id: &OpaqueId, scope: &[ScopeRef]) -> Result<Option<AcceptedReceipt>, EventStoreError>;
    fn replay(&mut self, event_id: &OpaqueId, scope: &[ScopeRef]) -> Result<AcceptedReceipt, EventStoreError>;
}
pub struct AcceptedReceipt { pub event_id: OpaqueId, pub receipt_id: OpaqueId,
                             pub accepted_at: String, pub payload_digest: String,
                             pub processing_state: ProcessingState }
```

## 5. 我在 `lib.rs` 里找到的绕过路径（请逐条处置并写进差异表）

- **B1（核心）**：`impl EventStore for SqliteEventStore::accept` 的持久化写集**完全不观察 D-issued Fence generation/cursor，也不观察 I-issued PermissionEpoch**。签名 `(envelope, scope)` 里没有位置承载权威证据，所以**编译器保证了这个绕过永远存在**——任何调用方都能不经过 D 直接落库。对应规范 287/288/297/299-307。
- **B2**：`SqliteEventStore::open`/`in_memory` 造出的 store 没有任何"已挂载 D 权威"的状态，也没有任何类型状态区分"未挂载"。`accept` 因此天然无门槛。
- **B3**：`PendingCompileIntent::outbox_row()` / `event_row()` 把 SQLite `AUTOINCREMENT` 物理计数器以裸 `i64` 暴露给调用方（`brain-cli` 直接打印、测试直接比较）。对应规范 309 "Storage-generated database IDs ... MUST NOT be exposed or interpreted as logical authority"。
- **B4**：`pending_compile_intents()` 用 `ORDER BY o.created_at ASC, o.outbox_row ASC`，而 `created_at` 来自 `SystemTime::now().as_nanos()`。墙上时钟不是单调权威：NTP 回拨 / 跨重启会让排序与接受顺序相反（两套序列：时钟 vs 物理行号）。对应 202 "may not be rebuilt by guessing from local row order"。
- **B5**：`Self::receipt()` 用 `format!("event:{row_id}")` / `format!("receipt:{row_id}")` 把物理 rowid 编码进 Owner 收据身份。对应 309 与 175。**注意**：`row_id()` 反向解析被全部测试与 `brain-cli` 依赖，这一条若改动会大面积破面，请评估后给结论（可以判为 OUT-OF-SCOPE 并写明理由，但要在差异表里出现）。
- **B6**：`pub mod forget_fence;` 让本地 `next_seq` 铸造面成为本 crate 公开 API 的一部分。但 `tests/forget_fence.rs:1` 与 `tests/forget_fence_real_schema.rs:12,14` 依赖该路径，**不能收窄可见性**。请给出在只改 `lib.rs` 前提下的可行处置（例如在 crate 根加 `#[deprecated]` 门面 / 新增 D-权威入口并在文档与类型上标注旧路径为 legacy），并说明为什么它不构成新的运行时兜底。

## 6. 必须继续编译的调用点（全量，来自 `git grep`）

**`PendingCompileIntent` 的消费方**
- `crates/brain-cli/src/main.rs:582` `event_store.pending_compile_intents()`；`:584-592` `.iter().find(|intent| intent.receipt().receipt_id == ...)`；`:596-599` `eprintln!("... (outbox row {})", pending_intent.outbox_row())` ⇒ `outbox_row()` 的返回类型必须实现 `std::fmt::Display`。
- `crates/brain-cli/tests/event_store_acceptance.rs:272` `assert_eq!(first_intent.intent_kind(), "compile")`；`:274` `first_intent.payload_bytes()`；`:285` `assert_eq!(first_intent.outbox_row(), second_intent.outbox_row())`；`:286` `assert_eq!(first_intent.event_row(), second_intent.event_row())`；`:290` `payload_bytes()` 比较 ⇒ 两个 accessor 的返回类型必须实现 `Debug + PartialEq`（`assert_eq!` 需要）。
- `crates/memory-compiler/src/lib.rs:297` `fn f(intent: &memory_event_store_sqlite::PendingCompileIntent)`；只用 `receipt()` / `payload_bytes()` / `envelope()`。
- `crates/memory-compiler/tests/event_store_digest_compat.rs`、`crates/memory-compiler/src/lib.rs:2116,2147`（`#[cfg(test)]`）。

**`SqliteEventStore` 的构造点**
- `crates/brain-cli/src/main.rs:540`、`crates/brain-cli/tests/e2e_vs_01_vertical_slice.rs:303,356`、`crates/brain-cli/tests/event_store_acceptance.rs:109,117,234,254`、`crates/memory-compiler/src/lib.rs:2108,2135`、`crates/memory-compiler/tests/event_store_digest_compat.rs:37`、`tests/resilience.rs:76,84,99,143,155,165,193,210,232,280,+1`、`tests/forget_fence_real_schema.rs:123,187,247`、`src/payload.rs:341,350,363,379,417,438,465,521`、`src/lib.rs` 自身测试 16 处。
  ⇒ `open`/`in_memory` **签名不能变**。

**fence 模块消费方**
- `crates/brain-cli/tests/e2e_vs_01_vertical_slice.rs:13-14,325-351` 构造 `AuthoritativeFenceProjection { .. }` 字面量并调 `apply_projection` / `restore_backup_with_gate`。
- `crates/brain-cli/tests/f_tc_contract_matrix.rs:5-6,318-357` 同上。
- `tests/forget_fence.rs`、`tests/forget_fence_real_schema.rs` 用 `memory_event_store_sqlite::forget_fence::{ForgetFence, ForgetFenceError}`。

## 7. 我已评估过的候选方案（请你裁决，可以否掉并给更好的）

- **方案 A — 类型状态封堵**：`SqliteEventStore<S = Admitted>`，`open()` 返回 `Unadmitted`，只有 `admit(&FenceAuthority) -> Admitted` 才实现 `EventStore`。
  破面：`let mut store = SqliteEventStore::open(p)` 之后直接 `accept` 的所有点全部编译失败（≥40 处，含不可改文件）。**我判断不可行**，请复核。
- **方案 B — `open(path, authority)` 加必填参数**：同上破面。**不可行**。
- **方案 C — 新增密封票据 + 新增 `accept_admitted(..., &FenceAdmission)`，旧 `accept` 保留**：零破面，但旧路径仍然可绕过 ⇒ 不构成封堵。除非能让旧路径"必然失败"且是编译期——我找不到办法。
- **方案 D — 只封堵本文件拥有的值类型**：把 `outbox_row()` / `event_row()` 的返回类型从裸 `i64` 换成字段私有的密封 newtype（`pub struct CompileOutboxRow(i64)` / `pub struct AcceptedEventRow(i64)`，实现 `Debug/PartialEq/Eq/Display`，构造函数 `pub(crate)` 或私有），并把 `pending_compile_intents()` 的 `ORDER BY` 去掉墙上时钟依赖。零破面（§6 全部调用点仍编译），编译期让调用方无法伪造、无法把物理计数器当逻辑 cursor 传递、无法参与算术。
  这一条只覆盖 B3/B4，不覆盖 B1/B2。

**请你裁决**：在"只改 lib.rs + 零下游破面 + 编译期封堵"三重约束下，B1/B2 到底能不能做到？如果能，给出确切机制（必须是编译器强制，不是运行时 `Err`）；如果不能，请明确写出为什么不可能，并把 B1/B2 的处置定为"本 PR 不做 + 归属哪个并行代理的文件（`forget_fence.rs` / `authoritative_fence.rs` / `memory-event-store/src/lib.rs`）+ 留下什么类型级锚点让那个代理能接上"。**不要用运行时兜底冒充编译期封堵。**

## 8. 你要交付的东西（按顺序，逐字给出）

1. **裁决**：B1–B6 每条一句话结论（`SEALED-IN-THIS-PR` / `OUT-OF-SCOPE + 归属文件 + 理由`）。
2. **完整替换文件**：`crates/memory-event-store-sqlite/src/lib.rs` 的全文（含 `#[cfg(test)] mod tests`）。不要给片段，不要省略号。若你选择 old→new 块，必须每块带唯一上下文且给出完整块。
3. **新增 `#[cfg(test)]` 回归测试**（放在同一个 `mod tests` 里），至少覆盖：
   - 密封 newtype 不能被外部伪造 —— 用"编译期不可构造"的可断言形式表达（例如在测试里用 `compile_fail` doctest 或注释化的负向断言 + 一个正向断言证明 accessor 返回的类型没有 `pub` 构造器/没有 `From<i64>`/没有 `Default`）。**注意：`compile_fail` doctest 在 `cargo test --lib` 下不跑；请改用能真正跑起来的正向断言，并在注释里写明负向断言的验证命令。**
   - `pending_compile_intents()` 在"墙上时钟回拨"下的排序仍等于接受顺序（可通过直接 UPDATE `compile_outbox.created_at` 制造回拨，断言顺序不变）。
   - 既有 14 个测试全部保留且语义不变。
4. **差异表**（Markdown，四列）：`规范行号 | 代码位置（file:line，指改后行号）| 修复动作 | 为什么是编译期而非运行时`。
5. **受影响调用方清单**：逐个列出 `file:line` + 是否需改动（本 PR 目标：全部"无需改动"）+ 若需改动的原因。
6. **PR 正文**（Markdown），必须包含：
   - 标题（≤70 字符）
   - `## Summary` / `## Changes` / `## Verification`（贴三条命令）
   - `- Work Item ID: AID-XXXX`（占位符即可，我会用 `scripts/ci/claim_work_item.py` 取真号）
   - `AI-assisted work: YES`
   - `Related issue(s): #1211, #1125` （占位，按需调整）
   - `Session evidence reference(s):`（占位符）
   - **三列 mapping 表**：`Spec clause (line) | Implementation | Test`
   - `## Risk` 与 `## Rollback`
7. **行数自检**：给出 diff 行数估算，确认 ≤ 400。

## 9. 输出纪律

- 只输出 Rust 代码 + Markdown，不要解释你的思考过程。
- 不要写"如果你愿意我可以…"这类收尾。
- 若某个约束导致你无法给出可合入代码，直接说明是哪个约束、并给出在该约束下能达到的最大封堵面（仍然必须是真实可编译代码）。
