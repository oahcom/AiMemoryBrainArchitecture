---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Implementation Task: Delivery-Side ForgetFence Currentness

Work item: AID-2026-823
Repository: oahcom/AiMemoryBrainArchitecture
Branch: feat/agent-integration-h-replay-alignment
Base commit: d448fd6f657c70e6748870745848e81989e65983

## Objective

Implement deterministic, fail-closed ForgetFence currentness
evaluation in the agent-integration delivery-side Rust API.

The implementation must establish whether a delivery-side
ForgetFence witness is current relative to an authoritative
generation, without treating stale, future, or unverifiable
evidence as current.

## Implementation constraints

1. Use Rust standard library only. Do not introduce dependencies.
2. Evaluation must be deterministic and side-effect free.
3. No filesystem, network, database, or other I/O.
4. Do not change existing DeliveryPayload semantics or layout.
5. Do not add currentness fields to DeliveryPayload or
   AppliedAttestation.
6. Extend AdapterError only by appending new variants.
7. Keep currentness evaluation separate from wire encoding,
   transport, authentication, and persistence.
8. Validate fence and evidence references before accepting
   a witness. Reject empty, oversized, or control-character
   references.
9. Enforce FENCE_REF_MAX_LEN = 128 and
   EVIDENCE_REF_MAX_LEN = 256.
10. Preserve fail-closed behavior for unverifiable evidence.

## Required public API

Provide:
- FenceGeneration
- FenceRef
- CurrentnessWitness
- CurrentnessVerdict:
  - Current
  - Stale
  - Unknown
- require_current
- FENCE_REF_MAX_LEN
- EVIDENCE_REF_MAX_LEN

Expose the currentness module through lib.rs.

Add AdapterError variants:
- InvalidCurrentnessWitness
- ForgetFenceNotCurrent

## Required evaluation semantics

1. Authority mismatch returns Unknown.
2. Scope mismatch returns Unknown.
3. Equal generations return Current.
4. A witness generation behind the authoritative
   generation returns Stale.
5. A witness generation ahead of the authoritative
   generation returns Unknown.
6. require_current accepts Current only.
7. require_current returns Err for both Stale and Unknown.

## Required acceptance test points

Cover:
- Current, Stale, and Unknown three-valued outcomes.
- Authority mismatch fails closed as Unknown.
- Scope mismatch fails closed as Unknown.
- Future-generation witnesses return Unknown.
- require_current rejects Stale.
- require_current rejects Unknown.
- Empty references are rejected.
- Overlength references are rejected.
- Control characters are rejected.
- Valid witnesses produce deterministic results.

Add integration tests for the public API.

## Non-goals

Do not implement:
- Wire encoding.
- Transport integration.
- Authentication.
- Persistence.
- DeliveryPayload currentness fields.
- AppliedAttestation currentness fields.

Do not mix unrelated negotiation replay work into
this work item's scope.

Deliver a deterministic, std-only implementation with
focused unit and integration coverage.
