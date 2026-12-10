---
document_metadata:
  steward: "Architecture Governance"
  domain: domain-model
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
      last_verification_note: "Issue #3197（COG-20261209-01）的规范性架构契约；运行时实现与 CI 一致性单独追踪。"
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
    canonical_scope: "Epistemic TimeValue four-endpoint algebra, irreversible Claim retraction/reinstatement, GRADE strength_tier, and four-axis ConfidenceRecord calibration contract (COG-20261209-01)"
    canonical_scope_id: "domain-model/epistemic-timevalue-retraction-calibration"
    canonical_scope_keywords:
      - epistemic-semantics
      - timevalue-algebra
      - claim-retraction
      - reinstatement-link
      - four-axis-calibration
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "02-domain-model/epistemic-timevalue-retraction-calibration-contract.md"
    en: "docs/en/02-domain-model/epistemic-timevalue-retraction-calibration-contract.md"
    zh-CN: null
---

# 认识论 `TimeValue`、不可逆 `Claim` 撤回/恢复与四轴校准契约（`COG-20261209-01`）

- 版本：1.0.0-draft
- 状态：**Draft / 规范性架构目标**
- 源规范：[规范性原文](../../../02-domain-model/epistemic-timevalue-retraction-calibration-contract.md)
- 源版本：020ca2852cd55810af6e37a2ac9e5a15bff5d90a
- 范围：Issue `#3197`（`COG-20261209-01`）的纯架构规范，补充 `02-domain-model/epistemic-and-temporal-semantics.md`；不声称已存在 Rust 实现或运行时一致性。
- 关联不变量与权威记录：`I-01`、`I-05`、`I-14`、`I-15`、`I-23`、`I-24`；`OWNER-DECISION-FACT-RETRACTION-001`（保持 Owner B 权威边界不变）。

## 1. 证据评估与 GRADE 强度分级

1. **角色字段单一归属**：`EvidenceLink.role` 是证据关系角色的唯一规范承载者。`EvidenceAssessment` 严禁（MUST NOT）声明、接受或序列化重复的 `role` 字段。
2. **封闭四级 GRADE 枚举**：`EvidenceAssessment.strength_tier` 必须（MUST）严格取自 `HIGH | MODERATE | LOW | INSUFFICIENT`。实现必须（MUST）拒绝任何第五档、数字别名或隐式默认值。

## 2. `TimeValue` 四端点模型与符号化重叠代数

1. **四显式端点**：每个 `TimeValue` 区间必须（MUST）由四个显式端点 `(start_lower, start_upper, end_lower, end_upper)`、显式开闭边界标志 `(start_inclusive, end_inclusive)` 及明确时区类型表示。
2. **端点偏序校验规则**：合法 `TimeValue` 在端点已知时必须（MUST）满足 `start_lower <= start_upper`、`end_lower <= end_upper` 与 `start_lower <= end_upper`。任何端点逆序必须（MUST）确定性求值为 `INVALID_ENDPOINT_ORDER`。
3. **`FLOATING_UNKNOWN` 有界时区不确定性**：当时区类型为 `FLOATING_UNKNOWN` 时，校验器必须（MUST）按 `±14 hours`（`[-14h, +14h]`）展开不确定性，且严禁（MUST NOT）静默强转为 UTC 或折叠为单点时间戳。
4. **符号化 `evaluate_temporal_overlap(a, b)`**：重叠求值必须（MUST）在四端点表示上符号化执行，并确定性返回 `{OVERLAP, DISJOINT, INDETERMINATE, INVALID_ENDPOINT_ORDER}`：
   - 端点逆序返回 `INVALID_ENDPOINT_ORDER`。
   - `a.end_upper < b.start_lower` 或 `b.end_upper < a.start_lower`（或边界相等且至少一侧为开区间）返回 `DISJOINT`。
   - `a.start_upper <= b.end_lower` 且 `b.start_upper <= a.end_lower`（遵守闭区间边界相等语义）返回 `OVERLAP`。
   - 未知边界或 `±14h` 浮动包络导致无法证明分离或必然相交时返回 `INDETERMINATE`。

## 3. 不可逆 `Claim` 撤回与仅追加恢复

1. **仅追加不可逆性**：`Retracted` 不可逆且仅追加。系统严禁（MUST NOT）修改、删除或覆盖原始撤回记录。
2. **`ReinstatementLink` 约束**：恢复必须（MUST）追加新建携带 `SUPERSEDES_RETRACTION` 关系的 `ReinstatementLink`，且权威级别 `>=` 原撤回权威；低权威请求必须（MUST）被拒绝。
3. **禁止自动复活**：恢复严禁（MUST NOT）自动复活 `FactOutcome::Revoked`。
4. **禁止 `[t2, t3)` 时间渗漏**：在 `t2` 撤回并于 `t3`（`t3 > t2`）恢复 `Claim` 时，严禁（MUST NOT）将 `[t2, t3)` 视为活跃；确定性重放必须（MUST）完整保留溯源历史。

## 4. 四轴 `ConfidenceRecord` 校准契约

1. **严格校准门控**：凡 `calibration_status != CALIBRATED` 时，`ConfidenceRecord.calibrated_probability` 必须（MUST）为 `null`。
2. **已校准值域**：仅 `CALIBRATED` 允许非空 `calibrated_probability`，且必须（MUST）为 `[0.0, 1.0]` 内有限数值。
3. **四轴严格分离**：证据强度（`strength_tier`）、认识置信度、时间确定性与 `calibration_status` 必须（MUST）保持独立维度，严禁（MUST NOT）折叠为单一分数。

## 5. 可证伪验收与 CI 门禁矩阵

| 门禁 ID | 规范目标 | 通过条件 | 蓄意反例（MUST Fail） |
| --- | --- | --- | --- |
| `GATE-EPI-01` | Schema 与字段归属 | 仅 `EvidenceLink.role`；GRADE `strength_tier` 属于 `{HIGH, MODERATE, LOW, INSUFFICIENT}` | 存在 `EvidenceAssessment.role` 或 `strength_tier: "VERY_LOW"` |
| `GATE-EPI-02` | 时间代数 | 四端点合法、`FLOATING_UNKNOWN` `±14h`、确定性符号重叠 | 将 `FLOATING_UNKNOWN` 强转为 UTC 或 `start_lower > start_upper` |
| `GATE-EPI-03` | 仅追加语义与校准 | 撤回不可变、`SUPERSEDES_RETRACTION`、权威 `>=`、不复活 `FactOutcome::Revoked`、无 `[t2, t3)` 渗漏、非 `CALIBRATED` 概率为 `null` | 原地修改撤回、低权威恢复、`[t2, t3)` 渗漏或 `UNCALIBRATED` 携带非空概率 |
