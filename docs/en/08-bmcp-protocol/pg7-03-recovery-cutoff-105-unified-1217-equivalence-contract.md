---
document_metadata:
  domain: protocol
  role: normative-standard
  steward: "Architecture Governance"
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
        - "Issue #3726: Wave PG7-03 BMCP recovery-cutoff (1.0.5) <-> unified (1.2.17) cross-family equivalence and prepared-participant validator contract"
        - "Issue #1865: Pure-architecture governance and bilingual parity baseline"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-10"
      last_verification_note: "English mirror of 08-bmcp-protocol/pg7-03-recovery-cutoff-105-unified-1217-equivalence-contract.md pinned to source blob ee8d0ac0b8c6cd39b570381de87d1f8136dc1c8f."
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
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "08-bmcp-protocol/pg7-03-recovery-cutoff-105-unified-1217-equivalence-contract.md"
    en: null
    zh-CN: "docs/zh-CN/08-bmcp-protocol/pg7-03-recovery-cutoff-105-unified-1217-equivalence-contract.md"
---

- Source: [Normative source specification](../../../08-bmcp-protocol/pg7-03-recovery-cutoff-105-unified-1217-equivalence-contract.md)
- Source revision: 88d128313e2da5f989d2b88a24bd08b605b9f61a

# BMCP Recovery-Cutoff (1.0.5) <-> Unified (1.2.17) Cross-Family Equivalence and Prepared-Participant Validator Contract

- Contract version: **1.0.0 (Draft)**
- Status: **DRAFT / UNVERIFIED / PURE-ARCHITECTURE CONTRACT**
- Scope: Issue #3726 (`Wave PG7-03`, Owner H primary, Owners A / D / I / G co-sign); cross-family equivalence mapping `BMCP-EQ-RC105-U1217-v1`, `Storage.PreparedParticipantReceipt` / `Storage.StorageResolutionProof` 21-field normative semantic validator, and `orphan_and_candidate_lifecycle_gate`.
- Authority: normative pure-architecture specification and falsifiable acceptance criteria only (`I-05`, `I-14`, `I-16`, `I-17`, `I-20`, `I-22`, `I-23`, `I-24`); zero `crates/**` or CI script changes claimed.

## 1. Purpose, Empirical Defects, and Delegation Boundaries

In this contract, H, A, D, I, and G denote Owner H, Owner A, Owner D, Owner I, and Owner G respectively.

### 1.1 Empirical Defect Anchors

- `08-bmcp-protocol/protocol-index.md` (`L53`, `L62-64`, `L68-69`, `L72-73`, `L211-213`): 6 `SCHEMA PRESENT` orphan message types are not closed under the normative lifecycle gate.
- `08-bmcp-protocol/version-release-policy.yaml` (`L124-128`, `L283-355`): `storage-prepared-participant-proof-1.0.0` is absent from `equivalence_required_families`.
- `08-bmcp-protocol/schemas/bmcp.recovery-cutoff-1.0.5.schema.json` (`L356-364`, `L530-590`, `L1159-1246`): `$defs/ownerSnapshot/properties/secondary_high_waters/propertyNames` constrains keys to PascalCase `^[A-Z][A-Za-z0-9]*$`, conflicting with `allOf[4..6]` `snake_case` keys (`receipt_issue`, `producer_registration`, `provider_attempt`), rendering those branches unsatisfiable; `RECOVERY_EPOCH_COMPLETED` also exhibits incompatible structural drift against unified family `1.2.17`.
- `08-bmcp-protocol/schemas/bmcp.storage-prepared-participant-proof-1.0.0.schema.json` (`L31-59`, `L156`, `L414`, `L443`, `L605-713`): contains a redundant `allOf/0/if` guard and 6 primitive-type, field-name, and enum drifts against `1.2.17` (`postgresql_native_xid` integer vs string, `postgresql_database_oid` string vs integer, `nonpublication_proof_ref` vs `non_publication_proof_ref`, `PENDING` vs `IN_DOUBT`).

### 1.2 Zero-Overlap Delegation Boundaries

- `PG6 #3628` owns the single `CANONICAL_CURRENT` declaration and `1.2.17` validator alignment.
- `PG6 #3631` owns BMCP delivery replay and receipt reconciliation.
- `PG7-04` owns general frozen-schema immutability, the errata ledger, and family-wide branch inhabitability witness gates.
- This contract (`PG7-03`) MUST NOT redefine `1.2.17` canonical issuance rules or `PG7-04` frozen-schema errata ledgers; it governs cross-family equivalence (`recovery-cutoff 1.0.5 <-> unified 1.2.17`), `storage-prepared-participant-proof` semantic validation, and orphan `SCHEMA PRESENT` lifecycle closure.

## 2. `BMCP-EQ-RC105-U1217-v1` Cross-Family Tri-State Equivalence Contract

### 2.1 Tri-State Equivalence Enumeration and Anti-False-Equivalence Rule

1. Every cross-family mapping entry MUST carry an explicit tri-state verdict from `{EQUIVALENT, SUPERSEDED_BY_UNIFIED, OPEN}`.
2. A validator MUST NOT emit `EQUIVALENT` when any primitive type, property key, or enum value differs across families (zero false equivalence).
3. `recovery-cutoff 1.0.5` (`bmcp.recovery-cutoff-1.0.5.schema.json`, 1,271 lines, frozen — MUST NOT be mutated in place per `#4246`) `secondary_high_waters` PascalCase vs `snake_case` unsatisfiability and `RECOVERY_EPOCH_COMPLETED` incompatible structural drift MUST be recorded as explicit non-equivalent blockers (`SUPERSEDED_BY_UNIFIED` pointing to unified family `1.2.17`) and scheduled for formal Owner H+A `supersession_records` retirement.

### 2.2 `equivalence_required_families` and 6-Drift Closure

1. `storage-prepared-participant-proof` MUST be registered in `equivalence_required_families`.
2. All 6 primitive-type, field-name, and enum drifts between `storage-prepared-participant-proof-1.0.0` and unified `1.2.17` MUST be closed with explicit canonical target types (`postgresql_native_xid`, `postgresql_database_oid`, `non_publication_proof_ref`, `IN_DOUBT`).
3. Mapping digests MUST follow deterministic JSON Pointer ([RFC 6901](https://www.rfc-editor.org/info/rfc6901/)) and JSON Canonicalization Scheme ([RFC 8785](https://www.rfc-editor.org/info/rfc8785/)) under [JSON Schema Draft 2020-12](https://json-schema.org/draft/2020-12).

## 3. `Storage.PreparedParticipantReceipt` & `Storage.StorageResolutionProof` Normative Semantic Validator

### 3.1 21-Field Anchor Binding and Redundant Guard Removal

1. The semantic validator MUST remove reliance on the redundant `allOf/0/if` guard and MUST enforce exact 21-field anchor binding across `participant_id`, `prepared_gid`, `postgresql_native_xid`, `postgresql_database_oid`, `resolution_outcome`, `non_publication_proof_ref`, and the remaining normative receipt/proof fields.
2. Deprecated aliases (`nonpublication_proof_ref`, `PENDING`) MUST be rejected with `BMCP-SPP-002` unless explicitly normalized prior to canonical admission, preserving PostgreSQL `PREPARE TRANSACTION` / `pg_prepared_xacts` XID/OID and Open Group XA `IN_DOUBT` boundaries.

### 3.2 Authority-Unreachable Fail-Closed Rule

1. When Owner I or Owner G adjudication authority is unreachable, the validator MUST return `UNKNOWN` and remain fail-closed (`BMCP-SPP-004`).
2. The validator MUST NOT infer `COMMITTED` or `ABORTED` during authority unreachability (preserving `I-16`, `I-17`, and `I-20`).

## 4. `orphan_and_candidate_lifecycle_gate`

1. Any message type marked `SCHEMA PRESENT` MUST, within the governance window, possess: (a) a normative specification section, (b) deterministic semantic validation rules, (c) at least 1 positive valid vector and at least 3 targeted negative vectors, and (d) dual sign-off from Owner H and Owner A.
2. Any `SCHEMA PRESENT` message type lacking any prerequisite in Clause 1 MUST NOT enter the candidate release set (`BMCP-SPP-005`).

## 5. Fail-Closed Error Codes

| Error Code | Trigger Condition | Mandatory Disposition |
| --- | --- | --- |
| `BMCP-EQ-001` | Undeclared primitive-type, key-name, or enum drift across families | Reject `EQUIVALENT` declaration |
| `BMCP-EQ-002` | Same-named message (`RECOVERY_EPOCH_COMPLETED`) structural incompatibility not decomposed | Block cross-family equivalence validation |
| `BMCP-EQ-003` | Family absent from `equivalence_required_families` | Fail gate immediately |
| `BMCP-SPP-001` | Missing 21-field anchor or type drift on `Storage.PreparedParticipantReceipt` | Reject prepared-participant receipt |
| `BMCP-SPP-002` | Deprecated alias `nonpublication_proof_ref` or `PENDING` observed | Reject parse and require canonicalization |
| `BMCP-SPP-003` | Redundant or conflicting conditional branch hit on `Storage.StorageResolutionProof` | Block adjudication |
| `BMCP-SPP-004` | Owner I or Owner G adjudication authority unreachable | Return `UNKNOWN` and quarantine fail-closed |
| `BMCP-SPP-005` | Orphan `SCHEMA PRESENT` type lacks positive/negative vectors or H/A dual sign-off | Block release promotion |

## 6. Falsifiable CI and Conformance Acceptance Gates

1. `GATE-PG7-03-01`: `BMCP-EQ-RC105-U1217-v1` mapping completeness and zero-false-equivalence verification covering all 6 drift points (`I-05`, `I-14`).
2. `GATE-PG7-03-02`: Regression block for `1.0.5` `secondary_high_waters` unsatisfiability coordinated with `PG7-04` (`I-14`, `I-22`).
3. `GATE-PG7-03-03`: Mandatory presence check for `storage-prepared-participant-proof` in `equivalence_required_families` (`I-22`).
4. `GATE-PG7-03-04`: 21-field anchor positive/negative vector validation (`>= 1` positive, `>= 3` negative) and `nonpublication_proof_ref` / `PENDING` rejection (`I-16`, `I-20`).
5. `GATE-PG7-03-05`: Fault-injection test for Owner I / Owner G authority unreachability; MUST return `UNKNOWN` and `BMCP-SPP-004` with zero silent pass (`I-16`, `I-17`, `I-20`).
6. `GATE-PG7-03-06`: Closure check for the 6 orphan `SCHEMA PRESENT` message types and bilingual mirror parity (`I-23`, `I-24`).
