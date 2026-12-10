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
        - "Issue #3655 (CM18-01)：Relation 词汇表治理、单规范有向边/逆向推导与 Provenance DAG 无环契约中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3655（CM18-01）的规范契约中文镜像；运行时验证仍为 OPEN/Unverified。"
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
    canonical_scope: "受控 Relation 词汇表注册、单规范有向边存储与逆向推导及严格 Provenance DAG 无环守卫（收口 INT-P1-06）"
    canonical_scope_id: "domain-model/relation-vocabulary-governance-provenance-dag"
    canonical_scope_keywords:
      - "relation-vocabulary"
      - "canonical-directed-edge"
      - "provenance-dag"
      - "int-p1-06"
      - "cm18-01"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "02-domain-model/relation-vocabulary-governance-and-provenance-dag-contract.md"
    en: "docs/en/02-domain-model/relation-vocabulary-governance-and-provenance-dag-contract.md"
    zh-CN: null
  steward: "Owner B（主责：领域模型）、Owner A、Owner D、Owner E、Owner F、Owner G、Owner I"
---

# Relation 词汇表治理、单规范有向边/逆向推导与 Provenance DAG 无环契约（`CM18-01` / `INT-P1-06`）

- 源规范：[根级完整规范文档](../../../02-domain-model/relation-vocabulary-governance-and-provenance-dag-contract.md)
- 源文件版本：83f791c5e661aca60a0ecdd15f746171258b1e5a
- 英文对应：[Relation Vocabulary Governance, Canonical Directed Edge/Inverse Policy, and Provenance DAG Acyclicity Contract](../../en/02-domain-model/relation-vocabulary-governance-and-provenance-dag-contract.md)
- 状态：`Under-Review` / `Unverified`（面向 Issue `#3655` / `CM18-01` 的 Stage-1 Pure-Arch 规范契约；绑定 `I-04`、`I-05`、`I-13`、`I-14`、`I-20`、`I-22`、`I-23`、`I-24`，严禁新增 `I-25`）。

## 1. 受控 Relation 词汇表与单规范有向边存储

- 不可变 SemVer 词汇表注册、硬分层 `PROVENANCE_LINEAGE | DOMAIN_RELATION`、`CANDIDATE -> ACTIVE -> DEPRECATED -> RETIRED`、默认 `DENY_CROSS_SCOPE` 与 `conflict_group_id`。
- 默认 `CANONICAL_SINGLE_EDGE` + `DERIVED_AT_QUERY_TIME`；仅白名单审批允许 `PAIRED_MATERIALIZED_EDGE` 且强制原子事务与 `forget_cascade_coupled: true`。

## 2. Provenance DAG 无环守卫（`INT-P1-06`）与门禁（`GATE-CM18-01-01`..`06`）

- 写前 `STRICT_FAIL_CLOSED` 无环与因果纪元校验、`mixed_layer_traversal_prohibited_in_forget: true`、`[TO_VALIDATE]` 遍历上限、`HALT_TRAVERSAL_AND_QUARANTINE_SUBGRAPH`、9 项 `ERR_REL_PROV_*` 错误码及 `GATE-CM18-01-01..06`。
