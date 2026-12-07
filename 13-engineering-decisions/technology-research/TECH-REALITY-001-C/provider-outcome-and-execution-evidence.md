# Provider Outcome and Execution Evidence / Provider Outcome 与执行证据

**Owner:** C — Agent Integration
**Status:** C-owned integration requirements proposal; NOT CROSS-OWNER WIRE-FROZEN; not implementation approval or production deployment evidence.
**Evidence layer:** PROPOSED; HISTORICAL_ONLY for H 1.2.15 historical evidence; NOT YET MEASURED for outstanding runtime validation.
**Scope:** Independently observable stages and evidence for Agent, Provider, Tool, Memory Brain and G Applied.

## 1. Purpose and authority

C owns Agent/Provider integration, Request/Attempt correlation, handoff classification and integration-boundary evidence.

| Owner | Decision authority |
|---|---|
| A | System integration and deployment |
| B | Typed domain meaning and epistemic distinctions |
| C | Agent/Provider integration and handoff evidence |
| D | Canonical lifecycle and Forget |
| E | Derived-memory production |
| G | ContextVersion and Applied predicate |
| H | BMCP schemas, wire protocol and ACK |
| I | Identity, authorization, trust and privacy |
| Storage | Durable commit and visibility |

A C-owned observation cannot establish an outcome owned by another authority. Provider response cannot establish Brain Commit or G Applied.

## 2. Nine independently decidable stages

The lifecycle is:

`Request → Attempt → Handoff → Provider Execution → Output Receipt → Validation → Tool Execution → Brain Commit → G Applied`

| Stage | Evidence and completion boundary | Owner |
|---|---|---|
| Request | Logical caller intent and scope; identity independent of Provider invocation | Owning request authority / C integration |
| Attempt | One separately identifiable execution effort, immutable identity and parent Request | C/runtime |
| Handoff | Exact immutable final request crosses C's egress boundary; acceptance is not execution | C |
| Provider Execution | Provider-side execution lifecycle based on authoritative Provider/runtime evidence | Provider/H |
| Output Receipt | Bytes, structured output or stream arrive at receiving boundary; partial/missing/complete distinguished | Receiving integration |
| Validation | Exact output reference/digest, scope, rules, validator and result | Declared validator/domain Owner |
| Tool Execution | Separately authorized invocation, execution and side-effect evidence | I for authorization; Tool runtime for execution |
| Brain Commit | Canonical decision and durable state transition | Brain/D/I/Storage authorities |
| G Applied | Applied predicate for relevant ContextVersion or inclusion boundary | G |

A stage's absence must not be inferred from missing telemetry. The nine stages MUST NOT be collapsed into a generic success, completed or failed state.

### 2.1 Evidence states

Handoff vocabulary:
- `HANDOFF_ACCEPTED`: handoff accepted only.
- `NOT_INVOKED`: affirmative evidence establishes the Attempt did not cross Provider egress.
- `UNKNOWN`: boundary crossing or authoritative outcome cannot be established.
- `IN_DOUBT`: handoff or side effect may have occurred, but authoritative outcome is unavailable; preserve until reconciled and suppress unsafe new Attempts.

Provider execution evidence:
- `EXECUTION_NOT_REPORTED`
- `EXECUTION_STARTED`
- `EXECUTION_RUNNING`
- `EXECUTION_COMPLETED`
- `EXECUTION_FAILED`
- `EXECUTION_CANCELLED`
- `EXECUTION_UNKNOWN`

Output receipt distinguishes `OUTPUT_COMPLETE`, `OUTPUT_PARTIAL`, `OUTPUT_MISSING`, `OUTPUT_INVALID_FRAMING` and `OUTPUT_NOT_REPORTED`.

Tool outcomes distinguish `TOOL_NOT_INVOKED`, `TOOL_AUTHORIZATION_DENIED`, `TOOL_EXECUTION_STARTED`, `TOOL_EXECUTION_SUCCEEDED`, `TOOL_EXECUTION_FAILED`, `TOOL_EXECUTION_UNKNOWN`, `TOOL_EXECUTION_IN_DOUBT` and `TOOL_EXECUTION_CANCELLED`.

Missing metadata retains `UNAVAILABLE`, `NOT_REPORTED`, `UNKNOWN` or `NOT_APPLICABLE`; never substitute fabricated IDs, timestamps, zero or empty values.

### 2.2 Commit and concurrency boundary

All CAS, Lease, version, fencing, lifecycle, authorization and other authoritative preconditions MUST be revalidated at the actual commit boundary.

A preparation-time check alone is insufficient where concurrent writers, lease expiry, revocation, Forget, policy changes, retry or recovery can change state before Commit.

If atomic revalidation is unavailable, the write path MUST use an Owner-approved serialization or fencing mechanism with equivalent guarantee. A failed or stale precondition prevents Commit; retry requires fresh authoritative decisions.

`PREPARED`, `ACCEPTED`, `QUEUED` or `VALIDATED` is not `COMMITTED`. Only authoritative durable commit evidence establishes Commit. Only G-owned evidence establishes Applied.

## 3. Cross-stage evidence and identity

| Reference | Authority |
|---|---|
| RequestId / RequestRef | Owning request authority |
| AttemptId / AttemptRef | C/runtime |
| ProviderRef / ModelRef | Integration configuration |
| ProviderOperationRef | Provider, if available |
| HandoffEvidenceRef | C |
| OutputRef / OutputDigest | Receiving boundary |
| ValidationRef | Declared validator/Owner |
| ToolInvocationId | Tool runtime |
| OperationId | Brain/D |
| CommitRef | Storage/Brain |
| ContextVersion / AppliedEvidenceRef | G |
| TraceId / CorrelationRef | Instrumentation/agreed contract |

These identifiers are distinct: Request, Attempt, Operation, Provider operation, Tool invocation, Trace, Correlation, idempotency key and Principal cannot substitute for one another.

A minimum evidence record retains applicable event/stage identity, parent reference, source authority, source event time, recorded time, immutable payload reference/digest, explicit uncertainty, schema/validator/policy version, authorization/lifecycle/fence/commit references, retry lineage, idempotency scope and reconciliation references.

## 4. Retry, idempotency and reconciliation

Retry is a new execution decision, not an automatic consequence of timeout.

Before retry, consider:
1. Authoritative current Attempt state.
2. Whether the prior handoff crossed egress.
3. Provider idempotency and lookup guarantees.
4. Possible external side effects.
5. Current I authorization.
6. Current D lifecycle/Forget restrictions.
7. Current request, policy and lease/fence conditions.

If handoff may have occurred, reconcile the same Attempt and Provider idempotency key before creating another Attempt. If the Provider cannot authoritatively identify or reconcile the operation, preserve `IN_DOUBT`; do not claim exactly-once execution.

Provider, Brain and Tool idempotency are separate scopes and authorities. Late results are appended as immutable observations. Conflicting results are both preserved for reconciliation; last-write-wins is not an acceptable evidence policy.

Cancellation is a request to stop. It does not prove Provider execution stopped, Tool side effects rolled back or Brain operation was cancelled before Commit.

## 5. Historical evidence and current status

H Unified `1.2.15` validator/CI material is **HISTORICAL_ONLY**.

It does not establish:
- Current production deployment or H wire freeze.
- Joint C/H acceptance.
- Production issuer authentication or key registration/custody.
- Live gateway enforcement.
- Production replay/anti-rollback guarantees.
- Deployed I/D/Storage integration.
- End-to-end Provider-to-Brain-to-G Applied completion.

Current H 1.2.15 deployment and cross-Owner acceptance: **NOT YET MEASURED**.

## 6. Normative requirements

The following are C-owned integration proposals. They do not independently freeze another Owner's schema, wire contract, authorization, lifecycle or implementation.

### MUST

- **TR1C-POE-MUST-01:** Nine lifecycle stages remain independently identifiable and decidable.
- **TR1C-POE-MUST-02:** Request has logical identity independent of Attempts and Provider operations.
- **TR1C-POE-MUST-03:** Each Attempt has immutable identity, parent Request reference and outcome evidence.
- **TR1C-POE-MUST-04:** Handoff classification uses C-owned egress evidence, not downstream output or timeout alone.
- **TR1C-POE-MUST-05:** `HANDOFF_ACCEPTED` means handoff acceptance only, not Inference Completed.
- **TR1C-POE-MUST-06:** Provider Execution is recorded separately from Handoff, with explicit unknown/not-reported states.
- **TR1C-POE-MUST-07:** Output Receipt is separate from Provider Execution and preserves partial, missing and complete distinctions.
- **TR1C-POE-MUST-08:** Validation binds exact received output reference/digest and identifies scope, rules and result.
- **TR1C-POE-MUST-09:** Tool authorization, invocation, execution and side-effect outcome are independently identified and evidenced.
- **TR1C-POE-MUST-10:** Brain Commit requires relevant canonical authority and durable commit evidence.
- **TR1C-POE-MUST-11:** G Applied requires G-owned evidence and remains distinct from Brain Commit.
- **TR1C-POE-MUST-12:** Stage transitions and late/duplicate observations preserve immutable provenance and source/recorded timestamps.
- **TR1C-POE-MUST-13:** Missing Provider/runtime metadata uses explicit `UNAVAILABLE`, `NOT_REPORTED`, `UNKNOWN` or `NOT_APPLICABLE`.
- **TR1C-POE-MUST-14:** Ambiguous handoff is reconciled against the same Attempt and Provider idempotency identity before another Attempt.
- **TR1C-POE-MUST-15:** Provider, Brain and Tool idempotency remain separate scopes and authorities.
- **TR1C-POE-MUST-16:** Late/duplicate outcomes are appended; conflicting outcomes remain for reconciliation.
- **TR1C-POE-MUST-17:** Every authoritative CAS, Lease, fence, version, lifecycle and authorization precondition is revalidated at actual Commit.
- **TR1C-POE-MUST-18:** If atomic Commit-boundary revalidation is unavailable, use Owner-approved serialization/fencing with equivalent guarantee.
- **TR1C-POE-MUST-19:** Failed/stale Commit precondition prevents Commit; retry obtains fresh authoritative decisions.
- **TR1C-POE-MUST-20:** C reports integration evidence but does not declare B domain truth, D lifecycle acceptance, Storage Commit or G Applied.
- **TR1C-POE-MUST-21:** Historical H 1.2.15 validator/CI results remain bounded historical evidence, not current production or trust proof.
- **TR1C-POE-MUST-22:** Cancellation is recorded as request/outcome, not proof of stopped execution or rolled-back side effects.
- **TR1C-POE-MUST-23:** User-visible delivery remains distinct from Provider execution, receipt, validation, Tool execution, Brain Commit and G Applied.

### MUST NOT

- **TR1C-POE-MUSTNOT-01:** Do not merge adjacent lifecycle stages into one success/failure status.
- **TR1C-POE-MUSTNOT-02:** Do not equate HTTP success, Provider acceptance/execution, receipt or parse success with canonical operation success.
- **TR1C-POE-MUSTNOT-03:** Do not infer `NOT_INVOKED` or `HANDOFF_REJECTED` from timeout, lost ACK, socket closure, crash, empty queue or lookup outage alone.
- **TR1C-POE-MUSTNOT-04:** A write cannot rely solely on preparation-time CAS, Lease, authorization, lifecycle or fence checks if they can change before Commit.
- **TR1C-POE-MUSTNOT-05:** Do not overwrite prior outcome evidence with late, duplicate or conflicting results.
- **TR1C-POE-MUSTNOT-06:** Historical H 1.2.15 test evidence is not proof of current production deployment, trust registration or end-to-end Applied behavior.

## 7. OPEN validation status

| Area | Status |
|---|---|
| Nine-stage semantic separation | C-owned proposal |
| Handoff vocabulary | Historical C proposal; current joint binding OPEN |
| Provider execution lifecycle support | NOT YET MEASURED |
| Output receipt completeness | NOT YET MEASURED |
| Independent validation implementation | NOT YET MEASURED |
| Tool authorization/side-effect integration | Cross-Owner implementation NOT YET MEASURED |
| Commit-boundary CAS/Lease/fence revalidation | Deployed path NOT YET MEASURED |
| G Applied evidence continuity | NOT YET MEASURED |
| H 1.2.15 production deployment | NOT YET MEASURED; historical evidence only |

## 8. 完整中文版本

**Owner：** C — Agent/Provider 集成、Request/Attempt 关联、交接分类与集成边界证据。
**状态：** C 所有的集成要求提案；NOT CROSS-OWNER WIRE-FROZEN；不是实现批准或生产部署证据。
**证据层：** PROPOSED；H 1.2.15 历史证据为 HISTORICAL_ONLY；尚待运行时验证事项为 NOT YET MEASURED。
**范围：** Agent、Provider、Tool、Memory Brain 与 G Applied 的独立可观察阶段及证据。

C 负责 Agent/Provider 集成、Request/Attempt 关联、交接分类及集成边界证据。A 负责系统集成/部署；B 负责类型化领域含义与认识论区分；C 负责 Agent/Provider 集成与交接证据；D 负责规范生命周期与 Forget；E 负责派生记忆生产；G 负责 ContextVersion 与 Applied 判定；H 负责 BMCP Schema、Wire Protocol 与 ACK；I 负责身份、授权、信任与隐私；Storage 负责持久 Commit 与可见性。C 所有的观察不能确立其他权威所有的结果；Provider 响应不能确立 Brain Commit 或 G Applied。

### 九个可独立判定的阶段

生命周期为：`Request → Attempt → Handoff → Provider Execution → Output Receipt → Validation → Tool Execution → Brain Commit → G Applied`。Request 是逻辑调用方意图/作用域，由 Request 权威及 C 集成负责；Attempt 是具有不可变身份、父 Request 的单次独立执行努力，由 C/Runtime 负责；Handoff 是精确不可变最终 Request 跨越 C Egress 边界，接受不等于执行，由 C 负责；Provider Execution 依据权威 Provider/Runtime 证据记录，由 Provider/H 负责；Output Receipt 在接收边界记录字节、结构化输出或 Stream，并区分部分/缺失/完整，由接收集成负责；Validation 绑定精确输出引用/Digest、作用域、规则、验证器和结果，由声明的 Validator/领域 Owner 负责；Tool Execution 分别记录授权调用、执行和副作用证据，I 负责授权、Tool Runtime 负责执行；Brain Commit 由 Brain/D/I/Storage 权威负责；G Applied 由 G 提供相关 ContextVersion 或包含边界的 Applied 证据。

不得从遥测缺失推断某阶段未发生；九个阶段不得折叠成通用成功、完成或失败状态。交接状态包括 `HANDOFF_ACCEPTED`（仅表示交接接受）、`NOT_INVOKED`（有肯定证据证明 Attempt 未跨越 Provider Egress）、`UNKNOWN`（无法确定是否跨界或权威结果）和 `IN_DOUBT`（交接或副作用可能发生但权威结果不可用，必须保留直至协调，并抑制不安全的新 Attempt）。Provider 执行证据分别记录 `EXECUTION_NOT_REPORTED`、`EXECUTION_STARTED`、`EXECUTION_RUNNING`、`EXECUTION_COMPLETED`、`EXECUTION_FAILED`、`EXECUTION_CANCELLED`、`EXECUTION_UNKNOWN`。Output Receipt 区分 `OUTPUT_COMPLETE`、`OUTPUT_PARTIAL`、`OUTPUT_MISSING`、`OUTPUT_INVALID_FRAMING` 与 `OUTPUT_NOT_REPORTED`。Tool 结果区分 `TOOL_NOT_INVOKED`、`TOOL_AUTHORIZATION_DENIED`、`TOOL_EXECUTION_STARTED`、`TOOL_EXECUTION_SUCCEEDED`、`TOOL_EXECUTION_FAILED`、`TOOL_EXECUTION_UNKNOWN`、`TOOL_EXECUTION_IN_DOUBT` 与 `TOOL_EXECUTION_CANCELLED`。缺失元数据必须保留 `UNAVAILABLE`、`NOT_REPORTED`、`UNKNOWN` 或 `NOT_APPLICABLE`，不得伪造 ID、时间戳、零值或空值。

所有 CAS、Lease、Version、Fence、Lifecycle、Authorization 及其他权威前置条件都必须在实际 Commit 边界重新验证。仅在准备阶段检查不够，因为并发写入、Lease 过期、撤销、Forget、政策变更、Retry 或 Recovery 都可能在 Commit 前改变状态。若无法原子重新验证，写路径必须使用 Owner 批准且提供等效保证的序列化或 Fence 机制。前置条件失败或过期必须阻止 Commit；Retry 必须取得新的权威决策。`PREPARED`、`ACCEPTED`、`QUEUED` 或 `VALIDATED` 不等于 `COMMITTED`；只有权威持久 Commit 证据才能确立 Commit，只有 G 所有的证据才能确立 Applied。

### 跨阶段证据、Retry 与协调

RequestId/RequestRef 由 Request 权威负责；AttemptId/AttemptRef 由 C/Runtime 负责；ProviderRef/ModelRef 来自集成配置；ProviderOperationRef（若有）由 Provider 签发；HandoffEvidenceRef 由 C 负责；OutputRef/OutputDigest 来自接收边界；ValidationRef 来自声明的 Validator/Owner；ToolInvocationId 来自 Tool Runtime；OperationId 由 Brain/D 负责；CommitRef 来自 Storage/Brain；ContextVersion/AppliedEvidenceRef 由 G 负责；TraceId/CorrelationRef 来自埋点/约定 Contract。Request、Attempt、Operation、Provider Operation、Tool Invocation、Trace、Correlation、Idempotency Key 与 Principal 标识符相互独立，不得替代。最小证据记录必须保留适用事件/阶段身份、父引用、来源权威、源事件时间、记录时间、不可变载荷引用/Digest、明确不确定性、Schema/Validator/Policy 版本、授权/生命周期/Fence/Commit 引用、Retry 关联、幂等作用域及协调引用。

Retry 是新的执行决策，不是超时的自动结果。Retry 前必须考虑当前权威 Attempt 状态、先前 Handoff 是否跨越 Egress、Provider 幂等与查询保证、潜在外部副作用、当前 I 授权、当前 D 生命周期/Forget 限制，以及当前 Request/Policy/Lease/Fence 条件。若 Handoff 可能发生，必须使用同一 Attempt 和 Provider Idempotency Key 先协调；Provider 无法权威识别或协调操作时，保留 `IN_DOUBT`，不得声称 exactly-once。Provider、Brain 与 Tool 幂等属于不同作用域及权威。迟到结果作为不可变观察追加；冲突结果必须同时保留以供协调，Last-Write-Wins 不是可接受的证据政策。Cancellation 是停止请求，不证明 Provider 停止执行、Tool 副作用回滚，或 Brain 操作在 Commit 前取消。

H Unified `1.2.15` Validator/CI 材料为 **HISTORICAL_ONLY**，不能证明当前生产部署或 H Wire Freeze、C/H 联合接受、生产 Issuer 认证/Key 注册与托管、Gateway 实时强制、生产 Replay/防回滚保证、已部署 I/D/Storage 集成，或 Provider→Brain→G Applied 端到端完成。当前 H 1.2.15 部署与跨 Owner 接受为 **NOT YET MEASURED**。

### 规范要求 — MUST

- **TR1C-POE-MUST-01：** 九个生命周期阶段必须保持可独立识别和判定。
- **TR1C-POE-MUST-02：** Request 必须具有独立于 Attempt 和 Provider Operation 的逻辑身份。
- **TR1C-POE-MUST-03：** 每个 Attempt 必须具有不可变身份、父 Request 引用及结果证据。
- **TR1C-POE-MUST-04：** Handoff 分类必须使用 C 所有的 Egress 证据，不得仅凭下游输出或 Timeout 判定。
- **TR1C-POE-MUST-05：** `HANDOFF_ACCEPTED` 仅表示 Handoff 被接受，不表示 Inference Completed。
- **TR1C-POE-MUST-06：** Provider Execution 必须与 Handoff 分开记录，并明确表示 Unknown/Not Reported 状态。
- **TR1C-POE-MUST-07：** Output Receipt 必须与 Provider Execution 分开，并保留部分、缺失及完整的区别。
- **TR1C-POE-MUST-08：** Validation 必须绑定精确收到的输出引用/Digest，并标明作用域、规则和结果。
- **TR1C-POE-MUST-09：** Tool 授权、调用、执行及副作用结果必须分别标识并提供证据。
- **TR1C-POE-MUST-10：** Brain Commit 必须具有相关规范权威和持久 Commit 证据。
- **TR1C-POE-MUST-11：** G Applied 必须具有 G 所有的证据，并与 Brain Commit 保持区分。
- **TR1C-POE-MUST-12：** 阶段转换及迟到/重复观察必须保留不可变来源链和源时间/记录时间戳。
- **TR1C-POE-MUST-13：** 缺失的 Provider/Runtime 元数据必须明确使用 `UNAVAILABLE`、`NOT_REPORTED`、`UNKNOWN` 或 `NOT_APPLICABLE`。
- **TR1C-POE-MUST-14：** 创建另一个 Attempt 前，必须针对同一 Attempt 和 Provider 幂等身份协调不明确的 Handoff。
- **TR1C-POE-MUST-15：** Provider、Brain 与 Tool 幂等必须保持不同作用域及权威。
- **TR1C-POE-MUST-16：** 迟到/重复结果必须追加；冲突结果必须保留以供协调。
- **TR1C-POE-MUST-17：** 每项权威 CAS、Lease、Fence、Version、Lifecycle 与 Authorization 前置条件都必须在实际 Commit 时重新验证。
- **TR1C-POE-MUST-18：** 若无法在 Commit 边界原子重新验证，必须使用 Owner 批准且提供等效保证的序列化/Fence 机制。
- **TR1C-POE-MUST-19：** Commit 前置条件失败或过期必须阻止 Commit；Retry 必须取得新的权威决策。
- **TR1C-POE-MUST-20：** C 报告集成证据，但不得声明 B 领域事实、D 生命周期接受、Storage Commit 或 G Applied。
- **TR1C-POE-MUST-21：** H 1.2.15 历史 Validator/CI 结果只能作为范围受限的历史证据，不能作为当前生产或信任证明。
- **TR1C-POE-MUST-22：** Cancellation 必须记录为请求/结果，不能证明执行已停止或副作用已回滚。
- **TR1C-POE-MUST-23：** 面向用户的交付必须与 Provider 执行、接收、验证、Tool 执行、Brain Commit 及 G Applied 分开。

### 规范要求 — MUST NOT

- **TR1C-POE-MUSTNOT-01：** 不得将相邻生命周期阶段合并为一个成功/失败状态。
- **TR1C-POE-MUSTNOT-02：** 不得将 HTTP 成功、Provider 接受/执行、响应接收或解析成功等同于规范操作成功。
- **TR1C-POE-MUSTNOT-03：** 不得仅凭 Timeout、ACK 丢失、Socket 关闭、崩溃、队列为空或查询服务不可用推断 `NOT_INVOKED` 或 `HANDOFF_REJECTED`。
- **TR1C-POE-MUSTNOT-04：** 若 CAS、Lease、Authorization、Lifecycle 或 Fence 检查可能在 Commit 前变化，写入不得仅依赖准备阶段检查。
- **TR1C-POE-MUSTNOT-05：** 不得用迟到、重复或冲突结果覆盖先前结果证据。
- **TR1C-POE-MUSTNOT-06：** H 1.2.15 历史测试证据不是当前生产部署、信任注册或端到端 Applied 行为的证明。

**裁决边界：** C 只报告集成证据，不裁定 B/D/Storage/G 的权威结果。证据层为 PROPOSED；H 1.2.15 历史材料为 HISTORICAL_ONLY；尚未完成的运行时验证为 NOT YET MEASURED。不能据此声称生产部署、跨 Owner 接受或端到端完成。

## 9. Removed clauses

| Clause ID | Reason |
|---|---|
| None | No numbered normative clause removed. |

## 10. Change log

M12 documentation convergence: PR #2888 / AID-2027-042. Full session evidence: `14-ai-development/work-items/AID-2027-042/session-evidence.md`.
