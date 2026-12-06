---
document_metadata:
  domain: architecture
  role: design-specification
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Draft convergence document; the metadata addition and current PR head have not yet been independently revalidated by GOV-DOC-002."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: null
    source_absence_reason: null
    en: null
    zh-CN: null
    mirrors: []
---

# ARCH-CONVERGENCE-001 — Context Applied & Runtime Execution
# ARCH-CONVERGENCE-001 — Context Applied 与运行时执行合同

## Normative language and authority boundary / 规范性用语与权威边界

The uppercase terms MUST, MUST NOT, REQUIRED, SHALL, SHALL NOT, SHOULD, SHOULD NOT, RECOMMENDED, MAY and OPTIONAL are to be interpreted as described by RFC 2119, with the capitalization clarification in RFC 8174; they carry those meanings only when written in uppercase. These requirements are normative within this draft's stated subject matter. They do not imply Owner approval, a frozen Owner contract, canonical authority, implementation authorization or acceptance. The metadata remains `decision_status: Draft` and `canonical_status: Non-Canonical`; an approved canonical Owner source prevails in any conflict.

`Test-L4` denotes the end-to-end test execution layer defined in the adversarial test matrix. `Assurance-L4` denotes V3 media-level irrecoverability assurance: validated encryption coverage, cryptographic key destruction, and verified treatment of WAL, backups and residual copies. Assurance-L4 is not a database-engine selection, SQLite conformance result, crash-recovery result or test execution layer.

大写术语 MUST、MUST NOT、REQUIRED、SHALL、SHALL NOT、SHOULD、SHOULD NOT、RECOMMENDED、MAY 和 OPTIONAL 应按照 RFC 2119 解释，并遵循 RFC 8174 对大小写的澄清；仅在全部使用大写时才具有这些规范含义。本草案仅在其明确规定的主题范围内提出规范性要求。这不代表 Owner 批准、Owner 契约冻结、规范权威、实现授权或验收。元数据仍保持 `decision_status: Draft` 和 `canonical_status: Non-Canonical`；发生冲突时，以已批准的规范性 Owner 来源为准。

`Test-L4` 表示对抗性测试矩阵定义的端到端测试执行层。`Assurance-L4` 表示 V3 媒体级不可恢复性保证：经过验证的加密覆盖、加密密钥销毁，以及对 WAL、备份和残留副本的经验证处置。Assurance-L4 不是数据库引擎选型、SQLite 符合性结果、崩溃恢复结果或测试执行层。

- Workstream: D — Context Applied & Runtime Execution
- Status: **DRAFT / NORMATIVE RUNTIME CONTRACT / NON-CANONICAL / NOT OWNER-APPROVED**
- Review anchor: `main@e52594f181d2edb77448adcfed64a0fbdffaf3aa`
- Sources: C `session-c-agent-integration-2026-11-16@88992da30331121b81cf2773acab11d921daf281`; F `session-f-memory-runtime@1908ce4d233b20f7cafd00cb679affd01bd15174`; G `session-g-memory-context@763b3d31e910db8fd29c6e4dbaff9273b7fb66b8`; H fetched `session-h-bmcp-protocol@6608cde89d959257db612d8ff8080f631333f3f3`; I `session-i-security-governance-2026-11-16@0d071bf1ee7cc71912398c6ae57e4496e08f44ab`; D `session-d-memory-brain-2026-11-16@194c4c8d64972547cdbcf3fe64bd806c4d1d6a2f`; Storage `session-storage-consistency-forget-atomicity-2026-11-16@830a559bd2f4ec72608f5a51e1a0b43779f2b989`.
- Authority rule: C owns provider handoff/final request evidence; G owns Applied; H owns wire/Adapter evidence; I/D own authorization/Forget; this proposal does not merge those authorities.

## 1. Executive disposition / 执行结论

A memory is **Applied** only when G commits its own durable Applied decision after validating evidence bound to the exact final immutable inference request submitted to the runtime/provider boundary. The evidence must prove complete inclusion of the exact G ContextVersion's declared managed region in that request, under current authorization, Forget and Adapter capability conditions.

The evidence stages are separate:

`ContextPrepared → ContextDelivered → ContextMaterialized → FinalRequestSubmitted → GApplied`

None is an alias for another. Retrieval candidate, prompt candidate, context assembly, transport ACK, local materialization, workflow completion or provider response alone is not Applied.

C's final inference boundary contract defines the exact submit boundary and Full Applied evidence ceiling. G Phase 3.8.22 assigns the durable Applied decision exclusively to G, but labels the contract a design draft requiring cross-owner acceptance. C's Provider Submit Outcome is a C-owned semantic proposal, not shared-wire-frozen. H Applied Delivery Evidence 1.0.0 is a test/conformance candidate; exact C/G/I field mapping and production trust remain open.

只有 G 在验证与实际提交给 Runtime/Provider 的**精确最终不可变请求**绑定的证据后，持久化提交自己的 Applied 决议，才能称为 Applied。证据必须证明 G 指定的精确 ContextVersion 的完整 Managed Region 已包含在该请求中，并且授权、Forget 和 Adapter 能力条件均为当前有效。

各证据阶段相互独立：

`ContextPrepared → ContextDelivered → ContextMaterialized → FinalRequestSubmitted → GApplied`

检索候选、Prompt 候选、Context 组装、Transport ACK、本地物化、Workflow 完成或 Provider 响应都不能单独证明 Applied。

C 的 Final Inference Boundary 合同定义精确提交边界和 Full Applied 证据上限。G Phase 3.8.22 将持久化 Applied 决议唯一归属 G，但明确标注为需要跨 Owner 接受的设计草案。C Provider Submit Outcome 是 C 自有语义提案，尚未共享 Wire 冻结。H Applied Delivery Evidence 1.0.0 是测试/符合性候选；精确 C/G/I 字段映射和生产信任仍未关闭。

## 2. Minimum runtime state model / 最小运行时状态模型

This is an integration sequence. It deliberately does not flatten C, G and H state machines into one success enum.

```text
RecallRequested
  -> IAuthenticatedAndScoped
  -> FScopeFilteredCandidates
  -> DCanonicalAndForgetRevalidated
  -> IAuthorizationRevalidated
  -> GContextVersionCommitted
  -> GDeliveryIntentCommitted
  -> HDeliveryAccepted
  -> HManagedRegionMaterialized
  -> CFinalRequestFrozen
  -> CFinalRequestSubmitted
  -> CProviderOutcomeResolved
  -> HAuthenticatedEvidenceRecorded
  -> GAppliedPredicateEvaluated
  -> GAppliedDecisionCommitted
```

Independent non-success evidence:
- F result may be partial/degraded/unavailable; do not imply Context.
- G delivery may be rejected, superseded, expired, cancelled or unresolved.
- H evidence may be Partial, Bypassed, Unknown or Rejected; only eligible Tier 1 evidence can support Full Applied.
- C provider handoff may be HANDOFF_ACCEPTED, HANDOFF_REJECTED, NOT_INVOKED, UNKNOWN or IN_DOUBT. UNKNOWN and IN_DOUBT are nonterminal.
- G Applied remains absent until G's durable predicate and idempotency checks succeed.

## 3. Exact final-request evidence boundary / 精确最终请求证据边界

### 3.1 What Full Applied means

The final inference request boundary is the last controlled point where:
1. all transformations that can change the inference payload have completed;
2. the exact immutable request representation is fixed;
3. the actual request submission/handoff to the runtime/provider is observed and identified;
4. the submit operation can no longer be mutated/replaced by an uncontrolled caller.

Full Applied means the complete declared target Managed Region is present in that exact submitted request. It does not prove model attention, understanding, memory, use, compliance, response correctness, user delivery or execution completion.

If a platform has no reliable submit hook and actual request ID, Full Applied is not attestable. A pre-submit callback, prompt-builder output, local cache, intermediate buffer, render or delivery ACK is insufficient.

### 3.2 Evidence tiers

| Tier | Observable boundary | Maximum permitted statement |
|---|---|---|
| Tier 1 — Final-request observable | Exact final immutable request, actual submission, request ID, complete region digest, current identity/capability binding | May produce candidate Full Applied evidence for G validation |
| Tier 2 — Managed-region observable | Controlled pre-submit region/materialization; cannot independently prove exact submitted request | Partial or Unknown only; Full Applied forbidden |
| Tier 3 — Transport/basic | Receive/negotiate/deliver or Recall only; no final request observation | Received/Accepted/Delivered/Rejected/Unknown only |
| Unsupported | Boundary, identity, digest or authority cannot be proven | Unsupported/Unknown; no Applied |

Tier is an evidence ceiling, not a vendor label. Each request may be Partial, Bypassed or Unknown even for a Tier 1 integration.

### 3.3 Exact binding dimensions

C's semantic binding tuple is:

`(inference_request_id, agent_instance_id, session_id, context_id, context_version_id, delivery_id, adapter_id, adapter_instance_id, capability_epoch, boundary_id)`

C's Final Request Submission Evidence additionally binds:
- actual runtime/provider-assigned InferenceRequestId;
- final boundary ID/type and evidence profile;
- G ContextId/ContextVersion/DeliveryId/DeliveryAttemptId;
- authenticated Agent/Adapter/runtime/session identities;
- ScopeRef and EnvironmentRef where required;
- exact Managed Region identity, revision, inventory digest and complete content digest;
- PermissionEpoch and I authorization decision reference current at submit;
- D ForgetFence reference/generation and validation reference for represented source lineage;
- H AdapterCapabilityEpoch, negotiated profile, evidence issuer, integrity and schema version;
- submission outcome/time/monotonic sequence, correlation/causation and audit references;
- explicit coverage: COMPLETE/PARTIAL/BYPASSED/UNKNOWN.

Payload identity strings are claims, not credentials. C must not synthesize InferenceRequestId from DeliveryId or infer successful submission from local rendering.

## 4. Authority and evidence contract / 权威与证据合同

| Evidence / state | Issuer and owner | Proves | Does not prove |
|---|---|---|---|
| RetrievalResult | F | Candidate refs, completeness/freshness and channel status under F checks | Context membership or Applied |
| ContextVersion / ChangeSet | G | Immutable desired managed Context state | Delivery or actual request inclusion |
| Delivery intent/attempt | G | G intends to deliver exact ContextVersion | H receipt or Adapter application |
| H delivery receipt | H | Authenticated transport accepted exact delivery attempt | Materialization or Applied |
| Materialization evidence | H Adapter | Exact content placed in declared managed region | Final request inclusion/submission |
| Final Request Submission Evidence | C semantic boundary; H wire/integrity | Exact final request crossed observed submit boundary with region binding | G Applied decision or model attention |
| CSubmitOutcome | C | Provider handoff outcome for exact immutable request/attempt | Model execution completion or G Applied |
| Applied record | G | G accepted complete predicate and committed durable per-request decision | Attention, understanding, correct behavior or global Forget |
| I authorization proof | I | Current authorization/revocation order for bound operation | D Forget or Storage visibility |
| D Forget proof | D | Current fence/lineage/barrier state | I authorization or physical erasure |
| Storage/COC proof | Storage/COC | Same-GID participant and visibility/recovery outcome | G Applied or I policy decision |

## 5. G-owned Full Applied predicate / G 独有 Full Applied 判定

G alone may create or mutate the Applied decision. A Full Applied commit requires one immutable logical Applied identity and a complete evidence revision proving, for the same request and causal transaction:

1. C's immutable authoritative CSubmitOutcome proves determinate successful provider handoff for the exact final request.
2. H authenticated Adapter/Runtime/Delivery evidence is current, integrity-valid and bound to the same request and evidence revision.
3. COC terminal proof identifies the same transaction, participant, reservation, request digest and terminal result, with complete recovery-batch and owner high-water evidence.
4. I authorization/receipt-consumption terminal evidence and D complete-lineage ForgetFence evidence are independently authenticated and ordered by their own authorities.
5. Where JF-10 Storage participation applies, Storage proves same-GID terminal resolution and exact atomic VisibilityPointer/PublicationReceipt or non-publication outcome.
6. G's ContextVersion, Delivery attempt, Scope/Environment, managed-region inventory/digest, identity, session and capability predicates pass at the required linearization point.

No single ACK or owner result is sufficient. In particular:
- H ACK does not write G Applied.
- CSubmitOutcome does not write G Applied.
- I COMMIT_WON is authorization order only.
- D suppression clearance is not global Forget completion.
- Storage PREPARED is not visibility.
- COC quorum commit is not Applied.
- Workflow/job completion is not business completion.

Full Applied is an evidence-backed G business state, not a side effect of an external runtime's callback.

## 6. Provider dispatch and retry / Provider Dispatch 与重试

C owns ProviderAttempt identity, provider idempotency-key scope, final egress gate and CSubmitOutcome. Its outcome algebra is:

| Outcome | Terminal for attempt? | Retry/replay rule |
|---|---:|---|
| HANDOFF_ACCEPTED | Yes, handoff fact only | No second send for same attempt; execution-start is separate |
| HANDOFF_REJECTED | Yes, only if no side effect is proven | New attempt only after fresh I/D/C checks |
| NOT_INVOKED | Yes, only with positive no-handoff proof | New attempt after proof and fresh gates |
| UNKNOWN | No | Suppress retries; reconcile same attempt/provider key |
| IN_DOUBT | No, non-expiring | No new attempt/key; same provider idempotency key and authoritative reconciliation |

Timeout, crash, lost ACK, missing row or provider lookup outage is not proof of NOT_INVOKED. If a side effect may exist, use IN_DOUBT. Unknown outcome never authorizes a second provider call under a new key.

A worker/outbox retry preserves logical DeliveryId/ProviderAttempt identity as specified by the owning contract and creates a new attempt only through the owner's explicit transition. Outbox delivery is at-least-once; stable event/operation identity and digest make consumers idempotent. No transport cursor or workflow ACK advances G Applied.

## 7. Minimum durable work contract / 最小持久化工作合同

The minimum system needs durable records for:
- G Delivery intent, target ContextVersion and DeliveryAttempt;
- H delivery/materialization/final-request observation evidence, with distinct H observation identity;
- C ProviderAttempt and immutable CSubmitOutcome with same-key recovery;
- G Applied decision identity, evidence revision, idempotency digest and terminal status;
- COC/Storage participant reference and same-GID terminal evidence when JF-10 applies;
- outbox/worker delivery intent, attempt/lease and consumer contiguous watermark.

The following identities remain distinct:
- `HDeliveryBindingIdentity = (adapter_instance_ref, runtime_session_ref, delivery_id, delivery_attempt_id, inference_request_id, final_request_boundary_id, adapter_capability_epoch)`
- `HEvidenceIdentity = (HDeliveryBindingIdentity, evidence_kind)`
- `HObservationRecordIdentity = (issuer_ref, sender_authority_ref, sender_subject_ref, message_id, message_nonce, signing_sequence_namespace_ref, signing_record_sequence)`

These three H identities must not be substituted for one another. H's Applied Delivery Evidence 1.0.0 is a separate message family; it does not extend or mutate Unified COC/JF-10/Provider Outcome 1.2.15.

### Crash/retry rules

- Crash before provider dispatch: C must prove NOT_INVOKED before a new attempt.
- Crash after dispatch before callback/evidence: UNKNOWN/IN_DOUBT; reconcile same attempt and provider key.
- Crash after C outcome persistence before ACK: same CSubmitOutcome is read back.
- Crash after H observation persistence before ACK: same observation identity/digest returns original record; changed digest conflicts.
- Crash after all evidence but before G Applied commit: G re-evaluates same immutable evidence revision and same Applied identity; no duplicate Applied record.
- Crash after G Applied commit before response: same Applied identity returns original G record.
- Duplicate provider callback or outbox delivery: idempotent by exact identity/digest.
- PermissionEpoch or ForgetFence advances before the final boundary: stale request is rejected/superseded; a previous authorization or materialization cannot be refreshed into permission.

The consumer contiguous watermark records only the consumer's observed contiguous processing progress for its own durable-work stream. It is derived evidence, not a canonical commit cursor, authorization decision, publication decision or independent commit authority. It MUST NOT be used to advance, replace, infer or repair D's CanonicalCommitCursor. D remains the sole semantic authority for that cursor and its canonical commit meaning. Any reconciliation between consumer progress and canonical state must consult authoritative D/Storage transaction outcomes; a watermark gap, replay or advancement cannot itself establish canonical commitment.


## 8. MCP / BMCP boundaries / 协议边界

- BMCP/H owns Brain Context delivery, Adapter capability, evidence wire and reconnect behavior. H does not own Context membership (G), Applied (G), provider truth (C), authorization (I) or Forget (D).
- MCP tool invocation is not an authorization grant. Every tool call that reads/writes protected Brain resources must re-enter I's authenticated principal/action/resource/purpose/scope/environment checks and D's current Forget visibility rules.
- An Agent, MCP server, Provider, Adapter or external memory product cannot bypass the Brain-owned authorization boundary by presenting its own role or tenant field.
- The initial vertical slice can use an in-process controlled Adapter/runtime test harness. External MCP/BMCP interoperability is an adapter conformance stage, not a prerequisite for the first canonical Memory commit. Full Applied proof, however, requires an observable final-request submit boundary.

## 9. Executable acceptance definitions / 可执行验收定义

This document defines runtime semantics and evidence boundaries, not a second adversarial test inventory. Acceptance scenarios for revocation and Forget races, stale ContextVersion, evidence-tier ceilings, final-request mutation, provider UNKNOWN/IN_DOUBT outcomes, duplicate callbacks, H observation replay, G Applied crash recovery, COC/Storage unresolved participants, MCP authorization bypass, outbox replay and stale restore/reconnect are owned by the adversarial test matrix.

The test matrix is the authoritative location for scenario identifiers, setup, execution steps and expected assertions. This contract supplies the invariants against which those tests are evaluated:
- Only G commits the Applied decision after validating the complete predicate.
- Evidence must bind to the exact immutable final request and actual submission boundary.
- C provider outcome, H observation, I authorization, D Forget and applicable COC/Storage evidence retain their separate issuers and meanings.
- UNKNOWN or IN_DOUBT outcomes cannot be converted into success or authorize a second provider attempt without authoritative reconciliation.
- Consumer progress watermarks do not establish D canonical commit progress.
- Retries and recovery preserve stable logical identities and cannot create a second commit authority.

No test execution or passing result is implied by this section.

## 10. Evidence and open blockers / 证据与未决阻塞

### Verified bounded evidence

The following are historical observations recorded by this workstream's source review. They describe the cited review snapshots only and MUST NOT be read as assertions about current branch heads, current PR state, current schema acceptance or present-day CI status:

- At the recorded review snapshot, C's final-request semantic boundary was marked DECIDED, while its evidence profile and H/G/I implementation dependencies remained OPEN.
- At that snapshot, C Provider Submit Outcome defined a five-outcome algebra but was still proposed for exact Owner review and was not shared-wire-frozen.
- G Phase 3.8.22 was recorded as a G-owned normative design draft; its own status stated that implementation was not verified and cross-owner acceptance was required.
- The reviewed H Applied Delivery Evidence 1.0.0 candidate defined separate binding, evidence and observation identities and strict schema/validator rules. The recorded CI run 44130722532 reported 11/11 tests passing on commit `4e65a2ee0c6ac1c52a36f5d830ec7685dc4967e6`. This historical result is bounded candidate conformance evidence only; it does not establish current-head CI, production cryptographic trust, replay safety or C/G/I integration.
- The reviewed PR #92 record reported 19/19 C Provider Outcome candidate tests passing on its cited head, while C end-to-end Agent/Provider/Tool/Brain tests were recorded as NOT RUN. This is not a present-tense test-status claim.
- The source review recorded H/C branch-tree integrity incidents and subsequent restoration references. It also recorded a mismatch between the fetched H branch reference and the H restoration reference cited in that review. That discrepancy requires a fresh exact-ref comparison before any current branch-integrity or schema-promotion claim.

### Blocking owner decisions

1. C must accept the exact G/H Applied identity and final-boundary mapping against exact reviewed blobs.
2. G must accept the H Delivery Evidence 1.0.0 identity tuple and define exact Applied persistence and terminal semantics.
3. H must establish its exact current branch and restoration references, and obtain acceptance for production cryptography, canonicalization, key/trust profile and durable observation replay.
4. I must accept signer/issuer/key trust, PermissionEpoch currentness and authorization evidence binding.
5. D must accept Forget lineage/fence ordering at the final request boundary.
6. Storage/COC must supply exact same-GID terminal resolution when JF-10 participation applies.
7. C/G/H must execute crash-after-dispatch, duplicate-callback, replay, stale-Context, stale-epoch and cross-language conformance tests against exact pinned commits.

**Workstream D status:** the final-request semantic boundary is defined in this proposal; Full Applied cross-owner freeze and runtime execution remain unverified. This is the document's bounded disposition, not a live repository or CI status assertion.

No Applied schema is established as globally frozen by this review. No production Adapter certification, model attention/use claim or executed end-to-end test is asserted.

