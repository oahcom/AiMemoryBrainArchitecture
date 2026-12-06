- Mirror of: 13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/domain-semantics-conflict-register.md
- Mirror language: zh-CN
- Mirror baseline commit: 27a68094ffd335951c325d8d721563135b0d2c9d

# 领域语义冲突登记册

- Register: DOMAIN-REALITY-001-B
- Baseline commit: `40afc35eb83761aa0f64dac893198bb064542a49`
- Companion: `cross-owner-canonical-semantics-matrix.md`
- ADR companion: `fact-claim-identity-adr.md`
- Scope: B 记录的跨 Owner 语义冲突。
- Rule: 保留现有冲突标识符和原始状态。
- Rule: 不得仅因为存在候选方案、建议或委派审查，就认为冲突已经解决。

## 1. 状态与处置定义

### 原始状态

| 原始状态 | 含义 |
|---|---|
| OPEN | 冲突仍未解决 |
| CANDIDATE | 存在提案，但尚未接受 |
| CLOSED — manifest consistency level | 仅明确标识的 Manifest 不一致已关闭 |

### 必需处置

| 处置 | 含义 |
|---|---|
| RESOLVED | 双方已由负责权威依据精确版本证据完成协调 |
| PENDING | 冲突仍然开放，或正在等待最低限度的必需决策/证据 |
| MITIGATED | 有界不一致已得到纠正或控制，但尚未确立更广泛的接受或关闭 |
| OUT-OF-SCOPE | 该事项被明确排除在本登记册的决策范围之外；其原始状态仍予保留 |

### 来源位置规则

`source_a` 和 `source_b` 必须通过仓库路径及精确行范围标识原始冲突工件。

Blob SHA、分支名、Issue 编号、摘要或其他登记簿引用均不能代替原始来源行号。

未从对应 Pin 的原始工件中读取精确行范围时，字段必须使用：

`UNVERIFIED(<reason>)`

不得根据引用、标题编号或近似文档结构推测行号。

`source_a` 和 `source_b` 必须通过仓库路径及精确行范围标识原始冲突工件。

Blob SHA、分支名、Issue 编号、摘要或其他登记簿引用均不能代替原始来源行号。

未从对应 Pin 的原始工件中读取精确行范围时，必须使用 `UNVERIFIED(<原因>)`，不得推测行号。

## 2. 未解决冲突

### B-CONFLICT-001 — Fact / Claim 概念身份

- `original_status`: OPEN
- `severity`: BLOCKING
- `owners`: B, Architecture Governance, A, D, E
- `source_a`: `UNVERIFIED(02-domain-model/domain-model-overview.md 的对应提交正文及精确行范围尚未读取)`
- `source_b`: `UNVERIFIED(02-domain-model/ADR-001-fact-claim-semantics.md、I-04/P-04 和双语指南的对应精确行范围尚未读取)`
- `conflict_type`: NORMATIVE_SEMANTIC_CONTRADICTION
- `disposition`: PENDING

**冲突：**

根领域总览将 Fact 描述为限定 Claim 并标记 DECIDED；I-04/P-04 要求区分 Fact 与 Claim；双语指南仍保留 ADR-BLOCKED，并禁止下游 Schema 冻结。

**所需裁决：**

B 必须提供明确的规范 ADR；Architecture Governance 必须明确授权决策人并批准精确方案；D/E 必须审查消费者边界。

**Gate:** B2/B3 及依赖它们的 Schema 冻结仍被阻塞。

### B-CONFLICT-002 — Applied 权威与证据

- `original_status`: OPEN
- `severity`: BLOCKING
- `owners`: C, D, G, H, I, Storage, A
- `source_a`: `UNVERIFIED(G Applied 契约及精确版本原文行号尚未读取)`
- `source_b`: `UNVERIFIED(C Final Request、H ACK 和 I Authorization 原文行号尚未读取)`
- `conflict_type`: AUTHORITY_AND_EVIDENCE_BOUNDARY
- `disposition`: PENDING

**冲突：**

G 拥有 Applied 状态；C 提供精确 Final Submit 证据；H 负责传输和 ACK；I 授权及 D Fence 是独立前提。Adapter ACK 本身不能证明 Applied。

历史 Applied 与当前使用资格必须区分。确定性测试替身不能证明生产授权集成。

**所需裁决：**

必须取得 G 谓词验收、C Provider 证据、H Wire/验证验收、I 授权集成、D Fence 语义、Storage 持久化和独立端到端证据。

**Gate:** B3 及受影响的 C/G/H 生产冻结仍被阻塞。

### B-CONFLICT-003 — 授权提交与 Storage 发布

- `original_status`: OPEN
- `severity`: BLOCKING
- `owners`: I, D, Storage, C, A
- `source_a`: `UNVERIFIED(I JF-10/COMMIT_WON 契约的原始文件及行号尚未读取)`
- `source_b`: `UNVERIFIED(Storage VisibilityPointer/PublicationReceipt 契约的原始文件及行号尚未读取)`
- `conflict_type`: STATE_AND_TRANSACTION_SEMANTICS
- `disposition`: PENDING

**冲突：**

I COMMIT_WON 表示授权顺序，不代表 Storage 已发布提交记录。Published 必须具有 Storage 所有的可见性和读回证据。

**所需裁决：**

必须取得 I 精确协议验收、明确数据库引擎/版本、same-XID Recovery、持久 COC 日志、故障注入及独立读回证据。

**Gate:** B3/B4 和系统冻结仍被阻塞。

### B-CONFLICT-004 — 规范抑制与全局 Forget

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

**Gate:** 对 Global Forget 的声明仍受 B3/B4 阻塞。

### B-CONFLICT-005 — 类型化身份与 Scope 层级

- `original_status`: OPEN
- `severity`: HIGH
- `owners`: B, I, A, G
- `source_a`: `UNVERIFIED(B typed identity and formal type confirmation source lines have not been retrieved)`
- `source_b`: `UNVERIFIED(I scope hierarchy, trust and registry authority source lines have not been retrieved)`
- `conflict_type`: TYPE_AND_AUTHORITY_BOUNDARY
- `disposition`: PENDING

**冲突：**

PrincipalRef、ActorRef、ScopeRef 和 EnvironmentRef 是不同名义类型。B 的语义映射及精确消费者验收并不意味着 Tenant/Workspace/Project/Agent/Session/Environment 层级已经完整，也不意味着 I36 治理审批已经完成。

**所需裁决：**

I/A 必须确定精确分类、Issuer 权威、Scope 映射及 Registry 所有权。

**Gate:** 受影响的跨 Scope 契约仍被阻塞。

### B-CONFLICT-006 — 跨 MemoryVersion 的 Claim 身份

- `original_status`: OPEN
- `severity`: HIGH
- `owners`: B, D, E, A
- `source_a`: `UNVERIFIED(02-domain-model/core-entities.md 中 claim_id 和 ClaimSnapshot 定义的精确行号尚未读取)`
- `source_b`: `UNVERIFIED(B 当前 Owner 详细 ADR、D Canonical Store 和 Memory Versioning 原始行号尚未读取)`
- `conflict_type`: ENTITY_IDENTITY_AND_VERSION_SEMANTICS
- `disposition`: PENDING

**冲突：**

旧 Core Schema 声明稳定 claim_id，并在 MemoryVersion 内嵌 ClaimSnapshot，但身份连续性规则尚未确定。

B Owner 当前 Option A 提出稳定 ClaimRef 和不可变 ClaimRevisionRef。D 也单独提出稳定 Claim ID 加不可变 ClaimRevision 候选。D 的候选不构成对 B 独立 Fact/Claim Option A 的批准。

**所需裁决：**

B/Architecture Governance 必须裁决 Fact/Claim 边界。D 必须验收规范身份分配、Revision 持久化和提交语义。E/F/G 必须验收各自的精确 Revision 消费边界。

**Gate:** B2/B4 及依赖它们的身份 Schema 冻结仍被阻塞。

### B-CONFLICT-007 — 领域时间与事务时间

- `original_status`: OPEN
- `severity`: HIGH
- `owners`: B, D, Storage, E
- `source_a`: `UNVERIFIED(B temporal semantics original clauses and exact lines not retrieved)`
- `source_b`: `UNVERIFIED(D commit cursor and Storage transaction-time authority original clauses and exact lines not retrieved)`
- `conflict_type`: TEMPORAL_SEMANTIC_BOUNDARY
- `disposition`: PENDING

**冲突：**

Occurred、Observed、Recorded 和 Valid Time 是不同时间维度。D 规范 Commit Cursor 和 Storage Transaction Time 属于操作时间轴。Record Time 与 Transaction Time 的权威及模糊时间表达尚未完全绑定。

**所需裁决：**

B 定义领域时间语义；D 定义规范 Cursor；Storage 定义 Commit Time 权威；E 定义来源时间捕获。

**Gate:** 依赖时间语义的查询/Schema 冻结仍被阻塞。

### B-CONFLICT-008 — Session 与 Conversation 身份

- `original_status`: OPEN
- `severity`: HIGH
- `owners`: B, C, G, H, I
- `source_a`: `UNVERIFIED(B typed identity original clauses and exact lines not retrieved)`
- `source_b`: `UNVERIFIED(C/G/H Session and Conversation consumer contracts and exact lines not retrieved)`
- `conflict_type`: ENTITY_IDENTITY_AND_REFERENCE_MAPPING
- `disposition`: PENDING

**冲突：**

RuntimeSessionRef、Session ScopeRef、Conversation、Agent 身份及 Adapter/Runtime Instance 是不同概念，其规范关系及消费者映射尚未完整验收。

**所需裁决：**

C/G/H 必须固定精确消费者契约；B 保持名义类型边界；I 确认 Principal 绑定。

**Gate:** 受影响的 Session/Conversation 契约仍被阻塞。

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

**Gate:** 依赖的谱系和 Forget 实现仍予延期。

### B-CONFLICT-010 — MemorySource 实体与关联

- `original_status`: CANDIDATE
- `severity`: MEDIUM
- `owners`: B, D, E
- `source_a`: `UNVERIFIED(B core entities and relationships exact source lines not retrieved)`
- `source_b`: `UNVERIFIED(D canonical source authority and E ingestion contracts exact source lines not retrieved)`
- `conflict_type`: ENTITY_CLASSIFICATION
- `disposition`: PENDING

**冲突：**

MemorySource 被表示为具有独立标识的来源关联，但尚未证明所有来源类型都需要具有独立生命周期的规范 Source 实体。

**现有候选：**

默认使用类型化关联/值对象。只有证明存在独立生命周期、引用或访问需求时才提升为实体。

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

ContextVersion、F Working Set 和 E Frozen Compiler Input Bundle 是不同对象。ContextEntry 身份、ChangeSet 与 Context Snapshot 的精确关系仍需 G 的规范 Pin 和消费者映射。

**所需裁决：**

G 必须定义精确 Context 语义；F/E 必须验收固定引用。禁止标量版本别名。

### B-CONFLICT-012 — Runtime 实现与一致性权威

- `original_status`: OPEN
- `severity`: MEDIUM
- `owners`: Project Governance, A, B, C, D, E, F, G, H, I, Storage
- `source_a`: `UNVERIFIED(Responsibility matrix exact original lines not retrieved)`
- `source_b`: `UNVERIFIED(Implementation repository and Engineering Owner governance record exact lines not retrieved)`
- `conflict_type`: GOVERNANCE_AND_IMPLEMENTATION_AUTHORITY
- `disposition`: PENDING

**冲突：**

架构仓库尚未建立共同的可执行实现/一致性权威。A 要求明确指定实现仓库及负责的 Engineering Owner。

**所需裁决：**

Project Governance 必须指定实现仓库及测试权威。

**Gate:** 没有必需证据时，禁止声称 Validation、Implementation 或 Production Ready。

### B-CONFLICT-013 — 认证入口与 Replay

- `original_status`: OPEN
- `severity`: BLOCKING
- `owners`: C, H, I, Storage, A
- `source_a`: `UNVERIFIED(C origin-signer/P0 exact source file and line ranges not retrieved)`
- `source_b`: `UNVERIFIED(H wire verification, I trust registration and Storage durable ingress/replay exact source lines not retrieved)`
- `conflict_type`: SECURITY_AUTHORITY_AND_DURABILITY_BOUNDARY
- `disposition`: PENDING

**冲突：**

C 拥有 Origin Signer/P0 语义；H 拥有 Wire 提取和验证；I 拥有 Trust Profile、Issuer/Key 生命周期及授权；Storage 拥有持久化认证入口及 Replay。

已记录的 H 1.2.14 Outer-auth Gate 属于 Reference Orchestration，并不能证明生产 Ingress 完整。C Signer Profile 和 I Trust 注册尚未证明为已批准生产契约。H 可执行验证及 Storage Durable Replay 仍是独立证据要求。

**所需裁决：**

必须取得精确 C P0/Signature Profile、I 注册 Trust/Key Policy、H 可执行验证/Channel Binding/Replay、Storage 持久接收/恢复、独立测试及 A 新审查。

**Gate:** A/B 受影响的发布门禁仍被阻塞。

### B-CONFLICT-014 — 物理 Serialization Anchor

- `original_status`: OPEN
- `severity`: HIGH
- `owners`: B, Storage, D, I, COC, E, F, A
- `source_a`: `UNVERIFIED(B nominal-type review exact original source lines not retrieved)`
- `source_b`: `UNVERIFIED(Storage topology ADR/manifest and D/I/C/COC counter contracts exact original lines not retrieved)`
- `conflict_type`: PHYSICAL_IMPLEMENTATION_AND_IDENTITY_BOUNDARY
- `disposition`: PENDING

**冲突：**

Per-authority 物理 Serialization Anchor 必须与 BrainAuthorityRef、D Fence/Gate/Barrier Generation、I PermissionEpoch、C Sequence、COC Position 和 XID 保持区分。

B 的类型边界批准不代表 Storage 物理实现已经验收或 L4 已完成。E/F 有条件接受不能替代 Storage 验收。

**所需裁决：**

Anchor 保持 IMPLEMENTATION_DETAIL。物理冻结前必须取得精确 Storage ADR 验收、same-GID Recovery、HA/Restore 和 L4 证据。

### B-CONFLICT-015 — Applied 谓词与 Adapter ACK

- `original_status`: OPEN — clarification required
- `severity`: HIGH
- `owners`: A, G, C, H
- `source_a`: `UNVERIFIED(A architecture invariant I-10 exact original line not retrieved)`
- `source_b`: `UNVERIFIED(G Applied predicate, C Final Request evidence and H ACK boundary exact original lines not retrieved)`
- `conflict_type`: NORMATIVE_PREDICATE_AND_EVIDENCE_SUFFICIENCY
- `disposition`: PENDING

**冲突：**

I-10 将 Context Delivery 描述为在 Adapter ACK 后 Applied。G 要求完整逐请求谓词及精确 Final Request/Provider 证据。H ACK 本身不能证明 Applied。

若将 ACK 解释为必要但不充分条件，双方语义可以协调，但这一解释尚未通过正式批准的澄清建立。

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

同一变更集双语要求的是语义对等，而不是只有双语标题或部分翻译。现有登记簿指出，英文单语或语义不等价的规范表格及章节构成 B5 阻塞。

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

Storage v3.3.1 Manifest 将 Option A 描述为 Conditional L1 Candidate，而 Storage/D Option A Topology ADR 将其标记为规范 v1 逻辑架构，同时 L4 物理引擎/部署仍 OPEN。

**已记录整改：**

- 更正后的后继版本：Storage v3.3.2 manifest，Blob `5c614375e10698e4931d83deb57d20321445e068`。
- 已记录的 A 审查：Phase 3.12.2，Blob `eb3c946065aff4fbc6d76f384402fb9f75fa32dc`。
- 已记录的审查结论：接受为一致的精确版本候选 Manifest，并明确列出发布阻塞项。

**关闭边界：**

该关闭仅适用于 Manifest 一致性措辞和缺乏支持的 A-01–A-05 引用。

它不代表：

1. 独立人类 Owner 批准。
2. 全局架构验收。
3. Storage 联合验收。
4. L4 物理实现完成。
5. 生产授权。
6. 未包含在固定 Manifest 中的后续工件已获接受。

该关闭仅适用于 Manifest 一致性措辞和缺乏支持的 A-01–A-05 引用。

它不代表独立人类 Owner 批准、全局架构验收、Storage 联合验收、L4 物理实现完成、生产授权，或未包含在固定 Manifest 中的后续工件已获接受。

**处置依据：** MITIGATED 保留原有有限范围的关闭状态，同时防止将其误报为完整架构验收。

**处置依据：** MITIGATED 保留原有有限范围的关闭状态，同时防止将其误报为完整架构验收。

## 3. 冲突清单汇总

| ID | 原始状态 | 严重性 | 处置 |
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

处置数量：

- RESOLVED：0
- PENDING：16
- MITIGATED：1
- OUT-OF-SCOPE：0
- 合计：17

本轮没有新增 B-CONFLICT-018，因为没有在本次限定范围内独立核实出新的冲突。

## 4. 冲突解决流程

1. 使用 Repository、Branch/Ref、Path 和 Blob SHA 固定双方冲突工件。
2. 读取双方完整原文并记录精确行范围。
3. 识别实质语义冲突，而非仅指出措辞差异。
4. 明确双方条款各自唯一的责任权威。
5. 记录受影响契约、Schema 和架构 Gate。
6. 保留安全临时行为，通常为 Fail Closed 或 Deferred。
7. 取得 Owner 明确编写的决定及精确版本和例外。
8. 只更新 B 所有的综合文件，不修改其他 Owner 的规范工件。
9. 重新执行双语对等及不变量验证。
10. 保留被替代证据并明确记录 Supersession。

## 5. 门禁状态

本登记簿不声称所有阻塞冲突已经关闭。

B-CONFLICT-017 仍仅在 Manifest 一致性层面得到缓解。

B-CONFLICT-001 和 B-CONFLICT-006 仍未解决。Fact/Claim ADR 仍为 OPEN。B2/B3 仍 NOT PASSED；B4 仍 NOT READY；B5 仍因双语对等要求而 BLOCKED；B6 仍须独立审查。

本登记簿记录有来源支持的状态及明确的核验缺口，不构成独立人类 Owner 验收、Architecture Governance 批准、生产授权或架构冻结。
