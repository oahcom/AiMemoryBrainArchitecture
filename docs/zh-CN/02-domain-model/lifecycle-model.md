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
        value: "9fb9f8668570326ccc026d39222bdd1f342000a2caa56830139ba9164aeb067b"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-200/evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: "2026-11-27"
      last_verification_note: "为原本无 front-matter 的镜像补 GOV-DOC-002 分类：仅记录 domain、role、状态与规范源路径（依据正文自述：Status: State vocabulary and separation DECIDED）；不主张规范权威，也不证明与源语义对等。补元数据前正文 blob：8c4b44727957efac94e16f68451f9a50ab98393d。"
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
    source: "02-domain-model/lifecycle-model.md"
    en: "docs/en/02-domain-model/lifecycle-model.md"
    zh-CN: null
---
# 记忆生命周期模型

- 文档 ID：DOMAIN-LIFECYCLE-001
- 版本：1.0
- 源规范：[规范性原文](../../../02-domain-model/lifecycle-model.md)
- 源版本： af76b41543b80c8b9b6a51902c2cf60cd66706d5
- 对应英文：[Memory Lifecycle Model](../../en/02-domain-model/lifecycle-model.md)
- 状态：状态词汇、职责区分、`Rejected` 终态与 `Consolidated` 持久化阶段为 DECIDED（Phase 1 / `COG-20261209-02`）；保留/物理擦除策略阈值为 OPEN
- Owner：Domain Model 定义生命周期语义；D 负责 Canonical Memory/Forget 语义及 Fence 顺序；I 负责授权与跨系统治理策略；Memory Lifecycle Manager 仅执行已获授权的 Canonical 状态转换
- 关联不变量与约束：`I-01`、`I-05`、`I-16`、`I-20`、`I-23`、`I-24`；关联约束 `A2-4`

## 1. 目的与边界

本文定义 Canonical Memory 资产的生命周期语义，以及它与 Claim Epistemic Status、Memory Version 历史、Entity/Relation 状态和 Forget Governance 的关系。Domain Model 定义有效状态；D 负责 Canonical Memory/Forget 语义及 Fence 顺序；I 负责授权、保留/法律保全策略、跨系统 Inventory/Evidence 接受策略及跨系统治理评估；Lifecycle Manager 仅执行已获授权的状态转换并记录本地执行/审计证据；Canonical Store 负责持久化/版本机制；Compiler 负责提出 Candidate，但不能绕过 Lifecycle Policy。

## 2. Lifecycle 不等于 Epistemic Status

Lifecycle 回答“该资产处于什么管理阶段？”Epistemic Status 回答“该声明基于什么、处于什么认知地位？”两者相互独立。

例如：Active Memory 可以包含 Disputed Claim；Archived Memory 可以包含 Verified Claim；Candidate 可以包含 Reported 或 Inferred Claim。Superseded 仍保留历史。Forget 是受治理的保留/删除操作，不是 Archive 的同义词。

## 3. Memory 生命周期状态

| 状态 | 含义 | Runtime 默认资格 |
|---|---|---|
| Candidate | 等待校验、巩固或策略决策的提议资产 | 否；仅授权审查/Compiler 可访问 |
| Consolidated | **持久化阶段（Persisted Stage）：** 通过结构巩固与重复/冲突检查后的可持久化、崩溃可恢复阶段；非终态，且不默认激活 | 否；对默认 Runtime 读取不可见；仅显式策略/授权审查可访问 |
| Active | 已接受，可在其 Scope 内正常检索/激活 | 是，但仍受 Scope、认知状态和策略过滤 |
| Superseded | 当前用途已被后继资产取代；仍保留历史 | 默认当前检索排除 |
| Archived | 按当前策略保留但不活跃 | 默认激活排除；允许授权历史访问 |
| Rejected | 被拒绝 Candidate 的**终态（Terminal state）**；保留不可变的非内容审计信封，拒绝原因负载独立存储并可经授权 Forget 脱敏/擦除 | 否；对默认 Runtime 读取排除；仅授权审计/审查可访问 |
| Forgotten | 受治理 Forget 已提交；内容访问被拒绝，删除/去标识化进度被跟踪 | 否；仅允许保留符合政策的 Tombstone |

状态不代表真实性、相关性或可信度。

```mermaid
stateDiagram-v2
 [*] --> Candidate
 Candidate --> Consolidated: validation and consolidation accepted
 Candidate --> Rejected: validation or policy rejects candidate
 Consolidated --> Active: lifecycle policy approves
 Consolidated --> Candidate: rework required
 Active --> Superseded: successor replaces current role
 Active --> Archived: retention or authorized archive
 Superseded --> Archived: historical retention
 Candidate --> Forgotten: authorized Forget
 Consolidated --> Forgotten: authorized Forget
 Active --> Forgotten: authorized Forget
 Superseded --> Forgotten: authorized Forget
 Archived --> Forgotten: authorized Forget
 Rejected --> Forgotten: authorized Forget (sole permitted outgoing transition)
 Archived --> Active: explicit restore and revalidation
```

`Forgotten` 对内容身份而言是终态。如果以后再次提供相同信息，必须创建新的 Memory Identity 和 Provenance，不得复活已遗忘内容。

**DECIDED（Phase 1 / `COG-20261209-02`）——`Rejected` 终态与审计分离：** `Rejected` 冻结为被拒绝 Candidate 的终态生命周期状态。`Rejected` **唯一**允许的出边转换是 `Rejected -> Forgotten`（经授权 Forget）。`Rejected` MUST NOT 转换为 `Candidate`、`Consolidated`、`Active`、`Superseded` 或 `Archived`。其不可变非内容审计信封 MUST 包含事件/迁移 ID、时间戳、前后状态及其他迁移元数据、策略/执行主体引用；该信封严格 append-only，Forget MUST NOT 修改或擦除它。拒绝原因负载 MUST 与信封分离存储，并 MAY 由授权 Forget 策略在不改变信封的前提下对其脱敏或擦除。重新引入此前被拒绝的内容 MUST 创建具有新 Memory 身份与新 provenance 的新对象。

**DECIDED（Phase 1 / `COG-20261209-02`）——`Consolidated` 作为持久化阶段（Persisted Stage）：** `Consolidated` 冻结为**持久化阶段（Persisted Stage）**，既不是临时内存优化，也不是终态生命周期状态。处于 `Consolidated` 的 Memory MUST 连同其不可变版本快照、provenance 绑定和生命周期事件一并持久化存储，确保跨进程崩溃可恢复。`Consolidated` MUST 对默认 Runtime 读取不可见；仅显式策略授权的审查、Compiler 或生命周期激活路径可检视。在恢复过程中，若持久化的 `Consolidated` 状态、版本绑定或恢复元数据无效、不完整或无法验证，系统 MUST 执行 Fail-Closed（`FAIL_CLOSED`）：拒绝默认 Runtime 可见性、阻止向 `Active` 转换，并保留可审计的恢复失败状态。

## 4. 状态转换条件

### Candidate → Consolidated

需要 Schema 校验、Scope 解析、Provenance 完整或明确记录不可用原因、Entity/Relation 检查、重复评估、冲突检测和 Lifecycle 决策。这不意味着所有 Claim 都已 Verified。该转换 MUST 持久化提交 `Consolidated` 阶段，确保其具备崩溃可恢复性、对默认 Runtime 读取不可见，并在恢复无效或不完整时 Fail-Closed。

### Candidate → Rejected

需要将结构化拒绝原因负载与审计信封分离存储，并校验 Actor/策略引用及 Scope/权限；同时持久化 append-only 非内容审计信封，其中包含事件/迁移 ID、时间戳、迁移元数据和策略/执行主体引用。提交后 `Rejected` 即为终态，唯一允许的出边转换是 `Rejected -> Forgotten`。

### Consolidated → Active

需要策略批准、授权、所需来源/Evidence 引用、不存在阻塞性 Governance 问题、已验证持久化 `Consolidated` 阶段的崩溃恢复完整性，以及明确的激活资格。仅凭 Confidence 或 Relevance 不得触发转换。

### Consolidated → Candidate

需要明确的返工原因、Actor/策略引用，以及关联到持久化 `Consolidated` 版本的持久化生命周期事件。

### Active → Superseded

必须提供后继引用和替代原因。历史 Version 和有效时间仍应在策略允许范围内可查询。

### Active/Superseded → Archived

需要策略或授权操作、原因、Actor 和 Retention Class。Archive 不会删除或撤回 Claim。

### 任意非 Forgotten 状态（含 Rejected）→ Forgotten

需要有效 Forget 触发、授权、依赖发现、传播计划和持久化 Governance 记录。在定义的治理屏障处拒绝普通内容访问；物理擦除可以异步完成，并单独跟踪。对于 `Rejected`，`Rejected -> Forgotten` 是其唯一允许的出边转换。授权 Forget 策略 MAY 脱敏或擦除独立存储的拒绝原因负载，但 MUST 原样保留不可变非内容审计信封（事件/迁移 ID、时间戳、迁移元数据及策略/执行主体引用）。

### Archived → Active

恢复要求显式的恢复授权，并重新验证 Scope、证据与当前有效性，同时产生新版本或生命周期事件。

**DECIDED（Phase 1）：** 禁止静默恢复。MUST NOT 通过改写既有对象的状态、复用旧标识，或清空任何撤销、遗忘痕迹来恢复既有对象。恢复 MUST 通过追加携带新来源信息（provenance）的新 Revision 完成。历史生命周期事件及其非内容审计信封 MUST 严格 append-only 且不可变；独立存储的含内容负载字段（包括拒绝原因）仍受授权脱敏/擦除策略约束，MUST NOT 视为不可变信封的一部分。

`Forgotten` 是终态，MUST NOT 转换为任何其他状态。对于已遗忘 Memory 的恢复请求，MUST 改为创建具有新 Memory 身份和新 provenance 的全新 Memory。对于已 Forgotten 的 `Rejected` Memory，非内容审计信封仍保持不可变且 append-only；其独立存储的拒绝原因负载 MUST 按授权 Forget 策略要求擦除或脱敏。

## 5. Claim 认知生命周期

Claim Epistemic Status 独立使用 Observed、Reported、Inferred、Verified、Disputed 或 Retracted。状态变化必须以 Evidence 为依据并可审计。Retraction 不删除 Claim，而是保留原声明并记录撤回。Correction 应创建新 Claim 或后继修订，并明确其语义。

一个 Memory 可以聚合不同状态的 Claim。Runtime 可以排除或限定 Disputed/Retracted Claim，而不修改 Memory Lifecycle。

## 6. Entity 与 Relation 生命周期

Entity 身份状态（规范小写枚举 `provisional`、`resolved`、`merged`、`split`、`retired`，首字母大写仅作展示名称）独立于 Memory Lifecycle，并持久化在按实体单调递增且带前序链接的不可变 `EntityIdentityRevision` 与 `EntityProfileRevision` 扩展修订链上（`02-domain-model/core-entities.md` §6），其中 `Entity.current_version_id` 与 `Entity.current_profile_revision_id` 仅作 current-head 指针，历史 `Claim`/`Relation` 的显式修订引用按不可变目标确定性解析且不随 current-head 前移静默切换。依据 Owner 决策（`#1167` / `#1205`，载于 `02-domain-model/domain-model-overview.md` §3.5），仅允许 `provisional → resolved`、`resolved → merged`、`resolved → split`、`resolved → retired`；离开 `merged`、`split`、`retired` 终态以及 `provisional → merged` 均按 fail-closed 禁止（`provisional_entity_cannot_be_merge_source`）。每次身份转换均须提供非空 `identity_evidence_refs`、显式 `reason`、已授权 `actor`、`Scope`/Permission 鉴权（绑定不可变 Owner I `AuthorizationDecisionRef`，身份转换与受保护仅档案更新提交时均须对照活跃 `PermissionEpoch` 重新校验），并满足领域侧并发与幂等语义保障（严禁绑定陈旧 `profile_revision_ref` 提交、严禁暴露部分规范写入、身份转换与仅档案更新均遵循原子幂等提交且 `canonical_request_digest` MUST 覆盖 `expected_profile_revision_id` 与 `target_profile_revision_ref_or_digest`——同摘要重复请求返回已提交结果，冲突摘要 fail-closed 拒绝），同时下游 Canonical Reference Migration 严禁改写已提交历史记录或回滚已提交的 `EntityIdentityRevision`。依据 `B-P2-XO-03`（`PENDING CROSS-OWNER DECISION`），规范提交/CAS/Outbox 持久化机制归属并由 Owner D 确认（B 侧候选输入：针对 `(expected_version_id, expected_profile_revision_id)` 或 `Entity.aggregate_version` 的双指针联合 CAS、单事务原子提交及异步 `EntityMigrationOutboxEvent` 交接）。Merge 通过不可变重定向边解析旧引用且严禁改写历史引用（`entity_merge_redirects_without_rewriting_history`）；Split 须记录显式 `predecessor → successor` 血缘边且严禁改写历史记录（`SplitAllocationRecord` 分配策略作为非规范性延迟边界归属 `#1108`，`#1167` 不裁决 Merge/Split 分配策略）；`retired` 禁止原地恢复（回归必须创建携带血缘的新 `Entity` 身份）。

Relation 状态（proposed、active、superseded、retracted）也独立存在。Relation 可以具有有限 Valid Time，同时其记录 Lifecycle 仍为 Active。

## 7. Memory Versioning

每次已提交变更都创建不可变 Memory Version，包含稳定 Memory ID、单调版本号、父版本、非内容原因代码/策略或独立负载引用及 Actor、不可变 Claim Snapshot、Provenance 引用和 Content Digest；任何可脱敏/可擦除的含内容拒绝原因负载均 MUST NOT 复制写入不可变 Memory Version。

当前版本指针必须原子推进。影响 Canonical 语义的 Lifecycle 转换，应记录在 Version/History 中，或记录为关联版本的追加式 Lifecycle Event。精确存储机制由 Canonical Store 负责。

并发更新必须携带期望的 Current Version。竞争胜者提交；过期写入方收到 Conflict 并重新读取/协调。禁止以 Last-write-wins 覆盖冲突 Claim。

## 8. Forget 工作流

1. 对 Actor 进行认证，并授权目标 Scope/Resource。
2. 解析依赖图：Version、Claim、Evidence、Provenance、派生 Memory、Relation、Index、Cache、Working Set、Context 和 Backup。
3. 应用即时访问拒绝/Tombstone 屏障。
4. 按策略安排删除、脱敏或去标识化。
5. 在适用时使投影和 Context Entry 失效。
6. 按声明保证协调副本/备份。
7. 记录完成证据和残余例外。
8. 验证普通查询无法检索已遗忘内容。

Context Remove 只移除 Context Entry，绝不会调用上述 Forget 工作流。

**OPEN：** 备份过期和密码学擦除保证由 Retention/Recovery 规范定义。

## 9. 输入、输出与协作

输入：Lifecycle Command、Memory ID/Current Version、Actor、Scope、Reason、Policy Reference、Expected State/Version、Idempotency Key。对于任何携带含内容负载（包括拒绝原因）的转换，正文仅路由至独立的可脱敏/可擦除负载字段；不得复制写入不可变审计信封、Lifecycle Event 或 Memory Version。

输出：接受/拒绝的状态转换、Lifecycle Event/Version 引用、当前状态、Forget Job 引用和结构化错误。错误包括 NOT_FOUND、SCOPE_MISMATCH、PERMISSION_DENIED、INVALID_TRANSITION、STALE_VERSION、MISSING_SUCCESSOR、PROVENANCE_INCOMPLETE、FORGET_IN_PROGRESS、ALREADY_FORGOTTEN、ALREADY_REJECTED、RECOVERY_INTEGRITY_FAILED。

Compiler 提交 Candidate 提案。Store 持久化已接受版本（包括持久化 `Consolidated` 阶段和终态 `Rejected` 记录）。Runtime 默认消费经过 Lifecycle 过滤的视图，排除 `Candidate`、`Consolidated`、`Superseded`、`Archived`、`Rejected` 与 `Forgotten`。MCM 协调指向 Superseded/Archived/Rejected/Forgotten 资产的引用。Governance 拥有 Forget 授权和传播职责。

## 10. 并发、幂等与恢复

Lifecycle Command 在 Actor + Operation + Target + Key 范围内必须幂等。相同 Key/参数返回先前结果；相同 Key 配不同参数则拒绝。

状态转换与 Version/Event 发布必须使用事务或可重放 Outbox。提交后、通知前崩溃时通过 Replay 恢复。持久化 `Consolidated` 记录 MUST 在进程崩溃后保留并从持久存储确定性恢复；任何无效、不完整或无法验证的 `Consolidated` 恢复状态 MUST fail-closed、继续对默认 Runtime 读取不可见，并在显式对账或 Forget 前阻止激活。Forget 阶段失败后访问拒绝必须继续生效并可重试；工作流不得过早报告完成。

## 11. 安全、性能与验收

状态转换同时需要 Scope 和 Permission。Agent Telemetry 可以提出 Lifecycle 信号，但不能授权 Archive/Retract/Forget。跨 Scope 操作需要明确 Governance 授权。审计不得超出允许元数据范围重复保留已遗忘内容。

测量状态转换延迟、冲突率、依赖图规模、Forget 传播滞后、重试次数和查询拒绝屏障时间。

验收：
- 无效转换必须确定性拒绝。
- 每次转换的不可变审计信封仅记录 Actor、非内容原因代码/策略或独立负载引用、Time、前后状态和 Version；任何含内容的拒绝原因负载均须单独存储，并可按授权 Forget 策略脱敏/擦除。
- `Rejected` 为终态且仅允许 `Rejected -> Forgotten`；其余全部出边均以 `INVALID_TRANSITION` 确定性拒绝。其非内容审计信封（事件/迁移 ID、时间戳、迁移元数据、策略/执行主体引用）不可变且 append-only；独立存储的拒绝原因负载可由授权 Forget 脱敏/擦除，且不得改变信封。
- `Consolidated` 为持久化阶段，崩溃可恢复、对默认 Runtime 读取不可见，且在恢复无效或不完整时 Fail-Closed。
- Superseded 资产保留历史和后继链接。
- Archived 默认不参与激活，但可按策略读取。
- Forget 及时阻止普通访问，并传播到派生物。
- 失败的 Forget 可重试，且不能报告完成。
- 重复命令具备幂等性。
- 并发变更不能静默覆盖。
- Context Remove 不改变 Canonical Lifecycle。

可证伪 CI 门禁：
- **GATE-DOM-01 — 生命周期图（Lifecycle graph）：** 穷尽状态转换测试 MUST 证明 `Rejected -> Forgotten` 是 `Rejected` 的唯一允许出边（从 `Rejected` 出发的其余全部转换确定性失败），且 `Consolidated` 满足持久化、崩溃可恢复、对默认 Runtime 不可见以及恢复不确定或不完整时 Fail-Closed。

## 12. 开放决策与接口

- **DECIDED（Phase 1 / `COG-20261209-02`）：** `Rejected` 冻结为被拒绝 Candidate 的终态；`Rejected -> Forgotten` 是唯一允许的出边转换。
- **DECIDED（Phase 1 / `COG-20261209-02`）：** `Consolidated` 冻结为持久化阶段（Persisted Stage：持久存储、崩溃可恢复、对默认 Runtime 读取不可见、恢复无效/不完整时 Fail-Closed，且为非终态）。
- **DECIDED（Phase 1）：** Archived 恢复是追加携带新 provenance 的新 Revision；禁止静默恢复已撤销、已关闭或已遗忘的对象。
- **DECIDED（CM11-05 / `#3288`）：** 衰减与保留治理硬优先级为 `Cognitive Decay (DSR) < Legal Hold < Governed Forget / Max TTL`（详见 `02-domain-model/procedural-multimodal-and-dsr-decay-priority-contract.md`）；DSR 认知衰减 MUST NOT 覆盖生效中的 `Legal Hold`，且 MUST 立即让位于 `Governed Forget` 或硬 `Max TTL` 过期。
- **OPEN：** 物理删除和备份过期保证。
- **TO_VALIDATE：** 依赖遍历和 Forget 传播容量。
- Compiler 确认 Candidate 交接契约。
- Store 确认 Lifecycle/Version/Current Pointer 的原子语义。
- Governance 确认 Forget 工作流和完成证明。
- Runtime/MCM 确认 Superseded、Archived、Rejected、Forgotten 引用的处理行为。


## 13. Forget 合同对齐提案——待 D/I 批准

双语联合合同提案已记录于 `14-ai-development/work-items/AID-2026-001/forget-lifecycle-joined-contract-proposal-v1.md`。该引用属于提案；只有 D 与 I 对完全相同的版本/SHA 作出批准后，方可成为规范性修订。

拟澄清事项：

- `Forgotten` 对 Canonical Memory 身份而言是终态，表示持久化 Suppression/Fence 决策已经线性化。
- `Forgotten` 不代表物理擦除、备份到期、外部接收方合规或 Global Forget 已完成。
- Forget Operation 是独立状态机。Memory 可以已经处于 `Forgotten`，而其操作仍处于 `InventorySealed` 或 `CleanupInProgress`。
- `SuppressionCommitted` 是规范线性化事件：Tombstone、ForgetFence Generation 与 Operation/Outbox 记录必须一并持久化提交。此后不得通过取消或回滚移除 Fence 或恢复普通访问。
- D 负责 Canonical Memory/Forget 语义、Fence 顺序及 D 域完成谓词。I 负责授权、保留/法律保全策略、跨系统 Inventory/Evidence 接受策略及跨系统治理评估；I 不得改写 D 的状态或谓词。执行方仅负责其本地动作与证据。
- 清理失败或未完成时，Suppression 必须持续生效并可恢复；不得重新开放该 Memory 身份。

**状态：** PROPOSED / D-I APPROVAL PENDING / R3 TESTS NOT RUN。
