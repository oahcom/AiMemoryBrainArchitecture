---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-context
  role: design-specification
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: null
      decision_date: null
      approved_version:
        scheme: content-hash
        value: "90874476a75d1dd73aa004b7b3f4aceeb5b9879b84f6742343b1a5b9d6b9c278"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2027-183/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-10"
      last_verification_note: "语言镜像已绑定根规范 Blob b94d6cb18384449e493a8a67eddfafa4167e98c0；为 Issue #3287（AID-2027-183）创建。"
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
    canonical_scope: "CM11-04 Attention-Degradation Budget and Metacognitive Abstained Contract"
    canonical_scope_id: "memory-context/cm11-04-attention-budget-abstained"
    canonical_scope_keywords:
      - "cm11-04"
      - "attention-budget"
      - "abstained"
      - "metacognition"
      - "issue-3287"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "06-memory-context/cm11-04-attention-budget-and-abstained-contract.md"
    en: "docs/en/06-memory-context/cm11-04-attention-budget-and-abstained-contract.md"
    zh-CN: null
---
# CM11-04 注意力退化预算与元认知 Abstained 契约

- 源规范：[规范性原文](../../../06-memory-context/cm11-04-attention-budget-and-abstained-contract.md)
- 源版本: b94d6cb18384449e493a8a67eddfafa4167e98c0
- 英文对照：[CM11-04 Attention-Degradation Budget and Metacognitive Abstained Contract](../../en/06-memory-context/cm11-04-attention-budget-and-abstained-contract.md)
- 状态：Under-Review（Issue #3287 的 CM11-04 P1 契约；Owner A+F；严格保持 I-01 至 I-24 共 24 条架构不变量）。
- 责任方：Session A（系统架构）+ Session F（记忆上下文）。

## 1. 治理代理指标与运行时注意力退化预算（AC8）

包括 Lost in the Middle（`arXiv:2307.03172`）、RULER（`arXiv:2404.06654`）、NoLiMa（`arXiv:2502.05167`）及 Chroma Context Rot 在内的实证评估表明，随着中段占用率与干扰项比例上升，名义 Token 容量会高估实际有效推理准确率。

1. 上下文组装**必须 (MUST)** 区分治理扇出成本代理指标（`ATTENTION-COST-001`）与运行时 LLM 注意力退化预算（`AC8`），且**不得 (MUST NOT)** 将原始上下文窗口大小视为有效注意力容量的替代指标。
2. 每个运行时上下文预算配置**必须 (MUST)** 显式声明四个 `AC8` 边界参数：`effective_context_window_tokens`、`u_shaped_middle_zone_cap`、`max_distractor_ratio` 与 `required_head_tail_anchor_slots`。
3. 高显著性证据与规范性约束**必须 (MUST)** 放置于 `required_head_tail_anchor_slots` 中，且组装后的中段区 Token 数量**不得 (MUST NOT)** 超过 `u_shaped_middle_zone_cap` 或 `max_distractor_ratio`。

## 2. 元认知信号传播（Observer -> Activation -> Context）

依据 Self-RAG（`arXiv:2310.11511`）、Adaptive-RAG（`arXiv:2403.14403`）与 AbstentionBench（`arXiv:2506.09038`），置信度与充分性信号必须在端到端链路中保持显式传递，而非在事后从空 Token 缓冲区反推。

1. `Observer -> Activation -> Context` 流水线**必须 (MUST)** 在每次阶段转换中将 `calibrated_confidence`、`evidence_sufficiency` 与 `abstention_threshold` 作为显式强类型字段传播。
2. 下游阶段**不得 (MUST NOT)** 在未记录阶段边界转换的情况下静默截断、覆盖或丢弃上游的 `calibrated_confidence` 或 `evidence_sufficiency` 缺口。

## 3. 一等公民 ContextOutcome::Abstained 契约（CM11-06 / COG-04）

1. 上下文组装**必须 (MUST)** 返回与 `CM11-06`（`COG-04`）对齐的一等公民枚举 `ContextOutcome`，其成员仅限 `DELIVERED` 或 `Abstained { reason, missing_evidence_refs, calibrated_confidence, boundary_stage }`。
2. 每当 `calibrated_confidence < abstention_threshold` 或在 `AC8` 预算下 `evidence_sufficiency` 未满足时，上下文阶段**必须 (MUST)** 返回 `ContextOutcome::Abstained`，且**不得 (MUST NOT)** 编造推测性摘要或将 `Abstained` 静默降级为空 `DELIVERED` 载荷。
3. 收到 `ContextOutcome::Abstained` 后，编排器**可以 (MAY)** 在显式重试预算且遵守 `ATTENTION-COST-001` 限制的前提下，发起一次受控的扩展作用域二次检索。

## 4. 只读隔离与不变量保持（I-07、I-08）

1. 执行 `AC8` 注意力退化预算或返回 `ContextOutcome::Abstained` **不得 (MUST NOT)** 写入 Canonical Memory（I-07），且**不得 (MUST NOT)** 变更 `ForgetFence` 状态或可见性保证（I-08）。
2. 本契约严格保持现有 24 条架构不变量（I-01 至 I-24），不引入任何新增不变量。
