# Agent Integration Decision Record

## 1. Purpose and authority

This document records decisions and decision candidates concerning C (Agent Integration). It is a decision register, not an architecture constitution, implementation specification, approval record, or substitute for the V3 canonical contract.

Each decision uses the following fields:

- **Decision:** the bounded proposition being recorded.
- **Status:** `PROPOSED`, `ACCEPTED`, or `DEFERRED`.
- **Decision Owner:** the role or pillar with authority to adjudicate the proposition.
- **Basis:** the existing source, constraint, or observed rationale.
- **Effective condition:** what must be true before the decision can be treated as operative.

`ACCEPTED` requires an attributable decision by the named Owner. A proposal in this file, a prior draft, a passing local test, a schema's existence, or an assistant-generated statement is not Owner approval. Where the available record does not establish Owner adjudication, the status MUST NOT be `ACCEPTED`.

## 2. Decision register

### DR-01 — Keep Agent Runtime outside Brain domain

- **Record ID:** TR1C-DR-001
- **Decision:** Agent Runtime is an execution client/integration participant, not the authority for canonical Memory, Brain domain semantics, or governed Context.
- **Status:** `PROPOSED`
- **Decision Owner:** A owns system architecture governance; C owns the Agent Integration boundary proposal. Relevant domain Owners retain their respective authorities.
- **Basis:** The earlier C decision record labels this boundary principle `DECIDED`, and the existing responsibility model places canonical Memory and governed Context under Brain-owned authorities. That historical label is not, by itself, evidence of an attributable Owner approval.
- **Effective condition:** A and C must confirm the system-boundary placement, and the relevant domain Owners must confirm that the proposal does not transfer their authority to C or an Agent Runtime.
- **Consequence if accepted:** Agent frameworks remain replaceable clients/adapters. Brain-owned operations remain subject to Brain authorization, lifecycle, persistence, and evidence rules.

### DR-02 — Model-generated output remains untrusted candidate data

- **Record ID:** TR1C-DR-002
- **Decision:** Generation or Provider response alone MUST NOT promote content to verified truth, a Verified Claim, or Canonical Memory. Provenance, validation, domain classification, authorization, and lifecycle controls remain separate requirements.
- **Status:** `PROPOSED`
- **Decision Owner:** B owns domain meaning and epistemic classification; C owns the integration-side handling of generated output and its evidence. H retains its authority over inference-artifact authenticity and applicable protocol evidence.
- **Basis:** The earlier C decision record identifies this as a decided boundary principle, while the V3 contract separates generation, response receipt, validation, and canonical operations. The available record does not establish a new attributable B/C Owner approval for this entry.
- **Effective condition:** B must confirm the domain and epistemic distinctions; C must preserve those distinctions in integration behavior; H's relevant authenticity and delivery semantics must be applied without treating them as domain-truth approval.
- **Consequence if accepted:** C may transport, correlate, and submit candidate output with provenance. C may not declare the output true or canonical.

### DR-03 — Preserve Provider Handoff outcome distinctions

- **Record ID:** TR1C-DR-003
- **Decision:** Retain the historical C Provider Handoff outcome distinctions as a C-owned candidate model: `HANDOFF_ACCEPTED`, `HANDOFF_REJECTED`, `NOT_INVOKED`, `UNKNOWN`, and `IN_DOUBT`. Do not collapse ambiguous or materially different outcomes into generic success/failure.
- **Status:** `PROPOSED`
- **Decision Owner:** C owns the integration outcome model. H owns the applicable protocol and acknowledgement semantics; I owns trust and authorization evidence; A owns system-level integration acceptance.
- **Basis:** Historical C Phase 3.8.4 records these five outcomes. Their exact cross-owner mapping and adoption are not established as frozen by that historical record.
- **Effective condition:** C, H, and I must reconcile the exact version, definitions, evidence requirements, and trust assumptions. A must confirm system-level compatibility before the model is treated as an accepted cross-system contract.
- **Consequence if accepted:** Timeout, lost acknowledgement, or an ambiguous transport result MUST NOT be interpreted as proof that invocation did not occur. Recovery must reconcile the same Attempt and applicable idempotency scope.

### DR-04 — Use explicit Provider capabilities and adapter boundaries

- **Record ID:** TR1C-DR-004
- **Decision:** The candidate integration shape is a narrow normalized C-owned port, Provider-specific adapters, and explicit capability declarations. A normalized interface MUST NOT conceal provider-specific differences or claim unsupported compatibility.
- **Status:** `PROPOSED`
- **Decision Owner:** C owns the integration design. A owns architecture-level topology and integration acceptance. Provider-specific facts must be supported by the relevant Provider evidence.
- **Basis:** The earlier C decision record lists a capability registry plus native extensions as a candidate, not an accepted implementation decision.
- **Effective condition:** A representative prototype and conformance evidence must demonstrate that the abstraction preserves required Provider distinctions. C Owner acceptance and any required A architecture approval must be recorded.
- **Consequence if accepted:** Provider adapters may expose native extensions while the shared port remains deliberately narrow. Capability claims must be explicit and evidence-backed.

### DR-05 — Keep the integration layer modular before adopting distributed services

- **Record ID:** TR1C-DR-005
- **Decision:** A modular logical integration layer within a local-first deployment is a candidate topology. An optional isolated inference process may be evaluated separately. This record does not approve a distributed-services architecture.
- **Status:** `DEFERRED`
- **Decision Owner:** A owns system topology and deployment decisions; C contributes integration requirements and evidence.
- **Basis:** The earlier C decision record explicitly leaves A topology unapproved. A research preference is not an architecture decision.
- **Effective condition:** A must decide the deployment topology after considering transaction boundaries, operational constraints, isolation needs, and evidence from representative implementation work.
- **Consequence if accepted by A:** C may implement within the approved module/process boundaries. C cannot independently turn this proposal into an approved deployment topology.

### DR-06 — Use trace context for correlation, not audit authority

- **Record ID:** TR1C-DR-006
- **Decision:** W3C trace context may be used for causal observability and correlation. Trace context and telemetry MUST NOT be treated as authorization evidence, immutable audit proof, or proof of a canonical operation.
- **Status:** `PROPOSED`
- **Decision Owner:** C owns integration telemetry requirements; I owns security audit, authorization evidence, and applicable privacy governance.
- **Basis:** The earlier C decision record identifies this as a candidate. The V3 authority split assigns authorization and trust evidence to I, not to trace identifiers or C telemetry.
- **Effective condition:** I must approve the applicable privacy, redaction, sampling, retention, and audit-boundary requirements; C must implement correlation without elevating telemetry to authority.
- **Consequence if accepted:** Trace identifiers can connect observations across components but cannot substitute for signed, authorized, immutable, or domain-specific evidence.

### DR-07 — Keep Agent, Model, Provider, Tool, Session, and Principal distinct

- **Record ID:** TR1C-DR-007
- **Decision:** These terms identify different actors, resources, or scopes and MUST NOT be substituted for one another. An Agent label or payload identifier MUST NOT establish an authenticated Principal or delegated authority.
- **Status:** `PROPOSED`
- **Decision Owner:** B owns typed domain meaning; I owns authentication, Principal resolution, delegation, and authorization; C owns integration-side preservation of the distinctions.
- **Basis:** The existing boundary document and V3 contract require these concepts to remain distinct. B's typed references and I's identity policy remain authoritative.
- **Effective condition:** B must confirm the relevant typed references and cardinalities; I must confirm Principal, delegation, and scope-resolution rules; C must preserve those distinctions at integration boundaries.
- **Consequence if accepted:** C may carry authenticated identity context and typed references, but cannot manufacture identity or authority from Agent-supplied claims.

### DR-08 — No decision record entry substitutes for V3 or Owner approval

- **Record ID:** TR1C-DR-008
- **Decision:** This register records C-related decisions and their status. It does not amend, supersede, or independently interpret conflicting V3 canonical requirements. A conflict is resolved by the relevant canonical authority and governance process, not by this document.
- **Status:** `PROPOSED`
- **Decision Owner:** The Owner of the affected V3 authority governs the substantive matter; A governs architecture-level reconciliation; C maintains this decision register.
- **Basis:** TECH-REALITY-001-C is research and a C-owned integration requirement proposal. The canonical contract states that C-owned proposals do not freeze other Owners' schemas, fields, trust profiles, or acceptance states.
- **Effective condition:** Any change to a canonical requirement must be made through the applicable Owner-controlled decision and versioning process. This register may then reference that decision without replacing it.
- **Consequence if accepted:** C research remains subordinate to V3 authority boundaries. A decision entry is not a waiver, approval, implementation result, or canonical contract revision.

## 3. Unresolved matters

The following matters remain unresolved unless and until the relevant Owner records an attributable decision:

1. Exact C/H Provider Outcome and wire-envelope mapping, including the applicable acknowledgement and authenticity evidence.
2. C/I trust registration, cryptographic profile, and authorization evidence requirements.
3. B confirmation of Agent, Principal, Session, and Scope typed references and cardinalities.
4. I approval of Tool permissions, delegated authority, tenant isolation, and privacy policy.
5. D confirmation of lifecycle and Forget enforcement at every applicable Brain operation.
6. Storage confirmation of durable Canonical Commit and visibility semantics.
7. G confirmation of the exact Applied predicate and its authoritative evidence.
8. A decision on deployment topology and the accountable system integration boundary.
9. Provider API/SDK version and license pins, based on current source evidence.
10. Runtime repository and accountable engineering ownership.

An unresolved item MUST NOT be represented as accepted merely because a proposal, schema, test plan, or implementation candidate exists. Where no measured result is available, use `NOT YET MEASURED`.

## 4. Relationship to the V3 canonical contract

The V3 canonical contract remains authoritative for the relevant domain and cross-pillar requirements. This decision record is limited to C's decision history and proposals.

C may define integration requirements for Agent execution, inference Request/Attempt handling, Provider handoff observations, Tool integration evidence, and telemetry correlation. C cannot use this register to take over H inference-artifact authenticity, B domain meaning, I authorization, D lifecycle/Forget, Storage commit/visibility, or G Applied authority.

Where this file and V3 appear inconsistent:

1. Do not resolve the conflict by silently changing the V3 meaning.
2. Identify the affected authority and the exact conflicting requirement.
3. Obtain the relevant Owner decision through the applicable governance process.
4. Update this register only after the authoritative decision is identifiable.
5. Preserve the distinction between a proposal, an Owner decision, implementation evidence, and operational acceptance.

**Decision record ≠ approval evidence.** The existence of this file, a `DR-nn` entry, or a status label does not itself prove that an Owner approved the decision.

## 完整中文版本

# Agent 集成决策记录

## 1. 目的与权威

本文记录与 C（Agent Integration）有关的决策和决策候选项。它是决策登记册，不是架构宪法、实现规范、批准记录，也不能替代 V3 规范契约。

每项决策使用以下字段：

- **Decision（决策）：** 所记录的、有明确边界的命题。
- **Status（状态）：** `PROPOSED`、`ACCEPTED` 或 `DEFERRED`。
- **Decision Owner（决策 Owner）：** 有权裁决该命题的角色或支柱。
- **Basis（依据）：** 已有来源、约束或可观察的理由。
- **Effective condition（生效条件）：** 在该决策可被视为生效之前必须满足的条件。

`ACCEPTED` 必须有可归属到指定 Owner 的决策作为依据。本文中的提案、历史草稿、本地测试通过、Schema 文件存在，或由助手生成的陈述，都不构成 Owner 批准。若现有记录不能证明 Owner 已作出裁决，状态就不得写为 `ACCEPTED`。

## 2. 决策清单

### DR-01 — Agent Runtime 保持在 Brain 领域之外

- **记录编号：** TR1C-DR-001
- **决策：** Agent Runtime 是执行客户端或集成参与者，不是 Canonical Memory、Brain 领域语义或受治理 Context 的权威。
- **状态：** `PROPOSED`
- **决策 Owner：** A 负责系统架构治理；C 负责 Agent Integration 边界提案。相关领域 Owner 继续保有各自的权威。
- **依据：** 较早的 C 决策记录将这一边界原则标记为 `DECIDED`，现有责任模型也将 Canonical Memory 和受治理 Context 归属到 Brain 自身的权威。但历史状态标签本身不能证明存在可归属的 Owner 批准。
- **生效条件：** A 和 C 必须确认系统边界位置；相关领域 Owner 必须确认该提案没有将其权威转移给 C 或 Agent Runtime。
- **采纳后的后果：** Agent Framework 保持为可替换的客户端或 Adapter。Brain 所有的操作继续受 Brain 授权、生命周期、持久化和证据规则约束。

### DR-02 — 模型生成输出继续作为不受信任的候选数据

- **记录编号：** TR1C-DR-002
- **决策：** 仅凭生成行为或 Provider 响应，不得将内容提升为已验证事实、Verified Claim 或 Canonical Memory。来源、验证、领域分类、授权和生命周期控制仍然是彼此独立的要求。
- **状态：** `PROPOSED`
- **决策 Owner：** B 负责领域含义和认识论分类；C 负责生成输出及其证据在集成侧的处理。H 保留对推理产物真实性及适用协议证据的权威。
- **依据：** 较早的 C 决策记录将其标记为已决定的边界原则；V3 契约则将生成、响应接收、验证和规范操作区分为不同阶段。现有记录没有证明 B/C Owner 已针对本文条目作出新的、可归属的批准。
- **生效条件：** B 必须确认领域和认识论区分；C 必须在集成行为中保留这些区分；H 的相关真实性和交付语义必须得到应用，但不得将其视为领域事实批准。
- **采纳后的后果：** C 可以携带、关联并提交带有来源信息的候选输出。C 不得声明输出为真实或规范记忆。

### DR-03 — 保留 Provider Handoff 结果的区分

- **记录编号：** TR1C-DR-003
- **决策：** 保留历史 C Provider Handoff 结果区分，作为 C 所有的候选模型：`HANDOFF_ACCEPTED`、`HANDOFF_REJECTED`、`NOT_INVOKED`、`UNKNOWN` 和 `IN_DOUBT`。不得将含义不同或存在歧义的结果合并为笼统的成功/失败。
- **状态：** `PROPOSED`
- **决策 Owner：** C 负责集成结果模型。H 负责适用的协议及确认语义；I 负责信任和授权证据；A 负责系统级集成验收。
- **依据：** 历史 C Phase 3.8.4 记录了这五种结果。该历史记录并未证明它们的精确跨 Owner 映射和采纳已经冻结。
- **生效条件：** C、H 和 I 必须核对精确版本、定义、证据要求和信任假设。A 必须在该模型被视为已接受的跨系统契约之前确认系统级兼容性。
- **采纳后的后果：** 超时、确认丢失或存在歧义的传输结果，不得被解释为调用没有发生的证明。恢复流程必须对账同一个 Attempt 及适用的幂等作用域。

### DR-04 — 使用显式 Provider 能力和 Adapter 边界

- **记录编号：** TR1C-DR-004
- **决策：** 候选集成形态为：由 C 负责的窄范围标准化端口、Provider 专属 Adapter，以及显式能力声明。标准化接口不得掩盖 Provider 之间的差异，也不得声称具备实际不支持的兼容性。
- **状态：** `PROPOSED`
- **决策 Owner：** C 负责集成设计。A 负责架构级拓扑和集成验收。Provider 专属事实必须有相关 Provider 证据支持。
- **依据：** 较早的 C 决策记录将能力登记表加原生扩展列为候选方案，而不是已接受的实现决策。
- **生效条件：** 必须通过有代表性的原型和符合性证据，证明抽象层保留了所需的 Provider 差异。必须记录 C Owner 的接受决定，以及任何必要的 A 架构批准。
- **采纳后的后果：** Provider Adapter 可以暴露原生扩展，同时共享端口保持有意限定的窄范围。能力声明必须明确且有证据支持。

### DR-05 — 在采用分布式服务之前保持集成层模块化

- **记录编号：** TR1C-DR-005
- **决策：** 在本地优先部署中采用模块化逻辑集成层，是一种候选拓扑。可以单独评估可选的隔离式 Inference Process。本文不批准分布式服务架构。
- **状态：** `DEFERRED`
- **决策 Owner：** A 负责系统拓扑和部署决策；C 提供集成要求与证据。
- **依据：** 较早的 C 决策记录明确指出 A 的拓扑尚未批准。研究偏好不等于架构决策。
- **生效条件：** A 必须在考虑事务边界、运维约束、隔离需求和代表性实现工作的证据后，决定部署拓扑。
- **采纳后的后果：** A 作出批准后，C 才能在获批的模块和进程边界内实现。C 不能自行将此提案转变为已批准的部署拓扑。

### DR-06 — 使用 Trace Context 进行关联，但不赋予其审计权威

- **记录编号：** TR1C-DR-006
- **决策：** 可以使用 W3C Trace Context 进行因果可观测性和关联。Trace Context 与遥测不得被视为授权证据、不可变审计证明或规范操作的完成证明。
- **状态：** `PROPOSED`
- **决策 Owner：** C 负责集成遥测要求；I 负责安全审计、授权证据和适用的隐私治理。
- **依据：** 较早的 C 决策记录将其列为候选项。V3 权威划分将授权和信任证据归属 I，而不是 Trace 标识符或 C 遥测。
- **生效条件：** I 必须批准适用的隐私、脱敏、采样、保留和审计边界要求；C 必须实现关联能力，但不得将遥测提升为权威证据。
- **采纳后的后果：** Trace 标识符可以连接不同组件的观察记录，但不能替代签名、授权、不可变或领域专属证据。

### DR-07 — 保持 Agent、Model、Provider、Tool、Session 和 Principal 相互区分

- **记录编号：** TR1C-DR-007
- **决策：** 这些术语表示不同的参与者、资源或作用域，不得互相替代。Agent 标签或载荷标识符不得建立已认证 Principal 身份或委派权限。
- **状态：** `PROPOSED`
- **决策 Owner：** B 负责领域类型语义；I 负责认证、Principal 解析、委派和授权；C 负责在集成侧保留这些区分。
- **依据：** 现有边界文档和 V3 契约要求这些概念保持区分。B 的类型化引用和 I 的身份策略仍然具有权威性。
- **生效条件：** B 必须确认相关类型化引用及其基数；I 必须确认 Principal、委派和 Scope 解析规则；C 必须在集成边界保留这些区分。
- **采纳后的后果：** C 可以携带经过认证的身份上下文和类型化引用，但不能根据 Agent 自报声明制造身份或权限。

### DR-08 — 决策记录条目不能替代 V3 或 Owner 批准

- **记录编号：** TR1C-DR-008
- **决策：** 本登记册记录 C 相关决策及其状态。它不修改、不取代，也不独立解释与之冲突的 V3 规范要求。发生冲突时，应由相关规范权威和治理流程解决，而不是由本文裁决。
- **状态：** `PROPOSED`
- **决策 Owner：** 受影响 V3 权威事项的 Owner 负责实质裁决；A 负责架构级协调；C 负责维护本决策登记册。
- **依据：** TECH-REALITY-001-C 是研究工作和由 C 负责的集成要求提案。规范契约明确指出，C 自有提案不会冻结其他 Owner 的 Schema、字段、信任配置或接受状态。
- **生效条件：** 对规范要求的任何变更，都必须通过适用的 Owner 控制决策和版本管理流程完成。只有在权威决策可被明确识别之后，本登记册才能引用该决策，而不能替代它。
- **采纳后的后果：** C 研究必须服从 V3 权威边界。决策条目不是豁免、批准、实现结果或运行验收。

## 3. 未决事项

除非相关 Owner 作出可归属的决策，否则以下事项仍未解决：

1. C/H Provider Outcome 与 Wire Envelope 的精确映射，包括适用的确认和真实性证据。
2. C/I 信任注册、密码配置和授权证据要求。
3. B 对 Agent、Principal、Session 和 Scope 类型化引用及其基数的确认。
4. I 对 Tool 权限、委派权限、租户隔离和隐私策略的批准。
5. D 对每项适用 Brain 操作中的生命周期及 Forget 强制执行方式的确认。
6. Storage 对持久化 Canonical Commit 和可见性语义的确认。
7. G 对精确 Applied 判定条件及其权威证据的确认。
8. A 对部署拓扑和负责系统集成的边界作出决策。
9. 根据当前来源证据确定 Provider API/SDK 版本和许可证锁定信息。
10. Runtime 仓库及可问责的工程 Owner。

不得仅仅因为提案、Schema、测试计划或实现候选项存在，就将未决事项表示为已接受。没有测量结果时，必须使用 `NOT YET MEASURED`。

## 4. 与 V3 规范契约的关系

V3 规范契约对于相关领域要求和跨支柱要求仍具有权威性。本决策记录仅限于 C 的决策历史和提案。

C 可以定义 Agent 执行、Inference Request/Attempt 处理、Provider Handoff 观察、Tool 集成证据和遥测关联方面的集成要求。C 不能通过本登记册接管 H 的推理产物真实性、B 的领域含义、I 的授权、D 的生命周期/Forget、Storage 的 Commit/Visibility，或 G 的 Applied 权威。

当本文与 V3 看起来不一致时：

1. 不得通过静默修改 V3 含义来解决冲突。
2. 识别受影响的权威方和发生冲突的具体要求。
3. 通过适用的治理流程取得相关 Owner 的决策。
4. 只有在权威决策可被明确识别之后，才更新本登记册。
5. 保留提案、Owner 决策、实现证据和运行验收之间的区别。

**决策记录 ≠ 批准证据。** 本文件的存在、`DR-nn` 条目的存在或某个状态标签本身，都不能证明 Owner 已批准该决策。
