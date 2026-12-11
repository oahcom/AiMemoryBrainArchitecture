---
document_metadata:
  steward: "A — Principal Integration / Architecture Governance"
  domain: architecture
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: NOT_RECORDED
      decision_date: NOT_RECORDED
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "01-system-architecture/cross-layer-concurrency-causality-cut-contract.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "01-system-architecture/cross-layer-concurrency-causality-cut-contract.md 的中文镜像（对应 Issue #3114）。"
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
    canonical_scope: "System architecture: cross-layer multi-tenant concurrency causality cut contract"
    canonical_scope_id: "architecture/cross-layer-concurrency-causality-cut-contract"
    canonical_scope_keywords:
      - composite-causality-cut
      - forget-fence
      - permission-epoch
      - delivery-replay
      - multi-tenant-concurrency
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "01-system-architecture/cross-layer-concurrency-causality-cut-contract.md"
    en: "docs/en/01-system-architecture/cross-layer-concurrency-causality-cut-contract.md"
    zh-CN: null
---

# 跨层多租户并发遗忘/读取/重放复合因果切面契约

- 文档 ID：SYS-CONCURRENCY-CUT-001
- 源规范：[规范性原文](../../../01-system-architecture/cross-layer-concurrency-causality-cut-contract.md)
- 源版本： 0b3e91fccd90c057c9950f3cb067f73bed194fdc
- 对应英文：[Cross-Layer Multi-Tenant Concurrent Forget, Read, and Replay Causality-Cut Contract](../../en/01-system-architecture/cross-layer-concurrency-causality-cut-contract.md)
- 关联 Issue：`#3114`（上级伞单：`#1865`；与 `#3094`、`#3096`、`#3098`、`#3099`、`#3100`、`#3101` 保持单层去重边界）
- 验证基线提交：`origin/release/2026-12-10`（`f57ed70c859b0d061adc09b797e630a065c19847`）
- 协议基线：BMCP 1.2.17（Phase 1 DECIDED）
- 不变量边界：严格映射至既有不变量 `I-04`、`I-07`、`I-08`、`I-09`、`I-11`（维持 24 条不变量上限，不新增任何顶层不变量）。

## 1. 统一复合因果切面（`04 -> 03/10 -> 03/09 -> 05 -> 06 -> 07/08`）

所有跨层读取、上下文装配、投递与重放交接均必须在同一租户隔离的**复合因果切面（Composite Causality Cut）**下裁决：

`CompositeCausalityCut := (tenant_id, namespace_ref, commit_cursor, forget_fence_gen, permission_epoch, typed_watermark)`

| 字段 | 权威归属层 | 单调域 | 跨层职责 |
|---|---|---|---|
| `tenant_id` | 第 09 层（安全治理） | 仅精确相等 | 硬隔离分区；跨租户比较无定义且必须 Fail-Closed。 |
| `namespace_ref` | 第 03/08 层（Brain/BMCP） | 规范化精确相等 | 将切面绑定至 BMCP 1.2.17 下唯一所有者快照命名空间。 |
| `commit_cursor` | 第 03/10 层（Brain/存储） | 严格非递减 | 读快照可见的已持久提交规范状态上界。 |
| `forget_fence_gen` | 第 03/09 层（Brain/安全） | 严格非递减 | 抑制已遗忘目标的权威 ForgetFence 代次高水位。 |
| `permission_epoch` | 第 09 层（安全治理） | 严格非递减 | 使已撤销授权失效的权威 Scope/撤权纪元。 |
| `typed_watermark` | 第 08 层（BMCP） | 单流非递减 | 锚定上下文同步与重放回执的协议级类型化因果水位。 |

### 1.1 偏序比较与 Fail-Closed 拦截规则

1. **同分区可比性**：仅当 `tenant_id` 与 `namespace_ref` 完全相等时，切面 `C_req` 与 `C_auth` 才可比较；任意不匹配必须以 `CROSS_TENANT_CUT_MISMATCH` 拒绝。
2. **逐分量支配**：下游读/装配/投递切面 `C_obs` 仅在满足 `C_obs.forget_fence_gen >= C_auth.forget_fence_gen`、`C_obs.permission_epoch >= C_auth.permission_epoch` 且 `C_obs.commit_cursor` 不越过 `03/10` 发布门暴露未提交 `04` outbox 意图时方可放行。
3. **零复活交接（`04 -> 03/10 -> 05`）**：在途 `04` 编译意图进入 `03` 发布门前必须校验 `intent.forget_fence_gen >= active.forget_fence_gen`；若并发 Global Forget 先行推进 `forget_fence_gen`，未提交派生项必须被抑制，严禁进入 `05` 索引、工作集或缓存。
4. **Fail-Closed 错误码**：字段缺失、撕裂或回退必须显式拒绝（`CAUSALITY_CUT_STALE`、`FENCE_GENERATION_REGRESSED`、`PERMISSION_EPOCH_STALE`、`WATERMARK_DISCONTINUITY`、`CROSS_TENANT_CUT_MISMATCH`），禁止降级返回旧缓存。

## 2. `07/08` 投递与幂等重放强制二次校验义务

1. **四字段围栏携带**：所有 `07/08` 投递载荷与 `Applied` 回执必须携带 D 拥有的四项当前性引用（`forget_fence_currentness_proof_ref`、`forget_fence_currentness_proof_digest`、`forget_fence_namespace_ref`、`forget_fence_generation_high_water`）及 `permission_epoch`，且不得伪造或篡改 D/I 权威证明。
2. **回吐前联合二次校验**：在输出暂存 `MemoryContext` Change Set 或按五维幂等元组 `(authority, tenant/scope, operation_kind, key_profile, key)` 返回 `DUPLICATE` 重放回执前，`07/08` 必须联合校验最新权威 `ForgetFence` 与 `PermissionEpoch`。
3. **禁止借幂等重放复活**：若原投递之后 `forget_fence_gen` 或 `permission_epoch` 已推进并覆盖目标记忆或 Scope，`07/08` 严禁重吐原载荷，必须 Fail-Closed（`REPLAY_SUPPRESSED_BY_FENCE` 或 `REPLAY_DENIED_BY_EPOCH`）并仅返回不含明文内容的墓碑审计元数据。
4. **身份冲突正交性**：同幂等身份配不同规范声明仍按身份冲突显式拒绝，当前性校验不弱化五维幂等隔离。

## 3. 端到端多租户对抗并发场景与 Layer-12 验收映射

| 场景 ID | 跨越层级 | 对抗并发时序 | 必达 Fail-Closed 结果 | Layer-12 验收映射 |
|---|---|---|---|---|
| `E2E-CC-01` | `04 -> 03/10 -> 03/09 -> 05` | 租户 A 事件进入 `04` outbox；并发 Global Forget 推进 `forget_fence_gen`；`05` 在发布完成前按旧游标/缓存发起 Recall。 | `03` 发布门抑制旧 `04` 产物；`05` 拒绝旧命中（`FENCE_GENERATION_REGRESSED`），零遗忘复活。 | `RT-03`、`RT-10`、`L12-2` |
| `E2E-CC-02` | `09 -> 05 -> 06 -> 07/08` | `05` 返回候选集供 `06` 装配；`09` 推进 `permission_epoch` 撤销 Scope S；客户端以同幂等键重试 `07/08` 投递。 | `07/08` 阻断暂存载荷与 `DUPLICATE` 重放（`REPLAY_DENIED_BY_EPOCH`），仅落无内容审计记录。 | `RT-06`、`RT-14`、`RT-18`、`L12-2` |
| `E2E-CC-03` | `03/09 -> 05 -> 06 -> 07/08` | 租户 A 与租户 B 经共享缓存并发 Recall/投递，期间租户 A 推进 `forget_fence_gen` 与 `typed_watermark`。 | 严格 `(tenant_id, namespace_ref)` 分区阻断跨租户缓存复用（`CROSS_TENANT_CUT_MISMATCH`），无泄露亦无误杀。 | `RT-03`、`RT-06`、`RT-10`、`L12-4` |

## 4. 非声明与收敛交接

- 本文档为纯架构契约附录（`Draft / Non-Canonical / Informative`），待 Owner A/D/G/H/I 正式批准并在实现仓完成端到端验证；单层点状缺陷（`#3094`、`#3096`、`#3098`、`#3099`、`#3100`、`#3101`）仍归属各自层级契约。
