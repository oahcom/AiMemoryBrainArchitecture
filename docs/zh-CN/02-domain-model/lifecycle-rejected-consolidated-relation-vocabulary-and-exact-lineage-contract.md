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
        - "Issue #3198 (COG-20261209-02)：Rejected 与 Consolidated 生命周期、双层关系词表与精确血缘压缩契约中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3198（COG-20261209-02）的规范契约中文镜像；运行时验证仍为 OPEN/Unverified。"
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
    canonical_scope: "Rejected 终态、Consolidated 持久化阶段、双层 SemVer 关系词表、GRADE 与 A2-4 正交性及精确 LineageCompactionCheckpoint"
    canonical_scope_id: "domain-model/lifecycle-rejected-consolidated-relation-exact-lineage"
    canonical_scope_keywords:
      - "lifecycle-model"
      - "relation-vocabulary"
      - "lineage-compaction"
      - "cog-20261209-02"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "02-domain-model/lifecycle-rejected-consolidated-relation-vocabulary-and-exact-lineage-contract.md"
    en: "docs/en/02-domain-model/lifecycle-rejected-consolidated-relation-vocabulary-and-exact-lineage-contract.md"
    zh-CN: null
  steward: "Owner B（主责：领域模型）、Owner D（记忆脑与遗忘围栏）"
---

# `Rejected` 与 `Consolidated` 生命周期、双层关系词表与精确血缘压缩契约（`COG-20261209-02`）

- 源规范：[根级完整规范文档](../../../02-domain-model/lifecycle-rejected-consolidated-relation-vocabulary-and-exact-lineage-contract.md)
- 源文件版本：80360fb5988193ccb957a7b880d3e6adb973cf57
- 英文对应：[Rejected / Consolidated Lifecycle, Two-Tier Relation Vocabulary, and Exact Lineage Compaction Contract](../../en/02-domain-model/lifecycle-rejected-consolidated-relation-vocabulary-and-exact-lineage-contract.md)
- 状态：`Under-Review` / `Unverified`（面向 Issue `#3198` / `COG-20261209-02` 的 Stage-1 Pure-Arch 规范契约；绑定 `I-01`、`I-05`、`I-16`、`I-20`、`I-23`、`I-24`、`A2-4`，严格遵守 `I-01..I-24`）。

## 1. 冻结生命周期语义与双层 SemVer 关系词表

- `Rejected` 为终态且唯一合法出边为 `Rejected -> Forgotten`（`I-20`），任何指向 `Active`、`Archived`、`Candidate` 或 `Consolidated` 的出边 MUST Fail-Closed；`Consolidated` 为持久化阶段（Persisted Stage），MUST 具备崩溃可恢复性（`I-16`），默认对 Runtime 读不可见（`I-01`），恢复不确定时 Fail-Closed。
- 双层 SemVer 关系词表：`aimba.core.rel/*` 与受控扩展 `ext.<org>.<pack>/*`，未知/未注册/不兼容写入 MUST Fail-Closed（`I-16`）；四级 GRADE `EvidenceStrengthTier` 与 `A2-4` 严格正交。

## 2. 精确 `LineageCompactionCheckpoint` 与可证伪验收门禁（`GATE-DOM-01`..`03`）

- `LineageCompactionCheckpoint` 精确保留 `Set<CanonicalSourceIdentity>` 与 `forget_dependency_index_refs`，严禁以布隆过滤器或任何概率结构作为血缘/遗忘依赖权威依据；若恢复或遗忘解析时无法证明精确源身份成员关系，该操作 MUST Fail-Closed。
- `GATE-DOM-01..03` 验证生命周期转移与恢复、SemVer 词表 Fail-Closed 与 GRADE/`A2-4` 正交性、精确压缩往返及双语对等。
