---
document_metadata:
  domain: "domain-model"
  role: "design-specification"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #3657 (CM18-02)：Claim 置信度方法校准、追加式撤回恢复血缘与四轴双时态查询契约中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3657（CM18-02）的规范契约中文镜像；运行时验证仍为 OPEN/Unverified。"
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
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
    canonical_scope: "方法限定置信度校准与禁跨方法盲目聚合守卫、追加式 Claim 撤回恢复血缘及四轴双时态查询语义"
    canonical_scope_id: "domain-model/epistemic-calibration-reinstatement-bitemporal-query"
    canonical_scope_keywords:
      - "epistemic-calibration"
      - "append-only-reinstatement"
      - "bitemporal-query"
      - "cm18-02"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "02-domain-model/epistemic-calibration-reinstatement-and-bitemporal-query-contract.md"
    en: "docs/en/02-domain-model/epistemic-calibration-reinstatement-and-bitemporal-query-contract.md"
    zh-CN: null
  steward: "Owner B（主责：领域模型）、Owner A、Owner D、Owner E、Owner F、Owner G、Owner I"
---

# Claim 置信度方法校准、追加式撤回恢复血缘与四轴双时态查询契约（`CM18-02`）

- 源规范：[根级完整规范文档](../../../02-domain-model/epistemic-calibration-reinstatement-and-bitemporal-query-contract.md)
- 源文件版本：62715acf4db15301b0c56afed416b5a4405c0acf
- 英文对应：[Method-Qualified Confidence Calibration, Append-Only Claim Reinstatement, and Four-Axis Bitemporal Query Contract](../../en/02-domain-model/epistemic-calibration-reinstatement-and-bitemporal-query-contract.md)
- 状态：`Under-Review` / `Unverified`（面向 Issue `#3657` / `CM18-02` 的 Stage-1 Pure-Arch 规范契约；绑定 `I-04`、`I-05`、`I-14`、`I-15`、`I-22`、`I-23`、`I-24`，严禁新增 `I-25`）。

## 1. 方法限定置信度校准与追加式撤回恢复血缘

- `MethodQualifiedConfidenceCalibrationContractV1` 强制非 `CALIBRATED` 时 `calibrated_value: null`、`[TO_VALIDATE]` 校准指标上限，以及 `aggregation_compatibility_key` 禁跨方法盲目聚合守卫。
- `AppendOnlyClaimReinstatementLineageV1` 强制新 `reinstated_claim_id`、原记录永久不可变 `RETRACTED`、新证据/新置信度、`max_reinstatement_hops <= 3 [TO_VALIDATE]` 与 ForgetFence 阻断。

## 2. 四轴双时态查询与门禁（`GATE-CM18-02-01`..`06`）

- 严格区分 `event_time`、`valid_time`、`recorded_time` 与系统单调 `transaction_time`（`B(T1, T2)` 排除迟到 `recorded_time < T2 < tx_from`，禁未来 `known_by_t2`）；定义 8 项 `ERR_EPI_TEMP_*` 错误码及 `GATE-CM18-02-01..06`。
