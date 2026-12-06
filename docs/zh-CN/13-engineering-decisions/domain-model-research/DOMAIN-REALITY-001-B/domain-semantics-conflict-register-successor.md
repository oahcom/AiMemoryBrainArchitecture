<escape>---
document_metadata:
  steward: "B-DOMAIN-MODEL"
  domain: domain-model
  role: decision-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Unchanged
    supersession:
      supersedes:
        - "13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/domain-semantics-conflict-register.md"
      supersession_reason: "Successor register; the archived register stays byte-identical historical evidence."
      effective_date: "2026-12-06"
  authority:
    canonical_status: Candidate
    canonical_conflict_status: Under-Review
    normative_status: Informative
  bilingual_counterpart:
    source: "13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/domain-semantics-conflict-register-successor.md"
    en: "docs/en/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/domain-semantics-conflict-register-successor.md"
    zh-CN: "docs/zh-CN/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/domain-semantics-conflict-register-successor.md"
    mirrors:
      - "docs/en/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/domain-semantics-conflict-register-successor.md"
      - "docs/zh-CN/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/domain-semantics-conflict-register-successor.md"
---</escape>

# 领域语义冲突登记簿——继任版本

- 登记簿：`DOMAIN-REALITY-001-B`
- 基线分支：`docs/pure-arch-m07-domain-reality-001b`
- 基线提交：`27a68094ffd335951c325d8d721563135b0d2c9d`
- 生效日期：`2026-12-06`
- 状态：Draft / Informative / Under-Review
- Steward：B-DOMAIN-MODEL

## 0. 取代声明与档案边界

本继任登记簿是以下文件的继任记录：

1. `13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/domain-semantics-conflict-register.md`
2. `13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/fact-claim-identity-adr.md`

**取代范围：** 本文件继任此前的 B 领域冲突登记簿，作为持续维护的 B 领域冲突清单，并记录历史档案冻结与 M07 收敛目标之间产生的治理冲突。本文件保留固定原始登记簿中实际存在的全部冲突编号及其处置状态，并新增 `B-CONFLICT-019`。本文件不追溯改写原登记簿的冲突清单，也不改变配套 ADR 的决策状态。

**理由：** 固定版本的原始文件属于历史证据；M07 收敛工作需要一份继任登记簿，用于记录历史档案策略与预期收敛工作之间的冲突，同时不改变被冻结记录本身。

**生效日期：** `2026-12-06` 是本继任记录作为文档继任版本的生效日期。这并不证明 Architecture Governance 已批准拟议的收敛工作、修改 DM-14 策略，或授权修改任一冻结档案。

**冻结档案声明：** 本继任文件不修改、不重写、不重新分类，也不改变任何冻结档案的任何字节或状态。原始登记簿与原始 ADR 继续作为不可变历史证据，包括其原始措辞、来源字段、状态值及核验缺口。未来如需改变其治理处理方式，必须取得适当权威的独立裁决；本继任文件本身不构成该授权。

### 基线清单事实

在基线提交 `27a68094ffd335951c325d8d721563135b0d2c9d` 中，冻结冲突登记簿包含 `B-CONFLICT-001` 至 `B-CONFLICT-017`，其自身汇总明确记载 `Total: 17`、`PENDING: 16` 和 `MITIGATED: 1`。

冻结档案中不存在 `B-CONFLICT-018`。因此，本继任登记簿有意保留编号 018 的空缺，并新增已经指定的 `B-CONFLICT-019`；不伪造冻结档案中的 018，也不虚构其原始处置状态。

## 1. 处置定义与保留规则

| Disposition | 含义 |
|---|---|
| `RESOLVED` | 双方已由责任权威通过精确版本证据完成协调。 |
| `PENDING` | 冲突仍未解决，或仍在等待最低限度的决策/证据。 |
| `MITIGATED` | 有界不一致已得到纠正或控制，但尚未建立更广泛的验收或关闭。 |
| `OUT-OF-SCOPE` | 该事项被明确排除在本登记簿的决策范围之外；其原始状态仍予保留。 |

### 保留规则

1. `B-CONFLICT-001` 至 `B-CONFLICT-017` 的编号及其原始 `disposition`，严格按照冻结基线中的记录予以保留。
2. 不得重编号、删除、升格、降级或静默重新分类任何原始冲突。
3. 原始 `original_status`、`severity`、`owners`、`source_a`、`source_b`、`conflict_type`、冲突描述、所需裁决及 Gate 声明，均作为历史来源信息予以保留。
4. 候选方案、建议、委派审查或继任文件本身均不能使冲突得到解决。
5. `UNVERIFIED(<reason>)` 来源字段继续保持未验证。本继任文件不根据标题、提交引用、摘要或近似文档结构推测行号。
6. 新增冲突 `B-CONFLICT-019` 是增量条目，不改变任何既有冲突的处置状态。

### 来源位置规则

只要已从固定原始工件读取精确行范围，`source_a` 和 `source_b` 就必须通过仓库路径及精确行范围标识原始冲突工件。Blob SHA、分支名、Issue 编号、摘要或对其他登记簿的引用，均不能代替原始来源行范围。

如果尚未从相关固定工件读取精确来源行范围，字段必须使用 `UNVERIFIED(<原因>)`。不得推测或编造行号。

## 2. 保留的冲突清单

### B-CONFLICT-001 — Fact / Claim 概念身份

- `original_status`: OPEN
- `severity`: BLOCKING
- `owners`: B, Architecture Governance, A, D, E
- `source_a`: `UNVERIFIED(02-domain-model/domain-model-overview.md 的对应提交正文及精确行范围尚未读取)`
- `source_b`: `UNVERIFIED(02-domain-model/ADR-001-fact-claim-semantics.md、I-04/P-04 和双语指南的对应精确行范围尚未读取)`
- `conflict_type`: NORMATIVE_SEMANTIC_CONTRADICTION
- `disposition`: PENDING

**冲突：**

根领域总览将 Fact 描述为限定 Claim，并将决策标记为 DECIDED。I-04/P-04 将 Fact 与 Claim 区分为独立领域概念。双语指南仍保留 ADR-BLOCKED，并禁止下游 Schema 冻结。

**所需裁决：**

B 必须提供明确的规范 ADR。Architecture Governance 必须明确授权决策人并批准精确方案。D/E 必须审查各自的消费者边界。

**Gate：** B2/B3 及依赖的 Schema 冻结仍被阻断。

### B-CONFLICT-002 — Applied 权威与证据

- `original_status`: OPEN
- `severity`: BLOCKING
- `owners`: C, D, G, H, I, Storage, A
- `source_a`: `UNVERIFIED(G Applied 契约及精确版本原文行号尚未读取)`
- `source_b`: `UNVERIFIED(C Final Request、H ACK 和 I Authorization 原文行号尚未读取)`
- `conflict_type`: AUTHORITY_AND_EVIDENCE_BOUNDARY
- `disposition`: PENDING

**冲突：**

G 拥有 Applied 状态。C 提供精确 Final Submit 证据。H 负责传输和 ACK。I Authorization 与 D Fence 是独立前提。Adapter ACK 本身不能证明 Applied。

历史 Applied 与当前使用资格是两个不同概念。确定性测试替身不能证明生产环境中的授权集成。

**所需裁决：**

必须取得 G 精确谓词验收、C Provider 证据、H Wire/验证验收、I 授权集成、D Fence 语义、Storage 持久化及独立端到端证据。

**Gate：** B3 及受影响的 C/G/H 生产冻结仍被阻断。

### B-CONFLICT-003 — Authorization Commit 与 Storage Publication

- `original_status`: OPEN
- `severity`: BLOCKING
- `owners`: I, D, Storage, C, A
- `source_a`: `UNVERIFIED(I JF-10/COMMIT_WON 契约的原始文件及行号尚未读取)`
- `source_b`: `UNVERIFIED(Storage VisibilityPointer/PublicationReceipt 契约的原始文件及行号尚未读取)`
- `conflict_type`: STATE_AND_TRANSACTION_SEMANTICS
- `disposition`: PENDING

**冲突：**

I COMMIT_WON 表示授权顺序，不代表 Storage 已发布提交记录。Published 必须具有 Storage 所有的可见性及读回证据。

**所需裁决：**

必须取得 I 精确协议验收、明确的数据库引擎/版本、same-XID Recovery、持久 COC 日志、故障注入及独立读回。

**Gate：** B3/B4 和系统冻结仍被阻断。

### B-CONFLICT-004 — Canonical Suppression 与 Global Forget

- `original_status`: OPEN
- `severity`: BLOCKING
- `owners`: D, I, Storage, backup operators, F, G, H
- `source_a`: `UNVERIFIED(D CanonicalSuppressionComplete 原始契约及行号尚未读取)`
- `source_b`: `UNVERIFIED(I Global Forget、Storage 物理擦除及备份恢复契约原始行号尚未读取)`
- `conflict_type`: LIFECYCLE_AND_ERASURE_AUTHORITY
- `disposition`: PENDING

**冲突：**

Canonical Suppression 不等于 Global Forget 完成。I 拥有全局目标清单及例外策略；Storage 和备份操作方拥有物理擦除及恢复证据。

**所需裁决：**

必须取得封闭目标清单、治理批准、目标级擦除证明及备份/恢复证据。

**Gate：** 涉及 Global Forget 声明的 B3/B4 仍被阻断。

### B-CONFLICT-005 — 类型化身份与 Scope 层级

- `original_status`: OPEN
- `severity`: HIGH
- `owners`: B, I, A, G
- `source_a`: `UNVERIFIED(B typed identity and formal type confirmation source lines have not been retrieved)`
- `source_b`: `UNVERIFIED(I scope hierarchy, trust and registry authority source lines have not been retrieved)`
- `conflict_type`: TYPE_AND_AUTHORITY_BOUNDARY
- `disposition`: PENDING

**冲突：**

PrincipalRef、ActorRef、ScopeRef 和 EnvironmentRef 是不同的名义类型。B 的语义映射及精确消费者验收，并不意味着 Tenant/Workspace/Project/Agent/Session/Environment 层级已经完整，也不意味着 I36 治理审批已经完成。

**所需裁决：**

I/A 必须确定精确分类、Issuer 权威、Scope 映射及 Registry 所有权。

**Gate：** 受影响的跨 Scope 契约仍被阻断。

### B-CONFLICT-006 — 跨 MemoryVersion 的 Claim 身份

- `original_status`: OPEN
- `severity`: HIGH
- `owners`: B, D, E, A
- `source_a`: `UNVERIFIED(02-domain-model/core-entities.md 中 claim_id 和 ClaimSnapshot 定义的精确行号尚未读取)`
- `source_b`: `UNVERIFIED(B 当前 Owner 详细 ADR、D Canonical Store 和 Memory Versioning 原始行号尚未读取)`
- `conflict_type`: ENTITY_IDENTITY_AND_VERSION_SEMANTICS
- `disposition`: PENDING

**冲突：**

旧 Core Schema 声明稳定的 claim_id，并在 MemoryVersion 中嵌入 ClaimSnapshot，但身份连续性规则尚未解决。

当前 B Owner Option A 提出稳定 ClaimRef 和不可变 ClaimRevisionRef。D 也单独提出稳定 Claim ID 加不可变 ClaimRevision 作为自己的候选方案。D 的候选方案不构成对 B 独立 Fact/Claim Option A 的批准。

**所需裁决：**

B/Architecture Governance 必须裁决 Fact/Claim 边界。D 必须验收规范身份分配、Revision 持久化和 Commit 语义。E/F/G 必须验收各自的精确 Revision 消费边界。

**Gate：** B2/B4 及依赖的身份 Schema 冻结仍被阻断。

### B-CONFLICT-007 — 领域时间与事务时间

- `original_status`: OPEN
- `severity`: HIGH
- `owners`: B, D, Storage, E
- `source_a`: `UNVERIFIED(B temporal semantics original clauses and exact lines not retrieved)`
- `source_b`: `UNVERIFIED(D commit cursor and Storage transaction-time authority original clauses and exact lines not retrieved)`
- `conflict_type`: TEMPORAL_SEMANTIC_BOUNDARY
- `disposition`: PENDING

**冲突：**

Occurred、Observed、Recorded 和 Valid Time 是不同的时间维度。D 规范 Commit Cursor 与 Storage Transaction Time 属于操作时间轴。Record Time 与 Transaction Time 的权威，包括模糊时间表达，尚未完全绑定。

**所需裁决：**

B 定义领域时间含义；D 定义规范 Cursor；Storage 定义 Commit Time 权威；E 定义来源时间捕获。

**Gate：** 依赖的时间查询/Schema 冻结仍被阻断。

### B-CONFLICT-008 — Session 与 Conversation 身份

- `original_status`: OPEN
- `severity`: HIGH
- `owners`: B, C, G, H, I
- `source_a`: `UNVERIFIED(B typed identity original clauses and exact lines not retrieved)`
- `source_b`: `UNVERIFIED(C/G/H Session and Conversation consumer contracts and exact lines not retrieved)`
- `conflict_type`: ENTITY_IDENTITY_AND_REFERENCE_MAPPING
- `disposition`: PENDING

**冲突：**

RuntimeSessionRef、Session ScopeRef、Conversation、Agent 身份及 Adapter/Runtime Instance 是不同概念。它们之间的精确规范关系及消费者映射尚未得到完整验收。

**所需裁决：**

C/G/H 必须固定各自的精确消费者契约；B 维护名义类型边界；I 确认 Principal 绑定。

**Gate：** 受影响的 Session/Conversation 契约仍被阻断。

### B-CONFLICT-009 — Provenance 谱系与保留

- `original_status`: OPEN
- `severity`: MEDIUM
- `owners`: B, E, D, I, Storage
- `source_a`: `UNVERIFIED(B relationships/provenance original source lines not retrieved)`
- `source_b`: `UNVERIFIED(E derivation, D Forget, I retention and Storage persistence original lines not retrieved)`
- `conflict_type`: PROVENANCE_AND_RETENTION_SEMANTICS
- `disposition`: PENDING

**冲突：**

Provenance 图循环、Derivation Edge 身份、谱系压缩以及 Forget 后元数据保留仍未解决。

**所需裁决：**

定义无环派生约束、允许的例外、非递归谱系证明及保留规则。

**Gate：** 依赖的谱系和 Forget 实现仍延期。

### B-CONFLICT-010 — MemorySource 实体与关联

- `original_status`: CANDIDATE
- `severity`: MEDIUM
- `owners`: B, D, E
- `source_a`: `UNVERIFIED(B core entities and relationships exact source lines not retrieved)`
- `source_b`: `UNVERIFIED(D canonical source authority and E ingestion contracts exact source lines not retrieved)`
- `conflict_type`: ENTITY_CLASSIFICATION
- `disposition`: PENDING

**冲突：**

MemorySource 被表示为具有独立标识的来源关联。但尚未证明每一种来源类型都需要具有独立生命周期的规范 Source 实体。

**现有候选方案：**

默认使用类型化关联/值对象。只有证明存在独立生命周期、引用或访问需求时，才将 Source 提升为实体。

**所需裁决：**

B/D/E 必须提供精确使用场景及所有权证据。

### B-CONFLICT-011 — ContextVersion、Working Set 与编译器输入

- `original_status`: OPEN
- `severity`: MEDIUM
- `owners`: B, G, F, E
- `source_a`: `UNVERIFIED(B shared vocabulary and relationship clauses exact lines not retrieved)`
- `source_b`: `UNVERIFIED(G Context, F Working Set and E compiler input exact lines not retrieved)`
- `conflict_type`: VERSION_AND_SNAPSHOT_SEMANTICS
- `disposition`: PENDING

**冲突：**

ContextVersion、F Working Set 和 E Frozen Compiler Input Bundle 是不同对象。ContextEntry 身份、ChangeSet 与 Context Snapshot 的精确关系仍需要 G 的规范 Pin 和消费者映射。

**所需裁决：**

G 必须定义精确 Context 语义；F/E 必须验收固定引用。禁止标量版本别名。

### B-CONFLICT-012 — Runtime 实现与一致性验收权威

- `original_status`: OPEN
- `severity`: MEDIUM
- `owners`: Project Governance, A, B, C, D, E, F, G, H, I, Storage
- `source_a`: `UNVERIFIED(Responsibility matrix exact original lines not retrieved)`
- `source_b`: `UNVERIFIED(Implementation repository and Engineering Owner governance record exact lines not retrieved)`
- `conflict_type`: GOVERNANCE_AND_IMPLEMENTATION_AUTHORITY
- `disposition`: PENDING

**冲突：**

架构仓库尚未建立共同的可执行实现/一致性验收权威。A 要求指定实现仓库及负责的 Engineering Owner。

**所需裁决：**

Project Governance 必须指定实现仓库及测试权威。

**Gate：** 缺少所需证据时，禁止声称 Validation、Implementation 或 Production Ready。

### B-CONFLICT-013 — 认证入口与 Replay

- `original_status`: OPEN
- `severity`: BLOCKING
- `owners`: C, H, I, Storage, A
- `source_a`: `UNVERIFIED(C origin-signer/P0 exact source file and line ranges not retrieved)`
- `source_b`: `UNVERIFIED(H wire verification, I trust registration and Storage durable ingress/replay exact source lines not retrieved)`
- `conflict_type`: SECURITY_AUTHORITY_AND_DURABILITY_BOUNDARY
- `disposition`: PENDING

**冲突：**

C 拥有 Origin Signer/P0 语义。H 拥有 Wire 提取和验证。I 拥有 Trust Profile、Issuer/Key 生命周期及授权。Storage 拥有持久化认证入口及 Replay。

已记录的 H 1.2.14 Outer-auth Gate 属于 Reference Orchestration，并不能证明生产 Ingress 完整。C Signer Profile 和 I Trust 注册尚未确立为已批准的生产契约。H 可执行验证及 Storage Durable Replay 仍是独立证据要求。

**所需裁决：**

必须取得精确 C P0/Signature Profile、I 注册 Trust/Key Policy、H 可执行验证/Channel Binding/Replay、Storage 持久接收/恢复、独立测试及 A 新审查。

**Gate：** A/B 受影响的发布门禁仍被阻断。

### B-CONFLICT-014 — 物理 Serialization Anchor

- `original_status`: OPEN
- `severity`: HIGH
- `owners`: B, Storage, D, I, COC, E, F, A
- `source_a`: `UNVERIFIED(B nominal-type review exact original source lines not retrieved)`
- `source_b`: `UNVERIFIED(Storage topology ADR/manifest and D/I/C/COC counter contracts exact original lines not retrieved)`
- `conflict_type`: PHYSICAL_IMPLEMENTATION_AND_IDENTITY_BOUNDARY
- `disposition`: PENDING

**冲突：**

每个 Authority 的物理 Serialization Anchor 必须与 BrainAuthorityRef、D Fence/Gate/Barrier Generation、I PermissionEpoch、C Sequence、COC Position 和 XID 保持区分。

B 对类型边界的批准，不代表 Storage 物理实现已经验收或 L4 已完成。E/F 的有条件接受不能替代 Storage 验收。

**所需裁决：**

Anchor 保持为 IMPLEMENTATION_DETAIL。物理冻结前必须取得精确 Storage ADR 验收、same-GID Recovery、HA/Restore 和 L4 证据。

### B-CONFLICT-015 — Applied 谓词与 Adapter ACK

- `original_status`: OPEN — clarification required
- `severity`: HIGH
- `owners`: A, G, C, H
- `source_a`: `UNVERIFIED(A architecture invariant I-10 exact original line not retrieved)`
- `source_b`: `UNVERIFIED(G Applied predicate, C Final Request evidence and H ACK boundary exact original lines not retrieved)`
- `conflict_type`: NORMATIVE_PREDICATE_AND_EVIDENCE_SUFFICIENCY
- `disposition`: PENDING

**冲突：**

I-10 将 Context Delivery 描述为在明确 Adapter ACK 后进入 Applied。G 要求完整的逐请求谓词及精确 Final Request/Provider 证据。H ACK 本身不能证明 Applied。

如果将 ACK 解释为必要但不充分条件，双方措辞可以协调。但这一解释尚未通过正式批准的澄清确立。

**所需裁决：**

A 必须通过自己的授权变更明确澄清 I-10。G 仍是完整 Applied 谓词的权威。

**边界：** 本登记簿不授权编辑 A 的不变量。

### B-CONFLICT-016 — 双语语义对等

- `original_status`: OPEN — B5 BLOCKED
- `severity`: HIGH
- `owners`: A, B
- `source_a`: `UNVERIFIED(A GOV-DOC-001 and I-23/I-24 exact original lines not retrieved)`
- `source_b`: `UNVERIFIED(Current B research package complete English/Chinese paired source lines not independently compared)`
- `conflict_type`: GOVERNANCE_AND_BILINGUAL_PARITY
- `disposition`: PENDING

**冲突：**

同一变更集的双语要求是语义对等，而不仅是双语标题或部分翻译。现有登记簿指出，英文单语或语义不等价的规范表格及章节构成 B5 阻塞。

**所需裁决：**

完成所有受影响文件的语义对等和稳定标识符对齐；取得 A 的精确版本验证。

### B-CONFLICT-017 — Storage Manifest 一致性

- `original_status`: CLOSED — manifest consistency level only
- `severity`: Original BLOCKING
- `owners`: Storage, D, A
- `source_a`: `UNVERIFIED(Storage/D Option A topology ADR Blob bb544ba2f346bdc130d524bd5c7310d86f367988; original path and line range not retrieved)`
- `source_b`: `UNVERIFIED(Storage v3.3.1 manifest Blob f6e61691ecdcfcbf1fb423cc45242868676ca925; original path and line range not retrieved)`
- `conflict_type`: MANIFEST_STATUS_AND_VERSION_PIN_INCONSISTENCY
- `disposition`: MITIGATED

**原始冲突：**

Storage v3.3.1 Manifest 将 Option A 描述为 Conditional L1 Candidate，而 Storage/D Option A Topology ADR 将其标记为规范 v1 逻辑架构，同时 L4 物理引擎/部署仍为 OPEN。

**已记录的整改：**

- 修正后的继任版本：Storage v3.3.2 Manifest，Blob `5c614375e10698e4931d83deb57d20321445e068`。
- 已记录的 A 审查：Phase 3.12.2，Blob `eb3c946065aff4fbc6d76f384402fb9f75fa32dc`。
- 已记录的结论：ACCEPT AS A CONSISTENT EXACT-VERSION CANDIDATE MANIFEST WITH ENUMERATED RELEASE BLOCKERS。

**关闭边界：**

已记录的关闭仅适用于 Manifest 一致性措辞及缺乏支持的 A-01–A-05 引用。

它不代表：

1. 独立人类 Owner 批准。
2. 全局架构验收。
3. Storage 联合验收。
4. L4 物理实现完成。
5. 生产授权。
6. 未包含在固定 Manifest 中的后续继任工件已获接受。

**处置依据：** MITIGATED 保留原有有限范围的关闭状态，同时防止将其误报为完整架构验收。

## 3. 新增治理冲突

### B-CONFLICT-019 — DM-14 历史档案冻结与 M07 收敛目标冲突

- `original_status`: OPEN
- `severity`: BLOCKING
- `owners`: B, Architecture Governance, A, D, E, F, G, I, Storage, H
- `source_a`: `UNVERIFIED(scripts/check_document_management.py: HISTORICAL_ARCHIVE_INCLUDE contains 13-engineering-decisions/domain-model-research/**; DM-14 historical_archive_change_errors() enforces the historical-archive content freeze and rejects modified, deleted, renamed, and type-changed existing archive records; exact source line ranges are not recorded in this register)`
- `source_b`: `UNVERIFIED(13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/domain-semantics-conflict-register.md and 13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/fact-claim-identity-adr.md are the two frozen target files; exact source line ranges are not recorded in this register)`
- `conflict_type`: governance-freeze-vs-convergence-target
- `disposition`: PENDING

**冲突：**

`scripts/check_document_management.py` 中的 `HISTORICAL_ARCHIVE_INCLUDE` 谓词包含 `13-engineering-decisions/domain-model-research/**`。DM-14 历史档案内容冻结检查允许新增历史记录进入档案，但拒绝修改现有记录，包括修改、删除、重命名和文件类型变更。该检查在增量变更中执行；如果所需 Git 历史/diff 无法验证，则必须失败关闭。

M07 收敛目标要求通过继任文档澄清和整合两个现有历史记录所表达的领域语义：

1. `13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/domain-semantics-conflict-register.md`
2. `13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/fact-claim-identity-adr.md`

因此，如果将收敛解释为编辑、删除、重命名或改变任一冻结目标文件的类型，收敛目标就会与档案完整性规则产生竞争要求。继任文件可以记录拟议的替代范围，但继任文件的存在本身不能覆盖 DM-14，也不能授予修改档案的权限。

**裁决所需的最小事实：**

1. **治理权威与取代范围：** Architecture Governance 必须作出明确决策，指出两个冻结记录中哪些部分（如有）将由继任文件取代、哪些内容仍作为权威历史证据保留，以及该决策的精确生效日期。
2. **B Owner 批准：** B Owner 必须明确批准继任语义模型及其范围，并提供精确工件版本和 Blob SHA。
3. **Architecture Governance 批准：** 必须记录具名的授权决策人、批准记录、批准时间戳、选定方案及列明的例外。不得将推断批准、角色模拟、沉默或候选建议视为批准。
4. **D 验收：** 对身份分配、不可变 Revision 持久化、Commit 语义及相关 MemoryVersion 引用边界进行精确版本验收。
5. **E 验收：** 对编译器中立性、提取 Provenance，以及 Evidence/Provenance 与精确 Revision 的绑定进行精确版本验收。
6. **F 验收：** 对 Retrieval、Deduplication 和 ConflictSet 消费语义进行精确版本验收。
7. **G 验收：** 对 Context 引用行为，以及 Context 消费的精确身份/Revision 引用进行精确版本验收。
8. **I 验收：** 对 Trust、Issuer、Authorization 和 Attestation 权威边界进行精确版本验收。
9. **Storage 验收：** 对继任模型影响的持久化、不可变性、事务及恢复语义进行精确版本验收。
10. **H Wire 结论：** H 必须明确审查拟议语义变更是否影响 Wire 契约；如有影响，必须记录受影响的精确 Wire 版本及验收。如无影响，必须明确记录并固定无 Wire 影响结论。
11. **A Pin 与门禁登记：** A 必须在权威契约登记簿中记录精确验收的源文件和镜像版本、Blob SHA、批准证据、适用契约 Pin 及最终门禁状态。

**临时边界：**

在上述事实被记录且适当权威完成裁决之前，两个冻结原件必须继续作为字节完全不变的历史证据。本继任登记簿不授权修改这些文件，不声明 M07 语义模型已经批准，也不暗示 D/E/F/G/I/Storage/H 或 A 已接受任何未固定版本的继任契约。

**Gate：** M07 收敛必须通过增量新增继任工件进行，同时保持历史档案冻结。任何修改两个冻结目标文件的提案，都必须先取得明确的治理裁决，并对适用的冻结规则作出授权变更；不能从继任关系本身推导出例外。

## 4. 冲突清单汇总

冻结基线包含 17 条记录。本继任登记簿保留其编号和处置状态，并且只新增 `B-CONFLICT-019`。编号 `B-CONFLICT-018` 在冻结档案中不存在，因此该编号空缺是有意保留的，不通过伪造条目填补。

| ID | Original status | Severity | Disposition |
|---|---|---|---|
| B-CONFLICT-001 | OPEN | BLOCKING | PENDING |
| B-CONFLICT-002 | OPEN | BLOCKING | PENDING |
| B-CONFLICT-003 | OPEN | BLOCKING | PENDING |
| B-CONFLICT-004 | OPEN | BLOCKING | PENDING |
| B-CONFLICT-005 | OPEN | HIGH | PENDING |
| B-CONFLICT-006 | OPEN | HIGH | PENDING |
| B-CONFLICT-007 | OPEN | HIGH | PENDING |
| B-CONFLICT-008 | OPEN | HIGH | PENDING |
| B-CONFLICT-009 | OPEN | MEDIUM | PENDING |
| B-CONFLICT-010 | CANDIDATE | MEDIUM | PENDING |
| B-CONFLICT-011 | OPEN | MEDIUM | PENDING |
| B-CONFLICT-012 | OPEN | MEDIUM | PENDING |
| B-CONFLICT-013 | OPEN | BLOCKING | PENDING |
| B-CONFLICT-014 | OPEN | HIGH | PENDING |
| B-CONFLICT-015 | OPEN — clarification required | HIGH | PENDING |
| B-CONFLICT-016 | OPEN — B5 BLOCKED | HIGH | PENDING |
| B-CONFLICT-017 | CLOSED — manifest consistency level | Original BLOCKING | MITIGATED |
| B-CONFLICT-019 | OPEN | BLOCKING | PENDING |

### 处置数量

- `RESOLVED`：0
- `PENDING`：17
- `MITIGATED`：1
- `OUT-OF-SCOPE`：0
- **总计：18**

17 条 PENDING 由原始 16 条 PENDING 加新增的 `B-CONFLICT-019` 组成。唯一的 MITIGATED 条目是原始 `B-CONFLICT-017`；其有限范围的 Manifest 一致性处置保持不变。

## 5. 冲突解决流程

1. 使用 Repository、Branch/Ref、Path 和 Blob SHA 固定双方冲突工件。
2. 读取双方完整原文并记录精确行范围。
3. 识别实质语义或治理冲突，而非仅指出措辞差异。
4. 明确双方条款各自唯一的责任权威。
5. 记录受影响的契约、Schema 和架构 Gate。
6. 保留安全的临时行为，通常为 Fail Closed 或 Deferred。
7. 取得 Owner 明确编写的决定，以及精确版本和例外。
8. 只更新 B 所有的综合文件，不修改其他 Owner 的规范工件。
9. 重新执行双语对等和不变量验证。
10. 保留被替代证据并明确记录 Supersession。
11. 对历史档案冲突，必须单独确认拟议工作是增量新增，还是需要正式批准变更冻结规则。继任关系本身不是例外。

## 6. Gate 状态

本登记簿不声称所有阻塞冲突都已关闭。

- `B-CONFLICT-017` 仍仅在 Manifest 一致性层面得到缓解。
- `B-CONFLICT-001` 和 `B-CONFLICT-006` 仍未解决。
- 配套 Fact/Claim ADR 仍为 OPEN。
- 在取得上述治理、Owner 验收、下游精确版本验收、H Wire 结论及 A Registry Pin 证据之前，`B-CONFLICT-019` 仍为 PENDING。
- B2/B3 仍为 NOT PASSED。
- B4 仍为 NOT READY。
- B5 仍因双语对等要求而 BLOCKED。
- B6 仍须独立审查。

本登记簿记录有来源支持的状态及明确的核验缺口，不构成独立人类 Owner 验收、Architecture Governance 批准、生产授权或架构冻结。
