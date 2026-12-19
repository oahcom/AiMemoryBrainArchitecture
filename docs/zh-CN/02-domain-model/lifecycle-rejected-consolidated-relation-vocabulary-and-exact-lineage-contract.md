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
  steward: "Architecture Governance"
---

# `Rejected` 与 `Consolidated` 生命周期、双层关系词表与精确血缘压缩契约（`COG-20261209-02`）

- 源规范：[根级完整规范文档](../../../02-domain-model/lifecycle-rejected-consolidated-relation-vocabulary-and-exact-lineage-contract.md)
- 源文件版本：a3bd23665688e25b613d892fa5eab3d21b887258
- 英文对应：[Rejected / Consolidated Lifecycle, Two-Tier Relation Vocabulary, and Exact Lineage Compaction Contract](../../en/02-domain-model/lifecycle-rejected-consolidated-relation-vocabulary-and-exact-lineage-contract.md)
- 状态：`Under-Review` / `Unverified`（面向 Issue `#3198` / `COG-20261209-02` 的 Stage-1 Pure-Arch 规范契约；绑定 `I-01`、`I-05`、`I-16`、`I-20`、`I-23`、`I-24`、`A2-4`，严格遵守 `I-01..I-24`）。

## 1. 冻结生命周期语义（`Rejected` 与 `Consolidated`）

- **`Rejected`（终态）**：冻结的终态生命周期状态，其**唯一允许的出边转移**为 `Rejected -> Forgotten`（`I-20`）。任何指向 `Active`、`Archived`、`Candidate` 或 `Consolidated` 的出边 MUST Fail-Closed。
- **`Consolidated`（持久化阶段）**：冻结为持久的 **Persisted Stage**——既非瞬时内存优化，亦非终态生命周期状态。它 MUST 具备崩溃可恢复性（`I-16`），默认对 Runtime 召回读不可见（`I-01`），且在不完整或不确定恢复时 **Fail-Closed**。
- **Stage-2 镜像同步**：延迟的 Stage-2 更新将同步 `docs/zh-CN/02-domain-model/lifecycle-model.md`（决策状态 -> `DECIDED (Phase 1)`）并去重 `relationships-and-provenance.md`（EN/ZH 镜像）中重复的 `## 11.` 标题。

## 2. 双层 SemVer 关系词表与 GRADE 正交性

1. **核心内核（`aimba.core.rel/*`）**：受 SemVer 治理的规范关系谓词。
2. **受控扩展注册表（`ext.<org>.<pack>/*`）**：已注册扩展包须声明 `(registry_id, pack_semver, compatibility_range, schema_digest_sha256)` 并支持确定性查询。
- **Fail-Closed 写入门禁**：未知、未注册、版本不兼容或未授权的扩展关系 MUST Fail-Closed（`I-16`）。
- **GRADE 与 `A2-4` 正交性**：`EvidenceStrengthTier` 保持精确的 4 级 GRADE 枚举（`HIGH | MODERATE | LOW | INSUFFICIENT`（禁用别名，与 `02-domain-model/epistemic-and-temporal-semantics.md` §4.1 对齐）），且与 `A2-4` 严格正交。

## 3. 精确非概率血缘压缩（`LineageCompactionCheckpoint`）

- **`LineageCompactionCheckpoint`**：精确保留 `Set<CanonicalSourceIdentity>` 与 `forget_dependency_index_refs[]`，并附带密码学摘要 `checkpoint_digest_sha256`（`I-05`、`I-20`）。
- **概率结构禁令**：严禁将布隆过滤器及任何概率成员结构作为血缘或遗忘依赖的权威数据结构。
- **Fail-Closed 重建**：若在恢复或遗忘解析期间无法证明精确的源身份成员关系，该操作 MUST Fail-Closed。

## 4. 可证伪验收门禁（`GATE-DOM-01`..`03`）

- **`GATE-DOM-01`**：穷举状态转移测试证明 `Rejected -> Forgotten` 为唯一出边，且 `Consolidated` 持久化、崩溃可恢复、对默认 Runtime 隐藏，并在恢复不确定时 Fail-Closed。
- **`GATE-DOM-02`**：注册表测试仅接受 SemVer 合法的核心或已注册扩展关系；未知/未注册/不兼容写入 Fail-Closed；GRADE 保持 4 级且与 `A2-4` 正交。
- **`GATE-DOM-03`**：压缩往返测试证明精确的 `Set<CanonicalSourceIdentity>` 等价性、保留 `forget_dependency_index_refs`、拒绝布隆过滤器权威，并断言唯一标题与 `I-23`/`I-24` 双语对等。
