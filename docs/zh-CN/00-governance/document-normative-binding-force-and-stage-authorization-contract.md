---
document_metadata:
  domain: "security-governance"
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
        - "Issue #3729 (PG7-06)：文档规范绑定力防火墙（DEC-19 -> DEC-20）、5 轴权威膨胀防控与工程交接授权门禁契约中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3729（PG7-06）的规范契约中文镜像（锁定 Root blob SHA e97e4b4f320ad7666103ffadcf168b20c70c6194）；运行时验证仍为 OPEN/Unverified。"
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
    canonical_scope: "5 轴 432 组合短路真值表规范绑定力防火墙、DEC-19->DEC-20 非自批阶段授权信封与 DEC-18/I-21 下游消费防火墙"
    canonical_scope_id: "security-governance/document-normative-binding-force-stage-authorization"
    canonical_scope_keywords:
      - "binding-force-firewall"
      - "authority-inflation"
      - "dec-19-dec-20"
      - "pg7-06"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "00-governance/document-normative-binding-force-and-stage-authorization-contract.md"
    en: "docs/en/00-governance/document-normative-binding-force-and-stage-authorization-contract.md"
    zh-CN: null
  steward: "Owner A（主责：发布治理）、Owner B–I"
---

# 文档规范绑定力防火墙（`DEC-19 -> DEC-20`）、5 轴权威膨胀防控与工程交接授权门禁契约（`PG7-06`）

- 源规范：[根级完整规范文档](../../../00-governance/document-normative-binding-force-and-stage-authorization-contract.md)
- 源版本: e97e4b4f320ad7666103ffadcf168b20c70c6194
- 英文对应：[Document Normative Binding-Force Firewall (DEC-19 -> DEC-20), 5-Axis Authority-Inflation Prevention, and Engineering-Handoff Authorization Gate Contract](../../en/00-governance/document-normative-binding-force-and-stage-authorization-contract.md)
- 状态：`Under-Review` / `Unverified`（面向 Issue `#3729` / `PG7-06` 的 Stage-1 Pure-Arch 规范契约；绑定 `I-05`、`I-14`、`I-21`、`I-22`、`I-23`、`I-24`，严禁（MUST NOT）新增 `I-01..I-24` 之外的不变量）。

## 1. `binding_force_evaluation_record`（5 轴 432 组合短路真值表）

- 建立 11 级优先级短路规则，将 5 轴文档元数据的全部 `432` 种组合确定性映射为 `BINDING_REQUIREMENT | INFORMATIVE_RECORD_ONLY | PROHIBITED_COMBINATION`。
- 显式阻断权威膨胀组合（如 `Approved + Active + Canonical + Informative + Unverified` 或 `Unverified` 进入 `BINDING_REQUIREMENT`），并裁决仓库现有漂移样本（`context-staging-and-cache-policy.md`、`forget-fence-operation-and-publication-gate.md`、`phase-1-domain-model-freeze.md`）。

## 2. `stage2_authorization_envelope`（`DEC-19 -> DEC-20`）与 `downstream_consumption_firewall`（`DEC-18`、`I-21`）

- **Stage-2 授权信封**：强制要求 `DEC-19`（`#1037`）`VERIFIED_COMPLETE` 证明引用、`closed_target_whitelist[]`、职责分离（`author_id != approver_id`）及显式 `authorizes_downstream_crates: false`。
- **下游消费防火墙（`oahcom/AiMemoryBrain`）**：只读消费仅允许已冻结且已验证的 `BINDING_REQUIREMENT` 切片；硬阻断 `INFORMATIVE_RECORD_ONLY`、`Unverified`、`OPEN`、`CANDIDATE` 与 `TO_VALIDATE` 条目。
- **11 项 Fail-Closed 错误码**：7 项 `ERR_BINDING_*`、2 项 `ERR_STAGE2_*` 与 2 项 `ERR_FIREWALL_*`。

## 3. 可证伪验收门禁（`GATE-PG7-06-01`..`06`）

- `GATE-PG7-06-01`：完备的 5 轴 `432` 组合真值表，0 未映射单元且准确检出全部 3 个仓库样本。
- `GATE-PG7-06-02`：`Approved+Active+Canonical+Informative+Unverified` 返回 `PROHIBITED_COMBINATION` + `ERR_BINDING_*`。
- `GATE-PG7-06-03`：缺少 `#1037 VERIFIED_COMPLETE` 或自审批返回 `ERR_STAGE2_*`。
- `GATE-PG7-06-04`：强制校验 `closed_target_whitelist[]` 与 `authorizes_downstream_crates: false`。
- `GATE-PG7-06-05`：下游防火墙阻断 `OPEN`/`TO_VALIDATE` 条目（`DEC-18`、`I-21`）。
- `GATE-PG7-06-06`：`docs/en/` 与 `docs/zh-CN/` 双语一致性门禁通过（`I-23`/`I-24`）。
