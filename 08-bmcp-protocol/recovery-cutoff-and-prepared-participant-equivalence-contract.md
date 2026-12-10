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
        - "Issue #3726 (PG7-03): BMCP-EQ-RC105-U1217-v1, Storage.PreparedParticipantReceipt/StorageResolutionProof validator, and orphan_and_candidate_lifecycle_gate"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-Arch Stage-1 normative contract resolving Issue #3726 (PG7-03); runtime conformance remains OPEN/Unverified."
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
    source: null
    en: "docs/en/08-bmcp-protocol/recovery-cutoff-and-prepared-participant-equivalence-contract.md"
    zh-CN: "docs/zh-CN/08-bmcp-protocol/recovery-cutoff-and-prepared-participant-equivalence-contract.md"
  steward: "Owner H (Primary: BMCP Protocol), Owner A, Owner D, Owner I, Owner G"
---

# BMCP Recovery-Cutoff (`1.0.5`) <-> Unified (`1.2.17`) Cross-Family Equivalence and `Storage.PreparedParticipantReceipt` / `StorageResolutionProof` Validator Contract (`PG7-03`)

> **Status**: `Under-Review` / `Unverified` (Pure-Architecture Stage-1 Normative Contract for Issue `#3726` / `PG7-03`)
> **Authority & Boundaries**: Complements `08-bmcp-protocol/protocol-index.md` and `08-bmcp-protocol/version-release-policy.yaml` via deferred Stage-2 back-links. Zero-overlap delegation: `PG6 #3628` (`CANONICAL_CURRENT`), `PG6 #3631` (delivery replay & receipt reconciliation), `PG7-04 #3727` (frozen schema immutability, errata ledger & global inhabitability witness gate). Strictly binds to `I-05`, `I-14`, `I-16`, `I-17`, `I-20`, `I-22`, `I-23`, `I-24`; does **not** introduce `I-25`.

## 1. `BMCP-EQ-RC105-U1217-v1` (Tri-State Cross-Family Equivalence)

- **Tri-State Verdict**: `EQUIVALENT | SUPERSEDED_BY_UNIFIED | OPEN`; zero false equivalence permitted whenever primitive types, key names, or enums diverge.
- **Explicit Non-Equivalence Blockers**: Flags `recovery-cutoff 1.0.5` `secondary_high_waters` PascalCase vs `snake_case` unsatisfiability (cross-linked with `PG7-04`) and `RECOVERY_EPOCH_COMPLETED` structural incompatibility as non-equivalent blockers pointing to unified `1.2.17`.
- **`equivalence_required_families` Enrollment**: Mandates registering `storage-prepared-participant-proof` and resolves all 6 primitive/key/enum drifts (`postgresql_native_xid`, `postgresql_database_oid`, canonical `non_publication_proof_ref`, canonical `IN_DOUBT`).

## 2. `Storage.PreparedParticipantReceipt` / `StorageResolutionProof` Validator & `orphan_and_candidate_lifecycle_gate`

- **21-Field Anchor Validation**: Removes redundant `allOf/0/if` guard and binds all 21 explicit field anchors (`participant_id`, `prepared_gid`, `postgresql_native_xid`, `postgresql_database_oid`, `resolution_outcome`, `non_publication_proof_ref`, etc.); rejects deprecated aliases `nonpublication_proof_ref` and `PENDING`.
- **Unreachable-Authority Fail-Closed**: If Owner I or Owner G resolution authority is unreachable, validator MUST return `UNKNOWN` and remain fail-closed (NEVER inferring `COMMITTED` or `ABORTED`, `I-16`/`I-17`/`I-20`).
- **Orphan `SCHEMA PRESENT` Gate**: All 6 orphan `SCHEMA PRESENT` message types require spec section + deterministic semantic rules + `>= 1` positive & `>= 3` targeted negative vectors + `Owner H + Owner A` dual sign-off before release promotion.
- **8 Fail-Closed Error Codes**: `BMCP-EQ-001`, `BMCP-EQ-002`, `BMCP-EQ-003`, `BMCP-SPP-001`, `BMCP-SPP-002`, `BMCP-SPP-003`, `BMCP-SPP-004`, `BMCP-SPP-005`.

## 3. Falsifiable Acceptance Gates (`GATE-PG7-03-01`..`06`)

- `GATE-PG7-03-01`: `BMCP-EQ-RC105-U1217-v1` covers all 6 drift points with zero false equivalence.
- `GATE-PG7-03-02`: `1.0.5` `secondary_high_waters` unsatisfiability regression blocked (linked with `PG7-04`).
- `GATE-PG7-03-03`: `storage-prepared-participant-proof` present in `equivalence_required_families`.
- `GATE-PG7-03-04`: 21-field anchor positive (`>=1`) / negative (`>=3`) vectors pass and reject `nonpublication_proof_ref`/`PENDING`.
- `GATE-PG7-03-05`: Unreachable Owner I/G authority returns `UNKNOWN` + `BMCP-SPP-004` with zero silent pass.
- `GATE-PG7-03-06`: All 6 orphan messages closed under lifecycle gate and `docs/en/` & `docs/zh-CN/` parity passes (`I-23`/`I-24`).
