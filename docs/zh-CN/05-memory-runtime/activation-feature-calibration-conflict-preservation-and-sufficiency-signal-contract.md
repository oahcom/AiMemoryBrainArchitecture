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

# 激活特征向量校准、冲突原子协同激活与上下文充足性信号契约

<!-- BILINGUAL-MANIFEST: COMPLETE -->
- Source: [05-memory-runtime/activation-feature-calibration-conflict-preservation-and-sufficiency-signal-contract.md](../../../05-memory-runtime/activation-feature-calibration-conflict-preservation-and-sufficiency-signal-contract.md)
- Source revision: 953313f4d0a8a7f36895db54dbf1029783992896

## 1. 范围与规范性权威

本规范契约用于闭环 `SR21-04`（`I-06`、`I-12`、`I-13`、`I-14`、`I-20`、`I-22`、`I-23`、`I-24`），定义 Stage-1 至 Stage-2 硬门禁防火墙、原子 `ConflictBundle` 协同激活、确定性基线向学习排序器晋升与自动回退，以及 `Owner G -> Owner F` 上下文充足性反馈信号契约。计划在 Stage-2 回链的锚点：`05-memory-runtime/activation-policy-engine.md`（L54、L74、L104-106、L114、L141）。

## 2. `ActivationFeatureVectorAndPolicyEnvelope`（`I-06`、`I-13`、`I-14`、`I-20`）

1. 特征向量 MUST 绑定封闭 6 值 `TaskClass` 枚举与 4 级序数 `evidence_support_tier`（`TIER_0_UNVERIFIED_INTENT` 至 `TIER_3_PRIMARY_VERIFIED`）；`TIER_0_UNVERIFIED_INTENT` MUST 绝不冒充或提升为已验证事实（`I-06`）。
2. **Stage-1 至 Stage-2 硬门禁防火墙**：仅携带 `stage1_gate_receipt.gate_passed == true` 的候选条目可进入 Stage-2 排序层；学习或启发式排序器零权限复活被作用域或遗忘围栏剔除的候选（`I-13`、`I-20`）。
3. **原子 `ConflictBundle` 协同激活（`I-14`）**：严禁将同一 `ConflictSet` 成员拆裂至 `recommend_now` 与 `exclude`。若整个冲突束超出当前 Token 预算，MUST 将整束原子路由至 `require_explicit_recall` 或 `recommend_deferred`。

## 3. `DeterministicBaselineToLearnedRankerPromotionContract`（`I-22`）

1. 零 LLM 确定性规则表/线性基线锁定为永久回退兜底；所有数值权重、阈值与 ECE 容忍度 MUST 标注 `TO_VALIDATE`（`I-22`）。
2. 学习排序器晋升 MUST 具备签名 `PromotionCertificate`、去偏 ECE/Brier 校准达标、`0` 硬门禁复活以及 `conflict_bundle_atomicity_rate == 1.0`。
3. 出现任何校准回归、模式违背或异常时，MUST 自动 Fail-Closed 回退至基线（`RANKER_FALLBACK_TO_BASELINE`）。

## 4. `ContextSufficiencySignalContract`（`Owner G -> Owner F`）

1. 信号字段包含：`context_snapshot_epoch`、`scope_id`（`I-13`）、`context_budget_remaining_tokens`、`already_resident_memory_version_refs`（抑制已驻留记忆重复激活抖动）、`sufficiency_state` 属于 `{SUFFICIENT, MARGINAL_BUDGET, DEFICIT_REQUIRES_RECALL}` 及 `eviction_pressure`。
2. 信号缺失、陈旧或作用域不匹配时，Owner F MUST 默认 Fail-Closed 降级至 `SUFFICIENCY_SIGNAL_DEGRADED`，且不放松安全或冲突保留约束。

## 5. 一致性验证门禁

| 门禁 ID | 验证准则 |
| :--- | :--- |
| `GATE-SR21-04-01` | Stage-1 硬门禁防火墙零复活断言（`I-13`、`I-20`）。 |
| `GATE-SR21-04-02` | `ConflictBundle` 原子协同激活率等于 `1.0`，零单侧拆分（`I-14`）。 |
| `GATE-SR21-04-03` | `TIER_0_UNVERIFIED_INTENT` 严禁冒充或归类为已验证事实（`I-06`）。 |
| `GATE-SR21-04-04` | 学习排序器晋升校验 `PromotionCertificate`，回归时自动回退 `RANKER_FALLBACK_TO_BASELINE`（`I-22`）。 |
| `GATE-SR21-04-05` | `ContextSufficiencySignal` 抑制驻留重激活抖动，缺失/陈旧时 Fail-Closed 降级为 `SUFFICIENCY_SIGNAL_DEGRADED`。 |
| `GATE-SR21-04-06` | 纯架构边界与 `I-23`/`I-24` 双语镜像对等通过。 |
