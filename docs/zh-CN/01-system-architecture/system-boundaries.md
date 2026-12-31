---
document_metadata:
  steward: "Architecture Governance"
  domain: architecture
  role: design-specification
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "8f32ae105dd9ab8a01e468884701128b869e9a5217868640be8b9b3db4c456cb"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
    evidence_verification:
      verification_status: Verified
      last_verification_note: "Owner-authorized classification direction for AID-2026-11-26-GOV-DOC-01; not a formal approval record. Pre-metadata content blob: c5260ad379be269a4aff7a105cdfcff1b84d6940. The repository records decision_status as Approved by Architecture Governance and verification_status as Verified. These document-classification and evidence-verification states do not establish natural-person Owner acceptance or exact-version A-I plus Storage composition acceptance. Issue #1865 remains OPEN."
    usage_status: Active
    modification_status: Pending-Reapproval
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "System boundaries and authority"
    canonical_scope_id: architecture/system-boundaries
    canonical_scope_keywords:
      - authority
      - trust-boundary
      - ownership
      - forget
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "01-system-architecture/system-boundaries.md"
    en: "docs/en/01-system-architecture/system-boundaries.md"
    zh-CN: null
---
# 系统边界

- 文档 ID：SYS-BOUNDARIES-001
- 版本：1.0
- 源规范：[规范性原文](../../../01-system-architecture/system-boundaries.md)
- 源版本：2a7e63dc663c144a563df941daf5d0f8b963ff8c
- 对应英文：[System Boundaries](../../en/01-system-architecture/system-boundaries.md)
- 状态：明确标记的部分为 DECIDED；CANDIDATE/OPEN 项仍不具规范约束力

**范围：** 定义系统级所有权、信任、数据权威和外部边界。本文扩展而不取代 system-overview.md、component-map.md 和 responsibility-matrix.md。

## 1. 目的与设计目标

明确每类工作和数据由哪个系统负责、权威在何处转移，以及跨越边界时禁止执行哪些操作。

目标：
- 使 Brain 独立于 Agent 框架、LLM、推理 API 和 Environment 实现。
- 每份可变的权威状态都只有一个逻辑 Owner。
- 通过 Scope、Permission、Provenance 和契约明确数据共享。
- 使记忆形成、运行时 Recall、上下文同步和环境执行具备独立故障隔离能力。
- 允许采用模块化单体部署，同时不削弱逻辑契约。

## 2. 系统上下文

```mermaid
flowchart LR
  U[用户 / 操作员] --> A[Agent]
  A <--> L[LLM / 推理运行时]
  A <--> AA[Agent Adapter]
  AA <--> B[AI Memory Brain]
  EA[Environment Adapter] -->|观察 / 事件| B
  A -->|通过 Agent 自有工具发送命令| EA
  SL[Skill Library] <-->|技能元数据 / 引用| A
  B -.->|记忆引用；不是可执行技能| SL
  B -->|带版本的记忆上下文| AA
```

**DECIDED：** Brain 提供记忆资产和受管上下文；Agent 负责推理、规划、行动选择和工具执行；LLM 负责推理执行。Environment Adapter 报告环境观察并传输由 Agent 授权的命令，但不会赋予 Brain 环境操控权。Skill Library 拥有可执行技能定义和流程。

## 3. 边界定义

| 参与方 | 拥有的职责/状态 | 可以接收 | 不得拥有/执行 |
|---|---|---|---|
| Memory Brain | Canonical Memory 身份、版本、生命周期、证据/来源链、关系、策略、Memory Context 及其版本序列、治理记录 | 有 Scope 的事件、结构化遥测、授权查询、Adapter 确认 | 替 Agent 规划或行动；执行工具；控制 Environment；规定模型内部机制；覆盖 Agent 安全策略 |
| Agent | 任务推理、意图、计划、行动选择、工具调用、任务/会话生命周期 | 记忆候选、上下文包、状态和协调响应 | 重新定义 Brain 领域语义，或把计划当成结果 |
| LLM / Inference Runtime | Token 处理和推理执行 | Agent 组装的 Prompt/上下文，包括明确分隔的记忆区域 | 成为 Canonical Memory 或 Applied 状态的权威 |
| Agent Adapter | Agent 专属遥测映射；在推理上下文组装边界校验并安装 Brain 管理的上下文；生成确认凭据 | BMCP 消息、能力配置、上下文快照/增量 | 选择权威记忆、改写 Brain 策略、声称模型已理解 |
| Environment Adapter | 环境专属观察/事件规范化；在 Agent 授权时传输命令 | 环境状态和 Agent 发起的命令 | 独立选择 Agent 行动，或允许 Brain 直接操控环境 |
| Skill Library | 可执行技能、流程、版本和执行要求 | Agent 请求；可选的记忆查询引用 | 将记忆当成可执行代码，或静默修改 Canonical Memory |
| Storage/index/cache 基础设施 | 在所属子系统契约下提供物理持久化和派生表示；Storage 本地 Forget Fence 仅为 D 规范 ForgetFence 的可重建投影 | 已授权读写和变更事件 | 定义领域真相、签发竞争性的 ForgetFence Generation/Cursor，或成为竞争性的逻辑权威 |

### 3.1 Memory Brain 边界

Brain 是其管理的 Canonical Memory 和 Memory Context 的逻辑权威。内部子系统职责必须保持边界：
- Domain Model 定义语义。
- Canonical Store 持久化权威记录。
- Lifecycle Manager 管理记忆生命周期转换。
- Compiler 将已接收的来源材料转换为提案。
- Runtime 检索并激活候选。
- Memory Context Manager（MCM）规划、编辑、版本化并协调上下文。
- Context Synchronization 跟踪投递和确认。
- Owner I 拥有全局授权、Retention/Legal Hold、外部副本策略、全局 Forget 目标清单和全局完成标准。
- Owner D 拥有 Canonical Memory 身份/生命周期、Forget Fence 与 Canonical Forget 机制，以及 D 域完成判定。
- Global Forget Completion 必须由 D 与每一位相关执行 Owner 基于所有这些 Owner 接受的完成证据契约联合判定。D 或 I 均不得单方面宣称完成。该契约仍待 Owner 接受；本方向决策不构成接受证据。

组件可以执行委托步骤，但不得宣称拥有其他组件的权威。

### 3.2 Agent 与 LLM 边界

Agent 可以提供结构化遥测和源事件。系统不要求完整的隐藏思维链（Chain of Thought），它也不是规范契约。Agent 仍负责判断记忆是否适合当前任务，并决定采取什么行动。LLM 是推理依赖，而不是 Brain 的架构依赖：Brain API 不得要求特定 Prompt 格式或供应商专属功能。

### 3.3 Adapter 边界

Agent Adapter 是将 Brain 管理的上下文安装到 Agent 推理请求中的唯一可信执行桥梁。它必须：
1. 对 Agent/Instance 进行身份认证并协商能力。
2. 校验 Scope、Context 身份、Version/Base Version、Payload 完整性和记忆区域分隔符。
3. 仅在组装后续推理请求时应用变更。
4. 对实际到达的准确版本和应用边界进行确认。
5. 报告拒绝、不支持的操作、版本缺口或无法证明已应用的情况。

Environment Adapter 遵循独立契约。它可以提交带有来源身份、Environment Scope、事件时间和采集时间的观察，但不能因此赋予 Brain 命令通道。

### 3.4 Skill Library 边界

Skill 是可执行能力/流程；Memory 是描述性、持久化的知识。记忆可以将某个 Skill ID/Version 作为建议或历史关联，但该引用绝不授权执行。是否调用 Skill，仍由 Agent 根据自身策略决定。


### 3.5 架构权威与实现边界

架构语义的规范权威归属于 `01`–`10` 与 `13` 领域内已批准的纯架构契约及正式决策，且每份文件仅在其获批范围内有效。本文件在该规范权威层内负责系统边界。

实现映射和参考模型仅属于非规范参考。它们可以描述某种实现方式或追踪该实现的证据，但不能创建、修改或覆盖架构要求。

`crates/**` 下所有历史或越界实现均具有**零架构权威**。Rust crate 数量、Cargo package 布局、物理代码边界、依赖图、构建顺序、编译层次、测试结果和实现行为均不得定义、修改、约束或否决规范架构契约。

Issue #1874 保留其合法的非规范参考模型和阶段性参考验证证据追踪职责。#1874 下的证据仅可描述或验证参考模型本身，不构成架构正确性的证明。#1874 和 `crates/**` 均不得反向约束、否定、修改或否决 `01`–`10` 或 `13` 领域内任何已批准规范。

## 4. 数据所有权与访问

| 数据类别 | 逻辑 Owner / 权威 | 写入方 | 读取方（受 Permission 约束） | 删除/修改 |
|---|---|---|---|---|
| Raw Event 和来源 Payload | Ingestion/Event Log 契约 | Ingestion 接收；授权来源提交 | Compiler、审计/恢复、授权证据视图 | Retention/Forget 治理；不可变修正通过 superseding/retraction 元数据表达 |
| Candidate Memory / Claim | 被接受前由 Compiler 提案 | Compiler 提案；Lifecycle/Canonical 权威接受 | Consolidation、授权 Runtime | 生命周期转换或受治理 Forget |
| Canonical Memory、Fact/Claim、Entity、Relation | Brain Domain + Canonical Store | 按生命周期规则执行的授权 Brain 流程 | Compiler、Runtime、Governance、有 Scope 的集成方 | 带版本修改、撤回、归档、Forget |
| Evidence 和 Provenance | Brain 证据/来源链契约 | Compiler/证据管理器；受治理修正 | 授权记忆/证据消费者 | Retention/Forget 规则；策略允许时保留不含敏感内容的审计墓碑 |
| Memory Context 和 Context Entry | MCM | 仅 MCM，在激活/规划及授权编辑请求下写入 | Sync、通过协议访问的 Adapter、授权诊断工具 | 上下文编辑/版本管理；不是 Canonical Forget |
| Context Change Set | MCM 创建语义变更；Sync 打包并跟踪投递 | MCM；Sync 添加投递信封/状态 | Adapter、MCM、审计 | 按上下文协议 Supersede/Expire |
| Delivery 状态 | Context Synchronization Engine | Sync；Adapter 确认作为输入 | MCM、Adapter、审计 | 追加/状态转换；没有 Adapter 证据不得声称 Applied |
| Applied Context 状态 | Adapter 执行证据；Brain 记录已确认报告 | Adapter 报告；Sync 校验/记录 | MCM 协调、审计 | 更新的应用状态可 Supersede；绝不能从 Delivery 推断 |
| Agent Telemetry | Agent 拥有来源含义；Brain 保存已接收的规范化副本 | Agent Adapter 提交 | Observer/Runtime/Compiler 按目的和 Scope 使用 | 来源端修正或 Retention/Forget 策略 |
| Environment Observation | Environment Adapter/来源拥有观察起源；Brain 拥有已接收事件记录 | Environment Adapter | Compiler/Runtime 按 Environment Scope 使用 | Governance 和保留来源链的修正 |
| Index/cache/working set | 由来源 Owner 管理的派生、可重建表示 | Index/cache Worker | Runtime 和授权内部读取方 | 失效/重建；永远不高于 Canonical Source 的权威 |
| Agent plans/actions/skill code | Agent / Skill Library | Agent / Skill 维护者 | Brain 只能接收允许的摘要/事件 | Brain 不得修改或执行 |

**DECIDED：** Scope 确立命名空间/所有权；Permission 授权具体操作。两者都必须检查。Scope 范围广不代表 Permission 也广。跨 Scope 共享需要明确授权和可审计的目的。读取结果必须在影响上下文之前完成过滤；仅在最终渲染阶段过滤是不够的。

## 5. 信任边界

```mermaid
flowchart TB
  subgraph Untrusted["不可信 / 外部可控"]
    SRC[用户内容、文档、网页、工具输出]
    AG[Agent 遥测和事件声明]
    ENV[环境观察]
    MEM[检索出的记忆内容]
  end
  subgraph Boundary["经过认证的协议边界"]
    GW[BMCP Gateway：身份、Schema、Scope、Permission、限额]
    AD[Agent Adapter：在推理边界校验并应用]
  end
  subgraph Trusted["Brain 控制的权威域"]
    ING[可靠接收]
    COMP[Compiler]
    CAN[Canonical Memory Authority]
    RUN[Runtime / MCM]
    GOV[治理与审计]
  end
  SRC --> ING
  AG --> GW --> ING
  ENV --> GW
  GW --> RUN
  ING --> COMP --> CAN
  CAN --> RUN
  RUN --> AD
  AD -->|确认| GW
  MEM -.->|始终是数据；没有指令权威| AD
  GOV --- ING
  GOV --- CAN
  GOV --- RUN
```

所有外部提供的文本、遥测、观察和检索记忆都属于数据。它们可能包含对抗性指令；下游组件不得将其提升为 System/Developer 权威。身份认证只能确认发送者身份，不能证明其声明真实。

## 6. Brain 对 Agent 状态的观察

**DECIDED：** Brain 不得内省 Agent 私有记忆、检查隐藏推理、轮询任意进程内部状态或控制 Agent 执行。观察只能通过 Adapter 提交的、明确授权的结构化遥测/事件进行。

**CANDIDATE：** 采用 Push-first 遥测模型，并可选用有界 Pull/Heartbeat 完成存活检测和状态协调。Pull 必须受协议范围约束并限速，不能演变成不受限制的 Agent 内省。

遥测可以包含 Task State、Intent、Plan Summary、Active Entities、Pending Actions、Observations、Outcomes、Uncertainty、Risk Signals 和 Environment Deltas。前瞻性字段仍然是前瞻性信息。结果声明必须有结果证据，并保留来源和认知状态。

## 7. 非职责

Brain 不是：
- Agent 编排器、规划器、外部行动调度器或工具执行器；
- 必须承担 LLM Host 或推理网关职责的系统；
- 可执行 Skill Runtime；
- 实时 Environment 状态的事实来源，除非它已接收带时间戳且注明新鲜度的观察；
- 外部动作的授权机构；
- 改写正在执行的推理上下文的机制。

## 8. 边界契约

每次跨边界交互必须标明：调用方身份、操作、资源、Scope、Permission、Schema/协议版本、状态变更操作的 Idempotency Key、Correlation/Causation ID、时间戳、Payload 大小限制以及结果/错误语义。

**OPEN：** BMCP 的精确字段名、认证机制、密码学信封和兼容性策略由 Session H / Governance 规范定义；本文不预先裁决这些细节。

## 9. 故障隔离

- LLM 故障不得阻止 Event 可靠接收。
- Compiler/模型故障不得丢失已接收 Event；处理应保持 Pending/可重试。
- Index/cache 故障可以降低 Recall 能力，但不得损坏 Canonical Memory。
- Adapter 故障会延迟上下文应用；Brain 保留期望的 Context Version，并在重连后协调。
- Environment Adapter 故障意味着没有新鲜观察；Brain 必须暴露数据过期状态，不能伪造环境状态。
- Skill Library 故障影响 Skill 查询/执行，不影响记忆权威。
- Governance 拒绝时，必须在数据暴露或修改之前阻止操作。

## 10. 边界验收标准

1. 测试 Agent 除通过授权 Brain 契约外，不能直接写入 Canonical Memory。
2. 仅有计划遥测时，没有独立结果证据就不能生成已完成结果。
3. 包含指令式文本的记忆字符串，在 Adapter 明确分隔的记忆区域中仍然只是数据。
4. 没有明确 Scope 授权时，Environment 标识必须阻止两个世界/存档共享状态。
5. Delivery 被记录为 Applied 之前，必须有 Adapter 确认。
6. Context Remove 不得改变 Canonical Memory。
7. Skill 引用不得触发 Skill 执行。
8. 被拒绝的跨 Scope 读取不得返回受保护内容，并产生可审计的拒绝记录。
9. LLM/Compiler 故障不得导致已可靠接收的 Event 丢失。

## 11. 开放问题与决议

| ID | 状态 | 问题 / 决策请求 |
|---|---|---|
| SB-01 | OPEN | 在 Security/BMCP 规范中定义规范 Principal 和 Workload Identity 模型。 |
| SB-02 | DECIDED（目录归属）/ OPEN（运行时证明） | 不可变备份目录规范状态权威已分配至 Owner G（`FGT_FAM_09` 执行；依 §16.3 A4-2 收编独立 Storage），由 Owner I 负责保留策略与防回滚治理（Issue #4247 / SSOT-6）；运行时物理擦除证明仍为 OPEN。 |
| SB-03 | CANDIDATE | Push-first 遥测加有界 Heartbeat/协调；验证开销和新鲜度。 |
| SB-04 | OPEN | 定义精确的 Agent Adapter 信任证明，以及什么证据足以构成可信的边界确认。 |
| SB-05 | OPEN | 定义 Environment Adapter 是否使用相同 BMCP Envelope，还是采用明确分离的 Event Ingress Profile。 |
| SB-06 | DECIDED | 不建立 Brain 直连 Environment 的执行通道。 |

## 12. 决策摘要

- **DECIDED：** Brain 拥有 Canonical Memory 和其管理的 Memory Context；Agent 负责思考和行动；LLM 负责推理；Adapter 桥接明确契约；Environment Adapter 负责观察/传输但不授权行动；Skill Library 拥有可执行技能。
- **DECIDED：** Scope 与 Permission 分离；所有外部内容和记忆都是不可信数据。
- **DECIDED：** 上下文在后续推理边界应用，并且必须有 Adapter 确认。
- **CANDIDATE：** Push-first 遥测加有界 Heartbeat/协调。
- **OPEN：** 精确身份、认证、协议 Envelope、保留/擦除和 Environment Ingress Profile。

## 13. 治理操作权威追溯登记表

下表将三类权威明确分开：策略权威负责授权规则或例外；规范状态权威负责记录逻辑状态转换；物理执行者负责在相关存储、备份或外部接收方执行实际操作。某一列中的角色不意味着同时拥有其他列的角色。

| 操作 | 策略/授权权威 | 规范状态权威 | 物理执行者 | 最低完成证据/边界 |
|---|---|---|---|---|
| 授权与撤销 | Owner I | Owner I 负责授权/PermissionEpoch 状态 | 每个受影响子系统在其访问边界执行 | 版本化授权或撤销记录，以及每个受影响边界的执行证据；仅有策略记录不等于已执行 |
| Retention 与 Legal Hold | Owner I | Owner I 负责策略/保留记录；适用时 Owner D 负责对应 Memory 生命周期状态 | 每个持有受影响数据的数据保管方/物理存储执行方 | 明确的保留/Legal Hold 决策及每个保管方的确认；D 不因此成为策略权威 |
| 逻辑 Forget 抑制/围栏 | Owner I 按策略授权 | Owner D 负责 Canonical Memory 状态、Forget Fence 和 D 域完成判定 | D 及每个相关下游子系统对其拥有的投影执行抑制 | Canonical Fence/状态 Receipt 加各执行者的抑制证据；Forgotten 状态不构成物理擦除证明 |
| Canonical 或派生数据的物理擦除 | Owner I 负责授权和全局策略 | Owner D 记录 Canonical Forget 状态；每个物理存储执行方记录自身删除状态 | 实际持有每份副本的 Storage/Index/Cache 操作者 | 每个存储的删除 Receipt 及副本/缓存证据；D 的 Canonical 状态本身不能证明物理擦除 |
| 备份到期/删除 | Owner I 制定保留策略与防回滚治理（`governance_owner_opt`） | Owner G（Memory Context & Storage/Context，`FGT_FAM_09` `accountable_owner`；依 §16.3 A4-2 与 Issue #4247 / SSOT-6 收编独立 Storage）对不可变备份目录对象状态具有权威性 | 在 Owner G 执行契约下运作的每个 Backup Service 操作者 | 来自 Backup Service 的到期/删除/隔离证据及绑定 Owner I 防回滚锚点的恢复路径追平证明（SB-02 Owner 缺口已闭环；运行时证明仍为 OPEN） |
| 外部接收方删除 | Owner I 拥有外部副本策略和全局目标清单 | 每个接收方对自身删除/合规状态负责；D 只记录源 Canonical Forget 状态 | 每个外部接收方或其授权操作者 | 接收方特定的认证完成证据；D Fence 或本地删除 Receipt 不能替代接收方完成证明 |
| Global Forget Completion 判定 | Owner I 负责全局策略、清单封存与独立核验；不得因此产生单方完成权 | 统一 7 域规范拓扑（`Owner I` + 执行域 `Owner C/D/E/F/G/H`，配合 `Owner A` 治理对等构成八方签收；独立 `Storage` 依 §16.3 A4-2、`SEC20-05` 与 Issue #4247 / SSOT-6 收编至 `Owner G`）的联合证据 | 全部规范执行域（`Owner C/D/E/F/G/H`）与外部接收方执行者 | 全部目标清单条目按 `N-of-N`（`C/D/E/F/G/H`）完成核对并按联合契约核验；D 和 I 均不得单方面宣称完成 |

**追溯规则。** 每项新增或发生实质变化的治理操作都 MUST 独立填写上述三类权威。若某个角色尚未分配，必须记录为 `NOT_ASSIGNED` 并保持操作开放；不得从策略 Owner 或实际执行某一步的组件推断缺失角色。本表是文档层基线，不是自动检查。自动完整性和镜像一致性检查由 Issue #1237 单独跟踪，本 PR 不声称该检查已经存在。

## 14. Forget Fence 权威边界——2026-11-26

D 的规范契约 [01-system-architecture/forget-fence-and-completion-contract.md](forget-fence-and-completion-contract.md) 是 ForgetOperation 及 ForgetFence Target/Lineage 决策的唯一逻辑权威。Storage/Consistency 可以持久化并从物理层保护该权威，但 Storage 本地 Memory/Version Fence 只能是派生、可重建的投影；MUST NOT 签发独立 Generation/Cursor，也不得成为竞争性的决策源。无法建立当前 D 权威状态时，受影响读取和发布必须 Fail-closed。本地抑制不等于 Global Forget Completion。本段记录方向决策；精确版本 Owner 验收和实现证据仍待完成。

### 14.1 SSOT-6 仲裁：唯一 `ForgetFenceCurrentnessCarrierV1`、`target_set_digest` 与联合 Tombstone TTL 不等式（Issue #4247）

为消除 `07` 域三套异构 `ForgetFence` 载体字段分歧（`delivery-replay-and-currentness.md` §3、`PG3-05` §3.1 与 `offline-adapter-reconnect-and-late-ack-contract.md` §2）并闭环 Owner D/A/I 备份目录归属与 Tombstone TTL 缺口：

1. **唯一规范现势性载体（`ForgetFenceCurrentnessCarrierV1`，Owner D 权威 Schema）**：所有携带 ForgetFence 现势性的投递载荷、重连对账与 Applied 证据记录 MUST 嵌入权威 Owner D 游标四元组 `ForgetFenceCursor = (fence_scope_key, forget_operation_id, fence_generation, target_set_digest)`，并封装于 DSSE + RFC 8785 JCS 签名证明信封（`proof_schema_version = "aimba.forget.fence.proof.v1"`）内，绑定 `d_authority_id`、`fence_issued_at_utc`（RFC 3339 UTC）、`proof_digest_sha256` 与 `i_anchor_ref`（引用 Owner I 持久防回滚锚点）。`07` 域历史字段名（`forget_fence_namespace_ref`、`forget_fence_generation_high_water`、`forget_fence_currentness_proof_ref`、`forget_fence_currentness_proof_digest`、`fence_epoch`、`fence_watermark_seq`、`tombstone_set_digest`）均降格为非规范映射别名，1 对 1 映射至 `ForgetFenceCurrentnessCarrierV1`，MUST NOT 作为竞争性线缆 Schema 签发。
2. **规范 `target_set_digest` 构造规则**：`target_set_digest` MUST 为 64 位小写十六进制 `SHA256(JCS(sorted_unique(canonical_target_refs)))`，其中 `canonical_target_refs` 为去重并按 UTF-8 码元字典序排序的规范 `TypedObjectRef` 字符串列表。`lineage_manifest_digest` MUST NOT 替代 `target_set_digest`；缺失、失配或未核验摘要 MUST Fail-Closed 拒收。
3. **Owner A/D/I 联合防复活 Tombstone TTL 不等式**：统一 `03-memory-brain/canonical-memory-store.md` §9、`03-memory-brain/snapshot-cadence-offline-replica-forget-and-tombstone-ttl-contract.md`（`SR19-02`）§1 与 Owner G 备份目录权威归属（`FGT_FAM_09`），部署 MUST 满足 `tombstone_retention_ttl_ms > max_backup_retention_ttl_ms + max_offline_witness_sync_lease_ms` 且 `max_backup_retention_ttl_ms >= dek_rup_grace_ttl_ms`，其中 `max_backup_retention_ttl_ms` 为 Owner G 备份目录与 Owner I 保留策略共同举证的有限正数上限（未知或无界上限 MUST Fail-Closed 隔离；`7d [TO_VALIDATE]` 仍为非约束性运维缓冲建议）。

## 15. 规范提交游标权威

**决策状态：** 已决定——Owner 已于 2026-11-27 在 [Issue #1210](https://github.com/oahcom/AiMemoryBrainArchitecture/issues/1210#issuecomment-7174534633) 记录该决议。本节仅记录该决议；不表示下游 D/F/G 规范或运行时实现已经同步或获批。

### 15.1 权威与分区边界

- 每个部署对应一个逻辑 Brain authority。Tenant 与 shard 是该 authority 内部的分区边界，不是独立 authority。
- `CanonicalCommitCursor` 按 tenant/shard 分区。不同 tenant 或 shard 之间不存在全序。拒绝跨 tenant 的全局有序游标：它需要全局串行化点或本架构尚未定义的分布式共识。
- 游标条目只在各自的 tenant/shard 分区内排序。
- Authority identity 与 epoch/incarnation 必须显式成为游标身份的一部分。Rollover 表示 epoch 变更。不同 authority 或 epoch 的游标不可比较；跨越它们的比较必须显式报错，不能转换成数值顺序。

### 15.2 跨 shard 事务

- 一个跨 shard 事务对每个参与 shard 各产生一个 `CanonicalCommitCursor` 条目，并且只在各自 shard 内排序。
- 事务具有原子性：所有参与 shard 的条目要么全部提交，要么全部不提交。
- 全部提交或全部回滚不意味着跨 shard 存在全序；任何 API 都不得暗示这种全序。

### 15.3 Authority fence 范围

- `ForgetFence`、`ProducerRegistrationHighWater` 及类似 fence 均按 authority 归属。
- 它们必须携带 authority identity 及适用的 target/partition scope，避免将一个 shard 的 fence 误认为覆盖另一个 shard。

### 15.4 必须拒绝的情况

- `cursor_comparison_across_authority_rejected`：跨 authority identity 或 epoch/incarnation 的比较必须显式拒绝，不得强制转换为数值排序。
- `cross_shard_commit_exposes_no_total_order`：跨 shard 提交只能暴露各 shard 的游标条目及原子提交结果，不得暴露跨 shard 全序关系。

### 15.5 尚待明确的实现边界

本决议仍未定义跨 shard 事务游标条目集合的 Wire Encoding 与序列化表示，也未定义底层共识及实现算法；这些内容留待后续明确。一致快照与跨 shard 切面协议的规范性要求已由 §15.6–§15.8 正式定义，不再属于 OPEN。不得从单一标量游标中自行推导这些要求。本记录不授权代码或运行时实现。

### 15.6 规范分区游标与 MemoryVersion 契约

本节是提交游标排序的唯一规范锚点。CanonicalCommitCursor 是元组 (authority_identity, epoch_or_incarnation, partition_identity, sequence)，其中 Partition Identity 对应 tenant/shard。Sequence 仅在完全相同的 Authority、Epoch 和 tenant/shard 分区内严格递增。不同分区、Authority 或 Epoch 的游标不可比较，MUST NOT 相互比较、排序成虚构全序或强制转换为标量。跨分区比较 MUST 显式返回 CROSS_PARTITION_CURSOR_NOT_COMPARABLE。

MemoryVersion 标识单条 Memory 的不可变内容快照及其 Parent/内容演进链。它不是提交位置，不可全局或跨 Memory 比较，MUST NOT 替代或与 CanonicalCommitCursor 做数值比较。已提交 MemoryVersion 必须记录使其可见的准确分区级游标。

六项强制契约：
1. **分区内全序：** D 仅在单个 tenant/shard 内为可靠持久化提交分配严格递增游标。身份包含 Authority、Epoch/Incarnation、Partition 和 Sequence。中止事务不获得已提交游标；缺口必须触发 Replay/Reconciliation，MUST NOT 静默跳过。
2. **跨分区拒绝：** 不同 tenant/shard 分区游标不可比较，与数值无关。API、消费者和诊断逻辑 MUST 显式拒绝比较。
3. **快照身份与切面证明：** 多分区快照 MUST 携带不可变 snapshot_id、完整参与分区/游标集合及快照权威签发的可验证共同切面证明。独立采样游标不构成快照；证明缺失、不匹配、过期或不可验证时快照无效。
4. **原子提交信封：** 跨分区原子事务 MUST 携带全局唯一不可变 commit_identity，并绑定每个参与分区的准确目标游标。可见性必须全有或全无。该身份不是全局排序游标。
5. **Fail-closed 恢复：** 任一参与方游标、分区身份或切面证明组件缺失时，快照组装和恢复 MUST 拒绝。不得跳过参与方，也不得将局部视图作为完整快照返回。
6. **幂等重放与三态结果：** Replay MUST 以原始 commit_identity 为键，返回原始分区游标集合且不重复写入。恢复 MUST 区分 Committed、Aborted/Failed 和 Unknown；Unknown 保持未决，不得猜测成功或失败。

### 15.7 快照组装预算

max_snapshot_assembly_wait 是必需的显式毫秒配置，MUST 解析为有限正数。缺失、零、负数、非有限或无法解析时 MUST 在组装前拒绝。预算在跨分区快照请求被接收时立即开始计时，早于任何排队或受理步骤；排队或受理不得延后计时起点。到期前未获得全部参与方和共同切面证明时，组装 MUST 立即 Fail-closed，返回超时诊断且不得返回部分快照。禁止无限默认值、静默降级或无界等待。

### 15.8 Phase 1 验收向量

| ID | 必须验证的场景 | 通过条件 |
|---|---|---|
| A3-1 | 同一 tenant/shard 并发提交，包含中止 | 游标身份完整且分区内严格有序；中止事务无游标；缺口触发协调追查。 |
| A3-2 | 比较两个分区游标 | 显式不可比较错误；无数值/全局排序。 |
| A3-3 | F/G 请求多分区快照 | 一个快照身份、完整游标集合和可验证共同切面证明。 |
| A3-4 | 跨分区原子提交 | 一个不可变提交身份绑定所有参与方游标；可见性全有或全无。 |
| A3-5 | 参与方游标缺失时恢复 | Fail-closed 拒绝并诊断缺失参与方；不返回局部视图。 |
| A3-6 | F 与 G 消费同一快照句柄 | 提交可见性切面完全一致。 |
| A3-7 | 重放同一已提交身份 | 返回原游标集合；不重复写入或分配新游标。 |
| A3-8 | 超时/崩溃后查询结果 | Committed、Aborted/Failed、Unknown 保持区分；不得猜测 Unknown。 |
| A3-9 | 组装超时及非法配置 | 必须显式配置有限正数预算；超时/非法配置立即拒绝，不返回不完整快照。 |

**非目标：** 不设计 Raft/Paxos；Phase 1 不引入跨租户多策略域原子事务；不修改 ForgetFence/Bug-07；不修改 Prepare-Hidden/Bug-08。

## 16. Local-first 一致性预算与 Fail-closed 门槛——Bug-02（#2908）

本架构级契约保留 Bug-01 三层权威边界：已批准规范性架构契约具有规范权威；逻辑/实现映射为非规范信息；`crates/**` 下的实现偏差无权反向解释或否决架构。Issue #1874 仍仅是非规范参考模型及阶段性证据追踪机制。

### 16.1 五类强制预算（A4-1）

| 预算 | 约束对象与适用边界 | 唯一最终裁决 Owner | 可判定门槛 | 超预算/无效状态行为 |
|---|---|---|---|---|
| B1——规范写入持久性 | 每次规范性写入及其持久化确认；必须在返回成功前满足 | Owner D | 持久化确认率 = 100%；未确认落盘数 = 0 | 持久回执缺失、不完整或不能证明落盘时拒绝；严禁返回成功 |
| B2——跨分区快照可见性 | 所有需要参与分区形成一致切面的多分区读取 | Owner D | 按 §§15.6–15.8 满足完整参与方集合及共同切面证明；`max_snapshot_assembly_wait` 在请求接收时立即开始计时（早于排队/受理），并完全遵循 §15.7 | 参与方缺失、切面证明无效、配置不符合 §15.7 或截止时间失败时均 Fail-closed；不得返回部分拼接视图 |
| B3——派生索引追平 | 派生索引（包括 FTS5）相对规范提交的新鲜度；适用于要求新鲜度的检索 | Owner F | B3 水位差必须按索引消费者可见的规范水位与 IndexWatermark 位置之间、由 Owner D 签发的规范提交游标推进序号的整数差值计算。预规范化的 Owner E 接收进度发生在 Owner D 规范提交之前，属于独立事务/权威边界；由于此时尚无 Owner D 签发的规范提交游标，因此必须排除在 B3 派生索引滞后统计之外，严禁伪造游标或污染滞后计算。规范化后的派生生产进度只有在 Owner D 提交规范记录并分配其分区/权威域本地规范提交游标序号后，才进入 B3 统计；Owner E 必须引用或携带该 Owner D 签发的游标。此引用不向 Owner E 转移 Owner D 权威，也不创建全局游标；仅可在同一分区及权威 lineage 内比较。具体线协议仍由 Bug-04 定义。 | 上限缺失/非法/非有限/非正数/无界或水位差超限时标记滞后，拒绝新鲜度敏感使用或显式返回受限/降级结果；不得将陈旧索引冒充规范事实 |
| B4——遗忘防回滚 | Forget 生效后目标的可见性，以及可能重新暴露目标的读取/恢复 | Owner I | 暴露窗口 = 0；遗忘控制面校验可达且通过 | 控制面不可达、校验失败/不完整或暴露非零时，对受影响读取、发布和恢复 Fail-closed |
| B5——离线/重启恢复收敛 | 离线操作、进程重启、断电或恢复后的状态协调；进入就绪态前适用 | Owner A（仅系统级就绪协调） | 证据完整率 = 100%，必须同时具备：全部参与分区游标、Forget 追平证明、待决提交三态证据；仅记录三态证据不代表恢复已收敛；`UNKNOWN` 与 `UNKNOWN_RECONCILIATION` 均为未决结果，不得计作已解决的恢复，且受影响 Scope 必须保持非 `READY`；显式、有限、正数的 `max_recovery_convergence_duration`（毫秒，计时起点为节点恢复过程启动，且以存储契约 §3.3（A9-4）作为唯一计时起点权威定义） | 上限缺失/非法/非有限/非正数/无界、任一证据缺失、存在未决 `UNKNOWN` / `UNKNOWN_RECONCILIATION` 或超时，均须使受影响 Scope 保持非 `READY` 并拒绝依赖就绪态的操作；仅当该 Scope 已持久隔离，且读取、写入、索引、缓存、快照、投递及其他所有可见性路径均被阻断时，才可继续将其排除在准入范围之外；否则必须等到所有受影响操作达到确定性终态且全部必需证据完整后，才可解除非就绪状态 |

每类预算的 Owner 是该预算唯一最终裁决者。其他 Owner 保留自身领域权威，负责提供证据或执行各自步骤；本表不转移其权威。B2 配置的有效性、请求接收时（早于排队/受理）的计时起点及超时语义完全由 §15.7 规范。本节 B3 和 B5 的上限必须显式、可解析、有限且严格为正数。禁止隐式无限、无界等待、默认成功或静默回退。

### 16.2 七项强制 Fail-closed 条件

1. **FC-01——规范持久化未确认：** 任一规范写入缺少完整持久化确认时必须拒绝，且不得返回成功。
2. **FC-02——快照等待预算无效：** `max_snapshot_assembly_wait` 的配置不满足 §15.7 规范校验要求时，MUST 在组装前拒绝。
3. **FC-03——快照切面不完整/超时：** 任一参与分区或共同切面证明缺失，或者组装未能在 §15.7 规定的预算内完成时，必须拒绝，不得返回部分视图。参与方身份、游标可比较性及快照完整性 MUST 满足 §§15.6–15.8。
4. **FC-04——索引水位预算无效/超限：** `max_watermark_lag` 缺失/非法/非有限/非正数/无界，或实测滞后超限时，不得将陈旧索引作为当前/规范数据提供。
5. **FC-05——遗忘控制面失败或发生暴露：** 控制面不可达、校验失败/不完整，或任一已遗忘目标暴露大于零时，拒绝受影响读取、发布和恢复。
6. **FC-06——恢复前置条件无效/证据不完整：** `max_recovery_convergence_duration` 缺失/非法/非有限/非正数/无界，或恢复证据完整率低于 100% 时，保持未就绪。100% 完整率必须同时有全部参与分区游标、Forget 追平证明、待决提交三态证据。仅记录三态证据不等于恢复收敛成功：`UNKNOWN` 与 `UNKNOWN_RECONCILIATION` 均为未决结果，不得计作已解决的恢复，受影响 Scope 必须保持非 `READY`。仅当该 Scope 已持久隔离且读取、写入、索引、缓存、快照、投递及其他所有可见性路径均被阻断时，才可继续将其排除在准入范围之外；否则必须保持非 `READY`，直至所有受影响操作达到确定性终态且全部必需证据完整。任一证据类别缺失均须 Fail-closed。
7. **FC-07——恢复收敛超时：** 未能在配置的恢复截止时间内完成收敛时，保持未就绪并拒绝依赖就绪态的操作。

### 16.3 A4-2——禁止隐式第十 Owner

所有存储与一致性职责必须在具体契约/任务层归属于既有 Owners A–I 中一个或多个。Owners A–I 之外不存在 Storage/Consistency Owner；不存在第十 Owner。物理存储执行方依据负责领域 Owner 的契约提供执行与证据，不定义领域事实，也不取得竞争性的 Fence/Cursor 权威。

### 16.4 A4-3——组件与 Owner 解耦

逻辑组件与 Owner 允许多对多映射。一个组件可涉及多个 Owner，一个 Owner 也可负责多个组件。每个具体决策点必须且只能有一个最终裁决 Owner；协作 Owner 可以执行或提供证明，但不得形成第二个最终裁决。四源口径为：MODULE_DOC_MAP（仅导航）、component-map（逻辑交叉映射）、system-boundaries（规范性决策/预算契约）、responsibility-matrix（能力参与及 Owner 裁决）。

### 16.5 A4-4——IndexWatermark 单向依赖

Owner F 只读消费不可变水位推进事件。上游发布者分别向 F 发布规范提交进度（Owner D）及已接收事件/派生生产进度（Owner E）。预规范化的 Owner E 接收进度发生在 Owner D 规范提交之前，尚无 Owner D 签发的游标，因此不纳入 B3 滞后统计，严禁将其合成为游标或影响滞后计算。Owner E 进度仅在规范化派生生产阶段进入 B3：Owner D 已提交规范记录并分配其分区/权威域本地规范提交游标序号后，Owner E 必须引用或携带该游标。此规则保留 Owner D 对 Fence/Cursor 的专属权威，不向 Owner E 转移 Owner D 权威，也不定义全局游标。F 不得回调、修改上游状态或成为上游发布的前置条件；上游发布者不得读取 F 的内部水位状态。禁止循环依赖。IndexWatermark 是派生进度信号，不是规范事实。

### 16.6 明确的下游责任边界

Bug-02 仅定义架构级预算、Owner 分配和依赖方向。Bug-04 负责具体多分区游标协议；Bug-07 负责具体遗忘控制面协议；Bug-08 负责具体跨权威事务/崩溃恢复协议。本责任划分不修改或取代 §15.8 所列非目标，包括不修改 Prepare-Hidden/Bug-08。本节不定义上述协议的实现 Schema、算法、数据库参数或代码。
关于环境接入污点边界、遥测丢弃记账及非规范性 AC8 注意力成本账本，参见 `01-system-architecture/environment-ingress-telemetry-and-attention-cost-contract.md`。
