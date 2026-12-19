---
document_metadata:
  domain: "architecture"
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
        - "Issue #3494 (CM16-05)：主动预激活、同步预检风险分级与元认知决策信封契约中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3494（CM16-05）的规范契约中文镜像；运行时验证仍为 OPEN/Unverified。"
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
    canonical_scope: "封闭四级 ActionRiskClassTaxonomy（DF-06）、TIER_1..TIER_3 适配器同步预检义务矩阵与 MetacognitivePreflightDecisionEnvelope"
    canonical_scope_id: "architecture/proactive-preactivation-sync-preflight-risk-class"
    canonical_scope_keywords:
      - "sync-preflight"
      - "risk-class-taxonomy"
      - "metacognitive-envelope"
      - "cm16-05"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "01-system-architecture/proactive-preactivation-and-sync-preflight-risk-class-contract.md"
    en: "docs/en/01-system-architecture/proactive-preactivation-and-sync-preflight-risk-class-contract.md"
    zh-CN: null
  steward: "Architecture Governance"
---

# 主动预激活、同步预检风险分级与元认知决策信封契约（`CM16-05`）

- 源规范：[根级完整规范文档](../../../01-system-architecture/proactive-preactivation-and-sync-preflight-risk-class-contract.md)
- 源文件版本：b159f2e4924abf6cd9585eda9532cb6b1300dce6
- 英文对应：[Proactive Pre-Activation, Sync Preflight Risk-Class Taxonomy, and Metacognitive Decision Envelope Contract](../../en/01-system-architecture/proactive-preactivation-and-sync-preflight-risk-class-contract.md)
- 状态：`Under-Review` / `Unverified`（面向 Issue `#3494` / `CM16-05`、闭合 `DF-06` 的 Stage-1 Pure-Arch 规范契约；绑定 `I-06`、`I-10`、`I-12`、`I-14`、`I-22`、`I-23`、`I-24`，严格限于 24 条规范不变量 `I-01`–`I-24`）。

## 1. `ActionRiskClassTaxonomy` 与适配器同步预检义务矩阵

- 所有动作 MUST 归入封闭四级风险枚举：`R0_OBSERVATIONAL_READ`、`R1_REVERSIBLE_LOCAL_DRAFT`、`R2_EXTERNAL_OR_SHARED_MUTATION`、`R3_IRREVERSIBLE_OR_PRIVILEGED_ACTION`。未分类动作 MUST 默认 Fail-Closed 归入 `R3`；`active_conflict_flag == true` 时即使 `R0`/`R1` 亦 MUST 强制升级为 `MANDATORY_SYNC_PREFLIGHT`（`I-14`）。
- `R2`（`R2_EXTERNAL_OR_SHARED_MUTATION` 或 `active_conflict_flag == true`）及 `R3` 超时、不可用或无效/过期/重放回执 MUST Fail-Closed 阻断（`BLOCK_PREFLIGHT_UNAVAILABLE` / `BLOCK_AND_ESCALATE`，零 Fail-Open 执行）。依据 `data-flows.md` `DF-06`（`#3201` / `#4246`），`TIER_3_PROXY` 在 `R3_IRREVERSIBLE_OR_PRIVILEGED_ACTION`（`Irreversible-External` / `Policy-Sensitive`）上**无条件禁止**（`FAIL_CLOSED_UNSUPPORTED`，`enforcement_guarantee = NONE`）；绑定 `(action_payload_sha256, memory_snapshot_epoch, lookup_provenance_digest, expires_at_utc)` 的一次性 `preflight_receipt_ref` 仅适用于 `TIER_3_PROXY` 的 `R2` 场景，严禁（MUST NOT）用于放行 `R3`。

## 2. `MetacognitivePreflightDecisionEnvelope` 与可证伪验收门禁（`GATE-CM16-05-01`..`06`）

- 四态 `decision_code ∈ {PROCEED_GROUNDED, PROCEED_WITH_CONFLICT_DISCLOSURE, ABSTAIN_INSUFFICIENT_MEMORY, BLOCK_PREFLIGHT_UNAVAILABLE}`，常量 `memory_trust_label: "UNTRUSTED_DATA"`（`I-12`），常量 `execution_state: "PREFLIGHT_ONLY_NOT_APPLIED"`（`I-06`、`I-10`），延迟与命中率预算标注 `TO_VALIDATE`（`I-22`）。
- `GATE-CM16-05-01..06` 验证 `R3` 默认兜底、冲突升级、`R2`/`R3` 超时/不可用/无效回执 Fail-Closed 阻断、`TIER_3_PROXY` 执行 `R3` 时无条件 `FAIL_CLOSED_UNSUPPORTED`（`enforcement_guarantee = NONE`）以及 `R2` 四字段 `(action_payload_sha256, memory_snapshot_epoch, lookup_provenance_digest, expires_at_utc)` 绑定及过期与一次性单次消费语义校验、信封常量以及 `I-22`/`I-23`/`I-24` 对等。
