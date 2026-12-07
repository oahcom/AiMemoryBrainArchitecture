# C Canonical Agent Integration Contract

**Document ID:** TECH-REALITY-001-C-CANONICAL
**Owner:** C — Agent Integration
**Status:** C-OWNED SEMANTIC REQUIREMENTS PROPOSED; NOT CROSS-OWNER WIRE-FROZEN
**Evidence layer:** PROPOSED; REPOSITORY_OBSERVED for document existence only.
**Normative scope:** Agent integration, inference Request/Attempt, Provider handoff, Tool evidence and telemetry correlation.
**Architecture reference:** `13-engineering-decisions/architecture-freeze-v3-contract.md`

This document is a C-owned normative proposal. It does not approve cross-Owner interfaces, schemas, wire formats, persistence, authorization policies or deployment decisions. Historical and candidate protocols are not modified or approved here.

## 1. Authority and ownership

C owns:
- Agent and Agent Runtime integration.
- Inference Request and Attempt semantics.
- Provider handoff and response-observation semantics.
- Provider outcome evidence within C's boundary.
- Tool integration and side-effect observation.
- Cross-stage correlation and C-owned failure/recovery semantics.
- Preservation of external authorization, trust, lifecycle, commit and Applied decisions.

| Owner | Controlling responsibility | C boundary |
|---|---|---|
| A | System integration and deployment | Respect approved topology |
| B | Typed domain meaning and canonical domain semantics | Do not create competing types or epistemic authority |
| D | Canonical lifecycle and Forget | Respect invalidation and Forget decisions |
| E | Derived-memory production | Do not claim derived-memory authority |
| F | Retrieval and activation | Respect retrieval and activation contracts |
| G | ContextVersion and Applied | Preserve delivery evidence; never decide Applied |
| H | BMCP schema, Wire Contract and ACK | Consume only explicitly accepted H contracts |
| I | Identity, authentication, authorization, trust and privacy | Preserve I-controlled decisions |
| Storage | Durable commit and persistence | Do not create independent canonical persistence |

V3 dependency authority: `13-engineering-decisions/architecture-freeze-v3-contract.md`, especially the approved `agent-integration` dependency boundary.

**C-MUSTNOT-01.** C MUST NOT redefine another Owner's responsibility.
**C-MUSTNOT-02.** C MUST NOT claim another Owner's approval from a schema, fixture, branch snapshot, discussion or successful experiment.
**C-MUSTNOT-03.** C MUST NOT bypass the approved architecture dependency or integration path.
**C-MUSTNOT-04.** C MUST NOT introduce direct SQLite access from Agent integration.
**C-MUSTNOT-05.** C MUST NOT introduce independent canonical storage or alternative Forget authority.

## 2. Normative clauses

The following clauses retain their original identifiers and meanings. Their authority is C's integration boundary; external decisions remain with the named external Owner.

### 2.1 Concepts, identity and inference

- **C-MUST-01:** Keep Agent, Agent Runtime, Model, Provider, Tool, Session, Principal, Inference Request, Inference Attempt, Operation, Provider Response, Tool Execution, Brain Candidate, Canonical Commit, ContextVersion and G Applied distinct.
- **C-MUSTNOT-06:** Do not collapse those concepts into one generic execution status or identity.
- **C-MUSTNOT-07:** Do not substitute Trace ID for Correlation ID, Request ID, Attempt ID, Operation ID, Session ID, Principal ID, Tool Execution ID, Provider request ID or Idempotency Key.
- **C-MUST-02:** Preserve each identifier's originating authority and scope.
- **C-MUST-03:** Consume authenticated Principal identity only through an approved I-controlled authentication and authorization boundary.
- **C-MUSTNOT-08:** Agent-supplied identity fields are not proof of an authenticated Principal.
- **C-MUSTNOT-09:** Do not create, elevate or silently replace Principal authority from Provider output, Tool parameters, Session metadata or client-controlled context.
- **C-MUST-04:** Every C-owned logical inference Request has a stable Request identity.
- **C-MUST-05:** Request identity distinguishes the logical request from individual execution Attempts.
- **C-MUST-06:** Every execution Attempt has a distinct, stable identity.
- **C-MUST-07:** Every Attempt is associated with its parent Request.
- **C-MUST-08:** Every Attempt preserves applicable Provider identity, submission boundary, idempotency scope and observable lifecycle evidence.
- **C-MUST-09:** Define idempotency scope for each C-controlled operation.
- **C-MUSTNOT-10:** Identical payloads do not establish idempotency.
- **C-MUSTNOT-11:** A Provider request identifier is not assumed globally unique or interchangeable with C's Attempt identity.
- **C-MUSTNOT-12:** Do not create a new Attempt merely because an acknowledgement was lost or a timeout occurred.
- **C-MUST-10:** If handoff may have occurred, reconcile the existing Attempt and applicable Provider idempotency evidence before deciding whether another Attempt is permissible.

### 2.2 Provider handoff and outcome

- **C-MUST-11:** Preserve these separate observations: Request creation; Attempt creation; request transformation; submission preparation; Provider handoff; Provider execution observation; response receipt; response parsing; response validation; Tool invocation; Tool outcome; Brain candidate submission; external canonical Commit decision; external ContextVersion/Applied decision.
- **C-MUSTNOT-13:** Do not collapse these stages into one success indicator.
- **C-MUSTNOT-14:** Transport handoff or Provider acceptance does not prove inference execution completed.
- **C-MUSTNOT-15:** Provider acknowledgement does not prove a usable response was generated.
- **C-MUSTNOT-16:** Response receipt does not prove validation passed.
- **C-MUSTNOT-17:** Response parsing does not prove a downstream operation succeeded.
- **C-SHOULD-01:** Preserve available relevant Provider-native response metadata without changing its meaning.
- **C-MUST-12:** When Provider metadata is absent, distinguish Unavailable, Not Reported, Unknown and Not Applicable.
- **C-MUSTNOT-18:** Do not silently synthesize missing Provider facts.
- **C-MUST-13:** C-owned final-request evidence binds the actual immutable request after all applicable transformations.
- **C-MUST-14:** Final-request evidence identifies the actual submission boundary, not an earlier draft or logical request.
- **C-MUSTNOT-19–25:** Do not modify historical/candidate `CSubmitOutcome 1.0.1` or H Unified `1.2.15` schemas, approve their fields, change signatures or wire versions, claim cross-Owner acceptance or production deployment, or infer H/I registration from schema presence.

### 2.3 Model output, evidence and trust

- **C-MUSTNOT-26:** Do not promote Model output to Verified Claim, Canonical Memory or authoritative domain fact solely because a Model or Provider returned it.
- **C-MUST-15:** Preserve evidence provenance and originating authority.
- **C-MUSTNOT-27:** Do not manufacture external authorization, Verified Read, Commit or Applied evidence.
- **C-MUSTNOT-28:** Agent assertion, Provider signature, Tool response, Trace or ordinary application log cannot substitute for the authority responsible for a decision.
- **C-MUSTNOT-29:** Successful authorization is not Content Trust.
- **C-MUST-16:** Preserve applicable trust and Taint information across Agent, Provider, Tool, compression, projection and context transformations.
- **C-MUSTNOT-30:** Do not silently remove, downgrade or replace an existing Taint state.
- **C-MUST-17:** Preserve the association between content and applicable provenance/trust metadata.
- **C-MUSTNOT-31:** Parsing, serialization, compression, caching or Provider handoff does not make content trusted.
- **C-MUST-18:** Respect external Forget, lifecycle invalidation and authorization revocation.
- **C-MUSTNOT-32:** Do not continue using stale Context or Memory references after applicable invalidation takes effect.
- **C-MUSTNOT-33:** Do not create an independent Forget implementation or determine authoritative lifecycle state.

### 2.4 Tool integration and side effects

- **C-MUST-19:** Keep Tool identity distinct from Agent, Provider, Principal and Session identity.
- **C-MUSTNOT-34:** Do not infer authorization from Tool registration, visibility, Agent configuration or previous successful invocation.
- **C-MUST-20:** Tool invocation respects the approved I-controlled authentication and authorization boundary.
- **C-MUSTNOT-35:** Client-supplied `principal_id`, namespace or equivalent identity parameters are not authenticated caller evidence.
- **C-MUST-21:** Use the approved Tool Catalog and dispatch semantics.
- **C-MUSTNOT-36:** Do not introduce an independent competing catalog for BMCP registration or authorization.
- **C-MUST-22:** Distinguish invocation requested, authorized, dispatched, execution observed, side effect observed, outcome acknowledged and outcome reconciled.
- **C-MUSTNOT-37:** A successful Tool response does not establish an actual external side effect or successful canonical Memory operation.
- **C-MUSTNOT-38:** Cancellation is not rollback.
- **C-MUST-23:** Preserve uncertainty when cancellation races with dispatch, execution or external side effects.
- **C-MUSTNOT-39:** Do not blindly retry non-idempotent side effects.
- **C-MUST-24:** When side-effect outcome is ambiguous, reconcile execution evidence and idempotency scope before issuing another operation.
- **C-MUSTNOT-40:** Do not claim exactly-once Tool execution without an explicit, verified external guarantee.
- **C-MUST-25:** Respect the Phase 1 read-only BMCP restriction.
- **C-MUSTNOT-41:** Do not expose or enable Phase 2 BMCP writes through Phase 1 registration, dispatch, configuration or fallback.

### 2.5 Failure, recovery and transaction boundary

- **C-MUST-26:** Preserve UNKNOWN or equivalent uncertainty when evidence cannot establish whether a boundary was crossed.
- **C-MUSTNOT-42:** Timeout, connection reset, lost acknowledgement, process interruption or missing response alone does not prove an operation was never invoked.
- **C-MUST-27:** For ambiguous Provider handoff, retain the original Attempt and reconcile its evidence before creating a replacement.
- **C-MUST-28:** Associate late results with their original Request and Attempt.
- **C-MUSTNOT-43:** Do not silently overwrite earlier observations with a late response.
- **C-MUST-29:** Preserve contradictory observations for reconciliation.
- **C-MUSTNOT-44:** Duplicate results are not independent successful business operations merely because received more than once.
- **C-MUST-30:** Preserve applicable idempotency and reconciliation context.
- **C-MUST-31:** Represent partial completion and uncertain side effects explicitly.
- **C-MUSTNOT-45:** Do not convert partial execution into full success through a generic status.
- **C-MUSTNOT-46:** Do not assume authorization, lifecycle check, revision or lease remains valid at Commit time.
- **C-MUST-32:** Applicable authoritative Runtime and lifecycle boundaries perform required current-state validation when C submits a candidate or write operation.
- **C-MUSTNOT-47:** Do not implement a parallel Commit authority.

### 2.6 Time, telemetry and privacy

- **C-MUST-33:** Preserve the time and ordering distinctions approved in V3 §3.6 #2185.
- **C-MUSTNOT-48:** Do not conflate Event Time, Recorded Time and Logical Commit Order.
- **C-MUSTNOT-49:** Do not infer canonical ordering from wall-clock timestamps alone.
- **C-MUSTNOT-50:** Do not substitute Provider response time for canonical Commit order.
- **C-MUST-34:** Preserve source timezone and uncertainty information where applicable.
- **C-MUSTNOT-51:** Do not silently introduce full bitemporal semantics as a Phase 1 requirement or claim Phase 2 implementation.
- **C-MUST-35:** Preserve distinct meanings of Trace, Correlation, Request, Attempt, Operation, Session and Principal identifiers.
- **C-MUSTNOT-52:** Do not substitute identifiers merely because they propagate through the same telemetry context.
- **C-MUST-36:** Minimize sensitive content in ordinary telemetry.
- **C-MUSTNOT-53:** Do not assume prompts, Model output, Tool payloads, Memory content or Principal attributes are safe for unrestricted logging.
- **C-MUSTNOT-54:** Ordinary logs, metrics and distributed traces are not immutable audit proof.
- **C-MUSTNOT-55:** Do not claim I-controlled audit guarantees from an observability backend unless I explicitly approves that use.
- **C-MUST-37:** Respect I-owned privacy and data-retention requirements.
- **C-MUSTNOT-56:** C does not independently establish retention periods, export permissions, identity disclosure rules or production audit guarantees.
- **C-MUST-38:** Preserve OPEN when an applicable I decision is unavailable.
- **C-MUSTNOT-57:** Do not claim approval when that I decision is unavailable.

### 2.7 Compatibility, change and acceptance

- **C-MUST-39:** Preserve version and acceptance status of external contracts.
- **C-MUSTNOT-58:** Do not silently reinterpret H schemas, B domain types, I authorization artifacts, D lifecycle contracts, G Applied contracts or Storage persistence contracts.
- **C-MUSTNOT-59:** Local tests, schema validators, mock callbacks, branch CI or research reviews do not independently establish cross-Owner acceptance.
- **C-MUST-40:** Changes affecting another Owner's fields, semantics, acceptance conditions or compatibility require that Owner's review.
- **C-MUST-41:** Normative changes identify the applicable successor version and preserve the previous version as historical evidence.
- **C-MUSTNOT-60:** C does not resolve another Owner's conflict unilaterally.
- **C-MUST-42:** PROPOSED, OWNER REVIEW PENDING, OWNER ACCEPTED, IMPLEMENTED, TESTED, VERIFIED and FROZEN remain distinct.
- **C-MUSTNOT-61:** Do not infer status solely from documentation completeness.
- **C-MUSTNOT-62:** A test plan is not a test result.
- **C-MUSTNOT-63:** A local test is not cross-Owner acceptance.
- **C-MUSTNOT-64:** Branch CI is not production deployment evidence.
- **C-MUSTNOT-65:** Provider or Tool response success is not canonical Memory success.
- **C-MUSTNOT-66:** No C document declares G Applied.

### 2.8 Original consolidated prohibition identifiers

These original summary identifiers are retained; their semantic counterparts are in the clauses above.

- **C-MUSTNOT-67:** No claim of authority over B, D, E, F, G, H, I, Storage or A. (01–02)
- **C-MUSTNOT-68:** No competing canonical Memory or lifecycle authority. (05, 33)
- **C-MUSTNOT-69:** No direct SQLite access. (04)
- **C-MUSTNOT-70:** No Agent-controlled authenticated Principal identity. (08)
- **C-MUSTNOT-71:** Tool capability or visibility is not authorization. (34)
- **C-MUSTNOT-72:** No Phase 2 BMCP writes through Phase 1. (41)
- **C-MUSTNOT-73:** Provider handoff is not completed inference. (14)
- **C-MUSTNOT-74:** HTTP, Provider, parsing or Tool success is not canonical operation success. (37, 65)
- **C-MUSTNOT-75:** No `NOT_INVOKED` claim from timeout or lost ACK alone. (42)
- **C-MUSTNOT-76:** No blind retry of non-idempotent side effects. (39)
- **C-MUSTNOT-77:** No direct promotion of Model output to Verified Claim or Canonical Memory. (26)
- **C-MUSTNOT-78:** Verified Read is not Content Trust. (29)
- **C-MUSTNOT-79:** Do not discard or downgrade applicable Taint. (30)
- **C-MUSTNOT-80:** Do not reuse invalidated Context or Memory references. (32)
- **C-MUSTNOT-81:** C observations do not establish Commit or G Applied. (27, 66)
- **C-MUSTNOT-82:** Do not substitute Trace, Correlation, Request, Attempt, Operation, Session or Principal identifiers. (07, 52)
- **C-MUSTNOT-83:** Ordinary telemetry is not immutable audit proof. (54)
- **C-MUSTNOT-84:** Do not invent Provider metadata, execution, authorization, Commit or verification facts. (18, 27–28)
- **C-MUSTNOT-85:** No exactly-once claim without verified external guarantee. (40)
- **C-MUSTNOT-86:** Candidate schemas, fixtures and historical CI do not create a frozen cross-Owner contract. (02, 59)
- **C-MUSTNOT-87:** Do not present unmeasured runtime thresholds or performance guarantees as verified constants.
- **C-MUSTNOT-88:** Do not weaken authorization, Forget, canonical-data or trust invariants for latency, caching or Provider compatibility.

## 3. Evidence, status and limitations

**Evidence layer:** PROPOSED; repository presence is REPOSITORY_OBSERVED only.
**Implementation:** NOT ESTABLISHED.
**Cross-Owner acceptance:** OPEN / NOT ESTABLISHED.
**Wire freeze:** NOT FROZEN.

The controlling architecture reference is `13-engineering-decisions/architecture-freeze-v3-contract.md`. It is referenced, not reproduced here.

This document cannot prove:
- Provider execution or production deployment.
- Cross-Owner approval or wire freeze.
- I authorization or privacy approval.
- D lifecycle/Forget completion.
- Storage durable Commit.
- G Applied.
- Runtime, security, performance or conformance test results.

**Decision Owner:** C for C-owned integration requirements. A, B, D, E, F, G, H, I and Storage retain their respective decisions as mapped in §1.

## 4. 完整中文版本

**文档 ID：** TECH-REALITY-001-C-CANONICAL
**Owner：** C — Agent 集成。C 负责 Agent/Agent Runtime 集成、推理 Request/Attempt 语义、Provider 交接与响应观察、C 边界内的 Provider 结果证据、Tool 集成与副作用观察、跨阶段关联及 C 自身的失败/恢复语义。
**状态：** C 所有的语义要求提案；尚未完成跨 Owner Wire 冻结。
**证据层：** PROPOSED；仅文档存在这一事实为 REPOSITORY_OBSERVED。
**规范范围：** Agent 集成、推理 Request/Attempt、Provider 交接、Tool 证据及遥测关联。
**架构依据：** `13-engineering-decisions/architecture-freeze-v3-contract.md`。

本文件是 C 所有的规范性提案，不批准跨 Owner 接口、Schema、Wire 格式、持久化、授权策略或部署决策；本文件不修改或批准历史/候选协议。A 负责系统集成与部署；B 负责类型化领域含义及规范领域语义；D 负责规范生命周期与 Forget；E 负责派生记忆生产；F 负责检索与激活；G 负责 ContextVersion 与 Applied；H 负责 BMCP Schema、Wire Contract 与 ACK；I 负责身份、认证、授权、信任与隐私；Storage 负责持久化 Commit 与存储。C 必须尊重上述 Owner 的裁决，不得接管其权威。

### 规范条款（逐条对应英文编号）

- **C-MUSTNOT-01：** C 不得重新定义其他 Owner 的职责。
- **C-MUSTNOT-02：** C 不得仅凭 Schema、Fixture、分支快照、讨论或成功实验声称获得其他 Owner 的批准。
- **C-MUSTNOT-03：** C 不得绕过已批准的架构依赖或集成路径。
- **C-MUSTNOT-04：** Agent 集成不得直接访问 SQLite。
- **C-MUSTNOT-05：** C 不得引入独立的规范存储或替代 Forget 权威。
- **C-MUST-01：** Agent、Agent Runtime、Model、Provider、Tool、Session、Principal、Inference Request、Inference Attempt、Operation、Provider Response、Tool Execution、Brain Candidate、Canonical Commit、ContextVersion 与 G Applied 必须保持为不同概念。
- **C-MUSTNOT-06：** 不得将上述概念合并为一个通用执行状态或身份。
- **C-MUSTNOT-07：** 不得以 Trace ID 替代 Correlation ID、Request ID、Attempt ID、Operation ID、Session ID、Principal ID、Tool Execution ID、Provider request ID 或 Idempotency Key。
- **C-MUST-02：** 每个标识符必须保留其来源权威及作用域。
- **C-MUST-03：** 仅可通过经批准且由 I 控制的认证与授权边界使用已认证 Principal 身份。
- **C-MUSTNOT-08：** Agent 提供的身份字段不能证明 Principal 已通过认证。
- **C-MUSTNOT-09：** 不得根据 Provider 输出、Tool 参数、Session 元数据或客户端控制的上下文创建、提升或静默替换 Principal 权威。
- **C-MUST-04：** 每个 C 所有的逻辑推理 Request 必须具有稳定的 Request 身份。
- **C-MUST-05：** Request 身份必须将逻辑请求与各次执行 Attempt 区分开。
- **C-MUST-06：** 每次执行 Attempt 必须具有独立且稳定的身份。
- **C-MUST-07：** 每个 Attempt 必须关联其父 Request。
- **C-MUST-08：** 每个 Attempt 必须保留适用的 Provider 身份、提交边界、幂等作用域及可观察生命周期证据。
- **C-MUST-09：** 必须为每个由 C 控制的操作定义幂等作用域。
- **C-MUSTNOT-10：** 载荷相同本身不能证明幂等。
- **C-MUSTNOT-11：** 不得假定 Provider request 标识符全局唯一，或可与 C 的 Attempt 身份互换。
- **C-MUSTNOT-12：** 不得仅因 ACK 丢失或发生超时就创建新的 Attempt。
- **C-MUST-10：** 若交接可能已经发生，必须先协调既有 Attempt 及适用的 Provider 幂等证据，再决定是否允许另建 Attempt。
- **C-MUST-11：** 必须分别保留以下观察：Request 创建、Attempt 创建、Request 转换、提交准备、Provider 交接、Provider 执行观察、响应接收、响应解析、响应验证、Tool 调用、Tool 结果、Brain Candidate 提交、外部规范 Commit 决策，以及外部 ContextVersion/Applied 决策。
- **C-MUSTNOT-13：** 不得将上述阶段折叠为单一成功指标。
- **C-MUSTNOT-14：** 传输交接或 Provider 接受不证明推理执行已经完成。
- **C-MUSTNOT-15：** Provider ACK 不证明已生成可用响应。
- **C-MUSTNOT-16：** 收到响应不证明验证已通过。
- **C-MUSTNOT-17：** 响应解析成功不证明下游操作成功。
- **C-SHOULD-01：** 在不改变含义的前提下，保留可用且相关的 Provider 原生响应元数据。
- **C-MUST-12：** Provider 元数据缺失时，必须区分 Unavailable、Not Reported、Unknown 与 Not Applicable。
- **C-MUSTNOT-18：** 不得静默合成缺失的 Provider 事实。
- **C-MUST-13：** C 所有的最终 Request 证据必须绑定所有适用转换完成后的实际不可变 Request。
- **C-MUST-14：** 最终 Request 证据必须标识实际提交边界，不得绑定更早的草稿或逻辑 Request。
- **C-MUSTNOT-19–25：** 不得修改历史/候选 `CSubmitOutcome 1.0.1` 或 H Unified `1.2.15` Schema，不得批准其字段、变更其签名或 Wire 版本、声称跨 Owner 接受或生产部署，也不得仅凭 Schema 存在推断 H/I 注册已经完成。
- **C-MUSTNOT-26：** 不得仅因 Model 或 Provider 返回内容，就将 Model 输出提升为 Verified Claim、Canonical Memory 或权威领域事实。
- **C-MUST-15：** 必须保留证据来源链及其发起权威。
- **C-MUSTNOT-27：** 不得伪造外部授权、Verified Read、Commit 或 Applied 证据。
- **C-MUSTNOT-28：** Agent 声明、Provider 签名、Tool 响应、Trace 或普通应用日志均不得替代负责该决策的权威。
- **C-MUSTNOT-29：** 授权成功不等于内容可信（Content Trust）。
- **C-MUST-16：** 必须在 Agent、Provider、Tool、压缩、投影及上下文转换期间保留适用的信任与 Taint 信息。
- **C-MUSTNOT-30：** 不得静默移除、降低或替换既有 Taint 状态。
- **C-MUST-17：** 必须保留内容与适用来源/信任元数据之间的关联。
- **C-MUSTNOT-31：** 解析、序列化、压缩、缓存或 Provider 交接均不会使内容自动可信。
- **C-MUST-18：** 必须遵守外部 Forget、生命周期失效及授权撤销决定。
- **C-MUSTNOT-32：** 适用失效生效后，不得继续使用过期 Context 或 Memory 引用。
- **C-MUSTNOT-33：** 不得创建独立 Forget 实现或自行裁定权威生命周期状态。
- **C-MUST-19：** Tool 身份必须与 Agent、Provider、Principal 和 Session 身份保持区分。
- **C-MUSTNOT-34：** 不得从 Tool 注册、可见性、Agent 配置或先前成功调用推断授权。
- **C-MUST-20：** Tool 调用必须遵守经批准且由 I 控制的认证与授权边界。
- **C-MUSTNOT-35：** 客户端提供的 `principal_id`、namespace 或等效身份参数不能作为已认证调用方证据。
- **C-MUST-21：** 必须使用经批准的 Tool Catalog 与 Dispatch 语义。
- **C-MUSTNOT-36：** 不得为 BMCP 注册或授权引入独立且相竞争的 Catalog。
- **C-MUST-22：** 必须区分调用请求、授权、Dispatch、执行观察、副作用观察、结果 ACK 及结果协调。
- **C-MUSTNOT-37：** Tool 成功响应不证明实际外部副作用已发生，也不证明规范 Memory 操作成功。
- **C-MUSTNOT-38：** 取消不等于回滚。
- **C-MUST-23：** 当取消与 Dispatch、执行或外部副作用发生竞争时，必须保留不确定性。
- **C-MUSTNOT-39：** 不得盲目重试非幂等副作用。
- **C-MUST-24：** 副作用结果不明确时，必须先协调执行证据与幂等作用域，再发起另一操作。
- **C-MUSTNOT-40：** 没有明确且已验证的外部保证时，不得声称 Tool 执行 exactly-once。
- **C-MUST-25：** 必须遵守 Phase 1 BMCP 只读限制。
- **C-MUSTNOT-41：** 不得通过 Phase 1 注册、Dispatch、配置或回退路径暴露或启用 Phase 2 BMCP 写入。
- **C-MUST-26：** 当证据无法确定是否跨越某边界时，必须保留 UNKNOWN 或等效不确定状态。
- **C-MUSTNOT-42：** 仅有超时、连接重置、ACK 丢失、进程中断或响应缺失，不能证明操作从未被调用。
- **C-MUST-27：** Provider 交接不明确时，必须保留原 Attempt 并先协调其证据，之后才可创建替代 Attempt。
- **C-MUST-28：** 迟到结果必须关联回原始 Request 与 Attempt。
- **C-MUSTNOT-43：** 不得用迟到响应静默覆盖先前观察。
- **C-MUST-29：** 必须保留相互矛盾的观察以供协调。
- **C-MUSTNOT-44：** 重复收到结果不意味着发生了多个独立成功的业务操作。
- **C-MUST-30：** 必须保留适用的幂等与协调上下文。
- **C-MUST-31：** 必须明确表示部分完成及不确定的副作用。
- **C-MUSTNOT-45：** 不得通过通用状态将部分执行转换为完全成功。
- **C-MUSTNOT-46：** 不得假定授权、生命周期检查、修订版本或 Lease 在 Commit 时仍然有效。
- **C-MUST-32：** C 提交 Candidate 或写操作时，适用且具权威性的 Runtime 与生命周期边界必须执行所需的当前状态验证。
- **C-MUSTNOT-47：** 不得实现并行的 Commit 权威。
- **C-MUST-33：** 必须保留 V3 §3.6 #2185 批准的时间及排序区别。
- **C-MUSTNOT-48：** 不得混淆 Event Time、Recorded Time 与 Logical Commit Order。
- **C-MUSTNOT-49：** 不得仅根据墙上时钟时间戳推断规范顺序。
- **C-MUSTNOT-50：** 不得以 Provider 响应时间替代规范 Commit 顺序。
- **C-MUST-34：** 在适用时必须保留来源时区及不确定性信息。
- **C-MUSTNOT-51：** 不得静默将完整双时态语义引入 Phase 1 要求，也不得声称 Phase 2 已实现。
- **C-MUST-35：** 必须保留 Trace、Correlation、Request、Attempt、Operation、Session 与 Principal 标识符各自不同的含义。
- **C-MUSTNOT-52：** 不得仅因标识符通过同一遥测上下文传播就相互替代。
- **C-MUST-36：** 普通遥测必须尽量减少敏感内容。
- **C-MUSTNOT-53：** 不得假定 Prompt、Model 输出、Tool 载荷、Memory 内容或 Principal 属性可不受限制地记录。
- **C-MUSTNOT-54：** 普通日志、指标和分布式 Trace 不是不可变审计证明。
- **C-MUSTNOT-55：** 除非 I 明确批准该用途，否则不得声称可观察性后端提供 I 控制的审计保证。
- **C-MUST-37：** 必须遵守 I 所有的隐私及数据保留要求。
- **C-MUSTNOT-56：** C 不得自行确定保留期限、导出权限、身份披露规则或生产审计保证。
- **C-MUST-38：** 适用的 I 决策不可用时，必须保留 OPEN 状态。
- **C-MUSTNOT-57：** 适用的 I 决策不可用时，不得声称已获批准。
- **C-MUST-39：** 必须保留外部 Contract 的版本及接受状态。
- **C-MUSTNOT-58：** 不得静默重新解释 H Schema、B 领域类型、I 授权制品、D 生命周期 Contract、G Applied Contract 或 Storage 持久化 Contract。
- **C-MUSTNOT-59：** 本地测试、Schema Validator、Mock Callback、分支 CI 或研究审查均不能单独证明跨 Owner 接受。
- **C-MUST-40：** 影响其他 Owner 字段、语义、接受条件或兼容性的变更必须经过该 Owner 审查。
- **C-MUST-41：** 规范性变更必须标明适用的后继版本，并将前一版本保留为历史证据。
- **C-MUSTNOT-60：** C 不得单方面解决其他 Owner 的冲突。
- **C-MUST-42：** PROPOSED、OWNER REVIEW PENDING、OWNER ACCEPTED、IMPLEMENTED、TESTED、VERIFIED 与 FROZEN 必须保持为不同状态。
- **C-MUSTNOT-61：** 不得仅凭文档完整程度推断状态。
- **C-MUSTNOT-62：** 测试计划不是测试结果。
- **C-MUSTNOT-63：** 本地测试不是跨 Owner 接受。
- **C-MUSTNOT-64：** 分支 CI 不是生产部署证据。
- **C-MUSTNOT-65：** Provider 或 Tool 响应成功不等于规范 Memory 成功。
- **C-MUSTNOT-66：** C 的任何文档均不得声明 G Applied。
- **C-MUSTNOT-67：** 不得声称拥有 B、D、E、F、G、H、I、Storage 或 A 的权威（对应 01–02）。
- **C-MUSTNOT-68：** 不得建立竞争性的规范 Memory 或生命周期权威（对应 05、33）。
- **C-MUSTNOT-69：** 不得直接访问 SQLite（对应 04）。
- **C-MUSTNOT-70：** 不得由 Agent 控制已认证的 Principal 身份（对应 08）。
- **C-MUSTNOT-71：** Tool 能力或可见性不等于授权（对应 34）。
- **C-MUSTNOT-72：** 不得经由 Phase 1 执行 Phase 2 BMCP 写入（对应 41）。
- **C-MUSTNOT-73：** Provider 交接不等于推理完成（对应 14）。
- **C-MUSTNOT-74：** HTTP、Provider、解析或 Tool 成功不等于规范操作成功（对应 37、65）。
- **C-MUSTNOT-75：** 不得仅凭超时或 ACK 丢失声称 `NOT_INVOKED`（对应 42）。
- **C-MUSTNOT-76：** 不得盲目重试非幂等副作用（对应 39）。
- **C-MUSTNOT-77：** 不得直接将 Model 输出提升为 Verified Claim 或 Canonical Memory（对应 26）。
- **C-MUSTNOT-78：** Verified Read 不等于 Content Trust（对应 29）。
- **C-MUSTNOT-79：** 不得丢弃或降低适用的 Taint（对应 30）。
- **C-MUSTNOT-80：** 不得重新使用已失效的 Context 或 Memory 引用（对应 32）。
- **C-MUSTNOT-81：** C 的观察不能证明 Commit 或 G Applied（对应 27、66）。
- **C-MUSTNOT-82：** 不得互换 Trace、Correlation、Request、Attempt、Operation、Session 或 Principal 标识符（对应 07、52）。
- **C-MUSTNOT-83：** 普通遥测不是不可变审计证明（对应 54）。
- **C-MUSTNOT-84：** 不得编造 Provider 元数据、执行、授权、Commit 或验证事实（对应 18、27–28）。
- **C-MUSTNOT-85：** 没有经验证的外部保证时，不得声称 exactly-once（对应 40）。
- **C-MUSTNOT-86：** 候选 Schema、Fixture 与历史 CI 不会形成冻结的跨 Owner Contract（对应 02、59）。
- **C-MUSTNOT-87：** 不得将尚未测量的运行时阈值或性能保证表述为已验证常量。
- **C-MUSTNOT-88：** 不得为了延迟、缓存或 Provider 兼容性而削弱授权、Forget、规范数据或信任不变量。

**证据、状态与限制：** 实现状态为 NOT ESTABLISHED；跨 Owner 接受为 OPEN / NOT ESTABLISHED；Wire 状态为 NOT FROZEN。该文件只能证明提案及其仓库存在，不能证明 Provider 执行、生产部署、跨 Owner 批准、I 授权/隐私批准、D 生命周期/Forget 完成、Storage 持久化 Commit、G Applied 或任何运行时/安全/性能/一致性测试结果。C 仅对 C 所有的集成要求负责；A、B、D、E、F、G、H、I 与 Storage 保留 §1 所列各自决策权。

## 5. Removed clauses

| Clause ID | Reason |
|---|---|
| None | No numbered normative clause removed. Duplicate explanatory prose only. |

## 6. Change log

M12 documentation convergence: PR #2888 / AID-2027-042. Detailed authoring and session evidence: `14-ai-development/work-items/AID-2027-042/session-evidence.md`.
