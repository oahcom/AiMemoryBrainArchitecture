---
document_metadata:
  domain: "agent-integration"
  role: "design-specification"
  steward: "USER-PRINCIPAL-DELEGATED"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: "USER-PRINCIPAL-DELEGATED"
      decision_date: "2026-12-02"
      approved_version:
        scheme: "content-hash"
        value: "ccbb8a24de73572a5e6119109a902d02b9196e85ce304b5892f5848120d310fe"
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Historical Owner direction, 2026-12-01"
        - "Historical C/G/H design-direction approval, 2026-12-02; current revision requires re-review"
        - "Historical content-hash retained for provenance; not approval of this revision"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Current revision is an informative candidate; replay, carrier, and end-to-end consumer behavior are not established by this document."
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Non-Canonical"
    canonical_scope: "Delivery replay disposition and ForgetFence currentness carrier"
    canonical_scope_id: null
    canonical_scope_keywords:
      - "replay-disposition"
      - "forget-fence"
      - "currentness"
      - "applied-evidence"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Informative"
---

# Delivery Replay and Currentness Contract

## 1. Scope, status, and authority

- **CANDIDATE:** This document describes replay disposition, delivery-side ForgetFence currentness carriage, and Stage-transition evidence.
- **CANDIDATE:** It is Draft / Informative / Non-Canonical. It is not an adopted wire contract, implementation declaration, or approval record.
- **CANDIDATE:** `usage_status: Active` permits reference and review only; it does not imply approval, normative force, implementation, or current-version applicability.
- **CANDIDATE:** Owner authority remains unchanged: H owns protocol receipts and wire semantics; D owns ForgetFence evidence; G owns Context and delivery projection; C owns final inference-boundary Applied facts.
- **CANDIDATE:** Stage, CapabilityTier, ContextTier, and cache economics remain defined by their respective authoritative documents. This document does not redefine them.

## 2. Replay identity and canonical declaration

A retry MUST be classified by the owner-defined idempotency identity and the complete canonical declaration before any side effect is repeated.

| Identity | Declaration | Required disposition |
|---|---|---|
| Same | Same | Return the original outcome as `DUPLICATE`; do not create a second logical operation or repeat its side effect. |
| Same | Different | Reject with `REPLAY_DECLARATION_MISMATCH`; preserve both declarations and do not execute the conflicting operation. |
| Different | Same correlation ID | Treat as distinct operations unless an independently approved H rule says otherwise. |

- **CANDIDATE:** The identity tuple is `(authority, tenant/scope, operation_kind, key_profile, key)`. All five dimensions participate. Agent, Session, correlation ID, and tool-call ID are not implicit identity dimensions.
- **CANDIDATE:** The canonical declaration contains every effect-determining field, including operation kind, authority, tenant/scope, target-set binding, and canonical payload/parameters. Transport-only and receipt-only metadata do not participate unless an approved owner contract explicitly makes them effect-determining.
- **CANDIDATE:** Equality means exact equality of the complete owner-defined canonical declaration, not similarity of intent or equality of selected fields.
- **CANDIDATE:** Same identity plus same declaration resolves to the original operation and result. It MUST NOT repeat a write, tool action, or other side effect.
- **CANDIDATE:** Same identity plus a different declaration is a conflict. `REPLAY_DECLARATION_MISMATCH` is the proposed typed failure; it MUST NOT be converted to `DUPLICATE`, success, or a retry of the conflicting effect.
- **OPEN / UNVERIFIED:** The exact canonical serialization, schema version, field encoding, digest algorithm, receipt result-reference shape, and retention rules remain H/operation-owner decisions. This document does not invent wire fields or claim an accepted H schema.

## 3. Delivery-side ForgetFence currentness

The proposed delivery/application carrier references four D-owned values:

- `forget_fence_currentness_proof_ref`
- `forget_fence_currentness_proof_digest`
- `forget_fence_namespace_ref`
- `forget_fence_generation_high_water`

- **CANDIDATE:** These are references to D-owned evidence. This document neither defines their schema nor transfers issuance, mutation, or verification authority to C, G, or H.
- **CANDIDATE:** The operation's target set MUST be bound to the proof's exact target set. `lineage_manifest_digest` is not a substitute for a target-set digest.
- **CANDIDATE:** Missing, stale, rejected, expired, unresolvable, mismatched, or unavailable currentness evidence MUST fail closed. Previous snapshots, last-known-good snapshots, and cached Fence state MUST NOT silently substitute for current evidence.
- **OPEN / UNVERIFIED:** The four-field carrier, persistence, proof resolution, target identifier canonicalization, target-set digest profile, and ordered end-to-end consumer verification are not established as implemented. D must define the authoritative proof schema and applicable generation semantics.

## 4. Applied state authority and replay projection

- **DECIDED:** `applied-evidence-contract.md` is the authority for the Bug-05 read-only eight-state derived observation view: `DeliveryIntended`, `Dispatched`, `Received`, `Verified`, `Applied`, `ApplyFailed`, `Unknown`, and `SupersededByNewerVersion`.
- **DECIDED:** `TerminalConflict` is an overlay/conflict marker, not a ninth ordinary lifecycle state.
- **CANDIDATE:** This document describes owner facts and replay dispositions; it MUST NOT create a competing eight-state machine or reinterpret the Applied Evidence projection.
- **CANDIDATE:** `Delivered`, `Received`, `Accepted`, local persistence, transport ACK, duplicate receipt, and successful replay are not Applied. Only a valid C-issued final-boundary attestation, independently verified under the Applied Evidence contract, can support the G Applied projection.
- **CANDIDATE:** Timeout or lost ACK remains `Unknown`/pending until reconciliation. It is neither Applied nor an inferred rejection.

## 5. Stage-transition evidence boundary

- **CANDIDATE:** A Stage-transition record should bind `entry_id`, `from_stage`, `to_stage`, triggering `signal`, `transition_reason`, `policy_tier`, before/after `content_hash`, predecessor/resulting `context_version`, explicit `loss_or_omission`, and an owner-scoped idempotency identity.
- **CANDIDATE:** `signal` records the observed trigger; `transition_reason` records the policy interpretation. They are separate fields.
- **CANDIDATE:** `loss_or_omission` must explicitly state no-loss, loss, omission, truncation, or relocation. Missing or malformed declaration is not equivalent to no loss.
- **CANDIDATE:** A transition publication must atomically bind the resulting ContextSnapshot, its operation record, and the resulting `context_version`. Failed or conflicting publication must not expose a partial transition.
- **CANDIDATE:** Stage 3 `removed` plus tombstone is only a candidate active-projection representation. It is not Forget, canonical deletion, or proof of physical erasure.
- **OPEN / UNVERIFIED:** Signal/reason vocabularies, loss schema, commit/CAS boundary, version advancement, crash recovery, and Stage-transition idempotency encoding/retention require owner definition and implementation verification.

## 6. Implementation reality and non-claims

- **VERIFIED SOURCE FACT:** The current workspace contains local generation comparison and witness-validation code, but the four-field delivery carrier and complete consumer verification path are not established by that code.
- **VERIFIED SOURCE FACT:** The current `agent-integration` negotiation implementation exposes Tier 1–3 only; the rejection/effective-tier mismatch is documented in `adapter-capability-tiers.md`.
- **VERIFIED SOURCE FACT:** The current workspace has no `turn_boundary_id`, `tool_call_epoch`, or `kv_prefix_isolation_scope` implementation fields in the searched Agent Integration/BMCP source paths.
- **CANDIDATE:** These are architecture requirements and implementation gaps, not claims that production behavior already conforms.
- **BOUNDARY:** The repository is architecture-only. Rust implementation fixes and regression tests are tracked downstream in `oahcom/AiMemoryBrain#24`; this document does not authorize `crates/**` changes.

## 7. Decision status and acceptance limits

- **OPEN:** H receipt provenance, exact schema/version, duplicate result-reference behavior, and canonical declaration encoding.
- **OPEN:** D proof schema, four-field carrier, persistence, target-set binding, and end-to-end currentness verification.
- **OPEN:** Stage-transition record schema, atomic commit protocol, version advancement, and idempotency rules.
- **OPEN:** Multi-turn/tool-use and KV cache isolation details are specified in `inference-boundary-model.md`; runtime implementation remains NOT IMPLEMENTED.
- **CANDIDATE:** This document remains Draft / Unverified / Non-Canonical / Informative and has no approval applicability to the current version.
- **ACCEPTANCE LIMIT:** Issue #3325 §6 item 2 and §7 Gate 2 contain no acceptance text. They remain unspecified; no criterion or pass result is inferred here.
