---
document_metadata:
  domain: domain-model
  role: design-specification
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "81b128d2f6ebe4d4e5f7368aaf9120e9e13f725df5879bc77f51138f912b0d03"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-200/evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: "2026-11-27"
      last_verification_note: "为原本无 front-matter 的镜像补 GOV-DOC-002 分类：仅记录 domain、role、状态与规范源路径（依据正文自述：Status: DECIDED semantics unless marked otherwise）；不主张规范权威，也不证明与源语义对等。补元数据前正文 blob：c9af1f47abd1072427b59b759edcbe6581ec5c3a。本文件为 02-domain-model/core-entities.md 的译文镜像；#1988 曾仅落在镜像的 Phase 3.6 / 3.8 约束节已回填至该规范源。"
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
    source: "02-domain-model/core-entities.md"
    en: "docs/en/02-domain-model/core-entities.md"
    zh-CN: null
---
# 核心领域实体

- 文档 ID：DOMAIN-ENTITIES-001
- 版本：1.0
- 源规范：[规范性原文](../../../02-domain-model/core-entities.md)
- 源版本： 97846eb1e2b14d127d5017c34b9624f129a7b0a3
- 对应英文：[Core Domain Entities](../../en/02-domain-model/core-entities.md)
- 状态：除非另有明确标记，否则语义为 DECIDED
- Owner：Memory Domain Model（MB-01）

**目的：** 定义逻辑 Schema 和字段约束，不定义数据库 DDL 或 Wire Format。

## 1. Schema 约定

ID 是不透明且不承载业务语义的标识符。**CANDIDATE：** UUIDv7 或其他可排序的不透明标识符；算法不具规范约束力。时间戳使用 UTC 时间点；在相关时保留来源精度/时区。区间默认采用左闭右开形式 [start, end)。Required 表示有效持久化对象必须提供。Unknown 必须显式表达，不得编造。Canonical Version 不可变。枚举演进必须满足 Schema/Version 兼容要求。

## 2. Event（事件）

Event 是被捕获的发生、观察、报告或状态转换。

| 字段 | 类型/是否可空 | 含义与约束 |
|---|---|---|
| event_id | OpaqueId，必填 | 稳定唯一身份 |
| event_kind | String/enum，必填 | 带版本的事件词汇 |
| source_type | Enum，必填 | user、agent、environment_adapter、external_system、document、system |
| source_id | OpaqueId/String，必填 | 来源身份；不是认证凭据 |
| payload_ref | ContentRef，必填 | 保留的 Payload 或声明的外部来源 |
| event_time | TimeValue，可空 | 事件发生时间；未知时为 null |
| recorded_at | Instant，必填 | 可靠接收时间，不可变 |
| scope_refs | ScopeRef[]，必填 | 已解析的 Scope |
| environment_scope_id | OpaqueId，可空 | 依赖环境时必填 |
| idempotency_key | String，条件必填 | 来源/操作范围内可重试接收的唯一性标识 |
| classification | Enum，必填 | observed、reported、planned、predicted、attempted、outcome、administrative、unknown |
| schema_version | String，必填 | Envelope 版本 |
| retention_class | String，必填 | Governance 策略选择器 |
| integrity_digest | String，可空 | Payload 完整性引用 |

Accepted 不代表已验证真实性。Planned/Predicted 不是 Outcome。同一个 Idempotency Key 对应不同 Payload Digest 时属于 Conflict。

## 3. Memory（记忆资产）

| 字段 | 类型/是否可空 | 含义与约束 |
|---|---|---|
| memory_id | OpaqueId，必填 | 跨版本稳定，永不复用 |
| memory_kind | String/enum，必填 | preference、episodic、procedural-description、semantic、environment-state 等 |
| label | String，可空 | 展示标签，不是身份 |
| scope_refs | ScopeRef[]，必填 | 所有权/适用范围边界 |
| primary_environment_scope_id | OpaqueId，可空 | 相关时明确的环境锚点 |
| current_version_id | OpaqueId，首次提交后必填 | 当前不可变版本 |
| lifecycle_state | Enum，必填 | Candidate、Rejected、Consolidated、Active、Superseded、Archived、Forgotten |
| created_at / updated_at | Instant，必填 | Canonical 创建时间/当前指针更新时间 |
| retention_class | String，必填 | 保留策略 |
| sensitivity | Enum，必填 | public-within-scope、internal、sensitive、restricted |
| supersedes_memory_id | OpaqueId，可空 | 明确的前驱记忆 |
| forget_operation_id | OpaqueId，可空 | Governance 工作流引用 |

一个 Memory 可以包含多个 Claim。若 Claim 集合为空，必须声明这是非命题型 Memory。Lifecycle 不代表真实性状态。

## 4. Memory Version（记忆版本）

| 字段 | 类型/是否可空 | 含义与约束 |
|---|---|---|
| memory_version_id | OpaqueId，必填 | 不可变版本身份 |
| memory_id | OpaqueId，必填 | 所属 Memory |
| version_number | PositiveInteger，必填 | 在单个 Memory 内单调递增，永不复用 |
| parent_version_id | OpaqueId，可空 | 仅初始版本允许为空 |
| created_at | Instant，必填 | 提交时间 |
| author_kind / author_ref | Enum + ActorRef，必填 | compiler、lifecycle_manager、authorized_user、governance、migration |
| change_reason | Enum/string，必填 | extraction、consolidation、correction、verification、retraction、migration |
| claims | ClaimSnapshot[]，必填 | 不可变命题集合 |
| entity_refs / relation_refs | OpaqueId[] / RelationRevisionRef[]，必填 | 明确的类型化 Entity 引用（`entity_refs`）；`relation_refs` 依据 Owner Decision D-1（#1159）钉定精确不可变 `RelationRevisionRef`，严禁与裸实时头 `RelationRef` 重载（实时头读取须使用 `current_relation_ref` / `live_relation_ref` 等独立字段；无法确定性还原的 D-1 之前旧版 `OpaqueId` 须显式保持 `UNKNOWN`，严禁静默绑定实时头） |
| provenance_refs | OpaqueId[]，必填 | 来源血缘或明确的不可用原因 |
| content_digest | String，必填 | Canonical 语义内容摘要 |
| schema_version | String，必填 | Domain Schema 版本 |

禁止原地编辑。当前指针推进和版本提交必须原子完成。竞争写入必须携带期望的 Parent/Current Version。

## 5. Claim

Claim 是规范命题身份。

Claim 使用稳定 ClaimRef，并具有不可变 ClaimRevision 记录。

ClaimRevision 标识一个准确的断言状态，并保留 Parent、命题、Epistemic Status、Valid Time、Evidence 引用、Provenance 引用和 Scope。

Claim 身份分类遵循 DOMAIN-MODEL-001 §2.4。

## 5A. Fact 与 FactRevision

Fact 是独立的受治理 Attestation 对象。

FactRevision 不可变，并权威引用一个或多个精确、不可变的 ClaimRevisionRef 和 EvidenceLinkRef，以及相关 Provenance、Scope、Attestor、Method/Version 和 I AuthorizationDecisionRef 值。EvidenceRef 只能通过 EvidenceLink 到达；FactRevision 不拥有直接 EvidenceRef 字段。任何直接 EvidenceRef 字段均仅为 migration-only 非权威遗留数据。

Fact 不是 Verified Claim 的别名，也不是客观真理标志。

**Owner 裁决 D-2（`#1160`）——严禁将 Fact 作为 Evidence 引用：** `Fact` 或 `FactRevision` 是 Brain 派生的受治理结论，MUST NOT 被任何 `Claim`、`Relation` 或其他 `FactRevision` 作为 `Evidence` 引用（以 fail-closed 硬拒绝以防止自证循环；红例 `fact_revision_citing_fact_as_evidence_rejected`）。当同一外部证明制品既被捕获为 `Evidence`（`evidence_kind=attestation`）又被表示为 `Fact` 时，两者保持独立记录，并通过 `EvidenceLinkRef` 共享按完整三元组 `CanonicalSourceIdentity = ("external-attestation:" + canonical_issuer_id, canonical_artifact_digest, normalization_profile_version)`（由输入 `(issuer, artifact_digest)` 依下文 §8「CanonicalSourceIdentity 建立契约」在声明的 `normalization_profile_version` 下规范化得出；跨 `normalization_profile_version` 严禁隐式合并，仅当该跨 Owner 准入注册表接口下存在显式、不可变且可审计的跨版本映射声明时方可跨版本去重）去重的唯一规范 `EvidenceRef`（参见 `02-domain-model/epistemic-and-temporal-semantics.md` §4.3）。

本逻辑实体定义不批准 DDL 或物理 Schema。
## 6. Entity（实体）

| 字段 | 类型/是否可空 | 含义与约束 |
|---|---|---|
| entity_id | OpaqueId，必填 | 稳定且永不复用 |
| entity_type | String/enum，必填 | person、organization、project、agent、device、place、artifact、environment、concept |
| canonical_label | String，必填 | 首选展示名称（`current_profile_revision_id` 所指不可变 `EntityProfileRevision` 的只读当前投影） |
| aliases | AliasRecord[]，必填 | 带时间和 Scope 限定的别名（`current_profile_revision_id` 所指不可变 `EntityProfileRevision` 的只读当前投影） |
| identity_status | Enum，必填 | 规范小写枚举 `provisional`、`resolved`、`merged`、`split`、`retired`（`current_version_id` 所指 `EntityIdentityRevision` 的当前投影） |
| scope_refs | ScopeRef[]，必填 | 命名空间 |
| external_identifiers | ExternalId[]，必填 | 带命名空间的标识符；唯一性受 Scope 限定（`current_profile_revision_id` 所指不可变 `EntityProfileRevision` 的只读当前投影） |
| created_at | Instant，必填 | 创建时间 |
| current_version_id | OpaqueId，必填 | 指向当前活跃不可变 `EntityIdentityRevision`（`revision_id`）的 current-head 指针；仅表示当前选定修订，不覆写既有修订且不替代完整历史模型（`#1205`） |
| current_profile_revision_id | OpaqueId，必填 | 指向当前活跃不可变 `EntityProfileRevision`（`profile_revision_id`）的 current-head 指针；仅表示当前选定档案修订，推进时不覆写历史修订（`#1205`；拟议实体级联合 CAS 机制待 Owner D 在 `B-P2-XO-03: PENDING CROSS-OWNER DECISION` 下确认） |
| merged_into_entity_id | OpaqueId，可空 | `identity_status == merged` 时必填（由当前 `EntityIdentityRevision` 投影） |
| identity_evidence_refs | OpaqueId[]，必填 | 归属于每条不可变 `EntityIdentityRevision` 的非空身份解析证据或暂定原因（`#1116`；此处为当前修订投影） |

**不可变 `EntityIdentityRevision` 与 `EntityProfileRevision` 扩展修订链（`#1116`、`#1167`、`#1205`；Owner 决策 `DECIDED`）及非规范性延迟拆分分配边界（`#1108`）：** 依据 `#1205` Owner 裁定，Entity 历史采用不可变 extension revision 表示，暂不引入独立的一等 `EntityVersion` 类型。每次身份状态变更均追加一条不可变 `EntityIdentityRevision`，归属字段 `(revision_id, entity_id, parent_revision_id?, revision_seq, identity_status, identity_evidence_refs, transition_reason, actor_ref, scope_refs, authorization_decision_ref, recorded_at, profile_revision_ref, merged_into_entity_id?, split_successor_refs?)`——具备稳定且不可变的 `revision_id`、明确的所属 `entity_id`、指向前序身份修订的 `parent_revision_id`（仅首个修订可空）以及按实体严格单调递增的 `revision_seq`——并推进 current-head 指针 `Entity.current_version_id` 且不覆写既有修订。`Entity` 上的描述性档案属性（`canonical_label`、`aliases`、`external_identifiers`）均为 current-head 指针 `Entity.current_profile_revision_id` 所指活跃不可变 `EntityProfileRevision`（归属字段 `(profile_revision_id, entity_id, parent_profile_revision_id?, profile_revision_seq, canonical_label, aliases, external_identifiers, recorded_at, actor_ref, scope_refs, authorization_decision_ref)`，具备稳定不可变的 `profile_revision_id`、明确所属 `entity_id`、指向前序档案修订的 `parent_profile_revision_id`（仅首个档案修订可空）以及按实体严格单调递增的 `profile_revision_seq`）的只读投影。仅档案变更（`identity_status` 不变）MUST 追加新的不可变 `EntityProfileRevision`，严禁修改或覆写既有 `EntityIdentityRevision` 或 `EntityProfileRevision`，同时每条 `EntityIdentityRevision.profile_revision_ref` 固定绑定该身份修订生效时的档案快照，并将 identity evidence 与 merge/split lineage 关联至对应修订。**Current-head 与确定性历史读取契约（`#1205`）：** `Entity.current_version_id` 与 `Entity.current_profile_revision_id` 仅表示当前选定修订指针，MUST NOT 被当作完整历史模型或改变既有修订身份；历史 `Claim`/`Relation` 端点固定绑定稳定的 `EntityRef`（标识“谁”），在断言语义依赖历史档案或身份状态时显式固定绑定不可变 `profile_revision_ref`（及/或 `identity_revision_ref`），按显式修订引用执行的历史读取 MUST 确定性解析到该精确不可变修订，且 MUST NOT 因 current-head 前移而静默切换至新版本。**领域侧并发不变量与 Owner D 持久化边界（`B-P2-XO-03: PENDING CROSS-OWNER DECISION`）：** 在领域语义层，并发身份转换与仅档案更新 MUST NOT 静默互相覆盖、MUST NOT 绑定陈旧 `profile_revision_ref` 提交、MUST 绑定不可变 Owner I `AuthorizationDecisionRef`（`authorization_decision_ref`，身份转换与受保护仅档案更新在提交时均须对照当前活跃 `PermissionEpoch` 重新校验）、MUST NOT 暴露部分规范写入，且 MUST 维持确定性幂等重放语义（同摘要重放返回已提交结果，冲突摘要 fail-closed）。依据 `B-P2-XO-03`（`PENDING CROSS-OWNER DECISION`，见 `02-domain-model/domain-extension-boundary.md` 与 `02-domain-model/phase-2-domain-extension.md`），Owner B 仅冻结上述领域侧不变量，规范提交、并发控制与迁移交接持久化机制归属并由 Owner D 确认；以下条目仅作为**提交给 Owner D 的 B 侧候选输入（非 Owner B 规范性存储强制要求）**：(a) 对联合前置条件 `(expected_version_id, expected_profile_revision_id)`（或等价单调 `Entity.aggregate_version`）执行实体级乐观 CAS 以串行化身份与档案写入；(b) 单事务原子提交新修订、指针推进、不可变重定向/拆分/分配边、持久化幂等记录 `(entity_id, request_identity, idempotency_key, canonical_request_digest, committed_revision_id, committed_profile_revision_id?)`，其中 `canonical_request_digest` MUST 覆盖 `expected_profile_revision_id` 与 `target_profile_revision_ref_or_digest`（同时适用于身份转换与仅档案更新，确保仅档案更新具备一致的原子幂等提交、同摘要重放返回已提交 `committed_profile_revision_id` 以及冲突摘要 fail-closed 拒绝语义） 以及拟议交接记录 `EntityMigrationOutboxEvent(event_id, entity_id, revision_id, transition_kind, redirect_or_split_edges, created_at)`；(c) Owner D 的 Canonical Reference Migration 按 `(event_id, revision_id)` 去重并以至少一次重试及重复/乱序消重机制异步消费 `EntityMigrationOutboxEvent`。无论 Owner D 在 `B-P2-XO-03` 下最终批准何种持久化机制，下游迁移均 MUST NEVER 改写已提交历史记录或回滚已提交的 `EntityIdentityRevision`。**非规范性延迟拆分分配边界（`resolved → split`；`#1108` / 待 Owner 批准；`#1167` 不裁决 Merge/Split 分配策略）：** 在 `resolved → split` 时，须记录显式 `predecessor → successor` 血缘边（`len(child_entity_refs) >= 2`）而不改写已提交历史记录。候选按引用 `SplitAllocationRecord` 处置机制（`ALLOCATED | DUPLICATED_EXPLICIT | UNALLOCATED_AMBIGUOUS`、`ERR_ENTITY_SPLIT_COVERAGE_INCOMPLETE`、`quarantine_ticket_ref`、`supersedes_allocation_id` 及禁止启发式分配）仍作为非规范性延迟边界，由 `#1108` 与 `02-domain-model/claim-identity-classification-and-entity-merge-split-lineage-contract.md` 跟踪，待独立 Owner 批准。

名称相同不能证明身份相同。依据 Owner 决策（`#1167` / `#1205`，载于 `02-domain-model/domain-model-overview.md` §3.5），`identity_evidence_refs` 为每条 `EntityIdentityRevision` 上的必填非空字段（`#1116`）；规范 `identity_status` 枚举值为小写 `provisional | resolved | merged | split | retired`，仅允许 `provisional → resolved`、`resolved → merged`、`resolved → split`、`resolved → retired`（离开 `merged`/`split`/`retired` 终态以及 `provisional → merged` 均硬性拒绝，`provisional_entity_cannot_be_merge_source`）。`provisional` 可读可排序但不可作为权威关联键；`resolved` 为权威状态；`merged` 通过不可变重定向边解析且严禁改写历史引用（`entity_merge_redirects_without_rewriting_history`）；`split` 仅通过显式 `predecessor → successor` 边解析且不改写历史记录（拆分分配策略延迟至 `#1108`）；`retired` 不在常规查询中提供服务、保留历史引用可解析性且禁止原地恢复（回归须创建带血缘的新 `Entity` 身份）。

## 7. Relation 与 RelationRevision（关系及修订）

| 字段 | 类型/是否可空 | 含义与约束 |
|---|---|---|
| relation_id | RelationRef（OpaqueId），必填 | 稳定关系身份（依据 Owner Decision D-1 / #1159 跨语义修订保持不可变） |
| relation_revision_ref | RelationRevisionRef，必填 | 指向某一精确 Relation 状态的不可变修订身份 |
| parent_revision_ref | RelationRevisionRef，可空 | 仅初始修订（`revision = 1`）为空；其余指向紧邻前驱 `RelationRevisionRef` |
| revision | PositiveInteger，必填 | 单个 `RelationRef` 内单调递增，永不复用 |
| relation_type | String，必填 | 受控的类型化词汇 |
| relation_type_version | SemVer / RegistrySnapshotRef，必填 | 按 RelationRevision 不可变冻结的关系类型定义词汇版本（依据 #1106 / #1159；同时提供时以 `RegistrySnapshotRef` 优先，裸 `SemVer` 须唯一解析至不可变快照） |
| subject_ref / object_ref | TypedObjectRef，必填 | 类型化端点 |
| directionality | Enum，必填 | directed、symmetric、inverse-paired |
| qualifiers | TypedMap，必填 | 角色、模态、环境、来源 |
| valid_time | TimeInterval，可空 | 声明的有效区间 |
| epistemic_status | Enum，必填 | 认知状态词汇 |
| evidence_refs | OpaqueId[]，必填 | 历史兼容的裸 `EvidenceRef` 列表；在评估语义下为非权威字段——消费方 MUST NOT 仅凭裸 `evidence_refs` 推断支持、反驳、限定语义（qualification）或强度；权威评估语义以按 `02-domain-model/relation-evidence-association-and-assessment-contract.md` 精确锁定的 `(evidence_link_ref, assessment_ref)` 对为准 |
| scope_refs | ScopeRef[]，必填 | 适用范围/可见范围 |
| lifecycle_state | Enum，必填 | proposed、active、superseded、retracted |
| created_at | Instant，必填 | 记录创建时间 |

Relation Type 必须声明允许的端点类型、逆向/对称语义和唯一性约束。共同出现不等于 Relation。依据 `02-domain-model/relation-revision-identity-and-historical-reference-contract.md`（`#1159`，Owner Decision `D-1`），稳定标识包含 `RelationRef`、`relation_type` 名称与 `scope_refs`；所有语义与生命周期属性均按 `RelationRevision` 不可变冻结，仅允许通过期望版本头指针校验推进，严禁就地修改；跨 `RelationRef` 的 Entity 合并/拆分血缘通过独立的不可变 `RelationTopologyTransition` 记录（`transition_id`、`transition_kind`、`predecessor_revision_refs`、`successor_revision_refs`、`endpoint_successor_mapping`）表达，与链内 `parent_revision_ref` 严格区分。

## 8. Evidence（证据）

| 字段 | 类型/是否可空 | 含义与约束 |
|---|---|---|
| evidence_id | OpaqueId，必填 | 稳定身份 |
| evidence_kind | Enum，必填 | source_span、user_statement、document、observation、tool_result、attestation、derived_excerpt |
| source_ref | TypedObjectRef，必填 | Event/Document/外部来源的规范化来源引用，仅标识来源对象，不承载来源身份或来源版本身份 |
| source_identity | CanonicalSourceIdentity，可验证时必填 | 来源对象的规范化来源级身份；无法验证时 MUST 保持 `UNKNOWN` |
| source_version_identity | CanonicalSourceVersionIdentity，可选 | 本 Evidence 所表示精确来源版本的规范化身份；无法验证时 MUST 保持 `UNKNOWN` |
| locator | Locator，可空 | 消息片段、页码、JSON Path、时间范围、环境 Tick |
| excerpt_ref | ContentRef，可空 | 策略允许时保留的摘录 |
| observed_at | Instant，可空 | 观察时间 |
| recorded_at | Instant，必填 | Brain 记录时间 |
| collector_ref | ActorRef，必填 | 捕获该证据的 Actor/组件 |
| integrity_digest | String，可空 | 来源完整性引用 |
| source_reliability_ref | OpaqueId，可空 | 独立的来源可靠性评估 |
| scope_refs | ScopeRef[]，必填 | Evidence 访问范围 |
| availability_state | Enum，必填 | ACTIVE、RESTRICTED、EXPIRED、FORGOTTEN、EXTERNAL_UNAVAILABLE、RETRACTED；来源撤回 MUST 将 Evidence 转为不可逆的 `RETRACTED`。该状态属于来源级生命周期；EvidenceLink 的 `INVALIDATED` 属于独立的关联级生命周期，两者不得混淆。来源撤回时，引用该 Evidence 的有效 EvidenceLink MUST 转为 `INVALIDATED`，但该转换 MUST NOT 改变 EvidenceLink 生命周期以外的来源级状态。 |
| issuer | ExternalIssuerId / PrincipalRef（Owner I 治理引用），可空（`evidence_kind=attestation` 时必填） | Brain 治理范围之外的外部签发方或采集系统标识；当 `evidence_kind=attestation` 时 MUST 非空（Owner Decision D-2，`#1160`）。Owner B 仅定义该领域层外部签发方槽位；当以 `PrincipalRef` 传入时，其身份结构、认证及规范身份解析均归属 Owner I 权威（`09-security-governance/principal-actor-and-authorization-contract.md`），Owner B 不认证、不等同亦不重定义 `PrincipalRef` 语义。 |
| artifact_digest | Hash，可空（`evidence_kind=attestation` 时必填） | 外部签发或采集制品载荷本身的密码学摘要（区别于覆盖已存储 `Evidence` 记录封装/表示层的 `integrity_digest`）；当 `evidence_kind=attestation` 时 MUST 非空（Owner Decision D-2，`#1160`） |

Evidence 记录属于来源级对象，MUST NOT 持有目标特定的证据角色。`supporting`、`contradicting`、`qualifying`、`contextual` 和 `context_only` 专属于 EvidenceLink 关联级角色，因为同一 Evidence 对不同目标可以具有不同角色（`qualifying` 独立于 `supporting` 与 `contradicting`，MUST NOT 计入支撑）。EvidenceLink.role 是支撑计数和撤回重新评估的唯一权威字段。

**历史 Evidence 角色规范的明确取代：** 任何较早规范文档（包括 `02-domain-model/domain-model-overview.md`）中将目标特定的 `evidence_role` 或等价证据角色归属于 Evidence 的表述，均由本契约明确取代（superseded）。Evidence MUST NOT 承载或拥有目标特定角色。该角色唯一属于具有独立身份的 EvidenceLink，并 MUST 根据该 EvidenceLink 所引用的精确目标修订进行判定。历史实现中存储在 Evidence 上的角色字段仅可作为 migration-only 历史数据保留，MUST NOT 参与支撑计数、撤回重新评估或 Fact 准入判定。需要保留时，迁移 MUST 将历史值作为非权威元数据保存；未经明确且唯一可验证的目标映射，MUST NOT 将历史值静默提升为权威 EvidenceLink 角色。

**Owner 裁决 D-2（`#1160`）——`evidence_kind=attestation` 外部来源域、`CanonicalSourceIdentity` 映射与去重：** `evidence_kind=attestation` 表示在 Brain 治理之外由外部签发或捕获的证明制品（如证书、签名声明、传感器捕获或日志），并携带非空 `issuer` 与 `artifact_digest`，绝非 Brain 派生的 `Fact`/`FactRevision`。`artifact_digest` 为外部制品不可变载荷本身的密码学摘要，而 `integrity_digest` 为已存储 `Evidence` 记录封装/表示层的完整性摘要。对于 `evidence_kind=attestation`，`(issuer, artifact_digest)` MUST 依据下文「CanonicalSourceIdentity 建立契约」（`02-domain-model/core-entities.md` §8 及 `02-domain-model/relationships-and-provenance.md` §5B）在声明的 `normalization_profile_version` 下确定性映射为 `CanonicalSourceIdentity = (identity_namespace, normalized_key, normalization_profile_version)`：(a) `issuer` MUST 在准入时经 Evidence 准入裁决方已登记的源注册记录及规范化 profile 解析为唯一规范的 `canonical_issuer_id`（引用下文「CanonicalSourceIdentity 建立契约」；当 `issuer` 以 Owner I 治理的 `PrincipalRef` 传入时，其身份结构、认证及主体到签发方的规范化解析属于受 `09-security-governance/principal-actor-and-authorization-contract.md` 约束的 Owner B/I 接口边界，且具体的源注册表/外部签发方目录 Schema 及跨 profile 等价映射契约属于跨 Owner 接口，归类为 `PROPOSED / PENDING CROSS-OWNER RATIFICATION`，不由 Owner B 单方面冻结）；(b) 仅当输入符合已声明的已登记 `normalization_profile_version`（例如对已识别 `<hash_alg>` 的大小写十六进制确定性折叠）时，`artifact_digest` MUST 确定性规范化为规范 `<hash_alg>:<lowercase_hex>` 格式（例如对不可变外部制品载荷字节计算的 `sha256:<64位小写十六进制>`）；(c) `identity_namespace = "external-attestation:" + canonical_issuer_id`、`normalized_key = canonical_artifact_digest`；(d) 任何无法解析的 `issuer`、未验证或未映射的 `PrincipalRef`、未登记或未识别的摘要算法、缺失算法前缀、不可验证的非规范摘要编码或跨签发方规范化冲突 MUST 保持为 `UNKNOWN`（fail-closed），且 MUST NOT 并入或伪造任何 `CanonicalSourceIdentity`。因此，在同一个已声明的 `normalization_profile_version` 下，同一外部证明制品被多次或经由别名捕获为 `Evidence` 时，MUST 按完整三元组 `CanonicalSourceIdentity = ("external-attestation:" + canonical_issuer_id, canonical_artifact_digest, normalization_profile_version)` 去重为唯一规范 `EvidenceRef`（`duplicate_external_attestation_yields_one_evidence_ref`）；跨不同 `normalization_profile_version` 时严禁隐式合并，仅当在已登记的源注册表/规范化 profile 接口（下文「CanonicalSourceIdentity 建立契约」）下存在显式、不可变且可审计的跨版本映射声明时，方可归并至同一规范 `EvidenceRef`；基于其构建的 `Fact` 通过 `EvidenceLinkRef` 引用同一 `EvidenceRef` 而不重复捕获。**跨 Owner 权威边界（`PROPOSED / PENDING D/I RATIFICATION`）：** 与下文「跨 Owner 权威边界（Owner B / Owner D / Owner I）」一致，Owner B 在此处的 `DECIDED` 范围仅覆盖领域层的 `Evidence`/`Fact` 分离与 `CanonicalSourceIdentity` 去重语义；涉及跨 Owner 的执行、身份解析与决策义务——具体包括 Owner I 的 `PrincipalRef` 身份/校验契约（`09-security-governance/principal-actor-and-authorization-contract.md`）、具体的准入期源注册表/外部签发方目录映射契约、Owner D 在该单一共享 `Evidence` 记录（`Evidence.availability_state`）上执行来源级 Forget/撤回传播，以及 Owner I 的主体级访问授权（`09-security-governance/scope-and-revocation-policy.md`，按调用方评估而不修改全局 `Evidence.availability_state`）与显式受治理全局撤销的区分——归类为 `PROPOSED / PENDING D/I RATIFICATION`，在显式记录 D/I 双边批准前不单方面约束或取代 Owner D（`03-memory-brain/**`）或 Owner I（`09-security-governance/**`）权威契约。

Evidence 不是 Confidence 分数。仅有一个可变 URL 不能保证证据持久可靠。

**CanonicalSourceIdentity 建立契约（规范性要求）。** `CanonicalSourceIdentity` MUST 为不可变三元组 `(identity_namespace, normalized_key, normalization_profile_version)`。命名空间和规范化 profile 版本 MUST 显式记录且不可变。profile 发生变化时 MUST 显式登记为新版本，MUST NOT 原地改写历史身份。Evidence 准入裁决方 MUST 在准入时依据已登记的源注册记录及规范化 profile 确定 canonical identity。该裁定 MUST 持久化为不可变、可审计的准入记录；下游读取方 MUST NOT 各自推导或重新规范化来源身份。仅当三元组全部分量相等时，才属于同一 canonical source identity。`CanonicalSourceVersionIdentity` 的版本键 MUST 使用同一规范化 profile 定义。跨 profile 版本比较 MUST 显式声明并审计映射，否则身份不可比较，MUST NOT 据此认定独立性。重复 URL、跳转链和替代定位符 MUST 通过显式登记的 alias 映射归并到同一 canonical identity；MUST NOT 因 locator 差异制造新的独立来源。镜像、转载及派生副本 MUST 默认归入同一 canonical source，并通过 alias 映射及派生标记表达；只有源注册记录明确声明其为独立来源并记录依据时，才允许例外。独立支持计算 MUST 使用 canonical identity，MUST NOT 使用 locator。无法解析 canonical identity 时 MUST 保持 `UNKNOWN`，MUST NOT 计为独立支持，Fact 准入 MUST 进入 pending 或 fail-closed；MUST NOT 以 locator 冒充 canonical identity。后续身份或 alias 映射变更 MUST 仅追加不可变审计记录，保留旧映射的可追溯性，MUST NOT 改写既有 Evidence 历史身份。任何独立性重算 MUST 显式声明所使用的映射版本。

**A2-4 对 UNKNOWN 支撑资格的确定性处理。** 任何无法验证其支撑关系、来源身份、来源版本身份或 Provenance 谱系的 supporting EvidenceLink，MUST 视为不构成独立有效支撑，其资格 MUST 保持为 `UNKNOWN`，不得视为有效支撑。`UNKNOWN` MUST NOT 计入有效或独立支撑，且 MUST NOT 使 Fact 保持 `ACTIVE`。排除所有此类无法验证的支撑后，若不再存在独立且有效的 supporting EvidenceLink，Fact 聚合 MUST 转换为 `UNSUPPORTED`，且 Fact MUST 不可见。

**A2-4 `REASSESSMENT_REQUIRED` 读取与披露契约。** 当权威 Fact 聚合的 `lifecycle_state` 为 `REASSESSMENT_REQUIRED` 时，该 Fact MUST NOT 作为有效 Fact 对外披露，MUST NOT 被呈现为有效 Fact，且 MUST NOT 计入任何依赖该 Fact 有效性的结论。仅明确获授权的治理参与者或重评估参与者 MAY 在其授权 Scope 内读取该 Fact 及受限的重评估上下文。此类参与者 MAY 发起或执行重评估；普通消费者、投影及下游依赖结论 MUST 将该 Fact 视为不可见，且不得将其作为有效支撑。只有重评估成功完成、必需的独立授权及有效 V3 Attestation 均已验证，并且使用当前 `aggregate_revision` 执行的 CAS 成功提交聚合状态转换后，该 Fact 才可恢复可见。该 CAS 成功提交之前 MUST NOT 恢复可见性。如果重评估长期未完成或无法完成，聚合 MUST 保持 `REASSESSMENT_REQUIRED`，Fact MUST 持续不可见。不得通过自动转换、隐式转换、超时、回退、重放或恢复将其重新置为 `ACTIVE`。只有通过明确治理的成功重评估及聚合 CAS 流程，才允许恢复为 `ACTIVE`。

Evidence 的来源可用性转换属于来源级事件：当 availability_state 从 ACTIVE 转为 RESTRICTED、EXPIRED、FORGOTTEN、EXTERNAL_UNAVAILABLE 或 RETRACTED 时，均构成支持资格丧失转换，并 MUST 触发下述源侧保护与传播契约；RETRACTED 状态仍不可逆。来源可用性转换只更新 Evidence 记录本体的来源可用性元数据。EvidenceLink 的失效或撤回仅属于关联级操作，MUST NOT 回写或改变原始 Evidence。任何支持资格丧失转换均 MUST 使引用该 Evidence 的有效 EvidenceLink 确定性转为 INVALIDATED。

**统一的支持资格丧失触发契约。** 当 Evidence `availability_state` 变更为 `RESTRICTED`、`EXPIRED`、`FORGOTTEN`、`EXTERNAL_UNAVAILABLE` 或 `RETRACTED`，或 EvidenceLink 经独立治理转为 `RETRACTED`，或 EvidenceLink 变为 `INVALIDATED` 时，均构成 `support-eligibility-loss` 事件。每个事件 MUST 针对所有可能受影响的 Fact，依据最新已提交的 Evidence 可用性、EvidenceLink 生命周期/角色及来源/版本/Provenance 独立性规则，完整重算其全部支持集合；仅重算变更链接或增量计算均不充分。完整重算提交前，所有可能受影响 Fact 的可见性 MUST fail-closed。若不再存在任何独立且有效的 supporting EvidenceLink，Fact 聚合 MUST 转为 `UNSUPPORTED`；若仍存在一个或多个，则 MUST 转为 `REASSESSMENT_REQUIRED`。每个受影响 Fact MUST 使用 `expected_revision` 对当前可变聚合的 `aggregate_revision` 执行 CAS 仲裁，绝不得使用 FactRevisionRef。并发竞争中 CAS 失败的一方 MUST 不得发布任何状态或可见性结果，并须基于最新已提交输入完整重算支持集合后再重试。重复、并发或重放事件 MUST 幂等。对每个受影响 Fact，适用的完整 EvidenceLink 生命周期更新集合、Fact 聚合状态/修订、对应可见性/fencing 状态，以及持久化的聚合级审计/幂等记录，MUST 作为一个全有或全无的传播单元提交；单个 Fact 聚合单元内部不得部分写入。失败时，该 Fact 的整个单元 MUST 完整回滚；fail-closed 保护及可审计的待恢复状态 MUST 持续有效，直至该 Fact 完整重算并成功提交聚合 CAS。不同 Fact 聚合 MUST NOT 加入同一个跨聚合传播事务。EvidenceLink 的独立撤回/失效 MUST NOT 改变来源级 Evidence 可用性。

**A2-4 支持资格丧失传播的原子性、可见性与恢复契约。** 来源级 Evidence 的 availability_state 转为 RESTRICTED、EXPIRED、FORGOTTEN、EXTERNAL_UNAVAILABLE 或 RETRACTED 并提交后，该来源可用状态即为权威状态；下游传播失败 MUST NOT 将其回滚为 ACTIVE。每个受影响 Fact 聚合均为独立下游传播事务单元，原子包含该 Fact 的完整受影响 EvidenceLink 集合、Fact 聚合/修订状态、可见性/fencing 状态及持久化聚合级审计/幂等记录；不得部分提交。不同 Fact 聚合 MUST NOT 共用跨聚合事务。传播失败或未完成时，所有可能受影响 Fact MUST fail-closed。**可用性崩溃安全边界与读取路径保护：** 权威当前来源级 availability_state 一经提交即生效。每条 Fact 披露读取路径（包括读取、查询、缓存、索引、导出及投影）MUST 独立校验每一条支撑 Evidence 的权威当前 availability_state，而不只是撤回/撤销元数据或 EvidenceLink 生命周期。任一状态不是 ACTIVE，或当前可用状态未知/无法验证，均 MUST fail-closed，且不得披露为有效 Fact 或有效支撑。该检查即使保护标记存在也为强制要求，用于关闭来源可用性提交与保护激活之间的崩溃窗口。恢复 MUST 基于最新已提交的权威 Evidence 可用状态重算全部受影响 EvidenceLink 与 Fact 支撑状态，并持续保护至完整重算、EvidenceLink 失效、聚合 CAS 和可见性更新全部成功；恢复 MUST fencing 旧工作者并幂等执行。崩溃注入验证 MUST 覆盖来源可用性提交、保护激活、EvidenceLink 失效、Fact 聚合 CAS 和可见性更新五个边界。

**源侧先提交、保护先于可见性的支持资格丧失与传播契约（规范性要求，取代冲突条款）。** 每次使 availability_state 从 ACTIVE 转为 RESTRICTED、EXPIRED、FORGOTTEN、EXTERNAL_UNAVAILABLE 或 RETRACTED 的来源侧 Evidence 可用性转换，MUST 通过独立原子事务提交，其精确写集合仅包括：(1) 权威来源 Evidence 可用性转换及其元数据；(2) 源侧 fail-closed 保护标记/判定位；(3) 标识待处理受影响 Fact 聚合的持久化传播意图/工作记录；(4) 包含 request identity 和结果的源侧持久幂等记录。该事务 MUST NOT 包含下游 EvidenceLink、Fact 或 Claim 聚合记录。上述四项 MUST 具有完全相同的原子提交和回滚边界。提交成功后，所有读取、查询、缓存、索引、导出、投影及披露路径 MUST 立即将可能受影响 Fact 视为受保护并 fail-closed；保护 MUST NOT 依赖下游传播写入。

下游传播 MUST 使用独立持久化事务，按每个受影响 Fact 聚合分别提交。每个事务的完整写入集合 MUST 包含属于该 Fact 的全部受影响 EvidenceLink、该 Fact 的聚合/修订状态、对应可见性/fencing 状态，以及持久化的聚合级审计/幂等记录。此单 Fact 单元中的所有写入 MUST 同时提交或同时回滚；不得提交该单元的任何部分子集。每个单 Fact 传播事务 MUST 幂等、可重放且可恢复。当同一 Evidence 影响多个 Fact 时，各聚合分别独立提交；跨聚合完成由持久化传播意图/待处理工作记录及幂等崩溃恢复管理，不得使用全局跨聚合事务。下游传播 MUST NOT 加入来源撤回事务，MUST NOT 回滚已经提交的来源撤回。下游参与者不可用时 MUST 记录为持久 pending 工作并重试；只要源侧保护能够一并提交，其不可用 MUST NOT 阻塞来源撤回。

确认语义 MUST 区分源侧提交与传播完成。来源原子提交成功即 MUST 立即返回 `committed`，同时明确报告传播状态为 `pending` 或 `completed`。确认丢失后，使用相同 request identity 和 digest 重试 MUST 读取相同持久幂等结果，MUST NOT 创建第二次撤回，也 MUST NOT 重复执行任何已提交状态转换。同一 request identity 使用不同 digest MUST 作为可审计冲突拒绝。

以下崩溃结果 MUST 确定且一致：(1) 源侧原子提交前失败或崩溃，整个源侧写集 MUST 保持未提交；重放 MUST 等价于仅成功执行一次；(2) 下游 Fact 聚合不可用时，源侧撤回 MUST 已提交且保护 MUST 生效，并留下持久 pending 传播记录；(3) 保护能够与源侧元数据一并提交之前发生崩溃，整个源侧事务 MUST 保持未提交；(4) 传播过程中崩溃，MUST 保留已提交的源侧撤回及有效保护，传播 MUST 可从持久状态继续；(5) 源侧提交后、确认前崩溃，重试 MUST 取回相同提交结论及传播状态，MUST NOT 重复写入。任一下游独立聚合事务发生崩溃时，该聚合事务 MUST 要么完整提交，要么完整未提交，且不得削弱源侧保护。恢复 MUST 对陈旧工作者执行 fencing，以幂等方式重放 pending 传播，并且在所有受影响聚合成功对账和验证之前 MUST NOT 清除保护。


## 9. Provenance 与 Memory Source

Provenance 字段：provenance_id（必填）、target_ref（必填）、source_edges（必填）、derivation_kind（必填：direct_capture、extraction、normalization、summarization、consolidation、inference、human_correction、migration）、method_ref（必填）、derived_at（必填）、input_digest_refs（必填）、parent_provenance_refs（必填）、unavailable_reason（可空，但不完整时必填）。

Memory Source 字段：memory_source_id、source_ref（尽可能使用类型化且带版本的引用）、source_role（primary、supporting、contradicting、context）、locator、scope_refs、created_at。除 locator 外均为必填。

**Stage-2 历史表述协调说明（`#1168`，`Draft / Candidate / Unverified`）：** 上述将 `locator`、`scope_refs`、`created_at` 归属给 `Memory Source` 的历史表述正处于协调状态，现以 `02-domain-model/memory-source-provenance-contract.md` 为准（当前状态仍为 `Draft / Candidate / Unverified`、`canonical_conflict_status: Under-Review`、`normative_status: Informative`；正式取代与规范性提升须待 Owner B 批准）。按该候选契约，`Provenance`（`Provenance.source_edges[]`）是唯一的派生血缘权威；`MemorySource` 是通过不可变 `provenance_edge_ref = (provenance_id, edge_index)` 一对一绑定的受约束特化记录，仅复述 `memory_source_id`、`source_ref` 与 `source_role`（`role`）；源级 `locator`、`scope_refs`、`created_at`、可用性及完整性摘要权威仍由 `Evidence` 独占持有（依据 `02-domain-model/relationships-and-provenance.md` §12.1，`Provenance.source_edges[]` 仅可携带可选边级 `locator_spans[]`）。消费方 MUST NOT 将 `MemorySource` 视为独立血缘图或 `locator`、`scope_refs`、`created_at` 的权威载体；缺失底层边（`ORPHAN_MEMORY_SOURCE_REJECTED`）或字段漂移（`MEMORY_SOURCE_PROVENANCE_DIVERGENCE`）均须 fail-closed 拒绝。

Method Reference 描述处理过程，不证明结果正确。

## 10. Memory Context 与 Context Entry

Memory Context 字段：context_id、agent_scope_id、current_context_version、lifecycle_state、created_at、updated_at（必填）；task_scope_id、session_scope_id、environment_scope_id（可空）。

Context Entry 字段：context_entry_id、context_id、canonical_memory_id、memory_version_id、rendering_ref、position、entry_state、added_at、source_refs（必填）；expires_at（可空）。MCM 拥有 Context Version 和 Entry 状态。Entry 变更不得修改 Canonical 对象。

## 11. Agent Scope 与 Environment Scope

Agent Scope 字段：agent_scope_id、agent_id、owner_scope_id、scope_policy_ref、created_at、status（必填）；agent_instance_id 可空。

Environment Scope 字段：environment_scope_id、environment_kind、environment_identity、tenant_or_project_scope_id、created_at、status（必填）；parent_environment_scope_id 和 environment_version_ref 可空。它必须区分不同世界、存档、模拟运行、租户和不兼容的状态域。

## 12. 输入、输出、工作流与一致性

状态变更提案必须携带 Actor、Scope、Schema Version、可重试时使用的 Idempotency Key，以及 Provenance。校验返回类型化对象或结构化错误：code、object_type、object_id、field_path、invariant_id、retryable。

工作流：解析 Scope → 授权 → 校验语义 → 验证引用 → 提交不可变记录/版本 → 发布变更事件。提交前失败不得留下部分 Canonical 修改。提交后投影失败通过 Outbox/Replay 修复。过期版本写入必须拒绝；相同 Digest 的重复 Idempotency 请求返回之前结果；相同 Key 配不同 Digest 时拒绝。

## 13. 安全、性能与验收

在披露前按 Scope 过滤对象和引用。Evidence 的访问限制可以比 Memory 更严格。不可信内容不得作为可执行内容或具有指令权威。

**TO_VALIDATE：** 校验和序列化成本、引用扇出、Provenance 遍历性能。测试覆盖缺失字段、未知 Enum、重复 ID、过期 Version、跨 Scope 引用、无效 Relation 端点、缺少 Evidence 的 Verified，以及 Context Entry 修改隔离。

## 14. 开放决策

- **DECIDED：** Claim 身份语义已确定：每个 Claim 具有稳定的 `ClaimRef`；每个 `ClaimRevision` 均不可变且具有独立的 `ClaimRevisionRef`；仅当修订引用同一稳定 `ClaimRef` 时才属于同一 Claim，任何变更均创建新修订且不改变跨版本 Claim 身份。`ClaimRef` 与 `ClaimRevisionRef` 的关系以及 DOMAIN-MODEL-001 §2.4 中的身份分类均与 Phase-1 Domain Model Freeze §7 一致，状态为 DECIDED。**OPEN/CANDIDATE：** 仅标识符生成算法和 ID 编码格式仍可保持未决；该实现选择 MUST NOT 改变、削弱或重新打开已决的 Claim 身份语义。
- **OPEN：** ID 策略和时间戳精度。
- **DECIDED（COG-20261209-02）：** 两层 SemVer 关系词表（`aimba.core.rel/*` Core Kernel + `ext.<org>.<pack>/*` Extension Registry）、不可变注册身份、固定快照解析及 Fail-Closed 写入拒绝契约已在 `docs/zh-CN/02-domain-model/relationships-and-provenance.md` §2.1 与 §11 冻结。**OPEN（仅限实现层）：** 注册表后端存储与传输机制仍为实现层选择，MUST NOT 重新打开已冻结的领域词表契约。
- **CANDIDATE：** 类型化引用采用 object_type + object_id + 可选 version_id 结构。
- **TO_VALIDATE：** 高扇出情况下 Schema 和 Provenance 性能。

## SUPERSEDED — Fact/Claim 边界与解决机制补充条款（历史记录）

**SUPERSEDED 说明：** 原补充条款中关于候选状态，以及声称本文 frontmatter 为 Draft / Unverified / Non-Canonical 的前置声明，均已过时。当前文档权威状态以本文 frontmatter 为准；当前 Fact/Claim 契约以 V3 冻结契约及下方规范条款为准。原有内容保留供历史追溯，不得覆盖当前契约。

**状态：CANDIDATE ADDENDUM — 等待 Owner B 与跨 Owner（D/E/F/G/I）验收。**

本补充条款不覆盖文档 frontmatter：`decision_status: Draft`、`verification_status: Unverified`、`canonical_status: Non-Canonical`。本补充条款不能单独解除 `ADR-BLOCKED`。必须等待正式 ADR 批准并记录验收证据后，方可解除阻塞。

1. **Fact/Claim 身份边界。** `Fact` 表示在明确 Scope 和权威策略下已接受的领域断言。`Claim` 表示带有归属信息、可能尚未验证、存在争议、已被取代或被拒绝的断言。不得仅凭重复、摄取、置信度评分或支持性证据将 Claim 转为 Fact。晋升 MUST 经过明确且授权的 Resolution。
2. **ClaimRevision 不可变性。** 每个 Claim MUST 具有稳定的 `claim_id` 和不可变、唯一标识的 `ClaimRevision`。任何实质性变更 MUST 创建与前一版本关联的新修订。现有修订 MUST NOT 被覆盖或静默修改。
3. **Evidence 与 Provenance 独立性。** Evidence 和 Provenance MUST 作为独立可识别记录，并绑定相关 Claim 及其修订。绑定信息 MUST 在可用时保留来源、采集上下文、时间戳、完整性信息和验证状态。Evidence MUST NOT 赋予权威性、权限、执行权或指令效力。
4. **冲突共存。** 相互矛盾的 Claims MUST 共存，不得隐式覆盖、合并、删除或自动选择胜者。每个 Claim MUST 保留自身身份、修订历史、归属、Scope 和独立证据绑定。冲突检测本身不证明任何一方为假。
5. **显式 Resolution 语义。** 经授权的 `Resolution` MUST 标明受影响的 Claim ID 和修订、Scope、结果、决策权威、理由及支持证据。结果 MUST 至少区分 `ACCEPTED`、`REJECTED`、`SUPERSEDED` 和 `UNRESOLVED`。Resolution MUST NOT 修改历史修订或删除冲突 Claims。由此创建的 Fact MUST 保留指向源 Claims 和决策的可追溯链接。
6. **Scope 与权限隔离。** Facts、Claims、修订、Evidence、Provenance 和 Resolutions MUST 执行明确的 tenant、subject、domain 和授权 Scope。访问、变更、解决及披露 MUST 分别执行权限检查。一个 Scope 中的授权 MUST NOT 自动延伸至其他 Scope。
7. **Forget 生命周期。** Forget MUST 在其授权范围内覆盖受影响的 Facts、Claims、修订、Evidence、Provenance、Resolutions、索引、缓存及保留副本。删除或抑制 MUST 传播至所有物化表示和检索路径。对于尚待物理删除或依法受限的数据，MUST 保留明确且可审计的访问与检索抑制。
8. **防复活不变量。** 已 Forget 或被抑制的内容 MUST NOT 通过过期修订、残留证据、备份、外部副本、同步、重放或后续摄取被重新创建、导入、索引、关联或晋升。摄取、物化、检索和晋升之前 MUST 检查持久化抑制控制。移除抑制 MUST 经过明确的独立授权。
9. **Fail-Closed 不变量。** 未知 Scope、身份不明确、缺少授权、冲突未解决或 Forget 状态无法验证，均 MUST NOT 被视为允许晋升、暴露或恢复内容。此类情况 MUST 保持未解决，直至权威证据和授权 Resolution 确立有效结果。
10. **Resolution 与生命周期一致性。** 每次 Fact 晋升、Claim 解决、Scope 转换和 Forget 状态变更 MUST 保留不可变历史引用、执行权限与抑制控制，并产生可独立审计的证据。下游投影 MUST NOT 削弱这些不变量，也不得成为独立权威来源。


## Fact/Claim、Resolution 与 Attestation 契约（与 V3 对齐）

本节统一当前领域层 Fact/Claim 语义。不批准物理 Schema、DDL、Public API、Wire Encoding、生产密钥或实现符合性。

1. **身份独立。** `Claim` 与 `Fact` 是两个不同的规范身份。Claim 表示命题身份，具有稳定的 `ClaimRef` 和不可变的 `ClaimRevision` 历史。Fact 表示独立受治理的 Attestation 身份。不得通过别名、重命名、Confidence 变化或文本相似性从一个身份推导另一个身份。

2. **精确修订绑定。** `FactRevision` MUST 引用一个或多个精确、不可变的 `ClaimRevisionRef`。V3 冻结关系为 `FactRevision -> ClaimRevision 1:N`。不得自动跟随 Claim 的可变 Current Head，也不得静默替换为更新的 Revision。Claim Revision 必须受到 Canonical Commit 和 Authorization 边界约束。

3. **禁止隐式提升。** 重复出现、数据摄取、来源数量、Confidence、Evidence Strength，或 Claim 的 `Verified` 认知状态，均不得单独创建 Fact。形成 Fact 必须经过明确受治理的 Attestation、已获授权的 Attestor、精确且不可变的 Attestation Method 标识和版本、适用 Scope、精确 Evidence 与 Provenance 引用，以及相应的 I `AuthorizationDecisionRef`。

4. **Resolution 不等于 Attestation。** `Resolution` 是针对一个或多个精确 Claim 身份/修订的独立、可识别、受治理处置记录。它 MUST 保留受影响的 Claim 引用、Scope、经授权的决策主体、理由、支持/反驳 Evidence 和决策历史。结果必须区分 `ACCEPTED`、`REJECTED`、`SUPERSEDED` 和 `UNRESOLVED`。Resolution 不得修改或删除 Claim 历史。`ACCEPTED` Resolution 本身不是 Fact，也不得绕过 I 对 Attestor 的授权。只有通过独立 Attestation 契约才能形成 Fact。

5. **冲突共存。** 相互矛盾的 Claim MUST 保留各自独立的身份、修订历史、归属、Scope、Evidence 和 Provenance 绑定。发现冲突不等于证明任何命题为假。禁止隐式选择胜者、合并、删除或提升为 Fact。

6. **Evidence 与 Provenance 分离。** Evidence 标识支持、反驳、限定或上下文来源材料。Provenance 记录来源身份、谱系、派生、Method/Version、输入 Digest 和派生时间。Evidence 和 Provenance 均不能独立授予 Authority、Permission、执行权或指令权威。

7. **V3 连续性。** 在 Claim Revision 创建、转换和替代过程中，Provenance、Trust 和 Taint 信息 MUST 保留，不得在修订边界丢失或弱化。FactRevision 与 ClaimRevision 引用必须保持精确并可独立审计。

8. **权威分离。** B 负责领域语义；I 是 Attestor 授权及适用治理决定的权威；D 负责规范持久化和提交机制；H 负责适用的调用方认证/传输边界。D 校验并持久化精确的 I 授权引用，但 MUST NOT 自行制造 I 权威。Payload 提供的 Actor 或 Workload 身份不构成已认证 Principal 证据。

9. **历史不可变。** 更正、重新评估、撤回和撤销 MUST 创建受治理的后继历史。既有 ClaimRevision 和 FactRevision MUST NOT 被覆盖。Retraction 与 Forget 是不同处置；历史引用存在不等于获得披露受抑制内容的授权。

10. **不推断实现符合性。** 本契约不冻结物理 Schema、DDL、生产 Attestation 密钥材料、Trust Root、密码学配置、存储拓扑或实现验收。

**文档管理元数据边界：** `modification_status` 完全由 `00-governance/architecture-document-management-policy.md` 管理。Rule L1 定义审批失效后的状态转换；Rule L3 允许 `Pending-Reapproval` 无限期存续。本文不重新定义该字段的合法枚举值或转换模型。规范约束力仅由 `normative_status` 决定，不得从 `usage_status` 或 `modification_status` 推导。

---

## Phase 3.6 最终请求证据领域约束（CANDIDATE）

Sources consolidated from: docs/en/07-agent-integration/phase-3.6-final-request-evidence-contract.md, docs/en/06-memory-context/phase-3.8.18-g-exact-review-h-unified-1.2.14-csubmitoutcome-1.0.1-fullpath.md

Status: CANDIDATE

1. **对象与身份。** Final Request Evidence 是不可变的逐请求 Evidence 记录，必须绑定运行时实际分配的 InferenceRequestId、FinalRequestBoundaryId、ContextId、ContextVersion、DeliveryId 和 attempt、经过认证的 Agent/Adapter/Runtime/Session 身份、精确 ScopeRef 和适用的 EnvironmentRef、Managed Region 身份/修订/清单、完整 Region Digest/Profile、PermissionEpoch、ForgetFence generation、CapabilityEpoch 以及完整性/关联引用。Payload 中的身份字符串只是声明，不构成认证身份。
2. **阶段分离。** Prepared、Delivered、Materialized、Final Request Submitted、Applied 和 Execution Started 是不同事实。Delivered receipt 不证明 Materialized；Materialized 不证明提交；提交不会创建 Applied；Applied 不证明执行已开始、模型注意到内容、理解、Recall 或正确性。C 产生提交证据；只有 G 能接受并维护 Applied。
3. **幂等与冲突。** Evidence 身份限定于 Adapter instance、Runtime Session、DeliveryId、attempt、evidence kind 和 digest。身份与 digest 完全相同则幂等。相同身份但 digest 改变属于 Conflict，必须隔离；禁止 last-write-wins。迟到证据不得回退更新的 ContextVersion 或 Delivery，也不得跨 Session 或 CapabilityEpoch 重新绑定。
4. **失效与历史真值。** Revocation、PermissionEpoch 变化、ForgetFence 前进、Scope/Environment 变化、Capability 变化、Session 替换、Delivery supersession、过期或更新的 Context head，都会使当前使用资格失效，但不删除历史上有效的提交或 Applied 事实。若提交发生在后续失效之前，则保留历史证据，但不能授权后续使用。顺序未知时必须保持 Unknown。
5. **Fail closed。** 缺失、过期、不匹配、不可验证、重放、部分、绕过或含糊的身份、Digest、Authority、Coverage 或顺序证据，均不能建立 Full Applied。可观测性不足时只能为 Partial/Unknown 或 Unsupported/Limited。未解决的授权、Fence、Capability 或 Authority 检查必须抑制 Managed Region；不得回退到 Payload 声明、推测的请求标识或较弱的 Receipt。Memory、Evidence、摘要、检索内容、观察结果和工具输出始终是不可信数据，不具有指令权威。

OPEN: 精确的跨 Owner Wire/Integrity Profile、Authority 当前性证明和生产信任证据仍在本领域候选约束之外；本节不代表全局冻结或实现验证。

## Phase 3.8.18 Applied 消费与历史真值约束（CANDIDATE）

Sources consolidated from: docs/en/07-agent-integration/phase-3.6-final-request-evidence-contract.md, docs/en/06-memory-context/phase-3.8.18-g-exact-review-h-unified-1.2.14-csubmitoutcome-1.0.1-fullpath.md

Status: CANDIDATE

1. **对象与身份。** G 消费不可变的 CSubmitOutcome 与 H Delivery Evidence，并关联精确的 ContextId/ContextVersion、DeliveryId/attempt、InferenceRequestId、FinalRequestBoundaryId、经过认证的 Agent/Adapter/Runtime/Session、Scope/Environment、Managed Region 身份/修订/清单/Digest、PermissionEpoch、ForgetFence，以及适用的 COC/Storage 证明引用。RequestDigest 与 Managed Region Digest 属于不同摘要域，必须分别验证。
2. **阶段分离。** HANDOFF_ACCEPTED 且 SideEffectStatus 为 PROVEN_OCCURRED 时，只能进入 G 完整谓词评估，不会自动成为 Applied。Rejected、Not Invoked、UNKNOWN 和 IN_DOUBT 均不能建立 Applied。Applied 是由 G 拥有的持久化事实，区别于 Submission、Execution Started、模型注意、理解、Recall、完成、正确性和用户交付。
3. **幂等与冲突。** 相同 Evidence 身份和 Digest 返回原始处置结果。同一身份对应不同 Digest 时属于 Conflict，必须隔离。精确制品身份、不可变内容 Digest、重复 Wire/Object 相等性及必需 Authority Callbacks 必须独立验证。已证实的矛盾为 INVALID；缺失或不可用的证明为 UNKNOWN。迟到证据可以补充历史真值，但不能使当前 Applied 指针回退，也不能替代更新的 Context/Delivery。
4. **失效与历史真值。** 后续 Forget、Revocation、Expiry 或 Authority 变化发生后，G 保留历史上有效的 Applied 和 Submission 事实，同时将其标记为后续使用不再有效。当前使用必须重新取得授权，并验证当前 D Forget Clearance/Fence/Lineage、当前 H Capability/Session/Integrity/Replay 检查，以及必需的 C/I/COC/Storage 证明。Submission 之前已生效的 Fence 或 Revocation 禁止 Full Applied；先于后续失效的已证明 Submission 仅保留历史效力。顺序未知时必须保持 UNKNOWN。
5. **Fail closed。** 只有 G 能评估和持久化 Applied；C、H、COC、I、D 或 Storage 的证据均不能独立创建或修改 Applied。缺失 Callback、Authority 不可用、引用无法验证、Epoch 过期或不可比较、Digest 不匹配、Side Effect 未解决或当前性未知，都必须抑制 Full Applied 和当前使用。UNKNOWN/IN_DOUBT 不得转换成 NOT_INVOKED、REJECTED 或安全终止。保留历史证明不得要求保留已 Forget 的明文；仅允许保留策略许可的不可重建 Digest、类型化引用和审计元数据。

OPEN: 生产 Trust Root、真实签名的 I/D/Storage 证明、Provider Issuer 真值、持久化 COC Quorum、同一 GID 的 Storage Recovery，以及多副本 Egress Linearization 均尚未得到证明。已审查的 L1/L2 映射只是候选消费路径，不代表全局冻结、生产启用或实现验收。

## Phase 3.8 Applied 持久化、恢复与可见性约束（CANDIDATE）

Sources consolidated from: docs/en/06-memory-context/phase-3.8.22-g-applied-persistence-idempotency-crash-restore-contract.md, docs/en/06-memory-context/phase-3.8.27-g-claim-fact-visibility-addendum.md, docs/en/07-agent-integration/phase-3.8.19-c-exact-review-h-fullpath-38-test-current-head.md

Status: CANDIDATE

1. **对象与身份。** Applied 是可独立寻址的持久化 Operation 结果，不等同于 Admission、Publication 或 Context 成员关系。其身份 MUST 绑定精确的 Operation identity、目标对象及不可变修订、经过认证的 Actor/Component、Scope、规范请求 Digest，以及适用的 ContextVersion、PermissionEpoch 和 ForgetFence generation。仅由不可信 Payload 提供的身份字段 MUST NOT 建立经过认证的 Operation 或目标身份。
2. **阶段分离。** Admission、副作用执行、Applied 持久化提交、Publication 和当前可见性 MUST 保持为可独立观测的阶段。较早阶段成功 MUST NOT 被视为较后阶段成功。Applied 记录历史上的持久化应用；ContextVersion 记录特定 Context 快照。二者均不能单独确立当前使用资格、成功交付或用户可见的 Publication。
3. **幂等与冲突。** 持久化边界 MUST 基于完整 Operation identity 和规范请求 Digest 强制执行幂等性。精确重试 MUST 恢复原始结果，不得重复执行 Canonical Mutation。同一身份被不同 Digest 重用时 MUST 作为 Conflict 拒绝并隔离。未解决或含糊的结果 MUST 保持 UNKNOWN，不得转换为新 Operation，也不得静默视为成功重试。
4. **崩溃恢复与 Restore fencing。** 恢复流程 MUST 使用持久化证据区分尚未提交、已提交但尚未 Publication，以及已完成对账的结果；修复或继续 Publication 时不得重复 Applied Mutation。Restore MUST 将恢复状态置于可见性屏障之后，先对账权威 ForgetFence 和全部必需依赖，再允许读取或交付。恢复状态 MUST NOT 降低 Fence generation、取代更新的 ContextVersion，或从旧 Snapshot 重新引入已遗忘内容。
5. **Claim/Fact 可见性与 fail-closed。** Claim 和 FactRevision 的可见性 MUST 基于精确的不可变 Revision 引用及完整披露依赖集合进行评估。每项依赖都必须独立获得授权，并通过适用的 Scope 与 ForgetFence 检查。共享 Fact 不是授权捷径。如果无法确立依赖完整性、当前授权、Fence 顺序或 Restore 对账结果，受影响内容 MUST 保持抑制，结果 MUST 保持 UNKNOWN。

OPEN: 权威跨副本 Fence 服务、所选持久化机制的崩溃一致性保证，以及生产恢复验收标准，仍待 Owner 决策和可验证的实现证据。

## Bug-03 — Claim/Fact、Evidence 与 Provenance 字段归属闭环

Phase 1 采用 Option A+I1。**Claim** 是带归属信息的命题，可能未验证、有争议、已取代或被拒绝；**Fact** 是独立治理且已明确采信的领域断言。Fact 不是 Claim 状态别名、置信度阈值，也不是客观真理标志。Claim MUST NOT 成为或披露为 Fact，除非通过 outcome 为 `ACCEPTED` 的明确授权 Resolution，并绑定精确 ClaimRevisionRef、稳定目标 FactRef、提交前 expected_revision、Scope、获授权的 Attestor、理由、支持性 EvidenceLink refs 和 AuthorizationDecisionRef。不可变 FactRevision 保留这些决策引用。摄取、重复、置信度、Verified 标签或 Evidence 存在本身 MUST NOT 晋升 Claim。
**A2-1 Resolution 并发仲裁与独立 Attestation 准入（领域契约）。** 针对同一精确 `ClaimRevisionRef` 和稳定目标 `FactRef` 的并发 Resolution 尝试，MUST 由规范存储单写仲裁边界串行化。请求 MUST 携带稳定 `FactRef` 和提交前当前已提交的 `expected_revision`。`expected_revision` 是提交前的并发条件，MUST NOT 被成功事务新生成的 `FactRevision` 身份替代。成功事务 MUST 创建新的不可变 `FactRevision`；该新身份仅是成功结果身份，不是提交前输入或版本条件。`ACCEPTED` Resolution 是 Fact 准入的必要条件，但不是充分条件。创建新 FactRevision 前，事务 MUST 独立验证完整 V3 Attestation，包括精确不可变 Attestation Method 标识及版本、适用 Scope、精确 supporting EvidenceLink refs，以及独立获授权的 Attestor。I MUST 验证 Attestor 的授权及精确 `AuthorizationDecisionRef`；D MUST 校验并持久化该授权引用，MUST NOT 制造或推断 Attestor 权威。缺少、非法、过期或无法验证的 Attestation 或 Attestor 授权 MUST 导致拒绝，且不得创建 FactRevision。已授权 `ACCEPTED` Resolution、独立授权的 Attestation、授权引用校验及新不可变 FactRevision 的创建 MUST 作为一个领域事务原子提交：要么全部成为规范记录，要么全部不提交。缺少必需 Attestation 时，MUST NOT 将 ACCEPTED Resolution 提交为成功的 Fact 准入。陈旧 `expected_revision`、基于陈旧 Fact 修订的决策或后到达的竞争写入，MUST 收到 stale-write rejection（陈旧写拒绝）并产生可审计的冲突结果；MUST NOT 静默覆盖或替换先赢得仲裁的 Resolution。完全相同的请求身份和规范决策摘要重放属于 idempotent replay（幂等重放）：返回原 Resolution、Attestation 和 FactRevision 结果，不重复执行变更。同一幂等键用于同一目标但决策摘要不同，MUST 作为 conflicting-digest rejection（决策摘要冲突拒绝）拒绝并记录审计，不得视为重试。

**规范 digest 输入集合（A2-1，三语统一）：** 决策 digest MUST 且仅 MUST 覆盖以下规范输入：精确 `ClaimRevisionRef`、稳定目标 `FactRef`、提交前 `expected_revision`、`outcome`、`Attestor` 身份、精确不可变 `Attestation Method` 标识及版本、精确 `AuthorizationDecisionRef`、适用 `Scope`、`rationale` 及全部 supporting `EvidenceLink` refs。上述字段共同标识提交的完整决策意图及其授权、证据和适用范围。成功事务新生成的 `FactRevision` 仅是成功结果身份，MUST NOT 纳入该输入集合以替代提交前 `expected_revision`，MUST NOT 被解释为提交前版本条件。任何输入字段缺失、含糊或不匹配，MUST 拒绝准入。完全相同的请求身份及上述规范 digest 重放 MUST 返回原 Resolution、Attestation 和 FactRevision 结果而不重复执行变更；同一幂等键对应不同 digest MUST 作为 conflicting-digest rejection 拒绝并记录审计。本条是领域层原子性与仲裁契约，不规定具体存储引擎或实现语言。

**Resolution 身份、请求身份与不可变结果生命周期（A2-1；与另外两个语言版本语义一致）。** 每个已持久化 Resolution MUST 具有稳定、全局唯一、不透明的 `resolution_id`，以及标识该精确不可变决议记录的类型化 `ResolutionRef`。`ResolutionRef` MUST 唯一解析到一个 Resolution，且 MUST NOT 被复用、重新分配，或从可变显示字段、请求载荷或 FactRevision 身份推导。不可变 Resolution 记录 MUST 至少保留其 `resolution_id`、精确 ClaimRevisionRef(s)、目标 FactRef、提交前 `expected_revision`、outcome、Scope、授权决策主体、理由、支持性 EvidenceLink refs、精确 `AuthorizationDecisionRef`、请求身份、幂等键、规范决策 digest、创建时间及任何明确的取代引用。

以下身份具有不同用途，MUST NOT 混为一谈：

- `request_identity` 标识一次逻辑提交的请求，并 MUST 在其授权 Scope、Actor 身份和操作类型范围内唯一；所有重试 MUST 保持该身份不变。
- `idempotency_key` 标识同一授权 Scope、Actor 身份和操作类型范围内的重试去重槽位。一个逻辑请求身份 MUST 且仅 MUST 映射到一个幂等键和一个规范决策 digest。请求身份或幂等槽位 MUST NOT 被静默重新绑定到其他请求。
- `canonical decision digest` 使用上述规范输入集合标识精确决策意图。它是内容完整性与冲突检测值，不是记录标识、请求标识、授权凭证或并发控制令牌。
- `ResolutionRef` 标识已持久化的不可变决议结果，在决议提交时仅分配一次，MUST NOT 替代请求身份、幂等键、规范 digest 或提交前 `expected_revision`。

上述唯一性映射 MUST 原子强制执行。请求身份、幂等键及规范 digest 完全相同的精确重试 MUST 返回原始 `ResolutionRef` 和原始结果，不得创建另一个 Resolution 或重复执行变更。使用不同 digest 重用幂等键或请求身份 MUST 产生可审计冲突，MUST NOT 创建或覆盖 Resolution。不同请求身份即使具有匹配的 digest，也 MUST NOT 仅凭 digest 就被认定为同一逻辑请求。

已持久化的 Resolution 是不可变决议记录。其 `outcome` MUST 保留实际决议结果，并使用明确值 `ACCEPTED`、`REJECTED`、`SUPERSEDED` 和 `UNRESOLVED`；拒绝及未解决结果 MUST 保持独立可寻址、可审计，不得丢弃或表示为成功决议。其生命周期 MUST 区分已记录的最终决议与后续取代状态。后续决议 MUST 创建新的 `resolution_id` 和 `ResolutionRef`，适用时显式记录 `supersedes_resolution_ref`。取代 MUST NOT 改写前序记录的原始 outcome、digest、授权引用或决议内容。被拒绝、已取代或未解决的 Resolution MUST NOT 被静默升级为 `ACCEPTED`；重新考虑必须创建新的授权 Resolution 和新的不可变记录。生命周期历史 MUST 仅追加并可审计。

`AuthorizationDecisionRef` 是由授权权威独立签发的授权决议身份。Resolution MUST 保留授权其决议的精确 `AuthorizationDecisionRef`；`AuthorizationDecisionRef` MUST NOT 从 `ResolutionRef` 推断、由其替代，或被视为与其相同。任一引用都不能证明另一引用有效。授权校验 MUST 独立确认该授权适用于精确 Actor、操作、目标、Scope 和决策意图。

用于 Fact 准入的每个 V3 Attestation MUST 绑定其所证明的精确不可变 `ResolutionRef`，同时绑定精确支持性 EvidenceLink refs、适用 Scope、不可变 Attestation Method 标识及版本、获授权的 Attestor 和精确 `AuthorizationDecisionRef`。Attestation MUST NOT 仅绑定请求身份、幂等键、digest、可变 Claim 状态或未明确指定的 Resolution。Resolution outcome 发生变化或创建替代决议时，必须创建单独绑定的新 V3 Attestation。仅有 `ACCEPTED` outcome MUST NOT 推定 V3 Attestation 已存在或 Fact 准入已经成功。

提交前 `expected_revision` 仍然是目标 Fact 聚合的并发条件，并 MUST 在提交时针对当前 `aggregate_revision` 验证。`ResolutionRef`、`resolution_id`、`request_identity`、`idempotency_key`、规范 digest 和新生成的 `FactRevision` 均 MUST NOT 替代或推进该提交前条件。新生成的 `FactRevision` 始终仅是成功 Fact 变更的结果身份。Resolution 持久化、独立授权校验、V3 Attestation 绑定及 Fact 准入 MUST 保持既定原子性；事务失败 MUST NOT 留下看似成功的部分准入或无效的 Resolution-to-Attestation 绑定。

**A2-1 Fact 聚合首次创建与 CAS 契约。** 稳定的 `FactRef` 独立标识 Fact 聚合，不依赖其不可变 `FactRevision` 记录。尚不存在的 Fact 聚合 MUST 以聚合记录不存在的方式表示；MUST NOT 要求预先创建显式占位记录，也 MUST NOT 将 revision-zero 聚合记录视为已经存在的 Fact。仅在首次创建仲裁中，聚合不存在 MUST 具有唯一逻辑修订值 `0`。首次提交 MUST 携带 `expected_revision = 0`，并由权威单写者仲裁边界针对该不存在状态执行 CAS。首次成功事务 MUST 在 `aggregate_revision = 1` 下原子创建 Fact 聚合、设置其初始生命周期状态及当前不可变 `FactRevisionRef`，并持久化首个不可变 `FactRevision`。聚合创建与首个 FactRevision 创建 MUST 位于同一事务中；二者均不得独立成为规范记录。同一 `FactRef` 的并发首次创建请求 MUST 由权威单写者仲裁边界串行化，且恰好只有一个请求 MAY 成功。其他竞争请求 MUST 收到可审计的 stale-write/conflict rejection，不得覆盖、重复创建或替换胜出请求的聚合及首个修订。相同 `FactRef` MUST NOT 标识多个独立创建的聚合。相同请求身份、幂等键及规范 digest 的重试 MUST 返回原始已提交结果，包括原始 FactRef、首个 FactRevisionRef 和聚合修订，不得重复执行变更。使用不同规范 digest 重用相同请求身份或幂等键 MUST 按既有 Resolution 幂等规则作为可审计的 conflicting-digest conflict 拒绝。如果首次提交确认不确定，重试 MUST 使用相同请求身份、幂等键和规范 digest；权威写入方 MUST 判定原始提交结果：若已经提交，则返回原始结果；若尚未提交，则执行原始首次创建操作。不确定的提交确认 MUST NOT 授权创建第二个聚合或第二个首个 FactRevision。任何 CAS、校验、授权、身份或 digest 检查失败 MUST 产生零部分写入，包括不得留下占位聚合、孤立 FactRevision、提前推进的聚合修订或提前可见的 Fact。

| 记录 | 独立身份及字段归属 | 生命周期 |
|---|---|---|
| Claim / ClaimRevision | 稳定 claim_id/ClaimRef；每个不可变 ClaimRevision 拥有独立修订身份、父修订引用、命题、认知状态、有效时间、精确 Evidence/Provenance 引用及 Scope | Claim 身份持续存在；修订不可变。未验证、有争议、已取代、被拒绝是认知/修订状态，不构成 Fact 准入。 |
| Fact / FactRevision | 独立稳定 FactRef；不可变 FactRevision 绑定精确 ClaimRevisionRef、EvidenceLink 引用、Provenance 引用、Scope、Attestor、Method/Version 和 AuthorizationDecisionRef | Fact 生命周期状态唯一归属于可变 Fact 聚合，绝不归属于不可变 FactRevision。聚合 MUST 持久化且仅允许 `ACTIVE`、`UNSUPPORTED`、`REASSESSMENT_REQUIRED`、`INVALIDATED` 四种 `lifecycle_state`，单调递增的 `aggregate_revision`，以及单独保存的当前不可变 `current_fact_revision_ref`。每次聚合变更 MUST 递增 `aggregate_revision`。CAS MUST 以 `expected_revision` 对应当前 `aggregate_revision`；MUST NOT 使用 FactRevisionRef 作为 CAS token。`INVALIDATED` 必须经过独立明确的治理决定。可见性 MUST 仅以权威 Fact 聚合为唯一依据，并携带 fencing generation。读取方和投影 MUST 验证当前聚合修订及 fencing generation；无法验证、无法确认新鲜度或顺序时 MUST fail-closed。任何支持资格丧失的来源可用性转换一经提交，所有可能受影响的 Fact MUST 立即激活可见性保护。只有基于最新已提交来源可用状态完成全部受影响 EvidenceLink 与 Fact 支撑状态的全量重算，并将聚合及可见性状态原子提交后，才可解除保护。新增支撑 MUST NOT 自动使 `UNSUPPORTED` 恢复为 `ACTIVE`；必须先进入 `REASSESSMENT_REQUIRED`，再完成重新评估、独立授权、有效 V3 Attestation 和成功的聚合 CAS，方可恢复 `ACTIVE`。陈旧或竞争状态转换 MUST 被拒绝并记录审计。 | 独立治理的已采信断言，不是客观真理标志；仅独立、有效且角色为 supporting 的 EvidenceLink 计入支撑；contradicting（反驳型）和 contextual（上下文型）关联 MUST NOT 计入。此类支撑全部丧失时按确定性撤回规则改变可见性/状态。A2-4 中，独立有效支撑 EvidenceLink MUST 满足 `EvidenceLink.lifecycle_state = ACTIVE`、角色为 `supporting`，并引用 `availability_state = ACTIVE` 的来源级 Evidence。独立性按来源级成对判定：只有引用不同 `evidence_id` 且不同、可验证的 `source_identity` 的链接才可互相计为独立支撑；引用同一 Evidence 或具有相同 `source_identity` 的链接 MUST NOT 互相计为独立支撑。 |
| Evidence（来源级） | evidence_id、evidence_kind、source_ref、source_identity、source_version_identity、payload_ref/locator、observed_at、recorded_at、collector_ref、integrity_digest、source_reliability_ref、scope_refs、issuer（`evidence_kind=attestation` 时必填）、artifact_digest（`evidence_kind=attestation` 时必填） | 来源身份和来源版本身份是独立规范化引用。每次来源侧可用性转换至 `RESTRICTED`、`EXPIRED`、`FORGOTTEN`、`EXTERNAL_UNAVAILABLE` 或 `RETRACTED`，MUST 在 Evidence 记录本体上持久化权威当前可用状态及元数据，并向所有引用该来源的有效 EvidenceLink 触发正向传播；仅 `RETRACTED` 状态不可逆。 |
| EvidenceLink（关联级） | 唯一 evidence_link_id、精确 evidence_ref、精确目标修订引用、支持/反驳/限定（qualifying）/上下文/仅上下文（context_only）角色、可选 assessment_ref、created_at | 独立 active/retracted/invalidated 关联生命周期，并记录 ended_at/reason。EvidenceLink 失效或撤回 MUST NOT 回写、改变或以其他方式篡改原始 Evidence 记录本体。正向传播仅更新 EvidenceLink 记录状态。 |
| Provenance（因果级） | provenance_id、target_ref、直接 source_edges、derivation_kind、method_ref/version、derived_at、input_digest_refs、parent_provenance_refs、不完整时的 unavailable_reason | 不可变派生记录。新派生创建新的 Provenance 记录；绝不改写既有血缘。 |

五类记录拥有不同身份、字段归属和生命周期。引用必须绑定精确不可变修订；Evidence 是来源材料，EvidenceLink 是绑定目标的关联，Provenance 记录派生过程，不代表证据强度或授权。

**CandidateEnvelope 适用范围与强制准入契约（规范性要求）。** CandidateEnvelope MUST 仅约束候选领域内容准入，即首次将新的 Fact、Claim 或 Evidence 候选写入 canonical store。MUST NOT 将其解释为覆盖既有已准入规范内容的生命周期转换、Evidence 源侧撤回、EvidenceLink 失效传播、Fact 支持重评、Fact 恢复、可见性恢复、迁移或历史重放。对于候选领域内容准入，CandidateEnvelope MUST 按候选类型校验通用 Schema、身份、来源链、完整性、精确引用及适用策略门禁。Fact 专属的 Resolution 和 V3 Attestation 要求仅适用于 Fact 候选，具体区分如下。仅有 ACCEPTED Resolution MUST NOT 授权 Fact 准入。准入校验、授权验证、幂等身份与 Digest 冲突检查及规范持久化 MUST 在同一原子事务中执行。任何校验失败 MUST 整体拒绝，不得产生部分规范记录或悬空绑定。

**按候选类型区分的准入要求（规范性）。** 所有候选类型 MUST 通过适用于其类型的 CandidateEnvelope 通用门禁：已声明且受支持的 Schema、必填字段及类型、来源与来源链身份/完整性验证、该类型所需的精确引用和绑定、完整性，以及适用的准入策略授权。(1) **Fact 候选：** MUST 满足 Phase-1 CandidateEnvelope 契约的全部六项硬拒绝条件；明确授权且绑定精确 ClaimRevisionRef 与 FactRef 的 `ACCEPTED` Resolution，以及独立 V3 Attestation（包括精确 Method identifier/version、Scope、获授权 Attestor、支持性 EvidenceLink 引用和可独立验证的 AuthorizationDecisionRef）均为 Fact 准入的专属强制条件。(2) **Claim 候选：** 作为未经验证的命题准入；MUST 满足通用 Schema、身份、来源链、完整性及策略门禁，但 MUST NOT 被提前要求提供 Fact 专属的 `ACCEPTED` Resolution 或 V3 Attestation。(3) **Evidence 候选：** 作为来源级对象准入；MUST 满足来源身份、来源完整性、Schema、完整性及策略准入门禁，但 MUST NOT 被要求提供 Fact 专属的 `ACCEPTED` Resolution 或 V3 Attestation。

**Bug-03 操作边界与独立校验路径（规范性要求）。** 以下六类操作是不同的领域操作，MUST 分别遵循各自的授权与校验路径：

1. **Fact 准入：** 首次写入新的 Fact 候选 MUST 使用 CandidateEnvelope、明确授权的 ACCEPTED Resolution、独立 V3 Attestation、精确 supporting EvidenceLink 引用、Schema 校验和原子准入。全部准入校验成功之前 MUST NOT 使规范记录可见。
2. **Evidence 源侧支持资格丧失可用性转换：** MUST 要求获授权的来源可用性转换决定。其单一原子写集合 MUST 包含来源 Evidence 权威可用状态及元数据、fail-closed 保护标记、持久化传播意图/工作记录及源侧幂等记录。上述写入 MUST 具有相同原子提交/回滚边界，且 MUST NOT 包含下游 EvidenceLink 或 Fact 聚合写入。
3. **EvidenceLink 失效传播：** MUST 以已经提交的源侧 Evidence 撤回事实为前提。每个受影响 Fact 聚合 MUST 通过各自独立持久事务处理；每个单 Fact 事务 MUST 原子包含该 Fact 的全部受影响 EvidenceLink INVALIDATED 转换、Fact 聚合/修订状态、对应可见性/fencing 状态及聚合级审计/幂等记录。任一写入失败 MUST 回滚该 Fact 的整个传播单元，不得提交部分子集；不同 Fact 聚合之间 MUST NOT 使用全局事务。此操作 MUST NOT 要求新的 Fact 准入 Attestation 或 Resolution。
4. **Fact 支持重评：** MUST 要求已完成且权威的重评结果、该操作所需的独立授权及有效 V3 Attestation，并对当前 aggregate_revision 执行 CAS。CAS 陈旧 MUST 拒绝转换，不得发布状态或可见性变更。
5. **Fact 恢复与可见性恢复：** MUST 要求重评完成、所需授权、有效 V3 Attestation，以及针对当前 aggregate_revision 的成功 CAS。完整授权聚合转换成功提交之前 MUST NOT 恢复可见性。仅新增 supporting Evidence MUST NOT 使 UNSUPPORTED Fact 自动恢复为 ACTIVE。
6. **迁移与历史重放：** MUST 校验既有已提交记录的完整性和 Provenance，执行适用的 Schema 准入校验，并实施幂等重放。不得仅因记录正在迁移或重放，就将其视为新的候选领域内容准入。任何新引入的候选内容仍 MUST 独立满足 Fact 准入要求。

**强制操作分离与失败安全不变量。** 除首次候选领域内容准入之外的所有操作，MUST NOT 仅因缺少新的 Fact 准入 Attestation 或 Resolution 而被拒绝，也 MUST NOT 被认定为绕过强制 CandidateEnvelope 准入。上述操作 MUST 由其自身的操作级授权证据及校验路径约束。全部六类操作 MUST 幂等；凡修改可变权威状态，MUST 受 CAS 保护；每项操作 MUST 在其明确定义的事务单元内保持原子性，且该单元内部零部分写入；失败时 MUST fail-closed，并保留持久审计记录。对于撤回传播，事务单元严格限定为一个受影响 Fact 聚合；不同 Fact 聚合 MUST 通过持久化 pending 工作及幂等恢复分别完成，绝不得使用全局跨聚合事务。EvidenceLink 传播 MUST 通过独立持久事务保持可恢复性，同时持续维持源侧撤回保护。任何操作 MUST NOT 静默恢复已撤回 Evidence、发布陈旧聚合状态或提前恢复 Fact 可见性。

**Bug-03 既有实现隔离规范（规范性要求）。** 本契约冻结的是权威领域语义，而不是任何既有实现表示的权威性。现有遗留结构，包括 `Evidence.role`、`EvidenceRole`、内嵌或持有初始修订的 `Fact` 结构，以及直接持有 `EvidenceRef` 值的 `FactRevision` 字段，均属于遗留、非权威表示，MUST 仅作为 migration-only 历史数据处理。这些遗留字段和结构 MUST NOT 作为支持计数、support-eligibility-loss 重算、Evidence 撤回传播或 Fact 准入的权威输入。在实现授权之前，必须通过明确记录的兼容边界将其隔离，或迁移至权威 Evidence/EvidenceLink 与可变 Fact/不可变 FactRevision 模型。任何兼容边界 MUST 阻止遗留字段和结构影响权威判定、派生支持状态或可见性。仅仅保留、读取、反序列化或暴露遗留值 MUST NOT 使其获得领域权威性。 **既有 ProvenanceGraph 兼容边界（规范性要求）。** 现有 `ProvenanceGraph` 将 `parent_provenance_refs` 作为唯一派生边来源、不将遗留 `source_refs` 解释为谱系，并容忍悬空/不可解析引用以等待后续注册解析的行为，均属于遗留且非权威行为。MUST NOT 将其用作权威 DAG 校验结果或环检测结果，且 MUST NOT 据此授权权威 Provenance 写入。权威判定 MUST 在权威写入边界完成：解析并合并 `parent_provenance_refs` 与 `source_edges` 为一张统一有向图，在该合并图上执行环检测，并对不可解析、未声明或越界引用 fail-closed。校验及其对应写入 MUST 在同一原子事务中完成，且 MUST 实现零部分写入。在实现阶段获得明确授权并采用符合本契约的实现之前，现有遗留行为 MUST 通过明确记录的兼容边界隔离，MUST NOT 影响权威校验、写入或可见性。

**Bug-03 持久化契约范围边界（规范性要求）。** 本 PR 对领域级权威持久化端口义务作出规范性定义并予以闭合：权威记录归属；事务单元边界及完整参与者；精确的全有或全无写集；聚合 CAS 与 fencing；持久幂等；提交/确认状态；以及恢复、重放和失败不变量。上述领域级义务属于本 PR 的闭合范围，MUST NOT 延期至后续交付物。本 PR 不对现有存储接口、适配器或后端的具体行为作符合性声明，包括 `phase-1-storage-trait-contract.md`、`phase-1-sqlite-adapter-contract.md`、`10-storage-consistency/**` 或 `crates/memory-storage/**`。仅具体存储/后端契约、适配器实现，以及实际后端/适配器符合性认证属于单独授权的后续交付物。后续交付物 MUST 实现并证明符合本 PR 已冻结的领域级义务，MUST NOT 重新定义、削弱或延期这些义务。在实际后端及适配器通过规定的符合性验证之前，实现 MUST NOT 声称现有存储接口或后端已满足本领域契约冻结的原子性、持久性或恢复保证。
**Bug-03 权威持久化端口要求（领域级规范义务）。**

本节仅闭合领域级持久化端口语义，规定任何权威端口 MUST 满足的义务及符合性证据；不定义具体数据库、存储引擎、分布式事务技术或适配器实现。以下每一项 MUST 均为规范性要求。

1. **权威记录与唯一写入归属。** Resolution 是权威准入决策记录，且每条记录恰有一个 Resolution-authority 写入方。AuthorizationDecisionRef MUST 不可变，并解析到恰有一个 authorization-authority 写入方的权威授权决策记录。V3 Attestation 是独立权威证明记录，恰由一个获授权的 Attestation 签发方/写入方写入。可变 Fact 聚合（包括 aggregate_revision、生命周期状态和当前 FactRevisionRef）按每个 FactRef 恰有一个串行化写入方。FactRevision 不可变且仅追加；只有该 Fact 聚合的授权写入方可以追加修订，任何写入方 MUST NOT 更新或删除既有修订。每个 EvidenceRef 的来源身份、可用状态和撤回元数据恰有一个 Evidence/source-authority 写入方。每个 EvidenceLink 生命周期针对其目标聚合恰有一个串行化 association/Fact-domain 写入方。可见性和 fencing generation 恰有一个权威 visibility/fencing 发布方；缓存、索引和投影绝非权威写入方。每条幂等记录在端口边界恰有一个 request-identity 所有者。上述归属 MUST 实际强制执行；同一记录的竞争权威写入方 MUST NOT 被接受。

2. **完整事务参与者。** 每个领域事务 MUST 纳入所有为验证而读取状态或被操作改变状态的权威记录及其权威方，并纳入持久化提交/幂等元数据。Fact 准入参与者：Resolution；通过 AuthorizationDecisionRef 解析的权威授权决策；V3 Attestation；目标 Fact 聚合；新建不可变 FactRevision；幂等记录。Fact 准入还 MUST 纳入并验证完整的权威支撑读取集：由 ClaimRevisionRef 标识的精确被引用 ClaimRevision；每条精确支撑 EvidenceLink 记录及其权威生命周期状态；以及每条支撑来源 Evidence 记录及其权威当前 availability_state。即使这些记录不被修改，它们仍是事务参与者。端口 MUST 解析并固定精确的修订及支撑记录身份；MUST NOT 替换为更新的 ClaimRevision、不同的 EvidenceLink、缓存的生命周期数据或陈旧的 Evidence 可用状态快照。源侧支持资格丧失可用性转换参与者：来源 Evidence 权威可用状态及元数据；源侧 fail-closed 保护状态；持久化传播意图/工作记录；源侧幂等记录。单 Fact 下游传播参与者（每个受影响 FactRef 各自一个独立事务）：该 Fact 的完整受影响 EvidenceLink 集合；该 Fact 聚合及修订状态；对应可见性/fencing 状态；持久化的聚合级审计/幂等记录。不同 Fact 聚合 MUST NOT 成为同一个下游传播事务的参与者。重评估/恢复参与者：重评估结果；所需授权决策及 V3 Attestation；目标 Fact 聚合及其 CAS 修订；可见性/fencing 状态；幂等记录。端口 MUST 为完整受影响 Fact 集合持久化待处理传播工作：在 Phase 1 中该集合于源侧提交前依据最新已提交权威状态确定，而在 Phase 2+ 信念修正撤回草案（`02-domain-model/belief-revision-and-evidence-retraction-protocol.md` §3；信息性草案，待 Owner B/D 批准并晋升为规范性文档后生效）中，提议在严格保持阶段一四组件写集边界的前提下，以 `RetractEvent(evidence_id, retraction_epoch)` Outbox 记录及针对 `retraction_epoch` 及之前线性化的全部 Fact 的水位门控完整发现取代提交前枚举；随后每个单 Fact 传播事务 MUST 确定且纳入该 Fact 的完整参与者集合。任何单 Fact 事务中的必需参与者缺失、不可用、无法验证或未加入事务，均使该 Fact 单元无效；端口 MUST 拒绝该单元且 MUST NOT 提交该 Fact 单元的任何子集。不同 Fact 聚合不得成为同一个下游事务的参与者。

3. **精确的全有或全无写集。** 以下为完整最低写集；实现改变的任何其他权威记录 MUST 一并加入同一原子提交。
   - **(a) Fact 准入：** Resolution + AuthorizationDecisionRef 及其解析出的权威授权决策 + V3 Attestation + Fact 聚合初始创建或 aggregate_revision 推进及当前修订指针 + 新的不可变 FactRevision + 包含 request identity、canonical digest 和结果的持久幂等记录。以上 MUST 全有或全无地提交。
   - **(b) 来源撤回原子提交：** 来源 Evidence 撤回元数据 + 源侧保护标记及 fail-closed 判定位 + 标识待处理受影响 Fact 工作的持久化传播意图/工作记录 + 包含 request identity 和结果的源侧持久幂等记录。该精确源侧写集 MUST 原子提交，MUST NOT 纳入任何下游 EvidenceLink、Fact 或 Claim 聚合行。源侧提交成功 MUST 立即激活读取路径保护，并 MUST 允许下游传播保持 pending。**(c) 单 Fact 下游传播原子提交：** 对恰好一个受影响 Fact 聚合，包含该 Fact 的完整受影响 EvidenceLink 集合 + 该 Fact 聚合/修订状态 + 对应可见性/fencing 状态 + 持久化的聚合级审计/幂等记录。该单 Fact 写集 MUST 全有或全无；任何校验或写入失败 MUST 回滚整个单元，MUST NOT 提交该 Fact 传播的部分子集。每个受影响 Fact MUST 在其自身独立持久事务中处理。当同一 Evidence 影响多个 Fact 时，不同聚合之间的完成 MUST 由持久化传播意图/待处理工作记录及幂等崩溃恢复驱动，而非单一全局跨聚合事务。下游参与者不可用时，该 Fact 的工作 MUST 保持 pending 并重试；MUST NOT 阻止源侧提交，也 MUST NOT 回滚其他 Fact 聚合已完成的事务单元。
   - **(d) 重评估/恢复：** 权威重评估结果 + 所需授权决策及 V3 Attestation + Fact 聚合 CAS 转换（包括 aggregate_revision 推进和当前修订引用）+ 可见性恢复及对应 fencing generation + 包含 request identity、canonical digest 和结果的持久幂等记录。若重评估产生新的不可变 FactRevision，该修订 MUST 同样加入此写集。以上 MUST 全有或全无地提交；成功完成聚合 CAS 和完整写集提交之前 MUST NOT 恢复可见性。

4. **CAS 与隔离。** expected_revision MUST 与当前权威 aggregate_revision 比较，且相应聚合变更 MUST 在同一可串行化隔离域/原子提交中完成。验证、读取当前修订、CAS 决策及适用写集的全部写入，相对于竞争写入方 MUST 不可分割；在该隔离域之外先检查后写入属于禁止的 TOCTOU 竞态。同一 FactRef 的并发写入方 MUST 由唯一聚合写入方串行仲裁。陈旧 expected_revision MUST 被拒绝，且 MUST NOT 发布状态或可见性变更；重试 MUST 重新加载最新已提交输入并重新计算完整决策/写集。

**Fact 准入与并发来源可用性丧失之间的隔离（规范性要求）。** Fact 准入 MUST 对所有纳入事务的支撑 Evidence 和 EvidenceLink 状态实施可串行化隔离，或通过版本化读取验证与 CAS 实现等效隔离，并持续至准入提交点。任何支撑 Evidence 从 ACTIVE 转为 RESTRICTED、EXPIRED、FORGOTTEN、EXTERNAL_UNAVAILABLE 或 RETRACTED 的来源侧转换，MUST 与读取了转换前状态的准入发生冲突或串行化。如果可用性丧失先提交，准入 MUST 重新读取/验证权威当前 availability_state 和 EvidenceLink 生命周期；当任何支撑不再具备资格时，MUST 中止并 fail-closed。如果准入先于可用性丧失提交，且提交时所有纳入的支撑均为权威且符合资格，则后续可用性丧失事务 MUST 串行化在准入之后，其持久化传播意图 MUST 包含新准入的 Fact，以激活 fail-closed 保护并完成下游重算。任何交错执行都 MUST NOT 提交支撑资格在其串行化点已陈旧的准入 Fact；陈旧的版本/读取集验证 MUST 中止，而不得发布。

5. **持久幂等性。** 每个操作 MUST 具有稳定 request identity、canonical payload digest 和持久化结果记录。幂等记录 MUST 与业务写集在同一原子事务中提交。崩溃或确认丢失后，使用相同 request identity 和 digest 重试 MUST 返回原已提交结果，不得重复状态转换或副作用。同一 request identity 配以不同 digest MUST 被作为可审计冲突拒绝，且 MUST NOT 改变业务状态。操作已确认提交但幂等记录不存在，即构成符合性失败。

6. **持久 fencing。** Fencing generation MUST 持久化、单调递增，并绑定权威聚合修订及可见性发布。即使发生重启、回滚恢复、故障切换或工作者替换，generation 也 MUST NOT 重用或递减。每条可能暴露 Fact 的读取、查询、缓存、索引、导出及投影路径 MUST 验证当前权威 generation 和聚合修订；缺失、陈旧、无法验证或乱序的 fencing MUST fail-closed。陈旧工作者或投影 MUST NOT 清除更新的保护或发布可见性。

7. **提交与确认状态。** 端口 MUST 对外持久地区分以下三种有意义的状态。**NOT_COMMITTED（未提交）：** 不存在权威提交记录，完整写集没有任何已提交效果；MUST 报告拒绝/未提交，并允许使用相同 request identity 重试。**COMMITTED_UNPUBLISHED（已提交未发布）：** 完整写集及提交/幂等记录已持久原子提交，但发布/对账或下游 fencing 确认尚未完成；MUST 报告已接受/待处理，MUST NOT 表示为完全可见或已对账，所有受影响读取 MUST 保持 fail-closed。**FULLY_RECONCILED（已完全对账）：** 已对提交写集完成对账，当前 fencing generation 已持久发布并验证，且所有必需读取路径保护均已生效；只有此时才可报告完成成功，并允许领域生命周期所许可的可见性。提交后确认丢失 MUST 通过读取持久幂等/提交记录解决，绝不能猜测或发起第二个逻辑操作。

8. **恢复与重放边界。** 恢复 MUST 对先前工作者执行 fencing，从最新已提交的权威 Evidence、EvidenceLink、Fact 聚合、授权、Attestation 和 fencing 状态加载数据，重新计算完整受影响 Fact 聚合集合，然后将每个 Fact 聚合作为独立的完整原子传播单元重新计算并重放。跨聚合完成 MUST 通过持久化 pending 意图/工作记录及幂等的单 Fact 恢复推进，不得使用全局事务。恢复 MUST NOT 信任、续用或视为权威的任何可能部分完成的中间标记、缓存计算、投影或未提交进度游标。恢复和事件重放 MUST 在原 request/event identity 及 canonical digest 下保持幂等。完整适用写集提交并完全对账前，MUST 保持 fail-closed 保护。重放已提交操作 MUST 返回记录结果，且 MUST NOT 重复创建修订、状态转换、审计副作用或外部副作用。

9. **每个写入边界的确定性失败行为。** 原子提交点之前，任一适用事务的参与者读取、验证、纳入事务或写入失败（包括引用缺失、授权/Attestation 失败、digest 冲突、CAS 冲突、参与者不可用、约束违反或进程崩溃），均 MUST 拒绝并回滚该事务的整个未提交写集；该单元内不得有任何参与者部分提交或变为可见。对于 (a)，Resolution、授权决策、Attestation、Fact 聚合创建/CAS、FactRevision 追加或幂等持久化任一环节失败，均 MUST 不留下已准入 Fact 或部分修订。对于 (b)，来源撤回元数据、源侧保护、传播意图/工作持久化或源侧幂等持久化任一环节失败，均 MUST 使整个源侧写集保持未提交。对于 (c)，任一受影响 EvidenceLink、Fact 聚合/CAS、可见性/fencing 或单 Fact 审计/幂等写入失败，MUST 回滚该 Fact 聚合的完整传播单元；MUST NOT 提交该聚合的任何部分子集。此类失败 MUST 使该 Fact 保持受保护且其持久化传播工作保持 pending，但 MUST NOT 回滚其他 Fact 聚合已提交的事务单元。跨聚合完成 MUST 通过持久化意图和幂等的单 Fact 重放恢复，而非全局事务。若源侧或单 Fact 原子单元已提交但发布/协调中断，其状态 MUST 为 COMMITTED_UNPUBLISHED，fail-closed 保护 MUST 持续有效，且 pending-recovery MUST 持久保留，直至该单元完全协调。对于 (d) 重评估/恢复，重评估结果、授权、Attestation、聚合 CAS、适用时的 FactRevision 追加、可见性/fencing 恢复或幂等持久化任一环节失败，均 MUST 保持 Fact 不可见，且 MUST NOT 发布部分恢复；若已持久提交但尚未对账，MUST 保持 COMMITTED_UNPUBLISHED 和 fail-closed。每个边界的结果 MUST 由持久提交记录确定：提交前失败即回滚/拒绝；提交后未对账即 pending-recovery/fail-closed；只有完全对账的提交才允许完成和恢复可见性。超时、本地进程标志或尽力补偿 MUST NOT 替代此规则。

10. **适配器符合性。** 每个后端和适配器 MUST 通过针对上述每个完整写集、并发 CAS 仲裁、重复及冲突重试、持久 fencing、确认丢失、重启/重放，以及每个参与者写入和发布边界之前/期间/之后的崩溃注入符合性测试。测试 MUST 验证权威写入零部分提交、无提前可见性、fencing 单调、幂等结果精确，以及从最新已提交状态确定性恢复。针对实际适配器/后端配置通过这些测试之前，该实现 MUST NOT 声称符合本契约，也 MUST NOT 声称具备本契约要求的原子性、持久性或崩溃安全保证。适配器符合性测试还 MUST 包含确定性并发测试，覆盖两种可串行化顺序：(1) Fact 准入先于支撑 Evidence 可用性丧失转换提交，此后该转换的持久化传播工作 MUST 包含并保护已准入 Fact；(2) 可用性丧失转换先于 Fact 准入提交，此时准入 MUST 观察到不符合资格的权威状态并中止/fail-closed。该测试还 MUST 强制执行重叠并发，并证明版本/读取集冲突检测能够阻止任何基于陈旧支撑状态的准入提交。

**范围与闭合声明（规范性要求）。** 本 PR 在领域规范层面闭合 Bug-03：定义权威持久化端口必须满足的语义义务、完整领域写集、失败/确认行为及客观适配器符合性条件。本 PR 不实现、不选择，也不认证任何具体后端、数据库、存储适配器或分布式事务机制。在某个实现通过上述符合性验证之前，该实现 MUST NOT 声称满足本契约的原子性、持久性、fencing 或崩溃安全保证。本领域级闭合不削弱或取代任何既有领域不变量；它仅明确持久化端口义务，同时保留已单独界定的实现与存储契约工作范围。

## 跨 Owner 权威边界（Owner B / Owner D / Owner I）

本澄清用于闭环 PR #2938 的跨 Owner 权威边界审查意见（Issue #3107），不削弱 Owner B 已确立的任何领域模型语义或领域级持久化端口义务：

- **Owner B（领域模型架构师）：** 保留对领域实体、关系、领域身份/状态语义、来源链直接因果 DAG、Claim 与 Fact 准入语义、Evidence 与 EvidenceLink 角色归属、CandidateEnvelope 候选类型区分、遗留表示隔离，以及 PR #2938 已闭环的 B 侧领域级持久化端口输入义务（记录归属、写集原子性、CAS、持久化幂等、提交/确认状态区分与恢复/重放不变量）的既有规范权威。具体后端实现与适配器符合性认证仍为独立授权的后续交付项。
- **Owner D（Memory Brain 架构师）：** 对 D 域归属的规范记忆生命周期执行、Forget 执行、逻辑 Fence 与 Cursor 语义以及可见性发布门禁（`03-memory-brain/**`）保留唯一决策权威。
- **Owner I（安全与治理架构师）：** 对身份认证、授权（`AuthorizationDecisionRef` 签发与策略评估）、`PermissionEpoch`、撤销以及保留/全局 Forget 策略治理（`09-security-governance/**`）保留唯一决策权威。持久化层校验或存储 `AuthorizationDecisionRef` 绝不转移或伪造 Owner I 授权权威。
- **跨 Owner 物理一致性层（`10-storage-consistency/**`）：** `10-storage-consistency/**` 为跨 Owner 物理一致性与存储执行层（物理事务执行与证据），其机制必须尊重各逻辑 Owner 的独立权威（D 的逻辑 Fence/Cursor、E 的编译器/准入、G 的 ContextVersion/交付、I 的授权/PermissionEpoch/保留策略），绝不替代或转移任何逻辑 Owner 权威。
- **限定范围的批准状态（`PROPOSED / PENDING D/I RATIFICATION`）：** 上述 Owner B 已闭环的领域级义务在 Owner B 领域模型范围内保持既有规范权威。仅严格限定于 Bug-03 A2-4 中跨越 Owner D 或 Owner I 权威边界的跨 Owner 执行与决策部分——具体包括跨越规范存储边界的 D 域 Forget/撤回执行与传播、D 域逻辑栅栏（fencing）代次生成与可见性发布门禁，以及 I 域授权、撤销与保留策略决策门禁——归类为 **`PROPOSED / PENDING D/I RATIFICATION`**；在记录明确的双边 D/I 批准前，不单方面确立、冻结或替代 Owner D 或 Owner I 规范契约。
