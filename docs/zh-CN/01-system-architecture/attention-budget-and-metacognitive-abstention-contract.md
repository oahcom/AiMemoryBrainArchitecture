---
document_metadata:
  steward: "Architecture Governance"
  domain: architecture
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
      last_verification_note: null
    usage_status: Active
    modification_status: Pending-Reapproval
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
    source: "01-system-architecture/attention-budget-and-metacognitive-abstention-contract.md"
    en: "docs/en/01-system-architecture/attention-budget-and-metacognitive-abstention-contract.md"
    zh-CN: null
---

- 源规范：[01-system-architecture/attention-budget-and-metacognitive-abstention-contract.md](../../../01-system-architecture/attention-budget-and-metacognitive-abstention-contract.md)
- 源版本：9de1bd7f1ddf34e8cff6eaee52efec05184fda2c

# 注意力预算边界厘清与元认知 `Abstained` 一等结果契约（CM11-04）

## 1. 范围、责任方与不变量
- **范围**：收口 `#3287`（`CM11-04`），（a）严格区分 `ATTENTION-COST-001` 仓库治理切换代理与运行时 LLM 上下文注意力退化预算，并（b）定义贯穿 `Observer -> Activation -> Context` 的端到端元认知不确定性与 `Abstained` 一等结果契约。
- **责任方与对齐**：`Owner A`（System Architecture）主责，`Owner F`（Context）联审；与 `CM11-06`（`COG-04` Abstention 评测门禁）共享规范 `Abstained` 语义与拒绝阈值字段。
- **不变量**：强制满足 `I-07`、`I-16` 与 `I-23`/`I-24`。对既有 `01-system-architecture/ATTENTION-COST-001.{en,zh-CN}.md`、`data-flows.md`、`component-interactions.md` 及 `system-quality-attributes.md` 的回写延后至阶段二，以避免与在途 PR 发生文件碰撞。

## 2. `ATTENTION-COST-001` 边界与 AC8 一致性契约
- **严格域边界隔离**：
  - **仓库治理扇出切换代理**：仅度量仓库治理工单/文件切换开销，严禁作为运行时 LLM 上下文窗口质量的证明依据。
  - **运行时 LLM 注意力退化预算**：约束实时提示装配的有效上下文窗口、中间位置衰减阈值（Lost in the Middle）及干扰项 token 预算（对标 Lost in the Middle、RULER、NoLiMa 与 Chroma Context Rot）。
- **AC8 自洽与元数据闭环**：
  - 严禁同一文档内出现矛盾的 AC8 声明（如同时宣称 `AC8 SATISFIED` 与 `does not prove AC8 is satisfied`）；`ATTENTION-COST-001` 必须统一为单一受限声明（`GOVERNANCE_PROXY_ONLY; RUNTIME_AC8_UNPROVEN`）。
  - 所有章节交叉引用必须指向有效标题，且中英镜像必须补全双向 `bilingual_counterpart` 元数据。

## 3. 元认知传播与 `Abstained` 一等结果契约
- **强制透传（`Observer -> Activation -> Context`）**：严禁不确定性信号在阶段边界静默丢失；每一跳必须透传：
  - `calibrated_confidence`：归一化 `[0.0, 1.0]` 校准置信度。
  - `evidence_sufficiency`：枚举 `SUFFICIENT | PARTIAL | INSUFFICIENT | CONFLICTING`。
  - `abstention_threshold`：与 `COG-04` 同步的生效拒绝阈值。
- **`Abstained` 一等返回状态**：当 `calibrated_confidence < abstention_threshold` 或 `evidence_sufficiency == INSUFFICIENT` 时，管线必须返回一等结果 `Abstained { reason, missing_evidence_refs }` 而非编造低置信度综合回答（对标 Self-RAG、Adaptive-RAG 与 AbstentionBench）：
  - `reason`：枚举 `LOW_CALIBRATED_CONFIDENCE | MISSING_REQUIRED_EVIDENCE | UNRESOLVED_CONFLICT | SCOPE_OR_FORGET_REDACTED`。
  - `missing_evidence_refs`：缺失实体/声明/作用域标识的非空列表（遵循 `I-13`/`I-20` 脱敏）。

## 4. 可证伪验证门禁（`GATE-CM11-04-01..04`）
| 门禁编号 | 验证目标 | 通过判据 |
| --- | --- | --- |
| `GATE-CM11-04-01` | `ATTENTION-COST-001` 一致性检查 | `0` 处矛盾 AC8 声明、`0` 处错位章节引用、`0` 处空 `bilingual_counterpart`。 |
| `GATE-CM11-04-02` | `COG-04` 模式与枚举对等 | `data-flows` 状态机与 `COG-04` 评测契约共享同一 `Abstained` 枚举与拒绝阈值字段。 |
| `GATE-CM11-04-03` | `Observer -> Activation -> Context` 链路审计 | 跨阶段边界 `calibrated_confidence` 与 `evidence_sufficiency` 静默丢失率为 `0%`。 |
| `GATE-CM11-04-04` | 双语一致性（`I-23`/`I-24`） | `docs/en/` 与 `docs/zh-CN/` 结构、字段名与门禁编号 `100%` 一致。 |
