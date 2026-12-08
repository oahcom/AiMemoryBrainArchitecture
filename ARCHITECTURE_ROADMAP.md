---
document_metadata:
  domain: system-architecture
  role: architecture-roadmap
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Approved
      approver: "USER-PRINCIPAL-DELEGATED"
      decision_date: "2026-12-02"
      approved_version:
        scheme: content-hash
        value: "4d0530c2957aa04ede121c6fdaac934aa51913c549a5669104fb7ef6bedd480f"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-905/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Current-version verification has not been completed. The 2026-12-06 PR #2855 checks include operator-reported local results, an incomplete claim check, and failing CI gates. These results do not establish independent verification of this roadmap version. No implementation or production verification is claimed."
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
    canonical_scope: "Informative architecture roadmap index and navigation only"
    canonical_scope_id: "system-architecture/architecture-roadmap-reference"
    canonical_scope_keywords:
      - "architecture-roadmap"
      - "architecture-milestones"
      - "specification-convergence-order"
      - "logical-module-navigation"
      - "contract-implementation-layering"
      - "architecture-status-vocabulary"
      - "storage-consistency"
      - "owner-rulings"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Non-Normative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

**Bilingual format / 双语形式：** This document presents its English text first and its corresponding Chinese text in the same file. The `bilingual_counterpart.source`, `bilingual_counterpart.en`, and `bilingual_counterpart.zh-CN` front-matter fields remain `null` because no separate counterpart file exists. / 本文件先列出英文正文，再在同一文件中提供逐节对应的中文对照。由于不存在独立的对应文件，front matter 中的 `bilingual_counterpart.source`、`bilingual_counterpart.en` 和 `bilingual_counterpart.zh-CN` 均保持 `null`。

## 0. Three-layer architecture authority boundary

1. **Normative Authority Layer:** Approved pure-architecture contracts and formal decisions within domains `01`–`10` and `13`, each limited to its approved scope. These artifacts alone decide the architecture requirements they own.
2. **Non-normative Implementation Mapping Layer:** Implementation mappings, package/module cross-references, and reference models are informative only. They cannot create, amend, or override architecture requirements.
3. **Out-of-scope Implementation Drift Layer:** All historical or out-of-scope implementation under `crates/**`, including Rust crate count, Cargo layout, dependency graphs, build order, and compilation layers, has zero architecture authority.

No implementation artifact, build result, test result, crate count, or mapping may reverse-constrain or veto the normative architecture contracts. Where sources conflict, the applicable approved normative contract governs.

# Architecture Roadmap

## 1. Purpose and Architecture-First Principle

This document is an informative, non-normative roadmap and navigation index for AI Memory Brain architecture-design and specification-convergence work. It summarizes strategic direction, milestones, priorities, and logical module navigation; it does not create or amend architecture requirements.

AI Memory Brain is an architecture-first project. Product-level runtime implementation, integrated product delivery, and production validation are outside the completion claims of this roadmap.

The roadmap defines:

- Architecture-design milestones.
- The intended order of specification convergence.
- Logical module navigation.
- The relationship between normative architecture contracts and implementation-specific mappings.
- The status vocabulary used to communicate architectural maturity.

It does not define a Rust implementation schedule, prescribe Cargo compilation order, authorize code changes, or claim that a documented capability has been implemented.

### 1.1 Architecture Contract Authority

Normative architecture authority resides in approved pure-architecture contracts and formally recorded decisions within domains `01`–`10` and `13`, limited to each artifact's approved scope. These specifications and decisions—not this roadmap or any implementation—decide architecture semantics, responsibilities, boundaries, invariants, state transitions, and failure behavior.

The V3 Architecture Freeze Contract remains normative only for the decisions and scope it explicitly covers. This roadmap is an informative index and cannot amend, duplicate, supersede, or independently extend those requirements.

### 1.2 Implementation Mapping — Non-normative Reference

Implementation mapping describes one possible realization of an approved architecture contract. It is a non-normative reference only and has zero architecture decision authority.

Examples may include physical source-code and package boundaries, crate dependency graphs, language-specific module organization, database adapter placement, feature-gated dependencies, build/compilation ordering, CI jobs, tests, and implementation evidence. These examples describe implementation choices; they do not prescribe them.

The V3 Freeze Decision Three is normative, within its frozen scope, for the production dependency-edge set and dependency matrix of the 14 Rust crates plus the `benchmarks/brain-bench` package. The CI layer numbering and ratchet are measured separately by `scripts/ci/crate_layers.json`; that implementation rule file does not amend the V3 dependency-edge set. All other crate counts, Cargo package layouts, source mappings, build order, compilation layers, and benchmark implementation details remain informative, non-normative references. Mapping and evidence cannot create contract authority or turn an unverified capability into an accepted architectural fact. Where an implementation mapping conflicts with the approved V3 matrix within that scope, the V3 decision governs.

Reconciliation evidence: [V3 Appendix D reconciliation ledger](13-engineering-decisions/architecture-freeze-v3-appendix-d-reconciliation-2026-12-08.md) (Chinese source and English companion).

### 1.3 Architectural Progression

Progress is measured by the maturity and consistency of architecture specifications, not by the number of crates, source files, tests, or completed engineering tasks.

A milestone is complete only when its architecture-level deliverables have an explicit status, identifiable authority source, documented boundaries, and reviewable acceptance criteria.

Implementation completion and production readiness are separate claims requiring their own evidence.

### 1.4 A1-1 Fail-closed authority rules

The following rules are explicit acceptance gates for the three-layer authority boundary. If a rule cannot be established from the approved architecture source, the roadmap or implementation mapping MUST NOT be promoted to normative authority.

1. **FC-1 — Normative source boundary:** Only approved pure-architecture contracts and formally recorded decisions within domains `01`–`10` and `13`, within their approved scope, may decide architecture requirements. Any claim that this roadmap or an implementation artifact is itself a normative source is rejected.
2. **FC-2 — Roadmap status boundary:** This roadmap remains an informative, Non-Canonical / Non-Normative index. If its metadata or text claims Canonical / Normative authority, or purports to create, amend, supersede, or independently extend an approved contract, fail closed and reject that claim.
3. **FC-3 — Implementation-mapping boundary:** Package/crate mappings, physical module boundaries, crate counts, Cargo layout, dependency graphs, build order, and compilation layers are non-normative examples only. If any is stated as a required architecture constraint, fail closed and reject the constraint.
4. **FC-4 — Conflict and evidence boundary:** When an implementation mapping, crate structure, build/test/CI result, or reference-model observation conflicts with an applicable approved architecture contract, the approved contract governs. Implementation evidence cannot override, veto, or reverse-constrain it; if the applicable contract or its scope is unclear, keep the issue unresolved rather than infer authority from implementation.

## 2. Strategic Architecture Pillars

### Pillar A — Architecture and Domain Contract Convergence

Establish consistent domain semantics, system boundaries, ownership, lifecycle rules, and cross-module invariants.

Resolve contradictions between specifications without silently promoting proposals or unresolved decisions into normative requirements.

### Pillar B — Canonical Memory Architecture

Define the conceptual and contractual model for durable memory, events, claims, entities, evidence, provenance, versioning, revision, and conflict handling.

Establish the relationships between canonical memory authority and its derived representations.

### Pillar C — Runtime, Context, and Governance Architecture

Specify retrieval, activation, working context, synchronization, applied-context evidence, forgetting, retention, authorization, consistency, and recovery.

Keep lifecycle and authority invariants independent of any particular implementation language or package layout.

### Pillar D — Interoperability Architecture

Define the boundaries between Memory Brain, BMCP, and external Agent Adapters.

Specify capability negotiation, protocol semantics, versioning, delivery, application acknowledgement, reconciliation, and cross-agent portability.

### 2.1 Logical Module Navigation

The following modules describe architecture responsibilities. They are not physical deployment units, Cargo packages, or dependency-order instructions.

| Logical area | Architecture responsibility | Navigation |
|---|---|---|
| System architecture | Mission, boundaries, logical components, and data flows | `01-system-architecture/` |
| Domain model | Domain concepts, identity, relationships, and provenance | `02-domain-model/` |
| Memory Brain | Canonical memory concepts and lifecycle | `03-memory-brain/` |
| Memory compiler | Ingestion, extraction, normalization, and consolidation | `04-memory-compiler/` |
| Memory runtime | Retrieval, activation, and working-context planning | `05-memory-runtime/` |
| Memory context | Context model, versioning, and synchronization | `06-memory-context/` |
| Agent integration | Context application and adapter boundaries | `07-agent-integration/` |
| BMCP protocol | Protocol contracts and interoperability | `08-bmcp-protocol/` |
| Security governance | Security, identity, authorization, and Forget governance | `09-security-governance/` |
| Storage consistency | Persistence, transaction semantics, recovery, and consistency | `10-storage-consistency/` |
| Engineering decisions | Formal decisions and technical rulings | `13-engineering-decisions/` |

The module names are navigation aids. Their detailed responsibilities and normative constraints must be read from the corresponding authoritative specifications.
## 3. Five Architecture Milestones

The five milestones below correspond directly to the five stages in `README.md` §6.

They describe specification maturity, not implementation phases or delivery commitments.

### Stage 1 — Architecture and Domain Contracts

**Objective**

Converge the foundational architecture and domain contracts.

**Architecture scope**

- System boundaries and logical responsibilities.
- Canonical identity and domain semantics.
- Memory lifecycle and revision principles.
- Ownership and authority boundaries.
- Scope, permissions, and critical invariants.
- Explicit classification of decided and unresolved requirements.

**Architecture deliverables**

- Consistent system and domain architecture specifications.
- Traceable ownership and responsibility definitions.
- Identified contradictions, dependencies, and unresolved decisions.
- Explicit acceptance criteria for subsequent architecture stages.

**Milestone exit condition**

The foundational contracts are mutually consistent, their authority sources are identifiable, and remaining OPEN or CANDIDATE items are explicitly recorded.

### Stage 2 — Canonical Memory Architecture

**Objective**

Converge the architecture governing canonical memory and its lifecycle.

**Architecture scope**

- Event and memory semantics.
- Claims, entities, relations, evidence, and provenance.
- Canonical identity and versioning.
- Revision, supersession, and conflict handling.
- Canonical commit and authority boundaries.
- Relationships between canonical records and derived representations.

**Architecture deliverables**

- Canonical memory conceptual model.
- Lifecycle and state-transition specifications.
- Evidence and provenance requirements.
- Canonical authority and consistency contracts.

**Milestone exit condition**

Canonical memory concepts, lifecycle transitions, and authority boundaries are specified consistently, with unresolved semantics explicitly classified.

### Stage 3 — Runtime and Context Application Architecture

**Objective**

Converge the architecture connecting canonical memory to agent execution contexts.

**Architecture scope**

- Retrieval and activation semantics.
- Working-set and context planning.
- Context versioning and synchronization.
- Snapshot and delta semantics.
- Delivery and application acknowledgement.
- Adapter application boundaries and reconciliation.

**Architecture deliverables**

- Runtime responsibility and interface contracts.
- Context lifecycle and synchronization specifications.
- Applied-context evidence requirements.
- Explicit failure and reconciliation semantics.

**Milestone exit condition**

The architecture distinguishes context preparation, delivery, application, and acknowledgement, and defines the corresponding authority and version relationships.

### Stage 4 — Governance and Recovery Architecture

**Objective**

Converge the architecture governing memory safety, lifecycle enforcement, and recovery.

**Architecture scope**

- Authorization and scope enforcement.
- Forgetting and retention semantics.
- Derived-data invalidation.
- Publication and consistency boundaries.
- Recovery and restoration invariants.
- Auditability and security requirements.
- Failure, retry, replay, and non-resurrection properties.

**Architecture deliverables**

- Governance and lifecycle contracts.
- Forget and derived-data consistency specifications.
- Recovery and failure-state definitions.
- Security invariants and architecture-level acceptance criteria.

**Milestone exit condition**

The relevant governance and recovery contracts identify their authority sources, failure boundaries, and required evidence without claiming that implementation verification has passed.

### Stage 5 — Interoperability and Adoption Architecture

**Objective**

Converge the architecture needed for independent integrations and cross-agent portability.

**Architecture scope**

- BMCP protocol boundaries and compatibility.
- Agent Adapter responsibilities.
- Capability negotiation and version semantics.
- Delivery, acknowledgement, and reconciliation.
- Independent conformance requirements.
- Integration boundaries and portability criteria.

**Architecture deliverables**

- Interoperability architecture specifications.
- Protocol and adapter responsibility definitions.
- Versioning and compatibility requirements.
- Independent conformance and adoption criteria.

**Milestone exit condition**

The architecture defines how independent integrations can use the same canonical memory authority without depending on one model vendor or Agent framework.

A milestone does not declare a BMCP canonical current version, publish a protocol release, or establish production conformance. Those matters remain governed by their respective authority records and acceptance requirements.

## 4. Architecture Authority and Evidence Boundaries

The following table distinguishes approved normative contract authority from this roadmap's informative navigation role, implementation references, and evidence summaries governed by their respective authority records.

| Information category | Authority and permitted use |
|---|---|
| Approved normative architecture contracts | Establish binding requirements within their approved scope |
| Formal architecture and Owner decision records | Establish the decisions and limitations explicitly recorded in those records |
| This architecture roadmap | Informative, non-normative index for strategic context, milestone navigation, and references; it creates no architecture requirements or decision authority |
| Implementation mappings | Describe implementation-specific realization of approved contracts |
| RT evidence ledger | Records validation evidence and gaps; does not replace the normative V3 contract |
| README | Provides an informative bilingual project overview and navigation entry point |

### 4.1 Contract Precedence

Where a roadmap statement conflicts with an applicable approved normative contract, the applicable normative contract governs within its approved scope.

Where a decision record explicitly limits its scope or lists exclusions, those exclusions remain effective.

In particular:

- A Phase 1 protocol baseline decision does not independently declare a canonical current schema version.
- A documented architecture does not establish implementation completeness.
- A test result does not automatically establish the full acceptance of a contract.
- An implementation mapping does not independently transfer contract ownership.
- Documentation-only approval does not replace outstanding implementation-side obligations.

### 4.2 Evidence Separation

Architecture maturity, implementation maturity, and validation maturity must be reported separately.

The following are distinct claims:

1. A requirement has been specified.
2. A decision has been formally accepted.
3. An implementation realizes the requirement.
4. Required tests have been executed.
5. The acceptance criteria have been satisfied.
6. Production behavior has been validated.

Evidence for one claim must not be used as a substitute for another.

## 5. Normalized Architecture Specification Queue

Maintain one traceable specification queue organized around architecture questions rather than implementation tasks.

The queue has five categories:

1. **Foundational contracts:** system boundaries, domain semantics, identity, ownership, and authority.
2. **Lifecycle contracts:** canonical memory, revision, conflict, forgetting, and retention.
3. **Cross-module contracts:** runtime, context, storage consistency, protocol, and adapter interactions.
4. **Safety and failure contracts:** authorization, security, concurrency, recovery, and non-resurrection.
5. **Conformance requirements:** architecture-level acceptance criteria and the evidence needed to establish them.

Every queue item must identify:

- A stable identifier.
- Its architecture topic and scope.
- The responsible specification or decision authority.
- Its current status.
- Related contracts and dependencies.
- Its acceptance criteria.
- Relevant evidence or unresolved questions.

The queue is an index of architecture work. It does not authorize implementation or independently change a source document's authority.

## 6. Architecture Status Vocabulary

Use the following vocabulary consistently.

- `DECIDED`: A decision has been explicitly accepted within a defined scope.
- `CANDIDATE`: A proposed design awaiting the required decision.
- `TO_VALIDATE`: A specified property or requirement awaiting the required validation evidence.
- `OPEN`: An unresolved question without an authoritative decision.
- `BLOCKED`: Progress is prevented by an identified prerequisite or unresolved dependency.

These labels describe decision or specification status. They do not describe production readiness.

Evidence status must remain separate from architecture status. Where the RT evidence ledger uses `PROVEN`, `PARTIAL`, `NO-TEST-EXISTS`, or `PENDING`, those labels retain their own evidence-specific meanings.

A `DECIDED` contract does not imply that its implementation is complete or validated.

A `TO_VALIDATE` requirement must not be promoted to validated merely because its conceptual design has been documented.

A `CANDIDATE` item must not be represented as an approved requirement.

Phase 2 proposals must remain explicitly distinguished from applicable Phase 1 decisions.

## 7. Architecture Change Control

Changes to this roadmap may update:

- Architecture milestone descriptions.
- Specification convergence priorities.
- Logical module navigation.
- References to applicable normative contracts and decision records.
- Architecture-maturity descriptions and status vocabulary.

Such changes must not independently:

- Amend an approved architecture contract.
- Reassign normative ownership.
- Change a decision's approval status.
- Declare a canonical current protocol or schema version.
- Authorize physical package restructuring.
- Approve implementation completion or production acceptance.
- Weaken security, authorization, consistency, forgetting, or recovery invariants.

A substantive contract change must be made in the specification that owns the affected requirement and must follow the applicable decision and approval process.

Implementation mappings must be reconciled with accepted contract changes, but must not be used to redefine those contracts.

The README remains an informative project entry point. Its five-stage roadmap must preserve the same milestone meanings and ordering as this document.

## 8. Reference Documents

The following documents provide the principal navigation and authority references:

- `README.md` — project positioning and the five-stage architecture roadmap.
- `docs/README.md` — documentation portal and reading paths.
- `01-system-architecture/system-overview.md` — system mission and boundaries.
- `01-system-architecture/component-map.md` — logical component responsibilities.
- `01-system-architecture/responsibility-matrix.md` — responsibility boundaries.
- `13-engineering-decisions/architecture-freeze-v3-contract.md` — normative V3 architecture decisions.
- `13-engineering-decisions/rt-evidence-ledger.md` — informative RT validation evidence and outstanding gaps.
- `14-ai-development/adr/` — formal architecture and engineering decision records.

References are navigation aids. Their presence does not change the approval status or authority of the referenced document.

---

**Document status:** Informative / Non-Canonical / Non-Normative architecture roadmap.

**Implementation status:** Not established by this document.

**Production validation status:** Not established by this document.

---

---

## 0. 三层架构权威边界

1. **规范权威层：** `01`–`10` 与 `13` 领域内已批准的纯架构契约及正式决策，且每份文件仅在其获批范围内有效。只有这些工件能够裁决其负责的架构要求。
2. **非规范实现映射层：** 实现映射、软件包/模块交叉引用和参考模型仅供说明，不得创建、修改或覆盖架构要求。
3. **越界实现偏差层：** `crates/**` 下所有历史或越界实现（包括 Rust crate 数量、Cargo 布局、依赖图、构建顺序和编译层次）均具有零架构权威。

任何实现工件、构建结果、测试结果、crate 数量或映射均不得反向约束或否决规范架构契约。来源冲突时，以适用且已批准的规范契约为准。

# 架构路线图（中文对照）

## 1. 目的与架构优先原则

本文档是 AI Memory Brain 架构设计与规范收敛工作的说明性、非规范性路线图与导航索引，用于概述战略背景、架构里程碑、规范收敛优先级和逻辑模块导航；不创建或修改架构要求。

AI Memory Brain 是一个架构优先项目。产品级 Runtime 实现、集成产品交付和生产验证均不属于本路线图所声称的完成范围。

本路线图定义：

- 架构设计里程碑。
- 规范收敛的预期顺序。
- 逻辑模块导航。
- 规范性架构契约与实现特定映射之间的关系。
- 用于表达架构成熟度的状态词汇。

本文档不定义 Rust 实现排期，不规定 Cargo 编译顺序，不授权代码变更，也不声称任何已记录能力已经实现。

### 1.1 架构契约权威

架构规范权威归属于 `01`–`10` 与 `13` 领域内已批准的纯架构契约及正式记录的决策，并严格受各自获批范围限制。这些规范和决策——而非本路线图或任何实现——裁决架构语义、职责、边界、不变量、状态转换和故障行为。

V3 Architecture Freeze Contract 仅在其明确规定的决策和范围内具有规范效力。本路线图仅作说明性索引，不得修改、重复制定、取代或独立扩展这些要求。

### 1.2 实现映射——非规范参考

实现映射描述某种实现如何落实已批准的架构契约，仅属于非规范参考，不具有架构裁决权。

示例可以包括物理源代码和软件包边界、crate 依赖图、特定语言的模块组织、数据库 Adapter 放置位置、Feature Gate 依赖、构建/编译顺序、CI Job、测试和实现证据。这些示例仅描述实现选择，不构成实现要求。

V3 冻结决策三在其冻结范围内，对 14 个 Rust crate 加 `benchmarks/brain-bench` 软件包的生产依赖边集合与依赖矩阵具有规范约束力。CI 分层编号与 ratchet 由 `scripts/ci/crate_layers.json` 单独实测；该实现规则文件不修改 V3 依赖边集合。除此之外的 crate 数量、Cargo 软件包布局、源码映射、构建顺序、编译层次及 benchmark 实现细节仍仅为说明性、非规范参考。映射和证据不能创建契约权威，也不能将未经验证的能力转化为已接受的架构事实。在该范围内，实现映射与已批准 V3 矩阵冲突时，以 V3 决策为准。

核销证据：[V3 附录 D 核销台账](13-engineering-decisions/architecture-freeze-v3-appendix-d-reconciliation-2026-12-08.md)（中文源文件及英文伴生文件）。

### 1.3 架构演进

进展以架构规范的成熟度和一致性衡量，而不是以 Crate、源文件、测试或已完成工程任务的数量衡量。

只有当某个里程碑的架构级交付物具有明确状态、可识别的权威来源、已记录的边界和可审查的验收标准时，该里程碑才算完成。

实现完成和生产就绪是独立的结论，需要各自的证据。

## 2. 战略架构支柱

### 支柱 A——架构与领域契约收敛

建立一致的领域语义、系统边界、所有权、生命周期规则和跨模块不变量。

解决规范之间的矛盾，不得在未作明确决策的情况下，悄然把提案或未决事项提升为规范性要求。

### 支柱 B——规范记忆架构

定义持久记忆、事件、主张、实体、证据、来源链、版本、修订和冲突处理的概念模型与契约模型。

明确规范记忆权威与其派生表示之间的关系。

### 支柱 C——Runtime、上下文与治理架构

规范检索、激活、工作上下文、同步、已应用上下文证据、遗忘、保留、授权、一致性和恢复。

确保生命周期和权威不变量不依赖于特定实现语言或软件包布局。

### 支柱 D——互操作架构

定义 Memory Brain、BMCP 和外部 Agent Adapter 之间的边界。

规范能力协商、协议语义、版本管理、交付、应用确认、对账和跨 Agent 可移植性。

### 2.1 逻辑模块导航

以下模块描述架构职责。它们不是物理部署单元、Cargo Package，也不是依赖顺序指令。

| 逻辑领域 | 架构职责 | 导航路径 |
|---|---|---|
| 系统架构 | 使命、边界、逻辑组件和数据流 | `01-system-architecture/` |
| 领域模型 | 领域概念、身份、关系和来源信息 | `02-domain-model/` |
| Memory Brain | 规范记忆概念和生命周期 | `03-memory-brain/` |
| 记忆编译器 | 摄取、提取、规范化和整合 | `04-memory-compiler/` |
| 记忆 Runtime | 检索、激活和工作上下文规划 | `05-memory-runtime/` |
| 记忆上下文 | 上下文模型、版本管理和同步 | `06-memory-context/` |
| Agent 集成 | 上下文应用和 Adapter 边界 | `07-agent-integration/` |
| BMCP 协议 | 协议契约和互操作 | `08-bmcp-protocol/` |
| 安全治理 | 安全、身份、授权和 Forget 治理 | `09-security-governance/` |
| 存储一致性 | 持久化、事务语义、恢复和一致性 | `10-storage-consistency/` |
| 工程决策 | 正式决策和技术裁定 | `13-engineering-decisions/` |

模块名称仅用于导航。其详细职责和规范性约束必须以相应权威规范为准。
## 3. 五个架构里程碑

以下五个里程碑与 `README.md` §6 中的五个阶段直接对应。

它们描述规范成熟度，而不是实现阶段或交付承诺。

### 阶段 1——架构与领域契约

**目标**

收敛基础架构和领域契约。

**架构范围**

- 系统边界和逻辑职责。
- 规范身份和领域语义。
- 记忆生命周期和修订原则。
- 所有权和权威边界。
- 作用域、权限和关键不变量。
- 对已决议要求和未决要求进行明确分类。

**架构交付物**

- 一致的系统和领域架构规范。
- 可追溯的所有权和职责定义。
- 已识别的矛盾、依赖和未决决策。
- 后续架构阶段的明确验收标准。

**里程碑退出条件**

基础契约彼此一致，权威来源可识别，剩余的 OPEN 或 CANDIDATE 项目均有明确记录。

### 阶段 2——规范记忆架构

**目标**

收敛规范记忆及其生命周期的架构。

**架构范围**

- Event 和 Memory 语义。
- Claim、Entity、Relation、Evidence 和 Provenance。
- 规范身份和版本管理。
- 修订、替代和冲突处理。
- 规范提交和权威边界。
- 规范记录与派生表示之间的关系。

**架构交付物**

- 规范记忆概念模型。
- 生命周期和状态转换规范。
- 证据和来源链要求。
- 规范权威和一致性契约。

**里程碑退出条件**

规范记忆概念、生命周期转换和权威边界均已一致地规范化，未决语义得到明确分类。

### 阶段 3——Runtime 与上下文应用架构

**目标**

收敛连接规范记忆与 Agent 执行上下文的架构。

**架构范围**

- 检索和激活语义。
- 工作集和上下文规划。
- 上下文版本管理和同步。
- Snapshot 和 Delta 语义。
- 交付和应用确认。
- Adapter 应用边界和对账。

**架构交付物**

- Runtime 职责和接口契约。
- 上下文生命周期和同步规范。
- 已应用上下文证据要求。
- 明确的故障和对账语义。

**里程碑退出条件**

架构明确区分上下文准备、交付、应用和确认，并定义相应的权威关系和版本关系。

### 阶段 4——治理与恢复架构

**目标**

收敛管理记忆安全、生命周期执行和恢复的架构。

**架构范围**

- 授权和作用域执行。
- 遗忘和保留语义。
- 派生数据失效。
- 发布和一致性边界。
- 恢复和还原不变量。
- 可审计性和安全要求。
- 故障、重试、重放和防复活属性。

**架构交付物**

- 治理和生命周期契约。
- Forget 与派生数据一致性规范。
- 恢复和故障状态定义。
- 安全不变量和架构级验收标准。

**里程碑退出条件**

相关治理和恢复契约明确其权威来源、故障边界和所需证据，但不声称实现验证已经通过。

### 阶段 5——互操作与采用架构

**目标**

收敛独立集成和跨 Agent 可移植性所需的架构。

**架构范围**

- BMCP 协议边界和兼容性。
- Agent Adapter 职责。
- 能力协商和版本语义。
- 交付、确认和对账。
- 独立符合性要求。
- 集成边界和可移植性标准。

**架构交付物**

- 互操作架构规范。
- 协议和 Adapter 职责定义。
- 版本管理和兼容性要求。
- 独立符合性和采用标准。

**里程碑退出条件**

架构明确独立集成如何使用同一规范记忆权威，而不依赖某一家模型供应商或某一种 Agent Framework。

里程碑本身不声明 BMCP 的规范性当前版本，不发布协议版本，也不确立生产符合性。这些事项仍由各自的权威记录和验收要求管理。

## 4. 架构权威与证据边界

以下表格用于区分已批准规范契约的权威性、本路线图的说明性导航角色、实现参考以及分别由其权威记录管理的证据摘要。

| 信息类别 | 权威性和允许用途 |
|---|---|
| 已批准的规范性架构契约 | 在获批范围内确立具有约束力的要求 |
| 正式架构和 Owner 决策记录 | 确立这些记录中明确记载的决策和限制 |
| 本架构路线图 | 仅作为战略背景、里程碑导航和引用的说明性非规范索引；不创建架构要求或裁决权 |
| 实现映射 | 描述已批准契约的特定实现方式 |
| RT 证据台账 | 记录验证证据和缺口；不取代规范性 V3 契约 |
| README | 提供说明性的双语项目概览和导航入口 |

### 4.1 契约优先级

如果路线图陈述与适用的已批准规范性契约冲突，则在该契约的获批范围内以相应规范性契约为准。

如果决策记录明确限制了自身范围或列出了排除项，这些排除项仍然有效。

特别是：

- Phase 1 协议基线决策不会独立声明规范性的当前 Schema 版本。
- 架构文档不代表实现已经完整。
- 测试结果不会自动证明某项契约已经完全验收。
- 实现映射不会独立转移契约所有权。
- 仅针对文档的批准不能替代尚未完成的实现侧义务。

### 4.2 证据分离

架构成熟度、实现成熟度和验证成熟度必须分别报告。

以下结论彼此不同：

1. 某项要求已经完成规范化。
2. 某项决策已经正式接受。
3. 某项实现落实了该要求。
4. 所需测试已经执行。
5. 验收标准已经满足。
6. 生产行为已经验证。

一种结论的证据不得替代另一种结论的证据。

## 5. 规范化架构规范队列

维护一个可追溯的规范队列，并围绕架构问题组织，而不是围绕实现任务组织。

该队列分为五类：

1. **基础契约：** 系统边界、领域语义、身份、所有权和权威。
2. **生命周期契约：** 规范记忆、修订、冲突、遗忘和保留。
3. **跨模块契约：** Runtime、上下文、存储一致性、协议和 Adapter 交互。
4. **安全与故障契约：** 授权、安全、并发、恢复和防复活。
5. **符合性要求：** 架构级验收标准，以及证明这些标准所需的证据。

每个队列项目必须标明：

- 稳定标识符。
- 架构主题和范围。
- 负责的规范或决策权威。
- 当前状态。
- 相关契约和依赖。
- 验收标准。
- 相关证据或未决问题。

该队列是架构工作的索引。它不授权实现，也不独立改变源文档的权威性。

## 6. 架构状态词汇

统一使用以下状态词汇。

- `DECIDED`：某项决策已在明确范围内被正式接受。
- `CANDIDATE`：一项提议中的设计，正在等待所需决策。
- `TO_VALIDATE`：一项已规范化的属性或要求，正在等待所需验证证据。
- `OPEN`：尚无权威决策的未决问题。
- `BLOCKED`：进展因已识别的前置条件或未解决依赖而受阻。

这些标签描述决策或规范状态，不描述生产就绪程度。

证据状态必须与架构状态分开。如果 RT 证据台账使用 `PROVEN`、`PARTIAL`、`NO-TEST-EXISTS` 或 `PENDING`，这些标签仍保留各自特定于证据的含义。

`DECIDED` 契约不意味着其实现已经完成或通过验证。

不得仅仅因为某项 `TO_VALIDATE` 要求已有概念设计文档，就将其提升为已验证状态。

不得把 `CANDIDATE` 项目表示为已批准要求。

Phase 2 提案必须始终与适用的 Phase 1 决策明确区分。

## 7. 架构变更控制

对本路线图的变更可以更新：

- 架构里程碑说明。
- 规范收敛优先级。
- 逻辑模块导航。
- 对适用规范性契约和决策记录的引用。
- 架构成熟度描述和状态词汇。

此类变更不得独立执行以下事项：

- 修改已批准的架构契约。
- 重新分配规范性所有权。
- 改变某项决策的批准状态。
- 声明规范性的当前协议或 Schema 版本。
- 授权物理软件包重构。
- 批准实现完成或生产验收。
- 削弱安全、授权、一致性、遗忘或恢复不变量。

实质性的契约变更必须在拥有受影响要求的规范文件中完成，并遵循适用的决策和批准流程。

实现映射必须与已接受的契约变更保持一致，但不得用于重新定义这些契约。

README 仍然是说明性项目入口。其五阶段路线图必须保留与本文档相同的里程碑含义和顺序。

## 8. 参考文档

以下文档提供主要导航和权威参考：

- `README.md` — 项目定位和五阶段架构路线图。
- `docs/README.md` — 文档门户和阅读路径。
- `01-system-architecture/system-overview.md` — 系统使命和边界。
- `01-system-architecture/component-map.md` — 逻辑组件职责。
- `01-system-architecture/responsibility-matrix.md` — 职责边界。
- `13-engineering-decisions/architecture-freeze-v3-contract.md` — 规范性 V3 架构决策。
- `13-engineering-decisions/rt-evidence-ledger.md` — 说明性的 RT 验证证据和未完成缺口。
- `14-ai-development/adr/` — 正式架构和工程决策记录。

这些引用仅用于导航。引用的存在不会改变被引用文档的批准状态或权威性。

---

**文档状态：** Informative / Non-Canonical / Non-Normative（说明性、非规范）架构路线图。

**实现状态：** 本文档不确立实现状态。

**生产验证状态：** 本文档不确立生产验证状态。
