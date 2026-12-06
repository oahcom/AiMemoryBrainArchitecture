---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Architecture Governance（记录 Owner 选定的 #1128 方向；受影响领域 Owner 保留实现责任）"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "AID-2027-061；记录 Owner 选定的 Option B；不声明本文已获规范批准"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "仅记录选定的方向；尚未证明实现及回归测试符合该方向。"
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
    canonical_status: Non-Canonical
    canonical_scope: "记录 Owner 选定的安全 partial-Scope 投影方向的信息性伴生文件"
    canonical_scope_id: "security-governance/partial-scope-projection-addendum"
    canonical_scope_keywords:
      - scope
      - partial-scope
      - memoryversion
      - projection
      - disclosure
      - authorization
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "09-security-governance/partial-scope-projection-addendum.md"
---

# Partial-Scope 投影补充说明

本文是规范 Scope and Revocation Policy 的信息性伴生文件，记录 Owner 为 #1128 选定的 Option B 方向，适用于 partial-Scope MemoryVersion 披露。本文不替代规范策略，也不建立实现、回归测试符合性或对本文版本的 Owner 批准。

## 第 3.6 阶段——部分 Scope 读者的 MemoryVersion 聚合披露契约

MemoryVersion 是规范版本化对象；其聚合引用和摘要属于可披露数据，并非无害的结构元数据。过滤可见 Claim 后，MUST NOT 仍保留隐藏 Scope 的引用，亦不得保留会泄露被排除内容信息的 digest。

本规则适用于 `entity_refs`、`relation_refs`、`source_refs`、`provenance_refs`、等价聚合引用、计数、摘要和 `content_digest`，无论其由直接读取、元数据 API、检索、change feed、Context 构建还是下游投影返回。

| 条件 | 必需处理 | 规范结果 |
|---|---|---|
| 读者获准访问 MemoryVersion 中的每个 Claim 及每个被引用目标 | 按读者当前 I 授权和适用 Scope 验证每个 Claim 与目标 | 可以披露完整规范聚合 |
| 读者仅获准访问部分 Claim | 在构建聚合引用或摘要前计算可见 Claim 集合 | 仅可披露由可见 Claim 派生的引用 |
| Entity、relation、source 或 provenance 引用无法绑定到独立获准的 Claim 和目标 | 不返回该引用、标识符、标签、计数贡献或可解引用句柄 | 抑制该引用；无法证明绑定即 DENY |
| 聚合摘要、计数或 content digest 依赖隐藏 Claim 或隐藏目标 | 不向 partial-Scope 读者返回规范聚合值 | 抑制该值，或重新计算具有独立标识的 Scope 专属投影 |
| 写入期策略禁止跨 Scope 聚合 | 拒绝或分区该写入，使规范 MemoryVersion 不会混合披露范围不兼容的引用 | MUST NOT 创建混合 Scope 的规范聚合 |
| 使用 Claim 绑定过滤 | 为每个聚合引用持久化可验证的源 Claim 与目标关联；序列化前同时过滤二者 | 仅返回获准子集；不得残留隐藏引用 |
| 返回部分投影 | 明确标记为非规范，并将其身份、Scope 和 digest 绑定到该投影；不得将其标记为规范 MemoryVersion 或规范 digest | 披露仅限显式投影；隐藏规范身份/digest |

### 权威成员关系与 Scope 派生引用清单（Owner 对 #1191 Option C（混合式）的决定）

对于规范 MemoryVersion，有序的 `claim_revision_refs` 集合是权威成员关系。`entity_refs`、`relation_refs`、`source_refs` 和 `provenance_refs` 是从该 ClaimRevision 成员集合确定性派生的投影，并非独立的权威来源。如果这些字段物化在清单中，它们 MUST 与从权威 ClaimRevision 集合确定性重新计算的结果完全一致；MUST NOT 被独立编写或独立写入。历史状态具有意义的引用 MUST 指向确切 revision，而不只是稳定 identity。提交时必须核对派生投影及其跨引用不变量；任何不匹配都必须被拒绝，而不是被静默修复。规范 digest 必须根据规范内容及核对后的派生结果重新计算，不得信任调用方提供的 digest。

partial-Scope 投影 MUST 严格依据读者经 I 验证授权后可见的 ClaimRevision 子集派生其完整引用清单。首先确定获准可见的 ClaimRevision 集合；随后从该过滤后的集合确定性地重新计算 `entity_refs`、`relation_refs`、`source_refs` 和 `provenance_refs`，并验证被引用的目标及依赖。实现 MUST NOT 复制规范引用清单、分别过滤独立编写的数组，或保留任何仅由被排除 ClaimRevision 贡献的引用。

完成过滤并重新计算派生投影后，实现 MUST 针对该过滤后的成员关系及其派生投影重新计算一个独立的 Scope 专属 projection digest。规范 MemoryVersion 及其规范 digest 保持不可变，MUST NOT 被修改、复制到该投影、披露给 partial-Scope 读者，或用作 projection digest。投影只披露自身的 identity 和重新计算的 digest；不得披露规范 digest 或隐藏成员关系的信息。

Owner 已选定的方向——Option B，即唯一对应收敛路径 (3)，是本 Work Item 当前采用的方向：暴露明确标记为非规范的 Scope 专属投影，并为该投影使用独立的 projection identity 和重新计算的 projection digest。收敛路径 (1) 和 (2) 均为未选定的替代路径，MUST NOT 作为本 Work Item 的实现依据，也不得被表示为满足本 Work Item 的验收标准。

对于每一次 partial-Scope 读取，实现 MUST 在序列化之前计算获准可见的 Claim 集合，并过滤所有依赖 Claim 的聚合引用和元数据字段，包括 entity_refs、relation_refs、source_refs、provenance_refs、等价引用、计数、摘要和 content_digest。任何源自隐藏 Claim 或隐藏目标的标识符、计数贡献、摘要或 digest 均不得通过该投影泄露。

每个投影 MUST 携带独立且明确的 projection identity，并重新计算 projection digest。投影 identity 和 digest MUST NOT 被表示为规范 MemoryVersion identity 或规范 digest。规范 MemoryVersion 保持不可变；不得向 partial-Scope 读者披露其规范 identity 或完整规范 digest，令其成为该投影的元数据。

请求中的 Scope 集合仅是投影选择器，绝不是授权。它 MUST 来源于经 I 验证的授权结果，并在适用的披露边界重新验证。调用方自行提供的 Scope 集合本身 MUST NOT 授权访问，也不得扩大读者获准访问的 Claim 集合。
