# Agent Integration Technology Assessment

## 1. Purpose, scope, and evidence rules

This document is a C-side technology assessment, not an implementation plan, procurement decision, architecture freeze, or approval of another pillar's technology. It compares integration patterns, Agent runtime/framework options, Provider adapter patterns, and supporting technologies only to the extent that they affect C's responsibilities.

C MUST NOT select or approve a Provider on behalf of H, domain or memory storage on behalf of B/Storage, identity or authorization technology on behalf of I, lifecycle/Forget technology on behalf of D, or Applied technology on behalf of G. The assessment does not establish a canonical Provider, Agent framework, database, protocol, or deployment topology.

Each conclusion uses one of four grades:

- `ADOPT`: evidence is sufficient for C to adopt the bounded integration practice within C's authority. It does not approve another Owner's implementation or contract.
- `TRIAL`: suitable for a bounded, reversible prototype or conformance experiment; not approved for production use.
- `HOLD`: insufficient evidence or unresolved dependency/authority; do not select as a current implementation baseline.
- `REJECT`: unsuitable for the stated C-side role or contradicts an established boundary. Rejection is scoped to the stated use, not a universal claim about the technology.

Every assessment basis MUST carry exactly one evidence status:

- `OFFICIAL_DOC_VERIFIED`: the cited official documentation is identified in the research evidence index as a verified source for the stated, limited capability. It does not prove capabilities beyond the documented scope or current runtime behavior.
- `REPOSITORY_OBSERVED`: the project repository contains the stated contract, candidate, source pin, or research record. It proves repository presence/content only, not production implementation or cross-owner approval.
- `NOT_VERIFIED`: evidence is absent, incomplete, stale, unpinned, or insufficient for the claim.

`NOT_VERIFIED` MUST NOT support an `ADOPT` conclusion. It may support `HOLD`; it may also explain why a technology is limited to a reversible `TRIAL` only when the experiment is explicitly designed to resolve that uncertainty and does not create an authority dependency.

A passing local test, a documentation page, or an existing schema does not by itself prove production readiness, security approval, licensing suitability, performance, or cross-owner acceptance. Items not measured remain `NOT YET MEASURED`.

## 2. Assessment dimensions

Every evaluated option is considered against these dimensions:

1. **Maturity:** project activity, documented lifecycle, support posture, versioning, and suitability for the intended C-side role.
2. **Verifiability:** availability of official documentation, pinned source/version, reproducible tests, observable behavior, and conformance evidence.
3. **Dependency cost:** runtime footprint, operational burden, integration complexity, transitive dependencies, and maintenance ownership.
4. **Lock-in risk:** coupling to a vendor, framework-specific state model, proprietary metadata, migration cost, and ability to preserve native semantics behind an adapter.
5. **V3 contract fit:** preservation of Agent/Model/Provider/Tool/Session/Principal distinctions, Request/Attempt identity, idempotency, stage evidence, authorization handoff, and separation of Provider outcome from Brain Commit and G Applied.

## 3. Assessment register

### TA-01 — Modular C integration layer

- **Record ID:** TR1C-TA-001
- **Object:** A modular logical Integration Layer containing Agent-facing interfaces, Provider adapters, Tool boundary, integration evidence, telemetry, and Brain client responsibilities.
- **Maturity:** A modular boundary is an established software design pattern; this project's exact C implementation remains a proposal.
- **Verifiability:** The repository contains a C boundary proposal and canonical integration requirements.
- **Dependency cost:** Moderate; requires explicit module contracts and adapter conformance, but does not require distributed infrastructure.
- **Lock-in risk:** Low to moderate if Provider-native behavior and framework-specific state remain behind adapters.
- **V3 contract fit:** Good as a logical boundary, provided it does not absorb H/B/I/D/G/Storage authority.
- **Conclusion:** `TRIAL`
- **Basis:** `REPOSITORY_OBSERVED` — C boundary and canonical contract documents describe this modular responsibility split; they are proposals, not implementation evidence.
- **Limitation:** No completed end-to-end C integration benchmark or production deployment evidence is established. Performance and operational overhead are `NOT YET MEASURED`.

### TA-02 — Direct Provider SDK calls from each Agent

- **Record ID:** TR1C-TA-002
- **Object:** Each Agent Runtime calls a Provider-native SDK and Brain integration API directly, without a shared C adapter boundary.
- **Maturity:** Native SDK integration is a common documented integration pattern, but support and behavior vary by Provider and SDK version.
- **Verifiability:** Official Provider API documentation exists for several researched endpoints; complete cross-provider equivalence is not established.
- **Dependency cost:** Low initial setup, with repeated retry, evidence, privacy, and error-mapping logic across Agents.
- **Lock-in risk:** High if application code depends directly on provider-specific request, response, stream, and tool-call shapes.
- **V3 contract fit:** Conditional; each Agent must independently preserve C's required identities, evidence stages, and authority boundaries.
- **Conclusion:** `HOLD`
- **Basis:** `REPOSITORY_OBSERVED` — the C technology assessment records direct Provider integration as suitable only for a tiny single-Agent spike, not as the shared integration baseline.
- **Limitation:** No comparative implementation measurement demonstrates that this option meets the project's cross-Agent consistency and evidence requirements. `NOT YET MEASURED`.

### TA-03 — Central Agent/Provider Gateway

- **Record ID:** TR1C-TA-003
- **Object:** A shared gateway through which all Agent and Provider traffic is routed.
- **Maturity:** Gateway architecture is an established pattern; this project's traffic, availability, tenancy, and ownership requirements are not yet established.
- **Verifiability:** The repository identifies central routing and telemetry benefits as well as availability and duplicate-authority risks.
- **Dependency cost:** High relative to a local modular boundary; introduces a separately operated availability and recovery component.
- **Lock-in risk:** Moderate to high if the gateway owns provider routing state, retries, or policy decisions that should remain with their authoritative Owners.
- **V3 contract fit:** Conditional. A gateway cannot replace I authorization, H protocol authority, or G Applied authority.
- **Conclusion:** `HOLD`
- **Basis:** `REPOSITORY_OBSERVED` — the C technology assessment defers a central gateway until multiple clients demonstrate a need for central routing.
- **Limitation:** No measured client count, throughput, availability requirement, or gateway failure-domain analysis is available. `NOT YET MEASURED`.

### TA-04 — Distributed Agent/Provider/Tool services

- **Record ID:** TR1C-TA-004
- **Object:** Separate deployable services for Agent execution, Provider integration, Tool dispatch, and integration coordination.
- **Maturity:** Distributed services are a mature architectural pattern, but pattern maturity does not establish suitability for this project's current scale.
- **Verifiability:** The repository records the option and its consistency, trace, recovery, and operational costs.
- **Dependency cost:** High; requires distributed tracing, service-to-service trust, recovery, deployment, and consistency operations.
- **Lock-in risk:** Moderate; service boundaries can be changed, but deployed contracts and operational dependencies increase migration cost.
- **V3 contract fit:** Possible only with explicit cross-service identity, idempotency, evidence, and authority contracts.
- **Conclusion:** `HOLD`
- **Basis:** `REPOSITORY_OBSERVED` — the C assessment defers distributed services as an initial topology; A retains system topology authority.
- **Limitation:** No workload or isolation measurement justifies service separation. This is not a rejection of distributed services in all future phases. `NOT YET MEASURED`.

### TA-05 — Provider-specific adapters plus capability registry

- **Record ID:** TR1C-TA-005
- **Object:** Native Provider adapters with an explicit C-side capability registry and controlled common request/Attempt/evidence lifecycle.
- **Maturity:** Adapter and capability-declaration patterns are established; the project's registry schema and conformance rules remain candidates.
- **Verifiability:** The repository records this as a preferred candidate and identifies Provider-native fields that must be preserved.
- **Dependency cost:** Moderate; requires version pins, capability fixtures, and registry maintenance.
- **Lock-in risk:** Lower than a sole normalized interface if native response metadata and unsupported capabilities remain explicit.
- **V3 contract fit:** Good if normalization does not erase Provider-specific execution, cancellation, idempotency, safety, modality, or tool-call semantics.
- **Conclusion:** `TRIAL`
- **Basis:** `REPOSITORY_OBSERVED` — the C technology assessment and canonical contract require explicit capabilities and preservation of native metadata; no completed multi-Provider conformance result is established.
- **Limitation:** Provider-by-Provider behavior, cancellation, retry, idempotency, and failover remain `NOT YET MEASURED` unless independently evidenced for a pinned version.

### TA-06 — One universal normalized Provider interface

- **Record ID:** TR1C-TA-006
- **Object:** A single normalized request/response interface that hides Provider-specific capabilities and semantics.
- **Maturity:** Technically straightforward as an abstraction, but abstraction simplicity does not establish semantic equivalence.
- **Verifiability:** The repository's C assessment identifies capability loss and false parity as risks.
- **Dependency cost:** Low for callers initially; potentially high when native features, errors, and recovery semantics must be reintroduced through exceptions.
- **Lock-in risk:** High at the abstraction layer because callers may become coupled to an incomplete lowest-common-denominator model.
- **V3 contract fit:** Poor if it collapses native metadata, handoff outcomes, stream stages, or Provider-specific idempotency and cancellation semantics.
- **Conclusion:** `REJECT`
- **Basis:** `REPOSITORY_OBSERVED` — the C assessment explicitly rejects a single normalized interface as the sole abstraction because it can conceal capability differences.
- **Limitation:** This rejects a sole abstraction that erases differences; it does not reject common internal types that preserve native fields and explicit unsupported/unknown states.

### TA-07 — Agent framework options: Hermes, LangGraph, PydanticAI, OpenAI Agents SDK, AutoGen

- **Record ID:** TR1C-TA-007
- **Object:** Existing Agent frameworks as optional Agent Runtime implementations or research references, not Brain core.
- **Maturity:** The frameworks have differing release, support, and migration trajectories. Their maturity must be assessed per pinned package and version.
- **Verifiability:** The evidence index identifies official framework documentation and selected source inspections. It does not establish a current package/version/license matrix for all options.
- **Dependency cost:** Varies by language, state model, tool ecosystem, checkpointing, tracing, and runtime dependencies.
- **Lock-in risk:** Moderate to high where application logic relies on framework-specific sessions, checkpoint formats, retry counters, or tool orchestration semantics.
- **V3 contract fit:** Acceptable only if the framework remains an execution client and does not become canonical Memory, authenticated Principal authority, or Brain lifecycle authority.
- **Conclusion:** `HOLD`
- **Basis:** `NOT_VERIFIED` — the available research index records documentation and selected inspections, but exact current package pins, licenses, support posture, and comparative conformance are incomplete.
- **Limitation:** No framework is selected or approved. A bounded prototype may be proposed separately after exact package/version/license review; production selection is not supported by this evidence.

### TA-08 — Rust/Tokio as the C runtime implementation stack

- **Record ID:** TR1C-TA-008
- **Object:** Rust with Tokio for a C integration runtime, as distinct from the project's broader language direction.
- **Maturity:** Rust and Tokio are established technologies; their suitability for the exact C workload is not established by general maturity.
- **Verifiability:** The repository records Rust as an A-side candidate direction and explicitly leaves Tokio selection to an ADR/prototype.
- **Dependency cost:** Requires Rust async expertise, runtime conventions, SDK compatibility review, and build/test maintenance.
- **Lock-in risk:** Moderate; language and async-runtime choices affect SDKs, interfaces, and operational tooling.
- **V3 contract fit:** Neutral at the semantic level; the language does not itself enforce identity, idempotency, evidence, or authority separation.
- **Conclusion:** `HOLD`
- **Basis:** `REPOSITORY_OBSERVED` — the technology-layer assessment records Rust/Tokio as a candidate and states that Tokio requires further ADR/prototype validation.
- **Limitation:** No C-specific prototype, SDK compatibility matrix, or workload benchmark is established. `NOT YET MEASURED`. A's language direction does not constitute C runtime approval.

### TA-09 — Explicit Attempt state machine and provider-specific retry

- **Record ID:** TR1C-TA-009
- **Object:** Explicit Request/Attempt identity, bounded retry policy, idempotency scope, and reconciliation before retrying ambiguous handoffs.
- **Maturity:** The pattern is consistent with the existing C canonical integration requirements and failure semantics.
- **Verifiability:** The repository contains explicit requirements for stable Request/Attempt identity, reconciliation, immutable late/duplicate observations, and no blind retry.
- **Dependency cost:** Moderate; requires durable identifiers, state transitions, reconciliation adapters, and fault-injection fixtures.
- **Lock-in risk:** Low if the state machine is C-owned and Provider-specific behavior remains adapter metadata rather than being falsely standardized.
- **V3 contract fit:** Strong; it preserves stage distinctions and prevents timeout or missing ACK from being treated as proof of non-execution.
- **Conclusion:** `ADOPT`
- **Basis:** `REPOSITORY_OBSERVED` — the C canonical integration contract and failure-semantics source define these bounded requirements. This adopts the C-side integration practice only, not any Provider's idempotency guarantee.
- **Limitation:** Runtime implementation and end-to-end recovery conformance remain `NOT YET MEASURED`. Provider-specific retry safety still requires pinned Provider evidence.

### TA-10 — Streaming, serialization, and telemetry support

- **Record ID:** TR1C-TA-010
- **Object:** Provider-native stream parsing with an internal event envelope; JSON Schema for versioned external envelopes; Serde for Rust mapping; OpenTelemetry and redacted structured logs for correlation.
- **Maturity:** These are established technology families, but exact implementation versions and behavior vary.
- **Verifiability:** The evidence index identifies official streaming, Structured Outputs, OpenTelemetry context propagation, and relevant protocol documentation. The repository also records that SSE/WebSocket guarantees are not interchangeable and I approval is required for privacy/audit.
- **Dependency cost:** Moderate; requires versioned schemas, stream fixtures, redaction rules, trace propagation, and compatibility tests.
- **Lock-in risk:** Moderate if Provider-native stream events are discarded or if telemetry conventions become an implicit business contract.
- **V3 contract fit:** Good only when stream stages and native metadata are preserved, telemetry remains non-authoritative, and privacy controls are approved by I.
- **Conclusion:** `TRIAL`
- **Basis:** `OFFICIAL_DOC_VERIFIED` — the evidence index identifies official OpenAI streaming/Structured Outputs documentation and OpenTelemetry context propagation documentation for the limited capabilities stated. `REPOSITORY_OBSERVED` — C records the need to preserve native stream metadata and keep telemetry separate from audit authority.
- **Limitation:** Exact SDK versions, stream recovery, cancellation, trace redaction, overhead, and production privacy approval are not established. These remain `NOT YET MEASURED` or pending the relevant Owner.

## 4. C-side conclusion summary

| Grade | Count | Scope |
|---|---:|---|
| `ADOPT` | 1 | Explicit Attempt identity, bounded retry, and reconciliation as C-side integration requirements |
| `TRIAL` | 3 | Modular integration layer; Provider-specific adapters with capability registry; streaming/serialization/telemetry support |
| `HOLD` | 5 | Direct Provider calls as shared baseline; central gateway; distributed services; Agent framework selection; Rust/Tokio runtime selection |
| `REJECT` | 1 | A sole universal normalized Provider interface that erases native semantics |

These grades are C-side research dispositions, not cross-owner approvals. In particular:

- `ADOPT` does not adopt a Provider's retry/idempotency behavior, H protocol, I authorization mechanism, D lifecycle mechanism, B/Storage persistence mechanism, or G Applied mechanism.
- `TRIAL` authorizes only a bounded experiment within C's authority; it does not authorize production rollout.
- `HOLD` means the evidence or authority prerequisites are not met.
- `REJECT` is limited to the stated use and does not claim that the underlying technology is universally unsuitable.

## 5. Explicitly out of scope and not selected by C

C does not select or approve:

1. Provider vendors, Provider model families, Provider account plans, or Provider-specific production routing policy — H and the relevant system Owners retain their authority.
2. Domain schemas, canonical Memory representation, claim truth policy, or storage engine — B and Storage retain their respective authority.
3. Authentication, Principal registry, cryptographic key registry, delegation, or authorization engine — I retains authority.
4. Canonical lifecycle, Forget implementation, revocation fences, or physical erasure guarantees — D and the relevant storage authority retain their authority.
5. ContextVersion, Applied predicate, Applied evidence, or delivery authority — G retains authority.
6. System deployment topology and cross-component architecture — A retains authority.

No Provider, framework, database, protocol version, production security profile, or deployment topology is approved by this assessment. No comparative performance benchmark, production failure test, or end-to-end integration result is claimed. Where evidence is absent or not measured, retain `NOT_VERIFIED` or `NOT YET MEASURED` as applicable.

## 完整中文版本

# Agent 集成技术评估

## 1. 目的、范围与证据规则

本文是 C 侧技术评估，不是实施方案、采购决策、架构冻结，也不是对其他支柱技术选型的批准。本文只在影响 C 职责的范围内比较集成模式、Agent Runtime/Framework 选项、Provider Adapter 模式和配套技术。

C 不得代表 H 选择或批准 Provider，不得代表 B/Storage 选择领域或记忆存储技术，不得代表 I 选择身份或授权技术，不得代表 D 选择生命周期/Forget 技术，也不得代表 G 选择 Applied 技术。本评估不建立规范 Provider、Agent Framework、数据库、协议或部署拓扑。

每项结论使用以下四个等级之一：

- `ADOPT`：证据足以支持 C 在自身权威范围内采用有明确边界的集成实践。它不批准其他 Owner 的实现或契约。
- `TRIAL`：适合进行范围有限、可逆的原型或符合性实验；不代表批准生产使用。
- `HOLD`：证据不足，或存在尚未解决的依赖/权威问题；不得将其选为当前实现基线。
- `REJECT`：对于所声明的 C 侧用途不合适，或与已确立的边界冲突。拒绝仅限于所声明用途，不代表对该技术作出普遍否定。

每项评估依据必须标注且只标注一种证据状态：

- `OFFICIAL_DOC_VERIFIED`：研究证据索引已将所引用的官方文档标记为已核验来源，但仅支持所声明的有限能力。它不能证明超出文档范围的能力或当前 Runtime 行为。
- `REPOSITORY_OBSERVED`：项目仓库中存在所声明的契约、候选项、来源 Pin 或研究记录。它只能证明仓库中的存在和内容，不能证明生产实现或跨 Owner 批准。
- `NOT_VERIFIED`：证据缺失、不完整、过时、未固定版本，或不足以支撑该主张。

`NOT_VERIFIED` 不得支撑 `ADOPT` 结论。它可以支撑 `HOLD`；只有当实验明确用于消除该不确定性，并且不会建立权威依赖时，才可以作为将技术限制在可逆 `TRIAL` 范围内的理由。

本地测试通过、文档页面存在或 Schema 已存在，本身不能证明生产就绪、安全批准、许可证适用性、性能或跨 Owner 接受状态。未测量的项目仍标记为 `NOT YET MEASURED`。

## 2. 评估维度

每个评估对象都根据以下维度进行考察：

1. **成熟度（Maturity）：** 项目活跃度、文档化生命周期、支持状态、版本管理，以及对预期 C 侧用途的适用性。
2. **可验证性（Verifiability）：** 官方文档、固定版本来源、可复现测试、可观察行为和符合性证据是否可用。
3. **依赖成本（Dependency cost）：** Runtime 占用、运维负担、集成复杂度、传递依赖和维护责任。
4. **锁定风险（Lock-in risk）：** 对 Vendor、Framework 特有状态模型、专有元数据的耦合，迁移成本，以及通过 Adapter 保留原生语义的能力。
5. **与 V3 契约的契合度（V3 contract fit）：** 是否保留 Agent/Model/Provider/Tool/Session/Principal 区分、Request/Attempt 身份、幂等性、阶段证据、授权交接，以及 Provider Outcome 与 Brain Commit、G Applied 之间的分离。

## 3. 评估清单

### TA-01 — 模块化 C 集成层

- **记录编号：** TR1C-TA-001
- **评估对象：** 模块化逻辑 Integration Layer，包含面向 Agent 的接口、Provider Adapter、Tool Boundary、集成证据、遥测和 Brain Client 职责。
- **成熟度：** 模块化边界是成熟的软件设计模式；但本项目 C 的具体实现仍是提案。
- **可验证性：** 仓库中存在 C 边界提案和规范集成要求。
- **依赖成本：** 中等；需要明确模块契约和 Adapter 符合性，但不强制采用分布式基础设施。
- **锁定风险：** 如果 Provider 原生行为和 Framework 特有状态保留在 Adapter 后面，则风险为低至中等。
- **与 V3 契约的契合度：** 作为逻辑边界具有良好契合度，前提是它不吸收 H/B/I/D/G/Storage 的权威。
- **结论：** `TRIAL`
- **依据：** `REPOSITORY_OBSERVED` — C 边界和规范契约文档描述了这种模块化职责划分；这些文档是提案，不是实现证据。
- **限制：** 尚无已完成的端到端 C 集成基准或生产部署证据。性能和运维开销为 `NOT YET MEASURED`。

### TA-02 — 每个 Agent 直接调用 Provider SDK

- **记录编号：** TR1C-TA-002
- **评估对象：** 每个 Agent Runtime 直接调用 Provider 原生 SDK 和 Brain 集成 API，不经过共享 C Adapter 边界。
- **成熟度：** 原生 SDK 集成是常见且有文档支持的集成模式，但不同 Provider 和 SDK 版本的支持及行为各不相同。
- **可验证性：** 已有多个研究 Endpoint 的官方 Provider API 文档；但尚未确立跨 Provider 的完整等价性。
- **依赖成本：** 初始接入成本低，但会在不同 Agent 之间重复实现重试、证据、隐私和错误映射逻辑。
- **锁定风险：** 如果应用代码直接依赖 Provider 特有的 Request、Response、Stream 和 Tool Call 结构，风险较高。
- **与 V3 契约的契合度：** 有条件契合；每个 Agent 都必须独立保留 C 要求的身份、证据阶段和权威边界。
- **结论：** `HOLD`
- **依据：** `REPOSITORY_OBSERVED` — C 技术评估记录该选项只适合极小型单 Agent Spike，不适合作为共享集成基线。
- **限制：** 没有比较性实现测量能够证明该选项满足项目跨 Agent 一致性和证据要求。`NOT YET MEASURED`。

### TA-03 — 中央 Agent/Provider Gateway

- **记录编号：** TR1C-TA-003
- **评估对象：** 通过一个共享 Gateway 路由所有 Agent 和 Provider 流量。
- **成熟度：** Gateway 架构是成熟模式；但本项目的流量、可用性、租户和所有权要求尚未确立。
- **可验证性：** 仓库记录了中央路由和遥测的收益，以及可用性和重复权威风险。
- **依赖成本：** 相较本地模块化边界较高；引入了需要独立运维的可用性和恢复组件。
- **锁定风险：** 如果 Gateway 拥有本应由权威 Owner 负责的 Provider 路由状态、重试或策略决策，风险为中到高。
- **与 V3 契约的契合度：** 有条件契合。Gateway 不能替代 I 授权、H 协议权威或 G Applied 权威。
- **结论：** `HOLD`
- **依据：** `REPOSITORY_OBSERVED` — C 技术评估将中央 Gateway 延期到多个客户端确实需要中央路由之后。
- **限制：** 没有可用的客户端数量、吞吐量、可用性要求或 Gateway 故障域分析测量。`NOT YET MEASURED`。

### TA-04 — 分布式 Agent/Provider/Tool 服务

- **记录编号：** TR1C-TA-004
- **评估对象：** 为 Agent 执行、Provider 集成、Tool Dispatch 和集成协调分别部署独立服务。
- **成熟度：** 分布式服务是成熟架构模式，但模式成熟不代表适合本项目当前规模。
- **可验证性：** 仓库记录了该选项及其一致性、Trace、恢复和运维成本。
- **依赖成本：** 高；需要分布式追踪、服务间信任、恢复、部署和一致性运维。
- **锁定风险：** 中等；服务边界可以改变，但已部署契约和运维依赖会提高迁移成本。
- **与 V3 契约的契合度：** 只有在明确跨服务身份、幂等性、证据和权威契约后才可能契合。
- **结论：** `HOLD`
- **依据：** `REPOSITORY_OBSERVED` — C 评估将分布式服务延期，不作为初始拓扑；系统拓扑仍由 A 负责。
- **限制：** 没有工作负载或隔离需求测量能够证明需要服务拆分。这不是对未来所有阶段的分布式服务作出否定。`NOT YET MEASURED`。

### TA-05 — Provider 专属 Adapter 加 Capability Registry

- **记录编号：** TR1C-TA-005
- **评估对象：** 使用 Provider 原生 Adapter，并配合明确的 C 侧 Capability Registry，以及受控的公共 Request/Attempt/证据生命周期。
- **成熟度：** Adapter 和能力声明模式已经成熟；但本项目的 Registry Schema 和符合性规则仍属于候选。
- **可验证性：** 仓库将其记录为优先候选，并识别了必须保留的 Provider 原生字段。
- **依赖成本：** 中等；需要版本 Pin、能力 Fixture 和 Registry 维护。
- **锁定风险：** 如果原生响应元数据和不支持的能力仍被明确表示，则风险低于单一标准化接口。
- **与 V3 契约的契合度：** 如果标准化不会抹去 Provider 特有的执行、取消、幂等、安全、模态或 Tool Call 语义，则契合度良好。
- **结论：** `TRIAL`
- **依据：** `REPOSITORY_OBSERVED` — C 技术评估和规范契约要求显式能力声明并保留原生元数据；尚无已完成的多 Provider 符合性结果。
- **限制：** 除非针对固定版本有独立证据，否则各 Provider 的行为、取消、重试、幂等和故障转移仍为 `NOT YET MEASURED`。

### TA-06 — 单一通用标准化 Provider 接口

- **记录编号：** TR1C-TA-006
- **评估对象：** 隐藏 Provider 特有能力和语义的单一标准化 Request/Response 接口。
- **成熟度：** 作为抽象层在技术上容易实现，但抽象简单并不能证明语义等价。
- **可验证性：** 仓库中的 C 评估指出了能力丢失和虚假等价风险。
- **依赖成本：** 对调用方而言初期成本较低；但当需要通过例外重新引入原生功能、错误和恢复语义时，成本可能很高。
- **锁定风险：** 抽象层锁定风险高，因为调用方可能依赖一个不完整的最低公分母模型。
- **与 V3 契约的契合度：** 如果它合并原生元数据、Handoff 结果、Stream 阶段，或 Provider 特有的幂等和取消语义，则契合度较差。
- **结论：** `REJECT`
- **依据：** `REPOSITORY_OBSERVED` — C 评估明确拒绝将单一标准化接口作为唯一抽象，因为它可能掩盖能力差异。
- **限制：** 此处拒绝的是抹去差异的唯一抽象；并不拒绝保留原生字段以及明确 Unsupported/Unknown 状态的公共内部类型。

### TA-07 — Agent Framework 选项：Hermes、LangGraph、PydanticAI、OpenAI Agents SDK、AutoGen

- **记录编号：** TR1C-TA-007
- **评估对象：** 将现有 Agent Framework 作为可选 Agent Runtime 实现或研究参考，而不是 Brain Core。
- **成熟度：** 各 Framework 的发布、支持和迁移轨迹各不相同。必须针对固定的包和版本评估其成熟度。
- **可验证性：** 证据索引列出了官方 Framework 文档和部分源码检查，但没有建立覆盖所有选项的当前包版本/许可证矩阵。
- **依赖成本：** 随语言、状态模型、Tool 生态、Checkpoint、Tracing 和 Runtime 依赖而变化。
- **锁定风险：** 当应用逻辑依赖 Framework 特有 Session、Checkpoint 格式、Retry Counter 或 Tool 编排语义时，风险为中到高。
- **与 V3 契约的契合度：** 只有当 Framework 保持为执行客户端，而不成为 Canonical Memory、已认证 Principal 权威或 Brain 生命周期权威时，才可接受。
- **结论：** `HOLD`
- **依据：** `NOT_VERIFIED` — 现有研究索引记录了文档和部分检查，但精确的当前包 Pin、许可证、支持状态及比较性符合性仍不完整。
- **限制：** 尚未选择或批准任何 Framework。完成精确包版本/许可证审查后，可以单独提出有限原型；现有证据不支持生产选型。

### TA-08 — 将 Rust/Tokio 作为 C Runtime 实现技术栈

- **记录编号：** TR1C-TA-008
- **评估对象：** 将 Rust 与 Tokio 用于 C 集成 Runtime；这与项目更广泛的语言方向区分开来。
- **成熟度：** Rust 和 Tokio 都是成熟技术，但它们的一般成熟度不能证明适合本项目的具体 C 工作负载。
- **可验证性：** 仓库记录了 Rust 是 A 侧候选方向，并明确将 Tokio 的选择留待 ADR/原型验证。
- **依赖成本：** 需要 Rust 异步开发经验、Runtime 约定、SDK 兼容性审查，以及构建/测试维护。
- **锁定风险：** 中等；语言和异步 Runtime 选择会影响 SDK、接口和运维工具。
- **与 V3 契约的契合度：** 在语义层面为中性；编程语言本身不会强制实现身份、幂等、证据或权威分离。
- **结论：** `HOLD`
- **依据：** `REPOSITORY_OBSERVED` — 技术层评估将 Rust/Tokio 记录为候选，并指出 Tokio 仍需进一步 ADR/原型验证。
- **限制：** 尚无 C 专属原型、SDK 兼容性矩阵或工作负载基准。`NOT YET MEASURED`。A 的语言方向不构成 C Runtime 批准。

### TA-09 — 显式 Attempt 状态机和 Provider 专属重试

- **记录编号：** TR1C-TA-009
- **评估对象：** 明确的 Request/Attempt 身份、有限重试策略、幂等作用域，以及对有歧义的 Handoff 先对账再重试。
- **成熟度：** 该模式与现有 C 规范集成要求和失败语义一致。
- **可验证性：** 仓库包含稳定 Request/Attempt 身份、对账、不可变迟到/重复观察以及禁止盲目重试的明确要求。
- **依赖成本：** 中等；需要持久化标识符、状态转换、对账 Adapter 和故障注入 Fixture。
- **锁定风险：** 如果状态机由 C 负责，并且 Provider 特有行为作为 Adapter 元数据保留而不被错误标准化，则风险较低。
- **与 V3 契约的契合度：** 强；它保留阶段区分，并防止将超时或缺失 ACK 当作未执行的证明。
- **结论：** `ADOPT`
- **依据：** `REPOSITORY_OBSERVED` — C 规范集成契约和失败语义来源定义了这些有明确边界的要求。此处仅采纳 C 侧集成实践，不代表采纳任何 Provider 的幂等保证。
- **限制：** Runtime 实现和端到端恢复符合性仍为 `NOT YET MEASURED`。Provider 专属重试安全性仍需要固定版本的 Provider 证据。

### TA-10 — Streaming、Serialization 和 Telemetry 支持技术

- **记录编号：** TR1C-TA-010
- **评估对象：** Provider 原生 Stream 解析及内部 Event Envelope；用于版本化外部 Envelope 的 JSON Schema；用于 Rust 映射的 Serde；用于关联的 OpenTelemetry 和脱敏结构化日志。
- **成熟度：** 这些技术类别已经成熟，但具体实现版本和行为各不相同。
- **可验证性：** 证据索引列出了官方 Streaming、Structured Outputs、OpenTelemetry Context Propagation 和相关协议文档。仓库还记录了 SSE/WebSocket 保证不可互换，以及隐私/审计需要 I 批准。
- **依赖成本：** 中等；需要版本化 Schema、Stream Fixture、脱敏规则、Trace 传播和兼容性测试。
- **锁定风险：** 如果丢弃 Provider 原生 Stream Event，或者让遥测约定变成隐式业务契约，则风险为中等。
- **与 V3 契约的契合度：** 只有在保留 Stream 阶段和原生元数据、保持遥测不具权威性，并由 I 批准隐私控制时，才具有良好契合度。
- **结论：** `TRIAL`
- **依据：** `OFFICIAL_DOC_VERIFIED` — 证据索引将 OpenAI 官方 Streaming/Structured Outputs 文档和 OpenTelemetry Context Propagation 文档列为已核验来源，仅支持本文声明的有限能力。`REPOSITORY_OBSERVED` — C 记录了保留原生 Stream 元数据，以及使遥测与审计权威分离的要求。
- **限制：** 精确 SDK 版本、Stream 恢复、取消、Trace 脱敏、开销和生产隐私批准尚未确立。这些仍为 `NOT YET MEASURED`，或等待相关 Owner 裁决。

## 4. C 侧结论汇总

| 等级 | 数量 | 范围 |
|---|---:|---|
| `ADOPT` | 1 | 将显式 Attempt 身份、有限重试和对账作为 C 侧集成要求 |
| `TRIAL` | 3 | 模块化集成层；Provider 专属 Adapter 加 Capability Registry；Streaming/Serialization/Telemetry 支持技术 |
| `HOLD` | 5 | 将直接 Provider 调用作为共享基线；中央 Gateway；分布式服务；Agent Framework 选型；Rust/Tokio Runtime 选型 |
| `REJECT` | 1 | 抹去原生语义的单一通用标准化 Provider 接口 |

这些等级是 C 侧研究处置，不是跨 Owner 批准。特别是：

- `ADOPT` 不代表采纳 Provider 的重试/幂等行为、H 协议、I 授权机制、D 生命周期机制、B/Storage 持久化机制或 G Applied 机制。
- `TRIAL` 只授权在 C 权威范围内进行有限实验，不授权生产部署。
- `HOLD` 表示证据或权威前置条件尚未满足。
- `REJECT` 仅针对声明的用途，不表示底层技术在所有场景下都不适用。

## 5. C 明确不负责选型的事项

C 不选择或批准：

1. Provider 厂商、Provider Model Family、Provider 账户方案或 Provider 专属生产路由策略 — H 和相关系统 Owner 保留其权威。
2. 领域 Schema、Canonical Memory 表示、Claim 真实性策略或存储引擎 — B 和 Storage 分别保留其权威。
3. 身份认证、Principal Registry、密码密钥 Registry、委派或授权引擎 — I 保留权威。
4. 规范生命周期、Forget 实现、撤权 Fence 或物理擦除保证 — D 和相关存储权威保留其权威。
5. ContextVersion、Applied Predicate、Applied 证据或 Delivery 权威 — G 保留权威。
6. 系统部署拓扑和跨组件架构 — A 保留权威。

本评估没有批准任何 Provider、Framework、数据库、协议版本、生产安全配置或部署拓扑。本文不声称已完成比较性性能基准、生产故障测试或端到端集成结果。证据缺失或尚未测量时，必须按适用情况保留 `NOT_VERIFIED` 或 `NOT YET MEASURED`。
