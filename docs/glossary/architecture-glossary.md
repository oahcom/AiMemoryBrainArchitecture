---
document_metadata:
  steward: "Architecture Governance"
  domain: architecture
  role: reference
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
      last_verified_date: "2026-12-06"
      last_verification_note: null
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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# AI Memory Brain — Bilingual Architecture Glossary / 中英架构术语表

- Document ID: DOC-GLOSSARY-001
- Version: 1.1
- Status: Shared terminology baseline / 共享术语基线

Terms are listed English-first. Canonical English identifiers remain unchanged in schemas, APIs, protocols, and architecture contracts. Chinese equivalents explain the same concepts and do not create alternative technical identifiers.

术语按英文优先排列。Schema、API、协议和架构契约中的规范英文标识保持不变。中文术语用于解释相同概念，不构成另一套技术标识。

## Historical coverage / 历史覆盖说明

At the PR base commit `40afc35eb83761aa0f64dac893198bb064542a49`, five of the six contract-referenced entries below—`PermissionEpoch`, `Producer Barrier`, `CanonicalCommitCursor`, `IndexWatermark`, and `Anti-resurrection`—were already present in this glossary. This revision expands and aligns those existing definitions and adds a standalone `ForgetFenceGeneration` row; it does not introduce six new architecture terms.

在本 PR 基线提交 `40afc35eb83761aa0f64dac893198bb064542a49` 中，以下六个契约引用术语里已有五项——`PermissionEpoch`、`Producer Barrier`、`CanonicalCommitCursor`、`IndexWatermark` 和 `Anti-resurrection`——已列于本术语表。本次修订扩展并对齐这些既有定义，并为 `ForgetFenceGeneration` 新增独立条目；并非引入六个新的架构术语。

| Canonical term | 中文术语 | Definition / 定义 |
|---|---|---|
| AI Memory Brain / Brain | AI 记忆大脑 / Brain | Model- and Agent-independent memory authority and its services. / 独立于模型和 Agent 的记忆权威及其服务。 |
| Agent | 智能体 | System that reasons, plans, chooses actions, and invokes tools or environment controls. / 负责推理、规划、选择行动并调用工具或控制环境的系统。 |
| Adapter | 适配器 | Integration component mapping Agent telemetry and applying Brain context changes at an inference boundary. / 将 Agent 遥测映射为规范信号，并在推理边界应用 Brain 上下文变更的集成组件。 |
| Event | 事件 | Time-bounded occurrence, observation, report, or state transition captured by the system. / 系统捕获的、有时间范围的发生、观察、报告或状态变化。 |
| Memory | 记忆资产 | Retained, addressable knowledge asset derived from events, documents, user input, or other sources; not necessarily true. / 从事件、文档、用户输入等来源形成并保留、可寻址的知识资产，不必然代表事实。 |
| Claim | 命题 / 主张 | Attributable proposition thread asserted, observed, reported, inferred, questioned, disputed, corrected, or withdrawn by an actor or source. / 由 Actor 或来源断言、观察、报告、推断、质疑、争议、更正或撤回的可归属命题线程。 |
| ClaimRevision | 命题修订 | Immutable assertion state under a stable Claim identity. / 稳定 Claim 身份下的不可变断言状态。 |
| Fact | 事实 | Separately identified, governed attestation or adjudication object bound to exact ClaimRevision references; it does not guarantee objective truth. / 独立标识、受治理的认定或裁定对象，绑定精确的 ClaimRevision 引用，但不保证绝对客观真理。 |
| FactRevision | 事实修订 | Immutable revision of a Fact attestation, bound to exact ClaimRevision and Evidence/Provenance references. / Fact 认定的不可变修订，绑定精确的 ClaimRevision 与 Evidence/Provenance 引用。 |
| Entity | 实体 | Identity-bearing object about which memories and claims can be organized. / 具有身份的对象，记忆和命题可以围绕其组织。 |
| Relation | 关系 | Typed, potentially temporal association among entities, memories, events, or claims. / 实体、记忆、事件或命题之间带类型、可能具有时间属性的关联。 |
| Evidence | 证据 | Source material or observation supporting, refuting, or qualifying a Claim. / 支持、反驳或限定 Claim 的来源材料或观察。 |
| Provenance | 来源链 / 溯源 | Traceable origin and derivation history of a memory or claim. / 记忆或命题可追踪的来源及派生历史。 |
| Canonical Memory | 权威记忆 | Authoritative persisted memory asset and its version history. / 权威持久化记忆资产及其版本历史。 |
| Memory Context | 记忆上下文 | Versioned, scoped, task-oriented view of selected memory assets. / 对选定记忆资产形成的、有范围和版本的任务化视图。 |
| Context Entry | 上下文条目 | Reference and presentation of a memory inside a specific Memory Context. / 特定 Memory Context 内对一条记忆的引用和呈现。 |
| ContextVersion | 上下文版本 | Version identifier within a Memory Context's version sequence. / Memory Context 自身版本序列中的版本标识。 |
| Applied Context | 已应用上下文 | Context version the Adapter confirms has been applied at the agreed inference boundary. / Adapter 确认已在约定推理边界应用的 Context 版本。 |
| Working Set | 工作集 | Runtime-local, bounded set of active memory references or data. / 运行时本地、有容量上限的活跃记忆引用或数据集合。 |
| Telemetry | 遥测信号 | Structured Agent, task, and environment signals; not full hidden chain-of-thought. / 结构化 Agent、任务和环境信号，不是完整隐藏思维链。 |
| BMCP | Brain Memory Context Protocol（大脑记忆上下文协议） | Brain-defined contracts for telemetry, context delivery, acknowledgement, and governance. / 由 Brain 定义的遥测、上下文交付、确认和治理契约。 |
| Scope | 作用域 / 数据范围 | Namespace or ownership context to which a memory or operation belongs. / 记忆或操作所属的命名空间或归属范围。 |
| Permission | 权限 | Authorization to perform an operation on a scoped resource. / 对特定 Scope 资源执行操作的授权。 |
| Principal | 安全主体 | Authenticated identity to which authorization decisions are bound. / 授权决策所绑定的已认证身份。 |
| Epistemic Status | 认知状态 | How a Claim is known or supported, such as observed, reported, inferred, verified, disputed, or retracted. / Claim 被认知或获得支持的方式，例如 observed、reported、inferred、verified、disputed 或 retracted。 |
| Lifecycle State | 生命周期状态 | Management stage of a Memory asset, such as candidate, consolidated, active, superseded, or archived. / Memory 资产的管理阶段，例如 candidate、consolidated、active、superseded 或 archived。 |
| Confidence | 置信度 | Calibrated or estimated degree of support under declared semantics. / 按声明语义校准或估算的支持程度。 |
| Relevance | 相关性 | Estimated usefulness of a memory for a particular task or context at a particular time. / 某条记忆在特定时间对特定任务或上下文的预期有用程度。 |
| Event Time | 事件时间 | When the represented event occurred. / 被描述事件实际发生的时间。 |
| Recorded At | 记录时间 | When the system recorded or ingested the item. / 系统记录或接收该内容的时间。 |
| Valid Time | 有效时间 | Interval during which a Claim is asserted to hold. / 某项 Claim 被主张成立的时间区间。 |
| Forget | 遗忘 | Governed removal or de-identification workflow for Canonical Memory and applicable derivatives. / 针对 Canonical Memory 及适用派生物的受治理移除或去标识流程。 |
| Context Remove | 上下文移除 | Removal of an entry from a Memory Context; does not itself constitute Forget. / 从 Memory Context 移除条目，本身不构成 Forget。 |
| Forget Fence | 遗忘栅栏 | Barrier preventing stale or late work from reintroducing content subject to Forget. / 阻止过期或迟到任务重新引入受 Forget 处理内容的屏障。 |
| ForgetFenceGeneration | 遗忘栅栏代数 | D-owned, monotonically increasing generation in the distinct ForgetFence namespace, bound through ForgetFenceCursor to a ForgetOperationId and target-set digest; it is not a CanonicalCommitCursor or PermissionEpoch. / 由 D 所有、在独立 ForgetFence 命名空间中单调递增的代次，通过 ForgetFenceCursor 绑定 ForgetOperationId 与目标集摘要；它不是 CanonicalCommitCursor 或 PermissionEpoch。主要出处：`03-memory-brain/forget-fence-operation-and-publication-gate.md`、`01-system-architecture/forget-fence-and-completion-contract.md`。 |
| PermissionEpoch | 权限纪元 | I-owned opaque authorization and revocation epoch whose current validity is independently revalidated at the final protected-operation gate; it is a different type and namespace from ForgetFenceGeneration. / 由 I 所有的不透明权限与撤销纪元，其当前有效性须在受保护操作的最终门禁处独立重新验证；它与 ForgetFenceGeneration 属于不同类型和命名空间。主要出处：`03-memory-brain/forget-fence-operation-and-publication-gate.md`、`01-system-architecture/forget-fence-and-completion-contract.md`。 |
| Producer Barrier | 生产者屏障 | D-owned barrier whose installation captures the producer-registration high-water mark, accounting for every work item admitted before the fence; each such item must reach durable terminal disposition before the barrier can be closed. / 由 D 所有的屏障，其安装过程捕获生产者注册高水位，以纳入栅栏安装前已接纳的全部工作项；屏障关闭前，每个此类工作项都必须达到持久化终态处置。主要出处：`01-system-architecture/forget-fence-and-completion-contract.md`、`03-memory-brain/forget-fence-operation-and-publication-gate.md`、`04-memory-compiler/compiler-state-and-producer-admission.md`。 |
| CanonicalCommitCursor | 权威提交游标 | A cursor independently issued by D within one tenant/shard partition, identified by `(authority_identity, epoch_or_incarnation, tenant_id, shard_id, sequence)`, ordering only successfully committed transactions within that partition; cursors from different partitions, authorities, or epochs are incomparable. It does not represent an aggregate revision, an index watermark, or downstream application progress. / 由 D 在单个 tenant/shard 分区内独立签发的游标，身份由 `(authority_identity, epoch_or_incarnation, tenant_id, shard_id, sequence)` 确定，仅用于对该分区内成功提交的事务定序；来自不同分区、不同权威或不同 epoch 的游标不可比较。它不代表聚合修订、索引水位或下游应用进度。主要出处：`03-memory-brain/canonical-memory-store.md`、`03-memory-brain/commit-cursor-semantics.md`。 |
| IndexWatermark | 索引水位 | F-owned watermark scoped to a named index/channel partition, recording the highest contiguous CanonicalCommitCursor prefix for which all relevant changes have been accounted for; it does not prove Forget completion or physical suppression. / 由 F 所有、限定于指定索引/通道分区的水位，记录所有相关变更均已核算的最高连续 CanonicalCommitCursor 前缀；它不能证明 Forget 已完成或内容已被物理抑制。主要出处：`03-memory-brain/commit-cursor-semantics.md`、`03-memory-brain/canonical-memory-store.md`、`01-system-architecture/forget-fence-and-completion-contract.md`。 |
| Anti-resurrection | 防复活 / 防止遗忘内容复现 | Safety property requiring late or replayed results bound to an earlier or unverifiable Forget Fence context to be rejected, discarded, or quarantined rather than published into responses, caches, Working Sets, or Context handoffs. / 一项安全属性：绑定到较早或无法验证的 Forget Fence 上下文的迟到或重放结果必须被拒绝、丢弃或隔离，不得重新发布到响应、缓存、Working Set 或 Context 交接中。主要出处：`02-domain-model/core-entities.md`、`05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md`、`03-memory-brain/memory-brain-overview.md`、`01-system-architecture/forget-fence-and-completion-contract.md`。 |
| Consolidation | 记忆整合 | Process evaluating, merging, refining, or relating candidate memories while retaining provenance. / 在保留 Provenance 的前提下评估、合并、细化或关联候选记忆的过程。 |
| Delivery | 投递 | Transfer of a Context snapshot or change to an Adapter. / 向 Adapter 传送 Context 快照或变更。 |
| Acknowledgement / ACK | 确认 | Protocol response with a defined meaning; receipt does not automatically mean application. / 具有明确语义的协议响应；收到不自动等于已应用。 |
| Idempotency | 幂等性 | Repeating an operation within its defined key scope does not create a second logical effect. / 在规定幂等键范围内重复操作不会产生第二次逻辑效果。 |
| Outbox | 发件箱 | Durable record of work or messages committed with the state that requires them. / 与触发它的状态一起持久化的工作或消息记录。 |
| Replay | 重放 | Reprocessing durable work under applicable authorization and version rules. / 在适用的授权和版本规则下重新处理持久化任务。 |
| ADR | 架构决策记录 | Explicit record of a decision, alternatives, rationale, and consequences. / 记录决策、备选方案、理由和影响的正式文档。 |

## Required conceptual distinctions / 必须保持的概念区分

- **Epistemic Status（认知状态）** describes the basis on which a Claim is known or supported.
- **Lifecycle State（生命周期状态）** describes the management stage of a Memory asset.
- **Confidence（置信度）** describes support strength under declared semantics.
- **Relevance（相关性）** describes usefulness for a particular task and time.
- **Scope（作用域）** describes where an asset belongs.
- **Permission（权限）** describes who may perform which operation.
- **Claim（命题）** and **Fact（事实）** are distinct domain objects; Fact is not a synonym for Claim.
- **Context Remove（上下文移除）** is not **Forget（遗忘）**.
- **Applied Context（已应用上下文）** is not proof of model attention, comprehension, or behavioral compliance.
- **Event Time（事件时间）**, **Recorded At（记录时间）**, and **Valid Time（有效时间）** describe different temporal dimensions.

## Decision status references / 决策状态引用

The following decision labels retain their exact English spelling:

- **DECIDED** — approved decision baseline / 已决议基线。
- **CANDIDATE** — proposal not yet binding / 尚不具有约束力的候选方案。
- **OPEN** — unresolved decision / 尚未解决的决策事项。
- **TO_VALIDATE** — requires supporting validation evidence / 需要验证证据。

These labels describe decision status, not Memory Lifecycle State or Epistemic Status.

## Translation rule / 翻译规则

Do not translate or rename stable identifiers in code, schemas, APIs, logs, or protocol payloads. Introduce a Chinese explanation on first use while retaining the canonical English term where ambiguity is possible. Do not create multiple Chinese translations for one canonical term without an explicit terminology decision.

代码、Schema、API、日志和协议载荷中的稳定标识不得翻译或改名。首次使用时应提供中文解释，并在可能产生歧义时保留规范英文术语。未经明确术语决议，不得为同一规范术语创建多个中文译名。
