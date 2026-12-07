---
document_metadata:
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
    canonical_status: Non-Canonical
    canonical_scope: "Cross-owner Applied evidence, immutable source facts, and derived delivery observation contract"
    canonical_scope_id: "agent-integration/applied-evidence-contract"
    canonical_scope_keywords:
      - applied-evidence
      - cross-owner
      - context-version
      - delivery-attempt
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "07-agent-integration/applied-evidence-contract.md"
    en: "docs/en/07-agent-integration/applied-evidence-contract.md"
    zh-CN: "docs/zh-CN/07-agent-integration/applied-evidence-contract.md"
---
# C/G Applied Evidence Contract
Decision ID: APPLIED-EVIDENCE-01
Authority: user-authorized operator (delegated by account owner)
Date: 2026-11-26
Owners: C (inference-boundary attestation), G (delivery projection), H (protocol/adapter receipt)
Issues: #1124, #1135, #1180
Status: Direction decided; exact-version C/G/H acceptance pending.

## State ownership and projection
C/H own evidence of what the Adapter actually did at the inference boundary. G owns desired ContextVersion and the G DeliveryIntent/Delivery projection. G must not manufacture Applied from local persistence.

Mapping:
- G Prepared: durable DeliveryIntent exists for an exact ContextVersion.
- G Delivered: payload handoff/transport receipt exists; this does not imply C/H Accepted or Applied.
- C/H Received: Adapter instance received payload; G may store receipt metadata, never Applied.
- C/H Accepted: Adapter validated and accepted payload for application. G retains this as distinct attempt metadata; no additional G lifecycle state is required.
- G Applied: allowed only after G verifies a valid C/H AppliedAttestation for the exact DeliveryAttempt and ContextVersion at the final inference boundary.
- Rejected/Expired/Superseded remain distinct. Timeout/lost ACK is Unknown/Pending, never Applied and not an inferred rejection.

Delivery ID identifies the logical delivery; DeliveryAttempt ID identifies one concrete attempt. Retry creates a new Attempt ID under the same Delivery ID. Supersession creates a new logical Delivery ID or explicit successor relation. Attempt evidence is never overwritten.

## Minimum immutable AppliedAttestation record
~~~yaml
evidence_schema: "applied-attestation/v1"
attestation_id: "<stable unique ID>"
delivery_id: "<logical delivery ID>"
delivery_attempt_id: "<unique attempt ID>"
context_id: "<Context ID>"
context_session_id: "<Context Session ID>"
context_version_id: "<immutable ContextVersion ID>"
context_version_sequence: 42
snapshot_digest:
  algorithm_profile: "<approved canonical digest profile>"
  value: "<digest of exact canonical ordered snapshot bytes>"
managed_region_id: "<managed region identifier>"
managed_region_digest:
  algorithm_profile: "<approved digest profile>"
  value: "<digest of effective managed-region contents>"
agent_instance_id: "<Agent instance>"
adapter_id: "<Adapter>"
adapter_instance_id: "<Adapter instance>"
inference_boundary_id: "<final inference boundary>"
inference_request_id: "<specific inference request>"
applied_at: "<UTC timestamp>"
issuer:
  principal_id: "<authenticated issuer>"
  key_id: "<verification key reference>"
  signature: "<signature or immutable verifier receipt reference>"
verification:
  result: "VERIFIED"
  verifier_id: "<verifier identity>"
  verified_at: "<UTC timestamp>"
~~~

The exact cryptographic algorithm, key lifecycle and transport encoding remain subject to I/H security and protocol specifications. Until those profiles are pinned and independently verifiable, evidence is CANDIDATE and cannot be treated as verified Applied proof. The attestation binds all identity fields to the DeliveryIntent/Attempt and binds both digests to the exact ContextVersion and actual managed inference region. Numeric version alone is insufficient.

## Evidence authority and location
- C/H produce and retain the immutable attestation at the Adapter/inference-boundary evidence source.
- G durably stores an immutable reference and verification outcome in its DeliveryAttempt ledger keyed by (Delivery ID, Attempt ID); G Applied is a projection of verified evidence.
- Attestation digest and issuer/verifier references are retained for audit/replay. G may cache the projection but is not the source of inference truth.
- H transport ACK/receipt and C Adapter Accepted are separate records and cannot be relabeled Applied.
- Local file write, in-memory update, snapshot persistence or Adapter-side storage proves only Stored/Materialized (and possibly Received), never final inference-boundary Applied.

## Verification rules
Before projecting Applied, G verifies: Delivery ID and Attempt ID; Context ID/Session/immutable Version ID/sequence; snapshot digest; Agent/Adapter/instance identities; final boundary and inference request; managed-region ID/digest against actual contents; issuer authenticity/signature or verifier receipt under a pinned security profile; and non-stale status against current Context head, attempt, supersession and Forget/revocation state.

Missing, malformed, mismatched, unverifiable or stale evidence yields Unknown/Rejected according to failure class, never Applied. Historical evidence remains immutable; current-use validity is recomputed.

## Reviewer PASS/FAIL
- AP-01 PASS iff Applied requires C/H attestation from final inference boundary; else FAIL.
- AP-02 PASS iff attestation binds logical Delivery ID and unique Attempt ID; else FAIL.
- AP-03 PASS iff Context/session/immutable Version ID+sequence/snapshot digest match DeliveryIntent; else FAIL.
- AP-04 PASS iff Agent/Adapter/instance/boundary/request identities are bound and validated; else FAIL.
- AP-05 PASS iff managed-region identity and digest are included and verified against actual contents; else FAIL.
- AP-06 PASS iff issuer authenticity and verifier evidence are independently checkable under a pinned security profile; else FAIL.
- AP-07 PASS iff local persistence/materialization/receipt cannot be reported as Applied; else FAIL.
- AP-08 PASS iff Received and Accepted remain distinct from G Delivered and Applied, with Accepted retained as attempt metadata; else FAIL.
- AP-09 PASS iff Unknown/lost ACK stays pending/unknown and retries use distinct Attempt IDs; else FAIL.
- AP-10 PASS iff G Applied is only a projection/reference to immutable C/H evidence and current-use validity is invalidated by supersession/Forget/revocation; else FAIL.
- AP-11 PASS iff EN/ZH-CN mirrors are semantically equivalent; else FAIL.
- AP-12 PASS iff comments exist on #1124/#1135/#1180 and all remain OPEN; else FAIL.

## Authority boundary
C owns inference-boundary truth; H owns protocol transport/receipt; G owns desired Context and delivery projection; I owns identity/trust/key policy; D owns ForgetFence authority. This decision does not add a G lifecycle state, define BMCP wire values, select a cryptographic algorithm or authorize implementation. #1124, #1135 and #1180 remain OPEN until their criteria and required Owner acceptance are satisfied. No runtime/product code, tests, schemas, validators, workflows, deployment or production state is changed.

## Bug-05 cross-owner Applied evidence addendum

This addendum converges Bug-05 while retaining every historical section, security constraint, interface question, metric, and acceptance scenario above. Where legacy wording conflicts with this addendum's explicit Bug-05 ownership, identity, derived-view, or ACK rules, only that conflicting wording is superseded for Bug-05; no other historical constraint is removed or relaxed.


Decision ID: APPLIED-EVIDENCE-02  
Status: DECIDED architecture contract; exact-version C/G/H acceptance and formal approval remain Under-Review.  
Owners: C — inference-boundary truth and AppliedAttestation; H — transport and Adapter receipts; G — ContextVersion, DeliveryIntent, verification, and read-only projection.  
Tracking: #2911 (Bug-05). Companion: [Inference Boundary Model](inference-boundary-model.md). Bilingual mirrors: [English](applied-evidence-contract.md) and [简体中文](../../zh-CN/07-agent-integration/applied-evidence-contract.md).

### 1. Purpose and normative authority

The canonical source document and `07-agent-integration/inference-boundary-model.md` are the sole normative architecture authorities for the Bug-05 Applied evidence chain. The former governs cross-owner evidence ownership, identity, ACK arbitration, recovery, and the derived observation view; the latter defines the inference boundary at which C may attest application. Their `docs/en/` and `docs/zh-CN/` counterparts are synchronized language mirrors, not competing authorities.

Applied means that the exact managed ContextVersion was materialized in the managed region at the agreed inference assembly/commit boundary for a specific inference invocation. Delivery, transport handoff, receipt, validation/acceptance, local persistence, snapshot storage, transaction commit, or model response alone is not Applied. Applied does not prove model attention, comprehension, recall, or behavioral compliance.

This is an architecture contract only. It does not claim runtime implementation, cryptographic profile selection, test execution, or production conformance.

### 2. Three independent source-of-truth owners

| Owner | Exclusive original-fact authority | Permitted G projection input | Prohibited substitution |
|---|---|---|---|
| C — Core Brain / inference boundary | Actual inference-boundary outcome; immutable AppliedAttestation and boundary rejection/failure evidence | C-issued attestation or failure evidence, independently verified by G | H cannot issue or impersonate C's inference-boundary attestation; G cannot manufacture it |
| H — Protocol / Adapter | Transport handoff, transport receipt, Adapter receipt, Accepted/Rejected protocol outcomes, attempt-scoped transport facts | H-issued receipt references and authenticated protocol outcomes | H receipts or Accepted cannot be relabeled Applied |
| G — Agent integration / Context | Desired ContextVersion, uniquely created/signed DeliveryIntent, logical delivery and attempt ledger, independent evidence validation, read-only derived projection | G's own intent/version facts plus independently verified C/H evidence | G's persistence, cache, transaction commit, or projection cannot replace C/H original facts |

C, H, and G retain their original facts independently and immutably. No owner overwrites another owner's record, and no derived view becomes a fourth source of truth. G may retain immutable references, provenance, verification outcomes, and projection snapshots; it must not rewrite or synthesize source-owner evidence.

### 3. Identity and immutable evidence binding

A concrete delivery attempt is identified by the complete tuple:

`(delivery_id, attempt_id, context_version_id)`

- `delivery_id` identifies the logical delivery intent.
- `attempt_id` identifies one concrete dispatch/retry attempt under that delivery.
- `context_version_id` identifies the immutable ContextVersion targeted by that attempt.
- All three values are mandatory, stable, non-empty, and bound into every source fact, receipt, attestation, verification record, and projection.
- Same content or digest with a different tuple is a different delivery attempt; content equality never merges identities.
- A retry after a prior attempt or terminal outcome receives a fresh `attempt_id`; the logical `delivery_id` may remain when retrying the same intent.
- A new logical intent for a successor ContextVersion receives a new `delivery_id` or an explicit immutable successor relation.

An AppliedAttestation must bind, at minimum, the tuple above plus context identity/session, immutable version sequence, exact snapshot digest and digest profile, managed-region identity and digest, Agent/Adapter/instance identity, final inference-boundary identity, inference request or unique boundary invocation identity, applied time, authenticated C issuer/key reference, signature or immutable verifier receipt, and independent verification result. Numeric version alone is insufficient. Until the applicable cryptographic and key-verification profile is pinned and independently checkable, evidence remains candidate/unverified and cannot produce an effective Applied projection.

### 4. Eight-state read-only derived observation view

The following eight values are a derived observation view, not a new authoritative write-side state machine. Each view is reconstructed from immutable owner facts and G's verification record.

| Derived view | Sole source fact / trigger | Identity and meaning | Permitted next observation |
|---|---|---|---|
| `DeliveryIntended` | G-created and G-maintained DeliveryIntent | Binds `delivery_id + context_version_id`; C supplies context input but is not a co-issuer of DeliveryIntent | `Dispatched` or `Unknown` |
| `Dispatched` | H transport handoff record | Full three-part tuple; proves handoff only | `Received`, `ApplyFailed`, or `Unknown` |
| `Received` | H-issued Transport/Adapter Receipt | Full tuple; G stores only the immutable receipt reference | `Verified`, `ApplyFailed`, or `Unknown` |
| `Verified` | H Accepted/validation receipt plus G independent boundary/evidence validation | Full tuple; identity, version, digest, provenance, signature/profile, and security policy pass | `Applied`, `ApplyFailed`, or `Unknown` |
| `Applied` | C-issued immutable AppliedAttestation, independently verified by G | Full tuple; exact target version was materialized at the final inference boundary; positive terminal fact for this attempt | Remains historical Applied; may receive a separate supersession relation |
| `ApplyFailed` | C boundary failure/rejection, H transport/Adapter rejection, or G explicit validation failure | Full tuple; terminal failure observation; historical lower-level receipts remain in source logs | Remains terminal for this attempt |
| `Unknown` | Timeout, lost ACK, incomplete evidence, or restart without recoverable terminal proof | Uncertainty marker, not a mutually exclusive terminal fact and never inferred Applied | May converge only on a valid, fully bound terminal fact |
| `SupersededByNewerVersion` | A newer ContextVersion in the same scope reaches verified Applied | Cross-version relationship attached to the old version/attempt; does not rewrite its original history | Historical relationship remains; it does not erase old evidence |

`Unknown` is uncertainty, not rejection and not a terminal lock. `SupersededByNewerVersion` is a cross-version relation, not an attempt lifecycle state. A historical Applied fact remains historically true for its exact invocation even when a newer version is now current; current-use eligibility is separately evaluated against the current version, revocation, and retention rules.

### 5. TerminalConflict — read-only fail-closed override

If mutually exclusive terminal original facts are observed for the same complete tuple (for example, C's AppliedAttestation and a terminal ApplyFailed fact), both facts remain in their respective owner logs, immutable and independently attributable.

The derived view adds the read-only override marker `TerminalConflict` over the eight-state view. It is not a ninth ordinary lifecycle state and is not an owner-issued fact.

When `TerminalConflict` is present:

1. Freeze the derived output for that tuple; expose the conflict explicitly.
2. Fail closed: do not project or release an effective/usable Applied result.
3. Never resolve by arrival order, last-write-wins, source priority guessed after the fact, or silent overwrite.
4. Preserve all conflicting source facts and their provenance for audit.
5. Permit progress only after explicit conflict audit/resolution and a new delivery attempt with a fresh `attempt_id`; the conflicted attempt remains frozen.

No timeout, retry, cache refresh, or newer lower-level ACK may clear this marker.

### 6. Seven idempotency, concurrency, late-ACK, and recovery rules

1. **Complete identity:** Every ACK and proof must carry the complete `delivery_id + attempt_id + context_version_id` tuple. Missing or partial identity is rejected.
2. **Duplicate idempotency:** Repeated ACKs with the same tuple and same fact type return the same logical projection and do not duplicate accounting or source facts. Concurrent duplicates have the same outcome.
3. **Deterministic arbitration:** Concurrent or out-of-order ACKs are reconciled by source-fact certainty and monotonic version relation, never arrival time. Terminal C/H/G evidence outranks `Verified`, which outranks `Received`, which outranks `Dispatched`; a lower-level late ACK cannot roll back an established terminal fact.
4. **Old-version isolation:** A late ACK for an older ContextVersion is appended only to that old tuple's immutable history. It cannot move the current newer-version projection backwards or replace the newer version.
5. **Restart epoch isolation:** A process restart establishes a monotonically increasing recovery epoch or issues a fresh `attempt_id`. ACKs from pre-restart attempts remain bound to the old attempt and cannot be merged into the new attempt.
6. **Unknown convergence:** `Unknown` converges to `Applied` or `ApplyFailed` only after a valid terminal original fact is received, fully bound to the tuple, authenticated, and independently verified. Timeout alone never promotes it.
7. **Fail-closed evidence admission:** Missing tuple fields, mismatched version/digest/identity, invalid signature or issuer binding, unverifiable security profile, stale/revoked evidence, or unauthorized source causes rejection before it enters the accepted source-fact set; rejected evidence changes neither immutable owner facts nor the derived view.

### 7. Phase 1 acceptance contract — A5-1 through A5-7

| ID | Required input | Required result | Fail / fail-closed condition | Concurrency and recovery |
|---|---|---|---|---|
| A5-1 Authority separation | C boundary proof, H transport/Adapter receipt, G DeliveryIntent; rebuild projection | C alone issues AppliedAttestation; H alone owns transport/Adapter receipts; G validates and projects read-only; facts never overwrite | H impersonates C; G fabricates Applied; projection overwrites facts or becomes write-side authority | Any replay order rebuilds the same result |
| A5-2 Duplicate ACK idempotency | Same tuple and same Applied ACK delivered twice | Second ACK returns identical projection; no duplicate fact/accounting | Duplicate record or state jump | Concurrent duplicates remain idempotent |
| A5-3 Race and late ACK arbitration | Old-version ACK, lower-level Received ACK, terminal Applied ACK in arbitrary order | Source-fact certainty and monotonic version order determine output | Late lower-level ACK rolls back Applied; old version replaces current version | Result independent of arrival order |
| A5-4 Lost ACK and Unknown convergence | Terminal ACK lost, then valid terminal proof replayed | During loss show Unknown; after valid proof converge to Applied/ApplyFailed | Timeout inferred as Applied; Unknown made permanently unrecoverable | Old/new attempt IDs isolated after restart |
| A5-5 Same-content distinct identity | Two identical payloads with different delivery/attempt identity | Track as independent attempts with separate facts and projections | Merge solely by content hash | Each attempt converges independently |
| A5-6 Reject missing boundary evidence | ACK missing tuple member or carrying mismatched version/invalid provenance | Fail-closed rejection; no source-fact or projection mutation | Invalid ACK admitted or contaminates view | Rejection is idempotent |
| A5-7 Same-identity terminal conflict | AppliedAttestation and mutually exclusive ApplyFailed for the same tuple, sequentially or concurrently | Preserve both facts; overlay read-only TerminalConflict; freeze output; never release effective Applied | Last-write-wins, ninth ordinary state, silent overwrite, or Applied still released | Audit then retry only with a fresh attempt_id |

These seven criteria are mandatory Phase 1 deliverables. The table specifies architecture acceptance; it does not claim that runtime tests have been implemented or executed.

### 8. Six practical engineering questions — normative answers

1. **What is the deduplication key?** The complete tuple `delivery_id + attempt_id + context_version_id`, not payload bytes, digest, or delivery ID alone.
2. **What if duplicate ACKs race?** Same tuple and fact type are idempotent; the projection is deterministic and accounting occurs once.
3. **What if ACKs arrive out of order?** Rebuild from immutable source facts using certainty ordering and monotonic ContextVersion ordering; arrival time never wins.
4. **What happens after restart?** Establish a new recovery epoch or fresh attempt ID; old ACKs stay attached to the old attempt and cannot satisfy the new attempt.
5. **What if Applied and ApplyFailed both exist?** Preserve both source facts, add TerminalConflict, freeze derived output, and fail closed; audited recovery requires a new attempt ID.
6. **Can storage or transaction success prove Applied?** No. It proves only the relevant persistence/commit fact. Applied requires C's final-boundary attestation plus G's independent verification.

### 9. Explicit non-goals and cross-bug boundaries

- JF-10 advanced extensions are excluded from this contract and remain Phase 2 candidates.
- BMCP protocol-version lifecycle and Bug-06 are excluded. This contract concerns ContextVersion and delivery attempts only.
- Cross-authority transaction commit success (Bug-08 scope) is not Applied evidence. A committed memory write proves persistence, not that an Agent used the version at inference.
- No wire enum, cryptographic algorithm, key lifecycle, runtime implementation, test harness, deployment, or production behavior is selected or asserted here.
- No source owner's original-fact store is replaced by the eight-state derived view.

### 10. Change control and traceability

Any semantic change requires paired updates to the English source, English mirror, and Chinese mirror in the same change set, plus corresponding updates to the companion inference-boundary document. Stable identifiers and state tokens are not translated. Formal C/G/H acceptance and governance approval remain open until separately evidenced; translation does not grant approval.
