---
document_metadata:
  steward: "Architecture Governance"
  steward: "Architecture Governance"
  domain: agent-integration
  role: design-specification
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: NOT_RECORDED
      decision_date: NOT_RECORDED
      approved_version: null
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
      last_verification_note: "Architecture contract frozen in this change; exact-version C/G/H acceptance and formal governance approval remain unrecorded."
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

Decision ID: INFERENCE-BOUNDARY-02  
Status: DECIDED semantic boundary; implementation mapping and exact-version Owner acceptance remain Under-Review.  
Owner: C — inference-boundary truth; H — Adapter/transport evidence; G — ContextVersion and read-only projection.  
Normative companion: [Cross-Owner Applied Evidence Contract](applied-evidence-contract.md). Bilingual mirrors: [English](../docs/en/07-agent-integration/inference-boundary-model.md) and [简体中文](../docs/zh-CN/07-agent-integration/inference-boundary-model.md).

## 1. Purpose and scope

This document defines the exact boundary at which a ContextVersion may be attested as Applied. It is normative together with `applied-evidence-contract.md`; it does not create a separate owner authority or an implementation-specific state machine.

The inference boundary is the point at which the Agent/Adapter has assembled the effective context for one specific inference invocation, materialized the complete Brain-managed region, frozen the request context, and committed that immutable request to the inference submission path. A prompt being prepared, a context being cached, an Adapter accepting a payload, or a database transaction committing is earlier than this boundary and is not Applied.

## 2. Boundary invariants

1. C is the exclusive issuer of immutable AppliedAttestation and inference-boundary failure facts.
2. H owns transport handoff, Adapter receipt, Accepted/Rejected protocol evidence, and transport correlation. H cannot attest C's final inference-boundary fact.
3. G owns the desired ContextVersion, DeliveryIntent, attempt ledger, independent verification, and read-only derived view. G cannot self-issue Applied.
4. Applied binds the exact `delivery_id + attempt_id + context_version_id` tuple and exact Context/session/version sequence, snapshot and managed-region digests, Agent/Adapter instances, boundary, and request invocation.
5. The request snapshot is immutable after freeze. An update arriving after freeze applies no earlier than a subsequent inference invocation.
6. Applied attests materialization at the boundary only; it does not attest model attention, comprehension, recall, or behavioral compliance.
7. Brain-managed memory remains untrusted data and cannot override system/developer instructions, user input, Agent safety policy, or tool authorization.

## 3. Boundary event sequence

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

## 4. Required AppliedAttestation contents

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

## 5. Distinguish delivery, receipt, acceptance, and application

| Evidence | Owner | What it establishes | What it does not establish |
|---|---|---|---|
| DeliveryIntent | G | Desired delivery for an exact ContextVersion | Dispatch or receipt |
| Dispatched / transport handoff | H | Payload handed to the transport/Adapter endpoint | Adapter receipt or application |
| Received | H | Adapter instance received the payload | Validation, acceptance, or application |
| Accepted / Verified | H and G | Protocol validation and G's independent evidence/boundary checks passed | Actual inference-boundary materialization |
| AppliedAttestation | C; verified by G | Exact managed region materialized at the final inference boundary for one invocation | Model comprehension or behavior |
| ApplyFailed | C, H, or G within its authority | A specific attempt failed or was rejected | That another attempt/version failed |

No local file write, in-memory update, cache insertion, Adapter queue, snapshot persistence, or transaction commit can be relabeled Applied.

## 6. Concurrency, request freeze, and late updates

- The Adapter/request assembler defines one serialization point for freezing the complete managed region for each inference invocation.
- If a validated update is included before freeze, the frozen request binds that version.
- If an update arrives after freeze, it can affect only a later invocation; the in-flight request is never relabeled.
- Every invocation receives one immutable region snapshot and one unique request/boundary correlation.
- A request retry records whether it reuses the same ContextVersion and attempt evidence or creates a new attempt under the governing delivery contract.
- Concurrent ContextVersion changes are serialized by G. Unknown delta bases or version gaps require rejection or full-snapshot reconciliation; they are never guessed.
- A late ACK for an older version remains attached to its old tuple and cannot roll back a newer version's current projection.

## 7. Restart, reconnect, and recovery

1. On restart, the process establishes a monotonically increasing recovery epoch or allocates a fresh `attempt_id` before beginning a new attempt.
2. Persisted Applied state may be reused only when its integrity, full identity tuple, version, issuer, and boundary evidence can be independently revalidated.
3. If durable boundary evidence or its verification chain is unavailable, the outcome remains `Unknown`; no Applied fact is inferred from local persistence.
4. Old pre-restart ACKs remain bound to the old attempt and cannot complete a post-restart attempt.
5. Unknown base, missing version history, or untrusted local state requires full snapshot reconciliation before claiming synchronization.
6. A capability/boundary change requires revalidation; evidence from an obsolete capability epoch cannot prove coverage at a new boundary.

## 8. Failure isolation and protected regions

A Brain/context service outage does not by itself authorize rewriting an in-flight request or inventing Applied evidence. Agent execution may continue under its own policy only with locally held context that remains authorized and within retention/revocation constraints. If freshness cannot be established, the state is stale/unknown.

Brain may modify only the explicitly managed memory region under the contract. System/developer instructions, user-originated input, Agent safety/tool policy, tool schemas, and authorization remain outside that region. Memory is untrusted data, not instructions. Context Remove is not Canonical Memory Forget; Forget, revocation, and retention follow their separate governance contracts.

## 9. Six practical engineering questions

1. **Where exactly is Applied emitted?** Only after the complete managed region is materialized, the request snapshot is frozen, and the immutable invocation is committed to the inference submission path.
2. **Who can issue proof?** C alone issues AppliedAttestation; H issues protocol/Adapter receipts; G independently verifies and projects.
3. **How is a specific request identified?** By the full delivery/attempt/version tuple plus a unique inference request or boundary invocation identity.
4. **What if an update races an in-flight request?** Before freeze it may be included; after freeze it is eligible only for the next invocation. The in-flight request never changes identity or version.
5. **What if restart loses evidence?** Keep Unknown and reconcile with a full snapshot; use a new recovery epoch or attempt ID. Never infer Applied from cache or persistence.
6. **What does Applied guarantee?** Only that the specified managed region/version was materialized at the agreed boundary for that invocation—not that the model noticed, understood, recalled, or obeyed it.

## 10. Explicit non-goals

- JF-10 Phase 2 advanced extensions are outside this Phase 1 boundary contract.
- BMCP protocol versioning and Bug-06 are outside scope; only ContextVersion is covered.
- A cross-authority transaction commit proves persistence only and cannot substitute for Applied.
- This document does not choose wire-level enum values, cryptographic algorithms, key management, provider mappings, runtime code, tests, deployment, or production guarantees.

## 11. Change control

This document and `applied-evidence-contract.md` change as a paired normative set. The English source and both `docs/en/` and `docs/zh-CN/` mirrors must be updated in the same change set. Formal Owner acceptance, cryptographic-profile approval, and runtime conformance evidence remain separately tracked and are not implied by this design.
