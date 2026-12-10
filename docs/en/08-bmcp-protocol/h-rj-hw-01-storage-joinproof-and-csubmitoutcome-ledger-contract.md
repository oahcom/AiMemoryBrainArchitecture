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

# `H-RJ-HW-01` `StorageJoinProof` Crosswalk, Production `CSubmitOutcome` Ledger Resolver, and Crash-Safe Reservation Contract (`PG6-04`)

- Source specification: [Canonical root contract](../../../08-bmcp-protocol/h-rj-hw-01-storage-joinproof-and-csubmitoutcome-ledger-contract.md)
- Source revision: b9fab3e46de462dc46a104b830b9ab6777810fd8
- Chinese counterpart: [H-RJ-HW-01 StorageJoinProof 映射、生产级 CSubmitOutcome 账本解析与崩溃安全预留协议](../../zh-CN/08-bmcp-protocol/h-rj-hw-01-storage-joinproof-and-csubmitoutcome-ledger-contract.md)
- Status: `Under-Review` / `Unverified` (Stage-1 Pure-Arch Contract for Issue `#3631` / `PG6-04`; binds to `I-10`, `I-16`, `I-18`, `I-20`, `I-22`, `I-23`, `I-24`; no `I-25`).

## 1. `StorageJoinProof` Crosswalk & Production Ledger Resolver

- Locks `crosswalk_version: "1.0.2"`, `crosswalk_manifest_sha256`, `u64` `applied_forget_fence_gen >= forget_fence_generation_high_water`, `MONOTONIC_EPOCH_SEQ_U64`, and RFC 9162 Merkle inclusion proof.
- Bans `InMemoryInjectedCSubmitOutcomeResolver` in production and enforces 5-step DSSE + Merkle inclusion/consistency + WAL-fsync ledger + `I-10`/`I-18` promotion guard.

## 2. Crash-Safe Reservation, Error Codes & Gates (`GATE-PG6-04-01`..`06`)

- 6-state reservation machine (`EXPIRED_ABORTED` tombstone blocks late split-brain redelivery, timeouts `[TO_VALIDATE]`), 10 `ERR_RJ_LEDGER_*` codes, and `GATE-PG6-04-01..06`.
