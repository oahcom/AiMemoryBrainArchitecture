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
