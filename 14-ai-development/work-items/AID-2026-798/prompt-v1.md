---
document_metadata:
  steward: "user-authorized operator (delegated by account owner)"
  domain: ai-development
  role: work-record

  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version:
        scheme: content-hash
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-798/prompt-v1.md"
        - "14-ai-development/work-items/AID-2026-798/session-evidence.md"
      revocation: null

    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "This file records the authorized task scope supplied to the authoring session. Its digest pins the bytes committed here; it does not attest that the session consumed these exact bytes."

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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "AID-2026-798"
      - "IssuedFence"
      - "fence issuer contract"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---
# 任务：在契约层用类型系统钉死「D 是唯一逻辑 Fence/Cursor 签发者」

你是本工作项的主理人（L1）。下面给出的原文就是事实基线，不要臆测未见过的代码。产出必须是**可直接合入的真实 Rust 代码**，不是审计报告、不是矩阵、不是计划。

## 0. 环境事实（已核实）

- 仓库：`oahcom/AiMemoryBrainArchitecture`，工作副本 `C:\Users\Administrator\AppData\Local\Temp\opencode\wt\gM05tr`，基线提交 `017cc3a90`（其祖先含任务书写的 `7115dd1df`）。
- 语言/工程：Rust，`edition = "2021"`，workspace resolver 2，无 `rust-toolchain` 钉版（用本机 stable）。
- 目标 crate：`crates/memory-event-store`，依赖只有 `memory-domain`（path）与 `serde = { version = "1", features = ["derive"] }`。
- **本轮唯一允许改动的文件：`crates/memory-event-store/src/lib.rs`**（当前 131 行 / 3611 字节）。
- 禁止改动的文件（已被另外三个并行代理独占，改了就产生冲突）：`crates/memory-event-store-sqlite/src/lib.rs`、`.../forget_fence.rs`、`.../authoritative_fence.rs`、`.../payload.rs`，以及 `memory-event-store-sqlite/tests/**`。
- 因此：**如果你新增的 trait 面需要实现方改动，优先用带默认实现的 trait 方法**（默认实现 fail-closed 返回 `Err(...)`），让 `SqliteEventStore` 一行都不用改。只有在类型上绝对无法回避时才给出实现方的最小 diff，并明确说明「为什么不能靠默认方法」。
- 已核实：全仓没有任何对 `EventStoreError` 的穷尽 `match`（只有 `map_err(|_| EventStoreError::X)` 构造与 `assert_eq!` 比较），**新增一个枚举变体是编译安全的**。
- 已核实：`memory_event_store` 的现有消费者——`crates/brain-cli/src/main.rs:22`、`crates/brain-cli/tests/e2e_vs_01_vertical_slice.rs:10`、`crates/brain-cli/tests/event_store_acceptance.rs:1`、`crates/memory-compiler/src/lib.rs:2052`、`crates/memory-compiler/tests/event_store_digest_compat.rs:5`、`crates/memory-event-store-sqlite/src/lib.rs:10`、`.../src/payload.rs:12`、`.../tests/forget_fence_real_schema.rs:11`、`.../tests/resilience.rs:7`。
- 已核实：`EventStore` **唯一实现方**是 `crates/memory-event-store-sqlite/src/lib.rs:326` 的 `impl EventStore for SqliteEventStore`（方法 `accept` / `status` / `replay`）。
- `memory-domain` 可用 API（只用得到这些）：`OpaqueId::new(impl Into<String>) -> Result<Self, DomainError>`、`OpaqueId::as_str(&self) -> &str`、`ScopeRef { scope_id: OpaqueId, scope_kind: ScopeKind, namespace_key: String }`、`ScopeKind`、`TimeValue`、`IssuerId`。

## 1. 规范 MUST 条款（`10-storage-consistency/storage-physical-consistency-contract.md`，行号即真实行号）

- L87：`Every accepted write MUST validate the current D-issued logical fence and I-issued PermissionEpoch before becoming durable.`
- L88：`Storage MUST NOT independently generate, increment, reconstruct, or substitute authority sequence numbers.`
- L89：`Fence validation and event publication MUST be serialized against concurrent authority changes.`
- L92：`Recovery MUST preserve monotonic authority state and MUST reject stale or conflicting snapshots.`
- L93：`Replicas MUST converge on the same authoritative ordering without independently inventing logical authority.`
- L195：`Storage-local Fence rows are derived, rebuildable projections. They MUST NOT allocate an independent sequence/generation/cursor, define target/lineage coverage, authorize reads/publication or declare Forget completion.`
- L198：`This candidate does not create a second Fence authority. A Storage projection stores the exact D-issued generation/cursor ... it never advances the logical generation itself.`
- L248（SC-11 判定行）：`PASS iff D remains the only logical Fence issuer and Storage projection carries D's exact cursor/generation without a local sequence; FAIL if Storage allocates or advances Fence authority.`
- L267（当前实现缺口，原文）：storage 侧存在 `canonical_forget_fences` 与本地 sequence-generation 代码，`crates/memory-event-store-sqlite/src/forget_fence.rs` 里也有 namespace-keyed `forget_fence` 表与 `next_seq` authority —— `These are implementation observations, not accepted architecture.`
- L297：`D is the sole logical Fence and Cursor issuer. I is the sole PermissionEpoch issuer. Storage is exclusively responsible for physical atomic persistence and participation in linearization coordination; it is not an authority issuer.`
- L301：`Obtain the authoritative D-issued Fence/Cursor and I-issued PermissionEpoch.`
- L307：`On failure or restart, recover from committed authoritative state; never synthesize replacement Fence, Cursor, or PermissionEpoch values.`
- L309：`Storage-generated database IDs, transaction counters, and physical sequence values MUST NOT be exposed or interpreted as logical authority.`

## 2. 契约层的真实缺口（已核实）

当前 `crates/memory-event-store/src/lib.rs` 全文（这是唯一要改的文件，逐字如下）：

```rust
//! Backend-neutral durable Event Store contract.
//! 事件接收是持久化边界，不等于编译或 Canonical Memory Commit。

use memory_domain::{OpaqueId, ScopeRef, TimeValue};

#[derive(serde::Serialize, serde::Deserialize, Clone, Debug, Eq, PartialEq)]
pub enum EventClassification {
    Observed,
    Reported,
    Planned,
    Predicted,
    Attempted,
    Outcome,
    Administrative,
    Unknown,
}

#[derive(serde::Serialize, serde::Deserialize, Clone, Debug, Eq, PartialEq)]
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

#[derive(serde::Serialize, serde::Deserialize, Clone, Debug, Eq, PartialEq)]
pub struct AcceptedReceipt {
    pub event_id: OpaqueId,
    pub receipt_id: OpaqueId,
    pub accepted_at: String,
    pub payload_digest: String,
    pub processing_state: ProcessingState,
}

#[derive(serde::Serialize, serde::Deserialize, Clone, Debug, Eq, PartialEq)]
pub enum ProcessingState {
    Pending,
    Suppressed,
    Processing,
    Compiled,
    DeadLetter,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub enum EventStoreError {
    CapacityUnavailable,
    IdempotencyConflict,
    ScopeMismatch,
    PermissionDenied,
    InvalidEnvelope,
    PayloadIntegrityMismatch,
    NotFoundOrNotVisible,
    TransactionUnavailable,
}

pub trait EventStore {
    fn accept(
        &mut self,
        envelope: EventEnvelope,
        scope: &[ScopeRef],
    ) -> Result<AcceptedReceipt, EventStoreError>;

    fn status(
        &self,
        event_id: &OpaqueId,
        scope: &[ScopeRef],
    ) -> Result<Option<AcceptedReceipt>, EventStoreError>;

    fn replay(
        &mut self,
        event_id: &OpaqueId,
        scope: &[ScopeRef],
    ) -> Result<AcceptedReceipt, EventStoreError>;
}

#[cfg(test)]
mod tests {
    use super::*;
    use memory_domain::{OpaqueId, ScopeKind};

    fn id(v: &str) -> OpaqueId {
        OpaqueId::new(v).unwrap()
    }
    fn scope() -> ScopeRef {
        ScopeRef {
            scope_id: id("s1"),
            scope_kind: ScopeKind::User,
            namespace_key: "user:s1".into(),
        }
    }

    #[test]
    fn accepted_receipt_is_not_a_compilation_receipt() {
        let receipt = AcceptedReceipt {
            event_id: id("e1"),
            receipt_id: id("r1"),
            accepted_at: "now".into(),
            payload_digest: "d1".into(),
            processing_state: ProcessingState::Pending,
        };
        assert_eq!(receipt.processing_state, ProcessingState::Pending);
    }

    #[test]
    fn envelope_requires_explicit_scope_and_idempotency_identity() {
        let envelope = EventEnvelope {
            event_kind: "observation".into(),
            source_type: "test".into(),
            source_id: id("source"),
            producer_actor_ref: id("actor"),
            scope_refs: vec![scope()],
            event_time: None,
            payload_ref: "payload".into(),
            payload_digest: "digest".into(),
            classification: EventClassification::Observed,
            idempotency_key: "op1".into(),
            retention_class: "default".into(),
            correlation_id: id("corr"),
        };
        assert_eq!(envelope.scope_refs.len(), 1);
        assert!(!envelope.idempotency_key.is_empty());
    }
}
```

缺口（逐条对上规范）：

1. 契约层**完全没有 fence / cursor 概念**：trait 不提 fence，于是「fence 从哪来」在类型层面无约束，实现方（`forget_fence.rs` 的 `next_seq`、`memory-storage-sqlite` 的 `canonical_forget_fences`）自然在本地自造序列 —— 违反 L88 / L297 / L309 / L248。
2. 契约把 `AcceptedReceipt` 完全 `pub` 开放 + `Deserialize`，等于任何实现方可以自造/反序列化出一份「已接受的权威引用」，没有任何类型证明它承载的是 D 签发的值 —— 违反 L307 / L309。
3. 没有让「D 签发的值」与「Storage 的派生投影」在类型上不可互换的机制，L195/L198 的「projection MUST NOT allocate an independent sequence」无法被编译器或测试捕捉。

## 3. 你要交付的东西（本条是唯一交付，缺一项即不合格）

把「D 是唯一逻辑 Fence/Cursor 签发者」变成**契约层的类型系统约束**：让 `EventStore` 的实现方**在类型上无法自造 fence 序列**。至少要做到：

- 引入一个**不可从外部构造**的 fence/cursor 承载类型（下称 `IssuedFence`，名字你定）：字段非公开、**没有 `pub fn new`**、**不实现 `Default`**、**不实现 `Deserialize`**、**不实现 `From<u64>` / `From<(u64,u64)>` 之类转换**；读取只能通过只读访问器。
- 唯一的铸造入口必须绑定「D 的签发能力」：用 **sealed trait 能力令牌**（`mod sealed { pub trait Sealed {} }` + `pub trait <Capability>: sealed::Sealed`）之类的机制，使得 crate 外（= 任何 Storage 实现方）**无法**实现该能力、因此**无法**调用铸造路径。
- `EventStore` 上新增的 fence 相关方法**只接受**该类型作为输入（`&IssuedFence`），**不得返回**该类型（返回的只能是公开数据形状的派生投影 `struct`）。**不得**出现 `new(fence)` / `set_fence(u64)` / `fence_generation: u64` 这类可注入入口，也不得有「fence 可选、缺省由实现方自拟」的形状（`Option<&IssuedFence>` 作为**输入**且语义是「调用方没有权威 fence ⇒ 必须 fail closed」可以，但要写清语义）。
- 必须覆盖单调性（L92）：契约层要能表达「拒绝 stale / regressing 的 D 值」，且该判定不能依赖本地行序。
- 新增的 trait 方法必须有**默认实现**（fail-closed，返回一个新增的 `EventStoreError` 变体，例如 `FenceAuthorityUnavailable`），从而 `SqliteEventStore` 零改动、零冲突。若你判定某处必须改实现方，给出最小 diff 并说明理由。
- 全部公开项写 doc 注释，并在 doc 里写 `MUST` / `MUST NOT` 句子，锚定规范行号（例如 `MUST NOT allocate or advance the logical generation (contract L195/L198/L248)`）。
- 中英文混排沿用现有风格：模块级注释中文，doc 注释英文。

## 4. 测试要求（`#[cfg(test)] mod tests`，不得删既有两条测试）

1. **不可构造性证明**：用 `compile_fail` doc-test 证明外部写 `memory_event_store::IssuedFence::new(1, 2)`、`IssuedFence { .. }` 字面量、`IssuedFence::default()` 都编译失败（每种写法一个块，或合并但要真能挡住）。同时在单测里加一条注释说明「本 crate 内可铸造、crate 外不可」，并用 crate 内 test 能力令牌走通铸造 → 断言访问器读回原值。
2. **单调性**：同一 scope 上先 apply 较高 generation，再 apply 更低 generation 必须被拒绝（`Err`），且已持久值不被覆盖（用投影读回断言）。
3. **默认实现 fail-closed**：用一个只实现 `accept`/`status`/`replay` 的最小 fake 实现方（不实现任何 fence 方法），断言 fence 相关方法返回 `Err(EventStoreError::FenceAuthorityUnavailable)` —— 这条同时证明「实现方不接 fence 也能编译」，即零适配可行。
4. 既有两条测试必须继续通过（原样保留，可移动位置）。

## 5. 硬性工程约束（会被 CI 拦）

- `cargo check --workspace` 通过。
- `cargo clippy -p memory-event-store --all-targets -- -D warnings` 零告警：注意 `dead_code`、`unused`、`needless_pass_by_value`、`derivable_impls`、`wrong_self_convention`、`doc_lazy_continuation`、`len_without_is_empty`。
- `cargo fmt -p memory-event-store -- --check` 通过：**你输出的代码必须是 rustfmt 默认风格**（4 空格缩进、行宽 100、行尾无空格、文件末尾保留换行）。不要用 `#[rustfmt::skip]`。
- 不许加 `#[allow(...)]` 糊过 clippy，不许删/弱化测试。
- 单 PR ≤ 400 行 diff。

## 6. 输出格式（严格按这三个标记块给，不要额外寒暄）

```
<<<FILE crates/memory-event-store/src/lib.rs>>>
（完整文件内容，一字不省，可直接落盘）
<<<END>>>

<<<IMPACT>>>
受影响实现方清单（`impl EventStore for` 全部命中项 + 每个消费者的编译影响判定），每项给出：文件:行 / 是否需要改 / 最小适配 diff（不需要改就写 `no change required` + 一句原因）。
<<<END>>>

<<<PR>>>
PR 标题 + 完整正文，正文必须含：
- 三列 mapping 表：`规范行号 | 契约位置（文件:符号） | 修复动作`
- 受影响实现方清单
- 验证命令与预期结果
- `- Work Item ID: AID-XXXX`
- `AI-assisted work: YES`
- `Related issue(s):`
- `Session evidence reference(s):`
<<<END>>>
```

若你认为有更硬的封堵方式（例如让 `AcceptedReceipt` 也无法被自造、或把 capability 与 scope 绑定），**直接采用并在 PR 正文里说明取舍**；不要给多套方案让选，给一套你认为最硬的，写完整代码。

最后一行输出：`CONV_MARKER: fence-issuer-contract-v1`。