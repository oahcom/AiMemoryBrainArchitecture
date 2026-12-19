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

本清单仅包含发布基线中实际存在的常规文件。`10-storage-consistency/` 下的根文档是持续维护的规范源；`docs/en/` 与 `docs/zh-CN/` 下的语言镜像仅供读者使用，不构成独立权威。

1. [Storage 物理一致性契约](storage-physical-consistency-contract.md)——关于事务边界、物理耐久性、可见性、恢复及权威分离的规范候选契约。其 Candidate / Pending-Reapproval 状态不代表实现符合性已获批准。
2. [五域物理一致性与全局锁顺序](five-domain-physical-consistency-and-lock-order.md)——关于五个存储域、崩溃恢复边界和锁顺序的 Draft 规范架构说明。
3. [统一 Forget、RESTORE_FENCED 与独立防回滚见证契约](unified-forget-restore-fenced-witness-contract.md)——关于 Forget/Restore 协调以及 D/I 独立防回滚证据的 Draft 规范架构目标。
4. [存储行所有权、物理原子性、SC-13 恢复与配置晋升契约](storage-ownership-atomicity-sc13-and-profile-promotion-contract.md)——收口 D/Storage 行所有权、物理原子性边界、SC-13 双锚点恢复/故障转移对齐以及 Phase 1 与 Phase 2+ L4 架构晋升门禁的 Draft 规范性配套契约（`CF-007`、`CF-014`、`#3102`）。
5. [本索引](README.md)——仅用于信息性清单与导航；不批准、取代或修改任何被索引的契约。

物理一致性根文档是其英文和中文镜像的源文件。每份配套规范也在其 front matter 中声明自己的镜像对。镜像文本 MUST 保留根源文件的语义，且 MUST NOT 创建第二个权威来源。

## 保证等级与权威状态

L1–L4 是 Forget 物理保证等级，不是本组文档的审批状态：

| 等级 | 保证定义 | 本基线中的架构状态 |
|---|---|---|
| L1 — Logical Suppression（逻辑抑制） | 通过逻辑读取/发布门禁拒绝访问受影响内容。 | 已在契约中规定；本索引不证明运行时符合性。 |
| L2 — Index Erasure（索引擦除） | 按其契约擦除适用的派生索引表示，或使其不可恢复。 | 本索引不主张存在独立实现证据。 |
| L3 — Storage Artifact Purge（存储制品清除） | 在声明范围内清除受控主存储、持久化提交日志及辅助持久化制品。 | 本索引不主张存在物理清除证据。 |
| L4 — Media-Level Irrecoverability（介质级不可恢复） | 通过经过验证的加密及相关密钥销毁，使介质内容不可恢复。 | 尚未建立。未加密存储制品和文件删除 MUST NOT 声称达到 L4。 |

Phase 1 是一致性契约所述的单节点 Local-first 嵌入式配置。不能仅因存在文档就视为已选择 Phase 2+ 多节点或服务端配置；晋升必须满足一致性契约规定的明确门禁。Owner D 保留逻辑 CanonicalCommitCursor 与 ForgetFence 权威；Owner I 保留授权与 PermissionEpoch 权威；Storage 仅负责持久化落盘、原子性、可见性和证据。

## 历史材料与权威优先级

维护中的根规范以外的历史评审目录（包括 `reviews/storage-consistency/` 及其他归档 `reviews/` 材料）、Issue 描述、PR 讨论、评审记录、归档研究和实现观察仅属于非规范性证据或背景材料。它们 MUST NOT 覆盖当前规范源、创建第二套状态机、转移 Owner 权威或证明实现符合性。历史材料只有经过仓库明确的治理流程和双语源文件更新流程，才可成为规范内容。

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

## Stage-2 折叠与完整伴随契约索引（`#4242` SSOT-1）

- **主规范权威与废弃旧稿清单**：核心根目录规范：`storage-physical-consistency-contract.md`、`five-domain-physical-consistency-and-lock-order.md`、`storage-ownership-atomicity-sc13-and-profile-promotion-contract.md`、`unified-forget-restore-fenced-witness-contract.md`（Canonical 伴随契约：`fts5-physical-erasure-tokenization-and-conformance-contract.md`、`global-admission-barrier-cas-linearizability-and-failover-contract.md`；`phase1-sqlite-intent-lease-short-txn-and-prepared-hidden-contract.md` 依据 Issue `#4245` 为 `Non-Canonical` / `Informative` 对齐垫片，指向 `sqlite-durability-profile-v1-intent-lease-fencing-contract.md`）。废弃旧稿清单：当前无废弃根目录存根（全部 24 份根目录规范均为 Active）。
- **本次补全建索的生效伴随契约（新增 20 份；总计 24/24 全量建索）**：
  - `authoritative-four-axis-watermark-and-version-fence-contract.md`（`Non-Canonical` / `Normative`）
  - `content-addressed-blob-gc-and-schema-migration-contract.md`（`Candidate` / `Normative`）
  - `forget-t2-streaming-and-vector-binary-encoding-contract.md`（`Non-Canonical` / `Normative`）
  - `fts5-physical-erasure-tokenization-and-conformance-contract.md`（`Canonical` / `Normative`）
  - `global-admission-barrier-cas-linearizability-and-failover-contract.md`（`Canonical` / `Normative`）
  - `local-monolith-lifecycle-graceful-drain-and-upgrade-contract.md`（`Candidate` / `Normative`）
  - `offline-anti-rollback-erasure-and-durability-contract.md`（`Non-Canonical` / `Normative`）
  - `phase-1-eventstore-outbox-and-watermark-contract.md`（`Candidate` / `Informative`）
  - `phase-1-forget-projection-and-recovery-contract.md`（`Candidate` / `Informative`）
  - `phase-1-storage-authority-and-boundary-contract.md`（`Candidate` / `Informative`）
  - `phase1-sqlite-intent-lease-short-txn-and-prepared-hidden-contract.md`（`Non-Canonical` / `Informative` 对齐垫片 -> `sqlite-durability-profile-v1-intent-lease-fencing-contract.md`）
  - `physical-consistency-acceptance-fts5-promotion-and-df05-budget-contract.md`（`Candidate` / `Normative`）
  - `schema-versioning-and-fail-closed-migration-contract.md`（`Non-Canonical` / `Normative`）
  - `split-commit-fencing-epoch-and-compensation-recovery-contract.md`（`Candidate` / `Informative`）
  - `sqlite-durability-profile-v1-crash-recovery-and-wal-bound-contract.md`（`Non-Canonical` / `Informative`）
  - `sqlite-durability-profile-v1-intent-lease-fencing-contract.md`（`Non-Canonical` / `Informative`）
  - `storage-connection-local-restore-fence-contract.md`（`Candidate` / `Normative`）
  - `storage-corruption-detection-quarantine-and-shadow-rebuild-contract.md`（`Candidate` / `Normative`）
  - `storage-error-taxonomy-and-retry-budget-contract.md`（`Candidate` / `Normative`）
  - `storage-l1-to-l4-graduation-and-production-realization-contract.md`（`Non-Canonical` / `Normative`）
