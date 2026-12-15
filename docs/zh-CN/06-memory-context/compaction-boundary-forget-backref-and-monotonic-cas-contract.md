---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-context
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Non-Canonical
    normative_status: Normative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: "06-memory-context/compaction-boundary-forget-backref-and-monotonic-cas-contract.md"
    en: "docs/en/06-memory-context/compaction-boundary-forget-backref-and-monotonic-cas-contract.md"
---

# 上下文压缩注册边界、遗忘回溯与单调读 CAS 契约

- 文档 ID：G-COMPACTION-BACKREF-CAS-001
- 状态：`DRAFT / CANDIDATE`（Issue `#3099`；待独立 Owner 评审）
- Owner：G — Memory Context（协同 C、D、I）
- 源规范：[06-memory-context/compaction-boundary-forget-backref-and-monotonic-cas-contract.md](../../../06-memory-context/compaction-boundary-forget-backref-and-monotonic-cas-contract.md)
- 源版本：e907ac6ad7db17684db0231f9d0cc404ecc1b8c1
- 对应英文：[Context Compaction Boundary, Forget Back-Reference, and MonotonicReads CAS Contract](../../en/06-memory-context/compaction-boundary-forget-backref-and-monotonic-cas-contract.md)

## 1. 范围、不变量与上游折回登记

本配套规范收口 Issue `#3099` 识别的 Layer-06（`06-memory-context/`）三项架构边界缺口：(1) Phase 1 基础截断/省略与 Phase 2 语义 `Compaction` 的 D 侧衍生注册边界；(2) V1 16 字段 `ContextEntryVersion` 剥离 `scope_refs` 后回溯 `MemoryVersion` 命中 `ForgetFence` / `Tombstone` 的确定性处置与 `ContextSnapshotCanonicalization-V1` 摘要校验关系；(3) `MonotonicReads` 会话高水位 CAS 争用的有限重试预算配置与显式超限错误语义。本规范严格对齐规范不变量 `I-05`、`I-07`、`I-08`、`I-09`、`I-13`、`I-16`、`I-17`、`I-19`、`I-20`、`I-23`、`I-24`，不新增任何不变量，且零物理运行态 crate 绑定。

为保持与并行开放 PR（含 `#3242` 与 `#3363`）零文件碰撞，以下上游锚点的机械折回待前述 PR 合入后统一执行：

- `06-memory-context/context-budget-and-sufficiency.md` §9.3（`Compaction` D 侧注册边界）
- `06-memory-context/context-versioning.md` §14.7 与 §14.7.2（V1 16 字段回溯与 `MonotonicReads` CAS 预算）
- `06-memory-context/context-reconciliation.md` §9（对账与受控 `OMITTED` 降级语义）

## 2. Phase 1 截断/省略与 Phase 2 `Compaction` D 注册边界

为消除 `context-budget-and-sufficiency.md` §9.3（强制 `Compaction` 向 D 注册 `ProducerWork`）与 `context-versioning.md` §14.7（将 `Requirement Graph`、`Overflow Planner` 与 `Compact fidelity optimizer` 延迟至 Phase 2）之间的自相矛盾，按是否合成新的派生语义文本划定如下规范性边界：

| 阶段 / 操作 | 语义变换特征 | D 侧 `ProducerWork` 与血缘注册 | 强制守卫要求 |
| --- | --- | --- | --- |
| Phase 1 `TRUNCATED` / `OMITTED` | 仅机械字节/token 前缀截断或条目省略，零新合成摘要或改写文本 | **豁免**（未在 D/G 持久化新派生语义产物） | 必须复核 D `ForgetFence` 与 I 权限代际；必须在 `ContextCompleteness` 显式标注 `TRUNCATED`/`OMITTED`；严禁修改规范记忆（`I-07`、`I-08`） |
| Phase 2 语义 `Compaction` | 合成 G-owned 派生压缩文本、融合摘要或重述片段（`Compact fidelity optimizer`） | **可见前强制注册**：向 D 注册 `ProducerWork` 与完整传递血缘（`I-05`、`I-19`、`I-20`） | 最终可见门必须复核 D `ForgetFence` 与 I 撤销代际；未注册压缩产物一律 fail-closed 拒绝 |

在 Phase 1 未启用语义 `Compaction` 时，D 注册门禁 MUST NOT 对基础 `TRUNCATED`/`OMITTED` 条目产生空转失败；一旦启用语义 `Compaction`，严禁绕过 D 侧注册。

## 3. V1 16 字段剥离 `scope_refs` 后回溯命中 `ForgetFence` / `Tombstone` 的处置规则

因 `context-versioning.md` §14.7 将 `ContextEntryVersion` 冻结为 16 字段且严禁内联 `scope_refs`，所有读取与对账 MUST 按 `memory_version_id` 回溯权威 `MemoryVersion` 并校验 `context.effective_scope <= entry.scope_refs`（`I-13`）。回溯失败时按故障类别执行确定性分流：

| 回溯失败类别 | 确定性读取处置 | 响应完整性与后续动作 |
| --- | --- | --- |
| 权威 `MemoryVersion` 命中 `ForgetFence` 或 `Tombstone`（正常遗忘/退役） | **单条 Entry 受控降级 `OMITTED`**：仅抑制该条并标注 `reason_code = FORGET_SUPPRESSED` 或 `TOMBSTONE_SUPPRESSED`（零内容与存在性泄漏）；其余通过 scope 校验的条目保持可读 | 响应标记 `DEGRADED_FORGET_FILTERED`；入队异步对账发布新后继 `ContextVersion`，不原地篡改历史版本（`I-09`、`I-20`） |
| 权威存储不可达、`PolicyGate` 故障或元数据损坏（异常故障） | **整个 `ContextVersion` fail-closed 拒绝**：返回 `DEPENDENCY_UNAVAILABLE` 或 `INVARIANT_FATAL`，严禁静默降级为 `OMITTED` | 中止交付；记录审计并仅在调用方预算内重试 |

### 3.1 与 `ContextSnapshotCanonicalization-V1` 摘要校验的关系

读取期动态 `OMITTED` 过滤 MUST NEVER 篡改或重算提交 `ContextVersion` 时落盘的不可变历史 `snapshot_digest`。校验严格拆分为两层：

1. **存储快照完整性（`snapshot_digest`）**：在读取期遗忘过滤前，对已提交的不可变 16 字段 `ContextEntryVersion` 集合进行验证。
2. **有效交付视图摘要（`effective_delivery_digest`）**：在遗忘/权限过滤后对实际交付视图计算独立摘要（附 `omitted_entry_count`、`forget_fence_epoch` 与 `reason_code` 汇总），使 Adapter ACK（`I-10`、`I-18`）与审计能够精确区分「历史快照完整」与「遗忘过滤后的有效交付视图」。

## 4. `MonotonicReads` 高水位 CAS 有限重试预算与显式错误语义

对齐 `context-versioning.md` §14.7.3（`LEASE_WAIT_TIMEOUT`），并发读在 CAS 推进会话高水位（§14.7.2）发生争用时，MUST 强制执行两项显式有限配置边界：

| 配置键 | 类型与取值范围 | 规范性约束 |
| --- | --- | --- |
| `monotonic_read_cas_max_retries` | `u32`，默认 `8`，合法范围 `1..=32` | 单次读操作允许的最大 CAS 重读/重试次数；严禁无限自旋 |
| `monotonic_read_cas_budget_ms` | `u64`，默认 `250`，受调用方 `remaining_budget_ms` 硬钳制 | CAS 推进重试允许消耗的最大墙钟时间预算 |

当 `monotonic_read_cas_max_retries` 或 `monotonic_read_cas_budget_ms`（或调用方 `remaining_budget_ms`）任一耗尽时，读路径 MUST 立即中止（严禁降级破坏 `MonotonicReads` 语义），返回显式强类型错误码 **`MONOTONIC_READ_CAS_BUDGET_EXHAUSTED`**（归一化至 `CONFLICT_RETRYABLE`，附 `observed_high_water`、`attempts`、`elapsed_ms` 诊断字段且零受保护载荷泄漏）。

## 5. 可证伪验证门禁

- **`Gate-3099-A`（Phase 1 / Phase 2 Compaction 注册边界门禁）**：Phase 1 `TRUNCATED`/`OMITTED` 夹具以 0 次 D `ProducerWork` 注册通过并输出显式 `ContextCompleteness` 标记；Phase 2 语义 `Compaction` 夹具缺少 D `ProducerWork` 与传递血缘注册时 100% 拒绝。
- **`Gate-3099-B`（Forget/Tombstone 回溯与双层摘要门禁）**：对 N 条中 1 条注入 `ForgetFence`/`Tombstone` 时，目标条目 100% 降级 `OMITTED`（`FORGET_SUPPRESSED`/`TOMBSTONE_SUPPRESSED`）、其余 N-1 条可读、历史 `snapshot_digest` 保持不变并输出合法 `effective_delivery_digest` 与异步对账触发；注入存储/策略故障时 100% fail-closed 拒绝。
- **`Gate-3099-C`（`MonotonicReads` CAS 预算耗尽门禁）**：在合成高水位 CAS 争用下，读操作在达到 `monotonic_read_cas_max_retries` 或 `monotonic_read_cas_budget_ms` 时确定性终止并返回 `MONOTONIC_READ_CAS_BUDGET_EXHAUSTED`，零无限循环且零单调读回退。
