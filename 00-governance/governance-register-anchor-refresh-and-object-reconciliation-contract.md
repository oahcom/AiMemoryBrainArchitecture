---
document_metadata:
  domain: "security-governance"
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
        - "Issue #3728 (PG7-05): anchor_refresh_entry, ObjectReconciliationRecord, and epistemic_migration_contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-Arch Stage-1 normative contract resolving Issue #3728 (PG7-05); runtime conformance remains OPEN/Unverified."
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
    canonical_scope: "Append-only 4-timestamp anchor refresh ledger, 40-hex Git SHA object reconciliation with immutable retraction, and 6-state epistemic migration anti-distortion contract"
    canonical_scope_id: "security-governance/governance-register-anchor-refresh-object-reconciliation"
    canonical_scope_keywords:
      - "anchor-refresh"
      - "object-reconciliation"
      - "epistemic-migration"
      - "pg7-05"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: null
    en: "docs/en/00-governance/governance-register-anchor-refresh-and-object-reconciliation-contract.md"
    zh-CN: "docs/zh-CN/00-governance/governance-register-anchor-refresh-and-object-reconciliation-contract.md"
  steward: "Owner A (Primary: Release Governance), Owner B-I"
---

# Governance Register Append-Only Anchor-Refresh, Object-Level Reconciliation, and 6-State Epistemic Migration Contract (`PG7-05`)

> **Status**: `Under-Review` / `Unverified` (Pure-Architecture Stage-1 Normative Contract for Issue `#3728` / `PG7-05`)
> **Authority & Boundaries**: Complements `00-governance/reports/f06-object-reconciliation.md`, `00-governance/bilingual-governance-migration-register.md`, and `00-governance/registry-migration/policy.md` via deferred Stage-2 back-links. Zero-overlap delegation: `PG3 #3396` (metadata umbrella & directory structure), `PG5 #3480` (verification lifecycle & calibration approval). Strictly binds to `I-05`, `I-14`, `I-15`, `I-22`, `I-23`, `I-24`; does **not** introduce `I-25`.

## 1. `anchor_refresh_entry` (Append-Only Anchor Refresh Ledger, `I-15`)

- Strictly forbids in-place overwrite of historical anchor digests (e.g., Issue `#266` `body_sha256` drift).
- Every anchor change MUST append an entry preserving `prior_body_sha256`, `new_body_sha256`, 4 RFC 3339 UTC timestamps (`observed_at_utc`, `effective_at_utc`, `recorded_at_utc`, `adjudicated_at_utc`), and classification isolation enum `UNCHANGED | REFERRED_OUT`.

## 2. `ObjectReconciliationRecord` & `epistemic_migration_contract`

- **40-Hex Git SHA Primary Key**: Unique key MUST be 40-hex Git commit/object `sha`; joining or merging on `msg_sha256` is permanently forbidden (preventing 7-group / 25-row hash collisions).
- **Controlled Lifecycle & Immutable Retraction**: `UNASSIGNED -> PROPOSED -> REGISTERED` requires Owner A sign-off and `Accountable_Owner != NOT_ASSIGNED`. Retracting historical assertions requires immutable `retraction_record` (`retracts_record_id`, `retraction_reason_code`, `evidence_ref`, `retracted_at_utc`); explicitly asserts `MIGRATION_DEBT_NOT_EXEMPTION`.
- **6-State Epistemic Migration Anti-Distortion**: Locks the 6-state closed enum and bans 6 silent distortions: (1) `UNKNOWN -> NOT_APPLICABLE`, (2) `UNCONFIRMED -> UNKNOWN`, (3) splitting `ARCH/R3` joint records, (4) aliasing `executed_prompt_sha256` as another artifact digest, (5) `attribution` inference fallback replacing explicit `Accountable_Owner`, (6) parsing YAML `#` trailing comments into structured governance fields.
- **Fail-Closed Error Codes**: `ERR-PG705-A01..A04` (anchor ledger), `ERR-PG705-B01..B04` (object reconciliation & retraction), `ERR-PG705-E01..E07` (epistemic migration).

## 3. Falsifiable Acceptance Gates (`GATE-PG7-05-01`..`06`)

- `GATE-PG7-05-01`: Append-only anchor refresh and 4 RFC 3339 UTC timestamps verified on `#266` drift scenario.
- `GATE-PG7-05-02`: 40-hex Git `sha` primary key enforced; `msg_sha256` joins blocked across all 7-group / 25-row collision cases.
- `GATE-PG7-05-03`: `PROPOSED -> REGISTERED` blocks without Owner A sign-off or with `Accountable_Owner == NOT_ASSIGNED`.
- `GATE-PG7-05-04`: Immutable `retraction_record` chain and `MIGRATION_DEBT_NOT_EXEMPTION` verified.
- `GATE-PG7-05-05`: All 6 silent-distortion negative vectors return `ERR-PG705-E01..E07`.
- `GATE-PG7-05-06`: Bilingual `docs/en/` & `docs/zh-CN/` parity passes (`I-23`/`I-24`).
