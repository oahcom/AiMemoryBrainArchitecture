# Agent Integration Failure Semantics

## 1. Purpose and status model

This document defines C-side failure classification, retry safety, state placement, and authority handoff for Agent, Provider, Tool, and Brain integration. It is a semantic and operational contract proposal, not proof that any runtime or Provider has implemented these rules. Cross-owner requirements remain subject to the relevant Owner contracts.

The following states are distinct:

- `FAILED`: the operation or attempt is known not to have completed successfully, and there is sufficient evidence to classify the failure. This state does not imply that no earlier side effect occurred.
- `INDETERMINATE`: available evidence cannot establish whether the operation or a side effect occurred, or cannot establish its terminal outcome. This is a first-class state, not a subtype of `FAILED`.
- `PARTIAL`: some explicitly identifiable work or effects completed, but the requested operation as a whole did not reach its required terminal condition.

A state describes the evidence-backed disposition of the relevant operation or attempt. It MUST NOT be inferred solely from an HTTP status, timeout, missing acknowledgement, process exit, or retry result.

### 1.1 Retry and reconciliation rules

1. Retry is permitted only when the relevant operation's retry safety is established and the same Attempt/idempotency scope is preserved where required.
2. If an external side effect may already have occurred, reconcile the original operation with its authoritative target before retrying.
3. A new Attempt MUST NOT be used to conceal an unresolved prior Attempt.
4. A retry that later succeeds is a later successful attempt. It MUST NOT rewrite the original attempt as successful.
5. Record each attempt and each late, duplicate, or conflicting observation separately. Do not overwrite history with a synthesized success.
6. `INDETERMINATE` MUST enter reconciliation. It MUST NOT be reported as success or as a confirmed failure while the side effect remains unknown.
7. Retry policy is bounded by the relevant Provider, Tool, authorization, lifecycle, and idempotency contracts. C cannot override those authorities.

## 2. Failure classification

### FS-01 — Transport failure

- **Record ID:** TR1C-FS-001
- **Classification:** DNS failure, connection refusal, connection loss, TLS/transport error, or interrupted request/response transport.
- **Determination:** Classify as a transport failure only from transport evidence. If evidence positively establishes that the request did not cross the handoff boundary, the attempt may be `FAILED` with a `NOT_INVOKED` disposition. If handoff may have occurred but no authoritative outcome is available, use `INDETERMINATE`.
- **Retry:** Conditional. Retry after positive proof of non-invocation, or after reconciling the same Attempt and idempotency scope. A transport error after send is not sufficient retry permission.
- **Duplicate side-effect risk:** None only when non-invocation is positively established. Otherwise possible; treat as high until reconciled.
- **State placement:** `FAILED` for proven pre-handoff failure; `INDETERMINATE` when handoff or execution may have occurred.
- **Adjudicating authority:** C classifies its transport observation; H adjudicates protocol/handoff evidence where applicable; the Provider's authoritative operation lookup is needed to resolve Provider execution.

### FS-02 — Provider rejection

- **Record ID:** TR1C-FS-002
- **Classification:** A Provider returns an explicit rejection response for the submitted request, including a request-level invalid or unsupported operation response.
- **Determination:** The response must be an attributable Provider response for the same Attempt. A gateway error, local exception, or uncorrelated response is not automatically a Provider rejection. Confirm whether the rejection guarantees that no execution or side effect occurred.
- **Retry:** Normally no retry for an unchanged invalid request. A corrected request may be submitted as a new Attempt after the rejection is recorded. Retry of the same request is allowed only if the Provider's documented semantics establish that it is safe.
- **Duplicate side-effect risk:** Low only when the rejection contract proves no execution. Otherwise unknown and must be treated as possible.
- **State placement:** `FAILED` when rejection and non-execution are established; `INDETERMINATE` when the Provider's response does not settle execution.
- **Adjudicating authority:** C records and classifies the response; the Provider contract/source governs Provider rejection semantics; H governs applicable protocol mapping.

### FS-03 — Rate limiting

- **Record ID:** TR1C-FS-003
- **Classification:** Explicit Provider or service throttling, such as a Provider-native rate-limit response or an authoritative quota decision.
- **Determination:** Preserve the native status, response identity, quota scope, and retry guidance when reported. Do not infer rate limiting from a generic timeout or an unrelated 5xx response.
- **Retry:** Conditional on the Provider's retry guidance, bounded backoff, quota scope, and proof or reconciliation of the original Attempt. A retry after a definitive pre-execution throttle rejection may use a new Attempt if the contract requires it.
- **Duplicate side-effect risk:** Low when the throttle response guarantees rejection before execution; otherwise possible. A `Retry-After` value does not prove non-execution.
- **State placement:** `FAILED` for a definitive rejected Attempt; `INDETERMINATE` if execution status is unresolved. A workflow with completed independent work and a throttled remaining stage may be `PARTIAL`.
- **Adjudicating authority:** C owns retry orchestration at its boundary; the Provider contract governs throttle semantics; I adjudicates authorization/quota policy where the limit is policy-controlled.

### FS-04 — Content filtering or safety refusal

- **Record ID:** TR1C-FS-004
- **Classification:** An attributable Provider safety refusal, content-filter event, or policy-filtered response.
- **Determination:** Preserve the Provider's explicit refusal/filter indication and the affected response scope. Do not infer a filter decision from empty output, truncation, parser failure, or generic error text.
- **Retry:** Do not automatically retry the same content to evade the refusal. A materially changed request may be considered only through the applicable policy and authorization path; it is not a replay of the original successful operation.
- **Duplicate side-effect risk:** Normally low for a generation-only refusal, but must not be assumed for a request that combines generation with external Tool effects or other side-effecting stages.
- **State placement:** `FAILED` for a terminal refusal of the requested generation; `PARTIAL` if separately authorized earlier stages completed; `INDETERMINATE` if an external side effect remains unresolved.
- **Adjudicating authority:** The Provider governs its filter signal; I governs applicable policy and authorization; B governs domain classification of any resulting candidate content. C records the integration outcome and does not override the refusal.

### FS-05 — Validation failure

- **Record ID:** TR1C-FS-005
- **Classification:** A response, event stream, Tool result, or integration envelope fails an applicable schema, structural, integrity, or semantic validation check.
- **Determination:** Identify the exact validation layer and rule. A parse failure, schema mismatch, signature failure, domain validation failure, and missing optional metadata are not interchangeable. Missing data must use the applicable unavailable/unknown/not-reported semantics rather than being fabricated.
- **Retry:** Do not retry unchanged invalid data merely to seek a pass. A corrected request or a new response may be attempted only when its cause is understood and the original Attempt's side-effect status is resolved.
- **Duplicate side-effect risk:** Possible if validation occurs after Provider invocation or Tool execution. Validation failure does not roll back an earlier effect.
- **State placement:** `FAILED` if the relevant stage definitively failed and no unresolved side effect remains; `PARTIAL` if earlier independent stages completed; `INDETERMINATE` if execution or external effects remain unknown.
- **Adjudicating authority:** C owns C-envelope and adapter validation; H owns applicable wire/schema validation; I owns cryptographic trust and authorization evidence; B owns domain meaning and claim validation.

### FS-06 — Authorization failure

- **Record ID:** TR1C-FS-006
- **Classification:** An authoritative denial, missing required permission, invalid Principal, invalid delegation, tenant/scope mismatch, or failed authorization evidence check.
- **Determination:** The denial must be attributable to the authoritative authorization boundary. An Agent payload, Session identifier, Provider response, or local C policy guess is not an authorization decision.
- **Retry:** No retry under unchanged identity, delegation, policy, and scope. A later request may be considered only after the authoritative permission or context has legitimately changed and is re-evaluated.
- **Duplicate side-effect risk:** None for a denial proven to occur before dispatch or resource access. If denial is discovered after an external side effect, classify that effect separately and reconcile it.
- **State placement:** `FAILED` for a definitive pre-execution denial; `INDETERMINATE` if an earlier side effect may have occurred; `PARTIAL` if independent authorized stages already completed.
- **Adjudicating authority:** I alone owns Principal resolution, delegation, permission decisions, and authorization evidence. D owns lifecycle/Forget fences where relevant. C records the denial and MUST NOT issue substitute authorization.

### FS-07 — Side effect uncertain

- **Record ID:** TR1C-FS-007
- **Classification:** A Tool, Provider, or Brain operation may have caused an external or durable side effect, but the caller lacks an authoritative terminal result. Examples include a Tool response lost after execution, a timeout after dispatch, or an acknowledgement lost after a possible commit.
- **Determination:** If the available evidence cannot prove either non-execution or the authoritative terminal result, the operation is `INDETERMINATE`. A caller timeout, missing ACK, cancelled wait, or local process crash does not resolve the uncertainty.
- **Retry:** No blind retry. First query or reconcile the same Operation/Attempt using the original idempotency scope and the authoritative target's evidence. A further attempt is permitted only after reconciliation establishes a safe disposition.
- **Duplicate side-effect risk:** High or critical until reconciliation. Repeating a non-idempotent operation may duplicate an external effect.
- **State placement:** `INDETERMINATE` is mandatory while the effect is unknown. If reconciliation proves completion, record the authoritative completion as a later observation. If it proves non-execution, record the proven failure. If only some effects completed, use `PARTIAL`.
- **Adjudicating authority:** The target system or operation owner adjudicates its side effect; I governs Tool authorization; D/Storage govern applicable Brain lifecycle and durable commit evidence; G alone adjudicates Applied. C coordinates reconciliation but cannot manufacture the result.

### FS-08 — Timeout

- **Record ID:** TR1C-FS-008
- **Classification:** A configured deadline expires while waiting for dispatch, Provider response, Tool result, Brain acknowledgement, or another stage.
- **Determination:** Record which deadline expired and the last positively observed stage. Timeout is an observation about waiting, not proof of failure, cancellation, non-invocation, or rollback.
- **Retry:** Conditional. Resume or reconcile the same Attempt first when the request may have crossed the handoff boundary. A new Attempt is allowed only under established idempotency and retry rules.
- **Duplicate side-effect risk:** Possible after dispatch; high for non-idempotent Tool or external operations. It is low only when non-invocation is positively established.
- **State placement:** `FAILED` only when the timed-out stage is definitively known to have failed without unresolved side effects; otherwise `INDETERMINATE`. Use `PARTIAL` when independently completed stages remain valid but the overall operation did not complete.
- **Adjudicating authority:** C owns deadline observation and orchestration; H/Provider adjudicate Provider execution; the Tool target adjudicates Tool effects; D/Storage adjudicate commit; G adjudicates Applied.

### FS-09 — Partial success

- **Record ID:** TR1C-FS-009
- **Classification:** One or more identifiable stages or independent sub-operations completed, while another required stage failed, was refused, or remains unresolved.
- **Determination:** Identify completed, failed, and unresolved components separately. Do not infer whole-operation success from one successful stage. In particular, `Tool Success ≠ Brain Commit` and `HANDOFF_ACCEPTED ≠ Inference Completed`.
- **Retry:** Retry only the failed or unresolved component after checking its own idempotency and authority rules. Do not replay completed non-idempotent components merely because a later stage failed.
- **Duplicate side-effect risk:** Depends on the component. Replaying a completed Tool action or committed Brain operation can duplicate effects; preserve each component's operation identity and evidence.
- **State placement:** `PARTIAL` when completed work is established and the overall requested operation is incomplete. Use `INDETERMINATE` for any component whose side-effect status remains unknown. Use `FAILED` only for a component whose failure is established.
- **Adjudicating authority:** Each stage's authoritative Owner adjudicates its own result: C for integration observations, H/Provider for handoff and inference evidence, I for authorization, Tool target for Tool effects, D/Storage for lifecycle and commit, and G for Applied.

## 3. First-class indeterminacy and evidence requirements

`INDETERMINATE` is a first-class state, not a failure variant, retry hint, or temporary synonym for `FAILED`.

When a side effect may have occurred but its result is unknown:

1. Set the relevant operation or component state to `INDETERMINATE`.
2. Preserve the original Request, Attempt, Operation, and idempotency identifiers.
3. Preserve the last known stage, timestamps, response/acknowledgement evidence, and source references.
4. Query or reconcile against the authoritative target using the same operation identity and applicable idempotency scope.
5. Append reconciliation findings as new observations; do not rewrite the original attempt history.
6. Do not report success until the relevant authority supplies evidence of success.
7. Do not report confirmed failure until non-execution or terminal failure is established.
8. Do not create a fresh non-idempotent operation to escape an unresolved result.

If reconciliation cannot establish the outcome, retain `INDETERMINATE` and record the limitation. Where a measurement or authoritative lookup has not been performed, use `NOT YET MEASURED`.

## 4. Cross-stage invariants

- `HANDOFF_ACCEPTED` means only that the handoff was accepted under the applicable handoff contract; it does not mean `Inference Completed`.
- `Inference Completed` does not by itself prove that a complete response was received, parsed, or validated.
- `Tool Success ≠ Brain Commit`.
- A successful retry does not mean the first attempt succeeded.
- HTTP success, Provider acceptance, output parsing, and Tool success are not interchangeable with domain acceptance, Canonical Commit, or G Applied.
- A cancellation request is not proof of cancellation completion or rollback.
- Missing acknowledgement is not proof of non-execution or non-commit.
- A late or duplicate response is a new observation of the original Attempt, not permission to invent a new successful history.
- Forget/revocation races must be resolved under the applicable authoritative fence; a late result cannot bypass invalidation.
- Historical Applied evidence MUST NOT be relabeled merely because later Context or permission state changes.

## 5. Ownership and implementation status

This document defines C-side classification and orchestration responsibilities. It does not transfer authority:

- H owns applicable inference-artifact authenticity and protocol evidence.
- B owns domain meaning and epistemic classification.
- I owns identity, authorization, delegation, and trust evidence.
- D owns lifecycle and Forget semantics/fences.
- B / Storage own canonical meaning and durable Commit/Visibility according to their respective contracts.
- G owns ContextVersion and the authoritative Applied decision/evidence.
- The relevant Provider or Tool target owns evidence of its own execution and side effects.
- C owns integration observations, correlation, and safe orchestration at its boundary.

No runtime-wide implementation or end-to-end conformance is asserted here. Unmeasured behavior remains `NOT YET MEASURED`.

## 完整中文版本

# Agent 集成失败语义

## 1. 目的与状态模型

本文定义 Agent、Provider、Tool 和 Brain 集成中的 C 侧失败分类、重试安全性、状态落点和权威交接。这是一份语义及运行契约提案，不证明任何 Runtime 或 Provider 已实现这些规则。跨 Owner 要求仍受相关 Owner 契约约束。

以下状态彼此不同：

- `FAILED`：有充分证据证明操作或 Attempt 未成功完成，并且可以对失败作出分类。该状态不意味着此前没有发生副作用。
- `INDETERMINATE`：现有证据无法确定操作或副作用是否发生，或者无法确定其最终结果。这是一等状态，不是 `FAILED` 的子类型。
- `PARTIAL`：部分可明确识别的工作或效果已经完成，但整个请求操作尚未达到所要求的终态。

状态描述的是相关操作或 Attempt 基于证据得出的处置结果。不得仅凭 HTTP 状态、超时、缺失 ACK、进程退出或重试结果推断状态。

### 1.1 重试与对账规则

1. 只有在确认相关操作具备重试安全性，并在需要时保留相同 Attempt/幂等作用域之后，才允许重试。
2. 如果外部副作用可能已经发生，必须先与权威目标对原操作进行对账，然后才能重试。
3. 不得通过创建新的 Attempt 来掩盖尚未解决的旧 Attempt。
4. 后续重试成功，只代表后续 Attempt 成功，不得将原始 Attempt 改写为成功。
5. 必须分别记录每次 Attempt，以及每个迟到、重复或冲突观察。不得用合成的成功结果覆盖历史。
6. `INDETERMINATE` 必须进入对账。在副作用仍然未知时，不得报告成功，也不得报告已确认失败。
7. 重试策略受相关 Provider、Tool、授权、生命周期和幂等契约约束。C 不得覆盖这些权威。

## 2. 失败分类

### FS-01 — 传输失败

- **记录编号：** TR1C-FS-001
- **分类：** DNS 失败、连接拒绝、连接中断、TLS/传输错误，或请求/响应传输中断。
- **判定条件：** 只能依据传输证据分类为传输失败。如果证据明确证明请求没有越过 Handoff 边界，则该 Attempt 可以落为 `FAILED`，并带有 `NOT_INVOKED` 处置。如果 Handoff 可能已经发生，但没有权威结果，则使用 `INDETERMINATE`。
- **是否可重试：** 有条件允许。必须先取得未调用的明确证明，或者对相同 Attempt 和幂等作用域完成对账。发送之后发生的传输错误不足以单独授权重试。
- **重复副作用风险：** 只有在明确证明未调用时才不存在风险。否则风险仍然存在，在对账前按高风险处理。
- **状态落点：** 已证明的 Handoff 前失败落为 `FAILED`；Handoff 或执行可能已经发生时落为 `INDETERMINATE`。
- **裁定权威：** C 对自身传输观察进行分类；适用时由 H 裁定协议/Handoff 证据；Provider 的权威操作查询用于解决 Provider 是否执行的问题。

### FS-02 — Provider 拒绝

- **记录编号：** TR1C-FS-002
- **分类：** Provider 对已提交请求返回明确拒绝响应，包括请求级无效操作或不支持操作响应。
- **判定条件：** 响应必须能够归属到相同 Attempt 的 Provider。Gateway 错误、本地异常或无法关联的响应不能自动视为 Provider 拒绝。必须确认拒绝语义是否保证没有发生执行或副作用。
- **是否可重试：** 对未改变的无效请求通常不得重试。记录拒绝后，可以将修正后的请求作为新 Attempt 提交。只有 Provider 文档语义明确证明安全时，才允许重试相同请求。
- **重复副作用风险：** 只有拒绝契约证明未执行时风险才低。否则风险未知，必须按可能发生处理。
- **状态落点：** 已确认拒绝且未执行时落为 `FAILED`；Provider 响应不能确定执行状态时落为 `INDETERMINATE`。
- **裁定权威：** C 记录并分类响应；Provider 契约/来源决定 Provider 拒绝语义；适用的协议映射由 H 负责。

### FS-03 — 限流

- **记录编号：** TR1C-FS-003
- **分类：** 明确的 Provider 或服务限流，例如 Provider 原生限流响应或权威配额决策。
- **判定条件：** 在有报告时保留原生状态、响应标识、配额作用域和重试指引。不得从一般超时或无关的 5xx 响应推断限流。
- **是否可重试：** 必须符合 Provider 重试指引、有限退避、配额作用域，以及原 Attempt 的未执行证明或对账结果。如果确定的执行前限流拒绝已经成立，则在契约要求时可以使用新 Attempt。
- **重复副作用风险：** 限流响应保证执行前拒绝时风险较低；否则风险仍然存在。`Retry-After` 值不能证明未执行。
- **状态落点：** 明确拒绝的 Attempt 落为 `FAILED`；执行状态未解决时落为 `INDETERMINATE`。若独立工作已完成而剩余阶段被限流，整个工作流可以落为 `PARTIAL`。
- **裁定权威：** C 负责边界内的重试编排；Provider 契约决定限流语义；限额由策略控制时由 I 裁定授权/配额策略。

### FS-04 — 内容过滤或安全拒绝

- **记录编号：** TR1C-FS-004
- **分类：** 可归属到 Provider 的安全拒绝、内容过滤事件或策略过滤响应。
- **判定条件：** 保留 Provider 明确的拒绝/过滤标记及其影响的响应范围。不得从空输出、截断、解析失败或一般错误文本推断过滤决策。
- **是否可重试：** 不得自动重试相同内容以规避拒绝。只有通过适用策略和授权路径，才可以考虑提交实质上已改变的请求；这不属于原操作的成功重放。
- **重复副作用风险：** 对纯生成拒绝通常较低，但对于同时包含生成和外部 Tool 效果或其他副作用阶段的请求，不得作此假设。
- **状态落点：** 请求生成被终止拒绝时落为 `FAILED`；此前独立阶段已完成时落为 `PARTIAL`；外部副作用仍未解决时落为 `INDETERMINATE`。
- **裁定权威：** Provider 负责其过滤信号；I 负责适用策略和授权；B 负责对任何生成候选内容进行领域分类。C 记录集成结果，不得覆盖拒绝决定。

### FS-05 — 校验失败

- **记录编号：** TR1C-FS-005
- **分类：** 响应、事件流、Tool 结果或集成 Envelope 未通过适用的 Schema、结构、完整性或语义校验。
- **判定条件：** 必须识别具体校验层和规则。解析失败、Schema 不匹配、签名失败、领域校验失败和可选元数据缺失不能混为一谈。缺失数据必须使用适用的 Unavailable/Unknown/Not Reported 语义，不得编造。
- **是否可重试：** 不得仅为寻求通过而重试未改变的无效数据。只有在原因已知且原 Attempt 的副作用状态已解决时，才可以尝试修正后的请求或新的响应。
- **重复副作用风险：** 如果校验发生在 Provider Invocation 或 Tool Execution 之后，风险仍然存在。校验失败不会回滚先前效果。
- **状态落点：** 相关阶段已明确失败且没有未解决副作用时落为 `FAILED`；此前独立阶段已完成时落为 `PARTIAL`；执行或外部效果仍未知时落为 `INDETERMINATE`。
- **裁定权威：** C 负责 C Envelope 和 Adapter 校验；H 负责适用 Wire/Schema 校验；I 负责密码学信任和授权证据；B 负责领域含义和 Claim 校验。

### FS-06 — 授权失败

- **记录编号：** TR1C-FS-006
- **分类：** 权威拒绝、缺少所需权限、Principal 无效、委派无效、Tenant/Scope 不匹配，或授权证据检查失败。
- **判定条件：** 拒绝必须能够归属到权威授权边界。Agent 载荷、Session 标识符、Provider 响应或 C 本地策略猜测都不是授权决策。
- **是否可重试：** 在身份、委派、策略和 Scope 未改变时不得重试。只有在权威权限或上下文合法改变并重新评估后，才可以考虑后续请求。
- **重复副作用风险：** 已证明在 Dispatch 或资源访问前拒绝时不存在风险。如果在外部副作用发生后才发现拒绝，则必须单独分类该副作用并进行对账。
- **状态落点：** 明确的执行前拒绝落为 `FAILED`；此前可能发生副作用时落为 `INDETERMINATE`；独立授权阶段已经完成时落为 `PARTIAL`。
- **裁定权威：** I 独自负责 Principal 解析、委派、权限决策和授权证据。相关情况下 D 负责生命周期/Forget Fence。C 记录拒绝，绝不得签发替代授权。

### FS-07 — 副作用不确定

- **记录编号：** TR1C-FS-007
- **分类：** Tool、Provider 或 Brain 操作可能已经造成外部或持久化副作用，但调用方没有权威终态结果。例如 Tool 执行后响应丢失、Dispatch 后超时，或可能已经 Commit 但 ACK 丢失。
- **判定条件：** 如果现有证据既不能证明未执行，也不能证明权威终态结果，则操作为 `INDETERMINATE`。调用方超时、ACK 缺失、取消等待或本地进程崩溃都不能消除这种不确定性。
- **是否可重试：** 不得盲目重试。首先使用原幂等作用域和权威目标证据，查询或对账相同 Operation/Attempt。只有对账建立了安全处置结果之后，才允许进一步尝试。
- **重复副作用风险：** 在完成对账之前为高或严重风险。重复非幂等操作可能造成外部副作用重复。
- **状态落点：** 副作用未知期间必须落为 `INDETERMINATE`。如果对账证明已完成，应将权威完成结果记录为后续观察。如果证明未执行，则记录已证明的失败。如果只有部分效果完成，则使用 `PARTIAL`。
- **裁定权威：** 目标系统或操作 Owner 裁定其副作用；I 负责 Tool 授权；适用的 Brain 生命周期和持久化 Commit 证据由 D/Storage 负责；G 独自裁定 Applied。C 协调对账，但不能制造结果。

### FS-08 — 超时

- **记录编号：** TR1C-FS-008
- **分类：** 等待 Dispatch、Provider 响应、Tool 结果、Brain ACK 或其他阶段时，配置的 Deadline 到期。
- **判定条件：** 记录到期的具体 Deadline 和最后一个已正面观察到的阶段。超时只是等待过程的观察，不是失败、取消、未调用或回滚的证明。
- **是否可重试：** 有条件允许。如果请求可能已经越过 Handoff 边界，必须先恢复或对账同一 Attempt。只有在幂等性和重试规则已经确立时，才允许创建新 Attempt。
- **重复副作用风险：** Dispatch 后可能发生；对于非幂等 Tool 或外部操作，风险较高。只有明确证明未调用时风险才低。
- **状态落点：** 只有在超时阶段已明确失败且没有未解决副作用时，才落为 `FAILED`；否则落为 `INDETERMINATE`。若独立完成的阶段仍然有效，但整体操作未完成，则使用 `PARTIAL`。
- **裁定权威：** C 负责 Deadline 观察和编排；H/Provider 裁定 Provider 执行；Tool 目标系统裁定 Tool 效果；D/Storage 裁定 Commit；G 裁定 Applied。

### FS-09 — 部分成功

- **记录编号：** TR1C-FS-009
- **分类：** 一个或多个可识别阶段或独立子操作已经完成，但另一个必要阶段失败、被拒绝或仍未解决。
- **判定条件：** 必须分别识别已完成、失败和未解决的组成部分。不得从某个阶段成功推断整个操作成功。特别是，`Tool Success ≠ Brain Commit`，并且 `HANDOFF_ACCEPTED ≠ Inference Completed`。
- **是否可重试：** 只有在检查其自身幂等性和权威规则后，才可以重试失败或未解决的组成部分。不得仅仅因为后续阶段失败，就重放已经完成的非幂等组成部分。
- **重复副作用风险：** 取决于具体组成部分。重放已完成的 Tool 操作或 Brain Operation 可能重复产生副作用；必须保留各组成部分的 Operation 身份和证据。
- **状态落点：** 已证明部分工作完成且整体请求操作未完成时落为 `PARTIAL`。副作用状态仍未知的任何组成部分落为 `INDETERMINATE`。只有已明确证明失败的组成部分才落为 `FAILED`。
- **裁定权威：** 每个阶段由其权威 Owner 裁定自身结果：C 负责集成观察；H/Provider 负责 Handoff 和推理证据；I 负责授权；Tool 目标系统负责 Tool 效果；D/Storage 负责生命周期和 Commit；G 负责 Applied。

## 3. 一等不确定状态与证据要求

`INDETERMINATE` 是一等状态，不是失败变体、重试提示，也不是 `FAILED` 的临时同义词。

当副作用可能已经发生但结果未知时：

1. 将相关操作或组成部分的状态设置为 `INDETERMINATE`。
2. 保留原始 Request、Attempt、Operation 和幂等标识符。
3. 保留最后已知阶段、时间戳、响应/ACK 证据和来源引用。
4. 使用相同操作身份和适用幂等作用域，向权威目标查询或对账。
5. 将对账发现作为新的观察追加；不得改写原始 Attempt 历史。
6. 在相关权威提供成功证据之前，不得报告成功。
7. 在未证明未执行或终态失败之前，不得报告已确认失败。
8. 不得创建新的非幂等操作来逃避尚未解决的结果。

如果对账仍无法确定结果，则保留 `INDETERMINATE` 并记录限制。如果尚未执行测量或权威查询，则使用 `NOT YET MEASURED`。

## 4. 跨阶段不变量

- `HANDOFF_ACCEPTED` 仅表示依据适用 Handoff 契约接受了交接；它不表示 `Inference Completed`。
- `Inference Completed` 本身不能证明已接收完整响应、完成解析或通过校验。
- `Tool Success ≠ Brain Commit`。
- 重试成功不代表首次 Attempt 成功。
- HTTP 成功、Provider 接受、输出解析和 Tool 成功，不能与领域接受、Canonical Commit 或 G Applied 互换。
- 取消请求不能证明取消已经完成或发生回滚。
- 缺少 ACK 不能证明未执行或未 Commit。
- 迟到或重复响应是原 Attempt 的新观察，不是编造新成功历史的许可。
- Forget/撤权竞态必须依据适用权威 Fence 解决；迟到结果不能绕过失效处理。
- 不得仅仅因为后续 Context 或权限状态改变，就重新标记历史 Applied 证据。

## 5. 权威归属与实现状态

本文定义 C 侧分类和编排职责，不转移任何权威：

- H 负责适用的推理产物真实性和协议证据。
- B 负责领域含义和认识论分类。
- I 负责身份、授权、委派和信任证据。
- D 负责生命周期及 Forget 语义/Fence。
- B / Storage 按各自契约分别负责规范含义和持久化 Commit/Visibility。
- G 负责 ContextVersion 和权威 Applied 决策/证据。
- 相关 Provider 或 Tool 目标系统负责自身执行及副作用的证据。
- C 负责集成观察、关联，以及自身边界内的安全编排。

本文不声称已实现全 Runtime 或端到端符合性。未测量行为仍为 `NOT YET MEASURED`。
