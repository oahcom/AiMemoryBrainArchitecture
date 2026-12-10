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
        - "Issue #3628 (PG6-01): English mirror of BMCP version publication, unique CANONICAL_CURRENT declaration, and 1.2.17 validator parity contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "English mirror for Issue #3628 (PG6-01); runtime verification remains OPEN/Unverified."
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
    canonical_scope: "Unique CANONICAL_CURRENT BMCP 1.2.17 declaration, supersession chain, Phase-2 leakage guard, and 100% fail-closed validator parity"
    canonical_scope_id: "protocol/bmcp-version-publication-canonical-current-validator-parity"
    canonical_scope_keywords:
      - "bmcp-versioning"
      - "canonical-current"
      - "validator-parity"
      - "pg6-01"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "08-bmcp-protocol/bmcp-version-publication-canonical-current-and-validator-parity-contract.md"
    en: null
    zh-CN: "docs/zh-CN/08-bmcp-protocol/bmcp-version-publication-canonical-current-and-validator-parity-contract.md"
  steward: "Owner H (Primary: BMCP Protocol), Owner A, Owner C, Owner D, Owner G, Owner I"
---

# BMCP Version Publication, `CANONICAL_CURRENT` Declaration, and `1.2.17` Validator Parity Contract (`PG6-01`)

- Source specification: [Canonical root contract](../../../08-bmcp-protocol/bmcp-version-publication-canonical-current-and-validator-parity-contract.md)
- Source revision: a7fc664ca10f089d0279970d5fcc0ee41d5e9c87
- Chinese counterpart: [BMCP 版本发布、CANONICAL_CURRENT 唯一宣告与 1.2.17 校验器对齐契约](../../zh-CN/08-bmcp-protocol/bmcp-version-publication-canonical-current-and-validator-parity-contract.md)
- Status: `Under-Review` / `Unverified` (Stage-1 Pure-Arch Contract for Issue `#3628` / `PG6-01`; binds to `I-16`, `I-22`, `I-23`, `I-24`; no `I-25`).

## 1. Publication Lifecycle & Unique `CANONICAL_CURRENT` Gate

- Phase-1 baseline `"1.2.17"` (`C-DEC-008`), linear supersession (`DRAFT_UNBOUND -> CANDIDATE_FROZEN -> CANONICAL_CURRENT -> SUPERSEDED -> OBSOLETE | RESCINDED`), `BACKWARD_TRANSITIVE | FULL_TRANSITIVE` (`NONE` forbidden), `grace_window_days: 90 [TO_VALIDATE]`, `phase_leakage_guard_hash` blocking `1.3.0+` fields, and `Owner H + Owner A` dual sign-off.

## 2. Validator Parity, Error Codes & Gates (`GATE-PG6-01-01`..`06`)

- `validator_coverage_ratio == 1.0`, `FORBID_FAIL_CLOSED` against `1.2.15` fallback, `REQUIRED_BLOCKING` index CI, `max_adjudication_sla_hours: 48 [TO_VALIDATE]`, 8 `ERR_BMCP_VER_*` codes (`CANONICAL_NOT_DECLARED`, `DUAL_CANONICAL_CONFLICT`, `SUPERSESSION_CHAIN_BROKEN`, `PHASE_LEAKAGE_DETECTED`, `VALIDATOR_PARITY_GAP`, `SCHEMA_DIVERGENCE_OPEN`, `INDEX_CI_UNVERIFIED`, `BILINGUAL_MIRROR_DRIFT`), and `GATE-PG6-01-01..06`.
