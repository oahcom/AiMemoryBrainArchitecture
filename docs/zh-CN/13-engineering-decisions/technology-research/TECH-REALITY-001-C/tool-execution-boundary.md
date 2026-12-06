# Tool 执行边界

## 1. 目的与状态

本文件定义 Tool 身份、发现、授权、Dispatch、执行、副作用、结果、重试和 Brain 提交的集成边界。

**状态：** C 拥有的集成语义提案；尚未跨 Owner 冻结 Wire Contract。

本文件约束 C 的集成行为，不冻结 I 的授权策略、H 的 BMCP/MCP Wire Contract、Tool Host 实现细节、D 的规范 Memory 生命周期或 Storage 保证。

## 2. 定义与身份

Tool 是由 Agent 调用、具有独立身份的能力。它可以是进程内函数、沙箱进程、远程服务、MCP Server Tool 或 Provider 托管 Tool。

以下身份彼此独立：

- **Agent Identity：** 请求或提出操作的 Agent 身份。
- **Provider Identity：** 可能生成或传输 Tool Call Proposal 的 Provider 身份。
- **Principal Identity：** I 认可的授权主体身份。
- **Tool Identity：** 被调用 Tool 的独立注册身份。
- **Execution Identity：** Tool Host/Runtime 实际执行操作时使用的身份。
- **Authenticated Caller：** 由当前请求的可信 Transport/Authentication 边界建立的调用方身份。

**[TR1C-MUST-01]** Tool Identity MUST 能够独立识别，并且 MUST 与 Agent Identity、Provider Identity、Principal Identity 和 Execution Identity 保持区分。

**[TR1C-MUST-02]** C MUST 保留 Tool Invocation Proposal、Authorized Dispatch、Execution Attempt、副作用和观察结果之间的区别。

**[TR1C-MUSTNOT-01]** C MUST NOT 从 Agent、Provider 或 Principal Identity 推断 Tool Identity，也不得将这些身份视为可互换身份。

## 3. 权威与所有权划分

- **Agent：** 决定是否请求 Tool，并解释返回结果。Agent 请求本身不是授权。
- **I：** 拥有 Principal/Action/Resource/Scope 授权、Capability Grant、Delegation 和 Revocation。I 的决定是授权方面的权威依据。
- **C：** 记录调用与 Agent/Inference Attempt 的关联，以及 Provider/Tool Handoff 证据。C 不负责授权操作。
- **Tool Catalog Owner：** 拥有权威 Tool 定义和 Catalog 生命周期。确切 Owner 和实现仍由仓库的 Owner 分配决定；本文件不将 Catalog 所有权转移给 C。
- **Tool Host/Runtime：** 执行边界控制，包括适用的 Sandbox、Credentials、Network/Filesystem 限制和结果捕获。
- **D：** 拥有 Canonical Memory 变更和生命周期。Tool 不能通过直接写入规范 Storage 绕过 D。
- **H：** 拥有 BMCP Wire 和 Adapter Protocol。C 的 Dispatch 模型不冻结 H 的 Protocol。
- **Storage：** 拥有持久化机制和保证。

以上均为对控制权 Owner 的引用。本文件陈述 C 必须遵守的约束，不决定其他 Owner 的实现或策略。

## 4. Tool Catalog 与发现

Tool Discovery 和执行必须使用一致的身份与定义来源。Catalog Entry 描述 Tool 身份，以及 Dispatch 计划调用的定义/版本。Tool Description 和 Annotation 是数据，不是授权证据。

**[TR1C-MUST-03]** Tool Catalog MUST 是集成边界用于注册 Tool Identity、Definition 和 Version 的唯一权威事实来源。

**[TR1C-MUST-04]** C MUST 将每次 Dispatch 绑定到该次 Dispatch 所选定的特定 Tool Catalog Identity 和 Definition/Version。

**[TR1C-MUSTNOT-02]** C MUST NOT 根据 Agent Prompt、Provider Response、Client Parameter 或不可信 Tool Description 创建相互竞争的权威 Tool Definition。

## 5. Capability Declaration 不等于授权

版本化 Tool Manifest SHOULD 描述 Tool 声明的能力，包括：

- Tool Identity 和 Version。
- Input 和 Output Schema。
- Read/Write Resource Class。
- External Side-Effect Class。
- Network Destination 和 Filesystem Root。
- 请求的 Memory/Context Access。
- Execution Environment。
- Timeout 和 Cancellation Behavior。
- Idempotency Support。
- Evidence/Reporting Capability。
- Secret Requirement。

Manifest 描述 Tool 声明具备或设计用于执行的能力。I 决定是否向某 Principal 授予特定 Action、Resource 和 Scope 下的能力。

**[TR1C-SHOULD-01]** 版本化 Tool Manifest SHOULD 声明本节列出的能力与执行属性，以便 Catalog Review 和授权评估具有明确输入。

**[TR1C-MUST-05]** C MUST 将 Capability Declaration 视为描述性输入，并 MUST 从 I 获取适用的授权决定。

**[TR1C-MUSTNOT-03]** C MUST NOT 将已声明的 Capability、Tool Listing、Tool Annotation 或 Manifest Entry 视为执行许可。

**[TR1C-MUSTNOT-04]** C MUST NOT 在 Tool Version 或 Delegated Agent 之间自动继承 Grant；适用 Grant 仍受 I 的授权规则约束。

## 6. Authenticated Caller 与可信 Transport Context

用于授权的 Caller Identity 必须在可信 Transport/Authentication 边界建立。客户端可以携带请求数据，但客户端提供的字段不是 Caller Identity 的证明。

`TransportContext` 是 Transport/Authentication Layer 针对当前请求建立的可信上下文。其确切结构和验证机制由相关 Transport 与 Authorization Owner 控制。

**[TR1C-MUST-06]** Authenticated Caller MUST 只能从当前请求所建立的可信 `TransportContext` 中派生。

**[TR1C-MUST-07]** C MUST 将已认证的 Caller Context 传递给授权边界，不得用普通 Request Parameter 中由 Caller 提供的身份声明替换它。

**[TR1C-MUSTNOT-05]** Client-Supplied Parameter、Tool Argument、Agent Message 和 Provider Output MUST NOT 建立、覆盖或冒充 `AuthenticatedCaller`。

## 7. 每次 Dispatch 的授权

Tool Call Proposal 是执行操作的请求，不是权限授予。必须针对具体 Dispatch，使用适用的 Principal、Action、Resource、Scope、Policy State 和当前授权证据评估授权。

授权必须在执行边界检查，不能从此前的 Discovery、先前 Dispatch 或 Agent 持有 Tool Reference 推断。

**[TR1C-MUST-08]** C MUST 针对每次 Dispatch，使用当前可信 Caller/Principal Context 以及具体 Action、Resource 和 Scope 触发授权评估。

**[TR1C-MUST-09]** Tool Host/Runtime MUST 在执行受保护操作之前，于执行边界强制执行适用的授权决定。

**[TR1C-MUSTNOT-06]** 除非 I 的控制策略明确规定了复用范围和有效期，否则 C MUST NOT 将先前的授权结果复用为后续 Dispatch 的通用 Grant。

**[TR1C-MUSTNOT-07]** C MUST NOT 从 `tools/list` 可见性、Catalog Discovery、Tool 持有、Provider Capability Negotiation 或先前成功的 `tools/call` 推断授权。

## 8. 未知 Tool 与 Fail-Closed 行为

Dispatch 在执行前必须解析为已知的 Tool Catalog Identity 和 Definition/Version。若无法解析身份、定义或适用授权状态，不代表可以猜测或执行替代项。

**[TR1C-MUST-10]** 当请求的 Tool Identity 未知、存在歧义、不在权威 Catalog 中，或无法绑定到请求的 Definition/Version 时，C MUST fail closed。

**[TR1C-MUSTNOT-08]** C MUST NOT 执行未知 Tool、静默替换为名称相似的 Tool，或将客户端/Agent/Provider 提供的 Definition 作为备用权威来源。

## 9. 执行结果与副作用状态

Tool Invocation Result 与外部副作用状态是不同记录。Tool 可能在副作用已经发生后返回错误，也可能在外部效果尚未经过独立确认前返回成功，或者在目标系统已接受操作后丢失响应。

仅在 Tool Host 能够证明其语义时，才记录以下副作用标签：

- `NOT_STARTED`
- `ADMITTED`
- `EXECUTING`
- `EFFECT_POSSIBLE`
- `EFFECT_CONFIRMED`
- `EFFECT_REJECTED`
- `UNKNOWN`
- `COMPENSATION_REQUESTED`
- `COMPENSATED`

这些是 C 的研究标签，不是 H 的 Wire Enum。除非外部系统确认目标状态已恢复，否则 Compensation 不等于 Rollback。

**[TR1C-MUST-11]** C MUST 将 Tool Invocation Outcome 与观察到或推断出的 Side-Effect State 分开记录。

**[TR1C-MUST-12]** 当现有证据无法确定外部效果是否发生时，C MUST 在可获得的情况下保留 `UNKNOWN` 或 Partial Side-Effect State。

**[TR1C-MUST-13]** C MUST 仅在 Tool Host 或其他适用证据能够证明所赋予状态的含义时，才记录该 Side-Effect State。

**[TR1C-MUSTNOT-09]** C MUST NOT 仅凭 Timeout、Transport Failure、Cancellation Request 或缺失的 Tool Response 推断副作用没有发生。

**[TR1C-MUSTNOT-10]** 除非外部系统确认最终状态，否则 C MUST NOT 将 Compensation 视为已确认的 Rollback。

## 10. 重试、幂等性与对账

重试行为取决于操作的副作用类别，以及同一 Attempt 可获得的证据：

- 只读确定性 Tool 在有限策略下，且确认该操作不可能产生副作用后，可以重试。
- 幂等写入只有在使用相同稳定 Operation Key 且接收端语义有文档说明时，才可以重试。
- 非幂等写入在 Timeout 或 Response Loss 后，必须根据情况通过外部系统或人工介入进行对账。
- 部分或未知副作用在完成对账前，必须保持 Partial 或 Unknown。
- Cancellation 不会撤销已经完成的外部效果。

**[TR1C-MUST-14]** C 在发起重试前 MUST 根据同一 Attempt 已记录的 Dispatch、Execution 和 Side-Effect Evidence 评估重试安全性。

**[TR1C-MUST-15]** 幂等写入的重试 MUST 使用相同的稳定 Tool Operation Key，以及该操作文档化的接收端语义。

**[TR1C-MUST-16]** 非幂等写入发生 Timeout 或 Response Loss 后，C MUST 要求先完成对账，才能将另一次执行尝试视为安全。

**[TR1C-MUST-17]** C MUST 保留 Partial 或 Unknown Side-Effect State；在副作用结果仍未解决时 MUST NOT 报告 Atomic Success。

**[TR1C-MUSTNOT-11]** C MUST NOT 在 Timeout、Response Loss 或执行结果不明确后盲目重试非幂等写入。

**[TR1C-MUSTNOT-12]** C MUST NOT 将 Cancellation 视为撤销已经完成的外部效果。

**[TR1C-SHOULD-02]** 对只读确定性 Tool，C SHOULD 使用有限重试策略，并在重试前验证该操作的只读副作用分类。

## 11. Brain 与 Canonical Memory 边界

Tool 可以提交包含来源引用、执行身份、结果 Digest、Event Time 和观察/记录时间的候选内容。候选提交不会授予 Tool 修改规范 Memory 的权力。

D 拥有规范 Memory 变更和生命周期。Brain 根据控制性 D/I Contract，在提交和 Commit 时重新验证适用授权以及当前 Forget/Scope Predicate。

**[TR1C-MUST-18]** C MUST 将 Tool Result Observation、Candidate Submission、Brain Commit 和 G Applied 作为不同结果保留。

**[TR1C-MUST-19]** C 提交 Tool 派生候选时 MUST 保留可获得的来源引用、执行身份、结果 Digest、Event Time 和观察/记录时间。

**[TR1C-MUST-20]** Brain 所拥有的边界 MUST 根据控制性 Owner Contract，在提交和 Commit 时重新验证适用授权以及当前 Forget/Scope Predicate。

**[TR1C-MUSTNOT-13]** Tool MUST NOT 直接修改 Canonical Memory Row、推进规范生命周期状态、伪造 Evidence/Applied Attestation 或声明 Forget 已完成。

**[TR1C-MUSTNOT-14]** C MUST NOT 将 Tool Success 或 Tool Result 视为 Brain Commit 或 G Applied 的证明。

## 12. MCP 专项边界

MCP 定义 Host、Client 和 Server 角色，并提供发现和调用 Tool 的 Protocol。从不可信 Server 接收的 Tool Description 和 Annotation 仍是不可信数据。Tool 可能代表任意代码执行；Host 的 Consent 和 Authorization 责任不会被 Protocol Discovery 或 Capability Negotiation 取代。

确切的 MCP Version 和 Wire Behavior 仍受 H 的 Protocol 所有权约束。此处陈述约束 C 的集成映射，不重新定义 MCP 或 H 的 Protocol。

**[TR1C-MUST-21]** C MUST 将来自不可信 Server 的 Tool Description 和 Annotation 视为不可信输入，并在将其传递给 Agent 或授权评估器时保留该信任限制。

**[TR1C-MUST-22]** 在控制性 MCP/Host 要求明确同意的情况下，Host 在调用 Tool 前 MUST 取得适用的明确用户同意。

**[TR1C-MUSTNOT-15]** C MUST NOT 将 MCP Capability Negotiation、`tools/list` 或 Tool Description 视为调用 Tool 的授权 Grant。

## 13. BMCP 阶段边界

BMCP 阶段区分约束集成行为，并仍受 H 的控制性 Protocol Contract 约束。

**[TR1C-MUST-23]** 在 Phase 1 期间，BMCP 集成 MUST 保持只读。

**[TR1C-MUST-24]** Phase 2 写入行为和多 Agent Principal Registry 行为 MUST 保持在 Phase 2 门禁之内，并遵循适用 Owner 控制的授权与 Protocol 决定。

**[TR1C-MUSTNOT-16]** C MUST NOT 根据 Phase 1 只读访问、Tool Capability 或 Agent Configuration 推断 Phase 2 写入权限或多 Agent Principal Registry 已可用。

## 14. 可观测性与审计边界

Trace 数据和普通应用日志用于诊断与关联。它们的存在本身并不会使其成为不可变审计证据。权威审计和保留保证仍由适用 Owner 与 Storage Contract 决定。

**[TR1C-MUST-25]** C MUST 区分运行 Trace/Log 与明确受到适用不可变审计保证覆盖的证据。

**[TR1C-MUSTNOT-17]** 除非适用 Owner 和 Storage 保证确立了该属性，否则 C MUST NOT 将普通 Trace、应用日志或关联记录描述为不可变审计证据。

## 15. 明确的非等价关系摘要

以下区别属于规范性要求：

- Tool Identity 独立于 Agent、Provider 和 Principal Identity。
- Capability 描述 Tool 能做什么，不授予执行权限。
- Authenticated Caller 只能来自可信 `TransportContext`。
- Tool Catalog 是 Tool Identity 和 Definition 的唯一权威事实来源。
- 每次 Dispatch 都必须接受当前授权评估。
- 未知 Tool 必须 Fail Closed。
- Tool Invocation Outcome 和 Side-Effect State 是不同记录。
- 重试安全性取决于同一 Attempt 的副作用证据和幂等语义。
- `tools/list` 可见性不授权 `tools/call`。
- `Tool Success ≠ Brain Commit`。
- Phase 1 BMCP 只读；Phase 2 写入和多 Agent Principal Registry 行为仍受阶段门禁约束。
- Trace/普通日志默认不是不可变审计证据。
