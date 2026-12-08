---
document_metadata:
  domain: "memory-context"
  role: "design-specification"
  steward: "USER-PRINCIPAL-DELEGATED"
  lifecycle:
    approval:
      decision_status: "Approved"
      approver: "USER-PRINCIPAL-DELEGATED"
      decision_date: "2026-12-02"
      approved_version:
        scheme: "content-hash"
        value: "362ee8c18f41aa4dd41467574d8bc3be8cc612a726772fd76e88eceb03b74c26"
      approval_scope:
        type: "Full-document"
      approval_applicability: "Applicable-To-Current-Version"
      evidence_reference:
        - "Owner G design-stage approval 2026-12-02 (consumer-side BMCP 1.2.17 convergence approved; implementation unverified)"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: "2026-12-01"
      last_verification_note: "Owner G design-stage approval completed 2026-12-02; implementation remains Unverified."
    usage_status: "Active"
    modification_status: "Modified"
  authority:
    canonical_status: "Non-Canonical"
    normative_status: "Normative"
    canonical_conflict_status: "None"
---

# Phase 3.8.23 - G 1.2.17 Forget-Fence Currentness Consumer Convergence

## 1. Document identity and status

### 1.1 Normative identity

| Attribute | Value |
|---|---|
| Domain | `memory-context` |
| Role | `design-specification` |
| Status | `Approved (Design Only) / Unverified / Non-Canonical` |
| Steward | Delegated by the user principal |
| Subject | Consumer-side ForgetFence currentness verification in the `build_context` delivery path |
| Source contract | BMCP 1.2.17 |

This document specifies consumer-side obligations for the `06-memory-context` delivery path that constructs a `ContextSnapshot` through `build_context`.

This file supplements and does not amend the canonical 08 protocol contract. It introduces no independent protocol authority and does not supersede any canonical contract.

The requirements herein describe the obligations that a conforming consumer must satisfy. They do not establish that BMCP 1.2.17 or any requirement in this document has been implemented, approved, or verified.

### 1.2 Interpretation rules

The normative keywords have the following meanings:

- **MUST** and **MUST NOT** indicate absolute requirements and prohibitions.
- **SHOULD** indicates a requirement that may be departed from only when a documented, justified exception exists.
- **MAY** indicates a permitted option.

`NOT STATED` means that the obligation has no carrier in this module's existing text. It does not mean that the obligation is absent from BMCP 1.2.17, optional, or already satisfied elsewhere.

The requirements are consumer-side judgments. A consumer may validate evidence and determine whether it authorizes visibility or delivery, but it MUST NOT claim authority to issue or redefine D-owned evidence.

### 1.3 Machine-checkable closure conditions

This document counts as landed only when all of the following conditions can be checked against repository contents or executable validation results:

1. The consumer-side `build_context` construction path contains an explicit `forget_fence_currentness_proof` input or an explicitly named equivalent field, and its declaration and use can be located by repository search.
2. The consumer-side snapshot construction path contains explicit references for `forget_fence_currentness_proof_ref`, `forget_fence_currentness_proof_digest`, `forget_fence_namespace_ref`, and `forget_fence_generation_high_water`, with their D-owner conditional applicability visible in the relevant schema or contract.
3. The consumer-side validation path contains an explicit predicate binding `evidence.fence_generation` to `forget_fence_currentness_proof.forget_fence_generation`.
4. The consumer-side validation path contains an explicit predicate binding `evidence.target_set_digest` to `forget_fence_currentness_proof.target_set_digest`, without substituting `lineage_manifest_digest`.
5. The mandatory verification sequence in Section 4 is represented by an ordered consumer-side validation path whose steps can be identified in source or specification text.
6. The generation-format and generation-versus-high-water predicates are independently identifiable in the consumer-side validation path.
7. A negative validation test or executable contract check demonstrates rejection of at least one mismatched operation reference, namespace, target-set digest, generation, or proof binding.
8. The fail-closed path has an observable outcome for missing, stale, rejected, or unavailable currentness evidence; repository inspection or execution demonstrates that no silent fallback serves a previous snapshot.

Failure to satisfy any condition means this document's closure conditions remain incomplete. Landing this document as text alone does not satisfy these conditions.

## 2. Scope

### 2.1 Consumer boundary

This amendment applies exclusively to the consumer side of the memory-context delivery path:

`build_context` constructs a candidate `ContextSnapshot`, evaluates its applicable ForgetFence currentness evidence, and determines whether the resulting snapshot may become visible or deliverable.

The relevant consumer inputs include:

- The D Owner identity and owner-kind evidence.
- The applicable `ForgetOperation` reference.
- The applicable ForgetFence namespace reference.
- The typed `ForgetFenceGeneration`.
- The corresponding ForgetFence generation high-water.
- The `forget_fence_currentness_proof` and its snapshot-carried reference and digest.
- The owner-evidence Forget branch and its Fence binding fields.
- The Owner snapshot reference, digest, and anti-rollback anchor.
- The authoritative currentness result and `currentness_status`.

The consumer MUST treat these inputs as independently typed evidence. Their presence in a candidate snapshot does not itself establish validity or currentness.

### 2.2 Obligation-to-carrier mapping

The following table identifies the selected BMCP 1.2.17 obligations and whether the existing `06-memory-context` text explicitly carries them.

| Obligation ID | 1.2.17 clause | One-sentence obligation | Carrier in this module's existing text |
|---|---|---|---|
| FC-C-01 | Section 5.3 | `forgetFenceGeneration` MUST be a string matching `^(0\|[1-9][0-9]*)$`, with nominal typing established beyond primitive format validation. | NOT STATED |
| FC-C-02 | Section 5.4 | The currentness proof MUST carry its typed fields and identify `owner_kind == "D"`. | NOT STATED |
| FC-C-03 | Sections 5.5 and 5.6 | D-owner snapshot and membership-proof carriers MUST contain the applicable namespace, generation high-water, proof reference, and proof digest fields. | NOT STATED |
| FC-C-04 | Section 5.9 | Evidence and proof MUST bind the same ForgetOperation, Fence generation, target-set digest, and namespace. | `06-memory-context/context-reconciliation.md:105` - `- D ForgetOperationId, ForgetFenceCursor/Generation, Canonic...` |
| FC-C-05 | Section 5.9 | ForgetFence generation MUST NOT exceed the high-water belonging to the corresponding ForgetFence namespace. | NOT STATED |
| FC-C-06 | Section 5.8 and Section 9 | `target_set_digest` and `lineage_manifest_digest` MUST NOT substitute for one another or be presumed equal. | NOT STATED |
| FC-C-07 | Sections 5.4 and 6.2 | Currentness MUST distinguish `CURRENT`, `STALE`, and `UNKNOWN`, with UNKNOWN never treated as CURRENT. | `06-memory-context/context-reconciliation.md:156` - `A reconciliation run records the exact typed vector it obser...` |
| FC-C-08 | Sections 5.4 and 6.1-6.3 | Consumer acceptance MUST depend on proof identity, snapshot integrity, anti-rollback verification, signature validation, and D-authoritative ledger currentness. | `06-memory-context/context-reconciliation.md:168` - `4. H obtains authoritative current D ForgetFence for every r...` |

The existing carriers establish related context and fail-closed principles. They do not, by themselves, satisfy the additional field-level and ordered currentness obligations in this amendment.

### 2.3 Construction and visibility boundary

The applicable judgment begins with the candidate inputs to `build_context` and ends with one of the following outcomes:

- A valid candidate `ContextSnapshot` may proceed to the existing authorized visibility and delivery boundary.
- An invalid candidate MUST be rejected from current use.
- A candidate whose currentness cannot be established MUST remain non-serving.

The currentness judgment MUST complete before the candidate snapshot becomes visible or deliverable.

A successful currentness judgment does not replace other independently required permission, lineage, integrity, completeness, or publication judgments.

### 2.4 Conditional D-owner applicability

D-specific currentness fields apply to D Owner snapshots.

The consumer MUST NOT impose D-specific proof fields on I/C snapshots merely because those snapshots participate in the same Context construction flow.

When the applicable Owner is D, the consumer MUST require the D-specific snapshot carrier fields and the corresponding proof bindings.

An Owner other than D MUST NOT use its own fields, counters, or evidence to establish a D ForgetFence currentness proof.

## 3. Normative requirements

### 3.1 Presence and owner identity

**R-06-01 - Currentness-proof presence precondition.**

Input: the applicable D-owner snapshot and its `forget_fence_currentness_proof_ref` and `forget_fence_currentness_proof_digest`.

Predicate: both carrier fields and the referenced currentness proof MUST be present and resolvable before any D ForgetFence currentness judgment proceeds.

Result: `VALID` for the presence precondition when all required inputs are present; `UNKNOWN` when the proof or its required carrier is absent or unavailable.

Failure handling: the consumer MUST NOT construct a deliverable D-dependent snapshot when the presence precondition is UNKNOWN. It MUST NOT replace missing proof evidence with cached Fence state.

(1.2.17 sections 5.4, 5.5, 6.2)

**R-06-02 - D-owner identity.**

Input: `forget_fence_currentness_proof.owner_kind` and the independently authenticated Owner identity associated with the candidate snapshot.

Predicate: the proof owner kind MUST equal `"D"` and the authenticated Owner identity MUST establish that the proof belongs to the applicable D Owner.

Result: `VALID` when both owner-kind and authenticated identity predicates pass; `INVALID` when either explicitly identifies a different Owner; `UNKNOWN` when the identity cannot be established.

Failure handling: an INVALID proof MUST be rejected. An UNKNOWN identity MUST block the affected snapshot from current use.

(1.2.17 section 6.1 step 1)

### 3.2 Operation, target, and namespace binding

**R-06-03 - ForgetOperation reference equality.**

Input: `evidence.forget_operation_ref` and `forget_fence_currentness_proof.forget_operation_ref`.

Predicate: the two references MUST be exactly equal as typed references.

Result: `VALID` when equal; `INVALID` when different; `UNKNOWN` when either reference is unavailable or cannot be resolved.

Failure handling: a mismatch MUST invalidate the candidate. An unavailable reference MUST block delivery without substituting an operation inferred from another field.

(1.2.17 section 5.9 and section 6.1 step 2)

**R-06-04 - Target-set digest equality.**

Input: `evidence.target_set_digest` and `forget_fence_currentness_proof.target_set_digest`.

Predicate: the two digests MUST be exactly equal within their declared digest domain.

Result: `VALID` when equal; `INVALID` when different; `UNKNOWN` when either digest or its required comparison domain cannot be established.

Failure handling: a mismatch MUST invalidate the candidate. The consumer MUST NOT infer equality from a matching lineage manifest or another digest.

(1.2.17 sections 5.8, 5.9 and 6.1 step 3)

**R-06-05 - ForgetFence namespace equality.**

Input: `evidence.forget_fence_namespace_ref` and `forget_fence_currentness_proof.forget_fence_namespace_ref`.

Predicate: the two typed namespace references MUST be exactly equal and MUST identify the ForgetFence namespace.

Result: `VALID` when the references match and the namespace is established; `INVALID` when they differ or identify another namespace; `UNKNOWN` when namespace provenance cannot be established.

Failure handling: an INVALID or UNKNOWN namespace judgment MUST prevent current use. The consumer MUST NOT interpret a ProducerWork namespace as a ForgetFence namespace.

(1.2.17 sections 5.9, 6.1 step 4 and 9)

### 3.3 Typed generation and high-water

**R-06-06 - Decimal-format validation.**

Input: `forget_fence_currentness_proof.forget_fence_generation` and `forget_fence_currentness_proof.forget_fence_generation_high_water`.

Predicate: both values MUST be strings matching `^(0|[1-9][0-9]*)$`.

Result: `VALID` when both values satisfy the decimal pattern; `INVALID` when either value violates the pattern; `UNKNOWN` when either required value is unavailable.

Failure handling: malformed values MUST be rejected. Unavailable values MUST block current use. Numeric coercion, signed representations, leading-zero normalization, and conversion from another counter type MUST NOT be used to make malformed values pass.

(1.2.17 sections 5.1, 5.3 and 6.1 step 5)

**R-06-07 - Generation bounded by its corresponding high-water.**

Input: the validated `forget_fence_generation`, `forget_fence_generation_high_water`, and the verified ForgetFence namespace binding.

Predicate: the generation MUST be less than or equal to the high-water belonging to the same ForgetFence namespace.

Result: `VALID` when the comparison passes with verified provenance; `INVALID` when generation exceeds high-water or high-water provenance identifies another ledger or namespace; `UNKNOWN` when the authoritative provenance or comparison cannot be established.

Failure handling: an INVALID comparison MUST reject the candidate. An UNKNOWN comparison MUST block current use. The consumer MUST NOT substitute `producer_registration_high_water` for ForgetFence high-water.

(1.2.17 sections 5.9, 6.1 step 7 and 9)

**R-06-08 - Evidence-generation equality.**

Input: `evidence.fence_generation` and `forget_fence_currentness_proof.forget_fence_generation`.

Predicate: the evidence generation MUST equal the proof generation as the same typed ForgetFence generation.

Result: `VALID` when equal; `INVALID` when different or when either value is not established as a ForgetFence generation; `UNKNOWN` when required evidence is unavailable.

Failure handling: a mismatch MUST invalidate the candidate. The consumer MUST NOT use a numerically equal ProducerRegistrationHighWater or another counter to satisfy this equality.

(1.2.17 sections 5.1, 5.9 and 6.1 step 6)

### 3.4 Snapshot and anti-rollback integrity

**R-06-09 - Owner snapshot reference and digest.**

Input: `forget_fence_currentness_proof.owner_snapshot_ref`, `forget_fence_currentness_proof.owner_snapshot_digest`, and the candidate D Owner snapshot.

Predicate: the proof reference MUST resolve to the applicable Owner snapshot and the proof digest MUST match the digest of that snapshot under its established digest semantics.

Result: `VALID` when reference and digest both match; `INVALID` when either binding explicitly differs; `UNKNOWN` when resolution or digest verification is unavailable.

Failure handling: INVALID evidence MUST be rejected. UNKNOWN evidence MUST prevent the candidate from becoming visible or deliverable.

(1.2.17 section 6.1 step 8)

**R-06-10 - Anti-rollback anchor.**

Input: `forget_fence_currentness_proof.anti_rollback_anchor_ref` and the authoritative anti-rollback state associated with the D Owner snapshot.

Predicate: the anchor MUST be resolvable and verifiable as the applicable anti-rollback anchor for the proof and snapshot.

Result: `VALID` when the anchor is verified; `INVALID` when it is explicitly rejected or inconsistent; `UNKNOWN` when verification cannot be completed.

Failure handling: the consumer MUST reject an INVALID anchor and MUST block current use for UNKNOWN. It MUST NOT treat the absence of rollback evidence as proof that rollback did not occur.

(1.2.17 section 6.1 step 9)

### 3.5 Signature and authoritative currentness

**R-06-11 - Currentness-proof signature.**

Input: `forget_fence_currentness_proof.signature_ref`, `proof_ref`, and `proof_digest`, together with the authoritative signature-verification result.

Predicate: the signature MUST verify the identified proof and its digest under the applicable authority and verification rules.

Result: `VALID` when verification succeeds; `INVALID` when the signature is explicitly rejected or does not bind the identified proof; `UNKNOWN` when verification is unavailable or inconclusive.

Failure handling: an explicitly rejected signature MUST invalidate the candidate. UNKNOWN signature verification MUST prevent delivery. The consumer MUST NOT accept a signature merely because the proof fields are structurally present.

(1.2.17 section 6.1 step 10)

**R-06-12 - D Owner ledger currentness.**

Input: the verified currentness proof and the authoritative D Owner ledger currentness result for the applicable ForgetFence operation, target set, generation, and namespace.

Predicate: the D-authoritative currentness query MUST establish that the proof remains current for the exact applicable Fence binding.

Result: `VALID` when D authoritatively establishes currentness; `INVALID` when D establishes that the proof is stale; `UNKNOWN` when the query is unavailable or inconclusive.

Failure handling: the consumer MUST NOT infer currentness from locally compared counters, cached high-water values, or the proof's own declared status. UNKNOWN MUST block current use.

(1.2.17 sections 6.1 step 11 and 6.3)

**R-06-13 - Currentness-status trichotomy.**

Input: `forget_fence_currentness_proof.currentness_status` and the independently established results of signature, snapshot, anti-rollback, and D ledger-currentness verification.

Predicate: `CURRENT` is acceptable only when every preceding mandatory verification succeeds and D ledger currentness independently confirms CURRENT; `STALE` is invalid; `UNKNOWN` is unresolved and cannot authorize visibility or delivery.

Result: `VALID` only for `CURRENT` with all required judgments passing; `INVALID` for `STALE`; `UNKNOWN` for `UNKNOWN` or any unavailable authoritative judgment.

Failure handling: the consumer MUST reject STALE and MUST block UNKNOWN. It MUST NOT reinterpret UNKNOWN as CURRENT, preserve a prior currentness result as a substitute, or convert UNKNOWN to a usable state.

(1.2.17 sections 5.4, 6.1 step 12, 6.2 and 6.3)

### 3.6 Forbidden substitutions and fallback behavior

**R-06-14 - ProducerRegistrationHighWater non-substitution.**

Input: `producer_registration_high_water` and `forget_fence_generation_high_water`, including their declared types, namespace provenance, and owner snapshot carriers.

Predicate: the consumer MUST preserve these as separate typed values and MUST use only the ForgetFence namespace high-water for the ForgetFence generation judgment.

Result: `VALID` when the values remain separately bound and the correct Fence high-water is used; `INVALID` when ProducerRegistrationHighWater is substituted for ForgetFenceGeneration or its high-water; `UNKNOWN` when provenance cannot be established.

Failure handling: substitution MUST invalidate the candidate regardless of numeric equality. The consumer MUST NOT merge, convert, or compare the two values as interchangeable counters.

(1.2.17 sections 5.1, 5.5, 5.9 and 9)

**R-06-15 - No local counter inference of currentness.**

Input: the proof's typed generation, high-water, namespace, and D-authoritative currentness result.

Predicate: currentness MUST be established by the D-authoritative currentness proof and ledger judgment, not by an independent comparison of locally available counters.

Result: `VALID` only when the authoritative proof and currentness judgment pass; `INVALID` when the consumer substitutes local counter comparisons for the required authoritative judgment; `UNKNOWN` when authoritative currentness is unavailable.

Failure handling: local numeric comparison MUST NOT promote a candidate to CURRENT or deliverable status. The consumer MUST block delivery when the authoritative judgment is UNKNOWN.

(1.2.17 sections 6.1 step 11 and 6.3)

**R-06-16 - Digest-domain non-substitution.**

Input: `evidence.target_set_digest`, `evidence.lineage_manifest_digest`, and `forget_fence_currentness_proof.target_set_digest`.

Predicate: `target_set_digest` MUST be compared only with the corresponding proof `target_set_digest`; `lineage_manifest_digest` MUST retain its distinct semantic identity and MUST NOT be used as a substitute.

Result: `VALID` when the target-set binding is independently established; `INVALID` when the consumer equates or substitutes the two digest fields without an explicitly declared D-authoritative binding; `UNKNOWN` when the required target-set digest or its domain cannot be verified.

Failure handling: invalid digest substitution MUST reject the candidate. An unverified relationship MUST remain UNKNOWN. The consumer MUST NOT infer `target_set_digest == lineage_manifest_digest`.

(1.2.17 sections 5.8, 5.9 and 9)

**R-06-17 - No stale-snapshot degraded fallback.**

Input: the candidate `ContextSnapshot` and the final currentness judgment produced by `build_context`.

Predicate: the candidate MUST be eligible for visibility and delivery only when its currentness judgment is `VALID`.

Result: `VALID` when the candidate passes the mandatory currentness judgment; `INVALID` when any mandatory predicate explicitly fails; `UNKNOWN` when any mandatory predicate cannot be established.

Failure handling: INVALID and UNKNOWN candidates MUST NOT be served. The consumer MUST NOT serve a previous snapshot, use a last-known-good snapshot as a degraded fallback, emit a partial snapshot, or silently retain a stale snapshot as deliverable.

(1.2.17 sections 6.2, 6.3 and 9)

## 4. Judgment order and failure handling

### 4.1 Mandatory verification order

`build_context` MUST execute the following verification sequence as a total order. Each step MUST complete with a determinate judgment or an explicit UNKNOWN outcome before the next step is evaluated. No later step may compensate for a failed earlier step.

A `ContextSnapshot` MUST NOT become visible or deliverable until the entire sequence has completed with `VALID`.

1. **Verify D Owner identity.** Establish that the proof's `owner_kind` is `"D"` and that its authenticated Owner identity is the applicable D Owner. An explicit identity mismatch is `INVALID`; inability to establish identity is `UNKNOWN`.

2. **Verify ForgetOperation reference.** Compare `evidence.forget_operation_ref` with `proof.forget_operation_ref`. A mismatch is `INVALID`; an unavailable reference is `UNKNOWN`.

3. **Verify target-set digest.** Compare `evidence.target_set_digest` with `proof.target_set_digest` in the same digest domain. A mismatch is `INVALID`; an unavailable or unverifiable digest is `UNKNOWN`.

4. **Verify Fence namespace reference.** Compare `evidence.forget_fence_namespace_ref` with `proof.forget_fence_namespace_ref` and establish that both refer to the applicable ForgetFence namespace. A mismatch or wrong namespace is `INVALID`; unresolved provenance is `UNKNOWN`.

5. **Verify decimal formats.** Validate `proof.forget_fence_generation` and `proof.forget_fence_generation_high_water` independently against `^(0|[1-9][0-9]*)$`. A malformed value is `INVALID`; an unavailable value is `UNKNOWN`.

6. **Verify evidence-generation equality.** Compare `evidence.fence_generation` with `proof.forget_fence_generation` as the same nominal ForgetFence type. A mismatch is `INVALID`; an unavailable value is `UNKNOWN`.

7. **Verify generation against its namespace high-water.** Confirm that `proof.forget_fence_generation` does not exceed `proof.forget_fence_generation_high_water`, after establishing the high-water's ForgetFence namespace provenance. An exceeded high-water or substituted ledger source is `INVALID`; unverified provenance is `UNKNOWN`.

8. **Verify Owner snapshot reference and digest.** Resolve `proof.owner_snapshot_ref` and verify `proof.owner_snapshot_digest` against the applicable D Owner snapshot. A mismatch is `INVALID`; unavailable resolution or digest verification is `UNKNOWN`.

9. **Verify anti-rollback anchor.** Resolve and validate `proof.anti_rollback_anchor_ref` against authoritative anti-rollback state. Explicit rejection is `INVALID`; inability to verify is `UNKNOWN`.

10. **Verify proof signature.** Verify `proof.signature_ref` against the identified proof and digest. Explicit signature rejection is `INVALID`; unavailable or inconclusive verification is `UNKNOWN`.

11. **Verify D Owner ledger currentness.** Obtain the authoritative currentness judgment for the exact operation, target set, namespace, and generation. An authoritative stale result is `INVALID`; an unavailable or inconclusive query is `UNKNOWN`.

12. **Verify `currentness_status`.** Evaluate the declared `proof.currentness_status` against all independently established judgments. `CURRENT` is acceptable only when every preceding check passes and the authoritative ledger judgment confirms currentness. `STALE` is `INVALID`; `UNKNOWN` remains `UNKNOWN`.

Only after all twelve steps return `VALID` MAY the candidate `ContextSnapshot` proceed to the existing authorized visibility and delivery boundary.

### 4.2 Why the order is not commutative

The required order is a dependency order, not a set of interchangeable checks. Reordering the judgments can allow evidence to pass without establishing the properties on which that evidence depends.

The following pairwise dependencies are mandatory:

1. **Owner identity before operation binding.** Operation-reference equality is meaningful only after the proof's Owner has been established. Otherwise, a proof from a different Owner could carry a matching operation reference and be incorrectly accepted as applicable.

2. **Operation binding before target-set binding.** A matching target-set digest does not establish that the proof concerns the ForgetOperation represented by the evidence. Target equality without operation identity can bind a valid digest to the wrong operation.

3. **Target-set digest before signature acceptance.** Signature verification proves integrity and authenticity of the signed content, not applicability to the candidate evidence. Verifying a well-formed signature before checking the target-set binding could accept a correctly signed proof for a different target set.

4. **Namespace verification before generation comparison.** A generation is meaningful only within its declared namespace. Comparing generation against a high-water before establishing the namespace can compare values from different Fence namespaces and produce a meaningless passing result.

5. **Decimal validation before numeric comparison.** The generation and high-water must first satisfy the nominal decimal representation. Coercing malformed values before validating their representation can erase distinctions that the contract requires the consumer to reject.

6. **Evidence-generation equality before high-water acceptance.** A proof generation below its high-water does not establish that the evidence being delivered belongs to that generation. The evidence-to-proof equality must first bind the candidate to the generation being checked.

7. **Namespace provenance before generation-versus-high-water comparison.** A numerically greater or equal high-water from the wrong ledger provides no evidence about the ForgetFence ordering. The high-water's source and namespace must be established before the comparison has meaning.

8. **Snapshot binding before anti-rollback acceptance.** An anti-rollback anchor cannot establish the integrity of the applicable Owner snapshot until the snapshot reference and digest have identified that snapshot. An anchor associated with a different snapshot is not sufficient.

9. **Anti-rollback verification before signature acceptance.** Signature validity alone does not prove that the signed proof is not an obsolete or rolled-back proof. The anti-rollback state must be established before the proof is eligible for signature-based acceptance.

10. **Signature verification before ledger currentness.** The ledger-currentness judgment must apply to an authenticated and integrity-checked proof. A currentness answer associated with unverified or substituted proof content cannot authorize the candidate.

11. **Ledger currentness before `currentness_status`.** The status field is an assertion carried by the proof, not an independent authority. Evaluating `currentness_status` before the authoritative ledger query would allow a self-declared `CURRENT` value to bypass the currentness judgment.

12. **All preceding judgments before visibility.** A locally successful subset cannot authorize delivery. Visibility before completion of the complete order creates a period in which an unverified or stale candidate may be served.

These dependencies prohibit reordering the verification sequence as an optimization or treating individual successful checks as substitutes for the complete judgment.

### 4.3 Fail-closed behavior

Every failure or unresolved result MUST produce an observable non-serving outcome. The consumer MUST preserve the distinction between `INVALID` and `UNKNOWN`, while ensuring that neither permits delivery.

| Failure condition | Required outcome |
|---|---|
| Currentness proof absent or unresolved | `UNKNOWN`; block affected snapshot from visibility and delivery |
| D Owner identity explicitly mismatched | `INVALID`; reject candidate |
| D Owner identity unavailable | `UNKNOWN`; block candidate |
| ForgetOperation reference mismatch | `INVALID`; reject candidate |
| Target-set digest mismatch | `INVALID`; reject candidate |
| ForgetFence namespace mismatch | `INVALID`; reject candidate |
| Namespace provenance unavailable | `UNKNOWN`; block candidate |
| Generation or high-water violates decimal pattern | `INVALID`; reject candidate |
| Generation or high-water unavailable | `UNKNOWN`; block candidate |
| Evidence generation differs from proof generation | `INVALID`; reject candidate |
| Generation exceeds corresponding ForgetFence high-water | `INVALID`; reject candidate |
| High-water originates from ProducerWork Registration Ledger | `INVALID`; reject candidate |
| Owner snapshot reference or digest mismatch | `INVALID`; reject candidate |
| Owner snapshot resolution or digest verification unavailable | `UNKNOWN`; block candidate |
| Anti-rollback anchor explicitly rejected | `INVALID`; reject candidate |
| Anti-rollback verification unavailable | `UNKNOWN`; block candidate |
| Proof signature explicitly rejected | `INVALID`; reject candidate |
| Signature verification unavailable | `UNKNOWN`; block candidate |
| D Owner ledger explicitly reports stale | `INVALID`; reject candidate |
| D Owner currentness query unavailable | `UNKNOWN`; block candidate |
| `currentness_status == "STALE"` | `INVALID`; reject candidate |
| `currentness_status == "UNKNOWN"` | `UNKNOWN`; block candidate |
| `currentness_status == "CURRENT"` without all independent checks passing | `INVALID` or `UNKNOWN` according to the failed or unresolved judgment; block candidate |
| `lineage_manifest_digest` substituted for `target_set_digest` | `INVALID`; reject candidate |
| Local counter comparison used to infer currentness | `INVALID`; reject candidate |
| Previous snapshot is the only available snapshot | No deliverable snapshot; report unavailable current state |
| Partial candidate is available but complete currentness is unresolved | No partial snapshot delivery; report unavailable current state |

No failure row permits serving a previous snapshot, degrading to "last known good", emitting a partial snapshot, or converting UNKNOWN to a usable state.

The consumer MUST NOT treat the absence of an authoritative answer as permission to use cached evidence or relax the currentness requirement.

**Absence of an authoritative answer is an outcome, not an error to be worked around.**

The observable outcome MUST identify the affected snapshot or reference as blocked, rejected, or unavailable, and MUST preserve the distinction between invalid evidence and unresolved currentness. The exact operational reporting mechanism remains subject to the existing canonical contracts.

## 5. Out of scope and non-claims

This document is limited to consumer-side currentness judgments in the `build_context` path. The following boundaries are explicit:

1. This document does not claim BMCP 1.2.17 is implemented. It defines obligations and does not establish implementation status.
2. This document records Owner G design-stage approval (2026-12-02). Its implementation remains Unverified and Non-Canonical.
3. This document does not replace the normative authority of the 08 protocol contract.
4. This document does not claim runtime behaviour is test-covered. Its closure conditions identify evidence required for landing but do not assert that such evidence exists.
5. This document is not a coverage matrix. Its obligation-to-carrier table is a bounded mapping of selected requirements, not a complete repository coverage assessment.
6. This document does not assert that D has issued any currentness proof, or that any particular proof reference, digest, signature, generation, or high-water exists in runtime data.
7. This document does not define D's issuance, signature, or query semantics. D remains the authority for those semantics.
8. This document does not redesign validators, schema validators, or the D Owner ledger.
9. This document does not specify producer-registration-side obligations or producer-registration evidence construction.
10. This document does not establish a new ForgetFence protocol, a new counter namespace, or a new source of currentness authority.
11. This document does not authorize consumer-side reconstruction, inference, synthesis, or replacement of D-issued evidence.
12. This document does not make `target_set_digest` and `lineage_manifest_digest` equivalent, nor does it define the canonicalization or digest domain of a D Lineage Manifest.
13. This document does not alter permission, capability, authorization, dependency registration, publication atomicity, or other independent visibility gates.
14. This document does not establish that any candidate `ContextSnapshot` is safe merely because it passes the ForgetFence currentness judgment.

Where this document and an existing canonical contract appear to differ, the canonical contract retains normative authority. This amendment MUST be reconciled against that authority before being treated as an approved specification.

## 6. Change log

2026-12-01 - Source: BMCP 1.2.17
