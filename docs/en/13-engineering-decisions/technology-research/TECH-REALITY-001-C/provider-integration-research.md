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
