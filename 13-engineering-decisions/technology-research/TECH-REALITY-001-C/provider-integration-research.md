# Provider Integration Research

**Document:** `TECH-REALITY-001-C`  
**Status:** Research baseline; not an implementation approval  
**Research evidence cut-off:** 2026-12-06  
**Purpose:** Record provider and agent-framework integration realities without turning API-shape compatibility into semantic guarantees or freezing decisions owned by other architecture areas.

## 1. Evidence and status model

Every capability statement in this document carries one of these evidence labels:

- `OFFICIAL_DOC_VERIFIED` — the stated behavior is described in an official provider, project, or protocol document inspected for this research. This verifies only the stated documentation claim; it does not prove that a particular deployed version behaves identically.
- `REPOSITORY_OBSERVED` — the stated fact was observed in a repository checkout or its recorded artifacts. It does not establish behavior outside that inspected checkout.
- `NOT_VERIFIED` — no sufficient evidence was obtained for the statement. It is an open verification item, not a positive or negative capability claim.

Documentation verification and runtime verification are separate. A documented endpoint is not evidence that this repository has integrated it, that a selected model supports it, or that the behavior passes conformance tests.

Version and license status are recorded independently from capability status. A moving documentation page, `main` branch, or API version header does not establish a pinned SDK release or a license approval.

### 1.1 Scope of this research

This is a desk-research and repository-inspection baseline. It is not a provider certification, benchmark, security review, dependency approval, or production readiness assessment.

`REPOSITORY_OBSERVED`: the inspected repository checkout contains the prior research artifact at this path. No live request was made to an external model provider for this research pass. No provider-specific latency, cache hit rate, timeout behavior, retry behavior, cancellation behavior, or model-output conformance result was measured.

All runtime measurements not explicitly evidenced below are **NOT YET MEASURED**.

## 2. Provider capability matrix

The matrix records documented integration surfaces, not a promise of semantic equivalence. Each row's capability label applies only to the documented facts in that row.

| Provider / runtime | Documented capability observations | Evidence status | Version status | License status |
|---|---|---|---|---|
| OpenAI Responses API | Responses API documentation describes streaming and tool/function-call flows. Structured Outputs supports a constrained JSON Schema surface; this must not be read as support for every JSON Schema keyword or every model. | `OFFICIAL_DOC_VERIFIED` | `NOT_VERIFIED` — exact API compatibility date, SDK package release, and model snapshot for a deployment must be pinned separately. | `NOT_VERIFIED` — no dependency/license approval is made here. |
| Anthropic Messages API | The inspected Messages reference identifies API version `2026-10-21`, `POST /v1/messages`, SSE streaming, message/model/stop-reason/usage fields, and client-executed `tool_use` / `tool_result` exchanges. Batch cancellation may leave already-running non-interruptible requests to complete. | `OFFICIAL_DOC_VERIFIED` | `NOT_VERIFIED` — the documented API version is not a pinned SDK release or a guarantee that every model implements every feature. | `NOT_VERIFIED` — SDK and transitive dependency license review remains open. |
| Google Gemini API | The inspected `streamGenerateContent` documentation exposes response and model metadata, usage metadata, and function-call proposal fields. The function-call proposal is returned to the caller; it does not itself execute the proposed tool. | `OFFICIAL_DOC_VERIFIED` | `NOT_VERIFIED` — the inspected API surface included `v1beta`; exact API, SDK, and model versions require deployment pinning. | `NOT_VERIFIED` — SDK and transitive dependency license review remains open. |
| vLLM | Official serving documentation lists selected OpenAI-compatible endpoints, including Chat Completions, Responses, and Embeddings, with model/task-specific applicability. It documents metrics and warns that `--api-key` does not authenticate every server endpoint, including `/invocations`. | `OFFICIAL_DOC_VERIFIED` | `NOT_VERIFIED` — the documentation's `latest` or `stable` channel is not a pinned server build. | `NOT_VERIFIED` — the exact deployed source revision, build options, and dependency/license inventory have not been approved here. |
| llama.cpp server | Official server documentation lists selected OpenAI-compatible routes, an Anthropic-compatible Messages route, streaming, structured JSON output, multimodal paths, and function/tool calling. Tool use can depend on Jinja or a compatible chat template. The project explicitly avoids claiming complete OpenAI API-spec compatibility. | `OFFICIAL_DOC_VERIFIED` | `NOT_VERIFIED` — a moving source branch is not a pinned build or model/template combination. | `NOT_VERIFIED` — license and notices for the exact build and bundled dependencies require separate review. |
| Ollama Chat API | The inspected `/api/chat` documentation describes streaming, optional tools, JSON or JSON Schema output format, completion indicators, timing fields, and token counters. These fields do not establish a universal provider operation identifier or cancellation guarantee. | `OFFICIAL_DOC_VERIFIED` | `NOT_VERIFIED` — exact server release, model artifact, and template are not pinned by this report. | `NOT_VERIFIED` — exact server, model artifact, and dependency license review remains open. |
| Hugging Face Inference Providers | Official routing documentation describes a router that selects a serving provider and can retry another provider after a failure. Provider selection can change with routing policy and availability. This router-level retry is distinct from a client Attempt and from Brain-level idempotency. | `OFFICIAL_DOC_VERIFIED` | `NOT_VERIFIED` — router behavior, provider, model revision, and API surface must be recorded per deployment. | `NOT_VERIFIED` — model, provider, and client SDK licenses are separate review subjects. |
| Generic OpenAI-compatible endpoints | A compatible request shape can reduce transport/client adaptation work. It does not establish equivalent error semantics, streaming event ordering, tool execution, cancellation, idempotency, safety handling, or usage accounting across implementations. | `NOT_VERIFIED` — no universal compatibility contract was established. | `NOT_VERIFIED` | `NOT_VERIFIED` |

### 2.1 Provider capability interpretation

The following distinctions are mandatory when interpreting the matrix:

1. **Request-shape compatibility is not lifecycle compatibility.** An endpoint accepting a familiar JSON request does not prove equivalent response IDs, event ordering, finish reasons, usage fields, or cancellation semantics.
2. **A tool-call object is not a tool execution.** Provider output may propose a function or tool call. The trusted caller/runtime must separately authorize, dispatch, execute, and record the result.
3. **A stream ending is not necessarily a successful inference.** Transport closure, partial output, provider error events, safety blocks, and normal terminal completion require distinct interpretation.
4. **Provider routing is not application idempotency.** A router may retry or change providers without exposing enough information to establish whether an earlier attempt completed or caused an externally visible effect.
5. **Provider-reported usage is provider evidence.** Missing, delayed, estimated, or differently defined usage fields must not be silently normalized into measured token or cost facts.
6. **Model capability is narrower than provider capability.** A provider may expose a feature while a particular model, model revision, region, endpoint, or serving template does not support it.

These are integration constraints, not a declaration that any unverified feature is absent.

## 3. Agent framework and protocol observations

Agent frameworks combine model invocation with some combination of tool dispatch, orchestration, persistence, retries, human approval, and tracing. Those bundled behaviors are useful reference material, but they are not interchangeable with the architecture's provider adapter, execution authority, memory authority, or audit responsibilities.

| Framework / protocol | Documented observation | Evidence status | Version status | License status |
|---|---|---|---|---|
| Hermes Agent | Official architecture documentation describes provider resolution, a model/tool loop, a central tool registry, SQLite-backed session persistence, gateway entrypoints, and profile isolation. It is a complete Agent runtime and a useful architectural reference, not the Brain core. | `OFFICIAL_DOC_VERIFIED` | `NOT_VERIFIED` — no exact source commit or package version is selected here. | `NOT_VERIFIED` — no dependency or license approval is made here. |
| LangGraph | Official interrupt documentation describes checkpointed pause/resume. A node interrupted and resumed may restart from its beginning; side effects before the interrupt therefore need idempotent protection or explicit placement/guarding. | `OFFICIAL_DOC_VERIFIED` | `NOT_VERIFIED` — no exact package version or persistence backend is pinned here. | `NOT_VERIFIED` — exact package and transitive dependency review remains open. |
| PydanticAI | Official documentation describes typed agent/tool interfaces, retry controls, and deferred tool-result patterns. A framework retry budget is not proof that repeating a particular external side effect is safe. | `OFFICIAL_DOC_VERIFIED` | `NOT_VERIFIED` — exact package version and enabled feature set require pinning. | `NOT_VERIFIED` — package and transitive dependency review remains open. |
| OpenAI Agents SDK | Official documentation describes agents, tools, MCP integration, sessions, human-in-the-loop patterns, and built-in tracing. Its tracing documentation describes data/organization constraints, including unavailability under Zero Data Retention policy. | `OFFICIAL_DOC_VERIFIED` | `NOT_VERIFIED` — exact SDK release and API/model compatibility are not pinned here. | `NOT_VERIFIED` — package and transitive dependency review remains open. |
| AutoGen / Microsoft Agent Framework | Microsoft's official migration documentation describes a migration path from AutoGen to Microsoft Agent Framework and documents differences in clients, orchestration, and feature coverage. The two frameworks must not be treated as interchangeable package aliases. | `OFFICIAL_DOC_VERIFIED` | `NOT_VERIFIED` — no exact AutoGen or Agent Framework release is selected here. | `NOT_VERIFIED` — exact package and dependency license review remains open. |
| Model Context Protocol (MCP) | Official protocol documentation describes a protocol for exchanging tools and context between hosts, clients, and servers. MCP is an integration protocol; it does not by itself establish the caller's application authorization, Brain identity authority, or canonical Memory authority. | `OFFICIAL_DOC_VERIFIED` | `NOT_VERIFIED` — protocol revision and SDK compatibility must be pinned and negotiated per integration. | `NOT_VERIFIED` — protocol specification status does not approve any particular SDK or server package license. |

### 3.1 Framework boundaries

- Hermes Agent demonstrates how provider resolution, tools, sessions, and gateway entrypoints can be composed in one runtime. Its implementation choices do not become architecture requirements merely because they are documented.
- LangGraph checkpointing and interrupt behavior demonstrate why resumed orchestration can re-enter code. Side-effect safety remains an application-level property.
- PydanticAI retry controls demonstrate that retries can be framework-managed. They do not establish provider-side deduplication or safe repetition of a mutation.
- OpenAI Agents SDK tracing can aid debugging and workflow observation. It does not replace canonical evidence, retention policy, authorization checks, or an independently governed audit record.
- AutoGen and Microsoft Agent Framework have different and evolving feature surfaces. Migration documentation is evidence of a migration path, not proof of feature parity.
- MCP standardizes an integration surface. Tool discovery or successful `tools/call` does not independently authorize a sensitive action.

## 4. Version, license, and dependency controls

No provider, framework, model, SDK, or transitive dependency is approved for production by this research document.

For each proposed integration, the implementation record must identify:

- Provider and endpoint family.
- SDK package name and exact version, or the exact HTTP client implementation.
- Server version and immutable source/build identifier for self-hosted runtimes.
- Model identifier and immutable model revision where the provider exposes one.
- API version, protocol revision, and negotiated capabilities where applicable.
- License and notice obligations for the package, transitive dependencies, model weights, tokenizer, templates, and any redistributed artifacts.
- Enabled features and known model/provider restrictions.
- Evidence source and the date it was checked.

`NOT_VERIFIED` remains the correct status until the relevant evidence is collected. A provider's general documentation cannot substitute for package metadata, a model card, an immutable source revision, or legal review.

## 5. Adapter boundary and normalized evidence

**Research candidate, not a frozen architecture decision:** use a narrow Brain-facing provider port with provider-specific adapters and an explicit capability declaration. Keep provider-native metadata available through a bounded extension envelope instead of flattening every provider into a falsely uniform contract.

A useful integration record should distinguish the following fields where available:

| Evidence group | Candidate fields | Interpretation |
|---|---|---|
| Logical request | `request_id`, caller/context reference, requested operation | Identifies the application-level request; it is not automatically a provider operation ID. |
| Attempt | `attempt_id`, attempt ordinal, start/end timestamps, retry reason | Identifies one client-side attempt; a router-internal retry may be invisible to the client. |
| Provider/model | provider name, endpoint family, model ID, model revision, region if exposed | Records the serving identity actually reported or selected. |
| Capability | requested capability, declared support, negotiated/observed support | Separates configuration claims from observed behavior. |
| Stream | event type, sequence/order evidence, partial-output marker, terminal marker | Preserves the difference between partial delivery and a completed response. |
| Result | parsed output reference, raw response reference, finish/stop reason | Keeps normalized output linked to provider-native evidence. |
| Failure | transport failure, timeout, rate limit, provider error, refusal, content/safety block, parse failure | Records distinct failure classes instead of collapsing them into a generic inference failure. |
| Usage | input/output/cache token counts, provider-reported cost, measurement source | Records only fields actually supplied and their provenance. |
| Cancellation | cancellation requested, acknowledgement, observed terminal state, reconciliation handle | Separates a cancellation request from proof that provider execution stopped. |
| Native extensions | response IDs, tool-call IDs, safety metadata, modality, batch status, cache details | Retains useful provider-specific evidence without asserting cross-provider equivalence. |

A field may be absent. Absence must remain explicit; it must not be replaced with a guessed identifier, inferred usage value, or fabricated terminal state.

## 6. Failure and completion semantics

Provider-side events must not be confused with successful model inference or successful application work.

- **Transport failure:** the caller did not obtain a trustworthy complete response. The provider may or may not have processed the request.
- **Timeout:** the caller's wait ended. A timeout alone does not prove that provider execution stopped.
- **Rate limiting:** the provider declined or delayed a request under its capacity or policy controls. This is not a completed inference.
- **Provider error:** the provider returned an error or an unusable response. Record the provider-native class and response metadata where available.
- **Content filtering / safety block:** the provider may return a block, refusal, or restricted result. This is a provider outcome, not proof that a normal inference result was produced.
- **Refusal:** a refusal is a response outcome that must remain distinguishable from a successful substantive answer and from a transport failure.
- **Partial stream:** text or events may have been delivered before a failure or interruption. Partial delivery must not be upgraded to completed output.
- **Tool proposal:** a tool-call proposal is not evidence that a tool ran, that it was authorized, or that its side effect committed.

The already-established semantic constraints remain applicable:

- `HANDOFF_ACCEPTED ≠ Inference Completed`.
- `Verified Read ≠ Content Trusted`.
- A provider response, even when successfully parsed, is not by itself proof that downstream policy accepted the content.
- A tool call, handoff, or routing decision is not proof of a committed side effect.
- A provider cancellation request is not proof of cancellation completion.

The adapter should preserve provider-native terminal and failure details and expose normalized classifications without erasing the original evidence.

## 7. Calibration and runtime measurement

The following values are **需实测校准，非全局常量** (require empirical calibration; they are not global constants):

- Prompt-cache activation thresholds, cache breakpoints, cache eligibility, and cache-hit expectations.
- Connection, first-byte, first-token, inter-event, and total request timeouts.
- Retry count, retry eligibility, retry backoff, jitter, and retry budget.
- Rate-limit recovery windows and concurrency limits.
- Streaming buffer limits, partial-output handling, and cancellation/reconciliation windows.
- Batch polling intervals, batch expiry assumptions, and provider-specific recovery windows.
- Token, context-window, and output limits for each model revision.
- Cost estimates and cache discounts for each provider/model/pricing configuration.

No numeric threshold in this document is a cross-provider default. Any proposed numeric value must be accompanied by its measurement scope, provider/model/version, workload, sample size, observation window, failure conditions, and calibration date.

Runtime measurement status for this research pass:

| Measurement | Status |
|---|---|
| Provider latency distribution | `NOT YET MEASURED` |
| First-token latency and streaming cadence | `NOT YET MEASURED` |
| Cache hit rate and cache accounting accuracy | `NOT YET MEASURED` |
| Timeout and cancellation behavior by provider/model | `NOT YET MEASURED` |
| Retry/failover duplication and reconciliation behavior | `NOT YET MEASURED` |
| Rate-limit response and recovery behavior | `NOT YET MEASURED` |
| Refusal/content-filter classification coverage | `NOT YET MEASURED` |
| Tool-call proposal and result round-trip conformance | `NOT YET MEASURED` |
| Usage/cost reconciliation against provider billing | `NOT YET MEASURED` |

## 8. Conformance work required before implementation claims

A provider/model integration should be tested independently for:

1. Non-streaming request and terminal response.
2. Streaming event order, partial output, normal finish, and stream interruption.
3. Provider error, rate limit, timeout, refusal, and content/safety block.
4. Tool-call proposal parsing, caller authorization, tool dispatch, and tool-result continuation.
5. Usage fields, cache accounting, and missing-field behavior.
6. Cancellation request, acknowledgement, actual terminal state, and late response reconciliation.
7. Retry and router failover behavior, including the possibility that the previous attempt was processed.
8. Model revision, endpoint version, and capability negotiation.
9. Authentication and endpoint exposure, including non-standard or auxiliary routes.
10. License, notice, data-retention, and model-artifact obligations.

A passing test applies only to the tested provider, endpoint, model, version, configuration, and test conditions. It must not be generalized to an entire provider family without supporting evidence.

## 9. Ownership and decision boundary

This document records integration research and constraints only. It does not freeze decisions owned by other architecture areas.

- **H Owner:** determines H-owned handoff, execution, and authority semantics. This research does not redefine them.
- **B Owner:** determines B-owned Brain and inference-boundary semantics. This research does not declare provider completion to be Brain inference completion.
- **I Owner:** determines I-owned identity, authorization, and security governance. Provider credentials, SDK defaults, or MCP metadata do not replace those decisions.
- **D Owner:** determines D-owned domain and data contracts. Provider output schemas do not become canonical domain schemas by implication.
- **G Owner:** determines G-owned memory/context behavior. Provider prompt caching or framework session persistence does not establish canonical memory semantics.
- **Storage Owner:** determines persistence, consistency, retention, and evidence durability. Provider response IDs and framework traces do not establish immutable audit evidence.

Phase 1 BMCP remains read-only. This research does not authorize provider adapters, Agent frameworks, MCP servers, or tool execution paths to mutate canonical Memory.

## 10. Normative constraints

- **TR1C-001 — Evidence scope:** Every capability claim MUST carry `OFFICIAL_DOC_VERIFIED`, `REPOSITORY_OBSERVED`, or `NOT_VERIFIED`, and MUST identify the scope of the evidence.  
  中文：每项能力结论 **MUST** 标注 `OFFICIAL_DOC_VERIFIED`、`REPOSITORY_OBSERVED` 或 `NOT_VERIFIED`，并说明证据适用范围。

- **TR1C-002 — Unverified claims:** `NOT_VERIFIED` MUST remain an unknown state; it MUST NOT be presented as proof that a capability exists or does not exist.  
  中文：`NOT_VERIFIED` **MUST** 保持为未知状态；**不得** 将其表述为某项能力存在或不存在的证明。

- **TR1C-003 — Version and license:** SDK, server, model, protocol, and license status MUST be recorded independently; documentation presence MUST NOT be treated as version pinning or license approval.  
  中文：SDK、Server、Model、Protocol 和 License 状态 **MUST** 分别记录；存在官方文档 **不得** 被视为已固定版本或已批准许可证。

- **TR1C-004 — Compatibility:** OpenAI-compatible request shape MUST NOT be treated as proof of equivalent lifecycle, streaming, error, tool, cancellation, idempotency, or security semantics.  
  中文：OpenAI-compatible 请求格式 **不得** 被视为生命周期、流式事件、错误、工具、取消、幂等或安全语义等价的证明。

- **TR1C-005 — Tool execution:** A provider tool/function-call proposal MUST NOT be treated as authorization, dispatch, execution, or side-effect commitment.  
  中文：Provider 返回的 Tool/Function Call 提议 **不得** 被视为授权、派发、执行或副作用提交的证明。

- **TR1C-006 — Completion:** Provider transport success, handoff acceptance, rate-limit recovery, or partial stream delivery MUST NOT be treated as `Inference Completed`.  
  中文：Provider 传输成功、Handoff 接受、限流恢复或部分流交付 **不得** 被视为 `Inference Completed`。

- **TR1C-007 — Trust:** A successfully read or parsed provider response MUST NOT be treated as trusted content without the applicable downstream trust and policy checks.  
  中文：成功读取或解析 Provider 响应后，**不得** 在缺少适用的下游信任与策略检查时将其视为可信内容。

- **TR1C-008 — Calibration:** Cache thresholds, timeouts, retry counts, and retry backoff MUST be empirically calibrated per relevant provider/model/workload; they MUST NOT be declared cross-provider constants.  
  中文：Cache 阈值、Timeout、Retry 次数和退避策略 **MUST** 按相关 Provider/Model/Workload 实测校准；**不得** 声明为跨 Provider 全局常量。

- **TR1C-009 — Evidence preservation:** Missing provider identifiers, usage, terminal states, and cancellation evidence MUST remain missing or explicitly unknown; implementations MUST NOT fabricate them.  
  中文：缺失的 Provider 标识、Usage、终态和取消证据 **MUST** 保持缺失或明确标为未知；**不得** 编造这些信息。

- **TR1C-010 — Ownership:** This research MUST NOT freeze H/B/I/D/G/Storage-owned decisions or grant write authority to Phase 1 BMCP.  
  中文：本研究 **不得** 冻结 H/B/I/D/G/Storage Owner 的决策，也 **不得** 授予 Phase 1 BMCP 写入权限。

## 11. Official reference index

The links below identify the official documentation surfaces used for the documented observations. They are not immutable version pins.

### Providers and runtimes

- [OpenAI API documentation](https://platform.openai.com/docs/)
- [Anthropic Messages API](https://docs.anthropic.com/en/api/messages)
- [Google Gemini API — GenerateContent](https://ai.google.dev/api/generate-content)
- [vLLM — OpenAI-Compatible Server](https://docs.vllm.ai/en/stable/serving/online_serving/openai_compatible_server/)
- [llama.cpp — Server README](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md)
- [Ollama — Chat API](https://docs.ollama.com/api/chat)
- [Hugging Face — Inference Providers routing](https://huggingface.co/docs/inference-providers/en/routing)

### Agent frameworks and protocols

- [Hermes Agent — Architecture](https://hermes-agent.nousresearch.com/docs/developer-guide/architecture)
- [LangGraph — Interrupts](https://langchain-ai.github.io/langgraph/concepts/human_in_the_loop/)
- [LangGraph — Persistence](https://langchain-ai.github.io/langgraph/concepts/persistence/)
- [PydanticAI documentation](https://ai.pydantic.dev/)
- [OpenAI Agents SDK — MCP](https://openai.github.io/openai-agents-python/mcp/)
- [OpenAI Agents SDK — Tracing](https://openai.github.io/openai-agents-python/tracing/)
- [Microsoft — AutoGen to Agent Framework migration](https://learn.microsoft.com/en-us/agent-framework/migration-guide/from-autogen/)
- [Model Context Protocol specification](https://modelcontextprotocol.io/specification/)

## 12. Research conclusion

The documented ecosystem offers multiple provider APIs, self-hosted inference servers, Agent runtimes, and tool/context protocols. Their integration surfaces overlap, but the evidence does not establish a universal semantic contract.

The defensible research direction is a narrow provider boundary, explicit per-version capability evidence, preservation of provider-native response metadata, distinct failure and completion classifications, and empirical conformance testing. Adapter selection, framework adoption, dependency approval, retry policy, persistence semantics, and owner-level architecture decisions remain open until their respective authorities and evidence are supplied.

---

## 完整中文版本

# Provider 集成研究

**文档：** `TECH-REALITY-001-C`  
**状态：** 研究基线；不是实现批准  
**研究证据截止日期：** 2026-12-06  
**目的：** 记录 Provider 与 Agent Framework 的集成现实，避免把 API 格式兼容误当成语义保证，也不冻结其他架构领域 Owner 的决策。

## 1. 证据与状态模型

本文每项能力结论都必须带有以下证据标签之一：

- `OFFICIAL_DOC_VERIFIED` — 已检查的官方 Provider、项目或协议文档明确描述了该行为。它只核验该条文档结论，不证明某个部署版本必然具有相同行为。
- `REPOSITORY_OBSERVED` — 已在仓库检出内容或其记录产物中观察到该事实。它不证明该检出范围之外的行为。
- `NOT_VERIFIED` — 尚未取得足以支持结论的证据。这是待核验状态，不是肯定或否定的能力结论。

文档核验与运行时核验是两件事。文档中存在某个 Endpoint，不代表本仓库已经集成它，不代表选定 Model 支持它，也不代表其行为已经通过一致性测试。

版本状态与许可证状态必须独立记录。滚动更新的文档页、`main` 分支或 API 版本 Header，都不能证明 SDK Release 已固定或许可证已获批准。

### 1.1 本研究范围

本文件是桌面研究与仓库检查基线，不是 Provider 认证、Benchmark、安全审查、依赖批准或生产就绪评估。

`REPOSITORY_OBSERVED`：检查到的仓库检出内容中，在该路径存在先前研究文档。本轮研究没有向外部模型 Provider 发起实时请求。本轮没有测量任何 Provider 的延迟、缓存命中率、超时行为、重试行为、取消行为或 Model 输出一致性。

以下未明确提供证据的运行时测量结果均为 **NOT YET MEASURED**。

## 2. Provider 能力矩阵

矩阵记录的是文档所述的集成接口，不是语义等价承诺。每行的能力标签仅适用于该行明确列出的文档事实。

| Provider / Runtime | 文档所述能力观察 | 证据状态 | 版本状态 | 许可证状态 |
|---|---|---|---|---|
| OpenAI Responses API | Responses API 文档描述 Streaming 和 Tool/Function Call 流程。Structured Outputs 支持受约束的 JSON Schema 子集；不能据此推断支持全部 JSON Schema 关键字或全部 Model。 | `OFFICIAL_DOC_VERIFIED` | `NOT_VERIFIED` — 部署所用的确切 API 兼容日期、SDK Package Release 和 Model Snapshot 必须分别固定。 | `NOT_VERIFIED` — 本文不作依赖或许可证批准。 |
| Anthropic Messages API | 已检查的 Messages 参考文档标明 API 版本 `2026-10-21`、`POST /v1/messages`、SSE Streaming、Message/Model/Stop Reason/Usage 字段，以及由客户端执行的 `tool_use` / `tool_result` 往返。Batch 取消可能无法中断已经运行且不可中断的请求。 | `OFFICIAL_DOC_VERIFIED` | `NOT_VERIFIED` — 文档所述 API 版本不等于已固定的 SDK Release，也不保证每个 Model 都实现所有功能。 | `NOT_VERIFIED` — SDK 与传递依赖的许可证审查仍未完成。 |
| Google Gemini API | 已检查的 `streamGenerateContent` 文档展示 Response 和 Model 元数据、Usage Metadata 以及 Function Call 提议字段。Function Call 提议由调用方接收；它本身不会执行所提议的 Tool。 | `OFFICIAL_DOC_VERIFIED` | `NOT_VERIFIED` — 已检查的 API 接口包括 `v1beta`；确切 API、SDK 和 Model 版本需要在部署时固定。 | `NOT_VERIFIED` — SDK 与传递依赖的许可证审查仍未完成。 |
| vLLM | 官方 Serving 文档列出部分 OpenAI-compatible Endpoint，包括 Chat Completions、Responses 和 Embeddings，并注明适用的 Model/Task 条件。文档描述 Metrics，并警告 `--api-key` 不会认证服务器的所有 Endpoint，包括 `/invocations`。 | `OFFICIAL_DOC_VERIFIED` | `NOT_VERIFIED` — 文档的 `latest` 或 `stable` 通道不是固定的 Server Build。 | `NOT_VERIFIED` — 本文尚未批准确切部署源码版本、构建选项和依赖许可证清单。 |
| llama.cpp server | 官方 Server 文档列出部分 OpenAI-compatible 路由、Anthropic-compatible Messages 路由、Streaming、结构化 JSON 输出、多模态路径和 Function/Tool Calling。Tool 使用可能依赖 Jinja 或兼容的 Chat Template。项目明确不宣称完全兼容 OpenAI API 规范。 | `OFFICIAL_DOC_VERIFIED` | `NOT_VERIFIED` — 滚动源码分支不是固定 Build 或 Model/Template 组合。 | `NOT_VERIFIED` — 确切 Build 与捆绑依赖的许可证和声明仍需单独审查。 |
| Ollama Chat API | 已检查的 `/api/chat` 文档描述 Streaming、可选 Tools、JSON 或 JSON Schema 输出格式、完成标记、时间字段和 Token 计数。这些字段不能证明存在通用 Provider Operation ID 或取消保证。 | `OFFICIAL_DOC_VERIFIED` | `NOT_VERIFIED` — 本报告没有固定确切 Server Release、Model Artifact 和 Template。 | `NOT_VERIFIED` — 确切 Server、Model Artifact 和依赖许可证仍需审查。 |
| Hugging Face Inference Providers | 官方路由文档描述由 Router 选择 Serving Provider，并可能在失败后重试另一个 Provider。Provider 选择会随路由策略和可用性变化。该 Router 层重试不同于 Client Attempt，也不同于 Brain 层幂等性。 | `OFFICIAL_DOC_VERIFIED` | `NOT_VERIFIED` — 必须按部署记录 Router 行为、Provider、Model Revision 和 API 接口。 | `NOT_VERIFIED` — Model、Provider 和 Client SDK 的许可证属于不同审查对象。 |
| 通用 OpenAI-compatible Endpoint | 兼容请求格式可以减少传输层和客户端适配工作，但不能证明不同实现的错误语义、Streaming Event 顺序、Tool 执行、取消、幂等、安全处理或 Usage 计量等价。 | `NOT_VERIFIED` — 尚未建立通用兼容性契约。 | `NOT_VERIFIED` | `NOT_VERIFIED` |

### 2.1 Provider 能力解释

解释矩阵时必须遵循以下区分：

1. **请求格式兼容不等于生命周期兼容。** Endpoint 接受熟悉的 JSON 请求，并不能证明 Response ID、Event 顺序、Finish Reason、Usage 字段或取消语义等价。
2. **Tool Call 对象不等于 Tool 执行。** Provider 输出可能提出 Function 或 Tool Call。可信调用方/Runtime 仍必须单独授权、派发、执行并记录结果。
3. **Stream 结束不必然代表推理成功。** 传输关闭、部分输出、Provider Error Event、安全拦截和正常终态完成，必须分别解释。
4. **Provider 路由不等于应用幂等。** Router 可能重试或切换 Provider，却未必向客户端暴露足够信息，证明先前 Attempt 是否完成或产生外部可见副作用。
5. **Provider 报告的 Usage 是 Provider 证据。** 缺失、延迟、估算或定义不同的 Usage 字段，不能被静默转换成已测量的 Token 或成本事实。
6. **Model 能力范围小于 Provider 能力范围。** Provider 暴露某项功能，不代表某个 Model、Model Revision、Region、Endpoint 或 Serving Template 一定支持它。

以上内容是集成约束，不表示任何未经核验的功能必然不存在。

## 3. Agent Framework 与协议观察

Agent Framework 将 Model 调用与部分 Tool 派发、编排、持久化、重试、人工审批和 Tracing 组合在一起。这些组合行为可以作为参考，但不能与架构中的 Provider Adapter、执行权威、Memory 权威或 Audit 职责互换。

| Framework / Protocol | 文档所述观察 | 证据状态 | 版本状态 | 许可证状态 |
|---|---|---|---|---|
| Hermes Agent | 官方架构文档描述 Provider Resolution、Model/Tool Loop、中央 Tool Registry、SQLite Session 持久化、Gateway 入口和 Profile 隔离。它是完整 Agent Runtime，也是有价值的架构参考，但不是 Brain Core。 | `OFFICIAL_DOC_VERIFIED` | `NOT_VERIFIED` — 本文没有选定确切源码 Commit 或 Package Version。 | `NOT_VERIFIED` — 本文不批准任何依赖或许可证。 |
| LangGraph | 官方 Interrupt 文档描述基于 Checkpoint 的暂停与恢复。被 Interrupt 的 Node 恢复时可能从头执行；因此 Interrupt 之前的副作用需要幂等保护，或通过明确的放置方式和保护逻辑控制。 | `OFFICIAL_DOC_VERIFIED` | `NOT_VERIFIED` — 本文没有固定确切 Package Version 或 Persistence Backend。 | `NOT_VERIFIED` — 确切 Package 与传递依赖仍需审查。 |
| PydanticAI | 官方文档描述类型化 Agent/Tool 接口、Retry 控制和 Deferred Tool Result 模式。Framework 的 Retry Budget 不能证明重复执行某项外部副作用是安全的。 | `OFFICIAL_DOC_VERIFIED` | `NOT_VERIFIED` — 确切 Package Version 和启用的功能集仍需固定。 | `NOT_VERIFIED` — Package 和传递依赖仍需审查。 |
| OpenAI Agents SDK | 官方文档描述 Agent、Tools、MCP 集成、Sessions、Human-in-the-loop 模式和内建 Tracing。Tracing 文档说明了数据/组织限制，包括在 Zero Data Retention 策略下不可用。 | `OFFICIAL_DOC_VERIFIED` | `NOT_VERIFIED` — 本文没有固定确切 SDK Release 和 API/Model 兼容性。 | `NOT_VERIFIED` — Package 和传递依赖仍需审查。 |
| AutoGen / Microsoft Agent Framework | Microsoft 官方迁移文档描述从 AutoGen 迁移到 Microsoft Agent Framework 的路径，并记录 Client、Orchestration 和功能覆盖差异。两个 Framework 不能被视为可互换的 Package 别名。 | `OFFICIAL_DOC_VERIFIED` | `NOT_VERIFIED` — 本文没有选定确切 AutoGen 或 Agent Framework Release。 | `NOT_VERIFIED` — 确切 Package 和依赖许可证仍需审查。 |
| Model Context Protocol (MCP) | 官方协议文档描述 Host、Client 和 Server 之间交换 Tools 与 Context 的协议。MCP 本身不能确立调用方的应用授权、Brain Identity Authority 或 Canonical Memory Authority。 | `OFFICIAL_DOC_VERIFIED` | `NOT_VERIFIED` — 每项集成都必须固定并协商 Protocol Revision 和 SDK 兼容性。 | `NOT_VERIFIED` — 协议规范状态不等于批准任何特定 SDK 或 Server Package 的许可证。 |

### 3.1 Framework 边界

- Hermes Agent 展示了如何在一个 Runtime 中组合 Provider Resolution、Tools、Sessions 和 Gateway 入口。其实现选择不会仅因有文档说明就成为架构要求。
- LangGraph Checkpointing 和 Interrupt 行为说明恢复后的编排可能重新进入代码。副作用安全性仍是应用层属性。
- PydanticAI 的 Retry 控制说明重试可以由 Framework 管理，但不能证明 Provider 端去重，也不能证明副作用可安全重复。
- OpenAI Agents SDK Tracing 可以辅助调试和观察 Workflow，但不能替代 Canonical Evidence、Retention Policy、Authorization Check 或独立治理的 Audit Record。
- AutoGen 与 Microsoft Agent Framework 的功能表面不同且持续演进。迁移文档证明的是迁移路径，不是功能等价。
- MCP 标准化的是集成接口。成功发现 Tool 或成功执行 `tools/call`，并不能独立授权敏感操作。

## 4. 版本、许可证与依赖控制

本研究文档不批准任何 Provider、Framework、Model、SDK 或传递依赖用于生产。

每项拟议集成都必须记录：

- Provider 和 Endpoint Family。
- SDK Package 名称及确切版本，或确切 HTTP Client 实现。
- 自托管 Runtime 的 Server Version 和不可变源码/构建标识。
- Provider 提供的 Model Identifier，以及可用时的不可变 Model Revision。
- API Version、Protocol Revision，以及适用时协商得到的 Capabilities。
- Package、传递依赖、Model Weights、Tokenizer、Template 和任何再分发 Artifact 的许可证与声明义务。
- 已启用的功能及已知 Model/Provider 限制。
- 证据来源及检查日期。

取得相关证据之前，`NOT_VERIFIED` 都是正确状态。Provider 的一般性文档不能替代 Package Metadata、Model Card、不可变源码版本或法律审查。

## 5. Adapter 边界与标准化证据

**研究候选方向，不是已冻结的架构决策：** 使用狭窄的 Brain-facing Provider Port，配合 Provider 专属 Adapter 和显式 Capability Declaration。应通过有界 Extension Envelope 保留 Provider 原生 Metadata，而不是将所有 Provider 扁平化成一个虚假的统一契约。

集成记录在可用时应区分以下字段：

| 证据组 | 候选字段 | 解释 |
|---|---|---|
| 逻辑请求 | `request_id`、Caller/Context Reference、请求的 Operation | 标识应用层请求；不自动等于 Provider Operation ID。 |
| Attempt | `attempt_id`、Attempt 序号、起止时间、Retry 原因 | 标识一次 Client Attempt；Router 内部 Retry 可能对 Client 不可见。 |
| Provider/Model | Provider 名称、Endpoint Family、Model ID、Model Revision、可提供时的 Region | 记录实际报告或选定的 Serving Identity。 |
| Capability | 请求的 Capability、声明的支持情况、协商/观察到的支持情况 | 区分配置声明与实际观察行为。 |
| Stream | Event Type、顺序证据、Partial Output 标记、Terminal 标记 | 保留部分交付与完整响应之间的区别。 |
| Result | Parsed Output Reference、Raw Response Reference、Finish/Stop Reason | 使标准化输出仍可追溯到 Provider 原生证据。 |
| Failure | Transport Failure、Timeout、Rate Limit、Provider Error、Refusal、Content/Safety Block、Parse Failure | 记录不同失败类别，不把它们压缩成泛化的 Inference Failure。 |
| Usage | Input/Output/Cache Token 数、Provider 报告的 Cost、Measurement Source | 只记录实际提供的字段及其来源。 |
| Cancellation | Cancellation Requested、Acknowledgement、Observed Terminal State、Reconciliation Handle | 区分取消请求与 Provider 执行已经停止的证明。 |
| Native Extensions | Response ID、Tool Call ID、安全 Metadata、Modality、Batch Status、Cache Details | 保留有价值的 Provider 专属证据，不宣称跨 Provider 等价。 |

字段可以缺失。缺失必须明确保留；不能用猜测的 Identifier、推断的 Usage 值或编造的终态替代。

## 6. 失败与完成语义

Provider 侧事件不能与 Model 推理成功或应用工作成功混淆。

- **Transport Failure：** 调用方没有获得可信的完整响应。Provider 是否已经处理请求，可能仍未知。
- **Timeout：** 调用方的等待结束。仅凭 Timeout 不能证明 Provider 执行已经停止。
- **Rate Limiting：** Provider 按容量或策略控制拒绝或延迟请求。这不是已完成的 Inference。
- **Provider Error：** Provider 返回错误或不可用响应。应在可用时记录 Provider 原生类别和 Response Metadata。
- **Content Filtering / Safety Block：** Provider 可能返回拦截、拒绝或受限结果。这是 Provider Outcome，不是正常 Inference Result 已产生的证明。
- **Refusal：** 拒绝属于一种 Response Outcome，必须与正常实质性答案和 Transport Failure 区分。
- **Partial Stream：** 失败或中断之前可能已经交付文本或事件。部分交付不能升级为完整输出。
- **Tool Proposal：** Tool Call 提议不能证明 Tool 已运行、已获授权或副作用已提交。

已经确立的语义约束继续适用：

- `HANDOFF_ACCEPTED ≠ Inference Completed`。
- `Verified Read ≠ Content Trusted`。
- Provider Response 即使成功解析，也不能单独证明下游策略已经接受该内容。
- Tool Call、Handoff 或 Routing Decision 不能证明副作用已经提交。
- Provider Cancellation Request 不能证明取消已经完成。

Adapter 应保留 Provider 原生终态和失败细节，并在不抹除原始证据的前提下提供标准化分类。

## 7. 校准与运行时测量

以下数值均属于**需实测校准，非全局常量**：

- Prompt Cache 激活阈值、Cache Breakpoint、Cache Eligibility 和 Cache Hit 预期。
- Connection、First-byte、First-token、Inter-event 和 Total Request Timeout。
- Retry 次数、Retry Eligibility、Retry Backoff、Jitter 和 Retry Budget。
- Rate Limit 恢复窗口和并发限制。
- Streaming Buffer 限制、Partial Output 处理和 Cancellation/Reconciliation 窗口。
- Batch Polling 间隔、Batch 过期假设和 Provider 专属恢复窗口。
- 每个 Model Revision 的 Token、Context Window 和 Output 限制。
- 每种 Provider/Model/Pricing 配置的成本估算和 Cache 折扣。

本文没有任何数字阈值是跨 Provider 默认值。任何拟议数值都必须附带测量范围、Provider/Model/Version、Workload、样本量、观察窗口、失败条件和校准日期。

本轮研究的运行时测量状态：

| 测量项 | 状态 |
|---|---|
| Provider 延迟分布 | `NOT YET MEASURED` |
| First-token 延迟与 Streaming Cadence | `NOT YET MEASURED` |
| Cache Hit Rate 与 Cache Accounting 准确性 | `NOT YET MEASURED` |
| 按 Provider/Model 区分的 Timeout 和 Cancellation 行为 | `NOT YET MEASURED` |
| Retry/Failover 重复执行与 Reconciliation 行为 | `NOT YET MEASURED` |
| Rate Limit 响应与恢复行为 | `NOT YET MEASURED` |
| Refusal/Content-filter 分类覆盖率 | `NOT YET MEASURED` |
| Tool Call Proposal 与 Result 往返一致性 | `NOT YET MEASURED` |
| Usage/Cost 与 Provider Billing 对账 | `NOT YET MEASURED` |

## 8. 实现声明前必须完成的一致性工作

每个 Provider/Model 集成都应独立测试：

1. 非 Streaming 请求与终态响应。
2. Streaming Event 顺序、Partial Output、正常结束和 Stream 中断。
3. Provider Error、Rate Limit、Timeout、Refusal 和 Content/Safety Block。
4. Tool Call Proposal 解析、调用方授权、Tool 派发和 Tool Result Continuation。
5. Usage 字段、Cache Accounting 和缺失字段处理。
6. Cancellation Request、Acknowledgement、实际 Terminal State 和迟到响应对账。
7. Retry 与 Router Failover 行为，包括先前 Attempt 可能已被处理的情况。
8. Model Revision、Endpoint Version 和 Capability Negotiation。
9. Authentication 与 Endpoint 暴露面，包括非标准或辅助路由。
10. License、Notice、Data Retention 和 Model Artifact 义务。

测试通过仅适用于受测的 Provider、Endpoint、Model、Version、Configuration 和测试条件。没有额外证据时，不能将其推广为整个 Provider Family 的结论。

## 9. Owner 与决策边界

本文件只记录集成研究和约束，不冻结其他架构领域 Owner 的决策。

- **H Owner：** 决定 H 所有的 Handoff、Execution 和 Authority 语义。本研究不重新定义这些语义。
- **B Owner：** 决定 B 所有的 Brain 和 Inference Boundary 语义。本研究不宣称 Provider Completion 就是 Brain Inference Completion。
- **I Owner：** 决定 I 所有的 Identity、Authorization 和 Security Governance。Provider Credential、SDK 默认行为或 MCP Metadata 不能取代这些决策。
- **D Owner：** 决定 D 所有的 Domain 和 Data Contract。Provider Output Schema 不会自动成为 Canonical Domain Schema。
- **G Owner：** 决定 G 所有的 Memory/Context 行为。Provider Prompt Caching 或 Framework Session Persistence 不会确立 Canonical Memory 语义。
- **Storage Owner：** 决定 Persistence、Consistency、Retention 和 Evidence Durability。Provider Response ID 和 Framework Trace 不会确立不可变 Audit Evidence。

Phase 1 BMCP 继续保持只读。本研究不授权 Provider Adapter、Agent Framework、MCP Server 或 Tool Execution Path 修改 Canonical Memory。

## 10. 规范性约束

- **TR1C-001 — 证据范围：** 每项能力结论 **MUST** 标注 `OFFICIAL_DOC_VERIFIED`、`REPOSITORY_OBSERVED` 或 `NOT_VERIFIED`，并说明证据适用范围。  
  中文：每项能力结论 **MUST** 标注 `OFFICIAL_DOC_VERIFIED`、`REPOSITORY_OBSERVED` 或 `NOT_VERIFIED`，并说明证据适用范围。

- **TR1C-002 — 未核验结论：** `NOT_VERIFIED` **MUST** 保持为未知状态；**不得** 将其表述为某项能力存在或不存在的证明。  
  中文：`NOT_VERIFIED` **MUST** 保持为未知状态；**不得** 将其表述为某项能力存在或不存在的证明。

- **TR1C-003 — 版本与许可证：** SDK、Server、Model、Protocol 和 License 状态 **MUST** 分别记录；存在文档 **不得** 被视为已固定版本或已批准许可证。  
  中文：SDK、Server、Model、Protocol 和 License 状态 **MUST** 分别记录；存在文档 **不得** 被视为已固定版本或已批准许可证。

- **TR1C-004 — 兼容性：** OpenAI-compatible 请求格式 **不得** 被视为生命周期、Streaming、Error、Tool、Cancellation、Idempotency 或 Security 语义等价的证明。  
  中文：OpenAI-compatible 请求格式 **不得** 被视为生命周期、Streaming、Error、Tool、Cancellation、Idempotency 或 Security 语义等价的证明。

- **TR1C-005 — Tool 执行：** Provider 的 Tool/Function Call 提议 **不得** 被视为授权、派发、执行或副作用提交的证明。  
  中文：Provider 的 Tool/Function Call 提议 **不得** 被视为授权、派发、执行或副作用提交的证明。

- **TR1C-006 — 完成状态：** Provider Transport Success、Handoff Acceptance、Rate-limit Recovery 或 Partial Stream Delivery **不得** 被视为 `Inference Completed`。  
  中文：Provider Transport Success、Handoff Acceptance、Rate-limit Recovery 或 Partial Stream Delivery **不得** 被视为 `Inference Completed`。

- **TR1C-007 — 信任状态：** 成功读取或解析 Provider Response 后，仍必须经过适用的下游信任和策略检查；在此之前 **不得** 将其视为可信内容。  
  中文：成功读取或解析 Provider Response 后，仍必须经过适用的下游信任和策略检查；在此之前 **不得** 将其视为可信内容。

- **TR1C-008 — 实测校准：** Cache 阈值、Timeout、Retry 次数和 Retry Backoff **MUST** 按相关 Provider/Model/Workload 实测校准；**不得** 声明为跨 Provider 全局常量。  
  中文：Cache 阈值、Timeout、Retry 次数和 Retry Backoff **MUST** 按相关 Provider/Model/Workload 实测校准；**不得** 声明为跨 Provider 全局常量。

- **TR1C-009 — 证据保留：** 缺失的 Provider Identifier、Usage、Terminal State 和 Cancellation Evidence **MUST** 保持缺失或明确标为未知；**不得** 编造这些信息。  
  中文：缺失的 Provider Identifier、Usage、Terminal State 和 Cancellation Evidence **MUST** 保持缺失或明确标为未知；**不得** 编造这些信息。

- **TR1C-010 — Owner 边界：** 本研究 **不得** 冻结 H/B/I/D/G/Storage Owner 的决策，也 **不得** 授予 Phase 1 BMCP 写入权限。  
  中文：本研究 **不得** 冻结 H/B/I/D/G/Storage Owner 的决策，也 **不得** 授予 Phase 1 BMCP 写入权限。

## 11. 官方参考索引

以下链接标识本研究使用的官方文档入口。它们不是不可变版本固定点。

### Providers 与 Runtimes

- [OpenAI API 文档](https://platform.openai.com/docs/)
- [Anthropic Messages API](https://docs.anthropic.com/en/api/messages)
- [Google Gemini API — GenerateContent](https://ai.google.dev/api/generate-content)
- [vLLM — OpenAI-Compatible Server](https://docs.vllm.ai/en/stable/serving/online_serving/openai_compatible_server/)
- [llama.cpp — Server README](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md)
- [Ollama — Chat API](https://docs.ollama.com/api/chat)
- [Hugging Face — Inference Providers Routing](https://huggingface.co/docs/inference-providers/en/routing)

### Agent Frameworks 与协议

- [Hermes Agent — Architecture](https://hermes-agent.nousresearch.com/docs/developer-guide/architecture)
- [LangGraph — Interrupts](https://langchain-ai.github.io/langgraph/concepts/human_in_the_loop/)
- [LangGraph — Persistence](https://langchain-ai.github.io/langgraph/concepts/persistence/)
- [PydanticAI 文档](https://ai.pydantic.dev/)
- [OpenAI Agents SDK — MCP](https://openai.github.io/openai-agents-python/mcp/)
- [OpenAI Agents SDK — Tracing](https://openai.github.io/openai-agents-python/tracing/)
- [Microsoft — AutoGen 到 Agent Framework 迁移](https://learn.microsoft.com/en-us/agent-framework/migration-guide/from-autogen/)
- [Model Context Protocol 规范](https://modelcontextprotocol.io/specification/)

## 12. 研究结论

现有文档化生态提供了多种 Provider API、自托管推理 Server、Agent Runtime 和 Tool/Context Protocol。它们的集成接口存在重叠，但现有证据没有建立通用语义契约。

有证据支撑的研究方向是：保持狭窄的 Provider Boundary、显式记录逐版本 Capability Evidence、保留 Provider 原生 Response Metadata、区分失败与完成状态，并执行实测一致性测试。Adapter 选型、Framework 采用、依赖批准、Retry Policy、Persistence Semantics 和 Owner 级架构决策，在相应权威方和证据到位前仍保持开放。
