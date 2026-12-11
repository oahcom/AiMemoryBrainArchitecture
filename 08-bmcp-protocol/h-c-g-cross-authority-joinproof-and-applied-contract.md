---
document_metadata:
  domain: protocol
  role: design-specification
  steward: "Architecture Governance (PG2-04 candidate zero-collision contract; Owner H/C/G/D/B ratification pending; no runtime implementation asserted)"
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
        - "Issue #3367 (PG2-04); source revision 3f63f546a4313f268290abcd1398d328d57a6cdd; candidate zero-collision contract; no normative approval asserted"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Candidate pure-architecture contract authored on release/2026-12-10; Owner H/C/G/D/B ratification and implementation verification remain pending."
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
    canonical_scope: "h-c-g-cross-authority-joinproof-and-applied-contract"
    canonical_scope_id: "protocol/h-c-g-cross-authority-joinproof-and-applied-contract"
    canonical_scope_keywords:
      - "h-c-g-join"
      - "h-rj-hw-01-joinproof"
      - "scitt-rfc-9943"
      - "is-full-applied"
      - "forget-fence-currentness"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    mirrors:
      - "docs/en/08-bmcp-protocol/h-c-g-cross-authority-joinproof-and-applied-contract.md"
      - "docs/zh-CN/08-bmcp-protocol/h-c-g-cross-authority-joinproof-and-applied-contract.md"
---
# H–C–G Cross-Authority AppliedDeliveryEvidence/CSubmitOutcome Join and H-RJ-HW-01 Storage JoinProof Closure Contract (PG2-04)

> **Source revision:** `3f63f546a4313f268290abcd1398d328d57a6cdd`  
> **Tracked Issue:** `#3367` (`PG2-04`)  
> **Invariant Anchors:** `I-10`, `I-11`, `I-16`, `I-18` (strictly preserves the 24 frozen architectural invariants `I-01`–`I-24`; introduces no new invariant)  
> **Related Decisions:** `DEC-11`, `B-DEC-009`

## 1. Scope, Zero-Collision Boundary, and Upstream PR Sequencing

This standalone pure-architecture contract closes the semantic gaps tracked in Issue `#3367` (`PG2-04`)—spanning `H-RJ-HW-01` Storage `JoinProof` field closure, `phase-3.8.25` / `phase-3.8.26` C immutable ledger resolution and crash-safe reservation semantics, Layer-G `IsFullApplied` formal verification, and the four D-owned ForgetFence currentness carrier fields—without touching any locked in-flight PR file or runtime crate. It makes **no claim** of Rust/Cargo implementation, CI script modification, or Owner approval.

To maintain 100% zero file collision on `release/2026-12-11` and preserve fail-closed verification boundaries, back-porting edits into baseline files is strictly sequenced as follows:

- `08-bmcp-protocol/phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract.md`: retains `Disposition: HOLD`, `NOT_SUPPLIED MUST NOT be treated as verified`, and `Condition 6: BLOCKED / NOT_SUPPLIED` (lines 32, 56, 79) until Storage Owner supplies direct same-version manifest, schema, implementation, and verification artifacts; design text in this addendum MUST NOT be cited as closing Condition 6.
- `07-agent-integration/delivery-replay-and-currentness.md`: MUST wait until open PR `#3362` merges.
- `08-bmcp-protocol/protocol-index.md`: MUST wait until open PR `#3184` merges.
- `13-engineering-decisions/decision-register.md` (`DEC-11` and `B-DEC-009` unblocking): sequenced after Storage verification and upstream decision-register convergence so zero unverified closure is recorded.

## 2. Same-Version Manifest Binding Envelope and 12-Field D/H ↔ Storage `JoinProof` Crosswalk

### 2.1 Same-Version Manifest Binding Envelope (Condition 6 — Pending Storage Verification)

To govern future verification of `H-RJ-HW-01` Condition 6 without relying on historical comments or name similarity, every Storage `JoinProof` MUST be wrapped in a **Same-Version Manifest Binding Envelope** carrying exact cryptographic pins (Condition 6 remains `BLOCKED / NOT_SUPPLIED` and fail-closed pending Storage Owner delivery of same-version manifest, schema, implementation, and direct field-level verification evidence per `08-bmcp-protocol/phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract.md` §1/§11.7–§11.9):

- `storage_manifest_version` (`string`, SemVer) and `storage_manifest_sha256` (`hex-sha256`);
- `joinproof_schema_version` (`string`, SemVer) and `joinproof_schema_sha256` (`hex-sha256`);
- `d_control_contract_ref` (exact canonical document path + digest pin);
- `h_recovery_join_schema_version` (`string`, e.g., `1.0.2`) and `h_recovery_join_schema_sha256` (`hex-sha256`).

### 2.2 12-Field Authoritative D/H ↔ Storage `JoinProof` Crosswalk

The following normative target 1-to-1 crosswalk specifies the 12 D/H ↔ Storage `JoinProof` fields from `H-RJ-HW-01` §11.8; because Storage Owner manifest, schema, and implementation verification artifacts remain `NOT_SUPPLIED`, every Storage field path below is a normative target pending direct same-version verification and Condition 6 MUST remain `BLOCKED / NOT_SUPPLIED` (fail-closed) until all §11.9 deliverables are supplied and verified:

| # | Storage `JoinProof` Canonical Field | D/H Authoritative Field | Type | Authoritative Issuer |
|---|---|---|---|---|
| 1 | `join_proof.admission.producer_reg_high_water` | `producer_registration_high_water` | `ProducerRegistrationHighWater` (`uint64`) | Owner D |
| 2 | `join_proof.admission.producer_reg_ns_ref` | `producer_registration_sequence_namespace_ref` | `NamespaceRef` (URI) | Owner D |
| 3 | `join_proof.fence.generation_high_water` | `forget_fence_generation_high_water` | `ForgetFenceGeneration` (`uint64`) | Owner D |
| 4 | `join_proof.fence.namespace_ref` | `forget_fence_namespace_ref` | `NamespaceRef` (URI) | Owner D |
| 5 | `join_proof.fence.operation_ref` | `forget_operation_ref` | `ForgetOperationRef` | Owner D |
| 6 | `join_proof.fence.target_set_jcs_sha256` | `target_set_digest` | `Digest` (`sha256`, RFC 8785 JCS) | Owner D |
| 7 | `join_proof.lineage.manifest_sha256` | `lineage_manifest_digest` | `Digest` (`sha256`) | Owner D |
| 8 | `join_proof.owner_evidence.fence_generation` | `fence_generation` | `ForgetFenceGeneration` (`uint64`) | Owner H |
| 9 | `join_proof.owner_evidence.snapshot_ref` | `owner_snapshot_ref` | `SnapshotRef` | Owner H |
| 10 | `join_proof.owner_evidence.snapshot_sha256` | `owner_snapshot_digest` | `Digest` (`sha256`) | Owner H |
| 11 | `join_proof.owner_evidence.anti_rollback_anchor_ref` | `anti_rollback_anchor_ref` | `AnchorRef` | Owner H |
| 12 | `join_proof.fence.barrier_generation` | `barrier_generation` | `BarrierGeneration` (`uint64`) | Owner D |

### 2.3 Mandatory Tri-State `JoinProof` Verification Verdict

Verification of the manifest binding envelope and 12-field crosswalk MUST return a closed tri-state verdict:

- `VALID`: Manifest pins match, all 12 fields decode with exact type/issuer equality, and cryptographic anchors verify.
- `INVALID`: Any manifest mismatch, field divergence, signature failure, or monotonicity violation.
- `UNKNOWN`: Required manifest, anchor, or resolver state is temporarily unavailable or unresolvable.

**Fail-Closed Rule:** `UNKNOWN` MUST NOT degrade to pass-through or cached acceptance; consumers MUST block progression or escalate for authoritative re-verification (`I-10`, `I-11`).

## 3. C Immutable Ledger Resolution, SCITT Transparency Receipt, and Trust Profile Admission

### 3.1 Closed 4-State C Ledger Resolver Contract

Resolving `c_submit_outcome_ref` against the authoritative C immutable ledger MUST return exactly one of four closed states:

1. `FOUND_IMMUTABLE`: Exact immutable `CSubmitOutcome` record located, independently authenticated, and accompanied by a valid append-only **`IETF SCITT (RFC 9943)` Transparency Receipt** proving inclusion in the C transparency log. This SCITT inclusion receipt layer is strictly orthogonal to `PG2-03` outer artifact DSSE signing envelopes.
2. `NOT_FOUND`: Authoritative negative proof that no committed record exists at `c_submit_outcome_ref`.
3. `UNAVAILABLE`: Ledger or transparency log unreachable; MUST fail closed.
4. `EQUIVOCATION_DETECTED`: Conflicting digests or divergent inclusion proofs observed for the same `c_submit_outcome_ref`; MUST quarantine immediately and halt terminal progression (`I-18`).

On `FOUND_IMMUTABLE`, H MUST enforce exact field equality aligned with `08-bmcp-protocol/phase-3.8.26-h-applied-delivery-evidence-csubmitoutcome-join-addendum.md`: `c_outcome_record_ref == record_ref`, `c_outcome_record_sequence == record_sequence`, `c_outcome_payload_digest == payload_digest`, `final_request_boundary_id == FinalRequestBoundaryRef`, and (when present) `ActualInferenceRequestId == inference_request_id`.

### 3.2 `TrustProfileRegistryEntry` Production Admission Redline

Production cross-authority joins MUST admit ONLY trust profiles whose registry state is `REGISTERED_ACTIVE`. Any entry marked `PROPOSED_NOT_REGISTERED`, `REVOKED`, or `EXPIRED` MUST be rejected fail-closed before signature verification or join evaluation.

## 4. Crash-Safe 4-State Reservation Ledger and `PG2-01` Side-Effect Safety Interlock

### 4.1 Crash-Safe Reservation State Machine

To eliminate crash-window split-brain between reservation and commit (`I-16`, `I-18`), the durable replay/reservation ledger MUST enforce four states:

- `ABSENT` → `RESERVED_IN_FLIGHT` (atomic durable reservation before any external dispatch) → `COMMITTED_TERMINAL` (immutable terminal outcome with `c_submit_outcome_ref`), plus explicit duplicate-request branch `SAME_DIGEST_REPLAY` (identical idempotency key and canonical declaration digest).

### 4.2 Normative `SAME_DIGEST_REPLAY × SIDE_EFFECT_UNKNOWN` Interlock Truth Table

Aligned strictly with `PG2-01` (`C-DEC-003`), when a prior attempt is classified as `SIDE_EFFECT_UNKNOWN`, blind re-execution via `SAME_DIGEST_REPLAY` is strictly prohibited:

| Reservation State | Prior `SideEffectStatus` | C Ledger Resolution | I/D Dual-Callback Gate | Mandatory Disposition |
|---|---|---|---|---|
| `COMMITTED_TERMINAL` | Any | `FOUND_IMMUTABLE` | Both `True` | Return original committed result ref (`SAME_DIGEST_REPLAY`) |
| `COMMITTED_TERMINAL` | Any | `FOUND_IMMUTABLE` | Either `False` or `Unknown` | Fail-closed; suppress disclosure (`I-10`, `I-11`) |
| `RESERVED_IN_FLIGHT` | `SIDE_EFFECT_UNKNOWN` | `FOUND_IMMUTABLE` | Both `True` | Converge directly to `COMMITTED_TERMINAL`; MUST NOT re-execute |
| `RESERVED_IN_FLIGHT` | `SIDE_EFFECT_UNKNOWN` | `NOT_FOUND` | Any | **BLOCK re-execution**; quarantine for reconciliation (`SIDE_EFFECT_UNKNOWN` forbids blind replay) |
| `RESERVED_IN_FLIGHT` | `PROVEN_NONE` | `NOT_FOUND` | Both `True` | Permitted to re-execute under fresh attempt token |
| Any | Any | `UNAVAILABLE` or `EQUIVOCATION_DETECTED` | Any | Fail-closed; MUST NOT execute or advance terminal state |

Every disclosure or terminal advancement MUST pass the **I/D dual-callback gate** (`verify_current_i_replay_authorization` AND `verify_current_d_forget_fence`, both returning `True` in their independent authority domains).

## 5. Layer-G `IsFullApplied` Five-Conjunct Formal Predicate

To guard `I-10`, `I-11`, and `I-18` without introducing any ambiguous `Accepted` intermediate terminal state, Layer-G defines `IsFullApplied(d)` as the strict five-way conjunction:

$$
\text{IsFullApplied}(d) \iff C_1(d) \land C_2(d) \land C_3(d) \land C_4(d) \land C_5(d)
$$

1. **$C_1(d)$ — Valid `AppliedDeliveryEvidence`:** Duplicate-key-free JSON parsing (`object_pairs_hook`), closed schema conformance, and `REGISTERED_ACTIVE` trust-profile signature verification succeed.
2. **$C_2(d)$ — Immutable `CSubmitOutcome` Match:** C ledger resolution returns `FOUND_IMMUTABLE` with a verified `RFC 9943` SCITT inclusion receipt and exact 5-field equality.
3. **$C_3(d)$ — `JoinProof == VALID`:** Same-version manifest binding envelope and all 12 D/H ↔ Storage fields verify as `VALID` (`INVALID` and `UNKNOWN` evaluate to `False`).
4. **$C_4(d)$ — ForgetFence Currentness Verified:** All four D-owned currentness carrier fields resolve as `CURRENT` and the `RFC 8785 JCS` `target_set_digest` matches the exact operation target set.
5. **$C_5(d)$ — I/D Dual-Callback Confirmation:** Both `verify_current_i_replay_authorization` and `verify_current_d_forget_fence` return `True`.

**Non-Introduction Proof (`No Accepted State`):** Because `IsFullApplied(d)` is a total boolean predicate over `{C_1..C_5}`, any delivery failing one or more conjuncts remains non-terminal (`PENDING_OR_BLOCKED` / `REJECTED_FAIL_CLOSED`). No intermediate `Accepted` terminal state exists or MAY be introduced.

## 6. D-Owned 4-Field ForgetFence Currentness Carrier and RFC 8785 JCS Target-Set Digest

Closing `07-agent-integration/delivery-replay-and-currentness.md` §3, every delivery payload and resulting Applied evidence MUST carry all four D-owned ForgetFence currentness references unchanged (delivery MUST NOT mint or alter them):

1. `forget_fence_currentness_proof_ref` (`URI`): Immutable reference to D's signed currentness proof object.
2. `forget_fence_currentness_proof_digest` (`hex-sha256`): Exact SHA-256 digest of the canonical proof object.
3. `forget_fence_namespace_ref` (`URI`): Authoritative D ForgetFence namespace identifier matching the operation scope.
4. `forget_fence_generation_high_water` (`uint64`): Monotonic ForgetFence generation high-water bound at proof issuance.

**Canonical Target-Set Digest (`RFC 8785 JCS`):** The operation's exact affected target set MUST be represented as a deduplicated JSON array of canonical target identifier strings sorted strictly in ascending `UTF-8` byte lexicographical order (raw unsigned byte sequence comparison; implementations MUST NOT use UTF-16 code-unit or locale-dependent collations), serialized per **`RFC 8785` (JSON Canonicalization Scheme, JCS)**, and hashed with `SHA-256` to produce `target_set_digest`. Consumers MUST compare the operation's computed `target_set_digest` against the proof's `target_set_digest`; `lineage_manifest_digest` MUST NOT substitute for `target_set_digest`.

## 7. Falsifiable Acceptance Checklist and External Standards

- [ ] `H-RJ-HW-01` Condition 6 remains `BLOCKED / NOT_SUPPLIED` (fail-closed, pending verification) until Storage Owner supplies same-version manifest, `JoinProof` schema, implementation/conformance fixture, and reproducible verification results for all 12 `NOT_SUPPLIED` D/H ↔ Storage `JoinProof` fields with same-version manifest pins and tri-state (`VALID` / `INVALID` / `UNKNOWN`) fail-closed semantics.
- [ ] C immutable ledger 4-state resolver (`FOUND_IMMUTABLE` / `NOT_FOUND` / `UNAVAILABLE` / `EQUIVOCATION_DETECTED`), `RFC 9943` SCITT transparency receipt layer (orthogonal to `PG2-03` DSSE), and `TrustProfileRegistryEntry` (`REGISTERED_ACTIVE` only) are verifiable.
- [ ] Crash-safe 4-state reservation ledger and `SAME_DIGEST_REPLAY × SIDE_EFFECT_UNKNOWN` interlock truth table align with `PG2-01` (`C-DEC-003`) with zero contradiction.
- [ ] Layer-G `IsFullApplied` 5-conjunct predicate explicitly proves no `Accepted` intermediate terminal state is introduced.
- [ ] All 4 D-owned ForgetFence currentness carrier fields and `RFC 8785 JCS` `target_set_digest` rules are closed.
- [ ] Zero locked PR files modified (`#3354`, `#3362`, `#3184`, `#3240` sequencing explicitly recorded).

**Authoritative External Standards:** IETF SCITT Architecture (`RFC 9943`, `https://www.rfc-editor.org/info/rfc9943/`), IETF RATS Architecture (`RFC 9334`, `https://www.rfc-editor.org/info/rfc9334/`), W3C PROV-DM (`https://www.w3.org/TR/prov-dm/`), JSON Canonicalization Scheme (`RFC 8785`, `https://www.rfc-editor.org/info/rfc8785/`), and IETF Idempotency-Key HTTP Header Field (`https://datatracker.ietf.org/doc/html/draft-ietf-httpapi-idempotency-key-header`).
