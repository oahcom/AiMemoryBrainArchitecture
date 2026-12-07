# Inference Boundary and Trust Model / 推理边界与信任模型

## 1. Purpose and status

This document defines the inference integration boundary and the trust distinctions that must remain explicit when model output, Provider evidence, tool observations, and candidate Memory move through the system.

**Status:** C-owned integration semantics proposed; not cross-owner wire-frozen.

This document does not freeze the wire protocol, authorization policy, Claim semantics, canonical Memory lifecycle, or derived-memory implementation owned by other Owners. Where another Owner controls a decision, this document records the dependency and the constraint C must respect.

## 2. Authority and ownership boundaries

### 2.1 C-owned integration boundary

C owns the recording and correlation of inference requests, Provider handoff evidence, received output, parsing/validation evidence available at the integration boundary, and provenance links needed to submit a candidate to Brain.

C does not own the meaning of a domain Claim, the authority to grant permissions, the canonical decision to accept or commit Memory, or the rules that determine whether derived Memory is produced or applied.

### 2.2 Referenced Owner decisions

- **B — epistemic and Claim semantics:** B determines the meaning and interpretation of epistemic status, Claims, conflicts, and domain evidence. This document does not redefine those semantics.
- **D — canonical lifecycle:** D determines canonical Memory acceptance, rejection, commit, and lifecycle transitions. Candidate submission is not a D decision.
- **E — derived-memory production:** E determines derived-memory pipeline behavior and its acceptance rules. C preserves provenance and does not declare derived output canonical.
- **I — authorization and trust authority:** I determines principal/action/resource/scope authorization, issuer/key trust, grants, delegation, and revocation authority. C records the relevant decision evidence and does not grant authority.
- **H — BMCP and Adapter protocol:** H owns BMCP wire and Adapter protocol decisions. The phase constraints below are integration constraints, not a replacement H protocol specification.
- **G — Applied state:** G determines its own application semantics. An inference response or candidate submission does not establish G Applied.
- **Storage — persistence mechanics:** Storage owns its storage implementation and guarantees. This document does not define a new storage contract.

These are references to the controlling Owners. The statements here constrain C's integration behavior only; they do not freeze or supersede another Owner's contract.

## 3. Inference stages are distinct

The following stages are separate observations or decisions:

1. Input captured or received.
2. `InferenceRequest` frozen with immutable identity and request digest.
3. Provider handoff attempted and its outcome recorded.
4. Provider execution start or completion observed, where the Provider interface exposes that evidence.
5. Output received; a stream may be partial.
6. Output parsed against its declared format or schema.
7. Output validated against applicable domain and safety constraints.
8. `ToolCallProposal` emitted by the model, if any.
9. Tool authorization evaluated by I and execution performed under the Tool's execution identity.
10. Tool result observed and its evidence/provenance attached.
11. Candidate Memory submitted to Brain.
12. D accepts, rejects, or commits under the canonical lifecycle; E handles derived assets under E's rules.
13. G Applied evaluated as a separate context-inclusion predicate.

**[TR1C-MUST-01]** C MUST preserve the identity and evidence of each applicable stage rather than collapsing multiple stages into one success state.

**[TR1C-MUST-02]** C MUST preserve the distinctions `HANDOFF_ACCEPTED ≠ Inference Completed ≠ Output Received ≠ Validated ≠ Brain Commit ≠ G Applied`.

**[TR1C-MUSTNOT-01]** C MUST NOT treat Provider handoff acceptance as proof that inference completed, output was received, output was validated, Brain committed a candidate, or G applied the result.

**[TR1C-MUSTNOT-02]** C MUST NOT collapse request acceptance, Provider execution, output receipt, parsing, validation, tool execution, candidate submission, canonical commit, and context application into one interchangeable status.

## 4. Trust dimensions and trust layers

Trust is not a single scalar and is not interchangeable with truth, confidence, epistemic status, evidence strength, or authorization. The integration record distinguishes at least:

- **Origin/authentication:** who or what emitted the data, and how that source was authenticated.
- **Integrity:** whether the relevant bytes or declared semantic projection match the applicable digest or signature.
- **Provenance:** the source and derivation lineage.
- **Validation:** which independent rules or checkers ran, under which version and scope, and with what result.
- **Epistemic status:** B's applicable status, such as Observed, Reported, Inferred, Verified, Disputed, or Retracted.
- **Authorization:** I's decision for an actor, action, resource, scope, and applicable policy state.

The following trust layers are distinct:

1. **Source trust:** whether the asserted emitter or source is authenticated and whether the evidence is intact.
2. **Content trust:** whether the content has passed the applicable validation for its intended use.
3. **Authorization trust:** whether a trusted authority has established that the actor may perform the relevant action on the relevant resource and scope.
4. **Factual trust:** whether the proposition is supported as a fact under B's epistemic and evidence rules.

**[TR1C-MUST-03]** C MUST represent source trust, content trust, authorization trust, and factual trust as distinct dimensions; evidence for one layer MUST NOT be silently promoted into evidence for another layer.

**[TR1C-MUST-04]** Each trust assertion recorded by C MUST identify the layer it supports and the evidence or Owner decision on which it relies.

## 5. Model output and Provider evidence

Model output is candidate data. It may contain assertions, summaries, proposed actions, tool-call proposals, or structured extraction. Its presence in a response does not establish that the content is true, authorized, independently validated, or suitable for canonical Memory.

Provider signatures or attestations can support source trust and integrity only within the applicable registered trust profile. They can establish that a statement or payload originated from a particular Provider boundary and that the covered content has not changed under the relevant verification procedure. They do not establish the real-world truth of the statement.

A Provider's handoff acknowledgement, execution status, or completion indication is evidence about the Provider interaction. Its exact meaning depends on the Provider interface and its registered evidence profile.

**[TR1C-MUST-05]** C MUST treat Model Output as candidate data rather than verified fact and MUST preserve its model/Provider provenance when the applicable retention rules permit.

**[TR1C-MUST-06]** C MUST interpret a Provider signature only as evidence of source and integrity within its registered trust profile, not as evidence that the signed proposition is true in the real world.

**[TR1C-MUSTNOT-03]** C MUST NOT treat a model's self-critique, self-rating, confidence statement, or repetition of its own output as independent validation.

**[TR1C-MUSTNOT-04]** C MUST NOT infer factual truth, authorization, or domain validity solely from Provider identity, Provider acceptance, Provider completion, or a Provider signature.

## 6. Authorization evidence

Authorization is an I-owned decision. C may carry or correlate authorization evidence issued by the controlling authority, but C does not create the authority represented by that evidence.

Authorization evidence must be bound to the applicable actor/principal, action, resource, scope, policy or authorization state, and the operation for which it is presented. The exact evidence format and policy semantics remain controlled by I.

**[TR1C-MUST-07]** C MUST obtain authorization evidence from the trusted authorization boundary or another I-approved source and preserve its provenance and applicable scope.

**[TR1C-MUSTNOT-05]** An Agent, model output, client-supplied field, or untrusted Tool result MUST NOT create, mint, assert, or replace Authorization Evidence.

**[TR1C-MUSTNOT-06]** C MUST NOT interpret a model-proposed action, a Tool capability declaration, or a client-provided identity field as an authorization decision.

## 7. Taint and trust propagation

Taint describes the trust limitations and provenance of data. It is not removed merely because data has been retrieved, transformed, summarized, compressed, projected, or passed through another Agent.

The relevant propagation boundaries include:

- Search results and search-derived snippets.
- Read operations and retrieved source content.
- Compression, summarization, chunking, and context reduction.
- Projection, extraction, normalization, and serialization.
- Agent-to-Agent handoff, delegation, and context inclusion.
- Tool outputs and any candidate derived from those outputs.

**[TR1C-MUST-08]** C MUST preserve applicable taint labels and provenance across Search, Read, Compression, Projection, and Agent boundaries, including transformations that change representation or reduce detail.

**[TR1C-MUST-09]** When a transformation combines data with different trust or taint states, C MUST retain enough lineage to identify the contributing sources and MUST NOT silently assign the combined result a stronger trust state than its supporting evidence.

**[TR1C-MUSTNOT-07]** C MUST NOT clear taint solely because content was successfully retrieved, parsed, compressed, summarized, projected, or forwarded by an Agent.

**[TR1C-MUSTNOT-08]** C MUST NOT treat `Verified Read` as `Content Trusted`; successful retrieval proves neither content truth nor suitability for a new use.

## 8. Validation and trust elevation

Trust elevation is not an automatic monotonic ladder. A validation result is scoped to the method, verifier, source material, time, and intended use that it actually covers.

A verifier may create a new validation event. The event is additive evidence and does not rewrite the original source or erase earlier provenance. Independent corroboration requires independent source lineage; multiple copies or paraphrases of the same model response do not become independent sources.

**[TR1C-MUST-10]** A validation event recorded by C MUST identify, where available, the validation method/version, verifier identity, source references, time, scope, and result.

**[TR1C-MUST-11]** C MUST preserve the original provenance and prior validation history when a new validation event is added.

**[TR1C-MUST-12]** C MUST treat corroboration as independent only when the supporting evidence has independent source lineage under the applicable B evidence rules.

**[TR1C-MUSTNOT-09]** C MUST NOT treat repeated copies, rephrasings, or derivative summaries of one model response as independent corroboration.

## 9. Revocation, correction, and current validity

Revocation, source correction, issuer/key compromise, or withdrawal of trust is a change in the current trust state. It does not erase the historical fact that earlier evidence was received or relied upon.

The authority and policy for revocation are owned by I or the relevant source Owner. C's responsibility is to preserve the event and make the changed state visible to downstream consumers.

**[TR1C-MUST-13]** A revocation, correction, or trust-withdrawal event MUST produce a traceable new status or reconciliation event that identifies the affected evidence and its relationship to the prior state.

**[TR1C-MUST-14]** C MUST expose the current validity state and relevant revocation or reconciliation evidence to downstream consumers that rely on the affected evidence.

**[TR1C-MUSTNOT-10]** C MUST NOT implement revocation by silently deleting or rewriting the historical evidence record.

**[TR1C-MUSTNOT-11]** C MUST NOT continue to present affected evidence as currently valid merely because it was valid or accepted at an earlier time.

## 10. Candidate Memory boundary

Potential candidate inputs may include:

- Explicit user statements with source identity and scope.
- Authenticated external records.
- Observed Tool results with verifiable execution identity.
- Validated structured extraction linked to source evidence.

Candidate submission is a handoff to the Brain-owned lifecycle. It is not a canonical acceptance, commit, or Applied event.

High-impact, disputed, external-world, financial, safety, identity, or destructive-action claims require independent validation under the applicable B/D/E rules. Inferred summaries retain their source lineage and remain Inferred unless a declared verification procedure succeeds.

**[TR1C-MUST-15]** Candidate Memory submitted by C MUST retain the available source references, provenance, execution identity where applicable, validation evidence, and relevant event/recording times.

**[TR1C-MUST-16]** C MUST preserve the Inferred status of inferred summaries unless a declared verification procedure succeeds and the applicable Owner rules permit a status change.

**[TR1C-MUST-17]** C MUST treat Canonical Domain Evidence as established only when accepted under the applicable B/D/E rules.

**[TR1C-MUSTNOT-12]** C MUST NOT declare candidate submission to be Canonical Memory acceptance, Brain Commit, or G Applied.

**[TR1C-MUSTNOT-13]** C MUST NOT promote an unvalidated model assertion or inferred summary to factual status merely by submitting it as a candidate.

## 11. Conflicts and evidence lineage

Conflicting model outputs create competing Claims or Evidence. They do not establish truth through majority vote. The interpretation of the conflict and the meaning of each Claim remain B-owned.

Where retention rules permit, preserve model/Provider/version, prompt or request digest, independent source references, `event_time`, and `recorded_at`. E owns the derived-memory pipeline; D owns canonical lifecycle decisions; C preserves invocation and output provenance.

**[TR1C-MUST-18]** C MUST preserve distinguishable provenance for conflicting outputs and the available model/Provider/version and request identity or digest.

**[TR1C-MUST-19]** C MUST preserve `event_time` and `recorded_at` as distinct temporal attributes when those values are available.

**[TR1C-MUSTNOT-14]** C MUST NOT resolve conflicting model outputs by majority vote or declare a winning Claim on behalf of B.

## 12. Audit and observability boundary

Trace data and ordinary application logs support diagnosis and correlation. Their presence does not by itself make them immutable audit evidence. The authoritative audit and retention guarantees remain with the applicable Owner and Storage contract.

**[TR1C-MUST-20]** C MUST distinguish operational traces/logs from evidence that is explicitly covered by an applicable immutable audit guarantee.

**[TR1C-MUSTNOT-15]** C MUST NOT describe an ordinary trace, application log, or correlation record as immutable audit evidence unless the applicable Owner and Storage guarantees establish that property.

## 13. BMCP phase boundary

The BMCP phase distinction is a constraint on integration behavior and remains subject to H's controlling protocol contract.

**[TR1C-MUST-21]** During Phase 1, BMCP integration MUST remain read-only.

**[TR1C-MUST-22]** Phase 2 write behavior and multi-Agent Principal Registry behavior MUST remain gated to Phase 2 and to the applicable Owner-controlled authorization and protocol decisions.

**[TR1C-MUSTNOT-16]** C MUST NOT infer Phase 2 write permission or multi-Agent Principal Registry availability from Phase 1 read access, Provider capability, or Agent configuration.

## 14. Explicit non-equivalence summary

The following distinctions are normative and must remain visible in implementation evidence and review:

- `HANDOFF_ACCEPTED ≠ Inference Completed ≠ Output Received ≠ Validated ≠ Brain Commit ≠ G Applied`.
- `Verified Read ≠ Content Trusted`.
- Model output is candidate data, not verified fact.
- Provider signature proves only the source/integrity properties covered by its trust profile, not real-world truth.
- Authorization Evidence must originate from a trusted authorization boundary, not from an Agent or client.
- Taint propagates across Search, Read, Compression, Projection, and Agent boundaries.
- Revocation creates a traceable new state or reconciliation event.
- Trace/ordinary logs are not immutable audit evidence by default.
- Phase 1 BMCP is read-only; Phase 2 write and multi-Agent Principal Registry behavior remain phase-gated.

## 完整中文版本

## 推理边界与信任模型

## 1. 目的与状态

本文件定义推理集成边界，以及模型输出、Provider 证据、工具观察结果和候选 Memory 在系统中流转时必须明确保留的信任区别。

**状态：** C 拥有的集成语义提案；尚未跨 Owner 冻结 Wire Contract。

本文件不冻结 Wire Protocol、授权策略、Claim 语义、规范 Memory 生命周期或其他 Owner 拥有的派生记忆实现。凡由其他 Owner 控制的决定，本文件仅记录依赖关系及 C 必须遵守的约束。

## 2. 权威与所有权边界

### 2.1 C 拥有的集成边界

C 负责记录并关联 Inference Request、Provider Handoff 证据、接收到的输出、集成边界可获得的解析/验证证据，以及向 Brain 提交候选内容所需的来源关联。

C 不拥有领域 Claim 的含义、授予权限的权威、接受或 Commit Memory 的规范性决定，也不拥有决定是否生成或应用派生 Memory 的规则。

### 2.2 引用的 Owner 决定

- **B — 认识论与 Claim 语义：** B 决定认识论状态、Claim、冲突和领域证据的含义及解释。本文件不重新定义这些语义。
- **D — 规范生命周期：** D 决定规范 Memory 的接受、拒绝、Commit 和生命周期转换。候选提交不属于 D 的决定。
- **E — 派生记忆生产：** E 决定派生记忆流水线行为及其接受规则。C 保留来源信息，不声明派生输出为规范内容。
- **I — 授权与信任权威：** I 决定 Principal/Action/Resource/Scope 授权、Issuer/Key 信任、Grant、Delegation 和 Revocation 权限。C 记录相关决定证据，不授予权威。
- **H — BMCP 与 Adapter Protocol：** H 拥有 BMCP Wire 和 Adapter Protocol 决策。下文的阶段约束属于集成约束，不替代 H 的 Protocol 规范。
- **G — Applied 状态：** G 决定自身的应用语义。推理响应或候选提交不能建立 G Applied。
- **Storage — 持久化机制：** Storage 拥有其存储实现和保证。本文件不定义新的 Storage Contract。

以上均为对控制权 Owner 的引用。此处陈述仅约束 C 的集成行为，不冻结或取代其他 Owner 的 Contract。

## 3. 推理阶段彼此独立

以下阶段是彼此独立的观察或决定：

1. 输入已捕获或接收。
2. `InferenceRequest` 已冻结，并具有不可变身份和 Request Digest。
3. 已尝试 Provider Handoff，并记录其结果。
4. 已观察到 Provider 执行开始或完成（仅限 Provider Interface 能提供相应证据的情况）。
5. 已接收输出；流式输出可能不完整。
6. 已根据声明的格式或 Schema 解析输出。
7. 已根据适用的领域与安全约束验证输出。
8. 模型已发出 `ToolCallProposal`（如有）。
9. I 已评估 Tool 授权，Tool 在自身执行身份下执行。
10. 已观察 Tool 结果，并附加其证据/来源信息。
11. 已向 Brain 提交候选 Memory。
12. D 根据规范生命周期接受、拒绝或 Commit；E 根据 E 自身规则处理派生资产。
13. G Applied 作为独立的 Context Inclusion Predicate 进行评估。

**[TR1C-MUST-01]** C MUST 保留每个适用阶段的身份和证据，不得将多个阶段合并为一个 Success 状态。

**[TR1C-MUST-02]** C MUST 保留以下区别：`HANDOFF_ACCEPTED ≠ Inference Completed ≠ Output Received ≠ Validated ≠ Brain Commit ≠ G Applied`。

**[TR1C-MUSTNOT-01]** C MUST NOT 将 Provider Handoff 接受视为推理已完成、输出已接收、输出已验证、Brain 已 Commit 候选内容或 G 已应用结果的证明。

**[TR1C-MUSTNOT-02]** C MUST NOT 将 Request Acceptance、Provider Execution、Output Receipt、Parsing、Validation、Tool Execution、Candidate Submission、Canonical Commit 和 Context Application 合并为可互换的单一状态。

## 4. 信任维度与信任层

信任不是单一标量，也不能与真实性、置信度、认识论状态、证据强度或授权互换。集成记录至少区分：

- **来源/认证（Origin/Authentication）：** 数据由谁或什么发出，以及该来源如何经过认证。
- **完整性（Integrity）：** 相关字节或声明的语义投影是否与适用的 Digest 或 Signature 匹配。
- **来源链（Provenance）：** 来源及其派生链路。
- **验证（Validation）：** 执行了哪些独立规则或检查器、使用何种版本和 Scope，以及结果如何。
- **认识论状态（Epistemic Status）：** B 适用的状态，例如 Observed、Reported、Inferred、Verified、Disputed 或 Retracted。
- **授权（Authorization）：** I 针对 Actor、Action、Resource、Scope 和适用策略状态作出的决定。

以下信任层彼此独立：

1. **来源可信（Source Trust）：** 声明的发出方或来源是否经过认证，以及证据是否完整。
2. **内容可信（Content Trust）：** 内容是否通过了针对其预期用途的适用验证。
3. **授权可信（Authorization Trust）：** 可信权威是否已确认 Actor 可以对相关 Resource 和 Scope 执行相关 Action。
4. **事实可信（Factual Trust）：** 根据 B 的认识论和证据规则，该命题是否获得事实层面的支持。

**[TR1C-MUST-03]** C MUST 将来源可信、内容可信、授权可信和事实可信表示为不同维度；某一层的证据 MUST NOT 被默默提升为另一层的证据。

**[TR1C-MUST-04]** C 记录的每项信任断言 MUST 标明其支持的信任层，以及所依据的证据或 Owner 决定。

## 5. 模型输出与 Provider 证据

模型输出属于候选数据。它可能包含断言、摘要、建议动作、Tool Call Proposal 或结构化提取。响应中出现这些内容，并不能证明其真实、已获授权、经过独立验证或适合成为规范 Memory。

Provider Signature 或 Attestation 只能在适用的已注册 Trust Profile 范围内支持来源可信和完整性。它们可以证明某项声明或 Payload 来自特定 Provider 边界，并且在相关验证程序覆盖的范围内未发生变化；但不能证明该声明在现实世界中为真。

Provider 的 Handoff Acknowledgement、执行状态或完成指示，是关于 Provider 交互的证据。其确切含义取决于 Provider Interface 及其已注册的 Evidence Profile。

**[TR1C-MUST-05]** C MUST 将 Model Output 视为候选数据而非已验证事实，并在适用保留规则允许时保留其 Model/Provider 来源信息。

**[TR1C-MUST-06]** C MUST 仅将 Provider Signature 解释为其已注册 Trust Profile 范围内的来源与完整性证据，不得将其解释为签名命题在现实世界中为真的证据。

**[TR1C-MUSTNOT-03]** C MUST NOT 将模型的自我批评、自我评分、置信度声明或对自身输出的重复视为独立验证。

**[TR1C-MUSTNOT-04]** C MUST NOT 仅凭 Provider 身份、Provider 接受、Provider 完成状态或 Provider Signature 推断事实真实性、授权或领域有效性。

## 6. 授权证据

授权属于 I 的决策范围。C 可以传递或关联由控制权威签发的授权证据，但 C 不创建该证据所代表的权威。

授权证据必须绑定适用的 Actor/Principal、Action、Resource、Scope、Policy 或授权状态，以及该证据所针对的操作。证据的确切格式和策略语义仍由 I 控制。

**[TR1C-MUST-07]** C MUST 从可信授权边界或其他经 I 批准的来源取得授权证据，并保留其来源信息和适用 Scope。

**[TR1C-MUSTNOT-05]** Agent、模型输出、客户端提供的字段或不可信 Tool 结果 MUST NOT 创建、签发、断言或替换 Authorization Evidence。

**[TR1C-MUSTNOT-06]** C MUST NOT 将模型提出的动作、Tool Capability Declaration 或客户端提供的身份字段解释为授权决定。

## 7. Taint 与信任传播

Taint 描述数据的信任限制和来源信息。数据不会仅仅因为被检索、转换、摘要化、压缩、投影或传递给另一个 Agent 就自动解除 Taint。

相关传播边界包括：

- Search 结果及其派生片段。
- Read 操作和读取到的源内容。
- Compression、Summary、Chunking 和 Context Reduction。
- Projection、Extraction、Normalization 和 Serialization。
- Agent-to-Agent Handoff、Delegation 和 Context Inclusion。
- Tool 输出及其派生的任何候选内容。

**[TR1C-MUST-08]** C MUST 在 Search、Read、Compression、Projection 和 Agent 边界之间保留适用的 Taint Label 与来源信息，包括改变表示形式或减少细节的转换。

**[TR1C-MUST-09]** 当某项转换合并了具有不同信任或 Taint 状态的数据时，C MUST 保留足够的来源链以识别各贡献来源，并且 MUST NOT 在没有依据的情况下将合并结果赋予强于其支持证据的信任状态。

**[TR1C-MUSTNOT-07]** C MUST NOT 仅因内容已被成功检索、解析、压缩、摘要化、投影或由 Agent 转发而清除 Taint。

**[TR1C-MUSTNOT-08]** C MUST NOT 将 `Verified Read` 视为 `Content Trusted`；成功读取既不能证明内容真实，也不能证明内容适合新的用途。

## 8. 验证与信任提升

信任提升不是自动单调递增的阶梯。验证结果仅适用于其实际覆盖的方法、验证者、源材料、时间和预期用途。

验证者可以创建新的 Validation Event。该事件属于新增证据，不会重写原始来源或抹除既有来源链。独立佐证要求来源链彼此独立；同一模型响应的多个副本或改写不会因此成为独立来源。

**[TR1C-MUST-10]** C 记录的 Validation Event MUST 在可获得时标明验证方法/版本、验证者身份、来源引用、时间、Scope 和结果。

**[TR1C-MUST-11]** 新增 Validation Event 时，C MUST 保留原始来源信息和既有验证历史。

**[TR1C-MUST-12]** C MUST 仅在适用的 B Evidence Rules 认定支持证据具有独立来源链时，才将佐证视为独立佐证。

**[TR1C-MUSTNOT-09]** C MUST NOT 将同一模型响应的重复副本、改写版本或派生摘要视为独立佐证。

## 9. 撤销、更正与当前有效性

Revocation、来源更正、Issuer/Key Compromise 或信任撤回，均会改变当前信任状态。这些操作不会抹除此前曾接收或依赖相关证据这一历史事实。

Revocation 的权威和策略由 I 或相关来源 Owner 拥有。C 的责任是保留该事件，并使状态变化对下游消费者可见。

**[TR1C-MUST-13]** Revocation、更正或信任撤回事件 MUST 产生可追踪的新状态或对账事件，并标识受影响证据及其与先前状态的关系。

**[TR1C-MUST-14]** 对依赖受影响证据的下游消费者，C MUST 提供当前有效性状态以及相关 Revocation 或对账证据。

**[TR1C-MUSTNOT-10]** C MUST NOT 通过静默删除或改写历史证据记录来实现 Revocation。

**[TR1C-MUSTNOT-11]** C MUST NOT 仅因某项证据在过去曾有效或被接受，就继续将其呈现为当前有效证据。

## 10. 候选 Memory 边界

潜在候选输入可能包括：

- 带有来源身份和 Scope 的用户明确陈述。
- 经认证的外部记录。
- 具有可验证执行身份的 Tool 观察结果。
- 关联源证据且经过验证的结构化提取。

候选提交是移交给 Brain 所拥有生命周期的动作，不等于规范接受、Commit 或 Applied 事件。

高影响、存在争议、涉及外部世界、财务、安全、身份或破坏性操作的 Claim，必须根据适用的 B/D/E 规则进行独立验证。推断摘要必须保留来源链；除非声明的验证程序成功，否则必须保持 Inferred 状态。

**[TR1C-MUST-15]** C 提交的 Candidate Memory MUST 保留可获得的来源引用、Provenance、适用时的执行身份、验证证据以及相关事件时间/记录时间。

**[TR1C-MUST-16]** 除非声明的验证程序成功且适用 Owner 规则允许状态变更，否则 C MUST 保留推断摘要的 Inferred 状态。

**[TR1C-MUST-17]** C MUST 仅在 Canonical Domain Evidence 根据适用的 B/D/E 规则被接受后，才将其视为已建立。

**[TR1C-MUSTNOT-12]** C MUST NOT 将候选提交声明为 Canonical Memory Acceptance、Brain Commit 或 G Applied。

**[TR1C-MUSTNOT-13]** C MUST NOT 仅因未验证的模型断言或推断摘要被作为候选提交，就将其提升为事实状态。

## 11. 冲突与证据来源链

相互冲突的模型输出会形成相互竞争的 Claim 或 Evidence。它们不能通过多数投票建立事实。冲突的解释和每项 Claim 的含义仍由 B 拥有。

在保留规则允许时，应保留 Model/Provider/Version、Prompt 或 Request Digest、独立来源引用、`event_time` 和 `recorded_at`。E 拥有派生记忆流水线；D 拥有规范生命周期决定；C 保留调用和输出来源信息。

**[TR1C-MUST-18]** 对相互冲突的输出，C MUST 保留可区分的来源信息，以及可获得的 Model/Provider/Version 和 Request Identity 或 Digest。

**[TR1C-MUST-19]** 当相关值可获得时，C MUST 将 `event_time` 和 `recorded_at` 作为不同的时间属性保留。

**[TR1C-MUSTNOT-14]** C MUST NOT 通过多数投票解决相互冲突的模型输出，也不得代表 B 宣布某项 Claim 获胜。

## 12. 审计与可观测性边界

Trace 数据和普通应用日志用于诊断与关联。它们的存在本身并不会使其成为不可变审计证据。权威审计和保留保证仍由适用 Owner 与 Storage Contract 决定。

**[TR1C-MUST-20]** C MUST 区分运行 Trace/Log 与明确受到适用不可变审计保证覆盖的证据。

**[TR1C-MUSTNOT-15]** 除非适用 Owner 和 Storage 保证确立了该属性，否则 C MUST NOT 将普通 Trace、应用日志或关联记录描述为不可变审计证据。

## 13. BMCP 阶段边界

BMCP 阶段区分是对集成行为的约束，并仍受 H 的控制性 Protocol Contract 约束。

**[TR1C-MUST-21]** 在 Phase 1 期间，BMCP 集成 MUST 保持只读。

**[TR1C-MUST-22]** Phase 2 写入行为和多 Agent Principal Registry 行为 MUST 保持在 Phase 2 门禁之内，并遵循适用 Owner 控制的授权与 Protocol 决定。

**[TR1C-MUSTNOT-16]** C MUST NOT 根据 Phase 1 只读访问、Provider Capability 或 Agent Configuration 推断 Phase 2 写入权限或多 Agent Principal Registry 已可用。

## 14. 明确的非等价关系摘要

以下区别属于规范性要求，必须在实现证据和审查中保持可见：

- `HANDOFF_ACCEPTED ≠ Inference Completed ≠ Output Received ≠ Validated ≠ Brain Commit ≠ G Applied`。
- `Verified Read ≠ Content Trusted`。
- Model Output 是候选数据，不是已验证事实。
- Provider Signature 仅证明其 Trust Profile 覆盖的来源/完整性属性，不证明现实世界真实性。
- Authorization Evidence 必须来自可信授权边界，不能由 Agent 或客户端生成。
- Taint 必须跨 Search、Read、Compression、Projection 和 Agent 边界传播。
- Revocation 必须产生可追踪的新状态或对账事件。
- Trace/普通日志默认不是不可变审计证据。
- Phase 1 BMCP 只读；Phase 2 写入和多 Agent Principal Registry 行为仍受阶段门禁约束。
