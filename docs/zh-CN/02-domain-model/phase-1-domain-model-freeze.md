---
document_metadata:
  steward: "Architecture Governance"
  domain: domain-model
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "6378d6584d805b51e028ab6933cc92c32e71e7cd9342c01775cf3ec3058b1c8c"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
    evidence_verification:
      verification_status: Unverified
      last_verification_note: "Owner-authorized classification direction for AID-2026-11-26-GOV-DOC-01; this is not a formal approval record. Pre-metadata content blob: 6a6d8f3342974b3d3bb454a638b8029d397bd95fd574853f66199f6213f01484. Phase 1 semantic freeze does not authorize runtime implementation or deployment. Approval remains Draft; evidence verification remains Unverified."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Phase 1 domain model freeze"
    canonical_scope_id: domain-model/phase-1-domain-model-freeze
    canonical_scope_keywords:
      - phase-1
      - domain-freeze
      - domain-semantics
      - implementation-binding
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "02-domain-model/phase-1-domain-model-freeze.md"
    en: "docs/en/02-domain-model/phase-1-domain-model-freeze.md"
    zh-CN: null
---
# Phase 1 领域模型冻结

**状态：** Draft（与 frontmatter `decision_status: Draft` 一致；Phase 1 实现范围语义已收敛、正式 Owner 核准待定；全局未决决策继续保持 OPEN/CANDIDATE/TO_VALIDATE）。  
**文档：** DOMAIN-MODEL-001 Phase 1 实现冻结  
**Owner：** Memory Domain Model（MB-01）

## 1. 冻结边界

Phase 1 只冻结以下最小领域闭环所需语义：

`Event -> Memory -> MemoryVersion -> Claim -> ScopeRef -> Provenance reference -> Queryable canonical state`。

本文件不冻结 ID 生成算法、BMCP Wire Format、SQLite DDL、Vector/Graph Index、LLM/Embedding Provider、物理 Forget 语义、Permission Policy Language 或分布式部署。

## 2. 规范领域对象

规范原文定义了七个 Phase 1 领域对象章节（2.1–2.7）。本镜像已补齐这些章节及其对象名称。下方 2.8–2.9 是对本指南提及的其他 Evidence、Provenance、Scope、Actor 和 Temporal 引用的解释性归组，不会向规范 Phase 1 冻结增加对象或扩大其范围；规范原文仍为权威依据。

Phase 1 使用 Event、Memory、MemoryVersion、Claim、ClaimRevision、Fact、FactRevision、Entity、Relation、Evidence、Provenance、MemorySource、MemoryContext、ContextEntry、ScopeRef、ActorRef 和 TemporalRef。

Claim 表示命题身份及不可变 ClaimRevision 历史。

Fact 是引用精确 ClaimRevision 值的独立受治理 Attestation 对象。

Fact 不等同于客观真理、Confidence 或 Verified Claim 状态。

本次收敛决策取代此前 Phase 1 文档中相冲突的语义描述。

本决策仅确定语义方向，不批准物理 Schema、DDL、公开 API、Wire 契约、生产安全材料或实现符合性。

### 2.1 OpaqueId

所有领域 ID 都是不透明标识：不携带业务语义、不由显示名称推导，并且在其定义的生命周期内不可复用。其序列化形式暂定为字符串；具体生成算法仍为 CANDIDATE。Phase 1 不允许通过 ID 的字典序、前缀或字符串内容推断业务含义。

### 2.2 ScopeRef

`ScopeRef` 是对象的命名空间/适用范围引用。

| 字段 | 约束 |
|---|---|
| `scope_id` | 必填；类型为 `OpaqueId` |
| `scope_kind` | 必填；受控枚举 |
| `namespace_key` | 必填；不得由显示名称推导 |

Phase 1 支持以下 Scope Kind：`user`、`project`、`agent`、`agent_instance`、`task`、`session`、`environment` 和 `system`。

**DECIDED：** Scope 与 Permission 分离。Domain Model 只表达 Scope 归属/适用范围，不把 Permission 或 Grant 嵌入 Memory 数据结构。

### 2.3 Event

Event 表示捕获或接收的 occurrence、observation、report、transition 或其他受治理输入。Event 不证明所表示内容为真；Event acceptance 不等于 Memory Truth。

### 2.4 Memory

Memory 是稳定、可寻址的 retained knowledge asset。Memory identity 跨版本稳定。Lifecycle 与 Claim Epistemic Status 独立。ContextEntry 不拥有 Memory，Context Remove 不是 Forget。

### 2.5 MemoryVersion

MemoryVersion 是不可变语义快照。更新只能创建 successor version。Current-version pointer 与新的 Canonical Version Commit 必须处于同一个 Canonical Transaction Boundary。并发更新必须带 expected current/parent version；stale write 返回 conflict。

### 2.6 Claim

Claim 是规范 proposition。Epistemic Status 为 Observed、Reported、Inferred、Verified、Disputed、Retracted。Confidence 不等于 Truth。冲突和撤回必须保留历史及 Evidence。

**身份边界：** Claim 命题身份跨 Memory Version 使用稳定 ClaimRef；每个不可变断言状态按 DOMAIN-MODEL-001 §2.4 使用精确 ClaimRevisionRef 标识。该语义分类已 DECIDED FOR CONVERGENCE。ID 生成算法仍为 CANDIDATE，本文件不予冻结。

### 2.7 ProvenanceRef

Phase 1 不重新定义完整 Provenance DAG；MemoryVersion 只保存不可变的 Provenance 引用。

每个 derived MemoryVersion 必须：

- 至少引用一个合法 source/provenance；或
- 明确记录 provenance unavailable 的原因；
- 不得伪造缺失的 source；
- 不得把 model/method identity 当作 truth proof。

完整 Provenance graph 留待后续 Compiler / Governance 工作。

### 2.8 Evidence and Provenance concepts

Evidence 用于支持、反驳或限定 Claim。Provenance 记录来源和派生链路。缺失 Source 必须表示为 unavailable，不得伪造。Model/Method Identity 本身不是 Truth Proof。

### 2.9 Scope / Actor / Temporal Reference

Scope 表示对象的命名空间/适用范围，并与 Permission 分离。Actor 表示操作或来源的责任主体，不是 Permission Grant。TemporalRef 保留 Event/Recorded/Valid Time 区分；Unknown Time 不是 timeless。

## 3. 必须保持的领域不变量

1. Event 与 Memory 是不同概念。
2. Memory identity 跨版本稳定。
3. MemoryVersion immutable。
4. Version Number 单调递增，Stale Write 不得覆盖新版本。
5. Scope 必须显式存在，不得由显示名称推导。
6. 不同 Scope 不得隐式合并。
7. Permission 不由 ScopeRef 推导。
8. Planned/Predicted/Attempted 不得自动成为 Completed Outcome。
9. Claim Epistemic Status 与 Memory Lifecycle 独立。
10. 缺失 Provenance 必须显式表示，不得编造。
11. Context 操作不得直接修改 Canonical Memory。
12. Domain Validation 必须确定，且不依赖 LLM/Network/Storage。

## 4. Scope Isolation

Canonical Read/Write 必须携带 resolved Scope。不同 Scope 不得隐式可见。Scoped Object 缺失 Scope 或 Scope 不明确时必须拒绝。跨 Scope Reference 必须有显式 Sharing Authorization。

Same Scope 不等于 Permission Grant；Governance 仍拥有 Authorization Authority。

## 5. Domain API 边界

未来 Domain Crate 提供纯领域类型和确定性验证，包括 Event、Memory、MemoryVersion、Claim、ScopeRef、ProvenanceRef，以及 Version/Scope Compatibility 检查。Domain 不直接操作 Storage、HTTP、LLM 或外部 Framework。

## 6. 验收标准

DM-01 Object Separation；DM-02 Version Immutability；DM-03 Version Concurrency；DM-04 Claim Semantics；DM-05 Scope Isolation；DM-06 Provenance；DM-07 Outcome Boundary；DM-08 Deterministic Validation；DM-09 Dependency Boundary；DM-10 Open-decision Hygiene。

## 7. 决策状态

**Phase 1 DECIDED：** Event/Memory/MemoryVersion/Claim 边界、稳定 Memory Identity、Immutable MemoryVersion、Expected-parent Version Transition、Scope/Permission 分离、Phase 1 Scope Isolation、Claim Epistemic/Lifecycle 分离、确定且无外部依赖的 Domain Validation。

**已 DECIDED FOR CONVERGENCE：** 跨 Memory Version 的稳定 ClaimRef 命题身份，以及 DOMAIN-MODEL-001 §2.4 的 CI-01..CI-13 分类规则。

**保持原状态：** ID Generation CANDIDATE；Relation Vocabulary OPEN；Evidence Strength TO_VALIDATE；Scope Algebra OPEN；Permission Policy Language OPEN；Physical Forget Semantics OPEN；Vector/Graph Technology 不进入 Phase 1。

## 8. 工程交接——延期，不构成授权

本节仅记录未来工程阶段的可能交接内容，不是当前实施指令或授权。

- 控制性边界为 `IMPLEMENTATION_BINDING=DEFERRED_TO_ENGINEERING_PHASE`（参见 Issue #7 和 #1197）。
- Phase 1 的 DECIDED 仅表示本文列明的领域语义已冻结为架构基线；不授权当前创建或扩展 Rust Workspace/Crate，也不授权 Brain Runtime、Storage Integration、生产实现或部署。
- 仓库中已经存在的有限 Phase 1 Rust 类型/测试属于历史工作（参见 Issue #200 记录的有界工作），不得将其解释为新工作或扩展工作的授权。
- 未来工程阶段可以重新评估 Cargo Workspace、`crates/memory-domain`、Rust 类型及 DM-01..DM-10 测试。只有工程阶段入口前提满足且取得单独、明确的 Owner 实施授权后，才能启动。
- 本 Freeze 不冻结 Crate、进程、服务或部署边界，也不授权 Storage、SQLite、Vector DB 或 Model Integration。

> 本中文文件是 `02-domain-model/phase-1-domain-model-freeze.md` 的规范双语对应版本。

## Bug-03 — Phase 1 Fact/Claim、Evidence 与 Provenance 闭环

采用 Option A+I1：Claim 是带归属、待评估的命题；Fact 是独立治理且已采信的领域断言。Claim（包括高置信度或已验证 Claim）不得未经明确授权 Resolution 直接成为、存储为或披露为 Fact。准入必须以 ACCEPTED Resolution 绑定精确 ClaimRevisionRef、稳定 FactRef、提交前 expected_revision、Scope、授权主体、理由、支持性 EvidenceLink 和 AuthorizationDecisionRef；不可变 FactRevision 保留源 ClaimRevision 与决策引用。重复、摄取、置信度或 Evidence 存在均不构成准入。
**A2-1 Resolution 并发仲裁与独立 V3 Attestation 准入（领域契约）。** 针对同一精确 `ClaimRevisionRef` 和稳定目标 `FactRef` 的并发 Resolution 尝试，MUST 由规范存储单写仲裁边界串行化。请求 MUST 携带稳定 `FactRef` 和提交前当前已提交的 `expected_revision`。`expected_revision` 是提交前的并发条件，MUST NOT 被成功事务新生成的 `FactRevision` 身份替代。成功事务 MUST 创建新的不可变 `FactRevision`；该新身份仅是成功结果身份，不是提交前输入或版本条件。`ACCEPTED` Resolution 是 Fact 准入的必要条件，但不是充分条件。创建新 FactRevision 前，事务 MUST 独立验证完整 V3 Attestation，包括精确不可变 Attestation Method 标识及版本、适用 Scope、精确 supporting EvidenceLink refs，以及独立获授权的 Attestor。I MUST 验证 Attestor 授权及精确 `AuthorizationDecisionRef`；D MUST 校验并持久化该授权引用，MUST NOT 制造或推断 Attestor 权威。缺少、非法、过期或无法验证的 Attestation 或授权 MUST 导致拒绝，且不得创建 FactRevision。授权 ACCEPTED Resolution、独立授权 Attestation、授权引用校验和新 FactRevision 创建 MUST 作为一个领域事务原子提交：要么全部成为规范记录，要么全部不提交。陈旧 `expected_revision`、基于陈旧 `FactRevision` 的决策或后到达的竞争写入，MUST 收到 stale-write rejection（陈旧写拒绝）并产生可审计的冲突结果；MUST NOT 静默覆盖或替换先赢得仲裁的 Resolution。完全相同的请求身份和规范决策摘要重放属于 idempotent replay（幂等重放）：返回原 Resolution/FactRevision 结果，不重复执行变更。同一幂等键用于同一目标但决策摘要不同，MUST 作为 conflicting-digest rejection（决策摘要冲突拒绝）拒绝并记录审计，不得视为重试。

**规范 digest 输入集合（A2-1，三语统一）：** 决策 digest MUST 且仅 MUST 覆盖以下规范输入：精确 `ClaimRevisionRef`、稳定目标 `FactRef`、提交前 `expected_revision`、`outcome`、`Attestor` 身份、精确不可变 `Attestation Method` 标识及版本、精确 `AuthorizationDecisionRef`、适用 `Scope`、`rationale` 及全部 supporting `EvidenceLink` refs。上述字段共同标识提交的完整决策意图及其授权、证据和适用范围。成功事务新生成的 `FactRevision` 仅是成功结果身份，MUST NOT 纳入该输入集合以替代提交前 `expected_revision`，MUST NOT 被解释为提交前版本条件。任何输入字段缺失、含糊或不匹配，MUST 拒绝准入。完全相同的请求身份及上述规范 digest 重放 MUST 返回原 Resolution/FactRevision 结果而不重复执行变更；同一幂等键对应不同 digest MUST 作为 conflicting-digest rejection 拒绝并记录审计。本条是领域层原子性与仲裁契约，不规定具体存储引擎或实现语言。

Evidence（来源级）拥有独立 evidence_id、来源身份/引用、kind、payload/locator、采集及记录时间、完整性摘要、采集者、Scope 和来源可用/撤回状态。EvidenceLink（关联级）拥有独立唯一 evidence_link_id、精确 evidence_ref、精确目标修订引用、支持/反驳/上下文角色、可选评估引用、创建时间、active/retracted/invalidated 生命周期及终止原因/时间。Provenance（因果级）拥有 provenance_id、target_ref、直接 source_edges、derivation_kind、method/version、derived_at、input_digest_refs、parent_provenance_refs 和不完整时的 unavailable_reason。三者身份、字段和生命周期不得混杂；链接失效不得修改来源 Evidence。

Phase 1 正式冻结有界直接因果语义：Provenance 必须声明目标和直接输入；禁止自引用 parent/source；声明的 Phase 1 血缘必须无环。循环、目标身份不合法或越出该语义边界必须 fail-closed。此前 DAG/有限环 OPEN 项现已关闭。完整图存储、全图遍历和高级图算法推迟 Phase 2；Phase 1 不要求图数据库。

Evidence 撤回的确定性状态转换（Phase 1，穷尽适用）：(1) Evidence 撤回时，所有引用该 Evidence 的有效 EvidenceLink 转换为 `INVALIDATED`；链接失效不修改原 Evidence 记录，撤回记入来源可用性元数据。(2) 规则 (1) 后 Fact 不再拥有任何独立、有效且角色为 supporting 的 EvidenceLink（contradicting（反驳型）与 contextual（上下文型）关联不计入支撑）时，立即退出有效 Fact 可见状态并转换为 `UNSUPPORTED`；不得作为有效 Fact 暴露。只有单独、明确的治理撤回/失效决策才能将 `UNSUPPORTED` 转换为终态 `INVALIDATED`。(3) Fact 仍保留至少一条其他独立、有效且角色为 supporting 的 EvidenceLink（contradicting（反驳型）与 contextual（上下文型）关联不计入支撑）时，保留其余有效链接和 Fact 历史，确定性设置为 `REASSESSMENT_REQUIRED` 并触发重新评估；重新评估期间不得暴露已失效链接。(4) 目标身份缺失/非法、存在自引用，或传播越过 Phase 1 直接因果边界/引入循环时，确定性执行 `FAIL_CLOSED`：拒绝发布、记录冲突，且不得提交任何部分写入。来源侧 Evidence 撤回（含源侧 fail-closed 保护标记、持久化传播意图与源侧幂等记录）MUST 作为独立原子事务优先提交，不得将下游 EvidenceLink、Fact 或 Claim 聚合纳入该源事务；下游传播 MUST 按受影响的每个 Fact 聚合分别在独立、幂等、全有或全无的持久化事务中提交（含该 Fact 关联的 EvidenceLink 失效、聚合状态/修订、可见性/fencing 与单聚合审计/幂等记录），与 `02-domain-model/core-entities.md` §8 的 source-first 契约一致；并发读取遵守最新已提交的 Evidence 撤回及源侧 fail-closed 保护。上述四个状态名是规范输出，不得以模糊的无支撑、待复核、失效或 fail-closed 描述替代。A2-4 中，独立有效支撑 EvidenceLink MUST 处于 `ACTIVE` 状态且角色为 `supporting`，并指向有效、`availability_state` 为 `ACTIVE` 的来源级 Evidence。独立性按来源级成对判定：只有引用不同 `evidence_id` 且不同 `source_identity` 的链接才可互相计为独立支撑；指向同一 Evidence 的多条链接，或指向具有相同 `source_identity` 的 Evidence 记录（包括重复副本或衍生副本）的多条链接，MUST NOT 互相计为独立支撑。
**Fact 聚合生命周期、撤回保护与并发仲裁（Phase 1，规范性）。** Fact 生命周期状态唯一属于可变 Fact 聚合，且仅允许 `ACTIVE`、`UNSUPPORTED`、`REASSESSMENT_REQUIRED`、`INVALIDATED`。聚合 MUST 单独保存单调递增的 `aggregate_revision` 和当前不可变 `current_fact_revision_ref`；FactRevision 本身不可变。每次聚合变更 MUST 推进 `aggregate_revision`。CAS 的 `expected_revision` MUST 对应 `aggregate_revision`，MUST NOT 使用 FactRevisionRef 作为 CAS token。可见性 MUST 以聚合为唯一权威，并携带 fencing generation；读取或投影无法验证聚合修订及 fencing generation 时 MUST fail-closed。来源撤回提交即 MUST 激活所有潜在受影响 Fact 的保护标记；只有完整重算最新撤回集合、并按受影响 Fact 聚合独立原子提交 EvidenceLink、聚合状态及可见性后才可解除。`UNSUPPORTED` 不得因新增支撑自动恢复 `ACTIVE`；新增支撑必须先进入 `REASSESSMENT_REQUIRED`，经过重新评估、独立授权、V3 Attestation 和成功的聚合 CAS 后才能恢复 `ACTIVE`。
**A2-4 独立性下限；与 §6 累加适用。** 上述 `evidence_id` 不同且 `source_identity` 不同的双条件仅为必要下限条件，必须与既有 §6 Evidence Strength、来源版本及 Provenance 祖先谱系独立性规则叠加适用，MUST NOT 取代、放宽或削弱既有规则。即使 A2-4 两个标识均不同，只要证据共享来源版本身份或 Provenance 共同祖先，MUST NOT 计为独立支撑。当来源身份、来源版本身份或 Provenance 祖先谱系无法验证时，独立性 MUST 保持 `UNKNOWN`，不得推断或提升为独立支撑。

**CandidateEnvelope 首次候选域内容准入硬拒绝条件（Phase 1，六项完整条件）：** 仅在新的 Fact、Claim 或 Evidence 候选首次进入规范存储时适用；遇到以下任一情况，CandidateEnvelope MUST 硬拒绝，且不得创建或暴露任何规范记录：
1. 来源身份缺失、非法或无法验证。不得使用 locator、URL、evidence_id 或其他记录身份替代来源身份。
2. 缺少有效 Evidence 或 EvidenceLink 绑定，或 EvidenceLink 未绑定精确目标及其不可变修订。不得推断或伪造缺失绑定。
3. **仅适用于 Fact 候选：** 绕过 Claim→Fact 准入，将 Claim 或未经准入的声明作为已采信 Fact。必须具有绑定精确 ClaimRevisionRef、FactRef 和相关证据的明确授权 Resolution，且结果为 `ACCEPTED`。仅有 ACCEPTED Resolution 是必要条件，但不足以单独授权 Fact 准入。
4. **仅适用于 Fact 候选：** 独立 V3 Attestation 缺失、无效、过期、陈旧、无法验证或未获授权。即使 Resolution 为 `ACCEPTED`，上述任一失败仍 MUST 硬拒绝。Attestation 必须独立验证其精确 Method identifier/version、适用 Scope、Attestor 授权及支持性 EvidenceLink 引用。其精确 `AuthorizationDecisionRef` 必须能够独立验证；缺失、无效、无法验证或授权不匹配均 MUST 拒绝，不得推断、制造或继承授权。
5. Domain Schema 版本非法、不受支持、无法解析或未声明。不得通过默认版本、隐式版本转换或猜测兼容性绕过验证。
6. 必填字段缺失、字段类型非法、引用不存在或不匹配、完整性校验失败，或字段及依赖完整性无法确认。

**按候选类型区分的准入要求（规范性）。** 所有候选类型 MUST 通过适用于其类型的 CandidateEnvelope 通用门禁：已声明且受支持的 Schema、必填字段及类型、来源与来源链身份/完整性验证、该类型所需的精确引用和绑定、完整性，以及适用的准入策略授权。(1) **Fact 候选：** MUST 满足上文全部六项硬拒绝条件；绑定精确 ClaimRevisionRef 与 FactRef 的明确授权 `ACCEPTED` Resolution，以及独立 V3 Attestation（包括精确 Method identifier/version、Scope、获授权 Attestor、支持性 EvidenceLink 引用和可独立验证的 AuthorizationDecisionRef）均为 Fact 准入的专属强制条件。(2) **Claim 候选：** 作为未经验证的命题准入；MUST 满足通用 Schema、身份、来源链、完整性及策略门禁，但 MUST NOT 被提前要求提供 Fact 专属的 `ACCEPTED` Resolution 或 V3 Attestation。(3) **Evidence 候选：** 作为来源级对象准入；MUST 满足来源身份、来源完整性、Schema、完整性及策略准入门禁，但 MUST NOT 被要求提供 Fact 专属的 `ACCEPTED` Resolution 或 V3 Attestation。

上述六项条件及 CandidateEnvelope 准入边界仅适用于首次候选域内容准入（新的 Fact、Claim 或 Evidence 候选首次进入规范存储）。它们 MUST NOT 管辖已准入规范内容的生命周期转换、Evidence 撤回、EvidenceLink 失效传播、Fact 支撑重评估或恢复、可见性恢复、历史重放、迁移或恢复操作。上述操作必须分别遵循其独立的操作级授权、校验、CAS/fencing、幂等性、原子性及来源完整性不变量；已存在记录的重放或迁移不得仅因执行重放或迁移而被重新分类为新候选准入。只有新引入的候选域内容才必须独立满足相应的首次准入条件。

仅对首次候选域内容准入，准入校验、V3 Attestation 独立验证、Attestor 授权及 `AuthorizationDecisionRef` 独立验证、幂等身份/Digest 冲突检查和规范持久化 MUST 在同一个原子事务中执行。所有必需记录只有在全部验证成功后才能共同提交；任何验证失败都必须整体拒绝，不得产生部分规范记录、部分 FactRevision、悬空绑定或提前可见结果。拒绝 MUST 原子且幂等。相同幂等身份和规范 Digest 返回原结果；相同幂等身份但 Digest 不同 MUST 作为可审计冲突拒绝。
