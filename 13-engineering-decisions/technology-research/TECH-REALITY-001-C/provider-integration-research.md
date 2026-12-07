# Provider Integration Research

**Document:** TECH-REALITY-001-C
**Owner:** C — Agent Integration
**Status:** Research baseline; NOT an implementation approval.
**Research evidence cut-off:** 2026-12-06
**Evidence layer:** OFFICIAL_DOC_VERIFIED / REPOSITORY_OBSERVED / NOT_VERIFIED / NOT YET MEASURED.
**Decision Owner:** C for Agent integration; H, B, I, D, G and Storage retain their respective authority.

## 1. Purpose and evidence model

This research records Provider and Agent-framework integration realities without turning API-shape compatibility into semantic guarantees or freezing decisions owned by other architecture areas.

Evidence classifications:

- `OFFICIAL_DOC_VERIFIED`: behavior is described in an inspected official document. This verifies the documentation claim only, not a deployed version.
- `REPOSITORY_OBSERVED`: fact observed in a repository checkout or recorded artifact. It does not establish behavior outside that checkout.
- `NOT_VERIFIED`: insufficient evidence; neither positive nor negative capability proof.
- `NOT YET MEASURED`: runtime measurement has not been performed.

Documentation verification, runtime verification, version pinning and license approval are separate.

This is desk research and repository inspection, not Provider certification, benchmark, security review, dependency approval or production readiness assessment.

`REPOSITORY_OBSERVED`: the inspected repository contains the prior research artifact. No live external Model Provider request was made for this research pass. Provider latency, cache hit rate, timeout, retry, cancellation and model-output conformance were not measured.

## 2. Provider capability observations

| Provider/runtime | Officially documented observation | Evidence |
|---|---|---|
| OpenAI Responses API | Streaming, tool/function-call flows and constrained Structured Outputs JSON Schema surface; not every keyword or model is implied | OFFICIAL_DOC_VERIFIED |
| Anthropic Messages API | Inspected API version `2026-10-21`, `POST /v1/messages`, SSE, message/model/stop-reason/usage fields, client-executed `tool_use`/`tool_result`; running batch requests may not be interruptible | OFFICIAL_DOC_VERIFIED |
| Google Gemini API | `streamGenerateContent`, response/model/usage metadata and function-call proposals returned to caller; proposal does not execute Tool | OFFICIAL_DOC_VERIFIED |
| vLLM | Selected OpenAI-compatible Chat Completions, Responses and Embeddings endpoints; applicability depends on model/task; `--api-key` does not authenticate every endpoint, including `/invocations` | OFFICIAL_DOC_VERIFIED |
| llama.cpp server | Selected OpenAI-compatible and Anthropic-compatible routes, streaming, structured JSON, multimodal and tool/function calling; template-dependent; no claim of complete OpenAI API compatibility | OFFICIAL_DOC_VERIFIED |
| Ollama Chat API | `/api/chat` streaming, optional tools, JSON/JSON Schema output, completion indicators, timing and token counters; no universal operation ID or cancellation guarantee | OFFICIAL_DOC_VERIFIED |
| Hugging Face Inference Providers | Router selects serving Provider and may retry another Provider; routing-level retry differs from client Attempt and Brain idempotency | OFFICIAL_DOC_VERIFIED |
| Generic OpenAI-compatible endpoint | Familiar request shape does not establish equivalent lifecycle, error, stream, tool, cancellation, idempotency or security semantics | NOT_VERIFIED |

For each provider, exact deployment API date, SDK release, model snapshot/revision, server build, template, dependency inventory and license status require separate pinning/review. Moving `latest`, `stable`, `main` and `v1beta` references are not deployment pins.

Provider-specific documented observations do not establish this repository's integration or conformance.

## 3. Agent framework and protocol observations

| Framework/protocol | Documented observation | Evidence |
|---|---|---|
| Hermes Agent | Provider resolution, Model/Tool loop, central Tool registry, SQLite-backed sessions, gateway and profile isolation; Agent runtime reference, not Brain core | OFFICIAL_DOC_VERIFIED |
| LangGraph | Checkpointed pause/resume; resumed node may restart from its beginning, so preceding side effects need idempotent protection or explicit guarding | OFFICIAL_DOC_VERIFIED |
| PydanticAI | Typed Agent/Tool interfaces, retry controls and deferred Tool results; retry budget does not prove external side-effect safety | OFFICIAL_DOC_VERIFIED |
| OpenAI Agents SDK | Agents, Tools, MCP, Sessions, human-in-loop and tracing; tracing has data/organization constraints including Zero Data Retention limitations | OFFICIAL_DOC_VERIFIED |
| AutoGen / Microsoft Agent Framework | Official migration path and documented differences in clients, orchestration and feature coverage; not interchangeable package aliases | OFFICIAL_DOC_VERIFIED |
| Model Context Protocol | Host/client/server tool and context exchange protocol; does not establish application authorization, Brain identity or canonical Memory authority | OFFICIAL_DOC_VERIFIED |

Framework bundles do not replace Provider adapter, execution authority, Memory authority or audit responsibility.

## 4. Required semantic distinctions

1. Request-shape compatibility is not lifecycle compatibility: response IDs, event ordering, finish reasons, usage and cancellation may differ.
2. A Tool/function-call object is a proposal, not authorization, dispatch, execution or side-effect commitment.
3. Stream closure does not necessarily mean successful inference; partial output, Provider errors, safety blocks and normal completion remain distinct.
4. Provider routing/retry does not establish client Attempt or application idempotency.
5. Provider-reported usage is Provider evidence; missing, delayed, estimated or differently defined fields must not be silently normalized.
6. Provider capability does not imply support by every Model, revision, region, endpoint or serving template.

These are integration constraints, not declarations that unverified capabilities are absent.

## 5. Version, license and dependency controls

SDK, server, Model, protocol and license status remain independently recorded.

No Provider, Agent framework, SDK, server build, transitive dependency or model license is approved by this document.

Exact versions, package provenance, source revision, build options, dependency inventory and license notices require separate review by the applicable authority.

## 6. Adapter and evidence boundary

The integration adapter must preserve Provider-native metadata and distinguish:
- C Request and Attempt identities.
- Provider operation identifiers, if available.
- Handoff and Provider Execution.
- Output Receipt and Validation.
- Tool proposal and Tool execution.
- Provider usage and cost observations.
- Cancellation, timeout, partial output and unknown outcomes.

Missing Provider identifiers, terminal states, usage or cancellation evidence remain missing or explicitly unknown. An adapter must not fabricate them.

A normalized request/response shape must not erase Provider-specific lifecycle or failure semantics.

## 7. Failure and completion

Transport success, Provider acceptance, rate-limit recovery and partial stream delivery are not `Inference Completed`.

A timeout or lost ACK does not prove that the Provider was not invoked. Provider routing retry is not a substitute for reconciliation of the original Attempt.

Retry counts, backoff and cancellation behavior require Provider/model/workload-specific evidence. Non-idempotent side effects must not be blindly retried.

## 8. Calibration and measurements

The following remain **NOT YET MEASURED** unless separately supported by exact, current evidence:

- Provider latency distribution.
- First-token latency and streaming cadence.
- Cache hit rate and cache accounting accuracy.
- Timeout and cancellation behavior by Provider/Model.
- Retry/failover duplication and reconciliation.
- Rate-limit response and recovery.
- Refusal/content-filter classification coverage.
- Tool-call proposal/result round-trip conformance.
- Usage/cost reconciliation against Provider billing.

Cache thresholds, timeout values, retry counts and retry backoff require empirical calibration per relevant Provider/Model/workload; they are not cross-Provider constants.

## 9. Ownership and decision boundary

C owns integration research and adapter requirements.

C does not freeze:
- H Provider/BMCP schemas or wire decisions.
- B domain semantics.
- I identity, authorization, trust and privacy decisions.
- D lifecycle and Forget decisions.
- G Applied decisions.
- Storage persistence and Commit semantics.

Phase 1 BMCP remains read-only. The controlling architecture reference is `13-engineering-decisions/architecture-freeze-v3-contract.md`.

## 10. Normative constraints

- **TR1C-001 — Evidence scope:** Every capability claim MUST carry `OFFICIAL_DOC_VERIFIED`, `REPOSITORY_OBSERVED` or `NOT_VERIFIED`, and identify evidence scope.
- **TR1C-002 — Unverified claims:** `NOT_VERIFIED` MUST remain unknown; it MUST NOT prove that a capability exists or does not exist.
- **TR1C-003 — Version and license:** SDK, server, Model, protocol and license status MUST be recorded independently; documentation presence MUST NOT be treated as version pinning or license approval.
- **TR1C-004 — Compatibility:** OpenAI-compatible request shape MUST NOT prove equivalent lifecycle, streaming, error, Tool, cancellation, idempotency or security semantics.
- **TR1C-005 — Tool execution:** A Provider Tool/function-call proposal MUST NOT be treated as authorization, dispatch, execution or side-effect commitment.
- **TR1C-006 — Completion:** Provider transport success, handoff acceptance, rate-limit recovery or partial stream delivery MUST NOT be treated as `Inference Completed`.
- **TR1C-007 — Trust:** A successfully read or parsed Provider response MUST NOT be treated as trusted content without applicable downstream trust and policy checks.
- **TR1C-008 — Calibration:** Cache thresholds, timeouts, retry counts and retry backoff MUST be empirically calibrated per relevant Provider/Model/workload; MUST NOT be declared cross-Provider constants.
- **TR1C-009 — Evidence preservation:** Missing Provider identifiers, usage, terminal states and cancellation evidence MUST remain missing or explicitly unknown; implementations MUST NOT fabricate them.
- **TR1C-010 — Ownership:** This research MUST NOT freeze H/B/I/D/G/Storage-owned decisions or grant write authority to Phase 1 BMCP.

## 11. Official reference index

These are documentation surfaces used for observations, not immutable version pins.

**Providers and runtimes**
- https://platform.openai.com/docs/
- https://docs.anthropic.com/en/api/messages
- https://ai.google.dev/api/generate-content
- https://docs.vllm.ai/en/stable/serving/online_serving/openai_compatible_server/
- https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md
- https://docs.ollama.com/api/chat
- https://huggingface.co/docs/inference-providers/en/routing

**Frameworks and protocols**
- https://hermes-agent.nousresearch.com/docs/developer-guide/architecture
- https://langchain-ai.github.io/langgraph/concepts/human_in_the_loop/
- https://langchain-ai.github.io/langgraph/concepts/persistence/
- https://ai.pydantic.dev/
- https://openai.github.io/openai-agents-python/mcp/
- https://openai.github.io/openai-agents-python/tracing/
- https://learn.microsoft.com/en-us/agent-framework/migration-guide/from-autogen/
- https://modelcontextprotocol.io/specification/

## 12. Research conclusion

The ecosystem offers multiple Provider APIs, self-hosted inference servers, Agent runtimes and Tool/context protocols. Their surfaces overlap, but the evidence does not establish a universal semantic contract.

The defensible research direction remains a narrow Provider boundary, per-version capability evidence, preservation of Provider-native metadata, distinct failure/completion classifications and empirical conformance testing.

Adapter selection, framework adoption, dependency approval, retry policy, persistence semantics and Owner-level architecture decisions remain with their respective authorities.

## 13. 完整中文版本

**文档：** TECH-REALITY-001-C。
**Owner：** C — Agent 集成。C 负责 Agent 集成研究；H、B、I、D、G 与 Storage 分别保留各自权威。
**状态：** 研究基线，不是实现批准。
**研究证据截止：** 2026-12-06。
**证据层：** OFFICIAL_DOC_VERIFIED / REPOSITORY_OBSERVED / NOT_VERIFIED / NOT YET MEASURED。

本研究记录 Provider 与 Agent Framework 集成现实，不将 API 形状兼容转化为语义保证，也不冻结其他架构领域拥有的决策。`OFFICIAL_DOC_VERIFIED` 表示行为在已检查的官方文档中有描述，只验证文档声明，不验证部署版本；`REPOSITORY_OBSERVED` 表示在仓库 Checkout 或记录制品中观察到的事实，不证明该 Checkout 以外的行为；`NOT_VERIFIED` 表示证据不足，既不能证明能力存在，也不能证明能力不存在；`NOT YET MEASURED` 表示尚未进行运行时测量。文档核验、运行时核验、版本固定与许可证批准相互独立。

这是桌面研究和仓库检查，不是 Provider 认证、基准测试、安全审查、依赖批准或生产就绪评估。`REPOSITORY_OBSERVED`：被检查仓库包含先前研究制品。本轮研究没有发起实时外部 Model Provider 请求；Provider 延迟、缓存命中率、超时、重试、取消和 Model 输出一致性均未测量。

官方文档观察包括：OpenAI Responses API 的流式传输、Tool/Function Call 流程和受约束 Structured Outputs JSON Schema 表面（不意味着每个关键字或 Model 均支持）；Anthropic Messages API 的已检查版本 `2026-10-21`、`POST /v1/messages`、SSE、消息/Model/Stop Reason/Usage 字段、由客户端执行的 `tool_use`/`tool_result`，以及运行中的 Batch Request 可能无法中断；Google Gemini API 的 `streamGenerateContent`、响应/Model/Usage 元数据和返回给调用方的 Function Call Proposal（Proposal 不执行 Tool）；vLLM 的部分 OpenAI 兼容 Chat Completions、Responses 与 Embeddings Endpoint（适用性依 Model/任务而异，`--api-key` 不认证所有 Endpoint，包括 `/invocations`）；llama.cpp Server 的部分 OpenAI/Anthropic 兼容路由、流式、结构化 JSON、多模态和 Tool/Function Calling（依赖 Template，不声称完整 OpenAI API 兼容）；Ollama Chat API 的 `/api/chat` 流式、可选 Tools、JSON/JSON Schema 输出、完成标记、计时和 Token 计数器（没有通用 Operation ID 或取消保证）；Hugging Face Inference Providers 的 Router 可选择 Serving Provider 并可能重试另一 Provider（路由级重试不同于客户端 Attempt 与 Brain 幂等）。通用 OpenAI-compatible Endpoint 的熟悉请求形状不证明生命周期、错误、流、Tool、取消、幂等或安全语义等价，证据为 NOT_VERIFIED。

每个 Provider 的精确部署 API 日期、SDK Release、Model Snapshot/Revision、Server Build、Template、依赖清单及许可证状态都必须单独固定/审查。`latest`、`stable`、`main` 与 `v1beta` 等可移动引用不是部署版本固定。Provider 特定文档观察不能证明本仓库已完成集成或一致性验证。

Framework/Protocol 官方文档观察包括：Hermes Agent 的 Provider 解析、Model/Tool Loop、集中 Tool Registry、SQLite Session、Gateway 与 Profile 隔离（是 Agent Runtime 参考，不是 Brain 核心）；LangGraph 的 Checkpoint Pause/Resume（恢复的 Node 可能从起点重跑，因此先前副作用需要幂等保护或显式 Guard）；PydanticAI 的类型化 Agent/Tool 接口、Retry 控制和 Deferred Tool Result（Retry Budget 不证明外部副作用安全）；OpenAI Agents SDK 的 Agent、Tool、MCP、Session、人机协同及 Tracing（Tracing 存在数据/组织限制，包括 Zero Data Retention 限制）；AutoGen/Microsoft Agent Framework 的官方迁移路径及 Client、Orchestration、功能覆盖差异（不是可互换的包别名）；Model Context Protocol 是 Host/Client/Server Tool 与 Context 交换协议，不建立应用授权、Brain 身份或规范 Memory 权威。Framework Bundle 不替代 Provider Adapter、执行权威、Memory 权威或审计职责。

### 必须保留的语义区别

1. Request 形状兼容不等于生命周期兼容：Response ID、事件顺序、Finish Reason、Usage 与取消行为可能不同。
2. Tool/Function Call 对象是 Proposal，不是授权、Dispatch、执行或副作用 Commit。
3. Stream 关闭不必然表示推理成功；部分输出、Provider 错误、安全拦截与正常完成必须区分。
4. Provider 路由/重试不建立客户端 Attempt 或应用幂等。
5. Provider 报告的 Usage 是 Provider 证据；缺失、延迟、估算或定义不同的字段不得静默归一化。
6. Provider 能力不意味着每个 Model、Revision、Region、Endpoint 或 Serving Template 都支持。

这些是集成约束，不是宣称未经验证的能力不存在。SDK、Server、Model、Protocol 与 License 状态必须分别记录。本文件不批准任何 Provider、Agent Framework、SDK、Server Build、传递依赖或 Model License。确切版本、包来源、源 Revision、Build 选项、依赖清单和许可证声明须由适用 Owner 单独审查。缓存、超时、Retry、Cancellation、成本及 Tool 往返必须按具体 Provider/Model/工作负载测量；不得跨 Provider 推定统一性能常量。Phase 1 BMCP 保持只读。

### 规范约束

- **TR1C-001 — 证据范围：** 每项能力声明都必须带有 `OFFICIAL_DOC_VERIFIED`、`REPOSITORY_OBSERVED` 或 `NOT_VERIFIED` 分类，并标明证据范围。
- **TR1C-002 — 未验证声明：** `NOT_VERIFIED` 必须保持未知；不得据此证明某项能力存在或不存在。
- **TR1C-003 — 版本与许可证：** SDK、Server、Model、Protocol 和 License 状态必须分别记录；不得将文档存在视为版本固定或许可证批准。
- **TR1C-004 — 兼容性：** OpenAI 兼容请求形状不得证明生命周期、流式、错误、Tool、取消、幂等或安全语义等价。
- **TR1C-005 — Tool 执行：** 不得将 Provider Tool/Function Call Proposal 视为授权、Dispatch、执行或副作用 Commit。
- **TR1C-006 — 完成：** Provider 传输成功、交接接受、限流恢复或部分 Stream 交付均不得视为 `Inference Completed`。
- **TR1C-007 — 信任：** Provider 响应成功读取或解析后，若未执行适用的下游信任与政策检查，不得视为可信内容。
- **TR1C-008 — 校准：** 缓存阈值、Timeout、Retry 次数及 Retry Backoff 必须针对相关 Provider/Model/工作负载进行实测校准；不得声明为跨 Provider 常量。
- **TR1C-009 — 证据保留：** 缺失的 Provider 标识符、Usage、终态和取消证据必须继续保持缺失或明确标记未知；实现不得伪造这些信息。
- **TR1C-010 — 权属：** 本研究不得冻结 H/B/I/D/G/Storage 所有的决策，也不得授予 Phase 1 BMCP 写权限。

**裁决 Owner：** C 负责 Agent 集成研究；H、B、I、D、G 与 Storage 保留各自权威。**不能证明：** 生产部署、版本兼容、许可证批准、性能优势或跨 Owner 接受。所有未测量的性能/运行行为保持 NOT YET MEASURED；未核实的能力保持 NOT_VERIFIED。

## 14. Removed clauses

| Clause ID | Reason |
|---|---|
| None | TR1C-001–010 all retained. |

## 15. Change log

M12 documentation convergence: PR #2888 / AID-2027-042. Full session evidence: `14-ai-development/work-items/AID-2027-042/session-evidence.md`.
