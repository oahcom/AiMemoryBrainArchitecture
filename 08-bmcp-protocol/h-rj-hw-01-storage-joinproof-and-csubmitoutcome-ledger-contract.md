---
document_metadata:
  domain: "protocol"
  role: "design-specification"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #3631 (PG6-04): RecoveryJoinToStorageJoinProofCrosswalkV1, ProductionCSubmitOutcomeLedgerResolverV1, and CrashSafeDeliveryReservationProtocolV1"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-Arch Stage-1 normative contract resolving Issue #3631 (PG6-04); runtime conformance remains OPEN/Unverified."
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
    canonical_status: "Canonical"
    canonical_scope: "Strict 1.0.2 RecoveryJoin->StorageJoinProof crosswalk, 5-step DSSE+Merkle+WAL CSubmitOutcome resolver forbidding dev in-memory resolver, and 6-state crash-safe reservation"
    canonical_scope_id: "protocol/h-rj-hw-01-storage-joinproof-csubmitoutcome-ledger"
    canonical_scope_keywords:
      - "h-rj-hw-01"
      - "storage-joinproof"
      - "csubmitoutcome-ledger"
      - "pg6-04"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: null
    en: "docs/en/08-bmcp-protocol/h-rj-hw-01-storage-joinproof-and-csubmitoutcome-ledger-contract.md"
    zh-CN: "docs/zh-CN/08-bmcp-protocol/h-rj-hw-01-storage-joinproof-and-csubmitoutcome-ledger-contract.md"
  steward: "Owner H (Primary: BMCP Protocol), Owner A, Owner C, Owner D, Owner G, Owner I"
---

# `H-RJ-HW-01` `StorageJoinProof` Crosswalk, Production `CSubmitOutcome` Ledger Resolver, and Crash-Safe Reservation Contract (`PG6-04`)

> **Status**: `Under-Review` / `Unverified` (Pure-Architecture Stage-1 Normative Contract for Issue `#3631` / `PG6-04`)
> **Primary Owner**: Owner H (BMCP Protocol) | **Joint Sign-Off**: Owner A, Owner C, Owner D, Owner G, Owner I
> **Bound Invariants**: `I-10`, `I-16`, `I-18`, `I-20`, `I-22`, `I-23`, `I-24` (explicitly does **not** introduce `I-25`)

## 1. Purpose, Scope, Authority Boundaries, and Non-Claims

### 1.1 Problem Statement and Baseline Anchors

Audit of `08-bmcp-protocol/phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract.md` (L30–33, L68–69, L1136, L1167, L1372–1393) and its adjacent addenda `08-bmcp-protocol/phase-3.8.25-h-applied-delivery-evidence-hardening-addendum.md` (L28–29, L38) and `08-bmcp-protocol/phase-3.8.26-h-applied-delivery-evidence-csubmitoutcome-join-addendum.md` (L7, L38) identified three unclosed production-grade recovery and delivery gaps:

1. **Unpinned `RecoveryJoin` -> `StorageJoinProof` crosswalk**: Lack of a strict `"1.0.2"` version pin and `crosswalk_manifest_sha256` binding leaves cursor types vulnerable to drift and `applied_forget_fence_gen` vulnerable to regression.
2. **Unbanned development in-memory resolver**: `InMemoryInjectedCSubmitOutcomeResolver` lacks a normative production prohibition, and `CSubmitOutcome` resolution lacks a mandatory 5-step DSSE PAE + RFC 9162 Merkle inclusion/consistency + WAL-fsync anti-replay ledger verification chain.
3. **Missing crash-safe delivery reservation state machine**: Recovery windows lack a split-brain-resistant outbox/WAL state machine, allowing unauthorized `TRANSPORT_ACKED -> FULL_APPLIED` promotion (violating `I-10`/`I-18`) or late redelivery re-entry.

### 1.2 Non-Overlapping Boundaries and Two-Stage Landing

- **Stage 1 (this contract, zero file collision)**: Standalone normative specification at `08-bmcp-protocol/h-rj-hw-01-storage-joinproof-and-csubmitoutcome-ledger-contract.md` with 1:1 bilingual mirrors under `docs/en/` and `docs/zh-CN/`. Zero edits to `crates/**` and zero edits to `phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract.md`.
- **Stage 2 (deferred minimal back-link)**: After overlapping PRs targeting `08-bmcp-protocol/phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract.md` merge, a follow-up Stage-2 change adds a minimal cross-reference pointing from `phase-3.8` Condition 6 / remaining blockers to this contract.
- **Explicit Delegations**:
  - Early H-C-G join overview is delegated to `PG2-04` (Issue `#3367`).
  - `IndexWatermark` continuity is delegated to `SR18-02` (Issue `#3440`).
- **Owner Authority Separation**:
  - **Owner H** owns BMCP protocol envelope verification, crosswalk validation, H Production Trust Root DSSE verification, the WAL-fsync anti-replay ledger, and the crash-safe reservation state machine.
  - **Owner D** exclusively owns canonical `ForgetFence` generation (`forget_fence_generation_high_water`) and `StorageJoinProof` storage-side evidence; H consumes and validates D-authoritative evidence without minting or mutating D fences.
  - **Owner C** exclusively owns `CSubmitOutcome` `1.0.1` immutable record semantics (`Outcome`, `SideEffectStatus`, `issuer_authority_ref`, `sequence_namespace_ref`); H verifies exact field equality without rewriting C semantics.
  - **Owner I** exclusively owns current replay authorization (`PermissionEpoch`, issuer/key status, principal/delegation, audience, scope) and global Forget Completion policy.
  - **Owner G** exclusively owns `FULL_APPLIED` consumer acceptance semantics (`I-10`, `I-18`).
  - **Owner A** owns cross-owner invariant and architecture boundary conformance.

### 1.3 Tri-State Evaluation Semantics and Non-Claims

This contract inherits the tri-state evaluation rules of `phase-3.8` (`VALID`, `INVALID`, `UNKNOWN`):
- `UNKNOWN` MUST NOT be treated as `VALID` (always fail-closed).
- `NOT RUN` MUST NOT be treated as `PASS`.
- `NOT_SUPPLIED` MUST NOT be treated as verified.
- `ADVANCEABLE` MUST NOT be represented as `CLOSED`.
- **Non-Claims**: This document is a pure-architecture normative specification only. It does not claim runtime implementation, Rust crate changes, exact-head runtime conformance, live C/D/I ledger deployment, Owner sign-off, human R3 approval, or production activation.

---

## 2. `RecoveryJoinToStorageJoinProofCrosswalkV1` (`I-20`)

`RecoveryJoinToStorageJoinProofCrosswalkV1` locks the deterministic, fail-closed field mapping between BMCP `RecoveryJoin` records and storage-layer `StorageJoinProof` artifacts.

### 2.1 Normative Field Schema

| Field | Type | Normative Constraint | Fail-Closed Error on Violation |
| --- | --- | --- | --- |
| `crosswalk_version` | `string` | MUST equal literal `"1.0.2"`. Semver ranges, prefix matches, and fallback defaults are forbidden. | `ERR_RJ_LEDGER_MANIFEST_MISMATCH` |
| `crosswalk_manifest_sha256` | `hex64` | Lowercase 64-char SHA-256 digest of the canonical pinned crosswalk manifest. MUST match the verifier's pinned manifest digest verbatim. | `ERR_RJ_LEDGER_MANIFEST_MISMATCH` |
| `applied_forget_fence_gen` | `u64` | Strict unsigned 64-bit integer. MUST satisfy `applied_forget_fence_gen >= forget_fence_generation_high_water` (`I-20`). Implicit casts (string/float/signed) and default `0` fills are forbidden. | `ERR_RJ_LEDGER_CURSOR_TYPE_DRIFT` (type) / `ERR_RJ_LEDGER_FENCE_REGRESSION` (regression) |
| `forget_fence_generation_high_water` | `u64` | D-authoritative high-water fence generation consumed for monotonicity comparison (`I-20`). Missing or non-`u64` fails closed. | `ERR_RJ_LEDGER_PROOF_FIELD_MISSING` / `ERR_RJ_LEDGER_CURSOR_TYPE_DRIFT` |
| `cursor_profile` | `enum` | MUST equal literal `"MONOTONIC_EPOCH_SEQ_U64"`. | `ERR_RJ_LEDGER_CURSOR_TYPE_DRIFT` |
| `cursor_tuple` | `[u64; 5]` | Strict 5-tuple `(epoch_id, partition_id, sequence_no, commit_lsn, fence_gen)` where every element is a strict `u64` ordered lexicographically. | `ERR_RJ_LEDGER_PROOF_FIELD_MISSING` (arity/missing) / `ERR_RJ_LEDGER_CURSOR_TYPE_DRIFT` (non-`u64`) |
| `merkle_inclusion_proof` | `object` | RFC 9162 inclusion proof containing `transparency_log_id: string`, `tree_size: u64`, `leaf_index: u64`, `leaf_hash: hex64`, `audit_path: Vec<hex64>`, `root_hash: hex64`, `sth_signature: bytes`, and `sth_key_id: string`. | `ERR_RJ_LEDGER_PROOF_FIELD_MISSING` (missing) / `ERR_RJ_LEDGER_TRUST_ROOT_INVALID` (STH sig/key) / `ERR_RJ_LEDGER_MERKLE_PROOF_INVALID` (proof/leaf mismatch) |

### 2.2 Fail-Closed Parsing and Mapping Rules

1. **Duplicate-Key Rejection (`H-ADE-001`)**: Raw JSON parsing MUST reject duplicate object member names at every nesting depth before schema or crosswalk validation.
2. **Zero Implicit Coercion**: Passing a quoted integer (e.g., `"42"`), floating-point number, negative integer, boolean, or `null` for any `u64` field (`applied_forget_fence_gen`, `forget_fence_generation_high_water`, or any element of `cursor_tuple`) MUST fail immediately with `ERR_RJ_LEDGER_CURSOR_TYPE_DRIFT`.
3. **Zero Default Filling**: Omitting any required crosswalk or proof field MUST fail with `ERR_RJ_LEDGER_PROOF_FIELD_MISSING`; verifiers MUST NOT synthesize defaults from historical comments, prior snapshots, or sibling fields.
4. **Monotonicity Guard (`I-20`)**: If `applied_forget_fence_gen < forget_fence_generation_high_water`, the verifier MUST return `INVALID` with `ERR_RJ_LEDGER_FENCE_REGRESSION`. If D-authoritative `forget_fence_generation_high_water` is unavailable, evaluation returns `UNKNOWN` and fails closed.

---

## 3. `ProductionCSubmitOutcomeLedgerResolverV1` (`I-10`, `I-16`, `I-18`)

`ProductionCSubmitOutcomeLedgerResolverV1` governs production resolution and cryptographic verification of `CSubmitOutcome` receipts referenced by BMCP delivery evidence.

### 3.1 Hard Prohibition of Development In-Memory Resolver

- `forbid_dev_in_memory_resolver_in_prod`: MUST be `true` in all production profiles, release builds, and production-emulating staging environments.
- Any production configuration, dependency-injection binding, feature flag, or runtime descriptor referencing `InMemoryInjectedCSubmitOutcomeResolver` MUST be rejected fail-closed at startup and request validation with `ERR_RJ_LEDGER_DEV_RESOLVER_FORBIDDEN`.
- `InMemoryInjectedCSubmitOutcomeResolver` is strictly confined to isolated unit/fixture tests explicitly marked non-production.

### 3.2 Mandatory 5-Step Verification Chain

Production resolution MUST execute the following five steps in strict sequential order and abort fail-closed on the first `INVALID` or `UNKNOWN` result:

1. **Step 1 — DSSE PAE Signature & Trust-Root Authentication**:
   - Reconstruct the DSSE Pre-Authentication Encoding (`DSSEv1 <SP> LEN(type) <SP> type <SP> LEN(body) <SP> body`) and verify the signature against the pinned **H Production Trust Root**.
   - Independently authenticate the resolved immutable `CSubmitOutcome` `1.0.1` record against C-owned `issuer_authority_ref` and `sequence_namespace_ref` (never substituting H's signing namespace for C) and enforce exact field equality per `phase-3.8.26`: `c_outcome_record_ref == record_ref`, `c_outcome_record_sequence == record_sequence`, `c_outcome_payload_digest == payload_digest`, `final_request_boundary_id == FinalRequestBoundaryRef`, and (when present) `ActualInferenceRequestId == inference_request_id`.
   - Any untrusted root, revoked key, invalid PAE signature, or namespace substitution MUST fail with `ERR_RJ_LEDGER_TRUST_ROOT_INVALID`.
2. **Step 2 — Authenticated STH & Deterministic RFC 9162 Merkle Inclusion Proof Verification**:
   - **STH Authentication**: Verify `sth_signature` over the canonical STH payload `(transparency_log_id, tree_size, root_hash, sth_timestamp_ms)` against an independently pinned transparency-log trust configuration (`transparency_log_id` -> pinned `sth_trust_root_pubkeys` with explicit key-rotation overlap and revocation checks; H Production Trust Root DSSE keys MUST NOT substitute for transparency-log STH keys). Any invalid STH signature, untrusted/substituted log key, or revoked log key MUST fail with `ERR_RJ_LEDGER_TRUST_ROOT_INVALID`.
   - **Deterministic Leaf Construction & Record Binding**: Recompute the RFC 9162 leaf hash directly from the Step-1 authenticated `CSubmitOutcome` record as `expected_leaf_hash = SHA256(0x00 || canonical_jcs({c_outcome_record_ref, c_outcome_record_sequence, c_outcome_payload_digest, final_request_boundary_id, issuer_authority_ref, sequence_namespace_ref}))` and require `expected_leaf_hash == merkle_inclusion_proof.leaf_hash` verbatim before running the RFC 9162 audit path against `root_hash`.
   - Any leaf-to-record mismatch (including a valid inclusion proof for a different record), malformed audit path, out-of-range `leaf_index >= tree_size`, or root hash mismatch MUST fail with `ERR_RJ_LEDGER_MERKLE_PROOF_INVALID`.
3. **Step 3 — Cross-Checkpoint Consistency Proof Verification**:
   - **Initial Checkpoint Establishment**: The verifier MUST initialize its WAL-fsynced checkpoint store from an out-of-band pinned genesis/bootstrap STH checkpoint bound to `transparency_log_id` (Trust-On-First-Use / unanchored STH acceptance is forbidden; missing bootstrap checkpoint returns `UNKNOWN` and fails closed).
   - Verify the RFC 9162 Merkle consistency proof between the verifier's last durably anchored STH checkpoint and the current authenticated STH (re-validating key continuity across rotations) to prove append-only log continuity and prevent split-view equivocation.
   - Any consistency failure, tree-size rollback, or split-view discrepancy MUST fail with `ERR_RJ_LEDGER_MERKLE_PROOF_INVALID`.
4. **Step 4 — WAL-fsync Persisted Anti-Replay Ledger Commit**:
   - Atomically append and `fsync` the verified ledger receipt tuple `(c_outcome_record_ref, c_outcome_payload_digest, reservation_id, sth_tree_size)` to the durable anti-replay WAL ledger before returning `LEDGER_VERIFIED`.
   - Any previously committed credential re-submitted as a new apply, or any conflicting digest for an existing `c_outcome_record_ref`, MUST fail with `ERR_RJ_LEDGER_REPLAY_DETECTED` (`I-16`).
   - For idempotent same-digest replay disclosure queries (`phase-3.8.25` `H-ADE-003`), both independent live rechecks (`verify_current_i_replay_authorization` and `verify_current_d_forget_fence`) MUST return `True`; otherwise disclosure is denied fail-closed.
5. **Step 5 — `I-10` / `I-18` Promotion Guard**:
   - Strictly forbid direct promotion from `TRANSPORT_ACKED` to `FULL_APPLIED`.
   - Promotion to `FULL_APPLIED` is permitted ONLY when: (a) Steps 1–4 have completed `VALID` with a WAL-fsynced ledger receipt, (b) an explicit Adapter application acknowledgment is recorded (`I-10`), and (c) G has evaluated C-owned terminal `Outcome` / `SideEffectStatus` as applied.
   - Per `I-18`, `FULL_APPLIED` proves protocol-level application only and MUST NEVER be interpreted or advertised as proof of LLM/model comprehension.
   - Any attempted shortcut (e.g., `TRANSPORT_ACKED -> FULL_APPLIED` without `LEDGER_VERIFIED` + explicit Adapter ack) MUST fail with `ERR_RJ_LEDGER_PROMOTION_VIOLATION`.

---

## 4. `CrashSafeDeliveryReservationProtocolV1` (`I-10`, `I-16`, `I-18`, `I-22`)

`CrashSafeDeliveryReservationProtocolV1` defines a 6-state transactional Outbox / WAL reservation protocol preventing crash-window split-brain and late-arrival double application.

### 4.1 6-State Machine

Canonical state flow:
`RESERVATION_PENDING -> DISPATCHED -> LEDGER_VERIFIED -> FULL_APPLIED | RECONCILE_REQUIRED -> EXPIRED_ABORTED`

| Current State | Allowed Next State(s) | Guard Condition & Durability Requirement |
| --- | --- | --- |
| `RESERVATION_PENDING` | `DISPATCHED`, `EXPIRED_ABORTED` | Outbox reservation row MUST be WAL-fsynced before entering `DISPATCHED`; pre-dispatch TTL expiry transitions to `EXPIRED_ABORTED` with durable tombstone. |
| `DISPATCHED` | `LEDGER_VERIFIED`, `RECONCILE_REQUIRED` | Enters `LEDGER_VERIFIED` ONLY after `ProductionCSubmitOutcomeLedgerResolverV1` Steps 1–4 succeed and WAL-fsync; crash, transport timeout, or `UNKNOWN` resolver outcome enters `RECONCILE_REQUIRED`. |
| `LEDGER_VERIFIED` | `FULL_APPLIED`, `RECONCILE_REQUIRED` | Enters `FULL_APPLIED` ONLY after Step 5 `I-10`/`I-18` promotion guard passes with explicit Adapter application ack; crash before ack commit enters `RECONCILE_REQUIRED`. |
| `RECONCILE_REQUIRED` | `LEDGER_VERIFIED`, `EXPIRED_ABORTED` | Idempotent reconciliation within `reconcile_window_ms` may advance to `LEDGER_VERIFIED` upon valid 5-step proof; expiry or unrecoverable `INVALID` proof transitions to `EXPIRED_ABORTED` with durable tombstone. |
| `FULL_APPLIED` | *(terminal)* | Idempotent terminal state. Re-delivery does not re-apply side effects (`I-16`). |
| `EXPIRED_ABORTED` | *(terminal tombstone)* | Persists durable WAL-fsynced tombstone; ANY subsequent apply or late redelivery MUST fail closed with `ERR_RJ_LEDGER_RESERVATION_SPLIT_BRAIN`. |

### 4.2 Anti-Split-Brain Tombstone and Forbidden Transitions

1. **Durable Tombstone Write**: Transitioning to `EXPIRED_ABORTED` MUST persist a WAL-fsynced tombstone keyed by `(reservation_id, idempotency_key, applied_forget_fence_gen)` before releasing any lock or returning abort status.
2. **Late-Arrival Rejection**: Any late or retried delivery targeting a tombstoned `EXPIRED_ABORTED` reservation MUST be rejected immediately with `ERR_RJ_LEDGER_RESERVATION_SPLIT_BRAIN`; resurrecting or re-opening an `EXPIRED_ABORTED` reservation is strictly forbidden.
3. **No Unauthorized Promotion**: `TRANSPORT_ACKED` is a non-authoritative transport signal, not a terminal application state; attempting `TRANSPORT_ACKED -> FULL_APPLIED` MUST fail with `ERR_RJ_LEDGER_PROMOTION_VIOLATION`.
4. **Tombstone Retention Safety Invariant**: `tombstone_retention_ms` is a **strict minimum retention floor**, never an unconstrained deletion permission. Tombstones MUST be retained across restarts and WAL recovery for at least `max_bounded_redelivery_horizon_ms` (`tombstone_retention_ms >= max_bounded_redelivery_horizon_ms`), and any delivery arriving past the authenticated reservation expiry horizon MUST be rejected fail-closed; if no authenticated bounded redelivery horizon is enforced, tombstones MUST be retained indefinitely so late redeliveries can never be misclassified as fresh reservations.

### 4.3 Uncalibrated Timing and Window Parameters (`I-22`)

All runtime timing thresholds remain explicitly uncalibrated in Stage 1 and MUST carry `[TO_VALIDATE]` (`I-22`):
- `reservation_ttl_ms`: `[TO_VALIDATE]`
- `reconcile_window_ms`: `[TO_VALIDATE]`
- `max_bounded_redelivery_horizon_ms`: `[TO_VALIDATE]`
- `tombstone_retention_ms`: `[TO_VALIDATE]` (minimum retention floor `>= max_bounded_redelivery_horizon_ms`; indefinite if unbounded)
- `wal_fsync_timeout_ms`: `[TO_VALIDATE]`
- `max_reconcile_attempts`: `[TO_VALIDATE]`

---

## 5. Standard Fail-Closed Error Code Registry

| Error Code | Trigger Condition | Tri-State Mapping | Required Action |
| --- | --- | --- | --- |
| `ERR_RJ_LEDGER_MANIFEST_MISMATCH` | `crosswalk_version != "1.0.2"` or `crosswalk_manifest_sha256` differs from pinned manifest digest. | `INVALID` | Reject crosswalk immediately; halt recovery join. |
| `ERR_RJ_LEDGER_PROOF_FIELD_MISSING` | Any required crosswalk, `cursor_tuple`, `forget_fence_generation_high_water`, or `merkle_inclusion_proof` field is absent or `null`. | `INVALID` | Fail closed; do not synthesize default values. |
| `ERR_RJ_LEDGER_CURSOR_TYPE_DRIFT` | `cursor_profile != "MONOTONIC_EPOCH_SEQ_U64"` or any `u64` field carries a non-`u64` type (string/float/signed/bool). | `INVALID` | Reject without implicit coercion. |
| `ERR_RJ_LEDGER_FENCE_REGRESSION` | `applied_forget_fence_gen < forget_fence_generation_high_water` (`I-20`). | `INVALID` | Block stale/regressed recovery join. |
| `ERR_RJ_LEDGER_DEV_RESOLVER_FORBIDDEN` | Production config/profile binds or invokes `InMemoryInjectedCSubmitOutcomeResolver`. | `INVALID` | Refuse startup and block production request path. |
| `ERR_RJ_LEDGER_TRUST_ROOT_INVALID` | DSSE PAE signature invalid, H Production Trust Root mismatch, invalid STH signature, untrusted/substituted/revoked transparency-log key, or C/H issuer namespace substitution. | `INVALID` | Reject receipt; do not advance reservation state. |
| `ERR_RJ_LEDGER_MERKLE_PROOF_INVALID` | Deterministic `leaf_hash` does not match authenticated `CSubmitOutcome` record (including valid proof for a different record), RFC 9162 inclusion proof fails, or cross-checkpoint consistency proof fails. | `INVALID` | Reject receipt; flag potential log equivocation. |
| `ERR_RJ_LEDGER_REPLAY_DETECTED` | Duplicate/replayed committed `CSubmitOutcome` credential or conflicting digest in WAL-fsync anti-replay ledger (`I-16`). | `INVALID` | Reject duplicate apply; emit audit record. |
| `ERR_RJ_LEDGER_PROMOTION_VIOLATION` | Attempted `TRANSPORT_ACKED -> FULL_APPLIED` or promotion lacking WAL-fsynced `LEDGER_VERIFIED` + explicit Adapter ack (`I-10`/`I-18`). | `INVALID` | Block state transition; preserve current state. |
| `ERR_RJ_LEDGER_RESERVATION_SPLIT_BRAIN` | Late redelivery, retry, or state transition targeting a tombstoned `EXPIRED_ABORTED` reservation. | `INVALID` | Reject fail-closed; preserve tombstone immutability. |

---

## 6. Falsifiable Acceptance Gates (`GATE-PG6-04-01`..`06`)

| Gate ID | Verification Target | Falsifiable Negative / Compliance Vector | Required Outcome | Bound Invariants |
| --- | --- | --- | --- | --- |
| `GATE-PG6-04-01` | Crosswalk version & manifest digest lock | Mutate `crosswalk_manifest_sha256`, omit a required proof field, or pass a non-`u64` cursor element. | MUST fail closed with `ERR_RJ_LEDGER_MANIFEST_MISMATCH`, `ERR_RJ_LEDGER_PROOF_FIELD_MISSING`, or `ERR_RJ_LEDGER_CURSOR_TYPE_DRIFT`. | `I-20` |
| `GATE-PG6-04-02` | `ForgetFence` monotonic anti-regression | Inject `applied_forget_fence_gen < forget_fence_generation_high_water`. | MUST fail closed with `ERR_RJ_LEDGER_FENCE_REGRESSION`. | `I-20` |
| `GATE-PG6-04-03` | Production ban on in-memory resolver | Reference `InMemoryInjectedCSubmitOutcomeResolver` in a production configuration or profile. | MUST block fail-closed with `ERR_RJ_LEDGER_DEV_RESOLVER_FORBIDDEN`. | `I-10`, `I-16` |
| `GATE-PG6-04-04` | DSSE + STH + Merkle leaf binding + WAL ledger | Corrupt DSSE PAE or STH signature, supply untrusted/substituted log key, attach valid inclusion proof for a different record or mismatched `leaf_hash`, break RFC 9162 consistency proof, or replay a committed credential. | MUST fail closed with `ERR_RJ_LEDGER_TRUST_ROOT_INVALID`, `ERR_RJ_LEDGER_MERKLE_PROOF_INVALID`, or `ERR_RJ_LEDGER_REPLAY_DETECTED`. | `I-16` |
| `GATE-PG6-04-05` | Promotion guard & split-brain tombstone | Attempt `TRANSPORT_ACKED -> FULL_APPLIED` or redeliver to an `EXPIRED_ABORTED` tombstone. | MUST fail closed with `ERR_RJ_LEDGER_PROMOTION_VIOLATION` or `ERR_RJ_LEDGER_RESERVATION_SPLIT_BRAIN`. | `I-10`, `I-16`, `I-18` |
| `GATE-PG6-04-06` | Bilingual parity & `[TO_VALIDATE]` compliance | Run bilingual mirror, source-revision pointer, hygiene, link, and line-ending checks; audit all timing thresholds. | `docs/en/` and `docs/zh-CN/` mirrors match source blob SHA and semantics; all uncalibrated timing parameters carry `[TO_VALIDATE]`. | `I-22`, `I-23`, `I-24` |

---

## 7. Primary External Standards References

- [RFC 9162 — Certificate Transparency Version 2.0](https://www.rfc-editor.org/info/rfc9162/)
- [Transparency.dev — Verifiable Data Structures](https://transparency.dev/verifiable-data-structures/)
- [in-toto Attestation Framework Specification](https://github.com/in-toto/attestation/blob/main/spec/README.md)
- [DSSE — Dead Simple Signing Envelope](https://github.com/secure-systems-lab/dsse)
- [Transactional Outbox Pattern](https://microservices.io/patterns/data/transactional-outbox.html)
- [PostgreSQL Documentation — Write-Ahead Logging (WAL)](https://www.postgresql.org/docs/current/wal-intro.html)
