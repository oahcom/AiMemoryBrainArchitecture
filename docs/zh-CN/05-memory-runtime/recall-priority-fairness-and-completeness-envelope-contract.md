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
      last_verification_note: "Issue #3739 的 Draft/Candidate 阶段 1 中文镜像规范，已对齐 Root blob a927b9371c3e63fe9b286e8b0f03a6285e05c911；Owner 验收与可执行验证仍待完成。"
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
    canonical_scope: "Normative design contract for recall priority P0..P3, DRR fairness, 5-step load shedding, and unified completeness envelope (Issue #3739 / Wave SR24-03)"
    canonical_scope_id: "memory-runtime/recall-priority-fairness-completeness"
    canonical_scope_keywords:
      - recall-priority
      - fair-queueing
      - load-shedding
      - completeness-envelope
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/recall-priority-fairness-and-completeness-envelope-contract.md"
    en: "docs/en/05-memory-runtime/recall-priority-fairness-and-completeness-envelope-contract.md"
    zh-CN: null
---

# 召回优先级分级（P0..P3）、公平队列赤字配额与真实完备性/遗漏信封契约

- 版本：1.0.0-draft
- 状态：**Draft / Candidate**（拟议规范性架构契约；合入并通过 Owner F、D、G、H、I 验收前非最终 SSOT）
- 源规范：[规范性原文](../../../05-memory-runtime/recall-priority-fairness-and-completeness-envelope-contract.md)
- 源版本: a927b9371c3e63fe9b286e8b0f03a6285e05c911
- 追踪 Issue：`#3739`（`Wave SR24-03`，Owner F；会签 D / G / H / I）
- 阶段 1 零碰撞边界：仅新增本独立契约及其 EN/ZH-CN 双语镜像；阶段 2 对 `05-memory-runtime/runtime-scheduling.md` 与 `05-memory-runtime/runtime-overview.md` 的最小交叉引用更新滞后至后续小 PR 完成。与 `SR16-06`（`#3378`）、`SR19-04`（`#3458`）、`SR20-04`（`#3471`）、`SR22-05`（`#3528`）正交无重叠；与 `SR24-06` 统一 `completeness_verdict` 及滞后字段。严禁修改 `crates/**`、`scripts/**`、`00-governance/**` 或 `14-ai-development/work-items/INDEX.md`。

## 1. 目标、不变量与所有权边界

本规范收口 `05-memory-runtime/runtime-scheduling.md`（§5 `L68-75`、§8 `L92-93`、§9 `L95-102`、§16 `L122-123`、§21 `L137-138`）中的 `CANDIDATE`/`OPEN`/`TO_VALIDATE` 契约空白，冻结以下三大机制：（a）Brain 独占且带不可信紧急度降级的 `recall_admission_classification`（`P0..P3`）；（b）基于 DRR 赤字公平队列与 5 阶降载阶梯的 `scheduler_fairness_and_overload_contract`；（c）与 `SR24-06` 统一的 `completeness_and_omission_envelope`。

- **强制执行的不变量：**
  - `I-06`：Recall 准入（`SchedulerLease`）为非持久化读准入（`durability_semantics: NON_DURABLE_READ_ADMISSION`），MUST NOT 与持久化 Compiler 事件接收混淆。
  - `I-12`：调用方 `caller_urgency_hint` 为不可信提示，无 Owner I `p0_eligibility_grant` 时 MUST NOT 获批 `P0`。
  - `I-13`：过载响应与 `retry_after_ms` MUST NOT 泄露跨租户 ID、全局队列深度、受保护 Scope 或未授权候选计数。
  - `I-15`：`completeness_verdict` 与双维滞后字段（`cursor_lag_commits`、`estimated_lag_ms`）MUST 保持强类型并与 `SR24-06` 一致。
  - `I-20`：高优先级 MUST NOT 削弱 Scope（`I-13`）、`ForgetFence`（`I-20`）或证据/一致性门限。

## 2. `recall_admission_classification`（`P0..P3` 与不可信紧急度降级）

1. 优先级分级（`P0` 安全/关键决策、`P1` 交互式有界、`P2` 后台刷新、`P3` 授权维护预热）严格归属 Brain 策略所有。
2. `P0` 准入 MUST 持有有效 Owner I `p0_eligibility_grant`；否则调度器 MUST 将其降级为 `effective_class <= P1` 并记录 `downgrade_reason = UNTRUSTED_URGENCY_CLAMPED`。
3. 未授权 `P3` 预热请求 MUST fail-closed 返回 `ERR_RT_P3_WARMUP_UNAUTHORIZED`。
4. `security_relaxation_permitted: false` MUST 在全部优先级下无条件成立。

## 3. `scheduler_fairness_and_overload_contract`（DRR 公平队列与 5 阶降载阶梯）

1. 调度器 MUST 按 `(authenticated_principal, scope_partition_hash)` 维护 DRR 赤字队列（`quantum_cost_units [TO_VALIDATE]`、`max_deficit_cap_units [TO_VALIDATE]`、`codel_target_sojourn_ms [TO_VALIDATE]`、`p0_reserved_capacity_ratio [TO_VALIDATE]`）；队列排空时 MUST 将赤字归零，防信用囤积。
2. 过载降载 MUST 严格按 5 阶顺序执行：
   `STEP_1_SHED_P3_WARMUP -> STEP_2_SHED_P2_BACKGROUND -> STEP_3_COALESCE_KEY_SAFE_REFRESH -> STEP_4_FAIR_SHARE_P1_NOISY_NEIGHBOR_THROTTLE -> STEP_5_TYPED_OVERLOAD_WITH_METADATA_FREE_RETRY_AFTER`。
3. 过载拒绝（`ERR_RT_OVERLOADED_SHED`、`ERR_RT_FAIR_SHARE_THROTTLED`）MUST 携带带抖动的 `retry_after_ms [TO_VALIDATE]`，且零跨租户或全局队列元数据泄露。
4. 一旦签发 `SchedulerLease`，`silent_drop_permitted: false` MUST 成立：全部已准入请求 MUST 到达显式终态（不可恢复内部故障返 `ERR_RT_POST_ADMISSION_ABORTED`）。

## 4. `completeness_and_omission_envelope`（与 `SR24-06` 统一）

1. `completeness_verdict` MUST 属于 6 态封闭枚举 `{COMPLETE, PARTIAL_BUDGET, PARTIAL_DEADLINE, PARTIAL_CHANNEL_FAILURE, PARTIAL_STALE_WATERMARK, DEGRADED_NON_GPU}`。
2. fail-closed 安全或权威故障（`ERR_RT_ADMISSION_AUTH_UNAVAILABLE`、`ERR_RT_FENCE_UNVERIFIABLE`、`ERR_RT_STRICT_WATERMARK_TIMEOUT`）MUST 返回强类型错误信封，MUST NOT 伪装为 `PARTIAL_*`。
3. `top_k_filled_is_not_complete_enforced: true` MUST 成立：只要 `omitted_channels[]`、`budget_exhausted_dimensions[]` 或 `stale_channel_lags[]`（含 `required_canonical_fence`、`observed_index_watermark`、`cursor_lag_commits`、`estimated_lag_ms`）任一非空，或 `early_stop_reason` 为非自然完结，输出 `COMPLETE` MUST fail-closed 阻断（`ERR_RT_ENVELOPE_INVARIANT_VIOLATION`）。

## 5. Fail-Closed 错误码表

| 错误码 | 建议 H 映射 | 触发条件与零泄露处置 |
| --- | --- | --- |
| `ERR_RT_ADMISSION_AUTH_UNAVAILABLE` | `503` | Owner I 鉴权/纪元不可达 -> 有界重试，禁泄策略细节 |
| `ERR_RT_P3_WARMUP_UNAUTHORIZED` | `403` | 无授权请求 `P3` 缓存预热 -> 拒绝，禁泄命中率 |
| `ERR_RT_OVERLOADED_SHED` | `503` | 触发降载阶梯 Step 1/2/5 -> 强制 `retry_after_ms [TO_VALIDATE]`，零跨租户元数据 |
| `ERR_RT_FAIR_SHARE_THROTTLED` | `429` | 触发 Step 4 单一 Principal 超 DRR 份额 -> 强制 `retry_after_ms [TO_VALIDATE]` |
| `ERR_RT_POST_ADMISSION_ABORTED` | `503` | 已签发租约后不可恢复内部异常 -> 显式终态错误，零静默丢弃 |
| `ERR_RT_FENCE_UNVERIFIABLE` | `503` | 序列化前无法复核 D/I 围栏 -> fail-closed 阻断 |
| `ERR_RT_STRICT_WATERMARK_TIMEOUT` | `504`/`503` | `STRICT` 请求截止前未追平水位 -> fail-closed 拒绝 |
| `ERR_RT_ENVELOPE_INVARIANT_VIOLATION` | `500` | 企图在存在遗漏/滞后通道时签发 `COMPLETE` -> 内部断言阻断 |

## 6. 可证伪验收门禁（`GATE-SR24-03-01..06`）

- `GATE-SR24-03-01`：不可信 `P0` 伪造降级与防饿死门禁（伪造 `CRITICAL` 100% 降级，合法 `P0` 零饿死）。
- `GATE-SR24-03-02`：DRR 跨 Principal 赤字公平性门禁（10x 噪声邻域优先限流，守规方获保障，排空赤字归零）。
- `GATE-SR24-03-03`：5 阶过载降载顺序与黑盒防元数据泄露探测门禁。
- `GATE-SR24-03-04`：准入后零静默丢弃混沌门禁（100% 签发租约请求到达显式终态）。
- `GATE-SR24-03-05`：`top-k full != COMPLETE` 与统一 `CompletenessAndOmissionEnvelope` 枚举校验门禁（联动 `SR24-06`）。
- `GATE-SR24-03-06`：高优先级下的权限与 `ForgetFence` 不变量 + 双语一致门禁（守 `I-20`/`I-22`/`I-23`/`I-24`）。
