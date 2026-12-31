---
document_metadata:
  steward: "B Owner / Domain Model Architect"
  domain: "domain-model"
  role: "design-specification"
  lifecycle:
    approval:
      decision_status: "Draft"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #1159"
        - "14-ai-development/work-items/AID-2027-1065/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Records Owner Decision D-1 for Issue #1159 as a standalone domain-model contract; formal post-PR Owner ratification pending."
    usage_status: "Active"
    modification_status: "Unchanged"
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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "relation-revision-identity"
      - "historical-reference"
      - "relation-revision-ref"
      - "domain-model"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "02-domain-model/relation-revision-identity-and-historical-reference-contract.md"
    en: "docs/en/02-domain-model/relation-revision-identity-and-historical-reference-contract.md"
    zh-CN: null
    mirrors: []
---

# 关系修订标识与精确历史引用契约

- Work Item：`AID-2027-1065`（Issue `#1159`，Owner Decision `D-1`，Frame `#1099`）
- 源规范：[主规范文档](../../../02-domain-model/relation-revision-identity-and-historical-reference-contract.md)
- 源版本：d49fbf54daeb7d1a04933a430713e3e2314529dd
- Owner：B — Domain Model Architect
- 状态：PROPOSED — 纯领域模型架构规格；未授权任何 Rust 代码或 DDL 变更
- 基线：`6981b9e68e08f44008cd4b823d2a2f4e0d14cde4`
- 语言配对：本文、`02-domain-model/relation-revision-identity-and-historical-reference-contract.md` 与 `docs/en/02-domain-model/relation-revision-identity-and-historical-reference-contract.md` 具有相同规范语义

## 1. 目标、范围与权责边界

本规格定义不可变 `Relation`（关系）修订标识、期望版本头指针推进、精确历史引用钉定，以及跨版本化领域对象的统一版本形态对齐契约。本文完整记录 Owner Decision `D-1`（`DECIDED`，Issue `#1159`，Frame `#1099`），并与 `02-domain-model/relationships-and-provenance.md`、`02-domain-model/core-entities.md` 及 `02-domain-model/domain-model-overview.md` 保持规范性同步。

- **范围内**：`Relation` 的稳定逻辑标识与不可变修订状态切分；带父指针的修订血缘与期望版本并发控制；`MemoryVersion` 中精确 `RelationRevisionRef` 钉定与显式实时头引用的区分；规范版本化对象清单对齐（`Entity`、`Relation`、`Provenance`、`ConflictSet` 与 `Memory`、`Context`、`Claim`、`Fact` 保持一致）；`RelationRevisionRef` 参与溯源、鉴权与 Forget 遍历；以及约束性合规不变量。
- **范围外**：不规定 Rust 结构体/枚举/字段名、物理数据库 Schema、SQL DDL、存储索引或运行时线协议编码。本规格未授权任何 `crates/**` 变更。
- **跨 Owner 权责边界**：
  - **Owner B（Domain Model Architect）** 独占领域语义标识、修订不可变性、引用钉定语义与规范对象不变量的裁决权。
  - **Owner D（Memory Brain Architect）** 独占 D 域规范记忆生命周期执行、Forget 执行（`ForgetOperationId` / `ForgetFence` 及依赖清单契约）、逻辑 Fence 与 Cursor 语义以及可见性发布门禁（`03-memory-brain/**`）的裁决权，与 `02-domain-model/relationships-and-provenance.md` §13 及 `09-security-governance/forget-retention-backup-and-erasure-policy.md` §2 保持一致。
  - **跨 Owner 物理一致性层（`10-storage-consistency/**`）** 负责跨 Owner 物理持久化、物理事务/提交执行、CAS/MVCC 存储强制与恢复机制；其机制必须尊重各逻辑 Owner 的独立裁决权（Owner B 的领域语义、Owner D 的规范生命周期与逻辑 Fence/Cursor、Owner G 的 `ContextVersion` 以及 Owner I 的鉴权与 Forget/保留策略），不得替代或转移任何逻辑 Owner 的裁决权。
  - **Owner G（Memory Context Architect）** 独占 `06-memory-context/context-versioning.md` 及既有 `ContextVersion`（`context_version_id`、`parent_version_id`）契约的裁决权。
  - **Owner I（Security / Authorization & Forget Policy）** 独占访问控制策略求值、租户/作用域强制与 Forget/擦除保留策略的裁决权。

## 2. 统一版本形态原则

AiMemoryBrainArchitecture 规范领域模型中的每一个版本化领域对象都必须遵循统一的版本形态，与既有的 `ClaimRevision` 模式（`revision_ref`、`<object>_ref`、`parent_revision_ref`）保持一致：

1. **稳定逻辑标识（`<Object>Ref`）**：在整个生命周期中永久且不可变地标识同一个逻辑对象。
2. **不可变修订记录（`<Object>Revision`）**：一次写入的不可变快照，记录对象在血缘中某一特定时刻的语义状态。
3. **不可变修订引用（`<Object>RevisionRef`）**：唯一指向某个精确 `<Object>Revision` 的版本引用。
4. **显式父指针（`parent_revision_ref`，或 `MemoryVersion` 与 `ContextVersion` 上既有规范别名 `parent_version_id`）**：每一个版本化对象修订都必须声明显式可空父修订指针（仅初始修订 `revision = 1` 时为 `null`/空，后续每个修订必须指向其紧邻前驱的 `<Object>RevisionRef`）。新增与对齐的修订契约（含 `RelationRevision`）必须命名为 `parent_revision_ref`；`02-domain-model/core-entities.md` §4 中既有的 `MemoryVersion` 与 Owner G 管理的 `ContextVersion`（`06-memory-context/context-versioning.md`）均通过其已确立的 `parent_version_id` 字段满足同一不变量，不得静默改名。

规范领域模型中任何新增或已对齐的版本化对象修订契约均严禁缺少显式父修订指针（`parent_revision_ref`，或既有 `MemoryVersion` 与 Owner G `ContextVersion` 上保留的 `parent_version_id`）；§6 中标记为“目标对齐”的对等对象在正式迁移前继续受各自既有规范约束。

## 3. 关系标识与不可变修订状态切分

`Relation` 必须严格区分稳定标识与不可变修订状态：

- **`RelationRef`（稳定标识）**：永久标识同一逻辑关系。对单一逻辑关系的任何语义变更都必须在同一 `RelationRef` 下创建新的 `RelationRevision`；严禁采用“每次语义变更生成新 `RelationRef` 标识”的设计方案。唯一允许生成新 `RelationRef` 标识的受控边界是原子端点生命周期拓扑转换（依据 `02-domain-model/relationships-and-provenance.md` §3 的 Entity 端点 `split`、多边替代，或产生新合并后继边的 Entity 端点 `merge` 场景）：此时每条受影响的活跃 `Relation` 仍在其自身线性修订链上追加终态 `superseded` `RelationRevision`，并显式链接至其后继 `RelationRef`。
- **`RelationRevision` 与 `RelationRevisionRef`（不可变修订）**：同一 `RelationRef` 上的每次语义或生命周期变更都产出一个新的不可变 `RelationRevision`，由唯一的 `RelationRevisionRef` 寻址。

### 3.1 字段分区矩阵

| 分区 | 可变性 | 规范逻辑属性 |
| --- | --- | --- |
| **稳定标识**（`RelationRef`） | 关系全生命周期不可变 | `RelationRef`、`relation_type` 名称、`scope_refs` 归属作用域 |
| **单修订不可变状态**（`RelationRevision`） | 修订创建即冻结；严禁就地修改 | 端点（带类型的源/目标指代对象）、关系类型定义版本（`relation_type_version`：同时提供时以 `RegistrySnapshotRef` 为权威；裸 `SemVer` 必须唯一解析至不可变注册表快照，否则 fail-closed）、方向性、限定符、有效时间（`valid_from`、`valid_to`）、认识论状态、证据/溯源引用、生命周期状态 |

`RelationRevision` 中的任何语义字段均不得就地修改。更改端点、升级类型定义版本、调整方向性或限定符、修改有效时间、更新认识论状态、增删证据/溯源引用或转换生命周期状态，都必须生成新的 `RelationRevision`。

## 4. 血缘、期望版本并发控制与生命周期转换

### 4.1 父指针血缘与单调修订号

- 每个 `RelationRevision` 必须携带 `parent_revision_ref` 以及归属于其 `RelationRef` 的严格单调递增整数 `revision`（`1, 2, 3, ...`）。
- 修订 `1` 的 `parent_revision_ref = null`。对于任意修订 `k > 1`，其 `parent_revision_ref` 必须等于修订 `k - 1` 的 `RelationRevisionRef`。

### 4.2 期望版本头指针推进

- 关系的当前头指针记录该 `RelationRef` 最新已提交的 `RelationRevisionRef` 与 `revision`。
- 与乐观期望版本并发契约（`#1109`）保持一致，每次头指针推进都必须显式携带期望头版本（`expected_head_revision_ref` / `expected_revision`）。
- 若提交时期望头版本与当前头指针不匹配，头指针推进必须 fail-closed 拒绝陈旧期望，且不得修改当前头指针或历史修订。严禁静默后写覆盖（last-writer-wins）。

### 4.3 纠错、取代、撤回与恢复

- **纠错（Correction）**：修正任何语义属性（端点、限定符、有效时间、认识论状态或证据引用）必须追加新的 `RelationRevision`，并将其 `parent_revision_ref` 指向先前头修订。
- **取代（Supersession，含与 `02-domain-model/relationships-and-provenance.md` §3 端点合并/拆分语义对齐）**：取代关系状态必须在既有 `RelationRef` 上通过 `parent_revision_ref` 追加新的 `RelationRevision`（`lifecycle_state = superseded`），不得覆盖或就地修改先前快照。当 Entity 端点 `merge` 或 `split` 影响活跃 `Relation` 时，该 `Relation` 须在同一原子事务中追加 `superseded` `RelationRevision`，记录显式后继引用及无歧义的端点到后继端点映射；若端点 `split` 产生多条替代关系（1 对 N 拓扑），每条替代边作为独立 `RelationRef` 创建（初始 `revision = 1`、`parent_revision_ref = null`），并携带指向被取代 `RelationRevisionRef` 的显式前驱血缘；若端点 `merge` 合并或替代活跃 `Relation`（N 对 1 或 1 对 1 拓扑），每条被取代的 `Relation` 在自身链上追加终态 `superseded` `RelationRevision`，显式指向既有存续 `RelationRef`（该 `RelationRef` 追加新 `RelationRevision` 记录合并后端点与前驱血缘）或新创建的后继 `RelationRef`（`revision = 1`、`parent_revision_ref = null`，携带指向全部被取代 `RelationRevisionRef` 的显式前驱血缘）。
- **撤回（Retraction）**：撤回关系必须记录为新的生命周期 `RelationRevision`（如 `retracted`）并链接到先前头修订，以便历史审计能够同时重建撤回前与撤回后的状态。
- **禁止就地恢复（No In-Place Reinstatement）**：严禁就地修改以清除撤回标记或覆写早期修订。任何策略允许的恢复都必须表示为链接到当前头修订的新父指针 `RelationRevision`，在血缘历史中完整保留撤回区间。

### 4.4 跨标识拓扑血缘（`RelationTopologyTransition`）

由于 `parent_revision_ref` 严格仅链接**同一** `RelationRef` 线性链内的相邻修订（且新创建的后继 `RelationRef` 在 `revision = 1` 时 `parent_revision_ref = null`），Entity `merge`（N 对 1 / 1 对 1）与 `split`（1 对 N）产生的跨标识拓扑血缘严禁重载到 `parent_revision_ref` 中。每次跨 `RelationRef` 的端点拓扑转换都必须在与终态 `superseded` 前驱修订及后继修订相同的原子 CAS 事务中，写入一条不可变的逻辑 **`RelationTopologyTransition`** 记录：

- **`transition_id`**：稳定的不可变转换标识（`OpaqueId`），用于审计索引与幂等重试去重。
- **`transition_kind`**：受控枚举（`merge`、`split`、`replace`）。
- **`predecessor_revision_refs`**：非空 `RelationRevisionRef[]`，精确钉定参与本次转换的全部终态 `superseded` 前驱修订。
- **`successor_revision_refs`**：非空 `RelationRevisionRef[]`，精确钉定本次转换产生的全部存续或新创建的后继修订。
- **`endpoint_successor_mapping`**：显式、无歧义的映射，将每个被取代的端点引用映射至其后继 `Entity` 端点引用及对应的后继 `RelationRevisionRef`。
- **`reason` 与 `provenance_ref`**：可审计的转换原因、触发本次 Entity 合并/拆分的溯源引用以及提交时间戳（`committed_at`）。
- **Fail-Closed 与遍历绑定**：若任一前驱头指针期望过期，或任一后继引用 / `endpoint_successor_mapping` 条目无法确定性校验，整个转换必须 fail-closed、实现零部分写入并保留可审计失败记录。已提交的 `RelationTopologyTransition` 记录永久不可变，纳入溯源（Provenance）遍历以及 **Owner D / Owner I** 的 Forget 依赖遍历，确保跨标识血缘确定性可审计与可擦除。

## 5. 精确历史引用与实时头引用

### 5.1 `MemoryVersion` 的钉定规则

- 对于任何其语义解释、有效性、认识论权重或推导依赖关系状态的引用，`MemoryVersion` 必须钉定**精确的 `RelationRevisionRef`**。
- 钉定精确 `RelationRevisionRef` 可保证确定性的历史回放：同一 `RelationRef` 后续的纠错、取代或撤回不会追溯改变已提交 `MemoryVersion` 的语义。

### 5.2 实时头消费者的独立字段规则

- 仅当消费者明确意图读取关系的**当前**头状态（例如实时图谱浏览或当前视图投影）时，才允许引用裸 `RelationRef`。
- 任何允许裸 `RelationRef` 的契约或 Schema 都必须使用**独立、显式区分的字段名**（如 `current_relation_ref` 或 `live_relation_ref`），严禁复用或重载历史修订钉定字段（`relation_revision_ref`）来混装修订引用与裸逻辑标识。

### 5.3 旧版历史引用迁移与不可还原历史引用

- 在 `D-1` 之前按旧版裸 `OpaqueId[]` 模型写入的历史 `MemoryVersion.relation_refs` 记录，在迁移、回填或历史回放期间严禁静默绑定至关系的当前实时头（`RelationRef` head）。
- 仅当能够确定性且可验证地还原该 `MemoryVersion` 提交时刻生效的确切 `RelationRevision`（例如仅存在单一不可变修订，或存在权威审计/时间证明唯一确定该修订）时，才允许将旧版 `OpaqueId` 引用升级为精确 `RelationRevisionRef`。
- 凡无法确定性还原其确切历史 `RelationRevisionRef` 的旧版引用（例如底层关系在 `D-1` 之前经历过多次未版本化的语义修改），历史回放与迁移必须将其显式保留为不可还原状态（`UNKNOWN` / `UNRESOLVABLE_LEGACY_REF`）并附带可审计溯源，严禁伪造精确修订钉定或回退至实时头。

## 6. 规范版本化对象清单对齐

为消除领域文档体系中的版本化模型割裂（与 `02-domain-model/relationships-and-provenance.md` 及 `02-domain-model/domain-extension-boundary.md` 互补），下表记录全部八类版本化领域对象的规范修订形态对齐：`Relation` 由本契约（`D-1`）完整规范定义；`02-domain-model/core-entities.md` 中的既有字段名（如 `MemoryVersion.parent_version_id`）予以保留而不静默改名；Owner G 既有的 `ContextVersion`（`06-memory-context/context-versioning.md`，含 `context_version_id` 与 `parent_version_id`）在 Owner G 权责下完整保留而不静默改名；其余 Owner B 对等对象（`Entity`、`Provenance`、`ConflictSet`）继续受各自既有规范约束（下表目标修订形态用于后续独立契约迁移，不静默覆盖 `ConflictSet(..., aggregate_revision)` 等既有定义）：

| 规范对象 | 稳定标识 | 不可变修订 | 修订引用 | 父指针 | `D-1` 对齐状态 |
| --- | --- | --- | --- | --- | --- |
| `Memory` | `MemoryRef`（`memory_id`） | `MemoryVersion` | `MemoryVersionRef`（`memory_version_id`） | `parent_version_id`（父指针语义已对齐） | 既有（`core-entities.md` §4） |
| `Context` | `ContextRef`（`context_id`） | `ContextVersion` | `ContextVersionRef`（`context_version_id`） | `parent_version_id`（父指针语义已对齐，Owner G） | 既有（`06-memory-context/context-versioning.md`） |
| `Claim` | `ClaimRef` | `ClaimRevision` | `ClaimRevisionRef` | `parent_revision_ref` | 已对齐（既有） |
| `Fact` | `FactRef` | `FactRevision` | `FactRevisionRef` | `parent_revision_ref` | 已对齐（既有） |
| `Entity` | `EntityRef` | `EntityRevision` | `EntityRevisionRef` | `parent_revision_ref`（目标对齐） | 由 `D-1` 对齐目标形态 |
| `Relation` | `RelationRef`（`relation_id`） | `RelationRevision` | `RelationRevisionRef`（`relation_revision_ref`） | `parent_revision_ref` | 由 `D-1` 规范定义 |
| `Provenance` | `ProvenanceRef` | `ProvenanceRevision` | `ProvenanceRevisionRef` | `parent_revision_ref`（目标对齐） | 由 `D-1` 对齐目标形态 |
| `ConflictSet` | `ConflictSetRef` | `ConflictSetRevision`（目标形态） | `ConflictSetRevisionRef`（目标形态） | `parent_revision_ref`（目标对齐） | 目标形态（留待后续 Owner B 专项迁移；现行规格保留 `aggregate_revision`） |

## 7. 溯源、鉴权与 Forget 遍历集成

精确的 `RelationRevisionRef` 标识作为一等节点参与跨领域治理与生命周期遍历：

- **溯源遍历**：推导记录与证据链引用精确 `RelationRevisionRef`，使血缘核查严格绑定到得出结论当时的端点、限定符、有效时间与认识论状态。
- **鉴权遍历**：Owner I 的作用域与主体鉴权检查同时评估关系的稳定 `scope_refs` 归属作用域及目标 `RelationRevisionRef` 的不可变端点与证据引用；扩大或缩小作用域必须通过经授权的新关系或策略受控边界转换完成，不得静默修改 `scope_refs`。
- **Forget 与擦除遍历**：精确 `RelationRevisionRef` 依赖识别归入 **Owner D** 的规范 Forget 目标/依赖清单契约与逻辑 Forget 执行/围栏路径（`09-security-governance/forget-retention-backup-and-erasure-policy.md` §2），并受 **Owner I** 的鉴权、目标清单策略与 Forget/保留策略约束（物理存储/备份擦除由跨 Owner 的 `10-storage-consistency/**` 层与存储/备份运维方执行），使墓碑化或擦除按修订粒度确定性生效，而不静默破坏无关历史引用。

## 8. 约束性合规不变量与红线用例

在仓库当前纯架构文档阶段（`crates/**` 冻结，本 PR 未授权可执行 Rust 测试改动），本契约将以下五项合规不变量（覆盖 Issue `#1159` 关于端点、限定符、证据、词表与生命周期的历史可复现性验收标准）规范绑定为下游规格及未来 `crates/**` 实现获授权后测试套件的强制验收门禁：

1. **`relation_revision_rejects_stale_expected_head`（必选红线用例）**：给定当前头修订为 `revision = k`（`RelationRevisionRef = R_k`）的 `RelationRef`，任何携带 `expected_revision < k` 或 `expected_head_revision_ref != R_k` 的新 `RelationRevision` 提交请求都必须 fail-closed 拒绝；当前头指针必须保持 `R_k`，且不得暴露任何部分修订。
2. **`all_versioned_objects_declare_parent_revision_ref`（必选合规断言）**：每一个已对齐的版本化规范对象类型（`Memory`、`Context`、`Claim`、`Fact`、`Relation`）以及任何新增或完成专项迁移的对等修订契约（`Entity`、`Provenance`、`ConflictSet`）都必须声明显式父修订指针（`parent_revision_ref`，或既有 `MemoryVersion` 与 Owner G `ContextVersion` 上保留的规范别名 `parent_version_id`）；任何已对齐或新增版本化修订契约遗漏父修订指针的均必须判定合规校验失败。
3. **`relation_semantic_change_preserves_stable_relation_ref`**：更新端点、类型定义版本、方向性、限定符、有效时间、认识论状态、证据/溯源引用或生命周期状态时，必须保持 `RelationRef`、`relation_type` 与 `scope_refs` 不变，同时分配新的 `RelationRevisionRef`（`revision = k + 1` 且 `parent_revision_ref = R_k`）。
4. **`relation_revision_immutable_no_in_place_reinstatement`**：已撤回或已被取代的 `RelationRevision` 快照必须保持语义严格不可变；任何恢复都必须追加带父指针的新修订，严禁就地修改历史修订。
5. **`memory_version_pins_exact_relation_revision_ref_distinct_from_live_ref`**：历史 `MemoryVersion` 对关系的引用必须专一绑定 `RelationRevisionRef`；裸 `RelationRef` 指针只能出现在显式隔离的实时头字段中。
