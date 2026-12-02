---
document_metadata:
  domain: agent-integration
  role: design-specification
  steward: USER-PRINCIPAL-DELEGATED
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "Owner stage/degradation direction, 2026-12-01"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Candidate proposal; the currentness module exists on a branch, not on main."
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
    canonical_scope: "Delivery replay disposition and ForgetFence currentness carrier"
    canonical_scope_id: null
    canonical_scope_keywords:
      - replay-disposition
      - forget-fence
      - currentness
      - applied-evidence
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

## 1. Scope and non-claims

- **CANDIDATE:** This document proposes delivery replay disposition, delivery-side ForgetFence currentness carriage, and stage-transition evidence requirements.
- **CANDIDATE:** It is Informative design material, not an adopted normative contract, implementation declaration, or approval record.
- **CANDIDATE:** It does not redefine ownership, schemas, or field semantics established by existing authoritative contracts.
- **CANDIDATE:** Stage definitions, CapabilityTier, ContextTier, cache degradation, eviction costs, and recall behavior remain governed by `context-staging-and-cache-policy.md`; this document addresses only their related evidence requirements.

## 2. Duplicate submission and replay disposition

| Condition | Classification | Required disposition |
|---|---|---|
| Same idempotency identity + same declaration | Idempotent replay | Return the original result; create no new logical operation and report no error. |
| Same idempotency identity + different declaration | Idempotency identity conflict | Explicitly reject; preserve evidence for both declarations; never silently overwrite. |
| Different idempotency identities + same correlation ID | Correlation ID reuse | A correlation ID is not an idempotency key; process as two distinct operations or reject under H rules. |
| Same idempotency identity but H specifies receipt disposition | Receipt | Return a DUPLICATE-class receipt without producing a second side effect. |

1. **CANDIDATE:** Normal replay is receipt disposition, using the DUPLICATE-class receipt state defined by H. It is not a protocol-level error. Protocol errors are reserved for irreconcilable conflicts, such as the same correlation ID being bound to different declarations.
2. **CANDIDATE:** Idempotency identity is an owner-defined multidimensional namespace. On the H side, its dimensions are authority, tenant/scope, operation kind, key profile, and key. Agent and Session are request and authorization attributes, not implicit namespace dimensions.
3. **CANDIDATE:** A correlation ID exists only to associate a response or receipt with its request. It MUST NOT serve as an idempotency key.

## 3. Delivery-side ForgetFence currentness carrier

**CANDIDATE:** The delivery/application boundary MUST be able to carry references to the applicable D-owned ForgetFence currentness evidence in both the delivery payload and the resulting Applied evidence. The required references are:

- `forget_fence_currentness_proof_ref`
- `forget_fence_currentness_proof_digest`
- `forget_fence_namespace_ref`
- `forget_fence_generation_high_water`

**CANDIDATE:** These are references to D-owned evidence and fields. This contract does not copy, redefine, or assume ownership of their field definitions.

**CANDIDATE:** Before a delivery payload may be treated as current and applied, the consumer MUST establish that the referenced currentness evidence is present, resolvable, and current for the applicable operation, namespace, target set, and generation.

**CANDIDATE:** Missing, stale, rejected, expired, or unavailable currentness evidence MUST fail closed. The affected payload and Applied evidence MUST NOT authorize current delivery or application. The consumer MUST NOT silently fall back to a previous snapshot, a last-known-good snapshot, cached Fence state, or any other stale snapshot.

**CANDIDATE — current crate status:** `crates/agent-integration` does not currently carry these four ForgetFence currentness references in its delivery payload or Applied evidence. This paragraph records a candidate contract obligation, not an existing crate capability.

**CANDIDATE — closure-condition reference:** Consumer-side obligations are mapped to `06-memory-context/phase-3.8.23-g-1.2.17-forget-fence-currentness-consumer-convergence.md` §1.3, conditions 1–8:

1. Explicit `forget_fence_currentness_proof` input, or explicitly named equivalent, in the consumer construction path.
2. Explicit snapshot-carried references for the proof, proof digest, namespace, and generation high-water.
3. Binding `evidence.fence_generation` to the proof generation.
4. Binding `evidence.target_set_digest` to the proof target-set digest without substituting `lineage_manifest_digest`.
5. An identifiable ordered consumer-side verification sequence.
6. Independently identifiable generation-format and generation-versus-high-water predicates.
7. At least one negative validation test or executable contract check.
8. An observable fail-closed outcome, with no silent fallback to a previous snapshot.

**CANDIDATE:** The referenced #2022 document is on `main` as `Draft / Unverified / Non-Canonical`. Its §1.3 conditions are candidate consumer-closure criteria, not an adopted, approved, or satisfied contract.

## 4. What the current crate does and does not do

- **CANDIDATE:** The branch `feat/agent-integration-h-replay-alignment`, at HEAD `44a221ff46`, contains `crates/agent-integration/src/currentness.rs`. Its public surface includes:
  - `FENCE_REF_MAX_LEN: usize = 128`
  - `EVIDENCE_REF_MAX_LEN: usize = 256`
  - `FenceGeneration(u64)`, a monotonic generation value with `Display`.
  - `FenceRef`, carrying `authority_ref`, `scope_ref`, and `generation`.
  - `CurrentnessWitness`, carrying `fence`, `observed_at_generation`, and `evidence_ref`.
  - `CurrentnessVerdict::{Current, Stale { observed, current }, Unknown}`.
  - `require_current(witness: &CurrentnessWitness, current: &FenceRef) -> Result<(), AdapterError>`.
- **CANDIDATE:** `AdapterError` also contains `InvalidCurrentnessWitness { field, reason }` and `ForgetFenceNotCurrent { observed_generation, current_generation }`.
- **CANDIDATE:** The three-valued comparison semantics are:
  - Different `authority_ref` or `scope_ref` produces `Unknown`, not `Stale`.
  - Equal generations produce `Current`.
  - An observed generation lower than the current generation produces `Stale`.
  - An observed generation higher than the current generation produces `Unknown`.
  - `require_current` returns `Err` for both `Stale` and `Unknown`; only `Current` satisfies the requirement.
- **CANDIDATE:** This module provides generation comparison and witness validation. It does not carry the four delivery-side references specified in §3 and does not provide their persistence.
- **CANDIDATE:** The existence of these types on the named branch MUST NOT be interpreted as completion of the delivery/application currentness carrier obligation or as a capability available on `main`.
- **CANDIDATE:** `crates/agent-integration/tests/authoritative_forget_delivery_revocation.rs` on `main` exercises stale detection and post-forget revocation through `context_version` jumps and rollback. Its comparison concerns `context_version` algebra, not ForgetFence generation algebra.
- **CANDIDATE:** `context_version` revocation evidence MUST NOT be substituted for ForgetFence currentness evidence. The two mechanisms have distinct generation domains, evidence requirements, and verification responsibilities.

## 5. Stage-transition evidence

- **CANDIDATE:** A stage-transition evidence record MUST include at least: `entry_id`, `from_stage`, `to_stage`, the triggering signal, `policy_tier`, before/after `content_hash`, the post-transition `context_version`, a `loss_or_omission` declaration, and an idempotency key.
- **CANDIDATE:** Stage 3 exit means removal from the active projection, represented by `removed` plus a tombstone. It is not Forget. The canonical memory and its evidence remain in the memory store and are not altered by this transition.
- **CANDIDATE:** The current `memory-context` crate does not implement this stage-transition evidence surface. This section defines a candidate obligation, not an implementation claim.
- **CANDIDATE:** A stage-transition record is one kind of operation record and MUST be represented in `ContextSnapshot.operation_records`, associated with the resulting `context_version`.
- **CANDIDATE:** Stage 0–3 definitions, Cache Policy Tiers, degradation behavior, eviction costs, and recall behavior remain in [`context-staging-and-cache-policy.md`](context-staging-and-cache-policy.md). This document adds evidence requirements without duplicating or replacing that policy.

## 6. Relationship to the approved applied-evidence contract

- **CANDIDATE:** `applied-evidence-contract.md` is an Approved / Normative document with a content-hash approval pin. Its approved body is governed by its existing approval evidence and hash.
- **CANDIDATE:** This document is a separate Draft / Informative / Non-Canonical candidate proposal. It does not modify, extend in place, or recalculate the approved document's content-hash pin.
- **CANDIDATE:** This document does not restate, replace, or redefine the field definitions, ownership boundaries, or normative requirements of `applied-evidence-contract.md`.
- **CANDIDATE:** If any statement in this proposal conflicts with the approved applied-evidence contract, the approved contract takes precedence. This proposal MUST NOT be used to weaken, override, or silently amend its requirements.
- **CANDIDATE:** Any future normative adoption requires a separate decision and the applicable approval process. Inclusion here does not confer approval.

## 7. Decision status

- **OPEN:** Delivery-side carriage of all four ForgetFence currentness references remains a candidate contract obligation.
- **OPEN:** Consumer-side resolution, generation binding, ordered verification, negative validation, and fail-closed behavior remain subject to the closure criteria in §3.
- **OPEN:** Replay disposition and idempotency namespace semantics remain candidate proposals requiring the applicable owner decision.
- **OPEN:** Stage-transition evidence remains a candidate obligation pending its own implementation and contract decisions.
- **TO_VALIDATE:** The branch-local currentness API and its documented three-valued semantics require independent review before any claim of broader capability or normative adoption.
- **CANDIDATE:** This document remains `Draft / Unverified / Non-Canonical / Informative` and has no approval applicability to the current version.
