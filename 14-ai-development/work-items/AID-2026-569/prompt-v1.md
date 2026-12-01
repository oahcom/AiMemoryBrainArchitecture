# 任务：把 G-CON-14「栅栏关闭后迟到派生不得可见」从 OPEN 落成可执行规格 + Rust 实现 + 测试

你是本仓库（`AiMemoryBrainArchitecture`，Rust workspace 多 crate）的核心作者。这是唯一一次投递，请**一次给出完整最终交付物**：全部是可编译/可粘贴的最终内容，不要占位符、不要「此处略」、不要伪代码。

## 0. 硬约束

- 只允许动三处：`06-memory-context/context-reconciliation.md`（规格）、`crates/memory-context/src/*`（实现）、`crates/memory-context/tests/*`（测试）。不得新增依赖（只用 `serde`/`std`，`memory-domain` 已有）；不得开新 crate；不得改 governance/CI 文件。
- **公共 API 只增不改**：现有 11 个 `crates/memory-context/tests/*.rs` 集成测试必须继续编译通过、不改变语义。
- 代码风格：`rustfmt` 默认格式、`clippy` 无 warning（`-D warnings` 级别）、库代码不用 `unwrap()`/`expect()`（`tests/` 里可以用 `expect`）。
- 中文思考、英文代码与英文标识符；文档正文英文（该文档现有语言是英文）。

## 1. 权威原文（`06-memory-context/context-reconciliation.md`）

第 207 行（9.3 并发/故障矩阵中的一行）：

```
| G-CON-14 | Late derivative after fence | D registration barrier/dependency ledger and final publication gate | No visibility after closed barrier; unknown registration/atomicity remains OPEN and blocks publication | ProducerWorkItemId, registration sequence, fence, dependency receipt, terminal disposition |
```

第 209 行（矩阵后的实现限制说明，必须尊重）：

```
Important implementation limitation: G can specify the winner rule but cannot claim it is executable until D and Storage/Consistency define and prove the atomic registration/fence/visibility boundary. A G-local check followed by an independent head write is not sufficient.
```

9.5 OPEN items 中与本任务相关的两条（必须仍被视为 OPEN，除非本实现能给出可判定证据）：

```
| G35-O-01 | D producer-class/work-item registration and fence-install linearization; durable receipts and crash/retry semantics | D + E + Storage/Consistency | Keep derivative work private; no public head advance or delivery if gate cannot be proven |
| G35-O-02 | Atomic/recoverable boundary coupling D dependency registration + PublishDerivedIfFenceCurrent to G Context visibility | D + Storage/Consistency + G | No independent G-local check-then-publish |
```

判定尺度：本次实现只把 G 侧「可判定的拒绝规则 + fail-closed 拒绝路径」落成代码与测试；**不得**宣称 D/Storage 的原子注册或崩溃恢复已被证明（那两条 OPEN 保持 OPEN 的措辞必须保留）。实现要能表达并拒绝「未知注册」「未知原子性」，而不是假装知道。

## 2. 现状代码（`crates/memory-context/src/lib.rs`，约 4700 行，单文件）

已有的相关公开类型（**不可改名、不可删字段**）：

```rust
pub struct ContextHead { pub context_id: OpaqueId, pub version: Option<ContextVersionId>, pub sequence: u64 }
pub struct CanonicalWatermark { pub source: String, pub partition: String, pub revision: u64 }
pub enum EntryState { Active, Retracted, Superseded, Expired }
pub struct ContextBudgetSummary { pub entry_count: usize, pub rendered_bytes: usize }
pub struct ContextEntryVersion {
    pub entry_id: OpaqueId, pub memory_id: OpaqueId, pub memory_version_id: OpaqueId,
    pub revision: u64, pub state: EntryState, pub tier: ContextTier, pub priority: i32,
    pub activation_reason: String, pub rendered_content: String,
    pub source_refs: Vec<OpaqueId>, pub evidence_refs: Vec<OpaqueId>,
    pub epistemic_qualifiers: Vec<String>, pub content_hash: String,
    pub rendered_bytes: usize, pub valid_time: Option<TimeValue>, pub temporal_ref: Option<TemporalRef>,
}
pub enum ContextOperation { AddEntry{operation_id,entry}, ReplaceEntry{operation_id,entry,expected_revision}, RemoveEntry{operation_id,entry_id,expected_revision}, ReorderEntries{operation_id,entry_ids} }
pub enum ChangeSetStatus { Prepared, Committed, Rejected, Superseded, Abandoned }
pub struct ContextChangeSet {
    pub change_set_id: ChangeSetId, pub context_id: OpaqueId,
    pub base_version: Option<ContextVersionId>, pub target_version: Option<ContextVersionId>,
    pub operations: Vec<ContextOperation>, pub reason: String, pub actor_ref: ActorRef,
    pub created_at: String, pub idempotency_key: String, pub payload_hash: String,
    pub policy_epoch: u64, pub status: ChangeSetStatus,
    pub correlation_id: Option<String>, pub causation_id: Option<String>, pub result_ref: Option<String>,
}
pub struct ContextVersion {
    pub context_version_id: ContextVersionId, pub context_id: OpaqueId, pub sequence: u64,
    pub parent_version_id: Option<ContextVersionId>, pub snapshot_ref: String, pub snapshot_hash: String,
    pub schema_version: String, pub scope_fingerprint: String,
    pub canonical_watermarks: Vec<CanonicalWatermark>, pub policy_epoch: u64,
    pub committed_change_set_id: ChangeSetId, pub committed_at: String, pub actor_ref: ActorRef,
    pub reason: String, pub entry_count: usize, pub budget_summary: ContextBudgetSummary,
}
pub struct ContextSnapshot { pub identity: ContextIdentity, pub context_version: u64,
    pub entries: Vec<ContextEntry>, pub tombstones: Vec<ContextTombstone>,
    pub operation_records: Vec<ContextOperationRecord>, pub rendered_bytes: usize }
pub struct ContextEntry { entry_id, memory_id, memory_version_id, tier, priority,
    activation_reason, rendered_content, source_refs, evidence_refs,
    epistemic_qualifiers, content_hash, rendered_bytes }
pub fn build_context(identity: ContextIdentity, context_version: u64, budget: ContextBudget, candidates: Vec<ContextCandidate>) -> Result<ContextSnapshot, ContextError>;
pub fn commit_change_set(head: &ContextHead, change_set: ContextChangeSet, current_entries: &[ContextEntryVersion], idempotency: &mut IdempotencyLog, authorization_epoch: u64, metadata: VersionMetadata) -> Result<CommitOutcome, ContextError>;
pub fn prepare_delivery_intent(delivery_id: OpaqueId, snapshot: &ContextSnapshot) -> Result<DeliveryIntent, ContextError>;  // 产出 DeliveryVisibility::PrivatePendingPublicationGate
pub fn validate_snapshot(snapshot: &ContextSnapshot) -> Result<(), ContextError>;
pub struct ContextVersionId(String);  // ContextVersionId::new(impl Into<String>) -> Result<Self, ContextError>; ::as_str()
pub struct ChangeSetId(String);       // 同上
```

`ContextError` 是一个很大的 enum（约 60 个变体，`#[derive(Clone, Debug, Eq, PartialEq)]`），`Display` 实现是 `write!(formatter, "{self:?}")`，并 `impl std::error::Error`。**新增变体必须保持 `#[derive(Clone, Debug, Eq, PartialEq)]` 可满足**：字段只能用 `String`/`u64`/`OpaqueId`/`ContextVersionId` 这类 `Eq` 类型，不要塞 `&'static str` 之外的借用、不要 `f64`。

文件末尾的模块声明与再导出形态（照此风格追加）：

```rust
pub mod delivery_ledger;
pub use delivery_ledger::{...};
pub mod delivery_lifecycle;
pub use delivery_lifecycle::{AckOutcome, DeliveryLifecycle, DeliveryRecord, DeliveryState};
...
```

`OpaqueId::new(impl Into<String>) -> Result<OpaqueId, DomainError>`（来自 `memory-domain`），测试里常见写法 `OpaqueId::new("x").expect("...")`。

现有测试目录（不得修改，只能新增文件）：`budget_vector.rs`、`content_hash_integrity.rs`、`delivery_attempt_ledger.rs`、`delivery_lifecycle.rs`、`e2e_negative_paths.rs`、`e2e_store_to_context.rs`、`forget_excludes_from_context.rs`、`marginal_coverage_selection.rs`、`observability.rs`、`sufficiency_report.rs`。

`forget_excludes_from_context.rs` 的既有语义（**新测试不得与之冲突**）：用真实 `MemoryStore<SqliteMemoryStorage>` 写两个 memory，`forget_memory` 一个，再 `build_context`，断言被 forget 的那个不进 `entries`、兄弟条目仍在、且渲染内容里没有 `secret`。

## 3. 要交付什么

### 3.1 规格收敛（文档）

在 `06-memory-context/context-reconciliation.md` 的 9.3 节里收敛 G-CON-14 为**可执行规则**，并给出：

1. G-CON-14 那一行的替换文本（保持表格列数不变；`Required outcome` 列要写成可判定的规则，`Evidence` 列保留原有证据集并补齐 `barrier closed sequence`、`dependency receipt verdict`、`terminal disposition`）。
2. 9.3 表格之后、209 行那段「Important implementation limitation」之前（或之后，你决定并说明锚点），新增小节 **9.3.1 Late derivative admission rule (G-CON-14)**，内容必须逐条可执行：
   - **late 的定义**：以什么序列/游标为界。要求：栅栏 `F` 携带 `barrier_sequence`（D 注册序列的单调序号）；派生 `P` 携带 `registration_sequence`；当栅栏已关闭且 `P.registration_sequence <= F.barrier_sequence` 视为「栅栏内派生」（允许继续走既有可见性闸门），`P.registration_sequence > F.barrier_sequence` 或派生在栅栏关闭后才被注册（`registered_after_close == true`）即 **late**，拒绝并不得进入可见上下文。栅栏对某个 lineage/Scope 生效的匹配规则要写清楚（按 `context_id` + 受影响 lineage 集合判定；集合为空/未知则 fail closed）。
   - **未知即拒绝**：注册未知（依赖账本无该 `ProducerWorkItemId` 记录）、注册序号未知/间隙、原子性 receipt 缺失或不可验证、栅栏关闭序列未知 —— 一律 `Blocked`，**不得**按「乐观通过」或「按最后已知状态通过」处理；禁止 check-then-write（引用 209 行的限制）。
   - **错误类型与对外可见性**：明确 4 类终止处置（`Published` / `RejectedLateDerivative` / `BlockedUnknownRegistration` / `BlockedUnknownAtomicity`），并写清：非 `Published` 时产物保持私有（不进入 `ContextSnapshot.entries`、不产生 `DeliveryIntent` 可发送态、不推进 head），对外只暴露一个稳定的错误/处置标识，不复述被遗忘内容、不泄露 lineage 细节。
   - **优先级**：与 Forget 栅栏的先后关系（Forget 已即时 deny，迟到派生即便先到也仍被 deny）；并写明「本规则只证明 G 侧拒绝路径，D/Storage 原子注册与崩溃恢复仍是 OPEN（G35-O-01/G35-O-02）」。
3. 更新 9.6/9.5 里必要的措辞：允许把该行的状态从「CONTRACT SPECIFIED / IMPLEMENTATION AND EXECUTION NOT VERIFIED」细化到「G-side executable rejection rule implemented and unit-tested; D/Storage atomicity still OPEN」，但**不得**把 G35-O-01/G35-O-02 标成关闭。

### 3.2 Rust 实现

新增文件 `crates/memory-context/src/publication_gate.rs`，实现上面的规则。建议（可微调，但需自洽、可测）：

- `FenceScope`/`RegistrationBarrier`：`barrier_id`、`context_id`、`barrier_sequence: u64`、`closed_at: String`、`affected_lineages: Vec<String>`（或 `Vec<OpaqueId>`）。
- `DependencyLedger`：`HashMap<String /*producer work item id*/, RegistrationRecord>`；`RegistrationRecord { registration_sequence: u64, atomicity_receipt: Option<String>, registered_at: String }`；提供 `record(...)`、`lookup(&str) -> RegistrationLookup::{Known(record), Unknown}`。
- `DerivativePublication { producer_work_item_id: String, context_id: OpaqueId, registration_sequence: Option<u64>, lineages: Vec<String>, registered_after_close: bool }`（用 `Option<u64>` 表达「注册序号未知」）。
- `TerminalDisposition { Published, RejectedLateDerivative { .. }, BlockedUnknownRegistration { .. }, BlockedUnknownAtomicity { .. } }`（`Clone, Debug, Eq, PartialEq, Serialize, Deserialize`）。
- 入口函数（**纯函数、无 IO、可序列化**）：`evaluate_derivative_publication(barrier: Option<&RegistrationBarrier>, ledger: &DependencyLedger, publication: &DerivativePublication) -> TerminalDisposition`；
  以及把结果施加到上下文可见性的入口：`admit_derived_snapshot(barrier, ledger, publication, mut snapshot: ContextSnapshot) -> Result<ContextSnapshot, ContextError>` —— `Published` 才原样返回并对每个 entry 校验不违反栅栏；其余三种处置返回 `Err(ContextError::...)` 且**不修改**入参快照（值语义天然保证，但要显式断言私有性在测试里）。错误变体：`ContextError::LateDerivativeAfterClosedBarrier { producer_work_item_id: String, registration_sequence: u64, barrier_sequence: u64 }`、`UnknownDerivativeRegistration { producer_work_item_id: String }`、`UnknownDerivativeAtomicity { producer_work_item_id: String }`、`AmbiguousDerivativeBarrierScope { context_id: String }`（或等价命名）。
- 该模块不得依赖 sqlite/store，不得读时钟（`closed_at` 由调用方给），保证测试确定性。
- 在 `lib.rs` 追加 `pub mod publication_gate;` 与 `pub use publication_gate::{...};`，并在 `ContextError` 里加新变体。

**注意边界**：`memory-context` 不负责写 head；`admit_derived_snapshot` 只做可见性准入，不推进版本。文档里要写明这一点（否则违背 209 行）。

### 3.3 测试

新增 `crates/memory-context/tests/late_derivative_after_fence.rs`，至少 6 个 `#[test]`：

1. `late_derivative_after_closed_barrier_is_rejected`：栅栏关闭（barrier_sequence=7），派生注册序号 8 → `RejectedLateDerivative`，`admit_derived_snapshot` 返回 `Err(LateDerivativeAfterClosedBarrier)`，且返回前快照 `entries` 长度不变（用克隆断言私有性）。
2. `derivative_registered_inside_barrier_is_published`：注册序号 6 ≤ 7 且原子性 receipt 存在 → `Published`，快照原样进入可见上下文。
3. `unknown_registration_fails_closed`：账本无该 ProducerWorkItemId → `BlockedUnknownRegistration` + `Err(UnknownDerivativeRegistration)`。
4. `unknown_atomicity_fails_closed`：有注册记录但 `atomicity_receipt == None` → `BlockedUnknownAtomicity` + `Err(UnknownDerivativeAtomicity)`。
5. `registered_after_close_flag_is_late_even_with_low_sequence`：序号 3 但 `registered_after_close: true` → `RejectedLateDerivative`（证明「关闭后才注册」优先于序号大小）。
6. `normal_ordering_is_unaffected_and_composes_with_forget_semantics`：无栅栏（`None`）+ 已知注册 → `Published`；再用 `build_context` 编一个正常快照证明未受影响；并断言被拒的迟到派生不会把内容带进 `entries`（可与 `forget_excludes_from_context.rs` 的语义一致：被拒条目不在 `entries`、兄弟条目仍在）。

测试用 `OpaqueId::new(...)`，`ContextSnapshot` 用手写 `ContextEntry` 构造（`content_hash` 要用 `memory_context::content_hash_for(rendered)`，`rendered_bytes == rendered.len()`，否则 `validate()` 会失败）。

### 3.4 PR 正文

给一段 PR 正文（Markdown，中文或英文均可，但标题必须 `feat(context):` 开头），要求：说明规则语义、fail-closed 的三种拒绝、与 Forget 的关系、仍然 OPEN 的两项、测试清单、**不要出现裸文件路径**（用模块名/符号名/文档节号描述），末尾加一行「Required contexts: 23 expected, status pending CI」。

## 4. 输出格式（严格）

按顺序输出 5 个围栏块，块前一行标签，不要额外解说：

1. `=== DOC PATCH ===`：给出文档的替换/插入块 + 每块锚点说明（锚点用被替换的原文首行文字描述，不要行号）。
2. `=== LIB.RS PATCH ===`：精确的 3 段补丁（模块声明与 re-export 的追加行；`ContextError` 新变体插入位置；无需其它改动）。
3. `=== FILE: crates/memory-context/src/publication_gate.rs ===`：完整文件内容。
4. `=== FILE: crates/memory-context/tests/late_derivative_after_fence.rs ===`：完整文件内容。
5. `=== PR ===`：标题 + 正文全文。

最后确认：现有 11 个集成测试不需要修改，且新代码不引入新依赖。
