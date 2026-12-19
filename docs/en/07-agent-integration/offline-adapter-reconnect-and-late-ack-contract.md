---
document_metadata:
  steward: "Architecture Governance"
  domain: agent-integration
  role: design-specification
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
        - "Issue #3224 — architecture contract requirements"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Candidate architecture contract; no implementation, Owner approval, exact-head CI, or production conformance is asserted."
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
    canonical_scope: "G offline Adapter reconnect isolation, late-ACK ordering and durable quarantine"
    canonical_scope_id: null
    canonical_scope_keywords:
      - "offline-reconnect"
      - "late-ack"
      - "quarantine"
      - "reconciliation"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "07-agent-integration/offline-adapter-reconnect-and-late-ack-contract.md"
    en: null
    zh-CN: "docs/zh-CN/07-agent-integration/offline-adapter-reconnect-and-late-ack-contract.md"
---
# Offline Adapter Reconnect Isolation and Late-ACK Contract

- Source: [Normative source specification](../../../07-agent-integration/offline-adapter-reconnect-and-late-ack-contract.md)
- Source revision: a2c852c71b657855e2cb81a7e9b81ac773468e43

- Document ID: G-OFFLINE-RECONNECT-001; version 0.1.0.
- Status: **Draft / Candidate / Informative / Non-Canonical**. Proposed architecture constraints only; no Owner approval, implementation claim or wire-schema freeze is asserted.
- Ownership: G owns Context delivery/reconciliation projection; H owns Adapter protocol, transport attempts and offline reconnect; D owns ForgetOperation/Fence truth; I owns authorization and revocation truth.
- Related: Issue #3224; #3223 (D/I currentness and error-mapping SSOT); #3116 (candidate Wire Code set, pending normative ratification in Issue #3116).

## 1. Scope and authority

This document defines the G-side reconnect state machine, durable quarantine, late-ACK ordering and negative acceptance matrix. It does not define Rust implementation, storage schema, cryptographic algorithms, transport encoding or production behavior.

- D alone issues and advances ForgetFence generations and currentness proofs. G/H consume D evidence; neither may create, clear, roll back or substitute a Fence.
- I alone decides current authorization, issuer/key trust, revocation and PermissionEpoch. Cached or historical ALLOW is not current authorization.
- G alone owns ContextVersion, DeliveryIntent/Delivery projection and Applied decisions. A transport ACK, H receipt, reconnect success or H Reconciliation Attestation is never G Applied.
- H owns Adapter-local reconnect protocol and H Reconciliation Attestation. H evidence cannot manufacture G, D or I facts.
- The existing C/G Applied Evidence contract remains authoritative for AppliedAttestation fields, attempt identity and G Applied semantics. This document does not extend or replace it.

## 2. Observable reconnect state machine

The only successful path is:

**Active → Disconnected/Unknown → QuarantinedOnReconnect → VerifyingD → VerifyingI → VerifyingG → Reconciling → Attesting → Active**

BLOCKED is an isolation terminal state until the explicit administrative recovery in §4. No transition may skip, merge, reorder or bypass a verification stage.

| State | Entry condition | Required action / exit condition |
|---|---|---|
| Active | Valid current H Reconciliation Attestation accepted and final D CAS passed. | Serve only under current D/I/G authorities; disconnect or uncertainty moves to Disconnected/Unknown. |
| Disconnected/Unknown | Transport disconnect, lost session, uncertain delivery/ACK outcome or continuity cannot be established. | Persist disconnect epoch and uncertainty; reconnect always enters quarantine. |
| QuarantinedOnReconnect | Reconnect, restart recovery, stale attestation, D/I/G rejection or failed CAS. | Fence-out delivery, application and replay disclosure; begin at VerifyingD only. |
| VerifyingD | Quarantined reconnect begins. | Resolve and validate D-owned Fence proof, canonical `fence_scope_key` (from `ForgetFenceCursor = (fence_scope_key, forget_operation_id, fence_generation, target_set_digest)`), namespace, target applicability, generation and currentness; reject missing cursor fields or cross-scope mismatch; success advances to I. |
| VerifyingI | D verification succeeded. | Obtain current I authorization, issuer/key status and PermissionEpoch; success advances to G. |
| VerifyingG | I verification succeeded. | Verify G delivery identity, exact ContextVersion/DeliveryAttempt and immutable AppliedAttestation when Applied is claimed; success advances to reconciliation. |
| Reconciling | D, I and G checks succeeded. | Reconcile pending delivery and ACK evidence without changing owner truth; perform an authoritative D high-water pre-commit checkpoint read before exit (not a CAS; final atomic conditional commit occurs at Attesting). |
| Attesting | Reconciliation completed and the Reconciling authoritative D high-water pre-commit checkpoint read passed. | Execute the sole mandatory atomic conditional-commit CAS and durable H Reconciliation Attestation commit through the `#3223` sole cross-process linearization authority (monotonic `fencing_token` + five-domain lock order `D4 -> D1 -> D2 -> D3 -> D5`) with atomic conditional predicate `(fence_scope_key, fence_generation, fencing_token)` bound to the exact canonical `fence_scope_key` (plain read-then-write or process-local locking is prohibited); only authoritative commit confirmation permits persisting/issuing the attestation, and any authority unavailability or uncertain commit outcome fails closed to `QuarantinedOnReconnect` (never silently promoting to `Ready`/`Active`). |
| RejectedD | D proof invalid, stale, unavailable or target-inapplicable. | Remain isolated; record D failure; retry only through quarantine and the full D→I→G sequence. |
| RejectedI | I authorization stale/revoked or I state uncertain. | Remain isolated; record I failure; retry only through quarantine and the full D→I→G sequence. |
| RejectedG | G evidence invalid, capability/contract incompatible or AppliedAttestation invalid. | Remain isolated; record G failure; retry only through quarantine and the full D→I→G sequence. |
| BLOCKED | Finite retry budget exhausted, repeated reconciliation failure or recovery evidence unavailable. | No automatic transition to Active. Only §4 administrative recovery is permitted. |

The three rejection states are distinct internal states, not Wire Codes. A failure at one stage MUST NOT be relabeled as another authority's failure. Repeated failures remain isolated and converge to BLOCKED under an explicit finite retry policy. The retry limit is policy input; if absent or unverifiable, fail closed to BLOCKED rather than inventing an allowance.

## 3. Fence-out and CAS boundaries

1. Quarantine MUST be durable before any reconnect payload, replayed delivery, late ACK or application result is exposed.
2. Check D currentness, then I current authorization, then G delivery/Applied evidence. The order is mandatory; cached evidence cannot bypass a stage.
3. Read Fence generation and canonical `fence_scope_key` (`ForgetFenceCursor = (fence_scope_key, forget_operation_id, fence_generation, target_set_digest)`) from D's authoritative currentness interface. `fence_generation` is monotonic only within its exact `fence_scope_key`; cross-scope generation comparison is prohibited, and `fence_namespace_ref`, `owner_high_water`, `admission_high_water`, timestamps, local cache versions and ACK sequence numbers are not substitutes.
4. Two distinct D high-water boundaries apply with different semantics: (i) at the end of Reconciling, perform an authoritative D high-water pre-commit checkpoint read verifying captured `(fence_scope_key, fence_generation, fencing_token)` against D's current authoritative state for the exact canonical `fence_scope_key` under one authoritative read (this is an early fail-fast checkpoint read, NOT an atomic CAS or serialization barrier against concurrent D advancement); and (ii) at Attesting durable commit, execute the sole mandatory atomic conditional-commit CAS boundary, where D–H conditional commit MUST delegate to and participate in the `#3187` / `#3223` sole cross-process linearization authority (monotonic `fencing_token` whose contract is an explicit normative prerequisite in `#3187` that MUST be established prior to downstream consumption/implementation here, plus five-domain lock order `D4 -> D1 -> D2 -> D3 -> D5`, `10-storage-consistency/five-domain-physical-consistency-and-lock-order.md:67-75`) using the atomic conditional predicate `(fence_scope_key, fence_generation, fencing_token)` bound to the exact canonical `fence_scope_key`, confirmed by that sole serial authority (plain read-then-write or process-local locking MUST NOT be claimed as CAS). Any advance, mismatch, unavailable `#3187` / `#3223` authority, or uncertain commit outcome aborts commit without issuing an attestation, keeps/returns the Adapter in `QuarantinedOnReconnect`, and never silently promotes to `Ready` or `Active`.
5. Explicit `#3187` prerequisite and `fencing_epoch` vs. `fencing_token` authority boundary: Issue `#3187` (`fencing_token`) is a mandatory ordering prerequisite for this contract's D–H conditional-commit CAS. `fencing_epoch` (defined in `10-storage-consistency/five-domain-physical-consistency-and-lock-order.md` §2.5 as the strictly monotonic, durably persisted Phase 2+ split-commit recovery coordinator-tenure epoch allocated by a linearizable lease authority, advanced on coordinator failover, bound to D1/D4 tenure, and validated atomically via `presented_fencing_epoch == store_accepted_epoch` on D1/D4 commit/visibility/compensation/abort transactions) and `fencing_token` (the monotonic cross-process serialization token governed by `#3187` / `#3223`, advanced by the sole cross-process linearization authority, bound to the D–H reconciliation attempt, and validated in the Attesting CAS predicate `(fence_scope_key, fence_generation, fencing_token)` and crash-recovery high-water reads) belong to strictly separate authorities, lifecycle phases, and comparison domains. They are **non-interchangeable and non-comparable across domains**: neither may substitute for, cast into, or be compared against the other (nor against `fence_generation` or `disconnect_epoch`).
6. No attestation may issue on failed/unavailable CAS. A stale attestation cannot be edited into validity; a new full verification cycle is required.
7. G Applied remains exclusively determined by the C/G Applied Evidence contract. H Reconciliation Attestation is not an Applied receipt, delivery ACK, Forget completion proof or physical-erasure claim.

## 4. Crash recovery and BLOCKED recovery

| Crash / recovery point | Required recovery |
|---|---|
| Crash before H Reconciliation Attestation is durably issued, including during Attesting or when commit outcome is uncertain. | Re-read authoritative D high-water `(fence_scope_key, fence_generation, fencing_token)` for the exact canonical `fence_scope_key` and H durable attestation proof; discard volatile progress, preserve quarantine/audit evidence, remain in `QuarantinedOnReconnect` on any uncertainty (never silently promoting to `Ready`/`Active`), restart at VerifyingD and rerun D, I and G in order. |
| Crash after attestation is durably issued. | Replay only the same immutable attestation after a fresh read-only authoritative D high-water re-read and currentness verification on `(fence_scope_key, fence_generation, fencing_token)` for the exact canonical `fence_scope_key` proves it current (not a second CAS). Stale, mismatched, or unavailable D high-water immediately re-enters QuarantinedOnReconnect and restarts at D. |
| Restart with any unclosed reconciliation state. | Restore durable isolation; never infer Active from process start, transport availability, cached ACK or prior ALLOW. |
| BLOCKED recovery request. | Authenticated administrator manually inspects the blocked snapshot, verifies current D/I/G authorities, and records operator identity, reason code and exact blocked snapshot in append-only audit evidence. Then transition only to QuarantinedOnReconnect and rerun D→I→G. |

Administrative recovery is audited authorization, not automatic self-healing or an override of D/I/G. It cannot clear a Fence, reinstate revoked permission, manufacture Applied or bypass currentness checks.

## 5. Multi-disconnect late-ACK arbitration

The total-order key is the numeric lexicographic tuple **(disconnect_epoch, fence_generation, ack_seq)**.

- disconnect_epoch is H's durable, strictly increasing Adapter-instance disconnect-cycle number of the originating disconnect cycle in which the ACK was produced, and never resets on restart. A retransmission arriving in a later reconnect/receive cycle MUST retain its original `disconnect_epoch` (and `ack_seq`) rather than substituting the receiving cycle's epoch; the receiving cycle may be recorded separately as archive metadata without altering the ordering key or dedup identity.
- fence_generation is the D-issued generation bound to the delivery/ACK evidence. H/G MUST NOT synthesize it.
- ack_seq is the stable monotonic ACK sequence within the Adapter instance and disconnect epoch. Retransmission of one ACK retains the same sequence.
- Compare the tuple numerically and lexicographically. It is an arbitration key, not authority to advance G delivery state.
- Deterministic duplicate identity: **(adapter_instance_id, delivery_id, delivery_attempt_id, disconnect_epoch, ack_seq)**. Same identity and same canonical ACK bytes is a duplicate; append a repeat reference without another transition.
- Same identity with different canonical ACK bytes is a conflict. The deterministic conflict-audit key is (adapter_instance_id, delivery_id, delivery_attempt_id, disconnect_epoch, fence_generation, ack_seq, canonical_ack_payload_digest). Preserve both payload digests and provenance; never choose by arrival time or overwrite either record.
- ACK records are append-only. A lower-order late ACK cannot overwrite a higher-order record or terminal G state. A higher-order ACK is still only ACK evidence and cannot create/revise G Applied.
- Archive the tuple, dedup identity, canonical payload digest, received time, transport-attempt reference, D proof reference and duplicate/conflict disposition. The archive is evidence, not a second lifecycle authority.

## 6. Negative acceptance matrix

| ID | Input / interleaving | Required result |
|---|---|---|
| G01 | Reconnect resumes Active without D/I/G checks. | Remain quarantined; no delivery, replay disclosure or application. |
| G02 | D `fence_generation` (`N -> N+1`) or `#3223` `fencing_token` advances during reconciliation or at the Attesting commit boundary, OR the `#3223` linearization authority is unavailable / commit outcome is uncertain. | Atomic conditional commit fails closed under `#3223` sole serial authority; no attestation persisted/issued; remain in or return to `QuarantinedOnReconnect` (never silently promoting to `Ready`/`Active`). |
| G03 | Lower-order late ACK arrives after a higher-order ACK. | Append as stale ordering evidence; do not overwrite terminal state. |
| G04 | Same dedup identity and ACK payload repeats across disconnects while retaining its original `disconnect_epoch` (never substituting the later receive cycle's epoch). | One logical ACK; deduplicate on the original `disconnect_epoch`, append duplicate reference (with receive-cycle metadata) only; no repeated transition. |
| G05 | Same dedup identity carries different ACK payloads. | Preserve conflict evidence; no last-writer-wins behavior. |
| G06 | Restart occurs with persisted quarantine or unfinished reconciliation. | Restore isolation; never self-heal to Active. |
| G07 | H Reconciliation Attestation is forged, altered or has invalid signature. | Reject and remain isolated; record invalid-attestation evidence. |
| G08 | Reconciliation repeatedly fails or retry policy is exhausted/unavailable. | Enter BLOCKED; no automatic recovery. |
| G09 | D proof is stale/advanced or invalid. | RejectedD; use the unique mapping in companion H contract §5. |
| G10 | I PermissionEpoch is stale/revoked. | RejectedI; use the unique mapping in companion H contract §5. |
| G11 | I revocation event is missing, sequence has a gap, issuer mismatches or issuer is offline/unavailable (Domain I §12 `uncertain` / §10 `Unknown`). | RejectedI (H-internal mapping label `I_UNCERTAIN`); use the unique mapping in H §5. |
| G12 | G capability is downgraded or incompatible. | RejectedG; use the unique mapping in H §5. |
| G13 | G AppliedAttestation is forged, malformed or invalid. | RejectedG; use the unique mapping in H §5. |
| G14 | D proof or high-water state carries an equal or higher `fence_generation` from a different `fence_scope_key`, or omits canonical `ForgetFenceCursor` fields. | Fail closed to RejectedD (`D_TARGET_INAPPLICABLE` via H §5); cross-scope generation comparison is prohibited; no attestation persisted/issued. |

## 7. Conformance and non-claims

A conforming architecture review MUST mechanically assert: (a) every successful path visits D, I, G, Reconciling and Attesting in order; (b) no rejection state emits delivery/application; (c) all D/I/G failure classes (the six core #3224 rows plus the two G §2 `RejectedD` closure rows) use exactly one deterministic mapping from H §5; (d) both D high-water boundaries exist with accurate semantics (the Reconciling authoritative pre-commit checkpoint read and the sole mandatory Attesting atomic conditional-commit CAS under `#3223`); (e) restart never clears quarantine; (f) late-ACK ordering/deduplication is deterministic and append-only; and (g) BLOCKED has no automatic exit.

Linearization delegation and non-claims: G/H do not introduce a second storage lock; D–H conditional commit strictly depends on prerequisite `#3187` (`fencing_token`) and delegates to the `#3187` / `#3223` cross-process serialization domain and monotonic `fencing_token` (`D4 -> D1 -> D2 -> D3 -> D5`, strictly distinct from and non-interchangeable/non-comparable with Phase 2+ `fencing_epoch`), failing closed when that authority is unavailable or uncertain. Architecture requirements only: no code implementation, cryptographic conformance, exact-head CI success, Owner approval, production readiness or deployment is claimed. Normative boundaries: #3187 (prerequisite for `fencing_token`); #3223; #3116; 01-system-architecture/forget-fence-and-completion-contract.md; 07-agent-integration/applied-evidence-contract.md; 09-security-governance/principal-actor-and-authorization-contract.md; 09-security-governance/scope-and-revocation-policy.md; 08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md; 10-storage-consistency/five-domain-physical-consistency-and-lock-order.md.
