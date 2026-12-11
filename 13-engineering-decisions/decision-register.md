---
document_metadata:
  domain: architecture
  role: decision-record
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# M17 — 工程决策登记表

## 1. 目的与使用规则

本登记表为 `13-engineering-decisions/` 中的工程决策记录提供导航和状态摘要。它用于帮助读者定位记录、理解其当前状态及识别尚未解决的限定条件。

本登记表是非规范性索引，不取代任何源记录，不独立批准决策，也不改变源记录的权威性。若登记表与源记录不一致，应以源记录为准，并通过独立变更修正登记表。

十份核心 ADR 的候选状态与 Owner 审批边界统一见 §6。

## 2. 状态词汇

| 状态值 | 含义 |
|---|---|
| `DECIDED` | 在该条记录明确限定的范围内，决定已经形成；不得将其扩大解释为未注明范围的实现批准。 |
| `RECOMMENDED` | 已提出建议，但建议本身不等同于正式批准或规范性采纳。 |
| `CANDIDATE` | 仍在评估或等待验证的候选方案，尚不能视为已采纳设计。 |
| `BLOCKED` | 因缺少必要证据、评审、接受或其他前置条件，相关事项尚不能完成。 |
| `OPEN` | 该问题仍未解决，尚无足够依据作出最终决定。 |
| `SUPERSEDED` | 已由明确的后续记录取代；历史记录仍可为审计和追踪目的保留。 |
| `WITHDRAWN` | 已撤回，不应再作为当前建议或有效决定使用。 |
| `OUT_OF_SCOPE` | 不属于该记录或本分区当前明确界定的范围。 |
| `NOT_CREATED` | 仅表示计划登记的记录尚未创建：当前没有该 ADR 的正文，也没有可供登记的 ADR 决策内容。它是记录存在性状态，不是决策成熟度状态，不表示方案已提出、评审、批准或冻结。 |

`NOT_CREATED` 与既有状态的关系：

- `NOT_CREATED` 不替代、升级或重新解释 `DECIDED`、`RECOMMENDED`、`CANDIDATE`、`BLOCKED`、`OPEN`、`SUPERSEDED`、`WITHDRAWN` 或 `OUT_OF_SCOPE`。
- `BLOCKED` 描述已有事项因前置条件而不能完成；`OPEN` 描述已有问题尚未解决；`CANDIDATE` 描述已有候选方案。它们均不能准确表达 ADR 正文尚不存在这一记录事实。
- `NOT_CREATED` 只应用于蓝图明确要求在业主评审后创建、但当前尚不存在的 ADR 条目。待创建 ADR 的初始建议仍按蓝图原文单独限定，不因登记而变成 ADR 的正式决定。
- `NOT_CREATED` 不表示创建工作已经获得批准或排期，也不代表任何业主已完成评审。

一条记录可以同时包含多个状态限定。例如，某项语义原则可能已经 `DECIDED`，但其实现算法仍为 `CANDIDATE`，或某项跨分区契约仍然 `BLOCKED`。这些限定必须完整保留，不得简化成单一的已完成状态。

## 3. B 类决策记录

来源记录：`13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/domain-model-decision-record.md`。本节仅索引该记录中的 `B-DEC-001` 至 `B-DEC-012` 及其状态，不复制正文。各项状态以源记录对应决策条目的 `Status` 字段为依据；第 3.1 节保留各项状态的具体语义限定。

| 标识 | 状态 | 分区 | 主题与限定 | 处置 |
|---|---|---|---|---|
| B-DEC-001 | `DECIDED (semantic principle); CANDIDATE (implementation ID algorithm)` | B | 语义原则已经决定；具体实现 ID 算法仍为候选。 | `INDEX_ONLY` |
| B-DEC-002 | `CANDIDATE` | B | 相关决策主题仍处于候选阶段，尚未形成可视为已采纳的最终结论。 | `INDEX_ONLY` |
| B-DEC-003 | `DECIDED` | B | 该记录所明确限定的决策范围内已形成决定。 | `INDEX_ONLY` |
| B-DEC-004 | `BLOCKED / OPEN` | B | 源记录 Status 原文为 `BLOCKING / OPEN`；本登记仅将索引词表中的 `BLOCKING` 归一化为 `BLOCKED`，并原样保留源记录中的 `OPEN`，因此 `BLOCKED / OPEN` 是登记层的规范化显示，不是源记录原文。当前 B 优先的 Option A 仅为 `CANDIDATE`，尚未获得正式 Architecture Governance 批准；没有任何方案已决定、接受或冻结 Schema。 | `INDEX_ONLY` |
| B-DEC-005 | `DECIDED (semantic distinctions); OPEN (identity granularity)` | B | Source、Evidence 与 Provenance 的语义区分已经决定；每条 Source/Provenance 边的独立身份粒度仍未解决。 | `INDEX_ONLY` |
| B-DEC-006 | `CANDIDATE (recommendation); OPEN (exact schema/authority)` | B | 保留 Event/Observed/Recorded/Valid/Transaction 五类时间轴区分；选择性双时态能力仅为候选建议，不建议普遍设置双时态字段。精确 Schema 及其权威性仍未解决。 | `INDEX_ONLY` |
| B-DEC-007 | `RECOMMENDED` | B | 该记录提出建议；建议不等同于正式批准或规范性采纳。 | `INDEX_ONLY` |
| B-DEC-008 | `RECOMMENDED` | B | 该记录提出建议；建议不等同于正式批准或规范性采纳。 | `INDEX_ONLY` |
| B-DEC-009 | `DECIDED (semantic distinctions); BLOCKED (exact Applied/JF-10 contract)` | B | 语义区分已经决定；精确的 Applied/JF-10 契约仍受阻塞。 | `INDEX_ONLY` |
| B-DEC-010 | `DECIDED (semantic split); OPEN (global completion and physical proof)` | B | Forget、Forgotten、Deleted 与 Purged 的语义区分已经决定；全局完成状态及物理清除证据仍未解决。 | `INDEX_ONLY` |
| B-DEC-011 | `DECIDED (B delegated L1/L2 semantic boundary); BLOCKED (joint Storage acceptance, fresh A review and L4 evidence)` | B | B 委派的 L1/L2 语义边界已经决定；联合 Storage 接受、重新进行 A 评审及 L4 证据仍是阻塞条件。 | `INDEX_ONLY` |
| B-DEC-012 | `CANDIDATE / RECOMMENDED (semantic boundary); BLOCKED (production crypto/trust/ingress)` | B | 语义边界仍处于候选/建议状态；生产级密码学、信任与入口条件仍受阻塞。 | `INDEX_ONLY` |

### 3.1 限定语

**B-DEC-001**

语义原则已经在源记录中决定。具体实现 ID 算法仍为候选。

**B-DEC-002**

类型化引用区分被提议用于规范性采纳。现有委派技术证据不构成新的 B 业主接受。

**B-DEC-003**

认识状态与生命周期的分离已经在源记录中决定。

**B-DEC-004**

Fact/Claim 身份仍受阻塞。当前 B 优先的 Option A 是候选方案，不是已批准架构；正式 Architecture Governance 批准仍不存在。源记录 `domain-model-decision-record.md` 的 Status 字段原文为 `BLOCKING / OPEN`；本登记仅将索引词表中的 `BLOCKING` 归一化为 `BLOCKED`，并原样保留 `OPEN`。因此，登记值 `BLOCKED / OPEN` 不应被误读为源记录的逐字状态。

**B-DEC-005**

Source、Evidence 与 Provenance 之间的区分已经决定。每条 Source/Provenance 边的独立身份粒度仍未解决。

**B-DEC-006**

时间区分作为建议保留。精确 schema 及其权威性仍未解决。

**B-DEC-007**

该建议不是对通用 Event Sourcing 架构的正式批准。

**B-DEC-008**

该建议不构成对图数据库或本体的批准。

**B-DEC-009**

语义区分已在源记录中决定。精确的 Applied/JF-10 契约仍受阻塞。

**B-DEC-010**

Forget、Forgotten、Deleted 与 Purged 之间的语义区分已经决定。全局完成状态及物理 purge 证据仍未解决。

**B-DEC-011**

B 的委派技术批准包含明确限定。Storage v3.2.11 尚未获得联合接受或冻结；仍需要新的 A 评审和 L4 证据。

**B-DEC-012**

语义边界仍是候选/建议方向。生产级密码学、信任与入口条件仍受阻塞。

## 4. B 类 Fact/Claim 身份记录

来源记录：`13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/fact-claim-identity-adr.md`。本节仅索引该记录的身份状态与限定；状态依据源记录的 ADR `Status` 字段，Option A 与 C2/Option B 的关系依据源记录的替代说明。

| 标识 | 状态 | 分区 | 主题与限定 | 处置 |
|---|---|---|---|---|
| B-ADR-FACT-CLAIM-001 | `BLOCKED` | B | Fact/Claim 身份记录。Option A 仍是候选方案，尚未成为已决定、已接受或已冻结的模式。C2/Option B 不再作为当前 B 优先候选；该记录不构成对其正式取代关系的新增裁决。 | `INDEX_ONLY` |

### 4.1 限定语

源记录状态为：

`DECISION REQUEST / CANDIDATE — NOT DECIDED, NOT ACCEPTED, NOT SCHEMA-FROZEN`。

当前建议为 Option A——独立的 Fact attestation object 与 Claim proposition thread。该建议状态为 `CANDIDATE / NOT APPROVED`。

历史建议为 C2 / Option B——Fact as a qualified Claim。其仅在“当前 B 优先候选”这一范围内被标记为 `SUPERSEDED`，不表示整个 ADR 已被取代。

本登记表不授权任何 Fact/Claim schema freeze。Fact/Claim 身份记录仍为 `BLOCKED`；本节新增的核心 ADR 登记不改变该状态或其限定。

## 5. C 类决策记录

来源记录：`13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-decision-record.md`。本节仅索引该记录中的 `C-DEC-001` 至 `C-DEC-006` 及其状态。

| 标识 | 状态 | 分区 | 主题与限定 | 处置 |
|---|---|---|---|---|
| C-DEC-001 | `DECIDED (边界原则；依据现有主 C Overview 和责任矩阵)` | C | Agent Runtime 位于 Brain 规范域权威边界之外；Brain 保留规范 Memory 权威。 | `INDEX_ONLY` |
| C-DEC-002 | `DECIDED (B epistemic distinctions + C boundary); OPEN (exact pipeline)` | C | 模型输出是不可信的候选数据。生成本身不建立真实性、验证结果或规范性状态；验证/来源信息及 D/E 规则仍为强制要求，精确处理流水线仍未解决。 | `INDEX_ONLY` |
| C-DEC-003 | `CANDIDATE (exact joint adoption OPEN)` | C | 保留 C Provider Handoff Outcome 五态代数：`HANDOFF_ACCEPTED`、`HANDOFF_REJECTED`、`NOT_INVOKED`、`UNKNOWN`、`IN_DOUBT`；精确联合采纳仍未解决。 | `INDEX_ONLY` |
| C-DEC-004 | `CANDIDATE` | C | Layered Provider Capability Registry（分层 Provider Capability Registry）仍为候选方案，尚非已批准的实现契约。 | `INDEX_ONLY` |
| C-DEC-005 | `CANDIDATE (A topology remains unapproved)` | C | Modular Integration Layer，而非分布式服务；A 的拓扑批准仍未完成。它与蓝图 TEC-016 Deployment 是不同记录，不得互相替代；两者的范围和状态分别依据各自来源。 | `INDEX_ONLY` |
| C-DEC-006 | `CANDIDATE` | C | 使用 OTel trace context（采用 W3C Trace Context）进行因果可观测性追踪；审计与授权证据仍由 I 负责。 | `INDEX_ONLY` |

### 5.1 业主 Phase 1 裁决记录（2026-12-01）

以下五条记录登记业主已作出的范围限定决定。登记表只索引这些决定，不扩张其适用范围，也不证明实现或验证已经完成。

| 标识 | 状态 | 分区 | 决定、范围限定与证据锚点 | Phase | 复核条件 | 处置 |
|---|---|---|---|---|---|---|
| C-DEC-007 | `DECIDED (Reference Workspace Inventory Only)` | C / Architecture | 保留现有 14 个物理 Cargo crate，不作破坏性合并；按四个逻辑支柱映射至 12 个职责 crate，并将 `crates/brain-cli` 单列为 `E2E-VS-01` 垂直切片总装入口。**纯架构边界限定（`#3141`）**：依据 `ARCHITECTURE_ROADMAP.md` §0/§1.4（`FC-3`）与 `01-system-architecture/system-boundaries.md` §3.5，`crates/**` 具有零架构权威；本条目仅记录 Phase 1 参考 Rust 工作区的物理清点口径（14 个 `crates/*` 目录 + 1 个 `benchmarks/brain-bench`），不构成对纯架构逻辑分层的规范约束。证据锚点：`ARCHITECTURE_ROADMAP.md`；`#1988`、`#2001`、`#2043`。 | Phase 1 | 复核纯架构规范不受物理 crate 拓扑反向约束；参考工作区拓扑变更另行裁决。 | `INDEX_ONLY` |
| C-DEC-008 | `DECIDED` | C / Protocol | BMCP `1.2.17` 是 Phase 1 唯一 `DECIDED` 协议基线。范围仅覆盖 Phase 1 协议冻结与一致性判断，不表示超出该版本的协议能力已被采纳。证据锚点：`#2062`、`#1999`、`#2022`。 | Phase 1 | 复核协议门禁、基线引用及相关文档均指向 BMCP `1.2.17`；协议基线变更须形成新的明确业主决定。 | `INDEX_ONLY` |
| C-DEC-009 | `DECIDED` | C / Protocol | BMCP `1.3.0` 中超出 `1.2.17` 的特性统一归为 Phase 2 演进项，不得作为 Phase 1 冻结或合入的阻塞条件。此决定仅调整阶段归属，不预先批准任何 `1.3.0` 特性的最终设计。证据锚点：`#2062`、`#1999`、`#2022`。 | Phase 2 | 复核 Phase 1 文档、门禁及验收条件未将 `1.3.0` 特性列为前置要求；Phase 2 特性须另行评审和决定。 | `INDEX_ONLY` |
| C-DEC-010 | `DECIDED (Pure-Arch Semantics; Crate Ref Non-Normative)` | C / Security & Identity | Phase 1 禁止静默 reinstatement。任何恢复必须以带新 provenance 的新 Revision/Claim 追加，保持 append-only；`ActorRef`、`ScopeRef` 与单调 `PermissionEpoch` 的规范权威位于 `02-domain-model/` 与 `09-security-governance/` 及 `01-system-architecture/governance/TYPE_OWNERSHIP.md`（`R09`），`crates/memory-domain` 与 `crates/memory-authorization` 仅为 Phase 1 参考实现锚点（对纯架构规范零权威）。范围不包括外部联邦或密钥轮换的详细方案。证据锚点：`#2022`；`01-system-architecture/governance/TYPE_OWNERSHIP.md`。 | Phase 1 | 复核撤销后恢复路径不会重活化或改写原 Revision/Claim，且身份、Scope、Epoch 语义与 `TYPE_OWNERSHIP.md` 一致；联邦与密钥轮换另按 Phase 2 复核。 | `INDEX_ONLY` |
| C-DEC-011 | `DECIDED` | Storage 权威 | D 是唯一逻辑 Fence/Cursor 签发者。本地 SQLite AUTOINCREMENT 序列、隐式 rowid 及其他 Storage 本地单调计数器不得形成竞争性的逻辑签发权威。Storage 只持久化并执行 D 签发的值。FTS5 仍是 external-content index 候选方案，在全部强制升格条件满足前保持 `TO_VALIDATE`。此处 `TO_VALIDATE` 限定 external-content index 的具体实现及其升格，不改变 ADR-TEC-003 蓝图初始建议表中 lexical search engine selection 的 `DECIDED / FROZEN` 状态；该状态仅适用于初始 E2E-VS-01 原型的实现选择，不冻结生产索引选型；两者范围不同。决策来源：Owner Ruling 2026-12-01 §4；权威契约记录：`storage-physical-consistency-contract.md` §6.4 Entry 1 和 Entry 2。历史引用：#2022。实现证据独立跟踪，不得从本决策记录或其历史引用推断实现符合性。 | 架构治理 | 适用的检查点与证据要求仍须独立满足；FTS5 升格要求全部强制条件通过。 | Owner 裁决引用；不构成独立实现或证据接受。 |

**INDEX_ONLY 权威与证据说明**

`INDEX_ONLY` 记录仅作为导航引用，不构成独立 Owner 裁决。必须区分权威决策来源与实现/证据引用。历史 Issue 或 PR 引用不得被表述为后续 Owner 裁决的来源。`INDEX_ONLY` 记录不构成实现符合性、检查点闭合或证据接受的证明。

### 5.2 限定语

C-DEC-001 记录 Agent Runtime 位于 Brain 规范域权威边界之外这一边界原则。

C-DEC-002 记录模型输出是不可信的候选数据；精确处理流水线仍未解决。

C-DEC-003 保留五状态 Provider Handoff 候选：

`HANDOFF_ACCEPTED`、`HANDOFF_REJECTED`、`NOT_INVOKED`、`UNKNOWN` 和 `IN_DOUBT`。联合采纳仍未解决。

C-DEC-004 提出分层 Provider Capability Registry；它不是已批准的实现契约。

C-DEC-005 提出 local-first modular monolith 中的模块化集成层；该表述直接依据源记录 C-DEC-005 的 Decision：“modular logical layer in a local-first modular monolith; optional isolated inference process.” 该项仍为 `CANDIDATE`，A 的拓扑批准仍不存在。

C-DEC-006 提出使用 OTel trace context（采用 W3C Trace Context）进行因果可观测性追踪；审计与授权证据仍由 I 负责。

源记录中以下事项仍未解决：

- C crypto profile 与 I trust profile 注册。
- H 1.2.15 validator/CI 与 Storage successor bundle。
- G Applied exact predicate 与端到端接受。
- I tool permission/capability policy。
- Provider API version 与 SDK/license pins。
- Runtime repository 与承担责任的 engineering owner。

### 5.3 V3 架构冻结 Owner 签核决定索引（`OD-01`–`OD-04`）

来源记录：`13-engineering-decisions/architecture-freeze-v3-contract.en.md` §2（中文对照：`13-engineering-decisions/architecture-freeze-v3-contract.md` §2）。以下条目仅索引 V3 冻结契约中的四项 Owner 签核决定，保留其历史版本批准（`APR-2026-0008` / `APR-2026-0007`）与当前修订 `Under-Review / Pending-Reapproval` 边界；与 `C-DEC-007` / `FC-3` 保持一致（14 个 workspace crates 按四逻辑支柱映射至 12 个职责 crate + `brain-cli` 装配入口，另含 `benchmarks/brain-bench` 作为测试/基准成员；`crates/**` 对纯架构规范零权威）。

| 标识 | 状态 | 分区 | 决定摘要与范围限定 | 处置 |
|---|---|---|---|---|
| OD-01 | `DECIDED (Historical APR-2026-0008; current revision Under-Review / Pending-Reapproval)` | Storage / Architecture | 单一物理 SQLite 文件 `brain.sqlite` 与单一 `SqliteUnitOfWork` 原子提交；拒绝 Phase 1 多文件布局；`benchmarks/brain-bench` 纳入 14-crate（+ `brain-bench`）参考工作区治理，且不得绕过 `memory-runtime` 证明生产安全性。 | `INDEX_ONLY` |
| OD-02 | `DECIDED (Historical APR-2026-0008; SLA values pending calibration)` | Security / Storage | Forget 双阶段 SLA 分离（T1 在线原子抑制/失效 + T2 异步物理清除）；明文 SQLite 最高声明 **L3 SQLite Artifact Purge**，L4 需加密与密钥销毁；T1/T2 数值保持 `[待实测校准]`。 | `INDEX_ONLY` |
| OD-03 | `DECIDED (Historical APR-2026-0008; tunable params pending calibration)` | Runtime / Context | 确认 `CachePolicy::Balanced` 为默认策略；`Ephemeral vs K-turn`、`ThinkingWindow.k`、`ProjectionThresholds` 等可调参数保持 `[待实测校准]`，由 `benchmarks/brain-bench` / `#2184` Calibration Suite 实测校准。 | `INDEX_ONLY` |
| OD-04 | `DECIDED (Historical APR-2026-0008; Phase 2 features deferred)` | Domain / Protocol | Phase 1 采用最小时间语义与只读 BMCP；完整双时态（`valid-time`/`system-time`）及 BMCP 写操作/多 Agent Registry 保留至 Phase 2 门禁之后。 | `INDEX_ONLY` |

## 6. 核心架构 ADR 登记

本表保留十条核心架构 ADR 的标识、主题、初始建议及历史蓝图状态；`ADR-TEC-*` 与 `TEC-0NN` 是两套不同编号，仅按主题关联，不得互相替换。

本节所引用的蓝图来源固定为 commit `40afc35eb83761aa0f64dac893198bb064542a49`，对应文件 `13-engineering-decisions/technology-architecture-blueprint.md` 的 Git blob SHA-1 为 `19c469475875afcd9c32038ce037f697a5ee359e`。引用位置为该文件 §15、D/E/Storage 原子契约限制第 90 行、Fact/Claim 限制第 91 行，以及初始建议表第 643–660 行。上述 pin 用于标识本登记所依据的不可变来源，不改变来源文本的含义或权威性。复算 blob 与行号时，可在仓库根目录直接执行以下命令；命令先校验 blob SHA-1，再输出所引用的原始行号：

```bash
set -eu
commit=40afc35eb83761aa0f64dac893198bb064542a49
path=13-engineering-decisions/technology-architecture-blueprint.md
expected=19c469475875afcd9c32038ce037f697a5ee359e
actual="$(git rev-parse "${commit}:${path}")"
test "$actual" = "$expected"
printf 'Verified blob SHA-1: %s\n' "$actual"
git show "${commit}:${path}" | nl -ba | sed -n '90,91p;643,660p'
```

下表保留蓝图初始建议及其历史状态；这些限定仅适用于各自蓝图条目，不改变新建 ADR 的候选状态。

| 标识 | 状态 | 分区 | 主题与限定（蓝图初始建议及状态） | 处置 |
|---|---|---|---|---|
| [ADR-TEC-001](adr/ADR-TEC-001.md) | `CANDIDATE` | `13-engineering-decisions/adr/` | Primary transactional database and transaction model。初始建议对应项：SQLite + WAL for single-node prototype，状态 `CANDIDATE / TO_VALIDATE`；PostgreSQL evolution path for multi-writer/remote database，状态 `CANDIDATE`。这些是蓝图初始建议，不是已创建 ADR 的决定。（蓝图 TEC-003、TEC-004） | `INDEX_ONLY` |
| [ADR-TEC-002](adr/ADR-TEC-002.md) | `CANDIDATE` | `13-engineering-decisions/adr/` | Canonical persistence, event/outbox, and blob storage layout。初始建议对应项：content-addressed local filesystem plus metadata，状态 `RECOMMENDED`；versioned SQL migrations and compatibility checks，状态 `RECOMMENDED`；transactional outbox plus durable DB-backed workers initially，状态 `CANDIDATE`。蓝图第 90 行另记：D/E/Storage 的原子 producer-admission、fence-installation、dependency-registration 与 publication 契约仍为 `OPEN`，待可实现的操作语义与测试；该项不是本 ADR 的初始建议。（蓝图 TEC-005、TEC-017、TEC-018） | `INDEX_ONLY` |
| [ADR-TEC-003](adr/ADR-TEC-003.md) | `CANDIDATE` | `13-engineering-decisions/adr/` | Lexical search engine selection。初始建议对应项：FTS5 first; Tantivy comparison，状态 `DECIDED / FROZEN`。该冻结状态仅适用于初始 E2E-VS-01 原型的实现选择，不建立冻结技术基线、不要求生产环境采用 SQLite FTS5、不冻结索引架构，也不构成对任何最终索引技术的批准。生产索引选型仍须经过明确技术评估、性能证据、运维要求及适用的 Owner 接受与冻结门禁。该状态限定为蓝图表中该项的历史限定，不替代对应 ADR 的独立 Owner 评审与冻结签批。（蓝图 §TEC-006，第 805–809 行） | `INDEX_ONLY` |
| [ADR-TEC-004](adr/ADR-TEC-004.md) | `CANDIDATE` | `13-engineering-decisions/adr/` | Vector index and hybrid retrieval architecture。初始建议对应项：embedded ANN（例如 usearch）versus sqlite-vec，状态 `OPEN`。（蓝图 TEC-007） | `INDEX_ONLY` |
| [ADR-TEC-005](adr/ADR-TEC-005.md) | `CANDIDATE` | `13-engineering-decisions/adr/` | Embedding and reranker inference backend。蓝图初始建议表仅为 Embedding inference 单项提供建议：ONNX Runtime where compatible artifacts exist，状态 `CANDIDATE`。蓝图未为 reranker inference backend 提供独立初始建议，本登记不补写或推断。（蓝图 TEC-009） | `INDEX_ONLY` |
| [ADR-TEC-006](adr/ADR-TEC-006.md) | `CANDIDATE` | `13-engineering-decisions/adr/` | Local generative inference backend and GPU scheduling。初始建议对应项：llama.cpp-compatible backend，状态 `CANDIDATE`。（蓝图 TEC-010） | `INDEX_ONLY` |
| [ADR-TEC-007](adr/ADR-TEC-007.md) | `CANDIDATE` | `13-engineering-decisions/adr/` | BMCP encoding, transport, and schema compatibility。初始建议对应项：JSON initial candidate; binary alternative retained，状态 `OPEN / H-owned`；HTTP/local IPC adapter abstraction，状态 `OPEN / H-owned`。（蓝图 TEC-012、TEC-013） | `INDEX_ONLY` |
| [ADR-TEC-008](adr/ADR-TEC-008.md) | `CANDIDATE` | `13-engineering-decisions/adr/` | Observability, audit, and diagnostics stack。蓝图初始建议表仅为 Observability 单项提供建议：tracing + metrics facade; OpenTelemetry/Prometheus exporters，状态 `RECOMMENDED`。蓝图未为 audit 或 diagnostics 提供独立初始建议，本登记不补写或推断。（蓝图 TEC-014） | `INDEX_ONLY` |
| [ADR-TEC-009](adr/ADR-TEC-009.md) | `CANDIDATE` | `13-engineering-decisions/adr/` | Local deployment, process boundaries, and upgrade model。初始建议对应项：local modular monolith + optional inference worker，状态 `CANDIDATE`。此项索引蓝图 TEC-016 Deployment；它与 C-DEC-005 是不同记录，不得互相替代；两者的范围和状态分别依据各自来源。（蓝图 TEC-016） | `INDEX_ONLY` |
| [ADR-TEC-010](adr/ADR-TEC-010.md) | `CANDIDATE` | `13-engineering-decisions/adr/` | Backup, restore, encryption, and key management。蓝图初始建议表提供了相关 secrets/crypto 项：OS key store where available; vetted crypto libraries，状态 `OPEN / I-owned`。该初始建议仅覆盖蓝图明确列出的 secrets/crypto 内容；该表未提供独立的 backup/restore 初始建议，本登记不补写或推断。（蓝图 TEC-015） | `INDEX_ONLY` |

**核心 ADR 的登记边界**

1. 蓝图第 15 节关于“业主评审后创建”的要求，约束正式 `ACCEPTED` / `FROZEN` ADR 的定稿生效与冻结：正式接受和冻结 MUST 仅在完成对应 Owner 评审及必选原型验证后授予。依据仓库 Owner 开启的跟踪议题 Issue #3142 所跟踪的 ADR 补齐工作，本 PR 先行起草 `13-engineering-decisions/adr/` 下十份 `PROPOSED` / `Draft` 候选基线以支持 Owner 评审；因此本节将其登记为 `CANDIDATE`，不代表已接受、批准或冻结。本 PR 不修改已批准的 `technology-architecture-blueprint.md`。
2. 蓝图第 643–660 行提供的初始建议及状态只作为主题限定信息。`DECIDED`、`FROZEN`、`RECOMMENDED`、`CANDIDATE`、`OPEN` 及其责任归属均按蓝图原有范围保留，不因本登记而扩张。
3. `ADR-TEC-010` 对应的蓝图初始建议表没有给出独立的 backup/restore 建议；本登记只保留其明确给出的 secrets/crypto 初始建议，不推断备份或恢复方案。
4. 本节不改变 B 的 Fact/Claim 身份记录状态。`B-ADR-FACT-CLAIM-001` 仍为 `BLOCKED`；蓝图第 91 行关于 Fact/Claim ADR 保持 `ADR-BLOCKED` 的限定继续有效：在其未解决选择确定前，不得冻结依赖该选择的 schema 或 wire field。

## 7. 跨分区 ADR 索引

以下条目属于 `14-ai-development/adr/` 分区。本表仅提供跨分区导航，不修改其正文、状态或治理效力。

| 标识 | 状态 | 所属分区 | 主题 | 处置 |
|---|---|---|---|---|
| ADR-RUN-001 | `CANDIDATE` | `14-ai-development/adr/` | Agent Runtime 相关 ADR。 | `INDEX_ONLY` |
| ADR-RUN-002 | `CANDIDATE` | `14-ai-development/adr/` | Agent Runtime 相关 ADR。 | `INDEX_ONLY` |
| ADR-RUN-003 | `CANDIDATE` | `14-ai-development/adr/` | Agent Runtime 相关 ADR。 | `INDEX_ONLY` |
| ADR-RUN-004 | `CANDIDATE` | `14-ai-development/adr/` | Agent Runtime 相关 ADR。 | `INDEX_ONLY` |

### 7.1 原始状态保留

ADR-RUN-001：

`PROPOSED — decision pending Owner, I/security and independent review`。

ADR-RUN-002：

`PROPOSED — decision pending`。

ADR-RUN-003：

`PROPOSED — decision pending`。

ADR-RUN-004：

`DRAFT — no independent Owner approval recorded`。

登记表对这四条记录使用的 `CANDIDATE` 是规范化索引分类，不改变其原始批准状态。

ADR-RUN-004 保留其现有 Draft metadata 和 Candidate canonical status。

本登记表不批准任何 RUN 决策。

## 8. 阅读与解释限制

1. 本登记表中的状态是源记录状态的摘要，不是独立的批准或裁决。
2. `DECIDED` 只适用于其所在行明确写出的决定范围。
3. 同一行中的 `CANDIDATE`、`RECOMMENDED`、`OPEN` 或 `BLOCKED` 限定不得因存在局部 `DECIDED` 而被省略。
4. `NOT_CREATED` 仅按 §2 定义表示 ADR 正文尚不存在。
5. `INDEX_ONLY` 表示本登记表仅提供导航，不表示源文件已被修改、批准或重新分类。
6. 对于跨分区 ADR，应以 `14-ai-development/adr/` 中的源记录及其治理流程为准。
7. 如源记录发生变化，应通过独立变更同步更新本登记表，并保持中英文版本的行序、标识和状态限定一致。

## 9. 当前登记结论

本登记索引 B 类、Fact/Claim、C 类、核心架构 ADR（状态与审批边界见 §6）及跨分区 ADR；`ADR-RUN-001`–`004` 仍为 `CANDIDATE`，归属 `14-ai-development/adr/` 并待 Owner 裁决。

本登记表不提升候选方案或建议的权威性，不将阻塞事项视为已完成，也不对任何源记录建立新的取代关系。
