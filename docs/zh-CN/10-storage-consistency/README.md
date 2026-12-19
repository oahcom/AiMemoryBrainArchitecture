---
document_metadata:
  steward: "Architecture Governance"
  domain: consistency-recovery
  role: index
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "仅作为信息性导航索引；不证明后端符合性、崩溃恢复、断电安全、Restore 正确性或生产耐久性。"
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
    canonical_scope: "Storage consistency layer navigation and document inventory"
    canonical_scope_id: "consistency-recovery/storage-consistency-layer-index"
    canonical_scope_keywords:
      - storage-atomicity
      - physical-durability
      - transaction-visibility
      - crash-recovery
      - anti-rollback
      - evidence-contract
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "10-storage-consistency/README.md"
    en: "docs/en/10-storage-consistency/README.md"
    zh-CN: null
---

# Storage Consistency Layer Index

## 目的与权威边界

本文件是 Storage Consistency 层的权威导航索引。

根目录中的英文文本是本双语索引组的源文件。本镜像提供语义等价的读者版本，不建立独立的架构权威。

本索引用于识别现有文档、规定阅读顺序、说明各文档的实际职责以及本层的证据边界。

本索引仅提供信息性导航，不取代、批准或独立修改任何被索引契约的权威状态。

## 范围

Storage Consistency 层描述维护存储操作一致性所需的物理义务，包括：

- 物理事务原子性及事务边界。
- 耐久性、持久化顺序和持久提交回执。
- 可见性、隔离以及防止 Prepared 数据过早暴露。
- 崩溃恢复、Checkpoint、日志重放和部分写入处理。
- Restore 完整性、权威对齐和防回滚义务。
- 用于证明物理存储行为、区分已验证结果与未验证主张的证据契约。

本层区分逻辑 Owner 权威与物理 Storage 职责。Storage 机制不得被视为独立签发的领域权威的替代品。

**明确的不主张事项：** 这些文档及本索引的存在，不证明后端符合性、崩溃恢复正确性、断电安全、Restore 正确性、物理擦除或生产耐久性。此类主张需要针对具体实现提供可复现证据，并经过独立验证。

## 文档清单与阅读顺序

以下清单反映锁定基线中实际核实存在的文件，不包含拟议或计划中的文档。

1. [英文物理一致性契约](../../en/10-storage-consistency/storage-physical-consistency-contract.md)

   持续维护的英文契约，描述事务边界、耐久性、可见性、恢复、权威分离和防回滚义务。

2. [中文物理一致性契约](storage-physical-consistency-contract.md)

   上述英文契约的中文对应版本。

3. [根目录物理一致性契约副本](../../../10-storage-consistency/storage-physical-consistency-contract.md)

   现存的根目录兼容性副本。其正文明确标记为已被取代，并将读者指向持续维护的英文契约。不得将其视为当前维护中的权威契约。

## 索引编制约定

本索引 MUST 仅列出实际存在且属于仓库的常规文件。

拟议、计划、讨论中、预留或其他尚不存在的文档 MUST NOT 被列为现有文档。

每个清单条目 MUST 包含：

- 以相对 Markdown 链接表示的准确仓库相对路径。
- 适用时的语言或源文件关系。
- 一条简洁说明，描述该文件的实际职责。

文档新增、重命名、移动或删除时，根索引及两个语言镜像 MUST 同步更新。

索引条目的存在不构成其所列要求已实现或已验证的证据。

## 证据与符合性边界

被索引的契约描述义务以及评估这些义务所需的证据，但契约本身不提供实现证据。

用于证明物理属性的证据必须标明相关后端配置、事务边界、测试或恢复场景、观测结果以及适用的制品身份。

特别是：

- 逻辑操作成功不能独立证明物理耐久性。
- 进程重启成功不能独立证明断电安全。
- 有效的文档或元数据记录不能证明后端符合性。
- 本地序列或恢复后的投影不能独立证明防回滚正确性。
- 声明存在恢复流程不能证明崩溃恢复具有确定性。

在获得适当的可复现证据之前，未验证属性 MUST 始终明确保持为未验证状态。

## 维护

根目录文件是本双语索引组的英文源文件。

英文和中文镜像 MUST 保持相同的标题结构、文档清单、相对链接目标、范围边界和不主张事项。

`bilingual_counterpart` 声明 MUST 保持完整且一致：

- 根源文件声明 `source: null`，并明确列出两个语言镜像。
- 英文镜像将根文件指定为 source，声明 `en: null`，并列出中文镜像。
- 中文镜像将根文件指定为 source，声明 `zh-CN: null`，并列出英文镜像。

清单或其权威边界发生变化时，必须同步更新全部三个索引文件。
