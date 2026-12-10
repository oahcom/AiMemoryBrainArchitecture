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
        - "Issue #3728 (PG7-05): English mirror of governance register append-only anchor-refresh, object-level reconciliation, and 6-state epistemic migration contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "English mirror for Issue #3728 (PG7-05); runtime verification remains OPEN/Unverified."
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
    source: "00-governance/governance-register-anchor-refresh-and-object-reconciliation-contract.md"
    en: null
    zh-CN: "docs/zh-CN/00-governance/governance-register-anchor-refresh-and-object-reconciliation-contract.md"
  steward: "Owner A (Primary: Release Governance), Owner B-I"
---

# Governance Register Append-Only Anchor-Refresh, Object-Level Reconciliation, and 6-State Epistemic Migration Contract (`PG7-05`)

- Source specification: [Canonical root contract](../../../00-governance/governance-register-anchor-refresh-and-object-reconciliation-contract.md)
- Source revision: f102d8f0e1d2d95d1dd0e1c74e3512c5f24cce6e
- Chinese counterpart: [治理注册表只追加锚点刷新、对象级对账与 6 态认识论迁移契约](../../zh-CN/00-governance/governance-register-anchor-refresh-and-object-reconciliation-contract.md)
- Status: `Under-Review` / `Unverified` (Stage-1 Pure-Arch Contract for Issue `#3728` / `PG7-05`; binds to `I-05`, `I-14`, `I-15`, `I-22`, `I-23`, `I-24`; no `I-25`).

## 1. Append-Only Anchor Refresh & Git-SHA Reconciliation

- `anchor_refresh_entry` bans in-place overwrites and preserves `prior_body_sha256`, `new_body_sha256`, 4 RFC 3339 UTC timestamps (`I-15`), and `UNCHANGED | REFERRED_OUT`.
- `ObjectReconciliationRecord` mandates 40-hex Git `sha` keys (banning `msg_sha256` joins), Owner A sign-off (`Accountable_Owner != NOT_ASSIGNED`), immutable `retraction_record`, and `MIGRATION_DEBT_NOT_EXEMPTION`.

## 2. 6-State Epistemic Migration & Gates (`GATE-PG7-05-01`..`06`)

- Bans all 6 silent distortions (including `UNKNOWN -> NOT_APPLICABLE`, `UNCONFIRMED -> UNKNOWN`, `ARCH/R3` split, `executed_prompt_sha256` aliasing, `attribution` fallback, YAML `#` comment parsing); defines `ERR-PG705-A01..A04`, `B01..B04`, `E01..E07`, and `GATE-PG7-05-01..06`.
