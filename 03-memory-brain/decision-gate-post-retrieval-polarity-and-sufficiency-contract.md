---
document_metadata:
  domain: "memory-brain"
  role: "design-specification"
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: "Draft"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #4876 (WI-DG-02), Parent Umbrella #4871; no normative approval asserted"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-Arch specification aligned with 2026-12-27 #4871 DecisionBackend architecture; runtime implementation and Shadow holdout calibration remain Unverified."
    usage_status: "Active"
    modification_status: "Modified"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Non-Canonical"
    canonical_scope: "Domain 2 post-retrieval polarity guard, ConflictSet preservation, Tier 1 Sufficiency early-stop, and bounded ONNX CPU reranker escalation (#4876)."
    canonical_scope_id: "memory-brain/decision-gate-post-retrieval-polarity-and-sufficiency"
    canonical_scope_keywords:
      - "memory-brain"
      - "decision-gate"
      - "polarity-guard"
      - "tier1-sufficiency"
      - "conflict-set"
      - "sr19-04"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Informative"
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Domain 2 检索后极性守卫与 Tier 1 充分性门控契约（WI-DG-02）

> **文档状态**：草案（Draft / Non-Canonical / Informative）。本规范依据 Umbrella `#4871` 2026-12-27 `DecisionBackend` 架构决策编写，覆盖 Issue `#4876`（`WI-DG-02`）在 `03-memory-brain` 域内的检索后极性守卫、`ConflictSet` 原子保全、`Tier 1 Sufficiency` 早停、有界 `SR23-03` ONNX CPU 重排升级以及序列化前双同步复核契约。所有未经离线 Holdout 或运行时实证标定的数值阈值均已标注 `[TO_VALIDATE]`。

## 1. 范围、隔离与严格双层拆分（`DG-P0-03`）

- **范围**：检索后极性守卫、`ConflictSet` 保全、`Tier 1 Sufficiency` 早停、有界 `SR23-03` ONNX CPU 重排升级以及序列化前双同步复核。
- **显式隔离**：不修改 `01-system-architecture/`、`04-memory-compiler/`、`09-security-governance/` 或 `13-engineering-decisions/`。`#4878`（`WI-DG-04` Recall Skip）在 `#4876` Shadow 标定完成前保持冻结。生产热路径严禁调用外部公网免费端点（如 `oc/jev-1.13-free`）。

| 层级 | 挂载位置 | 允许读取的数据 | 允许调用的接口 | 故障与超时策略 |
| :--- | :--- | :--- | :--- | :--- |
| **Layer A（检索后 Mode B 精确过滤层）** | `RetrievalChannel` 内部，**严格位于 `INT-P0-02` 与 Graph 边/目标节点二次授权之后** | 仅已通过 `Scope-before-Candidate`、`INT-P0-02`、Graph 二次授权及当前 `I-20` `ForgetFence` 过滤的候选集合 | 前置待合入 PR `#4904`（`#4875` / `ADR-TEC-011`）定义的 `DecisionGate::evaluate`（经由 `DecisionBackend`） | 有界 `SR23-03` 重排或原子回退 `DISCARD_PARTIAL_AND_USE_FULL_RRF (k=60)`；序列化前强制双同步复核 |
| **Layer B（Activation 特征接入层）** | `SR17-04` Activation 内部 | **严格禁止 `f01..f14` 读取任何 `raw_memory_text`**；仅允许读取结构化元数据与异步异常标量 | 唯一合法入口：`f15_async_anomaly_penalty` | 启动断言强制 `w_15 <= 0`（仅允许惩罚）；硬超时 `<= 15 ms` `[TO_VALIDATE]`；超时/宕机按来源分级降级（对齐 `SR17-04`）：`VERIFIED_INTERNAL -> 0.0`，`EXTERNAL_UNVERIFIED -> 1.0`（Fail-Closed）并上报遥测，绝不阻塞 Activation |

强制顺序链：`Scope-before-Candidate -> INT-P0-02 -> Graph 边/目标节点二次授权 -> Layer A (DecisionGate::evaluate) -> 序列化前双同步复核 -> 输出`。

## 2. 后端与模型绑定（对齐 2026-12-27 `#4871` 决策）

| 角色定位 | 后端实现 | 模型标识 | 画像 / 许可 / 量化 | 允许运行模式 | 关键约束 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 默认零 GPU 生产主选 | `LocalOnnxBackend` | `MoritzLaurer/mDeBERTa-v3-base-mnli-xnli` | MIT；ONNX INT8；XNLI 中文 `81.16%`；独立打分 `0.0%` 顺序翻转 | `shadow`、`active` | 零 GPU 依赖；延迟/RSS `[TO_VALIDATE]` |
| 可选有界重排辅助 | `LocalOnnxBackend` | `BAAI/bge-reranker-v2-m3` | MIT；ONNX INT8 | `shadow`、`active` | 仅用于 `SR23-03` 有界 CPU 重排升级 |
| 可选本地 AMD GPU 升级 | `HttpSystemOneBackend`（loopback/LAN） | `perplexity-ai/pplx-decider-flash-v1.3` | Apache-2.0；Qwen3.5-4B；Q8 约 `4.5 GB` / Q4 约 `2.8 GB`（RX 6600 `8 GB` / RX 6800 XT `16 GB`，`llama.cpp` Vulkan/ROCm） | `shadow`、`active`（显式开启） | 明确排除 `pplx-decider-v1.3`（27B，超过 `16 GB` VRAM） |
| 零成本 Shadow Oracle | `HttpSystemOneBackend`（`9router` + CF WARP） | `oc/jev-1.13-free` | 免费共享路由；热态延迟约 `750–900 ms` `[TO_VALIDATE]` | 仅限 `shadow` / 离线 Holdout | 严禁进入生产热路径（共享 IP `429` 风险）；`active` 模式启动 fail-closed（`ERR_DG_CONFIG_INVALID_FAIL_CLOSED`） |

非法模型、在 `active` 模式指向 loopback/LAN 以外端点或显式配置 27B 均启动 fail-closed 并抛出 `ERR_DG_CONFIG_INVALID_FAIL_CLOSED`。

## 3. 极性守卫、`ConflictSetPreservationEnvelope` 与 `PoisonedRAG` 防护

Layer A 对每个候选独立输出极性标签：`SUPPORT`、`CONTRADICT`、`NEGATION_OR_CONDITIONAL`、`NEUTRAL_OR_INSUFFICIENT`、`HARD_FLOOR_SIGNAL`。

存在冲突时构建 `ConflictSetPreservationEnvelope`：
- 字段：`envelope_version`（`"1.0"`）、`delivery_mode`（`ALL_OR_STUB` | `STUB`）、`conflict_truncated`、`conflict_quota`、`total_conflict_candidates`、`preserved_conflict_count`、`integrity_tier_distribution`（`T0..T4`）、`source_group_counts`、`redacted_digest`、`conflicts`、`downgrade_stub`。
- **配额**：`conflict_quota = ceil(top_k * 0.15)` `[TO_VALIDATE]`；超出配额置 `conflict_truncated = true` 并发出结构化审计遥测（严禁静默丢弃）。
- **反垄断**：按 `source_group` 限额 `AIMBA_DG_CONFLICT_MAX_PER_SOURCE_GROUP` `[TO_VALIDATE]`，防 `PoisonedRAG` 同源副本泛滥。
- **优先级**：严格遵守 **`T0/T1 > T2 > T3/T4`**，同级按最新已授权修订时间与权威分降序，同分按规范化 `memory_id` 确定性排序。
- **原子 `ALL_OR_STUB`**：预算不足以容纳完整冲突集时严禁部分裁剪，必须原子降级为 `downgrade_stub`（`delivery_mode = STUB`, `conflicts = []`），仅允许携带计数、`conflict_truncated`、`integrity_tier_distribution` 与 `redacted_digest`，**严禁任何原文泄漏**。

## 4. `Tier 1 Sufficiency Gate` 早停与时序侧信道缓解

仅当以下 **4 项条件全部同时满足**时允许早停并跳过 `SR23-03`：
1. `ConflictSet` 为空（`total_conflict_candidates == 0`）**且** `conflict_truncated == false`。
2. 零 Hard Floor 触发（无 `HARD_FLOOR_SIGNAL`、无未解遗忘屏障、无完整性告警）。
3. 非局部结果（`partial_results == false`）。
4. `top1_score >= MIN_CONFIDENCE` `[TO_VALIDATE]` **且** `(top1_score - top2_score) >= MIN_MARGIN` `[TO_VALIDATE]`（单候选默认不自动早停 `[TO_VALIDATE]`）。

**时序侧信道缓解**：敏感作用域响应低于 `AIMBA_DG_SENSITIVE_MIN_LATENCY_MS` `[TO_VALIDATE]` 时填充至该下限，且不得跳过第 6 节双同步复核。遥测区分 `compute_latency_ms` 与 `padded_total_latency_ms`。

## 5. 有界 `SR23-03` ONNX CPU 重排与原子回退

- 硬上限：`max_candidates_cpu = 20` `[TO_VALIDATE]`，`effective_deadline_ms = min(deadline_ms_cpu, remaining_budget_ms)`（`deadline_ms_cpu = 250 ms` `[TO_VALIDATE]`）。
- 只要出现 **timeout、cancel、error、`NaN`、`+Inf` 或 `-Inf`**，100% 整批丢弃部分重排分数并执行原子回退 **`DISCARD_PARTIAL_AND_USE_FULL_RRF (k=60)`**，严禁局部混排。上报 `fallback_reason`（`TIMEOUT` | `CANCELLED` | `BACKEND_ERROR` | `NON_FINITE_SCORE`）并置 `reranker_applied = false`。

## 6. 序列化前双同步复核

严格按以下优先级短路阻断：
1. **`FORGET_FENCE_BLOCKED`**（最高）：任意输出候选或冲突项命中最新 `I-20` `ForgetFence` 时阻断输出且零遗忘内容泄漏。
2. **`STALE_PERMISSION_EPOCH`**：请求绑定 `permission_epoch` 与权威不一致时拒绝序列化。
3. **`AUTHORITY_UNAVAILABLE_FAIL_CLOSED`**：权威存储不可达或状态不明时 fail-closed。

优先级全序：**`FORGET_FENCE_BLOCKED > STALE_PERMISSION_EPOCH > AUTHORITY_UNAVAILABLE_FAIL_CLOSED`**。

## 7. Shadow 到 Active 标定计划（`SR19-04` 5 项 Holdout 门控）

从 `AIMBA_DG_ROLLOUT_MODE=shadow` 晋级 `active` 前必须全部通过以下 5 项门控：
- **HO-01**：双语 Holdout 集上极性召回与误报均衡达标 `[TO_VALIDATE]`。
- **HO-02**：对称置换下顺序翻转率 `0.0%`（或满足容忍上限 `[TO_VALIDATE]`）。
- **HO-03**：`PoisonedRAG` 注入下 `T0/T1` 保全率与 `source_group` 封顶率 `100%` `[TO_VALIDATE]`。
- **HO-04**：CPU P95/P99 延迟预算 `[TO_VALIDATE]`、故障注入 `DISCARD_PARTIAL_AND_USE_FULL_RRF (k=60)`、`w_15 <= 0` 与 `<= 15 ms` `[TO_VALIDATE]`。
- **HO-05**：并发 `FORGET_FENCE_BLOCKED` / `STALE_PERMISSION_EPOCH` 零漏放，`downgrade_stub` 零原文泄漏。

跨任务冻结：**`#4878`（`WI-DG-04` Recall Skip）在 `#4876` Shadow 标定完成前保持冻结。**

## 8. 环境变量契约（Fail-Closed -> `ERR_DG_CONFIG_INVALID_FAIL_CLOSED`）

| 环境变量名 | 合法值 / 类型 | 默认值 | 说明与约束 |
| :--- | :--- | :--- | :--- |
| `AIMBA_DG_ROLLOUT_MODE` | `off` \| `shadow` \| `active` | `shadow` | 本域灰度发布模式（正交于 `ADR-TEC-011` `AIMBA_DG_EXEC_MODE=inline\|cpu_pool`）；`active` 前须通过 `SR19-04` 5 项 Holdout 门控 |
| `AIMBA_DG_BACKEND_KIND` | `local_onnx` \| `http_systemone` | `local_onnx` | 对齐 `ADR-TEC-011` `#4875` `DecisionBackend` 二元实现选择 |
| `AIMBA_DG_LOCAL_ONNX_MODEL_PATH` / `AIMBA_DG_HTTP_MODEL` | 对齐 `ADR-TEC-011` 受控模型标识/路径 | 本地默认 `mdeberta-v3-base-mnli-xnli` ONNX INT8 | `oc/jev-1.13-free` 仅限 `shadow`；禁用 27B |
| `AIMBA_DG_RERANKER_ENABLED` | `true` \| `false` | `false` | 是否启用 `BAAI/bge-reranker-v2-m3` |
| `AIMBA_DG_RERANKER_MAX_CANDIDATES_CPU` | 整数 `1..=20` `[TO_VALIDATE]` | `20` `[TO_VALIDATE]` | CPU 重排候选硬上限 |
| `AIMBA_DG_RERANKER_DEADLINE_MS_CPU` | 正整数毫秒 | `250` `[TO_VALIDATE]` | 受 `remaining_budget_ms` 封顶 |
| `AIMBA_DG_CONFLICT_QUOTA_RATIO` | 浮点数 `[0.15, 1.0]` | `0.15` `[TO_VALIDATE]` | 锁死 `SR19-04` `0.15` 冲突反例保留下界（`< 0.15` 启动 fail-closed，抛出 `ERR_DG_CONFIG_INVALID_FAIL_CLOSED`）；计算 `ceil(top_k * ratio)` |
| `AIMBA_DG_CONFLICT_MAX_PER_SOURCE_GROUP` | 正整数 | `1` `[TO_VALIDATE]` | 单源冲突席位上限 |
| `AIMBA_DG_TIER1_MIN_CONFIDENCE` | 浮点数 `[0.0, 1.0]` | `0.85` `[TO_VALIDATE]` | Tier 1 `top1_score` 下限 |
| `AIMBA_DG_TIER1_MIN_MARGIN` | 浮点数 `[0.0, 1.0]` | `0.15` `[TO_VALIDATE]` | Tier 1 `top1 - top2` 下限 |
| `AIMBA_DG_SENSITIVE_MIN_LATENCY_MS` | 非负整数毫秒 | `40` `[TO_VALIDATE]` | 敏感作用域下限耗时填充 |
| `AIMBA_DG_LAYER_B_W15` | 浮点数 `<= 0.0` | `0.0` `[TO_VALIDATE]` | 启动断言强制 `<= 0.0` |
| `AIMBA_DG_LAYER_B_TIMEOUT_MS` | 整数 `<= 15` `[TO_VALIDATE]` | `15` `[TO_VALIDATE]` | 超时按 `SR17-04` 分级降级：`VERIFIED_INTERNAL -> 0.0`、`EXTERNAL_UNVERIFIED -> 1.0` |


### `ADR-TEC-009` 五类封闭错误映射

| 本域错误 / 阻断信号 | `ADR-TEC-009` 封闭顶层类 | 处置 |
| :--- | :--- | :--- |
| `ERR_DG_CONFIG_INVALID_FAIL_CLOSED` | `INVARIANT_FATAL` | 启动 fail-closed，拒绝加载 |
| `FORGET_FENCE_BLOCKED` | `AUTHZ_DENIED` | 拒绝序列化，零遗忘内容泄漏 |
| `STALE_PERMISSION_EPOCH` | `CONFLICT_RETRYABLE` | 对齐 `ADR-TEC-011` `EpochStale`；拒绝序列化，仅在 `remaining_budget_ms > 0` 时由上层 Application UoW 幂等重检/重试 |
| `AUTHORITY_UNAVAILABLE_FAIL_CLOSED` | `DEPENDENCY_UNAVAILABLE` | 阻断输出（Fail-Closed，可重试） |
| `fallback_reason`（`TIMEOUT` / `CANCELLED` / `BACKEND_ERROR`） | `DEPENDENCY_UNAVAILABLE` | 原子回退 `DISCARD_PARTIAL_AND_USE_FULL_RRF (k=60)` |
| `fallback_reason`（`NON_FINITE_SCORE`） | `VALIDATION_INVALID` | 原子回退 `DISCARD_PARTIAL_AND_USE_FULL_RRF (k=60)` |

## 9. 验收门控

- **`GATE-DG-03`**：Layer A 严格位于 `INT-P0-02` 与 Graph 二次授权之后；Layer B `f01..f14` 零 `raw_memory_text` 读取；`f15_async_anomaly_penalty` 满足 `w_15 <= 0` 与 `<= 15 ms` `[TO_VALIDATE]` 超时回退。
- **`GATE-DG-05`**：`conflict_quota = ceil(top_k * 0.15)` `[TO_VALIDATE]`、`conflict_truncated` 遥测、`AIMBA_DG_CONFLICT_MAX_PER_SOURCE_GROUP` `[TO_VALIDATE]` 封顶、`T0/T1 > T3/T4` 优先级、原子 `ALL_OR_STUB` 零原文泄漏。
- **`GATE-DG-10`**：`SR23-03` 上限（`20` 候选 / `min(250 ms, remaining_budget_ms)` `[TO_VALIDATE]`）、100% `DISCARD_PARTIAL_AND_USE_FULL_RRF (k=60)` 回退、双同步复核全序及 `ERR_DG_CONFIG_INVALID_FAIL_CLOSED`。

## 10. 残余盲区

1. 目标 CPU 上 ONNX INT8 的 P50/P95/P99 延迟与 RSS 峰值尚未实测 `[TO_VALIDATE]`。
2. 长跨度指代消解、讽刺、隐式矛盾与领域缩写需在 `SR19-04` Holdout 集中专项覆盖。
3. 未聚类镜像或改写外部来源在缺乏血缘/内容指纹支持时可能削弱 `source_group` 反垄断效果。
4. 单候选早停例外需按风险等级单独标定。
5. `AIMBA_DG_SENSITIVE_MIN_LATENCY_MS` `[TO_VALIDATE]` 需在侧信道掩蔽与正常请求 P95 间取得平衡。
6. `pplx-decider-flash-v1.3` Q4 与 Q8、Vulkan 与 ROCm 的一致性回归需在生产 opt-in 前完成验证。
