---
document_metadata:
  steward: "Architecture Governance"
  domain: agent-integration
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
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
      verification_status: Verified
      last_verified_date: "2026-12-14"
      last_verification_note: "Layer-A convergence update submitted under Issue #3124 (2026-12-09) and §5/§8 delivery lifecycle state-machine alignment under Issue #3144 / AID-2027-1293 (2026-12-14, Pending-Reapproval; historical approved_version preserved); Layer-B external validator/trust sign-off and H36 test gating remain decoupled under parent #1871."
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
    canonical_status: Non-Canonical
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
    source: "07-agent-integration/inference-boundary-model.md"
    en: null
    zh-CN: "docs/zh-CN/07-agent-integration/inference-boundary-model.md"
---

# Inference Boundary Model

- Source: [07-agent-integration/inference-boundary-model.md](../../../07-agent-integration/inference-boundary-model.md)
- Source revision: 22cfbf5b14f16e0537096618e66a4817c52a8894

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

Normative delivery lifecycle states align 1-to-1 with the sole authoritative 10-state Delivery Lifecycle State Machine in `06-memory-context/context-versioning.md` §14.2 (Issue #3144), including terminal `Expired`. The 8-state read-only derived observation view in `07-agent-integration/applied-evidence-contract.md` Bug-05 §4–§5 covers only the applied/observable evidence subset; explicit projection of `Expired` into that derived observation contract is tracked separately and intentionally kept out of this PR's 6-file scope. Each attempt is bound to the complete identity tuple `(delivery_id, attempt_id, context_version_id)` (CV-46).

| State / Marker | Class | Meaning | Evidence |
|---|---|---|---|
| `Prepared` | Non-terminal | G `DeliveryIntent` and immutable target package staged privately; current I/D auth/fence, D dependency registration, and final visibility gate verified before send | Brain delivery record + pre-dispatch I/D auth/fence, D dependency, and visibility gate verification |
| `Dispatched` | Non-terminal | Transport handed artifact to Adapter endpoint (supersedes legacy `Delivered`) | H transport handoff record |
| `Received` | Non-terminal | Adapter confirms artifact receipt | Authenticated Adapter receipt |
| `Accepted` | Non-terminal | Adapter validated scope, version, capability, budget, operations + G independent boundary/evidence validation (maps Bug-05 `Verified`) | Adapter acceptance + G validation |
| `Applied` | Terminal (positive) | Exact target version materialized in managed region at an inference boundary (`coverage = FULL` / `COMPLETE`) | C-issued immutable `AppliedAttestation` + H integrity evidence verified by G |
| `Rejected` | Terminal (failure) | Adapter or boundary declines artifact with typed reason (maps Bug-05 `ApplyFailed`) | Authenticated negative ACK / rejection record |
| `Expired` | Terminal (failure) | Artifact no longer eligible under validity policy before valid Full `Applied` | Brain delivery state with time source & expiry evidence |
| `Superseded` | Terminal (obsolete) | Newer authoritative `ContextVersion`, `ForgetFence`, revocation, or scope/capability change invalidates pending attempt | Brain context/delivery record |
| `Unknown` | Non-terminal uncertainty | Timeout, crash, offline Adapter, lost ACK, or incomplete/unverifiable evidence; fail-closed | Uncertainty record; converges only on verified proof or reconciliation |
| `TerminalConflict` | Read-only fail-closed override | Mutually exclusive terminal facts observed for the same `(delivery_id, attempt_id, context_version_id)` (e.g., `Applied` and `Rejected`) | Preserves all conflicting source facts; freezes output; not a 9th ordinary state |

`Dispatched` is not `Received`; `Received` is not `Accepted`; `Accepted` is not `Applied`; `Unknown` is never inferred as `Applied` or `Rejected`.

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

This section aligns with the sole normative Delivery Lifecycle State Machine in `06-memory-context/context-versioning.md` §14.2 (Issue #3144). Legacy terminology (`Delivered`) is retired in favor of `Dispatched`, and `Unknown` plus read-only `TerminalConflict` are explicit.

~~~mermaid
stateDiagram-v2
  [*] --> Prepared
  Prepared --> Dispatched: pre-dispatch I/D auth/fence, D dep & visibility verified + transport handoff
  Prepared --> Rejected: pre-dispatch validation / policy failure
  Prepared --> Expired: TTL elapsed before dispatch
  Dispatched --> Received: Adapter receipt
  Dispatched --> Rejected: transport / target rejection
  Dispatched --> Expired: TTL elapsed
  Received --> Accepted: validation succeeds
  Received --> Rejected: validation fails
  Received --> Expired: TTL elapsed before acceptance
  Accepted --> Applied: applied at inference boundary
  Accepted --> Rejected: pre-apply condition invalid
  Accepted --> Expired: TTL elapsed before apply
  Prepared --> Superseded: newer version
  Dispatched --> Superseded: newer version
  Received --> Superseded: newer version
  Accepted --> Superseded: newer version before apply
  Prepared --> Unknown: timeout / lost ACK / incomplete evidence
  Dispatched --> Unknown: timeout / lost ACK / incomplete evidence
  Received --> Unknown: timeout / lost ACK / incomplete evidence
  Accepted --> Unknown: timeout / lost ACK / incomplete evidence
  Unknown --> Applied: verified pre-invalidation proof
  Unknown --> Rejected: verified rejection / reconciliation
  Unknown --> Expired: TTL elapsed before valid apply
  Unknown --> Superseded: newer version / ForgetFence
  Rejected --> [*]
  Applied --> [*]
  Expired --> [*]
  Superseded --> [*]
~~~

Terminal delivery states are `Applied`, `Rejected`, `Expired`, and `Superseded`. `Unknown` is non-terminal uncertainty (fail-closed). `TerminalConflict` is a read-only fail-closed override overlaid when mutually exclusive terminal facts exist for the same `(delivery_id, attempt_id, context_version_id)`; it is never resolved by arrival order, LWW, or silent overwrite and freezes the attempt until explicit audit and retry with a fresh `attempt_id`. Per CV-46, a retry may reuse `DeliveryId` only with a distinct `DeliveryAttemptId`.

Transitions:
- `Prepared` to `Dispatched`: G privately stages `DeliveryIntent` and immutable target package, verifies current I/D authorization and fence, D dependency registration, and final visibility gate before send, and transport confirms handoff (supersedes legacy `Delivered`).
- `Prepared` / `Dispatched` to `Rejected`: pre-dispatch policy/validation failure or transport/target rejection before receipt.
- `Dispatched` to `Received`: authenticated Adapter receipt bound to `(delivery_id, attempt_id, context_version_id)`.
- `Received` to `Accepted`: scope/schema/capability/base/budget validation and G independent boundary validation pass.
- `Received` to `Rejected`: validation fails.
- `Accepted` to `Applied`: exact target version is materialized at an inference boundary with independently verified `AppliedAttestation` (`coverage = FULL` / `COMPLETE`).
- `Accepted` to `Rejected`: pre-application condition becomes invalid.
- Pending state (`Prepared`/`Dispatched`/`Received`/`Accepted`) to `Superseded`: newer authoritative version, `ForgetFence`, or revocation invalidates artifact.
- Pending state to `Expired`: validity policy elapses before valid Full `Applied`.
- Pending state to `Unknown`: timeout, crash, offline Adapter, lost ACK, or incomplete/unverifiable evidence.
- `Unknown` to terminal: converges to `Applied` only on authenticated, causally ordered proof before invalidation; otherwise `Rejected`, `Expired`, or `Superseded` after reconciliation.

Timeout is `Unknown`, never `Applied` or `Rejected`. A late `Applied` for a superseded version is historical evidence only and MUST NOT roll desired head backward or overwrite a newer attempt's state (CV-47).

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
Status: PENDING-REAPPROVAL Layer-A semantic boundary update (Issue #3124, 2026-12-09; Non-Canonical docs/en/ mirror inheriting Normative status per DM-12; prior baseline `Under-Review` with historical `approved_version` pin preserved per frontmatter, current Layer-A additions in `Pending-Reapproval` / `Not-Applicable-To-Current-Version` awaiting formal approval); downstream runtime implementation mapping and Layer-B acceptance (#1871) proceed separately.  
Owner: C — inference-boundary truth; H — Adapter/transport evidence; G — ContextVersion and read-only projection.  
Normative companion: [Cross-Owner Applied Evidence Contract](applied-evidence-contract.md). Bilingual mirrors: [English](inference-boundary-model.md) and [简体中文](../../zh-CN/07-agent-integration/inference-boundary-model.md).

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

<!-- BEGIN:ISSUE-3124-C2-INFERENCE-BOUNDARY -->
## Inference Boundary Layer-A Convergence Mirror (Issue #3124)

> Note: This file is the `Non-Canonical` English mirror under `docs/en/`. Normative authority rests with the `Canonical` root source (`07-agent-integration/inference-boundary-model.md`).

- **Lifecycle Status**: Layer-A architectural convergence is complete (`verification_status: Verified`). Per Issue `#3124`, frontmatter `decision_status` has exited `Under-Review` to `Draft` while preserving the historical `approved_version` pin; no Owner ratification is fabricated. The Issue `#3124` Layer-A additions remain `Pending-Reapproval` (`Not-Applicable-To-Current-Version`) pending formal Layer-B Owner ratification under `#1871`, the sole path to transition `decision_status` to `Approved`.
- **Causal Position (`F8 Inference / Working-Set Binding`)**: Bound by `F1 < F3 < F4 < F8`. Inference context assembly MUST NOT consume pre-fence snapshots or unverified deltas.
- **Auth-First & Telemetry Isolation**:
  - On `AUTH_FAILED` (initial or mid-stream auth loss), inference working-set buffers are purged immediately with zero buffered emission (`AUTH_FAILED -> CLOSED`).
  - `F9 Telemetry` runs concurrently (`F9 || {F3..F8}`) with sanitized metadata only and MUST NEVER leak forgotten payloads or unauthenticated context across the `F3` fence.
- **Layer-B Separation**: External validator/trust sign-off and H36 test gating remain decoupled in parent `#1871` (`GOVERNANCE-BLOCKED`).
<!-- END:ISSUE-3124-C2-INFERENCE-BOUNDARY -->
