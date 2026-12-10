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
> **Authority & Boundaries**: Complements `08-bmcp-protocol/phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract.md` via deferred Stage-2 back-link for zero file collision. Non-overlapping delegation: H-C-G join overview (`PG2-04 #3367`), `IndexWatermark` continuity (`SR18-02 #3440`). Strictly binds to `I-10`, `I-16`, `I-18`, `I-20`, `I-22`, `I-23`, `I-24`; does **not** introduce `I-25`.

## 1. `RecoveryJoinToStorageJoinProofCrosswalkV1` (`I-20`)

- `crosswalk_version`: Strict `"1.0.2"` bound to `crosswalk_manifest_sha256`.
- `applied_forget_fence_gen`: Strict `u64` satisfying `applied_forget_fence_gen >= forget_fence_generation_high_water` (`I-20`); implicit casts or default fills are forbidden.
- `cursor_profile`: `MONOTONIC_EPOCH_SEQ_U64` 5-tuple cursor; `merkle_inclusion_proof` per RFC 9162; any missing field or type drift fails closed.

## 2. `ProductionCSubmitOutcomeLedgerResolverV1` & `CrashSafeDeliveryReservationProtocolV1` (`I-10`, `I-18`, `I-22`)

- **Production Guard**: `forbid_dev_in_memory_resolver_in_prod: true` explicitly bans `InMemoryInjectedCSubmitOutcomeResolver` from production paths.
- **5-Step Mandatory Verification Chain**: (1) DSSE PAE signature from H Production Trust Root; (2) RFC 9162 Merkle inclusion proof; (3) cross-checkpoint consistency proof; (4) WAL-fsync persisted anti-replay ledger; (5) `I-10`/`I-18` promotion guard forbidding `TRANSPORT_ACKED -> FULL_APPLIED` without verified ledger receipt and explicit Adapter application ack (never claiming model comprehension).
- **6-State Transactional Outbox / WAL Reservation**: `RESERVATION_PENDING -> DISPATCHED -> LEDGER_VERIFIED -> FULL_APPLIED | RECONCILE_REQUIRED -> EXPIRED_ABORTED`. `EXPIRED_ABORTED` persists a tombstone rejecting late redeliveries against split-brain double application; timeout/reconcile windows marked `[TO_VALIDATE]` (`I-22`).
- **10 Fail-Closed Error Codes**: `ERR_RJ_LEDGER_MANIFEST_MISMATCH`, `ERR_RJ_LEDGER_PROOF_FIELD_MISSING`, `ERR_RJ_LEDGER_CURSOR_TYPE_DRIFT`, `ERR_RJ_LEDGER_FENCE_REGRESSION`, `ERR_RJ_LEDGER_DEV_RESOLVER_FORBIDDEN`, `ERR_RJ_LEDGER_TRUST_ROOT_INVALID`, `ERR_RJ_LEDGER_MERKLE_PROOF_INVALID`, `ERR_RJ_LEDGER_REPLAY_DETECTED`, `ERR_RJ_LEDGER_PROMOTION_VIOLATION`, `ERR_RJ_LEDGER_RESERVATION_SPLIT_BRAIN`.

## 3. Falsifiable Acceptance Gates (`GATE-PG6-04-01`..`06`)

- `GATE-PG6-04-01`: Tampered `crosswalk_manifest_sha256`, missing field, or non-`u64` cursor triggers `MANIFEST_MISMATCH` / `PROOF_FIELD_MISSING` / `CURSOR_TYPE_DRIFT`.
- `GATE-PG6-04-02`: `applied_forget_fence_gen < forget_fence_generation_high_water` triggers `ERR_RJ_LEDGER_FENCE_REGRESSION` (`I-20`).
- `GATE-PG6-04-03`: Production config referencing `InMemoryInjectedCSubmitOutcomeResolver` blocks with `ERR_RJ_LEDGER_DEV_RESOLVER_FORBIDDEN`.
- `GATE-PG6-04-04`: Invalid DSSE, broken Merkle proof, or replayed credential triggers `TRUST_ROOT_INVALID` / `MERKLE_PROOF_INVALID` / `REPLAY_DETECTED`.
- `GATE-PG6-04-05`: `TRANSPORT_ACKED -> FULL_APPLIED` or redelivery to `EXPIRED_ABORTED` tombstone triggers `PROMOTION_VIOLATION` / `RESERVATION_SPLIT_BRAIN` (`I-10`/`I-18`).
- `GATE-PG6-04-06`: Bilingual `docs/en/` & `docs/zh-CN/` parity and `[TO_VALIDATE]` timing bounds pass (`I-22`/`I-23`/`I-24`).
