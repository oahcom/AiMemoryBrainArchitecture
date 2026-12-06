# Agent Integration Cross-Owner Contract Matrix

**Document:** `TECH-REALITY-001-C`  
**Status:** Cross-owner interface constraints and reconciliation reference; not an Owner approval or architecture freeze.  
**Scope:** Agent integration (C) and its interfaces with H, B, I, D, G, and Storage.  
**Purpose:** Make authority boundaries, evidence limits, and unresolved cross-owner decisions explicit. Prevent C integration behavior from being mistaken for proof owned by another authority.

## 1. Reading rules and authority model

This matrix describes interface constraints visible from the C integration boundary. It does not transfer authority to C, approve another Owner's proposal, or declare a cross-owner contract frozen.

The Owner columns identify the authority responsible for the relevant semantic decision:

| Owner | Authority boundary |
|---|---|
| **C — Agent Integration** | Agent orchestration, logical request/attempt coordination, handoff reporting, and integration-side evidence capture. C does not own provider execution truth or downstream canonical state. |
| **H — Provider / Inference** | Provider-facing execution and inference evidence, provider/runtime delivery semantics, and H-owned wire/adapter contracts. |
| **B — Domain / Contract** | Canonical domain concepts, typed domain references, and domain-level contract semantics. |
| **I — Identity / Authorization / Audit** | Principal and delegation trust, authorization decisions and evidence, policy, revocation, and I-governed audit/identity semantics. |
| **D — Forget / Lifecycle** | Canonical Forget semantics, lifecycle transitions, Forget fences, and D-owned suppression/lineage rules. |
| **G — Applied / Publication** | Context publication and Applied semantics, including the authoritative Applied predicate and record. |
| **Storage** | Durable persistence, commit/visibility, transaction and recovery semantics, and Storage-owned evidence durability. |

### 1.1 Status vocabulary

Each matrix row has exactly one document status:

- `CONSTRAINT_ONLY` — this document states a boundary C must respect. It does not establish that the cross-owner implementation or contract has been accepted.
- `REFERENCE` — this document records an existing reference rule or observed distinction. It is not an approval, production guarantee, or joint freeze.
- `OPEN` — the interface or cross-owner decision remains unresolved. The row identifies the Owner or Owners required to decide it.

An `OPEN` cell is deliberately unresolved. It must not be completed by inventing a default, alias, inferred authority, or convenient implementation assumption.

### 1.2 Evidence limits

This matrix can establish the boundaries and non-equivalences stated in this document. It cannot independently establish that another Owner's implementation is deployed, that a proposed schema is accepted, that a provider actually completed inference, or that a durable state transition occurred.

Where an Owner's exact contract, evidence carrier, or consumer acceptance is unavailable, the correct status remains `OPEN` or `NOT VERIFIED`. A reference to a candidate document or test is not an acceptance decision.

## 2. Cross-owner contract matrix

In the cells below:

- **Owns** identifies the relevant authority.
- **C constraint** describes what C must do or must not claim.
- **OPEN** identifies the Owner decision still required.
- **N/A** means the row does not assign that particular semantic authority to the Owner; it does not mean that Owner has no responsibilities elsewhere.

| Interface area | C — Agent Integration | H — Provider / Inference | B — Domain / Contract | I — Identity / Authorization / Audit | D — Forget / Lifecycle | G — Applied / Publication | Storage | What this document can prove | What this document cannot prove | Document status |
|---|---|---|---|---|---|---|---|---|---|---|
| **1. Request, Attempt, and domain identity** | C coordinates logical requests and attempts; it must preserve distinct opaque references and must not invent canonical domain types. | H supplies provider/runtime identifiers where available; it does not define B domain identity by implication. | **Owns** canonical domain concepts and typed domain references. Must decide the authoritative types and semantics used at domain boundaries. | Owns principal identity and trust, not C request identity. | Owns lifecycle identity and Forget-specific references. | Owns Applied identity and its binding rules. | Owns storage/transaction participant identity and durable record identity. | It can require identity separation and identify which references need owner-approved typing. | It cannot prove that a C-generated string is a B-approved typed reference, that two differently named IDs are aliases, or that a trace/correlation ID authenticates a principal. | `CONSTRAINT_ONLY` |
| **2. Handoff and provider execution** | C owns the classification of whether its exact final request crossed the handoff boundary and the C-owned handoff outcome evidence. | **Owns** provider/runtime execution truth and the authoritative evidence for execution start, completion, failure, or unknown state. | Defines domain interpretation of an inference result, not provider execution truth. | Governs authorization to invoke protected operations; does not manufacture provider execution evidence. | May constrain whether late work remains admissible under current lifecycle/Forget state. | May consume eligible evidence for Applied decisions; does not determine provider completion. | Persists evidence according to its own contract; persistence does not create provider execution truth. | It can preserve the distinction between a C handoff outcome and H-owned execution evidence. | It cannot prove that an accepted handoff started or completed inference, or that a provider-side terminal state was durably recorded. H must decide the authoritative execution evidence contract. | `OPEN` |
| **3. Output receipt and validation** | C may record that response bytes/events were received and may invoke explicitly defined validators. Receipt must remain separate from validation. | **Owns** provider-originated response and execution evidence, including provider-native terminal/error metadata where available. | **Owns** domain contract meaning and domain-level validity criteria. | Owns trust and authorization requirements for protected use of the output. | Owns lifecycle/Forget admissibility checks before a result can affect lifecycle state. | Owns the acceptance criteria for use in an Applied context. | Owns durable storage and retrieval guarantees for stored output/evidence. | It can state whether output receipt, parsing, and a named validation step are separate events. | It cannot prove content truth, domain correctness, authorization, lifecycle admissibility, Applied status, or canonical persistence merely because bytes were received or parsed. B/H and relevant downstream Owners must decide their respective criteria. | `OPEN` |
| **4. Authorization and identity evidence** | C consumes authorization decisions and evidence through the approved interface; it must not self-issue or fabricate authorization evidence. | H may enforce or report provider-side credentials and transport authentication within H's contract; those do not replace I authorization. | B defines domain principal/reference types, subject to I's identity authority. | **Owns** Authorization Evidence, principal/delegation trust, policy, PermissionEpoch, revocation, and authorization semantics. | D may require current authorization evidence for Forget-related transitions; it does not issue I evidence. | G may require authorization predicates for Applied/publication; it does not issue I evidence. | Storage persists evidence under its contract; persistence does not authenticate its issuer. | It can require C to carry and revalidate I-governed evidence at the relevant protected boundary. | It cannot prove a principal is trusted, permission is current, revocation has not won, or an authorization receipt is valid. I must define and approve the evidence and verification contract. | `OPEN` |
| **5. Forget and lifecycle admissibility** | C must treat Forget/lifecycle state as an external authoritative predicate and recheck it at the boundaries specified by D. C must not define Forget semantics. | H execution or late provider results do not override a current Forget fence. | B owns domain-level types and meanings used by lifecycle records. | I owns authorization and any I-governed global/physical completion evidence; it is not replaced by D or C. | **Owns** Forget semantics, canonical lifecycle transitions, Forget fences, and D-owned suppression/lineage rules. | G must not treat a result as Applied if the relevant D-owned admissibility predicate is not satisfied. | Storage owns durable enforcement and commit mechanics for the applicable D/Storage contract. | It can state that candidate submission and late output do not themselves perform a Forget transition or clear a Forget fence. | It cannot prove that a target is forgotten, physically erased, globally completed, or safe to resurrect. D decides Forget semantics; I decides I-owned authorization/completion evidence; Storage decides its durable enforcement. | `OPEN` |
| **6. Canonical Commit and durable visibility** | C may report submission and integration observations. C must not label those observations as a canonical commit. | H provider completion or delivery evidence is not a Brain commit. | **Owns** canonical domain/contract meaning for the committed operation and its accepted state transition. | Owns authorization evidence required for protected commit paths. | Owns Forget/lifecycle predicates that may block or constrain commit. | G owns Applied/publication, which is downstream and distinct from commit. | **Owns** durable commit, transaction, visibility, and recovery semantics within the Storage contract. | It can preserve the distinction between provider outcome, canonical operation acceptance, commit, and visibility. | It cannot prove that canonical state was committed or became visible merely from an H response, C ledger entry, ACK, trace, or successful Tool call. B/Storage must decide and expose the authoritative commit evidence. | `OPEN` |
| **7. G Applied and publication** | C supplies only the C-owned final-request/handoff evidence required by the accepted interface. C must not claim that an operation is Applied. | H supplies H-owned delivery/execution evidence; it does not decide G's Applied predicate. | B supplies canonical domain meaning and typed references consumed by G where required. | I supplies applicable authorization/trust evidence; C cannot substitute for it. | D supplies Forget/lifecycle admissibility evidence where required. | **Owns** Applied semantics, the Full Applied predicate, Applied identity, and the authoritative Applied record. | Storage may provide durable persistence support under its own contract; this does not make Storage the G Applied authority. | It can identify the separate evidence inputs and preserve the boundary between submission and Applied. | It cannot prove Applied from delivery, materialization, submission, execution start, provider completion, or a C-side record. G alone decides whether its Applied predicate is satisfied and whether an Applied record exists. | `OPEN` |
| **8. Tool execution and side effects** | C may orchestrate tool requests and record integration-side outcomes. It must distinguish proposal, authorization, dispatch, execution, and observed side effect. | H/provider may propose a tool call or report provider execution details; a proposal is not a tool execution receipt. | B defines the domain contract for the operation and its result. | **Owns** authorization and permission for protected tool operations. | D owns Forget/lifecycle constraints on operations that can affect lifecycle-managed data. | G owns any subsequent Applied/publication decision. | Storage owns durable commit evidence for storage-backed effects. | It can require each stage to have its own evidence and authority. | It cannot prove a tool was authorized or executed, that an external side effect occurred exactly once, or that the effect committed in Brain state. Tool success is not Brain Commit. | `CONSTRAINT_ONLY` |
| **9. Retry, idempotency, and late results** | C coordinates logical attempts and must preserve immutable Attempt identity, ambiguity, and reconciliation state. C must not convert timeout or missing ACK into proof of non-invocation. | H/provider defines provider-side idempotency, operation lookup, and provider execution evidence where offered. | B decides domain-level operation identity and semantics used by the contract. | I decides whether authorization remains valid for a retry or recovery attempt. | D decides whether a late result remains admissible under current Forget/lifecycle state. | G decides whether a recovered result can satisfy its Applied contract. | Storage decides durable receipt, commit, replay, and recovery behavior within its contract. | It can state that client retries, provider retries, Brain idempotency, and external exactly-once effects are distinct concerns. | It cannot guarantee exactly-once effects, infer provider idempotency from request-shape compatibility, or decide cross-owner retry safety. C/H/I/D/Storage must resolve their respective predicates before a joint retry policy is claimed. | `OPEN` |
| **10. Identifier and time separation** | C preserves correlation and request/attempt references without aliasing them. C records local receipt time separately from source times. | H supplies provider event time and provider-issued identifiers only when actually available and reported. | B decides typed domain references and domain event-time semantics. | I decides identity and authorization reference semantics. | D decides lifecycle event and Forget-related time semantics. | G decides Applied identity and Applied event/record time semantics. | Storage decides durable receipt/commit time and ordering evidence. | It can require opaque identifiers and distinct time provenance, and prohibit filling missing source time with local receipt time. | It cannot prove two IDs are equivalent, authenticate a typed reference, or reconstruct an unreported source timestamp. | `REFERENCE` |
| **11. Trace, telemetry, and audit evidence** | C may emit integration traces and telemetry for observability, with explicit provenance and bounded claims. | H may provide provider/runtime observations and identifiers; those remain H-originated evidence. | B owns domain provenance semantics where used by canonical contracts. | I owns I-governed audit and authorization evidence requirements. | D owns lifecycle/Forget evidence requirements. | G owns Applied evidence and records. | Storage owns durability and retention semantics for stored evidence. | It can distinguish trace/correlation observations from owner-issued evidence and identify which authority must supply each record. | It cannot prove an immutable audit trail, durable retention, issuer authenticity, or canonical state transition merely because a trace exists or a telemetry event was emitted. | `REFERENCE` |
| **12. BMCP Phase 1 read-only boundary** | C integration must not use this matrix as permission to write canonical Memory or bypass the applicable read-only boundary. | H provider execution does not grant BMCP write authority. | B domain contracts are not modified by this research. | I authorization is not implicitly granted by tool discovery or a successful call. | D lifecycle/Forget authority is not delegated to C. | G Applied authority is not delegated to C. | Storage write/commit authority is not granted by this document. | It can explicitly preserve the stated Phase 1 BMCP read-only constraint. | It cannot authorize a write path, establish a new exception, or approve a production mutation workflow. Any change requires the relevant Owner decisions and approvals. | `CONSTRAINT_ONLY` |

## 3. Mandatory semantic separation

The following states are distinct. They must not be collapsed into one success flag or inferred from one another:

`HANDOFF_ACCEPTED ≠ Inference Completed ≠ Output Received ≠ Validated ≠ Brain Commit ≠ G Applied`

The distinctions are:

1. **`HANDOFF_ACCEPTED`** — C has evidence that the exact handoff was accepted at the relevant boundary. It does not prove inference started or completed.
2. **`Inference Completed`** — requires authoritative H/provider execution evidence under the H-owned contract. C cannot decide this state merely from a successful handoff.
3. **`Output Received`** — records that response content or stream events reached the receiving side. Receipt does not prove completeness, validity, or trust.
4. **`Validated`** — means the named validation process completed under its stated contract. Structural parsing alone does not prove domain correctness or trusted content.
5. **`Brain Commit`** — requires the canonical commit/visibility evidence defined by B and Storage. Provider completion and Tool success are insufficient.
6. **`G Applied`** — requires G's authoritative Applied predicate and record. C, H, B, I, D, and Storage cannot independently declare it.

Two additional non-equivalences are mandatory:

- `Verified Read ≠ Content Trusted` — a successful read proves only the relevant read operation, not the trustworthiness or admissibility of the returned content.
- `Tool Success ≠ Brain Commit` — a successful Tool response does not prove that the corresponding canonical Brain operation committed or became visible.

## 4. Unresolved cross-owner decisions

The following items remain open until the named authorities publish or accept the exact contract. This list records decision dependencies; it does not direct an Owner to adopt a particular design.

| Open item | Required decision owner(s) | What must be resolved | What C must not assume |
|---|---|---|---|
| Request/Attempt domain typing | B, with C as consumer | Canonical typed references and their domain semantics. | That C-local identifiers are automatically canonical domain identities. |
| Provider execution evidence | H | Authoritative execution lifecycle evidence, issuer, evidence carrier, terminal-state semantics, and unavailable/unknown behavior. | That handoff acceptance, transport success, or a response fragment means inference completed. |
| Output validity and admissibility | B and H; I/D/G where their predicates apply | Provider evidence provenance, domain validation contract, trust requirements, and downstream acceptance conditions. | That parsing or schema conformance alone makes content trusted or admissible. |
| Authorization evidence | I | Evidence format, issuer/trust, currentness, revocation, and protected-boundary verification. | That C can create an authorization receipt or that a provider credential is equivalent to I authorization. |
| Forget and late-result handling | D; I and Storage for their respective authority boundaries | D-owned Forget semantics and fence; I-owned authorization/completion evidence; Storage-owned durable enforcement. | That a late result, successful read, or C-side status can clear a Forget fence. |
| Canonical Commit | B and Storage | Domain acceptance semantics, durable commit evidence, visibility, and recovery. | That provider execution, C outcome recording, ACK, or Tool success is a commit. |
| G Applied | G, with relevant evidence consumers | Applied predicate, required evidence bindings, authoritative identity, and Applied record. | That submission, delivery, materialization, or execution start means Applied. |
| Retry and recovery | C, H, I, D, and Storage within their respective scopes | Attempt identity, provider idempotency evidence, current authorization, lifecycle admissibility, and durable reconciliation. | That a timeout proves NOT_INVOKED, that a retry is safe, or that exactly-once effects are guaranteed. |
| Evidence retention and audit | I and Storage, with each evidence-producing Owner | Issuer authenticity, retention, immutability, access, and durability requirements. | That a Trace or telemetry record is automatically an immutable audit record. |
| Cross-owner wire mapping | Every Owner whose fields or semantics are being mapped | Exact field meaning, identity binding, provenance, version compatibility, and explicit consumer acceptance. | That similarly named fields are aliases or that one schema family substitutes for another. |

## 5. Evidence and change-control requirements

Before a cross-owner interface is described as accepted or frozen, its evidence record should identify:

- The Owner-authoritative contract and exact version or immutable artifact reference.
- The producing Owner and consuming Owner.
- The exact fields and semantic meaning being exchanged.
- Issuer, identity, provenance, and validation responsibilities.
- Missing-value behavior, including `UNKNOWN`, `UNAVAILABLE`, and `NOT_REPORTED` where applicable.
- The consumer's explicit acceptance of the exact contract version.
- Conformance evidence scoped to the tested version, configuration, and conditions.
- Any unresolved dependency on I authorization, D lifecycle/Forget, G Applied, B domain semantics, or Storage durability.

A local test, source-level comparison, schema validator, candidate decision, or passing bounded CI run can support only the scope it actually tests. None of these independently establishes joint Owner acceptance or production behavior.

Changes to an Owner-owned field, status, lifecycle predicate, authorization rule, Applied condition, or durable commit contract must be decided by that Owner. C may report incompatibility or request clarification; C must not silently redefine the field or supply a substitute semantic.

## 6. Normative constraints

- **TR1C-001 — Authority ownership:** Each semantic decision MUST remain with its designated Owner. C MUST NOT claim authority over H inference truth, I Authorization Evidence, D Forget semantics, G Applied, or B/Storage Canonical Commit.  
  中文：每项语义决策 **MUST** 由指定 Owner 负责。C **不得** 声称拥有 H 推理真实性、I Authorization Evidence、D Forget 语义、G Applied 或 B/Storage Canonical Commit 的权威。

- **TR1C-002 — Handoff boundary:** `HANDOFF_ACCEPTED` MUST NOT be treated as `Inference Completed`. C MUST report handoff evidence without upgrading it to H-owned execution truth.  
  中文：`HANDOFF_ACCEPTED` **不得** 被视为 `Inference Completed`。C **不得** 将 Handoff 证据升级为 H 所有的执行真实性结论。

- **TR1C-003 — Output boundary:** `Output Received` MUST remain distinct from `Validated`; receipt or parsing MUST NOT be treated as proof of trusted or domain-correct content.  
  中文：`Output Received` **MUST** 与 `Validated` 保持区分；接收或解析 **不得** 被视为内容可信或符合领域语义的证明。

- **TR1C-004 — Authorization:** Authorization Evidence MUST be issued and governed by I. C MUST NOT self-create, forge, or substitute authorization evidence.  
  中文：Authorization Evidence **MUST** 由 I 签发并治理。C **不得** 自行创建、伪造或替代授权证据。

- **TR1C-005 — Forget:** Forget semantics and canonical lifecycle transitions MUST remain D-owned. C MUST NOT define, override, or clear D-owned Forget state.  
  中文：Forget 语义和规范生命周期转换 **MUST** 由 D 负责。C **不得** 定义、覆盖或清除 D 所有的 Forget 状态。

- **TR1C-006 — Applied:** G alone determines whether its Applied predicate and authoritative Applied record are satisfied. C MUST NOT claim `G Applied` from submission, delivery, or execution evidence.  
  中文：只有 G 能决定其 Applied Predicate 和权威 Applied Record 是否满足。C **不得** 根据提交、交付或执行证据声称 `G Applied`。

- **TR1C-007 — Canonical Commit:** Canonical Commit semantics and durable commit/visibility evidence MUST be decided by B/Storage within their respective authority. C MUST NOT infer commit from provider outcome or Tool success.  
  中文：Canonical Commit 语义以及持久提交/可见性证据 **MUST** 由 B/Storage 在各自权威范围内决定。C **不得** 从 Provider Outcome 或 Tool Success 推断已经提交。

- **TR1C-008 — Trust:** `Verified Read` MUST NOT be treated as `Content Trusted`. Trust and admissibility MUST follow the applicable owner-governed checks.  
  中文：`Verified Read` **不得** 被视为 `Content Trusted`。信任和可采纳性 **MUST** 遵循适用的 Owner 治理检查。

- **TR1C-009 — Tool effects:** `Tool Success` MUST NOT be treated as `Brain Commit`, exactly-once execution, or proof of an external side effect unless the relevant authority supplies that evidence.  
  中文：除非相关权威提供相应证据，否则 `Tool Success` **不得** 被视为 `Brain Commit`、Exactly-once 执行或外部副作用已经发生的证明。

- **TR1C-010 — Identity and time:** C MUST preserve opaque identifier separation and source-time provenance. C MUST NOT alias identifiers or fabricate missing source timestamps.  
  中文：C **MUST** 保持不透明标识符之间的区分及源时间来源信息。C **不得** 混用标识符或编造缺失的源时间戳。

- **TR1C-011 — Open decisions:** Any unresolved cross-owner mapping MUST remain `OPEN` until the relevant Owner or Owners explicitly decide and the consumer accepts the exact contract. C MUST NOT fill an unresolved cell with an assumed default.  
  中文：任何尚未解决的跨 Owner 映射 **MUST** 保持 `OPEN`，直到相关 Owner 明确决策且消费者接受确切契约。C **不得** 用假定默认值填补未解决的单元格。

- **TR1C-012 — No authority transfer:** This matrix MUST NOT freeze another Owner's decision, grant production authority, or expand Phase 1 BMCP beyond read-only behavior.  
  中文：本矩阵 **不得** 冻结其他 Owner 的决策、授予生产权限，或将 Phase 1 BMCP 扩展为只读之外的行为。

## 7. Conclusion

This matrix establishes a boundary discipline, not a unified cross-owner implementation contract. C is responsible for accurately reporting integration-side requests, attempts, handoffs, and observations. H remains authoritative for provider/inference execution truth; B for domain contracts; I for authorization evidence; D for Forget/lifecycle semantics; G for Applied; and B/Storage for canonical commit and durable visibility within their respective scopes.

The unresolved rows remain open until their designated Owners decide the exact semantics and consumers accept the corresponding version. No inference from a successful handoff, output receipt, validation step, Tool response, trace, or local test may substitute for evidence owned by another authority.

---

## 完整中文版本

# Agent Integration 跨 Owner 契约矩阵

**文档：** `TECH-REALITY-001-C`  
**状态：** 跨 Owner 接口约束与对账参考；不是 Owner 批准，也不是架构冻结。  
**范围：** Agent Integration（C）及其与 H、B、I、D、G 和 Storage 的接口。  
**目的：** 明确权威边界、证据范围和未解决的跨 Owner 决策，防止将 C 集成行为误认为其他权威负责的证明。

## 1. 阅读规则与权威模型

本矩阵描述从 C 集成边界可见的接口约束。它不向 C 转移权威，不批准其他 Owner 的提案，也不宣称跨 Owner 契约已经冻结。

以下 Owner 列标明相关语义决策的权威归属：

| Owner | 权威边界 |
|---|---|
| **C — Agent Integration** | Agent 编排、逻辑 Request/Attempt 协调、Handoff 报告和集成侧证据采集。C 不拥有 Provider 执行真实性或下游规范状态。 |
| **H — Provider / Inference** | 面向 Provider 的执行与推理证据、Provider/Runtime Delivery 语义，以及 H 所有的 Wire/Adapter 契约。 |
| **B — Domain / Contract** | 规范领域概念、类型化领域引用和领域层契约语义。 |
| **I — Identity / Authorization / Audit** | Principal 与 Delegation Trust、Authorization 决策和证据、Policy、Revocation，以及 I 治理的 Audit/Identity 语义。 |
| **D — Forget / Lifecycle** | 规范 Forget 语义、Lifecycle Transition、Forget Fence，以及 D 所有的 Suppression/Lineage 规则。 |
| **G — Applied / Publication** | Context Publication 与 Applied 语义，包括权威 Applied Predicate 和 Record。 |
| **Storage** | 持久化、Commit/Visibility、Transaction/Recovery 语义，以及 Storage 所有的证据持久性。 |

### 1.1 状态词汇

每个矩阵行只有一个文档状态：

- `CONSTRAINT_ONLY` — 本文规定 C 必须遵守的边界，但不代表跨 Owner 实现或契约已经被接受。
- `REFERENCE` — 本文记录现有参考规则或已观察到的区分，不构成批准、生产保证或联合冻结。
- `OPEN` — 接口或跨 Owner 决策仍未解决。该行指出必须作出决定的 Owner。

`OPEN` 单元格是有意保留的未决项。不得通过编造默认值、别名、推断权威或方便实现的假设来填补。

### 1.2 证据范围

本矩阵能够确立本文声明的边界和非等价关系。它不能独立证明其他 Owner 的实现已经部署、某个候选 Schema 已被接受、Provider 实际完成了推理，或持久状态转换已经发生。

如果无法取得 Owner 的确切契约、证据载体或消费者接受记录，正确状态仍然是 `OPEN` 或 `NOT VERIFIED`。引用候选文档或测试不等于接受决策。

## 2. 跨 Owner 契约矩阵

以下单元格中：

- **Owns** 表示相关权威归属。
- **C constraint** 表示 C 必须执行或不得声称的事项。
- **OPEN** 表示仍需作出的 Owner 决策。
- **N/A** 表示该行没有将相应语义权威分配给该 Owner；不表示该 Owner 在其他领域没有职责。

| 接口领域 | C — Agent Integration | H — Provider / Inference | B — Domain / Contract | I — Identity / Authorization / Audit | D — Forget / Lifecycle | G — Applied / Publication | Storage | 本文件能证明什么 | 本文件不能证明什么 | 文档状态 |
|---|---|---|---|---|---|---|---|---|---|---|
| **1. Request、Attempt 与领域身份** | C 协调逻辑 Request 和 Attempt；必须保留不同的不透明引用，不得自行编造规范领域类型。 | H 在可用时提供 Provider/Runtime Identifier；不能因此推定 B 的领域身份。 | **Owns** 规范领域概念和类型化领域引用。必须决定规范类型及其领域语义。 | 拥有 Principal Identity 和 Trust，不拥有 C Request Identity。 | 拥有 Lifecycle Identity 和 Forget 专用引用。 | 拥有 Applied Identity 及其绑定规则。 | 拥有 Storage/Transaction Participant Identity 和 Durable Record Identity。 | 可以要求身份分离，并指出哪些引用需要 Owner 批准的类型。 | 不能证明 C 生成的字符串是 B 批准的类型化引用、两个不同名称的 ID 是别名，或 Trace/Correlation ID 能认证 Principal。 | `CONSTRAINT_ONLY` |
| **2. Handoff 与 Provider 执行** | C 拥有是否由其确切 Final Request 跨越 Handoff Boundary 的分类，以及 C 所有的 Handoff Outcome Evidence。 | **Owns** Provider/Runtime 执行真实性，以及执行开始、完成、失败或未知状态的权威证据。 | 定义推理结果的领域解释，不拥有 Provider 执行真实性。 | 治理受保护操作的调用授权；不制造 Provider 执行证据。 | 可以约束迟到工作在当前 Lifecycle/Forget 状态下是否仍可接受。 | 可以消费符合条件的证据作出 Applied 决策；不决定 Provider Completion。 | 按自身契约持久化证据；持久化不会创造 Provider 执行真实性。 | 可以保留 C Handoff Outcome 与 H 所有的执行证据之间的区别。 | 不能证明被接受的 Handoff 已开始或完成推理，也不能证明 Provider 终态已被持久记录。权威执行证据契约必须由 H 决定。 | `OPEN` |
| **3. Output 接收与验证** | C 可以记录 Response Bytes/Event 已接收，也可以调用明确规定的 Validator。接收必须与验证分开。 | **Owns** Provider 来源的 Response 和 Execution Evidence，包括可用时的 Provider Native Terminal/Error Metadata。 | **Owns** Domain Contract 含义和领域层有效性标准。 | 拥有受保护使用 Output 所需的 Trust 和 Authorization 要求。 | 拥有 Output 影响 Lifecycle State 之前的 Lifecycle/Forget 可采纳性检查。 | 拥有 Output 用于 Applied Context 时的接受标准。 | 拥有已存储 Output/Evidence 的持久化与检索保证。 | 可以说明 Output Receipt、Parsing 和指定 Validation Step 是不同事件。 | 不能仅因接收或解析了 Bytes，就证明内容真实、领域正确、已授权、符合 Lifecycle 条件、已 Applied 或已规范持久化。B/H 和相关下游 Owner 必须分别决定其标准。 | `OPEN` |
| **4. Authorization 与 Identity Evidence** | C 通过批准的接口消费 Authorization Decision/Evidence；不得自行签发或伪造 Authorization Evidence。 | H 可以在 H 契约内执行或报告 Provider Credential 和 Transport Authentication；这些不能替代 I Authorization。 | B 定义 Domain Principal/Reference 类型，但须服从 I 的 Identity Authority。 | **Owns** Authorization Evidence、Principal/Delegation Trust、Policy、PermissionEpoch、Revocation 和 Authorization 语义。 | D 可以要求 Forget 相关转换具备当前 Authorization Evidence；D 不签发 I Evidence。 | G 可以要求 Applied/Publication 满足 Authorization Predicate；G 不签发 I Evidence。 | Storage 按自身契约持久化 Evidence；持久化不能认证其签发者。 | 可以要求 C 在相关受保护边界携带并重新验证 I 治理的 Evidence。 | 不能证明 Principal 可信、Permission 当前有效、Revocation 未获胜，或 Authorization Receipt 有效。I 必须定义并批准 Evidence 与 Verification Contract。 | `OPEN` |
| **5. Forget 与 Lifecycle 可采纳性** | C 必须将 Forget/Lifecycle State 视为外部权威 Predicate，并在 D 指定的边界重新检查。C 不得定义 Forget 语义。 | H 执行或 Provider 迟到结果不能覆盖当前 Forget Fence。 | B 拥有 Lifecycle Record 使用的领域类型和含义。 | I 拥有 Authorization，以及 I 治理的 Global/Physical Completion Evidence；不能由 D 或 C 替代。 | **Owns** Forget 语义、规范 Lifecycle Transition、Forget Fence，以及 D 所有的 Suppression/Lineage 规则。 | 如果相关 D-owned Admissibility Predicate 未满足，G 不得将结果视为 Applied。 | Storage 按适用的 D/Storage Contract 拥有持久执行与 Commit 机制。 | 可以说明候选提交和迟到结果本身不会执行 Forget Transition，也不会清除 Forget Fence。 | 不能证明目标已 Forgotten、已物理擦除、已全局完成或可安全恢复。D 决定 Forget 语义；I 决定 I 所有的 Authorization/Completion Evidence；Storage 决定其持久执行方式。 | `OPEN` |
| **6. Canonical Commit 与持久可见性** | C 可以报告 Submission 和集成观察结果。C 不得将这些观察标记为 Canonical Commit。 | H Provider Completion 或 Delivery Evidence 不等于 Brain Commit。 | **Owns** 已提交 Operation 的规范领域/契约含义和被接受的状态转换。 | 拥有受保护 Commit Path 所需的 Authorization Evidence。 | 拥有可能阻止或限制 Commit 的 Forget/Lifecycle Predicate。 | G 拥有 Applied/Publication，且其状态与 Commit 分离。 | **Owns** Storage Contract 范围内的 Durable Commit、Transaction、Visibility 和 Recovery 语义。 | 可以保留 Provider Outcome、Canonical Operation Acceptance、Commit 和 Visibility 之间的区别。 | 不能仅凭 H Response、C Ledger Entry、ACK、Trace 或 Tool Call Success 证明 Canonical State 已提交或可见。B/Storage 必须决定并提供权威 Commit Evidence。 | `OPEN` |
| **7. G Applied 与 Publication** | C 只提供已接受接口要求的 C-owned Final Request/Handoff Evidence。C 不得声称 Operation 已 Applied。 | H 提供 H-owned Delivery/Execution Evidence；不决定 G 的 Applied Predicate。 | B 提供 G 所需的规范领域含义和类型化引用。 | I 提供适用的 Authorization/Trust Evidence；C 不能替代它。 | D 在需要时提供 Forget/Lifecycle Admissibility Evidence。 | **Owns** Applied 语义、Full Applied Predicate、Applied Identity 和权威 Applied Record。 | Storage 可以按自身契约提供持久化支持；这不会使 Storage 成为 G Applied Authority。 | 可以识别独立的 Evidence 输入，并保留 Submission 与 Applied 的边界。 | 不能从 Delivery、Materialization、Submission、Execution Start 或 Provider Completion 证明 Applied。只有 G 能决定 Applied Predicate 是否满足，以及 Applied Record 是否存在。 | `OPEN` |
| **8. Tool 执行与副作用** | C 可以编排 Tool Request 并记录集成侧 Outcome。必须区分 Proposal、Authorization、Dispatch、Execution 和已观察到的 Side Effect。 | H/Provider 可以提出 Tool Call 或报告 Provider Execution Detail；Proposal 不是 Tool Execution Receipt。 | B 定义 Operation 及其 Result 的 Domain Contract。 | **Owns** 受保护 Tool Operation 的 Authorization 和 Permission。 | D 拥有会影响 Lifecycle-managed Data 的 Operation 所受的 Forget/Lifecycle 约束。 | G 拥有后续 Applied/Publication 决策。 | Storage 拥有 Storage-backed Effect 的 Durable Commit Evidence。 | 可以要求每个阶段分别具有对应 Evidence 和 Authority。 | 不能证明 Tool 已获授权或执行、外部副作用恰好发生一次，或该副作用已提交到 Brain State。Tool Success 不等于 Brain Commit。 | `CONSTRAINT_ONLY` |
| **9. Retry、Idempotency 与迟到结果** | C 协调逻辑 Attempt，必须保留不可变 Attempt Identity、歧义状态和 Reconciliation 状态。不得把 Timeout 或缺失 ACK 转换成未调用证明。 | H/Provider 在提供相关能力时定义 Provider-side Idempotency、Operation Lookup 和 Provider Execution Evidence。 | B 决定 Contract 使用的 Domain-level Operation Identity 和语义。 | I 决定 Retry/Recovery Attempt 的 Authorization 是否仍然有效。 | D 决定迟到结果在当前 Forget/Lifecycle 状态下是否仍可采纳。 | G 决定恢复结果是否满足 Applied Contract。 | Storage 决定其契约范围内的 Durable Receipt、Commit、Replay 和 Recovery 行为。 | 可以说明 Client Retry、Provider Retry、Brain Idempotency 和外部 Exactly-once Effect 是不同问题。 | 不能保证 Exactly-once Effect，不能从 Request-shape Compatibility 推断 Provider Idempotency，也不能决定跨 Owner Retry Safety。C/H/I/D/Storage 必须先解决各自 Predicate，才能声称存在联合 Retry Policy。 | `OPEN` |
| **10. Identifier 与 Time 分离** | C 保留 Correlation、Request/Attempt Reference 的区分。C 将 Local Receipt Time 与 Source Time 分开记录。 | H 仅在实际可用且已报告时提供 Provider Event Time 和 Provider-issued Identifier。 | B 决定 Typed Domain Reference 和 Domain Event-time 语义。 | I 决定 Identity 和 Authorization Reference 语义。 | D 决定 Lifecycle Event 与 Forget 相关时间语义。 | G 决定 Applied Identity 和 Applied Event/Record Time 语义。 | Storage 决定 Durable Receipt/Commit Time 和 Ordering Evidence。 | 可以要求不透明 Identifier 与不同时间来源保持区分，并禁止用 Local Receipt Time 填补缺失的 Source Time。 | 不能证明两个 ID 等价、认证一个类型化引用，或重建未报告的 Source Timestamp。 | `REFERENCE` |
| **11. Trace、Telemetry 与 Audit Evidence** | C 可以生成集成 Trace/Telemetry，用于可观察性，并明确其来源和声明范围。 | H 可以提供 Provider/Runtime Observation 和 Identifier；这些仍然是 H 来源的 Evidence。 | B 在 Canonical Contract 使用时拥有 Domain Provenance 语义。 | I 拥有 I 治理的 Audit 和 Authorization Evidence 要求。 | D 拥有 Lifecycle/Forget Evidence 要求。 | G 拥有 Applied Evidence 和 Record。 | Storage 拥有已存储 Evidence 的 Durability/Retention 语义。 | 可以区分 Trace/Correlation Observation 与 Owner-issued Evidence，并指出每类 Record 应由哪个 Authority 提供。 | 不能仅凭 Trace 存在或 Telemetry Event 已发出，就证明存在不可变 Audit Trail、持久 Retention、Issuer Authenticity 或 Canonical State Transition。 | `REFERENCE` |
| **12. BMCP Phase 1 只读边界** | C 集成不得将本矩阵当作写入 Canonical Memory 或绕过适用只读边界的授权。 | H Provider Execution 不授予 BMCP 写权限。 | B Domain Contract 不因本研究而被修改。 | I Authorization 不会因 Tool Discovery 或成功调用而自动授予。 | D Lifecycle/Forget Authority 不会委托给 C。 | G Applied Authority 不会委托给 C。 | Storage Write/Commit Authority 不由本文授予。 | 可以明确保留已声明的 Phase 1 BMCP Read-only 约束。 | 不能授权 Write Path、建立新的例外或批准生产 Mutation Workflow。任何变更都需要相关 Owner 的决策和批准。 | `CONSTRAINT_ONLY` |

## 3. 强制语义分离

以下状态彼此不同。不得将它们合并成一个 Success Flag，也不得从其中一个状态推断另一个状态：

`HANDOFF_ACCEPTED ≠ Inference Completed ≠ Output Received ≠ Validated ≠ Brain Commit ≠ G Applied`

具体区分如下：

1. **`HANDOFF_ACCEPTED`** — C 有证据表明确切 Handoff 在相关边界被接受。它不能证明 Inference 已开始或完成。
2. **`Inference Completed`** — 必须根据 H-owned Contract 取得权威 H/Provider Execution Evidence。C 不能仅凭 Handoff Success 决定此状态。
3. **`Output Received`** — 记录 Response Content 或 Stream Event 已到达接收端。Receipt 不证明内容完整、有效或可信。
4. **`Validated`** — 表示指定 Validation Process 已按其明确契约完成。仅完成结构解析不能证明领域正确性或内容可信。
5. **`Brain Commit`** — 必须具备 B 和 Storage 定义的 Canonical Commit/Visibility Evidence。Provider Completion 和 Tool Success 都不充分。
6. **`G Applied`** — 必须满足 G 的权威 Applied Predicate 并具备相应 Record。C、H、B、I、D 和 Storage 均不能单独声明该状态。

另外两项非等价关系同样具有强制性：

- `Verified Read ≠ Content Trusted` — Read Success 只能证明相关读取操作成功，不能证明返回内容可信或可采纳。
- `Tool Success ≠ Brain Commit` — Tool 返回成功不能证明对应 Canonical Brain Operation 已提交或可见。

## 4. 未解决的跨 Owner 决策

在指定权威发布或接受确切契约之前，以下项目必须保持开放。本列表记录决策依赖，不要求任何 Owner 采用特定设计。

| 未决项 | 所需决策 Owner | 必须解决的内容 | C 不得假设的内容 |
|---|---|---|---|
| Request/Attempt 领域类型 | B，C 作为消费者 | 规范类型化引用及其领域语义。 | C-local Identifier 自动成为规范领域身份。 |
| Provider Execution Evidence | H | 权威执行生命周期 Evidence、Issuer、Evidence Carrier、Terminal-state 语义，以及不可用/未知状态处理。 | Handoff Acceptance、Transport Success 或 Response Fragment 表示 Inference Completed。 |
| Output Validity 与 Admissibility | B 和 H；适用时包括 I/D/G | Provider Evidence Provenance、Domain Validation Contract、Trust Requirement 和下游 Acceptance Condition。 | Parsing 或 Schema Conformance 本身使内容可信或可采纳。 |
| Authorization Evidence | I | Evidence Format、Issuer/Trust、Currentness、Revocation 和 Protected-boundary Verification。 | C 可以创建 Authorization Receipt，或 Provider Credential 等价于 I Authorization。 |
| Forget 与迟到结果处理 | D；I 和 Storage 负责各自权威边界 | D-owned Forget Semantics/Fence、I-owned Authorization/Completion Evidence，以及 Storage-owned Durable Enforcement。 | 迟到结果、成功读取或 C-side Status 可以清除 Forget Fence。 |
| Canonical Commit | B 和 Storage | Domain Acceptance Semantics、Durable Commit Evidence、Visibility 和 Recovery。 | Provider Execution、C Outcome Recording、ACK 或 Tool Success 就是 Commit。 |
| G Applied | G，以及相关 Evidence Consumer | Applied Predicate、所需 Evidence Binding、Authoritative Identity 和 Applied Record。 | Submission、Delivery、Materialization 或 Execution Start 就是 Applied。 |
| Retry 与 Recovery | C、H、I、D、Storage，各自在其权责范围内 | Attempt Identity、Provider Idempotency Evidence、Current Authorization、Lifecycle Admissibility 和 Durable Reconciliation。 | Timeout 证明 NOT_INVOKED、Retry 必然安全，或 Exactly-once Effect 已得到保证。 |
| Evidence Retention 与 Audit | I 和 Storage，以及各 Evidence Producer Owner | Issuer Authenticity、Retention、Immutability、Access 和 Durability 要求。 | Trace 或 Telemetry Record 自动成为不可变 Audit Record。 |
| 跨 Owner Wire Mapping | 所有字段或语义参与映射的 Owner | 确切字段含义、Identity Binding、Provenance、Version Compatibility 和明确的 Consumer Acceptance。 | 名称相似的字段就是别名，或一个 Schema Family 可以替代另一个。 |

## 5. 证据与变更控制要求

在跨 Owner 接口被描述为已接受或已冻结之前，其 Evidence Record 应标明：

- Owner-authoritative Contract 及确切版本或不可变 Artifact Reference。
- Producing Owner 和 Consuming Owner。
- 交换字段及其确切语义。
- Issuer、Identity、Provenance 和 Validation 职责。
- 缺失值处理，包括适用时的 `UNKNOWN`、`UNAVAILABLE` 和 `NOT_REPORTED`。
- Consumer 对确切 Contract Version 的明确接受。
- 适用于被测试版本、配置和条件的 Conformance Evidence。
- 对 I Authorization、D Lifecycle/Forget、G Applied、B Domain Semantics 或 Storage Durability 的未解决依赖。

本地测试、源码级比较、Schema Validator、Candidate Decision 或通过的有限 CI Run，只能支持其实际测试的范围。它们均不能独立确立联合 Owner Acceptance 或生产行为。

对 Owner-owned Field、Status、Lifecycle Predicate、Authorization Rule、Applied Condition 或 Durable Commit Contract 的变更，必须由相应 Owner 决定。C 可以报告不兼容或请求澄清；C 不得静默重新定义字段或提供替代语义。

## 6. 规范性约束

- **TR1C-001 — 权威归属：** 每项语义决策 **MUST** 由指定 Owner 负责。C **不得** 声称拥有 H 推理真实性、I Authorization Evidence、D Forget 语义、G Applied 或 B/Storage Canonical Commit 的权威。  
  中文：每项语义决策 **MUST** 由指定 Owner 负责。C **不得** 声称拥有 H 推理真实性、I Authorization Evidence、D Forget 语义、G Applied 或 B/Storage Canonical Commit 的权威。

- **TR1C-002 — Handoff 边界：** `HANDOFF_ACCEPTED` **不得** 被视为 `Inference Completed`。C **MUST** 报告 Handoff Evidence，但不得将其升级为 H 所有的 Execution Truth。  
  中文：`HANDOFF_ACCEPTED` **不得** 被视为 `Inference Completed`。C **MUST** 报告 Handoff Evidence，但不得将其升级为 H 所有的 Execution Truth。

- **TR1C-003 — Output 边界：** `Output Received` **MUST** 与 `Validated` 保持区分；接收或解析 **不得** 被视为内容可信或符合领域语义的证明。  
  中文：`Output Received` **MUST** 与 `Validated` 保持区分；接收或解析 **不得** 被视为内容可信或符合领域语义的证明。

- **TR1C-004 — Authorization：** Authorization Evidence **MUST** 由 I 签发并治理。C **不得** 自行创建、伪造或替代 Authorization Evidence。  
  中文：Authorization Evidence **MUST** 由 I 签发并治理。C **不得** 自行创建、伪造或替代 Authorization Evidence。

- **TR1C-005 — Forget：** Forget 语义和规范 Lifecycle Transition **MUST** 由 D 负责。C **不得** 定义、覆盖或清除 D 所有的 Forget State。  
  中文：Forget 语义和规范 Lifecycle Transition **MUST** 由 D 负责。C **不得** 定义、覆盖或清除 D 所有的 Forget State。

- **TR1C-006 — Applied：** 只有 G 能决定其 Applied Predicate 和权威 Applied Record 是否满足。C **不得** 根据 Submission、Delivery 或 Execution Evidence 声称 `G Applied`。  
  中文：只有 G 能决定其 Applied Predicate 和权威 Applied Record 是否满足。C **不得** 根据 Submission、Delivery 或 Execution Evidence 声称 `G Applied`。

- **TR1C-007 — Canonical Commit：** Canonical Commit 语义以及 Durable Commit/Visibility Evidence **MUST** 由 B/Storage 在各自权威范围内决定。C **不得** 从 Provider Outcome 或 Tool Success 推断已经提交。  
  中文：Canonical Commit 语义以及 Durable Commit/Visibility Evidence **MUST** 由 B/Storage 在各自权威范围内决定。C **不得** 从 Provider Outcome 或 Tool Success 推断已经提交。

- **TR1C-008 — Trust：** `Verified Read` **不得** 被视为 `Content Trusted`。Trust 和 Admissibility **MUST** 遵循适用的 Owner 治理检查。  
  中文：`Verified Read` **不得** 被视为 `Content Trusted`。Trust 和 Admissibility **MUST** 遵循适用的 Owner 治理检查。

- **TR1C-009 — Tool Effects：** 除非相关 Authority 提供相应 Evidence，否则 `Tool Success` **不得** 被视为 `Brain Commit`、Exactly-once Execution 或外部副作用已经发生的证明。  
  中文：除非相关 Authority 提供相应 Evidence，否则 `Tool Success` **不得** 被视为 `Brain Commit`、Exactly-once Execution 或外部副作用已经发生的证明。

- **TR1C-010 — Identity 与 Time：** C **MUST** 保持不透明 Identifier 之间的区分及 Source-time Provenance。C **不得** 混用 Identifier 或编造缺失的 Source Timestamp。  
  中文：C **MUST** 保持不透明 Identifier 之间的区分及 Source-time Provenance。C **不得** 混用 Identifier 或编造缺失的 Source Timestamp。

- **TR1C-011 — 未决决策：** 任何尚未解决的跨 Owner Mapping **MUST** 保持 `OPEN`，直到相关 Owner 明确决策且 Consumer 接受确切 Contract。C **不得** 用假定默认值填补未解决的单元格。  
  中文：任何尚未解决的跨 Owner Mapping **MUST** 保持 `OPEN`，直到相关 Owner 明确决策且 Consumer 接受确切 Contract。C **不得** 用假定默认值填补未解决的单元格。

- **TR1C-012 — 不转移权威：** 本矩阵 **不得** 冻结其他 Owner 的决策、授予生产权限，或将 Phase 1 BMCP 扩展为只读之外的行为。  
  中文：本矩阵 **不得** 冻结其他 Owner 的决策、授予生产权限，或将 Phase 1 BMCP 扩展为只读之外的行为。

## 7. 结论

本矩阵建立的是边界纪律，而不是统一的跨 Owner 实现契约。C 负责准确报告集成侧 Request、Attempt、Handoff 和 Observation。H 仍是 Provider/Inference Execution Truth 的权威；B 负责 Domain Contract；I 负责 Authorization Evidence；D 负责 Forget/Lifecycle Semantics；G 负责 Applied；B/Storage 则在各自范围内负责 Canonical Commit 和 Durable Visibility。

未决行必须保持开放，直到指定 Owner 决定确切语义且消费者接受相应版本。不得从 Handoff Success、Output Receipt、Validation Step、Tool Response、Trace 或 Local Test 推断另一个 Authority 所有的 Evidence。
