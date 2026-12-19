---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-runtime
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "05-memory-runtime/retrieval-freshness-wait-and-sync-class-guarantee-contract.md 的中文双语镜像（Issue #3742 / SR24-06）。"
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
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/retrieval-freshness-wait-and-sync-class-guarantee-contract.md"
    en: "docs/en/05-memory-runtime/retrieval-freshness-wait-and-sync-class-guarantee-contract.md"
    zh-CN: null
---
# 检索新鲜度等待截止、陈旧通道滞后披露与端到端同步类保证契约（SR24-06）

- 源规范：[`05-memory-runtime/retrieval-freshness-wait-and-sync-class-guarantee-contract.md`](../../../05-memory-runtime/retrieval-freshness-wait-and-sync-class-guarantee-contract.md)
- 源版本: c29932697eba8adb9ff8b94c8443239eecf76cca

## 1. 范围、非重叠边界与不变量
- **关联 Issue / 赛道**：`#3742`（`SR24-06`，Owner F 主责；Owner D/E/G/A/I 会签）。
- **Stage 1 范围**：定义双重封顶有界新鲜度等待协商、逐通道逐分区滞后披露与反虚假 `COMPLETE` 铁律、以及带不可协商安全围栏例外的 4 类端到端同步矩阵独立规范契约。
- **显式非重叠边界与跨契约统一**：`IndexWatermark` 连续性与 RYW 底层归口 `SR18-02 (#3440)`，`DF-05` 延迟预算归口 `SR21-06 (#3519)`，规范读快照租约归口 `SR23-05 (#3604)`；与 `SR24-03 (#3739)` 统一 6 态 `completeness_verdict` 与双维滞后字段（`cursor_lag_commits`、`estimated_lag_ms`）。Stage 2 回链更新 `data-flows.md`、`runtime-scheduling.md`、`runtime-overview.md`。
- **约束不变量**：`I-05`、`I-13`、`I-15`、`I-17`、`I-20`、`I-22`、`I-23`、`I-24`。
- **校准规则**：所有未校准等待预算与最小执行预留均标注 `[TO_VALIDATE]`。

## 2. `FreshnessWaitNegotiationContract`
1. **双重封顶有效等待预算**：
   - `effective_wait_budget_ms <= min(wait_for_fence_budget_ms, max_freshness_wait_ms, remaining_request_deadline_ms - min_execution_reserve_ms)`（默认值均标 `[TO_VALIDATE]`，`I-22`），严禁无界阻塞引发队头耗尽。
2. **4 态等待结果**：
   - `SATISFIED_IMMEDIATE | SATISFIED_AFTER_WAIT | TIMED_OUT_PARTIAL_LAG | FENCE_UNREACHABLE_FAIL_CLOSED`。
   - `SYNC_STRONG_LINEARIZABLE` MUST NOT 配置 `RETURN_PARTIAL_WITH_EXACT_LAG`。

## 3. `PerChannelFreshnessAndCompletenessDisclosure`
1. **逐通道逐分区滞后披露**：
   - 披露 `channel_applied_cursor`、`required_cursor`、`cursor_lag_commits`、`estimated_lag_ms`（基于 `recorded_at`，禁与 `occurred_at` 混淆，`I-15`）、`watermark_lag_basis`（`CONTIGUOUS_PREFIX_EXACT | UNVERIFIED_NON_CONTIGUOUS`）、`channel_status`、`freshness_satisfied`。
2. **反虚假 `COMPLETE` 铁律（与 `SR24-03` 统一）**：
   - 封闭枚举 `completeness_verdict ∈ {COMPLETE, PARTIAL_BUDGET, PARTIAL_DEADLINE, PARTIAL_CHANNEL_FAILURE, PARTIAL_STALE_WATERMARK, DEGRADED_NON_GPU}`。
   - 任一必需通道/分区满足 `cursor_lag_commits > 0` 或 `watermark_lag_basis != CONTIGUOUS_PREFIX_EXACT` 时，即使 `top-k` 满额亦严禁输出 `COMPLETE`，MUST 输出降级为 `PARTIAL_STALE_WATERMARK` 且禁止以最大/平均水位掩盖滞后分区。

## 4. 端到端同步类矩阵与不可协商安全例外
1. **4 类强类型同步矩阵**：将 `data-flows.md` §6 的 10 条数据流形式化为 `SYNC_STRONG_LINEARIZABLE`、`SYNC_SESSION_RYW`、`SYNC_BOUNDED_STALENESS`、`SYNC_EVENTUAL_DERIVED`。
2. **安全围栏铁律**：无论外层检索声明何种同步类，`ForgetFenceGeneration`（Owner D / `I-20`）与 `PermissionEpoch`（Owner I / `I-13`）全链路永久锁定为 `SYNC_STRONG_LINEARIZABLE`；Forget 拆分为 `Fence Activation`（`SYNC_STRONG_LINEARIZABLE`）与 `Physical Cleanup`（`SYNC_EVENTUAL_DERIVED`）。

## 5. Fail-Closed 规范错误码
- `ERR_FRESHNESS_WAIT_TIMEOUT_STRICT`：`SYNC_STRONG_LINEARIZABLE` 或 `FAIL_CLOSED_REJECT` 等待超时。
- `ERR_FRESHNESS_WAIT_BUDGET_INVALID`：等待预算非法或剩余 deadline 不足最小执行预留。
- `ERR_WATERMARK_NON_CONTIGUOUS_OR_UNVERIFIABLE`：通道水位存在空洞或不可比，fail-closed 阻断。
- `ERR_SYNC_CLASS_POLICY_VIOLATION`：企图将安全围栏或 P0 强一致流降级为最终一致。
- `ERR_FORGET_FENCE_UNREACHABLE_FAIL_CLOSED`：无法向 D 复核 `ForgetFenceGeneration`，fail-closed 拦截且零泄露。
- `ERR_PERMISSION_EPOCH_UNREACHABLE_FAIL_CLOSED`：无法向 I 复核 `PermissionEpoch` 或等待期权限被撤，fail-closed 拦截且零计数泄露。

## 6. 验证门禁
- `GATE-SR24-06-01`：等待预算硬裁剪与并行 `SYNC_EVENTUAL_DERIVED` 探针无队头阻塞压测。
- `GATE-SR24-06-02`：防虚假 `COMPLETE` 混沌门禁（向量滞后 1 提交但满额 `top_k` MUST 返回 `PARTIAL_STALE_WATERMARK`）。
- `GATE-SR24-06-03`：多分区防掩盖验证（Partition-2 落后 5 提交精确披露）。
- `GATE-SR24-06-04`：等待期内追平 vs 超时分叉状态机（超时候选零写入 Working Set/缓存）。
- `GATE-SR24-06-05`：安全例外不可降级门禁（在途 Forget/撤销 100% 抑制或权威不可达 fail-closed）。
- `GATE-SR24-06-06`：双语镜像一致、`SR24-03` 枚举对齐与 `[TO_VALIDATE]` 门禁（守 `I-22`/`I-23`/`I-24`）。
