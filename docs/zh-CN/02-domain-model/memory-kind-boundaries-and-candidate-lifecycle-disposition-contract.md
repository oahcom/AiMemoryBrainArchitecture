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
        - "Issue #3490 (CM16-01)：记忆类别边界、候选拒收处置与整合派生阶段契约中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3490（CM16-01）的规范契约中文镜像；运行时验证仍为 OPEN/Unverified。"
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
    canonical_scope: "可扩展 memory_kind 注册表与非执行数据天花板、独立 CandidateDispositionLedger 与正交 ConsolidationStageContract"
    canonical_scope_id: "domain-model/memory-kind-boundaries-candidate-lifecycle-disposition"
    canonical_scope_keywords:
      - "memory-kind"
      - "candidate-disposition"
      - "consolidation-stage"
      - "cm16-01"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "02-domain-model/memory-kind-boundaries-and-candidate-lifecycle-disposition-contract.md"
    en: "docs/en/02-domain-model/memory-kind-boundaries-and-candidate-lifecycle-disposition-contract.md"
    zh-CN: null
  steward: "Owner B（主责：领域模型）、Owner D（记忆脑）、Owner E（记忆编译器）、Owner F（记忆运行时）"
---

# 记忆类别边界、候选拒收处置与整合派生阶段契约（`CM16-01`）

- 源规范：[根级完整规范文档](../../../02-domain-model/memory-kind-boundaries-and-candidate-lifecycle-disposition-contract.md)
- 源文件版本：0ec1f2efea71d1f459c711c0940a036ec890495f
- 英文对应：[Memory Kind Boundaries, Candidate Rejection Disposition, and Consolidated Stage Contract](../../en/02-domain-model/memory-kind-boundaries-and-candidate-lifecycle-disposition-contract.md)
- 状态：`Under-Review` / `Unverified`（面向 Issue `#3490` / `CM16-01` 的 Stage-1 Pure-Arch 规范契约；绑定 `I-04`、`I-05`、`I-06`、`I-12`、`I-14`、`I-23`、`I-24`，严格限于 `I-01`–`I-24`）。

## 1. `MemoryKindRegistryContract` 与 `CandidateRejectionDispositionContract`

- MUST 冻结 5 个核心 `memory_kind` 及扩展正则 `^ext\.(owner-[a-i])\.[a-z][a-z0-9-]{2,48}$`（未注册返回 `ERR_UNREGISTERED_MEMORY_KIND`）；全类别 MUST 锁定 `execution_authority == DATA_ONLY_NON_EXECUTABLE`（`I-12`）、`procedural-description` MUST 强制携带 `untrusted_memory_data:procedural-description` 且 MUST NOT 进入指令槽位，禁止 `preference`/`procedural-description`/`goal`/`intent`/`plan` 晋升为事实（`I-06`）。
- 通过独立 `CandidateDispositionLedger` 记录被拒候选（`NEVER_INDEXED`、`AUDIT_AND_FORENSICS_ONLY`、`retention_ttl_seconds <= 365d`、`IMMUTABLE_RESUBMIT_AS_NEW_CANDIDATE`），严禁污染 `LifecycleState::Archived`。

## 2. `ConsolidationStageContract` 与可证伪验收门禁（`GATE-CM16-01-01`..`06`）

- `Consolidated` 规范为正交不可变派生元数据（`NONE..REVOKED_DERIVED`），强制非空 `derived_from_refs[]`、`FORBIDDEN_IMMUTABLE_SOURCES`、可逆策略及 MUST 保留全部 `unresolved_conflict_refs[]`（`I-05`、`I-14`）。
- `GATE-CM16-01-01..06` 验证类别注册表、`I-12` 非执行边界、`I-06` 禁止晋升、`NEVER_INDEXED` 隔离、`I-05`/`I-14` 整合血缘与 `I-23`/`I-24` 双语对等。
