---
document_metadata:
  steward: "Architecture Governance"
  domain: "architecture"
  role: "reference"
  lifecycle:
    approval:
      decision_status: "Draft"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: null
    usage_status: "Active"
    modification_status: "Modified"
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
    canonical_scope_keywords: []
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Informative"
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
    mirrors: []
---

# 模块到文档层逻辑导航（非规范参考）

- Document ID: ARCH-MODULE-DOC-MAP-001
- Version: 1.1
- Status: Draft — Non-normative Reference (legacy 14-row carrier table retained solely for `check_module_doc_map.py` CI transition compatibility)
- English counterpart: MODULE_DOC_MAP.en.md

## 1. 目的与权威边界 / Purpose and Authority Boundary

本文件仅提供逻辑架构领域与规范文档路径之间的导航参考。它不是代码模块注册表、实现映射规范或 CI 一致性契约。

本文件及其映射均为 **Non-normative Reference（非规范参考）**：它们不建立、批准或定义任何架构层面的文档路径与 Rust crate、Cargo package 或物理代码单元一一对应要求。此处的“非规范”仅指架构权威层级，不表示仓库当前没有相关操作性门禁；现行 CI 对承载表实施的机械校验及其合并阻断效果，作为独立的仓库流程约束，详见下文“当前 CI 过渡期限制”。

This document is an informative navigation reference between logical architecture domains and specification paths. It is not a code-module registry, implementation-mapping specification, or CI consistency contract.

This document and its mappings are **Non-normative Reference**: they do not establish, approve, or define an architecture-level one-to-one requirement between documentation paths and Rust crates, Cargo packages, or physical code units. “Non-normative” here describes architecture authority only; it does not mean that the repository currently has no operational gate. The mechanical validation and merge-blocking effect currently applied by CI to the carrier table are a separate repository-process constraint, as described in the “Current CI transition limitation” below.

**Current CI transition limitation / 当前 CI 过渡期限制：** The existing `scripts/ci/check_module_doc_map.py` hard gate still mechanically validates the carrier table against the workspace: it checks crate/document-root pairing, uniqueness, and row-count equality. Consequently, a crate-topology change or a changed table row can currently fail CI even though this document grants the table no architecture authority. This is a temporary repository-process constraint, not a normative architecture requirement or evidence that crate layout defines architecture. Until the checker is changed outside this documentation-only scope, maintainers must treat such failures as an operational migration blocker—not as grounds to amend or reinterpret an approved architecture contract. Exit condition: the hard gate no longer requires crate/document-root bijection or row-count equality; its replacement validation must pass when crate topology changes without any normative-specification change.

**当前 CI 过渡期限制：** 现有 `scripts/ci/check_module_doc_map.py` hard gate 仍会将承载表与 workspace 实际状态进行机械校验，包括 crate/文档根路径配对、唯一性及行数相等。因此，即使本文件不赋予该表任何架构权威，当前 crate 拓扑变化或表格行变化仍可能导致 CI 失败。这是临时仓库流程约束，不是规范架构要求，也不表示 crate 布局定义架构。在本纯文档变更范围之外的 checker 修改完成前，维护者必须将此类失败视为操作性迁移阻塞，不得据此修改或重新解释已批准的架构契约。退出条件：hard gate 不再要求 crate 与文档根路径双射或行数相等；替代校验必须能够在 crate 拓扑变化、规范文件不变时通过。

## 2. 逻辑领域导航 / Logical Domain Navigation

| 逻辑领域 / Logical domain | 规范文档导航路径 / Specification navigation path | 导航范围 / Navigation scope |
|---|---|---|
| System architecture | `01-system-architecture/` | Mission, boundaries, logical components, responsibilities |
| Domain model | `02-domain-model/` | Domain concepts, identity, relationships, provenance |
| Memory Brain | `03-memory-brain/` | Canonical memory concepts and lifecycle |
| Memory compiler | `04-memory-compiler/` | Ingestion, extraction, normalization, consolidation |
| Memory runtime | `05-memory-runtime/` | Retrieval, activation, working-context planning |
| Memory context | `06-memory-context/` | Context model, versioning, synchronization |
| Agent integration | `07-agent-integration/` | Adapter and context-application boundaries |
| BMCP protocol | `08-bmcp-protocol/` | Protocol contracts and interoperability |
| Security governance | `09-security-governance/` | Security, identity, authorization, Forget governance |
| Storage consistency | `10-storage-consistency/` | Persistence, transaction semantics, recovery, consistency |
| Engineering decisions | `13-engineering-decisions/` | Formal decisions and technical rulings |

上述路径用于定位相应领域的规范文件，不定义物理部署单元、crate 归属、代码依赖或构建/编译顺序。

These paths locate the relevant domain specifications. They do not define physical deployment units, crate ownership, code dependencies, or build/compilation order.

### 2.1 文档根路径与承载 crate 导航（非规范参考 / Non-normative Reference）

下表只记录"当前仓库里，某文档根路径由哪个 crate 就近承载"这一事实性导航信息，供读者定位代码。它不是一一对应契约，不是代码模块注册表，也不构成对本文件之外任何架构规范、crate 数量或依赖图的约束；`crates/**` 对架构规范具有零权威。

The table below only records the factual navigation fact "which crate currently happens to host the code nearest to a given documentation root". It is not a normative one-to-one architecture contract, not a code-module registry, and it constrains no architecture specification, crate count, or dependency graph. **Operational caveat:** the current CI hard gate nevertheless enforces a temporary one-to-one inventory check, as disclosed in §1; that enforcement is not architecture authority and remains an unresolved migration limitation.

| # | 文档根路径 / Documentation root | 承载 crate / Carrier crate | 导航说明 / Navigation note |
|---:|---|---|---|
| 1 | `00-governance` | `memory-authorization` | 治理与授权约定 / Governance and authorization conventions |
| 2 | `01-system-architecture` | `bmcp-server` | 系统架构与服务边界 / System architecture and service boundary |
| 3 | `02-domain-model` | `memory-domain` | 领域模型与概念约定 / Domain model and concept conventions |
| 4 | `03-memory-brain` | `memory-store` | Memory Brain 核心概念 / Memory Brain core concepts |
| 5 | `04-memory-compiler` | `memory-compiler` | 编译流程与约定 / Compilation pipeline and conventions |
| 6 | `05-memory-runtime` | `memory-runtime` | Runtime 行为与约束 / Runtime behavior and constraints |
| 7 | `06-memory-context` | `memory-context` | Context 模型与交付约束 / Context model and delivery constraints |
| 8 | `07-agent-integration` | `agent-integration` | Agent 接入与集成边界 / Agent integration boundary |
| 9 | `08-bmcp-protocol` | `bmcp-protocol` | 协议结构与协议约定 / Protocol structure and conventions |
| 10 | `09-security-governance` | `memory-storage` | 安全治理与存储访问约束 / Security governance and storage access constraints |
| 11 | `10-storage-consistency` | `memory-storage-sqlite` | 存储物理一致性 / Physical storage consistency |
| 12 | `docs/zh-CN/12-testing-and-acceptance` | `brain-cli` | 测试与验收规范 / Testing and acceptance specification |
| 13 | `13-engineering-decisions` | `memory-event-store` | 工程决策与技术裁决 / Engineering decisions and technical rulings |
| 14 | `14-ai-development` | `memory-event-store-sqlite` | AI 开发治理与执行约束 / AI development governance and execution constraints |

**已知失真映射披露（`#3141`）：** 上表第 1 行（`00-governance -> memory-authorization`）、第 10 行（`09-security-governance -> memory-storage`）、第 13 行（`13-engineering-decisions -> memory-event-store`）与第 14 行（`14-ai-development -> memory-event-store-sqlite`）系早期 1:1 双射 CI 校验产生的人为占位配对，**不具有任何架构语义或所有权含义**；待独立 CI 车道退役 `scripts/ci/check_module_doc_map.py` 的 1:1 双射要求后整体移除该过渡表。

该表的内容及行数不定义、修改或裁决架构要求；但在当前 checker 移除相应检查前，表格变更或 crate 拓扑变化仍可能触发 CI 合并门禁失败。该失败属于仓库流程层面的操作性约束，不会因此使表格成为架构规范或赋予其架构裁决权。Any change to architecture requirements must be made in the owning normative specification, never by editing this table.

## 3. 双语文档导航 / Bilingual Documentation Navigation

`docs/en/<domain>/` and `docs/zh-CN/<domain>/` may contain reader-facing language counterparts. Their existence, directory layout, or count does not establish implementation ownership or physical package mapping.

`docs/en/<domain>/` 与 `docs/zh-CN/<domain>/` 可包含面向读者的语言对应版本。其存在、目录布局或数量不构成实现归属或物理软件包映射依据。

## 4. 实现与参考模型边界 / Implementation and Reference-Model Boundary

- `crates/**` is outside the normative architecture authority layer and has zero authority to define, amend, or veto architecture requirements.
- Rust crate count, Cargo package boundaries, dependency graphs, and compilation/build order are implementation details, not architecture constraints.
- Issue #1874 may retain its non-normative reference-model and staged reference-validation evidence-tracking responsibilities. Neither that issue nor its reference implementation can reverse-constrain or invalidate approved architecture specifications.
- Any conflict must be resolved against the applicable approved pure-architecture contract, not by adapting the contract to an implementation.

- `crates/**` 位于规范架构权威层之外，对架构要求的定义、修改或否决均具有零权威。
- Rust crate 数量、Cargo package 边界、依赖图以及编译/构建顺序均属于实现细节，不是架构约束。
- Issue #1874 可继续承担非规范参考模型和阶段性参考验证证据追踪职责。该 Issue 及其参考实现均不得反向约束或否决已批准的架构规范。
- 发生冲突时，必须依据适用且已批准的纯架构契约裁决，不得要求契约迁就某项实现。

## 5. 变更规则 / Change Rules

Update this navigation reference when logical domain paths change. Such an update does not authorize changes to code packages, crate counts, implementation dependencies, or CI enforcement. Any architecture requirement change must be made in its owning normative specification and follow the applicable approval process.

逻辑领域路径发生变化时，应更新本导航参考。此类更新不授权修改代码软件包、crate 数量、实现依赖或 CI 强制规则。任何架构要求变更都必须在其所属规范文件中完成，并遵循适用的批准流程。
