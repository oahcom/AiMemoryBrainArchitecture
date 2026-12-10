---
document_metadata:
  steward: "Architecture Governance"
  domain: protocol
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
    canonical_scope: "H Reconciliation Attestation, D/I/G rejection mapping and reconnect CAS evidence"
    canonical_scope_id: null
    canonical_scope_keywords:
      - "reconciliation-attestation"
      - "offline-reconnect"
      - "fence-cas"
      - "error-mapping"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "08-bmcp-protocol/reconciliation-attestation-and-reconnect-contract.md"
    en: null
    zh-CN: "docs/zh-CN/08-bmcp-protocol/reconciliation-attestation-and-reconnect-contract.md"
---
# Reconciliation Attestation and Offline Reconnect Protocol Contract

- Source: [Normative source specification](../../../08-bmcp-protocol/reconciliation-attestation-and-reconnect-contract.md)
- Source revision: 0a17b261007de53154d540a70d7ad11522f1793c

- Document ID: H-RECONCILIATION-ATTESTATION-001; version 0.1.0.
- Status: **Draft / Candidate / Informative / Non-Canonical**. Proposed H-side architecture only; no Owner approval, adopted BMCP wire schema, implementation or production conformance is asserted.
- Ownership: H owns BMCP protocol, Adapter-local reconnect state, transport ACK evidence and H Reconciliation Attestation. D owns Fence truth; I owns authorization truth; G owns Context delivery and Applied truth.
- Related: Issue #3224; G companion contract 07-agent-integration/offline-adapter-reconnect-and-late-ack-contract.md; #3223; #3116.

## 1. Purpose and authority

This is the H-side companion to the G reconnect state machine. It defines H Reconciliation Attestation evidence, the unique D/I/G rejection mapping table, CAS binding and idempotent crash recovery.

| Concern | Sole authority | H boundary |
|---|---|---|
| ForgetOperation, target set, Fence generation and currentness proof | D | Resolve/verify D evidence; never create, advance, clear or reinterpret it. |
| Principal, issuer/key trust, current authorization, revocation and PermissionEpoch | I | Consume current I decision/epoch; signature validity alone is not authorization. |
| ContextVersion, DeliveryIntent, delivery projection and Applied decision | G | Verify exact G evidence; never manufacture or revise G Applied. |
| Adapter protocol, reconnect, transport attempt, ACK and H Reconciliation Attestation | H | Own protocol-side evidence and local isolation state only. |

H ACK, transport receipt and Reconciliation Attestation are distinct evidence classes. None substitutes for G AppliedAttestation, D Fence proof, I authorization decision, Forget completion or physical-erasure proof. Existing C/G Applied Evidence, D Fence and I authorization contracts retain their authority and schemas.

## 2. Verification sequence and required joins

H MUST implement the exact sequence from the G companion contract:

**QuarantinedOnReconnect → VerifyingD → VerifyingI → VerifyingG → Reconciling → Attesting**

The sequence is ordered and fail-closed. Every result binds the same Adapter instance, reconnect epoch, logical delivery, delivery attempt and reconciliation snapshot. A check from an earlier reconnect epoch cannot be reused.

1. **D join:** Resolve D-issued currentness proof and digest; verify canonical `fence_scope_key` (from `ForgetFenceCursor = (fence_scope_key, forget_operation_id, fence_generation, target_set_digest)`), namespace, ForgetOperation/target applicability, Fence generation within that exact scope, and authoritative currentness. Missing cursor fields, cross-scope mismatch, or unavailable D authority fails closed.
2. **I join:** Resolve current authorization for the authenticated Adapter principal and exact action/scope/audience; validate issuer/key status and current PermissionEpoch. Historical signature or cached ALLOW is insufficient.
3. **G join:** Resolve exact G DeliveryIntent, ContextVersion and DeliveryAttempt. When Applied is claimed, verify the existing G-owned AppliedAttestation and its C/H evidence joins. H MUST NOT synthesize or downgrade G's verdict.
4. **Reconciliation:** Reconcile pending H transport/ACK records with G's authoritative delivery projection. ACK arrival order does not change G state.
5. **Attestation:** Execute the final D high-water check and durable H Reconciliation Attestation commit under the `#3223` sole cross-process linearization authority (monotonic `fencing_token` + five-domain lock order `D4 -> D1 -> D2 -> D3 -> D5`) using the atomic conditional-commit predicate `(fence_scope_key, fence_generation, fencing_token)` bound to the exact canonical `fence_scope_key`. Only an authoritative commit confirmation permits persisting and issuing the immutable H Reconciliation Attestation; any unavailability or uncertain commit outcome fails closed to `QuarantinedOnReconnect`.

## 3. Reconciliation Attestation evidence profile

This is a candidate semantic evidence profile, not a frozen wire schema. Exact serialization, cryptographic algorithm, canonical digest profile and key-registry encoding remain governed by the accepted H protocol profile and I trust rules; this document does not invent them.

| Semantic field | Required meaning |
|---|---|
| attestation_id | Stable immutable identity for one successful reconciliation result. |
| attestation_schema | Explicit schema/profile identifier; unknown profiles fail closed. |
| adapter_id, adapter_instance_id | Authenticated H Adapter identity and concrete instance; never payload-only claims. |
| disconnect_epoch | Durable H reconnect-cycle epoch used by the G ordering key. |
| reconciliation_id | Stable identity for the exact reconciliation attempt/result. |
| delivery_id, delivery_attempt_id | Exact G logical delivery and concrete attempt. |
| context_version_id, context_version_sequence | Exact G ContextVersion identity and sequence; H cannot change either. |
| d_currentness_proof_ref, d_currentness_proof_digest | References to D-issued proof and digest; H mints neither. |
| fence_scope_key | Exact canonical D scope partition key from `ForgetFenceCursor = (fence_scope_key, forget_operation_id, fence_generation, target_set_digest)` within which `fence_generation` is monotonic; H never mints or compares generations across different `fence_scope_key` values. |
| fence_namespace_ref, fence_generation | D-owned namespace container reference (non-substitutable for `fence_scope_key`) and generation bound to the exact `fence_scope_key` of the verified result. |
| forget_operation_id, target_set_digest | Exact D ForgetOperation and complete target-set binding covered by the proof. |
| fencing_token | Monotonic cross-process serialization token governed by prerequisite `#3187` and issued by the `#3187` / `#3223` sole linearization authority (never minted by H), bound with `fence_scope_key` and `fence_generation` in the atomic conditional-commit predicate `(fence_scope_key, fence_generation, fencing_token)`, and strictly non-interchangeable and non-comparable with Phase 2+ `fencing_epoch`. |
| i_authorization_decision_ref, permission_epoch | References to current I decision and PermissionEpoch; H issues neither. |
| g_applied_attestation_ref | Reference to G-owned AppliedAttestation when the outcome claims Applied; absence MUST NOT mean Applied. |
| reconciliation_result_digest | Digest of the canonical reconciliation evidence set under the negotiated profile. |
| issued_at | Evidence timestamp; time alone never establishes currentness. |
| issuer_key_ref, signature | H issuer key reference and integrity protection validated under I trust/revocation policy. |

The attestation MUST be immutable and bound to the complete semantic tuple. It MUST NOT contain forgotten plaintext or authorize another Adapter instance, target set, delivery, attempt, ContextVersion, Fence generation, PermissionEpoch or audience. If any required source evidence is absent, invalid, stale or unavailable, no successful attestation is issued.

## 4. D high-water CAS and attestation linearization

Capture D's authoritative `(fence_scope_key, fence_generation)` (preserving the exact canonical `ForgetFenceCursor` scope identity; `fence_namespace_ref` does not substitute for `fence_scope_key`) and the `#3223` monotonic `fencing_token` only after validating the D currentness proof. H does not invent a second cross-process lock or transaction protocol; instead, D–H conditional commit delegates to and participates in the `#3223` sole cross-process linearization authority (monotonic `fencing_token` + global five-domain lock order `D4 -> D1 -> D2 -> D3 -> D5`, defined at `10-storage-consistency/five-domain-physical-consistency-and-lock-order.md:67-75`). H enforces two distinct D high-water boundaries—an early fail-fast authoritative pre-commit checkpoint read at Reconciling exit (explicitly not a CAS or serialization barrier) and the sole mandatory atomic conditional-commit CAS at Attesting durable commit that closes the TOCTOU window:

| Boundary | Required linearization / conditional-commit semantics | Failure action |
|---|---|---|
| Exit from Reconciling (authoritative pre-commit checkpoint read — not a CAS) | Under one authoritative D read, verify captured `(fence_scope_key, fence_generation, fencing_token)` still equals D's current authoritative values for the exact canonical `fence_scope_key` under the `#3223` linearization domain (cross-scope comparison is prohibited). This is an early fail-fast checkpoint read only and does not constitute a CAS or cross-process serialization barrier against concurrent D advancement. | Invalidate reconciliation result and return to QuarantinedOnReconnect. |
| Attesting durable commit (sole mandatory atomic conditional-commit CAS) | D–H conditional commit MUST participate in the `#3223` sole cross-process linearization authority (monotonic `fencing_token` + five-domain lock order `D4 -> D1 -> D2 -> D3 -> D5`) using the atomic conditional predicate `(fence_scope_key, fence_generation, fencing_token)` bound to the exact canonical `fence_scope_key`, confirmed by that sole serial authority at commit time. Plain read-then-write or process-local locking MUST NOT be claimed as a valid CAS. | If the predicate fails, the `#3223` authority is unavailable, or the commit outcome is uncertain: fail closed without persisting/issuing any attestation; remain in or return to QuarantinedOnReconnect and restart at VerifyingD. |

A greater, lower, unknown or unavailable current `fence_generation` or `fencing_token` is never normalized into success. Any D `fence_generation` advancement or `fencing_token` advance interleaved between the Reconciling boundary and the atomic Attesting commit boundary MUST abort the conditional commit. On crash or uncertain commit outcome, recovery MUST re-read both the authoritative D high-water `(fence_scope_key, fence_generation, fencing_token)` for the exact canonical `fence_scope_key` and H's durable attestation record; any unresolved uncertainty MUST keep the Adapter in `QuarantinedOnReconnect` and restart at `VerifyingD`—silent promotion to `Ready` or `Active` is strictly prohibited. TTL, local timestamps, cached Fence, G watermark and I PermissionEpoch cannot substitute for `#3223`-anchored D–H conditional-commit CAS.

**Explicit `#3187` prerequisite and `fencing_epoch` vs. `fencing_token` boundary:** Issue `#3187` (`fencing_token`) is an explicit normative ordering prerequisite that MUST be established prior to downstream consumption/implementation of this contract's D–H conditional-commit CAS (do not cite `#3223` alone while omitting `#3187`). `fencing_epoch` (defined in `10-storage-consistency/five-domain-physical-consistency-and-lock-order.md` §2.5 as the strictly monotonic, durably persisted Phase 2+ split-commit recovery coordinator-tenure epoch allocated by a linearizable lease authority, advanced on coordinator failover, bound to D1/D4 coordinator tenure, and validated atomically via `presented_fencing_epoch == store_accepted_epoch` inside D1/D4 `commit`/`visibility_transition`/`compensation`/`abort` transactions) and `fencing_token` (the monotonic cross-process serialization token governed by `#3187` / `#3223`, advanced by the sole cross-process linearization authority, bound to the D–H reconciliation attestation attempt, and validated in the Attesting CAS predicate `(fence_scope_key, fence_generation, fencing_token)` and crash-recovery high-water reads) belong to strictly separate authorities, lifecycle phases, and comparison domains. They are **strictly non-interchangeable and non-comparable across domains**: neither may substitute for, cast into, or be compared numerically against the other (nor against `fence_generation` or `disconnect_epoch`).

## 5. Unique D/I/G rejection mapping — single source of truth

This is the sole six-row candidate mapping for Issue #3224. It aligns with #3223 D/I SSOT and selects exclusively from the 27 candidate Wire Codes proposed in Issue #3116 (currently open and pending normative registration in 01-system-architecture/system-architecture-specification.md) and the 13 suggested Logical Errors listed at 09-security-governance/principal-actor-and-authorization-contract.md:258 (provisional candidates pending normative registry ratification). Each outward field has exactly one value per row.

| Verification stage / rejection | Internal state or trigger | Candidate #3116 Wire Code | Unique Suggested Logical Error | Fixed Structured Reason |
|---|---|---|---|---|
| VerifyingD → RejectedD | D Fence generation mismatch or advance | STALE_FENCE_ABORT | FORGET_FENCE_ACTIVE | FENCE_GENERATION_ADVANCED |
| VerifyingD → RejectedD | D proof signature/format invalid (D_PROOF_INVALID) | SIGNATURE_INVALID | AUTHORIZATION_INDETERMINATE | D_PROOF_INVALID |
| VerifyingI → RejectedI | I permission epoch revoked or stale | GRANT_INVALID | PERMISSION_EPOCH_STALE | PERMISSION_EPOCH_STALE |
| VerifyingI → RejectedI | H-internal mapping label `I_UNCERTAIN` (maps Domain I §12 `uncertain` / §10 `Unknown`: missing revocation event, sequence gap, issuer mismatch or offline/unavailable issuer) | GRANT_REVOCATION_UNAVAILABLE | AUTHORIZATION_INDETERMINATE | REVOCATION_AUTHORITY_UNCERTAIN |
| VerifyingG → RejectedG | Adapter capability downgrade or protocol-version incompatibility (G_CAPABILITY_DOWNGRADE) | VERSION_DENIED | PERMISSION_DENIED | G_CAPABILITY_DOWNGRADE |
| VerifyingG → RejectedG | G AppliedAttestation signature/proof invalid or forged (G_ATTESTATION_INVALID) | SIGNATURE_INVALID | AUTHORIZATION_INDETERMINATE | G_ATTESTATION_INVALID |

G §2 `RejectedD` completeness closure (deterministic outward candidate mapping for unavailable D authority and target-inapplicability; selects exclusively from the candidate #3116 Wire Codes and the 13 suggested Logical Errors at 09-security-governance/principal-actor-and-authorization-contract.md:258, pending normative registry ratification, with zero alternatives):

| Verification stage / rejection | Internal state or trigger | Candidate #3116 Wire Code | Unique Suggested Logical Error | Fixed Structured Reason |
|---|---|---|---|---|
| VerifyingD → RejectedD | D authority or currentness proof unavailable | WATERMARK_UNAVAILABLE | AUTHORIZATION_INDETERMINATE | D_AUTHORITY_UNAVAILABLE |
| VerifyingD → RejectedD | D proof target-inapplicable (`fence_scope_key` / namespace / ForgetOperation / target_set_digest mismatch or missing canonical cursor fields) | SCOPE_INVALID | SCOPE_MISMATCH | D_TARGET_INAPPLICABLE |

Classification constraints:

- D_PROOF_INVALID, D_AUTHORITY_UNAVAILABLE, D_TARGET_INAPPLICABLE, G_CAPABILITY_DOWNGRADE and G_ATTESTATION_INVALID are internal reconnect rejection states / Structured Reasons only. None is a top-level #3116 Wire Code.
- `I_UNCERTAIN` is an H-internal mapping label only (corresponding to Domain I's authoritative §12 `uncertain` state at `09-security-governance/scope-and-revocation-policy.md:281` and §10 `Unknown` value in the `Active | RevocationPending | Revoked | Expired | Unknown` revocation enum at `09-security-governance/scope-and-revocation-policy.md:263`); it is not an existing Domain I authoritative enum name, a top-level #3116 Wire Code, or a Structured Reason.
- All eight Structured Reasons (the six core #3224 rows plus the two G §2 `RejectedD` closure rows) are fixed values, not free-form strings. No row may contain alternatives, slash-separated choices, "or", or a second logical/wire code.
- Each failure remains isolated in its owning rejection state. Repeated failures follow the G companion contract's explicit retry policy and converge to BLOCKED; no failure advances to the next verification stage.
- Issue #3116 (currently open, pending normative ratification in 01-system-architecture/system-architecture-specification.md) proposes 27 candidate Wire Codes; §5 selects only candidate codes from that proposed set applicable to the six core #3224 failure classes and the two G §2 `RejectedD` closure classes, without asserting that the Wire Code registry is already normatively ratified. Likewise, the 13-entry suggested Logical Error list at 09-security-governance/principal-actor-and-authorization-contract.md:258 is not expanded here and remains provisional until normatively ratified.

## 6. Crash recovery and idempotency

- Before durable attestation issuance, a crash discards in-flight verification progress. H MUST preserve quarantine and restart at VerifyingD, then rerun I and G.
- When a crash, timeout, or transport fault leaves the Attesting commit outcome uncertain, recovery MUST re-read both the authoritative D high-water `(fence_scope_key, fence_generation, fencing_token)` for the exact canonical `fence_scope_key` and H's durable attestation store. If commit confirmation is absent, ambiguous, or mismatched against current D high-water, H MUST remain in `QuarantinedOnReconnect` and restart at `VerifyingD`; silent promotion to `Ready` or `Active` is prohibited.
- After confirmed durable attestation issuance, restart may replay only the exact immutable attestation and only after a fresh read-only authoritative D high-water re-read and currentness verification on `(fence_scope_key, fence_generation, fencing_token)` for the exact canonical `fence_scope_key` proves it current (not a second CAS). Stale, mismatched, or unavailable D high-water returns to QuarantinedOnReconnect.
- Replaying the same attestation_id and identical canonical evidence returns the original immutable attestation. Same identity with different evidence is an integrity conflict: preserve both digests in audit and do not overwrite.
- H attestation idempotency is separate from H request idempotency namespace, G delivery identity, G Applied uniqueness, D Fence namespace and I PermissionEpoch. It MUST NOT reuse any of those identities as a substitute.
- A persisted attestation is evidence of a prior successful check, not perpetual authorization. Every reconnect/replay requires current D and I checks.

## 7. Negative acceptance matrix

| ID | Negative vector | Expected outcome |
|---|---|---|
| H01 | D generation advances between reconciliation and attestation commit. | CAS rejection; no attestation; quarantine. |
| H02 | D proof signature or format is invalid. | RejectedD; exact mapping row 2. |
| H03 | D currentness proof is stale or D generation advanced. | RejectedD; exact mapping row 1. |
| H04 | I PermissionEpoch is stale or revoked. | RejectedI; exact mapping row 3. |
| H05 | I revocation event is absent, sequence has a gap, issuer mismatches or issuer is offline/unavailable (Domain I §12 `uncertain` / §10 `Unknown`). | H-internal label `I_UNCERTAIN` → RejectedI; exact mapping row 4. |
| H06 | Adapter capability is downgraded or protocol version incompatible. | RejectedG; exact mapping row 5. |
| H07 | G AppliedAttestation is malformed, forged or has invalid signature. | RejectedG; exact mapping row 6. |
| H08 | Reconciliation Attestation is forged or changed after issuance. | Integrity rejection; remain quarantined; audit evidence. |
| H09 | Crash before attestation issuance. | Restart at D; no resume from last in-memory stage. |
| H10 | Crash after attestation issuance and authoritative D high-water re-read on `(fence_scope_key, fence_generation, fencing_token)` remains current. | Idempotent replay of exact immutable attestation (read-only verification, not a second CAS). |
| H11 | Crash after attestation issuance and authoritative D high-water re-read on `(fence_scope_key, fence_generation, fencing_token)` is stale, mismatched, or unavailable. | Quarantine and restart at D. |
| H12 | H attestation or ACK is used as G Applied, D proof or I authorization. | Reject authority substitution; no state advancement. |
| H13 | Concurrent interleaving advances D `fence_generation` (`N -> N+1`) or `#3223` `fencing_token` at the Attesting commit boundary, OR the `#3223` linearization authority is unavailable / commit outcome is uncertain on crash. | Atomic conditional commit fails closed under the `#3223` sole serial authority; no attestation persisted/issued; recovery re-reads authoritative D high-water and H durable proof, keeps `QuarantinedOnReconnect` on any uncertainty (never silently promoting to `Ready`/`Active`), and restarts at VerifyingD; plain read-then-write or process-local locking is non-conforming. |
| H14 | D proof or high-water state presents an equal or higher `fence_generation` from a different `fence_scope_key`, or omits canonical `ForgetFenceCursor` fields. | Fail closed to RejectedD (`D_TARGET_INAPPLICABLE` via §5 closure row 2); cross-scope generation comparison is prohibited; no attestation persisted/issued. |

## 8. Conformance and non-claims

Machine-checkable acceptance requires the six core #3224 mapping rows plus the two G §2 `RejectedD` closure rows; exact membership in the candidate #3116 Wire Code set and the 13 suggested Domain I Logical Errors (explicitly marked provisional pending normative ratification); exact fixed Structured Reasons; internal-only classification for the named internal state labels; zero ambiguous alternatives; both D high-water boundaries explicitly distinguished (the Reconciling authoritative pre-commit checkpoint read and the sole mandatory Attesting atomic conditional-commit CAS anchored to the `#3223` sole cross-process linearization authority with monotonic `fencing_token`, five-domain lock order `D4 -> D1 -> D2 -> D3 -> D5`, and atomic conditional predicate `(fence_scope_key, fence_generation, fencing_token)` bound to the exact canonical `fence_scope_key`); fail-closed crash/uncertain-commit recovery; immutable attestation identity; and the idempotency rules above.

Linearization boundary delegation and non-claims: H does not build a second storage lock; instead, H strictly depends on prerequisite `#3187` (`fencing_token`) and delegates to the `#3187` / `#3223` cross-process serialization domain and monotonic `fencing_token` (ordered under `D4 -> D1 -> D2 -> D3 -> D5`, strictly distinct from and non-interchangeable/non-comparable with Phase 2+ `fencing_epoch`) for its D–H linearization boundary, failing closed rejecting commit whenever that authority is unavailable or uncertain. Architecture documentation only: no implementation, cryptographic algorithm selection, deployed wire schema, exact-head CI success, Owner approval, production conformance or activation is claimed. Normative boundaries: #3187 (prerequisite for `fencing_token`), #3223, #3116, 01-system-architecture/forget-fence-and-completion-contract.md, 07-agent-integration/applied-evidence-contract.md, 09-security-governance/principal-actor-and-authorization-contract.md, 09-security-governance/scope-and-revocation-policy.md, 08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md and 10-storage-consistency/five-domain-physical-consistency-and-lock-order.md.
