# Agent Integration Conflict Register

**Document:** `TECH-REALITY-001-C`  
**Purpose:** Register cross-owner claims that may conflict, identify the authority required to adjudicate them, and prevent C integration work from silently deciding another Owner's contract.  
**Authority rule:** This register records evidence and unresolved claims. It is not an approval, architecture decision, or substitute for an explicit decision by the adjudicating Owner.

## 1. Status and handling rules

The `Current status` field has exactly four permitted values:

- `OPEN` — competing claims or an unresolved authority boundary remain. No authoritative Owner decision is cited.
- `RESOLVED_BY_OWNER` — an explicit decision by the adjudicating Owner is cited in the record. An integration author's interpretation is insufficient.
- `DEFERRED` — the adjudicating Owner has explicitly deferred the decision, and the deferral is cited.
- `NOT_A_CONFLICT` — the claims appear inconsistent but concern different semantic dimensions, objects, or time windows. The record must explain that distinction and identify any remaining independent decision.

Rules:

1. Every record must retain its stable `CF-` identifier.
2. Competing claims must be stated side by side. Do not rewrite one side as an agreed requirement.
3. `Adjudicating Owner` identifies who can decide the unresolved contract. It does not mean that Owner has already decided.
4. An `OPEN` record must name the evidence needed for adjudication and the concrete failure mode if it remains unresolved.
5. A `RESOLVED_BY_OWNER` record is invalid without a directly relevant Owner decision reference. Without that reference, use `OPEN`.
6. A `NOT_A_CONFLICT` record must explain why the apparent contradiction is not a contradiction. It must not conceal a still-open policy or implementation question.
7. C may document its own integration boundary and evidence. C must not infer another Owner's approval from a candidate, test result, branch, PR, trace, or author-side statement.
8. No record in this version authorizes a write, a lifecycle transition, a trust elevation, or a production deployment.

## 2. Conflict records

### CF-01 — Model Output authenticity versus factual status

- **Conflict topic:** Whether Model Output being authentic or attributable to a Provider makes its content a fact.
- **Involved Owners:** H, C, B; E and D are downstream consumers of evidence and lifecycle state.
- **Conflict statement — claim A:** H-side output and transport evidence may establish that a particular Provider or runtime emitted or returned particular bytes, within the applicable transport and trust contract.
- **Conflict statement — claim B:** C treats generated content as candidate data and invocation/output provenance, not as verified fact or Canonical Memory. B owns epistemic distinctions and Claim semantics.
- **Current status:** `NOT_A_CONFLICT`
- **Adjudicating Owner:** B for epistemic status and Claim interpretation; H for the precise scope of transport/origin evidence. This classification only separates the two claims; it does not decide either Owner's contract.
- **Required evidence:**
  1. Exact H contract identifying what origin, integrity, receipt, or signature evidence establishes and what it expressly does not establish.
  2. B-approved mapping of epistemic status and Claim/Evidence semantics.
  3. Cross-owner examples distinguishing Provider-origin authenticity, byte integrity, independent validation, and real-world truth.
  4. Consumer tests demonstrating that authenticated Provider output is not automatically promoted to `Verified` or Canonical Memory.
- **Related landed document references:**
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/inference-boundary-and-trust-model.md`
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/provider-outcome-and-execution-evidence.md`
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-decision-record.md`
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-cross-owner-contract-matrix.md`
  - `13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/fact-claim-identity-adr.md`
- **Why this is not a conflict:** Origin/authenticity and factual truth are different semantic dimensions. Evidence that a Provider emitted a response can support provenance or integrity; it cannot, by itself, establish that the response describes reality correctly. C's candidate-data boundary does not negate H's ability to attest transport or origin facts.
- **Failure mode if the distinction is not enforced:** A consumer treats a correctly signed or received hallucination as a verified fact, creates a false Claim, or promotes unvalidated model content into canonical memory. Conversely, rejecting all origin evidence because it does not prove truth destroys useful provenance.
- **Disposition boundary:** This `NOT_A_CONFLICT` classification does not authorize C to define B's epistemic model or H's evidence guarantees. Any proposed promotion rule remains subject to B/D/E authority.

### CF-02 — Authorization Evidence producer and authority

- **Conflict topic:** Who creates, evaluates, and attests Authorization Evidence for an Agent-initiated action.
- **Involved Owners:** I, C, client/runtime, H where transport carries the evidence.
- **Conflict statement — claim A:** I owns identity, authorization policy, and the authoritative decision for actor, action, resource, scope, and applicable policy state. Authorization Evidence must originate from the I-governed authorization process.
- **Conflict statement — claim B:** C or an Agent client may need to construct an action request, attach references, propagate a decision reference, and enforce a fail-closed integration boundary. That does not make C or the client the authorization authority.
- **Current status:** `OPEN`
- **Adjudicating Owner:** I.
- **Required evidence:**
  1. I-approved Authorization Evidence schema and producer contract.
  2. Explicit issuer identity, decision identity, subject/actor, action, resource, scope, policy version or epoch, validity interval, and revocation/currentness semantics as required by I.
  3. A documented distinction between an authorization request, an authorization decision, and evidence of that decision.
  4. Negative tests proving that client-supplied claims, Agent assertions, stale decisions, missing evidence, and forged references cannot authorize an action.
  5. H/C wire mapping that transports the evidence without changing its authority or meaning.
- **Related landed document references:**
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/inference-boundary-and-trust-model.md`
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-decision-record.md`
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-cross-owner-contract-matrix.md`
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/provider-outcome-and-execution-evidence.md`
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-telemetry.md`
- **Concrete failure mode if unresolved:** A client or Agent fabricates an authorization result, or a valid decision for one actor/scope/action is replayed for another. A destructive Tool call then executes without an I-authorized decision, while downstream logs misleadingly make the request appear authorized.
- **Interim integration boundary:** C may carry an opaque I-issued evidence reference and reject missing or invalid evidence when the applicable contract requires it. C MUST NOT issue, synthesize, upgrade, or reinterpret Authorization Evidence. Client-side checks are not I authorization.
- **Closure rule:** Remains `OPEN` until I publishes an explicit decision and the consuming interfaces and negative tests demonstrate conformance.

### CF-03 — Tool side-effect state versus call-result and audit ownership

- **Conflict topic:** Which Owner records the authoritative state of a Tool side effect, and how that state relates to the Agent call result and security audit.
- **Involved Owners:** C, I, Tool Runtime, H where transport/ACK evidence is involved, D where a Brain operation is involved.
- **Conflict statement — claim A:** C needs to record the Agent/Tool invocation lifecycle, attempt identity, observed call result, and evidence needed to reason about retry and reconciliation.
- **Conflict statement — claim B:** I owns authorization and security/audit policy and evidence. The Tool Runtime is the source of execution facts for effects it performs. D/Brain owns canonical Brain-operation acceptance and commit facts. None of those facts can be replaced by C's local call result.
- **Current status:** `OPEN`
- **Adjudicating Owner:** I for authorization/audit requirements; the accountable Tool Runtime Owner for authoritative Tool execution and side-effect evidence. D adjudicates Brain operation state where the effect is a Brain operation.
- **Required evidence:**
  1. An Owner-approved event and evidence ownership map for invocation, authorization, execution, side-effect outcome, reconciliation, and audit.
  2. A stable ToolInvocation identity and an explicit link to the applicable C Attempt and I authorization decision.
  3. Per-Tool declaration of idempotency scope, side-effect class, authoritative execution-result source, and reconciliation procedure.
  4. I-approved audit integrity, access, retention, and export requirements.
  5. Tests for timeout after dispatch, lost response, duplicate request, late result, partial side effect, cancellation, and conflicting execution observations.
- **Related landed document references:**
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/provider-outcome-and-execution-evidence.md`
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-telemetry.md`
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/inference-boundary-and-trust-model.md`
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-cross-owner-contract-matrix.md`
- **Concrete failure mode if unresolved:** A Tool performs an external side effect, but the Agent times out before receiving the response. C records only a timeout and retries; the Tool executes twice. Alternatively, C records a local success while I has no corresponding authorization audit evidence or the Tool Runtime has no authoritative execution receipt. Operators cannot determine whether the effect occurred, whether it was authorized, or whether retry is safe.
- **Interim integration boundary:** C may record its own invocation and observation facts, including `UNKNOWN` or `IN_DOUBT`. C MUST NOT claim that its call result is the authoritative side-effect record, I audit record, or D Brain commit.
- **Closure rule:** Remains `OPEN` until I and the accountable Tool Runtime Owner publish the ownership and evidence contract, with D's explicit acceptance for Brain effects.

### CF-04 — Forget semantics and Agent-layer caching

- **Conflict topic:** Whether an Agent may cache Forget-related state or continue using cached content after a Forget request or lifecycle transition.
- **Involved Owners:** D, C, Storage, I where global completion, authorization, retention, or physical-erasure policy applies.
- **Conflict statement — claim A:** D owns lifecycle and Forget semantics. Consumers must respect the current lifecycle fence and must not allow late work or stale references to resurrect suppressed targets.
- **Conflict statement — claim B:** C and Storage may use caches, local snapshots, references, or materialized data for performance and availability. A cached value may remain physically present after a lifecycle decision unless the cache and storage contracts define invalidation and suppression.
- **Current status:** `OPEN`
- **Adjudicating Owner:** D for Forget and lifecycle semantics; Storage for storage/cache invalidation guarantees; I for global completion, physical-erasure, retention, and policy obligations within I's authority.
- **Required evidence:**
  1. D-owned Forget contract specifying target identity, scope, effective point, fence/version semantics, and late-work behavior.
  2. Storage-owned cache and materialization invalidation contract, including propagation, failure, replay, and recovery behavior.
  3. I-owned decision on any global completion, physical erasure, retention, or legal-hold semantics.
  4. C integration tests for stale cache reads, delayed responses, offline Agent recovery, replayed Tool results, and late inference completion after a Forget fence changes.
  5. Explicit separation of logical suppression, consumer visibility, cache invalidation, and physical erasure.
- **Related landed document references:**
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-cross-owner-contract-matrix.md`
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/inference-boundary-and-trust-model.md`
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/provider-outcome-and-execution-evidence.md`
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-decision-record.md`
- **Concrete failure mode if unresolved:** An Agent resumes from a local checkpoint after a Forget operation and injects a stale cached memory into a new prompt or Tool call. A late inference result is then committed or reintroduced because the Agent treated cache presence as proof that the content remained eligible. A second failure is claiming physical erasure when only a logical suppression flag was applied.
- **Interim integration boundary:** C may cache only under an explicit, D/Storage-compatible invalidation and revalidation contract. C MUST NOT define Forget completion, override a D fence, or infer physical erasure from local cache deletion. Until the relevant contracts are explicit, cache reuse across an uncertain Forget boundary remains unsafe.
- **Closure rule:** Remains `OPEN` until D, Storage, and I publish their respective decisions and cross-owner tests cover stale and late data.

### CF-05 — Trace observability versus audit evidence

- **Conflict topic:** Whether an Agent trace, span, dashboard, or telemetry export can serve as authoritative security/audit evidence.
- **Involved Owners:** C, I, Observability/Telemetry.
- **Conflict statement — claim A:** C and Observability use distributed traces to correlate Agent, Inference, Tool, and Brain execution paths and diagnose incomplete or failed operations.
- **Conflict statement — claim B:** I owns security/audit evidence requirements, including integrity, access control, retention, deletion, legal hold, and export policy. Ordinary logs and traces are not inherently immutable or complete audit evidence.
- **Current status:** `OPEN`
- **Adjudicating Owner:** I for audit admissibility and policy; C/Observability for trace instrumentation and correlation conventions.
- **Required evidence:**
  1. I-approved definition of which events require audit records and the required integrity, completeness, identity, access, and retention properties.
  2. C/Observability trace and log schema, privacy allowlist, redaction rules, sampling behavior, and export boundary.
  3. A documented mapping, if any, from trace/span references to separately governed audit records.
  4. Tests proving required audit events are not lost through trace sampling, exporter failure, span truncation, or telemetry retention expiry.
  5. Negative tests proving TraceId/SpanId cannot be substituted for RequestId, OperationId, idempotency key, or authenticated Principal.
- **Related landed document references:**
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-telemetry.md`
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-decision-record.md`
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-cross-owner-contract-matrix.md`
- **Concrete failure mode if unresolved:** A sampled or expired trace is presented as proof that a destructive action was authorized and completed, even though the trace lacks an authenticated actor, durable decision evidence, or an integrity-protected audit record. Alternatively, an audit investigation fails because the only record was an ephemeral span discarded by telemetry retention.
- **Interim integration boundary:** A trace may establish observed causal correlation within its instrumentation limits. It MUST NOT be treated as an I audit record or proof of authorization, side-effect completion, Brain commit, or G Applied. I audit requirements remain authoritative.
- **Closure rule:** Remains `OPEN` until I explicitly defines the audit evidence boundary and the trace-to-audit relationship, if one is permitted.

### CF-06 — Phase 1 BMCP read-only boundary versus Phase 2 write admission

- **Conflict topic:** Whether a Phase 2 write capability can be inferred from Phase 1 BMCP read-only integration or from C's Agent write-request plumbing.
- **Involved Owners:** B, H, C; I and D are relevant to authorization and lifecycle admission.
- **Conflict statement — claim A:** The Phase 1 BMCP integration boundary is read-only. A read path does not grant write authority or imply that a write endpoint, schema, or lifecycle transition is approved.
- **Conflict statement — claim B:** C may need to design Agent-side request construction, Tool routing, and future write-admission integration so that a later phase can be implemented without redesigning the entire adapter. That engineering preparation is not itself Phase 2 admission.
- **Current status:** `OPEN`
- **Adjudicating Owner:** B and H jointly for the BMCP domain and interface contract; I for authorization requirements; D for lifecycle and commit admission. C does not adjudicate write eligibility.
- **Required evidence:**
  1. B/H explicit Phase 1 read-only contract identifying permitted operations and rejecting write or mutation paths.
  2. B/H explicit Phase 2 admission decision specifying the write surface, typed request/response contract, versioning, and compatibility requirements.
  3. I-approved authorization evidence and capability policy for each write action.
  4. D-approved lifecycle/commit semantics and idempotency/reconciliation behavior.
  5. Negative Phase 1 tests proving write requests fail closed, plus separately approved Phase 2 tests proving the full authorization and commit boundary.
- **Related landed document references:**
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-cross-owner-contract-matrix.md`
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-decision-record.md`
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/inference-boundary-and-trust-model.md`
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/provider-outcome-and-execution-evidence.md`
- **Concrete failure mode if unresolved:** A generic Agent adapter exposes a write operation during Phase 1 because the client assumes that read connectivity implies mutation permission. A request is accepted by the transport but lacks I authorization or D lifecycle admission; the system either mutates canonical state prematurely or reports a successful write that never committed.
- **Interim integration boundary:** C may prepare non-operative interfaces or internal abstractions for a future write path, provided they cannot be invoked as an enabled Phase 1 capability. C MUST NOT expose, enable, or describe Phase 2 writes as admitted without the required B/H, I, and D decisions.
- **Closure rule:** Remains `OPEN` until B/H explicitly define phase admission and I/D approve their respective authority boundaries. A C-side implementation or passing local test is not an Owner admission decision.

## 3. Cross-record semantic guardrails

The following distinctions are mandatory when recording, displaying, retrying, or reconciling integration outcomes:

1. `HANDOFF_ACCEPTED` is not `Inference Completed`.
2. `Inference Completed` is not `Output Received`.
3. `Output Received` is not `Validated`.
4. `Validated` is not `Brain Commit`.
5. `Brain Commit` is not `G Applied`.
6. `Verified Read` is not `Content Trusted`.
7. `Tool Success` is not `Brain Commit`.
8. A trace observation is not an authorization decision or audit record.
9. A client request is not Authorization Evidence.
10. Cache deletion is not, by itself, proof of Forget completion or physical erasure.

These are separate facts with different evidence sources and decision authorities. A consumer MUST NOT collapse them into a single success flag or infer a later state from an earlier one.

## 4. Status summary and adjudication queue

| Conflict ID | Current status | Adjudicating Owner | Required next decision |
|---|---|---|---|
| CF-01 | NOT_A_CONFLICT | B; H within transport/origin scope | Preserve the distinction between output origin/integrity and epistemic truth; B owns epistemic interpretation |
| CF-02 | OPEN | I | Publish Authorization Evidence producer and decision contract |
| CF-03 | OPEN | I; accountable Tool Runtime Owner; D for Brain effects | Publish side-effect, call-result, and audit evidence ownership |
| CF-04 | OPEN | D; Storage; I within I policy scope | Publish Forget, cache invalidation, and global/physical completion boundaries |
| CF-05 | OPEN | I; C/Observability within instrumentation scope | Define audit admissibility and trace-to-audit relationship |
| CF-06 | OPEN | B/H; I and D within their respective authority | Explicitly separate Phase 1 read-only from Phase 2 write admission |

No record is `RESOLVED_BY_OWNER` or `DEFERRED` in this version. No explicit cross-owner adjudication reference sufficient to justify either status is recorded here. The existing C decision record contains C-owned boundary decisions and candidates; it is not a substitute for B, D, H, or I approval.

## 5. Evidence and change control

- An Owner decision must be referenced by its repository path and exact decision identifier or section. If a decision is versioned by commit or Blob, record the exact reference when verified. Do not invent or abbreviate an unverified SHA.
- If a cited Owner decision is superseded, withdrawn, or no longer current, reopen the affected record until the current authority is established.
- A PR marked Draft, a proposed schema, a candidate contract, a local test, or a CI pass is evidence of work or conformance within its tested scope. None independently establishes cross-owner approval, production deployment, authorization, or runtime execution.
- If a required source, run, or runtime observation has not been inspected, record `NOT YET MEASURED` or `NOT VERIFIED`; do not fill the gap with a plausible value.
- Updating this register does not close a conflict. Closure requires the evidence and authority specified in the relevant record.
- Any integration implementation that depends on an `OPEN` record must preserve the fail-closed boundary and document the dependency. It must not silently select one claim as the default.

---

## 完整中文版本

# Agent 集成冲突登记

**文档：** `TECH-REALITY-001-C`  
**目的：** 登记可能存在冲突的跨 Owner 主张，明确有权裁决的 Owner，并防止 C 集成工作在没有明确授权的情况下替其他 Owner 决定契约。  
**权威规则：** 本登记记录证据和未决主张。它不是批准、架构决策，也不能替代裁决 Owner 的明确决定。

## 1. 状态与处理规则

`当前状态` 字段只允许以下四个值：

- `OPEN` — 存在相互竞争的主张或未解决的权威边界；没有引用权威 Owner 的决定。
- `RESOLVED_BY_OWNER` — 已引用裁决 Owner 的明确决定。集成作者自己的解释不够。
- `DEFERRED` — 裁决 Owner 已明确推迟决定，并且有相应引用。
- `NOT_A_CONFLICT` — 表面上主张不一致，但实际涉及不同语义维度、对象或时间窗口。记录必须解释这种区别，并指出仍然独立存在的决策事项。

规则：

1. 每条记录必须保留稳定的 `CF-` 标识符。
2. 必须并列陈述竞争主张，不得把任何一方改写成双方已经同意的要求。
3. `裁决 Owner` 表示谁有权决定未决契约，不表示该 Owner 已经作出决定。
4. `OPEN` 记录必须列出裁决所需证据，以及未解决时会出现的具体失效模式。
5. 没有直接相关的 Owner 决策引用，`RESOLVED_BY_OWNER` 状态无效。缺少该引用时必须使用 `OPEN`。
6. `NOT_A_CONFLICT` 记录必须解释为何表面矛盾实际并不矛盾，不得借此掩盖仍未解决的策略或实现问题。
7. C 可以记录自己的集成边界和证据。C 不得根据候选方案、测试结果、分支、PR、Trace 或作者声明推断其他 Owner 已经批准。
8. 本版本没有任何记录授权写入、生命周期转换、信任提升或生产部署。

## 2. 冲突记录

### CF-01 — Model Output 来源真实性与事实状态

- **冲突主题：** Model Output 具有真实性或可归属的 Provider 来源，是否意味着其内容就是事实。
- **涉及 Owner：** H、C、B；E 和 D 是证据与生命周期状态的下游使用方。
- **冲突陈述 — 主张 A：** H 侧输出和传输证据可以在适用的传输与信任契约范围内，证明特定 Provider 或 Runtime 发出或返回了特定字节。
- **冲突陈述 — 主张 B：** C 将生成内容视为候选数据以及调用/输出来源证据，而不是已验证事实或 Canonical Memory。B 拥有认识论区分和 Claim 语义。
- **当前状态：** `NOT_A_CONFLICT`
- **裁决 Owner：** B 负责认识论状态和 Claim 解释；H 负责传输/来源证据的精确范围。本分类只区分双方主张，不替任一 Owner 决定契约。
- **所需证据：**
  1. H 的精确契约，说明来源、完整性、接收或签名证据能够证明什么，以及明确不能证明什么。
  2. B 批准的认识论状态和 Claim/Evidence 语义映射。
  3. 区分 Provider 来源真实性、字节完整性、独立验证和现实世界事实的跨 Owner 示例。
  4. 消费者测试，证明经过认证的 Provider 输出不会自动升级为 `Verified` 或 Canonical Memory。
- **相关已落盘文档引用：**
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/inference-boundary-and-trust-model.md`
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/provider-outcome-and-execution-evidence.md`
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-decision-record.md`
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-cross-owner-contract-matrix.md`
  - `13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/fact-claim-identity-adr.md`
- **为何不是冲突：** 来源/真实性与事实真伪属于不同语义维度。Provider 发出响应的证据可以支持来源或完整性，但本身不能证明响应描述的现实情况正确。C 的候选数据边界不否定 H 对传输或来源事实进行证明的能力。
- **未区分时的失效模式：** 消费者把正确签名或接收的幻觉当成已验证事实，创建错误 Claim，或将未经验证的模型内容提升为规范记忆。反过来，如果因为来源证据不能证明事实真伪就否定所有来源证据，也会破坏有价值的来源链。
- **处置边界：** `NOT_A_CONFLICT` 分类不授权 C 定义 B 的认识论模型或 H 的证据保证。任何内容提升规则仍受 B/D/E 权威约束。

### CF-02 — Authorization Evidence 的产生者与权威归属

- **冲突主题：** 谁为 Agent 发起的动作创建、评估并证明 Authorization Evidence。
- **涉及 Owner：** I、C、客户端/Runtime，以及承载该证据的 H。
- **冲突陈述 — 主张 A：** I 拥有身份、授权策略，以及针对 Actor、Action、Resource、Scope 和适用策略状态的权威决定。Authorization Evidence 必须来自 I 治理的授权流程。
- **冲突陈述 — 主张 B：** C 或 Agent 客户端可能需要构造动作请求、附加引用、传递决定引用，并在集成边界执行 Fail Closed。这并不会使 C 或客户端成为授权权威。
- **当前状态：** `OPEN`
- **裁决 Owner：** I。
- **所需证据：**
  1. I 批准的 Authorization Evidence Schema 和 Producer 契约。
  2. 按 I 的要求明确 Issuer 身份、Decision 身份、Subject/Actor、Action、Resource、Scope、Policy Version 或 Epoch、有效期和撤销/当前性语义。
  3. 明确区分授权请求、授权决定和该决定的证据。
  4. 负向测试证明客户端提供的声明、Agent 自我断言、过期决定、缺失证据和伪造引用均不能授权动作。
  5. H/C Wire Mapping 在不改变证据权威性或语义的情况下传输该证据。
- **相关已落盘文档引用：**
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/inference-boundary-and-trust-model.md`
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-decision-record.md`
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-cross-owner-contract-matrix.md`
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/provider-outcome-and-execution-evidence.md`
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-telemetry.md`
- **未裁决时的具体失效模式：** 客户端或 Agent 伪造授权结果，或者将某个 Actor/Scope/Action 的有效决定重放到另一个对象上。随后破坏性 Tool 调用在没有 I 授权决定的情况下执行，而下游日志却错误地显示该请求已获授权。
- **临时集成边界：** 在适用契约要求时，C 可以传递 I 签发的不透明证据引用，并拒绝缺失或无效证据。C MUST NOT 签发、合成、升级或重新解释 Authorization Evidence。客户端检查不等于 I 授权。
- **关闭规则：** 必须等待 I 发布明确决定，并且消费接口和负向测试证明符合该决定后，才能关闭。

### CF-03 — Tool 副作用状态与调用结果、审计记录的归属

- **冲突主题：** 哪个 Owner 记录 Tool 副作用的权威状态，以及该状态如何关联 Agent 调用结果和安全审计。
- **涉及 Owner：** C、I、Tool Runtime；涉及传输/ACK 证据时还包括 H；涉及 Brain 操作时还包括 D。
- **冲突陈述 — 主张 A：** C 需要记录 Agent/Tool 调用生命周期、Attempt 身份、观察到的调用结果，以及用于重试和对账的证据。
- **冲突陈述 — 主张 B：** I 拥有授权与安全审计策略及其证据。Tool Runtime 是其执行副作用的执行事实来源。D/Brain 拥有规范 Brain Operation 的接受和提交事实。这些事实都不能被 C 的本地调用结果替代。
- **当前状态：** `OPEN`
- **裁决 Owner：** I 负责授权/审计要求；负责该 Tool 的 Tool Runtime Owner 负责权威执行和副作用证据。若副作用是 Brain Operation，则由 D 裁决 Brain 操作状态。
- **所需证据：**
  1. Owner 批准的事件与证据归属图，覆盖调用、授权、执行、副作用结果、对账和审计。
  2. 稳定的 ToolInvocation 身份，以及与适用 C Attempt 和 I 授权决定之间的明确关联。
  3. 每个 Tool 对幂等作用域、副作用类别、权威执行结果来源和对账流程的声明。
  4. I 批准的审计完整性、访问、保留和导出要求。
  5. 覆盖派发后超时、响应丢失、重复请求、迟到结果、部分副作用、取消和冲突执行观察的测试。
- **相关已落盘文档引用：**
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/provider-outcome-and-execution-evidence.md`
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-telemetry.md`
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/inference-boundary-and-trust-model.md`
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-cross-owner-contract-matrix.md`
- **未裁决时的具体失效模式：** Tool 已执行外部副作用，但 Agent 在收到响应前超时。C 只记录超时并重试，导致 Tool 执行两次。另一种失效是 C 记录本地成功，但 I 没有对应的授权审计证据，或者 Tool Runtime 没有权威执行回执。运维人员无法判断副作用是否发生、是否获授权、以及重试是否安全。
- **临时集成边界：** C 可以记录自己的调用和观察事实，包括 `UNKNOWN` 或 `IN_DOUBT`。C MUST NOT 声称自己的调用结果就是权威副作用记录、I 审计记录或 D Brain Commit。
- **关闭规则：** 必须等待 I 和负责的 Tool Runtime Owner 发布证据归属契约；涉及 Brain 副作用时，还必须有 D 的明确接受。

### CF-04 — Forget 语义与 Agent 层缓存

- **冲突主题：** Forget 请求或生命周期转换发生后，Agent 是否可以缓存 Forget 相关状态，或继续使用缓存内容。
- **涉及 Owner：** D、C、Storage；若涉及全局完成、授权、保留或物理擦除策略，还包括 I。
- **冲突陈述 — 主张 A：** D 拥有生命周期和 Forget 语义。消费者必须遵守当前生命周期 Fence，不得让迟到任务或过期引用重新激活已抑制的目标。
- **冲突陈述 — 主张 B：** C 和 Storage 可能为了性能与可用性使用缓存、本地快照、引用或物化数据。如果缓存和存储契约没有定义失效与抑制行为，生命周期决定发生后，缓存中的值仍可能物理存在。
- **当前状态：** `OPEN`
- **裁决 Owner：** D 负责 Forget 和生命周期语义；Storage 负责存储/缓存失效保证；I 在其权限范围内负责全局完成、物理擦除、保留和法律义务。
- **所需证据：**
  1. D 拥有的 Forget 契约，明确目标身份、Scope、生效点、Fence/版本语义和迟到任务处理方式。
  2. Storage 拥有的缓存与物化数据失效契约，包括传播、故障、重放和恢复行为。
  3. I 对任何全局完成、物理擦除、保留或 Legal Hold 语义的决定。
  4. C 对过期缓存读取、延迟响应、离线 Agent 恢复、重放 Tool 结果，以及 Forget Fence 变化后迟到推理完成的集成测试。
  5. 明确区分逻辑抑制、消费者可见性、缓存失效和物理擦除。
- **相关已落盘文档引用：**
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-cross-owner-contract-matrix.md`
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/inference-boundary-and-trust-model.md`
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/provider-outcome-and-execution-evidence.md`
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-decision-record.md`
- **未裁决时的具体失效模式：** Forget 操作后，Agent 从本地 Checkpoint 恢复，并将过期缓存记忆重新注入新 Prompt 或 Tool 调用。迟到推理结果随后被提交或重新引入，因为 Agent 将缓存仍然存在误认为内容仍符合使用条件。另一种失效是系统只应用了逻辑抑制标记，却宣称已完成物理擦除。
- **临时集成边界：** C 只能在明确兼容 D/Storage 失效契约的前提下缓存。C MUST NOT 定义 Forget 完成、覆盖 D Fence，或根据本地删除缓存推断物理擦除。在相关契约尚不明确时，跨越不确定 Forget 边界复用缓存是不安全的。
- **关闭规则：** 必须等待 D、Storage 和 I 分别发布各自决定，并且跨 Owner 测试覆盖过期和迟到数据。

### CF-05 — Trace 可观测性与审计证据

- **冲突主题：** Agent Trace、Span、Dashboard 或遥测导出能否作为权威安全/审计证据。
- **涉及 Owner：** C、I、Observability/Telemetry。
- **冲突陈述 — 主张 A：** C 和 Observability 使用分布式 Trace 关联 Agent、Inference、Tool 和 Brain 执行路径，并诊断不完整或失败的操作。
- **冲突陈述 — 主张 B：** I 拥有安全/审计证据要求，包括完整性、访问控制、保留、删除、Legal Hold 和导出策略。普通日志与 Trace 本身并不天然具备不可变性或完整性。
- **当前状态：** `OPEN`
- **裁决 Owner：** I 负责审计可采信性和策略；C/Observability 在 Instrumentation 范围内负责 Trace 和关联约定。
- **所需证据：**
  1. I 批准的定义，明确哪些事件必须生成审计记录，以及所需的完整性、完整度、身份、访问和保留属性。
  2. C/Observability 的 Trace 与 Log Schema、隐私白名单、脱敏规则、Sampling 行为和导出边界。
  3. 如允许，提供从 Trace/Span 引用映射到独立治理审计记录的文档。
  4. 测试证明必需审计事件不会因 Trace Sampling、Exporter 故障、Span 截断或遥测保留期到期而丢失。
  5. 负向测试证明 TraceId/SpanId 不能替代 RequestId、OperationId、幂等键或经过认证的 Principal。
- **相关已落盘文档引用：**
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-telemetry.md`
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-decision-record.md`
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-cross-owner-contract-matrix.md`
- **未裁决时的具体失效模式：** 一个经过 Sampling 或已过期的 Trace 被用来证明破坏性操作已获授权并完成，但该 Trace 缺少经过认证的 Actor、持久化决定证据或完整性保护审计记录。另一种失效是审计调查失败，因为唯一记录只是一个已被遥测保留策略丢弃的临时 Span。
- **临时集成边界：** Trace 可以在其 Instrumentation 能力范围内建立观察到的因果关联。Trace MUST NOT 被视为 I 审计记录，也不能证明授权、副作用完成、Brain Commit 或 G Applied。I 的审计要求仍然具有权威性。
- **关闭规则：** 必须等待 I 明确规定审计证据边界，以及 Trace 与 Audit 的关系（如果允许建立这种关系）。

### CF-06 — Phase 1 BMCP 只读边界与 Phase 2 写入准入

- **冲突主题：** 能否从 Phase 1 BMCP 只读集成，或 C 的 Agent 写请求接口准备工作，推断 Phase 2 写能力已获准入。
- **涉及 Owner：** B、H、C；授权和生命周期准入还涉及 I 与 D。
- **冲突陈述 — 主张 A：** Phase 1 BMCP 集成边界是只读的。读取路径不授予写权限，也不意味着写端点、Schema 或生命周期转换已经获批。
- **冲突陈述 — 主张 B：** C 可能需要设计 Agent 侧请求构造、Tool 路由和未来写入准入集成，以避免后续阶段彻底重做 Adapter。但这种工程准备本身并不代表 Phase 2 已获准入。
- **当前状态：** `OPEN`
- **裁决 Owner：** B 与 H 联合负责 BMCP 领域和接口契约；I 负责授权要求；D 负责生命周期与 Commit 准入。C 无权裁决写入资格。
- **所需证据：**
  1. B/H 明确批准的 Phase 1 只读契约，列出允许操作，并拒绝写入或变更路径。
  2. B/H 明确的 Phase 2 准入决定，规定写入接口、类型化请求/响应契约、版本管理和兼容性要求。
  3. I 对每种写操作批准的 Authorization Evidence 和 Capability Policy。
  4. D 批准的生命周期/Commit 语义及幂等/对账行为。
  5. Phase 1 负向测试证明写请求 Fail Closed；以及单独获批的 Phase 2 测试，证明完整授权和 Commit 边界。
- **相关已落盘文档引用：**
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-cross-owner-contract-matrix.md`
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-decision-record.md`
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/inference-boundary-and-trust-model.md`
  - `13-engineering-decisions/technology-research/TECH-REALITY-001-C/provider-outcome-and-execution-evidence.md`
- **未裁决时的具体失效模式：** 通用 Agent Adapter 因客户端误以为读取连接意味着拥有变更权限，而在 Phase 1 暴露写操作。请求虽然被传输层接受，却没有 I 授权或 D 生命周期准入；系统因此提前修改规范状态，或者报告一个实际上从未 Commit 的写入成功。
- **临时集成边界：** C 可以为未来写入路径准备非操作性接口或内部抽象，但必须保证它们不能作为已启用的 Phase 1 能力被调用。C MUST NOT 在缺少 B/H、I 和 D 所需决定时暴露、启用或宣称 Phase 2 写入已获准入。
- **关闭规则：** 必须等待 B/H 明确规定阶段准入，并由 I/D 在各自权威范围内批准。C 侧实现或本地测试通过都不是 Owner 准入决定。

## 3. 跨记录语义护栏

记录、展示、重试或对账集成结果时，必须遵守以下区分：

1. `HANDOFF_ACCEPTED` 不等于 `Inference Completed`。
2. `Inference Completed` 不等于 `Output Received`。
3. `Output Received` 不等于 `Validated`。
4. `Validated` 不等于 `Brain Commit`。
5. `Brain Commit` 不等于 `G Applied`。
6. `Verified Read` 不等于 `Content Trusted`。
7. `Tool Success` 不等于 `Brain Commit`。
8. Trace 观察不等于授权决定或审计记录。
9. 客户端请求不等于 Authorization Evidence。
10. 删除缓存本身不证明 Forget 已完成或已完成物理擦除。

这些是具有不同证据来源和决策权威的独立事实。消费者 MUST NOT 将它们合并为单一成功标志，也不得根据较早阶段的状态推断较晚阶段已经发生。

## 4. 状态摘要与裁决队列

| 冲突 ID | 当前状态 | 裁决 Owner | 所需下一项决定 |
|---|---|---|---|
| CF-01 | NOT_A_CONFLICT | B；H 在传输/来源范围内 | 保留输出来源/完整性与认识论事实之间的区别；认识论解释由 B 负责 |
| CF-02 | OPEN | I | 发布 Authorization Evidence 产生者与决定契约 |
| CF-03 | OPEN | I；负责的 Tool Runtime Owner；Brain 副作用由 D 负责 | 发布副作用、调用结果和审计证据归属 |
| CF-04 | OPEN | D；Storage；I 在 I 策略范围内负责 | 发布 Forget、缓存失效和全局/物理完成边界 |
| CF-05 | OPEN | I；C/Observability 在 Instrumentation 范围内负责 | 定义审计可采信性及 Trace 与 Audit 的关系 |
| CF-06 | OPEN | B/H；I 和 D 在各自权威范围内负责 | 明确区分 Phase 1 只读与 Phase 2 写入准入 |

本版本没有任何 `RESOLVED_BY_OWNER` 或 `DEFERRED` 记录。当前没有记录到足以支持这两种状态的明确跨 Owner 裁决引用。现有 C 决策记录包含 C 自有边界决策和候选方案，不能替代 B、D、H 或 I 的批准。

## 5. 证据与变更控制

- Owner 决策必须引用仓库路径及精确决策标识符或章节。如果决策通过 Commit 或 Blob 版本化，只有在核实后才能记录精确引用。不得编造或缩写未经核实的 SHA。
- 如果引用的 Owner 决策已被替代、撤回或不再是当前版本，必须重新打开受影响记录，直到当前权威得到确认。
- 标记为 Draft 的 PR、提议中的 Schema、候选契约、本地测试或 CI 通过，只能证明相应工作或其测试范围内的符合性。它们都不能单独证明跨 Owner 批准、生产部署、授权或运行时执行。
- 如果所需源文件、运行记录或运行时观察尚未检查，必须记录 `NOT YET MEASURED` 或 `NOT VERIFIED`，不得用看似合理的数值填补空白。
- 更新本登记不等于关闭冲突。关闭必须满足相应记录规定的证据和权威要求。
- 依赖 `OPEN` 记录的集成实现必须保留 Fail Closed 边界并记录依赖。不得默默选择某一方主张作为默认规则。
