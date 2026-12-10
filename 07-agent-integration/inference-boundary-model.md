---
document_metadata:
  steward: "Architecture Governance"
  domain: agent-integration
  role: design-specification
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "67b6b7285db532e6fcdd562f1602066183af5361827020327486d2c5e539dcac"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "Issue #2911"
        - "Wave-B Bug-05 architecture convergence"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "APPLIED-EVIDENCE-02 and Bug-05 addendum align legacy §6 fields with the canonical evidence contract; the historical content-hash pin is not an approval of this modified text. Exact-version C/G/H acceptance, provider mapping, and production visibility remain Unverified."
    usage_status: Active
    modification_status: Pending-Reapproval
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Canonical
    canonical_scope: "Inference assembly boundary semantics and immutable AppliedAttestation issuance contract"
    canonical_scope_id: "agent-integration/inference-boundary-model"
    canonical_scope_keywords:
      - applied-evidence
      - cross-owner
      - context-version
      - delivery-attempt
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    en: "docs/en/07-agent-integration/inference-boundary-model.md"
    zh-CN: "docs/zh-CN/07-agent-integration/inference-boundary-model.md"
---

# Inference Boundary Model

**Status:** DECIDED safety/semantic boundaries; CANDIDATE execution details; OPEN provider mapping  
**Owner:** Session C — Agent Integration boundary pre-design  
**Dependencies:** Session G — Memory Context; Session H — BMCP/Adapter; Session I — consistency and recovery.

## 1. Purpose

Define when a Brain-managed Memory Context can be considered applied to an Agent inference request. This prevents assuming Brain can rewrite an in-flight model context and prevents delivery acknowledgements from being misrepresented as application.

The inference boundary is where the Agent/Adapter assembles the effective context for a particular inference invocation and commits that request to the inference runtime.

## 2. Normative principles

- **DECIDED:** Brain is authoritative for its managed Memory Context version.
- **DECIDED:** Adapter applies the desired context at the Agent inference assembly boundary.
- **DECIDED:** Changes take effect at a future boundary.
- **DECIDED:** An in-flight request is immutable from Brain's perspective.
- **DECIDED:** Received, Accepted, and Applied are distinct.
- **DECIDED:** Applied proves only that the Adapter applied a specified version at the agreed boundary.
- **DECIDED:** Applied does not prove model attention, comprehension, recall, or behavioral compliance.
- **DECIDED:** Brain cannot overwrite system/developer instructions, user input, Agent safety policy, or tool authorization.
- **DECIDED:** Context Remove is not Canonical Memory Forget.

## 3. Boundary sequence

~~~mermaid
sequenceDiagram
  participant B as Brain Context Manager
  participant S as Context Sync
  participant A as Agent Adapter
  participant R as Request Assembler
  participant L as LLM Runtime
  B->>S: Change Set base v to target v+1
  S->>A: Deliver
  A-->>S: Received(delivery id)
  A->>A: Validate scope, version, budget, operations
  A-->>S: Accepted or Rejected
  Note over A,R: Wait for next inference assembly boundary
  R->>A: Prepare request
  A->>R: Apply managed region v+1
  R->>L: Submit immutable request
  A-->>S: Applied(v+1, boundary correlation)
  L-->>R: Response
~~~

The boundary can be a prompt builder, middleware hook, request interceptor, context API, or equivalent. Logical semantics do not depend on implementation.

## 4. Context composition and protected regions

| Region | Owner | Brain may modify? |
|---|---|---:|
| System instructions | Platform/runtime or Agent deployment | No |
| Developer instructions | Application/developer | No |
| Agent safety/tool policy | Agent/application | No |
| User-originated input | User/application capture | No |
| Brain-managed memory region | Brain defines content; Adapter applies | Yes, only by contract |
| Agent working state | Agent | No absent a separate contract |
| Tool schemas/authorization | Agent/platform | No |

Adapter must identify the exact managed region. If the Agent cannot isolate it, integration cannot claim Tier 1. Memory is serialized as untrusted data, never elevated instructions.

**CANDIDATE:** Delimit the managed region with context ID, version, scope, and content classification metadata. Delimiters alone are not a security boundary; enforcement belongs in Adapter and request assembly.

## 5. Delivery, receipt, acceptance, application

| State/term | Meaning | Evidence |
|---|---|---|
| Prepared | Brain produced a delivery artifact | Brain delivery record |
| Delivered | Transport handed artifact to Adapter endpoint | Transport result |
| Received | Adapter confirms artifact receipt | Adapter receipt |
| Accepted | Adapter validated scope, version, capability, budget, operations | Adapter acceptance |
| Applied | Exact target version materialized in managed region at an inference boundary | Adapter attestation |
| Rejected | Adapter declines artifact with typed reason | Adapter rejection |
| Expired | Artifact no longer eligible under validity policy | Brain delivery state |
| Superseded | Newer authoritative version makes delivery obsolete | Brain context/delivery record |

Delivered is not Received; Received is not Accepted; Accepted is not Applied.

Adapter MUST NOT report Applied merely because it received, parsed, queued, cached, appended to an unused template, or forwarded an update upstream without confirmation of actual managed-region materialization at the boundary.

## 6. Applied attestation

Logical Applied record fields:

| Field | Meaning |
|---|---|
| context_id | Brain-managed context identity |
| context_session_id | Target Agent context session |
| target_context_version | Exact version applied |
| adapter_id / adapter_instance_id | Authenticated applying Adapter |
| agent_instance_id | Agent instance |
| boundary_id | Inference assembly hook identity |
| inference_request_id | Exact inference request identity; required for Full Applied |
| applied_at | Adapter application time |
| applied_region_digest | Required digest of the exact effective managed-region contents |
| application_mode | Snapshot, delta materialization, etc. |
| coverage | Whether complete managed region is covered |
| capability_epoch | Capability declaration under which applied |

Full Applied requires the exact `agent-integration/managed-region/v1+sha-256` canonical byte stream and SHA-256 digest, plus `coverage = COMPLETE` under APPLIED-EVIDENCE-02 / AE-02-01A–AE-02-01D in `applied-evidence-contract.md`. The profile fixes field order, UTF-8 encoding, 64-bit big-endian length prefixes, entry-order sensitivity, empty-region treatment, closed region inventory, profile/legacy rejection, authenticated profile binding, and fail-closed exact-set coverage; implementations MUST use that definition rather than invent normalization. The current crate is OPEN / NOT_IMPLEMENTED for the v1 canonicalizer and profile-aware verification; existing FNV-1a materialization fingerprints and unversioned raw-byte SHA-256 values are not v1 evidence. Applied remains an external Adapter attestation, not provider-side proof.

**SUPERSEDED — §6 legacy optionality:** an optional inference-request correlation or optional managed-region digest cannot support Full Applied. APPLIED-EVIDENCE-02 / AE-02-01 requires the exact inference-request identity and exact managed-region digest bound to the complete delivery identity. The external provider mapping and production visibility evidence remain OPEN / UNKNOWN.

## 7. Version and base rules

- Brain Context Manager owns the authoritative context version sequence.
- Adapter keeps a local applied-version watermark per context session.
- Delta applies only when its base matches the Adapter's materialized version.
- Unknown base, gaps, or unexpected version require rejection/reconciliation, not guesswork.
- Reconcile by full snapshot or explicitly supported recovery operation.
- Applied versions are monotonic within a context session except governed reset to a new session identity.
- Newer context versions may supersede pending deliveries.
- Context Remove affects only the context entry; canonical Memory remains unless a separate Forget workflow is authorized and completed.

## 8. Delivery state machine

~~~mermaid
stateDiagram-v2
  [*] --> Prepared
  Prepared --> Delivered: transport handoff
  Delivered --> Received: Adapter receipt
  Delivered --> Expired: TTL elapsed
  Received --> Accepted: validation succeeds
  Received --> Rejected: validation fails
  Accepted --> Applied: applied at inference boundary
  Accepted --> Rejected: pre-apply condition invalid
  Prepared --> Superseded: newer version
  Delivered --> Superseded: newer version
  Received --> Superseded: newer version
  Accepted --> Superseded: newer version before apply
  Rejected --> [*]
  Applied --> [*]
  Expired --> [*]
  Superseded --> [*]
~~~

Terminal delivery states are Applied, Rejected, Expired, and Superseded. A retry after terminal failure uses a new delivery identity unless protocol semantics explicitly define retry identity.

Transitions:
- Prepared to Delivered: transport confirms handoff.
- Delivered to Received: Adapter receipt for delivery ID.
- Received to Accepted: scope/schema/capability/base/budget validation passes.
- Received to Rejected: validation fails.
- Accepted to Applied: exact target version is materialized at an inference boundary.
- Accepted to Rejected: pre-application condition becomes invalid.
- Pending state to Superseded: newer authoritative version invalidates artifact.
- Pending state to Expired: validity policy elapses before application.

Timeout is not Applied or Rejected. Record pending/unknown transport outcome and reconcile by delivery ID/version.

## 9. Snapshot and delta

**CANDIDATE:**
- Deltas for normal incremental updates when base continuity is known.
- Full snapshots for bootstrap, recovery, version gaps, untrusted local state, or incompatible history.
- Adapter materializes the complete target region before reporting Applied.
- Parsing a delta is not application; the resulting region must be used at the boundary.

If an operation cannot be applied, default to rejecting the delivery. Partial application requires explicit Session G/H semantics, per-entry results, and a distinct non-full acknowledgement. Until defined, Applied means full managed-region application.

## 10. Concurrency and inference races

1. Adapter chooses one serialization point for materialization at the boundary.
2. Request assembler obtains one immutable managed-region snapshot per invocation.
3. Update arriving before snapshot freeze may be applied if validated.
4. Update arriving after freeze applies only to a later request.
5. An in-flight request is never relabeled with a newer context version.
6. Brain serializes concurrent context changes; Adapter rejects unknown-base deltas.
7. Request retries record whether they reuse the same context version or assemble a newer one.

### 10.1 Authoritative Forget serialization at submission

The authoritative source at the submission decision is D's ordered ForgetFence record as durably preserved by Storage/Consistency. The request assembler/Adapter MUST re-read that canonical record at the final submission boundary and serialize the read plus the submission commit in one atomic critical section/transaction against Forget commits. The serialization point, not staging time, determines the order.

If Forget commits first, or the authoritative record cannot be read/serialized consistently, reject or suppress submission, emit no Applied attestation, and persist exactly one deterministic adjudication outcome: `FORGET_COMMITTED_BEFORE_SUBMISSION` for the first case or `FORGET_STATE_UNAVAILABLE` for the second. If submission serializes first, it precedes the later Forget; the later Forget still suppresses the affected persisted delivery on every subsequent read/recovery path. Do not rollback or relabel an already committed request. A local tombstone/cache is not the source of truth.

This is a normative design requirement only; implementation remains OPEN / NOT_IMPLEMENTED and verification remains Unverified. It preserves I-07, I-10, I-12 and I-18, and does not make local persistence or protocol ACK equivalent to Applied.

## 11. Offline, reconnect, restart, mismatch

**Adapter offline:** Brain tracks pending delivery subject to TTL/retention. Agent continues without fresh proactive updates. No Applied claim.

**Reconnect:** Adapter authenticates and reports context/session identity, capability epoch, and last known applied version.
- Equal version: resume.
- Behind with contiguous history: send deltas if supported.
- Behind with missing history: full snapshot.
- Unknown/invalid version: full reconciliation; do not trust arbitrary client advancement.
- Newer Brain version: obsolete pending deltas may become Superseded.

**Restart:** Durable integrity-checked applied state may be reported. Otherwise state is unknown and a full snapshot is required before claiming synchronization.

**Capability change:** Increment capability epoch. Revalidate accepted but unapplied deliveries. Old-epoch attestations do not prove coverage under new boundary.

## 12. Failure isolation

Brain outage must not fail Agent execution by default. Agent may continue with protected native context and previously applied local memory only if still authorized and valid under retention/revocation. If freshness cannot be established, Adapter marks it stale/unknown and Agent policy decides use.

Permission revocation, Forget, or retention expiry may require local context reconciliation. Brain cannot assume remote physical deletion without acknowledgement and a defined assurance model.

## 13. Security

- Authenticate Adapter and bind context/session identity.
- Authorize scope on every delivery and reconciliation.
- Validate client version against Brain session record.
- Treat memory as untrusted data.
- Protect instruction, user, policy, and tool regions.
- Prefer logging IDs, versions, digests, and outcomes over raw content.
- Ensure offline caches honor Forget, revocation, and retention.
- Treat Applied as auditable Adapter assertion, not proof of model behavior.

## 14. Metrics and tests

Measure generation-to-delivery, delivery-to-Received, Received-to-Accepted, Accepted-to-Applied latency; version lag; rejected/expired/superseded rates; snapshot/delta ratio; reconciliation success; boundary coverage; stale-context use; revocation propagation.

Acceptance scenarios:
1. Received but not Accepted is not Applied.
2. Accepted with no inference request remains Accepted.
3. Update arriving during request N applies no earlier than request N+1.
4. Wrong target version attestation is rejected.
5. Delta base mismatch triggers snapshot reconciliation.
6. Restart with unknown version requires full snapshot.
7. Middleware bypass has no Applied attestation.
8. Budget overflow does not produce false full Applied.
9. Permission revocation before boundary prevents application.
10. Context Remove leaves canonical Memory unchanged.
11. Forget invokes separate governance workflow.
12. Protected regions remain unchanged.
13. Duplicate delivery is idempotent.
14. Superseded old version cannot later be silently applied.

## 15. Interfaces and open questions

| Partner | Required agreement |
|---|---|
| Session G | Context/session IDs, version/base, snapshot/delta, Change Set atomicity, partial-apply policy |
| Session H | Message states, acknowledgement schema, retry identity, timeout, capability epoch, errors |
| Session I | Durable applied watermark, reconnect recovery, audit, retention, Forget propagation |
| Agent framework/runtime | Actual assembly hook, immutable submission point, request correlation, context slot |

**OPEN:** Whether Applied is emitted synchronously with request submission. **CANDIDATE:** Emit only after final region materialization and request commitment to submission path.

**OPEN:** Streaming/multi-stage inference may create multiple requests per Agent turn. **CANDIDATE:** Attest each inference request boundary and link them with a turn correlation.

**OPEN:** Evidence required for middleware to claim final request visibility is a Session H conformance question.

## 16. Decision summary

- **DECIDED:** Inference boundary is request-context assembly/commit.
- **DECIDED:** In-flight inference is not dynamically rewritten.
- **DECIDED:** Delivery, receipt, acceptance, and application are distinct.
- **DECIDED:** Applied identifies exact version and boundary; it does not prove comprehension.
- **DECIDED:** Brain modifies only its managed region.
- **CANDIDATE:** Deltas for normal sync; snapshots for bootstrap/recovery.
- **DECIDED:** Unknown base requires rejection or reconciliation.
- **OPEN:** Wire acknowledgements and Adapter conformance belong to Session H; context authority remains Session G.

## Bug-05 inference-boundary evidence addendum

This addendum converges Bug-05 while retaining every historical section, security constraint, interface question, metric, and acceptance scenario above. Where legacy wording conflicts with this addendum's explicit Bug-05 ownership, identity, derived-view, or ACK rules, only that conflicting wording is superseded for Bug-05; no other historical constraint is removed or relaxed.


Decision ID: INFERENCE-BOUNDARY-02  
Status: DECIDED semantic boundary; implementation mapping and exact-version Owner acceptance remain Under-Review.  
Owner: C — inference-boundary truth; H — Adapter/transport evidence; G — ContextVersion and read-only projection.  
Normative companion: [Cross-Owner Applied Evidence Contract](applied-evidence-contract.md). Bilingual mirrors: [English](../docs/en/07-agent-integration/inference-boundary-model.md) and [简体中文](../docs/zh-CN/07-agent-integration/inference-boundary-model.md).

### 1. Purpose and scope

This document defines the exact boundary at which a ContextVersion may be attested as Applied. It is normative together with `applied-evidence-contract.md`; it does not create a separate owner authority or an implementation-specific state machine.

The inference boundary is the point at which the Agent/Adapter has assembled the effective context for one specific inference invocation, materialized the complete Brain-managed region, frozen the request context, and committed that immutable request to the inference submission path. A prompt being prepared, a context being cached, an Adapter accepting a payload, or a database transaction committing is earlier than this boundary and is not Applied.

### 2. Boundary invariants

1. C is the exclusive issuer of immutable AppliedAttestation and inference-boundary failure facts.
2. H owns transport handoff, Adapter receipt, Accepted/Rejected protocol evidence, and transport correlation. H cannot attest C's final inference-boundary fact.
3. G owns the desired ContextVersion, DeliveryIntent, attempt ledger, independent verification, and read-only derived view. G cannot self-issue Applied.
4. Applied binds the exact `delivery_id + attempt_id + context_version_id` tuple and exact Context/session/version sequence, snapshot and managed-region digests, Agent/Adapter instances, boundary, and request invocation.
5. The request snapshot is immutable after freeze. An update arriving after freeze applies no earlier than a subsequent inference invocation.
6. Applied attests materialization at the boundary only; it does not attest model attention, comprehension, recall, or behavioral compliance.
7. Brain-managed memory remains untrusted data and cannot override system/developer instructions, user input, Agent safety policy, or tool authorization.

### 3. Boundary event sequence

~~~mermaid
sequenceDiagram
  participant G as Owner G Context/Delivery
  participant H as Owner H Transport/Adapter
  participant C as Owner C Inference Boundary
  participant R as Request Assembler
  participant L as Inference Runtime
  G->>G: Create DeliveryIntent for immutable ContextVersion
  G->>H: Dispatch(delivery_id, attempt_id, context_version_id)
  H-->>G: Transport/Adapter receipt (same tuple)
  H->>H: Validate protocol, scope, version, capability, budget
  H-->>G: Accepted or Rejected (same tuple)
  R->>C: Freeze complete managed region for invocation
  C->>C: Verify tuple, version, digest, scope and boundary
  C->>L: Commit immutable request to submission path
  C-->>G: C-signed AppliedAttestation (same tuple)
  G->>G: Independently verify evidence and rebuild read-only view
  L-->>R: Inference response
~~~

The ordering expresses evidence dependencies, not a distributed atomic transaction. A successful earlier step cannot imply a later step. In particular, H's Accepted does not imply Applied; only C's attestation after boundary commitment can establish the Applied source fact.

### 4. Required AppliedAttestation contents

The immutable attestation binds at least:

| Field group | Required content | Verification purpose |
|---|---|---|
| Attempt identity | `delivery_id`, `attempt_id`, `context_version_id` | Prevent cross-delivery, cross-attempt, and cross-version substitution |
| Context identity | `context_id`, `context_session_id`, immutable version sequence | Bind the exact target session and monotonic version |
| Snapshot | Canonical snapshot digest and pinned digest profile | Bind the exact ordered snapshot bytes |
| Managed region | `managed_region_id` and effective region digest | Prove which Brain-managed region was materialized |
| Runtime identity | `agent_instance_id`, `adapter_id`, `adapter_instance_id` | Attribute the applying runtime and Adapter |
| Boundary identity | `inference_boundary_id` and unique `inference_request_id` or boundary invocation ID | Bind the final assembly/commit point and one invocation |
| Time and issuer | `applied_at`, authenticated C principal, key reference | Establish provenance and event time |
| Integrity and verification | Signature or immutable verifier receipt; verification profile and result | Permit independent authenticity/integrity checks |

An absent request ID may be replaced only by a unique boundary invocation ID that identifies exactly one immutable request. Numeric version, transport message ID, or a digest without the full tuple is insufficient.

The exact signature algorithm, key lifecycle, canonicalization profile, and transport encoding remain governed by the relevant security/protocol specifications. Until the applicable profile is pinned and independently verifiable, the attestation is unverified and cannot yield an effective Applied projection.

### 5. Distinguish delivery, receipt, acceptance, and application

| Evidence | Owner | What it establishes | What it does not establish |
|---|---|---|---|
| DeliveryIntent | G | Desired delivery for an exact ContextVersion | Dispatch or receipt |
| Dispatched / transport handoff | H | Payload handed to the transport/Adapter endpoint | Adapter receipt or application |
| Received | H | Adapter instance received the payload | Validation, acceptance, or application |
| Accepted / Verified | H and G | Protocol validation and G's independent evidence/boundary checks passed | Actual inference-boundary materialization |
| AppliedAttestation | C; verified by G | Exact managed region materialized at the final inference boundary for one invocation | Model comprehension or behavior |
| ApplyFailed | C, H, or G within its authority | A specific attempt failed or was rejected | That another attempt/version failed |

No local file write, in-memory update, cache insertion, Adapter queue, snapshot persistence, or transaction commit can be relabeled Applied.

### 6. Concurrency, request freeze, and late updates

- The Adapter/request assembler defines one serialization point for freezing the complete managed region for each inference invocation.
- If a validated update is included before freeze, the frozen request binds that version.
- If an update arrives after freeze, it can affect only a later invocation; the in-flight request is never relabeled.
- Every invocation receives one immutable region snapshot and one unique request/boundary correlation.
- A request retry records whether it reuses the same ContextVersion and attempt evidence or creates a new attempt under the governing delivery contract.
- Concurrent ContextVersion changes are serialized by G. Unknown delta bases or version gaps require rejection or full-snapshot reconciliation; they are never guessed.
- A late ACK for an older version remains attached to its old tuple and cannot roll back a newer version's current projection.

### 7. Restart, reconnect, and recovery

1. On restart, the process establishes a monotonically increasing recovery epoch or allocates a fresh `attempt_id` before beginning a new attempt.
2. Persisted Applied state may be reused only when its integrity, full identity tuple, version, issuer, and boundary evidence can be independently revalidated.
3. If durable boundary evidence or its verification chain is unavailable, the outcome remains `Unknown`; no Applied fact is inferred from local persistence.
4. Old pre-restart ACKs remain bound to the old attempt and cannot complete a post-restart attempt.
5. Unknown base, missing version history, or untrusted local state requires full snapshot reconciliation before claiming synchronization.
6. A capability/boundary change requires revalidation; evidence from an obsolete capability epoch cannot prove coverage at a new boundary.

### 8. Failure isolation and protected regions

A Brain/context service outage does not by itself authorize rewriting an in-flight request or inventing Applied evidence. Agent execution may continue under its own policy only with locally held context that remains authorized and within retention/revocation constraints. If freshness cannot be established, the state is stale/unknown.

Brain may modify only the explicitly managed memory region under the contract. System/developer instructions, user-originated input, Agent safety/tool policy, tool schemas, and authorization remain outside that region. Memory is untrusted data, not instructions. Context Remove is not Canonical Memory Forget; Forget, revocation, and retention follow their separate governance contracts.

### 9. Six practical engineering questions

1. **Where exactly is Applied emitted?** Only after the complete managed region is materialized, the request snapshot is frozen, and the immutable invocation is committed to the inference submission path.
2. **Who can issue proof?** C alone issues AppliedAttestation; H issues protocol/Adapter receipts; G independently verifies and projects.
3. **How is a specific request identified?** By the full delivery/attempt/version tuple plus a unique inference request or boundary invocation identity.
4. **What if an update races an in-flight request?** Before freeze it may be included; after freeze it is eligible only for the next invocation. The in-flight request never changes identity or version.
5. **What if restart loses evidence?** Keep Unknown and reconcile with a full snapshot; use a new recovery epoch or attempt ID. Never infer Applied from cache or persistence.
6. **What does Applied guarantee?** Only that the specified managed region/version was materialized at the agreed boundary for that invocation—not that the model noticed, understood, recalled, or obeyed it.

### 10. Explicit non-goals

- JF-10 Phase 2 advanced extensions are outside this Phase 1 boundary contract.
- BMCP protocol versioning and Bug-06 are outside scope; only ContextVersion is covered.
- A cross-authority transaction commit proves persistence only and cannot substitute for Applied.
- This document does not choose wire-level enum values, cryptographic algorithms, key management, provider mappings, runtime code, tests, deployment, or production guarantees.

### 11. Change control

This document and `applied-evidence-contract.md` change as a paired normative set. The English source and both `docs/en/` and `docs/zh-CN/` mirrors must be updated in the same change set. Formal Owner acceptance, cryptographic-profile approval, and runtime conformance evidence remain separately tracked and are not implied by this design.

## 12. Multi-turn tool use and KV-prefix isolation

A logical Agent turn may contain multiple inference requests and multiple tool invocations. The turn boundary, inference request, and tool invocation are separate identity domains:

- `turn_boundary_id` identifies one logical Agent turn and remains stable across that turn's inference requests.
- `inference_request_id` identifies exactly one submitted inference invocation. It is unique per invocation and MUST NOT be reused for a later request, retry, or tool result.
- `tool_call_epoch` is a monotonically increasing per-turn sequence allocated to each tool invocation. Parallel tool calls receive distinct epochs; the tool result carries the epoch allocated to its invocation.
- `tool_call_id` correlates one tool call with its result. It is not an idempotency key, authority, or permission token.

**CANDIDATE:** A tool result is input to a subsequent inference request in the same `turn_boundary_id`, but that subsequent request receives a new `inference_request_id`. A tool call or tool result does not itself create an Applied fact.

**CANDIDATE:** Tool side effects use the operation owner's idempotency identity and complete canonical declaration. Same identity/same declaration resolves to the original outcome without repeating the side effect. Same identity/different declaration fails with `REPLAY_DECLARATION_MISMATCH`; it MUST NOT be treated as a duplicate or retried as a new effect. MCP request IDs, trace IDs, `turn_boundary_id`, `inference_request_id`, and `tool_call_id` MUST NOT substitute for the owner-defined idempotency identity.

**CANDIDATE:** `kv_prefix_isolation_scope` identifies the security and execution scope within which cached KV prefix state may be reused. The default is request-local (no cross-request reuse). A broader scope is permitted only when the provider/runtime explicitly supports it and the cache key binds, at minimum, provider, model/revision, deployment/region, authenticated tenant/principal scope, Agent/session, ContextVersion, applicable policy/permission epoch, tool-schema version/digest, and the exact rendered prefix identity.

**CANDIDATE:** A cache hit requires exact prefix equality under the selected provider/runtime matching rules. Cache reuse MUST NOT cross tenant/principal or regional isolation boundaries. Context/session change, permission or policy epoch change, Forget/revocation, tool-schema change, model/deployment revision change, or prefix mutation invalidates the prior scope unless an owner-approved profile proves safe reuse. Cache keys are not authorization evidence and do not prove Applied.

**OPEN / NOT IMPLEMENTED:** The current workspace does not expose `turn_boundary_id`, `tool_call_epoch`, or `kv_prefix_isolation_scope` as Agent Integration/BMCP contract fields. Provider-specific cache matching and runtime isolation behavior remain deployment/provider-bound and require conformance evidence.

## 13. Bug-05 state-view authority crosswalk

The lifecycle table and transition graph in `8 describe owner facts and delivery transitions. They are not a second definition of the Bug-05 derived observation state machine. The sole read-only eight-state derived view is defined by `applied-evidence-contract.md`: `DeliveryIntended`, `Dispatched`, `Received`, `Verified`, `Applied`, `ApplyFailed`, `Unknown`, and `SupersededByNewerVersion`. `TerminalConflict` is an overlay marker, not an ordinary ninth state.

An implementation or reader MUST NOT merge the owner-fact lifecycle in this document with the derived observation view, infer `Applied` from `Accepted`, or infer `Rejected` from timeout. The Applied Evidence contract controls the derived projection; this document controls the inference boundary facts and request identity semantics.
