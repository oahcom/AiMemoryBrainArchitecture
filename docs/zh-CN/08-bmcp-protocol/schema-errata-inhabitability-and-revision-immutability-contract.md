---
document_metadata:
  domain: "protocol"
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
        - "Issue #3727 (PG7-04)：BMCP Schema 勘误治理、分支可满足性见证门禁与摘要不可变性契约中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3727（PG7-04）的规范契约中文镜像；运行时验证仍为 OPEN/Unverified。"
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
    canonical_scope: "冻结 Schema 字节不可变性（默认 CONTIGUOUS_PATCH_BUMP 与 SemVer Rule 10）、全分支可满足性见证清单与描述分叉闭环协议"
    canonical_scope_id: "protocol/schema-errata-inhabitability-revision-immutability"
    canonical_scope_keywords:
      - "schema-errata"
      - "inhabitability-witness"
      - "revision-immutability"
      - "pg7-04"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "08-bmcp-protocol/schema-errata-inhabitability-and-revision-immutability-contract.md"
    en: "docs/en/08-bmcp-protocol/schema-errata-inhabitability-and-revision-immutability-contract.md"
    zh-CN: null
  steward: "Owner H（主责：BMCP 协议）、Owner A、Owner I"
---

# BMCP Schema 勘误治理、分支可满足性见证门禁与摘要不可变性契约（`PG7-04`）

- 源规范：[根级完整规范文档](../../../08-bmcp-protocol/schema-errata-inhabitability-and-revision-immutability-contract.md)
- 源文件版本：f9ffa7862077ab2d330cd7986b9cec3fd74dadf8
- 英文对应：[BMCP Schema Errata Governance, Non-Empty Inhabitability Witness Gate, and Digest-Preserving Revision Immutability Contract](../../en/08-bmcp-protocol/schema-errata-inhabitability-and-revision-immutability-contract.md)
- 状态：`Under-Review` / `Unverified`（面向 Issue `#3727` / `PG7-04` 的 Stage-1 Pure-Arch 规范契约；绑定 `I-05`、`I-14`、`I-16`、`I-22`、`I-23`、`I-24`，严禁新增 `I-25`）。

## 1. 冻结产物不可变性与勘误修订路径

- 严禁原地修改已冻结 Schema 字节（`ERR_BMCP_FROZEN_ARTIFACT_MUTATION`）；唯一默认路径为 `CONTIGUOUS_PATCH_BUMP`，受控例外 `-errata.<N>` + 账本整型 `errata_revision`（遵循 SemVer Rule 10，禁依赖 `+errata.N` 排序），`LEGACY_IN_PLACE_ERRATUM_GRANDFATHERED` 仅一次性授予 `1.2.17-errata-01`。

## 2. 分支可满足性见证、描述分叉闭环与门禁（`GATE-PG7-04-01`..`06`）

- 强制为每个 `oneOf`/`anyOf`/`if-then`/`propertyNames` 分支提供唯一命中正向见证与负向见证，JSON Pointer 绝对优先于 `/description`，定义 7 项 `ERR_BMCP_*` 错误码及 `GATE-PG7-04-01..06`。
