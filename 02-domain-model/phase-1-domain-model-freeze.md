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
        value: "26057d6ed552cf90b7b6a0e597b8029d397bd95fd574853f66199f6213f01484"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
    evidence_verification:
      verification_status: Unverified
      last_verification_note: "Owner-authorized classification direction for AID-2026-11-26-GOV-DOC-01; this is not a formal approval record. Pre-metadata content blob: 18b1234d0149ab3096093e073afc977e3f162d18. Phase 1 semantic freeze does not authorize runtime implementation or deployment. Approval remains Draft; evidence verification remains Unverified."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Canonical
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
    source: null
    en: "docs/en/02-domain-model/phase-1-domain-model-freeze.md"
    zh-CN: "docs/zh-CN/02-domain-model/phase-1-domain-model-freeze.md"
---
# Phase 1 Domain Model Freeze

**Status:** Draft (aligned with frontmatter `decision_status: Draft`; Phase 1 implementation scope semantically converged, formal Owner approval pending; global unresolved decisions remain OPEN/CANDIDATE/TO_VALIDATE as recorded by the domain-model documents).  
**Repository:** `oahcom/AiMemoryBrainArchitecture`  
**Purpose:** 将现有 Domain Model 规范收敛为 Phase 1 可实现、可测试、可持久化的最小领域契约。  
**Source documents:** `02-domain-model/domain-model-overview.md`, `02-domain-model/core-entities.md`, `02-domain-model/relationships-and-provenance.md`, `02-domain-model/scope-and-permission-model.md`.

## 1. Freeze boundary

Phase 1 只冻结实现最小闭环所必需的领域语义：

```
Event
  -> Memory
  -> MemoryVersion
  -> Claim
  -> ScopeRef
  -> Provenance reference
  -> Queryable canonical state
```

本文件**不**冻结：

- ID 的具体生成算法（UUIDv7 等仍为 CANDIDATE）。
- BMCP wire format。
- SQLite DDL。
- Vector / graph index。
- LLM / embedding provider。
- 物理 Forget 语义。
- 权限策略语言。
- 分布式一致性或多节点部署。

这些决策继续由原领域文档及后续 ADR 管理。

## 2. Canonical Phase 1 objects

### 2.1 OpaqueId

所有领域 ID 都是：

- 不携带业务语义；
- 不由显示名称推导；
- 在其定义的生命周期内不可复用；
- 序列化形式暂定为字符串；
- 具体生成算法保持 CANDIDATE。

Phase 1 不允许通过 ID 的字典序、前缀或字符串内容推断业务含义。

### 2.2 ScopeRef

`ScopeRef` 是对象的命名空间/适用范围引用。

最小字段：

| 字段 | 约束 |
|---|---|
| scope_id | 必填、OpaqueId |
| scope_kind | 必填、受控枚举 |
| namespace_key | 必填、不可由显示名称推导 |

Phase 1 支持以下 scope kind：

- user
- project
- agent
- agent_instance
- task
- session
- environment
- system

**DECIDED：** Scope 与 Permission 分离。Domain Model 只表达 scope 归属/适用范围，不把 permission/grant 嵌入 Memory 数据结构。

### 2.3 Event

Event 表示 Brain 捕获或接收的 occurrence、observation、report、transition 或其他受治理输入。

最小字段：

| 字段 | 约束 |
|---|---|
| event_id | 必填 |
| event_kind | 必填 |
| source_type | 必填 |
| source_id | 必填 |
| payload_ref | 必填 |
| event_time | 可为空 |
| recorded_at | 必填、不可变 |
| scope_refs | 必填、至少一个 |
| classification | 必填 |
| schema_version | 必填 |
| retention_class | 必填 |
| idempotency_key | 可按操作要求必填 |

Phase 1 classification 至少支持：

- observed
- reported
- planned
- predicted
- attempted
- outcome
- administrative
- unknown

**不变量：**

1. Event 不等于 Memory。
2. Event acceptance 不证明事件内容为真。
3. planned / predicted / attempted 不得自动升级为 outcome。
4. 相同 idempotency key 对应不同 payload digest 时必须视为冲突。

### 2.4 Memory

Memory 是稳定可寻址的 retained knowledge asset。

最小字段：

| 字段 | 约束 |
|---|---|
| memory_id | 必填、跨版本稳定 |
| memory_kind | 必填 |
| scope_refs | 必填 |
| current_version_id | 首次提交后必填 |
| lifecycle_state | 必填 |
| retention_class | 必填 |
| sensitivity | 必填 |
| created_at | 必填 |
| updated_at | 必填 |

Phase 1 lifecycle state：

- candidate
- consolidated
- active
- superseded
- archived
- forgotten

**不变量：**

- Memory identity 不随版本变化。
- Memory lifecycle 不是 truth status。
- Context Entry 不拥有 Memory。
- Context Remove 不等于 Forget。

### 2.5 MemoryVersion

MemoryVersion 是 Memory 的不可变语义快照。

最小字段：

| 字段 | 约束 |
|---|---|
| memory_version_id | 必填 |
| memory_id | 必填 |
| version_number | 从 1 开始，单调递增 |
| parent_version_id | 初始版本为空，其余必填 |
| created_at | 必填 |
| author_kind | 必填 |
| change_reason | 必填 |
| claims | 必填，可包含多个 Claim |
| provenance_refs | 必填 |
| content_digest | 必填 |
| schema_version | 必填 |

**DECIDED：**

- Version 不允许原地修改。
- 新状态通过创建 successor version 实现。
- 当前版本指针与新 Version 的 canonical commit 必须属于同一事务边界。
- 并发更新必须带 expected current/parent version；过期写入返回 conflict，而不是覆盖。

### 2.6 Claim

Claim 是 Memory 中的 canonical proposition。

Phase 1 最小字段：

| 字段 | 约束 |
|---|---|
| claim_id | 必填 |
| subject_ref | 必填 |
| predicate | 必填 |
| object_value | 必填 |
| polarity | 必填 |
| epistemic_status | 必填 |
| confidence | 可为空 |
| valid_time | 可为空 |
| asserted_at | 必填 |
| scope_refs | 必填 |
| qualifiers | 必填 |

Phase 1 epistemic status：

- observed
- reported
- inferred
- verified
- disputed
- retracted

**不变量：**

- Claim 是 proposition，不是 source。
- Confidence 不等于 truth。
- Verified 必须存在相应 method/evidence 语义；仅高 confidence 不得自动 Verified。
- Disputed 必须保留相互冲突的位置或 dispute record。
- Retracted 保留历史断言及撤回原因。

**Phase 1 identity boundary：**

**身份边界：** Claim 命题身份跨 MemoryVersion 使用稳定 ClaimRef；每个不可变断言状态按 DOMAIN-MODEL-001 §2.4 使用精确 ClaimRevisionRef 标识。该语义分类已 DECIDED FOR CONVERGENCE。分类规则遵循 `docs/zh-CN/02-domain-model/domain-model-overview.md` §2.4 / DOMAIN-MODEL-001 §2.4（CI-01–CI-13）。ID 生成算法仍为 CANDIDATE，本文件不予冻结。

### 2.7 ProvenanceRef

Phase 1 不重新定义完整 Provenance DAG；MemoryVersion 只保存不可变的 provenance references。

每个 derived MemoryVersion 必须：

- 至少引用一个合法 source/provenance；
- 或明确记录 provenance unavailable reason；
- 不得伪造缺失 source；
- 不得把 model/method identity 当成 truth proof。

完整 Provenance graph 留待后续 Compiler / Governance 实现。

## 3. Domain invariants required by Phase 1

实现必须保证：

1. Event 与 Memory 是不同 aggregate/concept。
2. Memory identity 跨 Version 稳定。
3. MemoryVersion immutable。
4. Version number 对单个 Memory 单调递增且不复用。
5. Stale version update 不得覆盖最新版本。
6. ScopeRef 必须显式存在，不能从 display name 推断。
7. 不同 scope 的 Memory 不得因相同文本、相同 label 或相同 Agent name 自动合并。
8. Permission 不由 ScopeRef 推导。
9. Planned / predicted / attempted 不得自动成为 completed outcome。
10. Claim epistemic status 与 Memory lifecycle 独立。
11. Provenance 缺失必须显式表示，不得编造。
12. Unknown time 不得解释为 timeless。
13. Context 操作不得直接修改 Canonical Memory。
14. Domain validation 必须是确定性的，并且不依赖 LLM。
15. Domain object 不得依赖 SQLite、HTTP、Agent framework 或具体模型实现。

## 4. Scope isolation contract for Phase 1

Phase 1 的 canonical read/write 必须带 resolved scope。

最小安全规则：

```
same scope      -> eligible for domain-level access
different scope -> not implicitly visible
ambiguous scope -> reject
missing scope   -> reject for scoped objects
```

这不是完整 Permission Policy。

Permission 仍由 Governance 层决定；因此：

> “同 Scope”只表示语义上允许进入同一命名空间，不代表当前 Actor 自动拥有 read/write 权限。

Phase 1 的 Scope isolation acceptance 至少覆盖：

- Agent A / Environment A 不可通过普通查询读取 Environment B 的 memory。
- 相同 Agent identity + 不同 Environment Scope 不得自动合并。
- 未解析 Scope 的对象不得进入 canonical scoped store。
- 跨 Scope reference 必须有显式 sharing semantics；没有则拒绝。
- Scope filtering 必须在 query result 形成之前生效。

## 5. Phase 1 domain API boundary

Domain crate 后续只提供纯领域语义和类型/验证能力，不直接操作存储。

目标接口形态：

```text
Event
Memory
MemoryVersion
Claim
ScopeRef
ProvenanceRef

validate_event(...)
validate_memory(...)
validate_memory_version(...)
validate_claim(...)
validate_scope(...)
check_version_transition(...)
check_scope_compatibility(...)
```

Storage、Compiler、Runtime、Governance 通过 application ports 调用这些能力。

## 6. Acceptance evidence

Phase 1 Domain Model 单元验收：

| ID | 验收项 | 必须证明 |
|---|---|---|
| DM-01 | Object separation | Event / Memory / Version / Claim 可独立表达 |
| DM-02 | Version immutability | 更新只能产生 successor Version |
| DM-03 | Version concurrency | stale parent/current version 被拒绝 |
| DM-04 | Claim semantics | epistemic status 与 lifecycle 分离 |
| DM-05 | Scope isolation | 不同 scope 不会隐式可见/合并 |
| DM-06 | Provenance | derived object 必须有 lineage 或明确 unavailable |
| DM-07 | Outcome boundary | plan/prediction/attempt 不升级为 outcome |
| DM-08 | Determinism | domain validation 不依赖模型或外部服务 |
| DM-09 | Dependency boundary | domain 层不依赖 SQLite/HTTP/LLM |
| DM-10 | Open-decision hygiene | 未决事项（ID generation 及 §7 列出的其余未决项）不得被实现偷偷冻结；已 DECIDED FOR CONVERGENCE 的稳定 Claim identity / ClaimRevision 语义不得再作为未验证项 |

## 7. Decision status after this freeze

本单元将以下内容作为 **Phase 1 DECIDED implementation contract**：

- Event / Memory / MemoryVersion / Claim 的边界；
- Memory identity 跨版本稳定；
- MemoryVersion immutable；
- version transition 的 expected-parent 语义；
- Scope 与 Permission 分离；
- Phase 1 scope isolation baseline；
- Claim epistemic status 与 Memory lifecycle 分离；
- Domain validation 的纯函数/无外部依赖边界；

以下状态**不变**：

- ID generation：CANDIDATE；
- Relation vocabulary：OPEN；
- Evidence strength formula：TO_VALIDATE；
- Scope algebra：OPEN；
- Permission policy language：OPEN；
- Physical Forget semantics：OPEN；
- Vector/Graph technology：未进入 Phase 1。

## 8. Engineering handoff — deferred, not authorized

本节仅记录未来工程阶段的候选交接内容，不是当前实施指令或授权。

- `IMPLEMENTATION_BINDING=DEFERRED_TO_ENGINEERING_PHASE`（控制性实施授权边界，参见 Issue #7 与 #1197）。
- Phase 1 的 DECIDED 仅表示本文件列明的领域语义已冻结为架构基线；不授权当前创建或扩展 Rust workspace/crate，不授权 Brain runtime、storage integration、生产实现或部署。
- 仓库中已经存在的有限 Phase 1 Rust 类型/测试工作属于历史工作（相关有界工作见 Issue #200），不得将其解释为当前或后续工作的自动授权。
- 未来工程阶段可重新评估 Cargo workspace、`crates/memory-domain`、Rust 类型及 DM-01..DM-10 测试；只有在工程阶段入口条件满足并取得单独、明确的 Owner 实施授权后，方可启动。
- 本 Freeze 不冻结 crate、进程、服务或部署边界，也不构成 Storage、SQLite、Vector DB 或模型集成授权。

## Bug-03 — Phase 1 Fact/Claim、Evidence 与 Provenance 闭环

采用 Option A+I1：Claim 是带归属、待评估的命题；Fact 是独立治理且已采信的领域断言。Claim（包括高置信度或已验证 Claim）不得未经明确授权 Resolution 直接成为、存储为或披露为 Fact。准入必须以 ACCEPTED Resolution 绑定精确 ClaimRevisionRef、稳定 FactRef、提交前 expected_revision、Scope、授权主体、理由、支持性 EvidenceLink 和 AuthorizationDecisionRef；不可变 FactRevision 保留源 ClaimRevision 与决策引用。重复、摄取、置信度或 Evidence 存在均不构成准入。
**A2-1 Resolution 并发仲裁与独立 Attestation V3 准入（领域契约）。** 针对同一精确 `ClaimRevisionRef` 和稳定目标 `FactRef` 的并发 Resolution 尝试，MUST 由规范存储单写仲裁边界串行化。提交请求 MUST 明确携带稳定 `FactRef` 和提交前当前已提交的 `expected_revision`。`expected_revision` MUST 标识该稳定 Fact 在提交前的当前修订状态，MUST NOT 使用成功事务将新生成的 `FactRevision` 身份替代。成功事务 MUST 创建具有全新身份的不可变 `FactRevision`；该新身份仅是成功结果的身份，不是请求的前置版本条件，也不是 digest 输入中的 expected_revision。`ACCEPTED` Resolution 是 Fact 准入的必要条件，但不是充分条件。创建新 FactRevision 前，事务 MUST 独立验证完整 V3 Attestation，包括精确不可变 Attestation Method identifier/version、适用 Scope、精确 supporting EvidenceLink refs（不得以 Evidence 或 Provenance 引用替代）及独立获授权的 Attestor。I MUST 验证 Attestor 授权及精确 AuthorizationDecisionRef；D MUST 校验并持久化该授权引用，MUST NOT 制造或推断 Attestor 权威。缺少、非法、过期或无法验证的 Attestation 或 Attestor 授权 MUST 导致拒绝，且不得创建 FactRevision。已授权 ACCEPTED Resolution、独立授权 Attestation、授权引用校验和新 FactRevision 创建 MUST 作为一个领域事务原子提交：要么全部成为规范记录，要么全部不提交。陈旧 `expected_revision`、基于陈旧 `FactRevision` 的决策或后到达的竞争写入，MUST 收到 stale-write rejection（陈旧写拒绝）并产生可审计的冲突结果；MUST NOT 静默覆盖或替换先赢得仲裁的 Resolution。完全相同的请求身份和规范决策摘要重放属于 idempotent replay（幂等重放）：返回原 Resolution/FactRevision 结果，不重复执行变更。同一幂等键用于同一目标但决策摘要不同，MUST 作为 conflicting-digest rejection（决策摘要冲突拒绝）拒绝并记录审计，不得视为重试。

**规范 digest 输入集合（A2-1，三语统一）：** 决策 digest MUST 且仅 MUST 覆盖以下规范输入：精确 `ClaimRevisionRef`、稳定目标 `FactRef`、提交前 `expected_revision`、`outcome`、`Attestor` 身份、精确不可变 `Attestation Method` identifier/version、精确 `AuthorizationDecisionRef`、适用 `Scope`、`rationale` 及全部 supporting `EvidenceLink` refs。上述字段共同标识提交的完整决策意图及其授权、证据和适用范围。成功事务生成的 `FactRevision` 是提交结果身份，MUST NOT 纳入该输入集合以替代 `expected_revision`，MUST NOT 被解释为提交前版本条件。任何输入字段缺失、含糊或不匹配，MUST 拒绝准入。完全相同的请求身份及上述规范 digest 重放 MUST 返回原 Resolution/FactRevision 结果而不重复执行变更；同一幂等键对应不同 digest MUST 作为 conflicting-digest rejection 拒绝并记录审计。本条是领域层原子性与仲裁契约，不规定具体存储引擎或实现语言。

Evidence（来源级）拥有独立 evidence_id、来源身份/引用、kind、payload/locator、采集及记录时间、完整性摘要、采集者、Scope 和来源可用/撤回状态。EvidenceLink（关联级）拥有独立唯一 evidence_link_id、精确 evidence_ref、精确目标修订引用、支持/反驳/上下文角色、可选评估引用、创建时间、active/retracted/invalidated 生命周期及终止原因/时间。Provenance（因果级）拥有 provenance_id、target_ref、直接 source_edges、derivation_kind、method/version、derived_at、input_digest_refs、parent_provenance_refs 和不完整时的 unavailable_reason。三者身份、字段和生命周期不得混杂；链接失效不得修改来源 Evidence，Provenance 不代表证据强度或授权。

Phase 1 正式冻结有界直接因果语义：Provenance 必须声明目标和直接输入；禁止自引用 parent/source；声明的 Phase 1 血缘必须无环。循环、目标身份不合法或越出该语义边界必须 fail-closed。此前 DAG/有限环 OPEN 项现已关闭。完整图存储、全图遍历和高级图算法推迟 Phase 2；Phase 1 不要求图数据库。

Evidence 撤回的确定性状态转换（Phase 1，穷尽适用）：(1) Evidence 撤回时，所有引用该 Evidence 的有效 EvidenceLink 转换为 `INVALIDATED`；原 Evidence 记录本身不因链接失效而被修改，撤回记入来源可用性元数据。(2) 规则 (1) 后 Fact 不再拥有任何独立、有效且角色为 supporting 的 EvidenceLink（contradicting（反驳型）与 contextual（上下文型）关联不计入支撑）时，立即退出有效 Fact 可见状态并转换为 `UNSUPPORTED`；不得作为有效 Fact 暴露。只有单独、明确的治理撤回/失效决策才能将 `UNSUPPORTED` 转换为终态 `INVALIDATED`。(3) Fact 仍保留至少一条其他独立、有效且角色为 supporting 的 EvidenceLink（contradicting（反驳型）与 contextual（上下文型）关联不计入支撑）时，保留其余有效链接和 Fact 历史，确定性设置为 `REASSESSMENT_REQUIRED` 并触发重新评估；重新评估期间不得暴露已失效链接。(4) 目标身份缺失/非法、存在自引用，或传播越过 Phase 1 直接因果边界/引入循环时，确定性执行 `FAIL_CLOSED`：拒绝发布、记录冲突，且不得提交任何部分写入。来源侧 Evidence 撤回（含源侧 fail-closed 保护标记、持久化传播意图与源侧幂等记录）MUST 作为独立原子事务优先提交，不得将下游 EvidenceLink、Fact 或 Claim 聚合纳入该源事务；下游传播 MUST 按受影响的每个 Fact 聚合分别在独立、幂等、全有或全无的持久化事务中提交（含该 Fact 关联的 EvidenceLink 失效、聚合状态/修订、可见性/fencing 与单聚合审计/幂等记录），与 `02-domain-model/core-entities.md` §8 的 source-first 契约一致；并发读取遵守最新已提交的 Evidence 撤回及源侧 fail-closed 保护。上述四个状态名是规范输出，不得以模糊的无支撑、待复核、失效或 fail-closed 描述替代。A2-4 中，独立有效支撑 EvidenceLink MUST 处于 `ACTIVE` 状态且角色为 `supporting`，并指向有效、`availability_state` 为 `ACTIVE` 的来源级 Evidence。独立性按来源级成对判定：只有引用不同 `evidence_id` 且不同 `source_identity` 的链接才可互相计为独立支撑；指向同一 Evidence 的多条链接，或指向具有相同 `source_identity` 的 Evidence 记录（包括重复副本或衍生副本）的多条链接，MUST NOT 互相计为独立支撑。
**Fact 聚合生命周期、撤回保护与并发仲裁（Phase 1，规范性）。** Fact 生命周期状态唯一属于可变 Fact 聚合，且仅允许 `ACTIVE`、`UNSUPPORTED`、`REASSESSMENT_REQUIRED`、`INVALIDATED`。聚合 MUST 单独保存单调递增的 `aggregate_revision` 和当前不可变 `current_fact_revision_ref`；FactRevision 本身不可变。每次聚合变更 MUST 推进 `aggregate_revision`。CAS 的 `expected_revision` MUST 对应 `aggregate_revision`，MUST NOT 使用 FactRevisionRef 作为 CAS token。可见性 MUST 以聚合为唯一权威，并携带 fencing generation；读取或投影无法验证聚合修订及 fencing generation 时 MUST fail-closed。来源撤回提交即 MUST 激活所有潜在受影响 Fact 的保护标记；只有完整重算最新撤回集合、并按受影响 Fact 聚合独立原子提交 EvidenceLink、聚合状态及可见性后才可解除。`UNSUPPORTED` 不得因新增支撑自动恢复 `ACTIVE`；新增支撑必须先进入 `REASSESSMENT_REQUIRED`，经过重新评估、独立授权、V3 Attestation 和成功的聚合 CAS 后才能恢复 `ACTIVE`。
**A2-4 独立性下限；与 §6 累加适用。** 上述 `evidence_id` 不同且 `source_identity` 不同的双条件仅为必要下限条件，必须与既有 §6 Evidence Strength、来源版本及 Provenance 祖先谱系独立性规则叠加适用，MUST NOT 取代、放宽或削弱既有规则。即使 A2-4 两个标识均不同，只要证据共享来源版本身份或 Provenance 共同祖先，MUST NOT 计为独立支撑。当来源身份、来源版本身份或 Provenance 祖先谱系无法验证时，独立性 MUST 保持 `UNKNOWN`，不得推断或提升为独立支撑。

**CandidateEnvelope 首次候选域内容准入硬拒绝条件（Phase 1，六项完整条件）：** 仅在新的 Fact、Claim 或 Evidence 候选首次进入规范存储时适用；遇到以下任一情况 MUST 硬拒绝，且不得创建或暴露任何规范记录：
1. 来源身份缺失、非法或无法验证；不得使用 locator、URL、evidence_id 或其他记录身份替代来源身份。
2. 缺少有效 Evidence 或 EvidenceLink，或 EvidenceLink 未绑定精确目标及其不可变修订；不得推断或补造绑定关系。
3. **仅适用于 Fact 候选：** 绕过 Claim→Fact 准入，将 Claim 或未经准入的声明作为已采信 Fact。必须具有明确授权且绑定精确 ClaimRevisionRef、FactRef 和相关证据的 Resolution，且其结果为 `ACCEPTED`。仅有 `ACCEPTED` Resolution 不足以准入 Fact。
4. **仅适用于 Fact 候选：** 独立 V3 Attestation 缺失、无效、过期、陈旧、无法验证或未获授权。即使 Resolution 为 `ACCEPTED`，上述任一 Attestation 失败仍 MUST 硬拒绝。Attestation 必须独立验证其精确 Method identifier/version、适用 Scope、Attestor 授权及支持性 EvidenceLink。精确 `AuthorizationDecisionRef` 必须能够独立验证；缺失、无效、无法验证或授权不匹配均 MUST 拒绝，不得推断、制造或继承授权。
5. Domain Schema 版本非法、不受支持、无法解析或未声明；不得通过默认版本、隐式版本转换或兼容性猜测绕过校验。
6. 必填字段缺失、字段类型错误、引用不存在或不匹配、完整性校验失败，或字段及依赖完整性无法确认。

**Candidate-type admission differentiation (normative).** All candidate types MUST pass the common CandidateEnvelope gates applicable to their type: declared/supported schema, required fields and types, source and provenance identity/integrity verification, exact references and bindings required for that type, completeness, and applicable admission-policy authorization. (1) **Fact candidate:** MUST satisfy all six hard-rejection conditions above; the explicitly authorized `ACCEPTED` Resolution bound to the exact ClaimRevisionRef and FactRef AND the independent V3 Attestation (including exact Method identifier/version, Scope, authorized Attestor, supporting EvidenceLink refs, and independently verifiable AuthorizationDecisionRef) are both mandatory specifically for Fact admission. (2) **Claim candidate:** is admitted as an unverified proposition; MUST satisfy the common schema, identity, provenance, integrity, completeness, and policy gates, but MUST NOT be required to have a Fact-specific `ACCEPTED` Resolution or V3 Attestation. (3) **Evidence candidate:** is admitted as a source-level object; MUST satisfy source-identity, source-integrity, schema, completeness, and policy admission gates, but MUST NOT be required to have a Fact-specific `ACCEPTED` Resolution or V3 Attestation.

上述六项条件及 CandidateEnvelope 准入边界仅适用于首次候选域内容准入（新的 Fact、Claim 或 Evidence 候选首次进入规范存储）。它们 MUST NOT 管辖已准入规范内容的生命周期转换、Evidence 撤回、EvidenceLink 失效传播、Fact 支撑重评估或恢复、可见性恢复、历史重放、迁移或恢复操作。上述操作必须分别遵循其独立的操作级授权、校验、CAS/fencing、幂等性、原子性及来源完整性不变量；已存在记录的重放或迁移不得仅因执行重放或迁移而被重新分类为新候选准入。只有新引入的候选域内容才必须独立满足相应的首次准入条件。

仅对首次候选域内容准入，准入校验、V3 Attestation 独立验证、Attestor 授权及 `AuthorizationDecisionRef` 独立验证、幂等身份/Digest 冲突检查和规范持久化 MUST 作为一个原子事务执行：全部验证成功后才能共同提交；任一验证失败则全部拒绝，不得产生部分规范记录、部分 FactRevision、悬空绑定或提前可见结果。拒绝 MUST 原子且幂等。相同幂等身份和规范 Digest 返回原结果；相同幂等身份但 Digest 不同 MUST 作为可审计冲突拒绝。
