---
document_metadata:
  steward: "Architecture Governance"
  domain: domain-model
  role: design-specification
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "ac90ebc1c31f4f6403de61716901db803fff5c69eac6a9adb9c458eb4e01bc35"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-200/evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: "2026-11-27"
      last_verification_note: "为原本无 front-matter 的镜像补 GOV-DOC-002 分类：仅记录 domain、role、状态与规范源路径（依据正文自述：Status: Core semantics DECIDED）；不主张规范权威，也不证明与源语义对等。补元数据前正文 blob：3afe4718b82f5a95d55f4a21ed73c815bf54f78c。"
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
    source: "02-domain-model/relationships-and-provenance.md"
    en: "docs/en/02-domain-model/relationships-and-provenance.md"
    zh-CN: null
---
# 关系与来源链模型

- 文档 ID：DOMAIN-REL-PROV-001
- 版本：1.0
- 源规范：[规范性原文](../../../02-domain-model/relationships-and-provenance.md)
- 源版本： 552f1fbf582f75ac3ec33ee41dbe8a268a3a6c58
- 对应英文：[Relationships and Provenance Model](../../en/02-domain-model/relationships-and-provenance.md)
- 状态：核心语义、两层 SemVer 关系词表、GRADE `EvidenceStrengthTier` 正交性与精确非概率血缘压缩为 DECIDED（Phase 1 / `COG-20261209-02`）；完整规范图表示/持久化/遍历为 OPEN（Phase 2）
- Owner：Memory Domain Model；Evidence & Provenance 和 Entity/Relationship Manager 负责执行契约
- 关联不变量与约束：`I-01`、`I-05`、`I-16`、`I-20`、`I-23`、`I-24`；关联约束 `A2-4`

## 1. 目的与边界

本文定义类型化关联，并说明被保留的声明来自哪里。它支持检查、质疑、重新推导、修正和治理，同时避免将来源材料与派生解释混为一谈。

Domain Model 拥有语义、基数和不变量。Entity & Relationship Manager 是唯一权威身份解析与关系一致性边界，MUST 执行 Entity Identity Resolution and Lifecycle Contract（EIRLC）：外部身份唯一键为 `(identity_namespace, scope_ref, normalized_external_key, normalization_profile_version)`；`entity_id` 是不可变且永不复用的代理键，不得从外部标识符推导；同键且 profile 等价时的内容冲突必须隔离并等待授权处置，禁止自动合并；不同 profile 版本不可比较，MUST NOT 合并或覆盖；等价性无法判定时必须 fail-closed 并留审计。Entity 生命周期为 `active → merged | split | retired`；merge/split MUST 原子写入 successor 映射及迁移后的引用，由权威单写者仲裁，以 CAS 提交，重试幂等且不得部分迁移。退役标识符再次出现时 MUST 重新执行相同四元组冲突判定，MUST NOT 静默绑定到新 Entity。Entity 写入方 MUST NOT 自行选择合并、隔离或并存结果。Evidence & Provenance Manager 负责记录定位信息和来源链。Compiler 提出链接；Canonical Store 持久化不可变版本；Governance 控制可见性和 Forget 传播。

本文不负责实体解析算法、图引擎选型、Trust 评分、提取模型、排序或物理删除。

## 2. Relation 模型

Relation 是类型化领域引用之间的类型化边。它不是文本共同出现、Embedding 相似度或没有语义限定的链接。

必须定义的语义：
- relation_type：受控且带版本的词汇。
- subject_ref/object_ref：依据关系定义校验的类型化引用。
- directionality：有向、对称或逆向成对。
- qualifiers：结构化角色、模态、环境和来源元数据。
- valid_time：关系成立的可选时间区间。
- epistemic_status：关系的认知状态。
- evidence_refs：历史兼容的裸 `EvidenceRef` 引用列表；在评估语义下为非权威字段——消费方 MUST NOT 仅凭裸 `evidence_refs` 推断支持、反驳、限定或强度；权威结构化关联与评估语义必须经由按 `02-domain-model/relation-evidence-association-and-assessment-contract.md` 精确锁定的 `(evidence_link_ref, assessment_ref)` 对表达。
- scope_refs：适用范围和可见范围。
- lifecycle_state：proposed、active、superseded、retracted。

每个词汇条目都定义稳定的 Type ID/Version、允许的端点类型、逆向/对称语义、自环策略、唯一性约束、必需限定条件、时间语义和 Scope 兼容性。

**DECIDED：** Relation 可以具有时间属性。缺少时间区间不代表永远有效。逆向边必须遵循规范 Relation 定义。

**CANDIDATE：** 仅存储一条规范有向边，并在查询时推导逆向遍历；除非审计/领域语义要求显式逆向记录。

### 2.1 两层 SemVer 治理的关系词表（`COG-20261209-02`）

关系词表 MUST 作为严格的两层 SemVer 版本化命名空间进行治理：

1. **核心内核（Core Kernel：`aimba.core.rel/*`）：** 保留给由 Architecture Governance 治理的领域模型核心关系。破坏性语义或端点变更 MUST 递增 `MAJOR` 版本号。
2. **受控扩展注册表（Controlled Extension Registry：`ext.<org>.<pack>/*`）：** 保留给在受控扩展注册表中登记的组织级与扩展包级关系，具备明确的命名空间归属、声明的端点/限定条件 Schema 及兼容版本范围。

**注册身份、版本兼容性与确定性查找（规范性要求）：**
- 每个已登记关系条目 MUST 携带不可变身份四元组 `(registry_id, namespace, relation_type, semver)`，并采用严格的 `MAJOR.MINOR.PATCH` SemVer 语法；MUST NOT 接受隐式默认版本、无版本别名或通配符版本猜测。
- 兼容性评估 MUST 具备确定性：`MAJOR` 版本不匹配即不兼容；`MINOR` 与 `PATCH` 兼容性 MUST 严格依据已登记契约兼容范围评估。
- 查找 MUST 针对固定的不可变注册表快照确定性解析；禁止非确定性回退或静默命名空间强制转换。
- **Fail-Closed 写入行为：** 任何试图使用未知、未登记、版本不兼容、无法解析或未授权关系类型（无论位于 `aimba.core.rel/*` 还是 `ext.<org>.<pack>/*`）的写入 MUST fail-closed（`FAIL_CLOSED`），返回结构化校验错误并实现零部分写入。

**已登记核心内核关系条目（规范性要求）：**

| `registry_id` | `namespace` | `relation_type` | `semver` | 兼容版本范围 | 方向性与端点约束 | 符号标签（非权威简写） |
|---|---|---|---|---|---|---|
| `aimba.core.rel` | `aimba.core.rel` | `aimba.core.rel/supersedes_retraction` | `1.0.0` | `>=1.0.0, <2.0.0` | 有向（`ReinstatementLink`：后继 `Claim` / `ClaimRevision` -> 不可变 `Retracted` 记录）；非对称；禁止自环；受 `02-domain-model/epistemic-and-temporal-semantics.md` §2.1 约束 | `SUPERSEDES_RETRACTION`（仅作行文/诊断简写；写入路径中裸用无版本 `SUPERSEDES_RETRACTION` MUST 依 `GATE-DOM-02` 执行 fail-closed 拒绝） |

## 3. Relation 基数与生命周期

Relation 通常是多对多。唯一性取决于 Relation Type、Scope 和有效时间重叠情况。端点可以是 Entity、Claim、Event、Memory 或其他已声明对象类型。

- proposed：已提取/提供，但尚未接受为 Active Canonical Relation。
- active：在声明的 Scope 和有效时间内已接受。
- superseded：被后继关系取代；旧关系仍保留历史。
- retracted：由授权主体以明确原因撤回；Evidence/History 仍保留。

依据 Owner Decision `D-1`（`#1159`，`02-domain-model/relation-revision-identity-and-historical-reference-contract.md`），对单一逻辑 `Relation` 的语义更新 MUST 在同一稳定 `RelationRef` 下通过期望版本头指针推进追加新的不可变 `RelationRevision`（`RelationRevisionRef`、`parent_revision_ref`、单调递增 `revision`）——严禁就地修改先前修订，也严禁为常规语义更新生成新的 `RelationRef`。时间重叠的变更必须显式处理冲突（陈旧期望头指针 MUST fail-closed 拒绝）。`MemoryVersion.relation_refs` 对所有状态相关的关系引用 MUST 钉定精确的 `RelationRevisionRef`；明确意图读取裸 `RelationRef` 实时头状态的消费者 MUST 使用独立字段名（如 `current_relation_ref` 或 `live_relation_ref`），严禁重载 `relation_refs`。

**Relation 端点生命周期与引用完整性规范契约。** 任一 active `Relation` 的任一端点发生 merge 或 split 时，所有受影响的 active `Relation` MUST 在单笔原子事务中于其既有 `RelationRef` 链上通过 `parent_revision_ref` 追加新的不可变 `RelationRevision`（`lifecycle_state = superseded`），并 MUST 写入指向替代 `Relation` 记录（一条或多条，`RelationRef` / `RelationRevisionRef`）及后继 `Entity` 端点的显式 successor 引用，其中必须包含无歧义的端点到后继端点映射。旧 `Relation` MUST NOT 继续保持 `active`，也 MUST NOT 通过原地静默改写端点来重定向。当端点 `split` 需要多条后继 `Relation` 记录（1 对 N 拓扑）时，每条替代边作为独立 `RelationRef` 初始化（`revision = 1`、`parent_revision_ref = null`），并显式记录指向被取代 `RelationRevisionRef` 的前驱血缘与映射；该端点拆分多后继转换是与 `02-domain-model/relation-revision-identity-and-historical-reference-contract.md` §§3–4.4 对齐的受控拓扑边界，不放宽单 `RelationRef` 线性修订链对语义更新的约束。每次跨 `RelationRef` 的合并/拆分转换 MUST 在同一原子 CAS 提交中写入不可变 `RelationTopologyTransition` 记录（`transition_id`、`transition_kind`、`predecessor_revision_refs`、`successor_revision_refs`、`endpoint_successor_mapping`、`reason`/`provenance_ref`），与链内 `parent_revision_ref` 严格分离。任一端点 retired 或逻辑删除（不包括物理 Forget）时，所有受影响的 active `Relation` MUST 在既有 `RelationRef` 链上追加 `retracted` `RelationRevision`，并记录原因和转换时间；历史 `RelationRevision` 记录 MUST 保留且可追溯，MUST NOT 物理删除。所有受影响 Relation 转换及后继记录 MUST 由权威单写者仲裁，使用 CAS 提交，重试时保持幂等，并实现零部分写入。若 successor、端点映射、原因或适用边界无法确定或验证，操作 MUST fail-closed，保持权威 Relation 状态不变，并保留可审计的失败记录。这些逻辑生命周期规则与物理 Forget/redaction 边界不同；MUST NOT 从 `retired`、`merged`、`split`、`superseded` 或 `retracted` 推断发生物理 Forget。


## 4. Evidence 模型

Evidence 是用于支持、反驳或限定 Claim/Relation 的来源材料或观察。它包含：
- 稳定的 evidence_id 和 evidence_kind；
- 类型化 source_ref；
- 可选 locator（消息 ID/片段、文档页码、JSON Path、媒体时间范围、环境 Tick/Frame、工具结果路径）；
- 可选的保留摘录/内容引用；
- observed_at 和 recorded_at；
- 收集者身份和可选完整性 Digest；
- Scope 引用和可用状态。

`EvidenceLink.role` 是唯一权威的角色归属字段，用于定义 Evidence 相对于其精确目标修订的角色。角色词汇包括 `supporting`（支持）、`contradicting`（反驳）、`qualifying`（限定）、`contextual`（上下文）和 `context_only`（仅供上下文参考）；其他角色值由 EvidenceLink 角色词汇统一治理（其中 `qualifying` 显式限定 Claim/Relation 修订而不隐含或触发 `supporting` 推断）。Evidence 本身 MUST NOT 拥有 evidential role 字段。

历史 `Evidence.evidential_role` 值仅可作为迁移线索，不得视为权威角色。如果历史值无法唯一映射到具体的 EvidenceLink 及其精确目标修订，迁移后的角色 MUST 标记为 `UNKNOWN`；不得推断为支持。

一条 Evidence 可以通过不同的 EvidenceLink 关联多个 Claim。每条 EvidenceLink 独立记录适用于其精确目标的角色；不得从 Evidence 记录本身推断角色或强度。

**DECIDED（Owner 裁决 D-2，`#1160`）：** `evidence_kind=attestation` 表示在 Brain 治理之外由外部签发或捕获的证明制品，携带 `issuer` 与 `artifact_digest`，与 Brain 派生的 `Fact`/`FactRevision` 严格区分。在同一已声明的 `normalization_profile_version` 下，同一外部证明制品被捕获为 `Evidence` 时 MUST 按完整三元组 `CanonicalSourceIdentity = ("external-attestation:" + canonical_issuer_id, canonical_artifact_digest, normalization_profile_version)`（由输入 `(issuer, artifact_digest)` 依 `02-domain-model/core-entities.md` §8 经 `CanonicalSourceIdentity` 规范化得出，其中 Owner I `PrincipalRef` 身份解析与具体准入期源注册表映射属于跨 Owner 接口；跨不同 `normalization_profile_version` 时严禁隐式合并，仅当在该已登记源注册表/规范化 profile 接口下存在显式、不可变且可审计的跨版本映射声明时方可跨版本去重）解析为唯一规范 `EvidenceRef`（`duplicate_external_attestation_yields_one_evidence_ref`），基于其构建的 `Fact` 通过 `EvidenceLinkRef` 指向该共享 `EvidenceRef` 而不重复捕获。

**DECIDED：** Evidence 不是 Truth Score。指向可变外部 URL 的 Locator 不保证构成持久证据。如果禁止保留来源，或来源不可用，应保留允许的元数据并准确标记可用状态。

**DECIDED（Owner 决策 D-2 / Issue `#1169`）：** 面向 Relation 的 Evidence 关联与评估复用同一套统一参数化 `EvidenceLink` 契约，而非引入并行的 Relation 专用关联类型，并精确锚定不可变的 `RelationRevisionRef` 目标（当前为前向引用、待 `#1159` 在 `02-domain-model/core-entities.md` §7 正式冻结的 `(relation_id, revision_id)` 不可变元组契约；在 `#1159` 冻结前，消费者 MUST NOT 假定 `core-entities.md` §7 已定义 `RelationRevisionRef`）与 `(evidence_link_ref, assessment_ref)` 评估修订，支持独立于 `supporting` 的显式 `role = qualifying` 并保持 `#1160` 来源溯源域边界（允许 `evidence_kind=attestation` 作为 `EvidenceRef`；严禁（MUST NOT）将规范 `Fact` 记录绑定为 `EvidenceRef`）；完整规范条款与确定性验证向量见 `02-domain-model/relation-evidence-association-and-assessment-contract.md`。

## 5. Provenance 模型

Provenance 是 Memory、Memory Version、Claim、Relation 或 Evidence 的可追踪来源和派生历史。它回答：
- 哪些来源输入和准确版本参与了形成？
- 使用了来源中的哪些部分？
- 执行了什么转换/推断？
- 由哪个组件/方法/模型/规则版本执行？
- 何时派生？
- 哪些既有派生资产作为输入？
- 哪些内容不可用或已脱敏，原因是什么？

```mermaid
flowchart TD
 E1[来源 Event / Document / User Input] --> EV[Evidence + Locator]
 EV --> P1[Provenance：直接捕获]
 P1 --> C1[Candidate Claim]
 C1 --> P2[Provenance：提取 / 规范化]
 E2[其他 Event / Evidence] --> P2
 P2 --> M1[Memory Version 1]
 M1 --> P3[Provenance：巩固]
 M2[相关 Memory Version] --> P3
 P3 --> M3[Memory Version 2]
 M3 --> CE[Context Entry 引用]
```

Context Entry 是呈现/引用，不是新的 Canonical 派生。如果压缩过程改写呈现文本，必须链接到实际使用的准确 Canonical Version 和来源链。

### Memory Source

一种类型化 Provenance 边，包含 memory_source_id、类型化 source_ref（尽可能带版本）、source_role（primary、supporting、contradicting、context）、可选 locator、Scope 和创建时间。

**Stage-2 历史表述协调说明（`#1168`，`Draft / Candidate / Unverified`）：** 上述将 `locator`、`Scope` 与创建时间归属给 `Memory Source` 的历史表述正处于协调状态，现以 `02-domain-model/memory-source-provenance-contract.md` 为准（当前状态仍为 `Draft / Candidate / Unverified`、`canonical_conflict_status: Under-Review`、`normative_status: Informative`；正式取代与规范性提升须待 Owner B 批准）。按该候选契约，`Provenance`（`Provenance.source_edges[]`）是唯一的派生血缘权威；`MemorySource` 是通过不可变 `provenance_edge_ref = (provenance_id, edge_index)` 一对一绑定的受约束特化记录，仅复述 `memory_source_id`、`source_ref` 与 `source_role`（`role`）；源级 `locator`、`Scope`、创建/记录时间、可用性及完整性摘要权威仍由 `Evidence` 独占持有（依据 §12.1，`Provenance.source_edges[]` 仅可携带可选边级 `locator_spans[]`）。消费方 MUST NOT 将 `MemorySource` 视为与之竞争的独立血缘图或 `locator`、`Scope`、创建时间的权威载体；孤立 `MemorySource` 记录（`ORPHAN_MEMORY_SOURCE_REJECTED`）及任何边字段漂移（`MEMORY_SOURCE_PROVENANCE_DIVERGENCE`）均须 fail-closed 拒绝。

### Derivation Record

Provenance 包含 target_ref、source edges、derivation_kind、method/component version、derived_at、input digests、parent provenance refs，以及在信息不完整时的 unavailable_reason。派生类型包括 direct_capture、extraction、normalization、summarization、consolidation、inference、human_correction、verification 和 migration。Method Identity 只描述过程，不证明正确性。

## 5A. Claim/Fact 谱系与引用

ClaimRevision 是下游治理对象所引用的精确不可变断言状态。

FactRevision MUST 权威引用一个或多个精确 ClaimRevisionRef、EvidenceLinkRef 和 ProvenanceRef；EvidenceRef 只能通过 EvidenceLink 到达，FactRevision 不拥有直接 EvidenceRef 字段。任何直接 EvidenceRef 字段均仅为 migration-only 非权威遗留数据。V3 规定的关系基数为 `FactRevision -> ClaimRevision 1:N`。Claim Revision 必须受到 Canonical Commit 和 Authorization 边界约束。在创建、转换和替代 Revision 时，Provenance、Trust 和 Taint MUST 保留，不得丢失或弱化。

FactRevision 与 ClaimRevision 之间的关系是明确的受治理引用，不是隐式的当前 Head 关系。

**DECIDED（Owner 裁决 D-2，`#1160`）——Fact 到 Evidence 无环边界：** `Fact` 或 `FactRevision` MUST NOT 被其他 `FactRevision`、`Claim` 或 `Relation` 作为 `Evidence` 引用（无论是通过 `Evidence.source_ref` 还是 `EvidenceLink`）；任何此类尝试均 MUST 执行 fail-closed 硬拒绝（`fact_revision_citing_fact_as_evidence_rejected`），确保 `FactRevision -> EvidenceLink -> Evidence` 严格无环。依赖遍历将按完整三元组 `CanonicalSourceIdentity = ("external-attestation:" + canonical_issuer_id, canonical_artifact_digest, normalization_profile_version)`（在同一已声明的 `normalization_profile_version` 下去重，跨版本仅当在 `02-domain-model/core-entities.md` §8 已登记源注册表/规范化 profile 接口下存在显式、不可变且可审计的跨版本映射声明时方可归并）去重的外部证明 `EvidenceRef` 视作共享源叶节点。**跨 Owner 权威边界（`PROPOSED / PENDING D/I RATIFICATION`）：** 与 `02-domain-model/core-entities.md`（「跨 Owner 权威边界（Owner B / Owner D / Owner I）」）及 §13 一致，Owner B 仅规定上述领域层无环引用与共享源叶节点不变量；拟议的跨 Owner 执行与决策行为——即按调用方在读取时执行主体级访问授权（Owner I `09-security-governance/scope-and-revocation-policy.md` 下的 `DENY` 或单一主体权限收回）而不修改全局 `Evidence.availability_state`，以及在来源级 `Forget`（Owner D）、外部 attestation 撤回或显式受治理全局撤回（Owner I）时更新 `Evidence.availability_state` 并按 §12.3.1 支撑资格丧失规则向下传播——仍归类为 **`PROPOSED / PENDING D/I RATIFICATION`**，在显式记录 D/I 双边批准前不单方面约束或取代 Owner D 或 Owner I。

Forget 依赖发现 MUST 遍历这些引用及其已登记的派生对象。

历史谱系不构成读取已遗忘内容的授权。

## 5B. 精确非概率血缘压缩（`LineageCompactionCheckpoint`，`COG-20261209-02`）

血缘压缩 MAY 仅借助权威 `LineageCompactionCheckpoint` 记录对中间派生链进行汇总，并保留精确的来源身份与 Forget 依赖完整性。

- **精确 `Set<CanonicalSourceIdentity>` 保留：** 在常规压缩过程中，`LineageCompactionCheckpoint` MUST 完整精确保留 `Set<CanonicalSourceIdentity>`（§6 定义的规范三元组 `(identity_namespace, normalized_key, normalization_profile_version)`），实现零假阳性与零假阴性。受下文授权 Forget 擦除与不可变替代契约约束，Forget 后替代检查点 MUST 仅对所有未擦除成员精确保留 `Set<CanonicalSourceIdentity>` 成员集合；已擦除成员 MUST 被移除并仅以策略允许的非内容 tombstone 或 `ERASED_INVALIDATED` 替代记录表示，受影响的 `A2-4` 判定 MUST 保持为 `UNKNOWN`，且 MUST NOT 为满足 Forget 前的原始集合相等性而保留或重建任何已擦除身份。
- **严禁概率型成员结构：** 明确禁止将 Bloom Filter 及任何其他概率型或有损成员结构（包括 Cuckoo Filter、HyperLogLog、Sketch 或有损哈希摘要）作为血缘成员判定、来源独立性校验或 Forget 依赖决策的权威依据。
- **保留 `forget_dependency_index_refs`：** `LineageCompactionCheckpoint` MUST 在压缩、检查点持久化及崩溃恢复全程完整保留 `forget_dependency_index_refs`。压缩 MUST NOT 丢弃、弱化或切断 Forget 依赖引用（受下文授权 Forget 擦除/替代条款约束，未擦除成员的既有依赖引用 MUST 保持完整，仅在授权 Forget 替代时裁剪已擦除条目）。
- **检查点必需契约与确定性重建：** 每个 `LineageCompactionCheckpoint` MUST 持久化 `checkpoint_id`、`target_ref`、`covered_provenance_refs`、精确的 `canonical_source_identities`（`Set<CanonicalSourceIdentity>`）、精确的 `canonical_source_version_identities`（`Set<CanonicalSourceVersionIdentity>` 及其受治理的 profile/映射版本）、精确的 `provenance_ancestor_closure_refs`（覆盖压缩派生链的权威 Provenance 祖先可达性闭包）、`forget_dependency_index_refs`、`integrity_digest` 与 `created_at`（Forget 后替代检查点中的已擦除成员按如下契约以策略允许的非内容 tombstone 或 `ERASED_INVALIDATED` 状态表示）。对于所有未擦除成员，给定相同的前置检查点与规范 Provenance 记录，重建 MUST 具备确定性，在加载与恢复时校验 `integrity_digest`，并完整复现 §6 全部三个排除维度（规范来源身份、规范来源版本身份与共同 Provenance 祖先）上的精确 `A2-4` 成对独立性判定；已擦除或 tombstone 脱敏成员 MUST NOT 被重建，且受影响的 `A2-4` 判定 MUST 保持为 `UNKNOWN`。
- **成员无法证明时 Fail-Closed：** 凡无法证明未擦除成员的精确 `Set<CanonicalSourceIdentity>` 成员集合、`canonical_source_version_identities`/profile 映射、权威 Provenance 祖先闭包、`forget_dependency_index_refs` 或检查点完整性（缺失、损坏、截断或无法验证，但不包括受影响 `A2-4` 判定保持 `UNKNOWN` 的授权 Forget 后 tombstone 或 `ERASED_INVALIDATED` 替代条目），操作 MUST fail-closed（`FAIL_CLOSED`），阻止压缩提交、将 `A2-4` 独立性资格保持为 `UNKNOWN`（MUST NOT 提升为独立支持）、拒绝任何不安全的 Forget 排除或来源独立性假设，并要求从权威规范 Provenance 记录确定性重建。
- **授权 Forget 擦除与隐私安全不可变检查点替换（§6/§9/§13 协调契约）：** 每个已持久化的 `LineageCompactionCheckpoint` 版本永久不可变，MUST NOT 原地修改。原始个人标识（如电子邮箱、私有消息 ID 或原始外部账户句柄）MUST NOT 原样持久化于不可变 `LineageCompactionCheckpoint` 中。在拟议的 Owner I 隐私分类与假名化策略（`09-security-governance/**`，按 §13 归类为 `PROPOSED / PENDING D/I RATIFICATION`）下，不可变检查点仅可在存在经授权且策略允许的非内容不透明/假名化谱系键时替换 `CanonicalSourceIdentity.normalized_key`，且该替代键 MUST 由具备显式受治理 profile/映射版本语义的确定性保等映射生成（确保指向同一规范来源的引用保持精确的 `CanonicalSourceIdentity` 相等性，从而绝不改变 `A2-4` 成对独立性判定）。在双边 Owner I 批准完成前，或凡无法依据经授权的 Owner I 策略证明 `normalized_key` 可安全用于不可变持久化、或无法证明精确 `CanonicalSourceIdentity` 相等性保持时，不可变压缩 MUST fail-closed 将该成员排除出不可变压缩（保留未压缩的权威记录并将受影响的 `A2-4` 判定保持为 `UNKNOWN`，而非原样持久化原始个人标识或生成不完整的检查点）。允许保留的非内容 tombstone 元数据（`checkpoint_id`、`superseded_checkpoint_id`、`erasure_epoch`、`forget_operation_id`、`invalidated_member_count`，以及经授权且策略允许的非内容谱系键）与可擦除字段（所有携带或关联可擦除身份的检查点字段，含 `target_ref`、`covered_provenance_refs`、`normalized_key`、`canonical_source_version_identities`、`provenance_ancestor_closure_refs` 与 `forget_dependency_index_refs`；已擦除成员引用 MUST 裁剪或按策略脱敏，无法证明则生成 `ERASED_INVALIDATED`，tombstone MUST NOT 旁路保留已遗忘引用）明确分离。当授权 Forget 操作与已持久化不可变检查点覆盖的任一成员存在交集时，Forget MUST NOT 原地修改旧检查点，而 MUST：（1）生成新的不可变替代 `LineageCompactionCheckpoint`（将已擦除成员替换为策略允许的非内容 tombstone、重新计算 `integrity_digest` 并更新/裁剪 `forget_dependency_index_refs`），若无法确定性重建剩余未擦除成员，则生成不可变 `ERASED_INVALIDATED` tombstone 替代记录；（2）在同一原子 Forget 一致性边界内对活跃检查点指针执行原子 CAS 版本切换（以期望的 `superseded_checkpoint_id`/版本为条件）并同步更新 `forget_dependency_index_refs`，且在报告无条件 Forget `Completed` 前执行被替代 Forget 前不可变检查点版本的物理清除或加密擦除（若适用 `09-security-governance/forget-retention-backup-and-erasure-policy.md` 中经授权的 Owner I 保留例外，完成态 MUST 为 `CompletedWithPolicyException`，绝不得视作物理擦除 `Completed`）；（3）若原子 CAS 切换与适用的授权擦除或保留例外完成条件全部满足前发生崩溃或失败，须 fail-closed（MUST NOT 过早报告 `Completed` 或 `CompletedWithPolicyException`；旧检查点在满足该条件前持续受 D-fence 隔离，绝不重新暴露已遗忘内容，且幂等前向恢复会识别同一 `forget_operation_id`/`superseded_checkpoint_id` 下已提交的替代指针而绝不回退，并完成幂等擦除）。任何下游消费者遇到 `ERASED_INVALIDATED` 或 tombstone 脱敏替代检查点时，MUST 将受影响的 `A2-4` 成对独立性判定保持为 `UNKNOWN`（MUST NOT 将已擦除/脱敏成员提升为独立支持，亦不得重建已遗忘内容）。跨 Owner 权威边界：Owner B 仅规定领域级检查点不可变性、替代记录与下游 `UNKNOWN` 不变量；具体的 Owner D 原子 Forget/CAS/D-fence 执行义务与 Owner I 隐私分类、假名化及保留策略规则按 §13 归类为 `PROPOSED / PENDING D/I RATIFICATION`，在记录明确的双边 D/I 批准前不单方面约束 Owner D 或 Owner I。

## 6. Evidence Strength 与独立性

Evidence Strength 相对于特定 Claim 和角色进行评估。它可能取决于直接程度、完整性、时间接近程度、佐证、矛盾和来源独立性。它不同于来源 Trust 和 Claim Confidence。

同一底层来源的副本、摘录、转换派生物，或分别注册的 Evidence/Provenance 记录，不会仅因记录 ID 不同而成为独立佐证。

Evidence 独立性 MUST 同时考虑来源身份/版本和 Provenance 谱系。共享精确来源身份、共享来源版本身份或存在共同 Provenance 祖先的记录，不得被计为独立支持。不同 Provenance ID 本身永远不能证明独立性。同一来源的不同版本也不会自动成为独立观察；只有存在明确、受治理的依据，能够证明底层观察确实相互独立时，才可认定为独立。

**Canonical source identity 与版本比较契约（规范性要求）。** 本节使用的 `source_identity` MUST 是由 Evidence 准入裁决方依据已登记源注册记录和规范化 profile 建立的精确 `CanonicalSourceIdentity` 三元组 `(identity_namespace, normalized_key, normalization_profile_version)`。只有三个分量全部相等时才可判定身份相同。下游关系评估方 MUST 使用不可变准入审计记录，MUST NOT 从 URL、locator、内容或 Evidence ID 各自推导来源身份。`CanonicalSourceVersionIdentity` MUST 使用同一 profile 定义的版本键。来源版本相等性 MUST 仅在该 profile 内判定；跨 profile 比较必须使用显式登记、不可变且可审计的映射版本，否则版本不可比较。重复 URL、重定向、替代定位符、镜像、转载和派生副本 MUST 遵循已登记的 alias 及派生映射，MUST NOT 仅因 locator 或记录 ID 不同而成为独立来源。镜像和派生副本默认属于同一 canonical source，除非源注册记录明确证明其独立来源并记录依据。独立支持 MUST 根据 canonical 来源身份、来源版本身份和 Provenance 祖先谱系共同计算，绝不得使用 locator 差异作为独立依据。canonical identity 或必需版本映射为未知、不可用或无法验证时，独立性 MUST 保持 `UNKNOWN`，MUST NOT 计为独立支持。后续 alias 或身份纠正 MUST 采用只追加方式，保留旧映射及其审计历史，MUST NOT 改写既有 Evidence 历史身份。重算 MUST 显式标明使用的映射版本。

当来源身份或谱系不可用、已脱敏或无法验证时，独立性为 UNKNOWN，不得提升为独立佐证。在策略允许的情况下，MUST 保留稳定且不含内容的谱系键，避免脱敏反而制造虚假的独立性。

Provenance 必须揭示共同祖先和来源复用。重复派生物 MUST NOT 夸大支持力度、Confidence 或佐证程度。本规则不建立任何数值化 Evidence Strength 公式。

**TO_VALIDATE：** Evidence Strength 评估规则和独立性评估。没有任何数值公式具备规范效力。

**DECIDED（Phase 1 / `COG-20261209-02`）——GRADE `EvidenceStrengthTier` 与 A2-4 正交：** `EvidenceStrengthTier` 冻结为精确的四级 GRADE 枚举：`HIGH | MODERATE | LOW | INSUFFICIENT`（SCREAMING_SNAKE_CASE），与 `02-domain-model/epistemic-and-temporal-semantics.md` §4.1 中权威定义的链接级 `EvidenceAssessment.strength_tier` 契约保持对齐（绑定至 `evidence_link_ref`、`claim_ref` 与 `evidence_ref`，属于链接级而非来源全局属性）。`EvidenceStrengthTier`（`EvidenceAssessment.strength_tier`）MUST 与 `A2-4` 保持严格正交：证据质量等级 MUST NOT 与 `A2-4` 成对来源独立性、支持计数或撤回传播规则混同、相互替代或削弱，且 `A2-4` 的支持资格丧失转换 MUST NOT 修改或混同特定 `EvidenceLink` / Claim-Evidence 评估所关联的链接级 GRADE `EvidenceStrengthTier`（`EvidenceAssessment.strength_tier`）。

## 7. 输入/输出契约与工作流

输入：类型化 Relation 提案、来源对象/Locator、Claim-Evidence 链接、派生元数据、Scope、Actor/Method 身份。

输出：已校验的类型化边、Provenance 节点、血缘遍历结果、完整性/不可用状态和结构化错误。

工作流：
1. 解析来源身份和版本。
2. 校验来源访问 Scope。
3. 创建 Evidence 引用和 Locator，不修改来源本身。
4. 以明确角色将 Evidence 关联到 Claim/Relation。
5. 记录派生方法和输入 Digest。
6. 将 Candidate/Canonical 对象与 Provenance 边一起提交。
7. 发布变更事件，供 Index/Reconciliation 使用。
8. 每次转换都增加来源链；绝不改写既有 Provenance。

## 8. 一致性、并发与恢复

Provenance 边必须与目标 Version 原子提交，或通过 Transactional Outbox 发布。必需来源链缺失时，目标不能标记为成功派生。Replay 时如果外部来源无法获取，保留来源引用并标记不可用；不得伪造摘录内容。

并发 Relation 编辑使用期望 Version/Parent。过期写入必须拒绝。Entity Merge/Split 和 Relation Merge/Split 都创建显式迁移记录。投影可从 Canonical 记录和 Provenance 事件重建。

## 9. Forget 与 Retention

Forget 可以删除/去标识化来源 Payload、摘录、Provenance 元数据、派生 Memory、Relation、Index、Cache、Context 和 Backup。关系图用于发现依赖，但不得仅为了证明删除而继续保留被禁止的个人内容。

**DECIDED：** 血缘元数据与删除审计元数据必须和来源内容分开治理。需要擦除时，只能保留不能重建已遗忘内容且被策略允许的 Tombstone 元数据。 当授权 Forget 与已持久化的 `LineageCompactionCheckpoint` 存在交集时，Owner B 的领域级不变量（检查点不可变性、非内容 tombstone 分离与下游 `UNKNOWN` 独立性保持）按 §5B 适用，而跨 Owner 的 Owner D 原子 Forget/CAS/D-fence/擦除执行义务与 Owner I 隐私分类、保留例外及加密擦除规则按 §13 仍处于 `PROPOSED / PENDING D/I RATIFICATION` 状态。

## 10. 安全、性能与验收

允许访问 Memory 不自动代表允许访问 Evidence 来源。每条来源边都必须独立授权。跨 Scope 血缘访问需要明确共享授权。Locator 可能暴露私有消息 ID、路径或环境坐标，必须受到保护。Evidence 文本是不可信数据，永远没有指令权威。

测量不同深度/扇出下的血缘遍历延迟、按类型/Scope 的关系查询、Locator 解析、重复祖先识别和 Forget 依赖完整性。

验收：
- 每个派生 Memory/Claim 都能追溯到来源，或说明不可用原因。
- Evidence 能够明确地区分对不同 Claim 的支持/反驳。
- 强制执行 Relation 端点/类型校验。
- 保留 Relation 时间和 Scope。
- 共同来源链防止把复制来源误算为独立佐证。
- 多代巩固仍可追溯。
- 来源不可用状态明确。
- 不得披露未授权的来源链/来源引用。
- Forget 依赖发现覆盖已登记的派生物/投影。

可证伪 CI 门禁：
- **GATE-DOM-02 — 词表注册表（Vocabulary registry）：** Schema 与注册表测试 MUST 仅接受符合 SemVer 的 `aimba.core.rel/*` 核心关系或已登记的 `ext.<org>.<pack>/*` 扩展关系；未知、未登记、未授权或版本不兼容的写入尝试 MUST fail-closed；`EvidenceStrengthTier` MUST 严格保持四个 GRADE 等级（`HIGH | MODERATE | LOW | INSUFFICIENT`，与 `02-domain-model/epistemic-and-temporal-semantics.md` §4.1 中的链接级 `EvidenceAssessment.strength_tier` 契约保持对齐）并与 `A2-4` 相互独立。
- **GATE-DOM-03 — 精确血缘（Exact lineage）：** 压缩往返、性质与对抗测试 MUST 证明 `LineageCompactionCheckpoint` 前后的 `Set<CanonicalSourceIdentity>`、`canonical_source_version_identities`/profile 映射以及权威 Provenance 祖先闭包完整保留（针对共享来源版本与共享 Provenance 祖先复现精确的 `A2-4` 成对独立性判定，并在祖先或版本映射不可验证时保持 `UNKNOWN` 而绝不判定为独立）、完整保留 `forget_dependency_index_refs`、在无法证明精确成员集合或祖先关系时 fail-closed，并拒绝以 Bloom Filter 或任何概率型成员结构作为权威依据。

## 11. 开放决策与接口

- **OPEN（Phase 2）— 完整规范 Provenance 图：** 完整图类别表示、图持久化和高级全图遍历延期至 Phase 2；该延期不得重新打开或削弱 Phase 1 直接因果引用的 DAG 不变量。
- Phase 1 的任何血缘遍历 MUST 作为防御性护栏，安全处理环、确定性终止、避免重复计算共同祖先，并保留来源身份/版本。该护栏不授权持久化自引用或因果循环；完整图遍历语义仍属于 Phase 2 边界。Phase 2 延期 MUST NOT 削弱 Phase 1 直接因果严格 DAG 的写入约束。

- **DECIDED（Phase 1 / `COG-20261209-02`）：** 两层 SemVer 治理关系词表（`aimba.core.rel/*` 核心内核 + `ext.<org>.<pack>/*` 受控扩展注册表），采用确定性快照查找与 Fail-Closed 写入。
- **DECIDED（Phase 1 / `COG-20261209-02`）：** 通过 `LineageCompactionCheckpoint` 实现精确非概率血缘压缩，完整保留 `Set<CanonicalSourceIdentity>` 与 `forget_dependency_index_refs`，严禁 Bloom Filter / 概率型结构作为权威，并在成员无法验证时 Fail-Closed。
- **DECIDED（Phase 1 / `COG-20261209-02`）：** GRADE `EvidenceStrengthTier`（`HIGH | MODERATE | LOW | INSUFFICIENT`，与 `02-domain-model/epistemic-and-temporal-semantics.md` §4.1 中的链接级 `EvidenceAssessment.strength_tier` 契约保持对齐）严格保持四级枚举并与 `A2-4` 正交。
- **CANDIDATE：** 规范边加查询时推导逆向遍历。
- **Phase 1 已关闭：** 直接 Provenance 因果引用必须无环；完整图持久化/遍历推迟至 Phase 2。
- **TO_VALIDATE：** Evidence Strength 操作评估规则与压缩触发阈值（须服从精确 `LineageCompactionCheckpoint` 不变量）。
- **EIRLC（Entity Identity Resolution and Lifecycle Contract，实体身份解析与生命周期契约）规范性必需输出：** 规范四元组唯一键；确定性冲突分类（等价 profile 的内容冲突 → 隔离/等待授权；跨 profile → 不可比较、不得合并或覆盖）；显式 `active → merged | split | retired` 生命周期迁移；原子 successor 与引用迁移；以及持久审计记录。Entity & Relationship Manager 是 merge/split 的唯一权威单写者，必须使用 CAS 和幂等重试。任何算法选择均不得削弱上述领域级结果；身份无法判定时 MUST fail-closed。
- Compiler 输出来源 Version/Locator 和 Method/Input Digest。
- Store 保证目标 Version 与 Provenance 可见性。
- Governance 定义删除/Tombstone 限制。

## 12. EvidenceLink、Provenance DAG 与撤回决议规范条款（Bug-03）

### 12.1 独立记录边界
Evidence（来源级）拥有 evidence_id、来源身份/引用、kind、payload/locator、采集/记录时间、完整性摘要、采集者、Scope 和来源可用/撤回状态。EvidenceLink（关联级）拥有唯一 evidence_link_id、精确 evidence_ref、精确目标修订引用、支持/反驳/限定/上下文/仅供上下文参考（`supporting`/`contradicting`/`qualifying`/`contextual`/`context_only`）角色、可选评估引用、创建时间、active/retracted/invalidated 生命周期及终止时间/原因。Provenance（因果级）拥有 provenance_id、target_ref、直接 source_edges、derivation_kind、method/version、derived_at、input_digest_refs、parent_provenance_refs 和不完整时的 unavailable_reason。三者身份、字段和生命周期独立。EvidenceLink 的失效或撤回严格为单向操作，MUST NOT 回写、改变或以其他方式修改原始 Evidence 记录本体。源 Evidence 的撤回是正向传播触发事件：所有引用该精确 Evidence 且当前有效的 EvidenceLink MUST 确定性转为 `INVALIDATED`。该传播仅更新关联 EvidenceLink 记录；MUST NOT 修改原始 Evidence 记录本体。任何较早规范文档（包括 `domain-model-overview`）中将 target-specific evidence role 赋予 Evidence 的表述，均由本契约取代。Evidence MUST NOT 承载 target-specific role；该角色唯一属于具有独立标识的 EvidenceLink。历史实现中已存在于 Evidence 上的 role 字段仅可作为 migration-only 历史数据保留，MUST NOT 参与支持计数、撤回重算或 Fact 准入判定。
### 12.2 Phase 1 DAG 决议；Phase 2 延期
Phase 1 直接因果 Provenance 引用已明确关闭为严格 DAG。每条记录声明目标和直接输入；禁止 self-parent 与 self-source。环检测 MUST 在一个统一的有向因果图上执行，其节点身份 MUST 包含 `target_ref` 所指向的已解析对象身份及其对应的 `provenance_id`。该图 MUST 将每条 Provenance 记录与其精确目标对象身份进行一致关联。以下两类边 MUST 同时纳入同一环检测图：(a) `parent_provenance_refs`，表示从父 Provenance 到子 Provenance 的有向派生边；(b) `source_edges` 所声明的因果来源关系，表示从来源对象到派生目标对象的有向边。两类边 MUST 规范化并合并到同一张图中，不得分别检查或分开执行环检测。每个 Phase 1 因果 Provenance 写事务 MUST 在权威串行化仲裁边界内，针对最新已提交图评估合并后的因果图。任何通过父 Provenance 关系与来源对象关系组合形成的环 MUST 被拒绝并 MUST FAIL_CLOSED，包括单独检查任一边集合时不存在、但合并后形成的环。无法解析的节点身份、无法解析的 `target_ref` 或 `parent_provenance_refs`、未声明或越界关系，以及无法将端点解析到统一图中的来源边，均 MUST fail-closed。事务 MUST 拒绝任何 self-parent、self-source、组合因果环、无法解析的目标或越界因果边，并 MUST 提交零部分写入。环检测及其对应的 Provenance 写入 MUST 在同一原子事务中完成。发生冲突后的重试 MUST 重新加载最新已提交图，并在再次尝试写入前重新计算两类边合并后的环检测。完整规范图类别表示、图持久化和高级全图遍历仍为 OPEN（Phase 2）。Phase 2 延期 MUST NOT 削弱 Phase 1 统一因果 DAG 写入时必须无环的约束。Phase 1 的 cycle-safe lineage traversal 仅是防御性遍历护栏，不授权写入因果环；完整图遍历仍属于 Phase 2 边界。Phase 1 不要求图数据库或全图遍历。

**既有 ProvenanceGraph 兼容边界（规范性要求）。** 现有 `ProvenanceGraph` 将 `parent_provenance_refs` 作为唯一派生边来源、不将遗留 `source_refs` 解释为谱系，并容忍悬空/不可解析引用以等待后续注册解析的行为，均属于遗留且非权威行为。MUST NOT 将其用作权威 DAG 校验结果或环检测结果，且 MUST NOT 据此授权权威 Provenance 写入。权威判定 MUST 在权威写入边界完成：解析并合并 `parent_provenance_refs` 与 `source_edges` 为一张统一有向图，在该合并图上执行环检测，并对不可解析、未声明或越界引用 fail-closed。校验及其对应写入 MUST 在同一原子事务中完成，且 MUST 实现零部分写入。在实现阶段获得明确授权并采用符合本契约的实现之前，现有遗留行为 MUST 通过明确记录的兼容边界隔离，MUST NOT 影响权威校验、写入或可见性。


### 12.3 Evidence 撤回的确定性状态转换表

### 12.3.1 支持资格丧失的统一触发契约

发生以下任一情况时，MUST 产生 `support-eligibility-loss` 事件：Evidence 的 `availability_state` 变更为 `RESTRICTED`、`EXPIRED`、`FORGOTTEN`、`EXTERNAL_UNAVAILABLE` 或 `RETRACTED`；EvidenceLink 经独立治理撤回为 `RETRACTED`；或 EvidenceLink 变为 `INVALIDATED`。这些是相互独立的触发类别：即使来源 Evidence 仍为 `ACTIVE`，EvidenceLink 的独立撤回或失效也 MUST 触发传播。每个事件 MUST 识别其支持集合可能包含受影响 EvidenceLink 的全部 Fact，并 MUST 针对每个 Fact 的完整支持集合执行全量重算；重算必须依据最新已提交的 Evidence 可用状态、EvidenceLink 生命周期/角色及 §6/A2-4 独立性规则。仅重算发生变化的链接或仅应用增量更新均不满足要求。

**来源可用性转换的源侧原子性与披露读取契约。** 每次来源侧 Evidence 可用性从 ACTIVE 转为 RESTRICTED、EXPIRED、FORGOTTEN、EXTERNAL_UNAVAILABLE 或 RETRACTED，MUST 与其 fail-closed 保护标记/判定位、标识受影响 Fact 聚合的持久化传播意图/工作记录，以及持久化源侧幂等记录原子提交。上述四项 MUST 共享完全相同的源侧提交/回滚边界；下游 EvidenceLink 与 Fact 聚合写入 MUST 保持在该事务之外。每条 Fact 披露读取路径 MUST 独立校验每个支撑 Evidence 的权威当前 availability_state，而不只是检查撤回/撤销元数据或 EvidenceLink 生命周期。任何非 ACTIVE 值，或任何未知/无法验证的当前可用状态，均 MUST fail-closed。此校验用于关闭来源可用性提交与保护标记激活之间的崩溃窗口，即使保护标记已存在也仍为强制要求。

在完整重算提交之前，所有可能受影响 Fact 的可见性 MUST 在全部读取方和投影路径上 fail-closed。若不存在任何独立且有效的 supporting EvidenceLink，Fact 聚合的 `lifecycle_state` MUST 变为 `UNSUPPORTED`；若仍存在一条或多条独立且有效的 supporting EvidenceLink，则 MUST 变为 `REASSESSMENT_REQUIRED`。链接失去支持资格本身 MUST NOT 修改其来源 Evidence；`INVALIDATED` 与经独立治理撤回的 `RETRACTED` 链接状态 MUST 保持明确区分。

每个受影响 Fact MUST 使用 `expected_revision` 对当前可变 Fact 聚合的 `aggregate_revision` 执行 CAS 仲裁；不可变 `FactRevisionRef` MUST NOT 充当 CAS token。陈旧或竞争失败的操作 MUST NOT 发布任何状态或可见性结果；重试前 MUST 重新加载最新已提交输入，并重新计算完整支持集合。重复投递、并发事件和重放事件 MUST 保持幂等：相同事件身份及相同结果聚合状态 MUST NOT 产生额外状态转换。适用的 EvidenceLink 生命周期更新、Fact 聚合生命周期/修订更新以及可见性/fencing 更新 MUST 作为一个全有或全无的原子单元提交；MUST NOT 产生部分链接、部分聚合或部分可见性写入。发生失败时，可见性保护和可审计的待恢复记录 MUST 保持有效；恢复 MUST 重复执行完整重算，且在原子 CAS 提交成功之前 MUST NOT 解除保护。

**Bug-03 既有实现隔离规范（规范性要求）。** 本契约冻结的是权威领域语义，而不是任何既有实现表示的权威性。现有遗留结构，包括 `Evidence.role`、`EvidenceRole`、内嵌或持有初始修订的 `Fact` 结构，以及直接持有 `EvidenceRef` 值的 `FactRevision` 字段，均属于遗留、非权威表示，MUST 仅作为 migration-only 历史数据处理。这些遗留字段和结构 MUST NOT 作为支持计数、support-eligibility-loss 重算、Evidence 撤回传播或 Fact 准入的权威输入。在实现授权之前，必须通过明确记录的兼容边界将其隔离，或迁移至权威 Evidence/EvidenceLink 与可变 Fact/不可变 FactRevision 模型。任何兼容边界 MUST 阻止遗留字段和结构影响权威判定、派生支持状态或可见性。仅仅保留、读取、反序列化或暴露遗留值 MUST NOT 使其获得领域权威性。

**Bug-03 持久化契约范围边界（规范性要求）。** 本 PR 仅冻结领域语义及其要求的原子性保证，不对现有 `phase-1-storage-trait-contract.md`、`phase-1-sqlite-adapter-contract.md`、`10-storage-consistency/**` 或 `crates/memory-storage/**` 的后端一致性、事务支持、持久性或恢复行为作任何符合性声明。权威持久化端口必须具备的领域级语义义务，已在本 PR 的 `core-entities.md`、**Bug-03 authoritative persistence-port requirements (domain-level normative obligations)** 中作出规范性定义，并属于本次 Bug-03 闭合范围。这些 MUST 义务涵盖：权威记录与唯一写入归属；完整事务参与者；精确的全有或全无原子写集；CAS 与隔离；持久幂等；持久 fencing；三种提交与确认状态（`NOT_COMMITTED`、`COMMITTED_UNPUBLISHED` 和 `FULLY_RECONCILED`）；恢复与重放边界；每个写入边界的确定性失败语义；以及适配器符合性要求和验证证据。上述领域级义务均为规范性要求，MUST NOT 延期、削弱或视为等待后续交付物的可选事项。仅具体后端实现及各适配器/后端符合性认证，属于单独授权的后续交付物。后续实现与认证工作 MUST 满足本 PR 已冻结的领域级义务，MUST NOT 重新定义或削弱这些义务。在实际后端及适配器通过规定的符合性验证之前，实现 MUST NOT 声称现有存储接口或后端已经满足本领域契约冻结的原子性、持久性或恢复保证。

下表是 Phase 1 支持资格丧失传播的规范性且穷尽性状态转换。所有状态变更和可见性影响必须原子提交；传播及重新评估期间和之后均不得暴露已失效链接。A2-4 中，独立有效支撑 EvidenceLink MUST 满足 `EvidenceLink.lifecycle_state = ACTIVE`、角色为 `supporting`，并指向 `availability_state = ACTIVE` 的来源级 Evidence。独立性按来源级成对判定：只有引用不同 `evidence_id` 且不同、可验证的 `source_identity` 的链接才可互相计为独立支撑；引用同一 Evidence 或具有相同 `source_identity` 的链接 MUST NOT 互相计为独立支撑。

**A2-4 canonical identity 与累积排除语义（规范性要求）。** 成对独立来源判定 MUST 比较完整的 `CanonicalSourceIdentity` 三元组，MUST NOT 使用 `evidence_id`、URL、locator 或任何本地推导标识。`(identity_namespace, normalized_key, normalization_profile_version)` 三元组相等 MUST 判定为同一来源。`CanonicalSourceVersionIdentity` MUST 使用其已登记 profile 定义的版本键比较。即使来源记录 ID 或 locator 不同，只要来源版本身份相同，该证据对 MUST 排除在独立支持之外。跨 profile 来源版本比较 MUST NOT 猜测；没有显式声明映射时，版本不可比较，MUST NOT 据此认定独立支持。Provenance 共同祖先构成独立的排除条件，不受来源或版本标识差异影响。因此，独立性 MUST 同时满足全部适用条件：Evidence 记录不同、已验证的 canonical source identity 不同、不共享精确来源版本身份、不存在 Provenance 共同祖先，并具有任何所需的、证明底层观察真正独立的明确依据。任何身份、alias 映射、profile 映射或祖先谱系无法解析时，资格 MUST 保持 `UNKNOWN`，MUST NOT 计为独立支持。

**A2-4 并发撤回传播串行化与冲突契约。** 每个受影响 Fact MUST 通过唯一权威可变 Fact 聚合进行串行化。每次聚合变更 MUST 单调递增 `aggregate_revision`。CAS MUST 使用 `expected_revision` 与当前 `aggregate_revision` 比较；不可变 `FactRevisionRef` 及单独保存的 `current_fact_revision_ref` MUST NOT 作为 CAS token。每个撤回批次 MUST 基于最新已提交的来源级 Evidence 撤回集合和聚合状态计算。多个批次并发影响同一 Fact 时，只有 `expected_revision` 与当前聚合修订匹配的批次才可提交。失败批次 MUST 收到可审计的陈旧修订冲突，MUST NOT 发布陈旧支撑状态或可见性结果。发生冲突后，必须基于最新已提交撤回集合及聚合修订，重新计算完整受影响 EvidenceLink 集合和 Fact 支撑状态，并纳入所有已独立提交的竞争撤回。EvidenceLink 失效、Fact 聚合生命周期转换、聚合修订推进及可见性影响 MUST 原子提交。若不存在任何独立有效支撑 EvidenceLink，聚合状态 MUST 为 `UNSUPPORTED`；否则 MUST 为 `REASSESSMENT_REQUIRED`。新增支撑 MUST NOT 自动将 `UNSUPPORTED` 恢复为 `ACTIVE`；必须先进入 `REASSESSMENT_REQUIRED`，完成重新评估、独立授权、V3 Attestation，并成功执行聚合 CAS，方可恢复为 `ACTIVE`。

**A2-4 撤回传播失败安全、fencing 与恢复契约。** 来源级 Evidence 撤回一经提交，所有可能受影响的 Fact MUST 立即激活 fail-closed 可见性保护。只有在基于最新已提交撤回集合完成全部受影响 EvidenceLink 和 Fact 支撑状态的全量重算，并将其与权威聚合及可见性状态原子提交后，才可解除保护。可见性 MUST 仅以 Fact 聚合为唯一权威，并携带绑定聚合修订的 fencing generation。读取方和投影 MUST 验证当前 generation；无法验证、陈旧或乱序的 generation MUST fail-closed。**撤回崩溃安全边界与读取路径保护：** 来源级撤回记录一经提交，即成为权威状态。所有可能暴露 Fact 的读取、查询、缓存、索引、导出及投影路径，除验证聚合修订与 fencing generation 外，MUST 独立校验该 Fact 所有支撑 Evidence 的权威来源级撤回状态。只要任一支撑 Evidence 已提交撤回，或无法确认其当前撤回状态，所有可能受影响的 Fact MUST fail-closed，直至完整传播和成功的聚合 CAS 均已提交。即使预期保护标记已经存在，该读取侧校验仍为强制要求，以关闭撤回提交与保护激活之间的崩溃窗口。重启恢复 MUST 对先前传播工作者执行 fencing，并 MUST 根据最新已提交的权威撤回记录重新计算受影响 Fact 集合及其支撑状态。恢复 MUST NOT 信任、续用或依赖可能不完整的保护标记或部分完成的传播计算。完整重算、EvidenceLink 失效、聚合 CAS 和可见性更新全部成功前，保护 MUST 持续有效。恢复 fencing MUST 阻止旧工作者或陈旧投影在更新的撤回或恢复 generation 之后清除保护或发布可见性。传播失败 MUST NOT 回滚不可逆的来源撤回，也 MUST NOT 将 Evidence 恢复为 `ACTIVE`。撤回批次必须全有或全无：非法目标、自引用或越界循环触发 `FAIL_CLOSED` 时，批次 MUST NOT 提交部分 EvidenceLink 失效或部分 Fact 聚合更新。领域状态 MUST 保留可审计的传播失败/冲突记录及待恢复状态。幂等恢复 MUST 根据最新已提交的来源级撤回状态重新计算完整受影响 EvidenceLink 集合及 Fact 支撑状态。只有全量重算及原子提交成功且聚合重新验证后，才可解除保护。崩溃注入验证 MUST 覆盖以下五个边界：(1) 来源撤回提交；(2) 初始可见性保护激活；(3) EvidenceLink 失效；(4) Fact 聚合 CAS；(5) 可见性更新。每个注入崩溃点之后，重启 MUST 保持 fail-closed，MUST 根据最新已提交的撤回状态恢复，并 MUST NOT 暴露任何仍依赖已撤回支撑的 Fact。


| 规则 | 触发条件 | 唯一确定输出 |
|---|---|---|
| 1. Evidence 撤回 | 一条 Evidence 记录被撤回 | 所有引用该精确 Evidence 且当前有效的 EvidenceLink MUST 确定性转为 `INVALIDATED`。此次传播仅更新关联 EvidenceLink 的生命周期/状态；EvidenceLink 失效绝不回写或修改原始 Evidence 记录本体。任何来源级撤回元数据均属于 Evidence 撤回事件本身，而非链接状态更新。 |
| 2. Fact 失去全部支撑 | 规则 1 执行后，Fact 剩余独立、有效且角色为 supporting 的 EvidenceLink 数量为零（contradicting（反驳型）与 contextual（上下文型）关联不计入支撑） | Fact 立即退出有效可见态并确定性转为受治理的 `UNSUPPORTED`。严禁继续作为有效 Fact 对外暴露。只有经过独立、明确的治理撤回/失效裁决，才可由 `UNSUPPORTED` 转为终态 `INVALIDATED`。 |
| 3. Fact 仍有独立支撑 | Fact 至少保留一条其他独立、有效且角色为 supporting 的 EvidenceLink（contradicting（反驳型）与 contextual（上下文型）关联不计入支撑） | 保留所有剩余独立有效链接及 Fact 历史；确定性设置 `REASSESSMENT_REQUIRED` 并触发重新评估。重新评估期间严禁暴露已失效链接。 |
| 4. 传播越界或身份非法 | 目标身份缺失/非法、存在自引用，或传播将越出 Phase 1 直接因果边界/引入循环 | 确定性执行 `FAIL_CLOSED`：拒绝发布、记录冲突，并提交零部分写入。 |

上述状态名称是规范性确定输出，不是实现建议。规则评估必须使用精确目标/修订身份，并遵守最新已提交的 Evidence 撤回。

Fact 生命周期状态唯一归属于可变 Fact 聚合：`UNSUPPORTED`、`REASSESSMENT_REQUIRED` 和终态 `INVALIDATED` MUST NOT 写入或原地修改不可变 FactRevision。聚合 MUST 持久化生命周期状态、单调递增的 `aggregate_revision` 和当前不可变 `FactRevisionRef`。可见性是派生投影，不是独立状态权威。撤回传播 MUST 使用 `expected_revision` 对聚合执行 CAS；陈旧批次 MUST NOT 发布状态或可见性。恢复 MUST 根据最新已提交撤回集合和聚合修订重新计算，原子提交聚合状态及可见性，并在成功前维持 fail-closed 保护。

**CandidateEnvelope 规范持久化前硬拒绝条件（六项完整条件）：** 遇到以下任一情况，CandidateEnvelope MUST 硬拒绝：
1. 来源身份缺失、非法或无法验证。不得使用 locator、URL、evidence_id 或其他记录身份替代来源身份。
2. 缺少有效 Evidence 或 EvidenceLink 绑定，或 EvidenceLink 未绑定精确目标及其不可变修订。不得推断或伪造缺失绑定。
3. **仅适用于 Fact 候选：** 绕过 Claim→Fact 准入，将 Claim 或未经准入的声明作为已采信 Fact。必须具有绑定精确 ClaimRevisionRef、FactRef 和相关证据的明确授权 Resolution，且结果为 `ACCEPTED`。仅有 ACCEPTED Resolution 是必要条件，但不足以单独授权 Fact 准入。
4. **仅适用于 Fact 候选：** 独立 V3 Attestation 缺失、无效、过期、陈旧、无法验证或未获授权。即使 Resolution 为 `ACCEPTED`，上述任一失败仍 MUST 硬拒绝。Attestation 必须独立验证其精确 Method identifier/version、适用 Scope、Attestor 授权及支持性 EvidenceLink 引用。其精确 `AuthorizationDecisionRef` 必须能够独立验证；缺失、无效、无法验证或授权不匹配均 MUST 拒绝，不得推断、制造或继承授权。
5. Domain Schema 版本非法、不受支持、无法解析或未声明。不得通过默认版本、隐式版本转换或猜测兼容性绕过验证。
6. 必填字段缺失、字段类型非法、引用不存在或不匹配、完整性校验失败，或字段及依赖完整性无法确认。

**CandidateEnvelope 适用范围与操作边界（规范性要求）。** CandidateEnvelope MUST 仅约束候选领域内容准入，即首次将新的 Fact、Claim 或 Evidence 候选写入 canonical store。上述六项 CandidateEnvelope 硬拒绝条件仅适用于该准入操作。CandidateEnvelope MUST NOT 约束既有已准入内容的生命周期转换、Evidence 源侧撤回、EvidenceLink 失效传播、Fact 支持重评、Fact 恢复、可见性恢复、迁移或历史重放。

**按候选类型区分的准入要求（规范性）。** 所有候选类型 MUST 通过适用于其类型的 CandidateEnvelope 通用门禁：已声明且受支持的 Schema、必填字段及类型、来源与来源链身份/完整性验证、该类型所需的精确引用和绑定、完整性，以及适用的准入策略授权。(1) **Fact 候选：** MUST 满足 CandidateEnvelope 全部六项硬拒绝条件；绑定精确 ClaimRevisionRef 与 FactRef 的明确授权 `ACCEPTED` Resolution，以及独立 V3 Attestation（包括精确 Method identifier/version、Scope、获授权 Attestor、支持性 EvidenceLink 引用和可独立验证的 AuthorizationDecisionRef）均为 Fact 准入的专属强制条件。(2) **Claim 候选：** 作为未经验证的命题准入；MUST 满足通用 Schema、身份、来源链、完整性及策略门禁，但 MUST NOT 被提前要求提供 Fact 专属的 `ACCEPTED` Resolution 或 V3 Attestation。(3) **Evidence 候选：** 作为来源级对象准入；MUST 满足来源身份、来源完整性、Schema、完整性及策略准入门禁，但 MUST NOT 被要求提供 Fact 专属的 `ACCEPTED` Resolution 或 V3 Attestation。

**Bug-03 操作级授权与独立校验路径（规范性要求）。**

1. **Fact 准入：** CandidateEnvelope + 明确授权的 ACCEPTED Resolution + 独立 V3 Attestation + 精确 supporting EvidenceLink 引用 + Schema 校验 + 原子准入。
2. **Evidence 源侧撤回：** 获授权的源侧撤回决定 + 保护标记 + 持久幂等记录，三者 MUST 组成单一原子源侧写集合。该事务 MUST NOT 包含任何下游 EvidenceLink 或 Fact 聚合。
3. **EvidenceLink 失效传播：** 已提交的源侧 Evidence 撤回事实即为传播授权触发条件。每个受影响聚合 MUST 通过独立持久事务处理，失效适用 EvidenceLink 并更新 Fact 聚合生命周期。MUST NOT 要求新的 Fact 准入 Attestation 或 Resolution。
4. **Fact 支持重评：** 已完成的权威重评结果 + 所需独立授权 + 有效 V3 Attestation + 针对当前 aggregate_revision 的 CAS。
5. **Fact 恢复与可见性恢复：** 已完成的重评 + 所需授权 + 有效 V3 Attestation + 针对当前 aggregate_revision 的成功 CAS。完整授权转换成功提交之前，可见性 MUST 保持 fail-closed。
6. **迁移与历史重放：** 对既有已提交记录进行完整性及 Provenance 校验 + 适用的 Schema 准入校验 + 幂等重放。迁移或重放 MUST NOT 将既有已提交记录重新解释为新的候选准入。

**强制操作分离与失败安全不变量。** 非准入操作 MUST NOT 因缺少新的 Fact 准入 Attestation 或 Resolution 而被拒绝，也 MUST NOT 被认定为绕过 CandidateEnvelope。每项操作 MUST 由自身的操作级授权证据与校验路径约束。全部六类操作 MUST 幂等；凡修改可变权威状态，MUST 受 CAS 保护；MUST 全有或全无、零部分写入；失败时 MUST fail-closed，并保留持久审计记录。下游传播 pending 或不可用时，源侧撤回 MUST 保持已提交状态及保护。EvidenceLink 传播 MUST 独立持久化且可恢复。任何操作 MUST NOT 暴露陈旧聚合状态，也 MUST NOT 在授权 CAS 成功之前恢复可见性。

准入校验、V3 Attestation 独立验证、Attestor 授权及 `AuthorizationDecisionRef` 独立验证、幂等身份/Digest 冲突检查和规范持久化 MUST 在同一个原子事务中执行。所有必需记录只有在全部验证成功后才能共同提交；任何验证失败都必须整体拒绝，不得产生部分规范记录、部分 FactRevision、悬空绑定或提前可见结果。拒绝 MUST 原子且幂等。相同幂等键和规范 payload digest 返回原结果；相同幂等键但 Digest 不同 MUST 作为可审计冲突拒绝。

## 13. 跨 Owner 权威边界（Owner B / Owner D / Owner I）

本澄清用于闭环 PR #2938 的跨 Owner 权威边界审查意见（Issue #3107），不削弱 Owner B 已确立的任何领域模型语义或领域级持久化端口义务：

- **Owner B（领域模型架构师）：** 保留对领域实体、关系、领域身份/状态语义、来源链直接因果 DAG、Claim 与 Fact 准入语义、Evidence 与 EvidenceLink 角色归属、CandidateEnvelope 候选类型区分、遗留表示隔离，以及 PR #2938 已闭环的 B 侧领域级持久化端口输入义务（记录归属、写集原子性、CAS、持久化幂等、提交/确认状态区分与恢复/重放不变量）的既有规范权威。具体后端实现与适配器符合性认证仍为独立授权的后续交付项。
- **Owner D（Memory Brain 架构师）：** 对 D 域归属的规范记忆生命周期执行、Forget 执行、逻辑 Fence 与 Cursor 语义以及可见性发布门禁（`03-memory-brain/**`）保留唯一决策权威。
- **Owner I（安全与治理架构师）：** 对身份认证、授权（`AuthorizationDecisionRef` 签发与策略评估）、`PermissionEpoch`、撤销以及保留/全局 Forget 策略治理（`09-security-governance/**`）保留唯一决策权威。持久化层校验或存储 `AuthorizationDecisionRef` 绝不转移或伪造 Owner I 授权权威。
- **跨 Owner 物理一致性层（`10-storage-consistency/**`）：** `10-storage-consistency/**` 为跨 Owner 物理一致性与存储执行层（物理事务执行与证据），其机制必须尊重各逻辑 Owner 的独立权威（D 的逻辑 Fence/Cursor、E 的编译器/准入、G 的 ContextVersion/交付、I 的授权/PermissionEpoch/保留策略），绝不替代或转移任何逻辑 Owner 权威。
- **限定范围的批准状态（`PROPOSED / PENDING D/I RATIFICATION`）：** 上述 Owner B 已闭环的领域级义务在 Owner B 领域模型范围内保持既有规范权威。仅严格限定于 Bug-03 A2-4 及 §5B（`LineageCompactionCheckpoint` Forget 擦除/替代）中跨越 Owner D 或 Owner I 权威边界的跨 Owner 执行与决策部分——具体包括跨越规范存储边界的 D 域 Forget/撤回执行、检查点原子 CAS 替代/清除与传播、D 域逻辑栅栏（fencing）代次生成与可见性发布门禁，以及 I 域授权、撤销、`normalized_key` 隐私分类/假名化与保留策略决策门禁——归类为 **`PROPOSED / PENDING D/I RATIFICATION`**；在记录明确的双边 D/I 批准前，不单方面确立、冻结或替代 Owner D 或 Owner I 规范契约。
<!-- Aimba-Supersedes-Reconciliation: #3971 (57752862f0ec8f6a526a3575615e8c2d487c012e) -->
