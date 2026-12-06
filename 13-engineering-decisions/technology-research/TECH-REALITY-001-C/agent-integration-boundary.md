# Agent Integration Boundary

## 1. Purpose and boundary principle

C (Agent Integration) defines the integration boundary between Agent execution actors, Models, Providers, Tools, and Memory Brain operations. C owns integration requirements and the evidence needed to describe what happened at its integration boundary.

**C's boundary is an interface boundary, not an implementation boundary.** It defines responsibilities, authority handoffs, required distinctions, and evidence relationships. It does not prescribe that every responsibility must be implemented in one process, one repository, one service, or one specific framework. It does not grant C authority over the internal implementation or decisions of another pillar.

An Agent is an execution actor/runtime composition that plans, reasons, chooses actions, and coordinates tools. It is not identical to a Model, Provider, Tool, Process, Session, or authenticated Principal.

## 2. What C is responsible for

### 2.1 Agent and execution integration

C is responsible for:

- Defining integration requirements for Agent Host, Agent Client, Agent Gateway, and Agent Runtime interactions.
- Preserving distinctions among Agent, Model, Provider, Tool, Session, Request, Attempt, Operation, and Principal references.
- Defining how Agent execution requests are represented and correlated at the C boundary.
- Coordinating inference and tool handoffs without claiming ownership of the downstream authority.
- Keeping Agent frameworks and Provider implementations replaceable through explicit adapter boundaries.

C may define the integration contract for how an Agent asks Brain to perform an operation. C does not thereby own the Brain operation's domain meaning, authorization, lifecycle, durable commit, or Applied state.

### 2.2 Provider and inference integration

C is responsible for:

- Defining C-side inference Request and Attempt handling requirements.
- Preserving Provider-native response metadata where available and representing absent metadata explicitly.
- Recording and correlating Provider handoff observations and their available evidence.
- Defining safe reconciliation requirements for ambiguous handoffs, retries, late responses, and duplicate observations.
- Keeping Provider capability declarations explicit rather than assuming uniform behavior.

C's record of a Provider response is an integration observation. It is not proof that the inference artifact is authentic, that generated content is true, or that Brain accepted a domain operation.

### 2.3 Tool integration

C is responsible for:

- Defining how Agent-originated Tool proposals and dispatch requests cross the integration boundary.
- Preserving Tool identity, operation identity, authorization context references, and execution observations.
- Requiring Tool side effects to be separately authorized, identified, and evidenced by the authoritative execution boundary.
- Distinguishing Tool dispatch, Tool execution, Tool result receipt, and any subsequent Brain operation.
- Requiring ambiguous side effects to be reconciled rather than blindly retried.

C may orchestrate a Tool handoff and correlate the returned evidence. C cannot authorize the Tool action merely by initiating it, and cancellation does not establish rollback.

### 2.4 Integration evidence and observability

C is responsible for:

- Correlating C-owned Request, Attempt, handoff, and Tool integration observations.
- Preserving stage distinctions and the available source references.
- Recording unavailable, unknown, or unreported information without inventing a successful outcome.
- Minimizing sensitive content in telemetry and keeping telemetry separate from immutable audit evidence.
- Binding C's final-request evidence to the actual immutable post-transformation request and actual submit boundary when such evidence is required by the applicable contract.

C evidence describes what C observed or submitted. It does not independently prove H authenticity, I authorization, Storage commit, or G Applied.

## 3. What C is not responsible for

C does not own the following decisions or authoritative results:

| Concern | Authoritative owner | C boundary |
|---|---|---|
| Inference artifact authenticity and the authority to establish whether an inference artifact is genuine under the applicable inference evidence contract | H | C preserves and correlates available inference evidence; C MUST NOT self-certify authenticity or replace H's verification. |
| Domain meaning, typed domain references, and epistemic classification of claims | B | C carries typed references and candidate content; C MUST NOT decide that generated content is domain truth. |
| Authentication, Principal resolution, delegated authority, permission decisions, and authorization evidence | I | C supplies the request and authenticated context references; C MUST NOT infer authorization from payload claims or issue authorization evidence. |
| Canonical lifecycle semantics, Forget semantics, and enforcement of Forget/revocation fences | D | C invokes the governed operation and preserves its result; C MUST NOT define, bypass, or declare completion of Forget. |
| Canonical Commit and durable persistence/visibility mechanics | B / Storage | C submits through the authorized Brain path and correlates receipts; C MUST NOT write canonical storage directly or declare that Canonical Commit occurred. |
| ContextVersion and the authoritative G Applied decision/evidence | G | C supplies the required final-request evidence and consumes the authoritative result; C MUST NOT create, forge, or independently declare G Applied. |
| Derived-memory production | E | C may submit eligible candidates through governed interfaces; C MUST NOT claim ownership of derived-memory production. |
| Retrieval and activation semantics | F | C may request and consume governed retrieval results; C MUST NOT redefine retrieval authority or freshness semantics. |
| System architecture and deployment topology | A | C supplies integration constraints and evidence; C MUST NOT unilaterally approve system topology or deployment boundaries. |
| BMCP schema, wire protocol, and acknowledgement authority | H | C implements against an accepted contract; C MUST NOT freeze H schemas or claim H acceptance from local implementation. |

The H boundary in this table concerns inference-artifact authenticity and the applicable inference evidence contract. B remains authoritative for domain meaning and epistemic classification. A technically authentic inference artifact is not automatically a true domain claim.

## 4. Dependencies and consumers

### 4.1 What C depends on

C depends on the following authorities and contracts:

- **A — Architecture:** system-level component boundaries, deployment topology, and integration governance.
- **B — Domain semantics:** typed domain references, meaning, and epistemic classification.
- **D — Lifecycle:** canonical lifecycle and Forget rules, including invalidation and enforcement fences.
- **E — Derived memory:** governed derived-memory production semantics.
- **F — Retrieval:** retrieval and activation semantics, including applicable scope and freshness constraints.
- **G — Context:** ContextVersion, final application conditions, and authoritative Applied evidence.
- **H — Protocol and inference evidence:** BMCP schema, wire and acknowledgement semantics, and applicable inference-artifact authenticity evidence.
- **I — Identity and authorization:** authenticated Principal resolution, delegation, permission, trust, privacy, and authorization evidence.
- **B / Storage — Canonical persistence:** domain authorization of canonical meaning and durable Commit/Visibility mechanics.

A dependency does not transfer the dependency owner's authority to C. C must consume the applicable contract and preserve the resulting evidence boundary.

### 4.2 Who depends on C

The following consumers may depend on C's integration requirements and interfaces:

- Agent Hosts and Agent Clients that need to submit governed Brain requests.
- Agent Gateways and Agent Runtimes that coordinate Model, Provider, and Tool interactions.
- Provider adapters that need explicit capability and handoff semantics.
- Tool adapters that need dispatch, execution, and evidence-correlation requirements.
- Brain-side integration entry points that consume C-shaped requests and final-request evidence.
- Observability and reconciliation processes that need C-owned correlation across execution stages.

A consumer's dependency on C does not make C the authority for that consumer's identity, domain semantics, authorization, persistence, or Applied state.

## 5. Mandatory semantic distinctions

C MUST preserve the following distinctions in contracts, records, and operational claims:

1. `HANDOFF_ACCEPTED` is not `Inference Completed`.
2. `Inference Completed` is not `Output Received`.
3. `Output Received` is not `Validated`.
4. `Validated` is not `Brain Commit`.
5. `Brain Commit` is not `G Applied`.
6. `Verified Read` is not `Content Trusted`.
7. `Tool Success` is not `Provider Outcome`.
8. `Tool Success` is not `Brain Commit`.
9. HTTP success is not domain acceptance or canonical commit.
10. Trace, Correlation, Request, Attempt, Operation, Session, and Principal identifiers are not interchangeable.

A status may be asserted only by the authority and evidence appropriate to that status. C may record an observation at its own boundary; it may not promote that observation into a downstream authoritative result.

## 6. Concrete forms of boundary violation

The following are C boundary violations:

- **Self-certifying inference truth or authenticity:** C treats a Provider response, generated text, local parse, or C telemetry as proof that an inference artifact is genuine or that its content is true. H owns applicable inference-artifact authenticity; B owns domain meaning and epistemic classification.
- **Issuing authorization evidence:** C treats an Agent payload, Session identifier, Tool request, or successful handoff as proof of Principal authority, or signs/declares an authorization result without I authority. I owns identity, delegation, and authorization evidence.
- **Declaring Forget complete:** C marks data as forgotten, invalidated, or no longer usable without the authoritative D lifecycle operation and its enforcement evidence. D owns Forget semantics and fences.
- **Declaring Canonical Commit:** C treats request submission, Provider success, Tool success, HTTP success, or a receipt without the required authoritative persistence semantics as proof of Canonical Commit. B owns domain meaning; Storage owns durable commit and visibility mechanics.
- **Declaring G Applied:** C creates an Applied assertion, forges an attestation, or infers Applied from delivery, acknowledgement, or request receipt. G alone owns the Applied decision and its authoritative evidence.
- **Bypassing the authorized Brain path:** C or an Agent writes directly to canonical storage or performs a lifecycle mutation outside the authorized D/Brain operation.
- **Collapsing execution stages:** C merges handoff, invocation, completion, response receipt, validation, Tool execution, Brain commit, and Applied into one generic success state.
- **Retrying ambiguous side effects blindly:** C creates a new execution or repeats a non-idempotent Tool side effect without reconciling the original Attempt and applicable idempotency scope.

These violations are authority violations even if the implementation is technically located inside a C-owned repository or process. Repository ownership and process placement do not change the authority boundary.

## 7. Normative integration requirements

1. All state-changing Brain requests MUST be resolved through the authoritative boundary for authenticated Principal, Scope, authorization, idempotency, and applicable lifecycle checks.
2. Agent, Provider, and Tool payload identifiers MUST be treated as references or claims, never as authentication credentials.
3. Canonical writes MUST use the authorized Brain path and the applicable D and Storage controls. Agent and Tool execution MUST NOT create a direct canonical-storage path.
4. C MUST preserve Request and Attempt identity and the applicable idempotency scope across ambiguous handoff and recovery.
5. Late and duplicate results MUST be represented as additional observations; conflicts MUST be reconciled rather than silently overwritten.
6. Tool side effects MUST have their own authorization, operation identity, and execution evidence. Cancellation MUST NOT be interpreted as rollback.
7. C's final-request evidence MUST bind the actual immutable post-transformation request and actual submit boundary where required. This evidence does not decide G Applied.
8. Stale Context or Memory references MUST NOT be reused after authoritative Forget or revocation invalidation.
9. Telemetry MUST minimize sensitive content and MUST NOT substitute for immutable audit, authorization, commit, or Applied evidence.
10. Where an authoritative result or measurement is unavailable, C MUST preserve that uncertainty. Use `NOT YET MEASURED` for an unmeasured result; do not describe it as passed or expected to pass.

## 8. Relationship to implementation and acceptance

This document defines responsibility and interface boundaries. It does not mandate a specific programming language, Agent framework, Provider SDK, process topology, repository layout, or deployment model.

Implementation choices remain subject to A's architecture decisions and the applicable pillar Owners' contracts. A C adapter may be implemented in the same process as another component or in a separate process, but that placement does not transfer the other component's authority to C.

A passing C-local test demonstrates only the tested C-local behavior and scope. It does not establish H authenticity, I authorization, D Forget enforcement, B domain correctness, Storage durability, or G Applied. Cross-pillar and end-to-end claims require the corresponding authoritative evidence.

## 完整中文版本

# Agent 集成边界

## 1. 目的与边界原则

C（Agent Integration）定义 Agent 执行主体、Model、Provider、Tool 与 Memory Brain 操作之间的集成边界。C 负责集成要求，以及描述其集成边界上发生了什么所需的证据。

**C 的边界是接口边界，不是实现边界。** 它定义职责、权威交接、必须保留的区分和证据关系。它不规定每项职责必须在同一个进程、同一个仓库、同一个服务或某个特定框架中实现。它也不授予 C 对其他支柱内部实现或决策的权威。

Agent 是负责规划、推理、选择行动和协调工具的执行主体/运行时组合。它不等同于 Model、Provider、Tool、Process、Session 或经过认证的 Principal。

## 2. C 负责什么

### 2.1 Agent 与执行集成

C 负责：

- 定义 Agent Host、Agent Client、Agent Gateway 和 Agent Runtime 交互的集成要求。
- 保留 Agent、Model、Provider、Tool、Session、Request、Attempt、Operation 和 Principal 引用之间的区分。
- 定义 Agent 执行请求在 C 边界上的表示和关联方式。
- 协调推理和 Tool 交接，但不声称拥有下游权威。
- 通过明确的 Adapter 边界，使 Agent Framework 和 Provider 实现保持可替换。

C 可以定义 Agent 请求 Brain 执行某项操作时所使用的集成契约。但这并不意味着 C 因此拥有 Brain 操作的领域含义、授权、生命周期、持久化提交或 Applied 状态。

### 2.2 Provider 与推理集成

C 负责：

- 定义 C 侧 Inference Request 和 Attempt 处理要求。
- 在可用时保留 Provider 原生响应元数据，并对缺失元数据作出明确表示。
- 记录和关联 Provider Handoff 观察及其可用证据。
- 为存在歧义的 Handoff、重试、迟到响应和重复观察定义安全对账要求。
- 保持 Provider 能力声明明确，而不是假定所有 Provider 行为一致。

C 对 Provider 响应的记录属于集成观察。它不能证明推理产物真实、生成内容为真，也不能证明 Brain 接受了某项领域操作。

### 2.3 Tool 集成

C 负责：

- 定义 Agent 发起的 Tool 提案和 Dispatch 请求如何跨越集成边界。
- 保留 Tool 身份、Operation 身份、授权上下文引用和执行观察之间的关系。
- 要求 Tool 副作用由权威执行边界单独授权、标识并提供证据。
- 区分 Tool Dispatch、Tool Execution、Tool Result Receipt，以及之后可能发生的 Brain 操作。
- 要求对有歧义的副作用进行对账，而不是盲目重试。

C 可以编排 Tool Handoff 并关联返回的证据。C 不能仅因为发起了 Tool 调用就授权该操作；取消操作也不能证明已经回滚。

### 2.4 集成证据与可观测性

C 负责：

- 关联 C 所有的 Request、Attempt、Handoff 和 Tool 集成观察。
- 保留阶段区分和可用来源引用。
- 对不可用、未知或未报告的信息作出明确记录，不得编造成功结果。
- 在遥测中最小化敏感内容，并使遥测与不可变审计证据保持分离。
- 在适用契约要求时，使 C 的最终请求证据绑定实际不可变的转换后请求及真实提交边界。

C 证据描述 C 观察到或提交了什么。它不能独立证明 H 真实性、I 授权、Storage Commit 或 G Applied。

## 3. C 不负责什么

C 不拥有以下决策或权威结果：

| 事项 | 权威 Owner | C 的边界 |
|---|---|---|
| 推理产物真实性，以及依据适用推理证据契约判断推理产物是否真实的权威 | H | C 保留并关联可用推理证据；C 不得自行认证真实性或替代 H 的验证。 |
| 领域含义、类型化领域引用以及 Claim 的认识论分类 | B | C 携带类型化引用和候选内容；C 不得决定生成内容就是真实领域事实。 |
| 身份认证、Principal 解析、委派权限、权限决策和授权证据 | I | C 提供请求和已认证上下文引用；C 不得从载荷声明推断授权，也不得签发授权证据。 |
| Canonical Lifecycle 语义、Forget 语义，以及 Forget/撤权 Fence 的强制执行 | D | C 调用受治理操作并保留结果；C 不得定义、绕过或声明 Forget 已完成。 |
| Canonical Commit 和持久化/可见性机制 | B / Storage | C 通过获授权的 Brain 路径提交并关联回执；C 不得直接写入规范存储，也不得声明 Canonical Commit 已发生。 |
| ContextVersion 和权威 G Applied 决策/证据 | G | C 提供所需的最终请求证据并消费权威结果；C 不得创建、伪造或独立声明 G Applied。 |
| 派生记忆生产 | E | C 可以通过受治理接口提交符合条件的候选项；C 不得声称拥有派生记忆生产权威。 |
| Retrieval 和 Activation 语义 | F | C 可以请求并消费受治理的检索结果；C 不得重新定义检索权威或新鲜度语义。 |
| 系统架构和部署拓扑 | A | C 提供集成约束和证据；C 不得单方面批准系统拓扑或部署边界。 |
| BMCP Schema、Wire Protocol 和 ACK 权威 | H | C 按已接受的契约实现；C 不得冻结 H Schema，也不得根据本地实现声称 H 已接受。 |

本表中的 H 边界涉及推理产物真实性及适用的推理证据契约。B 仍然负责领域含义和认识论分类。技术上真实的推理产物，并不自动成为真实的领域 Claim。

## 4. 依赖关系与使用方

### 4.1 C 依赖谁

C 依赖以下权威和契约：

- **A — Architecture：** 系统级组件边界、部署拓扑和集成治理。
- **B — Domain semantics：** 类型化领域引用、领域含义和认识论分类。
- **D — Lifecycle：** 规范生命周期和 Forget 规则，包括失效及强制执行 Fence。
- **E — Derived memory：** 受治理的派生记忆生产语义。
- **F — Retrieval：** Retrieval 和 Activation 语义，包括适用的 Scope 与新鲜度约束。
- **G — Context：** ContextVersion、最终 Applied 条件和权威 Applied 证据。
- **H — Protocol and inference evidence：** BMCP Schema、Wire 和 ACK 语义，以及适用的推理产物真实性证据。
- **I — Identity and authorization：** 已认证 Principal 解析、委派、权限、信任、隐私和授权证据。
- **B / Storage — Canonical persistence：** B 对规范含义的领域权威，以及 Storage 对持久化 Commit/Visibility 机制的权威。

依赖关系不会把被依赖方的权威转移给 C。C 必须消费适用契约，并保留相应的证据边界。

### 4.2 谁依赖 C

以下使用方可能依赖 C 的集成要求和接口：

- 需要提交受治理 Brain 请求的 Agent Host 和 Agent Client。
- 协调 Model、Provider 和 Tool 交互的 Agent Gateway 和 Agent Runtime。
- 需要明确能力和 Handoff 语义的 Provider Adapter。
- 需要 Dispatch、Execution 和证据关联要求的 Tool Adapter。
- 消费 C 形状请求和最终请求证据的 Brain 侧集成入口。
- 需要跨执行阶段关联 C 所有观察的可观测性和对账流程。

使用方依赖 C，并不意味着 C 因此成为该使用方的身份、领域语义、授权、持久化或 Applied 状态权威。

## 5. 必须保留的语义区分

C 必须在契约、记录和运行声明中保留以下区分：

1. `HANDOFF_ACCEPTED` 不等于 `Inference Completed`。
2. `Inference Completed` 不等于 `Output Received`。
3. `Output Received` 不等于 `Validated`。
4. `Validated` 不等于 `Brain Commit`。
5. `Brain Commit` 不等于 `G Applied`。
6. `Verified Read` 不等于 `Content Trusted`。
7. `Tool Success` 不等于 `Provider Outcome`。
8. `Tool Success` 不等于 `Brain Commit`。
9. HTTP 成功不等于领域接受或规范提交。
10. Trace、Correlation、Request、Attempt、Operation、Session 和 Principal 标识不能互相替代。

只有适当的权威及其对应证据才能声明某个状态。C 可以记录自己边界上的观察，但不得把该观察提升为下游权威结果。

## 6. 越界的具体表现

以下行为均属于 C 边界违规：

- **自行认证推理真实性或产物真实性：** C 将 Provider 响应、生成文本、本地解析或 C 遥测当作推理产物真实或内容为真的证明。H 负责适用的推理产物真实性；B 负责领域含义和认识论分类。
- **自行签发授权证据：** C 将 Agent 载荷、Session 标识符、Tool 请求或成功 Handoff 当作 Principal 权限证明，或在没有 I 权威的情况下签名/声明授权结果。I 负责身份、委派和授权证据。
- **自行声明 Forget 完成：** C 在没有权威 D 生命周期操作及其强制执行证据的情况下，将数据标记为已遗忘、已失效或不再可用。D 负责 Forget 语义和 Fence。
- **自行声明 Canonical Commit：** C 将请求提交、Provider 成功、Tool 成功、HTTP 成功，或不具备所需权威持久化语义的回执，当作 Canonical Commit 的证明。B 负责领域含义；Storage 负责持久化 Commit 和 Visibility 机制。
- **自行声明 G Applied：** C 创建 Applied 声明、伪造证明，或根据 Delivery、ACK 或请求回执推断 Applied。G 独自负责 Applied 决策及其权威证据。
- **绕过获授权的 Brain 路径：** C 或 Agent 直接写入规范存储，或在授权的 D/Brain 操作之外执行生命周期变更。
- **合并执行阶段：** C 将 Handoff、Invocation、Completion、Response Receipt、Validation、Tool Execution、Brain Commit 和 Applied 合并为一个笼统的成功状态。
- **盲目重试存在歧义的副作用：** C 未对账原 Attempt 和适用幂等作用域，就创建新的执行或重复执行非幂等 Tool 副作用。

即使实现代码在技术上位于 C 所有的仓库或进程内，这些行为仍然属于权威越界。仓库归属和进程位置不会改变权威边界。

## 7. 规范性集成要求

1. 所有会改变状态的 Brain 请求，都必须通过权威边界解析已认证 Principal、Scope、授权、幂等性和适用的生命周期检查。
2. Agent、Provider 和 Tool 载荷标识符必须被视为引用或声明，不能被视为认证凭据。
3. Canonical Write 必须使用获授权的 Brain 路径及适用的 D 和 Storage 控制。Agent 和 Tool Execution 不得创建直接访问规范存储的路径。
4. 在存在歧义的 Handoff 和恢复流程中，C 必须保留 Request、Attempt 身份及适用的幂等作用域。
5. 迟到和重复结果必须表示为附加观察；冲突必须进入对账流程，不得静默覆盖。
6. Tool 副作用必须有独立授权、Operation 身份和执行证据。取消不得被解释为回滚。
7. 在适用要求下，C 的最终请求证据必须绑定实际不可变的转换后请求及真实提交边界。该证据不能决定 G Applied。
8. 在权威 Forget 或撤权失效之后，不得继续复用过期 Context 或 Memory 引用。
9. 遥测必须最小化敏感内容，不能替代不可变审计、授权、Commit 或 Applied 证据。
10. 当权威结果或测量不可用时，C 必须保留这种不确定性。未测量的结果使用 `NOT YET MEASURED`，不得描述为已通过或预期会通过。

## 8. 与实现和验收的关系

本文定义职责和接口边界，不强制指定编程语言、Agent Framework、Provider SDK、进程拓扑、仓库布局或部署模型。

实现选择仍受 A 的架构决策和适用支柱 Owner 契约约束。C Adapter 可以与其他组件在同一个进程中实现，也可以位于独立进程中；但这种部署位置不会将其他组件的权威转移给 C。

C 本地测试通过，只能证明被测试的 C 本地行为及其测试范围。它不能证明 H 真实性、I 授权、D Forget 强制执行、B 领域正确性、Storage 持久性或 G Applied。跨支柱和端到端声明需要相应的权威证据。
