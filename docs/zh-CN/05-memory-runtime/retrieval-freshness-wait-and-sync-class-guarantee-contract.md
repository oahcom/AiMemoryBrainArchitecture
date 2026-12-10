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
      last_verification_note: "Issue #3742 的 Draft/Candidate 阶段 1 中文镜像规范；Owner 验收与可执行验证仍待完成。"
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
    canonical_status: Candidate
    canonical_scope: "Normative design contract for retrieval freshness-wait deadline, stale-channel lag disclosure, and end-to-end synchronization class guarantees (Issue #3742 / Wave SR24-06)"
    canonical_scope_id: "memory-runtime/retrieval-freshness-wait-and-sync-class-guarantee"
    canonical_scope_keywords:
      - freshness-wait
      - stale-channel-lag
      - sync-class-matrix
      - anti-false-complete
      - forget-fence-linearizable
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/retrieval-freshness-wait-and-sync-class-guarantee-contract.md"
    en: "docs/en/05-memory-runtime/retrieval-freshness-wait-and-sync-class-guarantee-contract.md"
    zh-CN: null
---

# 检索新鲜度等待截止、陈旧通道滞后披露与端到端同步类保证契约

- 版本：1.0.0-draft
- 状态：**Draft / Candidate**（拟议规范性架构契约；合入并通过 Owner F、D、E、G、A、I 验收前非最终 SSOT）
- 源规范：[规范性原文](../../../05-memory-runtime/retrieval-freshness-wait-and-sync-class-guarantee-contract.md)
- 源版本：8c31abcd51abfa21e25bc7d4d0eff1c58b0c8fd5
- 追踪 Issue：`#3742`（`Wave SR24-06`，Owner F；会签 D / E / G / A / I）
- 阶段 1 零碰撞边界：仅新增本独立契约及其 EN/ZH-CN 双语镜像；阶段 2 对 `01-system-architecture/data-flows.md`、`05-memory-runtime/runtime-scheduling.md` 与 `05-memory-runtime/runtime-overview.md` 的最小交叉引用更新滞后至后续小 PR 完成。与 `SR18-02`（`#3440`）、`SR21-06`（`#3519`）、`SR23-05`（`#3604`）正交，并与 `SR24-03`（`#3739`）统一 `completeness_verdict` 与双维滞后字段。严禁修改 `crates/**`、`scripts/**`、`00-governance/**` 或 `14-ai-development/work-items/INDEX.md`。

## 1. 目标、不变量与外部权威标准

本规范形式化有界新鲜度等待协商、带反虚假 `COMPLETE` 约束的逐通道/逐分区滞后披露，以及含不可协商安全围栏例外的四类端到端同步类矩阵。

- **强制执行的不变量：**
  - `I-05`：检索响应 MUST NOT 通过聚合或最大水位掩盖滞后分区。
  - `I-13`：Owner I `PermissionEpoch` 校验在所有检索路径上 MUST 保持 `SYNC_STRONG_LINEARIZABLE`。
  - `I-15`：`estimated_lag_ms` MUST 仅基于 `recorded_at` 时间戳计算，MUST NOT 混淆 `occurred_at`。
  - `I-17`：`completeness_verdict` MUST 与 `SR24-03` 对齐，且任一必需通道滞后时降级为 `PARTIAL_STALE_WATERMARK`。
  - `I-20`：Owner D `ForgetFenceGeneration` 在入队与响应前校验 MUST 保持 `SYNC_STRONG_LINEARIZABLE`。
  - `I-22`：所有默认等待预算、执行预留与陈旧阈值 MUST 标注 `[TO_VALIDATE]`。
  - `I-23` / `I-24`：双语镜像与规范标识符 MUST 保持 1:1:1 同步。

- **外部权威参考：**
  - Google Cloud Spanner：[Timestamp Bounds](https://docs.cloud.google.com/spanner/docs/timestamp-bounds)；CockroachDB：[Follower Reads](https://docs.cockroachlabs.com/docs/stable/follower-reads) 与 [`AS OF SYSTEM TIME`](https://docs.cockroachlabs.com/docs/stable/as-of-system-time)。
  - Terry et al.：[Session Guarantees (PDIS 1994)](https://classes.cs.uchicago.edu/archive/2026/spring/23380-1/papers/terry_sessionguarantees.pdf)、[Bayou (SOSP 1995)](https://www.cs.utexas.edu/~lorenzo/corsi/cs380d/papers/p172-terry.pdf)、[Pileus (SOSP 2013)](https://www.cs.yale.edu/homes/mahesh/papers/pileus-sosp2013.pdf)；Bailis et al. (VLDB 2012)：[PBS](http://www.vldb.org/pvldb/vol5/p776_peterbailis_vldb2012.pdf)。

## 2. `FreshnessWaitNegotiationContract`

1. **双重封顶等待预算**：有效等待预算 MUST 满足 `effective_wait_budget_ms <= min(wait_for_fence_budget_ms, max_freshness_wait_ms, remaining_request_deadline_ms - min_execution_reserve_ms)`（默认值全部标注 `[TO_VALIDATE]`，`I-22`）。无界阻塞引发队头耗尽 MUST NOT 被允许。
2. **等待结果状态**：新鲜度等待 MUST 终止于四态之一：`SATISFIED_IMMEDIATE`、`SATISFIED_AFTER_WAIT`、`TIMED_OUT_PARTIAL_LAG` 或 `FENCE_UNREACHABLE_FAIL_CLOSED`。
3. **强一致类限制**：`SYNC_STRONG_LINEARIZABLE` 请求 MUST NOT 配置 `RETURN_PARTIAL_WITH_EXACT_LAG`；超时 MUST fail-closed 返回 `ERR_FRESHNESS_WAIT_TIMEOUT_STRICT`。

## 3. `PerChannelFreshnessAndCompletenessDisclosure`

1. **逐通道/逐分区披露**：每次检索响应 MUST 按必需通道与分区披露：`channel_applied_cursor`、`required_cursor`、`cursor_lag_commits`、`estimated_lag_ms`（基于 `recorded_at`，`I-15`）、`watermark_lag_basis`（`CONTIGUOUS_PREFIX_EXACT` 或 `UNVERIFIED_NON_CONTIGUOUS`）、`channel_status` 与 `freshness_satisfied`。
2. **反虚假 `COMPLETE` 铁律（与 `SR24-03` 统一）**：`completeness_verdict` MUST 使用 `{COMPLETE, PARTIAL_BUDGET, PARTIAL_DEADLINE, PARTIAL_CHANNEL_FAILURE, PARTIAL_STALE_WATERMARK, DEGRADED_NON_GPU}`。只要任一必需通道/分区满足 `cursor_lag_commits > 0` 或 `watermark_lag_basis != CONTIGUOUS_PREFIX_EXACT`，即使 `top-k` 满额运行时亦 MUST NOT 输出 `COMPLETE`，而 MUST 输出 `PARTIAL_STALE_WATERMARK` 且禁止以最大或平均水位掩盖滞后分区。

## 4. 端到端同步类矩阵与安全例外

1. **四类强类型同步矩阵**：`data-flows.md` §6 的 10 条数据流 MUST 映射至 `SYNC_STRONG_LINEARIZABLE`、`SYNC_SESSION_RYW`、`SYNC_BOUNDED_STALENESS` 或 `SYNC_EVENTUAL_DERIVED`。
2. **不可协商安全例外**：无论外层检索声明何种同步类，`ForgetFenceGeneration`（Owner D / `I-20`）与 `PermissionEpoch`（Owner I / `I-13`）在所有入队与响应前检查点 MUST 永久锁定为 `SYNC_STRONG_LINEARIZABLE` 且 MUST NOT 降级为最终一致。Forget 流程（`data-flows.md` L231）MUST 拆分为 `Fence Activation`（`SYNC_STRONG_LINEARIZABLE`）与 `Physical Cleanup`（`SYNC_EVENTUAL_DERIVED`）。

## 5. Fail-Closed 错误码与可证伪验收门禁

| 错误码 | 触发条件 | 强制处置 |
| --- | --- | --- |
| `ERR_FRESHNESS_WAIT_TIMEOUT_STRICT` | `SYNC_STRONG_LINEARIZABLE` 或 `FAIL_CLOSED_REJECT` 等待超时 | Fail-closed 拒绝；披露游标与等待耗时 |
| `ERR_FRESHNESS_WAIT_BUDGET_INVALID` | 等待预算非法或剩余 deadline 低于 `min_execution_reserve_ms` | 立即拒绝请求 |
| `ERR_WATERMARK_NON_CONTIGUOUS_OR_UNVERIFIABLE` | 通道水位存在空洞或不可比 | Fail-closed 阻断 |
| `ERR_SYNC_CLASS_POLICY_VIOLATION` | 企图将安全围栏或 P0 强一致流降级为最终一致 | 永久拒绝 |
| `ERR_FORGET_FENCE_UNREACHABLE_FAIL_CLOSED` | 入队或响应前无法向 D 复核 `ForgetFenceGeneration` | Fail-closed 拦截；零记忆泄露 |
| `ERR_PERMISSION_EPOCH_UNREACHABLE_FAIL_CLOSED` | 无法向 I 复核 `PermissionEpoch` 或等待期被撤销 | Fail-closed 拦截；零计数泄露 |

- `GATE-SR24-06-01`：有界等待硬上限与无队头阻塞压测 MUST 裁剪超大等待提示并保证并行 `SYNC_EVENTUAL_DERIVED` 探针不被阻塞。
- `GATE-SR24-06-02`：反虚假 `COMPLETE` 混沌门禁 MUST 在向量投影落后 1 提交且 `top_k` 满额时输出 `PARTIAL_STALE_WATERMARK`。
- `GATE-SR24-06-03`：多分区滞后防掩盖门禁 MUST 在分区 0/1 追平时精确披露分区 2 滞后（`5` 提交）。
- `GATE-SR24-06-04`：等待追平与超时分叉状态机测试 MUST 保证超时候选零写入 Working Set 或缓存。
- `GATE-SR24-06-05`：安全例外不可降级门禁 MUST 100% 抑制飞行期遗忘/撤销条目或在 D/I 不可达时 fail-closed。
- `GATE-SR24-06-06`：双语 EN/ZH-CN 镜像对等、`SR24-03` 枚举对齐与 `[TO_VALIDATE]` 校验（`I-22`/`I-23`/`I-24`）。
