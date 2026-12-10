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
        - "Issue #3726 (PG7-03): English mirror of BMCP recovery-cutoff (1.0.5) <-> unified (1.2.17) equivalence and Storage.PreparedParticipantReceipt validator contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "English mirror for Issue #3726 (PG7-03); runtime verification remains OPEN/Unverified."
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
    canonical_scope: "Tri-state BMCP-EQ-RC105-U1217-v1 equivalence mapping, 21-field Storage.PreparedParticipantReceipt/StorageResolutionProof validator, and orphan SCHEMA PRESENT lifecycle gate"
    canonical_scope_id: "protocol/recovery-cutoff-prepared-participant-equivalence"
    canonical_scope_keywords:
      - "recovery-cutoff"
      - "prepared-participant"
      - "cross-family-equivalence"
      - "pg7-03"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "08-bmcp-protocol/recovery-cutoff-and-prepared-participant-equivalence-contract.md"
    en: null
    zh-CN: "docs/zh-CN/08-bmcp-protocol/recovery-cutoff-and-prepared-participant-equivalence-contract.md"
  steward: "Owner H (Primary: BMCP Protocol), Owner A, Owner D, Owner I, Owner G"
---

# BMCP Recovery-Cutoff (`1.0.5`) <-> Unified (`1.2.17`) Cross-Family Equivalence and `Storage.PreparedParticipantReceipt` / `StorageResolutionProof` Validator Contract (`PG7-03`)

- Source specification: [Canonical root contract](../../../08-bmcp-protocol/recovery-cutoff-and-prepared-participant-equivalence-contract.md)
- Source revision: f446d020741ef61e154a1e1e4ee32d6d5ccbec7f
- Chinese counterpart: [BMCP Recovery-Cutoff（1.0.5）与统一族（1.2.17）跨族等价与 PreparedParticipant 语义验证契约](../../zh-CN/08-bmcp-protocol/recovery-cutoff-and-prepared-participant-equivalence-contract.md)
- Status: `Under-Review` / `Unverified` (Stage-1 Pure-Arch Contract for Issue `#3726` / `PG7-03`; binds to `I-05`, `I-14`, `I-16`, `I-17`, `I-20`, `I-22`, `I-23`, `I-24`; no `I-25`).

## 1. Cross-Family Equivalence & 21-Field Validator

- `BMCP-EQ-RC105-U1217-v1` (`EQUIVALENT | SUPERSEDED_BY_UNIFIED | OPEN`) flags `1.0.5` `secondary_high_waters` unsatisfiability & `RECOVERY_EPOCH_COMPLETED` drift, enrolls `storage-prepared-participant-proof` in `equivalence_required_families`, and fixes 6 primitive/key/enum drifts (`non_publication_proof_ref`, `IN_DOUBT`).
- Enforces 21-field `Storage.PreparedParticipantReceipt` / `StorageResolutionProof` validation and returns `UNKNOWN` (`BMCP-SPP-004`) when Owner I/G authority is unreachable.

## 2. Orphan Lifecycle Gate & Gates (`GATE-PG7-03-01`..`06`)

- Requires spec + semantic rules + `>=1` positive / `>=3` negative vectors + `Owner H + Owner A` dual sign-off for all 6 orphan `SCHEMA PRESENT` types; defines `BMCP-EQ-001..003`, `BMCP-SPP-001..005`, and `GATE-PG7-03-01..06`.
