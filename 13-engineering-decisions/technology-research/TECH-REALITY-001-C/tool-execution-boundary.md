# Tool Execution Boundary / Tool 执行边界

**Owner:** C — Agent Integration
**Status:** C-owned integration semantics proposed; NOT CROSS-OWNER WIRE-FROZEN.
**Evidence layer:** PROPOSED; REPOSITORY_OBSERVED for document existence only.
**Decision Owner:** C for integration semantics; I for authorization; authoritative Tool Catalog owner for Tool definitions; H for BMCP/MCP protocol; D for lifecycle; Storage for persistence.

## 1. Purpose and authority

This document defines Tool identity, discovery, authorization, dispatch, execution, side effects, results, retries and Brain submission.

It constrains C integration behavior. It does not freeze I authorization policy, H BMCP/MCP wire contract, Tool-host implementation, D canonical Memory lifecycle or Storage guarantees.

A Tool may be an in-process function, sandboxed process, remote service, MCP Server Tool or hosted Provider Tool.

## 2. Identity separation

The following identities remain distinct:

- Agent identity: Agent requesting/proposing the operation.
- Provider identity: Provider that may generate or transport a Tool Call Proposal.
- Principal identity: authorization subject recognized by I.
- Tool identity: independently registered Tool identity.
- Execution identity: identity under which Tool host/runtime performs the operation.
- Authenticated Caller: identity established by trusted transport/authentication boundary for the current request.

## 3. Authority and ownership split

| Participant | Responsibility | Cannot decide |
|---|---|---|
| Agent | Requests a Tool and interprets its result | Authorization |
| I | Principal/action/resource/scope authorization, grants, delegation and revocation | Tool execution result |
| C | Agent/Inference Attempt correlation and Provider/Tool handoff evidence | Authorization or canonical Memory |
| Tool Catalog owner | Authoritative Tool definitions and catalog lifecycle | Other Owners' authority |
| H | BMCP/MCP protocol and wire decisions within its authority | C integration implementation |
| D | Canonical lifecycle and Forget | C Tool execution |
| Storage | Durable persistence and visibility | Tool authorization |

The exact Tool Catalog Owner remains governed by repository Owner assignment. This document does not transfer catalog ownership to C.

## 4. Tool Catalog and discovery

The Tool Catalog is the authoritative source for registered Tool identity, definition and version.

Each dispatch binds to the specific catalog identity and definition/version selected for that dispatch.

Agent prompts, Provider responses, client parameters and untrusted descriptions cannot create a competing authoritative Tool definition.

Discovery or listing is not authorization.

## 5. Capability is not authorization

Capability declarations describe available operations. They do not grant permission.

A Tool listing, annotation, manifest entry, Agent configuration or Provider capability negotiation is not an authorization decision.

Grants do not automatically transfer across Tool versions or delegated Agents; applicable I policy governs grant scope and validity.

## 6. Authenticated Caller and trusted transport

Authenticated Caller derives only from the trusted `TransportContext` established for the current request.

C passes that context to the authorization boundary without replacing it with ordinary request-parameter identity claims.

Client parameters, Tool arguments, Agent messages and Provider output cannot establish, override or impersonate Authenticated Caller.

## 7. Per-dispatch authorization

Authorization is evaluated for every dispatch using current trusted caller/Principal context and the concrete action, resource and scope.

The Tool host/runtime enforces the applicable authorization decision at the execution boundary before the protected operation.

A prior authorization result is not a blanket grant for later dispatch unless I's controlling policy explicitly defines the reuse scope and validity.

`tools/list` visibility, catalog discovery, Tool possession, Provider negotiation and prior successful `tools/call` do not establish authorization.

## 8. Unknown Tool and fail-closed behavior

When Tool identity is unknown, ambiguous, unavailable in the authoritative catalog or cannot be bound to the requested definition/version, C fails closed.

Do not execute an unknown Tool, silently substitute a similarly named Tool or accept a client/Agent/Provider definition as fallback authority.

## 9. Execution result and side-effect state

Invocation outcome is separate from observed/inferred side-effect state.

Preserve `UNKNOWN` or partial side-effect state when evidence cannot establish whether an external effect occurred.

Record a side-effect state only when Tool host or other applicable evidence substantiates the assigned meaning.

A timeout, transport failure, cancellation request or missing response alone does not prove that no side effect occurred.

Compensation is not confirmed rollback unless the external system confirms resulting state.

## 10. Retry, idempotency and reconciliation

Retry safety is evaluated against the same Attempt's recorded dispatch, execution and side-effect evidence.

A retry of an idempotent write uses the same stable Tool operation key and receiver semantics documented for that operation.

After timeout or response loss for a non-idempotent write, reconciliation is required before another execution attempt is treated as safe.

Partial/unknown side effects remain explicit; do not report atomic success while unresolved.

Cancellation does not undo an external effect that has already completed.

## 11. Brain and Canonical Memory boundary

Tool result observation, candidate submission, Brain Commit and G Applied remain separate outcomes.

A Tool-derived candidate preserves available source references, execution identity, result digest, event time and observed/recorded time.

The Brain-owned boundary revalidates applicable authorization and current Forget/scope predicates at submission and Commit under controlling Owner contracts.

A Tool cannot directly modify Canonical Memory rows, advance canonical lifecycle state, fabricate Evidence/Applied attestations or claim Forget completion.

Tool success or Tool result is not proof of Brain Commit or G Applied.

## 12. MCP-specific boundary

Tool descriptions and annotations from an untrusted Server remain untrusted input when passed to an Agent or authorization evaluator.

The Host obtains applicable explicit user consent before Tool invocation where controlling MCP/Host requirements require consent.

MCP capability negotiation, `tools/list` or Tool description is not an authorization grant.

## 13. BMCP phase boundary

During Phase 1, BMCP integration remains read-only.

Phase 2 write behavior and multi-Agent Principal Registry behavior remain gated to Phase 2 and applicable Owner-controlled authorization/protocol decisions.

Phase 1 read access, Tool capability or Agent configuration does not establish Phase 2 write permission or Principal Registry availability.

The controlling architecture reference is `13-engineering-decisions/architecture-freeze-v3-contract.md`.

## 14. Observability and Audit boundary

Operational Traces/Logs are distinct from evidence covered by an applicable immutable Audit guarantee.

Ordinary Trace, application Log or Correlation record is not immutable Audit evidence unless the applicable Owner and Storage guarantees establish that property.

## 15. Normative requirements

The following are C-owned integration requirements. They do not transfer I, H, D, Storage or Tool Catalog authority to C.

### MUST

- **[TR1C-MUST-01]** Tool Identity is independently identifiable and distinct from Agent, Provider, Principal and execution identity.
- **[TR1C-MUST-02]** Preserve proposed invocation, authorized dispatch, execution attempt, side effect and observed result as distinct.
- **[TR1C-MUST-03]** The Tool Catalog is the single authoritative source for registered Tool identity, definition and version.
- **[TR1C-MUST-04]** Bind each dispatch to the specific Tool Catalog identity and definition/version.
- **[TR1C-MUST-05]** Capability declarations are descriptive; obtain applicable authorization from I.
- **[TR1C-MUST-06]** Authenticated Caller derives only from trusted `TransportContext` for the current request.
- **[TR1C-MUST-07]** Pass authenticated caller context to authorization without replacing it with ordinary request identity claims.
- **[TR1C-MUST-08]** Evaluate authorization for every dispatch using current trusted caller/Principal, action, resource and scope.
- **[TR1C-MUST-09]** Tool host/runtime enforces authorization at the execution boundary before the protected operation.
- **[TR1C-MUST-10]** Fail closed for unknown, ambiguous, unavailable or incorrectly bound Tool identity.
- **[TR1C-MUST-11]** Record Tool invocation outcome separately from observed/inferred side-effect state.
- **[TR1C-MUST-12]** Preserve `UNKNOWN` or partial side-effect state when evidence cannot establish the external effect.
- **[TR1C-MUST-13]** Record side-effect state only when applicable evidence substantiates its meaning.
- **[TR1C-MUST-14]** Evaluate retry safety against the same Attempt's dispatch, execution and side-effect evidence.
- **[TR1C-MUST-15]** Retry of an idempotent write uses the same stable Tool operation key and documented receiver semantics.
- **[TR1C-MUST-16]** After timeout/response loss for non-idempotent write, reconcile before treating another attempt as safe.
- **[TR1C-MUST-17]** Retain partial/unknown side-effect state; do not report atomic success while unresolved.
- **[TR1C-MUST-18]** Keep Tool result, candidate submission, Brain Commit and G Applied separate.
- **[TR1C-MUST-19]** Preserve available source references, execution identity, result digest, event time and observed/recorded time for Tool-derived candidates.
- **[TR1C-MUST-20]** Brain-owned boundary revalidates applicable authorization and current Forget/scope predicates at submission and Commit.
- **[TR1C-MUST-21]** Treat descriptions and annotations from untrusted Servers as untrusted input.
- **[TR1C-MUST-22]** Obtain applicable explicit user consent where controlling MCP/Host requirements require it.
- **[TR1C-MUST-23]** Phase 1 BMCP integration remains read-only.
- **[TR1C-MUST-24]** Phase 2 write and multi-Agent Principal Registry behavior remain gated to Phase 2 and applicable Owner decisions.
- **[TR1C-MUST-25]** Distinguish operational traces/logs from evidence covered by an immutable Audit guarantee.

### MUST NOT

- **[TR1C-MUSTNOT-01]** Do not infer Tool Identity from Agent, Provider or Principal identity or treat identities as interchangeable.
- **[TR1C-MUSTNOT-02]** Do not create competing authoritative Tool definitions from prompts, Provider responses, client parameters or untrusted descriptions.
- **[TR1C-MUSTNOT-03]** Capability declaration, Tool listing, annotation or manifest entry is not permission to execute.
- **[TR1C-MUSTNOT-04]** Do not automatically inherit grants across Tool versions or delegated Agents.
- **[TR1C-MUSTNOT-05]** Client parameters, Tool arguments, Agent messages and Provider output cannot establish, override or impersonate Authenticated Caller.
- **[TR1C-MUSTNOT-06]** Do not reuse prior authorization as a blanket later grant unless I policy explicitly defines scope and validity.
- **[TR1C-MUSTNOT-07]** Do not infer authorization from `tools/list`, discovery, Tool possession, Provider negotiation or prior successful invocation.
- **[TR1C-MUSTNOT-08]** Do not execute unknown Tool, silently substitute a similarly named Tool or accept client/Agent/Provider definition as fallback authority.
- **[TR1C-MUSTNOT-09]** Do not infer no side effect solely from timeout, transport failure, cancellation request or missing response.
- **[TR1C-MUSTNOT-10]** Do not treat compensation as confirmed rollback without external confirmation.
- **[TR1C-MUSTNOT-11]** Do not blindly retry a non-idempotent write after timeout, response loss or ambiguous execution.
- **[TR1C-MUSTNOT-12]** Do not treat cancellation as undoing an external effect that already completed.
- **[TR1C-MUSTNOT-13]** Tool must not directly modify Canonical Memory rows, advance canonical lifecycle, fabricate Evidence/Applied attestations or claim Forget completion.
- **[TR1C-MUSTNOT-14]** Do not treat Tool success/result as proof of Brain Commit or G Applied.
- **[TR1C-MUSTNOT-15]** MCP capability negotiation, `tools/list` or Tool description is not authorization to invoke.
- **[TR1C-MUSTNOT-16]** Do not infer Phase 2 write permission or Principal Registry availability from Phase 1 read access, Tool capability or Agent configuration.
- **[TR1C-MUSTNOT-17]** Do not describe ordinary Trace, application Log or Correlation record as immutable Audit evidence without applicable Owner and Storage guarantees.

## 16. 完整中文版本

**Owner：** C — Agent 集成。C 负责 Agent/Inference Attempt 关联以及 Provider/Tool 交接证据；I 负责 Principal/Action/Resource/Scope 授权、Grant、Delegation 与 Revocation；Tool Catalog Owner 负责权威 Tool 定义和 Catalog 生命周期；H 负责 BMCP/MCP Protocol 与 Wire 决策；D 负责生命周期与 Forget；Storage 负责持久化。准确的 Tool Catalog Owner 仍由仓库 Owner 分配决定，本文件不将 Catalog 所有权转移给 C。
**证据层：** PROPOSED；仅文档存在这一事实为 REPOSITORY_OBSERVED。

本文件定义 Tool 身份、发现、授权、Dispatch、执行、副作用、结果、Retry 与 Brain 提交边界；它约束 C 集成行为，不冻结 I 授权政策、H BMCP/MCP Wire Contract、Tool Host 实现、D 规范 Memory 生命周期或 Storage 保证。Tool 可以是进程内函数、沙箱进程、远程服务、MCP Server Tool 或托管 Provider Tool。

Agent 身份表示请求/提议操作的 Agent；Provider 身份表示可能生成或传递 Tool Call Proposal 的 Provider；Principal 身份是 I 认可的授权主体；Tool 身份是独立注册的 Tool 身份；Execution 身份是 Tool Host/Runtime 执行操作时使用的身份；Authenticated Caller 是当前请求经可信传输/认证边界确立的身份。Agent 负责请求 Tool 并解释结果，但不能决定授权；I 决定 Principal/Action/Resource/Scope 授权、Grant、Delegation 与 Revocation，但不决定 Tool 执行结果；C 负责关联及交接证据，但不决定授权或规范 Memory；H、D、Storage 及 Catalog Owner 均保留各自权威。

Tool Catalog 是已注册 Tool 身份、定义和版本的权威来源；每次 Dispatch 必须绑定本次选定的特定 Catalog 身份及定义/版本。Agent Prompt、Provider 响应、客户端参数和不可信描述不能创建竞争性的权威 Tool 定义。发现/列出 Tool 不等于授权。能力声明只描述可用操作，不授予权限。Tool Listing、Annotation、Manifest Entry、Agent 配置或 Provider 能力协商都不是授权决定。Grant 不会自动跨 Tool 版本或委托 Agent 转移，适用 I 政策决定 Grant 的范围和有效性。

Authenticated Caller 只能来自当前请求可信 `TransportContext`。C 必须将该上下文传递给授权边界，不得用普通 Request 参数身份声明替换它。客户端参数、Tool 参数、Agent 消息和 Provider 输出不能建立、覆盖或冒充 Authenticated Caller。每次 Dispatch 都必须使用当前可信 Caller/Principal 上下文及具体 Action、Resource、Scope 重新评估授权；Tool Host/Runtime 必须在受保护操作之前、执行边界处执行适用授权决定。除非 I 的控制政策明确规定复用范围和有效期，否则先前授权不是后续 Dispatch 的通用 Grant。`tools/list` 可见性、Catalog 发现、持有 Tool、Provider 协商或之前成功的 `tools/call` 均不构成授权。

若 Tool 身份未知、有歧义、在权威 Catalog 中不可用，或无法绑定到请求的定义/版本，C 必须 Fail Closed。不得执行未知 Tool、静默替换为相似名称 Tool，或接受客户端/Agent/Provider 定义作为回退权威。调用结果与观察/推断的副作用状态必须分开。证据无法确定外部效果时，必须保留 `UNKNOWN` 或部分副作用状态；只有 Tool Host 或其他适用证据能支持其含义时，才能记录副作用状态。单独的 Timeout、传输失败、取消请求或响应缺失不能证明未发生副作用。除非外部系统确认结果状态，否则补偿不等于已确认回滚。

Retry 安全性必须依据同一 Attempt 已记录的 Dispatch、执行及副作用证据评估。幂等写入的 Retry 必须使用同一稳定 Tool Operation Key 和该操作文档规定的接收方语义。非幂等写入发生 Timeout 或响应丢失后，必须先协调，再将另一次执行视为安全。部分/未知副作用必须明确保留；未解决时不得报告原子成功。Cancellation 不会撤销已经完成的外部效果。

Tool 结果观察、Candidate 提交、Brain Commit 与 G Applied 是不同结果。Tool 派生 Candidate 必须保留可用源引用、执行身份、结果 Digest、事件时间及观察/记录时间。Brain 所有的边界必须根据控制性 Owner Contract，在提交及 Commit 时重新验证适用授权和当前 Forget/Scope 前置条件。Tool 不得直接修改 Canonical Memory 行、推进规范生命周期状态、伪造 Evidence/Applied Attestation 或声称 Forget 完成。Tool 成功或 Tool 结果不证明 Brain Commit 或 G Applied。来自不可信 Server 的 Tool 描述与 Annotation 在传递给 Agent 或授权评估器时仍是不可信输入；在控制性 MCP/Host 要求需要用户同意时，Host 必须在调用 Tool 前取得适用的明确用户同意。MCP 能力协商、`tools/list` 或 Tool 描述不是授权 Grant。

Phase 1 期间 BMCP 集成保持只读。Phase 2 写行为及多 Agent Principal Registry 行为仍受 Phase 2 与适用 Owner 控制的授权/协议决策门控。Phase 1 读取权限、Tool 能力或 Agent 配置不建立 Phase 2 写权限或 Principal Registry 可用性。运行 Trace/Log 与适用不可变 Audit 保证覆盖的证据必须区分；除非适用 Owner 和 Storage 保证确立该属性，否则普通 Trace、应用 Log 或 Correlation 记录不是不可变 Audit 证据。

### 规范要求 — MUST

- **[TR1C-MUST-01]：** Tool Identity 必须可独立识别，并与 Agent、Provider、Principal 及 Execution Identity 区分。
- **[TR1C-MUST-02]：** 必须分别保留提议的调用、已授权 Dispatch、执行 Attempt、副作用和观察结果。
- **[TR1C-MUST-03]：** Tool Catalog 必须是已注册 Tool 身份、定义和版本的唯一权威来源。
- **[TR1C-MUST-04]：** 每次 Dispatch 必须绑定特定 Tool Catalog 身份及定义/版本。
- **[TR1C-MUST-05]：** 能力声明仅具描述性；必须从 I 获得适用授权。
- **[TR1C-MUST-06]：** Authenticated Caller 只能来源于当前 Request 的可信 `TransportContext`。
- **[TR1C-MUST-07]：** 必须将已认证 Caller 上下文传递给授权边界，不得用普通 Request 身份声明替换。
- **[TR1C-MUST-08]：** 每次 Dispatch 都必须使用当前可信 Caller/Principal、Action、Resource 和 Scope 评估授权。
- **[TR1C-MUST-09]：** Tool Host/Runtime 必须在受保护操作前、执行边界处强制执行授权。
- **[TR1C-MUST-10]：** Tool 身份未知、有歧义、不可用或绑定错误时必须 Fail Closed。
- **[TR1C-MUST-11]：** 必须分别记录 Tool 调用结果与观察/推断的副作用状态。
- **[TR1C-MUST-12]：** 证据无法确定外部效果时，必须保留 `UNKNOWN` 或部分副作用状态。
- **[TR1C-MUST-13]：** 只有适用证据能够支持其含义时，才可记录副作用状态。
- **[TR1C-MUST-14]：** 必须根据同一 Attempt 的 Dispatch、执行及副作用证据评估 Retry 安全性。
- **[TR1C-MUST-15]：** 幂等写入的 Retry 必须使用相同稳定 Tool Operation Key 及文档规定的接收方语义。
- **[TR1C-MUST-16]：** 非幂等写入发生 Timeout/响应丢失后，必须先协调，才能将另一次 Attempt 视为安全。
- **[TR1C-MUST-17]：** 必须保留部分/未知副作用状态；未解决时不得报告原子成功。
- **[TR1C-MUST-18]：** 必须将 Tool 结果、Candidate 提交、Brain Commit 与 G Applied 分开。
- **[TR1C-MUST-19]：** Tool 派生 Candidate 必须保留可用源引用、执行身份、结果 Digest、事件时间及观察/记录时间。
- **[TR1C-MUST-20]：** Brain 所有的边界必须在提交与 Commit 时重新验证适用授权和当前 Forget/Scope 前置条件。
- **[TR1C-MUST-21]：** 必须将不可信 Server 的描述与 Annotation 作为不可信输入处理。
- **[TR1C-MUST-22]：** 控制性 MCP/Host 要求需要明确用户同意时，必须取得该同意。
- **[TR1C-MUST-23]：** Phase 1 BMCP 集成必须保持只读。
- **[TR1C-MUST-24]：** Phase 2 写入和多 Agent Principal Registry 行为必须继续受 Phase 2 及适用 Owner 决策门控。
- **[TR1C-MUST-25]：** 必须区分运行 Trace/Log 与不可变 Audit 保证覆盖的证据。

### 规范要求 — MUST NOT

- **[TR1C-MUSTNOT-01]：** 不得从 Agent、Provider 或 Principal 身份推断 Tool Identity，也不得将这些身份视为可互换。
- **[TR1C-MUSTNOT-02]：** 不得根据 Prompt、Provider 响应、客户端参数或不可信描述创建竞争性的权威 Tool 定义。
- **[TR1C-MUSTNOT-03]：** 能力声明、Tool Listing、Annotation 或 Manifest Entry 不构成执行许可。
- **[TR1C-MUSTNOT-04]：** 不得在 Tool 版本或委托 Agent 之间自动继承 Grant。
- **[TR1C-MUSTNOT-05]：** 客户端参数、Tool 参数、Agent 消息及 Provider 输出不得建立、覆盖或冒充 Authenticated Caller。
- **[TR1C-MUSTNOT-06]：** 除非 I 政策明确规定范围和有效性，否则不得将先前授权作为后续调用的通用 Grant。
- **[TR1C-MUSTNOT-07]：** 不得从 `tools/list`、发现、持有 Tool、Provider 协商或先前成功调用推断授权。
- **[TR1C-MUSTNOT-08]：** 不得执行未知 Tool、静默替换相似名称 Tool，或接受客户端/Agent/Provider 定义作为回退权威。
- **[TR1C-MUSTNOT-09]：** 不得仅凭 Timeout、传输失败、取消请求或响应缺失推断没有发生副作用。
- **[TR1C-MUSTNOT-10]：** 未经外部确认，不得将补偿视为已确认回滚。
- **[TR1C-MUSTNOT-11]：** 非幂等写入在 Timeout、响应丢失或执行状态不明确后不得盲目重试。
- **[TR1C-MUSTNOT-12]：** 不得将 Cancellation 视为撤销已完成的外部效果。
- **[TR1C-MUSTNOT-13]：** Tool 不得直接修改 Canonical Memory 行、推进规范生命周期、伪造 Evidence/Applied Attestation 或声称 Forget 完成。
- **[TR1C-MUSTNOT-14]：** 不得将 Tool 成功/结果视为 Brain Commit 或 G Applied 的证明。
- **[TR1C-MUSTNOT-15]：** MCP 能力协商、`tools/list` 或 Tool 描述不构成调用授权。
- **[TR1C-MUSTNOT-16]：** 不得从 Phase 1 读取权限、Tool 能力或 Agent 配置推断 Phase 2 写权限或 Principal Registry 可用。
- **[TR1C-MUSTNOT-17]：** 若没有适用 Owner 与 Storage 保证，不得将普通 Trace、应用 Log 或 Correlation 记录描述为不可变 Audit 证据。

**证据/裁决边界：** 本文件是 C 所有的集成语义提案，不将 I、H、D、Storage 或 Tool Catalog 权威转移给 C。Phase 1 BMCP 为只读；Phase 2 写入仍受门控。C 不裁定授权、规范 Memory、Tool Catalog 所有权、生命周期、持久化或 Applied。未经相应 Owner 批准的事项不得表述为已冻结或已实现。

## 17. Removed clauses

| Clause ID | Reason |
|---|---|
| None | TR1C-MUST-01–25 and MUSTNOT-01–17 all retained. |

## 18. Change log

M12 documentation convergence: PR #2888 / AID-2027-042. Full session evidence: `14-ai-development/work-items/AID-2027-042/session-evidence.md`.
