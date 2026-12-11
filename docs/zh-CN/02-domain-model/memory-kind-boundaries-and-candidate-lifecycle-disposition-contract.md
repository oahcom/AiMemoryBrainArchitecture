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
- 源文件版本：c6eb69bbd2b56a5da0f602891283a2774b298365
- 英文对应：[Memory Kind Boundaries, Candidate Rejection Disposition, and Consolidated Stage Contract](../../en/02-domain-model/memory-kind-boundaries-and-candidate-lifecycle-disposition-contract.md)
- 状态：`Under-Review` / `Unverified`（面向 Issue `#3490` / `CM16-01` 的 Stage-1 Pure-Arch 规范契约；绑定 `I-04`、`I-05`、`I-06`、`I-12`、`I-14`、`I-23`、`I-24`，严格限于 `I-01`–`I-24`）。

## 1. `MemoryKindRegistryContract`

- **冻结核心与受控扩展**：冻结 5 个核心 `memory_kind` 取值（`preference`、`episodic`、`procedural-description`、`semantic`、`environment-state`）及匹配 `^ext\.(owner-[a-i])\.[a-z][a-z0-9-]{2,48}$` 的受控扩展。未注册或格式错误的类别 MUST 以 `ERR_UNREGISTERED_MEMORY_KIND` Fail-Closed。
- **非执行数据天花板（`I-12`）**：每个 `memory_kind` MUST 携带 `execution_authority == DATA_ONLY_NON_EXECUTABLE`。特别是 `procedural-description` MUST 携带 `compiler_envelope_tag: "untrusted_memory_data:procedural-description"` 且 MUST NOT 进入系统或开发者指令槽位。
- **事实晋升禁令（`I-06`）**：`preference`、`procedural-description` 及全部 `goal`/`intent`/`plan` 扩展强制 `fact_promotion_policy == PROHIBITED`。

## 2. `CandidateRejectionDispositionContract`

- 对齐 `lifecycle-model.md` 与 `lifecycle-rejected-consolidated-relation-vocabulary-and-exact-lineage-contract.md`（`COG-20261209-02`：`Rejected` 为核心 `LifecycleState` 中冻结的终态，唯一允许的出边转换是 `Rejected -> Forgotten`，`I-20`），同时禁止 `Candidate -> Archived` 污染。
- 引入独立的 `CandidateDispositionLedger`，持久化与 `LifecycleState::Rejected` 不可变非内容审计信封分离存储的 `CandidateDispositionRecord` 拒收原因载荷（可在授权 `Rejected -> Forgotten` 下脱敏或擦除）：
  - `disposition_code ∈ {DISPOSITION_REJECTED_QUARANTINED, DISPOSITION_POLICY_DENIED, DISPOSITION_CONFLICT_HELD, DISPOSITION_EXPIRED}`
  - `recall_index_eligibility: "NEVER_INDEXED"`（不可变常量）
  - `audit_read_scope: "AUDIT_AND_FORENSICS_ONLY"`
  - `retention_ttl_seconds`：有界默认值 30d / 90d / 180d，硬上限 `<= 365d`
  - `reevaluation_policy: "IMMUTABLE_RESUBMIT_AS_NEW_CANDIDATE"`

## 3. `ConsolidationStageContract`

将 `Consolidated` 规范为**正交不可变派生元数据**，而非修改源 `LifecycleState`（`I-05`、`I-14`）：
- `consolidation_stage ∈ {NONE, EVALUATING_TRANSIENT, MATERIALIZED_DERIVED, SUPERSEDED_DERIVED, REVOKED_DERIVED}`
- `derived_from_refs[]`：非空的 `(source_memory_id, source_version_id, sha256_digest)` 列表（`I-05`）
- `source_lifecycle_mutation: "FORBIDDEN_IMMUTABLE_SOURCES"`
- `reversibility_policy ∈ {REVERSIBLE_TOMBSTONE_DERIVED, REVERSIBLE_REPLAY_FROM_SOURCES}`
- `unresolved_conflict_refs[]`：MUST 保留全部活跃的冲突源分支（`I-14`）。

## 4. 可证伪验收门禁（`GATE-CM16-01-01`..`06`）

- `GATE-CM16-01-01`：未注册 `memory_kind` 或格式错误的 `ext.*` 标识符以 `ERR_UNREGISTERED_MEMORY_KIND` Fail-Closed。
- `GATE-CM16-01-02`：任何声明 `execution_authority != DATA_ONLY_NON_EXECUTABLE` 或缺失 `untrusted_memory_data:<kind_id>` 标签的类别触发 CI 失败（`I-12`）。
- `GATE-CM16-01-03`：将 `preference`、`procedural-description` 或 `goal`/`intent`/`plan` 直接晋升为已验证 `Fact` 触发 CI 失败（`I-06`）。
- `GATE-CM16-01-04`：被拒 `Candidate` 永不进入 `LifecycleState::Archived` 或任何召回索引（`recall_index_eligibility == NEVER_INDEXED`）。
- `GATE-CM16-01-05`：`derived_from_refs[]` 为空、修改源 `LifecycleState` 或丢弃 `unresolved_conflict_refs[]` 的 `MATERIALIZED_DERIVED` 记录触发 CI 失败（`I-05`、`I-14`）。
- `GATE-CM16-01-06`：`I-23`/`I-24` 双语对等验证根文档、EN 与 zh-CN 镜像以一致的枚举和门禁 ID 交付。
