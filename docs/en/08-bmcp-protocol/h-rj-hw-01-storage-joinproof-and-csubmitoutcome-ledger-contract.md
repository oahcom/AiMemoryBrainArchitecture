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
        - "Issue #3631 (PG6-04): English mirror of H-RJ-HW-01 StorageJoinProof crosswalk, production CSubmitOutcome ledger resolver, and crash-safe reservation contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "English mirror for Issue #3631 (PG6-04); runtime verification remains OPEN/Unverified."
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
    source: "08-bmcp-protocol/h-rj-hw-01-storage-joinproof-and-csubmitoutcome-ledger-contract.md"
    en: null
    zh-CN: "docs/zh-CN/08-bmcp-protocol/h-rj-hw-01-storage-joinproof-and-csubmitoutcome-ledger-contract.md"
  steward: "Owner H (Primary: BMCP Protocol), Owner A, Owner C, Owner D, Owner G, Owner I"
---

- Source: [Normative source specification](../../../08-bmcp-protocol/h-rj-hw-01-storage-joinproof-and-csubmitoutcome-ledger-contract.md)
- Source revision: 6a4bb2f144979bb25f372de8691cd22cac5ca90c
- Chinese counterpart: [H-RJ-HW-01 StorageJoinProof 映射、生产级 CSubmitOutcome 账本解析与崩溃安全预留协议](../../zh-CN/08-bmcp-protocol/h-rj-hw-01-storage-joinproof-and-csubmitoutcome-ledger-contract.md)

# `H-RJ-HW-01` `StorageJoinProof` Crosswalk, Production `CSubmitOutcome` Ledger Resolver, and Crash-Safe Reservation Contract (`PG6-04`)

> **Status**: `Under-Review` / `Unverified` (Pure-Architecture Stage-1 Normative Contract for Issue `#3631` / `PG6-04`)
> **Primary Owner**: Owner H (BMCP Protocol) | **Joint Sign-Off**: Owner A, Owner C, Owner D, Owner G, Owner I
> **Bound Invariants**: `I-10`, `I-16`, `I-18`, `I-20`, `I-22`, `I-23`, `I-24` (explicitly does **not** introduce `I-25`)

## 1. Purpose, Scope, Authority Boundaries, and Non-Claims

### 1.1 Problem Statement and Baseline Anchors

Audit of `08-bmcp-protocol/phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract.md` (L30–33, L68–69, L1136, L1167, L1372–1393) and adjacent addenda `phase-3.8.25` (L28–29, L38) and `phase-3.8.26` (L7, L38) identified three unclosed production recovery and delivery gaps:

1. **Unpinned `RecoveryJoin` -> `StorageJoinProof` crosswalk**: Missing strict `"1.0.2"` version pin and `crosswalk_manifest_sha256` binding leaves cursor types vulnerable to drift and `applied_forget_fence_gen` vulnerable to regression.
2. **Unbanned development in-memory resolver**: `InMemoryInjectedCSubmitOutcomeResolver` lacks a normative production ban, and `CSubmitOutcome` resolution lacks a mandatory 5-step DSSE PAE + RFC 9162 Merkle inclusion/consistency + WAL-fsync anti-replay ledger verification chain.
3. **Missing crash-safe delivery reservation state machine**: Recovery windows lack a split-brain-resistant outbox/WAL state machine, risking unauthorized `TRANSPORT_ACKED -> FULL_APPLIED` promotion (violating `I-10`/`I-18`) or late redelivery re-entry.

### 1.2 Non-Overlapping Boundaries and Two-Stage Landing

- **Stage 1 (zero collision)**: Standalone normative contract at `08-bmcp-protocol/h-rj-hw-01-storage-joinproof-and-csubmitoutcome-ledger-contract.md` with 1:1 `docs/en/` and `docs/zh-CN/` mirrors. Zero edits to `crates/**` and zero edits to `phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract.md`.
- **Stage 2 (deferred minimal back-link)**: Adds a minimal cross-reference in `08-bmcp-protocol/phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract.md` after overlapping PRs merge.
- **Delegations**: Early H-C-G join overview (`PG2-04 #3367`); `IndexWatermark` continuity (`SR18-02 #3440`).
- **Owner Authority Separation**: Owner H owns BMCP protocol envelope, crosswalk validation, H Production Trust Root DSSE verification, WAL-fsync anti-replay ledger, and reservation state machine; Owner D owns canonical `ForgetFence` (`forget_fence_generation_high_water`) and `StorageJoinProof`; Owner C owns `CSubmitOutcome` `1.0.1` immutable semantics; Owner I owns current replay authorization (`PermissionEpoch`) and global completion policy; Owner G owns `FULL_APPLIED` consumer acceptance (`I-10`, `I-18`); Owner A owns cross-owner architecture boundary conformance.

### 1.3 Tri-State Semantics and Non-Claims

Inherits `phase-3.8` tri-state rules (`VALID`, `INVALID`, `UNKNOWN`): `UNKNOWN` MUST NOT be treated as `VALID`; `NOT RUN` MUST NOT be treated as `PASS`; `NOT_SUPPLIED` MUST NOT be treated as verified; `ADVANCEABLE` MUST NOT be represented as `CLOSED`. Pure-architecture specification only: makes no claim of runtime implementation, crate edits, exact-head runtime conformance, Owner sign-off, human R3 approval, or production activation.

---

## 2. `RecoveryJoinToStorageJoinProofCrosswalkV1` (`I-20`)

| Field | Type | Normative Constraint | Fail-Closed Error on Violation |
| --- | --- | --- | --- |
| `crosswalk_version` | `string` | MUST equal literal `"1.0.2"`. | `ERR_RJ_LEDGER_MANIFEST_MISMATCH` |
| `crosswalk_manifest_sha256` | `hex64` | Lowercase 64-char SHA-256 of pinned canonical crosswalk manifest. | `ERR_RJ_LEDGER_MANIFEST_MISMATCH` |
| `applied_forget_fence_gen` | `u64` | Strict `u64`; MUST satisfy `applied_forget_fence_gen >= forget_fence_generation_high_water` (`I-20`); no implicit cast or default fill. | `ERR_RJ_LEDGER_CURSOR_TYPE_DRIFT` / `ERR_RJ_LEDGER_FENCE_REGRESSION` |
| `forget_fence_generation_high_water` | `u64` | D-authoritative high-water fence generation (`I-20`). | `ERR_RJ_LEDGER_PROOF_FIELD_MISSING` / `ERR_RJ_LEDGER_CURSOR_TYPE_DRIFT` |
| `cursor_profile` | `enum` | MUST equal literal `"MONOTONIC_EPOCH_SEQ_U64"`. | `ERR_RJ_LEDGER_CURSOR_TYPE_DRIFT` |
| `cursor_tuple` | `[u64; 5]` | Strict 5-tuple `(epoch_id, partition_id, sequence_no, commit_lsn, fence_gen)`, all strict `u64`. | `ERR_RJ_LEDGER_PROOF_FIELD_MISSING` / `ERR_RJ_LEDGER_CURSOR_TYPE_DRIFT` |
| `merkle_inclusion_proof` | `object` | RFC 9162 proof (`transparency_log_id`, `tree_size`, `leaf_index`, `leaf_hash`, `audit_path`, `root_hash`, `sth_signature`, `sth_key_id`). | `ERR_RJ_LEDGER_PROOF_FIELD_MISSING` / `ERR_RJ_LEDGER_TRUST_ROOT_INVALID` / `ERR_RJ_LEDGER_MERKLE_PROOF_INVALID` |

Fail-closed parsing rules: reject duplicate JSON object keys at every depth (`H-ADE-001`), forbid implicit type coercion or default filling, and fail closed (`INVALID` on regression; `UNKNOWN` if D high-water is unavailable).

---

## 3. `ProductionCSubmitOutcomeLedgerResolverV1` (`I-10`, `I-16`, `I-18`)

- **Production Ban**: `forbid_dev_in_memory_resolver_in_prod: true`. Any production config, DI binding, feature flag, or runtime profile referencing `InMemoryInjectedCSubmitOutcomeResolver` MUST fail closed with `ERR_RJ_LEDGER_DEV_RESOLVER_FORBIDDEN`.
- **Mandatory 5-Step Verification Chain** (strict sequential order, short-circuit fail-closed):
  1. **DSSE PAE Signature & Trust Root**: Verify DSSE PAE signature against pinned H Production Trust Root and independently authenticate C-owned `issuer_authority_ref`/`sequence_namespace_ref` + exact `phase-3.8.26` field equality (`record_ref`, `record_sequence`, `payload_digest`, `FinalRequestBoundaryRef`, optional `ActualInferenceRequestId`). Failure -> `ERR_RJ_LEDGER_TRUST_ROOT_INVALID`.
  2. **Authenticated STH & Deterministic RFC 9162 Merkle Inclusion Proof**: Verify `sth_signature` over `(transparency_log_id, tree_size, root_hash, sth_timestamp_ms)` against independently pinned transparency-log `sth_trust_root_pubkeys` with rotation/revocation checks (H DSSE keys MUST NOT substitute for log STH keys; invalid/untrusted/revoked -> `ERR_RJ_LEDGER_TRUST_ROOT_INVALID`). Recompute `expected_leaf_hash = SHA256(0x00 || canonical_jcs({c_outcome_record_ref, c_outcome_record_sequence, c_outcome_payload_digest, final_request_boundary_id, issuer_authority_ref, sequence_namespace_ref}))` from the Step-1 authenticated record and require exact match with `leaf_hash` before verifying the RFC 9162 audit path (leaf mismatch or valid proof for another record -> `ERR_RJ_LEDGER_MERKLE_PROOF_INVALID`).
  3. **Cross-Checkpoint Consistency Proof**: Initialize the WAL-fsynced checkpoint store from an out-of-band pinned genesis/bootstrap STH checkpoint bound to `transparency_log_id` (TOFU forbidden; missing bootstrap checkpoint returns `UNKNOWN` and fails closed), then verify RFC 9162 append-only consistency to the current authenticated STH. Failure -> `ERR_RJ_LEDGER_MERKLE_PROOF_INVALID`.
  4. **WAL-fsync Persisted Anti-Replay Ledger**: Atomically append and `fsync` `(c_outcome_record_ref, c_outcome_payload_digest, reservation_id, sth_tree_size)` to the durable anti-replay WAL ledger. Duplicate/conflicting replay -> `ERR_RJ_LEDGER_REPLAY_DETECTED` (`I-16`). Same-digest replay disclosure requires both `verify_current_i_replay_authorization` and `verify_current_d_forget_fence` to return `True` (`phase-3.8.25`).
  5. **`I-10` / `I-18` Promotion Guard**: Strictly forbid `TRANSPORT_ACKED -> FULL_APPLIED`. Promotion to `FULL_APPLIED` requires Steps 1–4 `VALID` WAL-fsynced ledger receipt, explicit Adapter application ack (`I-10`), and G evaluation of C terminal status; `FULL_APPLIED` attests protocol application only and NEVER model comprehension (`I-18`). Bypass attempt -> `ERR_RJ_LEDGER_PROMOTION_VIOLATION`.

---

## 4. `CrashSafeDeliveryReservationProtocolV1` (`I-10`, `I-16`, `I-18`, `I-22`)

Canonical 6-state transactional Outbox / WAL reservation machine:
`RESERVATION_PENDING -> DISPATCHED -> LEDGER_VERIFIED -> FULL_APPLIED | RECONCILE_REQUIRED -> EXPIRED_ABORTED`

| Current State | Allowed Next State(s) | Guard & Durability Rule |
| --- | --- | --- |
| `RESERVATION_PENDING` | `DISPATCHED`, `EXPIRED_ABORTED` | WAL-fsync outbox row before dispatch; pre-dispatch expiry writes tombstone. |
| `DISPATCHED` | `LEDGER_VERIFIED`, `RECONCILE_REQUIRED` | Advances to `LEDGER_VERIFIED` only after Steps 1–4 + WAL-fsync; crash/timeout/`UNKNOWN` -> `RECONCILE_REQUIRED`. |
| `LEDGER_VERIFIED` | `FULL_APPLIED`, `RECONCILE_REQUIRED` | Advances to `FULL_APPLIED` only after Step 5 `I-10`/`I-18` guard + explicit Adapter ack. |
| `RECONCILE_REQUIRED` | `LEDGER_VERIFIED`, `EXPIRED_ABORTED` | Idempotent reconcile within `reconcile_window_ms`; expiry or `INVALID` proof -> `EXPIRED_ABORTED` tombstone. |
| `FULL_APPLIED` | *(terminal)* | Idempotent terminal state (`I-16`). |
| `EXPIRED_ABORTED` | *(terminal tombstone)* | WAL-fsynced tombstone keyed by `(reservation_id, idempotency_key, applied_forget_fence_gen)`; any late redelivery fails closed with `ERR_RJ_LEDGER_RESERVATION_SPLIT_BRAIN`. |

Tombstone retention safety invariant: `tombstone_retention_ms` is a strict minimum retention floor (`tombstone_retention_ms >= max_bounded_redelivery_horizon_ms`, never an unconstrained deletion permission) preserved across restarts and WAL recovery; deliveries past the authenticated horizon fail closed, and tombstones MUST be retained indefinitely if no bounded redelivery horizon is enforced.

Uncalibrated timing parameters (`I-22`): `reservation_ttl_ms: [TO_VALIDATE]`, `reconcile_window_ms: [TO_VALIDATE]`, `max_bounded_redelivery_horizon_ms: [TO_VALIDATE]`, `tombstone_retention_ms: [TO_VALIDATE]`, `wal_fsync_timeout_ms: [TO_VALIDATE]`, `max_reconcile_attempts: [TO_VALIDATE]`.

---

## 5. Standard Fail-Closed Error Codes

| Error Code | Trigger Condition | Tri-State | Required Action |
| --- | --- | --- | --- |
| `ERR_RJ_LEDGER_MANIFEST_MISMATCH` | `crosswalk_version != "1.0.2"` or `crosswalk_manifest_sha256` mismatch. | `INVALID` | Reject crosswalk immediately. |
| `ERR_RJ_LEDGER_PROOF_FIELD_MISSING` | Required crosswalk, cursor, fence high-water, or Merkle proof field missing/`null`. | `INVALID` | Fail closed; no default fills. |
| `ERR_RJ_LEDGER_CURSOR_TYPE_DRIFT` | `cursor_profile != "MONOTONIC_EPOCH_SEQ_U64"` or non-`u64` value. | `INVALID` | Reject without coercion. |
| `ERR_RJ_LEDGER_FENCE_REGRESSION` | `applied_forget_fence_gen < forget_fence_generation_high_water` (`I-20`). | `INVALID` | Block regressed join. |
| `ERR_RJ_LEDGER_DEV_RESOLVER_FORBIDDEN` | Production config/profile references `InMemoryInjectedCSubmitOutcomeResolver`. | `INVALID` | Block startup and request path. |
| `ERR_RJ_LEDGER_TRUST_ROOT_INVALID` | Invalid DSSE PAE or STH signature, trust-root mismatch, untrusted/substituted/revoked log key, or C/H namespace substitution. | `INVALID` | Reject receipt. |
| `ERR_RJ_LEDGER_MERKLE_PROOF_INVALID` | Mismatched deterministic `leaf_hash` (including valid proof for another record) or RFC 9162 inclusion/consistency proof failure. | `INVALID` | Reject receipt; flag equivocation. |
| `ERR_RJ_LEDGER_REPLAY_DETECTED` | Replayed committed credential or conflicting digest in WAL-fsync ledger (`I-16`). | `INVALID` | Reject duplicate apply. |
| `ERR_RJ_LEDGER_PROMOTION_VIOLATION` | Attempted `TRANSPORT_ACKED -> FULL_APPLIED` or missing ledger/Adapter ack (`I-10`/`I-18`). | `INVALID` | Block state promotion. |
| `ERR_RJ_LEDGER_RESERVATION_SPLIT_BRAIN` | Late redelivery or transition targeting an `EXPIRED_ABORTED` tombstone. | `INVALID` | Reject fail-closed; keep tombstone. |

---

## 6. Falsifiable Acceptance Gates (`GATE-PG6-04-01`..`06`)

- **`GATE-PG6-04-01` (Crosswalk version & digest lock)**: Tampered `crosswalk_manifest_sha256`, missing proof field, or non-`u64` cursor MUST trigger `ERR_RJ_LEDGER_MANIFEST_MISMATCH` / `ERR_RJ_LEDGER_PROOF_FIELD_MISSING` / `ERR_RJ_LEDGER_CURSOR_TYPE_DRIFT` (`I-20`).
- **`GATE-PG6-04-02` (`ForgetFence` anti-regression)**: `applied_forget_fence_gen < forget_fence_generation_high_water` MUST trigger `ERR_RJ_LEDGER_FENCE_REGRESSION` (`I-20`).
- **`GATE-PG6-04-03` (Production dev-resolver ban)**: Production config referencing `InMemoryInjectedCSubmitOutcomeResolver` MUST block with `ERR_RJ_LEDGER_DEV_RESOLVER_FORBIDDEN` (`I-10`/`I-16`).
- **`GATE-PG6-04-04` (DSSE + STH + Merkle leaf binding + WAL ledger)**: Invalid DSSE PAE or STH signature, untrusted/substituted log key, valid inclusion proof for a different record or mismatched `leaf_hash`, broken RFC 9162 consistency proof, or replayed credential MUST trigger `ERR_RJ_LEDGER_TRUST_ROOT_INVALID` / `ERR_RJ_LEDGER_MERKLE_PROOF_INVALID` / `ERR_RJ_LEDGER_REPLAY_DETECTED` (`I-16`).
- **`GATE-PG6-04-05` (Promotion guard & anti-split-brain)**: `TRANSPORT_ACKED -> FULL_APPLIED` or redelivery to `EXPIRED_ABORTED` tombstone MUST trigger `ERR_RJ_LEDGER_PROMOTION_VIOLATION` / `ERR_RJ_LEDGER_RESERVATION_SPLIT_BRAIN` (`I-10`/`I-16`/`I-18`).
- **`GATE-PG6-04-06` (Bilingual parity & `[TO_VALIDATE]`)**: `docs/en/` and `docs/zh-CN/` mirrors pass parity/pointer checks and all uncalibrated timing parameters carry `[TO_VALIDATE]` (`I-22`/`I-23`/`I-24`).

---

## 7. Primary External Standards References

- [RFC 9162 — Certificate Transparency Version 2.0](https://www.rfc-editor.org/info/rfc9162/)
- [Transparency.dev — Verifiable Data Structures](https://transparency.dev/verifiable-data-structures/)
- [in-toto Attestation Framework Specification](https://github.com/in-toto/attestation/blob/main/spec/README.md)
- [DSSE — Dead Simple Signing Envelope](https://github.com/secure-systems-lab/dsse)
- [Transactional Outbox Pattern](https://microservices.io/patterns/data/transactional-outbox.html)
- [PostgreSQL Documentation — Write-Ahead Logging (WAL)](https://www.postgresql.org/docs/current/wal-intro.html)
