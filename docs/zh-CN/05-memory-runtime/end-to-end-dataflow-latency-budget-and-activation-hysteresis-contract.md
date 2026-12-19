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
      last_verification_note: "Issue #3339（SR15-05 端到端数据流延迟预算、超时传播与激活策略校准滞回）的规范性纯架构契约；运行时实现与 Owner 批复单独追踪。"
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
    canonical_scope: "SR15-05 end-to-end five-path latency budgets, clock-skew-immune timeout propagation, backpressure/degradation enums, and activation calibration hysteresis contract (Issue #3339)"
    canonical_scope_id: "memory-runtime/end-to-end-dataflow-latency-budget-and-activation-hysteresis"
    canonical_scope_keywords:
      - sr15-05
      - latency-budget
      - timeout-propagation
      - backpressure
      - activation-hysteresis
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/end-to-end-dataflow-latency-budget-and-activation-hysteresis-contract.md"
    en: "docs/en/05-memory-runtime/end-to-end-dataflow-latency-budget-and-activation-hysteresis-contract.md"
    zh-CN: null
---

# SR15-05 端到端数据流延迟预算、超时传播与激活策略校准滞回契约

- 版本：1.0.0-draft
- 状态：**Draft / 规范性架构目标**
- 源规范：[规范性原文](../../../05-memory-runtime/end-to-end-dataflow-latency-budget-and-activation-hysteresis-contract.md)
- 源版本：be372f85d080b5760431ec50cf59e93b3dcdaba2
- 归属：主责 `Owner F`（Memory Runtime）；协审 `Owner A`（系统数据流）、`Owner G`、`Owner H`
- 锚定不变量：`I-09`（可观测降级）、`I-14`（显式失败语义）；引用 `[SR15-04]` CoDel Server Tier（`10ms/100ms`）与 `[SR15-01]` `SNAPSHOT_EXPIRED`
- 范围：收口 Issue `#3339`（`SR15-05`）的独立纯架构契约，与修改 `01-system-architecture/data-flows.md` 或 `05-memory-runtime/activation-policy-engine.md` 的在途 OPEN PR 零路径重叠（共享文件镜像同步与回链待重叠 PR 合入后于 Stage 2 执行）。

## 1. 五路径 Reference Profile Tier-1 延迟预算与超时传播

| 路径 | Reference Profile Tier-1 SLO（`TO_VALIDATE`） | 背压与调度规则 |
|---|---|---|
| `Ingest Commit` | `p99 <= 60ms` | 有界写入准入；过载时发出结构化 `BackpressureSignal`。 |
| `Interactive Recall` | `p99 <= 180ms` | 含词汇/向量检索与重排；经 `DegradationReason` 显式降级。 |
| `Activation Policy Eval` | `p99 <= 25ms` | 每轮执行已校准打分器与滞回状态评估。 |
| `Forget Fence Propagation` | `p99 <= 500ms` | `P0_SAFETY_SYNC` MUST 豁免背压丢弃。 |
| `Background Compile` | 异步非阻塞 | 受 `[SR15-04]` CoDel Server Tier（`10ms/100ms`）与四态 FSM 限速。 |

1. 跨边界调用 MUST 传播相对字段 `remaining_budget_ms`（gRPC Deadlines 范式），每跳扣减本地耗时并在 `remaining_budget_ms <= 0` 时立即中止；各跳 MUST NOT 依赖绝对墙钟截止时间。
2. 客户端 MUST 强制执行 `retry_budget_ratio <= 0.10`（Google SRE 级联故障护栏），且在背压期间 MUST NOT 放大过载。
3. 运行时组件 MUST 仅发出标准枚举值：`BackpressureSignal`（`QUEUE_SOJOURN_EXCEEDED`、`STORAGE_WAL_PRESSURE`、`THERMAL_OR_MEMORY_CAP`、`CONCURRENCY_LIMIT_REACHED`）与 `DegradationReason`（`DEADLINE_EXHAUSTED`、`VECTOR_INDEX_L3_FALLBACK`、`CACHE_BYPASS`、`POLICY_CALIBRATION_FALLBACK`、`SNAPSHOT_EXPIRED`、`READ_ONLY_DEGRADED`、`UPSTREAM_CANCELLED`）。

## 2. 激活策略概率校准与非对称滞回死区

1. 任何激活模型或打分器上线前 MUST 发布经离线 Temperature Scaling 校验且满足 `ECE <= 0.05` 的 `calibration_manifest`，并 MUST 满足单调权重约束 `w_ent_exact > w_ent_fuzzy`。
2. 激活状态切换 MUST 强制非对称滞回死区 `tau_enter_now - tau_exit_now >= 0.08`，且退出 `NOW` 至 `DEFER` 前 MUST 连续 `2-3` 轮低于 `tau_exit_now`。
3. 安全撤销与遗忘信号 MUST 以 `0` 轮即时安全覆盖权绕过滞回保持，并 MUST 立即退出 `NOW`。

## 3. 可证伪压测与混沌 CI 门禁

| 门禁 ID | 验证场景 | 强制断言 |
|---|---|---|
| `Gate-SR15-05-A` | 在多跳数据流中注入 `+-5s` 墙钟偏移并设 `remaining_budget_ms = 50ms` | 下游 100% 依据相对预算截断而不受墙钟偏移影响；总重试比例 `<= 10%`。 |
| `Gate-SR15-05-B` | 在 `tau_enter_now +- 0.03` 边界噪声上回放 100 轮对话，随后注入安全撤销 | 状态振荡翻转次数下降 `>= 80%`；安全撤销在 `0` 轮（当前轮次）立即退出激活态。 |
| `Gate-SR15-05-C` | CI 在基准数据集上校验 `calibration_manifest` | 若 `ECE > 0.05` 或 `w_ent_exact <= w_ent_fuzzy`，合并 MUST 失败关闭。 |
