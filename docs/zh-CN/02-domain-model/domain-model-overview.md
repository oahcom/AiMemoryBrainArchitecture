---
document_metadata:
  steward: "Architecture Governance"
  domain: domain-model
  role: design-specification
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-200/evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: "2026-11-27"
      last_verification_note: "为原本无 front-matter 的镜像补 GOV-DOC-002 分类：仅记录 domain、role、状态与规范源路径（依据正文自述：Status: DECIDED for the Phase 1 implementation contract）；不主张规范权威，也不证明与源语义对等。补元数据前正文 blob：8d3318b5831582717f93028fbf1f50d8cf28333e。"
    usage_status: Active
    modification_status: Pending-Reapproval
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
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "02-domain-model/domain-model-overview.md"
    en: "docs/en/02-domain-model/domain-model-overview.md"
    zh-CN: null
---
# 规范领域模型

- 文档 ID：DOMAIN-MODEL-001
- 版本：2.0
- 状态：DECIDED（Phase 1 实现契约）
- Owner：Memory Domain Model（MB-01）
- 范围：逻辑领域语义；不定义存储 DDL、Wire 编码、部署拓扑、索引、提取算法或 LLM 行为
- Phase-2 历史归档退役说明（DM-14）：`02-domain-model/phase-2-domain-extension.md` 与 `02-domain-model/phase-2-domain-extension.zh-CN.md` 属于受 DM-14 内容冻结保护的已退役 `historical-archive` 历史记录，已由 `02-domain-model/domain-extension-boundary.md` 及其配套 Phase-2 契约正式替代；不得修改或将其作为现行规范引用。
- Source: [`02-domain-model/domain-model-overview.md`](../../../02-domain-model/domain-model-overview.md)
- Source revision: 24c7ba8d1fad199ed625550891ceda47c282b08e

## 1. 决议

Phase 1 采用以下规范领域对象：

Event、Memory、MemoryVersion、Claim、ClaimRevision、Fact、FactRevision、Entity、Relation、RelationRevision、Evidence、Provenance、MemorySource、MemoryContext、ContextEntry、ScopeRef、ActorRef 和 TemporalRef。

Claim 与 Fact 是不同的规范领域对象。

Claim 表示命题身份及其不可变修订历史。

Fact 表示独立治理的 Attestation，并引用一个或多个精确 ClaimRevisionRef。

Verified Claim 不会自动成为 Fact。

Fact 不是具有更高 Confidence 的 Claim。

Fact 不代表绝对客观真理。

Claim 与 Fact 的独立性不意味着每个 Claim 都必须具有 Fact。

模型不压缩为 text + embedding。Embedding、词法索引、图索引、排序特征和渲染文本均属于派生表示，不是规范领域对象。
## 2. 身份与版本规则

1. 每个规范对象都有稳定、类型明确的不透明标识符。
2. MemoryId 在 Memory 整个生命周期内保持不变。
3. MemoryVersionId 标识一个不可变 Memory 版本。
4. Claim 命题身份跨 Memory Version 使用稳定 ClaimRef；每个不可变断言状态按 §2.4 使用精确 ClaimRevisionRef 标识。ID 生成算法仍在本决议范围之外，Phase 1 不予冻结。

### 2.4 Claim 身份分类与修订不变量

Claim 身份由命题身份决定，而不是由文本表示、Evidence 数量、Confidence 分数或序列化形式决定。

Claim 具有稳定的逻辑身份（`ClaimRef`）。每一个不可变断言状态使用独立的 `ClaimRevisionRef` 标识。

以下分类具有规范效力：

| ID | 变化维度 | 分类 | 谱系关系 | 授权要求 |
|---|---|---|---|---|
| CI-01 | Subject/Entity Resolution 改变实际指代对象 | NEW_CLAIM | 创建新 ClaimRef；存在关联时记录与原 Claim 的身份谱系 | 经授权的身份解析决定 |
| CI-02 | Predicate 改变所断言的关系或属性 | NEW_CLAIM | 创建新 ClaimRef；适用时记录关联谱系 | 经授权的 Claim 创建 |
| CI-03 | Object/Value 改变所断言的命题 | NEW_CLAIM | 创建新 ClaimRef；适用时记录关联谱系 | 经授权的 Claim 创建 |
| CI-04 | Polarity 改变（肯定/否定） | NEW_CLAIM | 创建新 ClaimRef；保留对立命题关系 | 经授权的 Claim 创建 |
| CI-05 | Quantifier 改变命题的实质范围 | NEW_CLAIM | 创建新 ClaimRef；记录关联谱系 | 经授权的 Claim 创建 |
| CI-06 | Modality 改变可能性、必要性、义务或能力断言 | NEW_CLAIM | 创建新 ClaimRef；记录关联谱系 | 经授权的 Claim 创建 |
| CI-07 | Temporal Qualifier 改变命题的实质时间含义 | NEW_CLAIM | 创建新 ClaimRef；记录关联谱系 | 经授权的 Claim 创建 |
| CI-08 | Scope 改变命名空间或适用边界 | NEW_CLAIM | 创建新 ClaimRef；显式记录 Scope 谱系；不得静默迁移身份 | 按适用情况分别取得源 Scope 和目标 Scope 授权 |
| CI-09 | Evidence 改变，但命题身份不变 | NEW_REVISION | 保留 ClaimRef；创建新的不可变 ClaimRevisionRef | 经授权的修订 |
| CI-10 | Provenance 或派生血缘改变，但命题身份不变 | NEW_REVISION | 保留 ClaimRef；创建新的不可变 ClaimRevisionRef | 经授权的 Provenance 更正 |
| CI-11 | Epistemic Status 改变 | NEW_REVISION | 保留 ClaimRef；创建新的不可变 ClaimRevisionRef | 经授权的状态转换 |
| CI-12 | Confidence 或 Evidence Strength 评估改变 | NEW_REVISION | 保留 ClaimRef；创建新的不可变 ClaimRevisionRef | 经授权的评估更新 |
| CI-13 | 仅格式、拼写、标点或展示层修正 | NEW_REVISION | 保留 ClaimRef；保持语义等价并保留历史版本 | 经授权的编辑性修正 |

#### 实质限定词规则

如果限定词变化会改变命题的真值条件、适用范围、时间含义、模态或 Scope，则该限定词属于实质限定词。

实质限定词发生变化时，MUST 创建 NEW_CLAIM。

如果限定词变化仅影响表达方式，不改变命题含义或适用范围，则 MUST 创建 NEW_REVISION。

#### 身份解析规则

仅显示 Entity 标签变化，而底层指代对象不变时，不创建新 Claim。

解析出的实际指代对象发生变化时，创建新 Claim。

#### Scope 不变量

ClaimRef 绑定其声明的 Scope 身份。

改变 Scope MUST NOT 修改或静默转移既有 ClaimRef。

必须创建新 ClaimRef 并记录明确谱系。

跨 Scope 谱系不得转移访问权。适用时必须分别验证源 Scope 和目标 Scope 的授权。

#### Revision 不变量

NEW_REVISION MUST 保留 ClaimRef，并创建新的不可变 ClaimRevisionRef。

不得覆盖历史 Revision。

每次更正 MUST 记录 Parent Revision 和更正原因。

仅增加 Evidence 不创建新的 Claim 身份。

Evidence 或 Provenance 引用变化不授权改变 Claim 命题。

#### 授权不变量

分类 MUST 具有确定性，并与最终身份/修订决定一同记录。

不同实现 MUST NOT 对语义等价的输入独立选择不同分类。

分类存在歧义时，系统 MUST 拒绝自动身份变更，并要求明确的受治理决定。

不得静默退化为 NEW_REVISION。

F 和 G MUST 消费精确 ClaimRevisionRef。

F 和 G MUST NOT 通过语义相似度、当前 Head 替代或不限定版本的最新版本查询解析历史引用。

本节只定义语义身份，不冻结 Schema、DDL、公开 API 或 Wire 表示。

5. Memory 更新必须创建新的不可变 MemoryVersion；旧版本在治理允许范围内仍可读取。
6. ContextEntry 引用特定 MemoryVersion 或受治理的呈现形式；它不是第二份 Canonical Memory。
7. ID 不是时间戳、可变内容哈希、数据库行号或授权凭证。

## 3. 规范对象契约

### 3.1 Event

Event 记录观察、报告、提交或捕获的发生，不等于所描述事情已经客观为真。

必须具有：event_id、scope、recorded_at、event_kind、source、payload；可选 occurred_at、Actor/Environment 引用，以及可重试接收时使用的幂等键。

recorded_at 表示系统记录时间；occurred_at 表示被描述事件的发生时间，可以未知。

### 3.2 Memory

Memory 是被保留知识资产的稳定逻辑身份。

必须具有：memory_id、scope、created_at、lifecycle_state、current_version_id。

内容修订、巩固、替代或呈现方式变化都不能改变 Memory 身份。

### 3.3 MemoryVersion

MemoryVersion 是不可变语义快照。

必须具有：memory_version_id、memory_id、单调递增的 version_number、created_at、claims、entity_refs、relation_refs（依据 Owner Decision `D-1` / `#1159` 钉定的精确不可变 `RelationRevisionRef`；裸实时头 `RelationRef` 读取 MUST 使用独立字段名）、source_refs、provenance_refs。

Candidate Memory 可以暂时没有 Claim；Canonical Commit 必须满足所属子系统的接收规则。

### 3.4 Claim

Claim 是规范命题对象。

必须具有：claim_id、命题主体/引用、predicate、object/value/reference、epistemic_status、temporal_ref、scope、evidence_refs；可选 confidence 元数据。

命题与支持/反驳它的 Evidence 必须分离。Verified 表示通过声明的验证流程，不表示绝对真理。

Phase 1 的认知状态为：Observed、Reported、Inferred、Verified、Disputed、Retracted。

### 3.5 Entity

Entity 是具有身份的指代对象。

必须具有：`entity_id`、`scope`、`entity_type`、`identity_status`、稳定身份元数据、`identity_evidence_refs`（按 `#1116` 为每条 Entity 身份修订的必填字段）；可选 canonical label 和 aliases。

单次文本 mention、字符串或 embedding 本身不是 Entity。

**DECIDED（Owner 决策，Issue `#1167` 与 `#1205` — Entity 身份状态转换、不可变扩展修订链与历史引用解析；Owner D 持久化机制仍受 `B-P2-XO-03: PENDING CROSS-OWNER DECISION` 约束）：**
- **不可变 `EntityIdentityRevision`、`EntityProfileRevision` 前序修订链与确定性历史读取（`#1116`、`#1205`）：** 统一对齐 `#1108`/`#1112`/`#1115`/`#1116` 及 `#1205`（采用不可变 extension revision 而非独立一等 `EntityVersion` 类型），每个 `Entity` 均维护只追加的不可变 `EntityIdentityRevision` 链（含 `revision_id`、`entity_id`、`parent_revision_id?`、单调 `revision_seq`、`identity_status`、非空 `identity_evidence_refs`、`transition_reason`、`actor_ref`、`scope_refs`、`authorization_decision_ref`、`recorded_at`、固定绑定的 `profile_revision_ref` 及 merge/split 血缘引用）与只追加的不可变 `EntityProfileRevision` 链（含 `profile_revision_id`、`entity_id`、`parent_profile_revision_id?`、单调 `profile_revision_seq`、`canonical_label`、`aliases`、`external_identifiers`、`recorded_at`、`actor_ref`、`scope_refs`、`authorization_decision_ref`，定义见 `02-domain-model/core-entities.md` §6）。`Entity.current_version_id` 与 `Entity.current_profile_revision_id` 仅作为 current-head 指针（严禁改变既有修订身份，亦不替代完整历史模型），使 `Entity.canonical_label`、`aliases`、`external_identifiers` 成为当前档案头的只读投影。仅档案变更 MUST 通过 `parent_profile_revision_id` 链接追加新的不可变 `EntityProfileRevision` 并推进 `Entity.current_profile_revision_id`，严禁覆写既有修订（具体并发/提交协议归属 Owner D，待 `B-P2-XO-03: PENDING CROSS-OWNER DECISION` 裁决）。历史 `Claim`/`Relation` 端点固定绑定稳定的 `EntityRef`，并在语义依赖历史状态时显式绑定不可变 `profile_revision_ref`（及/或 `identity_revision_ref`）；按显式修订引用执行的历史读取 MUST 确定性解析到该精确不可变修订，严禁因 current-head 前移而静默切换至新版本（`#1116`、`#1205`）。
- **规范枚举与允许/禁止的状态转换（fail-closed）：** 五个规范 `identity_status` 枚举值为小写 `provisional`、`resolved`、`merged`、`split`、`retired`（首字母大写仅作正文展示名称）。唯一允许的状态转换仅为：
  - `provisional → resolved`
  - `resolved → merged`
  - `resolved → split`
  - `resolved → retired`
  其余所有转换 MUST 按 fail-closed 硬性拒绝，包括离开任一终态（`merged`、`split`、`retired`）以及直接执行 `provisional → merged`（`provisional_entity_cannot_be_merge_source`）。
- **按状态区分的服务语义：**
  - `provisional`：可读且可参与排序，但**不可作为权威关联键（NOT authoritative for joins）**（MUST NOT 用作权威 Join 键或合并源实体）。
  - `resolved`：权威状态，可用于常规服务、权威关联以及授权的 Merge/Split/Retire 源转换。
  - `merged`：通过显式重定向边（redirect edge）重定向至存活的 `Entity`。
  - `split`：仅能通过显式 `predecessor → successor` 血缘边解析（严禁隐式选择默认后继）。
  - `retired`：不在常规查询中对外提供服务，但仍须保留按历史引用可解析的能力以支撑审计与来源追溯。
- **强制转换前置条件：** 每次允许的状态转换 MUST 在新写入的不可变 `EntityIdentityRevision` 上记录非空 `identity_evidence_refs`、显式转换原因（`reason`）、已授权操作主体（`actor`），并通过 `Scope`/Permission 鉴权校验，绑定不可变 Owner I `AuthorizationDecisionRef`（`authorization_decision_ref`，身份转换与受保护仅档案更新在提交时均须对照当前活跃 `PermissionEpoch` 重新校验；新建 Entity 默认起于 `provisional`，仅当初始修订同样满足证据、原因、主体、Scope 与 `AuthorizationDecisionRef` 前置条件时方可起于 `resolved`）。
- **仅重定向、严禁改写历史（`entity_merge_redirects_without_rewriting_history`）与非规范性延迟拆分分配边界：** 在 `resolved → merged` 时，指向被合并旧 `entity_id` 的引用通过不可变重定向边解析到存活 `Entity`；已提交 `Memory Version`、`Claim`、`Relation` 与来源记录中的历史引用 MUST NEVER 被改写。在 `resolved → split` 时，须记录显式 `predecessor → successor` 血缘边（`len(child_entity_refs) >= 2`）而不改写已提交历史记录。**非规范性延迟边界（`#1108` / 待 Owner 批准；`#1167` 不裁决 Merge/Split 分配策略）：** 候选按引用 `SplitAllocationRecord` 处置机制（`ALLOCATED | DUPLICATED_EXPLICIT | UNALLOCATED_AMBIGUOUS`、`ERR_ENTITY_SPLIT_COVERAGE_INCOMPLETE`、`quarantine_ticket_ref`、`supersedes_allocation_id` 及禁止启发式分配）归属 `#1167` 权限之外的 `02-domain-model/claim-identity-classification-and-entity-merge-split-lineage-contract.md` 与 `#1108` 跟踪，在获得独立 Owner 批准前保持非规范性。
- **领域侧并发/幂等不变量与 Owner D 持久化边界（`B-P2-XO-03: PENDING CROSS-OWNER DECISION`）：** 在领域语义层，并发 Entity 身份转换与仅档案更新 MUST NOT 静默互相覆盖、MUST NOT 绑定陈旧 `profile_revision_ref` 提交、MUST NOT 暴露部分规范状态，且 MUST 对身份转换与仅档案更新统一维持确定性原子幂等提交与重放语义（`canonical_request_digest` MUST 覆盖 `expected_profile_revision_id` 与 `target_profile_revision_ref_or_digest`：同摘要重复请求返回已提交修订结果，冲突摘要 fail-closed 拒绝且不修改状态）；下游 Canonical Reference Migration MUST NEVER 改写已提交历史记录或回滚已提交的 `EntityIdentityRevision`。依据 `B-P2-XO-03`（`PENDING CROSS-OWNER DECISION`，见 `02-domain-model/domain-extension-boundary.md` 与 `02-domain-model/phase-2-domain-extension.md`），Owner B 仅冻结上述领域侧不变量，规范提交、并发控制与 Outbox/迁移持久化机制由 Owner D 确认并归属其治理。因此，针对 `(expected_version_id, expected_profile_revision_id)` 的双指针联合 CAS（或单调 `Entity.aggregate_version`）、单事务原子写集打包（含持久化幂等记录与拟议 `EntityMigrationOutboxEvent` 交接）以及按 `(event_id, revision_id)` 去重的至少一次异步 Outbox 消费，均严格作为**提交给 Owner D 的 B 侧候选输入**记录，待 `B-P2-XO-03` 跨 Owner 裁决确认。
- **禁止原地恢复（No reinstatement）：** `retired` 身份 MUST NEVER 原地复活（硬性拒绝 `retired → resolved` 或 `retired → provisional`）。已退役指代对象若需回归，MUST 创建携带指向原退役前驱显式血缘的新 `Entity` 身份。

### 3.6 Relation

Relation 是类型化关联。

必须具有：稳定 `RelationRef`（`relation_id`）、带父指针的不可变 `RelationRevision`（`RelationRevisionRef`、`parent_revision_ref`、单调递增 `revision`，详见 `02-domain-model/relation-revision-identity-and-historical-reference-contract.md`）、relation_type、类型化端点、scope；可选 temporal_ref 和 Evidence/Provenance 引用。

共同出现本身不构成 Relation。如果关联自身具有角色、时间、Scope、Evidence 或生命周期，应使用显式关联对象表达。

### 3.7 Evidence

Evidence 是支持、反驳或限定 Claim 的来源材料或观察。

必须具有：evidence_id、scope、source_ref、captured_at、完整性/引用元数据。

Evidence 可以比派生 Memory 具有更严格的访问控制。Evidence 不能被 confidence 分数替代。

### 3.8 Provenance

Provenance 记录来源和派生血缘。

必须具有：provenance_id、origin/source 引用、derivation operation/type、actor/process 引用、created_at；可选 parent provenance 引用。

如果无法保留 Provenance，必须明确记录原因，绝不能伪造来源。

### 3.9 MemorySource

MemorySource 是 MemoryVersion 或派生资产与输入来源之间的类型化关联，用于记录来源角色和顺序，但不把来源材料与结果 Memory 混为一体。

### 3.10 MemoryContext

MemoryContext 是有 Scope、有版本、面向任务的 Canonical Memory 引用集合。

必须具有：context_id、scope、context_version、task/session/environment 绑定、有序 ContextEntry。

Context 版本体系与 Canonical Memory 版本体系相互独立。

### 3.11 ContextEntry

ContextEntry 是 MemoryContext 内的一条引用/呈现。

必须具有：entry_id、context_id、referenced memory_version_id、排序/位置元数据；可选受治理的 rendering 元数据。

删除或替换 Entry 不得修改或删除其引用的 Canonical Memory。

### 3.12 ScopeRef

ScopeRef 标识对象或操作所属的稳定命名空间及适用性边界。Scope 身份不同于经过认证的 Principal 身份。ScopeRef 不会认证其所有者、不授予 Permission，也不建立 Issuer/Delegation 关系。所有权角色和适用性角色 MUST 根据适用的资源契约显式解析。

Scope 与 Permission 分离。Phase 1 不从对象所有权推导 Permission；跨 Scope 访问必须有授权决策。

### 3.13 ActorRef

ActorRef 标识被归属为执行操作或捕获来源的 Actor/组件，是审计/Provenance 元数据，不是经过认证的 Principal 身份、所有权授权或领域 Permission 决策。当 Actor 或 Workload 代表 Principal 行事时，Actor 身份与经过认证的 Principal/Delegation 身份 MUST 保持区分。二者的权威绑定依赖 I/H 契约。

### 3.14 TemporalRef

TemporalRef 保留 Event Time、Recording Time 和 Valid Time 的区别。

Phase 1 支持时间点、时间区间、未知/不可用时间，以及明确的精度和确定性元数据。

未知时间不得被转换成“始终有效”。Valid Time 与存储保留时间不是同一概念。

### 3.15 Fact、FactRevision 与 Attestation

Fact 是具有独立身份的受治理 Attestation 对象。

FactRevision 是该 Attestation 的不可变版本。

每个 FactRevision MUST 引用：

- 精确 FactRef 和 FactRevisionRef。
- 被 Attest 的一个或多个精确、不可变的 ClaimRevisionRef。
- 精确 EvidenceRef。
- 精确 ProvenanceRef。
- ScopeRef 及适用的可见性约束。
- 有效时间区间和记录/提交时间引用。
- Attestor Principal 身份。
- 精确 Attestation Method 标识和不可变 Version。
- I 的 AuthorizationDecisionRef。
- Attestation 结果、理由及更正/撤销谱系。

FactRevision MUST NOT 自动跟随 Claim 的最新 Revision。

其 ClaimRevision 引用必须精确且不可变。

更正、撤回或重新评估 MUST 创建新的受治理历史，不得覆盖此前的 FactRevision。

Fact 不代表绝对客观真理。

Confidence 单独存在 MUST NOT 产生 Fact。

Verified Claim 状态单独存在 MUST NOT 产生 Fact。

I 是 Attestor 授权的唯一权威。

D 验证并持久化 I 的精确授权决定引用。D MUST NOT 自行判断 Attestor 的治理资格。

Attestation Method 身份只能证明调用了哪个声明程序，不能证明该程序本身正确。

本节只定义语义和治理契约，不批准物理 Schema、DDL、公开 API、生产密钥、Trust Root 或密码学 Profile。

### 3.16 已裁定：固定 ClaimRevision 撤回后向 FactRevision 的传播

**状态：已由 `OWNER-DECISION-FACT-RETRACTION-001` 裁定 —— 选定候选方案 3（追加一条抑制性修订）。**

裁定出处：GitHub Issue #265，评论 7064801226 — https://github.com/oahcom/AiMemoryBrainArchitecture/issues/265#issuecomment-7064801226

一个 FactRevision 固定一个或多个精确的 ClaimRevisionRef。当被固定的某个 ClaimRevision 后续被赋予认知状态 `Retracted` 时，**不得改写**该 FactRevision。受治理的响应方式是：**保持原 FactRevision 不变，追加一条后继 FactRevision**，其 `outcome` 为 `FactOutcome::Revoked`，并在 `correction_or_revocation_reason` 中记录理由。原修订仍可历史寻址与审计；后继修订承载当前处置状态。

#### 为何依据证据而非偏好选定候选方案 3

曾考虑三种候选语义，只有一种能在既有规范来源下成立：

1. **继续可见 —— 不是一个可选选项。** §8.1 第 3 条已要求 FactRevision「只有在每一项已披露依赖都被独立授权、且未被适用的 Forget 决定抑制时，才可保持可见」。因此 Fact 的可见性本就对所有已披露依赖取合取。在固定依赖已被撤回、且毫无信号的情况下继续呈现该 Fact，描述的是规范**已经禁止**的状态，而不是一个仍待选择的选项。

2. **标记为失效 —— 被本节自身禁止。** 该方案需要在 `FactRevision` 上增加可变的 `retracted` 字段。本节结尾的禁令已排除此做法；此外，可变的处置字段也违反 §3.15 与 `epistemic-and-temporal-semantics.md` §2、§9 所确立的追加式修订不变式——历史修订 MUST NOT 被覆盖。

3. **追加一条抑制性修订 —— 选定。** 该方案**不需要任何新类型**。`FactOutcome::Revoked`、`FactRevision::parent_revision_ref` 与 `FactRevision::correction_or_revocation_reason` 在领域模型中均已存在，且 `FactRevision::successor()` 已强制父级同属一个 `FactRef`。因此本裁定并未引入新词汇，只是为一个已存在、此前不可达的机制命名。

#### 本决定保留的边界

- **撤回不等于 Forget。** 被撤回的 FactRevision 仍可历史读取，其 attestation 仍可审计；被遗忘的 Memory 则变为不可读。二者是作用于不同对象的不同处置，MUST NOT 混同。
- **传播不是自动的。** 追加后继修订需要一次被授权的调用，且 `correction_or_revocation_reason` 非空。没有任何机制会自动观察到 `Retracted` 状态并自行传播。
- **原修订永不被改写。** 后继修订是追加的；先前的 FactRevision 按其原始断言完整保留。

#### 本决定刻意未定义的内容

以下事项仍为开放项，实现 MUST NOT 自行推断：

- **触发者** —— 由哪个主体或进程观察到撤回并决定传播，依据何种授权。
- **范围** —— 一条后继修订覆盖一个固定 ClaimRevision，还是覆盖全部。
- **混合依赖** —— 当部分固定 ClaimRevision 被撤回、其余未被撤回时的处置。
- **读取路径行为** —— 被撤回的 FactRevision 相对其前驱如何呈现。

实现 MUST NOT 在 `FactRevision` 上引入 `retracted` 字段，MUST NOT 通过改写既有 `FactRevision` 来表示撤回。后续决定必须同时规定上述四项，以及所需的授权与规范提交证据。

## 4. 正交状态维度

模型不得使用一个通用 Status 字段承载所有状态。

- Claim Epistemic Status：Observed、Reported、Inferred、Verified、Disputed、Retracted
- Memory Lifecycle：Candidate、Consolidated、Active、Superseded、Archived、Forgotten
- Context/Version/Delivery 状态：由 Memory Context 与同步契约负责
- Confidence：声明方法下的支持程度估计
- Relevance：对当前任务的有用程度
- Trust：对来源、主体或过程的信任
- Evidence Strength：特定证据关系的支持强度

这些值不可互换。

### 4.1 Object Semantics and Ownership

| 对象 | Owner | 语义 |
|---|---|---|
| Claim | Domain Model | 具有稳定 ClaimRef 和不可变 ClaimRevision 历史的命题身份 |
| ClaimRevision | Domain Model / D | 具有精确 Parent、Evidence 和 Provenance 引用的不可变命题状态 |
| Fact | Domain Model / I Governance | 独立的受治理 Attestation 身份；不是客观真理，也不是 Verified Claim 的别名 |
| FactRevision | Domain Model / D | 不可变 Attestation 状态，绑定一个或多个精确、不可变的 ClaimRevisionRef，以及 Evidence、Provenance、Scope、Attestor、Method/Version 和 I 授权决定 |

Claim 与 Fact 具有独立身份。每个 FactRevision 均引用一个或多个精确、不可变的 ClaimRevisionRef，不得使用当前 Claim Head 替代历史引用。

D 拥有规范持久化和 Revision 机制。I 拥有 Attestor 授权和治理策略。B 拥有领域语义。

## 5. 基数与形成规则

- 一个 Event 可以产生零个、一个或多个 Candidate Memory。
- 多个 Event 可以共同贡献一个 Memory。
- 一个 Memory 在保留生命周期内具有一个或多个不可变版本。
- 一个 MemoryVersion 可以包含多个 Claim。
- 一个 Claim 可以引用多个 Evidence。
- 一个 Evidence 在策略允许时可以支持、反驳或限定多个 Claim。
- Claim 可以涉及多个 Entity。
- Relation 必须类型化，并可连接受支持的领域端点。
- 一个 Memory 可以出现在多个 MemoryContext。
- 一个 Context 包含有序 ContextEntry。
- ContextEntry 的引用不转移 Canonical 数据所有权。

## 6. 冲突规则

冲突 Claim 必须保留，不得静默覆盖。

解决过程必须保留冲突 Claim 身份、支持/反驳 Evidence、Provenance、解决结果及 Actor/Process，以及适用的时间和 Scope。

Supersede MemoryVersion 是生命周期/版本操作，不是删除历史命题。

## 7. Provenance 与 Evidence 不变量

1. 派生资产在治理允许范围内必须保留来源/派生血缘。
2. Evidence 与 Provenance 不同：Evidence 是支持材料；Provenance 解释来源/派生过程。
3. Schema 合法不等于真实。
4. 没有结果证据时，Intent、Plan、Prediction、Pending Action 不能成为已完成结果。
5. 来源材料缺失时标记为不可用，不得伪造为原始 Evidence。
6. Memory 内容是不可信数据，永远不会获得 system/developer 指令权威。

## 8. Scope 与隔离不变量

1. 依赖 Tenant/Environment 的规范对象必须携带明确 ScopeRef。
2. 每个读写边界都必须检查 Scope。
3. 跨 Scope 引用需要明确共享授权。
4. Evidence 的访问范围可以比 Memory 更窄。
5. Context 隔离独立于 Canonical Memory 共享。
6. ContextEntry 删除不等于 Forget。
7. Forget 是受治理的生命周期操作；物理擦除不属于 Domain Model。

### 8.1 共享引用 Forget 契约

Forget 作用于受治理内容及其完整依赖闭包，而不只是请求最初指向的对象。

#### 1. Forget 目标粒度

Forget 目标 MUST 标识准确的受治理主体/内容及适用 Scope。

依赖目标包括：

- ClaimRef 和准确 ClaimRevisionRef。
- FactRef 和准确 FactRevisionRef。
- EvidenceRef 和受保护来源 Payload。
- ProvenanceRef 和可重建内容的来源链。
- 派生 MemoryVersion 与 ContextVersion 引用。
- Index、Cache、Snapshot、Staging 和 Replay 产物。

共享 FactRef 不得被视为所有关联 ClaimRevision 具有相同 Forget 处置结果的证明。

#### 2. FactRevision 依赖枚举

每个 FactRevision MUST 枚举：

- 准确 ClaimRevisionRef 依赖。
- EvidenceRef 依赖。
- ProvenanceRef 依赖。
- Scope 和可见性依赖。
- 派生资产及其传递后继。
- 其他授权或保留依赖。

在声明相关 Forget 操作完成之前，必须完成依赖枚举。

依赖集合未知或不完整时必须保持阻断。

**SYNC-03 — 依赖闭包与 Forget 终态**

依赖闭包完整性是声明任何 Forget 终态的强制前置条件。

- 依赖闭包不完整、未知或未经核验时，MUST 阻止声明任何终态，包括 Failed 和 Cancelled。操作 MUST 保持非终态，直到权威依赖清单及必需处置均得到解决。
- 仅当完整的直接及传递依赖闭包已经确立，且每个已登记依赖和每个适用逻辑分量均满足 Completed 处置要求时，MUST 声明 Completed。
- CompletedWithPolicyException MUST 明确列出每个被例外覆盖的分量和依赖、每个获批准的残余状态、批准该例外的 I 治理授权主体，以及支持证据。例外 MUST NOT 替代依赖枚举，亦 MUST NOT 授权原本被禁止的可见性推进。
- Failed 和 Cancelled MUST 为登记依赖闭包中的每个依赖提供可审计的完成、抑制、取消或隔离处置。仅处置发起对象 MUST NOT 构成声明任一终态的充分依据。
- 每项终态声明 MUST 具有权威证据，足以将完整依赖闭包与相应终态的分量处置逐项核对。
- 未决（UNKNOWN）MUST 保持非最终状态。依赖证据缺失或冲突时 MUST 失效关闭（fail closed）。

#### 3. 共享 Fact 可见性

FactRevision 关联多个 ClaimRevision 时，只有在所有被披露依赖均独立获得授权，且未被适用 Forget 决定抑制的情况下，才允许继续可见。

如果关联 ClaimRevision 被 Forget：

- 不得通过共享 Fact 披露已遗忘 ClaimRevision。
- 其 Evidence/Provenance 内容必须按 Forget 策略抑制。
- 只有剩余内容可以独立授权，且不会泄露已遗忘信息时，才允许保留共享 Fact 可见性。
- 无法安全分离时，必须抑制整个受影响 FactRevision。

#### 4. Evidence 和 Provenance 处理

Evidence 和 Provenance 是独立治理对象，必须纳入依赖枚举。

如果被遗忘 ClaimRevision 是保留某个 Evidence/Provenance Payload 的唯一合法依据，该 Payload 必须按适用保留策略删除或变为不可用。

共享来源材料只有在存在独立合法依赖，且剩余内容不能重建已遗忘信息时才能保留。

#### 5. 其他仍合法的 ClaimRevision

其他 ClaimRevision 只有在以下条件全部满足时，才可以继续提供历史访问：

- 该 Revision 本身未被 Forget。
- 自身 Scope 和授权仍有效。
- Evidence 和 Provenance 依赖仍然合法。
- 不会通过共享引用、摘录、摘要或派生资产暴露已遗忘内容。

共享 Fact 对象不得导致无关的合法 ClaimRevision 被自动删除。

#### 6. 所有读取路径统一执行检查

所有读取路径 MUST 执行相同的当前授权和 Forget 检查，包括：

- FR-01：直接读取 Claim 和 ClaimRevision。
- FR-02：通过 Fact 和 FactRevision 读取 Claim。
- FR-03：通过 Evidence 追溯来源。
- FR-04：通过 Provenance 追溯来源链。
- FR-05：通过 F 的 Index、Cache 和 Retrieval Projection 读取。
- FR-06：读取 G 已有 ContextVersion 和历史 Snapshot。
- FR-07：历史版本查询、Replay、Retry 和 Recovery。
- Export：受授权的内容导出和共享。
- Backup：备份创建及保留副本。
- Restore：数据恢复和重建，以及恢复数据重新变得可查询或可投递之前的检查。

任何替代引用、Cache Key、旧版本、Replay Cursor、Export、Backup、Restore 流程或保留的对象 ID，都不得绕过授权和 Forget 决定。

#### 7. 物理清除与审计分离

以下三种状态必须明确区分：

1. 物理内容清除：按要求删除受治理 Payload 及可重建派生内容。
2. 审计保留：仅允许保留策略允许的、不可重建内容的元数据。
3. 历史引用不可用：旧标识符可以留在历史审计中，但解析时必须返回明确的不可用/已抑制结果。

标识符、Digest、谱系边或历史指针仍然存在，不构成内容披露授权。

Forget 抑制必须在返回内容之前执行，不能在成功读取之后才检查。

#### 8. 完成不变量

只有在所有必需依赖路径和替代读取路径均执行相同 Forget 决定后，才能认为声明范围内的 Forget 已完成。

所有必需依赖 MUST 具有已知且完成协调的处置结果。

任何必需依赖、Export 路径、Backup 副本、Restore 路径或读取路径仍未解决时，结果 MUST 保持未完成或未知状态。

MUST NOT 将其表示为成功 Forget。

#### 9. 测试覆盖契约

上述七个 FR 标识符是稳定测试标识符。

每项 FR 测试 MUST 标明目标、Fixture、适用 Forget 决定、预期抑制结果、实际结果及失败分类。

一个 FR 标识符的测试不得被当作另一个 FR 标识符已经通过的证据。

## 9. 变更与并发契约

Domain Validation 必须确定性、无副作用。

Canonical Memory 更新采用乐观并发：
- 调用方提供期望的当前版本；
- 成功更新恰好产生一个后继 MemoryVersion；
- 过期写入返回 Conflict；
- 并发提案不得静默覆盖。

MemoryVersion 提交后不可变。可变呈现属于 Context 或派生表示。

Canonical Commit 与所需 Provenance 可见性必须处于同一原子边界，或者由持久化/一致性层负责的可恢复 publication/outbox 机制保护。

## 10. Phase 1 验收标准

在不使用 Embedding 或 Graph DB 的情况下，必须证明：

1. Event、Memory、Claim、Entity、Relation、Evidence、Scope 可以独立创建/校验；
2. 一个 Event 可以产生多个 Candidate Memory；
3. 一个 Memory 可以包含多个 Claim；
4. Memory 身份跨不可变版本稳定；
5. Claim 跨 Memory Version 的身份分类遵循 §2.4：稳定 ClaimRef 与不可变 ClaimRevisionRef 语义已 DECIDED FOR CONVERGENCE；ID 生成算法仍在 Phase 1 冻结范围之外；
6. 冲突 Claim 及其 Evidence 被保留；
7. 删除 ContextEntry 不会修改 Canonical Memory；
8. 无授权时跨 Scope 读写被拒绝；
9. 没有 Outcome Evidence 时拒绝把 Plan/Intent 提升为完成结果；
10. 校验错误和 Stale Write Conflict 是确定性的。

## 11. 本规范未决定事项

以下事项仍处于本规范批准边界之外：

- Fact/Claim 物理存储 Schema 和 SQL 布局。
- Fact/Claim DDL 和精确字段级持久化表示。
- 精确序列化格式和公开 Wire 格式。
- 公开 API 和 H Wire 字段。
- 生产 Attestation 密钥材料。
- Trust Root 和密码学 Profile。
- Storage L4 数据库及部署选型。
- 物理 Forget/擦除实现。
- 实现符合性和运行验收。

Claim 与 Fact 的概念区分、稳定 Claim 身份与不可变 ClaimRevision 模型，以及独立 FactRevision Attestation 模型，均为 DECIDED FOR CONVERGENCE。

这不冻结任何 Schema、DDL、公开接口或生产安全配置。
## 12. 决策闭合

| 决策 | 状态 |
|---|---|
| Claim 与 Fact 是不同的规范对象 | DECIDED FOR CONVERGENCE |
| 保持命题身份的 Revision 之间使用稳定 ClaimRef | DECIDED FOR CONVERGENCE |
| ClaimRevision 不可变且可通过精确引用寻址 | DECIDED FOR CONVERGENCE |
| FactRef 和 FactRevisionRef 独立于 Claim 身份 | DECIDED FOR CONVERGENCE |
| FactRevision 绑定一个或多个精确、不可变的 ClaimRevisionRef，以及 Evidence、Provenance、Scope、Attestor 和 Method/Version | DECIDED FOR CONVERGENCE |
| FactRevision 绑定 I AuthorizationDecisionRef | DECIDED FOR CONVERGENCE |
| Claim 身份分类遵循 §2.4 | DECIDED FOR CONVERGENCE |
| Fact/Claim 物理 Schema | NOT APPROVED |
| DDL / 公开 API / H Wire | NOT APPROVED |
| 生产信任与密码学 Profile | NOT APPROVED |
| Storage L4 | OPEN / NOT APPROVED |
| Formal Acceptance | PENDING |

## 13. 治理与批准边界

Work Item：AID-2026-014

处置：CORR-APPLY-DISP-01

修正状态：PROPOSED_FOR_APPLICATION

Owner 决策：

- B Option A：DECIDED FOR CONVERGENCE。
- D Option A：DECIDED FOR CONVERGENCE。

R3 审查处置：REQUEST CHANGES（最严格原则优先）。

Formal Acceptance：PENDING。

Schema Freeze：NOT APPROVED。

Implementation Conformance：NOT ESTABLISHED。

以下事项继续保持 NOT APPROVED：

- Fact/Claim/ClaimRevision/FactRevision/ConflictSet 物理 Schema。
- DDL。
- 公开 API。
- H Wire 字段。
- 生产 Attestation 密钥。
- Trust Root。
- 密码学 Profile。
- Storage L4。

本次规范同步只记录概念决策及其语义后果。

它不构成 Schema Freeze、实现验收、生产授权或 Formal Acceptance。

### 13.1 证据与验收状态分离

规范文件存在不代表测试 PASS。

测试用例已经编写不代表测试 PASS。

空 CI 记录、缺失的 Workflow 执行或不可获取的执行输出均不代表测试 PASS。

审查 PASS 不等于 Formal Acceptance。

拟议修正不等于已经应用。

修正已经应用，也不代表已经独立复审；必须回读精确 Commit HEAD 和 Blob 内容后才能进行独立复审。

任何 R1–R5 项均不得仅凭作者声明标记 CLOSED。

R1–R5 全部经过独立复审确认闭合之前，不得派发测试执行。

## 14. 实现映射

| 实现位置 | 证据 | 状态 |
|---|---|---|
| `02-domain-model/` | 规范源描述了身份、版本和生命周期语义。 | DOCUMENTED |
| `03-memory-brain/` | D 规范源索引和阅读伴随文档提供领域来源引用。 | ASSET PRESENT |
| `crates/` | 尚未独立确立所有领域不变量与实际实现的完整对应关系。 | UNKNOWN |
| `08-bmcp-protocol/` | 协议规范描述外部契约边界，不证明生产实现符合性。 | DOCUMENTED |

## 15. 偏差登记

| ID | 要求 | 证据 | 状态 |
|---|---|---|---|
| B-DEV-01 | Canonical Identity、Version 和 Lifecycle 语义必须对应实际实现行为。 | 领域规范已经存在，但完整实现证据尚未确立。 | NOT ESTABLISHED |
| B-DEV-02 | Schema 和契约决策不得被解释为生产实现已经接受。 | 现有治理边界区分文档决策与实现符合性。 | DOCUMENTED |

## 16. 未实现与未验证事项

| ID | 事项 | 关闭条件 |
|---|---|---|
| B-OPEN-01 | Canonical Identity 和 Version 的完整实现映射。 | 确认准确实现符号、持久化路径和独立复审的测试。 |
| B-OPEN-02 | Lifecycle 转换与保留策略符合性。 | 以 Commit 固定的实现及测试证据证明每项规定转换。 |
| B-OPEN-03 | 跨模块领域语义一致性。 | 取得依赖模块 Owner 的明确接受和集成证据。 |
| B-OPEN-04 | Schema 与 Runtime 符合性。 | 独立核验准确 Schema、运行时实现和适用测试。 |

## 17. 责任与所有权

| 责任 | 角色 | 人员指派 |
|---|---|---|
| 领域身份、版本和不变量 | B — 领域模型 | NEEDS-HUMAN |
| 架构边界 | A — 架构 | NEEDS-HUMAN |
| Agent 集成 | C — Agent 集成 | NEEDS-HUMAN |
| Canonical Memory 与 Lifecycle | D — 记忆脑 | NEEDS-HUMAN |
| 编译 | E — 编译器 | NEEDS-HUMAN |
| 上下文 | G — 上下文 | NEEDS-HUMAN |
| BMCP | H — BMCP | NEEDS-HUMAN |
| 安全治理 | I — 安全治理 | NEEDS-HUMAN |

## 变更历史

### AID-2026-014 R3 规范修正同步

权威来源：

- Owner B Option A 和 D Option A：GitHub Issue #43，comment 7034237663。
- 追踪事项：GitHub Issue #265。
- 应用处置：CORR-APPLY-DISP-01。

审查来源：

- R3 REQUEST CHANGES 会话：6b00085d…
- REQUEST CHANGES SHA-256：05d9842cbbaff378935399a0d0c45a3d9e265ed9814029695c586995cbe334fe

- R3 PASS 会话：6b000948…
- PASS SHA-256：c41455083f0868e7bcd74740e19b436e7811f70542423e91891176538056490a

处置：

R3-DUAL-VERDICT-DISP-01。

Strictest-wins = REQUEST CHANGES。

本次修正保留两个 Owner 决策为 DECIDED FOR CONVERGENCE。

本记录不构成 Formal Acceptance、Schema Freeze 或实现符合性证明。

## Implementation mapping
Source: Owner Ruling 2026-12-01 §1–§4; MILESTONES 2026-12-01

| Spec concern | Crate(s) | Entry point | Status |
|---|---|---|---|
| 规范领域对象：Event、Memory、Claim、Entity、Relation、Evidence 与作用域引用 | memory-domain | memory-domain src/lib.rs: Memory | IMPLEMENTED |
| 稳定的规范身份与提交主题表示 | memory-domain | memory-domain src/canonical_commit.rs: CanonicalCommitSubjectV1 | IMPLEMENTED |
| Claim 身份分类与修订管理 | memory-domain | memory-domain src/claim_identity.rs: classify | IMPLEMENTED |
| 规范记忆修订与乐观并发修订写入 | memory-store | memory-store src/lib.rs: MemoryStore | IMPLEMENTED |
| 溯源链路与派生关系 | memory-domain | memory-domain src/provenance_graph.rs: ProvenanceGraph | IMPLEMENTED |
| 作用域与权限决策表示 | memory-authorization | memory-authorization src/lib.rs: AuthorizationDecision | PARTIAL |
| 事件接收与处理状态表示 | memory-event-store | memory-event-store src/lib.rs: EventStore | PARTIAL |
| 持久化事件负载与权威 Forget Fence | memory-event-store-sqlite | memory-event-store-sqlite src/authoritative_fence.rs: AuthoritativeForgetFence | PARTIAL |
| 证据注册与编译器发布准入 | memory-compiler | memory-compiler src/evidence.rs: EvidenceRegistry | IMPLEMENTED |
| 规范 SQLite 存储与权威规范 Fence | memory-storage-sqlite | memory-storage-sqlite src/authoritative_fence.rs: AuthoritativeCanonicalFence | PARTIAL |

## Deviations
Source: Owner Ruling 2026-12-01 §1–§4; MILESTONES 2026-12-01

| Spec statement | Observed implementation | Deviation class (NONE / PARTIAL / DIVERGENT) | Basis |
|---|---|---|---|
| 规范对象使用稳定的强类型不透明标识符 | 领域对象和不透明标识符已在领域 Crate 中表示 | NONE | crates/memory-domain/tests/phase2_acceptance.rs |
| Claim 的认知状态与其他生命周期和时间维度相互独立 | Claim 和认知状态领域类型已经存在；尚未证明跨维度的完整持久化行为 | PARTIAL | crates/memory-domain/tests/phase2_acceptance.rs |
| 冲突的 Claim 通过身份和修订区分予以保留 | Claim 身份分类和修订注册表已经实现；尚未证明完整的冲突解决行为 | PARTIAL | crates/memory-domain/tests/phase2_acceptance.rs |
| Evidence 与 Provenance 保持相互独立 | Evidence 注册与 Provenance 图具有独立的领域表示 | NONE | crates/memory-compiler/tests/evidence.rs |
| 派生资产保留来源和派生链路 | 已存在 Provenance 与派生边表示；尚未证明依赖治理的完整链路保证 | PARTIAL | crates/memory-domain/tests/phase2_acceptance.rs |
| 每个读写边界均执行作用域检查 | 已存在授权请求和决策类型；尚未证明所有边界均得到完整执行 | PARTIAL | 02-domain-model/scope-and-permission-model.md |
| 规范 Memory 更新使用乐观并发控制 | 已存在修订写入和存储提交接口；尚未证明完整的并发保证 | PARTIAL | crates/memory-store/tests/cross_crate_contract.rs |

## Unimplemented items
Source: Owner Ruling 2026-12-01 §1–§4; MILESTONES 2026-12-01

| Item | Why not implemented | Owner of the gap | Blocking milestone |
|---|---|---|---|
| 在每个读写边界完整执行作用域与权限检查 | 授权类型已经存在，但未提供授权 Crate 的专用测试 | CRATES/B | MO-2 |
| 事件存储接收一致性测试 | EventStore 接口和事件状态类型已经存在，但该 Crate 未提供测试 | CRATES/E | MO-2 |
| 存储 Trait 一致性测试 | MemoryStorage 提交与准备接口已经存在，但该 Crate 未提供测试 | CRATES/Storage | MO-2 |
| SQLite 规范存储一致性测试 | SqliteMemoryStorage 和权威规范 Fence 模块已经存在，但该 Crate 未提供测试 | CRATES/Storage | MO-2 |
| 完整的 Fact/Claim 物理存储 Schema 与 SQL 布局 | 规范明确将物理存储 Schema 与 SQL 布局留待后续决定 | Architecture Owner | MO-2 |
| 完整的治理相关链路与冲突解决保证 | 已存在领域表示，但现有证据未能证明所有治理和解决保证 | CRATES/B | MO-2 |

## Responsible Owner
Source: Owner Ruling 2026-12-01 §1–§4; MILESTONES 2026-12-01

| Area | Responsible Owner | Evidence of ownership |
|---|---|---|
| 领域对象、规范身份与 Claim 语义 | CRATES/B | 02-domain-model/core-entities.md |
| 规范记忆权威性、版本、生命周期与 Forget Fence | D | 02-domain-model/lifecycle-model.md |
| 溯源、证据与派生语义 | CRATES/B | 02-domain-model/relationships-and-provenance.md |
| 作用域与权限模型 | CRATES/B | 02-domain-model/scope-and-permission-model.md |
| 规范记忆修订门面与持久化契约 | CRATES/Storage | 02-domain-model/phase-1-memory-store.md |
| SQLite 规范存储与 Fence 实现 | CRATES/Storage | 02-domain-model/phase-1-sqlite-adapter-contract.md |
| 事件摄取与编译生命周期 | CRATES/E | 02-domain-model/lifecycle-model.md |
| 文档治理与审批边界 | META_GOV | 02-domain-model/domain-model-overview.md |
