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
        - "Issue #3727 (PG7-04): English mirror of BMCP schema errata governance, non-empty inhabitability witness gate, and digest-preserving immutability contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "English mirror for Issue #3727 (PG7-04); runtime verification remains OPEN/Unverified."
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
    canonical_scope: "Digest-preserving frozen schema immutability (CONTIGUOUS_PATCH_BUMP default, SemVer Rule 10), branch inhabitability witness manifest, and description divergence closure"
    canonical_scope_id: "protocol/schema-errata-inhabitability-revision-immutability"
    canonical_scope_keywords:
      - "schema-errata"
      - "inhabitability-witness"
      - "revision-immutability"
      - "pg7-04"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "08-bmcp-protocol/schema-errata-inhabitability-and-revision-immutability-contract.md"
    en: null
    zh-CN: "docs/zh-CN/08-bmcp-protocol/schema-errata-inhabitability-and-revision-immutability-contract.md"
  steward: "Owner H (Primary: BMCP Protocol), Owner A, Owner I"
---

# BMCP Schema Errata Governance, Non-Empty Inhabitability Witness Gate, and Digest-Preserving Revision Immutability Contract (`PG7-04`)

- Source specification: [Canonical root contract](../../../08-bmcp-protocol/schema-errata-inhabitability-and-revision-immutability-contract.md)
- Source revision: f9ffa7862077ab2d330cd7986b9cec3fd74dadf8
- Chinese counterpart: [BMCP Schema 勘误治理、分支可满足性见证门禁与摘要不可变性契约](../../zh-CN/08-bmcp-protocol/schema-errata-inhabitability-and-revision-immutability-contract.md)
- Status: `Under-Review` / `Unverified` (Stage-1 Pure-Arch Contract for Issue `#3727` / `PG7-04`; binds to `I-05`, `I-14`, `I-16`, `I-22`, `I-23`, `I-24`; no `I-25`).

## 1. Frozen Immutability & Errata Revision Paths

- Bans in-place mutation of `DECIDED`/`CANONICAL` schemas (`ERR_BMCP_FROZEN_ARTIFACT_MUTATION`), mandates `CONTIGUOUS_PATCH_BUMP` default (controlled `-errata.<N>` + ledger `errata_revision` honoring SemVer Rule 10, never `+errata.N` ordering), and restricts `LEGACY_IN_PLACE_ERRATUM_GRANDFATHERED` exclusively to `1.2.17-errata-01`.

## 2. Inhabitability Witness, Divergence Closure & Gates (`GATE-PG7-04-01`..`06`)

- Requires unique-match positive + negative witnesses for every `oneOf`/`anyOf`/`if-then`/`propertyNames` branch, JSON Pointer precedence over `/description`, 7 `ERR_BMCP_*` codes, and `GATE-PG7-04-01..06`.
