# Agent Integration Failure Semantics

Evidence layer: EVIDENCE; runtime-wide conformance is NOT YET MEASURED.
This is a C-side semantic proposal, not proof of implementation.

V3 reference:
`13-engineering-decisions/architecture-freeze-v3-contract.md`

## 1. State model

- `FAILED`: failure is established; this does not prove that no earlier side effect occurred.
- `INDETERMINATE`: execution or side-effect outcome cannot be established. This is a first-class state.
- `PARTIAL`: identified stages completed, but the whole operation did not reach its required terminal state.

HTTP status, timeout, missing ACK, process exit or retry result alone MUST NOT determine these states.

### Retry and reconciliation

1. Retry only when safety is established and required Attempt/idempotency scope is preserved.
2. Reconcile the original operation with its authoritative target before retrying a possible side effect.
3. A new Attempt MUST NOT conceal an unresolved prior Attempt.
4. Later success MUST NOT rewrite the original Attempt.
5. Late, duplicate and conflicting observations remain separate.
6. `INDETERMINATE` MUST be reconciled; it is neither success nor confirmed failure.
7. Provider, Tool, authorization, lifecycle and idempotency Owners retain their respective retry authority.

## 2. Failure classification

| ID | Failure | Classification and determination | Retry/state | Adjudicating Owner |
|---|---|---|---|---|
| FS-01 | Transport failure | DNS, connection, TLS or interrupted transport. Only transport evidence can establish pre-handoff non-invocation. | Conditional; proven pre-handoff may be FAILED/NOT_INVOKED; otherwise INDETERMINATE pending reconciliation. | C for observation; H for protocol; Provider for execution |
| FS-02 | Provider rejection | Attributable rejection for the same Attempt; rejection must establish whether execution occurred. | Corrected request may be a new Attempt; FAILED only when rejection/non-execution are established. | Provider; H for protocol mapping; C records |
| FS-03 | Rate limiting | Preserve native status, quota scope and retry guidance. Retry-After does not prove non-execution. | Conditional on Provider contract and original Attempt reconciliation; FAILED, PARTIAL or INDETERMINATE as evidenced. | Provider; C for orchestration; I for policy quota |
| FS-04 | Content filtering/refusal | Preserve attributable Provider refusal and affected response scope. Do not infer refusal from empty output or generic error. | Do not retry unchanged content to evade refusal. FAILED, PARTIAL or INDETERMINATE according to other effects. | Provider for filter; I for policy; B for domain classification |
| FS-05 | Validation failure | Identify exact layer: parse, schema, signature, domain or missing metadata. They are not interchangeable. | Do not retry unchanged invalid data; prior side effects remain independently classified. | C for envelope; H for wire; I for trust; B for domain |
| FS-06 | Authorization failure | Authoritative denial, invalid Principal/delegation or scope mismatch. Agent claims are not authorization. | No unchanged retry. FAILED before execution; otherwise reconcile earlier effects. | I; D for relevant lifecycle fences |
| FS-07 | Side effect uncertain | Possible Tool, Provider or Brain effect without authoritative terminal result. | No blind retry. Preserve original identity and reconcile. INDETERMINATE until resolved. | Target Owner; I for authorization; D/Storage for Brain effects; G for Applied |
| FS-08 | Timeout | Record expired deadline and last positively observed stage. Timeout is not cancellation, non-invocation or rollback. | Reconcile same Attempt first. FAILED only if terminal failure/no unresolved effect is established. | C for deadline; H/Provider, Tool target, D/Storage and G for their results |
| FS-09 | Partial success | Identifiable stages completed while another required stage failed or remains unresolved. | Retry only the eligible incomplete component; do not replay completed non-idempotent effects. | Each stage's authoritative Owner |

## 3. Indeterminacy evidence

For `INDETERMINATE`:

1. Preserve Request, Attempt, Operation and idempotency identifiers.
2. Record last known stage, timestamps and source references.
3. Reconcile against the authoritative target using the same identity/scope.
4. Append findings; do not rewrite original history.
5. Report success only with authoritative success evidence.
6. Report failure only when terminal failure or non-execution is established.
7. Retain `INDETERMINATE` when reconciliation cannot resolve the result.

An unperformed authoritative lookup or measurement remains `NOT YET MEASURED`.

## 4. Cross-stage invariants

- `HANDOFF_ACCEPTED` does not mean `Inference Completed`.
- Inference completion does not prove Output receipt or validation.
- `Tool Success ≠ Brain Commit`.
- Retry success does not mean the first Attempt succeeded.
- HTTP success does not establish domain acceptance, Commit or G Applied.
- Cancellation does not prove completion or rollback.
- Missing ACK does not prove non-execution or non-Commit.
- Late/duplicate results are observations of the original Attempt.
- Forget/revocation races follow authoritative fences.
- Historical Applied evidence MUST NOT be relabeled due to later Context or permission changes.

## 5. Ownership and non-claims

- H: inference authenticity and protocol evidence.
- B: domain meaning and epistemic classification.
- I: identity, authorization, delegation and trust.
- D: lifecycle and Forget semantics/fences.
- B / Storage: canonical meaning and durable Commit/Visibility within respective contracts.
- G: ContextVersion and authoritative Applied.
- Provider/Tool target: its own execution and side-effect evidence.
- C: integration observations, correlation and safe orchestration.

This document cannot prove runtime implementation, exactly-once effects, Provider retry safety, canonical Commit or end-to-end conformance. Unmeasured behavior remains `NOT YET MEASURED`.

## 完整中文版本

## Agent 集成失败语义

证据层：EVIDENCE；全 Runtime 符合性为 NOT YET MEASURED。
本文是 C 侧语义提案，不是实现证明。

V3 参考：
`13-engineering-decisions/architecture-freeze-v3-contract.md`

## 1. 状态模型

- `FAILED`：失败已经确定；不代表此前没有副作用。
- `INDETERMINATE`：无法确定执行或副作用结果。这是一等状态。
- `PARTIAL`：已识别阶段完成，但整个操作未达到所需终态。

不得仅根据 HTTP 状态、Timeout、缺失 ACK、进程退出或重试结果决定这些状态。

### 重试与对账

1. 只有在安全性得到确认且保留必要 Attempt/幂等作用域时才能重试。
2. 可能发生副作用时，重试前必须对账原操作和权威目标。
3. 新 Attempt MUST NOT 隐藏未解决的旧 Attempt。
4. 后续成功 MUST NOT 改写原 Attempt。
5. 迟到、重复和冲突观察必须分别保留。
6. `INDETERMINATE` MUST 对账；既不是成功，也不是已确认失败。
7. Provider、Tool、授权、生命周期和幂等 Owner 保留各自重试权威。

## 2. 失败分类

| ID | 失败 | 分类与判定 | 重试/状态 | 裁决 Owner |
|---|---|---|---|---|
| FS-01 | 传输失败 | DNS、连接、TLS 或传输中断。只有传输证据能证明 Handoff 前未调用。 | 有条件重试；已证明 Handoff 前失败可为 FAILED/NOT_INVOKED；否则等待对账并保持 INDETERMINATE。 | C 负责观察；H 负责协议；Provider 负责执行 |
| FS-02 | Provider 拒绝 | 同一 Attempt 的可归属拒绝；必须确定是否执行。 | 修正请求可成为新 Attempt；仅在拒绝和未执行均确定时为 FAILED。 | Provider；H 负责协议映射；C 记录 |
| FS-03 | 限流 | 保留原生状态、配额作用域和重试指引。Retry-After 不证明未执行。 | 取决于 Provider 契约和原 Attempt 对账；按证据确定 FAILED、PARTIAL 或 INDETERMINATE。 | Provider；C 负责编排；I 负责策略配额 |
| FS-04 | 内容过滤/拒绝 | 保留可归属的 Provider 拒绝及响应范围。不得从空输出或通用错误推断拒绝。 | 不得为规避拒绝而自动重试相同内容。根据其他副作用确定 FAILED、PARTIAL 或 INDETERMINATE。 | Provider 负责过滤；I 负责策略；B 负责领域分类 |
| FS-05 | 校验失败 | 明确具体层：解析、Schema、签名、领域或缺失元数据。不得混为一谈。 | 不得重试未改变的无效数据；此前副作用独立分类。 | C 负责 Envelope；H 负责 Wire；I 负责信任；B 负责领域 |
| FS-06 | 授权失败 | 权威拒绝、Principal/委派无效或 Scope 不匹配。Agent 声明不是授权。 | 不得原样重试。执行前失败为 FAILED；否则对账此前副作用。 | I；相关生命周期 Fence 由 D 负责 |
| FS-07 | 副作用不确定 | Tool、Provider 或 Brain 可能已产生副作用，但没有权威终态。 | 禁止盲目重试。保留原身份并对账。解决前保持 INDETERMINATE。 | 目标 Owner；I 负责授权；Brain 副作用由 D/Storage 负责；G 负责 Applied |
| FS-08 | 超时 | 记录到期 Deadline 和最后已观察阶段。Timeout 不等于取消、未调用或回滚。 | 先对账同一 Attempt。只有确认终态失败且没有未解决副作用才可为 FAILED。 | C 负责 Deadline；H/Provider、Tool 目标、D/Storage、G 分别负责自身结果 |
| FS-09 | 部分成功 | 可识别阶段已完成，但其他必需阶段失败或仍未解决。 | 仅重试符合条件的未完成部分；不得重放已完成的非幂等副作用。 | 每个阶段的权威 Owner |

## 3. 不确定性证据

对于 `INDETERMINATE`：

1. 保留 Request、Attempt、Operation 和幂等标识。
2. 记录最后已知阶段、时间戳和来源引用。
3. 使用相同身份/作用域向权威目标对账。
4. 追加结果，不得改写原历史。
5. 只有权威成功证据才能报告成功。
6. 只有确认终态失败或未执行才能报告失败。
7. 无法解决时保留 `INDETERMINATE`。

尚未执行的权威查询或测量仍为 `NOT YET MEASURED`。

## 4. 跨阶段不变量

- `HANDOFF_ACCEPTED` 不表示 `Inference Completed`。
- 推理完成不证明 Output 已接收或验证。
- `Tool Success ≠ Brain Commit`。
- 重试成功不表示首次 Attempt 成功。
- HTTP 成功不建立领域接受、Commit 或 G Applied。
- 取消不证明完成或回滚。
- 缺少 ACK 不证明未执行或未 Commit。
- 迟到/重复结果是原 Attempt 的观察。
- Forget/撤权竞态遵循权威 Fence。
- 不得因后续 Context 或权限变化而重新标记历史 Applied 证据。

## 5. 权威归属与非声明

- H：推理真实性和协议证据。
- B：领域含义和认识论分类。
- I：身份、授权、委派和信任。
- D：生命周期和 Forget 语义/Fence。
- B / Storage：各自契约范围内的规范含义和持久 Commit/Visibility。
- G：ContextVersion 和权威 Applied。
- Provider/Tool 目标：自身执行和副作用证据。
- C：集成观察、关联和安全编排。

本文不能证明 Runtime 实现、Exactly-once 副作用、Provider 重试安全、Canonical Commit 或端到端符合性。未测量行为仍为 `NOT YET MEASURED`。

## Removed clauses

| 原章节 | 删除理由 |
|---|---|
| FS-01–09 的逐项重复示例 | 保留分类、判定、重试、状态和 Owner，删除长篇案例 |
| §3 的重复操作说明 | 合并至不确定性证据步骤 |
| §4 的重复语义说明 | 保留不变量摘要 |
