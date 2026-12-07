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

## 13. 中文要点

本研究是桌面研究和仓库观察，不是 Provider 认证、基准测试、安全审查、依赖批准或生产就绪证明。

官方文档只能证明文档所描述的行为，不能证明部署版本一致。兼容请求格式不等于生命周期兼容。Tool Call Proposal 不等于授权或执行。传输成功不等于推理完成。缺失的 ID、Usage、终态和取消证据不得编造。

Provider、SDK、Model、Protocol 和 License 必须分别核对。性能、缓存、Timeout、Retry、Cancellation、成本及 Tool 往返均须按具体工作负载测量。Phase 1 BMCP 只读。

证据层：OFFICIAL_DOC_VERIFIED / REPOSITORY_OBSERVED / NOT_VERIFIED / NOT YET MEASURED。
裁决 Owner：C 负责集成研究；外部决策由 H、B、I、D、G、Storage 各自负责。
不能证明：生产部署、版本兼容、许可证批准、性能优势或跨 Owner 接受。

## 14. Removed clauses

| Clause ID | Reason |
|---|---|
| None | TR1C-001–010 all retained. |

## 15. Change log

M12 documentation convergence: PR #2888 / AID-2027-042. Full session evidence: `14-ai-development/work-items/AID-2027-042/session-evidence.md`.
