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

# M11 分区：agent-integration 的 Session H 协商层（真实 Rust 代码 + 测试）

我给你钉死了分区：**`crates/agent-integration/` 与 `07-agent-integration/`**。不碰 MA / SO，不碰其它 crate，不再开元治理 PR。你只产出可直接编译通过的 Rust 代码与测试。

## 1. 现状（我实测）

```text
crate: crates/agent-integration
lib:   src/lib.rs  1,658 行 / 56,851 B
tests: tests/context_snapshot_delivery.rs   (2)
       tests/delivery_lifecycle.rs          (19)
       tests/file_adapter_persistence.rs     (6)
lib 内 #[cfg(test)] mod tests                (36)
合计 63 条，cargo test -p agent-integration → 全绿
```

依赖只有：

```toml
[dependencies]
memory-context = { path = "../memory-context" }
memory-domain  = { path = "../memory-domain" }

[dev-dependencies]
serde_json = "1"
```

已存在的类型（逐字，供你精确引用）：

```rust
pub enum CapabilityTier { Tier1, Tier2, Tier3 }

pub enum AdapterOperation {
    SubmitScopedTelemetry, RequestActiveRecall,
    InsertMiddlewareMemorySlot, AttestMiddlewareApplication,
    ObserveFullInferenceBoundary, ApplyFullBoundaryMemory,
    AttestFullBoundaryApplication, ReconcileSnapshotAndDelta,
}

impl AdapterOperation {
    pub const fn required_tier(self) -> CapabilityTier { ... }
}

pub fn authorize(actual: CapabilityTier, operation: AdapterOperation) -> Result<(), AdapterError>;

pub enum AdapterError {
    TierInsufficient { required: CapabilityTier, actual: CapabilityTier },
    ProtectedRegionMutation(ContextRegion),
    RequestAlreadyFrozen,
    SessionDisconnected { session_id: String },
    VersionMismatch { expected: u64, received: u64 },
    VersionGap { current: u64, received: u64 },
    InvalidSnapshot { reason: String },
    VersionExhausted,
    IllegalStateTransition { from: DeliveryState, to: DeliveryState },
    AppliedRequiresAttestation,
    AppliedVersionMismatch { expected: u64, received: u64 },
    EmptyIdentity { field: &'static str },
    ProtectedRegionLeak { marker: &'static str },
    BudgetExceeded { limit: usize, actual: usize },
    NotFrozen,
    InvalidRegionDigest,
    // ...（其余变体见 lib.rs，别重复定义）
}
```

`src/lib.rs` 顶部注释明确写着：本 crate **不做** BMCP negotiation。也就是协商层目前**完全缺失**。

## 2. 规格依据（本仓 `07-agent-integration/adapter-capability-tiers.md`）

文档里的原话（我摘录，不解释）：

- `L212 Session H: Negotiation schema, message IDs, acknowledgements, and conformance handshake.`
- `L225 DECIDED: Capability claims require conformance evidence; failures trigger explicit degradation.`
- `L226 OPEN: Wire-level negotiation belongs to Session H.`
- `L244: A lower tier is not permitted to perform an operation merely because it can represent the request.`

## 3. 要你产出（第一批，一次给全）

### 3.1 新增 `crates/agent-integration/src/negotiation.rs`

要求：

1. **纯确定性参考模型**：无 I/O、无网络、无时钟、无随机数。所有 id 由调用方传入或从固定输入派生。
2. 不新增任何外部依赖（不许加 `serde`、`uuid`、`chrono`）；只用 `std`。
3. 至少覆盖：
   - 协商请求/响应类型（adapter 侧声明 tier、支持的 `AdapterOperation` 集合、schema 版本）；
   - **消息 ID** 类型与校验（非空、长度上限、仅 ASCII 可见字符；给常量）；
   - **确认（acknowledgement）** 结构与合法/非法状态；
   - **一致性握手（conformance handshake）**：`Proposed → Accepted / Rejected`，拒绝必须带结构化原因；
   - **降级（degradation）**：协商失败或一致性证据缺失时降到的具体 tier，且降级后 `authorize()` 对原操作必须失败；
   - **「低 tier 不能因为能表达请求就被允许执行」**：给出显式拒绝路径与测试。
4. 所有错误走 `AdapterError`，**新增变体只能追加**，不得改动已有变体；每个新变体给出 `Display`/`Debug` 处理方式（若无 `Display` impl 就说明只靠 `Debug`）。
5. 类型必须 `Debug + Clone + PartialEq`，需要排序/哈希的自己加并在注释说明原因。

### 3.2 `src/lib.rs` 的最小接线

- 给出 `pub mod negotiation;` 的插入位置（逐字定位行或上下文）；
- 若需要 re-export（`pub use negotiation::{...}`），给出整段；
- 若文档顶部的 `//! ... does not perform ... BMCP negotiation ...` 注释需要改，给出替换后的整段（要反映真实能力边界，别夸大）。

### 3.3 测试

放在 `crates/agent-integration/tests/negotiation.rs`（新文件），覆盖：

1. 合法握手全流程（Proposed → Accepted）；
2. 拒绝路径带结构化原因，且拒绝后不得降级为「静默接受」；
3. 消息 ID 校验：空、超长、含非 ASCII、含控制字符各一例；
4. 声明 tier 高于证据支持时的处理；
5. 降级后 `authorize()` 对每个 tier 不够的操作都失败（逐 operation 枚举，不要只挑一个）；
6. 同一协商重复投递（同 message id）必须幂等或显式拒绝——你选一种并说明理由，测试钉死。

## 4. 约束

- 代码必须能直接落盘并通过 `cargo test -p agent-integration`，不许「示意」。
- 不许修改现有 63 条测试；若你的改动导致某条现有测试语义冲突，指出冲突并给替换建议，但不要擅自改。
- 规格里没有的事实（例如 wire 格式的字节级细节）用 `// TODO(fact): <缺什么>` 标注，不要编造。
- 输出用 `rust` 代码块，每块前注明目标文件与插入/替换位置。

## 输出格式

1 个 `rust`（negotiation.rs 全文）、1 个 `rust`（lib.rs 接线）、1 个 `rust`（tests/negotiation.rs 全文）。若你认为必须先改文档（`07-agent-integration/`），把文档改动作为第 4 块 `markdown`，并说明改哪一段、原文定位。不要写摘要。
