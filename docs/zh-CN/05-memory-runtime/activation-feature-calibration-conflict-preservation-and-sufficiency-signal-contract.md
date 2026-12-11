---
document_metadata:
  steward: "F — Memory Runtime"
  domain: memory-runtime
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: NOT_RECORDED
      decision_date: NOT_RECORDED
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "00-governance/architecture-document-management-policy.md"
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Memory Runtime normative contract: activation-feature-calibration-conflict-preservation-and-sufficiency-signal-contract"
    canonical_scope_id: "memory-runtime/activation-feature-calibration-conflict-preservation-and-sufficiency-signal-contract"
    canonical_scope_keywords:
      - "memory-runtime"
      - "activation-feature-calibration-conflict-preservation-and-sufficiency-signal-contract"
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/activation-feature-calibration-conflict-preservation-and-sufficiency-signal-contract.md"
---

# 激活特征标定、原子冲突协同激活与上下文充足度信号契约

<!-- BILINGUAL-MANIFEST: COMPLETE -->
- Source: [05-memory-runtime/activation-feature-calibration-conflict-preservation-and-sufficiency-signal-contract.md](../../../05-memory-runtime/activation-feature-calibration-conflict-preservation-and-sufficiency-signal-contract.md)
- Source revision: d35c0b3f0cdc221df9acce96a884b2f135e16929

## 1. 范围与规范性权威

本规范契约用于闭环 `SR21-04`（`I-06`、`I-12`、`I-13`、`I-14`、`I-20`、`I-22`、`I-23`、`I-24`），规定 Stage-1 至 Stage-2 硬门禁防火墙、原子 `ConflictBundle` 协同激活、确定性基线至学习型排序器的晋升与自动回退机制，以及 `Owner G -> Owner F` 上下文充足度反馈契约。计划在 Stage-2 回链的锚点：`05-memory-runtime/activation-policy-engine.md`（§1 Purpose、§4 Inputs / Outputs、§7 Policy Model and Weights、§9 Claim / Conflict — INT-P1-02、§18 Dependencies and Open Questions）。

## 2. `ActivationFeatureVectorAndPolicyEnvelope`（`I-06`、`I-13`、`I-14`、`I-20`）

1. **封闭枚举定义**：
   - `TaskClass`（封闭 6 值枚举）：`{FACTUAL_LOOKUP, PROCEDURE_EXECUTION, DECISION_SUPPORT, CONTINUITY_RECALL, CONFLICT_AUDIT, SAFETY_VERIFICATION}`。
   - `evidence_support_tier`（封闭 4 级序数枚举）：`{TIER_0_UNVERIFIED_INTENT, TIER_1_SINGLE_DERIVED, TIER_2_CORROBORATED_OBSERVATION, TIER_3_PRIMARY_VERIFIED}`；`TIER_0_UNVERIFIED_INTENT` MUST NEVER 被提升或呈现为已验证事实（`I-06`）。
2. **Stage-1 至 Stage-2 硬门禁防火墙与异常/缺失特征故障关闭处理**：
   - 仅携带 `stage1_gate_receipt.gate_passed == true` 的候选方 MAY 进入 Stage-2 排序；缺失、未校验或未通过回执 MUST 以 `EXCLUDE_HARD_GATE` 硬拒绝（`I-13`、`I-20`）。
   - 未知或缺失的 `evidence_support_tier` 值 MUST 故障关闭钳位至 `TIER_0_UNVERIFIED_INTENT`。
   - 任何 `NaN`、`Inf` 或越界数值特征/分数均 MUST 立即触发 `RANKER_FALLBACK_TO_BASELINE`。
3. **原子 `ConflictBundle` 协同激活（`I-14`）**：
   - 严禁对 `ConflictBundle` 进行拆分或单边部分截断（例如将一侧放入 `recommend_now` 而丢弃或排除对立成员），触发时 MUST 故障关闭并返回 `ERR_CONFLICT_BUNDLE_SPLIT_FORBIDDEN`。
   - **`ConflictSet` 标识映射与成员闭包**：每个 `ConflictBundle` MUST 携带与规范 `Conflict Set`（`INT-P1-02`）1:1 映射的确定性 `conflict_set_id`，以及经完整 `Conflict Set` 成员校验的 `member_closure_digest`；不完整或未校验的闭包 MUST 故障关闭并返回 `ERR_CONFLICT_BUNDLE_SPLIT_FORBIDDEN`。
   - **超预算整包路由规则**：若完整 `ConflictBundle` 超出 `context_budget_remaining_tokens`，运行时 MUST 将整个冲突包原子路由至 `require_explicit_recall`（当冲突严重度为阻断级或 `sufficiency_state in {DEFICIT_REQUIRES_RECALL, SUFFICIENCY_SIGNAL_DEGRADED}` 时），且仅当冲突严重度为非阻断级且 `sufficiency_state in {SUFFICIENT, MARGINAL_BUDGET}` 时 MAY 原子路由至 `recommend_deferred`，绝不得输出单边子集。

## 3. `DeterministicBaselineToLearnedRankerPromotionContract`（`I-22`）

1. 零 LLM 依赖的确定性规则/线性基线锁定为永久回退底座；所有数值权重、阈值与 ECE 容差均 MUST 标注 `TO_VALIDATE`（`I-22`）。
2. **`PromotionCertificate` 必填 `I-22` 字段**：`model_artifact_digest`、`feature_schema_version`、`calibration_dataset_digest`、`debiased_ece_score`（`TO_VALIDATE`）、`brier_score`（`TO_VALIDATE`）、`hard_gate_resurrection_count`（MUST 等于 `0`）、`conflict_bundle_atomicity_rate`（MUST 等于 `1.0`）、`issued_at_utc`、`expires_at_utc` 与 `issuer_signature`。
3. **四项强制晋升门禁**：学习型排序器晋升 MUST 同时满足：(a) `issuer_signature` 有效未过期且 `feature_schema_version` 匹配；(b) `debiased_ece_score` 与 `brier_score` 处于 `TO_VALIDATE` 容差内；(c) `hard_gate_resurrection_count == 0`；(d) `conflict_bundle_atomicity_rate == 1.0`。
4. 任何标定退化、证书过期、Schema 违规或 `NaN`/`Inf`/越界异常均 MUST 触发自动故障关闭回退（`RANKER_FALLBACK_TO_BASELINE`）。

## 4. `ContextSufficiencySignalContract`（`Owner G -> Owner F`）

1. 信号字段与 Owner F 消费契约：`context_snapshot_epoch`、`scope_id`（`I-13`）、`context_budget_remaining_tokens`、`already_resident_memory_version_refs`（抑制驻留项重复重激活抖动）、`sufficiency_state`（封闭 4 值枚举 `{SUFFICIENT, MARGINAL_BUDGET, DEFICIT_REQUIRES_RECALL, SUFFICIENCY_SIGNAL_DEGRADED}`）与 `eviction_pressure`。Owner F 消费时 MUST 校验 `scope_id` 与新鲜度，缺失、过期或域失配时失败封闭降级为 `SUFFICIENCY_SIGNAL_DEGRADED` 并启用保守预算上限。
2. **`ContextSufficiencySignal` 决策矩阵**：

| 信号状态 | 激活与准入动作 | 超预算 `ConflictBundle` 路由 |
| :--- | :--- | :--- |
| `SUFFICIENT` | 抑制 `already_resident_memory_version_refs` 重复激活；仅在 `context_budget_remaining_tokens` 内准入高价值净新增候选。 | 原子 `require_explicit_recall`（若 `blocking`）或 `recommend_deferred`（若 `non-blocking`） |
| `MARGINAL_BUDGET` | 抑制已驻留引用；在 `eviction_pressure` 下收紧准入，同时保持 `I-13`/`I-14`/`I-20` 不降级。 | 原子 `require_explicit_recall`（若 `blocking`）或 `recommend_deferred`（若 `non-blocking`） |
| `DEFICIT_REQUIRES_RECALL` | 在安全与预算边界内扩展有界召回，不放宽硬门禁。 | 原子 `require_explicit_recall` |
| 缺失 / 过期 / 作用域不匹配 | 故障关闭降级至 `SUFFICIENCY_SIGNAL_DEGRADED` 并应用保守预算上限（`I-13`/`I-14`/`I-20` 保持完整）。 | 原子 `require_explicit_recall` |

## 5. 一致性验证门禁

| Gate ID | 验证标准 |
| :--- | :--- |
| `GATE-SR21-04-01` | Stage-1 硬门禁防火墙确保 `0` 复活（缺失/失败回执均返回 `EXCLUDE_HARD_GATE`；`I-13`、`I-20`）。 |
| `GATE-SR21-04-02` | `ConflictBundle` 原子协同激活率等于 `1.0`，单边拆分返回 `ERR_CONFLICT_BUNDLE_SPLIT_FORBIDDEN`，超预算整包原子路由（`I-14`）。 |
| `GATE-SR21-04-03` | `TIER_0_UNVERIFIED_INTENT` 永不被提升为已验证事实，未知等级故障关闭钳位至 `TIER_0_UNVERIFIED_INTENT`（`I-06`）。 |
| `GATE-SR21-04-04` | 学习型排序器校验全部 `PromotionCertificate` `I-22` 字段与 4 项晋升门禁，遇退化或 `NaN`/`Inf`/越界输入自动触发 `RANKER_FALLBACK_TO_BASELINE`（`I-22`）。 |
| `GATE-SR21-04-05` | `ContextSufficiencySignal` 强制执行 4 状态决策矩阵、抑制常驻项重复激活抖动，并在信号缺失/过期/不匹配时故障关闭至 `SUFFICIENCY_SIGNAL_DEGRADED`。 |
| `GATE-SR21-04-06` | 纯架构边界与 `I-23`/`I-24` 双语一致性检查通过。 |
